#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"
check_recovery_pending() {
    if [[ -e $STATE_DIR/recovery-pending || -L $STATE_DIR/recovery-pending ]]; then
        fail 'Operación pendiente: ejecuta primero retro-restore --recover y después retro-update --recover si hay actualización pendiente.'
    fi
}
action=${1:---apply}
[[ $action == --apply || $action == --check || $action == --dry-run || $action == --recover || $action == --migrate-manifest ]] || fail 'Uso: retro-update [--check|--apply|--recover|--migrate-manifest [--dry-run]]'
if [[ $action == --migrate-manifest ]]; then
    [[ $# == 1 || ( $# == 2 && $2 == --dry-run ) ]] || fail 'Uso: retro-update --migrate-manifest [--dry-run]'
    if [[ $# == 1 ]] && ! python3 "$ROOT/scripts/lifecycle_lock.py" held; then
        exec python3 "$ROOT/scripts/lifecycle_lock.py" run -- "$ROOT/scripts/update.sh" "$@"
    fi
    check_recovery_pending
    if [[ $# == 2 ]]; then python3 "$ROOT/scripts/manifest.py" migrate --dry-run
    else python3 "$ROOT/scripts/manifest.py" migrate; fi
    exit
fi
if [[ $action == --apply || $action == --recover ||
      ( ( $action == --dry-run || $action == --check ) &&
        ( -e $STATE_DIR/lifecycle.lock || -L $STATE_DIR/lifecycle.lock ) ) ]]; then
    if ! python3 "$ROOT/scripts/lifecycle_lock.py" held; then
        lock_action=run
        [[ $action == --dry-run || $action == --check ]] && lock_action=dry-run
        exec python3 "$ROOT/scripts/lifecycle_lock.py" "$lock_action" -- "$ROOT/scripts/update.sh" "$@"
    fi
fi
check_recovery_pending
manifest_validate_if_present
python3 "$ROOT/scripts/preferences.py" check-schema >/dev/null
command -v git >/dev/null || fail 'Git es necesario para actualizar.'
[[ -d $ROOT/.git ]] || fail 'El repositorio no es un clon Git.'
[[ $(git -C "$ROOT" branch --show-current) == main ]] || fail 'Actualiza desde la rama main.'
pending=$STATE_DIR/update-pending
[[ ! -L $pending ]] || fail 'El marcador de actualización es un enlace inesperado.'
if [[ -e $pending ]]; then
    [[ -f $pending && $(stat -c %s -- "$pending") -le 128 ]] || fail 'Marcador de actualización inválido.'
    identifier=$(< "$pending")
    [[ $identifier =~ ^[0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}$ ]] || fail 'Marcador de actualización inválido.'
    if [[ $action == --recover ]]; then
        python3 "$ROOT/scripts/snapshot.py" restore "$identifier" --update-recovery
        python3 "$ROOT/scripts/atomic_state.py" clear-pending
        log 'Configuraciones recuperadas tras actualización interrumpida.'
        exit
    fi
    fail "Actualización incompleta. Ejecuta retro-update --recover (respaldo $identifier)."
fi
[[ $action != --recover ]] || fail 'No hay actualización interrumpida.'
dirty=$(git -C "$ROOT" status --porcelain --untracked-files=all)
if [[ -n $dirty ]]; then
    if [[ $action == --apply ]]; then
        fail 'Hay cambios locales; no se sobrescriben. Revísalos antes de actualizar.'
    fi
    log 'Hay cambios locales; se comprobarán actualizaciones sin aplicarlas.'
fi
[[ -f $MANIFEST ]] || fail 'No hay instalación gestionada para actualizar.'
git -C "$ROOT" remote get-url origin >/dev/null || fail 'Falta el remoto origin.'
git -C "$ROOT" fetch --no-tags origin main
remote=$(git -C "$ROOT" rev-parse FETCH_HEAD)
local_head=$(git -C "$ROOT" rev-parse HEAD)
if [[ $remote == "$local_head" ]]; then
    log 'Retro Terminal ya está actualizado.'
    exit
fi
git -C "$ROOT" merge-base --is-ancestor HEAD FETCH_HEAD || fail 'La rama remota ha divergido; se requiere revisión manual.'
count=$(git -C "$ROOT" rev-list --count HEAD..FETCH_HEAD)
log "Actualización fast-forward disponible: $count commit(s)."
if [[ $action == --check || $action == --dry-run ]]; then
    log 'No se aplicaron cambios.'
    exit
fi
mode=$(python3 "$ROOT/scripts/preferences.py" get mode)
if [[ -z $mode ]]; then
    if [[ -L $CONFIG_HOME/fastfetch/config.jsonc ]]; then mode=full; else mode=minimal; fi
fi
emulators=()
for name in kitty konsole alacritty ghostty wezterm xfce; do
    emulator_files "$name"
    read -r -a files <<< "$REPLY"
    for file in "${files[@]}"; do
        config_dest "$file"
        if managed_target "$REPLY"; then emulators+=("$name"); break; fi
    done
done
((${#emulators[@]})) || emulators=(none)
snapshot=$(python3 "$ROOT/scripts/snapshot.py" create --label pre-update)
log "$snapshot"
identifier=${snapshot##* }
umask 077
python3 "$ROOT/scripts/atomic_state.py" pending "$identifier"
trap 'code=$?; if (( code != 0 )); then log "Actualización interrumpida. Usa retro-update --recover (respaldo $identifier)."; fi' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
git -C "$ROOT" merge --ff-only FETCH_HEAD
args=(--config-only)
[[ $mode == minimal ]] && args+=(--minimal)
for name in "${emulators[@]}"; do
    RETRO_PRESERVE_SELECTION=1 "$ROOT/install.sh" "${args[@]}" --emulator "$name"
done
python3 "$ROOT/scripts/atomic_state.py" clear-pending
trap - EXIT INT TERM
log "Retro Terminal actualizado a $(cat "$ROOT/VERSION"). Tema, emulador y preferencias conservados."
