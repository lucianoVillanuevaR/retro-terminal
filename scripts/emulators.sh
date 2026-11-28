#!/usr/bin/env bash
# Emulators supported by Retro Terminal. Source after common.sh.
emulator_command() {
    case $1 in
        kitty|konsole|alacritty|ghostty|wezterm) REPLY=$1 ;;
        xfce) REPLY=xfce4-terminal ;;
        none) REPLY='' ;;
        *) fail "Emulador inválido: $1" ;;
    esac
}
list_emulators() {
    local emulator
    for emulator in kitty konsole alacritty ghostty wezterm xfce; do
        emulator_command "$emulator"
        if command -v "$REPLY" >/dev/null 2>&1; then
            printf '%-10s instalado (%s)\n' "$emulator" "$REPLY"
        else
            printf '%-10s no instalado\n' "$emulator"
        fi
    done
}
