#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"
action=${1:-}
profile=RetroTerminal.profile
config=$CONFIG_HOME/konsolerc
previous=$STATE_DIR/konsole-default-profile.previous
backup=$STATE_DIR/konsolerc.before-retro-profile
sentinel=__RETRO_PROFILE_ABSENT__
[[ $action == set || $action == restore ]] || fail 'Uso: konsole-default-profile.sh set|restore'
command -v kreadconfig6 >/dev/null || fail 'Falta kreadconfig6 para gestionar el perfil predeterminado de Konsole.'
command -v kwriteconfig6 >/dev/null || fail 'Falta kwriteconfig6 para gestionar el perfil predeterminado de Konsole.'
[[ ! -L $config && ! -L $previous && ! -L $backup ]] || fail 'Configuración Konsole enlazada inesperadamente.'
current=$(kreadconfig6 --file konsolerc --group 'Desktop Entry' --key DefaultProfile --default "$sentinel")
if [[ $action == set ]]; then
    [[ -L $DATA_HOME/konsole/$profile && -f $DATA_HOME/konsole/$profile ]] || fail 'Instala antes el perfil RetroTerminal de Konsole.'
    if [[ -f $previous && $current != "$profile" ]]; then
        fail 'El perfil predeterminado cambió fuera de Retro Terminal; se conserva.'
    fi
    if [[ $current == "$profile" ]]; then
        log 'Perfil predeterminado de Konsole ya es RetroTerminal.'
        exit
    fi
    if (( DRY_RUN )); then log 'DRY-RUN: establecer RetroTerminal como perfil predeterminado de Konsole'; exit; fi
    mkdir -p -- "$STATE_DIR"
    chmod 700 -- "$STATE_DIR"
    if [[ ! -f $previous ]]; then
        [[ ! -e $config || -f $config ]] || fail 'konsolerc no es un archivo regular.'
        [[ ! -e $config || -e $backup ]] || cp -a -- "$config" "$backup"
        printf '%s\n' "$current" > "$previous"
        chmod 600 -- "$previous"
    fi
    kwriteconfig6 --file konsolerc --group 'Desktop Entry' --key DefaultProfile --notify "$profile"
    log 'Konsole abrirá RetroTerminal en ventanas y pestañas nuevas.'
else
    [[ -f $previous ]] || { log 'No hay perfil predeterminado gestionado para restaurar.'; exit; }
    [[ $current == "$profile" ]] || fail 'El perfil predeterminado cambió; se conserva.'
    if (( DRY_RUN )); then log 'DRY-RUN: restaurar perfil predeterminado anterior de Konsole'; exit; fi
    old=$(< "$previous")
    if [[ $old == "$sentinel" ]]; then
        kwriteconfig6 --file konsolerc --group 'Desktop Entry' --key DefaultProfile --delete --notify ''
    else
        kwriteconfig6 --file konsolerc --group 'Desktop Entry' --key DefaultProfile --notify "$old"
    fi
    rm -- "$previous"
    log 'Perfil predeterminado anterior de Konsole restaurado.'
fi
