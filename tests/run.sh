#!/bin/bash -p
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
# Do not import helpers or bytecode from the caller's Python configuration.
exec python3 -I -B "$root/tests/runner.py" "$@"
