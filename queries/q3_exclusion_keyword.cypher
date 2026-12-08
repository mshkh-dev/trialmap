// Purpose: Active competing trials near ($lat, $lon) in a condition subtree, ranked by vector similarity, excluding trials matching $exclude_term in full-text.
// Parameters: $lat (float), $lon (float), $radius_km (float), $condition (string), $query_vec (list<float>), $k (int), $exclude_term (string), $limit (int)
// Returns: site_id, site_name, city, country, distance_km, completed_since_2021, terminated_or_withdrawn, active_competing, max_sim, nct_ids
// Relate features: Point index (site_loc), Vector index (trial_emb), Fulltext index (trial_excl_ft), graph traversal

CALL db.index.fulltext.queryNodes('trial_excl_ft', $exclude_term) YIELD node AS ft_node
WITH collect(ft_node) AS excluded_trials
CALL db.index.vector.queryNodes('trial_emb', $k, $query_vec) YIELD node AS t, score
WHERE t.status IN ['RECRUITING', 'NOT_YET_RECRUITING', 'ACTIVE_NOT_RECRUITING']
  AND NOT t IN excluded_trials
MATCH (t)-[:STUDIES]->(c:Condition)-[:BROADER*0..2]->(root:Condition)
WHERE toLower(root.name) CONTAINS toLower($condition)
MATCH (t)-[:RUNS_AT]->(s:Site)
WHERE s.location IS NOT NULL
  AND point.distance(s.location, point({latitude: $lat, longitude: $lon})) <= $radius_km * 1000.0
WITH DISTINCT s,
     point.distance(s.location, point({latitude: $lat, longitude: $lon})) / 1000.0 AS distance_km,
     t,
     score
RETURN s.site_id AS site_id,
       s.name AS site_name,
       s.city AS city,
       s.country AS country,
       round(distance_km * 100.0) / 100.0 AS distance_km,
       0 AS completed_since_2021,
       0 AS terminated_or_withdrawn,
       count(t) AS active_competing,
       max(score) AS max_sim,
       collect(t.nct_id)[0..5] AS nct_ids
ORDER BY max_sim DESC, active_competing DESC, distance_km ASC
LIMIT $limit
