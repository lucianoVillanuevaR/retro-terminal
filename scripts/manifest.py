#!/usr/bin/env python3
"""The single parser and path contract for XDG managed.tsv (Bash and Python)."""
import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import re
import secrets
import stat
import sys
import tempfile
import unicodedata
import atomic_state
import lifecycle_lock

CONFIG = Path(os.environ.get('XDG_CONFIG_HOME', str(Path.home() / '.config')))
DATA = Path(os.environ.get('XDG_DATA_HOME', str(Path.home() / '.local/share')))
STATE = Path(os.environ.get('XDG_STATE_HOME', str(Path.home() / '.local/state'))) / 'retro-terminal'
MANIFEST = STATE / 'managed.tsv'
BACKUPS = STATE / 'backups'
MAX_BYTES = 262144
MAX_ROWS = 512
MAX_PATH = 4096
STAMP = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,79}\Z')
FISH_FUNCTION = re.compile(r'(?:retro|retro-[A-Za-z0-9_-]+|__retro_[A-Za-z0-9_-]+|c|view|findfile)\.fish\Z')
FISH_CONF = re.compile(r'retro-[A-Za-z0-9_-]+\.fish\Z')
CONFIG_FILES = {
    'fish/config.fish', 'retro-terminal/VERSION', 'retro-terminal/theme',
    'retro-terminal/current', 'starship.toml',
    'kitty/kitty.conf', 'kitty/colors.conf', 'kitty/keybindings.conf', 'kitty/font.conf',
    'alacritty/alacritty.toml', 'ghostty/config', 'ghostty/config.ghostty',
    'wezterm/wezterm.lua', 'xfce4/terminal/terminalrc',
    'fastfetch/config.jsonc', 'btop/btop.conf', 'btop/themes/retro-dark.theme',
    'btop/themes/retro-terminal.theme', 'lazygit/config.yml', 'yazi/theme.toml',
    'nvim/init.lua', 'tmux/tmux.conf',
}
DATA_FILES = {'konsole/RetroTerminal.colorscheme', 'konsole/RetroTerminal.profile'}


def absolute(value):
    if not isinstance(value, str) or len(value.encode('utf-8')) > MAX_PATH or not value.startswith('/'):
        raise ValueError('ruta no absoluta o demasiado larga')
    if any(unicodedata.category(char) == 'Cc' for char in value):
        raise ValueError('carácter de control en ruta')
    if any(part in ('', '.', '..') for part in value.split('/')[1:]):
        raise ValueError('ruta no normalizada o con traversal')
    return Path(value)


def root(value):
    return absolute(str(value))


def below(path, base):
    try:
        return path.relative_to(base)
    except ValueError:
        return None


def safe_parents(path, base):
    """Allow a configured XDG root, but no redirection below it."""
    relative = below(path, base)
    if relative is None:
        raise ValueError('ruta fuera del directorio XDG')
    current = base
    for part in relative.parts[:-1]:
        current = current / part
        if current.is_symlink():
            raise ValueError('directorio intermedio enlazado')
        if current.exists() and not current.is_dir():
            raise ValueError('directorio intermedio inválido')


def safe_destination_type(path):
    try:
        details = path.lstat()
    except FileNotFoundError:
        return
    if stat.S_ISREG(details.st_mode):
        if details.st_nlink != 1:
            raise ValueError('destino con enlace duro inesperado')
    elif not (stat.S_ISDIR(details.st_mode) or stat.S_ISLNK(details.st_mode)):
        raise ValueError('tipo de destino inesperado')


