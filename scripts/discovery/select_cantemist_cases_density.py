#!/usr/bin/env python3
"""Deterministic CANTEMIST density inventory and stratified case selection.

No LLM/API/model is called. Tumor labels and variable counts are transparent
regex proxies for descriptive exploration, not clinical annotations.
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
DEFAULT_OUT = ROOT / "data/analysis/cantemist_density_selection_20261202"
SEED = 20261202
GROUPS = ("breast", "lung", "colorectal", "other")

# Provisional proxies. Replace/extend only after matching Javier's 16-Nov list.
VARIABLE_PATTERNS: dict[str, tuple[str, ...]] = {
    "age_sex": (r"\b\d{1,3}\s+años\b", r"\b(?:mujer|var[oó]n|hombre|paciente femenina|paciente masculino)\b"),
    "cancer_diagnosis": (r"\b(?:c[aá]ncer|carcinoma|adenocarcinoma|neoplasia|tumor maligno|sarcoma|linfoma)\b",),
    "histology_morphology": (r"\b(?:adenocarcinoma|carcinoma (?:ductal|lobulillar|escamoso|epidermoide|microc[ií]tico)|sarcoma|linfoma|melanoma|grado\s+[1-4]|bien diferenciado|moderadamente diferenciado|poco diferenciado)\b",),
    "stage_tnm": (r"\b(?:estadio\s+(?:[0-4i]+|[ivx]+)|(?:p|c|y)?t\s*[0-4x][a-d]?\s*n\s*[0-3x]\s*m\s*[0-1x]|tnm)\b",),
    "biomarkers": (r"\b(?:her[- ]?2|ki[- ]?67|ki67|receptores? (?:de )?(?:estr[oó]geno|progesterona)|\b(?:egfr|kras|braf|alk|ros1|brca1|brca2|pdl1|pd-l1|msi|mss|cea|ca\s?15[.,]?3|ca\s?19[.,]?9|ca\s?125)\b)\b",),
    "diagnostic_tests_imaging": (r"\b(?:tomograf[ií]a|\btc\b|\brm\b|resonancia|pet[- ]?tc|mamograf[ií]a|ecograf[ií]a|colonoscopia|broncoscopia|biopsia|radiograf[ií]a|gammagraf[ií]a|punci[oó]n)\b",),
    "pathology_report": (r"\b(?:anatom[ií]a patol[oó]gica|inmunohistoqu[ií]mica|pieza quir[uú]rgica|muestra histol[oó]gica|biopsia|cito(?:log[ií]a)?)\b",),
    "treatment": (r"\b(?:quimioterapia|radioterapia|hormonoterapia|inmunoterapia|cirug[ií]a|resecci[oó]n|mastectom[ií]a|colectom[ií]a|lobectom[ií]a|carboplatino|cisplatino|oxaliplatino|capecitabina|pembrolizumab|trastuzumab|letrozol|tamoxifeno|tratamiento adyuvante)\b",),
    "timeline_dates": (r"\b(?:19|20)\d{2}\b", r"\b\d{1,2}[/-]\d{1,2}[/-](?:\d{2}|\d{4})\b", r"\b(?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\s+de\s+(?:19|20)\d{2}\b"),
    "evolution_response": (r"\b(?:respuesta (?:completa|parcial)|progresi[oó]n|reca[ií]da|recidiva|estable|sin progresi[oó]n|remisi[oó]n|resistente|toxicidad|evoluci[oó]n)\b",),
    "outcome": (r"\b(?:falleci[oó]|fallecimiento|muri[oó]|vivo|viva|sin enfermedad|libre de enfermedad|alta hospitalaria|seguimiento)\b",),
}

TUMOR_PATTERNS: dict[str, tuple[str, ...]] = {
    "breast": (r"\b(?:mama|mamario|mamaria|ductal mamario|carcinoma lobulillar)\b",),
    "lung": (r"\b(?:pulm[oó]n|pulmonar|broncopulmonar|c[aá]ncer de pulm[oó]n)\b",),
    "colorectal": (r"\b(?:colorrectal|colorectal|colon|recto|rectal|sigmoide|rectosigmoide)\b",),
    "other": (r"\b(?:pr[oó]stata|prost[aá]tico|p[aá]ncreas|pancre[aá]tico|ovario|ov[aá]rico|est[oó]mago|g[aá]strico|h[ií]gado|hep[aá]tico|ri[nñ][oó]n|renal|tiroides|cerebral|cabeza y cuello|melanoma|linfoma|leucemia|sarcoma|vejiga|endometrio)\b",),
}

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def compile_patterns(patterns: dict[str, tuple[str, ...]]) -> dict[str, tuple[re.Pattern[str], ...]]:
    return {name: tuple(re.compile(p, re.I) for p in variants) for name, variants in patterns.items()}

VAR_RE = compile_patterns(VARIABLE_PATTERNS)
TUMOR_RE = compile_patterns(TUMOR_PATTERNS)

def has_match(text: str, patterns: tuple[re.Pattern[str], ...]) -> bool:
    return any(p.search(text) for p in patterns)

def tumor_group(text: str) -> tuple[str, str, list[str]]:
    hits = [name for name, pats in TUMOR_RE.items() if has_match(text, pats)]
    target_hits = [g for g in hits if g != "other"]
    if len(target_hits) > 1:
        return "multiple_primary_review", "multiple tumor-site keyword groups", hits
    if len(target_hits) == 1:
        return target_hits[0], "single tumor-site keyword group; primary attribution unverified", hits
    if "other" in hits:
        return "other", "other-site keyword proxy; primary attribution unverified", hits
    return "unclassified", "no mapped primary-site keyword; do not infer 'other' from a generic neoplasm term", hits

def load_candidate_sets(marker_rows: list[dict[str, str]], age_rows: list[dict[str, str]]) -> tuple[set[str], dict[str, dict[str, str]]]:
    marker = {r["case_id"] for r in marker_rows if r.get("case_id") and r.get("marker_information", "").strip().lower() == "true"}
    eligible_age = {r["case_id"]: r for r in age_rows if r.get("age_status") == "adult_age_candidate_pending_review"}
    return marker & set(eligible_age), eligible_age

def inventory(zip_path: Path, marker_path: Path, age_path: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    marker_rows, age_rows = read_csv(marker_path), read_csv(age_path)
    candidates, eligible_age = load_candidate_sets(marker_rows, age_rows)
    marker_lookup = {r["case_id"]: r for r in marker_rows if r.get("case_id")}
    rows: list[dict[str, Any]] = []
    with zipfile.ZipFile(zip_path) as zf:
        entries = canonical_case_entries(zf)
        missing = sorted(candidates - set(entries))
        if missing:
            raise ValueError(f"{len(missing)} adult-age marker candidates missing from ZIP; first: {missing[0]}")
        for case_id in sorted(candidates, key=lambda x: int(re.search(r"\d+$", x).group())):
            entry = entries[case_id]
            raw = zf.read(entry)
            text = decode_text(raw)
            group, group_reason, group_hits = tumor_group(text)
            present = [name for name, pats in VAR_RE.items() if has_match(text, pats)]
            marker_flag = marker_lookup.get(case_id, {}).get("marker_information", "").strip().lower() == "true"
            if marker_flag and "biomarkers" not in present:
                present.append("biomarkers")
            ages = eligible_age[case_id].get("age_values_years", "")
            source_path = entry.filename if hasattr(entry, "filename") else str(entry)
            rows.append({
                "case_id": case_id,
                "source_path": source_path,
                "source_sha256": hashlib.sha256(raw).hexdigest(),
                "adult_age_candidate": True,
                "adult_human_confirmed": False,
                "age_values_years_candidate": ages,
                "tumor_stratum_proxy": group,
                "tumor_group_keyword_hits": "|".join(group_hits),
                "tumor_group_rule": group_reason,
                "multiple_primary_review": group == "multiple_primary_review",
                "marker_screen_positive_automatic": marker_flag,
                "present_proxy_variables": "|".join(present),
                "proxy_variable_count": len(set(present)),
                "proxy_variable_denominator": len(VARIABLE_PATTERNS),
                "proxy_density_ratio": round(len(set(present)) / len(VARIABLE_PATTERNS), 4),
                "proxy_method": "Spanish regex dictionary + Gemini marker-screen label; not validated",
            })
    meta = {
        "marker_screen_rows": len(marker_rows),
        "marker_positive_ids": sum(1 for r in marker_rows if r.get("marker_information", "").strip().lower() == "true"),
        "unique_single_adult_age_candidates": len(eligible_age),
        "intersection_candidates_scanned": len(rows),
        "counts_by_proxy_stratum": dict(Counter(r["tumor_stratum_proxy"] for r in rows)),
        "counts_by_proxy_density": dict(Counter(str(r["proxy_variable_count"]) for r in rows)),
    }
    return rows, meta

def select_sample(rows: list[dict[str, Any]], seed: int = SEED) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    rng = random.Random(seed)
    chosen: list[dict[str, Any]] = []
    counts: dict[str, Any] = {}
    dev_n = {"breast": 3, "lung": 2, "colorectal": 3, "other": 2}
    for group in GROUPS:
        pool = [r for r in rows if r["tumor_stratum_proxy"] == group and not r["multiple_primary_review"]]
        if len(pool) < 15:
            raise ValueError(f"Only {len(pool)} unambiguous candidates for {group}; cannot select 15 without changing criteria")
        # Restrict to at-or-above group median proxy density, then sample at random.
        densities = sorted(int(r["proxy_variable_count"]) for r in pool)
        cutoff = densities[(len(densities) - 1) // 2]
        eligible = [r for r in pool if int(r["proxy_variable_count"]) >= cutoff]
        rng.shuffle(eligible)
        picked = eligible[:15]
        if len(picked) < 15:
            raise ValueError(f"Only {len(picked)} candidates at/above median density for {group}")
        for i, row in enumerate(picked):
            item = dict(row)
            item["sample_stratum"] = group
            item["sample_position_in_stratum"] = i + 1
            chosen.append(item)
        counts[group] = {"eligible_unambiguous": len(pool), "median_density_cutoff": cutoff,
                         "eligible_at_or_above_cutoff": len(eligible), "selected": 15,
                         "development_selected": dev_n[group], "test_selected": 15 - dev_n[group]}
    # Split within each stratum using an independently derived deterministic stream.
    split_rng = random.Random(seed ^ 0x5EED)
    for group in GROUPS:
        group_rows = [r for r in chosen if r["sample_stratum"] == group]
        split_rng.shuffle(group_rows)
        n_dev = dev_n[group]
        dev_ids = {r["case_id"] for r in group_rows[:n_dev]}
        for r in chosen:
            if r["sample_stratum"] == group:
                r["partition"] = "development" if r["case_id"] in dev_ids else "test"
    chosen.sort(key=lambda r: (GROUPS.index(r["sample_stratum"]), r["partition"], r["case_id"]))
    return chosen, {"seed": seed, "target_n": 60, "selected_n": len(chosen), "development_n": 10,
                    "test_n": 50, "strata": counts,
                    "selection_note": "15 per stratum, unambiguous site-keyword proxy, at/above median proxy density; adult age remains unconfirmed."}

def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError("Refusing to write empty CSV")
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--zip", type=Path, default=DEFAULT_ZIP)
    p.add_argument("--markers", type=Path, default=DEFAULT_MARKERS)
    p.add_argument("--ages", type=Path, default=DEFAULT_AGES)
    p.add_argument("--output-dir", type=Path, default=DEFAULT_OUT)
    p.add_argument("--seed", type=int, default=SEED)
    args = p.parse_args()
    for file in (args.zip, args.markers, args.ages):
        if not file.is_file():
            p.error(f"Input file does not exist: {file}")
    rows, input_summary = inventory(args.zip, args.markers, args.ages)
    sample, sample_summary = select_sample(rows, args.seed)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(args.output_dir / "density_inventory.csv", rows)
    write_csv(args.output_dir / "sample_60_development_test.csv", sample)
    summary = {
        "schema_version": "cantemist-density-selection-provisional-v1",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "method": "regex and deterministic stratified sampling; no model calls",
        "inputs": {"zip": str(args.zip), "zip_sha256": sha256(args.zip),
                   "marker_csv": str(args.markers), "marker_csv_sha256": sha256(args.markers),
                   "age_inventory_csv": str(args.ages), "age_inventory_sha256": sha256(args.ages)},
        "provisional_variables": {k: list(v) for k, v in VARIABLE_PATTERNS.items()},
        "input_summary": input_summary,
        "sample_summary": sample_summary,
        "limitations": ["Javier's original variable list from 16-Nov was not present among project files located; dictionary is a transparent proxy pending exact alignment.",
                        "tumor groups are keyword proxies; CANTEMIST CIE-O morphology annotations do not by themselves establish primary site.",
                        "adult_age_candidate_pending_review is not human confirmation of adult status.",
                        "marker_information and all regex hits are prior/automatic evidence, not clinically validated labels.",
                        "no clinical narrative text is copied into output; each case is linked by ID, source path, and SHA-256."]
    }
    out_json = args.output_dir / "summary.json"
    out_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output_dir": str(args.output_dir), "input_summary": input_summary,
                      "sample_summary": sample_summary, "strata_selected": Counter(r["sample_stratum"] for r in sample),
                      "partitions": Counter(r["partition"] for r in sample)}, ensure_ascii=False, indent=2, default=dict))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
