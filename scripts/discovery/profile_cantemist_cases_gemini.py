"""Build evidence-linked clinical information profiles for unique CANTEMIST cases.

One API request is made per case. Results are appended to JSONL and can be resumed.
The execution limit is a number of cases per run (CLI default 1; increase explicitly
with --limit), not one giant prompt.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import os
import re
import threading
import time
import tkinter as tk
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Any

from classify_cantemist_markers_gemini import (
    MODEL_DEFAULT,
    canonical_case_entries,
    decode_text,
    normalize_for_match,
)


PROMPT_VERSION = "cantemist-clinical-profile-v0.6-measurements"
NORMALIZATION_VERSION = "clinical-profile-normalizer-v1.3-measurements"
DEFAULT_ZIP = Path.home() / "Downloads" / "cantemist.zip"
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT = PROJECT_ROOT / "data" / "analysis" / "cantemist_case_profiles_gemini.jsonl"
MAX_BATCH_SIZE = 500
PILOT_SIZE = 20
CLI_DEFAULT_LIMIT = 1
FIELDS = (
    "age_sex",
    "patient_context",
    "clinical_measurements",
    "presenting_symptoms",
    "associated_diagnoses",
    "cancer_diagnosis",
    "histology_morphology",
    "stage_tnm",
    "biomarkers",
    "diagnostic_tests_imaging",
    "pathology_report",
    "treatment",
    "timeline_dates",
    "evolution_response",
    "outcome",
)
VALID_STATES = {"present", "explicitly_absent", "not_mentioned", "uncertain"}

PROMPT_TEMPLATE = """Review the supplied Spanish oncology text in two ordered stages. This is an information inventory, not a diagnosis and not a clinical recommendation.

Stage 1 — classify clinical relevance for this specific patient:
- clinical_information: yes | no | uncertain
- clinical_information_rationale: one concise Spanish sentence explaining the decision, grounded only in the text.
- clinical_information_evidence_quotes: one or two short exact, contiguous quotations from the text supporting the classification.
Use yes when the text contains at least one patient-specific clinical fact relevant to describing the case, such as a diagnosis, histology, biomarker/result, symptom, vital sign/measurement, diagnostic test/finding, treatment, clinical timeline, evolution, or outcome. Scientific background, cohort-level statistics, headings, and administrative metadata alone do not count. Use no only when the text clearly contains no patient-specific clinical information. Use uncertain when the text is too fragmentary, ambiguous, or corrupted to decide. Do not classify a failed extraction as no.

Stage 2 — inventory the patient-specific facts by field below. If Stage 1 is yes, make a careful second pass through the whole text before returning the fields. If all fields would be not_mentioned while clinical_information is yes, re-check for omissions. Never invent details.

For every field below return:
- status: present | explicitly_absent | not_mentioned | uncertain
- value: one short, exact, contiguous excerpt copied verbatim from the case, otherwise null. For present/explicitly_absent, it must be identical to one item in evidence_quotes.
- evidence_quotes: one to three short exact, contiguous substrings copied from the case, otherwise an empty array. Do not paraphrase, translate, correct spelling, expand abbreviations, or combine separate source fragments.

Fields:
age_sex (age and sex/gender only if stated), patient_context (relevant comorbidities, medical history, smoking and other risk factors), clinical_measurements (patient-specific vital signs and measured values such as blood pressure, heart rate, temperature, oxygen saturation, weight, or performance scores; preserve units and context), presenting_symptoms (patient-specific symptoms and signs), associated_diagnoses (paraneoplastic or other associated diagnoses, distinct from the primary cancer), cancer_diagnosis (primary cancer and site), histology_morphology (histologic diagnosis/morphology only; do not repeat marker results here), stage_tnm, biomarkers (all named immunohistochemical, molecular/genetic, serum and other patient-specific biomarkers, with explicit results), diagnostic_tests_imaging (tests and findings), pathology_report (specimen/pathology findings), treatment (interventions and explicit dates if available), timeline_dates (only clinically relevant dates/sequence), evolution_response (response, progression, recurrence), outcome (status or outcome explicitly reported).

Rules:
1. Use only patient-specific facts in the supplied case. Do not use medical background knowledge to fill gaps.
2. not_mentioned means this text does not state the information. Do not turn it into a negative clinical finding.
3. explicitly_absent is allowed only when the text explicitly says a finding/feature is absent or negative; include the wording as evidence.
4. If unsure whether a phrase belongs to the patient or what it means, use uncertain.
5. Do not infer an adult age, stage, primary site, treatment response, or outcome.
6. Each present or explicitly_absent field must have one to three exact, short, contiguous evidence_quotes from the input. Preserve original spelling and punctuation. Never use ellipses, paraphrases, or join non-adjacent text in a quote. Every quote must occur in the input.
7. Return all fields, even if not mentioned. Keep each excerpt concise; do not reproduce the whole case.

Return ONLY valid JSON with this shape:
{{
  "clinical_information": "uncertain",
  "clinical_information_rationale": "No se puede determinar con seguridad a partir del fragmento disponible.",
  "clinical_information_evidence_quotes": [],
  "fields": {{
    "age_sex": {{"status":"not_mentioned","value":null,"evidence_quotes":[]}},
    "patient_context": {{"status":"not_mentioned","value":null,"evidence_quotes":[]}},
    "clinical_measurements": {{"status":"not_mentioned","value":null,"evidence_quotes":[]}},
    "presenting_symptoms": {{"status":"not_mentioned","value":null,"evidence_quotes":[]}},
    "associated_diagnoses": {{"status":"not_mentioned","value":null,"evidence_quotes":[]}},
    "cancer_diagnosis": {{"status":"not_mentioned","value":null,"evidence_quotes":[]}},
    "histology_morphology": {{"status":"not_mentioned","value":null,"evidence_quotes":[]}},
    "stage_tnm": {{"status":"not_mentioned","value":null,"evidence_quotes":[]}},
    "biomarkers": {{"status":"not_mentioned","value":null,"evidence_quotes":[]}},
    "diagnostic_tests_imaging": {{"status":"not_mentioned","value":null,"evidence_quotes":[]}},
    "pathology_report": {{"status":"not_mentioned","value":null,"evidence_quotes":[]}},
    "treatment": {{"status":"not_mentioned","value":null,"evidence_quotes":[]}},
    "timeline_dates": {{"status":"not_mentioned","value":null,"evidence_quotes":[]}},
    "evolution_response": {{"status":"not_mentioned","value":null,"evidence_quotes":[]}},
    "outcome": {{"status":"not_mentioned","value":null,"evidence_quotes":[]}}
  }}
}}

