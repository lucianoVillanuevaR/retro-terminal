#!/usr/bin/env python3
"""Strict, private XDG JSON storage shared by marks and workspaces."""
import json
import os
from pathlib import Path
import re
import stat
import lifecycle_lock
import atomic_state

CONFIG = Path(os.environ.get('XDG_CONFIG_HOME', str(Path.home() / '.config'))) / 'retro-terminal'
MARKS = CONFIG / 'marks.json'
WORKSPACES = CONFIG / 'workspaces.json'
NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,39}\Z')
WINDOW = re.compile(r'[A-Za-z0-9][A-Za-z0-9 _-]{0,39}\Z')
LAYOUT = re.compile(r'[0-9a-f]{4},[0-9x,{}\[\]]{1,1024}\Z')
LIMIT = 65536


def validate_layout(value, pane_count):
    """Accept only geometry produced by classic tmux or tmux 3.8 JSON layouts."""
    if not isinstance(value, str) or len(value) > 4096:
        raise ValueError('Distribución Tmux inválida')
    if LAYOUT.fullmatch(value):
        return
    try:
        data = json.loads(value, object_pairs_hook=pairs)
    except (ValueError, TypeError) as exc:
        raise ValueError('Distribución Tmux inválida') from exc
    if not isinstance(data, dict) or set(data) != {'V', 'L'} or data['V'] != 2:
        raise ValueError('Distribución Tmux inválida')

    def visit(node, depth=0):
        if depth > 4 or not isinstance(node, dict) or node.get('t') not in ('p', 'h', 'v'):
            raise ValueError('Distribución Tmux inválida')
        if set(node) - {'t', 'w', 'h', 'x', 'y', 'a', 'l', 'i', 'I', 'c'} or not {'t', 'w', 'h', 'x', 'y'} <= set(node):
            raise ValueError('Distribución Tmux inválida')
        for key in ('w', 'h', 'x', 'y'):
            if type(node[key]) is not int or not 0 <= node[key] <= 10000:
                raise ValueError('Distribución Tmux inválida')
        if 'a' in node and type(node['a']) is not bool:
            raise ValueError('Distribución Tmux inválida')
        if 'l' in node and (type(node['l']) is not int or not 0 <= node['l'] <= 4):
            raise ValueError('Distribución Tmux inválida')
        if node['t'] == 'p':
            if 'c' in node or type(node.get('i')) is not int or not 0 <= node['i'] < pane_count or not re.fullmatch(r'%[0-9]+', node.get('I', '')):
                raise ValueError('Distribución Tmux inválida')
            return 1
        if 'i' in node or 'I' in node or not isinstance(node.get('c'), list) or not 2 <= len(node['c']) <= pane_count:
            raise ValueError('Distribución Tmux inválida')
        return sum(visit(child, depth + 1) for child in node['c'])

    if visit(data['L']) != pane_count:
        raise ValueError('Distribución Tmux inválida')


def check_name(value, window=False):
    if not isinstance(value, str) or not (WINDOW if window else NAME).fullmatch(value):
        raise ValueError('Nombre inválido: usa letras ASCII, números, guion o guion bajo; en ventanas también espacios')
    return value


def directory(value, *, must_exist=True):
    if not isinstance(value, str) or not value or any(ord(ch) < 32 or ord(ch) == 127 for ch in value) or len(value) > 4096:
        raise ValueError('Ruta inválida')
    path = Path(value).expanduser().absolute()
    if must_exist and not path.is_dir():
        raise ValueError(f'Directorio inexistente: {path}')
    return str(path)


def imported_directory(value):
    if value.startswith('~') or '..' in Path(value).parts:
        raise ValueError('Ruta importada insegura: no se admite ~ ni ..')
    path = Path(directory(value))
    for parent in (path, *path.parents):
        if parent.is_symlink():
            raise ValueError('La ruta importada contiene un enlace simbólico')
    return str(path)


def pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f'Campo duplicado: {key}')
        result[key] = value
    return result


def read_file(path):
    for parent in path.absolute().parents:
        if parent.is_symlink():
            raise ValueError('La ruta contiene un enlace inesperado')
    if CONFIG.parent.is_symlink() or CONFIG.is_symlink() or path.is_symlink():
        raise ValueError('Enlace inesperado en el estado XDG')
    if not path.exists():
        return None
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, 'rb') as stream:
        details = os.fstat(stream.fileno())
        if not stat.S_ISREG(details.st_mode) or details.st_nlink != 1 or details.st_size > LIMIT:
            raise ValueError('Archivo XDG inválido o demasiado grande')
        if details.st_mode & 0o022:
            raise ValueError('Archivo de intercambio escribible por otros usuarios')
        if path in (MARKS, WORKSPACES) and details.st_mode & 0o077:
            raise ValueError('Estado XDG con permisos inseguros')
        data = stream.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError('Archivo XDG demasiado grande')
    return json.loads(data.decode('utf-8'), object_pairs_hook=pairs)


def write_file(path, data):
    with lifecycle_lock.hold():
        return _write_file(path, data)


