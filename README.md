# TrialMap

**Rank clinical-trial sites by experience on record and competing-trial load, with one embedded Relate query that combines graph, geospatial, and vector search.**

> Registry triage, not medical advice. Registry presence is not proof of site performance. Every result links to its ClinicalTrials.gov record.


## Use case

Research coordinators, academic investigators, small sponsors, and patient-advocacy groups need to know **which sites** have relevant experience in a condition and are not already stretched thin by competing trials nearby. ClinicalTrials.gov holds this information, but it is nested per trial, with free-text eligibility and inconsistent facility names.

The relationships that matter:

- **Condition hierarchy:** a trial for a narrow condition should count under its broader parent conditions.
- **Trial → Site:** which sites ran or run which trials, with per-site status.
- **Site → location:** distance from a target point.
- **Trial ↔ eligibility meaning:** which active trials compete for a similar patient population.

## How it uses Relate

- **Mode:** single file (`store/trialmap_demo.rl`)
- **Why this mode:** the graph is a read-mostly artifact. A single file can be committed, cloned, and opened read-only by judges with no server. A larger full build is rebuildable with one command and published as a release asset.
- **What the graph models:** `Trial`, `Condition` (with `BROADER` hierarchy), `Site` (point location), `Sponsor`, `Intervention`; relationships `STUDIES`, `RUNS_AT {site_status}`, `SPONSORED_BY`, `TESTS`.
- **Relate features used:** Cypher pattern matching over the condition hierarchy; geospatial point distance; vector index (`db.index.vector.queryNodes`) over inclusion-criteria embeddings; full-text index (`db.index.fulltext.queryNodes`) over exclusion criteria; read-only MCP (`relate serve --mcp stdio --read-only`).

### How the three index types combine

In a single Cypher statement (`queries/q2_semantic_competing.cypher`), Relate combines **vector search** (`db.index.vector.queryNodes` over `trial_emb`), **geospatial filtering** (`point.distance` over `site_loc`), and **graph traversal** (`STUDIES` + `BROADER*0..2` over the MeSH condition hierarchy). `q3_exclusion_keyword.cypher` adds **full-text search** (`db.index.fulltext.queryNodes` over `trial_excl_ft`) to filter out trials mentioning an exclusion term.

```cypher
CALL db.index.vector.queryNodes('trial_emb', $k, $query_vec) YIELD node AS t, score
WHERE t.status IN ['RECRUITING', 'NOT_YET_RECRUITING', 'ACTIVE_NOT_RECRUITING']
MATCH (t)-[:STUDIES]->(c:Condition)-[:BROADER*0..2]->(root:Condition)
WHERE toLower(root.name) CONTAINS toLower($condition)
MATCH (t)-[:RUNS_AT]->(s:Site)
WHERE s.location IS NOT NULL
  AND point.distance(s.location, point({latitude: $lat, longitude: $lon})) <= $radius_km * 1000.0
WITH DISTINCT s,
     point.distance(s.location, point({latitude: $lat, longitude: $lon})) / 1000.0 AS distance_km,
     t, score
RETURN s.site_id AS site_id,
       s.name AS site_name,
       s.city AS city,
       s.country AS country,
       round(distance_km * 100.0) / 100.0 AS distance_km,
       0 AS completed_since_2021,
       0 AS terminated_or_withdrawn,
       count(t) AS active_competing,
       collect(t.nct_id)[0..5] AS nct_ids,
       round(max(score) * 1000.0) / 1000.0 AS max_similarity
ORDER BY active_competing DESC, max_similarity DESC, distance_km ASC
LIMIT $limit
```

## Setup and run

Prerequisites: Python 3.10+, `curl`.

```bash
# 1. Install Relate and its agent skill
curl -sSfL https://relatedb.ai/install.sh | bash
relate skill install        # optional, helps coding agents

# 2. Clone and install
git clone https://github.com/mshkh-dev/trialmap.git && cd trialmap
python3 -m venv .venv
source .venv/bin/activate        # bash/zsh (or `source .venv/bin/activate.fish` for fish)
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -e .
```

If you did not activate the venv, use `python -m trialmap ...` or `.venv/bin/trialmap ...`.

