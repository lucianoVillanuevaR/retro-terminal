#!/usr/bin/env python3
"""Small, local XDG preferences for Retro Terminal."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import importlib.util
import ctypes
import lifecycle_lock
import atomic_state
import stat

CONFIG_HOME = Path(os.environ.get('XDG_CONFIG_HOME', str(Path.home() / '.config')))
DIR = CONFIG_HOME / 'retro-terminal/preferences'
PREF_MARKER = DIR / '.managed'
SCHEMA = DIR / '.schema.json'
SCHEMA_VERSION = 1
SCHEMA_BYTES = b'{"schema_version":1}\n'
GENERATED_PREFS = {'kitty.conf', 'konsole.profile', 'konsole.colorscheme',
                   'alacritty.toml', 'alacritty.wrapper.toml', 'ghostty.conf',
                   'ghostty.wrapper', 'wezterm.lua', 'wezterm.wrapper.lua',
                   'xfce-terminalrc'}
VALID = {
    'mode': lambda v: v in ('minimal', 'full'),
    'emulator': lambda v: v in ('none', 'kitty', 'konsole', 'alacritty', 'ghostty', 'wezterm', 'xfce'),
    'prompt': lambda v: v in ('standard', 'compact'),
    'profile': lambda v: v in ('developer', 'minimal', 'system', 'classic'),
    'opacity': lambda v: bool(re.fullmatch(r'(?:0\.[5-9][0-9]?|1(?:\.0+)?)', v)) and .5 <= float(v) <= 1,
    'font_size': lambda v: bool(re.fullmatch(r'(?:[6-9]|[12][0-9]|3[0-2])(?:\.\d)?', v)),
    'font': lambda v: bool(re.fullmatch(r'[\w .+\-]{1,80}', v, re.UNICODE)) and ',' not in v,
    'cursor_shape': lambda v: v in ('block', 'beam', 'underline'),
}
VALID.update({f'module_{name}': lambda value: value in ('on', 'off') for name in
              ('atuin', 'delta', 'lazydocker', 'tldr', 'dust', 'duf', 'procs', 'jq', 'yq', 'hyperfine', 'tmux')})
VALID.update({
    'experience': lambda v: v in ('on', 'off'),
    'experience_mode': lambda v: v in ('always', 'smart', 'minimal', 'off'),
    'animation': lambda v: v in ('core', 'orbit', 'off'),
    'animation_speed': lambda v: v in ('fast', 'normal', 'cinematic'),
    'animation_duration': lambda v: v.isdecimal() and 200 <= int(v) <= 5000,
    'banner': lambda v: v in ('retro', 'sevasto', 'minimal', 'off'),
    'sound': lambda v: v in ('on', 'off'),
    'sound_volume': lambda v: v.isdecimal() and 0 <= int(v) <= 100,
    'notify': lambda v: v in ('on', 'off'),
    'notify_threshold': lambda v: v.isdecimal() and 5 <= int(v) <= 3600,
})
VALID.update({f'sound_{event}': lambda v: v in ('on', 'off') for event in
              ('startup', 'navigation', 'confirm', 'error', 'complete', 'theme')})
MARKER = '# Managed by Retro Terminal preferences\n'
LUA_MARKER = '-- Managed by Retro Terminal preferences\n'


def validate(key, value):
    if key not in VALID or not VALID[key](value):
        raise ValueError(f'Valor inválido para {key}: {value!r}')


def read(key, default=''):
    path = DIR / key
    if path.is_symlink():
        raise ValueError(f'Preferencia enlazada inesperadamente: {path}')
    if not path.is_file():
        return default
    value = path.read_text().strip()
    validate(key, value)
    return value


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Clave duplicada en esquema de preferencias')
        result[key] = value
    return result


def validate_schema_file(path):
    if path.is_symlink():
        raise ValueError('Esquema de preferencias enlazado')
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, 'rb') as stream:
        details = os.fstat(stream.fileno())
        if (not stat.S_ISREG(details.st_mode) or details.st_nlink != 1 or
                details.st_uid != os.geteuid() or details.st_mode & 0o077 or details.st_size > 128):
            raise ValueError('Archivo de esquema de preferencias inválido')
        raw = stream.read(129)
    if len(raw) > 128:
        raise ValueError('Esquema de preferencias demasiado grande')
    data = json.loads(raw.decode('utf-8'), object_pairs_hook=_unique)
    if not isinstance(data, dict) or set(data) != {'schema_version'} or type(data['schema_version']) is not int:
        raise ValueError('Esquema de preferencias inválido')
    version = data['schema_version']
    if version > SCHEMA_VERSION:
        raise ValueError(f'Esquema futuro de preferencias: {version}')
    if version != SCHEMA_VERSION:
        raise ValueError(f'Esquema de preferencias inválido: {version}')
    return version


def check_schema():
    if DIR.parent.is_symlink() or DIR.is_symlink():
        raise ValueError(f'Directorio de preferencias ajeno: {DIR}')
    if not DIR.exists():
        return 0
    directory = DIR.stat()
    if directory.st_uid != os.geteuid() or directory.st_mode & 0o077:
        raise ValueError('Permisos o propietario de preferencias inválidos')
    if (not DIR.is_dir() or not PREF_MARKER.is_file() or PREF_MARKER.is_symlink() or
            PREF_MARKER.stat().st_size > 64 or PREF_MARKER.read_text() != 'Retro Terminal preferences\n'):
        raise ValueError(f'Directorio de preferencias no gestionado: {DIR}')
    marker = PREF_MARKER.stat()
    if marker.st_uid != os.geteuid() or marker.st_nlink != 1 or marker.st_mode & 0o077:
        raise ValueError('Marcador de preferencias inseguro')
    if SCHEMA.is_symlink():
        raise ValueError('Esquema de preferencias enlazado')
    if not SCHEMA.exists():
        validate_legacy()
        return 0
    return validate_schema_file(SCHEMA)


def validate_legacy():
    for path in DIR.iterdir():
        if path.name == '.managed':
            continue
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 131072:
            raise ValueError(f'Archivo ajeno en preferencias: {path}')
        if path.name in VALID:
            read(path.name)
        elif path.name in GENERATED_PREFS:
            marker = LUA_MARKER if path.name.endswith('.lua') else MARKER
            if path.stat().st_size > 131072 or not path.read_text().startswith(marker):
                raise ValueError(f'Archivo generado no gestionado: {path}')
        else:
            raise ValueError(f'Archivo ajeno en preferencias: {path}')


def _publish_new_directory(staging):
    # Linux renameat2 with NOREPLACE prevents adopting an empty foreign directory.
    rename = ctypes.CDLL(None, use_errno=True).renameat2
    rename.argtypes = (ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint)
    rename.restype = ctypes.c_int
    if rename(-100, os.fsencode(staging), -100, os.fsencode(DIR), 1):
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), str(DIR))
    atomic_state.sync_dir(DIR.parent)


def prepare():
    with lifecycle_lock.hold():
        version = check_schema()
        if not DIR.exists():
            DIR.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            staging = Path(tempfile.mkdtemp(prefix='.preferences-new-', dir=DIR.parent))
            try:
                atomic_state.replace(staging / '.managed', b'Retro Terminal preferences\n')
                atomic_state.replace(staging / '.schema.json', SCHEMA_BYTES)
                _publish_new_directory(staging)
            finally:
                if staging.exists():
                    shutil.rmtree(staging)
        elif version == 0:
            atomic_state.replace(SCHEMA, SCHEMA_BYTES)
        DIR.chmod(0o700)


def atomic(path, content, managed=False, marker=MARKER, replace_foreign=False):
    with lifecycle_lock.hold():
        return _atomic(path, content, managed, marker, replace_foreign)


def _atomic(path, content, managed=False, marker=MARKER, replace_foreign=False):
    check_schema()
    if path.is_symlink():
        raise ValueError(f'No se sustituye un enlace ajeno: {path}')
    if managed and path.exists() and not path.read_text().startswith(marker):
        if not replace_foreign:
            raise ValueError(f'No se sustituye un archivo ajeno: {path} (usa --replace)')
        state = Path(os.environ.get('XDG_STATE_HOME', str(Path.home() / '.local/state'))) / 'retro-terminal'
        backups = state / 'backups' / 'preferences'
        if state.is_symlink() or backups.is_symlink():
            raise ValueError('Estado de respaldo enlazado inesperadamente')
        backups.mkdir(parents=True, exist_ok=True, mode=0o700)
        with tempfile.NamedTemporaryFile('wb', dir=backups, prefix=path.name + '-', delete=False) as backup:
            backup.write(path.read_bytes())
            backup_path = Path(backup.name)
        backup_path.chmod(0o600)
    prepare()
    with tempfile.NamedTemporaryFile('w', dir=DIR, prefix='.new-', delete=False) as tmp:
        tmp.write(content)
        tmp_path = Path(tmp.name)
    tmp_path.chmod(0o600)
    tmp_path.replace(path)


def write(key, value):
    validate(key, value)
    atomic(DIR / key, value + '\n')


def delete(key):
    with lifecycle_lock.hold():
        return _delete(key)


def _delete(key):
    if key not in VALID:
        raise ValueError('Preferencia desconocida')
    if not DIR.exists():
        return
    prepare()
    path = DIR / key
    if path.is_symlink():
        raise ValueError('Preferencia enlazada inesperadamente')
    if path.exists() and not path.is_file():
        raise ValueError('Preferencia ajena')
    path.unlink(missing_ok=True)


def render_kitty():
    lines = [MARKER.rstrip()]
    for key, directive in (('opacity', 'background_opacity'), ('font', 'font_family'), ('font_size', 'font_size'),
                           ('cursor_shape', 'cursor_shape')):
        value = read(key)
        if value:
            lines.append(f'{directive} {value}')
    if read('cursor_shape'):
        lines.append('shell_integration no-cursor')
    atomic(DIR / 'kitty.conf', '\n'.join(lines) + '\n', managed=True)


def fish_command():
    if os.access('/usr/bin/fish', os.X_OK):
        return '/usr/bin/fish'
    return shutil.which('fish') or 'fish'


def konsole_profile():
    font = read('font')
    size = read('font_size')
    lines = [MARKER.rstrip(), '[General]', 'Name=RetroTerminal', 'Parent=FALLBACK/',
             'Command=' + fish_command(), '', '[Appearance]', 'ColorScheme=RetroTerminal']
    if font or size:
        lines.append(f'Font={font or "Monospace"},{size or "13"},-1,5,50,0,0,0,0,0')
    return '\n'.join(lines) + '\n'


def render_konsole(replace_foreign=False):
    atomic(DIR / 'konsole.profile', konsole_profile(), managed=True,
           replace_foreign=replace_foreign)


def render_palette_overlay(emulator):
    current = CONFIG_HOME / 'retro-terminal/current'
    if not current.is_symlink() or not (current / 'palette.toml').is_file():
        return
    spec = importlib.util.spec_from_file_location('theme_builder', Path(__file__).resolve().parent / 'build-themes.py')
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    import tomllib
    palette = tomllib.loads((current / 'palette.toml').read_text())
    builder.validate_palette(palette)
    if emulator == 'konsole':
        content = builder.render(palette)['konsole.colorscheme']
        content = content.replace('Opacity=0.9', f'Opacity={read("opacity", "0.9")}')
        atomic(DIR / 'konsole.colorscheme', MARKER + content, managed=True)
    elif emulator == 'xfce':
        content = builder.render(palette)['xfce-terminalrc']
        font = read('font')
        size = read('font_size')
        if font or size:
            content += f'FontName={font or "Monospace"} {size or "13"}\n'
            content += 'FontUseSystem=FALSE\n'
        atomic(DIR / 'xfce-terminalrc', MARKER + content, managed=True)


def render_alacritty():
    lines = [MARKER.rstrip()]
    lines += ['[terminal.shell]', f'program = {json.dumps(fish_command())}', '']
    if read('opacity'):
        lines += ['[window]', f'opacity = {read("opacity")}', '']
    if read('font') or read('font_size'):
        lines.append('[font]')
        if read('font'):
            lines.append(f'normal = {{ family = {json.dumps(read("font"))} }}')
        if read('font_size'):
            lines.append(f'size = {read("font_size")}')
    atomic(DIR / 'alacritty.toml', '\n'.join(lines).rstrip() + '\n', managed=True)
    imports = [CONFIG_HOME / 'retro-terminal/current/alacritty.toml', DIR / 'alacritty.toml']
    wrapper = MARKER + '[general]\nimport = ' + json.dumps([str(path) for path in imports]) + '\n'
    atomic(DIR / 'alacritty.wrapper.toml', wrapper, managed=True)


def render_ghostty():
    lines = [MARKER.rstrip(), f'command = {fish_command()}']
    for key, directive in (('opacity', 'background-opacity'), ('font', 'font-family'), ('font_size', 'font-size')):
        value = read(key)
        if value:
            lines.append(f'{directive} = {value}')
    atomic(DIR / 'ghostty.conf', '\n'.join(lines) + '\n', managed=True)
    theme = CONFIG_HOME / 'retro-terminal/current/ghostty.conf'
    overlay = DIR / 'ghostty.conf'
    wrapper = MARKER + f'config-file = {json.dumps(str(theme))}\nconfig-file = {json.dumps(str(overlay))}\n'
    atomic(DIR / 'ghostty.wrapper', wrapper, managed=True)


def render_wezterm():
    lines = [LUA_MARKER.rstrip()]
    if read('font'):
        lines.append("local wezterm = require 'wezterm'")
    lines.append('return {')
    lines.append(f'  default_prog = {{ {json.dumps(fish_command())} }},')
    if read('opacity'):
        lines.append(f'  window_background_opacity = {read("opacity")},')
    if read('font_size'):
        lines.append(f'  font_size = {read("font_size")},')
    if read('font'):
        lines.append(f'  font = wezterm.font({json.dumps(read("font"))}),')
    lines.append('}')
    atomic(DIR / 'wezterm.lua', '\n'.join(lines) + '\n', managed=True, marker=LUA_MARKER)
    wrapper = LUA_MARKER + '''local home = os.getenv('XDG_CONFIG_HOME') or (os.getenv('HOME') .. '/.config')
local theme = dofile(home .. '/retro-terminal/current/wezterm.lua')
local overrides = dofile(home .. '/retro-terminal/preferences/wezterm.lua')
for key, value in pairs(overrides) do theme[key] = value end
return theme
'''
    atomic(DIR / 'wezterm.wrapper.lua', wrapper, managed=True, marker=LUA_MARKER)


def render_existing(replace_konsole=False):
    check_schema()
    for name, renderer in (('kitty.conf', render_kitty), ('konsole.profile', render_konsole),
                           ('alacritty.wrapper.toml', render_alacritty),
                           ('ghostty.wrapper', render_ghostty), ('wezterm.wrapper.lua', render_wezterm)):
        if (DIR / name).exists():
            if name == 'konsole.profile':
                renderer(replace_foreign=replace_konsole)
            else:
                renderer()
    for emulator, filename in (('konsole', 'konsole.colorscheme'), ('xfce', 'xfce-terminalrc')):
        if (DIR / filename).exists():
            render_palette_overlay(emulator)


def ensure(mode, emulator):
    prepare()
    for key in ('mode', 'emulator'):
        if (DIR / key).is_symlink():
            raise ValueError(f'Preferencia ajena: {DIR / key}')
    if not (DIR / 'mode').exists():
        write('mode', mode)
    if not (DIR / 'emulator').exists():
        write('emulator', emulator)
    if emulator == 'kitty' and not (DIR / 'kitty.conf').exists():
        render_kitty()
    if emulator == 'konsole' and not (DIR / 'konsole.profile').exists():
        render_konsole()
    if emulator in ('konsole', 'xfce'):
        render_palette_overlay(emulator)
    if emulator == 'alacritty' and not (DIR / 'alacritty.wrapper.toml').exists():
        render_alacritty()
    if emulator == 'ghostty' and not (DIR / 'ghostty.wrapper').exists():
        render_ghostty()
    if emulator == 'wezterm' and not (DIR / 'wezterm.wrapper.lua').exists():
        render_wezterm()


def dispatch(args):
    if args.action == 'check-schema':
        print(check_schema())
    elif args.action == 'migrate':
        prepare()
        print(SCHEMA_VERSION)
    elif args.action == 'ensure':
        ensure(args.mode, args.emulator)
    elif args.action == 'set':
        write(args.key, args.value)
        if args.key in ('font', 'font_size', 'opacity'):
            render_existing()
    elif args.action == 'get':
        check_schema()
        print(read(args.key))
    elif args.action == 'render':
        render_existing(replace_konsole=args.replace_konsole)
    elif args.action == 'render-konsole':
        render_konsole(replace_foreign=args.replace)
    else:
        check_schema()
        path = DIR / 'konsole.profile'
        if path.is_symlink() or not path.is_file() or path.read_text() != konsole_profile():
            raise ValueError('Perfil Konsole modificado o incompleto')


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='action', required=True)
    p = sub.add_parser('ensure')
    p.add_argument('mode', choices=('minimal', 'full'))
    p.add_argument('emulator', choices=('none', 'kitty', 'konsole', 'alacritty', 'ghostty', 'wezterm', 'xfce'))
    p = sub.add_parser('set')
    p.add_argument('key', choices=tuple(VALID))
    p.add_argument('value')
    p = sub.add_parser('get')
    p.add_argument('key', choices=tuple(VALID))
    p = sub.add_parser('render')
    p.add_argument('--replace-konsole', action='store_true')
    p = sub.add_parser('render-konsole')
    p.add_argument('--replace', action='store_true')
    sub.add_parser('check-konsole')
    sub.add_parser('check-schema')
    sub.add_parser('migrate')
    args = parser.parse_args()
    try:
        if args.action not in ('get', 'check-konsole', 'check-schema'):
            with lifecycle_lock.hold():
                dispatch(args)
        else:
            dispatch(args)
    except (ValueError, OSError, UnicodeError) as exc:
        parser.exit(2, f'Error: {exc}\n')


if __name__ == '__main__':
    main()
