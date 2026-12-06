#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
work=$(mktemp -d -t retro-audit.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
export HOME=$work/home XDG_CONFIG_HOME=$work/home/config XDG_STATE_HOME=$work/home/state XDG_DATA_HOME=$work/home/data
mkdir -p "$HOME"
"$root/install.sh" --config-only --minimal --emulator none > "$work/install.log"
pref=$XDG_CONFIG_HOME/retro-terminal/preferences
printf 'secret-value\n' > "$work/secret"
ln -s "$work/secret" "$pref/profile"
if python3 "$root/scripts/profile.py" show > "$work/symlink.log" 2>&1; then
    echo 'Se leyó una preferencia enlazada' >&2; exit 1
fi
unlink "$pref/profile"
printf 'secret-value\n' > "$pref/token"
if python3 "$root/scripts/snapshot.py" create > "$work/unknown.log" 2>&1; then
    echo 'El respaldo copió un archivo ajeno' >&2; exit 1
fi
unlink "$pref/token"
python3 "$root/scripts/portable.py" export "$work/export.json" > "$work/export.log"
[[ $(stat -c %a "$work/export.json") == 600 ]]
ln -s "$work/export.json" "$work/export-link.json"
if python3 "$root/scripts/portable.py" import "$work/export-link.json" > "$work/import-symlink.log" 2>&1; then
    echo 'Se importó un enlace' >&2; exit 1
fi
printf '{"format":"retro-terminal","format":"retro-terminal","version":1,"preferences":{},"theme":{"name":"dark","palette":null}}\n' > "$work/duplicate.json"
if python3 "$root/scripts/portable.py" import "$work/duplicate.json" > "$work/duplicate.log" 2>&1; then
    echo 'Se importó JSON con claves duplicadas' >&2; exit 1
fi
python3 "$root/scripts/theme.py" export dark "$work/theme.toml"
[[ $(stat -c %a "$work/theme.toml") == 600 ]]
ln -s "$work/theme.toml" "$work/theme-link.toml"
if python3 "$root/scripts/theme.py" import bad "$work/theme-link.toml" > "$work/theme-link.log" 2>&1; then
    echo 'Se importó una paleta enlazada' >&2; exit 1
fi
snapshot=$(python3 "$root/scripts/snapshot.py" create | awk '{print $3}')
printf 'credential\n' > "$XDG_STATE_HOME/retro-terminal/snapshots/$snapshot/preferences/token"
if python3 "$root/scripts/snapshot.py" restore "$snapshot" > "$work/restore-unknown.log" 2>&1; then
    echo 'Se restauró una preferencia ajena' >&2; exit 1
fi
[[ ! -e $pref/token ]]
unlink "$XDG_STATE_HOME/retro-terminal/snapshots/$snapshot/preferences/token"
printf '[]\n' > "$XDG_STATE_HOME/retro-terminal/snapshots/$snapshot/snapshot.json"
if python3 "$root/scripts/snapshot.py" restore "$snapshot" > "$work/restore-format.log" 2>&1; then
    echo 'Se restauró un manifiesto JSON inválido' >&2; exit 1
fi
incomplete=$(python3 "$root/scripts/snapshot.py" create | awk '{print $3}')
rm -- "$XDG_STATE_HOME/retro-terminal/snapshots/$incomplete/preferences/.managed"
if python3 "$root/scripts/snapshot.py" restore "$incomplete" > "$work/restore-incomplete.log" 2>&1; then
    echo 'Se restauró un respaldo incompleto' >&2; exit 1
fi
printf 'Validación de archivos, enlaces y permisos: OK\n'
