// Purpose: Profile of all trials at a single canonical site, grouped by status.
// Parameters: $site_id (string), $limit (int)
// Returns: site_name, city, country, status, trial_count, nct_ids
// Relate features: Unique index (Site.site_id), graph traversal (RUNS_AT)

MATCH (t:Trial)-[:RUNS_AT]->(s:Site {site_id: $site_id})
RETURN s.name AS site_name,
       s.city AS city,
       s.country AS country,
       t.status AS status,
       count(t) AS trial_count,
       collect(t.nct_id)[0..5] AS nct_ids
ORDER BY trial_count DESC
LIMIT $limit
