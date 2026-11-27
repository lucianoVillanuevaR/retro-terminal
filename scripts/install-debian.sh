#!/usr/bin/env bash
set -euo pipefail
[[ -f /etc/debian_version ]] || { echo 'Este sistema no es Debian.' >&2; exit 1; }
exec "$(dirname -- "$0")/../install.sh" --packages "$@"
