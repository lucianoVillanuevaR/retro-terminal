#!/usr/bin/env bash
set -euo pipefail
# shellcheck source=scripts/common.sh
source "$(dirname -- "${BASH_SOURCE[0]}")/scripts/common.sh"
# shellcheck source=scripts/packages.sh
source "$ROOT/scripts/packages.sh"
# shellcheck source=scripts/emulators.sh
source "$ROOT/scripts/emulators.sh"
original_args=("$@")
usage() {
cat <<'HELP'
Uso: ./install.sh [--core|--minimal|--full|--config-only|--check|--doctor|--backup|--restore|--uninstall] [--emulator kitty|konsole|alacritty|ghostty|wezterm|xfce|none] [--detect-emulators] [--dry-run] [--replace] [--packages] [--theme NOMBRE] [--set-default-shell|--restore-default-shell] [--set-default-terminal [EMULADOR]|--restore-default-terminal]
Sin argumentos: menú interactivo.
--replace respalda y sustituye configuraciones existentes.
--packages autoriza instalar paquetes disponibles mediante sudo (solo el gestor usa privilegios).
--core instala solo el núcleo funcional. --minimal y --full recomiendan Kitty por defecto.
--emulator selecciona una integración; none omite todas. --detect-emulators solo consulta PATH.
--set-default-shell usa chsh de forma voluntaria; --restore-default-shell recupera la shell anterior.
--set-default-terminal usa el emulador elegido (o uno explícito) y conserva la preferencia previa.
HELP
}
mode='' ; config_only=0; theme_choice=''; emulator=''; emulator_explicit=0; terminal_choice=''
while (($#)); do
    case $1 in
        --help|-h) usage; exit;;
        --dry-run) DRY_RUN=1;;
        --minimal) mode=minimal;;
        --core) mode=minimal; emulator=none; emulator_explicit=1;;
        --full) mode=full;;
        --config-only) mode=full; config_only=1;;
        --check) mode=check;;
        --doctor) mode=doctor;;
        --backup) mode=backup;;
        --restore) mode=restore;;
        --uninstall) mode=uninstall;;
        --replace) REPLACE=1;;
        --packages) INSTALL_PACKAGES=1;;
        --emulator) [[ $# -ge 2 ]] || fail 'Falta nombre de emulador'; emulator=$2; emulator_explicit=1; shift;;
        --detect-emulators) mode=detect;;
        --theme) [[ $# -ge 2 ]] || fail 'Falta nombre de tema'; theme_choice=$2; shift;;
        --set-default-terminal)
            mode=terminal-set
            if [[ $# -ge 2 && $2 != --* ]]; then terminal_choice=$2; shift; fi
            ;;
        --restore-default-terminal) mode=terminal-restore;;
        --set-default-shell) mode=shell-set;;
        --restore-default-shell) mode=shell-restore;;
        *) fail "Argumento desconocido: $1";;
    esac
    shift
done
if [[ -n $theme_choice && -z $mode ]]; then mode=theme; fi
if [[ -n $theme_choice ]]; then
    case $theme_choice in dark|amber|forest|midnight) ;; list) [[ $mode == theme ]] || fail 'Tema list solo admite consulta.' ;; *) fail 'Tema inválido (dark, amber, forest, midnight o list)' ;; esac
    [[ $mode == theme || $mode == minimal || $mode == full ]] || fail '--theme solo admite instalación o selección de tema.'
