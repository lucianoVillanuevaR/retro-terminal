#!/usr/bin/env python3
"""Read-only local timings, with optional isolated checkout comparison."""
import argparse
import fcntl
import os
from pathlib import Path
import pty
import re
import select
import shutil
import statistics
import struct
import subprocess
import tempfile
import termios
import time

ROOT = Path(__file__).resolve().parent.parent


def isolated_env(base):
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(('RETRO_', 'STARSHIP_', 'SSH_', 'KITTY_', 'KONSOLE_', 'XDG_'))
           and key not in ('TMUX', 'TMUX_PANE')}
    env.update(HOME=str(base / 'home'), XDG_CONFIG_HOME=str(base / 'config'),
               XDG_STATE_HOME=str(base / 'state'), XDG_DATA_HOME=str(base / 'data'),
               XDG_CACHE_HOME=str(base / 'cache'))
    return env


def sample(command, env, cwd, *, terminal=False):
    start = time.perf_counter_ns()
    env = {**env, 'PWD': str(cwd)}
    master, slave = pty.openpty() if terminal else (None, os.open(os.devnull, os.O_RDWR))
    if terminal:
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack('HHHH', 32, 80, 0, 0))
    pid = os.fork()
    if pid == 0:
        try:
            if master is not None:
                os.close(master)
            os.chdir(cwd)
            for stream in (0, 1, 2):
                os.dup2(slave, stream)
            os.close(slave)
            os.execvpe(command[0], command, env)
        except BaseException:
            os._exit(127)
    os.close(slave)
    try:
        if master is None:
            _, status, usage = os.wait4(pid, 0)
        else:
            while True:
                done, status, usage = os.wait4(pid, os.WNOHANG)
                if done:
                    break
                if (time.perf_counter_ns() - start) > 15_000_000_000:
                    os.kill(pid, 9)
                    os.waitpid(pid, 0)
                    raise TimeoutError(f'Tiempo agotado: {command[0]}')
                ready, _, _ = select.select([master], [], [], .05)
                if ready:
                    try:
                        os.read(master, 65536)
                    except OSError:
                        pass
    finally:
        if master is not None:
            os.close(master)
    elapsed = (time.perf_counter_ns() - start) / 1_000_000
    if not os.WIFEXITED(status) or os.WEXITSTATUS(status):
        raise RuntimeError(f'Falló {command[0]} (estado {status})')
    return elapsed, usage.ru_maxrss


