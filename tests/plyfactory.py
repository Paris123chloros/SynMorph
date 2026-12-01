# SPDX-License-Identifier: AGPL-3.0-or-later
"""Synthetic PLY files for tests.

Generated in code rather than committed, so no binary fixtures enter git.
"""

import struct


def make_binary_ply(points, colors=None, normals=None):
    count = len(points)
    lines = [
        "ply",
        "format binary_little_endian 1.0",
        f"element vertex {count}",
        "property double x",
        "property double y",
        "property double z",
    ]
    if colors is not None:
        lines += [
            "property uchar red",
            "property uchar green",
            "property uchar blue",
        ]
    if normals is not None:
        lines += [
            "property double nx",
            "property double ny",
            "property double nz",
        ]
    lines.append("end_header")
    header = ("\n".join(lines) + "\n").encode("ascii")

    fmt = "<3d"
    if colors is not None:
        fmt += "3B"
    if normals is not None:
        fmt += "3d"

    body = bytearray()
    for index in range(count):
        values = list(points[index])
        if colors is not None:
            values += list(colors[index])
        if normals is not None:
            values += list(normals[index])
        body += struct.pack(fmt, *values)
    return header + bytes(body)


def make_ascii_ply(points):
    lines = [
        "ply",
        "format ascii 1.0",
        f"element vertex {len(points)}",
        "property float x",
        "property float y",
        "property float z",
        "end_header",
    ]
    for x, y, z in points:
        lines.append(f"{x} {y} {z}")
    return ("\n".join(lines) + "\n").encode("ascii")


def sphere_points(count=1200, radius=10.0):
    """Points and outward normals on a sphere, generated deterministically."""
    import math

    step = math.pi * (1.0 + 5.0 ** 0.5)
    points = []
    normals = []
    for index in range(count):
        phi = math.acos(1.0 - 2.0 * (index + 0.5) / count)
        theta = step * index
        normal = (
            math.sin(phi) * math.cos(theta),
            math.sin(phi) * math.sin(theta),
            math.cos(phi),
        )
        normals.append(normal)
        points.append(tuple(radius * component for component in normal))
    return points, normals


CUBE_POINTS = [
    (0.0, 0.0, 0.0),
    (10.0, 0.0, 0.0),
    (0.0, 20.0, 0.0),
    (10.0, 20.0, 0.0),
    (0.0, 0.0, 5.0),
    (10.0, 0.0, 5.0),
    (0.0, 20.0, 5.0),
    (10.0, 20.0, 5.0),
]
