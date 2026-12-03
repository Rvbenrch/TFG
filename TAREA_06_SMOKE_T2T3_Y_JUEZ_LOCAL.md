# TAREA 06: smoke T2/T3 local y juez local de otra familia (sin APIs comerciales)

Contexto: la TAREA 05 terminó (02:22 CET). Claude revisó los 6 documentos T1 en
data/generation/smoke_v1/REVISION_CLAUDE_SMOKE_v1.md y actualizó memoria/v2/main_v2.tex.
Sigue sin haber claves comerciales en el entorno, así que avanzamos solo en local.

Reglas: las mismas de siempre. Sin claves en ficheros, sin borrar datos, sin usar la app de Claude
ni control de pantalla para avisar; los avisos van solo en AVISOS_CLAUDE.md, escritos por el script
en un bloque finally. Todo en una cadena oculta en segundo plano (como run_task05_chain.py); tú no
supervisas turno a turno. No subas textos de casos a GitHub (solo código y documentación).

Pasos (continúa ante fallos y avisa por paso):
0. `ollama list` y guarda la salida en data/analysis/task06_chain/ollama_list.txt.
   Elige JUEZ = el primer modelo instalado que NO sea qwen, en este orden de preferencia:
   llama3.1:8b, gemma2:9b, gemma3 (cualquiera), mistral (cualquiera), llama3.2. Si no hay ninguno,
   NO descargues nada: salta los pasos 2 y 3 y anótalo en AVISOS.
1. Generación T2 y T3 con qwen2.5:7b, casos cc_onco925 y cc_onco862, estrategias zero,few,rag:
   python generacion/scripts/generate_documents.py --facts-dir data/facts/dev_v1_reference
     --cases cc_onco925,cc_onco862 --models ollama:qwen2.5:7b --strategies zero,few,rag
     --doc-types T2,T3 --out data/generation/smoke_v1/gen_qwen_T2T3.jsonl
     --cantemist-zip data/discovery/spanish_cantemist/cantemist.zip
     --exclude-ids generacion/EXCLUIR_POOL_RAG_v1.txt
   Luego evaluate_documents.py --no-judge sobre ese fichero -> eval_auto_qwen_T2T3.csv.
2. Juez local: evaluate_documents.py --judge ollama:<JUEZ> sobre gen_qwen.jsonl (los 6 T1)
   -> data/generation/smoke_v1/eval_juez_<JUEZ>_T1.jsonl/.csv. Si da tiempo, también sobre
   gen_qwen_T2T3.jsonl.
3. Segundo generador local: generate_documents.py con --models ollama:<JUEZ>, solo T1, mismos 2
   casos y 3 estrategias -> gen_<JUEZ>_T1.jsonl, y evaluate --no-judge. (Ese modelo NO se juzga con
   sí mismo; queda para el juez comercial.)
4. Aviso final en AVISOS_CLAUDE.md con rutas de salida y tiempos. Haz commit/push del código y de
   este fichero de tarea (no de los .jsonl con textos).

Cuando lo lances, responde en el chat con una línea: PID y JUEZ elegido. Nada más.
