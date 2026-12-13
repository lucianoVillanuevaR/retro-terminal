![Retro Terminal: entorno modular de terminal Linux con Fish y Starship](assets/retro-terminal-banner.svg)

# Retro Terminal

[Español](README.md) · [English](README.en.md)

Entorno modular de terminal para Linux con Fish, un prompt Starship de dos líneas y cuatro paletas retro. Un núcleo independiente del emulador, herramientas bajo demanda y preferencias locales en XDG.

[![Release](https://img.shields.io/github/v/release/lucianoVillanuevaR/retro-terminal?include_prereleases&label=release&color=A9C487)](https://github.com/lucianoVillanuevaR/retro-terminal/releases) [![CI](https://github.com/lucianoVillanuevaR/retro-terminal/actions/workflows/tests.yml/badge.svg)](https://github.com/lucianoVillanuevaR/retro-terminal/actions/workflows/tests.yml) [![MIT](https://img.shields.io/badge/license-MIT-E2B86B)](LICENSE)

[**1.0.0-rc.1 publicada**](https://github.com/lucianoVillanuevaR/retro-terminal/releases/tag/v1.0.0-rc.1) · [Guía de uso](docs/user-guide.md) · [Compatibilidad](docs/compatibility.md)

La versión del programa se define en [VERSION](VERSION). El RC es una **prerelease**, previa a la primera versión estable.

## Vista previa

<table>
<tr>
<td width="50%" align="center"><strong>Terminal · fastfetch + retro-info</strong><br><a href="assets/screenshots/konsole-terminal-desktop.png"><img src="assets/screenshots/konsole-terminal-desktop.png" alt="Terminal · fastfetch + retro-info — Konsole, Forest, KDE/X11" width="100%"></a></td>
<td width="50%" align="center"><strong>Control Center</strong><br><a href="assets/screenshots/konsole-control-center-desktop.png"><img src="assets/screenshots/konsole-control-center-desktop.png" alt="Control Center — Konsole, Forest, KDE/X11" width="100%"></a></td>
</tr>
<tr>
<td width="50%" align="center"><strong>Retro Settings</strong><br><a href="assets/screenshots/konsole-settings-desktop.png"><img src="assets/screenshots/konsole-settings-desktop.png" alt="Retro Settings — Konsole, Forest, KDE/X11" width="100%"></a></td>
<td width="50%" align="center"><strong>Workspace · Git / Files / Monitor / Tests</strong><br><a href="assets/screenshots/konsole-workspace-desktop.png"><img src="assets/screenshots/konsole-workspace-desktop.png" alt="Workspace · Git / Files / Monitor / Tests — Konsole, Forest, KDE/X11" width="100%"></a></td>
</tr>
</table>

Capturas reales de Konsole en Debian 13/KDE/X11, con el wallpaper existente de agujero negro, perfil RetroTerminal, Forest y opacidad original de 0,9. La fuente monoespaciada heredada se amplía a 16 pt en la sesión aislada. Pulsa una imagen para verla completa. [Detalles de las capturas](docs/screenshots.md).

<details>
<summary>Menús: Settings y temas (Kitty)</summary>

Capturas técnicas opacas, con márgenes recortados para facilitar la lectura.

![Menú de Retro Settings](assets/screenshots/settings.png)

![Selector de cuatro paletas](assets/screenshots/theme-selector.png)

</details>

### Retro Experience

![Galería de Retro Experience en Kitty](assets/screenshots/experience.png)

![Animación Core capturada en Kitty](assets/screenshots/experience-core.gif)

![Grabación técnica anterior de Orbit en Konsole](assets/screenshots/experience-orbit.gif)

Grabaciones técnicas existentes conservadas sin alterar sus fotogramas. Las previsualizaciones no activan efectos ni sonido al iniciar.

## Características principales

- **Fish y Starship:** prompt de dos líneas, variante automática para paneles estrechos, completado nativo y perfiles de abreviaciones.
- **Control Center:** ocho categorías, fzf o menú numérico, ventanas estrechas y `NO_COLOR`. Enter/0 cancelan sin selección; Esc vuelve y Ctrl+C cancela.
- **Temas:** cuatro paletas oficiales y temas personales; los colores de las aplicaciones se generan desde `palette.toml`.
- **Workspace:** Tmux bajo demanda en un socket privado; distribuciones de 1/2/4 paneles, nombres, rutas y selección, sin almacenar comandos ni contenido de terminal.
- **Herramientas locales:** marcadores, búsqueda limitada al directorio actual y portapapeles bajo demanda. Módulos opcionales sin procesos nuevos al inicio; Atuin no activa sincronización ni hooks de historial automáticamente.
- **Retro Experience:** Core/Orbit, banner, seis sonidos originales y modo Smart para sesiones identificables. Efectos, audio y avisos desactivados por defecto.
- **Estado recuperable:** respaldos, intercambios portables y recuperación de operaciones interrumpidas; validación antes de escribir.

## Instalación rápida

Requiere Bash, Git y Python **3.11+**; Fish y Starship para usar el núcleo. fzf, zoxide, eza, bat, ripgrep y fd son herramientas recomendadas. El emulador gráfico y Nerd Font son opcionales.

Ejecuta como usuario normal y conserva el clon en una ruta permanente: la instalación enlaza sus archivos.

```bash
git clone https://github.com/lucianoVillanuevaR/retro-terminal.git
cd retro-terminal
./install.sh --core --dry-run
./install.sh --core
fish
```

El ejemplo configura el núcleo sin emulador ni instalación de paquetes. Para paquetes, revisa primero `./install.sh --core --packages --dry-run` y después, si procede, `./install.sh --core --packages`. Solo el gestor usa `sudo`; no ejecutes todo el instalador con privilegios. Se comprueban candidatos locales, sin scripts remotos ni paquetes opcionales en modo mínimo.

| Modalidad | Alcance |
| --- | --- |
| `--core` | Núcleo sin emulador |
| `--minimal --emulator konsole` | Núcleo e integración elegida; Kitty por defecto si se omite el emulador |
| `--full --emulator kitty` | Configuraciones complementarias; paquetes solo con `--packages` |
| `--config-only --emulator none` | Configuración sin paquetes ni emulador |

`--minimal` y `--full` admiten `--emulator none`. Ante archivos ajenos, el instalador se detiene: solo `--replace` autoriza respaldarlos y sustituirlos; revisa antes `--dry-run --replace`. La shell de login cambia únicamente con `--set-default-shell` y se restaura con `--restore-default-shell`; la instalación y desinstalación ordinarias no ejecutan `chsh`.

**Canales:** el ejemplo sigue `main`, que puede incluir cambios aún no publicados. Para fijar el RC, consulta el [tag oficial](https://github.com/lucianoVillanuevaR/retro-terminal/releases/tag/v1.0.0-rc.1) y la [política de versiones](docs/releases.md). Un checkout en tag queda en detached HEAD: `retro-update --apply` exige un clon limpio en `main`, avance fast-forward y respaldo previo. El tarball permite instalar, pero no actualizar mediante Git; verifica su SHA-256 y conserva el directorio extraído.

## Comandos principales

Dentro de Fish, empieza con `retro` o `retro-help`.

| Comando | Uso |
| --- | --- |
| `retro`, `retro-settings` | Control Center y ajustes |
| `retro-theme list`, `retro-theme amber` | Listar o seleccionar temas |
| `retro-profile minimal` | Abreviaciones condicionales |
| `retro-experience on`, `retro-experience mode smart` | Bienvenida opcional y modo Smart |
| `retro-experience off` | Desactivar inicio audiovisual |
| `retro-workspace`, `retro-mark`, `retro-search` | Espacios, marcadores y búsqueda local |
| `retro-doctor`, `retro-info` | Diagnóstico de solo lectura y estado |
| `retro-backup`, `retro-update --check` | Respaldo y consulta de actualizaciones |
| `retro-benchmark 5` | Medición local aislada |

Preferencias en `${XDG_CONFIG_HOME:-~/.config}/retro-terminal/preferences/`; temas personales en `retro-terminal/themes/`. No edites formatos generados ni incorpores preferencias personales a Git.

### Actualización y recuperación

`retro-update --check` solo consulta. `retro-update --apply` respalda y reaplica con `--config-only`, sin paquetes ni `chsh`. Actualizar `main` no equivale a instalar la última release estable. Fish no consulta la red al iniciar.

`retro-export preferences.json`, `retro-import preferences.json` y `retro-restore ID` permiten intercambiar y recuperar datos. Las exportaciones omiten emulador, credenciales e historial; las rutas de Marks/Workspace se omiten por defecto. Importación y restauración validan el contenido y guardan un snapshot previo.

Si Doctor informa operaciones pendientes, ejecuta primero `retro-restore --recover` y después `retro-update --recover` cuando corresponda. Conserva marcadores y respaldos; no borres estado para saltar validaciones. Consulta [integridad y recuperación](docs/state-integrity.md).

Para desinstalar desde Bash, revisa `./install.sh --dry-run --uninstall` y ejecuta `./install.sh --uninstall`. Recupera originales respaldados, conserva rutas modificadas e historial; mantén el clon hasta terminar. Si cambiaste la shell de login, restáurala explícitamente. El respaldo manual `--backup` conserva enlaces como enlaces y no es un snapshot para `retro-restore`.

## Temas disponibles

| Tema | Vista real | Selección |
| --- | --- | --- |
| Dark | ![Dark](assets/screenshots/terminal-dark.png) | `retro-theme dark` |
| Amber | ![Amber](assets/screenshots/terminal-amber.png) | `retro-theme amber` |
| Forest | ![Forest](assets/screenshots/terminal-forest.png) | `retro-theme forest` |
| Midnight | ![Midnight](assets/screenshots/terminal-midnight.png) | `retro-theme midnight` |

Previsualiza con `retro-theme preview forest`. Las paletas oficiales viven en `themes/retro-*/palette.toml`; los temas personales se generan desde su propia paleta y validan contraste antes de guardar.

## Rendimiento

Referencia comunicada por el usuario en Debian 13, durante la etapa 0.11.1:

| Escenario | Tiempo informado |
| --- | ---: |
| Inicio Fish | 52,7 ms |
| Prompt fuera de Git | 6,2 ms |
| Prompt en Git pequeño | 9,1 ms |
| Prompt en Git grande | 22,9 ms |

Son resultados de ese equipo, **no garantías ni mediciones nuevas del RC**. La carga, las cachés y el repositorio afectan los tiempos. No se dispone del protocolo completo de esa referencia; no se mezcla con la [comparación reproducible de cinco muestras](docs/performance-0.11.1.md), que documenta otras cifras, herramientas y escenarios. El tiempo estético de la animación no representa el coste del núcleo. La captura de [Retro Benchmark](assets/screenshots/benchmark.png) incluye otra medición local real de cinco muestras, registrada por separado en [benchmark.txt](assets/screenshots/benchmark.txt). No es una comparación entre versiones; se omite la salida de módulos que identifica al usuario o equipo.

## Compatibilidad

| Entorno | Evidencia y límites |
| --- | --- |
| Debian 13 / Arch Linux | CI de sintaxis, instalación, migraciones, recuperación y Tmux aislado |
| Debian KDE/X11 / CachyOS XFCE/X11 | Comprobaciones gráficas históricas en 0.9/0.10; validación actual completa pendiente |
| Konsole | Smart validado por el usuario; Workspace de cuatro paneles y su título fotografiados en Debian KDE/X11; otras operaciones gráficas pendientes |
| Kitty | Capturas actuales del RC en Debian 13/KDE/X11; revisión de prompt, menús, cuatro paletas, Workspace y Experience |
| XFCE Terminal | Configuración y pruebas existentes; alcance gráfico histórico en la matriz |
| Alacritty / Ghostty / WezTerm / VS Code | Configuración y pruebas automatizadas; inspección gráfica actual pendiente |
| Wayland | Sesión gráfica real pendiente |

**CI Arch no acredita compatibilidad completa con CachyOS.** Consulta la [matriz](docs/compatibility.md) y la [validación manual](docs/cachyos-validation.md).

Opacidad y sombreado no son equivalentes; las opciones dependen del emulador. La forma de cursor gestionada se ofrece solo en Kitty. Clipboard requiere un backend local; el audio requiere activación y backend disponible. Un código 0 de reproducción no prueba audición.

## Documentación

| Tema | Documento |
| --- | --- |
| Uso y comandos | [Guía](docs/user-guide.md) · [Catálogo](docs/commands.md) |
| Diagnóstico | [Problemas frecuentes](docs/troubleshooting.md) |
| Datos y recuperación | [Integridad](docs/state-integrity.md) · [Esquema](docs/config-schema.md) · [Manifiesto](docs/managed-manifest.md) |
| Arquitectura | [Núcleo compartido](docs/shared-core-audit.md) · [Workspace](docs/workspace-architecture.md) |
| Distribución | [Releases y canales](docs/releases.md) · [Checklist](docs/release-checklist.md) · [Atribuciones](docs/distribution.md) |
| Evidencia visual | [Capturas y galería](docs/screenshots.md) |

## Roadmap

Resumen del estado existente y de la [checklist de lanzamiento](docs/release-checklist.md), sin fechas comprometidas ni nuevas funciones prometidas:

- [x] Núcleo Fish/Starship, cuatro temas y Control Center.
- [x] Workspace, Marks, búsqueda, módulos opcionales y Retro Experience.
- [x] Validación de estado, respaldos, recuperación y esquema de preferencias independiente.
- [x] Primera prerelease [1.0.0-rc.1](https://github.com/lucianoVillanuevaR/retro-terminal/releases/tag/v1.0.0-rc.1) publicada.
- [ ] Completar y registrar verificaciones manuales pendientes, incluidas CachyOS, Wayland y gráficos de Workspace.
- [x] Galería de capturas reales del RC en Kitty/KDE/X11.
- [ ] Resolver o documentar hallazgos del RC y completar la checklist para 1.0.0 estable.

## Licencia

[MIT](LICENSE). Banner original incluido bajo la licencia del proyecto. Las capturas proceden de ventanas reales de demostración. Consulta [distribución y atribuciones](docs/distribution.md) para dependencias y fuentes; sus binarios no se incluyen en el tarball.
