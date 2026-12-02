#!/usr/bin/env python3
"""Supplement breast/colorectal case queues using frozen Ollama v2 prefilter."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import re
import sys
import time
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_cantemist_density_inventory_javier as density  # noqa: E402
import classify_cantemist_primary_age_ollama as classifier  # noqa: E402

TARGETS = ("breast", "colorectal")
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


def write_jsonl(path: Path, row: dict[str, Any]) -> None:
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n")
        f.flush()


def build_supplement_queue(rows: list[dict[str, Any]], medians: dict[str, int | None],
                           processed: set[str], seed: int) -> list[dict[str, Any]]:
    candidates: dict[str, dict[str, Any]] = {}
    for row in rows:
        case_id = row["case_id"]
        if case_id in processed:
            continue
        proxy = row.get("regex_stratum_proxy")
        hits = set(filter(None, row.get("regex_stratum_hits", "").split("|")))
        source_group = None
        if proxy == "multiple_primary_review" and hits.intersection(TARGETS):
            source_group = "multiple_primary_review"
            for target in sorted(hits.intersection(TARGETS)):
                candidates[case_id] = {"case_id": case_id, "queue_source": source_group,
                                       "target_hint": target, "density_total": int(row["density_total"]),
                                       "regex_stratum_hits": row.get("regex_stratum_hits", "")}
        elif proxy in TARGETS and medians.get(proxy) is not None and int(row["density_total"]) < int(medians[proxy]):
            candidates[case_id] = {"case_id": case_id, "queue_source": "clean_below_median",
                                   "target_hint": proxy, "density_total": int(row["density_total"]),
                                   "regex_stratum_hits": row.get("regex_stratum_hits", "")}

    # Descending density, with a reproducible randomized order within equal-density ties.
    by_density: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for item in candidates.values():
        by_density[int(item["density_total"])].append(item)
    rng = random.Random(seed)
    ordered: list[dict[str, Any]] = []
    for score in sorted(by_density, reverse=True):
        bucket = by_density[score]
        rng.shuffle(bucket)
        ordered.extend(bucket)
    return ordered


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
    p.add_argument("--base-checkpoint", type=Path, default=ROOT / "data/analysis/cantemist_selection_v2_20261202/stratified_run_medianfix/checkpoint.jsonl")
    p.add_argument("--output-dir", type=Path, default=ROOT / "data/analysis/cantemist_selection_v2_20261202/stratified_run_supplement")
    p.add_argument("--dry-run", action="store_true", help="Build deterministic queue and validate inputs without model calls")
    args = p.parse_args()
    for path in (args.source_zip, args.markers, args.ages, args.variables, args.base_checkpoint):
        if not path.is_file():
            p.error(f"No existe la entrada: {path}")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    checkpoint_path = args.output_dir / "checkpoint.jsonl"
    manifest_path = args.output_dir / "manifest.json"
    queue_path = args.output_dir / "candidate_queue.json"
    log_path = args.output_dir / "runner.log"

    rows, _base_queues, density_summary = density.build(
        args.source_zip, args.markers, args.ages, args.variables, args.seed)
    base_rows = read_jsonl(args.base_checkpoint)
    processed_base = {str(r.get("case_id")) for r in base_rows}
    baseline_accepts = {g: {} for g in TARGETS}
    for row in base_rows:
        if row.get("decision") == "accepted" and row.get("assigned_stratum") in baseline_accepts:
            baseline_accepts[row["assigned_stratum"]][str(row["case_id"])] = row
    baseline_counts = {g: len(v) for g, v in baseline_accepts.items()}
    if baseline_counts != {"breast": 12, "colorectal": 6}:
        raise ValueError(f"Conteos base inesperados; revisión necesaria antes de suplementar: {baseline_counts}")

    supplement_rows = read_jsonl(checkpoint_path)
    processed_supplement = {str(r.get("case_id")) for r in supplement_rows}
    supplement_accepts = {g: {} for g in TARGETS}
    for row in supplement_rows:
        if row.get("decision") == "accepted" and row.get("assigned_stratum") in supplement_accepts:
            supplement_accepts[row["assigned_stratum"]][str(row["case_id"])] = row
    processed_all = processed_base | processed_supplement
    queue = build_supplement_queue(rows, density_summary["density_medians_by_stratum"], processed_all, args.seed)
    row_by_id = {r["case_id"]: r for r in rows}
    queue_path.write_text(json.dumps({"seed": args.seed, "targets": list(TARGETS),
        "items": queue, "density_medians": density_summary["density_medians_by_stratum"]},
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    manifest = {
        "schema_version": "cantemist-stratified-supplement-v1",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "seed": args.seed, "model": args.model, "prompt_version": classifier.PROMPT_VERSION,
        "temperature": 0, "num_predict": 512, "timeout_seconds": args.timeout,
        "target_per_stratum": args.target_per_stratum,
        "baseline_accepts_by_stratum": baseline_counts,
        "supplement_accepts_by_stratum": {g: len(supplement_accepts[g]) for g in TARGETS},
        "target_remaining": {g: max(0, args.target_per_stratum - baseline_counts[g] - len(supplement_accepts[g])) for g in TARGETS},
        "queue_size": len(queue),
        "queue_by_source": dict(Counter(item["queue_source"] for item in queue)),
        "queue_by_target_hint": dict(Counter(item["target_hint"] for item in queue)),
        "queue_density_counts": dict(Counter(str(item["density_total"]) for item in queue)),
        "density_medians": density_summary["density_medians_by_stratum"],
        "multiplicity_regex": [{"name": n, "pattern": ptn} for n, ptn in MULTIPLICITY_RULES],
        "inputs": {"zip": str(args.source_zip), "zip_sha256": sha256_file(args.source_zip),
                   "markers": str(args.markers), "markers_sha256": sha256_file(args.markers),
                   "ages": str(args.ages), "ages_sha256": sha256_file(args.ages),
                   "variables": str(args.variables), "variables_sha256": sha256_file(args.variables),
                   "base_checkpoint": str(args.base_checkpoint),
                   "base_checkpoint_sha256": sha256_file(args.base_checkpoint)},
        "base_checkpoint": str(args.base_checkpoint), "checkpoint": str(checkpoint_path),
        "queue_file": str(queue_path), "log": str(log_path), "status": "prepared",
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.dry_run:
        print(json.dumps({"dry_run": True, "baseline_accepts": baseline_counts,
            "target_remaining": manifest["target_remaining"], "queue_size": len(queue),
            "queue_by_source": manifest["queue_by_source"], "queue_by_target_hint": manifest["queue_by_target_hint"],
            "queue_density_counts": manifest["queue_density_counts"], "queue_file": str(queue_path)},
            ensure_ascii=False, indent=2))
        return 0

    started = datetime.now(timezone.utc)
    t0 = time.monotonic()
    counts = Counter()
    manifest.update({"status": "running", "started_at_utc": started.isoformat()})
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    combined_counts = {g: baseline_counts[g] + len(supplement_accepts[g]) for g in TARGETS}
    done = set(processed_supplement)
    with zipfile.ZipFile(args.source_zip) as archive, log_path.open("a", encoding="utf-8", buffering=1) as log:
        entries = classifier.canonical_case_entries(archive)
        log.write(f"START {started.isoformat()} model={args.model} seed={args.seed} queue={len(queue)} targets={TARGETS}\n")
        for position, item in enumerate(queue, start=1):
            if all(combined_counts[g] >= args.target_per_stratum for g in TARGETS):
                break
            case_id = item["case_id"]
            if case_id in done:
                continue
            info = row_by_id[case_id]
            source_text = classifier.decode_text(archive.read(entries[case_id]))
            base = {"case_id": case_id, "queue_source": item["queue_source"],
                    "target_hint": item["target_hint"], "regex_stratum_proxy": info["regex_stratum_proxy"],
                    "regex_stratum_hits": info["regex_stratum_hits"],
                    "source_path": info["source_path"], "source_sha256": info["source_sha256"],
                    "density_general": info["density_general"], "density_specific": info["density_specific"],
                    "density_total": info["density_total"], "processed_at_utc": datetime.now(timezone.utc).isoformat()}
            regex_hits = [name for name, pattern in MULTIPLICITY_RE if pattern.search(source_text)]
            if regex_hits:
                result = {**base, "status": "skipped_before_llm", "decision": "excluded_multiple_primary_regex",
                          "regex_hits": regex_hits}
                counts["multiplicity_regex_excluded"] += 1
            else:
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
                        elapsed += elapsed2
                        full_text_call = True
                    primary = validated["primary_site"]["category"]
                    assigned = primary if primary in {"breast", "lung", "colorectal"} else ("other" if primary == "prostate" else None)
                    prefilter_ok = (assigned is not None
                        and validated["multiple_primaries"]["status"] == "no"
                        and validated["adult"]["status"] == "yes"
                        and validated["primary_site"]["quote_literal_verified"]
                        and validated["age_at_presentation"]["quote_literal_verified"]
                        and validated["adult"]["quote_literal_verified"]
                        and not problems)
                    is_target = assigned in TARGETS
                    has_room = is_target and combined_counts[assigned] < args.target_per_stratum
                    decision = ("accepted" if prefilter_ok and has_room else
                                "rejected_target_full" if prefilter_ok and is_target else
                                "rejected_other_stratum_full" if prefilter_ok else
                                "rejected_llm_prefilter")
                    result = {**base, "status": "ok", "decision": decision,
                        "assigned_stratum": assigned, "prefilter_passed": prefilter_ok,
                        "classification": validated, "validation_diagnostics": problems,
                        "prompt_version": classifier.PROMPT_VERSION, "prompt_sha256": prompt_hash,
                        "model": args.model, "elapsed_seconds": round(elapsed, 3),
                        "used_full_text_recovery": full_text_call, "ollama_metadata": metadata}
                    counts[decision] += 1
                    if decision == "accepted":
                        supplement_accepts[assigned][case_id] = result
                        combined_counts[assigned] += 1
                except Exception as exc:
                    result = {**base, "status": "error", "decision": "error",
                              "error_type": type(exc).__name__, "error": str(exc)[:500], "model": args.model}
                    counts["errors"] += 1
            write_jsonl(checkpoint_path, result)
            done.add(case_id)
            log.write(json.dumps({"position": position, "case_id": case_id,
                "decision": result["decision"], "target_hint": item["target_hint"],
                "assigned_stratum": result.get("assigned_stratum"), "counts": dict(counts),
                "combined_accepts": combined_counts}, ensure_ascii=False) + "\n")

    ended = datetime.now(timezone.utc)
    manifest.update({"status": "finished", "ended_at_utc": ended.isoformat(),
        "elapsed_seconds": round(time.monotonic() - t0, 2), "counts": dict(counts),
        "supplement_accepts_by_stratum": {g: len(supplement_accepts[g]) for g in TARGETS},
        "combined_accepts_by_stratum": combined_counts,
        "target_reached_by_stratum": {g: combined_counts[g] >= args.target_per_stratum for g in TARGETS},
        "cases_processed_this_run": len(done) - len(processed_supplement)})
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": manifest["status"], "combined_accepts": combined_counts,
        "supplement_accepts": manifest["supplement_accepts_by_stratum"], "counts": manifest["counts"],
        "checkpoint": str(checkpoint_path), "log": str(log_path)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
