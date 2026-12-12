# Guía de uso y personalización

Los comandos se ejecutan desde la raíz del clon cuando usan `./install.sh`. Las cifras antiguas de las secciones siguientes son mediciones históricas de sus fases, no la referencia de rendimiento actual. Consulta el [README](../README.md) para instalar y mantener.

## Ajustes y mantenimiento 0.11.1

`retro` ofrece ocho categorías y `retro-settings` siete submenús. Los menús muestran versión, tema y categoría; fzf adapta su altura al contenido. Sin fzf se usan números, búsqueda con `/texto` y flechas. Enter o 0 vuelven, Esc y Ctrl+C cancelan. Los cambios visuales se confirman antes de aplicarse.

En paneles de menos de 64 columnas, Fish selecciona un prompt Starship reducido de dos líneas, con ruta corta e información Git. Al ampliar la terminal vuelve al formato estándar o compacto elegido; no cambia la preferencia XDG. Este ajuste se hace en el inicio y al cambiar `COLUMNS`, sin procesos adicionales por prompt.

## Retro Workspace 0.11.1

`retro-workspace` abre un menú con fzf o números. Tmux es opcional y solo se inicia con `open`; usa un servidor privado en `${XDG_STATE_HOME:-~/.local/state}/retro-terminal/workspace-tmux.sock`. Nunca gestiona sesiones del servidor Tmux habitual. Cada panel abre Fish y recibe una marca para omitir la bienvenida, animación y sonido de inicio repetidos. La definición XDG se conserva tras reiniciar; los procesos de la sesión activa sobreviven al cierre del emulador, pero **no** al reinicio del equipo.

```fish
retro-workspace create mi-proyecto --path '/ruta/con espacios' --template developer
retro-workspace open mi-proyecto
retro-workspace list
retro-workspace edit mi-proyecto --layout frontend 4
retro-workspace edit mi-proyecto --add-window pruebas --panes 2
retro-workspace edit mi-proyecto --move-window pruebas 1
retro-workspace edit mi-proyecto --rename-window pruebas test
retro-workspace edit mi-proyecto --remove-window test
retro-workspace edit mi-proyecto --path '/otra/ruta'
retro-workspace rename mi-proyecto nuevo-nombre
retro-workspace detach
retro-workspace stop nuevo-nombre
retro-workspace remove nuevo-nombre
```

`minimal` crea un panel; `developer` crea ventanas frontend, backend, Git y auxiliar; `system` crea terminal, monitor y registros; `custom` empieza con una ventana que se puede editar. Todas abren Fish sin arrancar servidores, Docker, npm ni monitores automáticamente. Las ventanas admiten 1, 2 o 4 paneles. `edit` cambia la definición persistente; si la sesión está activa, se aplica al crearla de nuevo tras `stop` con confirmación. `remove` elimina la definición y deja intacta la sesión activa. `stop` termina los procesos de la sesión Retro indicada tras confirmar; `--yes` permite hacerlo explícitamente en scripts. `open` recupera una sesión existente sin duplicar paneles. Si ya estás dentro de otro servidor Tmux, sal de él antes de adjuntarte al servidor Retro.

Las definiciones 0.11.1 admiten ruta por ventana, ruta y título por panel, ventana y panel activos, orden y ratón opcional. `retro-workspace` abre el editor numérico o fzf; `retro-workspace edit NOMBRE` muestra sus opciones. Ejemplos:

```fish
retro-workspace edit mi-proyecto --window-path frontend '/ruta/frontend'
retro-workspace edit mi-proyecto --panel-path frontend 2 '/ruta/logs'
retro-workspace edit mi-proyecto --panel-name frontend 2 logs
retro-workspace edit mi-proyecto --active-window 1 --active-pane frontend 2 --mouse on
retro-workspace save mi-proyecto
```

`save` lee únicamente ventanas, paneles, títulos, directorios y selección de una sesión Retro activa; no guarda procesos, comandos, historial ni contenido de terminal. Después de detener la sesión o reiniciar el equipo, `open` recrea la distribución con Fish. Las definiciones 0.10.0 se aceptan y se amplían en memoria; se escriben en el formato nuevo al editarlas. Las sesiones ajenas nunca se cierran. Las rutas exportadas se omiten por defecto, incluidas las rutas por panel.

