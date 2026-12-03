# SPDX-License-Identifier: AGPL-3.0-or-later
"""Boundary detection and closure.

Poisson leaves an open boundary wherever the scan ended, so a partial scan yields a
manifold surface that is not watertight (RES-0007). Closing those boundaries is
*inference*, not measurement, so this stage reports every loop it finds and every
face it adds instead of quietly converting inferred surface into measured surface
(ARCH-0002).

Filling is opt-in and bounded by perimeter: a small hole is a plausible gap, whereas
the open rim of a partial scan is not something to paper over with a lid unless the
caller explicitly asks for it.
"""

from __future__ import annotations

import numpy as np

from synmorph.stages.surface import _import_open3d


def boundary_edges(mesh) -> np.ndarray:
    """Directed edges that belong to exactly one triangle."""
    faces = np.asarray(mesh.triangles, dtype=np.int64)
    if faces.size == 0:
        return np.zeros((0, 2), dtype=np.int64)

    directed = np.vstack([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    undirected = np.sort(directed, axis=1)
    span = int(faces.max()) + 1
    keys = undirected[:, 0] * span + undirected[:, 1]
    unique, counts = np.unique(keys, return_counts=True)
    boundary_keys = unique[counts == 1]
    return directed[np.isin(keys, boundary_keys)]


def boundary_loops(mesh) -> list:
    """Ordered vertex loops around each open boundary."""
    edges = boundary_edges(mesh)
    if len(edges) == 0:
        return []

    successors: dict = {}
    for start, end in edges.tolist():
        successors.setdefault(start, []).append(end)

    loops: list = []
    visited: set = set()
    for start in sorted(successors):
        if start in visited:
            continue
        loop = [start]
        visited.add(start)
        current = start
        closed = False
        while True:
            candidates = [n for n in successors.get(current, ()) if n not in visited]
            if not candidates:
                closed = current in successors and start in successors[current]
                break
            current = candidates[0]
            if current == start:
                closed = True
                break
            visited.add(current)
            loop.append(current)
        if closed and len(loop) >= 3:
            loops.append(loop)
    return loops


def loop_perimeter(vertices: np.ndarray, loop: list) -> float:
    points = vertices[loop]
    closed = np.vstack([points, points[:1]])
    return float(np.sum(np.linalg.norm(np.diff(closed, axis=0), axis=1)))


def face_areas(vertices: np.ndarray, faces: np.ndarray) -> np.ndarray:
    if len(faces) == 0:
        return np.zeros(0, dtype=np.float64)
    a = vertices[faces[:, 0]]
    b = vertices[faces[:, 1]]
    c = vertices[faces[:, 2]]
    return 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)


def summarise_loops(mesh) -> dict:
    vertices = np.asarray(mesh.vertices, dtype=np.float64)
    loops = boundary_loops(mesh)
    perimeters = [loop_perimeter(vertices, loop) for loop in loops]
    return {
        "boundary_loops": len(loops),
        "largest_perimeter": round(max(perimeters), 3) if perimeters else 0.0,
        "total_perimeter": round(sum(perimeters), 3),
        "loop_sizes": sorted((len(loop) for loop in loops), reverse=True)[:10],
    }


def fill_loops(mesh, loops: list, max_perimeter: float | None):
    """Close loops by fanning each one to its centroid.

    A fan is deliberately simple: it is predictable, it cannot invent shape beyond a
    flat cap, and the added faces are exactly known. Better caps are a later
    improvement, not something to hide behind a cleverer algorithm now.
    """
    o3d = _import_open3d()
    vertices = np.asarray(mesh.vertices, dtype=np.float64)
    faces = np.asarray(mesh.triangles, dtype=np.int64)

    extra: list = []
    new_faces: list = []
    filled: list = []
    for loop in loops:
        perimeter = loop_perimeter(vertices, loop)
        if max_perimeter is not None and perimeter > max_perimeter:
            continue
        centre = len(vertices) + len(extra)
        extra.append(vertices[loop].mean(axis=0))
        count = len(loop)
        for index in range(count):
            first = loop[index]
            second = loop[(index + 1) % count]
            # Reversed winding: the boundary edge already appears once in its own
            # direction, and adjacent triangles must traverse a shared edge in
            # opposite directions.
            new_faces.append((second, first, centre))
        filled.append({"vertices": count, "perimeter": round(perimeter, 3)})

    if not new_faces:
        return mesh, {"filled_loops": 0, "filled_faces": 0, "filled_area": 0.0, "filled": []}

    added_faces = np.asarray(new_faces, dtype=np.int64)
    all_vertices = np.vstack([vertices, np.asarray(extra, dtype=np.float64)])
    all_faces = np.vstack([faces, added_faces])

    rebuilt = o3d.geometry.TriangleMesh()
    rebuilt.vertices = o3d.utility.Vector3dVector(all_vertices)
    rebuilt.triangles = o3d.utility.Vector3iVector(all_faces.astype(np.int32))

    area = float(face_areas(all_vertices, added_faces).sum())
    return rebuilt, {
        "filled_loops": len(filled),
        "filled_faces": len(new_faces),
        "filled_area": round(area, 3),
        "filled": filled,
    }


def repair(mesh, *, max_perimeter: float | None = None):
    """Report boundaries, and close those under ``max_perimeter`` when asked.

    ``max_perimeter=None`` performs no filling. That default is intentional: adding
    surface is a decision the caller makes, not a side effect of reconstruction.
    """
    report = summarise_loops(mesh)
    if max_perimeter is None:
        report.update({"filled_loops": 0, "filled_faces": 0, "filled_area": 0.0})
        return mesh, report

    loops = boundary_loops(mesh)
    repaired, fill_report = fill_loops(mesh, loops, max_perimeter)
    report.update(fill_report)
    return repaired, report
