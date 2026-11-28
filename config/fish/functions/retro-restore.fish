function retro-restore --description 'Restaurar un respaldo Retro Terminal'
    set -l source_file (realpath (functions --details retro-restore))
    set -l root (string replace -r '/config/fish/functions/retro-restore\.fish$' '' -- "$source_file")
    python3 "$root/scripts/snapshot.py" restore $argv
    set -l result $status
    if test $result -eq 0
        set -l config_home "$HOME/.config"
        set -q XDG_CONFIG_HOME; and set config_home "$XDG_CONFIG_HOME"
        set -l current "$config_home/retro-terminal/current"
        if test -r "$current/fish.fish"
            source "$current/fish.fish"
            __retro_starship_config
            __retro_profile_abbr
        end
    end
    return $result
end
