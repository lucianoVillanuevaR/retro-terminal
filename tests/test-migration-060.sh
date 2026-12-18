#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
work=$(mktemp -d -t retro-migration-060.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$work/source"
git -c safe.directory="$root" -C "$root" archive c132950 | tar -x -C "$work/source"
export HOME=$work/home XDG_CONFIG_HOME=$work/home/config XDG_STATE_HOME=$work/home/state XDG_DATA_HOME=$work/home/data
mkdir -p "$HOME"
"$work/source/install.sh" --config-only --minimal --emulator kitty > "$work/install-old.log"
python3 "$work/source/scripts/settings.py" --set prompt compact > /dev/null
python3 "$work/source/scripts/settings.py" --set opacity 0.85 > /dev/null
python3 "$work/source/scripts/profile.py" system > /dev/null
python3 "$work/source/scripts/theme.py" duplicate personal forest > /dev/null
python3 "$work/source/scripts/theme.py" personal > /dev/null
cp "$XDG_CONFIG_HOME/retro-terminal/themes/personal/palette.toml" "$work/palette-original.toml"
printf 'history-kept\n' > "$work/history"
mkdir -p "$XDG_DATA_HOME/fish"
cp "$work/history" "$XDG_DATA_HOME/fish/fish_history"
tar -C "$root" --exclude=.git --exclude=AGENTS.override.md -cf - . | tar -C "$work/source" -xf -
[[ ! -e $work/source/AGENTS.override.md ]]
"$work/source/install.sh" --dry-run --config-only --minimal --emulator kitty > "$work/dry-run.log"
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/prompt") == compact ]]
"$work/source/install.sh" --config-only --minimal --emulator kitty > "$work/install-new.log"
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/prompt") == compact ]]
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/opacity") == 0.85 ]]
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/profile") == system ]]
[[ $(readlink "$XDG_CONFIG_HOME/retro-terminal/current") == "$XDG_CONFIG_HOME/retro-terminal/themes/personal" ]]
python3 - "$work/palette-original.toml" "$XDG_CONFIG_HOME/retro-terminal/themes/personal/palette.toml" <<'PY'
from pathlib import Path
import sys
assert Path(sys.argv[1]).read_bytes() == Path(sys.argv[2]).read_bytes()
PY
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/VERSION") == $(cat "$root/VERSION") ]]
[[ $(cat "$XDG_DATA_HOME/fish/fish_history") == history-kept ]]
python3 "$work/source/scripts/theme.py" validate personal > /dev/null
printf 'Migración 0.6.0 a %s: OK\n' "$(cat "$root/VERSION")"
