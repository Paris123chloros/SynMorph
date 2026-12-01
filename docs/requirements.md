---
doc: requirements
title: Requirements and assumptions
owner: maintainer
status: active
last_verified: 2026-12-01
---

# Requirements

Authoritative for *what is wanted*. Nothing here describes implementation. Decisions live in
`docs/architecture.md`; current work lives in `remaining_dev_work.md`.

Status values for entries: `confirmed`, `unconfirmed`, `assumption`, `rejected`, `deferred`.

<a id="req-0001"></a>
### REQ-0001 - Areal dimensional tolerance

```yaml
class: functional
status: confirmed
priority: P0
since: 2026-12-01
last_verified: 2026-12-01
arch: [ARCH-0001]
risks: [RISK-0001]
```

Deviation from the true surface shall not exceed `tol = max(0.4 % x largest dimension, 0.2 mm)`
over at least 95 % of surface area, *including* global registration and drift error.

- Report areal compliance at `tol` and the 99.5th percentile of absolute deviation, never a mean.
- A single mean deviation hides holes and outliers and is therefore not an acceptance metric.
- Requires a reference artifact with known dimensions (see RISK-0001).

<a id="req-0002"></a>
### REQ-0002 - Printability and mesh integrity

```yaml
class: functional
status: confirmed
priority: P0
since: 2026-12-01
last_verified: 2026-12-01
```

Exported geometry shall be watertight and manifold, with no self-intersections, no duplicate
vertices, no inverted normals, no unintended disconnected components, a single physical scale, and
no holes. Each property is reported as a pass/fail flag with counts, not as prose.

<a id="req-0003"></a>
### REQ-0003 - Inputs

```yaml
class: functional
status: confirmed
priority: P0
since: 2026-12-01
last_verified: 2026-12-01
research: [RES-0001]
```

- Scanner: PLY (binary, float64 coordinates, unit normals, per-vertex luminance) and ASC.
  RSCAN is proprietary and treated as opaque.
- Scanner: individual passes and a merged cloud. No UV atlas and no visible colour is exported.
- Vendor project metadata: XML project file and a calibration file.
- Photography: image sets from a Nikon D3300 (24 MP) or equivalent.
- Optional: external SfM/MVS output (sparse and dense clouds, camera poses).

<a id="req-0004"></a>
### REQ-0004 - Registration ownership

```yaml
class: functional
status: confirmed
priority: P0
since: 2026-12-01
last_verified: 2026-12-01
arch: [ARCH-0001]
```

Multi-pass scanner registration is delegated to the vendor tool (JMStudio merges automatically and
manually). SynMorph owns only cross-modal alignment (photogrammetry into the scanner frame) plus
an optional refinement of already-aligned inputs.

<a id="req-0005"></a>
### REQ-0005 - Surface classes in and out of scope

```yaml
class: functional
status: confirmed
priority: P0
since: 2026-12-01
last_verified: 2026-12-01
```

In scope: matte, textured, fine-detail, thin features, and dark surfaces when enough scan data
exists. Out of scope: mirror-like, polished metal, and transparent surfaces. Out-of-scope captures
are rejected with an actionable message, not attempted silently.

<a id="req-0006"></a>
### REQ-0006 - Object scale range

```yaml
class: functional
status: confirmed
priority: P1
since: 2026-12-01
last_verified: 2026-12-01
```

Objects from roughly 40 mm to 250 mm along the largest dimension. Note the consequence of
REQ-0001: at the small end the absolute tolerance is `0.2 mm`, which is near the instrument floor
for the scanner and below what calipers can verify (see `docs/architecture.md#arch-0004`).

<a id="req-0007"></a>
### REQ-0007 - Measured versus inferred geometry

```yaml
class: functional
status: confirmed
priority: P0
since: 2026-12-01
last_verified: 2026-12-01
arch: [ARCH-0002]
```

Every output shall indicate which regions are measured, which are interpolated, which are
hole-filled or repaired, and which are inferred by a model. Inferred geometry is never presented
as measurement and is always excludable from an export.

<a id="req-0008"></a>
### REQ-0008 - Application form factor

```yaml
class: functional
status: confirmed
priority: P0
since: 2026-12-01
last_verified: 2026-12-01
arch: [ARCH-0005]
```

A standalone Windows desktop application: one installer, no browser, no server, fully offline.
Every pipeline capability is reachable from both the GUI and the command line, from one core.

<a id="req-0009"></a>
### REQ-0009 - Hardware portability

```yaml
class: non-functional
status: confirmed
priority: P0
since: 2026-12-01
last_verified: 2026-12-01
arch: [ARCH-0003]
```

The application shall run on CPU-only Windows 11 x64. GPU acceleration is optional, per stage,
and may not be required by any feature. NVIDIA and AMD both target support; where a vendor has no
viable path, the stage falls back to CPU and reports that it did.

<a id="req-0010"></a>
### REQ-0010 - User-supplied measurements

```yaml
class: functional
status: confirmed
priority: P1
since: 2026-12-01
last_verified: 2026-12-01
arch: [ARCH-0004]
```

The user can supply dimensional measurements, each with an uncertainty. They are used to validate
(or, on request, correct) global scale, and the residuals are reported per constraint.

<a id="req-0011"></a>
### REQ-0011 - Reproducibility

```yaml
class: non-functional
status: confirmed
priority: P1
since: 2026-12-01
last_verified: 2026-12-01
```

Identical inputs plus identical configuration produce artifacts that are identical or differ only
within a documented tolerance. Every run records inputs, configuration, tool versions, and backend
selection.

<a id="req-0012"></a>
### REQ-0012 - Extensibility

```yaml
class: non-functional
status: confirmed
priority: P2
since: 2026-12-01
last_verified: 2026-12-01
```

Third parties can add ingest formats, processing stages, compute backends, and exporters without
modifying the core. Plugins are optional and must be distributable under a licence compatible with
`docs/architecture.md#arch-0007`.

<a id="req-0013"></a>
### REQ-0013 - Colour source

```yaml
class: functional
status: confirmed
priority: P1
since: 2026-12-01
last_verified: 2026-12-01
research: [RES-0003]
```

Measured: the scanner exports per-vertex luminance with no visible chroma and no UV atlas (see
`research.md#res-0003`). Visible colour must therefore be projected from photography. The luminance
channel stays usable for cross-modal matching, so RISK-0007 remains open but is not blocking.

<a id="req-0014"></a>
### REQ-0014 - Processing budget

```yaml
class: non-functional
status: unconfirmed
priority: P2
since: 2026-12-01
last_verified: 2026-12-01
risks: [RISK-0004]
```

Target: a full hybrid reconstruction of the reference object completes unattended within a
documented wall-clock budget on the reference machine. No number is ratified until the Phase 1
spike produces a measured baseline; inventing one now would be fabrication.

## Assumption register

Unverified beliefs that current work depends on. Promote to `REQ` when confirmed, or record a
`HIST` entry when falsified.

- The scanner's exported PLY preserves metric units in millimetres.
- `.rscan` is an opaque project container that does not need to be parsed.
- The D3300 lens set gives adequate coverage at 18-55 mm without a tilt-shift or macro lens.
- A cheap motorised turntable is an acceptable addition to the capture protocol.
- 24 MP imagery is sufficient for surface detail without focus stacking at f/8.

## Out of scope

Mirror and transparent surfaces; multi-user or networked operation; cloud processing; animation,
rigging, or sculpting tools; LLM assistance as a runtime dependency.
