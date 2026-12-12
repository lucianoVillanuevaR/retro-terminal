#!/usr/bin/env bash
set -euo pipefail
umask 077
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
CONFIG_HOME=${XDG_CONFIG_HOME:-$HOME/.config}
DATA_HOME=${XDG_DATA_HOME:-$HOME/.local/share}
STATE_HOME=${XDG_STATE_HOME:-$HOME/.local/state}
STATE_DIR=$STATE_HOME/retro-terminal
MANIFEST=$STATE_DIR/managed.tsv
BACKUP_ROOT=$STATE_DIR/backups
DRY_RUN=${DRY_RUN:-0}
REPLACE=${REPLACE:-0}
log() { printf '%s\n' "$*"; }
fail() { printf 'Error: %s\n' "$*" >&2; exit 1; }
run() { if (( DRY_RUN )); then printf 'DRY-RUN:'; printf ' %q' "$@"; printf '\n'; else "$@"; fi; }
manifest_validate_if_present() { python3 "$ROOT/scripts/manifest.py" validate-if-present; }
manifest_validate() { python3 "$ROOT/scripts/manifest.py" validate; }
init_state() {
    manifest_validate_if_present
    [[ ! -L $STATE_DIR && ! -L $BACKUP_ROOT && ! -L $MANIFEST ]] || fail 'El estado gestionado contiene un enlace simbólico inesperado.'
    run mkdir -p -- "$STATE_DIR" "$BACKUP_ROOT"
    if (( ! DRY_RUN )); then
        chmod 700 -- "$STATE_DIR" "$BACKUP_ROOT"
        python3 "$ROOT/scripts/manifest.py" initialize
    fi
}
managed_target() {
    local dest=$1 target old_root
    [[ -f $MANIFEST && -L $dest ]] || return 1
    target=$(readlink -- "$dest")
    if [[ ${RETRO_PREVIOUS_ROOT+x} ]]; then old_root=$RETRO_PREVIOUS_ROOT
    else old_root=$(previous_root); fi
    [[ $target == "$ROOT"/* || $target == "$CONFIG_HOME/retro-terminal/current/"* ||
       ( -n $old_root && $target == "$old_root"/* ) ||
       $target == "$CONFIG_HOME/retro-terminal/themes/"* ||
       $target == "$CONFIG_HOME/retro-terminal/preferences/konsole.profile" ||
       $target == "$CONFIG_HOME/retro-terminal/preferences/konsole.colorscheme" ||
       $target == "$CONFIG_HOME/retro-terminal/preferences/xfce-terminalrc" ||
       $target == "$CONFIG_HOME/retro-terminal/preferences/alacritty.wrapper.toml" ||
       $target == "$CONFIG_HOME/retro-terminal/preferences/ghostty.wrapper" ||
       $target == "$CONFIG_HOME/retro-terminal/preferences/wezterm.wrapper.lua" ]] || return 1
    RETRO_MANIFEST_PATH=$dest awk -F '\t' '$1 == ENVIRON["RETRO_MANIFEST_PATH"] { found=1 } END { exit !found }' "$MANIFEST"
}
recorded_path() {
    [[ -f $MANIFEST ]] && RETRO_MANIFEST_PATH=$1 awk -F '\t' '$1 == ENVIRON["RETRO_MANIFEST_PATH"] { found=1 } END { exit !found }' "$MANIFEST"
}
recoverable_foreign() {
    local backup
    recorded_path "$1" || return 1
    backup=$(RETRO_MANIFEST_PATH=$1 awk -F '\t' '$1 == ENVIRON["RETRO_MANIFEST_PATH"] { print $2; exit }' "$MANIFEST")
    [[ -n $backup && ! -e $backup && ! -L $backup ]]
}
previous_root() {
    local version=$CONFIG_HOME/retro-terminal/VERSION target
    [[ -f $MANIFEST && -L $version ]] || return 0
    RETRO_MANIFEST_PATH=$version awk -F '\t' '$1 == ENVIRON["RETRO_MANIFEST_PATH"] { found=1 } END { exit !found }' "$MANIFEST" || return 0
    target=$(readlink -- "$version")
    [[ $target == /*/VERSION ]] || return 0
    printf '%s\n' "${target%/VERSION}"
}
backup_path() {
    local dest=$1 stamp=$2 rel
    rel=${dest#/}
    local backup=$BACKUP_ROOT/$stamp/$rel
    if recorded_path "$dest"; then
        recoverable_foreign "$dest" || { log "Ruta gestionada modificada: $dest; se conserva para recuperación."; return 2; }
        backup=$(RETRO_MANIFEST_PATH=$dest awk -F '\t' '$1 == ENVIRON["RETRO_MANIFEST_PATH"] { print $2; exit }' "$MANIFEST")
    fi
    [[ ! -e $backup && ! -L $backup ]] || fail "Respaldo existente: $backup"
    # Registrar el destino antes de moverlo permite reintentar tras una interrupción.
    record "$dest" "$backup" || return
    run mkdir -p -- "$(dirname -- "$backup")" || return
    run mv -- "$dest" "$backup" || return
    REPLY=$backup
}
record() {
    (( DRY_RUN )) && return
    python3 "$ROOT/scripts/manifest.py" append "$1" "$2"
}
link_one() {
    local source=$1 dest=$2 stamp=$3 backup='' staging
    if [[ ! -e $source ]]; then
        if (( ! DRY_RUN )) || [[ $source != "$CONFIG_HOME/retro-terminal/current/"* &&
                                 $source != "$CONFIG_HOME/retro-terminal/preferences/"* ]]; then
            fail "Falta fuente: $source"
        fi
    fi
    if [[ -L $dest ]] && [[ $(readlink -- "$dest") == "$source" ]] && managed_target "$dest"; then log "Ya instalado: $dest"; return; fi
    if [[ -L $dest ]] && managed_target "$dest"; then
        if (( DRY_RUN )); then
            log "DRY-RUN: sustituir enlace gestionado $dest por $source"
            return
        fi
        staging=$(mktemp -d "$(dirname -- "$dest")/.retro-link.XXXXXXXX") || return
        if ! ln -s -- "$source" "$staging/link"; then
            rm -f -- "$staging/link"
            rmdir -- "$staging"
            return 1
        fi
        if ! mv -Tf -- "$staging/link" "$dest"; then
            rm -- "$staging/link"
            rmdir -- "$staging"
            return 1
        fi
        rmdir -- "$staging"
        return
    fi
    if [[ -e $dest || -L $dest ]]; then
        if recorded_path "$dest" && ! recoverable_foreign "$dest"; then
            log "Ruta gestionada modificada: $dest; se conserva para recuperación."
            return 2
        fi
        (( REPLACE )) || { log "Conflicto: $dest (usa --replace para respaldar y sustituir)"; return 2; }
        backup_path "$dest" "$stamp" || return
        backup=$REPLY
    fi
    run mkdir -p -- "$(dirname -- "$dest")" || return
    record "$dest" "$backup" || return
    run ln -s -- "$source" "$dest" || return
}
# El manifiesto conserva cada enlace gestionado y el respaldo anterior, si existe.
config_source() {
    local file=$1 font_source=$2
    REPLY=$ROOT/config/$file
    case $file in
        kitty/font.conf) REPLY=$ROOT/config/kitty/$font_source ;;
        kitty/colors.conf) REPLY=$CONFIG_HOME/retro-terminal/current/kitty.conf ;;
        konsole/RetroTerminal.colorscheme) REPLY=$CONFIG_HOME/retro-terminal/preferences/konsole.colorscheme ;;
        konsole/RetroTerminal.profile)
            if [[ -f $CONFIG_HOME/retro-terminal/preferences/konsole.profile ]]; then
                REPLY=$CONFIG_HOME/retro-terminal/preferences/konsole.profile
            fi ;;
        alacritty/alacritty.toml) REPLY=$CONFIG_HOME/retro-terminal/preferences/alacritty.wrapper.toml ;;
        ghostty/config|ghostty/config.ghostty) REPLY=$CONFIG_HOME/retro-terminal/preferences/ghostty.wrapper ;;
        wezterm/wezterm.lua) REPLY=$CONFIG_HOME/retro-terminal/preferences/wezterm.wrapper.lua ;;
        xfce4/terminal/terminalrc) REPLY=$CONFIG_HOME/retro-terminal/preferences/xfce-terminalrc ;;
        retro-terminal/VERSION) REPLY=$ROOT/VERSION ;;
        starship/starship.toml) REPLY=$CONFIG_HOME/retro-terminal/current/starship.toml ;;
        btop/themes/retro-terminal.theme) REPLY=$CONFIG_HOME/retro-terminal/current/btop.theme ;;
        lazygit/config.yml) REPLY=$CONFIG_HOME/retro-terminal/current/lazygit.yml ;;
        yazi/theme.toml) REPLY=$CONFIG_HOME/retro-terminal/current/yazi.toml ;;
        nvim/init.lua) REPLY=$CONFIG_HOME/retro-terminal/current/nvim.lua ;;
        tmux/tmux.conf) REPLY=$CONFIG_HOME/retro-terminal/current/tmux.conf ;;
    esac
}
config_dest() {
    local file=$1
    REPLY=$CONFIG_HOME/$file
    case $file in
        starship/starship.toml) REPLY=$CONFIG_HOME/starship.toml ;;
        konsole/*) REPLY=$DATA_HOME/$file ;;
    esac
}
emulator_files() {
    case $1 in
        none) REPLY='' ;;
        kitty) REPLY='kitty/kitty.conf kitty/colors.conf kitty/keybindings.conf kitty/font.conf' ;;
        konsole) REPLY='konsole/RetroTerminal.colorscheme konsole/RetroTerminal.profile' ;;
        alacritty) REPLY='alacritty/alacritty.toml' ;;
        ghostty) REPLY='ghostty/config ghostty/config.ghostty' ;;
        wezterm) REPLY='wezterm/wezterm.lua' ;;
        xfce) REPLY='xfce4/terminal/terminalrc' ;;
        *) fail "Emulador inválido: $1" ;;
    esac
}
apply_configs() {
    local mode=${1:-minimal} emulator=${2:-kitty} stamp source dest conflicts=0 current emulator_list
    manifest_validate_if_present
    RETRO_PREVIOUS_ROOT=$(previous_root)
    local konsole_pref=$CONFIG_HOME/retro-terminal/preferences/konsole.profile
    stamp=$(date +%Y%m%d-%H%M%S-%N)
    current=$CONFIG_HOME/retro-terminal/current
    local font_source=font-fallback.conf
    if command -v fc-match >/dev/null && fc-match -f '%{family}' 'JetBrainsMono Nerd Font Mono' | grep -Fi 'JetBrainsMono Nerd Font Mono' > /dev/null; then
        font_source=font-nerd.conf
    fi
    local files=('fish/config.fish' 'retro-terminal/VERSION' 'retro-terminal/theme' 'starship/starship.toml')
    local path
    for path in "$ROOT"/config/fish/conf.d/*.fish "$ROOT"/config/fish/functions/*.fish; do
        [[ -f $path ]] && files+=("fish/${path#"$ROOT/config/fish/"}")
    done
    emulator_files "$emulator"; emulator_list=$REPLY
    if [[ -n $emulator_list ]]; then
        local -a selected_files
        read -r -a selected_files <<< "$emulator_list"
        files+=("${selected_files[@]}")
    fi
    if [[ $mode == full ]]; then
        files+=('fastfetch/config.jsonc' 'btop/btop.conf' 'btop/themes/retro-dark.theme'
                'btop/themes/retro-terminal.theme' 'lazygit/config.yml' 'yazi/theme.toml'
                'nvim/init.lua' 'tmux/tmux.conf')
    fi
    if [[ -e $current || -L $current ]] && ! managed_target "$current"; then
        if recorded_path "$current" && ! recoverable_foreign "$current"; then
            log "Ruta gestionada modificada: $current; se conserva para recuperación."
            conflicts=1
        elif (( ! REPLACE )); then
            log "Conflicto: $current (usa --replace para respaldar y sustituir)"
            conflicts=1
        fi
    fi
    if [[ $emulator == konsole ]]; then
        if [[ -L $konsole_pref || ( -e $konsole_pref && ! -f $konsole_pref ) ]]; then
            log "Conflicto: $konsole_pref no es un archivo regular gestionado"
            conflicts=1
        elif [[ -f $konsole_pref && $(head -n 1 -- "$konsole_pref") != '# Managed by Retro Terminal preferences' ]]; then
            if (( ! REPLACE )); then
                log "Conflicto: $konsole_pref (usa --replace para respaldar y regenerar)"
                conflicts=1
            else
                log "Se respaldará y regenerará: $konsole_pref"
            fi
        fi
        if command -v konsole >/dev/null 2>&1; then
            if ! command -v kreadconfig6 >/dev/null 2>&1 || ! command -v kwriteconfig6 >/dev/null 2>&1; then
                log 'Konsole requiere kreadconfig6 y kwriteconfig6 para su perfil predeterminado.'
                conflicts=1
            fi
        fi
    fi
    local file
    for file in "${files[@]}"; do
        config_source "$file" "$font_source"; source=$REPLY
        config_dest "$file"; dest=$REPLY
        if [[ -e $dest || -L $dest ]] && ! managed_target "$dest"; then
            if recorded_path "$dest" && ! recoverable_foreign "$dest"; then
                log "Ruta gestionada modificada: $dest; se conserva para recuperación."
                conflicts=1
            elif (( ! REPLACE )); then
                log "Conflicto: $dest (usa --replace para respaldar y sustituir)"
                conflicts=1
            fi
        fi
    done
    (( conflicts == 0 )) || return 2
    init_state
    local theme_target old_root
    theme_target=$(readlink -- "$current" 2>/dev/null || true)
    old_root=$RETRO_PREVIOUS_ROOT
    if managed_target "$current" && [[ $theme_target == "$CONFIG_HOME/retro-terminal/themes/"* ]] &&
       [[ -f $current/palette.toml ]]; then
        log "Tema conservado: $current"
    elif managed_target "$current" && [[ $theme_target == "$ROOT/themes/retro-"* ]] &&
         [[ ${theme_target##*/} =~ ^retro-(dark|amber|forest|midnight)$ ]]; then
        log "Tema conservado: $current"
    elif managed_target "$current" && [[ -n $old_root && $theme_target == "$old_root/themes/retro-"* ]] &&
         [[ ${theme_target##*/} =~ ^retro-(dark|amber|forest|midnight)$ ]]; then
        link_one "$ROOT/themes/${theme_target##*/}" "$current" "$stamp"
        log "Tema migrado: ${theme_target##*/}"
    elif managed_target "$current"; then
        fail "Tema gestionado incompatible: $theme_target. Conserva el enlace y revisa la paleta antes de actualizar."
    else
        link_one "$ROOT/themes/retro-dark" "$current" "$stamp"
    fi
    if (( ! DRY_RUN )); then
        python3 "$ROOT/scripts/preferences.py" ensure "$mode" "$emulator"
        if [[ $theme_target == "$CONFIG_HOME/retro-terminal/themes/"* ]]; then
            python3 "$ROOT/scripts/theme.py" "${theme_target##*/}"
        fi
        if [[ $emulator == konsole ]]; then
            local -a render_args=(render-konsole)
            (( REPLACE )) && render_args+=(--replace)
            python3 "$ROOT/scripts/preferences.py" "${render_args[@]}"
        fi
    fi
    for file in "${files[@]}"; do
        config_source "$file" "$font_source"; source=$REPLY
        config_dest "$file"; dest=$REPLY
        link_one "$source" "$dest" "$stamp" || return
    done
    if (( ! DRY_RUN )) && [[ ${RETRO_PRESERVE_SELECTION:-0} != 1 ]]; then
        python3 "$ROOT/scripts/preferences.py" set mode "$mode"
        python3 "$ROOT/scripts/preferences.py" set emulator "$emulator"
    fi
    if [[ $emulator == konsole && ${RETRO_PRESERVE_SELECTION:-0} != 1 ]]; then
        if command -v konsole >/dev/null 2>&1; then
            if (( DRY_RUN )); then
                log 'DRY-RUN: establecer RetroTerminal como perfil predeterminado de Konsole'
            else
                "$ROOT/scripts/konsole-default-profile.sh" set
            fi
        else
            log 'Konsole no está instalado; el perfil predeterminado se activará al seleccionar la integración tras instalarlo.'
        fi
    fi
}
remove_configs() {
    manifest_validate_if_present
    [[ -f $MANIFEST ]] || { log 'No hay enlaces gestionados.'; return; }
    if [[ -f $STATE_DIR/kde-terminal-previous ]]; then
        XDG_CURRENT_DESKTOP=KDE DRY_RUN=$DRY_RUN "$ROOT/scripts/default-terminal.sh" restore
    fi
    if [[ -f $STATE_DIR/xfce-helpers.rc.before || -f $STATE_DIR/xfce-terminal-created ]]; then
        XDG_CURRENT_DESKTOP=XFCE DRY_RUN=$DRY_RUN "$ROOT/scripts/default-terminal.sh" restore
    fi
    if [[ -f $STATE_DIR/konsole-default-profile.previous ]]; then
        DRY_RUN=$DRY_RUN "$ROOT/scripts/konsole-default-profile.sh" restore
    fi
    local dest backup remaining='' unresolved=0 row_pending
    if (( ! DRY_RUN )); then
        remaining=$(mktemp "$STATE_DIR/.managed-pending.XXXXXXXX")
    fi
    while IFS=$'\t' read -r dest backup; do
        row_pending=0
        if managed_target "$dest"; then
            if [[ -n $backup && ( ! -e $backup || -L $backup ) ]]; then
                log "Respaldo ausente o enlazado; se conserva: $dest"
                row_pending=1
            else
                run rm -- "$dest" || { [[ -z $remaining ]] || rm -- "$remaining"; return 1; }
                if [[ -n $backup ]]; then
                    run mv -- "$backup" "$dest" || { [[ -z $remaining ]] || rm -- "$remaining"; return 1; }
                fi
            fi
        elif [[ ! -e $dest && ! -L $dest ]]; then
            if [[ -n $backup && -e $backup && ! -L $backup ]]; then
                run mv -- "$backup" "$dest" || { [[ -z $remaining ]] || rm -- "$remaining"; return 1; }
            elif [[ -n $backup ]]; then
                log "Falta respaldo para completar: $dest"
                row_pending=1
            fi
        else
            if [[ -z $backup || -e $backup || -L $backup ]]; then
                log "Se conserva ruta modificada: $dest"
                row_pending=1
            fi
        fi
        if (( row_pending )); then
            unresolved=1
        fi
        if (( row_pending )) && [[ -n $remaining ]]; then
            printf '%s\t%s\n' "$dest" "$backup" >> "$remaining"
        fi
    done < "$MANIFEST"
    if (( ! DRY_RUN )); then
        if [[ -s $remaining ]]; then
            python3 "$ROOT/scripts/manifest.py" publish-remaining "$remaining" || { rm -- "$remaining"; return 1; }
        else
            python3 "$ROOT/scripts/manifest.py" remove || { rm -- "$remaining"; return 1; }
        fi
        rm -- "$remaining"
    fi
    (( unresolved == 0 ))
}
restore_configs() { remove_configs; }
check_configs() {
    local file dest count=0
    manifest_validate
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
    [[ ! -L $STATE_DIR && ! -L $BACKUP_ROOT ]] || fail 'El destino de respaldo manual contiene un enlace inesperado.'
    local stamp; stamp=$(date +%Y%m%d-%H%M%S-%N)
    local paths=("$CONFIG_HOME/kitty" "$CONFIG_HOME/fish" "$CONFIG_HOME/starship.toml"
                 "$CONFIG_HOME/alacritty" "$CONFIG_HOME/ghostty" "$CONFIG_HOME/wezterm"
                 "$CONFIG_HOME/xfce4/terminal" "$DATA_HOME/konsole")
    local path
    for path in "${paths[@]}"; do
        if [[ -e $path || -L $path ]]; then
            local target=$BACKUP_ROOT/manual-$stamp/${path#/}
            run mkdir -p -- "$(dirname -- "$target")"
            run cp -a -- "$path" "$target"
            log "Respaldo: $target"
        fi
    done
}
