# Ejecutar pruebas

La entrada común para desarrollo y CI es `./tests/run.sh`. Requiere Linux
(Debian 13 o Arch), Bash y Python 3.11+. La ejecución es **secuencial por
defecto**. `--jobs N` permite concurrencia limitada entre archivos; los métodos
de una clase siguen siendo secuenciales.

```bash
./tests/run.sh --list
./tests/run.sh --quick
./tests/run.sh --changed                 # base: origin/main
./tests/run.sh --changed main
./tests/run.sh --changed main --list     # inspección, sin ejecutar
./tests/run.sh --group runner
./tests/run.sh --group shell --group workspace
./tests/run.sh --group migration --jobs 2
./tests/run.sh --quick --jobs 2
./tests/run.sh --full                    # también es el modo predeterminado
```

`--list` se combina con cualquier modo y muestra rutas, grupos y pertenencia
a quick. Los grupos son `static`, `release`, `install`, `integrity`, `shell`,
`settings`, `migration`, `desktop`, `update`, `modules`, `ui`, `performance`,
`experience`, `workspace` y `runner`. Un grupo desconocido u opciones
incompatibles producen código 2, sin ejecutar pruebas.
`--jobs` acepta enteros entre 1 y 32 y se puede combinar con cualquier modo.
`--list` también muestra los límites especiales de concurrencia.

## Planificación y concurrencia

El planificador respeta el orden de lanzamiento del inventario y mantiene
como máximo N supervisores activos. Cada supervisor ejecuta un único archivo,
con su propio árbol HOME/XDG/runtime, sesión y subreaper. La limpieza normal
de un supervisor solo alcanza a los descendientes de ese archivo. El proceso
padre recoge posibles huérfanos de un supervisor caído después de detener a
los demás supervisores. Los entornos tienen nombres cortos para admitir los
sockets Unix de Tmux, incluidos los fixtures con espacios en sus rutas.

- Los grupos `performance` y `settings` son exclusivos: esperan a que terminen
  todos los archivos activos y bloquean nuevos lanzamientos hasta completar
  su limpieza. Settings también ejecuta `benchmark.sh`.
- `experience` admite solo un archivo activo: animación y audio no se
  solapan entre sí. Pueden compartir ejecución con un archivo ordinario.
- Una barrera pendiente no se salta para adelantar otros archivos. Esto
  conserva un orden predecible, aunque deje temporalmente una plaza libre.

Los fallos ordinarios no vacían la cola. El código final corresponde al primer
fallo **en orden de inventario**, aunque otro fallo termine antes. Una señal
de cancelación detiene nuevos lanzamientos y se comunica a todos los
supervisores activos; después se recoge a sus hijos. Un supervisor caído o
un fallo de limpieza detiene la cola y hace fallar el comando.

En paralelo, stdout y stderr se guardan en archivos temporales privados 0600
y se muestran juntos al terminar cada archivo, sin mezclar líneas de dos
pruebas. RUN se imprime al lanzar; PASS/FAIL incluye su duración. Los informes
de estado usan archivos separados de esos logs y solo se leen al salir el
supervisor. El resumen total incluye el arranque y la planificación.

## Cobertura y selección

`tests/inventory.json` conserva, en el orden original, los **32 scripts del CI**
anterior y añade `test-runner.py`. CI siempre ejecuta `--full` en Debian 13 y
Arch Linux; los modos reducidos son herramientas locales, no sustituyen esa
validación. Se conservan los nombres de los jobs `debian-13` y `arch-linux`.

Quick ejecuta sintaxis/paletas, locales de paquetes, `test-install.sh`
(dry-run, instalación, reinstalación, respaldos y desinstalación), atomicidad
y las regresiones del ejecutor. No ejecuta benchmarks ni las esperas largas
de Experience. Es una selección por alcance: no promete una duración fija.

Changed compara contra el merge-base de BASE y HEAD, incluye commits de la
rama, índice, cambios sin preparar, archivos nuevos no ignorados y ambos
lados de renombrados/eliminaciones. Siempre conserva quick. No consulta la
red ni actualiza la referencia base; actualizarla corresponde al usuario.

El mapa explícito de `tests/runner.py` solo reduce cobertura para dependencias
conocidas de herramientas hoja, documentación y pruebas concretas. Incluye
la dependencia de review respecto a portable-recovery. Los componentes
compartidos (instalador, preferencias, estado, temas y Fish), los cambios al
ejecutor/inventario/workflows y **cualquier ruta desconocida** seleccionan full.
Si no se puede resolver BASE o leer el diff, también selecciona full e informa
el motivo. Añadir una dependencia exige revisar ese mapa y sus regresiones;
no se deducen dependencias solamente del nombre del archivo.

