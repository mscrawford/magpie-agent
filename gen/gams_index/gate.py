#!/usr/bin/env python3
"""gams_index.gate - the regeneration gate: rebuild the DETERMINISTIC products from a pinned MAgPIE
commit (git archive - no working-tree state, no downloaded inputs) and compare them byte-for-byte
with a products directory.

    python3 gen/gams_index/gate.py --magpie-ref <sha|ref> [--magpie-repo ..] [--agent-ref HEAD]
                                           --products-dir DIR
    python3 gen/gams_index/gate.py --magpie-ref <sha|ref>        # no products dir: build twice,
                                                                         # compare (self-consistency)
    python3 gen/gams_index/gate.py --self-test

Exit 1 on any DRIFT or MISSING file. Every product carries `magpie_sha=<sha>` in its header, so a
products directory built from another commit always drifts - intended: a products set is valid
only for the commit it names. The agent tree the role-map checker runs from is pinned the same
way (`--agent-ref`, git archive of this repo; `WORKTREE` uses the live checkout instead). The
on-demand products (compile_matrix, input_columns) are environment-dependent and are listed as
"not gated" when present.

--self-test (three controls):
  1. two archive builds at HEAD of the MAgPIE repo are byte-identical;
  2. SHUFFLED-WALK: `pathlib.Path.iterdir/glob/rglob` are patched to yield the filesystem's order
     REVERSED for one build - every generator sorts what it walks, so the products must not change.
     (Patched at the walk, not at the sorted outputs of common.module_dirs/sorted_files/gms_files:
     reversing a function's sorted result would test the sort, not the walk.) A product that changes
     here is a real order dependence: fix the generator. Limitation: role_map's checker runs as a
     subprocess and is outside the patch;
  3. MUTATION: one numeric `cfg$gms$s..` default in config/default.cfg is changed; switch_index and
     anomaly_report (A8 cfg-vs-code drift) MUST drift; products that do not read default.cfg values
     (module selection unchanged) must stay OK - the table printed says which.
"""
from __future__ import annotations

import argparse
import io
import pathlib
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))  # gen -> `import gams_index`

from gams_index import build as builder  # noqa: E402

REPO = HERE.parents[2]
MAGPIE_PATHS = ["modules", "config", "core", "main.gms", "scripts"]
AGENT_PATHS = ["scripts", "gen"]  # where the role-map engine lives (gen/gams_index/rolemap_lib/; scripts/ in older refs)
GATED = list(builder.PRODUCTS)
EXTS = (".md", ".json")


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, check=True, capture_output=True, **kw)


def resolve_ref(repo: Path, ref: str) -> str:
    return run(["git", "-C", str(repo), "rev-parse", "--verify", f"{ref}^{{commit}}"], text=True).stdout.strip()


def existing_paths(repo: Path, ref: str, paths: list[str]) -> list[str]:
    out = run(["git", "-C", str(repo), "ls-tree", "--name-only", ref, "--"] + paths, text=True).stdout.split()
    return [p for p in paths if p in out]


def extract_archive(repo: Path, ref: str, dst: Path, paths: list[str]) -> list[str]:
    """`git archive <ref> <paths>` extracted into dst (paths absent at that ref are skipped)."""
    present = existing_paths(repo, ref, paths)
    blob = run(["git", "-C", str(repo), "archive", ref] + present).stdout
    with tarfile.open(fileobj=io.BytesIO(blob)) as tf:
        tf.extractall(dst)  # noqa: S202 - our own repos' archives
    return present


def agent_tree(agent_repo: Path, agent_ref: str, td: Path) -> Path:
    if agent_ref.upper() == "WORKTREE":
        return agent_repo
    dst = td / "agent"
    dst.mkdir(parents=True, exist_ok=True)
    extract_archive(agent_repo, agent_ref, dst, AGENT_PATHS)
    return dst


