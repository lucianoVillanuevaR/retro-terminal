#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
CONFIG_HOME=${XDG_CONFIG_HOME:-$HOME/.config}
STATE_HOME=${XDG_STATE_HOME:-$HOME/.local/state}
STATE_DIR=$STATE_HOME/retro-terminal
MANIFEST=$STATE_DIR/managed.tsv
BACKUP_ROOT=$STATE_DIR/backups
DRY_RUN=${DRY_RUN:-0}
REPLACE=${REPLACE:-0}
log() { printf '%s\n' "$*"; }
fail() { printf 'Error: %s\n' "$*" >&2; exit 1; }
run() { if (( DRY_RUN )); then printf 'DRY-RUN:'; printf ' %q' "$@"; printf '\n'; else "$@"; fi; }
init_state() { run mkdir -p -- "$STATE_DIR" "$BACKUP_ROOT"; if (( ! DRY_RUN )); then touch "$MANIFEST"; chmod 600 "$MANIFEST"; fi; }
managed_target() {
    local dest=$1 target
    [[ -f $MANIFEST && -L $dest ]] || return 1
    target=$(readlink -- "$dest")
    [[ $target == "$ROOT"/* || $target == "$CONFIG_HOME/retro-terminal/current/"* ]] || return 1
    awk -F '\t' -v path="$dest" '$1 == path { found=1 } END { exit !found }' "$MANIFEST"
}
backup_path() {
    local dest=$1 stamp=$2 rel
    rel=${dest#/}
    local backup=$BACKUP_ROOT/$stamp/$rel
    run mkdir -p -- "$(dirname -- "$backup")"
    run mv -- "$dest" "$backup"
    REPLY=$backup
}
record() { (( DRY_RUN )) || printf '%s\t%s\n' "$1" "$2" >> "$MANIFEST"; }
link_one() {
    local source=$1 dest=$2 stamp=$3 backup=''
    if [[ ! -e $source ]]; then
        if (( ! DRY_RUN )) || [[ $source != "$CONFIG_HOME/retro-terminal/current/"* ]]; then
            fail "Falta fuente: $source"
        fi
    fi
    if [[ -L $dest ]] && [[ $(readlink -- "$dest") == "$source" ]] && managed_target "$dest"; then log "Ya instalado: $dest"; return; fi
    if [[ -e $dest || -L $dest ]]; then
        if managed_target "$dest"; then
            run rm -- "$dest"
        else
            (( REPLACE )) || { log "Conflicto: $dest (usa --replace para respaldar y sustituir)"; return 2; }
            backup_path "$dest" "$stamp"
            backup=$REPLY
        fi
    fi
    run mkdir -p -- "$(dirname -- "$dest")"
    run ln -s -- "$source" "$dest"
    record "$dest" "$backup"
}
# El manifiesto conserva cada enlace gestionado y el respaldo anterior, si existe.
config_source() {
    local file=$1 font_source=$2
    REPLY=$ROOT/config/$file
    case $file in
        kitty/font.conf) REPLY=$ROOT/config/kitty/$font_source ;;
        retro-terminal/VERSION) REPLY=$ROOT/VERSION ;;
        starship/starship.toml) REPLY=$CONFIG_HOME/retro-terminal/current/starship.toml ;;
        btop/themes/retro-terminal.theme) REPLY=$CONFIG_HOME/retro-terminal/current/btop.theme ;;
        lazygit/config.yml) REPLY=$CONFIG_HOME/retro-terminal/current/lazygit.yml ;;
        yazi/theme.toml) REPLY=$CONFIG_HOME/retro-terminal/current/yazi.toml ;;
        nvim/init.lua) REPLY=$CONFIG_HOME/retro-terminal/current/nvim.lua ;;
        tmux/tmux.conf) REPLY=$CONFIG_HOME/retro-terminal/current/tmux.conf ;;
    esac
}
apply_configs() {
    local mode=${1:-minimal} stamp source dest conflicts=0 current
    stamp=$(date +%Y%m%d-%H%M%S)
    current=$CONFIG_HOME/retro-terminal/current
    local font_source=font-fallback.conf
    if command -v fc-match >/dev/null && fc-match -f '%{family}' 'JetBrainsMono Nerd Font Mono' | grep -Fqi 'JetBrainsMono Nerd Font Mono'; then
        font_source=font-nerd.conf
    fi
    local files=(
        'kitty/kitty.conf' 'kitty/colors.conf' 'kitty/keybindings.conf' 'kitty/font.conf'
        'fish/config.fish' 'fish/conf.d/retro-abbr.fish'
        'fish/functions/c.fish' 'fish/functions/view.fish' 'fish/functions/findfile.fish'
        'fish/functions/retro-help.fish' 'fish/functions/retro-info.fish' 'fish/functions/retro-theme.fish'
        'retro-terminal/VERSION' 'retro-terminal/theme' 'starship/starship.toml'
    )
    if [[ $mode == full ]]; then
        files+=('fastfetch/config.jsonc' 'btop/btop.conf' 'btop/themes/retro-dark.theme'
                'btop/themes/retro-terminal.theme' 'lazygit/config.yml' 'yazi/theme.toml'
                'nvim/init.lua' 'tmux/tmux.conf')
    fi
    if [[ -e $current || -L $current ]] && ! managed_target "$current" && (( ! REPLACE )); then
        log "Conflicto: $current (usa --replace para respaldar y sustituir)"
        conflicts=1
    fi
    local file
    for file in "${files[@]}"; do
        config_source "$file" "$font_source"; source=$REPLY
        dest=$CONFIG_HOME/$file
        [[ $file == starship/starship.toml ]] && dest=$CONFIG_HOME/starship.toml
        if [[ -e $dest || -L $dest ]] && ! managed_target "$dest" && (( ! REPLACE )); then
            log "Conflicto: $dest (usa --replace para respaldar y sustituir)"
            conflicts=1
        fi
    done
    (( conflicts == 0 )) || return 2
    init_state
    if managed_target "$current" && [[ $(readlink -- "$current") == "$ROOT/themes/retro-"* ]]; then
        log "Tema conservado: $current"
    else
        link_one "$ROOT/themes/retro-dark" "$current" "$stamp"
    fi
    for file in "${files[@]}"; do
        config_source "$file" "$font_source"; source=$REPLY
        dest=$CONFIG_HOME/$file
        [[ $file == starship/starship.toml ]] && dest=$CONFIG_HOME/starship.toml
        link_one "$source" "$dest" "$stamp" || conflicts=1
    done
    if (( conflicts )); then log 'Algunas rutas no se aplicaron por conflictos.'; return 2; fi
}
remove_configs() {
    [[ -f $MANIFEST ]] || { log 'No hay enlaces gestionados.'; return; }
    local dest backup
    while IFS=$'\t' read -r dest backup; do
        if managed_target "$dest"; then
            run rm -- "$dest"
            if [[ -n $backup && -e $backup ]]; then
                run mv -- "$backup" "$dest"
            fi
        else
            log "Se conserva ruta modificada: $dest"
        fi
    done < "$MANIFEST"
    run rm -- "$MANIFEST"
}
restore_configs() { remove_configs; }
check_configs() {
    local file dest count=0
    local -A seen=()
    if [[ ! -f $MANIFEST ]]; then log 'Sin instalación gestionada.'; return 1; fi
    while IFS=$'\t' read -r dest _; do
        [[ -n ${seen["$dest"]+x} ]] && continue
        seen["$dest"]=1
        if managed_target "$dest"; then log "OK $dest"; ((count+=1)); else log "NO gestionado: $dest"; fi
    done < "$MANIFEST"
    log "Enlaces activos: $count"
}
backup_existing() {
    local stamp; stamp=$(date +%Y%m%d-%H%M%S)
    local paths=("$CONFIG_HOME/kitty" "$CONFIG_HOME/fish" "$CONFIG_HOME/starship.toml")
    local path
    for path in "${paths[@]}"; do
        if [[ -e $path || -L $path ]]; then
            local target=$BACKUP_ROOT/manual-$stamp/${path#/}
            run mkdir -p -- "$(dirname -- "$target")"
            run cp -aL -- "$path" "$target"
            log "Respaldo: $target"
        fi
    done
}
