# Solución de problemas

- **Menú sin fzf:** `retro` usa automáticamente números. Enter, 0, Esc o Ctrl+C cancelan. `NO_COLOR=1 retro` evita color.
- **No se ve la animación:** comprueba una TTY interactiva con espacio suficiente; `retro-animation preview core` explica el tamaño mínimo. No aparece en SSH ni en paneles internos de Workspace.
- **No se oye un sonido:** `retro-sound test startup` requiere `pw-play`, `paplay` o `aplay`; el sonido está desactivado inicialmente.
- **Workspace no abre:** instala Tmux opcional y Fish. `retro-doctor` revisa enlaces, permisos y socket. Sal de un Tmux ajeno antes de adjuntar Retro. Las definiciones persisten tras reiniciar, pero los procesos no.
- **Ruta de panel ausente:** corrige la definición con `retro-workspace edit NOMBRE --panel-path VENTANA N RUTA`; no se ejecuta un proceso alternativo automáticamente.
- **Portapapeles ausente:** `retro-clipboard status` indica el backend o la dependencia necesaria para X11 o Wayland.
- **Archivo ajeno o enlace rechazado:** revisa el destino. `--replace` solo sirve para las configuraciones gestionadas por el instalador y crea respaldo. Las importaciones rechazan enlaces y campos desconocidos.
- **Actualización interrumpida:** usa `retro-update --recover` antes de repetir `--check` o `--apply`.

Para reproducir el inicio del núcleo frente a otra versión usa `python3 scripts/benchmark-refinement.py RUTA_BASE RUTA_CANDIDATA --samples 9`; crea XDG temporal y no toca preferencias personales.

- **El nombre del panel cambia o muestra una ruta:** recrea la sesión tras editar la definición (`retro-workspace stop NOMBRE` con confirmación, luego `open`). Los nombres 0.11.1 se guardan en `@retro_panel_name`; sin nombre se muestra el directorio actual. `save` recupera el metadato, no el título OSC de la shell.
- **Los paneles aparecen en otro orden:** usa los índices 1 superior izquierdo, 2 superior derecho, 3 inferior izquierdo y 4 inferior derecho. Si se reorganiza manualmente en una forma no representable, `save` la rechaza. Ajusta a cuadrícula antes de guardar.
- **El título de ventana no muestra Retro Workspace:** comprueba la opción de títulos de Konsole o Kitty y que estás adjunto a la sesión Retro. Tmux no puede garantizar restaurar el título exacto anterior al desconectar en todos los emuladores.
- **Prompt cortado:** bajo 64 columnas Fish selecciona `starship-narrow.toml` automáticamente; abre un prompt nuevo después de redimensionar. No altera el formato estándar o compacto guardado.
