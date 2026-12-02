#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
work=$(mktemp -d -t retro-relocated-upgrade.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$work/old" "$work/home"
git -c safe.directory="$root" -C "$root" archive 84f3e50 | tar -x -C "$work/old"
export HOME=$work/home XDG_CONFIG_HOME=$work/home/config XDG_STATE_HOME=$work/home/state XDG_DATA_HOME=$work/home/data
mkdir -p "$XDG_CONFIG_HOME/fish"
printf 'configuración original\n' > "$XDG_CONFIG_HOME/fish/config.fish"
mkdir -p "$XDG_CONFIG_HOME/xfce4"
printf 'TerminalEmulator=custom-TerminalEmulator\n' > "$XDG_CONFIG_HOME/xfce4/helpers.rc"
printf '[General]\nTerminalApplication=xterm\n' > "$XDG_CONFIG_HOME/kdeglobals"
"$work/old/install.sh" --config-only --minimal --emulator konsole --replace > "$work/old.log"
old_prefs=$work/old/scripts/preferences.py
for setting in 'prompt compact' 'profile developer' 'opacity 0.85' 'font_size 14' 'font Noto Sans Mono' \
               'experience on' 'animation orbit' 'animation_speed cinematic' 'animation_duration 900' \
               'banner minimal' 'sound on' 'sound_volume 37' 'sound_theme off' \
               'notify on' 'notify_threshold 45' 'module_atuin on'; do
    read -r key value <<< "$setting"
    python3 "$old_prefs" set "$key" "$value"
done
python3 "$work/old/scripts/theme.py" forest > /dev/null
mkdir -p "$XDG_CONFIG_HOME/fish/functions" "$XDG_CONFIG_HOME/fish/conf.d" "$XDG_DATA_HOME/fish" "$XDG_CONFIG_HOME/retro-terminal/themes/personal" "$XDG_CONFIG_HOME/retro-terminal/marks" "$XDG_CONFIG_HOME/retro-terminal/workspaces"
printf 'function personal_test; true; end\n' > "$XDG_CONFIG_HOME/fish/functions/personal_test.fish"
printf 'abbr -a personal_test_alias personal_test\n' > "$XDG_CONFIG_HOME/fish/conf.d/personal-test.fish"
printf 'historial-conservado\n' > "$XDG_DATA_HOME/fish/fish_history"
printf 'marca\n' > "$XDG_CONFIG_HOME/retro-terminal/marks/probe"
printf 'workspace\n' > "$XDG_CONFIG_HOME/retro-terminal/workspaces/probe"
cp -a -- "$work/old/themes/retro-forest/." "$XDG_CONFIG_HOME/retro-terminal/themes/personal/"
printf 'Retro Terminal personal theme\n' > "$XDG_CONFIG_HOME/retro-terminal/themes/personal/.managed"
python3 - "$XDG_CONFIG_HOME/retro-terminal/preferences" "$work/prefs-before.json" <<'PY'
import json, pathlib, sys
directory = pathlib.Path(sys.argv[1])
generated = {'kitty.conf', 'konsole.profile', 'konsole.colorscheme', 'alacritty.toml',
             'alacritty.wrapper.toml', 'ghostty.conf', 'ghostty.wrapper', 'wezterm.lua',
             'wezterm.wrapper.lua', 'xfce-terminalrc'}
values = {file.name: file.read_text() for file in directory.iterdir()
          if file.is_file() and file.name not in generated}
pathlib.Path(sys.argv[2]).write_text(json.dumps(values, sort_keys=True))
PY
"$root/install.sh" --dry-run --minimal --emulator konsole --replace > "$work/dry.log"
[[ $(readlink "$XDG_CONFIG_HOME/retro-terminal/current") == "$work/old/themes/retro-forest" ]]
mv -- "$work/old" "$work/retired"
"$root/install.sh" --config-only --minimal --emulator konsole --replace > "$work/new.log"
[[ $(readlink "$XDG_CONFIG_HOME/retro-terminal/current") == "$root/themes/retro-forest" ]]
[[ $(< "$XDG_CONFIG_HOME/retro-terminal/preferences/emulator") == konsole ]]
python3 - "$XDG_CONFIG_HOME/retro-terminal/preferences" "$work/prefs-before.json" <<'PY'
import json, pathlib, sys
directory = pathlib.Path(sys.argv[1])
before = json.loads(pathlib.Path(sys.argv[2]).read_text())
assert all((directory / name).read_text() == value for name, value in before.items())
PY
[[ $(< "$XDG_CONFIG_HOME/xfce4/helpers.rc") == 'TerminalEmulator=custom-TerminalEmulator' ]]
[[ $(< "$XDG_CONFIG_HOME/kdeglobals") == $'[General]\nTerminalApplication=xterm' ]]
[[ $(< "$XDG_DATA_HOME/fish/fish_history") == historial-conservado ]]
[[ -f $XDG_CONFIG_HOME/fish/functions/personal_test.fish ]]
[[ -f $XDG_CONFIG_HOME/fish/conf.d/personal-test.fish ]]
[[ -f $XDG_CONFIG_HOME/retro-terminal/marks/probe ]]
[[ -f $XDG_CONFIG_HOME/retro-terminal/workspaces/probe ]]
[[ -f $XDG_CONFIG_HOME/retro-terminal/themes/personal/palette.toml ]]
python3 "$root/scripts/theme.py" personal > "$work/personal.log"
"$root/install.sh" --config-only --minimal --emulator konsole --replace > "$work/personal-reinstall.log"
[[ $(readlink "$XDG_CONFIG_HOME/retro-terminal/current") == "$XDG_CONFIG_HOME/retro-terminal/themes/personal" ]]
"$root/install.sh" --config-only --minimal --emulator konsole --replace --theme amber > "$work/explicit.log"
[[ $(readlink "$XDG_CONFIG_HOME/retro-terminal/current") == "$root/themes/retro-amber" ]]
"$root/install.sh" --uninstall > "$work/uninstall.log"
[[ $(< "$XDG_CONFIG_HOME/fish/config.fish") == 'configuración original' ]]
[[ -f $XDG_CONFIG_HOME/fish/functions/personal_test.fish ]]
[[ -f $XDG_CONFIG_HOME/retro-terminal/themes/personal/palette.toml ]]
printf 'Actualización desde checkout 0.9.0: OK\n'
