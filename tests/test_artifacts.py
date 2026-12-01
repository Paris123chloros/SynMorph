# SPDX-License-Identifier: AGPL-3.0-or-later
import json
import tempfile
import unittest
from pathlib import Path

from synmorph.core.artifacts import ArtifactStore, sha256_bytes, sha256_file


class ArtifactStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.store = ArtifactStore(self.root / "store")

    def test_put_bytes_is_content_addressed(self):
        digest = self.store.put_bytes(b"hello")
        self.assertEqual(digest, sha256_bytes(b"hello"))
        self.assertTrue(self.store.object_path(digest).is_file())

    def test_put_bytes_is_idempotent(self):
        first = self.store.put_bytes(b"same payload")
        second = self.store.put_bytes(b"same payload")
        self.assertEqual(first, second)
        objects = [p for p in self.store.objects.rglob("*") if p.is_file()]
        self.assertEqual(len(objects), 1)

    def test_object_path_is_sharded(self):
        digest = sha256_bytes(b"x")
        path = self.store.object_path(digest)
        self.assertEqual(path.parent.name, digest[2:4])
        self.assertEqual(path.parent.parent.name, digest[:2])

    def test_put_file(self):
        source = self.root / "input.bin"
        source.write_bytes(b"payload")
        digest = self.store.put_file(source)
        self.assertEqual(digest, sha256_file(source))
        self.assertEqual(self.store.object_path(digest).read_bytes(), b"payload")

    def test_manifest_is_written_as_json(self):
        path = self.store.write_manifest("run", {"stage": "ingest"})
        document = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(document["stage"], "ingest")
        self.assertEqual(document["schema_api"], "1.0")
        self.assertIn("written_utc", document)

    def test_different_payloads_differ(self):
        self.assertNotEqual(self.store.put_bytes(b"a"), self.store.put_bytes(b"b"))


if __name__ == "__main__":
    unittest.main()
