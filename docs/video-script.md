# Demo video script (target 90 seconds; limit 2 minutes)

Record the screen with voice-over. Run commands from a clean terminal in the repo root with the venv active. Measured numbers only (see `docs/evaluation.md`).

**Before recording:**
- Run `trialmap demo` once so the embedding model is already downloaded (the first run downloads it).
- Confirm the Massachusetts General Hospital row in the Boston query shows 18 completed, 23 terminated or withdrawn and 26 active. If the numbers differ, say what your screen shows.
- Rehearse the MCP step; keep a recorded fallback clip.
- Large terminal font, no secrets visible, narrow the terminal so tables do not wrap badly.

| Time | On screen | Say |
|---|---|---|
| 0:00–0:10 | Title slide or README top | "Choosing trial sites usually means spreadsheets. TrialMap turns public ClinicalTrials.gov data into a Relate graph so you can rank sites by experience and competing load." |
| 0:10–0:25 | `ls -lh store/trialmap_demo.rl` then `trialmap conditions --like lung --limit 5` | "One Relate file, about 26 megabytes, committed in the repo: 899 lung-cancer trials and 674 sites in the northeastern US. Trials, conditions, sites, sponsors and how they connect." |
| 0:25–0:50 | `trialmap rank --condition "non-small cell lung" --city Boston --radius 50` | "One query walks the condition hierarchy, filters by distance, and returns experience and load per site. Mass General: 18 completed trials, 23 terminated or withdrawn, 26 active. Each row lists NCT IDs to check on the registry." |
| 0:50–1:10 | `trialmap rank --condition "non-small cell lung" --city Boston --like "EGFR mutant"` | "Describe the patient population and vector search over inclusion criteria, pre-filtered by geography and condition, finds competing active trials by meaning. This view counts only active competitors." |
| 1:10–1:30 | Claude Desktop or Cursor with the read-only MCP: ask the same question | "An agent uses Relate's read-only MCP server, runs the tested query, and shows the Cypher it used. Writes are refused." |
| 1:30–1:45 | README "Evaluation" and "Project status" | "Registry presence isn't performance. Site matching is conservative: 72 percent of sampled merges were correct, so one hospital can appear as several rows, and distances are city-level. This is triage, not medical advice." |
| 1:45–1:55 | Repo page with topic `relate` | "Pick another disease with `trialmap ingest --area`, or run `trialmap demo` and get a first result in minutes. Built on Relate by Neo4j." |

Checklist: demo store opens read-only; `trialmap demo` runs after the one-time model download; the MCP client is configured with an absolute path; terminal font large; no secrets visible.