# SPDX-License-Identifier: AGPL-3.0-or-later
"""Run every automated check this repository expects before a commit.

Usage:
    python tools/verify.py

Runs the documentation integrity checker and the unit test suite, and exits
non-zero if either fails. Geometry tests skip themselves when NumPy and Open3D are
not installed, so this works both in a bare environment and in the project venv.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(label: str, args: list) -> bool:
    print(f"== {label}", flush=True)
    result = subprocess.run(args, cwd=ROOT, check=False)
    if result.returncode != 0:
        print(f"== {label}: FAILED", flush=True)
    return result.returncode == 0


def main() -> int:
    checks = [
        ("documentation", [sys.executable, "tools/docs/check.py"]),
        ("tests", [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."]),
    ]
    results = [run(label, args) for label, args in checks]
    if all(results):
        print("== all checks passed")
        return 0
    print("== checks failed")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
