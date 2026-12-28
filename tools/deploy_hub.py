#!/usr/bin/env python3
"""deploy_hub.py - write the copies of the hub (AGENT.md of this repository) that sessions load in the model root.

    python3 magpie-agent/tools/deploy_hub.py             write AGENT.md, CLAUDE.md and AGENTS.md in the model root
    python3 magpie-agent/tools/deploy_hub.py CLAUDE.md   write only the copies named
    python3 magpie-agent/tools/deploy_hub.py --check     say what is there and what a run would do; write nothing
    python3 magpie-agent/tools/deploy_hub.py --self-test

Run it in the model root, the folder that holds main.gms. Anywhere else it writes nothing, says why and exits 1. With
--magpie-root DIR it writes in DIR instead: for an agent folder that is not magpie-agent in the model root.

Claude Code loads CLAUDE.md; OpenCode loads AGENTS.md and not CLAUDE.md. The copies are the hub of this repository's HEAD,
not of its working tree. What happens to a file that is there already:

  the same bytes as the hub, or a link to it              left as it is
  an AGENTS.md with a text that is not a hub's            left as it is: OpenCode then loads it and not the hub
  anything else                                           moved into magpie-agent.moved-files/, then written

That folder lies in the model root. It holds its own .gitignore, so the model's git shows nothing of it. This script never
deletes or writes over a file that it did not make itself in the same run, also when a run is stopped half-way: the new copy
is written in that folder, the old file is renamed to a name there that is not in use, and the new copy takes the free name.
A link is moved as a link; the file it points to is not touched.

Exit 0: the copies are in place (with --check: nothing to do). 1: nothing was written, for the reason printed, or a copy
could not be written (with --check: a run would write something). 2: a bad argument.
"""
from __future__ import annotations

import argparse
import contextlib
import os
import re
import shlex
import signal
import stat
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "gen"))
import model_root  # noqa: E402
from agent_commands import exact_command  # noqa: E402

COPIES = ("AGENT.md", "CLAUDE.md", "AGENTS.md")
USERS = "AGENTS.md"                                      # the one name where a file of the user's own stays
TITLE = "# MAgPIE agent"                                 # the hub's first line, whole
OLD_TITLE = "# MAgPIE Model - "                          # how the first line of the old layout's hub begins
REMEDY = "Before you answer, read the file AGENT.md in this folder completely and follow it."
MOVED = "magpie-agent.moved-files"                       # in the model root: what stood where a copy was written
ARCHIVE = "magpie-agent.old-layout-"


class Refused(Exception):
    pass


# ---- the hub, and what a file is ----

def git(repo: Path, *args: str, data: bytes | None = None) -> bytes | None:
    """git in `repo`, whatever GIT_DIR and the like name; None when it fails. It fetches nothing."""
    env = {k: v for k, v in os.environ.items() if k not in model_root.GIT_PLACE}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="none")
    try:
        r = subprocess.run(["git", "--no-optional-locks", "-C", str(repo), *args], input=data, capture_output=True, env=env)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def is_hub(data: bytes | None) -> bool:
    """Whether a text begins with a hub's title, of this layout or the old one: a hub, edited or not."""
    line = (data or b"").split(b"\n", 1)[0].decode("utf-8", "replace").lstrip("\ufeff").rstrip()
    return line == TITLE or line.startswith(OLD_TITLE)


def head_hub(repo: Path = REPO) -> bytes:
    """The hub at HEAD. Raises Refused with the reason when there is none."""
    top = git(repo, "rev-parse", "--show-toplevel")
    if top is None or Path(os.fsdecode(top.rstrip(b"\n"))).resolve() != repo.resolve():
        raise Refused(f"git does not work on the agent folder {repo} (git is missing or refuses the folder, or it is a copy without "
                      f"its own .git; `git -C {repo} status` shows which), so the hub of its last commit cannot be read")
    hub = git(repo, "show", "HEAD:AGENT.md")
    if hub is None or hub.split(b"\n", 1)[0].decode("utf-8", "replace") != TITLE:
        raise Refused(f"the last commit of {repo} holds no hub of this layout: see rules/after_the_switch.md")
    return hub


def read(p: Path) -> bytes | None:
    """The bytes of a file, through a link; None for a folder, a dead link or a file that cannot be read."""
    try:
        return p.read_bytes() if stat.S_ISREG(os.stat(p).st_mode) else None
    except OSError:
        return None


