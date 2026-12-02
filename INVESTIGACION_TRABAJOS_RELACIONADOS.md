# Investigación de trabajos relacionados y recursos metodológicos

Fecha de consulta: 28 de octubre de 2026. Investigación exploratoria intensiva, versión 1.

## 1. Alcance y conclusiones de trabajo

Objetivo del TFG interpretado: transformar hechos de casos oncológicos publicados en documentos clínicos sintéticos, preservando información y evaluando omisiones, contradicciones y añadidos sin respaldo. Orientación provisional del cotutor: población adulta y un único cáncer entre pulmón, mama y colorrectal, pendiente de ratificación por José. Decisión explícita del usuario comunicada durante esta investigación: fuentes clínicas y documentos generados EN INGLÉS; no incluir traducción en el experimento principal. No se contempla acceso actual a historias clínicas privadas.

La bibliografía contiene antecedentes directos de transformación de casos públicos a notas clínicas; no partimos de una tarea inédita. El TFG debe precisar su aportación en selección oncológica, comparación reproducible de modelos/estrategias y evaluación verificable. Encontrar un artículo similar no fija automáticamente el método ni invalida la aportación del TFG.

Hallazgos prioritarios:

- R01 Asclepius es el antecedente más directo con publicación y método accesible.
- R04 es un preprint especialmente próximo y uno de sus autores es Francisco J. Moreno-Barea. Conviene comprobar con los tutores si constituye una línea previa del grupo. No se ha asumido esa relación formal.
- R02 proporciona una vía escalable de identificación de candidatos; el volumen total de un dataset no equivale a casos elegibles para nuestro cáncer y población.
- R07–R12 ofrecen métodos para evaluar la fidelidad, pero requieren adaptación y calibración en nuestros documentos.
- Un corpus ya generado sirve como antecedente o benchmark; no sustituye sin más la fuente original para medir la transformación que queremos investigar.

## 2. Procedimiento y límites de la búsqueda

Se realizaron búsquedas web dirigidas a publicaciones originales y recursos de autores: ACL Anthology, PMLR, PubMed/PMC, editoriales, arXiv/medRxiv, repositorios GitHub oficiales y fichas institucionales. Se siguieron referencias y enlaces de código/datos. Las revisiones y páginas secundarias se emplearon solo para localizar candidatos; las afirmaciones metodológicas se apoyan en las fuentes primarias indicadas.

Criterios de inclusión: relación directa con generación condicionada en información clínica; extracción/trazabilidad relevante; evaluación factual clínica con datos o revisión humana; o recurso de casos/documentos relevante al español o a la escala prevista. No se incluyeron trabajos de preguntas de examen médico únicamente por usar modelos clínicos.

Esta no es una revisión sistemática exhaustiva ni se ejecutó una consulta única de base de datos con cribado completo. No se presentan recuentos PRISMA ni totales de resultados que no se hayan medido. No se descargaron ni procesaron datasets restringidos, ni se validaron individualmente pacientes en esta tarea bibliográfica.

### Registro de consultas realizadas

Todas se realizaron el 28/10/2026 mediante búsqueda web; las cadenas entre comillas se conservan como consulta, no como declaración de resultados completos:

| ID | Consulta | Finalidad |
|---|---|---|
| Q01 | `"synthetic clinical notes" "case reports" large language models` | Antecedentes directos |
| Q02 | `"clinical text" "synthetic" "oncology" large language models dataset` | Oncología y corpus |
| Q03 | `"VeriFact" clinical factuality` | Verificación factual |
| Q04 | `"MedVAL" clinical text evaluation` | Validadores clínicos |
| Q05 | `"Entity-Aware Generation" "Jerez"` | Relación con línea previa |
| Q06 | `"synthetic clinical" Spanish oncology corpus CANTEMIST` | Español y corpus oncológicos |
| Q07 | `"PMC-Patients" dataset 167k Scientific Data` | Escala y procedencia |
| Q08 | `"MedVAL: Toward"` | Artículo y recursos |
| Q09 | `"Entity-Aware Generation of Synthetic Clinical Progress Notes" authors` | Identidad y publicación |
| Q10 | `"MedVAL" "2507.03152"` | Publicación/implementación |
| Q11 | `"Enabling Just-in-Time Clinical Oncology Analysis" jmir` | Benchmark oncológico |
| Q12 | `"TriMedPrompt" github` | Código y método |
| Q13 | `"A framework to assess clinical safety" "Nature"` | Taxonomía y publicación |
| Q14 | `"MedFactEval" "MedAgentBrief" github` | Protocolo y código |
| Q15 | `"FactEHR" clinical facts decomposition` | Errores de descomposición |
| Q16 | `"TriMedPrompt" "104927"` | Metadatos y acceso |
| Q17 | `"A framework to assess clinical safety and hallucination rates" DOI` | Referencia definitiva |
| Q18 | `"Leveraging large language models to populate structured clinical case report forms" github` | Extracción oncológica |
| Q19 | `"CANTEMIST" "1301" "Zenodo" official` | Recurso español y distribución |
| Q20 | `"SpCN-Synth" "22878382"` | Corpus español reciente |

