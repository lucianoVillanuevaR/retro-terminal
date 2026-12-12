#!/usr/bin/env python3
"""On-demand previews and confirmed Retro Experience changes."""
import subprocess
import sys
from pathlib import Path

import preferences
import ui
import lifecycle_lock

EXPERIENCE = Path(__file__).with_name('experience.py')
EVENTS = ('startup', 'navigation', 'confirm', 'error', 'complete', 'theme')
FIELDS = (
    ('animation', 'Animación', ('core', 'orbit', 'off')),
    ('animation_speed', 'Velocidad', ('fast', 'normal', 'cinematic')),
    ('animation_duration', 'Duración en ms', None),
    ('sound', 'Sonido general', ('on', 'off')),
    ('sound_volume', 'Volumen 0-100', None),
    ('banner', 'Bienvenida', ('retro', 'sevasto', 'minimal', 'off')),
    ('experience', 'Inicio automático', ('on', 'off')),
    ('experience_mode', 'Modo de inicio', ('always', 'smart', 'minimal', 'off')),
    *((f'sound_{event}', f'Evento {event}', ('on', 'off')) for event in EVENTS),
)


def apply_preference(key, value):
    """Apply a confirmed choice and its dependent setting as one operation."""
    with lifecycle_lock.hold():
        preferences.write(key, value)
        if key == 'animation_speed':
            preferences.write('animation_duration', str({'fast': 800, 'normal': 1400,
                                                         'cinematic': 2600}[value]))


def command(*args, check=True):
    result = subprocess.run([sys.executable, str(EXPERIENCE), *args], check=False)
    if result.returncode == 130:
        raise KeyboardInterrupt
    if check:
        result.check_returncode()
    return result.returncode


def menu():
    selected_gallery = None
    selected_field = None
    while True:
        try:
            choice = ui.select([('core', 'Previsualizar Retro Core', 'Sin guardar cambios'),
                            ('orbit', 'Previsualizar Retro Orbit', 'Sin guardar cambios'),
                            ('sounds', 'Escuchar sonidos', 'Seis eventos originales'),
                            ('full', 'Experiencia completa', 'Usa preferencias actuales'),
                            ('configure', 'Configurar', 'Aplicación con confirmación')],
                           'Retro Experience / Galería', selected_key=selected_gallery)
        except EOFError:
            print()
            return
        if not choice:
            return
        selected_gallery = choice
        if choice in ('core', 'orbit'):
            command('animation', 'preview', choice)
        elif choice == 'sounds':
            selected_event = None
            while True:
                event = ui.select([(event, event.title(), 'Escuchar WAV original') for event in EVENTS],
                                  'Sonidos', navigation_sound=False, selected_key=selected_event)
                if not event:
                    break
                selected_event = event
                command('sound', 'test', event, '--preview', check=False)
        elif choice == 'full':
            command('experience', 'preview')
        else:
            while True:
                selected = ui.select([(key, title, f'Actual: {preferences.read(key, "predeterminado")}')
                                      for key, title, _ in FIELDS], 'Opciones de Experience',
                                     selected_key=selected_field)
                if not selected:
                    break
                selected_field = selected
                _, title, choices = next(row for row in FIELDS if row[0] == selected)
                try:
                    value = (ui.select([(entry, entry, title) for entry in choices], title) if choices else
                             input(f'{title} (Enter cancela): ').strip())
                except EOFError:
                    print()
                    return
                if not value:
                    continue
                preferences.validate(selected, value)
                try:
                    accepted = input(f'Aplicar {title} = {value}? [s/N]: ').strip().casefold() == 's'
                except EOFError:
                    print()
                    return
                if not accepted:
                    continue
                apply_preference(selected, value)
                print('Ajuste aplicado')
                ui.play_event('confirm')
