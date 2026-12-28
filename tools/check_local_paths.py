#!/usr/bin/env python3
"""The path-hygiene gate: local absolute paths committed to a PUBLIC repository.

This repository is public, so the hub's rule binds: never write a local absolute path
(`/Users/<you>`, `/p/projects/...`) into a tracked file; use `<magpie-root>`, `~`, or a
relative path. A norm without a gate recurs; this is the gate.

WHY IT KEEPS HAPPENING (the upstream cause this check backstops): agent briefs that paste an
absolute working directory get echoed back into the agents' own output. Prevention lives in how
work is dispatched (give agents a repository-relative brief); this check is the last line.

PLACEHOLDERS ARE FINE. `/Users/<you>`, `/Users/<user>`, `/home/<user>` are the
prescribed way to WRITE the rule, so anything whose user component is an
angle-bracketed placeholder is exempt by design. Only concrete user/project
names are flagged.

Usage:
    python3 magpie-agent/tools/check_local_paths.py              # scan tracked files (mode: tracked)
    python3 magpie-agent/tools/check_local_paths.py --untracked  # tracked files plus untracked ones git does not
                                                    # ignore (mode: tracked+untracked): run it before
                                                    # `git add`, so a new file cannot pass vacuously
    python3 magpie-agent/tools/check_local_paths.py --files A B  # only the named files, any suffix (mode: files)
    python3 magpie-agent/tools/check_local_paths.py --verbose    # list every hit
    python3 magpie-agent/tools/check_local_paths.py --self-test  # positive+negative control

In tracked mode the report also counts the untracked files it did NOT scan, of any suffix. Every
mode counts and names the files it skipped: a suffix outside SCAN_SUFFIXES, a path git lists that is
not a regular file, a file that could not be read. Commit messages are not files: check them by hand.

Exit 0 = clean (or only allowlisted). Exit 1 = findings. Exit 2 = checker error.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

AGENT_DIR = Path(__file__).resolve().parent.parent
ALLOWLIST = AGENT_DIR / "tools" / "local_path_allowlist.json"

SCAN_SUFFIXES = {".md", ".sh", ".py", ".json", ".txt", ".yml", ".yaml", ".R", ".r", ".js"}

# SELF-EXCLUSION. These two files DEFINE the rule, so they necessarily contain
# the very strings it forbids: the allowlist quotes each exempted path verbatim,
# and this checker's self-test carries synthetic bad paths as its positive
# control. Scanning them makes the checker fail on its own definition.
#
# Found the hard way (2026-07-18): the gate was verified GREEN before these two
# files were committed, so `git ls-files` did not yet return them; committing
# added them to the scan set and turned the gate red on the very next run.
# Lesson: when a check's scope is "tracked files", validate AFTER committing —
# the pre-commit tree is a different tree.
SELF_EXCLUDE = {
    "tools/check_local_paths.py",
    "tools/local_path_allowlist.json",
}

# A concrete local path: the component after the prefix must NOT be an
# angle-bracketed placeholder. `(?!<)` is what keeps `/Users/<you>` legal.
PATTERNS = [
    ("users_home", re.compile(r"/Users/(?!<)[A-Za-z0-9._-]+")),
    ("linux_home", re.compile(r"/home/(?!<)[A-Za-z0-9._-]+")),
    ("hpc_project", re.compile(r"/p/projects/(?!<)[A-Za-z0-9._-]+")),
    ("private_tmp", re.compile(r"/private/tmp/(?!<)[A-Za-z0-9._-]+")),
    # a home path flattened into a directory name (`-Users-name-Documents-...`), as tools that key
    # their state by working directory write it; group 1 is the user component
    # (a slug starts a path component, so a letter or digit before it means ordinary hyphenated text)
    ("home_slug", re.compile(r"(?<![A-Za-z0-9])-Users-((?!<)[A-Za-z0-9._]+)")),
]

# Generic placeholder user names that are conventions, not real identities.
PLACEHOLDER_USERS = {"user", "you", "me", "username", "USER", "yourname", "name"}

# An all-dots tail is an ellipsis, i.e. the rule text quoting ITSELF
# ("avoid /Users/..., /p/projects/..."). Documenting the rule must not trip it.
ELLIPSIS_TAIL = re.compile(r"^\.+$")


def load_allowlist() -> dict:
    if not ALLOWLIST.exists():
        return {"entries": []}
    try:
        return json.loads(ALLOWLIST.read_text())
    except json.JSONDecodeError as exc:  # pragma: no cover
        print(f"ERROR: allowlist is not valid JSON: {exc}", file=sys.stderr)
        sys.exit(2)


def _git_files(repo: Path, *args: str, skipped: list | None = None) -> list[Path]:
    """Files git lists, with a scanned suffix. NUL-separated (`-z`, which also turns git's quoting off;
    `core.quotepath=off` says so twice), so a non-ASCII name arrives as itself and not as a quoted octal
    escape that names no file (the self-test's non-ASCII case fails on the old line-based listing). Every listed
    file not returned is appended to `skipped` as (path, reason), reason "suffix" or "not a file"."""
    try:
        out = subprocess.run(
            ["git", "-c", "core.quotepath=off", "-C", str(repo), "ls-files", "-z", *args],
            capture_output=True, text=True, check=True,
        ).stdout
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        print(f"ERROR: could not list files with git ls-files {' '.join(args)}: {exc}", file=sys.stderr)
        sys.exit(2)
    files = []
    for rel in out.split("\0"):
        if not rel:
            continue
        p = repo / rel
        if not p.is_file():
            reason = "not a file"
        elif p.suffix.lower() not in SCAN_SUFFIXES:
            reason = "suffix"
        else:
            files.append(p)
            continue
        if skipped is not None:
            skipped.append((rel, reason))
    return files


def tracked_files(repo: Path = AGENT_DIR, skipped: list | None = None) -> list[Path]:
    return _git_files(repo, skipped=skipped)


def untracked_files(repo: Path = AGENT_DIR, skipped: list | None = None) -> list[Path]:
    """Untracked files git does not ignore: the files a `git add .` would add."""
    return _git_files(repo, "--others", "--exclude-standard", skipped=skipped)


def scan_files(files: list[Path], repo: Path, allow: dict,
               unreadable: list | None = None) -> tuple[list[dict], int, int]:
    """Scan `files`; return (findings, allowlisted hits, self-excluded files). A file that cannot be
    read is appended to `unreadable` as (path, "unreadable")."""
    findings, skipped, self_excluded = [], 0, 0
    for p in files:
        try:
            rel = str(p.resolve().relative_to(repo.resolve()))
        except ValueError:
            rel = str(p)
        if rel in SELF_EXCLUDE:
            self_excluded += 1
            continue
        try:
            text = p.read_text(errors="replace")
        except OSError:
            if unreadable is not None:
                unreadable.append((rel, "unreadable"))
            continue
        for hit in scan_text(text, rel):
            if allowlisted(hit, allow):
                skipped += 1
            else:
                findings.append(hit)
    return findings, skipped, self_excluded


def scan_text(text: str, rel: str) -> list[dict]:
    hits = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for kind, rx in PATTERNS:
            for m in rx.finditer(line):
                token = m.group(0)
                tail = m.group(1) if m.groups() else token.rsplit("/", 1)[-1]
                if tail in PLACEHOLDER_USERS or ELLIPSIS_TAIL.match(tail):
                    continue
                hits.append({
                    "file": rel, "line": lineno, "kind": kind,
                    "match": token, "text": line.strip()[:160],
                })
    return hits


def allowlisted(hit: dict, allow: dict) -> bool:
    """Exact-file or prefix-scoped exemption.

    A `path_prefix` entry MUST also pin `match`, so an exemption covers one
    known string under one directory — never "anything under this dir".
    A broad exemption would hide the next real leak, which is the whole
    failure mode this check exists to close.
    """
    for e in allow.get("entries", []):
        if e.get("file") == hit["file"]:
            if e.get("match") in (None, hit["match"]):
                return True
        prefix = e.get("path_prefix")
        if prefix and hit["file"].startswith(prefix) and e.get("match") == hit["match"]:
            return True
    return False


def self_test() -> int:
    """Positive AND negative control.

    A checker that has never been shown a known bug cannot distinguish
    'corpus clean' from 'checker broken'. This runs both directions before
    the corpus scan is allowed to mean anything.
    """
    bad = "see /Users/alice/Documents/thing and /p/projects/foo/bar\n"
    good = ("see /Users/<you>/Documents/thing and `<magpie-root>` and ~/rel\n"
            "and the rule quoting itself: avoid /Users/... or /p/projects/...\n")

    # `asserts` is emitted on the SELFTEST_OK line (tools/mutate_checkers.py matches that line).
    # It exists because the sentinel alone
    # proves only that this function RAN: gut the body and it still prints
    # SELFTEST_OK and exits 0. Increment it whenever you add a control.
    asserts = 0

    pos = scan_text(bad, "SYNTHETIC")
    if len(pos) < 2:
        print(f"SELF-TEST FAIL: positive control found {len(pos)} hits, expected >= 2")
        return 1
    asserts += 1
    neg = scan_text(good, "SYNTHETIC")
    if neg:
        print(f"SELF-TEST FAIL: negative control produced {len(neg)} false positive(s): {neg}")
        return 1
    asserts += 1

    # vacuity control: the scanner must actually be looking at the text
    if scan_text("nothing here at all\n", "SYNTHETIC"):
        print("SELF-TEST FAIL: matched a line with no paths")
        return 1
    asserts += 1

    # the flattened form: a home path written as a directory name
    slug = scan_text("glob(base + '/-Users-alice-Documents-Work-x*')\n", "SYNTHETIC")
    if [h["kind"] for h in slug] != ["home_slug"]:
        print(f"SELF-TEST FAIL: flattened home path gave {slug}, expected one home_slug hit")
        return 1
    asserts += 1
    if scan_text("the form -Users-<name>-Documents and -Users-you-x and co-Users-of\n", "SYNTHETIC"):
        print("SELF-TEST FAIL: a placeholder slug was flagged")
        return 1
    asserts += 1

    # ---- allowlisted(): branch controls, added 2026-07-31 --------------------
    # WHY: mutation testing measured this checker at 84.2% survival -- the WORST
    # in the battery -- because the self-test only ever drove scan_text. That is
    # backwards for the risk: `allowlisted` is the function that decides whether
    # a FOUND leak is SUPPRESSED, so a mutation here silently turns the
    # public-repo guard into a no-op while the gate still prints PASS. Detection
    # was tested; suppression was not. One fixture per and/or arm, both
    # directions (test the branches of a predicate, not only the function as a whole).
    hit = {"file": "audit/x.md", "match": "/Users/real/thing", "line": 1, "kind": "user_home"}
    cases = [
        ("file match, match=None (file-wide exemption)",
         {"entries": [{"file": "audit/x.md"}]}, True),
        ("file match, match equal",
         {"entries": [{"file": "audit/x.md", "match": "/Users/real/thing"}]}, True),
        ("file match, match DIFFERENT -> must NOT exempt",
         {"entries": [{"file": "audit/x.md", "match": "/Users/other/thing"}]}, False),
        ("path_prefix + match equal",
         {"entries": [{"path_prefix": "audit/", "match": "/Users/real/thing"}]}, True),
        ("path_prefix WITHOUT matching match -> must NOT exempt",
         {"entries": [{"path_prefix": "audit/", "match": "/Users/other/thing"}]}, False),
        ("path_prefix alone (no match key) -> must NOT exempt",
         {"entries": [{"path_prefix": "audit/"}]}, False),
        ("wrong prefix -> must NOT exempt",
         {"entries": [{"path_prefix": "modules/", "match": "/Users/real/thing"}]}, False),
        ("empty allowlist", {"entries": []}, False),
    ]
    for label, allow, want in cases:
        got = allowlisted(hit, allow)
        if got != want:
            print(f"SELF-TEST FAIL: allowlisted({label}) -> {got}, want {want}")
            return 1
        asserts += 1

    # load_allowlist: absent file must degrade to an EMPTY allowlist, never to
    # something that exempts everything.
    real = ALLOWLIST
    try:
        globals()["ALLOWLIST"] = Path(__file__).resolve().parent / "no-such-folder" / "allowlist.json"      # /nonexistent is "permission denied" on some clusters
        if load_allowlist() != {"entries": []}:
            print("SELF-TEST FAIL: load_allowlist() on a missing file did not return an empty allowlist")
            return 1
        asserts += 1
    finally:
        globals()["ALLOWLIST"] = real

    # ---- scan modes: an untracked file must not pass vacuously (planted control) ----
    import os
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        repo = Path(td)
        env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        try:
            subprocess.run(["git", "init", "-q", str(repo)], check=True, capture_output=True, env=env)
            (repo / "clean.md").write_text("a relative path: gen/status.py\n")
            (repo / ".gitignore").write_text("ignored.md\n")
            subprocess.run(["git", "-C", str(repo), "add", "clean.md", ".gitignore"], check=True,
                           capture_output=True, env=env)
        except (subprocess.CalledProcessError, FileNotFoundError) as exc:
            print(f"SELF-TEST FAIL: could not make the git fixture: {exc}")
            return 1
        planted = "/" + "Users" + "/alice/Documents/new_file\n"    # split so this line is no hit itself
        (repo / "new.md").write_text("an untracked file with a home path: " + planted)
        (repo / "ignored.md").write_text("ignored: " + planted)
        (repo / "note.weird").write_text("odd suffix: " + planted)
        nofiles = {"entries": []}
        tr = tracked_files(repo)
        f_tr, _, _ = scan_files(tr, repo, nofiles)
        un = untracked_files(repo)
        f_un, _, _ = scan_files(tr + un, repo, nofiles)
        f_ex, _, _ = scan_files([repo / "note.weird"], repo, nofiles)
        mode_cases = [
            ("tracked mode sees only the tracked files and finds nothing (the vacuous pass this mode leaves open)",
             [p.name for p in tr] == ["clean.md"] and f_tr == []),
            ("untracked mode lists the untracked file and not the ignored one",
             [p.name for p in un] == ["new.md"]),
            ("PLANTED: untracked mode catches the home path in the untracked file",
             [(h["file"], h["kind"]) for h in f_un] == [("new.md", "users_home")]),
            ("files mode scans a named file of any suffix and catches its home path",
             [(h["file"], h["kind"]) for h in f_ex] == [("note.weird", "users_home")]),
        ]
        for label, ok in mode_cases:
            if not ok:
                print(f"SELF-TEST FAIL: {label}")
                return 1
            asserts += 1

        # the command line: --files with a file that does not exist is a checker error (exit 2)
        r = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--files", str(repo / "clean.md"),
                            str(repo / "absent.md")], capture_output=True, text=True)
        if r.returncode != 2 or "not a file" not in r.stderr or "clean.md" in r.stderr:
            print(f"SELF-TEST FAIL: --files with a missing file gave exit {r.returncode}: {r.stderr.strip()}")
            return 1
        asserts += 1

        # main() itself, per mode, on this fixture: the mode wiring, not only the listing functions.
        # A non-ASCII name: git quotes it unless core.quotepath=off, and a quoted name is no file.
        import contextlib
        import io
        uml = "notiz_\u00fc.md"
        (repo / uml).write_text("a non-ASCII name: " + planted)

        def run_main(argv, at=repo, allow=nofiles):
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                code = main(argv, repo=at, allow=allow)
            return code, out.getvalue()

        c_tr, o_tr = run_main([])
        c_un, o_un = run_main(["--untracked", "--verbose"])
        c_fi, o_fi = run_main(["--files", str(repo / "note.weird")])
        with tempfile.TemporaryDirectory() as td2:
            empty = Path(td2)
            subprocess.run(["git", "init", "-q", str(empty)], check=True, capture_output=True, env=env)
            (empty / "only.md").write_text("nothing to see\n")
            c_em, o_em = run_main([], at=empty)
            c_em2, o_em2 = run_main(["--untracked"], at=empty)
            # a tracked file deleted from the work tree (listed, not a file) and one that cannot be read
            (empty / "gone.md").write_text("x\n")
            (empty / "locked.md").write_text("x\n")
            subprocess.run(["git", "-C", str(empty), "add", "only.md", "gone.md", "locked.md"], check=True,
                           capture_output=True, env=env)
            (empty / "gone.md").unlink()
            (empty / "locked.md").chmod(0)
            as_root = os.access(empty / "locked.md", os.R_OK)     # root reads it anyway: then 0 unreadable
            c_sk, o_sk = run_main([], at=empty)
            (empty / "locked.md").chmod(0o644)
            try:
                with contextlib.redirect_stderr(io.StringIO()):
                    _git_files(empty / "no-such-folder")
                git_error = False
            except SystemExit as e:
                git_error = e.code == 2
        c_al, o_al = run_main(["--untracked"], allow={"entries": [{"file": "new.md"}, {"file": uml}]})
        (repo / "adir").mkdir()
        unr: list = []
        scan_files([repo / "adir"], repo, nofiles, unr)
        main_cases = [
            ("main, tracked mode: exit 0, and it names all 3 untracked files it did not scan, "
             "the non-ASCII one and the odd suffix included",
             c_tr == 0 and "SUMMARY mode=tracked findings=0" in o_tr and "untracked_not_scanned=3" in o_tr
             and uml in o_tr and "note.weird" in o_tr),
            ("main, tracked mode: the tracked file outside the scanned suffixes is counted as skipped",
             "skipped_suffix=1" in o_tr and ".gitignore" in o_tr),
            ("PLANTED: main --untracked: exit 1, the home paths in new.md and in the non-ASCII name are found",
             c_un == 1 and "files=3 " in o_un and "new.md:1 [users_home]" in o_un and f"{uml}:1 [users_home]" in o_un),
            ("main --untracked: the untracked file outside the scanned suffixes is reported as skipped",
             "skipped_suffix=2 skipped_not_a_file=0 skipped_unreadable=0" in o_un
             and "check_local_paths: 2 file(s) skipped (suffix not scanned): .gitignore, note.weird\n" in o_un),
            ("main --untracked --verbose prints each hit's text",
             "an untracked file with a home path" in o_un),
            ("main --files: a named file of any suffix is scanned (exit 1), its text not printed without --verbose",
             c_fi == 1 and "note.weird:1 [users_home]" in o_fi and "odd suffix" not in o_fi),
            ("main honours the allowlist it is given (both planted hits exempted: exit 0)",
             c_al == 0 and "allowlisted=2" in o_al),
            ("main counts a deleted tracked file and an unreadable one as skipped, not as scanned",
             c_sk == 0 and "skipped_not_a_file=1" in o_sk and "gone.md" in o_sk
             and (f"files={2 if as_root else 1} " in o_sk)
             and (f"skipped_unreadable={0 if as_root else 1}" in o_sk)
             and (as_root or "skipped (could not be read): locked.md" in o_sk)),
            ("a git listing that fails is a checker error (exit 2), not an empty list", git_error),
            ("main, tracked mode with no tracked file: refuses to report clean (exit 2)",
             c_em == 2 and "refusing" in o_em),
            ("main --untracked with only an untracked file: scans it (exit 0, 1 file)",
             c_em2 == 0 and "files=1 " in o_em2),
            ("a file that cannot be read is reported, not dropped", unr == [("adir", "unreadable")]),
        ]
        for label, ok in main_cases:
            if not ok:
                print(f"SELF-TEST FAIL: {label}")
                print(o_tr, o_un, o_fi, o_em, o_em2, o_sk, o_al, sep="\n---\n")
                return 1
            asserts += 1

    print("SELF-TEST OK - positive (2 hits), negative (0 FPs), vacuity, 2 flattened-path, "
          "8 allowlist-branch, 1 load-allowlist, 5 scan-mode and 12 main() controls (planted untracked leaks, "
          "one with a non-ASCII name) all pass.")
    print(f"SELFTEST_OK check_local_paths {asserts}")
    return 0


def main(argv: list[str] | None = None, repo: Path = AGENT_DIR, allow: dict | None = None) -> int:
    ap = argparse.ArgumentParser(description="Local absolute paths in this public repository.")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--untracked", action="store_true",
                      help="also scan untracked files git does not ignore (before `git add`)")
    mode.add_argument("--files", nargs="+", type=Path, metavar="FILE",
                      help="scan only these files, whatever their suffix")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()

    allow = load_allowlist() if allow is None else allow
    not_scanned = []
    skipped_files: list[tuple[str, str]] = []
    if args.files:
        mode_name = "files"
        missing = [str(f) for f in args.files if not f.is_file()]
        if missing:
            print(f"ERROR: not a file: {', '.join(missing)}", file=sys.stderr)
            return 2
        files = list(args.files)
    else:
        files = tracked_files(repo, skipped_files)
        if args.untracked:
            mode_name = "tracked+untracked"
            files += untracked_files(repo, skipped_files)
        else:
            mode_name = "tracked"
            # every untracked file, whatever its suffix, is one this mode did not scan
            un_skipped: list[tuple[str, str]] = []
            not_scanned = [str(p.relative_to(repo)) for p in untracked_files(repo, un_skipped)] + \
                [rel for rel, _ in un_skipped]
    if not files:
        print("ERROR: no files matched - refusing to report 'clean'", file=sys.stderr)
        return 2

    findings, skipped, self_excluded = scan_files(files, repo, allow, skipped_files)
    scanned = len(files) - self_excluded - sum(1 for _, r in skipped_files if r == "unreadable")

    print(f"check_local_paths: mode = {mode_name}; coverage = {scanned} files scanned, "
          f"{len(findings)} finding(s), {skipped} allowlisted, "
          f"{self_excluded} self-excluded (rule-defining files)")
    if not_scanned:
        print(f"check_local_paths: {len(not_scanned)} untracked file(s) NOT scanned in this mode "
              f"(pass --untracked to scan them), e.g. "
              + ", ".join(not_scanned[:3]))
    for reason, why in (("suffix", "suffix not scanned"), ("not a file", "listed by git but not a regular file"),
                        ("unreadable", "could not be read")):
        names = [rel for rel, r in skipped_files if r == reason]
        if names:
            print(f"check_local_paths: {len(names)} file(s) skipped ({why}): " + ", ".join(names[:5])
                  + (", ..." if len(names) > 5 else ""))
    if findings and args.verbose:
        for f in findings:
            print(f"  {f['file']}:{f['line']} [{f['kind']}] {f['match']}")
            print(f"      {f['text']}")
    elif findings:
        for f in findings[:10]:
            print(f"  {f['file']}:{f['line']} [{f['kind']}] {f['match']}")

    print(f"check_local_paths: SUMMARY mode={mode_name} findings={len(findings)} "
          f"files={scanned} allowlisted={skipped} "
          f"self_excluded={self_excluded} untracked_not_scanned={len(not_scanned)} "
          f"skipped_suffix={sum(1 for _, r in skipped_files if r == 'suffix')} "
          f"skipped_not_a_file={sum(1 for _, r in skipped_files if r == 'not a file')} "
          f"skipped_unreadable={sum(1 for _, r in skipped_files if r == 'unreadable')}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
