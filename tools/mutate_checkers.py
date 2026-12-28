#!/usr/bin/env python3
"""mutate_checkers.py - do the tools' self-tests actually assert?

    python3 magpie-agent/tools/mutate_checkers.py [--target PATH ...] [--max-mutants N] [--json OUT]
    python3 magpie-agent/tools/mutate_checkers.py --self-test

A self-test that prints PASS proves it ran, not that its assertions cover the code. This tool seeds
one AST mutation at a time into a target's logic (a comparison flipped, `and`/`or` swapped, a `not`
removed, a True/False constant inverted), runs the target's `--self-test`, and records the outcome:

  killed    the self-test exits non-zero, times out, or its success sentinel is missing
  survived  the self-test exits 0 and prints its sentinel with the mutated logic: no assertion
            covers that code path

Functions whose name contains `self_test` (the self-test and its fixtures) are not mutated:
mutating the test is not testing the test. Survivors are triaged by the text of the mutated line:

  HIGH  a detection predicate or a line that decides a verdict or an exit code: a coverage gap
  LOW   output formatting or argument parsing (a `print(`, `add_argument(`, `.error(` line, or a
        function named print_/format_/render_), with no `return`/`exit` on the line

The triage is a heuristic for a human to confirm. Equivalent mutants (same behaviour, unkillable) also
land among the survivors; telling them apart from real gaps is part of that confirmation.

Every run works on a temporary copy of the repository (tracked and untracked, not ignored, files;
outside git, every file except .git, .cache/, index/, notes/personal/, __pycache__, *.pyc and
.sealed_workspace): the working tree is never written, and a killed run cannot strand a mutated tool
in it. The copy has no MAgPIE tree beside it and no .git, as on CI. HOME, XDG_CACHE_HOME and the notes
store (MAGPIE_AGENT_NOTES) point into the temporary directory, so a mutant cannot write the user's own
state. Each self-test starts in a session of its own; on a timeout its process group gets SIGTERM, then
SIGKILL after a few seconds. A grandchild that started a session of its own (gen/status.py starts
its builds so) is outside that group and may outlive the timeout.

Targets are the generators and tools that have a `--self-test`, each with the line that its
self-test prints on success (the sentinel). A tool found with a `--self-test` that is not in the
table is run with its exit code alone, and the output says so. --max-mutants N takes N sites evenly
spread over the file (deterministic), not the first N.

Only the target file itself is mutated. For gen/gams_index/build.py that is the build driver alone: its
self-test exercises the generator modules (equations.py, sets.py, ...), but they have no --self-test of
their own and are never mutated.

Cost: each mutant reruns the target's whole self-test. gen/status.py has about 400 sites and its
self-test takes about 75 s, so a full run of that target alone takes hours (400 x 75 s is over 8 h);
use --max-mutants (and --target) for a sample.

Exit 0: no HIGH survivor. Exit 1: at least one HIGH survivor. Exit 2: usage error, or a target whose
unmutated self-test is not green in the copy (nothing was measured for it).
"""
from __future__ import annotations

import argparse
import ast
import copy
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[1]

# repository-relative path -> regex one stdout line must match when the self-test passes (None: exit code alone)
SELFTEST_PASS = r"^selftest: PASS \(0 failure"
ALL_PASSED = r"^(\d+)/\1 checks passed$"
TARGETS: dict[str, str | None] = {
    "gen/pins.py": SELFTEST_PASS,
    "gen/sync_magpie4_clone.py": SELFTEST_PASS,
    "gen/status.py": ALL_PASSED,
    "gen/gams_index/build.py": SELFTEST_PASS,
    "tools/notes.py": ALL_PASSED,
    "tools/dangling_refs.py": SELFTEST_PASS,
    "tools/tree_fact_check.py": SELFTEST_PASS,
    "tools/check_local_paths.py": r"^SELFTEST_OK check_local_paths \d+",
    "tools/check_semantic_invariance.py": SELFTEST_PASS,
    "tools/delete_manifest.py": SELFTEST_PASS,
    "tools/context_hook.py": ALL_PASSED,
    "tools/check_commands.py": SELFTEST_PASS,
    "gen/lookup.py": ALL_PASSED,
    "gen/model_root.py": SELFTEST_PASS,
    "tools/deploy_hub.py": SELFTEST_PASS,
}
# found by discovery but not targets, with the reason
NOT_TARGETS = {
    "tools/mutate_checkers.py": "this tool; its self-test runs mutations itself",
    "gen/gams_index/gate.py": "its self-test archives HEAD of a MAgPIE git checkout and of this repository; "
                              "the copy has neither (not run on CI either)",
}
DISCOVER_GLOBS = ("gen/*.py", "gen/gams_index/*.py", "tools/*.py")
SELFTEST_FLAG = re.compile(r"""add_argument\(\s*["']--self-test["']|["']--self-test["']\s+in\s+sys\.argv""")

