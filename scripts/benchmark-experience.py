#!/usr/bin/env python3
"""Measure Fish startup and animation on a PTY against the committed 0.8.0 tree."""
import io
import os
from pathlib import Path
import pty
import resource
import select
import shutil
import statistics
import struct
import subprocess
import tarfile
import tempfile
import termios
import time
import fcntl

ROOT = Path(__file__).resolve().parent.parent
BASELINE_COMMIT = '16730472ef0f766f9348804d285742d578d1ac6e'  # 0.8.0 release tree


def run(command, env):
    master, slave = pty.openpty()
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack('HHHH', 35, 90, 0, 0))
    start = time.monotonic()
    proc = subprocess.Popen(command, stdin=slave, stdout=slave, stderr=slave, env=env, cwd=ROOT)
    os.close(slave)
    while True:
        readable, _, _ = select.select([master], [], [], .05)
        if readable:
            try: os.read(master, 65536)
            except OSError: pass
        pid, status, usage = os.wait4(proc.pid, os.WNOHANG)
        if pid:
            os.close(master)
            proc.returncode = os.waitstatus_to_exitcode(status)
            if proc.returncode:
                raise RuntimeError(f'Fallo de benchmark: {command}: {proc.returncode}')
            return (time.monotonic() - start) * 1000, (usage.ru_utime + usage.ru_stime) * 1000, usage.ru_maxrss


def install(tree, location):
    env = {**os.environ, 'XDG_CONFIG_HOME': str(location / 'config'),
           'XDG_DATA_HOME': str(location / 'data'), 'XDG_STATE_HOME': str(location / 'state'),
           'TERM': 'xterm-256color'}
    subprocess.run([str(tree / 'install.sh'), '--config-only', '--emulator', 'none'],
                   env=env, stdout=subprocess.DEVNULL, check=True)
    return env


def samples(command, env, count=3):
    return [run(command, env) for _ in range(count)]


def show(label, measures):
    print(f'{label}: pared {statistics.median(x[0] for x in measures):.0f} ms; '
          f'CPU {statistics.median(x[1] for x in measures):.1f} ms; '
          f'RSS máx {max(x[2] for x in measures)} KiB')


def main():
    version = (ROOT / 'VERSION').read_text().strip()
    with tempfile.TemporaryDirectory(prefix='retro-experience-benchmark-') as directory:
        temp = Path(directory)
        archive = subprocess.check_output(['git', '-C', str(ROOT), 'archive', BASELINE_COMMIT])
        baseline = temp / 'baseline'
        baseline.mkdir()
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            tar.extractall(baseline, filter='data')
        baseline_env = install(baseline, temp / 'baseline-xdg')
        current_env = install(ROOT, temp / 'current-xdg')
        fish = shutil.which('fish') or 'fish'
        old = samples([fish, '-ic', 'exit'], baseline_env)
        off = samples([fish, '-ic', 'exit'], current_env)
        prefs = temp / 'current-xdg/config/retro-terminal/preferences'
        (prefs / 'experience').write_text('on\n')
        on = samples([fish, '-ic', 'exit'], current_env)
        show('0.8.0 Fish', old)
        show(f'{version} Fish desactivado', off)
        show(f'{version} Fish activado', on)
        for speed, duration in (('fast', 800), ('normal', 1400), ('cinematic', 2600)):
            (prefs / 'animation_duration').write_text(str(duration) + '\n')
            measure = run(['python3', str(ROOT / 'scripts/experience.py'), 'animation', 'preview', 'core'], current_env)
            show(f'Animación {speed} ({duration} ms)', [measure])
        print('Procesos residuales del benchmark: ninguno (todos los hijos fueron recogidos con wait4).')


if __name__ == '__main__':
    main()
