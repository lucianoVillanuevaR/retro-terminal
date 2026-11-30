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


En 0.11.1, el título dinámico de Retro Workspace usa la capacidad `set-titles` de Tmux solo en su servidor privado. Konsole y Kitty admiten títulos de terminal, pero la restauración exacta tras detach depende de su configuración y requiere comprobación gráfica. Para otros emuladores no se afirma comportamiento visual verificado. Wayland continúa pendiente de sesión real; las pruebas Tmux y XDG son automatizadas y no sustituyen esa revisión.
