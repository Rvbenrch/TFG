# Reorientación del TFG — instrucciones para Codex

**Fecha:** 2 de diciembre de 2026
**Autor:** Rubén (redactado con Claude como revisor externo)
**Prioridad:** este documento sustituye a cualquier plan anterior en caso de conflicto. Léelo entero antes de actuar.

## 0. Por qué reorientamos

El objetivo del TFG, según el anteproyecto firmado y la aclaración del tutor José Manuel, es **generar y evaluar documentación clínica sintética oncológica con LLMs**: comparar modelos comerciales (API) y locales (Ollama/Hugging Face) con zero-shot, few-shot y RAG, medir sobre todo la **fidelidad clínica** (omisiones, contradicciones, información inventada) y entregar un **corpus multioncológico** con su pipeline y su evaluación.

Desde el 23/11 la mayor parte del esfuerzo se ha ido al perfilador Ollama (unas 60 versiones y más de 3.600 tests) y al plan de una app PWA. El perfilador es un paso intermedio. El tutor dice expresamente que la extracción, el NER y técnicas similares pueden usarse, pero no son el objetivo. A partir de ahora el trabajo se centra en generación y evaluación.

## 1. Pautas vigentes (fuente de verdad)

- **José Manuel (tutor):** la fuente son casos clínicos oncológicos publicados. El corpus es el conjunto de documentos sintéticos con estructura, contenido y estilo de una historia clínica hospitalaria. Partes del trabajo: (1) recopilar casos de distintos tumores y estructurar su información; (2) probar LLM comerciales grandes y locales pequeños con zero-shot, few-shot y RAG si es útil; (3) evaluar la conservación de la información clínica con métricas automáticas, LLM como evaluadores y revisión experta de una muestra. No hay anonimización. Resultado: corpus multioncológico, pipeline y evaluación comparativa.
- **Javier (cotutor):** partir de CANTEMIST. Interesan sobre todo los marcadores y la lista de variables que envió el 16/11 (generales, más las de mama, pulmón, colorrectal y próstata). Población adulta. Instrucción del 20/11: mirar qué información tienen los 1.139 casos y con qué densidad; después probar con un subconjunto pequeño, primero documentos «genéricos» y luego el informe de una cita concreta, de anatomía patológica o de radiología. Él pasará más adelante ejemplos de estructura.

## 2. Decisiones que hay que registrar ya (añadir D013 en `DECISIONES_PROYECTO.md`)

1. **Fuente principal:** CANTEMIST (casos clínicos oncológicos publicados y curados, en español). La aclaración de José hace aceptables los casos clínicos publicados; D006 queda superada en ese punto. Los *case reports* de PubMed solo serán una ampliación opcional.
2. **Idioma:** español para fuentes y documentos generados. D001 (inglés) queda superada.
3. **Multioncológico:** se deja de exigir «un único cáncer» (D003). Muestra estratificada: mama, pulmón, colorrectal y «otros».
4. **Perfilador congelado:** se fija la versión actual (`v0.5.42r6b22`) como «extractor local v1». No se crean más versiones salvo para un fallo que bloquee el experimento. El lote de 100 casos queda cancelado como requisito. Sus errores conocidos se documentan como limitación en la memoria.
5. **App PWA aparcada:** queda fuera del alcance del TFG. El entregable es un pipeline reproducible en Python (CLI o notebooks). Si sobra tiempo al final, como mucho se hará una demo mínima.
6. **Revisión experta:** se pedirá a los tutores. Las auditorías hechas por agentes LLM no se presentarán nunca como revisión experta ni como «independientes».

## 3. Diseño del experimento

### 3.1 Selección de casos (fase 2)

