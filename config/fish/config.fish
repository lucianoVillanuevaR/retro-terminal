# Fish aporta completado, sugerencias e iluminación de sintaxis de forma nativa.
if not status is-interactive
    return
end
set -g fish_greeting
set -l retro_config_home "$HOME/.config"
set -q XDG_CONFIG_HOME; and set retro_config_home "$XDG_CONFIG_HOME"
set -l retro_current "$retro_config_home/retro-terminal/current"
if test -r "$retro_current/fish.fish"
    source "$retro_current/fish.fish"
    __retro_short_pwd
    __retro_starship_config
end

if command -q starship
    starship init fish | source
end
function __retro_prompt_resize --on-variable COLUMNS
    __retro_starship_config
end
if command -q zoxide
    zoxide init fish | source
end
if command -q fzf
    fzf --fish | source
    if command -q fdfind
        set -gx FZF_DEFAULT_COMMAND 'fdfind --type f --hidden --exclude .git'
    else if command -q fd
        set -gx FZF_DEFAULT_COMMAND 'fd --type f --hidden --exclude .git'
    else if command -q rg
        set -gx FZF_DEFAULT_COMMAND 'rg --files --hidden -g !.git'
    end
end
