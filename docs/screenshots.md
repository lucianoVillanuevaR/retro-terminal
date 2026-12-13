# Capturas reales y wallpaper de KDE

La presentación principal debe usar **Konsole y el wallpaper actual de KDE**, con ventanas centradas y sin maximizar. El perfil RetroTerminal conserva Forest, opacidad **0.9**, su fuente heredada y el prompt actual; solo la identidad visible y los datos de trabajo se sustituyen por demostración en un entorno temporal. No se aplican fondos artificiales ni se simula transparencia editando píxeles.

## Estado de esta revisión

Se inspeccionó el wallpaper actual en modo de lectura: escena espacial, sin nombres, documentos, rostros ni información personal visible. No se copia el archivo original al repositorio ni se atribuye su autoría al proyecto.

KDE tenía un solo escritorio virtual. Se creó uno temporal, se comprobó su fondo con Spectacle y se intentó fotografiar la demostración. La comprobación de privacidad detectó otra ventana visible y abortó antes de guardar las tres tomas finales. **No se insistió ni se presentan esas tomas como realizadas.** La instancia propia y el escritorio temporal se cerraron y el escritorio original quedó restaurado; ninguna aplicación personal fue cerrada.

Los README retiran de la vista principal las dos fotografías con bandas artificiales. Mantienen las imágenes técnicas legibles y los GIF existentes. Las tres sustituciones quedan para captura manual con Spectacle, conforme a la alternativa solicitada. No se enlazan archivos inexistentes ni se muestran imágenes vacías.

## Capturas manuales prioritarias

Guardar en `assets/screenshots/`, solo después de revisar cada PNG:

| Nombre previsto | Escena |
| --- | --- |
| `konsole-terminal-desktop.png` | Proyecto Git de demostración: prompt, estado, árbol de archivos y pruebas reales |
| `konsole-control-center-desktop.png` | Menú `retro` completo y estable, con las ocho categorías |
| `konsole-workspace-desktop.png` | Cuatro paneles: Git, archivos, monitor local y terminal de trabajo |

Estos nombres son instrucciones, no enlaces a capturas ya disponibles.

### Preparar el entorno aislado

Desde Bash, en el clon revisado, guarda primero las rutas de origen. Este ejemplo no cambia HOME/XDG de tu shell; solo los procesos de demostración usan los directorios temporales. Mantén DISPLAY, XAUTHORITY, DBus y el runtime de la sesión gráfica real.

```bash
retro_capture=$(mktemp -d -t retro-spectacle.XXXXXXXX)
retro_source_config=${XDG_CONFIG_HOME:-$HOME/.config}
retro_source_data=${XDG_DATA_HOME:-$HOME/.local/share}
mkdir -p "$retro_capture"/{home,config,data/konsole,state,cache}
retro_capture_env() {
    env HOME="$retro_capture/home" \
        XDG_CONFIG_HOME="$retro_capture/config" \
        XDG_DATA_HOME="$retro_capture/data" \
        XDG_STATE_HOME="$retro_capture/state" \
        XDG_CACHE_HOME="$retro_capture/cache" \
        USER=demo LOGNAME=demo fish_history= PYTHONDONTWRITEBYTECODE=1 "$@"
}
retro_capture_env ./install.sh --core --config-only --theme forest --dry-run
retro_capture_env ./install.sh --core --config-only --theme forest
cp -L -- "$retro_source_data/konsole/RetroTerminal.profile" "$retro_capture/data/konsole/"
cp -L -- "$retro_source_data/konsole/RetroTerminal.colorscheme" "$retro_capture/data/konsole/"
cp -a -- themes/retro-forest "$retro_capture/theme"
ln -sfn -- "$retro_capture/theme" "$retro_capture/config/retro-terminal/current"
```

Revisa las copias del perfil antes de abrirlas: deben apuntar a Fish y al colorscheme RetroTerminal, sin directorios personales, variables sensibles ni comandos de proyectos reales. No cambies Opacity=0.9 ni la fuente. Si tu fuente depende de `General/fixed` en kdeglobals, copia únicamente esa opción visual al kdeglobals temporal; no copies el archivo completo ni estados de sesión.

Prepara los datos y la identidad ficticia reutilizando solo la función de creación del proyecto existente. `runpy.run_path` no ejecuta el capturador porque no usa el nombre `__main__`:

```bash
retro_capture_env python3 - "$PWD/docs/capture-desktop.py" "$retro_capture" <<'PY'
import os, re, runpy, sys
from pathlib import Path
base = Path(sys.argv[2])
helpers = runpy.run_path(sys.argv[1])
env = {**os.environ, 'GIT_CONFIG_GLOBAL': os.devnull,
       'GIT_CONFIG_SYSTEM': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1'}
helpers['make_project'](base / 'home/retro-demo', env)
for path in (base / 'theme').glob('starship*.toml'):
    section = ''
    lines = path.read_text().splitlines()
    for index, line in enumerate(lines):
        if line.startswith('['):
            section = line
        if line.startswith('format = ') and section in ('[username]', '[hostname]'):
            label = 'demo' if section == '[username]' else 'retro-demo'
            lines[index] = re.sub(r'\$user(?:name)?|\$hostname', label, line)
    path.write_text('\n'.join(lines) + '\n')
PY
retro_capture_env konsole --separate --profile RetroTerminal \
    --workdir "$retro_capture/home/retro-demo" \
    --qwindowgeometry 1278x661 -e fish --private
```

No ejecutes `docs/capture-desktop.py` completo para estas tres vistas: su método anterior crea un fondo neutro que ya no se acepta para la presentación principal. No se amplió ese automatizador ni se modificó código funcional en esta revisión.

### Escritorio y encuadre

