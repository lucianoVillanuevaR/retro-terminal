# Checklist reproducible: 1.0.0-rc.1 y 1.0.0

Este documento no autoriza publicar. Guardar para cada ítem commit, fecha, sistema, versión de herramientas, comandos y resultado. Una casilla no se completa con una prueba de otra fase o un sistema distinto. VERSION es `1.0.0-rc.1` en el PR de preparación.

## Automatizado — repetir para el SHA candidato

- [ ] CI completo `tests.yml` aprobado en Debian 13 y Arch; revisar ambos logs, sin skips inesperados. La suite cubre core/minimal/full/config-only, emulador none, conflictos y restauración de originales, herramientas opcionales ausentes, migraciones 0.5/0.6/0.7/0.9/0.10 y checkout reubicado, según sus fixtures. No equivale a instalación de paquetes real en una VM limpia.
- [ ] `tests/check-syntax.sh`: Bash/Fish, ShellCheck, generación reproducible y paletas.
- [ ] `tests/test-install.sh`, `test-install-recovery.sh`, `test-modularity.sh`, `test-shell.sh`, `test-preferences-bootstrap.sh`: dry-run, idempotencia, perfiles de instalación, chsh voluntario, archivos ajenos y desinstalación.
- [ ] `test-config-schema.py`, `test-manifest.py`, `test-lifecycle-lock.py`, `test-state-atomic.py`: validación, permisos y carreras.
- [ ] `test-portable-recovery.py`, `test-recovery-review.py`, `test-update.sh`: importación/restauración fallidas, temas inactivos, orden de marcadores, recuperación y reintento. No se declara pérdida eléctrica real.
- [ ] `test-performance.py`, `test-experience.py`, `test-workspace.py`, `test-ui.sh`, `test-sound.py`: aislamiento, modos, dos líneas, ventana estrecha, NO_COLOR, backends simulados, Tmux privado y cancelación.
- [x] `test-release.py`: tag/VERSION, notas, tarball reproducible y SHA-256, sin archivos no versionados. Listado real revisado y `sha256sum --check SHA256SUMS` aprobado localmente; repetir para el SHA etiquetado.

## Instalación y paquetes reales — pendiente por plataforma

En VM/cuenta desechable Debian 13 y Arch, registrar versiones y gestor. No modificar una instalación personal para completar esta lista.

- [ ] Core: `./install.sh --core --packages --dry-run`, revisar candidatos; después `--core --packages`, iniciar Fish y `retro-doctor`.
- [ ] Minimal: repetir con `--minimal --emulator NOMBRE`; confirmar que no instala paquetes opcionales.
- [ ] Full: repetir con `--full --emulator NOMBRE`; contrastar candidatos disponibles y avisos, sin agregar repositorios ni scripts alternativos.
- [ ] Sin emulador: core y `--full --emulator none`; sin herramientas opcionales, validar fallbacks.
- [ ] Instalar sobre configuraciones señuelo: sin `--replace` debe rechazar; con reemplazo autorizado debe respaldar. Desinstalar y verificar contenido original y archivos nuevos ajenos.
- [ ] Actualizar desde las versiones históricas admitidas con datos de prueba; recuperar `update-pending` y `recovery-pending` en el orden documentado. Confirmar tema, preferencias y Smart, sin tocar historial.
- [ ] Verificar reinstalación, interrupción controlada y reintento con HOME/XDG temporales. Conservar logs sin datos personales.

## Debian 13 KDE/X11 — validación gráfica

Evidencia previa del usuario: funcionamiento cotidiano satisfactorio y Smart Experience en Konsole. Para el candidato, repetir:

- [ ] Kitty y Konsole: colores, tipografía, prompt, pestañas y nueva terminal. Registrar la versión exacta.
- [ ] Smart: nueva pestaña de la misma instancia, instancia distinta, modo Always/Minimal/Off y sonido independiente.
- [ ] Workspace: cuatro paneles en orden visual, nombres, redimensionado, save/stop/open y restauración del título al detach.
- [ ] KDE: perfil Konsole, terminal predeterminada, único atajo autorizado y restauración al desinstalar. No alterar otros atajos.
- [ ] Galería, audio real, Ctrl+C y cursor restaurado; menús a 80/40/24 columnas y fuentes normales.

## CachyOS y Wayland — pendientes independientes

- [ ] CachyOS: seguir [validación manual](cachyos-validation.md), registrar escritorio, kernel, paquetes y X11/Wayland. El CI Arch no completa esta casilla.
- [ ] Wayland real: repetir prompt, títulos Workspace, tamaño, ratón, audio y portapapeles con su backend; no extrapolar X11.
- [ ] Alacritty, Ghostty, WezTerm y XFCE Terminal: revisar cada integración en una ventana real antes de declararla validada gráficamente para el candidato. Conservar el alcance estático cuando no se ejecute.
- [ ] Si se conserva una plataforma sin prueba manual, declararla expresamente como pendiente en las notas; no sustituirla por una captura inventada.

## Rendimiento y distribución

- [x] Conservar la referencia del usuario: Fish 52,7 ms; prompt 6,2/9,1/22,9 ms fuera/pequeño/grande Git; Smart Experience validado en Konsole. No son umbrales universales ni medidas nuevas del RC. No repetir benchmarks en este PR: solo cambia versión/documentación, sin cambios de inicio.
- [ ] Confirmar cero procesos residentes nuevos y ninguna consulta de red al iniciar Fish.
- [ ] Revisar archivos tracked, licencia MIT, atribuciones y descargas oficiales con hash fijo. Ningún secreto, HOME/XDG, historial ni fuente TTF en el artefacto.
- [ ] Revisar notas específicas y mantener VERSION, tag y nombre de archivo coincidentes; el esquema de configuración se versiona independientemente.

