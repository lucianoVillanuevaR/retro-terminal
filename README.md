# Retro Terminal

[![Versión](https://img.shields.io/badge/version-consultar_VERSION-D8B45B)](VERSION) [![Licencia MIT](https://img.shields.io/badge/license-MIT-8EC07C)](LICENSE) [![Pruebas](https://github.com/lucianoVillanuevaR/retro-terminal/actions/workflows/tests.yml/badge.svg)](https://github.com/lucianoVillanuevaR/retro-terminal/actions/workflows/tests.yml)

Entorno de terminal modular para Linux con identidad retro, Fish y prompt Starship de dos líneas. Incluye cuatro paletas, autocompletado, búsqueda y navegación, menús con fzf o números y herramientas opcionales. Funciona sin emulador propio; integra Kitty, Konsole, Alacritty, Ghostty, WezTerm y XFCE Terminal.

Retro Experience ofrece animaciones Core/Orbit, banner y sonidos independientes, desactivados por defecto. Smart evita repetir la bienvenida en sesiones identificables. Workspace usa Tmux bajo demanda y un socket privado, sin tocar sesiones personales.

La versión del programa se define únicamente en [VERSION](VERSION). Este árbol prepara **1.0.0-rc.1**, el primer candidato a la primera release estable. La creación del tag y su publicación requieren autorización posterior; todavía no es 1.0.0 estable.

## Requisitos y compatibilidad

- Debian 13 o Arch Linux para las pruebas automatizadas; CachyOS requiere su validación manual propia.
- Bash, Python **3.11 o posterior** (`tomllib`) y Git. Fish y Starship para usar el núcleo; se ha comprobado Starship 1.22.1 y Fish 4.0.2 en Debian.
- fzf, zoxide, eza, bat/batcat, ripgrep y fd/fdfind son herramientas principales recomendadas. Los menús tienen fallback numérico; los módulos y Tmux son opcionales.
- Emulador gráfico opcional. No hace falta Nerd Font: el prompt y los menús admiten fuentes normales. El script de fuente es una instalación separada y verifica SHA-256.

El [CI de Debian 13 y Arch](https://github.com/lucianoVillanuevaR/retro-terminal/actions/workflows/tests.yml) verifica lógica, instalación y recuperación con XDG temporal. **No acredita una sesión gráfica de CachyOS o Wayland.** Consulta la [matriz de compatibilidad](docs/compatibility.md) y las [validaciones manuales](docs/cachyos-validation.md).

## Instalación rápida y segura

Ejecuta como usuario normal, conservando el clon en una ruta permanente: las configuraciones se enlazan a él.

```bash
git clone https://github.com/lucianoVillanuevaR/retro-terminal.git
cd retro-terminal
./install.sh --core --dry-run
./install.sh --core
fish
```

El ejemplo instala configuraciones sin emulador y no autoriza paquetes. Revisa los avisos de dependencias. Para instalarlas desde el gestor local, inspecciona `./install.sh --core --packages --dry-run` y, si procede, ejecuta `./install.sh --core --packages`. Solo el gestor usa `sudo`; no ejecutes todo el instalador con privilegios.

| Modalidad | Alcance |
| --- | --- |
| `--core` | Núcleo sin integración ni paquete de emulador |
| `--minimal --emulator konsole` | Núcleo e integración elegida; Kitty es el valor por defecto si se omite el emulador |
| `--full --emulator kitty` | Añade configuraciones complementarias; paquetes solo con `--packages` |
| `--config-only --emulator none` | Configuración completa sin instalar paquetes ni emulador |

`--minimal` y `--full` también admiten `--emulator none`. El instalador verifica disponibilidad en el gestor local antes de proponer paquetes y avisa si alguno no tiene candidato. No descarga scripts remotos ni instala herramientas opcionales en modo mínimo.

Si hay configuraciones ajenas, se detiene: revisa el conflicto. Solo `--replace` autoriza respaldarlas y sustituirlas. Repite primero con `--dry-run --replace`. La shell de login solo cambia con `--set-default-shell`, es voluntaria y se revierte con `--restore-default-shell`; instalación y desinstalación ordinarias no ejecutan `chsh`.

**Canal de instalación:** el clon anterior sigue `main`, que puede contener cambios aún no publicados. Una release futura será un tag revisado e inmutable. Su archivo fuente servirá para instalar, pero `retro-update` necesita un clon Git. Consulta [versionado y canales](docs/releases.md) antes de elegir una versión fija.

## Uso y personalización

Dentro de Fish, `retro` abre el Control Center. fzf o el menú numérico permiten navegar; Enter/0 cancelan cuando no hay selección, Esc vuelve y Ctrl+C cancela. La interfaz admite ventanas estrechas y `NO_COLOR`.

| Comando | Uso |
| --- | --- |
| `retro`, `retro-settings` | Menús y ajustes |
| `retro-theme list`, `retro-theme amber` | Consultar o seleccionar paleta |
| `retro-profile minimal` | Abreviaciones condicionales, independientes del tema |
| `retro-experience on`, `retro-experience mode smart` | Activar bienvenida y elegir modo |
| `retro-experience off` | Desactivar inicio audiovisual |
| `retro-experience mode always\|smart\|minimal\|off` | Elegir comportamiento automático; Off evita Python en ese hook |
| `retro-workspace`, `retro-mark`, `retro-search` | Espacios, marcadores y búsqueda local |
| `retro-doctor`, `retro-info` | Diagnóstico de solo lectura y estado |
| `retro-benchmark 5` | Medición local con HOME/XDG temporales |

Preferencias en `${XDG_CONFIG_HOME:-~/.config}/retro-terminal/preferences/`, temas personales en `retro-terminal/themes/` y selección activa mediante el enlace `retro-terminal/current`. No edites los formatos generados ni añadas preferencias personales al repositorio. Usa los comandos y menús; las paletas oficiales viven en `themes/retro-*/palette.toml`.

La [guía de uso](docs/user-guide.md) reúne atajos, paletas, Workspace, módulos, fuente y configuración por emulador. El [catálogo de comandos](docs/commands.md) permite encontrar una operación sin recorrer la guía.

## Actualización, recuperación y desinstalación

```fish
retro-backup
retro-update --check
retro-update --apply
```

`--check` consulta sin aplicar. La aplicación exige un clon limpio en `main`, avance fast-forward y respaldo previo; reaplica configuraciones sin paquetes ni `chsh`. **Actualizar desde `main` no significa instalar la última release estable.** Un clon en tag/detached HEAD no cumple ese contrato. El inicio de Fish no consulta la red.

```fish
retro-export preferencias.json
retro-import preferencias.json
retro-restore IDENTIFICADOR
```

Las exportaciones omiten emulador, credenciales e historial; las rutas de marcadores y Workspace se omiten salvo autorización explícita. Importaciones y restauraciones validan datos, guardan un snapshot previo y ofrecen recuperación. Si Doctor informa operaciones pendientes:

1. `retro-restore --recover` para importación/restauración interrumpida.
2. Después, `retro-update --recover` si también hay una actualización pendiente.

Conserva marcadores y respaldos hasta completar la recuperación. Si hay permisos, datos corruptos o archivos ajenos, corrige la causa y reintenta; no borres el estado para saltar la validación. Consulta [integridad y recuperación](docs/state-integrity.md), [esquema](docs/config-schema.md) y [problemas frecuentes](docs/troubleshooting.md).

Para retirar la instalación desde Bash:

```bash
./install.sh --dry-run --uninstall
./install.sh --uninstall
```

Solo retira enlaces gestionados y recupera originales respaldados con `--replace`; conserva rutas modificadas después de instalar. No borra el repositorio ni el historial de Fish. Si elegiste cambiar la shell de login, restáurala explícitamente. Conserva el clon hasta completar la desinstalación. El respaldo manual `--backup` conserva enlaces como enlaces; no es un snapshot importable por `retro-restore`.

## Evidencia y límites conocidos

Referencia real comunicada por el usuario en Debian 13: inicio Fish **52,7 ms**, prompt fuera de Git **6,2 ms**, Git pequeño **9,1 ms**, Git grande **22,9 ms**; Smart Experience validado en Konsole. Son mediciones de ese equipo, no umbrales garantizados ni nuevas mediciones de esta fase.

- Wayland real y la validación actual completa de CachyOS siguen pendientes.
- El título Workspace en Konsole tiene lógica DBus probada automáticamente; la validación de Smart no acredita todas las operaciones gráficas de Workspace.
- Opacidad y sombreado no son equivalentes; las opciones visuales dependen del emulador. La forma de cursor gestionada se ofrece solo en Kitty.
- Portapapeles necesita un backend local; el audio requiere uno disponible y activación explícita. Un código 0 no prueba audición.
- No hay capturas nuevas de esta fase. Se conservan los activos existentes; no se generan imágenes de compatibilidad ficticias.

## Desarrollo y lanzamiento

[Auditoría del núcleo](docs/shared-core-audit.md) · [Contrato del manifiesto](docs/managed-manifest.md) · [Rendimiento](docs/performance-0.11.1.md) · [Política y proceso de releases](docs/releases.md) · [Checklist RC y estable](docs/release-checklist.md) · [Distribución y atribuciones](docs/distribution.md).

Las pruebas usan HOME/XDG temporales; el CI completo corre en Debian 13 y Arch Linux. La primera publicación `1.0.0-rc.1` requiere una fase posterior, aprobación y validaciones manuales registradas. No se crean tags ni releases con este PR. Licencia del proyecto: [MIT](LICENSE).
