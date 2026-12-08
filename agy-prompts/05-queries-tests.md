# Phase 5 — Verified queries and tests (box: 3 h) — GATE G2

Read only: `instructions.md`, `blueprint.md` section 10, `.agents/skills/hybrid-queries/SKILL.md`, `docs/relate-notes.md`, `queries/*.cypher` (drafts), `src/trialmap/cli.py` (create if missing).

## Tasks
1. Rewrite each draft in `queries/` against the verified syntax. Keep parameter names. Add a comment header per file: purpose, parameters, columns returned, and which Relate features it uses.
2. q1: sites within `$radius_km` of (`$lat`,`$lon`) with component counts for the condition subtree. q2: add vector `SEARCH` over inclusion embeddings with pre-filtering (or the fallback from the skill — document which). q3: add full-text exclusion filter. q4: site profile.
3. `trialmap rank` CLI (typer + rich): options `--store`, `--condition`, `--lat`, `--lon`, `--radius-km`, `--like "<phrase>"` (embeds the phrase locally and uses q2), `--exclude-term`, `--limit`, `--show-cypher`. Table columns: site name, city/country, distance_km, completed_since_2021, terminated_or_withdrawn, active_competing, sample NCT ids (links). Footer line: registry triage, not medical advice.
4. `trialmap embed-text "<phrase>"` prints the vector as JSON (for agents/MCP use).
5. `tests/test_queries.py`: open the demo store read-only; for each template assert columns, row count > 0 for a known (condition, point), `distance_km <= radius`, and every row has ≥ 1 NCT id. Add one negative test (radius 0.1 km in the ocean → empty, no error).
6. Time each query 5× on the demo store; record median in `docs/evaluation.md` ("Latency"). Run `EXPLAIN` on q2 once and note whether the vector index and point index are used (copy the relevant plan line).
7. Manual sanity check: for 3 coordinator questions (write them in `docs/evaluation.md`), print the top 5 sites, open the first NCT page for the top 2 sites in each, and note mismatches (do this by reading the stored data, not by browsing; list what you checked).

## Done when (G2)
- q2 returns vector hits restricted by geo + condition (single statement or documented fallback).
- Tests pass; latency recorded; 3 sanity checks documented; `PROGRESS.md` updated; commit.

## Report
Which form q2 uses (single statement vs fallback), latency medians, notable sanity-check mismatches.
