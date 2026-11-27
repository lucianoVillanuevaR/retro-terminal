#!/usr/bin/env bash
set -euo pipefail
[[ -f /etc/arch-release ]] || { echo 'Este sistema no es Arch/CachyOS.' >&2; exit 1; }
exec "$(dirname -- "$0")/../install.sh" --packages "$@"
