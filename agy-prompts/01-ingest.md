# Phase 1 — Ingest (box: 2.5 h)

Read only: `instructions.md`, `blueprint.md` section 7, `PROGRESS.md`, `docs/relate-notes.md` (API field paths section), `.agents/skills/ctgov-api/SKILL.md`, `src/trialmap/config.py` (create if missing).

## Tasks
1. Create `config.yaml` with `areas` (default: "lung cancer", "breast cancer"), `statuses` (the six from the blueprint), `completed_since: 2021-01-01`, `page_size`, `sleep_seconds`, `embedding_model`, `embedding_dim: 384`, `demo_area`, `demo_max_mb: 45`.
2. Write `src/trialmap/ingest.py`:
   - `count` command: for each area × status, call with `countTotal=true` and `pageSize=1`; print a table; write `docs/data-counts.md` with the numbers and the date.
   - `ingest` command (downloads): sequential, polite, resumable, caches each page as JSONL under `data/raw/`; requests only the needed fields if the `fields` filter works (otherwise full studies); filters COMPLETED by completion date ≥ `completed_since` using the approach verified in Phase 0 (server-side filter, or client-side after download — say which).
   - no printing of records; progress as counts only.
3. Run `count` first. Apply the rule: if total unique trials across chosen areas > ~15,000, narrow `areas` and re-run `count` until under. Save the decision in `PROGRESS.md` Decisions log with the numbers.
4. Run `trialmap ingest`. If interrupted, rerun to resume.
5. Write a tiny test `tests/test_ingest.py` for the cache/resume logic using a fake session (no network).

## Done when
- `docs/data-counts.md` exists with measured counts; scope decision recorded.
- `data/raw/` contains downloaded pages; rerunning `trialmap ingest` makes zero new requests.
- Test passes; `PROGRESS.md` updated; commit (without data/raw).

## Report
Counts per area/status, final trial total, any rate-limit behaviour observed.
