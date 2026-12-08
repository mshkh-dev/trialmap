# agy prompts — how to use

Run one prompt per agy session, in order. Paste the whole file as the prompt (or tell agy: "execute agy-prompts/0X-....md").

| File | Phase | Box | Gate |
|---|---|---|---|
| 00-setup-discovery.md | Setup, Relate verification, API sample | 1.5 h | relate runs; relate-notes.md written |
| 01-ingest.md | Counts, scope, cached download | 2.5 h | counts doc + scope decision |
| 02-normalize-eligibility.md | Normalize + inclusion/exclusion split | 2 h | parse coverage measured |
| 03-sites.md | Site resolution + 50-pair check | 3 h max | precision recorded |
| 04-embed-load.md | Embeddings, load, indexes, demo store | 3 h | G1 |
| 05-queries-tests.md | q1–q4 verified + pytest | 3 h | G2 |
| 06-mcp-agent.md | Read-only MCP + agent prompt + transcript | 2 h | G3 |
| 07-demo-surface.md | CLI table, optional map export | 2.5 h | clean-clone reproducible |
| 08-docs-submit.md | README, evaluation, video script, Devpost | 4 h | G4 |

## Tips for low credit use
- Start each session by telling agy: "Read only: instructions.md, PROGRESS.md, and the files this prompt names."
- Do not ask agy to explore the repo. Every prompt lists exact files.
- If a gate fails, stop and use the blueprint cut list rather than extending the time box.
- Commit at the end of each phase so a failed phase can be reverted cheaply.
