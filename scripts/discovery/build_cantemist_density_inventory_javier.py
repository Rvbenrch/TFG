#!/usr/bin/env python3
"""Build regex density inventories and randomized shortlists from Javier's list.

This is a deterministic text-proxy step. It does not call an LLM and does not
approve age, primary site, or clinical relevance.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import re
import sys
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from classify_cantemist_markers_gemini import canonical_case_entries, decode_text  # noqa: E402

DEFAULT_ZIP = ROOT / "data/discovery/spanish_cantemist/cantemist.zip"
DEFAULT_MARKERS = ROOT / "data/analysis/cantemist_marker_screen_result.csv"
DEFAULT_AGES = ROOT / "data/analysis/age_screening_cantemist_20261202/explicit_age_inventory.csv"
DEFAULT_VARIABLES = ROOT / "config/variables_javier_v1.json"
DEFAULT_OUT = ROOT / "data/analysis/cantemist_selection_v2_20261202"
SEED = 20261202
GROUPS = ("breast", "lung", "colorectal", "other")

STRATUM_PATTERNS: dict[str, tuple[str, ...]] = {
    "breast": (r"\b(?:mama|mamario|mamaria|ductal mamario|carcinoma lobulillar)\b",),
    "lung": (r"\b(?:pulm[oó]n|pulmonar|broncopulmonar|c[aá]ncer de pulm[oó]n)\b",),
    "colorectal": (r"\b(?:colorrectal|colorectal|colon|recto|rectal|sigmoide|rectosigmoide)\b",),
    "other": (r"\b(?:pr[oó]stata|prost[aá]tico|p[aá]ncreas|pancre[aá]tico|ovario|ov[aá]rico|est[oó]mago|g[aá]strico|h[ií]gado|hep[aá]tico|ri[nñ][oó]n|renal|tiroides|cerebral|cabeza y cuello|melanoma|linfoma|leucemia|sarcoma|vejiga|endometrio)\b",),
}
STRATUM_RE = {k: tuple(re.compile(x, re.I) for x in v) for k, v in STRATUM_PATTERNS.items()}


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def natural_key(value: str) -> tuple[str, int, str]:
    m = re.fullmatch(r"(.*?)(\d+)", value)
    return (m.group(1), int(m.group(2)), value) if m else (value, -1, value)


def load_variables(path: Path) -> tuple[dict[str, list[dict[str, Any]]], dict[str, dict[str, list[re.Pattern[str]]]]]:
    config = json.loads(path.read_text(encoding="utf-8"))
    groups = config["groups"]
    compiled: dict[str, dict[str, list[re.Pattern[str]]]] = {}
    for group, variables in groups.items():
        compiled[group] = {}
        for item in variables:
            aliases = item.get("aliases", [])
            patterns = []
            for alias in aliases:
                escaped = re.escape(alias.strip()).replace(r"\ ", r"\s+")
                patterns.append(re.compile(rf"(?<!\w){escaped}(?!\w)", re.I))
            compiled[group][item["id"]] = patterns
    return groups, compiled


def match_vars(text: str, compiled: dict[str, dict[str, list[re.Pattern[str]]]]) -> dict[str, list[str]]:
    return {group: [var_id for var_id, patterns in variables.items()
                    if any(pattern.search(text) for pattern in patterns)]
            for group, variables in compiled.items()}


def proxy_stratum(text: str) -> tuple[str, list[str]]:
    hits = [group for group, patterns in STRATUM_RE.items()
            if any(pattern.search(text) for pattern in patterns)]
    if len(hits) == 1:
        return hits[0], hits
    if len(hits) > 1:
        return "multiple_primary_review", hits
    return "unclassified", hits


def read_candidates(marker_path: Path, age_path: Path) -> tuple[set[str], dict[str, dict[str, str]], dict[str, dict[str, str]]]:
    markers = {r["case_id"]: r for r in csv.DictReader(marker_path.open("r", encoding="utf-8-sig", newline="")) if r.get("case_id")}
    ages = {r["case_id"]: r for r in csv.DictReader(age_path.open("r", encoding="utf-8-sig", newline="")) if r.get("case_id")}
    marker_ids = {k for k, r in markers.items() if r.get("marker_information", "").strip().casefold() == "true"}
    adult_age_candidates = {k for k, r in ages.items() if r.get("age_status") == "adult_age_candidate_pending_review"}
    return marker_ids & adult_age_candidates, markers, ages


def build(zip_path: Path, marker_path: Path, age_path: Path, variables_path: Path, seed: int) -> tuple[list[dict[str, Any]], dict[str, list[str]], dict[str, Any]]:
    config = json.loads(variables_path.read_text(encoding="utf-8"))
    blocks, compiled = load_variables(variables_path)
    candidate_set, markers, ages = read_candidates(marker_path, age_path)
    rows: list[dict[str, Any]] = []
    with zipfile.ZipFile(zip_path) as archive:
        entries = canonical_case_entries(archive)
        missing = candidate_set - set(entries)
        if missing:
            raise ValueError(f"{len(missing)} candidatos no aparecen en ZIP; primero {sorted(missing, key=natural_key)[0]}")
        for case_id in sorted(candidate_set, key=natural_key):
            raw = archive.read(entries[case_id])
            source = decode_text(raw)
            proxy, hits = proxy_stratum(source)
            matched = match_vars(source, compiled)
            general = matched.get("general", [])
            specific = matched.get(proxy, []) if proxy in {"breast", "lung", "colorectal"} else []
            all_vars = {**matched}
            # Candidate stratum scoring is not final until the LLM establishes
            # primary site. For the 'other' proxy only general variables score.
            rows.append({
                "case_id": case_id,
                "source_path": getattr(entries[case_id], "filename", str(entries[case_id])),
                "source_sha256": sha256_bytes(raw),
                "marker_screen_positive_automatic": True,
                "age_screen_candidate_status": ages[case_id].get("age_status", ""),
                "age_values_years_candidate": ages[case_id].get("age_values_years", ""),
                "regex_stratum_proxy": proxy,
                "regex_stratum_hits": "|".join(hits),
                "density_general": len(general),
                "density_general_denominator": len(blocks["general"]),
                "density_specific": len(specific),
                "density_specific_denominator": len(blocks.get(proxy, [])) if proxy in {"breast", "lung", "colorectal"} else 0,
                "density_total": len(general) + len(specific),
                "general_variable_ids": "|".join(general),
                "specific_variable_ids": "|".join(specific),
                "all_variable_ids_by_block": json.dumps(all_vars, ensure_ascii=False, separators=(",", ":")),
                "text_length_chars": len(source),
                "age_human_confirmed": False,
                "primary_site_confirmed": False,
                "method": "Versioned Javier aliases compiled as literal regex; non-clinical proxy only",
            })

    pools = {g: [r for r in rows if r["regex_stratum_proxy"] == g] for g in GROUPS}
    thresholds: dict[str, int | None] = {}
    queues: dict[str, list[str]] = {}
    for group in GROUPS:
        pool = pools[group]
        if not pool:
            thresholds[group], queues[group] = None, []
            continue
        values = sorted(int(r["density_total"]) for r in pool)
        median = values[len(values) // 2]  # upper middle, deterministic
        thresholds[group] = median
        eligible = [r for r in pool if int(r["density_total"]) >= median]
        rng = random.Random(seed ^ (sum(ord(c) for c in group) << 8))
        rng.shuffle(eligible)
        queues[group] = [r["case_id"] for r in eligible]
        ranks = {case_id: rank for rank, case_id in enumerate(queues[group], start=1)}
        for row in pool:
            row["density_stratum_median_cutoff"] = median
            row["above_or_equal_median"] = int(row["density_total"]) >= median
            row["randomized_queue_rank"] = ranks.get(row["case_id"], "")
    summary = {
        "schema_version": "cantemist-density-javier-v1",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "seed": seed,
        "candidate_count": len(rows),
        "counts_by_regex_proxy": dict(Counter(r["regex_stratum_proxy"] for r in rows)),
        "density_medians_by_stratum": thresholds,
        "queue_lengths": {k: len(v) for k, v in queues.items()},
        "variables_by_block": {k: len(v) for k, v in blocks.items()},
        "variables_config_path": str(variables_path),
        "variables_config_sha256": sha256_bytes(variables_path.read_bytes()),
        "inputs": {"zip": str(zip_path), "zip_sha256": sha256_bytes(zip_path.read_bytes()),
                   "markers": str(marker_path), "markers_sha256": sha256_bytes(marker_path.read_bytes()),
                   "ages": str(age_path), "ages_sha256": sha256_bytes(age_path.read_bytes())},
        "limitations": ["Regex strata are candidate queues, not primary-site labels.",
                        "Density counts mentioned variables, not validated clinical facts or document quality.",
                        "Adult-age status remains a candidate pending the case classifier and human review.",
                        "Cases with multiple regex stratum groups are excluded from this first selection round."]
    }
    return rows, queues, summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-zip", type=Path, default=DEFAULT_ZIP)
    parser.add_argument("--markers", type=Path, default=DEFAULT_MARKERS)
    parser.add_argument("--ages", type=Path, default=DEFAULT_AGES)
    parser.add_argument("--variables", type=Path, default=DEFAULT_VARIABLES)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    for path in (args.source_zip, args.markers, args.ages, args.variables):
        if not path.is_file():
            parser.error(f"No existe la entrada: {path}")
    rows, queues, summary = build(args.source_zip, args.markers, args.ages, args.variables, args.seed)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    columns = list(rows[0]) if rows else []
    with (args.output_dir / "density_inventory.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns); writer.writeheader(); writer.writerows(rows)
    (args.output_dir / "candidate_queues.json").write_text(json.dumps({"seed": args.seed, "groups": queues}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary["outputs"] = {"inventory_csv": str(args.output_dir / "density_inventory.csv"),
                           "queues_json": str(args.output_dir / "candidate_queues.json")}
    (args.output_dir / "density_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
