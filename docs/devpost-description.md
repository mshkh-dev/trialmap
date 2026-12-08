# Devpost description (fill with measured values only)

**Title:** TrialMap — clinical-trial site feasibility on a Relate graph

**Tagline:** Rank sites by experience on record and competing-trial load with one embedded query that combines graph, geo, and vector search.

## What it does
TrialMap loads public ClinicalTrials.gov data into a single-file Relate store and lets you ask: which sites near this location have experience in this condition and are not already crowded with competing trials? It returns evidence components (completed since 2021, terminated/withdrawn, active competing, distance) and links to the registry. An optional semantic step finds competing trials whose inclusion criteria resemble a described patient population.

## What connects to what
Trials → Conditions (with a broader/narrower hierarchy) → Sites (with locations) → Sponsors and Interventions. Per-site status sits on the Trial–Site relationship. Inclusion criteria become vectors; exclusion criteria stay searchable text.

## How it uses Relate
- Mode: single file (`store/trialmap_demo.rl`, 37.12 MB), read-only for judges
- Graph traversal over the condition hierarchy, geospatial distance, vector search over inclusion embeddings, full-text over exclusion text — single statement (`db.index.vector.queryNodes` + `point.distance` + `BROADER*0..2`)
- `relate serve --mcp stdio --read-only` so an agent can run the tested queries and show its Cypher
- Local embeddings; no paid API

## Real-world data, honest limits
Registry data is nested and messy: free-text eligibility, inconsistent facility names, up to thousands of locations per trial. Measured: 91.6% eligibility parse coverage, 72.0% (18/25) site-merge precision on 50 pairs, 0.5% missing coordinates in a 200-row sample. Registry presence is not proof of site performance; this is triage, not medical advice.

## Try it
`pip install -e . && trialmap demo` (no network needed for the demo store). Repo topics: `relate`, `relate-neo4j-hackathon`.

## Built with
Relate by Neo4j, Python, sentence-transformers, ClinicalTrials.gov API v2.
