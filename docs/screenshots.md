# Capturas reales del RC

Estas imágenes muestran **Retro Terminal 1.0.0-rc.1 en Kitty, Debian 13 y KDE Plasma/X11**. Son capturas del contenido de una ventana real mediante ImageMagick `import -window ID`, sin reconstruir la interfaz ni componerla con otras aplicaciones. El [banner SVG](../assets/retro-terminal-banner.svg) es una ilustración original, no una captura.

## Galería

| Archivo en `assets/screenshots/` | Contenido |
| --- | --- |
| [terminal-forest.png](../assets/screenshots/terminal-forest.png) | Estado, archivos de demostración y prompt Forest |
| [terminal-dark.png](../assets/screenshots/terminal-dark.png) | Paleta Dark |
| [terminal-amber.png](../assets/screenshots/terminal-amber.png) | Paleta Amber |
| [terminal-midnight.png](../assets/screenshots/terminal-midnight.png) | Paleta Midnight |
| [control-center.png](../assets/screenshots/control-center.png) | Las ocho categorías con fzf |
| [theme-selector.png](../assets/screenshots/theme-selector.png) | Selector de cuatro paletas |
| [settings.png](../assets/screenshots/settings.png) | Las siete categorías de Retro Settings |
| [workspace.png](../assets/screenshots/workspace.png) | Una sesión Retro propia con cuatro paneles Fish reales |
| [experience.png](../assets/screenshots/experience.png) | Galería de previsualizaciones |
| [experience-orbit.png](../assets/screenshots/experience-orbit.png) | Un instante de Orbit |
| [experience-core.gif](../assets/screenshots/experience-core.gif) | Fotogramas capturados de Core, reducidos a 840 px y optimizados |
| [benchmark.png](../assets/screenshots/benchmark.png) | Resultados reales reutilizados desde un registro verificado |
| [benchmark.txt](../assets/screenshots/benchmark.txt) | Transcripción de las mediciones, sin identidad ni rutas personales |

## Reproducción y aislamiento

Desde el repositorio, en una sesión X11 local:

```bash
python3 docs/capture-desktop.py
# Reutilizar el registro revisado, sin repetir mediciones:
python3 docs/capture-desktop.py --reuse-benchmark assets/screenshots/benchmark.txt
```

El programa comprueba Kitty, ImageMagick, Fish, Starship y Tmux. Necesita además las dependencias habituales del núcleo. No instala paquetes. No requiere xdotool ni wmctrl: abre una instancia Kitty con control remoto habilitado únicamente en su socket temporal y envía entrada exclusivamente a su ventana `id:1`. Obtiene su ID X11 de esa misma instancia; nunca captura el escritorio completo ni busca ventanas personales por título.

HOME, configuración, datos, estado, caché y runtime son temporales. Fish usa modo privado. El entorno excluye variables heredadas de Retro, SSH y Starship; DBus queda deshabilitado en la instancia de captura. La integración se instala con `--config-only --emulator kitty --theme forest`, sin paquetes, shell de login ni cambios KDE.

Para evitar datos personales, **antes de renderizar** se sustituyen únicamente los textos de usuario/equipo de Starship por `demo` y `retro-demo` en copias temporales de sus configuraciones. El enlace del tema conserva las paletas oficiales; colores, módulos, menús y aplicaciones no se dibujan ni alteran en las imágenes. Los paneles estrechos usan el prompt compacto real del proyecto. La configuración Fish temporal selecciona esas copias de prompt; no se escribe a través de enlaces al repositorio.

Las ventanas usan DejaVu Sans Mono a 12 puntos, fondo opaco y 112 × 34 celdas para mantener la legibilidad y evitar que otra aplicación se vea a través de la terminal. Estos ajustes pertenecen solo a la instancia creada. Core y Orbit se previsualizan con duración temporal de 2600 ms; el GIF es una secuencia muestreada y no una referencia de duración exacta. Sonido, avisos e inicio audiovisual permanecen desactivados.

Workspace se crea con los comandos públicos `create`, `edit --layout terminal 4` y `open`. Sus paneles son shells reales, sin actividad de desarrollo simulada. Al finalizar o fallar se cierra únicamente el servidor Tmux del socket temporal y la instancia Kitty propia. No se consultan ni cierran sesiones personales.

## Rendimiento y alcance de la evidencia

El registro se obtuvo ejecutando `retro-benchmark 5` en este equipo. Sus propios HOME/XDG temporales usan la configuración predeterminada del benchmark, independientemente de Forest en la ventana. Antes de mostrar la salida se omiten las líneas `Módulos Starship:`, que contienen identidad y rutas; no se modifican valores medidos. La captura final reutiliza ese registro. Medianas: Fish **55,5 ms**, prompt fuera de Git **7,0 ms**, Git pequeño **10,4 ms**, Git de 1200 archivos **24,4 ms**. Los escenarios de Experience usan tres muestras, como implementa el benchmark; el resto usa cinco. Experience activado incluye la animación estética, no solo el coste del núcleo.

No es una comparación entre versiones ni una promesa de rendimiento. Las referencias anteriores de los README se conservan con su procedencia. El TXT facilita verificar las cifras sin depender de la imagen.

Se revisaron visualmente las capturas para comprobar contenido, legibilidad y ausencia de datos personales. PNG sin metadatos con compresión sin pérdida; GIF reducido y con diferencias entre fotogramas. Esta automatización acredita las vistas indicadas en Kitty/X11; **no valida Konsole, audio audible, Wayland ni CachyOS**, ni sustituye la matriz completa de compatibilidad. No se fotografiaron otras aplicaciones. Los archivos históricos locales ignorados no forman parte de esta galería.

## Comprobaciones de esta entrega

- `tests/check-syntax.sh`: pasó; ShellCheck no está instalado y el script informó esa omisión.
- `tests/test-install.sh`: pasó, incluidos dry-run, instalación idempotente, respaldo, restauración y desinstalación con HOME/XDG temporales.
- Análisis de sintaxis Python del automatizador, XML del SVG, decodificación PNG/GIF y referencias locales de ambos README y esta guía.
- Release oficial `v1.0.0-rc.1` comprobada mediante la API de GitHub; enlaces relativos verificados en el árbol final.

No se modifica VERSION, scripts funcionales existentes, workflows, tags ni releases. Esta entrega no espera CI después de crear el PR.
