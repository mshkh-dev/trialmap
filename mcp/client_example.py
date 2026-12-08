"""Plain-Python stdio MCP client example for TrialMap."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path


def main() -> None:
    proc = subprocess.Popen(
        [
            "relate",
            "serve",
            "--mcp",
            "stdio",
            "--database",
            "store/trialmap_demo.rl",
            "--read-only",
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    assert proc.stdin and proc.stdout

    def send(msg: dict) -> dict:
        proc.stdin.write(json.dumps(msg) + "\n")
        proc.stdin.flush()
        return json.loads(proc.stdout.readline())

    send(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "trialmap-client", "version": "0.1.0"},
            },
        }
    )
    proc.stdin.write(
        json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n"
    )
    proc.stdin.flush()

    tools = send({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
    print("Tools:", [t["name"] for t in tools["result"]["tools"]])

    schema = send(
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "get_schema", "arguments": {}},
        }
    )
    print("Schema snippet:", schema["result"]["content"][0]["text"][:200], "...\n")

    q1 = Path("queries/q1_site_evidence.cypher").read_text(encoding="utf-8")
    res = send(
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {
                "name": "read_cypher",
                "arguments": {
                    "statement": q1,
                    "parameters": {
                        "lat": 42.3601,
                        "lon": -71.0589,
                        "radius_km": 50.0,
                        "condition": "lung",
                        "limit": 5,
                    },
                },
            },
        }
    )
    print("Q1 result:")
    print(res["result"]["content"][0]["text"])
    proc.terminate()


if __name__ == "__main__":
    main()
