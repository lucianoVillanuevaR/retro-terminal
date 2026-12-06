#!/usr/bin/env python3
"""Lifecycle exclusion and recovery using only private temporary XDG trees."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest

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
        (shim / 'fc-match').write_text('#!/bin/sh\nprintf ready > "$RETRO_TEST_MARKER"\nsleep 8\nexec /usr/bin/fc-match "$@"\n')
        (shim / 'fc-match').chmod(0o700)
        slow = {**other, 'PATH': str(shim) + ':' + os.environ['PATH'], 'RETRO_TEST_MARKER': str(marker)}
        first = subprocess.Popen([str(INSTALL), '--core'], env=slow, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.PIPE)
        try:
            for _ in range(100):
                if marker.exists():
                    break
                self.assertIsNone(first.poll(), first.stderr.read().decode() if first.poll() is not None else '')
                time.sleep(0.02)
            self.assertTrue(marker.exists())
            for command in ((INSTALL, '--core'), (INSTALL, '--uninstall')):
                result = self.call(*command, env=other, check=False)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn('Otra operación', result.stderr)
            self.assertEqual(first.wait(timeout=10), 0)
            self.call(INSTALL, '--uninstall', env=other)
        finally:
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


if __name__ == '__main__':
    unittest.main()
