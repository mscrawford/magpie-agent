#!/usr/bin/env python3
"""model_root.py - which MAgPIE model a script of this repository is about when no --magpie-root names one.

    python3 magpie-agent/gen/model_root.py               print the model folder the scripts take here
    python3 magpie-agent/gen/model_root.py --self-test

One agent folder can serve several models: `magpie-agent` in a model root may be a symbolic link to a folder in another
model. A script then runs from the link's target, so the folder above the script is the other model. The order here:

  1. the folder the caller names (--magpie-root);
  2. the model the user stands in: the nearest folder from the working folder upward that holds main.gms and modules/ and
     whose magpie-agent is this repository, as a folder or as a link;
  3. the model whose folder the command's own path goes through (python3 <model B>/magpie-agent/gen/status.py);
  4. the nearest folder above this repository with main.gms and modules/, else the folder above it.

elsewhere() gives the warning for the case that is left: the user stands in one model and the script answers about another.
Every script that needs a model root takes it from here.
"""
from __future__ import annotations

import os
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[1]
AGENT_FOLDER = "magpie-agent"
GIT_PLACE = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_COMMON_DIR", "GIT_NAMESPACE", "GIT_PREFIX")


def is_model(p: Path) -> bool:
    return (p / "main.gms").is_file() and (p / "modules").is_dir()


def find_magpie_root(start: Path) -> Path | None:
    """The nearest folder from `start` upward with main.gms and modules/."""
    return next((c for c in (start, *start.parents) if is_model(c)), None)


def _same(a, b) -> bool:
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def _here(cwd=None) -> list[Path]:
    """The working folder as the shell names it ($PWD, when it is this folder: it keeps the name of a link), then its
    real path. Empty when the folder is gone."""
    if cwd is not None:
        return [Path(os.path.abspath(cwd)), Path(os.path.realpath(cwd))]
    try:
        real = Path(os.getcwd())
    except OSError:
        return []
    pwd = os.environ.get("PWD", "")
    return ([Path(pwd)] if os.path.isabs(pwd) and _same(pwd, real) else []) + [real]


def _serves(root: Path, repo: Path) -> bool:
    return is_model(root) and _same(root / AGENT_FOLDER, repo)


def home(repo: Path = REPO) -> Path:
    """The model above the repository's own folder, else the folder above it."""
    return (find_magpie_root(repo) or repo.parent).resolve()


def default_root(repo: Path = REPO, given: Path | None = None, cwd=None, typed: str | None = None) -> Path:
    """The model root, in the order of the docstring. `cwd`: a working folder other than the process's; `typed`: the
    script's path as it was typed, other than the process's own."""
    if given:
        return Path(given).resolve()
    here = _here(cwd)
    for top in here:
        for c in (top, *top.parents):
            if _serves(c, repo):
                return c.resolve()
    typed = sys.argv[0] if typed is None and cwd is None else typed
    if typed and here:
        script = Path(os.path.abspath(here[0] / typed))
        if script.is_file() and _same(here[0] / typed, script):      # abspath drops `..` by name, which a link can falsify
            for c in script.parents:
                if _serves(c, repo):
                    return c.resolve()
    return home(repo)


def forget_git_place() -> None:
    """Drop GIT_DIR and its like from this process: they point every git command at one repository, whatever folder it names."""
    for k in GIT_PLACE:
        os.environ.pop(k, None)


def elsewhere(root: Path, given: Path | None = None, cwd=None) -> str:
    """A warning when the working folder lies in another model than `root`, which no --magpie-root named; else ""."""
    if given:
        return ""
    for top in _here(cwd):
        stands = find_magpie_root(top)
        if stands is not None:
            if _same(stands, root):
                return ""
            return (f"WARNING: this answers about the model in {Path(root).resolve()}, not about the one you stand in "
                    f"({stands.resolve()}), whose {AGENT_FOLDER} is not this agent folder. For that model, add "
                    f"--magpie-root {shlex.quote(str(stands.resolve()))}")
    return ""


# ---- self-test: three models that differ in one switch and one lockfile, one agent folder ----

