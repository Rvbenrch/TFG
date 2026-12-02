# Decisiones del proyecto

## D001. Idioma del corpus principal

- Fecha: 28 de octubre de 2026.
- Estado: decidido explícitamente por Rubén; no consta ratificación de los tutores.
- Fuentes clínicas: texto completo en inglés.
- Documentos sintéticos generados: inglés.
- Motivo: reducir limitaciones de disponibilidad y evitar que la traducción añada otra causa de errores al evaluar fidelidad clínica.
- Aplicación: búsquedas, adquisición, selección, validación, prompts y evaluación del corpus principal.
- Verificación: el idioma debe corresponder al cuerpo clínico utilizado; un resumen en inglés no convierte un artículo de otro idioma en elegible.
- Material previo en español: conservar como exploración, fuera del corpus principal. Su disponibilidad no cambia esta decisión.
- Bibliografía metodológica: puede incluir estudios en otros idiomas si resultan relevantes. Los informes de trabajo y la comunicación siguen en español.

## Orientación de alcance comunicada por el cotutor

Adultos y un único cáncer entre pulmón, mama y colorrectal. Comparar fuentes de los tres antes de recomendar uno. Pendiente de ratificación por José. Usar fuentes públicas mientras no exista autorización para documentación clínica privada.

## D002. Finalidad y tipo de documento

- Aclaración de Rubén: 31 de octubre de 2026.
- Objetivo principal: comparar modelos y estrategias por la calidad y fidelidad de documentos sintéticos construidos usando como referencia documentos clínicos reales redactados por profesionales y procedentes de un corpus/cohorte de pacientes.
- Uso previsto del recurso: docencia, investigación y posibles trabajos posteriores de aprendizaje automático. Entrenar un modelo propio o demostrar utilidad para todas esas aplicaciones no se incorpora al alcance del TFG sin una decisión adicional.
- Pendiente principal: tipo de informe, plantilla, secciones y ejemplo del resultado esperado. No dar por aprobado el resumen longitudinal: sigue siendo una propuesta.

## D006. Tipo de fuente clínica: corrección del director

- Fecha: 11 de noviembre de 2026; comunicación del director transmitida por Rubén.
- Criterio vigente: buscar corpus de notas clínicas de pacientes, escritas por profesionales sanitarios, que describan situación clínica y/o evolución en el marco de un estudio/cohorte. La publicación que describe un corpus puede servir como referencia bibliográfica, pero no sustituye los textos clínicos del corpus.
- Excluir como fuente de entrada los artículos de *case report*: son artículos científicos que narran uno o varios casos, no notas clínicas evolutivas redactadas en la atención del paciente.
- Alcance clínico previo (adultos; pulmón, mama o colorrectal; inglés) permanece como orientación de búsqueda, sujeto a ratificación de los tutores y a lo que exista en corpus accesibles.
- Consecuencia: el inventario PubMed/PMC de 5.860 candidatos y las revisiones individuales corresponden a una búsqueda exploratoria mal dirigida para el objetivo actual. No cuentan como corpus clínico, ni como documentos de entrada elegibles, ni como base para escoger el cáncer. Se conservan como antecedente y no se continúa el plan de revisión exhaustiva de esos case reports.
- Estado actual: fase de identificación y evaluación de corpus clínicos reales; todavía no se ha confirmado un conjunto de notas oncológicas que cumpla alcance y acceso.
- Precisión terminológica del 15 de noviembre: el director denomina estas fuentes *clinical narratives* o *narratives*: texto clínico libre escrito por médicos durante consulta u otra atención. Las búsquedas deben usar expresiones como `clinical narrative notes`, `oncology progress notes`, `outpatient oncology notes` y `EHR clinical notes`, verificando siempre que sean textos clínicos reales.

## D007. Corpus candidato CORAL

- Identificado el 11 de noviembre de 2026 en PhysioNet.
- Contiene 40 notas de evolución oncológica anotadas (20 de mama, 20 de páncreas) y 200 notas adicionales (100 por tipo de cáncer), con información demográfica y texto clínico.
- Coincide con el tipo de documento que describió el director, pero no coincide con pulmón/colorrectal; solo mama se solapa con los tumores candidatos previos. El volumen es acotado.
- Acceso controlado: exige acreditación y firma del DUA. No asumir que está disponible al estudiante ni que los términos permiten enviar textos a modelos externos.
- Estado: candidato relevante para evaluar con director/cotutor, no elegido ni descargado.

