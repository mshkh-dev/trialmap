// q2_semantic_competing — DRAFT (the Relate SEARCH syntax is UNVERIFIED here)
// Purpose: active trials near a point, under a condition subtree, whose INCLUSION criteria
//          are semantically closest to a query phrase (competing for a similar population).
// Params:  $condition, $lat, $lon, $radius_km, $query_vec (list<float>, dim = config embedding_dim),
//          $k (int, vector top-K), $limit (int)
// Uses:    graph (BROADER*), geospatial distance, vector index with pre-filtering.
//
// TARGET SHAPE (single statement): pre-filter the vector search by the candidate set that
// satisfies condition + active status + geo, then rank by similarity.
// Replace the SEARCH block below with the exact verified form from docs/relate-notes.md.
//
// FALLBACK A (works with plain Cypher + any vector search form):
//   Step 1: candidate trial ids via graph + geo (this file's first MATCH).
//   Step 2: vector SEARCH over Trial.embedding restricted to those ids, top $k.
//   Step 3: join the two on nct_id and return components.
// FALLBACK B: vector top-N (N >> $k), then post-filter by geo/graph; document N.
// FALLBACK C: compute cosine in Python for the candidate set only; say so in README.

// --- Step 1: candidates (graph + geo) ---
MATCH (root:Condition {name: $condition})
MATCH (root)<-[:BROADER*0..]-(c:Condition)<-[:STUDIES]-(t:Trial)-[r:RUNS_AT]->(s:Site)
WHERE t.status IN ['RECRUITING','NOT_YET_RECRUITING','ACTIVE_NOT_RECRUITING']
  AND t.criteria_parsed = true
  AND s.location IS NOT NULL
  AND point.distance(s.location, point({latitude: $lat, longitude: $lon})) <= $radius_km * 1000
WITH DISTINCT t, s,
     point.distance(s.location, point({latitude: $lat, longitude: $lon})) / 1000.0 AS dist_km

// --- Step 2: vector similarity (REPLACE with verified SEARCH form) ---
// Example placeholder only — do not ship this line unverified:
// SEARCH t IN (VECTOR INDEX trial_inclusion_vec FOR $query_vec LIMIT $k) SCORE AS similarity

RETURN t.nct_id AS nct_id,
       t.title AS title,
       s.name AS site,
       round(dist_km, 1) AS distance_km,
       // similarity AS similarity,
       'https://clinicaltrials.gov/study/' + t.nct_id AS link
ORDER BY distance_km ASC
LIMIT $limit;
