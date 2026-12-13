# Capturas reales del RC

La vista principal y Workspace muestran **Konsole, Debian 13 y KDE Plasma/X11**, con una reproducción temporal del perfil personal RetroTerminal. Los menús y las paletas conservan capturas técnicas opacas de Kitty. El [banner SVG](../assets/retro-terminal-banner.svg) es una ilustración original, no una captura.

## Galería y procedencia

| Archivo en `assets/screenshots/` | Contenido y método |
| --- | --- |
| [terminal-demo.png](../assets/screenshots/terminal-demo.png) | Konsole: proyecto Git temporal, rama, cambios, árbol de archivos, comandos y dos pruebas reales |
| [workspace.png](../assets/screenshots/workspace.png) | Konsole: cuatro paneles propios con Git, archivos, monitor del proyecto y terminal de trabajo |
| [terminal-dark.png](../assets/screenshots/terminal-dark.png) | Kitty, Dark; captura opaca existente con solo los márgenes recortados |
| [terminal-amber.png](../assets/screenshots/terminal-amber.png) | Kitty, Amber; mismo tratamiento |
| [terminal-forest.png](../assets/screenshots/terminal-forest.png) | Kitty, Forest; aparece solo una vez como imagen en cada README |
| [terminal-midnight.png](../assets/screenshots/terminal-midnight.png) | Kitty, Midnight; mismo tratamiento |
| [control-center.png](../assets/screenshots/control-center.png) | Kitty: las ocho categorías, con contenido y estabilidad verificados antes de capturar |
| [theme-selector.png](../assets/screenshots/theme-selector.png) | Kitty: selector de cuatro paletas, comprobado antes de capturar |
| [settings.png](../assets/screenshots/settings.png) | Kitty: siete categorías, comprobadas antes de capturar |
| [experience.png](../assets/screenshots/experience.png) | Kitty: galería, comprobada antes de capturar |
| [experience-orbit.png](../assets/screenshots/experience-orbit.png) | Fotograma real de Orbit en Konsole |
| [experience-orbit.gif](../assets/screenshots/experience-orbit.gif) | Secuencia real de Orbit en Konsole; 12 vistas distintas de la figura |
| [experience-core.gif](../assets/screenshots/experience-core.gif) | Captura original de Core en Kitty; conservada tras verificar sus 12 fotogramas distintos |
| [benchmark.png](../assets/screenshots/benchmark.png) | Captura técnica anterior, sin cambios ni nuevas mediciones |
| [benchmark.txt](../assets/screenshots/benchmark.txt) | Registro anterior revisado, sin cambios |

La principal y Workspace se muestran a ancho completo. Los menús quedan desplegables y Forest no se repite como vista principal. No se reconstruyen interfaces ni se añaden resultados a los píxeles.

## Perfil visual y transparencia

Se consultaron en modo de solo lectura el perfil RetroTerminal, su colorscheme, los ajustes visuales necesarios de Konsole/KDE y el modo del prompt. La ventana habitual informó **1278 × 661 px**. El perfil usa Forest, **Opacity=0.9** y no fija una fuente propia: se conserva su herencia del sistema, sin imponer JetBrains Mono ni otra fuente. Estos valores actuales prevalecen sobre la propuesta anterior de 0.82. No se copian configuraciones de sesiones, historial, proyectos ni comandos personales.

La nueva instancia usa `konsole --separate --profile RetroTerminal` con HOME/XDG temporales y copias de las opciones visuales admitidas. El proceso no escribe a través de enlaces de la instalación personal. Los archivos visuales originales se comparan al terminar para verificar que permanecen intactos. La identidad del prompt se sustituye **antes de renderizar** por `demo` y `retro-demo` en copias temporales de los TOML; se conservan paleta, módulos y modo estándar/compacto.

Un fondo neutro opaco, dibujado en una ventana X11 propia, cubre toda la región situada detrás de Konsole. Sus bandas oscuras permiten ver la transparencia sin exponer otras aplicaciones. No se cambia el fondo de escritorio, el compositor ni los monitores del usuario. No se mezcla una captura opaca con un fondo posteriormente.

La fotografía lee los píxeles finales del overlay del compositor X11. Se compara primero una copia temporal opaca del mismo perfil y después RetroTerminal con su opacidad original: ambas muestras de fondo deben cambiar realmente. La calibración opaca solo afecta a la instancia de demostración. No se usa el contenido bruto de la ventana como prueba de transparencia.

Los menús técnicos de Kitty conservan el fondo opaco para facilitar la lectura; los renovados usan JetBrainsMono Nerd Font Mono a 12 puntos, disponible en el equipo. Las paletas y Core mantienen su fuente original DejaVu Sans Mono. Los recortes eliminan únicamente márgenes vacíos, sin recolorear, escalar texto ni modificar contenido.

