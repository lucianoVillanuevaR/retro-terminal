# Retro Terminal

[![Versión 0.11.1](https://img.shields.io/badge/version-0.11.1-D8B45B)](VERSION) [![Licencia MIT](https://img.shields.io/badge/license-MIT-8EC07C)](LICENSE) [![GitHub Actions](https://github.com/lucianoVillanuevaR/retro-terminal/actions/workflows/tests.yml/badge.svg)](https://github.com/lucianoVillanuevaR/retro-terminal/actions/workflows/tests.yml)

Entorno de terminal modular para Debian 13 y Arch/CachyOS. El núcleo funcional usa Fish, Starship, fzf, zoxide, eza, bat, ripgrep y fd. Kitty es el emulador recomendado, pero el núcleo funciona sin él. Las integraciones visuales admiten Kitty, Konsole, Alacritty, Ghostty, WezTerm y XFCE Terminal. Retro Workspace permite guardar y recuperar distribuciones Tmux opcionales. Retro Experience conserva sus animaciones y sonidos opcionales, desactivados por defecto.

`retro` abre el **Retro Control Center** con ocho categorías y submenús mediante fzf o números. Enter, 0, Esc o Ctrl+C cancelan; «Volver» regresa al menú principal. Los comandos directos (`retro-workspace`, `retro-theme`, `retro-search`, etc.) permanecen disponibles. La interfaz se adapta a ventanas pequeñas y a `NO_COLOR`.

## Inicio rápido

```bash
git clone https://github.com/lucianoVillanuevaR/retro-terminal.git
cd retro-terminal
./install.sh --dry-run --minimal
./install.sh --minimal
fish
```

Dentro de Fish, ejecuta `retro` para abrir la paleta. `0` o Enter cancelan los menús numéricos. El instalador no cambia tu shell de login ni instala paquetes sin `--packages`.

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

[`scripts/build-themes.py`](scripts/build-themes.py) genera desde esas paletas los formatos de los seis emuladores, Fish, Starship, btop, Lazygit, Yazi, Neovim y Tmux. Fastfetch usa colores ANSI de la terminal. No hay iconos permanentes en el prompt.

## Requisitos

Linux Debian 13 o Arch/CachyOS; Bash, Python 3 y Git para clonar. `fc-match` es opcional para detectar JetBrains Mono Nerd Font. Si falta, Kitty usa `monospace`. La fuente se instala por separado con un script que verifica el SHA-256 oficial; no se descarga al abrir la terminal. Se consultan las versiones disponibles en `apt-cache policy` o `pacman -Si` antes de instalar paquetes.

## Instalación

Clona el repositorio y ejecuta el instalador como usuario normal:

```bash
git clone https://github.com/lucianoVillanuevaR/retro-terminal.git
cd retro-terminal
./install.sh --dry-run --minimal
./install.sh --minimal
```

En Debian 13 se usa APT; en CachyOS/Arch se usa Pacman. `--core` aplica solo el núcleo funcional, sin configuración ni paquete de emulador. `--minimal` aplica el núcleo y Kitty por defecto; `--full` agrega las configuraciones complementarias. `--emulator NOMBRE` selecciona una integración (`kitty`, `konsole`, `alacritty`, `ghostty`, `wezterm`, `xfce` o `none`). `--config-only` aplica la configuración completa sin instalar paquetes y también acepta `--emulator`. El menú detecta los emuladores instalados. `--detect-emulators` solo muestra esa detección.

```bash
./install.sh --core
./install.sh --minimal --emulator konsole
./install.sh --config-only --emulator xfce
./install.sh --detect-emulators
```

Los modos consultan el gestor local antes de proponer paquetes. **Solo instalan paquetes** con `--packages`; `sudo` se invoca exclusivamente para el gestor. Se solicita únicamente el emulador elegido y nunca se añaden herramientas opcionales en `--core` o `--minimal`. Si el gestor no ofrece un paquete, se omite con aviso. La configuración se puede preparar aunque el emulador aún no esté instalado.

El núcleo y cada integración se instalan mediante enlaces independientes. En una instalación nueva se configura solo el emulador seleccionado; si más tarde eliges otro, los enlaces anteriores permanecen hasta `--uninstall`, lo que permite usar varios. El núcleo se usa al iniciar Fish, sin cambiar la shell de login. Configura Fish como shell de tu emulador o ejecútalo dentro de él.

Para usar Fish como shell de login de forma voluntaria, ejecuta `./install.sh --set-default-shell`. El instalador comprueba que Fish esté en `/etc/shells`, usa `chsh` y guarda la shell anterior en el estado XDG. Puedes inspeccionar primero `./install.sh --dry-run --set-default-shell` y revertir con `./install.sh --restore-default-shell`. `--uninstall` no cambia la shell de login; usa la restauración explícita antes o después. `chsh` puede solicitar tu contraseña y el cambio se aplica al abrir una nueva sesión.

| Emulador | Integración | Activación |
| --- | --- | --- |
| Kitty | `kitty/` | Abre Kitty; conserva su configuración actual |
| Konsole | perfil y esquema en `${XDG_DATA_HOME:-~/.local/share}/konsole/` | Al seleccionarlo, las ventanas y pestañas nuevas usan RetroTerminal; también admite `konsole --profile RetroTerminal` |
| Alacritty | `alacritty/alacritty.toml` | Abre Alacritty |
| Ghostty | `ghostty/config` y `ghostty/config.ghostty` | Abre Ghostty |
| WezTerm | `wezterm/wezterm.lua` | Abre WezTerm |
| XFCE Terminal | `xfce4/terminal/terminalrc` | Abre XFCE Terminal |

Las rutas de la tabla, salvo Konsole, son relativas a `${XDG_CONFIG_HOME:-~/.config}`. La integración Konsole genera un perfil con `Command=fish` (ruta detectada) y guarda el perfil predeterminado anterior antes de seleccionar `RetroTerminal.profile` en `konsolerc`. Si Konsole no está instalado aún, vuelve a seleccionar su integración después de instalarlo. `--uninstall` restaura el valor anterior si sigue gestionado. Si editaste manualmente `preferences/konsole.profile`, usa `--replace` para respaldarlo y regenerarlo. XFCE Terminal emplea un único archivo de configuración: si ya existe, usa `--replace` para respaldarlo antes de aplicar la integración.

Kitty ya declara `shell fish`. Las preferencias gestionadas de [Alacritty](https://alacritty.org/config-alacritty.html), [Ghostty](https://ghostty.org/docs/config/reference) y [WezTerm](https://wezterm.org/config/lua/config/default_prog.html) usan sus opciones propias para iniciar Fish, sin depender del valor heredado de `$SHELL`. XFCE Terminal y la terminal de VS Code conservan sus mecanismos de selección de shell; la configuración del emulador no cambia la shell de login.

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

## Actualización, respaldo y restauración

Para actualizar una instalación gestionada desde Fish, consulta primero y luego aplica:

```fish
retro-update --check      # consulta origin/main sin aplicar nada
retro-update              # crea respaldo y actualiza con fast-forward
retro-update --recover    # recupera preferencias tras una actualización interrumpida
retro-update --migrate-manifest --dry-run  # previsualiza la reparación de un manifiesto legado
retro-update --migrate-manifest            # respalda y consolida duplicados compatibles
retro-backup              # guarda selección, preferencias y copias de configuraciones
retro-backup list         # enumera respaldos disponibles
retro-restore ID          # recupera preferencias, tema e integraciones
retro-benchmark 5         # Fish, prompt, módulos, Git, SSH, RSS y Experience en XDG temporal
retro-benchmark 5 --compare RUTA_BASE RUTA_CANDIDATA
retro-experience mode smart   # bienvenida una vez por sesión Kitty/Konsole identificable
```

Si actualizas desde una versión anterior que aún no tiene `retro-update`, ejecuta `git pull --ff-only` y `./install.sh --config-only --emulator NOMBRE`. Repite la aplicación para cada integración adicional que ya uses. El instalador conserva el tema y las preferencias gestionadas, incluso si se usa un checkout nuevo y los enlaces anteriores apuntan al anterior. Un tema integrado se vuelve a enlazar al checkout actual; los temas personales permanecen en XDG. `--replace` autoriza respaldo y sustitución de rutas ajenas, no restablece preferencias. `--theme forest`, por ejemplo, selecciona explícitamente ese tema durante la instalación.

`retro-update` requiere un clon Git en `main`, remoto `origin`, instalación gestionada y árbol de trabajo limpio para aplicar. Consulta el remoto solo al ejecutarlo, comprueba que el avance sea fast-forward, crea un respaldo, actualiza y vuelve a enlazar funciones y configuraciones con `--config-only`. No instala paquetes nuevos. Conserva tema, emulador seleccionado, prompt, preferencias y demás integraciones gestionadas. `--check` informa incluso si hay cambios locales, sin modificarlos; la aplicación los rechaza.

Si una versión anterior bloquea `retro-update` por destinos duplicados en `managed.tsv`, actualiza primero el código del clon en `main` con Git tras comprobar que esté limpio y que `origin/main` sea un avance fast-forward. Ejecuta entonces `retro-update --migrate-manifest --dry-run`, revisa el resultado y aplica `retro-update --migrate-manifest`. El comando no consulta la red y conserva el TSV original; los respaldos contradictorios detienen la migración. Consulta el [contrato del manifiesto](docs/managed-manifest.md) antes de intervenir manualmente.

Desde ese clon limpio en `main`, la secuencia de recuperación es:

```bash
git status --short
git fetch origin main
git merge --ff-only FETCH_HEAD
./scripts/update.sh --migrate-manifest --dry-run
./scripts/update.sh --migrate-manifest
./scripts/doctor.sh
```

Si se interrumpe después del respaldo, `update-pending` conserva su identificador y bloquea nuevas actualizaciones. `retro-update --recover` valida ese respaldo, comprueba conflictos con `--dry-run`, restaura las preferencias, el tema personal, los marcadores y los espacios respaldados, y reaplica los enlaces e integraciones gestionados desde el checkout actualizado. Puede reparar un enlace gestionado ausente tras una instalación parcial. No revierte Git ni restaura byte por byte las configuraciones generadas de la revisión anterior; tampoco instala paquetes ni cambia la shell de login. El historial de Fish y los demás respaldos no se modifican. La recuperación usa el respaldo previo a la actualización y no necesita crear otro respaldo de un estado parcial. Si falla, conserva `update-pending` y el respaldo para reintentar tras resolver el error; solo retira el marcador cuando termina. Los cambios de preferencias hechos después del respaldo se sustituyen por los valores respaldados. Una segunda invocación tras completar la recuperación informa que ya no hay actualización pendiente.

`retro-restore` valida el respaldo elegido, crea un respaldo recuperable del estado actual y restaura el tema, las preferencias y las integraciones sobre la versión actual del repositorio. Las copias de archivos gestionados dentro del respaldo quedan disponibles para recuperación manual; no revierte commits Git ni sobrescribe archivos del repositorio. Los respaldos se guardan en `${XDG_STATE_HOME:-~/.local/state}/retro-terminal/snapshots/`. El alcance, las comprobaciones y las garantías de recuperación se detallan en [Integridad de respaldos y recuperación](docs/state-integrity.md). `retro-benchmark` ejecuta muestras locales de Fish, Starship, zoxide y fzf; no consulta la red.

Las preferencias locales usan un [esquema versionado](docs/config-schema.md) independiente de la versión del programa. La migración desde instalaciones gestionadas anteriores se hace al instalar o cambiar ajustes; Fish no la ejecuta durante el inicio.

`./install.sh --backup` conserva su función anterior de copiar configuraciones; `./install.sh --restore` o `--uninstall` retira únicamente enlaces gestionados y recupera los archivos originales respaldados con `--replace`. Las rutas modificadas después de instalar se conservan.

Si una instalación se interrumpe, el manifiesto XDG registra cada ruta antes de crear su enlace y registra el respaldo antes de mover un archivo ajeno. Repite el mismo comando de instalación para completar los enlaces pendientes; si se detuvo antes de mover un archivo ajeno, conserva `--replace` para ese reintento. Los cambios de enlaces ya gestionados se hacen mediante sustitución atómica, por lo que un fallo al actualizar un checkout conserva el enlace anterior. Si aparece un archivo ajeno sobre una ruta pendiente cuyo respaldo ya existe, el instalador informa el conflicto y lo deja intacto: revisa ese archivo antes de reintentar. La instalación no es una transacción global; los enlaces completados antes del fallo pueden permanecer activos.

El [contrato de `managed.tsv`](docs/managed-manifest.md) define destinos y respaldos admitidos. Instalación, actualización, restauración, desinstalación y diagnóstico validan el manifiesto completo antes de usarlo. Una fila pendiente con enlace o respaldo ausente sigue siendo válida; una ruta ajena, duplicada, enlazada mediante directorios intermedios o truncada bloquea la operación sin reemplazar archivos personales.

Una desinstalación interrumpida conserva el manifiesto hasta completar las devoluciones pendientes. Repite `./install.sh --uninstall` o `--restore` para continuar. Si una ruta gestionada fue modificada por el usuario, el comando la conserva, devuelve un código distinto de cero y mantiene su entrada y respaldo en el manifiesto. Para terminar, revisa esa ruta y resuelve el conflicto antes de repetir. Las preferencias XDG, funciones personales, historial de Fish y respaldos previos no se borran. Estas garantías se probaron con fallos simulados de enlaces y movimientos en XDG temporal; no cubren pérdida o corrupción del propio respaldo o manifiesto ni fallos del gestor de paquetes o del escritorio.

Las operaciones que escriben en el estado de Retro Terminal comparten `${XDG_STATE_HOME:-~/.local/state}/retro-terminal/lifecycle.lock`: instalación, actualización, desinstalación, respaldo, importación, restauración y ajustes relacionados. Cada directorio de estado XDG tiene su propio bloqueo. Si dos procesos comparten `XDG_CONFIG_HOME` pero usan diferentes `XDG_STATE_HOME`, **no comparten el bloqueo** y pueden modificar las mismas configuraciones a la vez; usa el mismo estado XDG para operaciones sobre una misma instalación. Si otra operación mantiene el bloqueo, el comando espera como máximo tres segundos y termina con código 2 y un mensaje claro. Las llamadas internas heredan el descriptor abierto y lo comprueban contra el archivo de bloqueo; una variable de entorno por sí sola no autoriza omitirlo. El envoltorio conserva la terminal interactiva y el código de salida del comando (128 más el número de señal si termina por señal). El bloqueo se libera cuando se cierran todos los descriptores heredados y no necesita un servicio residente. Tras `SIGKILL` del proceso padre, un hijo que siga vivo conserva el bloqueo hasta terminar o cerrar su descriptor; no elimines `lifecycle.lock` para intentar liberarlo. El archivo vacío puede permanecer después de cualquier interrupción y se reutiliza normalmente. `--dry-run` no crea el archivo ni directorios de estado.

En KDE, `--set-default-terminal kitty|konsole` establece la aplicación elegida tras guardar los valores previos. En XFCE admite Kitty, XFCE Terminal (`xfce`) y cualquier otro emulador compatible cuyo helper esté instalado en `/usr/share/xfce4/helpers/` (por ejemplo Alacritty). Konsole solo se ofrece si XFCE tiene su helper. Sin argumento toma la integración seleccionada en Retro Terminal. Se puede alternar entre emuladores compatibles sin perder el valor previo; `--restore-default-terminal` lo recupera. La terminal predeterminada del escritorio, la integración seleccionada en Retro Terminal y el emulador de la ventana actual son tres ajustes distintos. En KDE, el atajo global de terminal se gestiona aparte:

```bash
./install.sh --set-default-terminal konsole
./scripts/terminal-shortcut.py set
./scripts/terminal-shortcut.py check
./scripts/terminal-shortcut.py restore
./install.sh --restore-default-terminal
```

`terminal-shortcut.py` necesita el módulo Python `dbus` de la sesión KDE. Conserva la asignación anterior de `Ctrl+Alt+T` (por ejemplo, Konsole) en `${XDG_STATE_HOME:-~/.local/state}/retro-terminal/terminal-shortcut.json` y respalda `kglobalshortcutsrc`. Su operación `restore` devuelve la asignación previa. Solo modifica este atajo de terminal. En Hyprland, configura el atajo del terminal en los ajustes del compositor. No se alteran otros atajos, compositor, drivers ni sesión.

`retro-doctor` muestra por separado el ejecutable del shell que lo invocó, la shell de login de la cuenta y la variable `$SHELL`. También valida el perfil Konsole gestionado e informa de la terminal predeterminada de KDE o XFCE, la integración Retro y el emulador actual. El archivo `helpers.rc` de XFCE puede contener claves sin sección; si falta, está vacío o presenta líneas inválidas, Doctor avisa y continúa. Identifica el emulador actual mediante variables propias o procesos ancestros; si no hay evidencia, muestra «desconocido». `$TERM` solo describe capacidades, por lo que aparece aparte. La fuente configurada se muestra junto al resultado de fontconfig y una sugerencia si se eligió una alternativa o falta Nerd Font. Cambiar un tema o reaplicar una actualización regenera los ajustes visuales sin quitar `Command=fish`.

## Verificación y problemas frecuentes

```bash
./install.sh --check
./install.sh --doctor
./tests/check-syntax.sh
./tests/test-install.sh
python3 tests/test-lifecycle-lock.py
./tests/test-modularity.sh
./tests/test-shell.sh
./tests/test-settings.sh
./tests/test-portable.sh
./tests/test-preferences-bootstrap.sh
./tests/test-migration.sh
./tests/test-migration-060.sh
./tests/test-migration-070.sh
./tests/test-migration-090.sh
./tests/test-update.sh
./tests/test-modules.sh
./tests/test-audit.sh
./tests/test-ui.sh
./tests/test-package-locales.sh
python3 tests/test-experience.py
python3 tests/test-workspace.py  # Tmux opcional instalado o binario de prueba aislado
./tests/test-font.sh  # tras instalar la fuente
```

`retro-doctor` también está disponible dentro de Fish. Es un diagnóstico de solo lectura: muestra dependencias y versiones, fuente o fallback, shell de login, emuladores disponibles, tema, configuraciones y enlaces gestionados. Devuelve código distinto de cero cuando falta una dependencia principal o hay un enlace dañado. No instala paquetes ni toca el historial.

GitHub Actions está configurado para ejecutar sintaxis, ShellCheck, paletas, instalación limpia, modularidad, simulación de `chsh`, preferencias, portabilidad, migración desde 0.5.0, 0.6.0, 0.7.0 y 0.9.0, perfiles, temas personales, completado, respaldos, módulos, menús, detección de paquetes con locales español e inglés, Workspace con Tmux aislado y actualización contra un remoto Git local en Debian 13 y Arch Linux. La prueba de Arch no equivale a una validación completa de CachyOS; consulta los [resultados reales de CachyOS y Debian](docs/cachyos-validation.md). Wayland sigue pendiente de prueba real. La fuente oficial se comprueba localmente con `tests/test-font.sh` cuando está instalada; el CI no la descarga.

- Si aparece **Conflicto**, inspecciona la ruta y usa `--replace` solo después del dry-run.
- Si faltan `bat` o `fd` en Debian, usa `batcat` y `fdfind`; las funciones ya los detectan.
- Si falta JetBrains Mono Nerd Font, se usa la fuente monospace del sistema.
- Si falta una herramienta opcional, su configuración queda lista para cuando la instales; el inicio de Fish no falla.
- ShellCheck se instala en el CI. Kitty, Fish, TOML y Starship se validan con sus herramientas locales. Los formatos de Konsole y XFCE Terminal se comprueban con un lector INI y con el ciclo de instalación en XDG temporal. En esta sesión se comprobó visualmente la opacidad de Konsole en X11 sobre fondo blanco, comparando 0.5 y 0.9 mediante capturas reales de Spectacle; XFCE Terminal tiene verificación de formato y fuente, sin prueba visual de opacidad. Alacritty, Ghostty y WezTerm solo tienen verificación estática porque no están instalados.

## Estructura

`VERSION` indica la versión del proyecto; el enlace XDG `retro-terminal/current` identifica el tema activo. `config/` contiene configuraciones por programa; `themes/retro-*/` contiene las cuatro paletas fuente y sus formatos generados; `scripts/` contiene instalación y ciclo de vida; `tests/` verifica sintaxis y operaciones. `AGENTS.md` define convenciones de mantenimiento.

## Capturas reales

No se incluye una captura nueva de 0.11.1. `assets/screenshots/` no contiene una imagen verificable en esta rama; las capturas de la interfaz actual quedan pendientes de una sesión gráfica real con XDG temporal y revisión de datos personales. No se usan imágenes simuladas.

La base 0.9.0 recibió pruebas reales en CachyOS XFCE/X11 y Debian 13 KDE/X11, documentadas en [resultados manuales](docs/cachyos-validation.md). Las funciones nuevas de 0.10.0 se validaron localmente con XDG y Tmux aislados; su uso gráfico real en CachyOS, Debian y Wayland queda pendiente de pruebas del usuario. El CI de Arch Linux no equivale a una prueba completa de CachyOS.

## Validación aislada de 0.11.1

Las siguientes órdenes usan un HOME y directorios XDG nuevos. No seleccionan una terminal predeterminada ni cambian la shell de login:

```bash
sandbox=$(mktemp -d -t retro-0111.XXXXXXXX)
git clone --branch fix/retro-polish --single-branch https://github.com/lucianoVillanuevaR/retro-terminal.git "$sandbox/repo"
mkdir -p "$sandbox/home"
export HOME="$sandbox/home" XDG_CONFIG_HOME="$sandbox/config" XDG_DATA_HOME="$sandbox/data" XDG_STATE_HOME="$sandbox/state" XDG_CACHE_HOME="$sandbox/cache"
cd "$sandbox/repo"
./install.sh --dry-run --config-only --minimal --emulator none
./install.sh --config-only --minimal --emulator none
fish -ic 'retro-info; retro-settings --show'
./tests/check-syntax.sh
./tests/test-ui.sh
python3 tests/test-workspace.py
```

Para comprobar Tmux manualmente, crea un proyecto ficticio dentro de `"$sandbox"` y usa `retro-workspace create tesis --path "$sandbox/proyecto"`; los índices 1–4 corresponden a superior izquierdo, superior derecho, inferior izquierdo e inferior derecho. Las rutas con espacios deben ir entre comillas. `retro-workspace stop tesis --yes` afecta solo a la sesión privada de esa definición de prueba.

En una medición local de siete muestras por versión, con `TERM=xterm-256color`, el mismo equipo y XDG aislado, la mediana de Fish fue 66 ms en 0.11.0 y 62 ms en 0.11.1. Starship init: 6/5 ms; zoxide init: 4/3 ms; fzf init: 6/5 ms; prompt Starship: 40/43 ms. El prompt tuvo una degradación observada de 3 ms en esa corrida; estas cifras no son umbrales ni sustituyen la prueba gráfica. La animación no forma parte del tiempo de inicio medido. No se inicia Tmux, Python ni red al cargar Fish.

Pruebas manuales pendientes de 0.11.1: en Debian 13 KDE/X11, abrir Konsole con XDG temporal y revisar los nombres de cuatro paneles, clic, redimensionado, guardar, recrear y título tras detach; en CachyOS, repetir instalación aislada y las mismas acciones en el emulador elegido; en Wayland real, revisar título, ratón, tamaño de prompt, galería, cursor tras Ctrl+C y audio. El CI de Arch Linux cubre pruebas automatizadas, no la sesión gráfica CachyOS. No se declara validación gráfica nueva de 0.11.1 ni captura nueva.

La geometría redimensionada se conserva en definiciones y respaldos locales. Los intercambios portables omiten ese dato específico de la versión de Tmux y reconstruyen una cuadrícula predeterminada, manteniendo nombres, posiciones y rutas permitidas.

La [auditoría del núcleo compartido](docs/shared-core-audit.md) documenta responsabilidades, duplicaciones, decisiones de mantenimiento y puntos de extensión.
