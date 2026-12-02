#!/usr/bin/env python3
"""Audio event regressions with fake backends; no audible output is asserted."""
import os
from pathlib import Path
import pty
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))


def backend(path, body):
    path.write_text('#!/bin/sh\n' + body + '\n')
    path.chmod(0o700)


with tempfile.TemporaryDirectory(prefix='retro-sound-test-') as temporary:
    base = Path(temporary)
    os.environ['XDG_CONFIG_HOME'] = str(base / 'config')
    os.environ['XDG_STATE_HOME'] = str(base / 'state')
    os.environ['XDG_RUNTIME_DIR'] = str(base / 'runtime')
    (base / 'runtime').mkdir()
    import experience
    import preferences

    executable = [sys.executable, str(ROOT / 'scripts/experience.py'), 'sound']
    directory = base / 'bin'
    directory.mkdir()
    played = base / 'events.log'
    started = base / 'started'
    backend(directory / 'pw-play', 'printf "%s\\n" "$RETRO_SOUND_EVENT" >> "$RETRO_AUDIO_EVENTS"')
    env = {**os.environ, 'PATH': str(directory), 'RETRO_AUDIO_EVENTS': str(played)}
    for key, value in (('sound', 'on'), ('sound_volume', '35')):
        preferences.write(key, value)

    with patch.dict(os.environ, env):
        for event in experience.EVENTS:
            preferences.write('sound_' + event, 'off')
            disabled_event = experience.play_sound(event)
            assert disabled_event.status == 'disabled' and f'Evento {event} desactivado' == disabled_event.detail
            disabled_cli = subprocess.run([*executable, 'test', event], env=env,
                                          capture_output=True, text=True)
            assert disabled_cli.returncode == 2 and f'Evento {event} desactivado' in disabled_cli.stdout
            assert experience.play_sound(event, preview=True).status == 'played'
            preferences.write('sound_' + event, 'on')
            assert experience.play_sound(event).status == 'played'
        assert played.read_text().splitlines() == [event for event in experience.EVENTS for _ in range(2)]

        preferences.write('sound_volume', '0')
        count = len(played.read_text().splitlines())
        assert experience.play_sound('startup').status == 'muted'
        assert len(played.read_text().splitlines()) == count
        muted = subprocess.run([*executable, 'test', 'startup'], env=env, capture_output=True, text=True)
        assert muted.returncode == 3 and 'volumen cero' in muted.stdout
        preferences.write('sound_volume', '70')

        diagnostic = subprocess.run([*executable, 'test', 'startup'], env=env, capture_output=True, text=True)
        assert diagnostic.returncode == 0, diagnostic.stderr
        assert all(text in diagnostic.stdout for text in ('Evento: startup', 'Backend: pw-play',
                                                          'Volumen efectivo: 70%', 'reproducción aceptada'))

        with patch.object(experience.shutil, 'which', return_value=None):
            assert experience.play_sound('startup').status == 'unavailable'
        missing_env = {**env, 'PATH': str(base / 'empty')}
        missing = subprocess.run([*executable, 'test', 'startup'], env=missing_env,
                                 capture_output=True, text=True)
        assert missing.returncode == 4 and 'backend no disponible' in missing.stdout

        backend(directory / 'pw-play', 'echo "servidor sin conexión" >&2\nexit 7')
        failure = subprocess.run([*executable, 'test', 'startup'], env=env,
                                 capture_output=True, text=True)
        assert failure.returncode == 6 and 'código 7' in failure.stdout and 'fallo de reproducción' in failure.stdout
        backend(directory / 'paplay', 'printf "%s\\n" "$RETRO_SOUND_EVENT" >> "$RETRO_AUDIO_EVENTS"')
        assert experience.play_sound('startup').backend == 'paplay'
        (directory / 'paplay').unlink()

        backend(directory / 'pw-play',
                'printf started > "$RETRO_AUDIO_STARTED"\n/bin/sleep 0.5\n'
                'printf "%s\\n" "$RETRO_SOUND_EVENT" >> "$RETRO_AUDIO_EVENTS"')
        os.environ['RETRO_AUDIO_STARTED'] = str(started)
        with ThreadPoolExecutor(max_workers=1) as pool:
            first = pool.submit(experience.play_sound, 'startup')
            until = time.monotonic() + 2
            while not started.exists() and time.monotonic() < until:
                time.sleep(.01)
            assert started.exists()
            assert experience.play_sound('confirm').status == 'busy'
            busy = subprocess.run([*executable, 'test', 'confirm'], env=env,
                                  capture_output=True, text=True)
            assert busy.returncode == 5 and 'omitido por concurrencia' in busy.stdout
            assert first.result().status == 'played'

        # Fish captures a menu command's stdout; stderr remains the TTY.
        backend(directory / 'pw-play',
                '/bin/sleep 0.3\nprintf "%s\\n" "$RETRO_SOUND_EVENT" >> "$RETRO_AUDIO_EVENTS"')
        code = ("import sys;sys.path.insert(0,%r);import ui;"
                "print(ui.select([('one','Uno','Elegir')],'Prueba'))" % str(ROOT / 'scripts'))
        def select_in_pty(answer):
            master, slave = pty.openpty()
            process = subprocess.Popen([sys.executable, '-c', code], stdin=slave, stderr=slave,
                                       stdout=subprocess.PIPE, env=env, text=True)
            try:
                time.sleep(.15)
                os.write(master, answer)
                output, _ = process.communicate(timeout=3)
                return output
            finally:
                os.close(master)
                os.close(slave)
        before = played.read_text().splitlines().count('navigation')
        assert select_in_pty(b'1\n').strip() == 'one'
        until = time.monotonic() + 2
        while played.read_text().splitlines().count('navigation') == before and time.monotonic() < until:
            time.sleep(.02)
        assert played.read_text().splitlines().count('navigation') == before + 1
        assert select_in_pty(b'0\n').strip() == 'None'
        time.sleep(.35)
        assert played.read_text().splitlines().count('navigation') == before + 1

    preferences.write('sound', 'off')
    before = len(played.read_text().splitlines())
    with patch.dict(os.environ, env):
        assert experience.play_sound('startup').status == 'disabled'
    disabled = subprocess.run([*executable, 'test', 'startup'], env=env, capture_output=True, text=True)
    assert disabled.returncode == 2 and 'audio desactivado' in disabled.stdout
    assert len(played.read_text().splitlines()) == before
    preview = subprocess.run([*executable, 'test', 'startup', '--preview'], env=env,
                             capture_output=True, text=True)
    assert preview.returncode == 0 and 'reproducción aceptada' in preview.stdout
    preferences.write('notify', 'off')
    preferences.write('notify_threshold', '30')
    invalid = subprocess.run([sys.executable, str(ROOT / 'scripts/experience.py'), 'notify', 'on', '3'],
                             env=env, capture_output=True, text=True)
    assert invalid.returncode == 2 and '5 y 3600 segundos' in invalid.stderr
    assert preferences.read('notify') == 'off' and preferences.read('notify_threshold') == '30'
    valid = subprocess.run([sys.executable, str(ROOT / 'scripts/experience.py'), 'notify', 'on', '5'],
                           env=env, capture_output=True, text=True)
    assert valid.returncode == 0 and preferences.read('notify') == 'on' and preferences.read('notify_threshold') == '5'
    doctor_home = base / 'doctor-home'
    doctor_home.mkdir()
    doctor_env = {**os.environ, 'HOME': str(doctor_home),
                  'XDG_CONFIG_HOME': str(base / 'doctor-config'),
                  'XDG_STATE_HOME': str(base / 'doctor-state'),
                  'XDG_DATA_HOME': str(base / 'doctor-data')}
    subprocess.run([str(ROOT / 'install.sh'), '--config-only', '--minimal', '--emulator', 'none'],
                   env=doctor_env, stdout=subprocess.DEVNULL, check=True)
    doctor_prefs = Path(doctor_env['XDG_CONFIG_HOME']) / 'retro-terminal/preferences'
    (doctor_prefs / 'sound').write_text('on\n')
    (doctor_prefs / 'sound_volume').write_text('0\n')
    doctor = subprocess.run([str(ROOT / 'scripts/doctor.sh')], env=doctor_env,
                            capture_output=True, text=True)
    assert doctor.returncode != 0 and 'Audio volumen' in doctor.stdout and '0%' in doctor.stdout
    print('Audio simulado: seis eventos, volumen, errores, fallback, concurrencia y umbral OK')
