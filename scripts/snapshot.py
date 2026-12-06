#!/usr/bin/env python3
"""Back up and restore Retro Terminal's managed state in XDG state."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys

import preferences
import theme as themes
import workspace_store as workspace
import lifecycle_lock

ROOT = Path(__file__).resolve().parent.parent
CONFIG_HOME = preferences.CONFIG_HOME
DATA_HOME = Path(os.environ.get('XDG_DATA_HOME', str(Path.home() / '.local/share')))
STATE_HOME = Path(os.environ.get('XDG_STATE_HOME', str(Path.home() / '.local/state')))
STATE_DIR = STATE_HOME / 'retro-terminal'
SNAPSHOTS = STATE_DIR / 'snapshots'
MANIFEST = STATE_DIR / 'managed.tsv'
EMULATOR_PATHS = {
    'kitty': CONFIG_HOME / 'kitty/kitty.conf',
    'konsole': DATA_HOME / 'konsole/RetroTerminal.profile',
    'alacritty': CONFIG_HOME / 'alacritty/alacritty.toml',
    'ghostty': CONFIG_HOME / 'ghostty/config',
    'wezterm': CONFIG_HOME / 'wezterm/wezterm.lua',
    'xfce': CONFIG_HOME / 'xfce4/terminal/terminalrc',
}
GENERATED_PREFS = {'kitty.conf', 'konsole.profile', 'konsole.colorscheme',
                   'alacritty.toml', 'alacritty.wrapper.toml', 'ghostty.conf',
                   'ghostty.wrapper', 'wezterm.lua', 'wezterm.wrapper.lua',
                   'xfce-terminalrc'}


def validate_preference_file(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 131072:
        raise ValueError(f'Preferencia de respaldo inválida: {path}')
    if path.name == '.managed':
        if path.read_text() != 'Retro Terminal preferences\n':
            raise ValueError('Marcador de preferencias inválido')
    elif path.name in preferences.VALID:
        preferences.validate(path.name, path.read_text().strip())
    elif path.name in GENERATED_PREFS:
        if not path.read_text().startswith((preferences.MARKER, preferences.LUA_MARKER)):
            raise ValueError(f'Archivo generado no gestionado: {path}')
    else:
        raise ValueError(f'Archivo ajeno en preferencias: {path.name}')


def managed_paths():
    if not MANIFEST.is_file() or MANIFEST.is_symlink():
        raise ValueError('No hay manifiesto gestionado válido')
    paths = []
    for row in MANIFEST.read_text().splitlines():
        path = Path(row.split('\t', 1)[0])
        if path not in paths:
            paths.append(path)
    return paths


def theme_name():
    name = themes.active()
    if name is None or not themes.managed():
        raise ValueError('No hay tema activo gestionado')
    return name


def ensure_snapshots():
    if STATE_DIR.is_symlink() or SNAPSHOTS.is_symlink():
        raise ValueError('El directorio de respaldos contiene un enlace inesperado')
    SNAPSHOTS.mkdir(parents=True, exist_ok=True, mode=0o700)
    STATE_DIR.chmod(0o700)
    SNAPSHOTS.chmod(0o700)


def create(label='manual'):
    with lifecycle_lock.hold():
        return _create(label)


def _create(label='manual'):
    if not isinstance(label, str) or len(label) > 100 or any(c in label for c in '\r\n\x00'):
        raise ValueError('Etiqueta de respaldo inválida')
    paths = managed_paths()
    theme = theme_name()
    ensure_snapshots()
    identifier = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + secrets.token_hex(3)
    destination = SNAPSHOTS / identifier
    destination.mkdir(mode=0o700)
    try:
        prefs = destination / 'preferences'
        if preferences.DIR.exists():
            preferences.prepare()
            prefs.mkdir(mode=0o700)
            for source in preferences.DIR.iterdir():
                validate_preference_file(source)
                target = prefs / source.name
                shutil.copyfile(source, target)
                target.chmod(0o600)
        copies = destination / 'managed'
        copies.mkdir(mode=0o700)
        inventory = []
        for index, path in enumerate(paths):
            if not path.is_symlink() or not path.exists():
                raise ValueError(f'Enlace gestionado roto: {path}')
            resolved = path.resolve(strict=True)
            if resolved.is_file():
                target = copies / str(index)
                shutil.copyfile(resolved, target)
                target.chmod(0o600)
                inventory.append(str(path))
        for filename, validator in (('marks.json', workspace.validate_marks),
                                    ('workspaces.json', workspace.validate_workspaces)):
            original = workspace.CONFIG / filename
            data = workspace.read_file(original)
            if data is not None:
                validator(data, check_paths=False)
                saved = destination / filename
                saved.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
                saved.chmod(0o600)
        mode = preferences.read('mode', 'full' if CONFIG_HOME / 'fastfetch/config.jsonc' in paths else 'minimal')
        emulators = [name for name, path in EMULATOR_PATHS.items() if path in paths]
        selected = preferences.read('emulator', emulators[0] if emulators else 'none')
        metadata = {'version': 1, 'label': label, 'theme': theme, 'mode': mode,
                    'emulators': emulators, 'selected_emulator': selected, 'managed_files': inventory}
        if theme not in ('dark', 'amber', 'forest', 'midnight'):
            personal = destination / 'personal-theme.toml'
            shutil.copyfile(CONFIG_HOME / 'retro-terminal/themes' / theme / 'palette.toml', personal)
            personal.chmod(0o600)
        (destination / 'snapshot.json').write_text(json.dumps(metadata, indent=2) + '\n')
        (destination / 'snapshot.json').chmod(0o600)
    except Exception:
        shutil.rmtree(destination)
        raise
    print(f'Respaldo creado: {identifier}')
    return identifier


def load(identifier):
    if not re.fullmatch(r'[0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}', identifier):
        raise ValueError('Identificador de respaldo inválido')
    source = SNAPSHOTS / identifier
    if STATE_DIR.is_symlink() or SNAPSHOTS.is_symlink() or source.is_symlink() or not source.is_dir() or (source / 'snapshot.json').is_symlink() or not (source / 'snapshot.json').is_file() or (source / 'snapshot.json').stat().st_size > 32768:
        raise ValueError('Respaldo no encontrado')
    data = json.loads((source / 'snapshot.json').read_text())
    if not isinstance(data, dict) or set(data) != {'version', 'label', 'theme', 'mode', 'emulators', 'selected_emulator', 'managed_files'}:
        raise ValueError('Formato de respaldo inválido')
    if type(data['version']) is not int or data['version'] != 1 or not isinstance(data['theme'], str) or not themes.NAME.fullmatch(data['theme']):
        raise ValueError('Formato de respaldo inválido')
    if not isinstance(data['label'], str) or len(data['label']) > 100 or any(c in data['label'] for c in '\r\n\x00'):
        raise ValueError('Etiqueta de respaldo inválida')
    if not isinstance(data['managed_files'], list) or any(not isinstance(path, str) for path in data['managed_files']):
        raise ValueError('Inventario de respaldo inválido')
    if data['theme'] not in themes.CHOICES:
        source_palette = source / 'personal-theme.toml'
        if source_palette.is_symlink() or not source_palette.is_file():
            raise ValueError('Falta paleta personal en respaldo')
        themes.import_palette(source_palette)
    if data.get('mode') not in ('minimal', 'full') or data.get('selected_emulator') not in ('none', *EMULATOR_PATHS):
        raise ValueError('Preferencias de respaldo inválidas')
    if not isinstance(data.get('emulators'), list) or any(not isinstance(x, str) or x not in EMULATOR_PATHS for x in data['emulators']):
        raise ValueError('Emuladores de respaldo inválidos')
    prefs = source / 'preferences'
    if prefs.is_symlink():
        raise ValueError('Preferencias de respaldo inválidas')
    if prefs.exists():
        if not prefs.is_dir():
            raise ValueError('Preferencias de respaldo inválidas')
        for path in prefs.iterdir():
            validate_preference_file(path)
    for filename, validator in (('marks.json', workspace.validate_marks),
                                ('workspaces.json', workspace.validate_workspaces)):
        saved = source / filename
        data_file = workspace.read_file(saved)
        if data_file is not None:
            validator(data_file, check_paths=False)
    known = {'snapshot.json', 'preferences', 'managed', 'personal-theme.toml', 'marks.json', 'workspaces.json'}
    if any(path.name not in known or path.is_symlink() for path in source.iterdir()):
        raise ValueError('Archivo ajeno o enlace en respaldo')
    return source, data


def restore(identifier, *, update_recovery=False):
    with lifecycle_lock.hold():
        return _restore(identifier, update_recovery=update_recovery)


def _restore(identifier, *, update_recovery=False):
    source, data = load(identifier)
    emulators = data['emulators'] or ['none']
    mode = data['mode']
    args = ['--config-only'] + (['--minimal'] if mode == 'minimal' else [])
    env = {**os.environ, 'RETRO_PRESERVE_SELECTION': '1'}
    for emulator in emulators:
        subprocess.run([str(ROOT / 'install.sh'), *args, '--emulator', emulator, '--dry-run'], env=env,
                       pass_fds=lifecycle_lock.child_fds(), check=True)
    if not update_recovery:
        safety = create('pre-restore')
        print(f'Estado anterior respaldado: {safety}')
    if data['theme'] not in themes.CHOICES:
        palette = themes.import_palette(source / 'personal-theme.toml')
        themes.save(data['theme'], palette, replace=themes.path(data['theme']).exists())
    preferences.prepare()
    prefs = source / 'preferences'
    if prefs.is_dir():
        for key in preferences.VALID:
            path = prefs / key
            current = preferences.DIR / key
            if path.is_file() and not path.is_symlink():
                preferences.write(key, path.read_text().strip())
            elif current.is_file() and not current.is_symlink():
                current.unlink()
    preferences.write('mode', mode)
    preferences.write('emulator', data['selected_emulator'])
    preferences.ensure(mode, data['selected_emulator'])
    preferences.render_existing()
    for filename, validator, target in (('marks.json', workspace.validate_marks, workspace.MARKS),
                                        ('workspaces.json', workspace.validate_workspaces, workspace.WORKSPACES)):
        saved = source / filename
        data_file = workspace.read_file(saved)
        if data_file is not None:
            validator(data_file, check_paths=False)
            workspace.write_file(target, data_file)
    for emulator in emulators:
        subprocess.run([str(ROOT / 'install.sh'), *args, '--emulator', emulator], env=env,
                       pass_fds=lifecycle_lock.child_fds(), check=True)
    subprocess.run([sys.executable, str(ROOT / 'scripts/theme.py'), data['theme']], env=env,
                   pass_fds=lifecycle_lock.child_fds(), check=True)
    print(f'Respaldo restaurado: {identifier}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('create', 'list', 'restore'))
    parser.add_argument('identifier', nargs='?')
    parser.add_argument('--label', default='manual')
    parser.add_argument('--update-recovery', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    try:
        if args.update_recovery and args.action != 'restore':
            raise ValueError('--update-recovery solo admite restore')
        if args.action == 'create':
            create(args.label)
        elif args.action == 'list':
            if SNAPSHOTS.is_dir() and not SNAPSHOTS.is_symlink() and not STATE_DIR.is_symlink():
                for path in sorted(SNAPSHOTS.iterdir(), reverse=True):
                    if path.is_dir() and not path.is_symlink() and re.fullmatch(r'[0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}', path.name):
                        _, data = load(path.name)
                        print(path.name, data.get('label', ''), data.get('theme', ''))
        else:
            if not args.identifier:
                raise ValueError('Indica el identificador del respaldo')
            restore(args.identifier, update_recovery=args.update_recovery)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f'Error: {exc}\n')


if __name__ == '__main__':
    main()
