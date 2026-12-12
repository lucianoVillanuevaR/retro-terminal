#!/usr/bin/env python3
"""On-demand Retro Experience CLI. Never reads terminal input."""
import argparse
import fcntl
import gzip
import json
import os
import re
from pathlib import Path
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
import tomllib
import wave
import array
from dataclasses import dataclass

import preferences

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / 'assets/experience'
SPEED = {'fast': 800, 'normal': 1400, 'cinematic': 2600}
EVENTS = ('startup', 'navigation', 'confirm', 'error', 'complete', 'theme')
STOP = False


@dataclass(frozen=True)
class Playback:
    status: str
    event: str
    volume: int
    backend: str = 'ninguno'
    detail: str = ''


def read(key, default):
    return preferences.read(key, default)


def allowed():
    return (sys.stdout.isatty() and sys.stdin.isatty() and os.environ.get('TERM', 'dumb') not in ('', 'dumb')
            and not any(os.environ.get(key) for key in ('SSH_CONNECTION', 'SSH_TTY')))


def first_start_in_terminal_session():
    """Claim one welcome per identifiable terminal process in this login session.

    An unknown terminal or unavailable runtime directory falls back to Always.
    """
    kitty = os.environ.get('KITTY_PID', '')
    konsole = os.environ.get('KONSOLE_DBUS_SERVICE', '')
    if kitty.isdecimal() and 0 < int(kitty) < 1_000_000_000:
        terminal_pid = kitty
        identity = f'kitty:{kitty}'
    elif re.fullmatch(r':[0-9]{1,8}\.[0-9]{1,8}', konsole):
        terminal_pid = None
        identity = f'konsole:{konsole}'
    else:
        return True
    if terminal_pid is not None:
        try:
            process = Path('/proc') / terminal_pid / 'stat'
            fields = process.read_text().rsplit(')', 1)[1].split()
            identity += ':' + fields[19]  # Linux field 22: process start time; avoids PID reuse.
        except (OSError, IndexError):
            return True
    runtime = os.environ.get('XDG_RUNTIME_DIR')
    if not runtime:
        return True
    base = Path(runtime)
    try:
        info = base.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
            return True
        directory = base / 'retro-terminal-experience'
        try:
            directory.mkdir(mode=0o700)
        except FileExistsError:
            info = directory.lstat()
            if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
                return True
        marker = directory / identity.replace(':', '-').replace('.', '-')
        try:
            descriptor = os.open(marker, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        except FileExistsError:
            info = marker.lstat()
            return not (stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid() and not info.st_mode & 0o077)
        else:
            os.close(descriptor)
            return True
    except OSError:
        return True


def palette():
    path = preferences.CONFIG_HOME / 'retro-terminal/current/palette.toml'
    if path.is_file() and not path.is_symlink():
        return tomllib.loads(path.read_text())
    return tomllib.loads((ROOT / 'themes/retro-dark/palette.toml').read_text())


def color(text, name, colors):
    if os.environ.get('NO_COLOR') is not None or not colors:
        return text
    value = colors[name].lstrip('#')
    rgb = tuple(int(value[i:i+2], 16) for i in (0, 2, 4))
    return f'\x1b[38;2;{rgb[0]};{rgb[1]};{rgb[2]}m{text}\x1b[0m'


def render(rows, colors):
    output = []
    for row in rows:
        runs = []
        last = None
        for char in row:
            group = 'foreground_dim' if char == '.' else 'cyan' if char == ':' else 'yellow' if char == '#' else 'foreground'
            if group != last:
                if last is not None:
                    runs.append('\x1b[0m')
                if os.environ.get('NO_COLOR') is None:
                    value = colors[group].lstrip('#')
                    runs.append(f'\x1b[38;2;{int(value[:2],16)};{int(value[2:4],16)};{int(value[4:],16)}m')
                last = group
            runs.append(char)
        runs.append('\x1b[0m')
        output.append(''.join(runs))
    return output


def stop(*_):
    global STOP
    STOP = True


def animate(kind, duration, *, explain_small=False, on_start=None):
    global STOP
    STOP = False
    if not allowed():
        return False
    size = shutil.get_terminal_size()
    variant = 'large' if size.columns >= 58 and size.lines >= 29 else 'small'
    width, height = (56, 22) if variant == 'large' else (32, 13)
    total_height = height + 1
    if size.columns < width + 2 or size.lines < total_height + 2:
        if explain_small:
            print(f'Ventana demasiado pequeña para la animación: {size.columns}×{size.lines}; mínimo 34×16.', file=sys.stderr)
        return False
    with gzip.open(ASSETS / f'{kind}-{variant}.json.gz', 'rt') as stream:
        frames = json.load(stream)
    colors = palette()
    previous = {sig: signal.getsignal(sig) for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGWINCH)}
    for sig in previous:
        signal.signal(sig, stop)
    start = time.monotonic()
    top = (size.lines - total_height) // 2 + 1
    left = (size.columns - width) // 2 + 1
    last_rows = []
    last_progress = None
    started = False
    try:
        sys.stdout.write('\x1b[s\x1b[?25l')
        while not STOP:
            elapsed = time.monotonic() - start
            if elapsed * 1000 >= duration:
                break
            if shutil.get_terminal_size() != size:
                break
            index = int(elapsed * 24) % len(frames)
            raw_rows = frames[index]
            colored_rows = render(raw_rows, colors)
            for row, raw in enumerate(raw_rows):
                if row >= len(last_rows) or raw != last_rows[row]:
                    padding = (width - len(raw)) // 2
                    sys.stdout.write(f'\x1b[{top+row};{left}H' + ' ' * padding + colored_rows[row]
                                     + ' ' * (width - padding - len(raw)))
            progress = min(20, int(elapsed * 20000 / duration))
            if progress != last_progress:
                bar = '[' + '=' * progress + ' ' * (20 - progress) + ']'
                padding = (width - len(bar)) // 2
                sys.stdout.write(f'\x1b[{top+height};{left}H' + ' ' * padding + color(bar, 'cyan', colors)
                                 + ' ' * (width - padding - len(bar)))
                last_progress = progress
            sys.stdout.flush()
            last_rows = raw_rows
            if not started:
                started = True
                if on_start:
                    on_start()
            deadline = start + (int(elapsed * 24) + 1)/24
            time.sleep(max(0, deadline - time.monotonic()))
    finally:
        if last_rows and shutil.get_terminal_size() == size:
            for row in range(total_height):
                sys.stdout.write(f'\x1b[{top+row};{left}H' + ' ' * width)
        sys.stdout.write('\x1b[0m\x1b[u\x1b[?25h')
        sys.stdout.flush()
        for sig, handler in previous.items():
            signal.signal(sig, handler)
    return not STOP


