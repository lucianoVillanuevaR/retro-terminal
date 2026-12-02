function __retro_starship_config --description 'Elegir prompt Retro Terminal sin procesos externos'
    set -l config_home "$HOME/.config"
    set -q XDG_CONFIG_HOME; and set config_home "$XDG_CONFIG_HOME"
    set -l current "$config_home/retro-terminal/current"
    set -l prompt standard
    set -l preference "$config_home/retro-terminal/preferences/prompt"
    if test -r "$preference"
        read prompt < "$preference"
    end
    if set -q COLUMNS; and test "$COLUMNS" -lt 64
        if test "$prompt" = compact; and test -r "$current/starship-compact-narrow.toml"
            set -gx STARSHIP_CONFIG "$current/starship-compact-narrow.toml"
        else if test -r "$current/starship-narrow.toml"
            set -gx STARSHIP_CONFIG "$current/starship-narrow.toml"
        end
    else if test "$prompt" = compact; and test -r "$current/starship-compact.toml"
        set -gx STARSHIP_CONFIG "$current/starship-compact.toml"
    else if test -r "$current/starship.toml"
        set -gx STARSHIP_CONFIG "$current/starship.toml"
    end
end
