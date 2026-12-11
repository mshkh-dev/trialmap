# Devpost description (measured values only)

**Title:** TrialMap — clinical-trial site feasibility on a Relate graph

**Tagline:** Rank sites by experience on record and competing-trial load with one embedded query that combines graph, geo, and vector search.

## What it does
TrialMap loads public ClinicalTrials.gov data into a single-file Relate store and answers one question: which sites near this location have experience in this condition and are not already crowded with competing trials? For a condition and a place it returns evidence components per site (completed since 2021, terminated or withdrawn, active competing, distance) with sample NCT IDs you can check on the registry. An optional semantic step finds competing trials whose inclusion criteria resemble a described patient population, and an exclusion filter drops trials that mention a term such as "brain metastases".

Every query is a set of command-line flags (condition, city or coordinates, radius, phrase, exclusion), so nothing is hard-coded to one disease. A disease is chosen at ingest time with `trialmap ingest --area "<term>"`, and `trialmap conditions` shows what a store holds.

## What connects to what
Trials → Conditions (with a broader/narrower hierarchy) → Sites (with point locations) → Sponsors and Interventions. Per-site status sits on the Trial–Site relationship. Inclusion criteria become vectors; exclusion criteria stay searchable text, because dense embeddings handle negation poorly.

## How it uses Relate
- Mode: single file (`store/trialmap_demo.rl`, about 26 MB, 899 trials, 674 sites), committed and opened read-only by anyone, no server
- Graph traversal over the condition hierarchy, geospatial distance, vector search over inclusion embeddings and full-text over exclusion text, in a single statement (`db.index.vector.queryNodes` + `point.distance` + `BROADER*0..2`)
- `relate serve --mcp stdio --read-only` so an agent can run the tested queries and show its Cypher
- Local embeddings (all-MiniLM-L6-v2) on CPU; no paid API

## Real-world data, honest limits
Registry data is nested and messy: free-text eligibility, inconsistent facility names, up to hundreds of locations per trial. Measured on the full lung-cancer build (8,322 trials): 91.6% of trials have criteria split and embedded, 0.5% of sampled location rows (1 of 200) lack coordinates, and 156,848 raw location rows resolve to 24,837 sites. Site matching is conservative and imperfect: on a 50-pair check, 72.0% (18 of 25) of merged pairs were correct and 5 of 25 near-misses should have merged, so one hospital can still appear as several rows. Many sites in a city share one registry coordinate, so distance is city-level. Registry presence is not proof of site performance; this is triage, not medical advice.

## Try it
```
git clone https://github.com/mshkh-dev/trialmap.git && cd trialmap
python3 -m venv .venv && source .venv/bin/activate
pip install torch --index-url https://download.pytorch.org/whl/cpu && pip install -e .
trialmap demo
```
The committed demo store is a lung-cancer slice of the northeastern US with all six trial statuses. The first run downloads the embedding model once; after that it works offline. Repo topics: `relate`, `relate-neo4j-hackathon`.

## Built with
Relate by Neo4j, Python, sentence-transformers, typer, rich, ClinicalTrials.gov API v2.