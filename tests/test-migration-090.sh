#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
work=$(mktemp -d -t retro-migration-090.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$work/source" "$work/home"
git -c safe.directory="$root" -C "$root" archive 84f3e50 | tar -x -C "$work/source"
export HOME=$work/home XDG_CONFIG_HOME=$work/home/config XDG_STATE_HOME=$work/home/state XDG_DATA_HOME=$work/home/data
"$work/source/install.sh" --config-only --minimal --emulator none > "$work/old.log"
python3 "$work/source/scripts/preferences.py" set profile system
python3 "$work/source/scripts/preferences.py" set prompt compact
python3 "$work/source/scripts/theme.py" amber > /dev/null
snapshot=$(python3 "$work/source/scripts/snapshot.py" create | awk '{print $3}')
mkdir -p "$XDG_DATA_HOME/fish"
printf 'historial-conservado\n' > "$XDG_DATA_HOME/fish/fish_history"
tar -C "$root" --exclude=.git --exclude=AGENTS.override.md -cf - . | tar -C "$work/source" -xf -
[[ ! -e $work/source/AGENTS.override.md ]]
"$work/source/install.sh" --dry-run --config-only --minimal --emulator none > "$work/dry.log"
"$work/source/install.sh" --config-only --minimal --emulator none > "$work/new.log"
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/VERSION") == "$(cat "$root/VERSION")" ]]
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/profile") == system ]]
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/prompt") == compact ]]
[[ $(readlink "$XDG_CONFIG_HOME/retro-terminal/current") == "$root/themes/retro-amber" ||
   $(readlink "$XDG_CONFIG_HOME/retro-terminal/current") == "$work/source/themes/retro-amber" ]]
[[ $(cat "$XDG_DATA_HOME/fish/fish_history") == historial-conservado ]]
[[ -f $XDG_STATE_HOME/retro-terminal/snapshots/$snapshot/snapshot.json ]]
python3 "$work/source/scripts/snapshot.py" restore "$snapshot" > "$work/restore.log"
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/profile") == system ]]
printf 'Migración 0.9.0 a %s: OK\n' "$(cat "$root/VERSION")"
