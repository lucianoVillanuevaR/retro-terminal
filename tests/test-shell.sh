#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
test_home=$(mktemp -d -t retro-shell.XXXXXXXX)
trap 'rm -rf -- "$test_home"' EXIT
export HOME=$test_home XDG_STATE_HOME=$test_home/state FAKE_SHELL_FILE=$test_home/login-shell
mkdir -p "$test_home/bin"
real_fish=$(command -v fish)
[[ -n $real_fish ]] || { echo 'Fish es necesario para esta prueba' >&2; exit 1; }
ln -s -- "$real_fish" "$test_home/bin/fish"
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
source "$root/scripts/shell-path.sh"
printf '%s\n' "$real_fish" > "$test_home/shells"
registered_shell "$test_home/bin/fish" "$test_home/shells"
[[ $REPLY == "$real_fish" ]]
same_shell "$test_home/bin/fish" "$real_fish"
ln -s -- /bin/true "$test_home/bin/not-registered"
if registered_shell "$test_home/bin/not-registered" "$test_home/shells"; then
    echo 'Se aceptó un ejecutable no registrado' >&2
    exit 1
fi
printf '%s\n%s\n' "$test_home/bin/fish" "$real_fish" > "$test_home/shells"
registered_shell "$test_home/bin/fish" "$test_home/shells"
[[ $REPLY == "$test_home/bin/fish" ]]
printf '%s\n' "$test_home/bin/not-registered" > "$FAKE_SHELL_FILE"
if "$root/install.sh" --set-default-shell > "$test_home/unregistered.log" 2>&1; then
    echo 'Se aceptó una shell anterior no registrada' >&2
    exit 1
fi
[[ ! -e $XDG_STATE_HOME/retro-terminal/login-shell-previous ]]
printf '/bin/bash\n' > "$FAKE_SHELL_FILE"
"$root/install.sh" --set-default-shell --dry-run > "$test_home/set-dry.log"
[[ $(cat "$FAKE_SHELL_FILE") == /bin/bash && ! -e $XDG_STATE_HOME/retro-terminal/login-shell-previous ]]
"$root/install.sh" --set-default-shell > "$test_home/set.log"
selected=$(cat "$FAKE_SHELL_FILE")
grep -Fxq -- "$selected" /etc/shells
same_shell "$selected" "$test_home/bin/fish"
previous=$(head -n 1 "$XDG_STATE_HOME/retro-terminal/login-shell-previous")
grep -Fxq -- "$previous" /etc/shells
same_shell "$previous" /bin/bash
"$root/install.sh" --set-default-shell > "$test_home/repeat.log"
printf '/bin/sh\n' > "$FAKE_SHELL_FILE"
if "$root/install.sh" --restore-default-shell > "$test_home/changed.log" 2>&1; then
    echo 'Se restauró pese a un cambio de shell externo' >&2
    exit 1
fi
printf '%s\n' "$test_home/bin/fish" > "$FAKE_SHELL_FILE"
"$root/install.sh" --restore-default-shell --dry-run > "$test_home/restore-dry.log"
[[ $(cat "$FAKE_SHELL_FILE") == "$test_home/bin/fish" ]]
"$root/install.sh" --restore-default-shell > "$test_home/restore.log"
same_shell "$(cat "$FAKE_SHELL_FILE")" /bin/bash
[[ ! -e $XDG_STATE_HOME/retro-terminal/login-shell-previous ]]
printf 'Cambio de shell voluntario y reversible con chsh simulado: OK\n'
