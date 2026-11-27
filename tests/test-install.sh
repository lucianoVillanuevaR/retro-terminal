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
printf 'Instalación, repetición, respaldo, restauración, dry-run y rutas con espacios: OK\n'
