function retro-help --description 'Atajos y comandos de Retro Terminal'
    set -l config_home "$HOME/.config"
    set -q XDG_CONFIG_HOME; and set config_home "$XDG_CONFIG_HOME"
    set -l theme (basename (realpath "$config_home/retro-terminal/current" 2>/dev/null))
    set -l display_theme 'Desconocido'
    switch $theme
        case retro-dark; set display_theme 'Retro Dark'
        case retro-amber; set display_theme 'Retro Amber'
        case retro-forest; set display_theme 'Retro Forest'
        case retro-midnight; set display_theme 'Retro Midnight'
        case '*'; set display_theme $theme
    end
    printf 'Retro Terminal · %s\n' "$display_theme"
    set -l emulator none
    if test "$TERM_PROGRAM" = vscode
        set emulator none
    else if set -q KONSOLE_VERSION
        set emulator konsole
    else if set -q GHOSTTY_RESOURCES_DIR
        set emulator ghostty
    else if set -q ALACRITTY_SOCKET
        set emulator alacritty
    else if set -q KITTY_WINDOW_ID
        set emulator kitty
    else if test -r "$config_home/retro-terminal/preferences/emulator"
        read emulator < "$config_home/retro-terminal/preferences/emulator"
    end
    switch $emulator
        case kitty
            printf '%s\n' '' 'Kitty'
            printf '%s\n' '  Ctrl+Shift+Enter       nuevo panel' '  Ctrl+Shift+T           nueva pestaña' '  Ctrl+Shift+W           cerrar panel' '  Ctrl+Shift+H/J/K/L     mover entre paneles' '  Ctrl+Shift+←/→         cambiar pestaña' '  Ctrl+Shift+C/V         copiar/pegar' '  Ctrl+Shift++/-/0       tamaño de fuente' '  Ctrl+Shift+F5          recargar configuración'
        case konsole
            printf '%s\n' '' 'Konsole'
            printf '%s\n' '  Ctrl+Shift+T           nueva pestaña' '  Ctrl+Shift+W           cerrar pestaña' '  Ctrl+Shift+C/V         copiar/pegar' '  Ajustes adicionales: Configuración > Configurar atajos'
        case xfce
            printf '%s\n' '' 'XFCE Terminal'
            printf '%s\n' '  Ctrl+Shift+T           nueva pestaña' '  Ctrl+Shift+W           cerrar pestaña' '  Ctrl+Shift+C/V         copiar/pegar'
        case alacritty ghostty wezterm
            printf '%s\n' '' "$emulator" '  Consulta los atajos configurados en el emulador.'
    end
    printf '%s\n' '' 'Fish'
    printf '%s\n' '  Ctrl+R                 buscar en historial con fzf' '  Ctrl+T                 buscar archivo con fzf' '  Alt+C                  buscar directorio con fzf' '  .. ... mkd             navegación y archivos'
    abbr --query gs; and printf '%s\n' '  gs ga gc gp gl         Git'
    abbr --query dps; and printf '%s\n' '  dps dimg dc            Docker'
    abbr --query ll; and printf '%s\n' '  ll la                  listado'
    abbr --query sysinfo; and printf '%s\n' '  sysinfo                Fastfetch'
    printf '%s\n' '' 'Funciones'
    printf '%s\n' '  c [directorio]         cambiar o elegir directorio' '  view ARCHIVO           bat/batcat/cat' '  findfile PATRÓN        fd/fdfind/find' '  retro-help             esta ayuda' '  retro-info             versión, tema y herramientas' '  retro-doctor           diagnóstico de dependencias y enlaces' '  retro-theme [TEMA]     seleccionar paleta' '  retro-settings         menú de preferencias' '  retro-update --check   buscar actualizaciones' '  retro-update           actualizar con respaldo' '  retro-backup           crear respaldo' '  retro-backup list      listar respaldos' '  retro-restore ID       restaurar respaldo' '  retro-benchmark [N]    medir Fish y Starship'
    printf '%s\n' '  retro-profile          perfil de productividad' '  retro-export ARCHIVO   exportar preferencias' '  retro-import ARCHIVO   importar preferencias'
    printf '%s\n' '  retro-settings --set emulator konsole          usar perfil Fish de Konsole' '  retro-settings --set default-terminal konsole  terminal KDE predeterminada'
    printf '%s\n' '  retro-experience       activar o previsualizar la experiencia' '  retro-animation        Core, Orbit, velocidad y duración' '  retro-banner           estilo de bienvenida' '  retro-sound            sonido, volumen y eventos' '  retro-notify           avisos de tareas largas'
    printf '%s\n' '  retro                  paleta de comandos' '  retro search TEXTO     buscar en la paleta' '  retro-module list      módulos opcionales' '  retro-module deps N    dependencias de un módulo'
    printf '%s\n' '  retro-workspace        espacios Tmux opcionales' '  retro-mark             marcadores de directorios' '  retro-jump [NOMBRE]    cambiar al marcador en Fish' '  retro-search           archivos, directorios y contenido' '  retro-copy / paste     portapapeles local'
    printf '%s\n' '' 'Tmux Retro Workspace: Ctrl+B, luego c crea ventana; n/p cambia ventana; % divide vertical; " divide horizontal; flechas cambian panel; d desacopla.'
    if test "$emulator" = kitty
        printf '%s\n' '' 'Escritorio KDE: Ctrl+Alt+T abre Kitty si el atajo está configurado.'
    end
end
