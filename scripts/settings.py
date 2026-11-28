#!/usr/bin/env python3
"""Interactive, terminal-only Retro Terminal settings."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

import preferences

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
EMULATORS = {'none': '', 'kitty': 'kitty', 'konsole': 'konsole', 'alacritty': 'alacritty',
             'ghostty': 'ghostty', 'wezterm': 'wezterm', 'xfce': 'xfce4-terminal'}
FONT_SUPPORT = {'kitty', 'konsole', 'alacritty', 'ghostty', 'wezterm', 'xfce'}
OPACITY_SUPPORT = {'kitty', 'konsole', 'alacritty', 'ghostty', 'wezterm'}
MENU = (
    ('1', 'Cambiar tema'), ('2', 'Ajustar opacidad'), ('3', 'Cambiar tipografía'),
    ('4', 'Ajustar tamaño de fuente'), ('5', 'Personalizar prompt'),
    ('6', 'Herramientas opcionales'), ('7', 'Seleccionar emulador'),
    ('8', 'Actualizar proyecto'), ('9', 'Ejecutar diagnósticos'),
    ('10', 'Crear respaldo'), ('11', 'Restaurar respaldo'),
    ('12', 'Perfil de productividad'), ('13', 'Temas personales'),
    ('14', 'Exportar preferencias'), ('15', 'Importar preferencias'),
    ('16', 'Módulos opcionales'), ('0', 'Salir'),
)


def run(*args):
    subprocess.run([str(arg) for arg in args], check=True)


def active_emulator():
    return preferences.read('emulator', 'none')


def set_value(key, value):
    emulator = active_emulator()
    if key == 'theme':
        run(sys.executable, SCRIPTS / 'theme.py', value)
    elif key == 'emulator':
        if value not in EMULATORS:
            raise ValueError('Emulador inválido')
        mode = preferences.read('mode', 'minimal')
        args = ['--config-only'] + (['--minimal'] if mode == 'minimal' else [])
        run(ROOT / 'install.sh', *args, '--emulator', value)
    elif key == 'prompt':
        preferences.write('prompt', value)
    elif key == 'profile':
        run(sys.executable, SCRIPTS / 'profile.py', value)
    elif key in ('font', 'font-size', 'opacity'):
        if key == 'opacity' and emulator not in OPACITY_SUPPORT:
            raise ValueError(f'Opacidad no disponible en la integración {emulator}')
        if key in ('font', 'font-size') and emulator not in FONT_SUPPORT:
            raise ValueError(f'Fuente no disponible en la integración {emulator}')
        preferences.write('font_size' if key == 'font-size' else key, value)
        preferences.render_existing()
    else:
        raise ValueError('Ajuste desconocido')
    print(f'Ajuste aplicado: {key} = {value}')


def show():
    current = preferences.CONFIG_HOME / 'retro-terminal/current'
    theme = current.resolve().name.removeprefix('retro-') if current.is_symlink() and current.exists() else 'sin instalar'
    emulator = active_emulator()
    print(f'Tema: {theme}\nEmulador: {emulator}\nPrompt: {preferences.read("prompt", "standard")}\nPerfil: {preferences.read("profile", "developer")}')
    print(f'Opacidad: {preferences.read("opacity", "predeterminada")}')
    print(f'Tipografía: {preferences.read("font", "predeterminada")}')
    print(f'Tamaño: {preferences.read("font_size", "predeterminado")}')
    print(f'Capacidades: fuente={"sí" if emulator in FONT_SUPPORT else "no"}, opacidad={"sí" if emulator in OPACITY_SUPPORT else "no"}')


def choose():
    if sys.stdin.isatty() and shutil.which('fzf'):
        choices = '\n'.join(f'{number} {label}' for number, label in MENU) + '\n'
        result = subprocess.run(['fzf', '--height=80%', '--reverse', '--border', '--prompt=Retro settings > '],
                                input=choices, text=True, capture_output=True, check=False)
        return result.stdout.split(' ', 1)[0] if result.returncode == 0 else '0'
    for number, label in MENU:
        print(f'{number:>2} {label}')
    return input('Opción: ').strip()


def menu():
    while True:
        try:
            choice = choose()
            if choice == '0':
                return
            if choice == '1':
                set_value('theme', input('Tema [dark/amber/forest/midnight]: ').strip())
            elif choice == '2':
                set_value('opacity', input('Opacidad [0.50-1.0]: ').strip())
            elif choice == '3':
                set_value('font', input('Familia tipográfica: ').strip())
            elif choice == '4':
                set_value('font-size', input('Tamaño [6-32]: ').strip())
            elif choice == '5':
                set_value('prompt', input('Prompt [standard/compact]: ').strip())
            elif choice == '6':
                run(SCRIPTS / 'optional-tools.sh', 'list')
                name = input('Instalar herramienta opcional (Enter para volver): ').strip()
                if name and input(f'Instalar {name} con el gestor local y sudo? [s/N]: ').strip().lower() == 's':
                    run(SCRIPTS / 'optional-tools.sh', 'install', name)
            elif choice == '7':
                for name, command in EMULATORS.items():
                    print(f'{name}: {"instalado" if command and shutil.which(command) else "sin emulador" if name == "none" else "no instalado"}')
                set_value('emulator', input('Emulador: ').strip())
            elif choice == '8':
                run(SCRIPTS / 'update.sh', '--check')
                if input('Aplicar actualización fast-forward? [s/N]: ').strip().lower() == 's':
                    run(SCRIPTS / 'update.sh', '--apply')
            elif choice == '9':
                run(SCRIPTS / 'doctor.sh')
            elif choice == '10':
                run(sys.executable, SCRIPTS / 'snapshot.py', 'create')
            elif choice == '11':
                run(sys.executable, SCRIPTS / 'snapshot.py', 'list')
                identifier = input('Identificador del respaldo (Enter para volver): ').strip()
                if identifier:
                    run(sys.executable, SCRIPTS / 'snapshot.py', 'restore', identifier)
            elif choice == '12':
                run(sys.executable, SCRIPTS / 'profile.py', 'list')
                set_value('profile', input('Perfil [developer/minimal/system/classic]: ').strip())
            elif choice == '13':
                run(sys.executable, SCRIPTS / 'theme.py', 'list')
                action = input('Acción [create/duplicate/set/preview/validate/import/export/reset]: ').strip()
                fields = {'create': ('Nombre',), 'duplicate': ('Nombre', 'Origen'),
                          'set': ('Nombre', 'Color', 'Valor'), 'preview': ('Nombre',),
                          'validate': ('Nombre',), 'import': ('Nombre', 'Archivo'),
                          'export': ('Nombre', 'Archivo'), 'reset': ('Nombre',)}
                if action in fields:
                    run(sys.executable, SCRIPTS / 'theme.py', action,
                        *(input(f'{label}: ').strip() for label in fields[action]))
            elif choice == '14':
                run(sys.executable, SCRIPTS / 'portable.py', 'export', input('Archivo de destino: ').strip())
            elif choice == '15':
                run(sys.executable, SCRIPTS / 'portable.py', 'import', input('Archivo de origen: ').strip())
            elif choice == '16':
                run(sys.executable, SCRIPTS / 'modules.py', 'list')
                action = input('Acción [status/deps/enable/disable/install, Enter para volver]: ').strip()
                if action in ('status', 'deps', 'enable', 'disable', 'install'):
                    name = input('Módulo: ').strip()
                    if action == 'install':
                        run(sys.executable, SCRIPTS / 'modules.py', 'deps', name)
                        if input('Instalar con el gestor local y sudo? [s/N]: ').strip().lower() != 's':
                            continue
                        run(sys.executable, SCRIPTS / 'modules.py', 'install', name, '--yes')
                    else:
                        run(sys.executable, SCRIPTS / 'modules.py', action, name)
            else:
                print('Opción inválida')
        except (ValueError, subprocess.CalledProcessError, EOFError) as exc:
            print(f'Error: {exc}', file=sys.stderr)
            if isinstance(exc, EOFError):
                return


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--show', action='store_true')
    parser.add_argument('--set', nargs=2, metavar=('AJUSTE', 'VALOR'))
    parser.add_argument('--optional', nargs='+', metavar='ACCIÓN')
    parser.add_argument('--theme', nargs='+', metavar='ARGUMENTO')
    parser.add_argument('--module', nargs='+', metavar='ARGUMENTO')
    args = parser.parse_args()
    try:
        if args.show:
            show()
        elif args.set:
            set_value(*args.set)
        elif args.optional:
            run(SCRIPTS / 'optional-tools.sh', *args.optional)
        elif args.theme:
            run(sys.executable, SCRIPTS / 'theme.py', *args.theme)
        elif args.module:
            run(sys.executable, SCRIPTS / 'modules.py', *args.module)
        else:
            menu()
    except (ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f'Error: {exc}\n')


if __name__ == '__main__':
    main()
