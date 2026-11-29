#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"
source "$ROOT/scripts/emulators.sh"
issues=0
report() { printf '%-16s %s\n' "$1" "$2"; }
missing() { report "$1" "$2"; ((issues+=1)); }
version_of() {
    case $1 in
        fish|starship|fzf|zoxide|eza|bat|batcat|fd|fdfind|rg)
            "$1" --version 2>/dev/null | head -n 1 || true ;;
        *) printf 'instalado\n' ;;
    esac
}
package_version() {
    local package=$1
    [[ $package == xfce ]] && package=xfce4-terminal
    if command -v dpkg-query >/dev/null 2>&1; then
        dpkg-query -W -f='${Version}' -- "$package" 2>/dev/null || true
    elif command -v pacman >/dev/null 2>&1; then
        pacman -Q -- "$package" 2>/dev/null | awk '{print $2}' || true
    fi
}
report Proyecto "Retro Terminal $(cat "$ROOT/VERSION")"
for tool in fish starship fzf zoxide eza rg; do
    if command -v "$tool" >/dev/null 2>&1; then
        report "$tool" "$(version_of "$tool")"
    else
        missing "$tool" 'no instalado'
    fi
done
for alternatives in 'bat batcat' 'fd fdfind'; do
    found=0
    for tool in $alternatives; do
        if command -v "$tool" >/dev/null 2>&1; then report "$tool" "$(version_of "$tool")"; found=1; break; fi
    done
    ((found)) || missing "$alternatives" 'no instalado'
done
for tool in fastfetch btop lazygit yazi nvim tmux; do
    if command -v "$tool" >/dev/null 2>&1; then
        report "$tool" 'opcional instalado'
    else
        report "$tool" 'opcional ausente'
    fi
done
if command -v fc-match >/dev/null 2>&1; then
    family=$(fc-match -f '%{family}' 'JetBrainsMono Nerd Font Mono')
    if [[ $family == *'JetBrainsMono Nerd Font Mono'* ]]; then report Fuente "$family"; else report Fuente "fallback: $family"; fi
else
    report Fuente 'fontconfig no disponible; usa monospace'
fi
login_shell=$(getent passwd "$(id -un)" | awk -F: '{print $7}' || true)
active_shell=$(readlink -f -- "/proc/$PPID/exe" 2>/dev/null || true)
if [[ -z $active_shell ]]; then active_shell=$(ps -p "$PPID" -o comm= 2>/dev/null || true); fi
report 'Shell activa' "${active_shell:-desconocida}"
report 'Shell login' "${login_shell:-desconocida}"
report 'Variable SHELL' "${SHELL:-desconocida}"
if [[ -f $STATE_DIR/login-shell-previous ]]; then
    report 'Shell reversible' 'cambio gestionado'
else
    report 'Shell reversible' 'sin cambio gestionado'
fi
list_emulators
for emulator in kitty konsole alacritty ghostty wezterm xfce; do
    emulator_command "$emulator"
    if [[ -n $REPLY ]] && command -v "$REPLY" >/dev/null 2>&1; then
        version=$(package_version "$emulator")
        report "Versión $emulator" "${version:-no disponible en el gestor}"
    fi
done
case ${TERM_PROGRAM:-} in
    vscode) report 'Terminal actual' 'VS Code' ;;
    *) if [[ -n ${KONSOLE_VERSION:-} ]]; then report 'Terminal actual' Konsole
       elif [[ -n ${GHOSTTY_RESOURCES_DIR:-} ]]; then report 'Terminal actual' Ghostty
       elif [[ -n ${KITTY_WINDOW_ID:-} ]]; then report 'Terminal actual' Kitty
       else report 'Terminal actual' "${TERM_PROGRAM:-${TERM:-desconocida}}"; fi ;;
esac
if command -v kreadconfig6 >/dev/null 2>&1; then
    report 'Perfil Konsole' "$(kreadconfig6 --file konsolerc --group 'Desktop Entry' --key DefaultProfile --default 'sin seleccionar')"
    report 'Terminal KDE' "$(kreadconfig6 --file kdeglobals --group General --key TerminalApplication --default 'sin seleccionar')"
