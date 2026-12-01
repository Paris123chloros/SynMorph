---
doc: architecture
title: Architecture decisions and component map
owner: maintainer
status: active
last_verified: 2026-12-01
---

# Architecture

Authoritative for *what was decided*. Entries are ratified and immutable: to change one, add a new
entry and set `superseded_by` on the old one. Proposals live in conversation, never here.

Component statuses: `planned`, `partial`, `implemented`, `validated`.

---

<a id="arch-0001"></a>
### ARCH-0001 - The scanner frame is the metric authority

```yaml
status: ratified
since: 2026-12-01
last_verified: 2026-12-01
supersedes: null
superseded_by: null
components: [COMP-0001, COMP-0004]
```

Photogrammetry is scale-free up to a similarity (7 degrees of freedom) and carries no absolute
datum. Scanner data is metrically calibrated. Therefore photographs are aligned *into* the scanner
frame, never the reverse, and the recovered scale factor is emitted as a diagnostic.

**Consequences.** Cross-modal alignment is a similarity fit followed by a rigid refinement. The
scale factor and its residual are first-class outputs: a disagreement beyond the expected error
means one modality is wrong in that capture, and the pipeline says so instead of averaging. Fusion
may not dilute the metric datum; any weighting scheme must preserve it.

**Rejected alternatives.** (a) Free fusion in a neutral frame - destroys the only absolute datum
available. (b) Using photography as the accuracy authority - no evidence supports this at hobby
capture quality, and the physics (low-frequency MVS bias) argues against it.

---

<a id="arch-0002"></a>
### ARCH-0002 - Geometry carries provenance as data

```yaml
status: ratified
since: 2026-12-01
last_verified: 2026-12-01
supersedes: null
superseded_by: null
components: [COMP-0001, COMP-0006, COMP-0007, COMP-0008, COMP-0009, COMP-0010]
```

"Measured versus inferred" cannot be reconstructed after the fact. Every geometry artifact therefore
carries a provenance channel from ingest to export, with at least the classes: `measured`,
`interpolated`, `hole-filled`, `model-inferred`.

**Consequences.** Per-point or per-vertex confidence is part of the artifact contract, not a report
generated at the end. Surface reconstruction and repair must be able to *consume* the channel (to
refuse filling, or to mark fills) and export must be able to *filter* by it.

**Rejected alternatives.** Reasoning about reliability post hoc from geometry alone - unreliable,
unenforceable, and untestable.

---

<a id="arch-0003"></a>
### ARCH-0003 - CPU is the contract; GPU is an optional per-stage accelerator

```yaml
status: ratified
since: 2026-12-01
last_verified: 2026-12-01
supersedes: null
superseded_by: null
components: [COMP-0012]
```

No feature may require a GPU. Each stage declares the backends it can use; a capability matrix
resolves the best available at runtime and records the choice in the run manifest.

**Consequences.** Dense multi-view stereo has no viable AMD path on Windows (COLMAP and OpenMVS
dense reconstruction are CUDA-first; ROCm does not officially cover `gfx1032`), so CPU is the
realistic default for that stage and must be usable. Learning-based methods are excluded from the
baseline. Accelerated paths are additions, not assumptions.

**Rejected alternatives.** (a) CUDA-only - excludes the maintainer's own hardware. (b) A vendor
abstraction layer for its own sake - violates the "no abstraction without a need" rule; the matrix
is the minimum that makes the requirement testable.

---

<a id="arch-0004"></a>
### ARCH-0004 - Metrology constraints are a subsystem

```yaml
status: ratified
since: 2026-12-01
last_verified: 2026-12-01
supersedes: null
superseded_by: null
components: [COMP-0005]
```

User measurements are modelled as constraints with individual uncertainties: point-to-point
distances, extents along user-defined axes, and diameters of reference spheres. The subsystem fits
a similarity to satisfy them and reports per-constraint residuals.

**Consequences.** A bounding box of three numbers is not sufficient: it is orientation-dependent
and sensitive to single-point outliers. Extents are computed robustly (percentile-based), and any
adopted scale correction is recorded in the run manifest so it is auditable. A residual beyond
three sigma raises a warning rather than silently rescaling.

**Rejected alternatives.** Requiring only X/Y/Z extents - rejected as insufficient and fragile.

---

<a id="arch-0005"></a>
### ARCH-0005 - Headless core, subprocess run engine, thin GUI shell

```yaml
status: ratified
since: 2026-12-01
last_verified: 2026-12-01
supersedes: null
superseded_by: null
components: [COMP-0013, COMP-0014, COMP-0015]
```

The GUI never hosts pipeline logic. The core is a stage graph with cached, versioned artifacts. A
run is executed by a separate process (`meshhelper run`), which streams structured progress events
to the GUI and writes artifacts to disk. A crash in native geometry code therefore cannot take the
application down, and the command line is the same code path as the GUI.

