#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd)
test_home=$(mktemp -d -t 'retro terminal.XXXXXXXX')
trap 'rm -rf -- "$test_home"' EXIT
export HOME=$test_home XDG_CONFIG_HOME="$test_home/config with spaces" XDG_STATE_HOME="$test_home/state with spaces"
mkdir -p "$XDG_CONFIG_HOME/kitty" "$XDG_CONFIG_HOME/fish"
printf 'original kitty\n' > "$XDG_CONFIG_HOME/kitty/kitty.conf"
printf 'original fish\n' > "$XDG_CONFIG_HOME/fish/config.fish"
printf 'original prompt\n' > "$XDG_CONFIG_HOME/starship.toml"
"$root/install.sh" --config-only --dry-run > "$test_home/dry.log" 2>&1 && { echo 'dry-run debería detectar conflictos' >&2; exit 1; }
[[ ! -e $XDG_STATE_HOME/retro-terminal ]]
"$root/install.sh" --config-only --dry-run --replace > "$test_home/dry-replace.log"
[[ ! -e $XDG_STATE_HOME/retro-terminal ]]
[[ $(cat "$XDG_CONFIG_HOME/kitty/kitty.conf") == 'original kitty' ]]
[[ $(cat "$XDG_CONFIG_HOME/kitty/kitty.conf") == 'original kitty' ]]
"$root/install.sh" --backup > "$test_home/manual-backup.log"
[[ -f $(find "$XDG_STATE_HOME/retro-terminal/backups" -name kitty.conf -print -quit) ]]
"$root/install.sh" --config-only --replace > "$test_home/install.log"
[[ -L $XDG_CONFIG_HOME/kitty/kitty.conf && -L $XDG_CONFIG_HOME/starship.toml ]]
[[ -L $XDG_CONFIG_HOME/retro-terminal/VERSION && -L $XDG_CONFIG_HOME/retro-terminal/theme ]]
if command -v fish >/dev/null; then
    info=$(fish -ic retro-info)
    [[ $info == *'Retro Terminal 0.2.0'* && $info == *'Tema: Retro Dark'* ]]
    help=$(fish -ic retro-help)
    [[ $help == *'Ctrl+Shift+Enter'* && $help == *'retro-info'* ]]
fi
[[ $(readlink "$XDG_CONFIG_HOME/kitty/font.conf") == "$root/config/kitty/font-"* ]]
first_count=$(wc -l < "$XDG_STATE_HOME/retro-terminal/managed.tsv")
"$root/install.sh" --config-only --replace > "$test_home/repeat.log"
[[ $(wc -l < "$XDG_STATE_HOME/retro-terminal/managed.tsv") -eq $first_count ]]
"$root/install.sh" --uninstall > "$test_home/uninstall.log"
[[ ! -e $XDG_STATE_HOME/retro-terminal/managed.tsv ]]
[[ $(cat "$XDG_CONFIG_HOME/kitty/kitty.conf") == 'original kitty' ]]
[[ $(cat "$XDG_CONFIG_HOME/fish/config.fish") == 'original fish' ]]
[[ $(cat "$XDG_CONFIG_HOME/starship.toml") == 'original prompt' ]]
[[ ! -e $XDG_CONFIG_HOME/kitty/colors.conf ]]
"$root/install.sh" --config-only --replace > "$test_home/reinstall.log"
"$root/install.sh" --restore > "$test_home/restore.log"
[[ $(cat "$XDG_CONFIG_HOME/kitty/kitty.conf") == 'original kitty' ]]
if command -v kitty >/dev/null && command -v kreadconfig6 >/dev/null && command -v kwriteconfig6 >/dev/null; then
    export XDG_CURRENT_DESKTOP=KDE
    "$root/install.sh" --dry-run --set-default-terminal > "$test_home/kde-dry.log"
    [[ ! -e $XDG_CONFIG_HOME/kdeglobals ]]
    "$root/install.sh" --set-default-terminal > "$test_home/kde-set.log"
    [[ $(kreadconfig6 --file kdeglobals --group General --key TerminalApplication) == kitty ]]
    kwriteconfig6 --file kdeglobals --group General --key RetroTest preserved
    "$root/install.sh" --restore-default-terminal > "$test_home/kde-restore.log"
    [[ -z $(kreadconfig6 --file kdeglobals --group General --key TerminalApplication) ]]
    [[ $(kreadconfig6 --file kdeglobals --group General --key RetroTest) == preserved ]]
fi
if command -v kitty >/dev/null && [[ -f /usr/share/xfce4/helpers/kitty.desktop ]]; then
    export XDG_CURRENT_DESKTOP=XFCE
    mkdir -p "$XDG_CONFIG_HOME/xfce4"
    printf '[Default Applications]\nTerminalEmulator=xterm\n' > "$XDG_CONFIG_HOME/xfce4/helpers.rc"
    "$root/install.sh" --set-default-terminal > "$test_home/xfce-set.log"
    grep -q 'TerminalEmulator = kitty' "$XDG_CONFIG_HOME/xfce4/helpers.rc"
    "$root/install.sh" --restore-default-terminal > "$test_home/xfce-restore.log"
    grep -q 'TerminalEmulator=xterm' "$XDG_CONFIG_HOME/xfce4/helpers.rc"
fi
printf 'Instalación, repetición, respaldo, restauración, dry-run y rutas con espacios: OK\n'
