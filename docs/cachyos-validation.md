# Validación manual en CachyOS

El CI usa un contenedor Arch Linux. Comprueba Bash, Fish y paquetes de Arch, pero no la sesión gráfica, los repositorios ni los ajustes propios de CachyOS. Registra aquí los resultados de una prueba real antes de afirmar compatibilidad completa.

1. En una instalación de prueba, registra la versión de CachyOS, el emulador y si la sesión usa Wayland o X11. Conserva tus respaldos y preferencias XDG.
2. Ejecuta `./install.sh --dry-run --minimal --emulator none` y comprueba que no crea archivos. Ejecuta `./install.sh --config-only --minimal --emulator none` y repítelo para comprobar idempotencia.
3. Inicia Fish y comprueba `retro`, `retro list`, `retro search tema`, `retro run info` y el menú numérico sin fzf. Verifica completado con `complete -C 'retro run t'` y `complete -C 'retro-module enable j'`.
4. Ejecuta `retro-module list` y `retro-module deps NOMBRE` para los módulos que te interesen. Comprueba habilitar y deshabilitar solo herramientas ya instaladas. No ejecutes `install --yes` durante esta validación salvo autorización expresa.
5. Prueba `retro-profile system`, un tema personal y `retro-export`/`retro-import` en un entorno XDG temporal. Confirma que el JSON no contiene rutas personales, historial ni credenciales.
6. Si usas Kitty, Konsole, Alacritty, Ghostty, WezTerm o XFCE Terminal, selecciona su integración con `--config-only --emulator NOMBRE` y comprueba visualmente los colores, la tipografía y las opciones que ese emulador admite. En Konsole, comprueba la opacidad con el perfil RetroTerminal activo; no confundas el sombreado de XFCE con opacidad.
7. Ejecuta `./tests/check-syntax.sh` y todas las pruebas `tests/test-*.sh` aplicables. Ejecuta `retro-benchmark 7` antes y después de configurar módulos; ningún módulo debe añadir procesos al inicio de Fish.
8. Comprueba `retro-backup`, `retro-restore ID` y una reinstalación `--config-only` en una cuenta de prueba. Verifica que el tema, las preferencias, los respaldos previos y el historial permanecen intactos.

Anota fecha, versión, comandos ejecutados, resultado y cualquier diferencia de los paquetes de CachyOS. Una ejecución exitosa del CI de Arch por sí sola no completa esta guía.
