# Relate Notes & Verified Syntax

Verified against `relate` v1.5.0 and `relate-db` 1.5.0 (`:memory:` experiments).

## Capabilities (`CALL dbms.listCapabilities()`)
- `cypher.version`: `"25"`
- `fulltext.index`: `true`
- `vector.index`: `true`
- `pattern.engine`: `"auto"`

## Verified Cypher Forms

### 1. Vector Index & Search
- **Goal**: Create a 384-dim vector index and query nearest neighbors.
- **Working Cypher**:
  ```cypher
  CREATE VECTOR INDEX trial_emb FOR (n:Trial) ON (n.emb)
  OPTIONS {indexConfig: {`vector.dimensions`: 384, `vector.similarity_function`: 'cosine'}}
  ```
  ```cypher
  CALL db.index.vector.queryNodes('trial_emb', 2, $q) YIELD node, score
  RETURN node.id, score
  ```
- **Error notes**: `SEARCH` clause variants (`MATCH (n:Trial) SEARCH n IN ...`, `SEARCH (n:Trial) ...`, `MATCH (n:Trial) SEARCH VECTOR IN ...`) failed with syntax errors (`expected VECTOR` / `expected LeftParen`). `CALL db.index.vector.queryNodes(...)` is the working form.

### 2. Point Index & Distance
- **Goal**: Create a point index and filter by distance in meters.
- **Working Cypher**:
  ```cypher
  CREATE POINT INDEX site_loc FOR (s:Site) ON (s.loc)
  ```
  ```cypher
  MATCH (s:Site)
  WHERE point.distance(s.loc, point({latitude: 42.3601, longitude: -71.0589})) < 50000
  RETURN s.id, point.distance(s.loc, point({latitude: 42.3601, longitude: -71.0589})) AS dist
  ```

### 3. Combined Geo + Vector Query
- **Goal**: Filter by geo distance and rank/match by vector similarity.
- **Working Cypher**:
  ```cypher
  MATCH (n:Trial)-[:AT_SITE]->(s:Site)
  WHERE point.distance(s.loc, point({latitude: 42.3601, longitude: -71.0589})) < 50000
  CALL db.index.vector.queryNodes('trial_emb', 2, $q) YIELD node, score
  WHERE node = n
  RETURN n.id, score
  ```

### 4. Full-Text Index & Query
- **Goal**: Create a full-text index on a string property and run a keyword query.
- **Working Cypher**:
  ```cypher
  CREATE FULLTEXT INDEX trial_ft FOR (n:Trial) ON EACH [n.text]
  ```
  ```cypher
  CALL db.index.fulltext.queryNodes('trial_ft', 'lung') YIELD node, score
  RETURN node.id, score
  ```

### 5. List-Valued Parameters
- **Goal**: Pass a Python `list[float]` parameter and read it back.
- **Working Cypher**: `RETURN $vec AS v` with `{"vec": [0.1, 0.2, 0.3]}` returns `[{'v': [0.1, 0.2, 0.3]}]`.

## API field paths
Verified against `data/samples/study_sample.json` (1 recruiting lung-cancer study, 124 unique paths):
- All expected paths in `instructions.md` were found **except**:
  - `protocolSection.statusModule.whyStopped`: missing on a `RECRUITING` study (only present on stopped studies).
  - `protocolSection.armsInterventionsModule.interventions[]`: missing on this sample study (e.g., observational/no-intervention study).
- **MeSH ancestors**: `derivedSection.conditionBrowseModule` contains keys `['meshes', 'ancestors']` — **Yes**, ancestor terms are included.

## MCP Server (`relate serve --mcp stdio --read-only`)
- **Tools exposed**: `['read_cypher', 'get_schema']`
- **`read_cypher` arguments**: `statement` (string), `parameters` (optional object)
- **Write refusal**: Sending `CREATE (:Test {x: 1})` via `read_cypher` returns `isError: true` with text `"Only MATCH queries are allowed for read-query"`.