- Universo: los 1.139 casos con `marker_information=True` del cribado Gemini, filtrados a adultos con edad explícita. Ya existe el cribado de edad del 2/12 (1.011 candidatos).
- **Densidad:** calcular por caso cuántas variables de la lista de Javier aparecen (generales + específicas del tumor), con un método barato y reproducible: diccionario y regex sobre el texto, más los marcadores ya cribados. Así se responde a «qué información y con qué densidad». Producir una tabla y una figura de distribución por tumor. Es un análisis descriptivo, no una validación.
- Etiquetar el tumor primario de cada caso (con las anotaciones CIE-O de CANTEMIST si es posible, o con un LLM y revisión de dudosos).
- **Muestra experimental:** 60 casos con semilla fija. 15 de mama, 15 de pulmón, 15 colorrectales y 15 de otros, priorizando densidad media-alta y evitando casos con varios primarios para la primera ronda. Partición: **10 de desarrollo** (2–3 por estrato) y **50 de test**. El test no se mira mientras se ajustan prompts.

### 3.2 Ficha estructurada por caso

- Esquema `reviewed-facts-v1` existente: hechos con ID, campo, valor, estado (present / explicitly_absent / uncertain) y cita literal con *offsets*.
- Campos alineados con la lista de variables de Javier y, cuando encaje, con mCODE (paciente, diagnóstico, estadio, histología, biomarcadores, tratamientos, respuesta, evolución, desenlace).
- **Extracción:** comparar una sola vez el extractor local v1 con un modelo comercial (el mismo esquema y prompt) en los 10 casos de desarrollo. Usar el mejor para los 60. Rubén revisa a mano las fichas de los 10 de desarrollo y una muestra de 10 de test. Esas fichas revisadas son la referencia de evaluación. No iterar el extractor más allá de esto.

### 3.3 Generación (fase 3)

**Tipos de documento.** Plantillas provisionales hasta que Javier envíe las suyas. Cada plantilla se guarda en `plantillas/` con su versión.
- **T1. Informe clínico genérico:** resumen de historia oncológica con antecedentes, motivo, pruebas, diagnóstico, tratamiento y evolución.
- **T2. Nota de consulta de oncología:** una cita concreta, con evolución y plan, anclada a un momento del caso.
- **T3. Informe de anatomía patológica** (o de radiología si el caso no tiene AP).

Prioridad: T1 primero. T2 y T3 cuando T1 funcione de extremo a extremo.

**Modelos.** Registrar versión exacta, parámetros y fecha.
- Comerciales (2): Gemini (cuenta de estudiante o nivel gratuito) y un segundo proveedor accesible (OpenAI, Anthropic o Mistral), según las claves que facilite Rubén. **No guardar claves en archivos.**
- Locales (2–3) vía Ollama: `qwen2.5:7b` (ya probado), `llama3.1:8b` y `gemma2:9b` o `mistral:7b`, según quepan en el PC de Rubén. Medir tiempo por documento.

**Estrategias.** zero-shot, few-shot (2–3 ejemplos de los casos de desarrollo) y RAG (recuperación de un ejemplo o fragmento similar por tumor y campos). Todas con los mismos casos, la misma ficha, la misma plantilla y `temperature=0`. Cada combinación modelo × estrategia × tipo de documento escribe en su propia carpeta o JSONL.

**Entrada.** La ficha estructurada es la entrada principal. Como variante secundaria, si da tiempo: generar a partir del texto fuente completo, para comparar.

**Orden de ejecución.**
1. *Smoke test:* 2 casos de desarrollo × todos los modelos × 3 estrategias × T1.
2. Ajuste de prompts solo con los casos de desarrollo, con un máximo de 3 iteraciones por estrategia.
3. Congelar prompts.
4. Lanzar los 50 casos de test.

### 3.4 Evaluación (fase 4)

Por cada documento generado:

