---
doc: work
title: Remaining development work
owner: maintainer
status: active
last_verified: 2026-12-01
---

# Remaining development work

Authoritative for *what is planned and in progress*. This is a current-state view, not a log:
closed items move down, history lives in `development_history.md`. Requirements are in
`docs/requirements.md`, decisions in `docs/architecture.md`.

Status values: `proposed`, `research-required`, `approved`, `in-progress`, `blocked`,
`implemented`, `validated`, `completed`, `deferred`, `rejected`, `superseded`.

## Roadmap

| Phase | Scope | Gate to exit |
|---|---|---|
| 0 Requirement discovery | Hardware, data access, tolerance, scope | Requirements ratified - done |
| 1 Research and feasibility | Capture spike, ingest validation, competitor and library survey | Areal tolerance measured on a real object; ingest assumptions confirmed |
| 2 Architecture design | Component contract, artifact schema, metrics | Maintainer ratifies the architecture proposal |
| 3 Repository bootstrap | Git, CI, secret scanning, licence, packaging skeleton | `tools/docs/check.py` green in CI; no secrets; licence present |
| 4 Proof of concept | Scanner-only pipeline end to end on one object | Printable output within tolerance for a scanner-only run |
| 5 Minimum viable product | GUI, provenance channel, metrology, export | All P0 requirements demonstrably met |
| 6 Hybrid experimentation | Cross-modal alignment, fusion weighting | Hybrid beats scanner-only on areal compliance or completeness, on paper and in numbers |
| 7 Optimisation and validation | Performance, backend matrix, repair quality | Benchmark suite passes on CPU and on one GPU backend |
| 8 Release preparation | Docs, packaging, contribution process | Reproducible install on a clean machine |

## Active work

<!-- ACTIVE:BEGIN -->
| ID | Title | Status | Pri | Updated | Blocked by |
|---|---|---|---|---|---|
| TASK-0001 | Capture benchmark dataset for the JBL Go 3 reference object | in-progress | P0 | 2026-12-01 | - |
| TASK-0002 | Validate scanner export ingest assumptions | proposed | P0 | 2026-12-01 | TASK-0001 |
| TASK-0003 | Acquire a rigid metrology reference artifact | proposed | P0 | 2026-12-01 | - |
| TASK-0004 | Draft and ratify the Phase 2 architecture proposal | approved | P1 | 2026-12-01 | - |
| TASK-0005 | Bootstrap repository: git init, hooks, CI, secret scanning | blocked | P0 | 2026-12-01 | authorization |
| TASK-0006 | Add LICENSE and SPDX headers | proposed | P1 | 2026-12-01 | TASK-0005 |
| TASK-0007 | Wire the documentation checker into pre-commit and CI | proposed | P1 | 2026-12-01 | TASK-0005 |
| TASK-0008 | Write the Phase 1 feasibility report | proposed | P0 | 2026-12-01 | TASK-0001, TASK-0002 |
<!-- ACTIVE:END -->

## Closed

| ID | Title | Status | Pri | Updated | Record |
|---|---|---|---|---|---|
| TASK-0009 | Bootstrap the governance document set and checker | implemented | P0 | 2026-12-01 | HIST-0009 |
| TASK-0010 | Raise the AGENTS.md line budget to 250 | implemented | P2 | 2026-12-01 | HIST-0011 |
| TASK-0011 | Single-source document budgets into the checker | implemented | P2 | 2026-12-01 | HIST-0012 |

## Open questions

Questions that block a named task. An answered question is marked `answered` with the resolving
entry, and its row moves to Closed. Never delete a question.

<a id="questions"></a>

| ID | Question | Status | Blocks |
|---|---|---|---|
| Q-0001 | What channel count and bit depth does the exported scanner texture use? | open | TASK-0002 |
| Q-0002 | Does MeshroomCL run on the reference machine, and at what throughput? | open | TASK-0008 |
| Q-0003 | What working resolution policy should multi-view stereo use? | open | TASK-0004 |
| Q-0004 | Which rigid reference artifact should anchor the metrology benchmark? | open | TASK-0003 |
| Q-0005 | Which interactions must the MVP GUI support? | open | TASK-0004 |

## Risks

<a id="risks"></a>

| ID | Risk | Status | Mitigation |
|---|---|---|---|
| RISK-0001 | No ground-truth geometry exists until a reference artifact is acquired | open | TASK-0003 |
| RISK-0002 | P100 is a Pascal card; CUDA 13 dropped sm_60 and drivers are on a legacy branch | open | Prefer compute capability 8.6 or newer; pin CUDA 12.x if the P100 is bought |
| RISK-0003 | Dense multi-view stereo has no usable AMD path on Windows | accepted | CPU baseline; document the limitation instead of promising parity |
| RISK-0004 | 32 GB RAM constrains dense MVS at full 24 MP resolution | open | Q-0003 working resolution policy |
| RISK-0005 | Roughly 74 GB of free disk space for data and intermediates | open | Single active dataset; cache eviction; external storage |
| RISK-0006 | The JBL Go 3 fabric is compliant, so it is a weak metrology subject | accepted | Integration subject only; dimensional claims wait for RISK-0001 |
| RISK-0007 | NIR albedo differs from visible appearance, so photometric matching is unreliable | open | Geometric registration is primary; validate per material |
| RISK-0008 | The sandboxed shell fails to launch in the development workspace | open | Validate tooling with an unsandboxed shell; do not assume command success |

## Notes

- Active rows are the only work that may be started. An approved row without a detail file is still
  bounded by its title; if it needs more than three lines of specification, create
  `tasks/TASK-nnnn.md`.
- Blocked rows name their blocker in the last column; `authorization` means the maintainer has not
  approved the action.
