#!/usr/bin/env python3
"""Select a productivity profile independently of visual themes."""
import sys
import preferences

PROFILES = {
    'developer': 'Git, Docker, Node.js y Python',
    'minimal': 'Prompt y herramientas esenciales',
    'system': 'Administración y monitorización',
    'classic': 'Estética UNIX tradicional',
}


def main():
    args = sys.argv[1:]
    if args == ['list']:
        current = preferences.read('profile', 'developer')
        for name, description in PROFILES.items():
            print(f'{"*" if current == name else " "} {name:<10} {description}')
    elif args == ['show'] or not args:
        print(preferences.read('profile', 'developer'))
    elif len(args) == 1 and args[0] in PROFILES:
        preferences.write('profile', args[0]); print(f'Perfil activo: {args[0]}')
    else:
        raise SystemExit('Uso: retro-profile [list|show|developer|minimal|system|classic]')


if __name__ == '__main__':
    main()
