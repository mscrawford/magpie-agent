#!/usr/bin/env python3
"""Build the scaffold-v2 generated products from a MAgPIE tree.

    python3 gen/gams_index/build.py --out DIR [--gams-root ROOT] [--sha SHA]
                                            [--products switch_index,realization_index]
    python3 gen/gams_index/build.py --self-test
    python3 gen/gams_index/build.py --out DIR --compile [--gams gams]   # + compile_matrix
    python3 gen/gams_index/build.py --out DIR --input-columns           # + input_columns

Every product is written twice: `<name>.md` (what an answerer reads) and `<name>.json` (what a
checker reads), both headed by the MAgPIE SHA they were generated from. Output is deterministic
for a given tree (sorted walks, utf-8, no timestamps). --sha is required for archive-extracted
trees (no .git); for a checkout it defaults to `git rev-parse HEAD`. `--compile` and
`--input-columns` add the ENVIRONMENT-DEPENDENT products from ondemand.py (they need GAMS / the
downloaded input data); they are never in the default list and never gated (see gate.py).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))  # gen -> `import gams_index`

from gams_index import (anomalies, bounds, common, equations, goxygen, inputs, ondemand, realizations,  # noqa: E402
                        regen, rolemap, runscripts, sets, switches, symbols)

REPO = HERE.parents[2]
GAMS_DEFAULT = REPO.parent

PRODUCTS = {
    "realization_index": realizations,
    "switch_index": switches,
    "equation_index": equations,
    "goxygen_extract": goxygen,
    "declarations_index": symbols,
    "bounds_index": bounds,
    "sets_index": sets,
    "runscript_layer": runscripts,
    "input_inventory": inputs,
    "regenerated_at_run_start": regen,
    "role_map": rolemap,
    "anomaly_report": anomalies,  # last: consumes the products above via ctx
}


def magpie_sha(root: Path) -> str | None:
    if not (root / ".git").exists():
        return None
    try:
        return subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], check=True,
                              capture_output=True, text=True).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


FULL_TREE_FLOORS = {
    "realization_index": {"modules": 30},
    "switch_index": {"keys": 200},
    "equation_index": {"equations": 200},
    "goxygen_extract": {"doc_lines": 1000},
    "declarations_index": {"symbols": 1500},
    "bounds_index": {"bounds": 100},
    "sets_index": {"static": 200},
    "runscript_layer": {"scripts": 10},
    "input_inventory": {"listed": 100},
    "role_map": {"variables": 80},
}
FULL_TREE_FLOORS["regenerated_at_run_start"] = {"files": 1}
FULL_TREE_FLOORS["sets_index"]["members_total"] = 3000
MUST_BE_ZERO = {"declarations_index": ("census_missing", "parse_warnings")}
REQUIRED_PATHS = ("main.gms", "config/default.cfg", "core/sets.gms", "modules", "scripts/start_functions.R")
MAX_DROP = 0.10   # a floored count falling by more than this share since the previous build is a collapse


def structure_violations(root: Path) -> list[str]:
    """A complete checkout has these. Without one of them a product shrinks quietly instead of failing."""
    return [f"required path missing from the tree: {p}" for p in REQUIRED_PATHS if not (root / p).exists()]


def drop_violations(stats: dict, previous: dict | None) -> list[str]:
    """Counts that fell sharply since the previous build in the same directory. Absolute floors are
    coarse: a quarter of the symbols can vanish above them. A drop is the sharper signal."""
    v: list[str] = []
    for prod, floors in FULL_TREE_FLOORS.items():
        for key in floors:
            old = (previous or {}).get(prod, {}).get(key)
            new = stats.get(prod, {}).get(key)
            if isinstance(old, (int, float)) and old > 0 and isinstance(new, (int, float)) and new < old * (1 - MAX_DROP):
                v.append(f"{prod}.{key} fell from {old} to {new} since the previous build in this directory")
    return v


def expectation_violations(stats: dict) -> list[str]:
    """Floors for a COMPLETE MAgPIE checkout, set far below today's counts. They catch a product that
    collapsed (an empty role map, a parser that stopped early), not ordinary change in the model."""
    v: list[str] = []
    for prod, floors in FULL_TREE_FLOORS.items():
        if prod not in stats:
            v.append(f"{prod}: product not built")
            continue
        for key, floor in floors.items():
            got = stats[prod].get(key, 0)
            if got < floor:
                v.append(f"{prod}.{key} = {got} (floor {floor})")
    for prod, keys in MUST_BE_ZERO.items():
        for key in keys:
            got = stats.get(prod, {}).get(key, 0)
            if got:
                v.append(f"{prod}.{key} = {got} (must be 0)")
    return v


def _engine_dirs(agent_root: Path) -> list[Path]:
    try:
        return [rolemap.engine_dir(agent_root)]
    except RuntimeError:
        return []


def write_product(out: Path, name: str, sha: str | None, generator: str, data: dict, md_body: str) -> None:
    """One product = `<name>.md` (answerer-facing) + `<name>.json` (checker-facing), both SHA-headed.
    The build's full identity is in MANIFEST.json, not in the products (see common.header)."""
    (out / f"{name}.md").write_text(common.header(name, sha, generator) + md_body, encoding="utf-8")
    (out / f"{name}.json").write_text(
        json.dumps({"magpie_sha": sha, **data}, indent=1, sort_keys=True, default=str) + "\n",
        encoding="utf-8")