def look(p: Path, hub: bytes, repo: Path) -> tuple[str, str]:
    """(what a run does with this name, why): write, keep, move, or leave (a file of the user's own at AGENTS.md)."""
    if not os.path.lexists(p):
        return "write", "not there"
    data, link = read(p), p.is_symlink()
    if data == hub:
        return "keep", "a link to the hub" if link else "the hub already"
    if link and model_root._same(p, repo / "AGENT.md"):
        return "keep", "a link to the agent folder's own AGENT.md, which differs from its last commit"
    if is_hub(data):
        return "move", (f"a link to {os.readlink(p)}: " if link else "") + "another version of the hub, or one with edits"
    what = ("a link that leads nowhere" if link and not p.exists() else "a folder" if p.is_dir() else
            "a file that cannot be read" if data is None else "an empty file" if data == b"" and not link else f"a link to {os.readlink(p)}" if link else "not a copy of the hub: a file of your own")
    return ("leave" if p.name == USERS and data != b"" else "move"), what     # an empty file: what a stopped run can leave


# ---- moving and writing ----

@contextlib.contextmanager
def signals_held():
    """SIGTERM, SIGINT and SIGHUP wait until the block ends."""
    try:
        old = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTERM, signal.SIGINT, signal.SIGHUP})
    except (AttributeError, OSError, ValueError):
        old = None
    try:
        yield
    finally:
        if old is not None:
            signal.pthread_sigmask(signal.SIG_SETMASK, old)


def store(root: Path) -> Path:
    """The folder for the moved files, made when it is not there, with a .gitignore that hides it from the model's git."""
    folder = root / MOVED
    folder.mkdir(exist_ok=True)
    if not read(folder / ".gitignore"):
        with open(folder / ".gitignore", "ab") as f:
            f.write(b"*\n")
    return folder


def aside(p: Path) -> Path:
    """Rename `p` to a name in the folder of the moved files that nobody uses. The name is taken first, by an empty file
    (or folder) of our own, since a rename replaces a file of its target's name without a word."""
    folder = p.is_dir() and not p.is_symlink()
    stem = f"{p.name}.{time.strftime('%Y%m%d-%H%M%S')}"
    for n in range(1, 1000):
        to = store(p.parent) / (stem + (f"-{n}" if n > 1 else ""))
        try:
            if folder:
                os.mkdir(to)
            else:
                os.close(os.open(to, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o666))
        except FileExistsError:
            continue
        try:
            os.rename(p, to)
        except OSError:
            (os.rmdir if folder else os.unlink)(to)       # the empty one made above
            raise
        return to
    raise OSError(f"no free name for {p.name}")


def new_file(p: Path, data: bytes) -> None:
    """Write a file whose name must be free (FileExistsError otherwise)."""
    with os.fdopen(os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_APPEND, 0o666), "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


def put(p: Path, hub: bytes, repo: Path) -> tuple[bool, str]:
    """(done, what to say) for one name."""
    said = []
    for _ in range(5):                                    # again when another session changed the name meanwhile
        do, why = look(p, hub, repo)
        if do in ("keep", "leave"):
            return True, "; ".join([*said, f"{why}: left as it is"])
        tmp = store(p.parent) / f".{p.name}.new-{os.urandom(6).hex()}"
        try:
            new_file(tmp, hub)
            with signals_held():
                try:
                    if do == "move":
                        said.append(f"{why}: MOVED to {MOVED}/{aside(p).name}, its text is not changed")
                    try:
                        os.link(tmp, p)                   # the finished copy takes its name, only if that name is free
                    except FileExistsError:
                        raise
                    except OSError:                       # a file system without hard links
                        new_file(p, hub)
                except (FileNotFoundError, FileExistsError):      # gone, or there again, meanwhile
                    continue
            return True, "; ".join([*said, "the hub is written"])
        finally:
            with contextlib.suppress(FileNotFoundError):
                os.unlink(tmp)
    return False, "; ".join([*said, "another program keeps writing this file: not deployed"])


# ---- where ----

def target(given: Path | None, repo: Path = REPO) -> Path:
    """The model root to write in. Raises Refused with the reason."""
    if repo.name.startswith(ARCHIVE):
        raise Refused(f"{repo.name} is the archive that the switch from the old layout left; the hub comes from magpie-agent")
    if given is not None:
        root = Path(given)
        if not model_root.is_model(root):
            raise Refused(f"{root} is not a model root: it has no main.gms and modules/")
        return root.resolve()
    stands = model_root._here()                           # as the shell names it first: through a link, the model that holds it
    here = stands[0] if stands else Path(".")
    if not model_root.is_model(here):
        above = next(filter(None, map(model_root.find_magpie_root, stands)), None)
        raise Refused(f"the working folder {here} is not a model root: it has no main.gms and modules/. "
                      + (f"Go to the model root first: cd {shlex.quote(str(above))}" if above else "Go to the folder that holds main.gms first"))
    if not model_root._same(here / model_root.AGENT_FOLDER, repo) and here.resolve() not in repo.parents:
        there = os.path.lexists(here / model_root.AGENT_FOLDER)
        raise Refused(f"the model in {here} {'has another agent folder than' if there else 'does not hold'} the one of this script "
                      f"({repo}). " + (f"To deploy its own hub: python3 magpie-agent/tools/{HERE.name}. " if there else "")
                      + "To write this hub here all the same, add --magpie-root .")
    return here.resolve()


