# Evaluation

## Eligibility parsing

Measured on 8,322 unique trials in `data/processed/trials.jsonl`:

| `parse_case` | Count | Percentage | Embedded? |
|---|---:|---:|---|
| `both` | 7,369 | 88.5% | Yes |
| `incl_only` | 255 | 3.1% | Yes |
| `excl_only` | 107 | 1.3% | No |
| `none` | 591 | 7.1% | No |
| **Total** | **8,322** | **100.0%** | **7,624 (91.6%)** |

- **Inclusion text length** (for embedded trials): median **839** characters, 95th percentile **4,407** characters.
- **Spot-check notes**: Missed variants observed in `none` included `Inclusion:` (without `Criteria`), `Inclusion Criteria:Patients...` (no newline after colon), and `DISEASE CHARACTERISTICS:` (older NCI-style). Added optional `criteria` to `_INCL_RE`/`_EXCL_RE` in one improvement round.

## Coordinates

- Pre-check on 200 sampled raw location rows: **1/200 (0.5%)** missing `geoPoint`.
- Shared coordinates: **3,385** unique `(lat, lon)` pairs have >1 distinct facility name (max **550** facilities at one coordinate, e.g. city centroids).
- Demo store check (Phase 10): all **22** Boston sites in the demo store share **one** coordinate (42.35843, -71.05977). Distance therefore cannot separate sites within a city.

## Site resolution

- **Counts**: 156,848 raw location rows → **24,837** canonical sites, **140,177** trial-site links.
- **50-pair precision check** (`docs/site-merge-sample.csv`): 25 pairs the algorithm merged and 25 near-misses it did not merge.
  - **Precision of merges**: **18/25 (72.0%)**
  - **Missed merges** (near-misses judged to be the same site): **5/25**
- **Placeholder-named sites** (names matching `research site`, `investigational site`, `clinical trial site`, `study site` or `site <n>`): **1,927** in the demo store (before the Phase 10 rebuild) and **5,260** in the full store.
- **3 failure examples**:
  1. *False positive*: `Cleveland Clinic` merged with `University Hospital Cleveland Medical Center` (Cleveland) — shared rare token `cleveland` within 1 km.
  2. *False positive*: `Unity Hospital` merged with `Virginia Piper Cancer Institute Mercy Hospital-Unity Campus` (Fridley) — shared rare token `unity` within 1 km.
  3. *False negative (missed merge)*: `Washington University-School of Medicine /ID# 221399` vs `Washington University` (St Louis) — `university` stripped as generic, and `id`/`221399` differed or coords > 1 km.

## Store

- **Full store** (`store/trialmap_full.rl`, gitignored): **172.25 MB**, built in **198.3 s** (8,322 `Trial`, 24,837 `Site`, 140,177 `RUNS_AT` links).
  - Trials by status: RECRUITING 2,329; NOT_YET_RECRUITING 811; ACTIVE_NOT_RECRUITING 1,037; COMPLETED 2,089 (completion dates 2021-01 to 2026-11-10; COMPLETED is filtered to completion date ≥ 2021-01-01); TERMINATED 1,587; WITHDRAWN 469.
- **Demo store** (`store/trialmap_demo.rl`, committed), rebuilt in Phase 10: about **26 MB** (26.03 MB; limit 45 MB), **899 trials** and **674 sites**, containing all six statuses. Built from trials with at least one site inside `demo_region` (latitude 40.0 to 43.0, longitude -75.0 to -70.0), keeping only sites inside that box, with proportional per-status sampling (seed 42) to fit the size limit. Single self-contained `.rl` file (no sidecars required).
  - Why it was rebuilt: the earlier demo store (37.12 MB, 900 trials) contained only `ACTIVE_NOT_RECRUITING` trials (COMPLETED, TERMINATED and WITHDRAWN were all 0), so the completed and terminated columns read zero. After the rebuild, `q1` for Boston returns non-zero counts (for example Massachusetts General Hospital: 18 completed, 23 terminated or withdrawn, 26 active).
  - Counts of conditions, interventions, sponsors and `RUNS_AT` links for the rebuilt store were not re-measured.

## Latency

Not re-measured after the Phase 10 rebuild. The figures below were measured on the **previous** demo store (900 trials, 37.12 MB; 5 runs each, CPU, `relate-db` 1.5.0) and are kept for reference only:
- `q1_site_evidence.cypher`: median 1,720.7 ms
- `q2_semantic_competing.cypher` (single-statement `db.index.vector.queryNodes` + `point.distance` + `BROADER*0..2`): median 1,457.1 ms
- `q3_exclusion_keyword.cypher` (`q2` + `db.index.fulltext.queryNodes`): median 311.5 ms
- `q4_site_profile.cypher`: median 0.7 ms
- G1 read-only query (Boston 50 km graph+geo, `relate --read-only`): 84.8 ms (`elapsed_ms`)

## Sanity checks

Run on the previous demo store (before the Phase 10 rebuild); the sampled NCT IDs were checked against their registry records:

1. **Boston 50 km lung cancer (`q1`)**: Top 5 sites: Dana-Farber Cancer Institute (0.2 km), Massachusetts General Hospital (0.2 km), Lahey Hospital and Medical Center (19.64 km), Brigham and Women's Hospital (0.2 km), Beverly Hospital (26.52 km). Checked `NCT03401385` (TROPION-PanTumor01, `ACTIVE_NOT_RECRUITING`) and `NCT04380636` (`ACTIVE_NOT_RECRUITING`) — both valid lung-cancer studies.
2. **NYC 50 km active NSCLC EGFR (`q2`)**: Top 5 sites: Memorial Sloan Kettering Cancer Center (0.16 km), Montefiore Medical Center - Moses Campus (19.27 km), Rutgers Cancer Institute of New Jersey (45.34 km), Aurora Medical Center in Summit (30.27 km), Virtua Voorhees (48.5 km). Checked `NCT03410043` (Osimertinib in Stage IIIB/IV NSCLC) and `NCT06538038` (Osimertinib +/- chemo in EGFR-Mutated NSCLC) — both match EGFR NSCLC.
3. **Houston 50 km active NSCLC excluding "brain metastases" (`q3`)**: Top 5 sites: Houston Methodist Hospital (0.71 km), Renovatio Clinical (45.74 km), ArriVent Investigative Site (0.71 km), MD Anderson in Sugar Land (30.05 km), UT MD Anderson - League City (38.73 km). Checked `NCT06236438` (`ACTIVE_NOT_RECRUITING`) — valid NSCLC study. (Houston is outside the rebuilt demo region and is only available in the full store.)

## After the Phase 10 and 11 changes

- Unit tests: **32 passed**.
- Clean-clone check (`scripts/clean_clone_check.sh`): **168 s**.
- Offline run with an empty `HF_HOME` and `HF_HUB_OFFLINE=1` failed as expected; the first run downloads the embedding model once.