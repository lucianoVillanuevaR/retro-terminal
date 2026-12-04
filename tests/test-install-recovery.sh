#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
work=$(mktemp -d -t retro-install-recovery.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$work/bin"
RETRO_REAL_LN=$(command -v ln)
RETRO_REAL_MV=$(command -v mv)
export RETRO_REAL_LN RETRO_REAL_MV
cat > "$work/bin/ln" <<'SH'
#!/usr/bin/env bash
if [[ ${RETRO_FAIL_LN_DEST:-} == "${@: -1}" ]]; then exit 71; fi
if [[ ${RETRO_FAIL_LN_AFTER_DEST:-} == "${@: -1}" ]]; then
    "$RETRO_REAL_LN" "$@"
    exit 75
fi
exec "$RETRO_REAL_LN" "$@"
SH
cat > "$work/bin/mv" <<'SH'
#!/usr/bin/env bash
if [[ ${RETRO_FAIL_MV_SOURCE:-} == "${@: -2:1}" ]]; then exit 73; fi
if [[ ${RETRO_FAIL_SWAP_DEST:-} == "${@: -1}" ]]; then exit 74; fi
if [[ ${RETRO_FAIL_MV_DEST:-} == "${@: -1}" && ${@: -2:1} == *'/backups/'* ]]; then exit 72; fi
if [[ ${RETRO_FAIL_MV_AFTER_DEST:-} == "${@: -1}" && ${@: -2:1} == *'/backups/'* ]]; then
    "$RETRO_REAL_MV" "$@"
    exit 75
fi
exec "$RETRO_REAL_MV" "$@"
SH
chmod +x "$work/bin/ln" "$work/bin/mv"
export PATH="$work/bin:$PATH"

setup_xdg() {
    export HOME="$work/$1/home" XDG_CONFIG_HOME="$work/$1/config" XDG_DATA_HOME="$work/$1/data" XDG_STATE_HOME="$work/$1/state"
    mkdir -p "$HOME" "$XDG_CONFIG_HOME/fish/conf.d" "$XDG_DATA_HOME/fish"
    printf 'historial personal\n' > "$XDG_DATA_HOME/fish/fish_history"
    printf 'función personal\n' > "$XDG_CONFIG_HOME/fish/conf.d/personal.fish"
    printf 'configuración anterior\n' > "$XDG_CONFIG_HOME/fish/config.fish"
    mkdir -p "$XDG_STATE_HOME/retro-terminal/backups/manual-existing"
    printf 'respaldo anterior\n' > "$XDG_STATE_HOME/retro-terminal/backups/manual-existing/marker"
    python3 "$root/scripts/preferences.py" set prompt compact
}

check_personal() {
    [[ $(< "$XDG_CONFIG_HOME/retro-terminal/preferences/prompt") == compact ]]
    [[ $(< "$XDG_CONFIG_HOME/fish/conf.d/personal.fish") == 'función personal' ]]
    [[ $(< "$XDG_DATA_HOME/fish/fish_history") == 'historial personal' ]]
    [[ $(< "$XDG_STATE_HOME/retro-terminal/backups/manual-existing/marker") == 'respaldo anterior' ]]
}

check_managed_links() {
    [[ -f $XDG_STATE_HOME/retro-terminal/managed.tsv && ! -L $XDG_STATE_HOME/retro-terminal/managed.tsv ]]
    [[ $(stat -c %a "$XDG_STATE_HOME/retro-terminal/managed.tsv") == 600 ]]
    awk -F '\t' 'seen[$1]++ {exit 1}' "$XDG_STATE_HOME/retro-terminal/managed.tsv"
    while IFS=$'\t' read -r dest _; do
        [[ -L $dest && -e $dest ]] || return 1
    done < "$XDG_STATE_HOME/retro-terminal/managed.tsv"
}

backup_of_fish() {
    find "$XDG_STATE_HOME/retro-terminal/backups" -type f -path '*/fish/config.fish' -print -quit
}

# Fallo después de mover una ruta ajena al respaldo y antes de crear el enlace.
setup_xdg install
if RETRO_FAIL_LN_DEST="$XDG_CONFIG_HOME/fish/config.fish" "$root/install.sh" --core --replace > "$work/install-failure.log" 2>&1; then
    cat "$work/install-failure.log" >&2
    echo 'La instalación con fallo simulado debería fallar' >&2; exit 1
fi
backup=$(backup_of_fish)
[[ -f $backup && $(< "$backup") == 'configuración anterior' ]]
[[ ! -e $XDG_CONFIG_HOME/fish/config.fish ]]
awk -F '\t' -v dest="$XDG_CONFIG_HOME/fish/config.fish" -v backup="$backup" '$1 == dest && $2 == backup {found=1} END {exit !found}' "$XDG_STATE_HOME/retro-terminal/managed.tsv"
printf 'archivo nuevo ajeno\n' > "$XDG_CONFIG_HOME/fish/config.fish"
if "$root/install.sh" --core --replace > "$work/install-conflict.log" 2>&1; then
    echo 'No se debe reemplazar una ruta ajena durante una recuperación pendiente' >&2; exit 1
fi
[[ $(< "$XDG_CONFIG_HOME/fish/config.fish") == 'archivo nuevo ajeno' && -f $backup ]]
rm -- "$XDG_CONFIG_HOME/fish/config.fish"
"$root/install.sh" --core > "$work/install-retry.log"
[[ -L $XDG_CONFIG_HOME/fish/config.fish ]]
check_managed_links
"$root/install.sh" --uninstall > "$work/install-undo.log"
[[ $(< "$XDG_CONFIG_HOME/fish/config.fish") == 'configuración anterior' ]]
check_personal

# También se puede cancelar una instalación parcial y devolver el respaldo sin reintentarla.
setup_xdg install_abort
if RETRO_FAIL_LN_DEST="$XDG_CONFIG_HOME/fish/config.fish" "$root/install.sh" --core --replace > "$work/install-abort-failure.log" 2>&1; then
    echo 'El fallo simulado debería detener la instalación' >&2; exit 1
fi
"$root/install.sh" --uninstall > "$work/install-abort-undo.log"
[[ $(< "$XDG_CONFIG_HOME/fish/config.fish") == 'configuración anterior' ]]
[[ ! -e $XDG_STATE_HOME/retro-terminal/managed.tsv ]]
check_personal

# Si el enlace se crea y el proceso falla antes de completar el registro, el reintento lo reconoce.
setup_xdg link_record
if RETRO_FAIL_LN_AFTER_DEST="$XDG_CONFIG_HOME/retro-terminal/current" "$root/install.sh" --core --replace > "$work/link-record-failure.log" 2>&1; then
    echo 'El fallo posterior a ln debería detener la instalación' >&2; exit 1
fi
[[ -L $XDG_CONFIG_HOME/retro-terminal/current ]]
awk -F '\t' -v dest="$XDG_CONFIG_HOME/retro-terminal/current" '$1 == dest {found=1} END {exit !found}' "$XDG_STATE_HOME/retro-terminal/managed.tsv"
"$root/install.sh" --core --replace > "$work/link-record-retry.log"
check_managed_links
"$root/install.sh" --uninstall > "$work/link-record-undo.log"
check_personal

# Fallo al mover por primera vez el archivo ajeno: repetir usa el mismo respaldo.
setup_xdg backup_move
if RETRO_FAIL_MV_SOURCE="$XDG_CONFIG_HOME/fish/config.fish" "$root/install.sh" --core --replace > "$work/backup-move-failure.log" 2>&1; then
    echo 'El fallo al crear el respaldo debería detener la instalación' >&2; exit 1
fi
[[ $(< "$XDG_CONFIG_HOME/fish/config.fish") == 'configuración anterior' ]]
recorded_backup=$(awk -F '\t' -v dest="$XDG_CONFIG_HOME/fish/config.fish" '$1 == dest {print $2; exit}' "$XDG_STATE_HOME/retro-terminal/managed.tsv")
[[ -n $recorded_backup && ! -e $recorded_backup ]]
"$root/install.sh" --core --replace > "$work/backup-move-retry.log"
[[ -L $XDG_CONFIG_HOME/fish/config.fish && -f $recorded_backup ]]
"$root/install.sh" --uninstall > "$work/backup-move-undo.log"
[[ $(< "$XDG_CONFIG_HOME/fish/config.fish") == 'configuración anterior' ]]
check_personal

# Una sustitución fallida del enlace del tema no debe perder la selección anterior.
setup_xdg theme
mkdir -p "$work/old" "$work/new"
tar --exclude=.git --exclude=__pycache__ --exclude='*.pyc' -C "$root" -cf - . | tar -C "$work/old" -xf -
tar --exclude=.git --exclude=__pycache__ --exclude='*.pyc' -C "$root" -cf - . | tar -C "$work/new" -xf -
"$work/old/install.sh" --core --replace > "$work/theme-old-install.log"
python3 "$work/old/scripts/theme.py" amber > "$work/theme-amber.log"
if RETRO_FAIL_LN_DEST="$XDG_CONFIG_HOME/retro-terminal/current" RETRO_FAIL_SWAP_DEST="$XDG_CONFIG_HOME/retro-terminal/current" \
    "$work/new/install.sh" --core --replace > "$work/theme-migrate-failure.log" 2>&1; then
    echo 'La sustitución simulada del tema debería fallar' >&2; exit 1
fi
[[ -L $XDG_CONFIG_HOME/retro-terminal/current ]]
[[ $(readlink "$XDG_CONFIG_HOME/retro-terminal/current") == "$work/old/themes/retro-amber" ]]
"$work/new/install.sh" --core --replace > "$work/theme-migrate-retry.log"
[[ $(readlink "$XDG_CONFIG_HOME/retro-terminal/current") == "$work/new/themes/retro-amber" ]]
"$work/new/install.sh" --uninstall > "$work/theme-migrate-undo.log"
check_personal

# Fallo al devolver un respaldo durante la desinstalación; repetir debe terminarla.
setup_xdg uninstall
"$root/install.sh" --core --replace > "$work/uninstall-install.log"
backup=$(backup_of_fish)
if RETRO_FAIL_MV_DEST="$XDG_CONFIG_HOME/fish/config.fish" "$root/install.sh" --uninstall > "$work/uninstall-failure.log" 2>&1; then
    echo 'La desinstalación con fallo simulado debería fallar' >&2; exit 1
fi
[[ -f $backup && -f $XDG_STATE_HOME/retro-terminal/managed.tsv ]]
"$root/install.sh" --uninstall > "$work/uninstall-retry.log"
[[ $(< "$XDG_CONFIG_HOME/fish/config.fish") == 'configuración anterior' ]]
[[ ! -e $XDG_STATE_HOME/retro-terminal/managed.tsv ]]
check_personal

# Si mv termina pero el proceso falla antes de actualizar el manifiesto, el reintento cierra la operación.
setup_xdg uninstall_after_move
"$root/install.sh" --core --replace > "$work/uninstall-after-install.log"
if RETRO_FAIL_MV_AFTER_DEST="$XDG_CONFIG_HOME/fish/config.fish" "$root/install.sh" --uninstall > "$work/uninstall-after-failure.log" 2>&1; then
    echo 'El fallo posterior a mv debería detener la desinstalación' >&2; exit 1
fi
[[ $(< "$XDG_CONFIG_HOME/fish/config.fish") == 'configuración anterior' ]]
[[ -f $XDG_STATE_HOME/retro-terminal/managed.tsv ]]
"$root/install.sh" --uninstall > "$work/uninstall-after-retry.log"
[[ ! -e $XDG_STATE_HOME/retro-terminal/managed.tsv ]]
check_personal

# Una ruta modificada por el usuario se conserva, junto con su respaldo y registro.
setup_xdg modified
"$root/install.sh" --core --replace > "$work/modified-install.log"
backup=$(backup_of_fish)
rm -- "$XDG_CONFIG_HOME/fish/config.fish"
printf 'edición personal\n' > "$XDG_CONFIG_HOME/fish/config.fish"
if "$root/install.sh" --uninstall > "$work/modified-uninstall.log"; then
    echo 'La desinstalación parcial debería informar la ruta conservada' >&2; exit 1
fi
[[ $(< "$XDG_CONFIG_HOME/fish/config.fish") == 'edición personal' && -f $backup ]]
awk -F '\t' -v dest="$XDG_CONFIG_HOME/fish/config.fish" '$1 == dest {found=1} END {exit !found}' "$XDG_STATE_HOME/retro-terminal/managed.tsv"
[[ $(wc -l < "$XDG_STATE_HOME/retro-terminal/managed.tsv") -eq 1 ]]
rm -- "$XDG_CONFIG_HOME/fish/config.fish"
"$root/install.sh" --uninstall > "$work/modified-retry.log"
[[ $(< "$XDG_CONFIG_HOME/fish/config.fish") == 'configuración anterior' ]]
[[ ! -e $XDG_STATE_HOME/retro-terminal/managed.tsv ]]
check_personal
printf 'Recuperación de instalación y desinstalación: OK\n'
