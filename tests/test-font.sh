#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
font_dir="${XDG_DATA_HOME:-$HOME/.local/share}/fonts/retro-terminal/JetBrainsMono"
(cd "$font_dir" && sha256sum --check "$root/scripts/font-checksums.sha256")
family=$(fc-match -f '%{family}' 'JetBrainsMono Nerd Font Mono')
[[ $family == *'JetBrainsMono Nerd Font Mono'* ]]
python3 - "$font_dir/JetBrainsMonoNerdFontMono-Regular.ttf" <<'PY'
import subprocess,sys
charset=subprocess.check_output(['fc-query','-f','%{charset}',sys.argv[1]],text=True)
ranges=[]
for part in charset.split():
    first,*last=part.split('-')
    ranges.append((int(first,16),int(last[0],16) if last else int(first,16)))
for code in [0x03BB,0x2713,0x2192,0x2500,0xE0B0,0xF0C9,0xF121,0xF08C7]:
    assert any(a<=code<=b for a,b in ranges),f'Falta glifo U+{code:04X}'
print('Glifos especiales y Nerd Font: OK')
PY
if command -v kitty >/dev/null && [[ -e ${XDG_CONFIG_HOME:-$HOME/.config}/kitty/kitty.conf ]]; then
    kitty +runpy "from kitty.config import load_config; o=load_config('${XDG_CONFIG_HOME:-$HOME/.config}/kitty/kitty.conf'); assert o.font_family == 'JetBrainsMono Nerd Font Mono'; print('Fuente Kitty: OK')"
fi
