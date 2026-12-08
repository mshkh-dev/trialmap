# Phase 2 — Normalize and eligibility parsing (box: 2 h)

Read only: `instructions.md`, `blueprint.md` sections 6 and 8, `.agents/skills/eligibility-parsing/SKILL.md`, `docs/relate-notes.md` (API field paths), `PROGRESS.md`.

## Tasks
1. `src/trialmap/normalize.py`: read `data/raw/*.jsonl`, de-duplicate by NCT id, and emit `data/processed/trials.jsonl` with: `nct_id, title, status, phases, study_type, start_date, completion_date, enrollment, why_stopped, lead_sponsor, conditions, mesh_terms, mesh_ancestors (if present), interventions, locations[]`. Use `.get()` everywhere. Count and log records missing each field (counts only).
2. `src/trialmap/eligibility.py`: implement the algorithm from the skill. Return `inclusion_text, exclusion_text, raw_text, criteria_parsed, parse_case`.
3. `tests/test_eligibility.py`: at least 8 cases per the skill. All must pass.
4. Apply eligibility parsing inside normalize output (fields added to each trial).
5. Compute and write to `docs/evaluation.md` (section "Eligibility parsing"): counts and percentages per `parse_case`, and the share of trials that will be embedded. Also record median and 95th-percentile inclusion text length in characters.
6. Spot-check 5 random trials of each `parse_case` by printing only the first 200 characters of inclusion/exclusion; note any systematic header variants you missed and add them to the patterns (one improvement round only).

## Done when
- `data/processed/trials.jsonl` exists; tests pass; `docs/evaluation.md` has measured parse coverage; `PROGRESS.md` updated; commit.

## Report
Trial count, parse_case distribution, percent embedded, any systematic header variants found.
