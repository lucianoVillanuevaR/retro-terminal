#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
test_home=$(mktemp -d -t retro-update.XXXXXXXX)
trap 'rm -rf -- "$test_home"' EXIT
mkdir -p "$test_home/source" "$test_home/bin" "$test_home/user"
tar --exclude='__pycache__' --exclude='*.pyc' --exclude='.pytest_cache' -C "$root" -cf - .gitignore install.sh VERSION README.md AGENTS.md CHANGELOG.md scripts config themes tests .github | tar -C "$test_home/source" -xf -
git -C "$test_home/source" init -q -b main
git -C "$test_home/source" add .
git -C "$test_home/source" -c user.name='Retro Test' -c user.email='test@example.invalid' commit -qm 'test: initial fixture'
git clone -q --bare "$test_home/source" "$test_home/remote.git"
git -C "$test_home/source" remote add origin "$test_home/remote.git"
git clone -q "$test_home/remote.git" "$test_home/checkout"
export HOME=$test_home/user XDG_CONFIG_HOME=$test_home/user/config XDG_STATE_HOME=$test_home/user/state XDG_DATA_HOME=$test_home/user/data
"$test_home/checkout/install.sh" --config-only --minimal --emulator konsole > "$test_home/install.log"
python3 "$test_home/checkout/scripts/theme.py" amber > "$test_home/theme.log"
python3 "$test_home/checkout/scripts/preferences.py" set prompt compact
cat > "$test_home/bin/sudo" <<'SH'
#!/usr/bin/env bash
printf 'sudo-called\n' > "$HOME/sudo-called"
exit 99
SH
chmod +x "$test_home/bin/sudo"
export PATH="$test_home/bin:$PATH"
printf 'local change\n' > "$test_home/checkout/local-edit"
"$test_home/checkout/scripts/update.sh" --check > "$test_home/dirty.log"
grep -q 'Hay cambios locales' "$test_home/dirty.log"
if "$test_home/checkout/scripts/update.sh" --apply > "$test_home/dirty-apply.log" 2>&1; then
    echo 'Se aplicó con cambios locales' >&2; exit 1
fi
rm -- "$test_home/checkout/local-edit"
cat > "$test_home/source/config/fish/functions/retro-new.fish" <<'FISH'
function retro-new
    echo new-function
end
FISH
printf '0.5.1\n' > "$test_home/source/VERSION"
git -C "$test_home/source" add .
git -C "$test_home/source" -c user.name='Retro Test' -c user.email='test@example.invalid' commit -qm 'feat: add fixture function'
git -C "$test_home/source" push -q origin main
before=$(git -C "$test_home/checkout" rev-parse HEAD)
"$test_home/checkout/scripts/update.sh" --check > "$test_home/check.log"
[[ $(git -C "$test_home/checkout" rev-parse HEAD) == "$before" ]]
[[ ! -d $XDG_STATE_HOME/retro-terminal/snapshots ]]
grep -q 'fast-forward disponible' "$test_home/check.log"
"$test_home/checkout/scripts/update.sh" --apply > "$test_home/update.log"
[[ -L $XDG_CONFIG_HOME/fish/functions/retro-new.fish ]]
[[ $(readlink "$XDG_CONFIG_HOME/retro-terminal/current") == "$test_home/checkout/themes/retro-amber" ]]
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/emulator") == konsole ]]
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/prompt") == compact ]]
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/VERSION") == 0.5.1 ]]
[[ -f $(find "$XDG_STATE_HOME/retro-terminal/snapshots" -name snapshot.json -print -quit) ]]
[[ ! -e $HOME/sudo-called ]]
[[ -z $(git -C "$test_home/checkout" status --porcelain) ]]
snapshot_file=$(find "$XDG_STATE_HOME/retro-terminal/snapshots" -name snapshot.json -print -quit)
snapshot_id=$(basename "$(dirname "$snapshot_file")")
printf '%s\n' "$snapshot_id" > "$XDG_STATE_HOME/retro-terminal/update-pending"
copy="$XDG_STATE_HOME/retro-terminal/snapshots/$snapshot_id/managed/0"
cp -- "$copy" "$test_home/copy.saved"
printf 'corrupto\n' > "$copy"
if "$test_home/checkout/scripts/update.sh" --recover > "$test_home/corrupt-recovery.log" 2>&1; then
    echo 'Se restauró un respaldo corrupto' >&2; exit 1
fi
[[ $(< "$XDG_STATE_HOME/retro-terminal/update-pending") == "$snapshot_id" ]]
cp -- "$test_home/copy.saved" "$copy"
if "$test_home/checkout/scripts/update.sh" --check > "$test_home/pending.log" 2>&1; then
    echo 'Se consultó una actualización incompleta sin diagnosticarla' >&2; exit 1
fi
grep -q 'retro-update --recover' "$test_home/pending.log"
"$test_home/checkout/scripts/update.sh" --recover > "$test_home/recover.log"
[[ ! -e $XDG_STATE_HOME/retro-terminal/update-pending ]]
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/prompt") == compact ]]
mkfifo "$XDG_STATE_HOME/retro-terminal/update-pending"
if "$test_home/checkout/scripts/update.sh" --check > "$test_home/fifo.log" 2>&1; then
    echo 'Se aceptó un marcador FIFO' >&2; exit 1
fi
grep -q 'Marcador de actualización inválido' "$test_home/fifo.log"
rm -- "$XDG_STATE_HOME/retro-terminal/update-pending"

