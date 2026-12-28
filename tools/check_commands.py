#!/usr/bin/env python3
"""check_commands.py - does every command the instructions name run from the model root?

    python3 magpie-agent/tools/check_commands.py [FILE ...]   the hub, rules/, commands/, README and the stub (or FILE ...)
    python3 magpie-agent/tools/check_commands.py --self-test

The hub's rule: every command is written for the model root, with this repository at magpie-agent/. This tool takes
each `python3`, `git` and `grep` command (an inline code span that starts with one of them, a ```bash block that
holds one, or a line of a fenced block without a language), runs it in bash with the model root as the working directory,
and fails when its output shows that it was written for another folder or is not a valid command: "No such file", "outside repository", a usage error, a check that
skipped itself, a traceback, a revision or a reference that only the other repository has (FAILS holds the list). It then
runs the command from the agent folder and from a module folder: there it may stop with an error, but not end with exit 1
and no output, which reads as "nothing found".

The model root is a fixture in a temporary folder, a new copy for each command: the index generator's own fixture tree as
a git repository on the branch `develop`, with a copy of this repository (tracked and untracked files, as they are on
disk) at magpie-agent/, a git repository on the branch `main`. HOME is a folder there, git may use no protocol
(GIT_ALLOW_PROTOCOL=none), and proxies that lead nowhere are set, so a command that needs the network fails there, which
is no failure here. Nothing outside the temporary folder is read as a model or written.

A span is not run, and is counted, when it only names a program (`git`, `git diff`, `grep`) or holds a placeholder
(`<run>`, `YYYYMMDD`, `DIR`); of one with a placeholder it checks that the script or folder it names is there from the
model root. `NAME` is filled in with a switch of the fixture: a search written with it must then find the
switch in the module's code and in config/default.cfg, and in a new file that git does not track yet.

Exit 0: no command failed. 1: at least one did, or none was found to run. 2: a file named cannot be read.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(REPO / "gen"))
import mutate_checkers  # noqa: E402  - copy_repo: tracked and untracked, not ignored, files
import notes as notes_tool  # noqa: E402  - a temporary folder under no sealed-copy marker

RUNNING = "MAGPIE_AGENT_CHECK_COMMANDS"           # set for the commands run here: this tool, among them, then starts no other
NAME = "s14_grouped_b"                                # a switch of the fixture, in input.gms and in config/default.cfg
NAME_SITES = ("modules/14_yields/real_a/input.gms", "config/default.cfg", "modules/14_yields/real_a/new.gms")   # the last is not tracked yet
START = re.compile(r"(?:[A-Z_]+=\S+ +)*(?:command +)?(?:python3|git|grep)\b")
IN_BLOCK = re.compile(r"\b(?:python3|git|grep) ")
ONLY_A_NAME = re.compile(r"(?:[A-Z_]+=\S+ +)*(?:command +)?(?:python3|grep|git(?: +[a-z-]+)?)$")
PLACEHOLDER = re.compile(r"<[A-Za-z][^<>|&;\n]*>|YYYYMMDD|\.\.\.|\b(?:DIR|FILE|ID|REF|PATH|TOKEN)\b(?!=)")
FAILS = re.compile(r"No such file|can't open file|outside repository|not a git repository|^usage:|^Usage:|"
                   r"unrecognized arguments?|Traceback \(most recent call last\)|the following arguments are required|command not found|^SKIP$|^skipped$|"
                   r"invalid reference:|unknown revision|[Ii]nvalid object name|exists on disk, but not in|"
                   r"does not exist in '|is not a valid reference|pathspec '.*' did not match", re.M)
TIMEOUT = 180


def default_files() -> list[Path]:
    return [REPO / "AGENT.md", *sorted((REPO / "rules").glob("*.md")), *sorted((REPO / "commands").glob("*.md")),
            REPO / "README.md", REPO / "notes" / "README.md", REPO / "agent" / "helpers" / "session_startup.md"]


def commands(text: str) -> list[tuple[int, str, str]]:
    """(line, what to do with it, command) for each command of a Markdown text: "run", "name" (it only names a program) or
    "placeholder". A ```bash block is one command, whole; in a fenced block without a language, each line that starts with a
    program is one (with its here-document, and without the words three spaces after it); an inline span may go over a line's end."""
    out = []

    def kind(cmd: str, span: bool) -> str:
        return ("name" if span and ONLY_A_NAME.match(cmd) else
                "placeholder" if PLACEHOLDER.search(re.sub(r"\bNAME(?:\.\.\.)?", NAME, cmd)) else "run")

    def add(at: int, cmd: str, span: bool = False) -> None:
        out.append((text.count("\n", 0, at) + 1, kind(cmd, span), re.sub(r"\bNAME(?:\.\.\.)?", NAME, cmd)))
    def add_lines(at: int, block: str) -> None:
        for m in re.finditer(r"^[ \t]*(\S.*?)(?:<<'(\w+)'\n(.*?)^[ \t]*\2[ \t]*$|$)", block, re.S | re.M):
            line, end, body = m.groups()
            if START.match(line):
                doc = "" if end is None else f"<<'{end}'\n" + re.sub(r"^[ \t]+", "", body, flags=re.M) + end
                add(at + m.start(1), (re.split(r" {3,}", line)[0] if end is None else line) + doc)
    blocks = list(re.finditer(r"^( *)```(\w*)\n(.*?)^ *```", text, re.S | re.M))
    for m in blocks:
        if not m.group(2):
            add_lines(m.start(3), m.group(3))
        if m.group(2) == "bash" and IN_BLOCK.search(m.group(3)):
            add(m.start(3), re.sub(rf"^{m.group(1)}", "", m.group(3), flags=re.M).rstrip("\n"))
    rest = text
    for m in reversed(blocks):                            # blanked, so that every place keeps its line
        rest = rest[:m.start()] + re.sub(r"[^\n]", " ", m.group(0)) + rest[m.end():]
    for m in re.finditer(r"`([^`]+)`", rest):
        cmd = " ".join(m.group(1).split())
        if START.match(cmd):
            add(m.start(), cmd, span=True)
    return sorted(out)


def fixture(top: Path) -> Path:
    """The model root, with this repository in it."""
    from gams_index import selftest
    root, agent = top / "model", top / "model" / "magpie-agent"
    env = fixture_env(top)

    def g(repo: Path, *args: str) -> None:
        subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True, env=env)
    selftest.write_fixture(root)
    for rel, text in (("scripts/start_functions.R", "# start\n"), ("start.R", "# start\n"), ("output.R", "# output\n"),
                      (".gitignore", "input/*\n")):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")
    g(root, "init", "-q", "-b", "develop")
    g(root, "add", "-A")
    g(root, "commit", "-qm", "model")
    (root / ".git" / "info" / "exclude").write_text("/AGENT.md\n/AGENTS.md\n/CLAUDE.md\n/magpie-agent\n/.claude/\n",
                                                    encoding="utf-8")
    (root / NAME_SITES[2]).write_text(f"p14_new = {NAME};\n", encoding="utf-8")
    (root / "input").mkdir()
    (root / "input" / "info.txt").write_text("Used data set: rev1.2_reg.tgz\nmd5sum: 0\n", encoding="utf-8")
    mutate_checkers.copy_repo(REPO, agent)
    g(agent, "init", "-q", "-b", "main")
    g(agent, "add", "-A")
    g(agent, "commit", "-qm", "agent")
    g(agent, "update-ref", "refs/remotes/origin/main", "HEAD")
    g(agent, "remote", "add", "origin", "https://example.invalid/magpie-agent.git")
    for name in ("AGENT.md", "AGENTS.md", "CLAUDE.md"):
        shutil.copyfile(agent / "AGENT.md", root / name)
    return root


def fixture_env(top: Path) -> dict:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") and k != notes_tool.ENV}
    (top / "home").mkdir(exist_ok=True)
    env.update(HOME=str(top / "home"), GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_ALLOW_PROTOCOL="none",
               GIT_CEILING_DIRECTORIES=str(top), GIT_TERMINAL_PROMPT="0", GIT_PAGER="cat", LC_ALL="C",
               https_proxy="http://127.0.0.1:9", http_proxy="http://127.0.0.1:9", **{RUNNING: "1"}, PYTHONDONTWRITEBYTECODE="1",
               **{f"GIT_{who}_{what}": v for who in ("AUTHOR", "COMMITTER")
                  for what, v in (("NAME", "t"), ("EMAIL", "t@example.org"))})
    return env


def verdict(cmd: str, rc: int, text: str) -> str:
    """Why the command failed, "" when it did not."""
    hit = FAILS.search(text if "--help" not in cmd else re.sub(r"^usage: ", "", text, flags=re.M))
    if hit:
        line = text[text.rfind("\n", 0, hit.start()) + 1:].split("\n", 1)[0]
        return line.strip()[:200]
    if rc in (126, 127):
        return f"exit {rc}"
    if NAME in cmd and re.search(r"\bgrep\b", cmd):
        gone = [s for s in NAME_SITES if s not in text]
        if gone:
            return f"the search does not find {NAME} in {' and '.join(gone)}"
    return ""


def named_script(cmd: str, root: Path) -> str:
    """For a command with a placeholder, which is not run: whether what it starts is there, seen from the model root."""
    for script in re.findall(r"\bpython3 +([\w./-]+\.py)\b", cmd):
        if not (root / script).is_file():
            return f"no such script from the model root: {script}"
    for folder in re.findall(r"\bgit +-C +([\w./-]+)(?= |$)", cmd):
        if not (root / folder).is_dir() and not re.match(r"magpie-agent\.old-layout-", folder):   # the archive of a switch
            return f"no such folder from the model root: {folder}"
    return ""


def run_everywhere(cmd: str, master: Path, top: Path, env: dict) -> str:
    """The verdict from the model root; then, from the agent folder and a module folder, whether the command ends there with
    exit 1 and no word, which reads as an empty answer."""
    why = run_one(cmd, master, top, env)
    for name, folder in (("the agent folder", "magpie-agent"), ("a module folder", "modules/14_yields")):
        why = why or run_one(cmd, master, top, env, folder, name)
    return why


def run_one(cmd: str, master: Path, top: Path, env: dict, folder: str = ".", name: str = "") -> str:
    with tempfile.TemporaryDirectory(dir=top, prefix="run-") as td:
        root = Path(td) / "model"
        shutil.copytree(master, root, symlinks=True)
        try:
            here = root / folder
            r = subprocess.run(["bash", "-c", cmd], cwd=here, env={**env, "GIT_CEILING_DIRECTORIES": td, "PWD": str(here)},
                               stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            return f"not ended after {TIMEOUT} s"
        if name:
            return f"says nothing in {name} (exit 1, no output)" if r.returncode == 1 and not (r.stdout + r.stderr).strip() else ""
        return verdict(cmd, r.returncode, r.stdout + "\n" + r.stderr)


def check(texts: list[tuple[str, str]]) -> tuple[list[tuple[str, int, str, str]], dict[str, int]]:
    """The failures (file, line, command, why) and the number of commands run, named only, and with a placeholder."""
    found = [(f, *c) for f, t in texts for c in commands(t)]
    counts = {k: sum(1 for x in found if x[2] == k) for k in ("run", "name", "placeholder")}
    todo = sorted({x[3] for x in found if x[2] == "run"})
    base = notes_tool.self_test_tempdir()
    if base is None:
        raise OSError("no temporary folder outside a sealed copy: set TMPDIR to one")
    with tempfile.TemporaryDirectory(dir=base) as td:
        top = Path(td).resolve()
        master, env = fixture(top), fixture_env(top)
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            why = dict(zip(todo, pool.map(lambda c: run_everywhere(c, master, top, env), todo)))
        why.update({cmd: named_script(cmd, master) for _, _, k, cmd in found if k == "placeholder"})
    return [(f, ln, cmd, why[cmd]) for f, ln, k, cmd in found if k != "name" and why[cmd]], counts


DEPLOY = "python3 magpie-agent/tools/deploy_hub.py"
DEPLOY_TEXTS = {"README.md": 2, "agent/helpers/session_startup.md": 1, "commands/bootstrap.md": 1, "commands/magpie-update.md": 1,
                "rules/after_the_switch.md": 1}


def text_checks() -> list[tuple[str, bool]]:
    """Facts that the texts share with the scripts and with one another."""
    out = []
    texts = {p.relative_to(REPO).as_posix(): p.read_text(encoding="utf-8") for p in default_files()}
    runs = {f: sum(c.split("\n").count(DEPLOY) for _, _, c in commands(t)) for f, t in texts.items()}
    out.append(("one script deploys the hub (tools/deploy_hub.py, with its own self-test): the README names its command twice, the stub, "
                "/bootstrap, /magpie-update and after_the_switch once, and no text writes a copy of the hub in another way",
                {f: n for f, n in runs.items() if n} == DEPLOY_TEXTS
                and not any(re.search(r"HEAD:AGENT\.md\S* *>|>\s*\S*(?:AGENT|CLAUDE|AGENTS)\.md|\b(?:cp|mv)\b[^`\n]*(?<![A-Z_])(?:AGENT|CLAUDE)\.md", t)
                            for t in texts.values())))
    old = [f"{f}: {m}" for f, t in texts.items() for m in re.findall(r"python3 (?:gen|tools|preproc)/\S+", t)]
    out.append((f"no text names a script of this repository without its folder, magpie-agent/{': ' + '; '.join(old) if old else ''}", not old))
    out.append(("README and bootstrap: the line that keeps the agent folder out of the model repository has no final slash (git takes "
                "`/magpie-agent/` for a folder only, not for a link)",
                all(re.search(r"^\s*/magpie-agent$|`/magpie-agent`", texts[f], re.M) and not re.search(r"^\s*/magpie-agent/$|`/magpie-agent/`", texts[f], re.M)
                    for f in ("README.md", "commands/bootstrap.md"))))
    heads = re.findall(r"^#+ (.+)$", re.sub(r"^```.*?^```", "", texts["AGENT.md"], flags=re.S | re.M), re.M)
    out.append(("README, Open models: the first and the last heading that it gives are those of the hub",
                f'"{heads[0]}" and "{heads[-1]}"' in " ".join(texts["README.md"].split())))
    return out


def self_test() -> int:
    checks: list[tuple[str, bool]] = text_checks()
    good = ("`python3 magpie-agent/gen/pins.py`", "`git grep --untracked -nw NAME main.gms core modules config scripts`",
            "`git grep --untracked -nwi\nNAME main.gms core modules config scripts`", "`git -C magpie-agent show HEAD:AGENT.md`",
            "`git status --short`", "`git -C magpie-agent switch main`", "`command grep -rnw NAME modules config`", "`python3 magpie-agent/gen/pins.py --help`",
            "   ```bash\n   for f in AGENT.md; do\n     git -C magpie-agent show HEAD:AGENT.md | cmp -s - \"${f}\" && echo same\n   done\n   ```")
    bad = (("`python3 gen/status.py`", "No such file"), ("`git grep -n NAME -- ../modules`", "outside repository"),
           ("`python3 magpie-agent/gen/pins.py --no-such-flag`", "usage:"), ("`git diff-tree --stat`", "usage:"),
           ("`command grep -rnwi --include='*.gms'`", "Usage:"), ("`git show HEAD:AGENT.md`", "exists on disk, but not in"),
           ("`git grep --untracked -nw NAME -- main.gms core modules`", "does not find"),
           ("`git grep -nw NAME main.gms core modules config scripts`", "does not find"), ("`git switch main`", "invalid reference"),
           ("```bash\n[ ! -e main.gms ] && git status || echo SKIP\n```", "SKIP"),
           ("```bash\ncd magpie-agent && git show HEAD:no.md\n```", "does not exist in '"))
    aside = {"`git`": "name", "`git diff`": "name", "`command grep`": "name", "`python3`": "name",
             "`git show <rev>:<file>`": "placeholder", "`python3 magpie-agent/gen/pins.py --run <run>`": "placeholder",
             "`git log -p >/dev/null 2>&1`": "run", "`GIT_X=1 git diff`": "name", "`git log '@{u}..HEAD'`": "run"}
    checks.append(("spans that only name a program, and spans with a placeholder, are told from commands",
                   all([c[1] for c in commands(t)] == [k] for t, k in aside.items())))
    sample = "# a\n\n```bash\ngit status\n```\n\n`gen/status.py` and `cat x`\n`git\nstatus -s`\n"
    form = ("Text.\n\n```\npython3 magpie-agent/tools/notes.py --personal --for NAME...   the notes about each name\n"
            "python3 magpie-agent/gen/pins.py --run <run>\nsome output\n```\n\n- a list\n\n  ```\n"
            "  python3 magpie-agent/tools/notes.py --add - <<'EOF'\n  { }\n  EOF\n  ```\n")
    checks.append(("the lines of a block without a language are read, a here-document with its line", commands(form) == [
                       (4, "run", f"python3 magpie-agent/tools/notes.py --personal --for {NAME}"),
                       (5, "placeholder", "python3 magpie-agent/gen/pins.py --run <run>"), (12, "run", "python3 magpie-agent/tools/notes.py --add - <<'EOF'\n{ }\nEOF")]))
    checks.append(("a command keeps its line: a block's first line, a span's first line; a file name and another program"
                   " are no command", commands(sample) == [(4, "run", "git status"), (8, "run", "git status -s")]))
    bad += (("`python3 magpie-agent/gen/no_such.py --run <run>`", "no such script"), ("`python3 gen/pins.py --run <run>`", "no such script"),
            ("`git -C agent show <rev>:AGENT.md`", "no such folder"), ("```\npython3 gen/pins.py   says which clone\n```", "No such file"),
            ("```\npython3 tools/notes.py --personal\n```", "No such file"),
            ("`python3 -c 'raise ValueError(1)'`", "Traceback"), ("`git log --no-such-flag`", "unrecognized argument"),
            ("`git grep --untracked -nw NAME -- main.gms core modules config scripts`", "says nothing in the agent folder"),
            ("`git status --short --ignored -- magpie-agent | command grep magpie`", "says nothing in the agent folder"))
    texts = [(f"good{i}", t) for i, t in enumerate(good)] + [(f"bad{i}", t) for i, (t, _) in enumerate(bad)]
    fails, counts = check(texts)
    why = {f: w for f, _, _, w in fails}
    for i, t in enumerate(good):
        checks.append((f"accepted: {t.strip()[:70]!r}", f"good{i}" not in why))
    for i, (t, w) in enumerate(bad):
        checks.append((f"refused ({w}): {t[:70]!r}", w in why.get(f"bad{i}", "")))
    checks.append(("every sample was run", counts == {"run": len(good) + len(bad) - 3, "name": 0, "placeholder": 3}))
    failed = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"  {'ok  ' if ok else 'FAIL'} {n}")
    for f in fails if failed else ():
        print("     ", f)
    print(f"selftest: {'PASS' if not failed else 'FAIL'} ({len(failed)} failure(s) / {len(checks)} checks)")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", type=Path, metavar="FILE")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if os.environ.get(RUNNING):
        print("run by this check itself: nothing done")
        return 0
    if a.self_test:
        return self_test()
    try:
        texts = [(p.resolve().relative_to(REPO).as_posix() if p.resolve().is_relative_to(REPO) else str(p),
                  p.read_text(encoding="utf-8")) for p in a.files or default_files()]
    except OSError as err:
        print(err, file=sys.stderr)
        return 2
    fails, n = check(texts)
    for f, ln, cmd, why in fails:
        print(f"FAIL {f}:{ln}: `{cmd if len(cmd) < 160 else cmd[:157] + '...'}`\n       {why}")
    print(f"{n['run']} commands run from the model root, {len(fails)} failed; not run: {n['placeholder']} with a placeholder,"
          f" {n['name']} that only name a program")
    return 1 if fails or not n["run"] else 0


if __name__ == "__main__":
    sys.exit(main())
