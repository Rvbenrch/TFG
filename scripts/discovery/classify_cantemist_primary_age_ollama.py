#!/usr/bin/env python3
"""Classify primary site, multiple primaries and presentation age locally.

One Ollama request per CANTEMIST case. Quotes are checked against the source;
unsupported fields are downgraded to uncertain. No source text is written to
the output JSONL.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from classify_cantemist_markers_gemini import canonical_case_entries, decode_text  # noqa: E402

DEFAULT_ZIP = ROOT / "data/discovery/spanish_cantemist/cantemist.zip"
DEFAULT_MARKERS = ROOT / "data/analysis/cantemist_marker_screen_result.csv"
DEFAULT_AGES = ROOT / "data/analysis/age_screening_cantemist_20261202/explicit_age_inventory.csv"
DEFAULT_OUTPUT = ROOT / "data/analysis/cantemist_selection_v2_20261202/primary_age_classifications.jsonl"
DEFAULT_MODEL = "qwen2.5:7b"
DEFAULT_URL = "http://localhost:11434/api/chat"
DEFAULT_TIMEOUT = 900
NUM_CTX = 12288
PROMPT_VERSION = "cantemist-primary-age-ollama-v2"

SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "primary_site": {"type": "object", "properties": {
            "category": {"type": "string", "enum": ["breast", "lung", "colorectal", "prostate", "other", "uncertain"]},
            "site_text": {"type": "string"}, "quote": {"type": "string"}},
            "required": ["category", "site_text", "quote"]},
        "multiple_primaries": {"type": "object", "properties": {
            "status": {"type": "string", "enum": ["yes", "no", "uncertain"]}, "quote": {"type": "string"}},
            "required": ["status", "quote"]},
        "age_at_presentation": {"type": "object", "properties": {
            "age_years": {"anyOf": [{"type": "integer", "minimum": 0, "maximum": 120}, {"type": "null"}]},
            "quote": {"type": "string"}}, "required": ["age_years", "quote"]},
        "adult": {"type": "object", "properties": {
            "status": {"type": "string", "enum": ["yes", "no", "uncertain"]}, "quote": {"type": "string"}},
            "required": ["status", "quote"]},
        "rationale": {"type": "string"}
    },
    "required": ["primary_site", "multiple_primaries", "age_at_presentation", "adult", "rationale"]
}

SYSTEM = """Clasifica texto clínico CANTEMIST. Usa exclusivamente evidencia textual. Distingue tumor primario de metástasis, antecedentes familiares y diagnósticos diferenciales. La categoría debe concordar con la localización que aparece en la cita: «carcinoma microcítico de pulmón» => lung; «carcinoma de mama» => breast; «adenocarcinoma de colon/recto» => colorectal; «cáncer de próstata» => prostate. No etiquetes el órgano de una metástasis como primario. Devuelve solo JSON del esquema."""

USER_TEMPLATE = """Clasifica este caso para selección de muestra.

- primary_site: localización del tumor que el propio caso presenta como su cáncer. Si el texto dice «secundario a carcinoma de pulmón», el primario es lung; si dice «metástasis pulmonar de cáncer de mama», es breast. Si solo se menciona una metástasis y nunca se identifica el origen, uncertain.
- La cita de primary_site debe ser el diagnóstico/origen tumoral literal, breve y continuo. La categoría debe coincidir semánticamente con esa cita; no selecciones una categoría por defecto.
- multiple_primaries: yes si el mismo paciente tiene 2+ tumores primarios independientes; no si solo se describe un primario y no se informa otro tumor primario; uncertain si la información no permite decidir. Metástasis no son primarios adicionales. Para «no», cita literalmente el diagnóstico del único primario descrito; no inventes una cita que diga que no hay otros.
- age_at_presentation: edad del paciente al diagnóstico/presentación del tumor, no la edad de familiares ni de otro momento sin relación. Si no se distingue, null.
- adult: yes si esa edad explícita es >=18, no si <18; uncertain si no hay edad fiable. Usa como cita el fragmento literal donde aparece la edad.
- Las citas deben ser breves, continuas y copiadas exactamente. Si un campo es uncertain sin evidencia, quote vacío. No redactes una cita ni devuelvas el texto completo.
- Usa categorías exactamente breast, lung, colorectal, prostate, other o uncertain. site_text conserva la localización textual. No conviertas ausencia de mención en hallazgo negativo.
- Ejemplos de mapeo: «adenocarcinoma primario de pulmón» => lung; «carcinoma de mama con metástasis pulmonares» => breast; «tumor primario de colon con metástasis hepáticas» => colorectal.
- rationale: una frase corta.

