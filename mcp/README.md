# MCP setup (read-only)

Relate can serve a store over MCP. Verified from Neo4j's post: `relate serve --mcp stdio --database <store> --read-only` exposes `read_cypher` and `get_schema`, and write statements are refused in read-only mode. Phase 6 records what the installed version actually exposes.

## Claude Desktop (`claude_desktop_config.json`)

```json
{
  "mcpServers": {
    "trialmap": {
      "command": "relate",
      "args": ["serve", "--mcp", "stdio", "--database", "/ABSOLUTE/PATH/TO/trialmap/store/trialmap_demo.rl", "--read-only"]
    }
  }
}
```

## Cursor (`~/.cursor/mcp.json`)

```json
{
  "mcpServers": {
    "trialmap": {
      "command": "relate",
      "args": ["serve", "--mcp", "stdio", "--database", "/ABSOLUTE/PATH/TO/trialmap/store/trialmap_demo.rl", "--read-only"]
    }
  }
}
```

Use an absolute path. Restart the client after editing.

## Agent prompt
Paste or reference `mcp/AGENT_PROMPT.md` as the system/project instructions so the agent uses the tested templates and shows its Cypher.

## Semantic phrases
For the vector step the agent can call `trialmap embed-text "<phrase>"` to get a vector (JSON) and pass it as `$query_vec`.

## Notes
- Only one writer per store: never run the build while a server has the store open.
- `--read-only=live` lets a second process follow a writer's WAL; not needed for the demo.