CASE ID: {case_id}
TEXT:
{case_text}
"""


def request_profile(api_key: str, model: str, case_id: str, text: str) -> tuple[dict[str, Any], dict[str, Any]]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{urllib.parse.quote(model, safe='-')}:generateContent"
    prompt = PROMPT_TEMPLATE.format(case_id=case_id, case_text=text)
    body = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0},
    }
    request = urllib.request.Request(
        url,
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        response_body = exc.read().decode("utf-8", errors="replace").strip()
        if response_body:
            try:
                response_body = json.dumps(json.loads(response_body), ensure_ascii=False)
            except json.JSONDecodeError:
                pass
            response_body = response_body[:4000]
        detail = f": {response_body}" if response_body else ""
        raise RuntimeError(f"HTTP Error {exc.code} {exc.reason}{detail}") from exc
    parts = (payload.get("candidates") or [{}])[0].get("content", {}).get("parts", [])
    raw = "".join(part.get("text", "") for part in parts if isinstance(part, dict)).strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.I)
    if not raw:
        raise ValueError("Gemini devolvió una respuesta vacía")
    parsed = json.loads(raw)
    if not isinstance(parsed, dict) or not isinstance(parsed.get("fields"), dict):
        raise ValueError("Respuesta JSON sin objeto 'fields'")
    return payload, parsed


def normalize_profile(fields: dict[str, Any], text: str) -> tuple[dict[str, Any], list[str]]:
    normalized: dict[str, Any] = {}
    errors: list[str] = []
    for field in FIELDS:
        item = fields.get(field)
        if not isinstance(item, dict):
            normalized[field] = {"status": "uncertain", "value": None, "model_value": None, "evidence_quotes": [], "evidence_found": []}
            errors.append(f"missing or invalid field: {field}")
            continue
        status = str(item.get("status", "uncertain")).strip()
        model_value = item.get("value")
        raw_quotes = item.get("evidence_quotes")
        if raw_quotes is None and item.get("evidence_quote"):
            raw_quotes = [item.get("evidence_quote")]
        if not isinstance(raw_quotes, list):
            raw_quotes = []
        quotes = [str(q).strip() for q in raw_quotes if q and str(q).strip()]
        if status not in VALID_STATES:
            errors.append(f"invalid status for {field}: {status}")
            status = "uncertain"
        evidence_found = [normalize_for_match(q) in normalize_for_match(text) for q in quotes]
        normalized_value = str(model_value).strip() if model_value is not None else ""
        verified_quotes = [quote for quote, found in zip(quotes, evidence_found) if found]
        if status in {"present", "explicitly_absent"} and (not quotes or not all(evidence_found)):
            errors.append(f"evidence missing or not found: {field}")
        if status in {"present", "explicitly_absent"}:
            if normalized_value and not any(normalize_for_match(normalized_value) == normalize_for_match(q) for q in quotes):
                errors.append(f"value is not identical to a cited source excerpt: {field}")
            if verified_quotes:
                # Do not pass a model paraphrase downstream as a fact. The
                # profiled value is the exact source text selected as evidence;
                # the original model value remains available for auditing.
                value = "\n".join(verified_quotes)
                if not all(evidence_found):
                    status = "uncertain"
            else:
                status = "uncertain"
                value = None
                errors.append(f"no verifiable source excerpt remains for {field}; downgraded to uncertain")
        elif status == "uncertain":
            if normalized_value and not any(normalize_for_match(normalized_value) == normalize_for_match(q) for q in quotes):
                errors.append(f"uncertain model value is not identical to a cited source excerpt: {field}")
            value = "\n".join(verified_quotes) if verified_quotes else None
        if status == "not_mentioned":
            has_value = model_value is not None and bool(str(model_value).strip())
            if has_value or quotes:
                errors.append(f"not_mentioned field included value/evidence: {field}")
            value = None
            model_value = None
            quotes = []
            evidence_found = []
        normalized[field] = {
            "status": status,
            "value": value,
            "model_value": model_value,
            "evidence_quotes": quotes,
            "evidence_found": evidence_found,
        }
    return normalized, errors


def normalize_clinical_presence(raw: dict[str, Any], text: str) -> tuple[dict[str, Any], list[str]]:
    status = str(raw.get("clinical_information", "uncertain")).strip().lower()
    errors: list[str] = []
    if status not in {"yes", "no", "uncertain"}:
        errors.append(f"invalid clinical_information status: {status}")
        status = "uncertain"
    raw_quotes = raw.get("clinical_information_evidence_quotes", [])
    if not isinstance(raw_quotes, list):
        raw_quotes = []
    quotes = [str(q).strip() for q in raw_quotes if q and str(q).strip()]
    rationale = str(raw.get("clinical_information_rationale", "")).strip()
    if not rationale:
        errors.append("clinical relevance rationale missing")
    found = [normalize_for_match(q) in normalize_for_match(text) for q in quotes]
    if status == "yes" and (not quotes or not all(found)):
        errors.append("clinical relevance classification lacks verifiable evidence")
        status = "uncertain"
    if status == "no":
        errors.append("negative clinical relevance classification requires human confirmation")
    return {"status": status, "rationale": rationale, "evidence_quotes": quotes, "evidence_found": found}, errors


def completed_records(path: Path, model: str) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    if path.exists():
        with path.open("r", encoding="utf-8") as stream:
            for line in stream:
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if row.get("status") == "ok" and row.get("model") == model and row.get("prompt_version") == PROMPT_VERSION:
                    result[row["case_id"]] = row
    return result


def export_csv(jsonl_path: Path, csv_path: Path) -> int:
    # Keep one latest record per case *and* model. Reusing a JSONL with a new
    # model must not silently replace an earlier model's exported result.
    records: dict[tuple[str, str], dict[str, Any]] = {}
    with jsonl_path.open("r", encoding="utf-8") as stream:
        for line in stream:
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if row.get("status") == "ok" and row.get("prompt_version") == PROMPT_VERSION and row.get("case_id"):
                key = (row["case_id"], str(row.get("model") or "(modelo desconocido)"))
                records[key] = row
    if not records:
        return 0
    columns = ["case_id", "model", "prompt_version", "normalization_version", "clinical_information_status", "clinical_information_rationale", "clinical_information_evidence_quotes", "profile_status", "review_reason"] + [f"{field}_{key}" for field in FIELDS for key in ("status", "value", "model_value", "evidence_origin", "evidence_quotes")]
    with csv_path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        for case_id, model in sorted(records, key=lambda key: (int(re.sub(r"\D", "", key[0]) or 0), key[1])):
            row = records[(case_id, model)]
            presence = row.get("clinical_information", {})
            output = {"case_id": case_id, "model": row.get("model"), "prompt_version": row.get("prompt_version"), "normalization_version": row.get("normalization_version", ""), "clinical_information_status": presence.get("status", "uncertain"), "clinical_information_rationale": presence.get("rationale", ""), "clinical_information_evidence_quotes": " || ".join(presence.get("evidence_quotes", [])), "profile_status": "requires_review" if row.get("requires_review") or presence.get("status") != "yes" else "automatic", "review_reason": "; ".join(row.get("validation_errors", []))}
            for field in FIELDS:
                item = row.get("fields", {}).get(field, {})
                for key in ("status", "value", "model_value", "evidence_origin"):
                    output[f"{field}_{key}"] = item.get(key)
                output[f"{field}_evidence_quotes"] = " || ".join(item.get("evidence_quotes", []))
            writer.writerow(output)
    return len(records)


def export_html(
    jsonl_path: Path,
    html_path: Path,
    *,
    prompt_version: str = PROMPT_VERSION,
    report_version: str = "v0.3",
) -> int:
    """Create a self-contained case report filtered to the requested protocol version."""
    records: dict[tuple[str, str], dict[str, Any]] = {}
    timeout_followed_by_case: set[tuple[str, str]] = set()
    pending_timeouts_by_model: dict[str, set[tuple[str, str]]] = {}
    if jsonl_path.exists():
        with jsonl_path.open("r", encoding="utf-8") as stream:
            for line in stream:
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if row.get("prompt_version") == prompt_version and row.get("case_id"):
                    model = str(row.get("model") or "(modelo desconocido)")
                    key = (row["case_id"], model)
                    if row.get("error_type") == "timeout":
                        pending_timeouts_by_model.setdefault(model, set()).add(key)
                    elif model in pending_timeouts_by_model:
                        for timed_out_key in pending_timeouts_by_model.pop(model):
                            if timed_out_key[0] != key[0]:
                                timeout_followed_by_case.add(timed_out_key)
                    records[key] = row
    if not records:
        return 0

    label_map = {
        "age_sex": "Edad y sexo", "patient_context": "Antecedentes y contexto",
        "clinical_measurements": "Constantes y mediciones",
        "presenting_symptoms": "Síntomas y signos", "associated_diagnoses": "Diagnósticos asociados",
        "cancer_diagnosis": "Diagnóstico oncológico",
        "histology_morphology": "Histología y morfología", "stage_tnm": "Estadio / TNM",
        "biomarkers": "Biomarcadores", "diagnostic_tests_imaging": "Pruebas e imagen",
        "pathology_report": "Anatomía patológica", "treatment": "Tratamiento",
        "timeline_dates": "Cronología", "evolution_response": "Evolución y respuesta",
        "outcome": "Desenlace",
    }
    state_labels = {"present": "Presente", "explicitly_absent": "Ausencia explícita", "not_mentioned": "No mencionado", "uncertain": "Incierto"}
    status_labels = {"yes": "Sí", "no": "No", "uncertain": "Incierto"}
    ordered_ids = sorted(records, key=lambda key: (int(re.sub(r"\D", "", key[0]) or 0), key[1]))
    count_by_status = {key: 0 for key in status_labels}
    for record in records.values():
        presence = record.get("clinical_information", {})
        status = presence.get("status", "uncertain") if record.get("status") == "ok" else "uncertain"
        count_by_status[status] = count_by_status.get(status, 0) + 1
    normalization_versions = sorted({
        str(record.get("normalization_version") or "no registrado (histórico)")
        for record in records.values()
    })
    normalization_label = ", ".join(normalization_versions)

    def esc(value: Any) -> str:
        return html.escape(str(value if value is not None else ""), quote=True)

    cards: list[str] = []
    for case_id, model in ordered_ids:
        record = records[(case_id, model)]
        is_ok = record.get("status") == "ok"
        presence = record.get("clinical_information", {})
        status = presence.get("status", "uncertain") if is_ok else "uncertain"
        status_class = status if status in status_labels else "uncertain"
        details = [
            f'<article class="case" data-status="{esc(status_class)}">',
            f'<header><div><span class="eyebrow">CASO · {esc(model)}</span><h2>{esc(case_id)}</h2></div><span class="badge {esc(status_class)}">{esc(status_labels.get(status, "Incierto"))}</span></header>',
            f'<p class="source"><b>Origen:</b> {esc(record.get("source_path", "No registrado"))} · <b>Modelo:</b> {esc(record.get("model", ""))} · <b>Normalización:</b> {esc(record.get("normalization_version", "no registrada (histórico)"))}</p>',
        ]
        if not is_ok:
            if record.get("error_type") == "timeout":
                timeout_seconds = record.get("timeout_seconds", 900)
                continuation = (
                    "El JSONL contiene un registro posterior de otro caso; como no incluye un ID de ejecución, no se puede confirmar que pertenezca a esta misma tanda."
                    if (case_id, model) in timeout_followed_by_case
                    else "El JSONL no contiene un registro posterior que permita comprobar si la tanda continuó; el formato no incluye un ID de ejecución."
                )
                details.append(f'<div class="alert"><b>Timeout; documento omitido.</b> La petición superó {esc(timeout_seconds)} s. {esc(continuation)} Detalle: {esc(record.get("error", "Timeout sin detalle"))}</div>')
            else:
                details.append(f'<div class="alert"><b>No se generó perfil.</b> {esc(record.get("error", "Error sin detalle"))}</div>')
        else:
            fields = record.get("fields", {})
            empty_profile = all(fields.get(field, {}).get("status") == "not_mentioned" for field in FIELDS)
            if empty_profile:
                details.append(
                    '<div class="alert"><b>Perfil vacío; no usar como extracción clínica.</b> '
                    'Todos los campos quedaron como “No mencionado”. Esto no demuestra que el texto '
                    'carezca de información clínica; requiere revisión del caso y de la respuesta del modelo.</div>'
                )
            details.append(f'<section><h3>Justificación de la clasificación</h3><p>{esc(presence.get("rationale", "El modelo no proporcionó una justificación."))}</p>')
            quotes = presence.get("evidence_quotes", [])
            found = presence.get("evidence_found", [])
            if quotes:
                details.append('<ul class="quotes">')
                for index, quote in enumerate(quotes):
                    verified = found[index] if index < len(found) else False
                    details.append(f'<li><q>{esc(quote)}</q><span class="verify {"good" if verified else "bad"}">{"Cita encontrada en el texto" if verified else "Cita no verificada"}</span></li>')
                details.append('</ul>')
            else:
                details.append('<p class="muted">No se aportó cita para la clasificación; revisar el caso.</p>')
            details.append('</section><section><h3>Perfil por dimensiones</h3><div class="fields">')
            for field in FIELDS:
                item = fields.get(field, {})
                field_status = item.get("status", "uncertain")
                field_class = field_status if field_status in state_labels else "uncertain"
                details.append(f'<div class="field"><div class="field-head"><b>{esc(label_map.get(field, field))}</b><span class="state {esc(field_class)}">{esc(state_labels.get(field_status, "Incierto"))}</span></div>')
                if item.get("value"):
                    details.append(f'<p>{esc(item.get("value"))}</p>')
                if item.get("evidence_origin"):
                    origin_labels = {
                        "ollama_verified_quote": "cita literal localizada",
                        "ollama_plus_explicit_rule": "cita Ollama + recuperación determinista",
                    }
                    details.append(f'<p class="muted"><b>Origen:</b> {esc(origin_labels.get(item.get("evidence_origin"), item.get("evidence_origin")))}</p>')
                if item.get("model_value") and normalize_for_match(str(item.get("model_value"))) != normalize_for_match(str(item.get("value") or "")):
                    details.append(f'<p class="muted"><b>Propuesta original del modelo, no usada como dato:</b> {esc(item.get("model_value"))}</p>')
                item_quotes = item.get("evidence_quotes", [])
                item_found = item.get("evidence_found", [])
                for index, quote in enumerate(item_quotes):
                    verified = item_found[index] if index < len(item_found) else False
                    details.append(f'<blockquote>{esc(quote)} <small class="{"good" if verified else "bad"}">{"✓ cita encontrada" if verified else "! cita no verificada"}</small></blockquote>')
                details.append('</div>')
            details.append('</div></section>')
            reasons = record.get("validation_errors", [])
            diagnostics = record.get("validation_diagnostics")
            warnings = record.get("validation_warnings", [])
            if isinstance(diagnostics, list) and diagnostics:
                primary = [item for item in diagnostics if isinstance(item, dict) and not item.get("caused_by")]
                cascades = [item for item in diagnostics if isinstance(item, dict) and item.get("caused_by")]
                details.append(
                    f'<section class="alert"><h3>Diagnósticos de validación</h3>'
                    f'<p>{len(primary)} eventos sin cascada; {len(cascades)} decisiones derivadas.</p><ul>'
                )
                for item in primary:
                    location = f" · chunk {item.get('chunk_index')}" if item.get("chunk_index") is not None else ""
                    field_name = f" · {item.get('field')}" if item.get("field") else ""
                    details.append(
                        f'<li><b>{esc(item.get("reason_code", "diagnostic"))}</b> '
                        f'({esc(item.get("stage", "stage"))}{esc(location)}{esc(field_name)}; '
                        f'decisión: {esc(item.get("decision", "review"))}). '
                        f'{esc(item.get("message", ""))}</li>'
                    )
                details.append('</ul>')
                if cascades:
                    details.append(f'<details><summary>{len(cascades)} acciones derivadas de rechazos previos</summary><ul>')
                    for item in cascades:
                        caused_by = ", ".join(str(x) for x in item.get("caused_by", []))
                        details.append(
                            f'<li><b>{esc(item.get("reason_code", "cascade"))}</b> · '
                            f'{esc(item.get("field", ""))}: {esc(item.get("message", ""))} '
                            f'<small>caused_by: {esc(caused_by)}</small></li>'
                        )
                    details.append('</ul></details>')
                details.append('</section>')
            elif reasons:
                rejected_fields = {
                    str(reason).rsplit(": ", 1)[-1] for reason in reasons
                    if str(reason).startswith("citation rejected or unverified: ")
                }
                cascades = [
                    str(reason) for reason in reasons
                    if str(reason).startswith("field downgraded to uncertain without verified evidence: ")
                    and str(reason).rsplit(": ", 1)[-1] in rejected_fields
                ]
                primary = [str(reason) for reason in reasons if reason not in cascades]
                details.append(
                    f'<section class="alert"><h3>Errores pendientes</h3>'
                    f'<p>{len(primary)} mensajes; {len(cascades)} downgrades asociados a rechazos previos.</p><ul>'
                )
                details.extend(f'<li>{esc(reason)}</li>' for reason in primary)
                details.append('</ul>')
                if cascades:
                    details.append(f'<details><summary>{len(cascades)} acciones derivadas (registro histórico sin causalidad estructurada)</summary><ul>')
                    details.extend(f'<li>{esc(reason)}</li>' for reason in cascades)
                    details.append('</ul></details>')
                details.append('</section>')
            if warnings:
                details.append('<section class="alert"><h3>Respuestas del modelo corregidas o descartadas</h3><ul>')
                details.extend(f'<li>{esc(warning)}</li>' for warning in warnings)
                details.append('</ul></section>')
            prior_tumor_facts = record.get("prior_tumor_facts", [])
            if isinstance(prior_tumor_facts, list) and prior_tumor_facts:
                details.append('<section class="alert"><h3>Datos de otro primario / atribución por revisar</h3><ul>')
                for prior_fact in prior_tumor_facts:
                    if not isinstance(prior_fact, dict):
                        continue
                    sites = ", ".join(str(site) for site in prior_fact.get("source_site_labels", []))
                    details.append(
                        f'<li><b>{esc(prior_fact.get("field", "campo sin identificar"))}</b> · '
                        f'{esc(prior_fact.get("attribution_status", "atribución incierta"))} · '
                        f'{esc(sites)}<blockquote>{esc(prior_fact.get("evidence_quote", ""))}</blockquote>'
                    )
                    if prior_fact.get("attribution_context_quote"):
                        details.append(f'<small>Contexto literal de atribución: {esc(prior_fact["attribution_context_quote"])}</small>')
                    details.append('</li>')
                details.append('</ul></section>')
        details.append('</article>')
        cards.append("\n".join(details))

    document = f'''<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Informe de perfilado CANTEMIST {esc(report_version)}</title>
<style>
:root{{--ink:#17263d;--muted:#64748b;--paper:#f3f6fa;--teal:#147d78;--line:#dce4ed}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--paper);color:var(--ink);font:15px/1.55 Segoe UI,Arial,sans-serif}}
.hero{{background:#15263e;color:#fff;padding:28px max(20px,calc((100vw - 1080px)/2))}}.hero h1{{margin:4px 0;font-size:clamp(25px,4vw,36px)}}.hero p{{color:#c8d3e1;margin:4px 0}}
main{{max-width:1080px;margin:auto;padding:22px 18px}}.summary{{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px;margin-bottom:18px}}.metric,.case{{background:#fff;border:1px solid var(--line);border-radius:12px;box-shadow:0 2px 8px #17263d0a}}.metric{{padding:14px}}.metric b{{display:block;font-size:25px}}.metric span,.eyebrow,.source,.muted{{color:var(--muted)}}
.toolbar{{display:flex;gap:10px;margin:14px 0 18px}}input,select{{border:1px solid var(--line);border-radius:8px;background:white;padding:10px;font:inherit}}input{{flex:1;min-width:150px}}
.case{{padding:20px;margin:14px 0}}.case>header{{display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid var(--line);padding-bottom:12px}}h2{{margin:0;font-size:24px}}h3{{font-size:17px;margin:0 0 9px}}section{{margin-top:18px}}.eyebrow{{font-size:11px;letter-spacing:.12em}}.badge,.state{{border-radius:999px;padding:4px 10px;font-weight:700;font-size:12px}}.yes,.present{{background:#d9f2e8;color:#166534}}.no,.explicitly_absent{{background:#fee2e2;color:#991b1b}}.uncertain{{background:#fef3c7;color:#92400e}}.not_mentioned{{background:#e8edf3;color:#475569}}
.quotes{{padding-left:20px}}.quotes li{{margin:8px 0}}q,blockquote{{color:#24364f}}.verify,small{{display:inline-block;font-size:12px;margin-left:8px}}.good{{color:#13734a}}.bad{{color:#b42318}}.fields{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:9px}}.field{{border:1px solid var(--line);border-radius:9px;padding:12px}}.field-head{{display:flex;justify-content:space-between;gap:8px;align-items:center}}.field p{{margin:9px 0}}blockquote{{margin:8px 0 0;padding-left:9px;border-left:3px solid #cbd5e1;font-size:13px}}.alert{{background:#fff7ed;border:1px solid #fed7aa;border-radius:9px;padding:12px;color:#7c2d12}}.source{{font-size:12px;overflow-wrap:anywhere}}.hidden{{display:none}}footer{{color:var(--muted);font-size:12px;padding:25px 0;text-align:center}}
</style></head><body><div class="hero"><div class="eyebrow">CANTEMIST / REVISIÓN</div><h1>Informe de perfilado clínico</h1><p>Protocolo {esc(report_version)} · normalización {esc(normalization_label)} · clasificación y extracción automática con evidencia textual</p></div>
<main><p>Este informe presenta salidas automáticas, no una validación clínica. Todos los perfiles requieren revisión humana. Las citas solo se verifican por coincidencia textual, lo que no confirma que el valor asociado esté interpretado correctamente.</p>
<div class="summary"><div class="metric"><b>{len(records)}</b><span>casos procesados</span></div><div class="metric"><b>{count_by_status.get('yes', 0)}</b><span>clasificados sí</span></div><div class="metric"><b>{count_by_status.get('no', 0)}</b><span>clasificados no</span></div><div class="metric"><b>{count_by_status.get('uncertain', 0)}</b><span>inciertos o con error</span></div></div>
<div class="toolbar"><input id="search" type="search" placeholder="Buscar identificador o contenido…"><select id="filter"><option value="all">Todos los casos</option><option value="yes">Sí</option><option value="no">No</option><option value="uncertain">Incierto / error</option></select></div>
{''.join(cards)}<footer>Informe local generado desde {esc(jsonl_path.name)} · Las decisiones finales requieren revisión humana.</footer></main>
<script>const s=document.getElementById('search'),f=document.getElementById('filter');function apply(){{const q=s.value.toLowerCase();document.querySelectorAll('.case').forEach(c=>{{const ok=(f.value==='all'||c.dataset.status===f.value)&&c.innerText.toLowerCase().includes(q);c.classList.toggle('hidden',!ok)}})}}s.addEventListener('input',apply);f.addEventListener('change',apply);</script>
</body></html>'''
    html_path.parent.mkdir(parents=True, exist_ok=True)
    html_path.write_text(document, encoding="utf-8")
    return len(records)


def run_batch(zip_path: Path, output_path: Path, api_key: str, model: str, limit: int, pause: float, stop: threading.Event | None = None, on_progress=None, case_ids: list[str] | None = None) -> tuple[int, int, int, int]:
    previous = completed_records(output_path, model)
    with zipfile.ZipFile(zip_path) as zf:
        cases = canonical_case_entries(zf)
        if case_ids is not None:
            missing = set(case_ids) - set(cases)
            if missing:
                raise ValueError(f"Unknown case IDs: {sorted(missing)}")
            cases = {case_id: cases[case_id] for case_id in dict.fromkeys(case_ids)}
        pending = []
        for case_id, info in cases.items():
            source_text = decode_text(zf.read(info))
            digest = hashlib.sha256(source_text.encode("utf-8")).hexdigest()
            old = previous.get(case_id, {})
            if old.get("source_sha256") != digest:
                pending.append((case_id, info, source_text, digest))
        pending = pending[: min(max(limit, 0), MAX_BATCH_SIZE)]
        total = len(pending)
        attempted = ok = errors = 0
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("a", encoding="utf-8") as stream:
            for index, (case_id, info, source_text, digest) in enumerate(pending, 1):
                if stop and stop.is_set():
                    break
                record: dict[str, Any]
                try:
                    payload, raw = request_profile(api_key, model, case_id, source_text)
                    profile, validation_errors = normalize_profile(raw["fields"], source_text)
                    clinical_presence, presence_errors = normalize_clinical_presence(raw, source_text)
                    validation_errors.extend(presence_errors)
                    empty_profile = all(field["status"] == "not_mentioned" for field in profile.values())
                    if empty_profile and clinical_presence["status"] == "yes":
                        validation_errors.append("clinical information detected but profile is empty; extraction failure")
                    elif empty_profile and clinical_presence["status"] != "no":
                        validation_errors.append("profile empty and clinical relevance not confirmed")
                    if clinical_presence["status"] == "no" and any(field["status"] in {"present", "explicitly_absent"} for field in profile.values()):
                        validation_errors.append("clinical relevance marked no but clinical fields were extracted")
                    record = {
                        "case_id": case_id,
                        "source_path": info.filename,
                        "source_sha256": digest,
                        "status": "ok",
                        "fields": profile,
                        "clinical_information": clinical_presence,
                        "requires_review": bool(validation_errors) or clinical_presence["status"] != "yes" or any(v["status"] == "uncertain" for v in profile.values()),
                        "validation_errors": validation_errors,
                        "model": model,
                        "prompt_version": PROMPT_VERSION,
                        "normalization_version": NORMALIZATION_VERSION,
                        "processed_at_utc": datetime.now(timezone.utc).isoformat(),
                        "usage_metadata": payload.get("usageMetadata", {}),
                        "model_version": payload.get("modelVersion"),
                        "raw_model_json": payload.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text"),
                    }
                except Exception as exc:
                    record = {"case_id": case_id, "source_path": info.filename, "source_sha256": digest, "status": "error", "error": str(exc).replace(api_key, '[REDACTED]') if api_key else str(exc), "model": model, "prompt_version": PROMPT_VERSION, "normalization_version": NORMALIZATION_VERSION, "processed_at_utc": datetime.now(timezone.utc).isoformat()}
                stream.write(json.dumps(record, ensure_ascii=False) + "\n")
                stream.flush()
                attempted += 1
                if record["status"] == "ok":
                    ok += 1
                else:
                    errors += 1
                if on_progress:
                    on_progress(index, total, record)
                error_message = record.get("error", "")
                stop_on_http_error = any(code in error_message for code in ("HTTP Error 400", "HTTP Error 401", "HTTP Error 403", "HTTP Error 404", "HTTP Error 429"))
                stop_on_server_error = bool(re.search(r"HTTP Error 5\d{2}", error_message))
                if record["status"] == "error" and (stop_on_http_error or stop_on_server_error):
                    break
                if index < total and not (stop and stop.is_set()) and pause > 0:
                    time.sleep(pause)
    return attempted, total, ok, errors


class ProfileApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Perfil clínico · CANTEMIST")
        self.geometry("430x700")
        self.minsize(390, 660)
        self.configure(bg="#F2F5FA")
        self.zip_var = tk.StringVar(value=str(DEFAULT_ZIP))
        self.key_var = tk.StringVar()
        self.mode_var = tk.StringVar(value="single")
        self.status_var = tk.StringVar(value="Listo para iniciar")
        self.count_var = tk.StringVar(value="Sin solicitudes")
        self.saved_var = tk.StringVar(value=f"{len(completed_records(DEFAULT_OUTPUT, MODEL_DEFAULT))} perfiles guardados")
        self.detail_var = tk.StringVar(value="La prueba individual evita enviar más casos si el servicio falla.")
        self.stop_event = threading.Event()
        self.events: list[tuple[str, Any]] = []
        self._build()
        self.after(150, self._poll)

    def _build(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#F2F5FA")
        style.configure("TLabel", background="#FFFFFF", foreground="#223047", font=("Segoe UI", 9))
        style.configure("TButton", font=("Segoe UI Semibold", 9), padding=(10, 8))
        style.configure("Go.TButton", background="#147D78", foreground="white")
        header = tk.Frame(self, bg="#15263E", height=100)
        header.pack(fill="x")
        tk.Label(header, text="CANTEMIST  /  ANÁLISIS", bg="#15263E", fg="#9FD6CC", font=("Segoe UI Semibold", 8)).pack(anchor="w", padx=18, pady=(13, 2))
        tk.Label(header, text="Perfil clínico por caso", bg="#15263E", fg="white", font=("Segoe UI Semibold", 17)).pack(anchor="w", padx=18)
        tk.Label(header, text="Una petición por documento · guardado reanudable", bg="#15263E", fg="#C1CCDA", font=("Segoe UI", 9)).pack(anchor="w", padx=18, pady=(1, 10))
        body = tk.Frame(self, bg="#F2F5FA", padx=15, pady=12)
        body.pack(fill="both", expand=True)
        card = tk.Frame(body, bg="white", padx=12, pady=11, highlightbackground="#E3E9F1", highlightthickness=1)
        card.pack(fill="x", pady=(0, 9))
        tk.Label(card, text="ARCHIVO CANTEMIST", bg="white", fg="#6D829B", font=("Segoe UI Semibold", 8)).pack(anchor="w")
        row = tk.Frame(card, bg="white")
        row.pack(fill="x", pady=(5, 0))
        ttk.Entry(row, textvariable=self.zip_var).pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="Abrir…", command=self._browse).pack(side="left", padx=(6, 0))
        key = tk.Frame(body, bg="white", padx=12, pady=11, highlightbackground="#E3E9F1", highlightthickness=1)
        key.pack(fill="x", pady=(0, 9))
        tk.Label(key, text="CLAVE GEMINI API", bg="white", fg="#6D829B", font=("Segoe UI Semibold", 8)).pack(anchor="w")
        ttk.Entry(key, textvariable=self.key_var, show="●").pack(fill="x", pady=(5, 0))
        tk.Label(key, text="Solo se mantiene en memoria durante la ejecución.", bg="white", fg="#78869A", font=("Segoe UI", 8)).pack(anchor="w", pady=(4, 0))
        mode = tk.Frame(body, bg="white", padx=12, pady=11, highlightbackground="#E3E9F1", highlightthickness=1)
        mode.pack(fill="x", pady=(0, 9))
        tk.Label(mode, text="TAMAÑO DE ESTA EJECUCIÓN", bg="white", fg="#6D829B", font=("Segoe UI Semibold", 8)).pack(anchor="w")
        ttk.Radiobutton(mode, text="Prueba segura · 1 caso", value="single", variable=self.mode_var).pack(anchor="w", pady=(4, 0))
        ttk.Radiobutton(mode, text="Piloto · 20 casos", value="pilot", variable=self.mode_var).pack(anchor="w", pady=(4, 0))
        ttk.Radiobutton(mode, text="Lote · hasta 500 casos", value="batch", variable=self.mode_var).pack(anchor="w")
        tk.Label(mode, text="Un caso por petición. Los perfiles guardados se omiten al reanudar.", bg="white", fg="#78869A", font=("Segoe UI", 8), wraplength=360, justify="left").pack(anchor="w", pady=(4, 0))
        self.go = ttk.Button(body, text="Iniciar perfilado", style="Go.TButton", command=self._start)
        self.go.pack(fill="x", pady=(0, 9))
        progress = tk.Frame(body, bg="white", padx=12, pady=11, highlightbackground="#E3E9F1", highlightthickness=1)
        progress.pack(fill="x", pady=(0, 9))
        tk.Label(progress, textvariable=self.status_var, bg="white", fg="#273750", font=("Segoe UI Semibold", 9)).pack(anchor="w")
        self.bar = ttk.Progressbar(progress, maximum=100)
        self.bar.pack(fill="x", pady=7)
        tk.Label(progress, textvariable=self.count_var, bg="white", fg="#78869A", font=("Segoe UI", 8)).pack(anchor="w")
        tk.Label(progress, textvariable=self.saved_var, bg="white", fg="#147D78", font=("Segoe UI Semibold", 8)).pack(anchor="w", pady=(3, 0))
        tk.Label(progress, textvariable=self.detail_var, bg="white", fg="#8A3B12", font=("Segoe UI", 8), wraplength=365, justify="left").pack(anchor="w", pady=(4, 0))
        buttons = tk.Frame(body, bg="#F2F5FA")
        buttons.pack(fill="x")
        self.pause = ttk.Button(buttons, text="Pausar", command=self._pause, state="disabled")
        self.pause.pack(side="left", fill="x", expand=True, padx=(0, 4))
        ttk.Button(buttons, text="Exportar CSV", command=self._export).pack(side="left", fill="x", expand=True, padx=(4, 4))
        ttk.Button(buttons, text="Informe HTML", command=self._export_html).pack(side="left", fill="x", expand=True, padx=(4, 0))
        tk.Label(body, text="Primero clasifica si hay información clínica; después extrae campos con citas literales.", bg="#F2F5FA", fg="#78869A", font=("Segoe UI", 8), wraplength=380).pack(pady=(9, 0))

    def _browse(self):
        path = filedialog.askopenfilename(filetypes=[("Archivo CANTEMIST", "*.zip")])
        if path:
            self.zip_var.set(path)

    def _start(self):
        zip_path = Path(self.zip_var.get())
        key = self.key_var.get().strip()
        if not zip_path.is_file() or not key:
            messagebox.showerror("Faltan datos", "Selecciona el ZIP y escribe la clave API.")
            return
        mode = self.mode_var.get()
        limit = 1 if mode == "single" else (PILOT_SIZE if mode == "pilot" else MAX_BATCH_SIZE)
        self.stop_event.clear()
        self.go.configure(state="disabled")
        self.pause.configure(state="normal")
        self.bar.configure(maximum=limit, value=0)
        self.status_var.set("Procesando una prueba individual…" if mode == "single" else "Procesando un caso por petición…")
        self.detail_var.set("")
        self.key_var.set("")
        thread = threading.Thread(target=self._worker, args=(zip_path, key, limit), daemon=True)
        thread.start()

    def _worker(self, zip_path, key, limit):
        def progress(i, total, record):
            self.events.append(("progress", (i, total, record)))
        try:
            result = run_batch(zip_path, DEFAULT_OUTPUT, key, MODEL_DEFAULT, limit, 4.0, self.stop_event, progress)
            self.events.append(("finished", result))
        except Exception as exc:
            self.events.append(("fatal", str(exc)))

    def _pause(self):
        self.stop_event.set()
        self.status_var.set("Pausa solicitada; se guarda la petición actual")

    def _poll(self):
        while self.events:
            event, value = self.events.pop(0)
            if event == "progress":
                i, total, record = value
                self.bar.configure(maximum=max(total, 1), value=i)
                self.count_var.set(f"{i} / {total} casos de esta ejecución")
                self.saved_var.set(f"Último caso: {record['case_id']} · {record['status']}")
                if record["status"] == "error":
                    self.detail_var.set(record.get("error", "Error sin detalle")[:500])
            elif event == "finished":
                attempted, planned, ok, errors = value
                self.go.configure(state="normal")
                self.pause.configure(state="disabled")
                interrupted = attempted < planned
                self.status_var.set("Detenido por error de API" if errors else ("Lote pausado" if interrupted else "Ejecución terminada"))
                self.count_var.set(f"Intentos: {attempted}/{planned} · perfiles correctos: {ok} · errores: {errors}")
                self.saved_var.set(f"Salida: {DEFAULT_OUTPUT.name}")
            elif event == "fatal":
                self.go.configure(state="normal")
                self.pause.configure(state="disabled")
                self.status_var.set("No se pudo iniciar o completar la tanda")
                messagebox.showerror("Error de perfilado", value)
        self.after(150, self._poll)

    def _export(self):
        target = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="cantemist_case_profiles.csv", filetypes=[("CSV", "*.csv")])
        if not target:
            return
        try:
            count = export_csv(DEFAULT_OUTPUT, Path(target))
            if count == 0:
                messagebox.showinfo("Sin perfiles v0.3", "Gemini no ha devuelto perfiles correctos con el prompt actual. Los resultados anteriores siguen conservados en el JSONL.")
                return
            messagebox.showinfo("Exportación completada", f"{count} perfiles exportados a:\n{target}")
        except Exception as exc:
            messagebox.showerror("No se pudo exportar", str(exc))

    def _export_html(self):
        target = filedialog.asksaveasfilename(defaultextension=".html", initialfile="cantemist_profile_report.html", filetypes=[("Informe HTML", "*.html")])
        if not target:
            return
        try:
            count = export_html(DEFAULT_OUTPUT, Path(target))
            if count == 0:
                messagebox.showinfo("Sin resultados v0.3", "Todavía no hay casos procesados con el prompt v0.3 para incluir en el informe.")
                return
            messagebox.showinfo("Informe creado", f"Se han incluido {count} casos (perfiles válidos y errores registrados) en:\n{target}")
        except Exception as exc:
            messagebox.showerror("No se pudo crear el informe", str(exc))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", action="store_true", help="Ejecutar sin interfaz gráfica")
    parser.add_argument("--zip", type=Path, default=DEFAULT_ZIP)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--model", default=MODEL_DEFAULT)
    parser.add_argument("--limit", type=int, default=CLI_DEFAULT_LIMIT, help="Casos por ejecución (por defecto 1, máximo 500; aumenta explícitamente con --limit N)")
    parser.add_argument("--pause-seconds", type=float, default=4.0)
    parser.add_argument("--case-ids", nargs="+", help="Only process these case IDs")
    args = parser.parse_args()
    if not args.cli:
        ProfileApp().mainloop()
        return
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise SystemExit("Configura GEMINI_API_KEY en el entorno; no se guarda en archivos.")
    if not args.zip.is_file():
        raise SystemExit(f"No se encuentra el ZIP: {args.zip}")
    attempted, planned, ok, errors = run_batch(args.zip, args.output, key, args.model, args.limit, args.pause_seconds, case_ids=args.case_ids)
    print(f"Intentos: {attempted}/{planned}; perfiles correctos: {ok}; errores: {errors}; salida: {args.output}")


if __name__ == "__main__":
    main()
