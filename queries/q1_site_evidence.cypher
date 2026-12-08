// Purpose: Sites within $radius_km of ($lat, $lon) with trial component counts for a condition subtree.
// Parameters: $lat (float), $lon (float), $radius_km (float), $condition (string), $limit (int)
// Returns: site_id, site_name, city, country, distance_km, completed_since_2021, terminated_or_withdrawn, active_competing, nct_ids
// Relate features: Point index (site_loc, point.distance), graph traversal (RUNS_AT, STUDIES, BROADER*0..2)

MATCH (s:Site)
WHERE s.location IS NOT NULL
  AND point.distance(s.location, point({latitude: $lat, longitude: $lon})) <= $radius_km * 1000.0
WITH s, point.distance(s.location, point({latitude: $lat, longitude: $lon})) / 1000.0 AS distance_km
MATCH (t:Trial)-[:RUNS_AT]->(s)
MATCH (t)-[:STUDIES]->(c:Condition)-[:BROADER*0..2]->(root:Condition)
WHERE toLower(root.name) CONTAINS toLower($condition)
WITH DISTINCT s, distance_km, t
RETURN s.site_id AS site_id,
       s.name AS site_name,
       s.city AS city,
       s.country AS country,
       round(distance_km * 100.0) / 100.0 AS distance_km,
       sum(CASE WHEN t.status = 'COMPLETED' THEN 1 ELSE 0 END) AS completed_since_2021,
       sum(CASE WHEN t.status IN ['TERMINATED', 'WITHDRAWN'] THEN 1 ELSE 0 END) AS terminated_or_withdrawn,
       sum(CASE WHEN t.status IN ['RECRUITING', 'NOT_YET_RECRUITING', 'ACTIVE_NOT_RECRUITING'] THEN 1 ELSE 0 END) AS active_competing,
       collect(t.nct_id)[0..5] AS nct_ids
ORDER BY completed_since_2021 DESC, active_competing DESC, distance_km ASC
LIMIT $limit
