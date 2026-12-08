# Phase 0 — Setup and discovery (box: 1.5 h)

Read only: `instructions.md`, `blueprint.md` sections 4, 6, 7, `.agents/skills/relate-cypher/SKILL.md`, `.agents/skills/ctgov-api/SKILL.md`.

## Tasks
1. `git init`, create `.gitignore` entries already provided; make the first commit. Do not push yet.
2. Install Relate: `curl -sSfL https://relatedb.ai/install.sh | bash`, then `relate skill install`. Confirm `relate "RETURN 1 AS ok"` works.
3. Create a venv, install `pyproject.toml` deps (`pip install -e .`). Confirm `import relate` works and `relate.connect(":memory:")` runs `RETURN 1`.
4. Run `CALL dbms.listCapabilities()` and save the output (trimmed) into `docs/relate-notes.md`.
5. Verify, with tiny `:memory:` experiments, each unverified item in the relate-cypher skill:
   - create a vector index with a 384-dim property and insert two nodes with vectors; run the `SEARCH` form; record the working syntax
   - create nodes with a point property; create a point index; run a distance filter; record syntax
   - run a combined statement: geo predicate + vector SEARCH (or document the closest working form and the fallback you would use)
   - create a full-text index on a string property and run a keyword query
   - pass a Python list of floats as a parameter and read it back
   Record each as: goal, working Cypher, error text if any, final form.
6. Fetch ONE recruiting lung-cancer study from the ClinicalTrials.gov v2 API; save the JSON to `data/samples/study_sample.json`. Print only the list of field paths found (not values) and compare with the paths in `instructions.md`; write mismatches into `docs/relate-notes.md` under "API field paths".
7. Check whether `derivedSection.conditionBrowseModule` contains ancestor terms. Record yes/no with the exact key names.
8. Create the GitHub repo (public) if the user's `gh` is configured; otherwise print the commands for the user. Add topics `relate` and `relate-neo4j-hackathon`.

## Done when
- `docs/relate-notes.md` has verified syntax for vector index/SEARCH, point index/distance, full-text, list parameters, and the API field-path comparison + MeSH ancestor finding.
- `PROGRESS.md` Phase 0 row updated; commit made.

## Report
Gate result, the verified `SEARCH` and point/distance forms (one line each), and the MeSH ancestors finding.
