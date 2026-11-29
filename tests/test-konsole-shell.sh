#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
work=$(mktemp -d -t retro-konsole-shell.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
export HOME=$work XDG_CONFIG_HOME=$work/config XDG_STATE_HOME=$work/state XDG_DATA_HOME=$work/data
export XDG_CURRENT_DESKTOP=KDE SHELL=/bin/bash
for tool in fish konsole kreadconfig6 kwriteconfig6; do
    if ! command -v "$tool" >/dev/null; then
        echo "Prueba Konsole omitida: falta $tool"
        exit 0
    fi
done
"$root/install.sh" --config-only --emulator kitty >/dev/null
"$root/install.sh" --dry-run --config-only --emulator konsole > "$work/dry-run.log"
[[ ! -e $XDG_CONFIG_HOME/konsolerc ]]
python3 "$root/scripts/settings.py" --set emulator konsole > "$work/select.log"
profile=$XDG_CONFIG_HOME/retro-terminal/preferences/konsole.profile
[[ $(readlink "$XDG_DATA_HOME/konsole/RetroTerminal.profile") == "$profile" ]]
grep -Fxq "Command=$(command -v fish)" "$profile"
python3 "$root/scripts/preferences.py" check-konsole
[[ $(kreadconfig6 --file konsolerc --group 'Desktop Entry' --key DefaultProfile) == RetroTerminal.profile ]]
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/emulator") == konsole ]]
python3 "$root/scripts/settings.py" --set theme amber > "$work/theme.log"
python3 "$root/scripts/preferences.py" check-konsole
"$root/install.sh" --config-only --emulator konsole > "$work/reinstall.log"
python3 "$root/scripts/preferences.py" check-konsole
RETRO_PRESERVE_SELECTION=1 "$root/install.sh" --config-only --emulator konsole > "$work/update-reapply.log"
python3 "$root/scripts/preferences.py" check-konsole
[[ $(kreadconfig6 --file konsolerc --group 'Desktop Entry' --key DefaultProfile) == RetroTerminal.profile ]]
snapshot=$(python3 "$root/scripts/snapshot.py" create | awk '{print $3}')
python3 "$root/scripts/snapshot.py" restore "$snapshot" > "$work/restore.log"
python3 "$root/scripts/preferences.py" check-konsole
[[ $(kreadconfig6 --file konsolerc --group 'Desktop Entry' --key DefaultProfile) == RetroTerminal.profile ]]
doctor=$("$root/scripts/doctor.sh")
[[ $doctor == *'Perfil Fish      OK Konsole ejecuta Fish'* ]]
[[ $doctor == *'Variable SHELL   /bin/bash'* ]]
[[ $doctor == *'Shell activa     '*bash* ]]
[[ $doctor == *'Emulador Retro   konsole'* ]]
[[ $doctor == *'Terminal escritorio '* ]]
[[ $doctor == *'TERM (capacidad) '* ]]
identified=$(TERM=xterm-256color KONSOLE_VERSION=260803 "$root/scripts/doctor.sh")
[[ $identified == *'Terminal actual  Konsole'* ]]
[[ $identified == *'TERM (capacidad) xterm-256color'* ]]
fish_doctor=$(fish -ic 'retro-doctor' || true)
[[ $fish_doctor == *'Shell activa     '*fish* ]]
printf '[Appearance]\nColorScheme=RetroTerminal\n\n[General]\nCommand=%s\nName=RetroTerminal\nParent=FALLBACK/\n' "$(command -v fish)" > "$profile"
if "$root/install.sh" --dry-run --config-only --emulator konsole > "$work/conflict-dry.log" 2>&1; then
    echo 'El dry-run aceptó un perfil ajeno' >&2; exit 1
fi
if python3 "$root/scripts/settings.py" --set emulator konsole > "$work/conflict.log" 2>&1; then
    echo 'Se reemplazó un perfil sin --replace' >&2; exit 1
fi
[[ $(head -n 1 "$profile") == '[Appearance]' ]]
python3 "$root/scripts/settings.py" --set emulator konsole --replace > "$work/repair.log"
python3 "$root/scripts/preferences.py" check-konsole
backup_file=$(find "$XDG_STATE_HOME/retro-terminal/backups/preferences" -name 'konsole.profile-*' -type f -print -quit)
[[ -n $backup_file && $(head -n 1 "$backup_file") == '[Appearance]' ]]
[[ $(stat -c %a -- "$backup_file") == 600 ]]
kwriteconfig6 --file kdeglobals --group General --key TerminalApplication xterm
kwriteconfig6 --file kdeglobals --group General --key TerminalService org.xterm.desktop
kwriteconfig6 --file kdeglobals --group General --key RetroTest preserved
"$root/install.sh" --dry-run --set-default-terminal konsole > "$work/default-dry.log"
[[ $(kreadconfig6 --file kdeglobals --group General --key TerminalApplication) == xterm ]]
"$root/install.sh" --set-default-terminal kitty > "$work/default-kitty.log"
[[ $(kreadconfig6 --file kdeglobals --group General --key TerminalApplication) == kitty ]]
rm -- "$XDG_STATE_HOME/retro-terminal/kde-terminal-choice" # estado anterior a 0.9.0
"$root/install.sh" --set-default-terminal konsole > "$work/default-konsole.log"
[[ $(kreadconfig6 --file kdeglobals --group General --key TerminalApplication) == konsole ]]
[[ $(kreadconfig6 --file kdeglobals --group General --key TerminalService) == org.kde.konsole.desktop ]]
"$root/install.sh" --set-default-terminal > "$work/default-selected.log"
[[ $(kreadconfig6 --file kdeglobals --group General --key TerminalApplication) == konsole ]]
"$root/install.sh" --restore-default-terminal > "$work/default-restore.log"
[[ $(kreadconfig6 --file kdeglobals --group General --key TerminalApplication) == xterm ]]
[[ $(kreadconfig6 --file kdeglobals --group General --key TerminalService) == org.xterm.desktop ]]
[[ $(kreadconfig6 --file kdeglobals --group General --key RetroTest) == preserved ]]
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/emulator") == konsole ]]
"$root/install.sh" --uninstall > "$work/uninstall.log"
[[ -z $(kreadconfig6 --file konsolerc --group 'Desktop Entry' --key DefaultProfile) ]]
printf 'Konsole, Fish, perfil predeterminado, integridad y restauración: OK\n'
