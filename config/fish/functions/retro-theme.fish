function retro-theme --description 'Seleccionar paleta Retro Terminal'
    set -l source_file (realpath (functions --details retro-theme))
    set -l repo_root (string replace -r '/config/fish/functions/retro-theme\.fish$' '' -- "$source_file")
    if test "$repo_root" = "$source_file"
        echo 'No se encontró el repositorio Retro Terminal' >&2
        return 1
    end
    set -l choice
    if test (count $argv) -eq 0
        if not isatty stdin
            python3 "$repo_root/scripts/theme.py" list
            return 0
        end
        set choice (python3 "$repo_root/scripts/theme.py" choose)
        or return $status
        test -n "$choice"; or return 0
    else
        set choice $argv[1]
    end
    if contains -- "$choice" list preview validate create duplicate set export import reset
        python3 "$repo_root/scripts/theme.py" $argv
        return $status
    end
    python3 "$repo_root/scripts/theme.py" "$choice"; or return $status
    set -l config_home "$HOME/.config"
    set -q XDG_CONFIG_HOME; and set config_home "$XDG_CONFIG_HOME"
    set -l current "$config_home/retro-terminal/current"
    source "$current/fish.fish"
    __retro_starship_config
    set -l state_home "$HOME/.local/state"
    set -q XDG_STATE_HOME; and set state_home "$XDG_STATE_HOME"
    if test -S "$state_home/retro-terminal/workspace-tmux.sock"; and command -q tmux
        tmux -S "$state_home/retro-terminal/workspace-tmux.sock" source-file "$current/tmux.conf" 2>/dev/null
    end
    if set -q KITTY_WINDOW_ID
        echo 'Pestañas y bordes: Ctrl+Shift+F5 para recargar Kitty.'
    end
end
