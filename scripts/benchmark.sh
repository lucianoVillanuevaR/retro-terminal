#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"
runs=${1:-5}
if [[ ! $runs =~ ^[0-9]+$ ]] || (( runs < 1 || runs > 20 )); then
    fail 'Uso: retro-benchmark [1-20]'
fi
command -v fish >/dev/null || fail 'Fish no está instalado.'
command -v starship >/dev/null || fail 'Starship no está instalado.'
measure() {
    local label=$1 start end elapsed i
    shift
    local -a samples=() sorted=()
    for ((i=0; i<runs; i++)); do
        start=$(date +%s%N)
        "$@" >/dev/null 2>&1
        end=$(date +%s%N)
        elapsed=$(((end-start)/1000000))
        samples+=("$elapsed")
    done
    mapfile -t sorted < <(printf '%s\n' "${samples[@]}" | sort -n)
    printf '%s: mediana %s ms; mínimo %s ms (%s muestras)\n' "$label" "${sorted[runs/2]}" "${sorted[0]}" "$runs"
}
measure 'Inicio Fish interactivo' env TERM=dumb fish -ic exit
measure 'Inicialización Starship' starship init fish
if command -v zoxide >/dev/null; then measure 'Inicialización zoxide' zoxide init fish; fi
if command -v fzf >/dev/null; then measure 'Inicialización fzf' fzf --fish; fi
variant=starship.toml
if [[ -f $CONFIG_HOME/retro-terminal/preferences/prompt ]] &&
   [[ $(< "$CONFIG_HOME/retro-terminal/preferences/prompt") == compact ]]; then
    variant=starship-compact.toml
fi
config=$CONFIG_HOME/retro-terminal/current/$variant
if [[ ! -r $config ]]; then config=$ROOT/themes/retro-dark/starship.toml; fi
measure 'Prompt Starship' env STARSHIP_CONFIG="$config" starship prompt
