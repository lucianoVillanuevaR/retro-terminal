# Versionado y publicación

`VERSION` es la fuente de verdad del programa; `retro-info` la lee mediante el enlace XDG. No se cambia a 1.0.0 en esta fase. El badge remite a ese archivo para evitar otra versión numérica mantenida a mano. Las menciones históricas de documentación y CHANGELOG no son otra fuente de versión.

## Política

Se adopta SemVer para la primera línea estable: `MAJOR.MINOR.PATCH`. El tag es `v` seguido exactamente del contenido de VERSION.

- `1.0.0-rc.1`, `1.0.0-rc.2`, etc.: candidatos, publicados como **prerelease**, sin marca Latest. No garantizan la estabilidad de 1.0.0; cada cambio requiere nuevo número RC y nuevas pruebas.
- `1.0.0`: primera estable, tras completar y revisar su checklist. La palabra estable describe los contratos y plataformas declarados, no todas las combinaciones de escritorio Linux.
- PATCH: correcciones compatibles. MINOR: capacidades compatibles y voluntarias. MAJOR: cambios incompatibles en CLI, instalación, datos o contratos públicos; requieren notas y migración explícita.
- 0.x son versiones previas a la estabilidad; se conserva la compatibilidad histórica documentada, sin convertirlas retroactivamente en 1.0.
- No se mueven ni reutilizan tags publicados. Una corrección de un artefacto requiere nueva versión. El generador admite X.Y.Z y X.Y.Z-rc.N; otros calificadores deben revisarse antes de ampliar la política.

La versión del [esquema de preferencias](config-schema.md), los formatos portable/Workspace y el manifiesto son contratos independientes. Un cambio de VERSION no cambia automáticamente sus números. Un formato incompatible requiere revisión, validadores y migración; el esquema no se deriva del major del programa.

## main, tags y archivos fuente

`retro-update` sigue **origin/main**, no GitHub Releases. Conserva su contrato: clon limpio en `main`, fast-forward, snapshot previo y reaplicación `--config-only`, sin paquetes ni chsh. No se cambia este mecanismo en preparación de la release.

Para una versión fija, un usuario puede clonar y seleccionar un tag existente revisado. Eso deja HEAD separado: `retro-update --apply` lo rechaza. Volver a `main` implica aceptar el canal de desarrollo; revisar antes los cambios y crear `retro-backup`. No se promete un actualizador de releases ni migraciones arbitrarias hacia atrás.

El tarball es una copia de fuentes versionadas sin `.git`, paquetes de terceros o fuentes tipográficas. Se puede extraer en una ruta permanente, verificar SHA-256 e instalar desde allí; la actualización mediante Git no está disponible. Para una migración posterior a otro checkout, revisar la guía de estado y probarla en XDG temporal. Los enlaces instalados dependen de conservar el directorio original. Los checksums detectan corrupción, pero por sí solos no acreditan identidad del publicador.

## Workflow preparado, sin publicación durante esta fase

`.github/workflows/release.yml` solo admite `workflow_dispatch` desde `main`; ni pushes, ni pull requests, ni tags lo publican automáticamente. Requiere un tag **ya existente**, igual a VERSION, cuyo commit pertenezca a la historia de `origin/main`.

1. Valida tag y VERSION; resuelve un SHA fijo.
2. Reutiliza todos los jobs de `tests.yml` en Debian 13 y Arch sobre ese SHA. No toma un check antiguo de otro commit como autorización.
3. Solo si ambos pasan, `scripts/release.py` crea `retro-terminal-VERSION.tar.gz` con `git archive HEAD`, SHA256SUMS y notas de la sección exacta de VERSION en CHANGELOG. Faltas de notas o destinos ya existentes provocan error. Solo se archivan archivos tracked; no se copian HOME, XDG, el working tree ni dependencias descargadas.
4. `publish=false` es el valor inicial: guarda artefactos de Actions durante 14 días, sin crear release ni tag.
5. Una publicación futura requiere `publish=true`, la confirmación exacta `publish vVERSION` y el job del entorno `release`. Revalida que el tag siga apuntando al SHA probado, verifica el checksum y usa `gh release create --verify-tag`. El job es el único con `contents: write`; los demás tienen solo lectura. RC usa `--prerelease`; una versión final usa `--latest`.

Antes de usar publicación, un administrador debe configurar el entorno GitHub **release** con revisores obligatorios y restricciones de despliegue apropiadas, y proteger `main` y los tags `v*`. La declaración YAML del entorno **no configura por sí sola esos revisores**. Es un requisito pendiente del checklist; esta fase no modifica ajustes remotos del repositorio.

No sobrescribe releases existentes ni sube artefactos con `--clobber`; ante una ejecución fallida revisar el borrador/estado remoto antes de reintentar. La concurrencia se limita por tag y no cancela una publicación en marcha. No se usa un PAT, secretos heredados, `pull_request_target` ni scripts remotos. Las acciones se fijan por SHA; su actualización requiere revisión.

La ruta real de publicación y las protecciones del entorno no se han ejecutado aquí: requieren una fase independiente y autorización. Las pruebas locales/CI verifican reglas de versión, notas, reproducibilidad, checksums y exclusión de archivos personales sin crear tags.

Referencias del workflow: [reutilización de workflows](https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows) y [gh release create](https://cli.github.com/manual/gh_release_create).