def destination(value):
    path = absolute(value)
    config, data = root(CONFIG), root(DATA)
    relative = below(path, config)
    if relative is not None:
        name = relative.as_posix()
        allowed = (name in CONFIG_FILES or
                   (len(relative.parts) == 3 and relative.parts[:2] == ('fish', 'functions')
                    and FISH_FUNCTION.fullmatch(relative.name)) or
                   (len(relative.parts) == 3 and relative.parts[:2] == ('fish', 'conf.d')
                    and FISH_CONF.fullmatch(relative.name)))
        if allowed:
            safe_parents(path, config)
            safe_destination_type(path)
            return path
    relative = below(path, data)
    if relative is not None and relative.as_posix() in DATA_FILES:
        safe_parents(path, data)
        safe_destination_type(path)
        return path
    raise ValueError('destino fuera de rutas gestionadas')


def backup(value, dest):
    if not value:
        return None
    path = absolute(value)
    relative = below(path, root(BACKUPS))
    if relative is None or len(relative.parts) < 2 or not STAMP.fullmatch(relative.parts[0]):
        raise ValueError('respaldo fuera del directorio autorizado')
    expected = (BACKUPS / relative.parts[0] / str(dest).lstrip('/'))
    if path != expected:
        raise ValueError('respaldo no corresponde al destino')
    safe_parents(path, root(STATE))
    if path.exists() and not path.is_symlink():
        details = path.lstat()
        if not (stat.S_ISREG(details.st_mode) or stat.S_ISDIR(details.st_mode)):
            raise ValueError('tipo de respaldo inesperado')
        if stat.S_ISREG(details.st_mode) and details.st_nlink != 1:
            raise ValueError('respaldo con enlace duro inesperado')
    # A missing backup is valid before mv, and a final symlink can be a
    # preexisting foreign symlink moved by --replace. Never follow it here.
    return path


def row(dest, saved):
    path = destination(dest)
    backup(saved, path)
    return path, saved


def load(missing_ok=False, source=None, allow_duplicates=False):
    source = MANIFEST if source is None else Path(source)
    if STATE.is_symlink() or BACKUPS.is_symlink() or source.is_symlink():
        raise ValueError('estado o manifiesto enlazado inesperadamente')
    if not source.exists():
        if missing_ok:
            return []
        raise ValueError('no hay manifiesto gestionado')
    descriptor = os.open(source, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, 'rb') as stream:
        details = os.fstat(stream.fileno())
        if not stat.S_ISREG(details.st_mode) or details.st_nlink != 1 or details.st_uid != os.geteuid():
            raise ValueError('tipo, propietario o enlaces duros del manifiesto inválidos')
        if details.st_mode & 0o077 or details.st_size > MAX_BYTES:
            raise ValueError('permisos o tamaño del manifiesto inválidos')
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES or (raw and not raw.endswith(b'\n')):
        raise ValueError('manifiesto demasiado grande o truncado')
    if any(byte < 32 and byte not in (9, 10) or byte == 127 for byte in raw):
        raise ValueError('carácter de control en manifiesto')
    try:
        lines = raw.decode('utf-8').splitlines()
    except UnicodeError as exc:
        raise ValueError('manifiesto no es UTF-8') from exc
    if len(lines) > MAX_ROWS:
        raise ValueError('demasiados registros en manifiesto')
    result = []
    seen = set()
    for number, line in enumerate(lines, 1):
        columns = line.split('\t')
        if len(columns) != 2:
            raise ValueError(f'registro {number}: se requieren dos columnas TSV')
        try:
            path, saved = row(*columns)
        except ValueError as exc:
            raise ValueError(f'registro {number}: {exc}') from exc
        if path in seen and not allow_duplicates:
            raise ValueError(f'registro {number}: destino duplicado')
        seen.add(path)
        result.append((path, saved))
    return result


def _backup_original(raw):
    identifier = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + secrets.token_hex(8)
    backup_path = STATE / f'managed-legacy-{identifier}.tsv'
    fd, temporary = tempfile.mkstemp(prefix='.managed-legacy-', dir=STATE)
    try:
        with os.fdopen(fd, 'wb') as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary, backup_path, follow_symlinks=False)
        atomic_state.sync_dir(STATE)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
            atomic_state.sync_dir(STATE)
    return backup_path


