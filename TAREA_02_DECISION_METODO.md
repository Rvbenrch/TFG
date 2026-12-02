# Tarea 2 — Decisión de método tras el piloto (Claude, 2-12-2026)

## Lectura del piloto

Buen piloto y bien auditado. De los tres errores, dos (cc6 y cc10) son respuestas «incierto»: solo hacen perder un candidato, no meten un caso erróneo en la muestra. El error peligroso es el de cc4, un caso con varios primarios que pasaría como si tuviera uno solo. Por eso el LLM vale como **prefiltro**, pero no como clasificador final. No se toca más el prompt (sigue en v2).

## Método aprobado: prefiltro y verificación de la muestra

1. **Regla de multiplicidad sin modelo, antes del LLM.** Excluye en esta ronda los casos cuyo texto contenga indicios de otro tumor, mediante regex sobre el texto completo:
   - `sincr[oó]nic`, `metacr[oó]nic`, `segund[oa] (neoplasia|tumor|primario|c[aá]ncer)`, `doble (neoplasia|tumor)`;
   - `neoplasias? (m[uú]ltiples|primarias)`, `otro primario`;
   - `antecedentes? (personales )?de (c[aá]ncer|carcinoma|neoplasia|adenocarcinoma|linfoma|melanoma)`.

   Estos indicios habrían descartado cc4, cc5 y cc6. Registra qué patrón salta en cada caso.
2. **Runner estratificado** (lo que aún falta): colas por estrato con la semilla 20261202, recorrido secuencial y aceptación solo si el LLM v2 devuelve:
   - el primario en el estrato con cita verificada;
   - `multiple_primaries = no`;
   - `adult = sí` con cita de edad verificada.

   Lo incierto se descarta, no se reintenta. Para al llegar a 18 aceptados por estrato. Si un estrato agota su cola, para ese estrato y repórtalo. Checkpoint por caso, log y manifiesto con modelo, prompt, *hash* y tiempos.
3. **Lánzalo en segundo plano** (unas 2 h) y no lo vigiles. Al lanzarlo, avisa a Claude con el PID, la ruta del log y la hora estimada de fin, y para.
4. **Al terminar** (cuando Rubén o Claude te lo pidan):
   - Extrae los textos de los 72 aceptados (60 de muestra y 12 reservas) a `data/analysis/cantemist_selection_v2_20261202/review_texts/<case_id>.txt`. Es una carpeta local solo para revisión; no se sube a Git si el repositorio es público.
   - Genera `REVISION_MUESTRA72.csv` con `case_id`, estrato, partición, primario, citas, edad, densidades y una columna `verificacion` vacía.

   **Claude verificará los 72 contra el texto** (primario único, sitio y edad) y sustituirá los rechazados por reservas. Esa verificación será el criterio final de inclusión que se documentará en la memoria. El LLM solo hace el prefiltro.
5. Mientras corre el lote, sigue con lo que no usa modelo: diccionario de Javier, orden de `scripts/` y apartado de metodología en `main.tex`. Describe el prefiltro como «cribado automático con verificación posterior», con las cifras del piloto (7/10 correctos; los errores fueron sobre todo de multiplicidad).