def deploy(root: Path, repo: Path = REPO, check: bool = False, only: tuple[str, ...] = COPIES) -> tuple[int, list[str]]:
    """(exit code, what to print)."""
    hub = head_hub(repo)
    commit = (git(repo, "rev-parse", "--short", "HEAD") or b"?").decode().strip()
    out, bad, todo, moved = [], [], [], []
    names = sorted(only, key=lambda n: (root / n).is_symlink())     # a link to another copy is looked at after that copy
    said = {}
    for name in names:
        p = root / name
        do, why = look(p, hub, repo)
        if check:
            plan = {"keep": "stays as it is", "leave": "stays as it is", "write": "a run writes the hub",
                    "move": f"a run MOVES it to {MOVED}/{name}.DATE-TIME and writes the hub"}[do]
            said[name] = f"{why}: {plan}"
            if do not in ("keep", "leave"):
                todo.append(name)
            continue
        try:
            ok, text = put(p, hub, repo)
        except OSError as err:
            ok, text = False, f"NOT deployed ({err.strerror or err}): what was there is still there, or in {MOVED}/"
        said[name] = text
        if not ok:
            bad.append(name)
        if "MOVED" in text:
            moved.append(name)
    out += [f"{name}: {said[name]}" for name in COPIES if name in only]
    own = root / USERS
    if USERS in only and look(own, hub, repo)[0] == "leave":
        if REMEDY.encode() in (read(own) or b""):
            out.append(f"{USERS} is your own and sends the model to AGENT.md. OpenCode loads it.")
        elif read(own) is not None:
            out.append(f"OpenCode loads {USERS}, so it gets this file of yours and NOT the hub. To give it both, add this line at the top of "
                       f"your {USERS} (this way is not tried): {REMEDY}")
    if moved:
        out.append("Text of your own in a moved file is safe there, but no session loads it any more. Rules of your own that Claude "
                   "Code must load can stand in CLAUDE.local.md beside CLAUDE.md (not tried).")
    held = [] if check else [n for n in COPIES if look(root / n, hub, repo)[0] == "keep"]      # a file of the user's own is theirs to commit
    listed = (git(root, "status", "--porcelain", "--", *COPIES) or b"").decode("utf-8", "replace").splitlines()
    new = [n for n in held if any(x.startswith("??") and x.endswith(n) for x in listed)]
    tracked = [n for n in held if n not in new and (git(root, "ls-files", "--", n) or b"").strip()]
    if new:
        out += [f"The model's git lists {', '.join(new)} as new. To hide them, add to the file that `git rev-parse --git-path "
                "info/exclude` names, on the user's word, one line for each:", *(f"/{n}" for n in new)]
    if tracked:
        out.append(f"The model's git tracks {', '.join(tracked)}, so the hub shows there as a change. Do not commit it: `git commit -a` would.")
    if check:
        out.append(f"--check: nothing was written. {'A run would write ' + ', '.join(todo) if todo else 'Nothing to do'}"
                   f" (the hub of commit {commit}, model folder {root})")
        return (1 if todo else 0), out
    if bad:
        out.append(f"NOT DONE: {', '.join(bad)} (the hub of commit {commit}, model folder {root})")
        return 1, out
    done = "" if set(only) == set(COPIES) else f" as {', '.join(only)}"
    out.append(f"done: the hub of commit {commit} is in place{done} in {root}. It is loaded in the next session")
    return 0, out


# ---- the `hub` line of the status command ----

def holds(copy: bytes, hub: bytes) -> bool:
    """Whether every line of the hub stands in the copy, in order: the hub of now, with lines of the user's added."""
    lines = iter(copy.splitlines())
    return all(x in lines for x in hub.splitlines())


def hub_line(root: Path, repo: Path = REPO) -> str:
    """The text of the status command's `hub` line, "" when there is nothing to say: a copy in the model root is of another
    version of the hub, or a copy is there and AGENTS.md is missing. A file of the user's own is nothing to report, and
    neither is a folder without a copy."""
    try:
        hub = head_hub(repo)
    except Refused:
        return ""
    copies = {n: d for n in COPIES if is_hub(d := read(root / n))}
    old = [n for n, d in copies.items() if not holds(d, hub) and not model_root._same(root / n, repo / "AGENT.md")]
    gone = bool(copies) and not os.path.lexists(root / USERS)
    if not old and not gone:
        return ""
    what = ([f"{' and '.join(filter(None, [', '.join(old[:-1]), old[-1]]))} in the model root {'is a copy' if len(old) == 1 else 'are copies'} of another version of the hub, so "
             "new sessions start on other instructions than this version's"] if old else [])
    what += [f"{USERS} is missing in the model root: OpenCode loads only this copy of the hub"] if gone else []
    return (f"{'; '.join(what)}. Tell the user, and on their word run `cd {shlex.quote(str(root))} && "
            f"{exact_command(repo, root, 'tools/' + HERE.name)}` (it moves an old copy aside, unchanged, and says where), then start "
            "a new session")


