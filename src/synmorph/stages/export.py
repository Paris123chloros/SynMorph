# SPDX-License-Identifier: AGPL-3.0-or-later
"""Export a reconstructed mesh and record it.

Formats are selected by extension and validated against what the writer actually
supports, so a typo produces an error instead of a mislabelled file.
"""

from __future__ import annotations

from pathlib import Path

from synmorph.stages.surface import _import_open3d

SUPPORTED = {
    ".ply": "ply",
    ".stl": "stl",
    ".obj": "obj",
    ".3mf": "3mf",
}


def verify_export(path: str | Path, *, weld_decimals: int = 6) -> dict:
    """Re-read an exported STL and measure the topology a consumer would see.

    Exporting to STL discards vertex sharing, so the in-memory topology and the file
    are not the same claim. Measuring the written artifact is what makes the
    printability report honest.
    """
    from synmorph.io.stl import read_stl
    from synmorph.stages.topology import edge_statistics

    raw = read_stl(path, weld_decimals=weld_decimals)
    stats = edge_statistics(raw)
    stats["vertices"] = int(len(raw.vertices))
    stats["triangles"] = int(len(raw.triangles))
    return stats


def export_mesh(mesh, path: str | Path, *, write_ascii: bool = False) -> Path:
    o3d = _import_open3d()
    target = Path(path)
    suffix = target.suffix.lower()
    if suffix not in SUPPORTED:
        raise ValueError(
            f"unsupported export format '{suffix}'; supported: {', '.join(sorted(SUPPORTED))}"
        )
    if len(mesh.triangles) == 0:
        raise ValueError("refusing to export a mesh with no triangles")

    target.parent.mkdir(parents=True, exist_ok=True)

    # The STL writer rejects a mesh whose normals are stale, even when
    # has_vertex_normals() reports True, because the trimming steps leave the
    # existing normals inconsistent. Recompute both rather than trust the flag.
    mesh.compute_vertex_normals()
    mesh.compute_triangle_normals()

    written = o3d.io.write_triangle_mesh(str(target), mesh, write_ascii=write_ascii)
    if not written:
        raise RuntimeError(f"mesh writer could not produce {target}")
    return target