def encoded(data):
    raw = (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode()
    if len(raw) > LIMIT:
        raise ValueError('Estado XDG demasiado grande')
    return raw


def _write_file(path, data):
    if CONFIG.parent.is_symlink() or CONFIG.is_symlink() or path.is_symlink() or (CONFIG.exists() and not CONFIG.is_dir()):
        raise ValueError('Estado XDG no gestionado')
    if path == MARKS:
        validate_marks(data, check_paths=False)
    elif path == WORKSPACES:
        validate_workspaces(data, check_paths=False)
    else:
        raise ValueError('Destino XDG fuera del estado gestionado')
    raw = encoded(data)
    CONFIG.mkdir(parents=True, exist_ok=True, mode=0o700)
    CONFIG.chmod(0o700)
    atomic_state.replace(path, raw)


def validate_marks(data, *, check_paths=True):
    if not isinstance(data, dict) or set(data) != {'format', 'version', 'marks'} or data['format'] != 'retro-marks' or type(data['version']) is not int or data['version'] != 1:
        raise ValueError('Formato de marcadores inválido')
    marks = data['marks']
    if not isinstance(marks, dict) or len(marks) > 100:
        raise ValueError('Lista de marcadores inválida')
    for name, path in marks.items():
        check_name(name)
        if check_paths:
            directory(path)
        elif path is not None and (not isinstance(path, str) or len(path) > 4096):
            raise ValueError('Ruta portable inválida')
    return data


def validate_workspaces(data, *, check_paths=True):
    if not isinstance(data, dict) or set(data) != {'format', 'version', 'workspaces'} or data['format'] != 'retro-workspaces' or type(data['version']) is not int or data['version'] not in (1, 2):
        raise ValueError('Formato de espacios inválido')
    items = data['workspaces']
    if not isinstance(items, dict) or len(items) > 50:
        raise ValueError('Lista de espacios inválida')
    for name, item in items.items():
        check_name(name)
        allowed = {'path', 'windows'} if data['version'] == 1 else {'path', 'windows', 'active_window', 'mouse'}
        if not isinstance(item, dict) or set(item) != allowed:
            raise ValueError('Definición de espacio inválida')
        if data['version'] == 2 and (type(item['mouse']) is not bool or type(item['active_window']) is not int):
            raise ValueError('Selección de ventana o ratón inválido')
        path = item['path']
        if check_paths:
            directory(path)
        elif path is not None and (not isinstance(path, str) or len(path) > 4096):
            raise ValueError('Ruta portable inválida')
        windows = item['windows']
        if not isinstance(windows, list) or not 1 <= len(windows) <= 12:
            raise ValueError('Ventanas inválidas')
        seen = set()
        for window in windows:
            fields = {'name', 'panes'} if data['version'] == 1 else {'name', 'panes', 'path', 'panel_paths', 'panel_names', 'active_pane'}
            if not isinstance(window, dict) or not (set(window) == fields or
                    data['version'] == 2 and set(window) == fields | {'layout'}) or type(window['panes']) is not int or window['panes'] not in (1, 2, 4):
                raise ValueError('Paneles inválidos')
            if data['version'] == 2:
                if 'layout' in window:
                    validate_layout(window['layout'], window['panes'])
                if type(window['active_pane']) is not int or not 0 <= window['active_pane'] < window['panes']:
                    raise ValueError('Panel activo inválido')
                if not isinstance(window['panel_paths'], list) or len(window['panel_paths']) != window['panes'] or not isinstance(window['panel_names'], list) or len(window['panel_names']) != window['panes']:
                    raise ValueError('Definición de paneles inválida')
                for panel_path in [window['path'], *window['panel_paths']]:
                    if panel_path is not None:
                        if check_paths:
                            directory(panel_path)
                        elif not isinstance(panel_path, str) or len(panel_path) > 4096:
                            raise ValueError('Ruta de panel inválida')
                for panel_name in window['panel_names']:
                    if panel_name is not None:
                        check_name(panel_name, window=True)
            check_name(window['name'], window=True)
            if window['name'] in seen:
                raise ValueError('Nombre de ventana duplicado')
            seen.add(window['name'])
        if data['version'] == 2 and not 0 <= item['active_window'] < len(windows):
            raise ValueError('Ventana activa inválida')
    return data


def upgrade_workspaces(data):
    """Normalize legacy 0.10 definitions in memory; persist only on the next edit."""
    validate_workspaces(data, check_paths=False)
    if data['version'] == 2:
        return data
    for item in data['workspaces'].values():
        item['active_window'] = 0
        item['mouse'] = False
        for window in item['windows']:
            count = window['panes']
            window.update(path=None, panel_paths=[None] * count,
                          panel_names=[None] * count, active_pane=0)
    data['version'] = 2
    return data


def load_marks():
    return validate_marks(read_file(MARKS) or {'format': 'retro-marks', 'version': 1, 'marks': {}}, check_paths=False)


def load_workspaces():
    return validate_workspaces(read_file(WORKSPACES) or {'format': 'retro-workspaces', 'version': 1, 'workspaces': {}}, check_paths=False)