## D008. Restricción práctica de acceso y búsqueda abierta

- Fecha: 16 de noviembre de 2026; Rubén indica que no tiene ni obtendrá acceso aprobado a CORAL.
- Consecuencia: excluir CORAL y cualquier fuente que dependa de aprobación, credenciales, formación CITI, DUA o patrocinio institucional como opción operativa, salvo que Rubén comunique un cambio.
- La búsqueda amplia de recursos consultados no encontró, por ahora, corpus de narrativas clínicas reales en inglés, oncológicas y descargables sin ese acceso. Recursos como CARMEN-I tienen texto real abierto en apariencia por ficha histórica, pero la ficha actual v1.0.2 impone credenciales, DUA y revisión del contribuidor.
- Alternativas descargables encontradas no son equivalentes: MTS-Dialog/ACI-Bench son notas de encuentros sintéticos; Onco-Clinical RE en español contiene anotaciones/fragmentos derivados, no narrativas clínicas completas; Open-Patients agrega géneros heterogéneos y sobre todo resúmenes de pacientes tomados de publicaciones.
- Se registra la conclusión y la tabla de recursos en `INFORME_BUSQUEDA_CORPUS_NARRATIVAS_2026-11-16.md`. La elección del recurso y cualquier cambio de alcance se consultarán con director/cotutor.

## D009. Aclaración del responsable: se acepta derivar notas de descripciones de pacientes

- Fecha: 16 de noviembre de 2026; mensaje del responsable transmitido por Rubén.
- El requisito de entrada puede ser cualquier base de datos que describa pacientes concretos, no necesariamente notas narrativas completas. El TFG podría generar posteriormente un documento sintético referido a cada paciente a partir de sus atributos/datos clínicos.
- Ejemplo orientativo del responsable (sexo, edad, signos, intervalo/curso terapéutico) no implica que todas las variables deban estar disponibles ni que se puedan inferir. Cada dato generado debe permanecer respaldado por la fuente y distinguir ausencia de dato de ausencia clínica.
- Esto abre evaluar cohortes/tablas clínicas oncológicas además de notas narrativas, y usar una fuente oncológica de pares/fragmentos como base solo si conserva identidad interna por paciente y hechos suficientes.
- Criterios nuevos de evaluación: patient-level ID estable; variables por paciente y su procedencia; posibilidad de asociar múltiples eventos/fechas; tumor y edad adulta si se mantiene ese alcance; cantidad y completitud de campos; permiso de reutilización; y si datos derivados de tablas permiten evaluar fidelidad de una narrativa generada.
- Antes de elegir, falta concretar qué significa «documento sintético» objetivo (p. ej., nota clínica de visita, resumen longitudinal, historia oncológica narrativa) y si se acepta generar contenido a partir de datos estructurados en vez de nota fuente.

## D010. CANTEMIST: candidato preliminar sujeto a ratificación

- Fecha: 16 de noviembre de 2026.
- Rubén descargó el ZIP de Zenodo y se inspeccionó el README, la estructura de tareas y una muestra de texto. Los `.txt` del corpus principal son narraciones clínicas individuales en español con secciones como anamnesis, exploración, pruebas, diagnóstico, tratamiento y evolución; las anotaciones `.ann`/TSV señalan entidades tumorales/códigos.
- El corpus principal descrito en el trabajo consta de 1.301 casos únicos. Los textos se repiten en directorios de las subtareas, por lo que archivos no equivalen a casos independientes. El ZIP también contiene un conjunto de fondo sin anotación.
- El recurso es de casos clínicos curados/publicados, no de notas originales de EHR. La publicación dice que el lenguaje y formato se parecen a registros hospitalarios, pero que registros reales serían más adecuados para aplicaciones clínicas reales.
- Evaluación: candidato con contenido rico por paciente para el alcance ampliado de D009; no se declara elegido hasta que el director confirme que esta clase de fuente es aceptable pese a la corrección anterior sobre *case reports*. También falta perfilar proporción de adultos y distribución por tumores, aplicar licencia/condiciones al uso pretendido y definir el tipo e idioma del documento sintético.
- Evidencia detallada: `INFORME_BUSQUEDA_CORPUS_NARRATIVAS_2026-11-16.md`; referencia bibliográfica incorporada en `memoria/main.tex`.

