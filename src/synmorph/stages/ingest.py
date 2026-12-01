# SPDX-License-Identifier: AGPL-3.0-or-later
"""Ingest: read a scanner export and store it as an addressable artifact.

This is the first stage of the scanner-only pipeline. It parses the PLY, converts to
float32, measures what needs no reference geometry, and writes a ``cloud.v1``
artifact plus a run manifest. No rescaling is performed: unit inference is reported,
never applied (ARCH-0001).
"""

from __future__ import annotations

import struct
import sys
from pathlib import Path

from synmorph.core.artifacts import ArtifactStore, sha256_file
from synmorph.io.ply import Cloud, read_cloud
from synmorph.stages.qa import summarise

CLOUD_MAGIC = b"MHC1"
CLOUD_VERSION = 1
FLAG_NORMALS = 1
FLAG_COLORS = 2


def encode_cloud(cloud: Cloud) -> bytes:
    """Serialise a cloud into the ``cloud.v1`` container.

    Layout: magic (4) + version (uint32) + point count (uint32) + flags (uint8) +
    padding (3) + float32 xyz [+ float32 normals] [+ uint8 rgb].
    """
    if sys.byteorder != "little":
        raise RuntimeError("cloud.v1 is defined as little-endian")
    flags = 0
    if cloud.normals is not None:
        flags |= FLAG_NORMALS
    if cloud.colors is not None:
        flags |= FLAG_COLORS
    header = CLOUD_MAGIC + struct.pack("<IIB3x", CLOUD_VERSION, cloud.points, flags)
    body = cloud.positions.tobytes()
    if cloud.normals is not None:
        body += cloud.normals.tobytes()
    if cloud.colors is not None:
        body += cloud.colors.tobytes()
    return header + body


def decode_cloud(data: bytes) -> dict:
    """Parse the container header. Used by tests and by future stages."""
    if len(data) < 16 or data[:4] != CLOUD_MAGIC:
        raise ValueError("not a cloud.v1 container")
    version, points, flags = struct.unpack_from("<IIB", data, 4)
    return {
        "version": version,
        "points": points,
        "has_normals": bool(flags & FLAG_NORMALS),
        "has_colors": bool(flags & FLAG_COLORS),
    }


def ingest(
    path: str | Path,
    store_root: str | Path,
    *,
    max_points: int | None = None,
    stride: int = 1,
) -> dict:
    """Read ``path`` and record it in the artifact store. Returns the run summary."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(path)

    cloud = read_cloud(path, max_points=max_points, stride=stride)
    summary = summarise(cloud)

    store = ArtifactStore(store_root)
    payload = encode_cloud(cloud)
    digest = store.put_bytes(payload)

    artifact = {
        "kind": "cloud",
        "schema": "cloud.v1",
        "version": "1.0",
        "sha256": digest,
        "path": str(store.object_path(digest)),
        "producer": "stages.ingest",
        "inputs": [sha256_file(path)],
        "bytes": len(payload),
    }

    summary["source"] = str(path)
    summary["artifact"] = artifact
    manifest = store.write_manifest(
        "ingest",
        {
            "stage": "ingest",
            "inputs": [{"path": str(path), "sha256": artifact["inputs"][0]}],
            "parameters": {"max_points": max_points, "stride": stride},
            "measurements": summary,
            "artifacts": [artifact],
        },
    )
    summary["manifest"] = str(manifest)
    return summary
