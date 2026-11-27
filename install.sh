#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/scripts/common.sh"
source "$ROOT/scripts/packages.sh"
usage() {
cat <<'HELP'
Uso: ./install.sh [--minimal|--full|--config-only|--check|--backup|--restore|--uninstall] [--dry-run] [--replace] [--packages] [--set-default-terminal|--restore-default-terminal]
Sin argumentos: menú interactivo.
--replace respalda y sustituye configuraciones existentes.
--packages autoriza instalar paquetes disponibles mediante sudo (solo el gestor usa privilegios).
HELP
}
mode='' ; config_only=0
while (($#)); do
    case $1 in
        --help|-h) usage; exit;;
        --dry-run) DRY_RUN=1;;
        --minimal) mode=minimal;;
        --full) mode=full;;
        --config-only) mode=full; config_only=1;;
        --check) mode=check;;
        --backup) mode=backup;;
        --restore) mode=restore;;
        --uninstall) mode=uninstall;;
        --replace) REPLACE=1;;
        --packages) INSTALL_PACKAGES=1;;
        --set-default-terminal) mode=terminal-set;;
        --restore-default-terminal) mode=terminal-restore;;
        *) fail "Argumento desconocido: $1";;
    esac
    shift
done
if [[ -z $mode ]]; then
    printf '1 Completa  2 Mínima  3 Dependencias  4 Configuraciones  5 Tema\n6 Respaldo  7 Restaurar  8 Verificar  9 Desinstalar  0 Salir\nOpción: '
    read -r choice
    case $choice in
        1) mode=full;; 2) mode=minimal;; 3) mode=packages;; 4) mode=full; config_only=1;;
        5) log 'Tema disponible: Retro Dark (único)'; exit;;
        6) mode=backup;; 7) mode=restore;; 8) mode=check;; 9) mode=uninstall;;
        0) exit;; *) fail 'Opción inválida';;
    esac
fi
case $mode in
    check) "$ROOT/scripts/check.sh";;
    terminal-set) DRY_RUN=$DRY_RUN "$ROOT/scripts/default-terminal.sh" set;;
    terminal-restore) DRY_RUN=$DRY_RUN "$ROOT/scripts/default-terminal.sh" restore;;
    backup) backup_existing;;
    restore) restore_configs;;
    uninstall) remove_configs;;
    packages) install_packages full;;
    minimal|full)
        if (( ! config_only )); then install_packages "$mode"; fi
        apply_configs "$mode"
        ;;
esac