fi
if [[ -z $mode ]]; then
    menu_width=${COLUMNS:-80}
    [[ $menu_width =~ ^[0-9]+$ ]] || menu_width=80
    (( menu_width > 60 )) && menu_width=60
    (( menu_width < 24 )) && menu_width=24
    printf -v menu_rule '%*s' "$menu_width" ''
    if (( menu_width < 30 )); then
        printf 'Retro / Instalación\n'
    else
        printf 'Retro Terminal / Instalación\n'
    fi
    printf '%s\n' "${menu_rule// /-}"
    printf 'Emuladores detectados:\n'
    if (( menu_width < 32 )); then
        for detected in kitty konsole alacritty ghostty wezterm xfce; do
            emulator_command "$detected"
            if command -v "$REPLY" >/dev/null 2>&1; then
                printf '%s: sí\n' "$detected"
            else
                printf '%s: no\n' "$detected"
            fi
        done
    else
        list_emulators
    fi
    if (( menu_width < 52 )); then
        printf '%s\n' \
        '1. Completa' '2. Mínima' '3. Núcleo' '4. Configuraciones' \
        '5. Tema' '6. Respaldo' '7. Restaurar' '8. Verificar' \
        '9. Desinstalar' '0. Cancelar'
    else
        printf '%s\n' \
        '1. Completa          Núcleo e integraciones opcionales' \
        '2. Mínima            Núcleo y emulador seleccionado' \
        '3. Núcleo            Fish y Starship sin emulador' \
        '4. Configuraciones   Aplicar sin instalar paquetes' \
        '5. Tema              Elegir paleta integrada' \
        '6. Respaldo          Guardar configuraciones gestionadas' \
        '7. Restaurar         Recuperar configuraciones' \
        '8. Verificar         Diagnosticar instalación' \
        '9. Desinstalar       Retirar enlaces gestionados' \
        '0. Cancelar'
    fi
    printf 'Opción: '
    read -r choice || exit 0
    case $choice in
        1) mode=full;; 2) mode=minimal;; 3) mode=minimal; emulator=none; emulator_explicit=1;; 4) mode=full; config_only=1;;
        5) printf 'Tema (dark/amber/forest/midnight, Enter para cancelar): '; read -r theme_choice || exit 0; [[ -n $theme_choice ]] || exit 0; mode=theme;;
        6) mode=backup;; 7) mode=restore;; 8) mode=check;; 9) mode=uninstall;;
        0) exit;; *) fail 'Opción inválida';;
    esac
    if [[ ( $mode == full || $mode == minimal ) && $choice != 3 ]]; then
        printf 'Emulador (kitty recomendado, konsole, alacritty, ghostty, wezterm, xfce, none) [kitty]: '
        read -r emulator_choice || exit 0
        emulator=${emulator_choice:-${emulator:-kitty}}
        emulator_explicit=1
    fi
fi
if ((${#original_args[@]} == 0)); then
    case $mode in
        minimal|full) original_args=("--$mode" --emulator "$emulator");;
        theme) original_args=(--theme "$theme_choice");;
        backup|restore|uninstall) original_args=("--$mode");;
    esac
    (( config_only )) && original_args+=(--config-only)
fi
emulator=${emulator:-kitty}
case $mode in
    minimal|full|theme|backup|restore|uninstall|shell-set|shell-restore|terminal-set|terminal-restore)
        if { (( ! DRY_RUN )) || [[ -e $STATE_DIR/lifecycle.lock || -L $STATE_DIR/lifecycle.lock ]]; } &&
           ! python3 "$ROOT/scripts/lifecycle_lock.py" held; then
            lock_action=run
            (( DRY_RUN )) && lock_action=dry-run
            exec python3 "$ROOT/scripts/lifecycle_lock.py" "$lock_action" -- "$ROOT/install.sh" "${original_args[@]}"
        fi
        ;;
esac
case $mode in
    minimal|full|backup|restore|uninstall|theme)
        manifest_validate_if_present
        python3 "$ROOT/scripts/preferences.py" check-schema >/dev/null
        ;;
esac
emulator_command "$emulator"
if (( emulator_explicit )) && [[ -n $REPLY ]] && ! command -v "$REPLY" >/dev/null 2>&1; then
    log "Emulador $emulator no instalado; se preparará su configuración. Usa --packages si deseas instalarlo."
fi
case $mode in
    detect) list_emulators;;
    doctor) "$ROOT/scripts/doctor.sh";;
    shell-set) DRY_RUN=$DRY_RUN "$ROOT/scripts/default-shell.sh" set;;
    shell-restore) DRY_RUN=$DRY_RUN "$ROOT/scripts/default-shell.sh" restore;;
    check) "$ROOT/scripts/check.sh";;
    theme)
        case $theme_choice in dark|amber|forest|midnight|list) ;; *) fail 'Tema inválido (dark, amber, forest, midnight o list)' ;; esac
        if (( DRY_RUN )); then log "DRY-RUN tema: $theme_choice";
        else python3 "$ROOT/scripts/theme.py" "$theme_choice"; fi
        ;;
    terminal-set)
        if [[ -n $terminal_choice ]]; then
            DRY_RUN=$DRY_RUN "$ROOT/scripts/default-terminal.sh" set "$terminal_choice"
        elif (( emulator_explicit )); then
            DRY_RUN=$DRY_RUN "$ROOT/scripts/default-terminal.sh" set "$emulator"
        else
            DRY_RUN=$DRY_RUN "$ROOT/scripts/default-terminal.sh" set
        fi
        ;;
    terminal-restore) DRY_RUN=$DRY_RUN "$ROOT/scripts/default-terminal.sh" restore;;
    backup) backup_existing;;
    restore) restore_configs;;
    uninstall) remove_configs;;
    minimal|full)
        if (( ! config_only )); then install_packages "$mode" "$emulator"; fi
        apply_configs "$mode" "$emulator"
        if [[ -n $theme_choice ]]; then
            if (( DRY_RUN )); then log "DRY-RUN tema: $theme_choice"
            else python3 "$ROOT/scripts/theme.py" "$theme_choice"; fi
        fi
        ;;
esac
