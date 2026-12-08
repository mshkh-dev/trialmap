"""Normalize raw ClinicalTrials.gov JSONL into clean trials.jsonl with eligibility parsing."""

from __future__ import annotations

import json
import statistics
from collections import Counter
from pathlib import Path
from typing import Any

from trialmap.config import Config
from trialmap.eligibility import parse_eligibility


def _extract_study(study: dict[str, Any]) -> dict[str, Any] | None:
    """Extract normalized fields from a raw CT.gov v2 study dict."""
    ps = study.get("protocolSection", {})
    id_mod = ps.get("identificationModule", {})
    nct_id = id_mod.get("nctId")
    if not nct_id:
        return None

    status_mod = ps.get("statusModule", {})
    design_mod = ps.get("designModule", {})
    elig_mod = ps.get("eligibilityModule", {})
    loc_mod = ps.get("contactsLocationsModule", {})
    sponsor_mod = ps.get("sponsorCollaboratorsModule", {})
    arms_mod = ps.get("armsInterventionsModule", {})
    cond_mod = ps.get("conditionsModule", {})
    cbm = study.get("derivedSection", {}).get("conditionBrowseModule", {})

    raw_locs = loc_mod.get("locations") or []
    locations = []
    for loc in raw_locs:
        geo = loc.get("geoPoint") or {}
        locations.append(
            {
                "facility": loc.get("facility") or "",
                "city": loc.get("city") or "",
                "state": loc.get("state") or "",
                "country": loc.get("country") or "",
                "status": loc.get("status") or "",
                "lat": geo.get("lat"),
                "lon": geo.get("lon"),
            }
        )

    raw_interventions = arms_mod.get("interventions") or []
    interventions = [
        {"name": iv.get("name") or "", "type": iv.get("type") or ""}
        for iv in raw_interventions
        if iv.get("name")
    ]

    mesh_terms = [
        {"id": m.get("id") or "", "term": m.get("term") or ""}
        for m in (cbm.get("meshes") or [])
        if m.get("term")
    ]
    mesh_ancestors = [
        {"id": a.get("id") or "", "term": a.get("term") or ""}
        for a in (cbm.get("ancestors") or [])
        if a.get("term")
    ]

    elig = parse_eligibility(elig_mod.get("eligibilityCriteria"))

    return {
        "nct_id": nct_id,
        "title": id_mod.get("briefTitle") or "",
        "status": status_mod.get("overallStatus") or "",
        "phases": design_mod.get("phases") or [],
        "study_type": design_mod.get("studyType") or "",
        "start_date": (status_mod.get("startDateStruct") or {}).get("date") or "",
        "completion_date": (status_mod.get("completionDateStruct") or {}).get("date") or "",
        "enrollment": (design_mod.get("enrollmentInfo") or {}).get("count"),
        "why_stopped": status_mod.get("whyStopped") or "",
        "lead_sponsor": (sponsor_mod.get("leadSponsor") or {}).get("name") or "",
        "conditions": cond_mod.get("conditions") or [],
        "mesh_terms": mesh_terms,
        "mesh_ancestors": mesh_ancestors,
        "interventions": interventions,
        "locations": locations,
        **elig,
    }


def normalize_trials(cfg: Config) -> dict[str, Any]:
    """Read data/raw/*.jsonl, deduplicate by nct_id, parse eligibility, write trials.jsonl."""
    raw_dir = cfg.paths.raw
    out_path = cfg.paths.processed / "trials.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    seen: set[str] = set()
    missing_counts: Counter[str] = Counter()
    parse_cases: Counter[str] = Counter()
    incl_lengths: list[int] = []
    total = 0

    check_fields = [
        "title",
        "status",
        "phases",
        "study_type",
        "start_date",
        "completion_date",
        "enrollment",
        "why_stopped",
        "lead_sponsor",
        "conditions",
        "mesh_terms",
        "mesh_ancestors",
        "interventions",
        "locations",
    ]

    with open(out_path, "w", encoding="utf-8") as out_f:
        for jsonl_file in sorted(raw_dir.glob("*.jsonl")):
            with open(jsonl_file, "r", encoding="utf-8") as in_f:
                for line in in_f:
                    line = line.strip()
                    if not line:
                        continue
                    study = json.loads(line)
                    rec = _extract_study(study)
                    if not rec or rec["nct_id"] in seen:
                        continue
                    seen.add(rec["nct_id"])
                    total += 1

                    for field in check_fields:
                        val = rec.get(field)
                        if val is None or val == "" or val == []:
                            missing_counts[field] += 1

                    parse_cases[rec["parse_case"]] += 1
                    if rec["criteria_parsed"] and rec["inclusion_text"]:
                        incl_lengths.append(len(rec["inclusion_text"]))

                    out_f.write(json.dumps(rec) + "\n")

    incl_lengths.sort()
    median_len = int(statistics.median(incl_lengths)) if incl_lengths else 0
    p95_len = (
        incl_lengths[int(0.95 * (len(incl_lengths) - 1))] if incl_lengths else 0
    )

    return {
        "total": total,
        "missing_counts": dict(missing_counts),
        "parse_cases": dict(parse_cases),
        "embedded_count": len(incl_lengths),
        "median_incl_chars": median_len,
        "p95_incl_chars": p95_len,
    }
