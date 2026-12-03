# TAREA 07: más modelos locales, juez local calibrado y generación de contraste

Rubén aprueba descargar modelos locales representativos (03-12-2026) y ha configurado GEMINI_API_KEY
como variable de entorno de usuario (clave nueva). Reglas de siempre: cadena oculta en segundo
plano, avisos solo en AVISOS_CLAUDE.md desde el script (finally), sin claves en ficheros, sin borrar
datos, sin control de pantalla ni app de Claude, sin subir textos de casos a GitHub.

Ficheros nuevos de Claude (ya copiados en tu carpeta; súbelos a main):
- generacion/scripts/generate_documents.py y evaluate_documents.py: añaden backends groq y openrouter
  (OpenAI-compatibles, clave por variable de entorno) y amplían family(). Nada más cambia.
- generacion/calibracion/ETIQUETAS_HUMANAS_COBERTURA_T1_smoke_v1.csv (195 etiquetas humanas)
- generacion/calibracion/INVENCIONES_HUMANAS_T1_smoke_v1.json (errores detectados a mano)
- generacion/calibracion/calibrar_juez.py

## Paso 0. Inventario de hardware
`nvidia-smi --query-gpu=name,memory.total,memory.used --format=csv` y espacio libre en disco del
directorio de modelos de Ollama. Guarda ambos en data/analysis/task07_chain/hardware.txt.

## Paso 1. Descargas (`ollama pull`), en este orden, saltando las que no quepan
Regla: solo si queda >= 15 GB libres tras la descarga. Por VRAM: modelos <= 9 GB siempre; los de
10-14 GB solo si la GPU tiene >= 12 GB.
1. llama3.1:8b         (Meta; referencia de modelo abierto, ~4,9 GB)
2. gemma2:9b           (Google; buen español, ~5,4 GB)
3. mistral-nemo:12b    (Mistral/NVIDIA; multilingüe, contexto largo, ~7,1 GB)
4. aya-expanse:8b      (Cohere; diseñado para 23 idiomas incl. español, ~5,1 GB)
5. gemma3:12b          (Google, generación actual; ~8,1 GB; solo si VRAM >= 12 GB)
6. phi4:14b            (Microsoft; ~9,1 GB; solo si VRAM >= 12 GB)
No descargues modelos de usuarios/comunidad (nombres con "/"), ni variantes médicas no oficiales.
Guarda `ollama list` final en data/analysis/task07_chain/ollama_list.txt.

## Paso 2. Juez local y calibración (PRIORIDAD)
Para cada modelo descargado de familia distinta de qwen, en el orden de arriba (máximo 3 jueces):
  python generacion/scripts/evaluate_documents.py --generations data/generation/smoke_v1/gen_qwen.jsonl
    --facts-dir data/facts/dev_v1_reference --cantemist-zip data/discovery/spanish_cantemist/cantemist.zip
    --judge ollama:<modelo> --out data/generation/smoke_v1/eval_juez_<modelo_sin_dos_puntos>_T1.jsonl
  python generacion/calibracion/calibrar_juez.py --judge-jsonl <ese jsonl>
    --human-coverage generacion/calibracion/ETIQUETAS_HUMANAS_COBERTURA_T1_smoke_v1.csv
    --human-errors generacion/calibracion/INVENCIONES_HUMANAS_T1_smoke_v1.json
    --out data/generation/smoke_v1/calibracion_<modelo>.json
Aviso por juez con kappa de cobertura, acuerdo y recall de errores humanos.

## Paso 3. Generación de contraste (2 casos dev: cc_onco925, cc_onco862)
Diseño provisional (pendiente de Javier): T1 con zero,few,rag; T2 y T3 solo zero.
Para cada modelo descargado (incluido qwen2.5:7b solo para lo que falte):
  generate_documents.py ... --models ollama:<modelo> --strategies zero,few,rag --doc-types T1
     --out data/generation/smoke_v1/gen_<modelo>.jsonl  (+ --exclude-ids generacion/EXCLUIR_POOL_RAG_v1.txt)
  generate_documents.py ... --models ollama:<modelo> --strategies zero --doc-types T2,T3
     --out data/generation/smoke_v1/gen_<modelo>.jsonl  (mismo fichero, es reanudable)
  evaluate_documents.py --no-judge  -> eval_auto_<modelo>.jsonl/.csv
## Paso 4. Juez cruzado
Con el mejor juez del paso 2 (mayor kappa; desempate por recall de errores), evalúa los gen_<modelo>.jsonl
de los demás modelos (el script salta automáticamente los de su misma familia).

## Paso G (en paralelo a las descargas; usa la red, no la GPU). GEMINI
G0. Comprueba la variable SIN mostrar su valor: en PowerShell
    `[Environment]::GetEnvironmentVariable('GEMINI_API_KEY','User')` -> imprime solo si existe y su longitud.
    Si tu proceso no la ve (se creó después de abrirte), léela de ahí y pásala al proceso hijo por entorno;
    nunca a un fichero ni a la línea de comandos. Haz 1 llamada mínima a gemini-2.5-flash y anota ok/error.
G1. Extractor atómico con Gemini en los 10 dev (decide quién hace las fichas de test):
    generacion/scripts/extract_facts.py con --model gemini:gemini-2.5-flash (mismos argumentos que en la
    TAREA 05) -> data/facts/dev_v1/extractor_v1_gemini25flash/ y compare_fact_sheets.py contra
    data/facts/dev_v1_reference -> comparacion_gemini25flash.csv. Aviso con recall global y crítico.
G2. Generación con gemini:gemini-2.5-flash en cc_onco925 y cc_onco862: T1 zero,few,rag y T2,T3 solo zero
    -> data/generation/smoke_v1/gen_gemini25flash.jsonl (+ evaluate --no-judge).
    Usa --pause 6 para respetar el nivel gratuito; si hay 429, espera 60 s y reintenta (máx 3).
G3. Juez Gemini (gemini:gemini-2.5-flash) sobre gen_qwen.jsonl (6 T1) + calibrar_juez.py ->
    calibracion_gemini25flash.json. Gemini NO juzga documentos de Gemini/Gemma (el script lo salta).
En el paso 4, los documentos de Gemini y Gemma los juzga el mejor juez local que no sea de Google.

Avisos por paso y aviso final. Responde en el chat solo: PID(s), si GEMINI_API_KEY funciona (sí/no, sin mostrarla), VRAM detectada y
modelos que se van a descargar. Luego te detienes.
