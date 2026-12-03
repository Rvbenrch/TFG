"""Generación de documentos clínicos sintéticos a partir de fichas de hechos (reference-facts-v1).

Diseño (REORIENTACION_TFG §3.3): mismos casos, misma ficha, misma plantilla y temperature=0
para todas las combinaciones modelo × estrategia × tipo de documento.

Backends (claves SOLO por variables de entorno, nunca en archivos):
  ollama:<modelo>      -> http://localhost:11434 (local)
  gemini:<modelo>      -> GEMINI_API_KEY
  openai:<modelo>      -> OPENAI_API_KEY
  anthropic:<modelo>   -> ANTHROPIC_API_KEY
  mistral:<modelo>     -> MISTRAL_API_KEY
  groq:<modelo>        -> GROQ_API_KEY (nivel gratuito)
  openrouter:<modelo>  -> OPENROUTER_API_KEY (modelos :free)

Estrategias:
  zero  : plantilla + ficha.
  few   : plantilla + k pares (ficha de un caso dev, texto original CANTEMIST de ese caso) + ficha.
          Los ejemplos son siempre casos dev distintos del caso a generar (nunca test).
  rag   : plantilla + fragmentos recuperados por TF-IDF (coseno) del mismo estrato entre casos
          CANTEMIST de un pool que EXCLUYE la muestra (dev+test+reservas) + ficha.

Uso (ejemplo, smoke test):
  python generate_documents.py --facts-dir fichas_dev_v1 --cases cc_onco925,cc_onco862 \
     --models ollama:qwen2.5:7b,gemini:gemini-2.5-flash --strategies zero,few,rag --doc-types T1 \
     --cantemist-zip data/discovery/spanish_cantemist/cantemist.zip --exclude-ids sample_ids.txt \
     --out runs/smoke_v1.jsonl
Reanudable: se saltan combinaciones ya presentes con status ok en el JSONL.
"""
from __future__ import annotations
import argparse, hashlib, json, math, os, re, sys, time, urllib.request, urllib.error, zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TEMPLATES = {"T1": "T1_informe_clinico_v1.md", "T2": "T2_nota_consulta_v1.md", "T3": "T3_informe_anatomia_patologica_v1.md"}
STRATEGY_PROMPTS = {"zero": "user_zero_shot_v1.txt", "few": "user_few_shot_v1.txt", "rag": "user_rag_v1.txt"}
PROMPT_VERSION = "generador-v1"

def read(p: Path) -> str: return p.read_text(encoding="utf-8")
def sha(s: str) -> str: return hashlib.sha256(s.encode("utf-8")).hexdigest()

def ficha_text(doc: dict) -> str:
    lines = []
    for f in doc["facts"]:
        if f.get("status", "present") != "present": continue
        lines.append(f"- {f['field']}: {f['value']}")
    return "\n".join(lines)

# ---------------- backends ----------------
def _post(url, payload, headers, timeout=900):
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))

OPENAI_COMPAT = {  # backends con API compatible con OpenAI; clave siempre por variable de entorno
    "openai": ("OPENAI_API_KEY", "https://api.openai.com/v1/chat/completions"),
    "mistral": ("MISTRAL_API_KEY", "https://api.mistral.ai/v1/chat/completions"),
    "groq": ("GROQ_API_KEY", "https://api.groq.com/openai/v1/chat/completions"),
    "openrouter": ("OPENROUTER_API_KEY", "https://openrouter.ai/api/v1/chat/completions"),
}

THINKING_MODELS = {"qwen3", "deepseek-r1", "magistral"}