ID: {case_id}
TEXTO FUENTE:
{source_text}
"""


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def natural_id(value: str) -> tuple[str, int, str]:
    m = re.fullmatch(r"(.*?)(\d+)", value)
    return (m.group(1), int(m.group(2)), value) if m else (value, -1, value)


def candidate_ids(markers: Path, ages: Path) -> set[str]:
    marker_ids = {r["case_id"] for r in read_csv(markers)
                  if r.get("case_id") and r.get("marker_information", "").strip().casefold() == "true"}
    adult_age_ids = {r["case_id"] for r in read_csv(ages)
                     if r.get("case_id") and r.get("age_status") == "adult_age_candidate_pending_review"}
    return marker_ids & adult_age_ids


def build_prompt(case_id: str, source_text: str) -> tuple[str, str]:
    user = USER_TEMPLATE.format(case_id=case_id, source_text=source_text)
    canonical = json.dumps({"system": SYSTEM, "user": user, "schema": SCHEMA}, ensure_ascii=False,
                           sort_keys=True, separators=(",", ":"))
    return user, sha256_text(canonical)


def call_ollama(model: str, case_id: str, source_text: str, url: str, timeout: int) -> tuple[dict[str, Any], dict[str, Any], float, str]:
    user, prompt_hash = build_prompt(case_id, source_text)
    payload = {"model": model, "messages": [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": user}], "format": SCHEMA,
                "stream": False, "options": {"temperature": 0, "num_ctx": NUM_CTX, "num_predict": 512}}
    request = urllib.request.Request(url, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                                     headers={"Content-Type": "application/json"}, method="POST")
    start = time.monotonic()
    with urllib.request.urlopen(request, timeout=timeout) as response:
        result = json.loads(response.read().decode("utf-8"))
    elapsed = time.monotonic() - start
    raw = result.get("message", {}).get("content", "")
    parsed = json.loads(raw)
    if not isinstance(parsed, dict):
        raise ValueError("La respuesta JSON no es un objeto")
    metadata = {k: result.get(k) for k in ("model", "created_at", "done_reason", "prompt_eval_count", "eval_count", "total_duration", "load_duration", "prompt_eval_duration", "eval_duration")}
    return parsed, metadata, elapsed, prompt_hash


def validate_quote(quote: Any, source_text: str) -> tuple[str, bool]:
    if not isinstance(quote, str):
        return "", False
    quote = quote.strip()
    return quote, bool(quote and quote in source_text)


def safe_result(raw: dict[str, Any], source_text: str) -> tuple[dict[str, Any], list[str]]:
    problems: list[str] = []
    site = raw.get("primary_site") if isinstance(raw.get("primary_site"), dict) else {}
    sitecat = site.get("category") if site.get("category") in {"breast", "lung", "colorectal", "prostate", "other", "uncertain"} else "uncertain"
    sitequote, sitefound = validate_quote(site.get("quote"), source_text)
    if sitecat != "uncertain" and not sitefound:
        sitecat = "uncertain"; problems.append("primary_quote_not_literal")
    multi = raw.get("multiple_primaries") if isinstance(raw.get("multiple_primaries"), dict) else {}
    multistatus = multi.get("status") if multi.get("status") in {"yes", "no", "uncertain"} else "uncertain"
    multiquote, multifound = validate_quote(multi.get("quote"), source_text)
    if multistatus != "uncertain" and not multifound:
        multistatus = "uncertain"; problems.append("multiple_primaries_quote_not_literal")
    age = raw.get("age_at_presentation") if isinstance(raw.get("age_at_presentation"), dict) else {}
    ageyears = age.get("age_years")
    agequote, agefound = validate_quote(age.get("quote"), source_text)
    if ageyears is not None and (not isinstance(ageyears, int) or not agefound):
        ageyears = None; problems.append("age_quote_not_literal_or_bad_value")
    adult = raw.get("adult") if isinstance(raw.get("adult"), dict) else {}
    adultstatus = adult.get("status") if adult.get("status") in {"yes", "no", "uncertain"} else "uncertain"
    adultquote, adultfound = validate_quote(adult.get("quote"), source_text)
    if adultstatus != "uncertain" and (not adultfound or ageyears is None):
        adultstatus = "uncertain"; problems.append("adult_quote_not_literal_or_age_missing")
    if ageyears is not None:
        expected = "yes" if ageyears >= 18 else "no"
        if adultstatus != expected:
            adultstatus = "uncertain"; problems.append("adult_age_inconsistent")
    result = {
        "primary_site": {"category": sitecat, "site_text": str(site.get("site_text") or ""),
                         "quote": sitequote, "quote_literal_verified": sitefound},
        "multiple_primaries": {"status": multistatus, "quote": multiquote,
                               "quote_literal_verified": multifound},
        "age_at_presentation": {"age_years": ageyears, "quote": agequote,
                                 "quote_literal_verified": agefound},
        "adult": {"status": adultstatus, "quote": adultquote, "quote_literal_verified": adultfound},
        "rationale": str(raw.get("rationale") or "")[:500]
    }
    return result, problems


def existing_successes(path: Path) -> set[str]:
    done: set[str] = set()
    if not path.exists():
        return done
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if row.get("status") == "ok":
            done.add(str(row.get("case_id", "")))
    return done


def append_jsonl(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(row, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n")
        handle.flush()


def process(args: argparse.Namespace) -> dict[str, Any]:
    ids = sorted(candidate_ids(args.markers, args.ages), key=natural_id)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    done = existing_successes(args.output)
    completed = errors = skipped = 0
    with zipfile.ZipFile(args.source_zip) as archive:
        entries = canonical_case_entries(archive)
        missing = sorted(set(ids) - set(entries), key=natural_id)
        if missing:
            raise ValueError(f"{len(missing)} candidatos no aparecen en el ZIP; primer ID: {missing[0]}")
        todo = [case_id for case_id in ids if case_id not in done]
        if args.max_cases is not None:
            todo = todo[:args.max_cases]
        for index, case_id in enumerate(todo, start=1):
            source_text = decode_text(archive.read(entries[case_id]))
            base = {"case_id": case_id, "source_path": getattr(entries[case_id], "filename", str(entries[case_id])),
                    "source_sha256": sha256_text(source_text), "model_requested": args.model,
                    "prompt_version": PROMPT_VERSION, "processed_at_utc": datetime.now(timezone.utc).isoformat(),
                    "candidate_universe_size": len(ids)}
            try:
                raw, metadata, elapsed, prompt_hash = call_ollama(args.model, case_id, source_text, args.url, args.timeout)
                validated, problems = safe_result(raw, source_text)
                row = {**base, "status": "ok", "model_returned": metadata.get("model"),
                       "prompt_sha256": prompt_hash, "elapsed_seconds": round(elapsed, 3),
                       "ollama_metadata": metadata, "classification": validated,
                       "validation_diagnostics": problems, "requires_review": bool(problems) or
                       validated["primary_site"]["category"] == "uncertain" or
                       validated["multiple_primaries"]["status"] == "uncertain" or
                       validated["adult"]["status"] == "uncertain"}
                completed += 1
            except Exception as exc:  # persist and continue to next case
                row = {**base, "status": "error", "error_type": type(exc).__name__,
                       "error": str(exc)[:600], "elapsed_seconds": None}
                errors += 1
            append_jsonl(args.output, row)
            if index % 10 == 0 or index == len(todo):
                print(json.dumps({"attempted_this_run": index, "to_process_this_run": len(todo),
                                  "success_this_run": completed, "errors_this_run": errors,
                                  "already_successfully_saved": len(done), "current_case": case_id}, ensure_ascii=False), flush=True)
    return {"candidate_count": len(ids), "already_successfully_saved": len(done),
            "processed_this_run": len(todo), "success_this_run": completed,
            "errors_this_run": errors, "output": str(args.output), "model": args.model,
            "prompt_version": PROMPT_VERSION, "num_ctx": NUM_CTX, "timeout_seconds": args.timeout}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-zip", type=Path, default=DEFAULT_ZIP)
    parser.add_argument("--markers", type=Path, default=DEFAULT_MARKERS)
    parser.add_argument("--ages", type=Path, default=DEFAULT_AGES)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    parser.add_argument("--max-cases", type=int, default=None, help="Límite de piloto; se reanuda en el siguiente lanzamiento")
    args = parser.parse_args()
    for path in (args.source_zip, args.markers, args.ages):
        if not path.is_file():
            parser.error(f"No existe la entrada: {path}")
    result = process(args)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
