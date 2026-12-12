#!/usr/bin/env python3
"""Validate a release version and build tracked source; never tag or publish."""
import argparse
import gzip
import hashlib
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
VERSION = re.compile(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-rc\.([1-9][0-9]*))?\Z')


def validate(tag, version):
    if not VERSION.fullmatch(version) or tag != 'v' + version:
        raise ValueError('El tag debe ser vVERSION; solo se admiten X.Y.Z o X.Y.Z-rc.N')
    return '-rc.' in version


def build(root, output, tag):
    version = (root / 'VERSION').read_text().strip()
    prerelease = validate(tag, version)
    changelog = (root / 'CHANGELOG.md').read_text()
    match = re.search(r'^## ' + re.escape(version) + r'(?: - [^\n]+)?\n(.*?)(?=^## |\Z)', changelog, re.M | re.S)
    if not match or not match[1].strip():
        raise ValueError('Faltan notas específicas de VERSION en CHANGELOG.md')
    subprocess.run(['git', '-C', str(root), 'diff', '--quiet', 'HEAD', '--',
                    'VERSION', 'CHANGELOG.md'], check=True)
    output.mkdir(parents=True, exist_ok=False)
    filename = f'retro-terminal-{version}.tar.gz'
    archive = subprocess.check_output(['git', '-C', str(root), 'archive', '--format=tar',
                                       f'--prefix=retro-terminal-{version}/', 'HEAD'])
    payload = gzip.compress(archive, mtime=0)
    (output / filename).write_bytes(payload)
    (output / 'SHA256SUMS').write_text(f'{hashlib.sha256(payload).hexdigest()}  {filename}\n')
    (output / 'release-notes.md').write_text(f'# Retro Terminal {version}\n\n' + match[1].strip() +
        '\n\nArchivo fuente sin dependencias ni fuentes empaquetadas. Para retro-update conserva un clon Git; '
        'el tarball permite instalar pero no actualizar mediante Git.\n')
    return prerelease


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tag')
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    try:
        build(ROOT, args.output, args.tag)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f'Error: {exc}\n')


if __name__ == '__main__':
    main()
