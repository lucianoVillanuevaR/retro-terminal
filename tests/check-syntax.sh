#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname -- "$0")/.."
bash -n install.sh scripts/*.sh tests/*.sh
python3 - <<'PYCODE'
import ast,pathlib
for p in pathlib.Path('scripts').glob('*.py'):
    ast.parse(p.read_text(),filename=str(p))
print('Python: OK')
PYCODE
if command -v shellcheck >/dev/null; then shellcheck install.sh scripts/*.sh tests/*.sh; else echo 'ShellCheck no disponible'; fi
if command -v fish >/dev/null; then fish -n config/fish/config.fish config/fish/conf.d/*.fish config/fish/functions/*.fish; fi
python3 - <<'PY'
import pathlib,tomllib,json
for p in pathlib.Path('.').rglob('*.toml'):
    with p.open('rb') as f: tomllib.load(f)
json.loads(pathlib.Path('config/fastfetch/config.jsonc').read_text())
print('TOML y JSON: OK')
PY
if command -v starship >/dev/null; then STARSHIP_CONFIG="$PWD/config/starship/starship.toml" starship explain >/dev/null
    prompt=$(STARSHIP_CONFIG="$PWD/config/starship/starship.toml" starship prompt)
    [[ $prompt != *'.ssh_symbol'* ]] || { echo 'Prompt Starship contiene módulo literal' >&2; exit 1; }
    ssh_prompt=$(SSH_CONNECTION='127.0.0.1 1 127.0.0.1 22' STARSHIP_CONFIG="$PWD/config/starship/starship.toml" starship prompt)
    [[ $ssh_prompt == *ssh* ]] || { echo 'Falta indicador SSH' >&2; exit 1; }
fi
if command -v kitty >/dev/null; then
    tmp=$(mktemp -d)
    trap 'rm -rf -- "$tmp"' EXIT
    cp config/kitty/kitty.conf config/kitty/colors.conf config/kitty/keybindings.conf "$tmp/"
    cp config/kitty/font-fallback.conf "$tmp/font.conf"
    kitty +runpy "from kitty.config import load_config; b=[]; o=load_config('$tmp/kitty.conf',accumulate_bad_lines=b); print('Kitty OK:',o.background_opacity); assert not b" 
fi
