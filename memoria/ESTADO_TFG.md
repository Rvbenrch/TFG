# Estado vigente del TFG
**Actualizado: 3 de diciembre de 2026**

## Objetivo
Generar y evaluar documentos clínicos sintéticos oncológicos en español a partir de CANTEMIST; comparar modelos comerciales/locales y zero-shot, few-shot y RAG si son útiles. Centro: fidelidad clínica. Entregables: corpus trazable, pipeline Python reproducible y evaluación comparativa. PWA aparcada.

## Decisiones
- Fuente principal CANTEMIST; tumores: mama, pulmón, colorrectal y otros; adultos.
- Perfilador v0.5.42r6b22 congelado; Claude acepta bloquearlo por versión ausente. TAREA 05 lo sustituye por extractor atómico extractor_hechos_v1, sin iterar el perfilador.
- Muestra prevista: 60 casos (15 por estrato), 10 desarrollo/50 test; no ajustar con test.
- T1 informe genérico primero; T2 nota de consulta y T3 anatomía patológica/radiología después.
- Agentes/LLM no sustituyen revisión experta. D013 y `REORIENTACION_TFG_2026-12-02.md` sustituyen los planes previos en conflicto.

## Material y estado
- CANTEMIST contiene 1.301 documentos únicos; la copia del corpus y todo el material derivado a nivel de caso permanecen locales y no se publican en GitHub.
- El inventario determinista previo encontró 1.011 candidatos con menciones de edad y proxies regex de tumores; estos son candidatos, no etiquetas clínicas confirmadas.
- La selección estratificada principal procesó 156 casos. El checkpoint contiene 54 aceptados únicos al incluir un caso aceptado que se transfirió desde un intento anterior; la ejecución principal registró 53 aceptaciones nuevas.
- Claude verificó esos 54: 44 OK, 7 excluidos y 3 reestratificados. Tras la revisión: pulmón 17, otros 15, mama 11 y colorrectal 4 válidos.
- El prefiltro v2 puede citar correctamente el órgano y asignar una categoría distinta; se añadió `scripts/discovery/check_primary_consistency.py` como control determinista posterior. El prompt permanece congelado.
- PID 876 terminado: manifiesto finished, 18 aceptados brutos por estrato objetivo. TAREA 04 autoriza reanudar el mismo checkpoint hasta 26 y después intentar local dev en una cadena con avisos automáticos.
- `REVISION_MUESTRA72.csv`, `VERIFICACION_CLAUDE_MUESTRA54.csv`, textos fuente, checkpoints y resultados caso por caso son locales. No se suben al repositorio público.

## Recursos pendientes
- Gemini dev terminado: 10/10 según aviso automático y confirmación de Claude. TAREA 04: local bloqueable por versión: script actual v0.5.46r6b35, no localizado v0.5.42r6b22; la cadena exige coincidencia exacta antes de ejecutar.
- TAREA 05: extractor 9/10, smoke T1 6/6. TAREA 06 terminó T2/T3 (12) y evaluación automática; juez omitido por falta de otra familia. TAREA 07 autoriza cuatro descargas oficiales, Gemini paralelo, calibración preliminar y contraste en cinco dev; memoria gráfica declarada 512 MiB, sin NVIDIA.
- TAREA 07 G0 Gemini 2.5 Flash funciona con clave de usuario (no persistida). Etiquetas llamadas HUMANAS son de Claude según su procedencia; locales por contener datos individuales. Pendiente revisión de Rubén/experto.
- Plan: `PLAN_ACCION_TFG.md` v2.0. Estimación: 296 h total, 268 h restantes; cálculo provisional, no registro horario.

- Protocolo vigente: cada proceso en segundo plano escribe su aviso final con try/finally. Vigilante de PID 876 terminó y escribió aviso. Pasos 4–5 de TAREA 03 cancelados por Claude; las salidas de los extractores se compararán con sus fichas de referencia. Esperar tras el aviso de lanzamiento.

- TAREA 08 lanzada PID 7832: espera propia a TAREA 07 local (local.done/PID), calibración v2 de Claude, más modelos y contraste. Solo cinco archivos autorizados publicados; avisos por archivo, sin supervisión ni app Claude. Siguiente: esperar instrucciones.
- Diagnóstico GPU: dispositivo NVIDIA PCI 1F9D corresponde a GTX 1650; controlador básico Microsoft con código 10. NVIDIA VRAM desconocida; 512 MiB eran de AMD integrada. Ollama 0.40.19 usa CPU; probable driver NVIDIA no operativo. Sin instalar/reiniciar; pendiente confirmación de Claude.
