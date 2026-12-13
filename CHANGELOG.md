# Changelog

## 1.0.0-rc.1 - 2026-12-12

- Preparación de releases sin publicar: README de entrada y guía de uso separada, política SemVer y de canales Git, checklist RC/estable y revisión de distribución. Workflow manual con tag/VERSION, suite Debian/Arch reutilizada, fuentes tracked, SHA-256, notas y publicación voluntaria protegida. Acciones fijadas y permisos explícitos. El candidato consolida las fases integradas; no se crean tags ni se cambia el inicio.

- Auditoría de arquitectura del núcleo compartido: responsabilidades, duplicaciones justificadas, límites y puntos de extensión documentados. El parser portable reutiliza el rechazo de claves JSON duplicadas de Workspace, conservando su interfaz y mensaje; retiradas dos importaciones sin uso. Corregida la descripción del orden de validación/restauración. Sin cambios de formatos ni inicio.

- Revisión de Portable Recovery: el snapshot previo conserva los temas personales inactivos afectados; regeneración por intercambio atómico de directorios y publicación de temas nuevos sin reemplazo. Bloqueo mutuo entre recuperación portable y actualización pendiente, con orden de recuperación explícito. Doctor informa ambos marcadores sin escribir. Regresiones de fallos, salida abrupta, publicación concurrente y conservación exacta del contenido.

- Importación general y restauración con snapshot previo, marcador durable y `retro-restore --recover`; recuperación automática ante errores y reintento tras interrupción. Escrituras de preferencias, marcadores y Workspace mediante `atomic_state`; publicación completa de temas nuevos. Lectores rechazan enlaces, archivos especiales y rutas inseguras. El respaldo manual conserva enlaces sin seguirlos y los snapshots rechazan destinos fuera del proyecto. Pruebas de fallos con HOME/XDG temporal.

- Corregidas tuberías con `grep -q` para consumir la salida completa y conservar la detección de errores con `pipefail` en Arch/ShellCheck. El modo Off de Experience se filtra en Fish antes de iniciar Python; el interruptor general y la omisión de Workspace siguen teniendo prioridad. Temas personales anteriores se regeneran desde su paleta al seleccionarlos o reinstalarlos. Pruebas focalizadas del benchmark y aislamiento de HOME/XDG incorporadas a ambos trabajos CI.
- El indicador SSH del prompt usa `$ssh_symbol` nativo de Starship 1.22.1 en los cuatro temas y sus variantes; se elimina `custom.ssh` y su proceso de shell por prompt. Se conservan dos líneas, Git y colores.
- Retro Experience incorpora modos Always, Smart, Minimal y Off mediante una preferencia opcional y portable. Smart recuerda la bienvenida por sesión Kitty o Konsole identificable en XDG runtime; otros terminales usan Always. No se alteran preferencias existentes.
- `retro-benchmark` informa mediana, extremos, p95, RSS máximo por proceso, módulos Starship, escenarios Git/SSH y coste de Experience en TTY; `--compare` instala dos checkouts en XDG temporales. Workspace señala rutas que dejaron de existir sin borrarlas.
- Se descartó una caché de inicialización de Starship, fzf y zoxide: su invalidación añade estado y complejidad frente a unos 16 ms medidos en conjunto. Tampoco se cambian los eventos postexec ni los menús Python sin un cuello de botella demostrado.
- Migración explícita de manifiestos antiguos con destinos repetidos: valida todas las filas, conserva respaldos no vacíos, rechaza respaldos contradictorios, guarda el TSV original y publica la versión consolidada de forma atómica. `retro-update --migrate-manifest` permite recuperar actualizaciones bloqueadas; su `--dry-run` no escribe.
- Introducido el esquema local de preferencias versión 1, independiente de `VERSION`. Migración idempotente de 0.10.0 y 0.11.1 con publicación atómica; las instalaciones nuevas publican el directorio completo sin reemplazar uno ajeno. Instalaciones, actualizaciones y respaldos rechazan esquemas futuros o inválidos antes de aplicar cambios. Conservados valores, temas, historial y Workspaces.
- La desinstalación publica y elimina `managed.tsv` mediante las mismas primitivas durables que la instalación; un fallo antes de publicar conserva el manifiesto para reintentar.
- Escritura atómica y sincronizada de `managed.tsv`, `update-pending` y metadata de snapshots; límites comprobados antes de añadir filas. Los respaldos nuevos se publican completos con inventario SHA-256 y se verifican antes de restaurar. Un fallo de recuperación conserva el marcador pendiente.
- `managed.tsv` usa un validador único para Bash y Python: rutas y respaldos autorizados, límites de tamaño y registros, UTF-8, permisos, enlaces y formato TSV completo. Conserva filas recuperables de instalaciones interrumpidas y checkouts reubicados; las operaciones rechazan manifiestos inválidos antes de modificar estado.
- Corregida la creación simultánea del directorio de bloqueo en XDG nuevo y conservada la terminal controladora en comandos interactivos. Los menús Marks y Workspace vuelven a leer el estado bajo el bloqueo antes de escribir; Gallery aplica juntos los ajustes dependientes. Añadidas pruebas de carrera, TTY y códigos de salida.
- Bloqueo exclusivo por instalación XDG para instalación, actualización, desinstalación, respaldos, importaciones, restauraciones y ajustes relacionados; espera acotada, rechazo de enlaces y descriptores falsos, y llamadas internas sin interbloqueo. Pruebas temporales de concurrencia, señales y recuperación.
- `retro-doctor` admite `helpers.rc` de XFCE con claves sin sección y avisa si falta, está vacío, es ilegible o contiene líneas inválidas; continúa el diagnóstico. El cambio explícito de terminal predeterminada conserva el formato de ese archivo.
- El instalador reconoce enlaces gestionados de un checkout anterior y migra el tema integrado elegido al checkout actual. `--replace` respalda rutas ajenas sin restablecer preferencias; `--theme` explícito se aplica al instalar.
- Regresiones con XDG aislado para XFCE y actualización desde 0.9.0 en otro checkout; incorporadas al CI Debian 13 y Arch Linux.

