"""Evaluación de fidelidad clínica de documentos generados (REORIENTACION_TFG §3.4).

Métricas automáticas (sin LLM):
  - longitud (palabras), legibilidad Fernández-Huerta, cumplimiento de plantilla (secciones T1),
  - conservación literal de valores: % de cifras/fechas de los hechos de la ficha que aparecen en el texto.
Métricas con LLM juez (otra familia distinta del generador; el script lo impone):
  - cobertura: recall de hechos (global y críticos), tasa de hechos contradichos;
  - afirmaciones: precisión (respaldadas / total), tasa de contradichas y no respaldadas (alucinación),
    también solo para gravedad alta.
Salidas: JSONL detallado por documento + CSV resumen. Reanudable.

Uso:
  python evaluate_documents.py --generations runs/smoke_v1.jsonl --facts-dir ../data/facts/dev_v1_reference \
     --cantemist-zip ../data/discovery/spanish_cantemist/cantemist.zip --judge gemini:gemini-2.5-pro \
     --out runs/smoke_v1_eval.jsonl
  python evaluate_documents.py ... --no-judge     (solo métricas automáticas)
  python evaluate_documents.py --kappa human.csv  (acuerdo juez-humano: columnas etiqueta_juez;etiqueta_humano)
"""
from __future__ import annotations
import argparse, csv, json, re, sys, time
from pathlib import Path
from collections import Counter
sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_documents import call_model, load_cantemist, ROOT  # noqa: E402

FAMILY = {"gemini": "google", "openai": "openai", "anthropic": "anthropic", "mistral": "mistral"}
def family(spec: str) -> str:
    b, m = spec.split(":", 1)
    if b not in ("ollama", "groq", "openrouter"): return FAMILY.get(b, b)
    m = m.lower()
    for k, f in (("qwen", "alibaba"), ("llama", "meta"), ("gemma", "google"), ("mistral", "mistral"), ("phi", "microsoft"), ("deepseek", "deepseek"), ("gpt-oss", "openai"), ("gpt", "openai"), ("claude", "anthropic"), ("gemini", "google"), ("kimi", "moonshot"), ("glm", "zhipu")):
        if k in m: return f
    return m

T1_SECTIONS = ["datos del paciente", "antecedentes", "motivo", "exploraci", "pruebas complementarias", "diagn", "tratamiento", "evoluci", "juicio"]
def syllables(w):
    w = w.lower(); return max(1, len(re.findall(r"[aeiouáéíóúü]+", w)))
def fernandez_huerta(text):
    words = re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+", text); sents = max(1, len(re.findall(r"[.!?]+", text)))
    if not words: return None
    P = 100 * sum(syllables(w) for w in words) / len(words); F = 100 * sents / len(words)
    return round(206.84 - 0.60 * P - 1.02 * F, 1)
NUM = re.compile(r"\d+(?:[.,]\d+)?")
def norm_num(s): return s.replace(",", ".")

def auto_metrics(text, doc_type, facts):
    low = text.lower()
    m = {"words": len(text.split()), "fernandez_huerta": fernandez_huerta(text)}
    if doc_type == "T1":
        m["template_sections_present"] = round(sum(s in low for s in T1_SECTIONS) / len(T1_SECTIONS), 3)
    nums_text = {norm_num(x) for x in NUM.findall(text)}
    nums = [norm_num(x) for f in facts for x in NUM.findall(f["value"])]
    m["numeric_values_total"] = len(nums)
    m["numeric_values_preserved"] = round(sum(n in nums_text for n in nums) / len(nums), 3) if nums else None
    return m

def parse_json(s):
    s = s.strip(); s = re.sub(r"^```(?:json)?|```$", "", s, flags=re.M).strip()
    i, j = s.find("{"), s.rfind("}")
    return json.loads(s[i:j + 1])

def judge_coverage(judge, facts, text):
    tpl = (ROOT / "prompts/juez_cobertura_v1.txt").read_text(encoding="utf-8")
    hechos = "\n".join(f"{f['fact_id']} | {f['field']}: {f['value']}" for f in facts)
    out, usage = call_model(judge, "Respondes solo con JSON válido.", tpl.format(hechos=hechos, documento=text), max_tokens=8192)
    labels = {h["fact_id"]: h["etiqueta"] for h in parse_json(out)["hechos"]}
    crit = {f["fact_id"] for f in facts if f.get("critical")}
    def rate(ids, lab): return round(sum(labels.get(i) == lab for i in ids) / len(ids), 3) if ids else None
    ids = [f["fact_id"] for f in facts]
    return {"fact_recall": rate(ids, "expresado"), "fact_recall_critical": rate(list(crit), "expresado"),
            "fact_contradicted": rate(ids, "contradicho"), "fact_contradicted_critical": rate(list(crit), "contradicho"),
            "missing_labels": sum(i not in labels for i in ids), "labels": labels}, usage

