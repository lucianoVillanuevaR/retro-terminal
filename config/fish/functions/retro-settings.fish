function retro-settings --description 'Preferencias Retro Terminal'
    set -l source_file (realpath (functions --details retro-settings))
    set -l root (string replace -r '/config/fish/functions/retro-settings\.fish$' '' -- "$source_file")
    python3 "$root/scripts/settings.py" $argv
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
