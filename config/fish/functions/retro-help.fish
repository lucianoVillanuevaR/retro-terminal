function retro-help --description 'Atajos y comandos de Retro Terminal'
    printf '%s\n' 'Retro Terminal · Retro Dark' ''
    set -l config_home "$HOME/.config"
    set -q XDG_CONFIG_HOME; and set config_home "$XDG_CONFIG_HOME"
    if test -L "$config_home/kitty/kitty.conf"
        printf '%s\n' 'Kitty'
        printf '%s\n' '  Ctrl+Shift+Enter       nuevo panel' '  Ctrl+Shift+T           nueva pestaña' '  Ctrl+Shift+W           cerrar panel' '  Ctrl+Shift+H/J/K/L     mover entre paneles' '  Ctrl+Shift+←/→         cambiar pestaña' '  Ctrl+Shift+C/V         copiar/pegar' '  Ctrl+Shift++/-/0       tamaño de fuente' '  Ctrl+Shift+F5          recargar configuración'
    end
    printf '%s\n' '' 'Fish'
    printf '%s\n' '  Ctrl+R                 buscar en historial con fzf' '  Ctrl+T                 buscar archivo con fzf' '  Alt+C                  buscar directorio con fzf' '  .. ... mkd             navegación y archivos'
    abbr --query gs; and printf '%s\n' '  gs ga gc gp gl         Git'
    abbr --query dps; and printf '%s\n' '  dps dimg dc            Docker'
    abbr --query ll; and printf '%s\n' '  ll la                  listado con eza'
    abbr --query sysinfo; and printf '%s\n' '  sysinfo                Fastfetch'
    printf '%s\n' '' 'Funciones'
    printf '%s\n' '  c [directorio]         cambiar o elegir directorio' '  view ARCHIVO           bat/batcat/cat' '  findfile PATRÓN        fd/fdfind/find' '  retro-help             esta ayuda' '  retro-info             versión y herramientas' '  retro-doctor           diagnóstico de dependencias y enlaces' '  retro-theme [TEMA]     seleccionar paleta (list, dark, amber, forest, midnight)'
    if test -L "$config_home/kitty/kitty.conf"
        printf '%s\n' '' 'Escritorio KDE: Ctrl+Alt+T abre Kitty cuando el atajo está configurado.'
    end
end
