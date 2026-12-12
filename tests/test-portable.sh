#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
test_home=$(mktemp -d -t retro-portable.XXXXXXXX)
trap 'rm -rf -- "$test_home"' EXIT
export HOME=$test_home XDG_CONFIG_HOME=$test_home/config XDG_STATE_HOME=$test_home/state XDG_DATA_HOME=$test_home/data
"$root/install.sh" --dry-run --config-only --minimal --emulator xfce > "$test_home/dry-run"
[[ ! -e $XDG_CONFIG_HOME ]]
"$root/install.sh" --config-only --minimal --emulator xfce > "$test_home/install"
python3 "$root/scripts/profile.py" system
[[ $(python3 "$root/scripts/profile.py" show) == system ]]
python3 "$root/scripts/theme.py" duplicate my-theme forest
python3 "$root/scripts/theme.py" create scratch
python3 "$root/scripts/theme.py" export scratch "$test_home/theme.toml"
python3 "$root/scripts/theme.py" import imported "$test_home/theme.toml"
python3 "$root/scripts/theme.py" validate imported
python3 "$root/scripts/theme.py" reset imported
[[ ! -e $XDG_CONFIG_HOME/retro-terminal/themes/imported ]]
python3 "$root/scripts/theme.py" set my-theme bright_red '#DD8877'
if python3 "$root/scripts/theme.py" set my-theme foreground '#1C2520' > "$test_home/contrast-error" 2>&1; then
    echo 'Se aceptó contraste insuficiente' >&2; exit 1
fi
grep -q 'foreground = "#D3D9C0"' "$XDG_CONFIG_HOME/retro-terminal/themes/my-theme/palette.toml"
python3 "$root/scripts/theme.py" preview my-theme > "$test_home/preview"
python3 "$root/scripts/theme.py" my-theme
"$root/install.sh" --dry-run --config-only --minimal --emulator xfce > "$test_home/reinstall-dry-run"
"$root/install.sh" --config-only --minimal --emulator xfce > "$test_home/reinstall"
[[ $(readlink "$XDG_CONFIG_HOME/retro-terminal/current") == "$XDG_CONFIG_HOME/retro-terminal/themes/my-theme" ]]
python3 "$root/scripts/settings.py" --set font monospace
python3 "$root/scripts/settings.py" --set font-size 14
[[ $(readlink "$XDG_CONFIG_HOME/xfce4/terminal/terminalrc") == "$XDG_CONFIG_HOME/retro-terminal/preferences/xfce-terminalrc" ]]
grep -q '^FontName=monospace 14$' "$XDG_CONFIG_HOME/retro-terminal/preferences/xfce-terminalrc"
grep -q 'ColorBackground=#1C2520' "$XDG_CONFIG_HOME/retro-terminal/preferences/xfce-terminalrc"
if python3 "$root/scripts/settings.py" --set opacity 0.8 > "$test_home/unsupported" 2>&1; then
    echo 'XFCE aceptó opacidad no verificada' >&2; exit 1
fi
python3 "$root/scripts/portable.py" export "$test_home/export.json"
python3 - "$test_home/export.json" <<'PY'
import json,sys
x=json.load(open(sys.argv[1]))
assert x['version']==1 and x['preferences']['profile']=='system'
assert x['theme']['name']=='my-theme' and len(x['theme']['palette'])==21
assert 'HOME' not in str(x) and 'history' not in str(x)
PY
python3 "$root/scripts/theme.py" dark
python3 "$root/scripts/profile.py" minimal
python3 "$root/scripts/portable.py" import "$test_home/export.json"
[[ $(readlink "$XDG_CONFIG_HOME/retro-terminal/current") == "$XDG_CONFIG_HOME/retro-terminal/themes/my-theme" ]]
[[ $(python3 "$root/scripts/profile.py" show) == system ]]
python3 - "$test_home/export.json" "$test_home/invalid.json" <<'PY'
import json,sys
x=json.load(open(sys.argv[1]));x['preferences']['token']='secret';json.dump(x,open(sys.argv[2],'w'))
PY
if python3 "$root/scripts/portable.py" import "$test_home/invalid.json" > "$test_home/invalid-output" 2>&1; then
    echo 'Importación aceptó token' >&2; exit 1
fi
[[ $(python3 "$root/scripts/profile.py" show) == system ]]
[[ $(readlink "$XDG_CONFIG_HOME/retro-terminal/current") == "$XDG_CONFIG_HOME/retro-terminal/themes/my-theme" ]]
snapshot=$(python3 "$root/scripts/snapshot.py" create | awk '{print $3}')
python3 "$root/scripts/theme.py" dark
python3 "$root/scripts/snapshot.py" restore "$snapshot" > "$test_home/restore"
[[ $(readlink "$XDG_CONFIG_HOME/retro-terminal/current") == "$XDG_CONFIG_HOME/retro-terminal/themes/my-theme" ]]
if command -v fish >/dev/null; then
    fish -ic 'complete -C "retro-profile de"' | grep developer > /dev/null
    fish -ic 'complete -C "retro-theme preview f"' | grep forest > /dev/null
    fish -ic 'complete -C "retro-settings --set emulator k"' | grep konsole > /dev/null
fi
printf 'Portabilidad, perfiles, temas personales y completado: OK\n'
