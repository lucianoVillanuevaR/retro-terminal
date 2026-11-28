#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"
action=${1:-}
state=$STATE_DIR/login-shell-previous
user=$(id -un)
current=$(getent passwd "$user" | awk -F: '{print $7}' || true)
[[ -n $current ]] || fail 'No se pudo leer la shell de login.'
fish=$(command -v fish || true)
case $action in
    set)
        [[ -n $fish ]] || fail 'Fish no está instalado.'
        grep -Fxq -- "$fish" /etc/shells || fail "Fish no figura en /etc/shells: $fish"
        grep -Fxq -- "$current" /etc/shells || fail "La shell anterior no figura en /etc/shells: $current"
        if [[ -e $state || -L $state ]]; then
            [[ $current == "$fish" ]] || fail 'La shell cambió desde la selección gestionada; revisa antes de continuar.'
            log 'Fish ya es la shell de login gestionada.'; exit
        fi
        [[ $current != "$fish" ]] || { log 'Fish ya es la shell de login.'; exit; }
        if (( DRY_RUN )); then log "DRY-RUN: chsh -s $fish $user (anterior: $current)"; exit; fi
        [[ ! -L $STATE_DIR && ! -L $state ]] || fail 'El estado de shell contiene un enlace simbólico inesperado.'
        chsh -s "$fish" "$user"
        mkdir -p -- "$STATE_DIR"
        chmod 700 -- "$STATE_DIR"
        (umask 077; printf '%s\n%s\n' "$current" "$fish" > "$state")
        log 'Fish establecida como shell de login. Abre una nueva sesión para usarla.'
        ;;
    restore)
        [[ -f $state ]] || fail 'No hay cambio de shell gestionado.'
        { IFS= read -r previous; IFS= read -r selected; } < "$state"
        [[ $current == "$selected" ]] || fail 'La shell de login cambió; se conserva la configuración actual.'
        grep -Fxq -- "$previous" /etc/shells || fail "La shell anterior no figura en /etc/shells: $previous"
        if (( DRY_RUN )); then log "DRY-RUN: chsh -s $previous $user"; exit; fi
        chsh -s "$previous" "$user"
        rm -- "$state"
        log 'Shell de login anterior restaurada. Abre una nueva sesión para usarla.'
        ;;
    *) fail 'Uso: default-shell.sh set|restore' ;;
esac
