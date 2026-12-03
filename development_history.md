---
doc: history
title: Development history index
owner: maintainer
status: active
last_verified: 2026-12-01
---

# Development history

Authoritative for *what happened*. Append-only: entries are never edited or deleted. A correction is
a new entry that supersedes an earlier one. The index below is one line per event; the full entry
lives in the quarterly shard and is the only place to read the detail.

Shards: `history/2026-Q4.md` (current).

| ID | Date | Event | Refs | Closes |
|---|---|---|---|---|
| HIST-0001 | 2026-12-01 | Phase 0 baseline recorded: hardware, scanner exports, camera, dataset inventory | REQ-0003, REQ-0006 | - |
| HIST-0002 | 2026-12-01 | Tolerance reframed from a single deviation to areal compliance at a relative tolerance | REQ-0001 | - |
| HIST-0003 | 2026-12-01 | Finding: scanner albedo is NIR monochrome, so photometric cross-modal matching is demoted to secondary evidence | RISK-0007 | - |
| HIST-0004 | 2026-12-01 | Multi-pass scanner registration removed from scope; vendor tool already merges passes | REQ-0004 | - |
| HIST-0005 | 2026-12-01 | Process architecture chosen: headless core, subprocess run engine, thin GUI shell | ARCH-0005 | - |
| HIST-0006 | 2026-12-01 | Provenance channel adopted as a data-model requirement rather than a report | ARCH-0002 | - |
| HIST-0007 | 2026-12-01 | Licence ratified as AGPL-3.0-or-later; OpenMVS becomes usable | ARCH-0007 | - |
| HIST-0008 | 2026-12-01 | Governance model ratified: router file, lifecycle-separated documents, enforced budgets | ARCH-0006 | - |
| HIST-0009 | 2026-12-01 | Governance document set and documentation checker created | TASK-0007 | TASK-0009 |
| HIST-0010 | 2026-12-01 | Documentation checker executed; result and environment caveat recorded | RISK-0008 | - |
| HIST-0011 | 2026-12-01 | AGENTS.md line budget raised from 200 to 250 by maintainer decision | ARCH-0006 | TASK-0010 |
| HIST-0012 | 2026-12-01 | Budgets single-sourced: the checker now parses the AGENTS.md document set table | ARCH-0006 | TASK-0011 |
| HIST-0013 | 2026-12-01 | Scanner export inspected: metric PLY, float64, normals, greyscale albedo, no visible colour | RES-0001, RES-0003, Q-0006 | - |
| HIST-0014 | 2026-12-01 | Five-pass controller scan analysed: one shared frame, each pass partial, outliers dispersed | RES-0006, TASK-0002 | - |
| HIST-0015 | 2026-12-01 | Documentation growth rules tightened: compaction first, transient detail files, file ceiling | ARCH-0006 | TASK-0012 |
| HIST-0016 | 2026-12-01 | Phase 2 architecture ratified: ten ARCH entries accepted without amendment | ARCH-0008, ARCH-0012, ARCH-0017 | TASK-0004 |
| HIST-0017 | 2026-12-01 | Phase 3 bootstrap: licence, packaging, artifact store, PLY ingest, CLI, tests, CI | ARCH-0008, ARCH-0017 | TASK-0005, TASK-0006, TASK-0007 |
| HIST-0018 | 2026-12-01 | Scanner-only slice runs end to end; Poisson output is manifold but not watertight | RES-0007, TASK-0013 | - |
| HIST-0019 | 2026-12-01 | Package, CLI and project renamed to SynMorph to match the remote; history keeps the old name | ARCH-0019 | Q-0008 |
| HIST-0020 | 2026-12-01 | Boundary repair added; watertightness measured from topology after an Open3D false negative | RES-0008, RES-0007 | TASK-0013 |
| HIST-0021 | 2026-12-01 | Exported STL measures 758 boundary edges, matching an external slicer; export is now verified | RES-0008 | - |
| HIST-0022 | 2026-12-01 | Added a context tool so each task can run in a fresh conversation | ARCH-0006 | - |

## Index policy

- One row per event, in creation order. Rows are never reordered or removed.
- A row must reference at least one defined identifier.
- An event that spans several days gets one row and one entry, written when it concludes.
- Failed approaches get their own entry. They are the highest-value content in the repository.
