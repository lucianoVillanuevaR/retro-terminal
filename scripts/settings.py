#!/usr/bin/env python3
"""Interactive, terminal-only Retro Terminal settings."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

import preferences
import ui
import lifecycle_lock

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
EMULATORS = {'none': '', 'kitty': 'kitty', 'konsole': 'konsole', 'alacritty': 'alacritty',
             'ghostty': 'ghostty', 'wezterm': 'wezterm', 'xfce': 'xfce4-terminal'}
FONT_SUPPORT = {'kitty', 'konsole', 'alacritty', 'ghostty', 'wezterm', 'xfce'}
OPACITY_SUPPORT = {'kitty', 'konsole', 'alacritty', 'ghostty', 'wezterm'}
MENU = (
    ('1', 'Cambiar tema', 'Elegir paleta activa'),
    ('2', 'Ajustar opacidad', 'Solo emuladores compatibles'),
    ('3', 'Cambiar tipografía', 'Familia de fuente'),
    ('4', 'Ajustar tamaño de fuente', 'Puntos de fuente'),
    ('5', 'Personalizar prompt', 'Estándar o compacto'),
    ('6', 'Herramientas opcionales', 'Consultar o instalar bajo demanda'),
    ('7', 'Seleccionar emulador', 'Aplicar integración visual'),
    ('8', 'Actualizar proyecto', 'Consultar antes de aplicar'),
    ('9', 'Ejecutar diagnósticos', 'Solo lectura'),
    ('10', 'Crear respaldo', 'Guardar estado XDG'),
    ('11', 'Restaurar respaldo', 'Recuperar estado guardado'),
    ('12', 'Perfil de productividad', 'Cambiar abreviaciones'),
    ('13', 'Temas personales', 'Crear, editar o importar'),
    ('14', 'Exportar preferencias', 'Crear archivo portable'),
    ('15', 'Importar preferencias', 'Validar y aplicar archivo'),
    ('16', 'Módulos opcionales', 'Consultar y habilitar integraciones'),
    ('17', 'Retro Experience', 'Animación, sonido y notificaciones'),
    ('18', 'Terminal predeterminada', 'Elegir un emulador compatible con el escritorio'),
    ('19', 'Retro Workspace', 'Sesiones Tmux bajo demanda'),
    ('20', 'Marcadores', 'Directorios frecuentes'),
    ('21', 'Búsqueda', 'Archivos y contenido local'),
    ('22', 'Portapapeles', 'Detectar backend local'),
    ('23', 'Vista previa de tema', 'Temas oficiales o personales sin aplicar'),
    ('24', 'Vista previa de prompt', 'Formato estándar o compacto'),
    ('25', 'Restaurar apariencia', 'Valores visuales predeterminados'),
    ('26', 'Forma del cursor', 'Kitty: block, beam o underline'),
)
CATEGORIES = (
    ('appearance', '01. Apariencia', ('1', '2', '3', '4', '13', '23', '25', '26')),
    ('prompt', '02. Prompt', ('5', '24')),
    ('experience', '03. Experiencia audiovisual', ('17',)),
    ('terminal', '04. Integración con terminales', ('7', '18')),
    ('productivity', '05. Productividad', ('6', '12', '16', '19', '20', '21', '22')),
    ('system', '06. Sistema', ('8', '9')),
    ('data', '07. Respaldos y datos', ('10', '11', '14', '15')),
)
EXPERIENCE_OPTIONS = (
    ('experience', 'Inicio audiovisual', 'on/off'),
    ('experience_mode', 'Modo de inicio', 'always/smart/minimal/off'),
    ('animation', 'Animación', 'core/orbit/off'),
    ('animation_speed', 'Velocidad', 'fast/normal/cinematic'),
    ('animation_duration', 'Duración', '200-5000 ms'),
    ('banner', 'Bienvenida', 'retro/sevasto/minimal/off'),
    ('sound', 'Sonidos', 'on/off'),
    ('sound_volume', 'Volumen', '0-100'),
    ('notify', 'Avisos de tareas largas', 'on/off'),
    ('notify_threshold', 'Umbral de aviso', '5-3600 segundos'),
    *((f'sound_{event}', f'Sonido: {event}', 'on/off') for event in
      ('startup', 'navigation', 'confirm', 'error', 'complete', 'theme')),
)
EXPERIENCE_KEYS = {key for key, _, _ in EXPERIENCE_OPTIONS}


def run(*args):
    result = subprocess.run([str(arg) for arg in args], check=False,
                            pass_fds=lifecycle_lock.child_fds())
    if result.returncode == 130:
        raise KeyboardInterrupt
    result.check_returncode()


def active_emulator():
    return preferences.read('emulator', 'none')


def set_value(key, value, replace=False):
    with lifecycle_lock.hold():
        return _set_value(key, value, replace)


def _set_value(key, value, replace=False):
    emulator = active_emulator()
    if key == 'theme':
        run(sys.executable, SCRIPTS / 'theme.py', value)
    elif key == 'emulator':
        if value not in EMULATORS:
            raise ValueError('Emulador inválido')
        mode = preferences.read('mode', 'minimal')
        args = ['--config-only'] + (['--minimal'] if mode == 'minimal' else [])
        if replace:
            args.append('--replace')
        run(ROOT / 'install.sh', *args, '--emulator', value)
    elif key == 'default-terminal':
        if value not in EMULATORS or value == 'none':
            raise ValueError('Terminal predeterminada inválida')
        run(ROOT / 'install.sh', '--set-default-terminal', value)
    elif key == 'prompt':
        preferences.write('prompt', value)
    elif key == 'profile':
        run(sys.executable, SCRIPTS / 'profile.py', value)
    elif key in ('font', 'font-size', 'opacity', 'cursor-shape'):
        if key == 'cursor-shape' and emulator != 'kitty':
            raise ValueError(f'Forma del cursor disponible solo en Kitty; integración actual: {emulator}')
        if key == 'opacity' and emulator not in OPACITY_SUPPORT:
            raise ValueError(f'Opacidad no disponible en la integración {emulator}')
        if key in ('font', 'font-size') and emulator not in FONT_SUPPORT:
            raise ValueError(f'Fuente no disponible en la integración {emulator}')
        preferences.write({'font-size': 'font_size', 'cursor-shape': 'cursor_shape'}.get(key, key), value)
        preferences.render_existing()
    elif key in EXPERIENCE_KEYS:
        preferences.write(key, value)
        if key == 'animation_speed':
            preferences.write('animation_duration', str({'fast': 800, 'normal': 1400,
                                                         'cinematic': 2600}[value]))
    else:
        raise ValueError('Ajuste desconocido')
    print(f'Ajuste aplicado: {key} = {value}')
    if key != 'theme':
        ui.play_event('confirm')


def show():
    current = preferences.CONFIG_HOME / 'retro-terminal/current'
    theme = current.resolve().name.removeprefix('retro-') if current.is_symlink() and current.exists() else 'sin instalar'
    emulator = active_emulator()
    print(f'Tema: {theme}\nEmulador: {emulator}\nPrompt: {preferences.read("prompt", "standard")}\nPerfil: {preferences.read("profile", "developer")}')
    print(f'Opacidad: {preferences.read("opacity", "predeterminada")}')
    print(f'Tipografía: {preferences.read("font", "predeterminada")}')
    print(f'Tamaño: {preferences.read("font_size", "predeterminado")}')
    print(f'Cursor: {preferences.read("cursor_shape", "predeterminado")}')
    print(f'Experiencia: {preferences.read("experience", "off")}; modo: {preferences.read("experience_mode", "always")}; sonido: {preferences.read("sound", "off")}; avisos: {preferences.read("notify", "off")}')
    print(f'Capacidades: fuente={"sí" if emulator in FONT_SUPPORT else "no"}, opacidad={"sí" if emulator in OPACITY_SUPPORT else "no"}, cursor={"sí" if emulator == "kitty" else "no"}')
    import workspace_store
    print(f'Marcadores: {len(workspace_store.load_marks()["marks"])}; espacios: {len(workspace_store.load_workspaces()["workspaces"])}')


def choose(selected_category=None, selected_option=None):
    catalog = {entry[0]: entry for entry in MENU}
    while True:
        category = ui.select([(key, label, f'{len(options)} opción' + ('es' if len(options) != 1 else ''))
                              for key, label, options in CATEGORIES],
                             'Retro Settings / Categorías', stream=sys.stdout,
                             selected_key=selected_category, escape='salir')
        if category is None:
            return None, selected_category
        _, label, options = next(row for row in CATEGORIES if row[0] == category)
        entries = []
        for key in options:
            _, title, description = catalog[key]
            preference = {'1': 'theme', '2': 'opacity', '3': 'font', '4': 'font_size',
                          '5': 'prompt', '7': 'emulator', '12': 'profile', '26': 'cursor_shape'}.get(key)
            state = f'Actual: {preferences.read(preference, "predeterminado")}' if preference else description
            entries.append((key, title, state))
        selected = ui.select(entries, f'Retro Settings / {label}', stream=sys.stdout,
                             selected_key=selected_option if category == selected_category else None)
        if selected is not None:
            return selected, category
        selected_category = category


def confirm(message):
    accepted = input(f'{message} [s/N]: ').strip().casefold() == 's'
    return accepted


def menu():
    selected_category = None
    selected_option = None
    while True:
        try:
            choice, selected_category = choose(selected_category, selected_option)
            if choice is None:
                return
            selected_option = choice
            if choice == '1':
                run(sys.executable, SCRIPTS / 'theme.py', 'list')
                value = input('Tema (Enter para cancelar): ').strip()
                if value and confirm(f'Aplicar tema {value}?'):
                    set_value('theme', value)
            elif choice == '2':
                value = input('Opacidad [0.50-1.0, Enter para cancelar]: ').strip()
                if value and confirm(f'Aplicar opacidad {value}?'):
                    set_value('opacity', value)
            elif choice == '3':
                value = input('Familia tipográfica (Enter para cancelar): ').strip()
                if value and confirm(f'Aplicar fuente {value}?'):
                    set_value('font', value)
            elif choice == '4':
                value = input('Tamaño [6-32, Enter para cancelar]: ').strip()
                if value and confirm(f'Aplicar tamaño {value}?'):
                    set_value('font-size', value)
            elif choice == '5':
                value = input('Prompt [standard/compact, Enter para cancelar]: ').strip()
                if value and confirm(f'Aplicar prompt {value}?'):
                    set_value('prompt', value)
            elif choice == '6':
                run(SCRIPTS / 'optional-tools.sh', 'list')
                name = input('Instalar herramienta opcional (Enter para volver): ').strip()
                if name and confirm(f'Instalar {name} con el gestor local y sudo?'):
                    run(SCRIPTS / 'optional-tools.sh', 'install', name)
            elif choice == '7':
                for name, command in EMULATORS.items():
                    print(f'{name}: {"instalado" if command and shutil.which(command) else "sin emulador" if name == "none" else "no instalado"}')
                value = input('Emulador (Enter para cancelar): ').strip()
                if value and confirm(f'Aplicar integración {value}?'):
                    set_value('emulator', value)
            elif choice == '8':
                run(SCRIPTS / 'update.sh', '--check')
                if confirm('Aplicar actualización fast-forward con respaldo?'):
                    run(SCRIPTS / 'update.sh', '--apply')
            elif choice == '9':
                run(SCRIPTS / 'doctor.sh')
            elif choice == '10':
                run(sys.executable, SCRIPTS / 'snapshot.py', 'create')
            elif choice == '11':
                run(sys.executable, SCRIPTS / 'snapshot.py', 'list')
                identifier = input('Identificador del respaldo (Enter para volver): ').strip()
                if identifier and confirm(f'Restaurar {identifier} después de crear un respaldo?'):
                    run(sys.executable, SCRIPTS / 'snapshot.py', 'restore', identifier)
            elif choice == '12':
                run(sys.executable, SCRIPTS / 'profile.py', 'list')
                value = input('Perfil [developer/minimal/system/classic, Enter para cancelar]: ').strip()
                if value and confirm(f'Aplicar perfil {value}?'):
                    set_value('profile', value)
            elif choice == '13':
                run(sys.executable, SCRIPTS / 'theme.py', 'list')
                action = input('Acción [create/duplicate/set/preview/validate/import/export/reset]: ').strip()
                fields = {'create': ('Nombre',), 'duplicate': ('Nombre', 'Origen'),
                          'set': ('Nombre', 'Color', 'Valor'), 'preview': ('Nombre',),
                          'validate': ('Nombre',), 'import': ('Nombre', 'Archivo'),
                          'export': ('Nombre', 'Archivo'), 'reset': ('Nombre',)}
                if action in fields:
                    values = [input(f'{label} (Enter para cancelar): ').strip() for label in fields[action]]
                    if all(values) and (action in ('preview', 'validate', 'export') or
                                        confirm(f'Aplicar {action} al tema {values[0]}?')):
                        run(sys.executable, SCRIPTS / 'theme.py', action, *values)
            elif choice == '14':
                value = input('Archivo de destino (Enter para cancelar): ').strip()
                if value:
                    run(sys.executable, SCRIPTS / 'portable.py', 'export', value)
            elif choice == '15':
                value = input('Archivo de origen (Enter para cancelar): ').strip()
                if value and confirm(f'Importar preferencias desde {value} después de crear un respaldo?'):
                    run(sys.executable, SCRIPTS / 'portable.py', 'import', value)
            elif choice == '16':
                run(sys.executable, SCRIPTS / 'modules.py', 'list')
                action = input('Acción [status/deps/enable/disable/install, Enter para volver]: ').strip()
                if action in ('status', 'deps', 'enable', 'disable', 'install'):
                    name = input('Módulo: ').strip()
                    if action == 'install':
                        run(sys.executable, SCRIPTS / 'modules.py', 'deps', name)
                        if not confirm('Instalar con el gestor local y sudo?'):
                            continue
                        run(sys.executable, SCRIPTS / 'modules.py', 'install', name, '--yes')
                    elif action in ('enable', 'disable') and confirm(f'Aplicar {action} al módulo {name}?'):
                        run(sys.executable, SCRIPTS / 'modules.py', action, name)
                    elif action in ('status', 'deps'):
                        run(sys.executable, SCRIPTS / 'modules.py', action, name)
            elif choice == '17':
                run(sys.executable, SCRIPTS / 'experience.py', 'experience', 'gallery')
            elif choice == '18':
                value = input('Terminal predeterminada [kitty/konsole/xfce/alacritty/ghostty/wezterm, Enter para cancelar]: ').strip()
                if value and confirm(f'Establecer {value} como terminal predeterminada?'):
                    set_value('default-terminal', value)
            elif choice == '19':
                run(sys.executable, SCRIPTS / 'workspace.py')
            elif choice == '20':
                run(sys.executable, SCRIPTS / 'marks.py', 'list')
            elif choice == '21':
                run(sys.executable, SCRIPTS / 'search.py', 'files')
            elif choice == '22':
                run(sys.executable, SCRIPTS / 'clipboard.py', 'status')
            elif choice == '23':
                run(sys.executable, SCRIPTS / 'theme.py', 'list')
                value = input('Tema para previsualizar (Enter cancela): ').strip()
                if value:
                    run(sys.executable, SCRIPTS / 'theme.py', 'preview', value)
            elif choice == '24':
                value = ui.select([('standard', 'Estándar', 'Dos líneas y módulos condicionales'),
                                   ('compact', 'Compacto', 'Formato reducido')], 'Prompt')
                if value:
                    config = preferences.CONFIG_HOME / 'retro-terminal/current' / ('starship-compact.toml' if value == 'compact' else 'starship.toml')
                    if not shutil.which('starship') or not config.is_file():
                        print('Starship o el tema activo no están disponibles para la vista previa')
                    else:
                        result = subprocess.run(['starship', 'prompt'], env={**os.environ, 'STARSHIP_CONFIG': str(config)},
                                                capture_output=True, text=True, check=True)
                        print(result.stdout, end='')
            elif choice == '25':
                if confirm('Restaurar fuente, tamaño, opacidad y prompt?'):
                    with lifecycle_lock.hold():
                        for key in ('font', 'font_size', 'opacity', 'prompt', 'cursor_shape'):
                            preferences.delete(key)
                        preferences.render_existing()
                    print('Apariencia predeterminada restaurada')
                    ui.play_event('confirm')
            elif choice == '26':
                if active_emulator() != 'kitty':
                    print(f'Forma del cursor no disponible en {active_emulator()}; esta integración solo superpone opciones verificadas')
                    continue
                value = ui.select([(shape, shape, 'Forma de cursor Kitty') for shape in ('block', 'beam', 'underline')], 'Forma del cursor')
                if value and confirm(f'Aplicar cursor {value}?'):
                    set_value('cursor-shape', value)
            else:
                print('Opción inválida')
        except (ValueError, subprocess.CalledProcessError, EOFError) as exc:
            if isinstance(exc, EOFError):
                print(file=sys.stderr)
                return
            print(f'Error: {exc}', file=sys.stderr)
            ui.play_event('error')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--show', action='store_true')
    parser.add_argument('--set', nargs=2, metavar=('AJUSTE', 'VALOR'))
    parser.add_argument('--replace', action='store_true', help='Respaldar un perfil gestionado modificado al elegir emulador')
    parser.add_argument('--optional', nargs='+', metavar='ACCIÓN')
    parser.add_argument('--theme', nargs='+', metavar='ARGUMENTO')
    parser.add_argument('--module', nargs='+', metavar='ARGUMENTO')
    parser.add_argument('--workspace', nargs='+', metavar='ARGUMENTO')
    parser.add_argument('--marks', nargs='+', metavar='ARGUMENTO')
    parser.add_argument('--search', nargs='+', metavar='ARGUMENTO')
    parser.add_argument('--clipboard', nargs='+', metavar='ARGUMENTO')
    args = parser.parse_args()
    try:
        preferences.check_schema()
        if args.show:
            show()
        elif args.set:
            set_value(*args.set, replace=args.replace)
        elif args.optional:
            run(SCRIPTS / 'optional-tools.sh', *args.optional)
        elif args.theme:
            run(sys.executable, SCRIPTS / 'theme.py', *args.theme)
        elif args.module:
            run(sys.executable, SCRIPTS / 'modules.py', *args.module)
        elif args.workspace:
            run(sys.executable, SCRIPTS / 'workspace.py', *args.workspace)
        elif args.marks:
            run(sys.executable, SCRIPTS / 'marks.py', *args.marks)
        elif args.search:
            run(sys.executable, SCRIPTS / 'search.py', *args.search)
        elif args.clipboard:
            run(sys.executable, SCRIPTS / 'clipboard.py', *args.clipboard)
        else:
            menu()
    except KeyboardInterrupt:
        print(file=sys.stderr)
        return 130
    except (ValueError, subprocess.CalledProcessError) as exc:
        ui.play_event('error')
        parser.exit(2, f'Error: {exc}\n')


if __name__ == '__main__':
    sys.exit(main())
