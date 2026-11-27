#!/usr/bin/env python3
"""Manage only KDE's Ctrl+Alt+T application launcher binding."""
import json
import os
from pathlib import Path
import shutil
import sys

try:
    import dbus
except ImportError as exc:
    raise SystemExit('Se requiere el módulo Python dbus para atajos KDE') from exc

KEY = 0x04000000 | 0x08000000 | ord('T')
FLAGS = dbus.UInt32(6)  # SetPresent | NoAutoloading
KITTY = 'kitty.desktop'
KONSOLE = 'org.kde.konsole.desktop'
state_home = Path(os.environ.get('XDG_STATE_HOME', str(Path.home() / '.local/state')))
state = state_home / 'retro-terminal/terminal-shortcut.json'
config_home = Path(os.environ.get('XDG_CONFIG_HOME', str(Path.home() / '.config')))
config = config_home / 'kglobalshortcutsrc'
data_home = Path(os.environ.get('XDG_DATA_HOME', str(Path.home() / '.local/share')))
launcher = data_home / 'kglobalaccel/kitty.desktop'


def interface():
    bus = dbus.SessionBus()
    return dbus.Interface(bus.get_object('org.kde.kglobalaccel', '/kglobalaccel'), 'org.kde.KGlobalAccel')


def action_id(component):
    friendly = 'Kitty' if component == KITTY else 'Konsole'
    return dbus.Array([component, '_launch', friendly, f'Launch {friendly}'], signature='s')


def keys(iface, component):
    return [int(x) for x in iface.shortcut(action_id(component))]


def set_keys(iface, component, values):
    request = dbus.Array([dbus.Int32(x) for x in values], signature='i')
    actual = [int(x) for x in iface.setShortcut(action_id(component), request, FLAGS)]
    if actual != values:
        raise RuntimeError(f'Atajo rechazado para {component}: {actual}')


def owner(iface):
    result = list(iface.action(dbus.Int32(KEY)))
    return str(result[0]) if result else ''


def set_shortcut():
    if 'KDE' not in os.environ.get('XDG_CURRENT_DESKTOP', ''):
        raise RuntimeError('Esta operación requiere una sesión KDE')
    iface = interface()
    if state.exists():
        print('Atajo ya gestionado:', owner(iface))
        return
    current = owner(iface)
    if current not in ('', KONSOLE, KITTY):
        raise RuntimeError(f'Ctrl+Alt+T pertenece a {current}; se conserva')
    original = {KONSOLE: keys(iface, KONSOLE), KITTY: keys(iface, KITTY)}
    source = Path('/usr/share/applications/kitty.desktop')
    if not source.is_file():
        raise RuntimeError('No se encontró kitty.desktop')
    state.parent.mkdir(parents=True, exist_ok=True)
    if config.exists():
        backup = state.parent / 'kglobalshortcutsrc.before-terminal-shortcut'
        if not backup.exists():
            shutil.copy2(config, backup)
    launcher.parent.mkdir(parents=True, exist_ok=True)
    created = not launcher.exists()
    if created:
        shutil.copy2(source, launcher)
    elif launcher.read_bytes() != source.read_bytes():
        raise RuntimeError(f'Existe un lanzador diferente: {launcher}')
    try:
        iface.doRegister(action_id(KITTY))
        if current == KONSOLE:
            set_keys(iface, KONSOLE, [x for x in original[KONSOLE] if x != KEY])
        set_keys(iface, KITTY, [*original[KITTY], KEY] if KEY not in original[KITTY] else original[KITTY])
        if owner(iface) != KITTY:
            raise RuntimeError('El atajo no quedó asignado a Kitty')
    except Exception:
        set_keys(iface, KITTY, original[KITTY])
        set_keys(iface, KONSOLE, original[KONSOLE])
        if created:
            launcher.unlink(missing_ok=True)
        raise
    state.write_text(json.dumps({'original': original, 'created_launcher': created}, indent=2) + '\n')
    state.chmod(0o600)
    print('Ctrl+Alt+T ahora abre Kitty; estado reversible:', state)


def restore_shortcut():
    if not state.exists():
        raise RuntimeError('No hay atajo gestionado que restaurar')
    iface = interface()
    if owner(iface) != KITTY:
        raise RuntimeError('El atajo cambió; se conserva la configuración actual')
    saved = json.loads(state.read_text())
    original = saved['original']
    set_keys(iface, KITTY, original[KITTY])
    set_keys(iface, KONSOLE, original[KONSOLE])
    if saved['created_launcher']:
        launcher.unlink(missing_ok=True)
    state.unlink()
    print('Asignación anterior de Ctrl+Alt+T restaurada')


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ('set', 'restore', 'check'):
        raise SystemExit('Uso: terminal-shortcut.py set|restore|check')
    if sys.argv[1] == 'set':
        set_shortcut()
    elif sys.argv[1] == 'restore':
        restore_shortcut()
    else:
        print('Ctrl+Alt+T:', owner(interface()) or 'sin asignar')


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        raise SystemExit(f'Error: {exc}') from exc
