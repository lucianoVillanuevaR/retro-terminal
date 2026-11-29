#!/usr/bin/env python3
"""Read-only summary of optional workspace tools."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

import workspace_store as store


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'info'
    try:
        marks = store.load_marks()['marks']
        workspaces = store.load_workspaces()['workspaces']
        if mode == 'doctor':
            missing_marks = sum(bool(path) and not Path(path).is_dir() for path in marks.values())
            missing_spaces = sum(not isinstance(item['path'], str) or not Path(item['path']).is_dir()
                                 for item in workspaces.values())
            print(f'Marcadores       {len(marks)}; {missing_marks} rutas ausentes')
            print(f'Espacios         {len(workspaces)}; {missing_spaces} rutas ausentes')
            print(f'Tmux opcional    {"instalado" if shutil.which("tmux") else "ausente"}')
            import clipboard
            print(f'Portapapeles     {clipboard.backend() or "sin backend local"}')
            socket = Path(os.environ.get('XDG_STATE_HOME', str(Path.home() / '.local/state'))) / 'retro-terminal/workspace-tmux.sock'
            if socket.is_symlink():
                raise ValueError('Socket Tmux enlazado inesperadamente')
            if socket.is_socket() and not socket.is_symlink() and shutil.which('tmux'):
                result = subprocess.run(['tmux', '-S', str(socket), 'list-sessions', '-F', '#{session_name}'],
                                        capture_output=True, text=True, check=False)
                print(f'Sesiones Retro   {len(result.stdout.splitlines()) if result.returncode == 0 else 0} activas')
            if missing_marks or missing_spaces:
                raise SystemExit(1)
        else:
            print(f'Retro Workspace: {len(workspaces)} definiciones; Tmux {"disponible" if shutil.which("tmux") else "opcional ausente"}')
            print(f'Retro Marks: {len(marks)} marcadores')
    except (ValueError, OSError) as exc:
        print(f'Estado Workspace: inválido ({exc})')
        if mode == 'doctor':
            raise SystemExit(1)


if __name__ == '__main__':
    main()
