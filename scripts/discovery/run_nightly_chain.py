"""Resume the supplement, then run only the explicitly frozen local extractor."""
import ast
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / 'scripts/discovery'
BASE = ROOT / 'data/analysis/cantemist_selection_v2_20261202'
OPS = BASE / 'nightly_chain'
FROZEN = 'ollama-cantemist-profile-chunked-v0.5.42r6b22-surgical-ap-recovery'


def notice(step, status, detail):
    stamp = datetime.now(timezone(timedelta(hours=1))).strftime('%Y-%m-%dT%H:%M CET')
    with (ROOT / 'AVISOS_CLAUDE.md').open('a', encoding='utf-8') as stream:
        stream.write(f'{stamp} | TAREA 04 {step} | {status} | {detail}\n')


def pipeline_version(path):
    for node in ast.parse(path.read_text(encoding='utf-8-sig')).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'PIPELINE_VERSION' for t in node.targets):
            return ast.literal_eval(node.value)
    return None


def invoke(step, args):
    with (OPS / f'{step}.stdout.log').open('w', encoding='utf-8') as out, (OPS / f'{step}.stderr.log').open('w', encoding='utf-8') as err:
        return subprocess.run([sys.executable, *map(str, args)], cwd=ROOT, stdout=out, stderr=err).returncode


def main():
    OPS.mkdir(parents=True, exist_ok=True)
    status, detail = 'fallido', 'Fallo del lanzador del suplemento; consultar logs locales.'
    try:
        output = BASE / 'stratified_run_supplement'
        # Preserve the previous run metadata before the resumed script replaces it.
        for name in ('manifest.json', 'candidate_queue.json'):
            dest = OPS / f'prior_{name}'
            if not dest.exists():
                dest.write_bytes((output / name).read_bytes())
        previous = json.loads((output / 'manifest.json').read_text(encoding='utf-8'))
        if previous.get('status') != 'finished':
            raise RuntimeError('Supplement not finished')
        rc = invoke('supplement', [SCRIPTS / 'run_cantemist_stratified_supplement.py', '--target-per-stratum', '26', '--output-dir', output, '--model', previous['model'], '--source-zip', previous['inputs']['zip']])
        status = 'terminado' if rc == 0 else 'fallido'
        detail = f'Suplemento target 26, salida {rc}; mismo checkpoint/modelo/prompt. Logs: data/analysis/cantemist_selection_v2_20261202/nightly_chain/.'
    except Exception as exc:
        detail = f'Suplemento no iniciado: {type(exc).__name__}; no se fuerzan controles. Se pasa al paso local.'
    finally:
        notice('suplemento', status, detail)

    status, detail = 'bloqueado', 'No se encontró el extractor congelado v0.5.42r6b22; no se ejecuta otra versión.'
    try:
        candidates = [p for p in SCRIPTS.glob('profile_cantemist_cases_ollama*.py') if pipeline_version(p) == FROZEN]
        if len(candidates) != 1:
            return
        profiler = candidates[0]
        split = json.loads((BASE / 'dev_split_v1.json').read_text(encoding='utf-8'))
        ids = split['case_ids']
        if len(ids) != 10 or len(set(ids)) != 10:
            raise ValueError('Invalid development split')
        output = ROOT / 'data/facts/dev_v1/ollama_v0542r6b22'
        output.mkdir(parents=True, exist_ok=True)
        metadata = {'pipeline_version': FROZEN, 'script_sha256': hashlib.sha256(profiler.read_bytes()).hexdigest(), 'case_ids': ids}
        (output / 'launcher_manifest.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
        args = [profiler, '--cli', '--model', 'qwen2.5:7b', '--limit', '10', '--output', output / 'profiles.jsonl']
        for case in ids:
            args.extend(['--case-id', case])
        rc = invoke('local', args)
        status = 'terminado' if rc == 0 else 'fallido'
        detail = f'Extractor local congelado: salida {rc}; data/facts/dev_v1/ollama_v0542r6b22/.'
    except Exception as exc:
        status, detail = 'fallido', f'Paso local: {type(exc).__name__}; consultar logs locales.'
    finally:
        notice('local dev', status, detail)


if __name__ == '__main__':
    main()
