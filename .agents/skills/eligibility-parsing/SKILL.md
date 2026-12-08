---
name: eligibility-parsing
description: Use when splitting ClinicalTrials.gov eligibility text into inclusion/exclusion and deciding what gets embedded vs full-text indexed.
---

# Eligibility parsing

## Why
Embedding the whole blob mixes inclusion and exclusion, and dense vectors handle negation badly ("exclude brain metastases" lands near "include brain metastases"). So: **embed inclusion only; keep exclusion as text for full-text keyword filtering.**

## Algorithm (`src/trialmap/eligibility.py`)
1. Normalize whitespace and line endings; keep original text in a debug field for tests only.
2. Find headers case-insensitively with tolerant patterns, e.g. `inclusion criteria`, `key inclusion`, `eligibility criteria`, `exclusion criteria`, `key exclusion`, with optional trailing colon/asterisks/dashes.
3. Cases:
   - both headers: inclusion = text between inclusion and exclusion headers (either order handled); exclusion = text after exclusion header.
   - only inclusion header: inclusion = everything after it; exclusion empty.
   - only exclusion header: inclusion empty; exclusion = after header; mark `criteria_parsed=false` for embedding purposes.
   - no headers: `criteria_parsed=false`; no embedding; leave `inclusion_text` and `exclusion_text` empty and keep the whole text in `raw_text`. Optionally full-text index `raw_text`; never embed it. Document this choice in docs/limitations.md.
4. Clean bullets and numbering; cap embedding input length (default 512 tokens; document truncation).
5. Return a dict: `inclusion_text`, `exclusion_text`, `criteria_parsed`, `parse_case` (one of both/incl_only/excl_only/none).

## Tests (`tests/test_eligibility.py`)
Write at least 8 cases: standard both-headers; reversed order; markdown-style headers; only inclusion; only exclusion; no headers; empty/None; header word appearing inside a sentence (must not split there).

## Metric
Report counts per `parse_case` and the percentage embedded, in `docs/evaluation.md`. Report measured values only.
