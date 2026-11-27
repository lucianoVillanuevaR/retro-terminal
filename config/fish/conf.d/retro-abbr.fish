if not status is-interactive
    return
end
abbr -a -- gs 'git status --short --branch'
abbr -a -- ga 'git add'
abbr -a -- gc 'git commit'
abbr -a -- gp 'git push'
abbr -a -- gl 'git log --oneline -10'
abbr -a -- .. 'cd ..'
abbr -a -- ... 'cd ../..'
abbr -a -- mkd 'mkdir -p'
if command -q docker
    abbr -a -- dps 'docker ps'
    abbr -a -- dimg 'docker images'
    abbr -a -- dc 'docker compose'
end
if command -q fastfetch
    abbr -a -- sysinfo 'fastfetch'
end
if command -q eza
    abbr -a -- ll 'eza -lah --group-directories-first'
    abbr -a -- la 'eza -a'
end
