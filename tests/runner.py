#!/usr/bin/env python3
"""Sequential Linux test runner. No production modules are imported here."""
import argparse
import ctypes
from dataclasses import dataclass
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Test:
    path: str
    group: str
    quick: bool = False


def inventory(root=ROOT):
    records = json.loads((root / 'tests/inventory.json').read_text())
    tests = []
    for record in records:
        if set(record) != {'path', 'group', 'quick'}:
            raise ValueError('Campos inválidos en el inventario')
        path = Path(record['path'])
        if (path.parent != Path('tests') or path.suffix not in ('.sh', '.py')
                or not isinstance(record['group'], str) or not record['group']
                or type(record['quick']) is not bool
                or not (root / path).is_file() or (root / path).is_symlink()):
            raise ValueError(f'Entrada inválida: {record}')
        tests.append(Test(**record))
    if not tests or len({test.path for test in tests}) != len(tests):
        raise ValueError('Inventario vacío o duplicado')
    return tests


def clean_environment(base, inherited=None):
    """Keep tool discovery/locales; detach configuration and desktop sessions."""
    inherited = os.environ if inherited is None else inherited
    prefixes = ('XDG_', 'RETRO_', 'STARSHIP_', 'SSH_', 'KITTY_', 'KONSOLE_',
                'DBUS_', 'GIT_', 'PYTHON', 'BASH_FUNC_', 'VTE_', 'WEZTERM_',
                'FISH_', 'fish_', 'CONDA_', 'PYENV_')
    excluded = {'HOME', 'TMPDIR', 'TMP', 'TEMP', 'BASH_ENV', 'ENV', 'CDPATH',
                'SHELLOPTS', 'BASHOPTS', 'BASH_XTRACEFD', 'PROMPT_COMMAND',
                'PS1', 'PS2', 'PS4', 'INPUTRC', 'VIRTUAL_ENV',
                'TMUX', 'TMUX_PANE', 'DISPLAY', 'WAYLAND_DISPLAY', 'XAUTHORITY',
                'SESSION_MANAGER', 'DESKTOP_SESSION', 'TERM_PROGRAM',
                'TERM_PROGRAM_VERSION', 'WINDOWID', 'GPG_AGENT_INFO',
                'FISH_HISTORY', 'fish_history', 'ZDOTDIR', 'ZELLIJ', 'ZELLIJ_SESSION_NAME'}
    env = {key: value for key, value in inherited.items()
           if key not in excluded and not key.startswith(prefixes)}
    locations = {'HOME': 'home', 'XDG_CONFIG_HOME': 'config', 'XDG_DATA_HOME': 'data',
                 'XDG_STATE_HOME': 'state', 'XDG_CACHE_HOME': 'cache',
                 'XDG_RUNTIME_DIR': 'runtime', 'TMPDIR': 'tmp'}
    for key, name in locations.items():
        directory = base / name
        directory.mkdir(mode=0o700)
        env[key] = str(directory)
    env.update(SHELL='/bin/bash', PYTHONDONTWRITEBYTECODE='1',
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
    return env


def git(root, *arguments):
    # Selection must not consult personal Git configuration or injected Git env.
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
    return subprocess.check_output(['git', '-c', f'safe.directory={root}', '-C', str(root),
                                    *arguments], env=env, stderr=subprocess.PIPE)


def changed_paths(root, base):
    ancestor = git(root, 'merge-base', base, 'HEAD').decode().strip()
    # Include the index separately: an unstaged reversal can hide a staged edit.
    # no-renames retains both paths so moved/deleted dependencies remain visible.
    tracked = git(root, 'diff', '--no-ext-diff', '--no-renames', '--name-only', '-z', ancestor, '--')
    staged = git(root, 'diff', '--no-ext-diff', '--no-renames', '--name-only', '-z', '--cached', ancestor, '--')
    untracked = git(root, 'ls-files', '--others', '--exclude-standard', '-z')
    return {os.fsdecode(path) for path in (tracked + staged + untracked).split(b'\0') if path}


def changed_selection(tests, paths):
    selected = {test.path for test in tests if test.quick}
    known = {test.path for test in tests}
    # Shared state/schema/install/Fish/theme code can affect every integration.
    # Narrow mappings only cover leaf tools, including their end-to-end consumers.
    leaves = {
        'scripts/clipboard.py': {'workspace', 'ui'},
        'scripts/search.py': {'workspace', 'ui'},
        'scripts/benchmark.py': {'performance', 'settings'},
        'scripts/benchmark.sh': {'performance', 'settings'},
        'scripts/release.py': {'release'},
    }
    for path in sorted(paths):
        if path in known:
            selected.add(path)
            if path == 'tests/test-portable-recovery.py':
                selected.add('tests/test-recovery-review.py')
        elif path == 'tests/test-palettes.py':
            selected.add('tests/check-syntax.sh')
        elif path in leaves:
            selected.update(test.path for test in tests if test.group in leaves[path])
        elif (path in ('README.md', 'README.en.md', 'CHANGELOG.md', 'LICENSE')
              or (path.startswith('docs/') and Path(path).suffix == '.md')):
            selected.update(test.path for test in tests if test.group == 'release')
        else:
            return list(tests), f'Cobertura completa: ruta compartida o desconocida ({path!r})'
    return [test for test in tests if test.path in selected], 'Dependencias conocidas + comprobaciones quick'


class Interrupted(BaseException):
    def __init__(self, number):
        self.number = number


def subreaper():
    # Tmux and other double-forked children may escape process groups. Linux
    # reparents these descendants to this runner, rather than the user's init.
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(36, 1, 0, 0, 0) != 0:  # PR_SET_CHILD_SUBREAPER
        raise OSError(ctypes.get_errno(), 'No se pudo aislar la limpieza de hijos')


def descendants():
    rows = {}
    for entry in Path('/proc').iterdir():
        if not entry.name.isdecimal():
            continue
        try:
            fields = (entry / 'stat').read_text().rpartition(') ')[2].split()
            rows[int(entry.name)] = (int(fields[1]), fields[19])  # parent, start time
        except (OSError, IndexError, ValueError):
            continue
    owned = {os.getpid()}
    while True:
        children = {pid for pid, (parent, _) in rows.items() if parent in owned}
        if children <= owned:
            break
        owned.update(children)
    return {pid: rows[pid][1] for pid in owned if pid != os.getpid()}


def cleanup_children():
    """Signal only our descendants, including adopted daemons; never global Tmux."""
    for number, grace in ((signal.SIGTERM, 0.5), (signal.SIGKILL, 1.5)):
        until = time.monotonic() + grace
        while True:
            children = descendants()
            if not children:
                return
            for pid, started in children.items():
                try:
                    current = Path(f'/proc/{pid}/stat').read_text().rpartition(') ')[2].split()
                    if current[19] == started:
                        os.kill(pid, number)
                except (ProcessLookupError, FileNotFoundError):
                    pass
            # Popen's direct child has already been waited for by run_selected.
            while True:
                try:
                    if os.waitpid(-1, os.WNOHANG)[0] == 0:
                        break
                except ChildProcessError:
                    break
            if time.monotonic() >= until:
                break
            time.sleep(0.02)
    if descendants():
        raise RuntimeError('Quedan hijos vivos; se conserva el entorno temporal')


def run_selected(tests, root=ROOT, timeout=600):
    subreaper()
    previous = {}
    interrupted = None
    def interrupt(number, _frame):
        raise Interrupted(number)
    def defer_interrupt(number, _frame):
        nonlocal interrupted
        interrupted = number
    for number in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        previous[number] = signal.signal(number, interrupt)
    results = []
    total = time.monotonic()
    try:
        for test in tests:
            print(f'RUN {test.path} [{test.group}]', flush=True)
            started = time.monotonic()
            # Ignore inherited TMPDIR: the enclosing tree is private even when
            # callers supply personal or untrusted cache/runtime directories.
            base = Path(tempfile.mkdtemp(prefix='retro-suite-', dir='/tmp'))
            process = None
            code = 1
            cleaned = False
            cleanup_failed = False
            try:
                env = clean_environment(base)
                script = root / test.path
                command = [sys.executable, '-B', str(script)] if script.suffix == '.py' else [str(script)]
                process = subprocess.Popen(command, cwd=root, env=env,
                                           start_new_session=True, umask=0o077)
                try:
                    code = process.wait(timeout=timeout)
                    if code < 0:
                        code = 128 - code
                except subprocess.TimeoutExpired:
                    code = 124
                    print(f'TIMEOUT {test.path} ({timeout:g}s)', flush=True)
                except Interrupted as error:
                    interrupted = error.number
                    code = 128 + error.number
            except Interrupted as error:
                interrupted = error.number
                code = 128 + error.number
            except OSError as error:
                code = 127
                print(f'ERROR {test.path}: {error}', file=sys.stderr, flush=True)
            finally:
                # Remember cancellation during cleanup without interrupting it.
                for number in previous:
                    signal.signal(number, defer_interrupt)
                try:
                    if process is not None and process.poll() is None:
                        process.terminate()
                        try:
                            process.wait(timeout=0.5)
                        except subprocess.TimeoutExpired:
                            process.kill()
                            process.wait(timeout=2)
                    cleanup_children()
                    cleaned = True
                except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
                    cleanup_failed = True
                    code = code or 1
                    print(f'ERROR limpieza {test.path}: {error}', file=sys.stderr, flush=True)
                finally:
                    if cleaned:
                        try:
                            shutil.rmtree(base)
                        except OSError as error:
                            cleanup_failed = True
                            code = code or 1
                            print(f'ERROR limpieza {test.path}: {error}', file=sys.stderr, flush=True)
                    if cleanup_failed:
                        print(f'Entorno conservado: {base}', file=sys.stderr)
                    for number in previous:
                        signal.signal(number, interrupt)
            if interrupted is not None:
                code = 128 + interrupted
            elapsed = time.monotonic() - started
            results.append((test.path, code, elapsed))
            print(f'{"PASS" if code == 0 else "FAIL"} {test.path}: {elapsed:.3f}s (exit {code})', flush=True)
            if interrupted is not None or cleanup_failed:
                break
    except Interrupted as error:
        interrupted = error.number
    finally:
        for number, handler in previous.items():
            signal.signal(number, handler)
        passed = sum(code == 0 for _, code, _ in results)
        print(f'Resumen: {passed} OK, {len(results) - passed} fallidas, '
              f'{len(tests) - len(results)} pendientes; {time.monotonic() - total:.3f}s', flush=True)
    return (128 + interrupted if interrupted is not None
            else next((code for _, code, _ in results if code), 0))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--quick', action='store_true', help='Comprobaciones rápidas y ciclo de instalación')
    modes.add_argument('--changed', nargs='?', const='origin/main', metavar='BASE',
                       help='Dependencias del diff desde merge-base; incluye cambios locales y nuevos')
    modes.add_argument('--group', action='append', metavar='NOMBRE', help='Grupo; se puede repetir')
    modes.add_argument('--full', action='store_true', help='Suite CI completa (predeterminado)')
    parser.add_argument('--list', action='store_true', help='Mostrar selección sin ejecutarla')
    parser.add_argument('--timeout', type=float, default=600, metavar='SEGUNDOS', help='Límite por prueba (600)')
    args = parser.parse_args(argv)
    if not 0 < args.timeout < float('inf'):
        parser.error('--timeout debe ser positivo y finito')
    tests = inventory()
    reason = 'Suite completa'
    if args.quick:
        tests = [test for test in tests if test.quick]
        reason = 'Comprobaciones quick'
    elif args.group:
        groups = {test.group for test in tests}
        if set(args.group) - groups:
            parser.error('Grupos disponibles: ' + ', '.join(sorted(groups)))
        tests = [test for test in tests if test.group in args.group]
        reason = 'Grupos: ' + ', '.join(args.group)
    elif args.changed is not None:
        try:
            tests, reason = changed_selection(tests, changed_paths(ROOT, args.changed))
        except (subprocess.CalledProcessError, OSError):
            reason = 'Cobertura completa: no se pudo resolver el diff/base'
    print(f'{reason}: {len(tests)} pruebas', flush=True)
    if args.list:
        for test in tests:
            print(f'{test.path}\t{test.group}' + ('\tquick' if test.quick else ''))
        return 0
    return run_selected(tests, timeout=args.timeout)


if __name__ == '__main__':
    sys.exit(main())
