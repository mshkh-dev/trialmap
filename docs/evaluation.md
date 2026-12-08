# Evaluation (measured values only)

Hardware: TODO(CPU, RAM, OS)    Relate version: TODO    Date: TODO

## Eligibility parsing
| parse_case | trials | % |
|---|---|---|
| both | TODO | TODO |
| incl_only | TODO | TODO |
| excl_only | TODO | TODO |
| none | TODO | TODO |

Embedded: TODO % of trials. Inclusion text length median / p95 (chars): TODO

## Coordinates
- Location rows sampled: 200. Missing `geoPoint`: TODO
- Identical coordinates shared by different facilities (observation): TODO

## Site resolution
- Raw location rows → canonical sites: TODO → TODO
- 50-pair sample: precision of merged pairs TODO; missed merges among near-misses TODO
- Three failure examples: TODO

## Store
| Item | Value |
|---|---|
| Nodes by label | TODO |
| Relationships by type | TODO |
| Full store size (MB) | TODO |
| Demo store size (MB) | TODO |
| Build time | TODO |

## Latency (demo store, median of 5 runs)
| Query | Median |
|---|---|
| q1 | TODO |
| q2 | TODO |
| q3 | TODO |

EXPLAIN note for q2 (vector/point index used?): TODO

## Coordinator sanity checks
Three questions, top-5 inspection, mismatches found:
1. TODO
2. TODO
3. TODO

## Not measured / out of scope
- Site-level enrollment performance (not in registry data)
- Clinical correctness of eligibility matching
