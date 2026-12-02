# Arquitectura de Retro Workspace 0.11.1

El inicio de Fish conserva el núcleo 0.9.0. Las funciones nuevas se enlazan durante la instalación y cargan Python solo cuando se invocan. `retro-experience.fish` comprueba `RETRO_WORKSPACE_PANEL` tras confirmar TTY interactiva; no inicia procesos nuevos por esta opción.

## Estado

`workspaces.json` y `marks.json` están en `${XDG_CONFIG_HOME}/retro-terminal/`, con permisos 0600. `scripts/workspace_store.py` acepta únicamente versiones, campos, nombres, rutas y distribuciones definidos. Escribe de forma atómica, con límite de 64 KiB y rechazo de enlaces. Las preferencias visuales siguen en `preferences/`; los temas, en `themes/` y `current`. El socket del servidor privado está en `${XDG_STATE_HOME}/retro-terminal/workspace-tmux.sock`.

Las definiciones versión 2 contienen un directorio raíz, una lista ordenada de ventanas con 1, 2 o 4 paneles, directorios y nombres por panel, selección de ventana y panel, y ratón opcional. No existe campo de comando. Las definiciones versión 1 se aceptan, se amplían en memoria y se guardan como versión 2 al editarlas. Las plantillas crean Fish en todos los paneles. Al abrir, el gestor consulta el servidor privado; si la sesión ya existe y lleva `@retro_workspace=1`, se adjunta sin recrear. `remove` borra solo JSON; `stop` exige confirmación y mata únicamente la sesión marcada. Las ediciones persistentes surten efecto al recrear la sesión. Un Tmux externo no se adjunta ni se modifica.

`save` requiere una sesión Retro activa marcada, lee `list-windows` y `list-panes` del socket privado y valida nombres, directorios y tamaños de distribución antes de escribir atómicamente. Se conservan rutas, títulos y selección; se omiten comandos, entorno, historial y contenido. Las rutas raíz, por ventana y por panel se eliminan del intercambio portable salvo solicitud explícita. El ratón se configura por sesión; las paletas generan una opción global desactivada por defecto. La barra muestra ventanas, actividad y título del panel activo sin proceso residente.

## Búsqueda y portapapeles

`retro-search` usa `fd`/`fdfind` o `rg` para archivos y `rg --json` para contenido. El alcance es el directorio actual, con `.gitignore` activo incluso fuera de un repositorio Git. El selector pasa índices numéricos a fzf y mantiene rutas separadas de sus comandos de previsualización; abre archivos con argumentos de proceso, sin shell. Las funciones Fish `retro-search dirs` y `retro-jump` leen rutas terminadas en NUL y ejecutan `cd` en la shell actual.

`retro-copy` y `retro-paste` seleccionan herramientas Wayland o X11 según las variables de sesión y disponibilidad. Copian bytes de argumentos o stdin y escriben stdout apto para pipelines. No guardan contenido, no crean historial y no tienen hooks de inicio.

## Ciclo de vida y compatibilidad

El instalador enlaza las funciones nuevas mediante el descubrimiento de `config/fish/functions/*.fish`; `--dry-run` sigue sin escribir y `--uninstall` retira los enlaces gestionados. Los datos personales JSON permanecen en XDG para reinstalación. `snapshot.py` incluye ambos archivos y acepta respaldos 0.9.0 sin ellos. `portable.py` conserva el formato 1 de preferencias y ofrece formato 2 cuando se solicita `--include-workspace`; las rutas se omiten por defecto. Las cuatro paletas generan `tmux.conf`, incluidos los temas personales. Las integraciones de emulador no modifican este estado.

## Orden, nombres y geometría en 0.11.1

La creación divide primero en columnas y luego cada columna en dos filas. Los índices persistidos son 1 superior izquierdo, 2 superior derecho, 3 inferior izquierdo y 4 inferior derecho, independientemente del índice interno de Tmux. `save` ordena por coordenadas visuales, comprueba la cuadrícula y conserva rutas, nombres y panel activo con esa asociación. Para una distribución redimensionada guarda la cadena de geometría de Tmux validada; al recrearla verifica que no reordene los paneles. Las definiciones anteriores sin geometría siguen siendo válidas. Una distribución de dos paneles verticales o una de cuatro que no sea cuadrícula se rechaza al guardar.

Cada nombre personalizado vive en la opción de panel `@retro_panel_name`. El borde y la barra de la sesión privada la leen; si falta, muestran el nombre del directorio actual. `pane_title` puede cambiar por Fish, aplicaciones u OSC y ya no se usa como fuente de datos. El título de ventana se solicita mediante `set-titles` en el servidor privado con un nombre validado ASCII. En Konsole, el formato predeterminado `%d : %n` puede mostrar `python3` porque `%n` representa el programa; durante `attach`, una llamada DBus a la sesión actual cambia temporalmente el formato a `%w`, que representa el título dinámico, y un bloque `finally` restaura el formato previo. Si DBus no está disponible no se cambia el perfil. La corrección tiene prueba simulada; su resultado visual real en Konsole y Kitty sigue pendiente. Otros emuladores pueden ignorar la solicitud.

Tmux 3.8 serializa la geometría como JSON y versiones anteriores usan una cadena clásica. Ambos formatos se validan con límites y campos cerrados para restauración local. Los intercambios portables (`retro-workspace export/import` y `retro-export/import --include-workspace`) omiten la geometría específica de Tmux; conservan el orden, rutas opcionales, nombres y selección y recrean una cuadrícula predeterminada en la máquina destino. Los respaldos XDG locales sí conservan la geometría.
