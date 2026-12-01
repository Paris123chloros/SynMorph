# SPDX-License-Identifier: AGPL-3.0-or-later
import importlib.util
import unittest

from synmorph.stages.repair import (
    boundary_loops,
    fill_loops,
    loop_perimeter,
    summarise_loops,
)

HAS_GEOMETRY = (
    importlib.util.find_spec("numpy") is not None
    and importlib.util.find_spec("open3d") is not None
)


def sphere_with_hole(radius: float = 10.0, resolution: int = 20, cut: float = 0.6):
    """An outward-oriented sphere with its top cap removed."""
    import numpy as np
    import open3d as o3d

    mesh = o3d.geometry.TriangleMesh.create_sphere(radius=radius, resolution=resolution)
    mesh.compute_triangle_normals()
    vertices = np.asarray(mesh.vertices)
    triangles = np.asarray(mesh.triangles)

    centroids = vertices[triangles].mean(axis=1)
    keep = centroids[:, 2] < cut * radius
    cut_mesh = o3d.geometry.TriangleMesh()
    cut_mesh.vertices = o3d.utility.Vector3dVector(vertices)
    cut_mesh.triangles = o3d.utility.Vector3iVector(triangles[keep])
    cut_mesh.remove_unreferenced_vertices()
    return cut_mesh


@unittest.skipUnless(HAS_GEOMETRY, "requires the optional geometry dependencies")
class RepairTests(unittest.TestCase):
    def test_hole_is_detected(self):
        mesh = sphere_with_hole()
        self.assertFalse(mesh.is_watertight())
        report = summarise_loops(mesh)
        self.assertEqual(report["boundary_loops"], 1)
        self.assertGreater(report["largest_perimeter"], 0.0)

    def test_intact_mesh_has_no_loops(self):
        import open3d as o3d

        mesh = o3d.geometry.TriangleMesh.create_sphere(radius=10.0, resolution=15)
        self.assertEqual(boundary_loops(mesh), [])
        self.assertEqual(summarise_loops(mesh)["boundary_loops"], 0)

    def test_filling_closes_the_mesh(self):
        mesh = sphere_with_hole()
        repaired, report = fill_loops(mesh, boundary_loops(mesh), max_perimeter=None)
        self.assertGreater(report["filled_faces"], 0)
        self.assertAlmostEqual(report["filled_loops"], 1)
        self.assertTrue(repaired.is_watertight())

    def test_filled_faces_point_outwards(self):
        import numpy as np

        mesh = sphere_with_hole()
        repaired, report = fill_loops(mesh, boundary_loops(mesh), max_perimeter=None)
        self.assertGreater(report["filled_faces"], 0)

        vertices = np.asarray(repaired.vertices)
        triangles = np.asarray(repaired.triangles)
        # Every added face is a fan to a centroid, so it is the last group of faces.
        added = triangles[-report["filled_faces"]:]
        centroids = vertices[added].mean(axis=1)
        normals = np.cross(
            vertices[added[:, 1]] - vertices[added[:, 0]],
            vertices[added[:, 2]] - vertices[added[:, 0]],
        )
        outward = np.einsum("ij,ij->i", normals, centroids)
        self.assertTrue(np.all(outward > 0.0), "filled caps have inverted winding")

    def test_perimeter_limit_skips_large_holes(self):
        import numpy as np

        mesh = sphere_with_hole()
        perimeter = loop_perimeter(np.asarray(mesh.vertices), boundary_loops(mesh)[0])
        repaired, report = fill_loops(mesh, boundary_loops(mesh), max_perimeter=perimeter / 2.0)
        self.assertEqual(report["filled_faces"], 0)
        self.assertFalse(repaired.is_watertight())

    def test_default_repair_does_not_fill(self):
        from synmorph.stages.repair import repair

        mesh = sphere_with_hole()
        unchanged, report = repair(mesh)
        self.assertEqual(report["filled_faces"], 0)
        self.assertEqual(report["boundary_loops"], 1)
        self.assertFalse(unchanged.is_watertight())

    def test_topology_measurement_agrees_with_geometry(self):
        from synmorph.stages.topology import edge_statistics

        mesh = sphere_with_hole()
        before = edge_statistics(mesh)
        self.assertFalse(before["watertight"])
        self.assertGreater(before["boundary_edges"], 0)
        self.assertEqual(before["duplicate_directed_edges"], 0)

        repaired, _report = fill_loops(mesh, boundary_loops(mesh), max_perimeter=None)
        after = edge_statistics(repaired)
        self.assertTrue(after["watertight"])
        self.assertEqual(after["boundary_edges"], 0)
        self.assertEqual(after["euler_characteristic"], 2)


if __name__ == "__main__":
    unittest.main()
