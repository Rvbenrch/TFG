# Calibración preliminar del juez

`calibrar_juez.py` compara las etiquetas del juez con anotaciones de referencia y calcula kappa, acuerdo y detección por palabras clave de errores señalados.

Las anotaciones actuales fueron redactadas por Claude, un LLM, según la descripción del archivo de errores. Los nombres heredados `HUMANAS` y las opciones `--human-coverage`/`--human-errors` no acreditan revisión humana o clínica experta. Los resultados deben describirse como comparación preliminar contra anotaciones de Claude hasta que Rubén o un experto las revise.

Los CSV de etiquetas y JSON de errores contienen información individual de casos y permanecen locales, excluidos de Git. El CSV usa separador `;` y columnas `case_id`, `strategy`, `doc_type`, `fact_id`, `critico`, `etiqueta_humano`, `nota`. El JSON agrupa errores y palabras clave por documento. No se incluyen ejemplos clínicos en el repositorio público.

La detección de errores por palabras clave es aproximada; no demuestra corrección clínica. El lanzador exige los 195 pares de cobertura sin faltantes antes de seleccionar un juez para evaluación cruzada.
