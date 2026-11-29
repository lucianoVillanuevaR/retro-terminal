#!/usr/bin/env python3
"""Tmux workspaces in a private server; definitions never contain commands."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import ui
import workspace_store as store

STATE = Path(os.environ.get('XDG_STATE_HOME', str(Path.home() / '.local/state'))) / 'retro-terminal'
SOCKET = STATE / 'workspace-tmux.sock'
TEMPLATES = {
    'minimal': [('terminal', 1)],
    'developer': [('frontend', 1), ('backend', 1), ('git', 1), ('aux', 1)],
    'system': [('terminal', 1), ('monitor', 1), ('logs', 1)],
    'custom': [('terminal', 1)],
}


def tmux(*args, check=True, capture=True, startup=False):
    if not shutil.which('tmux'):
        raise ValueError('Tmux es opcional: instálalo para abrir espacios de trabajo')
    command = ['tmux', '-S', str(SOCKET)]
    if startup:
        theme = store.CONFIG / 'current/tmux.conf'
        if theme.is_file():
            command += ['-f', str(theme)]
    result = subprocess.run([*command, *args], check=False, capture_output=capture, text=True,
                            env={**os.environ, 'RETRO_WORKSPACE_PANEL': '1'})
    if check and result.returncode:
        raise ValueError(result.stderr.strip() or 'Tmux devolvió un error')
    return result


def session(name):
    return 'retro-' + store.check_name(name)


def active(name):
    if STATE.is_symlink() or SOCKET.is_symlink():
        raise ValueError('Socket o estado Tmux enlazado inesperadamente')
    if not SOCKET.exists() or not shutil.which('tmux'):
        return False
    result = tmux('has-session', '-t', '=' + session(name), check=False)
    if result.returncode:
        return False
    marker = tmux('show-options', '-v', '-t', session(name), '@retro_workspace', check=False).stdout.strip()
    if marker != '1':
        raise ValueError('Sesión con nombre reservado ajena a Retro Workspace')
    return True


def ensure_state():
    if STATE.is_symlink() or SOCKET.is_symlink() or (STATE.exists() and not STATE.is_dir()):
        raise ValueError('Estado Tmux enlazado inesperadamente')
    STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    STATE.chmod(0o700)


def fish():
    command = shutil.which('fish')
    if not command:
        raise ValueError('Fish no está disponible para los paneles')
    return command


def configure(name, item):
    """Create a private session once; reopens never duplicate windows or panes."""
    if not shutil.which('tmux'):
        raise ValueError('Tmux es opcional: instálalo para abrir espacios de trabajo')
    ensure_state()
    path = store.directory(item['path'])
    shell = fish()
    windows = item['windows']
    target = session(name)
    tmux('new-session', '-d', '-s', target, '-c', path, '-n', windows[0]['name'], shell,
         startup=True)
    try:
        tmux('set-option', '-t', target, '@retro_workspace', '1')
        tmux('set-environment', '-t', target, 'RETRO_WORKSPACE_PANEL', '1')
        tmux('set-option', '-t', target, 'default-shell', shell)
        theme = store.CONFIG / 'current/tmux.conf'
        if theme.is_file():
            tmux('source-file', str(theme))
        for number, window in enumerate(windows):
            if number:
                tmux('new-window', '-d', '-t', target, '-c', path, '-n', window['name'], shell)
            rows = tmux('list-windows', '-t', target, '-F', '#{window_id}\t#{window_name}').stdout.splitlines()
            wid = next(row.split('\t', 1)[0] for row in rows if row.split('\t', 1)[1] == window['name'])
            for _ in range(window['panes'] - 1):
                tmux('split-window', '-d', '-t', wid, '-c', path, shell)
            if window['panes'] > 1:
                tmux('select-layout', '-t', wid, 'even-horizontal' if window['panes'] == 2 else 'tiled')
        tmux('select-window', '-t', target + ':0')
    except Exception:
        tmux('kill-session', '-t', target, check=False)
        raise


def attach(name, no_attach=False):
    if no_attach or not sys.stdin.isatty() or not sys.stdout.isatty():
        print(f'Sesión activa: {session(name)}. Ejecuta retro-workspace open {name} desde una TTY.')
        return
    current_socket = os.environ.get('TMUX', '').split(',', 1)[0]
    if current_socket:
        if current_socket == str(SOCKET):
            tmux('switch-client', '-t', session(name), capture=False)
            return
        raise ValueError('Ya estás dentro de otro Tmux; sal con detach antes de abrir este espacio')
    tmux('attach-session', '-t', session(name), capture=False)


def edit(item, args):
    windows = item['windows']
    if args.path:
        item['path'] = store.directory(args.path)
    if args.add_window:
        store.check_name(args.add_window, window=True)
        if any(w['name'] == args.add_window for w in windows):
            raise ValueError('Ventana existente')
        windows.append({'name': args.add_window, 'panes': args.panes or 1})
    if args.remove_window:
        if len(windows) == 1:
            raise ValueError('Se requiere una ventana como mínimo')
        matched = [w for w in windows if w['name'] == args.remove_window]
        if not matched:
            raise ValueError('Ventana inexistente')
        windows.remove(matched[0])
    if args.rename_window:
        old, new = args.rename_window
        store.check_name(new, window=True)
        if any(w['name'] == new for w in windows):
            raise ValueError('Nombre de ventana ocupado')
        matched = next((w for w in windows if w['name'] == old), None)
        if not matched:
            raise ValueError('Ventana inexistente')
        matched['name'] = new
    if args.move_window:
        name, position = args.move_window
        matched = next((w for w in windows if w['name'] == name), None)
        if not matched or not position.isdecimal() or not 1 <= int(position) <= len(windows):
            raise ValueError('Ventana o posición inválida')
        windows.remove(matched)
        windows.insert(int(position) - 1, matched)
    if args.layout:
        name, count = args.layout
        matched = next((w for w in windows if w['name'] == name), None)
        if not matched or count not in ('1', '2', '4'):
            raise ValueError('Ventana o distribución inválida')
        matched['panes'] = int(count)
    store.validate_workspaces({'format': 'retro-workspaces', 'version': 1, 'workspaces': {'check': item}})


def prompt_edit(args):
    operation = ui.select([('path', 'Directorio', 'Cambiar raíz del proyecto'),
                           ('add', 'Añadir ventana', 'Uno, dos o cuatro paneles'),
                           ('remove', 'Quitar ventana', 'Solo definición'),
                           ('layout', 'Paneles', 'Uno, dos o cuatro'),
                           ('move', 'Mover ventana', 'Cambiar orden')], 'Editar espacio')
    if operation == 'path':
        args.path = input('Nueva ruta (Enter cancela): ').strip()
    elif operation == 'add':
        args.add_window = input('Nombre de ventana (Enter cancela): ').strip()
        count = input('Paneles [1/2/4, Enter cancela]: ').strip()
        args.panes = int(count) if count in ('1', '2', '4') else None
        if not count:
            return False
    elif operation == 'remove':
        args.remove_window = input('Ventana (Enter cancela): ').strip()
    elif operation == 'layout':
        window = input('Ventana (Enter cancela): ').strip()
        count = input('Paneles [1/2/4, Enter cancela]: ').strip()
        args.layout = [window, count] if window and count else None
    elif operation == 'move':
        window = input('Ventana (Enter cancela): ').strip()
        position = input('Nueva posición (Enter cancela): ').strip()
        args.move_window = [window, position] if window and position else None
    else:
        return False
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', nargs='?', choices=('create', 'open', 'list', 'edit', 'rename', 'remove', 'detach', 'stop', 'export', 'import'))
    parser.add_argument('name', nargs='?')
    parser.add_argument('value', nargs='?')
    parser.add_argument('--path')
    parser.add_argument('--template', choices=tuple(TEMPLATES), default='minimal')
    parser.add_argument('--add-window')
    parser.add_argument('--remove-window')
    parser.add_argument('--rename-window', nargs=2)
    parser.add_argument('--move-window', nargs=2)
    parser.add_argument('--layout', nargs=2, metavar=('VENTANA', 'PANELES'))
    parser.add_argument('--panes', type=int, choices=(1, 2, 4))
    parser.add_argument('--yes', action='store_true')
    parser.add_argument('--no-attach', action='store_true')
    parser.add_argument('--include-paths', action='store_true')
    parser.add_argument('--allow-absolute-paths', action='store_true')
    args = parser.parse_args()
    try:
        data = store.load_workspaces()
        items = data['workspaces']
        action, name = args.action, args.name
        if action is None:
            action = ui.select([('list', 'Listar', 'Definiciones y sesiones'), ('create', 'Crear', 'Nueva definición'),
                                ('open', 'Abrir', 'Reanudar o crear sesión'), ('edit', 'Editar', 'Ruta y paneles'),
                                ('remove', 'Eliminar', 'Solo definición'), ('stop', 'Cerrar sesión', 'Termina procesos con confirmación')],
                               'Retro Workspace')
            if not action:
                return
            if action == 'create':
                name = input('Nombre (Enter cancela): ').strip() or None
                if not name:
                    return
                chosen_template = ui.select([(key, key.title(), 'Paneles Fish sin procesos automáticos')
                                             for key in TEMPLATES], 'Plantilla')
                if not chosen_template:
                    return
                args.template = chosen_template
                args.path = input('Directorio de trabajo (Enter usa el actual): ').strip() or os.getcwd()
            elif action not in ('list',):
                name = ui.select([(key, key, item['path'] or 'ruta pendiente') for key, item in sorted(items.items())], 'Espacios') if items else None
                if not name:
                    return
                if action == 'edit':
                    if not prompt_edit(args):
                        return
        if action == 'list':
            for key, item in sorted(items.items()):
                state = 'activa' if active(key) else 'detenida'
                print(f'{key}\t{state}\t{item["path"] or "ruta pendiente"}\t{len(item["windows"])} ventanas')
            return
        if action == 'detach':
            if not os.environ.get('TMUX') or os.environ['TMUX'].split(',', 1)[0] != str(SOCKET):
                raise ValueError('No estás dentro de Retro Workspace')
            tmux('detach-client', capture=False)
            return
        if action == 'export':
            exported = {'format': 'retro-workspaces', 'version': 1,
                        'workspaces': {key: {**item, 'path': item['path'] if args.include_paths else None}
                                       for key, item in items.items()}}
            raw = json.dumps(exported, ensure_ascii=False, indent=2) + '\n'
            if name:
                descriptor = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
                with os.fdopen(descriptor, 'w') as stream:
                    stream.write(raw)
            else:
                print(raw, end='')
            return
        if action == 'import':
            if not name:
                raise ValueError('Indica un archivo JSON')
            imported = store.read_file(Path(name))
            store.validate_workspaces(imported, check_paths=False)
            for key, item in imported['workspaces'].items():
                path = item['path']
                if path is not None and Path(path).is_absolute() and not args.allow_absolute_paths:
                    raise ValueError('Las rutas absolutas importadas requieren --allow-absolute-paths')
                item['path'] = store.imported_directory(path or os.getcwd())
                if key in items and items[key] != item:
                    raise ValueError(f'Espacio existente distinto: {key}')
            items.update(imported['workspaces'])
            store.write_file(store.WORKSPACES, data)
            return
        if not name:
            raise ValueError('Indica un nombre')
        store.check_name(name)
        if action == 'create':
            if name in items:
                raise ValueError('Espacio existente')
            item = {'path': store.directory(args.path or os.getcwd()),
                    'windows': [{'name': title, 'panes': count} for title, count in TEMPLATES[args.template]]}
            items[name] = item
            store.write_file(store.WORKSPACES, data)
            print(f'Espacio creado: {name}. Abre con retro-workspace open {name}.')
            return
        if name not in items and action != 'stop':
            raise ValueError('Espacio inexistente')
        if action == 'open':
            if not active(name):
                configure(name, items[name])
            attach(name, args.no_attach)
            return
        if action == 'stop':
            if not active(name):
                print('La sesión ya está detenida')
                return
            if not args.yes:
                if not sys.stdin.isatty() or input(f'Terminar los procesos de {name}? [s/N]: ').strip().casefold() != 's':
                    print('Cancelado')
                    return
            tmux('kill-session', '-t', session(name))
            return
        if action == 'remove':
            del items[name]
        elif action == 'rename':
            if not args.value:
                raise ValueError('Indica el nuevo nombre')
            store.check_name(args.value)
            if args.value in items:
                raise ValueError('Nombre ocupado')
            if active(name):
                tmux('rename-session', '-t', session(name), session(args.value))
            items[args.value] = items.pop(name)
        elif action == 'edit':
            if not any((args.path, args.add_window, args.remove_window, args.rename_window, args.move_window, args.layout)):
                if not sys.stdin.isatty():
                    raise ValueError('Usa --path, --add-window, --remove-window, --rename-window, --move-window o --layout')
                if not prompt_edit(args):
                    return
            edit(items[name], args)
        store.write_file(store.WORKSPACES, data)
    except EOFError:
        return
    except (ValueError, OSError, UnicodeError, json.JSONDecodeError) as exc:
        parser.exit(2, f'Error: {exc}\n')


if __name__ == '__main__':
    main()
