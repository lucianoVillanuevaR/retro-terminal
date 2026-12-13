# Capturas reales y galería

La galería de [README.md](../README.md) y [README.en.md](../README.en.md) muestra solo archivos existentes y revisados. Todas las capturas se guardan en `assets/screenshots/`; el banner de identidad es `assets/retro-terminal-banner.svg` y no representa una captura del producto.

## Disponible

| Archivo | Evidencia |
| --- | --- |
| [retro-palette-x11.png](../assets/screenshots/retro-palette-x11.png) | Ventana real de Kitty sobre X11 con el menú histórico de Retro Palette, anterior al Control Center actual. No demuestra el aspecto del RC, Wayland ni CachyOS. Se conserva sin editar. |

## Capturas pendientes

Estos nombres son un plan de captura, no enlaces a archivos inexistentes. No añadir imágenes vacías ni referencias Markdown hasta tener el PNG real y su revisión.

| Archivo previsto en `assets/screenshots/` | Escena real que obtener |
| --- | --- |
| `retro-control-center-x11.png` | Control Center actual: ejecutar `retro` en una ventana Kitty/X11 y mostrar las ocho categorías |
| `retro-themes-x11.png` | Cuatro ventanas Kitty/X11 con Dark, Amber, Forest y Midnight; cada una con XDG separado y `retro-info`, sin montaje ni recoloreado posterior |
| `retro-workspace-konsole-x11.png` | Workspace en Konsole/X11 con cuatro paneles nombrados y orden visual superior izquierdo/derecho, inferior izquierdo/derecho |
| `retro-experience-konsole-x11.png` | Un fotograma real de Core u Orbit durante una previsualización manual en Konsole/X11; no dibujar ni reconstruir la animación |
| `retro-narrow-no-color-x11.png` | Menú numérico a 40 columnas, `NO_COLOR=1`, con fuente monoespaciada normal |
| `retro-cachyos-xfce-x11.png` | Sesión real de CachyOS XFCE/X11 después de ejecutar y registrar la validación manual |
| `retro-wayland.png` | Sesión Wayland real con escritorio y emulador identificados; no reutilizar X11 ni un framebuffer virtual |

Si se usa otro emulador o sistema de ventanas, cambiar el nombre para reflejarlo y registrar el contexto. La captura de cuatro temas requiere cuatro instalaciones temporales independientes porque cada XDG tiene un único tema activo. Capturar el escritorio con las cuatro ventanas reales, evitando paneles del escritorio con datos personales.

## Preparar una sesión aislada

Requisitos: un escritorio real, el emulador elegido y las dependencias ya instaladas. No instalar paquetes ni fuentes, cambiar shell de login, modificar preferencias personales o ajustar KDE para obtener una imagen. No usar `--replace`, opciones de terminal predeterminada ni atajos globales.

Desde Bash, en el clon revisado, crea un HOME/XDG temporal. Ejemplo para Kitty, sin paquetes:

```bash
capture_root=$(mktemp -d -t retro-screenshot.XXXXXXXX)
export HOME="$capture_root/home"
export XDG_CONFIG_HOME="$capture_root/config"
export XDG_DATA_HOME="$capture_root/data"
export XDG_STATE_HOME="$capture_root/state"
export XDG_CACHE_HOME="$capture_root/cache"
mkdir -p "$HOME" "$XDG_CONFIG_HOME" "$XDG_DATA_HOME" "$XDG_STATE_HOME" "$XDG_CACHE_HOME"
./install.sh --config-only --minimal --emulator kitty --dry-run
./install.sh --config-only --minimal --emulator kitty
kitty --config "$XDG_CONFIG_HOME/kitty/kitty.conf"
```

No reemplazar `XDG_RUNTIME_DIR`, `DISPLAY`, `WAYLAND_DISPLAY` ni las variables de la sesión gráfica: el emulador necesita conectarse al escritorio real. Conservar esas variables no convierte la configuración personal en datos de prueba. Revisar el entorno y las rutas mostradas antes de capturar.

Para Konsole, repetir desde una nueva sesión Bash con otro directorio temporal y `--emulator konsole`. Lanzar una instancia independiente con `konsole --separate --profile RetroTerminal` para evitar reutilizar una instancia personal; comprobar que usa el perfil temporal y Fish. Si no puede aislarse o no muestra la configuración esperada, detener la captura y registrar el problema, sin tocar el perfil personal.

Dentro de Fish usa `retro-theme forest`, `retro-info`, `retro` y las operaciones de la [guía de uso](user-guide.md). Para Workspace, crea directorios ficticios dentro del HOME temporal y usa solo el socket privado Retro. No ejecutar comandos de proyectos personales. Para Experience, usar la galería bajo demanda; no guardar ajustes sin necesidad. Una imagen no demuestra reproducción audible ni el comportamiento temporal completo de Smart, Ctrl+C o restauración de títulos.

Usar una ventana de aproximadamente 1280 × 720 para vistas generales y fuente de 14–16 px, comprobando la legibilidad a ancho de README. Para la prueba estrecha, registrar las columnas reales con `tput cols`; ocultar ese comando antes de capturar si distrae de la escena. Elegir el capturador local del escritorio y guardar solo la ventana o región pertinente. No instalar servicios de captura.

## Revisar y registrar

Antes de añadir cada PNG:

1. Registrar commit/tag, fecha, distribución, escritorio, X11/Wayland, emulador y versión, Fish/Starship, tema, tamaño, comandos y resultado en una fila nueva de este documento.
2. Revisar imagen completa y metadatos: sin nombres de usuario, hostname, rutas personales, tokens, historial, notificaciones ni ventanas ajenas. Usar datos ficticios; si hay información personal, repetir la captura. Eliminar metadatos identificables con una herramienta local disponible, sin cambiar los píxeles del producto.
3. Mantener colores y contenido reales. Se permite recortar la ventana y comprimir PNG sin pérdida; no recolorear, añadir resultados, componer estados ni sustituir texto.
4. Comprobar legibilidad en GitHub Light y Dark. Usar un pie de imagen que indique plataforma, versión y alcance; añadir texto alternativo descriptivo en ambos README.
5. Añadir solo imágenes ya revisadas a la galería y mantener el mismo orden en ambos idiomas. El `.gitignore` existente excluye capturas nuevas: usar `git add -f assets/screenshots/NOMBRE.png` únicamente para el archivo revisado, nunca para toda la carpeta.
6. Cerrar ventanas y sesiones Workspace de prueba antes de limpiar el entorno temporal. No cerrar sesiones personales ni reutilizar el HOME temporal para trabajo cotidiano.

Las pruebas X11 automatizadas o con pantalla virtual son evidencia automatizada separada. No sustituyen una revisión visual humana ni una sesión real de CachyOS o Wayland. Una captura aislada tampoco completa la [matriz de compatibilidad](compatibility.md) o la [checklist](release-checklist.md).

## Registro de nuevas capturas

No se han obtenido capturas nuevas en esta actualización de documentación. Los pendientes de la tabla permanecen abiertos hasta incorporar evidencia real.
