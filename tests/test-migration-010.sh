#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
work=$(mktemp -d -t retro-migration-010.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$work/source" "$work/home" "$work/project with spaces"
git -c safe.directory="$root" -C "$root" archive ea0fd8c | tar -x -C "$work/source"
export HOME=$work/home XDG_CONFIG_HOME=$work/home/config XDG_STATE_HOME=$work/home/state XDG_DATA_HOME=$work/home/data
"$work/source/install.sh" --config-only --minimal --emulator none > "$work/old.log"
python3 "$work/source/scripts/theme.py" duplicate personal forest > /dev/null
python3 "$work/source/scripts/theme.py" personal > /dev/null
python3 "$work/source/scripts/preferences.py" set prompt compact
python3 "$work/source/scripts/marks.py" add project "$work/project with spaces"
python3 "$work/source/scripts/workspace.py" create project --path "$work/project with spaces" --template developer
mkdir -p "$XDG_DATA_HOME/fish"
printf 'historial-conservado\n' > "$XDG_DATA_HOME/fish/fish_history"
tar -C "$root" --exclude=.git --exclude=AGENTS.override.md -cf - . | tar -C "$work/source" -xf -
[[ ! -e $work/source/AGENTS.override.md ]]
"$work/source/install.sh" --dry-run --config-only --minimal --emulator none > "$work/dry.log"
[[ ! -e $XDG_CONFIG_HOME/retro-terminal/preferences/.schema.json ]]
"$work/source/install.sh" --config-only --minimal --emulator none > "$work/new.log"
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/.schema.json") == '{"schema_version":1}' ]]
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/VERSION") == "$(cat "$root/VERSION")" ]]
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/prompt") == compact ]]
[[ -f $XDG_CONFIG_HOME/retro-terminal/themes/personal/palette.toml ]]
[[ $(cat "$XDG_DATA_HOME/fish/fish_history") == historial-conservado ]]
python3 "$work/source/scripts/workspace.py" edit project --panel-name frontend 1 shell
python3 - "$XDG_CONFIG_HOME/retro-terminal/workspaces.json" "$XDG_CONFIG_HOME/retro-terminal/marks.json" <<'PY'
import json,sys
spaces=json.load(open(sys.argv[1]))
marks=json.load(open(sys.argv[2]))
assert spaces['version']==2
assert spaces['workspaces']['project']['windows'][0]['panel_names'][0]=='shell'
assert marks['marks']['project']
PY
printf 'Migración 0.10.0 a %s: OK\n' "$(cat "$root/VERSION")"