`check-syntax.sh` sigue incluyendo `test-palettes.py` y `build-themes.py --check`;
no se ejecuta otra copia de paletas como entrada independiente.
`test-font.sh` continúa siendo una comprobación manual de una fuente oficial
previamente instalada, fuera de las 32 entradas originales. La suite no
descarga fuentes ni instala paquetes para esta comprobación.

## Aislamiento y limpieza

Ejecuta los scripts existentes mediante el ejecutor: invocarlos directamente
no ofrece el aislamiento exterior. Cada archivo recibe HOME, config, data,
state, cache, runtime y TMPDIR nuevos, dentro de un árbol privado en `/tmp`.
Runtime tiene permisos 0700. Los árboles temporales internos creados por los
scripts también quedan bajo este TMPDIR. Se conserva la búsqueda de herramientas
por PATH y la configuración regional. Cada proceso recibe umask 0077 para que
los fixtures no dependan de permisos de grupo heredados del entorno local.

El ejecutor limpia variables XDG/Retro/Starship, SSH, Tmux, emuladores,
sesión gráfica y DBus, configuración Python y Git heredadas. Desactiva
configuración Git global/de sistema y escritura de bytecode Python.
El wrapper ejecutable usa Bash con `-p` para evitar cargar `BASH_ENV` antes
del saneamiento; se recomienda invocarlo como `./tests/run.sh`.
Las propias pruebas pueden crear variables de sesión simuladas después.
Esto aísla configuración y procesos; no es un sandbox para código hostil.

Cada prueba inicia una sesión de procesos. Su supervisor Linux actúa como
subreaper para recoger también hijos que hacen doble fork, como servidores
Tmux. Tras éxito, fallo, timeout, SIGINT o SIGTERM termina sus descendientes
(TERM y luego KILL si hace falta), recoge sus estados y elimina el entorno.
No usa `pkill`, sockets personales ni `tmux kill-server` global.
Si quedan hijos que no puede terminar, falla y conserva el árbol para revisión.
SIGKILL al propio supervisor no permite ejecutar limpieza.
Con `--jobs` mayor que uno, el padre puede recuperar sus huérfanos y eliminar
su entorno tras una caída; SIGKILL al propio padre impide esa recuperación.

Los métodos de lifecycle-lock conservan su fixture compartido y su orden
secuencial. Experience y sonido se ejecutan en intérpretes independientes:
sus cambios a `os.environ` y módulos importados no pasan a otro archivo.
Las instrucciones locales `AGENTS.override.md` están ignoradas por Git y se
excluyen de las copias de checkout usadas por las migraciones. No se incluyen
en fixtures de actualización ni en los archivos publicados del proyecto.

## Resultados y límites

Cada entrada imprime RUN, PASS/FAIL, segundos transcurridos y código de salida;
la duración incluye preparación y limpieza del entorno exterior. Al finalizar
se muestra el número de aprobadas, fallidas y pendientes, además del total.
Los fallos ordinarios no impiden ejecutar las entradas restantes.

- Éxito: 0; fallos: primer código no cero del script.
- Timeout: 124; señal del script: 128 + señal; error al iniciar: 127.
- Cancelación del ejecutor: 128 + señal; detiene la selección restante.
- Argumentos inválidos: 2; un fallo interno del supervisor también falla la ejecución.

El límite predeterminado es 600 segundos **por archivo**, ajustable mediante
`--timeout SEGUNDOS`. Las omisiones opcionales anunciadas por scripts existentes
siguen visibles en su salida; PASS indica código 0, no que se haya ejecutado
una comprobación opcional omitida. Konsole necesita sus herramientas KDE y
puede omitirse si faltan; las dependencias CI actuales se conservan.

Las duraciones registradas por el ejecutor son de pruebas, no benchmarks del
producto. `--group performance` y full conservan la regresión que ejecuta el
benchmark con una muestra. No hace falta repetirlo para cambios exclusivos
al ejecutor. Las mediciones existentes de Fish/prompt siguen documentadas
en `docs/performance-0.11.1.md`.

## CI

Los PR ejecutan `--full --jobs 2` en ambas distribuciones. Los pushes a main validan el
commit integrado; las ramas de trabajo no generan una segunda ejecución push.
Los tags se verifican en el flujo de release, que conserva `workflow_call`
y el checkout del commit exacto seleccionado por `release.yml`.

