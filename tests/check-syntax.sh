#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname -- "$0")/.."
for test_script in tests/*.sh; do
    tracked_mode=$(git -c safe.directory="$PWD" ls-files --stage -- "$test_script" | cut -d ' ' -f1)
    [[ $tracked_mode == 100755 && -x "$test_script" ]] || {
        printf 'Script de prueba sin permiso ejecutable en Git o en el checkout: %s (%s)\n' "$test_script" "$tracked_mode" >&2
        exit 1
    }
done
printf 'Permisos de scripts de prueba: OK\n'
bash -n install.sh scripts/*.sh tests/*.sh
./scripts/build-themes.py --check
python3 tests/test-palettes.py
python3 - <<'PYCODE'
import ast,pathlib
for p in pathlib.Path('scripts').glob('*.py'):
    ast.parse(p.read_text(),filename=str(p))
print('Python: OK')
PYCODE
if command -v shellcheck >/dev/null; then
    # Las rutas de source se calculan desde el propio script.
    shellcheck -e SC1091 install.sh scripts/*.sh tests/*.sh
else
    echo 'ShellCheck no disponible'
fi
if command -v fish >/dev/null; then fish -n config/fish/config.fish config/fish/conf.d/*.fish config/fish/functions/*.fish; fi
python3 - <<'PY'
import pathlib,tomllib,json,configparser
for p in pathlib.Path('.').rglob('*.toml'):
    with p.open('rb') as f: tomllib.load(f)
json.loads(pathlib.Path('config/fastfetch/config.jsonc').read_text())
for theme in pathlib.Path('themes').glob('retro-*'):
    for name in ('konsole.colorscheme', 'xfce-terminalrc'):
        config = configparser.ConfigParser(interpolation=None)
        config.read(theme / name)
        assert config.sections(), theme / name
    assert len(config['Configuration']['ColorPalette'].split(';')) == 16
    assert len([line for line in (theme / 'ghostty.conf').read_text().splitlines() if line.startswith('palette = ')]) == 16
    assert (theme / 'wezterm.lua').read_text().strip().endswith('}')
print('TOML, JSON y configuraciones de emulador: OK')
PY
if command -v starship >/dev/null; then
    for theme in dark amber forest midnight; do
        STARSHIP_CONFIG="$PWD/themes/retro-$theme/starship.toml" starship explain >/dev/null
        STARSHIP_CONFIG="$PWD/themes/retro-$theme/starship-compact.toml" starship explain >/dev/null
        STARSHIP_CONFIG="$PWD/themes/retro-$theme/starship-narrow.toml" starship explain >/dev/null
        STARSHIP_CONFIG="$PWD/themes/retro-$theme/starship-compact-narrow.toml" starship explain >/dev/null
    done
    prompt=$(TERM=xterm-256color STARSHIP_CONFIG="$PWD/config/starship/starship.toml" starship prompt)
    [[ $prompt != *'.ssh_symbol'* ]] || { echo 'Prompt Starship contiene módulo literal' >&2; exit 1; }
    ssh_prompt=$(TERM=xterm-256color SSH_CONNECTION='127.0.0.1 1 127.0.0.1 22' STARSHIP_CONFIG="$PWD/config/starship/starship.toml" starship prompt)
    [[ $ssh_prompt == *ssh* ]] || { echo 'Falta indicador SSH' >&2; exit 1; }
    python3 - <<'PYCODE'
import os,re,subprocess
from pathlib import Path
for theme in ('dark','amber','forest','midnight'):
    for name in ('starship.toml','starship-compact.toml','starship-narrow.toml','starship-compact-narrow.toml'):
        env={**os.environ,'TERM':'xterm-256color','STARSHIP_CONFIG':str((Path.cwd()/f'themes/retro-{theme}/{name}').resolve())}
        output=subprocess.check_output(['starship','prompt'],env=env,text=True)
        plain=re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',output)
        lines=plain.splitlines()
        assert len(lines)==2 and lines[1].startswith('└─>'),(theme,name,repr(plain))
        remote=subprocess.check_output(['starship','prompt'],env={**env,'SSH_CONNECTION':'192.0.2.1 1234 192.0.2.2 22'},text=True)
        assert 'ssh ' in remote and 'custom.ssh' not in (Path.cwd()/f'themes/retro-{theme}/{name}').read_text(),(theme,name)
print('Prompt de dos líneas: OK')
PYCODE
fi
if command -v kitty >/dev/null; then
    tmp=$(mktemp -d)
    trap 'rm -rf -- "$tmp"' EXIT
    mkdir -p "$tmp/kitty" "$tmp/retro-terminal"
    mkdir -p "$tmp/retro-terminal/preferences"
    cp config/kitty/kitty.conf config/kitty/colors.conf config/kitty/keybindings.conf "$tmp/kitty/"
    cp config/kitty/font-fallback.conf "$tmp/kitty/font.conf"
    ln -s "$PWD/themes/retro-dark" "$tmp/retro-terminal/current"
    kitty_output=$(kitty +runpy "from kitty.config import load_config; b=[]; load_config('$tmp/kitty/kitty.conf',accumulate_bad_lines=b); assert not b; print('Kitty sin preferencias: OK')" 2>&1)
    [[ $kitty_output == *'Kitty sin preferencias: OK'* && $kitty_output != *'Could not find included config file'* ]]
    printf '# Managed by Retro Terminal preferences\nbackground_opacity 0.85\n' > "$tmp/retro-terminal/preferences/kitty.conf"
    kitty +runpy "from kitty.config import load_config; b=[]; o=load_config('$tmp/kitty/kitty.conf',accumulate_bad_lines=b); assert not b; assert o.background_opacity == 0.85"
    printf '# Managed by Retro Terminal preferences\n' > "$tmp/retro-terminal/preferences/kitty.conf"
    kitty +runpy "from kitty.config import load_config; b=[]; o=load_config('$tmp/kitty/kitty.conf',accumulate_bad_lines=b); print('Kitty OK:',o.background_opacity,o.font_size,o.window_padding_width); assert not b; assert o.font_size == 13.0; assert o.background_opacity == 0.9"
fi
