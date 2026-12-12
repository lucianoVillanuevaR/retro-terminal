#!/usr/bin/env python3
"""Manage built-in and XDG personal palettes."""
import argparse
import importlib.util
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import lifecycle_lock
import atomic_state
import tomllib
import stat
import manifest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('theme_builder', ROOT / 'scripts/build-themes.py')
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
CONFIG_HOME = Path(os.environ.get('XDG_CONFIG_HOME', str(Path.home() / '.config')))
CURRENT = CONFIG_HOME / 'retro-terminal/current'
PERSONAL = CONFIG_HOME / 'retro-terminal/themes'
CHOICES = ('dark', 'amber', 'forest', 'midnight')
NAME = re.compile(r'[a-z][a-z0-9-]{0,31}\Z')


def path(name):
    if not NAME.fullmatch(name):
        raise ValueError('Nombre de tema inválido')
    if name in CHOICES:
        return ROOT / 'themes' / ('retro-' + name)
    return PERSONAL / name


def names():
    personal = [] if not PERSONAL.is_dir() or PERSONAL.is_symlink() else [p.name for p in PERSONAL.iterdir() if p.is_dir() and not p.is_symlink() and NAME.fullmatch(p.name) and (p / '.managed').is_file() and not (p / '.managed').is_symlink()]
    return [*CHOICES, *sorted(personal)]


def palette(name):
    directory = path(name)
    if name not in CHOICES and (PERSONAL.is_symlink() or PERSONAL.parent.is_symlink()):
        raise ValueError('Directorio de temas ajeno')
    marker = directory / '.managed'
    if name not in CHOICES:
        if marker.is_symlink() or not marker.is_file() or marker.read_text() != 'Retro Terminal personal theme\n':
            raise ValueError('Tema personal no gestionado')
    if directory.is_symlink() or not (directory / 'palette.toml').is_file() or (directory / 'palette.toml').is_symlink():
        raise ValueError(f'Tema inexistente: {name}')
    data = tomllib.loads((directory / 'palette.toml').read_text())
    builder.validate_palette(data)
    return data


def active():
    if not CURRENT.is_symlink():
        return None
    try:
        target = CURRENT.resolve(strict=True)
    except (FileNotFoundError, RuntimeError):
        return None
    for name in names():
        if target == path(name):
            return name
    return None


def managed():
    return CURRENT.is_symlink() and any(path == CURRENT for path, _ in manifest.load(missing_ok=True)) and active() is not None


def select(name):
    with lifecycle_lock.hold():
        return _select(name)


def _select(name):
    data = palette(name)
    if not managed():
        raise ValueError('La selección de tema no está gestionada por Retro Terminal')
    if name not in CHOICES:
        _save(name, data, replace=True)
    changed = active() != name
    if changed:
        temporary = CURRENT.with_name('current.new')
        if temporary.exists() or temporary.is_symlink():
            raise ValueError(f'Ruta temporal ocupada: {temporary}')
        temporary.symlink_to(path(name), target_is_directory=True)
        temporary.replace(CURRENT)
    import preferences
    preferences.render_existing()
    if sys.stdout.isatty() and os.environ.get('KITTY_WINDOW_ID'):
        for index, key in enumerate(builder.ANSI):
            sys.stdout.write(f'\x1b]4;{index};{data[key]}\x07')
        for code, key in ((10, 'foreground'), (11, 'background'), (12, 'yellow')):
            sys.stdout.write(f'\x1b]{code};{data[key]}\x07')
    print(f'Tema activo: {data["name"]}')
    if changed:
        import ui
        ui.play_event('theme')


def ensure_personal():
    if PERSONAL.is_symlink() or PERSONAL.parent.is_symlink():
        raise ValueError('Directorio de temas ajeno')
    PERSONAL.mkdir(mode=0o700, parents=True, exist_ok=True)


def save(name, data, replace=False):
    with lifecycle_lock.hold():
        return _save(name, data, replace)


def _save(name, data, replace=False):
    if name in CHOICES or not NAME.fullmatch(name):
        raise ValueError('Elige un nombre personal válido')
    builder.validate_palette(data)
    ensure_personal()
    destination = PERSONAL / name
    if destination.exists() or destination.is_symlink():
        if not replace or destination.is_symlink() or not destination.is_dir():
            raise ValueError('El tema ya existe o no está gestionado')
        if (destination / '.managed').is_symlink() or (destination / '.managed').read_text() != 'Retro Terminal personal theme\n':
            raise ValueError('El tema no está gestionado')
        if set(p.name for p in destination.iterdir()) - {'.managed', 'palette.toml', *builder.render(data)}:
            raise ValueError('El tema contiene archivos ajenos')
        if any(p.is_symlink() or not p.is_file() for p in destination.iterdir()):
            raise ValueError('El tema contiene enlaces o archivos inesperados')
    outputs = {'.managed': 'Retro Terminal personal theme\n',
               'palette.toml': builder.palette_toml(data), **builder.render(data)}
    publish_contents(name, outputs, exchange=destination.exists())
    print(f'Tema guardado: {name}')


def validate_contents(name, contents):
    if name in CHOICES or not NAME.fullmatch(name) or not isinstance(contents, dict):
        raise ValueError('Tema de recuperación inválido')
    if contents.get('.managed') != 'Retro Terminal personal theme\n' or 'palette.toml' not in contents:
        raise ValueError('Tema de recuperación incompleto')
    if not isinstance(contents['palette.toml'], str):
        raise ValueError('Paleta de recuperación inválida')
    data = tomllib.loads(contents['palette.toml'])
    builder.validate_palette(data)
    if (set(contents) - {'.managed', 'palette.toml', *builder.render(data)} or
            any(not isinstance(v, str) or len(v.encode()) > 131072 for v in contents.values())):
        raise ValueError('Contenido de tema inválido')


