#!/usr/bin/env python3
"""Select a managed Retro Terminal theme without changing repository files."""
import os
from pathlib import Path
import sys
import tomllib

ROOT = Path(__file__).resolve().parent.parent
CONFIG_HOME = Path(os.environ.get('XDG_CONFIG_HOME', str(Path.home() / '.config')))
STATE_HOME = Path(os.environ.get('XDG_STATE_HOME', str(Path.home() / '.local/state')))
CURRENT = CONFIG_HOME / 'retro-terminal/current'
MANIFEST = STATE_HOME / 'retro-terminal/managed.tsv'
CHOICES = ('dark', 'amber', 'forest', 'midnight')
ANSI = ('black', 'red', 'green', 'yellow', 'blue', 'magenta', 'cyan', 'white',
        'bright_black', 'bright_red', 'bright_green', 'bright_yellow',
        'bright_blue', 'bright_magenta', 'bright_cyan', 'bright_white')


def managed():
    if not CURRENT.is_symlink() or not MANIFEST.is_file():
        return False
    if not any(row.split('\t', 1)[0] == str(CURRENT) for row in MANIFEST.read_text().splitlines()):
        return False
    try:
        target = CURRENT.resolve(strict=True)
    except (FileNotFoundError, RuntimeError):
        return False
    return target.parent == ROOT / 'themes' and target.name in ('retro-' + x for x in CHOICES)


def emit_kitty_colors(palette):
    if not (sys.stdout.isatty() and os.environ.get('KITTY_WINDOW_ID')):
        return
    out = sys.stdout
    for index, key in enumerate(ANSI):
        out.write(f'\x1b]4;{index};{palette[key]}\x07')
    for code, key in ((10, 'foreground'), (11, 'background'), (12, 'yellow')):
        out.write(f'\x1b]{code};{palette[key]}\x07')
    out.flush()


def select(name):
    if name not in CHOICES:
        raise SystemExit('Tema desconocido. Usa: retro-theme list')
    if not managed():
        raise SystemExit('La selección de tema no está gestionada por Retro Terminal')
    destination = ROOT / 'themes' / ('retro-' + name)
    if CURRENT.resolve() != destination:
        temporary = CURRENT.with_name('current.new')
        if temporary.exists() or temporary.is_symlink():
            raise SystemExit(f'Ruta temporal ocupada: {temporary}')
        temporary.symlink_to(destination, target_is_directory=True)
        temporary.replace(CURRENT)
    palette = tomllib.loads((destination / 'palette.toml').read_text())
    emit_kitty_colors(palette)
    print(f'Tema activo: {palette["name"]}')


def main():
    if len(sys.argv) != 2:
        raise SystemExit('Uso: theme.py list|dark|amber|forest|midnight')
    if sys.argv[1] == 'list':
        for name in CHOICES:
            palette = tomllib.loads((ROOT / 'themes' / ('retro-' + name) / 'palette.toml').read_text())
            marker = '*' if CURRENT.is_symlink() and CURRENT.resolve() == ROOT / 'themes' / ('retro-' + name) else ' '
            print(f'{marker} {name:<9} {palette["name"]}')
    else:
        select(sys.argv[1])


if __name__ == '__main__':
    main()
