# SPDX-License-Identifier: AGPL-3.0-or-later
"""Content-addressed artifact storage and run manifests.

Implements ARCH-0008: stages communicate only through artifacts, and every artifact
carries a schema identifier, a version, a content hash, the producing stage and the
hashes of its inputs. The digest is the address, so a write is idempotent and a run
can be reproduced from the manifest alone.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

SCHEMA_API = "1.0"
_CHUNK = 1 << 20


def utc_now() -> str:
    """Timestamp in UTC, second resolution, sortable."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(_CHUNK), b""):
            digest.update(block)
    return digest.hexdigest()


@dataclass(frozen=True)
class Artifact:
    """Immutable description of one produced object."""

    kind: str
    schema: str
    version: str
    digest: str
    path: str
    producer: str
    inputs: tuple = field(default_factory=tuple)

    def to_dict(self) -> dict:
        return {
            "kind": self.kind,
            "schema": self.schema,
            "version": self.version,
            "sha256": self.digest,
            "path": self.path,
            "producer": self.producer,
            "inputs": list(self.inputs),
        }


class ArtifactStore:
    """Filesystem content-addressed store rooted at ``root``."""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)
        self.objects = self.root / "objects"
        self.manifests = self.root / "manifests"
        self.objects.mkdir(parents=True, exist_ok=True)
        self.manifests.mkdir(parents=True, exist_ok=True)

    def object_path(self, digest: str) -> Path:
        return self.objects / digest[:2] / digest[2:4] / digest

    def put_bytes(self, data: bytes) -> str:
        digest = sha256_bytes(data)
        target = self.object_path(digest)
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            staging = target.with_name(target.name + ".tmp")
            staging.write_bytes(data)
            os.replace(staging, target)
        return digest

    def put_file(self, path: str | Path) -> str:
        path = Path(path)
        digest = sha256_file(path)
        target = self.object_path(digest)
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            staging = target.with_name(target.name + ".tmp")
            shutil.copyfile(path, staging)
            os.replace(staging, target)
        return digest

    def write_manifest(self, name: str, payload: dict) -> Path:
        document = dict(payload)
        document.setdefault("schema_api", SCHEMA_API)
        document.setdefault("written_utc", utc_now())
        document.setdefault("python", sys.version.split()[0])
        target = self.manifests / f"{name}.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(document, indent=2, sort_keys=True), encoding="utf-8")
        return target
