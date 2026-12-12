# Auditoría de núcleo compartido — 0.11.1

Base: `main` en `beae24b`, que integra el PR #11. Alcance: los componentes de estado, importación, recuperación, menús e integración con terminales; no una auditoría exhaustiva de seguridad de todo el repositorio.

El núcleo actual permite avanzar a **Release Readiness**. No se justifica otra reorganización general. La consolidación realizada elimina una implementación idéntica del rechazo de claves JSON duplicadas, sin crear módulos, dependencias ni formatos nuevos. Se conserva `portable.pairs` como interfaz y su mensaje `Campo duplicado: …`; delega en `workspace_store.pairs`, que `portable` ya importaba. Se retiran únicamente las importaciones de `sys` sin uso de `manifest.py` y `portable.py`.

## Hallazgos y decisiones

La prioridad indica impacto potencial al mantener o ampliar el sistema, no vulnerabilidades nuevas confirmadas. No se encontró en este alcance un defecto que exigiera cambiar el comportamiento.

| Prioridad | Área y evidencia | Impacto | Riesgo de consolidación | Beneficio real y decisión |
| --- | --- | --- | --- | --- |
| P1: preservar contratos | [Manifest](../scripts/manifest.py), [Config Schema](../scripts/preferences.py), [snapshots](../scripts/snapshot.py), [estado Workspace](../scripts/workspace_store.py) validan tipos, tamaños, permisos, enlaces y formatos distintos | Alto: son límites de confianza | Alto si una validación genérica sustituye reglas de cada dominio | Mantener validadores propios. Compartir la mecánica no debe convertir una lista cerrada en una validación permisiva |
| P1: mantener una primitiva | [atomic_state](../scripts/atomic_state.py) centraliza `replace`, `remove`, fsync y publicación NOREPLACE/EXCHANGE; preferencias, temas, manifiesto y Workspace lo reutilizan | Alto: integridad y publicación | Alto al sustituir operaciones con semánticas diferentes | Ya consolidado en fases anteriores. No añadir otra capa de repositorio ni una segunda transacción |
| P1: mantener coordinación | [lifecycle_lock](../scripts/lifecycle_lock.py), [snapshot](../scripts/snapshot.py) y [update.sh](../scripts/update.sh) separan exclusión, recuperación y actualización | Alto: orden entre operaciones | Alto: bloqueo heredado y recuperación tras fallos | Reutilizar el bloqueo y el orden de recuperación documentados. No fusionar ambos marcadores ni permitir recuperaciones implícitas durante consultas |
| P2: corregido | `portable.pairs` y `workspace_store.pairs` repetían exactamente el algoritmo y el mensaje | Medio: deriva del rechazo de JSON ambiguo | Bajo: la dependencia ya existía | Dos implementaciones pasan a una. Wrapper conservado y regresión de duplicados anidados con mensaje exacto |
| P2: diferido | [portable.read_limited](../scripts/portable.py), [theme.import_palette](../scripts/theme.py) y [workspace_store.read_file](../scripts/workspace_store.py) repiten apertura sin seguir enlaces y lectura acotada | Alto si divergen en el futuro | Medio: permisos privados adicionales para estado XDG, límites, ausencia opcional, comprobación previa de tamaño y mensajes distintos | Un lector universal requeriría políticas configurables y tocaría tres límites de confianza para ahorrar pocos bloques. Mantener las pruebas de enlaces, FIFO, permisos y tamaños; reconsiderar ante un cambio común real |
| P2: diferido | Resolución XDG en Python, [common.sh](../scripts/common.sh) y Fish | Medio: rutas consistentes | Medio/alto si se cambia cuándo se lee el entorno o se añade un proceso al inicio | Las constantes Python se resuelven al cargar cada CLI; Bash y Fish necesitan resolución nativa. Un singleton global o un puente entre lenguajes no aporta suficiente beneficio |
| P2: mantener | [preferences.VALID](../scripts/preferences.py) y [portable.KEYS](../scripts/portable.py) parecen listas duplicadas | Alto: alcance de exportaciones | Alto si se exportan automáticamente todas las preferencias | Son contratos distintos: las preferencias incluyen emulador y módulos locales; el intercambio portable usa una lista explícita. No derivarla de `VALID` |
| P3: mantener | `_unique` del esquema y `unique` de snapshots repiten rechazo de claves | Bajo/medio | Bajo en algoritmo; medio en mensajes y dependencias | Mantener mensajes propios. No hacer depender preferencias de Workspace ni agrandar `atomic_state` con parsers solo para ahorrar unas líneas |
| P3: mantener | [ui.py](../scripts/ui.py) ya sirve a Settings, Gallery, temas y comandos de productividad; los llamadores gestionan sus confirmaciones y acciones | Medio: navegación y cancelación | Medio: fzf, menú numérico, terminal estrecha y NO_COLOR | No introducir una jerarquía de menús ni un dispatcher nuevo. La presentación común ya está centralizada |
| P3: mantener | Emuladores: [emulators.sh](../scripts/emulators.sh) resuelve ejecutables; `common.sh` enumera archivos; `preferences.py` genera overlays; `settings.py` muestra capacidades; `snapshot.py` identifica integraciones | Medio: consistencia al añadir soporte | Alto si se cambian opciones de aplicaciones para encajar una API uniforme | Conservar implementaciones por emulador. Las listas no representan el mismo dato. Un catálogo entre Bash y Python añadiría parsing/procesos y no eliminaría los generadores específicos |
| P3: corregido | README describía crear el respaldo previo antes de verificar el elegido; `snapshot._restore` valida primero | Bajo: instrucciones de recuperación | Bajo | Ajustar documentación al orden real, sin cambiar implementación |