Niveles de comprobación utilizados:

- **A:** se consultaron secciones metodológicas de texto completo o PDF primario, además de metadatos.
- **B:** ficha primaria/repositorio oficial o abstract editorial accesible; falta lectura metodológica completa.
- **C:** fuente primaria localizada e indexada, pero apertura bloqueada; detalles pendientes de comprobación. No se usa como prueba firme de un procedimiento.

En varios enlaces Nature/ScienceDirect se encontraron bloqueos o redirecciones. Cuando había PDF o repositorio primario alternativo se indica; no se ha eludido autenticación ni solicitado acceso a datos privados.

## 3. Matriz de trabajos y recursos

| ID | Referencia / estado | Tarea, datos e idioma | Modelos / estrategia | Evaluación y límite principal | Aplicación al TFG |
|---|---|---|---|---|---|
| R01 | Kweon et al., Asclepius, Findings ACL 2024. A | Casos PMC-Patients -> altas sintéticas; inglés | GPT-3.5-turbo; instrucciones de transformación | Revisión de muestras, similitud de estilo y evaluación posterior; no certifica cada nota | Antecedente directo y baseline reproducible |
| R02 | Zhao et al., PMC-Patients, Scientific Data 2023. B | Resúmenes de casos y relaciones; inglés | Extracción de artículos, no generación de notas por LLM | Benchmark de recuperación; requiere cribado clínico | Adquisición escalable y vínculo con publicación |
| R03 | Wang et al., NoteChat, Findings ACL 2024. A | Notas/casos -> diálogos; inglés | GPT-3.5-turbo con planificación, roleplay y pulido | Evaluación humana y tarea posterior; salida distinta a la nuestra | Alternativa documental, no arquitectura obligatoria |
| R04 | Rey-Blanes et al., Entity-Aware Generation…, medRxiv 2026. C | Casos de próstata en español -> notas anotadas | Abstract indexado compara entrada anotada y texto; pendiente lectura completa | Evaluación de entidades no equivale a fidelidad integral | Antecedente del entorno del cotutor a contrastar |
| R05 | Keerthana y Gupta, TriMedPrompt, JBI 2025. B/C | Notas, casos recuperados y conocimiento estructurado | Prompt híbrido con PMC-Patients, MIMIC-III y PrimeKG | Texto completo no comprobado; mezcla fuentes | Analizar ventajas y riesgos de RAG |
| R06 | May et al., JIT Oncology Analysis, JMIR 2025. A | Variables -> cartas sintéticas de NSCLC; inglés | o4-mini y Claude Sonnet 3.7 para síntesis; Gemini 2.5 Pro para análisis | Evalúa extracción/análisis; no transformación fiel de caso publicado | Esquema y benchmark oncológico complementario |
| R07 | Hegselmann et al., CHIL/PMLR 2024. B | Notas -> resúmenes para pacientes; inglés | Llama 2, GPT-4; ajuste y ejemplos revisados | Anotación de errores; métricas comunes limitadas | Rúbrica y selección de few-shot |
| R08 | Asgari et al., npj Digital Medicine 2025. B | Transcripciones -> notas; inglés | GPT-4, cambios de prompts y flujos | Taxonomía, anotación clínica y gravedad; otro dominio | Separar omisión, negación y fabricación |
| R09 | Chung et al., VeriFact, arXiv 2025 consultado. A | EHR -> verificación de afirmaciones de resumen; inglés | Recuperación y juez LLM | Verificación por proposiciones frente a clínicos; acceso/dominio distintos | Evaluación con evidencia y etiquetas de soporte |
| R10 | Aali et al., MedVAL, arXiv 2025 y recurso PhysioNet. A | Seis tareas, incluida traducción inglés-español | Jueces comerciales/locales; entrenamiento de validador | Anotación experta y riesgo; errores inyectados en benchmark | Calibrar jueces, no estimar tasa natural de errores |
| R11 | Munnangi et al., FactEHR, MLHC/PMLR 2025. B | Notas -> hechos y pares de inferencia; inglés | Comparación de descomposición con LLM | Variabilidad entre extractores; datos con DUA | Evaluar también la extracción de hechos |
| R12 | Grolleau et al., MedFactEval/MedAgentBrief, PSB 2026. A | Notas hospitalarias -> resúmenes; inglés | Un paso vs flujo iterativo; jurado LLM | Hechos clave expertos; cobertura deliberadamente parcial | Referencia compacta y trazabilidad |
| R13 | Miranda-Escalada et al., CANTEMIST, IberLEF 2020. B | Casos oncológicos en español, anotación morfología | No es generación LLM | NER, normalización y codificación | Recurso español y guías, revisar elegibilidad individual |
| R14 | Rodriguez-Meneses et al., SpCN-Synth, dataset 2026. B | Códigos -> notas en español | OpenEvidence según ficha | Ficha de datos; revisión clínica no verificada | Antecedente reciente, no fuente de pacientes originales |
| R15 | Nachbar et al., eCRF en radioterapia, CTRO 2026. A | Notas reales alemanas -> formularios; próstata | Llama-3.1-8B local, few-shot, postproceso | Contraste con registro y revisión de referencia | Separar error del extractor y error de referencia |

