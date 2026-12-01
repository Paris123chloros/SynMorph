# SPDX-License-Identifier: AGPL-3.0-or-later
import importlib.util
import tempfile
import unittest
from pathlib import Path

HAS_GEOMETRY = (
    importlib.util.find_spec("numpy") is not None
    and importlib.util.find_spec("open3d") is not None
)


@unittest.skipUnless(HAS_GEOMETRY, "requires the optional geometry dependencies")
class SurfaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

        from .plyfactory import make_binary_ply, sphere_points

        points, normals = sphere_points(1500, 10.0)
        self.sphere = self.dir / "sphere.ply"
        self.sphere.write_bytes(make_binary_ply(points, normals=normals))

    def test_sphere_reconstructs_to_a_closed_surface(self):
        from synmorph.io.ply import read_cloud
        from synmorph.stages.surface import reconstruct

        cloud = read_cloud(self.sphere)
        _mesh, stats = reconstruct(cloud, depth=5, density_quantile=0.0)

        self.assertGreater(stats["triangles"], 100)
        self.assertAlmostEqual(max(stats["extents"]), 20.0, delta=2.0)
        self.assertTrue(stats["edge_manifold"])
        self.assertEqual(stats["components_before_pruning"], 1)

    def test_density_trim_removes_geometry(self):
        from synmorph.io.ply import read_cloud
        from synmorph.stages.surface import reconstruct

        cloud = read_cloud(self.sphere)
        _mesh, plain = reconstruct(cloud, depth=5, density_quantile=0.0)
        _mesh, trimmed = reconstruct(cloud, depth=5, density_quantile=0.30)
        self.assertLess(trimmed["vertices"], plain["vertices"])

    def test_export_writes_a_file(self):
        from synmorph.io.ply import read_cloud
        from synmorph.stages.export import export_mesh
        from synmorph.stages.surface import reconstruct

        cloud = read_cloud(self.sphere)
        mesh, _stats = reconstruct(cloud, depth=5, density_quantile=0.0)
        target = self.dir / "sphere.stl"
        written = export_mesh(mesh, target)
        self.assertTrue(written.is_file())
        self.assertGreater(written.stat().st_size, 0)

    def test_export_rejects_unknown_suffix(self):
        from synmorph.io.ply import read_cloud
        from synmorph.stages.export import export_mesh
        from synmorph.stages.surface import reconstruct

        cloud = read_cloud(self.sphere)
        mesh, _stats = reconstruct(cloud, depth=5, density_quantile=0.0)
        with self.assertRaises(ValueError):
            export_mesh(mesh, self.dir / "sphere.xyz")


if __name__ == "__main__":
    unittest.main()
