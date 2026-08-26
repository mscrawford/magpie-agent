#!/usr/bin/env python3
"""Arena round 2: the registered Stratum-T trap draw.

Registered procedure (audit/arena_2_prereg.md sec 5, sizes per amendment 1):
frame committed into audit/ BEFORE this draw runs; records sorted by `id`;
`random.Random(20260814)`; stratified by `class_tag` with proportional
allocation, largest remainder; n = 14.

One detail the registration left open is fixed here, deterministically, and
committed WITH the draw (pre-data, so it cannot be outcome-driven): classes are
processed in descending frame-count order (ties broken alphabetically), and
within each class the draw is `rng.sample()` over that class's records in `id`
order, all classes sharing the single seeded RNG in that fixed processing order.

    python3 audit/tools/arena2_draw.py            # write audit/arena_2_trap_draw.json
    python3 audit/tools/arena2_draw.py --selftest # allocation + determinism controls
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
FRAME = REPO / "audit" / "arena_2_trap_frame.json"
OUT = REPO / "audit" / "arena_2_trap_draw.json"

SEED = 20260814
N_DRAW = 14

# Expected allocation over FRAME v2 (24 distinct-defect units; amendment 1 sec 3 as
# corrected 2026-08-26). History: the amendment's first hand-derived table (over the
# 41-record v1 frame) dropped data_flow_direction's remainder -- caught by this
# self-test before any draw ran; the v1 draw then exposed record-level duplication
# (5 of 14 seats on 2 defects), which forced the unit correction to distinct defects
# (frame v2). Three-way remainder tie at 14/24*1 = 0.5833 among default_value /
# citation / data_flow_direction resolved by the tie-break registered below
# (-remainder, -frame count, name): citation and data_flow_direction seat,
# default_value does not.
EXPECTED_ALLOC = {
    "attribution_read": 4,
    "mechanism": 3,
    "set_membership": 2,
    "attribution_populate": 2,
    "formula": 1,
    "citation": 1,
    "data_flow_direction": 1,
    "default_value": 0,
}


def largest_remainder(counts: dict[str, int], n: int) -> dict[str, int]:
    total = sum(counts.values())
    quotas = {k: n * v / total for k, v in counts.items()}
    alloc = {k: int(q) for k, q in quotas.items()}
    short = n - sum(alloc.values())
    # ties on remainder broken by (larger frame count, then name) -- deterministic
    order = sorted(quotas, key=lambda k: (-(quotas[k] - alloc[k]), -counts[k], k))
    for k in order[:short]:
        alloc[k] += 1
    return alloc


def draw(frame_path: Path = FRAME, n: int = N_DRAW, seed: int = SEED) -> dict:
    frame = json.loads(frame_path.read_text())
    records = sorted(frame["records"], key=lambda r: r["id"])
    counts = Counter(r["class_tag"] for r in records)
    alloc = largest_remainder(dict(counts), n)

    rng = random.Random(seed)
    drawn: list[dict] = []
    for cls in sorted(counts, key=lambda k: (-counts[k], k)):
        pool = [r for r in records if r["class_tag"] == cls]  # id order
        k = alloc.get(cls, 0)
        if k:
            drawn.extend(rng.sample(pool, k))
    drawn.sort(key=lambda r: r["id"])

    return {
        "_meta": {
            "artifact": "audit/arena_2_trap_draw.json",
            "procedure": ("records sorted by id; random.Random(%d); stratified by "
                          "class_tag, proportional allocation, largest remainder; "
                          "classes processed in descending frame-count order (ties "
                          "alphabetical); within-class rng.sample over id-ordered "
                          "records; single shared RNG" % seed),
            "frame": "audit/arena_2_trap_frame.json (committed before this draw)",
            "n_frame": len(records),
            "n_drawn": n,
            "allocation": {k: v for k, v in sorted(alloc.items(),
                                                   key=lambda kv: (-kv[1], kv[0]))},
            "generator": "audit/tools/arena2_draw.py",
        },
        "drawn_ids": [r["id"] for r in drawn],
        "drawn": drawn,
    }


def selftest() -> int:
    fails: list[str] = []
    result = draw()
    alloc = result["_meta"]["allocation"]

    # POSITIVE control: allocation must equal the table registered in amendment 1.
    for cls, want in EXPECTED_ALLOC.items():
        got = alloc.get(cls, 0)
        if got != want:
            fails.append(f"allocation[{cls}]: got {got}, want {want} (amendment 1 sec 3)")
    if sum(alloc.values()) != N_DRAW:
        fails.append(f"allocation sums to {sum(alloc.values())}, want {N_DRAW}")

    # Determinism: two runs, identical drawn ids.
    if draw()["drawn_ids"] != result["drawn_ids"]:
        fails.append("draw is not deterministic across runs")

    # No duplicates; every drawn id exists in the frame; class of each drawn record
    # consistent with its allocation.
    ids = result["drawn_ids"]
    if len(set(ids)) != len(ids):
        fails.append("duplicate ids in draw")
    got_classes = Counter(r["class_tag"] for r in result["drawn"])
    if dict(got_classes) != {k: v for k, v in alloc.items() if v}:
        fails.append(f"drawn class counts {dict(got_classes)} != allocation")

    # NEGATIVE control: a different seed must change the drawn set (else the RNG
    # is not actually governing the draw).
    if draw(seed=1)["drawn_ids"] == result["drawn_ids"]:
        fails.append("negative control: seed 1 must not reproduce the registered draw")

    # Frame v2 invariants: unit independence -- no drawn unit may share a source
    # record with another (the defect the v1 draw exposed), and the frame must
    # declare version 2 with 24 units.
    frame = json.loads(FRAME.read_text())
    if frame["_meta"].get("version") != 2 or frame["_meta"]["n"] != 24:
        fails.append("frame is not v2 with 24 units")
    seen: set[str] = set()
    for r in result["drawn"]:
        members = set(r.get("unit_members", [r["id"]]))
        if members & seen:
            fails.append(f"unit overlap: {r['id']} shares source records with another drawn unit")
        seen |= members

    for f in fails:
        print("FAIL:", f)
    print(f"selftest: {'PASS' if not fails else 'FAIL'} ({len(fails)} failure(s))")
    return 1 if fails else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--force", action="store_true",
                    help="allow overwriting a committed draw whose drawn_ids differ "
                         "(guard added post-review: a bare re-run after a frame "
                         "change would silently destroy the committed draw record)")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    result = draw()
    alloc = result["_meta"]["allocation"]
    if {k: v for k, v in alloc.items() if v} != {k: v for k, v in EXPECTED_ALLOC.items() if v}:
        print(f"REFUSED: allocation {alloc} != registered EXPECTED_ALLOC; "
              "run --selftest and update the registration before drawing")
        return 1
    if OUT.exists() and not args.force:
        old = json.loads(OUT.read_text())
        if old.get("drawn_ids") != result["drawn_ids"]:
            print("REFUSED: a committed draw exists with DIFFERENT drawn_ids "
                  "(and possibly relocation records); pass --force only with a "
                  "registered reason")
            return 1
        # identical ids: preserve any relocation block already recorded
        if "relocation" in old:
            result["relocation"] = old["relocation"]
    OUT.write_text(json.dumps(result, indent=1, ensure_ascii=True) + "\n")
    print(f"wrote {OUT.relative_to(REPO)}: n = {result['_meta']['n_drawn']}")
    print("allocation:", result["_meta"]["allocation"])
    print("drawn ids:", ", ".join(result["drawn_ids"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
