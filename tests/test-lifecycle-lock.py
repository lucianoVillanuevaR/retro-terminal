#!/usr/bin/env python3
"""Lifecycle exclusion and recovery using only private temporary XDG trees."""
import os
import fcntl
from pathlib import Path
import pty
import signal
import select
import shutil
import subprocess
import sys
import tempfile
import termios
import time
import unittest
from unittest import mock
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import lifecycle_lock

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / 'scripts/lifecycle_lock.py'
INSTALL = ROOT / 'install.sh'
UPDATE = ROOT / 'scripts/update.sh'
SNAPSHOT = ROOT / 'scripts/snapshot.py'
PORTABLE = ROOT / 'scripts/portable.py'


class LifecycleLock(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='retro-lock-')
        cls.base = Path(cls.temp.name)
        cls.env = {**os.environ, 'HOME': str(cls.base / 'home'),
                   'XDG_CONFIG_HOME': str(cls.base / 'config'),
                   'XDG_DATA_HOME': str(cls.base / 'data'),
                   'XDG_STATE_HOME': str(cls.base / 'state')}
        Path(cls.env['HOME']).mkdir()
        (cls.base / 'config/fish').mkdir(parents=True)
        (cls.base / 'data/fish').mkdir(parents=True)
        (cls.base / 'config/fish/config.fish').write_text('personal\n')
        (cls.base / 'data/fish/fish_history').write_text('historial\n')
        cls.call(INSTALL, '--core', '--replace')
        cls.call(sys.executable, ROOT / 'scripts/preferences.py', 'set', 'prompt', 'compact')
        result = cls.call(sys.executable, SNAPSHOT, 'create')
        cls.snapshot = result.stdout.split()[-1]
        cls.export = cls.base / 'portable.json'
        cls.call(sys.executable, PORTABLE, 'export', cls.export)
        cls.lock_file = cls.base / 'state/retro-terminal/lifecycle.lock'

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    @classmethod
    def call(cls, *command, env=None, check=True):
        result = subprocess.run([str(x) for x in command], env=env or cls.env,
                                capture_output=True, text=True, timeout=15)
        if check and result.returncode:
            raise AssertionError(f'{command}: {result.returncode}: {result.stderr}\n{result.stdout}')
        return result

    def holder(self, env=None):
        marker = self.base / 'holding'
        marker.unlink(missing_ok=True)
        code = 'from pathlib import Path; import os,time; Path(%r).write_text(str(os.getpid())); time.sleep(20)' % str(marker)
        process = subprocess.Popen([sys.executable, str(LOCK), 'run', '--', sys.executable, '-c', code],
                                   env=env or self.env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                                   start_new_session=True)
        for _ in range(100):
            if marker.exists():
                return process
            if process.poll() is not None:
                self.fail(process.stderr.read().decode())
            time.sleep(0.02)
        process.kill()
        self.fail('El proceso no obtuvo el bloqueo')

    def stop(self, process, number=signal.SIGTERM):
        children = []
        if number == signal.SIGKILL:
            children = [(self.base / 'holding').read_text()]
        os.kill(process.pid, number)
        if number == signal.SIGKILL:
            # SIGKILL cannot forward; the child retains the inherited FD.
            for child in children:
                try:
                    os.kill(int(child), signal.SIGKILL)
                except ProcessLookupError:
                    pass
        process.wait(timeout=5)
        process.stderr.close()

    def busy(self, *command, env=None):
        holder = self.holder()
        try:
            start = time.monotonic()
            result = self.call(*command, env=env, check=False)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn('Otra operación', result.stderr)
            self.assertLess(time.monotonic() - start, 5)
        finally:
            self.stop(holder)

    def test_install_install_and_uninstall(self):
        self.busy(INSTALL, '--core')
        self.busy(INSTALL, '--uninstall')
        self.call(INSTALL, '--core')

    def test_two_real_installations_and_uninstall(self):
        other = {**self.env, 'HOME': str(self.base / 'race-home'),
                 'XDG_CONFIG_HOME': str(self.base / 'race-config'),
                 'XDG_DATA_HOME': str(self.base / 'race-data'),
                 'XDG_STATE_HOME': str(self.base / 'race-state')}
        Path(other['HOME']).mkdir(exist_ok=True)
        shim = self.base / 'bin'
        shim.mkdir(exist_ok=True)
        marker = self.base / 'install-started'
        release = self.base / 'install-release'
        real_fc_match = shutil.which('fc-match')
        self.assertIsNotNone(real_fc_match)
        (shim / 'fc-match').write_text('''#!/usr/bin/env python3
import os, sys, time
from pathlib import Path
Path(os.environ['RETRO_TEST_MARKER']).write_text('ready')
release = Path(os.environ['RETRO_TEST_RELEASE'])
deadline = time.monotonic() + 15
while not release.is_file():
    if time.monotonic() >= deadline:
        raise SystemExit('El test no liberó el instalador bloqueado')
    time.sleep(.01)
command = os.environ['RETRO_REAL_FC_MATCH']
os.execv(command, [command, *sys.argv[1:]])
''')
        (shim / 'fc-match').chmod(0o700)
        slow = {**other, 'PATH': str(shim) + ':' + os.environ['PATH'],
                'RETRO_TEST_MARKER': str(marker), 'RETRO_TEST_RELEASE': str(release),
                'RETRO_REAL_FC_MATCH': real_fc_match}
        first = subprocess.Popen([str(INSTALL), '--core'], env=slow, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.PIPE)
        try:
            for _ in range(100):
                if marker.exists():
                    break
                self.assertIsNone(first.poll(), first.stderr.read().decode() if first.poll() is not None else '')
                time.sleep(0.02)
            self.assertTrue(marker.exists())
            # Both contenders must exercise the real lock timeout while the
            # first installer is held; neither depends on a fixed sleep window.
            with ThreadPoolExecutor(max_workers=2) as pool:
                contenders = [pool.submit(self.call, *command, env=other, check=False)
                              for command in ((INSTALL, '--core'), (INSTALL, '--uninstall'))]
                for contender in contenders:
                    result = contender.result(timeout=15)
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertIn('Otra operación', result.stderr)
            self.assertIsNone(first.poll(), 'El instalador se liberó antes de comprobar los rechazos')
            release.touch()
            self.assertEqual(first.wait(timeout=10), 0)
            self.call(INSTALL, '--uninstall', env=other)
        finally:
            release.touch()
            if first.poll() is None:
                first.terminate()
                first.wait(timeout=5)
            first.stderr.close()

    def test_update_restore_and_import(self):
        self.busy(sys.executable, SNAPSHOT, 'restore', self.snapshot)
        self.busy(sys.executable, PORTABLE, 'import', self.export)
        self.busy(UPDATE, '--apply')

    def test_internal_calls_and_preserved_state(self):
        # The outer FD must survive snapshot -> installer and update -> snapshot.
        self.call(sys.executable, LOCK, 'run', '--', sys.executable, SNAPSHOT, 'restore', self.snapshot)
        self.assertEqual((self.base / 'config/retro-terminal/preferences/prompt').read_text(), 'compact\n')
        self.assertTrue((self.base / 'config/fish/config.fish').is_symlink())
        self.assertTrue(any(p.read_text() == 'personal\n' for p in
                            (self.base / 'state/retro-terminal/backups').rglob('config.fish')
                            if p.is_file()))
        self.assertEqual((self.base / 'data/fish/fish_history').read_text(), 'historial\n')
        self.assertTrue((self.base / f'state/retro-terminal/snapshots/{self.snapshot}/snapshot.json').is_file())
        self.assertTrue((self.base / 'config/retro-terminal/current').is_symlink())

    def test_errors_signals_and_abrupt_exit_release(self):
        for number in (signal.SIGINT, signal.SIGTERM):
            holder = self.holder()
            self.stop(holder, number)
            self.call(INSTALL, '--core')
        holder = self.holder()
        child_pid = int((self.base / 'holding').read_text())
        holder.kill()
        holder.wait(timeout=5)
        holder.stderr.close()
        try:
            blocked = self.call(INSTALL, '--core', check=False)
            self.assertEqual(blocked.returncode, 2)
            self.assertIn('Otra operación', blocked.stderr)
        finally:
            os.kill(child_pid, signal.SIGKILL)
        self.call(INSTALL, '--core')
        failed = self.call(sys.executable, LOCK, 'run', '--', sys.executable, '-c',
                           'raise SystemExit(7)', check=False)
        self.assertEqual(failed.returncode, 7)
        self.call(INSTALL, '--core')

    def test_isolation_and_untrusted_fd(self):
        holder = self.holder()
        try:
            other = {**self.env, 'HOME': str(self.base / 'other-home'),
                     'XDG_CONFIG_HOME': str(self.base / 'other-config'),
                     'XDG_STATE_HOME': str(self.base / 'other-state')}
            Path(other['HOME']).mkdir(exist_ok=True)
            self.call(INSTALL, '--core', env=other)
            forged = {**self.env, 'RETRO_LIFECYCLE_LOCK_FD': '0'}
            result = self.call(INSTALL, '--core', env=forged, check=False)
            self.assertEqual(result.returncode, 2)
            self.assertIn('Otra operación', result.stderr)
        finally:
            self.stop(holder)

    def test_manipulated_lock_and_dry_run(self):
        target = self.base / 'foreign'
        target.write_text('intacto\n')
        self.lock_file.unlink()
        self.lock_file.symlink_to(target)
        try:
            result = self.call(INSTALL, '--core', check=False)
            self.assertEqual(result.returncode, 2)
            self.assertIn('enlazado', result.stderr)
            self.assertEqual(target.read_text(), 'intacto\n')
        finally:
            self.lock_file.unlink()
        self.call(INSTALL, '--core')
        self.assertEqual(self.lock_file.stat().st_mode & 0o777, 0o600)
        before = self.lock_file.stat().st_ino
        self.call(INSTALL, '--core', '--dry-run')
        self.assertEqual(self.lock_file.stat().st_ino, before)
        self.lock_file.chmod(0o666)
        result = self.call(INSTALL, '--core', check=False)
        self.assertEqual(result.returncode, 2)
        self.lock_file.chmod(0o600)
        alias = self.base / 'lock-hardlink'
        os.link(self.lock_file, alias)
        try:
            result = self.call(INSTALL, '--core', check=False)
            self.assertEqual(result.returncode, 2)
            self.assertIn('manipulado', result.stderr)
        finally:
            alias.unlink()

    def test_directory_creation_race(self):
        """Model the other creator winning between exists() and mkdir()."""
        state = self.base / 'mkdir-race/retro-terminal'
        state.mkdir(parents=True)
        lock = state / 'lifecycle.lock'
        original_exists = Path.exists
        checks = 0

        def raced_exists(path):
            nonlocal checks
            if path == state and checks < 2:
                checks += 1
                return False
            return original_exists(path)

        with mock.patch.object(lifecycle_lock, 'STATE', state), mock.patch.object(lifecycle_lock, 'PATH', lock):
            with mock.patch.object(Path, 'exists', raced_exists):
                with lifecycle_lock.hold() as fd:
                    self.assertEqual(os.fstat(fd).st_ino, lock.stat().st_ino)
        self.assertEqual(checks, 2)

    def test_fresh_state_has_one_inode_and_no_overlap(self):
        base = self.base / 'parallel-fresh'
        base.mkdir()
        state = base / 'state'
        env = {**self.env, 'XDG_STATE_HOME': str(state)}
        events = base / 'events'
        code = ('import os,time; from pathlib import Path; '
                'p=Path(%r); lock=Path(%r); '
                'f=p.open("a"); f.write(f"start {os.getpid()} {lock.stat().st_ino} {time.monotonic_ns()}\\n"); f.close(); '
                'time.sleep(.08); f=p.open("a"); f.write(f"end {os.getpid()} {lock.stat().st_ino} {time.monotonic_ns()}\\n"); f.close()'
                % (str(events), str(state / 'retro-terminal/lifecycle.lock')))
        children = [subprocess.Popen([sys.executable, str(LOCK), 'run', '--', sys.executable, '-c', code],
                                     env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(12)]
        try:
            for child in children:
                stdout, stderr = child.communicate(timeout=10)
                self.assertEqual(child.returncode, 0, stderr + stdout)
        finally:
            for child in children:
                if child.poll() is None:
                    child.kill()
                    child.wait()
        rows = [line.split() for line in events.read_text().splitlines()]
        self.assertEqual(len(rows), 24)
        self.assertEqual(len({row[2] for row in rows}), 1)
        active = 0
        for kind, _, _, _ in sorted(rows, key=lambda row: int(row[3])):
            active += 1 if kind == 'start' else -1
            self.assertIn(active, (0, 1))
        self.assertEqual(active, 0)

    def test_tty_and_exit_status(self):
        master, slave = pty.openpty()
        code = ('import os,sys; fd=os.open("/dev/tty",os.O_RDWR); os.close(fd); '
                'assert sys.stdin.isatty(); assert input("Nombre: ")=="retro"; sys.exit(23)')

        def controlling_tty():
            os.setsid()
            fcntl.ioctl(slave, termios.TIOCSCTTY, 0)

        child = subprocess.Popen([sys.executable, str(LOCK), 'run', '--', sys.executable, '-c', code],
                                 env=self.env, stdin=slave, stdout=slave, stderr=slave,
                                 preexec_fn=controlling_tty)
        os.close(slave)
        try:
            output = bytearray()
            deadline = time.monotonic() + 5
            while b'Nombre: ' not in output and time.monotonic() < deadline:
                readable, _, _ = select.select([master], [], [], max(0, deadline - time.monotonic()))
                self.assertTrue(readable, 'El hijo no mostró el prompt en su TTY')
                chunk = os.read(master, 65536)
                self.assertTrue(chunk, 'La TTY se cerró antes de mostrar el prompt')
                output.extend(chunk)
            self.assertIn(b'Nombre: ', output, 'El hijo no mostró el prompt en su TTY')
            os.write(master, b'retro\n')
            self.assertEqual(child.wait(timeout=5), 23)
        finally:
            if child.poll() is None:
                child.kill()
                child.wait()
            os.close(master)
        marker = self.base / 'signal-child'
        code = 'from pathlib import Path; import os,time; Path(%r).write_text(str(os.getpid())); time.sleep(20)' % str(marker)
        wrapper = subprocess.Popen([sys.executable, str(LOCK), 'run', '--', sys.executable, '-c', code],
                                   env=self.env)
        try:
            for _ in range(100):
                if marker.exists():
                    break
                time.sleep(.02)
            self.assertTrue(marker.exists())
            os.kill(int(marker.read_text()), signal.SIGTERM)
            self.assertEqual(wrapper.wait(timeout=5), 143)
        finally:
            if wrapper.poll() is None:
                wrapper.kill()
                wrapper.wait()

    def test_same_config_different_state_is_not_excluded(self):
        holder = self.holder()
        try:
            env = {**self.env, 'XDG_STATE_HOME': str(self.base / 'separate-state')}
            result = self.call(sys.executable, LOCK, 'run', '--', sys.executable, '-c',
                               'raise SystemExit(29)', env=env, check=False)
            self.assertEqual(result.returncode, 29)
        finally:
            self.stop(holder)

    def test_menu_writes_reload_under_lock(self):
        for module, action, first, second in (('marks', 'add', 'firstmark', 'secondmark'),
                                               ('workspace', 'create', 'firstspace', 'secondspace')):
            home = self.base / f'{module}-menu-home'
            home.mkdir()
            env = {**self.env, 'HOME': str(home),
                   'XDG_CONFIG_HOME': str(self.base / f'{module}-menu-config'),
                   'XDG_STATE_HOME': str(self.base / f'{module}-menu-state')}
            script = f'''
import builtins, subprocess, sys
sys.path.insert(0, {str(ROOT / 'scripts')!r})
import {module} as app
import ui
original = ui.select
count = 0
def choose(*args, **kwargs):
    global count
    count += 1
    if count == 1:
        command = [sys.executable, {str(ROOT / 'scripts' / (module + '.py'))!r}, {action!r}, {first!r}]
        if {module!r} == 'workspace': command += ['--path', {str(home)!r}]
        subprocess.run(command, check=True)
        return {action!r}
    return 'minimal'
ui.select = choose
builtins.input = lambda *args: {second!r} if 'Nombre' in args[0] else {str(home)!r}
sys.argv = [{module!r}]
raise SystemExit(app.main() or 0)
'''
            self.call(sys.executable, '-c', script, env=env)
            path = Path(env['XDG_CONFIG_HOME']) / 'retro-terminal' / ('marks.json' if module == 'marks' else 'workspaces.json')
            import json
            data = json.loads(path.read_text())
            self.assertEqual(set(data['marks' if module == 'marks' else 'workspaces']), {first, second})

    def test_gallery_dependent_preferences_hold_one_lock(self):
        env = {**self.env, 'HOME': str(self.base / 'gallery-home'),
               'XDG_CONFIG_HOME': str(self.base / 'gallery-config'),
               'XDG_STATE_HOME': str(self.base / 'gallery-state')}
        Path(env['HOME']).mkdir()
        script = f'''
import subprocess, sys
sys.path.insert(0, {str(ROOT / 'scripts')!r})
import gallery, preferences
real = preferences.write
def observed(key, value):
    real(key, value)
    if key == 'animation_speed':
        result = subprocess.run([sys.executable, {str(LOCK)!r}, 'run', '--', sys.executable, '-c', 'pass'], capture_output=True, text=True)
        assert result.returncode == 2, result.stderr
preferences.write = observed
gallery.apply_preference('animation_speed', 'fast')
'''
        self.call(sys.executable, '-c', script, env=env)
        directory = Path(env['XDG_CONFIG_HOME']) / 'retro-terminal/preferences'
        self.assertEqual((directory / 'animation_speed').read_text(), 'fast\n')
        self.assertEqual((directory / 'animation_duration').read_text(), '800\n')


if __name__ == '__main__':
    unittest.main()
