#!/usr/bin/env python3
"""One advisory lifecycle lock per XDG state directory, shared with child commands."""
from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import signal
import stat
import subprocess
import sys
import time

STATE = Path(os.environ.get('XDG_STATE_HOME', str(Path.home() / '.local/state'))) / 'retro-terminal'
PATH = STATE / 'lifecycle.lock'
ENV_FD = 'RETRO_LIFECYCLE_LOCK_FD'
TIMEOUT = 3.0


def _same_file(fd):
    try:
        own = os.fstat(fd)
        path = PATH.lstat()
    except (OSError, ValueError):
        return False
    return (stat.S_ISREG(own.st_mode) and stat.S_ISREG(path.st_mode)
            and own.st_dev == path.st_dev and own.st_ino == path.st_ino
            and own.st_uid == os.geteuid() and own.st_nlink == 1
            and not (own.st_mode & 0o077))


def inherited_fd():
    value = os.environ.get(ENV_FD, '')
    if not value.isdecimal():
        return None
    fd = int(value)
    if not _same_file(fd):
        return None
    try:
        # Reacquire on the inherited open file description. A fabricated FD
        # cannot bypass a lock held by a different process.
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return None
    return fd


def _open(create):
    if STATE.is_symlink() or (STATE.exists() and not STATE.is_dir()):
        raise ValueError('Directorio de estado XDG inválido')
    if not STATE.exists():
        if not create:
            return None
        STATE.mkdir(parents=True, mode=0o700, exist_ok=True)
    # A second process may have created STATE after the first check.
    if STATE.is_symlink() or not STATE.is_dir():
        raise ValueError('Directorio de estado XDG inválido')
    if STATE.stat().st_uid != os.geteuid():
        raise ValueError('Directorio de estado XDG con propietario inesperado')
    if create:
        STATE.chmod(0o700)
    elif STATE.stat().st_mode & 0o077:
        raise ValueError('Directorio de estado XDG con permisos inseguros')
    if PATH.is_symlink() or (PATH.exists() and not PATH.is_file()):
        raise ValueError('Archivo de bloqueo enlazado o inválido')
    if not PATH.exists() and not create:
        return None
    flags = os.O_RDONLY if not create else os.O_RDWR | os.O_CREAT
    fd = os.open(PATH, flags | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    if not _same_file(fd):
        os.close(fd)
        raise ValueError('Archivo de bloqueo manipulado o con permisos inseguros')
    return fd


@contextmanager
def hold(create=True):
    inherited = inherited_fd()
    if inherited is not None:
        yield inherited
        return
    fd = _open(create)
    if fd is None:
        yield None
        return
    try:
        deadline = time.monotonic() + TIMEOUT
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise ValueError('Otra operación de Retro Terminal está en ejecución (bloqueo XDG ocupado)')
                time.sleep(0.05)
        previous = os.environ.get(ENV_FD)
        os.environ[ENV_FD] = str(fd)
        try:
            yield fd
        finally:
            if previous is None:
                os.environ.pop(ENV_FD, None)
            else:
                os.environ[ENV_FD] = previous
    finally:
        os.close(fd)


def child_fds():
    fd = inherited_fd()
    return (fd,) if fd is not None else ()


def run(command, create=True):
    with hold(create) as fd:
        env = os.environ.copy()
        if fd is not None:
            env[ENV_FD] = str(fd)
        else:
            env.pop(ENV_FD, None)
        # Keep the controlling terminal and foreground process group. Creating
        # a new session here prevents interactive children from using /dev/tty.
        child = subprocess.Popen(command, env=env, pass_fds=(fd,) if fd is not None else ())
        def forward(number, _frame):
            try:
                child.send_signal(number)
            except ProcessLookupError:
                pass
        previous = {number: signal.signal(number, forward) for number in (signal.SIGINT, signal.SIGTERM)}
        try:
            status = child.wait()
            return 128 - status if status < 0 else status
        finally:
            for number, handler in previous.items():
                signal.signal(number, handler)


if __name__ == '__main__':
    try:
        if sys.argv[1:] == ['held']:
            sys.exit(0 if inherited_fd() is not None else 1)
        if len(sys.argv) < 4 or sys.argv[1] not in ('run', 'dry-run') or sys.argv[2] != '--':
            raise ValueError('Uso: lifecycle_lock.py run|dry-run -- COMANDO')
        sys.exit(run(sys.argv[3:], create=sys.argv[1] == 'run'))
    except (OSError, ValueError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        sys.exit(2)
