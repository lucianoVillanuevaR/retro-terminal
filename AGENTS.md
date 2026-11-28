# Convenciones para agentes

- Alcance: terminal y configuraciones gestionadas por este repositorio. Cambiar la shell de login solo con la opción voluntaria y reversible; no tocar compositor, drivers, monitores ni dotfiles ajenos.
- Mantener Bash compatible con Debian 13 y Arch/CachyOS. Usar rutas XDG y evitar rutas personales absolutas.
- Mantener las configuraciones modulares. Centralizar cada paleta en `themes/retro-*/palette.toml`; generar los formatos de aplicaciones desde ellas.
- El instalador debe ser idempotente. Antes de reemplazar una ruta ajena, exigir `--replace` y respaldarla. `--dry-run` nunca escribe.
- Paquetes: verificar disponibilidad en el gestor local antes de instalar. No usar scripts remotos ni instalar paquetes opcionales en modo mínimo.
- Ejecutar pruebas de sintaxis, dry-run y ciclo de instalación en XDG temporal antes de entregar cambios.
- No registrar datos personales, credenciales ni capturas inventadas. Conventional Commits si se crean commits; no publicar ni forzar push.
- La versión se define en `VERSION`. `retro-info` la lee mediante un enlace XDG; el tema activo es el enlace XDG `retro-terminal/current`.
- La fuente se descarga solo desde Nerd Fonts oficial, con versión y SHA-256 fijados en `scripts/install-font.sh`. Instalar únicamente las cuatro variantes monoespaciadas necesarias.
- Los cambios de atajos globales deben limitarse al lanzador de terminal, registrar la asignación anterior y permitir restauración. No tocar otros atajos de KDE.
- Los cuatro `themes/retro-*/palette.toml` son la fuente de color. Regenerar los formatos de aplicaciones con `scripts/build-themes.py` y verificar `--check`; no editar los archivos generados.
- El selector de tema solo cambia el enlace XDG `retro-terminal/current` gestionado por el proyecto. Conservar esa elección durante reinstalaciones y recuperar respaldos al desinstalar.
- El prompt de Starship mantiene dos líneas, módulos condicionales y tiempos de inicio bajos. No añadir iconos permanentes ni procesos de fondo.
- El núcleo Fish/Starship debe funcionar sin emulador; las integraciones visuales no deben modificar su configuración ni el historial de Fish.
- Cambiar la shell de login solo mediante una opción explícita `chsh` con restauración; nunca hacerlo durante instalación, actualización o desinstalación ordinaria.
- `retro-doctor` es de solo lectura y debe diagnosticar enlaces XDG, dependencias, fuente, shell y emuladores sin crear estado.
- El CI usa Debian 13 y Arch Linux; sus resultados no deben presentarse como validación completa de CachyOS. No publicar ni hacer push sin autorización.
