# Agent Transcript (MCP Run Checklist & Template)

## Manual Run Checklist (Claude Desktop / Cursor)
1. Copy `mcp/claude_desktop_config.json` (or `mcp/cursor_mcp.json`) and replace `/ABSOLUTE/PATH/TO/trialmap` with your repo path.
2. Paste `mcp/AGENT_PROMPT.md` as the system/session prompt.
3. Run the 3 coordinator questions below and paste the trimmed outputs into the placeholders.

## Question 1 (Graph + Geo, `q1_site_evidence.cypher`)
> "Which sites within 50 km of Boston (42.3601, -71.0589) have lung cancer trial experience?"

- **Cypher & params**: `<paste from agent>`
- **Top 5 sites**: `<paste from agent>`

## Question 2 (Semantic + Geo + Graph, `q2_semantic_competing.cypher`)
> "Find active competing NSCLC EGFR-mutation trials within 50 km of New York (40.7128, -74.0060)."

- **Cypher & params**: `<paste from agent>`
- **Top 5 sites**: `<paste from agent>`

## Question 3 (Semantic + Exclusion + Geo, `q3_exclusion_keyword.cypher`)
> "Find active competing NSCLC EGFR-mutation trials within 50 km of Houston (29.7604, -95.3698) excluding brain metastases."

- **Cypher & params**: `<paste from agent>`
- **Top 5 sites**: `<paste from agent>`
