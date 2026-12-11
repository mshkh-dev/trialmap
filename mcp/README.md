# MCP setup (read-only)

Relate can serve a store over MCP. Per Neo4j's announcement, `relate serve --mcp stdio --database <store> --read-only` exposes `read_cypher` and `get_schema`, and write statements are refused in read-only mode. To see exactly what your installed version exposes, run `relate serve --help` and list the tools in your MCP client.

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
Paste or reference `mcp/AGENT_PROMPT.md` as the system or project instructions so the agent uses the tested templates and shows its Cypher. The agent passes the condition, place and radius directly as query parameters; no config file is involved. To discover condition names first, it can run `trialmap conditions` or the read-only query in `queries/q5_list_conditions.cypher`.

## Demo store coverage
The committed demo store is a lung-cancer slice of the northeastern US (latitude 40 to 43, longitude -75 to -70). Questions about other diseases or places return nothing until a store is built for them (see the main README, "Use another disease").

## Semantic phrases
For the vector step the agent can call `trialmap embed-text "<phrase>"` to get a vector (JSON) and pass it as `$query_vec`. The first call downloads the embedding model once.

## Notes
- Only one writer per store: never run `trialmap build` while a server has the store open.
- `--read-only=live` lets a second process follow a writer's WAL; not needed for the demo.