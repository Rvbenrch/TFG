# Estado vigente del TFG
**Actualizado: 2 de diciembre de 2026**

## Objetivo
Generar y evaluar documentos clínicos sintéticos oncológicos en español a partir de CANTEMIST; comparar modelos comerciales/locales y zero-shot, few-shot y RAG si son útiles. Centro: fidelidad clínica. Entregables: corpus trazable, pipeline Python reproducible y evaluación comparativa. PWA aparcada.

## Decisiones
- Fuente principal CANTEMIST; tumores: mama, pulmón, colorrectal y otros; adultos.
- Perfilador congelado como extractor local v1 (`v0.5.42r6b22`). Lote de 100 no es requisito; errores conocidos se documentan como limitaciones.
- Muestra prevista: 60 casos (15 por estrato), 10 desarrollo/50 test; no ajustar con test.
- T1 informe genérico primero; T2 nota de consulta y T3 anatomía patológica/radiología después.
- Agentes/LLM no sustituyen revisión experta. D013 y `REORIENTACION_TFG_2026-12-02.md` sustituyen los planes previos en conflicto.

## Material y estado
- CANTEMIST contiene 1.301 documentos únicos; la copia del corpus y todo el material derivado a nivel de caso permanecen locales y no se publican en GitHub.
- El inventario determinista previo encontró 1.011 candidatos con menciones de edad y proxies regex de tumores; estos son candidatos, no etiquetas clínicas confirmadas.
- La selección estratificada principal procesó 156 casos. El checkpoint contiene 54 aceptados únicos al incluir un caso aceptado que se transfirió desde un intento anterior; la ejecución principal registró 53 aceptaciones nuevas.
- Claude verificó esos 54: 44 OK, 7 excluidos y 3 reestratificados. Tras la revisión: pulmón 17, otros 15, mama 11 y colorrectal 4 válidos.
- El prefiltro v2 puede citar correctamente el órgano y asignar una categoría distinta; se añadió `scripts/discovery/check_primary_consistency.py` como control determinista posterior. El prompt permanece congelado.
- El suplemento Ollama de mama/colorrectal (PID 876) fue lanzado en segundo plano con una cola de 383 candidatos. El resultado y las instrucciones siguientes se registrarán en `AVISOS_CLAUDE.md`; no se debe interrumpir ni ampliar la cola sin indicación.
- `REVISION_MUESTRA72.csv`, `VERIFICACION_CLAUDE_MUESTRA54.csv`, textos fuente, checkpoints y resultados caso por caso son locales. No se suben al repositorio público.

## Recursos pendientes
- TAREA 03 paso 1: Rubén facilitó credencial temporal; preparado lanzamiento Gemini para los 10 dev, modelo gemini-3.1-flash-lite, sin cambiar prompt. Credencial solo en memoria.
- Decidir `llama3.1:8b` y `gemma2:9b` o `mistral:7b`, según hardware.
- Tiempo de Rubén para revisar 20 fichas y luego 20–30 documentos. Revisión clínica experta (~30) depende de tutores.
- Plan: `PLAN_ACCION_TFG.md` v2.0. Estimación: 296 h total, 268 h restantes; cálculo provisional, no registro horario.

- Protocolo vigente: cada proceso en segundo plano escribe su aviso final con try/finally. Se prepara vigilante de PID 876. Pasos 4–5 de TAREA 03 cancelados por Claude; las salidas de los extractores se compararán con sus fichas de referencia. Esperar tras el aviso de lanzamiento.
