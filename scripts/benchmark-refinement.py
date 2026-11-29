#!/usr/bin/env python3
"""Compare two checkouts with identical temporary XDG environments."""
import argparse
import os
from pathlib import Path
import statistics
import subprocess
import tempfile
import time


def measure(root, count):
    with tempfile.TemporaryDirectory(prefix='retro-benchmark-') as temporary:
        base = Path(temporary)
        home = base / 'home'
        home.mkdir()
        env = {**os.environ, 'HOME': str(home), 'XDG_CONFIG_HOME': str(base / 'config'),
               'XDG_STATE_HOME': str(base / 'state'), 'XDG_DATA_HOME': str(base / 'data'),
               'XDG_CACHE_HOME': str(base / 'cache'), 'TERM': 'dumb'}
        for key in ('STARSHIP_SESSION_KEY', 'STARSHIP_CONFIG', 'RETRO_WORKSPACE_PANEL'):
            env.pop(key, None)
        subprocess.run([str(root / 'install.sh'), '--config-only', '--minimal', '--emulator', 'none'],
                       env=env, capture_output=True, check=True)
        samples = []
        for _ in range(count):
            start = time.perf_counter_ns()
            subprocess.run(['fish', '-ic', 'exit'], env=env, cwd=home,
                           capture_output=True, check=True)
            samples.append((time.perf_counter_ns() - start) / 1_000_000)
        return statistics.median(samples), min(samples)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--samples', type=int, default=9)
    args = parser.parse_args()
    if not 1 <= args.samples <= 100:
        parser.error('Usa entre 1 y 100 muestras')
    for label, root in (('base', args.baseline), ('candidato', args.candidate)):
        median, minimum = measure(root.resolve(), args.samples)
        print(f'{label}: mediana {median:.1f} ms; mínimo {minimum:.1f} ms; {args.samples} muestras')


if __name__ == '__main__':
    main()
