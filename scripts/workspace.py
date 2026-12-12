#!/usr/bin/env python3
"""Tmux workspaces in a private server; definitions never contain commands."""
import argparse
from contextlib import contextmanager
import copy
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

import ui
import workspace_store as store
import lifecycle_lock

STATE = Path(os.environ.get('XDG_STATE_HOME', str(Path.home() / '.local/state'))) / 'retro-terminal'
SOCKET = STATE / 'workspace-tmux.sock'
TEMPLATES = {
    'minimal': [('terminal', 1)],
    'developer': [('frontend', 1), ('backend', 1), ('git', 1), ('aux', 1)],
    'system': [('terminal', 1), ('monitor', 1), ('logs', 1)],
    'custom': [('terminal', 1)],
}


def portable_data(data, include_paths=False):
    exported = copy.deepcopy(data)
    for item in exported['workspaces'].values():
        for window in item['windows']:
            window.pop('layout', None)  # Tmux 3.8 JSON geometry is not portable to older Tmux.
    if not include_paths:
        for item in exported['workspaces'].values():
            item['path'] = None
            for window in item['windows']:
                window['path'] = None
                window['panel_paths'] = [None] * window['panes']
    return exported


def imported_path(path, allow_absolute_paths):
    if path is None:
        return None
    if Path(path).is_absolute() and not allow_absolute_paths:
        raise ValueError('Las rutas absolutas importadas requieren --allow-absolute-paths')
    return store.imported_directory(path)


def missing_paths(item):
    paths = {item['path']}
    for window in item['windows']:
        paths.add(window['path'] or item['path'])
        paths.update(path for path in window['panel_paths'] if path)
    return sorted(path for path in paths if path and not Path(path).is_dir())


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


@contextmanager
def konsole_tab_title():
    """Show Tmux's OSC title in this Konsole tab, then restore its prior format."""
    service = os.environ.get('KONSOLE_DBUS_SERVICE', '')
    session_path = os.environ.get('KONSOLE_DBUS_SESSION', '')
    qdbus = shutil.which('qdbus6') or shutil.which('qdbus')
    if not (os.environ.get('KONSOLE_VERSION') and qdbus and
            re.fullmatch(r':1\.[0-9]+', service) and
            re.fullmatch(r'/Sessions/[0-9]+', session_path)):
        yield
        return
    command = [qdbus, service, session_path, 'org.kde.konsole.Session.']
    try:
        previous = subprocess.run([*command[:3], command[3] + 'tabTitleFormat', '0'],
                                  capture_output=True, text=True, timeout=2, check=False)
    except (OSError, subprocess.TimeoutExpired):
        yield
        return
    title_format = previous.stdout.rstrip('\n')
    if previous.returncode or len(title_format) > 120 or any(ord(char) < 32 for char in title_format):
        yield
        return
    if title_format == '%w':
        yield
        return
    setter = [*command[:3], command[3] + 'setTabTitleFormat', '0']
    try:
        changed = subprocess.run([*setter, '%w'], capture_output=True,
                                 timeout=2, check=False).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        changed = False
    try:
        yield
    finally:
        if changed:
            try:
                subprocess.run([*setter, title_format], capture_output=True,
                               timeout=2, check=False)
            except (OSError, subprocess.TimeoutExpired):
                pass


def visual_panes(wid):
    """Return pane IDs in visual order, independent of tmux's pane indices."""
    rows = tmux('list-panes', '-t', wid, '-F',
                '#{pane_id}\t#{pane_left}\t#{pane_top}\t#{pane_width}\t#{pane_height}').stdout.splitlines()
    panes = [(pane, int(left), int(top), int(width), int(height))
             for pane, left, top, width, height in (row.split('\t') for row in rows)]
    if len(panes) == 4:
        lefts = sorted({pane[1] for pane in panes})
        tops = sorted({pane[2] for pane in panes})
        if len(lefts) != 2 or len(tops) != 2 or {(p[1], p[2]) for p in panes} != {
                (left, top) for left in lefts for top in tops}:
            raise ValueError('La distribución no es una cuadrícula de cuatro paneles; no se puede guardar fielmente')
    elif len(panes) == 2 and len({pane[2] for pane in panes}) != 1:
        raise ValueError('La distribución de dos paneles debe ser horizontal para guardarse')
    return [pane[0] for pane in sorted(panes, key=lambda pane: (pane[2], pane[1]))]


