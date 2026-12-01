# SPDX-License-Identifier: AGPL-3.0-or-later
"""Quality assessment over a loaded cloud.

These are the measurements that need no reference geometry, so they run on every
ingest rather than only during benchmarking. Anything that needs ground truth
belongs to BENCH, not here.
"""

from __future__ import annotations

from synmorph.io.ply import Cloud
from synmorph.io.units import guess_units

CHROMA_THRESHOLD = 10
CHROMA_SAMPLES = 5000


def chroma_fraction(cloud: Cloud) -> float | None:
    """Fraction of sampled vertices whose colour channels differ meaningfully.

    A value near zero means the colour channel is a luminance signal rather than
    visible colour, which is what RES-0003 measured on scanner exports.
    """
    if cloud.colors is None or cloud.points == 0:
        return None
    step = max(1, cloud.points // CHROMA_SAMPLES)
    coloured = 0
    total = 0
    for i in range(0, cloud.points, step):
        base = 3 * i
        red = cloud.colors[base]
        green = cloud.colors[base + 1]
        blue = cloud.colors[base + 2]
        total += 1
        if max(red, green, blue) - min(red, green, blue) > CHROMA_THRESHOLD:
            coloured += 1
    return round(coloured / total, 4) if total else None


def summarise(cloud: Cloud) -> dict:
    low, high = cloud.bounds()
    extents = tuple(round(high[i] - low[i], 4) for i in range(3))
    units = guess_units(max(extents))
    return {
        "points": cloud.points,
        "source_vertices": cloud.source_vertices,
        "stride": cloud.stride,
        "decimated": cloud.stride > 1,
        "bounds_min": [round(value, 4) for value in low],
        "bounds_max": [round(value, 4) for value in high],
        "extents": list(extents),
        "largest_extent": max(extents),
        "units": units.to_dict(),
        "has_normals": cloud.normals is not None,
        "has_colors": cloud.colors is not None,
        "chroma_fraction": chroma_fraction(cloud),
    }
