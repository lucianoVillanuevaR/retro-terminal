#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
work=$(mktemp -d -t retro-migration-070.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$work/source"
git -c safe.directory="$root" -C "$root" archive 8df93a6 | tar -x -C "$work/source"
export HOME=$work/home XDG_CONFIG_HOME=$work/home/config XDG_STATE_HOME=$work/home/state XDG_DATA_HOME=$work/home/data
mkdir -p "$HOME"
"$work/source/install.sh" --config-only --minimal --emulator kitty > "$work/old.log"
python3 "$work/source/scripts/theme.py" duplicate personal forest > /dev/null
python3 "$work/source/scripts/theme.py" personal > /dev/null
python3 "$work/source/scripts/preferences.py" set prompt compact
python3 "$work/source/scripts/preferences.py" set profile system
python3 "$work/source/scripts/preferences.py" set module_jq on
snapshot=$(python3 "$work/source/scripts/snapshot.py" create | awk '{print $3}')
cp "$XDG_CONFIG_HOME/retro-terminal/themes/personal/palette.toml" "$work/palette.toml"
mkdir -p "$XDG_DATA_HOME/fish"
printf 'history-kept\n' > "$XDG_DATA_HOME/fish/fish_history"
tar -C "$root" --exclude=.git --exclude=AGENTS.override.md -cf - . | tar -C "$work/source" -xf -
[[ ! -e $work/source/AGENTS.override.md ]]
"$work/source/install.sh" --dry-run --config-only --minimal --emulator kitty > "$work/dry-run.log"
"$work/source/install.sh" --config-only --minimal --emulator kitty > "$work/new.log"
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/VERSION") == $(cat "$root/VERSION") ]]
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/prompt") == compact ]]
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/profile") == system ]]
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/module_jq") == on ]]
[[ $(readlink "$XDG_CONFIG_HOME/retro-terminal/current") == "$XDG_CONFIG_HOME/retro-terminal/themes/personal" ]]
[[ -f $XDG_STATE_HOME/retro-terminal/snapshots/$snapshot/snapshot.json ]]
[[ $(cat "$XDG_DATA_HOME/fish/fish_history") == history-kept ]]
python3 - "$work/palette.toml" "$XDG_CONFIG_HOME/retro-terminal/themes/personal/palette.toml" <<'PY'
from pathlib import Path
import sys
assert Path(sys.argv[1]).read_bytes() == Path(sys.argv[2]).read_bytes()
PY
printf 'Migración 0.7.0 a %s: OK\n' "$(cat "$root/VERSION")"