## Dependencias y responsabilidades

```mermaid
flowchart TD
    portable --> preferences
    portable --> workspace_store
    portable --> theme
    portable -. "solo al importar" .-> snapshot
    snapshot --> preferences
    snapshot --> workspace_store
    snapshot --> theme
    snapshot --> manifest
    theme --> manifest
    preferences --> atomic_state
    workspace_store --> atomic_state
    manifest --> atomic_state
    theme --> atomic_state
    snapshot --> atomic_state
    preferences --> lifecycle_lock
    workspace_store --> lifecycle_lock
    manifest --> lifecycle_lock
    theme --> lifecycle_lock
    snapshot --> lifecycle_lock
```

`atomic_state` y `lifecycle_lock` no importan módulos de dominio. El manifiesto decide qué rutas pertenecen al proyecto; preferencias decide claves y overlays; Workspace valida sus JSON; snapshot coordina respaldo y recuperación. `common.sh` conserva el dry-run, los enlaces gestionados y los respaldos del instalador, delegando validación y escritura durable en Python.

Hay referencias diferidas entre `theme` y `ui`, y de `experience` hacia `gallery`: se ejecutan al solicitar una acción o un menú. No se convierten en imports globales. Esto conserva la posibilidad de cargar los módulos sin ejecutar menús ni efectos. La consolidación de `pairs` no añade aristas al grafo existente.

Los CLI mantienen `argparse` y mensajes de dominio. Las funciones Fish recargan tema o abreviaciones solo tras acciones pertinentes y conservan los códigos de salida. No se sustituye esto por una política global de excepciones: podría ocultar errores específicos o cambiar la cancelación.

## Limpieza comprobada

La comprobación AST de nombres importados señaló `sys` sin uso en `manifest.py` y `portable.py`. Se contrastó con referencias de CLI, Fish, instaladores y pruebas antes de retirarlo. No se identificaron más importaciones sin uso entre los componentes inspeccionados.

No se eliminaron funciones por falta de llamadas Python: `restore_configs` también se usa desde `install.sh --restore` y `scripts/restore.sh`; `recoverable_foreign` protege sustituciones en el instalador; `_publish_new_directory` se llama desde la preparación de preferencias; `experience.sound` conserva llamadas de compatibilidad y pruebas. Los wrappers CLI y Fish forman parte de las interfaces existentes.

## Extensiones posteriores, sin infraestructura nueva

| Funcionalidad futura | Puntos existentes que puede reutilizar | Condición antes de implementarla |
| --- | --- | --- |
| Retro Projects | Validación de directorios y definiciones de Workspace, menú `ui.select`, CLI/Fish, bloqueo y snapshots | Definir primero qué dato es propio de Projects y qué referencia a Workspace; evitar duplicar estado, ejecutar comandos de definiciones o asumir que una ruta existente es segura |
| Retro Dev | CLI bajo demanda, perfiles de abreviaciones, módulos opcionales y detección local de paquetes | Separar configuración de ejecución e instalación; no cargar detección de herramientas desde el prompt ni instalar paquetes implícitamente |
| Retro Snippets | Lectura acotada, JSON con claves únicas, lista cerrada, escritura durable y menú común | Definir si el contenido es texto o una acción ejecutable; no ampliar el alcance de importaciones para ejecutar contenido. Dar formato y versión propios solo cuando se implemente |
| Retro SSH | Validadores de rutas, menú, CLI/Fish y consultas locales bajo demanda | Definir los límites de lectura y ejecución. Credenciales, agentes, historial y rutas personales no deben entrar en exportaciones o snapshots por reutilizar una API existente |

No se crean tablas, registros de plugins, modelos de datos ni servicios para esas funcionalidades. Cuando se solicite una de ellas, deberá tener pruebas aisladas y un contrato de estado explícito. No se debe usar `preferences` como almacén genérico ni importar `snapshot` desde las primitivas inferiores.

## Verificación y recomendación

Pruebas focalizadas: corrupción y duplicados JSON anidados, portabilidad histórica, sintaxis/paletas, ayudas CLI y ciclo de instalación/reinstalación/desinstalación con HOME/XDG temporales. La suite completa corresponde al CI Debian 13 y Arch Linux; Arch no acredita compatibilidad gráfica de CachyOS.

No se modifica ningún componente de inicio, Fish, prompt o Experience. No se presenta una nueva medición de rendimiento: las referencias reales (Fish 52,7 ms; prompt fuera de Git 6,2 ms, Git pequeño 9,1 ms y grande 22,9 ms) siguen siendo antecedentes del usuario, no resultados de esta auditoría.

Recomendación: avanzar a **Release Readiness**, usando los contratos y pruebas ya existentes. Reabrir una consolidación solo cuando un defecto o una ampliación concreta demuestre que mantener dos implementaciones aumenta el riesgo; no programar una nueva fase de refactorización general por tamaño o estilo.
