#!/usr/bin/env python3
"""Stateless clipboard bridge for local Wayland and X11 sessions."""
import argparse
import os
import shutil
import subprocess
import sys


def backend():
    if os.environ.get('WAYLAND_DISPLAY') and shutil.which('wl-copy') and shutil.which('wl-paste'):
        return 'wayland'
    if os.environ.get('DISPLAY'):
        if shutil.which('xclip'):
            return 'xclip'
        if shutil.which('xsel'):
            return 'xsel'
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('copy', 'paste', 'status'))
    parser.add_argument('text', nargs='*')
    args = parser.parse_args()
    selected = backend()
    if args.action == 'status':
        if selected:
            print(f'Backend activo: {selected} (sin historial)')
        elif os.environ.get('WAYLAND_DISPLAY'):
            print('Sin backend Wayland: instala wl-clipboard (wl-copy y wl-paste)')
        elif os.environ.get('DISPLAY'):
            print('Sin backend X11: instala xclip o xsel')
        else:
            print('Sin sesión gráfica local compatible')
        return
    if not selected:
        parser.exit(2, 'Error: no hay backend local compatible (wl-copy/wl-paste, xclip o xsel)\n')
    if args.action == 'copy':
        if args.text:
            content = ' '.join(args.text).encode()
        elif not sys.stdin.isatty():
            content = sys.stdin.buffer.read()
        else:
            parser.exit(2, 'Error: indica texto o envía un pipeline\n')
        command = {'wayland': ['wl-copy'], 'xclip': ['xclip', '-selection', 'clipboard'],
                   'xsel': ['xsel', '--clipboard', '--input']}[selected]
        result = subprocess.run(command, input=content, check=False)
    else:
        command = {'wayland': ['wl-paste', '--no-newline'], 'xclip': ['xclip', '-selection', 'clipboard', '-o'],
                   'xsel': ['xsel', '--clipboard', '--output']}[selected]
        result = subprocess.run(command, check=False)
    if result.returncode:
        parser.exit(result.returncode, 'Error: backend de portapapeles no disponible en esta sesión\n')


if __name__ == '__main__':
    main()
