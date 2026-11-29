#!/usr/bin/env python3
"""Portable, versioned Retro Terminal preferences."""
import argparse
import json
import os
from pathlib import Path
import stat
import sys
import tomllib

import preferences
import theme

KEYS = ('prompt', 'profile', 'font', 'font_size', 'opacity', 'experience', 'animation',
        'animation_speed', 'animation_duration', 'banner', 'sound', 'sound_volume',
        'notify', 'notify_threshold', 'sound_startup', 'sound_navigation',
        'sound_confirm', 'sound_error', 'sound_complete', 'sound_theme')


def read_limited(source, limit):
    descriptor = os.open(source, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(descriptor, 'rb') as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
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
    if not isinstance(data, dict) or set(data) != {'format', 'version', 'preferences', 'theme'}:
        raise ValueError('Estructura de intercambio inválida')
    if data['format'] != 'retro-terminal' or type(data['version']) is not int or data['version'] != 1:
        raise ValueError('Versión de intercambio incompatible')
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


def export(target):
    name = theme.active()
    if not name or not theme.managed():
        raise ValueError('No hay tema activo gestionado')
    prefs = {key: preferences.read(key) for key in KEYS if preferences.read(key)}
    data = {'format': 'retro-terminal', 'version': 1, 'preferences': prefs,
            'theme': {'name': name, 'palette': None if name in theme.CHOICES else theme.palette(name)}}
    descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, 'w', encoding='utf-8') as stream:
        stream.write(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    print(f'Exportado: {target}')


def import_file(source):
    data = json.loads(read_limited(source, 16384), object_pairs_hook=pairs)
    name, palette = validate(data)
    if not theme.managed():
        raise ValueError('La instalación no está gestionada')
    if palette is not None and theme.path(name).exists():
        if theme.palette(name) != palette:
            raise ValueError('Ya existe un tema personal distinto con ese nombre')
    import snapshot
    snapshot.create('pre-import')
    if palette is not None and not theme.path(name).exists():
        theme.save(name, palette)
    preferences.prepare()
    for key, value in data['preferences'].items():
        preferences.write(key, value)
    preferences.render_existing()
    theme.select(name)
    print('Preferencias importadas')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('export', 'import'))
    parser.add_argument('file', type=Path)
    args = parser.parse_args()
    try:
        if args.action == 'export':
            export(args.file)
        else:
            import_file(args.file)
    except (ValueError, OSError, UnicodeError, json.JSONDecodeError, tomllib.TOMLDecodeError) as exc:
        parser.exit(2, f'Error: {exc}\n')


if __name__ == '__main__':
    main()
