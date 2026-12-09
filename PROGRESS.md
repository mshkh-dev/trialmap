# PROGRESS

Update after every phase. Numbers here are measured, never estimated.

Deadline: Fri 2026-12-11 18:00 PT = Sat 2026-12-12 07:30 IST. Target submit: Fri evening IST.

| Phase | Status | Gate | Measured results / notes |
|---|---|---|---|
| 0 Setup & discovery | done | PASS | Relate v1.5.0 + `relate-db` 1.5.0 installed; Cypher syntax verified in `docs/relate-notes.md`; CT.gov sample fetched (`ancestors` present in `conditionBrowseModule`). |
| 1 Ingest | done | PASS | `lung cancer` only: 12,057 raw count, 8,322 studies written (27 requests; `COMPLETED` filtered >= 2021-01-01). |
| 2 Normalize + eligibility | done | PASS | 8,322 unique trials normalized; 91.6% (7,624) embedded (`both` 7,369, `incl_only` 255, `excl_only` 107, `none` 591); 8/8 eligibility tests pass. |
| 3 Site resolution (3 h max) | done | PASS | 156,848 raw rows -> 24,837 canonical sites, 140,177 links; 0.5% missing geoPoint; 72.0% precision (18/25), 5/25 missed merges; 5/5 tests pass. |
| 4 Embed + load | done | PASS (G1) | Demo store 37.12 MB (< 45 MB, 900 trials, 8,766 sites, 37.1s); full store 172.25 MB (8,322 trials, 24,837 sites, 198.3s); G1 read-only geo+graph query 84.8 ms. |
| 5 Queries + tests | done | PASS (G2) | q1-q4 rewritten & verified; 5/5 tests pass in `tests/test_queries.py`; medians: q1 1720.7ms, q2 1457.1ms, q3 311.5ms, q4 0.7ms; 3 sanity checks passed. |
| 6 MCP + agent flow | done | PASS (G3) | `relate serve --mcp stdio --read-only` exposes `read_cypher`, `get_schema`; write refused (`Only MATCH queries are allowed for read-query`); `mcp/client_example.py` verified end-to-end on q1. |
| 7 Demo surface | done | PASS | `trialmap site`, `trialmap demo`, `scripts/clean_clone_check.sh` passed in 161s (offline). Optional GeoJSON/map cut. |
| 8 Docs + submit | done | PASS (G4) | README, limitations, devpost-description, video-script finalized; truthfulness sweep passed; clean-clone verified (< 5 min). |
| 9 Usability | done | PASS | Friendly empty-condition message (`difflib`), `trialmap conditions` (`q5_list_conditions.cypher`), `ingest --area`, README "Use another disease", `mcp/AGENT_PROMPT.md` bullet; 24/24 tests pass. |
| 10 Datafix | done | PASS (G1) | Diagnosed demo store (900 `ACTIVE_NOT_RECRUITING` only); added `demo_region` (`40..43, -75..-70`) + stratified status sampling (`random.Random(42)`); rebuilt `store/trialmap_demo.rl` (26.03 MB, 899 trials, 674 sites, all 6 statuses); G1 Boston q1 non-zero; 26/26 tests pass. |

## Decisions log
- 2026-12-08: Narrowed `areas` in `config.yaml` from `["lung cancer", "breast cancer"]` (26,378 trials) to `["lung cancer"]` (12,057 trials) to stay under the 15,000-trial Phase 1 cap.
- 2026-12-08: `COMPLETED` trials filtered client-side by `completionDateStruct.date >= 2021-01-01` during ingest (8,322 studies written).

## Open issues
- 

## Cuts applied (from blueprint cut list)
- none yet

## Verified Relate syntax pointers
- see docs/relate-notes.md
| 11 — Query flags & ergonomics | DONE | 2026-12-10 | Added `__main__.py`, required `--condition` + `--city`/`--lat`/`--lon` on `rank`, `default_seek.yaml` + `seek.py`, display-layer titles/placeholder `⚠`/`--sort`, offline model download documented, clean-clone 168s, 32/32 tests passing |
