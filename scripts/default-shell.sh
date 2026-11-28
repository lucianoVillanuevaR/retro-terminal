#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"
source "$ROOT/scripts/shell-path.sh"
action=${1:-}
state=$STATE_DIR/login-shell-previous
user=$(id -un)
current=$(getent passwd "$user" | awk -F: '{print $7}' || true)
[[ -n $current ]] || fail 'No se pudo leer la shell de login.'
fish=$(command -v fish || true)
case $action in
    set)
        [[ -n $fish ]] || fail 'Fish no está instalado.'
        [[ $("$fish" --version 2>/dev/null) == fish,\ version* ]] || fail "El ejecutable detectado no es Fish: $fish"
        registered_shell "$fish" /etc/shells || fail "Fish no figura en /etc/shells ni tiene ruta equivalente registrada: $fish"
        fish=$REPLY
        registered_shell "$current" /etc/shells || fail "La shell anterior no figura en /etc/shells ni tiene ruta equivalente registrada: $current"
        previous=$REPLY
        if [[ -e $state || -L $state ]]; then
            same_shell "$current" "$fish" || fail 'La shell cambió desde la selección gestionada; revisa antes de continuar.'
            log 'Fish ya es la shell de login gestionada.'; exit
        fi
        if same_shell "$current" "$fish"; then log 'Fish ya es la shell de login.'; exit; fi
        if (( DRY_RUN )); then log "DRY-RUN: chsh -s $fish $user (anterior: $current)"; exit; fi
        [[ ! -L $STATE_DIR && ! -L $state ]] || fail 'El estado de shell contiene un enlace simbólico inesperado.'
        chsh -s "$fish" "$user"
        mkdir -p -- "$STATE_DIR"
        chmod 700 -- "$STATE_DIR"
        (umask 077; printf '%s\n%s\n' "$previous" "$fish" > "$state")
        log 'Fish establecida como shell de login. Abre una nueva sesión para usarla.'
        ;;
    restore)
        [[ -f $state ]] || fail 'No hay cambio de shell gestionado.'
        { IFS= read -r previous; IFS= read -r selected; } < "$state"
        same_shell "$current" "$selected" || fail 'La shell de login cambió; se conserva la configuración actual.'
        registered_shell "$previous" /etc/shells || fail "La shell anterior ya no figura en /etc/shells ni tiene ruta equivalente registrada: $previous"
        previous=$REPLY
        if (( DRY_RUN )); then log "DRY-RUN: chsh -s $previous $user"; exit; fi
        chsh -s "$previous" "$user"
        rm -- "$state"
        log 'Shell de login anterior restaurada. Abre una nueva sesión para usarla.'
        ;;
    *) fail 'Uso: default-shell.sh set|restore' ;;
esac