# ---- self-test ----

STOP = r"""
import os, sys
sys.path.insert(0, sys.argv[1])
import deploy_hub
left, act = [int(sys.argv[2])], sys.argv[3]
held = open("CLAUDE.md", "ab", buffering=0)
if "nolink" in act:
    def nolink(*a, **k):
        raise OSError(95, "no hard links here")
    os.link = nolink
def step():
    left[0] -= 1
    if left[0] < 0 and "kill" in act:
        os._exit(9)
    if left[0] == -1 and "kill" not in act:
        held.write(b"held")                             # a program that holds the file open since before the run
        with open("CLAUDE.md", "ab") as f:              # and one that saves under the name
            f.write(b"named")
for name in ("open", "close", "rename", "link", "unlink", "fdopen", "fsync", "lstat", "stat"):
    def cut(*a, _real=getattr(os, name), **k):
        if left[0] > -2:
            step()
        return _real(*a, **k)
    setattr(os, name, cut)
rc = deploy_hub.main([])
sys.exit(rc or (0 if left[0] < 0 else 7))
"""


def self_test() -> int:
    import shutil
    import tempfile
    sys.path.insert(0, str(HERE.parent))
    import notes
    checks: list[tuple[str, bool]] = []
    base = notes.self_test_tempdir()
    if base is None:
        return notes.NO_TEMP_EXIT
    own, notes_file = b"my own rules\n", b"# MAgPIE project notes\n\nAnswer in French.\n"
    with tempfile.TemporaryDirectory(dir=base) as td:
        top = Path(td).resolve()
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_CEILING_DIRECTORIES=str(top), LC_ALL="C",
                   PYTHONDONTWRITEBYTECODE="1", **{f"GIT_{w}_{k}": v for w in ("AUTHOR", "COMMITTER")
                                                   for k, v in (("NAME", "t"), ("EMAIL", "t@example.org"))})

        def g(repo: Path, *args: str) -> None:
            subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=env)
        oldest, older = b"# MAgPIE Model - AI Agent Instructions\n\nold\n", b"# MAgPIE agent\n\nan older hub\n"
        hub = b"# MAgPIE agent\n\nthe hub\n\nof now\n"
        master = top / "the model"                           # a space in the path
        (master / "modules" / "10_land").mkdir(parents=True)
        (master / "main.gms").write_text("* m\n")
        agent = master / "magpie-agent"
        for d in ("gen", "tools"):
            (agent / d).mkdir(parents=True)
        for f in ("gen/model_root.py", "gen/agent_commands.py", "tools/deploy_hub.py"):
            shutil.copyfile(REPO / f, agent / f)
        g(agent, "init", "-q", "-b", "main")
        for name, text in (("CLAUDE.md", oldest), ("AGENT.md", older), ("AGENT.md", hub)):
            (agent / name).write_bytes(text)
            g(agent, "add", "-A")
            g(agent, "commit", "-qm", "x")
        n = [0]

        def model(**files) -> Path:
            """A new copy of the model with these files in its root (AGENT=..., CLAUDE=..., AGENTS=...; "->x" is a link)."""
            n[0] += 1
            m = top / f"m{n[0]}" / "the model"
            shutil.copytree(master, m, symlinks=True)
            for name, text in files.items():
                p = m / f"{name}.md"
                if isinstance(text, str):
                    p.symlink_to(text[2:])
                else:
                    p.write_bytes(text)
            return m

        def run(m: Path, *args: str, cwd: Path | None = None, sh: str = "bash", cmd: str = "python3 magpie-agent/tools/deploy_hub.py"):
            r = subprocess.run([sh, "-c", " ".join([cmd, *args])], cwd=cwd or m, env={**env, "PWD": str(cwd or m)},
                               capture_output=True, text=True)
            return r.returncode, r.stdout + r.stderr

        def files(m: Path) -> dict[str, bytes]:
            """Every file in this folder but main.gms: name -> bytes ("->x" for a link)."""
            return {p.name: b"->" + os.fsencode(os.readlink(p)) if p.is_symlink() else p.read_bytes()
                    for p in (m.iterdir() if m.is_dir() else ()) if p.is_symlink() or (p.is_file() and p.name != "main.gms")}

        def moved(m: Path, name: str) -> list[bytes]:
            return [d for f, d in files(m / MOVED).items() if f.startswith(f"{name}.")]
        three = {c: hub for c in COPIES}
        for sh in ("bash", *(["zsh"] if shutil.which("zsh") else [])):
            m = model()
            rc, out = run(m, sh=sh)
            checks.append((f"{sh}: an empty model root gets the three copies, and nothing else", rc == 0 and files(m) == three))
            before = {p.name: p.stat().st_mtime_ns for p in m.iterdir()}
            rc, out = run(m, sh=sh)
            checks.append((f"{sh}: a second run writes nothing and says so", rc == 0 and out.count("the hub already: left as it is") == 3
                           and before == {p.name: p.stat().st_mtime_ns for p in m.iterdir()}))
        m = model(AGENT=older, CLAUDE=oldest, AGENTS=older)
        rc, out = run(m)
        checks.append(("hubs of earlier commits are moved like any other file", rc == 0 and files(m) == three
                       and [moved(m, c) for c in COPIES] == [[older], [oldest], [older]] and out.count("with edits: MOVED to") == 3))
        g(m / "magpie-agent", "commit", "-q", "--allow-empty", "-m", "x")
        (m / "magpie-agent" / "AGENT.md").write_bytes(older + b"only in the stash\n")
        g(m / "magpie-agent", "stash")
        (m / "CLAUDE.md").write_bytes(older + b"only in the stash\n")
        (m / "AGENTS.md").write_bytes(hub + b"\n")
        run(m)
        checks.append(("a hub whose text is only in the agent's stash, and one with one empty line more: moved, not dropped",
                       older + b"only in the stash\n" in moved(m, "CLAUDE.md") and hub + b"\n" in moved(m, "AGENTS.md")))
        m = model(CLAUDE=own, AGENT=older)
        g(m, "init", "-q")
        (m / ".git" / "info" / "exclude").write_text("/CLAUDE.md\n/AGENT.md\n/AGENTS.md\n/magpie-agent\n/main.gms\n")
        rc, out = run(m)
        seen = subprocess.run(["git", "-C", str(m), "status", "--porcelain"], capture_output=True, env=env)
        checks.append(("a CLAUDE.md that the user excluded by name: the model's git still shows nothing of it", rc == seen.returncode == 0
                       and moved(m, "CLAUDE.md") == [own] and seen.stdout == b""))
        m = model(AGENT=own, CLAUDE=notes_file, AGENTS=notes_file)
        rc, out = run(m, "--check")
        checks.append(("--check on a user's own files: exit 1, nothing written, and it says that a run MOVES two of them",
                       rc == 1 and files(m) == {"AGENT.md": own, "CLAUDE.md": notes_file, "AGENTS.md": notes_file}
                       and out.count("a run MOVES it") == 2 and "nothing was written" in out))
        rc, out = run(m)
        checks.append(("a user's own AGENT.md and CLAUDE.md (one titled `# MAgPIE project notes`) are moved, whole, and the hub is written",
                       rc == 0 and moved(m, "AGENT.md") == [own] and moved(m, "CLAUDE.md") == [notes_file]
                       and files(m)["AGENT.md"] == files(m)["CLAUDE.md"] == hub and out.count("MOVED to") == 2))
        checks.append(("a user's own AGENTS.md of the same title stays; the output says what OpenCode loads and the line to add",
                       files(m)["AGENTS.md"] == notes_file and "NOT the hub" in out and REMEDY in out and not moved(m, "AGENTS.md")))
        (m / "AGENTS.md").write_bytes(REMEDY.encode() + b"\n" + notes_file)
        rc, out = run(m)
        checks.append(("an AGENTS.md of the user's with that line: no advice any more", rc == 0 and "add this line" not in out))
        edited = {"AGENT": older + b"my line\n", "CLAUDE": hub + b"my line\n", "AGENTS": hub.replace(b"\n", b"\r\n")}
        m = model(**edited)
        rc, out = run(m)
        checks.append(("edited hubs (a line added to an old one and to the hub of now; other line ends) are moved under all three names",
                       rc == 0 and all(moved(m, f"{k}.md") == [v] for k, v in edited.items())
                       and all(files(m)[c] == hub for c in COPIES)))
        m = model(AGENT=own, CLAUDE=older)
        rc, out = run(m, "CLAUDE.md AGENTS.md")
        rc2, _ = run(m, "claude.md")
        checks.append(("with names: only these copies are written; another name is a bad argument (exit 2)", rc == 0 and rc2 == 2 and moved(m, "CLAUDE.md") == [older]
                       and files(m) == {"AGENT.md": own, "CLAUDE.md": hub, "AGENTS.md": hub} and "in place as CLAUDE.md, AGENTS.md" in out))
        shared = top / "shared rules.md"
        shared.write_bytes(own)
        m = model(AGENT=f"->{shared}", CLAUDE="->nowhere.md", AGENTS="->nowhere.md")
        rc, out = run(m)
        checks.append(("a link to a shared file and a dead link: the link is moved, the shared file is not touched; a dead AGENTS.md link stays",
                       rc == 0 and shared.read_bytes() == own and moved(m, "AGENT.md") == [b"->" + os.fsencode(shared)]
                       and moved(m, "CLAUDE.md") == [b"->nowhere.md"] and files(m)["AGENTS.md"] == b"->nowhere.md"
                       and files(m)["AGENT.md"] == files(m)["CLAUDE.md"] == hub and f"a link to {shared}: MOVED" in out
                       and "add this line" not in out))
        m = model(AGENT="->magpie-agent/AGENT.md", CLAUDE="->AGENT.md", AGENTS="->CLAUDE.md")
        rc, out = run(m)
        checks.append(("links to the hub stay links", rc == 0 and out.count("a link to the hub: left as it is") == 3
                       and files(m)["AGENT.md"] == b"->magpie-agent/AGENT.md"))
        (m / "magpie-agent" / "AGENT.md").write_bytes(hub + b"an edit in the agent folder\n")
        rc, out = run(m)
        checks.append(("a link to an AGENT.md with uncommitted edits stays, and the edits stay", rc == 0
                       and (m / "magpie-agent" / "AGENT.md").read_bytes() == hub + b"an edit in the agent folder\n"
                       and files(m)["AGENT.md"] == b"->magpie-agent/AGENT.md" and not moved(m, "AGENT.md")))
        m = model(AGENT="->CLAUDE.md", CLAUDE=older, AGENTS="->CLAUDE.md")
        rc, out = run(m)
        checks.append(("links to an old copy beside them: the copy is moved, a new one written, and the links stay", rc == 0
                       and files(m) == {"AGENT.md": b"->CLAUDE.md", "CLAUDE.md": hub, "AGENTS.md": b"->CLAUDE.md"}))
        m = model()
        (m / "CLAUDE.md").mkdir()
        (m / "CLAUDE.md" / "x").write_bytes(own)
        (m / "AGENTS.md").mkdir()
        rc, out = run(m)
        kept = [p for p in m.glob(f"{MOVED}/CLAUDE.md.*/x")]
        checks.append(("a folder of the name: moved with what it holds; at AGENTS.md it stays", rc == 0 and len(kept) == 1
                       and kept[0].read_bytes() == own and (m / "CLAUDE.md").read_bytes() == hub and (m / "AGENTS.md").is_dir()))
        # refusals
        for name, where, cmd, words in (
                ("in the agent folder", "magpie-agent", "python3 tools/deploy_hub.py", "is not a model root"),
                ("in a module folder", "modules/10_land", "python3 ../../magpie-agent/tools/deploy_hub.py", "is not a model root")):
            m = model(CLAUDE=own)
            (m / "magpie-agent" / "AGENT.md").write_bytes(b"an edit\n")
            state = {str(p.relative_to(m)): p.read_bytes() for p in m.rglob("*") if p.is_file() and ".git" not in p.parts}
            rc, out = run(m, cwd=m / where, cmd=cmd)
            checks.append((f"{name}: exit 1, the reason and the folder to go to, nothing written",
                           rc == 1 and words in out and f"cd {shlex.quote(str(m))}" in out and "nothing was written" in out and "done:" not in out
                           and state == {str(p.relative_to(m)): p.read_bytes() for p in m.rglob("*") if p.is_file() and ".git" not in p.parts}))
        a, b, c = model(CLAUDE=own), model(CLAUDE=own), model(CLAUDE=own)
        shutil.move(str(b / "magpie-agent"), str(top / "unused"))
        (b / "magpie-agent").symlink_to(a / "magpie-agent")
        rc, out = run(b)
        checks.append(("magpie-agent linked into another model: the model you stand in gets the copies, the other one nothing",
                       rc == 0 and files(b)["CLAUDE.md"] == hub and files(a) == {"CLAUDE.md": own}))
        d = top / "mike's model"
        shutil.copytree(b, d, symlinks=True)
        rc, out = run(d, cwd=d / "magpie-agent", cmd="python3 tools/deploy_hub.py")
        said = re.search(r"cd (.*)", out)
        checks.append(("in the linked agent folder of a model with an apostrophe in its name: the refusal names this model, and its `cd` works",
                       rc == 1 and bool(said) and subprocess.run(["sh", "-c", f"{said[0]} && pwd"], capture_output=True, text=True).stdout.strip() == str(d)))
        rc, out = run(c, cmd=f"python3 '{a}/magpie-agent/tools/deploy_hub.py'")
        rc2, out2 = run(c, "--magpie-root .", cmd=f"python3 '{a}/magpie-agent/tools/deploy_hub.py'")
        checks.append(("the script of another model's agent folder: refused, unless --magpie-root . asks for it",
                       rc == 1 and "has another agent folder than" in out and rc2 == 0 and moved(c, "CLAUDE.md") == [own]))
        m = model(CLAUDE=own)
        shutil.move(str(m / "magpie-agent"), str(m / f"{ARCHIVE}20261227"))
        rc, out = run(m, cmd=f"python3 {ARCHIVE}20261227/tools/deploy_hub.py")
        checks.append(("the archive of the switch deploys nothing", rc == 1 and "is the archive" in out and files(m) == {"CLAUDE.md": own}))
        m = model(CLAUDE=own)
        shutil.move(str(m / "magpie-agent" / ".git"), str(m / "no-git"))
        rc, out = run(m)
        checks.append(("an agent folder without git: exit 1 with the reason", rc == 1 and "git does not work" in out
                       and files(m) == {"CLAUDE.md": own}))
        m = model(CLAUDE=own)
        rc, out = run(m, cmd=f"GIT_DIR='{a}/magpie-agent/.git' GIT_WORK_TREE=/ python3 magpie-agent/tools/deploy_hub.py")
        checks.append(("GIT_DIR and GIT_WORK_TREE of the user's shell change nothing", rc == 0 and files(m)["CLAUDE.md"] == hub))
        m = model(CLAUDE=own)
        os.chmod(m, 0o555)
        try:
            if os.access(m, os.W_OK):
                checks.append(("a read-only model root (not tested: this user may write everywhere)", True))
            else:
                rc, out = run(m)
                checks.append(("a read-only model root: exit 1, NOT DONE, and the user's file is as it was",
                               rc == 1 and "NOT DONE" in out and "done:" not in out and files(m) == {"CLAUDE.md": own}))
        finally:
            os.chmod(m, 0o755)
        # a run that is killed before its k-th system call on a file, for every k, then a second run; and a run during which
        # the user saves text in CLAUDE.md before its k-th call
        def everything(m: Path) -> list[bytes]:
            return [*files(m).values(), *files(m / MOVED).values()]

        def each_step(act: str, claude: bytes) -> tuple[int, list, list]:
            lost, unfinished = [], []
            for k in range(300):
                m = model(AGENT=own, CLAUDE=claude, AGENTS=older)
                r = subprocess.run([sys.executable, "-c", STOP, str(m / "magpie-agent" / "tools"), str(k), act], cwd=m, env=env, capture_output=True)
                if r.returncode == 7:
                    break
                now = everything(m)
                if own not in now or not any(t.startswith(claude) for t in now) or ("kill" not in act and not all(any(w in t for t in now) for w in (b"held", b"named"))):
                    lost.append(k)
                rc = run(m)[0]
                if "kill" in act and (rc or any(files(m)[c] != hub for c in COPIES) or not {own, claude} <= set(everything(m))):
                    unfinished.append(k)
            return k, lost, unfinished
        k, lost, unfinished = each_step("kill", older + b"my line\n")
        checks.append((f"stopped at each of its {k} steps, a run loses no text of the user's{f': lost at {lost}' if lost else ''}", 10 < k < 299 and not lost))
        checks.append((f"after each of these stops, the next run finishes the work{f': not after {unfinished}' if unfinished else ''}", not unfinished))
        k, lost, unfinished = each_step("kill nolink", older + b"my line\n")
        checks.append((f"the same on a file system without hard links, at each of {k} steps{f': lost {lost}, not finished {unfinished}' if lost or unfinished else ''}",
                       10 < k < 299 and not lost and not unfinished))
        m = model(CLAUDE=own)
        g(m, "init", "-q")
        (m / ".git" / "info" / "exclude").write_text("/AGENT.md\n/magpie-agent\n")
        g(m, "add", "CLAUDE.md")
        g(m, "commit", "-qm", "x")
        rc, out = run(m)
        checks.append(("the model's git lists AGENTS.md as new and tracks CLAUDE.md: both said, before the last line", rc == 0
                       and "lists AGENTS.md as new" in out and "one line for each:\n/AGENTS.md\n" in out and "git tracks CLAUDE.md, so" in out
                       and out.splitlines()[-1].startswith("done:")))
        seen = run(m, "--check")
        m = model()
        g(m, "init", "-q")
        two = run(m, "CLAUDE.md", "AGENTS.md")[1]
        checks.append(("the lines for the exclude file stand one below the other; --check says nothing of git, also on copies that git tracks",
                       "\n/CLAUDE.md\n/AGENTS.md\n" in two and seen[0] == 0 and "git" not in seen[1].split("--check:")[0]))
        silent = []
        for add in (False, True):                       # the user's own AGENTS.md, not tracked and tracked; and --check on their CLAUDE.md
            m = model(AGENTS=own, CLAUDE=own)
            g(m, "init", "-q")
            g(m, "add", "CLAUDE.md", *(["AGENTS.md"] if add else []))
            g(m, "commit", "-qm", "x")
            silent += [run(m, "--check")[1], "\n".join(x for x in run(m)[1].splitlines() if "AGENTS.md" in x)]
        checks.append(("git's view is given for copies of the hub only: not for the user's own AGENTS.md, and not by --check",
                       len(silent) == 4 and not any("git tracks" in x or "/AGENTS.md" in x or "AGENTS.md as new" in x for x in silent)))
        m = model(AGENTS=b"")
        checks.append(("an empty AGENTS.md is called empty, and gives way to the hub", "AGENTS.md: an empty file: a run MOVES it" in run(m, "--check")[1]
                       and run(m)[0] == 0 and files(m)["AGENTS.md"] == hub))
        for act, words in (("save", "under its name, and by a program that held it open"), ("save nolink", "the same way, on a file system without hard links")):
            k, lost, _ = each_step(act, older)
            checks.append((f"text saved in CLAUDE.md {words}, before each of a run's {k} steps, is kept{f': lost at {lost}' if lost else ''}",
                           10 < k < 299 and not lost))
        clash = []
        for _ in range(5):                                   # several runs at once, in the same second
            m = model(AGENT=own, CLAUDE=notes_file, AGENTS=older)
            ps = [subprocess.Popen([sys.executable, "magpie-agent/tools/deploy_hub.py"], cwd=m, env=env, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT) for _ in range(4)]
            texts = [p.communicate()[0].decode() for p in ps]
            f = files(m)
            every = everything(m)
            if any(p.returncode for p in ps) or any(f[c] != hub for c in COPIES) or [d for d in every if d == own] != [own] \
                    or [d for d in every if d == notes_file] != [notes_file] or any(x.startswith(".A") or x.startswith(".C") for x in files(m / MOVED)):
                clash.append((sorted(f), texts))
        checks.append((f"four runs at the same moment: each user's file is there once, and the copies are the hub{f': {clash[:1]}' if clash else ''}",
                       not clash))
        m = model(CLAUDE=own)
        for i in range(3):
            if i:
                (m / "CLAUDE.md").unlink()
                (m / "CLAUDE.md").write_bytes(own + b"%d" % i)
            run(m)
        checks.append(("runs in the same second never take the name of an earlier moved file",
                       sorted(moved(m, "CLAUDE.md")) == sorted([own, own + b"1", own + b"2"])))

        # the status command's line
        def line(m: Path) -> str:
            return hub_line(m, m / "magpie-agent")
        old = line(model(AGENT=older, CLAUDE=oldest, AGENTS=hub))
        checks.append(("status line: copies of another version are named, with the command", "AGENT.md and CLAUDE.md in the model root are copies"
                       in old and "python3 magpie-agent/tools/deploy_hub.py" in old))
        m = model(AGENTS=older)
        said = re.search(r"`(cd .*?)`", line(m))
        rc, out = run(m, cwd=m / "magpie-agent", cmd=said[1] if said else "false")
        checks.append(("status line: an old AGENTS.md alone is named, and the printed command works from inside magpie-agent/",
                       "AGENTS.md in the model root is a copy" in line(model(AGENTS=older)) and rc == 0 and files(m) == three))
        checks.append(("status line: a hub copy without AGENTS.md", "AGENTS.md is missing" in line(model(AGENT=hub, CLAUDE=hub))
                       and "AGENTS.md is missing" in line(model(AGENT=own, CLAUDE=hub))))
        checks.append(("status line: nothing for three good copies, for no copies, for files of the user's own (also `# MAgPIE project notes`), for an "
                       "AGENTS.md of the user's, for links to the hub, and for the hub of now with a line added",
                       [line(model(**x)) for x in ({"AGENT": hub, "CLAUDE": hub, "AGENTS": hub}, {}, {"CLAUDE": own, "AGENT": notes_file},
                                                   {"AGENT": hub, "CLAUDE": hub, "AGENTS": own},
                                                   {"AGENT": "->magpie-agent/AGENT.md", "CLAUDE": "->AGENT.md", "AGENTS": "->AGENT.md"},
                                                   {"AGENT": hub, "CLAUDE": hub + b"mine\n", "AGENTS": hub})] == [""] * 6))
        checks.append(("status line: an old hub with a line added is an old hub", "CLAUDE.md in the model root is a copy" in
                       line(model(AGENT=hub, CLAUDE=older + b"mine\n", AGENTS=hub))))
    fails = [x for x, ok in checks if not ok]
    for x, ok in checks:
        print(f"  {'ok  ' if ok else 'FAIL'} {x}")
    print(f"selftest: {'PASS' if not fails else 'FAIL'} ({len(fails)} failure(s) / {len(checks)} checks)")
    return 1 if fails else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*", metavar="NAME", help=f"write only this copy ({', '.join(COPIES)}; default: all three)")
    ap.add_argument("--check", action="store_true", help="say what is there and what a run would do; write nothing")
    ap.add_argument("--magpie-root", type=Path, metavar="DIR", help="the model root to write in (default: the working folder)")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    wrong = [n for n in a.names if n not in COPIES]
    if wrong:
        ap.error(f"{', '.join(wrong)}: the copies are {', '.join(COPIES)}")
    try:
        rc, out = deploy(target(a.magpie_root), check=a.check, only=tuple(dict.fromkeys(a.names)) or COPIES)
    except (Refused, OSError) as why:
        print(f"STOP: nothing was written: {why}")
        return 1
    print("\n".join(out))
    return rc


if __name__ == "__main__":
    sys.exit(main())