def compare_dirs(ref_dir: Path, new_dir: Path) -> list[tuple[str, str]]:
    """[(file, OK | DRIFT | MISSING in <side>)] for every gated product file, plus non-gated files
    present in the reference dir as `not gated`."""
    rows: list[tuple[str, str]] = []
    for name in GATED:
        for ext in EXTS:
            f = f"{name}{ext}"
            a, b = ref_dir / f, new_dir / f
            if not a.is_file() and not b.is_file():
                rows.append((f, "MISSING in both"))
            elif not a.is_file():
                rows.append((f, "MISSING in products-dir"))
            elif not b.is_file():
                rows.append((f, "MISSING in rebuild"))
            else:
                rows.append((f, "OK" if a.read_bytes() == b.read_bytes() else "DRIFT"))
    ma, mb = ref_dir / "MANIFEST.json", new_dir / "MANIFEST.json"
    if ma.is_file() and mb.is_file():   # the build identity: equal for the same tree, different by design otherwise
        rows.append(("MANIFEST.json", "OK" if ma.read_bytes() == mb.read_bytes()
                     else "MANIFEST DIFFERS (the build identity changed)"))
    gated_files = {f"{n}{e}" for n in GATED for e in EXTS} | {"MANIFEST.json"}
    for p in sorted(ref_dir.iterdir(), key=lambda p: p.name):
        if p.is_file() and p.suffix in EXTS and p.name not in gated_files:
            rows.append((p.name, "not gated (on-demand / foreign file)"))
    return rows


def print_table(rows: list[tuple[str, str]], title: str) -> None:
    print(title)
    width = max(len(f) for f, _ in rows) if rows else 10
    for f, st in rows:
        print(f"  {f.ljust(width)}  {st}")
    bad = [f for f, st in rows if st.startswith(("DRIFT", "MISSING"))]
    print(f"  -> {'DRIFT' if bad else 'OK'} ({len(bad)} drifting / missing of {sum(1 for _, s in rows if not s.startswith('not gated'))} gated files)")


def build_from_tree(tree: Path, out: Path, sha: str, agent_root: Path) -> None:
    builder.build(tree, out, sha=sha, agent_root=agent_root)


def gate(magpie_repo: Path, magpie_ref: str, agent_repo: Path, agent_ref: str,
         products_dir: Path | None) -> int:
    sha = resolve_ref(magpie_repo, magpie_ref)
    with tempfile.TemporaryDirectory(prefix="gams_index_gate_") as td:
        tdp = Path(td)
        tree = tdp / "tree"
        tree.mkdir()
        got = extract_archive(magpie_repo, magpie_ref, tree, MAGPIE_PATHS)
        agent_root = agent_tree(agent_repo, agent_ref, tdp)
        print(f"magpie {magpie_ref} = {sha}; archived {', '.join(got)}; agent tree = "
              f"{'live worktree' if agent_root == agent_repo else agent_ref}")
        out1 = tdp / "build1"
        build_from_tree(tree, out1, sha, agent_root)
        if products_dir is None:
            out2 = tdp / "build2"
            build_from_tree(tree, out2, sha, agent_root)
            rows = compare_dirs(out1, out2)
            print_table(rows, "self-consistency (two builds from the same archive):")
        else:
            rows = compare_dirs(products_dir, out1)
            print_table(rows, f"products-dir {products_dir.name} vs rebuild at {sha[:9]}:")
    return 1 if any(st.startswith(("DRIFT", "MISSING")) for _, st in rows) else 0


# ----------------------------------------------------------------------------------------------
# self-test
# ----------------------------------------------------------------------------------------------

class reversed_walk:
    """Context manager: pathlib.Path.iterdir/glob/rglob yield the filesystem order REVERSED."""

    NAMES = ("iterdir", "glob", "rglob")

    def __enter__(self):
        self.orig = {n: getattr(pathlib.Path, n) for n in self.NAMES}
        for n, f in self.orig.items():
            setattr(pathlib.Path, n, (lambda f: lambda self_, *a, **k: iter(list(f(self_, *a, **k))[::-1]))(f))
        return self

    def __exit__(self, *exc):
        for n, f in self.orig.items():
            setattr(pathlib.Path, n, f)


MUT_RE = re.compile(r"^(cfg\$gms\$s\d\d_\w+\s*<-\s*)(\d+(?:\.\d+)?)(\s*(?:#.*)?)$", re.M)


def mutate_default_cfg(tree: Path) -> tuple[str, str, str]:
    cfg = tree / "config" / "default.cfg"
    text = cfg.read_text(encoding="utf-8")
    m = MUT_RE.search(text)
    if not m:
        raise SystemExit("mutation control: no numeric cfg$gms$sNN_ line found in default.cfg")
    old = m.group(2)
    new = str(float(old) + 1).rstrip("0").rstrip(".") if "." in old else str(int(old) + 1)
    cfg.write_text(text[:m.start(2)] + new + text[m.end(2):], encoding="utf-8")
    key = m.group(1).split("$")[2].split()[0].split("<")[0].strip()
    return key, old, new