## Automatización actual

Desde una sesión KDE/X11 desbloqueada, con RetroTerminal y las dependencias ya disponibles:

```bash
python3 docs/capture-desktop.py --reuse-benchmark assets/screenshots/benchmark.txt
```

El automatizador actual prioriza Konsole y reutiliza los menús, temas, Core y benchmark ya revisados. Genera la principal y Workspace; solo registra Orbit si todavía no existe su GIF. No ejecuta benchmarks, instala paquetes ni cambia shell de login, terminal predeterminada o atajos KDE. No hace falta xdotool.

La configuración se instala en HOME/XDG temporal sin emulador y después se añaden copias visuales de Konsole. Git se inicializa allí sin configuración global/sistema ni hooks, con identidad `Demo Developer <demo@example.invalid>` y sin remotos. Los archivos y las pruebas son reales, pequeños y exclusivamente de demostración. La monitorización consulta solo ese repositorio: archivos seguidos, cambios y fuentes Python; nunca enumera procesos ni archivos personales.

Los comandos DBus de escritura se dirigen exclusivamente al servicio `org.kde.konsole-PID` creado por el programa. Se verifica el PID propietario y el ID X11 antes de leer píxeles. El resto de instancias de Konsole solo puede aportar metadatos visuales de lectura; no se leen sus pantallas ni se envía entrada a sus sesiones.

La preparación de cada comando se confirma mediante `fish_postexec` en la configuración temporal y estabilidad del texto visible. Workspace espera los cuatro paneles **y sus nombres persistentes**, después el contenido esperado de cada uno; no basta con que existan cuatro divisiones. En la renovación técnica de menús se verificaron títulos, número de opciones, última opción y estabilidad, en lugar de fotografiar tras una pausa fija.

La captura compuesta aborta si la sesión está bloqueada, el fondo propio no cubre la región o aparece una ventana ajena sobre ella. También rechaza texto con identidad personal o patrones sensibles. Al terminar o fallar cierra únicamente la instancia nueva y el servidor Tmux de su socket temporal. No cambia el bloqueo de pantalla ni solicita credenciales.

## Animaciones, peso y revisión

Core conserva sus 12 fotogramas originales; se comprobaron diferencias en la figura central, excluyendo la barra de progreso. Orbit se registró en Konsole tras detectar el primer fotograma real y comprobar cambios de la figura; contiene 12 vistas distintas. La duración estética temporal fue 2600 ms. Son secuencias muestreadas, no una referencia exacta de duración o FPS. Las previsualizaciones no activan sonidos ni efectos al iniciar.

PNG comprimido sin pérdida ni metadatos; GIF reducido y optimizado por diferencias entre fotogramas. Principal y Workspace pesan aproximadamente 72 KB cada una; Orbit, 66 KB; Core conservado, 153 KB. Se revisaron las imágenes completas y las secuencias para comprobar contenido, legibilidad y ausencia de datos personales.

Esta evidencia confirma las vistas mostradas en Konsole y Kitty/X11. **No valida Wayland, CachyOS, audición real ni todas las operaciones gráficas o restauraciones de Workspace**; la matriz y la checklist mantienen esos pendientes. Los avisos y el inicio audiovisual siguen desactivados.

## Rendimiento conservado

El registro anterior se obtuvo con `retro-benchmark 5` en este equipo. Sus propios HOME/XDG temporales usaron la configuración predeterminada del benchmark, independientemente de Forest en la ventana. Se omitieron las líneas `Módulos Starship:`, que identificaban usuario y rutas, sin modificar los valores.

Medianas anteriores: Fish **55,5 ms**, prompt fuera de Git **7,0 ms**, Git pequeño **10,4 ms**, Git de 1200 archivos **24,4 ms**. Experience empleó tres muestras, como implementa el benchmark; el resto, cinco. Experience activado incluye la animación estética. No es una comparación entre versiones ni una promesa de rendimiento; las referencias históricas de los README conservan su contexto. Esta revisión no repite mediciones.

## Validaciones de esta revisión

- Sintaxis del automatizador y ejemplos; decodificación de imágenes y GIF; Markdown, referencias locales y equivalencia de enlaces/comandos entre idiomas.
- Proyecto Git temporal y dos pruebas de demostración ejecutadas; instalación aislada utilizada para las capturas.
- Comparación de píxeles compuestos opacos/transparentes; identificación de la instancia DBus propia y espera de contenido por panel.
- Archivos visuales personales y registro de benchmark sin cambios al terminar; Core y captura del benchmark reutilizados.
- Sin cambios de VERSION, código funcional, workflows, tags ni releases. CI no consultado ni esperado.
