# SPDX-License-Identifier: AGPL-3.0-or-later
import json
import tempfile
import unittest
from pathlib import Path

from synmorph.io.ply import read_cloud
from synmorph.stages.ingest import decode_cloud, encode_cloud, ingest

from .plyfactory import CUBE_POINTS, make_binary_ply


class IngestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / "cube.ply"
        self.source.write_bytes(
            make_binary_ply(
                CUBE_POINTS,
                colors=[(10, 10, 10)] * 8,
                normals=[(0.0, 0.0, 1.0)] * 8,
            )
        )

    def test_roundtrip_container(self):
        cloud = read_cloud(self.source)
        header = decode_cloud(encode_cloud(cloud))
        self.assertEqual(header["version"], 1)
        self.assertEqual(header["points"], 8)
        self.assertTrue(header["has_normals"])
        self.assertTrue(header["has_colors"])

    def test_ingest_writes_artifact_and_manifest(self):
        store_root = self.root / "store"
        summary = ingest(self.source, store_root)

        self.assertEqual(summary["points"], 8)
        self.assertEqual(summary["units"]["units"], "mm")
        self.assertAlmostEqual(summary["extents"][1], 20.0, places=4)
        self.assertEqual(summary["chroma_fraction"], 0.0)

        artifact = summary["artifact"]
        self.assertEqual(artifact["schema"], "cloud.v1")
        self.assertTrue(Path(artifact["path"]).is_file())
        self.assertEqual(len(artifact["inputs"]), 1)

        manifest = Path(summary["manifest"])
        self.assertTrue(manifest.is_file())
        document = json.loads(manifest.read_text(encoding="utf-8"))
        self.assertEqual(document["stage"], "ingest")
        self.assertEqual(document["artifacts"][0]["sha256"], artifact["sha256"])

    def test_ingest_is_reproducible(self):
        first = ingest(self.source, self.root / "store_a")
        second = ingest(self.source, self.root / "store_b")
        self.assertEqual(first["artifact"]["sha256"], second["artifact"]["sha256"])

    def test_missing_file_raises(self):
        with self.assertRaises(FileNotFoundError):
            ingest(self.root / "absent.ply", self.root / "store")


if __name__ == "__main__":
    unittest.main()