def stats(values):
    ordered = sorted(values)
    return (statistics.median(ordered), ordered[0], ordered[-1],
            ordered[max(0, (95 * len(ordered) + 99) // 100 - 1)])


def print_samples(label, command, env, cwd, count, *, terminal=False):
    measured = [sample(command, env, cwd, terminal=terminal) for _ in range(count)]
    median, minimum, maximum, p95 = stats([row[0] for row in measured])
    rss = statistics.median([row[1] for row in measured])
    print(f'{label}: mediana {median:.1f} ms; mín {minimum:.1f}; máx {maximum:.1f}; p95 {p95:.1f}; '
          + f'RSS máx mediana {rss:.0f} KiB')
    return median


def repository(path, files):
    path.mkdir()
    subprocess.run(['git', 'init', '-q', str(path)], check=True, capture_output=True)
    for index in range(files):
        (path / f'file-{index:04}.txt').write_text(f'{index}\n')
    subprocess.run(['git', '-C', str(path), 'add', '.'], check=True, capture_output=True)


def one(root, env, count, base):
    config = Path(env['XDG_CONFIG_HOME']) / 'retro-terminal/current/starship.toml'
    if not config.is_file():
        config = root / 'themes/retro-dark/starship.toml'
    env = {**env, 'STARSHIP_CONFIG': str(config), 'TERM': 'xterm-256color'}
    for key in ('SSH_CONNECTION', 'SSH_CLIENT', 'SSH_TTY'):
        env.pop(key, None)
    outside = base / 'outside'
    small = base / 'small'
    large = base / 'large'
    outside.mkdir()
    repository(small, 10)
    repository(large, 1200)
    results = {}
    print('Memoria: wait4 mide el RSS máximo del proceso lanzado (Fish, Starship, zoxide o fzf); no suma hijos.')
    for label, command in [('Inicio Fish interactivo', ['fish', '-ic', 'exit']),
                           ('Starship init', ['starship', 'init', 'fish']),
                           ('zoxide init', ['zoxide', 'init', 'fish']),
                           ('fzf init', ['fzf', '--fish'])]:
        if shutil.which(command[0]):
            results[label] = print_samples(label, command, env, outside, count)
    for label, cwd, ssh in [('Prompt fuera de Git', outside, False),
                            ('Prompt Git pequeño', small, False),
                            ('Prompt Git grande (1200 archivos)', large, False),
                            ('Prompt SSH simulado', small, True)]:
        scenario = {**env, **({'SSH_CONNECTION': '192.0.2.1 1234 192.0.2.2 22'} if ssh else {})}
        results[label] = print_samples(label, ['starship', 'prompt'], scenario, cwd, count)
        timing = subprocess.run(['starship', 'timings'], cwd=cwd, env={**scenario, 'PWD': str(cwd)},
                                capture_output=True, text=True, check=True)
        rows = [re.sub(r'\x1b\[[0-9;]*m', '', line.split(' - "', 1)[0]).strip()
                for line in timing.stdout.splitlines()
                if re.match(r'^\s*[a-z_]+\s+-\s+(?:<1|\d+)ms', line)]
        print('  Módulos Starship: ' + ('; '.join(rows) if rows else 'sin módulos medidos'))
    # A real TTY is necessary to exercise Experience. The elapsed time includes visual duration.
    prefs = Path(env['XDG_CONFIG_HOME']) / 'retro-terminal/preferences'
    if prefs.is_dir():
        preference = prefs / 'experience'
        previous = preference.read_bytes() if preference.is_file() and not preference.is_symlink() else None
        try:
            preference.write_text('off\n')
            print_samples('Inicio Experience desactivado', ['fish', '-ic', 'exit'], env, outside, min(count, 3), terminal=True)
            preference.write_text('on\n')
            print_samples('Inicio Experience activado', ['fish', '-ic', 'exit'], env, outside, min(count, 3), terminal=True)
        finally:
            if previous is None:
                preference.unlink(missing_ok=True)
            else:
                preference.write_bytes(previous)
    bottleneck = max(results, key=results.get)
    print(f'Cuello de botella medido: {bottleneck} ({results[bottleneck]:.1f} ms de mediana).')
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('samples', nargs='?', type=int, default=5)
    parser.add_argument('--compare', nargs=2, type=Path, metavar=('BASE', 'CANDIDATO'))
    args = parser.parse_args()
    if not 1 <= args.samples <= 20:
        parser.error('Usa entre 1 y 20 muestras')
    if args.compare:
        for label, root in zip(('base', 'candidato'), args.compare):
            with tempfile.TemporaryDirectory(prefix='retro-benchmark-') as temporary:
                base = Path(temporary)
                home = base / 'home'
                home.mkdir()
                env = isolated_env(base)
                for key in ('STARSHIP_CONFIG', 'RETRO_WORKSPACE_PANEL', 'RETRO_EXPERIENCE_SEEN'):
                    env.pop(key, None)
                subprocess.run([str(root.resolve() / 'install.sh'), '--config-only', '--minimal', '--emulator', 'none'],
                               env=env, capture_output=True, check=True)
                print(f'\n{label}: {root.resolve()}')
                one(root.resolve(), env, args.samples, base)
    else:
        with tempfile.TemporaryDirectory(prefix='retro-benchmark-') as temporary:
            base = Path(temporary)
            home = base / 'home'
            home.mkdir()
            env = isolated_env(base)
            for key in ('STARSHIP_CONFIG', 'RETRO_WORKSPACE_PANEL', 'RETRO_EXPERIENCE_SEEN'):
                env.pop(key, None)
            subprocess.run([str(ROOT / 'install.sh'), '--config-only', '--minimal', '--emulator', 'none'],
                           env=env, capture_output=True, check=True)
            one(ROOT, env, args.samples, base)


if __name__ == '__main__':
    main()
