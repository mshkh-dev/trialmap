# Phase 7 — Demo surface (box: 2.5 h)

Read only: `instructions.md`, `blueprint.md` sections 11–12 (cut list), `src/trialmap/cli.py`, `docs/video-script.md`, `PROGRESS.md`.

## Tasks
1. Polish the CLI demo: `trialmap rank --show-cypher` prints the Cypher and parameters, then the table. Add `trialmap site <site_id>` using q4 for the explain view (trials by status, merged raw names, `merged_count`).
2. `trialmap demo` runs the three canonical coordinator questions in sequence with readable headings (no network, read-only demo store). This is the command used in the video.
3. OPTIONAL (apply the cut list first if behind schedule): `trialmap export --format geojson` writes a small result file, and `demo/map.html` is a single static page (Leaflet via CDN) that loads that file and plots sites sized by `active_competing`, colored by `completed_since_2021`. No build step, no framework.
4. Create a clean-clone check script `scripts/clean_clone_check.sh`: clones the repo to a temp dir, creates a venv, installs, runs `trialmap demo`, prints elapsed time. Run it and record the time in `PROGRESS.md`.
5. Make sure `trialmap --help` and every command's `--help` are accurate.

## Done when
- `trialmap demo` works from a clean clone without network; timing recorded; map page works if built; `PROGRESS.md` updated; commit.

## Report
Elapsed clean-clone time, which optional items were built or cut.