## 4. Fichas de evidencia y recursos comprobados

### R01. Asclepius: transformación de casos a documentos clínicos

[Artículo ACL](https://aclanthology.org/2024.findings-acl.305/) · [PDF](https://aclanthology.org/2024.findings-acl.305.pdf) · [Código oficial](https://github.com/starmpcc/Asclepius).

Se comprobó la sección 2 del PDF: el documento objetivo es el informe de alta. GPT-3.5-turbo transforma casos de PMC-Patients y recibe instrucciones para no añadir entidades ausentes. Los autores informan 158k notas sintéticas y revisión clínica de 50 muestras por prompt durante su desarrollo. La similitud de estilo se examina mediante perplexity; no es una medida suficiente de preservación individual de hechos. El repositorio incluye preprocesamiento, llamadas y postprocesamiento, y diferencia recursos sintéticos de derivados de MIMIC restringidos.

Para nuestro diseño: reutilizar la idea de transformación controlada y estudiar sus prompts; añadir evidencia por hecho y evaluación explícita de omisiones/contradicciones. La escala publicada no demuestra que todas las notas sean correctas ni que haya suficientes casos adultos elegibles de cada tumor.

### R02. PMC-Patients: identificación de candidatos a escala

[Artículo, DOI](https://doi.org/10.1038/s41597-023-02814-8) · [Repositorio oficial](https://github.com/pmc-patients/pmc-patients) · [Proyecto](https://pmc-patients.github.io/).

Comprobados README y página de autores; la apertura editorial falló. El recurso informa 167k resúmenes de pacientes extraídos de casos PMC y relaciones para recuperación. Incluye `patient_uid` en formato PMID-x, texto del caso, artículo de origen, edad con unidades y género. Es una colección heterogénea, no un corpus de adultos oncológicos ni una historia clínica completa por paciente. Publica enlaces de distribución y código relacionado.

Uso propuesto: detectar candidatos por edad y contenido, conservar PMID/identificador y verificar el caso contra su publicación. La extracción previa reduce trabajo, pero no elimina errores, mezcla de pacientes, metástasis a otro órgano o datos incompletos. Debemos comprobar licencia del recurso y condiciones de cada fuente que incorporemos. No se ha ejecutado el filtrado ni se ofrecen recuentos elegibles.

### R03. NoteChat: ampliar tipos documentales con una tarea diferente

[Artículo](https://aclanthology.org/2024.findings-acl.901/) · [PDF](https://aclanthology.org/2024.findings-acl.901.pdf).

El método utiliza casos/notas como condición para generar conversaciones paciente-médico mediante planificación, roleplay y pulido. El PDF identifica GPT-3.5-turbo para el framework, usa PMC-Patients como fuente amplia y evalúa también sobre recursos de diálogo-nota. Presenta evaluación humana y utilidad para generación posterior de notas.

Su salida es un diálogo y puede requerir reconstruir actos comunicativos que no figuran literalmente en un caso. Por eso no es el baseline principal si el TFG genera resúmenes fieles. Es útil para distinguir «generar otro formato» de «preservar todos los hechos», y para estudiar costes de flujos de varias llamadas. El número de casos fuente no debe contarse como pacientes nuevos ni como ejemplos oncológicos validados.

### R04. Antecedente muy próximo del entorno UMA — comprobación pendiente

[Preprint primario](https://www.medrxiv.org/content/10.64898/2026.06.12.26355166v1.full) · [Listado primario medRxiv con autores](https://www.medrxiv.org/collection/medrxiv?page=716).

Título: *Entity-Aware Generation of Synthetic Clinical Progress Notes for Prostate Cancer using Large Language Models*. Autores identificados en el listado primario: Álvaro Rey-Blanes, Javier Veredas-Morente, Francisco J. Moreno-Barea y Francisco J. Veredas. Fecha del identificador: junio 2026. Es un preprint; no se verificó una publicación revisada posterior.

La búsqueda indexa un abstract sobre 109 casos españoles de próstata, generación de notas y proyección de entidades, con entradas anotadas frente a texto. La apertura del artículo devolvió 403; estos detalles no se consideran extracción metodológica plenamente verificada. No se recomiendan sus modelos ni se reproducen sus resultados numéricos hasta leer el texto primario completo.

Acción concreta: mostrar la referencia al cotutor para confirmar relación con el TFG y obtener, si procede, la versión pública y recursos. No implica cambiar el cáncer provisional a próstata ni autoriza utilizar sus datos.

### R05. TriMedPrompt — relevancia potencial, lectura completa pendiente

[DOI editorial](https://doi.org/10.1016/j.jbi.2025.104927) · [Página editorial](https://www.sciencedirect.com/science/article/abs/pii/S153204642500156X).

Publicado en Journal of Biomedical Informatics 171, 104927 (2025), por Garapati Keerthana y Manik Gupta. El abstract editorial indexado describe síntesis de notas de evolución combinando notas MIMIC-III, casos PMC-Patients seleccionados mediante recuperación y conocimiento de PrimeKG. La apertura editorial devolvió 403; evaluación detallada, modelos y disponibilidad de código no comprobados.

Mantenerlo como candidato de lectura, no como evidencia de que necesitamos RAG. Mezclar pacientes de referencia o conocimiento general en la generación obliga a distinguir información de estilo de hechos atribuibles al paciente objetivo. Tampoco se debe asumir que incorporar datos derivados de MIMIC produce un corpus libremente redistribuible.

### R06. Un benchmark sintético específico de pulmón

[Artículo completo JMIR](https://medinform.jmir.org/2025/1/e78332/) · [Repositorio enlazado por autores](https://github.com/pcmay/JIT-AI-registry).

May et al., *Enabling Just-in-Time Clinical Oncology Analysis With Large Language Models*, JMIR Medical Informatics 2025;13:e78332, DOI 10.2196/78332. La sección metodológica parte de un esquema manual de 14 variables y genera 240 cartas de NSCLC estadio IV mediante o4-mini y Claude Sonnet 3.7. Evalúa después extracción, consultas y análisis con Gemini 2.5 Pro; una revisión oncológica básica comprueba plausibilidad. La disponibilidad de datos enlaza GitHub.

Es útil para estudiar variables y heterogeneidad de formatos, pero los pacientes se crean desde variables: no valida la conservación de hechos de casos publicados. Su corpus puede servir para pruebas de software separadas; no debe mezclarse con casos originales ni presentarse como representativo de todos los estadios o de la práctica real.

### R07. Ejemplos y anotación para generación fiel

[Artículo PMLR](https://proceedings.mlr.press/v248/hegselmann24a.html).

Hegselmann et al., *A Data-Centric Approach To Generate Faithful and High Quality Patient Summaries with Large Language Models*, CHIL 2024, PMLR 248:339–379. Consultada ficha primaria con abstract, publicación y enlace PDF; no se completó lectura íntegra del PDF en esta ronda. Estudia resúmenes dirigidos al paciente desde notas, con Llama 2 y GPT-4. Publica un protocolo de errores y anotaciones sobre 100 resúmenes humanos y 100 generados. Examina ejemplos/datos sin alucinaciones y detecta límites de métricas cuantitativas comunes.

Aplicación: seleccionar y revisar cuidadosamente los ejemplos few-shot y adoptar una anotación granular. No transferir tasas de error o mejoras a oncología española sin validación. El lenguaje dirigido al paciente difiere del estilo profesional de una nota clínica.

### R08. Taxonomía clínica de omisiones y alucinaciones

[Publicación definitiva](https://doi.org/10.1038/s41746-025-01670-7) · [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC12075489/).

Asgari et al., npj Digital Medicine 8:274 (2025). Se identificó publicación y método indexado; el acceso directo a PMC/Nature tuvo bloqueo. Estudia transcripciones de consultas y notas con GPT-4, diferenciando fabricación, negación, causalidad y errores contextuales, así como omisiones y gravedad clínica. Informa un procedimiento de revisión por clínicos y consolidación; prompts en material suplementario.

Aplicación: separar clases de errores y comparar sobre las mismas entradas cambiando condiciones de forma controlada. El denominador y la tarea importan: las tasas por frase de este estudio no se pueden usar como umbrales para nuestro corpus. La estimación de gravedad exige criterio clínico, no solo etiquetas generadas por un asistente.

### R09. VeriFact: juzgar afirmaciones contra evidencia del paciente

[Preprint consultado](https://arxiv.org/abs/2501.16672) · [Texto completo HTML](https://arxiv.org/html/2501.16672v1).

Chung et al., arXiv:2501.16672 (2025). El texto completo describe descomposición en proposiciones y recuperación de evidencia del EHR, seguida de juicio de soporte. VeriFact-BHC contiene 13.290 afirmaciones de resúmenes humanos y generados de 100 pacientes MIMIC-III, con anotación clínica. Sus categorías distinguen soporte, falta de soporte y ausencia de información. Se consultó esa versión de preprint; no se ha adoptado como definitiva una posible publicación posterior.

Aplicación: guardar para cada afirmación la evidencia y el veredicto; medir aparte la cobertura del caso original, porque verificar solo lo escrito no detecta todo lo omitido. La recuperación también puede fallar: no encontrar evidencia no demuestra falsedad clínica. Datos EHR y restricciones de origen no equivalen a casos públicos reutilizables.

### R10. MedVAL y MedVAL-Bench: evaluar al propio evaluador

[Manuscrito HTML](https://arxiv.org/html/2507.03152v1) · [Código oficial](https://github.com/StanfordMIMI/MedVAL) · [Ficha PhysioNet v1.0.1](https://physionet.org/content/medval-bench/1.0.1/).

El recurso se cita como *MedVAL: Toward expert-level medical text validation with language models*; el HTML servido muestra el título *Expert-level validation of AI-generated medical text with scalable language models*. Resolver la versión bibliográfica antes de citar en memoria. El método evalúa factualidad y riesgo; el benchmark reúne 840 salidas, seis tareas y 12 médicos, incluida traducción a español. Se introducen perturbaciones para cubrir diferentes niveles de error: no es una muestra de errores naturales de un generador.

Aplicación: calibrar jueces con anotaciones y errores conocidos, y comprobar rendimiento por categoría. PhysioNet exige acreditación, formación y DUA para archivos; que haya código MIT no libera los datos. No se descargaron archivos ni se asumió autorización de envío a APIs.

### R11. FactEHR: la extracción de hechos también introduce sesgos

[Publicación MLHC 2025](https://proceedings.mlr.press/v298/munnangi25a.html) · [Código oficial](https://github.com/som-shahlab/factehr).

Munnangi et al., *FactEHR: A Dataset for Evaluating Factuality in Clinical Notes Using LLMs*, PMLR 298 (2025). El recurso contiene 2.168 notas, descomposiciones y pares de inferencia, con comprobaciones humanas. La publicación señala diferencias importantes entre modelos al descomponer hechos. El repositorio ofrece tareas de descomposición y entailment y advierte que los datos están sujetos a DUA y restricciones de transmisión.

Aplicación: no tratar una lista de hechos extraída por un LLM como referencia perfecta. Comparar siempre con la fuente y medir errores de extracción, especialmente negaciones, cantidades y temporalidad. Los casi un millón de pares de inferencia no son un millón de pacientes ni documentos clínicos independientes.

### R12. MedFactEval y MedAgentBrief: hechos relevantes y procedencia

[Actas PSB 2026, PDF](https://psb.stanford.edu/psb-online/proceedings/psb26/grolleau.pdf) · [Código oficial](https://github.com/fcgrolleau/medfacteval).

Grolleau et al. El método consultado usa 30 pacientes adultos hospitalizados y compara síntesis en un paso con integración iterativa de notas y etiquetas de procedencia. Los expertos definen tres hechos clave por caso; un jurado LLM evalúa presencia y contradicción y se contrasta con un panel humano. El código es público MIT, pero el conjunto clínico de validación no se comparte públicamente.

Aplicación: hechos requeridos por documento y trazabilidad pueden reducir la ambigüedad de la evaluación. Tres hechos por caso son una evaluación focalizada, no cobertura completa ni búsqueda de todo añadido sin respaldo. No hace falta reproducir un jurado de diez modelos: el coste y la calibración deben justificar cualquier ensemble.

### R13. CANTEMIST: recurso oncológico español que merece criba

[Página oficial](https://temu.bsc.es/cantemist/) · [Distribución gold enlazada](https://doi.org/10.5281/zenodo.3773228) · [Publicaciones](https://temu.bsc.es/cantemist/?p=3994).

Miranda-Escalada, Farré-Maduell y Krallinger, IberLEF 2020. La fuente oficial describe casos oncológicos seleccionados y preprocesados para aproximarse al contenido de registros clínicos; expertos anotan morfología tumoral, normalización y codificación CIE-O. Hay enlaces a gold, silver, guías y evaluación. No se inspeccionaron los archivos del corpus en esta tarea.

Antecedente útil sobre anotación oncológica, pero fuera del corpus principal tras decidir el usuario fuentes y salidas en inglés. No garantiza adultos, un cáncer específico, historias longitudinales completas ni anotación de tratamientos y evolución. Las entidades morfológicas anotadas no bastan para evaluar toda la fidelidad. No deben contarse sus registros como casos elegibles del corpus inglés.

### R14. SpCN-Synth: existencia de notas españolas, acceso condicionado

[Ficha institucional de autores](https://portalcientifico.unav.edu/documentos/6ab6f62fe1e2255ec67bd7c4) · [DOI de versión](https://doi.org/10.5281/zenodo.22878383).

Dataset de 2026 de Rodriguez-Meneses et al. La ficha institucional informa 1.000 notas españolas y anotaciones BRAT de diagnósticos, generadas con OpenEvidence a partir de conjuntos de códigos. Indica acceso bajo solicitud y aceptación de condiciones; muestra CC BY-NC-ND 4.0. No se accedió a archivos ni se verificó una evaluación clínica independiente.

Sirve para contexto sobre español y formatos anotados, no para afirmar disponibilidad libre de mil casos oncológicos reales o permiso de transformación. No resuelve nuestra necesidad de fuente publicada verificable. Mantener como recurso complementario pendiente, no como base del corpus.

### R15. Extracción oncológica y control de la referencia

[Artículo completo PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC12996807/) · [DOI](https://doi.org/10.1016/j.ctro.2026.101143).

Nachbar et al., Clinical and Translational Radiation Oncology 58:101143 (2026). Trabaja con 100 pacientes de próstata y notas alemanas; 90 para desarrollo de prompts y 10 para evaluación separada. Usa Llama-3.1-8B local con ejemplos, mayoría de salidas y postprocesamiento para rellenar eCRFs. La referencia de evaluación se verifica y corrige; el estudio muestra que datos de registro también pueden discrepar de la revisión.

Aplicación: controlar la referencia y el conjunto de desarrollo. No copiar asignaciones por defecto a datos ausentes sin revisar su significado. Sus historias privadas y un cáncer distinto lo sitúan como método de extracción, no fuente de casos para el TFG. Diez pacientes de prueba limitan la generalización.

## 5. Propuesta metodológica derivada — interpretación para este TFG

Lo siguiente es una propuesta de diseño, no una conclusión experimental de los artículos:

1. Identificar candidatos en inglés a escala, conservando identificadores de fuente y separando artículos, casos y pacientes. Generar también en inglés, sin añadir una evaluación de traducción al diseño principal.
2. Cribar adultos y tumor primario; una mención a pulmón, mama o colon puede describir una metástasis de otro primario.
3. Extraer una ficha con evidencia por hecho y estados explícitos para ausencia, negación e incertidumbre.
4. Separar inicialmente generación desde fichas verificadas de generación desde extracción automática. Permite localizar dónde aparecen errores.
5. Definir un tipo documental y el subconjunto de hechos requerido antes de generar. Un resumen puede omitir información legítimamente.
6. Comparar condiciones sobre los mismos casos; separar ejemplos de desarrollo y evaluación por paciente/artículo relacionado.
7. Evaluar en ambas direcciones: fuente -> salida para cobertura; salida -> fuente para soporte y contradicción.
8. Calibrar el juez LLM con un subconjunto humano; no convertir automáticamente sus etiquetas en verdad clínica.
9. Mantener todas las ejecuciones, fallos y versiones. Si se selecciona un corpus de mejor calidad, documentar reglas y conservar el estudio completo.
10. Reportar pacientes independientes, artículos fuente, documentos y variantes como cantidades distintas.

## 6. Qué habilita cientos o miles de documentos y qué sigue sin demostrarse

La escala se puede abordar mediante un catálogo amplio de candidatos y una validación documental reproducible. No exige leer manualmente cada artículo de toda la literatura, pero sí conservar evidencia y estado de revisión de cada caso aceptado. La búsqueda de literatura metodológica no necesita cientos de referencias irrelevantes para justificar ese catálogo.

Campos mínimos propuestos para el catálogo: identificador, fuente, DOI/PMID/PMCID si existen, URL de texto completo, tipo documental, idioma, cáncer primario, edad con evidencia/unidad, número de casos del artículo, licencia, disponibilidad de diagnóstico/tratamiento/evolución, estado de cribado, motivo de exclusión y verificador/fecha. Ningún registro debe pasar a «validado» por pertenecer a un dataset.

Todavía NO demostrado en esta tarea:

- Número de adultos elegibles por cáncer e idioma con evidencia suficiente.
- Volumen redistribuible bajo condiciones compatibles con el corpus que se decida entregar.
- Calidad de cada ficha de un dataset preextraído.
- Superioridad de un modelo actual para esta tarea específica.
- Validez de un juez automático sobre los casos oncológicos ingleses seleccionados.
- Disponibilidad real de revisión experta y tamaño que puede cubrir.

Los agentes de casos y verificación documental investigan las primeras tres cuestiones. Este informe identifica métodos y recursos para hacerlo; no sustituye sus recuentos ni validaciones.

## 7. Orden de lectura y acciones siguientes

1. R01: método y prompts caso -> alta; comparar qué preserva con lo que exige nuestro objetivo.
2. R02: inspección del formato y trazabilidad de los candidatos en inglés, coordinada con verificación individual. R13 queda como antecedente de anotación, fuera de la adquisición principal.
3. R04: confirmar con el cotutor qué relación tiene con esta línea y completar lectura pública; no solicitar más decisiones generales al usuario.
4. R07, R08 y R15: construir un primer manual de anotación y verificar referencias.
5. R09, R10, R11 y R12: decidir una evaluación automática sencilla y medir sus errores contra humanos.
6. R03, R05, R06 y R14: antecedentes secundarios/extensiones, evitando ampliar el alcance sin necesidad.

Pendiente para una revisión académica posterior: exportar referencias en BibTeX/RIS; resolver versiones definitivas de R09 y R10; conseguir lectura completa de R04/R05/R08 y protocolos/apéndices de R07; revisar licencias de cada componente antes de reutilizar código/datos. No se han ejecutado experimentos ni emitido resultados propios.
