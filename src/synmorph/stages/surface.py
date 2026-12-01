# SPDX-License-Identifier: AGPL-3.0-or-later
"""Surface extraction and mesh integrity measurement.

Geometry work is delegated to NumPy and Open3D, imported lazily so that the rest of
the pipeline runs on a bare Python installation (ARCH-0009). A caller without the
optional dependencies gets an actionable error rather than an ImportError from deep
inside a stage.

Poisson reconstruction is closed by construction, so it invents surface across
genuine occlusion (ARCH-0013). The density field is therefore used as a trim: the
lowest-density vertices - the ones interpolated far from any measurement - are
removed before the mesh is exported.
"""

from __future__ import annotations

import numpy as np

from synmorph.io.ply import Cloud
from synmorph.stages.topology import edge_statistics


class GeometryUnavailable(RuntimeError):
    """Raised when an optional geometry dependency is not installed."""


def _import_open3d():
    try:
        import open3d as o3d
    except ImportError as error:  # pragma: no cover - exercised only without the extra
        raise GeometryUnavailable(
            "surface reconstruction needs the optional geometry dependencies; "
            "install them with: pip install meshhelper[geometry]"
        ) from error
    return o3d


def positions_array(cloud: Cloud) -> np.ndarray:
    array = np.frombuffer(cloud.positions, dtype=np.float32)
    return array.reshape(-1, 3).astype(np.float64)


def normals_array(cloud: Cloud) -> np.ndarray | None:
    if cloud.normals is None:
        return None
    array = np.frombuffer(cloud.normals, dtype=np.float32)
    return array.reshape(-1, 3).astype(np.float64)


def to_point_cloud(cloud: Cloud):
    """Convert an ingested cloud into an Open3D point cloud with unit normals."""
    o3d = _import_open3d()
    points = positions_array(cloud)
    if points.size == 0:
        raise ValueError("cloud has no points")

    pcd = o3d.geometry.PointCloud()
    pcd.points = o3d.utility.Vector3dVector(points)

    normals = normals_array(cloud)
    if normals is not None:
        pcd.normals = o3d.utility.Vector3dVector(normals)
    else:
        pcd.estimate_normals()
        pcd.orient_normals_consistent_tangent_plane(30)
    return pcd


def poisson_mesh(pcd, *, depth: int = 9, density_quantile: float = 0.02):
    """Poisson reconstruction with density-based trimming of inferred regions."""
    o3d = _import_open3d()
    mesh, densities = o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(
        pcd, depth=int(depth)
    )
    if density_quantile > 0.0:
        values = np.asarray(densities)
        if values.size:
            threshold = float(np.quantile(values, density_quantile))
            mesh.remove_vertices_by_mask(values < threshold)
    return mesh


def cleanup(mesh) -> dict:
    """Remove degenerate and duplicate geometry, keep the largest component."""
    mesh.remove_degenerate_triangles()
    mesh.remove_duplicated_triangles()
    mesh.remove_duplicated_vertices()
    mesh.remove_unreferenced_vertices()

    clusters, counts, _areas = mesh.cluster_connected_triangles()
    counts = np.asarray(counts)
    components = int(counts.size)
    if components > 1:
        keep = int(np.argmax(counts))
        mesh.remove_triangles_by_mask(np.asarray(clusters) != keep)
        mesh.remove_unreferenced_vertices()
    return {"components_before_pruning": components}


def measure(mesh, *, deep_checks: bool = False) -> dict:
    """Integrity and size measurements for REQ-0002.

    ``deep_checks`` enables the self-intersection test, which is expensive and is
    therefore opt-in rather than a silent cost on every run.
    """
    vertices = len(mesh.vertices)
    triangles = len(mesh.triangles)
    topo = edge_statistics(mesh)
    stats = {
        "vertices": vertices,
        "triangles": triangles,
        # Measured from the face array rather than taken from a library flag: on real
        # scans Open3D's is_watertight() reports false for a closed mesh (RES-0008).
        "watertight": topo["watertight"],
        "boundary_edges": topo["boundary_edges"],
        "nonmanifold_edges": topo["nonmanifold_edges"],
        "euler_characteristic": topo["euler_characteristic"],
        "open3d_watertight": bool(mesh.is_watertight()) if triangles else False,
        "edge_manifold": bool(mesh.is_edge_manifold()) if triangles else False,
        "vertex_manifold": bool(mesh.is_vertex_manifold()) if triangles else False,
    }
    if vertices:
        points = np.asarray(mesh.vertices)
        low = points.min(axis=0)
        high = points.max(axis=0)
        stats["bounds_min"] = [round(float(v), 4) for v in low]
        stats["bounds_max"] = [round(float(v), 4) for v in high]
        stats["extents"] = [round(float(high[i] - low[i]), 4) for i in range(3)]
    if deep_checks and triangles:
        stats["self_intersecting"] = bool(mesh.is_self_intersecting())
    return stats


def reconstruct(
    cloud: Cloud,
    *,
    depth: int = 9,
    density_quantile: float = 0.02,
    deep_checks: bool = False,
):
    """Run the surface stage end to end on an ingested cloud."""
    pcd = to_point_cloud(cloud)
    mesh = poisson_mesh(pcd, depth=depth, density_quantile=density_quantile)
    cleanup_info = cleanup(mesh)
    stats = measure(mesh, deep_checks=deep_checks)
    stats.update(cleanup_info)
    return mesh, stats
