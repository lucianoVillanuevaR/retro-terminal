# Esquema local de preferencias

El archivo `${XDG_CONFIG_HOME:-~/.config}/retro-terminal/preferences/.schema.json` contiene `{"schema_version":1}`. Su versión describe el formato local de `preferences/`; es independiente de `VERSION`, del formato de intercambio `retro-export` y del formato de Workspaces. El archivo es privado y se publica con escritura atómica y fsync bajo Lifecycle Lock.

Una instalación gestionada de 0.10.0 o 0.11.1 tiene `.managed` y carece de `.schema.json`: ese es el esquema legado implícito 0. Antes de migrarlo se validan el marcador, las preferencias conocidas y los archivos generados. La migración añade solo `.schema.json`; conserva valores, tema, historial Fish, Marks y Workspaces. `retro-backup` incluye el archivo nuevo; los respaldos antiguos sin él siguen siendo compatibles. Repetir la migración no reescribe el archivo.

`python3 scripts/preferences.py check-schema` consulta el esquema sin escribir; `python3 scripts/preferences.py migrate` aplica la migración explícitamente. Instalación y actualización comprueban el esquema antes de modificar configuraciones. Se rechazan versiones futuras, formatos inválidos, claves duplicadas, enlaces, archivos demasiado grandes y permisos inseguros. Si una escritura se interrumpe antes de publicarse, el estado legado queda disponible para reintentar. Ninguna migración se ejecuta al iniciar Fish.
