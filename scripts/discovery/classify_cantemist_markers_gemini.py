"""Screen unique CANTEMIST cases for explicit tumour-marker information via Gemini.

API credentials are read only from GEMINI_API_KEY. Source texts are read from the
provided ZIP; results are appended as JSONL so an interrupted run can resume.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROMPT_VERSION = "cantemist-marker-screen-v0.1"
MODEL_DEFAULT = "gemini-3.1-flash-lite"
CASE_TEXT_RE = re.compile(
    r"^(?:train-set|dev-set1|dev-set2|test-set)/cantemist-norm/(cc_onco\d+)\.txt$"
)
VALID_CATEGORIES = {
    "immunohistochemistry",
    "molecular_genetic",
    "serum_tumor_marker",
    "other",
    "uncertain",
}
VALID_RESULT_STATUSES = {
    "positive",
    "negative",
    "equivocal",
    "pending",
    "no_result",
    "uncertain",
}


PROMPT_TEMPLATE = """You are screening one Spanish oncology case text for explicit patient-specific tumour biomarker information.

Count these as possible markers:
- immunohistochemistry/protein biomarkers, e.g. ER/RE, PR/RP, HER2, Ki-67, PD-L1;
- molecular/genetic markers, e.g. EGFR, KRAS, BRAF, ALK, ROS1, BRCA1/2, MSI/MMR, mutations or fusions;
- serum tumour markers, e.g. CEA, CA 19-9, CA-125, AFP, PSA, or another explicitly named serum marker.

Do NOT count histology/morphology, diagnosis, grade, stage/TNM, tumour size or location alone as biomarkers. Use only information about the patient in this case. Ignore generic background statements and family-member findings. Do not infer a marker or result from the cancer type or standard clinical practice.

For each marker, return its explicit name (or a generic description only when the text says a generic phrase such as "marcadores tumorales"), category, result_status, result_value, and a short exact evidence_quote copied from the input. result_status must be one of: positive, negative, equivocal, pending, no_result, uncertain. If a marker is mentioned or tested without a stated finding, use no_result. A missing mention is NOT a negative result. Use uncertain_mentions for ambiguous candidate phrases, with exact quote and a short reason.

Return ONLY valid JSON with this exact shape:
{{
  "markers": [
    {{
      "name": "string",
      "category": "immunohistochemistry|molecular_genetic|serum_tumor_marker|other|uncertain",
      "result_status": "positive|negative|equivocal|pending|no_result|uncertain",
      "result_value": "string or null",
      "evidence_quote": "exact short substring from the input"
    }}
  ],
  "uncertain_mentions": [
    {{"evidence_quote": "exact short substring from the input", "reason": "string"}}
  ]
}}

If there is no explicit patient-specific marker information and no ambiguous mention, return empty arrays. Do not add explanation outside JSON.

