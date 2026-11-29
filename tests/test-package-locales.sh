#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd)
work=$(mktemp -d -t retro-locales.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
cat > "$work/apt-cache" <<'SH'
#!/usr/bin/env bash
[[ $LC_ALL == C ]] || exit 30
printf '  Candidate: 1.2.3\n'
SH
cat > "$work/pacman" <<'SH'
#!/usr/bin/env bash
[[ $LC_ALL == C ]] || exit 30
printf 'Version         : 1.2.3\n'
SH
chmod +x "$work/apt-cache" "$work/pacman"
export PATH="$work:$PATH"
# shellcheck source=../scripts/packages.sh
source "$root/scripts/packages.sh"
unset LC_ALL
for locale in es_ES.UTF-8 en_US.UTF-8; do
    export LANG=$locale
    [[ $(package_candidate apt fish) == 1.2.3 ]]
    [[ $(package_candidate pacman fish) == 1.2.3 ]]
done
cat > "$work/apt-cache" <<'SH'
#!/usr/bin/env bash
[[ $LC_ALL == C ]] || exit 30
printf '  Candidate: (none)\n'
SH
detect_pm() { echo apt; }
command() { if [[ $1 == -v ]]; then return 1; fi; builtin command "$@"; }
output=$(install_packages minimal none)
[[ $output == *'Paquetes faltantes sin candidato:'* ]]
[[ $output != *'Dependencias solicitadas ya instaladas.'* ]]
printf 'APT y Pacman con locales es/en; faltantes sin candidato: OK\n'
