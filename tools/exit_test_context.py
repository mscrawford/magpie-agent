#!/usr/bin/env python3
"""exit_test_context.py - the scripted exit test of the context check.

    python3 magpie-agent/tools/exit_test_context.py              the scenario, then the scenario against each mutant
    python3 magpie-agent/tools/exit_test_context.py --no-mutants the scenario alone

The hub tells the agent to run the status command and to treat whatever it read under an old context token
as void; gen/status.py prints the token and rebuilds a stale index, and tools/context_hook.py tells the agent
when the token moved under it. This test drives both through their command lines, on a fixture model tree
in a git repository the test builds in a temporary folder, with a copy of this repository made from git (its
tracked and untracked, not ignored, files): the workspace's own trees, index and cache are never used.

The scenario (each step a check; the hook is fed the JSON Claude Code sends, on standard input):

  1  commit one: the status command builds the index; the index answers the description of a named symbol
     (pm_x) with commit one's key. The hook is silent on the status run and on reads of index/. A read of
     index/ after a tracked file was touched (same content) leaves .git/index as it was: the hook's git
     status takes no optional lock; a plain git status after the same touch does rewrite it (the control).
  2  checkout of commit two, where pm_x's description differs: the next read of index/ is told once, with
     both tokens, and the read after it is not; the status command says STALE (report only) with a new token,
     then rebuilds, and the index answers commit two's key.
  3  back on commit one: told once; the status command restores the index from the cache (a cache hit), with
     commit one's token and answer.
  4  an uncommitted edit of the declarations file: STALE, "1 uncommitted file(s)", another token; a Bash
     command naming index/ is told once; a rebuild answers the edited key; the revert is a cache hit again.
  5  the generator version changes (a line added to the generator's source in the copy): another token, the
     cached build of the same tree is not used (built, not restored); the revert is a cache hit.
  6  the input data on disk change (a header of a listed input file): the tree hash is unchanged but the
     token moves, told once, and the index is built, not restored; the revert is a cache hit.
  7  a checkout of a commit whose configuration names other input data than input/info.txt on disk: the
     input line says DIFFERS and names both sides.
  8  a second session that reads index/ before any status run is told so once.
  9  a status run is recorded by its PostToolUse, from the token it printed: a run that hides its lines
     (> /dev/null) in a command that then reads index/ is judged as a read, and is told; a hidden run's
     PostToolUse (no context line in its output) and a refused run (a PreToolUse, then no PostToolUse)
     record nothing, so the next read is told; a run that printed its lines and exited 1 (report only)
     counts.
  10 the launch folder holds installed entries (--install --settings into the copy's own .claude/, as for a
     session started in the agent folder) whose PreToolUse matcher is narrowed to Read. Every entry Claude
     Code would run for an event is run, the shipped ones (of the copy's .claude/settings.json, given
     --magpie-root because the fixture model is not the folder above the copy) and the installed ones (by
     sh -c, as written): the shipped PreToolUse does not step aside, says once that the entry is stale,
     and tells a Bash read of index/ after a change; the installed PostToolUse records the status run; a
     Read after another change, which both PreToolUse entries see, is told once.
  Throughout: the hook process exits 0, prints nothing or one JSON object, and says nothing when nothing
  changed.

The mutants: the test must FAIL when the check is disabled, so it then runs the scenario against copies with
one change each, and passes only when every mutant fails at least one check that the unmutated scenario
passed (a check that fails on the unmutated code kills nothing; a mutant whose scenario raises is reported
as killed by the error):

  hook-compare      tools/context_hook.py never sees a change on a read (seen != token is False)
  hook-exit         tools/context_hook.py exits 1 as a hook (caught only because the process exit code is
                    no longer swallowed: the installed command's || true is what keeps a call unblocked)
  hook-git-lock     the hook's git status takes optional locks again (gen/gams_index/common.py)
  status-stale      gen/status.py serves a stale index as fresh (ensure_index's first check)
  build-tree-hash   the freshness check ignores the tree's content hash (gen/gams_index/build.py)
  hook-hidden       a redirection never hides a status run's lines (_hides_stdout returns False)
  hook-pre-records  the PreToolUse of a status run records the token (the run need not happen)
  hook-post-any     the PostToolUse records a status run whatever its output says
  hook-narrow       every matcher covers every tool (the shipped run steps aside for a narrowed entry)

Which cases gen/status.py --self-test already covers (in-process, not through the command line): a build
at one commit, a stale second commit with a new symbol that a rebuild adds, a restore on returning, an
uncommitted edit (STALE, token changes), a cached build of another generator version refused, other input
data (another key, a rebuild), and the input mismatch line. This test reuses its fixture
(gen/gams_index/selftest.write_fixture) and repeats those cases end to end, with the hook between them.

Exit 0: the scenario passed and every mutant failed it. 1: a check failed, or a mutant passed. 2: the test
could not be set up (a mutation anchor not found, no temporary folder).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "gen"))
sys.path.insert(0, str(REPO / "tools"))

from gams_index import selftest as fixtures  # noqa: E402
import mutate_checkers  # noqa: E402  - copy_repo: tracked and untracked, not ignored, files
import notes as notes_tool  # noqa: E402  - a temporary folder under no sealed-copy marker

KEYS = {"one": "kestrel", "two": "osprey", "edit": "heron"}
MUTANTS = {
    "hook-compare": ("tools/context_hook.py", "        elif reads and seen != token:\n", "        elif reads and False:\n"),
    "hook-exit": ("tools/context_hook.py", "    return 0  # the hook's exit code\n", "    return 1  # the hook's exit code\n"),
    "hook-git-lock": ("gen/gams_index/common.py", '["git", "--no-optional-locks", "-C", str(root), "status"',
                      '["git", "-C", str(root), "status"'),
    "status-stale": ("gen/status.py",
                     '    state, why = builder.check_index(out, root, ident)\n    if state == "fresh":\n'
                     "        return state, why, ident\n",
                     '    state, why = builder.check_index(out, root, ident)\n    if state in ("fresh", "stale"):\n'
                     '        return "fresh", why, ident\n'),
    "build-tree-hash": ("gen/gams_index/build.py",
                        '    if man.get("tree", {}).get("content_hash") != ident["content_hash"]:\n',
                        "    if False:\n"),
    "hook-hidden": ("tools/context_hook.py", '    """Whether these redirections send standard output anywhere but the tool\'s result."""\n',
                    '    """Whether these redirections send standard output anywhere but the tool\'s result."""\n    return False\n'),
    "hook-pre-records": ("tools/context_hook.py", "    if not post and status_run:\n        reads = False",
                         '    if not post and status_run:\n        reads, verdict = False, ("seen", token_fn())'),
    "hook-post-any": ("tools/context_hook.py",
                      '    verdict = response_verdict(event) if (post and status_run) else ("", None)',
                      '    verdict = ("seen", token_fn()) if (post and status_run) else ("", None)'),
    "hook-narrow": ("tools/context_hook.py", '    if matcher in (None, "", "*"):\n        return True\n',
                    "    if True:\n        return True\n"),
}


