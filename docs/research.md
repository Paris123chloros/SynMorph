---
doc: research
title: Research findings
owner: maintainer
status: active
last_verified: 2026-12-01
---

# Research findings

Authoritative for *what was learned*. A finding is a hypothesis until it is promoted into
`docs/architecture.md`. Findings never override a ratified decision; they justify superseding one.

Confidence labels: `verified` means measured on real data in this repository; `estimate` means
reasoned arithmetic; `hypothesis` means untested.

<a id="res-0001"></a>
### RES-0001 - Scanner export format, units and cost

```yaml
confidence: verified
since: 2026-12-01
last_verified: 2026-12-01
requirements: [REQ-0003]
```

Measured on a 5-pass Xbox controller set exported by Ruler Studio (TELECOM ParisTech / EDF R&D
engine used by the vendor tool).

- PLY 1.0, `binary_little_endian`. 51 bytes per vertex: `x, y, z` as float64, `red, green, blue`
  as uint8, `nx, ny, nz` as float64. No faces: these are point clouds, not meshes.
- Units are millimetres and the scale is correct: largest extent 154.3 mm against a 151 mm-wide
  controller.
- Raw 5-pass export: 9,029,919 vertices, 460,526,196 bytes. After statistical noise removal and
  floating-point removal: 8,941,139 vertices, 455,998,416 bytes, i.e. -0.98 %.
- No confidence or reliability channel is exported. Per ARCH-0002 the pipeline must derive it.

Consequence: ingest converts float64 to float32 (27 bytes per vertex, about 243 MB for this set)
and must not assume a mesh exists.

<a id="res-0002"></a>
### RES-0002 - Point density is near the stated resolution

```yaml
confidence: verified
since: 2026-12-01
last_verified: 2026-12-01
```

A 200,000-vertex chunk voxelised at 0.1 mm occupied 187,192 voxels, that is 1.07 points per voxel,
implying a mean spacing near 0.09 mm. This is consistent with the manufacturer's 0.1 mm resolution
claim and shows the cloud is not heavily duplicated across passes.

Consequence: decimation is needed for memory and throughput, not to repair redundancy. Roughly
9 million points is an order of magnitude more than a 0.2 mm tolerance requires on this object.

<a id="res-0003"></a>
### RES-0003 - Per-vertex colour exists but carries no visible chroma

```yaml
confidence: verified
since: 2026-12-01
last_verified: 2026-12-01
requirements: [REQ-0013]
```

Per-vertex RGB is present, but the three channels are effectively identical: mean (56.0, 53.6,
55.9), per-channel standard deviation 62.7, and only 0.4 % of vertices have a channel spread above
10. There is no UV atlas and no texture file.

The channel is therefore a luminance or albedo signal of unknown physical origin; the working
hypothesis is the scanner camera's monochrome (probably NIR) intensity. It carries surface
structure, not perceived colour.

Consequence: visible colour must come from photography. The luminance channel is still usable for
normalised-mutual-information matching, so the proposed Phase 6 automatic cross-modal path stays
viable.

<a id="res-0004"></a>
### RES-0004 - calib.txt looks like camera intrinsics

```yaml
confidence: hypothesis
since: 2026-12-01
last_verified: 2026-12-01
questions: [Q-0006]
```

The vendor project folder contains `calib.txt` (6,957 bytes) whose first line reads
`2168.700928 2387.106689 643.466370 345.901428` followed by distortion-like terms. Later lines
repeat principal-point-like pairs.

If these are intrinsics, per-frame projection becomes possible and cross-modal registration becomes
substantially easier, because photographs could be related to the scanner's own camera geometry
rather than matched blindly. Unverified: needs a controlled experiment against a known target, and
the field layout must be confirmed before any code depends on it.

<a id="res-0005"></a>
### RES-0005 - The vendor project files describe five passes

```yaml
confidence: verified
since: 2026-12-01
last_verified: 2026-12-01
requirements: [REQ-0004]
```

`.scanproj` is XML listing five scans (named Handscan1/2/3) with per-scan frame counts of 197, 565,
440, 334 and 443, totalling 1,979 depth frames, plus one merged scan object. The `Scans/` folder
holds one `.rscan` (250-450 MB) and one `.scanbuf` (256 KB) per pass, plus a `.mscan` file that is a
plain list of five UUIDs.

