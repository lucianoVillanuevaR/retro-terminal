#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
work=$(mktemp -d -t retro-bootstrap.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
for emulator in kitty konsole alacritty ghostty wezterm xfce none; do
    export HOME=$work/$emulator XDG_CONFIG_HOME=$work/$emulator/config XDG_STATE_HOME=$work/$emulator/state XDG_DATA_HOME=$work/$emulator/data
    mkdir -p "$HOME"
    "$root/install.sh" --config-only --minimal --emulator "$emulator" --dry-run > "$HOME/dry-run.log"
    [[ ! -e $XDG_CONFIG_HOME/retro-terminal/preferences ]]
    "$root/install.sh" --config-only --minimal --emulator "$emulator" > "$HOME/install.log"
    pref=$XDG_CONFIG_HOME/retro-terminal/preferences
    [[ -f $pref/.managed && -f $pref/.schema.json && -f $pref/mode && -f $pref/emulator ]]
    case $emulator in
        kitty)
            [[ -f $pref/kitty.conf ]]
            if command -v kitty >/dev/null; then
                kitty +runpy "from kitty.config import load_config; b=[]; load_config('$XDG_CONFIG_HOME/kitty/kitty.conf',accumulate_bad_lines=b); assert not b"
            fi ;;
        konsole)
            [[ -f $pref/konsole.profile && -f $pref/konsole.colorscheme ]]
            python3 "$root/scripts/preferences.py" check-konsole ;;
        alacritty)
            [[ -f $pref/alacritty.toml && -f $pref/alacritty.wrapper.toml ]]
            grep -q '^program = .*fish' "$pref/alacritty.toml" ;;
        ghostty)
            [[ -f $pref/ghostty.conf && -f $pref/ghostty.wrapper ]]
            grep -q '^command = .*fish' "$pref/ghostty.conf" ;;
        wezterm)
            [[ -f $pref/wezterm.lua && -f $pref/wezterm.wrapper.lua ]]
            grep -q 'default_prog = { .*fish' "$pref/wezterm.lua" ;;
        xfce) [[ -f $pref/xfce-terminalrc ]] ;;
    esac
done
printf 'Preferencias generadas en instalación nueva: OK\n'
