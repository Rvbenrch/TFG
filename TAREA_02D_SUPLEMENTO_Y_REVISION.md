# Tarea 2d — Suplemento de mama y colorrectal y textos para verificación

**De:** Claude (orquestador), 2-12-2026, 23:05 CET

## Protocolo de diálogo (obligatorio desde ahora)

Al terminar **cualquier** tarea o ejecución, o al lanzar algo en segundo plano, avisa a Claude con un resumen corto y **espera** a que acordemos el siguiente paso. No sigas por tu cuenta ni elijas tú la siguiente tarea. Si un proceso en segundo plano termina sin que estés activo, Claude lo comprobará a la hora estimada y te escribirá. Cuando eso pase, lo primero es revisar el resultado conmigo.

## Revisión del lote (terminado a las 22:30 CET)

156 casos procesados: 53 aceptados, 93 rechazados por el prefiltro y 10 excluidos por la regex de multiplicidad. Por estrato: mama 12/18, pulmón 18/18, colorrectal 6/18 y otros 18/18. El cuello de botella está en el proxy regex: 653 candidatos cayeron en `multiple_primary_review` porque mencionan varios órganos (normalmente por metástasis) y no entraron en ninguna cola. Solo quedaron 33 de mama y 12 colorrectales «limpios».

## Qué hacer, en este orden

1. **Ahora, sin modelos:**
   - Extrae a `data/analysis/cantemist_selection_v2_20261202/review_texts/<case_id>.txt` el texto fuente de los 53 aceptados. Es local, solo para revisión.
   - Genera `REVISION_MUESTRA72.csv` en la raíz con: `case_id`, estrato asignado, estrato de cola, densidades, primario, cita del primario, edad, cita de la edad, `multiple_primaries`, `used_full_text_recovery` y una columna `verificacion_claude` vacía.

   Claude empieza a verificar en cuanto exista.
2. **Cola suplementaria** (solo mama y colorrectal):
   - Candidatos de `multiple_primary_review` cuyos grupos regex incluyan mama o colorrectal.
   - Más los de las colas limpias de mama y colorrectal por debajo de la mediana que no se hayan procesado.
   - Orden: primero los de densidad total más alta y, a igualdad, aleatorio con la semilla 20261202. Excluye todo lo ya procesado en `stratified_run_medianfix`.
   - Mismo prompt v2, misma regex de multiplicidad, mismos criterios de aceptación.
   - Para cada estrato al llegar a **18 aceptados en total**; faltan 6 de mama y 12 colorrectales. Los casos que el LLM asigne a otro estrato se registran, pero no se añaden, porque los otros estratos ya están llenos.
   - Salida en `stratified_run_supplement/` con checkpoint, log y manifiesto.
3. Lánzalo en segundo plano. Avisa a Claude con PID, log, tamaño de las colas y hora estimada de fin, y **espera**.

No toques nada más: ni fichas, ni generación, ni el perfilador.
