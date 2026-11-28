function __retro_profile_abbr --description 'Abreviaciones del perfil activo'
    for name in gs ga gc gp gl dps dimg dc np py venv psg ports logs ll la sysinfo
        abbr --erase -- $name 2>/dev/null
    end
    set -l config_home "$HOME/.config"
    set -q XDG_CONFIG_HOME; and set config_home "$XDG_CONFIG_HOME"
    set -l profile developer
    set -l file "$config_home/retro-terminal/preferences/profile"
    if test -r "$file"
        set profile (string trim -- (cat "$file"))
    end
    switch $profile
        case developer
            abbr -a -- gs 'git status --short --branch'
            abbr -a -- ga 'git add'
            abbr -a -- gc 'git commit'
            abbr -a -- gp 'git push'
            abbr -a -- gl 'git log --oneline -10'
            command -q docker; and abbr -a -- dps 'docker ps'
            command -q docker; and abbr -a -- dimg 'docker images'
            command -q docker; and abbr -a -- dc 'docker compose'
            command -q npm; and abbr -a -- np 'npm run'
            command -q python3; and abbr -a -- py 'python3'
            command -q python3; and abbr -a -- venv 'python3 -m venv'
        case system
            abbr -a -- psg 'ps aux'
            command -q ss; and abbr -a -- ports 'ss -tulpen'
            command -q journalctl; and abbr -a -- logs 'journalctl -xe'
            command -q fastfetch; and abbr -a -- sysinfo 'fastfetch'
        case classic
            abbr -a -- ll 'ls -lah'
            abbr -a -- la 'ls -a'
        case minimal
    end
    if test "$profile" != classic
        command -q eza; and abbr -a -- ll 'eza -lah --group-directories-first'
        command -q eza; and abbr -a -- la 'eza -a'
    end
end