CMP_SWAP = {
    ast.Eq: ast.NotEq, ast.NotEq: ast.Eq,
    ast.Lt: ast.GtE, ast.GtE: ast.Lt,
    ast.Gt: ast.LtE, ast.LtE: ast.Gt,
    ast.In: ast.NotIn, ast.NotIn: ast.In,
    ast.Is: ast.IsNot, ast.IsNot: ast.Is,
}
LOW_LINE = re.compile(r"\bprint\(|\.add_argument\(|\.error\(|\.print_usage\(|\.print_help\(")
LOW_FUNC = re.compile(r"^_?(print|format|render)_")
VERDICT_LINE = re.compile(r"\breturn\b|\bexit\(")


class SiteFinder(ast.NodeVisitor):
    """Mutable sites in traversal order: (node, kind, lineno, enclosing function)."""

    def __init__(self, skip_ranges: list[tuple[int, int]]):
        self.sites: list[tuple[ast.AST, str, int, str]] = []
        self.skip = skip_ranges
        self.func_stack: list[str] = []

    def _skipped(self, node: ast.AST) -> bool:
        ln = getattr(node, "lineno", None)
        return ln is None or any(lo <= ln <= hi for lo, hi in self.skip)

    def _func(self) -> str:
        return self.func_stack[-1] if self.func_stack else "<module>"

    def visit_FunctionDef(self, node):
        self.func_stack.append(node.name)
        self.generic_visit(node)
        self.func_stack.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Compare(self, node):
        if not self._skipped(node):
            for i, op in enumerate(node.ops):
                if type(op) in CMP_SWAP:
                    self.sites.append((node, f"cmp{i}", node.lineno, self._func()))
        self.generic_visit(node)

    def visit_BoolOp(self, node):
        if not self._skipped(node):
            self.sites.append((node, "boolop", node.lineno, self._func()))
        self.generic_visit(node)

    def visit_UnaryOp(self, node):
        if not self._skipped(node) and isinstance(node.op, ast.Not):
            self.sites.append((node, "not", node.lineno, self._func()))
        self.generic_visit(node)

    def visit_Constant(self, node):
        if not self._skipped(node) and isinstance(node.value, bool):
            self.sites.append((node, "bool", node.lineno, self._func()))
        self.generic_visit(node)


class Mutator(ast.NodeTransformer):
    """Apply exactly one mutation to the node `target` (identity, from a SiteFinder on the same tree)."""

    def __init__(self, target: ast.AST, kind: str):
        self.target, self.kind, self.applied = target, kind, False

    def visit_Compare(self, node):
        self.generic_visit(node)
        if node is self.target and self.kind.startswith("cmp"):
            i = int(self.kind[3:])
            new = copy.deepcopy(node)
            new.ops[i] = CMP_SWAP[type(node.ops[i])]()
            self.applied = True
            return new
        return node

    def visit_BoolOp(self, node):
        self.generic_visit(node)
        if node is self.target and self.kind == "boolop":
            new = copy.deepcopy(node)
            new.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
            self.applied = True
            return new
        return node

    def visit_UnaryOp(self, node):
        self.generic_visit(node)
        if node is self.target and self.kind == "not":
            self.applied = True
            return node.operand
        return node

    def visit_Constant(self, node):
        if node is self.target and self.kind == "bool":
            self.applied = True
            return ast.Constant(value=not node.value)
        return node


def selftest_ranges(tree: ast.AST) -> list[tuple[int, int]]:
    return [(n.lineno, n.end_lineno) for n in ast.walk(tree)
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and "self_test" in n.name]


