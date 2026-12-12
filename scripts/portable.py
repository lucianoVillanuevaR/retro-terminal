#!/usr/bin/env python3
"""Portable, versioned Retro Terminal preferences."""
import argparse
import copy
import json
import os
from pathlib import Path
import stat
import sys
import tomllib

import preferences
import theme
import workspace_store as workspace
import lifecycle_lock

KEYS = ('prompt', 'profile', 'font', 'font_size', 'opacity', 'cursor_shape', 'experience', 'experience_mode', 'animation',
        'animation_speed', 'animation_duration', 'banner', 'sound', 'sound_volume',
        'notify', 'notify_threshold', 'sound_startup', 'sound_navigation',
        'sound_confirm', 'sound_error', 'sound_complete', 'sound_theme')


def read_limited(source, limit):
    for parent in Path(source).absolute().parents:
        if parent.is_symlink():
            raise ValueError('La ruta de intercambio contiene un enlace')
    descriptor = os.open(source, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, 'rb') as stream:
        details = os.fstat(stream.fileno())
        if not stat.S_ISREG(details.st_mode) or details.st_nlink != 1 or details.st_mode & 0o022:
            raise ValueError('El archivo de intercambio no es regular')
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError('El archivo de intercambio excede el tamaño permitido')
    return raw.decode('utf-8')


def pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f'Campo duplicado: {key}')
        result[key] = value
    return result


def validate(data):
    if not isinstance(data, dict) or set(data) not in ({'format', 'version', 'preferences', 'theme'},
                                                      {'format', 'version', 'preferences', 'theme', 'marks', 'workspaces'}):
        raise ValueError('Estructura de intercambio inválida')
    expected = 2 if 'marks' in data else 1
    if data['format'] != 'retro-terminal' or type(data['version']) is not int or data['version'] != expected:
        raise ValueError('Versión de intercambio incompatible')
    if expected == 2:
        workspace.validate_marks(data['marks'], check_paths=False)
        workspace.validate_workspaces(data['workspaces'], check_paths=False)
    prefs = data['preferences']
    if not isinstance(prefs, dict) or set(prefs) - set(KEYS):
        raise ValueError('Preferencias desconocidas')
    for key, value in prefs.items():
        if not isinstance(value, str):
            raise ValueError(f'Valor inválido: {key}')
        preferences.validate(key, value)
    selected = data['theme']
    if not isinstance(selected, dict) or set(selected) != {'name', 'palette'}:
        raise ValueError('Tema inválido')
    name, palette = selected['name'], selected['palette']
    if not isinstance(name, str) or not theme.NAME.fullmatch(name):
        raise ValueError('Nombre de tema inválido')
    if name in theme.CHOICES:
        if palette is not None:
            raise ValueError('El tema integrado no debe incluir paleta')
    else:
        if not isinstance(palette, dict):
            raise ValueError('Falta paleta personal')
        theme.builder.validate_palette(palette)
    return name, palette