This confirms REQ-0004's premise: the vendor tool owns multi-pass alignment, and per-pass raw data
is retained on disk if we ever need it.

<a id="res-0006"></a>
### RES-0006 - The five passes share one frame and are each partial

```yaml
confidence: verified
since: 2026-12-01
last_verified: 2026-12-01
requirements: [REQ-0004]
```

The five per-pass exports sum to exactly 9,029,919 vertices, the same count as the raw group export,
so they are a partition of one cloud rather than independently captured sets.

- They are already expressed in a common frame: pairwise 2 mm voxel overlap ranges from 5 % to
  52 %, and their union covers 98.3 % of the merged cloud's occupied voxels.
- Coverage per pass is 33 %, 56 %, 67 %, 51 % and 47 % of the merged cloud, so no single pass is
  complete and no pass is redundant.
- The five clouds occupy 18,778 occupied voxels at 2 mm while the filtered merge occupies 14,893:
  discarding 0.98 % of points removed 21 % of occupied volume cells. The discarded points are
  dispersed outliers rather than surface, which is direct evidence for the fragility noted in
  ARCH-0004 and against trusting un-filtered extents.
- Individual pass extents exceed the merged extent by up to 36 mm on one axis, for the same reason.

Consequence: hold-out validation is available without ground truth - reconstruct from a subset and
compare against the withheld pass in the overlap region - and per-pass extents must never be used
for metrology.

<a id="res-0007"></a>
### RES-0007 - Poisson on a partial scan is manifold but not watertight

```yaml
confidence: verified
since: 2026-12-01
last_verified: 2026-12-01
requirements: [REQ-0002]
```

Measured on the merged controller scan at 149,019 points and octree depth 8: 234,190 triangles,
edge- and vertex-manifold, but with boundary, so not watertight even with no density trim. The
boundary is produced by Poisson itself on an incomplete scan, not by the cleanup step.

- Density trimming is a measured-versus-inferred dial, not a quality knob. At 0.00 the mesh keeps
  234,190 triangles at full extent; at 0.02 it keeps 228,571 and the largest extent moves 0.1 mm;
  at 0.30 it keeps 160,814, shrinks the object by 5.5 mm and fragments it into ten components.
- Trimming raises the component count (one to six at 0.02); cleanup then reduces it to the largest.
- Runtime for the full scanner-only slice on this data: 9.8 s, producing an 11.4 MB STL.

Consequence: REQ-0002 cannot be met by surface reconstruction alone. A repair stage that closes
boundaries is required, and closed regions must be marked as hole-filled provenance rather than
presented as measurement.

<a id="res-0008"></a>
### RES-0008 - Boundary statistics, and a library flag that is wrong

```yaml
confidence: verified
since: 2026-12-01
last_verified: 2026-12-01
requirements: [REQ-0002]
```

Measured on the controller mesh at depth 8 with a 0.02 density trim: 10 boundary loops, 757 boundary
edges, no non-manifold edges, Euler characteristic -8. That is exactly 2 - 10, so the ten holes are
accounted for and the topology is self-consistent.

Fanning each loop to its centroid adds 757 faces covering 1,425 mm2, leaving 0 boundary edges and
Euler characteristic 2 - a closed surface of genus zero.

On that closed mesh, Open3D reports `is_watertight() == False` while its own
`is_edge_manifold(False)` and `is_vertex_manifold()` report True, there are no degenerate faces, and
no duplicated vertex positions. The same code path returns True for a closed synthetic sphere, so
the false negative is data-dependent rather than a general API bug.

Consequence: watertightness is measured from the face array in `stages/topology.py`, and the
library flag is reported only as a diagnostic. A boolean from a dependency is not a measurement.

Exporting changes the count again. The same mesh written to STL and welded at six decimals measures
**758** boundary edges rather than 757, which is exactly what an external slicer reported
independently. STL discards vertex sharing, so the topology of the file is whatever the consumer's
weld produces, and that is the only topology a printer ever sees. Export therefore re-reads what it
wrote and measures it; the CLI reports the result as `export_check`. After filling, the written file
measures 0 boundary edges, 0 non-manifold edges and Euler characteristic 2.