- Compatibilidad: preferencias locales esquema 1; intercambio portable versiones 1/2, Marks 1 y Workspace 1/2 conservados. El cambio de versión no introduce migraciones ni dependencias.
- Alcance del candidato: CachyOS, Wayland, audio y demás verificaciones gráficas pendientes se detallan en la checklist; CI Arch no las acredita. Referencias previas del usuario: Fish 52,7 ms y prompt 6,2/9,1/22,9 ms fuera de Git/Git pequeño/Git grande, con Smart validado en Konsole. No se repiten benchmarks porque no cambia el inicio.

## 0.11.1 - 2026-11-30

- Corregida la conexión de los seis eventos sonoros con acciones reales: inicio, selección, confirmación, fallo de tarea larga, tarea larga terminada y cambio de tema. Reproducción sin bloquear menús ni animación; bloqueo exclusivo evita superposiciones.
- `retro-sound test` informa evento, backend, volumen, estado y fallo con códigos de salida; `--preview` permite probar desde la galería sin cambiar preferencias. Doctor informa ausencia de backend, volumen cero y accesibilidad de PipeWire cuando el audio está activo.
- `retro-notify` valida el intervalo de 5 a 3600 segundos antes de guardar; los avisos conservan éxito o fallo y omiten Ctrl+C.
- Konsole usa temporalmente el formato de pestaña `%w` mediante su sesión DBus para mostrar el título dinámico de Tmux y restaura el formato anterior al salir. La comprobación gráfica de esta corrección permanece pendiente.
- Ajustadas instrucciones de menús estrechos y abreviación de rutas y ramas en el prompt estrecho, sin cambiar el formato personal guardado.
- Menús de Control Center y Retro Settings con encabezado común, siete categorías de ajustes, altura adaptable, navegación por flechas y cancelación segura.
- Nombres de panel guardados como metadatos Tmux independientes del título de Fish; cuatro paneles en orden superior izquierdo, superior derecho, inferior izquierdo e inferior derecho.
- `save` conserva la geometría Tmux local de distribuciones compatibles (incluido Tmux 3.8) y rechaza cuadrículas no representables; los intercambios portables omiten esa geometría específica de versión. El título de la sesión privada identifica Retro Workspace cuando el emulador admite títulos de terminal.
- Prompt de dos líneas reducido automáticamente en paneles de menos de 64 columnas, sin alterar la preferencia personal.
- Pruebas de regresión con XDG y Tmux aislados para nombres, orden, rutas con espacios y recuperación.
- Comparación local con XDG aislado y nueve muestras sobre el árbol previo `8fd7919`: inicio Fish 58,0 → 52,2 ms y prompt Starship 38,3 → 32,9 ms (medianas). Son mediciones de este equipo, no umbrales universales.

## 0.11.0 - 2026-11-29

- Agrupado `retro` en ocho categorías con submenús fzf o numéricos, navegación atrás y cancelación segura; conservados los comandos directos.
- Añadida galería de Retro Experience para Core, Orbit, seis sonidos y experiencia completa, con confirmación antes de guardar ajustes. Apariencia ofrece vista previa de prompt y tema, restauración y cursor verificado para Kitty.
- Ampliadas las definiciones Workspace a versión 2 con rutas y nombres por panel, selección, ratón optativo y captura de distribución mediante `retro-workspace save`. Las definiciones versión 1 se migran al editarse.
- Refinada la barra Tmux según las paletas centrales y el menú de marcadores; mejorados los mensajes de portapapeles y búsqueda.
- Añadidas pruebas de migración y recuperación de paneles, y una comparación local reproducible del inicio Fish con XDG aislado. Wayland y la revisión gráfica de 0.11.0 permanecen pendientes.