```bash
# 3. First result from the committed demo store (read-only; first run downloads the embedding model once)
python -m trialmap demo
```

### Ask your own question

Pass any condition, place, and radius directly via flags (no config file needed):

```bash
python -m trialmap rank --condition "non-small cell lung" --city Boston --radius 50 --like "EGFR mutant" --exclude "brain metastases"
```

Expected: three tables (q1 Boston NSCLC, q2 Boston EGFR semantic competing, q3 NYC PD-L1 excluding "brain metastases") with columns for completed trials, terminated/withdrawn, active competing trials, distance, and NCT links. For example, `q1` top sites near Boston: Dana-Farber Cancer Institute (0.2 km), Massachusetts General Hospital (0.2 km), Research Site (0.2 km), Brigham and Women's Hospital (0.2 km), Lahey Hospital (19.6 km).

### Ask it through an agent (MCP)

```bash
relate serve --mcp stdio --database store/trialmap_demo.rl --read-only
```

See `mcp/README.md` for Claude Desktop / Cursor config and `mcp/AGENT_PROMPT.md` for the prompt. The agent uses the tested query templates in `queries/` and shows the exact Cypher and parameters it ran.

### Rebuild the full store (optional)

```bash
trialmap ingest      # downloads from ClinicalTrials.gov v2 (cached, resumable)
trialmap build       # normalize, resolve sites, embed locally, load into Relate
```

No paid API is used. Embeddings run locally on CPU.

## Use another disease

The shipped demo store (`store/trialmap_demo.rl`) contains 900 `lung cancer` trials. The full store (`store/trialmap_full.rl`) is built from `config.yaml` via `trialmap ingest` and `trialmap build`.

To build a store for another disease:
1. Edit `config.yaml` (e.g. `areas: ["breast cancer"]`), then run `trialmap ingest` and `trialmap build`.
   - Shortcut: `trialmap ingest --area "breast cancer"` (overrides `areas` for that run only without modifying `config.yaml`).
   - Note on timing: Phase 1 ingest of 8,322 `lung cancer` trials (100 API requests) completed with 0.3 s polite sleep per page; total build time for 8,322 trials was 98.7 s (see `docs/evaluation.md`).
2. Query the new store:
   - `trialmap conditions --like breast`
   - `trialmap rank --condition "breast" --lat 42.36 --lon -71.06`

Troubleshooting: If `trialmap rank` prints `No condition matching '<x>' in this store.`, the store does not contain that condition; run `trialmap conditions` to see what it has.

## Where the data lives

- `store/trialmap_demo.rl` — committed demo store (size: **37.12 MB**, scope: **900 trials, 8,766 sites, 1,883 conditions, 38,201 RUNS_AT links**).
- Full store: published as a GitHub Release asset; rebuildable with `trialmap build`.
- Raw API cache: `data/raw/` (gitignored).

## Results and honest limits

- Site-merge precision on 50 sampled pairs: **72.0% (18/25)**, with **5/25 missed merges**
- Criteria headers parsed (inclusion/exclusion split): **91.6%** of trials embedded (7,624 / 8,322)
- Site locations missing coordinates (200 sample): **0.5%** (1 / 200)
- Query latency on the demo store (CPU, `relate-db` 1.5.0, median of 5 runs): `q1` **1,720.7 ms**, `q2` **1,457.1 ms**, `q3` **311.5 ms**, `q4` **0.7 ms**

Limits are detailed in [docs/limitations.md](docs/limitations.md): registry ≠ performance, heuristic site matching, eligibility meaning captured by embeddings only for inclusion text, scope limited to the configured therapeutic areas.

## Project files

| Path | Purpose |
|---|---|
| `blueprint.md` | design, schema, phases, gates |
| `instructions.md` | rules for the coding agent |
| `agy-prompts/` | phase-by-phase prompts |
| `.agents/skills/` | task skills for the coding agent |
| `queries/` | tested Cypher templates |
| `docs/` | notes, evaluation, limitations, video script |

## License

MIT. Data from ClinicalTrials.gov (U.S. National Library of Medicine), public registry data; not affiliated with NLM or Neo4j.
