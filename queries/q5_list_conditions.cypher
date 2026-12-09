// Purpose: List conditions in the store with trial counts, ordered by most trials first.
// Parameters: $like (string, empty string matches all), $limit (int)
// Returns: name, trials
// Relate features: graph pattern match, toLower/CONTAINS, count(DISTINCT), ORDER BY, LIMIT
MATCH (c:Condition)<-[:STUDIES]-(t:Trial)
WHERE $like = '' OR toLower(c.name) CONTAINS toLower($like)
RETURN c.name AS name, count(DISTINCT t) AS trials
ORDER BY trials DESC, name ASC
LIMIT $limit
