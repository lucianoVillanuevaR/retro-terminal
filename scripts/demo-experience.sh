#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
demo_dir=$(mktemp -d -t retro-experience-demo.XXXXXXXX)
trap 'rm -rf -- "$demo_dir"' EXIT
export XDG_CONFIG_HOME=$demo_dir/config
export XDG_DATA_HOME=$demo_dir/data
export XDG_STATE_HOME=$demo_dir/state
"$ROOT/install.sh" --config-only --emulator none >/dev/null
python3 "$ROOT/scripts/preferences.py" set sound on
printf 'Retro Experience %s / demostración XDG temporal\n' "$(cat "$ROOT/VERSION")"
printf 'Core y Orbit se pueden omitir con Ctrl+C sin perder entrada.\n'
read -r -p 'Enter: Retro Core... ' _
python3 "$ROOT/scripts/experience.py" animation preview core
read -r -p 'Enter: Retro Orbit... ' _
python3 "$ROOT/scripts/experience.py" animation preview orbit
for event in startup navigation confirm error complete theme; do
    read -r -p "Enter: sonido $event... " _
    python3 "$ROOT/scripts/experience.py" sound test "$event"
done
printf '\nDemo terminada. Usa retro-animation preview core/orbit y retro-sound test EVENTO para repetir.\n'
fish -i
