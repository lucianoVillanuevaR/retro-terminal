# Checklist reproducible: 1.0.0-rc.1 y 1.0.0

Este documento no autoriza publicar. Guardar para cada ítem commit, fecha, sistema, versión de herramientas, comandos y resultado. Una casilla no se completa con una prueba de otra fase o un sistema distinto. VERSION sigue en 0.11.1 durante la preparación.

## Automatizado — repetir para el SHA candidato

- [ ] CI completo `tests.yml` aprobado en Debian 13 y Arch; revisar ambos logs, sin skips inesperados. La suite cubre core/minimal/full/config-only, emulador none, conflictos y restauración de originales, herramientas opcionales ausentes, migraciones 0.5/0.6/0.7/0.9/0.10 y checkout reubicado, según sus fixtures. No equivale a instalación de paquetes real en una VM limpia.
- [ ] `tests/check-syntax.sh`: Bash/Fish, ShellCheck, generación reproducible y paletas.
- [ ] `tests/test-install.sh`, `test-install-recovery.sh`, `test-modularity.sh`, `test-shell.sh`, `test-preferences-bootstrap.sh`: dry-run, idempotencia, perfiles de instalación, chsh voluntario, archivos ajenos y desinstalación.
- [ ] `test-config-schema.py`, `test-manifest.py`, `test-lifecycle-lock.py`, `test-state-atomic.py`: validación, permisos y carreras.
- [ ] `test-portable-recovery.py`, `test-recovery-review.py`, `test-update.sh`: importación/restauración fallidas, temas inactivos, orden de marcadores, recuperación y reintento. No se declara pérdida eléctrica real.
- [ ] `test-performance.py`, `test-experience.py`, `test-workspace.py`, `test-ui.sh`, `test-sound.py`: aislamiento, modos, dos líneas, ventana estrecha, NO_COLOR, backends simulados, Tmux privado y cancelación.
- [ ] `test-release.py`: tag/VERSION, notas, tarball reproducible y SHA-256, sin archivos no versionados. Revisar también el listado real del tarball y ejecutar `sha256sum --check SHA256SUMS`.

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

- [ ] Medir localmente con el mismo equipo, muestras y escenarios, anotando Experience y cachés. Referencia del usuario: Fish 52,7 ms; prompt 6,2/9,1/22,9 ms fuera/pequeño/grande Git. No son umbrales universales.
- [ ] Confirmar cero procesos residentes nuevos y ninguna consulta de red al iniciar Fish.
- [ ] Revisar archivos tracked, licencia MIT, atribuciones y descargas oficiales con hash fijo. Ningún secreto, HOME/XDG, historial ni fuente TTF en el artefacto.
- [ ] Revisar notas específicas y mantener VERSION, tag y nombre de archivo coincidentes; el esquema de configuración se versiona independientemente.

## Autorización futura para RC

- [ ] Aprobar un PR independiente que cambie VERSION a `1.0.0-rc.1` y añada su sección CHANGELOG; esta fase no lo hace.
- [ ] Configurar revisores del entorno `release`, proteger main/tags y comprobar permisos; registrar evidencia.
- [ ] Autorizar y crear el tag en una fase posterior. Ejecutar workflow manual con `publish=false`, inspeccionar fuentes, notas, checksum y ambos CI.
- [ ] Tras autorización explícita, publicar con confirmación exacta. Verificar que GitHub marca prerelease y no Latest.

## Autorización futura para estable

- [ ] Resolver o documentar los hallazgos del RC y repetir las pruebas del SHA final; no promover el tag RC moviéndolo.
- [ ] Aprobar VERSION `1.0.0`, CHANGELOG y matriz de compatibilidad finales en PR independiente.
- [ ] Repetir la preparación sin publicar y revisar artefactos. Registrar las pruebas manuales ejecutadas y las pendientes.
- [ ] Autorizar tag y publicación estable por separado; verificar que no sea prerelease y sea Latest.
