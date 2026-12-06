# Contrato de `managed.tsv`

`$XDG_STATE_HOME/retro-terminal/managed.tsv` registra enlaces creados por Retro Terminal. Bash y Python usan `scripts/manifest.py` como único validador. El archivo es UTF-8, regular, propiedad del usuario, privado (sin permisos de grupo u otros) y tiene un solo enlace duro. Admite hasta 256 KiB y 512 registros.

Cada registro termina en LF y contiene exactamente dos columnas separadas por un tabulador:

```text
DESTINO_ABSOLUTO<TAB>RESPALDO_ABSOLUTO_O_VACÍO<LF>
```

Los destinos pertenecen a las rutas de configuración gestionadas en `XDG_CONFIG_HOME` o a los dos archivos de Konsole en `XDG_DATA_HOME`. Las funciones Fish se limitan a los nombres reservados `retro.fish`, `retro-*.fish`, `__retro_*.fish`, `c.fish`, `view.fish` y `findfile.fish`; los archivos `conf.d` usan `retro-*.fish`. El validador rechaza destinos desconocidos, duplicados, rutas relativas, componentes `.` o `..`, separadores repetidos, campos adicionales, controles, registros sin LF final y rutas excesivamente largas. Los directorios intermedios bajo cada raíz XDG no pueden ser enlaces simbólicos. El destino final puede faltar, ser un enlace simbólico, un archivo regular con un solo enlace duro o un directorio; se rechazan tipos especiales y enlaces duros adicionales.

El respaldo vacío significa que no había ruta ajena que conservar. Si existe, debe corresponder exactamente a `$XDG_STATE_HOME/retro-terminal/backups/SELLO/DESTINO_SIN_BARRA_INICIAL`. El sello es un componente simple sin separadores. Se rechazan directorios intermedios enlazados y respaldos regulares con enlaces duros adicionales. El archivo final de respaldo puede faltar mientras se completa `--replace`; un enlace simbólico final puede proceder de una ruta ajena respaldada y no se sigue durante la validación. La desinstalación conserva los respaldos enlazados y deja su registro pendiente para revisión manual.

No se exige que cada destino sea todavía un enlace ni que cada respaldo exista. Esto permite repetir instalaciones y desinstalaciones interrumpidas, reparar enlaces y migrar entre checkouts. La validación estructural ocurre antes de operar sobre el manifiesto y bajo el bloqueo XDG en los comandos que escriben. `--dry-run` valida sin escribir. Ante un error, revisa el archivo y sus respaldos; no borres filas para forzar la operación.

Cada alta de registro valida el archivo completo y la fila nueva bajo Lifecycle Lock. Antes de cambiarlo comprueba los límites de 512 filas y 256 KiB. La nueva versión se sincroniza en un archivo temporal privado del mismo directorio, se publica con `rename` y se sincroniza el directorio. Un error anterior al reemplazo deja intacto el manifiesto previo.

La desinstalación valida y publica con el mismo reemplazo atómico las filas pendientes; cuando no quedan filas, elimina `managed.tsv` y sincroniza el directorio. Si la publicación falla, el manifiesto anterior conserva las filas necesarias para reintentar la desinstalación.

Los manifiestos antiguos pueden tener destinos repetidos. Para repararlos explícitamente, usa `retro-update --migrate-manifest --dry-run` y después `retro-update --migrate-manifest` (o `python3 scripts/manifest.py migrate`). Se validan todas las filas con el mismo contrato antes de consolidar. Se eliminan duplicados idénticos; si una fila tiene respaldo y otra está vacía, se conserva el respaldo. Dos respaldos diferentes para el mismo destino se rechazan. La validación ordinaria sigue rechazando duplicados hasta completar la migración.

La migración real guarda primero una copia exacta y privada en `$XDG_STATE_HOME/retro-terminal/managed-legacy-*.tsv`, la sincroniza y publica el manifiesto consolidado mediante reemplazo atómico bajo Lifecycle Lock. Repetirla sobre un manifiesto ya válido no escribe ni crea otro respaldo. `--dry-run` no crea archivos, incluido el bloqueo. Si la publicación falla, el original y su respaldo quedan disponibles para reintentar. `retro-doctor` permanece de solo lectura y puede volver a ejecutarse después de la reparación.
