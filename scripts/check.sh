#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "$0")/common.sh"
source "$ROOT/scripts/emulators.sh"
printf 'Sistema: %s; sesión: %s; escritorio: %s; usuario: %s\n' "$(. /etc/os-release; echo "$PRETTY_NAME")" "${XDG_SESSION_TYPE:-desconocida}" "${XDG_CURRENT_DESKTOP:-desconocido}" "$(id -un)"
list_emulators
for c in fish starship fzf zoxide eza rg bat batcat fd fdfind fastfetch btop lazygit yazi nvim tmux; do
    if command -v "$c" >/dev/null; then printf 'OK %s: %s\n' "$c" "$(command -v "$c")"; else printf 'Falta %s\n' "$c"; fi
done
check_configs || true