# Una instalación interrumpida tras el merge puede dejar un enlace a medio reparar.
python3 "$test_home/checkout/scripts/theme.py" create personal
python3 "$test_home/checkout/scripts/theme.py" personal > "$test_home/personal-theme.log"
python3 "$test_home/checkout/scripts/preferences.py" set font 'Monospace'
mkdir -p "$XDG_DATA_HOME/fish"
printf 'historial propio\n' > "$XDG_DATA_HOME/fish/fish_history"
history_before=$(sha256sum "$XDG_DATA_HOME/fish/fish_history" | cut -d' ' -f1)
palette_before=$(sha256sum "$XDG_CONFIG_HOME/retro-terminal/themes/personal/palette.toml" | cut -d' ' -f1)
manual=$(python3 "$test_home/checkout/scripts/snapshot.py" create --label manual)
manual_id=${manual##* }
manual_before=$(sha256sum "$XDG_STATE_HOME/retro-terminal/snapshots/$manual_id/snapshot.json" | cut -d' ' -f1)
python3 - "$test_home/source/scripts/common.sh" <<'PY'
from pathlib import Path
import sys
path = Path(sys.argv[1])
source = path.read_text()
needle = '    if [[ -L $dest ]] && [[ $(readlink -- "$dest") == "$source" ]] && managed_target "$dest"; then'
injected = '''    if [[ ${RETRO_TEST_FAIL_LINK:-0} == 1 && $dest == "$CONFIG_HOME/fish/config.fish" ]]; then
        run rm -- "$dest"
        fail 'Fallo simulado después del merge'
    fi
'''
assert needle in source
path.write_text(source.replace(needle, injected + needle, 1))
PY
printf '0.5.2\n' > "$test_home/source/VERSION"
git -C "$test_home/source" add .
git -C "$test_home/source" -c user.name='Retro Test' -c user.email='test@example.invalid' commit -qm 'test: interrupt fixture'
git -C "$test_home/source" push -q origin main
if RETRO_TEST_FAIL_LINK=1 "$test_home/checkout/scripts/update.sh" --apply > "$test_home/interrupted.log" 2>&1; then
    echo 'La instalación simulada debería fallar' >&2; exit 1
fi
[[ $(cat "$test_home/checkout/VERSION") == 0.5.2 ]]
[[ ! -e $XDG_CONFIG_HOME/fish/config.fish ]]
pending=$XDG_STATE_HOME/retro-terminal/update-pending
[[ -f $pending ]]
pending_id=$(< "$pending")
[[ -f $XDG_STATE_HOME/retro-terminal/snapshots/$pending_id/snapshot.json ]]
pending_before=$(sha256sum "$XDG_STATE_HOME/retro-terminal/snapshots/$pending_id/snapshot.json" | cut -d' ' -f1)
snapshots_before=$(find "$XDG_STATE_HOME/retro-terminal/snapshots" -mindepth 1 -maxdepth 1 -type d | wc -l)
printf 'archivo ajeno\n' > "$XDG_CONFIG_HOME/fish/config.fish"
if "$test_home/checkout/scripts/update.sh" --recover > "$test_home/recover-conflict.log" 2>&1; then
    echo 'La recuperación debería respetar el archivo ajeno' >&2; exit 1
fi
[[ $(< "$pending") == "$pending_id" ]]
[[ $(< "$XDG_CONFIG_HOME/fish/config.fish") == 'archivo ajeno' ]]
rm -- "$XDG_CONFIG_HOME/fish/config.fish"
python3 "$test_home/checkout/scripts/preferences.py" set prompt standard
if RETRO_TEST_FAIL_LINK=1 "$test_home/checkout/scripts/update.sh" --recover > "$test_home/recover-interrupted-again.log" 2>&1; then
    echo 'La recuperación simulada debería fallar otra vez' >&2; exit 1
fi
[[ $(< "$pending") == "$pending_id" && ! -e $XDG_CONFIG_HOME/fish/config.fish ]]
[[ $(sha256sum "$XDG_STATE_HOME/retro-terminal/snapshots/$pending_id/snapshot.json" | cut -d' ' -f1) == "$pending_before" ]]
"$test_home/checkout/scripts/update.sh" --recover > "$test_home/recover-interrupted.log"
[[ ! -e $pending && -L $XDG_CONFIG_HOME/fish/config.fish ]]
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/prompt") == compact ]]
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/font") == Monospace ]]
[[ $(readlink "$XDG_CONFIG_HOME/retro-terminal/current") == "$XDG_CONFIG_HOME/retro-terminal/themes/personal" ]]
[[ $(sha256sum "$XDG_CONFIG_HOME/retro-terminal/themes/personal/palette.toml" | cut -d' ' -f1) == "$palette_before" ]]
[[ $(sha256sum "$XDG_DATA_HOME/fish/fish_history" | cut -d' ' -f1) == "$history_before" ]]
[[ $(sha256sum "$XDG_STATE_HOME/retro-terminal/snapshots/$manual_id/snapshot.json" | cut -d' ' -f1) == "$manual_before" ]]
[[ -f $XDG_STATE_HOME/retro-terminal/snapshots/$pending_id/snapshot.json ]]
[[ $(find "$XDG_STATE_HOME/retro-terminal/snapshots" -mindepth 1 -maxdepth 1 -type d | wc -l) -eq $snapshots_before ]]
if "$test_home/checkout/scripts/update.sh" --recover > "$test_home/recover-repeat.log" 2>&1; then
    echo 'Una segunda recuperación sin marcador debería indicar que ya terminó' >&2; exit 1
fi
[[ -L $XDG_CONFIG_HOME/fish/config.fish && ! -e $pending ]]
printf 'Actualización limpia, fast-forward, respaldo y funciones nuevas: OK\n'
