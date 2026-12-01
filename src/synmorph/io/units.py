# SPDX-License-Identifier: AGPL-3.0-or-later
"""Unit inference for imported geometry.

The pipeline never rescales silently (ARCH-0001). It reports what it inferred, how
confident it is, and why, and the caller decides whether to accept the reading.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class UnitGuess:
    units: str
    confidence: str
    rationale: str

    def to_dict(self) -> dict:
        return {"units": self.units, "confidence": self.confidence, "rationale": self.rationale}


def guess_units(max_extent: float) -> UnitGuess:
    """Infer the unit of a coordinate system from the size of a scanned object.

    Scanner exports are expected in millimetres (RES-0001); photogrammetry output is
    arbitrary until registered, so an ``unknown`` answer is a legitimate result and
    not a failure.
    """
    if max_extent <= 0:
        return UnitGuess("unknown", "none", "degenerate extent")
    if max_extent < 1.0:
        return UnitGuess(
            "m", "estimate", f"largest extent {max_extent:.4f} is plausible only in metres"
        )
    if max_extent <= 2000.0:
        return UnitGuess(
            "mm", "estimate", f"largest extent {max_extent:.2f} suggests millimetres"
        )
    return UnitGuess(
        "unknown", "none", f"largest extent {max_extent:.1f} is not a plausible object size"
    )
