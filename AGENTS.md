# Convenciones para agentes

- Alcance: terminal y configuraciones gestionadas por este repositorio. No cambiar shell de login, compositor, drivers, monitores ni dotfiles ajenos.
- Mantener Bash compatible con Debian 13 y Arch/CachyOS. Usar rutas XDG y evitar rutas personales absolutas.
- Mantener las configuraciones modulares. Centralizar la paleta fuente en `themes/retro-dark/palette.toml`; los formatos que no admiten importación conservan valores derivados documentados.
- El instalador debe ser idempotente. Antes de reemplazar una ruta ajena, exigir `--replace` y respaldarla. `--dry-run` nunca escribe.
- Paquetes: verificar disponibilidad en el gestor local antes de instalar. No usar scripts remotos ni instalar paquetes opcionales en modo mínimo.
- Ejecutar pruebas de sintaxis, dry-run y ciclo de instalación en XDG temporal antes de entregar cambios.
- No registrar datos personales, credenciales ni capturas inventadas. Conventional Commits si se crean commits; no publicar ni forzar push.

- La versión se define en `VERSION`. `retro-info` la lee mediante un enlace XDG; el tema activo se indica en `config/retro-terminal/theme`.
- La fuente se descarga solo desde Nerd Fonts oficial, con versión y SHA-256 fijados en `scripts/install-font.sh`. Instalar únicamente las cuatro variantes monoespaciadas necesarias.
- Los cambios de atajos globales deben limitarse al lanzador de terminal, registrar la asignación anterior y permitir restauración. No tocar otros atajos de KDE.
