# Instructions for the coding agent (agy)

You are building **TrialMap** in this repo. Read `blueprint.md` once, then work phase by phase using the files in `agy-prompts/`. Keep token use low.

## Ground rules

1. **Token discipline.** Do not run repo-wide greps or list large directories. Open only the files named in the phase prompt. Never print raw API payloads or whole data files; show `head`/counts only.
2. **Truth over polish.** Never invent numbers, syntax, or capabilities. If Relate syntax is unverified, test it against the installed binary (`relate`, `CALL dbms.listCapabilities()`) and record the result in `docs/relate-notes.md`. If you cannot verify something, say so in `PROGRESS.md` and in the doc where it matters.
3. **No fabricated metrics.** README/evaluation numbers come only from scripts' actual output. Leave `TODO(measure)` markers until measured.
4. **No unverified claims** about delay costs, industry timeline-miss rates, or competitor products. Do not add them.
5. **One writer per process.** Build the store in one process. Do not open the same store for writing while a server has it open. Serve MCP only with `--read-only`.
6. **Scope is fixed by the blueprint.** Do not add features outside it. Use the cut list when a gate is missed.
7. **Medical safety wording.** Output is registry triage, not medical advice. Keep NCT links in every result.
8. **Stay inside the time boxes.** At a gate, stop, record the result in `PROGRESS.md`, and report. Do not continue past a failed gate without telling the user.
9. **Small commits.** One commit per phase-step with a clear message. Never commit `data/raw/`, `store/trialmap_full.rl`, model caches, or `.env`.
10. **Skills first.** Before touching a topic, read the matching skill in `.agents/skills/<name>/SKILL.md`.

## Tech choices (fixed)

- Python ≥ 3.10, packages: `relate-db`, `requests`, `pyyaml`, `rich`, `typer`, `sentence-transformers`, `numpy`, `pytest`.
- Embedding model default: `sentence-transformers/all-MiniLM-L6-v2` (384 dims, CPU). Configurable in `config.yaml`; the vector index dimension must match.
- No paid APIs anywhere in the pipeline.
- Repo layout (create as needed):

```
src/trialmap/   ingest.py normalize.py eligibility.py sites.py embed.py load.py cli.py config.py
queries/        q1..q4 .cypher
tests/          test_eligibility.py test_sites.py test_queries.py
mcp/            README.md client-config examples, AGENT_PROMPT.md
docs/           relate-notes.md data-counts.md evaluation.md limitations.md video-script.md devpost-description.md
store/          trialmap_demo.rl (committed)  trialmap_full.rl (gitignored)
data/           raw/ (gitignored) samples/ (small committed samples)
```

## ClinicalTrials.gov access

- Endpoint: `https://clinicaltrials.gov/api/v2/studies` (public, no key). Cursor pagination via `nextPageToken` → `pageToken`.
- Be polite: sequential requests, small sleep, cache every page to `data/raw/` as JSONL, make ingest resumable.
- Field paths below are from memory of API v2; **verify on a real study in Phase 0** and save the sample to `data/samples/study_sample.json`:
  - `protocolSection.identificationModule.nctId`, `.briefTitle`
  - `protocolSection.statusModule.overallStatus`, `.startDateStruct`, `.completionDateStruct`, `.whyStopped`
  - `protocolSection.designModule.phases`, `.studyType`, `.enrollmentInfo`
  - `protocolSection.eligibilityModule.eligibilityCriteria`
  - `protocolSection.contactsLocationsModule.locations[]` → `facility`, `city`, `state`, `country`, `status`, `geoPoint{lat,lon}`
  - `protocolSection.sponsorCollaboratorsModule.leadSponsor.name`
  - `protocolSection.armsInterventionsModule.interventions[]`
  - `protocolSection.conditionsModule.conditions`
  - `derivedSection.conditionBrowseModule` (MeSH terms; check for ancestors)

## Definition of done per phase

A phase is done only when: its "Done when" list passes, tests for it pass, `PROGRESS.md` is updated (what was done, measured numbers, open issues), and a commit exists.

## When blocked

If a Relate feature behaves differently from the blueprint, do not guess. Run the smallest experiment, record the exact error and the working form in `docs/relate-notes.md`, then adapt queries. If Relate cannot do something required (for example vector pre-filtering with a geo predicate), apply the fallback order: (1) restructure the query (candidate set via geo+graph first, then vector rank on the candidates), (2) compute similarity in Python for the candidate set only and say so in README, (3) tell the user before dropping the capability.

## Report format at the end of each phase

Three to six lines: what changed, measured numbers, gate result (PASS/FAIL), next phase.
