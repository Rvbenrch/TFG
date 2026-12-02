"""Control determinista de coherencia entre la categoría de primario que devuelve el LLM
y la cita textual que el propio LLM aporta (cita_primario).

El control compara la categoría con términos anatómicos de la cita sin coste de LLM.
No sustituye la revisión de la cita contra el texto fuente ni determina por sí solo
si un órgano citado corresponde al tumor primario o a una metástasis.

Uso: python check_primary_consistency.py ENTRADA.csv SALIDA.csv
La entrada necesita columnas case_id, primario (o estrato_asignado) y cita_primario.
"""
import csv, re, sys, unicodedata

def norm(s):
    s = unicodedata.normalize("NFD", s or "")
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()

PATTERNS = {
    "breast": r"\bmama\b|mamari|\bbreast\b|ductal infiltrante|lobulillar",
    "lung": r"pulmon|pulmonar|broncogen|microcitico|\bnsclc\b|\bsclc\b",
    "colorectal": r"\bcolon\b|colorrect|\brecto\b|rectal\b|\bciego\b|sigma|sigmoide|colonico|\bunion rectosigm",
}
# órganos que NO son de los tres estratos principales: si aparecen, la cita apunta a 'other'
OTHER = (r"ovario|pancrea|colangio|via biliar|vesicula|higado|hepatocel|gastric|estomago|esofag|"
         r"prostat|vejiga|urotel|renal|rinon|tiroid|melanom|sarcom|linfom|leucem|mieloma|"
         r"cervix|cuello uterino|endometr|utero|testic|germinal|glioblast|glioma|cerebr|"
         r"faring|laring|cavidad oral|lengua|parotid|timo|timoma|mesotel|neuroendocr|"
         r"intestino delgado|ileon|yeyun|duoden|apendic|anal\b|canal anal")

def keyword_stratum(cita):
    t = norm(cita)
    hits = [k for k, p in PATTERNS.items() if re.search(p, t)]
    other = bool(re.search(OTHER, t))
    if len(hits) == 1 and not other:
        return hits[0], "ok"
    if not hits and other:
        return "other", "ok"
    if not hits and not other:
        return "", "sin_organo_en_cita"
    return "", "ambigua:" + "+".join(hits + (["other"] if other else []))

def main(src, dst):
    rows = list(csv.DictReader(open(src, encoding="utf-8-sig")))
    out = []
    for r in rows:
        llm = (r.get("primario") or r.get("estrato_asignado") or "").strip().lower()
        llm_s = llm if llm in PATTERNS else "other"
        kw, status = keyword_stratum(r.get("cita_primario", ""))
        if status != "ok":
            verdict = "REVISAR_" + status
        elif kw == llm_s:
            verdict = "COHERENTE"
        else:
            verdict = f"DISCORDANTE_llm={llm_s}_cita={kw}"
        r2 = dict(r); r2["estrato_por_cita"] = kw; r2["control_coherencia"] = verdict
        out.append(r2)
    with open(dst, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
    bad = [r for r in out if r["control_coherencia"] != "COHERENTE"]
    print(f"{len(out)} filas; {len(bad)} no coherentes")
    for r in bad:
        print(r["case_id"], r["control_coherencia"], "|", r.get("cita_primario", "")[:90])

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
