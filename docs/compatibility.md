# Matriz de compatibilidad

| Entorno | Estado | Alcance de la evidencia |
| --- | --- | --- |
| Debian 13 | CI automatizado | Shell, configuración, instalación y Tmux aislado |
| Arch Linux | CI automatizado | Las mismas comprobaciones en contenedor Arch |
| Debian KDE/X11 | Comprobación gráfica previa | Instalación, Kitty y Konsole en 0.9/0.10 |
| CachyOS XFCE/X11 | Comprobación gráfica previa | Instalación y XFCE Terminal en 0.9/0.10 |
| Wayland | Pendiente de sesión gráfica real | Solo lógica estática y pruebas simuladas |
| Kitty, Konsole, XFCE Terminal | Configuración y pruebas existentes | La comprobación gráfica previa se indica arriba |
| Alacritty, Ghostty, WezTerm, VS Code | Configuración estática y pruebas automatizadas | Sin nueva inspección gráfica en 0.11 |

El CI de Arch no equivale a una validación completa de CachyOS. Las pruebas de Tmux usan socket y XDG temporales. La galería audiovisual necesita una TTY y, para escuchar sonidos, un backend local disponible. No se atribuyen capturas ni pruebas gráficas nuevas a esta versión.


En 0.11.1, el título dinámico de Retro Workspace usa `set-titles` de Tmux solo en su servidor privado. Konsole puede mostrar `python3` con su formato `%n` (nombre del programa); Retro cambia temporalmente el formato de la pestaña actual a `%w` por DBus y recupera el valor previo al desconectar. La lógica tiene prueba automatizada con DBus simulado; falta comprobar visualmente esta corrección en Konsole real. Kitty admite títulos OSC, pero su restauración visual exacta aún requiere comprobación. Para otros emuladores no se afirma comportamiento visual verificado. Wayland continúa pendiente de sesión real.

Referencia adicional del usuario en 0.11.1: uso cotidiano en Debian 13, actualización y preferencias conservadas, Smart Experience validado en Konsole. Esto no completa la prueba gráfica de Workspace, Wayland ni CachyOS para un candidato futuro. La [checklist de lanzamiento](release-checklist.md) separa esas verificaciones de la evidencia automatizada.
