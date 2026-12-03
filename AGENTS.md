# AGENTS.md - SynMorph

**Audience:** every AI agent and human contributor.
**Ownership:** human-owned. Agents may *propose* edits to this file; only the maintainer ratifies them.
**Nature:** a router and a rulebook, not an encyclopedia. Read it fully (it is short by design),
then load **only** what section 7 sends you to. Reading the whole documentation set is a defect,
not diligence.

## 0. Project in one paragraph

SynMorph fuses structured-light scanner data (3DMakerpro Moose Lite, captured and merged in
JMStudio) with multi-view photography (Nikon D3300; COLMAP / Meshroom class pipelines) into one
dimensionally accurate, watertight, 3D-printable mesh. Priority order: dimensional accuracy,
geometric fidelity, surface detail, completeness, mesh integrity, reproducibility, efficiency,
hardware compatibility, ease of use. Windows 11 first, GPU-optional, open source under
AGPL-3.0-or-later.

## 1. Invariants

Violating one of these is a defect, not a style preference.

1. **One fact, one home.** Every fact has exactly one authoritative location. Everything else
   links to it by identifier. Never restate a requirement, decision, or status in a second place.
2. **Lifecycle separation.** Rules, ratified decisions, historical events, and current state never
   share a document. They change at different rates and rot differently.
3. **Bounded size.** Every document has a line budget (section 6), enforced by
   `tools/docs/check.py`. A document that exceeds its budget is split, not appended to.
4. **Stable paths.** Files never move once linked, because moving breaks anchors. Completed
   documents are compacted in place.
5. **Explicit anchors.** Link targets use an explicit anchor such as `<a id="arch-nnnn"></a>`,
   never a heading slug that a retitle would break.
6. **Precedence ladder** (section 5) resolves contradictions mechanically, not by argument.
7. **Provenance labels in prose.** Any claim that is not directly evidenced must be tagged
   `verified`, `estimate`, or `hypothesis`. Untagged means verified.
8. **Measured vs inferred is data, not prose.** Geometry provenance travels with the geometry.
9. **No silent reconciliation.** If code and documentation disagree, record a `BUG-` or `Q-`.
   Never quietly "fix" one to match the other.
10. **Authorization.** No implementation, no file creation outside the document set, and no git
    operation without explicit maintainer approval.

## 2. Identifier convention

Prefix `REQ` `ARCH` `COMP` `RES` `SEC` `TASK` `BUG` `TEST` `BENCH` `HIST` `Q` `RISK`, followed by
four zero-padded digits (for example `TASK-` plus `0042`). Identifiers are assigned once, never
reused, never renumbered. Withdrawn items are marked `rejected` or `deferred`; they are never deleted.

An identifier is *defined* by any of:

- front matter `id:` in a detail file;
- an explicit anchor `<a id="risk-0001"></a>` in a container document;
- a table row whose first cell is the identifier (the high-churn indexes in
  `remaining_dev_work.md` and `development_history.md`).

Every identifier mentioned anywhere else must resolve to a definition. `tools/docs/check.py`
enforces this.

## 3. Status vocabulary

`proposed`, `research-required`, `approved`, `in-progress`, `blocked`, `implemented`,
`validated`, `completed`, `deferred`, `rejected`, `superseded`.

`implemented` means code exists. `validated` means acceptance criteria were executed and passed.
`completed` means validated, documented, and closed. Generated code is never `completed`.

## 4. Entry metadata

Detail files (`tasks/TASK-nnnn.md`) carry YAML front matter. Container documents
(`docs/requirements.md`, `docs/architecture.md`) carry a fenced `yaml` metadata block immediately
after each entry's anchor. Minimum keys (relationship keys such as `depends_on`, `blocks`, and
`components` use the same list form):

```yaml
id: TASK-nnnn
type: task
status: in-progress
priority: P0
created: YYYY-MM-DD
updated: YYYY-MM-DD
arch: []
acceptance: []
code_refs: []
last_verified: YYYY-MM-DD
```

`code_refs` plus `last_verified` is the staleness mechanism: if a referenced path changed after
`last_verified`, the entry is flagged for re-verification.

## 5. Precedence ladder

When two sources disagree, the higher entry wins, always in this order:

1. Code plus passing tests - what *is*.
2. `docs/architecture.md`, latest non-superseded entry - what was *decided*.
3. `docs/requirements.md` - what is *wanted*.
4. `remaining_dev_work.md` - what is *planned*.
5. `development_history.md` - what *happened*.
6. `docs/research.md` - what was *learned* (findings are hypotheses until promoted to `ARCH`).

Research never overrides a ratified decision; it only justifies superseding one.

## 6. Document set and budgets

| Document | Role | Exists | Budget |
|---|---|---|---|
| `AGENTS.md` | Router and invariants | yes | 250 lines |
| `docs/requirements.md` | `REQ` entries, assumption register | yes | 400 lines |
| `docs/architecture.md` | `ARCH` decisions, `COMP` map | yes | 1000 lines |
| `remaining_dev_work.md` | Current state: roadmap, active `TASK`/`BUG`, `Q`, `RISK` | yes | 200 lines, 60 active rows |
| `development_history.md` | `HIST` index, one line per event | yes | 120 lines |
| `history/YYYY-QN.md` | Full `HIST` entries, append-only | yes | 100 entries per file |
| `tasks/*.md` | Detail for one non-trivial task, transient | on demand | 100 lines |
| `docs/research.md` | `RES` findings | yes | 1000 lines |
| `docs/benchmarks.md` | `BENCH` interpretation; numbers live in JSON | not yet | 300 lines |
| `docs/capture_guide.md` | Physical capture protocol | not yet | 300 lines |
| `SECURITY.md` | `SEC` policies | not yet | 300 lines |
| `README.md` `CONTRIBUTING.md` `LICENSE` | Public-facing | not yet | - |
| `*` | Ceiling across all markdown files | - | 40 files |