def banner_text(kind):
    if kind == 'off':
        return None
    if kind == 'minimal':
        return f'Retro Terminal {(ROOT / "VERSION").read_text().strip()} · SISTEMA PREPARADO'
    if kind == 'sevasto':
        return f'R E T R O  /  T E R M I N A L  v{(ROOT / "VERSION").read_text().strip()} · SISTEMA PREPARADO'
    return f'RETRO TERMINAL  v{(ROOT / "VERSION").read_text().strip()} · SISTEMA PREPARADO'


def play_sound(event, preview=False):
    if event not in EVENTS:
        raise ValueError('Evento desconocido')
    volume = int(read('sound_volume', '35'))
    if not preview and read('sound', 'off') != 'on':
        return Playback('disabled', event, volume, detail='Sonido general desactivado')
    if not preview and read('sound_'+event, 'on') != 'on':
        return Playback('disabled', event, volume, detail=f'Evento {event} desactivado')
    if volume == 0:
        return Playback('muted', event, volume)
    backends = [name for name in ('pw-play', 'paplay', 'aplay') if shutil.which(name)]
    if not backends:
        return Playback('unavailable', event, volume, detail='Faltan pw-play, paplay y aplay')
    state = Path(os.environ.get('XDG_STATE_HOME', str(Path.home() / '.local/state'))) / 'retro-terminal'
    if state.parent.is_symlink() or state.is_symlink() or (state.exists() and not state.is_dir()):
        raise ValueError('Estado de audio enlazado inesperadamente')
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    state.chmod(0o700)
    descriptor = os.open(state / 'audio.lock', os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, 'r+b') as lock:
        details = os.fstat(lock.fileno())
        if not stat.S_ISREG(details.st_mode) or details.st_uid != os.getuid() or details.st_mode & 0o077:
            raise ValueError('Bloqueo de audio inseguro')
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return Playback('busy', event, volume, detail='Otro efecto está reproduciéndose')
        source = ASSETS / f'{event}.wav'
        # Scale PCM ourselves: all supported backends then have the same reliable volume.
        with wave.open(str(source), 'rb') as wav:
            params = wav.getparams()
            samples = array.array('h')
            samples.frombytes(wav.readframes(params.nframes))
            if sys.byteorder != 'little': samples.byteswap()
            data = array.array('h', (round(sample * volume / 100) for sample in samples))
            if sys.byteorder != 'little': data.byteswap()
        errors = []
        with tempfile.NamedTemporaryFile(suffix='.wav') as temp:
            with wave.open(temp.name, 'wb') as wav:
                wav.setparams(params); wav.writeframes(data.tobytes())
            for backend in backends:
                try:
                    result = subprocess.run([backend, temp.name], stdout=subprocess.DEVNULL,
                                            stderr=subprocess.PIPE, text=True, timeout=4, check=False,
                                            env={**os.environ, 'RETRO_SOUND_EVENT': event})
                except subprocess.TimeoutExpired:
                    errors.append(f'{backend}: tiempo agotado')
                    continue
                except OSError as exc:
                    errors.append(f'{backend}: {exc.strerror or type(exc).__name__}')
                    continue
                if result.returncode == 0:
                    return Playback('played', event, volume, backend)
                reason = ''.join(ch if ch.isprintable() else ' ' for ch in result.stderr).strip()[:160]
                errors.append(f'{backend}: código {result.returncode}' + (f' ({reason})' if reason else ''))
    return Playback('failed', event, volume, backends[-1], '; '.join(errors))


