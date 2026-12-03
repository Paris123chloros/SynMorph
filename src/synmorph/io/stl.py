# SPDX-License-Identifier: AGPL-3.0-or-later
"""STL reader with vertex welding.

STL stores a triangle soup with no shared vertices, so topology only exists after a
consumer welds coincident points. Slicers do that weld with their own tolerance, which
means a mesh can be closed in memory and appear open to them, or the reverse. This
module reproduces the weld so the pipeline can measure the artifact it actually ships
rather than the object it held before writing (RES-0008).
"""

from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass
class RawMesh:
    """Minimal mesh surface: enough for topology measurement."""

    vertices: np.ndarray
    triangles: np.ndarray


def read_stl(path: str | Path, *, weld_decimals: int = 6) -> RawMesh:
    data = Path(path).read_bytes()
    if _looks_ascii(data):
        corners = _read_ascii(data)
    else:
        corners = _read_binary(data)
    if corners.size == 0:
        raise ValueError(f"no triangles found in {path}")
    return _weld(corners, weld_decimals)


def _looks_ascii(data: bytes) -> bool:
    head = data[:1024].lstrip()
    return head[:5].lower() == b"solid" and b"facet" in head


def _read_binary(data: bytes) -> np.ndarray:
    if len(data) < 84:
        raise ValueError("truncated binary STL header")
    count = struct.unpack_from("<I", data, 80)[0]
    expected = 84 + count * 50
    if len(data) < expected:
        raise ValueError(f"truncated binary STL: expected {expected} bytes, found {len(data)}")
    records = np.frombuffer(data, dtype=np.uint8, count=count * 50, offset=84).reshape(count, 50)
    # Bytes 12..48 hold the nine corner coordinates; the leading normal is ignored.
    floats = records[:, 12:48].copy().view("<f4").reshape(count, 9)
    return floats.reshape(count, 3, 3).astype(np.float64)


def _read_ascii(data: bytes) -> np.ndarray:
    corners = []
    current = []
    for line in data.decode("ascii", "replace").splitlines():
        parts = line.split()
        if len(parts) == 4 and parts[0] == "vertex":
            current.append([float(parts[1]), float(parts[2]), float(parts[3])])
            if len(current) == 3:
                corners.append(current)
                current = []
    return np.asarray(corners, dtype=np.float64)


def _weld(corners: np.ndarray, decimals: int) -> RawMesh:
    flat = corners.reshape(-1, 3)
    rounded = np.round(flat, decimals)
    unique, inverse = np.unique(rounded, axis=0, return_inverse=True)
    return RawMesh(vertices=unique, triangles=inverse.reshape(-1, 3).astype(np.int64))
