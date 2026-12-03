# SPDX-License-Identifier: AGPL-3.0-or-later
"""Print the minimum context needed to work on one identifier.

This exists so that a fresh conversation costs a few thousand tokens instead of
re-reading a long thread. The repository is already the memory; this command points a
new session at the right parts of it.

Usage:
    python tools/context.py TASK-0014
    python tools/context.py ARCH-0012
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP = {".git", ".venv", "venv", "scratch", "runs", "node_modules", "__pycache__", "build", "dist"}

ID_PATTERN = r"(?:REQ|ARCH|COMP|RES|SEC|TASK|BUG|TEST|BENCH|HIST|Q|RISK)-\d{4}"
ID_RE = re.compile(r"\b" + ID_PATTERN + r"\b")
HEADING_RE = re.compile(r"^#{2,4}\s+(" + ID_PATTERN + r")\s*-\s*(.+?)\s*$")
ROW_RE = re.compile(r"^\|\s*(" + ID_PATTERN + r")\s*\|(.*)$")


def documents():
    for path in sorted(ROOT.rglob("*.md")):
        rel = path.relative_to(ROOT)
        if any(part in SKIP for part in rel.parts):
            continue
        yield rel.as_posix(), path.read_text(encoding="utf-8", errors="replace")


def collect():
    summaries: dict = {}
    rows: dict = {}
    for _rel, text in documents():
        for line in text.splitlines():
            heading = HEADING_RE.match(line)
            if heading:
                summaries.setdefault(heading.group(1), heading.group(2).strip())
                continue
            row = ROW_RE.match(line)
            if row:
                cells = [c.strip() for c in row.group(2).strip().strip("|").split("|")]
                if cells:
                    summaries.setdefault(row.group(1), cells[0])
                    rows[row.group(1)] = cells
    return summaries, rows


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    target = sys.argv[1].upper()

    summaries, rows = collect()
    if target not in summaries:
        print(f"{target}: not defined anywhere in the documentation set")
        return 1

    print(f"# Context for {target}\n")
    print(f"{target}: {summaries[target]}")
    if target in rows:
        print("\nFields: " + " | ".join(rows[target]))

    related = sorted(set(ID_RE.findall(" ".join(rows.get(target, [])))) - {target})
    if related:
        print("\n## Directly referenced\n")
        for item in related:
            print(f"- {item}: {summaries.get(item, 'undefined')}")

    history = []
    for rel, text in documents():
        if not rel.startswith("development_history.md") and not rel.startswith("history/"):
            continue
        for line in text.splitlines():
            if target in line and "HIST-" in line:
                history.append(line.strip())
    if history:
        print("\n## History\n")
        for line in history[-4:]:
            print(f"- {line}")

    print("\n## Read next\n")
    print("- AGENTS.md (router and invariants)")
    print("- the document that defines the identifiers above")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
