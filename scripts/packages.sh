#!/usr/bin/env bash
set -euo pipefail
# shellcheck source=common.sh
source "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"
detect_pm() {
    if command -v apt-get >/dev/null && [[ -f /etc/debian_version ]]; then echo apt;
    elif command -v pacman >/dev/null && [[ -f /etc/arch-release ]]; then echo pacman;
    else fail 'Solo Debian y Arch/CachyOS están soportados para paquetes.'; fi
}
package_map() {
    case $1:$2 in
        apt:fd) echo fd-find;; apt:bat) echo bat;;
        *:*) echo "$2";;
    esac
}
package_candidate() {
    local pm=$1 pkg=$2
    if [[ $pm == apt ]]; then
        LC_ALL=C apt-cache policy "$pkg" | awk '/^[[:space:]]*Candidate:/{print $2; exit}'
    else
        LC_ALL=C pacman -Si "$pkg" 2>/dev/null | awk '/^Version[[:space:]]*:/{print $3; exit}'
    fi
}
install_packages() {
    local mode=$1 emulator=${2:-kitty} pm logical pkg candidate
    pm=$(detect_pm)
    local names=(fish starship fzf zoxide eza bat ripgrep fd)
    case $emulator in
        none) ;;
        kitty|konsole|alacritty|ghostty|wezterm) names+=("$emulator") ;;
        xfce) names+=(xfce4-terminal) ;;
        *) fail "Emulador inválido: $emulator" ;;
    esac
    [[ $mode == full ]] && names+=(fastfetch btop lazygit yazi neovim tmux)
    local missing=() unavailable=()
    for logical in "${names[@]}"; do
        case $logical in ripgrep) command -v rg >/dev/null && continue;; neovim) command -v nvim >/dev/null && continue;; bat) command -v bat >/dev/null || command -v batcat >/dev/null && continue;; fd) command -v fd >/dev/null || command -v fdfind >/dev/null && continue;; *) command -v "$logical" >/dev/null && continue;; esac
        pkg=$(package_map "$pm" "$logical")
        candidate=$(package_candidate "$pm" "$pkg")
        [[ -n $candidate && $candidate != '(none)' ]] || { log "No disponible en $pm: $pkg"; unavailable+=("$pkg"); continue; }
        log "Disponible: $pkg $candidate"
        missing+=("$pkg")
    done
    if ((${#unavailable[@]})); then log "Paquetes faltantes sin candidato: ${unavailable[*]}"; fi
    ((${#missing[@]})) || { ((${#unavailable[@]})) || log 'Dependencias solicitadas ya instaladas.'; return; }
    if (( DRY_RUN )); then log "DRY-RUN paquetes: ${missing[*]}"; return; fi
    [[ ${INSTALL_PACKAGES:-0} == 1 ]] || { log "Faltan paquetes: ${missing[*]} (usa --packages)"; return; }
    command -v sudo >/dev/null || fail 'sudo es necesario para paquetes; ejecuta solo ese paso con privilegios.'
    if [[ $pm == apt ]]; then sudo apt-get install -- "${missing[@]}"; else sudo pacman -S --needed -- "${missing[@]}"; fi
}
