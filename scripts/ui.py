#!/usr/bin/env python3
"""Small terminal menu shared by Retro's on-demand commands."""
import os
import select as io_select
import shutil
import subprocess
import sys
import termios
import textwrap
import tty
from pathlib import Path


def play_event(event):
    if not sys.stdin.isatty() or not (sys.stdout.isatty() or sys.stderr.isatty()):
        return
    home = Path(os.environ.get('XDG_CONFIG_HOME', str(Path.home() / '.config')))
    path = home / 'retro-terminal/preferences/sound'
    event_path = path.with_name('sound_' + event)
    enabled = not event_path.is_file() or (not event_path.is_symlink() and event_path.read_text().strip() == 'on')
    if enabled and path.is_file() and not path.is_symlink() and path.read_text().strip() == 'on':
        subprocess.Popen([sys.executable, str(Path(__file__).with_name('experience.py')),
                          'sound', 'play', event], stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True, close_fds=True)


def width():
    return max(12, shutil.get_terminal_size(fallback=(80, 24)).columns)


def active_theme():
    try:
        import theme
        return theme.active() or 'sin tema'
    except (OSError, ValueError):
        return 'sin tema'


def heading(title):
    version = (Path(__file__).resolve().parent.parent / 'VERSION').read_text().strip()
    return f'Retro Terminal {version} · {active_theme()} | {title}'


def menu_height(count, rows=None):
    rows = rows or shutil.get_terminal_size(fallback=(80, 24)).lines
    return max(1, min(rows, count + 6))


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


