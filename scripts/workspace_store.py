#!/usr/bin/env python3
"""Strict, private XDG JSON storage shared by marks and workspaces."""
import json
import os
from pathlib import Path
import re
import stat
import tempfile

CONFIG = Path(os.environ.get('XDG_CONFIG_HOME', str(Path.home() / '.config'))) / 'retro-terminal'
MARKS = CONFIG / 'marks.json'
WORKSPACES = CONFIG / 'workspaces.json'
NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,39}\Z')
WINDOW = re.compile(r'[A-Za-z0-9][A-Za-z0-9 _-]{0,39}\Z')
LIMIT = 65536


def check_name(value, window=False):
    if not isinstance(value, str) or not (WINDOW if window else NAME).fullmatch(value):
        raise ValueError('Nombre inválido: usa letras ASCII, números, guion o guion bajo; en ventanas también espacios')
    return value


def directory(value, *, must_exist=True):
    if not isinstance(value, str) or not value or '\x00' in value or len(value) > 4096:
        raise ValueError('Ruta inválida')
    path = Path(value).expanduser().absolute()
    if must_exist and not path.is_dir():
        raise ValueError(f'Directorio inexistente: {path}')
    return str(path)


def imported_directory(value):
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
    if CONFIG.parent.is_symlink() or CONFIG.is_symlink() or path.is_symlink():
        raise ValueError('Enlace inesperado en el estado XDG')
    if not path.exists():
        return None
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(descriptor, 'rb') as stream:
        details = os.fstat(stream.fileno())
        if not stat.S_ISREG(details.st_mode) or details.st_size > LIMIT:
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
    if CONFIG.parent.is_symlink() or CONFIG.is_symlink() or path.is_symlink() or (CONFIG.exists() and not CONFIG.is_dir()):
        raise ValueError('Estado XDG no gestionado')
    if path == MARKS:
        validate_marks(data, check_paths=False)
    elif path == WORKSPACES:
        validate_workspaces(data, check_paths=False)
    else:
        raise ValueError('Destino XDG fuera del estado gestionado')
    CONFIG.mkdir(parents=True, exist_ok=True, mode=0o700)
    CONFIG.chmod(0o700)
    raw = (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode()
    if len(raw) > LIMIT:
        raise ValueError('Estado XDG demasiado grande')
    with tempfile.NamedTemporaryFile('wb', dir=CONFIG, prefix='.retro-', delete=False) as stream:
        stream.write(raw)
        temporary = Path(stream.name)
    temporary.chmod(0o600)
    os.replace(temporary, path)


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
    if not isinstance(data, dict) or set(data) != {'format', 'version', 'workspaces'} or data['format'] != 'retro-workspaces' or type(data['version']) is not int or data['version'] != 1:
        raise ValueError('Formato de espacios inválido')
    items = data['workspaces']
    if not isinstance(items, dict) or len(items) > 50:
        raise ValueError('Lista de espacios inválida')
    for name, item in items.items():
        check_name(name)
        if not isinstance(item, dict) or set(item) != {'path', 'windows'}:
            raise ValueError('Definición de espacio inválida')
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
            if not isinstance(window, dict) or set(window) != {'name', 'panes'} or type(window['panes']) is not int or window['panes'] not in (1, 2, 4):
                raise ValueError('Paneles inválidos')
            check_name(window['name'], window=True)
            if window['name'] in seen:
                raise ValueError('Nombre de ventana duplicado')
            seen.add(window['name'])
    return data


def load_marks():
    return validate_marks(read_file(MARKS) or {'format': 'retro-marks', 'version': 1, 'marks': {}}, check_paths=False)


def load_workspaces():
    return validate_workspaces(read_file(WORKSPACES) or {'format': 'retro-workspaces', 'version': 1, 'workspaces': {}}, check_paths=False)
