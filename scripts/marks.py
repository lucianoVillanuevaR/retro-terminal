#!/usr/bin/env python3
"""Directory marks; jump prints a NUL terminated path for Fish to cd itself."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

import ui
import workspace_store as store
import lifecycle_lock


def choose(marks):
    return ui.select([(name, name, path or 'ruta local pendiente') for name, path in sorted(marks.items())],
                     'Retro Marks') if marks else None


def _main(selected_args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', nargs='?', choices=('add', 'list', 'remove', 'rename', 'edit', 'jump', 'export', 'import'))
    parser.add_argument('name', nargs='?')
    parser.add_argument('value', nargs='?')
    parser.add_argument('--include-paths', action='store_true')
    parser.add_argument('--allow-absolute-paths', action='store_true')
    parser.add_argument('--zoxide', action='store_true')
    args = selected_args or parser.parse_args()
    try:
        data = store.load_marks()
        marks = data['marks']
        action, name = args.action, args.name
        if action is None:
            action = ui.select([('list', 'Listar', f'{len(marks)} marcadores'),
                                ('add', 'Añadir', 'Guardar un directorio'),
                                ('edit', 'Editar', 'Cambiar una ruta'),
                                ('rename', 'Renombrar', 'Cambiar nombre'),
                                ('remove', 'Eliminar', 'Quitar definición')], 'Retro Marks')
            if not action:
                return
            if action in ('edit', 'rename', 'remove'):
                name = choose(marks)
                if not name:
                    return
            elif action == 'add':
                name = input('Nombre (Enter cancela): ').strip() or None
                if not name:
                    return
                args.value = input('Directorio (Enter usa el actual): ').strip() or os.getcwd()
            if action == 'rename':
                args.value = input('Nuevo nombre (Enter cancela): ').strip() or None
            if action == 'edit':
                args.value = input('Nueva ruta (Enter cancela): ').strip() or None
                if not args.value:
                    return
            if action in ('add', 'edit', 'rename', 'remove'):
                args.action, args.name = action, name
                return main(args)
        if action == 'list':
            for key, path in sorted(marks.items()):
                print(f'{key}\t{path or "ruta pendiente"}{" [ausente]" if path and not Path(path).is_dir() else ""}')
            return
        if action == 'jump':
            if args.zoxide:
                result = subprocess.run(['zoxide', 'query', '-i'], capture_output=True, check=True)
                path = store.directory(result.stdout.decode().strip())
            else:
                name = name or choose(marks)
                if not name:
                    return
                store.check_name(name)
                if name not in marks or not marks[name]:
                    raise ValueError('Marcador sin ruta local')
                path = store.directory(marks[name])
            sys.stdout.buffer.write(os.fsencode(path) + b'\0')
            return
        if action == 'export':
            target = Path(name) if name else None
            exported = {'format': 'retro-marks', 'version': 1,
                        'marks': marks if args.include_paths else {key: None for key in marks}}
            raw = __import__('json').dumps(exported, ensure_ascii=False, indent=2) + '\n'
            if target:
                descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
                with os.fdopen(descriptor, 'w') as file:
                    file.write(raw)
            else:
                print(raw, end='')
            return
        if action == 'import':
            if not name:
                raise ValueError('Indica un archivo JSON')
            imported = store.read_file(Path(name))
            store.validate_marks(imported, check_paths=False)
            for key, path in imported['marks'].items():
                if path is None:
                    continue
                if Path(path).is_absolute() and not args.allow_absolute_paths:
                    raise ValueError('Las rutas absolutas importadas requieren --allow-absolute-paths')
                imported['marks'][key] = store.imported_directory(path)
            for key, path in imported['marks'].items():
                if key in marks and marks[key] != path and path is not None:
                    raise ValueError(f'Marcador existente distinto: {key}')
                if key not in marks or path is not None:
                    marks[key] = path
            store.write_file(store.MARKS, data)
            return
        if not name:
            raise ValueError('Indica un nombre')
        store.check_name(name)
        if action == 'add':
            if name in marks:
                raise ValueError('El marcador ya existe; usa edit')
            marks[name] = store.directory(args.value or os.getcwd())
        elif action == 'edit':
            if name not in marks:
                raise ValueError('Marcador inexistente')
            if args.value is None and not sys.stdin.isatty():
                raise ValueError('Indica la nueva ruta')
            value = args.value or input('Nueva ruta (Enter cancela): ')
            if not value:
                return
            marks[name] = store.directory(value)
        elif action == 'rename':
            if name not in marks or not args.value:
                raise ValueError('Indica un marcador existente y un nombre nuevo')
            store.check_name(args.value)
            if args.value in marks:
                raise ValueError('Nombre ocupado')
            marks[args.value] = marks.pop(name)
        elif action == 'remove':
            if name not in marks:
                raise ValueError('Marcador inexistente')
            del marks[name]
        store.write_file(store.MARKS, data)
    except KeyboardInterrupt:
        return 130
    except EOFError:
        return
    except (ValueError, OSError, UnicodeError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f'Error: {exc}\n')


def main(selected_args=None):
    try:
        action = selected_args.action if selected_args else (sys.argv[1] if len(sys.argv) > 1 else None)
        if action in ('add', 'remove', 'rename', 'edit', 'import'):
            with lifecycle_lock.hold():
                return _main(selected_args)
        return _main(selected_args)
    except (ValueError, OSError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
