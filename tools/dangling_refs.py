#!/usr/bin/env python3
"""dangling_refs.py - references from kept files to paths that a restructuring removed.

    python3 tools/dangling_refs.py --before REF [--json OUT] [--show N]
    python3 tools/dangling_refs.py --self-test

A reference is DANGLING when a tracked text file names a path that was tracked at REF and is gone
now. Comparing against what existed at REF, not against "does this path exist", keeps the two
meanings of `modules/` apart: `modules/module_70.md` was this repository's documentation, while
`modules/70_livestock/...` is model code in the MAgPIE checkout and was never tracked here.

Forms counted as dangling:
  path        a full repository-relative path, also behind `./`, `../` or `magpie-agent/`
  directory   a removed directory, with or without its trailing slash when it has two segments
  file name   a bare file name that only removed files carried
  template    a path or name with a placeholder (`XX`, `NN`, `{N}`, `<checker>`, `*`) that matches
              removed files and no file that exists now
  command     a slash command (`/name`) whose command file (`commands/<name>.md`, or the old
              `agent/commands/<name>.md`) was removed and has no successor in either place

Reported but NOT counted, because the tool cannot tell which meaning is intended:
  ambiguous   a removed directory whose name also exists in the model checkout (`modules/`, `scripts/`)
  generated   a bare name of an index product (`equation_index.md`, `MANIFEST.json`): the tracked
              copy is gone, the file is now built per checkout
  renamed     an old name of a renamed command or file (RENAMED), as a command, a bare file name or a path
              ending in it, on a line that is a note of the rename: it names the new one too AND carries a
              rename marker (RENAME_MARKER: the word renamed or formerly, `was <old>`, or `now <new>`, the
              name in quotes, bold or behind a path allowed). The old name on any other line is counted,
              also when the line names the new one as well (`type /update; magpie-update notes ...`).

Not scanned: the manifest and this tool (RECORDS), whose job is to list removed paths, and the
released sections of CHANGELOG.md (every line under a `## [x.y...]` heading, up to the next `## `
heading), whose entries name the files of their release. The changelog's other lines, its
`[Unreleased]` section among them, are scanned like any file; the report says how many lines of
released sections it set aside.

Exempt as a SOURCE (SOURCE_EXEMPTION): references made from files under `gen/gams_index/rolemap_lib/`
are set aside, not counted, and the report says how many in one line. References from elsewhere TO
files in that directory are checked like any other.

A count of 0 does not prove the kept files are free of dead references: prose that names a removed
thing without a path is invisible here.

Exit 0: none. Exit 1: dangling references found. Exit 2: usage or git error.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[1]
TEXT_SUFFIXES = {".md", ".py", ".sh", ".R", ".r", ".yml", ".yaml", ".json", ".txt", ".js", ".cfg", ""}
SEG = r"[A-Za-z0-9_.{}<>*-]+"
TOKEN_RE = re.compile(rf"(?:\.\./)*{SEG}(?:/{SEG})+/?"                       # a/b, a/b/c/, ../a/b
                      rf"|[A-Za-z0-9_.-]+/(?![A-Za-z0-9_.{{<*])"             # a/  (one segment, with its slash)
                      r"|[A-Za-z0-9_{}<>*-]+\.[A-Za-z][A-Za-z0-9]{0,4}\b")   # a bare file name
COMMAND_RE = re.compile(r"(?<![\w/.:-])/([a-z][a-z0-9-]{2,})\b(?!/)")
OUTSIDE_RE = re.compile(r"[*`]*<(?:root|magpie-root)>/")   # `<root>/AGENT.md`: the deployed copy in the model root
TEMPLATE_RE = re.compile(r"XX|NN|\{[^}]*\}|<[^>]*>|\*+")
PREFIXES = ("magpie-agent/",)          # how sibling documents address this repository
COUNTED = ("path", "directory", "file name", "template", "command")
RECORDS = ("tools/delete_manifest.py",   # files whose job is to list removed paths: the manifest and this
           "tools/dangling_refs.py")     # tool's fixtures
CHANGELOG = "CHANGELOG.md"               # only its released sections are set aside (released_blanked)
RELEASED_RE = re.compile(r"^## \[\d+\.\d+")   # `## [1.1.0] - 2026-06-05`; `## [Unreleased]` is not one
GENERATED_NAMES = {"MANIFEST.json"}
# Renamed commands and files: the old reference -> the text of its successor. A line that names both is a note of the
# rename; a line that names the old one alone is still a dangling reference.
RENAMED = {"/update": "magpie-update", "update.md": "magpie-update.md"}
# A line is a note of a rename only with a marker that says so. NAME_LEAD is what may stand before a name: quotes,
# bold, a parenthesis, a slash or the folders of a path.
RENAME_MARKER = re.compile(r"\b(?:renamed|formerly)\b", re.I)
NAME_LEAD = r"[`*(\"']*[\w./-]*?"


def rename_note(line: str, key: str) -> bool:
    """True when `line` is a note of the rename of `key` (a RENAMED key): it names the new name and carries a marker."""
    new = RENAMED[key]
    if new not in line:
        return False
    return bool(RENAME_MARKER.search(line)
                or re.search(rf"\bnow\s+{NAME_LEAD}{re.escape(new)}", line)
                or re.search(rf"\bwas\s+{NAME_LEAD}{re.escape(key)}", line))


def renamed_key(tok: str, form: str) -> str | None:
    """The RENAMED key a hit names: the command or file name itself, or the file name a path ends in."""
    if form in ("file name", "command") and tok in RENAMED:
        return tok
    if form == "path" and Path(tok).name in RENAMED:
        return Path(tok).name
    return None
# One directory whose files are not counted as SOURCES of references: (directory, reason). References
# TO files inside it are still checked. The report prints how many references this sets aside, so a
# widening of the exemption shows up as a jump in that number.
SOURCE_EXEMPTION = ("gen/gams_index/rolemap_lib/",
                    "old checker code kept for release 1 as the engine of the role map; its comments and "
                    "strings name files of the old documentation layout")


def released_blanked(text: str) -> tuple[str, int]:
    """The changelog with every line of a released section blanked (line numbers kept), and how many
    lines were blanked. A released section runs from its `## [x.y...]` heading to the next `## ` heading."""
    out, released, n = [], False, 0
    for line in text.splitlines():
        if line.startswith("## "):
            released = bool(RELEASED_RE.match(line))
        if released:
            out.append("")
            n += 1
        else:
            out.append(line)
    return "\n".join(out), n


def exempt_source(rel: str, exemption: tuple[str, str] | None = SOURCE_EXEMPTION) -> bool:
    """True when references made FROM the file `rel` are set aside under the exemption."""
    return bool(exemption) and rel.startswith(exemption[0])


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout


def product_names(repo: Path) -> set[str]:
    """Names of the files the index generator writes, read from its product table."""
    names = set(GENERATED_NAMES)
    build = repo / "gen" / "gams_index" / "build.py"
    if build.is_file():
        text = build.read_text(encoding="utf-8")
        block = re.search(r"^PRODUCTS = \{(.*?)^\}", text, re.S | re.M)
        for name in re.findall(r'"([a-z0-9_]+)"\s*:', block.group(1) if block else ""):
            names.update({name + ".md", name + ".json"})
    return names


class Removed:
    """What left the tree between REF and now, in the shapes a reference can take."""

    def __init__(self, before: list[str], now: list[str], model_root: Path | None = None,
                 generated: set[str] | None = None):
        now_set = set(now)
        self.now_files = now_set
        self.now_names = {Path(p).name for p in now}
        self.files = set(before) - now_set
        self.generated = set(generated or ()) - self.now_names
        self.names = {Path(p).name for p in self.files} - self.now_names - self.generated
        gone_dirs = self._dirs(before) - self._dirs(now)
        # a directory name that still exists in the model checkout is ambiguous (`modules/`)
        self.ambiguous = {d for d in gone_dirs if model_root and (model_root / d).is_dir()}
        self.dirs = gone_dirs - self.ambiguous

        def commands(paths):
            # the old layout kept command files in agent/commands/, the lean layout in commands/
            return {Path(p).stem for p in paths if re.search(r"(^|/)(agent/)?commands/[^/]+\.md$", p)}
        self.commands = commands(self.files) - commands(now_set)

    @staticmethod
    def _dirs(paths) -> set[str]:
        out = set()
        for p in paths:
            parts = Path(p).parts[:-1]
            for i in range(1, len(parts) + 1):
                out.add("/".join(parts[:i]) + "/")
        return out


def removed_sets(before: list[str], now: list[str], model_root: Path | None, repo: Path):
    r = Removed(before, now, model_root)
    return r.files, r.names, r.dirs


def template_matches(token: str, rem: Removed) -> bool:
    if not TEMPLATE_RE.search(token):
        return False
    literal = re.sub(r"\.[A-Za-z0-9]{1,5}$", "", TEMPLATE_RE.sub("", token)).replace("/", "")
    if len(literal) < 4:                      # `*.md`, `XX.md`: a pattern with nothing to hold on to
        return False
    rx = re.compile("^" + ".*".join(re.escape(x) for x in TEMPLATE_RE.split(token)) + "$")
    gone, now = (rem.files, rem.now_files) if "/" in token else (rem.names, rem.now_names)
    return any(rx.match(p) for p in gone) and not any(rx.match(p) for p in now)


def normalise(tok: str) -> str:
    tok = tok.strip("*").rstrip(".,;:)")
    tok = re.sub(r":\d+(-\d+)?$", "", tok)
    while tok.startswith(("./", "../")):
        tok = tok.split("/", 1)[1]
    for prefix in PREFIXES:
        if tok.startswith(prefix):
            tok = tok[len(prefix):]
    return tok


def scan(text: str, rem: Removed) -> list[tuple[int, str, str]]:
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        for m in TOKEN_RE.finditer(line):
            if OUTSIDE_RE.match(m.group(0)):
                continue   # a path under the model root or another named root, not in this repository
            tok = normalise(m.group(0))
            if not tok:
                continue
            if tok in rem.files:
                hits.append((n, tok, "path"))
            elif tok.endswith("/") and tok in rem.dirs:
                hits.append((n, tok, "directory"))
            elif "/" in tok and not tok.endswith("/") and tok + "/" in rem.dirs:
                hits.append((n, tok, "directory"))
            elif tok.endswith("/") and tok in rem.ambiguous:
                hits.append((n, tok, "ambiguous"))
            elif "/" not in tok and tok in rem.names:
                hits.append((n, tok, "file name"))
            elif "/" not in tok and tok in rem.generated:
                hits.append((n, tok, "generated"))
            elif template_matches(tok, rem):
                hits.append((n, tok, "template"))
        for m in COMMAND_RE.finditer(line):
            if m.group(1) in rem.commands:
                hits.append((n, "/" + m.group(1), "command"))
    lines = text.splitlines()
    out = []
    for n, tok, f in hits:
        key = renamed_key(tok, f)
        out.append((n, tok, "renamed" if key and rename_note(lines[n - 1], key) else f))
    return out


def scan_text(text: str, gone_files, gone_names, gone_dirs) -> list[tuple[int, str, str]]:
    """The three-set form, kept for callers that hold only those sets."""
    rem = Removed([], [])
    rem.files, rem.names, rem.dirs = set(gone_files), set(gone_names), set(gone_dirs)
    return scan(text, rem)


def tally(texts: dict[str, str], rem: Removed, exemption: tuple[str, str] | None = SOURCE_EXEMPTION) -> dict:
    """Scan each (repository-relative path -> text) and count. Files under the exemption's directory are
    scanned too, but their hits go to `exempt`, not to the count."""
    files, exempt = [], []
    forms: dict[str, int] = {}
    for rel, text in texts.items():
        hits = scan(text, rem)
        counted = [h for h in hits if h[2] in COUNTED]
        if not hits:
            continue
        row = {"file": rel, "n": len(counted), "uncounted": len(hits) - len(counted),
               "hits": [{"line": n, "ref": t, "form": f} for n, t, f in hits]}
        if exempt_source(rel, exemption):
            exempt.append(row)
            continue
        for _, _, form in hits:
            forms[form] = forms.get(form, 0) + 1
        files.append(row)
    files.sort(key=lambda d: (-d["n"], d["file"]))
    exempt.sort(key=lambda d: (-d["n"], d["file"]))
    return {"files_with_dangling": sum(1 for f in files if f["n"]), "dangling": sum(f["n"] for f in files),
            "by_form": dict(sorted(forms.items())), "files": files,
            "exemption": list(exemption) if exemption else None,
            "set_aside": sum(f["n"] for f in exempt), "set_aside_files": sum(1 for f in exempt if f["n"]),
            "exempt_files": exempt}


def exemption_line(rep: dict) -> str | None:
    """The one report line that makes the exemption visible; None when no exemption is in force."""
    if not rep.get("exemption"):
        return None
    d, why = rep["exemption"]
    return (f"  set aside: {rep['set_aside']} references from {rep['set_aside_files']} files under {d} "
            f"(exempt as a source: {why})")


def run(repo: Path, before_ref: str, model_root: Path | None, exclude: tuple[str, ...] = RECORDS,
        exemption: tuple[str, str] | None = SOURCE_EXEMPTION) -> dict:
    before = git(repo, "ls-tree", "-r", "--name-only", before_ref).splitlines()
    now = git(repo, "ls-files").splitlines()
    rem = Removed(before, now, model_root, product_names(repo))
    texts: dict[str, str] = {}
    for rel in now:
        p = repo / rel
        if p.suffix not in TEXT_SUFFIXES or not p.is_file() or rel in exclude:
            continue
        try:
            texts[rel] = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
    released = 0
    if CHANGELOG in texts:
        texts[CHANGELOG], released = released_blanked(texts[CHANGELOG])
    rep = tally(texts, rem, exemption)
    return {"before": before_ref, "tracked_before": len(before), "tracked_now": len(now),
            "removed_files": len(rem.files), "files_scanned": len(texts), "changelog_released_lines": released, **rep}


def self_test_run_checks() -> list[tuple[str, bool]]:
    """run() and main() on a throwaway git repository: the git listing at REF and now, the records and
    suffixes it skips, an undecodable file, the model root that makes `modules/` ambiguous, and the
    exit codes (0 none, 1 found, 2 git error)."""
    import os
    checks: list[tuple[str, bool]] = []
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    with tempfile.TemporaryDirectory() as td:
        repo, model = Path(td) / "repo", Path(td) / "model"
        (model / "modules").mkdir(parents=True)
        (model / "main.gms").write_text("* model\n")
        ref = "Read audit/gone.md and modules/module_1.md; see `modules/`.\n"
        # the changelog: a planted dangling reference in [Unreleased] (line 4, counted) and the same
        # references in a released section, its subsection included (set aside)
        changelog = ("# Changelog\n\n## [Unreleased]\n- Planted: see audit/gone.md.\n\n"
                     "## [1.0.0] - 2026-01-01\n- Released: " + ref + "### Removed\n- audit/gone.md\n")
        files = {"AGENT.md": ref, "audit/gone.md": "x\n", "modules/module_1.md": "x\n",
                 "CHANGELOG.md": changelog, "tools/delete_manifest.py": ref, "blob.dat": ref,
                 "kept/clean.md": "nothing removed here\n"}

        def g(*args):
            return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t",
                                   "-c", "commit.gpgsign=false", *args],
                                  check=True, capture_output=True, text=True, env=env).stdout
        try:
            repo.mkdir()
            g("init", "-q")
            for rel, text in files.items():
                (repo / rel).parent.mkdir(parents=True, exist_ok=True)
                (repo / rel).write_text(text)
            (repo / "latin.md").write_bytes(b"caf\xe9 audit/gone.md\n")       # not UTF-8: skipped
            g("add", "-A")
            g("commit", "-q", "-m", "before")
            g("tag", "before")
            g("rm", "-q", "audit/gone.md", "modules/module_1.md")
            g("commit", "-q", "-m", "after")
        except (subprocess.CalledProcessError, FileNotFoundError) as e:
            return [(f"run(): the git fixture could be made ({e})", False)]
        rep = run(repo, "before", model)
        rep_nomodel = run(repo, "before", None)
        rep_all = run(repo, "before", model, exclude=())
        by_file = {f["file"]: sorted((h["ref"], h["form"]) for h in f["hits"]) for f in rep["files"]}
        checks += [
            ("run(): the listing at REF and now (8 tracked before, 6 now, 2 removed)",
             (rep["tracked_before"], rep["tracked_now"], rep["removed_files"]) == (8, 6, 2)),
            ("run(): records, suffixes outside TEXT_SUFFIXES and an undecodable file are not scanned",
             rep["files_scanned"] == 3 and set(by_file) == {"AGENT.md", "CHANGELOG.md"}),
            ("run(): the removed path is counted; `modules/` is ambiguous where the model root has modules/",
             by_file.get("AGENT.md") == [("audit/gone.md", "path"), ("modules/", "ambiguous"),
                                        ("modules/module_1.md", "path")]),
            ("run(): CHANGELOG.md: a dangling reference in [Unreleased] is counted; one in a released section "
             "(its subsections included) is not",
             by_file.get("CHANGELOG.md") == [("audit/gone.md", "path")]
             and [h["line"] for f in rep["files"] if f["file"] == "CHANGELOG.md" for h in f["hits"]] == [4]
             and rep["changelog_released_lines"] == 4 and rep["dangling"] == 3),
            ("run(): without a model root `modules/` is a removed directory and is counted",
             rep_nomodel["dangling"] == 4),
            ("run(): with no exclusions the record file is scanned and counted too",
             rep_all["files_scanned"] == 4 and rep_all["dangling"] == 5),
        ]
        # main(): the exit codes, through the command line
        def cli(*argv):
            r = subprocess.run([sys.executable, str(HERE), "--repo", str(repo), "--model-root", str(model), *argv],
                               capture_output=True, text=True, env=env)
            return r.returncode, r.stdout + r.stderr
        rc1, out1 = cli("--before", "before")
        rc0, out0 = cli("--before", "HEAD")
        rc2, out2 = cli("--before", "no-such-ref")
        checks += [
            ("main(): dangling references found -> exit 1, and the count is printed",
             rc1 == 1 and "dangling_refs: 3 references in 2 files" in out1),
            ("main(): the lines of released changelog sections set aside are reported",
             "set aside: 4 lines of released sections of CHANGELOG.md" in out1),
            ("main(): the examples listed per file are the counted references, not the ambiguous ones",
             "e.g. audit/gone.md; modules/module_1.md\n" in out1),
            ("main(): nothing removed since REF -> exit 0", rc0 == 0 and "dangling_refs: 0 references" in out0),
            ("main(): a ref git does not know -> exit 2 with git's message", rc2 == 2 and "git failed" in out2),
        ]
    return checks


def self_test() -> int:
    before = ["modules/module_70.md", "modules/module_70_notes.md", "audit/answer_rubric.md",
              "scripts/check_scaling.py", "audit/archive/rounds/round58/notes.md", "audit/tools/check_a.py",
              "cross_module/land_balance_conservation.md", "agent/commands/validate-semantic.md",
              "agent/commands/sync.md", "agent/helpers/kept.md", "agent/helpers/removed_helper.md",
              "scaffold/equation_index.md", "reference/core_dependencies.dot", "AGENT.md"]
    now = ["AGENT.md", "agent/commands/sync.md", "agent/helpers/kept.md", "gen/gams_index/build.py",
           "preproc/agent/commands/trace-input.md"]
    with tempfile.TemporaryDirectory() as td:
        model = Path(td)
        (model / "modules").mkdir()
        (model / "scripts").mkdir()
        rem = Removed(before, now, model, {"equation_index.md", "MANIFEST.json"})
        _, _, gd = removed_sets(["modules/module_70.md", "audit/x.md"], [], model, model)
    lines = [
        "See `modules/module_70.md` for livestock.",                                  # 1 path
        "Run `bash scripts/check_scaling.py` first; rubric: answer_rubric.md.",     # 2 path + file name
        "Notes live in `modules/module_XX_notes.md` and rounds in audit/archive/rounds/round{N}/notes.md.",  # 3 two templates
        "The record is under `audit/`.",                                              # 4 directory
        "Model code: modules/70_livestock/fbask_jan16/equations.gms:12 and config/default.cfg.",  # 5 none
        "The index is built by gen/gams_index/build.py into index/.",                # 6 none
        "A sentence that merely says modules and audit in prose.",                   # 7 none
        "The other agent says: read magpie-agent/modules/module_70.md first.",       # 8 path behind a prefix
        "A relative link: [land](../cross_module/land_balance_conservation.md).",    # 9 path behind ../
        "All of `modules/module_*.md` and `audit/tools/<checker>.py`.",              # 10 two templates
        "The checkers live in audit/tools and nowhere else.",                        # 11 directory without its slash
        "Run /validate-semantic, then /sync, then /trace-input.",                    # 12 one command
        "Graph: core_dependencies.dot.",                                             # 13 file name, other extension
        "Module docs live in `modules/` and runners in `scripts/`.",                 # 14 two ambiguous, none counted
        "Look in equation_index.md and MANIFEST.json.",                              # 15 two generated, none counted
        "Each helper is `agent/helpers/XX.md`; model files are `*.gms`.",            # 16 none
        "Bold: **modules/module_70.md** and a URL https://example.org/validate-semantic/x.",  # 17 one path
        "The other agent says: magpie-agent/modules/module_XX.md.",                  # 18 template behind a prefix
        "Copy it: cp AGENT.md <root>/AGENT.md; see <magpie-root>/modules/module_70.md.",  # 19 outside the repository
    ]
    hits = scan("\n".join(lines), rem)
    by_line: dict[int, list[tuple[str, str]]] = {}
    for n, tok, form in hits:
        by_line.setdefault(n, []).append((tok, form))

    def counted(n):
        return sorted(h for h in by_line.get(n, []) if h[1] in COUNTED)

    checks = [
        ("a full path to a removed file is found", counted(1) == [("modules/module_70.md", "path")]),
        ("a path with a command prefix and a bare file name on one line are both found",
         counted(2) == [("answer_rubric.md", "file name"), ("scripts/check_scaling.py", "path")]),
        ("templated references (XX, {N}) are found", len(counted(3)) == 2 and all(f == "template" for _, f in counted(3))),
        ("a removed directory named with its slash is found", counted(4) == [("audit/", "directory")]),
        ("NEGATIVE CONTROL: model code paths under modules/ and config/ are not flagged", 5 not in by_line),
        ("NEGATIVE CONTROL: paths that still exist are not flagged", 6 not in by_line),
        ("NEGATIVE CONTROL: plain words are not flagged", 7 not in by_line),
        ("a path behind the sibling's `magpie-agent/` prefix is found", counted(8) == [("modules/module_70.md", "path")]),
        ("a path behind `../` is found", counted(9) == [("cross_module/land_balance_conservation.md", "path")]),
        ("a glob and an angle-bracket placeholder are found as templates",
         counted(10) == [("audit/tools/<checker>.py", "template"), ("modules/module_*.md", "template")]),
        ("a removed directory of two segments without its slash is found", counted(11) == [("audit/tools", "directory")]),
        ("a slash command whose file was removed is found; kept and sibling commands are not",
         counted(12) == [("/validate-semantic", "command")]),
        ("a bare removed file name with another extension is found", counted(13) == [("core_dependencies.dot", "file name")]),
        ("a directory that also exists in the model checkout is reported as ambiguous and not counted",
         counted(14) == [] and sorted(by_line.get(14, [])) == [("modules/", "ambiguous"), ("scripts/", "ambiguous")]),
        ("a bare index product name is reported as generated and not counted",
         counted(15) == [] and sorted(f for _, f in by_line.get(15, [])) == ["generated", "generated"]),
        ("NEGATIVE CONTROL: a template that matches a kept file, and a bare glob, are not flagged", 16 not in by_line),
        ("NEGATIVE CONTROL: a template with almost no literal text (`XX.md`) is not flagged, though it matches removed files",
         not [h for h in scan("Any `XX.md` will do.", rem) if h[2] == "template"]),
        ("a path in bold is found; a URL segment is not a command", counted(17) == [("modules/module_70.md", "path")]),
        ("a template behind the sibling's prefix is found", counted(18) == [("modules/module_XX.md", "template")]),
        ("a path under <root>/ or <magpie-root>/ is outside the repository: not counted", counted(19) == []),
        ("the three-set form still finds a path", scan_text("x modules/module_70.md", {"modules/module_70.md"}, set(), set())
         == [(1, "modules/module_70.md", "path")]),
        ("a removed directory that exists in the model checkout (`modules/`) is never counted; `audit/` is", gd == {"audit/"}),
    ]
    # The source exemption, through tally() with the real SOURCE_EXEMPTION constant. One dangling reference
    # (`audit/answer_rubric.md`, removed) is planted in three files: inside the exempt directory (set aside),
    # in a sibling under gen/gams_index/ (counted: catches a widening to gen/ or gen/gams_index/), and in a
    # file whose name merely starts with the directory name (counted: catches a prefix test without the
    # slash). A fourth file, outside, names a REMOVED file inside the exempt directory (counted).
    # the fixture names the directory itself, so a removed or emptied constant fails the checks instead of crashing
    xd = "gen/gams_index/rolemap_lib/"
    ref = "See audit/answer_rubric.md for the rubric."
    rem_x = Removed(before + [xd + "gone_checker.py"], now + [xd + "kept_checker.py"])
    texts = {xd + "kept_checker.py": ref,
             "gen/gams_index/build.py": ref,
             xd.rstrip("/") + ".py": ref,
             "tools/caller.md": f"The engine was {xd}gone_checker.py; {xd}kept_checker.py still is."}
    t = tally(texts, rem_x)
    by_file = {f["file"]: sorted((h["ref"], h["form"]) for h in f["hits"] if h["form"] in COUNTED) for f in t["files"]}
    t_off = tally(texts, rem_x, None)
    line = exemption_line(t)
    checks += [
        ("exempt (a): a dangling reference from a file inside the exempt directory is not counted, but set aside",
         xd + "kept_checker.py" not in by_file and [f["file"] for f in t["exempt_files"]] == [xd + "kept_checker.py"]
         and t["set_aside"] == 1 and t["set_aside_files"] == 1),
        ("exempt (b): the same reference from a sibling under gen/gams_index/ is counted",
         by_file.get("gen/gams_index/build.py") == [("audit/answer_rubric.md", "path")]),
        ("exempt (b): ... and from a file whose name only starts with the directory's name",
         by_file.get(xd.rstrip("/") + ".py") == [("audit/answer_rubric.md", "path")]),
        ("exempt (c): a reference from outside to a removed file inside the exempt directory is counted; a kept one is not",
         by_file.get("tools/caller.md") == [(xd + "gone_checker.py", "path")]),
        ("exempt: the count is exactly the three counted references", t["dangling"] == 3 and t["files_with_dangling"] == 3),
        ("exempt: without the exemption the same texts count four", t_off["dangling"] == 4 and t_off["set_aside"] == 0
         and exemption_line(t_off) is None),
        ("exempt: the report line names the directory and the set-aside count",
         bool(line) and f"set aside: 1 references from 1 files under {xd}" in line),
        ("exempt: the exemption is in force and is the role-map library, nothing wider",
         bool(SOURCE_EXEMPTION) and SOURCE_EXEMPTION[0] == xd and bool(SOURCE_EXEMPTION[1].strip())),
    ]
    # the move of the command layer: agent/commands/ deleted, commands/ kept
    rem_c = Removed(["agent/commands/trace.md", "agent/commands/validate.md", "commands/oldcmd.md", "AGENT.md"],
                    ["commands/trace.md", "AGENT.md"])
    cmd_hits = sorted(t for _, t, f in scan("Run /trace, then /validate, then /oldcmd.", rem_c) if f == "command")
    checks += [
        ("command move: /trace is not dangling when agent/commands/trace.md left and commands/trace.md is kept",
         "/trace" not in cmd_hits),
        ("command move: a command removed from agent/commands/ or from commands/ with no successor is dangling",
         cmd_hits == ["/oldcmd", "/validate"]),
    ]
    rem_r = Removed(["commands/update.md", ".claude/commands/update.md", "AGENT.md"],
                    ["commands/magpie-update.md", ".claude/commands/magpie-update.md", "AGENT.md"])
    ren_lines = ["`/update` is now `/magpie-update`",                                    # 1 note: now <new>
                 "the shim update.md, now magpie-update.md",                             # 2 note: now <new>
                 "type /update",                                                         # 3 counted: alone
                 "remove update.md",                                                     # 4 counted: alone
                 "The old shim `.claude/commands/update.md` (now `magpie-update.md`) goes.",  # 5 note, path form
                 "Delete .claude/commands/update.md first.",                             # 6 counted: path alone
                 "To refresh, type /update; magpie-update notes the result.",            # 7 counted: no marker
                 "Copy .claude/commands/update.md beside magpie-update.md.",             # 8 counted: no marker
                 "`/magpie-update` was `/update`, a clash.",                             # 9 note: was <old>
                 "/update was renamed /magpie-update",                                   # 10 note: renamed
                 "Run /update now; magpie-update can wait."]                             # 11 counted: now <old>
    ren = scan("\n".join(ren_lines) + "\n", rem_r)
    got = sorted((n, f) for n, _, f in ren)
    checks += [
        ("renamed: an old name on a line that names the new one and a rename marker is a note (not counted); alone "
         "it is dangling",
         [g for g in got if g[0] <= 4] == [(1, "renamed"), (2, "renamed"), (3, "command"), (4, "file name")]
         and "renamed" not in COUNTED),
        ("renamed: the path form too: a path ending in the old file name is a note beside `now <new>`, counted alone",
         [g for g in got if g[0] in (5, 6)] == [(5, "renamed"), (6, "path")]),
        ("renamed: a line that names old and new with no rename marker is counted (a live instruction is not hidden)",
         [g for g in got if g[0] in (7, 8)] == [(7, "command"), (8, "path")]),
        ("renamed: `was <old>` and the word renamed are markers; `now` before the OLD name is not",
         [g for g in got if g[0] >= 9] == [(9, "renamed"), (10, "renamed"), (11, "command")]),
    ]
    cl_text = ("# Changelog\npre audit/a.md\n## [Unreleased]\nu\n## [1.1.0] - 2026-06-05\nr\n### Removed\nr\n"
               "## [1.0] - 2026-01-01\nr\n## Notes\nn\n")
    blanked, nb = released_blanked(cl_text)
    checks += [
        ("released_blanked: the preamble, [Unreleased] and a later non-release heading are kept; each `## [x.y...]` "
         "section is blanked to the next `## ` heading, line numbers kept",
         blanked.splitlines() == ["# Changelog", "pre audit/a.md", "## [Unreleased]", "u", "", "", "", "", "", "",
                                  "## Notes", "n"] and nb == 6),
    ]
    checks += self_test_run_checks()
    fails = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"  {'ok  ' if ok else 'FAIL'} {n}")
    print(f"selftest: {'PASS' if not fails else 'FAIL'} ({len(fails)} failure(s) / {len(checks)} checks)")
    return 1 if fails else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--before", help="git ref whose tracked paths define what could have been removed")
    ap.add_argument("--repo", type=Path, default=REPO)
    ap.add_argument("--model-root", type=Path, default=None, help="MAgPIE checkout (default: the directory above the repository)")
    ap.add_argument("--json", type=Path)
    ap.add_argument("--show", type=int, default=12, help="files to list")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.before:
        ap.error("--before REF required")
    repo = a.repo.resolve()
    model = (a.model_root or repo.parent).resolve()
    try:
        rep = run(repo, a.before, model if (model / "main.gms").is_file() else None)
    except subprocess.CalledProcessError as e:
        print("git failed: " + e.stderr.strip(), file=sys.stderr)
        return 2
    except FileNotFoundError:
        print("git is not available", file=sys.stderr)
        return 2
    print(f"dangling_refs: {rep['dangling']} references in {rep['files_with_dangling']} files "
          f"({rep['files_scanned']} text files scanned of {rep['tracked_now']} tracked; {rep['removed_files']} files removed since {a.before})")
    print("  by form: " + ", ".join(f"{k} {v}" for k, v in rep["by_form"].items())
          + "   (ambiguous, generated and renamed are reported, not counted)")
    if exemption_line(rep):
        print(exemption_line(rep))
    if rep["changelog_released_lines"]:
        print(f"  set aside: {rep['changelog_released_lines']} lines of released sections of {CHANGELOG} "
              f"(its [Unreleased] section is scanned)")
    for f in [f for f in rep["files"] if f["n"]][:a.show]:
        ex = "; ".join(sorted({h["ref"] for h in f["hits"] if h["form"] in COUNTED})[:4])
        print(f"  {f['n']:4d}  {f['file']}   e.g. {ex}")
    if a.json:
        a.json.write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    return 1 if rep["dangling"] else 0


if __name__ == "__main__":
    sys.exit(main())