## Autorización futura para RC

- [ ] Aprobar y fusionar el PR independiente `release/1.0.0-rc.1`, que cambia VERSION y consolida CHANGELOG. Preparado aquí; aprobación y merge pendientes.
- [ ] Configurar revisores del entorno `release`, proteger main/tags y comprobar permisos; registrar evidencia.
- [ ] Autorizar y crear el tag en una fase posterior. Ejecutar workflow manual con `publish=false`, inspeccionar fuentes, notas, checksum y ambos CI.
- [ ] Tras autorización explícita, publicar con confirmación exacta. Verificar que GitHub marca prerelease y no Latest.

## Autorización futura para estable

- [ ] Resolver o documentar los hallazgos del RC y repetir las pruebas del SHA final; no promover el tag RC moviéndolo.
- [ ] Aprobar VERSION `1.0.0`, CHANGELOG y matriz de compatibilidad finales en PR independiente.
- [ ] Repetir la preparación sin publicar y revisar artefactos. Registrar las pruebas manuales ejecutadas y las pendientes.
- [ ] Autorizar tag y publicación estable por separado; verificar que no sea prerelease y sea Latest.

## Evidencia del PR de preparación — 2026-12-12

Base actualizada: `origin/main` en `9db6526`; rama `release/1.0.0-rc.1` en worktree independiente. Solo VERSION, CHANGELOG y documentación; sin cambios de código, formatos, dependencias, inicio o instalación personal. Comprobar el SHA final y los resultados CI en el PR; los artefactos de este PR son de preparación, no una release publicada.

Entorno local: Debian 13 (trixie 13.8), Python 3.13.5, Git 2.47.3, Fish 4.0.2 y Starship 1.22.1. Todas las pruebas locales usan HOME/XDG temporales. ShellCheck no está instalado localmente; queda delegado al CI junto con la suite completa. No se repiten auditorías ni benchmarks.

Consulta remota de solo lectura con `gh api repos/OWNER/REPO/...` (OWNER/REPO: `lucianoVillanuevaR/retro-terminal`):

| Endpoint | Evidencia | Acción administrativa pendiente |
| --- | --- | --- |
| repositorio, campos `permissions` | acceso efectivo admin confirmado | Ninguna modificación realizada |
| `environments` / `environments/release` | 0 entornos; consulta individual HTTP 404 | Crear `release`, configurar revisores obligatorios y restricciones de despliegue |
| `branches/main` / `branches/main/protection` | `protected=false`; HTTP 404 Branch not protected | Proteger main, exigir CI Debian/Arch y revisión |
| `rulesets?includes_parents=true` | lista vacía | Configurar protección para tags `v*`, restringir creación, actualización y borrado según política |
| `tags/protection` | HTTP 404 | Endpoint legado no permite acreditar protección; verificar mediante rulesets y administración |

Estos ajustes bloquean la publicación protegida, no la preparación del PR ni el build con `publish=false`. No se modificaron permisos, entornos ni protecciones. Creación de tag, dispatch y publicación permanecen pendientes. Los [comandos posteriores](releases.md#operación-posterior-de-100-rc1) distinguen preparación y publicación.

Validación focalizada local (comandos desde el worktree con HOME/XDG temporales):

- [x] `bash tests/check-syntax.sh`: Bash/Fish, AST Python, paletas `--check`, TOML/JSON, prompt de dos líneas y parser Kitty. ShellCheck omitido localmente, pendiente del CI.
- [x] `python3 tests/test-release.py`: 2 pruebas aprobadas (SemVer, rechazo de tag/notas incorrectos, reproducibilidad, archivos tracked y checksum).
- [x] `python3 tests/test-config-schema.py`: 5 pruebas aprobadas; migración 0.10.0/0.11.1, idempotencia, conservación de datos y rechazo de esquemas inválidos/futuros.
- [x] Revisión del diff frente a `9db6526`: esquema local 1, portable 1/2, Marks 1, Workspace 1/2, manifiesto y snapshots sin cambios. Las pruebas completas de Workspace/recuperación se delegan al CI.
- [x] `bash tests/test-install.sh`: dry-run, versión mediante enlace XDG/retro-info, instalación, idempotencia, respaldos y restauración aprobados en entorno temporal.
- [x] `bash tests/test-portable.sh`: importación/exportación v1, preferencias, perfiles, temas personales, reinstalación y completado aprobados.
- [x] `python3 scripts/release.py v1.0.0-rc.1 SALIDA_NUEVA`, dos veces sobre el mismo HEAD: tarballs idénticos; `sha256sum --check SHA256SUMS` aprobado. 237 entradas de archivos coinciden exactamente con `git ls-tree -r HEAD`; 7 enlaces relativos versionados resuelven dentro del árbol distribuido. VERSION, licencia MIT, permisos ejecutables de Git y notas específicas revisados. Sin .git, estado XDG, historial, fuentes TTF/OTF ni archivos personales detectados; búsqueda de claves privadas/tokens y rutas del entorno sin hallazgos. No acredita detección universal de secretos.
- [x] Notas consolidadas desde «Sin publicar», README y canal Git coherentes con `1.0.0-rc.1`; documentación histórica conservada. No cambia el contrato de instalación ni los formatos.
- [ ] Suite completa en CI Debian 13 y Arch sobre el SHA final del PR: registrar enlaces y conclusiones en el PR. El workflow de release la repetirá sobre el futuro tag.

La evidencia local de artefactos se registra además en el PR con SHA del commit y checksum: no se incorpora el hash del tarball dentro de su propio contenido. Tras cambios exclusivamente documentales de evidencia, regenerar el artefacto final; las pruebas de código no requieren repetición si el código no cambia.
