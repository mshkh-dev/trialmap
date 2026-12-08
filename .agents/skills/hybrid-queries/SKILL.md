---
name: hybrid-queries
description: Use when writing, testing, or running TrialMap's Cypher templates (graph + geo + vector) or when an agent must answer coordinator questions through the read-only MCP.
---

# Hybrid query templates

## Principles
- Output components, not one score: `completed_since_2021`, `terminated_or_withdrawn`, `active_competing`, `distance_km`, plus `nct_links`.
- Condition filter means "this condition or any descendant" via the `BROADER` hierarchy (if available; otherwise name match and say so).
- Every query has a `LIMIT` and parameters (`$lat`, `$lon`, `$radius_km`, `$condition`, `$query_vec`, `$k`).
- The final Cypher and bound parameters must be shown to the user.

## Templates (in `queries/`)
- `q1_site_evidence.cypher` — graph + geo.
- `q2_semantic_competing.cypher` — graph + geo + vector (pre-filtered).
- `q3_exclusion_keyword.cypher` — q2 + full-text exclusion filter.
- `q4_site_profile.cypher` — one site's trials by status.

The shipped templates are **drafts**. In Phase 5 rewrite each against verified syntax from `docs/relate-notes.md`, run it on the demo store, and add a test that asserts shape (columns) and plausibility (non-empty for a known area; distances ≤ radius).

## Fallback order if vector + geo cannot combine in one statement
1. Candidate set via graph + geo, then vector `SEARCH` filtered to the candidate ids.
2. Vector top-N, then post-filter by geo/graph, with N large enough to avoid starving (document N).
3. Compute cosine in Python for the candidate set only; state this in README.
Tell the user which fallback was used.

## Agent workflow (MCP)
1. Call `get_schema` once.
2. Pick the template matching the question; extract parameters (condition, point, radius, optional phrase for semantic match).
3. For semantic text, call the CLI helper `trialmap embed-text "<phrase>"` to obtain the vector, or use the template mode that accepts text (if implemented), and pass it as `$query_vec`.
4. Run via `read_cypher`; present components table; list NCT links; state limits (registry ≠ performance; not medical advice).
5. Never write to the store; never guess results.

## Tests
`tests/test_queries.py` runs each template against `store/trialmap_demo.rl` opened read-only: expects rows, correct columns, `distance_km <= radius`, and every row has at least one NCT id.