class SetupError(Exception):
    pass


def scenario(agent: Path, work: Path, quiet: bool = False) -> list[tuple[str, bool]]:
    """Run the scenario against the agent repository `agent` (a copy). Returns (check, passed)."""
    results: list[tuple[str, bool]] = []

    def expect(name: str, cond) -> None:
        results.append((name, bool(cond)))
        if not quiet:
            print(("ok   " if cond else "FAIL ") + name)

    model, ns, state = work / "model", work / "notes-store", work / "hook-state"
    empty = work / "empty-notes"
    empty.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, notes_tool.ENV: str(empty), "PYTHONDONTWRITEBYTECODE": "1"}
    index = agent / "index" / "gams"

    def g(*args: str) -> str:
        return subprocess.run(["git", "-C", str(model), "-c", "user.name=t", "-c", "user.email=t@example.org",
                               "-c", "commit.gpgsign=false", *args], check=True, capture_output=True, text=True).stdout.strip()

    last = {"out": ""}

    def status(*flags: str) -> tuple[int, dict]:
        r = subprocess.run([sys.executable, str(agent / "gen" / "status.py"), "--magpie-root", str(model),
                            "--index", str(index), "--cache", str(agent / ".cache" / "index"), "--expect", "none",
                            "--notes-store", str(ns), "--r-index", str(agent / "index" / "r"),
                            "--r-repo", str(work / "no-clones"), *flags],
                           capture_output=True, text=True, env=env, timeout=300)
        last["out"] = r.stdout
        lines = {ln.split(" ", 1)[0]: ln for ln in r.stdout.splitlines() if ln.strip()}
        return r.returncode, {**lines, "token": lines.get("context", "context ?").split()[1], "all": r.stdout + r.stderr}

    def answer() -> str:
        """pm_x's description, as the index gives it."""
        try:
            d = json.loads((index / "declarations_index.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return "<no index>"
        for grp in d.get("groups", []):
            for s in grp.get("symbols", []):
                if s.get("name") == "pm_x":
                    return s.get("description", "")
        return "<pm_x not in the index>"

    hook_log: list[tuple[int, str]] = []

    def message(stdout: str) -> str:
        if not stdout.strip():
            return ""
        try:
            out = json.loads(stdout)["hookSpecificOutput"]
            return out.get("additionalContext") or out.get("permissionDecisionReason") or "<empty message>"
        except (ValueError, KeyError, TypeError):
            return "<not JSON: " + stdout[:80] + ">"

    def event(tool: str, session: str, inp: dict, response=None) -> dict:
        ev = {"session_id": session, "transcript_path": str(work / "t.jsonl"), "cwd": str(agent),
              "hook_event_name": "PreToolUse" if response is None else "PostToolUse", "tool_name": tool,
              "tool_input": inp, "tool_use_id": "toolu_x"}
        return ev if response is None else {**ev, "tool_response": response}

    def hook(tool: str, session: str = "S1", response=None, **inp) -> str:
        r = subprocess.run([sys.executable, str(agent / "tools" / "context_hook.py"), "--magpie-root", str(model),
                            "--state-dir", str(state), *(["--post"] if response is not None else [])],
                           input=json.dumps(event(tool, session, inp, response)), capture_output=True, text=True,
                           env=env, timeout=60)
        hook_log.append((r.returncode, r.stdout))
        return message(r.stdout)

    def read_index() -> str:
        return hook("Read", file_path="index/gams/declarations_index.json")

    run_cmd = f"python3 gen/status.py --magpie-root {shlex.quote(str(model))}"

    def printed(out: str | None = None) -> dict:
        """The tool_response of a Bash call that printed `out` (default: the last status command's lines)."""
        return {"stdout": last["out"] if out is None else out, "stderr": "", "interrupted": False, "isImage": False}

    def status_run(command: str = run_cmd, response=None, session: str = "S1") -> str:
        """A status run as Claude Code reports it: its PreToolUse, then its PostToolUse with what it printed."""
        return (hook("Bash", session=session, command=command)
                + hook("Bash", session=session, response=response or printed(), command=command))

    def set_key(key: str) -> None:
        (model / "core" / "declarations.gms").write_text(f"parameters\n pm_x(j) {key} answer (1)\n;\n", encoding="utf-8")

    # the fixture: three commits, and input data on disk as commit one's configuration names them
    fixtures.write_fixture(model)
    (model / "input").mkdir(exist_ok=True)
    (model / "input" / "info.txt").write_text("Used data set: rev1.2_reg.tgz\nmd5sum: 0\n\nUsed data set: rev1.2_cell.tgz\n",
                                              encoding="utf-8")
    (model / ".gitignore").write_text("/input/\n", encoding="utf-8")
    g("init", "-q")
    set_key(KEYS["one"])
    g("add", "-A")
    g("commit", "-qm", "one")
    one = g("rev-parse", "HEAD")
    set_key(KEYS["two"])
    g("commit", "-qam", "two")
    two = g("rev-parse", "HEAD")
    g("checkout", "-q", one)
    cfg = model / "config" / "default.cfg"
    cfg.write_text(cfg.read_text(encoding="utf-8").replace("rev1.2_cell.tgz", "rev2_cell.tgz"), encoding="utf-8")
    g("commit", "-qam", "three: other input data")
    three = g("rev-parse", "HEAD")
    g("checkout", "-q", one)

    # 1
    rc, s = status()
    t1 = s["token"]
    expect("1 commit one: the status command builds the index and exits 0",
           rc == 0 and s.get("gams", "").startswith("gams     built"))
    expect("1 the index answers commit one's description of pm_x", KEYS["one"] in answer())
    expect("1 the hook is silent on the status run and on reads while the token holds",
           status_run() == "" and read_index() == "" and read_index() == "")
    gi, tracked = model / ".git" / "index", model / "core" / "declarations.gms"

    def touch_and_stat() -> tuple:
        t = time.time() + 5
        os.utime(tracked, (t, t))
        st = gi.stat()
        return st.st_mtime_ns, st.st_size, st.st_ino
    before = touch_and_stat()
    heard = read_index()
    after = gi.stat()
    expect("1 a read of index/ after a touched file (same content): silent, and .git/index is not rewritten",
           heard == "" and before == (after.st_mtime_ns, after.st_size, after.st_ino))
    before = touch_and_stat()
    time.sleep(0.05)
    g("status", "--porcelain")
    after = gi.stat()
    expect("1 control: a plain git status after the same touch does rewrite .git/index",
           before != (after.st_mtime_ns, after.st_size, after.st_ino))

    # 2
    g("checkout", "-q", two)
    told = read_index()
    expect("2 commit two: the next read of index/ is told, with the old token, that what it read is void",
           t1 in told and "void" in told and "gen/status.py" in told)
    expect("2 told once: the next reads are not", read_index() == "" and hook("Grep", pattern="pm_x", path="index") == "")
    rc, s = status("--no-build")
    t2 = s["token"]
    expect("2 report only: STALE, exit 1, another token, the one the hook named",
           rc == 1 and "STALE" in s.get("gams", "") and t2 != t1 and f"{t1} -> {t2}" in told)
    rc, s = status()
    expect("2 the status command rebuilds, and the index answers commit two's description",
           rc == 0 and s.get("gams", "").startswith("gams     built") and KEYS["two"] in answer() and KEYS["one"] not in answer())
    expect("2 after the status run the hook is silent", status_run() == "" and read_index() == "")

    # 3
    g("checkout", "-q", one)
    told = read_index()
    rc, s = status()
    expect("3 back on commit one: told once (new token -> old one)", f"{t2} -> {t1}" in told and read_index() == "")
    expect("3 the status command restores the index from the cache, with commit one's token and answer",
           rc == 0 and "restored from the cache" in s.get("gams", "") and s["token"] == t1 and KEYS["one"] in answer())
    status_run()

    # 4
    set_key(KEYS["edit"])
    rc, s = status("--no-build")
    t3 = s["token"]
    expect("4 an uncommitted edit: STALE, exit 1, one uncommitted file, another token",
           rc == 1 and "STALE" in s.get("gams", "") and "1 uncommitted file(s)" in s.get("context", "") and t3 not in (t1, t2))
    told = hook("Bash", command="cat index/gams/declarations_index.md")
    expect("4 a Bash command naming index/ is told once", f"{t1} -> {t3}" in told and hook("Bash", command="ls index/gams") == "")
    rc, s = status()
    expect("4 the rebuild answers the edited description", rc == 0 and "built" in s.get("gams", "") and KEYS["edit"] in answer())
    g("checkout", "--", "core/declarations.gms")
    rc, s = status()
    expect("4 the revert is a cache hit with commit one's token",
           "restored from the cache" in s.get("gams", "") and s["token"] == t1 and KEYS["one"] in answer())
    status_run()

    # 5
    gen = agent / "gen" / "gams_index" / "common.py"
    gen_text = gen.read_text(encoding="utf-8")
    gen.write_text(gen_text + "\n# a new generator version\n", encoding="utf-8")
    told = read_index()
    rc, s = status()
    expect("5 a new generator version: another token, told once",
           s["token"] != t1 and f"{t1} -> {s['token']}" in told and read_index() == "")
    expect("5 the cached build of the same tree is not used: built, not restored",
           rc == 0 and s.get("gams", "").startswith("gams     built") and KEYS["one"] in answer())
    gen.write_text(gen_text, encoding="utf-8")
    rc, s = status()
    expect("5 the generator restored: a cache hit with commit one's token",
           "restored from the cache" in s.get("gams", "") and s["token"] == t1)
    status_run()

    # 6
    data = model / "modules" / "14_yields" / "input" / "f14_yields.cs3"
    data_text = data.read_text(encoding="utf-8")
    data.write_text(data_text.replace("Yields", "Other yields", 1), encoding="utf-8")
    told = read_index()
    rc, s = status()
    expect("6 other input data on disk: the token moves, told once",
           data_text != data.read_text(encoding="utf-8") and s["token"] != t1 and f"{t1} -> {s['token']}" in told
           and read_index() == "")
    expect("6 no cache hit for other input data: built, not restored", rc == 0 and s.get("gams", "").startswith("gams     built"))
    data.write_text(data_text, encoding="utf-8")
    rc, s = status()
    expect("6 the data restored: a cache hit with commit one's token",
           "restored from the cache" in s.get("gams", "") and s["token"] == t1)

    # 7
    expect("7 on commit one the data on disk are the ones the configuration names",
           "are the ones config/default.cfg names" in s.get("input", ""))
    g("checkout", "-q", three)
    rc, s = status()
    inp = s.get("input", "")
    expect("7 a commit whose configuration names other input data: the input line says DIFFERS and names both sides",
           "DIFFERS" in inp and "On disk only: rev1.2_cell.tgz" in inp and "Named only: rev2_cell.tgz" in inp)
    g("checkout", "-q", one)

    # 8
    first = hook("Read", session="S2", file_path="index/gams/role_map.md")
    expect("8 a session that reads index/ before any status run is told so once",
           "no run of the status command" in first and hook("Read", session="S2", file_path="index/gams/role_map.md") == "")

    told_n = sum(1 for _, o in hook_log if o.strip())
    expect("1-8 the hook spoke exactly 6 times: once for each of the five changes it met, once for the session "
           "without a status run, never otherwise", told_n == 6)

    # 9
    rc, s = status()
    t9 = s["token"]
    expect("9 a status run that printed its lines is recorded by its PostToolUse: silent, and so is the next read",
           status_run() == "" and read_index() == "")
    set_key(KEYS["edit"])
    told = hook("Bash", command=f"{run_cmd} > /dev/null && cat index/gams/declarations_index.md")
    rc, s = status("--no-build")
    t10 = s["token"]
    expect("9 a status run that hides its lines, then a read of index/ in the same command: told, as a read",
           t10 != t9 and f"{t9} -> {t10}" in told)
    g("checkout", "--", "core/declarations.gms")
    rc, s = status("--no-build")
    tail = s["all"].strip().splitlines()[-1]
    expect("9 a run whose output has no context line (| tail -1) records nothing: the next read is told",
           not tail.startswith("context") and status_run(command=f"{run_cmd} | tail -1", response=printed(tail + "\n")) == ""
           and f"{t10} -> {t9}" in read_index())
    set_key(KEYS["edit"])
    expect("9 a refused run (a PreToolUse, no PostToolUse) records nothing: the next read is told",
           hook("Bash", command=run_cmd) == "" and f"{t9} -> {t10}" in read_index())
    g("checkout", "--", "core/declarations.gms")
    set_key(KEYS["two"])
    rc, s = status("--no-build")
    t_stale = s["token"]
    expect("9 a run that printed its lines and exited 1 (STALE, report only) counts: the next read is silent",
           rc == 1 and t_stale not in (t9, t10) and status_run(response={**printed(), "exit_code": rc}) == ""
           and read_index() == "")
    g("checkout", "--", "core/declarations.gms")

    # 10
    launch = agent / ".claude"
    local = launch / ("settings" + ".local.json")
    r = subprocess.run([sys.executable, str(agent / "tools" / "context_hook.py"), "--install", "--settings", str(local),
                        "--magpie-root", str(model)], capture_output=True, text=True, env=env, timeout=60)
    d = json.loads(local.read_text(encoding="utf-8"))
    d["hooks"]["PreToolUse"][-1]["matcher"] = "Read"
    local.write_text(json.dumps(d, indent=2) + "\n", encoding="utf-8")
    shipped = json.loads((launch / "settings.json").read_text(encoding="utf-8"))
    run_env = {**env, "CLAUDE_PROJECT_DIR": str(agent)}
    claude_log: list[tuple[int, str]] = []

    def claude(tool: str, session: str, response=None, **inp) -> list[str]:
        """Every hook Claude Code would run for this call (shipped and installed), in the settings' order."""
        ev_name = "PreToolUse" if response is None else "PostToolUse"
        said = []
        for sett, is_shipped in ((shipped, True), (json.loads(local.read_text(encoding="utf-8")), False)):
            for grp in sett.get("hooks", {}).get(ev_name, []):
                m = grp.get("matcher")
                if m not in (None, "", "*") and not re.fullmatch(m, tool):
                    continue
                for hk in grp.get("hooks", []):
                    cmd = hk["command"]
                    if is_shipped:
                        cmd = cmd.replace("--shipped", f"--shipped --magpie-root {shlex.quote(str(model))}")
                    r = subprocess.run(["sh", "-c", cmd], input=json.dumps(event(tool, session, inp, response)),
                                       capture_output=True, text=True, env=run_env, cwd=str(agent), timeout=60)
                    claude_log.append((r.returncode, r.stdout))
                    if message(r.stdout):
                        said.append(message(r.stdout))
        return said
    rc, s = status()
    t11 = s["token"]
    pre = claude("Bash", "S3", command=run_cmd)
    post = claude("Bash", "S3", response=printed(), command=run_cmd)
    expect("10 a narrowed installed entry: the shipped PreToolUse acts and says once that it is stale, naming the "
           "matcher and the repair; the installed PostToolUse records the run",
           r.returncode == 0 and len(pre) == 1 and "matcher" in pre[0] and "--install --settings" in pre[0]
           and post == [] and claude("Read", "S3", file_path="index/gams/role_map.md") == [])
    set_key(KEYS["edit"])
    rc, s = status("--no-build")
    t12 = s["token"]
    told = claude("Bash", "S3", command="ls index/gams")
    expect("10 a Bash read of index/ after a change (the narrowed entry does not see Bash): told once, by the shipped run",
           len(told) == 1 and f"{t11} -> {t12}" in told[0] and claude("Bash", "S3", command="ls index/gams") == [])
    g("checkout", "--", "core/declarations.gms")
    told = claude("Read", "S3", file_path="index/gams/role_map.md")
    expect("10 a Read after another change, seen by both PreToolUse entries: told once",
           len(told) == 1 and f"{t12} -> {t11}" in told[0])

    # throughout
    log = hook_log + claude_log
    expect("the hook always exited 0 and printed nothing or one JSON object",
           all(rc == 0 for rc, _ in log) and all(not o.strip() or isinstance(json.loads(o), dict) for _, o in log))
    return results


def mutate(copy: Path, rel: str, old: str, new: str) -> None:
    f = copy / rel
    text = f.read_text(encoding="utf-8")
    if text.count(old) != 1:
        raise SetupError(f"mutation anchor found {text.count(old)} times in {rel} (want 1): the test is out of date")
    f.write_text(text.replace(old, new), encoding="utf-8")


def run_one(tmp: Path, name: str, mutant: tuple[str, str, str] | None, quiet: bool) -> list[tuple[str, bool]]:
    work = tmp / name
    agent = work / "agent"
    mutate_checkers.copy_repo(REPO, agent)
    if mutant:
        mutate(agent, *mutant)
    return scenario(agent, work, quiet=quiet)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-mutants", action="store_true", help="run the scenario alone")
    a = ap.parse_args(argv)
    base = notes_tool.self_test_tempdir()
    if base is None:
        return 2
    with tempfile.TemporaryDirectory(dir=base) as t:
        tmp = Path(os.path.realpath(t))
        try:
            res = run_one(tmp, "plain", None, quiet=False)
            passed = sum(ok for _, ok in res)
            green = {c for c, ok in res if ok}
            print(f"scenario: {passed}/{len(res)} checks passed")
            survivors, killed = [], []
            if not a.no_mutants:
                for name, mut in MUTANTS.items():
                    try:
                        r = run_one(tmp, name, mut, quiet=True)
                    except SetupError:
                        raise
                    except Exception as err:  # noqa: BLE001 - the mutant broke the scenario itself
                        killed.append(name)
                        print(f"mutant {name}: FAILED the test, as it must: the scenario raised {type(err).__name__}: {err}")
                        continue
                    fails = [c for c, ok in r if not ok and c in green]
                    (killed if fails else survivors).append(name)
                    print(f"mutant {name}: " + (f"FAILED the test ({len(fails)} of {len(r)} checks), as it must; first: {fails[0]}"
                                                if fails else "PASSED the test: the test does not catch this mutant"))
        except SetupError as err:
            print(f"exit test: cannot run: {err}")
            return 2
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    good = passed == len(res) and not survivors
    print(f"exit test: {'PASS' if good else 'FAIL'} ({passed}/{len(res)} checks"
          + ("" if a.no_mutants else f"; {len(killed)} of {len(MUTANTS)} mutants failed it") + ")")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
