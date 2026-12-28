#!/usr/bin/env python3
"""Partition of the hand-written files into layers. tools/tree_fact_check.py takes its scan set
from it: the files in `framework` and `split` are the rules layer, which must hold no tree facts.
In the lean layout `framework` is the hub, the command files (`commands/`), the rule files
(`rules/`) and notes/README.md; `split` and `prose` are empty (the documentation corpus is gone);
`generated` is the index, built per checkout; and `preproc` is the R-side scripts and their tests,
listed so that nothing is unassigned but not scanned for tree facts.

Walks every documentation surface an answerer could open in this repository (all *.md outside the
skipped folders and dot folders), assigns each to exactly one layer by rule, and flags anything the
rules do not cover. The scan set is defined by what remains on disk, not by a removal list.

Layers:
  generated   - built per checkout by the status command (index/), never committed
  framework   - hand-written instructions: scanned for tree facts
  split       - a file whose general half is framework and specific half is not (none now)
  prose       - hand-written, tree-specific documentation (none now)
  excluded    - project files that are not instructions, and a user's own notes
  preproc     - the R-side scripts and their tests (not scanned)
  UNASSIGNED  - no rule matched: a decision is needed

    python3 magpie-agent/tools/partition.py [--json OUT] [--check]   (--check exits 1 on UNASSIGNED)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[1]

# top-level folders never walked (besides any dot folder): leftovers of older layouts in a user's checkout
SKIP_TOP = {"audit", "project", "session_logs", "scripts", "node_modules", "225a"}

RULES: list[tuple[str, str, str]] = [
    # (layer, regex on repo-relative posix path, why)
    ("excluded", r"^(README|CHANGELOG|DECISIONS)\.md$", "project-facing; not instructions"),
    ("framework", r"^AGENT\.md$", "the hub"),
    ("framework", r"^commands/[^/]+\.md$", "the command files: instructions like the hub, so scanned for tree facts"),
    ("framework", r"^rules/[^/]+\.md$", "the rule files, loaded by the hub before specific work; scanned for tree facts"),
    ("framework", r"^agent/helpers/session_startup\.md$", "the stub an old copy of the hub reaches; scanned for tree facts"),
    ("framework", r"^notes/README\.md$", "how personal notes work; no note is tracked (tools/notes.py keeps them per user)"),
    ("excluded", r"^notes/personal/", "a user's own notes, ignored by git; never part of the repository"),
    ("generated", r"^index/", "the generated index, built per checkout and ignored by git"),
    ("preproc", r"^preproc/", "the R-side scripts and their tests"),
]

def inventory(repo: Path) -> list[Path]:
    out: list[Path] = []
    for p in sorted(repo.rglob("*"), key=lambda p: p.as_posix()):
        if not p.is_file():
            continue
        rel = p.relative_to(repo)
        if rel.parts[0] in SKIP_TOP or any(part.startswith(".") for part in rel.parts):
            continue
        if p.suffix.lower() == ".md":
            out.append(rel)
    return out


def assign(rel: Path) -> tuple[str, str]:
    s = rel.as_posix()
    for layer, rx, why in RULES:
        if re.search(rx, s):
            return layer, why
    return "UNASSIGNED", "no rule"


def build(repo: Path) -> dict:
    rows = []
    for rel in inventory(repo):
        layer, why = assign(rel)
        rows.append({"file": rel.as_posix(), "layer": layer, "why": why,
                     "bytes": (repo / rel).stat().st_size})
    by_layer: dict[str, dict] = {}
    for r in rows:
        d = by_layer.setdefault(r["layer"], {"files": 0, "bytes": 0})
        d["files"] += 1
        d["bytes"] += r["bytes"]
    return {"rows": rows, "by_layer": by_layer,
            "unassigned": [r["file"] for r in rows if r["layer"] == "UNASSIGNED"]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    data = build(REPO)
    print("layer summary (files, KB):")
    for layer in ("generated", "framework", "split", "prose", "excluded", "preproc", "UNASSIGNED"):
        d = data["by_layer"].get(layer, {"files": 0, "bytes": 0})
        print(f"  {layer:10s} {d['files']:4d} {d['bytes'] / 1024:8.0f}")
    for layer in ("framework", "split", "excluded", "UNASSIGNED"):
        print(f"-- {layer}:")
        for r in data["rows"]:
            if r["layer"] == layer:
                print(f"   {r['file']} ({r['bytes'] // 1024} KB) - {r['why']}")
    if a.json:
        a.json.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    if a.check and data["unassigned"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
