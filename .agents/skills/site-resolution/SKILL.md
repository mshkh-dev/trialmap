---
name: site-resolution
description: Use when merging raw facility rows into canonical Site nodes. Hard 3-hour time box; includes the precision check procedure.
---

# Site resolution (TIME BOX: 3 hours total, then stop)

## Input
Per trial location rows: `facility`, `city`, `state`, `country`, `geoPoint?`, `status`.

## Steps
1. **Normalize** name: lowercase, remove punctuation, collapse spaces, strip generic tokens (`department of`, `dept`, `division of`, `hospital`, `medical center`, `center`, `centre`, `university`, `clinic`, `institute`) into a separate token list. Keep the stripped name for display from the most frequent raw form.
2. **Candidate key:** `normalized_name | city | country`. Rows with identical key merge.
3. **Second pass merge:** two keys in the same city merge if they share ≥1 rare token (not in the 200 most common tokens across all facilities) AND, when both have coordinates, lie within 1 km.
4. **Do-not-merge guard:** if one name contains a marker the other lacks among {`children`, `pediatric`, `veterans`, `va `, `cancer center`, `women`} treat as distinct institutions even when co-located. Record the guard list in code comments.
5. Rows with no coordinates: still resolve by name+city; location = median of merged members that have coordinates, else null (and excluded from distance queries).
6. Output Site fields: `site_id` (stable hash of canonical key), `name`, `city`, `state`, `country`, `location`, `raw_names`, `merged_count`.

## Pre-check (before relying on coordinates)
Sample 200 location rows; count how many lack `geoPoint`. Record the number. Do not assert jitter/centroid behaviour without evidence; if you see many identical coordinates across different facilities, record that as an observation.

## Precision check
1. Sample 50 pairs: 25 that were merged, 25 near-misses that were not (same city, similar tokens).
2. Judge each pair yourself from the names/addresses; write `docs/site-merge-sample.csv` with columns `a,b,merged,judged_same,note`.
3. Compute precision (of merged pairs judged same) and, as information only, how many near-misses were judged same (missed merges).
4. Put the numbers and 3 failure examples in `docs/evaluation.md`. Stop. Do not tune further than one adjustment round.

## Tests (`tests/test_sites.py`)
Cases: identical names; "Mayo Clinic" vs "Mayo Clinic Rochester"; children's vs university hospital co-located (must stay distinct); missing coordinates; same name different cities (must stay distinct).
