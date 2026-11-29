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
    for key, invalid in (('experience', 'yes'), ('sound_volume', '101'),
                         ('animation_duration', '100'), ('notify_threshold', '1')):
        try: preferences.write(key, invalid)
        except ValueError: pass
        else: raise AssertionError((key, invalid))
    from unittest.mock import patch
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
    assert data['preferences']['sound_volume'] == '42'
    assert export_path.stat().st_mode & 0o777 == 0o600
    identifier = snapshot.create('experience-test')
    preferences.write('animation', 'core')
    snapshot.restore(identifier)
    assert preferences.read('animation') == 'orbit'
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
    time.sleep(.14)
    process.send_signal(signal.SIGINT)
    output = bytearray()
    while process.poll() is None or select.select([master], [], [], .1)[0]:
        readable, _, _ = select.select([master], [], [], .1)
        if readable:
            try: output.extend(os.read(master, 65536))
            except OSError: break
    os.close(master)
    assert process.wait(timeout=3) == 0
    assert b'\x1b[?25l' in output and b'\x1b[?25h' in output and b'\x1b[0m' in output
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
    preferences.write('experience', 'off')
    preferences.write('notify', 'on')
    preferences.write('notify_threshold', '5')
    master, slave = pty.openpty()
    notify_command = ['fish', '-i']
    def controlling_tty():
        os.setsid()
        fcntl.ioctl(slave, termios.TIOCSCTTY, 0)
    process = subprocess.Popen(notify_command, stdin=slave, stdout=slave, stderr=slave,
                               env=env, preexec_fn=controlling_tty)
    os.close(slave)
    time.sleep(.3)
    os.write(master, b'sh -c "sleep 5.1; exit 7"\necho RETRO_STATUS:$status\nsleep 5.1\necho RETRO_SUCCESS:$status\nexit\n')
    output = bytearray()
    until = time.monotonic() + 18
    while time.monotonic() < until:
        readable, _, _ = select.select([master], [], [], .1)
        if readable:
            try: output.extend(os.read(master, 65536))
            except OSError: break
        if process.poll() is not None and not readable:
            break
    process.wait(timeout=2)
    os.close(master)
    assert b'RETRO_STATUS:7' in output, output[-1000:]
    assert output.count(b'Tarea fallida') == 1, output[-1000:]
    assert b'RETRO_SUCCESS:0' in output, output[-1000:]
    assert output.count(b'Tarea terminada') == 1, output[-1000:]
    print('Retro Experience: activos, preferencias y TTY OK')
