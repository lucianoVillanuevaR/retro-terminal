#!/usr/bin/env python3
"""Runner selection and real subprocess isolation/cleanup, without the full suite."""
import json
import os
from pathlib import Path
import signal
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import runner

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_CI = '''check-syntax.sh test-release.py test-package-locales.sh test-install.sh
test-install-recovery.sh test-lifecycle-lock.py test-manifest.py test-config-schema.py
test-state-atomic.py test-portable-recovery.py test-recovery-review.py test-modularity.sh
test-shell.sh test-settings.sh test-portable.sh test-preferences-bootstrap.sh
test-migration.sh test-migration-060.sh test-migration-070.sh test-migration-090.sh
test-relocated-upgrade.sh test-doctor-xfce.py test-migration-010.sh test-update.sh
test-modules.sh test-audit.sh test-ui.sh test-konsole-shell.sh test-performance.py
test-experience.py test-sound.py test-workspace.py'''.split()


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='retro-runner-test-', dir='/tmp')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        environment = self.base / 'environment'
        environment.mkdir()
        self.env = runner.clean_environment(environment)
        self.repo = self.base / 'fixture'
        (self.repo / 'tests').mkdir(parents=True)

    def command(self, *args, **kwargs):
        return subprocess.run(args, env=self.env, text=True, capture_output=True,
                              timeout=30, **kwargs)

    def fixture(self, name, source, group='fixture'):
        path = self.repo / 'tests' / name
        path.write_text(source)
        return runner.Test('tests/' + name, group)

    def supervisor(self, tests, timeout=10, jobs=1):
        source = (f'import sys; sys.path.insert(0, {str(ROOT / "tests")!r}); '
                  'from pathlib import Path; import runner; from runner import Test; '
                  f'sys.exit(runner.run_selected({tests!r}, Path({str(self.repo)!r}), {timeout!r}, jobs={jobs!r}))')
        return [sys.executable, '-I', '-B', '-c', source]

    def test_inventory_preserves_every_ci_entry_in_order(self):
        tests = runner.inventory()
        self.assertEqual([test.path for test in tests[:32]], ['tests/' + p for p in ORIGINAL_CI])
        self.assertEqual(len(tests), 33)
        self.assertEqual(tests[-1].path, 'tests/test-runner.py')
        quick = {test.path for test in tests if test.quick}
        self.assertTrue({'tests/check-syntax.sh', 'tests/test-install.sh', 'tests/test-runner.py'} <= quick)

    def test_selection_is_conservative_and_keeps_shared_test_dependencies(self):
        tests = runner.inventory()
        for path in ('unknown.file', 'scripts/preferences.py', 'config/fish/config.fish',
                     'themes/retro-dark/palette.toml', '.github/workflows/tests.yml',
                     'tests/inventory.json', 'tests/new-test.py', 'tests/runner.py'):
            with self.subTest(path=path):
                self.assertEqual(runner.changed_selection(tests, {path})[0], tests)
        selection, _ = runner.changed_selection(tests, {'scripts/search.py'})
        self.assertLess(len(selection), len(tests))
        self.assertTrue({'tests/test-workspace.py', 'tests/test-ui.sh'} <= {t.path for t in selection})
        selection, _ = runner.changed_selection(tests, {'tests/test-portable-recovery.py'})
        self.assertIn('tests/test-recovery-review.py', [t.path for t in selection])
        selection, _ = runner.changed_selection(tests, {'scripts/benchmark.py'})
        self.assertTrue({'tests/test-settings.sh', 'tests/test-performance.py'} <= {t.path for t in selection})
        self.assertEqual(runner.changed_selection(tests, set())[0], [t for t in tests if t.quick])

    def test_list_modes_and_argument_errors_do_not_execute(self):
        for args, expected in ((('--full',), 33), (('--quick',), 5),
                               (('--group', 'runner'), 1),
                               (('--group', 'runner', '--group', 'static'), 3),
                               (('--changed', 'retro-no-such-reference'), 33)):
            with self.subTest(args=args):
                result = self.command(str(ROOT / 'tests/run.sh'), *args, '--list')
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(sum(line.startswith('tests/') for line in result.stdout.splitlines()), expected)
                self.assertNotIn('RUN ', result.stdout)
        for args in (('--group', 'missing'), ('--quick', '--full'), ('--timeout', '0'), ('--timeout', 'nan'),
                     ('--jobs', '0'), ('--jobs', '-1'), ('--jobs', '33'), ('--jobs', '1.5')):
            result = self.command(str(ROOT / 'tests/run.sh'), *args, '--list')
            self.assertEqual(result.returncode, 2)

    def test_changed_includes_commits_index_worktree_untracked_and_renames(self):
        def git(*args):
            result = self.command('git', '-C', str(self.repo), *args)
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout.strip()
        git('init', '-q', '-b', 'main')
        for name in ('committed', 'staged', 'unstaged', 'old name', 'deleted', 'reversed'):
            (self.repo / name).write_text('original')
        git('add', '.')
        git('-c', 'user.name=Runner Test', '-c', 'user.email=runner@example.invalid', 'commit', '-qm', 'fixture')
        base = git('rev-parse', 'HEAD')
        (self.repo / 'committed').write_text('branch change')
        git('add', 'committed')
        git('-c', 'user.name=Runner Test', '-c', 'user.email=runner@example.invalid', 'commit', '-qm', 'branch')
        (self.repo / 'staged').write_text('index change')
        git('add', 'staged')
        (self.repo / 'reversed').write_text('only in index')
        git('add', 'reversed')
        (self.repo / 'reversed').write_text('original')
        (self.repo / 'unstaged').write_text('worktree change')
        (self.repo / 'new ü file').write_text('untracked')
        (self.repo / 'old name').rename(self.repo / 'new name')
        (self.repo / 'deleted').unlink()
        self.assertEqual(runner.changed_paths(self.repo, base),
                         {'committed', 'staged', 'unstaged', 'new ü file', 'old name', 'new name', 'deleted', 'reversed'})

    def test_environment_and_per_process_directories_preserve_personal_state(self):
        personal = self.base / 'personal'
        personal.mkdir()
        sentinel = personal / 'keep'
        sentinel.write_text('untouched')
        report = self.repo / 'report.jsonl'
        source = '''import json, os
from pathlib import Path
keys = ('HOME','XDG_CONFIG_HOME','XDG_DATA_HOME','XDG_STATE_HOME','XDG_CACHE_HOME','XDG_RUNTIME_DIR','TMPDIR')
paths = {key: os.environ[key] for key in keys}
assert len(set(paths.values())) == len(keys)
assert Path(paths['XDG_RUNTIME_DIR']).stat().st_mode & 0o777 == 0o700
assert not any(k in os.environ for k in ('SSH_CONNECTION','TMUX','KITTY_PID','DBUS_SESSION_BUS_ADDRESS','DISPLAY','WAYLAND_DISPLAY','BASH_ENV','PYTHONPATH','RETRO_WORKSPACE_PANEL','STARSHIP_CONFIG','KONSOLE_DBUS_SERVICE','SHELLOPTS','BASHOPTS','fish_user_paths','VIRTUAL_ENV'))
for value in paths.values():
    target = Path(value) / 'owned'
    target.write_text('isolated')
    assert target.stat().st_mode & 0o077 == 0
with Path('report.jsonl').open('a') as out: out.write(json.dumps(paths) + '\\n')
'''
        first = self.fixture('first.py', source)
        second = self.fixture('second.py', source)
        hostile = {**self.env, **{k: str(personal) for k in ('HOME', 'XDG_CONFIG_HOME', 'XDG_DATA_HOME',
            'XDG_STATE_HOME', 'XDG_CACHE_HOME', 'XDG_RUNTIME_DIR', 'TMPDIR')},
            **{k: 'inherited' for k in ('SSH_CONNECTION', 'TMUX', 'KITTY_PID', 'DBUS_SESSION_BUS_ADDRESS',
                'DISPLAY', 'WAYLAND_DISPLAY', 'BASH_ENV', 'PYTHONPATH', 'RETRO_WORKSPACE_PANEL',
                'STARSHIP_CONFIG', 'KONSOLE_DBUS_SERVICE', 'SHELLOPTS', 'BASHOPTS',
                'fish_user_paths', 'VIRTUAL_ENV')}}
        result = subprocess.run(self.supervisor([first, second]), env=hostile, text=True,
                                capture_output=True, timeout=30, umask=0o002)
        self.assertEqual(result.returncode, 0, result.stderr)
        reports = [json.loads(line) for line in report.read_text().splitlines()]
        self.assertNotEqual(reports[0]['HOME'], reports[1]['HOME'])
        self.assertTrue(all(not Path(value).exists() for item in reports for value in item.values()))
        self.assertEqual(list(personal.iterdir()), [sentinel])
        self.assertEqual(sentinel.read_text(), 'untouched')
        self.assertIn('2 OK, 0 fallidas', result.stdout)

    def test_failures_continue_and_report_first_exit_and_duration(self):
        first = self.fixture('fail.py', 'raise SystemExit(7)\n')
        second = self.fixture('pass.py', 'print("ran after failure")\n')
        result = self.command(*self.supervisor([first, second]))
        self.assertEqual(result.returncode, 7, result.stderr)
        self.assertIn('ran after failure', result.stdout)
        self.assertIn('1 OK, 1 fallidas, 0 pendientes', result.stdout)
        self.assertRegex(result.stdout, r'FAIL tests/fail.py: \d+\.\d{3}s \(exit 7\)')
        result = self.command(*self.supervisor([runner.Test('tests/missing.sh', 'fixture')]))
        self.assertEqual(result.returncode, 127)
        killed = self.fixture('killed.py', 'import os, signal; os.kill(os.getpid(), signal.SIGTERM)\n')
        self.assertEqual(self.command(*self.supervisor([killed])).returncode, 143)

    def test_cleanup_failure_stops_suite_preserves_tree_and_reports_failure(self):
        first = self.fixture('first.py', "import os; from pathlib import Path; Path('home').write_text(os.environ['HOME'])\n")
        second = self.fixture('second.py', "from pathlib import Path; Path('should-not-run').touch()\n")
        command = self.supervisor([first, second])
        command[-1] = command[-1].replace('sys.exit(',
            "runner.cleanup_children = lambda: (_ for _ in ()).throw(RuntimeError('simulated cleanup failure')); sys.exit(")
        result = self.command(*command)
        home = Path((self.repo / 'home').read_text())
        try:
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn('Entorno conservado:', result.stderr)
            self.assertIn('0 OK, 1 fallidas, 1 pendientes', result.stdout)
            self.assertTrue(home.is_dir())
            self.assertFalse((self.repo / 'should-not-run').exists())
        finally:
            shutil.rmtree(home.parent)

    def daemon_fixture(self, name, exit_code=0, wait=False, prefix=''):
        return self.fixture(name, f'''import os, time
from pathlib import Path
pid = os.fork()
if pid == 0:
    os.setsid()
    if os.fork(): os._exit(0)
    with open(os.devnull, 'rb+') as devnull:
        for fd in (0,1,2): os.dup2(devnull.fileno(), fd)
    Path('{prefix}daemon.pid').write_text(str(os.getpid()))
    while True: time.sleep(1)
os.waitpid(pid, 0)
while not Path('{prefix}daemon.pid').exists(): time.sleep(.01)
Path('{prefix}environment-path').write_text(os.environ['HOME'])
{'time.sleep(60)' if wait else f'raise SystemExit({exit_code})'}
''')

    def assert_daemon_cleaned(self, prefix=''):
        pid = int((self.repo / f'{prefix}daemon.pid').read_text())
        self.assertFalse(Path(f'/proc/{pid}').exists(), f'daemon {pid} survived')
        self.assertFalse(Path((self.repo / f'{prefix}environment-path').read_text()).exists())

    def test_daemons_cleaned_on_success_failure_and_timeout(self):
        sentinel = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'], env=self.env)
        self.addCleanup(lambda: (sentinel.terminate(), sentinel.wait()) if sentinel.poll() is None else None)
        for code, wait, expected in ((0, False, 0), (7, False, 7), (0, True, 124)):
            with self.subTest(expected=expected):
                (self.repo / 'daemon.pid').unlink(missing_ok=True)
                test = self.daemon_fixture('daemon.py', code, wait)
                result = self.command(*self.supervisor([test], timeout=0.5 if wait else 10))
                self.assertEqual(result.returncode, expected, result.stderr)
                self.assert_daemon_cleaned()
                self.assertIsNone(sentinel.poll(), 'unrelated process was killed')

    def test_interrupt_cleans_daemons_and_returns_shell_signal_status(self):
        for number in (signal.SIGINT, signal.SIGTERM):
            with self.subTest(signal=number):
                (self.repo / 'daemon.pid').unlink(missing_ok=True)
                (self.repo / 'environment-path').unlink(missing_ok=True)
                test = self.daemon_fixture('interrupt.py', wait=True)
                process = subprocess.Popen(self.supervisor([test]), env=self.env,
                                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                try:
                    until = time.monotonic() + 5
                    while not (self.repo / 'environment-path').exists() and time.monotonic() < until:
                        time.sleep(.01)
                    self.assertTrue((self.repo / 'environment-path').exists())
                    process.send_signal(number)
                    stdout, stderr = process.communicate(timeout=10)
                    self.assertEqual(process.returncode, 128 + number, stderr)
                    self.assertIn('Resumen:', stdout)
                    self.assert_daemon_cleaned()
                finally:
                    if process.poll() is None:
                        process.kill()
                        process.communicate()

    def test_cancellation_during_cleanup_is_remembered(self):
        first = self.fixture('first.py', 'pass\n')
        second = self.fixture('second.py', "from pathlib import Path; Path('should-not-run').touch()\n")
        marker = self.repo / 'cleaning'
        code = (f'original_cleanup = runner.cleanup_children\n'
                f'def slow_cleanup():\n'
                f'    Path({str(marker)!r}).touch()\n'
                f'    __import__("time").sleep(.5)\n'
                f'    original_cleanup()\n'
                f'runner.cleanup_children = slow_cleanup\n')
        command = self.supervisor([first, second])
        command[-1] = command[-1].replace('sys.exit(', f'exec({code!r}); sys.exit(')
        process = subprocess.Popen(command, env=self.env, text=True,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            until = time.monotonic() + 5
            while not marker.exists() and time.monotonic() < until:
                time.sleep(.01)
            self.assertTrue(marker.exists())
            process.send_signal(signal.SIGTERM)
            stdout, stderr = process.communicate(timeout=10)
            self.assertEqual(process.returncode, 143, stderr)
            self.assertIn('0 OK, 1 fallidas, 1 pendientes', stdout)
            self.assertFalse((self.repo / 'should-not-run').exists())
        finally:
            if process.poll() is None:
                process.kill()
                process.communicate()

    @unittest.skipUnless(shutil.which('tmux'), 'Tmux opcional ausente')
    def test_tmux_cleanup_uses_only_owned_descendants(self):
        unrelated = str(self.base / 'unrelated.sock')
        started = self.command('tmux', '-S', unrelated, '-f', '/dev/null',
                               'new-session', '-d', 'sleep 60')
        self.assertEqual(started.returncode, 0, started.stderr)
        self.addCleanup(lambda: self.command('tmux', '-S', unrelated, 'kill-server'))
        test = self.fixture('tmux.py', '''import os, subprocess
from pathlib import Path
socket = str(Path(os.environ['XDG_RUNTIME_DIR']) / 'owned.sock')
subprocess.run(['tmux','-S',socket,'-f','/dev/null','new-session','-d','sleep 60'],check=True)
pid = subprocess.check_output(['tmux','-S',socket,'display-message','-p','#{pid}'],text=True)
Path('daemon.pid').write_text(pid.strip())
Path('environment-path').write_text(os.environ['HOME'])
''')
        result = self.command(*self.supervisor([test]))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_daemon_cleaned()
        self.assertEqual(self.command('tmux', '-S', unrelated, 'has-session').returncode, 0)

    def test_wrapper_does_not_source_inherited_bash_env(self):
        startup = self.base / 'startup.sh'
        marker = self.base / 'sourced'
        startup.write_text(f'touch "{marker}"\n')
        result = subprocess.run([str(ROOT / 'tests/run.sh'), '--list'],
                                env={**self.env, 'BASH_ENV': str(startup)},
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(marker.exists())

    def timed_fixture(self, name, delay=.35, code=0, group='fixture'):
        return self.fixture(name, f'''import json, os, time
from pathlib import Path
print('BEGIN {name}', flush=True)
Path('{name}.start').write_text(str(time.monotonic_ns()))
keys = ('HOME','XDG_CONFIG_HOME','XDG_DATA_HOME','XDG_STATE_HOME','XDG_CACHE_HOME','XDG_RUNTIME_DIR','TMPDIR')
Path('{name}.paths').write_text(json.dumps({{key: os.environ[key] for key in keys}}))
time.sleep({delay!r})
Path('{name}.end').write_text(str(time.monotonic_ns()))
print('END {name}', flush=True)
raise SystemExit({code!r})
''', group)

    def interval(self, test):
        name = Path(test.path).name
        return tuple(int((self.repo / f'{name}.{suffix}').read_text()) for suffix in ('start', 'end'))

    def test_parallel_bound_default_serial_and_independent_environments(self):
        for jobs in (1, 2):
            with self.subTest(jobs=jobs):
                tests = [self.timed_fixture(f'j{jobs}_{n}.py') for n in range(4)]
                result = self.command(*self.supervisor(tests, jobs=jobs))
                self.assertEqual(result.returncode, 0, result.stderr)
                events = sorted(event for test in tests for event in
                                ((self.interval(test)[0], 1), (self.interval(test)[1], -1)))
                running = maximum = 0
                homes = []
                for _, change in events:
                    running += change
                    maximum = max(maximum, running)
                self.assertEqual(maximum, jobs)
                for test in tests:
                    name = Path(test.path).name
                    self.assertIn(f'BEGIN {name}\nEND {name}\n', result.stdout)
                    paths = json.loads((self.repo / f'{name}.paths').read_text())
                    homes.append(paths['HOME'])
                    self.assertTrue(all(not Path(path).exists() for path in paths.values()))
                self.assertEqual(len(set(homes)), len(tests))
                self.assertIn('4 OK, 0 fallidas', result.stdout)

    def test_exclusive_benchmarks_and_experience_limit_with_synthetic_scripts(self):
        tests = [self.timed_fixture('ordinary.py'),
                 self.timed_fixture('animation.py', group='experience'),
                 self.timed_fixture('audio.py', group='experience'),
                 self.timed_fixture('other.py'),
                 self.timed_fixture('benchmark.py', group='performance'),
                 self.timed_fixture('settings.py', group='settings'),
                 self.timed_fixture('last.py')]
        result = self.command(*self.supervisor(tests, jobs=3))
        self.assertEqual(result.returncode, 0, result.stderr)
        def overlaps(left, right):
            a, b = self.interval(left), self.interval(right)
            return max(a[0], b[0]) < min(a[1], b[1])
        self.assertFalse(overlaps(tests[1], tests[2]))
        for exclusive in tests[4:6]:
            for other in tests:
                if other != exclusive:
                    self.assertFalse(overlaps(exclusive, other), (exclusive, other))
        self.assertIn('7 OK, 0 fallidas', result.stdout)

    def test_parallel_failures_keep_inventory_order_and_continue(self):
        tests = [self.timed_fixture('slow_failure.py', delay=.4, code=7),
                 self.timed_fixture('fast_failure.py', delay=.05, code=9),
                 self.timed_fixture('success.py', delay=.05)]
        result = self.command(*self.supervisor(tests, jobs=2))
        self.assertEqual(result.returncode, 7, result.stderr)
        self.assertIn('1 OK, 2 fallidas, 0 pendientes', result.stdout)
        self.assertTrue((self.repo / 'success.py.end').exists())

    def test_parallel_timeout_does_not_kill_peer(self):
        slow = self.daemon_fixture('timeout.py', wait=True)
        peer = self.timed_fixture('peer.py', delay=.25)
        result = self.command(*self.supervisor([slow, peer], timeout=.6, jobs=2))
        self.assertEqual(result.returncode, 124, result.stderr)
        self.assert_daemon_cleaned()
        self.assertTrue((self.repo / 'peer.py.end').exists())
        self.assertIn('1 OK, 1 fallidas, 0 pendientes', result.stdout)

    def test_parallel_cancellation_cleans_every_worker_and_stops_queue(self):
        for number in (signal.SIGINT, signal.SIGTERM):
            with self.subTest(signal=number):
                for prefix in ('a-', 'b-'):
                    (self.repo / f'{prefix}environment-path').unlink(missing_ok=True)
                    (self.repo / f'{prefix}daemon.pid').unlink(missing_ok=True)
                tests = [self.daemon_fixture('a.py', wait=True, prefix='a-'),
                         self.daemon_fixture('b.py', wait=True, prefix='b-'),
                         self.timed_fixture('queued.py')]
                process = subprocess.Popen(self.supervisor(tests, jobs=2), env=self.env,
                                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                try:
                    until = time.monotonic() + 5
                    while not all((self.repo / f'{p}environment-path').exists() for p in ('a-', 'b-')):
                        self.assertLess(time.monotonic(), until, 'workers did not start')
                        time.sleep(.01)
                    process.send_signal(number)
                    stdout, stderr = process.communicate(timeout=15)
                    self.assertEqual(process.returncode, 128 + number, stderr)
                    for prefix in ('a-', 'b-'):
                        self.assert_daemon_cleaned(prefix)
                    self.assertFalse((self.repo / 'queued.py.start').exists())
                    self.assertIn('1 pendientes', stdout)
                finally:
                    if process.poll() is None:
                        process.kill()
                        process.communicate()

    def test_crashed_worker_adopts_orphan_and_cleans_environment(self):
        broken = self.fixture('crash.py', '''import os, signal, time
from pathlib import Path
Path('orphan.pid').write_text(str(os.getpid()))
Path('orphan.home').write_text(os.environ['HOME'])
os.kill(os.getppid(), signal.SIGKILL)
time.sleep(60)
''')
        peer = self.timed_fixture('peer.py')
        result = self.command(*self.supervisor([broken, peer], jobs=2))
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(Path('/proc/' + (self.repo / 'orphan.pid').read_text()).exists())
        self.assertFalse(Path((self.repo / 'orphan.home').read_text()).exists())
        self.assertIn('supervisor sin informe válido', result.stderr)

    @unittest.skipUnless(shutil.which('tmux'), 'Tmux opcional ausente')
    def test_parallel_tmux_servers_and_cleanup_are_independent(self):
        unrelated = str(self.base / 'unrelated.sock')
        started = self.command('tmux', '-S', unrelated, '-f', '/dev/null', 'new-session', '-d', 'sleep 60')
        self.assertEqual(started.returncode, 0, started.stderr)
        self.addCleanup(lambda: self.command('tmux', '-S', unrelated, 'kill-server'))
        tests = []
        for index in range(3):
            tests.append(self.fixture(f'tmux{index}.py', f'''import os, subprocess, time
from pathlib import Path
socket = str(Path(os.environ['XDG_RUNTIME_DIR']) / 'owned.sock')
subprocess.run(['tmux','-S',socket,'-f','/dev/null','new-session','-d','sleep 60'],check=True)
pid = subprocess.check_output(['tmux','-S',socket,'display-message','-p','#{{pid}}'],text=True)
Path('tmux{index}.pid').write_text(pid.strip())
Path('tmux{index}.socket').write_text(socket)
time.sleep({.2 + index * .2!r})
subprocess.run(['tmux','-S',socket,'has-session'],check=True)
Path('tmux{index}.done').touch()
'''))
        result = self.command(*self.supervisor(tests, jobs=3))
        self.assertEqual(result.returncode, 0, result.stderr)
        sockets = []
        for index in range(3):
            sockets.append((self.repo / f'tmux{index}.socket').read_text())
            self.assertFalse(Path('/proc/' + (self.repo / f'tmux{index}.pid').read_text()).exists())
            self.assertFalse(Path(sockets[-1]).exists())
            self.assertTrue((self.repo / f'tmux{index}.done').exists())
        self.assertEqual(len(set(sockets)), 3)
        self.assertEqual(self.command('tmux', '-S', unrelated, 'has-session').returncode, 0)

    def test_workflow_keeps_two_full_checks_and_release_call(self):
        workflow = (ROOT / '.github/workflows/tests.yml').read_text()
        self.assertEqual(workflow.count('run: ./tests/run.sh --full'), 2)
        self.assertEqual(workflow.count('run: ./tests/run.sh --full --jobs 2'), 2)
        self.assertIn('  debian-13:', workflow)
        self.assertIn('  arch-linux:', workflow)
        self.assertIn('  push:\n    branches: [main]\n  pull_request:', workflow)
        self.assertIn('  workflow_call:', workflow)
        self.assertIn('github.run_id, github.run_attempt', workflow)
        self.assertIn("cancel-in-progress: ${{ github.event_name == 'pull_request' || github.event_name == 'push' }}", workflow)
        release = (ROOT / '.github/workflows/release.yml').read_text()
        self.assertIn('uses: ./.github/workflows/tests.yml', release)
        self.assertIn('ref: ${{ needs.validate.outputs.commit }}', release)


if __name__ == '__main__':
    unittest.main()
