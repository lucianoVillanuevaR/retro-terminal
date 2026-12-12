#!/usr/bin/env python3
"""Back up and restore Retro Terminal's managed state in XDG state."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import hashlib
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
import manifest
import atomic_state

ROOT = Path(__file__).resolve().parent.parent
CONFIG_HOME = preferences.CONFIG_HOME
DATA_HOME = Path(os.environ.get('XDG_DATA_HOME', str(Path.home() / '.local/share')))
STATE_HOME = Path(os.environ.get('XDG_STATE_HOME', str(Path.home() / '.local/state')))
STATE_DIR = STATE_HOME / 'retro-terminal'
SNAPSHOTS = STATE_DIR / 'snapshots'
EMULATOR_PATHS = {
    'kitty': CONFIG_HOME / 'kitty/kitty.conf',
    'konsole': DATA_HOME / 'konsole/RetroTerminal.profile',
    'alacritty': CONFIG_HOME / 'alacritty/alacritty.toml',
    'ghostty': CONFIG_HOME / 'ghostty/config',
    'wezterm': CONFIG_HOME / 'wezterm/wezterm.lua',
    'xfce': CONFIG_HOME / 'xfce4/terminal/terminalrc',
}
GENERATED_PREFS = preferences.GENERATED_PREFS
MAX_METADATA = 131072
PENDING = STATE_DIR / 'recovery-pending'


def check_pending():
    if PENDING.exists() or PENDING.is_symlink():
        raise ValueError('Operación interrumpida: ejecuta retro-restore --recover antes de importar o restaurar')
    if (STATE_DIR / 'update-pending').exists() or (STATE_DIR / 'update-pending').is_symlink():
        raise ValueError('Actualización interrumpida: ejecuta retro-update --recover antes de importar o restaurar')


@contextmanager
def transaction(label, new_theme=None, preserve_themes=()):
    check_pending()
    identifier = create(label, preserve_themes=preserve_themes)
    atomic_state.replace(PENDING, json.dumps({'snapshot': identifier, 'new_theme': new_theme}).encode())
    try:
        yield
    except BaseException:
        try:
            recover()
        except BaseException as exc:
            print(f'Recuperación pendiente: retro-restore --recover ({exc})', file=sys.stderr)
        raise
    else:
        atomic_state.remove(PENDING)


def recover():
    with lifecycle_lock.hold():
        if PENDING.is_symlink() or not PENDING.is_file() or PENDING.stat().st_size > 256:
            raise ValueError('No hay un marcador de recuperación válido')
        details = PENDING.stat()
        if details.st_uid != os.geteuid() or details.st_nlink != 1 or details.st_mode & 0o077:
            raise ValueError('Marcador de recuperación inseguro')
        pending = json.loads(PENDING.read_text(), object_pairs_hook=workspace.pairs)
        if not isinstance(pending, dict) or set(pending) != {'snapshot', 'new_theme'}:
            raise ValueError('Marcador de recuperación inválido')
        identifier, name = pending['snapshot'], pending['new_theme']
        if not isinstance(identifier, str) or (name is not None and
                (not isinstance(name, str) or not themes.NAME.fullmatch(name) or name in themes.CHOICES)):
            raise ValueError('Marcador de recuperación inválido')
        _restore(identifier, update_recovery=True)
        if name is not None and themes.path(name).exists():
            directory = themes.path(name)
            palette = themes.palette(name)
            if (set(p.name for p in directory.iterdir()) - {'.managed', 'palette.toml', *themes.builder.render(palette)} or
                    any(p.is_symlink() or not p.is_file() for p in directory.iterdir())):
                raise ValueError('Tema de recuperación contiene archivos ajenos; se conserva')
            shutil.rmtree(directory)
        atomic_state.remove(PENDING)


def validate_preference_file(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 131072:
        raise ValueError(f'Preferencia de respaldo inválida: {path}')
    if path.name == '.managed':
        if path.read_text() != 'Retro Terminal preferences\n':
            raise ValueError('Marcador de preferencias inválido')
    elif path.name == '.schema.json':
        preferences.validate_schema_file(path)
    elif path.name in preferences.VALID:
        preferences.validate(path.name, path.read_text().strip())
    elif path.name in GENERATED_PREFS:
        if not path.read_text().startswith((preferences.MARKER, preferences.LUA_MARKER)):
            raise ValueError(f'Archivo generado no gestionado: {path}')
    else:
        raise ValueError(f'Archivo ajeno en preferencias: {path.name}')


def managed_paths():
    return [path for path, _ in manifest.load()]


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


def snapshot_files(directory):
    """Return every regular payload file; refuse links, special files and excess data."""
    details = directory.stat()
    if details.st_uid != os.geteuid() or details.st_mode & 0o077:
        raise ValueError('Permisos o propietario del respaldo inválidos')
    result = {}
    total = 0
    for parent, dirs, files in os.walk(directory, followlinks=False):
        base = Path(parent)
        for name in dirs:
            path = base / name
            details = path.lstat()
            if (path.is_symlink() or name not in ('preferences', 'managed') or base != directory or
                    details.st_uid != os.geteuid() or details.st_mode & 0o077):
                raise ValueError('Directorio inesperado en respaldo')
        for name in files:
            path = base / name
            details = path.lstat()
            if (not path.is_file() or path.is_symlink() or details.st_nlink != 1 or
                    details.st_uid != os.geteuid() or details.st_mode & 0o077 or details.st_size > 1048576):
                raise ValueError(f'Archivo inválido en respaldo: {path}')
            total += details.st_size
            if total > 8 * 1048576:
                raise ValueError('Respaldo demasiado grande')
            result[path.relative_to(directory).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def sync_tree(directory):
    for parent, _, files in os.walk(directory):
        for name in files:
            fd = os.open(Path(parent) / name, os.O_RDONLY | os.O_NOFOLLOW)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
    for parent, _, _ in os.walk(directory, topdown=False):
        atomic_state.sync_dir(parent)


def create(label='manual', *, preserve_themes=()):
    with lifecycle_lock.hold():
        return _create(label, preserve_themes=preserve_themes)


def _create(label='manual', *, preserve_themes=()):
    if not isinstance(label, str) or len(label) > 100 or any(c in label for c in '\r\n\x00'):
        raise ValueError('Etiqueta de respaldo inválida')
    preferences.check_schema()
    paths = managed_paths()
    theme = theme_name()
    themes.palette(theme)
    if themes.PERSONAL.is_symlink():
        raise ValueError('Directorio de temas personales enlazado inesperadamente')
    roots = [ROOT.resolve(), preferences.DIR.resolve(), themes.PERSONAL.resolve()]
    version = CONFIG_HOME / 'retro-terminal/VERSION'
    if version.is_symlink():
        previous = version.resolve(strict=True).parent
        if (previous / 'scripts/manifest.py').is_file() and (previous / 'config/fish/config.fish').is_file():
            roots.append(previous)
    ensure_snapshots()
    identifier = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + secrets.token_hex(3)
    destination = SNAPSHOTS / identifier
    staging = SNAPSHOTS / ('.creating-' + identifier)
    staging.mkdir(mode=0o700)
    try:
        prefs = staging / 'preferences'
        if preferences.DIR.exists():
            preferences.prepare()
            prefs.mkdir(mode=0o700)
            for source in preferences.DIR.iterdir():
                validate_preference_file(source)
                target = prefs / source.name
                shutil.copyfile(source, target)
                target.chmod(0o600)
        if not (prefs / '.managed').is_file():
            raise ValueError('Falta el estado de preferencias gestionadas')
        copies = staging / 'managed'
        copies.mkdir(mode=0o700)
        inventory = []
        for path in paths:
            if not path.is_symlink() or not path.exists():
                raise ValueError(f'Enlace gestionado roto: {path}')
            resolved = path.resolve(strict=True)
            if not any(resolved.is_relative_to(root) for root in roots):
                raise ValueError(f'Enlace gestionado apunta fuera del proyecto: {path}')
            if resolved.is_file():
                target = copies / str(len(inventory))
                if resolved.stat().st_size > 1048576:
                    raise ValueError(f'Archivo gestionado demasiado grande: {path}')
                shutil.copyfile(resolved, target)
                target.chmod(0o600)
                inventory.append(str(path))
        for filename, validator in (('marks.json', workspace.validate_marks),
                                    ('workspaces.json', workspace.validate_workspaces)):
            original = workspace.CONFIG / filename
            data = workspace.read_file(original)
            if data is not None:
                validator(data, check_paths=False)
                saved = staging / filename
                saved.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
                saved.chmod(0o600)
        mode = preferences.read('mode', 'full' if CONFIG_HOME / 'fastfetch/config.jsonc' in paths else 'minimal')
        emulators = [name for name, path in EMULATOR_PATHS.items() if path in paths]
        selected = preferences.read('emulator', emulators[0] if emulators else 'none')
        metadata = {'version': 2, 'label': label, 'theme': theme, 'mode': mode,
                    'emulators': emulators, 'selected_emulator': selected, 'managed_files': inventory}
        if theme not in ('dark', 'amber', 'forest', 'midnight'):
            personal = staging / 'personal-theme.toml'
            shutil.copyfile(CONFIG_HOME / 'retro-terminal/themes' / theme / 'palette.toml', personal)
            personal.chmod(0o600)
        preserved = {name: themes.contents(name) for name in set(preserve_themes)
                     if name not in themes.CHOICES and themes.path(name).exists()}
        if preserved:
            encoded = (json.dumps(preserved, ensure_ascii=False) + '\n').encode()
            if len(encoded) > 1048576:
                raise ValueError('Temas de recuperación demasiado grandes')
            atomic_state.replace(staging / 'rollback-themes.json', encoded)
        metadata['files'] = snapshot_files(staging)
        encoded = (json.dumps(metadata, indent=2) + '\n').encode()
        if len(encoded) > MAX_METADATA:
            raise ValueError('Metadata del respaldo demasiado grande')
        atomic_state.replace(staging / 'snapshot.json', encoded)
        sync_tree(staging)
        if destination.exists() or destination.is_symlink():
            raise ValueError('Identificador de respaldo ya existente')
        os.rename(staging, destination)
        atomic_state.sync_dir(SNAPSHOTS)
    except Exception:
        if staging.exists():
            shutil.rmtree(staging)
        raise
    print(f'Respaldo creado: {identifier}')
    return identifier


def load(identifier):
    if not re.fullmatch(r'[0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}', identifier):
        raise ValueError('Identificador de respaldo inválido')
    source = SNAPSHOTS / identifier
    if STATE_DIR.is_symlink() or SNAPSHOTS.is_symlink() or source.is_symlink() or not source.is_dir() or (source / 'snapshot.json').is_symlink() or not (source / 'snapshot.json').is_file() or (source / 'snapshot.json').stat().st_size > MAX_METADATA:
        raise ValueError('Respaldo no encontrado')
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('Clave duplicada en respaldo')
            result[key] = value
        return result
    data = json.loads((source / 'snapshot.json').read_text(), object_pairs_hook=unique)
    basic = {'version', 'label', 'theme', 'mode', 'emulators', 'selected_emulator', 'managed_files'}
    if not isinstance(data, dict) or data.get('version') not in (1, 2) or set(data) != (basic | ({'files'} if data['version'] == 2 else set())):
        raise ValueError('Formato de respaldo inválido')
    if type(data['version']) is not int or not isinstance(data['theme'], str) or not themes.NAME.fullmatch(data['theme']):
        raise ValueError('Formato de respaldo inválido')
    if not isinstance(data['label'], str) or len(data['label']) > 100 or any(c in data['label'] for c in '\r\n\x00'):
        raise ValueError('Etiqueta de respaldo inválida')
    if not isinstance(data['managed_files'], list) or any(not isinstance(path, str) for path in data['managed_files']):
        raise ValueError('Inventario de respaldo inválido')
    if len(data['managed_files']) > manifest.MAX_ROWS or len(set(data['managed_files'])) != len(data['managed_files']):
        raise ValueError('Inventario de respaldo inválido')
    for path in data['managed_files']:
        manifest.destination(path)
    found = snapshot_files(source)
    found.pop('snapshot.json', None)
    managed_names = {name for name in found if name.startswith('managed/')}
    if len(managed_names) != len(data['managed_files']) or any(
            not re.fullmatch(r'managed/(0|[1-9][0-9]*)', name) for name in managed_names):
        raise ValueError('Copias gestionadas incompletas o inválidas')
    allowed = managed_names | {'personal-theme.toml', 'marks.json', 'workspaces.json', 'rollback-themes.json'} | {
        f'preferences/{name}' for name in set(preferences.VALID) | GENERATED_PREFS | {'.managed', '.schema.json'}}
    if set(found) - allowed:
        raise ValueError('Archivo ajeno en respaldo')
    if data['version'] == 2:
        if any((source / name).is_symlink() or not (source / name).is_dir()
               for name in ('managed', 'preferences')):
            raise ValueError('Directorios obligatorios del respaldo incompletos')
        expected = data['files']
        if not isinstance(expected, dict) or any(not isinstance(k, str) or not isinstance(v, str) or
                                                 not re.fullmatch(r'[0-9a-f]{64}', v) for k, v in expected.items()):
            raise ValueError('Inventario de contenido inválido')
        if found != expected:
            raise ValueError('Contenido del respaldo incompleto o corrupto')
        managed = {f'managed/{n}' for n in range(len(data['managed_files']))}
        if managed_names != managed or 'preferences/.managed' not in found:
            raise ValueError('Contenido obligatorio del respaldo incompleto')
        if ('personal-theme.toml' in found) != (data['theme'] not in themes.CHOICES):
            raise ValueError('Paleta inconsistente en respaldo')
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
    rollback_themes(source)
    known = {'snapshot.json', 'preferences', 'managed', 'personal-theme.toml', 'marks.json', 'workspaces.json', 'rollback-themes.json'}
    if any(path.name not in known or path.is_symlink() for path in source.iterdir()):
        raise ValueError('Archivo ajeno o enlace en respaldo')
    return source, data


def rollback_themes(source):
    path = source / 'rollback-themes.json'
    if not path.exists():
        return {}
    if path.is_symlink() or path.stat().st_size > 1048576:
        raise ValueError('Temas de recuperación inválidos')
    data = json.loads(path.read_text(), object_pairs_hook=workspace.pairs)
    if not isinstance(data, dict):
        raise ValueError('Temas de recuperación inválidos')
    for name, contents in data.items():
        themes.validate_contents(name, contents)
    return data


def restore(identifier, *, update_recovery=False):
    with lifecycle_lock.hold():
        if update_recovery and (PENDING.exists() or PENDING.is_symlink()):
            raise ValueError('Ejecuta primero retro-restore --recover y después retro-update --recover')
        return _restore(identifier, update_recovery=update_recovery)


def _restore(identifier, *, update_recovery=False):
    if not update_recovery:
        check_pending()
    preferences.check_schema()
    manifest.load()
    source, data = load(identifier)
    emulators = data['emulators'] or ['none']
    mode = data['mode']
    args = ['--config-only'] + (['--minimal'] if mode == 'minimal' else [])
    env = {**os.environ, 'RETRO_PRESERVE_SELECTION': '1'}
    for emulator in emulators:
        subprocess.run([str(ROOT / 'install.sh'), *args, '--emulator', emulator, '--dry-run'], env=env,
                       pass_fds=lifecycle_lock.child_fds(), check=True)
    if not update_recovery:
        with transaction('pre-restore', new_theme=data['theme'] if data['theme'] not in themes.CHOICES and not themes.path(data['theme']).exists() else None,
                         preserve_themes=[data['theme'], *rollback_themes(source)]):
            return _restore(identifier, update_recovery=True)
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
        elif data['version'] == 2 and (target.exists() or target.is_symlink()):
            atomic_state.remove(target)
    for emulator in emulators:
        subprocess.run([str(ROOT / 'install.sh'), *args, '--emulator', emulator], env=env,
                       pass_fds=lifecycle_lock.child_fds(), check=True)
    subprocess.run([sys.executable, str(ROOT / 'scripts/theme.py'), data['theme']], env=env,
                   pass_fds=lifecycle_lock.child_fds(), check=True)
    for name, contents in rollback_themes(source).items():
        themes.publish_contents(name, contents, exchange=themes.path(name).exists())
    print(f'Respaldo restaurado: {identifier}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('create', 'list', 'restore'))
    parser.add_argument('identifier', nargs='?')
    parser.add_argument('--label', default='manual')
    parser.add_argument('--recover', action='store_true', help='Recuperar una importación o restauración interrumpida')
    parser.add_argument('--update-recovery', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    try:
        if args.recover:
            if args.action != 'restore' or args.identifier or args.update_recovery:
                raise ValueError('Uso: retro-restore --recover')
            recover()
            return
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
