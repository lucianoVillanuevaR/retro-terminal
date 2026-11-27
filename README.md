# Retro Terminal

Entorno de terminal ligero para Debian 13 y Arch/CachyOS. El tema **Retro Dark** combina tonos cálidos, opacidad 0.90 y una interfaz compacta. El proyecto configura Kitty, Fish y Starship; las herramientas complementarias se aplican en instalación completa.

## Características y tecnologías

- Kitty: pestañas, paneles, atajos y tema. Usa el servidor gráfico detectado por Kitty (X11/Wayland) sin forzar GPU dedicada.
- Fish: autocompletado, sugerencias e iluminación nativos; fzf para búsqueda interactiva y zoxide para directorios frecuentes.
- Starship: directorio, Git, errores, comandos largos, Python virtual, Node en proyectos y SSH cuando corresponde.
- fzf, zoxide, eza, bat/batcat, ripgrep y fd/fdfind son las herramientas principales. Fastfetch, btop, Lazygit, Yazi, Neovim y Tmux son opcionales.
- No hay procesos de fondo, consultas de red al iniciar ni programas pesados ejecutados automáticamente.

## Paleta Retro Dark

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

La paleta ANSI completa está en [`themes/retro-dark/palette.toml`](themes/retro-dark/palette.toml). Los formatos de Kitty, Fish, Starship y otras herramientas repiten esos valores cuando no aceptan importaciones de color. No se usan iconos por defecto.

## Requisitos

Linux Debian 13 o Arch/CachyOS; Bash, Python 3 y Git para clonar. `fc-match` es opcional para detectar JetBrains Mono Nerd Font. Si falta, Kitty usa `monospace`. La fuente no se instala automáticamente. Se consultan las versiones disponibles en `apt-cache policy` o `pacman -Si` antes de instalar paquetes.

## Instalación

Clona el repositorio y ejecuta el instalador como usuario normal:

```bash
git clone https://github.com/lucianoVillanuevaR/retro-terminal.git
cd retro-terminal
./install.sh --dry-run --minimal
./install.sh --minimal
```

En Debian 13 se usa APT; en CachyOS/Arch se usa Pacman. `--minimal` aplica Kitty, Fish y Starship y verifica las herramientas principales. `--full` agrega configuraciones complementarias. Ambos modos **solo instalan paquetes** si se añade `--packages`; `sudo` se invoca exclusivamente para el gestor de paquetes. Los paquetes que el gestor local no ofrece se omiten con un aviso. `--config-only` aplica todas las configuraciones sin instalar paquetes. Sin argumentos se abre el menú.

Las rutas ajenas existentes detienen la aplicación antes de hacer cambios. `--replace` autoriza respaldarlas y sustituirlas:

```bash
./install.sh --dry-run --config-only --replace
./install.sh --config-only --replace
```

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

Fish conserva el historial interactivo; `Ctrl+R` abre la búsqueda de fzf.

## Abreviaciones y funciones

`gs`, `ga`, `gc`, `gp`, `gl` para Git; `dps`, `dimg`, `dc` para Docker cuando está presente; `..`, `...`, `mkd` para navegación y archivos; `ll`, `la` con eza; `sysinfo` con Fastfetch. `c` abre un directorio o lo elige con fzf; `view` usa bat/batcat o cat; `findfile` usa fd/fdfind o find. No se alteran `rm`, `cp` ni `mv`.

## Personalización

- Opacidad: `background_opacity` en `config/kitty/kitty.conf`; `1.0` desactiva transparencia. No se aplica blur.
- Fuente: `font-nerd.conf` y `font-fallback.conf`; se elige al instalar según Fontconfig. Sin ligaduras.
- Colores: edita primero `themes/retro-dark/palette.toml` y replica los valores en las configuraciones que no permiten importar paletas.
- Prompt: `config/starship/starship.toml`.
- Pestañas, paneles y atajos: `config/kitty/keybindings.conf`.

Los archivos instalados son enlaces simbólicos al repositorio: editar aquí actualiza la configuración. Tras instalar una fuente nueva, vuelve a ejecutar `--config-only --replace` para seleccionar JetBrains Mono Nerd Font.

## Actualización, respaldo y restauración

```bash
git pull --ff-only
./install.sh --config-only
./install.sh --backup
./install.sh --restore
./install.sh --uninstall
```

`--backup` copia las configuraciones actuales de Kitty, Fish y Starship a un directorio fechado. `--restore` o `--uninstall` retira únicamente los enlaces gestionados y recupera automáticamente los archivos originales que se respaldaron con `--replace`. Las copias manuales creadas por `--backup` quedan disponibles en el directorio de respaldos para recuperación manual. Las rutas modificadas después de instalar se conservan.

En XFCE, `--set-default-terminal` establece Kitty como terminal preferida tras respaldar `xfce4/helpers.rc`; `--restore-default-terminal` restaura la preferencia previa. En KDE y Hyprland no hay una preferencia universal entre aplicaciones: configura el atajo del lanzador de terminal en los ajustes del escritorio. El instalador detecta el escritorio para informar, pero no toca atajos, compositor, drivers ni sesión.

## Verificación y problemas frecuentes

```bash
./install.sh --check
./tests/check-syntax.sh
./tests/test-install.sh
```

- Si aparece **Conflicto**, inspecciona la ruta y usa `--replace` solo después del dry-run.
- Si faltan `bat` o `fd` en Debian, usa `batcat` y `fdfind`; las funciones ya los detectan.
- Si falta JetBrains Mono Nerd Font, se usa la fuente monospace del sistema.
- Si falta una herramienta opcional, su configuración queda lista para cuando la instales; el inicio de Fish no falla.
- ShellCheck se ejecuta cuando existe. Kitty, Fish, TOML y Starship se validan con sus herramientas locales.

## Estructura

`config/` contiene configuraciones por programa; `themes/retro-dark/` es la paleta fuente; `scripts/` contiene instalación y ciclo de vida; `tests/` verifica sintaxis y operaciones; `assets/screenshots/` queda vacío hasta disponer de capturas reales. `AGENTS.md` define convenciones de mantenimiento.

La compatibilidad Arch/CachyOS está prevista por el instalador y sus nombres de paquetes, pero esta sesión solo ha verificado Debian 13.
