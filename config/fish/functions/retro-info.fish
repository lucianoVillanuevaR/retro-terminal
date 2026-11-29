function retro-info --description 'Versión, tema y herramientas de Retro Terminal'
    set -l config_home "$HOME/.config"
    if set -q XDG_CONFIG_HOME
        set config_home "$XDG_CONFIG_HOME"
    end
    set -l project_version desconocida
    if test -r "$config_home/retro-terminal/VERSION"
        set project_version (string trim -- (cat "$config_home/retro-terminal/VERSION"))
    end
    set -l active_theme desconocido
    set -l current "$config_home/retro-terminal/current"
    if test -L "$current"
        set -l theme_name (basename (realpath "$current"))
        switch $theme_name
            case retro-dark; set active_theme 'Retro Dark'
            case retro-amber; set active_theme 'Retro Amber'
            case retro-forest; set active_theme 'Retro Forest'
            case retro-midnight; set active_theme 'Retro Midnight'
            case '*'; set active_theme $theme_name
        end
    end
    printf 'Retro Terminal %s\nTema: %s\n' "$project_version" "$active_theme"
    set -l selected none
    if test -r "$config_home/retro-terminal/preferences/emulator"
        read selected < "$config_home/retro-terminal/preferences/emulator"
    end
    printf 'Emulador seleccionado: %s\n' "$selected"
    set -l experience off
    if test -r "$config_home/retro-terminal/preferences/experience"
        read experience < "$config_home/retro-terminal/preferences/experience"
    end
    printf 'Retro Experience: %s\n' "$experience"
    if test "$experience" = on
        for key in animation banner sound notify
            set -l value predeterminado
            if test -r "$config_home/retro-terminal/preferences/$key"
                read value < "$config_home/retro-terminal/preferences/$key"
            end
            printf '  %s: %s\n' "$key" "$value"
        end
    end
    if test -r "$config_home/retro-terminal/preferences/profile"
        printf 'Perfil: %s\n' (string trim -- (cat "$config_home/retro-terminal/preferences/profile"))
    else
        printf 'Perfil: developer\n'
    end
    set -l core
    set -l extra
    for tool in fish starship fzf zoxide eza rg
        if command -q $tool
            set -a core $tool
        end
    end
    if command -q bat
        set -a core bat
    else if command -q batcat
        set -a core batcat
    end
    if command -q fd
        set -a core fd
    else if command -q fdfind
        set -a core fdfind
    end
    for tool in fastfetch btop lazygit yazi nvim tmux
        if command -q $tool
            set -a extra $tool
        end
    end
    printf 'Principales: %s\n' (string join ', ' -- $core)
    set -l emulators
    for tool in kitty konsole alacritty ghostty wezterm xfce4-terminal
        if command -q $tool
            set -a emulators $tool
        end
    end
    if test (count $emulators) -gt 0
        printf 'Emuladores disponibles: %s\n' (string join ', ' -- $emulators)
    else
        printf '%s\n' 'Emuladores disponibles: ninguno'
    end
    if test (count $extra) -gt 0
        printf 'Opcionales: %s\n' (string join ', ' -- $extra)
    else
        printf '%s\n' 'Opcionales: ninguno'
    end
    set -l root (string replace -r '/config/fish/functions/retro-info\.fish$' '' -- (realpath (functions --details retro-info)))
    python3 "$root/scripts/workspace-status.py" info
end
