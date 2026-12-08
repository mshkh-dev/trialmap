# Limitations

## Eligibility parsing
- Trials without recognizable inclusion/exclusion headers (`parse_case == "none"`, 7.1% of trials) or with only exclusion headers (`excl_only`, 1.3%) are not embedded (`criteria_parsed = false`); their full text is kept in `raw_text` and not used for vector search.

## Site matching
- Heuristic normalization + rare-token (outside top 200) + 1 km merge achieved **72.0% precision** (18/25) with **5/25 missed merges** on a 50-pair sample (`docs/site-merge-sample.csv`).
- **Known failure modes**:
  - City-name rare tokens (e.g., `cleveland`) can merge distinct co-located institutions (`Cleveland Clinic` vs `University Hospital Cleveland Medical Center`).
  - Site IDs/suffixes (e.g., `/ID# 221399`, `( Site 1106)`) and city-centroid coordinates (up to 550 facilities sharing one coordinate) can cause both false merges and missed merges.