def call_model(spec: str, system: str, user: str, max_tokens: int = 2048) -> tuple[str, dict]:
    backend, model = spec.split(":", 1)
    if backend == "ollama":
        host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
        body = {"model": model, "stream": False, "options": {"temperature": 0, "num_predict": max_tokens, "seed": 20261202, "num_ctx": 8192},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        if model.split(":")[0] in THINKING_MODELS: body["think"] = False  # sin razonamiento visible (qwen3, deepseek-r1)
        r = _post(f"{host}/api/chat", body, {})
        text = re.sub(r"<think>.*?</think>\s*", "", r["message"]["content"], flags=re.S)
        return text, {"prompt_tokens": r.get("prompt_eval_count"), "output_tokens": r.get("eval_count")}
    if backend == "gemini":
        key = os.environ["GEMINI_API_KEY"]
        r = _post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                  {"systemInstruction": {"parts": [{"text": system}]}, "contents": [{"role": "user", "parts": [{"text": user}]}],
                   "generationConfig": {"temperature": 0, "maxOutputTokens": max_tokens}}, {"x-goog-api-key": key})
        text = "".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"])
        u = r.get("usageMetadata", {})
        return text, {"prompt_tokens": u.get("promptTokenCount"), "output_tokens": u.get("candidatesTokenCount")}
    if backend in OPENAI_COMPAT:
        env, url = OPENAI_COMPAT[backend]
        key = os.environ[env]
        r = _post(url, {"model": model, "temperature": 0, "max_tokens": max_tokens,
                        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}, {"Authorization": f"Bearer {key}"})
        u = r.get("usage", {})
        return r["choices"][0]["message"]["content"], {"prompt_tokens": u.get("prompt_tokens"), "output_tokens": u.get("completion_tokens")}
    if backend == "anthropic":
        key = os.environ["ANTHROPIC_API_KEY"]
        r = _post("https://api.anthropic.com/v1/messages", {"model": model, "max_tokens": max_tokens, "temperature": 0, "system": system,
                  "messages": [{"role": "user", "content": user}]}, {"x-api-key": key, "anthropic-version": "2023-06-01"})
        u = r.get("usage", {})
        return "".join(b.get("text", "") for b in r["content"] if b.get("type") == "text"), {"prompt_tokens": u.get("input_tokens"), "output_tokens": u.get("output_tokens")}
    raise ValueError(f"backend desconocido: {backend}")

# ---------------- CANTEMIST helpers ----------------
def load_cantemist(zip_path: Path) -> dict[str, str]:
    texts = {}
    with zipfile.ZipFile(zip_path) as z:
        for n in z.namelist():
            m = re.search(r"cantemist-norm/(cc_onco\d+)\.txt$", n)
            if m: texts[m.group(1)] = z.read(n).decode("utf-8")
    return texts

TOK = re.compile(r"[a-záéíóúüñ0-9]+", re.I)
def toks(s): return [t.lower() for t in TOK.findall(s) if len(t) > 2]

class TfIdf:
    def __init__(self, docs: dict[str, str]):
        self.ids = list(docs); self.df = Counter()
        tfs = {}
        for i in self.ids:
            c = Counter(toks(docs[i])); tfs[i] = c; self.df.update(c.keys())
        self.n = len(self.ids); self.vecs = {i: self._vec(tfs[i]) for i in self.ids}
    def _vec(self, c):
        v = {t: (1 + math.log(f)) * math.log((1 + self.n) / (1 + self.df.get(t, 0))) for t, f in c.items()}
        nrm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {t: x / nrm for t, x in v.items()}
    def query(self, text, k):
        q = self._vec(Counter(toks(text)))
        sc = [(sum(q.get(t, 0) * x for t, x in self.vecs[i].items()), i) for i in self.ids]
        return [i for s, i in sorted(sc, reverse=True)[:k]]

STRATUM_RE = {"breast": r"\bmama\b|mamari", "lung": r"pulm[oó]n|pulmonar", "colorectal": r"\bcolon\b|\brecto\b|colorrectal|\bciego\b|sigma"}
def guess_stratum(text):
    head = text[:3000].lower()
    hits = [s for s, p in STRATUM_RE.items() if re.search(p, head)]
    return hits[0] if len(hits) == 1 else "other"

