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
run is executed by a separate process (`synmorph run`), which streams structured progress events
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

<a id="arch-0018"></a>
### ARCH-0018 - Artifacts are the only durable state

```yaml
status: ratified
since: 2026-12-01
last_verified: 2026-12-01
supersedes: null
superseded_by: null
components: [COMP-0011, COMP-0014]
```

The artifact store plus the run manifest are the only durable state. The GUI, and any viewer, hold a
view over artifacts and never the truth about them; a session can be discarded with no information
loss.

**Consequences.** Interactive surfaces consume derived *render proxies* - decimated geometry with
precomputed display scalars - and never raw artifacts. A 9 million point cloud cannot enter a
viewport, so this one rule solves the performance problem and the coupling problem together. Any
feature that needs to persist something must persist it as an artifact.

---

<a id="arch-0019"></a>
### ARCH-0019 - Plugins are discovered through entry points

```yaml
status: ratified
since: 2026-12-01
last_verified: 2026-12-01
supersedes: null
superseded_by: null
components: [COMP-0016]
```

Third-party extensions are ordinary Python distributions declaring the `synmorph.plugins`
entry-point group. The core enumerates installed plugins at startup, checks each against a declared
API version, and reports incompatible ones without failing.

**Consequences.** Plugins are installed with pip and never copied into the repository, so the tree
stays clean and a plugin can be versioned independently. They load in the run engine subprocess
(ARCH-0005), so a defective plugin fails a run rather than the application. They are trusted code,
run in-process, and are not sandboxed - this is documented rather than pretended otherwise. Because
they import core modules, distributed plugins must be licence-compatible under ARCH-0007.

---

<a id="arch-0008"></a>
### ARCH-0008 - Artifact contract v1

```yaml
status: ratified
since: 2026-12-01
last_verified: 2026-12-01
supersedes: null
superseded_by: null
components: [COMP-0001, COMP-0006, COMP-0010, COMP-0011]
```

Every artifact carries a schema identifier with a semantic version, a content hash, the producing
stage and its version, and the hashes of its inputs. `cloud.v1` carries per-point confidence and a
provenance class; `mesh.v1` carries per-vertex provenance. Stages communicate only through artifacts.

**Consequences.** The cache is content-addressed and a stage can be re-run selectively. Consumers
ignore unknown fields, so additive changes are minor versions; a breaking change requires a new
schema identifier rather than a migration in place. This is the first thing implemented, because
every other stage depends on its shape.

**Rejected alternatives.** Passing raw file paths, arrays, or dictionaries between stages - it makes
caching, provenance, and reproducibility impossible to retrofit.

---

<a id="arch-0009"></a>
### ARCH-0009 - Python orchestration over native libraries

```yaml
status: ratified
since: 2026-12-01
last_verified: 2026-12-01
supersedes: null
superseded_by: null
components: [COMP-0013]
```

Orchestration, configuration, provenance logic, GUI and tests are Python; computation is delegated to
native libraries (Open3D, Trimesh, OpenCV, NumPy) or to external processes (COLMAP, OpenMVS). No
native core is planned.

**Consequences.** Contributors need only Python to work on the pipeline. The cost is packaging weight
and a performance ceiling on Python-level loops, which is acceptable because the bottlenecks are
external tools and disk I/O, not our code. A future performance-critical loop may move into a
compiled extension without changing this decision.

**Rejected alternatives.** A C++/Qt monolith - slower to iterate during a research-heavy phase.

---

<a id="arch-0010"></a>
### ARCH-0010 - COLMAP is the reference photogrammetry engine

```yaml
status: ratified
since: 2026-12-01
last_verified: 2026-12-01
supersedes: null
superseded_by: null
components: [COMP-0003]
```

COLMAP is invoked as an external process for structure from motion and undistortion, and is the
engine against which results are validated. MeshroomCL and OpenMVS are supported through adapters but
no feature may depend on them.

**Consequences.** Dense multi-view stereo has no usable AMD path on Windows, so CPU is the default
for that stage and MeshroomCL is an optional external the user supplies. Results are compared across
engines rather than assumed equivalent.

---

<a id="arch-0011"></a>
### ARCH-0011 - Cross-modal registration: assisted now, automatic later

```yaml
status: ratified
since: 2026-12-01
last_verified: 2026-12-01
supersedes: null
superseded_by: null
components: [COMP-0003, COMP-0004]
```

The MVP registers photographs into the scanner frame from four to eight user-selected point pairs
(photo pixel to scan vertex), solved with PnP and RANSAC, then refined rigidly under the constraints
of ARCH-0004. Automatic matching by rendering the scan's luminance channel and maximising
normalised mutual information is research, not a delivery commitment.

**Consequences.** The GUI must support correspondence picking from the first usable version. The
similarity scale recovered by the fit is a diagnostic: a scale factor that disagrees with the user
measurements means one modality is wrong in that capture, and the pipeline says so.