def migrate(dry_run=False):
    with lifecycle_lock.hold(create=not dry_run):
        entries = load(allow_duplicates=True)
        consolidated = {}
        for path, saved in entries:
            previous = consolidated.get(path)
            if previous and saved and previous != saved:
                raise ValueError(f'respaldos contradictorios para {path}')
            if previous is None or (not previous and saved):
                consolidated[path] = saved
        count = len(consolidated)
        if count == len(entries):
            print(f'Manifiesto válido: {count} registros; sin cambios.')
            return
        original = ''.join(f'{path}\t{saved}\n' for path, saved in entries).encode('utf-8')
        repaired = ''.join(f'{path}\t{saved}\n' for path, saved in consolidated.items()).encode('utf-8')
        if dry_run:
            print(f'DRY-RUN: consolidar {len(entries)} registros en {count}; respaldar el original.')
            return
        backup_path = _backup_original(original)
        atomic_state.replace(MANIFEST, repaired)
        print(f'Manifiesto consolidado: {len(entries)} registros en {count}. Respaldo: {backup_path}')


def append(dest, saved):
    with lifecycle_lock.hold():
        entries = load()
        path, saved = row(dest, saved)
        if any(existing == path for existing, _ in entries):
            return
        entries.append((path, saved))
        raw = ''.join(f'{item}\t{backup_path}\n' for item, backup_path in entries).encode('utf-8')
        if len(entries) > MAX_ROWS or len(raw) > MAX_BYTES:
            raise ValueError('límite de tamaño o registros del manifiesto excedido')
        atomic_state.replace(MANIFEST, raw)


def initialize():
    with lifecycle_lock.hold():
        load(missing_ok=True)
        if not MANIFEST.exists():
            atomic_state.replace(MANIFEST, b'')


def publish_remaining(source):
    with lifecycle_lock.hold():
        load()
        source = Path(source)
        if source.parent != STATE or not re.fullmatch(r'\.managed-pending\.[A-Za-z0-9]{8}', source.name):
            raise ValueError('archivo temporal del manifiesto inválido')
        entries = load(source=source)
        raw = ''.join(f'{path}\t{saved}\n' for path, saved in entries).encode('utf-8')
        if not raw:
            raise ValueError('el manifiesto pendiente está vacío')
        atomic_state.replace(MANIFEST, raw)


def remove_manifest():
    with lifecycle_lock.hold():
        load()
        atomic_state.remove(MANIFEST)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('validate', 'validate-if-present', 'validate-row', 'append', 'initialize',
                                            'publish-remaining', 'remove', 'migrate'))
    parser.add_argument('fields', nargs='*')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    try:
        if args.dry_run and args.action != 'migrate':
            raise ValueError('--dry-run solo admite migrate')
        if args.action == 'migrate':
            if args.fields:
                raise ValueError('migrate no acepta rutas')
            migrate(dry_run=args.dry_run)
        elif args.action == 'publish-remaining':
            if len(args.fields) != 1:
                raise ValueError('publish-remaining requiere archivo temporal')
            publish_remaining(args.fields[0])
        elif args.action == 'remove':
            if args.fields:
                raise ValueError('remove no acepta argumentos')
            remove_manifest()
        elif args.action == 'append':
            if len(args.fields) != 2:
                raise ValueError('append requiere destino y respaldo')
            append(*args.fields)
        elif args.action == 'validate-row':
            if len(args.fields) != 2:
                raise ValueError('validate-row requiere destino y respaldo')
            row(*args.fields)
        elif args.fields:
            raise ValueError('argumentos inesperados')
        elif args.action == 'initialize':
            initialize()
        else:
            load(missing_ok=args.action == 'validate-if-present')
    except (OSError, ValueError) as exc:
        parser.exit(2, f'Error: manifiesto inválido: {exc}\n')


if __name__ == '__main__':
    main()
