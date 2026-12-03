# SPDX-License-Identifier: AGPL-3.0-or-later
"""Topological measurements computed from the face array.

These exist because a library flag is not a measurement. On the controller scan
Open3D reports ``is_watertight() == False`` for a mesh where every undirected edge is
shared by exactly two triangles, there are no degenerate faces or duplicated
positions, and the Euler characteristic is 2 (RES-0008). Rather than argue with a
boolean, the pipeline computes the property it cares about and reports the library
value alongside it as a diagnostic.
"""

from __future__ import annotations

import numpy as np


def edge_statistics(mesh) -> dict:
    """Count edges by how many triangles use them.

    A closed orientable 2-manifold has every edge used twice, no boundary edges, and
    a consistent winding, which means every *directed* edge appears at most once.
    """
    faces = np.asarray(mesh.triangles, dtype=np.int64)
    if faces.size == 0:
        return {
            "boundary_edges": 0,
            "nonmanifold_edges": 0,
            "duplicate_directed_edges": 0,
            "edge_count": 0,
            "euler_characteristic": None,
            "watertight": False,
        }

    span = int(faces.max()) + 1
    directed = np.vstack([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])

    undirected_keys = np.sort(directed, axis=1)
    undirected_keys = undirected_keys[:, 0] * span + undirected_keys[:, 1]
    _, undirected_counts = np.unique(undirected_keys, return_counts=True)

    directed_keys = directed[:, 0] * span + directed[:, 1]
    _, directed_counts = np.unique(directed_keys, return_counts=True)

    boundary = int((undirected_counts == 1).sum())
    nonmanifold = int((undirected_counts > 2).sum())
    duplicated = int((directed_counts > 1).sum())
    edges = int(undirected_counts.size)

    vertices = len(mesh.vertices)
    euler = vertices - edges + len(faces)

    return {
        "boundary_edges": boundary,
        "nonmanifold_edges": nonmanifold,
        "duplicate_directed_edges": duplicated,
        "edge_count": edges,
        "euler_characteristic": int(euler),
        "watertight": boundary == 0 and nonmanifold == 0 and duplicated == 0,
    }
