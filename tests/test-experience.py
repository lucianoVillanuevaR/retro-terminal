#!/usr/bin/env python3
"""Asset, XDG and terminal safety regressions for Retro Experience."""
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import pty
import select
import signal
import subprocess
import sys
import tempfile
import time
import wave

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))

with tempfile.TemporaryDirectory() as temp:
    os.environ['XDG_CONFIG_HOME'] = temp + '/config'
    os.environ['XDG_STATE_HOME'] = temp + '/state'
    import preferences
    import experience
    spec = importlib.util.spec_from_file_location('assets_builder', SCRIPTS / 'build-experience.py')
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    builder.ASSETS = Path(temp) / 'assets'
    builder.build()
    for source in (ROOT / 'assets/experience').iterdir():
        rebuilt = builder.ASSETS / source.name
        assert hashlib.sha256(source.read_bytes()).digest() == hashlib.sha256(rebuilt.read_bytes()).digest(), source
        if source.suffix == '.wav':
            with wave.open(str(source)) as wav:
                assert wav.getnchannels() == 1 and wav.getsampwidth() == 2 and wav.getframerate() == 22050
                assert wav.getnframes() > 0
        else:
            with gzip.open(source, 'rt') as stream:
                frames = json.load(stream)
            assert len(frames) == 48
    for key, value in (('experience', 'off'), ('animation', 'core'), ('banner', 'retro'),
                       ('sound', 'off'), ('sound_volume', '35'), ('notify', 'off')):
        preferences.write(key, value)
        assert preferences.read(key) == value
    cli = [sys.executable, str(SCRIPTS / 'experience.py')]
    for command in (('experience', 'on'), ('experience', 'off'),
                    ('animation', 'speed', 'fast'), ('animation', 'duration', '1400'),
                    ('animation', 'orbit'), ('banner', 'minimal'), ('sound', 'volume', '42'),
                    ('sound', 'off'), ('notify', 'on', '30'), ('notify', 'off')):
        subprocess.run([*cli, *command], check=True, env=os.environ)
    assert preferences.read('experience') == 'off'
    assert preferences.read('animation') == 'orbit'
    assert preferences.read('animation_duration') == '1400'
    assert preferences.read('sound_volume') == '42'
    assert preferences.read('experience_mode', 'always') == 'always'
    subprocess.run([*cli, 'experience', 'mode', 'smart'], check=True, env=os.environ)
    assert preferences.read('experience_mode') == 'smart'
    from unittest.mock import patch
    runtime = Path(temp) / 'runtime'
    runtime.mkdir(mode=0o700)
    with patch.dict(os.environ, {'XDG_RUNTIME_DIR': str(runtime), 'KITTY_PID': str(os.getpid())}):
        assert experience.first_start_in_terminal_session()
        assert not experience.first_start_in_terminal_session()
    with patch.dict(os.environ, {'XDG_RUNTIME_DIR': str(runtime), 'KITTY_PID': '99999999'}):
        assert experience.first_start_in_terminal_session()
    for key, invalid in (('experience', 'yes'), ('sound_volume', '101'),
                         ('animation_duration', '100'), ('notify_threshold', '1')):
        try: preferences.write(key, invalid)
        except ValueError: pass
        else: raise AssertionError((key, invalid))
    with patch.object(experience.shutil, 'which', return_value=None):
        assert experience.sound('startup', force=True) is False
    subprocess.run([str(ROOT / 'install.sh'), '--config-only', '--emulator', 'none'],
                   env=os.environ, stdout=subprocess.DEVNULL, check=True)
    import portable
    import snapshot
    preferences.write('experience', 'on')
    preferences.write('animation', 'orbit')
    preferences.write('sound_volume', '42')
    export_path = Path(temp) / 'portable.json'
    portable.export(export_path)
    data = json.loads(export_path.read_text())
    assert data['preferences']['animation'] == 'orbit'
    assert data['preferences']['experience_mode'] == 'smart'
    assert data['preferences']['sound_volume'] == '42'
    assert export_path.stat().st_mode & 0o777 == 0o600
    identifier = snapshot.create('experience-test')
    preferences.write('animation', 'core')
    snapshot.restore(identifier)
    assert preferences.read('animation') == 'orbit'
    assert preferences.read('experience_mode') == 'smart'
    preferences.write('animation', 'core')
    portable.import_file(export_path)
    assert preferences.read('animation') == 'orbit'
    old = dict(data)
    old['preferences'] = {'prompt': 'compact'}
    old_path = Path(temp) / 'v080.json'
    old_path.write_text(json.dumps(old))
    portable.import_file(old_path)
    assert preferences.read('prompt') == 'compact'
    env = {**os.environ, 'TERM': 'xterm-256color'}
    command = [sys.executable, str(SCRIPTS / 'experience.py'), 'animation', 'preview', 'core']
    assert subprocess.run(command, env=env, capture_output=True, timeout=3).stdout == b''
    assert subprocess.run(command, env={**env, 'SSH_CONNECTION': 'x'}, capture_output=True, timeout=3).stdout == b''
    assert subprocess.run(command, env={**env, 'TERM': 'dumb'}, capture_output=True, timeout=3).stdout == b''
    master, slave = pty.openpty()
    import fcntl, struct, termios
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack('HHHH', 35, 90, 0, 0))
    process = subprocess.Popen(command, stdin=slave, stdout=slave, stderr=slave, env=env)
    os.close(slave)
    output = bytearray()
    until = time.monotonic() + 2
    while b'\x1b[?25l' not in output and time.monotonic() < until:
        readable, _, _ = select.select([master], [], [], .05)
        if readable:
            try: output.extend(os.read(master, 65536))
            except OSError: break
    process.send_signal(signal.SIGINT)
    while process.poll() is None or select.select([master], [], [], .1)[0]:
        readable, _, _ = select.select([master], [], [], .1)
        if readable:
            try: output.extend(os.read(master, 65536))
            except OSError: break
    os.close(master)
    assert process.wait(timeout=3) == 0
    assert b'\x1b[?25l' in output and b'\x1b[?25h' in output and b'\x1b[0m' in output and b'\x1b[u' in output
    assert b'\x1b[?1049h' not in output
    master, slave = pty.openpty()
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack('HHHH', 6, 15, 0, 0))
    tiny = subprocess.Popen(command, stdin=slave, stdout=slave, stderr=slave, env=env)
    os.close(slave)
    assert tiny.wait(timeout=3) == 0
    try: tiny_output = os.read(master, 4096)
    except OSError: tiny_output = b''
    os.close(master)
    assert b'\x1b[?25l' not in tiny_output
    assert b'Ventana demasiado peque' in tiny_output
    def run_pty(command, columns=90, rows=35, extra_env=None):
        master, slave = pty.openpty()
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack('HHHH', rows, columns, 0, 0))
        started = time.time_ns()
        process = subprocess.Popen(command, stdin=slave, stdout=slave, stderr=slave,
                                   env={**env, **(extra_env or {})})
        os.close(slave)
        output = bytearray()
        deadline = time.monotonic() + 5
        try:
            while time.monotonic() < deadline:
                readable, _, _ = select.select([master], [], [], .05)
                if readable:
                    try: output.extend(os.read(master, 65536))
                    except OSError: break
                if process.poll() is not None and not readable:
                    break
            assert process.wait(timeout=1) == 0, output[-1000:]
        finally:
            os.close(master)
            if process.poll() is None:
                process.kill(); process.wait()
        return bytes(output), started, time.time_ns()
    preferences.write('experience_mode', 'off')
    output, _, _ = run_pty([*cli, 'experience', 'preview', '--startup'])
    assert output == b''
    preferences.write('experience_mode', 'minimal')
    output, _, _ = run_pty([*cli, 'experience', 'preview', '--startup'])
    assert b'SISTEMA PREPARADO' in output and b'\x1b[?25l' not in output
    preferences.write('experience_mode', 'smart')
    smart_env = {'XDG_RUNTIME_DIR': str(runtime), 'KONSOLE_DBUS_SERVICE': ':1.4242'}
    first, _, _ = run_pty([*cli, 'experience', 'preview', '--startup'], extra_env=smart_env)
    second, _, _ = run_pty([*cli, 'experience', 'preview', '--startup'], extra_env=smart_env)
    assert b'SISTEMA PREPARADO' in first and second == b''
    preferences.write('experience_mode', 'always')
    backend_dir = Path(temp) / 'fake-audio'
    backend_dir.mkdir()
    backend = backend_dir / 'pw-play'
    backend.write_text('#!/bin/sh\ndate +%s%N > "$RETRO_AUDIO_LOG"\n'
                       'if [ -n "$RETRO_AUDIO_EVENTS" ]; then printf "%s\\n" "$RETRO_SOUND_EVENT" >> "$RETRO_AUDIO_EVENTS"; fi\n')
    backend.chmod(0o700)
    audio_log = Path(temp) / 'startup-time'
    sound_env = {'PATH': str(backend_dir) + os.pathsep + os.environ['PATH'],
                 'RETRO_AUDIO_LOG': str(audio_log), 'NO_COLOR': '1'}
    preferences.write('animation_duration', '200')
    for kind in ('core', 'orbit', 'off'):
        preferences.write('animation', kind)
        for banner in ('retro', 'sevasto', 'minimal', 'off'):
            preferences.write('banner', banner)
            for sound_state in ('on', 'off'):
                preferences.write('sound', sound_state)
                if audio_log.exists(): audio_log.unlink()
                output, _, ended = run_pty([*cli, 'experience', 'preview'],
                                            extra_env={**sound_env, 'XDG_STATE_HOME': str(Path(temp) / f'state-{kind}-{banner}-{sound_state}')})
                assert (b'\x1b[?25l' in output) == (kind != 'off'), (kind, banner, sound_state)
                assert (b'SISTEMA PREPARADO' in output) == (banner != 'off'), (kind, banner, sound_state)
                if sound_state == 'on':
                    until = time.monotonic() + 2
                    while not audio_log.exists() and time.monotonic() < until:
                        time.sleep(.01)
                assert audio_log.exists() == (sound_state == 'on'), (kind, banner, sound_state, output[-500:])
                if audio_log.exists() and kind != 'off':
                    assert int(audio_log.read_text()) < ended - 50_000_000, (kind, banner)
    preferences.write('sound', 'off')
    preferences.write('animation', 'core')
    preferences.write('banner', 'minimal')
    centered, _, _ = run_pty([*cli, 'experience', 'preview'], columns=40, rows=18)
    assert b'\x1b[3;5H' in centered
    tiny_manual, _, _ = run_pty([*cli, 'experience', 'preview'], columns=15, rows=6)
    assert b'Ventana demasiado peque' in tiny_manual and b'\x1b[?25l' not in tiny_manual
    tiny_startup, _, _ = run_pty([*cli, 'experience', 'preview', '--startup'], columns=15, rows=6)
    assert b'Ventana demasiado peque' not in tiny_startup
    for kind in ('core', 'orbit'):
        preferences.write('animation', kind)
        startup, _, _ = run_pty(['fish', '-ic', 'echo TERMINAL_READY'])
        assert b'\x1b[?25l' in startup and b'TERMINAL_READY' in startup, kind
    preferences.write('animation_duration', '1400')
    preferences.write('experience', 'off')
    preferences.write('notify', 'on')
    preferences.write('notify_threshold', '5')
    preferences.write('sound', 'on')
    notify_events = Path(temp) / 'notify-events'
    notify_env = {**env, **sound_env, 'RETRO_AUDIO_EVENTS': str(notify_events),
                  'XDG_STATE_HOME': str(Path(temp) / 'notify-state')}
    master, slave = pty.openpty()
    notify_command = ['fish', '-i']
    def controlling_tty():
        os.setsid()
        fcntl.ioctl(slave, termios.TIOCSCTTY, 0)
    process = subprocess.Popen(notify_command, stdin=slave, stdout=slave, stderr=slave,
                               env=notify_env, preexec_fn=controlling_tty)
    os.close(slave)
    output = bytearray()
    query_tail = bytearray()
    def await_output(marker, seconds, start):
        until = time.monotonic() + seconds
        while marker not in output[start:] and time.monotonic() < until:
            readable, _, _ = select.select([master], [], [], max(0, min(.1, until - time.monotonic())))
            if readable:
                try: chunk = os.read(master, 65536)
                except OSError: break
                if not chunk: break
                # Fish 4.9 queries terminal attributes before showing its first prompt.
                # A real xterm replies; pty.openpty() does not emulate that response.
                if b'\x1b[0c' in query_tail + chunk:
                    os.write(master, b'\x1b[?1;2c')
                query_tail[:] = chunk[-3:]
                output.extend(chunk)
            if process.poll() is not None:
                break
        assert marker in output[start:], f'Missing {marker!r}; Fish output: {output[-2000:]!r}'
    def run_line(line, marker, seconds):
        start = len(output)
        os.write(master, line + b'\n')
        await_output(marker, seconds, start)
        # Wait for the next prompt before sending another line. Fish can discard
        # queued input while it switches terminal modes after a foreground job.
        await_output(b'\x1b[?2004h', 4, start)
    try:
        await_output(b'\x1b[?2004h', 4, 0)
        run_line(b'echo RETRO_READY', b'RETRO_READY\r\n', 4)
        run_line(b'sh -c "sleep 5.1; exit 7"', b'Tarea fallida', 8)
        run_line(b'echo RETRO_STATUS:$status', b'RETRO_STATUS:7\r\n', 4)
        run_line(b'sleep 6; and false', b'Tarea fallida', 9)
        run_line(b'echo RETRO_AND_STATUS:$status', b'RETRO_AND_STATUS:1\r\n', 4)
        run_line(b'sleep 5.1', b'Tarea terminada', 8)
        run_line(b'echo RETRO_SUCCESS:$status', b'RETRO_SUCCESS:0\r\n', 4)
        canceled_start = len(output)
        os.write(master, b'sleep 6\n')
        time.sleep(.5)
        os.write(master, b'\x03')
        await_output(b'\x1b[?2004h', 4, canceled_start)
        assert b'Tarea fallida' not in output[canceled_start:] and b'Tarea terminada' not in output[canceled_start:]
        os.write(master, b'exit 0\n')
        until = time.monotonic() + 3
        while process.poll() is None and time.monotonic() < until:
            readable, _, _ = select.select([master], [], [], .1)
            if readable:
                try: output.extend(os.read(master, 65536))
                except OSError: break
        assert process.wait(timeout=3) == 0, f'Fish did not exit; output: {output[-2000:]!r}'
    finally:
        try: foreground = os.tcgetpgrp(master)
        except OSError: foreground = None
        os.close(master)
        if process.poll() is None:
            if foreground not in (None, process.pid):
                try:
                    if os.getsid(foreground) == process.pid:
                        os.killpg(foreground, signal.SIGTERM)
                except ProcessLookupError: pass
            try: os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError: pass
            try: process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                try: os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError: pass
                process.wait(timeout=2)
    assert b'RETRO_STATUS:7' in output, output[-1000:]
    assert b'RETRO_AND_STATUS:1' in output, output[-1000:]
    assert output.count(b'Tarea fallida') == 2, output[-1000:]
    assert b'RETRO_SUCCESS:0' in output, output[-1000:]
    assert output.count(b'Tarea terminada') == 1, output[-1000:]
    until = time.monotonic() + 2
    while (not notify_events.exists() or len(notify_events.read_text().splitlines()) < 3) and time.monotonic() < until:
        time.sleep(.02)
    assert notify_events.read_text().splitlines() == ['error', 'error', 'complete']
    print('Retro Experience: activos, preferencias y TTY OK')