Concurrency cancela ejecuciones obsoletas del mismo PR o main. Las llamadas
desde release usan una clave por ejecución/intento y no cancelan otras
releases ni comparten el grupo `release-TAG` del workflow publicador.
Las validaciones de ambos sistemas no acreditan compatibilidad gráfica
completa con CachyOS o Wayland.

Para cambios al ejecutor, empieza por `--group runner` y `--quick`; añade
grupos relacionados si cambia el saneamiento de sesiones. Las regresiones
del ejecutor comprueban selección, cobertura original, estado personal
inalterado, códigos, duraciones, cancelación, timeouts, hijos desacoplados
y Tmux privado sin cerrar un servidor ajeno.
Las regresiones de concurrencia añaden límites de plazas, aislamiento entre
servidores Tmux simultáneos, fallos fuera de orden, timeouts sin matar vecinos,
cancelación de todos los supervisores y recuperación de un supervisor caído.
Las políticas de rendimiento se comprueban con scripts sintéticos, sin
ejecutar benchmarks productivos.

## Evidencia de preparación histórica

`test-config-schema.py` tiene cinco casos: solo tres llaman a `install_old`.
Antes se extraía el mismo archive en los cinco `setUp`, incluso en los dos
casos de instalación nueva que nunca usan ese checkout. Ahora se extrae al
pedir la instalación antigua, manteniendo un árbol independiente por caso y
el archive ya compartido en memoria por clase. Son tres extracciones en vez
de cinco (40% menos para ese fixture); no se atribuye ese porcentaje al tiempo
total de la suite. Las cinco regresiones funcionales se conservan.

No se comparten instalaciones históricas mutables ni se añaden cachés
persistentes. Las demás preparaciones permanecen sin optimizaciones
especulativas.

## Duraciones CI existentes

Referencia: [Tests #112 de PR #17](https://github.com/lucianoVillanuevaR/retro-terminal/actions/runs/50207462385),
commit `7d2eab1`, terminado el 18 de diciembre de 2026 (UTC), antes del
paralelismo. Son tiempos de metadatos de GitHub, sin nuevas ejecuciones.

| Job | Pruebas | Dependencias | Job completo |
| --- | ---: | ---: | ---: |
| Debian 13 | 436 s | 18 s | 464 s |
| Arch Linux | 598 s | 9 s | 623 s |

La suite ocupa aproximadamente el 94% y el 96% del tiempo de cada job;
optimizar la instalación de dependencias no ataca el coste dominante. La
API del conector omite los tiempos, por lo que se consultaron los metadatos
REST de los jobs. El intento de lectura parcial no proporcionó un rango
utilizable; no se descargaron logs completos de ejecuciones correctas. Por ello no se
presenta un ranking de archivos CI que esos metadatos no permiten demostrar.
Las duraciones de la nueva ejecución CI quedan pendientes; no se espera CI
para validar localmente este cambio.

## Comparación local del mismo grupo

En Debian 13 local, con ocho CPU detectadas, se ejecutaron las mismas seis
pruebas de migración, primero secuenciales y después con dos supervisores.
Cada archivo recibió HOME/XDG nuevos. Ambas pasadas aprobaron los seis
archivos, sin omisiones y sin ejecutar benchmarks productivos.

| Prueba | `--jobs 1` | `--jobs 2` |
| --- | ---: | ---: |
| Migración 0.5 | 5,106 s | 6,029 s |
| Migración 0.6 | 4,708 s | 5,571 s |
| Migración 0.7 | 4,202 s | 4,707 s |
| Migración 0.9 | 6,616 s | 7,108 s |
| Checkout reubicado | 9,266 s | 9,471 s |
| Migración 0.10 | 3,552 s | 3,963 s |
| **Tiempo total del grupo** | **33,451 s** | **20,093 s** |

El ahorro observado es **13,358 s (39,9%)** sobre el tiempo total; no sobre la
suma de tiempos individuales. El checkout reubicado fue el archivo más
lento de este grupo. Algunos archivos tardaron más al compartir CPU, pero
se redujo el tiempo de espera del grupo. No se extrapola este porcentaje al
CI completo ni a CachyOS. Es una pareja de mediciones, en orden secuencial
primero, con posibles efectos de carga y caché del sistema; no una estimación
estadística ni una comparación del rendimiento del producto.

```bash
./tests/run.sh --group migration --jobs 1
./tests/run.sh --group migration --jobs 2
```
