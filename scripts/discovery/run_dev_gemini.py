"""Run the frozen development split with a self-written completion notice."""
import hashlib
import json
import os
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import profile_cantemist_cases_gemini as profiler

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'data/analysis/cantemist_selection_v2_20261202'
OUT = ROOT / 'data/facts/dev_v1/gemini_raw'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    started = time.time()
    manifest = {
        'status': 'running', 'model': profiler.MODEL_DEFAULT,
        'prompt_version': profiler.PROMPT_VERSION,
        'prompt_sha256': hashlib.sha256(profiler.PROMPT_TEMPLATE.encode()).hexdigest(),
        'temperature': 0, 'started': datetime.now(ZoneInfo('Europe/Madrid')).isoformat(),
    }
    try:
        split = json.loads((BASE / 'dev_split_v1.json').read_text(encoding='utf-8'))
        manifest['case_ids'] = split['case_ids']
        (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
        key = os.environ.pop('GEMINI_API_KEY', '')
        if not key:
            raise RuntimeError('Missing credential')
        attempted, planned, ok, errors = profiler.run_batch(
            profiler.DEFAULT_ZIP, OUT / 'profiles.jsonl', key,
            profiler.MODEL_DEFAULT, 10, 4.0, case_ids=split['case_ids'])
        manifest.update(attempted=attempted, planned=planned, ok=ok, errors=errors)
        manifest['status'] = 'terminado' if ok == 10 and errors == 0 else 'fallido'
    except BaseException as exc:
        # Do not persist exception messages, which may contain service payloads.
        manifest.update(status='fallido', error_type=type(exc).__name__)
    finally:
        manifest['duration_seconds'] = round(time.time() - started, 2)
        manifest['finished'] = datetime.now(ZoneInfo('Europe/Madrid')).isoformat()
        (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
        stamp = datetime.now(ZoneInfo('Europe/Madrid')).strftime('%Y-%m-%dT%H:%M CET')
        with (ROOT / 'AVISOS_CLAUDE.md').open('a', encoding='utf-8') as stream:
            stream.write(f"{stamp} | TAREA 03 paso 1 | {manifest['status']} | Gemini dev: {manifest.get('ok', 0)}/10 correctos; consultar manifiesto local. | data/facts/dev_v1/gemini_raw/manifest.json\n")


if __name__ == '__main__':
    main()
