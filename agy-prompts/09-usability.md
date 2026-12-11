# Phase 09 — Usability: any disease, friendly empty results, `--area` (box: 2 h)

Read only: `instructions.md`, `PROGRESS.md`, `config.yaml`, `src/trialmap/cli.py`,
`docs/relate-notes.md` (verified syntax), `README.md` (headings only). No repo-wide greps.

## Safety rules (read first)
1. Create branch `phase-09-usability` from the current verified branch. The working tree must be clean.
2. Baseline: run `pytest -q` and note the pass counts. Save the current `trialmap rank` output for one
   known query to a scratch file outside the repo.
3. **Additive only.** Do not change the behaviour of any existing command, flag, default, or query.
4. Do not modify: `sites.py`, `eligibility.py`, `normalize.py`, `embed.py`, `queries/q1`–`q4`,
   `.agents/skills/*`, `config.yaml`, any data file or store.
5. Allowed to edit:
   - `src/trialmap/cli.py` (add only: the empty-result message, the `conditions` command, the `--area` option)
   - the ingest module, for the `--area` override only
   - new `queries/q5_list_conditions.cypher`
   - new `tests/test_usability.py`
   - `README.md` (insert a new section; do not rewrite existing text)
   - `mcp/AGENT_PROMPT.md` (append one bullet)
   - `PROGRESS.md` (append)
6. One commit per task. Do not push.
7. Never open the store for writing. Never commit `data/raw/` or a full store.
8. At the end: `pytest -q` (all previously passing tests must still pass) and `git diff --stat` shows only allowed files.

## Task A — Friendly result when a condition is not in the store
Today a condition that is not in the store may return an empty table or an error.
- When the condition filter matches no `Condition` node, print:
  `No condition matching '<x>' in this store.`
  followed by up to 10 closest condition names (stdlib `difflib.get_close_matches` over the names
  already in the store; read-only query) and the hint
  `Run: trialmap conditions --store <path> --like <word>`.
- Exit code 0. No stack trace.
- If the condition matches but there are no sites in the radius, keep the existing behaviour.
- Apply to every command that takes `--condition`, via one shared helper function. Do not duplicate it.

## Task B — `trialmap conditions`
- `trialmap conditions --store PATH [--like TEXT] [--limit 25] [--json]`
- Lists condition names in the store with trial counts, most trials first. `--like` is a
  case-insensitive substring filter. `--json` prints a JSON array of `{name, trials}`.
- Query lives in new `queries/q5_list_conditions.cypher`, read-only, parameterised, using only syntax
  already verified in `docs/relate-notes.md`.
- Append one bullet to `mcp/AGENT_PROMPT.md`: "To discover what conditions the store holds, run
  `trialmap conditions` or call the equivalent read-only query before assuming a condition name."

## Task C — README "Use another disease" and required `--area`
1. Insert a new section "Use another disease" (do not edit existing sections). Content:
   - What is in the shipped demo store (area, region) and that the full store is built by
     `trialmap ingest` + `trialmap build` from `config.yaml`.
   - Edit `config.yaml` → `areas: ["breast cancer"]` (one example), then run `trialmap ingest` and
     `trialmap build`. State how long ingest takes using only numbers recorded in
     `docs/data-counts.md` or `PROGRESS.md`. Do not invent timings.
   - Then query it: `trialmap conditions --like breast`, then `trialmap rank --condition "breast" ...`.
2. Add a short troubleshooting note: "No condition matching" means the store does not contain it;
   use `trialmap conditions` to see what it has.
3. **REQUIRED:** `trialmap ingest --area "<term>"` (repeatable).
   - When given, it overrides `areas` from config for that run only.
   - It never writes `config.yaml` (rewriting with PyYAML would strip the file's comments).
   - No flag → identical behaviour to today.
   - Add to the README section: `Shortcut: trialmap ingest --area "breast cancer"`.
   - Raw output goes to the same `paths.raw` directory with area-specific file names so a second
     area does not overwrite the first. If the current layout cannot do that without touching
     existing code, STOP and report instead of restructuring.

## Tests (`tests/test_usability.py`; no network, no embedding model)
- Unknown condition → friendly message, exit code 0, closest names listed.
- `conditions --like`, `--limit`, `--json` on a tiny fixture store.
- Zero-request check: with a fake session, `ingest` with an empty `areas` makes no HTTP request.
- `ingest --area X` with a fake session and temp config requests only X; `config.yaml` bytes are
  identical before and after (compare hashes); without the flag, requests match the config areas.
- Two `--area` flags request both areas.

## Done when
Baseline and final `pytest -q` green; saved `rank` output unchanged; `git diff --stat` shows only
allowed files; `PROGRESS.md` Phase 9 row appended.

## Report (3–6 lines)
What was built, test counts, confirm `--area` built and tested, anything cut and why.