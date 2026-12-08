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
