#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
test_home=$(mktemp -d -t retro-shell.XXXXXXXX)
trap 'rm -rf -- "$test_home"' EXIT
export HOME=$test_home XDG_STATE_HOME=$test_home/state FAKE_SHELL_FILE=$test_home/login-shell
mkdir -p "$test_home/bin"
printf '/bin/bash\n' > "$FAKE_SHELL_FILE"
cat > "$test_home/bin/getent" <<'SH'
#!/usr/bin/env bash
[[ $1 == passwd ]] || exit 2
printf 'test:x:1000:1000::/tmp:%s\n' "$(cat "$FAKE_SHELL_FILE")"
SH
cat > "$test_home/bin/chsh" <<'SH'
#!/usr/bin/env bash
[[ $1 == -s && $# == 3 ]] || exit 2
printf '%s\n' "$2" > "$FAKE_SHELL_FILE"
SH
chmod +x "$test_home/bin/getent" "$test_home/bin/chsh"
export PATH="$test_home/bin:$PATH"
"$root/install.sh" --set-default-shell --dry-run > "$test_home/set-dry.log"
[[ $(cat "$FAKE_SHELL_FILE") == /bin/bash && ! -e $XDG_STATE_HOME/retro-terminal ]]
"$root/install.sh" --set-default-shell > "$test_home/set.log"
[[ $(cat "$FAKE_SHELL_FILE") == "$(command -v fish)" ]]
[[ $(head -n 1 "$XDG_STATE_HOME/retro-terminal/login-shell-previous") == /bin/bash ]]
"$root/install.sh" --set-default-shell > "$test_home/repeat.log"
printf '/bin/sh\n' > "$FAKE_SHELL_FILE"
if "$root/install.sh" --restore-default-shell > "$test_home/changed.log" 2>&1; then
    echo 'Se restauró pese a un cambio de shell externo' >&2
    exit 1
fi
printf '%s\n' "$(command -v fish)" > "$FAKE_SHELL_FILE"
"$root/install.sh" --restore-default-shell --dry-run > "$test_home/restore-dry.log"
[[ $(cat "$FAKE_SHELL_FILE") == "$(command -v fish)" ]]
"$root/install.sh" --restore-default-shell > "$test_home/restore.log"
[[ $(cat "$FAKE_SHELL_FILE") == /bin/bash && ! -e $XDG_STATE_HOME/retro-terminal/login-shell-previous ]]
printf 'Cambio de shell voluntario y reversible con chsh simulado: OK\n'