def contents(name):
    directory = path(name)
    palette(name)
    result = {}
    for source in directory.iterdir():
        if source.is_symlink() or not source.is_file() or source.stat().st_nlink != 1 or source.stat().st_size > 131072:
            raise ValueError('Archivo ajeno en tema personal')
        result[source.name] = source.read_bytes().decode('utf-8')
    validate_contents(name, result)
    return result


def publish_contents(name, outputs, *, exchange=False):
    validate_contents(name, outputs)
    ensure_personal()
    destination = path(name)
    if exchange:
        contents(name)  # Refuse foreign files before replacing a managed directory.
    staging = Path(tempfile.mkdtemp(prefix='.theme-', dir=PERSONAL))
    try:
        for filename, content in outputs.items():
            atomic_state.replace(staging / filename, content.encode())
        atomic_state.publish_directory(staging, destination, exchange=exchange)
    finally:
        if staging.exists():
            shutil.rmtree(staging)


def preview(name):
    p = palette(name)
    print(f'{name}: {p["name"]} | contraste texto {builder.contrast(p["foreground"], p["background"]):.2f}:1 | acento {builder.contrast(p["yellow"], p["background"]):.2f}:1')
    for key in builder.COLORS:
        value = p[key]
        rgb = tuple(int(value[i:i+2], 16) for i in (1, 3, 5))
        sample = f'\x1b[48;2;{rgb[0]};{rgb[1]};{rgb[2]}m    \x1b[0m' if sys.stdout.isatty() and os.environ.get('NO_COLOR') is None else ''
        print(f'{key:18} {value}  {sample}')


def import_palette(file):
    source = Path(file)
    if any(parent.is_symlink() for parent in source.absolute().parents):
        raise ValueError('La ruta del tema contiene un enlace')
    descriptor = os.open(source, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, 'rb') as stream:
        details = os.fstat(stream.fileno())
        if not stat.S_ISREG(details.st_mode) or details.st_nlink != 1 or details.st_mode & 0o022:
            raise ValueError('Archivo de tema inválido')
        raw = stream.read(8193)
    if len(raw) > 8192:
        raise ValueError('Archivo de tema demasiado grande')
    data = tomllib.loads(raw.decode('utf-8'))
    builder.validate_palette(data)
    return data


def _main():
    if len(sys.argv) == 2 and sys.argv[1] not in ('list', '-h', '--help') and sys.argv[1] not in ('choose', 'preview', 'validate', 'create', 'duplicate', 'set', 'export', 'import', 'reset'):
        try:
            select(sys.argv[1])
        except (ValueError, OSError, tomllib.TOMLDecodeError) as exc:
            import ui
            ui.play_event('error')
            raise SystemExit(f'Error: {exc}') from exc
        return
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action')
    for action in ('list', 'choose', 'preview', 'validate', 'create', 'duplicate', 'set', 'export', 'import', 'reset'):
        p = sub.add_parser(action)
        if action in ('preview', 'validate', 'create', 'export', 'reset'):
            p.add_argument('name')
        elif action in ('duplicate', 'import'):
            p.add_argument('name')
            p.add_argument('source')
        elif action == 'set':
            p.add_argument('name'); p.add_argument('color'); p.add_argument('value')
        elif action == 'export':
            pass
        if action == 'export':
            p.add_argument('file')
    args = parser.parse_args()
    try:
        if args.action == 'list':
            for name in names():
                print(f'{"*" if active() == name else " "} {name:<32} {palette(name)["name"]}')
        elif args.action == 'choose':
            import ui
            current = active()
            entries = [(name, name, ('Activo' if name == current else palette(name)['name'])) for name in names()]
            chosen = ui.select(entries, 'Retro Terminal / Temas', navigation_sound=False)
            if chosen:
                print(chosen)
        elif args.action == 'preview':
            preview(args.name)
        elif args.action == 'validate':
            palette(args.name); print('Paleta válida')
        elif args.action == 'create':
            save(args.name, {**palette('dark'), 'name': args.name})
        elif args.action == 'duplicate':
            save(args.name, {**palette(args.source), 'name': args.name})
        elif args.action == 'set':
            if args.name in CHOICES or args.color not in builder.COLORS:
                raise ValueError('Tema o campo no editable')
            data = palette(args.name)
            data[args.color] = args.value
            save(args.name, data, replace=True)
        elif args.action == 'export':
            data = palette(args.name)
            target = Path(args.file)
            descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            with os.fdopen(descriptor, 'w', encoding='utf-8') as stream:
                stream.write(builder.palette_toml(data))
        elif args.action == 'import':
            save(args.name, import_palette(args.source))
        elif args.action == 'reset':
            if args.name in CHOICES:
                raise ValueError('Los temas originales ya son inmutables')
            if active() == args.name:
                select('dark')
            directory = path(args.name)
            palette(args.name)
            shutil.rmtree(directory)
        else:
            parser.print_help(); return
    except KeyboardInterrupt:
        return 130
    except (ValueError, OSError, UnicodeError, tomllib.TOMLDecodeError) as exc:
        import ui
        ui.play_event('error')
        parser.exit(2, f'Error: {exc}\n')


def main():
    action = sys.argv[1] if len(sys.argv) > 1 else ''
    if action in ('create', 'duplicate', 'set', 'import', 'reset'):
        try:
            with lifecycle_lock.hold():
                return _main()
        except (ValueError, OSError) as exc:
            raise SystemExit(f'Error: {exc}') from exc
    return _main()


if __name__ == '__main__':
    sys.exit(main())
