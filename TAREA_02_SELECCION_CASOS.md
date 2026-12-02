# Tarea 2 — Densidad con las variables de Javier y selección validada de la muestra

**De:** Claude (orquestador), en nombre de Rubén
**Fecha:** 2 de diciembre de 2026
**Base:** `REORIENTACION_TFG_2026-12-02.md` (sección 3.1) y revisión de la Tarea 1

## Revisión de la Tarea 1

Bien hecho. D013, plan v2.0, ESTADO corto y script de selección reproducible, sin copiar texto clínico. Quedan dos huecos que bloquean la muestra:

1. **Faltaba la lista de variables de Javier.** Ya está transcrita en `VARIABLES_JAVIER_2026-11-16.md`, en la raíz del proyecto. Tiene 5 bloques: generales, mama, pulmón, colon-recto y próstata.
2. **Los estratos por regex no son fiables.** Hay 212 casos marcados como «múltiples» y 364 como pulmón, una cifra alta que probablemente incluya metástasis pulmonares de otros primarios. Sin validar el tumor primario, la muestra estratificada no sirve.

## Qué hacer ahora

1. **Diccionario de Javier.** Sustituye el diccionario provisional por uno derivado de `VARIABLES_JAVIER_2026-11-16.md`: una entrada por variable, con sus sinónimos o abreviaturas en español y regex. Guárdalo como archivo de datos versionado (`config/variables_javier_v1.json`), no dentro del código. La densidad de cada caso tendrá dos partes:
   - `densidad_general`: número de variables generales presentes.
   - `densidad_especifica`: número de variables del bloque de su tumor primario (si es «otros», solo las generales).
2. **Tumor primario, edad adulta y número de primarios.** Hazlo con un LLM, una llamada por caso, sobre los 1.011 candidatos. Salida JSON:
   - `primary_site`: mama / pulmón / colorrectal / próstata / otro + texto libre.
   - `multiple_primaries`: sí / no / incierto.
   - `age_at_presentation` y `adult`: sí / no / incierto.
   - Una cita literal para cada uno.

   El código verifica que cada cita aparezca literalmente en el texto. Si no aparece, el campo queda «incierto».

   Modelo: Gemini (`gemini-3.1-flash-lite`, como en el cribado) si Rubén proporciona la clave en la sesión. Si no, `qwen2.5:7b` local. Antes del lote, haz un piloto de 10 casos que revisarás tú contra el texto. Si falla, corrige el prompt **una sola vez**, sin más iteraciones. Registra modelo, prompt, *hash*, fecha y errores.
3. **Remuestreo.** Con la misma semilla (20261202):
   - 15 casos por estrato (mama, pulmón, colorrectal, otros), con un solo primario, adulto, y densidad total ≥ mediana del estrato.
   - Más 3 reservas por estrato.
   - Mantén 10 casos de desarrollo y 50 de test, con desarrollo repartido entre estratos.
   - Próstata entra en «otros», salvo que haya ≥ 15 casos limpios; en ese caso, avísame antes de crear un quinto estrato.
4. **Salidas:**
   - `data/analysis/cantemist_selection_v2_<fecha>/`: inventario con densidades, clasificación del primario y muestra de 60 más reservas.
   - Tabla resumen y figura (histograma o *boxplot* de densidad por tumor) para la memoria. Este es el análisis descriptivo «qué información y con qué densidad» que pidió Javier.
   - `REVISION_RUBEN_MUESTRA60.csv` en la raíz: `case_id`, partición, estrato, primario, cita del primario, edad, cita de la edad, densidades, y una columna vacía `ok_rubén`. Rubén solo tiene que confirmar o corregir.
5. **Orden (rápido, sin modelos).** Mueve las copias versionadas antiguas de `scripts/discovery/` (`*_vNN*.py`, `*_candidate.py`, `README_*_vNN.md` y sus tests) a `archivo/scripts_historicos/`, sin borrarlas. Deja solo la versión vigente de cada script. Comprueba que los tests de los scripts vigentes siguen pasando.
6. **Memoria.** Añade a `memoria/main.tex` un apartado breve de metodología de selección de casos (fuente, cribado, densidad, estratificación y partición).
7. Actualiza `ESTADO_TFG.md` (menos de 40 líneas), avísame con un resumen corto y **para**.

## Qué NO hacer

- No generar documentos todavía.
- No tocar el perfilador.
- No mirar los casos de test más allá de la clasificación de primario y edad.