fi
current=$CONFIG_HOME/retro-terminal/current
if [[ -L $current && -d $current ]] && managed_target "$current" &&
   { [[ $(readlink -f -- "$current") == "$ROOT/themes/retro-"* ]] ||
     [[ $(readlink -f -- "$current") == "$CONFIG_HOME/retro-terminal/themes/"* ]]; }; then
    report 'Tema activo' "$(basename -- "$(readlink -f -- "$current")")"
else
    missing 'Tema activo' 'sin enlace gestionado válido'
fi
for path in "$CONFIG_HOME/fish/config.fish" "$CONFIG_HOME/starship.toml" "$CONFIG_HOME/retro-terminal/VERSION"; do
    if managed_target "$path" && [[ -e $path ]]; then report Configuración "OK $path"
    else missing Configuración "ausente o modificada: $path"; fi
done
if [[ -f $MANIFEST ]]; then
    while IFS=$'\t' read -r path _; do
        [[ -n $path ]] || continue
        if [[ ! -L $path || ! -e $path ]]; then missing Enlace "roto o retirado: $path"
        elif ! managed_target "$path"; then missing Enlace "no gestionado: $path"; fi
    done < "$MANIFEST"
else
    missing Manifiesto 'sin instalación gestionada'
fi
report Historial "${XDG_DATA_HOME:-$HOME/.local/share}/fish/fish_history (no modificado)"
preferences=$CONFIG_HOME/retro-terminal/preferences
if [[ -d $preferences && -f $preferences/.managed && ! -L $preferences ]]; then
    for setting in mode emulator prompt opacity font font_size; do
        if [[ -f $preferences/$setting && ! -L $preferences/$setting ]]; then
            report "Ajuste $setting" "$(< "$preferences/$setting")"
        fi
    done
    for setting in experience animation animation_speed animation_duration banner sound sound_volume notify notify_threshold sound_startup sound_navigation sound_confirm sound_error sound_complete sound_theme; do
        if [[ -f $preferences/$setting && ! -L $preferences/$setting ]]; then
            if python3 "$ROOT/scripts/preferences.py" get "$setting" >/dev/null 2>&1; then
                report "Ajuste $setting" "$(< "$preferences/$setting")"
            else
                missing "Ajuste $setting" 'inválido'
            fi
        fi
    done
    if [[ -f $preferences/sound && $(< "$preferences/sound") == on ]]; then
        audio_backend='ninguno'
        for backend in pw-play paplay aplay; do
            if command -v "$backend" >/dev/null 2>&1; then audio_backend=$backend; break; fi
        done
        report 'Audio backend' "$audio_backend"
    fi
    for overlay in kitty.conf konsole.profile alacritty.wrapper.toml ghostty.wrapper wezterm.wrapper.lua; do
        if [[ -f $preferences/$overlay ]]; then
            header=$(head -n 1 "$preferences/$overlay")
            if [[ $header == '# Managed by Retro Terminal preferences' || $header == '-- Managed by Retro Terminal preferences' ]]; then
                report Preferencias "OK $overlay"
            else
                missing Preferencias "archivo modificado: $overlay"
            fi
        fi
    done
    if [[ -f $preferences/konsole.profile && ! -L $preferences/konsole.profile ]]; then
        if python3 "$ROOT/scripts/preferences.py" check-konsole >/dev/null 2>&1; then
            report 'Perfil Fish' 'OK Konsole ejecuta Fish'
        else
            missing 'Perfil Fish' 'Konsole modificado o sin Fish'
        fi
    fi
else
    report Preferencias 'sin preferencias XDG gestionadas'
fi
if [[ -d $ROOT/.git ]]; then
    if ! git -C "$ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
        report Repositorio 'Git no puede leer el clon'
    elif [[ -n $(git -C "$ROOT" status --porcelain --untracked-files=all) ]]; then
        report Repositorio 'cambios locales; retro-update no los sobrescribirá'
    else
        report Repositorio 'limpio; retro-update --check disponible'
    fi
fi
report Resultado "$issues problema(s)"
((issues == 0))
