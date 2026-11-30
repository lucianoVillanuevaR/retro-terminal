#!/usr/bin/env python3
"""Small terminal menu shared by Retro's on-demand commands."""
import os
import shutil
import subprocess
import sys
import termios
import textwrap
import tty
from pathlib import Path


def play_event(event):
    if not sys.stdout.isatty() or not sys.stdin.isatty():
        return
    home = Path(os.environ.get('XDG_CONFIG_HOME', str(Path.home() / '.config')))
    path = home / 'retro-terminal/preferences/sound'
    if path.is_file() and not path.is_symlink() and path.read_text().strip() == 'on':
        subprocess.run([sys.executable, str(Path(__file__).with_name('experience.py')),
                        'sound', 'play', event], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=4, check=False)


def width():
    return max(24, min(shutil.get_terminal_size(fallback=(80, 24)).columns, 100))


def shorten(value, size):
    return textwrap.shorten(''.join(ch if ch.isprintable() else ' ' for ch in value),
                            width=max(4, size), placeholder='...')


def colors():
    if os.environ.get('NO_COLOR') is not None or os.environ.get('TERM') == 'dumb':
        return None
    try:
        import theme
        name = theme.active()
        if name:
            return theme.palette(name)
    except (OSError, ValueError):
        pass
    return None


def tint(value, hex_color, stream):
    if not stream.isatty() or not hex_color:
        return value
    rgb = tuple(int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return f'\x1b[38;2;{rgb[0]};{rgb[1]};{rgb[2]}m{value}\x1b[0m'


def display(items, title, stream):
    size = width()
    palette = colors() if stream.isatty() else None
    accent = palette['yellow'] if palette else None
    print(tint(shorten(title, size), accent, stream), file=stream)
    print(tint('-' * min(size, 60), accent, stream), file=stream)
    for index, (_, label, description) in enumerate(items, 1):
        label = ''.join(ch if ch.isprintable() else ' ' for ch in label)
        prefix = f'{index:>2}. '
        available = size - len(prefix)
        if available >= 36:
            label_width = min(22, max(12, available // 3))
            line = f'{label:<{label_width}}  {shorten(description, available - label_width - 2)}'
        else:
            line = shorten(label, available)
        print(tint(prefix, accent, stream) + line, file=stream)


def select(items, title, stream=sys.stderr, preview=None):
    if not items:
        raise ValueError('No hay opciones disponibles')
    if sys.stdin.isatty() and shutil.which('fzf'):
        palette = colors()
        options = ['--height=80%', '--reverse', '--border', '--delimiter=\t',
                   '--with-nth=2', '--prompt=Retro > ', '--header=' + title]
        if palette:
            options.append('--color=fg:{foreground},bg:{background},hl:{yellow},fg+:{foreground},bg+:{background_alt},hl+:{yellow},prompt:{yellow},border:{foreground_dim},header:{cyan}'.format(**palette))
        elif os.environ.get('NO_COLOR') is not None or os.environ.get('TERM') == 'dumb':
            options.append('--no-color')
        if preview:
            options.extend(['--preview', preview, '--preview-window=right:55%:wrap'])
        lines = '\n'.join(f'{key}\t{shorten(label, 200)} - {shorten(description, 500)}'
                          for key, label, description in items) + '\n'
        result = subprocess.run(['fzf', *options], input=lines, text=True,
                                capture_output=True, check=False)
        if result.returncode == 0:
            play_event('navigation')
            return result.stdout.split('\t', 1)[0]
        return None
    current = items
    while True:
        display(current, title, stream)
        print('Número, /texto para buscar, 0 para cancelar: ', end='', file=stream, flush=True)
        try:
            answer = read_answer(stream)
        except KeyboardInterrupt:
            print(file=stream)
            return None
        if answer in ('', '0', '\x1b'):
            return None
        if answer.startswith('/'):
            matches = [item for item in items if answer[1:].casefold() in ' '.join(item).casefold()]
            if matches:
                current = matches
            else:
                print('Sin coincidencias. La lista no cambió.', file=stream)
            continue
        if answer.isdigit() and 1 <= int(answer) <= len(current):
            play_event('navigation')
            return current[int(answer) - 1][0]
        print('Opción inválida; escribe un número de la lista.', file=stream)
        play_event('error')


def read_answer(stream):
    if not sys.stdin.isatty():
        return sys.stdin.readline().strip()
    descriptor = sys.stdin.fileno()
    previous = termios.tcgetattr(descriptor)
    chars = []
    try:
        tty.setcbreak(descriptor)
        while True:
            char = sys.stdin.read(1)
            if char in ('\x1b', '\x03'):
                return ''
            if char in ('\r', '\n', ''):
                print(file=stream)
                return ''.join(chars).strip()
            if char in ('\x7f', '\b'):
                if chars:
                    chars.pop()
                    print('\b \b', end='', file=stream, flush=True)
            elif char.isprintable():
                chars.append(char)
                print(char, end='', file=stream, flush=True)
    finally:
        termios.tcsetattr(descriptor, termios.TCSADRAIN, previous)