def configure(name, item):
    """Create a private session once; reopens never duplicate windows or panes."""
    if not shutil.which('tmux'):
        raise ValueError('Tmux es opcional: instálalo para abrir espacios de trabajo')
    ensure_state()
    path = store.directory(item['path'])
    shell = fish()
    windows = item['windows']
    target = session(name)
    def panel_path(window, index):
        return store.directory(window['panel_paths'][index] or window['path'] or path)

    tmux('new-session', '-d', '-s', target, '-c', panel_path(windows[0], 0), '-n', windows[0]['name'], shell,
         startup=True)
    try:
        tmux('set-option', '-t', target, '@retro_workspace', '1')
        tmux('set-option', '-t', target, '@retro_workspace_name', name)
        tmux('set-option', '-g', 'set-titles', 'on')
        tmux('set-option', '-g', 'set-titles-string', 'Retro Workspace — #{@retro_workspace_name}')
        tmux('set-option', '-g', 'automatic-rename', 'off')
        tmux('set-option', '-g', 'allow-rename', 'off')
        tmux('set-environment', '-t', target, 'RETRO_WORKSPACE_PANEL', '1')
        tmux('set-option', '-t', target, 'default-shell', shell)
        tmux('set-option', '-t', target, 'mouse', 'on' if item['mouse'] else 'off')
        theme = store.CONFIG / 'current/tmux.conf'
        if theme.is_file():
            tmux('source-file', str(theme))
        for number, window in enumerate(windows):
            if number:
                tmux('new-window', '-d', '-t', target, '-c', panel_path(window, 0), '-n', window['name'], shell)
            rows = tmux('list-windows', '-t', target, '-F', '#{window_id}\t#{window_name}').stdout.splitlines()
            wid = next(row.split('\t', 1)[0] for row in rows if row.split('\t', 1)[1] == window['name'])
            first = tmux('list-panes', '-t', wid, '-F', '#{pane_id}').stdout.splitlines()[0]
            panes = [first]
            if window['panes'] > 1:
                panes.append(tmux('split-window', '-d', '-h', '-P', '-F', '#{pane_id}', '-t', first,
                                  '-c', panel_path(window, 1), shell).stdout.strip())
            if window['panes'] == 4:
                panes.append(tmux('split-window', '-d', '-v', '-P', '-F', '#{pane_id}', '-t', first,
                                  '-c', panel_path(window, 2), shell).stdout.strip())
                panes.append(tmux('split-window', '-d', '-v', '-P', '-F', '#{pane_id}', '-t', panes[1],
                                  '-c', panel_path(window, 3), shell).stdout.strip())
            if window.get('layout'):
                tmux('select-layout', '-t', wid, window['layout'])
                if visual_panes(wid) != panes:
                    raise ValueError('La distribución guardada alteró el orden de paneles')
            for index, pane in enumerate(panes):
                if window['panel_names'][index]:
                    tmux('set-option', '-p', '-t', pane, '@retro_panel_name', window['panel_names'][index])
            tmux('select-pane', '-t', panes[window['active_pane']])
        tmux('select-window', '-t', f'{target}:{item["active_window"]}')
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
    with konsole_tab_title():
        tmux('attach-session', '-t', session(name), capture=False)


