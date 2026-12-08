// q1_site_evidence — DRAFT (rewrite against verified syntax in Phase 5)
// Purpose: sites near a point with experience-on-record and competing-load components
//          for a condition and all its descendants.
// Params:  $condition (string), $lat, $lon (float), $radius_km (float), $limit (int)
// Uses:    graph traversal (BROADER*), geospatial distance, aggregation. No vector.
// Dates:   trials store completion_date as ISO 'YYYY-MM-DD' strings (partial dates
//          normalised to the first of the month in normalize.py).
// VERIFY:  point({latitude:..., longitude:...}) and point.distance(...) forms and
//          whether a point index accelerates the WHERE below (see docs/relate-notes.md).

MATCH (root:Condition {name: $condition})
MATCH (root)<-[:BROADER*0..]-(c:Condition)<-[:STUDIES]-(t:Trial)-[r:RUNS_AT]->(s:Site)
WHERE s.location IS NOT NULL
  AND point.distance(s.location, point({latitude: $lat, longitude: $lon})) <= $radius_km * 1000
WITH s, t, r,
     point.distance(s.location, point({latitude: $lat, longitude: $lon})) / 1000.0 AS dist_km
RETURN s.site_id AS site_id,
       s.name AS site,
       s.city AS city,
       s.country AS country,
       round(dist_km, 1) AS distance_km,
       count(DISTINCT CASE WHEN t.status = 'COMPLETED' AND t.completion_date >= '2021-01-01' THEN t END) AS completed_since_2021,
       count(DISTINCT CASE WHEN t.status IN ['TERMINATED','WITHDRAWN'] THEN t END) AS terminated_or_withdrawn,
       count(DISTINCT CASE WHEN t.status IN ['RECRUITING','NOT_YET_RECRUITING','ACTIVE_NOT_RECRUITING'] THEN t END) AS active_competing,
       collect(DISTINCT t.nct_id)[0..5] AS sample_ncts,
       s.merged_count AS merged_count
ORDER BY completed_since_2021 DESC, active_competing ASC, distance_km ASC
LIMIT $limit;
