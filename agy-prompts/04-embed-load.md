# Phase 4 — Embed and load into Relate (box: 3 h) — GATE G1

Read only: `instructions.md`, `blueprint.md` sections 5–7, `docs/relate-notes.md` (verified syntax), `.agents/skills/relate-cypher/SKILL.md`, `config.yaml`, `PROGRESS.md`.

## Tasks
1. `src/trialmap/embed.py`: load the configured sentence-transformers model on CPU; embed `inclusion_text` for trials where `criteria_parsed` is true (truncate to the documented length); write `data/processed/embeddings.npy` + `embedding_ids.json`. Batch size modest; show progress as counts. Assert the dimension equals `embedding_dim`.
2. `src/trialmap/load.py`: create the store `store/trialmap_full.rl` in ONE process:
   - constraints/indexes per blueprint, using the exact verified forms from `docs/relate-notes.md` (vector index dimension = embedding_dim; point index on Site.location; full-text on exclusion_text + title)
   - load Conditions (+ BROADER edges only if ancestors exist per Phase 0), Sponsors, Interventions, Trials (with embedding where available), Sites, and relationships using batched `UNWIND $rows` MERGE
   - batch size tuned from a quick measurement; log rows/second
   - close the database cleanly (checkpoint) before finishing
3. Wire `trialmap build` in `cli.py` to run the whole chain from `data/raw/`: normalize → eligibility → sites → embed → load, skipping stages whose outputs already exist (add `--force`). `--demo` runs the same chain for the demo slice only.
4. Demo store: `trialmap build --demo` writes `store/trialmap_demo.rl` containing only the `demo_area` slice (and optionally one region) and sized so the file is < `demo_max_mb` (45). If over, shrink the slice (fewer statuses first, then region, then trial cap) and record how.
5. Check whether Relate created any sidecar files/directories next to the store (for example `.relate/`). If the demo store needs them to open, commit them too and say so in README "Where the data lives"; verify by copying only the committed files into an empty directory and opening the store read-only there.
6. Verify G1 by opening the demo store **read-only** (separate process) and running: a count of nodes by label, one graph+geo query (sites within a radius of a point with a trial-count by status), and `PROFILE` or timing for it.
7. Record in `docs/evaluation.md` ("Store"): node/relationship counts by type, full and demo file sizes in MB, build time, peak memory if easily measured, query timing for the G1 query (hardware noted).

## Done when (G1)
- Demo store < 45 MB, opens read-only, graph+geo query returns plausible rows.
- Full store builds from `trialmap build`; `trialmap build --demo` builds the demo store.
- `PROGRESS.md` updated with G1 PASS/FAIL; commit includes `store/trialmap_demo.rl` only (full store gitignored).

## If G1 fails
Do not push on. Report the cause (size, syntax, memory). Apply the blueprint cut list item 4 (single area) or shrink the slice, and re-run.

## Report
Sizes, counts, build time, G1 result.
