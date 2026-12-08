# Phase 3 — Site resolution (HARD LIMIT: 3 hours)

Read only: `instructions.md`, `blueprint.md` section 9, `.agents/skills/site-resolution/SKILL.md`, `PROGRESS.md`. Open `data/processed/trials.jsonl` only through scripts (counts, samples of ≤ 20 rows).

## Tasks
1. Pre-check: sample 200 location rows; count missing `geoPoint`; record the number in `docs/evaluation.md` ("Coordinates"). Also record whether many different facilities share identical coordinates (yes/no + a count, no assumptions).
2. `src/trialmap/sites.py`: implement normalization, key merge, second-pass rare-token + 1 km merge, and the do-not-merge guard from the skill. Output `data/processed/sites.jsonl` (canonical sites) and `data/processed/trial_sites.jsonl` (trial_id, site_id, site_status).
3. `tests/test_sites.py`: the five cases listed in the skill. All must pass.
4. Precision check: generate 50 pairs (25 merged, 25 near-miss), write `docs/site-merge-sample.csv`, judge each pair, compute precision and count missed merges. Add to `docs/evaluation.md` ("Site resolution") with 3 failure examples.
5. One adjustment round at most; then stop regardless of precision. Record the final numbers and known failure modes in `docs/limitations.md` ("Site matching").

## Done when
- sites and trial_sites files exist; tests pass; precision and coordinate-missing numbers recorded; `PROGRESS.md` updated; commit.

## Report
Raw location rows → canonical sites counts, precision, missed-merge count, % missing coordinates. State plainly if you hit the time box.
