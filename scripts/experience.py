#!/usr/bin/env python3
"""On-demand Retro Experience CLI. Never reads terminal input."""
import argparse
import fcntl
import gzip
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import tomllib
import wave
import array

import preferences

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / 'assets/experience'
SPEED = {'fast': 800, 'normal': 1400, 'cinematic': 2600}
EVENTS = ('startup', 'navigation', 'confirm', 'error', 'complete', 'theme')
STOP = False


def read(key, default):
    return preferences.read(key, default)


def allowed():
    return (sys.stdout.isatty() and sys.stdin.isatty() and os.environ.get('TERM', 'dumb') not in ('', 'dumb')
            and not any(os.environ.get(key) for key in ('SSH_CONNECTION', 'SSH_TTY')))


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


def animate(kind, duration, banner='off'):
    if not allowed():
        return False
    size = shutil.get_terminal_size()
    variant = 'large' if size.columns >= 58 and size.lines >= 29 else 'small'
    width, height = (56, 22) if variant == 'large' else (32, 13)
    if size.columns < width + 2 or size.lines < height + (5 if banner != 'off' else 2):
        return False
    with gzip.open(ASSETS / f'{kind}-{variant}.json.gz', 'rt') as stream:
        frames = json.load(stream)
    colors = palette()
    previous = {sig: signal.getsignal(sig) for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGWINCH)}
    for sig in previous:
        signal.signal(sig, stop)
    start = time.monotonic()
    last_lines = []
    try:
        sys.stdout.write('\x1b[?25l')
        while not STOP:
            elapsed = time.monotonic() - start
            if elapsed * 1000 >= duration:
                break
            if shutil.get_terminal_size() != size:
                break
            index = int(elapsed * 24) % len(frames)
            lines = render(frames[index], colors)
            if banner != 'off':
                version = (ROOT / 'VERSION').read_text().strip()
                label = 'RETRO TERMINAL' if banner != 'sevasto' else 'R E T R O  /  T E R M I N A L'
                progress = min(20, int(elapsed * 20000 / duration))
                lines += ['', color(f'{label}  v{version}', 'yellow', colors),
                          color('[' + '='*progress + ' '*(20-progress) + ']', 'cyan', colors)]
            if not last_lines:
                sys.stdout.write('\n' * (len(lines)-1))
            for row, line in enumerate(lines):
                if row >= len(last_lines) or line != last_lines[row]:
                    sys.stdout.write(f'\x1b[{len(lines)-row-1}A\r\x1b[2K{line}\x1b[{len(lines)-row-1}B' if row != len(lines)-1 else f'\r\x1b[2K{line}')
            sys.stdout.flush()
            last_lines = lines
            deadline = start + (int(elapsed * 24) + 1)/24
            time.sleep(max(0, deadline - time.monotonic()))
    finally:
        if last_lines:
            sys.stdout.write('\r\x1b[2K')
            for _ in range(len(last_lines)-1):
                sys.stdout.write('\x1b[1A\r\x1b[2K')
        sys.stdout.write('\x1b[0m\x1b[?25h')
        sys.stdout.flush()
        for sig, handler in previous.items():
            signal.signal(sig, handler)
    return not STOP


