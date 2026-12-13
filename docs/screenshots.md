# Capturas reales de KDE/X11

Los dos README presentan cuatro capturas reales en una cuadrícula 2×2, sin desplegables. Los cuatro temas y los GIF Core/Orbit existentes también permanecen visibles. Cada fotografía enlaza a su PNG completo.

## Tomas realizadas

| Archivo | Contenido real |
| --- | --- |
| [konsole-terminal-desktop.png](../assets/screenshots/konsole-terminal-desktop.png) | Fastfetch y `retro-info`, con prompt Fish/Starship de dos líneas |
| [konsole-control-center-desktop.png](../assets/screenshots/konsole-control-center-desktop.png) | Control Center, Forest y las ocho categorías completas |
| [konsole-settings-desktop.png](../assets/screenshots/konsole-settings-desktop.png) | Retro Settings y sus siete categorías completas |
| [konsole-workspace-desktop.png](../assets/screenshots/konsole-workspace-desktop.png) | Cuatro paneles en orden visual: Git, Files, Monitor y Tests |

Sesión real Debian 13, KDE/X11 y Konsole 25.04.2. Las cuatro imágenes usan la misma ventana centrada, sin maximizar, de aproximadamente 1400 × 760 px. El encuadre final es de **1600 × 940 px**, con wallpaper real alrededor y sin paneles del escritorio ni otras aplicaciones.

Se copió el perfil personal **RetroTerminal** a un entorno temporal, conservando Forest y **Opacity=0.9**. Su fuente monoespaciada heredada, Monospace (DejaVu Sans Mono en este equipo), se amplió a **16 pt** únicamente en la copia temporal. La transparencia procede del compositor y del perfil; el wallpaper de agujero negro ya estaba configurado por el usuario. No se cambió ni se creó un fondo, ni se recompuso la terminal sobre otra imagen. El wallpaper no es un activo original del proyecto y su archivo fuente no se distribuye.

## Procedimiento y privacidad

- Instalación con HOME y rutas XDG temporales, sin paquetes ni cambios de shell de login. Se ejecutó primero el dry-run y después la instalación de configuración con Konsole y Forest.
- Solo se copiaron el perfil visual y su colorscheme. No se copiaron historial, credenciales, configuraciones de proyectos ni preferencias privadas. El prompt temporal utiliza las etiquetas de demostración `demo` y `retro-demo`.
- Fastfetch ejecutó únicamente OS, Kernel, Shell, Terminal, CPU, GPU, Memory y Colors. Se omitieron usuario, hostname, IP, red y discos personales. `retro-info` muestra el estado de la instalación aislada.
- Workspace ejecutó comandos reales sobre un proyecto Git temporal: estado y último commit, árbol de `src/tests/docs`, monitor limitado a ese repositorio y dos pruebas unitarias reales aprobadas. Su salida resumida omite únicamente el separador horizontal de unittest. El monitor no enumera procesos ni archivos personales.
- Se creó un escritorio virtual temporal y se movió únicamente la ventana de demostración. Se comprobó que era la única ventana normal de ese escritorio. Ninguna ventana personal se cerró ni se trasladó.
- Spectacle capturó el escritorio X11 compuesto. ImageMagick recortó el mismo rectángulo en todas las tomas y retiró metadatos; no escaló, recoloreó, ocultó texto ni añadió márgenes. Cada PNG final fue inspeccionado visualmente para comprobar privacidad, wallpaper y legibilidad.
- Se respetó el máximo de dos intentos por escena: Terminal 1, Control Center 2, Settings 1 y Workspace 2. La segunda toma de Control Center corrigió el reconocimiento del tema en el entorno temporal; la de Workspace mejoró el ajuste del texto a los paneles.
- Al terminar se cerraron el servidor Tmux privado y la instancia propia de Konsole, se restauró el escritorio original y se eliminó el escritorio temporal. Se verificaron por SHA-256 los archivos personales de Konsole y kdeglobals: permanecieron sin cambios.

No se ejecutó el automatizador anterior `docs/capture-desktop.py`: únicamente se reutilizó su función de creación del proyecto de demostración. No se añadió otro automatizador al repositorio.

## Activos anteriores y límites

Se conservan sin modificar las cuatro capturas de paletas (`terminal-dark.png`, `terminal-amber.png`, `terminal-forest.png`, `terminal-midnight.png`), los GIF `experience-core.gif` y `experience-orbit.gif`, los menús técnicos de Kitty y la galería. Las fotografías anteriores `terminal-demo.png` y `workspace.png` con fondo neutro siguen como registro histórico; la presentación principal usa las nuevas tomas con wallpaper real.

`benchmark.png` y `benchmark.txt` conservan su medición anterior; **no se repitieron benchmarks**. No se modificaron VERSION, código funcional, configuraciones ni workflows.

Estas imágenes documentan las cuatro escenas y el título visible de Workspace en esta sesión Debian KDE/X11. No acreditan el conjunto de operaciones gráficas de Workspace, Wayland, compatibilidad completa con CachyOS ni audición real. Esas verificaciones conservan sus límites y pendientes. No se esperó CI ni se hizo merge.

## Validación de la entrega

Sintaxis Bash/Fish/Python, generación de temas con `--check`, referencias locales de ambos README y geometría/metadatos de los PNG comprobados. ShellCheck no está disponible. Se completó un ciclo de instalación, reinstalación y desinstalación con XDG temporal. El dry-run no cambió configuración ni estado gestionado; la detección de fuente mediante Fontconfig creó su caché en el XDG_CACHE_HOME temporal vacío. No se modificó código para abordar ese efecto en esta entrega documental.
