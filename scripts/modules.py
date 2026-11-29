#!/usr/bin/env python3
"""Opt-in local productivity tools; never initialize or sync them at shell startup."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import os

import preferences

# module: executable, Debian 13 package, Arch package, profile, description
MODULES = {
    'atuin': ('atuin', 'atuin', 'atuin', 'developer', 'Búsqueda local de historial bajo demanda'),
    'delta': ('delta', 'git-delta', 'git-delta', 'developer', 'Diff de Git con colores del tema'),
    'lazydocker': ('lazydocker', None, 'lazydocker', 'developer', 'Interfaz Docker'),
    'tldr': ('tldr', 'tealdeer', 'tealdeer', 'minimal', 'Ejemplos breves de comandos'),
    'dust': ('dust', 'du-dust', 'dust', 'system', 'Uso de disco por directorio'),
    'duf': ('duf', 'duf', 'duf', 'system', 'Espacio en sistemas de archivos'),
    'procs': ('procs', 'procs', 'procs', 'system', 'Procesos con filtros'),
    'jq': ('jq', 'jq', 'jq', 'developer', 'Consulta de JSON'),
    'yq': ('yq', 'yq', 'yq', 'developer', 'Consulta de YAML'),
    'hyperfine': ('hyperfine', 'hyperfine', 'hyperfine', 'developer', 'Mediciones repetibles'),
    'tmux': ('tmux', 'tmux', 'tmux', 'workspace', 'Sesiones Retro Workspace bajo demanda'),
}
ROOT = Path(__file__).resolve().parent.parent


def known(name):
    if name not in MODULES:
        raise ValueError(f'Módulo desconocido: {name}. Usa retro-module list')
    return MODULES[name]


def enabled(name):
    known(name)
    return preferences.read(f'module_{name}', 'off') == 'on'


def available(name):
    return shutil.which(known(name)[0]) is not None


def manager():
    if Path('/etc/debian_version').is_file() and shutil.which('apt-cache'):
        return 'apt'
    if Path('/etc/arch-release').is_file() and shutil.which('pacman'):
        return 'pacman'
    raise ValueError('No se detectó APT ni Pacman')


def package(name):
    spec = known(name)
    return spec[1] if manager() == 'apt' else spec[2]


def candidate(name):
    pkg = package(name)
    if pkg is None:
        return None
    env = {**os.environ, 'LC_ALL': 'C'}
    if manager() == 'apt':
        result = subprocess.run(['apt-cache', 'policy', pkg], capture_output=True, text=True, check=True, env=env)
        return next((line.split(':', 1)[1].strip() for line in result.stdout.splitlines()
                     if line.strip().startswith('Candidate:') and line.split(':', 1)[1].strip() != '(none)'), None)
    result = subprocess.run(['pacman', '-Si', pkg], capture_output=True, text=True, check=False, env=env)
    if result.returncode:
        return None
    return next((line.split(':', 1)[1].strip() for line in result.stdout.splitlines()
                 if line.startswith('Version')), None)


def status(name):
    exe, _, _, profile, description = known(name)
    state = 'activo' if enabled(name) else 'inactivo'
    presence = 'instalado' if available(name) else 'ausente'
    return f'{name:<11} {state:<8} {presence:<9} {profile:<9} {description}'


def activate(name):
    if not available(name):
        raise ValueError(f'{name} no está instalado. Consulta retro-module deps {name}')
    preferences.write(f'module_{name}', 'on')
    print(f'Módulo habilitado: {name}. No se activó sincronización ni historial automático.')


def deactivate(name):
    known(name)
    preferences.write(f'module_{name}', 'off')
    print(f'Módulo deshabilitado: {name}')


def install(name, yes):
    if available(name):
        print(f'{name} ya está instalado'); return
    pkg = package(name)
    if pkg is None:
        raise ValueError(f'{name} no está disponible en el gestor local; no se instalará mediante scripts remotos')
    version = candidate(name)
    if version is None:
        raise ValueError(f'{pkg} no está disponible en el gestor local')
    if not yes:
        raise ValueError(f'Instalación no autorizada. Revisa {pkg} {version} y usa retro-module install {name} --yes')
    if not shutil.which('sudo'):
        raise ValueError('sudo no está disponible')
    cmd = ['sudo', 'apt-get', 'install', '--', pkg] if manager() == 'apt' else ['sudo', 'pacman', '-S', '--needed', '--', pkg]
    subprocess.run(cmd, check=True)
    print(f'Instalado: {name}. Usa retro-module enable {name} para habilitarlo.')


def run(name, args):
    if not enabled(name):
        raise ValueError(f'{name} está deshabilitado. Usa retro-module enable {name}')
    if not available(name):
        raise ValueError(f'{name} ya no está instalado')
    if name == 'atuin':
        if args and args[0] in ('login', 'register', 'sync', 'import', 'init', 'setup'):
            raise ValueError('Atuin se ofrece solo como búsqueda local; no se inicia sincronización ni se modifica Fish')
        command = ['atuin', 'search', *args]
    elif name == 'delta':
        import theme
        palette = theme.palette(theme.active() or 'dark')
        with subprocess.Popen(['git', 'diff', '--color=always', *args], stdout=subprocess.PIPE) as diff:
            result = subprocess.run(['delta', '--minus-style', f'normal {palette["red"]}',
                                     '--plus-style', f'normal {palette["green"]}'],
                                    stdin=diff.stdout, check=False)
            diff.stdout.close()
            diff.wait()
        return diff.returncode or result.returncode
    elif name == 'tmux':
        command = [sys.executable, str(ROOT / 'scripts/workspace.py'), *args]
    else:
        command = [known(name)[0], *args]
    return subprocess.run(command, check=False).returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('list', 'status', 'deps', 'enable', 'disable', 'install', 'run'))
    parser.add_argument('name', nargs='?')
    parser.add_argument('arguments', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    try:
        if args.action == 'list':
            for name in MODULES:
                print(status(name))
        else:
            if not args.name:
                raise ValueError('Indica un módulo; usa retro-module list')
            known(args.name)
            if args.action not in ('install', 'run') and args.arguments:
                raise ValueError('Argumentos inesperados para esta acción')
            if args.action == 'status':
                print(status(args.name))
            elif args.action == 'deps':
                pkg = package(args.name)
                print(f'{args.name}: ejecutable {known(args.name)[0]}, paquete {pkg or "no disponible"}, versión local {candidate(args.name) or "no disponible"}')
            elif args.action == 'enable':
                activate(args.name)
            elif args.action == 'disable':
                deactivate(args.name)
            elif args.action == 'install':
                if args.arguments not in ([], ['--yes']):
                    raise ValueError('Uso: retro-module install NOMBRE [--yes]')
                install(args.name, args.arguments == ['--yes'])
            else:
                return run(args.name, args.arguments)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f'Error: {exc}\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
