#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
test_home=$(mktemp -d -t retro-modularity.XXXXXXXX)
trap 'rm -rf -- "$test_home"' EXIT
export HOME=$test_home XDG_CONFIG_HOME=$test_home/config XDG_STATE_HOME=$test_home/state XDG_DATA_HOME=$test_home/data
mkdir -p "$XDG_DATA_HOME/fish"
printf 'historial ajeno intacto\n' > "$XDG_DATA_HOME/fish/fish_history"
history_before=$(sha256sum "$XDG_DATA_HOME/fish/fish_history" | cut -d' ' -f1)
"$root/install.sh" --core > "$test_home/core.log"
fish_link=$(readlink "$XDG_CONFIG_HOME/fish/config.fish")
starship_link=$(readlink "$XDG_CONFIG_HOME/starship.toml")
if command -v fish >/dev/null && command -v starship >/dev/null; then
    for terminal in kitty vscode unknown; do
        # shellcheck disable=SC2016 # La expansión corresponde a Fish, no a Bash.
        output=$(TERM_PROGRAM=$terminal fish -ic 'printf "STARSHIP=%s\n" "$STARSHIP_CONFIG"; functions -q fish_prompt; and echo PROMPT_OK')
        [[ $output == *"STARSHIP=$XDG_CONFIG_HOME/retro-terminal/current/starship.toml"* ]]
        [[ $output == *PROMPT_OK* ]]
    done
fi
for emulator in kitty konsole xfce; do
    "$root/install.sh" --config-only --emulator "$emulator" > "$test_home/$emulator.log"
    [[ $(readlink "$XDG_CONFIG_HOME/fish/config.fish") == "$fish_link" ]]
    [[ $(readlink "$XDG_CONFIG_HOME/starship.toml") == "$starship_link" ]]
    [[ $(sha256sum "$XDG_DATA_HOME/fish/fish_history" | cut -d' ' -f1) == "$history_before" ]]
done
manifest_before=$(sha256sum "$XDG_STATE_HOME/retro-terminal/managed.tsv" | cut -d' ' -f1)
"$root/scripts/doctor.sh" > "$test_home/doctor.log"
[[ $(sha256sum "$XDG_STATE_HOME/retro-terminal/managed.tsv" | cut -d' ' -f1) == "$manifest_before" ]]
if command -v fish >/dev/null; then
    fish -ic retro-doctor > "$test_home/fish-doctor.log"
fi
rm -- "$XDG_CONFIG_HOME/starship.toml"
ln -s -- "$test_home/missing-starship.toml" "$XDG_CONFIG_HOME/starship.toml"
if "$root/scripts/doctor.sh" > "$test_home/broken-doctor.log"; then
    echo 'retro-doctor aceptó un enlace roto' >&2
    exit 1
fi
grep -q 'roto o retirado' "$test_home/broken-doctor.log"
rm -- "$XDG_CONFIG_HOME/starship.toml"
ln -s -- "$starship_link" "$XDG_CONFIG_HOME/starship.toml"
"$root/install.sh" --uninstall > "$test_home/uninstall.log"
[[ $(sha256sum "$XDG_DATA_HOME/fish/fish_history" | cut -d' ' -f1) == "$history_before" ]]
printf 'Fish, Starship e historial independientes del emulador: OK\n'
