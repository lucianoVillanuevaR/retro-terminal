function retro-import --description 'Preferencias portables Retro Terminal'
    set -l root (string replace -r '/config/fish/functions/retro-import\.fish$' '' -- (realpath (functions --details retro-import)))
    python3 "$root/scripts/portable.py" import $argv; or return $status
    set -l config_home "$HOME/.config"
    set -q XDG_CONFIG_HOME; and set config_home "$XDG_CONFIG_HOME"
    if test -r "$config_home/retro-terminal/current/fish.fish"
        source "$config_home/retro-terminal/current/fish.fish"
        __retro_starship_config
        __retro_profile_abbr
    end
end
