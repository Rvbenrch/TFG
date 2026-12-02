# Instrucciones persistentes del proyecto TFG

## Memoria entre peticiones

- Al cerrar **cada petición del usuario relacionada con el TFG**, añade una entrada breve a `memoria/contexto_tfg.jsonl`. Registra qué pidió, qué se hizo o respondió, decisiones y supuestos, archivos/evidencias pertinentes y próximos pasos. Si no hubo cambios materiales, registra igualmente la consulta y la respuesta/conclusión.
- Actualiza `memoria/ESTADO_TFG.md` cuando cambie el estado vigente, una decisión, un bloqueo o el siguiente paso. Mantén ese archivo como resumen legible y actual; no vuelques en él el historial completo.
- Si el usuario pide recuperar contexto, revisar dónde se dejó el trabajo o continuar algo anterior, consulta primero `memoria/ESTADO_TFG.md` y las últimas entradas de `memoria/contexto_tfg.jsonl`; contrasta después los detalles operativos con los archivos y registros citados.
- No guardes claves API, credenciales, datos personales innecesarios ni textos clínicos completos en la memoria. Prefiere rutas de archivo, identificadores, conteos confirmados y resúmenes.
- El registro JSONL contiene vectores **estructurados de información**, no embeddings matemáticos. No describas búsqueda semántica por embeddings salvo que se implemente realmente.
- La bitácora `memoria/BITACORA.md` sigue siendo el registro académico de cambios relevantes; actualízala cuando la petición afecte al procedimiento, metodología o resultados del TFG. La memoria contextual complementa esa bitácora y también recoge interacciones de planificación y estado.

## Sincronización con GitHub

- Repositorio compartido del proyecto: `https://github.com/Rvbenrch/TFG`, rama `main`.
- Después de cada modificación relevante del TFG, prepara un commit y súbelo a `main` para mantener el espacio compartido con Claude actualizado. Revisa antes el diff y verifica que el commit contiene solo archivos apropiados para un repositorio público.
- Después de cada ejecución, al terminar una tarea o al lanzar un proceso, añade una línea breve a `AVISOS_CLAUDE.md`; luego detente y espera las pautas de Claude antes de elegir o iniciar el siguiente trabajo.
- No publiques el ZIP CANTEMIST, textos fuente, citas clínicas, identificadores de casos asociados a decisiones clínicas, perfiles por caso, CSV/JSONL/HTML de resultados individuales, logs con contenido clínico, claves API, credenciales ni datos personales. Mantén estos artefactos en `data/` o en rutas locales excluidas por `.gitignore`.
- Sube código, documentación metodológica sin datos de caso y resúmenes agregados que no permitan reconstruir registros individuales. Usa `git status` y `git diff --cached` para revisar cada conjunto antes de confirmar y publicar.
