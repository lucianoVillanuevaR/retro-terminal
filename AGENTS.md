# Convenciones para agentes

- Alcance: terminal y configuraciones gestionadas por este repositorio. No cambiar shell de login, compositor, drivers, monitores ni dotfiles ajenos.
- Mantener Bash compatible con Debian 13 y Arch/CachyOS. Usar rutas XDG y evitar rutas personales absolutas.
- Mantener las configuraciones modulares. Centralizar la paleta fuente en `themes/retro-dark/palette.toml`; los formatos que no admiten importación conservan valores derivados documentados.
- El instalador debe ser idempotente. Antes de reemplazar una ruta ajena, exigir `--replace` y respaldarla. `--dry-run` nunca escribe.
- Paquetes: verificar disponibilidad en el gestor local antes de instalar. No usar scripts remotos ni instalar paquetes opcionales en modo mínimo.
- Ejecutar pruebas de sintaxis, dry-run y ciclo de instalación en XDG temporal antes de entregar cambios.
- No registrar datos personales, credenciales ni capturas inventadas. Conventional Commits si se crean commits; no publicar ni forzar push.
