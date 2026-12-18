#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
work=$(mktemp -d -t retro-migration.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$work/v050"
git -c safe.directory="$root" -C "$root" archive c7dc71f | tar -x -C "$work/v050"
export HOME=$work/home XDG_CONFIG_HOME=$work/home/config XDG_STATE_HOME=$work/home/state XDG_DATA_HOME=$work/home/data
mkdir -p "$HOME"
"$work/v050/install.sh" --config-only --minimal --emulator kitty > "$work/install-050.log"
python3 "$work/v050/scripts/settings.py" --set prompt compact > /dev/null
python3 "$work/v050/scripts/settings.py" --set font monospace > /dev/null
python3 "$work/v050/scripts/settings.py" --set font-size 14 > /dev/null
python3 "$work/v050/scripts/settings.py" --set opacity 0.85 > /dev/null
python3 "$work/v050/scripts/theme.py" forest > /dev/null
printf 'history-kept\n' > "$work/history"
mkdir -p "$XDG_DATA_HOME/fish"
cp "$work/history" "$XDG_DATA_HOME/fish/fish_history"
tar -C "$root" --exclude=.git --exclude=AGENTS.override.md -cf - . | tar -C "$work/v050" -xf -
[[ ! -e $work/v050/AGENTS.override.md ]]
"$work/v050/install.sh" --dry-run --config-only --minimal --emulator kitty > "$work/dry-run.log"
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/prompt") == compact ]]
"$work/v050/install.sh" --config-only --minimal --emulator kitty > "$work/install-060.log"
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/prompt") == compact ]]
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/font") == monospace ]]
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/font_size") == 14 ]]
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/opacity") == 0.85 ]]
[[ $(readlink "$XDG_CONFIG_HOME/retro-terminal/current") == "$work/v050/themes/retro-forest" ]]
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/VERSION") == $(cat "$root/VERSION") ]]
[[ $(cat "$XDG_DATA_HOME/fish/fish_history") == history-kept ]]
[[ -f "$XDG_CONFIG_HOME/retro-terminal/preferences/kitty.conf" ]]
if command -v kitty >/dev/null; then
    kitty +runpy "from kitty.config import load_config; b=[]; o=load_config('$XDG_CONFIG_HOME/kitty/kitty.conf',accumulate_bad_lines=b); assert not b; assert o.background_opacity == 0.85"
fi
printf 'Migración 0.5.0 a %s: OK\n' "$(cat "$root/VERSION")"
