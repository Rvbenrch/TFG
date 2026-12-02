#!/usr/bin/env python3
"""Stratified CANTEMIST shortlisting with regex multiplicity screen and Ollama v2 prefilter.

The LLM prompt and validation code are imported unchanged from
classify_cantemist_primary_age_ollama.py. This runner only selects candidates,
applies the approved multiplicity exclusion, checkpoints each case, and stops
once each stratum has 18 provisional accepts.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import re
import sys
import time
import urllib.error
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_cantemist_density_inventory_javier as density  # noqa: E402
import classify_cantemist_primary_age_ollama as classifier  # noqa: E402

GROUPS = ("breast", "lung", "colorectal", "other")
SEED = 20261202
MULTIPLICITY_RULES: tuple[tuple[str, str], ...] = (
    ("synchronous", r"sincr[oó]nic"),
    ("metachronous", r"metacr[oó]nic"),
    ("second_neoplasm", r"segund[oa]\s+(?:neoplasia|tumor|primario|c[aá]ncer)"),
    ("double_neoplasm", r"doble\s+(?:neoplasia|tumor)"),
    ("multiple_primaries", r"neoplasias?\s+(?:m[uú]ltiples|primarias)"),
    ("other_primary", r"otro\s+primario"),
    ("cancer_history", r"antecedentes?\s+(?:personales\s+)?de\s+(?:c[aá]ncer|carcinoma|neoplasia|adenocarcinoma|linfoma|melanoma)"),
)
MULTIPLICITY_RE = tuple((name, re.compile(pattern, re.I)) for name, pattern in MULTIPLICITY_RULES)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-zip", type=Path, default=classifier.DEFAULT_ZIP)
    p.add_argument("--markers", type=Path, default=classifier.DEFAULT_MARKERS)
    p.add_argument("--ages", type=Path, default=classifier.DEFAULT_AGES)
    p.add_argument("--variables", type=Path, default=ROOT / "config/variables_javier_v1.json")
    p.add_argument("--model", default=classifier.DEFAULT_MODEL)
    p.add_argument("--url", default=classifier.DEFAULT_URL)
    p.add_argument("--timeout", type=int, default=classifier.DEFAULT_TIMEOUT)
    p.add_argument("--seed", type=int, default=SEED)
    p.add_argument("--target-per-stratum", type=int, default=18)
    p.add_argument("--output-dir", type=Path, default=ROOT / "data/analysis/cantemist_selection_v2_20261202/stratified_run_medianfix")
    p.add_argument("--dry-run", action="store_true", help="Build queues and validate inputs without calling Ollama")
    args = p.parse_args()
    for path in (args.source_zip, args.markers, args.ages, args.variables):
        if not path.is_file():
            p.error(f"No existe la entrada: {path}")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    queue_path = args.output_dir / "candidate_queues.json"
    inventory_path = args.output_dir / "density_inventory.csv"
    checkpoint_path = args.output_dir / "checkpoint.jsonl"
    manifest_path = args.output_dir / "manifest.json"
    log_path = args.output_dir / "runner.log"

    # Rebuild deterministic Javier-variable inventory and queues locally; no model call.
    rows, queues, density_summary = density.build(
        args.source_zip, args.markers, args.ages, args.variables, args.seed)
    medians = density_summary["density_medians_by_stratum"]
    queue_path.write_text(json.dumps({"seed": args.seed, "groups": queues,
        "density_medians": medians, "screen_rule_patterns": list(MULTIPLICITY_RULES)},
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with inventory_path.open("w", encoding="utf-8-sig", newline="") as f:
        fieldnames = list(dict.fromkeys(key for row in rows for key in row))
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader(); writer.writerows(rows)

    source_by_id = {r["case_id"]: r for r in rows}
    saved = read_jsonl(checkpoint_path)
    done_ids = {str(r.get("case_id")) for r in saved}
    accepted: dict[str, list[dict[str, Any]]] = {g: [] for g in GROUPS}
    for row in saved:
        if row.get("decision") == "accepted" and row.get("assigned_stratum") in accepted:
            accepted[row["assigned_stratum"]].append(row)
    manifest = {
        "schema_version": "cantemist-stratified-prefilter-v1", "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "seed": args.seed, "target_per_stratum": args.target_per_stratum,
        "model": args.model, "prompt_version": classifier.PROMPT_VERSION,
        "prompt_sha256_definition": "computed per case by unchanged v2 classifier",
        "num_predict": 512, "temperature": 0, "timeout_seconds": args.timeout,
        "inputs": {"zip": str(args.source_zip), "zip_sha256": sha256_file(args.source_zip),
                   "markers": str(args.markers), "markers_sha256": sha256_file(args.markers),
                   "ages": str(args.ages), "ages_sha256": sha256_file(args.ages),
                   "variables": str(args.variables), "variables_sha256": sha256_file(args.variables)},
        "density_summary": density_summary, "queue_lengths": {g: len(v) for g, v in queues.items()},
        "median_density_cutoffs": medians,
        "multiplicity_regex": [{"name": n, "pattern": pat} for n, pat in MULTIPLICITY_RULES],
        "checkpoint": str(checkpoint_path), "log": str(log_path), "status": "prepared",
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.dry_run:
        print(json.dumps({"dry_run": True, "candidate_count": len(rows), "queue_lengths": manifest["queue_lengths"],
                          "density_medians": medians, "checkpoint": str(checkpoint_path)}, ensure_ascii=False, indent=2))
        return 0

    start_utc = datetime.now(timezone.utc)
    started = time.monotonic()
    manifest["status"] = "running"
    manifest["started_at_utc"] = start_utc.isoformat()
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    counts = Counter()
    with zipfile.ZipFile(args.source_zip) as archive, log_path.open("a", encoding="utf-8", buffering=1) as log:
        entries = classifier.canonical_case_entries(archive)
        if not done_ids:
            log.write(f"START {start_utc.isoformat()} model={args.model} seed={args.seed} target={args.target_per_stratum}\n")
        # Walk queues in fixed stratum order, accepting a case into its LLM-assigned true stratum.
        positions = {g: 0 for g in GROUPS}
        while any(len(accepted[g]) < args.target_per_stratum and positions[g] < len(queues[g]) for g in GROUPS):
            progressed = False
            for queued_group in GROUPS:
                if len(accepted[queued_group]) >= args.target_per_stratum or positions[queued_group] >= len(queues[queued_group]):
                    continue
                case_id = queues[queued_group][positions[queued_group]]
                positions[queued_group] += 1
                if case_id in done_ids:
                    continue
                progressed = True
                rec = source_by_id[case_id]
                source_text = classifier.decode_text(archive.read(entries[case_id]))
                matches = [name for name, pattern in MULTIPLICITY_RE if pattern.search(source_text)]
                base = {"case_id": case_id, "queue_stratum": queued_group, "source_path": rec["source_path"],
                        "source_sha256": rec["source_sha256"], "density_general": rec["density_general"],
                        "density_specific": rec["density_specific"], "density_total": rec["density_total"],
                        "processed_at_utc": datetime.now(timezone.utc).isoformat()}
                if matches:
                    result = {**base, "decision": "excluded_multiple_primary_regex", "regex_hits": matches,
                              "status": "skipped_before_llm"}
                    counts["multiplicity_regex_excluded"] += 1
                else:
                    # Cost rule: use first 4,000 chars for long documents; if required evidence is absent,
                    # make one full-text citation recovery call (not a prompt change or model retry).
                    text_for_model = source_text[:4000] if len(source_text) > 6000 else source_text
                    try:
                        raw, metadata, elapsed, prompt_hash = classifier.call_ollama(
                            args.model, case_id, text_for_model, args.url, args.timeout)
                        validated, problems = classifier.safe_result(raw, text_for_model)
                        full_text_call = False
                        if len(source_text) > 6000 and (
                            not validated["primary_site"]["quote_literal_verified"]
                            or validated["multiple_primaries"]["status"] != "no"
                            or not validated["multiple_primaries"]["quote_literal_verified"]
                            or validated["age_at_presentation"]["age_years"] is None
                            or not validated["age_at_presentation"]["quote_literal_verified"]
                            or validated["adult"]["status"] != "yes"
                            or not validated["adult"]["quote_literal_verified"]
                        ):
                            raw, metadata, elapsed2, prompt_hash = classifier.call_ollama(
                                args.model, case_id, source_text, args.url, args.timeout)
                            validated, problems = classifier.safe_result(raw, source_text)
                            elapsed += elapsed2; full_text_call = True
                        primary = validated["primary_site"]["category"]
                        assigned = primary if primary in GROUPS else ("other" if primary == "prostate" else None)
                        is_valid = (assigned in GROUPS and validated["multiple_primaries"]["status"] == "no"
                                    and validated["adult"]["status"] == "yes"
                                    and validated["primary_site"]["quote_literal_verified"]
                                    and validated["age_at_presentation"]["quote_literal_verified"]
                                    and validated["adult"]["quote_literal_verified"]
                                    and not problems and len(accepted[assigned]) < args.target_per_stratum)
                        result = {**base, "status": "ok", "decision": "accepted" if is_valid else "rejected_llm_prefilter",
                                  "assigned_stratum": assigned, "classification": validated,
                                  "validation_diagnostics": problems, "prompt_version": classifier.PROMPT_VERSION,
                                  "prompt_sha256": prompt_hash, "model": args.model, "elapsed_seconds": round(elapsed, 3),
                                  "used_full_text_recovery": full_text_call,
                                  "ollama_metadata": metadata}
                        counts["accepted" if is_valid else "rejected_llm_prefilter"] += 1
                    except Exception as exc:
                        result = {**base, "status": "error", "decision": "error", "error_type": type(exc).__name__,
                                  "error": str(exc)[:500], "model": args.model}
                        counts["errors"] += 1
                with checkpoint_path.open("a", encoding="utf-8", newline="\n") as out:
                    out.write(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n"); out.flush()
                done_ids.add(case_id)
                if result["decision"] == "accepted":
                    accepted[result["assigned_stratum"]].append(result)
                log.write(json.dumps({"case_id": case_id, "decision": result["decision"],
                    "queue_stratum": queued_group, "assigned_stratum": result.get("assigned_stratum"),
                    "counts": dict(counts), "accepted_by_stratum": {g: len(accepted[g]) for g in GROUPS}},
                    ensure_ascii=False) + "\n")
            if not progressed:
                break

    ended = datetime.now(timezone.utc)
    manifest.update({"status": "finished", "ended_at_utc": ended.isoformat(),
        "elapsed_seconds": round(time.monotonic() - started, 2), "counts": dict(counts),
        "accepted_by_stratum": {g: len(accepted[g]) for g in GROUPS},
        "target_reached_by_stratum": {g: len(accepted[g]) >= args.target_per_stratum for g in GROUPS},
        "cases_processed": len(done_ids) - len(saved), "checkpoint": str(checkpoint_path)})
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": manifest["status"], "accepted_by_stratum": manifest["accepted_by_stratum"],
        "counts": manifest["counts"], "checkpoint": str(checkpoint_path), "log": str(log_path)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
