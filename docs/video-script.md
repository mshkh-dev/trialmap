# Demo video script (target 90 seconds; limit 2 minutes)

Record the screen with voice-over. Run commands from a clean terminal in the repo root. Measured numbers only; fill the brackets from docs/evaluation.md.

| Time | On screen | Say |
|---|---|---|
| 0:00–0:10 | Title slide or README top | "Choosing trial sites usually means spreadsheets. TrialMap turns public ClinicalTrials.gov data into a Relate graph so you can rank sites by experience and competing load." |
| 0:10–0:25 | `relate -d store/trialmap_demo.rl --read-only "MATCH (n) RETURN labels(n)[0] AS label, count(*) AS n"` (adapt to verified flags) | "One Relate file, [X] MB, committed in the repo. Trials, conditions, sites, sponsors and how they connect." |
| 0:25–0:50 | `trialmap rank --show-cypher ...` for the NSCLC / Boston question | "One query walks the condition hierarchy, filters by distance, and returns experience and competing-load components per site, with links to the registry." |
| 0:50–1:10 | `trialmap rank --like "..."` (q2) | "Add a description of the patient population: vector search over inclusion criteria, pre-filtered by geography and condition, finds competing trials by meaning." |
| 1:10–1:30 | Claude Desktop/Cursor with the read-only MCP: ask the same question | "An agent uses Relate's read-only MCP server, runs the tested query, and shows the Cypher it used. Writes are refused." |
| 1:30–1:45 | README "Limitations" + evaluation numbers | "Registry presence isn't performance; site matching precision was [X] on a 50-pair sample. This is triage, not medical advice." |
| 1:45–1:55 | Repo page with topic `relate` | "Clone it, run `trialmap demo`, and you get a first result in minutes. Built on Relate by Neo4j." |

Checklist before recording: demo store opens read-only; `trialmap demo` runs offline; the MCP client is configured with an absolute path; terminal font large; no secrets visible.
