"""Extractor de fichas de hechos atómicos (reference-facts-v1) con cualquier backend de generate_documents.

Motivo: el perfilador de 11–15 campos con ≤3 citas por campo solo cubre ~49 % de los hechos de las
fichas de referencia (62 % de los críticos) en los 10 casos dev (Gemini 3.1 flash-lite, 2026-12-03).
Este extractor pide una lista exhaustiva de hechos atómicos con cita literal; las citas se verifican
contra el texto y se calculan offsets. Los hechos con cita no encontrada se marcan status=unverified.

Uso:
  python extract_facts.py --cases cc_onco925,... --model ollama:qwen2.5:7b \
      --cantemist-zip ../data/discovery/spanish_cantemist/cantemist.zip --out-dir ../data/facts/dev_v1/extractor_v1_qwen
  --strata-json opcional: {"cc_onco925":"lung",...}
Escribe al final (o al fallar) una línea en --notice-file si se indica.
"""
from __future__ import annotations
import argparse, hashlib, json, re, sys, time
from datetime import datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_documents import call_model, load_cantemist, ROOT  # noqa: E402

CRIT_TREAT = {"surgery", "chemotherapy", "radiotherapy", "targeted", "immunotherapy", "hormonal", "neoadjuvant", "adjuvant", "maintenance", "clinical_trial"}
def is_critical(field: str) -> bool:
    if field in ("patient.age", "patient.sex", "outcome", "response", "metastasis.sites", "diagnosis.secondary", "evolution.recurrence", "evolution.progression"): return True
    if field.startswith(("tumor.", "biomarker.")): return True
    return field.startswith("treatment.") and field.split(".")[1] in CRIT_TREAT

def locate(t: str, q: str):
    i = t.find(q)
    if i >= 0: return i, i + len(q)
    m = re.search(re.escape(q.strip()).replace("\\ ", "\\s+"), t)
    return (m.start(), m.end()) if m else (None, None)

def parse_json(s):
    s = re.sub(r"^```(?:json)?|```$", "", s.strip(), flags=re.M).strip()
    return json.loads(s[s.find("{"): s.rfind("}") + 1])

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cases", required=True); ap.add_argument("--model", required=True)
    ap.add_argument("--cantemist-zip", required=True); ap.add_argument("--out-dir", required=True)
    ap.add_argument("--strata-json"); ap.add_argument("--notice-file")
    a = ap.parse_args()
    out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    strata = json.loads(Path(a.strata_json).read_text(encoding="utf-8")) if a.strata_json else {}
    prompt = (ROOT / "prompts/extractor_hechos_v1.txt").read_text(encoding="utf-8")
    texts = load_cantemist(Path(a.cantemist_zip)); ok = err = 0
    try:
        for cid in a.cases.split(","):
            if (out / f"{cid}.json").exists(): ok += 1; continue
            t = texts[cid]; t0 = time.time()
            try:
                raw, usage = call_model(a.model, "Respondes solo con JSON válido.", prompt + t, max_tokens=8192)
                items = parse_json(raw)["hechos"]
            except Exception as e:
                err += 1
                (out / f"{cid}.error.txt").write_text(f"{type(e).__name__}: {e}", encoding="utf-8"); continue
            facts = []
            for n, h in enumerate(items, 1):
                s, e = locate(t, str(h.get("cita", "")))
                field = str(h.get("campo", "")).strip()
                facts.append({"fact_id": f"{cid}_X{n:02d}", "field": field, "value": str(h.get("valor", "")),
                              "status": "present" if s is not None else "unverified", "critical": is_critical(field),
                              "evidence": {"quote": t[s:e] if s is not None else h.get("cita"), "start": s, "end": e, "literal_verified": s is not None}})
            doc = {"schema_version": "reference-facts-v1", "case_id": cid, "stratum": strata.get(cid, ""), "extractor": a.model,
                   "prompt": "extractor_hechos_v1", "source_sha256": hashlib.sha256(t.encode("utf-8")).hexdigest(),
                   "elapsed_seconds": round(time.time() - t0, 1), "usage": usage, "n_facts": len(facts),
                   "n_unverified": sum(f["status"] == "unverified" for f in facts), "facts": facts}
            (out / f"{cid}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
            ok += 1; print(cid, len(facts), "hechos", doc["n_unverified"], "sin verificar", flush=True)
    finally:
        if a.notice_file:
            with open(a.notice_file, "a", encoding="utf-8") as f:
                f.write(f"{datetime.now().strftime('%Y-%m-%dT%H:%M')} | extract_facts {a.model} | terminado | {ok} ok, {err} errores | {out}\n")

if __name__ == "__main__":
    main()