# ---------------- main ----------------
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--facts-dir", required=True); ap.add_argument("--cases", required=True)
    ap.add_argument("--models", required=True); ap.add_argument("--strategies", default="zero,few,rag")
    ap.add_argument("--doc-types", default="T1"); ap.add_argument("--out", required=True)
    ap.add_argument("--cantemist-zip", required=True); ap.add_argument("--exclude-ids", help="txt con case_ids excluidos del pool RAG (muestra completa)")
    ap.add_argument("--few-k", type=int, default=2); ap.add_argument("--rag-k", type=int, default=2); ap.add_argument("--rag-chars", type=int, default=1500)
    ap.add_argument("--dev-ids", help="ids dev para ejemplos few-shot (por defecto, todas las fichas de --facts-dir)")
    ap.add_argument("--pause", type=float, default=2.0)
    a = ap.parse_args()
    if "rag" in a.strategies.split(",") and not a.exclude_ids:
        sys.exit("ERROR: la estrategia rag exige --exclude-ids con TODOS los casos de la muestra (dev+test+reservas) para no filtrar casos de test al contexto.")

    facts_dir = Path(a.facts_dir); fichas = {p.stem: json.loads(read(p)) for p in facts_dir.glob("cc_onco*.json")}
    texts = load_cantemist(Path(a.cantemist_zip))
    system = read(ROOT / "prompts/system_generador_v1.txt")
    dev_ids = a.dev_ids.split(",") if a.dev_ids else sorted(fichas)
    excl = set(dev_ids) | set(fichas)
    if a.exclude_ids: excl |= set(Path(a.exclude_ids).read_text(encoding="utf-8").split())
    pool = {i: t for i, t in texts.items() if i not in excl}
    pool_by_stratum: dict[str, dict] = {}
    for i, t in pool.items(): pool_by_stratum.setdefault(guess_stratum(t), {})[i] = t
    indexes = {}

    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        for l in out.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(l)
                if r.get("status") == "ok": done.add((r["case_id"], r["model"], r["strategy"], r["doc_type"]))
            except Exception: pass

    for cid in a.cases.split(","):
        doc = fichas[cid]; ficha = ficha_text(doc); stratum = doc.get("stratum", "other")
        for dt in a.doc_types.split(","):
            plantilla = read(ROOT / "plantillas" / TEMPLATES[dt])
            for strat in a.strategies.split(","):
                tpl = read(ROOT / "prompts" / STRATEGY_PROMPTS[strat]); ctx = {}
                if strat == "zero":
                    user = tpl.format(plantilla=plantilla, ficha=ficha)
                elif strat == "few":
                    cands = [d for d in dev_ids if d != cid and d in fichas]
                    same = [d for d in cands if fichas[d].get("stratum") == stratum]
                    ex_ids = (same + [d for d in cands if d not in same])[: a.few_k]
                    ej = "\n\n".join(f"### Ejemplo {n}\nFICHA:\n{ficha_text(fichas[e])}\n\nDOCUMENTO:\n{texts[e].strip()}" for n, e in enumerate(ex_ids, 1))
                    user = tpl.format(plantilla=plantilla, n_ejemplos=len(ex_ids), ejemplos=ej, ficha=ficha); ctx["few_shot_ids"] = ex_ids
                else:
                    if stratum not in indexes: indexes[stratum] = TfIdf(pool_by_stratum.get(stratum) or pool)
                    rid = indexes[stratum].query(ficha, a.rag_k)
                    frag = "\n\n".join(f"### Fragmento {n} ({r})\n{pool[r][: a.rag_chars].strip()}" for n, r in enumerate(rid, 1))
                    user = tpl.format(plantilla=plantilla, fragmentos=frag, ficha=ficha); ctx["rag_ids"] = rid
                for spec in a.models.split(","):
                    key = (cid, spec, strat, dt)
                    if key in done: continue
                    rec = {"case_id": cid, "stratum": stratum, "model": spec, "strategy": strat, "doc_type": dt,
                           "prompt_version": PROMPT_VERSION, "template": TEMPLATES[dt], "temperature": 0,
                           "facts_sha256": sha(ficha), "prompt_sha256": sha(system + "\n" + user), **ctx,
                           "started_at_utc": datetime.now(timezone.utc).isoformat()}
                    t0 = time.time()
                    try:
                        text, usage = call_model(spec, system, user)
                        rec.update(status="ok", text=text.strip(), usage=usage)
                    except Exception as e:
                        detail = e.read().decode("utf-8", "replace")[:500] if isinstance(e, urllib.error.HTTPError) else ""
                        rec.update(status="error", error=f"{type(e).__name__}: {e} {detail}")
                    rec["elapsed_seconds"] = round(time.time() - t0, 2)
                    with out.open("a", encoding="utf-8") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    print(f"{cid} {dt} {strat} {spec}: {rec['status']} ({rec['elapsed_seconds']} s)", flush=True)
                    if not spec.startswith("ollama:"): time.sleep(a.pause)

if __name__ == "__main__":
    main()
