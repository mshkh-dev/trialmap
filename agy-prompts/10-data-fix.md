# Phase 10 — Demo data diagnosis and fix (box: 2 h)

Read only: `instructions.md`, `PROGRESS.md`, `config.yaml`, `src/trialmap/cli.py`,
`docs/relate-notes.md` (verified syntax), `README.md` (headings only). No repo-wide greps.

## Safety rules
1. New branch `phase-10-datafix` from the branch with Phase 9 merged. Working tree must be clean.
2. Baseline: `pytest -q`, save counts. Save the current `trialmap demo` output (data rows only) to a
   scratch file outside the repo. Copy `store/trialmap_demo.rl` to a scratch backup.
3. Do not modify: `sites.py`, `eligibility.py`, `normalize.py`, `embed.py`, `queries/*`,
   `.agents/skills/*`, `cli.py`. This phase touches data and slicing only, not the interface.
4. Allowed to edit: `config.yaml` (append `demo_region` only); build/load slicing code (Task C only);
   a test for the slice; `docs/evaluation.md` (re-measure Store/Latency/sanity numbers only if the
   store is rebuilt); `docs/limitations.md` (append); `PROGRESS.md` (append).
5. Never commit `data/raw/` or the full store. One commit per task. Do not push.
6. At the end: `pytest -q` green, `git diff --stat` shows only allowed files.

## Task 0 — Diagnose (read-only; print numbers, change nothing)
On the demo store AND the full store if it exists locally, using read-only opens:
- Trial count by `status` (exact strings).
- For COMPLETED trials: count, min and max `completion_date`.
- The stored `location` of 4 named Boston hospitals and 4 NYC hospitals from the demo output, and
  how many distinct coordinates exist among all sites in Boston's city name.
- Sites whose name matches (case-insensitive) `research site|investigational site|clinical trial
  site|study site|^site \d+`: count, and their `merged_count` values.

Decision:
- Demo lacks COMPLETED/TERMINATED/WITHDRAWN but the full store has them → do Task C.
- Full store also lacks them → ingest/normalize bug: STOP and report exact counts per stage
  (raw → processed → store). Do not patch around it.
- Statuses exist but q1 returns 0 → status string or date-compare bug in the template: STOP and
  report the exact strings; do not edit q1.

## Task C — Fix the demo slice (only if Task 0 says so)
Rule: **never drop a status.** Shrink by region, then by capped sampling.
- Add `demo_region: {min_lat: 40.0, max_lat: 43.0, min_lon: -75.0, max_lon: -70.0}` to
  `config.yaml` (append; adjust if the scenario centres need a different box).
- Demo slice = trials with ≥1 site inside the box, keeping only sites inside the box, all six statuses.
- If still > `demo_max_mb`, cap per status proportionally with a fixed random seed; record the seed
  and caps. Never remove a whole status.
- Assert in a test that every scenario centre lies inside `demo_region`.
- Rebuild `store/trialmap_demo.rl` (single process), then re-check G1 read-only: statuses present,
  q1 returns non-zero experience columns for at least one Boston site.
- Re-measure and update only the numbers in `docs/evaluation.md` (Store, Latency, coordinator sanity
  checks) and the matching README numbers. Record the change in `PROGRESS.md`.

## Task D — Honest limitations
Append to `docs/limitations.md`: distances are as recorded in the registry and may be city-level
(only if Task 0 confirmed shared coordinates, with counts); placeholder-named sites and their counts.

## Done when
Baseline and final `pytest -q` green; G1 re-checked read-only; `git diff --stat` shows only allowed
files; `PROGRESS.md` Phase 10 row appended.

## Report (3–6 lines)
Task 0 numbers, which branch of the decision applied, test counts, what you cut.