## 0.10.0 - 2026-11-29

- Corregida Retro Experience: animación independiente de banner minimal/off, audio concurrente con los primeros fotogramas, centrado adaptable y diagnóstico de ventana pequeña en previsualización manual. Se conserva Ctrl+C y se evita repetir la bienvenida en paneles Workspace.
- Añadido Retro Workspace con definiciones XDG, plantillas Minimal, Developer, System y Custom, sesiones Fish en un servidor Tmux aislado y distribuciones de 1, 2 o 4 paneles.
- Añadidos Retro Marks, salto de directorio en la shell actual, Retro Search local con vista previa y Retro Clipboard para Wayland/X11 bajo demanda.
- Integrados espacios y marcadores con paleta, menús, completado, diagnóstico, módulos opcionales, respaldos e intercambio portable versionado; importaciones estrictas y rutas personales excluidas por defecto.
- Retro Experience omite la bienvenida en paneles internos. La configuración Tmux generada desde cada paleta incluye actividad y bordes; el cambio de tema solo recarga el servidor Retro.
- Añadidas pruebas con estado XDG y socket Tmux aislados. Wayland permanece pendiente de prueba real.

## 0.9.0 - 2026-11-29

- Corregida la consulta de candidatos APT/Pacman con `LC_ALL=C` y el aviso de dependencias faltantes sin candidato; añadida regresión con locales español e inglés.
- Doctor distingue la terminal del escritorio, la integración Retro y el emulador actual sin deducir este último de `$TERM`; mejora el diagnóstico de fuentes alternativas.
- La selección reversible de terminal predeterminada de XFCE admite los emuladores con helper instalado y conserva la elección original al alternar.
- Registradas pruebas reales de CachyOS XFCE/X11 y Debian 13 KDE/X11. Wayland permanece pendiente.
- Corregido el perfil gestionado de Konsole para iniciar Fish y validar su integridad; selección automática y reversible como perfil predeterminado en ventanas nuevas.
- La terminal predeterminada de KDE admite Kitty o Konsole y conserva la elección previa al cambiar entre ambas. `retro-doctor` distingue shell activa, shell de login y `$SHELL`.
- Los ajustes gestionados de Alacritty, Ghostty y WezTerm fijan Fish con sus opciones nativas; pruebas de regresión cubren tema, reinstalación, reparación con respaldo y restauración.

- Añadidas las animaciones originales Retro Core y Retro Orbit con fotogramas 3D precalculados, color del tema XDG, temporización monotónica y cancelación explícita mediante Ctrl+C.
- Incorporados seis sonidos WAV sintetizados, volumen y eventos configurables, bienvenida opcional y avisos de tareas largas en Fish.
- Integrados los ajustes audiovisuales con la paleta, preferencias validadas, intercambio portable, respaldos y diagnóstico. Retro Experience y audio permanecen desactivados por defecto.
- Añadidas pruebas de activos, seguridad de TTY, migración de preferencias y rendimiento; conservadas las integraciones existentes.

## 0.8.0 - 2026-11-28

- Unificados los menús de comandos, ajustes y temas: encabezados, descripciones, búsqueda, cancelación y colores del tema activo cuando hay TTY.
- Menús numéricos adaptados al ancho de la terminal y legibles sin Nerd Font; navegación directa `retro COMANDO` y selector de temas personales sin fzf.
- Confirmaciones antes de restaurar, importar, instalar o eliminar desde Ajustes; campos vacíos cancelan sin modificar estado.
- Mejorados el menú inicial del instalador y el completado Fish; añadidas pruebas de ancho, cancelación, VS Code y migración desde 0.7.0.
- Añadida una captura real de la paleta en Kitty sobre X11, tomada con estado XDG temporal, y guía manual para CachyOS, Wayland y emuladores.

## 0.7.0 - 2026-11-28

- Añadida la paleta `retro` con búsqueda fzf o selección numérica, descripciones y ejecución de comandos existentes.
- Incorporados diez módulos optativos con estado, dependencias locales, activación XDG e instalación solo con `--yes`; Atuin se limita a búsqueda local bajo demanda y Delta usa colores del tema.
- Mejorados los menús y completado Fish para paleta, módulos y recuperación.
- Reforzada la validación de importaciones y respaldos: rechazo de enlaces, archivos ajenos, manifiestos inválidos y tamaños excesivos; exportaciones privadas.
- Añadida recuperación explícita de preferencias tras una actualización interrumpida.
- Pruebas de regresión de módulos, auditoría y migración desde 0.6.0; CI Debian/Arch ampliado y guía manual de CachyOS.

