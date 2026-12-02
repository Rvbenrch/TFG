# Plan de acción del TFG

**Versión 2.0 — 2 de diciembre de 2026**
**Estado:** reorientado a generación y evaluación de documentos clínicos sintéticos oncológicos. Esta versión sustituye los planes anteriores cuando haya conflicto. La aplicación PWA y la mejora sistemática del perfilador quedan fuera del objetivo vigente.

## 1. Objetivo

Partir de casos clínicos oncológicos publicados de CANTEMIST, estructurar los hechos que contienen y usar modelos de lenguaje para generar documentos clínicos sintéticos en español. Comparar modelos comerciales y locales y estrategias zero-shot, few-shot y RAG si resultan útiles. Evaluar principalmente la fidelidad al caso: hechos conservados u omitidos, contradicciones y afirmaciones no respaldadas. El producto académico será un corpus multioncológico trazable, un pipeline reproducible y una evaluación comparativa; no una aplicación móvil.

## 2. Alcance y reglas vigentes

- **Fuente principal:** los 1.301 casos únicos de CANTEMIST; casos publicados/curados aceptados según la aclaración del director. Los case reports adicionales de PubMed son opcionales.
- **Idioma:** fuentes y generaciones en español.
- **Tumores:** estratos de mama, pulmón, colorrectal y otros. Adultos. La edad textual detectada se trata como candidata hasta que se revise.
- **Perfilador:** congelar `v0.5.42r6b22` como extractor local v1. Solo corregir bloqueos del experimento. El lote exploratorio de 100 casos se conserva, no es requisito y sus errores conocidos se describen como limitaciones.
- **Aplicación:** PWA aparcada. Se entregará pipeline Python por CLI o notebooks.
- **Trazabilidad:** conservar IDs, hash de fuente, versión de extractor/modelo, prompt y hash, parámetros, fecha, duración y errores. No completar datos ausentes ni mezclar primarios.
- **Revisión:** Rubén revisará manualmente fichas y documentos según la muestra indicada. La revisión de agentes/LLM no se llamará revisión experta. Solicitar a tutores la revisión clínica de una muestra.
- **Separación:** 10 casos de desarrollo y 50 de test; el test no se usa para ajustar prompts ni rúbricas.
- **Iteraciones:** máximo tres ajustes de prompt por estrategia con desarrollo; congelar antes de medir test.

## 3. Fases, productos y criterios de avance

