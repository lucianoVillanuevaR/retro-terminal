#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
test_home=$(mktemp -d -t retro-settings.XXXXXXXX)
trap 'rm -rf -- "$test_home"' EXIT
export HOME=$test_home XDG_CONFIG_HOME=$test_home/config XDG_STATE_HOME=$test_home/state XDG_DATA_HOME=$test_home/data
mkdir -p "$XDG_DATA_HOME/fish"
printf 'history-stays\n' > "$XDG_DATA_HOME/fish/fish_history"
"$root/install.sh" --config-only --minimal --emulator kitty > "$test_home/install.log"
python3 "$root/scripts/settings.py" --set opacity 0.85 > "$test_home/opacity.log"
python3 "$root/scripts/settings.py" --set cursor-shape beam > "$test_home/cursor.log"
grep -q '^cursor_shape beam$' "$XDG_CONFIG_HOME/retro-terminal/preferences/kitty.conf"
grep -q '^shell_integration no-cursor$' "$XDG_CONFIG_HOME/retro-terminal/preferences/kitty.conf"
python3 "$root/scripts/settings.py" --set font monospace > "$test_home/font.log"
python3 "$root/scripts/settings.py" --set font-size 14 > "$test_home/size.log"
python3 "$root/scripts/settings.py" --set prompt compact > "$test_home/prompt.log"
grep -q '^background_opacity 0.85$' "$XDG_CONFIG_HOME/retro-terminal/preferences/kitty.conf"
grep -q '^font_size 14$' "$XDG_CONFIG_HOME/retro-terminal/preferences/kitty.conf"
grep -q '^font_family monospace$' "$XDG_CONFIG_HOME/retro-terminal/preferences/kitty.conf"
if command -v kitty >/dev/null; then
    kitty +runpy "from kitty.config import load_config; b=[]; o=load_config('$XDG_CONFIG_HOME/kitty/kitty.conf',accumulate_bad_lines=b); assert not b; assert o.font_size == 14.0; assert o.background_opacity == 0.85"
fi
if command -v fish >/dev/null; then
    # shellcheck disable=SC2016 # La expansión corresponde a Fish.
    config=$(fish -ic 'printf "%s" "$STARSHIP_CONFIG"')
    [[ $config == "$XDG_CONFIG_HOME/retro-terminal/current/starship-compact.toml" ]]
fi
python3 "$root/scripts/settings.py" --set theme forest > "$test_home/theme.log"
python3 "$root/scripts/settings.py" --set emulator konsole > "$test_home/emulator.log"
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/emulator") == konsole ]]
python3 "$root/scripts/settings.py" --set font-size 15 > "$test_home/konsole-size.log"
grep -q '^Font=monospace,15,' "$XDG_CONFIG_HOME/retro-terminal/preferences/konsole.profile"
[[ $(readlink "$XDG_DATA_HOME/konsole/RetroTerminal.profile") == "$XDG_CONFIG_HOME/retro-terminal/preferences/konsole.profile" ]]
python3 "$root/scripts/settings.py" --set opacity 0.9 > "$test_home/konsole-opacity.log"
grep -q '^Opacity=0.9$' "$XDG_CONFIG_HOME/retro-terminal/preferences/konsole.colorscheme"
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/opacity") == 0.9 ]]
output=$(env -u KITTY_WINDOW_ID KONSOLE_VERSION=240000 fish -ic retro-help)
[[ $output == *Konsole* && $output != *'nuevo panel'* ]]
for emulator in alacritty ghostty wezterm; do
    python3 "$root/scripts/settings.py" --set emulator "$emulator" > "$test_home/$emulator.log"
    python3 "$root/scripts/settings.py" --set opacity 0.80 > "$test_home/$emulator-opacity.log"
    python3 "$root/scripts/settings.py" --set font-size 16 > "$test_home/$emulator-size.log"
done
python3 - "$XDG_CONFIG_HOME/retro-terminal/preferences" <<'PY'
import pathlib,sys,tomllib
p=pathlib.Path(sys.argv[1])
overlay=tomllib.loads((p/'alacritty.toml').read_text())
assert overlay['window']['opacity']==0.8 and overlay['font']['size']==16
wrapper=tomllib.loads((p/'alacritty.wrapper.toml').read_text())
assert len(wrapper['general']['import'])==2
assert 'background-opacity = 0.80' in (p/'ghostty.conf').read_text()
assert 'font-size = 16' in (p/'ghostty.conf').read_text()
assert 'window_background_opacity = 0.80' in (p/'wezterm.lua').read_text()
assert 'font_size = 16' in (p/'wezterm.lua').read_text()
PY
[[ -L $XDG_CONFIG_HOME/ghostty/config.ghostty ]]
python3 "$root/scripts/settings.py" --set emulator konsole > "$test_home/konsole-selected.log"
snapshot=$(python3 "$root/scripts/snapshot.py" create | awk '{print $3}')
[[ -f $XDG_STATE_HOME/retro-terminal/snapshots/$snapshot/snapshot.json ]]
python3 "$root/scripts/settings.py" --set prompt standard > "$test_home/prompt-standard.log"
python3 "$root/scripts/settings.py" --set theme dark > "$test_home/dark.log"
python3 "$root/scripts/snapshot.py" restore "$snapshot" > "$test_home/restore.log"
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/prompt") == compact ]]
[[ $(readlink "$XDG_CONFIG_HOME/retro-terminal/current") == "$root/themes/retro-forest" ]]
[[ $(cat "$XDG_DATA_HOME/fish/fish_history") == history-stays ]]
if python3 "$root/scripts/snapshot.py" restore ../invalid > "$test_home/invalid.log" 2>&1; then
    echo 'Se aceptó un respaldo inválido' >&2; exit 1
fi
printf 'shell-not-registered\n' > "$XDG_STATE_HOME/retro-terminal/snapshots/$snapshot/preferences/emulator"
if python3 "$root/scripts/snapshot.py" restore "$snapshot" > "$test_home/invalid-preference.log" 2>&1; then
    echo 'Se aceptó una preferencia inválida en el respaldo' >&2; exit 1
fi
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/emulator") == konsole ]]
printf '2\n1\nstandard\nn\n0\n0\n' | python3 "$root/scripts/settings.py" > "$test_home/menu.log"
grep -q 'Personalizar prompt' "$test_home/menu.log"
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/prompt") == compact ]]
python3 "$root/scripts/settings.py" --optional list > "$test_home/optional.log"
"$root/scripts/doctor.sh" > "$test_home/doctor.log"
"$root/scripts/benchmark.sh" 2 > "$test_home/benchmark.log"
grep -q 'Inicio Fish interactivo' "$test_home/benchmark.log"
printf 'Preferencias, menú, respaldos, diagnósticos y rendimiento: OK\n'