CASE ID: {case_id}
TEXT:
{case_text}
"""


def decode_text(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def canonical_case_entries(zf: zipfile.ZipFile) -> dict[str, zipfile.ZipInfo]:
    """Use the CANTEMIST-NORM text once per case, avoiding task duplicates."""
    found: dict[str, zipfile.ZipInfo] = {}
    for info in zf.infolist():
        match = CASE_TEXT_RE.match(info.filename)
        if not match:
            continue
        case_id = match.group(1)
        if case_id in found:
            raise ValueError(f"Duplicate canonical file for {case_id}: {info.filename}")
        found[case_id] = info
    if not found:
        raise ValueError("No CANTEMIST-NORM case texts found in the ZIP.")
    return dict(sorted(found.items(), key=lambda item: int(item[0].removeprefix("cc_onco"))))


def normalize_for_match(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).casefold()
    # LLMs often change only the style of quote delimiters (e.g. source uses
    # curly double quotes while the returned excerpt uses curly single quotes).
    # Delimiters are typography, not part of the cited wording, so ignore them
    # while retaining the words, punctuation, and order needed for a contiguous
    # source-span check.
    text = re.sub(r"[\"'“”„‟‘’‚‛«»‹›＂＇]", "", text)
    return " ".join(text.split())


def quote_is_present(quote: str, source_text: str) -> bool:
    return bool(quote.strip()) and normalize_for_match(quote) in normalize_for_match(source_text)


def extract_response_text(payload: dict[str, Any]) -> str:
    candidates = payload.get("candidates") or []
    if not candidates:
        raise ValueError("Gemini response contains no candidates.")
    parts = candidates[0].get("content", {}).get("parts", [])
    text_parts = [part.get("text", "") for part in parts if isinstance(part, dict)]
    response = "".join(text_parts).strip()
    if not response:
        raise ValueError("Gemini response contains no text part.")
    return response


def parse_json_response(response_text: str) -> dict[str, Any]:
    candidate = response_text.strip()
    if candidate.startswith("```"):
        candidate = re.sub(r"^```(?:json)?\s*|\s*```$", "", candidate, flags=re.IGNORECASE)
    parsed = json.loads(candidate)
    if not isinstance(parsed, dict):
        raise ValueError("Model output is not a JSON object.")
    markers = parsed.get("markers", [])
    uncertain_mentions = parsed.get("uncertain_mentions", [])
    if not isinstance(markers, list) or not isinstance(uncertain_mentions, list):
        raise ValueError("JSON keys markers and uncertain_mentions must be arrays.")
    return {"markers": markers, "uncertain_mentions": uncertain_mentions}


def request_gemini(api_key: str, model: str, prompt: str, timeout: int) -> tuple[dict[str, Any], str]:
    encoded_model = urllib.parse.quote(model, safe="-")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{encoded_model}:generateContent"
    request_body = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0},
    }
    request = urllib.request.Request(
        url,
        data=json.dumps(request_body, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return payload, extract_response_text(payload)


def normalize_marker_entry(item: Any, source_text: str) -> dict[str, Any]:
    if not isinstance(item, dict):
        return {"validation_error": "marker entry is not an object", "evidence_found": False}
    normalized = {
        "name": str(item.get("name", "")).strip(),
        "category": str(item.get("category", "uncertain")).strip(),
        "result_status": str(item.get("result_status", "uncertain")).strip(),
        "result_value": item.get("result_value"),
        "evidence_quote": str(item.get("evidence_quote", "")).strip(),
    }
    errors = []
    if normalized["category"] not in VALID_CATEGORIES:
        errors.append("unknown category")
    if normalized["result_status"] not in VALID_RESULT_STATUSES:
        errors.append("unknown result_status")
    if not normalized["name"]:
        errors.append("empty name")
    normalized["evidence_found"] = quote_is_present(normalized["evidence_quote"], source_text)
    if not normalized["evidence_found"]:
        errors.append("evidence quote not found verbatim")
    if errors:
        normalized["validation_error"] = "; ".join(errors)
    return normalized


def normalize_uncertain_entry(item: Any, source_text: str) -> dict[str, Any]:
    if not isinstance(item, dict):
        return {"validation_error": "uncertain entry is not an object", "evidence_found": False}
    quote = str(item.get("evidence_quote", "")).strip()
    result = {
        "evidence_quote": quote,
        "reason": str(item.get("reason", "")).strip(),
        "evidence_found": quote_is_present(quote, source_text),
    }
    if not result["evidence_found"]:
        result["validation_error"] = "evidence quote not found verbatim"
    return result


def classify_case(
    api_key: str,
    model: str,
    case_id: str,
    source_path: str,
    source_text: str,
    timeout: int,
    max_retries: int,
) -> dict[str, Any]:
    prompt = PROMPT_TEMPLATE.format(case_id=case_id, case_text=source_text)
    response_payload: dict[str, Any] | None = None
    response_text = ""
    last_error: Exception | None = None

    for attempt in range(max_retries + 1):
        try:
            response_payload, response_text = request_gemini(api_key, model, prompt, timeout)
            break
        except urllib.error.HTTPError as error:
            last_error = error
            body = error.read().decode("utf-8", errors="replace")
            retryable = error.code in (408, 429, 500, 502, 503, 504)
            if not retryable or attempt >= max_retries:
                raise RuntimeError(f"HTTP {error.code}: {body[:1000]}") from error
            retry_after = error.headers.get("Retry-After")
            delay = float(retry_after) if retry_after and retry_after.isdigit() else min(60.0, 2.0**attempt)
            time.sleep(delay)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            last_error = error
            if attempt >= max_retries:
                raise RuntimeError(f"Request failed: {error}") from error
            time.sleep(min(60.0, 2.0**attempt))
    else:
        raise RuntimeError(f"Request failed: {last_error}")

    assert response_payload is not None
    parsed = parse_json_response(response_text)
    markers = [normalize_marker_entry(item, source_text) for item in parsed["markers"]]
    uncertain_mentions = [normalize_uncertain_entry(item, source_text) for item in parsed["uncertain_mentions"]]
    has_info = bool(markers)
    if not has_info and uncertain_mentions:
        document_label = "uncertain"
    elif has_info:
        document_label = "marker_information"
    else:
        document_label = "no_marker_information"
    result_reported = any(
        item.get("result_status") in {"positive", "negative", "equivocal"}
        for item in markers
    )
    quote_errors = any(
        not item.get("evidence_found", False) or item.get("validation_error")
        for item in markers + uncertain_mentions
    )
    usage = response_payload.get("usageMetadata", {})
    return {
        "case_id": case_id,
        "source_path": source_path,
        "source_sha256": hashlib.sha256(source_text.encode("utf-8")).hexdigest(),
        "status": "ok",
        "document_label": document_label,
        "marker_information": has_info,
        "result_reported": result_reported,
        "requires_review": quote_errors or document_label == "uncertain",
        "markers": markers,
        "uncertain_mentions": uncertain_mentions,
        "model": model,
        "prompt_version": PROMPT_VERSION,
        "processed_at_utc": datetime.now(timezone.utc).isoformat(),
        "usage_metadata": usage,
        "raw_model_json": response_text,
    }


def read_completed_records(output_path: Path) -> dict[str, dict[str, Any]]:
    completed: dict[str, dict[str, Any]] = {}
    if not output_path.exists():
        return completed
    with output_path.open("r", encoding="utf-8") as stream:
        for line in stream:
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            if record.get("status") == "ok" and record.get("case_id"):
                completed[record["case_id"]] = record
    return completed


def write_summary(
    output_path: Path,
    model: str | None = None,
    prompt_version: str | None = None,
) -> None:
    latest: dict[str, dict[str, Any]] = {}
    with output_path.open("r", encoding="utf-8") as stream:
        for line in stream:
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            if record.get("status") != "ok" or not record.get("case_id"):
                continue
            if model is not None and record.get("model") != model:
                continue
            if prompt_version is not None and record.get("prompt_version") != prompt_version:
                continue
            latest[record["case_id"]] = record
    records = list(latest.values())
    totals = {
        "processed_ok": len(records),
        "marker_information": sum(record.get("document_label") == "marker_information" for record in records),
        "no_marker_information": sum(record.get("document_label") == "no_marker_information" for record in records),
        "uncertain": sum(record.get("document_label") == "uncertain" for record in records),
        "result_reported": sum(bool(record.get("result_reported")) for record in records),
        "requires_review": sum(bool(record.get("requires_review")) for record in records),
        "by_marker_category": {},
        "by_result_status": {},
    }
    for record in records:
        for marker in record.get("markers", []):
            category = marker.get("category", "uncertain")
            result_status = marker.get("result_status", "uncertain")
            totals["by_marker_category"][category] = totals["by_marker_category"].get(category, 0) + 1
            totals["by_result_status"][result_status] = totals["by_result_status"].get(result_status, 0) + 1
    summary_path = output_path.with_suffix(".summary.json")
    summary_path.write_text(json.dumps(totals, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip_path", type=Path, help="Path to cantemist.zip")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/analysis/cantemist_marker_screen_gemini.jsonl"),
        help="Append-only JSONL output path",
    )
    parser.add_argument("--model", default=MODEL_DEFAULT, help="Gemini model ID")
    parser.add_argument("--limit", type=int, default=None, help="Process at most N not-yet-completed cases")
    parser.add_argument("--pause-seconds", type=float, default=1.0, help="Pause between successful API calls")
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--max-retries", type=int, default=5)
    args = parser.parse_args()

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise SystemExit("Set GEMINI_API_KEY in your shell before running; the key is never stored by this script.")
    if not args.zip_path.is_file():
        raise SystemExit(f"ZIP not found: {args.zip_path}")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    completed = read_completed_records(args.output)
    with zipfile.ZipFile(args.zip_path) as zf:
        cases = canonical_case_entries(zf)
        pending: list[tuple[str, zipfile.ZipInfo, str]] = []
        for case_id, info in cases.items():
            source_text = decode_text(zf.read(info))
            source_hash = hashlib.sha256(source_text.encode("utf-8")).hexdigest()
            previous = completed.get(case_id, {})
            already_done = (
                previous.get("model") == args.model
                and previous.get("prompt_version") == PROMPT_VERSION
                and previous.get("source_sha256") == source_hash
            )
            if not already_done:
                pending.append((case_id, info, source_text))
        if args.limit is not None:
            pending = pending[: max(0, args.limit)]
        with args.output.open("a", encoding="utf-8") as output_stream:
            for index, (case_id, info, source_text) in enumerate(pending, start=1):
                try:
                    record = classify_case(
                        api_key=api_key,
                        model=args.model,
                        case_id=case_id,
                        source_path=info.filename,
                        source_text=source_text,
                        timeout=args.timeout,
                        max_retries=args.max_retries,
                    )
                except Exception as error:  # preserve failures and continue the batch
                    record = {
                        "case_id": case_id,
                        "source_path": info.filename,
                        "source_sha256": hashlib.sha256(source_text.encode("utf-8")).hexdigest(),
                        "status": "error",
                        "error": str(error),
                        "model": args.model,
                        "prompt_version": PROMPT_VERSION,
                        "processed_at_utc": datetime.now(timezone.utc).isoformat(),
                    }
                output_stream.write(json.dumps(record, ensure_ascii=False) + "\n")
                output_stream.flush()
                print(f"[{index}/{len(pending)}] {case_id}: {record['status']} {record.get('document_label', '')}")
                if index < len(pending) and record["status"] == "ok" and args.pause_seconds > 0:
                    time.sleep(args.pause_seconds)

    write_summary(args.output, model=args.model, prompt_version=PROMPT_VERSION)
    print(f"Wrote results to {args.output}")
    print(f"Wrote summary to {args.output.with_suffix('.summary.json')}")


if __name__ == "__main__":
    main()
