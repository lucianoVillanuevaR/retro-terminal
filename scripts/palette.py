#!/usr/bin/env python3
"""Searchable command catalog for the Fish retro entry point."""
import argparse
import sys

import modules
import preferences
import ui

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
    ('experience', 'Retro Experience', 'Inicio audiovisual opcional'),
    ('animation', 'Animaciones', 'Retro Core y Retro Orbit'),
    ('sound', 'Sonidos', 'Eventos electrónicos originales'),
    ('banner', 'Bienvenida', 'Estilo retro, sevasto o minimal'),
    ('notify', 'Notificaciones', 'Avisos de tareas largas'),
    ('workspace', 'Retro Workspace', 'Sesiones Tmux y distribuciones de paneles'),
    ('mark', 'Marcadores', 'Guardar rutas frecuentes'),
    ('jump', 'Ir a marcador', 'Cambiar el directorio de Fish'),
    ('search-files', 'Buscar archivos', 'Abrir un archivo del proyecto'),
    ('search-dirs', 'Buscar directorios', 'Cambiar al directorio elegido'),
    ('search-content', 'Buscar contenido', 'Coincidencias con número de línea'),
    ('clipboard', 'Portapapeles', 'Ver backend local disponible'),
    ('copy', 'Copiar', 'Texto o pipeline al portapapeles'),
    ('paste', 'Pegar', 'Salida apta para pipelines'),
)

CATEGORIES = (
    ('workspace', '01. Retro Workspace', 'Sesiones, distribución y paneles', ('workspace',)),
    ('projects', '02. Proyectos', 'Marcadores y directorios', ('mark', 'jump')),
    ('search', '03. Búsqueda', 'Archivos, carpetas y contenido', ('search-files', 'search-dirs', 'search-content')),
    ('appearance', '04. Apariencia', 'Temas, prompt y ajustes', ('settings', 'theme', 'profile')),
    ('experience', '05. Retro Experience', 'Galería, animación y sonido', ('experience', 'animation', 'sound', 'banner', 'notify')),
    ('tools', '06. Herramientas y módulos', 'Herramientas opcionales', ('module', 'clipboard', 'copy', 'paste')),
    ('system', '07. Sistema', 'Información, diagnóstico y actualización', ('info', 'doctor', 'update', 'benchmark', 'help')),
    ('backup', '08. Respaldos y datos', 'Respaldos e intercambio', ('backup', 'restore', 'export', 'import')),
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
    ui.display([(key, f'retro {key}', f'{title}: {description}') for key, title, description in items],
               'Retro Terminal / Comandos', stream)


def choose(items):
    if not items:
        raise ValueError('No hay comandos que coincidan con la búsqueda')
    return ui.select(items, 'Retro Terminal / Comandos')


def control_center():
    catalog = {entry[0]: entry for entry in entries()}
    while True:
        category = ui.select([(key, label, description) for key, label, description, _ in CATEGORIES],
                             'Retro Control Center')
        if not category:
            return None
        _, label, _, commands = next(row for row in CATEGORIES if row[0] == category)
        options = [(key, catalog[key][1], catalog[key][2]) for key in commands if key in catalog]
        if category == 'tools':
            options += [entry for entry in entries() if entry[0] not in catalog]
        selected = ui.select([('back', 'Volver', 'Menú principal'), *options], label)
        if selected and selected != 'back':
            return selected


def navigate(category=None, selected=None):
    """Return one navigation step; Fish owns the menu stack while tools run."""
    if not category:
        return ui.select([(key, label, description) for key, label, description, _ in CATEGORIES],
                         'Retro Control Center', selected_key=selected, escape='salir')
    catalog = {entry[0]: entry for entry in entries()}
    _, label, _, commands = next(row for row in CATEGORIES if row[0] == category)
    options = [(key, catalog[key][1], catalog[key][2]) for key in commands if key in catalog]
    if category == 'tools':
        options += [entry for entry in entries() if entry[0] not in catalog]
    return ui.select([('back', 'Volver', 'Menú principal'), *options], label,
                     selected_key=selected, escape='volver')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('list', 'search', 'choose', 'navigate'))
    parser.add_argument('term', nargs='?')
    parser.add_argument('selected', nargs='?')
    args = parser.parse_args()
    try:
        if args.action == 'list':
            display(entries(), sys.stdout)
        elif args.action == 'search':
            if not args.term:
                raise ValueError('Indica un término de búsqueda')
            display(search(args.term), sys.stdout)
        elif args.action == 'navigate':
            chosen = navigate(args.term, args.selected)
            if chosen:
                print(chosen)
        else:
            chosen = choose(search(args.term)) if args.term else control_center()
            if chosen:
                print(chosen)
    except KeyboardInterrupt:
        return 130
    except ValueError as exc:
        parser.exit(2, f'Error: {exc}\n')


if __name__ == '__main__':
    sys.exit(main())
