#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "$0")/common.sh"
action=${1:-}
file=$CONFIG_HOME/xfce4/helpers.rc
backup=$STATE_DIR/xfce-helpers.rc.before
marker=$STATE_DIR/xfce-terminal-created
if [[ ${XDG_CURRENT_DESKTOP:-} == *KDE* ]]; then
    command -v kwriteconfig6 >/dev/null || fail 'KDE requiere kwriteconfig6.'
    command -v kreadconfig6 >/dev/null || fail 'KDE requiere kreadconfig6.'
    kde_file=$CONFIG_HOME/kdeglobals
    kde_state=$STATE_DIR/kde-terminal-previous
    kde_backup=$STATE_DIR/kdeglobals.before
    sentinel=__RETRO_TERMINAL_KEY_ABSENT__
    if [[ $action == set ]]; then
        command -v kitty >/dev/null || fail 'Kitty no está instalado.'
        [[ -f /usr/share/applications/kitty.desktop ]] || fail 'Falta kitty.desktop.'
        [[ -e $kde_state ]] && { log 'Terminal KDE ya gestionada.'; exit; }
        old_app=$(kreadconfig6 --file kdeglobals --group General --key TerminalApplication --default "$sentinel")
        old_service=$(kreadconfig6 --file kdeglobals --group General --key TerminalService --default "$sentinel")
        if (( DRY_RUN )); then log 'DRY-RUN: establecer Kitty como terminal KDE'; exit; fi
        mkdir -p -- "$STATE_DIR"
        [[ -e $kde_file ]] && cp -a -- "$kde_file" "$kde_backup"
        printf '%s\n%s\n' "$old_app" "$old_service" > "$kde_state"
        chmod 600 "$kde_state"
        kwriteconfig6 --file kdeglobals --group General --key TerminalApplication --notify kitty
        kwriteconfig6 --file kdeglobals --group General --key TerminalService --notify kitty.desktop
        log 'Kitty establecida como terminal preferida de KDE.'
    elif [[ $action == restore ]]; then
        [[ -f $kde_state ]] || fail 'No hay cambio de terminal KDE gestionado.'
        [[ $(kreadconfig6 --file kdeglobals --group General --key TerminalApplication) == kitty ]] || fail 'La terminal KDE cambió; se conserva la configuración actual.'
        [[ $(kreadconfig6 --file kdeglobals --group General --key TerminalService) == kitty.desktop ]] || fail 'El servicio KDE cambió; se conserva la configuración actual.'
        if (( DRY_RUN )); then log 'DRY-RUN: restaurar terminal KDE'; exit; fi
        { IFS= read -r old_app; IFS= read -r old_service; } < "$kde_state"
        if [[ $old_app == "$sentinel" ]]; then kwriteconfig6 --file kdeglobals --group General --key TerminalApplication --delete --notify '';
        else kwriteconfig6 --file kdeglobals --group General --key TerminalApplication --notify "$old_app"; fi
        if [[ $old_service == "$sentinel" ]]; then kwriteconfig6 --file kdeglobals --group General --key TerminalService --delete --notify '';
        else kwriteconfig6 --file kdeglobals --group General --key TerminalService --notify "$old_service"; fi
        rm -- "$kde_state"
        log 'Preferencia KDE anterior restaurada.'
    else fail 'Uso: default-terminal.sh set|restore'; fi
    exit
fi
if [[ ${XDG_CURRENT_DESKTOP:-} != *XFCE* ]]; then
    fail 'Esta opción admite XFCE y KDE. En Hyprland configura el atajo del terminal en tu compositor.'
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