**Rejected alternatives.** Fully automatic registration in v1 - it would put the riskiest algorithm
on the critical path before any baseline exists.

---

<a id="arch-0012"></a>
### ARCH-0012 - Fusion selects per region before it blends

```yaml
status: ratified
since: 2026-12-01
last_verified: 2026-12-01
supersedes: null
superseded_by: null
components: [COMP-0006]
```

Fusion chooses the better source per region and combines across source boundaries with a limited
blend. Sources are never averaged across the whole surface.

**Consequences.** Every selection is recorded in provenance, so a reviewer can ask which source owns
a region and get an answer. Confidence per region derives from the scan noise estimate (plane-fit
residual, incidence angle, edge proximity, pass count) and from photo reliability (view count,
reprojection error, local texture energy). Regional selection is also what makes the hybrid claim
falsifiable, because improvements can be attributed to the region that changed owner.

**Rejected alternatives.** Weighted averaging - two spatially correlated biases average to a surface
matching neither source, while looking smooth and plausible.

---

<a id="arch-0013"></a>
### ARCH-0013 - Poisson for the MVP, sparse volumetric for high resolution

```yaml
status: ratified
since: 2026-12-01
last_verified: 2026-12-01
supersedes: null
superseded_by: null
components: [COMP-0007]
```

Poisson reconstruction is the default surface extractor. A sparse voxel-hashed truncated signed
distance field is the path for high-resolution fusion and for multi-view integration.

**Consequences.** Poisson is closed by construction, so it invents surface across genuine occlusion;
the density field and the provenance channel must be used to trim those regions and mark them. The
sparse field is affordable where a dense grid is not: at 0.2 mm voxels with a three-voxel band, a
250 mm object needs roughly 3.8 million active voxels rather than 10^10 grid cells.

**Rejected alternatives.** A dense volumetric grid - memory-infeasible at the required resolution.

---

<a id="arch-0014"></a>
### ARCH-0014 - GUI toolkit and viewer

```yaml
status: ratified
since: 2026-12-01
last_verified: 2026-12-01
supersedes: null
superseded_by: null
components: [COMP-0014]
```

PySide6 for the application shell and PyVista (VTK) for three-dimensional display. The viewer
consumes render proxies per ARCH-0018.

**Consequences.** Both are licence-compatible with ARCH-0007 under dynamic linking. The pairing is
chosen for scalar overlays - deviation heatmaps, provenance colouring, confidence - which is the
main display requirement, and adds roughly 100 MB to the payload. If packaging proves unworkable the
fallback is the Open3D visualiser, recorded as a supersession rather than a fork.

---

<a id="arch-0015"></a>
### ARCH-0015 - Packaging and bundled tooling

```yaml
status: ratified
since: 2026-12-01
last_verified: 2026-12-01
supersedes: null
superseded_by: null
components: []
```

Release builds are PyInstaller bundles wrapped in an NSIS installer; development uses an editable
pip install of the same tree. External binaries are pinned by version and hash.

**Consequences.** Redistributing COLMAP or OpenMVS obliges publication of corresponding source and
notices, so bundled versions become a release checklist item. Packaging is spiked before release
engineering is committed, because PyInstaller with Qt and Open3D is the most fragile part of the
build. Nuitka is the fallback.

---

<a id="arch-0016"></a>
### ARCH-0016 - Plugin boundary

```yaml
status: ratified
since: 2026-12-01
last_verified: 2026-12-01
supersedes: null
superseded_by: null
components: [COMP-0016]
```

Extensions may add ingest formats, processing stages, compute backends, and exporters. They may not
add GUI widgets, and they may not write into the repository tree.

**Consequences.** Four narrow seams are cheaper to keep stable than an open extension system, and
they are the four places where change is actually expected. The boundary is confirmed against real
stages before it is declared stable.

---

<a id="arch-0017"></a>
### ARCH-0017 - Repository layout

```yaml
status: ratified
since: 2026-12-01
last_verified: 2026-12-01
supersedes: null
superseded_by: null
components: []
```

A `src/` layout with `core`, `io`, `stages`, `backends`, `gui`, `plugins`, and `cli` packages, beside
`tests`, `tools`, `docs`, `history`, and `tasks`.

**Consequences.** `src/` prevents accidental imports from the working directory, which is a classic
source of unreproducible runs. New stages, backends, formats, and GUI panels each have exactly one
obvious home, so adding a feature never requires restructuring.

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

- Working resolution policy for multi-view stereo (Q-0003 in `remaining_dev_work.md`).
- Concrete metric definitions for `BENCH` and the reference artifact specification (Q-0004).
- Field layout and meaning of the vendor `calib.txt` (Q-0006).
- Whether the scanner luminance channel is NIR or visible light (Q-0007).
