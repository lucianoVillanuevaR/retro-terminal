#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"
source "$ROOT/scripts/packages.sh"
action=${1:-list}
tool=${2:-}
optional=(fastfetch btop lazygit yazi neovim tmux)
command_name() { if [[ $1 == neovim ]]; then REPLY=nvim; else REPLY=$1; fi; }
valid_tool() {
    local item
    for item in "${optional[@]}"; do [[ $item == "$1" ]] && return 0; done
    return 1
}
if [[ $action == list ]]; then
    for tool in "${optional[@]}"; do
        command_name "$tool"
        if command -v "$REPLY" >/dev/null 2>&1; then log "$tool instalado"; else log "$tool no instalado"; fi
    done
    exit
fi
[[ $action == check || $action == install ]] || fail 'Uso: optional-tools.sh list|check NOMBRE|install NOMBRE'
valid_tool "$tool" || fail "Herramienta opcional inválida: $tool"
command_name "$tool"
if command -v "$REPLY" >/dev/null 2>&1; then log "$tool ya está instalado."; exit; fi
pm=$(detect_pm)
pkg=$(package_map "$pm" "$tool")
if [[ $pm == apt ]]; then
    candidate=$(apt-cache policy "$pkg" | awk '/Candidate:/{print $2; exit}')
    [[ -n $candidate && $candidate != '(none)' ]] || fail "No disponible en apt: $pkg"
else
    candidate=$(pacman -Si "$pkg" 2>/dev/null | awk '/^Version[[:space:]]*:/{print $3; exit}')
    [[ -n $candidate ]] || fail "No disponible en pacman: $pkg"
fi
log "Disponible: $pkg $candidate"
[[ $action == check ]] && exit
command -v sudo >/dev/null || fail 'sudo es necesario para instalar paquetes.'
if [[ $pm == apt ]]; then sudo apt-get install -- "$pkg"; else sudo pacman -S --needed -- "$pkg"; fi
