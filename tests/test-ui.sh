#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
export RETRO_TEST_ROOT=$root
work=$(mktemp -d -t retro-ui.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
export HOME=$work/home XDG_CONFIG_HOME=$work/home/config XDG_STATE_HOME=$work/home/state XDG_DATA_HOME=$work/home/data
mkdir -p "$HOME"
printf '0\n' | COLUMNS=24 "$root/install.sh" > "$work/installer-menu.log"
python3 - "$work/installer-menu.log" <<'PY'
from pathlib import Path
import sys
assert max(map(len, Path(sys.argv[1]).read_text().splitlines())) <= 24
PY
[[ ! -e $XDG_CONFIG_HOME/retro-terminal/preferences ]]
"$root/install.sh" --dry-run --config-only --minimal --emulator none > "$work/dry-run.log"
[[ ! -e $XDG_CONFIG_HOME/retro-terminal/preferences ]]
"$root/install.sh" --config-only --minimal --emulator none > "$work/install.log"
# shellcheck disable=SC2016 # La expansión corresponde a Fish.
fish -ic 'set -g COLUMNS 40; __retro_starship_config; printf "%s\n" "$STARSHIP_CONFIG"' | grep 'starship-narrow.toml' > /dev/null
# shellcheck disable=SC2016 # La expansión corresponde a Fish.
fish -ic 'set -g COLUMNS 100; __retro_starship_config; printf "%s\n" "$STARSHIP_CONFIG"' | grep 'starship.toml' > /dev/null
long_dir="$work/abcdefghijklmnopqrstuvwx-really-long-directory"
mkdir -p "$long_dir"
# shellcheck disable=SC2016 # La expansión corresponde a Fish.
short_result=$(RETRO_TEST_DIR="$long_dir" fish -ic 'cd "$RETRO_TEST_DIR"; set -g COLUMNS 40; __retro_starship_config; printf "%s|%s\n" "$RETRO_SHORT_PWD" "$STARSHIP_CONFIG"')
[[ $short_result == *'…|'*'starship-narrow.toml' ]]
python3 "$root/scripts/preferences.py" set prompt compact
# shellcheck disable=SC2016 # La expansión corresponde a Fish.
fish -ic 'set -g COLUMNS 40; __retro_starship_config; printf "%s\n" "$STARSHIP_CONFIG"' | grep 'starship-compact-narrow.toml' > /dev/null
python3 "$root/scripts/preferences.py" set prompt standard
python3 "$root/scripts/theme.py" duplicate personal forest > /dev/null
python3 - "$root/scripts" <<'PY'
import io, os, sys
sys.path.insert(0, sys.argv[1])
import ui
assert ui.menu_height(2, 24) == 8
assert ui.menu_height(20, 10) == 10
os.environ['COLUMNS'] = '24'
items = [('one', 'Una opción larga', 'Descripción que excede el ancho')]
stream = io.StringIO()
ui.display(items, 'Retro Terminal / Comandos', stream)
assert all(len(line) <= 24 for line in stream.getvalue().splitlines())
assert 'Enter abrir · Esc volver' in stream.getvalue()
os.environ['COLUMNS'] = '55'
stream = io.StringIO()
ui.display(items, 'Retro Terminal / Comandos', stream)
assert 'N elegir · Enter abrir · Esc volver · ^C salir' in stream.getvalue()
os.environ['COLUMNS'] = '80'
stream = io.StringIO()
ui.display(items, 'Retro Terminal / Comandos', stream)
assert 'Descripción que excede el ancho' in stream.getvalue()
os.environ['COLUMNS'] = '120'
assert ui.width() == 120
stream = io.StringIO()
ui.display(items, 'Control Center', stream, escape='salir')
assert 'Esc salir' in stream.getvalue()
PY
# shellcheck disable=SC2016 # Fish expande las variables en su propio proceso.
printf '7\n2\n0\n0\n' | fish -c 'source "$RETRO_TEST_ROOT/config/fish/functions/retro.fish"; function retro-info; echo INFO_EXECUTED; end; retro' > "$work/navigation.out" 2> "$work/navigation.err"
[[ $(grep -c 'INFO_EXECUTED' "$work/navigation.out") == 1 ]]
[[ $(grep -c '07. Sistema' "$work/navigation.err") -ge 2 ]]
[[ $(grep -c 'Retro Control Center' "$work/navigation.err") -ge 2 ]]
# shellcheck disable=SC2016 # Fish expande las variables en su propio proceso.
[[ $(fish -c 'source "$RETRO_TEST_ROOT/config/fish/functions/retro.fish"; function retro-theme; echo DIRECT:$argv; end; retro theme forest') == DIRECT:forest ]]
# shellcheck disable=SC2016 # Fish expande las variables en su propio proceso.
printf '7\n\033\n\033\n' | fish -c 'source "$RETRO_TEST_ROOT/config/fish/functions/retro.fish"; retro' > "$work/escape.out" 2> "$work/escape.err"
[[ $(grep -c 'Retro Control Center' "$work/escape.err") -ge 2 ]]
# shellcheck disable=SC2016 # Fish expande las variables en su propio proceso.
if printf '\003\n' | fish -c 'source "$RETRO_TEST_ROOT/config/fish/functions/retro.fish"; retro' > "$work/interrupt.out" 2> "$work/interrupt.err"; then
    echo 'Ctrl+C no interrumpió Retro' >&2; exit 1
fi
printf '1\n\033\n\033\n' | python3 "$root/scripts/settings.py" > "$work/settings-escape.log"
[[ $(grep -c 'Retro Settings / Categorías' "$work/settings-escape.log") -ge 2 ]]
python3 - "$root/scripts" <<'PY'
import os, pty, select, signal, subprocess, sys, time
script_dir = sys.argv[1]
for module, arguments in [('palette', "['navigate']"), ('settings', '[]'),
                          ('experience', "['experience', 'gallery']")]:
    code = (f"import sys;sys.path.insert(0,{script_dir!r});import ui;"
            f"ui.shutil.which=lambda _:None;import {module};"
            f"sys.argv=['{module}',*{arguments}];sys.exit({module}.main())")
    master, slave = pty.openpty()
    process = subprocess.Popen([sys.executable, '-c', code], stdin=slave, stdout=slave,
                               stderr=slave, env={**os.environ, 'NO_COLOR': '1'})
    os.close(slave)
    try:
        output = bytearray()
        deadline = time.monotonic() + 3
        while b'para cancelar' not in output and time.monotonic() < deadline:
            if select.select([master], [], [], .1)[0]:
                output.extend(os.read(master, 4096))
        assert b'para cancelar' in output, (module, output)
        time.sleep(.1)
        process.send_signal(signal.SIGINT)
        assert process.wait(timeout=3) == 130, module
    finally:
        os.close(master)
        if process.poll() is None:
            process.kill(); process.wait()
PY
python3 - "$root/scripts" <<'PY'
import builtins, sys
sys.path.insert(0, sys.argv[1])
import gallery
for answer, expected_writes, expected_sounds in [('n', [], []), ('s', [('animation', 'core')], ['confirm'])]:
    selections = iter(['configure', 'animation', 'core', None, None])
    writes, sounds = [], []
    original_select, original_input = gallery.ui.select, builtins.input
    original_read, original_write = gallery.preferences.read, gallery.preferences.write
    original_sound = gallery.ui.play_event
    try:
        gallery.ui.select = lambda *args, **kwargs: next(selections)
        builtins.input = lambda prompt: answer
        gallery.preferences.read = lambda key, default=None: default
        gallery.preferences.write = lambda key, value: writes.append((key, value))
        gallery.ui.play_event = sounds.append
        gallery.menu()
    finally:
        gallery.ui.select, builtins.input = original_select, original_input
        gallery.preferences.read, gallery.preferences.write = original_read, original_write
        gallery.ui.play_event = original_sound
    assert writes == expected_writes, writes
    assert sounds == expected_sounds, sounds
PY
printf '0\n' | python3 "$root/scripts/theme.py" choose > "$work/choice.log" 2> "$work/menu.log"
[[ ! -s $work/choice.log ]]
grep -q 'personal' "$work/menu.log"
printf '1\n1\n\n0\n0\n' | python3 "$root/scripts/settings.py" > "$work/settings.log"
grep -q '01. Apariencia' "$work/settings.log"
grep -q '07. Respaldos y datos' "$work/settings.log"
grep -q '1 opción' "$work/settings.log"
[[ $(readlink "$XDG_CONFIG_HOME/retro-terminal/current") == "$root/themes/retro-dark" ]]
printf '7\n4\n\n0\n0\n' | python3 "$root/scripts/settings.py" > "$work/cancel.log"
printf '0\n' | python3 "$root/scripts/palette.py" choose > "$work/control.log" 2> "$work/control-menu.log"
grep -q '01. Retro Workspace' "$work/control-menu.log"
grep -q '08. Respaldos y datos' "$work/control-menu.log"
printf '1\n1\n0\n0\n' | python3 "$root/scripts/palette.py" choose > "$work/control-back.log" 2> "$work/control-back-menu.log"
grep -q 'Menú principal' "$work/control-back-menu.log"
python3 - "$root/scripts" <<'PY'
import os, pty, subprocess, sys, time
code = "import sys;sys.path.insert(0,%r);import ui;ui.shutil.which=lambda _:None;assert ui.select([('one','Uno','Elegir')],'Prueba') is None" % sys.argv[1]
master, slave = pty.openpty()
try:
    process = subprocess.Popen([sys.executable, '-c', code], stdin=slave, stdout=slave, stderr=slave)
    time.sleep(.2)
    os.write(master, b'\x1b')
    assert process.wait(timeout=3) == 0
finally:
    os.close(master)
    os.close(slave)
code = "import sys;sys.path.insert(0,%r);import ui;ui.shutil.which=lambda _:None;assert ui.select([('one','Uno','Primero'),('two','Dos','Segundo')],'Prueba') == 'two'" % sys.argv[1]
master, slave = pty.openpty()
try:
    process = subprocess.Popen([sys.executable, '-c', code], stdin=slave, stdout=slave, stderr=slave)
    time.sleep(.2)
    os.write(master, b'\x1b[B')
    time.sleep(.1)
    os.write(master, b'\x1b[B')
    time.sleep(.1)
    os.write(master, b'\r')
    assert process.wait(timeout=3) == 0
finally:
    os.close(master)
    os.close(slave)
PY
printf '0\n' | python3 "$root/scripts/experience.py" experience gallery > "$work/gallery.log" 2> "$work/gallery-menu.log"
[[ ! -e $XDG_CONFIG_HOME/retro-terminal/preferences/animation_duration ]]
printf '5\n1\n1\nn\n0\n' | python3 "$root/scripts/experience.py" experience gallery > "$work/gallery-cancel.log" 2> "$work/gallery-cancel-menu.log"
[[ ! -e $XDG_CONFIG_HOME/retro-terminal/preferences/animation ]]
[[ ! -d $XDG_STATE_HOME/retro-terminal/snapshots ]]
fish -ic 'retro doctor' > "$work/doctor.log"
grep -q 'Resultado' "$work/doctor.log"
fish -ic 'complete -C "retro update --c"' | grep -- --check > /dev/null
fish -ic 'complete -C "retro-theme p"' | grep personal > /dev/null
env TERM_PROGRAM=vscode fish -ic retro-help > "$work/vscode.log"
grep -q 'Fish' "$work/vscode.log"
printf 'Menús, ancho, cancelación, navegación y VS Code: OK\n'
