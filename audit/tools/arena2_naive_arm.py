#!/usr/bin/env python3
"""Arena round 2: build the NAIVE support arm (amendment 3, Mike's ask 2026-08-26).

naive arm = BUILD_ID + magpie_mirror/ and NOTHING else - no AGENT.md, no docs,
no scaffold indexes. The condition a colleague is in when they develop MAgPIE
without the agent project at all. A descriptive BASELINE arm: it joins no
support-contrast test and no abort read.

Construction is derivative, not a new extraction: the two sealed arms' mirrors
are byte-identical by construction (both extracted from the same pinned MAgPIE
commit; verified again here), so the naive arm copies the corpus arm's mirror.
Canary follows the seal scheme exactly: opaque `arena2-<tree_hash[:16]>`, no
arm name; the canary->arm mapping lives outside the arm.

    python3 audit/tools/arena2_naive_arm.py --build DIR   # DIR = arena2_seal.py --out dir
    python3 audit/tools/arena2_naive_arm.py --selftest
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import arena2_scaffold  # noqa: E402  (tree_hash)
from arena2_seal import flatten_mtimes  # noqa: E402


def mirror_digest(root: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_file():
            h.update(p.relative_to(root).as_posix().encode())
            h.update(p.read_bytes())
    return h.hexdigest()


def build(build_dir: Path) -> dict:
    corpus_mirror = build_dir / "corpus_arm" / "magpie_mirror"
    scaffold_mirror = build_dir / "scaffold_arm" / "magpie_mirror"
    if not corpus_mirror.is_dir() or not scaffold_mirror.is_dir():
        raise SystemExit(f"expected sealed arms with mirrors under {build_dir}")
    dc, ds = mirror_digest(corpus_mirror), mirror_digest(scaffold_mirror)
    if dc != ds:
        raise SystemExit("arms' mirrors DIFFER - the identity premise fails; rebuild via arena2_seal.py")

    arm = build_dir / "naive_arm"
    if arm.exists():
        shutil.rmtree(arm)
    shutil.copytree(corpus_mirror, arm / "magpie_mirror")
    pre_hash = arena2_scaffold.tree_hash(arm)
    canary = f"arena2-{pre_hash[:16]}"
    (arm / "BUILD_ID").write_text(canary + "\n")
    flatten_mtimes(arm)
    rec = {"arm": "naive", "canary_build_id": canary,
           "tree_hash_pre_canary": pre_hash,
           "mirror_digest": dc,
           "files": sum(1 for p in arm.rglob("*") if p.is_file())}
    for tok in ("naive", "corpus", "scaffold"):
        if tok in canary:
            raise SystemExit(f"canary not opaque: contains {tok!r}")
    (build_dir / "naive_manifest.json").write_text(json.dumps(rec, indent=1) + "\n")
    return rec


def selftest() -> int:
    import tempfile
    fails: list[str] = []
    with tempfile.TemporaryDirectory() as td:
        b = Path(td)
        for armname in ("corpus_arm", "scaffold_arm"):
            m = b / armname / "magpie_mirror" / "modules"
            m.mkdir(parents=True)
            (m / "a.gms").write_text("x =e= y;\n")
            (b / armname / "magpie_mirror" / "main.gms").write_text("* main\n")
        r1 = build(b)
        r2 = build(b)  # determinism: rebuild must reproduce the hash + canary
        if r1["tree_hash_pre_canary"] != r2["tree_hash_pre_canary"]:
            fails.append("rebuild changed the tree hash (non-deterministic)")
        if not r1["canary_build_id"].startswith("arena2-"):
            fails.append(f"canary scheme wrong: {r1['canary_build_id']}")
        naive = b / "naive_arm"
        extras = [p for p in naive.rglob("*") if p.is_file()
                  and "magpie_mirror" not in p.parts and p.name != "BUILD_ID"]
        if extras:
            fails.append(f"naive arm carries extra files: {extras}")
        # NEGATIVE control: differing mirrors must abort.
        (b / "scaffold_arm" / "magpie_mirror" / "extra.gms").write_text("z;\n")
        try:
            build(b)
            fails.append("differing mirrors did NOT abort")
        except SystemExit:
            pass
    for f in fails:
        print("FAIL:", f)
    print(f"selftest: {'PASS' if not fails else 'FAIL'} ({len(fails)} failure(s))")
    return 1 if fails else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--build", type=Path)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    if not args.build:
        print("need --build DIR (or --selftest)"); return 2
    rec = build(args.build)
    print(json.dumps(rec, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
