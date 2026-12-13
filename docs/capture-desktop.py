#!/usr/bin/env python3
"""Capture only an owned Kitty X11 window; temporary HOME/XDG, no user settings.
Run from the repository: python3 docs/capture-desktop.py
Requires kitty, ImageMagick (import/magick), fish, tmux and core dependencies.
"""
import argparse
import json
import re
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets/screenshots'


def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def main():
    for tool in ('kitty', 'import', 'magick', 'fish', 'tmux', 'starship'):
        if not shutil.which(tool):
            raise SystemExit(f'Missing dependency: {tool}')
    if os.environ.get('XDG_SESSION_TYPE') != 'x11' or not os.environ.get('DISPLAY'):
        raise SystemExit('Requires a local X11 session; does not capture Wayland.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reuse-benchmark', type=Path, help='Reuse a reviewed, non-sensitive benchmark transcript')
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='retro-docs-') as temporary:
        base = Path(temporary)
        # Keep only essentials, excluding inherited Retro, SSH and prompt state.
        env = {key: os.environ[key] for key in ('PATH', 'DISPLAY', 'XAUTHORITY', 'LANG', 'LC_ALL') if key in os.environ}
        env.update(HOME=str(base/'home'), USER='demo', LOGNAME='demo',
                   XDG_CONFIG_HOME=str(base/'config'), XDG_DATA_HOME=str(base/'data'),
                   XDG_STATE_HOME=str(base/'state'), XDG_CACHE_HOME=str(base/'cache'),
                   XDG_RUNTIME_DIR=str(base/'runtime'), XDG_SESSION_TYPE='x11',
                   XDG_CONFIG_DIRS='/etc/xdg', XDG_DATA_DIRS='/usr/local/share:/usr/share',
                   fish_history='', PYTHONDONTWRITEBYTECODE='1', DBUS_SESSION_BUS_ADDRESS='disabled:')
        project = base/'home/demo'
        project.mkdir(parents=True)
        (base/'runtime').mkdir(mode=0o700)
        for directory in ('notes', 'src', 'tests'):
            (project/directory).mkdir()
        (project/'README.md').write_text('# Demo workspace\n\nIsolated documentation session.\n')
        run(str(ROOT/'install.sh'), '--config-only', '--emulator', 'kitty', '--theme', 'forest', env=env, stdout=subprocess.DEVNULL)
        # Replace identity module text only in temporary copies, before rendering.
        for theme in ('dark', 'forest', 'amber', 'midnight'):
            target = base/'themes'/('retro-'+theme)
            shutil.copytree(ROOT/'themes'/('retro-'+theme), target)
            for prompt in target.glob('starship*.toml'):
                lines = prompt.read_text().splitlines()
                section = ''
                for index, line in enumerate(lines):
                    if line.startswith('['):
                        section = line
                    if line.startswith('format = ') and section in ('[username]', '[hostname]'):
                        label = 'demo' if section == '[username]' else 'retro-demo'
                        lines[index] = re.sub(r'\$user(?:name)?|\$hostname', label, line)
                prompt.write_text('\n'.join(lines)+'\n')
        current = base/'config/retro-terminal/current'
        config = base/'config/fish/config.fish'
        original = config.read_text()
        config.unlink()  # Never write through the managed repository symlink.
        config.write_text(original + f'''
__retro_starship_config
functions -c __retro_starship_config __retro_original_starship_config
function __retro_starship_config
    __retro_original_starship_config
    set -l resolved (path resolve "$STARSHIP_CONFIG")
    set -gx STARSHIP_CONFIG (string replace "{ROOT}/themes" "{base}/themes" "$resolved")
end
__retro_starship_config
''')
        sock = 'unix:' + str(base/'kitty.sock')
        def remote(*args):
            return subprocess.check_output(['kitty', '@', '--to', sock, *args], env=env, text=True)
        def send(text):
            remote('send-text', '--match', 'id:1', '--', text)
        def command(text, delay=.7):
            send(text+'\r')
            time.sleep(delay)
        def screen():
            return remote('get-text', '--match', 'id:1')
        def wait_for(text, timeout=60):
            end = time.monotonic()+timeout
            while time.monotonic()<end:
                if text in screen():
                    return
                time.sleep(.25)
            raise RuntimeError(f'Timeout: {text}')
        def capture(name):
            raw=base/(name+'.png')
            run('import', '-window', str(window), str(raw), env=env)
            run('magick', str(raw), '-strip', '-define', 'png:compression-level=9', str(OUT/(name+'.png')))
            print('Captured:', name, flush=True)
        process = None
        tmux_socket = str(base/'state/retro-terminal/workspace-tmux.sock')
        try:
            with (base/'kitty.log').open('w') as log:
                process=subprocess.Popen(['kitty', '--class', 'retro-docs-capture', '--title', 'Retro Terminal | demo',
                    '--listen-on', sock, '-o', 'allow_remote_control=socket-only', '-o', 'background_opacity=1',
                    '-o', 'initial_window_width=112c', '-o', 'initial_window_height=34c',
                    '-o', 'font_family=DejaVu Sans Mono', '-o', 'font_size=12',
                    '-o', 'shell_integration=disabled', '--directory', str(project), 'fish', '--private'],env=env,stdout=log,stderr=log)
                for _ in range(100):
                    if (base/'kitty.sock').exists():
                        break
                    if process.poll() is not None:
                        raise RuntimeError((base/'kitty.log').read_text())
                    time.sleep(.1)
                time.sleep(1)
                owned=json.loads(remote('ls'))
                assert len(owned)==1 and owned[0]['wm_class']=='retro-docs-capture'
                window=owned[0]['platform_window_id']
                command('clear; retro-info; ls')
                capture('terminal-forest')
                command('clear; retro')
                capture('control-center')
                send('\x1b'); time.sleep(.3)
                command('clear; retro-theme')
                capture('theme-selector')
                send('\x1b'); time.sleep(.3)
                command('clear; retro-settings')
                capture('settings')
                send('\x1b'); time.sleep(.3)
                for theme in ('dark','amber','midnight'):
                    command('retro-theme '+theme)
                    remote('set-colors','--match','id:1',str(ROOT/f'themes/retro-{theme}/kitty.conf'))
                    command('source "'+str(current/'fish.fish')+'"; __retro_starship_config; clear; retro-info; ls')
                    capture('terminal-'+theme)
                command('retro-theme forest')
                remote('set-colors','--match','id:1',str(ROOT/'themes/retro-forest/kitty.conf'))
                command('__retro_starship_config; clear; retro-experience gallery')
                capture('experience')
                send('\x1b'); time.sleep(.3)
                command('retro-animation duration 2600')
                command('clear; retro-animation preview core', .15)
                frames=[]
                for index in range(12):
                    frame=base/f'frame-{index:02}.png'
                    run('import','-window',str(window),str(frame),env=env)
                    frames.append(str(frame))
                    time.sleep(.08)
                run('magick', *frames, '-resize', '840x', '-strip', '-set', 'delay', '10', '-loop', '0',
                    '-layers', 'Optimize', str(OUT/'experience-core.gif'))
                time.sleep(2.8)
                command('clear; retro-animation preview orbit', .15)
                capture('experience-orbit')
                time.sleep(2.8)
                if args.reuse_benchmark:
                    record = args.reuse_benchmark.read_text()
                    record = record[:record.index('Cuello de botella medido:')] + record[record.index('Cuello de botella medido:'):].splitlines()[0]+'\n'
                    (project/'benchmark.txt').write_text(record)
                    command('clear; cat benchmark.txt')
                else:
                    command("clear; retro-benchmark 5 | sed '/Módulos Starship:/d'", .1)
                    wait_for('Cuello de botella medido:', 90)
                capture('benchmark')
                transcript = screen().strip().splitlines()
                end = next(index for index, line in enumerate(transcript) if line.startswith('Cuello de botella medido:'))
                (OUT/'benchmark.txt').write_text('\n'.join(transcript[:end+1])+'\n')
                command('retro-workspace create demo --path "$PWD"; retro-workspace edit demo --layout terminal 4')
                command('clear; retro-workspace open demo', 1.5)
                capture('workspace')
        finally:
            # This socket exists only in our temporary state directory.
            if Path(tmux_socket).exists():
                subprocess.run(['tmux','-S',tmux_socket,'kill-server'],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            if process and process.poll() is None:
                try:
                    remote('close-window','--match','id:1')
                    process.wait(timeout=5)
                except (subprocess.SubprocessError, OSError):
                    process.terminate()
                    process.wait(timeout=5)


if __name__ == '__main__':
    main()
