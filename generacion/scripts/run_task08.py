"""TAREA 08: ampliación de la calibración del juez (20+ documentos) y más modelos locales.

Se lanza oculto en segundo plano desde la raíz del repo TFG:  python generacion/scripts/run_task08.py
Espera a que termine la cadena local de la TAREA 07 (data/analysis/task07_chain/local.done o PID
de local.pid inexistente) para no competir por la CPU. Sin claves en ficheros: GEMINI_API_KEY se toma
del entorno o, en Windows, de la variable de usuario (registro) y solo se pasa al proceso hijo.
Avisos en AVISOS_CLAUDE.md (una línea por paso, también si falla). Logs en data/analysis/task08_chain/.

Bloques
  A  espera a la TAREA 07
  B  descargas nuevas (familias distintas, <= 9 GB, deja >= 15 GB libres)
  C  jueces locales sobre los 14 T1 de Gemini + calibración v2 (20 documentos etiquetados)
  D  (hilo paralelo, red) juez Gemini sobre todos los T1 locales generados  -> calibración v2 Gemini
  E  generación de contraste con los modelos nuevos (5 casos dev; T1 zero/few/rag; T2,T3 zero)
  F  juez Gemini sobre los T1 de E (en el mismo hilo de D, al final)
"""
from __future__ import annotations
import datetime as dt, json, os, shutil, subprocess, sys, threading, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
os.chdir(ROOT)
PY = sys.executable
LOG = ROOT / "data/analysis/task08_chain"; LOG.mkdir(parents=True, exist_ok=True)
T7 = ROOT / "data/analysis/task07_chain"
SM = ROOT / "data/generation/smoke_v1"
CAL = ROOT / "generacion/calibracion"
FACTS = "data/facts/dev_v1_reference"
ZIP = "data/discovery/spanish_cantemist/cantemist.zip"
EXCL = "generacion/EXCLUIR_POOL_RAG_v1.txt"
CASES = "cc_onco925,cc_onco862,cc_onco33,cc_onco1282,cc_onco30"   # mismos 5 casos que Gemini en la TAREA 07
HUMAN_COV = CAL / "ETIQUETAS_HUMANAS_COBERTURA_T1_v2.csv"
HUMAN_ERR = CAL / "INVENCIONES_HUMANAS_T1_v2.json"
LOCAL_JUDGES = ["llama3.1:8b", "mistral-nemo:12b", "aya-expanse:8b", "gemma2:9b"]   # gemma2 no juzga Gemini (misma familia)
NEW_MODELS = [  # (nombre, GB aprox., familia/organización)
    ("qwen3:8b", 5.2, "Alibaba, versión nueva"), ("granite3.3:8b", 4.9, "IBM"), ("phi4-mini:3.8b", 2.5, "Microsoft"),
    ("olmo2:7b", 4.5, "AI2, totalmente abierto"), ("falcon3:7b", 4.6, "TII"), ("exaone3.5:7.8b", 4.8, "LG"),
    ("medgemma:4b", 3.3, "Google, variante médica"), ("ministral-3:8b", 6.0, "Mistral, generación nueva"),
]
lock = threading.Lock()

def now(): return dt.datetime.now().astimezone().isoformat(timespec="seconds")

def aviso(paso, estado, detalle=""):
    with lock, open(ROOT / "AVISOS_CLAUDE.md", "a", encoding="utf-8") as f:
        f.write(f"{now()} | TAREA 08 {paso} | {estado} | {detalle}\n")

def tag(m): return m.replace(":", "_").replace("/", "_")

def env_with_gemini():
    env = dict(os.environ)
    if not env.get("GEMINI_API_KEY") and os.name == "nt":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                env["GEMINI_API_KEY"] = winreg.QueryValueEx(k, "GEMINI_API_KEY")[0]
        except OSError:
            pass
    return env