| Fase | Trabajo | Entregables | Criterio para avanzar |
|---|---|---|---|
| **0. Material reutilizable previo — completada parcialmente** | Inventario CANTEMIST, cribado de marcadores y edad, código y perfiles exploratorios previos. | ZIP/versiones identificados; CSV de marcadores (1.299/1.301; 1.139 positivos automáticos); inventario de edad (1.011 candidatos). | Los artefactos se preservan y sus límites se explicitan; no se confunden con validación ni con el objetivo final. |
| **1. Densidad y caracterización — en preparación** | Contar por caso variables generales y específicas de tumor con diccionario/regex; incorporar el cribado de marcadores; resumir densidad y distribución por estrato. Etiquetar tumor primario con anotaciones CIE-O si son informativas y revisar asignaciones dudosas. | Inventario por caso con evidencia/localizadores; tabla y figura por tumor; lista de variables versionada; muestra estratificada candidata. | El diccionario queda cotejado con la lista de Javier; los estratos tumorales y la elegibilidad adulta se auditan; se documenta cobertura y error del método descriptivo. |
| **2. Selección y fichas de hechos** | Seleccionar 60 casos: 15 por estrato, densidad media-alta, evitar múltiples primarios en la primera ronda. Particionar 10 desarrollo/50 test. Comparar una sola vez extractor local v1 y modelo comercial en los 10 de desarrollo con mismo esquema/prompt; elegir uno para los 60. | Manifiesto de selección con semilla; fichas `reviewed-facts-v1` con ID, campo, valor, estado, cita y offsets; registro de revisión. | Rubén revisa las 10 fichas de desarrollo y 10 de test; discrepancias y datos no disponibles están etiquetados. No se itera el extractor fuera de la comparación prevista. |
| **3. Generación controlada** | Empezar por T1, informe clínico genérico. Después T2, nota de consulta, y T3, anatomía patológica o radiología según datos presentes. Usar plantillas provisionales hasta que Javier facilite ejemplos. Comparar 2 modelos comerciales y 2–3 locales; zero-shot, few-shot (2–3 ejemplos de desarrollo) y RAG si es viable. | Plantillas versionadas; prompts congelables; smoke test reproducible (2 casos de desarrollo × modelos × estrategias × T1); JSONL con salida, metadatos, duración y errores. | La ejecución es reproducible, todos reciben las mismas fichas/plantillas/parámetros y las afirmaciones pueden cotejarse con hechos de entrada. Tras máximo 3 iteraciones por estrategia, congelar prompts antes del test. |
| **4. Evaluación** | Calcular cobertura/recall de hechos; clasificar afirmaciones como respaldadas, contradichas o no respaldadas; evaluar estructura, conservación de valores, legibilidad y estilo. Usar LLM juez de otra familia, rúbrica fija y calibración humana. Hacer revisión experta si los tutores la facilitan. | Rúbrica, informes por caso/configuración, acuerdo juez–humano (porcentaje y kappa), análisis de errores e intervalos de confianza. | Revisar manualmente 20–30 documentos para calibrar juez; si acuerdo bajo, ajustar rúbrica solo con calibración. Solicitar revisión experta de ~30 documentos; declarar explícitamente si no se obtiene. |
| **5. Corpus final y reproducibilidad** | Elegir la mejor o dos mejores configuraciones y generar T1–T3 en un conjunto mayor, meta orientativa 200–300 casos según tiempo/coste. Registrar licencia, hash, procedencia, modelo, estrategia, prompt y métricas. | Corpus sintético con metadatos; pipeline CLI/notebooks; datasheet de fuente, licencia, límites y uso previsto. | Reutilización y redistribución comprobadas; cada documento tiene trazabilidad y métricas; no se presenta para uso clínico. |
| **6. Memoria y entrega** | Redactar estado del arte, metodología, resultados, limitaciones, discusión y conclusiones en LaTeX; reproducir tablas/figuras; preparar defensa. | Memoria completa, anexos/código permitido, presentación y guía de reproducción. | Cifras reproducibles desde artefactos; conclusiones ajustadas a datos; revisión final de tutoría y normativa universitaria. |

### Tipos de documento

- **T1 — informe clínico genérico:** antecedentes pertinentes, motivo, pruebas, diagnóstico, tratamiento y evolución según hechos disponibles.
- **T2 — nota de consulta:** una cita concreta, con fecha/episodio y plan solo cuando consten.
- **T3 — anatomía patológica**; usar radiología cuando el caso no ofrezca material anatomopatológico adecuado.

T1 es prioritario. No fabricar secciones clínicas ni valores para rellenar plantillas.

### Comparación de modelos y estrategias

- Comerciales: Gemini y un segundo proveedor disponible (OpenAI, Anthropic o Mistral), condicionado a cuentas/cuotas/condiciones de uso.
- Locales por Ollama: `qwen2.5:7b` ya probado; añadir `llama3.1:8b` y `gemma2:9b` o `mistral:7b` solo si el equipo los soporta.
- Mantener temperatura 0 y los mismos casos, fichas, plantillas y parámetros dentro de cada comparación. Registrar versiones exactas, duración y coste. No guardar claves en el repositorio.
- RAG se incluye solo si hay una recuperación definida y evaluable; no se presupone que mejore resultados.

## 4. Estimación de dedicación

Estimación de planificación sobre las **296 horas totales** del TFG. Las horas de trabajo previo son equivalencia aproximada de artefactos reutilizables, no un registro horario. El total restante se recalcula al cerrar cada fase.