def self_test() -> int:
    import json
    import re
    import shutil
    import subprocess
    import tempfile
    sys.path.insert(0, str(HERE.parent))
    sys.path.insert(0, str(REPO / "tools"))
    import mutate_checkers
    import notes
    from gams_index import selftest
    checks: list[tuple[str, bool]] = []
    base = notes.self_test_tempdir()
    if base is None:
        return notes.NO_TEMP_EXIT
    with tempfile.TemporaryDirectory(dir=base) as td:
        top = Path(td).resolve()
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") and k not in (notes.ENV, "MAGPIE_DIR")}
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_CEILING_DIRECTORIES=str(top), LC_ALL="C",
                   HOME=str(top / "home"), PYTHONDONTWRITEBYTECODE="1", GIT_ALLOW_PROTOCOL="none")
        for d in ("home", "out", "store"):
            (top / d).mkdir()
        models = {k: top / f"model {k}" for k in "ABC"}      # a space in each path
        for i, (k, m) in enumerate(models.items()):
            selftest.write_fixture(m)
            cfg = m / "config" / "default.cfg"
            cfg.write_text(re.sub(r"(?m)^(cfg\$gms\$s14_yld_past_switch <- ).*", rf"\g<1>{i}", cfg.read_text(encoding="utf-8")),
                           encoding="utf-8")
            line = cfg.read_text(encoding="utf-8").splitlines().index(f"cfg$gms$s14_yld_past_switch <- {i}") + 1
            (m / "input").mkdir(exist_ok=True)
            (m / "input" / "renv.lock").write_text(json.dumps({"Packages": {p: {
                "Package": p, "Version": f"{i}.7.0", "RemoteSha": "abc"[i] * 40} for p in ("madrat", "magpie4")}}), encoding="utf-8")
            (top / "store" / f"in-{k.lower()}.json").write_text(json.dumps({   # it fits model k alone
                "id": f"in-{k.lower()}", "text": f"note of {k}", "kind": "why", "evidence": [
                    {"path": "config/default.cfg", "line": line, "quote": f"cfg$gms$s14_yld_past_switch <- {i}"}]}), encoding="utf-8")
        A, B, C = models.values()
        agent = A / "magpie-agent"
        mutate_checkers.copy_repo(REPO, agent)
        for a in (["init", "-q", "-b", "main"], ["add", "-A"],
                  ["-c", "user.name=t", "-c", "user.email=t@example.org", "commit", "-qm", "agent"]):
            subprocess.run(["git", "-C", str(agent), *a], check=True, capture_output=True, env=env)
        (B / "magpie-agent").symlink_to(agent)

        def run(cwd: Path, script: str, *args: str) -> tuple[str, str]:
            """Standard output and standard error of a command typed in `cwd` (a shell sets PWD)."""
            r = subprocess.run([sys.executable, script, *args], cwd=cwd, env={**env, "PWD": str(cwd)}, capture_output=True, text=True)
            return r.stdout, r.stderr

        version = {"0": "A", "1": "B", "2": "C", **{str(m): k for k, m in models.items()}}

        def seen(rx: str):
            return lambda out: next((version.get(x, x) for x in re.findall(rx, out)), "none named")

        def fitting(out: str) -> str:                        # --stale prints the notes that do not fit the model
            stale = {k for k in "ABC" if f"in-{k.lower()}" in out}
            return "".join(sorted(set("ABC") - stale)) or "none named"
        tools = {   # script -> (arguments, how its output shows the model)
            "gen/status.py": (("--no-build",), seen(r"(?m)^context .*model folder: (.*)$")),
            "gen/pins.py": ((), seen(r"\bpin (\d)\.7\.0")),
            "preproc/scripts/clone_packages.py": (("--check",), seen(r"madrat v(\d)\.7\.0")),
            "gen/sync_magpie4_clone.py": (("--check",), seen(r"\bv?(\d)\.7\.0")),
            "tools/context_hook.py": (("--installed",), seen(r"(?m)^hook: not installed in (.*)/\.claude/")),
            "tools/notes.py": (("--store", str(top / "store"), "--stale"), fitting),
        }
        where = [   # (the case, the working folder, the agent folder as typed there, the model it must be about)
            ("in A, whose agent folder this is", A, "magpie-agent", "A"),
            ("in a module folder of A", A / "modules" / "14_yields", "../../magpie-agent", "A"),
            ("in B, where magpie-agent is a link into A", B, "magpie-agent", "B"),
            ("in a module folder of B", B / "modules" / "14_yields", "../../magpie-agent", "B"),
            ("in B, inside the link", B / "magpie-agent", ".", "B"),
            ("outside both, by the path through A", top / "out", "../model A/magpie-agent", "A"),
            ("outside both, by the path through B's link", top / "out", "../model B/magpie-agent", "B"),
            ("in C, which has no agent folder", C, "../model A/magpie-agent", "A"),
        ]
        for name, cwd, typed, want in where:
            wrong, off = {}, []
            for tool, (args, model_of) in tools.items():
                out, err = run(cwd, f"{typed}/{tool}", *args)
                if model_of(out) != want:
                    wrong[tool] = model_of(out)
                said = err.partition("WARNING: this answers about the model in")[2].partition("For that model, ")[2]
                if (f"'{C}'" in said) != (cwd == C):        # the warning, with the path of the model stood in
                    off.append(tool)
            checks.append((f"{name}: every script takes model {want}{f': wrong {wrong}' if wrong else ''}", not wrong))
            checks.append((f"{name}: {'each says that this is not the model you stand in' if cwd == C else 'no warning'}"
                           f"{f': not so for {off}' if off else ''}", not off))
        of = tools["gen/status.py"][1]
        before = sorted(p.as_posix() for p in A.rglob("*"))
        out, err = run(B, "magpie-agent/tools/context_hook.py", "--install")
        settings = B / ".claude" / "settings.local.json"
        text = settings.read_text(encoding="utf-8") if settings.is_file() else ""
        now = subprocess.run([sys.executable, "magpie-agent/tools/context_hook.py", "--installed"], cwd=B,
                             env={**env, "PWD": str(B)}, capture_output=True, text=True)
        checks.append(("in B: the hook is installed in B, its entries name B, nothing is written in A, and --installed finds it",
                       text.count(f"--magpie-root '{B}'") == 2 and now.returncode == 0
                       and before == sorted(p.as_posix() for p in A.rglob("*"))))
        probe = ("import sys; sys.path.insert(0, sys.argv[1]); import context_hook as h; ev = lambda d: {'tool_name': 'Bash', "
                 "'cwd': d, 'tool_input': {'command': 'python3 magpie-agent/gen/status.py'}}; "
                 "print([h.runs_status(ev(d), r) for d in sys.argv[2:4] for r in sys.argv[2:4]])")
        got = subprocess.run([sys.executable, "-c", probe, str(agent / "tools"), str(A), str(B)], env=env, capture_output=True, text=True)
        checks.append(("the hook counts a status run for the model it was typed in: in A for A, in B for B",
                       got.stdout.strip() == "[True, False, False, True]"))
        out, err = run(B, "magpie-agent/gen/status.py", "--expect", "none")
        look, look_err = run(B, "magpie-agent/gen/lookup.py", "s14_yld_past_switch")
        checks.append(("in B: the status command builds the index of B, and gen/lookup.py, run next, gives B's default",
                       "built" in out and re.search(r"s14_yld_past_switch <- 1\b", look) is not None and not look_err))
        out, err = run(C, "../model A/magpie-agent/gen/status.py", "--no-build", "--magpie-root", ".")
        checks.append(("--magpie-root . wins over all of them, and nothing is warned about", of(out) == "C" and "WARNING" not in err))
        out = subprocess.run(["bash", "-c", "cd -P magpie-agent && python3 gen/status.py --no-build"], cwd=B, env=env,
                             capture_output=True, text=True).stdout
        checks.append(("a shell that went to the link's target stands in A, and the context line says so", of(out) == "A"))
        shutil.move(str(agent), str(top / "shared"))        # an agent folder outside any model, linked into A
        agent.symlink_to(top / "shared")
        checks.append(("an agent folder outside any model, linked into A: A from A's root; from outside, by its own path, no model",
                       of(run(A, "magpie-agent/gen/status.py", "--no-build")[0]) == "A"
                       and "no MAgPIE tree found" in run(top / "out", "../shared/gen/status.py", "--no-build")[1]))
    fails = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"  {'ok  ' if ok else 'FAIL'} {n}")
    print(f"selftest: {'PASS' if not fails else 'FAIL'} ({len(fails)} failure(s) / {len(checks)} checks)")
    return 1 if fails else 0


def main(argv: list[str]) -> int:
    if argv == ["--self-test"]:
        return self_test()
    if argv:
        print(__doc__)
        return 0 if argv in (["-h"], ["--help"]) else 2
    root = default_root()
    print(root if is_model(root) else "no MAgPIE model found")
    return 0 if is_model(root) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