def edit(item, args):
    windows = item['windows']
    if args.path:
        item['path'] = store.directory(args.path)
    if args.add_window:
        store.check_name(args.add_window, window=True)
        if any(w['name'] == args.add_window for w in windows):
            raise ValueError('Ventana existente')
        count = args.panes or 1
        windows.append({'name': args.add_window, 'panes': count, 'path': None,
                        'panel_paths': [None] * count, 'panel_names': [None] * count, 'active_pane': 0})
    if args.remove_window:
        if len(windows) == 1:
            raise ValueError('Se requiere una ventana como mínimo')
        matched = [w for w in windows if w['name'] == args.remove_window]
        if not matched:
            raise ValueError('Ventana inexistente')
        windows.remove(matched[0])
        item['active_window'] = min(item['active_window'], len(windows) - 1)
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
        matched.pop('layout', None)
        matched['panel_paths'] = (matched['panel_paths'] + [None] * int(count))[:int(count)]
        matched['panel_names'] = (matched['panel_names'] + [None] * int(count))[:int(count)]
        matched['active_pane'] = min(matched['active_pane'], int(count) - 1)
    if args.window_path:
        name, path = args.window_path
        window = next((w for w in windows if w['name'] == name), None)
        if not window:
            raise ValueError('Ventana inexistente')
        window['path'] = store.directory(path)
    for field, values in (('panel_paths', args.panel_path), ('panel_names', args.panel_name)):
        if values:
            name, number, value = values
            window = next((w for w in windows if w['name'] == name), None)
            if not window or not number.isdecimal() or not 1 <= int(number) <= window['panes']:
                raise ValueError('Panel inexistente')
            window[field][int(number) - 1] = store.directory(value) if field == 'panel_paths' else store.check_name(value, window=True)
    if args.active_window:
        if not args.active_window.isdecimal() or not 1 <= int(args.active_window) <= len(windows):
            raise ValueError('Ventana activa inválida')
        item['active_window'] = int(args.active_window) - 1
    if args.active_pane:
        name, number = args.active_pane
        window = next((w for w in windows if w['name'] == name), None)
        if not window or not number.isdecimal() or not 1 <= int(number) <= window['panes']:
            raise ValueError('Panel activo inválido')
        window['active_pane'] = int(number) - 1
    if args.mouse is not None:
        item['mouse'] = args.mouse == 'on'
    store.validate_workspaces({'format': 'retro-workspaces', 'version': 2, 'workspaces': {'check': item}})


def prompt_edit(args):
    operation = ui.select([('path', 'Directorio', 'Cambiar raíz del proyecto'),
                           ('add', 'Añadir ventana', 'Uno, dos o cuatro paneles'),
                           ('remove', 'Quitar ventana', 'Solo definición'),
                           ('layout', 'Paneles', 'Uno, dos o cuatro'),
                           ('move', 'Mover ventana', 'Cambiar orden'),
                           ('rename', 'Renombrar ventana', 'Conservar los paneles'),
                           ('window-path', 'Ruta de ventana', 'Directorio inicial'),
                           ('panel-path', 'Ruta de panel', 'Directorio inicial'),
                           ('panel-name', 'Nombre de panel', 'Título de panel'),
                           ('active-window', 'Ventana activa', 'Número desde uno'),
                           ('active-pane', 'Panel activo', 'Número desde uno'),
                           ('mouse', 'Ratón', 'Activar o desactivar')], 'Editar espacio')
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
    elif operation == 'rename':
        old = input('Ventana (Enter cancela): ').strip()
        new = input('Nuevo nombre (Enter cancela): ').strip()
        args.rename_window = [old, new] if old and new else None
    elif operation in ('window-path', 'panel-path', 'panel-name', 'active-pane'):
        name = input('Ventana (Enter cancela): ').strip()
        number = input('Panel [1-4, Enter cancela]: ').strip() if operation != 'window-path' else None
        value = input('Ruta o nombre (Enter cancela): ').strip() if operation != 'active-pane' else None
        if name and (operation == 'window-path' or number) and (operation == 'active-pane' or value):
            setattr(args, operation.replace('-', '_'), [name, number, value] if operation.startswith('panel-') else [name, value] if operation == 'window-path' else [name, number])
    elif operation == 'active-window':
        args.active_window = input('Ventana [1-12, Enter cancela]: ').strip() or None
    elif operation == 'mouse':
        value = input('Ratón [on/off, Enter cancela]: ').strip()
        args.mouse = value if value in ('on', 'off') else None
    else:
        return False
    return any((args.path, args.add_window, args.remove_window, args.rename_window,
                args.move_window, args.layout, args.window_path, args.panel_path,
                args.panel_name, args.active_window, args.active_pane, args.mouse))


