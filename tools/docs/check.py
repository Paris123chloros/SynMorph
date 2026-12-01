#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Documentation integrity checker for SynMorph.

Standard library only. Implements the checks described in AGENTS.md section 11.

    python tools/docs/check.py

Exit code 0 when no errors were found (warnings are allowed), 1 otherwise.
"""

from __future__ import annotations

import datetime as dt
import fnmatch
import re
import sys
from collections import Counter
from pathlib import Path

SKIP_DIRS = {
    ".git",
    ".hg",
    ".svn",
    "scratch",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    "build",
    "dist",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
}

ID_PATTERN = r"(?:REQ|ARCH|COMP|RES|SEC|TASK|BUG|TEST|BENCH|HIST|Q|RISK)-\d{4}"
ID_RE = re.compile(r"\b" + ID_PATTERN + r"\b")
ID_FULL_RE = re.compile(r"^" + ID_PATTERN + r"$")
ROW_RE = re.compile(r"^\|\s*(" + ID_PATTERN + r")\s*\|")
ANCHOR_RE = re.compile(r'<a\s+id="([^"]+)"\s*>\s*</a>', re.IGNORECASE)
ANCHOR_KEY_RE = re.compile(
    r"^(?:req|arch|comp|res|sec|task|bug|test|bench|hist|q|risk)-\d{4}$", re.IGNORECASE
)
FENCE_RE = re.compile(r"^[ \t]*```[^\n]*\n.*?^[ \t]*```[ \t]*$", re.DOTALL | re.MULTILINE)
YAML_RE = re.compile(r"^[ \t]*```yaml[ \t]*\n(.*?)^[ \t]*```[ \t]*$", re.DOTALL | re.MULTILINE)
LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")
HEADING_RE = re.compile(r"^#{1,6}\s+(.+?)\s*$", re.MULTILINE)
ACTIVE_RE = re.compile(
    r"<!--\s*ACTIVE:BEGIN\s*-->(.*?)<!--\s*ACTIVE:END\s*-->", re.DOTALL
)

STALE_DAYS = 30

# The document set table in AGENTS.md section 6 is the single source of truth for
# budgets. These patterns read it; no limit is hardcoded here.
TABLE_ROW_RE = re.compile(r"^\|\s*`([^`]+)`\s*\|(.+)$")
LINES_RE = re.compile(r"(\d+)\s+lines\b")
ROWS_RE = re.compile(r"(\d+)\s+active rows\b")
ENTRIES_RE = re.compile(r"(\d+)\s+entries per file\b")
FILES_RE = re.compile(r"(\d+)\s+files\b")

TASK_STATUSES = {
    "proposed",
    "research-required",
    "approved",
    "in-progress",
    "blocked",
    "implemented",
    "validated",
    "completed",
    "deferred",
    "rejected",
    "superseded",
}

SECRET_PATTERNS = [
    (re.compile(r"AKIA[0-9A-Z]{16}"), "AWS access key id"),
    (re.compile(r"ghp_[A-Za-z0-9]{36}"), "GitHub personal access token"),
    (re.compile(r"github_pat_[A-Za-z0-9_]{22,}"), "GitHub fine-grained token"),
    (re.compile(r"sk-[A-Za-z0-9]{24,}"), "OpenAI-style API key"),
    (re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----"), "private key block"),
    (
        re.compile(
            r"(?i)(?:api[_-]?key|secret|passwd|password|token)\s*[:=]\s*['\"]?[A-Za-z0-9/+_-]{16,}"
        ),
        "credential-like assignment",
    ),
]

USER_PATH_RE = re.compile(r"[A-Za-z]:\\\\?Users\\\\?|/home/[A-Za-z0-9_.-]+/|/Users/[A-Za-z0-9_.-]+/")


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def err(self, where: str, msg: str) -> None:
        self.errors.append(f"{where}: {msg}")

    def warn(self, where: str, msg: str) -> None:
        self.warnings.append(f"{where}: {msg}")


def slug(text: str) -> str:
    out = text.strip().lower()
    out = re.sub(r"[`*_\[\]()#.!?'\",:;]", "", out)
    out = re.sub(r"[^a-z0-9 \-]", "", out)
    return re.sub(r"\s+", "-", out).strip("-")


def parse_kv(lines) -> dict:
    """Parse the small YAML subset used in front matter and metadata blocks."""
    out: dict = {}
    for line in lines:
        if not line.strip() or line.lstrip().startswith("#") or ":" not in line:
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip()
        if not key:
            continue
        if value in ("", "null", "~"):
            out[key] = None
        elif value.startswith("[") and value.endswith("]"):
            inner = value[1:-1].strip()
            if inner:
                out[key] = [v.strip().strip("\"'") for v in inner.split(",") if v.strip()]
            else:
                out[key] = []
        else:
            out[key] = value.strip("\"'")
    return out


def split_front_matter(text: str):
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text
    for i in range(1, len(lines)):
        if lines[i].strip() in ("---", "..."):
            return parse_kv(lines[1:i]), "\n".join(lines[i + 1 :])
    return {}, text


def row_cells(line: str) -> list:
    return [c.strip() for c in line.strip().strip("|").split("|")]


class Doc:
    def __init__(self, path: Path, rel: str) -> None:
        self.path = path
        self.rel = rel
        self.text = path.read_text(encoding="utf-8", errors="replace")
        self.line_count = len(self.text.splitlines())
        self.front, self.body = split_front_matter(self.text)
        self.metas = [parse_kv(b.splitlines()) for b in YAML_RE.findall(self.text)]
        self.prose = FENCE_RE.sub("", self.body)
        self.anchors = [
            a.upper() for a in ANCHOR_RE.findall(self.text) if ANCHOR_KEY_RE.match(a)
        ]
        self.slugs = {slug(h) for h in HEADING_RE.findall(self.prose)}
        self.rows: list = []
        for line in self.prose.splitlines():
            m = ROW_RE.match(line)
            if m:
                self.rows.append((m.group(1), row_cells(line)))

    def refs(self) -> set:
        found = set(t.upper() for t in ID_RE.findall(self.prose))
        for meta in self.metas:
            for value in meta.values():
                items = value if isinstance(value, list) else [value]
                for item in items:
                    if isinstance(item, str):
                        found.update(t.upper() for t in ID_RE.findall(item))
        return found


def collect(root: Path) -> list:
    docs = []
    for path in sorted(root.rglob("*.md")):
        rel = path.relative_to(root).as_posix()
        if any(part in SKIP_DIRS for part in Path(rel).parts):
            continue
        docs.append(Doc(path, rel))
    return docs


def check_duplicates(docs, report: Report) -> None:
    seen_id: dict = {}
    for doc in docs:
        counts = Counter(doc.anchors)
        for anchor, n in counts.items():
            if n > 1:
                report.err(doc.rel, f"anchor defined {n} times: {anchor}")
        fid = doc.front.get("id")
        if isinstance(fid, str) and ID_FULL_RE.match(fid.upper()):
            key = fid.upper()
            if key in seen_id:
                report.err(doc.rel, f"id {key} already defined in {seen_id[key]}")
            else:
                seen_id[key] = doc.rel
        for meta in doc.metas:
            mid = meta.get("id")
            if isinstance(mid, str) and ID_FULL_RE.match(mid.upper()):
                key = mid.upper()
                if key in seen_id and seen_id[key] != doc.rel:
                    report.err(doc.rel, f"id {key} already defined in {seen_id[key]}")
                seen_id.setdefault(key, doc.rel)


def defined_ids(docs) -> set:
    known = set()
    for doc in docs:
        known.update(doc.anchors)
        fid = doc.front.get("id")
        if isinstance(fid, str) and ID_FULL_RE.match(fid.upper()):
            known.add(fid.upper())
        for meta in doc.metas:
            mid = meta.get("id")
            if isinstance(mid, str) and ID_FULL_RE.match(mid.upper()):
                known.add(mid.upper())
        known.update(rid.upper() for rid, _ in doc.rows)
    return known


def check_references(docs, known, report: Report) -> None:
    for doc in docs:
        for token in sorted(doc.refs()):
            if token not in known:
                report.err(doc.rel, f"reference to undefined identifier: {token}")


def check_links(docs, report: Report) -> None:
    by_rel = {d.rel: d for d in docs}
    for doc in docs:
        for target in LINK_RE.findall(doc.prose):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                if target.startswith("#"):
                    anchor = target[1:].lower()
                    if anchor and anchor not in doc.slugs and anchor.upper() not in doc.anchors:
                        report.err(doc.rel, f"broken same-file anchor: {target}")
                continue
            path_part, _, anchor = target.partition("#")
            resolved = (doc.path.parent / path_part).resolve()
            if not resolved.exists():
                report.err(doc.rel, f"broken link target: {target}")
                continue
            rel_posix = next(
                (key for key, candidate in by_rel.items() if candidate.path.resolve() == resolved),
                None,
            )
            if anchor and rel_posix:
                target_doc = by_rel[rel_posix]
                if (
                    anchor.lower() not in target_doc.slugs
                    and anchor.upper() not in target_doc.anchors
                ):
                    report.err(doc.rel, f"broken anchor: {target}")


def parse_budgets(text: str):
    """Read the document set table in AGENTS.md section 6.

    Returns (line_budgets, active_rows, shard_entries). A document without a row gets no
    budget and is reported as sprawl, so a new file cannot be added without declaring one.
    """
    line_budgets: dict = {}
    active_rows = None
    shard_entries = None
    file_ceiling = None
    for line in text.splitlines():
        match = TABLE_ROW_RE.match(line)
        if not match:
            continue
        doc = match.group(1).strip()
        cells = [c.strip() for c in match.group(2).strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        budget_cell = cells[-1]
        found = LINES_RE.search(budget_cell)
        if found:
            line_budgets[doc] = int(found.group(1))
        found = ROWS_RE.search(budget_cell)
        if found:
            active_rows = int(found.group(1))
        found = ENTRIES_RE.search(budget_cell)
        if found:
            shard_entries = int(found.group(1))
        found = FILES_RE.search(budget_cell)
        if found:
            file_ceiling = int(found.group(1))
    return line_budgets, active_rows, shard_entries, file_ceiling


def budget_for(line_budgets: dict, rel: str):
    """Exact row first, then any wildcard row that matches the path."""
    if rel in line_budgets:
        return line_budgets[rel]
    for key, value in line_budgets.items():
        if "*" in key and fnmatch.fnmatch(rel, key):
            return value
    return None


def check_budgets(docs, line_budgets, shard_entries, report: Report) -> None:
    for doc in docs:
        if doc.rel.startswith("history/"):
            if shard_entries is not None:
                entries = sum(1 for anchor in doc.anchors if anchor.startswith("HIST-"))
                if entries > shard_entries:
                    report.err(doc.rel, f"{entries} entries exceeds budget of {shard_entries}")
            continue
        budget = budget_for(line_budgets, doc.rel)
        if budget is None:
            report.err(doc.rel, "no budget row in the AGENTS.md document set table")
            continue
        if doc.line_count > budget:
            report.err(doc.rel, f"{doc.line_count} lines exceeds budget of {budget}")


def check_active_rows(doc: Doc, today: dt.date, report: Report, row_budget) -> None:
    match = ACTIVE_RE.search(doc.body)
    if not match:
        report.err(doc.rel, "missing ACTIVE:BEGIN / ACTIVE:END markers")
        return
    rows = []
    for line in match.group(1).splitlines():
        m = ROW_RE.match(line)
        if m:
            rows.append((m.group(1), row_cells(line)))
    if row_budget is not None and len(rows) > row_budget:
        report.err(doc.rel, f"{len(rows)} active rows exceeds budget of {row_budget}")
    for rid, cells in rows:
        if len(cells) < 6:
            report.err(doc.rel, f"{rid} row needs 6 columns, found {len(cells)}")
            continue
        status = cells[2]
        if status not in TASK_STATUSES:
            report.err(doc.rel, f"{rid} has unknown status '{status}'")
        updated = cells[4]
        try:
            when = dt.date.fromisoformat(updated)
        except ValueError:
            report.err(doc.rel, f"{rid} has unparseable date '{updated}'")
            continue
        if status in ("in-progress", "blocked") and (today - when).days > STALE_DAYS:
            report.warn(doc.rel, f"{rid} is '{status}' but not updated in {(today - when).days} days")


def check_history_rows(doc: Doc, report: Report) -> None:
    for rid, cells in doc.rows:
        if not rid.upper().startswith("HIST-"):
            continue
        others = [
            t.upper()
            for cell in cells
            for t in ID_RE.findall(cell)
            if t.upper() != rid.upper()
        ]
        if not others:
            report.err(doc.rel, f"{rid} does not reference any other identifier")


def check_docs_listed(docs, line_budgets, report: Report) -> None:
    agents = next((d for d in docs if d.rel == "AGENTS.md"), None)
    if agents is None:
        report.err("AGENTS.md", "missing")
        return
    patterns = [key for key in line_budgets if "*" in key]
    for doc in docs:
        if not doc.rel.startswith("docs/"):
            continue
        if doc.rel in agents.text:
            continue
        if any(fnmatch.fnmatch(doc.rel, pattern) for pattern in patterns):
            continue
        report.err(doc.rel, "not listed in the AGENTS.md document set")


def check_secrets(paths, report: Report) -> None:
    for path, rel in paths:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for pattern, label in SECRET_PATTERNS:
            if pattern.search(text):
                report.err(rel, f"possible secret ({label})")
        if rel != "tools/docs/check.py" and rel != "AGENTS.md":
            if USER_PATH_RE.search(text):
                report.warn(rel, "contains a possible personal filesystem path")


def closure_definitions(docs) -> set:
    """Identifiers defined by the Closes column of a history index table."""
    found: set = set()
    for doc in docs:
        closes_col = None
        for line in doc.prose.splitlines():
            stripped = line.strip()
            if not stripped.startswith("|"):
                closes_col = None
                continue
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if closes_col is None:
                if cells and cells[0] == "ID" and "Closes" in cells:
                    closes_col = cells.index("Closes")
                continue
            if closes_col < len(cells):
                found.update(t.upper() for t in ID_RE.findall(cells[closes_col]))
    return found


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    if len(sys.argv) > 1:
        root = Path(sys.argv[1]).resolve()

    report = Report()
    docs = collect(root)
    today = dt.date.today()

    agents = next((d for d in docs if d.rel == "AGENTS.md"), None)
    if agents is None:
        report.err("AGENTS.md", "missing")
    line_budgets, row_budget, shard_entries, file_ceiling = parse_budgets(
        agents.text if agents else ""
    )
    if not line_budgets:
        report.err("AGENTS.md", "could not parse the document set table in section 6")

    check_duplicates(docs, report)
    known = defined_ids(docs) | closure_definitions(docs)
    check_references(docs, known, report)
    check_links(docs, report)
    if line_budgets:
        check_budgets(docs, line_budgets, shard_entries, report)
        if file_ceiling is not None and len(docs) > file_ceiling:
            report.err("repository", f"{len(docs)} markdown files exceeds ceiling of {file_ceiling}")

    work = next((d for d in docs if d.rel == "remaining_dev_work.md"), None)
    if work is not None:
        check_active_rows(work, today, report, row_budget)

    history = next((d for d in docs if d.rel == "development_history.md"), None)
    if history is not None:
        check_history_rows(history, report)

    check_docs_listed(docs, line_budgets, report)

    candidates = [(d.path, d.rel) for d in docs]
    for extra in (".gitignore", ".env.example"):
        path = root / extra
        if path.exists():
            candidates.append((path, extra))
    check_secrets(candidates, report)

    for message in report.errors:
        print(f"ERROR {message}")
    for message in report.warnings:
        print(f"WARN  {message}")

    print()
    print(f"files checked: {len(docs)}")
    print(f"identifiers defined: {len(known)}")
    print(f"errors: {len(report.errors)}  warnings: {len(report.warnings)}")
    return 1 if report.errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