La barra Tmux toma sus colores de `palette.toml` (incluidos temas personales) y muestra sesión, ventanas y `*` cuando hay actividad. Atajos Tmux predeterminados: **Ctrl+B**, luego `c` crea ventana; `n`/`p` cambian ventana; `%` divide lado a lado; `"` divide arriba y abajo; flechas cambian de panel; `d` desacopla. No se sobrescribe un `tmux.conf` ajeno sin `--replace` y respaldo. El cambio de tema solo recarga el servidor Retro.

`retro-experience gallery` permite previsualizar Core, Orbit, cada uno de los seis sonidos y la experiencia completa. El menú de configuración pide confirmación antes de escribir velocidad, duración, volumen, eventos y estilo de bienvenida. `retro-settings` ofrece vistas previas de temas oficiales y personales y del prompt activo mediante Starship; informa cuando Starship o la integración visual no están disponibles.

La forma del cursor (`block`, `beam`, `underline`) se ofrece solo en Kitty, cuya [configuración oficial](https://sw.kovidgoyal.net/kitty/conf/#opt-kitty.cursor_shape) documenta esos valores. Al elegirla, la superposición desactiva únicamente el cambio de cursor de la integración de shell de Kitty para que el valor elegido se vea también en el prompt. Los demás emuladores muestran la opción como no compatible hasta verificar su configuración equivalente.

La comparación local reproducible con `python3 scripts/benchmark-refinement.py RUTA_0_10 RUTA_0_11 --samples 9`, en el mismo equipo y con XDG aislado, dio medianas de inicio Fish de **63,0 ms** y **55,3 ms** respectivamente. Excluye el tiempo estético de animación. No se infiere una mejora universal a partir de esas nueve muestras.

### Marcadores, búsqueda y portapapeles

```fish
retro-mark add trabajo '/ruta/con espacios'  # sin ruta usa el directorio actual
retro-mark list
retro-mark edit trabajo '/otra/ruta'
retro-mark rename trabajo proyecto
retro-jump proyecto                    # cambia el directorio del Fish actual
retro-jump                             # fzf o menú numérico
retro-jump --zoxide                    # consulta zoxide sin escribir su historial
retro-mark remove proyecto
retro-search files                     # selecciona y abre en VISUAL/EDITOR
retro-search dirs                      # cambia el directorio del Fish actual
retro-search content 'texto fijo'      # archivo, línea y vista previa
retro-search files --hidden            # incluye ocultos voluntariamente
printf 'hola' | retro-copy
retro-paste | wc -c
retro-clipboard status
```

Search se limita al directorio actual, respeta `.gitignore`, evita binarios en búsquedas de texto y usa `fd`/`fdfind`, `rg`, `fzf` y `bat`/`batcat` ya disponibles. Si falta fzf usa el menú numérico; si falta bat usa una vista previa de texto sencilla. Los nombres de archivo no se interpolan en comandos de shell. El portapapeles usa `wl-copy`/`wl-paste` en Wayland o `xclip`/`xsel` en X11, cuando están instalados; no almacena historial ni habilita acceso remoto. Wayland solo tiene pruebas simuladas en esta versión.

Las definiciones viven en `${XDG_CONFIG_HOME:-~/.config}/retro-terminal/workspaces.json` y los marcadores en `marks.json`, separados de preferencias y temas. `retro-backup` y `retro-restore` los incluyen. `retro-workspace export [ARCHIVO]` y `retro-mark export [ARCHIVO]` omiten rutas personales por defecto; `--include-paths` las agrega voluntariamente. `import ARCHIVO` valida formato, nombres, tamaños y enlaces; `--allow-absolute-paths` autoriza rutas absolutas importadas. `retro-export ARCHIVO --include-workspace` crea un intercambio versión 2 con espacios y marcadores sin rutas personales; `--include-paths` permite incluirlas. `retro-import ARCHIVO --allow-absolute-paths` requiere autorización explícita para esas rutas. Los intercambios versión 1 siguen siendo válidos.

En Debian 13 local, cinco muestras de `retro-benchmark` con `TERM=dumb` dieron inicio Fish **58 ms antes / 52 ms después** y prompt Starship **37 ms antes / 40 ms después** (medianas). La variación del prompt es de 3 ms en esta medición; no se afirma una mejora universal. Las funciones nuevas no inician Tmux ni Python al cargar Fish. La suite 0.10.0 se ejecutó localmente con XDG y un binario Tmux temporal; Tmux permanece opcional en la instalación personal. El workflow de Debian 13 y Arch Linux incluye estas pruebas, pero sus resultados para este commit local estarán pendientes hasta que se publique. No hay prueba gráfica real nueva en Wayland.

## Características y tecnologías

### Retro Experience (opcional)

`retro-experience on` activa la bienvenida en una sesión Fish interactiva nueva. `retro-experience off` la desactiva; es el valor inicial. `retro-experience preview` la muestra bajo demanda. No se ejecuta por SSH, en scripts, con entrada o salida redirigida ni con `TERM=dumb`. Las subshells en el mismo TTY no la repiten. Usa **Ctrl+C** para omitirla; la animación no lee ni consume teclas destinadas al shell. `NO_COLOR` desactiva el color decorativo.

Animación, banner y sonido se seleccionan por separado: `retro-banner minimal` u `off` no impiden ver Core u Orbit. El sonido de inicio, si está activado, comienza con los primeros fotogramas. La animación se centra según el tamaño de la ventana y elige una variante compacta cuando corresponde. `retro-experience preview` y `retro-animation preview` explican el tamaño mínimo si la ventana es demasiado pequeña; el inicio automático permanece silencioso en ese caso. Los paneles internos de Workspace omiten la bienvenida y el sonido de inicio, pero conservan las notificaciones configuradas.

| Comando | Acción |
| --- | --- |
| `retro-animation list` | Enumera Core y Orbit |
| `retro-animation core`, `orbit`, `off` | Elige la animación |
| `retro-animation preview [core\|orbit]` | Previsualiza sin cambiar la elección |
| `retro-animation speed fast\|normal\|cinematic` | Elige 800, 1400 o 2600 ms |
| `retro-animation duration MS` | Ajusta la duración entre 200 y 5000 ms |
| `retro-banner retro\|sevasto\|minimal\|off` | Elige la bienvenida; minimal muestra solo texto |
| `retro-sound on\|off` | Activa o silencia los sonidos originales |
| `retro-sound volume 0-100` | Ajusta el volumen antes de reproducir |
| `retro-sound event EVENTO on\|off` | Controla `startup`, `navigation`, `confirm`, `error`, `complete` o `theme` |
| `retro-sound test [EVENTO] [--preview]` | Diagnostica backend, volumen y resultado; `--preview` ignora solo el interruptor guardado |
| `retro-notify on\|off [SEGUNDOS]` | Avisa al terminar comandos de 5 a 3600 s; 30 s por defecto |

Las dos animaciones usan fotogramas ASCII precalculados a 24 FPS y colores de la paleta activa, incluso de temas personales. `retro-sound` prueba los backends disponibles en orden `pw-play`, `paplay` y `aplay`; ajusta las muestras PCM antes de reproducir para que el volumen funcione con los tres. No instala audio ni reproduce teclas. Los avisos de tareas largas usan `fish_postexec`, distinguen éxito y error y conservan el código de salida. Todos los ajustes viven en preferencias XDG y se incluyen en exportaciones, importaciones y respaldos. Archivos de intercambio de 0.8.0 siguen siendo válidos.

Los eventos corresponden a acciones concretas: `startup` al abrir una terminal interactiva con Experience, `navigation` al seleccionar un menú, `confirm` al aplicar un ajuste, `theme` al cambiar de tema, `complete` al terminar correctamente una tarea larga y `error` ante un fallo de Retro Theme, Retro Settings, Retro Workspace o una tarea larga. Cada evento se puede desactivar por separado. `retro-sound test startup` informa el resultado y devuelve un código distinto para desactivado, volumen cero, backend ausente, concurrencia o fallo. La galería usa `--preview` para probar un WAV sin guardar cambios. Un backend que devuelve 0 no demuestra que el sonido se haya oído: compruébalo en la salida de audio real. El umbral de `retro-notify` es de 5 a 3600 segundos; Ctrl+C no genera aviso.

La bienvenida muestra el nombre, la versión de `VERSION`, progreso visual y «SISTEMA PREPARADO»; no presenta diagnósticos ficticios. Los fotogramas y WAV se regeneran con `python3 scripts/build-experience.py` y se comprueban en las pruebas. El núcleo no carga esos activos cuando la experiencia está desactivada.

`scripts/demo-experience.sh` abre una demostración con XDG temporal para Core, Orbit y los seis sonidos; cada paso espera Enter. Ejecuta `xterm -geometry 100x36 -e ./scripts/demo-experience.sh` si tienes X11. No cambia tus preferencias. Para repetir mediciones locales usa `python3 scripts/benchmark-experience.py`. Ejemplo medido en Debian 13 con PTY de 90×35, tres muestras de inicio y una por velocidad (RSS del proceso medido con `wait4`):

| Escenario | Tiempo real | CPU | RSS máxima |
| --- | ---: | ---: | ---: |
| Fish 0.8.0 | 51 ms | 57.0 ms | 17856 KiB |
| Fish 0.9.0, experiencia off | 51 ms | 57.1 ms | 17768 KiB |
| Fish 0.9.0, experiencia on | 1547 ms | 163.4 ms | 17748 KiB |
| Core fast (800 ms configurados) | 939 ms | 107.9 ms | 15120 KiB |
| Core normal (1400 ms configurados) | 1501 ms | 97.1 ms | 15032 KiB |
| Core cinematic (2600 ms configurados) | 2731 ms | 129.3 ms | 15004 KiB |

El tiempo real incluye arranque de Python y carga de fotogramas; puede variar según equipo y emulador. Los procesos usados en el benchmark terminaron y se recogieron con `wait4`. Estas cifras no validan Wayland, CachyOS ni emuladores no instalados.

- Kitty: integración recomendada con pestañas, paneles y atajos. Usa el servidor gráfico detectado por Kitty (X11/Wayland) sin forzar GPU dedicada.
- Fish: autocompletado, sugerencias e iluminación nativos; fzf para búsqueda interactiva y zoxide para directorios frecuentes.
- Starship: prompt de dos líneas con usuario, hostname, directorio, Git y datos de proyecto solo cuando corresponden.
- fzf, zoxide, eza, bat/batcat, ripgrep y fd/fdfind son las herramientas principales. Fastfetch, btop, Lazygit, Yazi, Neovim y Tmux son opcionales.
- El inicio de Fish no crea procesos de fondo, consulta la red ni ejecuta programas pesados; Tmux solo permanece activo cuando se abre un espacio voluntariamente.

## Paletas

| Uso | Color |
| --- | --- |
| Fondo | `#1D2021` |
| Fondo secundario | `#282C2D` |
| Texto | `#D5C4A1` |
| Texto secundario | `#928374` |
| Verde | `#8EC07C` |
| Cian / azul | `#83A598` |
| Amarillo | `#D8B45B` |
| Rojo | `#CC7866` |
| Morado | `#B16286` |
| Naranja | `#D79921` |

Cada tema conserva 16 colores ANSI y valores de fondo, texto y acento en `themes/retro-*/palette.toml`:

| Tema | Fondo | Texto | Acento |
| --- | --- | --- | --- |
| Retro Dark | `#1D2021` | `#D5C4A1` | `#D8B45B` |
| Retro Amber | `#1E1B17` | `#E0CAA0` | `#E2B86B` |
| Retro Forest | `#1C2520` | `#D3D9C0` | `#A9C487` |
| Retro Midnight | `#171D27` | `#CDD5DC` | `#91AEC6` |

[`scripts/build-themes.py`](../scripts/build-themes.py) genera desde esas paletas los formatos de los seis emuladores, Fish, Starship, btop, Lazygit, Yazi, Neovim y Tmux. Fastfetch usa colores ANSI de la terminal. No hay iconos permanentes en el prompt.

### Terminal integrada de VS Code

La terminal integrada puede usar el mismo núcleo sin instalar una integración de emulador. Tras `./install.sh --core`, selecciona Fish con **Terminal: Select Default Profile** o agrega a tus ajustes de VS Code:

```json
{
  "terminal.integrated.profiles.linux": {
    "Retro Terminal (Fish)": { "path": "fish" }
  },
  "terminal.integrated.defaultProfile.linux": "Retro Terminal (Fish)"
}
```

Fish carga el tema activo y Starship desde los mismos enlaces XDG, también dentro de VS Code. El historial sigue siendo el de Fish en `${XDG_DATA_HOME:-~/.local/share}/fish/`. Los colores de fondo y pestañas de VS Code pertenecen al tema del editor; Retro Terminal no modifica `settings.json`. VS Code admite la [integración automática de Fish](https://code.visualstudio.com/docs/terminal/shell-integration) y documenta los [perfiles de terminal Linux](https://code.visualstudio.com/docs/terminal/profiles). Si trabajas en un contenedor o por SSH, instala el núcleo en ese entorno para que allí existan los enlaces XDG.

Las rutas ajenas existentes detienen la aplicación antes de hacer cambios. `--replace` autoriza respaldarlas y sustituirlas:

```bash
./install.sh --dry-run --config-only --replace
./install.sh --config-only --replace
```

Para instalar la tipografía monoespaciada parcheada desde la [publicación oficial de Nerd Fonts](https://github.com/ryanoasis/nerd-fonts/releases/tag/v3.5.1):

```bash
./scripts/install-font.sh
./install.sh --config-only --replace
./tests/test-font.sh
```

El script fija `v3.5.1` y su SHA-256, instala solo Regular, Bold, Italic y Bold Italic en `${XDG_DATA_HOME:-~/.local/share}/fonts/retro-terminal/JetBrainsMono` y actualiza Fontconfig. No instala paquetes ni ejecuta código descargado. Kitty desactiva las ligaduras. Si la fuente falta, se usa `monospace`.

`--config-only` conserva el tema elegido si ya existe una selección gestionada. Para elegir otro tema desde Fish:

```fish
retro-theme list
retro-theme amber   # dark, amber, forest o midnight
retro-theme          # selector interactivo con fzf
retro-info
```

La elección queda en el enlace `${XDG_CONFIG_HOME:-~/.config}/retro-terminal/current` y persiste entre sesiones. Fish y Starship se actualizan en la shell actual; Kitty actualiza los colores básicos mediante secuencias OSC. Para aplicar también pestañas y bordes en una ventana abierta, pulsa `Ctrl+Shift+F5`; las ventanas nuevas cargan el tema completo. Los demás emuladores leen el tema elegido al abrir una nueva ventana o recargar su configuración. Las herramientas complementarias lo cargan al iniciarse. El instalador también acepta `./install.sh --theme forest` y la opción 5 del menú.

Revisa el dry-run antes de ejecutar el segundo comando. El estado y los respaldos se guardan en `${XDG_STATE_HOME:-~/.local/state}/retro-terminal`; los enlaces van a `${XDG_CONFIG_HOME:-~/.config}`. El instalador nunca cambia la shell de inicio de sesión.

## Atajos de Kitty

| Teclas | Acción |
| --- | --- |
| Ctrl+Shift+Enter | Nuevo panel |
| Ctrl+Shift+T / W | Nueva pestaña / cerrar panel |
| Ctrl+Shift+Izquierda/Derecha | Pestaña anterior/siguiente |
| Ctrl+Shift+H/J/K/L | Panel vecino |
| Ctrl+Shift+C/V | Copiar/pegar |
| Ctrl+Shift++/-/0 | Ajustar/restablecer fuente |
| Ctrl+Shift+Arriba/Abajo | Desplazar historial |
| Ctrl+Shift+F5 | Recargar configuración |

Fish conserva el historial interactivo; `Ctrl+R` abre la búsqueda de fzf. El prompt muestra `usuario@hostname: directorio Git` en la primera línea y `└─>` en la segunda. Errores, duración, Python, Node y SSH aparecen solo cuando corresponden. En KDE, el atajo global `Ctrl+Alt+T` se configura por separado para abrir Kitty.

## Abreviaciones y funciones

`gs`, `ga`, `gc`, `gp`, `gl` para Git; `dps`, `dimg`, `dc` para Docker cuando está presente; `..`, `...`, `mkd` para navegación y archivos; `ll`, `la` con eza; `sysinfo` con Fastfetch. `c` abre un directorio o lo elige con fzf; `view` usa bat/batcat o cat; `findfile` usa fd/fdfind o find. No se alteran `rm`, `cp` ni `mv`. `retro-help` muestra atajos, abreviaciones, temas y funciones; `retro-info` muestra la versión de `VERSION`, el tema seleccionado y las herramientas instaladas.

## Personalización

`retro-settings` abre un menú ligero con fzf si está disponible o un menú numérico en la terminal. Cambia tema, prompt, emulador, tipografía y tamaño; ofrece herramientas opcionales, actualización, diagnóstico y respaldos. Las preferencias se guardan en `${XDG_CONFIG_HOME:-~/.config}/retro-terminal/preferences/`, fuera del repositorio. `retro-settings --show` muestra el estado; también admite `--set theme forest`, `--set prompt compact`, `--set opacity 0.85`, `--set font monospace`, `--set font-size 14`, `--set emulator konsole`, `--set default-terminal konsole` y `--set profile system`. Usa `--replace` solo si un perfil Konsole fue modificado manualmente: se guarda una copia antes de regenerarlo. El menú también permite gestionar temas personales, perfiles y archivos portables. El prompt compacto conserva dos líneas y módulos condicionales.

`retro` abre la paleta central: busca por nombre o descripción con fzf, o usa `/texto` y números si fzf falta. `retro list` enumera acciones; `retro search texto` filtra; `retro doctor` y `retro theme list` invocan los comandos existentes. `retro run COMANDO` sigue disponible. La paleta muestra herramientas optativas solo cuando están habilitadas e instaladas. El tema activo colorea fzf cuando hay TTY; `NO_COLOR` desactiva ese color. Los menús se ajustan al ancho de la terminal y usan texto legible sin Nerd Font.

| Comando | Uso principal |
| --- | --- |
| `retro` | Buscar y abrir una función desde la paleta |
| `retro-settings` | Ajustar tema, emulador, prompt y fuente |
| `retro-theme` | Elegir o editar un tema; incluye temas personales |
| `retro-profile` | Cambiar abreviaciones de productividad |
| `retro-module` | Consultar y activar herramientas opcionales |
| `retro-doctor` | Diagnosticar la instalación sin modificarla |
| `retro-backup` / `retro-restore` | Guardar y recuperar estado XDG |
| `retro-export` / `retro-import` | Compartir preferencias portables |
| `retro-update --check` | Consultar actualizaciones disponibles |

### Módulos opcionales

`retro-module list` muestra estado e instalación; `retro-module status jq` consulta uno; `retro-module deps delta` muestra el ejecutable, paquete y versión disponible en el gestor local. `retro-module enable jq` y `disable jq` cambian únicamente una preferencia XDG. `retro-module run jq --version` ejecuta un módulo activo; también se accede mediante `retro run jq --version`. `retro-settings --module list` y su menú ofrecen las mismas operaciones.

| Módulo | Debian 13 | Arch Linux | Perfil afín |
| --- | --- | --- | --- |
| Atuin | `atuin` | `atuin` | developer |
| Delta | `git-delta` | `git-delta` | developer |
| Lazydocker | No disponible en APT local | `lazydocker` | developer |
| TLDR | `tealdeer` | `tealdeer` | minimal |
| Dust | `du-dust` | `dust` | system |
| Duf | `duf` | `duf` | system |
| Procs | `procs` | `procs` | system |
| jq | `jq` | `jq` | developer |
| yq | `yq` | `yq` | developer |
| Hyperfine | `hyperfine` | `hyperfine` | developer |

Los nombres Debian se comprobaron con APT de Debian 13 y los de Arch con el [índice oficial de paquetes](https://archlinux.org/packages/). El gestor local decide la disponibilidad real antes de instalar. `retro-module install NOMBRE --yes` es la única vía de instalación de estos módulos y requiere autorización explícita; habilitar un módulo nunca instala paquetes. Atuin se ofrece como búsqueda local bajo demanda, sin `init` automático ni sincronización. Delta usa los colores rojo y verde del tema activo al mostrar `git diff`. No se inician procesos ni se consulta la red al abrir Fish.

| Integración | Opacidad | Familia y tamaño de fuente |
| --- | --- | --- |
| Kitty | Sí | Sí |
| Konsole | Sí, en el esquema RetroTerminal | Sí, en el perfil RetroTerminal |
| Alacritty | Sí | Sí |
| Ghostty | Sí | Sí |
| WezTerm | Sí | Sí |
| XFCE Terminal | No verificada como opacidad precisa | Sí |
| Solo núcleo | No | No |

Las opciones no admitidas se rechazan sin cambiar preferencias. XFCE Terminal admite un ajuste de sombreado (`BackgroundDarkness`), pero este no se expone como opacidad porque no controla una transparencia precisa. Los ajustes visuales se aplican al abrir una nueva ventana o recargar el emulador; Konsole requiere usar el perfil RetroTerminal. En Kitty la opacidad inicial es 0.90 y no se aplica blur. La fuente inicial es JetBrainsMono Nerd Font Mono a 13 puntos, con fallback `monospace`; Kitty conserva márgenes de 14 px, cursor de bloque y ligaduras desactivadas. Los atajos de Kitty están en `config/kitty/keybindings.conf`. `retro-help` muestra los atajos del emulador detectado; dentro de VS Code muestra los de Fish.

Konsole guarda perfiles en XDG y permite esquemas de color por perfil ([manual de Konsole](https://docs.kde.org/stable_kf6/en/konsole/konsole/profiles.html)); el esquema generado usa `Opacity`. XFCE Terminal define `FontName`, `FontUseSystem` y `BackgroundDarkness` en su [implementación de preferencias](https://github.com/xfce-mirror/xfce4-terminal/blob/master/terminal/terminal-preferences.c).

Las paletas siguen en `themes/retro-*/palette.toml`: ejecuta `./scripts/build-themes.py` y `./scripts/build-themes.py --check` tras editarlas. Los archivos de tema de aplicaciones, incluido `starship-compact.toml`, son generados. Los ajustes personales se superponen a las paletas sin modificar los archivos generados. Fish y Starship usan el mismo estado XDG en todos los emuladores; cambiar de integración no toca el historial.

Tras instalar una fuente nueva, vuelve a ejecutar `--config-only --replace` para seleccionarla.


## Perfiles, temas personales y portabilidad

`retro-profile list` muestra los perfiles y `retro-profile developer|minimal|system|classic` cambia las abreviaciones de la sesión y de las siguientes. Developer ofrece Git, Docker, Node.js y Python cuando están disponibles; minimal deja solo navegación y prompt; system ofrece comandos de diagnóstico; classic usa `ls` tradicional. El perfil no instala paquetes ni cambia el tema visual. Fish completa los comandos `retro-*`, sus opciones, temas, perfiles, emuladores e identificadores de respaldo.

Los temas personales se guardan en `${XDG_CONFIG_HOME:-~/.config}/retro-terminal/themes/` y se generan desde su propia `palette.toml` con los mismos formatos que los temas integrados. Estos comandos también están disponibles desde `retro-settings --theme ...` y desde el menú:

```fish
retro-theme duplicate mi-tema forest
retro-theme set mi-tema foreground '#F2E6C9'
retro-theme set mi-tema bright_red '#DD8877'
retro-theme preview mi-tema
retro-theme validate mi-tema
retro-theme mi-tema
retro-theme export mi-tema ./mi-tema.toml
retro-theme import copia ./mi-tema.toml
retro-theme reset copia
```

`set` acepta `background`, `background_alt`, `foreground`, `foreground_dim` y los 16 nombres ANSI. Valida colores hexadecimales y contraste de texto y acentos de al menos 4.5:1 antes de escribir. `reset` elimina un tema personal y vuelve a Dark si estaba activo; los cuatro originales del repositorio son inmutables. Previsualizar imprime muestras ANSI en terminales que admiten color.

`retro-export archivo.json` crea un JSON versionado con tema y preferencias portables (prompt, perfil, fuente, tamaño y opacidad). `retro-import archivo.json` valida la estructura y los valores antes de crear un respaldo y aplicar los cambios. No incluye historial, credenciales, tokens, rutas personales, modo de instalación ni emulador seleccionado: elige la integración en cada equipo con `retro-settings --set emulator NOMBRE`. Si ya existe un tema personal con ese nombre y otra paleta, la importación se rechaza. Los respaldos XDG incluyen también la paleta personal activa.

