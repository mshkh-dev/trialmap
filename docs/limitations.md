# Limitations

## Registry ≠ performance & medical disclaimer
- **Registry triage only — not medical advice.** Every result links to ClinicalTrials.gov for primary verification.
- **Registry presence is not proof of site performance.** A site listed on a completed or active trial may have enrolled zero patients, or may have been added/withdrawn without reflecting actual operational capacity.
- **No outcomes or enrollment-per-site data.** ClinicalTrials.gov v2 reports trial-wide enrollment, not per-site enrollment, screen-failure rates, or startup timelines.

## Scope
- **Configured therapeutic area:** The current build is scoped to `lung cancer` (8,322 trials in the full store; 900 trials in `store/trialmap_demo.rl`), with `COMPLETED` trials filtered to completion date `>= 2021-01-01`.

## Eligibility parsing
- **Coverage:** **91.6%** (7,624 / 8,322) of trials had recognizable inclusion headers (`both` 88.5%, `incl_only` 3.1%) and are embedded.
- Trials without recognizable inclusion/exclusion headers (`parse_case == "none"`, 7.1%) or with only exclusion headers (`excl_only`, 1.3%) are not embedded (`criteria_parsed = false`); their full text is kept in `raw_text` and not used for vector search.

## Site matching & geo coverage
- **Coordinates:** In a 200-row sample, **0.5%** (1/200) were missing `geoPoint`. Across the dataset, **3,385** unique `(lat, lon)` pairs have >1 distinct facility name (up to **550** facilities sharing a single city-centroid coordinate).
- **Site resolution:** Heuristic normalization + rare-token (outside top 200) + 1 km merge achieved **72.0% precision** (18/25) with **5/25 missed merges** on a 50-pair sample (`docs/site-merge-sample.csv`).
- **Known failure modes:**
  - City-name rare tokens (e.g., `cleveland`) can merge distinct co-located institutions (`Cleveland Clinic` vs `University Hospital Cleveland Medical Center`).
  - Site IDs/suffixes (e.g., `/ID# 221399`, `( Site 1106)`) and city-centroid coordinates can cause both false merges and missed merges.
  - **City-level coordinates**: Distances are as recorded in the registry and may be city-level rather than street-address-level. In the Phase 10 diagnosis, all 22 Boston sites in the demo store shared 1 distinct coordinate (`42.35843, -71.05977`), and 4 sampled New York hospitals shared 1 coordinate (`40.71427, -74.00597`).
  - **Placeholder site names**: Generic facility names matching `research site|investigational site|clinical trial site|study site|^site \d+` appear frequently in registry rows (1,927 sites in the pre-fix demo store, 5,260 sites in the full store, with `merged_count` values from 1 to 15+).
- **First-run model download:** `q2` and `q3` embed the query phrase locally using `BAAI/bge-small-en-v1.5`, which is downloaded from Hugging Face on first run (not offline-capable until cached).