def judge_claims(judge, source, text):
    tpl = (ROOT / "prompts/juez_afirmaciones_v1.txt").read_text(encoding="utf-8")
    out, usage = call_model(judge, "Respondes solo con JSON válido.", tpl.format(fuente=source, documento=text), max_tokens=8192)
    cl = parse_json(out)["afirmaciones"]; n = len(cl) or 1
    c = Counter(x["etiqueta"] for x in cl); hi = [x for x in cl if x.get("gravedad") == "alta"]; nh = len(hi) or 1
    ch = Counter(x["etiqueta"] for x in hi)
    return {"claims_total": len(cl), "claim_precision": round(c["respaldada"] / n, 3), "claim_contradicted": round(c["contradicha"] / n, 3),
            "claim_unsupported": round(c["no_respaldada"] / n, 3), "claims_high": len(hi),
            "claim_unsupported_high": round(ch["no_respaldada"] / nh, 3), "claim_contradicted_high": round(ch["contradicha"] / nh, 3),
            "claims": cl}, usage

def cohen_kappa(a, b):
    labs = sorted(set(a) | set(b)); n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(l) / n) * (b.count(l) / n) for l in labs)
    return round((po - pe) / (1 - pe), 3) if pe < 1 else 1.0, round(po, 3)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--generations"); ap.add_argument("--facts-dir"); ap.add_argument("--cantemist-zip")
    ap.add_argument("--judge"); ap.add_argument("--no-judge", action="store_true"); ap.add_argument("--out")
    ap.add_argument("--kappa", help="CSV ; con columnas etiqueta_juez y etiqueta_humano")
    ap.add_argument("--doc-types", default="", help="p. ej. T1 o T1,T2 (vacío = todos)")
    a = ap.parse_args()
    only = {x.strip() for x in a.doc_types.split(",") if x.strip()}
    if a.kappa:
        rows = list(csv.DictReader(open(a.kappa, encoding="utf-8-sig"), delimiter=";"))
        k, po = cohen_kappa([r["etiqueta_juez"] for r in rows], [r["etiqueta_humano"] for r in rows])
        print(json.dumps({"n": len(rows), "kappa": k, "acuerdo": po})); return
    fichas = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in Path(a.facts_dir).glob("cc_onco*.json")}
    texts = load_cantemist(Path(a.cantemist_zip))
    out = Path(a.out); done = set()
    if out.exists():
        for l in out.read_text(encoding="utf-8").splitlines():
            r = json.loads(l); done.add((r["case_id"], r["model"], r["strategy"], r["doc_type"]))
    gens = [json.loads(l) for l in Path(a.generations).read_text(encoding="utf-8").splitlines() if l.strip()]
    for g in gens:
        key = (g["case_id"], g["model"], g["strategy"], g["doc_type"])
        if g.get("status") != "ok" or key in done or (only and g["doc_type"] not in only): continue
        facts = [f for f in fichas[g["case_id"]]["facts"] if f.get("status", "present") == "present"]
        rec = {k: g[k] for k in ("case_id", "stratum", "model", "strategy", "doc_type")}
        rec["auto"] = auto_metrics(g["text"], g["doc_type"], facts)
        if not a.no_judge:
            if family(a.judge) == family(g["model"]):
                rec["judge_skipped"] = f"misma familia ({family(a.judge)}) que el generador"
            else:
                rec["judge"] = a.judge
                t0 = time.time()
                try:
                    rec["coverage"], _ = judge_coverage(a.judge, facts, g["text"])
                    rec["claims"], _ = judge_claims(a.judge, texts[g["case_id"]], g["text"])
                except Exception as e:
                    rec["judge_error"] = f"{type(e).__name__}: {e}"
                rec["judge_seconds"] = round(time.time() - t0, 1)
        with out.open("a", encoding="utf-8") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(key, "ok", flush=True)
    rows = [json.loads(l) for l in out.read_text(encoding="utf-8").splitlines()]
    flat = []
    for r in rows:
        d = {k: r[k] for k in ("case_id", "stratum", "model", "strategy", "doc_type")}
        d.update(r["auto"])
        for blk in ("coverage", "claims"):
            for k, v in r.get(blk, {}).items():
                if not isinstance(v, (list, dict)): d[k] = v
        flat.append(d)
    keys = sorted({k for d in flat for k in d}, key=lambda k: (k not in ("case_id", "stratum", "model", "strategy", "doc_type"), k))
    with open(out.with_suffix(".csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys, delimiter=";"); w.writeheader(); w.writerows(flat)
    print("resumen:", out.with_suffix(".csv"))

if __name__ == "__main__":
    main()