## D011. Primer análisis encargado: cribado LLM de marcadores tumorales

- Fecha: 16 de noviembre de 2026; nueva indicación comunicada por Rubén en nombre de los responsables.
- La primera tarea analítica será identificar cuáles casos de CANTEMIST contienen información explícita de biomarcadores/marcadores tumorales y cuáles no, usando un LLM por API (Gemini es la opción inicial propuesta).
- Se distinguirán biomarcador nombrado, tipo (inmunohistoquímica, molecular/genético, sérico u otro), resultado explícito y ausencia de mención. “No mencionado” no se etiquetará como “negativo”. Cada decisión positiva debe incluir cita literal verificable.
- Se analizarán 1.301 casos únicos, no las copias repetidas en las carpetas NER/NORM/CODING. Primero se hará un piloto reducido y auditoría manual; tras corregir el protocolo se decidirá si procesar el lote completo.
- Estado: especificación y ejecutor de API preparados; todavía no hay `GEMINI_API_KEY` en el entorno y no se ha llamado al servicio ni enviado texto.
- Condiciones de servicio: registrar modelo exacto, fecha, cuota y condiciones de uso. La API gratuita tiene límites dinámicos; los términos del servicio deben comprobarse al ejecutar, especialmente el tratamiento de datos aplicable a usuarios del EEE.
- Archivos: `PROTOCOLO_CLASIFICACION_MARCADORES.md`, `scripts/discovery/classify_cantemist_markers_gemini.py` y actualización de `PLAN_ACCION_TFG.md`.

## D003. Población y elección del cáncer

- Aclaración de Rubén sobre la orientación de Javier: 31 de octubre de 2026.
- Base de trabajo confirmada por el estudiante: solo adultos y un único tipo de cáncer inicialmente; la ampliación posterior es una posibilidad, no un compromiso actual.
- Candidatos: pulmón, mama y colorrectal.
- Criterio prioritario de elección: cantidad de casos/documentos previos realmente aprovechables y riqueza de la información clínica. No usar solo resultados brutos de búsqueda o menciones a órganos.
- No volver a plantear al estudiante como duda abierta si se empieza con un solo cáncer. La formalización académica del cambio de título multioncológico puede revisarse después con los tutores.

## D004. Recursos y planificación

- Decisión de Rubén: 31 de octubre de 2026.
- Trabajar desde su ordenador personal, sin depender inicialmente de servidores, GPU o financiación universitaria.
- Se dispone de ChatGPT y se explorarán modelos o servicios accesibles gratuitamente, incluidos modelos de la familia Llama si son viables en los recursos disponibles.
- La selección concreta se hará sobre la marcha con mediciones de viabilidad. No asumir hardware compatible, ejecución local, acceso programático, gratuidad total ni comparabilidad experimental antes de comprobarlos.
- No hay presupuesto de API aprobado ni fecha final comunicada. Eso no bloquea la búsqueda, selección y diseño inicial.

## D005. Revisión humana clínica

- Estado al 31 de octubre de 2026: diferida; no bloquea la fase actual.
- Significa revisión por una persona con conocimiento clínico de una muestra y de la importancia de los errores; no es otro agente automático.
- El anteproyecto la contempla, pero no hay profesional ni disponibilidad confirmados. No eliminar ese compromiso silenciosamente ni presentar revisión de agentes como validación clínica experta.
- Al preparar la evaluación se concretará con los tutores qué apoyo es posible y qué conclusiones pueden sostenerse.

## D012. Plataforma visual de la aplicación final

