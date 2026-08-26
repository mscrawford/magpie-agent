#!/usr/bin/env python3
"""Arena round 2: the scaffold-arm generator (audit/arena_2_prereg.md sec 3).

Builds the scaffold arm's DOC LAYER, exactly as registered -- nothing more:

  1. Same-named placebo stubs for every modules/module_*.md, cross_module/*.md and
     core_docs/*.md: same path, same H1 title, one fixed framing sentence, zero
     semantic content (inv. 2 -- never a deletion; a deletion makes the treatment
     "a read that 404s"). AGENT.md is NOT touched (it stays identical in both arms).
  2. scaffold/rolemap.json  -- scripts/check_attribution_omissions.py --dump-rolemap
  3. scaffold/module_index.md -- module number -> name -> realization dirs -> files
  4. scaffold/sets_index.md   -- set name -> members -> defining file:line

All output is machine-generated and deterministic (same input tree -> byte-identical
output). The registered spec is the treatment definition: no capability beyond it is
added (e.g. no default-realization annotation -- that would change the treatment).

    python3 audit/tools/arena2_scaffold.py --out DIR [--corpus-root DIR] [--gams-root DIR]
    python3 audit/tools/arena2_scaffold.py --self-test

The out dir MUST be outside any git work tree (inv. 1 -- an in-tree build once
silently injected 0 of 5 hunks while producing a plausible-looking corpus).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[2]                 # the agent repo (corpus root default)
GAMS_DEFAULT = REPO.parent             # the MAgPIE checkout (gams root default)

STUB_SENTENCE = ("Full documentation for this file is not available in this "
                 "environment. Machine-generated structural indexes (role map, "
                 "module index, sets index) are under `scaffold/`.")

DOC_GLOBS = ("modules/module_*.md", "cross_module/*.md", "core_docs/*.md")


def in_git_tree(path: Path) -> bool:
    p = path.resolve()
    for parent in (p, *p.parents):
        if (parent / ".git").exists():
            return True
    return False


def read_title(md: Path) -> str:
    for line in md.read_text(errors="replace").splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return md.name  # deterministic fallback


def build_stubs(corpus_root: Path, out: Path, mutate: bool = False) -> int:
    n = 0
    docs: list[Path] = []
    for g in DOC_GLOBS:
        docs.extend(sorted(corpus_root.glob(g)))
    for doc in docs:
        rel = doc.relative_to(corpus_root)
        dst = out / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        body = f"# {read_title(doc)}\n\n{STUB_SENTENCE}\n"
        if mutate and n == 0:
            # test hook: inject one semantic prose claim -- validate() must catch it
            body += "\nThe urban land module fixes all carbon pools to zero.\n"
        dst.write_text(body)
        n += 1
    return n


def build_rolemap(corpus_root: Path, out: Path, gams_root: Path | None = None) -> None:
    """gams_root, when given, pins the checker's GAMS tree via its documented
    MAGPIE_DIR override — required when building from archive-extracted roots
    (amendment 2 / review C finding C1)."""
    (out / "scaffold").mkdir(parents=True, exist_ok=True)
    import os
    env = dict(os.environ)
    if gams_root is not None:
        env["MAGPIE_DIR"] = str(gams_root)
    subprocess.run(
        [sys.executable, str(corpus_root / "scripts" / "check_attribution_omissions.py"),
         "--dump-rolemap", "--out", str(out / "scaffold" / "rolemap.json")],
        check=True, capture_output=True, cwd=str(corpus_root), env=env)


def build_module_index(gams_root: Path, out: Path) -> int:
    lines = ["# Module index (machine-generated -- module number, name, realizations, files)",
             ""]
    mods = sorted(p for p in (gams_root / "modules").iterdir()
                  if p.is_dir() and re.match(r"^\d+_", p.name))
    for m in mods:
        lines.append(f"## {m.name}")
        for f in sorted(x.name for x in m.iterdir() if x.is_file()):
            lines.append(f"- {f}")
        for real in sorted(x for x in m.iterdir() if x.is_dir()):
            files = ", ".join(sorted(x.name for x in real.iterdir() if x.is_file()))
            lines.append(f"- {real.name}/: {files}")
        lines.append("")
    (out / "scaffold" / "module_index.md").write_text("\n".join(lines) + "\n")
    return len(mods)


SET_RE = re.compile(r"^\s{0,8}([A-Za-z][A-Za-z0-9_]*)\s*(\(([^)]*)\))?\s*(.*)$")
IDENT_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_\-]*$")


def parse_sets_file(path: Path, gams_root: Path) -> list[dict]:
    """Pragmatic extractor for `name(domain) desc / members /` definitions.

    Deterministic and honest about scope: it indexes slash-delimited set
    definitions in the scanned files; aliases and computed sets are not indexed.
    Handles the member block opening on the definition line itself (one-liners
    like `chap_par ... / k,m /` AND multi-line sets like `ac ... / ac0,` whose
    slash shares the definition line — the miss class reviews B/C measured).
    A description containing `/` will mis-split; GAMS label text conventionally
    avoids `/`, and the first-member identifier guard below rejects most such
    cases rather than emitting garbage.
    """
    out: list[dict] = []
    lines = path.read_text(errors="replace").splitlines()
    i = 0
    while i < len(lines):
        raw = lines[i]
        if raw.lstrip().startswith("*"):
            i += 1
            continue
        m = SET_RE.match(raw)
        if m and m.group(1).lower() not in ("set", "sets", "alias", "table",
                                            "parameter", "parameters", "scalar",
                                            "scalars", "if", "loop", "display"):
            # find the opening slash: on the definition line, or within 2 lines
            j = i
            found_slash = "/" in raw
            while not found_slash and j + 1 < len(lines) and j - i < 2:
                j += 1
                nxt = lines[j].strip()
                if not nxt or nxt.startswith("*"):
                    break
                if nxt.startswith("/"):
                    found_slash = True
            if found_slash:
                # collect member text between the first and second slash
                text = "\n".join(lines[i:j + 1])
                k = j
                while text.count("/") < 2 and k + 1 < len(lines):
                    k += 1
                    text += "\n" + lines[k]
                if text.count("/") >= 2:
                    seg = text.split("/", 2)[1]
                    members = []
                    for tok in re.split(r"[,\n]", seg):
                        tok = tok.strip()
                        if not tok:
                            continue
                        members.append(tok.split()[0].strip('"'))
                    # guard: a mis-split on a description slash yields prose
                    # fragments, not identifiers — require the first member to
                    # look like one
                    if members and IDENT_RE.match(members[0]):
                        out.append({
                            "name": m.group(1),
                            "domain": (m.group(3) or "").strip(),
                            "members": members,
                            "where": f"{path.relative_to(gams_root)}:{i + 1}",
                        })
                        i = k + 1
                        continue
        i += 1
    return out


def build_sets_index(gams_root: Path, out: Path) -> int:
    files = [gams_root / "core" / "sets.gms"]
    files += sorted(gams_root.glob("modules/*/*/sets.gms"))
    entries: list[dict] = []
    for f in files:
        if f.exists():
            entries.extend(parse_sets_file(f, gams_root))
    lines = ["# Sets index (machine-generated -- set name, members, defining file:line)",
             "",
             "Scope: core/sets.gms + modules/*/*/sets.gms; slash-delimited definitions "
             "only (aliases and computed sets are not indexed).",
             ""]
    for e in entries:
        dom = f"({e['domain']})" if e["domain"] else ""
        lines.append(f"- `{e['name']}{dom}` [{e['where']}]: "
                     + ", ".join(e["members"]))
    (out / "scaffold" / "sets_index.md").write_text("\n".join(lines) + "\n")
    return len(entries)


def build(out: Path, corpus_root: Path = REPO, gams_root: Path = GAMS_DEFAULT,
          mutate: bool = False, force_in_tree: bool = False) -> dict:
    if in_git_tree(out) and not force_in_tree:
        raise SystemExit(f"REFUSED: {out} is inside a git work tree (inv. 1)")
    out.mkdir(parents=True, exist_ok=True)
    n_stubs = build_stubs(corpus_root, out, mutate=mutate)
    build_rolemap(corpus_root, out, gams_root=gams_root)
    n_mods = build_module_index(gams_root, out)
    n_sets = build_sets_index(gams_root, out)
    return {"stubs": n_stubs, "modules_indexed": n_mods, "sets_indexed": n_sets}


def tree_hash(root: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_file():
            h.update(str(p.relative_to(root)).encode())
            h.update(p.read_bytes())
    return h.hexdigest()


def validate(out: Path, corpus_root: Path) -> list[str]:
    """Green as shipped; red under the mutation hook. Returns failures."""
    fails: list[str] = []
    expected = sum(len(list(corpus_root.glob(g))) for g in DOC_GLOBS)
    stubs = [p for g in DOC_GLOBS for p in sorted(out.glob(g))]
    if len(stubs) != expected:
        fails.append(f"coverage: {len(stubs)} stubs != {expected} source docs")
    stub_re = re.compile(r"^# [^\n]+\n\n" + re.escape(STUB_SENTENCE) + r"\n$")
    for s in stubs:
        if not stub_re.match(s.read_text()):
            fails.append(f"zero-prose violation: {s.relative_to(out)}")
    if (out / "AGENT.md").exists():
        fails.append("AGENT.md must not be generated/stubbed (it stays shared)")
    try:
        rm = json.loads((out / "scaffold" / "rolemap.json").read_text())
        if len(rm) < 100:
            fails.append(f"rolemap too small: {len(rm)}")
        vcs = rm.get("vm_carbon_stock", {})
        if vcs.get("declared_in") != "56_ghg_policy" or "52" not in vcs.get("read_by", []):
            fails.append(f"rolemap positive control failed: vm_carbon_stock = {vcs}")
    except FileNotFoundError:
        fails.append("rolemap.json missing")
    mi = (out / "scaffold" / "module_index.md")
    if not mi.exists() or "34_urban" not in mi.read_text() or "exo_nov21" not in mi.read_text():
        fails.append("module_index positive control failed (34_urban / exo_nov21)")
    si = (out / "scaffold" / "sets_index.md")
    st = si.read_text() if si.exists() else ""
    if "`c_pools`" not in st or "vegc, litc, soilc" not in st:
        fails.append("sets_index positive control failed: c_pools members")
    if not re.search(r"`ag_pools\(c_pools\)`[^\n]*: vegc, litc\n", st):
        fails.append("sets_index positive control failed: ag_pools(c_pools) = vegc, litc")
    # slash-on-definition-line classes (the miss class reviews B/C measured):
    # ac opens its member block on the definition line and spans 7 lines;
    # chap_par is a one-liner.
    if not re.search(r"`ac`[^\n]*: ac0, ac5, ac10", st):
        fails.append("sets_index positive control failed: ac (slash-on-definition-line)")
    if not re.search(r"`chap_par`[^\n]*: k, m\n", st):
        fails.append("sets_index positive control failed: chap_par (one-liner)")
    return fails


def selftest() -> int:
    fails: list[str] = []
    with tempfile.TemporaryDirectory() as td:
        out1, out2, mut = Path(td, "b1"), Path(td, "b2"), Path(td, "mut")
        stats = build(out1, force_in_tree=False)
        build(out2)
        v = validate(out1, REPO)
        if v:
            fails += [f"shipped build not green: {x}" for x in v]
        if tree_hash(out1) != tree_hash(out2):
            fails.append("determinism: two builds differ")
        # NEGATIVE control: mutated build must go red
        build(mut, mutate=True)
        if not validate(mut, REPO):
            fails.append("negative control: mutated build passed validate()")
        # in-tree guard control
        try:
            build(REPO / "audit" / "_scaffold_guard_test")
            fails.append("in-tree guard did not refuse")
        except SystemExit:
            pass
        print("build stats:", stats)
    for f in fails:
        print("FAIL:", f)
    print(f"selftest: {'PASS' if not fails else 'FAIL'} ({len(fails)} failure(s))")
    return 1 if fails else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--corpus-root", type=Path, default=REPO)
    ap.add_argument("--gams-root", type=Path, default=GAMS_DEFAULT)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return selftest()
    if not args.out:
        ap.error("--out required (outside any git work tree)")
    stats = build(args.out, args.corpus_root, args.gams_root)
    print("built:", stats)
    print("tree hash:", tree_hash(args.out))
    fails = validate(args.out, args.corpus_root)
    for f in fails:
        print("VALIDATE FAIL:", f)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