1. **Cobertura u omisiones:** porcentaje de hechos de la ficha expresados correctamente en el texto (recall de hechos). Se ponderan aparte los hechos críticos: diagnóstico, estadio, histología, biomarcadores, tratamientos y desenlace.
2. **Afirmaciones no respaldadas (alucinación):** descomponer el documento en afirmaciones atómicas y clasificar cada una frente a la fuente y la ficha como *respaldada*, *contradicha* o *no respaldada*. Métricas: precisión de afirmaciones, tasa de contradicciones y tasa de información inventada.
3. **LLM como evaluador** para los puntos 1 y 2, con rúbrica y prompt fijos, de **otra familia de modelo distinta del generador evaluado**. Calibración: Rubén anota a mano 20–30 documentos (estratificados por modelo y estrategia) y se calcula el acuerdo juez–humano (kappa de Cohen y porcentaje de acuerdo). Si el acuerdo es bajo, se ajusta la rúbrica solo con esos documentos de calibración.
4. **Métricas automáticas complementarias:** cumplimiento de la plantilla (secciones presentes), longitud, legibilidad en español (Fernández-Huerta o Szigriszt-Pazos), conservación literal de valores (números, fechas, marcadores) y, opcionalmente, BERTScore frente a la fuente. Se informan como secundarias.
5. **Calidad lingüística y estilo clínico:** rúbrica 1–5 (naturalidad, estilo de historia clínica, coherencia temporal) puntuada por el LLM juez y verificada en la muestra humana.
6. **Revisión experta:** muestra de unos 30 documentos (10–15 %), estratificada, con la misma rúbrica, pendiente de que los tutores designen revisor.
7. **Análisis estadístico:** comparaciones pareadas por caso (Friedman/Wilcoxon, o modelo mixto si da tiempo), intervalos de confianza por *bootstrap*, tiempo y coste por documento, y análisis de errores por categoría y por tumor.

### 3.5 Corpus final (fase 5)

- Con la mejor o las 2 mejores configuraciones, generar los documentos T1–T3 de un conjunto mayor de casos (objetivo orientativo: 200–300 casos estratificados por tumor, según tiempo y coste).
- Cada documento lleva metadatos: caso fuente CANTEMIST, *hash*, modelo, estrategia, prompt, fecha y métricas automáticas.
- Datasheet del corpus: origen, licencia de CANTEMIST y de los derivados (comprobar), limitaciones y uso previsto (docencia e investigación, no uso clínico).

## 4. Reglas de trabajo para los agentes

1. Desarrollo y test separados por caso. No se ajusta nada mirando resultados de test.
2. Toda ejecución deja manifiesto: modelo, versión, parámetros, prompt y su *hash*, casos, fecha, duración y errores.
3. Una sola versión vigente de cada script en `scripts/`. Las versiones antiguas van a `archivo/` (no se borran). Git para el historial; no crear copias `_vNN`.
4. Límite de iteraciones: si una mejora no se consigue en 3 intentos, se documenta como limitación y se sigue adelante.
5. No presentar auditorías de agentes como revisión experta ni como independientes. Nombrarlas «revisión automática con LLM» o «revisión manual de Rubén (no clínico)».
6. Mantener `memoria/ESTADO_TFG.md` breve, con el estado vigente en menos de 40 líneas. El historial va a la bitácora.
7. Avanzar la memoria LaTeX en paralelo: estado del arte, metodología y fuentes ya pueden redactarse.
8. No enviar nada a tutores ni a servicios externos sin confirmación de Rubén. No guardar claves API.

## 5. Primera tarea concreta (hazla ahora y para al terminar)

1. Detén o deja cancelado el lote de perfilado de 100 casos, conservando sus archivos.
2. Añade la decisión **D013 — Reorientación** a `DECISIONES_PROYECTO.md` con los puntos de la sección 2.
3. Reescribe `PLAN_ACCION_TFG.md` como **v2.0** siguiendo la sección 3: fases, entregables, criterios de avance y estimación de horas restantes. Las 296 h son el total; estima cuántas quedan para cada fase.
4. Reescribe el apartado «Estado vigente» de `memoria/ESTADO_TFG.md` con el nuevo rumbo, en menos de 40 líneas.
5. Prepara, **sin ejecutar modelos**, el script de selección de casos y densidad (sección 3.1) y muéstrame qué datos usará.
6. Lista qué necesitas de mí: claves API, modelos Ollama a descargar, tiempo de revisión manual.
7. Respóndeme con un resumen corto de lo hecho y de lo que propones como siguiente paso.

El borrador del mensaje para los tutores está en `BORRADOR_MENSAJE_TUTORES.md`. **No lo envíes.** Solo tenlo en cuenta como lo que se les va a preguntar.
