#!/usr/bin/env python3
"""Local interactive search; paths stay out of fzf shell placeholders."""
import argparse
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile

import ui


def executable(*names):
    return next((shutil.which(name) for name in names if shutil.which(name)), None)


def scope():
    return Path.cwd()


def paths(kind, hidden):
    command = executable('fd', 'fdfind')
    if command:
        args = [command, '--print0', '--no-require-git', '--type', 'd' if kind == 'dirs' else 'f']
        if hidden:
            args.append('--hidden')
        result = subprocess.run([*args, '--', '.', str(scope())], capture_output=True, check=True)
        return [Path(os.fsdecode(raw)) for raw in result.stdout.split(b'\0') if raw]
    if kind == 'files' and executable('rg'):
        args = ['rg', '--files', '-0', '--no-require-git']
        if hidden:
            args.append('--hidden')
        result = subprocess.run([*args, str(scope())], capture_output=True, check=False)
        if result.returncode not in (0, 1):
            raise ValueError('ripgrep no pudo enumerar archivos')
        return [Path(os.fsdecode(raw)) for raw in result.stdout.split(b'\0') if raw]
    raise ValueError('Se requiere fd/fdfind para directorios; fd/fdfind o rg para archivos')


def content(term, hidden):
    if not executable('rg'):
        raise ValueError('Se requiere ripgrep para buscar contenido')
    if not term:
        if not sys.stdin.isatty():
            raise ValueError('Indica el texto que deseas buscar')
        term = input('Texto (Enter cancela): ')
        if not term:
            return []
    args = ['rg', '--json', '--fixed-strings', '--smart-case', '--line-number', '--no-require-git']
    if hidden:
        args.append('--hidden')
    result = subprocess.run([*args, '--', term, str(scope())], capture_output=True, check=False)
    if result.returncode not in (0, 1):
        raise ValueError(result.stderr.decode(errors='replace').strip() or 'Error de ripgrep')
    found = []
    for raw in result.stdout.splitlines():
        event = json.loads(raw)
        if event['type'] != 'match':
            continue
        data = event['data']
        relative = data['path'].get('text')
        line = data['lines'].get('text')
        if relative is None or line is None:
            continue
        found.append((scope() / relative, data['line_number'], line.rstrip('\r\n')))
        if len(found) >= 5000:
            break
    return found


def choose(entries, title):
    if not entries:
        print('Sin resultados', file=sys.stderr)
        return None
    clean = lambda value: str(value).replace('\n', ' ').replace('\r', ' ').replace('\t', ' ')
    items = [(str(index), clean(entry[0].relative_to(scope())),
              clean(f'línea {entry[1]}: {entry[2]}') if len(entry) > 1 else 'archivo local')
             for index, entry in enumerate(entries)]
    with tempfile.TemporaryDirectory(prefix='retro-search-') as temporary:
        manifest = Path(temporary) / 'preview.json'
        manifest.write_text(json.dumps([[str(entry[0]), entry[1] if len(entry) > 1 else 0]
                                        for entry in entries]))
        preview = ' '.join(shlex.quote(part) for part in
                           (sys.executable, str(Path(__file__).resolve()), 'preview', str(manifest))) + ' {1}'
        selected = ui.select(items, title, preview=preview)
    return entries[int(selected)] if selected is not None else None


def preview(manifest, index):
    entries = json.loads(Path(manifest).read_text())
    if not index.isdecimal() or int(index) >= len(entries):
        return
    path, line = entries[int(index)]
    command = executable('bat', 'batcat')
    if command:
        args = [command, '--color=never' if os.environ.get('NO_COLOR') is not None or not sys.stdout.isatty() else '--color=always', '--style=numbers', '--line-range',
                f'{max(1, line - 8)}:{line + 20}' if line else ':80']
        if line:
            args.extend(['--highlight-line', str(line)])
        subprocess.run([*args, '--', path], check=False)
    else:
        with open(path, 'r', encoding='utf-8', errors='replace') as stream:
            for _, text in zip(range(80), stream):
                print(text, end='')


def editor(path, line=0):
    configured = os.environ.get('VISUAL') or os.environ.get('EDITOR') or ''
    command = [configured] if configured and Path(configured).is_file() else (shlex.split(configured) if configured else [])
    if not command or not shutil.which(command[0]):
        command = [executable('nvim', 'vim', 'nano', 'vi') or '']
    if not command[0]:
        raise ValueError('Configura VISUAL o EDITOR para abrir el archivo')
    if line and Path(command[0]).name in ('nvim', 'vim', 'vi'):
        command.append(f'+{line}')
    elif line and Path(command[0]).name == 'nano':
        command.append(f'+{line},1')
    subprocess.run([*command, '--', str(path)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', nargs='?', choices=('files', 'dirs', 'content', 'preview', 'choose-mode'))
    parser.add_argument('term', nargs='?')
    parser.add_argument('index', nargs='?')
    parser.add_argument('--hidden', action='store_true')
    parser.add_argument('--list', action='store_true')
    args = parser.parse_args()
    try:
        mode = args.mode
        if mode == 'preview':
            if args.term and args.index:
                preview(args.term, args.index)
            return
        if mode == 'choose-mode':
            selected = ui.select([('files', 'Archivos', 'Abrir en editor'),
                                  ('dirs', 'Directorios', 'Cambiar directorio'),
                                  ('content', 'Contenido', 'Buscar texto y línea')], 'Retro Search')
            if selected:
                print(selected)
            return
        if mode is None:
            mode = ui.select([('files', 'Archivos', 'Abrir en editor'), ('dirs', 'Directorios', 'Cambiar directorio'),
                              ('content', 'Contenido', 'Buscar texto y línea')], 'Retro Search')
            if mode is None:
                return
        if mode == 'content':
            entries = content(args.term, args.hidden)
        else:
            entries = [(path,) for path in paths(mode, args.hidden)]
            if args.term:
                entries = [entry for entry in entries if args.term.casefold() in str(entry[0].relative_to(scope())).casefold()]
        if args.list:
            for entry in entries:
                print(f'{entry[0]}:{entry[1]}:{entry[2]}' if len(entry) > 1 else entry[0])
            return
        selected = choose(entries, f'Retro Search / {mode}')
        if selected is None:
            return
        if mode == 'dirs':
            sys.stdout.buffer.write(os.fsencode(selected[0]) + b'\0')
        else:
            editor(selected[0], selected[1] if len(selected) > 1 else 0)
    except KeyboardInterrupt:
        return 130
    except (ValueError, OSError, UnicodeError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f'Error: {exc}\n')


if __name__ == '__main__':
    sys.exit(main())
