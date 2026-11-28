#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
work=$(mktemp -d -t retro-ui.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
export HOME=$work/home XDG_CONFIG_HOME=$work/home/config XDG_STATE_HOME=$work/home/state XDG_DATA_HOME=$work/home/data
mkdir -p "$HOME"
printf '0\n' | COLUMNS=24 "$root/install.sh" > "$work/installer-menu.log"
python3 - "$work/installer-menu.log" <<'PY'
from pathlib import Path
import sys
assert max(map(len, Path(sys.argv[1]).read_text().splitlines())) <= 24
PY
[[ ! -e $XDG_CONFIG_HOME/retro-terminal/preferences ]]
"$root/install.sh" --dry-run --config-only --minimal --emulator none > "$work/dry-run.log"
[[ ! -e $XDG_CONFIG_HOME/retro-terminal/preferences ]]
"$root/install.sh" --config-only --minimal --emulator none > "$work/install.log"
python3 "$root/scripts/theme.py" duplicate personal forest > /dev/null
python3 - "$root/scripts" <<'PY'
import io, os, sys
sys.path.insert(0, sys.argv[1])
import ui
os.environ['COLUMNS'] = '24'
items = [('one', 'Una opción larga', 'Descripción que excede el ancho')]
stream = io.StringIO()
ui.display(items, 'Retro Terminal / Comandos', stream)
assert all(len(line) <= 24 for line in stream.getvalue().splitlines())
os.environ['COLUMNS'] = '80'
stream = io.StringIO()
ui.display(items, 'Retro Terminal / Comandos', stream)
assert 'Descripción que excede el ancho' in stream.getvalue()
PY
printf '0\n' | python3 "$root/scripts/theme.py" choose > "$work/choice.log" 2> "$work/menu.log"
[[ ! -s $work/choice.log ]]
grep -q 'personal' "$work/menu.log"
printf '1\n\n0\n' | python3 "$root/scripts/settings.py" > "$work/settings.log"
[[ $(readlink "$XDG_CONFIG_HOME/retro-terminal/current") == "$root/themes/retro-dark" ]]
printf '15\n\n0\n' | python3 "$root/scripts/settings.py" > "$work/cancel.log"
[[ ! -d $XDG_STATE_HOME/retro-terminal/snapshots ]]
fish -ic 'retro doctor' > "$work/doctor.log"
grep -q 'Resultado' "$work/doctor.log"
fish -ic 'complete -C "retro update --c"' | grep -q -- --check
fish -ic 'complete -C "retro-theme p"' | grep -q personal
env TERM_PROGRAM=vscode fish -ic retro-help > "$work/vscode.log"
grep -q 'Fish' "$work/vscode.log"
printf 'Menús, ancho, cancelación, navegación y VS Code: OK\n'
