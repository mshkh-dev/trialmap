// q3_exclusion_keyword — DRAFT
// Purpose: like q2, but keep only active trials whose EXCLUSION text mentions (or does not
//          mention) a term, using the full-text index instead of embeddings.
// Params:  $condition, $lat, $lon, $radius_km, $term (string), $mode ('mentions'|'not_mentions'),
//          $limit
// VERIFY:  full-text index DDL and query call (docs/relate-notes.md). The call below is a
//          placeholder name; replace with the verified form.
//
// Plan: (1) full-text query on Trial.exclusion_text -> candidate nct_ids,
//       (2) join with the q1/q2 candidate set (condition subtree + active + geo),
//       (3) for 'not_mentions' subtract the full-text hits from the geo/graph candidates.

MATCH (root:Condition {name: $condition})
MATCH (root)<-[:BROADER*0..]-(c:Condition)<-[:STUDIES]-(t:Trial)-[r:RUNS_AT]->(s:Site)
WHERE t.status IN ['RECRUITING','NOT_YET_RECRUITING','ACTIVE_NOT_RECRUITING']
  AND s.location IS NOT NULL
  AND point.distance(s.location, point({latitude: $lat, longitude: $lon})) <= $radius_km * 1000
// AND (full-text membership test on t.exclusion_text for $term)   <-- replace with verified form
RETURN DISTINCT t.nct_id AS nct_id, t.title AS title, s.name AS site,
       round(point.distance(s.location, point({latitude: $lat, longitude: $lon})) / 1000.0, 1) AS distance_km,
       'https://clinicaltrials.gov/study/' + t.nct_id AS link
ORDER BY distance_km ASC
LIMIT $limit;
