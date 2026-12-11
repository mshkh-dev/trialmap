# Phase 11 — Every knob is a flag; no lung/Boston defaults; optional default_seek.yaml (box: 3 h)

Read only: `instructions.md`, `PROGRESS.md`, `src/trialmap/cli.py`, `docs/relate-notes.md`,
`mcp/AGENT_PROMPT.md`, `README.md` (headings only). No repo-wide greps.

## Goal
A researcher changes what they ask with command-line flags (or MCP tool arguments). They edit no
file. `config.yaml` is only for what `ingest` downloads. default_seek.yaml is optional.

## Safety rules
1. New branch `phase-11-query-flags` from the branch with Phase 10 merged. Clean working tree.
2. Baseline: `pytest -q`, save counts. Save current `trialmap demo` data rows to a scratch file.
3. Do not modify: `sites.py`, `eligibility.py`, `normalize.py`, `embed.py`, `queries/q1`–`q5`,
   `.agents/skills/*`. Query templates stay as they are; only the CLI/display layer changes.
4. Allowed to edit: `cli.py`; new `src/trialmap/__main__.py`, `src/trialmap/seek.py`,
   `default_seek.yaml`, `tests/test_query_flags.py`; `README.md` (insert/replace the run section only);
   `Makefile`; `mcp/AGENT_PROMPT.md` (append); `docs/limitations.md` (append); `PROGRESS.md` (append).
5. One commit per task. Do not push. At the end `pytest -q` green and `git diff --stat` shows only
   allowed files.

## Task A — Run ergonomics
- Add `src/trialmap/__main__.py` so `python -m trialmap ...` works.
- README setup: venv creation and activation (bash/zsh and fish), then: "If you did not activate the
  venv, use `python -m trialmap ...` or `.venv/bin/trialmap ...`".
- Makefile targets call `python -m trialmap`. Test: `python -m trialmap --help` exits 0.

## Task B — All query knobs are flags
- Audit `cli.py` for hardcoded literals (lung, NSCLC, Boston, 42.36, -71.05, radius 50) in option
  defaults or demo code. Report what you found.
- `rank`: flags `--condition` (required), `--lat/--lon` OR `--city` (one of the two is required),
  `--radius` (default 50, km), `--like TEXT`, `--exclude TEXT`, `--limit`, `--store`.
  No condition or location default. Missing required flags → clear usage error, exit code 2.
- `--city NAME`: resolve to coordinates from the store itself (read-only; mean location of Sites with
  that city, case-insensitive). If several distinct places match, list them and exit 2. If Site nodes
  have no city field, skip `--city`, say so in the report, and do not invent a geocoder.
- Keep old flag names working as aliases where they already exist.
- Tests: missing flags → exit 2; `--city` resolves on a fixture store; a non-lung fixture condition
  works end to end; old flag names still work.

## Task C — `demo` and the optional default_seek.yaml
- `trialmap demo` with flags (`--condition`, `--city` or `--lat/--lon`, `--radius`, `--like`,
  `--exclude`) runs the three standard views for that input. No file needed.
- With no flags, it plays `default_seek.yaml` (repo root). The file is optional: if absent, print how to
  run with flags. Also `--seek-file PATH`, `--only ID`, `--list`.
- Schema (comment at the top of the file: "Optional. Default saved queries for `trialmap demo`.
  Not needed to run any query."):
```yaml
# Copy this block to add your own example:
# - id: my-example
#   title: "Short title"
#   template: q1            # q1 | q2 | q3
#   params: {condition: "...", city: "...", radius_km: 50, like: "...", exclude: "..."}
defaults: {radius_km: 50, limit: 5}
seeks:
  - {id: boston-nsclc, title: "Site evidence: NSCLC near Boston", template: q1,
     params: {condition: "non-small cell lung", city: "Boston"}}
```
- The first entries reproduce today's demo scenarios (same params). If a second disease exists in the
  demo store, add one example for it; otherwise do not invent one.
- Validation: unknown template or missing param → clear error listing valid keys; exit 2.
- Tests: default `demo` rows equal the baseline snapshot; `--only`, `--list`; flags-only demo;
  custom temp seek file; bad YAML error.

## Task D — Display-layer fixes (no Cypher, no store changes)
1. Table title per template: q1 "Site evidence"; q2 "Competing active trials by site (similar to:
   <phrase>)"; q3 "... excluding '<term>'".
2. Placeholder site names (case-insensitive `research site|investigational site|clinical trial
   site|study site|^site \d+`): append ` ⚠` and footer "⚠ placeholder name; may combine several real
   sites". Do not hide rows.
3. `--sort experience|load|distance`: fetch up to 200 rows, sort in Python, slice to `--limit`.
   Default `experience` = completed desc, then active asc, then distance asc. Show sort in footer.
4. Set `HF_HUB_DISABLE_PROGRESS_BARS=1` and `TRANSFORMERS_VERBOSITY=error` before imports.

## Task E — MCP and honest docs
- Append to `mcp/AGENT_PROMPT.md`: "Pass the condition, place and radius directly in the query
  parameters. No config file is involved. Discover condition names first with `trialmap conditions`."
- Offline claim: run `trialmap demo` with `HF_HOME` set to an empty scratch dir and
  `HF_HUB_OFFLINE=1`. If it fails, edit the README to say the first run downloads the embedding model
  once (measure the size) and remove any "no network needed" claim.
- Run `bash scripts/clean_clone_check.sh <repo path>`; record the time in `PROGRESS.md`.
- README: replace the run section with a "Ask your own question" example using flags only.

## Done when
Baseline and final `pytest -q` green; snapshot test passes; `git diff --stat` shows only allowed
files; `PROGRESS.md` Phase 11 row appended.

## Report (3–6 lines)
Audit findings, whether `--city` was built, test counts, clean-clone time, what you cut.