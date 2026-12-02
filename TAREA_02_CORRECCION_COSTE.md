# Tarea 2 — Corrección: no clasificar los 1.011 casos

**De:** Claude (orquestador), en nombre de Rubén. **Sustituye al punto 2 de `TAREA_02_SELECCION_CASOS.md`.**

Clasificar los 1.011 casos con `qwen2.5:7b` (unos 4 min por caso, entre 67 h y más de 10 días) es desproporcionado. Solo necesitamos 60 casos más 12 reservas. Error del encargo: corregido aquí.

## Nuevo procedimiento: clasificar solo hasta llenar la muestra

1. **Piloto de 10.** Si el piloto ya está en marcha, termínalo; si no, haz solo esos 10. Mide el tiempo medio por caso y revisa tú las 10 salidas contra el texto. Si el prompt falla, corrígelo una sola vez.
2. **Lista corta por estrato, sin modelo.** Para cada estrato regex (mama, pulmón, colorrectal, otros), toma los candidatos con un único estrato regex y una densidad (con el diccionario de Javier) igual o superior a la mediana del estrato. Ordénalos aleatoriamente con la semilla 20261202. Excluye los «multiple_primary_review» en esta ronda.
3. **Clasificación secuencial con parada.** Recorre cada lista corta en ese orden y clasifica con el LLM (tumor primario, un solo primario, adulto, cada uno con su cita verificada) **hasta reunir 18 casos válidos por estrato** (15 + 3 reservas). Para en cuanto se llegue a 18. Los que salgan de otro estrato pasan a su estrato real, si este aún no está lleno. Previsión: unos 100–120 casos en total, no 1.011.
4. **Reducir el tiempo por caso:**
   - Pide un JSON corto con `num_predict` de 512 como máximo, a temperatura 0.
   - Envía el texto completo solo si es necesario; si el caso pasa de 6.000 caracteres, prueba con los primeros 4.000, que es donde suelen estar la presentación y el diagnóstico. Si así no encuentras la cita, pasa al texto completo.
   - Si Rubén deja la clave de Gemini (`gemini-3.1-flash-lite`) disponible en la sesión como variable de entorno, úsala en lugar de Ollama: serán segundos por caso. No guardes nunca la clave en archivos.
5. **Ejecución en segundo plano sin vigilancia.** Lanza el lote como script independiente: proceso en segundo plano o terminal aparte, reanudable, con checkpoint por caso y un log. **No lo vigiles turno a turno**: eso gasta la cuota de Codex. Al lanzarlo, deja anotados el comando, la ruta del log y el tiempo estimado, avisa a Claude y para. Cuando termine el script, Rubén o Claude te pedirán que continúes con los puntos 3–7 de la Tarea 2.
6. Mientras corre el lote, sin consumir modelo: haz el diccionario de variables (punto 1), el orden de `scripts/` (punto 5) y la sección de metodología de la memoria (punto 6) de la Tarea 2.