def sound(event, force=False):
    if event not in EVENTS:
        raise ValueError('Evento desconocido')
    if not force and (read('sound', 'off') != 'on' or read('sound_'+event, 'on') != 'on'):
        return False
    backends = [name for name in ('pw-play', 'paplay', 'aplay') if shutil.which(name)]
    if not backends:
        print('No hay backend de audio (pw-play, paplay, aplay).', file=sys.stderr)
        return False
    state = Path(os.environ.get('XDG_STATE_HOME', str(Path.home() / '.local/state'))) / 'retro-terminal'
    if state.is_symlink():
        raise ValueError('Estado de audio enlazado inesperadamente')
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    state.chmod(0o700)
    descriptor = os.open(state / 'audio.lock', os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, 'r+b') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
        lock.seek(0)
        try:
            last = float(lock.read().decode() or '0')
        except ValueError:
            last = 0
        now = time.monotonic()
        if now - last < .12:
            return False
        lock.seek(0); lock.truncate(); lock.write(str(now).encode()); lock.flush()
        volume = int(read('sound_volume', '35')) / 100
        if volume == 0:
            return False
        source = ASSETS / f'{event}.wav'
        # Scale PCM ourselves: all supported backends then have the same reliable volume.
        with wave.open(str(source), 'rb') as wav:
            params = wav.getparams()
            samples = array.array('h')
            samples.frombytes(wav.readframes(params.nframes))
            if sys.byteorder != 'little': samples.byteswap()
            data = array.array('h', (round(sample * volume) for sample in samples))
            if sys.byteorder != 'little': data.byteswap()
        with tempfile.NamedTemporaryFile(suffix='.wav') as temp:
            with wave.open(temp.name, 'wb') as wav:
                wav.setparams(params); wav.writeframes(data.tobytes())
            for backend in backends:
                try:
                    result = subprocess.run([backend, temp.name], stdout=subprocess.DEVNULL,
                                            stderr=subprocess.DEVNULL, timeout=3, check=False)
                except subprocess.TimeoutExpired:
                    continue
                if result.returncode == 0:
                    return True
    print('No se pudo reproducir con los backends disponibles.', file=sys.stderr)
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=('animation', 'sound', 'banner', 'experience', 'notify'))
    parser.add_argument('args', nargs='*')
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
                animate(kind, int(read('animation_duration', '1400')))
            else: raise ValueError('Uso: retro-animation list|core|orbit|off|preview [core|orbit]|speed fast|normal|cinematic|duration MS')
        elif args.command == 'sound':
            action = values[0] if values else 'status'
            if action in ('on', 'off'): preferences.write('sound', action)
            elif action == 'volume' and len(values) == 1: print(f'{read("sound_volume", "35")}%')
            elif action == 'volume' and len(values) == 2: preferences.write('sound_volume', values[1])
            elif action == 'event' and len(values) == 3 and values[1] in EVENTS: preferences.write('sound_'+values[1], values[2])
            elif action == 'test': sound(values[1] if len(values) > 1 else 'startup', force=True)
            elif action == 'play': sound(values[1] if len(values) > 1 else 'confirm')
            elif action == 'status': print(f'Sonido: {read("sound", "off")}; volumen: {read("sound_volume", "35")}%')
            else: raise ValueError('Uso: retro-sound on|off|volume 0-100|event EVENTO on|off|test [EVENTO]')
        elif args.command == 'banner':
            if len(values) != 1: raise ValueError('Uso: retro-banner retro|sevasto|minimal|off')
            preferences.write('banner', values[0])
        elif args.command == 'experience':
            action = values[0] if values else 'status'
            if action in ('on', 'off'): preferences.write('experience', action)
            elif action == 'preview':
                kind = read('animation', 'core')
                banner = read('banner', 'retro')
                if kind != 'off' and banner != 'minimal': animate(kind, int(read('animation_duration', '1400')), banner)
                if banner != 'off' and allowed():
                    if banner == 'minimal': print(f'Retro Terminal {(ROOT / "VERSION").read_text().strip()} · SISTEMA PREPARADO')
                    else: print('SISTEMA PREPARADO')
                if allowed(): sound('startup')
            elif action == 'status': print(f'Experiencia: {read("experience", "off")}; animación: {read("animation", "core")}; bienvenida: {read("banner", "retro")}')
            else: raise ValueError('Uso: retro-experience preview|on|off')
        else:
            if len(values) == 2 and values[0] in ('on', 'off') and values[1].isdecimal():
                preferences.write('notify', values[0]); preferences.write('notify_threshold', values[1])
            elif len(values) == 1 and values[0] in ('on', 'off'): preferences.write('notify', values[0])
            else: raise ValueError('Uso: retro-notify on|off [umbral segundos]')
    except (ValueError, OSError) as exc:
        parser.exit(2, f'Error: {exc}\n')


if __name__ == '__main__':
    main()
