# TrialMap

**Rank clinical-trial sites by experience on record and competing-trial load, with one embedded Relate query that combines graph, geospatial, and vector search.**

> Registry triage, not medical advice. Registry presence is not proof of site performance. Every result links to its ClinicalTrials.gov record.

<!-- Replace TODO(measure) markers only with numbers from docs/evaluation.md -->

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
- **Relate features used:** Cypher pattern matching over the condition hierarchy; geospatial point distance; vector index with `SEARCH` over inclusion-criteria embeddings; full-text index over exclusion criteria; read-only MCP (`relate serve --mcp stdio --read-only`).

`TODO(verify)`: confirm the final query shapes in `queries/` match the syntax recorded in `docs/relate-notes.md`.

## Setup and run

Prerequisites: Python 3.10+, `curl`.

```bash
# 1. Install Relate and its agent skill
curl -sSfL https://relatedb.ai/install.sh | bash
relate skill install        # optional, helps coding agents

# 2. Clone and install
git clone <this-repo-url> trialmap && cd trialmap
pip install -e .

# 3. First result from the committed demo store (read-only, no network)
trialmap rank --store store/trialmap_demo.rl \
  --condition "Carcinoma, Non-Small-Cell Lung" --lat 42.36 --lon -71.06 --radius-km 100
```

Expected: a table of sites with columns for completed trials, terminated/withdrawn, active competing trials, distance, and NCT links. `TODO(measure)`: add a trimmed sample output after Phase 5.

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

## Where the data lives

- `store/trialmap_demo.rl` — committed demo store (size: `TODO(measure)` MB, scope: `TODO(measure)`).
- Full store: published as a GitHub Release asset; rebuildable with `trialmap build`.
- Raw API cache: `data/raw/` (gitignored).

## Results and honest limits

- Site-merge precision on 50 sampled pairs: `TODO(measure)`
- Criteria headers parsed (inclusion/exclusion split): `TODO(measure)` % of trials
- Site locations missing coordinates (200 sample): `TODO(measure)` %
- Query latency on the demo store (hardware noted): `TODO(measure)`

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