def _sha256(p: Path) -> str:
    import hashlib
    return hashlib.sha256(p.read_bytes()).hexdigest()


def input_block(inv: dict) -> dict:
    """What the build read from the input data: revision, counts, and a digest of every header it
    published (description, unit, origin), so that a re-downloaded file of the same name is noticed."""
    import hashlib
    digest = hashlib.sha256(json.dumps(inv.get("modules"), sort_keys=True, default=str).encode()).hexdigest()
    return {"revision": inv.get("input_revision"), "headers_digest": digest,
            **{k: inv.get("stats", {}).get(k) for k in ("listed", "present_on_disk", "with_origin")}}


def write_manifest(out: Path, sha: str | None, stats: dict, ctx: dict) -> None:
    """Written last, after every product including the on-demand ones. It lists only the files this
    build wrote: anything else in the directory is not vouched for. An index without MANIFEST.json is
    not usable: the freshness check reports it as missing."""
    written = sorted(set(ctx.get("_written", [])))
    man = {"magpie_sha": sha, "tree": common.BUILD_STAMP["tree"],
           "generator_version": common.BUILD_STAMP["generator_version"],
           "input": input_block(ctx.get("input_inventory") or {}),
           "stats": stats,
           "files": {name: _sha256(out / name) for name in written if (out / name).is_file()}}
    tmp = out / ".MANIFEST.json.tmp"          # by rename: a killed build must not leave half a manifest
    tmp.write_text(json.dumps(man, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(out / "MANIFEST.json")


def identity(root: Path, agent_root: Path | None = None) -> dict:
    """The three things an index is an index OF: the generator's own source, the content of the
    model tree (uncommitted changes included), and the input data on disk. Cheap: builds nothing."""
    tree = common.tree_state(root)
    return {"generator_version": common.generator_version(_engine_dirs(agent_root or REPO)),
            "content_hash": tree["content_hash"], "dirty_files": tree["dirty_files"],
            "input": input_block(inputs.build(root, common.active_realizations(root)))}


def check_index(out: Path, root: Path, agent_root: Path | None = None, ident: dict | None = None) -> tuple[str, str]:
    """(fresh | stale | missing, reason). Cheap: hashes the files the generators read, builds nothing."""
    mf = out / "MANIFEST.json"
    if not mf.is_file():
        return "missing", f"no MANIFEST.json in {out.name}/ (never built, or a build that did not finish)"
    try:
        man = json.loads(mf.read_text(encoding="utf-8"))
        if not isinstance(man, dict):
            raise ValueError
    except (OSError, ValueError):
        return "missing", f"MANIFEST.json in {out.name}/ cannot be read (a build that did not finish)"
    ident = ident or identity(root, agent_root)
    if man.get("generator_version") != ident["generator_version"]:
        return "stale", "the generator changed since this index was built"
    if man.get("tree", {}).get("content_hash") != ident["content_hash"]:
        return "stale", "the model tree changed since this index was built"
    if man.get("input") != ident["input"]:
        return "stale", "the input data on disk changed since this index was built"
    for name, digest in man.get("files", {}).items():
        f = out / name
        if not f.is_file() or _sha256(f) != digest:
            return "stale", f"{name} is missing or was altered after the build"
    listed = set(man.get("files", {})) | {"MANIFEST.json"}
    for f in sorted(out.iterdir()):               # a product of an earlier build must not pass as part of this one
        if f.name not in listed and not f.name.startswith("."):
            return "stale", f"{f.name} is in the index directory but was not written by this build"
    return "fresh", ""


def build_ctx(root: Path, out: Path, sha: str | None = None, products: list[str] | None = None,
              agent_root: Path | None = None) -> tuple[dict, dict, dict, str | None]:
    """Build the deterministic products; returns (stats, ctx, active, sha) so on-demand
    generators can consume the products just built."""
    out.mkdir(parents=True, exist_ok=True)
    sha = sha or magpie_sha(root)
    active = common.active_realizations(root)
    stats: dict[str, dict] = {}
    ctx: dict = {"agent_root": str(agent_root or REPO)}
    common.BUILD_STAMP = {"tree": common.tree_state(root),
                          "generator_version": common.generator_version(_engine_dirs(Path(ctx["agent_root"])))}
    stale = out / "MANIFEST.json"
    if stale.is_file():
        try:
            ctx["_previous_stats"] = json.loads(stale.read_text(encoding="utf-8")).get("stats")
        except ValueError:
            pass
        stale.unlink()   # a rebuild that fails half-way must not leave the old manifest vouching for it
        if products:
            print("note: a partial build (--products) removes the index manifest; the directory is not a "
                  "usable index until a full build is run", file=sys.stderr)
    for name in products or list(PRODUCTS):
        mod = PRODUCTS[name]
        takes_ctx = mod.build.__code__.co_argcount >= 3
        data = mod.build(root, active, ctx) if takes_ctx else mod.build(root, active)
        ctx[name] = data
        if name == "realization_index":
            ctx["dead_files"] = {d["file"] for d in data["dead_phase_files"]}
        write_product(out, name, sha, mod.__name__.split(".")[-1] + ".py", data, mod.render(data))
        ctx.setdefault("_written", []).extend([f"{name}.md", f"{name}.json"])
        stats[name] = data["stats"]
    if not products:   # a partial build is not an index
        write_manifest(out, sha, stats, ctx)
    return stats, ctx, active, sha


def build(root: Path, out: Path, sha: str | None = None, products: list[str] | None = None,
          agent_root: Path | None = None) -> dict:
    return build_ctx(root, out, sha, products, agent_root)[0]


ONDEMAND_NEEDS = ("realization_index", "sets_index", "regenerated_at_run_start")


def build_ondemand(root: Path, out: Path, ctx: dict, active: dict, sha: str | None,
                   compile_: bool = False, input_columns: bool = False, gams: str = "gams") -> dict:
    """The environment-dependent products; `ctx` must hold the deterministic products they read."""
    missing = [n for n in ONDEMAND_NEEDS if n not in ctx]
    if missing:
        raise SystemExit(f"on-demand products need the deterministic products {missing} in ctx - "
                         "build without --products first")
    stats: dict[str, dict] = {}
    if input_columns:
        data = ondemand.input_columns(root, active, ctx)
        write_product(out, "input_columns", sha, "ondemand.py", data, ondemand.render_input_columns(data))
        ctx.setdefault("_written", []).extend(["input_columns.md", "input_columns.json"])
        stats["input_columns"] = data["stats"]
    if compile_:
        data = ondemand.compile_matrix(root, active, ctx, gams=gams)
        write_product(out, "compile_matrix", sha, "ondemand.py", data, ondemand.render_compile(data))
        ctx.setdefault("_written", []).extend(["compile_matrix.md", "compile_matrix.json"])
        stats["compile_matrix"] = data["stats"]
    return stats


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--gams-root", type=Path, default=GAMS_DEFAULT)
    ap.add_argument("--sha")
    ap.add_argument("--agent-root", type=Path, default=REPO, help="magpie-agent tree (for the role-map checker)")
    ap.add_argument("--products", default=None, help="comma-separated subset of " + ",".join(PRODUCTS))
    ap.add_argument("--self-test", action="store_true", help="portable fixture checks; must pass on any tree")
    ap.add_argument("--self-test-pinned", action="store_true",
                    help="checks that hold only on the pinned MAgPIE commit; exit 4 if --gams-root is not at it")
    ap.add_argument("--compile", action="store_true", help="also build compile_matrix (needs GAMS; ~30 compiles)")
    ap.add_argument("--input-columns", action="store_true", help="also build input_columns (needs downloaded inputs)")
    ap.add_argument("--gams", default="gams", help="GAMS executable for --compile")
    ap.add_argument("--check", type=Path, metavar="DIR",
                    help="report whether the index in DIR is fresh for this tree: exit 0 fresh, 1 stale, 2 missing")
    ap.add_argument("--accept-drop", action="store_true",
                    help="accept counts that fell by more than a tenth since the previous build in --out")
    ap.add_argument("--expect", choices=("full", "none"), default="full",
                    help="full (default): fail with exit 3 if a product is below the floors of a complete "
                         "MAgPIE checkout; none: for partial trees and fixtures")
    a = ap.parse_args()
    if a.self_test or a.self_test_pinned:
        from gams_index import selftest
        rc = selftest.main() if a.self_test else 0
        return max(rc, selftest.main_pinned(a.gams_root.resolve())) if a.self_test_pinned else rc
    if a.check:
        status, why = check_index(a.check.resolve(), a.gams_root.resolve(), a.agent_root.resolve())
        print(status + (": " + why if why else ""))
        return {"fresh": 0, "stale": 1, "missing": 2}[status]
    if not a.out:
        ap.error("--out required")
    prods = a.products.split(",") if a.products else None
    root, out = a.gams_root.resolve(), a.out.resolve()
    if not (root / "config" / "default.cfg").is_file():
        print(f"no MAgPIE tree at --gams-root (config/default.cfg not found)", file=sys.stderr)
        return 2
    if a.expect == "full" and not a.sha and magpie_sha(root) is None:
        print("this tree has no git commit to stamp the index with; pass --sha (an archive of a known commit) "
              "or --expect none (a fixture)", file=sys.stderr)
        return 2
    stats, ctx, active, sha = build_ctx(root, out, a.sha, prods, a.agent_root.resolve())
    if a.compile or a.input_columns:
        stats.update(build_ondemand(root, out, ctx, active, sha, compile_=a.compile,
                                    input_columns=a.input_columns, gams=a.gams))
        if not prods:
            write_manifest(out, sha, stats, ctx)   # again, so the on-demand products are covered
    print(json.dumps(stats, indent=1))
    if a.expect == "full" and not prods:
        viol = structure_violations(root) + expectation_violations(stats)
        if not a.accept_drop:
            viol += drop_violations(stats, ctx.get("_previous_stats"))
        if viol:
            (out / "MANIFEST.json").unlink(missing_ok=True)   # do not let a collapsed index pass the freshness check
            print("BUILD REJECTED - below the floors of a complete MAgPIE checkout:", file=sys.stderr)
            for v in viol:
                print("  " + v, file=sys.stderr)
            return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