def run(name, args, env=None):
    t0 = time.time()
    with open(LOG / f"{name}.stdout.log", "a", encoding="utf-8") as o, open(LOG / f"{name}.stderr.log", "a", encoding="utf-8") as e:
        rc = subprocess.call(args, stdout=o, stderr=e, env=env or os.environ, cwd=ROOT,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return rc, round(time.time() - t0, 1)

def jsonl(p):
    p = Path(p)
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []

def calibrate(name, judge_files):
    files = [str(f) for f in judge_files if Path(f).exists()]
    if not files: aviso(f"calibracion_v2 {name}", "omitido", "sin ficheros de juez"); return
    out = SM / f"calibracion_v2_{name}.json"
    rc, s = run(f"cal_{name}", [PY, str(CAL / "calibrar_juez.py"), "--judge-jsonl", *files,
                                "--human-coverage", str(HUMAN_COV), "--human-errors", str(HUMAN_ERR), "--out", str(out)])
    try:
        r = json.loads(out.read_text(encoding="utf-8"))
        aviso(f"calibracion_v2 {name}", "resultado",
              f"docs={r.get('docs_with_human_labels_judged')}; kappa={r.get('coverage', {}).get('kappa')}; "
              f"kappa_crit={r.get('coverage_critical', {}).get('kappa')}; acuerdo={r.get('coverage', {}).get('acuerdo')}; "
              f"recall_errores={r.get('human_error_recall', {}).get('recall')}; pares={r.get('coverage', {}).get('n')}")
    except Exception as ex:
        aviso(f"calibracion_v2 {name}", "fallido", f"rc={rc}; {type(ex).__name__}")

def judge(name, gen_file, judge_spec, out, env=None):
    rc, s = run(name, [PY, "generacion/scripts/evaluate_documents.py", "--generations", str(gen_file), "--facts-dir", FACTS,
                       "--cantemist-zip", ZIP, "--judge", judge_spec, "--doc-types", "T1", "--out", str(out)], env)
    recs = [r for r in jsonl(out) if r["model"] in {g["model"] for g in jsonl(gen_file)}]
    ok = sum("coverage" in r for r in recs); err = sum("judge_error" in r for r in recs)
    secs = [r["judge_seconds"] for r in recs if "judge_seconds" in r]
    aviso(f"juez {judge_spec} sobre {Path(gen_file).name}", "terminado" if rc == 0 else "fallido",
          f"rc={rc}; juzgados={ok}; errores={err}; s/doc={round(sum(secs)/len(secs),1) if secs else 'NA'}; total={s} s")

# ---------- A
def wait_task07():
    pidf = T7 / "local.pid"
    while not (T7 / "local.done").exists():
        if pidf.exists():
            pid = pidf.read_text().strip()
            alive = subprocess.run(["tasklist", "/FI", f"PID eq {pid}"], capture_output=True, text=True).stdout
            if pid not in alive: break
        time.sleep(120)
    aviso("A espera", "terminado", "cadena local de la TAREA 07 finalizada; empieza la TAREA 08")

# ---------- B
def pulls():
    model_dir = Path(os.environ.get("OLLAMA_MODELS", Path.home() / ".ollama/models"))
    have = subprocess.run(["ollama", "list"], capture_output=True, text=True).stdout
    got = []
    for m, gb, fam in NEW_MODELS:
        if m in have: got.append(m); continue
        free = shutil.disk_usage(model_dir if model_dir.exists() else Path.home()).free / 1e9
        if free - gb < 15: aviso(f"pull {m}", "omitido", f"disco: {free:.1f} GB libres"); continue
        rc, s = run(f"pull_{tag(m)}", ["ollama", "pull", m])
        aviso(f"pull {m}", "terminado" if rc == 0 else "fallido", f"{fam}; rc={rc}; {s} s")
        if rc == 0: got.append(m)
    (LOG / "ollama_list.txt").write_text(subprocess.run(["ollama", "list"], capture_output=True, text=True).stdout, encoding="utf-8")
    return got

# ---------- C
def local_judges():
    gem = SM / "gen_gemini25flash.jsonl"
    for m in LOCAL_JUDGES:
        if m not in subprocess.run(["ollama", "list"], capture_output=True, text=True).stdout: continue
        if not m.startswith("gemma"):
            judge(f"judge_{tag(m)}_gemT1", gem, f"ollama:{m}", SM / f"eval_juez_{tag(m)}_gemT1.jsonl")
        calibrate(tag(m), [SM / f"eval_juez_{tag(m)}_T1.jsonl", SM / f"eval_juez_{tag(m)}_gemT1.jsonl",
                           SM / f"eval_juez_{m.replace(':', '')}_T1.jsonl"])

# ---------- D/F (hilo de red)
def gemini_thread(stop_evt):
    env = env_with_gemini()
    if not env.get("GEMINI_API_KEY"): aviso("D juez Gemini", "fallido", "GEMINI_API_KEY no disponible"); return
    out = SM / "eval_juez_gemini25flash_locT1.jsonl"
    seen = set()
    while True:
        last = stop_evt.is_set()
        for g in sorted(SM.glob("gen_*.jsonl")):
            if "gemini" in g.name or "gemma" in g.name or (g.name in seen and not last): continue
            if g.name in ("gen_qwen.jsonl", "gen_qwen_T2T3.jsonl"): continue   # ya juzgados en G3
            if not last and time.time() - g.stat().st_mtime < 600: continue   # aún se está escribiendo
            judge(f"judge_gemini_{g.stem}", g, "gemini:gemini-2.5-flash", out, env); seen.add(g.name)
        if last: break
        time.sleep(300)
    calibrate("gemini25flash", [SM / "eval_juez_gemini25flash_T1.jsonl", out])

# ---------- E
def generate(models):
    for m in models:
        out = SM / f"gen_{tag(m)}.jsonl"; spec = f"ollama:{m}"
        base = [PY, "generacion/scripts/generate_documents.py", "--facts-dir", FACTS, "--cases", CASES, "--models", spec,
                "--cantemist-zip", ZIP, "--exclude-ids", EXCL, "--pause", "0", "--out", str(out)]
        rc1, s1 = run(f"gen_{tag(m)}", base + ["--strategies", "zero,few,rag", "--doc-types", "T1"])
        rc2, s2 = run(f"gen_{tag(m)}", base + ["--strategies", "zero", "--doc-types", "T2,T3"])
        recs = [r for r in jsonl(out) if r["model"] == spec]
        ok = [r for r in recs if r.get("status") == "ok"]
        mean = round(sum(r.get("elapsed_seconds", 0) for r in ok) / len(ok), 1) if ok else "NA"
        aviso(f"E generación {m}", "terminado" if ok else "fallido", f"ok={len(ok)}/{len(recs)}; s/doc={mean}; rc={rc1},{rc2}")
        rc, s = run(f"auto_{tag(m)}", [PY, "generacion/scripts/evaluate_documents.py", "--generations", str(out), "--facts-dir", FACTS,
                                       "--cantemist-zip", ZIP, "--no-judge", "--out", str(SM / f"eval_auto_{tag(m)}.jsonl")])

def main():
    aviso("cadena", "iniciada", f"PID {os.getpid()}")
    try:
        wait_task07()
        stop = threading.Event()
        th = threading.Thread(target=gemini_thread, args=(stop,), daemon=False); th.start()
        local_judges()
        new = pulls()
        generate(new)
        stop.set(); th.join()
        aviso("cadena", "terminado", "Ver calibracion_v2_*.json y gen_*.jsonl en data/generation/smoke_v1/")
    except Exception as ex:
        aviso("cadena", "fallido", f"{type(ex).__name__}: {ex}")
    finally:
        (LOG / "task08.done").write_text(now(), encoding="utf-8")

if __name__ == "__main__":
    main()
