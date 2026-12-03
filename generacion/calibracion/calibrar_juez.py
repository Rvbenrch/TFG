"""Calibración del juez con las etiquetas de referencia (Claude, sin revisión humana) del smoke v1 (T1).
v2: admite varios --judge-jsonl y claves por generador (columna `modelo`; clave de errores case|strategy|modelo).
Si falta `modelo` se asume ollama:qwen2.5:7b (formato v1). Los documentos del mismo
familia que el juez no se juzgan y cuentan como pares faltantes.

Uso:
  python calibrar_juez.py --judge-jsonl data/generation/smoke_v1/eval_juez_<modelo>_T1.jsonl \
      --human-coverage ETIQUETAS_HUMANAS_COBERTURA_T1_smoke_v1.csv \
      --human-errors INVENCIONES_HUMANAS_T1_smoke_v1.json --out calibracion_<modelo>.json
Salida: kappa de Cohen y acuerdo en cobertura (global y críticos), matriz de confusión,
recall del juez sobre los errores humanos (invenciones/contradicciones) y nº de afirmaciones que el juez
marca como no respaldadas o contradichas.
"""
import argparse, csv, json
from collections import Counter

def kappa(a, b):
    n = len(a); labs = sorted(set(a) | set(b))
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(l) / n) * (b.count(l) / n) for l in labs)
    return (round((po - pe) / (1 - pe), 3) if pe < 1 else 1.0), round(po, 3)

ap = argparse.ArgumentParser()
ap.add_argument("--judge-jsonl", required=True, nargs="+"); ap.add_argument("--human-coverage", required=True)
ap.add_argument("--human-errors", required=True); ap.add_argument("--out", required=True)
a = ap.parse_args()
judge = {}
QWEN = "ollama:qwen2.5:7b"
for fn in a.judge_jsonl:
    for l in open(fn, encoding="utf-8"):
        r = json.loads(l)
        if r.get("doc_type") == "T1" and r.get("status", "ok") == "ok": judge[(r["case_id"], r["strategy"], r.get("model", QWEN))] = r
hum = list(csv.DictReader(open(a.human_coverage, encoding="utf-8-sig"), delimiter=";"))
res = {"judge_file": a.judge_jsonl, "docs_judged": len(judge), "errors": {}}
pairs, pairs_c, conf, missing = [], [], Counter(), 0
for h in hum:
    r = judge.get((h["case_id"], h["strategy"], h.get("modelo") or QWEN))
    if not r or "coverage" not in r: missing += 1; continue
    j = r["coverage"]["labels"].get(h["fact_id"], "SIN_ETIQUETA")
    pairs.append((j, h["etiqueta_humano"])); conf[(h["etiqueta_humano"], j)] += 1
    if h["critico"] == "1": pairs_c.append((j, h["etiqueta_humano"]))
if pairs:
    k, po = kappa([p[0] for p in pairs], [p[1] for p in pairs]); res["coverage"] = {"n": len(pairs), "kappa": k, "acuerdo": po}
    if pairs_c:
        k, po = kappa([p[0] for p in pairs_c], [p[1] for p in pairs_c]); res["coverage_critical"] = {"n": len(pairs_c), "kappa": k, "acuerdo": po}
    res["confusion_humano_vs_juez"] = {f"{h}->{j}": n for (h, j), n in sorted(conf.items())}
res["coverage_missing_pairs"] = missing
errs = json.load(open(a.human_errors, encoding="utf-8")); hit = tot = 0; flagged_total = 0
for key, lst in errs.items():
    if key.startswith("_"): continue
    parts = key.split("|"); c, s = parts[0], parts[1]; m = parts[2] if len(parts) > 2 else QWEN
    r = judge.get((c, s, m))
    if not r: res["errors"][key] = {"no_juzgado": True}; continue
    claims = (r or {}).get("claims", {}).get("claims", [])
    bad = [x for x in claims if x.get("etiqueta") in ("no_respaldada", "contradicha")]
    flagged_total += len(bad)
    det = []
    for e in lst:
        tot += 1
        found = any(any(k.lower() in json.dumps(x, ensure_ascii=False).lower() for k in e["claves"]) for x in bad)
        hit += found; det.append({"error": e["error"], "detectado": found})
    res["errors"][key] = {"detalle": det, "juez_marcadas": len(bad), "juez_total": len(claims)}
res["human_error_recall"] = {"detectados": hit, "total": tot, "recall": round(hit / tot, 3) if tot else None}
res["judge_flagged_claims"] = flagged_total
res["docs_with_human_labels_judged"] = len({(h["case_id"], h["strategy"], h.get("modelo") or QWEN) for h in hum} & set(judge))
json.dump(res, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in res.items() if k != "errors"}, ensure_ascii=False, indent=1))
