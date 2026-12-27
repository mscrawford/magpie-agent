#!/usr/bin/env python3
"""delete_manifest.py - the enumerated list of tracked files the lean layout removes.

    python3 tools/delete_manifest.py                 # classify; exit 1 when a tracked file matches no rule (CI runs this)
    python3 tools/delete_manifest.py --write [FILE]  # also write the record (default .cache/lean_delete_manifest.txt, git-ignored)
    python3 tools/delete_manifest.py --check FILE    # after a deletion: conservation against a record written before it
    python3 tools/delete_manifest.py --self-test     # its own checks, on a throwaway git repository (CI runs this)

Every tracked file is assigned by the FIRST rule that matches it: `delete`, `keep`, or `undecided`
(kept for now, listed for the owner). A file no rule matches makes the tool fail: the deletion is
defined by an explicit list, never by "everything else", and a file added without a rule fails CI.
The record is written outside the tracked tree (or anywhere --write names); it is not committed.
--check verifies conservation after the deletion: every file the manifest keeps must still be
tracked and every file it deletes must be gone (moves done after the manifest was written are
passed with --moved OLD=NEW). Files added since the record are listed; they are a violation only
with --strict, which demands that the tracked files equal the record minus the manifest exactly.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DEFAULT_RECORD = Path(".cache") / "lean_delete_manifest.txt"   # relative to the repository; .cache/ is git-ignored

RULES: list[tuple[str, str, str]] = [
    # (decision, regex on the repository-relative path, why)
    # The generators and tools, by kind and folder: a file of another kind, or in a new folder, needs a rule of its own.
    ("keep", r"^gen/[a-z0-9_]+\.py$", "the status command, the pins check and the magpie4 clone sync"),
    ("keep", r"^gen/gams_index/[a-z0-9_]+\.py$", "the GAMS index generators"),
    ("keep", r"^gen/gams_index/rolemap_lib/[a-z0-9_]+\.py$", "the role map's library and checkers"),
    ("keep", r"^gen/magpie4_index/[a-z0-9_]+\.(py|R)$", "the magpie4 index: the R extractor and the Python mapper"),
    ("keep", r"^tools/[a-z0-9_]+\.py$", "repository tools (path check, dangling references, this manifest)"),
    ("keep", r"^tools/(local_path_allowlist\.json|tree_fact_allowlist\.txt)$",
     "the allowlists of check_local_paths.py and tree_fact_check.py"),
    ("keep", r"^rules/[a-z_]+\.md$", "the rule files the hub names (O6 part 1)"),
    ("keep", r"^commands/[a-z_]+(-[a-z_]+)*\.md$", "the kept commands (O6 part 1; /magpie-update was /update)"),
    ("keep", r"^notes/README\.md$", "explains the personal notes store; no note is tracked"),
    ("keep", r"^(AGENT|README|CHANGELOG|DECISIONS)\.md$", "the hub and the project files"),
    ("keep", r"^LICENSE$", "the licence, AGPL-3.0 (D10)"),
    ("keep", r"^\.gitignore$", "the ignore rules (the index, the caches, the personal notes, secrets)"),
    ("keep", r"^\.github/(pull_request_template\.md|workflows/checks\.yml)$", "the pull-request template and the CI workflow"),
    ("keep", r"^\.claude/(settings\.json|commands/(bootstrap|explain|guide|magpie-update|sync|trace)\.md)$", "Claude Code wiring: the context hook for sessions started here, and one shim per command"),
    # The R-side scripts the status command runs or hashes (gen/status.py R_GENERATOR, R_SCRIPTS, CLONE_CMD),
    # that the hub and /bootstrap name (clone_packages.py), and the tests and fixture of build_liveness.py.
    ("keep", r"^preproc/scripts/(build_index|boundary_map_builder)\.R$", "the R index build, run by gen/status.py"),
    ("keep", r"^preproc/scripts/(build_liveness|check_index_freshness|clone_packages|magpie_root)\.py$",
     "liveness, the freshness check, the package clones and the root locator: run or hashed by gen/status.py"),
    ("keep", r"^preproc/scripts/lib/magpie_root\.R$", "the root locator the R scripts source; hashed by gen/status.py"),
    ("keep", r"^preproc/tests/(test_build_liveness|test_gate_detection)\.py$", "tests of build_liveness.py"),
    ("keep", r"^preproc/tests/fixtures/gate_sample\.R$", "the fixture of test_gate_detection.py"),
    # O6 part 2 (4 Nov): the legacy layout. The hub, the rule files and the commands supersede it.
    ("keep", r"^agent/helpers/session_startup\.md$", "a stub: an old copy of the hub sends its sessions to this path"),
    ("delete", r"^agent/", "the old commands and helpers: superseded by commands/ and rules/"),
    ("delete", r"^core_docs/", "the old framework documents: superseded by the hub and rules/"),
    ("delete", r"^reference/", "the old reference layer: superseded by the hub and rules/"),
    ("delete", r"^project/", "project state of the documentation project"),
    # m10 (25 Oct): the preproc audit record, answer checkers and validation-round tools, with their tests and
    # fixtures. None is named by the hub, the commands, the rules or the generators.
    ("delete", r"^preproc/feedback/", "the preproc agent's audit record and lessons (read 3 Nov: covered by the hub and rules, or fixed in the tools)"),
    ("delete", r"^preproc/scripts/(audit_answer|check_citations|check_advisory|verify_callers|verify_citation|verify_substrate|verify_units|score_regression|measure_baseline|probe_dedup_check|validate_docs|sync_re_verify)\.py$",
     "answer checkers and validation-round tools of the preproc agent; none named by the hub"),
    ("delete", r"^preproc/scripts/(audit_terms|smoke_tests)\.sh$", "validation-round and smoke-test runners of the deleted checkers"),
    ("delete", r"^preproc/tests/(test_audit_answer|test_check_citations|test_score_regression)\.py$", "tests of the deleted checkers"),
    ("delete", r"^preproc/tests/(booster_questions\.json|golden_questions\.json|manual_smoke_questions\.md)$", "question sets of the validation rounds"),
    ("delete", r"^preproc/tests/fixtures/(r3_corpus/|(advisory_clean|advisory_drift|citation_pairing_answer|clean_answer|drift_answer)\.md$)",
     "answer fixtures of the deleted checkers"),
    # O6 part 2 (4 Nov): the rest of the imported preprocessing agent. Its hub merged into AGENT.md (D1).
    ("delete", r"^preproc/scripts/(restore_parent_renv\.sh|build_substitute_lockfile\.py|lib/r_env_resolver\.R)$",
     "renv restore of the parent with the clone fallbacks: no kept file reads them, and the shell script starts R in the model root, which the hub forbids"),
    ("delete", r"^preproc/(AGENT|ONBOARDING|README)\.md$", "the preprocessing agent's hub and guides: merged into AGENT.md (D1)"),
    ("delete", r"^preproc/agent/", "the preprocessing agent's commands and helpers: superseded by commands/ and rules/"),
    ("delete", r"^preproc/reference/", "the preprocessing agent's reference layer: superseded by the hub and rules/madrat_conventions.md"),
    ("delete", r"^preproc/project/", "project state of the preprocessing agent (the clone script's own state files there are git-ignored)"),
    ("delete", r"^preproc/\.gitignore$", "its live patterns moved to the top .gitignore"),
]

def tracked(repo: Path) -> list[str]:
    return subprocess.run(["git", "-C", str(repo), "ls-files"], check=True, capture_output=True, text=True).stdout.splitlines()


def classify(paths: list[str], rules: list[tuple[str, str, str]] | None = None) -> dict[str, list[tuple[str, str]]]:
    out: dict[str, list[tuple[str, str]]] = {"delete": [], "keep": [], "undecided": [], "UNASSIGNED": []}
    for p in paths:
        for decision, rx, why in (RULES if rules is None else rules):
            if re.search(rx, p):
                out[decision].append((p, why))
                break
        else:
            out["UNASSIGNED"].append((p, "no rule"))
    return out


def self_test() -> int:
    """The rule table, the exit codes and the conservation check, on a throwaway git repository."""
    import os
    import tempfile
    checks: list[tuple[str, bool]] = []
    # 1. The real rule table on a known tree: each path gets the decision its rule names, and a path no rule
    #    targets stays UNASSIGNED. A catch-all rule at the end (`("keep", r".", ...)`) would assign it.
    known = {"AGENT.md": "keep", "gen/status.py": "keep", "tools/notes.py": "keep", "rules/x_y.md": "keep",
             "gen/gams_index/common.py": "keep", "gen/gams_index/rolemap_lib/gams_slices.py": "keep",
             "gen/magpie4_index/extract.R": "keep", "tools/local_path_allowlist.json": "keep",
             "tools/tree_fact_allowlist.txt": "keep", "commands/magpie-update.md": "keep",
             ".claude/commands/magpie-update.md": "keep",
             "LICENSE": "keep", "preproc/scripts/clone_packages.py": "keep", "agent/commands/old.md": "delete",
             "core_docs/a.md": "delete", "preproc/feedback/r1.md": "delete",
             "preproc/scripts/restore_parent_renv.sh": "delete"}
    # a file of a kind the gen/ and tools/ rules do not name, or in a folder they do not name, is unplanned too
    unplanned = [".claude/commands/update.md", "commands/-x.md", "unplanned.txt", "newdir/tool.py", "preproc/scripts/new_helper.py", "rules/Sub/x.md", ".hidden",
                 "tools/anything.bin", "tools/other_allowlist.txt", "gen/data.json", "gen/gams_index/new/x.py",
                 "gen/magpie4_index/x.sh"]
    cl = classify(list(known) + unplanned)
    got = {p: d for d, rows in cl.items() for p, _ in rows}
    checks += [
        ("the rule table classifies a known tree: each path gets its rule's decision",
         all(got.get(p) == d for p, d in known.items())),
        ("the rule table has no catch-all: paths no rule targets are UNASSIGNED",
         sorted(p for p, _ in cl["UNASSIGNED"]) == sorted(unplanned)),
        ("the first matching rule decides (a later rule never overrides an earlier one)",
         classify(["a/b"], [("keep", r"^a/", "first"), ("delete", r"^a/b$", "second")])["keep"] == [("a/b", "first")]),
    ]
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    with tempfile.TemporaryDirectory() as td:
        env["GIT_CEILING_DIRECTORIES"] = td        # the plain folder below must not resolve to an outer repository
        repo, rec = Path(td) / "repo", Path(td) / "new" / "dir" / "record.txt"

        def g(*args: str) -> None:
            subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True, env=env)

        def cli(*argv: str) -> tuple[int, str]:
            r = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--repo", str(repo), *argv],
                               capture_output=True, text=True, env=env)
            return r.returncode, r.stdout + r.stderr
        try:
            repo.mkdir()
            g("init", "-q")
            for rel in ("AGENT.md", "gen/status.py", "agent/old.md", "core_docs/a.md"):
                (repo / rel).parent.mkdir(parents=True, exist_ok=True)
                (repo / rel).write_text("x\n")
            g("add", "-A")
        except (subprocess.CalledProcessError, FileNotFoundError) as e:
            checks.append((f"the git fixture could be made ({e})", False))
        else:
            # 2. exit codes of the plain run
            plain = Path(td) / "plain"
            plain.mkdir()
            r = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--repo", str(plain)],
                               capture_output=True, text=True, env=env)
            checks.append(("a folder that is not a git checkout -> exit 2", r.returncode == 2
                           and "not a git checkout" in r.stderr))
            rc0, out0 = cli()
            (repo / "stray.txt").write_text("x\n")
            g("add", "stray.txt")
            rc1, out1 = cli()
            g("rm", "-q", "--cached", "stray.txt")
            checks += [
                ("plain run: every tracked file assigned -> exit 0, with the counts",
                 rc0 == 0 and "delete         2" in out0 and "keep           2" in out0),
                ("plain run: an unmatched tracked file -> exit 1, naming the file", rc1 == 1 and "stray.txt" in out1),
            ]
            # 3. the record and --check
            rcw, _ = cli("--write", str(rec))
            text = rec.read_text() if rec.is_file() else ""
            rcw2, _ = cli("--write", str(rec))
            checks.append(("--write: the record, two folders deep in folders that did not exist (and again, now that "
                           "they do), lists each file with its decision",
                           rcw == 0 and rcw2 == 0 and "D agent/old.md\n" in text and "K AGENT.md\n" in text))
            rcn, outn = cli("--check", str(rec))
            g("rm", "-q", "--cached", "agent/old.md", "core_docs/a.md")
            rce, oute = cli("--check", str(rec))
            (repo / "gen/new.py").write_text("x\n")
            g("add", "gen/new.py")
            rca, outa = cli("--check", str(rec))
            rcs, outs = cli("--check", str(rec), "--strict")
            g("rm", "-q", "--cached", "gen/new.py", "gen/status.py")
            rcm, outm = cli("--check", str(rec))
            (repo / "gen/moved.py").write_text("x\n")
            g("add", "gen/moved.py")
            rcv, outv = cli("--check", str(rec), "--moved", "gen/status.py=gen/moved.py")
            checks += [
                ("--check: a file the manifest deletes is still tracked -> VIOLATED, exit 1",
                 rcn == 1 and "NOT DELETED" in outn and "conservation: VIOLATED" in outn),
                ("--check: exactly the manifest's deletions done -> EXACT, exit 0",
                 rce == 0 and "conservation: EXACT" in oute),
                ("--check: a file added since the record -> HOLDS (with additions), exit 0",
                 rca == 0 and "conservation: HOLDS (with additions)" in outa),
                ("--check --strict: the same addition -> VIOLATED, exit 1",
                 rcs == 1 and "conservation: VIOLATED" in outs),
                ("--check: a kept file gone -> MISSING, VIOLATED, exit 1",
                 rcm == 1 and "MISSING" in outm and "conservation: VIOLATED" in outm),
                ("--check --moved: a kept file moved and declared -> EXACT, exit 0",
                 rcv == 0 and "conservation: EXACT" in outv),
            ]
    fails = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"  {'ok  ' if ok else 'FAIL'} {n}")
    print(f"selftest: {'PASS' if not fails else 'FAIL'} ({len(fails)} failure(s) / {len(checks)} checks)")
    return 1 if fails else 0


def main() -> int:
    if "--self-test" in sys.argv[1:]:
        return self_test()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true", help="run the tool's own checks")
    ap.add_argument("--repo", type=Path, default=REPO)
    ap.add_argument("--write", type=Path, nargs="?", const=DEFAULT_RECORD, metavar="FILE",
                    help=f"write the record (default {DEFAULT_RECORD}, relative to the repository)")
    ap.add_argument("--check", type=Path)
    ap.add_argument("--moved", action="append", default=[], metavar="OLD=NEW")
    ap.add_argument("--strict", action="store_true", help="with --check: files added since the record are a violation")
    a = ap.parse_args()
    repo = a.repo.resolve()
    try:
        now = tracked(repo)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("not a git checkout: the manifest is defined over tracked files", file=sys.stderr)
        return 2
    if a.check:
        lines = a.check.read_text(encoding="utf-8").splitlines()
        before = [l[2:] for l in lines if l.startswith(("D ", "K ", "U "))]
        deleted = {l[2:] for l in lines if l.startswith("D ")}
        moves = dict(m.split("=", 1) for m in a.moved)
        expect = sorted({moves.get(p, p) for p in before if p not in deleted})
        got = sorted(now)
        missing = sorted(set(expect) - set(got))
        extra = sorted(set(got) - set(expect))
        still = sorted(deleted & set(got))
        print(f"conservation: recorded {len(before)} tracked files, manifest deletes {len(deleted)}, "
              f"expected now {len(expect)}, tracked now {len(got)}")
        for label, xs in (("MISSING (kept file is gone)", missing), ("ADDED since the record", extra), ("NOT DELETED", still)):
            if xs:
                print(f"  {label}: {len(xs)}  e.g. {xs[:4]}")
        ok = not missing and not still and not (extra and a.strict)
        print("conservation: " + ("VIOLATED" if not ok else "EXACT" if not extra else "HOLDS (with additions)"))
        return 0 if ok else 1
    cl = classify(now)
    for k in ("delete", "keep", "undecided", "UNASSIGNED"):
        print(f"{k:10s} {len(cl[k]):5d}")
    if cl["UNASSIGNED"]:
        print("UNASSIGNED files (add a rule):", [p for p, _ in cl["UNASSIGNED"]][:20], file=sys.stderr)
        return 1
    if a.write:
        out = repo / DEFAULT_RECORD if a.write == DEFAULT_RECORD else a.write
        rows = [("D", p) for p, _ in cl["delete"]] + [("K", p) for p, _ in cl["keep"]] + [("U", p) for p, _ in cl["undecided"]]
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("# D = delete, K = keep, U = undecided (kept for now). One tracked file per line.\n"
                       + "\n".join(f"{d} {p}" for d, p in sorted(rows, key=lambda r: r[1])) + "\n", encoding="utf-8")
        print(f"written: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