A new document is created only if all three hold: it has a lifecycle no existing document has;
the routing table needs it as a distinct hop; and keeping it inside an existing document would
breach that document's budget. Otherwise, add a section.

This table is also the enforcement source: `tools/docs/check.py` parses it, so a document with no
row is reported as sprawl and no budget can drift out of sync with this file.

**Why these numbers.** A budget is the size at which a routed document is still cheap to read in
full; 1000 lines is roughly 13k tokens. The router is the only file read every session, which is
why it alone is capped at 250.

**Growing a document: compact first, split second.** Superseded, promoted, or closed entries
collapse to one line before any split is considered. If a file still exceeds its budget it splits
into *domain* files under a directory, declared as one table row with a wildcard (`docs/research/*.md`),
never one file per entry. A split that produces more than three files is a design smell.

**Detail files are transient.** `tasks/TASK-nnnn.md` exists only while a task needs more than three
lines of specification. It is deleted when the task closes, once the outcome is in `HIST`. Nothing
may link to a task file path; link by identifier.

**Ceiling.** At most 40 markdown files. Above that, adding a file requires removing or merging one.

## 7. Routing table

| If the task touches | Read, in order | Do not read |
|---|---|---|
| Any session start | this file only | everything else |
| Requirements, tolerance, scope, exclusions | `docs/requirements.md` | shards, research |
| Architecture, components, artifact contract | `docs/architecture.md` | shards, benchmarks |
| What to work on, priorities, blockers | `remaining_dev_work.md` active table only | shards, research |
| Why something is the way it is | `development_history.md` index, then the single matching shard entry | other shards |
| Documentation, tooling, CI | this file section 11, `tools/docs/check.py` | architecture, research |
| Scanner or photo ingest | `docs/architecture.md` ingest and registration entries, `docs/requirements.md` input entries | fusion, benchmarks |
| Fusion or weighting | `docs/architecture.md` fusion and provenance entries, `docs/requirements.md` tolerance entry | capture, tooling |
| Export, repair, integrity | `docs/architecture.md` component map, `docs/requirements.md` printability entry | research |

## 8. Workflows

**Start a task.** Read the active row. Load the minimum with `python tools/context.py TASK-nnnn`.
Restate its acceptance criterion in one sentence. If the
 task needs a decision that is not recorded in `docs/architecture.md`, stop and raise a `Q-`.

**Implement.** Change only what the task authorizes. Keep the change reviewable. Do not
opportunistically fix unrelated defects; record a `BUG-` instead.

**Complete a task.** Requires all of: acceptance criteria executed, a `TEST` reference, one
`HIST` entry including any deviation from the plan, `last_verified` refreshed, the detail file (if
any) deleted once its outcome is recorded, and the active row removed with the task identifier in
the `Closes` column of the `HIST` index row.

**Record a failure.** One `HIST` entry, at most 8 lines: what was tried, why it failed, what
supersedes it. Failed approaches are the most valuable content in this repository. They are never
deleted and never rewritten.

**Supersede a decision.** Add a new `ARCH` entry; set `superseded_by` on the old one. Never edit
the text of a ratified entry.

**Change a document.** Update in place if the fact changed; add an anchor if the fact is new; never
add a second document for the same fact.

## 9. Plans and proposals

Plans are not documents.

- Task plan: `## Plan` section of `tasks/TASK-nnnn.md`, at most 25 lines, replaced by
  `## Outcome` on completion.
- Phase plan: the roadmap table in `remaining_dev_work.md`.
- Exploration and drafts: conversation, or git-ignored `scratch/`.
- Architecture proposals: conversation only. A proposal is an input to a source of truth, never a
  source of truth. Only the ratified distillate is written to `docs/architecture.md`.

Plan edits that change scope require a `Q-`. Plan edits that are implementation detail are free.

## 10. Security rules

- Never commit, print, or transmit a real secret, credential, or personal filesystem path.
- Configuration comes from environment variables or `.env`; `.env` is ignored, `.env.example`
  holds placeholders only.
- Datasets, point clouds, meshes, and run artifacts never enter git. Data lives outside the
  repository, addressed by `SYNMORPH_DATA_ROOT`.
- Logs must not contain tokens, absolute user paths, or filenames that identify third parties.
- Do not access existing secrets without explicit authorization.

## 11. Validation

```
python tools/verify.py
```

Run before every commit. It runs the documentation checker and the unit test suite. A failing check
blocks the change.

## 12. Prohibitions

- Do not create documentation outside section 6 without asking.
- Do not write implementation plans as documents.
- Do not move or rename a linked file.
- Do not edit the text of a ratified `ARCH` entry.
- Do not mark work `completed` without executed validation.
- Do not fabricate benchmarks, test results, or timings.
- Do not introduce a dependency without checking `ARCH-0007` for licence compatibility.
- Do not run `git init`, commits, or remote operations without explicit approval.
- Do not assume an LLM is part of the runtime; the reconstruction pipeline is deterministic.