def save(name, data):
    """Capture only a marked Retro session's layout and directories."""
    if not active(name):
        raise ValueError('Solo se puede guardar una sesión Retro activa')
    target = session(name)
    rows = tmux('list-windows', '-t', target, '-F', '#{window_id}\t#{window_name}\t#{window_active}').stdout.splitlines()
    windows = []
    active_window = 0
    for index, row in enumerate(rows):
        wid, title, selected = row.split('\t')
        store.check_name(title, window=True)
        panes = visual_panes(wid)
        pane_rows = [tmux('display-message', '-p', '-t', pane,
                          '#{pane_current_path}\t#{@retro_panel_name}\t#{pane_active}').stdout.strip()
                     for pane in panes]
        if len(pane_rows) not in (1, 2, 4):
            raise ValueError(f'Distribución de {title} no compatible: se admiten 1, 2 o 4 paneles')
        paths, names, active_pane = [], [], 0
        for pane_index, pane_row in enumerate(pane_rows):
            path, pane_title, pane_selected = pane_row.split('\t')
            paths.append(store.directory(path))
            names.append(pane_title if store.WINDOW.fullmatch(pane_title) else None)
            if pane_selected == '1':
                active_pane = pane_index
        windows.append({'name': title, 'panes': len(paths), 'path': None,
                        'panel_paths': paths, 'panel_names': names, 'active_pane': active_pane,
                        'layout': tmux('display-message', '-p', '-t', wid, '#{window_layout}').stdout.strip()})
        if selected == '1':
            active_window = index
    if not 1 <= len(windows) <= 12:
        raise ValueError('Se admiten entre 1 y 12 ventanas')
    mouse = tmux('show-options', '-v', '-t', target, 'mouse').stdout.strip() == 'on'
    old = data['workspaces'].get(name)
    root = old['path'] if old else windows[0]['panel_paths'][0]
    data['workspaces'][name] = {'path': root, 'windows': windows,
                                'active_window': active_window, 'mouse': mouse}
    store.write_file(store.WORKSPACES, data)
    print(f'Distribución guardada: {name}')