1. En la vista general de KDE, crea o elige un escritorio virtual vacío con el mismo wallpaper. No cierres aplicaciones personales. Anota el escritorio original para volver después.
2. Mueve **solo la ventana de demostración** a ese escritorio. Restáurala si aparece maximizada y céntrala. Conserva aproximadamente 1278 × 661 px y deja 70–100 px de wallpaper alrededor. No cambies el wallpaper, el compositor ni preferencias globales.
3. Comprueba que se ve el wallpaper real a través del fondo de Konsole. La transparencia procede del perfil, no de un montaje. No muestres otras aplicaciones detrás.
4. Revisa toda la región exterior: sin archivos del escritorio, notificaciones, paneles con información personal, otras ventanas ni cursor sobre texto. Si aparece algo, cancela la selección y espera; no edites esos datos después para ocultarlos.

### Las tres escenas

En la ventana aislada de Fish, para la principal:

```fish
clear
git status --short --branch
eza --tree --level=2 --icons=never --git-ignore
python3 -m unittest discover -s tests -v
git diff --stat
```

Para Control Center, ejecuta `clear; retro`. Espera a ver el título, `8/8`, las ocho categorías y la última opción de respaldos. Captura solo cuando el menú esté completo y estable; Esc vuelve a la shell.

Para Workspace:

```fish
retro-workspace create demo --path "$PWD"
retro-workspace edit demo --layout terminal 4
retro-workspace edit demo --panel-name terminal 1 Git
retro-workspace edit demo --panel-name terminal 2 Files
retro-workspace edit demo --panel-name terminal 3 Monitor
retro-workspace edit demo --panel-name terminal 4 Work
retro-workspace open demo
```

Usa Ctrl+B y las flechas para cambiar de panel. Ejecuta en el orden visual:

| Panel | Comando real sobre datos temporales |
| --- | --- |
| Superior izquierdo | `git status --short --branch; git log -1 --oneline` |
| Superior derecho | `eza --tree --level=2 --icons=never --git-ignore` |
| Inferior izquierdo | `python3 tools/monitor.py` |
| Inferior derecho | `python3 -m unittest discover -s tests -v; git diff --stat` |

Espera a que se vean los cuatro nombres y sus salidas. El monitor consulta únicamente el repositorio temporal; no enumera procesos personales.

### Fotografiar con Spectacle

1. Abre Spectacle desde KDE y elige **Región rectangular**. También puedes iniciarlo desde KRunner, sin escribir el comando dentro de la escena:

   ```bash
   spectacle --new-instance --region --background --nonotify --output /tmp/konsole-terminal-desktop.png
   ```

2. Selecciona la ventana completa, con decoraciones y el margen de wallpaper. Excluye paneles y notificaciones. No elijas «ventana activa»: puede omitir el wallpaper exterior o guardar transparencia sin el fondo real.
3. Repite con el mismo encuadre para `konsole-control-center-desktop.png` y `konsole-workspace-desktop.png`, cambiando el nombre de salida en Spectacle. No añadas cursor ni anotaciones.
4. Revisa cada PNG al 100 % y a ancho de README: prompt sin identidad personal, ningún archivo o aviso privado, fuente legible y wallpaper apropiado. Revisa metadatos antes de publicarlo. Si algo falla, repite manualmente la toma; no reconstruyas ni recolorees la terminal.
5. Tras la revisión, guarda los tres archivos en `assets/screenshots/`. El `.gitignore` excluye imágenes nuevas: añade solo los PNG revisados con `git add -f` y actualiza ambos README a la vez. No sobrescribas las capturas técnicas ni los GIF.
6. Al terminar, detén el monitor con Ctrl+C, desconecta de Tmux con Ctrl+B y D, y ejecuta `retro-workspace stop demo` en la shell temporal. Cierra únicamente la ventana de demostración, vuelve al escritorio original y elimina el escritorio temporal. Conserva los PNG revisados antes de limpiar el directorio temporal.

## Evidencia técnica conservada

| Archivo | Alcance |
| --- | --- |
| [control-center.png](../assets/screenshots/control-center.png), [settings.png](../assets/screenshots/settings.png), [theme-selector.png](../assets/screenshots/theme-selector.png) | Menús opacos de Kitty/X11, con márgenes recortados y contenido comprobado |
| [terminal-dark.png](../assets/screenshots/terminal-dark.png), [terminal-amber.png](../assets/screenshots/terminal-amber.png), [terminal-forest.png](../assets/screenshots/terminal-forest.png), [terminal-midnight.png](../assets/screenshots/terminal-midnight.png) | Paletas técnicas existentes; Forest aparece una vez por README |
| [experience.png](../assets/screenshots/experience.png) | Galería técnica de Kitty |
| [experience-core.gif](../assets/screenshots/experience-core.gif), [experience-orbit.gif](../assets/screenshots/experience-orbit.gif) | Grabaciones anteriores con 12 vistas distintas de cada figura; conservadas sin cambios |
| [benchmark.png](../assets/screenshots/benchmark.png), [benchmark.txt](../assets/screenshots/benchmark.txt) | Medición anterior, sin nuevas ejecuciones ni cambios de valores |

Las fotografías anteriores [terminal-demo.png](../assets/screenshots/terminal-demo.png) y [workspace.png](../assets/screenshots/workspace.png) permanecen como registro de la revisión con fondo neutro; ya no se presentan en los README como estética del escritorio habitual. No se alteraron sus píxeles para sustituir el fondo.

Se conservan las referencias de rendimiento y sus limitaciones. No se repitieron benchmarks ni la suite funcional. La nueva revisión no valida Wayland, CachyOS, audio audible ni el conjunto de operaciones gráficas de Workspace. La futura incorporación de las tres capturas exige inspección visual real; no basta con que exista un PNG.
