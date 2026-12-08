---
name: submission-checklist
description: Use in Phase 8 and before any "done" claim to verify Relate hackathon submission requirements and reproducibility.
---

# Submission checklist (Relate by Neo4j Hackathon)

Deadline: Fri 2026-12-11 18:00 PT = Sat 2026-12-12 07:30 IST. Aim to submit Friday evening IST.

## Required by rules
- [ ] Public GitHub repo
- [ ] Repo topic `relate` (gear icon next to About → Topics). Also add `relate-neo4j-hackathon`.
- [ ] README with: Project name + one-liner; Use case; How it uses Relate (Mode, Why this mode, What the graph models); Setup and run; Where the data lives
- [ ] Persistent Relate store committed (`store/trialmap_demo.rl`, < 50 MB) or shown in demo
- [ ] Relate actually running (not just prompts)
- [ ] Demo video 1–2 minutes (screen share fine)
- [ ] Devpost: project description covering the use case and what connects to what

## Reproducibility test (G4)
In a fresh directory with no prior state:
1. `git clone` the repo
2. follow README setup exactly
3. run the first-result command
Time it; record in PROGRESS.md. Target < 5 minutes, no network needed for the demo store.

## Truthfulness sweep
- [ ] Every number in README/Devpost text exists in `docs/evaluation.md`
- [ ] No unverified claims (delay costs, industry miss rates, competitor names/prices)
- [ ] `TODO(measure)` / `TODO(verify)` markers all resolved
- [ ] limitations.md linked from README
- [ ] No secrets, no `data/raw`, no full store committed

## Judging criteria reminders
Creativity 10, Relate + connected context 30, Functionality 25, Usefulness 20, Docs/reproducibility 15. Make sure the video shows one query touching graph + geo + vector, and the README states mode + why.
