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

## Site resolution

- **Counts**: 156,848 raw location rows → **24,837** canonical sites, **140,177** trial-site links.
- **50-pair precision check** (`docs/site-merge-sample.csv`):
  - **Precision**: **18/25 (72.0%)**
  - **Missed merges** (near-misses judged same): **5/25**
- **3 failure examples**:
  1. *False positive*: `Cleveland Clinic` merged with `University Hospital Cleveland Medical Center` (Cleveland) — shared rare token `cleveland` within 1 km.
  2. *False positive*: `Unity Hospital` merged with `Virginia Piper Cancer Institute Mercy Hospital-Unity Campus` (Fridley) — shared rare token `unity` within 1 km.
  3. *False negative (missed merge)*: `Washington University-School of Medicine /ID# 221399` vs `Washington University` (St Louis) — `university` stripped as generic, and `id`/`221399` differed or coords > 1 km.

## Store

- **Full store** (`store/trialmap_full.rl`, gitignored): **172.25 MB**, built in **198.3 s** (8,322 `Trial`, 24,837 `Site`, 140,177 `RUNS_AT` links).
- **Demo store** (`store/trialmap_demo.rl`, committed): **37.12 MB** (< 45 MB limit), built in **37.1 s** (capped at 900 `Trial`, 8,766 `Site`, 1,883 `Condition`, 1,257 `Intervention`, 408 `Sponsor`, 38,201 `RUNS_AT` links). Single self-contained `.rl` file (no sidecars required).
- **G1 read-only query** (Boston 50 km graph+geo, `relate --read-only`): **84.8 ms** (`elapsed_ms`).

## Latency

Measured on `store/trialmap_demo.rl` (5 runs each, CPU, `relate-db` 1.5.0):
- `q1_site_evidence.cypher`: median **1,720.7 ms**
- `q2_semantic_competing.cypher` (single-statement `db.index.vector.queryNodes` + `point.distance` + `BROADER*0..2`): median **1,457.1 ms**
- `q3_exclusion_keyword.cypher` (`q2` + `db.index.fulltext.queryNodes`): median **311.5 ms**
- `q4_site_profile.cypher`: median **0.7 ms**

## Sanity checks

1. **Boston 50 km lung cancer (`q1`)**: Top 5 sites: Dana-Farber Cancer Institute (0.2 km), Massachusetts General Hospital (0.2 km), Lahey Hospital and Medical Center (19.64 km), Brigham and Women's Hospital (0.2 km), Beverly Hospital (26.52 km). Checked `NCT03401385` (TROPION-PanTumor01, `ACTIVE_NOT_RECRUITING`) and `NCT04380636` (`ACTIVE_NOT_RECRUITING`) — both valid lung-cancer studies.
2. **NYC 50 km active NSCLC EGFR (`q2`)**: Top 5 sites: Memorial Sloan Kettering Cancer Center (0.16 km), Montefiore Medical Center - Moses Campus (19.27 km), Rutgers Cancer Institute of New Jersey (45.34 km), Aurora Medical Center in Summit (30.27 km), Virtua Voorhees (48.5 km). Checked `NCT03410043` (Osimertinib in Stage IIIB/IV NSCLC) and `NCT06538038` (Osimertinib +/- chemo in EGFR-Mutated NSCLC) — both match EGFR NSCLC.
3. **Houston 50 km active NSCLC excluding "brain metastases" (`q3`)**: Top 5 sites: Houston Methodist Hospital (0.71 km), Renovatio Clinical (45.74 km), ArriVent Investigative Site (0.71 km), MD Anderson in Sugar Land (30.05 km), UT MD Anderson - League City (38.73 km). Checked `NCT06236438` (`ACTIVE_NOT_RECRUITING`) — valid NSCLC study.
