#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "$0")/common.sh"
action=${1:-}
file=$CONFIG_HOME/xfce4/helpers.rc
backup=$STATE_DIR/xfce-helpers.rc.before
marker=$STATE_DIR/xfce-terminal-created
if [[ ${XDG_CURRENT_DESKTOP:-} != *XFCE* ]]; then
    fail 'Esta opción admite XFCE. En KDE/Hyprland configura el atajo del lanzador de terminal desde el escritorio.'
fi
if [[ $action == set ]]; then
    command -v kitty >/dev/null || fail 'Kitty no está instalado.'
    [[ -f /usr/share/xfce4/helpers/kitty.desktop ]] || fail 'Falta el helper de Kitty para XFCE.'
    [[ -e $backup || -e $marker ]] && { log 'Terminal XFCE ya gestionada.'; exit; }
    if [[ -e $file ]]; then run mkdir -p -- "$STATE_DIR"; run cp -a -- "$file" "$backup";
    else run mkdir -p -- "$STATE_DIR"; run touch "$marker"; fi
    if (( DRY_RUN )); then log "DRY-RUN: establecer Kitty en $file"; exit; fi
    mkdir -p -- "$(dirname -- "$file")"
    python3 - "$file" <<'PY'
import configparser,pathlib,sys
p=pathlib.Path(sys.argv[1]);c=configparser.ConfigParser(interpolation=None);c.optionxform=str
if p.exists(): c.read(p)
if not c.has_section('Default Applications'): c.add_section('Default Applications')
c.set('Default Applications','TerminalEmulator','kitty')
with p.open('w') as f: c.write(f)
PY
    log 'Kitty establecida como terminal preferida de XFCE.'
elif [[ $action == restore ]]; then
    [[ -e $backup || -e $marker ]] || fail 'No hay cambio de terminal gestionado.'
    if [[ -f $file ]] && ! grep -Eq '^TerminalEmulator[[:space:]]*=[[:space:]]*kitty[[:space:]]*$' "$file"; then fail 'La preferencia cambió; se conserva la configuración actual.'; fi
    if [[ -e $backup ]]; then run mv -- "$backup" "$file"; else run rm -- "$file"; fi
    [[ -e $marker ]] && run rm -- "$marker"
    log 'Preferencia anterior restaurada.'
else
    fail 'Uso: default-terminal.sh set|restore'
fi
