#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "$0")/common.sh"
action=${1:-}
choice=${2:-}
if [[ $action == set && -z $choice ]]; then
    choice=$(python3 "$ROOT/scripts/preferences.py" get emulator)
    choice=${choice:-kitty}
fi
if [[ $action == set && $choice != kitty && $choice != konsole && $choice != xfce && $choice != alacritty && $choice != ghostty && $choice != wezterm ]]; then
    fail 'Emulador no compatible con esta opción.'
fi
file=$CONFIG_HOME/xfce4/helpers.rc
backup=$STATE_DIR/xfce-helpers.rc.before
marker=$STATE_DIR/xfce-terminal-created
xfce_choice=$STATE_DIR/xfce-terminal-choice
if [[ ${XDG_CURRENT_DESKTOP:-} == *KDE* ]]; then
    if [[ $action == set && $choice != kitty && $choice != konsole ]]; then fail 'KDE admite kitty o konsole.'; fi
    command -v kwriteconfig6 >/dev/null || fail 'KDE requiere kwriteconfig6.'
    command -v kreadconfig6 >/dev/null || fail 'KDE requiere kreadconfig6.'
    kde_file=$CONFIG_HOME/kdeglobals
    kde_state=$STATE_DIR/kde-terminal-previous
    kde_choice=$STATE_DIR/kde-terminal-choice
    kde_backup=$STATE_DIR/kdeglobals.before
    sentinel=__RETRO_TERMINAL_KEY_ABSENT__
    [[ ! -L $kde_state && ! -L $kde_choice && ! -L $kde_file && ! -L $kde_backup ]] || fail 'Estado KDE enlazado inesperadamente.'
    if [[ $action == set ]]; then
        command -v "$choice" >/dev/null || fail "$choice no está instalado."
        service=kitty.desktop
        [[ $choice == konsole ]] && service=org.kde.konsole.desktop
        [[ -f /usr/share/applications/$service ]] || fail "Falta $service."
        if [[ -f $kde_state ]]; then
            managed_choice=kitty
            [[ -f $kde_choice ]] && managed_choice=$(< "$kde_choice")
            old_service=kitty.desktop
            [[ $managed_choice == konsole ]] && old_service=org.kde.konsole.desktop
            [[ $(kreadconfig6 --file kdeglobals --group General --key TerminalApplication) == "$managed_choice" &&
               $(kreadconfig6 --file kdeglobals --group General --key TerminalService) == "$old_service" ]] ||
                fail 'La terminal KDE cambió fuera de Retro Terminal; se conserva.'
            [[ $managed_choice != "$choice" ]] || { log "Terminal KDE ya gestionada: $choice."; exit; }
        fi
        old_app=$(kreadconfig6 --file kdeglobals --group General --key TerminalApplication --default "$sentinel")
        old_service=$(kreadconfig6 --file kdeglobals --group General --key TerminalService --default "$sentinel")
        if (( DRY_RUN )); then log "DRY-RUN: establecer $choice como terminal KDE"; exit; fi
        mkdir -p -- "$STATE_DIR"
        if [[ ! -f $kde_state ]]; then
            [[ -e $kde_file ]] && cp -a -- "$kde_file" "$kde_backup"
            printf '%s\n%s\n' "$old_app" "$old_service" > "$kde_state"
            chmod 600 "$kde_state"
        fi
        kwriteconfig6 --file kdeglobals --group General --key TerminalApplication --notify "$choice"
        kwriteconfig6 --file kdeglobals --group General --key TerminalService --notify "$service"
        printf '%s\n' "$choice" > "$kde_choice"
        chmod 600 "$kde_choice"
        log "$choice establecida como terminal preferida de KDE."
    elif [[ $action == restore ]]; then
        [[ -f $kde_state ]] || fail 'No hay cambio de terminal KDE gestionado.'
        managed_choice=kitty
        [[ -f $kde_choice ]] && managed_choice=$(< "$kde_choice")
        service=kitty.desktop
        [[ $managed_choice == konsole ]] && service=org.kde.konsole.desktop
        [[ $(kreadconfig6 --file kdeglobals --group General --key TerminalApplication) == "$managed_choice" ]] || fail 'La terminal KDE cambió; se conserva la configuración actual.'
        [[ $(kreadconfig6 --file kdeglobals --group General --key TerminalService) == "$service" ]] || fail 'El servicio KDE cambió; se conserva la configuración actual.'
        if (( DRY_RUN )); then log 'DRY-RUN: restaurar terminal KDE'; exit; fi
        { IFS= read -r old_app; IFS= read -r old_service; } < "$kde_state"
        if [[ $old_app == "$sentinel" ]]; then kwriteconfig6 --file kdeglobals --group General --key TerminalApplication --delete --notify '';
        else kwriteconfig6 --file kdeglobals --group General --key TerminalApplication --notify "$old_app"; fi
        if [[ $old_service == "$sentinel" ]]; then kwriteconfig6 --file kdeglobals --group General --key TerminalService --delete --notify '';
        else kwriteconfig6 --file kdeglobals --group General --key TerminalService --notify "$old_service"; fi
        rm -- "$kde_state"
        [[ -f $kde_choice ]] && rm -- "$kde_choice"
        log 'Preferencia KDE anterior restaurada.'
    else fail 'Uso: default-terminal.sh set|restore'; fi
    exit
