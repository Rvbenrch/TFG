# TAREA 08: calibración v2 del juez (20 documentos) y más modelos locales

Reglas de siempre: cadena oculta en segundo plano, avisos solo en AVISOS_CLAUDE.md desde el script
(finally), sin claves en ficheros ni en la línea de comandos, sin borrar datos, sin subir textos de
casos ni CSV/JSON con datos clínicos a GitHub (solo código y este .md).

Ficheros nuevos/cambiados de Claude (ya están en tu carpeta):
- generacion/scripts/run_task08.py (nuevo): la cadena completa. Espera sola a que termine la cadena
  local de la TAREA 07 (local.done o PID de local.pid), así que se puede lanzar ya.
- generacion/scripts/evaluate_documents.py: nuevo --doc-types (p. ej. T1) y judge_seconds por documento.
- generacion/scripts/generate_documents.py: "think": false y limpieza de <think> para qwen3/deepseek-r1.
- generacion/calibracion/calibrar_juez.py v2: varios --judge-jsonl y claves por generador.
- generacion/calibracion/ETIQUETAS_HUMANAS_COBERTURA_T1_v2.csv y INVENCIONES_HUMANAS_T1_v2.json:
  696 etiquetas en 20 documentos (6 de qwen + 14 de Gemini), hechas por Claude, sin revisión humana.
  Son datos clínicos derivados: quedan locales, no a GitHub.

Lo que tienes que hacer (una sola vez):
1. Sube a main solo run_task08.py, los dos scripts modificados, calibrar_juez.py y este .md.
2. Lanza oculto: `python generacion/scripts/run_task08.py` (Start-Process -WindowStyle Hidden,
   redirigiendo a data/analysis/task08_chain/runner.*.log). Anota el PID en AVISOS.
3. Responde en el chat solo con el PID y te detienes. No supervises la cadena.

Qué hace la cadena:
- C: llama3.1, mistral-nemo y aya-expanse juzgan los 14 T1 de Gemini y se calibran con 20 documentos
  (calibracion_v2_<modelo>.json). gemma2 no juzga Gemini (misma familia).
- D: en paralelo (red), Gemini juzga todos los T1 generados en local (no gemma/medgemma).
- B: descarga qwen3:8b, granite3.3:8b, phi4-mini:3.8b, olmo2:7b, falcon3:7b, exaone3.5:7.8b,
  medgemma:4b y ministral-3:8b si existen y queda >= 15 GB libres.
- E: generación de contraste con los nuevos en los 5 casos (T1 zero/few/rag; T2,T3 zero) + métricas
  automáticas, con tiempo medio por documento en el aviso.
