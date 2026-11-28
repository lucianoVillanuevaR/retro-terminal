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
printf 'Actualización limpia, fast-forward, respaldo y funciones nuevas: OK\n'
