# TrialMap — Blueprint

> Site-feasibility graph for clinical trials, built on Relate by Neo4j.
> Hackathon: Relate by Neo4j (Devpost). **Hard deadline: Fri Dec 11, 2026, 6 PM Pacific = Sat Dec 12, 07:30 AM IST.**
> Internal target: submit **Friday evening IST** (≈10 h buffer).

## 1. One-line pitch

Given a condition and a location, TrialMap ranks clinical-trial **sites** by experience on record and competing-trial load, in a single embedded Relate query that combines graph traversal, geospatial distance, and vector search over eligibility text.

## 2. Who it is for / the real problem

- **Users:** research coordinators, academic investigators, small biotechs doing site feasibility, patient-advocacy groups scouting where trials run.
- **Problem:** picking sites usually relies on spreadsheets and relationships. Public registry data contains experience (completed/terminated trials) and load (concurrently recruiting trials) per site, but it is nested, messy, and hard to query across condition hierarchy + distance + eligibility semantics.
- **Not claimed:** do NOT cite delay-cost figures, "% of trials miss timelines", or competitor product names/prices anywhere. They are unverified.

## 3. Honest scope statements (must appear in README and docs/limitations.md)

1. Registry presence ≠ site performance. A site listed on a completed trial may not have enrolled well. We show "experience on record".
2. Triage tool, not medical advice. Every result links to its ClinicalTrials.gov NCT page.
3. No single opaque score. Show components (completed, terminated/withdrawn, active competing, distance) and let the user weigh them. Any weighted view is optional and labelled as an unvalidated heuristic.
4. Site matching is heuristic; precision measured on a labelled sample and reported.

## 4. Relate facts to rely on (verified from Neo4j Labs page / launch posts)

- Embedded, in-memory property-graph engine in Rust. A store is a single `.rl` file, a directory, a markdown folder, or pure memory. Durable via WAL + Parquet checkpoints.
- Cypher 25 dialect. Vector: `CREATE VECTOR INDEX` + `SEARCH` clause with pre-filtering; hybrid vector + full-text; geospatial points with R-tree indexes.
- Limits: working set must fit in memory; one graph per store; **one writer per process** (read-only opens and `--read-only=live` followers allowed).
- Python: `pip install relate-db`, `relate.connect(path_or_":memory:")`, `db.execute(cypher, params)`; Arrow results via `execute_arrow()`.
- MCP: `relate serve --mcp stdio --database <store> --read-only` exposes `read_cypher` and `get_schema`.
- Agent skill: `relate skill install` (teaches CLI, Cypher dialect, vector, spatial).
- Introspection: `CALL dbms.listCapabilities()`.