## 0.6.0 - 2026-11-28

- La configuración de Kitty incluye la preferencia XDG mediante `globinclude`; una instalación anterior sin ese archivo deja de emitir la advertencia y una instalación nueva lo crea.
- Añadidas pruebas de instalación nueva para cada emulador y de migración desde el commit 0.5.0, conservando tema, preferencias e historial.
- Completado nativo de Fish para comandos, opciones, temas, perfiles, emuladores y respaldos Retro.
- Perfiles de productividad independientes del tema visual, con abreviaciones condicionales y sin instalación de paquetes.
- Exportación e importación de preferencias en JSON versionado, validado y sin rutas personales ni datos sensibles.
- Temas personales XDG con creación, duplicación, edición de 16 colores ANSI, previsualización, contraste, intercambio y restauración; incluidos en respaldos.
- Opacidad configurable en el esquema gestionado de Konsole y fuente/tamaño en XFCE Terminal.
- Pruebas de regresión para portabilidad, perfiles, temas y completado.

## 0.5.0 - 2026-11-28

- Añadido `retro-update` con consulta previa, protección de cambios locales, avance fast-forward, respaldo y reaplicación de nuevas configuraciones sin instalar paquetes.
- Añadido `retro-settings` con menú de fzf o numérico, preferencias XDG, selección de tema y emulador, prompt compacto y ajustes visuales según capacidades.
- Añadidos `retro-backup`, `retro-restore` y `retro-benchmark`; mejorados `retro-doctor` y `retro-help` para preferencias, enlaces y emulador activo.
- Los ajustes visuales se superponen a las paletas sin alterar archivos generados; Fish, Starship y el historial permanecen independientes del emulador.
- Pruebas de regresión para actualización, preferencias, respaldos y menú; CI Debian 13 y Arch Linux ampliado.
- Corregida la selección de Fish para `chsh`: acepta únicamente rutas registradas en `/etc/shells` que resuelven al mismo ejecutable, incluso con enlaces simbólicos o diferencias entre `/usr/bin` y `/usr/sbin`.
- La restauración valida de nuevo la shell anterior y rechaza shells no registradas o cambiadas externamente.
- Añadidas pruebas de regresión de rutas equivalentes y ShellCheck como dependencia del CI Debian/Arch.

## 0.4.0 - 2026-11-28

- Diagnóstico `retro-doctor` de dependencias, versiones, fuente, shell, emuladores y enlaces.
- Opción voluntaria `chsh` para Fish con restauración de la shell anterior.
- Pruebas de independencia de Fish/Starship, conservación del historial, equivalencia de paletas y CI Debian 13/Arch Linux.
- Guía para la terminal integrada de VS Code.
- Núcleo funcional instalable sin emulador mediante `--core` o `--emulator none`.
- Detección y selección de Kitty, Konsole, Alacritty, Ghostty, WezTerm y XFCE Terminal; paquetes limitados al emulador elegido.
- Configuraciones visuales generadas desde las cuatro paletas y enlazadas al tema activo.
- Pruebas de instalación, respaldos y restauración para cada integración; Kitty conserva su configuración.

## 0.3.0 - 2026-11-27

- Cuatro temas Retro con paletas centrales y archivos derivados para Kitty, Fish, Starship y herramientas compatibles.
- Selector `retro-theme` interactivo y persistente, con soporte `--theme` en el instalador.
- Prompt Starship de dos líneas y ajustes de Kitty: fuente 13, margen 14 px, pestañas con contraste y cursor de bloque.
- Pruebas de generación, cambio de tema, restauración y configuración de Kitty.

## 0.2.0 - 2026-11-27

- Instalador verificable de JetBrainsMono Nerd Font Mono desde Nerd Fonts v3.5.1.
- Atajo KDE Ctrl+Alt+T reasignado a Kitty con restauración de la asignación previa.
- Comandos Fish `retro-help` y `retro-info`, con versión y tema activos.
- Pruebas de checksum, glifos y configuración de fuente de Kitty.

## 0.1.1 - 2026-11-26

- Corregido el indicador SSH de Starship tras inspección visual.
- Añadida preferencia de terminal KDE reversible y pruebas de restauración para KDE/XFCE.

## 0.1.0 - 2026-11-26

- Tema Retro Dark y configuraciones modulares de Kitty, Fish, Starship y herramientas opcionales.
- Instalador Bash con modos mínimo, completo, dry-run, respaldos y restauración.
- Pruebas de sintaxis y del ciclo de instalación en rutas XDG temporales.
