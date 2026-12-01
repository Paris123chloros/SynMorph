# SPDX-License-Identifier: AGPL-3.0-or-later
import tempfile
import unittest
from pathlib import Path

from synmorph.io.ply import PlyError, parse_header, read_cloud

from .plyfactory import CUBE_POINTS, make_ascii_ply, make_binary_ply


class ReadCloudTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def _write(self, name, data):
        path = self.dir / name
        path.write_bytes(data)
        return path

    def test_binary_positions_and_bounds(self):
        path = self._write("cube.ply", make_binary_ply(CUBE_POINTS))
        cloud = read_cloud(path)
        self.assertEqual(cloud.points, 8)
        self.assertEqual(cloud.source_vertices, 8)
        low, high = cloud.bounds()
        self.assertEqual(tuple(round(v, 6) for v in low), (0.0, 0.0, 0.0))
        self.assertEqual(tuple(round(v, 6) for v in high), (10.0, 20.0, 5.0))
        self.assertEqual(tuple(round(v, 6) for v in cloud.extents()), (10.0, 20.0, 5.0))

    def test_colours_and_normals_are_preserved(self):
        colors = [(255, 0, 0)] * 8
        normals = [(0.0, 0.0, 1.0)] * 8
        path = self._write("full.ply", make_binary_ply(CUBE_POINTS, colors, normals))
        cloud = read_cloud(path)
        self.assertIsNotNone(cloud.colors)
        self.assertIsNotNone(cloud.normals)
        self.assertEqual(len(cloud.colors), 24)
        self.assertEqual(cloud.colors[0:3], bytearray([255, 0, 0]))
        self.assertAlmostEqual(cloud.normals[2], 1.0)

    def test_missing_optional_properties(self):
        path = self._write("plain.ply", make_binary_ply(CUBE_POINTS))
        cloud = read_cloud(path)
        self.assertIsNone(cloud.colors)
        self.assertIsNone(cloud.normals)

    def test_max_points_strides(self):
        path = self._write("cube.ply", make_binary_ply(CUBE_POINTS))
        cloud = read_cloud(path, max_points=3)
        self.assertLessEqual(cloud.points, 3)
        self.assertGreater(cloud.stride, 1)
        self.assertEqual(cloud.source_vertices, 8)

    def test_ascii(self):
        path = self._write("ascii.ply", make_ascii_ply(CUBE_POINTS))
        cloud = read_cloud(path)
        self.assertEqual(cloud.points, 8)

    def test_truncated_binary_raises(self):
        data = make_binary_ply(CUBE_POINTS)
        path = self._write("cut.ply", data[:-10])
        with self.assertRaises(PlyError):
            read_cloud(path)

    def test_list_property_rejected(self):
        header = (
            b"ply\nformat ascii 1.0\nelement vertex 3\nproperty float x\n"
            b"property float y\nproperty float z\n"
            b"element face 1\nproperty list uchar int vertex_indices\nend_header\n"
            b"0 0 0\n1 0 0\n0 1 0\n3 0 1 2\n"
        )
        path = self._write("faces.ply", header)
        with self.assertRaises(PlyError):
            parse_header(header)

    def test_not_a_ply(self):
        path = self._write("nope.ply", b"hello world")
        with self.assertRaises(PlyError):
            read_cloud(path)


if __name__ == "__main__":
    unittest.main()
