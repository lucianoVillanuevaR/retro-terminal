# Rendimiento y calidad en 0.11.1

Comparación local reproducible: `./scripts/benchmark.sh 5 --compare RUTA_MAIN RUTA_CANDIDATA`. Ambos checkouts se instalaron por separado con HOME/XDG temporales, `--config-only --minimal --emulator none`, Starship 1.22.1 y Fish 4.0.2. Las cifras son medianas de cinco muestras, en ms; p95, mínimo, máximo y RSS se imprimen por el comando. La carga del equipo y las cachés de archivos pueden cambiar el resultado.

| Escenario | main | candidato |
| --- | ---: | ---: |
| Inicio Fish interactivo | 61,3 | 61,1 |
| Prompt Git pequeño (10 archivos) | 41,9 | 10,2 |
| Prompt Git grande (1200 archivos) | 48,0 | 13,4 |
| Prompt SSH simulado, Git pequeño | 42,3 | 9,9 |
| Inicio con Experience desactivado | 59,7 | 60,3 |
| Inicio con Experience activado | 1576,4 | 1579,0 |

La reducción del prompt se atribuye a sustituir `custom.ssh` (que ejecutaba una shell) por el símbolo SSH nativo de `hostname`. El RSS máximo mediano de Starship en Git pequeño fue 17 576→11 816 KiB; el de Fish con Experience activado fue 17 604→17 652 KiB. Son máximos del proceso medido, no sumas de memoria residente de todos los hijos. El tiempo de Experience activado incluye los 1400 ms de animación; no representa el coste de preparación del núcleo. La mediana de Fish varió entre series y no se atribuye mejora del inicio a este cambio.

`starship timings` identifica `git_status` como el módulo principal en repositorios grandes. Se conservó su información. La inicialización de Starship, zoxide y fzf suma aproximadamente 16 ms según las mediciones de partida; una caché necesitaría invalidación por versión, binario y configuración y no se justificó sin beneficio adicional demostrado. `settings.py --help` medido con diez muestras dio 69,9 ms en main y 68,4 ms en el candidato: no se refactorizaron los menús por esa diferencia. El manejador Fish de avisos sigue consultando una preferencia por comando para permitir cambios durante la sesión; no se añadió un proceso residente.

La comparación se hizo en Debian 13 local. El CI de Arch Linux verifica regresiones allí, pero no demuestra compatibilidad gráfica con CachyOS o Wayland.
