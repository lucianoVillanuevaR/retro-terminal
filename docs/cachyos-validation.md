# Validación manual en CachyOS

## Verificación de actualización 0.9.0 → 0.11.1

En CachyOS XFCE/X11 con Konsole, desde el checkout actualizado en `fix/retro-polish`, usa un respaldo externo ya revisado y ejecuta:

```fish
set -l config_home "$HOME/.config"
if set -q XDG_CONFIG_HOME; set config_home "$XDG_CONFIG_HOME"; end
./install.sh --dry-run --minimal --emulator konsole --replace
./install.sh --minimal --emulator konsole --replace
readlink "$config_home/retro-terminal/current"
python3 scripts/preferences.py get prompt
python3 scripts/preferences.py get profile
env XDG_CURRENT_DESKTOP=XFCE ./scripts/doctor.sh
```

El enlace `current` debe terminar en `themes/retro-forest` si esa era la selección anterior. Comprueba también las preferencias personales, marcadores, Workspace, funciones propias e historial en sus rutas XDG. La regresión automatizada usa un checkout 0.9.0 y XDG temporal; no sustituye la verificación gráfica ni la prueba real en CachyOS/Wayland.

## Resultados reales de 0.9.0

Pruebas comunicadas por el usuario el 2026-11-29:

- CachyOS: XFCE sobre X11, Fish 4.9.3, Starship 1.27.0, Konsole 26.08.3 y PipeWire mediante `pw-play`. Había ocho dependencias principales y seis herramientas opcionales instaladas. Retro Doctor informó cero problemas. Core, Orbit, sonidos, menús y temas funcionaron. Mediciones: inicio Fish 82 ms; inicialización Starship 8 ms, zoxide 5 ms y fzf 8 ms; prompt Starship 38 ms.
- Debian 13: KDE sobre X11. El usuario informó que realizó pruebas reales, sin versiones, mediciones ni desglose de resultados adicionales; no se atribuyen los resultados de CachyOS a Debian.
- Wayland: pendiente de prueba real en ambas distribuciones.

Estas observaciones corresponden al estado probado por el usuario antes de las correcciones finales de detección de paquetes, Doctor y terminal predeterminada XFCE. Las pruebas automatizadas de este cambio se registran por separado.

El CI usa un contenedor Arch Linux. Comprueba Bash, Fish y paquetes de Arch, pero no la sesión gráfica, los repositorios ni los ajustes propios de CachyOS. Registra aquí los resultados de una prueba real antes de afirmar compatibilidad completa.

1. En una instalación de prueba, registra la versión de CachyOS, el emulador y si la sesión usa Wayland o X11. Conserva tus respaldos y preferencias XDG.
2. Ejecuta `./install.sh --dry-run --minimal --emulator none` y comprueba que no crea archivos. Ejecuta `./install.sh --config-only --minimal --emulator none` y repítelo para comprobar idempotencia.
3. Inicia Fish y comprueba `retro`, `retro list`, `retro search tema`, `retro run info` y el menú numérico sin fzf. Verifica completado con `complete -C 'retro run t'` y `complete -C 'retro-module enable j'`.
4. Ejecuta `retro-module list` y `retro-module deps NOMBRE` para los módulos que te interesen. Comprueba habilitar y deshabilitar solo herramientas ya instaladas. No ejecutes `install --yes` durante esta validación salvo autorización expresa.
5. Prueba `retro-profile system`, un tema personal y `retro-export`/`retro-import` en un entorno XDG temporal. Confirma que el JSON no contiene rutas personales, historial ni credenciales.
6. Si usas Kitty, Konsole, Alacritty, Ghostty, WezTerm o XFCE Terminal, selecciona su integración con `--config-only --emulator NOMBRE` y comprueba visualmente los colores, la tipografía y las opciones que ese emulador admite. En Konsole, comprueba la opacidad con el perfil RetroTerminal activo; no confundas el sombreado de XFCE con opacidad.
7. Ejecuta `./tests/check-syntax.sh` y todas las pruebas `tests/test-*.sh` aplicables. Ejecuta `retro-benchmark 7` antes y después de configurar módulos; ningún módulo debe añadir procesos al inicio de Fish.
8. Comprueba `retro-backup`, `retro-restore ID` y una reinstalación `--config-only` en una cuenta de prueba. Verifica que el tema, las preferencias, los respaldos previos y el historial permanecen intactos.
9. Repite los menús `retro`, `retro-settings` y `retro-theme` a 80, 40 y 24 columnas. Comprueba que las etiquetas siguen legibles, que `/texto` filtra, que Enter y 0 cancelan y que el tema activo colorea fzf sin impedir su lectura. Repite con `NO_COLOR=1` y sin Nerd Font.
10. En una sesión Wayland real, repite Kitty, Konsole, XFCE Terminal y el cambio de tema. En X11, verifica que la opacidad de Konsole se aplica solo con el perfil RetroTerminal. Registra cualquier diferencia observada, sin extrapolar resultados de X11 a Wayland.
11. En VS Code, selecciona Fish como perfil de la terminal integrada y comprueba `retro`, completado, prompt de dos líneas, redimensionado y `retro-help`. El tema del editor puede controlar el fondo y las pestañas.

Anota fecha, versión, comandos ejecutados, resultado y cualquier diferencia de los paquetes de CachyOS. Una ejecución exitosa del CI de Arch por sí sola no completa esta guía.
