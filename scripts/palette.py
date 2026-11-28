#!/usr/bin/env python3
"""Searchable command catalog for the Fish retro entry point."""
import argparse
import os
import shutil
import subprocess
import sys

import modules
import preferences

COMMANDS = (
    ('settings', 'Preferencias', 'Tema, emulador, fuente y prompt'),
    ('theme', 'Temas', 'Elegir, crear, previsualizar e importar paletas'),
    ('profile', 'Perfiles', 'Developer, minimal, system y classic'),
    ('module', 'Módulos', 'Herramientas opcionales y dependencias'),
    ('info', 'Información', 'Versión y herramientas disponibles'),
    ('doctor', 'Diagnóstico', 'Comprobar enlaces, fuente y dependencias'),
    ('backup', 'Respaldo', 'Guardar estado XDG'),
    ('restore', 'Restauración', 'Recuperar un respaldo validado'),
    ('export', 'Exportar', 'Compartir preferencias portables'),
    ('import', 'Importar', 'Aplicar preferencias portables validadas'),
    ('update', 'Actualizar', 'Consultar y aplicar fast-forward seguro'),
    ('benchmark', 'Rendimiento', 'Medir inicio y prompt'),
    ('help', 'Ayuda', 'Atajos y comandos'),
)


def entries():
    result = list(COMMANDS)
    profile = preferences.read('profile', 'developer')
    enabled = [(name, target, description) for name, (_, _, _, target, description) in modules.MODULES.items()
               if modules.enabled(name) and modules.available(name)]
    for name, target, description in sorted(enabled, key=lambda item: (item[1] not in (profile, 'minimal'), item[0])):
        result.append((name, f'Herramienta: {name}', description))
    return result


def search(term):
    term = term.casefold()
    return [item for item in entries() if term in ' '.join(item).casefold()]


def display(items, stream):
    for index, (key, title, description) in enumerate(items, 1):
        print(f'{index:>2}. {key:<12} {title} — {description}', file=stream)


def choose(items):
    if not items:
        raise ValueError('No hay comandos que coincidan con la búsqueda')
    if sys.stdin.isatty() and shutil.which('fzf'):
        lines = '\n'.join(f'{key}\t{title} — {description}' for key, title, description in items) + '\n'
        result = subprocess.run(['fzf', '--height=80%', '--reverse', '--border', '--delimiter=\t',
                                 '--with-nth=2', '--prompt=Retro > '], input=lines, text=True,
                                capture_output=True, check=False)
        return result.stdout.split('\t', 1)[0] if result.returncode == 0 else None
    current = items
    while True:
        display(current, sys.stderr)
        print('Número, /texto para buscar, 0 para salir: ', end='', file=sys.stderr, flush=True)
        answer = sys.stdin.readline().strip()
        if answer in ('', '0'):
            return None
        if answer.startswith('/'):
            current = search(answer[1:])
            if not current:
                print('Sin coincidencias; se muestra el catálogo completo.', file=sys.stderr)
                current = items
            continue
        if answer.isdigit() and 1 <= int(answer) <= len(current):
            return current[int(answer) - 1][0]
        print('Opción inválida. Escribe un número de la lista.', file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('list', 'search', 'choose'))
    parser.add_argument('term', nargs='?')
    args = parser.parse_args()
    try:
        if args.action == 'list':
            display(entries(), sys.stdout)
        elif args.action == 'search':
            if not args.term:
                raise ValueError('Indica un término de búsqueda')
            display(search(args.term), sys.stdout)
        else:
            chosen = choose(search(args.term) if args.term else entries())
            if chosen:
                print(chosen)
    except ValueError as exc:
        parser.exit(2, f'Error: {exc}\n')


if __name__ == '__main__':
    main()