def export(target, include_workspace=False, include_paths=False):
    name = theme.active()
    if not name or not theme.managed():
        raise ValueError('No hay tema activo gestionado')
    prefs = {key: preferences.read(key) for key in KEYS if preferences.read(key)}
    data = {'format': 'retro-terminal', 'version': 2 if include_workspace else 1, 'preferences': prefs,
            'theme': {'name': name, 'palette': None if name in theme.CHOICES else theme.palette(name)}}
    if include_workspace:
        marks = workspace.load_marks()
        spaces = workspace.upgrade_workspaces(workspace.load_workspaces())
        data['marks'] = {'format': 'retro-marks', 'version': 1,
                         'marks': marks['marks'] if include_paths else {key: None for key in marks['marks']}}
        data['workspaces'] = copy.deepcopy(spaces)
        for item in data['workspaces']['workspaces'].values():
            for window in item['windows']:
                window.pop('layout', None)
        if not include_paths:
            for item in data['workspaces']['workspaces'].values():
                item['path'] = None
                for window in item['windows']:
                    window['path'] = None
                    window['panel_paths'] = [None] * window['panes']
    descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, 'w', encoding='utf-8') as stream:
        stream.write(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    print(f'Exportado: {target}')


def import_file(source, allow_absolute_paths=False):
    with lifecycle_lock.hold():
        return _import_file(source, allow_absolute_paths)


def _import_file(source, allow_absolute_paths=False):
    import snapshot
    snapshot.check_pending()
    data = json.loads(read_limited(source, 65536), object_pairs_hook=pairs)
    name, palette = validate(data)
    if data['version'] == 2:
        for path in data['marks']['marks'].values():
            if path is not None and Path(path).is_absolute() and not allow_absolute_paths:
                raise ValueError('Las rutas absolutas requieren --allow-absolute-paths')
        workspace.upgrade_workspaces(data['workspaces'])
        for item in data['workspaces']['workspaces'].values():
            for holder, key in [(item, 'path'), *[(window, 'path') for window in item['windows']]]:
                path = holder[key]
                if path is not None and Path(path).is_absolute() and not allow_absolute_paths:
                    raise ValueError('Las rutas absolutas requieren --allow-absolute-paths')
                holder[key] = workspace.imported_directory(path) if path is not None else None
            item['path'] = item['path'] or workspace.directory(os.getcwd())
            for window in item['windows']:
                window.pop('layout', None)
                for index, path in enumerate(window['panel_paths']):
                    if path is not None and Path(path).is_absolute() and not allow_absolute_paths:
                        raise ValueError('Las rutas absolutas requieren --allow-absolute-paths')
                    window['panel_paths'][index] = workspace.imported_directory(path) if path else None
        for key, path in data['marks']['marks'].items():
            if path is not None:
                data['marks']['marks'][key] = workspace.imported_directory(path)
        existing_marks = workspace.load_marks()['marks']
        existing_spaces = workspace.upgrade_workspaces(workspace.load_workspaces())['workspaces']
        if any(key in existing_marks and existing_marks[key] != path for key, path in data['marks']['marks'].items() if path is not None):
            raise ValueError('Marcador existente distinto')
        if any(key in existing_spaces and existing_spaces[key] != value for key, value in data['workspaces']['workspaces'].items()):
            raise ValueError('Espacio existente distinto')
        merged_marks = {**existing_marks, **{key: path for key, path in data['marks']['marks'].items()
                                            if key not in existing_marks or path is not None}}
        merged_spaces = {**existing_spaces, **data['workspaces']['workspaces']}
        for merged, validator in (({**data['marks'], 'marks': merged_marks}, workspace.validate_marks),
                                  ({**data['workspaces'], 'workspaces': merged_spaces}, workspace.validate_workspaces)):
            validator(merged, check_paths=False)
            workspace.encoded(merged)
    if not theme.managed():
        raise ValueError('La instalación no está gestionada')
    if palette is not None and theme.path(name).exists():
        if theme.palette(name) != palette:
            raise ValueError('Ya existe un tema personal distinto con ese nombre')
    with snapshot.transaction('pre-import', new_theme=name if palette is not None and not theme.path(name).exists() else None):
        _apply(data, name, palette)


def _apply(data, name, palette):
    if palette is not None and not theme.path(name).exists():
        theme.save(name, palette)
    preferences.prepare()
    for key, value in data['preferences'].items():
        preferences.write(key, value)
    preferences.render_existing()
    if data['version'] == 2:
        marks = workspace.load_marks()
        marks['marks'].update({key: path for key, path in data['marks']['marks'].items()
                               if key not in marks['marks'] or path is not None})
        spaces = workspace.upgrade_workspaces(workspace.load_workspaces())
        spaces['workspaces'].update(data['workspaces']['workspaces'])
        workspace.write_file(workspace.MARKS, marks)
        workspace.write_file(workspace.WORKSPACES, spaces)
    theme.select(name)
    print('Preferencias importadas')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('export', 'import'))
    parser.add_argument('file', type=Path)
    parser.add_argument('--include-workspace', action='store_true')
    parser.add_argument('--include-paths', action='store_true')
    parser.add_argument('--allow-absolute-paths', action='store_true')
    args = parser.parse_args()
    try:
        if args.action == 'export':
            export(args.file, args.include_workspace, args.include_paths)
        else:
            import_file(args.file, args.allow_absolute_paths)
    except (ValueError, OSError, UnicodeError, json.JSONDecodeError, tomllib.TOMLDecodeError) as exc:
        parser.exit(2, f'Error: {exc}\n')


if __name__ == '__main__':
    main()
