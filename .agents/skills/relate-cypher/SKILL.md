---
name: relate-cypher
description: Use when writing, testing, or debugging anything that talks to Relate (store creation, indexes, Cypher, Python API, MCP). Enforces verify-before-assume for syntax.
---

# Working with Relate in TrialMap

## Verified facts
- Embedded in-memory Rust property-graph engine; store is a `.rl` file, a directory, a markdown folder, or `:memory:`.
- Cypher 25 dialect. Vector indexes (`CREATE VECTOR INDEX`) with the `SEARCH` clause (pre-filtering supported), hybrid vector + full-text, geospatial points with R-tree point indexes.
- Working set must fit in RAM. One graph per store. **One writer per process.**
- Python: `pip install relate-db`; `import relate; db = relate.connect(path)`; `db.execute(cypher, params)` iterates rows; `execute_arrow()` returns Arrow IPC bytes.
- CLI: `relate "<cypher>"`, `relate -d ./store.rl "<cypher>"`, `relate --json`, `relate --mode table`, `relate query -d <store>` (shell), `relate clone src dst`.
- Safety flags: `--read-only`, `--read-only=live`; caps: `--logical-graph-size-limit`, `--expression-memory-limit`, `--max-traversal-depth`.
- MCP: `relate serve --mcp stdio --database <store> --read-only` exposes `read_cypher`, `get_schema`.
- Introspection: `CALL dbms.listCapabilities()`; `EXPLAIN` / `PROFILE`.

## Unverified — test before use, record in docs/relate-notes.md
- Exact `CREATE VECTOR INDEX` options (dimension, similarity function).
- Exact `SEARCH` clause syntax and how a WHERE/geo predicate combines with it.
- Point creation (`point({latitude:..., longitude:...})`) and point-index DDL; `point.distance` usage.
- Full-text index DDL and query call.
- Whether `db.index.vector.queryNodes` exists (do not assume).
- List-valued and vector-valued parameter passing from Python.
- Bulk-load batching sizes.

## Procedure
1. Run `relate skill list` / read the installed relate skill file once; read https://relatedb.ai/docs pages for vector, spatial, full-text only as needed.
2. For each unverified item: write the smallest `:memory:` experiment (3–5 lines), run it, paste the working form and any error text into `docs/relate-notes.md` under a dated heading.
3. Only then use that form in `src/` and `queries/`.
4. Errors from Relate are designed to explain the fix. Read them fully before retrying.
5. Bulk load with `UNWIND $rows AS row MERGE ...` in batches (start with 500 rows, tune from measurement).
6. Never open the same store for write in two processes. Build first, then serve read-only.

## Output hygiene
Use `--json` or Python rows; never dump large result sets to the terminal. Add `LIMIT` to every exploratory query.
