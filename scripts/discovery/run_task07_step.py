"""Run an existing research CLI with bounded Gemini 429 retries and pacing."""
import runpy
import sys
import time
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'generacion/scripts'))
import generate_documents as backend

original = backend._post
last_call = 0.0


def paced_post(url, payload, headers, timeout=900):
    global last_call
    if 'generativelanguage.googleapis.com' not in url:
        return original(url, payload, headers, timeout)
    time.sleep(max(0, 6 - (time.monotonic() - last_call)))
    for attempt in range(4):
        try:
            last_call = time.monotonic()
            return original(url, payload, headers, timeout)
        except urllib.error.HTTPError as exc:
            if exc.code != 429 or attempt == 3:
                raise
            time.sleep(60)


backend._post = paced_post
if __name__ == '__main__':
    target = ROOT / sys.argv[1]
    sys.argv = [str(target), *sys.argv[2:]]
    runpy.run_path(str(target), run_name='__main__')
