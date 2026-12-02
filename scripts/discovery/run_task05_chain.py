"""Wait for the preceding chain, then execute a local-only JSON task plan."""
import argparse
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def notice(status, detail):
    stamp = datetime.now(timezone(timedelta(hours=1))).strftime('%Y-%m-%dT%H:%M CET')
    with (ROOT / 'AVISOS_CLAUDE.md').open('a', encoding='utf-8') as stream:
        stream.write(f'{stamp} | TAREA 05 | {status} | {detail}\n')


def execute(plan, logs):
    results = []
    try:
        for step in plan['steps']:
            name, args = step['name'], step['args']
            result = {'step': name, 'status': 'fallido'}
            try:
                # The plan is local-only; commercial backends are forbidden.
                if '--model' in args and args[args.index('--model') + 1] != 'ollama:qwen2.5:7b':
                    raise ValueError('Nonlocal extractor')
                if '--models' in args and args[args.index('--models') + 1] != 'ollama:qwen2.5:7b':
                    raise ValueError('Nonlocal generator')
                if 'evaluate_documents.py' in args[0] and '--no-judge' not in args:
                    raise ValueError('Judge forbidden')
                with (logs / f'{name}.stdout.log').open('w', encoding='utf-8') as out, (logs / f'{name}.stderr.log').open('w', encoding='utf-8') as err:
                    rc = subprocess.run([sys.executable, *args], cwd=ROOT, stdout=out, stderr=err).returncode
                result['returncode'] = rc
                result['status'] = 'terminado' if rc == 0 else 'fallido'
                # Some CLIs return zero even when individual model calls fail.
                if rc == 0 and step.get('check') == 'facts':
                    folder = ROOT / step['output']
                    docs = [json.loads(p.read_text(encoding='utf-8')) for p in folder.glob('cc_onco*.json')]
                    result['ok'] = len(docs)
                    if len(docs) != 10:
                        result['status'] = 'fallido'
                if rc == 0 and step.get('check') in ('generation', 'evaluation'):
                    rows = [json.loads(l) for l in (ROOT / step['output']).read_text(encoding='utf-8').splitlines() if l.strip()]
                    count = sum(r.get('status') == 'ok' for r in rows) if step['check'] == 'generation' else len(rows)
                    result['ok'] = count
                    if count != 6:
                        result['status'] = 'fallido'
            except Exception as exc:
                result.update(status='fallido', error_type=type(exc).__name__)
            finally:
                results.append(result)
                (logs / 'status.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
                notice(result['status'], f"Paso {name}: salida {result.get('returncode', 'sin iniciar')}; registros locales en {logs.relative_to(ROOT)}.")
    finally:
        notice('terminado' if all(r['status'] == 'terminado' for r in results) else 'terminado con fallos', 'cadena TAREA 05 terminada; consultar status.json y logs locales.')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--wait-pid', type=int, required=True)
    ap.add_argument('--plan', type=Path, required=True)
    ap.add_argument('--logs', type=Path, required=True)
    a = ap.parse_args()
    a.logs.mkdir(parents=True, exist_ok=True)
    try:
        script = f"$ErrorActionPreference='Stop'; $p=Get-Process -Id {a.wait_pid} -ErrorAction SilentlyContinue; if ($p) {{ $p | Wait-Process }}"
        rc = subprocess.run(['powershell.exe', '-NoProfile', '-Command', script], capture_output=True).returncode
        if rc != 0:
            raise RuntimeError('Wait failed; refusing GPU overlap')
        execute(json.loads(a.plan.read_text(encoding='utf-8')), a.logs.resolve())
    except Exception as exc:
        notice('bloqueado', f'Cadena no iniciada: {type(exc).__name__}; se conserva la separación de GPU.')


if __name__ == '__main__':
    main()
