// q4_site_profile — DRAFT
// Purpose: explain view for one site: its trials by status, with sponsors, plus merge info.
// Params:  $site_id, $limit
MATCH (s:Site {site_id: $site_id})<-[r:RUNS_AT]-(t:Trial)
OPTIONAL MATCH (t)-[:SPONSORED_BY]->(sp:Sponsor)
RETURN s.name AS site,
       s.raw_names AS raw_names,
       s.merged_count AS merged_count,
       t.nct_id AS nct_id,
       t.title AS title,
       t.status AS trial_status,
       r.site_status AS site_status,
       t.phases AS phases,
       t.completion_date AS completion_date,
       t.why_stopped AS why_stopped,
       sp.name AS sponsor,
       'https://clinicaltrials.gov/study/' + t.nct_id AS link
ORDER BY t.status, t.completion_date DESC
LIMIT $limit;