- Fecha: 23 de noviembre de 2026.
- Decisión explícita de Rubén: la aplicación final debe tener una experiencia móvil real, no una ventana de escritorio estrecha que solo imite un teléfono.
- Plataforma elegida: web adaptable/PWA, diseñada primero para teléfono y utilizable también en ordenador.
- Objetivo propuesto para la app: permitir preparar la fuente, revisar perfiles, generar documentos sintéticos y evaluar/comparar resultados, una vez ratificado el alcance académico.
- Pendiente técnico: decidir dónde se ejecutará el backend y cómo accederá Ollama desde el teléfono. `localhost:11434` en el teléfono apunta al propio teléfono; la clave de Gemini no debe exponerse en el JavaScript del navegador.
- Pendiente académico: fuente, idioma, tumor, género documental y rúbrica siguen sujetos a confirmación por los responsables.
- Plan y equipo: `PLAN_DESARROLLO_APLICACION.md` y `PLAN_EQUIPO_7_TRABAJADORES.md`.

## D013. Reorientación del TFG hacia generación y evaluación sintética

- Fecha: 2 de diciembre de 2026.
- Fuente de autoridad: `REORIENTACION_TFG_2026-12-02.md`, que sustituye decisiones y planes previos cuando entren en conflicto.
- Objetivo: generar y evaluar documentación clínica sintética oncológica con LLM, comparando modelos comerciales y locales y estrategias zero-shot, few-shot y RAG cuando resulte útil. La medida central será la fidelidad clínica (omisiones, contradicciones y afirmaciones no respaldadas), además de estructura y calidad lingüística.
- Fuente principal: CANTEMIST, casos clínicos oncológicos publicados y curados en español. La aclaración de José Manuel acepta este tipo de casos como fuente. D006 queda superada en cuanto excluía los casos clínicos publicados; los case reports de PubMed quedan como ampliación opcional, no requisito.
- Idioma: español tanto para las fuentes principales como para los documentos generados. D001 queda superada.
- Alcance tumoral: muestra multioncológica estratificada en mama, pulmón, colorrectal y otros. D003 queda superada.
- Población: adultos; edad explícita es solo evidencia candidata hasta revisión, no aprobación automática.
- Perfilador: congelar la versión disponible `v0.5.42r6b22` como «extractor local v1». Solo se corrige si un fallo bloquea el experimento. El lote de 100 deja de ser requisito; conservar y describir sus resultados y errores conocidos como limitaciones. Los avances posteriores de perfilado no se promocionan como extractor del experimento sin decisión justificada.
- Aplicación: la PWA queda aparcada y fuera del alcance. El entregable técnico será un pipeline reproducible en Python (CLI/notebooks); demo mínima solo si sobra tiempo.
- Fichas y muestra: perfilar densidad mediante diccionario/regex reproducibles más cribado de marcadores; seleccionar 60 casos (15 por estrato: mama, pulmón, colorrectal y otros), priorizando densidad media-alta y evitando múltiples primarios en la primera ronda. Separar 10 casos de desarrollo y 50 de test; no mirar el test al ajustar prompts.
- Extracción: comparar una vez el extractor local v1 con un modelo comercial, con esquema y prompt iguales, en 10 casos de desarrollo; revisar manualmente esas 10 fichas y 10 fichas de test. Elegir un método para las 60; no iterar el extractor más allá de esta comparación.
- Generación: empezar por informe clínico genérico T1; después nota de consulta T2 e informe de anatomía patológica o radiología T3, con plantillas provisionales hasta recibir las de Javier. Comparar dos modelos comerciales y 2–3 locales, con zero-shot/few-shot/RAG cuando sea viable, manteniendo casos, ficha, plantilla y parámetros controlados.
- Evaluación: medir cobertura/omisiones, afirmaciones respaldadas/contradichas/no respaldadas, cumplimiento estructural, conservación literal, tiempo/coste y calidad lingüística. Calibrar un LLM juez de otra familia con 20–30 documentos revisados por Rubén; solicitar revisión experta a los tutores para una muestra aproximada de 30. Auditorías de agentes no son revisión experta ni independencia científica.
- Corpus final: meta orientativa de 200–300 casos con documentos generados por las mejores configuraciones, limitada por tiempo y coste, con metadatos de trazabilidad y datasheet/licencia.
- Revisar como decisiones históricas superadas D001, D003, D006 y D012. Las restantes se mantienen solo en lo que no contradigan D013.
- No se enviará mensaje a tutores ni a servicios externos ni se guardarán claves sin autorización explícita de Rubén. El borrador `BORRADOR_MENSAJE_TUTORES.md` es contexto sin enviar.
