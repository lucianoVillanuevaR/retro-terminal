# Ejecutar pruebas

La entrada común para desarrollo y CI es `./tests/run.sh`. Requiere Linux
(Debian 13 o Arch), Bash y Python 3.11+. Usa ejecución **secuencial**: no hay
paralelismo entre archivos ni entre métodos de una clase.

```bash
./tests/run.sh --list
./tests/run.sh --quick
./tests/run.sh --changed                 # base: origin/main
./tests/run.sh --changed main
./tests/run.sh --changed main --list     # inspección, sin ejecutar
./tests/run.sh --group runner
./tests/run.sh --group shell --group workspace
./tests/run.sh --full                    # también es el modo predeterminado
```

`--list` se combina con cualquier modo y muestra rutas, grupos y pertenencia
a quick. Los grupos son `static`, `release`, `install`, `integrity`, `shell`,
`settings`, `migration`, `desktop`, `update`, `modules`, `ui`, `performance`,
`experience`, `workspace` y `runner`. Un grupo desconocido u opciones
incompatibles producen código 2, sin ejecutar pruebas.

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

Cada prueba inicia una sesión de procesos. El supervisor Linux actúa como
subreaper para recoger también hijos que hacen doble fork, como servidores
Tmux. Tras éxito, fallo, timeout, SIGINT o SIGTERM termina sus descendientes
(TERM y luego KILL si hace falta), recoge sus estados y elimina el entorno.
No usa `pkill`, sockets personales ni `tmux kill-server` global.
Si quedan hijos que no puede terminar, falla y conserva el árbol para revisión.
SIGKILL al propio supervisor no permite ejecutar limpieza.

Los métodos de lifecycle-lock conservan su fixture compartido y su orden
secuencial. Experience y sonido se ejecutan en intérpretes independientes:
sus cambios a `os.environ` y módulos importados no pasan a otro archivo.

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

Los PR ejecutan full en ambas distribuciones. Los pushes a main validan el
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
