# Distribución, dependencias y atribuciones

El artefacto preparado es un **archivo de fuentes**, creado con `git archive HEAD` y compresión con mtime fijo. No incluye `.git`, archivos no versionados, configuraciones XDG, historial, credenciales ni paquetes de terceros. Los archivos tracked sí se distribuyen: revisar su listado antes de cada release. No se garantiza detectar un secreto que alguien haya incorporado a Git; la revisión de contenido sigue siendo obligatoria.

El código y las configuraciones originales se distribuyen bajo [MIT](../LICENSE), incluida en el tarball. Los fotogramas y seis WAV de Retro Experience son activos originales generados por `scripts/build-experience.py`; no se sustituyen por sonidos o imágenes descargados. Se conserva la captura existente en Git, sin atribuirle validaciones nuevas ni generar otra durante esta fase.

Fish, Starship, fzf, zoxide, eza, bat, ripgrep, fd, Tmux y los emuladores se obtienen mediante el gestor local o la instalación previa del usuario; sus binarios y licencias no se incorporan al tarball. El instalador consulta candidatos locales, requiere `--packages` para instalar y limita sudo al gestor. Si un paquete no está disponible, informa; no añade AUR, repositorios ni scripts externos como fallback.

JetBrains Mono Nerd Font no se redistribuye en este archivo. Su instalación separada usa solo el artefacto oficial de Nerd Fonts, con versión y SHA-256 fijados en `scripts/install-font.sh`; verifica antes de extraer las cuatro variantes monoespaciadas. La verificación de archivos ya instalados usa `scripts/font-checksums.sha256`. Revisar licencias y atribuciones de [Nerd Fonts](https://github.com/ryanoasis/nerd-fonts) y [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono) antes de cualquier redistribución futura de binarios. Esta fase no cambia ni ejecuta la descarga de la fuente.

Las acciones GitHub se fijan por SHA. El CI y la preparación tienen `contents: read`; solo el job manual de publicación recibe escritura, tras pruebas y confirmación. El entorno `release` necesita configuración administrativa de revisores; el archivo YAML no la garantiza. No se publica nada en pull requests ni se pasa un PAT a los tests.

Los contenedores `debian:trixie` y `archlinux:latest` y sus paquetes evolucionan; sus versiones deben registrarse en cada candidato. Los checksums son integridad del archivo, no una firma de identidad. Firmas de tags/artefactos, atestaciones y empaquetado para gestores no se implementan aquí; cualquier promesa futura necesita su propia validación y política.
