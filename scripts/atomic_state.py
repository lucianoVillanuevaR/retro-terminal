"""Durable replacement of small XDG state files under Lifecycle Lock."""
import os
from pathlib import Path
import tempfile
import argparse
import re
import ctypes


def publish_directory(staging, destination, *, exchange=False):
    """Linux atomic publication: NOREPLACE for new paths, EXCHANGE for existing ones."""
    staging, destination = Path(staging), Path(destination)
    rename = ctypes.CDLL(None, use_errno=True).renameat2
    rename.argtypes = (ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint)
    rename.restype = ctypes.c_int
    if rename(-100, os.fsencode(staging), -100, os.fsencode(destination), 2 if exchange else 1):
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), str(destination))
    sync_dir(destination.parent)


def sync_dir(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def replace(path, payload):
    path = Path(path)
    if path.is_symlink() or (path.exists() and
                            (not path.is_file() or path.stat().st_nlink != 1)):
        raise ValueError(f'Archivo de estado inválido: {path}')
    fd, temporary = tempfile.mkstemp(prefix=f'.{path.name}.', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        sync_dir(path.parent)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def remove(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1:
        raise ValueError(f'Archivo de estado inválido: {path}')
    path.unlink()
    sync_dir(path.parent)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('pending', 'clear-pending'))
    parser.add_argument('identifier', nargs='?')
    args = parser.parse_args()
    path = Path(os.environ.get('XDG_STATE_HOME', str(Path.home() / '.local/state'))) / 'retro-terminal/update-pending'
    try:
        if args.action == 'pending':
            if not args.identifier or not re.fullmatch(r'[0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}', args.identifier):
                raise ValueError('Identificador de respaldo inválido')
            replace(path, (args.identifier + '\n').encode())
        elif args.identifier:
            raise ValueError('Argumento inesperado')
        else:
            remove(path)
    except (OSError, ValueError) as exc:
        parser.exit(2, f'Error: {exc}\n')