**Consequences.** Every stage must be independently runnable and testable from the command line.
Progress reporting must be a documented event stream, not stdout scraping. Long stages require
resumable checkpoints keyed by input hashes.

**Rejected alternatives.** (a) Single-process application - GUI freeze, no headless parity.
(b) Local daemon with IPC - unnecessary complexity for a single-user desktop tool.

---

<a id="arch-0006"></a>
### ARCH-0006 - Plans are not documents

```yaml
status: ratified
since: 2026-12-01
last_verified: 2026-12-01
supersedes: null
superseded_by: null
components: []
```

A task plan lives in the `## Plan` section of its own task detail file (at most 25 lines) and is
replaced by `## Outcome` on completion. A phase plan lives in the roadmap table. Exploration lives
in conversation or git-ignored `scratch/`. A proposal is an input to a source of truth, never a
source of truth.

**Consequences.** There is no `plan.md`, no `proposal.md`, and no per-feature design document. The
deviation between plan and outcome is recorded in `HIST`, which is where the durable knowledge
lands. This prevents two competing descriptions of the system from existing simultaneously.

---

<a id="arch-0007"></a>
### ARCH-0007 - Licence: AGPL-3.0-or-later

```yaml
status: ratified
since: 2026-12-01
last_verified: 2026-12-01
supersedes: null
superseded_by: null
components: []
```

The project is licensed AGPL-3.0-or-later. Rationale: it satisfies the maintainer's copyleft
preference and is the only option that accommodates AGPL-3.0 dependencies such as OpenMVS without
legal contortion. The network clause is inert for a locally executed desktop application but
protects against silent exploitation as a service.

**Consequences.** Dependency licence compatibility is checked against this entry (AGENTS.md
section 12). Plugins that link the core must carry a compatible licence. Distributing bundled
binaries (COLMAP, OpenMVS) obliges publication of corresponding source and notices, which becomes a
release-checklist item. `LICENSE` and SPDX headers are not yet in place; see `TASK-0006`.

**Rejected alternatives.** GPL-3.0 with OpenMVS permanently excluded - needlessly narrows the tool
set to satisfy an aesthetic preference.

---

## Component map

Structural map only. Behaviour is decided by the entries above and by future entries. Components do
not imply a final package layout.

<a id="comp-0001"></a>
- **COMP-0001 - Ingest** - adapters for scanner clouds (PLY, ASC), image sets, scanner metadata. Status: planned.

<a id="comp-0002"></a>
- **COMP-0002 - Preprocess** - denoising, statistical outlier removal, downscale, undistortion. Status: planned.

<a id="comp-0003"></a>
- **COMP-0003 - Photogrammetry** - external orchestration of COLMAP / Meshroom-type pipelines. Status: planned.

<a id="comp-0004"></a>
- **COMP-0004 - Registration** - cross-modal similarity fit, rigid refinement, alignment diagnostics. Status: planned.

<a id="comp-0005"></a>
- **COMP-0005 - Metrology** - constraints, uncertainty, scale validation and residual reporting. Status: planned.

<a id="comp-0006"></a>
- **COMP-0006 - Fusion** - per-region, provenance-aware weighting and combination. Status: planned.

<a id="comp-0007"></a>
- **COMP-0007 - Surface reconstruction** - Poisson, sparse volumetric, other surface extraction. Status: planned.

<a id="comp-0008"></a>
- **COMP-0008 - Repair and integrity** - hole filling, manifold repair, component filtering. Status: planned.

<a id="comp-0009"></a>
- **COMP-0009 - Quality assessment** - deviation metrics, completeness, provenance report. Status: planned.

<a id="comp-0010"></a>
- **COMP-0010 - Export** - STL, 3MF, OBJ, PLY, GLTF/GLB with filtering by provenance. Status: planned.

<a id="comp-0011"></a>
- **COMP-0011 - Artifact store** - content-addressed cache, versioned artifacts, run manifests. Status: planned.

<a id="comp-0012"></a>
- **COMP-0012 - Backend manager** - capability detection, per-stage backend selection, manifest record. Status: planned.

<a id="comp-0013"></a>
- **COMP-0013 - Orchestrator** - stage graph, dependency resolution, checkpoint and resume. Status: planned.

<a id="comp-0014"></a>
- **COMP-0014 - GUI shell** - thin presentation over the core API and progress event stream. Status: planned.

<a id="comp-0015"></a>
- **COMP-0015 - CLI** - headless entry point and benchmark harness. Status: planned.

<a id="comp-0016"></a>
- **COMP-0016 - Plugin host** - discovery and sandboxing of third-party stages, formats, backends. Status: planned.

## Not yet decided

Recorded here so nobody assumes a decision exists. Raising one of these requires a new `ARCH`
entry and maintainer ratification.

- Fusion granularity and weighting function (regional, volumetric, or mesh-domain).
- Working resolution policy for multi-view stereo.
- GUI technology and 3D viewer component.
- Repository and package layout; language for the core versus glue.
- Concrete metric definitions for `BENCH` and the reference artifact specification.
