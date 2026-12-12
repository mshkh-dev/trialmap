<h1 align="center">TrialMap</h1>
<p align="center"><b>Clinical-trial site feasibility on a Relate graph.</b><br>
Rank sites by experience on record and competing-trial load. One embedded store, one query that combines graph, geo and vector search.<br>
Local-first. Evidence in components, never one opaque score.</p>

> Registry triage, not medical advice. Presence in the registry is not proof of site performance. Every row lists NCT IDs so you can verify it on ClinicalTrials.gov.

## Demo

[![TrialMap Hackathon Demo](https://img.youtube.com/vi/cRG2U14e5NM/hqdefault.jpg)](https://youtu.be/cRG2U14e5NM)
---

## Table of contents

- [What is TrialMap?](#what-is-trialmap)
- [Features](#features)
- [How it works](#how-it-works)
- [How it uses Relate](#how-it-uses-relate)
- [Quick start](#quick-start)
- [Using TrialMap](#using-trialmap)
- [Use it through an agent (MCP)](#use-it-through-an-agent-mcp)
- [Use another disease](#use-another-disease)
- [Configuration](#configuration)
- [Data and safety model](#data-and-safety-model)
- [Evaluation](#evaluation)
- [Project status](#project-status)
- [Project layout](#project-layout)
- [Development](#development)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [FAQ: why not just search ClinicalTrials.gov?](#faq-why-not-just-search-clinicaltrialsgov)
- [Acknowledgments](#acknowledgments)
- [License](#license)

## What is TrialMap?

Research coordinators, academic investigators, small sponsors and patient-advocacy groups keep asking one question: *which sites near this location have run trials in this condition, and are they already stretched thin by competing studies?*

ClinicalTrials.gov holds the answer, but it is spread across thousands of nested records. Eligibility criteria are free text, one hospital appears under many spellings, and some trials list hundreds of locations. The answer is really a **graph question**:

| Relationship | Why it matters |
| --- | --- |
| Condition hierarchy | A trial for a narrow condition should count under its broader parent conditions. |
| Trial → Site | Which sites ran, or are running, which trials, with per-site status. |
| Site → location | Distance from the place you care about. |
| Eligibility meaning | Which active trials compete for a similar patient population. |

TrialMap loads public registry data into a single-file Relate store and answers it with one query. For a condition and a place it returns sites with **score components** (completed since 2021, terminated or withdrawn, active competing, distance), plus sample NCT IDs for every row.

Real output from the committed demo store (Boston, 50 km, non-small cell lung):

```
Site                              Completed >=2021   Term/Withdr.   Active competing
Massachusetts General Hospital                  18             23                 26
Dana-Farber Cancer Institute                     9             17                 30
Brigham and Women's Hospital                     3              1                  7
Tufts Medical Center                             2              2                  0
```

## Features

- **Condition-aware counting:** trials are counted under broader parent conditions through a `BROADER` hierarchy.
- **Evidence components, not a score:** completed since 2021, terminated or withdrawn, active competing, distance. Sort by `experience`, `load` or `distance`.
- **Semantic competition:** find active trials whose inclusion criteria resemble a phrase you give ("EGFR mutant"), using vector search pre-filtered by condition and geography.
- **Exclusion filter:** drop trials whose exclusion text mentions a term ("brain metastases"), using full-text search. Exclusion text is deliberately not embedded, because dense embeddings handle negation poorly.
- **Site entity resolution:** raw facility names are normalised and merged on rare tokens plus a 1 km radius, with a do-not-merge guard.
- **Every knob is a flag:** no config file is edited to ask a question. Disease, city or coordinates, radius, phrase and exclusion are all command-line options.
- **Friendly failures:** an unknown condition prints the closest names in the store instead of an empty table; `trialmap conditions` lists what the store holds.
- **Read-only MCP:** an agent can run the tested query templates over `relate serve --mcp stdio --read-only` and show the Cypher it used.
- **No paid API:** embeddings run locally on CPU.

## How it works

```
 ClinicalTrials.gov v2 API
   (cursor pagination, cached, resumable)
              |
              v
        trialmap ingest ------> data/raw/ (gitignored)
              |
              v
        trialmap build
   normalize -> split eligibility -> resolve sites -> embed inclusion text -> load
              |
              v
     Relate store (.rl, single file)
   Trial - STUDIES -> Condition - BROADER -> Condition
   Trial - RUNS_AT {site_status} -> Site (point location)
   Trial - SPONSORED_BY -> Sponsor, Trial - TESTS -> Intervention
              |
     +--------+---------------------------+
     v                                    v
 queries/q1..q5 (tested Cypher)    relate serve --mcp --read-only
     |                                    |
     v                                    v
 trialmap rank / demo / conditions    your agent (shows its Cypher)
```

**Eligibility.** The registry stores eligibility as one text blob. TrialMap splits it into inclusion and exclusion text. Inclusion text is embedded (`all-MiniLM-L6-v2`, 384 dimensions) for vector search. Exclusion text stays as text for full-text search. Trials whose criteria cannot be split are never embedded, and their raw text is kept.

**Sites.** The registry has 156,848 raw location rows in the lung-cancer slice. TrialMap resolves them to 24,837 canonical sites and 140,177 trial-site links. Matching favours precision over recall (see [Evaluation](#evaluation)).

**Pre-filtering.** Condition and distance filters run in the same statement as the vector search, so the nearest-neighbour step only considers trials that already qualify.

## How it uses Relate

- **Mode:** single file (`store/trialmap_demo.rl`).
- **Why this mode:** the graph is a read-mostly artifact. A single file can be committed, cloned and opened read-only by anyone, with no server. A larger full build is rebuilt with one command.
- **What the graph models:** `Trial`, `Condition` (with a `BROADER` hierarchy), `Site` (point location), `Sponsor`, `Intervention`; relationships `STUDIES`, `RUNS_AT {site_status}`, `SPONSORED_BY`, `TESTS`.
- **Relate features used:** Cypher pattern matching over the condition hierarchy; geospatial point distance; a vector index (`db.index.vector.queryNodes`) over inclusion-criteria embeddings; a full-text index (`db.index.fulltext.queryNodes`) over exclusion criteria; read-only MCP.

### One statement, three index types

`queries/q2_semantic_competing.cypher` combines vector search, geospatial filtering and graph traversal in a single statement. `q3_exclusion_keyword.cypher` adds full-text search to drop trials that mention an exclusion term.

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
RETURN s.site_id AS site_id, s.name AS site_name, s.city AS city, s.country AS country,
       round(distance_km * 100.0) / 100.0 AS distance_km,
       count(t) AS active_competing,
       collect(t.nct_id)[0..5] AS nct_ids,
       round(max(score) * 1000.0) / 1000.0 AS max_similarity
ORDER BY active_competing DESC, max_similarity DESC, distance_km ASC
LIMIT $limit
```

| Query | Purpose |
| --- | --- |
| `q1_site_evidence` | Sites within a radius with completed, terminated and active counts for a condition |
| `q2_semantic_competing` | Active competing trials by site, ranked by similarity to a phrase |
| `q3_exclusion_keyword` | `q2` plus a full-text exclusion filter |
| `q4_site_profile` | One site's trials and statuses |
| `q5_list_conditions` | Condition names in the store with trial counts |

## Quick start

Requires Python 3.10 or later and `curl`.

```bash
# 1. Install Relate (and its optional agent skill)
curl -sSfL https://relatedb.ai/install.sh | bash
relate skill install

# 2. Clone and install
git clone https://github.com/mshkh-dev/trialmap.git && cd trialmap
python3 -m venv .venv
source .venv/bin/activate          # fish: source .venv/bin/activate.fish
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -e .

# 3. Run the demo against the committed store (read-only)
trialmap demo
```

If you did not activate the venv, use `python -m trialmap demo` or `.venv/bin/trialmap demo`.

The first run downloads the embedding model once (`all-MiniLM-L6-v2`). After that it runs offline on CPU.

The committed demo store holds **899 lung-cancer trials and 674 sites** in the northeastern US (latitude 40 to 43, longitude -75 to -70), with all six statuses. City queries outside that box return nothing. Build the full store (see [Use another disease](#use-another-disease)) for wider coverage.

## Using TrialMap

Run `trialmap --help` for all options. Every query is a set of flags.

```bash
# Sites near Boston with NSCLC experience
trialmap rank --condition "non-small cell lung" --city Boston --radius 50

# Add a semantic phrase and an exclusion term
trialmap rank --condition "non-small cell lung" --city Boston \
  --like "EGFR mutant" --exclude "brain metastases"

# Coordinates instead of a city, and a different sort
trialmap rank --condition "lung" --lat 40.7128 --lon -74.0060 --sort load

# What does the store contain?
trialmap conditions --like lung
```

| Command | What it does |
| --- | --- |
| `trialmap demo` | Runs the saved example queries (three views) against the demo store |
| `trialmap demo --condition ... --city ...` | Runs the same three views for any condition and place |
| `trialmap demo --list` / `--only ID` / `--seek-file PATH` | List, pick or load saved queries |
| `trialmap rank` | Rank sites for a condition and place (flags below) |
| `trialmap conditions [--like] [--limit] [--json]` | List condition names in the store with trial counts |
| `trialmap ingest [--area "<term>"]` | Download registry data (cached, resumable) |
| `trialmap build [--force] [--demo]` | Normalise, resolve sites, embed locally, load into Relate |
| `trialmap embed-text "<phrase>"` | Print a phrase embedding as JSON (for agents) |

`rank` flags: `--condition` (required), `--city` or `--lat/--lon` (one is required), `--radius`, `--like`, `--exclude`, `--limit`, `--sort experience|load|distance`, `--store`.

- `--city` resolves coordinates from the sites in the store. A missing or ambiguous city exits with code 2 and says why.
- The default sort is `experience`: completed trials first, then fewest active competitors, then distance.
- `default_seek.yaml` holds the saved queries `trialmap demo` plays when no flags are given. It is optional, and no query needs it.

## Use it through an agent (MCP)

```bash
relate serve --mcp stdio --database store/trialmap_demo.rl --read-only
```

The server exposes read-only `read_cypher` and `get_schema` tools, and write statements are refused. The agent prompt tells the agent to use the tested templates in `queries/`, to pass condition, place and radius directly as parameters (no config file is involved), and to show the exact Cypher it ran. See [`mcp/README.md`](mcp/README.md) for Claude Desktop and Cursor configuration and [`mcp/AGENT_PROMPT.md`](mcp/AGENT_PROMPT.md) for the prompt.

## Use another disease

Pick a disease at ingest time. Nothing else changes.

```bash
trialmap ingest --area "breast cancer"     # overrides `areas` in config.yaml for this run only
trialmap build                             # normalise, resolve sites, embed locally, load into Relate
trialmap conditions --like breast
trialmap rank --condition "breast" --city Boston
```

`--area` is repeatable and never rewrites `config.yaml`. You can instead edit `areas` there. The lung-cancer slice (8,322 trials) took about 100 API requests with a 0.3 s polite delay, and the full build took **198.3 s** on CPU. Other diseases have not been timed.

## Configuration

`config.yaml` controls what `ingest` and `build` download and how the demo slice is cut. It is not used to ask questions.

| Setting | Default | Meaning |
| --- | --- | --- |
| `areas` | `["lung cancer"]` | Conditions to ingest (override per run with `--area`) |
| `statuses` | six statuses | Recruiting, not yet recruiting, active, completed, terminated, withdrawn |
| `completed_since` | `2021-01-01` | Completed trials before this date are dropped during ingest |
| `page_size` / `sleep_seconds` | `500` / `0.3` | API page size and polite delay between requests |
| `embedding_model` | `all-MiniLM-L6-v2` | Local sentence-transformers model |
| `embedding_dim` / `embedding_max_tokens` | `384` / `256` | Vector size and input limit |
| `demo_area` | `lung cancer` | Area used for the committed demo store |
| `demo_region` | lat 40 to 43, lon -75 to -70 | Bounding box for the demo slice; never drops a status |
| `demo_max_mb` | `45` | Size cap for the demo store |
| `paths` | `data/raw`, `data/processed`, `store/...` | Where files live |

The lung-cancer slice by status when it was measured (Dec 8, 2026):

| Status | Trials |
| --- | ---: |
| RECRUITING | 2,329 |
| NOT_YET_RECRUITING | 811 |
| ACTIVE_NOT_RECRUITING | 1,037 |
| COMPLETED (since 2021, filtered client-side) | 2,089 |
| TERMINATED | 1,587 |
| WITHDRAWN | 469 |
| **Total** | **8,322** |

## Data and safety model

- **Public data only:** ClinicalTrials.gov registry records. No patient data of any kind.
- **Read-only by design for judges and agents:** the demo store is opened read-only, and the MCP server runs with `--read-only` so writes are refused.
- **One writer per store:** never run `trialmap build` while a server has the store open.
- **No paid API:** embeddings run locally. The only network use is the registry download and a one-time embedding model download.
- **Triage, not advice:** output is registry evidence. It does not say a site is good, bad or suitable for a patient.
- **Every row is checkable:** sample NCT IDs are shown so a result can be verified on ClinicalTrials.gov.
- **Placeholder sites are flagged:** names such as "Research Site" or "Investigational Site" are marked ⚠ because they may combine several real sites.

## Evaluation

All numbers come from `docs/evaluation.md`, measured on the full lung-cancer build unless noted.

| Measure | Scope | Result |
| --- | --- | --- |
| Eligibility split | 8,322 trials | **91.6%** embedded (7,624); 88.5% had both inclusion and exclusion, 3.1% inclusion only |
| Eligibility not split | 8,322 trials | 7.1% had no recognisable headers (591); 1.3% exclusion only (107). These are never embedded. |
| Missing coordinates | 200 sampled location rows | **0.5%** (1 / 200) |
| Site resolution | 156,848 raw rows | **24,837** canonical sites, **140,177** trial-site links |
| Merge precision | 25 merged pairs sampled | **72.0%** (18 / 25) |
| Missed merges | 25 near-miss pairs sampled | **5 / 25** should have merged |
| Shared coordinates | all sites | 3,385 coordinates are shared by more than one facility name (up to 550 at one point) |
| Full store | 8,322 trials | 172.25 MB, built in 198.3 s |
| Manual spot checks | 3 scenarios (Boston, New York, Houston) | Sampled NCT IDs checked against their registry records and matched the condition |

How to read these numbers:

- The two site-resolution rows come from the 50-pair check in `docs/site-merge-sample.csv`: 25 pairs the algorithm merged and 25 near-misses it did not. About one in four sampled merges joined two different facilities, for example Cleveland Clinic with University Hospital Cleveland Medical Center, which share the rare token "cleveland" within 1 km. Treat site rows as leads to verify.
- The sample is small, so these percentages are rough.

## Project status

**Verified** (author's machine, Python 3.14.10, Dec 10, 2026):
- 32 automated tests pass.
- `trialmap demo` runs against the committed demo store and returns non-zero completed, terminated and active counts for Boston sites.
- A clean-clone check (`scripts/clean_clone_check.sh`) passes in 168 s.
- An unknown condition prints the friendly "No condition matching" message with exit code 0.

**Known limitations:**
- **Registry presence is not performance.** A site with many trials is not proven better.
- **Distances are city-level.** Many sites in one city share one registry coordinate, so distance cannot separate sites inside a city.
- **Condition names are not canonicalised.** Spelling variants appear as separate entries in `trialmap conditions`. Queries still match them because the filter ignores case.
- **q2 and q3 count only active trials,** so their completed and terminated columns always read 0.
- **The demo store is a regional lung-cancer slice** (northeastern US).
- **The embedding model downloads once** on the first run.

More detail in [`docs/limitations.md`](docs/limitations.md).

## Project layout

```
trialmap/
├── src/trialmap/
│   ├── cli.py            commands: ingest, build, demo, rank, conditions, embed-text
│   ├── __main__.py       python -m trialmap
│   ├── config.py         config.yaml loading
│   ├── ingest.py         ClinicalTrials.gov v2 download (cached, resumable)
│   ├── normalize.py      flatten registry records
│   ├── eligibility.py    split inclusion and exclusion text
│   ├── sites.py          site normalisation and entity resolution
│   ├── embed.py          local embeddings
│   ├── load.py           load into Relate, demo slicing
│   └── seek.py           saved queries from default_seek.yaml
├── queries/              tested Cypher templates (q1 to q5)
├── store/                committed demo store (trialmap_demo.rl)
├── mcp/                  MCP setup and agent prompt
├── docs/                 evaluation, limitations, data counts, notes
├── tests/                unit tests
├── config.yaml           what ingest and build download
├── default_seek.yaml     optional saved queries for `trialmap demo`
├── scripts/              clean_clone_check.sh
├── .agents/skills/       specification files for the coding agent
├── blueprint.md          design, schema, phases
├── instructions.md       rules the coding agent follows
└── agy-prompts/          phase-by-phase prompts
```

## Development

```bash
pip install -e ".[dev]"
pytest -q
bash scripts/clean_clone_check.sh .
```

This project was built with an AI coding agent working from a written specification (`blueprint.md`, `instructions.md`, `.agents/skills/`, `agy-prompts/`). The specification is part of the repository so the process can be audited.

## Roadmap

- Canonicalise condition names and merge obvious spelling variants.
- Improve site resolution: reduce wrong merges and merge sponsor-coded names.
- Re-measure query latency and publish a reproducible benchmark.
- Cross-platform test runs.

## Contributing

Issues and pull requests are welcome.

1. Open an issue first for anything larger than a small fix.
2. Run `pytest -q` before you open a pull request, and add a test for new logic.
3. Keep results honest: no invented metrics, and keep the "registry presence is not performance" and "triage, not medical advice" disclaimers.
4. Changes to site-merge rules need a measured reason, such as a before-and-after on the 50-pair sample.
5. Never commit `data/raw/` or the full store.

## FAQ: why not just search ClinicalTrials.gov?

ClinicalTrials.gov search shows trials and their locations one record at a time. It does not total up per-site experience across a condition hierarchy, show how many competing trials a site already runs, or compare trials by the meaning of their eligibility text. TrialMap does these on top of the same public data.

It does not replace feasibility work that uses data the registry does not hold, such as actual enrolment rates or site performance. No claim is made that TrialMap outperforms any other tool; it is built to be checked against the registry row by row.

## Acknowledgments

- Data: ClinicalTrials.gov (U.S. National Library of Medicine), public registry data.
- Database: [Relate by Neo4j](https://relatedb.ai).
- Embeddings: [sentence-transformers](https://www.sbert.net) `all-MiniLM-L6-v2`.
- Built with Python, typer, rich, numpy, PyYAML and requests.

## License

GNU AGPL-3.0. Not affiliated with NLM or Neo4j.