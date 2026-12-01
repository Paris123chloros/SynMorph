# SPDX-License-Identifier: AGPL-3.0-or-later
"""PLY reader for scanner exports.

Supports PLY 1.0 in ``ascii``, ``binary_little_endian`` and ``binary_big_endian``
with scalar vertex properties, which is the layout the vendor tool emits
(RES-0001: float64 xyz, uint8 rgb, float64 normals, 51 bytes per vertex).

List properties (faces) are rejected rather than silently ignored: a caller that
expects geometry and receives a surface it did not read is worse off than one that
receives an error.

Coordinates are converted to float32 on read. At millimetre scale with a 250 mm
object, float32 resolves about 1.5e-5 mm, far below any tolerance in REQ-0001, and
it halves the memory of a multi-million point cloud.
"""

from __future__ import annotations

import struct
import sys
from array import array
from dataclasses import dataclass, field
from pathlib import Path

PLY_TYPES = {
    "char": "b",
    "int8": "b",
    "uchar": "B",
    "uint8": "B",
    "short": "h",
    "int16": "h",
    "ushort": "H",
    "uint16": "H",
    "int": "i",
    "int32": "i",
    "uint": "I",
    "uint32": "I",
    "float": "f",
    "float32": "f",
    "double": "d",
    "float64": "d",
}

FORMATS = ("ascii", "binary_little_endian", "binary_big_endian")


class PlyError(ValueError):
    """Raised when a file is not a PLY this reader can interpret."""


@dataclass
class Element:
    name: str
    count: int
    properties: list = field(default_factory=list)


@dataclass(frozen=True)
class Header:
    format: str
    elements: tuple
    data_offset: int


@dataclass
class Cloud:
    """Point cloud held as flat float32/uint8 arrays."""

    positions: array
    normals: array | None
    colors: array | None
    source_vertices: int
    stride: int

    @property
    def points(self) -> int:
        return len(self.positions) // 3

    def bounds(self) -> tuple:
        xs = self.positions[0::3]
        ys = self.positions[1::3]
        zs = self.positions[2::3]
        return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))

    def extents(self) -> tuple:
        low, high = self.bounds()
        return tuple(high[i] - low[i] for i in range(3))


def parse_header(data: bytes) -> Header:
    marker = data.find(b"end_header")
    if marker < 0:
        raise PlyError("missing end_header: not a PLY file")
    newline = data.find(b"\n", marker)
    if newline < 0:
        raise PlyError("truncated header")
    text = data[:newline].decode("ascii", "replace")
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines or lines[0] != "ply":
        raise PlyError("first line must be 'ply'")

    fmt = None
    elements: list = []
    current: Element | None = None
    for line in lines[1:]:
        parts = line.split()
        key = parts[0]
        if key == "end_header":
            break
        if key == "format":
            if len(parts) < 2:
                raise PlyError("malformed format line")
            fmt = parts[1]
        elif key == "element":
            if len(parts) < 3:
                raise PlyError(f"malformed element line: {line}")
            current = Element(parts[1], int(parts[2]), [])
            elements.append(current)
        elif key == "property":
            if len(parts) != 3:
                raise PlyError(f"list properties are not supported: {line}")
            if current is None:
                raise PlyError("property declared outside any element")
            name, ptype = parts[2], parts[1]
            if ptype not in PLY_TYPES:
                raise PlyError(f"unsupported property type: {ptype}")
            current.properties.append((name, ptype))
        elif key in ("comment", "obj_info"):
            continue
        else:
            raise PlyError(f"unrecognised header line: {line}")

    if fmt is None:
        raise PlyError("missing format line")
    if fmt not in FORMATS:
        raise PlyError(f"unsupported format: {fmt}")
    if not elements:
        raise PlyError("no elements declared")
    return Header(fmt, tuple(elements), newline + 1)


def read_cloud(
    path: str | Path,
    *,
    max_points: int | None = None,
    stride: int = 1,
) -> Cloud:
    """Read vertex data from a PLY file.

    ``max_points`` raises the stride until the sample fits, which keeps a 9 million
    point export usable in a viewer or a test without touching the source file.
    """
    data = Path(path).read_bytes()
    header = parse_header(data)

    vertex = header.elements[0]
    if vertex.name != "vertex":
        raise PlyError("first element must be 'vertex'")

    names = [name for name, _ in vertex.properties]
    for required in ("x", "y", "z"):
        if required not in names:
            raise PlyError(f"missing vertex property: {required}")

    count = vertex.count
    step = max(1, int(stride))
    if max_points is not None and count // step > max_points:
        step = max(step, -(-count // max_points))

    index = {name: i for i, (name, _) in enumerate(vertex.properties)}
    has_normals = all(key in index for key in ("nx", "ny", "nz"))
    has_colors = all(key in index for key in ("red", "green", "blue"))

    if header.format == "ascii":
        positions, normals, colors = _read_ascii(
            data, header, vertex, index, step, has_normals, has_colors
        )
    else:
        positions, normals, colors = _read_binary(
            data, header, vertex, index, step, has_normals, has_colors
        )

    return Cloud(positions, normals, colors, count, step)


def _read_binary(data, header, vertex, index, step, has_normals, has_colors):
    prefix = "<" if header.format == "binary_little_endian" else ">"
    fmt = prefix + "".join(PLY_TYPES[ptype] for _, ptype in vertex.properties)
    size = struct.calcsize(fmt)
    needed = header.data_offset + vertex.count * size
    if len(data) < needed:
        raise PlyError(
            f"truncated vertex data: header implies {needed} bytes, file has {len(data)}"
        )

    positions = array("f")
    normals = array("f") if has_normals else None
    colors = array("B") if has_colors else None

    ix, iy, iz = index["x"], index["y"], index["z"]
    inx, iny, inz = index.get("nx"), index.get("ny"), index.get("nz")
    ir, ig, ib = index.get("red"), index.get("green"), index.get("blue")

    unpack = struct.Struct(fmt).unpack_from
    base = header.data_offset
    for k in range(0, vertex.count, step):
        values = unpack(data, base + k * size)
        positions.append(values[ix])
        positions.append(values[iy])
        positions.append(values[iz])
        if normals is not None:
            normals.append(values[inx])
            normals.append(values[iny])
            normals.append(values[inz])
        if colors is not None:
            colors.append(values[ir])
            colors.append(values[ig])
            colors.append(values[ib])

    return positions, normals, colors


def _read_ascii(data, header, vertex, index, step, has_normals, has_colors):
    text = data[header.data_offset:].decode("ascii", "replace")
    lines = text.splitlines()
    if len(lines) < vertex.count:
        raise PlyError(
            f"truncated ascii vertex data: header implies {vertex.count} rows, file has {len(lines)}"
        )

    positions = array("f")
    normals = array("f") if has_normals else None
    colors = array("B") if has_colors else None

    ix, iy, iz = index["x"], index["y"], index["z"]
    inx, iny, inz = index.get("nx"), index.get("ny"), index.get("nz")
    ir, ig, ib = index.get("red"), index.get("green"), index.get("blue")

    for k in range(0, vertex.count, step):
        values = lines[k].split()
        positions.append(float(values[ix]))
        positions.append(float(values[iy]))
        positions.append(float(values[iz]))
        if normals is not None:
            normals.append(float(values[inx]))
            normals.append(float(values[iny]))
            normals.append(float(values[inz]))
        if colors is not None:
            colors.append(int(float(values[ir])))
            colors.append(int(float(values[ig])))
            colors.append(int(float(values[ib])))

    return positions, normals, colors


def native_byteorder_is_little() -> bool:
    return sys.byteorder == "little"