def display(items, title, stream, selected=None, max_rows=None, escape='volver'):
    size = width()
    palette = colors() if stream.isatty() else None
    accent = palette['yellow'] if palette else None
    if size < 55:
        version = (Path(__file__).resolve().parent.parent / 'VERSION').read_text().strip()
        print(tint(shorten(f'Retro Terminal {version}', size), accent, stream), file=stream)
        print(tint(shorten(f'Tema: {active_theme()}', size), accent, stream), file=stream)
        print(tint(shorten(title.rsplit('/', 1)[-1].strip(), size), accent, stream), file=stream)
    else:
        print(tint(shorten(heading(title), size), accent, stream), file=stream)
    print(tint('-' * min(size, 60), accent, stream), file=stream)
    visible = max(1, max_rows - (8 if size < 55 else 5)) if max_rows else len(items)
    start = max(0, min(selected or 0, len(items) - visible))
    for index, (_, label, description) in enumerate(items[start:start + visible], start + 1):
        label = ''.join(ch if ch.isprintable() else ' ' for ch in label)
        prefix = f'{">" if selected == index - 1 else " "}{index:>2}.'
        available = size - len(prefix)
        if available >= 36:
            label_width = min(22, max(12, available // 3))
            line = f'{label:<{label_width}}  {shorten(description, available - label_width - 2)}'
        else:
            line = shorten(label, available)
        print(tint(prefix, accent, stream) + line, file=stream)
    if size < 55:
        instructions = (('↑↓/N elegir', 'Enter abrir', f'Esc {escape}') if size < 21 else
                        ('↑↓/número elegir', f'Enter abrir · Esc {escape}', '/buscar · ^C salir'))
        for instruction in instructions:
            print(instruction, file=stream)
    else:
        instruction = ('↑↓ desplazar · ' if len(items) > visible else '') + f'N elegir · Enter abrir · Esc {escape} · / buscar · Ctrl+C salir'
        if len(instruction) > size:
            instruction = f'N elegir · Enter abrir · Esc {escape} · ^C salir'
        print(instruction, file=stream)


def select(items, title, stream=sys.stderr, preview=None, navigation_sound=True,
           selected_key=None, escape='volver'):
    if not items:
        raise ValueError('No hay opciones disponibles')
    if sys.stdin.isatty() and shutil.which('fzf'):
        palette = colors()
        options = [f'--height={menu_height(len(items))}', '--reverse', '--border', '--delimiter=\t',
                   '--with-nth=2', '--prompt=Retro > ',
                   '--header=' + shorten(heading(title), width()) + '\n' +
                   (f'↑↓/Enter · Esc {escape}' if width() < 40 else
                    f'↑↓ elegir · Enter abrir · Esc {escape} · Ctrl+C salir')]
        if selected_key is not None:
            index = next((i for i, item in enumerate(items) if item[0] == selected_key), 0)
            options.extend(['--sync', '--bind', f'start:pos({index + 1})'])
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
            if navigation_sound:
                play_event('navigation')
            return result.stdout.split('\t', 1)[0]
        if result.returncode == 130:
            raise KeyboardInterrupt
        return None
    current = items
    cursor = next((i for i, item in enumerate(items) if item[0] == selected_key), None)
    while True:
        display(current, title, stream, selected=cursor, escape=escape,
                max_rows=shutil.get_terminal_size(fallback=(80, 24)).lines if sys.stdin.isatty() else None)
        prompt = 'Número, /texto para buscar, 0 para cancelar: ' if width() >= 55 else 'Número/0: '
        print(prompt, end='', file=stream, flush=True)
        try:
            answer = read_answer(stream)
        except KeyboardInterrupt:
            print(file=stream)
            raise
        if answer in ('\x1b[A', '\x1b[B'):
            cursor = ((cursor if cursor is not None else (0 if answer == '\x1b[A' else -1))
                      + (-1 if answer == '\x1b[A' else 1)) % len(current)
            continue
        if answer == '' and cursor is not None:
            if navigation_sound:
                play_event('navigation')
            return current[cursor][0]
        if answer in ('0', '\x1b') or (answer == '' and cursor is None):
            return None
        if answer.startswith('/'):
            matches = [item for item in items if answer[1:].casefold() in ' '.join(item).casefold()]
            if matches:
                current = matches
                cursor = None
            else:
                print('Sin coincidencias. La lista no cambió.', file=stream)
            continue
        if answer.isdigit() and 1 <= int(answer) <= len(current):
            if navigation_sound:
                play_event('navigation')
            return current[int(answer) - 1][0]
        print('Opción inválida; escribe un número de la lista.', file=stream)


def read_answer(stream):
    if not sys.stdin.isatty():
        chars = bytearray()
        while True:
            char = os.read(sys.stdin.fileno(), 1)
            if char in (b'', b'\n'):
                return chars.decode('utf-8', errors='replace').strip() if char else '\x1b'
            if char == b'\x03':
                raise KeyboardInterrupt
            chars.extend(char)
    descriptor = sys.stdin.fileno()
    previous = termios.tcgetattr(descriptor)
    chars = bytearray()
    try:
        tty.setcbreak(descriptor)
        while True:
            char = os.read(descriptor, 1)
            if not char:
                return '\x1b'
            if char == b'\x1b':
                if io_select.select([descriptor], [], [], 0.04)[0] and os.read(descriptor, 1) == b'[':
                    direction = os.read(descriptor, 1)
                    if direction in (b'A', b'B'):
                        return '\x1b[' + direction.decode()
                return '\x1b'
            if char == b'\x03':
                raise KeyboardInterrupt
            if char in (b'\r', b'\n', b''):
                print(file=stream)
                return chars.decode('utf-8', errors='replace').strip()
            if char in (b'\x7f', b'\b'):
                if chars:
                    last = chars.pop()
                    if last & 0xc0 == 0x80:
                        while chars and chars[-1] & 0xc0 == 0x80:
                            chars.pop()
                        if chars:
                            chars.pop()
                    print('\b \b', end='', file=stream, flush=True)
            elif char >= b' ':
                chars.extend(char)
                stream.buffer.write(char)
                stream.flush()
    finally:
        termios.tcsetattr(descriptor, termios.TCSADRAIN, previous)
