# Fish aporta completado, sugerencias e iluminación de sintaxis de forma nativa.
if not status is-interactive
    return
end
set -g fish_greeting
set -g fish_color_normal D5C4A1
set -g fish_color_command 8EC07C
set -g fish_color_keyword D8B45B
set -g fish_color_param D5C4A1
set -g fish_color_error CC7866
set -g fish_color_comment 928374
set -g fish_color_autosuggestion 665C54
set -g fish_color_valid_path 83A598
set -g fish_color_cwd 83A598
set -g fish_color_search_match --background=282C2D
set -g fish_color_selection --background=665C54

if command -q starship
    starship init fish | source
end
if command -q zoxide
    zoxide init fish | source
end
if command -q fzf
    fzf --fish | source
    set -gx FZF_DEFAULT_OPTS '--color=bg:#1D2021,bg+:#282C2D,fg:#D5C4A1,fg+:#EBDBB2,hl:#D8B45B,hl+:#E5C574,pointer:#8EC07C,info:#83A598,border:#665C54'
    if command -q fdfind
        set -gx FZF_DEFAULT_COMMAND 'fdfind --type f --hidden --exclude .git'
    else if command -q fd
        set -gx FZF_DEFAULT_COMMAND 'fd --type f --hidden --exclude .git'
    else if command -q rg
        set -gx FZF_DEFAULT_COMMAND 'rg --files --hidden -g !.git'
    end
end
