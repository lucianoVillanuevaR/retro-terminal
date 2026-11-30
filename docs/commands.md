# Guía de comandos 0.11.1

`retro` abre el centro de control. `retro list` lista todos los comandos directos, `retro search TEXTO` los filtra y `retro run COMANDO` los ejecuta.

| Área | Comandos principales |
| --- | --- |
| Workspace | `retro-workspace create/open/edit/save/list/stop/remove` |
| Proyectos | `retro-mark`, `retro-jump` |
| Búsqueda | `retro-search files/dirs/content` |
| Apariencia | `retro-settings`, `retro-theme`, `retro-profile` |
| Experience | `retro-experience gallery/preview/on/off`, `retro-animation`, `retro-sound`, `retro-banner` |
| Herramientas | `retro-module`, `retro-clipboard`, `retro-copy`, `retro-paste` |
| Sistema | `retro-info`, `retro-doctor`, `retro-update --check`, `retro-benchmark` |
| Datos | `retro-backup`, `retro-restore`, `retro-export`, `retro-import` |

Para capturar una distribución, abre una definición con `retro-workspace open NOMBRE`, organiza sus ventanas y paneles en el servidor Retro y ejecuta `retro-workspace save NOMBRE` desde otra terminal o desde un panel. Solo se capturan nombres, directorios, número de paneles y selección. `--panel-path VENTANA N RUTA`, `--panel-name VENTANA N NOMBRE`, `--window-path VENTANA RUTA`, `--active-window N`, `--active-pane VENTANA N` y `--mouse on|off` editan la definición. Las ediciones se aplican a la próxima sesión nueva.

`retro-workspace export` y `retro-export --include-workspace` omiten todas las rutas personales salvo que se use `--include-paths`. La importación de rutas absolutas exige `--allow-absolute-paths`. Los intercambios portables omiten la geometría específica de Tmux; los respaldos locales sí la conservan.

## Posiciones y navegación

`retro-settings` agrupa Apariencia, Prompt, Experiencia audiovisual, Integración con terminales, Productividad, Sistema y Respaldos y datos. Esc o 0 vuelve al menú anterior. Todos los comandos directos siguen disponibles.

Para cuatro paneles, los índices 1–4 son superior izquierdo, superior derecho, inferior izquierdo e inferior derecho. Ejemplo: `retro-workspace edit tesis --panel-name terminal 3 Documentacion` y `retro-workspace edit tesis --panel-path terminal 3 '/proyecto/docs con espacios'`. `retro-workspace save tesis` captura también el tamaño de una cuadrícula compatible; rechaza distribuciones que no puede recrear fielmente.