def _main(selected_args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', nargs='?', choices=('create', 'open', 'list', 'edit', 'rename', 'remove', 'detach', 'stop', 'save', 'export', 'import'))
    parser.add_argument('name', nargs='?')
    parser.add_argument('value', nargs='?')
    parser.add_argument('--path')
    parser.add_argument('--template', choices=tuple(TEMPLATES), default='minimal')
    parser.add_argument('--add-window')
    parser.add_argument('--remove-window')
    parser.add_argument('--rename-window', nargs=2)
    parser.add_argument('--move-window', nargs=2)
    parser.add_argument('--layout', nargs=2, metavar=('VENTANA', 'PANELES'))
    parser.add_argument('--window-path', nargs=2, metavar=('VENTANA', 'RUTA'))
    parser.add_argument('--panel-path', nargs=3, metavar=('VENTANA', 'PANEL', 'RUTA'))
    parser.add_argument('--panel-name', nargs=3, metavar=('VENTANA', 'PANEL', 'NOMBRE'))
    parser.add_argument('--active-window')
    parser.add_argument('--active-pane', nargs=2, metavar=('VENTANA', 'PANEL'))
    parser.add_argument('--mouse', choices=('on', 'off'))
    parser.add_argument('--panes', type=int, choices=(1, 2, 4))
    parser.add_argument('--yes', action='store_true')
    parser.add_argument('--no-attach', action='store_true')
    parser.add_argument('--include-paths', action='store_true')
    parser.add_argument('--allow-absolute-paths', action='store_true')
    args = selected_args or parser.parse_args()
    try:
        data = store.upgrade_workspaces(store.load_workspaces())
        items = data['workspaces']
        action, name = args.action, args.name
        if action is None:
            action = ui.select([('list', 'Listar', 'Definiciones y sesiones'), ('create', 'Crear', 'Nueva definición'),
                                ('open', 'Abrir', 'Reanudar o crear sesión'), ('edit', 'Editar', 'Ruta y paneles'),
                                ('save', 'Guardar sesión', 'Captura distribución y directorios'),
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
                name = ui.select([(key, key, ('RUTA INEXISTENTE: ' if missing_paths(item) else '') + (item['path'] or 'ruta pendiente')) for key, item in sorted(items.items())], 'Espacios') if items else None
                if not name:
                    return
                if action == 'edit':
                    if not prompt_edit(args):
                        return
            if action in ('create', 'edit', 'save', 'remove'):
                args.action, args.name = action, name
                return main(args)
        if action == 'list':
            for key, item in sorted(items.items()):
                state = 'activa' if active(key) else 'detenida'
                missing = missing_paths(item)
                print(f'{key}\t{state}\t{item["path"] or "ruta pendiente"}\t{len(item["windows"])} ventanas' +
                      (f'\trutas inexistentes: {", ".join(missing)}' if missing else ''))
            return
        if action == 'detach':
            if not os.environ.get('TMUX') or os.environ['TMUX'].split(',', 1)[0] != str(SOCKET):
                raise ValueError('No estás dentro de Retro Workspace')
            tmux('detach-client', capture=False)
            return
        if action == 'export':
            exported = portable_data(data, args.include_paths)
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
            store.upgrade_workspaces(imported)
            for key, item in imported['workspaces'].items():
                item['path'] = imported_path(item['path'], args.allow_absolute_paths) or store.directory(os.getcwd())
                for window in item['windows']:
                    window['path'] = imported_path(window['path'], args.allow_absolute_paths)
                for window in item['windows']:
                    window['panel_paths'] = [imported_path(path, args.allow_absolute_paths) if path else None
                                             for path in window['panel_paths']]
                    window.pop('layout', None)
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
            item = {'path': store.directory(args.path or os.getcwd()), 'active_window': 0, 'mouse': False,
                    'windows': [{'name': title, 'panes': count, 'path': None, 'panel_paths': [None] * count,
                                 'panel_names': [None] * count, 'active_pane': 0}
                                for title, count in TEMPLATES[args.template]]}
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
        if action == 'save':
            save(name, data)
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
                tmux('set-option', '-t', session(args.value), '@retro_workspace_name', args.value)
            items[args.value] = items.pop(name)
        elif action == 'edit':
            if not any((args.path, args.add_window, args.remove_window, args.rename_window, args.move_window,
                        args.layout, args.window_path, args.panel_path, args.panel_name,
                        args.active_window, args.active_pane, args.mouse)):
                if not sys.stdin.isatty():
                    raise ValueError('Usa --path, --add-window, --remove-window, --rename-window, --move-window o --layout')
                if not prompt_edit(args):
                    return
            edit(items[name], args)
        store.write_file(store.WORKSPACES, data)
    except KeyboardInterrupt:
        return 130
    except EOFError:
        return
    except (ValueError, OSError, UnicodeError, json.JSONDecodeError) as exc:
        ui.play_event('error')
        parser.exit(2, f'Error: {exc}\n')


def main(selected_args=None):
    try:
        action = selected_args.action if selected_args else (sys.argv[1] if len(sys.argv) > 1 else None)
        if action in ('create', 'edit', 'rename', 'remove', 'import', 'save'):
            with lifecycle_lock.hold():
                return _main(selected_args)
        return _main(selected_args)
    except (ValueError, OSError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