def find_sites(source: str) -> tuple[ast.AST, list[tuple[ast.AST, str, int, str]]]:
    tree = ast.parse(source)
    finder = SiteFinder(selftest_ranges(tree))
    finder.visit(tree)
    return tree, finder.sites


def spread(n_sites: int, budget: int | None) -> list[int]:
    """Indices of the sites to mutate: all, or `budget` evenly spread over the file."""
    if not budget or budget >= n_sites:
        return list(range(n_sites))
    return sorted({(i * n_sites) // budget for i in range(budget)})


def triage(line: str, func: str) -> str:
    if VERDICT_LINE.search(line):
        return "HIGH"
    if LOW_LINE.search(line) or LOW_FUNC.match(func):
        return "LOW"
    return "HIGH"


def discover(repo: Path) -> list[str]:
    out = []
    for g in DISCOVER_GLOBS:
        for p in sorted(repo.glob(g)):
            try:
                if SELFTEST_FLAG.search(p.read_text(encoding="utf-8")):
                    out.append(p.relative_to(repo).as_posix())
            except (OSError, UnicodeDecodeError):
                continue
    return out


def fallback_ignored(rel: str) -> bool:
    """Outside git: the fixed set the copy leaves out (.git, .cache/, __pycache__, index/, notes/personal/,
    .sealed_workspace, *.pyc). It is a subset of what .gitignore keeps out, not a reading of it."""
    parts = Path(rel).parts
    return (any(x in (".git", ".cache", "__pycache__") for x in parts)
            or parts[0] == "index" or tuple(parts[:2]) == ("notes", "personal")
            or parts[-1] == ".sealed_workspace" or rel.endswith(".pyc"))


def copy_repo(src: Path, dst: Path, use_git: bool = True) -> int:
    """Copy tracked and untracked (not ignored) files; outside git, every file that fallback_ignored() keeps."""
    try:
        if not use_git:
            raise FileNotFoundError("git not used")
        names = subprocess.run(["git", "-C", str(src), "ls-files", "--cached", "--others", "--exclude-standard"],
                               check=True, capture_output=True, text=True).stdout.splitlines()
    except (subprocess.CalledProcessError, FileNotFoundError):
        names = [rel for rel in (p.relative_to(src).as_posix() for p in src.rglob("*") if p.is_file())
                 if not fallback_ignored(rel)]
    n = 0
    for rel in names:
        s = src / rel
        if not s.is_file():
            continue
        d = dst / rel
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(s, d)
        n += 1
    return n


def kill_group(p: subprocess.Popen) -> None:
    """Kill the self-test and everything it started (it leads a session and a process group of its own)."""
    try:
        os.killpg(p.pid, signal.SIGTERM)
        try:
            p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pass
        os.killpg(p.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        p.kill()
    try:
        p.communicate(timeout=10)
    except subprocess.TimeoutExpired:
        pass


def run_selftest(script: Path, cwd: Path, sentinel: str | None, env: dict, timeout: float) -> tuple[bool, str, float]:
    t0 = time.monotonic()
    p = subprocess.Popen([sys.executable, str(script), "--self-test"], stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True, cwd=str(cwd), env=env, start_new_session=True)
    try:
        stdout, _ = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        kill_group(p)
        return False, "timeout", time.monotonic() - t0
    except BaseException:
        kill_group(p)
        raise
    dt = time.monotonic() - t0
    seen = sentinel is None or any(re.search(sentinel, ln) for ln in stdout.splitlines())
    if p.returncode != 0:
        return False, f"rc={p.returncode}", dt
    return seen, "rc=0" + ("" if seen else ", sentinel missing"), dt


def isolated_env(tmp: Path) -> dict:
    home = tmp / "home"
    (home / ".cache").mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.update({"HOME": str(home), "XDG_CACHE_HOME": str(home / ".cache"), "PYTHONDONTWRITEBYTECODE": "1",
                "MAGPIE_AGENT_NOTES": str(tmp / "no-such-notes-store")})
    return env


def mutate_target(repo: Path, rel: str, sentinel: str | None, budget: int | None = None,
                  timeout: float | None = None, log=print) -> dict:
    """Mutate `rel` in a temporary copy of `repo`; returns the counts and every mutant's outcome."""
    with tempfile.TemporaryDirectory(prefix="mutate_checkers_") as td:
        tmp = Path(td)
        copy_root = tmp / "repo"
        copy_repo(repo, copy_root)
        env = isolated_env(tmp)
        target = copy_root / rel
        if not target.is_file():
            return {"target": rel, "error": "not found"}
        source = target.read_text(encoding="utf-8")
        lines = source.splitlines()
        green, detail, base_dt = run_selftest(target, copy_root, sentinel, env, timeout or 900)
        if not green:
            return {"target": rel, "error": f"unmutated self-test not green in the copy ({detail})"}
        per = timeout or max(20.0, 4 * base_dt)
        _, sites = find_sites(source)
        chosen = spread(len(sites), budget)
        log(f"  {rel}: {len(sites)} sites, mutating {len(chosen)}; baseline {base_dt:.1f}s, timeout {per:.0f}s per mutant; "
            f"sentinel: {sentinel if sentinel else 'NONE (exit code alone)'}")
        results = []
        try:
            for k in chosen:
                tree, fresh = find_sites(source)      # a fresh tree per mutant; same source, same site order
                node, kind, lineno, func = fresh[k]
                m = Mutator(node, kind)
                tree = m.visit(tree)
                if not m.applied:
                    continue
                ast.fix_missing_locations(tree)
                target.write_text(ast.unparse(tree), encoding="utf-8")
                ok, why, _ = run_selftest(target, copy_root, sentinel, env, per)
                text = lines[lineno - 1].strip() if 0 < lineno <= len(lines) else ""
                row = {"line": lineno, "kind": kind, "func": func, "status": "SURVIVED" if ok else "killed",
                       "detail": why, "text": text[:140]}
                if ok:
                    row["triage"] = triage(text, func)
                results.append(row)
        finally:
            target.write_text(source, encoding="utf-8")
    surv = [r for r in results if r["status"] == "SURVIVED"]
    return {"target": rel, "sentinel": sentinel, "sites": len(sites), "mutants": len(results),
            "killed": len(results) - len(surv), "survived": len(surv),
            "high": sum(r["triage"] == "HIGH" for r in surv), "low": sum(r["triage"] == "LOW" for r in surv),
            "results": results}


def report(res: dict) -> None:
    if res.get("error"):
        print(f"  {res['target']}: NOT MEASURED - {res['error']}")
        return
    print(f"  {res['target']}: {res['mutants']} mutants of {res['sites']} sites: {res['killed']} killed, "
          f"{res['survived']} survived (HIGH {res['high']}, LOW {res['low']})")
    for r in sorted((r for r in res["results"] if r["status"] == "SURVIVED"), key=lambda r: (r["triage"], r["line"])):
        print(f"      {r['triage']:<4} line {r['line']:>4} {r['func']}() {r['kind']}: {r['text']}")


# --------------------------------------------------------------------------- self-test

TOY = '''\
import sys


def covered(text):
    return len(text) > 3


def uncovered(text):
    return len(text) > 3


def self_test():
    fails = 0
    if covered("abcd") is not True:
        fails += 1
    if covered("ab") is not False:
        fails += 1
    print(f"selftest: {'PASS' if not fails else 'FAIL'} ({fails} failure(s))")
    return 1 if fails else 0


if "--self-test" in sys.argv:
    sys.exit(self_test())
'''


# A self-test that passes only when HOME, XDG_CACHE_HOME and MAGPIE_AGENT_NOTES all lie inside the
# temporary directory that holds the repository copy (the parent of its working directory).
ENV_PROBE = '''\
import os
import sys
from pathlib import Path


def self_test():
    tmp = Path.cwd().resolve().parent
    bad = [k for k in ("HOME", "XDG_CACHE_HOME", "MAGPIE_AGENT_NOTES")
           if not os.environ.get(k) or tmp not in Path(os.environ[k]).resolve().parents]
    print(f"selftest: {'PASS' if not bad else 'FAIL'} ({len(bad)} failure(s)) {bad}")
    return 1 if bad else 0


if "--self-test" in sys.argv:
    sys.exit(self_test())
'''

# A self-test that starts a grandchild, records its pid in its working directory, and hangs past the timeout.
HANG_PROBE = '''\
import subprocess
import sys
import time
from pathlib import Path

if "--self-test" in sys.argv:
    g = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    Path("grandchild.pid").write_text(str(g.pid))
    time.sleep(120)
'''


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def self_test() -> int:
    """A toy checker with one covered and one uncovered branch: exactly one survivor, HIGH, in the
    uncovered function. Without a sentinel, the entry-guard mutant (the self-test never runs, exit 0) also
    survives, which is what the sentinel is for. The source tree must be left byte-identical."""
    fails: list[str] = []
    checks = 0

    def check(name: str, ok: bool) -> None:
        nonlocal checks
        checks += 1
        print(f"  {'ok  ' if ok else 'FAIL'} {name}")
        if not ok:
            fails.append(name)

    quiet = lambda *_a, **_k: None  # noqa: E731
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / "toyrepo"
        (src / "tools").mkdir(parents=True)
        toy = src / "tools" / "toy.py"
        toy.write_text(TOY, encoding="utf-8")
        _, sites = find_sites(TOY)
        check("three sites outside the self-test (two comparisons, one entry guard); none inside it",
              [(k, f) for _, k, _, f in sites] == [("cmp0", "covered"), ("cmp0", "uncovered"), ("cmp0", "<module>")])
        r = mutate_target(src, "tools/toy.py", r"^selftest: PASS", log=quiet)
        surv = [x for x in r.get("results", []) if x["status"] == "SURVIVED"]
        check("with the sentinel: 3 mutants, exactly one survivor", r.get("mutants") == 3 and r.get("survived") == 1)
        check("the survivor is the uncovered branch, triaged HIGH",
              len(surv) == 1 and surv[0]["func"] == "uncovered" and surv[0]["triage"] == "HIGH")
        check("the covered branch and the entry guard are killed",
              sorted(x["func"] for x in r.get("results", []) if x["status"] == "killed") == ["<module>", "covered"])
        r2 = mutate_target(src, "tools/toy.py", None, log=quiet)
        check("with the exit code alone, the entry-guard mutant survives too (2 survivors)", r2.get("survived") == 2)
        r3 = mutate_target(src, "tools/toy.py", r"^selftest: PASS", budget=1, log=quiet)
        check("--max-mutants 1 runs one mutant", r3.get("mutants") == 1)
        check("the source file is unchanged and nothing was added beside it",
              toy.read_text(encoding="utf-8") == TOY and sorted(p.name for p in src.rglob("*")) == ["tools", "toy.py"])
        bad = src / "tools" / "red.py"
        bad.write_text("import sys\nsys.exit(1)\n", encoding="utf-8")
        r4 = mutate_target(src, "tools/red.py", None, log=quiet)
        check("a target whose unmutated self-test is red is reported, not measured", "error" in r4)
        bad.unlink()
        # (a) the child sees HOME, XDG_CACHE_HOME and MAGPIE_AGENT_NOTES inside the temporary directory
        probe = src / "tools" / "envprobe.py"
        probe.write_text(ENV_PROBE, encoding="utf-8")
        r5 = mutate_target(src, "tools/envprobe.py", r"^selftest: PASS", budget=1, log=quiet)
        check("the self-test child sees HOME, XDG_CACHE_HOME and MAGPIE_AGENT_NOTES inside the temporary directory",
              "error" not in r5)
        probe.unlink()
        # (b) the copy outside git leaves out what .gitignore keeps out
        fb = Path(td) / "fallback"
        for rel in ("tools/a.py", "notes/README.md", ".cache/sources/x.R", "index/gams/eq.md",
                    "notes/personal/n.json", "gen/__pycache__/a.cpython-312.pyc", "gen/b.pyc", ".sealed_workspace",
                    ".git/HEAD", "tools/sub/.sealed_workspace"):
            (fb / rel).parent.mkdir(parents=True, exist_ok=True)
            (fb / rel).write_text("x\n", encoding="utf-8")
        fb_out = Path(td) / "fallback_copy"
        copy_repo(fb, fb_out, use_git=False)
        check("outside git the copy leaves out .git, .cache/, index/, notes/personal/, __pycache__, *.pyc and .sealed_workspace",
              sorted(p.relative_to(fb_out).as_posix() for p in fb_out.rglob("*") if p.is_file())
              == ["notes/README.md", "tools/a.py"])
        # (c) on a timeout the whole process group dies, a grandchild included
        hang_dir = Path(td) / "hangrepo"
        hang_dir.mkdir()
        hang = hang_dir / "hang.py"
        hang.write_text(HANG_PROBE, encoding="utf-8")
        ok_t, why_t, _ = run_selftest(hang, hang_dir, None, {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}, 3.0)
        pidf = hang_dir / "grandchild.pid"
        gpid = int(pidf.read_text()) if pidf.is_file() and pidf.read_text().strip() else None
        deadline = time.monotonic() + 5
        while gpid and _alive(gpid) and time.monotonic() < deadline:
            time.sleep(0.1)
        gone = gpid is not None and not _alive(gpid)
        if gpid and not gone:                       # do not leave it behind when the check fails
            try:
                os.kill(gpid, signal.SIGKILL)
            except OSError:
                pass
        check("on a timeout the self-test's process group is killed, its grandchild included",
              not ok_t and why_t == "timeout" and gone)
    check("spread() takes evenly spaced sites, all of them without a budget",
          spread(10, 3) == [0, 3, 6] and spread(4, None) == [0, 1, 2, 3] and spread(4, 9) == [0, 1, 2, 3])
    check("triage: a verdict line is HIGH, a print or argparse line LOW, a predicate HIGH",
          triage("return 1 if fails else 0", "main") == "HIGH" and triage('print(f"x {n}")', "main") == "LOW"
          and triage('ap.add_argument("--x", action="store_true")', "main") == "LOW"
          and triage("if tok in rem.files:", "scan") == "HIGH" and triage("x = a > b", "print_report") == "LOW")
    listed = set(TARGETS) | set(NOT_TARGETS)
    found = discover(REPO)
    check("every tool in the repository with a --self-test is a target or excluded with a reason",
          not (set(found) - listed))
    check("every target exists in the repository", all((REPO / t).is_file() for t in TARGETS))
    print(f"selftest: {'PASS' if not fails else 'FAIL'} ({len(fails)} failure(s) / {checks} checks)")
    return 1 if fails else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--target", action="append", help="repository-relative path; repeatable (default: every target)")
    ap.add_argument("--max-mutants", type=int, help="at most N mutants per target, evenly spread over the file")
    ap.add_argument("--timeout", type=float, help="seconds per mutant (default: 4x the unmutated self-test, at least 20)")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.max_mutants is not None and a.max_mutants < 1:
        ap.error("--max-mutants must be at least 1")
    found = discover(REPO)
    unlisted = [f for f in found if f not in TARGETS and f not in NOT_TARGETS]
    plan: dict[str, str | None] = {}
    for t in a.target or list(TARGETS) + unlisted:
        t = Path(t).as_posix()
        if t in NOT_TARGETS:
            print(f"  {t}: not a target ({NOT_TARGETS[t]})")
            continue
        plan[t] = TARGETS.get(t)
        if t not in TARGETS:
            print(f"  {t}: no sentinel known; killed = non-zero exit alone")
    print(f"mutate_checkers: {len(plan)} target(s), on a temporary copy of the repository")
    out = [mutate_target(REPO, t, s, a.max_mutants, a.timeout) for t, s in plan.items()]
    print()
    for r in out:
        report(r)
    m = sum(r.get("mutants", 0) for r in out)
    k = sum(r.get("killed", 0) for r in out)
    hi = sum(r.get("high", 0) for r in out)
    lo = sum(r.get("low", 0) for r in out)
    errs = [r["target"] for r in out if r.get("error")]
    print(f"\nmutate_checkers: {m} mutants, {k} killed, {m - k} survived (HIGH {hi}, LOW {lo})"
          + (f"; NOT MEASURED: {', '.join(errs)}" if errs else ""))
    if a.json:
        a.json.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    if errs:
        return 2
    return 1 if hi else 0


if __name__ == "__main__":
    sys.exit(main())
