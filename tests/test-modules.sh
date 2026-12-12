#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
work=$(mktemp -d -t retro-modules.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
export HOME=$work/home XDG_CONFIG_HOME=$work/home/config XDG_STATE_HOME=$work/home/state XDG_DATA_HOME=$work/home/data
mkdir -p "$HOME"
mkdir -p "$work/bin"
cat > "$work/bin/jq" <<'BIN'
#!/usr/bin/env bash
[[ ${1:-} == --version ]] && { echo 'jq-test'; exit; }
exit 2
BIN
chmod +x "$work/bin/jq"
export PATH="$work/bin:$PATH"
"$root/install.sh" --dry-run --config-only --minimal --emulator none > "$work/dry-run.log"
[[ ! -e $XDG_CONFIG_HOME/retro-terminal/preferences ]]
"$root/install.sh" --config-only --minimal --emulator none > "$work/install.log"
python3 "$root/scripts/modules.py" list | grep '^jq.*inactivo' > /dev/null
python3 "$root/scripts/modules.py" deps delta > "$work/deps.log"
if [[ -f /etc/debian_version ]]; then grep -q 'paquete git-delta' "$work/deps.log"; fi
if python3 "$root/scripts/modules.py" install delta > "$work/install-denied.log" 2>&1; then
    echo 'Se autorizó instalación sin --yes' >&2; exit 1
fi
if python3 "$root/scripts/modules.py" enable atuin > "$work/missing.log" 2>&1; then
    echo 'Se habilitó Atuin ausente' >&2; exit 1
fi
python3 "$root/scripts/modules.py" enable jq
[[ $(cat "$XDG_CONFIG_HOME/retro-terminal/preferences/module_jq") == on ]]
fish -ic 'retro list; retro run jq --version' > "$work/palette.log"
grep -q 'Herramienta: jq' "$work/palette.log"
grep -q '^jq-test$' "$work/palette.log"
python3 "$root/scripts/modules.py" disable jq
if python3 "$root/scripts/modules.py" run jq --version > "$work/disabled.log" 2>&1; then
    echo 'Se ejecutó un módulo deshabilitado' >&2; exit 1
fi
if fish -ic 'retro list' | grep 'Herramienta: jq' > /dev/null; then
    echo 'La paleta carga un módulo deshabilitado' >&2; exit 1
fi
fish -ic 'retro search respaldo' | grep 'Respaldo' > /dev/null
printf '7\n3\n' | fish -ic retro > "$work/numeric.log" 2> "$work/numeric-menu.log"
grep -q 'Resultado' "$work/numeric.log"
grep -q 'Número, /texto' "$work/numeric-menu.log"
if command -v fish >/dev/null; then
    fish -ic 'complete -C "retro-module enable j"' | grep jq > /dev/null
    fish -ic 'complete -C "retro run t"' | grep theme > /dev/null
fi
printf 'Paleta y módulos optativos: OK\n'