fi
if [[ ${XDG_CURRENT_DESKTOP:-} != *XFCE* ]]; then
    fail 'Esta opción admite XFCE y KDE. En Hyprland configura el atajo del terminal en tu compositor.'
fi
if [[ $action == set ]]; then
    case $choice in xfce) helper=xfce4-terminal;; *) helper=$choice;; esac
    command -v "$helper" >/dev/null || fail "$helper no está instalado."
    [[ -f /usr/share/xfce4/helpers/$helper.desktop ]] || fail "Falta el helper de $helper para XFCE."
    [[ ! -L $file && ! -L $backup && ! -L $marker && ! -L $xfce_choice ]] || fail 'Estado XFCE enlazado inesperadamente.'
    if [[ -e $backup || -e $marker ]]; then
        old_choice=kitty
        [[ -f $xfce_choice ]] && old_choice=$(< "$xfce_choice")
        current_choice=$(python3 - "$file" <<'PY'
import configparser,sys
c=configparser.ConfigParser(interpolation=None)
c.read(sys.argv[1]);print(c.get('Default Applications','TerminalEmulator',fallback=''))
PY
        )
        [[ $current_choice == "$old_choice" ]] || fail 'La terminal XFCE cambió fuera de Retro Terminal; se conserva.'
        [[ $old_choice != "$helper" ]] || { log "Terminal XFCE ya gestionada: $helper."; exit; }
    else
    if [[ -e $file ]]; then run mkdir -p -- "$STATE_DIR"; run cp -a -- "$file" "$backup";
    else run mkdir -p -- "$STATE_DIR"; run touch "$marker"; fi
    fi
    if (( DRY_RUN )); then log "DRY-RUN: establecer $helper en $file"; exit; fi
    mkdir -p -- "$(dirname -- "$file")"
    python3 - "$file" "$helper" <<'PY'
import configparser,pathlib,sys
p=pathlib.Path(sys.argv[1]);c=configparser.ConfigParser(interpolation=None);c.optionxform=str
if p.exists(): c.read(p)
if not c.has_section('Default Applications'): c.add_section('Default Applications')
c.set('Default Applications','TerminalEmulator',sys.argv[2])
with p.open('w') as f: c.write(f)
PY
    printf '%s\n' "$helper" > "$xfce_choice"
    chmod 600 "$xfce_choice"
    log "$helper establecida como terminal preferida de XFCE."
elif [[ $action == restore ]]; then
    [[ -e $backup || -e $marker ]] || fail 'No hay cambio de terminal gestionado.'
    managed_choice=kitty
    [[ -f $xfce_choice ]] && managed_choice=$(< "$xfce_choice")
    if [[ -f $file ]] && ! grep -Eq "^TerminalEmulator[[:space:]]*=[[:space:]]*${managed_choice}[[:space:]]*$" "$file"; then fail 'La preferencia cambió; se conserva la configuración actual.'; fi
    if [[ -e $backup ]]; then run mv -- "$backup" "$file"; else run rm -- "$file"; fi
    [[ -e $marker ]] && run rm -- "$marker"
    [[ -e $xfce_choice ]] && run rm -- "$xfce_choice"
    log 'Preferencia anterior restaurada.'
else
    fail 'Uso: default-terminal.sh set|restore'
fi