def self_test(magpie_repo: Path, agent_repo: Path) -> int:
    checks: list[tuple[str, bool]] = []
    sha = resolve_ref(magpie_repo, "HEAD")
    with tempfile.TemporaryDirectory(prefix="gams_index_gate_selftest_") as td:
        tdp = Path(td)
        tree = tdp / "tree"
        tree.mkdir()
        extract_archive(magpie_repo, "HEAD", tree, MAGPIE_PATHS)
        agent_root = agent_tree(agent_repo, "HEAD", tdp)
        # 1. two archive builds byte-identical
        out1, out2 = tdp / "b1", tdp / "b2"
        build_from_tree(tree, out1, sha, agent_root)
        build_from_tree(tree, out2, sha, agent_root)
        rows = compare_dirs(out1, out2)
        checks.append((f"1. two archive builds at HEAD ({sha[:9]}) byte-identical ({len(rows)} files)",
                       all(st == "OK" for _, st in rows)))
        # 2. shuffled-walk control
        out3 = tdp / "b3"
        raw = [p.name for p in (tree / "modules").iterdir()]  # the filesystem's own order (not sorted)
        with reversed_walk():
            probe = [p.name for p in (tree / "modules").iterdir()]
            build_from_tree(tree, out3, sha, agent_root)
        checks.append(("2. control armed: patched iterdir yields the filesystem order reversed"
                       + ("" if raw != sorted(raw) else " (NOTE: this filesystem lists sorted - reversal is the only shuffle)"),
                       len(raw) > 1 and probe == raw[::-1]))
        rows3 = compare_dirs(out1, out3)
        bad3 = [f for f, st in rows3 if st != "OK"]
        checks.append(("2. SHUFFLED-WALK: products identical with the filesystem order reversed"
                       + (f" - order-dependent: {bad3}" if bad3 else ""), not bad3))
        # 3. mutation control
        mtree = tdp / "mtree"
        shutil.copytree(tree, mtree)
        key, old, new = mutate_default_cfg(mtree)
        out4 = tdp / "b4"
        build_from_tree(mtree, out4, sha, agent_root)
        rows4 = compare_dirs(out1, out4)
        print_table(rows4, f"3. MUTATION control (config/default.cfg `{key}` {old} -> {new}):")
        status = {f: st for f, st in rows4}
        drift = sorted({f.rsplit(".", 1)[0] for f, st in rows4 if st == "DRIFT"})
        expect_drift = ["anomaly_report", "switch_index"]
        checks.append((f"3. switch_index drifts on a default.cfg change", status["switch_index.md"] == "DRIFT"
                       and status["switch_index.json"] == "DRIFT"))
        checks.append((f"3. anomaly_report drifts (A8 cfg-vs-code gate fires)", status["anomaly_report.md"] == "DRIFT"))
        others = [p for p in GATED if p not in expect_drift]
        stray = [p for p in others if status[f"{p}.md"] != "OK" or status[f"{p}.json"] != "OK"]
        checks.append((f"3. products that do not read default.cfg values stay OK ({len(others)}: "
                       + ", ".join(others) + ")" + (f" - unexpected drift: {stray}" if stray else ""), not stray))
        checks.append((f"3. drift set is exactly {expect_drift}", drift == expect_drift))
    fails = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"  {'ok  ' if ok else 'FAIL'} {n}")
    print(f"gate selftest: {'PASS' if not fails else 'FAIL'} ({len(fails)} failure(s) / {len(checks)} checks)")
    return 1 if fails else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--magpie-ref", help="MAgPIE commit / ref to rebuild from (git archive)")
    ap.add_argument("--magpie-repo", type=Path, default=REPO.parent)
    ap.add_argument("--agent-repo", type=Path, default=REPO)
    ap.add_argument("--agent-ref", default="HEAD", help="magpie-agent ref for the role-map checker; WORKTREE = live checkout")
    ap.add_argument("--products-dir", type=Path, help="directory of products to compare against (omit: self-consistency)")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    try:
        if a.self_test:
            return self_test(a.magpie_repo.resolve(), a.agent_repo.resolve())
    except subprocess.CalledProcessError as e:
        print("gate: git failed (both trees must be git checkouts): "
              + (e.stderr.decode(errors="replace") if isinstance(e.stderr, bytes) else str(e.stderr or e)).strip()[:300],
              file=sys.stderr)
        return 2
    if not a.magpie_ref:
        ap.error("--magpie-ref required (or --self-test)")
    return gate(a.magpie_repo.resolve(), a.magpie_ref, a.agent_repo.resolve(), a.agent_ref,
                a.products_dir.resolve() if a.products_dir else None)


if __name__ == "__main__":
    sys.exit(main())