def sound(event, force=False):
    """Compatibility for the audiovisual preview and existing callers."""
    return play_sound(event, preview=force).status == 'played'


def sound_diagnostic(result, preview=False):
    labels = {'played': 'reproducción aceptada por el backend', 'disabled': 'audio desactivado',
              'muted': 'volumen cero', 'unavailable': 'backend no disponible',
              'busy': 'evento omitido por concurrencia', 'failed': 'fallo de reproducción'}
    global_state = read('sound', 'off')
    event_state = read('sound_' + result.event, 'on')
    print(f'Evento: {result.event}')
    print(f'Backend: {result.backend}')
    print(f'Volumen efectivo: {result.volume}%')
    print(f'Preferencias: sonido {global_state}; evento {event_state}' +
          ('; previsualización sin cambios' if preview else ''))
    print(f'Resultado: {labels[result.status]}')
    if result.detail:
        print(f'Motivo: {result.detail}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=('animation', 'sound', 'banner', 'experience', 'notify'))
    parser.add_argument('args', nargs='*')
    parser.add_argument('--startup', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--preview', action='store_true', help='Probar audio sin modificar preferencias')
    args = parser.parse_args()
    values = args.args
    try:
        if args.command == 'animation':
            action = values[0] if values else 'list'
            if action == 'list':
                print('core  Retro Core\norbit Retro Orbit\noff   Sin animación')
            elif action in ('core', 'orbit', 'off'):
                preferences.write('animation', action)
            elif action == 'speed' and len(values) == 2 and values[1] in SPEED:
                preferences.write('animation_speed', values[1]); preferences.write('animation_duration', str(SPEED[values[1]]))
            elif action == 'duration' and len(values) == 2:
                preferences.write('animation_duration', values[1])
            elif action == 'preview':
                kind = values[1] if len(values) > 1 else read('animation', 'core')
                if kind not in ('core', 'orbit'):
                    raise ValueError('Animación inválida')
                animate(kind, int(read('animation_duration', '1400')), explain_small=True)
            else: raise ValueError('Uso: retro-animation list|core|orbit|off|preview [core|orbit]|speed fast|normal|cinematic|duration MS')
        elif args.command == 'sound':
            action = values[0] if values else 'status'
            if action in ('on', 'off') and len(values) == 1: preferences.write('sound', action)
            elif action == 'volume' and len(values) == 1: print(f'{read("sound_volume", "35")}%')
            elif action == 'volume' and len(values) == 2: preferences.write('sound_volume', values[1])
            elif action == 'event' and len(values) == 3 and values[1] in EVENTS: preferences.write('sound_'+values[1], values[2])
            elif action == 'test' and len(values) <= 2:
                result = play_sound(values[1] if len(values) > 1 else 'startup', preview=args.preview)
                sound_diagnostic(result, preview=args.preview)
                return {'played': 0, 'disabled': 2, 'muted': 3, 'unavailable': 4,
                        'busy': 5, 'failed': 6}[result.status]
            elif action == 'play' and len(values) <= 2:
                result = play_sound(values[1] if len(values) > 1 else 'confirm')
                return 1 if result.status in ('unavailable', 'failed') else 0
            elif action == 'status' and len(values) == 1:
                print(f'Sonido: {read("sound", "off")}; volumen: {read("sound_volume", "35")}%')
                print('Eventos: ' + ', '.join(f'{event}={read("sound_" + event, "on")}' for event in EVENTS))
            else: raise ValueError('Uso: retro-sound on|off|volume 0-100|event EVENTO on|off|test [EVENTO] [--preview]')
        elif args.command == 'banner':
            if len(values) != 1: raise ValueError('Uso: retro-banner retro|sevasto|minimal|off')
            preferences.write('banner', values[0])
        elif args.command == 'experience':
            action = values[0] if values else 'status'
            if action in ('on', 'off'): preferences.write('experience', action)
            elif action == 'mode' and len(values) == 2:
                preferences.write('experience_mode', values[1])
            elif action == 'gallery':
                import gallery
                gallery.menu()
            elif action == 'preview':
                if values[1:]:
                    raise ValueError('Uso: retro-experience preview [--startup]')
                if not allowed():
                    return 0
                mode = read('experience_mode', 'always') if args.startup else 'always'
                if mode == 'off':
                    return 0
                if mode == 'smart' and not first_start_in_terminal_session():
                    return 0
                kind = read('animation', 'core')
                banner = read('banner', 'retro')
                automatic = args.startup
                started = False
                def start_sound():
                    nonlocal started
                    if started:
                        return
                    started = True
                    if read('sound', 'off') == 'on' and read('sound_startup', 'on') == 'on':
                        subprocess.Popen([sys.executable, str(Path(__file__)), 'sound', 'play', 'startup'],
                                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                         stderr=subprocess.DEVNULL, start_new_session=True, close_fds=True)
                if mode == 'minimal':
                    start_sound()
                    print(banner_text('minimal'))
                    return 0
                if kind != 'off':
                    animate(kind, int(read('animation_duration', '1400')),
                            explain_small=not automatic, on_start=start_sound)
                    if not started and not STOP:
                        start_sound()
                else:
                    start_sound()
                if not STOP:
                    text = banner_text(banner)
                    if text:
                        print(text)
            elif action == 'status': print(f'Experiencia: {read("experience", "off")}; modo: {read("experience_mode", "always")}; animación: {read("animation", "core")}; bienvenida: {read("banner", "retro")}')
            else: raise ValueError('Uso: retro-experience preview|on|off|mode always|smart|minimal|off')
        else:
            if len(values) == 2 and values[0] in ('on', 'off') and values[1].isdecimal():
                if not 5 <= int(values[1]) <= 3600:
                    raise ValueError('Umbral inválido: usa entre 5 y 3600 segundos')
                preferences.write('notify_threshold', values[1])
                preferences.write('notify', values[0])
                print(f'Notificaciones {"activadas" if values[0] == "on" else "desactivadas"}; umbral: {values[1]} segundos')
            elif len(values) == 1 and values[0] in ('on', 'off'):
                preferences.write('notify', values[0])
                print(f'Notificaciones {"activadas" if values[0] == "on" else "desactivadas"}')
            else: raise ValueError('Uso: retro-notify on|off [umbral segundos]')
    except KeyboardInterrupt:
        print(file=sys.stderr)
        return 130
    except (ValueError, OSError, wave.Error, subprocess.CalledProcessError) as exc:
        parser.exit(2, f'Error: {exc}\n')


if __name__ == '__main__':
    sys.exit(main())