| Fase | Estimación total | Reutilizable/completado estimado | Restante estimado |
|---|---:|---:|---:|
| 0. Material previo | 20 h | 20 h | 0 h |
| 1. Densidad y caracterización | 34 h | 4 h | 30 h |
| 2. Selección y fichas | 42 h | 0 h | 42 h |
| 3. Generación | 64 h | 0 h | 64 h |
| 4. Evaluación | 68 h | 0 h | 68 h |
| 5. Corpus final | 32 h | 0 h | 32 h |
| 6. Memoria y entrega | 36 h | 4 h | 32 h |
| **Total** | **296 h** | **28 h** | **268 h** |

Estas cifras son una previsión de trabajo y deben revisarse tras la fase 1 y el smoke test. La revisión experta, la disponibilidad de APIs y el coste/tiempo local pueden reducir el tamaño final del corpus; no se compensarán con resultados no verificados.

## 5. Artefactos de preparación de densidad

Se ha preparado `scripts/discovery/select_cantemist_cases_density.py`. No llama a modelos ni a servicios. Lee:

1. `data/discovery/spanish_cantemist/cantemist.zip`: texto por caso y ruta; SHA-256 por documento.
2. `data/analysis/cantemist_marker_screen_result.csv`: selección automática `marker_information=True`.
3. `data/analysis/age_screening_cantemist_20261202/explicit_age_inventory.csv`: candidatos con una mención explícita compatible con edad adulta, todavía sin confirmación humana.

El inventario aplica proxies regex a edad/sexo, diagnóstico, histología, estadio/TNM, biomarcadores, pruebas/imagen, anatomía patológica, tratamiento, cronología, evolución y desenlace. Selección semilla fija 20261202: 15 por estrato, en o por encima de la mediana de densidad proxy, con partición 10 desarrollo/50 test. Los grupos tumorales por texto son solo candidatos y precisan auditoría de primario; CIE-O en CANTEMIST describe morfología y no basta por sí solo para asignar el sitio primario.

Ejecución descriptiva inicial (sin modelos): de los 1.139 positivos automáticos, 1.011 intersectan candidatos de edad adulta explícita única; se generaron inventario y muestra preliminar en `data/analysis/cantemist_density_selection_20261202/`. Los grupos heurísticos observados fueron pulmón 364, otros 195, múltiples grupos 212, mama 110, colorrectal 88 y no clasificados 42. Esos conteos muestran por qué las etiquetas no deben aceptarse sin revisión: menciones secundarias/metastásicas pueden contaminar el estrato. La muestra de 60 se considera borrador técnico, no selección académica aprobada.

La lista completa de variables que Javier envió el 16/11 no se encontró en los archivos inspeccionados; hasta cotejarla, el diccionario del script es provisional. No se han generado documentos con la muestra ni se han ejecutado modelos en esta fase.

## 6. Siguientes pasos

1. Sustituir/validar el diccionario provisional con la lista exacta de Javier.
2. Corregir asignación de tumor primario: usar anotaciones cuando permitan hacerlo y auditar los candidatos ambiguos; volver a producir estratos y selección.
3. Revisar la selección de 60 y confirmar reparto 10 desarrollo/50 test antes de crear fichas experimentales.
4. Preparar fichas con extractor local v1 y comparación comercial únicamente en los 10 casos de desarrollo; revisión manual según protocolo.
5. Hacer smoke test T1 y no escalar mientras haya fallos de trazabilidad o fidelidad.
6. Documentar metodología/resultados en paralelo y solicitar a tutores ejemplos de plantillas y disponibilidad de revisión experta cuando Rubén decida enviar el borrador.

## 7. Registro y documentos relacionados

- Decisiones vigentes: `DECISIONES_PROYECTO.md` (D013).
- Fuente de autoridad de la reorientación: `REORIENTACION_TFG_2026-12-02.md`.
- Estado resumido: `memoria/ESTADO_TFG.md`.
- Historial académico: `memoria/BITACORA.md`.
- LaTeX: `memoria/main.tex`.
- Borrador a tutores: `BORRADOR_MENSAJE_TUTORES.md` (contexto solamente; no enviado).
