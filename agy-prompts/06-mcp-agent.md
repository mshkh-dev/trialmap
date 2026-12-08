# Phase 6 — Read-only MCP and agent flow (box: 2 h) — GATE G3

Read only: `instructions.md`, `blueprint.md` section 11, `.agents/skills/hybrid-queries/SKILL.md` (Agent workflow), `mcp/README.md`, `mcp/AGENT_PROMPT.md`, `PROGRESS.md`.

## Tasks
1. Start the server on the finished demo store: `relate serve --mcp stdio --database store/trialmap_demo.rl --read-only`. Confirm the tools exposed (expected `read_cypher`, `get_schema`; record what you actually see in `docs/relate-notes.md`).
2. Verify read-only enforcement: send a write statement through `read_cypher`; record the error text.
3. Finalize `mcp/` configs: Claude Desktop JSON, Cursor JSON, and a plain-Python stdio client example (`mcp/client_example.py`) that lists tools, calls `get_schema`, then runs q1 with parameters and prints the result table.
4. Finalize `mcp/AGENT_PROMPT.md` so an agent: calls `get_schema` once; chooses a template from `queries/`; shows the Cypher + parameters; returns a components table with NCT links; adds the registry-triage disclaimer; never writes; admits when the store lacks the area.
5. Run the three coordinator questions from Phase 5 through an MCP-capable agent (the user will do the Claude Desktop/Cursor run; you prepare the script and a checklist). Save a trimmed transcript template at `docs/agent-transcript.md` with placeholders where the user's run output goes. Do not fabricate a transcript.

## Done when (G3)
- Server runs read-only; write attempt refused (error recorded); client example works end to end on q1; configs and prompt final; `PROGRESS.md` updated; commit.

## Report
Tools observed, write-refusal text, whether q2 can be called with a text phrase (via embed-text) in the agent flow, anything the user must do manually.
