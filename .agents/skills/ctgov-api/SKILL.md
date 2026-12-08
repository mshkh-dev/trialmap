---
name: ctgov-api
description: Use when downloading or parsing ClinicalTrials.gov v2 API data (pagination, filters, field paths, caching, counts).
---

# ClinicalTrials.gov v2 API

Base: `https://clinicaltrials.gov/api/v2/studies` — public, keyless, JSON.

## Known (from public docs/community write-ups)
- Cursor pagination: response has `nextPageToken`; pass as `pageToken` until absent. `pageSize` up to 1000 appears in examples.
- `countTotal=true` returns total count — use it before downloading.
- Useful params: `query.cond`, `query.term`, `query.locn`, `filter.overallStatus` (pipe/comma list — test which), `fields`, `format=json`.
- Status enums: `RECRUITING`, `NOT_YET_RECRUITING`, `ACTIVE_NOT_RECRUITING`, `ENROLLING_BY_INVITATION`, `COMPLETED`, `SUSPENDED`, `TERMINATED`, `WITHDRAWN`.
- Locations carry `facility`, `city`, `state`, `country`, `status`, `geoPoint{lat,lon}`; a trial can list 1,000+ sites.
- Eligibility is a single free-text field (`eligibilityModule.eligibilityCriteria`).
- Condition MeSH info lives in `derivedSection.conditionBrowseModule` — **verify whether ancestors are included**.

## Verify in Phase 0
1. Fetch 1 study, save to `data/samples/study_sample.json`, confirm every field path in `instructions.md`.
2. Confirm how to filter completion date ≥ 2021 (advanced filter expression syntax is not verified here; test it or filter client-side after download and say which you did).
3. Confirm multi-status filter syntax; if unsure, query per status.

## Ingest rules
- Sequential requests, `time.sleep(0.2–0.5)`, retry with backoff on 429/5xx.
- Write each page to `data/raw/<area>__<status>__<page>.jsonl`; skip pages already cached.
- Request only needed `fields` to keep payloads small (verify field list works; otherwise full records).
- Log counts only; never print records.
- Record per-area/status counts in `docs/data-counts.md` BEFORE bulk download; apply the 15k-trial narrowing rule from the blueprint.

## Parse defensively
Every nested access uses `.get()` with defaults. Missing `geoPoint`, missing eligibility, and missing dates are normal. Count them; do not crash.
