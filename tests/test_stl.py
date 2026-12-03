# SPDX-License-Identifier: AGPL-3.0-or-later
import struct
import tempfile
import unittest
from pathlib import Path

from synmorph.io.stl import read_stl
from synmorph.stages.topology import edge_statistics

# Two triangles sharing the edge (1,0,0)-(0,1,0): four vertices, four boundary edges.
TRIANGLES = [
    [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)],
    [(1.0, 0.0, 0.0), (1.0, 1.0, 0.0), (0.0, 1.0, 0.0)],
]


def binary_stl(triangles):
    body = b"".join(
        struct.pack("<3f", 0.0, 0.0, 0.0)
        + b"".join(struct.pack("<3f", *corner) for corner in triangle)
        + struct.pack("<H", 0)
        for triangle in triangles
    )
    return b"\0" * 80 + struct.pack("<I", len(triangles)) + body


def ascii_stl(triangles):
    lines = ["solid test"]
    for triangle in triangles:
        lines.append("  facet normal 0 0 0")
        lines.append("    outer loop")
        for corner in triangle:
            lines.append(f"      vertex {corner[0]} {corner[1]} {corner[2]}")
        lines.append("    endloop")
        lines.append("  endfacet")
    lines.append("endsolid test")
    return ("\n".join(lines) + "\n").encode("ascii")


class StlReaderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def _write(self, name, data):
        path = self.dir / name
        path.write_bytes(data)
        return path

    def test_binary_soup_is_welded_into_topology(self):
        raw = read_stl(self._write("quad.stl", binary_stl(TRIANGLES)))
        self.assertEqual(len(raw.triangles), 2)
        self.assertEqual(len(raw.vertices), 4)
        stats = edge_statistics(raw)
        self.assertEqual(stats["boundary_edges"], 4)
        self.assertEqual(stats["nonmanifold_edges"], 0)

    def test_ascii_matches_binary(self):
        raw = read_stl(self._write("quad_ascii.stl", ascii_stl(TRIANGLES)))
        self.assertEqual(len(raw.triangles), 2)
        self.assertEqual(len(raw.vertices), 4)

    def test_truncated_binary_raises(self):
        data = binary_stl(TRIANGLES)
        with self.assertRaises(ValueError):
            read_stl(self._write("cut.stl", data[:-20]))

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            read_stl(self._write("empty.stl", binary_stl([])))


if __name__ == "__main__":
    unittest.main()