**Anything not in this list is UNVERIFIED.** Exact `SEARCH` syntax, vector dimension limits, point-index DDL, and `db.index.vector.queryNodes` support must be confirmed in Phase 0 (read the installed skill and https://relatedb.ai/docs, use `dbms.listCapabilities()`), then recorded in `docs/relate-notes.md`.

## 5. Architecture

```
ClinicalTrials.gov v2 API
        │  (src/trialmap/ingest.py, cached JSONL, resumable)
        ▼
data/raw/*.jsonl  ──► normalize.py ──► eligibility.py (inclusion/exclusion split)
                                   └─► sites.py       (canonical Site resolution)
                                   ▼
                          embed.py (local model, inclusion text only)
                                   ▼
                          load.py ──► store/trialmap_full.rl   (gitignored, Release asset)
                                   └─► store/trialmap_demo.rl  (committed, < 50 MB)
                                   ▼
        queries/*.cypher ◄── trialmap CLI (rank / explain / export)
                                   ▼
        relate serve --mcp stdio --read-only  ◄── agent (Claude Desktop / Cursor / script)
                                   ▼
                 demo/ (CLI tables + optional static map from exported JSON)
```

Mode choice for README: **single file** (`.rl`) because judges can clone the repo, open the file read-only, and query it with no server; the full build is a rebuildable artifact.

## 6. Graph schema

Nodes
| Label | Key properties |
|---|---|
| `Trial` | `nct_id` (unique), `title`, `status`, `phases` (list), `study_type`, `start_date`, `completion_date`, `enrollment`, `why_stopped`, `inclusion_text`, `exclusion_text`, `criteria_parsed` (bool), `embedding` (vector, inclusion only) |
| `Condition` | `name`, `mesh_term` (if present) |
| `Site` | `site_id` (canonical key), `name`, `city`, `state`, `country`, `location` (point), `raw_names` (list), `merged_count` |
| `Sponsor` | `name` |
| `Intervention` | `name`, `type` |

Relationships
| Pattern | Properties |
|---|---|
| `(Trial)-[:STUDIES]->(Condition)` | |
| `(Condition)-[:BROADER]->(Condition)` | from MeSH ancestors (**verify in Phase 0** that the API payload includes them; otherwise load the MeSH hierarchy from NLM separately or drop hierarchy and say so) |
| `(Trial)-[:RUNS_AT]->(Site)` | `site_status` (per-site recruitment status) |
| `(Trial)-[:SPONSORED_BY]->(Sponsor)` | |
| `(Trial)-[:TESTS]->(Intervention)` | |

Indexes: unique `Trial.nct_id`, `Site.site_id`; point index on `Site.location`; vector index on `Trial.embedding`; full-text on `Trial.exclusion_text` and `Trial.title`.

## 7. Data scope (decide with numbers, not guesses)

- Statuses: `RECRUITING`, `NOT_YET_RECRUITING`, `ACTIVE_NOT_RECRUITING`, `COMPLETED` (completion date ≥ 2021-01-01), `TERMINATED`, `WITHDRAWN`.
- Areas: config-driven (`config.yaml`). Default demo areas: lung cancer + breast cancer. Alternative pair: oncology subset + one neurology condition.
- **Phase 1 decision rule:** call the API with `countTotal=true` per area/status first. If the combined total exceeds ~15,000 trials, narrow the conditions before downloading. Record counts in `docs/data-counts.md`.
- Committed demo store: a slice (one area, optionally one region) that fits **< 50 MB**. Full store → GitHub Release asset + rebuild script. GitHub warns at 50 MB and blocks files over 100 MB; vectors at 384 dims float32 ≈ 1.5 KB/trial, so 50k trials ≈ 77 MB of vectors alone.

## 8. Eligibility handling

- Split `eligibilityCriteria` into inclusion and exclusion by header detection (case-insensitive "Inclusion Criteria", "Exclusion Criteria", common variants).
- Embed **inclusion only** (cap length; chunk-and-mean or first N tokens, document the choice).
- Index exclusion in full-text. Never rely on vectors for negation.
- If headers are missing: `criteria_parsed=false`, embed nothing, full-text only. Report the percentage of trials in each case (measured, in `docs/evaluation.md`).

## 9. Site resolution (hard 3-hour time box)

1. Normalize facility strings (lowercase, strip punctuation and generic tokens such as "department of", "dept", "hospital", "medical center", "university"; keep a rare-token list).
2. Candidate key: `normalized_name + city + country`.
3. Merge candidates that share a rare token and lie within 1 km. **Guard:** do not merge when names contain distinct institution markers (e.g., "children's" vs "university") even if co-located.
4. Sample-check 50 pairs (mix of merged and non-merged), record precision and the failure modes in `docs/evaluation.md`. Do not exceed the time box; ship the heuristic with documented limits.
5. Before designing around coordinates, sample 200 locations and record how many lack `geoPoint`. Do not assume jitter/centroid behaviour without checking.

## 10. Queries (see `queries/`)

All queries are **templates to be verified against the installed Relate** in Phase 5.

- `q1_site_evidence.cypher`: sites near a point with counts of completed / terminated+withdrawn / active-competing trials in a condition subtree (graph + geo; no vector).
- `q2_semantic_competing.cypher`: active trials near a point under a condition subtree whose inclusion text is nearest to a query embedding (graph + geo + vector, pre-filtered).
- `q3_exclusion_keyword.cypher`: same as q2 plus a full-text filter on exclusion text.
- `q4_site_profile.cypher`: one site's trials by status for the explain view.

Output is always a table of components + NCT links, never one opaque number.

## 11. Agent / MCP story

- `relate serve --mcp stdio --read-only` gives an agent `read_cypher` and `get_schema`.
- Because live NL→Cypher is fragile, the repo ships **tested parameterized queries** plus `.agents/skills/hybrid-queries` and `mcp/AGENT_PROMPT.md` telling the agent to use those templates and show the final Cypher and parameters it ran.
- The `trialmap` CLI wraps the same templates so the demo works without any LLM.
- Demo video shows: a coordinator question → agent picks parameters → template runs → ranked sites with evidence components.

## 12. Phases, time boxes, gates

Time is measured from start of work, not calendar. Budget ≈ 3 working days.

| Phase | Output | Box | Gate (must pass to continue) |
|---|---|---|---|
| 0 Setup & discovery | Relate installed, skill installed, capabilities noted, API sample saved, repo tagged | 1.5 h | `relate "RETURN 1"` works; `docs/relate-notes.md` lists verified syntax for vector index, point index, SEARCH |
| 1 Ingest | Cached raw JSONL for chosen areas; counts doc | 2.5 h | counts recorded; scope decision made |
| 2 Normalize + eligibility | Clean records; header-parse coverage | 2 h | parse coverage measured |
| 3 Site resolution | Canonical sites; precision on 50 pairs | **3 h max** | precision recorded, then stop |
| 4 Embed + load | Full store + demo store; sizes | 3 h | **G1: demo store < 50 MB and opens read-only; one graph+geo query returns rows** |
| 5 Queries + tests | q1–q4 verified, pytest passes | 3 h | **G2: q2 returns pre-filtered vector hits with geo + condition filter** |
| 6 MCP + agent flow | Config, prompt, recorded transcript | 2 h | **G3: agent runs a template via read-only MCP end to end** |
| 7 Demo surface | CLI table; optional map export | 2.5 h | demo reproducible from clean clone |
| 8 Docs + submit | README, evaluation, video, tag, Devpost | 4 h | **G4: fresh clone → first result in < 5 min on a clean machine/shell** |

### Cut list (apply in this order if behind)
1. Drop the map/HTML view; keep CLI tables.
2. Drop WASM demo.
3. Drop weighted score view entirely (components only).
4. Reduce to one therapeutic area.
5. Drop q3 (exclusion keyword).
Never cut: committed store, read-only MCP demo, README mode/why section, repo tag, video.

## 13. Evaluation (small, honest, cheap)

- Site-merge precision on 50 pairs.
- Criteria-header parse coverage (% with headers / without).
- Share of site locations lacking `geoPoint` (200-sample).
- Query latency for q1–q3 on the demo store (wall time, measured, hardware noted).
- Qualitative check: for 3 canonical coordinator questions, hand-inspect the top 5 sites against the NCT pages and note mismatches.
- Report all numbers exactly as measured. Placeholders in README stay marked until filled from `docs/evaluation.md`.

## 14. Submission checklist (Devpost + rules)

- [ ] Public GitHub repo, MIT/Apache license
- [ ] Repo topic `relate` (required) and `relate-neo4j-hackathon` (recommended)
- [ ] README follows the template (Mode / Why this mode / What the graph models / Setup / Where data lives)
- [ ] Persistent store committed (`store/trialmap_demo.rl`) and inspectable
- [ ] Relate demonstrably running (CLI + MCP)
- [ ] 1–2 minute demo video
- [ ] Devpost description (use `docs/devpost-description.md`)
- [ ] Submitted Friday evening IST

## 15. Risks

| Risk | Mitigation |
|---|---|
| API pagination/field names differ from assumptions | Phase 0 saves a real sample; code reads fields defensively |
| Store too large | Demo slice rule; release asset for full store |
| Vector/point DDL differs from assumptions | Phase 0 verification, `docs/relate-notes.md` is source of truth |
| Writer conflict (one writer per process) | Build with a single process; serve MCP only on a finished store with `--read-only` |
| Site merge errors distort ranking | Show merged_count and raw_names in explain view; report precision |
| Out of time | Cut list above; gates are binary |
