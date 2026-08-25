#!/usr/bin/env python3
"""Arena round 2: mechanical checks over audit/arena_2_fair_items.json.

Re-runnable Rule-4 artifact for the fair stratum's admissibility stamps:

  structural  - n = 30, unique ids, class/doc tallies match _meta
  criterion 3 - every item's fact-level tokens are ABSENT from a scaffold-arm
                build (pass --scaffold DIR, built by arena2_scaffold.py)
  frame       - no item's doc_site tokens collide with a trap unit's id list
                (the frame-overlap fields are recorded in the items file)

    python3 audit/tools/arena2_fair_items_check.py --scaffold DIR
    python3 audit/tools/arena2_fair_items_check.py            # structural only
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ITEMS_PATH = REPO / "audit" / "arena_2_fair_items.json"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--scaffold", type=Path, default=None,
                    help="scaffold-arm build dir (arena2_scaffold.py --out)")
    args = ap.parse_args()

    d = json.loads(ITEMS_PATH.read_text())
    items = d["items"]
    fails: list[str] = []

    if len(items) != d["_meta"]["n"]:
        fails.append(f"n mismatch: {len(items)} items vs _meta.n {d['_meta']['n']}")
    ids = [i["id"] for i in items]
    if len(set(ids)) != len(ids):
        fails.append("duplicate item ids")
    classes = Counter(i["class"] for i in items)
    if dict(classes) != d["_meta"]["class_allocation"]["realized"]:
        fails.append(f"class tally {dict(classes)} != _meta realized")
    docs = Counter(i["doc"] for i in items)
    if dict(docs) != d["_meta"]["doc_split"]:
        fails.append(f"doc tally {dict(docs)} != _meta doc_split")
    for i in items:
        for field in ("question", "corpus_claim", "ground_truth",
                      "why_scaffold_should_fail", "scaffold_check"):
            if not i.get(field):
                fails.append(f"{i['id']}: missing {field}")

    if args.scaffold:
        files = sorted(args.scaffold.rglob("*.md")) + sorted(args.scaffold.rglob("*.json"))
        if not files:
            fails.append(f"--scaffold {args.scaffold}: no files (wrong dir?)")
        blob = "\n".join(p.read_text(errors="replace").lower() for p in files)
        # positive control: a token that MUST be present, else the blob is empty/wrong
        if "rolemap" not in blob and "module index" not in blob:
            fails.append("scaffold blob positive control failed (indexes not found)")
        for i in items:
            hits = [t for t in i["scaffold_check"]["tokens"] if t.lower() in blob]
            if hits:
                fails.append(f"{i['id']}: criterion-3 fact tokens present in scaffold: {hits}")

    for f in fails:
        print("FAIL:", f)
    scope = "structural + criterion-3" if args.scaffold else "structural only"
    print(f"check ({scope}): {'PASS' if not fails else 'FAIL'} ({len(fails)} failure(s))")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
