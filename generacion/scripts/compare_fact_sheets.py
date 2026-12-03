"""Compara un extractor con las fichas de referencia por solapamiento de spans de evidencia.

Recall de hechos = hechos de referencia cuyo span de cita se solapa con alguna cita verificada del extractor.
Acepta: (a) JSONL del perfilador (campos con evidence_quotes) o (b) directorio de fichas reference-facts-v1.
Uso: python compare_fact_sheets.py --ref ../data/facts/dev_v1_reference --cand <jsonl|dir> --cantemist-zip ... [--csv out.csv]
"""
import argparse, csv, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_documents import load_cantemist  # noqa: E402

def all_spans(t, q):
    out, i = [], t.find(q)
    while q and i >= 0: out.append((i, i + len(q))); i = t.find(q, i + 1)
    return out

def cand_spans(cand: Path, texts):
    res = {}
    if cand.is_dir():
        for p in cand.glob("cc_onco*.json"):
            d = json.loads(p.read_text(encoding="utf-8"))
            res[d["case_id"]] = [(f["evidence"]["start"], f["evidence"]["end"]) for f in d["facts"] if f["evidence"].get("start") is not None]
    else:
        for l in cand.read_text(encoding="utf-8").splitlines():
            r = json.loads(l); t = texts[r["case_id"]]; sp = []
            for f in r.get("fields", {}).values():
                if f.get("status") == "present":
                    for q in f.get("evidence_quotes", []): sp += all_spans(t, q)
            res[r["case_id"]] = sp
    return res

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ref", required=True); ap.add_argument("--cand", required=True)
    ap.add_argument("--cantemist-zip", required=True); ap.add_argument("--csv")
    a = ap.parse_args(); texts = load_cantemist(Path(a.cantemist_zip))
    refs = {json.loads(p.read_text(encoding="utf-8"))["case_id"]: json.loads(p.read_text(encoding="utf-8")) for p in Path(a.ref).glob("cc_onco*.json")}
    cs = cand_spans(Path(a.cand), texts); rows = []; T = dict(f=0, c=0, k=0, kc=0, q=0, u=0)
    for cid, d in sorted(refs.items()):
        sp = cs.get(cid, []); facts = d["facts"]
        hit = lambda f: any(s < f["evidence"]["end"] and e > f["evidence"]["start"] for s, e in sp)
        c = sum(hit(f) for f in facts); k = [f for f in facts if f["critical"]]; kc = sum(hit(f) for f in k)
        u = sum(any(s < f["evidence"]["end"] and e > f["evidence"]["start"] for f in facts) for s, e in sp)
        rows.append({"case_id": cid, "hechos_ref": len(facts), "recall": round(c / len(facts), 3), "criticos_ref": len(k),
                     "recall_criticos": round(kc / len(k), 3) if k else None, "citas_cand": len(sp), "citas_sobre_ref": u})
        T.update(f=T["f"] + len(facts), c=T["c"] + c, k=T["k"] + len(k), kc=T["kc"] + kc, q=T["q"] + len(sp), u=T["u"] + u)
    for r in rows: print(r)
    print(f"TOTAL recall {T['c']}/{T['f']} = {T['c']/T['f']:.1%}; críticos {T['kc']}/{T['k']} = {T['kc']/T['k']:.1%}; citas del candidato sobre hechos de referencia {T['u']}/{T['q']}")
    if a.csv:
        with open(a.csv, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=";"); w.writeheader(); w.writerows(rows)

if __name__ == "__main__":
    main()
