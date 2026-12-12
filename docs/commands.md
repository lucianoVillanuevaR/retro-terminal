# Guía de comandos 0.11.1

`retro` abre el centro de control. `retro list` lista todos los comandos directos, `retro search TEXTO` los filtra y `retro run COMANDO` los ejecuta.

| Área | Comandos principales |
| --- | --- |
| Workspace | `retro-workspace create/open/edit/save/list/stop/remove` |
| Proyectos | `retro-mark`, `retro-jump` |
| Búsqueda | `retro-search files/dirs/content` |
| Apariencia | `retro-settings`, `retro-theme`, `retro-profile` |
| Experience | `retro-experience gallery/preview/on/off/mode`, `retro-animation`, `retro-sound`, `retro-banner` |
| Herramientas | `retro-module`, `retro-clipboard`, `retro-copy`, `retro-paste` |
| Sistema | `retro-info`, `retro-doctor`, `retro-update --check`, `retro-benchmark` |
| Datos | `retro-backup`, `retro-restore`, `retro-export`, `retro-import` |

Para capturar una distribución, abre una definición con `retro-workspace open NOMBRE`, organiza sus ventanas y paneles en el servidor Retro y ejecuta `retro-workspace save NOMBRE` desde otra terminal o desde un panel. Solo se capturan nombres, directorios, número de paneles y selección. `--panel-path VENTANA N RUTA`, `--panel-name VENTANA N NOMBRE`, `--window-path VENTANA RUTA`, `--active-window N`, `--active-pane VENTANA N` y `--mouse on|off` editan la definición. Las ediciones se aplican a la próxima sesión nueva.

`retro-workspace export` y `retro-export --include-workspace` omiten todas las rutas personales salvo que se use `--include-paths`. La importación de rutas absolutas exige `--allow-absolute-paths`. Los intercambios portables omiten la geometría específica de Tmux; los respaldos locales sí la conservan.

## Posiciones y navegación

`retro-settings` agrupa Apariencia, Prompt, Experiencia audiovisual, Integración con terminales, Productividad, Sistema y Respaldos y datos. Esc o 0 vuelve al menú anterior. Todos los comandos directos siguen disponibles.

## Sonido y avisos

`retro-sound status` muestra el interruptor general, el volumen y los seis eventos. `retro-sound event EVENTO on|off` cambia cada evento por separado. `retro-sound test EVENTO` prueba el estado configurado; `retro-sound test EVENTO --preview` permite escuchar el WAV aunque ese evento esté desactivado, sin guardar cambios. La galería usa este último modo. La prueba informa el backend y devuelve 0 si el reproductor aceptó el archivo, 2 si está desactivado, 3 para volumen cero, 4 sin backend, 5 si otro efecto ocupa la reproducción y 6 si fallan los reproductores. Un 0 no garantiza que el sonido se haya oído: hay que comprobar la salida física.

| Evento | Acción real |
| --- | --- |
| `startup` | Abrir una Fish interactiva con Experience y sonido activos, fuera de paneles Workspace |
| `navigation` | Seleccionar una opción de un menú Retro |
| `confirm` | Aplicar un ajuste confirmado correctamente |
| `error` | Fallo de Retro Theme, Retro Settings o Retro Workspace; o tarea Fish larga fallida |
| `complete` | Terminar correctamente una tarea Fish de al menos el umbral configurado |
| `theme` | Aplicar un tema distinto |

`retro-notify on 5` activa avisos con umbral mínimo de cinco segundos; admite hasta 3600. `retro-notify off` los desactiva. En Fish, `sleep 6` y `sleep 6; and false` permiten comprobar los dos resultados sin servicios ni comandos de proyecto. Ctrl+C cancela sin aviso.

Para cuatro paneles, los índices 1–4 son superior izquierdo, superior derecho, inferior izquierdo e inferior derecho. Ejemplo: `retro-workspace edit tesis --panel-name terminal 3 Documentacion` y `retro-workspace edit tesis --panel-path terminal 3 '/proyecto/docs con espacios'`. `retro-workspace save tesis` captura también el tamaño de una cuadrícula compatible; rechaza distribuciones que no puede recrear fielmente.
