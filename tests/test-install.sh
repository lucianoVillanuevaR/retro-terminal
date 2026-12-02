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
    [[ $info == *"Retro Terminal $(cat "$root/VERSION")"* && $info == *'Tema: Retro Dark'* ]]
    help=$(fish -ic retro-help)
    [[ $help == *'retro-info'* && $help == *'retro-doctor'* ]]
fi
[[ $(readlink "$XDG_CONFIG_HOME/kitty/font.conf") == "$root/config/kitty/font-"* ]]
[[ -L $XDG_CONFIG_HOME/retro-terminal/current ]]
initial_theme=$(readlink "$XDG_CONFIG_HOME/retro-terminal/current")
"$root/install.sh" --dry-run --theme amber > "$test_home/theme-dry.log"
[[ $(readlink "$XDG_CONFIG_HOME/retro-terminal/current") == "$initial_theme" ]]
if python3 "$root/scripts/theme.py" invalid > "$test_home/theme-invalid.log" 2>&1; then
    echo 'Se aceptó un tema inválido' >&2
    exit 1
fi
[[ $(readlink "$XDG_CONFIG_HOME/retro-terminal/current") == "$initial_theme" ]]
if command -v fish >/dev/null; then
    for theme in amber forest midnight; do
        fish -ic "retro-theme $theme; retro-info" > "$test_home/theme-$theme.log"
        [[ $(readlink "$XDG_CONFIG_HOME/retro-terminal/current") == "$root/themes/retro-$theme" ]]
        grep -q "Tema: Retro ${theme^}" "$test_home/theme-$theme.log"
    done
fi
first_count=$(wc -l < "$XDG_STATE_HOME/retro-terminal/managed.tsv")
"$root/install.sh" --config-only --replace > "$test_home/repeat.log"
[[ $(wc -l < "$XDG_STATE_HOME/retro-terminal/managed.tsv") -eq $first_count ]]
if command -v fish >/dev/null; then
    [[ $(readlink "$XDG_CONFIG_HOME/retro-terminal/current") == "$root/themes/retro-midnight" ]]
    fish -ic 'retro-theme dark' > "$test_home/theme-dark.log"
fi
"$root/install.sh" --uninstall > "$test_home/uninstall.log"
[[ ! -e $XDG_STATE_HOME/retro-terminal/managed.tsv ]]
[[ $(cat "$XDG_CONFIG_HOME/kitty/kitty.conf") == 'original kitty' ]]
[[ $(cat "$XDG_CONFIG_HOME/fish/config.fish") == 'original fish' ]]
[[ $(cat "$XDG_CONFIG_HOME/starship.toml") == 'original prompt' ]]
[[ ! -e $XDG_CONFIG_HOME/kitty/colors.conf ]]
[[ ! -e $XDG_CONFIG_HOME/retro-terminal/current ]]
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
    grep -Eq '^TerminalEmulator[[:space:]]*=[[:space:]]*kitty$' "$XDG_CONFIG_HOME/xfce4/helpers.rc"
    if [[ -f /usr/share/xfce4/helpers/xfce4-terminal.desktop ]]; then
        mkdir -p "$test_home/fake-bin"
        printf '#!/usr/bin/env bash\nexit 0\n' > "$test_home/fake-bin/xfce4-terminal"
        chmod +x "$test_home/fake-bin/xfce4-terminal"
        PATH="$test_home/fake-bin:$PATH" "$root/install.sh" --set-default-terminal xfce > "$test_home/xfce-switch.log"
        grep -Eq '^TerminalEmulator[[:space:]]*=[[:space:]]*xfce4-terminal$' "$XDG_CONFIG_HOME/xfce4/helpers.rc"
    fi
    "$root/install.sh" --restore-default-terminal > "$test_home/xfce-restore.log"
    grep -q 'TerminalEmulator=xterm' "$XDG_CONFIG_HOME/xfce4/helpers.rc"
fi
export XDG_CONFIG_HOME="$test_home/core config" XDG_STATE_HOME="$test_home/core state" XDG_DATA_HOME="$test_home/core data"
mkdir -p "$XDG_CONFIG_HOME/kitty"
printf 'leave me\n' > "$XDG_CONFIG_HOME/kitty/kitty.conf"
"$root/install.sh" --core --dry-run > "$test_home/core-dry.log"
[[ ! -e $XDG_STATE_HOME/retro-terminal ]]
"$root/install.sh" --core > "$test_home/core.log"
[[ -L $XDG_CONFIG_HOME/fish/config.fish && -L $XDG_CONFIG_HOME/starship.toml ]]
[[ $(cat "$XDG_CONFIG_HOME/kitty/kitty.conf") == 'leave me' ]]
[[ ! -e $XDG_CONFIG_HOME/kitty/colors.conf ]]
"$root/install.sh" --uninstall > "$test_home/core-uninstall.log"
[[ $(cat "$XDG_CONFIG_HOME/kitty/kitty.conf") == 'leave me' ]]
"$root/install.sh" --detect-emulators > "$test_home/detected.log"
for emu in kitty konsole alacritty ghostty wezterm xfce; do
    grep -q "^$emu " "$test_home/detected.log"
done
for emu in konsole alacritty ghostty wezterm xfce; do
    export XDG_CONFIG_HOME="$test_home/$emu config" XDG_STATE_HOME="$test_home/$emu state" XDG_DATA_HOME="$test_home/$emu data"
    case $emu in
        konsole) path="$XDG_DATA_HOME/konsole/RetroTerminal.colorscheme";;
        alacritty) path="$XDG_CONFIG_HOME/alacritty/alacritty.toml";;
        ghostty) path="$XDG_CONFIG_HOME/ghostty/config";;
        wezterm) path="$XDG_CONFIG_HOME/wezterm/wezterm.lua";;
        xfce) path="$XDG_CONFIG_HOME/xfce4/terminal/terminalrc";;
    esac
    mkdir -p "$(dirname -- "$path")"
    printf 'original %s\n' "$emu" > "$path"
    "$root/install.sh" --config-only --emulator "$emu" --dry-run > "$test_home/$emu-conflict.log" 2>&1 && exit 1
    "$root/install.sh" --config-only --emulator "$emu" --replace > "$test_home/$emu-install.log"
    [[ -L $path ]]
    [[ ! -e $XDG_CONFIG_HOME/kitty/kitty.conf ]]
    python3 "$root/scripts/theme.py" amber > "$test_home/$emu-theme.log"
    [[ $(readlink "$XDG_CONFIG_HOME/retro-terminal/current") == "$root/themes/retro-amber" ]]
    [[ -r $path ]]
    "$root/install.sh" --config-only --emulator "$emu" --replace > "$test_home/$emu-repeat.log"
    "$root/install.sh" --uninstall > "$test_home/$emu-uninstall.log"
    [[ $(cat "$path") == "original $emu" ]]
done
printf 'Núcleo, emuladores, repetición, respaldos, restauración y dry-run: OK\n'
