"""Local smoke chain; select only already installed judges, never pull models."""
import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OPS = ROOT / 'data/analysis/task06_chain'


def choose(names):
    for wanted in ('llama3.1:8b', 'gemma2:9b'):
        if wanted in names:
            return wanted
    for prefix in ('gemma3:', 'mistral:', 'llama3.2:'):
        for name in names:
            if name.startswith(prefix):
                return name
    return None


def notice(status, text):
    stamp = datetime.now(timezone(timedelta(hours=1))).strftime('%Y-%m-%dT%H:%M CET')
    with (ROOT / 'AVISOS_CLAUDE.md').open('a', encoding='utf-8') as f:
        f.write(f'{stamp} | TAREA 06 | {status} | {text}\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--plan', type=Path, required=True)
    a = ap.parse_args()
    OPS.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    results, judge = [], None
    try:
        status = 'fallido'
        try:
            listing = subprocess.run(['ollama', 'list'], capture_output=True, text=True, check=True)
            (OPS / 'ollama_list.txt').write_text(listing.stdout, encoding='utf-8')
            judge = choose([line.split()[0] for line in listing.stdout.splitlines()[1:] if line.split()])
            status = 'terminado'
        finally:
            notice(status, f'Inventario local; JUEZ={judge or "NINGUNO"}; sin descargas. data/analysis/task06_chain/ollama_list.txt')
        plan = json.loads(a.plan.read_text(encoding='utf-8'))
        for step in plan['steps']:
            name, t0 = step['name'], time.monotonic()
            result = {'step': name, 'status': 'fallido'}
            try:
                if step.get('needs_judge') and not judge:
                    result['status'] = 'omitido'
                    continue
                tag = judge.replace(':', '_') if judge else ''
                args = [v.replace('{judge}', judge or '').replace('{tag}', tag) for v in step['args']]
                for flag in ('--models', '--judge'):
                    if flag in args and not args[args.index(flag)+1].startswith('ollama:'):
                        raise ValueError('Commercial APIs forbidden')
                with (OPS / f'{name}.stdout.log').open('w', encoding='utf-8') as out, (OPS / f'{name}.stderr.log').open('w', encoding='utf-8') as err:
                    rc = subprocess.run([sys.executable, *args], cwd=ROOT, stdout=out, stderr=err).returncode
                result.update(returncode=rc, status='terminado' if rc == 0 else 'fallido')
                if rc == 0:
                    path = ROOT / step['output'].replace('{tag}', tag)
                    rows = [json.loads(l) for l in path.read_text(encoding='utf-8').splitlines() if l.strip()]
                    ok = sum(r.get('status') == 'ok' for r in rows) if step.get('generation') else sum(not r.get('judge_error') and not r.get('judge_skipped') for r in rows)
                    result.update(output=str(path.relative_to(ROOT)), ok=ok)
                    if ok != step['expected']:
                        result['status'] = 'fallido'
            except Exception as exc:
                result['error_type'] = type(exc).__name__
            finally:
                result['seconds'] = round(time.monotonic()-t0, 2)
                results.append(result)
                (OPS / 'status.json').write_text(json.dumps({'judge':judge,'steps':results},indent=2),encoding='utf-8')
                notice(result['status'], f'{name}: {result["seconds"]} s; salida={result.get("output", "sin salida; consultar logs")}; JUEZ={judge or "NINGUNO"}.')
    except Exception as exc:
        notice('fallido', f'Cadena: {type(exc).__name__}; consultar logs locales.')
    finally:
        notice('terminado', f'Cadena TAREA 06 finalizada en {round(time.monotonic()-started, 2)} s; JUEZ={judge or "NINGUNO"}; resultados y fallos en data/analysis/task06_chain/status.json; salidas en data/generation/smoke_v1/.')


if __name__ == '__main__':
    main()
