#!/usr/bin/env python3
"""Read XFCE helpers.rc, which may contain unsectioned key/value pairs."""
import pathlib
import sys


def terminal(path):
    try:
        with path.open(encoding='utf-8') as stream:
            lines = stream.readlines()
    except FileNotFoundError:
        return 'sin seleccionar', 'helpers.rc no existe'
    except (OSError, UnicodeError) as error:
        return 'no disponible', f'no se puede leer helpers.rc: {error}'

    if not lines or all(not line.strip() for line in lines):
        return 'sin seleccionar', 'helpers.rc está vacío'
    section = None
    selected = None
    malformed = []
    for number, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line or line.startswith(('#', ';')):
            continue
        if line.startswith('[') and line.endswith(']'):
            section = line[1:-1].strip()
            continue
        if '=' not in line:
            malformed.append(str(number))
            continue
        key, value = line.split('=', 1)
        if key.strip() == 'TerminalEmulator' and section in (None, 'Default Applications'):
            selected = value.strip()
    warnings = []
    if malformed:
        warnings.append('líneas inválidas: ' + ', '.join(malformed))
    if selected is None:
        warnings.append('falta TerminalEmulator')
    elif not selected:
        warnings.append('TerminalEmulator está vacío')
    return selected or 'sin seleccionar', '; '.join(warnings)


def set_terminal(path, value):
    """Change only TerminalEmulator, retaining XFCE's original file layout."""
    lines = path.read_text(encoding='utf-8').splitlines(keepends=True) if path.exists() else []
    section = None
    insertion = None
    for index, raw in enumerate(lines):
        line = raw.strip()
        if line.startswith('[') and line.endswith(']'):
            if section == 'Default Applications' and insertion is None:
                insertion = index
            section = line[1:-1].strip()
        elif '=' in line and not line.startswith(('#', ';')):
            key = line.split('=', 1)[0].strip()
            if key == 'TerminalEmulator' and section in (None, 'Default Applications'):
                lines[index] = f'TerminalEmulator={value}\n'
                path.write_text(''.join(lines), encoding='utf-8')
                return
    if section == 'Default Applications' and insertion is None:
        insertion = len(lines)
    if lines and not lines[-1].endswith('\n'):
        lines[-1] += '\n'
    if insertion is not None:
        lines.insert(insertion, f'TerminalEmulator={value}\n')
    elif any(line.lstrip().startswith('[') for line in lines):
        lines.extend(['[Default Applications]\n', f'TerminalEmulator={value}\n'])
    else:
        lines.append(f'TerminalEmulator={value}\n')
    path.write_text(''.join(lines), encoding='utf-8')


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[2] == '--set':
        set_terminal(pathlib.Path(sys.argv[1]), sys.argv[3])
    else:
        value, warning = terminal(pathlib.Path(sys.argv[1]))
        print(value)
        if warning:
            print(f'Aviso XFCE: {warning}', file=sys.stderr)
