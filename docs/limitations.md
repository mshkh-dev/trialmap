# Limitations

1. **Registry presence is not site performance.** A site listed on a completed trial may not have enrolled well. TrialMap reports "experience on record", not enrollment success. The registry has no per-site enrollment numbers.
2. **Triage, not medical advice.** Results point to registry records; eligibility must be confirmed with the trial contact.
3. **Site matching is heuristic.** Facility names are inconsistent. Merge precision on a 50-pair sample: TODO(measure). Known failure modes: TODO(measure). Merged sites expose `raw_names` and `merged_count` for inspection.
4. **Coordinates.** TODO(measure)% of sampled location rows lack coordinates; those sites are excluded from distance queries.
5. **Eligibility.** Only inclusion text is embedded, and only for trials where headers were parsed (TODO(measure)%). Exclusion text is searched by keyword, not by meaning. Trials without parseable headers are not semantically searchable.
6. **Scope.** Only the configured therapeutic areas and statuses are included; completed trials are limited to completion date ≥ 2021-01-01. Results outside this scope are not meaningful.
7. **Condition hierarchy.** TODO(verify): states whether MeSH ancestors came from the API payload or whether matching falls back to name only.
8. **Relate constraints.** The working set must fit in memory, one graph per store, one writer per process. The committed demo store is a slice; the full store is rebuilt locally.
9. **No score validation.** No ground truth exists for site-level performance, so no single ranking score is claimed. Any weighted view is labelled an unvalidated heuristic.
10. **Data freshness.** The store is a snapshot dated TODO(measure); rebuilding re-pulls from the registry.
