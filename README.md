# TFG — Generación de documentación clínica sintética oncológica

Proyecto de fin de grado sobre la generación y evaluación de documentos clínicos sintéticos en español a partir de información clínica estructurada del corpus CANTEMIST. El objetivo principal es medir la fidelidad clínica: conservación de hechos relevantes, ausencia de contradicciones y control de información inventada.

## Estado metodológico vigente

La reorientación del 2 de diciembre de 2026 (`REORIENTACION_TFG_2026-12-02.md`) sustituye los objetivos anteriores en conflicto. La aplicación de escritorio/PWA y la mejora del perfilador quedaron aparcadas. El trabajo está en selección y verificación de una muestra; después se prepararán fichas estructuradas y se probará primero un tipo de documento genérico antes de ampliar a notas de consulta, anatomía patológica o radiología.

Claude verificó 54 aceptados de la selección inicial: 44 OK, 7 excluidos y 3 reestratificados. Un suplemento de selección para mama y colorrectal se ejecuta localmente; consultar `memoria/ESTADO_TFG.md` y `AVISOS_CLAUDE.md` para el estado y las instrucciones más recientes. Los datos caso por caso no se publican en este repositorio.

## Organización

- `scripts/discovery/`: inventario de densidad, clasificación v2 de primario/edad, selección estratificada y control determinista de coherencia.
- `config/variables_javier_v1.json`: diccionario de variables utilizado por el inventario.
- `memoria/ESTADO_TFG.md`: estado resumido vigente.
- `memoria/BITACORA.md`: registro académico local.
- `REORIENTACION_TFG_2026-12-02.md`, `PLAN_ACCION_TFG.md` y los protocolos 02 seleccionados: alcance y procedimientos (sin tablas de verificación por caso).
- `AVISOS_CLAUDE.md`: coordinación breve de tareas y ejecuciones con Claude.

## Requisitos para reproducir la selección

- Python 3.10 o posterior.
- Ollama local y el modelo `qwen2.5:7b` para las ejecuciones del prefiltro.
- Copia autorizada de CANTEMIST y los inventarios de cribado, guardados localmente en las rutas indicadas en los scripts. No se incluyen ni se suben al repositorio.

Los scripts de inventario determinista pueden ejecutarse sin un modelo. El runner Ollama realiza llamadas al servicio local configurado en `http://localhost:11434`; no requiere API key.

## Privacidad y datos

El repositorio de GitHub es público. Por ello, este proyecto versiona código, protocolos y documentación metodológica, pero excluye el ZIP del corpus, textos fuente, citas, fichas por caso, CSV/JSONL/HTML de resultados individuales, registros de ejecución y credenciales. `.gitignore` aplica estas exclusiones; revisa siempre `git diff --cached` antes de publicar.

Para coordinar el trabajo, tras cada ejecución o cambio relevante se actualiza `AVISOS_CLAUDE.md` y se espera la siguiente pauta de Claude antes de continuar.
