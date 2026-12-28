#!/usr/bin/env python3
"""pins.py - do the package clones the agent reads match what the user is running?

    python3 magpie-agent/gen/pins.py [--magpie-root DIR] [--run RUN_DIR] [--clones DIR ...] [--json OUT]
                                        [--full] [--all]
    python3 magpie-agent/gen/pins.py [--magpie-root DIR] --locate RUN_DIR NAME...
    python3 magpie-agent/gen/pins.py --self-test

Three code bases are pinned by three different records, and one lockfile cannot stand for all:

  preprocessing   the versions that PRODUCED the input data on disk: `<magpie-root>/input/renv.lock`,
                  the lockfile that travels inside the input archive. With --run, the run's own records
                  decide: the `Used data set:` lines (and md5 sums) of its `info.txt` against the
                  checkout's `input/info.txt`, and the `origin:` headers kept in its `full.gms`, which name
                  the madrat and package version that made each included input file. A clone at another
                  version than those headers name is NOT THE RUN'S; a package no header names is UNKNOWN
                  for a run whose data sets differ from the checkout's.
  magpie4         the version that WRITES the report: the run's own `renv.lock` when a run folder is
                  given, otherwise the package in the checkout's active renv library. With --run, the reports
                  in the folder are listed with their modification times and the magpie4 that wrote each
                  (`report writer` lines): the run's R session, from runstatistics.rda, for a report modified
                  inside the run-end output window; else the newest dated `<date>__<scripts>__renv.lock` file
                  that output.R left and that lists a script writing that report (REPORT_WRITERS). A `run-end
                  session` line names the session's magpie4 as the one of what the run-end output step wrote
                  when no report writer line does. When a writer line or that line names a magpie4 not shown to
                  be renv.lock's (another version or commit, a commit recorded on one side only, another kind of
                  build), the row is OTHER WRITER, never match.
                  A lockfile or DESCRIPTION entry installed from a local folder (RemoteType local or Source
                  Local) is a LOCAL BUILD: the folder may have held uncommitted changes, so it is never a match,
                  also when it records a commit (RemoteSha). An entry whose source is not recorded (a lockfile
                  entry renv wrote as Source "unknown"; a DESCRIPTION with none of RemoteType, Repository and
                  RemoteSha, as R CMD INSTALL of a folder leaves it; a broken renv library link) is SOURCE
                  UNKNOWN: it may be a local build, so it is never a match either.
  GAMS            the tree itself (see gen/gams_index/build.py --check); for a run, its `full.gms`. With
                  --run, a `gams` line gives the run's model commit (`stats$revision` in runstatistics.rda,
                  read by `Rscript --vanilla` from a temporary folder), whether this repository holds it and
                  HEAD descends from it (unknown in a shallow clone), the size of `git diff --shortstat <commit>
                  -- modules core main.gms` against the working tree (only the files changed where a partial
                  clone lacks the old contents; uncommitted changes to tracked files included; untracked files
                  listed apart), and the files the run's tree had changed at its start (`stats$status`), sorted
                  by what the start scripts rewrite; those outside modules/, core/ and main.gms (scripts/,
                  renv/) in a plain list, with no claim about why. Two lists below it, `modified at start` and
                  `untracked at start`, name every one of them, one path a line: above 60 in a list, the first 60 and
                  the command that prints the rest; "not listed" where that git status left untracked files
                  out; a line not understood is printed as it is (--all, which also prints whole every other list that a report
                  cuts with "and N more"). Paths are the model root's, also when it
                  sits inside a larger repository.

Every git command this tool runs sets GIT_NO_LAZY_FETCH=1 and GIT_ALLOW_PROTOCOL=none (for a git older than
2.44): the clones are partial (`--filter=blob:none`), and git would otherwise fetch a missing object from the
network without a word. It also passes --no-optional-locks, so that no read rewrites a repository's index.

This tool only REPORTS. It clones nothing and changes nothing. An agent must not cite `file:line` in a package
whose row is listed (any state but match) without saying which version it read.

After the rows the output prints, once, what to do for each state that occurred, in one short line each (the summary,
the dated lockfiles, not counted and the exit line as in full), and a last line naming --full. With --full it prints
instead what each state that occurred means and what to do (CLONE MISSING, PIN MISSING, MISMATCH, LOCAL BUILD, SOURCE
UNKNOWN, OTHER WRITER, NOT THE RUN'S, PARTLY, UNKNOWN, the summary, --run, the dated lockfiles, not counted, a non-zero
exit), with the commands that would clone the pinned versions. Follow those lines; they are the reference, and the
self-test checks each.

GDPuc and gdx2 (REPORT_DEPS) are preprocessing clones, judged against input/renv.lock, which clone_packages.py
follows; magpie4 also calls them when it writes a report, with the version of the checkout's renv library (with --run,
of the run's renv.lock). A row of theirs that matches input/renv.lock is counted only when that version is the clone
too; otherwise it is listed as not counted, with what was found, and left out of the count and the exit code.

Without --clones, every package on preproc/scripts/clone_packages.py's list that input/renv.lock pins with a commit
is a row, so a missing clone shows (without input/renv.lock none is expected, though clone_packages.py itself falls
back to other lockfiles); with --clones, the clones found and magpie4 are the rows. With --run, every package the
run's origin headers name is a row too.

--locate RUN NAME... [--all]: for a finished run, where each NAME sits in the run's full.gms, by comparison with the
files at the run's commit (one `ls-tree` and one `cat-file --batch`, lazy fetching off). full.gms begins with the run's
root model file, `model:` in its config.yml (main.gms in a standard run; where none is named, no file is taken to begin
it, a `root:` line says so, and a line in no file read is `not in a file this tool read`), at its line 3, after the
two header lines gms::singleGAMSfile writes. full.gms marks where each
include starts (`*$include "<file>" DONE!`; CONDITION WAS NEGATIVE marks an include that did not happen), never where
it ends, so a file's own lines are those found in place: from its marker on, its committed lines in order (a line
between two found lines of one stretch, at its place, counts as the file's, its text said to differ, unless the text of
such a line is a line of the file: a moved or swapped line stops the comparison); after a file it
includes, it resumes where its next lines are found (found twice before the next marker, or only over the end of that
file, where it resumes is not established). Lines between a file's last line found and its including file's
next line are its own when that file is unchanged at the run's start and no marker lies between; the including file's
when the file is unchanged at the start and was found whole; otherwise they are
said not to be established. A model file (a path ending in .gms): every segment of its own lines (a file with includes
has several), and whether the hub's module-file condition holds, each line ending `name beside: yes|no; cite alone:
yes|no`: both yes for a file whose whole committed text was found in place with nothing else and that is unchanged
since; name beside only for one changed since, changed at the run's start, of unknown start status, or whose end or
resumption is not established (not confirmed), and for
the root model file and an input.gms (`a file the start scripts rewrite: cite full.gms`), whatever their run text;
neither for any other file whose run text differs from the commit, or when its
text at the commit is not known (not held, not in the commit, or a partial clone offline: "could not read the
committed file"), which gives only where each inclusion starts. A path may be written as the hub reads it
(../modules/..., or from the module folder), and an included file by its bare name (several files of that name: a
request for the path; a path in another case names the included file of that spelling, said so); a .gms file with no
include marker is "not included by this run" or "no
such file"; a data file is listed at its include markers, its end not established.
A module or realization (`14_yields`, `14_yields/<realization>`): its containers (module.gms,
realization.gms) and each included file under it (data files last; a folder of data files, such as
`35_natveg/input`, lists those). Any other NAME that is a GAMS name (an attribute as in vm_land.fx
too; any other text is not searched) is a symbol: its declaration, read from the run's own text (a sets, parameters,
scalars, variables, equations, acronym, file, table, model or alias statement, or a $macro: `declared full.gms:N`; else
`no
declaration line found`, with a note for a set element, a $setglobal switch or an attribute (vm_land.fx: its base
symbol's declaration), or `declaration not checked` and why, as for a declaration GAMS may have skipped inside
conditional compilation),
and the lines it occurs on, include markers too (whole word, case-insensitive; the first 12, then a count), each with
a label (a number without one has the label before it; file paths from the model root), from the files with an
include marker above it (the root model file always) at the run's commit, a file line being that file's line at the
commit: the place a file's comparison found,
`file:line` (other files may hold the same text, rstrip); one file elsewhere, `only in file:line, not confirmed here`;
several files and no place found,
all of them, no pick; a line found in place whose text differs, `file:line, its text differs from the committed line`
(or, past a file's lines found by the rule above, `file, text of its committed line N, not confirmed here`, `file,
not at one committed line` or `file, not in its committed text`); none, `not in the committed code`, with the files
changed at the run's start included above it, nearest first (`not in a file this tool read` where the root model file is
not known). Where a labelled file changed in this checkout since the
run's commit, the line says so. The
output ends with one line stating the citation rule, which decides where it was run: cite `full.gms:N`; name a module
file beside a full.gms line only where the line's label is `file:line` alone (that file's line at the run's commit: say
"at the run's commit" where the symbol's line says this checkout changed the file since) or the line lies in the file's
own lines, the `full.gms:a-b, ...` list that follows its name on a line that says `name beside: yes` (--all prints the
whole list; say "at the run's commit" where that line says the file changed or was deleted since the run's commit); cite
the module file alone only where its line says `cite alone: yes`; otherwise `full.gms:N` alone.
rules/run_provenance.md says what each phrase means. Lists and ranges stop after "and N more": --all prints them all
(it may stand anywhere among the arguments; a line too long goes on over lines that start with four spaces).

Exit codes:
  0  every clone matches its pin (a not-counted row of GDPuc or gdx2 aside) (with --run, the --run legend line says which records judged them).
  1  at least one clone or pin is missing or does not match (or, with --run, a report writer or the run-end session
     is not shown to be the pin, or the run's or the input renv.lock cannot be read, or a dated lockfile the writer
     rule names cannot be read): the rows and the legend say which and what to do.
  2  nothing was compared: no model tree, a --run folder that is not there or is not a run folder (neither
     full.gms nor config.yml), or bad arguments (argparse).
"""
from __future__ import annotations

import argparse
import json
import mmap
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))             # gen -> `import agent_commands`

import agent_commands  # noqa: E402
import model_root  # noqa: E402
from agent_commands import PINS_CMD, PINS_RUN_CMD  # noqa: E402
from model_root import find_magpie_root  # noqa: E402

REPORTING = ("magpie4",)   # packages pinned by the run, not by the input data
# Preprocessing clones (cloned and judged at input/renv.lock's pin) that magpie4 also calls when it writes a report: their
# version there is the renv library's, or the run's renv.lock's, which input/renv.lock need not pin (report_dep_use)
REPORT_DEPS = ("GDPuc", "gdx2")
EXIT2 = "exit 2: nothing was compared; no clone was checked, so cite no package source on this tool's word"


# Lazy fetching off: GIT_NO_LAZY_FETCH=1 (git 2.44 and later) and, for an older git, which ignores it, no transport
# allowed at all (GIT_ALLOW_PROTOCOL names the protocols git may use; `none` is none of them).
NO_FETCH = {"GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": "none"}


def git_env() -> dict[str, str]:
    """The environment of every git command this tool runs on a clone or the model repository: lazy fetching off.
    The clones are partial (`--filter=blob:none`): without it, a command that needs an object the clone lacks (a file
    of another version) fetches it from the network without a word; with it, the command fails instead."""
    return {**os.environ, **NO_FETCH}


def fixture_env(**extra: str) -> dict[str, str]:
    """The environment of a self-test's own git commands on its fixture repositories: the user's, without the lazy-fetch
    switches (the hub has agents export them, and GIT_ALLOW_PROTOCOL=none refuses the fixtures' own file:// clones);
    every command of the tool under test sets them again (git_env)."""
    return {**{k: v for k, v in os.environ.items() if k not in NO_FETCH}, **extra}


def git_out(repo: Path, *args: str, index: Path | None = None) -> str | None:
    """git's output in `repo` (stripped), or None when git fails or is missing. Never fetches (git_env), and takes no
    optional lock (--no-optional-locks), so that a read such as `git status` does not rewrite the index. `git diff`
    against the working tree refreshes and writes the index all the same: give it `index`, a copy (GIT_INDEX_FILE)."""
    env = git_env() if index is None else {**git_env(), "GIT_INDEX_FILE": str(index)}
    try:
        return subprocess.run(["git", "--no-optional-locks", "-C", str(repo), *args], check=True, capture_output=True,
                              text=True, env=env).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def is_local_build(rec: dict) -> bool:
    """An entry (lockfile record or DESCRIPTION fields) installed from a local folder: RemoteType local or Source Local,
    whether or not it records a commit (RemoteSha). The folder may have held uncommitted changes, so no commit pins
    the build; a RemoteSha is only the commit the folder was at."""
    return rec.get("RemoteType") == "local" or rec.get("Source") == "Local"


UNKNOWN_LOCK = 'renv recorded Source "unknown"'
UNKNOWN_DESC = "its DESCRIPTION records no repository or remote: none of RemoteType, Repository, RemoteSha"
UNKNOWN_LINK = ("the renv library link is broken: the version is read from the link target, and the DESCRIPTION that"
                " would record its source cannot be read")


def unknown_source(d: dict, lockfile: bool) -> str | None:
    """Why an entry's source is not recorded, or None when it is: no version or commit then pins the build, which may
    be a local one. A lockfile entry: renv recorded `Source: "unknown"` (renv 1.2.2, renv_snapshot_description_source:
    no remote or repository it could trace, as for a folder installed with R CMD INSTALL whose version is newer than
    the repositories', or a repository lookup that failed). A DESCRIPTION (an installed package's, or the one the
    run-end session's sessionInfo holds): none of RemoteType, Repository and RemoteSha, as R CMD INSTALL of a folder
    leaves it (a repository, GitHub or renv install writes one of them). A local build is not unknown: it is marked."""
    if is_local_build(d):
        return None
    if lockfile:
        return UNKNOWN_LOCK if str(d.get("Source") or "").lower() == "unknown" else None
    return None if any(d.get(k) for k in ("RemoteType", "Repository", "RemoteSha")) else UNKNOWN_DESC


def text_field(v) -> str | None:
    """A lockfile field as text: a string as it is, a JSON number as written by str() (`"Version": 2.1` is "2.1"),
    anything else (true, a list, an object) None, so a field of another type is read as not recorded, never a crash."""
    if isinstance(v, str):
        return v
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return str(v)
    return None


def pkg_record(d: dict, lockfile: bool = True) -> dict:
    """An entry as this tool compares it: version, commit (RemoteSha), local build or not, RemoteUrl, and `unknown`
    (why its source is not recorded: unknown_source) only when it is not."""
    rec = {"version": text_field(d.get("Version")), "sha": text_field(d.get("RemoteSha")) or None,
           "local": is_local_build(d), "url": text_field(d.get("RemoteUrl"))}
    why = unknown_source(d, lockfile)
    if why:
        rec["unknown"] = why
    return rec


def read_lock(lock: Path) -> tuple[dict[str, dict], str | None]:
    """A lockfile's packages (pkg_record) and None; ({}, None) when the file is absent; ({}, why) when it cannot be read
    (not JSON, truncated, no Packages object), so that a broken lockfile is said to be one, never taken for an absent
    one or a traceback."""
    if not lock.is_file():
        return {}, None
    try:
        data = json.loads(lock.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as err:
        return {}, f"it cannot be read ({type(err).__name__})"
    pk = data.get("Packages") if isinstance(data, dict) else None
    if not isinstance(pk, dict):
        return {}, "it holds no Packages object"
    return {n: pkg_record(d) for n, d in pk.items() if isinstance(d, dict)}, None


def lock_packages(lock: Path) -> dict[str, dict]:
    """A lockfile's packages (read_lock); {} when it is absent or cannot be read."""
    return read_lock(lock)[0]


DESC_FIELDS = ("Version", "RemoteSha", "RemoteType", "Source", "RemoteUrl", "Repository")


def description(pkg_dir: Path) -> dict:
    """The fields of a package folder's DESCRIPTION that judge it (pkg_record): an installed package's DESCRIPTION
    carries the Remote or Repository fields renv, remotes or the repository wrote, so a local build is marked, and one
    with none of them is of unknown source. {} without the file."""
    f = pkg_dir / "DESCRIPTION"
    if not f.is_file():
        return {}
    text = f.read_text(encoding="utf-8", errors="replace")
    fields = {}
    for name in DESC_FIELDS:
        m = re.search(rf"^{name}:[ \t]*(.+)$", text, re.M)
        if m:
            fields[name] = m.group(1).strip()
    return pkg_record(fields, lockfile=False)


def clone_state(pkg_dir: Path) -> dict:
    d = description(pkg_dir)
    sha = (git_out(pkg_dir, "rev-parse", "HEAD") or None) if (pkg_dir / ".git").exists() else None
    return {"version": d.get("version"), "sha": sha}


def library_package(root: Path, name: str) -> dict:
    """The package in the checkout's renv library, newest R version first, with its Remote fields (a local build is
    marked: description). renv links each package into a shared cache; when that link is broken (after an R upgrade,
    for instance) the version is still readable from the link target, `.../<name>/<version>/<hash>/<name>`, but not
    where the package came from: the record is then of unknown source (UNKNOWN_LINK), never a match."""
    import os
    lib = root / "renv" / "library"
    cands = sorted(lib.glob("*/*/*"), reverse=True) + sorted(lib.glob("*/*"), reverse=True)
    for d in cands:
        link = d / name
        got = description(link)
        if got.get("version"):
            return got
        if link.is_symlink():
            parts = Path(os.readlink(link)).parts
            if len(parts) >= 3 and parts[-1] == name and name in parts[:-1]:
                i = len(parts) - 2 - parts[-2::-1].index(name)
                if i + 1 < len(parts) - 1:
                    return {"version": parts[i + 1], "sha": None, "local": False, "url": None,
                            "unknown": UNKNOWN_LINK}
    return {}


def verdict(pin: dict, clone: dict) -> str:
    """The row's state. A pin that is a local build is LOCAL BUILD whatever the clone holds, also when it records a
    commit: the folder may have held uncommitted changes, so an equal version or commit proves nothing. A pin of
    unknown source (unknown_source) is SOURCE UNKNOWN whatever the clone holds, for the same reason. Otherwise two
    commits decide when both are known, else the versions."""
    if not pin or not pin.get("version"):
        return "PIN MISSING"
    if pin.get("local"):
        return "LOCAL BUILD"
    if pin.get("unknown"):
        return "SOURCE UNKNOWN"
    if not clone or not clone.get("version"):
        return "CLONE MISSING"
    if pin.get("sha") and clone.get("sha"):
        return "match" if pin["sha"] == clone["sha"] else "MISMATCH"
    return "match" if pin["version"] == clone["version"] else "MISMATCH"


def preprocessing_packages(repo: Path = REPO) -> list[str]:
    """The packages preproc/scripts/clone_packages.py clones: its PACKAGES list, read, not imported."""
    import ast
    try:
        tree = ast.parse((repo / "preproc" / "scripts" / "clone_packages.py").read_text(encoding="utf-8"))
    except (OSError, SyntaxError):
        return []
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "PACKAGES" for t in node.targets):
            try:
                return [str(x) for x in ast.literal_eval(node.value)]
            except ValueError:
                return []
    return []


DATED_SUFFIX = "__renv.lock"


def dated_lockfiles(run: Path) -> list[dict]:
    """The `<date>__<scriptName>__renv.lock` files MAgPIE's output.R leaves in a run folder (scriptName: the script
    names joined by `--`, `/` written as `-`). output.R writes one only when it runs in an active renv whose project is
    not the run folder, and deletes it when it equals the run's renv.lock. Oldest first, each with the scripts (split at
    `--`), the magpie4 it records (version, commit, local build, folder) and when it was written (dated_time). A file
    that cannot be read, names no magpie4, or records no magpie4 version has `magpie4_unreadable` (why): its magpie4 is an
    unknown one."""
    out = []
    for f in sorted(run.glob("*" + DATED_SUFFIX)):
        stem = f.name[: -len(DATED_SUFFIX)]
        if "__" not in stem:
            continue
        date, scripts = stem.split("__", 1)
        pk, err = read_lock(f)
        rec = pk.get("magpie4", {})
        unreadable = err or (None if rec.get("version") else
                             "it records no magpie4 version" if "magpie4" in pk else "it names no magpie4")
        try:
            mtime = f.stat().st_mtime
        except OSError:
            mtime = None
        t, unc, basis = dated_time(date, mtime)
        out.append({"file": f.name, "date": date, "scripts": scripts.split("--"), "magpie4": rec.get("version"),
                    "magpie4_local": bool(rec.get("local")), "magpie4_sha": rec.get("sha"), "magpie4_url": rec.get("url"),
                    "magpie4_unknown": rec.get("unknown"), "read_error": err, "magpie4_unreadable": unreadable,
                    "time": t, "unc": unc, "basis": basis, "mtime": mtime})
    out.sort(key=lambda x: (x["time"] is None, x["time"] or 0.0, x["file"]))
    return out


AGREE = 10.0               # seconds: output.R names the file by Sys.time() just before it copies the file in place
TZ_MAX = 26 * 3600.0       # the largest difference between two time zones' clocks (UTC-12 to UTC+14)


def dated_time(date: str, mtime: float | None = None) -> tuple[float | None, float, str]:
    """When output.R wrote a dated lockfile: (seconds since the epoch, uncertainty in seconds, basis). The name holds
    the local time of the machine that ran output.R, which this machine can read only in its own time zone; the file's
    modification time is an instant (file.copy sets it when output.R copies the snapshot in, seconds after it formats
    the name), unless the folder was copied without keeping it. So: the file time when the name
    agrees with it (within AGREE: `agree`; a name in the hour a clock is set back stands for two instants, and either
    agrees) or differs from it by whole quarter hours within a day (the name is another time zone's: `zone`);
    otherwise the name read in this machine's time zone, uncertain by up to TZ_MAX (`name`). (None, 0, `unparsed`) when
    the name does not parse."""
    try:
        st = time.strptime(date, "%Y-%m-%dT%H%M%S")
        named = time.mktime(st)
    except (ValueError, OverflowError):
        return None, 0.0, "unparsed"
    if mtime is not None:
        instants = {named}                     # the instants the name stands for here: two in a repeated hour
        for dst in (0, 1):
            try:
                c = time.mktime(time.struct_time((*st[:8], dst)))
            except (ValueError, OverflowError):
                continue
            if time.localtime(c)[:6] == st[:6]:
                instants.add(c)
        if any(abs(mtime - c) <= AGREE for c in instants):
            return mtime, 0.0, "agree"
        d = mtime - named
        if abs(d) <= TZ_MAX + AGREE and min(abs(d) % 900, 900 - abs(d) % 900) <= AGREE:
            return mtime, 0.0, "zone"
    return named, TZ_MAX, "name"


def order(x: dict, t: float) -> int | None:
    """-1 when dated file x was written no later than t (with SLACK), 1 when after it, None when its time's uncertainty
    (dated_time) leaves the order open or it has no time."""
    if x.get("time") is None:
        return None
    u = x.get("unc") or 0.0
    if x["time"] + u <= t + SLACK:
        return -1
    if x["time"] - u > t + SLACK:
        return 1
    return None


def in_window(x: dict, w0: float, w1: float) -> bool | None:
    """Whether dated file x was written inside the run-end output window [w0, w1] (with SLACK); None when its time's
    uncertainty leaves it open."""
    if x.get("time") is None:
        return None
    u = x.get("unc") or 0.0
    lo, hi = x["time"] - u, x["time"] + u
    if w0 - SLACK <= lo and hi <= w1 + SLACK:
        return True
    if hi < w0 - SLACK or lo > w1 + SLACK:
        return False
    return None


# ---- a finished run's own records (--run) ----

RUN_MARKERS = ("full.gms", "config.yml")
# Each report file and every output script that writes it, named as output.R names a script in a dated lockfile
# (`.R` dropped, `/` written `-`). Read in the model's scripts/output (a search for the file names, then each write):
# rds_report.R and extra/rds_report_aggr_region.R write report.mif and report.rds whole (write.report, saveRDS),
# extra/reportMAgPIE2REMIND.R writes report.mif whole, runBlackmagicc.R appends to report.mif (blackmagicc(append =
# TRUE)), rds_report_iso.R writes report_iso.mif and report_iso.rds. Other scripts read these files.
REPORT_WRITERS = {"report.mif": ("rds_report", "extra-rds_report_aggr_region", "extra-reportMAgPIE2REMIND",
                                 "runBlackmagicc"),
                  "report.rds": ("rds_report", "extra-rds_report_aggr_region"),
                  "report_iso.mif": ("rds_report_iso",),
                  "report_iso.rds": ("rds_report_iso",)}
APPENDERS = frozenset({"runBlackmagicc"})   # adds rows to a report it does not write: not the writer of the rest
SLACK = 2.0          # seconds: a file time and a time R recorded are compared with this much play


def script_key(name: str) -> str:
    """An output script as output.R names it in a dated lockfile: `.R` dropped, `/` written `-`."""
    return re.sub(r"\.R$", "", name.strip()).replace("/", "-")


def is_run_folder(run: Path) -> bool:
    return any((run / f).is_file() for f in RUN_MARKERS)


def run_config(run: Path) -> dict:
    """`title`, `results_folder` and the `output` list of a run's config.yml, read as text (top-level keys, as gms
    writes them; a block list at indent 0 or a single value)."""
    out: dict = {"title": None, "results_folder": None, "output": None, "exports_validation": False}
    f = run / "config.yml"
    if not f.is_file():
        return out
    lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
    # files2export$start: the files the start scripts copy into the run folder (scripts/start_functions.R)
    for i, ln in enumerate(lines):
        if ln == "files2export:" and i + 1 < len(lines) and lines[i + 1] == "  start:":
            for nxt in lines[i + 2:]:
                mm = re.match(r"^  - (.*?)\s*$", nxt)
                if not mm:
                    break
                out["exports_validation"] = out["exports_validation"] or mm.group(1).strip("'\"") == "input/validation.mif"
    for i, ln in enumerate(lines):
        m = re.match(r"^(title|results_folder):\s*(.*?)\s*$", ln)
        if m:
            out[m.group(1)] = m.group(2).strip("'\"") or None
            continue
        m = re.match(r"^output:\s*(.*?)\s*$", ln)
        if m:
            items = [m.group(1).strip("'\"")] if m.group(1) else []
            for nxt in lines[i + 1:] if not m.group(1) else []:
                mm = re.match(r"^-\s+(.*?)\s*$", nxt)
                if not mm:
                    break
                items.append(mm.group(1).strip("'\""))
            out["output"] = items
    return out


def run_model(run: Path) -> tuple[str | None, str]:
    """The run's root model file, a path from the model root: `model:` in its config.yml (cfg$model, the file
    gms::singleGAMSfile expands into full.gms; scripts/start_functions.R). (None, why) when there is no such line."""
    f = run / "config.yml"
    if not f.is_file():
        return None, "the run folder has no config.yml"
    for ln in f.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"^model:\s*(.*?)\s*$", ln)
        if m:
            v = m.group(1).strip("'\"")
            while v.startswith("./"):
                v = v[2:]
            if v.lower().endswith(".gms") and not v.startswith(("/", "../")):
                return v, ""
            return None, f"its config.yml names no model file a path from the model root reaches (model: {m.group(1)})"
    return None, "its config.yml has no model: line"


def info_data_sets(info: Path) -> list[dict] | None:
    """The `Used data set:` entries of an info.txt, each with the md5 sum on the lines after it (None when absent or
    NA). None when the file is missing."""
    if not info.is_file():
        return None
    sets: list[dict] = []
    cur = None
    for ln in info.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"^Used data set:\s*(.*?)\s*$", ln)
        if m:
            cur = {"name": m.group(1), "md5": None}
            sets.append(cur)
            continue
        m = re.match(r"^md5sum:\s*(\S*)", ln)
        if m and cur is not None:
            cur["md5"] = m.group(1).lower() if re.fullmatch(r"[0-9a-fA-F]{32}", m.group(1)) else None
            cur = None
    return sets


def md5_twice(sets: list[dict]) -> list[str]:
    """The names an info.txt records more than once with different md5 sums (an NA sum not counted)."""
    seen: dict[str, set] = {}
    for x in sets:
        if x["md5"]:
            seen.setdefault(x["name"], set()).add(x["md5"])
    return [n for n, v in seen.items() if len(v) > 1]


def compare_data(run_sets: list[dict] | None, here_sets: list[dict] | None) -> dict:
    """The run's data sets against the checkout's: same (the same names and equal md5 sums, every one recorded on
    both sides), names (the same names, and no md5 sum differs, but some is not recorded (NA) on one side: contents not
    compared), differ (also when one side records a name twice with different md5 sums: md5_twice), or unknown (a file
    missing or naming none; the run's sets are kept when its info.txt was read)."""
    if not run_sets or not here_sets:
        return {"state": "unknown", "run_missing": run_sets is None, "here_missing": here_sets is None,
                "run_sets": list(dict.fromkeys(s["name"] for s in run_sets or []))}
    rn = {s["name"]: s["md5"] for s in run_sets}
    hn = {s["name"]: s["md5"] for s in here_sets}
    twice = sorted(set(md5_twice(run_sets)) | set(md5_twice(here_sets)))
    both = sorted(set(rn) & set(hn))
    out = {"run_only": sorted(set(rn) - set(hn)), "here_only": sorted(set(hn) - set(rn)), "md5_twice": twice,
           "md5_differ": [n for n in both if rn[n] and hn[n] and rn[n] != hn[n] and n not in twice],
           "md5_unchecked": [n for n in both if not (rn[n] and hn[n]) and n not in twice],
           "run_without_md5": sorted(n for n, v in rn.items() if not v),
           "run_sets": list(dict.fromkeys(s["name"] for s in run_sets))}
    out["state"] = ("differ" if out["run_only"] or out["here_only"] or out["md5_differ"] or twice else
                    "names" if out["md5_unchecked"] else "same")
    return out


ORIGIN = re.compile(rb"\(madrat ([^\s|()]+)[ \t]*\|[ \t]*([A-Za-z][A-Za-z0-9.]*) ([^\s()]+)\)[ \t\r]*$")
FILE_ARG = re.compile(rb'\bfile\s*=\s*')


def file_arg(line: bytes) -> str | None:
    """The `file =` argument of an origin header's calcOutput call: the string, or the expression as written when it is
    not a literal (`paste0("f_", ctype, ".mz")`); None without one."""
    m = FILE_ARG.search(line)
    if not m:
        return None
    rest = line[m.end():].decode("utf-8", "replace")
    if rest.startswith('"'):
        e = rest.find('"', 1)
        return rest[1:e] if e > 0 else None
    depth, quote = 0, False
    for i, ch in enumerate(rest):
        if ch == '"':
            quote = not quote
        elif quote:
            continue
        elif ch == "(":
            depth += 1
        elif ch == ")":
            if depth == 0:
                return rest[:i].strip() or None
            depth -= 1
            if depth == 0:
                return rest[:i + 1].strip()
        elif ch == "," and depth == 0:
            return rest[:i].strip() or None
    return None


def origin_headers(full: Path) -> dict | None:
    """The madrat `origin:` headers GAMS kept in a run's full.gms (one per included input file madrat wrote): the
    madrat versions and, per package, the versions with their counts and file names. Other origin lines (hand-made
    files, the model's own scripts) are counted apart. None without full.gms."""
    if not full.is_file():
        return None
    md: dict[str, int] = {}
    pk: dict[str, dict[str, int]] = {}
    files: dict[str, dict[str, list]] = {}
    other = 0
    with open(full, "rb") as fh:
        try:
            mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
        except ValueError:                       # an empty file cannot be mapped
            return {"n": 0, "madrat": md, "packages": pk, "files": files, "other": 0}
        with mm:
            pos = 0
            while True:
                i = mm.find(b"origin:", pos)
                if i < 0:
                    break
                s = mm.rfind(b"\n", 0, i) + 1
                e = mm.find(b"\n", i)
                e = len(mm) if e < 0 else e
                pos = e
                line = mm[s:e]
                if not line.lstrip().startswith(b"*"):
                    continue
                m = ORIGIN.search(line)
                if not m:
                    other += 1
                    continue
                mv, p, v = (x.decode("utf-8", "replace") for x in m.groups())
                md[mv] = md.get(mv, 0) + 1
                pk.setdefault(p, {})
                pk[p][v] = pk[p].get(v, 0) + 1
                files.setdefault(p, {}).setdefault(v, []).append(file_arg(line))
    return {"n": sum(md.values()), "madrat": md, "packages": pk, "files": files, "other": other}


def run_versions(origin: dict | None, package: str) -> dict[str, int]:
    """The versions of `package` the run's origin headers name, with counts. madrat made every such file, so its
    versions are the madrat field of all headers."""
    if not origin:
        return {}
    return dict(origin["madrat"]) if package == "madrat" else dict(origin["packages"].get(package, {}))


def report_files(run: Path) -> tuple[list[dict], float | None]:
    """The report files in a run folder (name, the scripts that write it (REPORT_WRITERS), modification time) and
    validation.mif's time."""
    reps = [{"file": n, "writers": list(w), "mtime": (run / n).stat().st_mtime} for n, w in REPORT_WRITERS.items()
            if (run / n).is_file()]
    val = run / "validation.mif"
    return reps, (val.stat().st_mtime if val.is_file() else None)


RSTATS = r"""
f <- commandArgs(TRUE)[1]
one <- function(k, v) cat(k, "\t", gsub("[\t\r\n]", " ", paste(v, collapse = " ")), "\n", sep = "")
e <- new.env()
ok <- tryCatch({ load(f, envir = e); TRUE }, error = function(err) { one("error", conditionMessage(err)); FALSE })
if (ok) {
  s <- e$stats
  if (!is.list(s)) {
    one("error", "no list named stats in the file")
  } else {
    if (is.character(s$revision) && !inherits(s$revision, "try-error")) one("revision", s$revision[1])
    for (k in c("revision_date", "timeGAMSStart", "timeGAMSEnd", "timeOutputStart", "timeOutputEnd"))
      if (inherits(s[[k]], "POSIXt")) one(k, sprintf("%.3f", as.numeric(s[[k]])))
    if (is.character(s$status) && !inherits(s$status, "try-error")) for (x in s$status) one("status", x)
    si <- s$setup_info$sessionInfo
    d <- si$otherPkgs$magpie4
    if (is.null(d)) d <- si$loadedOnly$magpie4
    if (!is.null(d$Version)) {
      one("magpie4", d$Version)
      for (k in c("RemoteType", "RemoteSha", "RemoteUrl", "Source", "Repository")) if (!is.null(d[[k]])) one(paste0("magpie4.", k), d[[k]])
    }
  }
}
"""


def read_runstatistics(run: Path, path_env: str | None = None, timeout: int = 60) -> dict:
    """What runstatistics.rda records (the R list `stats`): the model commit and the tree's `git status` at run start,
    the output window and the magpie4 of the run's R session (its DESCRIPTION's Version, Remote and Repository fields,
    as `magpie4_rec`: a local build is marked, one of unknown source too). Read by `Rscript --vanilla` started in a temporary
    folder, never in the run folder or the model root, whose .Rprofile activates renv. {"error": ...} when the file,
    R or the read fails; times are seconds since the epoch."""
    rda = run / "runstatistics.rda"
    if not rda.is_file():
        return {"error": "no runstatistics.rda in the run folder"}
    rscript = shutil.which("Rscript", path=path_env if path_env is not None else os.environ.get("PATH"))
    if not rscript:
        return {"error": "R is not available here (no Rscript on PATH), so runstatistics.rda was not read"}
    try:
        with tempfile.TemporaryDirectory() as td:
            env = {**os.environ, "R_PROFILE_USER": "", "R_ENVIRON_USER": ""}
            if path_env is not None:
                env["PATH"] = path_env
            p = subprocess.run([rscript, "--vanilla", "-e", RSTATS, str(rda.resolve())], cwd=td, capture_output=True,
                               text=True, timeout=timeout, env=env)
    except (OSError, subprocess.TimeoutExpired) as err:
        return {"error": f"R could not read runstatistics.rda ({type(err).__name__})"}
    out: dict = {"status": []}
    for ln in p.stdout.splitlines():
        k, _, v = ln.partition("\t")
        if k == "status":
            out["status"].append(v)
        elif k in ("revision", "magpie4", "error"):
            out[k] = v.strip()
        elif k.startswith("magpie4.") and k[8:] in DESC_FIELDS:
            out.setdefault("magpie4_fields", {})[k[8:]] = v.strip()
        elif k in ("revision_date", "timeGAMSStart", "timeGAMSEnd", "timeOutputStart", "timeOutputEnd"):
            try:
                out[k] = float(v)
            except ValueError:
                pass
    if p.returncode != 0 and "error" not in out:
        out["error"] = f"R could not read runstatistics.rda (exit {p.returncode})"
    if out.get("revision") and not re.fullmatch(r"[0-9a-f]{40}", out["revision"]):
        out.pop("revision")
    if out.get("magpie4"):
        out["magpie4_rec"] = pkg_record({**out.pop("magpie4_fields", {}), "Version": out["magpie4"]}, lockfile=False)
    return out


def status_sections(lines: list[str]) -> tuple[list[tuple[str, str]], list[str] | None, list[str]] | None:
    """What `git status` lists, from its long output in English: the tracked files it names, each as (path, what: ""
    for a modified file, else git's word), once each; the untracked ones, or None where git says that it does not list
    them; and the lines about a file that are in no form known here. None when the lines hold neither such a section nor
    `nothing to commit` (another language, another format)."""
    words, untracked, odd, section, known, unlisted = {}, [], [], None, False, False
    for ln in lines:
        s = ln.strip()
        if ln[:1] not in (" ", "\t"):
            hidden = s.startswith("Untracked files not listed") or (s.startswith("nothing to commit")
                                                                    and "to show untracked files" in s)
            unlisted = unlisted or hidden
            section = (None if hidden else "untracked" if s.startswith("Untracked files") else
                       "changes" if s.startswith(("Changes to be committed", "Changes not staged", "Unmerged paths"))
                       else None)
            known = known or section is not None or s.startswith("nothing to commit")
            continue
        if not s or (s.startswith("(") and ln[:1] != "\t"):   # git's advice, not a file "(old).gms"
            continue
        if section is None:
            if ln[:1] == "\t":                         # git sets a file's line off with a tab (a rebase's list has spaces)
                odd.append(s)
            continue
        if section == "untracked":
            untracked.append(s)
            continue
        m = re.match(r"^(modified|new file|deleted|renamed|copied|typechange|both modified|both added|both deleted|"
                     r"added by us|added by them|deleted by us|deleted by them):\s+(.+)$", s)
        if not m:
            odd.append(s)
            continue
        what, path = m.groups()
        if what in ("renamed", "copied"):
            old, _, path = path.rpartition(" -> ")
            what = f"{what} from {old}"
        words[path] = words.get(path) or ("" if what == "modified" else what)   # staged, then changed again: listed twice
    for path in untracked:
        if words.get(path) == "deleted":
            words[path] = "deleted in git's index only: the file is there, untracked"
    tracked = list(words.items())
    return (tracked, None if unlisted else [p for p in dict.fromkeys(untracked) if p not in words], odd) if known else None


def status_changes(lines: list[str]) -> list[str] | None:
    """Every path status_sections gives (tracked, then untracked, as git lists them), or None."""
    got = status_sections(lines)
    return None if got is None else [p for p, _ in got[0]] + (got[1] or [])


# What the start scripts (scripts/start_functions.R, start_run) rewrite in the tree before they record `git status`
# into runstatistics.rda: main.gms and every realization's input.gms from the run's configuration
# (lucode2::manipulateConfig); sections they regenerate from the tree itself (gms::update_fulldataOutput: the output
# parameters in core/declarations.gms, core/calculations.gms and each realization's declarations.gms and
# postsolve.gms; gms::update_modules_embedding: modules/include.gms, each module.gms and realization.gms, and
# core/sets.gms); and, when they download data, the sets they write from the data (gms::writeSets: core/sets.gms and
# the module sets.gms files start_functions.R names).
CONFIG_REWRITE = re.compile(r"^(main\.gms|modules/[^/]+/[^/]+/input\.gms)$")
SECTION_REWRITE = re.compile(r"^(core/(sets|declarations|calculations)\.gms|modules/include\.gms|modules/[^/]+/module\.gms|"
                             r"modules/[^/]+/[^/]+/(declarations|postsolve|realization)\.gms)$")
WRITESETS = re.compile(r'writeSets\s*\([^()]*?,\s*"([^"]+\.gms)"\s*\)')


def writesets_targets(root: Path, rev: str | None) -> tuple[list[str], str]:
    """The files the start scripts write sets into (gms::writeSets in scripts/start_functions.R), read at the run's
    commit when this repository holds it, else in the checkout's working tree; and which of the two was read. The path
    is the model root's (`<commit>:./`), also when the model root sits inside a larger repository."""
    src = git_out(root, "show", f"{rev}:./scripts/start_functions.R") if rev else None   # ./: from the model root
    where = "at the run's commit"
    if src is None:
        f = root / "scripts" / "start_functions.R"
        src = f.read_text(encoding="utf-8", errors="replace") if f.is_file() else ""
        where = "in this checkout" if f.is_file() else "nowhere (no scripts/start_functions.R)"
    return sorted(set(WRITESETS.findall(src))), where


def covered(path: str, paths: set[str]) -> bool:
    """Whether `path` is in `paths`, an entry ending in `/` (an untracked folder, as git status lists it) covering the
    files under it."""
    return path in paths or any(q.endswith("/") and path.startswith(q) for q in paths)


def gams_record(root: Path, stats: dict) -> dict:
    """The run's model commit against this checkout's repository: whether it holds the commit, whether HEAD descends
    from it, the difference in modules/, core/ and main.gms between that commit and the working tree (`diff`, git's
    shortstat: uncommitted changes to tracked files included; `uncommitted`, the number of tracked files changed;
    `untracked`, the untracked files, which git diff does not count), and the files the run's tree had changed at its
    start (stats$status), sorted: config
    (main.gms and input.gms, rewritten from the configuration at every start), sections (files in which the start
    scripts regenerate sections) and other; `start_elsewhere` lists the files it had changed outside modules/, core/
    and main.gms (scripts/, renv/, ...), in git's order, with no claim about why; `start_modified` and `start_untracked`
    are the whole lists, tracked and untracked files, in git's order (start_lists prints them; `start_untracked` is None
    where git status left untracked files out), and `start_odd` the lines not understood. `tree` is "run" (the working tree's
    modules/ and core/ are the run's code, main.gms and input.gms apart), "not" (they differ in a file named in
    tree_only or run_only), "maybe" (the files they differ in are exactly those the run had changed at its start,
    whose content then is not recorded) or "unknown" (with `tree_why`). The tree's changed and untracked files count
    in that comparison. Every path is the model root's, as stats$status gives them (git diff --relative), also inside
    a larger repository."""
    rec: dict = {"commit": stats.get("revision"), "reason": stats.get("error"), "tree": "unknown"}
    listed = status_changes(stats.get("status") or [])
    rec["changed_at_start"] = None
    if listed is not None:
        tracked, rec["start_untracked"], rec["start_odd"] = status_sections(stats["status"])
        rec["start_modified"] = [f"{path} ({what})" if what else path for path, what in tracked]
        changed = [p for p in listed if p.startswith(("modules/", "core/")) or p == "main.gms"]
        targets, where = writesets_targets(root, rec["commit"])
        config = [p for p in changed if CONFIG_REWRITE.match(p)]
        sections = [p for p in changed if p not in config and (SECTION_REWRITE.match(p) or p in targets)]
        rec.update(changed_at_start=changed, start_config=config, start_sections=sections,
                   start_other=[p for p in changed if p not in config and p not in sections],
                   start_elsewhere=[p for p in listed if p not in changed],   # scripts/, renv/, ...: listed, not sorted
                   writesets=targets, writesets_where=where)
    rev = rec["commit"]
    if not rev:
        rec["state"] = "unknown"
        rec["reason"] = rec["reason"] or "runstatistics.rda records no model commit (stats$revision)"
        return rec
    head = git_out(root, "rev-parse", "HEAD")
    rec["head"] = head
    if head is None:
        rec["state"] = "no git"
        return rec
    shallow = git_out(root, "rev-parse", "--is-shallow-repository") == "true"
    if git_out(root, "cat-file", "-e", f"{rev}^{{commit}}") is None:
        rec["state"] = "absent shallow" if shallow else "absent"
        rec["tree_why"] = "this repository does not hold the run's commit"
        return rec
    rec["state"] = "head" if rev == head else "ancestor" if git_out(root, "merge-base", "--is-ancestor", rev, "HEAD") \
        is not None else "shallow" if shallow else "diverged"   # a shallow history cannot show descent
    if rec["state"] == "diverged":
        rec["merge_base"] = git_out(root, "merge-base", rev, "HEAD")
    paths = ("--", "modules", "core", "main.gms")
    with tempfile.TemporaryDirectory() as td:           # git diff writes the index it refreshes: give it a copy
        idx = git_out(root, "rev-parse", "--git-path", "index")
        src = Path(idx) if idx and Path(idx).is_absolute() else root / (idx or ".git/index")
        copy = Path(td) / "index"
        if src.is_file():
            shutil.copy2(src, copy)
        # --no-renames: both paths of a renamed file count, and rename detection, which reads old file contents (absent
        # in a partial clone), cannot fail the name list
        rec["diff"] = git_out(root, "diff", "--no-renames", "--relative", "--shortstat", rev, *paths, index=copy)
        names = git_out(root, "diff", "--no-renames", "--relative", "--name-only", rev, *paths, index=copy)
        added = git_out(root, "diff", "--no-renames", "--relative", "--name-only", "--diff-filter=A", rev, *paths,
                        index=copy)                    # files the run's commit does not have
    untracked = git_out(root, "ls-files", "--others", "--exclude-standard", "--", "modules", "core")
    porcelain = git_out(root, "status", "--porcelain", "--untracked-files=no", *paths)   # tracked files only
    rec["diff_files"] = None if names is None else [x for x in names.splitlines() if x]
    rec["untracked"] = None if untracked is None else [x for x in untracked.splitlines() if x]
    rec["added"] = None if added is None else [x for x in added.splitlines() if x]
    rec["uncommitted"] = None if porcelain is None else len([x for x in porcelain.splitlines() if x])
    if rec["changed_at_start"] is None:
        rec["tree_why"] = "the run's tree at its start is not known"
    elif rec["diff_files"] is None or rec["untracked"] is None:   # the shortstat alone can fail (a partial clone)
        rec["tree_why"] = "git could not compare the working tree with the run's commit"
    else:
        here = {p for p in rec["diff_files"] + rec["untracked"] if not CONFIG_REWRITE.match(p)}
        then = set(rec["start_sections"] + rec["start_other"])
        rec["tree_only"] = sorted(p for p in here if not covered(p, then))
        rec["run_only"] = sorted(q for q in then if not (q in here or (q.endswith("/") and any(p.startswith(q) for p in here))))
        rec["tree"] = ("run" if not here and not then else "not" if rec["tree_only"] or rec["run_only"] else "maybe")
        why = ("some lines of the git status of the run's start are not understood" if rec["start_odd"] else
               "the git status of the run's start left untracked files out" if rec["start_untracked"] is None
               and rec["tree"] != "not" else "")
        if why:
            rec["tree"], rec["tree_why"] = "unknown", why
    return rec


def clone_fallbacks(repo: Path = REPO) -> dict[str, dict]:
    """The bootstrap fallbacks preproc/scripts/clone_packages.py recorded (preproc/project/clone_state.json): a pinned
    commit it could not check out, and what it checked out instead, by package."""
    try:
        data = json.loads((repo / "preproc" / "project" / "clone_state.json").read_text(encoding="utf-8"))
        return {fb["pkg"]: fb for fb in data.get("bootstrap_fallbacks", []) if isinstance(fb, dict) and fb.get("pkg")}
    except (OSError, ValueError, AttributeError, TypeError):
        return {}


def submit_in_process(run: Path) -> bool | None:
    """Whether the run folder's submit.R (the copy the run used) runs output.R in its own R session: it sources output.R
    with submit "direct", so the run-end output scripts run in the session whose magpie4 runstatistics.rda records.
    None without submit.R."""
    f = run / "submit.R"
    if not f.is_file():
        return None
    t = f.read_text(encoding="utf-8", errors="replace")
    return bool(re.search(r'sys\.source\(\s*"output\.R"', t) and re.search(r'submit\s*<-\s*"direct"', t))


def run_records(root: Path, run: Path, path_env: str | None = None) -> dict:
    """Everything --run reads from a run folder besides its renv.lock."""
    stats = read_runstatistics(run, path_env)
    reps, val = report_files(run)
    return {"config": run_config(run), "stats": stats, "gams": gams_record(root, stats),
            "submit_in_process": submit_in_process(run),
            "data": compare_data(info_data_sets(run / "info.txt"), info_data_sets(root / "input" / "info.txt")),
            "origin": origin_headers(run / "full.gms"), "reports": reps, "validation_mtime": val}


def versions_text(vers: dict[str, int]) -> str:
    """`1.2.0` for one version, `1.2.0 (5), 1.1.0 (2)` for several, most files first."""
    if len(vers) == 1:
        return next(iter(vers))
    return ", ".join(f"{v} ({n})" for v, n in sorted(vers.items(), key=lambda x: (-x[1], x[0])))


def run_judgement(name: str, base: str, pin: dict, cl: dict, records: dict, run: Path) -> tuple[str, dict]:
    """A preprocessing row for a run: its verdict and pin fields. The run's origin headers decide which version made
    its data; when its data sets are the checkout's, input/renv.lock (which came with them) still judges the commit."""
    vers = run_versions(records.get("origin"), name)
    same = records["data"]["state"] == "same"
    src = f"origin headers in {run.name}/full.gms"
    if vers:
        fields = {"pin_source": src, "pin_version": versions_text(vers), "pin_sha": None, "run_versions": vers}
        if not cl.get("version"):
            return "CLONE MISSING", fields
        if cl["version"] not in vers:
            return "NOT THE RUN'S", fields
        if len(vers) > 1:
            return "PARTLY", fields
        if same and base != "PIN MISSING":      # same version; the input lockfile can still tell the commit
            return base, {"run_versions": vers}
        return "match", fields
    if same:
        return base, {}
    where = (f"no origin header in {run.name}/full.gms" if records.get("origin") is not None else
             f"no full.gms in {run.name}")
    return "UNKNOWN", {"pin_source": where, "pin_version": None, "pin_sha": None}


def status(root: Path, clone_dirs: list[Path], run: Path | None, expected: tuple[str, ...] | list[str] = (),
           records: dict | None = None, path_env: str | None = None, repo: Path | None = None) -> dict:
    """One row per clone found, per reporting package, and per `expected` package (a package that should have a clone
    and has none is a row too: CLONE MISSING). With a run folder, its own records (run_records, or `records`) judge the
    preprocessing rows, and the result carries them. A lockfile that cannot be read is named in `lock_errors`, and its
    packages have no pin."""
    prep_lock = root / "input" / "renv.lock"
    prep, prep_err = read_lock(prep_lock)
    lock_errors = {"input/renv.lock": prep_err} if prep_err else {}
    rep_err = None
    if run:
        rep, rep_err = read_lock(run / "renv.lock")
        rep_src = f"run lockfile ({run.name}/renv.lock)"
        if rep_err:
            lock_errors[f"{run.name}/renv.lock"] = rep_err
        records = records if records is not None else run_records(root, run, path_env)
    else:
        rep_src, rep = "active renv library of the checkout", {n: library_package(root, n) for n in REPORTING}
    fallbacks = clone_fallbacks(repo or REPO)
    clones: dict[str, Path] = {}
    for cd in clone_dirs:
        if cd.is_dir():
            for p in sorted(cd.iterdir()):
                if p.is_dir() and (p / "DESCRIPTION").is_file() and p.name not in clones:
                    clones[p.name] = p
    rows = []
    # the clone script skips a package the lockfile does not pin with a commit, so only those are expected
    expected = [e for e in expected if prep.get(e, {}).get("sha")]
    named = set()                   # with a run: every package its origin headers name is a row, clone or not
    if run and records.get("origin") and records["origin"].get("n"):
        named = set(records["origin"]["packages"]) | {"madrat"}
    for name in sorted(set(clones) | set(REPORTING) | set(expected) | named):
        axis = "magpie4" if name in REPORTING else "preprocessing"
        pin = (rep if axis == "magpie4" else prep).get(name, {})
        cl = clone_state(clones[name]) if name in clones else {}
        row = {"package": name, "axis": axis, "pin_source": rep_src if axis == "magpie4" else "input/renv.lock",
               "pin_version": pin.get("version"), "pin_sha": (pin.get("sha") or "")[:9] or None,
               "clone_version": cl.get("version"), "clone_sha": (cl.get("sha") or "")[:9] or None,
               "verdict": verdict(pin, cl)}
        if pin.get("local"):
            row["pin_local"] = True
            row["pin_local_url"] = pin.get("url") or None
            row["pin_local_sha"] = (pin.get("sha") or "")[:9] or None
        if pin.get("unknown"):
            row["pin_unknown"] = pin["unknown"]
        fb = fallbacks.get(name) if axis == "preprocessing" else None
        if (row["verdict"] == "MISMATCH" and fb and pin.get("sha") and cl.get("sha")
                and str(fb.get("requested_sha", "")).startswith(pin["sha"][:9])
                and str(fb.get("actual_sha", "")) == cl["sha"]):
            row["fallback"] = fb.get("reason") or "recorded"
        if run and axis == "preprocessing":
            row["verdict"], fields = run_judgement(name, row["verdict"], pin, cl, records, run)
            if "pin_source" in fields:          # the run's records replace input/renv.lock's pin: none of it stays
                for k in ("pin_local", "pin_local_url", "pin_local_sha", "pin_unknown", "fallback"):
                    row.pop(k, None)
            row.update(fields)
        if name in REPORT_DEPS and axis == "preprocessing":
            # magpie4 calls it for its reports with the renv library's (the run's renv.lock's) version: a match of
            # input/renv.lock's pin is not shown to be what magpie4 runs unless that is the clone too; until it is, the
            # row is not counted (it is listed, and says why)
            row["m4_use"] = report_dep_use(root, name, cl, run, rep if run else {}, rep_err)
            if row["verdict"] == "match" and not row["m4_use"]["same"]:
                row["not_counted"] = True
        rows.append(row)
    st = {"context": "run folder" if run else "checkout", "preprocessing_lock_present": prep_lock.is_file(),
          "lock_errors": lock_errors, "rows": rows, "n": len([r for r in rows if not r.get("not_counted")]),
          "not_counted": [r["package"] for r in rows if r.get("not_counted")],
          "dated_lockfiles": dated_lockfiles(run) if run else []}
    if run:
        st["run"] = records
        st["run"]["name"] = run.name
        st["run"]["renv_lock_present"] = (run / "renv.lock").is_file()
        pin4 = rep.get("magpie4", {})
        st["run"]["pin4"] = pin4
        st["run"]["writers"] = report_writers(st, pin4)
        st["run"]["session_line"] = run_end_session(st, pin4)
        m4row = next(r for r in rows if r["package"] == "magpie4")
        named4 = writer_candidates(st["run"]["writers"] + [x for x in [st["run"]["session_line"]] if x])
        m4row["report_writers"] = named4
        other = [c for c in named4 if not same_package(c, pin4)]
        if other and m4row["verdict"] != "PIN MISSING":
            m4row["verdict"] = "OTHER WRITER"
            m4row["other_writers"] = other
    else:
        m4row = next((r for r in rows if r["package"] == "magpie4"), None)
        if m4row and m4row["verdict"] == "PIN MISSING" and not (root / "renv" / "library").is_dir():
            # no installed magpie4 to judge the clone against: the row and the legend say so, and whether the clone is
            # the lockfile's magpie4, so that an agent can cite it as that version (the status lines say the same)
            st["m4_lock_note"], cite = no_library_judgement(root, clone_state(clones["magpie4"]) if "magpie4" in clones else {})
            m4row["no_library"] = True
            if cite:
                m4row["lock_pin"] = st["m4_lock_pin"] = cite
    st["n_not_matching"] = len([r for r in rows if r["verdict"] != "match"])
    return st


def report_dep_use(root: Path, name: str, cl: dict, run: Path | None, run_lock: dict, run_err: str | None) -> dict:
    """For a REPORT_DEPS package: the version magpie4 calls when it writes a report, beside the clone (which follows
    input/renv.lock): the checkout's renv library's (as for magpie4), or, with a run, the run's renv.lock's. `same`: the
    clone is shown to be it (verdict match: same commit when both are known, else same version; a local build or one of
    unknown source never is); `text` says what was found, for the row and the status line."""
    if run:
        src = f"{run.name}/renv.lock"
        rec = run_lock.get(name, {})
        why = (f"{src} cannot be read ({run_err})" if run_err else f"there is no {src}"
               if not (run / "renv.lock").is_file() else f"{src} names no {name}")
    else:
        src = "the renv library"
        has_lib = (root / "renv" / "library").is_dir()
        rec = library_package(root, name) if has_lib else {}
        why = f"the renv library holds no {name}" if has_lib else "the model root has no renv library to compare against"
    if not rec.get("version"):
        return {"source": src, "same": False, "text": why}
    same = verdict(rec, cl) == "match"
    rel = (", the clone's" if same else ", which no clone can be shown to be" if rec.get("local") or rec.get("unknown")
           else ", not the clone's")
    return {"source": src, "same": same, "version": rec["version"], "text": f"{src} has {name} {m4_text(rec)}{rel}"}


def checkout_lock_magpie4(root: Path) -> tuple[str, dict] | None:
    """The magpie4 entry of the lockfile gen/sync_magpie4_clone.py follows without --renv-lock: input/renv.lock, else
    renv.lock (as a path from the model root, and the entry, {} when it names none); None when neither exists."""
    for rel in ("input/renv.lock", "renv.lock"):
        if (root / rel).is_file():
            try:
                return rel, lock_packages(root / rel).get("magpie4") or {}
            except (OSError, ValueError, AttributeError):
                return rel, {}
    return None


def same_commit(a: str | None, b: str | None) -> bool:
    return bool(a and b and len(a) >= 7 and len(b) >= 7 and (a.startswith(b) or b.startswith(a)))


def same_package(a: dict, b: dict) -> bool:
    """Whether two records (pkg_record) are shown to be the same build: of one kind (both local builds from the same
    folder, both of unknown source, or neither), and the same commit when either records one (a commit recorded on one
    side only is not shown to be the other's: two installs whose records differ so are two builds, which can share a
    version, as a GitHub branch keeps its release's); else the same version. The commits decide before the versions."""
    if bool(a.get("local")) != bool(b.get("local")) or bool(a.get("unknown")) != bool(b.get("unknown")):
        return False
    if a.get("local") and (a.get("url") or None) != (b.get("url") or None):
        return False
    if a.get("sha") or b.get("sha"):
        return same_commit(a.get("sha"), b.get("sha"))
    return bool(a.get("version")) and a.get("version") == b.get("version")


def no_library_note(root: Path, clone: dict) -> str:
    """For a checkout without a renv library (nothing to judge the magpie4 clone against): whether the clone is the
    magpie4 of the lockfile the clone script follows."""
    return no_library_judgement(root, clone)[0]


def no_library_judgement(root: Path, clone: dict) -> tuple[str, str]:
    """no_library_note's text, and, when the clone is that lockfile's magpie4, what to cite it as ("input/renv.lock's
    pin (2.76.4, commit 43970cd40)"); "" otherwise."""
    found = checkout_lock_magpie4(root)
    if not found:
        return "and no lockfile (input/renv.lock or renv.lock) names a magpie4 either", ""
    rel, rec = found
    if not rec.get("version"):
        return f"and {rel} names no magpie4 either", ""
    if rec.get("local"):
        return f"{rel}'s magpie4 {rec['version']} is a local build, which no clone can be shown to be", ""
    if rec.get("unknown"):
        return (f"{rel}'s magpie4 {rec['version']} is of unknown source ({rec['unknown']}), which no clone can be shown"
                " to be", "")
    if rec.get("sha"):
        same = same_commit(rec["sha"], clone.get("sha"))
        what = f"{rec['version']}, commit {rec['sha'][:9]}"
    else:
        same = bool(clone.get("version")) and rec["version"] == clone.get("version")
        what = f"{rec['version']}, by version: it names no commit"
    return f"the clone {'equals' if same else 'is not'} {rel}'s magpie4 ({what})", f"{rel}'s pin ({what})" if same else ""


def dated_rec(x: dict) -> dict:
    """The magpie4 a dated lockfile records, as a record (pkg_record's keys). For a file that cannot be read or names no
    magpie4 (magpie4_unreadable), a record of an unknown magpie4 (`unreadable`: the file and why; `unknown` too), which
    same_package never shows to be any other: as a writer, it is OTHER WRITER, never renv.lock's."""
    rec = {"version": x.get("magpie4"), "sha": x.get("magpie4_sha"), "local": bool(x.get("magpie4_local")),
           "url": x.get("magpie4_url")}
    if x.get("magpie4_unknown"):
        rec["unknown"] = x["magpie4_unknown"]
    if x.get("magpie4_unreadable"):
        rec["unreadable"] = f"{x['file']}: {x['magpie4_unreadable']}"
        rec["unknown"] = rec["unreadable"]
    return rec


def report_writers(st: dict, lock_m4: dict) -> list[dict]:
    """Which magpie4 wrote each report in the run folder, judged by the report's modification time T and the dated
    lockfiles that list a script writing it (REPORT_WRITERS; an appender is not the writer of the rest):
    - T inside the run-end output window (runstatistics.rda) and a writer listed in config.yml's output: the run-end
      step wrote it, in the run's own R session when submit.R sources output.R (its magpie4: stats$setup_info's
      sessionInfo, Remote fields included); else "inside, not listed" (unknown). T before the window: unknown.
    - T after the window, or no window: the newest dated lockfile that lists a writer and is dated no later than T (and
      after the window) names the candidate; appenders dated between it and T are named.
    - No window and no such dated file: if the run-end step wrote it, the run's R session did; its magpie4 (when
      runstatistics.rda records it, as it does when the output step was stopped before submit.R saved the window) is
      the candidate, with renv.lock's when the step is not shown to run in that session; else renv.lock's alone.
    - A dated file that lists a writer and is dated after T (an output run that started after the report's last change
      ran a script that writes it), or whose time leaves the order open (dated_time): the writer is unknown, and every
      magpie4 the line names is a candidate.
    Each entry: when, magpie4 (the one writer named: a dated file's candidate, or the in-process session's at the run
    end; else None), rec and source of the newest writer before T, dated, appended, later, unsure, and candidates (every
    magpie4 the line names, with its source and the lockfile that records it, for the row's verdict)."""
    rec = st["run"]
    stats, cfg = rec["stats"], rec["config"]
    w0, w1 = stats.get("timeOutputStart"), stats.get("timeOutputEnd")
    listed = None if cfg.get("output") is None else [script_key(x) for x in cfg["output"]]
    session = stats.get("magpie4_rec")
    out = []
    for r in rec["reports"]:
        T, scripts = r["mtime"], r["writers"]
        whole = {x for x in scripts if x not in APPENDERS}
        rel = [x for x in st["dated_lockfiles"] if set(x["scripts"]) & set(scripts)]
        rel_whole = [x for x in rel if set(x["scripts"]) & whole]
        before = [x for x in rel_whole if order(x, T) == -1]
        d = {"file": r["file"], "writers": scripts, "mtime": T, "when": None, "magpie4": None, "rec": None,
             "source": None, "dated": None, "appended": [],
             "later": [x for x in rel_whole if order(x, T) == 1], "unsure": [x for x in rel if order(x, T) is None]}
        if w0 is not None and w1 is not None:
            inside = w0 - SLACK <= T <= w1 + SLACK
            if inside and listed is not None and not whole & set(listed):
                d["when"] = "inside, not listed"
            elif inside:
                d["when"] = "run end"
                own = [x for x in before if in_window(x, w0, w1)]
                d["dated"] = own[-1] if own else None
                if session:
                    d["rec"], d["source"] = session, "session"
                elif lock_m4.get("version"):
                    d["rec"], d["source"] = lock_m4, "renv.lock"
            elif T < w0 - SLACK:
                d["when"] = "before"
            else:
                d["when"] = "later"
                after = [x for x in before if in_window(x, w0, w1) is False and x["time"] > w1]
                d["unsure"] += [x for x in before if in_window(x, w0, w1) is None]
                d["dated"] = after[-1] if after else None
        else:
            d["when"] = "no window"
            d["dated"] = before[-1] if before else None
            if not d["dated"] and session:
                d["rec"], d["source"] = session, "session"      # if the run-end step wrote it: not single (below)
        if d["when"] in ("later", "no window") and d["dated"]:
            x = d["dated"]
            d["rec"], d["source"] = dated_rec(x), x["file"]
            d["appended"] = [y for y in rel if not set(y["scripts"]) & whole and order(y, T) == -1
                             and y["time"] > x["time"]]
        cands = []
        if d["rec"]:
            lockfile = d["source"] if d["source"] not in ("session", "renv.lock") else None
            if d["source"] == "session" and d["dated"] and same_package(session, dated_rec(d["dated"])):
                lockfile = d["dated"]["file"]          # the run-end snapshot records the session's magpie4
            cands.append({**d["rec"], "source": d["source"], "lockfile": lockfile})
        if lock_m4.get("version") and (
                (d["when"] in ("run end", "no window") and not rec.get("submit_in_process") and d["source"] == "session")
                or (d["when"] == "no window" and d["rec"] is None)):
            cands.append({**lock_m4, "source": "renv.lock", "lockfile": "renv.lock"})
        for x in d["later"] + d["unsure"]:
            cands.append({**dated_rec(x), "source": x["file"], "lockfile": x["file"]})
        d["candidates"] = cands
        single = d["rec"] is not None and not d["later"] and not d["unsure"] and (
            (d["when"] in ("later", "no window") and d["dated"] is not None)
            or (d["when"] == "run end" and d["source"] == "session" and rec.get("submit_in_process")))
        d["magpie4"] = d["rec"]["version"] if single else None
        out.append(d)
    return out


SESSION_FILES = "what the run-end output step wrote"


def run_end_session(st: dict, lock_m4: dict) -> dict | None:
    """The run-end R session's magpie4 (runstatistics.rda) as the magpie4 of what the run-end output step wrote, when no
    report writer line names that session (no report in the folder, or none from that step): the step also writes other
    files (the disaggregation outputs, for instance), which keep that magpie4 as their code. None when the session's
    magpie4 is not recorded or a writer line names it. Its candidates: the session's magpie4 when config.yml lists a
    run-end output script (none when it lists none), and renv.lock's too when the step is not shown to run in that
    session (submit.R sourcing output.R with submit "direct")."""
    rec = st["run"]
    stats, cfg = rec["stats"], rec["config"]
    session = stats.get("magpie4_rec")
    if not session or any(w.get("source") == "session" for w in rec.get("writers") or []):
        return None
    w0, w1 = stats.get("timeOutputStart"), stats.get("timeOutputEnd")
    window = w0 is not None and w1 is not None
    own = [x for x in st["dated_lockfiles"] if window and in_window(x, w0, w1)]
    d = {"file": SESSION_FILES, "rec": session, "in_process": rec.get("submit_in_process"), "window": window,
         "listed": None if cfg.get("output") is None else [script_key(x) for x in cfg["output"]],
         "dated": own[-1] if own else None, "candidates": []}
    if d["listed"] == []:
        return d
    lockfile = d["dated"]["file"] if d["dated"] and same_package(session, dated_rec(d["dated"])) else None
    d["candidates"].append({**session, "source": "session", "lockfile": lockfile})
    if not d["in_process"] and lock_m4.get("version"):
        d["candidates"].append({**lock_m4, "source": "renv.lock", "lockfile": "renv.lock"})
    return d


def writer_candidates(writers: list[dict]) -> list[dict]:
    """Every distinct magpie4 the report writer lines (and the run-end session line) name, with the reports and sources
    naming it and a lockfile that records it (for gen/sync_magpie4_clone.py --renv-lock), in the order first named."""
    out: list[dict] = []
    for w in writers:
        for c in w.get("candidates") or []:
            if not c.get("version") and not c.get("unreadable"):
                continue
            g = next((o for o in out if (same_package(o, c) and o["version"] == c["version"])
                      or (c.get("unreadable") and o.get("unreadable") == c["unreadable"])), None)
            if g is None:
                g = {k: c.get(k) for k in ("version", "sha", "local", "url", "unknown", "unreadable")
                     if k not in ("unknown", "unreadable") or c.get(k)}
                g.update(files=[], sources=[], lockfiles=[])
                out.append(g)
            for k, v in (("files", w["file"]), ("sources", c["source"]), ("lockfiles", c.get("lockfile"))):
                if v and v not in g[k]:
                    g[k].append(v)
    return out


def exit_code(st: dict) -> int:
    return 1 if st["n_not_matching"] else 0


CLONE_CMD = {"preprocessing": agent_commands.CLONE_CMD, "magpie4": agent_commands.M4_SYNC_CMD}


def when(t: float | None) -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t)) if t is not None else "-"


# What a cut list names: the command that prints it whole, set by main() to the exact one, and whether this is that run
# (--all). A reader that gets a count, or "and 4 more" alone, fills the gap with names of its own.
LISTS = {"cmd": f"{PINS_RUN_CMD} --all", "all": False}
START_MOST = 60                                        # the paths shown in each list of the files changed at start


def listing(items: list[str], most: int = 6) -> str:
    if len(items) <= most or LISTS["all"]:
        return ", ".join(items)
    return ", ".join(items[:most]) + f" and {len(items) - most} more (all of them, from the model root: `{LISTS['cmd']}`)"


def start_lists(g: dict) -> list[str]:
    """The files the run's tree had changed at its start (stats$status), whole: two lists, one path a line."""
    if g.get("changed_at_start") is None:
        return ["  modified and untracked at start: not known (stats$status could not be read): do not guess names"]
    L = []
    for what, items in (("modified", g["start_modified"]), ("untracked", g["start_untracked"])):
        if items is None:
            L.append(f"  {what} at start: not listed (git status at the run's start left them out): do not guess names")
            continue
        L.append(f"  {what} at start ({len(items)}, from stats$status):" + ("" if items else " none"))
        most = len(items) if LISTS["all"] else START_MOST
        L += [f"    {x}" for x in items[:most]]
        if len(items) > most:
            L.append(f"    {len(items) - most} more, names not shown: do not guess them. `{LISTS['cmd']}`, from the model root, prints all"
                     f" {len(items)}")
    if g.get("start_odd"):
        L.append(f"  in git status at start, {len(g['start_odd'])} line(s) this tool does not understand:")
        L += [f"    {x}" for x in g["start_odd"]]
    return L


HELD = ("head", "ancestor", "diverged", "shallow")   # gams_record states in which this repository holds the run's commit
UNSHALLOW = "`git fetch --unshallow` (network, the user's) would tell"
START_CAVEAT = "without the run's commit, a hand edit to {it} cannot be separated from that rewrite here"


def start_text(g: dict) -> str:
    """The files the run's tree had changed at its start (stats$status), by what the start scripts rewrite. For main.gms
    and the input.gms files, a caveat (START_CAVEAT) only when this repository does not hold the run's commit."""
    ch = g.get("changed_at_start")
    if ch is None:
        return "; the tree's state at run start (stats$status) could not be read"
    odd = f"; {len(g['start_odd'])} line(s) of it are not understood (printed below)" if g.get("start_odd") else ""
    if not ch and odd:
        return "; at run start git status (stats$status) named no file in modules/, core/ or main.gms" + odd
    if not ch and g.get("start_untracked", []) is None:
        return ("; at run start the tree had no change to a tracked file in modules/, core/ or main.gms, and untracked files"
                " were not listed (stats$status)")
    if not ch:
        return "; at run start the tree had no change in modules/, core/ or main.gms (stats$status)"
    parts = []
    cf = g.get("start_config") or []
    if cf:
        n_in = len([p for p in cf if p != "main.gms"])
        what = " and ".join(([("main.gms")] if "main.gms" in cf else []) + ([f"{n_in} input.gms file(s)"] if n_in else []))
        it = "them" if len(cf) > 1 else "it"
        txt = (f"{what}, which the start scripts rewrite from the run's configuration at every start"
               f" (lucode2::manipulateConfig); full.gms holds {it} as the run used {it}")
        if g.get("state") not in HELD:
            txt += f" ({START_CAVEAT.format(it=it)})"
        parts.append(txt)
    sec = g.get("start_sections") or []
    if sec:
        parts.append(f"{len(sec)} file(s) in which the start scripts regenerate sections (output parameters from the"
                     " declarations, the module embedding, sets from the input data): " + listing(sec)
                     + ": changed by hand or by that regeneration (after a change of the code or the data), which this"
                     " tool cannot tell apart")
    oth = g.get("start_other") or []
    if oth:
        parts.append(f"{len(oth)} file(s) the start scripts do not write, so changed before the run (by hand or another"
                     " tool): " + listing(oth))
    return "; at run start git status (stats$status) listed " + "; ".join(parts) + odd


def start_elsewhere_text(g: dict) -> str:
    """The files the run's tree had changed at its start outside modules/, core/ and main.gms (scripts/, renv/, ...): a
    plain list, with no claim about why they changed; "" when there are none or the status could not be read."""
    el = g.get("start_elsewhere") or []
    if not el:
        return ""
    return f"; outside modules/, core/ and main.gms, git status at run start listed {len(el)} file(s): {listing(el)}"


def gams_text(g: dict) -> str:
    c, head = (g.get("commit") or "")[:9], (g.get("head") or "")[:9]
    state = g.get("state")
    if state == "unknown":
        txt = f"the run's model commit is unknown ({g.get('reason')})"
    else:
        txt = f"the run started at model commit {c} (stats$revision in runstatistics.rda)"
        txt += {"no git": "; the model root is not a git repository here, so it was not compared",
                "absent": ", which this repository does not hold",
                "absent shallow": f", which this repository, a shallow clone, does not hold: it may lie beyond the"
                                  f" clone's depth; {UNSHALLOW}",
                "shallow": f", which this repository holds; HEAD {head} is in a shallow clone, so whether it descends"
                           f" from that commit is unknown; {UNSHALLOW}",
                "head": ", which is HEAD here",
                "ancestor": f", an ancestor of HEAD {head}",
                "diverged": f", which this repository holds but HEAD {head} does not descend from (merge base"
                            f" {(g.get('merge_base') or '-')[:9]})"}[state]
        if state in HELD:
            diff, u, un, names = g.get("diff"), g.get("uncommitted"), g.get("untracked") or [], g.get("diff_files")
            txt += (f"; git diff --shortstat {c} -- modules core main.gms, against the working tree"
                    + (f" (its uncommitted changes to {u} tracked file(s) there included)" if u else "") + ": "
                    + (diff or "no difference" if diff is not None else "could not be computed" if names is None else
                       f"{len(names)} file(s) changed, line counts not available (git lacks old file contents here)"))
            if un:
                txt += (f", and {len(un)} untracked file(s) in modules/ or core/, which git diff does not count (the"
                        f" comparison below does): {listing(un)}")
    if state != "unknown":
        txt += start_text(g) + start_elsewhere_text(g)
    tree = g.get("tree")
    if state in ("unknown", "no git"):
        txt += ". Whether the tree is the run's code is unknown: the run's full.gms is the authority for what ran"
    elif tree == "run":
        txt += (". modules/ and core/ in the working tree equal the run's commit's, and the run's tree had no other change"
                " at its start: they are the run's code (main.gms and the input.gms files apart: as the run used them"
                " they are in its full.gms)")
    elif tree == "not":
        why = []
        new = set(g.get("added") or []) | set(g.get("untracked") or [])     # not at the run's commit: not "unchanged"
        old = [p for p in g.get("tree_only") or [] if p not in new]
        nw = [p for p in g.get("tree_only") or [] if p in new]
        if old:
            why.append(f"{listing(old)} differ(s) here from the run's commit, which the run had unchanged")
        if nw:
            why.append(f"{listing(nw)} {'is' if len(nw) == 1 else 'are'} new here since the run's commit (not in it)")
        if g.get("run_only"):
            why.append(f"the run had {listing(g['run_only'])} changed at its start, which the tree has as at the commit")
        txt += f". The tree is not the run's code ({'; '.join(why)}): the run's full.gms is the authority for what ran"
    elif tree == "maybe":
        txt += (". The tree is not known to be the run's code: the files it changes against the run's commit ("
                + listing(g.get("tree_only") or sorted(set(g.get("start_sections", []) + g.get("start_other", []))))
                + ") are the ones the run's tree had changed at its start, whose content then only full.gms holds: the"
                " run's full.gms is the authority for what ran")
    else:
        txt += (f". The tree is not known to be the run's code ({g.get('tree_why') or 'it could not be compared'}): the"
                " run's full.gms is the authority for what ran")
    return txt


def run_sets_text(d: dict) -> str:
    """Every data set the run's info.txt names, in its order, each labelled shared when the checkout's input/info.txt
    names it too with an equal md5 sum; shared by name, md5 not compared, when an md5 sum is not recorded on both sides
    (md5 NA); same name, other md5 sum; recorded twice with different md5 sums (on either side); or run only."""
    sets = d.get("run_sets") or []
    if not sets:
        return ""
    run_only, twice, differ, nomd5 = (set(d.get(k) or []) for k in ("run_only", "md5_twice", "md5_differ",
                                                                      "md5_unchecked"))
    label = {n: "run only" if n in run_only else "recorded twice with different md5 sums" if n in twice else
             "same name, other md5 sum" if n in differ else
             "shared with the checkout by name, md5 not compared" if n in nomd5 else "shared with the checkout"
             for n in sets}
    return (f"; the run's info.txt names {len(sets)} data set(s): "
            + ", ".join(f"{n} ({label[n]})" for n in sets))


def data_text(d: dict) -> str:
    """The input data line: how the run's data sets compare with the checkout's, and every data set of the run (shared
    ones included, so labelled: run_sets_text)."""
    if d["state"] == "unknown":
        why = ("the run folder has no info.txt" if d.get("run_missing") else
               "the checkout has no input/info.txt (no input data on disk)" if d.get("here_missing") else
               "an info.txt names no data set")
        sets = d.get("run_sets") or []
        label = ("no input/info.txt" if d.get("here_missing") else
                 "the checkout's input/info.txt names no data set")
        listed = (f"; the run's info.txt names {len(sets)} data set(s) (not compared: {label}): "
                  + ", ".join(sets)) if sets else ""
        return (f"the data sets cannot be compared ({why}), so input/renv.lock is not known to pin the run's preprocessing"
                + listed)
    if d["state"] == "same":
        return ("the run's info.txt names the data sets input/info.txt names (md5 sums equal)" + run_sets_text(d)
                + "; so input/renv.lock, which came with those data, also pins the run's preprocessing")
    if d["state"] == "names":
        return ("the run's info.txt names the data sets input/info.txt names, but for "
                f"{len(d['md5_unchecked'])} of them ({listing(d['md5_unchecked'], 3)}) an md5 sum is not recorded on"
                " both sides: names equal, contents not compared (md5 NA); so input/renv.lock is not known to pin the"
                " run's preprocessing: the origin headers below do, by version" + run_sets_text(d))
    txt = "the run's data sets DIFFER from the checkout's input/info.txt" + run_sets_text(d)
    if d["run_only"]:
        txt += f"; run only: {listing(d['run_only'])}"
    if d["here_only"]:
        txt += f"; checkout only: {listing(d['here_only'])}"
    if d["md5_differ"]:
        txt += f"; same name, other md5 sum: {listing(d['md5_differ'])}"
    if d.get("md5_twice"):
        txt += f"; recorded twice with different md5 sums: {listing(d['md5_twice'])}"
    if d["run_without_md5"]:
        txt += f"; the run's info.txt records no md5 sum for {len(d['run_without_md5'])} of its data sets"
    return txt + ("; so input/renv.lock, which came with the checkout's data, does not pin the run's preprocessing:"
                  " the origin headers below do, by version")


def origin_text(o: dict | None) -> str:
    if o is None:
        return "the run folder has no full.gms"
    if not o["n"]:
        return "full.gms holds no madrat origin header (`(madrat <version> | <package> <version>)` at a line's end)"
    pk = sorted(o["packages"].items(), key=lambda x: (-sum(x[1].values()), x[0]))
    parts = [f"{p} " + (" and ".join(f"{v} ({n})" for v, n in sorted(vs.items(), key=lambda x: -x[1])))
             for p, vs in pk]
    return (f"{o['n']} input files GAMS included were made by madrat {versions_text(o['madrat'])} calls: "
            + ", ".join(parts) + " (files per package version)")


def reports_text(rec: dict) -> str:
    reps, stats = rec["reports"], rec["stats"]
    if reps:
        txt = ", ".join(f"{r['file']} (modified {when(r['mtime'])})" for r in reps)
    else:
        txt = "no report in this folder (no report.mif, report.rds, report_iso.mif or report_iso.rds), so no writer is named"
    if stats.get("timeOutputStart") is not None and stats.get("timeOutputEnd") is not None:
        txt += (f"; the run-end output step ran from {when(stats['timeOutputStart'])} to {when(stats['timeOutputEnd'])}"
                " (runstatistics.rda)")
    if rec.get("validation_mtime") is not None:
        txt += (f"; validation.mif (modified {when(rec['validation_mtime'])}) holds validation data, not a report of this"
                " run" + (": the run's config.yml copies input/validation.mif in at run start" if
                          rec["config"].get("exports_validation") else ""))
    return txt


def m4_text(r: dict | None) -> str:
    """A magpie4 record as the lines print it: version, commit, local build, unknown source; an unreadable dated
    lockfile's (dated_rec) as unknown, with the file and why."""
    if r and r.get("unreadable"):
        return f"unknown ({r['unreadable']})"
    if not r or not r.get("version"):
        return "-"
    txt = r["version"] + (f", commit {r['sha'][:9]}" if r.get("sha") and not r.get("local") else "")
    if r.get("local"):
        txt += (f", a local build from {r.get('url') or 'a folder not recorded'}"
                + (f" recorded at commit {r['sha'][:9]} (the folder may have held uncommitted changes)" if r.get("sha")
                   else ": no commit pins it"))
    elif r.get("unknown"):
        txt += f", of unknown source ({r['unknown']})"
    return txt


def clone_relation(c: dict, cl: dict) -> str:
    """What the magpie4 clone is to a record c: no clone, cannot be shown to be it (a local build, unknown source), at
    its commit, at its version by version only, or not it."""
    if not cl.get("version"):
        return "there is no magpie4 clone here"
    if c.get("local") or c.get("unknown"):
        return "no clone can be shown to be that build"
    if c.get("sha") and cl.get("sha"):
        return ("the clone is at that version and commit" if same_commit(c["sha"], cl["sha"]) else
                "the clone is not that magpie4")
    return "the clone is at that version, by version only" if c.get("version") == cl["version"] else \
        "the clone is not that magpie4"


def writer_text(w: dict, rec: dict, lock_m4: dict, many: bool = False) -> str:
    """One report writer line. `w["file"]` may join several reports (many=True) whose lines are otherwise equal."""
    f, scripts = w["file"], ", ".join(w["writers"])
    was, it, its, they = ("were", "them", "their", "they") if many else ("was", "it", "its", "it")
    lv = f"magpie4 ({m4_text(lock_m4)})" if lock_m4.get("version") else "magpie4 (none recorded)"
    src = w.get("source")
    if w["when"] == "run end":
        txt = f"{f} {was} modified inside the run-end output window, so the run-end output step wrote {it}"
        if rec.get("submit_in_process"):
            txt += ", in the run's own R session (the run folder's submit.R sources output.R with submit \"direct\")"
            txt += (f"; runstatistics.rda records that session's magpie4: {m4_text(w['rec'])} (stats$setup_info$sessionInfo)"
                    if src == "session" else f"; runstatistics.rda records no magpie4 for it, so renv.lock's {lv} is the"
                    " candidate")
        else:
            why = "has no submit.R" if rec.get("submit_in_process") is None else "has a submit.R that does not source" \
                " output.R with submit \"direct\""
            txt += (f"; whether in the run's own R session is not shown (the run folder {why}), so the magpie4 of that"
                    f" session ({m4_text(w['rec']) if src == 'session' else 'not recorded'}, runstatistics.rda) and"
                    f" renv.lock's {lv} are candidates")
        if w.get("dated"):
            x = w["dated"]
            txt += f"; the dated lockfile that step left, {x['file']}, names magpie4 {m4_text(dated_rec(x))}"
    elif w["when"] == "inside, not listed":
        txt = (f"{f} {was} modified inside the run-end output window, but the run's config.yml lists none of the scripts"
               f" that write {it} ({scripts}) among the run-end output scripts: the magpie4 that wrote {it} is unknown")
    elif w["when"] == "before":
        txt = (f"{f} {was} modified before the run-end output step began: not by this run's output step; the magpie4"
               f" that wrote {it} is unknown")
    elif w.get("dated"):
        x = w["dated"]
        pre = (f"{f} {was} modified after the run-end output step" if w["when"] == "later" else
               f"{f}: the output window is unknown ({rec['stats'].get('error') or 'runstatistics.rda records none'})")
        txt = (f"{pre}; the newest dated lockfile that lists a script writing {it} ({scripts}) and is dated no later"
               f" than {it} is {x['file']}"
               + (f", but {x['magpie4_unreadable']}: the magpie4 that wrote {it} is unknown, not shown to be renv.lock's"
                  if (w.get("rec") or {}).get("unreadable") else f": its magpie4 {m4_text(w['rec'])} is the candidate"))
        for y in w.get("appended") or []:
            txt += (f"; {y['file']}, dated after that and no later than {it}, lists only "
                    f"{', '.join(z for z in y['scripts'] if z in APPENDERS)}, which appends to {it} and does not write"
                    " the rest")
        txt += f"; a later rerun that left no file can have written {it}"
    elif w["when"] == "later":
        txt = (f"{f} {was} modified after the run-end output step, and no dated lockfile known to be dated between"
               f" that step and {it} lists a script writing {it} ({scripts}): the magpie4 that wrote {it} is unknown"
               f" (renv.lock's {lv} if output.R ran in the run's own renv, or in one whose snapshot equals renv.lock,"
               " which leaves no file)")
    else:
        txt = (f"{f}: the output window is unknown ({rec['stats'].get('error') or 'runstatistics.rda records none'}) and"
               f" no dated lockfile known to be dated no later than {it} lists a script writing {it} ({scripts})")
        if src == "session" and rec.get("submit_in_process"):
            txt += (f": if the run-end output step wrote {it}, the run's own R session did (the run folder's submit.R"
                    " sources output.R with submit \"direct\"), whose magpie4 runstatistics.rda records:"
                    f" {m4_text(w['rec'])}; otherwise the magpie4 that wrote {it} is unknown")
        elif src == "session":
            why = "has no submit.R" if rec.get("submit_in_process") is None else "has a submit.R that does not source" \
                " output.R with submit \"direct\""
            txt += (f": if the run-end output step wrote {it}, the magpie4 of the run's R session ({m4_text(w['rec'])},"
                    f" runstatistics.rda) or renv.lock's {lv} did (whether the step ran in that session is not shown:"
                    f" the run folder {why}); otherwise the magpie4 that wrote {it} is unknown")
        else:
            txt += (f": the magpie4 that wrote {it} is unknown (if the run-end output step wrote {it}, the run's R"
                    f" session did, whose magpie4 is not recorded here); renv.lock's {lv}, from the run's start, is a"
                    " candidate")
    if w.get("later"):
        names = ", ".join(f"{x['file']} (magpie4 {m4_text(dated_rec(x))})" for x in w["later"])
        txt += (f"; but {names} {'are' if len(w['later']) > 1 else 'is'} dated after {it} and list(s) a script that"
                f" writes {it}: an output run that started after {its} last change ran such a script, so that run did"
                f" not write {it} (it failed or was stopped), or {its} modification time is not when {they} {was}"
                " written;"
                f" the magpie4 that wrote {it} is unknown, one of those named here")
    if w.get("unsure"):
        names = ", ".join(f"{x['file']} (magpie4 {m4_text(dated_rec(x))})" for x in w["unsure"])
        txt += (f"; {names}: its time is uncertain (see its dated lockfile line), so whether that output run came"
                f" before or after {its} last change, or inside the run-end window, is not known: the magpie4 that"
                f" wrote {it} is unknown, one of those named here")
    return txt


def session_text(s: dict, rec: dict, lock_m4: dict) -> str:
    """The run-end session line (run_end_session)."""
    stats = rec["stats"]
    txt = (f"runstatistics.rda records the magpie4 of the run's R session at its end (stats$setup_info$sessionInfo):"
           f" {m4_text(s['rec'])}")
    if s["listed"] == []:
        return txt + "; the run's config.yml lists no run-end output script, so that session ran none"
    scripts = f" ({', '.join(s['listed'])})" if s["listed"] else ""
    lv = f"magpie4 ({m4_text(lock_m4)})" if lock_m4.get("version") else "magpie4 (none recorded)"
    if s["in_process"]:
        txt += (f"; the run folder's submit.R sources output.R in it with submit \"direct\", so the run-end output"
                f" step{scripts} ran with that magpie4")
        txt += (f" ({when(stats['timeOutputStart'])} to {when(stats['timeOutputEnd'])}): it is the magpie4 of what"
                " that step wrote" if s["window"] else
                ", if it ran: runstatistics.rda records no output window (submit.R saves it only after the step ends)")
    else:
        why = "has no submit.R" if s["in_process"] is None else "has a submit.R that does not source output.R with" \
            " submit \"direct\""
        txt += (f"; whether the run-end output step{scripts} ran in that session is not shown (the run folder {why}):"
                f" what that step wrote is that magpie4's, or another's (renv.lock's {lv} is a candidate)")
    if s.get("dated"):
        x = s["dated"]
        txt += f"; the dated lockfile that step left, {x['file']}, names magpie4 {m4_text(dated_rec(x))}"
    return txt


def run_lines(st: dict) -> list[str]:
    rec = st["run"]
    name = rec["name"]
    L = [f"run folder {name}: what ran, from the run's own records"]
    cfg = rec["config"]
    rf = cfg.get("results_folder")
    if rf and Path(rf).name != name:
        L.append(f"  folder: renamed after the run; its config.yml names it {rf} (title {cfg.get('title') or '-'}), and"
                 " file names in it can carry that name")
    L.append("  gams: " + gams_text(rec["gams"]))
    L += start_lists(rec["gams"])
    L.append("  input data: " + data_text(rec["data"]))
    L.append("  origin headers: " + origin_text(rec["origin"]))
    L.append("  reports: " + reports_text(rec))
    lock_m4 = rec.get("pin4") or {}
    groups: dict[str, list[dict]] = {}
    for w in rec.get("writers") or []:
        key = writer_text({**w, "file": "\0"}, rec, lock_m4)
        groups.setdefault(key, []).append(w)
    for g in groups.values():
        names = " and ".join(x["file"] for x in g)
        L.append("  report writer: " + writer_text({**g[0], "file": names}, rec, lock_m4, many=len(g) > 1))
    if rec.get("session_line"):
        L.append("  run-end session: " + session_text(rec["session_line"], rec, lock_m4))
    return L


def legend(st: dict, run: Path | None = None) -> list[str]:
    """What each state that occurred in `st` means for an agent answering questions, and what to do. One line per
    verdict that occurred, one per summary state, one for --run, one for a non-zero exit. The hub defers to this."""
    n, bad = st["n"], st["n_not_matching"]
    axes: dict[str, set] = {}
    for r in st["rows"]:
        axes.setdefault(r["verdict"], set()).add(r["axis"])
    rec = st.get("run") or {}
    m4row = next((r for r in st["rows"] if r["package"] == "magpie4"), {})
    unknown_w = [w["file"] for w in rec.get("writers") or [] if w.get("magpie4") is None]
    sl = rec.get("session_line") or {}
    if sl.get("candidates") and not sl.get("in_process"):
        unknown_w.append(SESSION_FILES)
    m4_note = (f"; but the report writer{' and run-end session' if SESSION_FILES in unknown_w else ''} lines do not name"
               f" the magpie4 that wrote {listing(unknown_w)}: magpie4's clone is {run.name}/renv.lock's, not known to be"
               f" the code that wrote {'them' if len(unknown_w) > 1 else 'it'}, so cite it as such only saying so"
               if run and unknown_w and m4row.get("verdict") == "match" else "")
    L = ["what the states mean and what to do:"]
    if bad == 0:
        L.append(f"  all {n} match: each clone is the pinned version (same commit when both are known, else same version)"
                 + m4_note)
    elif n - bad == 0 and n == 1 and not st.get("not_counted"):
        L.append("  0 of 1 means only magpie4 was counted: no preprocessing clone was found and none is expected (no"
                 " input/renv.lock, as when the input data is not downloaded, or it pins none of clone_packages.py's packages"
                 " with a commit, or --clones was given); preprocessing package source is not checked, so do not cite it")
    elif n - bad == 0:
        L.append(f"  0 of {n} means no {'counted ' if st.get('not_counted') else ''}clone matches its pin: cite no file:line"
                 f" from any of {'the counted' if st.get('not_counted') else 'these'} packages without saying which version"
                 " you read; the rows say why, the lines below what to do")
    elif run:
        what = ([f"magpie4: {run.name}/renv.lock and the report writer lines"
                  + (" and the run-end session line" if sl else "")] if m4row.get("verdict") == "match" else [])
        what += (["a preprocessing package: the version the run's origin headers name, by version only, or input/renv.lock"
                  " when the run's data sets are the checkout's"]
                 if any(r["verdict"] == "match" and r["axis"] == "preprocessing" for r in st["rows"]) else [])
        L.append(f"  the {n - bad} clone(s) not listed match the run's records ({'; '.join(what)})" + m4_note)
    else:
        L.append(f"  the {n - bad} clone(s) not listed match their pin")
    if "CLONE MISSING" in axes:
        pin4 = rec.get("pin4") or {}
        how = {a: f"`{CLONE_CMD[a]}` ({a})" for a in axes["CLONE MISSING"]}
        if run and "magpie4" in how:     # without --renv-lock it clones input/renv.lock's (else renv.lock's) magpie4
            how["magpie4"] = (f"`{CLONE_CMD['magpie4']} --renv-lock {run / 'renv.lock'}` (magpie4, at the run's pin)"
                              if pin4.get("sha") and not pin4.get("local") and not pin4.get("unknown") else
                              f"`{CLONE_CMD['magpie4']}` (magpie4; it clones the magpie4 of input/renv.lock, else"
                              f" renv.lock, which need not be the run's: {run.name}/renv.lock records no commit to clone)")
        cmds = " or ".join(how[a] for a in sorted(how, reverse=True))
        L.append("  CLONE MISSING means there is no clone of the package here (no folder, or one without a DESCRIPTION that"
                 f" names a Version): do not cite its source; tell the user and offer {cmds}; cloning needs the network,"
                 " so run it only when the user asks"
                 + ("; for this run, clone_packages.py clones the checkout's pins, which need not be the run's versions"
                    if run and "preprocessing" in axes["CLONE MISSING"] else ""))
    if "PIN MISSING" in axes:
        why = []
        errs = st.get("lock_errors") or {}
        if "preprocessing" in axes["PIN MISSING"]:
            why.append(f"input/renv.lock is there, but {errs['input/renv.lock']}" if "input/renv.lock" in errs else
                       "input/renv.lock is absent or does not name the package")
        if "magpie4" in axes["PIN MISSING"]:
            if run:
                m4 = (rec.get("stats") or {}).get("magpie4_rec")
                lk = f"{run.name}/renv.lock"
                why.append((f"{lk} is there, but {errs[lk]}" if lk in errs else f"{lk} is absent or does not name magpie4")
                           + "; the magpie4 of the run's R session"
                           " at its end is recorded in runstatistics.rda (stats$setup_info$sessionInfo)"
                           + (f": {m4_text(m4)}" + (", by version only" if not m4.get("sha") and not m4.get("local")
                                                    and not m4.get("unknown") else "")
                              + "; " + clone_relation(m4, {"version": m4row.get("clone_version"),
                                                           "sha": m4row.get("clone_sha")})
                              if m4 else ", which this tool could not read"
                              + (f" ({rec['stats']['error']})" if (rec.get("stats") or {}).get("error") else ""))
                           + ("; the report writer lines name the magpie4 that wrote each report, where it is known"
                              if rec.get("writers") else ""))
            elif not st.get("m4_lock_pin"):
                why.append("the checkout's renv/library holds no readable magpie4 (no active renv library)"
                           + (f"; there is no renv library in the model root, so no pin to compare; {st['m4_lock_note']}"
                              if st.get("m4_lock_note") else ""))
        if why:
            L.append(f"  PIN MISSING means no version to compare against ({'; '.join(why)}): the clone, if any, may be any"
                     " version; say which version you read (the clone column), or do not cite line numbers from it")
        if not run and st.get("m4_lock_pin") and "magpie4" in axes["PIN MISSING"]:
            L.append("  PIN MISSING for magpie4 here means no installed magpie4 to compare against: there is no renv library"
                     f" in the model root, so no pin to compare; {st['m4_lock_note']}, so cite it as that version;"
                     f" which magpie4 wrote a run's report is another question: {PINS_RUN_CMD}")
    if "MISMATCH" in axes:
        cmds = []
        mis_pre = [r for r in st["rows"] if r["verdict"] == "MISMATCH" and r["axis"] == "preprocessing"]
        if any(not r.get("fallback") for r in mis_pre):
            cmds.append(f"`{CLONE_CMD['preprocessing']}`")
        if "magpie4" in axes["MISMATCH"]:
            cmds.append(f"`{CLONE_CMD['magpie4']} --renv-lock {run / 'renv.lock'}`" if run else
                        f"`{CLONE_CMD['magpie4']} --renv-lock <a lockfile that pins the library's version>` (without the"
                        " flag it follows input/renv.lock, which may not be this pin)")
        L.append("  MISMATCH means the clone is at another version (or commit) than the pin: say which version you read, or"
                 " do not cite line numbers from it"
                 + (f"; re-clone only on the user's word (needs the network): {' or '.join(cmds)}" if cmds else ""))
        fbs = [r for r in mis_pre if r.get("fallback")]
        if fbs:
            took = {"renv_lock_sha_unavailable_on_github": "neither the pinned commit nor a tag of its version was on"
                                                           " GitHub, so it took the default branch's HEAD",
                    "renv_lock_sha_unavailable_tag_used": "the pinned commit was not on GitHub, so it took the tag of"
                                                          " the pinned version"}
            L.append("  a MISMATCH marked (recorded fallback) is a clone preproc/project/clone_state.json records as a"
                     " fallback of clone_packages.py: "
                     + "; ".join(f"{r['package']} {r.get('pin_version') or '-'}: "
                                 + took.get(r["fallback"], f"it recorded {r['fallback']}") for r in fbs)
                     + ". A re-clone gives the same fallback, so do not offer one for these: say that the pinned version"
                     " cannot be read here, and name the clone's version with every line number from it")
    if "LOCAL BUILD" in axes:
        lb = [r for r in st["rows"] if r["verdict"] == "LOCAL BUILD"]
        L.append("  LOCAL BUILD means the pin (a lockfile entry, or the DESCRIPTION of the installed package) records the"
                 " package as installed from a local folder (RemoteType local or Source Local): the folder may have held"
                 " uncommitted changes, so no clone can be shown to be the build, whatever its version or commit. Cite no"
                 " file:line from the clone as that build's code; say which version you read, and that the build's own"
                 " source is the folder the row names, on the machine that installed it"
                 + ("; an entry without RemoteSha has no commit at all, and cannot be pinned or cloned here"
                    " (gen/sync_magpie4_clone.py refuses a lockfile entry without RemoteSha)"
                    if any(not r.get("pin_local_sha") for r in lb) else "")
                 + ("; one with a recorded commit (marked on its row) was at that commit when installed: a clone at it is"
                    " the nearest code here, to be named as the recorded commit of a local build, never as the build"
                    if any(r.get("pin_local_sha") for r in lb) else ""))
    if "SOURCE UNKNOWN" in axes:
        whys = sorted({r["pin_unknown"] for r in st["rows"] if r["verdict"] == "SOURCE UNKNOWN" and r.get("pin_unknown")})
        L.append("  SOURCE UNKNOWN means the pin names a version but not where the package came from ("
                 + "; ".join(whys) + "): renv records Source \"unknown\" for an entry it cannot trace to a repository or a"
                 " remote (a folder installed with R CMD INSTALL whose version is newer than the repositories', or a"
                 " repository lookup that failed), and R CMD INSTALL of a folder leaves a DESCRIPTION with no repository"
                 " or remote field. It may be a local build, so no clone can be shown to be it, whatever its version. Cite"
                 " no file:line from the clone as that build's code; say which version you read (the clone column);"
                 " nothing here records a commit to clone it at")
    if "OTHER WRITER" in axes:
        ow = m4row.get("other_writers") or []
        pin = rec.get("pin4") or {}
        cl = {"version": m4row.get("clone_version"), "sha": m4row.get("clone_sha")}
        parts, cmds = [], []
        for c in ow:
            src = ", ".join("the run-end R session (runstatistics.rda)" if x == "session" else
                            f"{run.name}/renv.lock" if x == "renv.lock" else x for x in c["sources"])
            parts.append(f"{m4_text(c)} for {' and '.join(c['files'])} ({src}): {clone_relation(c, cl)}")
            lf = [x for x in c["lockfiles"] if x != "renv.lock"]
            if c.get("unreadable"):
                cmds.append(f"no magpie4 can be read from {c['unreadable']}, so none can be cloned for it")
            elif c.get("local"):
                cmds.append(f"{c['version']} is a local build, which cannot be cloned")
            elif c.get("unknown"):
                cmds.append(f"{c['version']} is of unknown source: no commit records it, so it cannot be cloned")
            elif lf and c.get("sha"):
                cmds.append(f"`{CLONE_CMD['magpie4']} --renv-lock {run / lf[-1]}` clones {m4_text(c)}")
            elif "session" in c["sources"]:
                cmds.append(f"no lockfile records the run-end session's {c['version']}"
                            + (f" (runstatistics.rda records its commit {c['sha'][:9]})" if c.get("sha") else "")
                            + ", so gen/sync_magpie4_clone.py, which takes a lockfile, cannot clone it")
            else:
                cmds.append(f"the lockfile naming {c['version']} records no commit, so it cannot be cloned")
        L.append(f"  OTHER WRITER means the report writer lines (or the run-end session line) name, for a file in this"
                 f" folder, a magpie4 not shown to be {run.name}/renv.lock's ({m4_text(pin)}): another version or commit, a"
                 " commit recorded on one side only, or another kind of build (local, of unknown source): "
                 + "; ".join(parts) + ". Cite file:line from the clone as a file's code only when it is at the magpie4"
                 " that file's line names, and say so (a dated lockfile names a candidate, not a proof); otherwise say"
                 " which version you read"
                 + ("; there is no magpie4 clone here (no folder, or one without a DESCRIPTION that names a Version):"
                    " cite no magpie4 source" if not cl.get("version") else "")
                 + ". To read a writer's version, on the user's word (needs the network; it replaces the one magpie4"
                 " clone): " + "; ".join(cmds))
    if "NOT THE RUN'S" in axes or "PARTLY" in axes:
        sets = (rec.get("data") or {}).get("run_only") or []
        sets = ([x for x in sets if x.endswith("_magpie.tgz")]
                + [x for x in sets if not x.startswith(("additional_data", "calibration"))] + sets)
        L.append("  NOT THE RUN'S means the run's origin headers name another version of the package than the clone"
                 " holds: the clone is not the code that made the run's input data. This compares with the versions"
                 " that made the inputs, not with the R library the run used (its renv.lock), which can hold the"
                 " clone's version: write that the source you read is not the version that made the run's inputs,"
                 " never that no copy matches the run. Cite no file:line from it as the code that made the run's"
                 " inputs; say which version you read. The input-making versions are not available here. clone_packages.py"
                 " clones at the commits a lockfile pins, and a run folder keeps no lockfile of its preprocessing:"
                 " with the renv.lock that comes with the run's input data archives"
                 + (f" (as {sets[0]})" if sets else "")
                 + f", `{CLONE_CMD['preprocessing']} --renv-lock <that renv.lock>` would clone the versions it pins"
                 " (check them against the origin headers), replacing these clones (needs the network: only on the"
                 " user's word); without it, the code at those versions cannot be read here"
                 + ("; PARTLY means the headers name several versions and the clone is one of them: it is the run's"
                    " code only for the files that version made (--json lists them)" if "PARTLY" in axes else ""))
    if "UNKNOWN" in axes:
        L.append("  UNKNOWN means no origin header names the package and the run's data sets are not known to be the"
                 " checkout's: which version the run's preprocessing used is not recorded here, so the clone's version"
                 " is not known to be the run's; cite no file:line from it as the run's code without saying so")
    if run:
        L.append(f"  --run: magpie4 is judged against {run.name}/renv.lock, the lockfile of the run whose report you are"
                 " explaining, written at the run's start, and against every magpie4 a report writer line or the"
                 " run-end session line names (OTHER WRITER when one is not shown to be it); the preprocessing clones"
                 " are judged against the run's own"
                 " records (its data sets and the origin headers in its full.gms), not against the checkout's"
                 " input/renv.lock alone. A report written later can come from another magpie4: output.R run later in"
                 " another active renv leaves a lockfile with the date and the scripts in its name (listed above when"
                 " there is one), but none is left when an output script is run directly (Rscript"
                 " scripts/output/<script>.R), when output.R runs without an active renv, or when its snapshot fails; so"
                 f" no such file does not prove that {run.name}/renv.lock's magpie4 wrote a later report. Report times"
                 " are file modification times: a copy of the folder that did not keep them (cp without -p, rsync"
                 " without -t) gives the copy's time")
    if run and st.get("dated_lockfiles"):
        locals_ = [d.get("magpie4_local") for d in st["dated_lockfiles"]]
        writers = "; ".join(f"{f}: {', '.join(w)}" for f, w in REPORT_WRITERS.items())
        L.append(f"  dated lockfiles: the rows are judged against {run.name}/renv.lock (the run's start) and the report"
                 " writer lines. output.R writes a dated file only when it runs in an active renv whose project is not"
                 " the run folder (so at the run's end only when the run's R session used another renv project; that file"
                 " is dated inside the output window), just before it runs its scripts, and deletes it when it equals"
                 " renv.lock; a rerun in the run's own renv leaves none: then the magpie4 is renv.lock's. The magpie4 that"
                 " wrote a report produced later by an output script is the one in the newest dated file that lists a"
                 f" script writing that report, by exact name ({writers}; rds_report is not rds_report_iso; runBlackmagicc"
                 " only appends), dated no later than the report. A dated file's time is its file time when its name"
                 " agrees with it or is another time zone's, else its name read in this machine's time zone (each line"
                 " says which); "
                 + ("each dated file here records magpie4 as a local build (marked above), which no clone can be"
                    " shown to be" if all(locals_) else
                    f"to clone that version, `{CLONE_CMD['magpie4']} --renv-lock <that file>`"
                    + (", unless the file records magpie4 as a local build (marked above), which no clone can be shown"
                       " to be"
                       if any(locals_) else "")))
    aside = st.get("not_counted") or []
    if aside:
        one = len(aside) == 1
        L.append(f"  not counted: {_and_words(aside)} {'matches its' if one else 'match their'} pin (the row's: input/renv.lock,"
                 " the input data's lockfile, which clone_packages.py follows), so for the R preprocessing code"
                 f" {'it is' if one else 'they are'} the pinned version; but magpie4 calls {'it' if one else 'them'} when it"
                 " writes a report, with the version "
                 + (f"{run.name}/renv.lock records (a report written later can come from another, as the --run line says)"
                    if run else "of the checkout's renv library")
                 + ", and the row says why that is not shown to be the clone. So for how magpie4 reads or converts a"
                 " report value, do not cite the clone as the code that ran: say which version you read"
                 + ("" if run else f"; for a run's report, {PINS_RUN_CMD} compares the clone with"
                    " that run's renv.lock")
                 + ". Not counted means not in the count above and not in the exit code")
    if exit_code(st) == 1:
        L.append("  exit 1: at least one clone or pin is missing or does not match (rows above); this tool changed nothing")
    return L


def short_legend(st: dict, run: Path | None = None) -> list[str]:
    """The default output's "what to do" lines: one short line per state that occurred, with the action of the full
    legend (--full), the summary line as the full legend has it, the dated-lockfile rule in full when a dated lockfile
    occurred (the hub defers to it), and the exit line."""
    full = legend(st, run)
    keep = lambda key: next((x for x in full if x.startswith(key)), "")   # noqa: E731
    axes = {r["verdict"] for r in st["rows"]}
    L = ["what to do:", full[1]]                         # the summary line (all match / 0 of N / the rest match)
    if "CLONE MISSING" in axes:
        L.append("  CLONE MISSING: no clone here: do not cite its source; cloning needs the network, so offer it only"
                 " (--full names the command)")
    if "PIN MISSING" in axes:
        L.append("  PIN MISSING: no version to compare against: say which version you read (the clone column), or do not"
                 " cite line numbers from it")
    if "MISMATCH" in axes:
        L.append("  MISMATCH: the clone is at another version than the pin: say which version you read, or do not cite"
                 " line numbers from it; re-clone only on the user's word (--full names the command)"
                 + ("; a (recorded fallback) row gives the same clone again: say the pinned version cannot be read here"
                    if any(r.get("fallback") for r in st["rows"] if r["verdict"] == "MISMATCH") else ""))
    if "LOCAL BUILD" in axes:
        L.append("  LOCAL BUILD: installed from a local folder, so no clone can be shown to be the build: cite no file:line"
                 " from the clone as its code; say which version you read")
    if "SOURCE UNKNOWN" in axes:
        L.append("  SOURCE UNKNOWN: it may be a local build, so no clone can be shown to be it: cite no file:line from the"
                 " clone as its code; say which version you read")
    if "OTHER WRITER" in axes:
        L.append(f"  OTHER WRITER: a report here may come from another magpie4 than {run.name if run else 'the run'}/renv.lock's:"
                 " cite the clone as a report's code only when it is at the magpie4 that report's line names, and say so;"
                 " otherwise say which version you read")
    if "NOT THE RUN'S" in axes or "PARTLY" in axes:
        L.append("  NOT THE RUN'S: the clone is not the version that made the run's input data (compared with the origin"
                 " headers, not with the run's renv.lock): write that the source you read is not the version that made the"
                 " run's inputs, never that no copy matches the run; say which version you read"
                 + ("; PARTLY: the clone is the run's code only for the files that version made" if "PARTLY" in axes else ""))
    if "UNKNOWN" in axes:
        L.append("  UNKNOWN: which version the run's preprocessing used is not recorded here: cite no file:line from it as"
                 " the run's code without saying so")
    if run:
        L.append(f"  --run: magpie4 is judged against {run.name}/renv.lock and the report writer lines, the preprocessing"
                 " clones against the run's own records; a report written after the run can come from another magpie4,"
                 " and no dated lockfile does not prove that it did not")
    L += [x for x in (keep("  dated lockfiles:"), keep("  not counted:"), keep("  exit 1:")) if x]
    L += key_rules(st, run)
    L.append("more: --full (what each state means, and the commands that would clone the pinned versions)")
    return L


KEY_RULES_HEAD = "key rules for answers about this run (more in rules/run_provenance.md):"


def key_rules(st: dict, run: Path | None = None) -> list[str]:
    """With --run: the rules of rules/run_provenance.md that the lines above do not carry, in short, for a reader that
    does not open that file (a small model read this report in 14 of 14 runs and the file in none). The self-test fails
    when that file no longer states one of them."""
    if not run or not st.get("run"):
        return []
    L = [KEY_RULES_HEAD]
    if (run / "full.gms").is_file():
        L += [f"  settings: read a value the run used in {run.name}/full.gms (a later line there can reset it: search the"
              " name to the end) and cite `full.gms:N`, not from main.gms or"
              " an input.gms of this checkout, which the start scripts rewrite at every start",
              f"  file names: `{PINS_CMD} --locate <run> <name>`, from the model root, gives the full.gms lines of a file or symbol and"
              " says whether a module file may be named beside them (add the --magpie-root you gave this report, if any)",
              "  placeholder inputs: not checked by this report. An input file here that is all zero, with a header"
              " calling it a dummy, may be recomputed at a run's start: read the run's values in its full.gms, and never"
              " say from the file here that a policy does nothing"]
    else:
        L += [f"  settings: {run.name} holds no full.gms, whatever the gams line says of one: a value its config.yml does not give is unknown unless its"
              " fulldata.gdx holds it; do not take it from this checkout",
              "  placeholder inputs: not checked by this report. An input file here that is all zero, with a header"
              " calling it a dummy, may be recomputed at a run's start: the values the run used are unknown unless its"
              " fulldata.gdx holds them"]
    L.append("  data sets here: this checkout's current ones are those input/info.txt names (the run's: its own"
             " info.txt, or `input:` in its config.yml); archives (.tgz) lying in input/ can be older ones")
    if st["run"]["gams"].get("state") not in HELD:
        L.append("  scripts: scripts/, start.R and output.R here are not shown to be the run's either: read what is in"
                 " the run folder (submit.R, config.yml), and call the rest unknown")
    elif st["run"]["gams"]["state"] != "head":
        L.append("  scripts: scripts/, start.R and output.R here may differ from the run's: this report does not compare"
                 " them (command 2 of rules/run_provenance.md does)")
    return L


def row_text(r: dict) -> str:
    pin = r.get("pin_version") or "-"
    if r.get("pin_unknown"):
        pin += ", of unknown source"
    if r.get("pin_local"):
        pin += (f", a local build at {r['pin_local_url']}" if r.get("pin_local_url") else
                ", a local build from a folder not recorded")
        if r.get("pin_local_sha"):
            pin += f" with a recorded commit {r['pin_local_sha']} (uncommitted changes possible)"
    shown = "not counted" if r.get("not_counted") else r["verdict"]
    txt = f"  {shown:13s} {r['package']:14s} pin {pin} ({r.get('pin_source')}) | clone {r.get('clone_version') or '-'}"
    if r.get("no_library"):         # nothing installed to compare: say so, and what the clone is
        txt = (f"  {r['verdict']:13s} {r['package']:14s} pin - (no installed {r['package']}: the model root has no renv"
               f" library to compare against) | clone {r.get('clone_version') or '-'}"
               + (f", at {r['lock_pin']}, so cite it as that version" if r.get("lock_pin") else ""))
    if r["verdict"] == "MISMATCH" and r.get("fallback"):
        txt += " (recorded fallback)"
    if r.get("other_writers"):
        txt += " | report writer " + ", ".join(m4_text(c) for c in r["other_writers"])
    if r.get("m4_use") and r.get("clone_version"):
        txt += f" | for magpie4's reports: {r['m4_use']['text']}"
    return txt


def _and_words(xs: list[str]) -> str:
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def render(st: dict, run: Path | None = None, full: bool = True) -> str:
    """The report: the run lines, the summary, the rows and the dated lockfiles, then the legend (`full`), or the short
    "what to do" lines and a line naming --full (the command's default); with a run, the key rules after either."""
    L = run_lines(st) if st.get("run") else []
    aside = st.get("not_counted") or []
    L.append(f"package pins ({st['context']}): {st['n'] - st['n_not_matching']} of {st['n']} clones match their pin"
             + (" (the run's records: for a preprocessing package, the version that made the run's input data; for magpie4,"
                " the run's renv.lock)" if st.get("run") else "")
             + (f" ({_and_words(aside)} not counted: see {'its row' if len(aside) == 1 else 'their rows'})"
                if aside else ""))
    if not st["preprocessing_lock_present"]:
        L.append("  no input/renv.lock: the input data is not downloaded, so the preprocessing versions are unknown")
    unknown = [r for r in st["rows"] if r["verdict"] == "UNKNOWN"]
    listed = [r for r in st["rows"] if r["verdict"] not in ("match", "UNKNOWN") or r.get("not_counted")]
    plain = lambda r: not any(r.get(k) for k in ("not_counted", "no_library", "fallback", "other_writers",   # noqa: E731
                                                 "pin_unknown", "pin_local")) and not (r.get("m4_use") and r.get("clone_version"))
    groups: dict[tuple, list[dict]] = {}
    for r in listed:                                   # the default output: one line per verdict and pin source
        groups.setdefault((r["verdict"], r.get("pin_source")) if not full and plain(r) else (id(r),), []).append(r)
    for g in groups.values():
        if len(g) == 1:
            L.append(row_text(g[0]))
        else:
            L.append(f"  {g[0]['verdict']} ({g[0].get('pin_source')}) " + "; ".join(
                f"{r['package']} pin {r.get('pin_version') or '-'} | clone {r.get('clone_version') or '-'}" for r in g))
    if unknown:
        L.append(f"  {'UNKNOWN':13s} " + ", ".join(f"{r['package']} (clone {r.get('clone_version') or '-'}"
                                                 + (f"; for magpie4's reports: {r['m4_use']['text']}"
                                                    if r.get("m4_use") and r.get("clone_version") else "") + ")"
                                                 for r in unknown)
                 + f": {unknown[0]['pin_source']}")
    w0 = ((st.get("run") or {}).get("stats") or {}).get("timeOutputStart")
    w1 = ((st.get("run") or {}).get("stats") or {}).get("timeOutputEnd")
    for d in st.get("dated_lockfiles") or []:
        line = f"  dated lockfile {d['date']}: scripts {', '.join(d['scripts'])} | magpie4 {d['magpie4'] or '-'}"
        if d.get("magpie4_local"):
            line += " (local build)"
        elif d.get("magpie4_unknown"):
            line += " (of unknown source)"
        if d.get("magpie4_unreadable"):     # read_error, it names no magpie4, or it records no magpie4 version
            line += f" ({d['magpie4_unreadable']})"
        line += f" ({d['file']})"
        line += {"agree": "; time: its file time, which its name agrees with",
                 "zone": (f"; time: its file time, {when(d.get('time'))}; its name, read in this machine's time zone,"
                          f" is {((dated_time(d['date'])[0] or 0) - (d.get('mtime') or 0)) / 3600:+.2f} h from it: written"
                          " in another time zone"),
                 "name": (f"; time: its name, read in this machine's time zone, since its file time"
                          f" ({when(d.get('mtime'))}) is not when it was written (a copy that did not keep it?): uncertain"
                          " by up to a day, the writing machine's time-zone offset"),
                 "unparsed": "; time: unknown (the name's date does not parse)"}.get(d.get("basis"), "")
        inw = in_window(d, w0, w1) if w0 is not None and w1 is not None else False
        if inw:
            line += ": dated inside the run-end output window, so the run-end output step wrote it"
        elif inw is None:
            line += ": whether it was written inside the run-end output window is not known (its time is uncertain)"
        L.append(line)
    L.extend(legend(st, run) + key_rules(st, run) if full else short_legend(st, run))
    return "\n".join(L)

# ---- --locate: where a module file, a realization or a symbol sits in a finished run's full.gms ----

MARKER = re.compile(r'^\*\$.*?\$?(?:bat)?include\s+"?(?:\./)?([^"\s]+)"?.*?\s(DONE!|CONDITION WAS NEGATIVE!)\s*$', re.I)
MARK_END = re.compile(r"\s(?:DONE!|CONDITION WAS NEGATIVE!)\s*$", re.I)
INCLUDE_PATH = re.compile(r'^\s*\$(?:if\w*\s.*?\$)?(?:bat)?include\s+"?(?:\./)?([^"\s]+)', re.I)

# The citation rule, stated word for word (wrapping aside) in the usage text above, rules/run_provenance.md and the hub's
# --locate paragraph (AGENT.md); the self-test fails when one of them drifts.
LOCATE_RULE_TEXT = ("cite `full.gms:N`; name a module file beside a full.gms line only where the line's label is"
                    " `file:line` alone (that file's line at the run's commit: say \"at the run's commit\" where the"
                    " symbol's line says this checkout changed the file since) or the line lies in the file's own lines,"
                    " the `full.gms:a-b, ...` list that follows its name on a line that says `name beside: yes` (--all"
                    " prints the whole list; say \"at the run's commit\" where that line says the file changed or was"
                    " deleted since the run's commit); cite the module file alone only where its line says `cite alone:"
                    " yes`; otherwise `full.gms:N` alone")
LOCATE_RULE = "rule: " + LOCATE_RULE_TEXT
# Every part of a --locate line (split at '; ' outside parentheses), as a pattern, with the phrases of
# rules/run_provenance.md that define it (none: a message that bears on no citation). The self-test fails when it
# prints a part no pattern matches, or when a phrase named here is missing from that file.
_F, _NL = r"[\w./%-]+", r"\d+(?:, \d+)*"
_SP = r"\d+(?:-\d+)?(?:, \d+(?:-\d+)?)*"
_NEST = r"(?: \(nested includes: its own lines only\))?"
_TO = r"\d+(?: to \d+)?(?:, \d+(?: to \d+)?)*"
PHRASES: list[tuple[tuple[str, ...], str]] = [
    (("`full.gms:a-b, c, ...`", "`and N more segment(s)`", "`(N inclusions)`"),
     rf"full\.gms:{_SP}(?:, and \d+ more segment\(s\))?(?: \(\d+ inclusions\))?"),
    (("`container, its own lines`",), rf"container, its own lines full\.gms:{_SP}(?:, and \d+ more segment\(s\))?"
                                      r"(?: \(\d+ inclusions\))?"),
    (("`no line found in place`",), r"(?:container, its own lines )?no line found in place(?: \(\d+ inclusions\))?"),
    (("`included at full.gms:N (its include marker)`", "`with no lines of its own (empty at the run's commit)`",
      "the root model file starts at full.gms:3"),
     rf"(?:included at full\.gms:{_NL}(?:, and \d+ more)? \(its include marker\)|starts at full\.gms:\d+) with no lines"
     r" of its own \(empty at the run's commit\)"),
    (("`included at full.gms:N (its include marker)`", "`empty at the run's commit; not confirmed`",
      "the root model file starts at full.gms:3"),
     rf"(?:included at full\.gms:{_NL}(?:, and \d+ more)? \(its include marker\)|starts at full\.gms:\d+), empty at the"
     r" run's commit"),
    (("`included at full.gms:N (its include marker)`",), rf"included at full\.gms:{_NL}(?:, and \d+ more)? \(its include"
                                                         r" marker\)"),
    (("`data file: its end is not established`",), r"data file: its end is not established"),
    (("`starts at full.gms:N (its end is not known: ...)`",),
     rf"starts at full\.gms:{_NL}(?:, and \d+ more)? \(its end is not known: .+\)"),
    (("`not included (CONDITION WAS NEGATIVE)`",),
     rf"full\.gms:{_NL} not included \(CONDITION WAS NEGATIVE(?:, and \d+ more)?\): the run did not include it"),
    (("`not included by this run`",),
     rf"not included by this run \(no include marker in full\.gms(?:, and the run's root model file is {_F})?\)"),
    ((), r"the file is (?:in this checkout|at the run's commit|in this checkout and at the run's commit)"),
    ((), r"no such file in this checkout(?: or at the run's commit)?: give a path from the model root \(modules/\.\.\.,"
         r" core/\.\.\.\)"),
    (("`no include marker in full.gms, and the run's root model file is not known (...): it may be this file`",),
     r"no include marker in full\.gms, and the run's root model file is not known \(.+\): it may be this file, which"
     r" full\.gms would begin with"),
    (("it may be this file", "has no lines established"), r"its lines are not established"),
    (("`name beside: yes`",), r"name beside: (?:yes|no)"),
    (("`cite alone: yes`",), r"cite alone: (?:yes|no)"),
    (("`confirmed`", "`(nested includes: its own lines only)`"), r"confirmed" + _NEST),
    (("`not confirmed; the run's text differs from the file at the run's commit at full.gms:N`",
      "`empty at the run's commit; not confirmed`"), r"not confirmed"),
    (("`where it ends`",), r"not confirmed \(where it ends is not established\)" + _NEST),
    (("`where it resumes after a file it includes`",),
     r"not confirmed \(where it resumes after a file it includes is not established\)" + _NEST),
    (("`its next lines ... occur twice`",), r"not confirmed \(its next lines after a file it includes occur twice from"
                                            r" full\.gms:\d+: its lines from there are not established\)" + _NEST),
    (("`the run's text differs ... from full.gms:N`", "its lines from there are not established"),
     r"not confirmed \(the run's text differs from the file at the run's commit from full\.gms:\d+(?:: its lines from"
     r" there are not established)?\)"),
    (("`its last committed line(s) are not there`",), r"not confirmed \(the run's text differs from the file at the"
                                                      r" run's commit from full\.gms:\d+: its last committed line\(s\)"
                                                      r" are not there\)"),
    (("`not confirmed; the run's text differs from the file at the run's commit at full.gms:N`",
      "`between lines found in place`", "`lines it gained after a file it includes`", "`and K more line(s)`"),
     rf"the run's text differs from the file at the run's commit at full\.gms:(?:\d+(?: and \d+ more line\(s\))?|{_NL})"
     r" \((?:between lines found in place|lines it gained after a file it includes|between lines found in place, and"
     r" lines it gained after a file it includes)\)"),
    (("`a file the start scripts rewrite: cite full.gms`",), r"a file the start scripts rewrite: cite full\.gms"),
    (("`full.gms lines a to b (between its last line found and its including file's next line) not established`",),
     rf"full\.gms lines? {_TO}(?:, and \d+ more)? \(between its last line found and its including file's next line\)"
     r" not established: its own lines, its includes' or its including file's \(a change at the run's start\)"),
    (("`full.gms lines a to b (after a file it includes, before its own next line found) not established`",),
     rf"full\.gms lines? {_TO}(?:, and \d+ more)? \(after a file it includes, before its own next line found\) not"
     r" established: its own lines or that file's \(a change at the run's start\)"),
    (("`could not read <file> (partial clone, offline)`",), rf"could not read {_F} \(partial clone, offline\)"),
    (("`its include <file>: ...`",), rf"its include {_F}: .+"),
    (("`whether it changed since: could not read the committed file (partial clone, offline)`",),
     r"whether it changed since: could not read the committed file \(partial clone, offline\)"),
    (("`the run's start status could not be read`",), r"the run's start status could not be read"),
    (("`changed at the run's start`",), r"changed at the run's start"),
    (("`not in this checkout (deleted since the run's commit)`",), r"not in this checkout \(deleted since the run's"
                                                                   r" commit\)"),
    (("`changed since the run's commit`",), r"changed since the run's commit"),
    (("`unchanged since the run's commit`", "`(file line = full.gms line - K)`"),
     r"unchanged since the run's commit(?: \(file line = full\.gms line - \d+\))?"),
    (("`no file of this spelling in full.gms (paths are case-sensitive)`",),
     r"no file of this spelling in full\.gms \(paths are case-sensitive\)"),
    ((), rf"the run includes {_F}"),
    ((), r"\d+ files the run includes have this name(?: in another case)?"),
    ((), r"name one by its path: .+"),
    ((), r"no name: give a module file, a module \(NN_name\), a realization \(NN_name/<realization>\) or a symbol"),
    ((), r"the modules folder: name a module \(NN_name\), a realization \(NN_name/<realization>\) or a file"),
    ((), rf"no included file under {_F}/ in full\.gms"),
    ((), r"and \d+ more included file\(s\), not shown: .+ \(name one\)"),
    ((), r"not a symbol name \(a GAMS name: letters, digits and underscores, an attribute as in vm_land\.fx\) and no"
         r" file the run includes"),
    ((), r"full\.gms was not searched for it"),
    (("`declared full.gms:N`", "`(after a comma in a declaration's text, which GAMS reads as a new name)`"),
     r"declared full\.gms:\d+(?: \(after a comma in a declaration's text, which GAMS reads as a new name\))?"),
    (("`declaration not checked (...)`",),
     r"declaration not checked \((?:full\.gms:\d+ has it after a comma in a declaration's text, which GAMS reads as a"
     r" new name|full\.gms:\d+ is a dollar-control line that may declare it|full\.gms turns on end-of-line or in-line"
     r" comments, which this reader does not follow|full\.gms:\d+ reads like a declaration line, outside any"
     r" declaration statement|full\.gms:\d+ lists it in a scalar statement's / \.\.\. / list, which holds one value|"
     r"full\.gms:\d+ changes the dollar-control character \(\$dollar\), which this reader does not follow)\)"),
    (("`declaration not checked (...)`", "`is inside conditional compilation`"),
     r"declaration not checked \(full\.gms:\d+ is inside conditional compilation: (?:between \$ifthen at full\.gms:\d+"
     r" and its \$endif at full\.gms:\d+|after \$ifthen at full\.gms:\d+, which has no \$endif|after \$goto at"
     r" full\.gms:\d+, (?:before its \$label at full\.gms:\d+|up to a \$label it may name)|after \$(?:exit|stop|"
     r"terminate|abort) at full\.gms:\d+|between a conditional \$(?:ontext|onecho|onembeddedcode|onput) at full\.gms:\d+"
     r" and its \$off\w+ at full\.gms:\d+|after a conditional \$(?:ontext|onecho|onembeddedcode|onput) at full\.gms:\d+,"
     r" which has no \$off\w+)\)"),
    (("`no declaration line found`", "set element", "`$setglobal` switch"),
     rf"no declaration line found(?: \((?:full\.gms:\d+ lists it: (?:an element of set \w+|in the / \.\.\. / list of"
     rf" \w+ \w+|in a / \.\.\. / list), not a declaration|a \$setglobal switch, not a declaration: set at full\.gms:"
     rf"{_NL}(?:, and \d+ more)?)\))?"),
    (("`no declaration line found`", "an attribute such as `vm_land.fx`"),
     r"no declaration line found \(an attribute of \w+, (?:which is declared at full\.gms:\d+|whose declaration is not"
     r" checked: .+|for which no declaration line is found)\)"),
    (("a number without one has the label before it",), r"\d+ line\(s\): .+"),
    (("`on include markers`",), rf"on include markers \(the include lines of the files that include them\): full\.gms:"
                                rf"{_NL}(?:, and \d+ more)?"),
    (("`the file lines in its labels are at the run's commit, and this checkout changed <file> since`",),
     r"the file lines in its labels are at the run's commit, and this checkout changed .+ since"),
    (("`whether this checkout changed <file> since is not known`",),
     r"whether this checkout changed .+ since is not known"),
    (("`its includes nest more than N deep`",),
     r"its includes nest more than \d+ deep at full\.gms:\d+ \(a file that includes itself\?\): this tool compares"
     r" nothing in it"),
    (("`its includes nest more than N deep`",), r"cite full\.gms:N alone"),
    (("`not in a file this tool read`",), r"not in a file this tool read: the run's root model file, which may hold it,"
                                          r" is not known \(.+\)"),
    (("`not in the committed code`",),
     r"not in the committed code: from a data file or a file changed at the run's start \((?:the run's start status"
     r" could not be read|changed at the start and included above full\.gms:\d+, nearest first: .+|no file changed at"
     r" the start is included above it)\)"),
    ((), r"not found in full\.gms \(case-insensitive whole word\)"),
    ((), r"\w+ is also a realization: name it as .+"),
]
# the label in parentheses after a symbol line's number, with its definition in rules/run_provenance.md
LABELS: list[tuple[str, str]] = [
    ("`file:line`", rf"{_F}:\d+"),
    ("`only in file:N, not confirmed here`", rf"only in {_F}:\d+(?:,\d+)*(?:, and \d+ more)?, not confirmed here"),
    ("`in N committed files: ...`", rf"in \d+ committed files: {_F}:\d+(?:, {_F}:\d+)*(?:, and \d+ more)?"),
    ("`file:line, its text differs from the committed line`", rf"{_F}:\d+, its text differs from the committed line"),
    ("`file, text of its committed line N, not confirmed here`", rf"{_F}, text of its committed line \d+, not confirmed"
                                                                 r" here"),
    ("`file, not at one committed line`", rf"{_F}, not at one committed line"),
    ("`file, not in its committed text`", rf"{_F}, not in its committed text"),
    ("`not in the committed code`", r"not in the committed code"),
    ("`file not confirmed (committed text unknown)`", r"file not confirmed \(committed text unknown\)"),
    ("`not in a file this tool read`", r"not in a file this tool read"),
]
YES_YES, YES_NO, NO_NO = "; name beside: yes; cite alone: yes", "; name beside: yes; cite alone: no", \
    "; name beside: no; cite alone: no"
INPUT_REWRITE = re.compile(r"^modules/[^/]+/[^/]+/input\.gms$")   # with the root model file, what manipulateConfig rewrites
REWRITES = "; a file the start scripts rewrite: cite full.gms"   # a class of file, whether or not this run's text differs


def exact_file(root: Path, path: str) -> bool:
    """Whether the checkout holds `path` with exactly this spelling (a case-insensitive file system finds any case)."""
    q = root
    for part in Path(path).parts:
        try:
            if part not in os.listdir(q):
                return False
        except OSError:
            return False
        q = q / part
    return q.is_file()


def committed(root: Path, rev: str, path: str) -> bytes | None:
    """The file at the run's commit, as the hub's content test reads it (`cat-file --filters`, lazy fetch off); None
    when git cannot read it (not at that commit, or a partial clone offline)."""
    try:
        p = subprocess.run(["git", "--no-optional-locks", "-C", str(root), "cat-file", "--filters", f"{rev}:./{path}"],
                           capture_output=True, env=git_env())
    except FileNotFoundError:
        return None
    return p.stdout if p.returncode == 0 else None


def text_lines(s: str) -> list[str]:
    """Lines as `grep -n` counts them: split on newlines only (`splitlines()` also splits on form feeds and other
    separators inside a line, which would shift every later line number)."""
    t = s.split("\n")
    if t and t[-1] == "":
        t.pop()
    return t


def file_lines(b: bytes) -> list[str]:
    return text_lines(b.decode("utf-8", errors="replace"))


UNREAD = "could not read the committed file (partial clone, offline)"
HEDGE = "file not confirmed (committed text unknown)"      # a symbol line's label where no committed text can tell the file


def committed_texts(root: Path, rev: str | None, paths: set[str]) -> tuple[dict[str, list[str] | None], dict[str, str]]:
    """The lines of each .gms file in `paths` at the run's commit (one `ls-tree`, one `cat-file --batch`, lazy fetch
    off), and, for each file without them, why: not in the run's commit, or git could not read it (a blob a partial
    clone lacks offline: never to be taken for a difference)."""
    out: dict[str, list[str] | None] = {p: None for p in paths}
    why: dict[str, str] = {p: UNREAD for p in paths}
    if not rev or not paths:
        return out, why
    tops = sorted({p.split("/", 1)[0] for p in paths})   # every folder an included file is in, not only modules/ and core/
    tree = git_out(root, "-c", "core.quotePath=false", "ls-tree", "-r", rev, "--", *tops)
    blobs = {}                                         # paths relative to the model root, also inside a larger repository
    for ln in (tree or "").splitlines():
        meta, _, path = ln.partition("\t")
        if meta.split()[1:2] == ["blob"]:
            blobs[path] = meta.split()[2]
    if tree is not None:
        why.update({p: "not in the run's commit" for p in paths if p not in blobs})
    want = [(p, blobs[p]) for p in sorted(paths) if p in blobs]
    if not want:
        return out, why
    try:
        r = subprocess.run(["git", "--no-optional-locks", "-C", str(root), "cat-file", "--batch"], capture_output=True,
                           input="".join(f"{sha}\n" for _, sha in want).encode(), env=git_env())
    except FileNotFoundError:
        return out, why
    data, k = r.stdout, 0
    for p, sha in want:
        nl = data.find(b"\n", k)
        if nl < 0:
            break
        head = data[k:nl].split()
        k = nl + 1
        if len(head) == 3 and head[1] == b"blob":
            size = int(head[2])
            out[p] = file_lines(data[k:k + size])
            why.pop(p, None)
            k += size + 1
    return out, why


MERGED = "* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####"   # full.gms's first line (gms R/singleGAMSfile.R)


def include_pattern(src: str) -> re.Pattern | None:
    """The paths an include line includes, as a pattern (a `%name%` in its path matches anything); None for a line that
    is not an include line."""
    m = INCLUDE_PATH.match(src)
    return re.compile(".*".join(re.escape(x) for x in re.split(r"%[^%]*%", m.group(1)))) if m else None


class Inclusion:
    """One inclusion of a file in full.gms (its DONE marker at line `marker`; 0 for main.gms, which full.gms begins
    with), as far as comparison with the file at the run's commit establishes it. A line is the file's when it
    equals the file's next line in place; a line whose text differs counts as the file's only inside one stretch of the
    file's lines (no include line in it) whose first line and the line after it are found in place (`subs`); lines
    after its last line found, before its unchanged including file's next line, with no include marker among them, are
    its own too (`extra`); lines after a file it includes that was unchanged at the run's start and found whole, before
    its own next line, are its own (`ins`). Where its comparison stops, nothing further is claimed (`failed`, `bad`),
    and the lines before it only up to the last one whose text is at one line of the file."""
    __slots__ = ("path", "marker", "known", "own", "exact", "fline", "subs", "failed", "bad", "end", "tail", "after",
                 "extra", "kids", "diff", "ins", "gaps", "dgaps", "cut", "amb", "closed")

    def __init__(self, path: str, marker: int, known: bool):
        self.path, self.marker, self.known = path, marker, known
        self.own: list[int] = []            # its own lines found in place (and its include markers), in order
        self.exact: dict[int, int] = {}     # full.gms line -> its line in the file at the commit, where the text is equal
        self.fline: dict[int, int] = {}     # full.gms line -> the file's line at that place, for every own line
        self.subs: list[int] = []           # own lines whose text differs from the committed line at that place
        self.failed = False                 # the comparison stopped before the file's end
        self.bad: int | None = None         # its first line not established after the lines it found
        self.diff: int | None = None        # the first line where the run's text is not the committed text in place
        self.end: int | None = None         # the last line of its region (its own lines and its includes'), when established
        self.tail: Inclusion | None = None  # the inclusion it ends with when that one's end is not established
        self.after: tuple[int, int] | None = None   # lines after its last established line, before its parent resumes
        self.extra: list[int] = []          # of those, lines that are its own: a .gms file whose committed text is known,
                                            # its including file unchanged at the run's start, no include marker between
        self.kids: list[str] = []           # .gms files it includes whose committed text is unknown
        self.ins: list[int] = []            # its own lines after a file it includes (unchanged at the start, found
                                            # whole), before its next line found: lines it gained at the run's start
        self.gaps: list[tuple[int, int]] = []   # lines after a file it includes, before its next line found, whose
                                                # file is not established (it may have changed at the run's start)
        self.dgaps: list[tuple[int, int]] = []  # the same after a data file (the data's lines, or its own)
        self.cut = False                    # its last committed lines are its including file's next lines, not its own
        self.amb = False                    # it stopped where its next lines occur twice after a file it includes
        self.closed = False                 # its including file's next lines were found after it

    def last(self) -> int:
        """Its last established line (of its own or of a file it includes)."""
        if self.end is not None:
            return self.end
        if self.failed and self.bad is not None:
            return self.bad - 1
        if self.tail is not None:
            return self.tail.last()
        return self.own[-1] if self.own else self.marker


class TooDeep(Exception):
    """Includes nested deeper than the comparison follows (a file that includes itself)."""


DEPTH = 100                                            # the deepest nesting of includes compared (MAgPIE nests 3 deep)


class Aligner:
    """The run's full.gms against the files at the run's commit: every inclusion of a .gms file whose committed text is
    known is compared line by line from its include marker (`verify`). After a file it includes, the including file
    resumes at the first place from the end of that file's comparison where its next lines are found in place, searched
    no further than a data file's first marker, or a marker of the file itself, of a file including it or of a file
    that one of those includes. `changed` (path -> True, False or None for unknown) says whether the run's start had
    changed a file. `root` is the run's root model file, which full.gms begins with (None: not known, and then no
    comparison starts at full.gms's first line)."""

    def __init__(self, full: list[str], texts: dict[str, list[str] | None], changed, root: str | None = "main.gms"):
        self.root = root
        self.N = len(full)
        self.norm = [x.rstrip() for x in full]
        self.mk: dict[int, tuple[str, bool]] = {}
        self.msrc: dict[int, str] = {}      # a marker's include line as the including file has it (the marker is
        for n, ln in enumerate(full, 1):    # `*` + that line + ` DONE!` or ` CONDITION WAS NEGATIVE!`)
            if ln.startswith("*$"):
                m = MARKER.match(ln)
                if m:
                    self.mk[n] = (m.group(1), m.group(2) == "DONE!")
                    self.msrc[n] = MARK_END.sub("", ln[1:]).rstrip()
        self.L = {p: [x.rstrip() for x in t] for p, t in texts.items() if t is not None}
        self.pat = {p: [include_pattern(x) for x in t] for p, t in self.L.items()}
        self.changed = changed
        paths = {v[0] for v in self.mk.values()} | ({root} if root else set())
        self.kidsof: dict[str, set[str]] = {}
        for p, pats in self.pat.items():
            self.kidsof[p] = {c for c in paths for r in pats if r is not None and r.fullmatch(c)}
        self.parents: dict[str, set[str]] = {}
        for p, cs in self.kidsof.items():
            for c in cs:
                self.parents.setdefault(c, set()).add(p)
        self._stops: dict[str, set[str]] = {}
        self._desc: dict[str, set[str]] = {}
        self._once: dict[str, set[str]] = {}
        self._lines: dict[str, set[str]] = {}
        self.memo: dict[int, Inclusion] = {}
        self.depth = 0

    def once(self, path: str) -> set[str]:
        """The non-blank lines that occur once in the file at the commit."""
        if path not in self._once:
            c: dict[str, int] = {}
            for t in self.L[path]:
                c[t] = c.get(t, 0) + 1
            self._once[path] = {t for t, v in c.items() if v == 1 and t.strip()}
        return self._once[path]

    def lines_of(self, path: str) -> set[str]:
        """Every line of the file at the commit."""
        if path not in self._lines:
            self._lines[path] = set(self.L[path])
        return self._lines[path]

    def stops(self, path: str) -> set[str]:
        """Markers that end a search for `path`'s next lines: the file itself, its including files, and what they include
        (other than the file's own includes)."""
        if path not in self._stops:
            anc, todo = set(), [path]
            while todo:
                for a in self.parents.get(todo.pop(), ()):
                    if a not in anc:
                        anc.add(a)
                        todo.append(a)
            s = {path} | anc
            for a in anc:
                s |= self.kidsof.get(a, set())
            self._stops[path] = s - self.kidsof.get(path, set())
        return self._stops[path]

    def desc(self, path: str) -> set[str]:
        """The files `path` includes at the run's commit, and what those include (data files too), itself excepted."""
        if path not in self._desc:
            s, todo = set(), [path]
            while todo:
                for c in self.kidsof.get(todo.pop(), ()):
                    if c not in s:
                        s.add(c)
                        todo.append(c)
            self._desc[path] = s - {path}
        return self._desc[path]

    def elem(self, q: int, path: str, i: int) -> bool:
        """Whether full.gms line q is the file's include line i in place: its include marker (the marker's text is the
        include line's, its arguments and condition included), or the line itself, unexpanded."""
        if q > self.N:
            return False
        if q in self.mk:
            return self.msrc[q] == self.L[path][i]
        return self.norm[q - 1] == self.L[path][i]

    def src(self, q: int) -> str:
        """full.gms line q as the file that holds it has it: an include marker's include line, else the line (rstrip)."""
        return self.msrc.get(q, self.norm[q - 1])

    def overlap(self, y: Inclusion, path: str, k: int, j: int) -> int:
        """How many of the last lines found of inclusion y (which ends at its own last line) are also the next lines k..
        of its including file `path`: a file that lost its last lines at the run's start leaves its including file's
        equal lines in their place."""
        if y.failed or y.tail is not None or y.end is None or not y.own:
            return 0
        q0, d = y.end + 1, 0
        while d < j - k and q0 - d - 1 in y.exact and q0 - d - 1 not in self.mk:
            d += 1
        for e in range(d, 0, -1):
            if [self.norm[q - 1] for q in range(q0 - e, q0)] == self.L[path][k:k + e]:
                return e
        return 0

    def trim(self, y: Inclusion, q: int) -> None:
        """Take inclusion y's lines from full.gms line q on away from it (they are not established as its own)."""
        y.own = [n for n in y.own if n < q]
        for d in (y.exact, y.fline):
            for n in [n for n in d if n >= q]:
                del d[n]
        y.end = q - 1

    def run_at(self, s: int, path: str, k: int, j: int) -> tuple[bool, list[int], int | None]:
        """The file's lines k..j-1 (no include line among them) at full.gms lines s.., followed by include line j (when
        j is not the file's end): (found, the lines that differ, where it fails). Lines that differ are accepted only
        between found lines: before include line j found right after them, or, at the file's end, before two equal
        non-blank lines; never an include marker, at most half the lines, and only when none of them is a line of the
        file at the commit (a line moved, swapped or copied within the file is not a rewritten value)."""
        L, r, mism = self.L[path], j - k, []
        for i in range(r):
            q = s + i
            if q > self.N:                               # past full.gms's end: it fails at its first line that differs
                return False, [], (mism[0] if mism else q)
            if q in self.mk or self.norm[q - 1] != L[k + i]:
                mism.append(q)
        if not mism:
            if j == len(L) or self.elem(s + r, path, j):
                return True, [], None
            return False, [], s + r
        fail = (False, [], mism[0])
        if any(q in self.mk for q in mism) or 2 * len(mism) > r:
            return fail
        if any(self.norm[q - 1] in self.lines_of(path) for q in mism):
            return fail
        if j < len(L):
            return (True, mism, None) if self.elem(s + r, path, j) else fail
        tail = sum(1 for q in range(mism[-1] + 1, s + r) if self.norm[q - 1])
        return (True, mism, None) if tail >= 2 else fail

    def candidates(self, q0: int, path: str, k: int, j: int, data: bool):
        """Where the file's lines k.. may resume after a file it includes: lines from q0 on where its next line is found."""
        L, stops = self.L[path], self.stops(path)
        for q in range(q0, self.N + 1):
            mk = self.mk.get(q)
            if j > k:
                if mk is None and self.norm[q - 1] == L[k]:
                    yield q
            elif self.elem(q, path, j):
                yield q
            if mk is not None and (data or mk[0] in stops):
                return

    def verify(self, m: int, path: str) -> Inclusion:
        """The inclusion whose include marker is full.gms line m (0: main.gms)."""
        got = self.memo.get(m)
        if got is not None:
            return got
        if self.depth >= DEPTH:
            raise TooDeep(m)
        self.depth += 1
        try:
            return self._verify(m, path)
        finally:
            self.depth -= 1

    def _verify(self, m: int, path: str) -> Inclusion:
        L = self.L.get(path)
        inc = Inclusion(path, m, L is not None)
        self.memo[m] = inc
        if L is None:
            return inc
        pats = self.pat[path]
        p, k, pending = m + 1, 0, None
        if m == 0 and self.norm[:2] == [MERGED, ""]:     # gms::singleGAMSfile's two header lines precede main.gms
            p = 3
        while True:
            j = k
            while j < len(L) and pats[j] is None:
                j += 1
            hold = None
            if pending is None:
                ok, subs, bad = self.run_at(p, path, k, j)
            else:
                y = pending
                q0 = y.last() + 1
                grew, t = False, y                       # it, or a file it ends with, is data or may have changed at
                while t is not None:                     # the run's start
                    grew, t = grew or not t.known or self.changed(t.path) is not False, t.tail
                back = self.overlap(y, path, k, j) if grew else 0
                found = None
                for q in self.candidates(q0 - back, path, k, j, not y.path.endswith(".gms")):
                    okq, sq, _ = self.run_at(q, path, k, j)
                    if okq:
                        found = (q, sq)
                        break
                twice = False                            # its next lines found twice before a marker (other than
                if found and (grew or self.changed(path) is not False) and j > k:   # one of what that file includes):
                    kin = self.desc(y.path)              # a copy the file it includes gained, or lines it lost itself
                                                         # while a file including it has them later (not established)
                    for q in range(found[0] + 1, self.N + 1):
                        if q in self.mk and self.mk[q][0] not in kin:
                            break
                        if q not in self.mk and self.norm[q - 1] == L[k] and self.run_at(q, path, k, j)[0]:
                            twice = True
                            break
                if found and found[0] < q0 and self.changed(path) is not False:
                    twice = True                         # lost by the file it includes, or its own lines lost: unknown
                # its next lines right after the last line found of a file it includes, or anywhere after a file it
                # includes whose comparison stopped (its end not established), both of which may have changed at the
                # run's start: they may be lines that file gained (moved from it), so whose they are is not
                # established; it resumes after them
                hold = ((min(found[0], q0), found[0] + (j - k) - 1)
                        if found and not twice and (found[0] == q0 or self.unsettled(y)) and j > k and grew
                        and self.changed(path) is not False else None)
                if found and not twice:
                    ok, bad, (p, subs) = True, None, found
                    t = y
                    while t is not None:                 # where it ends is checked by its including file
                        t.closed, t = True, t.tail
                    if p < q0:                           # the file it includes lost its last lines: these are its own
                        self.trim(y, p)
                        y.cut = True
                else:
                    ok, subs, bad = False, [], q0 - back
                    inc.amb = bool(found)
                    if back:                             # whether its last lines are its own is not established
                        self.trim(y, q0 - back)
                        y.after = (q0 - back, q0 - 1)
                if hold is not None:
                    (inc.gaps if y.known else inc.dgaps).append(hold)
                    t = y
                    while t is not None:
                        t.after, t = hold, t.tail
                if ok and hold is None and p - 1 > y.last():
                    a = (y.last() + 1, p - 1)
                    nomark = not any(q in self.mk for q in range(a[0], a[1] + 1))
                    if (y.known and y.tail is None and self.changed(path) is False and not inc.subs and nomark):
                        y.extra = list(range(a[0], a[1] + 1))      # bracketed by its unchanged including file: its own
                        y.own += y.extra
                    elif (y.known and y.tail is None and not y.failed and y.end is not None and nomark and not y.subs
                          and not y.ins and not y.cut and self.changed(y.path) is False):
                        inc.ins += list(range(a[0], a[1] + 1))     # after a file unchanged at the start and found
                        inc.own += list(range(a[0], a[1] + 1))     # whole: lines its including file gained
                        a = None
                    elif self.changed(path) is not False:          # its own lines, or the included file's
                        (inc.gaps if y.known else inc.dgaps).append(a)
                    t = y
                    while t is not None and a is not None:         # the inclusion and the ones it ends with
                        t.after = a
                        t = t.tail
            if not ok:
                if pending is None:                      # the lines before the first difference are the file's, up
                    once = self.once(path)               # to the last that only one line of the file has (a blank or
                    eq = p                               # repeated line there can be the next file's, or a later line
                    while eq < bad and eq not in self.mk and self.norm[eq - 1] == L[k + eq - p]:      # moved up)
                        eq += 1
                    last = max((q for q in range(p, eq) if L[k + q - p] in once), default=p - 1)
                    for q in range(p, last + 1):
                        inc.own.append(q)
                        inc.exact[q] = inc.fline[q] = k + q - p + 1
                    inc.diff, bad = bad, last + 1
                else:
                    inc.tail = pending                   # where the file it includes ends is not known: claim nothing
                inc.failed, inc.bad = True, bad
                break
            if hold is None:
                for i in range(j - k):
                    inc.own.append(p + i)
                    inc.fline[p + i] = k + i + 1
                    if p + i not in subs:
                        inc.exact[p + i] = k + i + 1
                inc.subs += subs
            if j == len(L):
                inc.end = p + (j - k) - 1                # an empty file: its marker
                break
            e = p + (j - k)
            inc.own.append(e)
            inc.exact[e] = inc.fline[e] = j + 1
            k = j + 1
            mk = self.mk.get(e)
            pending = None
            if mk is not None and mk[1]:
                y = self.verify(e, mk[0])
                if y.known is False and mk[0].endswith(".gms"):
                    inc.kids.append(mk[0])
                pending = y                              # the file resumes where its next lines are found
                if k == len(L):                          # the file ends with this include
                    inc.tail = y
                    break
            else:
                p = e + 1
        return inc

    @staticmethod
    def unsettled(t: Inclusion | None) -> bool:
        """Whether where an inclusion ends is not established by its comparison: it, or a .gms file it ends with,
        stopped, or its committed text is not known (a data file it ends with is read as usual: its end is never
        compared)."""
        while t is not None:
            if t.failed or (not t.known and t.path.lower().endswith(".gms")):
                return True
            t = t.tail
        return False

    def all_done(self) -> None:
        """Every inclusion, from the root file down, and any not reached from it (below a file whose comparison stopped).
        An inclusion that may have changed at the run's start and ended at its last line (or at the end of what the
        include it ends with established), but after which no including file's next lines were found, has its end not
        established: the lines up to the next marker may be its own."""
        if self.root:
            self.verify(0, self.root)
        for n, (path, done) in sorted(self.mk.items()):
            if done:
                self.verify(n, path)
        for inc in self.memo.values():
            if (inc.marker and inc.known and not inc.closed and inc.after is None and not inc.failed and not inc.extra
                    and (inc.end is not None or inc.tail is not None) and inc.last() < self.N
                    and self.changed(inc.path) is not False):
                last = inc.last()
                q = last + 1
                while q < self.N and q not in self.mk:
                    q += 1
                inc.after = (last + 1, max(last + 1, q - 1 if q in self.mk else q))


def short(path: str) -> str:
    """A file label: the file's path from the model root, as the hub cites model files (`modules/...`)."""
    return path


NOREAD = "not in a file this tool read"   # a symbol line's label where the run's root file is not known


def line_labels(al: Aligner, unread: set[str], known: bool, hits: list[int], everything: bool = False,
                cut: list | None = None) -> dict[int, tuple[str, str]]:
    """Each symbol line's file, by its text (rstrip; an include marker by its include line) in the .gms files the run
    included (a DONE marker of the file above the line; the root file always), at the run's commit: (kind, label).
    `one`: at the place a file's comparison establishes, with its line in the file (also where other files hold the same
    text); `only`: in exactly one file, but not at a place its comparison establishes, so a file changed at the run's
    start (or one whose committed text is unknown) may hold it; `several`: in more than one file and at no established
    place, no pick; `changed`: a line of one file by that file's comparison (between its lines found in place) whose
    text differs from the committed line there, which decides over a match of its text elsewhere; `past`: a line of one
    file by its comparison, past its lines found or gained after a file it includes, where in the file not established
    (never `file:line`); `none`: in no committed file; `unknown`: the committed text is not known; `noroot`: in no file
    read, and the run's root file is not known. Lists of lines or files stop after three ("and N more") unless
    `everything`; `cut[0]` is set when one did."""
    if not known:
        return {n: ("unknown", HEDGE) for n in hits}

    def few(xs: list, k: int = 3) -> tuple[list, str]:
        if everything or len(xs) <= k:
            return xs, ""
        if cut is not None:
            cut[0] = True
        return xs[:k], f", and {len(xs) - k} more"
    want = {al.src(n) for n in hits}
    where: dict[str, list[tuple[str, int]]] = {}
    for p, L in al.L.items():
        for i, t in enumerate(L, 1):
            if t in want:
                where.setdefault(t, []).append((p, i))
    first = {al.root: 0} if al.root else {}
    for n, (p, done) in sorted(al.mk.items()):
        if done:
            first.setdefault(p, n)
    est: dict[int, tuple[str, int] | None] = {}
    sub: dict[int, tuple[str, int]] = {}
    ext: dict[int, str] = {}
    hit = set(hits)
    for inc in al.memo.values():
        for n, i in inc.exact.items():
            if n in hit:                                     # two comparisons placing one line apart: neither
                est[n] = (inc.path, i) if est.get(n, (inc.path, i)) == (inc.path, i) else None
        for n in inc.subs:
            if n in hit:
                sub[n] = (inc.path, inc.fline[n])
        for n in inc.extra + inc.ins:
            if n in hit:
                ext[n] = inc.path
    out = {}
    for n in hits:
        cands: dict[str, list[int]] = {}
        for p, i in where.get(al.src(n), []):
            if first.get(p, n) < n:
                cands.setdefault(p, []).append(i)
        dark = any(first.get(p, n) < n for p in unread)        # an included file whose committed text is unknown
        if n in sub:
            out[n] = ("changed", f"{short(sub[n][0])}:{sub[n][1]}, its text differs from the committed line")
        elif n in ext:                                       # the file's own line by its comparison, past its lines found:
            p, ls = ext[n], cands.get(ext[n], [])            # where in the file is not established, so never file:line
            out[n] = ("past", f"{short(p)}, " + (f"text of its committed line {ls[0]}, not confirmed here" if len(ls) == 1
                                                 else "not at one committed line" if ls else "not in its committed text"))
        elif est.get(n) is not None:                         # the place its file's comparison found (in one file or more)
            out[n] = ("one", f"{short(est[n][0])}:{est[n][1]}")
        elif len(cands) == 1:
            p, ls = next(iter(cands.items()))
            shown, tail = few(ls)
            out[n] = ("only", f"only in {short(p)}:" + ",".join(map(str, shown)) + tail + ", not confirmed here")
        elif cands:
            shown, tail = few(sorted(cands.items()))
            out[n] = ("several", f"in {len(cands)} committed files: "
                      + ", ".join(f"{short(p)}:{ls[0]}" for p, ls in shown) + tail)
        elif dark:
            out[n] = ("unknown", HEDGE)
        elif not al.root:
            out[n] = ("noroot", NOREAD)
        else:
            out[n] = ("none", "not in the committed code")
    return out


def label_files(kind: str, text: str) -> list[str] | None:
    """The committed files a symbol line's label names, paths from the model root (None: no file is known)."""
    if kind in ("one", "only"):
        return [text.removeprefix("only in ").split(":")[0]]
    if kind in ("changed", "past"):
        return [text.split(",")[0].split(":")[0]]
    if kind == "several":
        return [x.split(":")[0] for x in text.split(": ", 1)[1].split(", ") if not x.startswith("and ")]
    return None


DECL_KW = re.compile(r"^\s*(?:(?:positive|negative|free|binary|integer|nonnegative|sos[12]|semicont|semiint|singleton)"
                     r"\s+)?(variable|parameter|scalar|set|equation|table|acronym|model|file)s?(?![\w])", re.I)
ALIAS_KW = re.compile(r"^\s*alias(?=\s*\()", re.I)
TOKEN = re.compile(r'"[^"]*"?|\'[^\']*\'?|[A-Za-z_]\w*|[(),/;]|[^\s(),/;"\'A-Za-z_]+')
IDENT0 = re.compile(r"\s*([A-Za-z_]\w*)")
SPECIAL_LIST, SPECIAL_DECL = re.compile(r"[/;\"']"), re.compile(r"[/;\"'(,]")
BLOCKS = (("$ontext", "$offtext"), ("$onecho", "$offecho"), ("$onembeddedcode", "$offembeddedcode"), ("$onput", "$offput"))
ODD_COMMENTS = re.compile(r"^\$\s*(?:on)?(?:eolcom|inlinecom|inline)\b", re.I)
# conditional compilation: lines GAMS may not have compiled (a $ifthen block, a block a $if condition opens, a $goto's
# skip, the rest after $exit, $stop, $terminate or $abort)
CC_IF = re.compile(r"^\$\s*ifthen[ei]?(?:\.\w+)?(?![\w.])", re.I)
CC_END = re.compile(r"^\$\s*endif(?:\.\w+)?(?![\w.])", re.I)
CC_BLOCK = re.compile(r"^\$\s*if\w*\s.*?\$\s*(ontext|onecho|onembeddedcode|onput)", re.I)   # `$if ... $ontext`
CC_GOTO = re.compile(r"^\$\s*(?:(if\w*)\s.*?\$\s*)?goto\s+(\S+)", re.I)
CC_LABEL = re.compile(r"^\$\s*label\s+(\S+)", re.I)
CC_EXIT = re.compile(r"^\$\s*(?:(if\w*)\s.*?\$\s*)?(exit|stop|terminate|abort)(?:\.\w+)?(?![\w.])", re.I)
CC_DOLLAR = re.compile(r"^\$\s*(?:if\w*\s.*?\$\s*)?dollar(?![\w.])", re.I)
CC_SET = re.compile(r"^\$\s*(?:set|setglobal|setlocal|setenv)\s+(\w+)\s+(\S+)", re.I)
CC_SETNAME = re.compile(r"^\$\s*(?:if\w*\s.*?\$\s*)?(?:set|setglobal|setlocal|setenv|evalglobal|evallocal|eval|setargs|"
                        r"drop|dropglobal|droplocal|dropenv)\s+(\w+)", re.I)
CC_IFCOND = re.compile(r"^\$\s*if\w*\s", re.I)
# GAMS reserved words: after a comma in a declaration's text, GAMS reads a name as a new one, but not these
GAMS_RESERVED = frozenset(
    "abort acronym acronyms alias all and binary break card continue diag display do else elseif endfor endif endloop"
    " endwhile eps equation equations execute file files for free function functions ge gt if inf integer le logic loop"
    " lt maximizing minimizing model models na ne negative no nonnegative not option options or ord parameter"
    " parameters positive prod put putclear putclose putfmcl puthd putheader putpage puttitle puttl repeat sameas sand"
    " scalar scalars semicont semiint set sets singleton smax smin solve sor sos1 sos2 sum system table tables then undf"
    " until using variable variables while xor yes".split())


class _Stmt:
    """Where a GAMS statement stands at a line's start: its kind (None between statements, `other` for any statement
    that declares nothing, `multi` for a sets, parameters, scalars, variables, equations, acronyms, model or file
    statement, `head` for a table, `alias`), and inside it: a `/ ... /` list open, the depth of a domain's
    parentheses, the entry being declared, whether the next name starts an entry."""
    __slots__ = ("kind", "stem", "slash", "paren", "entry", "expect", "texted", "uncertain", "after_name", "head_done",
                 "elem", "adepth", "apos")

    def __init__(self):
        self.kind = self.stem = self.entry = None
        self.slash = self.texted = self.uncertain = self.after_name = self.head_done = self.elem = False
        self.expect = False
        self.paren = self.adepth = self.apos = 0

    def copy(self) -> "_Stmt":
        c = _Stmt()
        for f in _Stmt.__slots__:
            setattr(c, f, getattr(self, f))
        return c


class Decls:
    """The declarations in a run's full.gms, read from its own text (the source GAMS compiled), not from file labels: a
    line declares a name when the name starts an entry of a declaration statement (`sets`, `parameters`, `scalars`,
    `variables`, `equations`, `acronyms`, `model`, `file`: after the keyword, at a line's start or after a comma, outside
    its `/ ... /` lists and before its `;`; a `table`: its first name only), when it is a name after the first in an
    `alias(...)`, or when it is a `$macro` definition. Comment lines (`*`), dollar-control lines and `$ontext` blocks
    are not code; an element in a `/ ... /` list, a `$setglobal` switch, an assignment and a macro call declare nothing."""

    def __init__(self, full: list[str]):
        self.full = full
        self.skip: set[int] = set()
        self.odd: int | None = None
        self.dollar: int | None = None               # a $dollar line: the dollar-control character may change there
        self.cc: list[tuple[int, int, str]] = []     # (a, b, why): lines a+1..b-1 GAMS may not have compiled
        self.cdecl: list[tuple[int, int]] = []       # (a, b): a $if line that may open a declaration statement, and
                                                     # the line that holds that statement's ; (lines a+1..b)
        dl = [n for n, ln in enumerate(full, 1) if ln.startswith("$")]
        close, start = None, 0
        opened: list[int] = []
        cblocks: list[tuple[int, str, str]] = []     # a block a $if condition opens: (line, opener, closer)
        ifs: list[int] = []                          # other $if lines (one may open a declaration statement)
        gotos: list[tuple[int, str]] = []
        labels: dict[str, list[int]] = {}
        sets: dict[str, list[tuple[int, str | None]]] = {}   # name -> (line, its value where the line sets it with no
                                                             # $if before it by $set..., else None: $if, $eval, $drop)
        for n in dl:
            low = full[n - 1].lower()
            if close:
                if low.startswith(close):
                    self.skip.update(range(start, n + 1))
                    close = None
                continue
            for o, c in BLOCKS:
                if low.startswith(o):
                    close, start = c, n
                    break
            else:
                if low.startswith("$macro"):
                    q = n
                    while full[q - 1].rstrip().endswith("\\") and q < len(full):
                        q += 1
                        self.skip.add(q)
                elif ODD_COMMENTS.match(low) and self.odd is None:
                    self.odd = n
                if CC_DOLLAR.match(low) and self.dollar is None:
                    self.dollar = n
                m = CC_BLOCK.match(full[n - 1])
                if m:                                # a block a $if condition opens: GAMS may have read it as text
                    o = "$" + m.group(1).lower()
                    cblocks.append((n, o, dict(BLOCKS)[o]))
                if CC_IF.match(low):
                    opened.append(n)
                elif CC_END.match(low) and opened:
                    a = opened.pop()
                    self.cc.append((a, n, f"between $ifthen at full.gms:{a} and its $endif at full.gms:{n}"))
                m = CC_GOTO.match(full[n - 1])
                if m:
                    gotos.append((n, m.group(2)))
                m = CC_LABEL.match(full[n - 1])
                if m:
                    labels.setdefault(m.group(1).lower(), []).append(n)
                m = CC_EXIT.match(full[n - 1])
                if m:
                    self.cc.append((n, len(full) + 1, f"after ${m.group(2).lower()} at full.gms:{n}"))
                m = CC_SETNAME.match(full[n - 1])
                if m:
                    v = CC_SET.match(full[n - 1])
                    sets.setdefault(m.group(1).lower(), []).append((n, v.group(2).strip("'\"") if v else None))
                elif CC_IFCOND.match(full[n - 1]):
                    ifs.append(n)
        if close:
            self.skip.update(range(start, len(full) + 1))
        for n in ifs:                                # after the loop: the comment blocks below them are known
            self.decl_opener(n)
        for a in opened:                             # a $ifthen with no $endif: to the end
            self.cc.append((a, len(full) + 1, f"after $ifthen at full.gms:{a}, which has no $endif"))
        for a, o, c in cblocks:                      # to its closer, the first line that starts with it, else the end
            b = next((q for q in dl if q > a and full[q - 1].lower().startswith(c)), None)
            self.cc.append((a, b or len(full) + 1, f"between a conditional {o} at full.gms:{a} and its {c} at"
                                                   f" full.gms:{b}" if b else
                            f"after a conditional {o} at full.gms:{a}, which has no {c}"))
        for n, target in sorted(gotos):              # a $goto skips the lines up to its $label (when taken)
            names = re.findall(r"%(\w+)%", target)
            if any(x.lower() not in sets for x in names):
                continue                             # only the command line can name its label (a restart point)

            def plain(x: str) -> str | None:
                """The value of a name set once in the text, unconditionally, by $set..., before line n and outside
                any span GAMS may have skipped; else None (where the $goto goes is not read)."""
                got = sets[x.lower()]
                if len(got) != 1:
                    return None
                q, v = got[0]
                return None if v is None or q > n or self.maybe_skipped(q) else v
            vals = {x.lower(): plain(x) for x in names}
            t = target if not names else (None if None in vals.values() else
                                          re.sub(r"%(\w+)%", lambda m: vals[m.group(1).lower()], target))
            t = None if t is None or "%" in t else t.lower()
            after = ([q for q in labels.get(t, []) if q > n] if t is not None else
                     [q for ls in labels.values() for q in ls if q > n])
            if t is None:                            # its target not read from the text: any label after it
                if after:
                    self.cc.append((n, max(after), f"after $goto at full.gms:{n}, up to a $label it may name"))
            elif after:
                self.cc.append((n, min(after), f"after $goto at full.gms:{n}, before its $label at full.gms:{min(after)}"))

    def decl_opener(self, n: int) -> None:
        """A $if line whose statement (the text after its condition) may start a declaration statement that goes on over
        the next lines: those lines, to the one that holds its ;, may declare names GAMS compiled only when the condition
        held (`$if not set x parameters`, then `p(i) text`). A declaration keyword right after `$if [not]` is the
        condition's own (`$if set x`). The statement ends at the first code line that holds a ;, or at a line that
        repeats the same $if condition before a ; (as MAgPIE's start scripts write a conditional table)."""
        ln = self.full[n - 1]
        head = re.match(r"^\$\s*if\w*\s+(?:not\s+)?", ln, re.I)

        def semi(text: str) -> bool:
            return any(x.group(0) == ";" for x in TOKEN.finditer(text))
        for t in TOKEN.finditer(ln, head.end()):
            if t.start() == head.end() or not (t.group(0)[0].isalpha() or t.group(0)[0] == "_"):
                continue
            rest = ln[t.start():]
            if not ln[t.start() - 1].isspace() or "$" in rest or not (DECL_KW.match(rest) or ALIAS_KW.match(rest)):
                continue
            if semi(rest):
                return                               # a statement on this line alone: the line itself is read
            cond = ln[:t.start()].rstrip()
            q = n + 1
            while q < len(self.full):
                lq = self.full[q - 1]
                if self.code(q) and semi(lq) or (lq.startswith(cond) and lq[len(cond):len(cond) + 1].isspace()
                                                  and semi(lq[len(cond):])):
                    break
                q += 1
            self.cdecl.append((n, q))
            return

    def code(self, n: int) -> bool:
        ln = self.full[n - 1]
        return not (ln.startswith(("*", "$")) or n in self.skip)

    def maybe_skipped(self, n: int) -> str | None:
        """Why GAMS may not have compiled line n (inside a $ifthen block or a block a $if condition opens, after a $goto
        before its $label, after $exit, $stop, $terminate or $abort), or None. A $goto to a label only the command line
        can name (MAgPIE's restart point: no line of the text sets the name) is not counted: a restart continues a work
        file the same full.gms saved after compiling those lines."""
        for a, b, why in self.cc:
            if a < n < b:
                return why
        return None

    def line(self, st: _Stmt, text: str, want: bool) -> tuple[list[tuple[str, bool]], list[tuple[str, str | None, str]]]:
        """Read one code line on from state st (updated in place): the names it declares (name, sure: False for a name
        after a comma that follows explanatory text, which GAMS also reads as a new name) and, when `want`, the
        names it lists in a `/ ... /` list (name, the entry the list belongs to, the statement's keyword)."""
        decl: list[tuple[str, bool]] = []
        elems: list[tuple[str, str | None, str]] = []
        pos = 0
        m = None if st.slash else DECL_KW.match(text) or ALIAS_KW.match(text)
        if m:                                            # a declaration keyword at a line's start starts a statement
            alias = not DECL_KW.match(text)
            st.__init__()
            st.kind = "alias" if alias else "head" if m.group(1).lower() == "table" else "multi"
            st.stem, st.expect, pos = (None if alias else m.group(1).lower()), True, m.end()
        elif st.kind is None:
            st.kind = "other"
        elif st.slash:
            st.elem = True                               # a new line in a / ... / list: a new element
        elif st.kind == "multi" and st.paren == 0:
            st.expect, st.texted, st.uncertain, st.after_name = True, False, False, False   # a new line: a new entry
        if not want and pos == 0:                        # fast paths: lines whose state change is plain
            if st.kind == "other" or st.kind == "head" and st.head_done:
                if ";" not in text:
                    return decl, elems
            elif st.kind == "multi":
                if st.slash and not SPECIAL_LIST.search(text):
                    return decl, elems
                if not st.slash and st.paren == 0 and not SPECIAL_DECL.search(text):
                    m = IDENT0.match(text)
                    if m:
                        st.entry, st.expect, st.texted = m.group(1), False, True
                    return decl, elems
        for t in TOKEN.finditer(text, pos):
            tok = t.group(0)
            c = tok[0]
            if tok == ";" :
                rest = text[t.end():]
                st.__init__()
                if rest.strip():
                    d2, e2 = self.line(st, rest, want)
                    decl += d2
                    elems += e2
                return decl, elems
            if st.kind == "other" or st.kind == "head" and st.head_done:
                continue
            if st.kind == "alias":
                if tok == "(":
                    st.adepth, st.apos = st.adepth + 1, 0
                elif tok == ")":
                    st.adepth -= 1
                elif tok == "," and st.adepth == 1:
                    st.apos += 1
                elif (c.isalpha() or c == "_") and st.adepth == 1 and st.apos > 0:
                    decl.append((tok, True))
                continue
            if st.slash:                                 # a / ... / list: elements, values, texts
                if tok == "/":
                    st.slash, st.elem = False, False
                elif tok == ",":
                    st.elem = True
                elif st.elem and (c.isalnum() or c == "_" or c in "\"'"):
                    if want and (c.isalpha() or c == "_"):
                        elems.append((tok, st.entry, st.stem or ""))
                    st.elem = False
                continue
            if st.paren:                                 # an entry's domain
                st.paren += tok == "("
                st.paren -= tok == ")"
                continue
            if tok == "/":
                st.slash, st.elem, st.expect, st.after_name = True, True, False, False
            elif tok == ",":
                st.expect, st.uncertain, st.after_name = True, st.texted, False
                st.texted = False
            elif tok == "(" and st.after_name:
                st.paren, st.after_name = 1, False
            elif (c.isalpha() or c == "_") and st.expect:
                decl.append((tok, not st.uncertain))
                st.entry, st.expect, st.after_name, st.texted, st.uncertain = tok, False, True, False, False
                if st.kind == "head":
                    st.head_done = True
            else:
                st.texted, st.after_name = True, False
        return decl, elems

    def start(self, n: int, stop: int) -> tuple[int, str]:
        """Where the statement holding code line n starts, searching back no further than line `stop`: (line, how): `semi`,
        the line holds the `;` that ends the statement before (read it from a fresh state: its text after the `;` may
        start the statement); `kw`, the line starts with a declaration keyword; `stop`, the search reached `stop`."""
        m = n - 1
        while m > stop:
            if self.code(m):
                ln = self.full[m - 1]
                if ";" in ln and any(t.group(0) == ";" for t in TOKEN.finditer(ln)):
                    return m, "semi"
                if DECL_KW.match(ln) or ALIAS_KW.match(ln):
                    return m, "kw"
            m -= 1
        return stop, "stop"

    def classify(self, name: str, hits: list[int], everything: bool = False) -> tuple[str, list[int], str]:
        """A symbol's declaration from its occurrence lines: (verdict, lines, note). Verdict `declared` (lines: the
        first line that declares it), `unsure` (lines: the first line where it may be declared, before any sure
        one, or a declaration GAMS may not have compiled; note: why), `none` (lines: lines that list it in a / ... /
        list, or set it with $setglobal; note: what; the $setglobal lines stop after three unless `everything`)."""
        low = name.lower()
        if self.odd is not None:
            return "unsure", [self.odd], ("full.gms turns on end-of-line or in-line comments, which this reader does"
                                          " not follow")
        setter = re.compile(r"\$\s*(?:setglobal|setlocal|set|setenv|evalglobal|evallocal|eval|setargs)\s+"
                            + re.escape(name) + r"(?![\w])", re.I)
        macro = re.compile(r"^\$\s*macro\s+" + re.escape(name) + r"(?![\w])", re.I)
        cmacro = re.compile(r"\$\s*macro\s+" + re.escape(name) + r"(?![\w])", re.I)     # after a $if condition
        # a line that reads like a declaration: the name, a domain, text (an assignment's = or $ follows the name)
        entry = re.compile(r"^\s*" + re.escape(name) + r"(?:\s*\([^()]*\))?(?:\s+[A-Za-z(][^;$]*)?\s*$", re.I)
        dtyped = re.compile(r"(?<![\w])(?:variables?|parameters?|scalars?|sets|equations?|tables?|models?)\s+"
                            + re.escape(name) + r"(?![\w])|(?<![\w])alias\s*\(", re.I)
        found: list[int] = []
        stray = False
        unsure: tuple[int, str] | None = None
        elems: list[tuple[int, str, str | None]] = []
        switches: list[int] = []
        cur, st = 0, _Stmt()                             # state after line `cur` (0: the file's start)
        for n in sorted(hits):
            if found:                                    # the first sure declaration decides
                break
            ln = self.full[n - 1]
            if n in self.skip or ln.startswith("*"):
                continue
            if ln.startswith("$"):
                if macro.match(ln):
                    found.append(n)
                elif setter.search(ln):
                    switches.append(n)
                elif (dtyped.search(ln) or cmacro.search(ln)) and unsure is None and not found:
                    unsure = (n, f"full.gms:{n} is a dollar-control line that may declare it")
                continue
            opener = next((a for a, b in self.cdecl if a < n <= b), None)
            if opener is not None:                       # in a statement a $if line may open: compiled only if it held
                if unsure is None and not found:
                    unsure = (opener, f"full.gms:{opener} is a dollar-control line that may declare it")
                continue
            s, how = self.start(n, cur)
            if how == "stop":
                w, s = st.copy(), cur + 1
            else:
                w = _Stmt()
            for q in range(s, n):
                if self.code(q):
                    self.line(w, self.full[q - 1], False)
            outside = w.kind in (None, "other")         # the line starts outside any declaration statement
            d, e = self.line(w, ln, True)
            cur, st = n, w
            if outside and not d and unsure is None and not found and entry.match(ln):
                unsure = (n, f"full.gms:{n} reads like a declaration line, outside any declaration statement")
            names = [(x, sure) for x, sure in d if x.lower() == low]
            if names:
                if names[0][1]:
                    found.append(n)
                elif low not in GAMS_RESERVED and unsure is None and not found:
                    found.append(n)                      # GAMS declares it there (a stray name, when the comma was
                    stray = True                         # meant as text)
                elif unsure is None and not found:
                    unsure = (n, f"full.gms:{n} has it after a comma in a declaration's text, which GAMS reads as a"
                                 " new name")
            mine = [(n, stem, owner) for x, owner, stem in e if x.lower() == low]
            if mine and mine[0][1] == "scalar" and unsure is None and not found:   # a scalar's list holds one value
                unsure = (n, f"full.gms:{n} lists it in a scalar statement's / ... / list, which holds one value")
            elems += mine
        if found and (unsure is None or unsure[0] > found[0]):
            why = self.maybe_skipped(found[0])
            if why:
                return self.after_dollar("unsure", [found[0]], f"full.gms:{found[0]} is inside conditional compilation:"
                                         f" {why}", hits)
            return self.after_dollar("declared", found, STRAY if stray else "", hits)
        if unsure is not None:
            return self.after_dollar("unsure", [unsure[0]], unsure[1], hits)
        if elems:
            n, stem, owner = elems[0]
            what = (f"an element of set {owner}" if stem == "set" and owner else
                    f"in the / ... / list of {stem} {owner}" if owner else "in a / ... / list")
            return self.after_dollar("none", [n], f"full.gms:{n} lists it: {what}, not a declaration", hits)
        if switches:
            k = len(switches) if everything else 3
            return self.after_dollar("none", switches, ("a $setglobal switch, not a declaration: set at full.gms:"
                                                        + ", ".join(map(str, switches[:k]))
                                                        + (f", and {len(switches) - k} more" if len(switches) > k
                                                           else "")), hits)
        return self.after_dollar("none", [], "", hits)

    def after_dollar(self, v: str, lines: list[int], note: str, hits: list[int]) -> tuple[str, list[int], str]:
        """A verdict as read, unless a $dollar line comes before the line that decides it, or (no line decides it)
        before any of its lines: after it, this reader may not see the dollar-control lines."""
        d = self.dollar
        if d is None or (lines and v != "none" and lines[0] < d) or (not (lines and v != "none")
                                                                       and all(h < d for h in hits)):
            return v, lines, note
        return "unsure", [d], (f"full.gms:{d} changes the dollar-control character ($dollar), which this reader does"
                               " not follow")


_DECLS: list = [None, None]
STRAY = "after a comma in a declaration's text, which GAMS reads as a new name"   # the note of such a declaration


def declared_at(name: str, hits: list[int], full: list[str], lab: dict | None = None) -> list[int]:
    """The lines that declare a symbol, read from the run's own text (Decls); labels play no part."""
    if _DECLS[0] is not full:
        _DECLS[:] = [full, Decls(full)]
    v, lines, _ = _DECLS[1].classify(name, hits)
    return lines if v == "declared" else []


IDENT_NAME = re.compile(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)?")


def locate(root: Path, run: Path, names: list[str], path_env: str | None = None, most: int = 12,
           everything: bool = False) -> str:
    """For each name: a model file (its own lines in the run's full.gms, found by comparison with the file at the run's
    commit from each include marker, and whether the hub's module-file condition holds for it), a module or realization
    (each of its included files), the bare name of an included file, or a symbol (its declaration, read from the run's
    own text, and the lines it occurs on, case-insensitive whole word, each with the committed file and line its text is
    at, where the comparison establishes them). One line each, then the citation rule. `everything` (--all) prints what
    the output otherwise leaves out after "and N more"."""
    stats = read_runstatistics(run, path_env)
    rev = stats.get("revision")
    held = bool(rev) and git_out(root, "cat-file", "-e", f"{rev}^{{commit}}") is not None
    listed = status_changes(stats.get("status") or [])       # None: the start status is not readable here
    if listed is not None and status_sections(stats["status"])[2]:
        listed = None                                        # a line not understood can name any file
    start = set(listed or [])
    full = file_lines((run / "full.gms").read_bytes())
    rootf, rootwhy = run_model(run)                    # the file full.gms begins with (main.gms in a standard run)
    included = {m.group(1) for ln in full if ln.startswith("*$") for m in [MARKER.match(ln)] if m}
    gms = {p for p in included if p.endswith(".gms")} | ({rootf} if rootf else set())
    texts, unread = committed_texts(root, rev if held else None, gms)
    al = Aligner(full, texts, lambda p: None if listed is None else (p in start or covered(p, start)), rootf)
    try:
        al.all_done()
    except TooDeep as e:                               # a clean message, no traceback
        return "\n".join([f"locate in {run.name}/full.gms", f"  full.gms: its includes nest more than {DEPTH} deep at"
                          f" full.gms:{e.args[0]} (a file that includes itself?): this tool compares nothing in it;"
                          " cite full.gms:N alone", LOCATE_RULE])
    known = bool(rev) and held
    head = (f"locate in {run.name}/full.gms (run commit {rev[:9]}, " + ("held here)" if held else
            "not held here)") if rev else
            f"locate in {run.name}/full.gms (the run's commit is unknown: {stats.get('error') or 'none recorded'})")
    out = [head]
    if rootf is None:
        out.append(f"root: the run's root model file is not known ({rootwhy}): no file is taken to begin full.gms")
    elif rootf != "main.gms":
        out.append(f"root: the run's root model file is {rootf} (its config.yml model:), not main.gms")
    done: dict[str, list[int]] = {rootf: [0]} if rootf else {}
    negs: dict[str, list[int]] = {}
    for n, (p, d) in sorted(al.mk.items()):
        (done if d else negs).setdefault(p, []).append(n)
    cut = [False]                                      # something was left out after "and N more"

    def first(xs: list, k: int) -> list:
        """The first k of xs (all of them with --all)."""
        if everything or len(xs) <= k:
            return xs
        cut[0] = True
        return xs[:k]

    def more(xs: list, k: int, what: str = "") -> str:
        return f", and {len(xs) - k} more{what}" if len(xs) > k and not everything else ""

    def span(segs: list[tuple[int, int]]) -> str:
        return ", ".join(f"{a}-{b}" if b > a else f"{a}" for a, b in segs)

    def lines_of_full(segs: list[tuple[int, int]], k: int) -> str:
        """Lines no file is established for, as words, never in the `full.gms:a-b` form of a file's own lines."""
        shown = first(segs, k)
        return (("full.gms line " if len(shown) == 1 and shown[0][0] == shown[0][1] else "full.gms lines ")
                + ", ".join(f"{a} to {b}" if b > a else f"{a}" for a, b in shown) + more(segs, k))

    header = 3 if [x.rstrip() for x in full[:2]] == [MERGED, ""] else 1   # the root model file's first line: after
                                                                         # gms::singleGAMSfile's two header lines

    def begin(m: int) -> int:
        """Where an inclusion's lines start: after its include marker (the root model file: full.gms's first line)."""
        return header if m == 0 else m + 1

    def segments(lines: list[int]) -> list[tuple[int, int]]:
        segs: list[list[int]] = []
        for n in sorted(set(lines)):
            if segs and segs[-1][1] == n - 1:
                segs[-1][1] = n
            else:
                segs.append([n, n])
        return [(a, b) for a, b in segs]

    def one_file(path: str, container: bool = False) -> str:
        rewritten = path == rootf or bool(INPUT_REWRITE.match(path))     # the start scripts rewrite these files
        marks = done.get(path, [])
        if not marks:
            ng = negs.get(path, [])
            if ng:
                return (f"  {path}: full.gms:" + ", ".join(map(str, first(ng, 1))) + " not included (CONDITION WAS"
                        " NEGATIVE" + more(ng, 1) + "): the run did not include it")
            here = exact_file(root, path)
            then = bool(rev) and held and git_out(root, "rev-parse", "-q", "--verify", f"{rev}:./{path}") is not None
            if rootf is None and (here or then):         # the root file has no marker: it may be this one
                return (f"  {path}: no include marker in full.gms, and the run's root model file is not known"
                        f" ({rootwhy}): it may be this file, which full.gms would begin with; its lines are not"
                        " established" + NO_NO)
            if here or then:
                return (f"  {path}: not included by this run (no include marker in full.gms"
                        + (f", and the run's root model file is {rootf}" if rootf != "main.gms" else "") + "); the file is "
                        + " and ".join(x for x, y in (("in this checkout", here), ("at the run's commit", then)) if y))
            return (f"  {path}: no such file in this checkout" + (" or at the run's commit" if held else "")
                    + ": give a path from the model root (modules/..., core/...)")
        if not path.endswith(".gms") and path != rootf:   # a data file: not compared, so its end is not known
            return (f"  {path}: included at full.gms:" + ", ".join(str(m) for m in first(marks, 6)) + more(marks, 6)
                    + " (its include marker); data file: its end is not established" + NO_NO)
        incs = [al.verify(m, path) for m in marks]
        if not incs[0].known:                          # no committed text: nothing past the marker is established
            reason = ("the run's commit is not held here" if rev and not held else "the run's commit is unknown"
                      if not rev else unread.get(path, UNREAD))
            return (f"  {path}: starts at full.gms:" + ", ".join(str(begin(m)) for m in first(marks, 6)) + more(marks, 6)
                    + f" (its end is not known: {reason})" + NO_NO)
        own = [n for x in incs for n in x.own]
        failed = [x for x in incs if x.failed]
        after = [x.after for x in incs if x.after and not x.extra]
        gaps = [g for x in incs for g in x.gaps + ([] if rewritten else x.dgaps)]   # main.gms and an input.gms
        aft = ("; " + lines_of_full(after, 3)
               + " (between its last line found and its including file's next line) not established: its own lines,"
               " its includes' or its including file's (a change at the run's start)") if after else ""
        aft += ("; " + lines_of_full(gaps, 3)
                + " (after a file it includes, before its own next line found) not established: its own lines or that"
                " file's (a change at the run's start)") if gaps else ""
        if not own and not failed:
            head = (f"  {path}: included at full.gms:" + ", ".join(str(m) for m in first(marks, 6)) + more(marks, 6)
                    + " (its include marker)" if path != rootf else f"  {path}: starts at full.gms:{header}")
            if after:                                  # lines after its marker may be its own (filled at the start)
                return head + ", empty at the run's commit; not confirmed" + aft + NO_NO
            return head + " with no lines of its own (empty at the run's commit)" + NO_NO
        segs = segments(own)
        parts = ("full.gms:" + span(first(segs, 6)) + more(segs, 6, " segment(s)") if segs else "no line found in place")
        if len(incs) > 1:
            parts += f" ({len(incs)} inclusions)"
        nested = len(segs) > len(incs)
        txt = f"  {path}: " + ("container, its own lines " if container else "") + parts
        kids = list(dict.fromkeys(k for x in incs for k in x.kids))      # its includes whose text is unknown
        kid = "".join(f"; could not read {k} (partial clone, offline)" if unread.get(k, UNREAD) == UNREAD
                      else f"; its include {k}: {unread[k]}" for k in kids)
        subs = sorted(n for x in incs for n in x.subs)
        ins = sorted(n for x in incs for n in x.ins)
        grown = [(x.diff or x.bad) if x.failed else x.extra[0] for x in incs if x.failed and not x.amb or x.extra]
        lost = [x.end + 1 for x in incs if x.cut]
        amb = [x.bad for x in incs if x.amb]
        if grown or lost:                              # its lines differ from the commit from some line on
            ends = all(x.extra for x in incs if x.failed and not x.amb)
            why = (f"; not confirmed (the run's text differs from the file at the run's commit from full.gms:"
                   + (f"{min(grown)}" + (")" if ends else ": its lines from there are not established)") if grown else
                      f"{min(lost)}: its last committed line(s) are not there)"))
            return txt + why + aft + kid + (REWRITES + YES_NO if rewritten else NO_NO)
        twice = (f"; not confirmed (its next lines after a file it includes occur twice from full.gms:{min(amb)}: its"
                 " lines from there are not established)") if amb else ""
        if subs or ins:
            aft = twice + aft
            dif = sorted(subs + ins)
            why = (f"; the run's text differs from the file at the run's commit at full.gms:"
                   + (", ".join(map(str, dif)) if everything else f"{dif[0]}"
                      + (f" and {len(dif) - 1} more line(s)" if len(dif) > 1 else ""))
                   + (" (between lines found in place)" if not ins else " (lines it gained after a file it includes)"
                      if not subs else " (between lines found in place, and lines it gained after a file it includes)"))
            if rewritten:
                return txt + REWRITES + why + aft + kid + YES_NO
            return txt + "; not confirmed" + why + aft + kid + NO_NO
        if rewritten:
            return txt + REWRITES + twice + aft + kid + YES_NO
        txt += ((twice if amb else "; not confirmed (where it ends is not established)" if after else
                 "; not confirmed (where it resumes after a file it includes is not established)" if gaps else
                 "; confirmed") + (" (nested includes: its own lines only)" if nested else "") + kid)
        src = committed(root, rev, path)
        if src is None:
            return txt + f"; whether it changed since: {UNREAD}" + aft + YES_NO
        work = (root / path).read_bytes() if (root / path).is_file() else None
        if listed is None:
            return txt + "; the run's start status could not be read" + aft + YES_NO
        if path in start or covered(path, start):
            return txt + "; changed at the run's start" + aft + YES_NO
        if work is None:
            return txt + "; not in this checkout (deleted since the run's commit)" + aft + YES_NO
        if work != src:
            return txt + "; changed since the run's commit" + aft + YES_NO
        if after or gaps or amb:
            return txt + "; unchanged since the run's commit" + aft + YES_NO
        offset = marks[0] if len(segs) == 1 and len(incs) == 1 else None
        return txt + "; unchanged since the run's commit" + (
            f" (file line = full.gms line - {offset})" if offset is not None else "") + YES_YES

    sinces: dict[str, str | None] = {}

    def since(label: str) -> str | None:
        """Whether a labelled file changed in this checkout since the run's commit: "changed", "deleted", "unknown" (its
        committed text cannot be read as the content test reads it), or None (unchanged; or no commit held, and then no
        label names a file)."""
        path = label
        if path not in sinces:
            src = committed(root, rev, path) if known else None
            work = (root / path).read_bytes() if (root / path).is_file() else None
            sinces[path] = (None if not known else "unknown" if src is None else "deleted" if work is None
                            else "changed" if work != src else None)
        return sinces[path]

    decls: list = []

    def decl_of(name: str, hits: list[int]) -> tuple[str, list[int], str]:
        if not decls:
            decls.append(Decls(full))
        v, dl, note = decls[0].classify(name, hits, everything)
        if v == "none" and note.startswith("a $setglobal") and len(dl) > 3 and not everything:
            cut[0] = True
        return v, dl, note

    def lines_of(name: str) -> list[int]:
        word = re.compile(rf"(?<![\w]){re.escape(name)}(?![\w])", re.I)
        low = name.lower()
        return [n for n, ln in enumerate(full, 1) if low in ln.lower() and word.search(ln)]

    def one_symbol(name: str) -> str:
        hits = lines_of(name)
        if not hits:
            return f"  {name}: not found in full.gms (case-insensitive whole word)"
        lab = line_labels(al, set(unread), known, hits, everything, cut)
        if "." in name:                                # an attribute: the declaration is the base symbol's
            b = name.split(".", 1)[0]
            bv, bl, bn = decl_of(b, lines_of(b))
            v, dl, note = "none", [], (f"an attribute of {b}, which is declared at full.gms:{bl[0]}" if bv == "declared"
                                       else f"an attribute of {b}, whose declaration is not checked: {bn}"
                                       if bv == "unsure" else f"an attribute of {b}, for which no declaration line is"
                                       " found")
        else:
            v, dl, note = decl_of(name, hits)
        shown, last, items = first(hits, most), None, []
        for n in shown:
            o = lab[n][1]
            items.append(f"{n}" + (f" ({o})" if o != last else ""))
            last = o
        txt = (f"  {name}: " + (f"declared full.gms:{dl[0]}" + (f" ({note})" if note else "") + "; "
                                if v == "declared" else
                                f"declaration not checked ({note}); " if v == "unsure" else
                                f"no declaration line found ({note}); " if note else "no declaration line found; ")
               + f"{len(hits)} line(s): {', '.join(items)}" + more(hits, most))
        mk = [n for n in hits if n in al.mk]
        if mk:                                         # a marker is its including file's include line, with its marker
            txt += ("; on include markers (the include lines of the files that include them): full.gms:"
                    + ", ".join(map(str, first(mk, 6))) + more(mk, 6))
        named = list(dict.fromkeys(f for n in shown for f in label_files(*lab[n]) or ()))
        moved = [f for f in named if since(f) in ("changed", "deleted")]
        if moved:                                      # a label's line is the file's line at the run's commit
            txt += ("; the file lines in its labels are at the run's commit, and this checkout changed "
                    + ", ".join(f + (" (deleted)" if since(f) == "deleted" else "") for f in moved) + " since")
        unk = [f for f in named if since(f) == "unknown"]
        if unk:                                        # the file at the commit could not be read through git's filters
            txt += "; whether this checkout changed " + ", ".join(unk) + " since is not known"
        if any(lab[n][0] == "noroot" for n in hits):
            txt += (f"; {NOREAD}: the run's root model file, which may hold it, is not known ({rootwhy})")
        nones = [n for n in hits if lab[n][0] == "none"]
        if nones:
            n0 = nones[0]
            if listed is None:
                txt += ("; not in the committed code: from a data file or a file changed at the run's start (the run's"
                        " start status could not be read)")
            else:
                ch = sorted(((max(m for m in done[p] if m < n0), p) for p in done
                             if (p.endswith(".gms") or p == rootf) and (p in start or covered(p, start))
                             and min(done[p]) < n0),
                            reverse=True)
                txt += ("; not in the committed code: from a data file or a file changed at the run's start ("
                        + (f"changed at the start and included above full.gms:{n0}, nearest first: "
                           + ", ".join(p for _, p in first(ch, 3)) + more(ch, 3)
                           if ch else "no file changed at the start is included above it") + ")")
        return txt

    order = [p for p in dict.fromkeys(p for _, (p, d) in sorted(al.mk.items()) if d)]
    base: dict[str, list[str]] = {}                    # the bare names of the files the run included (or not)
    for p in dict.fromkeys(v[0] for _, v in sorted(al.mk.items())):
        base.setdefault(p.rsplit("/", 1)[-1], []).append(p)
    for name in names:
        nm = name.strip()
        if Path(nm).is_absolute():
            try:
                nm = str(Path(nm).resolve().relative_to(root.resolve()))
            except ValueError:
                pass
        while nm.startswith(("./", "../")):                # ../modules/..., as seen from the agent folder
            nm = nm.split("/", 1)[1]
        nm = nm.strip("/")
        if nm in ("", ".", ".."):                          # nothing to look for
            out.append(f"  {name.strip() or repr(name)}: no name: give a module file, a module (NN_name), a realization"
                       " (NN_name/<realization>) or a symbol")
            continue
        if nm == "modules":                                # a folder, not a word: say what to name
            out.append(f"  {name.strip()}: the modules folder: name a module (NN_name), a realization"
                       " (NN_name/<realization>) or a file")
            continue
        fp = f"modules/{nm}" if re.match(r"^\d\d_\w", nm) else nm
        if fp not in done and fp not in negs and (fp.lower().endswith(".gms") or "/" in fp):   # paths are case-sensitive
            ci = sorted({p for p in list(done) + list(negs) if p.lower() == fp.lower()}
                        | ({p for b, ps in base.items() if b.lower() == fp.lower() and b != fp for p in ps}
                           if "/" not in fp else set()))
            if len(ci) == 1:
                out.append(f"  {nm}: no file of this spelling in full.gms (paths are case-sensitive); the run includes"
                           f" {ci[0]}")
                fp = ci[0]
            elif len(ci) > 1:
                out.append(f"  {nm}: no file of this spelling in full.gms (paths are case-sensitive); {len(ci)} files the"
                           " run includes have this name in another case; name one by its path: "
                           + ", ".join(first(ci, 10)) + more(ci, 10))
                continue
        if "/" not in fp and fp not in done and fp not in negs and fp in base:   # the bare name of an included file
            ps = base[fp]
            if len(ps) == 1:
                out.append(one_file(ps[0]))
            else:
                out.append(f"  {nm}: {len(ps)} files the run includes have this name; name one by its path: "
                           + ", ".join(first(ps, 10)) + more(ps, 10))
            continue
        if (fp.lower().endswith(".gms") or fp in done or fp in negs
                or ("/" in fp and re.search(r"\.\w+$", fp))):  # data too
            out.append(one_file(fp))
            continue
        pre = (nm if nm.startswith(("modules/", "core/")) or nm == "core" else f"modules/{nm}"
               if re.match(r"^\d\d_\w", nm) else None)
        if pre:
            boxes = ("/module.gms", "/realization.gms")      # containers first: their own lines are code too
            under = [p for p in order if p.startswith(pre + "/") and p.endswith(boxes)]
            under += [p for p in order if p.startswith(pre + "/") and p.endswith(".gms") and not p.endswith(boxes)]
            under += [p for p in order if p.startswith(pre + "/") and not p.endswith(".gms")]   # data files last
            if not under:
                out.append(f"  {nm}: no included file under {pre}/ in full.gms")
            for p in first(under, 10):
                out.append(one_file(p, container=p.endswith(boxes)))
            if len(under) > 10 and not everything:
                out.append(f"  {nm}: and {len(under) - 10} more included file(s), not shown: "
                           + ", ".join(p[len(pre) + 1:] for p in under[10:]) + " (name one)")
            continue
        if not IDENT_NAME.fullmatch(nm):               # not a GAMS name: searching it as a word would mislead
            out.append(f"  {nm}: not a symbol name (a GAMS name: letters, digits and underscores, an attribute as in"
                       " vm_land.fx) and no file the run includes; full.gms was not searched for it")
            continue
        sym = one_symbol(nm)
        reals = sorted({"/".join(q.parts[-2:]) for q in (root / "modules").glob(f"*/{nm}")
                        if (q / "realization.gms").is_file()}
                       if re.fullmatch(r"\w+", nm) else [])
        if reals:                                      # a bare realization name is a word here: say how to name it
            sym += f"; {nm} is also a realization: name it as " + ", ".join(reals)
        out.append(sym)
    if cut[0]:
        out.append("more: --all prints what \"and N more\" leaves out above")
    out.append(LOCATE_RULE)
    if everything:                                     # a long list goes on over lines that start with four spaces
        out = [w for x in out for w in wrap_list(x)]
    return "\n".join(out)


def wrap_list(line: str, width: int = 1000) -> list[str]:
    """A long output line split after a comma outside parentheses, at most about `width` characters a line; each line
    after the first starts with four spaces (its list goes on)."""
    if len(line) <= width:
        return [line]
    cuts, depth = [], 0
    for i, c in enumerate(line):
        depth += c == "("
        depth -= c == ")"
        if c == "," and depth == 0 and line[i + 1:i + 2] == " ":
            cuts.append(i + 1)
    out, start = [], 0
    for a, b in zip(cuts, cuts[1:] + [len(line)]):
        if b - start > width and a > start:
            out.append(line[start:a])
            start = a + 1
    out.append(line[start:])
    return [out[0]] + ["    " + x for x in out[1:]]


def self_test_units() -> list[tuple[str, bool]]:
    """Unit controls of the pure functions and the git and file paths (added to kill mutation survivors)."""
    import os
    checks: list[tuple[str, bool]] = []
    V = verdict
    checks.append(("verdict: no pin, or a pin without a version, is PIN MISSING; no clone version is CLONE MISSING",
                   V({}, {"version": "1"}) == "PIN MISSING" and V({"version": None}, {"version": "1"}) == "PIN MISSING"
                   and V({"version": "1"}, {}) == "CLONE MISSING" and V({"version": "1"}, {"version": None}) == "CLONE MISSING"))
    checks.append(("verdict: two commits decide (equal match, different MISMATCH, whatever the versions); "
                   "a commit on one side only falls back to the version",
                   V({"version": "1", "sha": "a"}, {"version": "2", "sha": "a"}) == "match"
                   and V({"version": "1", "sha": "a"}, {"version": "1", "sha": "b"}) == "MISMATCH"
                   and V({"version": "1", "sha": "a"}, {"version": "1", "sha": None}) == "match"
                   and V({"version": "1", "sha": None}, {"version": "2", "sha": "b"}) == "MISMATCH"))
    env = fixture_env(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        (t / "half" / "main.gms").parent.mkdir(parents=True)
        (t / "half" / "main.gms").write_text("* m\n")                     # main.gms but no modules/
        (t / "half" / "sub").mkdir()
        checks.append(("the root locator needs both main.gms and modules/", find_magpie_root(t / "half" / "sub") is None))
        cli = [sys.executable, str(HERE)]
        half = subprocess.run(cli + ["--magpie-root", str(t / "half")], capture_output=True, text=True)
        checks.append(("the command refuses a folder with main.gms but no modules/ (exit 2)", half.returncode == 2))
        # a clone that is a git repository: its commit is read; a broken .git gives no commit
        g = t / "gitclone"
        g.mkdir()
        (g / "DESCRIPTION").write_text("Package: gitclone\nVersion: 1.0\n")
        try:
            for args in (["init", "-q"], ["add", "DESCRIPTION"],
                         ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "x"]):
                subprocess.run(["git", "-C", str(g), *args], check=True, capture_output=True, env=env)
            head = subprocess.run(["git", "-C", str(g), "rev-parse", "HEAD"], check=True, capture_output=True,
                                  text=True, env=env).stdout.strip()
        except (subprocess.CalledProcessError, FileNotFoundError) as e:
            head = f"fixture failed: {e}"
        checks.append(("clone_state reads a git clone's commit as text", clone_state(g) == {"version": "1.0", "sha": head}))
        b = t / "badgit"
        b.mkdir()
        (b / ".git").write_text("not a git dir\n")
        (b / "DESCRIPTION").write_text("Package: badgit\nVersion: 2.0\n")
        checks.append(("clone_state: a .git that git cannot read gives no commit (None, not an empty string)",
                       clone_state(b) == {"version": "2.0", "sha": None}))
        # the renv library: the newest R version first; a broken link whose target is not the package gives nothing
        r = t / "root"
        for rv, ver in (("R-4.3", "1.0.0"), ("R-4.4", "2.0.0")):
            d = r / "renv" / "library" / "macos" / rv / "arch" / "pk"
            d.mkdir(parents=True)
            (d / "DESCRIPTION").write_text(f"Package: pk\nVersion: {ver}\n")
        checks.append(("library_package takes the newest R version first", library_package(r, "pk").get("version") == "2.0.0"))
        r1 = t / "root1"
        for rv, ver in (("R-4.3", "1.0.0"), ("R-4.4", "2.0.0")):
            d = r1 / "renv" / "library" / rv / "arch" / "pk"   # the layout without an OS folder
            d.mkdir(parents=True)
            (d / "DESCRIPTION").write_text(f"Package: pk\nVersion: {ver}\n")
        checks.append(("library_package takes the newest R version first without an OS folder too",
                       library_package(r1, "pk").get("version") == "2.0.0"))
        o = t / "root2" / "renv" / "library" / "macos" / "R-4.4" / "arch"
        o.mkdir(parents=True)
        (o / "pk").symlink_to(t / "cache" / "other" / "9.9.9" / "h" / "other")
        checks.append(("library_package: a broken link to another package's folder yields nothing",
                       library_package(t / "root2", "pk") == {}))
        # clone_packages.py: PACKAGES after an import and another assignment
        fa = t / "agent" / "preproc" / "scripts"
        fa.mkdir(parents=True)
        (fa / "clone_packages.py").write_text('import os\nOTHER = ["x"]\nPACKAGES = ["a", "b"]\n')
        checks.append(("preprocessing_packages finds PACKAGES after an import and another assignment",
                       preprocessing_packages(t / "agent") == ["a", "b"]))
        # status rows, render and legend on a small tree
        m = t / "m"
        (m / "modules").mkdir(parents=True)
        (m / "main.gms").write_text("* m\n")
        cl = t / "clones"
        (cl / "mrx").mkdir(parents=True)
        (cl / "mrx" / "DESCRIPTION").write_text("Package: mrx\nVersion: 0.9\n")
        st_nolock = status(m, [cl], None)
        rows = {x["package"]: x for x in st_nolock["rows"]}
        text = render(st_nolock)
        checks.append(("status rows: pin sources per axis; a missing pin and sha are None",
                       rows["magpie4"]["pin_source"] == "active renv library of the checkout"
                       and rows["mrx"]["pin_source"] == "input/renv.lock"
                       and rows["mrx"]["pin_version"] is None and rows["mrx"]["pin_sha"] is None
                       and rows["mrx"]["clone_version"] == "0.9" and rows["mrx"]["clone_sha"] is None))
        checks.append(("render: without input/renv.lock it says so; each row not matching is listed with '-' for an "
                       "unknown version",
                       "no input/renv.lock: the input data is not downloaded" in text
                       and "  PIN MISSING   mrx            pin - (input/renv.lock) | clone 0.9" in text
                       and "  PIN MISSING   magpie4        pin - (no installed magpie4: the model root has no renv library"
                       " to compare against) | clone -" in text))
        (m / "input").mkdir()
        (m / "input" / "renv.lock").write_text(json.dumps({"Packages": {
            "mrx": {"Version": "1.0", "RemoteSha": "f" * 40}, "mry": {"Version": "1.0", "RemoteSha": "e" * 40}}}))
        (cl / "mrz").mkdir()
        (cl / "mrz" / "DESCRIPTION").write_text("Package: mrz\nVersion: 1.0\n")
        st_lock = status(m, [cl], None, expected=("mry",))
        rows2 = {x["package"]: x for x in st_lock["rows"]}
        text2 = render(st_lock)
        checks.append(("status rows: a pin commit is cut to 9 characters",
                       rows2["mrx"]["pin_sha"] == "f" * 9 and rows2["mry"]["pin_sha"] == "e" * 9))
        checks.append(("render: with a lockfile there is no 'no input/renv.lock' line; versions are printed",
                       "no input/renv.lock:" not in text2
                       and "  MISMATCH      mrx            pin 1.0 (input/renv.lock) | clone 0.9" in text2))
        both = {"n": 2, "n_not_matching": 2, "rows": [
            {"package": "magpie4", "axis": "magpie4", "verdict": "CLONE MISSING"},
            {"package": "mrx", "axis": "preprocessing", "verdict": "CLONE MISSING"}]}
        leg = "\n".join(legend(both))
        checks.append(("legend: with both axes CLONE MISSING, the preprocessing command is offered before magpie4's",
                       leg.find(CLONE_CMD["preprocessing"]) != -1
                       and leg.find(CLONE_CMD["preprocessing"]) < leg.find(CLONE_CMD["magpie4"])))
        st_match = {"context": "checkout", "preprocessing_lock_present": True, "n": 1, "n_not_matching": 0,
                    "rows": [{"package": "mrx", "axis": "preprocessing", "pin_source": "input/renv.lock", "pin_version": "1",
                              "clone_version": "1", "verdict": "match"}]}
        checks.append(("render: a matching row is not listed", "mrx" not in render(st_match).split("\n")[1]
                       and render(st_match).split("\n")[1].startswith("what the states mean")))
        j = subprocess.run(cli + ["--magpie-root", str(m), "--clones", str(cl), "--json", str(t / "new" / "deep" / "o.json")],
                           capture_output=True, text=True)
        checks.append(("--json creates its folder", (t / "new" / "deep" / "o.json").is_file() and j.returncode == 1))
    return checks


def self_test_key_rules() -> list[tuple[str, bool]]:
    """The key rules at the end of a --run report: which lines appear for which run, and that rules/run_provenance.md
    still says what they say (the lines are the short form of that file, for a reader that does not open it)."""
    checks: list[tuple[str, bool]] = []
    line_of = lambda text, key: next((ln for ln in text.splitlines() if key in ln), "")   # noqa: E731
    with tempfile.TemporaryDirectory() as td:
        a, b = Path(td) / "with_full", Path(td) / "without_full"
        a.mkdir()
        b.mkdir()
        (a / "full.gms").write_text("x\n", encoding="utf-8")
        rules = lambda run, state: "\n".join(key_rules({"run": {"gams": {"state": state}}}, run))   # noqa: E731
        held, bare = rules(a, "ancestor"), rules(b, "ancestor")
        checks.append(("K1 key rules, a run with full.gms: settings from it, --locate for file names, placeholders not"
                       " checked by this report and never judged from the checkout's file, the checkout's data sets from"
                       " input/info.txt",
                       "with_full/full.gms" in line_of(held, "settings:")
                       and "a later line there can reset it" in line_of(held, "settings:")
                       and all(x in line_of(held, "data sets here:") for x in ("its own info.txt", "archives (.tgz)"))
                       and "not from main.gms" in line_of(held, "settings:")
                       and "--locate" in line_of(held, "file names:")
                       and "not checked by this report" in line_of(held, "placeholder inputs:")
                       and "never say" in line_of(held, "placeholder inputs:")
                       and "input/info.txt" in line_of(held, "data sets here:")))
        checks.append(("K2 key rules, a run without full.gms: no line sends the reader to it or to --locate; what"
                       " neither config.yml nor fulldata.gdx gives is unknown",
                       "without_full/full.gms" not in bare and "--locate" not in bare and bare.count("full.gms") == 1
                       and "holds no full.gms" in line_of(bare, "settings:")
                       and "do not take it from this checkout" in line_of(bare, "settings:") and all("unknown unless its fulldata.gdx" in line_of(bare, x) for x in ("settings:", "placeholder inputs:"))
                       and "not checked by this report" in line_of(bare, "placeholder inputs:")))
        checks.append(("K3 key rules: no scripts line at the run's commit, `may differ` at another commit when this repository"
                       " holds the run's, `not shown` when it is not shown to",
                       "  scripts: " not in rules(a, "head")
                       and all("may differ" in line_of(rules(a, x), "scripts:") for x in ("ancestor", "diverged", "shallow"))
                       and all("not shown" in line_of(rules(a, x), "scripts:")
                               for x in ("absent", "absent shallow", "unknown", "no git"))))
        checks.append(("K4 key rules: none without a run", key_rules({"run": None}, None) == []))
    f = REPO / "rules" / "run_provenance.md"
    prov = flat_text(f.read_text(encoding="utf-8")) if f.is_file() else ""
    want = ("with a header calling it a dummy file, is a placeholder", "never say a policy does nothing from the file on disk",
            "`input/info.txt` names the current ones", "today's `scripts/`, `start.R` and `output.R` are not the run's"
            " either", "A setting the run used: `grep -n '<name>' <run>/full.gms`", "A later line can reset a value",
            "`python3 magpie-agent/gen/pins.py --locate <run> <name>...` finds", "archives (`.tgz`) lying in `input/` can be older",
            "is unknown unless the run's `fulldata.gdx` holds it", "main.gms config scripts start.R output.R",
            "`grep -A1 'Used data set' <run>/info.txt input/info.txt`: the run's data sets")
    miss = [w for w in want if w not in prov]
    if miss:
        print("K5 not in rules/run_provenance.md:", miss, file=sys.stderr)
    checks.append(("K5 key rules: rules/run_provenance.md still states each rule they shorten", bool(prov) and not miss))
    return checks


def self_test_provenance() -> list[tuple[str, bool]]:
    """The --run provenance cases and the lazy-fetch guard, each on a planted fixture. R is a fake Rscript that serves
    what runstatistics.rda would hold, and logs how it was started."""
    import importlib.util
    checks: list[tuple[str, bool]] = []
    genv = {**fixture_env(), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "t",
            "GIT_AUTHOR_EMAIL": "t@example.org", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.org"}

    def g(repo: Path, *args: str) -> str:
        return subprocess.run(["git", "-C", str(repo), "-c", "commit.gpgsign=false", *args], check=True,
                              capture_output=True, text=True, env=genv).stdout.strip()

    def line_of(text: str, key: str) -> str:
        return next((ln for ln in text.splitlines() if key in ln), "")

    def lock(path: Path, packages: dict) -> None:
        path.write_text(json.dumps({"Packages": packages}), encoding="utf-8")

    def desc(folder: Path, name: str, ver: str) -> None:
        (folder / name).mkdir(parents=True, exist_ok=True)
        (folder / name / "DESCRIPTION").write_text(f"Package: {name}\nVersion: {ver}\n", encoding="utf-8")

    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        # --- the model root: a git repository; c1 then c2 (HEAD), and c3 on no branch, a child of c1 ---
        root = t / "magpie"
        (root / "modules" / "10_land" / "a").mkdir(parents=True)
        (root / "core").mkdir()
        (root / "main.gms").write_text("* m\n", encoding="utf-8")
        (root / "core" / "x.gms").write_text("x\n", encoding="utf-8")
        (root / "modules" / "10_land" / "a" / "realization.gms").write_text("a\n", encoding="utf-8")
        try:
            subprocess.run(["git", "init", "-q", str(root)], check=True, capture_output=True, env=genv)
            g(root, "add", "-A")
            g(root, "commit", "-qm", "c1")
            c1 = g(root, "rev-parse", "HEAD")
            (root / "modules" / "10_land" / "a" / "realization.gms").write_text("a\nb\n", encoding="utf-8")
            g(root, "commit", "-qam", "c2")
            c2 = g(root, "rev-parse", "HEAD")
            c3 = g(root, "commit-tree", f"{c1}^{{tree}}", "-p", c1, "-m", "c3")
        except (subprocess.CalledProcessError, FileNotFoundError) as e:
            return [(f"the git fixture of the provenance cases could be built ({e})", False)]
        (root / "input").mkdir()
        (root / "input" / "info.txt").write_text(
            "Used data set: rev2_h12_magpie.tgz\nmd5sum: " + "b" * 32 + "\nRepository: x\n\n"
            "Used data set: extra_rev2.tgz\nmd5sum: " + "c" * 32 + "\nRepository: x\n", encoding="utf-8")
        lock(root / "input" / "renv.lock", {"madrat": {"Version": "1.0", "RemoteSha": "a" * 40},
                                            "mrx": {"Version": "1.0", "RemoteSha": "c" * 40},
                                            "mry": {"Version": "1.0", "RemoteSha": "d" * 40},
                                            "magpie4": {"Version": "2.0", "RemoteSha": "e" * 40}})
        cl = t / "clones"
        for name, ver in (("madrat", "1.0"), ("mrx", "1.0"), ("mry", "1.0"), ("magpie4", "2.0")):
            desc(cl, name, ver)
        agent = t / "agent"                                  # an agent repository with no clone_state.json
        agent.mkdir()
        # --- R: a fake Rscript that prints `<rda>.txt` and logs its first argument and folder ---
        fakebin, rlog = t / "fakebin", t / "r.log"
        fakebin.mkdir()
        (fakebin / "Rscript").write_text(
            "#!/bin/sh\n"
            f"printf '%s\\t%s\\n' \"$1\" \"$PWD\" >> '{rlog}'\n"
            "for a in \"$@\"; do last=\"$a\"; done\n"
            "/bin/cat \"$last.txt\"\n", encoding="utf-8")
        (fakebin / "Rscript").chmod(0o755)
        nobin = t / "nobin"
        nobin.mkdir()
        now = time.time()
        t0, t1 = now - 100000, now - 100000 + 200          # the run-end output window

        def run_folder(name: str, *, info: str | None, full: str, config: str | None = None, m4: dict | None = None,
                       stats: list[str] | None = None, submit: bool = True) -> Path:
            r = root / "output" / name
            r.mkdir(parents=True)
            if info is not None:
                (r / "info.txt").write_text(info, encoding="utf-8")
            (r / "full.gms").write_text(full, encoding="utf-8")
            (r / "config.yml").write_text(config or f"title: {name}\nmodel: main.gms\noutput:\n- output_check\n"
                                          f"- rds_report\nresults_folder: output/{name}\n", encoding="utf-8")
            if m4 is not None:
                lock(r / "renv.lock", {"magpie4": m4})
            if submit:
                (r / "submit.R").write_text('submit <- "direct"\nsys.source("output.R",envir=new.env())\n', encoding="utf-8")
            if stats is not None:
                (r / "runstatistics.rda").write_bytes(b"not read: the fake R serves the .txt beside it\n")
                (r / "runstatistics.rda.txt").write_text("\n".join(stats) + "\n", encoding="utf-8")
            return r

        def stats_lines(rev: str, status: list[str] | None = None, m4: str | None = "2.0", sha: bool = True) -> list[str]:
            """The session's magpie4 carries a repository, as an installed package's DESCRIPTION does (a bare one is of
            unknown source), and renv.lock's commit when `sha`."""
            out = [f"revision\t{rev}", f"timeOutputStart\t{t0:.3f}", f"timeOutputEnd\t{t1:.3f}"]
            out += [f"status\t{s}" for s in (status or ["On branch x", "Changes not staged for commit:",
                                                        "  (use \"git add <file>...\" to update what will be committed)",
                                                        " modified:   main.gms",
                                                        " modified:   modules/10_land/a/input.gms"])]
            return out + ([f"magpie4\t{m4}", "magpie4.Repository\thttps://example.org/r"]
                          + (["magpie4.RemoteSha\t" + "e" * 40] if sha else []) if m4 else [])

        headers = ('* origin: calcOutput("A", file = "f_a.cs3") (madrat 0.9 | mrx 0.9)\nparameter a;\n'
                   '* origin: calcOutput("B", file = "f_b.cs3") (madrat 0.9 | mrx 0.9)\n'
                   '* origin: calcOutput(type = "T", file = "f_t.cs4") (madrat 0.9 | madrat 0.9)\n'
                   "* origin: manual, literature review ,,,,\n"
                   "a = 1; origin: not a comment (madrat 0.1 | mrx 0.1)\n")
        run_info = ("Used data set: rev1_h12_magpie.tgz\nmd5sum: NA\nRepository: x\n\n"
                    "Used data set: extra_rev2.tgz\nmd5sum: NA\nRepository: x\n")
        runP = run_folder("runP", info=run_info, full=headers, m4={"Version": "2.0", "RemoteSha": "e" * 40},
                          stats=stats_lines(c1), config="title: orig\nmodel: main.gms\noutput:\n- output_check\n"
                          "- rds_report\nresults_folder: output/orig_name\nfiles2export:\n  start:\n  - input/info.txt\n"
                          "  - input/validation.mif\n")
        (runP / "validation.mif").write_text("v\n", encoding="utf-8")
        cli = [sys.executable, str(HERE)]
        penv = {**os.environ, "PATH": f"{fakebin}{os.pathsep}{os.environ.get('PATH', '')}"}
        rlog.unlink(missing_ok=True)
        pr = subprocess.run(cli + ["--magpie-root", str(root), "--run", str(runP), "--clones", str(cl), "--full"],
                            capture_output=True, text=True, env=penv)
        out = pr.stdout
        # --- the default output is compact: the verdict lines as --full prints them, short "what to do" lines, and
        # one line naming --full (release-8e) ---
        pc = subprocess.run(cli + ["--magpie-root", str(root), "--run", str(runP), "--clones", str(cl)],
                            capture_output=True, text=True, env=penv)
        comp, cut = pc.stdout, out.split("what the states mean and what to do:")[0]
        comp_lines = comp.splitlines()
        is_row = lambda x: bool(re.match(r"  (?:NOT THE RUN'S|UNKNOWN|MISMATCH|CLONE MISSING|PIN MISSING|LOCAL BUILD|"  # noqa: E731
                                         r"SOURCE UNKNOWN|OTHER WRITER|PARTLY|not counted) ", x))
        checks.append(("C1 default output: every line of --full up to the legend that is not a package row (the run"
                       " lines, the summary, the dated lockfiles) printed as --full prints it, no legend explanation, the"
                       " exit line, and a last line naming --full; the same exit code",
                       bool(cut.strip()) and all(x in comp_lines for x in cut.splitlines() if not is_row(x))
                       and "NOT THE RUN'S means" not in comp and "UNKNOWN means" not in comp
                       and "  exit 1: at least one clone or pin is missing" in comp
                       and bool(comp_lines) and comp_lines[-1].startswith("more: --full") and pc.returncode == pr.returncode))
        checks.append(("C4 default output: rows of one verdict and one pin source are one line naming each package's pin"
                       " and clone versions; a row with notes of its own (UNKNOWN's list) as --full prints it",
                       "  NOT THE RUN'S (origin headers in runP/full.gms) madrat pin 0.9 | clone 1.0; mrx pin 0.9 | clone"
                       " 1.0" in comp_lines
                       and "  UNKNOWN       mry (clone 1.0): no origin header in runP/full.gms" in comp_lines))
        checks.append(("C2 default output: a short line per state that occurred keeps what to do: NOT THE RUN'S (not the"
                       " version that made the run's inputs, never that no copy matches the run, say which version you"
                       " read), UNKNOWN (not known to be the run's), --run (a later report can come from another magpie4)",
                       "never that no copy matches the run" in line_of(comp, "NOT THE RUN'S:")
                       and "say which version you read" in line_of(comp, "NOT THE RUN'S:")
                       and "made the run's input data" in line_of(comp, "NOT THE RUN'S:")
                       and "without saying so" in line_of(comp, "UNKNOWN:")
                       and "does not prove" in line_of(comp, "--run:")))
        rules_of = lambda x: x[x.find(KEY_RULES_HEAD):].split("\nmore: --full")[0].rstrip("\n") if KEY_RULES_HEAD in x else ""   # noqa: E731
        c_leg, f_leg = len(comp) - len(cut) - len(rules_of(comp)), len(out) - len(cut) - len(rules_of(out))
        checks.append(("C3 default output: the legend part, the key rules aside, is under half of --full's and under"
                       " 1,500 characters; the key rules are under 1,400", c_leg < 1500 and c_leg < f_leg / 2
                       and 0 < len(rules_of(comp)) < 1400))
        checks.append(("C5 key rules: --run prints them, the same in the default output and with --full, after the exit"
                       " line; without --run neither prints them",
                       rules_of(comp) != "" and rules_of(comp) == rules_of(out)
                       and comp.index("  exit 1: ") < comp.index(KEY_RULES_HEAD)
                       and all(KEY_RULES_HEAD not in render(status(root, [cl], None, repo=agent), None, full=x)
                               for x in (True, False))))
        checks.append(("F1 --run, the run's data sets differ and its origin headers name older versions: those clones are"
                       " NOT THE RUN'S with the run's version, a package no header names is UNKNOWN, the summary says the"
                       " one clone not listed (magpie4) matches the run's records, no clearance to cite is printed, exit 1",
                       "  NOT THE RUN'S madrat         pin 0.9 (origin headers in runP/full.gms) | clone 1.0" in out
                       and "  NOT THE RUN'S mrx            pin 0.9 (origin headers in runP/full.gms) | clone 1.0" in out
                       and "  UNKNOWN       mry (clone 1.0): no origin header in runP/full.gms" in out
                       and "all 4 match" not in out and "  MISMATCH      magpie4" not in out
                       and "  the 1 clone(s) not listed match the run's records (magpie4: runP/renv.lock and the report"
                       " writer lines" in out
                       and "you may cite" not in out and "may be cited" not in out and pr.returncode == 1))
        checks.append(("F1 --run says the data sets DIFFER, names each side's, says input/renv.lock does not pin the"
                       " run's preprocessing, and that the run's versions cannot be read here unless the user has the"
                       " renv.lock of the run's input archives (the command is offered for their word)",
                       "DIFFER" in out and "run only: rev1_h12_magpie.tgz" in out and "checkout only: rev2_h12_magpie.tgz"
                       in out and "does not pin the run's preprocessing" in out
                       and "(as rev1_h12_magpie.tgz)" in line_of(out, "NOT THE RUN'S means")
                       and "clone_packages.py --renv-lock <that renv.lock>" in line_of(out, "NOT THE RUN'S means")
                       and "only on the user's word" in line_of(out, "NOT THE RUN'S means")
                       and "cannot be read here" in line_of(out, "NOT THE RUN'S means")))
        checks.append(("F1 --run names what each pin is (answers read '0 of N match their pin' as 'no copy matches the"
                       " run'): the summary says a preprocessing package's pin is the version that made the run's input"
                       " data and magpie4's the run's renv.lock; NOT THE RUN'S says it is not a comparison with the run's R"
                       " library, and has the answer say that the source it read is not that version (not 'the clone')",
                       "clones match their pin (the run's records: for a preprocessing package, the version that made the run's"
                       " input data; for magpie4, the run's renv.lock)" in out
                       and "not with the R library the run used (its renv.lock)" in line_of(out, "NOT THE RUN'S means")
                       and "never that no copy matches the run" in line_of(out, "NOT THE RUN'S means")
                       and "write that the source you read is not the version that made the run's inputs"
                       in line_of(out, "NOT THE RUN'S means")))
        og = origin_headers(runP / "full.gms")
        checks.append(("F1 origin headers: counted per package version (madrat's own calc under madrat too), madrat's"
                       " version over all of them, other origin lines apart, a line that is not a comment ignored, the"
                       " file names kept",
                       og == {"n": 3, "madrat": {"0.9": 3}, "packages": {"mrx": {"0.9": 2}, "madrat": {"0.9": 1}},
                              "files": {"mrx": {"0.9": ["f_a.cs3", "f_b.cs3"]}, "madrat": {"0.9": ["f_t.cs4"]}},
                              "other": 1}
                       and run_versions(og, "madrat") == {"0.9": 3} and run_versions(og, "mry") == {}
                       and origin_headers(t / "absent.gms") is None))
        same = compare_data(info_data_sets(root / "input" / "info.txt"), info_data_sets(root / "input" / "info.txt"))
        other_md5 = compare_data([{"name": "extra_rev2.tgz", "md5": "f" * 32}], [{"name": "extra_rev2.tgz", "md5": "c" * 32}])
        no_md5 = compare_data([{"name": "x.tgz", "md5": None}], [{"name": "x.tgz", "md5": "c" * 32}])
        checks.append(("F1 data sets: the same names and md5 sums are 'same'; another md5 sum under the same name is"
                       " 'differ' and named; an NA md5 sum is not compared: 'names' (it used to be 'same', which granted"
                       " the input lockfile to the run); a missing info.txt is 'unknown'",
                       same["state"] == "same" and same["md5_unchecked"] == []
                       and other_md5["state"] == "differ" and other_md5["md5_differ"] == ["extra_rev2.tgz"]
                       and no_md5["state"] == "names" and no_md5["state"] != "same" and no_md5["md5_unchecked"] == ["x.tgz"]
                       and compare_data(None, same and [{"name": "x", "md5": None}])["state"] == "unknown"
                       and info_data_sets(root / "input" / "info.txt") == [{"name": "rev2_h12_magpie.tgz", "md5": "b" * 32},
                                                                           {"name": "extra_rev2.tgz", "md5": "c" * 32}]))
        runQ = run_folder("runQ", info=(root / "input" / "info.txt").read_text(encoding="utf-8"),
                          full=headers.replace("0.9", "1.0"), m4={"Version": "1.5", "RemoteSha": "9" * 40}, stats=None)
        outQ = render(status(root, [cl], runQ, path_env=str(nobin), repo=agent), runQ)
        rowsQ = {r["package"]: r for r in status(root, [cl], runQ, path_env=str(nobin), repo=agent)["rows"]}
        checks.append(("F1 NEGATIVE CONTROL: the run's data sets are the checkout's and its origin headers name the"
                       " clones' versions: the rows keep input/renv.lock's verdict (match), and the summary says the"
                       " others match the run's records",
                       rowsQ["madrat"]["verdict"] == "match" and rowsQ["mrx"]["verdict"] == "match"
                       and rowsQ["mry"]["verdict"] == "match" and rowsQ["mrx"]["pin_source"] == "input/renv.lock"
                       and "the 3 clone(s) not listed match the run's records" in outQ and "NOT THE RUN'S" not in outQ))
        rec_two = {"origin": {"n": 3, "madrat": {"1.0": 3}, "packages": {"mrx": {"1.0": 2, "0.9": 1}}, "files": {},
                              "other": 0}, "data": {"state": "differ"}}
        v_two, f_two = run_judgement("mrx", "match", {}, {"version": "1.0"}, rec_two, runQ)
        v_cm, f_cm = run_judgement("mrx", "CLONE MISSING", {}, {}, rec_two, runQ)
        checks.append(("F1 headers that name two versions, one of them the clone's: PARTLY, with both versions and"
                       " counts; a package the headers name with no clone: CLONE MISSING at the run's versions",
                       v_two == "PARTLY" and f_two["pin_version"] == "1.0 (2), 0.9 (1)" and v_cm == "CLONE MISSING"
                       and f_cm["pin_source"] == "origin headers in runQ/full.gms"))
        v_pm, f_pm = run_judgement("mrw", "PIN MISSING", {}, {"version": "1.0"},
                                   {"origin": {"n": 1, "madrat": {"1.0": 1}, "packages": {"mrw": {"1.0": 1}}},
                                    "data": {"state": "same"}}, runQ)
        v_nf, f_nf = run_judgement("mrw", "match", {}, {"version": "1.0"}, {"origin": None, "data": {"state": "differ"}}, runQ)
        g_fail = gams_text({"state": "head", "commit": "a" * 40, "head": "a" * 40, "diff": None, "changed_at_start": []})
        checks.append(("F1/F4 edges: with the checkout's data sets, a package input/renv.lock does not name is pinned by"
                       " the origin headers (match at their version); without full.gms a package is UNKNOWN for that"
                       " reason; a git diff that fails is 'could not be computed', never 'no difference'",
                       v_pm == "match" and f_pm["pin_version"] == "1.0" and v_nf == "UNKNOWN"
                       and f_nf["pin_source"] == "no full.gms in runQ" and "could not be computed" in g_fail
                       and "no difference" not in g_fail and "equal the run's commit's" not in g_fail))
        # --- F2: a local build is never a match by version ---
        lk = t / "local.lock"
        lock(lk, {"pkA": {"Version": "1.0", "Source": "Local", "RemoteType": "local", "RemoteUrl": "local/pkA"},
                  "pkB": {"Version": "1.0", "Source": "Local", "RemoteType": "local", "RemoteSha": "a" * 40},
                  "pkC": {"Version": "1.0", "Source": "Repository"},
                  "pkD": {"Version": "1.0", "RemoteType": "local"},
                  "pkE": {"Version": "1.0", "Source": "Local"}})
        lp = lock_packages(lk)
        checks.append(("F2 verdict: an entry installed from a local folder (RemoteType local, or Source Local alone) is"
                       " LOCAL BUILD even at the clone's version; with a RemoteSha too (it used to be a match at that"
                       " commit: the folder may have held uncommitted changes); a repository entry is still judged by"
                       " version",
                       verdict(lp["pkA"], {"version": "1.0"}) == "LOCAL BUILD" and lp["pkA"]["url"] == "local/pkA"
                       and verdict(lp["pkD"], {"version": "1.0"}) == "LOCAL BUILD"
                       and verdict(lp["pkE"], {"version": "1.0"}) == "LOCAL BUILD"
                       and verdict(lp["pkB"], {"version": "1.0", "sha": "a" * 40}) == "LOCAL BUILD"
                       and verdict(lp["pkB"], {"version": "1.0", "sha": "a" * 40}) != "match"
                       and verdict(lp["pkC"], {"version": "1.0"}) == "match"
                       and verdict(lp["pkA"], {}) == "LOCAL BUILD"))
        runL = run_folder("runL", info=run_info, full=headers,
                          m4={"Version": "2.0", "Source": "Local", "RemoteType": "local", "RemoteUrl": "local/magpie4"},
                          stats=None)
        lock(runL / "2026-08-01T120000__output_check--rds_report__renv.lock",
             {"magpie4": {"Version": "2.0", "Source": "Local", "RemoteType": "local", "RemoteUrl": "local/magpie4"}})
        stL = status(root, [cl], runL, path_env=str(nobin), repo=agent)
        outL = render(stL, runL)
        checks.append(("F2 --run, the run lockfile's magpie4 is a local build at the clone's version: LOCAL BUILD with"
                       " its folder (not a match), the legend says it cannot be pinned or cloned here, and no"
                       " sync_magpie4_clone.py command is offered, also not for the dated lockfile, which is marked",
                       "  LOCAL BUILD   magpie4        pin 2.0, a local build at local/magpie4 (run lockfile (runL/renv.lock))"
                       " | clone 2.0" in outL and "cannot be pinned or cloned here" in line_of(outL, "LOCAL BUILD means")
                       and "sync_magpie4_clone.py --renv-lock" not in outL
                       and "| magpie4 2.0 (local build) (2026-08-01T120000__output_check--rds_report__renv.lock)" in outL
                       and "each dated file here records magpie4 as a local build" in outL))
        rootP = t / "magpieP"
        (rootP / "modules").mkdir(parents=True)
        (rootP / "main.gms").write_text("* m\n", encoding="utf-8")
        (rootP / "input").mkdir()
        lock(rootP / "input" / "renv.lock", {"mrz": {"Version": "1.0", "Source": "Local", "RemoteType": "local",
                                                     "RemoteUrl": "local/mrz"}})
        clz = t / "clz"
        desc(clz, "mrz", "1.0")
        stz = status(rootP, [clz], None, repo=agent)
        checks.append(("F2 every package, not only magpie4: a preprocessing package input/renv.lock pins as a local"
                       " build is LOCAL BUILD at the clone's version, and the exit is 1",
                       {r["package"]: r["verdict"] for r in stz["rows"]}.get("mrz") == "LOCAL BUILD" and exit_code(stz) == 1))
        # --- F3: reports and their writer ---
        checks.append(("F3 --run without a report: 'no report in this folder', no writer named; validation.mif listed"
                       " apart, as validation data the config copies in at run start, not a report",
                       "no report in this folder" in out and "  report writer: " not in out
                       and "validation.mif (modified " in out and "not a report of this run" in out
                       and "copies input/validation.mif in at run start" in out))
        runW = run_folder("runW", info=run_info, full=headers, m4={"Version": "2.0", "RemoteSha": "e" * 40},
                          stats=stats_lines(c2, m4="2.0"))
        for n in ("report.mif", "report.rds"):
            (runW / n).write_text("r\n", encoding="utf-8")

        def at(tm: float) -> str:
            return time.strftime("%Y-%m-%dT%H%M%S", time.localtime(tm))

        def dlock(run: Path, tm: float, scripts: str, m4: dict, mtime: float | None = None) -> Path:
            """A dated lockfile as output.R leaves it: named by its time here, with that file time (or `mtime`)."""
            f = run / f"{at(tm)}__{scripts}__renv.lock"
            lock(f, {"magpie4": m4})
            os.utime(f, (mtime if mtime is not None else tm,) * 2)
            return f

        def writers(tm: float, cfg: str | None = None) -> str:
            for n in ("report.mif", "report.rds"):
                os.utime(runW / n, (tm, tm))
            if cfg is not None:
                (runW / "config.yml").write_text(cfg, encoding="utf-8")
            return "\n".join(ln for ln in render(status(root, [cl], runW, path_env=str(fakebin), repo=agent), runW)
                             .splitlines() if ln.startswith("  report writer: "))
        dlock(runW, t0 + 20, "output_check--rds_report", {"Version": "2.0", "RemoteSha": "e" * 40})
        w_in = writers(t0 + 100)
        checks.append(("F3 reports modified inside the run-end output window (runstatistics.rda): the run-end step"
                       " wrote them in the run's own R session, whose magpie4 runstatistics.rda records; the dated"
                       " lockfile that step left is named",
                       w_in.startswith("  report writer: report.mif and report.rds were modified inside the run-end output"
                                       " window, so the run-end output step wrote them, in the run's own R session")
                       and "records that session's magpie4: 2.0" in w_in
                       and f"the dated lockfile that step left, {at(t0 + 20)}__output_check--rds_report__renv.lock" in w_in
                       and w_in.count("report writer") == 1))
        dlock(runW, t1 + 1000, "rds_report", {"Version": "2.1", "RemoteSha": "1" * 40})
        dlock(runW, t1 + 2000, "rds_report_iso", {"Version": "2.2", "RemoteSha": "2" * 40})
        w_mid = writers(t1 + 5000)
        checks.append(("F3 reports modified after the window: the newest dated lockfile that lists a script writing them"
                       " (by exact name) and is dated no later than the reports names the candidate; one for"
                       " rds_report_iso is passed over",
                       f"is {at(t1 + 1000)}__rds_report__renv.lock: its magpie4 2.1, commit 111111111 is the candidate"
                       in w_mid and "2.2" not in w_mid and "a later rerun that left no file" in w_mid
                       and "unknown" not in w_mid))
        dlock(runW, t1 + 9000, "rds_report", {"Version": "2.3", "RemoteSha": "3" * 40})
        w_later = writers(t1 + 5000)
        checks.append(("F3 a dated lockfile dated after the reports that lists a script writing them makes the writer"
                       " unknown, naming both magpie4s: that later output run did not write them, or their times are not"
                       " when they were written (it used to be passed over, and 2.1 named as the candidate alone)",
                       f"is {at(t1 + 1000)}__rds_report__renv.lock: its magpie4 2.1, commit 111111111 is the candidate"
                       in w_later and f"but {at(t1 + 9000)}__rds_report__renv.lock (magpie4 2.3, commit 333333333) is"
                       " dated after it" in w_later and "the magpie4 that wrote it is unknown" in w_later
                       and w_later.count("  report writer: ") == 2 and "2.2" not in w_later))
        w_none = writers(t1 + 500)
        checks.append(("F3 reports modified after the window with no dated lockfile of a later output run that lists a"
                       " script writing them: the writer is unknown, renv.lock's magpie4 for the case that leaves no file",
                       "report.rds was modified after the run-end output step, and no dated lockfile known to be dated"
                       " between that step and it lists a script writing it (rds_report, extra-rds_report_aggr_region): the"
                       " magpie4 that wrote it is unknown (renv.lock's magpie4 (2.0, commit eeeeeeeee) if" in w_none
                       and "snapshot equals renv.lock" in w_none))
        w_before = writers(t0 - 500)
        w_unlisted = writers(t0 + 100, cfg="title: runW\noutput:\n- output_check\nresults_folder: output/runW\n")
        checks.append(("F3 reports modified before the window are not the run-end step's; reports inside the window none"
                       " of whose writing scripts the config lists have an unknown writer",
                       "modified before the run-end output step began: not by this run's output step" in w_before
                       and "report.rds was modified inside the run-end output window, but the run's config.yml lists none"
                       " of the scripts that write it (rds_report, extra-rds_report_aggr_region) among the run-end output"
                       " scripts" in w_unlisted
                       and "unknown" in w_unlisted and "does not list rds_report" not in w_unlisted))
        # --- F4: the run's model commit ---
        rlines = [ln.split("\t") for ln in rlog.read_text(encoding="utf-8").splitlines()] if rlog.is_file() else []
        checks.append(("F4 R is started as Rscript --vanilla in a temporary folder outside the run folder and the model"
                       " tree, and the folder is removed",
                       bool(rlines) and all(a == "--vanilla" and find_magpie_root(Path(c)) is None and not Path(c).exists()
                                            and root not in Path(c).parents for a, c in rlines)))
        gP = line_of(out, "  gams: ")
        checks.append(("F4 gams: the run's commit (stats$revision) is an ancestor of HEAD: named, with the size of git diff"
                       " --shortstat (so labelled: it used to say --stat) against the working tree for modules, core and"
                       " main.gms; main.gms and an input.gms changed at run start are said to be rewritten from the"
                       " configuration and held in full.gms as run, with no caveat (the repository holds the run's"
                       " commit; the old 'cannot be told apart' clause is gone); the tree is not the run's code, naming"
                       " the file",
                       f"the run started at model commit {c1[:9]} (stats$revision in runstatistics.rda), an ancestor of"
                       f" HEAD {c2[:9]}" in gP and f"git diff --shortstat {c1[:9]} -- modules core main.gms, against the"
                       " working tree: 1 file changed" in gP and "git diff --stat" not in gP
                       and "main.gms and 1 input.gms file(s), which the start scripts rewrite from the run's configuration"
                       " at every start (lucode2::manipulateConfig); full.gms holds them as the run used them" in gP
                       and "cannot be told apart from that here" not in gP and "a hand edit to" not in gP
                       and "The tree is not the run's code (modules/10_land/a/realization.gms differ(s) here from the run's"
                       " commit, which the run had unchanged): the run's full.gms is the authority" in gP))

        def gams_for(rev: str, status_lines: list[str] | None = None) -> str:
            return gams_text(gams_record(root, {"revision": rev, "status": status_lines if status_lines is not None else
                                                ["On branch x", "nothing to commit, working tree clean"]}))
        g_head, g_absent, g_side = gams_for(c2), gams_for("f" * 40), gams_for(c3)
        g_noR = gams_text(gams_record(root, read_runstatistics(runP, path_env=str(nobin))))
        checks.append(("F4 gams: HEAD itself with no change at start is the run's commit; a commit this repository does"
                       " not hold makes the tree not KNOWN to be the run's code (it used to say 'is not': the content may"
                       " be equal); a commit HEAD does not descend from names the merge base; without R the commit is"
                       " unknown",
                       f"model commit {c2[:9]}" in g_head and "which is HEAD here" in g_head and "no difference" in g_head
                       and "equal the run's commit's" in g_head
                       and "which this repository does not hold" in g_absent
                       and "The tree is not known to be the run's code (this repository does not hold the run's commit)"
                       in g_absent and "The tree is not the run's code" not in g_absent
                       and f"does not descend from (merge base {c1[:9]})" in g_side
                       and "R is not available here (no Rscript on PATH)" in g_noR and "is unknown" in g_noR))
        st_long = ["On branch x", "Changes to be committed:", " new file:   modules/10_land/b/realization.gms",
                   "Changes not staged for commit:", " modified:   modules/10_land/a/input.gms", " modified:   main.gms",
                   " modified:   core/x.gms", " modified:   renv/activate.R", "", "Untracked files:", " core/new.gms"]
        g_long = gams_record(root, {"revision": c2, "status": st_long})
        checks.append(("F4 git status at run start: staged, unstaged and untracked files in modules/, core/ and main.gms"
                       " are kept, files elsewhere are not, sorted by what the start scripts rewrite: main.gms and"
                       " input.gms from the configuration (no longer dropped: a hand edit to an input.gms is named),"
                       " realization.gms among the regenerated sections, the rest changed before the run; a status in"
                       " another language is 'could not be read', never 'no change'",
                       g_long["changed_at_start"] == ["modules/10_land/b/realization.gms", "modules/10_land/a/input.gms",
                                                      "main.gms", "core/x.gms", "core/new.gms"]
                       and g_long["start_config"] == ["modules/10_land/a/input.gms", "main.gms"]
                       and g_long["start_sections"] == ["modules/10_land/b/realization.gms"]
                       and g_long["start_other"] == ["core/x.gms", "core/new.gms"]
                       and "could not be read" in gams_for(c2, ["Auf Branch x", "Änderungen, die nicht zum Commit"
                                                                " vorgesehen sind:", " geändert:   core/x.gms"])))
        # --- F7: a recorded fallback ---
        gclone = t / "fbclones" / "mrf"
        gclone.mkdir(parents=True)
        (gclone / "DESCRIPTION").write_text("Package: mrf\nVersion: 0.52.1\n", encoding="utf-8")
        subprocess.run(["git", "init", "-q", str(gclone)], check=True, capture_output=True, env=genv)
        g(gclone, "add", "-A")
        g(gclone, "commit", "-qm", "x")
        fsha = g(gclone, "rev-parse", "HEAD")
        rootF = t / "magpieF"
        (rootF / "modules").mkdir(parents=True)
        (rootF / "main.gms").write_text("* m\n", encoding="utf-8")
        (rootF / "input").mkdir()
        lock(rootF / "input" / "renv.lock", {"mrf": {"Version": "0.51.1", "RemoteSha": "9" * 40},
                                             "mrg": {"Version": "1.0", "RemoteSha": "8" * 40}})
        desc(t / "fbclones", "mrg", "0.9")
        agentF = t / "agentF"
        (agentF / "preproc" / "project").mkdir(parents=True)
        (agentF / "preproc" / "project" / "clone_state.json").write_text(json.dumps({"bootstrap_fallbacks": [
            {"pkg": "mrf", "requested_sha": "9" * 40, "actual_sha": fsha, "requested_version": "0.51.1",
             "reason": "renv_lock_sha_unavailable_on_github"}]}), encoding="utf-8")
        outF = render(status(rootF, [t / "fbclones"], None, repo=agentF))
        lone = t / "fbonly"
        lone.mkdir()
        (lone / "mrf").symlink_to(gclone, target_is_directory=True)
        out_lone = render(status(rootF, [lone], None, repo=agentF))
        checks.append(("F7 a MISMATCH clone_state.json records as a fallback (pinned commit and tag not on GitHub):"
                       " marked, the legend says a re-clone gives the same fallback and offers no clone_packages.py for"
                       " it; a MISMATCH beside it with no record still gets the command",
                       "  MISMATCH      mrf            pin 0.51.1 (input/renv.lock) | clone 0.52.1 (recorded fallback)" in outF
                       and "A re-clone gives the same fallback" in outF and "mrf 0.51.1: neither the pinned commit nor a"
                       " tag of its version was on GitHub" in outF
                       and "`python3 magpie-agent/preproc/scripts/clone_packages.py`" in line_of(outF, "MISMATCH means")
                       and "clone_packages.py" not in line_of(out_lone, "MISMATCH means")
                       and "A re-clone gives the same fallback" in out_lone))
        # --- F6: the checkout without a renv library ---
        rootN = t / "magpieN"
        (rootN / "modules").mkdir(parents=True)
        (rootN / "main.gms").write_text("* m\n", encoding="utf-8")
        (rootN / "input").mkdir()
        m4c = t / "m4c" / "magpie4"
        m4c.mkdir(parents=True)
        (m4c / "DESCRIPTION").write_text("Package: magpie4\nVersion: 2.0\n", encoding="utf-8")
        subprocess.run(["git", "init", "-q", str(m4c)], check=True, capture_output=True, env=genv)
        g(m4c, "add", "-A")
        g(m4c, "commit", "-qm", "x")
        msha = g(m4c, "rev-parse", "HEAD")
        lock(rootN / "input" / "renv.lock", {"magpie4": {"Version": "2.0", "RemoteSha": msha}})
        n_eq = render(status(rootN, [m4c.parent], None, repo=agent))
        lock(rootN / "input" / "renv.lock", {"magpie4": {"Version": "1.9", "RemoteSha": "7" * 40}})
        n_ne = render(status(rootN, [m4c.parent], None, repo=agent))
        checks.append(("F6 a checkout with no renv library: the PIN MISSING legend says there is no pin to compare and"
                       " whether the clone is input/renv.lock's magpie4 (equal commit: equals; another: is not)",
                       "there is no renv library in the model root, so no pin to compare; the clone equals input/renv.lock's"
                       f" magpie4 (2.0, commit {msha[:9]})" in n_eq
                       and "the clone is not input/renv.lock's magpie4 (1.9, commit 777777777)" in n_ne))
        checks.append(("F6b no renv library, the clone at input/renv.lock's commit: the row says there is no installed magpie4"
                       " to compare and that the clone is at input/renv.lock's pin, to be cited as that version; the legend"
                       " says the same and not 'may be any version'; a clone at another commit is not called citable",
                       "  PIN MISSING   magpie4        pin - (no installed magpie4: the model root has no renv library to"
                       f" compare against) | clone 2.0, at input/renv.lock's pin (2.0, commit {msha[:9]}), so cite it as"
                       " that version" in n_eq
                       and "PIN MISSING for magpie4 here means no installed magpie4 to compare against" in n_eq
                       and "may be any version" not in n_eq and "exit 1" in n_eq
                       and "  PIN MISSING   magpie4        pin - (no installed magpie4: the model root has no renv library to"
                       " compare against) | clone 2.0\n" in n_ne + "\n"
                       and "cite it as that version" not in n_ne and "may be any version" in n_ne))
        # --- F8: no renv.lock; not a run folder ---
        runN = run_folder("runN", info=run_info, full=headers, m4=None, stats=stats_lines(c2, m4="2.0", sha=False))
        outN = render(status(root, [cl], runN, path_env=str(fakebin), repo=agent), runN)
        notrun = root / "output" / "notrun"
        notrun.mkdir()
        (notrun / "renv.lock").write_text("{}", encoding="utf-8")
        pn = subprocess.run(cli + ["--magpie-root", str(root), "--run", str(notrun)], capture_output=True, text=True, env=penv)
        checks.append(("F8 --run on a folder without renv.lock: the PIN MISSING legend points to runstatistics.rda"
                       " (stats$setup_info$sessionInfo) and names the magpie4 it records; a folder that is neither has"
                       " full.gms nor config.yml is refused (exit 2)",
                       "runN/renv.lock is absent" in line_of(outN, "PIN MISSING means")
                       and "runstatistics.rda (stats$setup_info$sessionInfo): 2.0, by version only"
                       in line_of(outN, "PIN MISSING means")
                       and pn.returncode == 2 and "not a run folder" in pn.stderr and "exit 2: nothing was compared" in pn.stderr))
        # --- F9: the hub names what this tool reads ---
        records = REPO / "rules" / "run_provenance.md"
        records = records.read_text(encoding="utf-8") if records.is_file() else ""
        reading = (REPO / "rules" / "reading_outputs.md")
        reading = reading.read_text(encoding="utf-8") if reading.is_file() else ""
        checks.append(("F9 rules/run_provenance.md names the runstatistics.rda fields this tool reads (stats$revision,"
                       " stats$setup_info$sessionInfo, timeOutputStart and timeOutputEnd), the run-end dated lockfile, the"
                       " deleted identical snapshot and a renamed folder's results_folder; rules/reading_outputs.md says a"
                       " LOCAL BUILD cannot be cloned",
                       all(k in records for k in ("stats$revision", "stats$setup_info$sessionInfo", "timeOutputStart",
                                                "timeOutputEnd", "results_folder", "deletes the copy", "output window"))
                       and "setup_info$sessionInfo`)" not in records.replace("stats$setup_info$sessionInfo", "")
                       and "LOCAL BUILD" in reading))
        # --- F5: no git command on a clone fetches ---
        real_git = shutil.which("git")
        shim, glog = t / "shim", t / "git.log"
        shim.mkdir()
        (shim / "git").write_text("#!/bin/sh\n"
                                  f"printf '%s %s\\n' \"${{GIT_NO_LAZY_FETCH:-unset}}\" \"${{GIT_ALLOW_PROTOCOL:-unset}}\" >> '{glog}'\n"
                                  f"exec '{real_git}' \"$@\"\n", encoding="utf-8")
        (shim / "git").chmod(0o755)
        mods = {}
        for rel in ("preproc/scripts/check_index_freshness.py", "preproc/scripts/clone_packages.py", "gen/sync_magpie4_clone.py"):
            try:
                spec = importlib.util.spec_from_file_location("pins_t_" + Path(rel).stem, REPO / rel)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                mods[rel] = mod
            except Exception:  # noqa: BLE001 - a module that cannot be loaded fails the check below
                pass
        saved_path = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{shim}{os.pathsep}{saved_path}"
        try:
            got = [clone_state(gclone).get("sha") == fsha, git_out(gclone, "rev-parse", "HEAD") == fsha]
            if "preproc/scripts/check_index_freshness.py" in mods:
                got.append(mods["preproc/scripts/check_index_freshness.py"].clone_heads(gclone.parent, ["mrf"]) == {"mrf": fsha})
            for rel in ("preproc/scripts/clone_packages.py", "gen/sync_magpie4_clone.py"):
                if rel in mods:
                    got.append(mods[rel].current_sha(gclone, full=True) == fsha)
        finally:
            os.environ["PATH"] = saved_path
        seen = glog.read_text(encoding="utf-8").splitlines() if glog.is_file() else []
        checks.append(("F5 every git command the tools run on a clone sets GIT_NO_LAZY_FETCH=1 and GIT_ALLOW_PROTOCOL=none"
                       " (a shim git logs them): pins.clone_state and git_out, check_index_freshness.clone_heads,"
                       " clone_packages.current_sha, sync_magpie4_clone.current_sha",
                       len(mods) == 3 and all(got) and len(got) == 5 and len(seen) == 5
                       and all(s == "1 none" for s in seen)))
        remote, part = t / "remote", t / "partial"
        try:
            subprocess.run(["git", "init", "-q", str(remote)], check=True, capture_output=True, env=genv)
            g(remote, "config", "uploadpack.allowFilter", "true")
            (remote / "a.R").write_text("one\n", encoding="utf-8")
            g(remote, "add", "a.R")
            g(remote, "commit", "-qm", "one")
            (remote / "a.R").write_text("two\n", encoding="utf-8")
            g(remote, "commit", "-qam", "two")
            subprocess.run(["git", "clone", "-q", "--filter=blob:none", remote.as_uri(), str(part)], check=True,
                           capture_output=True, env=genv)
            guarded = git_out(part, "show", "HEAD~1:a.R")
            present = git_out(part, "show", "HEAD:a.R")
            after = subprocess.run(["git", "-C", str(part), "cat-file", "-e", "HEAD~1:a.R"], capture_output=True,
                                   env={**genv, **NO_FETCH}).returncode
            ok5 = guarded is None and present == "two" and after != 0
        except (subprocess.CalledProcessError, FileNotFoundError) as e:
            ok5 = False
            guarded = str(e)
        checks.append(("F5 on a partial (blobless) clone of a reachable remote, a read of another version's file fails"
                       " instead of fetching it (the object stays absent), and a file of the checked-out version reads",
                       ok5))
        # --- F10: rules/run_provenance.md's unchanged-file test, run as written from a model root
        # that sits inside a larger repository, checked out with CRLF line ends under `* text=auto` (as on Windows) ---
        prov = REPO / "rules" / "run_provenance.md"
        prov = " ".join(prov.read_text(encoding="utf-8").split()) if prov.is_file() else ""
        cmds = re.findall(r"`((?:GIT_\w+=\S+ )*git (?:cat-file|show) [^`]*<file>[^`]*\| cmp[^`]*"
                          r"|git (?:cat-file -e|rev-parse) [^`]*<file>[^`]*)`", prov)
        outer = t / "outer"
        mroot = outer / "magpie"
        res10: dict[str, tuple[int, int]] = {}
        crlf = False
        try:
            (mroot / "modules" / "m").mkdir(parents=True)
            (mroot / ".gitattributes").write_text("* text=auto\n", encoding="utf-8")
            for name in ("same", "edited", "deleted"):
                (mroot / "modules" / "m" / f"{name}.gms").write_text("a\nb\n", encoding="utf-8")
            subprocess.run(["git", "init", "-q", str(outer)], check=True, capture_output=True, env=genv)
            g(outer, "add", "-A")
            g(outer, "commit", "-qm", "one")
            rev10 = g(outer, "rev-parse", "HEAD")
            g(outer, "config", "core.autocrlf", "true")
            for name in ("same", "edited", "deleted"):
                (mroot / "modules" / "m" / f"{name}.gms").unlink()
            g(outer, "checkout", "--", ".")
            crlf = (mroot / "modules" / "m" / "same.gms").read_bytes() == b"a\r\nb\r\n"
            (mroot / "modules" / "m" / "edited.gms").write_bytes(b"a\r\nB\r\n")
            (mroot / "modules" / "m" / "deleted.gms").unlink()
            if len(cmds) == 2 and "| cmp" not in cmds[0] and "| cmp" in cmds[1]:
                for name in ("same", "edited", "deleted", "absent"):
                    rc = [subprocess.run(["bash", "-c", c.replace("<rev>", rev10).replace("<file>", f"modules/m/{name}.gms")],
                                         cwd=mroot, capture_output=True, env=genv).returncode for c in cmds]
                    res10[name] = (rc[0], rc[1])
        except (subprocess.CalledProcessError, FileNotFoundError, OSError):
            pass
        checks.append(("F10 rules/run_provenance.md's unchanged-file test, run as written from a model"
                       " root inside a larger repository, with CRLF line ends under `* text=auto`: the file is found at"
                       " the run's commit, and cmp gives 0 unchanged, 1 changed, 2 deleted; a path not at the commit"
                       " fails the first command",
                       crlf and res10.get("same") == (0, 0) and res10.get("edited", (1, 0)) == (0, 1)
                       and res10.get("deleted", (1, 0)) == (0, 2) and res10.get("absent", (0, 0))[0] != 0))
        # --- F11-F13: commands 1, 2 and 5 of rules/run_provenance.md, extracted and run as written (bash, and zsh where
        # it exists) from the model root in a partial (blob:none) clone, nested in a larger repository ---
        shells = [s for s in ("bash", "zsh") if shutil.which(s)]
        cmd1 = cmds[0] if len(cmds) == 2 else ""
        cmp1 = cmds[1] if len(cmds) == 2 else ""
        cmd2 = next(iter(re.findall(r"`(git diff [^`]*'<rev>' HEAD[^`]*)`", prov)), "")
        cmd5 = next(iter(re.findall(r"`(python3 -c [^`]*)`", prov)), "")
        cmd3 = next(iter(re.findall(r"`((?:GIT_\w+=\S+ )*git show [^`]*<file>[^`]*)`", prov)), "")
        src11, part11 = t / "src11", t / "part11"
        r11 = {}

        def sh(shell: str, cmd: str, cwd: Path) -> subprocess.CompletedProcess:
            return subprocess.run([shell, "-c", cmd], cwd=cwd, capture_output=True, text=True, env=genv)

        def missing(repo: Path) -> int:
            out = subprocess.run(["git", "-C", str(repo), "rev-list", "--objects", "--missing=print", "--all"],
                                 capture_output=True, text=True, env={**genv, **NO_FETCH}).stdout
            return sum(1 for x in out.splitlines() if x.startswith("?"))
        try:
            m11 = src11 / "magpie" / "modules" / "m"
            m11.mkdir(parents=True)
            (src11 / "magpie" / "magpie-agent").mkdir()
            (src11 / "magpie" / "magpie-agent" / "k").write_text("k\n", encoding="utf-8")
            (src11 / "magpie" / "main.gms").write_text("* m\n", encoding="utf-8")
            (m11 / "edited.gms").write_text("e1\ne2\n", encoding="utf-8")
            (m11 / "old.gms").write_text("o1\no2\no3\no4\no5\no6\n", encoding="utf-8")
            subprocess.run(["git", "init", "-q", str(src11)], check=True, capture_output=True, env=genv)
            g(src11, "config", "uploadpack.allowFilter", "true")
            g(src11, "add", "-A")
            g(src11, "commit", "-qm", "one")
            rev11 = g(src11, "rev-parse", "HEAD")
            (m11 / "edited.gms").write_text("e1\nE2\n", encoding="utf-8")
            (m11 / "old.gms").rename(m11 / "new.gms")         # a rename with an edit: rename detection reads blobs
            (m11 / "new.gms").write_text("o1\no2\no3\no4\no5\nO6\n", encoding="utf-8")
            g(src11, "add", "-A")
            g(src11, "commit", "-qm", "two")
            subprocess.run(["git", "clone", "-q", "--filter=blob:none", src11.as_uri(), str(part11)], check=True,
                           capture_output=True, env=genv)
            root11 = part11 / "magpie"
            r11["missing0"] = missing(part11)
            away = t / "src11.away"

            def subst(c: str, f: str) -> str:
                return c.replace("<rev>", rev11).replace("<file>", f)
            for phase in ("offline", "online"):
                if phase == "offline":
                    src11.rename(away)
                for shell in shells:
                    pres = sh(shell, subst(cmd1, "modules/m/edited.gms"), root11).returncode
                    nope = sh(shell, subst(cmd1, "modules/m/nope.gms"), root11).returncode
                    comp = sh(shell, subst(cmp1, "modules/m/edited.gms"), root11)
                    two = sh(shell, subst(cmd2, ""), root11)
                    three = sh(shell, subst(cmd3, "modules/m/edited.gms"), root11)
                    names = [ln.split()[-1] for ln in two.stdout.splitlines() if "modules/" in ln]
                    fed = [sh(shell, subst(cmd1, n), root11).returncode for n in names if "new.gms" not in n]
                    r11[(phase, shell)] = dict(pres=pres, nope=nope, comp_err=comp.stderr, two_rc=two.returncode,
                                               two=two.stdout, names=names, fed=fed, three=three)
                if phase == "offline":
                    away.rename(src11)
            r11["missing1"] = missing(part11)
            run11 = t / "run11"
            run11.mkdir()
            lock(run11 / "renv.lock", {"magpie4": {"Version": "2.74.1"}})
            lock(run11 / "2026-05-24_15-00-00__rds_report__renv.lock", {"magpie4": {"Version": "2.74.1"}})
            lock(run11 / "2026-06-01_10-00-00__rds_report__renv.lock", {"magpie4": {"Version": "2.80.0", "RemoteSha": "f" * 40}})
            for shell in shells:
                r11[("five", shell)] = sh(shell, cmd5.replace("<run>", str(run11)), t)
        except (subprocess.CalledProcessError, FileNotFoundError, OSError) as e:
            r11["error"] = str(e)
        runs11 = [v for k, v in r11.items() if isinstance(k, tuple) and k[0] in ("offline", "online")]
        checks.append(("F11 rules/run_provenance.md commands 1 and 2, run as written on a partial (blob:none) clone whose"
                       " run-commit version of a changed file is not stored: offline and online, the file is found at"
                       " the run's commit (a path not there is not); the compare does not fetch (git's own error, no"
                       " promisor remote named; the rule says to report 'could not read the committed file (partial"
                       " clone, offline)'); command 2 lists the changes (a rename with an edit included); command 3's"
                       " read of the run's version fails the same way; nothing is fetched", bool(shells) and "error" not in r11 and len(runs11) == 2 * len(shells)
                       and all(v["pres"] == 0 and v["nope"] != 0 and v["comp_err"].strip()
                               and "promisor" not in v["comp_err"] and v["two_rc"] == 0
                               and v["three"].returncode != 0 and "promisor" not in v["three"].stderr
                               and "M\tmodules/m/edited.gms" in v["two"] for v in runs11)
                       and "could not read the committed file (partial clone, offline)" in prov
                       and r11.get("missing0", 0) > 0 and r11.get("missing1") == r11.get("missing0")))
        checks.append(("F12 rules/run_provenance.md command 2, run as written from a model root inside"
                       " a larger repository, prints paths from the model root that command 1 then finds at the run's"
                       " commit", bool(runs11) and all(v["names"] and not any(n.startswith("magpie/") for n in v["names"])
                                                       and v["fed"] and all(rc == 0 for rc in v["fed"]) for v in runs11)))
        fives = [v for k, v in r11.items() if isinstance(k, tuple) and k[0] == "five"]
        checks.append(("F13 rules/run_provenance.md command 5, run as written in bash and zsh on a run folder with renv.lock"
                       " and two dated *__renv.lock files: it prints every file by name with its magpie4 version, the"
                       " later output run's 2.80.0 included", len(fives) == len(shells) > 0
                       and all(v.returncode == 0 and len(v.stdout.splitlines()) == 3
                               and v.stdout.splitlines()[0].startswith("renv.lock ")
                               and "2026-06-01_10-00-00__rds_report__renv.lock" in v.stdout.splitlines()[2]
                               and "'2.80.0'" in v.stdout.splitlines()[2] for v in fives)))
        # --- F14: the gams line on that partial clone (git_out never fetches): the shortstat cannot be computed without
        # the old contents, but the name list decides whether the tree is the run's code ---
        try:                                             # a clone of its own: F11 may have fetched (the old rule did)
            part14 = t / "part14"
            subprocess.run(["git", "clone", "-q", "--filter=blob:none", src11.as_uri(), str(part14)], check=True,
                           capture_output=True, env=genv)
            g14 = gams_record(part14 / "magpie", {"revision": rev11, "status": ["nothing to commit, working tree clean"]})
            txt14 = gams_text(g14)
        except Exception as e:  # noqa: BLE001 - a crash fails the check below
            g14, txt14 = {}, str(e)
        checks.append(("F14 on a partial clone that lacks the run's file contents, the gams line decides from git's name"
                       " list (the renamed file under both its names): the tree is not the run's code, with line counts"
                       " not available, instead of 'could not be computed' and an unknown tree",
                       g14.get("tree") == "not" and g14.get("diff") is None
                       and g14.get("tree_only") == ["modules/m/edited.gms", "modules/m/new.gms", "modules/m/old.gms"]
                       and "line counts not available" in txt14 and "could not be computed" not in txt14))
        checks.append(("F14b the gams line lists a file absent from the run's commit (the rename's new name) as new since"
                       " the run's commit, never as one 'the run had unchanged'",
                       "modules/m/new.gms is new here since the run's commit (not in it)" in txt14
                       and "modules/m/edited.gms, modules/m/old.gms differ(s) here" in txt14))
        # --- F15: a shallow clone: the run's commit fetched later is held, yet descent cannot be seen; not held, it may lie
        # beyond the depth ---
        src15, sh15 = t / "src15", t / "shallow15"
        try:
            (src15 / "modules").mkdir(parents=True)
            (src15 / "core").mkdir()
            (src15 / "main.gms").write_text("* m\n", encoding="utf-8")
            (src15 / "modules" / "a.gms").write_text("1\n", encoding="utf-8")
            subprocess.run(["git", "init", "-q", str(src15)], check=True, capture_output=True, env=genv)
            g(src15, "config", "uploadpack.allowAnySHA1InWant", "true")
            g(src15, "add", "-A")
            g(src15, "commit", "-qm", "one")
            run15 = g(src15, "rev-parse", "HEAD")
            (src15 / "modules" / "b.gms").write_text("2\n", encoding="utf-8")
            g(src15, "add", "-A")
            g(src15, "commit", "-qm", "two")
            subprocess.run(["git", "clone", "-q", "--depth", "1", src15.as_uri(), str(sh15)], check=True,
                           capture_output=True, env=genv)
            not_held = gams_text(gams_record(sh15, {"revision": run15, "status": []}))
            g(sh15, "fetch", "-q", "--depth", "1", "origin", run15)
            g15 = gams_record(sh15, {"revision": run15, "status": []})
            held = gams_text(g15)
        except Exception as e:  # noqa: BLE001
            g15, held, not_held = {}, str(e), ""
        checks.append(("F15 in a shallow clone, a run's commit fetched later is held but descent is unknown (not 'does not"
                       " descend from'), and an absent commit may lie beyond the depth; both name `git fetch --unshallow`",
                       g15.get("state") == "shallow" and "does not descend from" not in held
                       and "shallow clone" in held and "git fetch --unshallow" in held
                       and "does not hold" in not_held and "shallow clone" in not_held
                       and "git fetch --unshallow" in not_held))
    return checks


def self_test_round1() -> list[tuple[str, bool]]:
    """The cases of the first fix round of --run (audit findings R1-1 to R1-16), each failing on the code before it, on
    planted fixtures. R is the fake Rscript of self_test_provenance; the real-R case runs when R is on PATH (it fails
    instead of skipping when MAGPIE_AGENT_REQUIRE_R=1)."""
    checks: list[tuple[str, bool]] = []
    genv = {**fixture_env(), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "t",
            "GIT_AUTHOR_EMAIL": "t@example.org", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.org"}

    def g(repo: Path, *args: str) -> str:
        return subprocess.run(["git", "-C", str(repo), "-c", "commit.gpgsign=false", *args], check=True,
                              capture_output=True, text=True, env=genv).stdout.strip()

    def line_of(text: str, key: str) -> str:
        return next((ln for ln in text.splitlines() if key in ln), "")

    def lock(path: Path, packages: dict) -> None:
        path.write_text(json.dumps({"Packages": packages}), encoding="utf-8")

    def desc(folder: Path, name: str, ver: str, extra: str = "") -> None:
        (folder / name).mkdir(parents=True, exist_ok=True)
        (folder / name / "DESCRIPTION").write_text(f"Package: {name}\nVersion: {ver}\n{extra}", encoding="utf-8")

    def at(tm: float) -> str:
        return time.strftime("%Y-%m-%dT%H%M%S", time.localtime(tm))

    def dlock(run: Path, tm: float, scripts: str, m4: dict, mtime: float | None = None) -> Path:
        f = run / f"{at(tm)}__{scripts}__renv.lock"
        lock(f, {"magpie4": m4})
        os.utime(f, (mtime if mtime is not None else tm,) * 2)
        return f

    def wlines(text: str) -> list[str]:
        return [ln for ln in text.splitlines() if ln.startswith("  report writer: ")]

    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        root = t / "magpie"
        for d in ("modules/10_land/a", "modules/56_x/y", "core", "scripts"):
            (root / d).mkdir(parents=True)
        (root / "main.gms").write_text("* m\n", encoding="utf-8")
        (root / "core" / "x.gms").write_text("x\n", encoding="utf-8")
        (root / "core" / "sets.gms").write_text("sets\n", encoding="utf-8")
        (root / "modules" / "56_x" / "y" / "sets.gms").write_text("s\n", encoding="utf-8")
        (root / "modules" / "10_land" / "a" / "sets.gms").write_text("s\n", encoding="utf-8")
        (root / "modules" / "10_land" / "a" / "input.gms").write_text("i\n", encoding="utf-8")
        (root / "scripts" / "start_functions.R").write_text(
            '.u <- function() {\n  gms::writeSets(sets, "core/sets.gms")\n'
            '  gms::writeSets(sets , "modules/56_x/y/sets.gms")\n}\n', encoding="utf-8")
        try:
            subprocess.run(["git", "init", "-q", str(root)], check=True, capture_output=True, env=genv)
            g(root, "add", "-A")
            g(root, "commit", "-qm", "c1")
            c1 = g(root, "rev-parse", "HEAD")
        except (subprocess.CalledProcessError, FileNotFoundError) as e:
            return [(f"the git fixture of the round-1 cases could be built ({e})", False)]
        (root / "input").mkdir()
        info = "Used data set: d1.tgz\nmd5sum: " + "b" * 32 + "\n"
        (root / "input" / "info.txt").write_text(info, encoding="utf-8")
        lock(root / "input" / "renv.lock", {"madrat": {"Version": "1.0", "RemoteSha": "a" * 40}})
        cl = t / "clones"
        desc(cl, "madrat", "1.0")
        desc(cl, "magpie4", "2.0")
        agent = t / "agent"
        agent.mkdir()
        fakebin = t / "fakebin"
        fakebin.mkdir()
        (fakebin / "Rscript").write_text("#!/bin/sh\nfor a in \"$@\"; do last=\"$a\"; done\n/bin/cat \"$last.txt\"\n",
                                         encoding="utf-8")
        (fakebin / "Rscript").chmod(0o755)
        now = time.time()
        t0, t1 = now - 100000, now - 100000 + 200
        header = '* origin: calcOutput("A", file = "a.cs3") (madrat 1.0 | madrat 1.0)\n'
        clean = ["status\tOn branch x", "status\tnothing to commit, working tree clean"]

        def stats(m4: str | None = "2.0", extra: list[str] | None = None, window: bool = True) -> list[str]:
            """Without `extra`, the session's magpie4 carries a repository (and, at 2.0, renv.lock's commit), as an
            installed package's DESCRIPTION does; `extra` gives its fields instead."""
            out = [f"revision\t{c1}"] + ([f"timeOutputStart\t{t0:.3f}", f"timeOutputEnd\t{t1:.3f}"] if window else [])
            fields = extra if extra is not None else (["magpie4.Repository\thttps://example.org/r"]
                                                      + (["magpie4.RemoteSha\t" + "e" * 40] if m4 == "2.0" else []))
            return out + clean + ([f"magpie4\t{m4}"] if m4 else []) + fields

        def run_folder(name: str, *, m4: dict | None = None, st: list[str] | None = None, reports: dict | None = None,
                       info_txt: str = info, full: str = header, output: str = "- output_check\n- rds_report\n") -> Path:
            r = root / "output" / name
            r.mkdir(parents=True)
            (r / "info.txt").write_text(info_txt, encoding="utf-8")
            (r / "full.gms").write_text(full, encoding="utf-8")
            (r / "config.yml").write_text(f"title: {name}\noutput:\n{output}results_folder: output/{name}\n",
                                          encoding="utf-8")
            (r / "submit.R").write_text('submit <- "direct"\nsys.source("output.R",envir=new.env())\n', encoding="utf-8")
            if m4 is not None:
                lock(r / "renv.lock", {"magpie4": m4})
            if st is not None:
                (r / "runstatistics.rda").write_bytes(b"not read: the fake R serves the .txt beside it\n")
                (r / "runstatistics.rda.txt").write_text("\n".join(st) + "\n", encoding="utf-8")
            for f, tm in (reports or {}).items():
                (r / f).write_text("r\n", encoding="utf-8")
                os.utime(r / f, (tm, tm))
            return r

        cli = [sys.executable, str(HERE)]
        penv = {**os.environ, "PATH": f"{fakebin}{os.pathsep}{os.environ.get('PATH', '')}"}

        def show(r: Path) -> tuple[str, int]:
            p = subprocess.run(cli + ["--magpie-root", str(root), "--run", str(r), "--clones", str(cl), "--full"],
                               capture_output=True, text=True, env=penv)
            return p.stdout, p.returncode

        def stat(r: Path, clones: Path = cl) -> dict:
            return status(root, [clones], r, path_env=str(fakebin), repo=agent)

        E = {"Version": "2.0", "RemoteSha": "e" * 40}
        # --- R1-1: the magpie4 verdict follows the report writer ---
        r_o = run_folder("runO", m4=E, st=stats("2.1", ["magpie4.RemoteType\trepository", "magpie4.RemoteSha\t" + "1" * 40]),
                         reports={"report.mif": t0 + 50, "report.rds": t0 + 50})
        out_o, rc_o = show(r_o)
        checks.append(("R1-1 the run-end R session's magpie4 (2.1, from stats$setup_info$sessionInfo, not renv.lock's 2.0)"
                       " wrote the reports and the clone is renv.lock's 2.0: the row is OTHER WRITER with the writer's"
                       " version, no 'all N match' and no 'you may cite' for magpie4, the legend names the writer and says"
                       " no lockfile records it, exit 1 (it used to say match, 'you may cite', exit 0)",
                       "  OTHER WRITER  magpie4        pin 2.0 (run lockfile (runO/renv.lock)) | clone 2.0 | report"
                       " writer 2.1, commit 111111111" in out_o
                       and "records that session's magpie4: 2.1, commit 111111111" in out_o
                       and "all 2 match" not in out_o and "magpie4: runO/renv.lock" not in out_o
                       and "2.1, commit 111111111 for report.mif and report.rds (the run-end R session (runstatistics.rda)):"
                       " the clone is not that magpie4" in line_of(out_o, "OTHER WRITER means")
                       and "no lockfile records the run-end session's 2.1 (runstatistics.rda records its commit 111111111)"
                       in line_of(out_o, "OTHER WRITER means") and "--renv-lock" not in line_of(out_o, "OTHER WRITER means")
                       and rc_o == 1))
        r_d = run_folder("runD", m4=E, st=stats("2.0"), reports={"report.mif": t1 + 5000, "report.rds": t1 + 5000})
        dl = dlock(r_d, t1 + 1000, "rds_report", {"Version": "2.3", "RemoteSha": "3" * 40})
        out_d, rc_d = show(r_d)
        checks.append(("R1-1 a dated-lockfile candidate (2.3) differs from renv.lock (2.0, the clone's): OTHER WRITER, and"
                       " the command offered clones the dated file's magpie4 (--renv-lock <the dated file>), not"
                       " renv.lock's; exit 1",
                       "  OTHER WRITER  magpie4" in out_d and "| report writer 2.3, commit 333333333" in out_d
                       and f"`{CLONE_CMD['magpie4']} --renv-lock {r_d.resolve() / dl.name}` clones 2.3" in out_d
                       and f"--renv-lock {r_d.resolve() / 'renv.lock'}" not in out_d and rc_d == 1
                       and "magpie4: runD/renv.lock" not in out_d))
        r_s = run_folder("runS", m4=E, st=stats("2.1", ["magpie4.RemoteSha\t" + "1" * 40]),
                         reports={"report.mif": t0 + 50, "report.rds": t0 + 50})
        own = dlock(r_s, t0 + 20, "output_check--rds_report", {"Version": "2.1", "RemoteSha": "1" * 40})
        out_s, _ = show(r_s)
        r_m = run_folder("runM", m4=E, st=stats("2.0", ["magpie4.RemoteSha\t" + "e" * 40]),
                         reports={"report.mif": t0 + 50, "report.rds": t0 + 50})
        out_m, rc_m = show(r_m)
        checks.append(("R1-1 the run-end session's magpie4 is recorded by the dated lockfile the run-end step left: that"
                       " file is offered to clone it; NEGATIVE CONTROL: a writer equal to renv.lock's leaves the row a"
                       " match ('all 2 match', no clearance to cite printed), exit 0",
                       f"--renv-lock {r_s.resolve() / own.name}` clones 2.1" in out_s
                       and "  OTHER WRITER  " not in out_m and "OTHER WRITER means" not in out_m and "all 2 match" in out_m
                       and "  all 2 match: each clone is the pinned version" in out_m
                       and "you may cite" not in out_m and "may be cited" not in out_m and rc_m == 0))
        # --- R1-2: every script that writes a report file ---
        r_w = run_folder("runR", m4=E, st=stats("2.0"), reports={"report.mif": t1 + 5000, "report.rds": t1 + 1500})
        dlock(r_w, t1 + 1000, "rds_report", {"Version": "2.1", "RemoteSha": "1" * 40})
        dlock(r_w, t1 + 3000, "extra-reportMAgPIE2REMIND", {"Version": "2.4", "RemoteSha": "4" * 40})
        dlock(r_w, t1 + 4000, "runBlackmagicc", {"Version": "2.5", "RemoteSha": "5" * 40})
        w2 = wlines(render(stat(r_w), r_w))
        checks.append(("R1-2 report.mif modified after a later extra/reportMAgPIE2REMIND output run: its candidate is"
                       " that run's 2.4 (it used to be rds_report's 2.1), with the runBlackmagicc run that appended to it"
                       " named apart; report.rds, which reportMAgPIE2REMIND does not write, keeps rds_report's 2.1",
                       len(w2) == 2 and f"{at(t1 + 3000)}__extra-reportMAgPIE2REMIND__renv.lock: its magpie4 2.4, commit"
                       " 444444444 is the candidate" in w2[0] and w2[0].startswith("  report writer: report.mif")
                       and f"{at(t1 + 4000)}__runBlackmagicc__renv.lock, dated after that and no later than it, lists"
                       " only runBlackmagicc, which appends to it" in w2[0]
                       and f"{at(t1 + 1000)}__rds_report__renv.lock: its magpie4 2.1, commit 111111111 is the candidate"
                       in w2[1] and "unknown" not in " ".join(w2)))
        dlock(r_w, t1 + 6000, "extra-rds_report_aggr_region", {"Version": "2.6", "RemoteSha": "6" * 40})
        st2 = stat(r_w)
        w2b = wlines(render(st2, r_w))
        checks.append(("R1-2 a dated lockfile dated after both reports lists extra/rds_report_aggr_region, another writer"
                       " of both: each writer is unknown, both magpie4s named, and the row is OTHER WRITER",
                       all("the magpie4 that wrote it is unknown" in x and "magpie4 2.6, commit 666666666" in x for x in w2b)
                       and len(w2b) == 2 and all(w["magpie4"] is None for w in st2["run"]["writers"])
                       and next(r for r in st2["rows"] if r["package"] == "magpie4")["verdict"] == "OTHER WRITER"))
        r_l = run_folder("runA", m4=E, st=stats("2.0"), reports={"report.mif": t0 + 50, "report.rds": t0 + 50},
                         output="- output_check\n- extra/rds_report_aggr_region\n")
        wl = wlines(render(stat(r_l), r_l))
        checks.append(("R1-2 config.yml lists extra/rds_report_aggr_region (with `/`, which a dated file's name writes `-`)"
                       " as a run-end script: the reports inside the window are the run-end step's, not 'not listed'",
                       len(wl) == 1 and "so the run-end output step wrote them" in wl[0] and "lists none" not in wl[0]))
        # --- R1-3: a package the origin headers name, with no clone ---
        r_h = run_folder("runH", m4=E, full='* origin: calcOutput("A", file = "a.cs3") (madrat 1.0 | mrnoclone 0.5)\n')
        out_h, rc_h = show(r_h)
        checks.append(("R1-3 a package the run's origin headers name and nothing clones (mrnoclone) is a row, CLONE"
                       " MISSING at the run's version, and the exit is 1 (it used to get no row: exit 0, 'all 2 match')",
                       "  CLONE MISSING mrnoclone      pin 0.5 (origin headers in runH/full.gms) | clone -" in out_h
                       and "all 2 match" not in out_h and rc_h == 1))
        # --- R1-4: a local build in the checkout's renv library ---
        rootL = t / "magpieL"
        (rootL / "modules").mkdir(parents=True)
        (rootL / "main.gms").write_text("* m\n", encoding="utf-8")
        libd = rootL / "renv" / "library" / "macos" / "R-4.5" / "arch"
        desc(libd, "magpie4", "2.0", "RemoteType: local\nRemoteUrl: local/m4\n")
        lpk = library_package(rootL, "magpie4")
        stL = status(rootL, [cl], None, repo=agent)
        outL = render(stL, None)
        desc(libd, "magpie4", "2.0", "Source: Local\n")
        lpk2 = library_package(rootL, "magpie4")
        desc(libd, "magpie4", "2.0", "RemoteType: github\nRemoteSha: " + "e" * 40 + "\n")
        lpk3 = library_package(rootL, "magpie4")
        checks.append(("R1-4 the checkout's renv library holds magpie4 installed from a local folder (RemoteType local; or"
                       " Source Local alone): library_package marks it, the row is LOCAL BUILD with the folder, the legend"
                       " says RemoteType local or Source Local (it used to be a match by version); a github install is not",
                       lpk == {"version": "2.0", "sha": None, "local": True, "url": "local/m4"} and lpk2.get("local") is True
                       and lpk3.get("local") is False and lpk3.get("sha") == "e" * 40
                       and "  LOCAL BUILD   magpie4        pin 2.0, a local build at local/m4 (active renv library of the"
                       " checkout) | clone 2.0" in outL
                       and "(RemoteType local or Source Local)" in line_of(outL, "LOCAL BUILD means")
                       and exit_code(stL) == 1))
        # --- R1-5: the run-end session's magpie4 as a local build ---
        r_n = run_folder("runN", m4=None, st=stats("2.0", ["magpie4.RemoteType\tlocal", "magpie4.RemoteUrl\tlocal/m4"]))
        out_n, _ = show(r_n)
        r_ls = run_folder("runL", m4=E, st=stats("2.0", ["magpie4.RemoteType\tlocal", "magpie4.RemoteUrl\tlocal/m4"]),
                          reports={"report.mif": t0 + 50, "report.rds": t0 + 50})
        out_ls, _ = show(r_ls)
        checks.append(("R1-5 the run-end session's magpie4 from a local folder (its Remote fields, which the R reader now"
                       " emits): without renv.lock the PIN MISSING line marks it a local build, not 'by version only';"
                       " with renv.lock's repository 2.0 the reports' writer is OTHER WRITER, though the versions are equal",
                       "2.0, a local build from local/m4: no commit pins it" in line_of(out_n, "PIN MISSING means")
                       and "by version only" not in line_of(out_n, "PIN MISSING means")
                       and "  OTHER WRITER  magpie4" in out_ls and "2.0, a local build from local/m4" in out_ls
                       and all(f'"{k}"' in RSTATS for k in ("RemoteType", "RemoteSha", "RemoteUrl"))))
        rscript = shutil.which("Rscript")
        if rscript:
            rr = t / "realR"
            rr.mkdir()
            mk = ('s <- list(revision = "' + c1 + '", status = c("On branch x", "nothing to commit, working tree clean"),'
                  ' setup_info = list(sessionInfo = list(otherPkgs = list(magpie4 = structure(list(Package = "magpie4",'
                  ' Version = "2.66.2", RemoteType = "local", RemoteUrl = "local/m4"), class = "packageDescription")))));'
                  ' stats <- s; save(stats, file = commandArgs(TRUE)[1])')
            subprocess.run([rscript, "--vanilla", "-e", mk, str(rr / "runstatistics.rda")], cwd=td, capture_output=True,
                           env={**os.environ, "R_PROFILE_USER": "", "R_ENVIRON_USER": ""})
            got = read_runstatistics(rr)
            checks.append(("R1-5 real R: read_runstatistics reads the session magpie4's Remote fields from a saved stats"
                           " list (RemoteType local, RemoteUrl), so the record is a local build",
                           got.get("magpie4_rec") == {"version": "2.66.2", "sha": None, "local": True, "url": "local/m4"}))
        else:
            checks.append(("R1-5 real R: skipped, no Rscript on PATH (MAGPIE_AGENT_REQUIRE_R=1 makes this a failure)",
                           os.environ.get("MAGPIE_AGENT_REQUIRE_R") != "1"))
        # --- R1-6: the mutants of the last round's code that its self-test let live ---
        v_part, _ = run_judgement("mrx", "match", {}, {"version": "0.8"},
                                  {"origin": {"n": 3, "madrat": {"1.0": 3}, "packages": {"mrx": {"1.0": 2, "0.9": 1}}},
                                   "data": {"state": "differ"}}, r_h)
        checks.append(("R1-6 headers that name two versions, neither the clone's: NOT THE RUN'S, not PARTLY",
                       v_part == "NOT THE RUN'S"))
        r_v = run_folder("runV", m4=E, st=stats("2.0"), reports={"report.mif": t1 + 5000, "report.rds": t1 + 5000})
        dlock(r_v, t1 + 1000, "rds_report", {"Version": "2.1", "RemoteSha": "1" * 40})
        dlock(r_v, t1 + 3000, "rds_report", {"Version": "2.15", "RemoteSha": "7" * 40})
        wv = " ".join(wlines(render(stat(r_v), r_v)))
        checks.append(("R1-6 two dated lockfiles of rds_report before the reports, after the window: the newer one (2.15)"
                       " names the candidate, not the older (2.1)",
                       "its magpie4 2.15, commit 777777777 is the candidate" in wv and "2.1, commit 111111111" not in wv))
        na = t / "na_info.txt"
        na.write_text("Used data set: x.tgz\nmd5sum: NA\nRepository: y\n", encoding="utf-8")
        checks.append(("R1-6 info.txt `md5sum: NA` is no md5 sum (None), so two such entries are 'names', not 'same'",
                       info_data_sets(na) == [{"name": "x.tgz", "md5": None}]
                       and compare_data(info_data_sets(na), info_data_sets(na))["state"] == "names"))
        r_nw = run_folder("runW", m4=E, st=None, reports={"report.mif": t1 + 5000, "report.rds": t1 + 5000})
        dlock(r_nw, t1 + 1000, "rds_report", {"Version": "2.1", "RemoteSha": "1" * 40})
        wnw = wlines(render(stat(r_nw), r_nw))
        checks.append(("R1-6 no output window (no runstatistics.rda): the newest dated lockfile of a writer dated no later"
                       " than the report still names the candidate",
                       len(wnw) == 2 and all("the output window is unknown (no runstatistics.rda in the run folder); the"
                                             " newest dated lockfile" in x and "its magpie4 2.1, commit 111111111 is the"
                                             " candidate" in x for x in wnw)))
        sub = compare_data([{"name": "a.tgz", "md5": "a" * 32}], [{"name": "a.tgz", "md5": "a" * 32},
                                                                 {"name": "b.tgz", "md5": "b" * 32}])
        checks.append(("R1-6 the checkout holds a data set the run's info.txt does not name: 'differ', checkout only",
                       sub["state"] == "differ" and sub["here_only"] == ["b.tgz"]))
        hub = (REPO / "AGENT.md").read_text(encoding="utf-8") if (REPO / "AGENT.md").is_file() else ""
        checks.append(("R1-6 the hub tells agents both variables for a read in a partial clone"
                       " (`GIT_NO_LAZY_FETCH=1 GIT_ALLOW_PROTOCOL=none`)",
                       "`GIT_NO_LAZY_FETCH=1 GIT_ALLOW_PROTOCOL=none`" in hub))
        g_st = gams_record(root, {"revision": c1, "status": ["On branch x", "Changes not staged for commit:",
                                                              "\tmodified:   core/x.gms"]})
        checks.append(("R1-6 the run is at HEAD and the working tree is clean, but the run's tree had core/x.gms changed at"
                       " its start: the tree is not the run's code, never 'equal the run's commit's'",
                       g_st["tree"] == "not" and g_st["run_only"] == ["core/x.gms"]
                       and "equal the run's commit's" not in gams_text(g_st)
                       and "The tree is not the run's code (the run had core/x.gms changed at its start" in gams_text(g_st)))
        # --- R1-7: same names, md5 NA: contents not compared, no input-lockfile inference ---
        names = {"state": "names", "run_only": [], "here_only": [], "md5_differ": [], "md5_unchecked": ["d1.tgz"],
                 "run_without_md5": ["d1.tgz"]}
        v_names, f_names = run_judgement("mry", "match", {}, {"version": "1.0"}, {"origin": {"n": 0, "madrat": {},
                                         "packages": {}}, "data": names}, r_h)
        checks.append(("R1-7 the data sets have the same names but an md5 sum is NA: 'names equal, contents not compared'"
                       " and input/renv.lock is not granted to the run (a package no header names is UNKNOWN; it used to"
                       " keep input/renv.lock's verdict)",
                       "names equal, contents not compared (md5 NA)" in data_text(names)
                       and "also pins the run's preprocessing" not in data_text(names)
                       and v_names == "UNKNOWN"))
        # --- R1-8: a dated lockfile's time, cross-checked with its file time ---
        r_z = run_folder("runZ", m4=E, st=stats("2.0"), reports={"report.mif": t1 + 2000, "report.rds": t1 + 2000})
        dz = dlock(r_z, t1 + 3600 + 100, "rds_report", {"Version": "2.1", "RemoteSha": "1" * 40}, mtime=t1 + 100)
        st_z = stat(r_z)
        out_z = render(st_z, r_z)
        checks.append(("R1-8 a dated file named in another time zone (its name, read here, is an hour after its file time):"
                       " its file time is used and said so, so it is before the report, which it names (read by its name"
                       " it was after the report: the writer was unknown)",
                       st_z["dated_lockfiles"][0]["basis"] == "zone" and st_z["dated_lockfiles"][0]["time"] == t1 + 100
                       and "its name, read in this machine's time zone, is +1.00 h from it: written in another time zone"
                       in line_of(out_z, "  dated lockfile ")
                       and f"is {dz.name}: its magpie4 2.1, commit 111111111 is the candidate" in out_z
                       and "unknown" not in " ".join(wlines(out_z))))
        r_c = run_folder("runC", m4=E, st=stats("2.0"), reports={"report.mif": t1 + 2000, "report.rds": t1 + 2000})
        dlock(r_c, t1 + 1000, "rds_report", {"Version": "2.1", "RemoteSha": "1" * 40}, mtime=t1 + 5 * 86400)
        r_i = run_folder("runI", m4=E, st=stats("2.0"))
        di = dlock(r_i, t0 + 3600 + 50, "output_check--rds_report", {"Version": "2.0", "RemoteSha": "e" * 40},
                   mtime=t0 + 50)
        out_c, out_i = render(stat(r_c), r_c), render(stat(r_i), r_i)
        checks.append(("R1-8 a dated file whose file time is days from its name (a copy): its name is used, uncertain by"
                       " up to a day, and the report's writer is unknown; a run-end dated file named an hour after the"
                       " window but written inside it is dated inside the window by its file time",
                       "time: its name, read in this machine's time zone" in line_of(out_c, "  dated lockfile ")
                       and all("its time is uncertain" in x and "unknown" in x for x in wlines(out_c))
                       and "dated inside the run-end output window" in line_of(out_i, f"  dated lockfile {di.name[:17]}")))
        # --- R1-9 / R1-10 / R1-11: the gams line ---
        g_abs = gams_text(gams_record(root, {"revision": "f" * 40, "status": clean and ["nothing to commit"]}))
        g_unr = gams_text(gams_record(root, {"revision": c1, "status": ["Auf Branch x"]}))
        checks.append(("R1-9 a commit this repository does not hold, or a run-start state that cannot be read: the tree is"
                       " not KNOWN to be the run's code (it used to say 'is not')",
                       "The tree is not known to be the run's code (this repository does not hold" in g_abs
                       and "The tree is not known to be the run's code (the run's tree at its start is not known)" in g_unr
                       and "The tree is not the run's code" not in g_abs + g_unr))
        (root / "core" / "x.gms").write_text("x, an uncommitted edit\n", encoding="utf-8")
        (root / "modules" / "10_land" / "a" / "new.gms").write_text("n\n", encoding="utf-8")
        try:
            g_wt = gams_text(gams_record(root, {"revision": c1, "status": ["On branch x", "nothing to commit"]}))
        finally:
            (root / "core" / "x.gms").write_text("x\n", encoding="utf-8")
            (root / "modules" / "10_land" / "a" / "new.gms").unlink()
        checks.append(("R1-10 the checkout's uncommitted edit and untracked file in modules/ or core/ are compared (the"
                       " diff is against the working tree): the tree is not the run's code, naming them (it used to say"
                       " 'equal the run's commit's (the checkout's uncommitted changes are not compared)')",
                       "against the working tree (its uncommitted changes to 1 tracked file(s) there included): 1 file"
                       " changed" in g_wt and "1 untracked file(s) in modules/ or core/, which git diff does not count (the"
                       " comparison below does): modules/10_land/a/new.gms" in g_wt
                       and "The tree is not the run's code (core/x.gms differ(s) here" in g_wt
                       and "modules/10_land/a/new.gms is new here since the run's commit" in g_wt
                       and "uncommitted changes are not compared" not in g_wt and "equal the run's commit's" not in g_wt))
        idx = root / ".git" / "index"
        old_t = time.time() - 1000
        os.utime(root / "core" / "x.gms", (old_t, old_t))   # same content, another file time: git status would refresh
        before_idx = idx.read_bytes()
        gams_record(root, {"revision": c1, "status": ["On branch x", "nothing to commit"]})
        checks.append(("R1-14 the gams line's git reads of the model repository (diff, ls-files, status) take no optional"
                       " lock: the user's .git/index is not rewritten when a file's time changed",
                       idx.read_bytes() == before_idx))
        g11 = gams_record(root, {"revision": c1, "status": [
            "On branch x", "Changes not staged for commit:", "\tmodified:   modules/10_land/a/input.gms",
            "\tmodified:   core/sets.gms", "\tmodified:   modules/56_x/y/sets.gms", "\tmodified:   modules/10_land/a/sets.gms"]})
        t11 = gams_text(g11)
        checks.append(("R1-11 at run start: an edited input.gms is named as rewritten from the configuration, a hand edit"
                       " held in full.gms as run, with no caveat at a held commit (the old 'cannot be told apart' clause is"
                       " gone; it used to be dropped); core/sets.gms and the module sets.gms that"
                       " start_functions.R's writeSets names (read at the run's commit) are regenerated sections, not"
                       " plain changes; another module sets.gms is changed before the run",
                       g11["start_config"] == ["modules/10_land/a/input.gms"]
                       and g11["start_sections"] == ["core/sets.gms", "modules/56_x/y/sets.gms"]
                       and g11["start_other"] == ["modules/10_land/a/sets.gms"]
                       and g11["writesets_where"] == "at the run's commit"
                       and "1 input.gms file(s), which the start scripts rewrite from the run's configuration at every"
                       " start (lucode2::manipulateConfig); full.gms holds it as the run used it;" in t11
                       and "cannot be told apart from that here" not in t11 and "a hand edit to" not in t11
                       and "2 file(s) in which the start scripts regenerate sections" in t11
                       and "1 file(s) the start scripts do not write, so changed before the run" in t11))
        # --- R1-12 / R1-13: row text from one source; a local build with a recorded commit ---
        rootX = t / "magpieX"
        (rootX / "modules").mkdir(parents=True)
        (rootX / "main.gms").write_text("* m\n", encoding="utf-8")
        (rootX / "input").mkdir()
        (rootX / "input" / "info.txt").write_text(info, encoding="utf-8")
        lock(rootX / "input" / "renv.lock", {"madrat": {"Version": "1.0", "Source": "Local", "RemoteType": "local",
                                                        "RemoteUrl": "local/madrat"},
                                             "mrb": {"Version": "1.0", "RemoteType": "local", "RemoteUrl": "local/mrb",
                                                     "RemoteSha": "b" * 40}})
        rX = rootX / "output" / "runX"
        rX.mkdir(parents=True)
        (rX / "info.txt").write_text("Used data set: other.tgz\nmd5sum: " + "c" * 32 + "\n", encoding="utf-8")
        (rX / "full.gms").write_text('* origin: calcOutput("A", file = "a.cs3") (madrat 0.9 | madrat 0.9)\n',
                                     encoding="utf-8")
        (rX / "config.yml").write_text("title: runX\n", encoding="utf-8")
        desc(cl, "mrb", "1.0")
        outX = render(status(rootX, [cl], rX, path_env=str(fakebin), repo=agent), rX)
        outB = render(status(rootX, [cl], None, repo=agent), None)
        checks.append(("R1-12 a run's origin header replaces input/renv.lock's pin: the row prints the run's version alone,"
                       " not input/renv.lock's local-build folder beside it",
                       "  NOT THE RUN'S madrat         pin 0.9 (origin headers in runX/full.gms) | clone 1.0" in outX
                       and "local/madrat" not in line_of(outX, "  NOT THE RUN'S madrat")))
        checks.append(("R1-13 a local build that records a commit (RemoteSha) is LOCAL BUILD, marked 'with a recorded"
                       " commit', and the legend says so (it used to be a match at that commit)",
                       "  LOCAL BUILD   mrb            pin 1.0, a local build at local/mrb with a recorded commit bbbbbbbbb"
                       " (uncommitted changes possible) (input/renv.lock) | clone 1.0" in outB
                       and "one with a recorded commit (marked on its row)" in line_of(outB, "LOCAL BUILD means")))
        # --- R1-15: the R side's git call never fetches ---
        rfiles = [p for top in ("preproc", "gen") for p in (REPO / top).rglob("*.R")   # this repository's, not the clones'
                  if ".cache" not in p.relative_to(REPO).parts]
        calls = []
        for f in rfiles:
            txt = f.read_text(encoding="utf-8", errors="replace")
            for m in re.finditer(r'system2?\s*\(\s*"git"', txt):
                depth, i = 0, txt.index("(", m.start())
                for j in range(i, len(txt)):
                    depth += {"(": 1, ")": -1}.get(txt[j], 0)
                    if depth == 0:
                        calls.append((f.name, txt[i:j + 1]))
                        break
        guarded = [c for c in calls if '"GIT_NO_LAZY_FETCH=1"' in c[1] and '"GIT_ALLOW_PROTOCOL=none"' in c[1]]
        ok15 = bool(calls) and len(guarded) == len(calls)
        if rscript and ok15:
            shim, glog = t / "rshim", t / "rgit.log"
            shim.mkdir()
            (shim / "git").write_text("#!/bin/sh\n"
                                      f"printf '%s %s\\n' \"${{GIT_NO_LAZY_FETCH:-unset}}\" \"${{GIT_ALLOW_PROTOCOL:-unset}}\" >> '{glog}'\n"
                                      f"exec '{shutil.which('git')}' \"$@\"\n", encoding="utf-8")
            (shim / "git").chmod(0o755)
            code = ('ex <- parse(commandArgs(TRUE)[1]); for (e in ex) if (is.call(e) && identical(e[[1]], as.name("<-"))'
                    ' && identical(e[[2]], as.name("clone_head_sha"))) eval(e); cat(clone_head_sha(commandArgs(TRUE)[2]))')
            pr = subprocess.run([rscript, "--vanilla", "-e", code, str(REPO / "preproc" / "scripts" / "build_index.R"),
                                 str(root)], cwd=td, capture_output=True, text=True,
                                env={**os.environ, "PATH": f"{shim}{os.pathsep}{os.environ.get('PATH', '')}",
                                     "R_PROFILE_USER": "", "R_ENVIRON_USER": ""})
            seen = glog.read_text(encoding="utf-8").splitlines() if glog.is_file() else []
            ok15 = pr.stdout.strip() == c1 and seen == ["1 none"]
        elif not rscript and os.environ.get("MAGPIE_AGENT_REQUIRE_R") == "1":
            ok15 = False
        checks.append(("R1-15 every git call in the R scripts (preproc/, gen/) sets GIT_NO_LAZY_FETCH=1 and"
                       " GIT_ALLOW_PROTOCOL=none; with R on PATH, build_index.R's clone_head_sha is run against a shim git"
                       " that logs both (without R only the static check runs)", ok15))
        # --- R1-16: the notes ---
        fp = t / "paste.gms"
        fp.write_text('* origin: calcOutput("W", a = f(1, 2), file = paste0("w_", ctype, ".mz")) (madrat 1.0 | mrw 1.0)\n'
                      '* origin: calcOutput("V", file = "v.cs3", round = 2) (madrat 1.0 | mrw 1.0)\n', encoding="utf-8")
        checks.append(("R1-16 a `file = paste0(...)` header keeps the expression as the file name (it used to be None in"
                       " --json); the module docstring states the exit codes once",
                       origin_headers(fp)["files"] == {"mrw": {"1.0": ['paste0("w_", ctype, ".mz")', "v.cs3"]}}
                       and (__doc__ or "").count("Exit codes") == 1 and "Exit 0: every clone matches" not in (__doc__ or "")))
    return checks


def self_test_round2() -> list[tuple[str, bool]]:
    """The cases of the second fix round of --run (fix-verifier findings B1-B13 and its notes, and the safeguards of the
    first round that no case pinned), each failing on the code before it, on planted fixtures. Each case runs alone: an
    error in one fails that case only."""
    import traceback
    checks: list[tuple[str, bool]] = []
    genv = {**fixture_env(), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "t",
            "GIT_AUTHOR_EMAIL": "t@example.org", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.org"}

    def g(repo: Path, *args: str) -> str:
        return subprocess.run(["git", "-C", str(repo), "-c", "commit.gpgsign=false", *args], check=True,
                              capture_output=True, text=True, env=genv).stdout.strip()

    def line_of(text: str, key: str) -> str:
        return next((ln for ln in text.splitlines() if key in ln), "")

    def lock(path: Path, packages: dict) -> None:
        path.write_text(json.dumps({"Packages": packages}), encoding="utf-8")

    def desc(folder: Path, name: str, ver: str, extra: str = "") -> None:
        (folder / name).mkdir(parents=True, exist_ok=True)
        (folder / name / "DESCRIPTION").write_text(f"Package: {name}\nVersion: {ver}\n{extra}", encoding="utf-8")

    def at(tm: float) -> str:
        return time.strftime("%Y-%m-%dT%H%M%S", time.localtime(tm))

    def dlock(run: Path, tm: float, scripts: str, m4: dict, mtime: float | None = None, name: str | None = None) -> Path:
        f = run / f"{name or at(tm)}__{scripts}__renv.lock"
        lock(f, {"magpie4": m4})
        os.utime(f, (mtime if mtime is not None else tm,) * 2)
        return f

    def wlines(text: str) -> list[str]:
        return [ln for ln in text.splitlines() if ln.startswith("  report writer: ")]

    def case(name: str, fn) -> None:
        try:
            ok = bool(fn())
        except Exception:  # noqa: BLE001 - a case that raises fails, with its traceback shown
            traceback.print_exc()
            ok = False
        checks.append((name, ok))

    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        root = t / "magpie"
        for d in ("modules/10_land/a", "core", "scripts"):
            (root / d).mkdir(parents=True)
        (root / "main.gms").write_text("* m\n", encoding="utf-8")
        (root / "core" / "x.gms").write_text("x\n", encoding="utf-8")
        (root / "modules" / "10_land" / "a" / "realization.gms").write_text("a\n", encoding="utf-8")
        (root / "scripts" / "start_functions.R").write_text('gms::writeSets(sets, "core/sets.gms")\n', encoding="utf-8")
        try:
            subprocess.run(["git", "init", "-q", str(root)], check=True, capture_output=True, env=genv)
            g(root, "add", "-A")
            g(root, "commit", "-qm", "c1")
            c1 = g(root, "rev-parse", "HEAD")
        except (subprocess.CalledProcessError, FileNotFoundError) as e:
            return [(f"the git fixture of the round-2 cases could be built ({e})", False)]
        (root / "input").mkdir()
        info = "Used data set: d1.tgz\nmd5sum: " + "b" * 32 + "\n"
        (root / "input" / "info.txt").write_text(info, encoding="utf-8")
        lock(root / "input" / "renv.lock", {"madrat": {"Version": "1.0", "Source": "Repository", "RemoteSha": "a" * 40}})
        cl = t / "clones"
        desc(cl, "madrat", "1.0")
        desc(cl, "magpie4", "2.0")
        nocl = t / "noclones"
        nocl.mkdir()
        agent = t / "agent"
        agent.mkdir()
        fakebin = t / "fakebin"
        fakebin.mkdir()
        (fakebin / "Rscript").write_text("#!/bin/sh\nfor a in \"$@\"; do last=\"$a\"; done\n/bin/cat \"$last.txt\"\n",
                                         encoding="utf-8")
        (fakebin / "Rscript").chmod(0o755)
        now = time.time()
        t0, t1 = now - 100000, now - 100000 + 200
        header = '* origin: calcOutput("A", file = "a.cs3") (madrat 1.0 | madrat 1.0)\n'
        clean = ["status\tOn branch x", "status\tnothing to commit, working tree clean"]
        REPO_F = "magpie4.Repository\thttps://example.org/r"
        GH9 = ["magpie4.RemoteType\tgithub", "magpie4.RemoteSha\t" + "9" * 40]
        GH1 = ["magpie4.RemoteType\tgithub", "magpie4.RemoteSha\t" + "1" * 40]

        def stats(m4: str | None = "2.0", extra: list[str] | None = None, window: bool = True) -> list[str]:
            """Without `extra`, the session's magpie4 is renv.lock's E (a repository install at commit eee...)."""
            out = [f"revision\t{c1}"] + ([f"timeOutputStart\t{t0:.3f}", f"timeOutputEnd\t{t1:.3f}"] if window else [])
            fields = extra if extra is not None else [REPO_F, "magpie4.RemoteType\trepository",
                                                      "magpie4.RemoteSha\t" + "e" * 40]
            return out + clean + ([f"magpie4\t{m4}"] if m4 else []) + fields

        E = {"Version": "2.0", "Source": "Repository", "RemoteType": "repository", "RemoteSha": "e" * 40}

        def run_folder(name: str, *, m4: dict | None = E, st: list[str] | None = None, reports: dict | None = None,
                       output: str = "- output_check\n- rds_report\n", submit: str | None = "direct",
                       results: str | None = None, files2export: str = "") -> Path:
            r = root / "output" / name
            r.mkdir(parents=True)
            (r / "info.txt").write_text(info, encoding="utf-8")
            (r / "full.gms").write_text(header, encoding="utf-8")
            (r / "config.yml").write_text(f"title: {name}\noutput:\n{output}results_folder: output/{results or name}\n"
                                          + files2export, encoding="utf-8")
            if submit == "direct":
                (r / "submit.R").write_text('submit <- "direct"\nsys.source("output.R",envir=new.env())\n',
                                            encoding="utf-8")
            elif submit is not None:
                (r / "submit.R").write_text(f'system("Rscript output.R submit={submit}")\n', encoding="utf-8")
            if m4 is not None:
                lock(r / "renv.lock", {"magpie4": m4})
            if st is not None:
                (r / "runstatistics.rda").write_bytes(b"not read: the fake R serves the .txt beside it\n")
                (r / "runstatistics.rda.txt").write_text("\n".join(st) + "\n", encoding="utf-8")
            for f, tm in (reports or {}).items():
                (r / f).write_text("r\n", encoding="utf-8")
                os.utime(r / f, (tm, tm))
            return r

        cli = [sys.executable, str(HERE)]
        penv = {**os.environ, "PATH": f"{fakebin}{os.pathsep}{os.environ.get('PATH', '')}"}

        def show(r: Path, clones: Path = cl) -> tuple[str, int, str]:
            p = subprocess.run(cli + ["--magpie-root", str(root), "--run", str(r), "--clones", str(clones), "--full"],
                               capture_output=True, text=True, env=penv)
            return p.stdout, p.returncode, p.stderr

        def stat(r: Path, clones: Path = cl) -> dict:
            return status(root, [clones], r, path_env=str(fakebin), repo=agent)

        inside = {"report.mif": t0 + 50, "report.rds": t0 + 50}

        # --- B1: a writer at renv.lock's version but another commit is another writer (commits before versions) ---
        def b1a() -> bool:
            r = run_folder("b1a", st=stats("2.0", [REPO_F] + GH9), reports=inside)
            out, rc, _ = show(r)
            return ("  OTHER WRITER  magpie4        pin 2.0 (run lockfile (b1a/renv.lock)) | clone 2.0 | report writer 2.0,"
                    " commit 999999999" in out and "magpie4: b1a/renv.lock" not in out and "all 2 match" not in out
                    and rc == 1)
        case("B1 the run-end session's magpie4 is renv.lock's version (2.0) at another commit (999...): OTHER WRITER, not"
             " 'match ... you may cite' for magpie4, exit 1 (a same_package that compares versions before commits said"
             " match, exit 0)", b1a)

        def b1b() -> bool:
            r = run_folder("b1b", st=stats("2.0"), reports={"report.mif": t1 + 5000, "report.rds": t1 + 5000})
            f = dlock(r, t1 + 1000, "rds_report", {"Version": "2.0", "RemoteSha": "8" * 40})
            out, rc, _ = show(r)
            return ("| report writer 2.0, commit 888888888" in out and "  OTHER WRITER  magpie4" in out
                    and f"`{CLONE_CMD['magpie4']} --renv-lock {r.resolve() / f.name}` clones 2.0, commit 888888888" in out
                    and rc == 1)
        case("B1 a later dated lockfile records renv.lock's version (2.0) at another commit (888...): OTHER WRITER, and the"
             " command offered names the commit it clones, exit 1", b1b)

        def b1c() -> bool:
            r = run_folder("b1c", m4={"Version": "2.0", "Source": "Repository", "Repository": "R"},
                           st=stats("2.0", [REPO_F] + GH9), reports=inside)
            out, rc, _ = show(r)
            return ("  OTHER WRITER  magpie4" in out and "a commit recorded on one side only" in line_of(out, "OTHER WRITER means")
                    and rc == 1 and same_package({"version": "2.0", "sha": "9" * 40}, {"version": "2.0", "sha": None}) is False
                    and same_package({"version": "2.0", "sha": None}, {"version": "2.0", "sha": None}) is True)
        case("B1 renv.lock records a repository 2.0 with no commit and the session a GitHub 2.0 at commit 999...: not shown"
             " to be the same build (a branch keeps its release's version), OTHER WRITER, exit 1; two records without a"
             " commit at one version still are", b1c)

        # --- B2: two writers at one version, different commits, stay apart ---
        def b2() -> bool:
            r = run_folder("b2", st=stats("2.0"), reports={"report.rds": t1 + 1500, "report.mif": t1 + 5000})
            fa = dlock(r, t1 + 1000, "rds_report", {"Version": "2.0", "RemoteSha": "a" * 40})
            fb = dlock(r, t1 + 3000, "extra-reportMAgPIE2REMIND", {"Version": "2.0", "RemoteSha": "b" * 40})
            out, rc, _ = show(r)
            ow = line_of(out, "OTHER WRITER means")
            return ("2.0, commit bbbbbbbbb for report.mif (" in ow and "2.0, commit aaaaaaaaa for report.rds (" in ow
                    and "for report.mif and report.rds" not in ow
                    and f"--renv-lock {r.resolve() / fa.name}` clones 2.0, commit aaaaaaaaa" in ow
                    and f"--renv-lock {r.resolve() / fb.name}` clones 2.0, commit bbbbbbbbb" in ow and rc == 1)
        case("B2 report.rds written by a dated lockfile's 2.0 at commit aaa... and report.mif by a later one's 2.0 at"
             " commit bbb...: the legend names each writer with its own report and offers each file with the commit it"
             " clones (one group by version merged them, and 'clones 2.0' did not say which)", b2)

        # --- B3: quarter- and half-hour time zones; the hour a clock is set back ---
        def b3() -> bool:
            nm = "2026-07-15T120000"             # midday: no zone repeats or skips that hour
            named = time.mktime(time.strptime(nm, "%Y-%m-%dT%H%M%S"))
            zone = all(dated_time(nm, named + s * h * 3600)[2] == "zone" and dated_time(nm, named + s * h * 3600)[0]
                       == named + s * h * 3600 for h in (5.5, 5.75, 9.5, 12.75, 3.5, 1.0) for s in (1, -1))
            return zone and dated_time(nm, named + 37 * 60)[2] == "name" and dated_time(nm, named - 37 * 60)[2] == "name"
        case("B3 a dated file named in a zone a whole number of quarter hours from this one (+-5:30, 5:45, 9:30, 12:45,"
             " 3:30, 1:00) takes its file time ('zone'); 37 minutes off is not a zone ('name')", b3)

        def b3_fold() -> bool:
            code = ("import sys, time, importlib.util as u; time.tzset()\n"
                    "spec = u.spec_from_file_location('pins_under_test', sys.argv[1]); pins = u.module_from_spec(spec)\n"
                    "spec.loader.exec_module(pins)\n"
                    "if 'CET' not in time.tzname: print('skip'); raise SystemExit\n"
                    "st = time.strptime('2026-10-25T023000', '%Y-%m-%dT%H%M%S')\n"
                    "a = time.mktime(time.struct_time((*st[:8], 1))); b = time.mktime(time.struct_time((*st[:8], 0)))\n"
                    "print(b - a, pins.dated_time('2026-10-25T023000', a)[2], pins.dated_time('2026-10-25T023000', b)[2])\n")
            p = subprocess.run([sys.executable, "-c", code, str(HERE)], capture_output=True, text=True,
                               env={**os.environ, "TZ": "Europe/Berlin"})
            got = p.stdout.split()
            if got == ["skip"]:
                print("  (B3 fold: no Europe/Berlin zone data here; the case is skipped)")
                return True
            return got == ["3600.0", "agree", "agree"]
        case("B3 a dated file named in the hour Europe/Berlin sets its clock back (2026-10-25T023000) and written at either"
             " of its two instants: its name agrees with its file time ('agree'), not 'written in another time zone'",
             b3_fold)

        # --- B4: no output window recorded, the session's magpie4 is ---
        def b4() -> bool:
            r = run_folder("b4", st=stats("2.1", [REPO_F] + GH1, window=False), reports={"report.mif": t1 + 100})
            out, rc, _ = show(r)
            w = wlines(out)
            s = stat(r)
            return (len(w) == 1 and "if the run-end output step wrote it, the run's own R session did" in w[0]
                    and "2.1, commit 111111111" in w[0] and "wrote it if the run-end step did" not in out
                    and "  OTHER WRITER  magpie4" in out and rc == 1 and s["run"]["writers"][0]["magpie4"] is None
                    and "  run-end session: " not in out)
        case("B4 runstatistics.rda records the session's magpie4 (2.1) but no output window (the output step was stopped"
             " before submit.R saved it): the writer line names the session's magpie4 for the case that the run-end step"
             " wrote the report (it used to name renv.lock's), as a candidate, not the writer; OTHER WRITER, exit 1", b4)

        # --- B5: no report: the session's magpie4 is still the magpie4 of what the run-end step wrote ---
        def b5() -> bool:
            r = run_folder("b5", st=stats("2.1", [REPO_F] + GH1))
            out, rc, _ = show(r)
            rn = run_folder("b5n", st=stats("2.0"))
            out_n, rc_n, _ = show(rn)
            return ("  run-end session: runstatistics.rda records the magpie4 of the run's R session at its end"
                    " (stats$setup_info$sessionInfo): 2.1, commit 111111111;" in out and "so the run-end output step (output_check, rds_report) ran with that magpie4"
                    in out and "  OTHER WRITER  magpie4" in out
                    and "2.1, commit 111111111 for what the run-end output step wrote (the run-end R session"
                    " (runstatistics.rda))" in line_of(out, "OTHER WRITER means") and "all 2 match" not in out and rc == 1
                    and "(stats$setup_info$sessionInfo): 2.0, commit eeeeeeeee;" in line_of(out_n, "  run-end session: ") and "OTHER WRITER means" not in out_n
                    and "all 2 match" in out_n and rc_n == 0)
        case("B5 no report in the folder, and the run-end session's magpie4 (2.1) is not renv.lock's: a run-end session line"
             " names it as the magpie4 of what the run-end step wrote, OTHER WRITER, exit 1 (it used to be printed nowhere:"
             " 'all 2 match', exit 0); NEGATIVE CONTROL: the session's magpie4 equal to renv.lock's leaves a match", b5)

        def b5_variants() -> bool:
            rp = run_folder("b5p", st=stats("2.0"), submit=None)
            out_p, rc_p, _ = show(rp)
            re_ = run_folder("b5e", st=stats("2.1", [REPO_F] + GH1), output="")
            out_e, rc_e, _ = show(re_)
            return ("whether the run-end output step (output_check, rds_report) ran in that session is not shown (the run"
                    " folder has no submit.R)" in out_p and "the report writer and run-end session lines do not name the"
                    " magpie4 that wrote what the run-end output step wrote" in line_of(out_p, "all 2 match") and rc_p == 0
                    and "lists no run-end output script, so that session ran none" in out_e and "OTHER WRITER means" not in out_e
                    and rc_e == 0)
        case("B5 the session line when the step is not shown to run in that session (no submit.R): said so, and the summary"
             " says the magpie4 of that step's files is not named; a config.yml listing no run-end output script: that"
             " session ran none, no candidate", b5_variants)

        # --- B6: renv's Source "unknown"; a DESCRIPTION with no repository or remote ---
        def b6() -> bool:
            r = run_folder("b6", m4={"Version": "2.0", "Source": "unknown"}, st=stats("2.0", []), reports=inside)
            out, rc, _ = show(r)
            rootU = t / "magpieU"
            (rootU / "modules").mkdir(parents=True)
            (rootU / "main.gms").write_text("* m\n", encoding="utf-8")
            libd = rootU / "renv" / "library" / "R-4.5" / "arch"
            desc(libd, "magpie4", "2.0")
            bare = status(rootU, [cl], None)["rows"]
            desc(libd, "magpie4", "2.0", "Repository: https://example.org/r\n")
            repo_ = status(rootU, [cl], None)["rows"]
            return ("  SOURCE UNKNOWN magpie4        pin 2.0, of unknown source (run lockfile (b6/renv.lock)) | clone 2.0"
                    in out and 'renv recorded Source "unknown"' in line_of(out, "SOURCE UNKNOWN means")
                    and "all 2 match" not in out and "OTHER WRITER means" not in out and rc == 1
                    and "2.0, of unknown source (its DESCRIPTION records no repository or remote" in " ".join(wlines(out))
                    and [x["verdict"] for x in bare if x["package"] == "magpie4"] == ["SOURCE UNKNOWN"]
                    and [x["verdict"] for x in repo_ if x["package"] == "magpie4"] == ["match"])
        case("B6 renv.lock records magpie4 2.0 with Source \"unknown\" (renv could not trace it to a repository or remote):"
             " SOURCE UNKNOWN at the clone's version, exit 1 (it used to be 'all 2 match ... you may cite', exit 0); the"
             " session read from a DESCRIPTION with no repository or remote is the same kind, not another writer; a renv"
             " library magpie4 with no such field is SOURCE UNKNOWN, with a Repository field a match", b6)

        def b6_kind() -> bool:
            r = run_folder("b6k", m4={"Version": "2.0", "Source": "Repository", "Repository": "CRAN"}, st=stats("2.0", []),
                           reports=inside)
            out, rc, _ = show(r)
            return ("  OTHER WRITER  magpie4" in out and rc == 1
                    and "2.0, of unknown source (its DESCRIPTION records no repository or remote" in line_of(out,
                                                                                                  "OTHER WRITER means")
                    and same_package({"version": "2.0", "sha": None, "unknown": "x"}, {"version": "2.0", "sha": None}) is False)
        case("B6 renv.lock records a repository 2.0 (renv's label, after a lookup, for a build whose DESCRIPTION records"
             " no source when its version is not newer than the repositories') and the session's DESCRIPTION records no"
             " repository or remote: not shown to be the same build, OTHER WRITER, exit 1", b6_kind)

        # --- B7: the first round's safeguards that no case pinned ---
        def b7_url() -> bool:
            r = run_folder("b7u", m4={"Version": "2.0", "Source": "Local", "RemoteType": "local", "RemoteUrl": "local/A"},
                           st=stats("2.0", ["magpie4.RemoteType\tlocal", "magpie4.RemoteUrl\tlocal/B"]), reports=inside)
            out, rc, _ = show(r)
            return ("  OTHER WRITER  magpie4" in out and "| report writer 2.0, a local build from local/B" in out and rc == 1)
        case("B7 renv.lock's magpie4 is a local build from local/A and the session's one from local/B, both 2.0: another"
             " writer (OTHER WRITER), not the same build", b7_url)

        def b7_local() -> bool:
            r = run_folder("b7l", m4={"Version": "2.0", "Source": "Repository", "Repository": "R"},
                           st=stats("2.0", ["magpie4.Source\tLocal"]), reports=inside)
            out, rc, _ = show(r)
            return "  OTHER WRITER  magpie4" in out and "2.0, a local build from a folder not recorded" in out and rc == 1
        case("B7 renv.lock's magpie4 is a repository 2.0 and the session's a local build 2.0, neither with a folder"
             " recorded: OTHER WRITER (a local build is never the same as a repository install)", b7_local)

        def b7_submit() -> bool:
            r = run_folder("b7s", st=stats("2.0"), reports=inside, submit=None)
            s = stat(r)
            out = render(s, r)
            ro = run_folder("b7o", st=stats("2.0"), reports=inside, submit="slurm")
            out_o = render(stat(ro), ro)
            w = wlines(out)
            return (len(w) == 1 and "whether in the run's own R session is not shown (the run folder has no submit.R)" in w[0]
                    and "in the run's own R session (the run folder's submit.R sources" not in out
                    and [c["source"] for c in s["run"]["writers"][0]["candidates"]] == ["session", "renv.lock"]
                    and all(x["magpie4"] is None for x in s["run"]["writers"])
                    and "do not name the magpie4 that wrote report.mif, report.rds" in line_of(out, "all 2 match")
                    and "has a submit.R that does not source output.R with submit \"direct\"" in out_o)
        case("B7 reports inside the window of a run folder with no submit.R (or one that does not source output.R"
             " in-process): the session is not shown to be the writer, both it and renv.lock are candidates (--json), the"
             " writer is unknown and the summary says so", b7_submit)

        def b7_later() -> bool:
            r = run_folder("b7t", st=stats("2.0"), reports={"report.mif": t1 + 5000, "report.rds": t1 + 5000})
            dlock(r, t1 + 1000, "rds_report", {"Version": "2.0", "RemoteSha": "e" * 40})
            dlock(r, t1 + 9000, "rds_report", {"Version": "2.3", "RemoteSha": "3" * 40})
            out, rc, _ = show(r)
            return "  OTHER WRITER  magpie4" in out and "| report writer 2.3, commit 333333333" in out and rc == 1
        case("B7 the dated lockfile before the reports names renv.lock's magpie4, one dated after them a 2.3: the 2.3 is a"
             " candidate, OTHER WRITER, exit 1 (without the later candidates, a match)", b7_later)

        def b7_unsure() -> bool:
            r = run_folder("b7n", st=stats("2.0"), reports={"report.mif": t1 + 2000, "report.rds": t1 + 2000})
            dlock(r, t1 + 500, "rds_report", {"Version": "2.0", "RemoteSha": "e" * 40})
            dlock(r, t1 + 1000, "rds_report", {"Version": "2.0", "RemoteSha": "e" * 40}, mtime=t1 + 5 * 86400)
            s = stat(r)
            out = render(s, r)
            return (all(x["magpie4"] is None for x in s["run"]["writers"]) and "its time is uncertain" in out
                    and "do not name the magpie4 that wrote report.mif, report.rds" in line_of(out, "all 2 match"))
        case("B7 a dated file whose time is uncertain lists a writer of the reports: the writer is unknown even when every"
             " candidate is renv.lock's, and the 'all match' line says the clone is not known to be the code that wrote"
             " them", b7_unsure)

        def b7_before() -> bool:
            r = run_folder("b7b", st=stats("2.0"), reports={"report.mif": t0 - 500, "report.rds": t0 - 500})
            out = render(stat(r), r)
            return ("but the report writer lines do not name the magpie4 that wrote report.mif, report.rds: magpie4's"
                    " clone is b7b/renv.lock's, not known to be the code that wrote them" in line_of(out, "all 2 match"))
        case("B7 reports modified before the window: the 'all match' line carries the caveat that the writer is unknown",
             b7_before)

        def b7_unparsed() -> bool:
            r = run_folder("b7p", st=stats("2.0"), reports={"report.mif": t1 + 2000, "report.rds": t1 + 2000})
            dlock(r, t1 + 1000, "rds_report", {"Version": "2.0", "RemoteSha": "e" * 40}, name="2026-13-01T120000")
            s = stat(r)
            out = render(s, r)
            return (s["dated_lockfiles"][0]["time"] is None and all(x["magpie4"] is None for x in s["run"]["writers"])
                    and "time: unknown (the name's date does not parse)" in out and "its time is uncertain" in out)
        case("B7 a dated file whose name's date does not parse has no time: its order is open and the writer unknown (a"
             " time of 0 put it before the reports, the candidate)", b7_unparsed)

        def b7_folder() -> bool:
            r = run_folder("b7f", st=stats("2.0"), results="orig_name")
            (r / "validation.mif").write_text("v\n", encoding="utf-8")
            out = render(stat(r), r)
            rs = run_folder("b7g", st=stats("2.0"))
            out_s = render(stat(rs), rs)
            return ("  folder: renamed after the run; its config.yml names it output/orig_name (title b7f)" in out
                    and "  folder: " not in out_s and "validation.mif (modified " in out
                    and "copies input/validation.mif in at run start" not in out)
        case("B7 a folder whose config.yml names another results_folder is said to be renamed (not when the names agree);"
             " validation.mif is not said to be copied in at run start when files2export does not list it", b7_folder)

        def b7_maybe() -> bool:
            st_mod = ["On branch x", "Changes not staged for commit:", "\tmodified:   core/x.gms"]
            (root / "core" / "x.gms").write_text("x, edited\n", encoding="utf-8")
            try:
                gm = gams_record(root, {"revision": c1, "status": st_mod})
            finally:
                (root / "core" / "x.gms").write_text("x\n", encoding="utf-8")
            nb = root / "modules" / "10_land" / "b"
            nb.mkdir()
            (nb / "new.gms").write_text("n\n", encoding="utf-8")
            try:
                gf = gams_record(root, {"revision": c1, "status": ["On branch x", "Untracked files:",
                                                                   "\tmodules/10_land/b/"]})
            finally:
                shutil.rmtree(nb)
            tm = gams_text(gm)
            return (gm["tree"] == "maybe" and "they are the run's code" not in tm
                    and "The tree is not known to be the run's code: the files it changes against the run's commit"
                    " (core/x.gms) are the ones the run's tree had changed at its start" in tm
                    and gf["tree"] == "maybe" and gf["tree_only"] == [] and gf["run_only"] == [])
        case("B7 the tree differs from the run's commit exactly in a file the run had changed at its start (core/x.gms):"
             " not known to be the run's code ('maybe'), never 'they are the run's code'; an untracked folder at run start"
             " (modules/10_land/b/) covers the untracked file under it now", b7_maybe)

        # --- B8: the gams line about uncommitted and untracked files ---
        def b8() -> bool:
            nf = root / "modules" / "10_land" / "a" / "new.gms"
            nf.write_text("n\n", encoding="utf-8")
            try:
                tx = gams_text(gams_record(root, {"revision": c1, "status": ["On branch x", "nothing to commit"]}))
            finally:
                nf.unlink()
            return ("against the working tree: no difference, and 1 untracked file(s) in modules/ or core/, which git diff"
                    " does not count" in tx and "untracked file(s) there included" not in tx)
        case("B8 an untracked file only: the gams line no longer counts it among the changes git diff includes and then"
             " says git diff does not count it (it said both)", b8)

        # --- B9: the model root inside a larger repository ---
        def b9() -> bool:
            outer = t / "outer"
            sub = outer / "sub"
            for d in ("modules/10_land/a", "core", "scripts"):
                (sub / d).mkdir(parents=True)
            (sub / "main.gms").write_text("* m\n", encoding="utf-8")
            (sub / "modules" / "10_land" / "a" / "a.gms").write_text("a\n", encoding="utf-8")
            (sub / "scripts" / "start_functions.R").write_text('gms::writeSets(sets, "core/sets.gms")\n', encoding="utf-8")
            subprocess.run(["git", "init", "-q", str(outer)], check=True, capture_output=True, env=genv)
            g(outer, "add", "-A")
            g(outer, "commit", "-qm", "o1")
            co = g(outer, "rev-parse", "HEAD")
            (sub / "modules" / "10_land" / "a" / "a.gms").write_text("a, edited\n", encoding="utf-8")
            gr = gams_record(sub, {"revision": co, "status": ["On branch x", "Changes not staged for commit:",
                                                              "\tmodified:   modules/10_land/a/a.gms"]})
            tx = gams_text(gr)
            return (gr["tree"] == "maybe" and gr["tree_only"] == [] and gr["run_only"] == []
                    and gr["diff_files"] == ["modules/10_land/a/a.gms"] and gr["writesets"] == ["core/sets.gms"]
                    and gr["writesets_where"] == "at the run's commit" and "sub/modules" not in tx)
        case("B9 the model root is a folder of a larger repository: the files git diff names are the model root's"
             " (--relative), so a file the run had changed at its start and the tree changes now are one file, not a"
             " 'run had it changed, the tree has it as at the commit' pair; start_functions.R is read at the run's commit"
             " from the model root", b9)

        # --- B10: a broken renv library link ---
        def b10() -> bool:
            rootB = t / "magpieB"
            (rootB / "modules").mkdir(parents=True)
            (rootB / "main.gms").write_text("* m\n", encoding="utf-8")
            lb = rootB / "renv" / "library" / "R-4.6" / "arch"
            lb.mkdir(parents=True)
            (lb / "magpie4").symlink_to(t / "cache" / "v5" / "magpie4" / "2.0" / "0123abcd" / "magpie4")
            st_b = status(rootB, [cl], None)
            row = next(x for x in st_b["rows"] if x["package"] == "magpie4")
            return (row["verdict"] == "SOURCE UNKNOWN" and row["pin_version"] == "2.0" and exit_code(st_b) == 1
                    and "the renv library link is broken" in line_of(render(st_b), "SOURCE UNKNOWN means"))
        case("B10 the checkout's renv library links magpie4 to a missing cache entry (2.0, the clone's version): SOURCE"
             " UNKNOWN, said why in the legend, exit 1 (it was a match by version, its note printed nowhere)", b10)

        # --- B11: a lockfile that cannot be read ---
        def b11() -> bool:
            r = run_folder("b11", m4=None, st=stats("2.0"))
            (r / "renv.lock").write_text('{"Packages": {"magpie4": {"Vers', encoding="utf-8")
            dlock(r, t1 + 1000, "rds_report", {"Version": "2.0"}).write_text("{", encoding="utf-8")
            out, rc, err = show(r)
            rootT = t / "magpieT"
            (rootT / "modules").mkdir(parents=True)
            (rootT / "main.gms").write_text("* m\n", encoding="utf-8")
            (rootT / "input").mkdir()
            (rootT / "input" / "renv.lock").write_text("[1, 2", encoding="utf-8")
            pt = subprocess.run(cli + ["--magpie-root", str(rootT), "--clones", str(cl), "--full"], capture_output=True,
                                text=True)
            return (rc == 1 and "Traceback" not in err
                    and "b11/renv.lock is there, but it cannot be read (JSONDecodeError)" in line_of(out, "PIN MISSING means")
                    and "(it cannot be read (JSONDecodeError))" in line_of(out, "  dated lockfile ")
                    and pt.returncode == 1 and "Traceback" not in pt.stderr
                    and "input/renv.lock is there, but it cannot be read (JSONDecodeError)" in line_of(pt.stdout,
                                                                                                     "PIN MISSING means"))
        case("B11 a truncated renv.lock (run's or input/), and a truncated dated lockfile: no traceback; PIN MISSING says"
             " the file is there but cannot be read, the dated line says so, exit 1", b11)

        # --- B12: OTHER WRITER with no clone; CLONE MISSING for a run ---
        def b12() -> bool:
            r = run_folder("b12", st=stats("2.1", [REPO_F] + GH1), reports=inside)
            out, rc, _ = show(r, nocl)
            ow = line_of(out, "OTHER WRITER means")
            rc2 = run_folder("b12c", st=stats("2.0"), reports=inside)
            out_c, _, _ = show(rc2, nocl)
            return ("there is no magpie4 clone here" in ow and "the clone is not that magpie4" not in ow
                    and "cite no magpie4 source" in ow and rc == 1
                    and f"`{CLONE_CMD['magpie4']} --renv-lock {rc2.resolve() / 'renv.lock'}` (magpie4, at the run's pin)"
                    in line_of(out_c, "CLONE MISSING means"))
        case("B12 OTHER WRITER and no magpie4 clone at all: the legend says there is no clone (not 'the clone is not that"
             " magpie4'); a run's CLONE MISSING offers the clone command with the run's renv.lock, not the checkout's"
             " lockfile", b12)

        # --- B13: the writer line no longer contradicts itself ---
        def b13() -> bool:
            r = run_folder("b13", st=stats("2.0"), reports={"report.mif": t1 + 2000, "report.rds": t1 + 2000})
            dlock(r, t1 + 1000, "rds_report", {"Version": "2.1", "RemoteSha": "1" * 40}, mtime=t1 + 5 * 86400)
            out = render(stat(r), r)
            rn = run_folder("b13n", st=None, reports={"report.mif": t1 + 2000, "report.rds": t1 + 2000})
            dlock(rn, t1 + 5000, "rds_report", {"Version": "2.1", "RemoteSha": "1" * 40})
            out_n = render(stat(rn), rn)
            return ("no dated lockfile of a later output run lists" not in out and "no dated lockfile known to be dated"
                    " between that step and it lists a script writing it" in out and "its time is uncertain" in out
                    and "no dated lockfile lists a script writing" not in out_n and "no dated lockfile known to be dated no"
                    " later than it lists a script writing it" in out_n and "is dated after it" in out_n)
        case("B13 a report modified after the window with a dated file of uncertain time, or with no window and a dated"
             " file after it: the line no longer says no dated file lists a writer, then names one", b13)

        # --- the notes ---
        def notes() -> bool:
            rl = run_folder("n1", m4={"Version": "2.0", "Source": "Local"}, st=stats("2.0", ["magpie4.Source\tLocal"]))
            out_l = render(stat(rl), rl)
            rp = run_folder("n2", m4=None, st=stats("2.0"))
            out_p = render(stat(rp), rp)
            return ("pin 2.0, a local build from a folder not recorded (run lockfile (n1/renv.lock))" in out_l
                    and "a local build at -" not in out_l
                    and "2.0, commit eeeeeeeee; the clone is at that version, by version only" in line_of(out_p,
                                                                                                      "PIN MISSING means"))
        case("NOTES a local build with no RemoteUrl reads 'from a folder not recorded', as m4_text does (not 'at -'); with"
             " no renv.lock, PIN MISSING says whether the clone is at the session's magpie4", notes)

        # --- round 3 (pins.py as a reporter): the FIXVER3 MAJORs, the start-script caveat, every data set ---
        later = {"report.mif": t1 + 5000, "report.rds": t1 + 5000}
        SAME = [REPO_F, "magpie4.RemoteType\trepository"]     # the session: renv.lock's R 2.0 below, by version

        def r31() -> bool:
            r = run_folder("r31", m4={"Version": "2.0", "Source": "Repository", "Repository": "R"}, st=stats("2.0", SAME),
                           reports=later)
            dlock(r, t1 + 1000, "rds_report", {"Version": "2.0", "Source": "unknown"})
            out, rc, _ = show(r)
            return ("  OTHER WRITER  magpie4" in out and "| report writer 2.0, of unknown source" in out
                    and "all 2 match" not in out and "OTHER WRITER means" in out and rc == 1)
        case("R31 renv.lock records magpie4 R 2.0 (no commit), and the dated lockfile that names the reports' writer"
             " records 2.0 with Source \"unknown\": the writer is of unknown source, so OTHER WRITER, not 'all 2 match',"
             " exit 1 (with dated_rec's unknown flag dropped it was all 2 match, exit 0)", r31)

        def r23() -> bool:
            r = run_folder("r23", st=stats(None, []), reports=inside)
            out, rc, _ = show(r)
            return ("  all 2 match: each clone is the pinned version" in out
                    and "but the report writer lines do not name the magpie4 that wrote report.mif, report.rds:"
                    " magpie4's clone is r23/renv.lock's, not known to be the code that wrote them" in out
                    and "runstatistics.rda records no magpie4 for it, so renv.lock's magpie4" in " ".join(wlines(out))
                    and rc == 0)
        case("R23 reports inside the window, submit.R sources output.R in the run's session, but runstatistics.rda records"
             " no magpie4 for that session: renv.lock's is only the candidate, so the 'all 2 match' line adds that the"
             " writer lines do not name the magpie4 that wrote the reports (naming the run-end writer without the"
             " session as its source dropped that caveat)", r23)

        def d4() -> bool:
            res = []
            for nm, body, why in (("d4t", '{"Packages": {"magpie4": {"Vers', "it cannot be read (JSONDecodeError)"),
                                  ("d4n", json.dumps({"Packages": {"madrat": {"Version": "1.0"}}}), "it names no magpie4")):
                r = run_folder(nm, st=stats("2.0"), reports=later)
                f = dlock(r, t1 + 1000, "rds_report", {})
                f.write_text(body, encoding="utf-8")
                os.utime(f, (t1 + 1000, t1 + 1000))
                out, rc, _ = show(r)
                res.append("  OTHER WRITER  magpie4" in out and f"| report writer unknown ({f.name}: {why})" in out
                           and f"is {f.name}, but {why}: the magpie4 that wrote it is unknown, not shown to be"
                           " renv.lock's" in " ".join(wlines(out))
                           and f"no magpie4 can be read from {f.name}: {why}" in line_of(out, "OTHER WRITER means")
                           and f"({why}) ({f.name})" in line_of(out, "  dated lockfile ")
                           and "all 2 match" not in out and "its magpie4 - is the candidate" not in out and rc == 1)
            return all(res) and len(res) == 2
        case("D4 the dated lockfile between the window and the reports is truncated, or names no magpie4, and renv.lock's"
             " E 2.0 equals the clone: an unknown writer, OTHER WRITER, the writer line says the file cannot be read (or"
             " names no magpie4), exit 1 (it said 'its magpie4 - is the candidate', all 2 match, exit 0)", d4)

        def hedge_held() -> bool:
            txt = gams_text(gams_record(root, {"revision": c1, "status": [
                "On branch x", "Changes not staged for commit:", "\tmodified:   main.gms"]}))
            return ("main.gms, which the start scripts rewrite from the run's configuration at every start"
                    " (lucode2::manipulateConfig); full.gms holds it as the run used it" in txt and ", which is HEAD" in txt
                    and "without the run's commit" not in txt and "cannot be separated" not in txt
                    and "cannot be told apart from that here" not in txt)
        case("HEDGE the repository holds the run's commit (HEAD): main.gms changed at start is said to be rewritten from"
             " the configuration and held in full.gms as run, and no caveat is printed in place of the old 'cannot be"
             " told apart' clause", hedge_held)

        def hedge_absent() -> bool:
            txt = gams_text(gams_record(root, {"revision": "f" * 40, "status": [
                "On branch x", "Changes not staged for commit:", "\tmodified:   main.gms",
                "\tmodified:   modules/10_land/a/input.gms"]}))
            return ("main.gms and 1 input.gms file(s), which the start scripts rewrite from the run's configuration at"
                    " every start (lucode2::manipulateConfig); full.gms holds them as the run used them (without the"
                    " run's commit, a hand edit to them cannot be separated from that rewrite here)" in txt
                    and ", which this repository does not hold" in txt and txt.count("without the run's commit") == 1
                    and "cannot be told apart from that here" not in txt)
        case("HEDGE the repository does not hold the run's commit: the same statement, plus a one-line caveat that"
             " without the run's commit a hand edit cannot be separated from the start scripts' rewrite", hedge_absent)

        EL = "; outside modules/, core/ and main.gms, git status at run start listed "

        def elsewhere_cli() -> bool:
            st_el = ([f"revision\t{c1}", f"timeOutputStart\t{t0:.3f}", f"timeOutputEnd\t{t1:.3f}", "status\tOn branch x",
                      "status\tChanges not staged for commit:", "status\t\tmodified:   scripts/x.R",
                      "status\t\tmodified:   renv.lock"] + ["magpie4\t2.0", REPO_F, "magpie4.RemoteType\trepository",
                                                             "magpie4.RemoteSha\t" + "e" * 40])
            out, _, err = show(run_folder("elsewhere", st=st_el))
            gl = line_of(out, "  gams: ")
            out0, _, _ = show(run_folder("elsewhere_none", st=stats()))
            g0 = line_of(out0, "  gams: ")
            tail = gl.split(EL, 1)[1] if EL in gl else ""
            return (EL + "2 file(s): scripts/x.R, renv.lock. " in gl
                    and "at run start the tree had no change in modules/, core/ or main.gms (stats$status)" + EL in gl
                    and "they are the run's code" in gl                     # the verdict on modules/ and core/ unchanged
                    and not re.search(r"rewr|regenerat|by hand|because|so changed", tail.split(". ", 1)[0])
                    and g0 and "outside modules/" not in g0 and "outside modules/" not in out0 and not err.strip())
        case("START-ELSEWHERE --run: a run whose tree had scripts/x.R and renv.lock changed at its start lists them on the"
             " gams line, in git's order, as a plain list (no claim about why), after the modules/core/main.gms"
             " statement, with the tree verdict unchanged; a run with no such change prints no such list", elsewhere_cli)

        def elsewhere_record() -> bool:
            st_mix = ["On branch x", "Changes to be committed:", "\tnew file:   scripts/start/projects/p.R",
                      "Changes not staged for commit:", "\tmodified:   modules/10_land/a/realization.gms",
                      "\tmodified:   renv/activate.R", "", "Untracked files:", "\trenv.lock"]
            g_mix = gams_record(root, {"revision": c1, "status": st_mix})
            t_mix = gams_text(g_mix)
            g_none = gams_record(root, {"revision": c1, "status": ["On branch x", "Changes not staged for commit:",
                                                                     "\tmodified:   main.gms"]})
            t_none = gams_text(g_none)
            t_unr = gams_text(gams_record(root, {"revision": c1, "status": ["Auf Branch x", " geändert:   scripts/x.R"]}))
            return (g_mix["changed_at_start"] == ["modules/10_land/a/realization.gms"]
                    and g_mix["start_elsewhere"] == ["scripts/start/projects/p.R", "renv/activate.R", "renv.lock"]
                    and EL + "3 file(s): scripts/start/projects/p.R, renv/activate.R, renv.lock" in t_mix
                    and t_mix.index("1 file(s) in which the start scripts regenerate sections") < t_mix.index(EL)
                    and g_none["start_elsewhere"] == [] and "outside modules/" not in t_none
                    and "could not be read" in t_unr and "outside modules/" not in t_unr)
        case("START-ELSEWHERE record: staged, unstaged and untracked files outside modules/, core/ and main.gms go to"
             " start_elsewhere (changed_at_start keeps modules/ only); the text lists them after the sorted files; none,"
             " or a status that could not be read, prints no list", elsewhere_record)

        # --- the files changed at the run's start, whole: two lists, one path a line (a reader that gets a count or a cut
        # list fills the gap with names it makes up) ---
        def start_lists(out: str) -> dict[str, tuple[str, list[str]]]:
            """name -> (the rest of its head line, its lines) for the two lists under the gams line."""
            got: dict[str, tuple[str, list[str]]] = {}
            cur = None
            for ln in out.splitlines():
                m = re.match(r"  (modified|untracked) at start (.*)$", ln)
                if m:
                    cur = m.group(1)
                    got[cur] = (m.group(2), [])
                elif cur and ln.startswith("    "):
                    got[cur][1].append(ln[4:])
                else:
                    cur = None
            return got

        def with_status(name: str, lines: list[str], rev: str | None = None) -> Path:
            st_ = [x for x in stats() if x not in clean]
            if rev:
                st_[0] = f"revision\t{rev}"
            return run_folder(name, st=st_[:1] + ["status\t" + x for x in lines] + st_[1:])
        WD = "Changes not staged for commit:"
        inputs = [f"modules/{i:02d}_m/r/input.gms" for i in range(10, 33)]
        few = (["On branch x", "Changes to be committed:", "\tnew file:   modules/10_land/n/realization.gms",
                "\trenamed:    scripts/old.R -> scripts/new.R", WD, "\tmodified:   main.gms"]
               + [f"\tmodified:   {x}" for x in inputs]
               + ["\tdeleted:    core/gone.gms", "", "Untracked files:", "\tmodules/10_land/mine/", "\tscripts/my start.R"])
        few_mod = (["modules/10_land/n/realization.gms (new file)", "scripts/new.R (renamed from scripts/old.R)", "main.gms"]
                   + inputs + ["core/gone.gms (deleted)"])

        def lists_whole() -> bool:
            res = []
            for flags in (["--full"], []):
                r = with_status("lists" + "f" * len(flags), few)
                p_ = subprocess.run(cli + ["--magpie-root", str(root), "--run", str(r), "--clones", str(cl), *flags],
                                    capture_output=True, text=True, env=penv)
                got = start_lists(p_.stdout)
                gl = line_of(p_.stdout, "  gams: ")
                res.append(got.get("modified") == ("(27, from stats$status):", few_mod)
                           and got.get("untracked") == ("(2, from stats$status):", ["modules/10_land/mine/", "scripts/my start.R"])
                           and "main.gms and 23 input.gms file(s), which the start scripts rewrite" in gl      # beside it
                           and "names not shown" not in p_.stdout)
            return res == [True, True]
        case("START-LISTS --run prints every file the run's tree had changed at its start, one path a line, in two lists"
             " (modified at start, untracked at start), with git's word for a file that is new, deleted or renamed, beside"
             " the explanation on the gams line; with and without --full", lists_whole)

        many_m = [f"modules/{i:02d}_m/r{j}/input.gms" for i in range(10, 45) for j in range(2)]     # 70
        many_u = [f"scripts/start/projects/p{i:03d}.R" for i in range(61)]
        many = ["On branch x", WD] + [f"\tmodified:   {x}" for x in many_m] + ["Untracked files:"] + ["\t" + x for x in many_u]

        def lists_long() -> bool:
            r = with_status("long run", many)                        # a space: the command must quote it
            out, _, _ = show(r)
            got = start_lists(out)
            m, u = got["modified"], got["untracked"]
            cmd = re.search(r"`(python3 [^`]*)`", m[1][60]) if len(m[1]) == 61 else None
            if not cmd or not u[1][60:]:
                return False
            run_ = subprocess.run(["bash", "-c", cmd.group(1).replace("python3 ", f"{sys.executable} ", 1)], cwd=root,
                                  capture_output=True, text=True, env=penv)
            whole = start_lists(run_.stdout)
            return (m[0] == "(70, from stats$status):" and m[1][:60] == many_m[:60] and m[1][60].startswith("10 more, ")
                    and "names not shown: do not guess them" in m[1][60] and cmd.group(1).endswith("--all")
                    and u[1][:60] == many_u[:60] and u[1][60].startswith("1 more, ") and len(u[1]) == 61
                    and whole["modified"][1] == many_m and whole["untracked"][1] == many_u and "names not shown" not in run_.stdout)
        case("START-LISTS above 60 paths in a list: the first 60, the number left, the exact command that prints the rest"
             " (run here as printed, from the model root: it prints every path) and 'names not shown: do not guess them'",
             lists_long)

        def lists_none() -> bool:
            o0 = show(run_folder("lists none", st=stats()))[0]
            o1 = show(with_status("lists unread", ["Auf Branch x", " geändert:   scripts/x.R"]))[0]
            o2 = show(run_folder("lists nostats"))[0]
            return ("\n  modified at start (0, from stats$status): none\n  untracked at start (0, from stats$status): none\n" in o0
                    and all("\n  modified and untracked at start: not known (stats$status could not be read): do not guess names\n"
                            in o for o in (o1, o2)))
        case("START-LISTS a run whose tree had no change at its start says none, and one whose status cannot be read says"
             " not known, never none", lists_none)

        def lists_states() -> bool:
            """git's real texts (2.47): untracked files not listed; a merge with `both deleted`; copies; one file in two
            sections; a file taken out of the index that is still there; a line in no form known here."""
            unl = "Untracked files not listed (use -u option to show untracked files)"
            o1 = show(with_status("lists uno", ["On branch x", WD, "\tmodified:   scripts/a.R", "", unl]))[0]
            o2 = show(with_status("lists uno clean", ["On branch x", "nothing to commit (use -u to show untracked files)"], rev=c1))[0]
            o3 = show(with_status("lists merge", ["On branch x", "Changes to be committed:", "\tmodified:   core/a.gms",
                                                  "\tcopied:     core/a.gms -> core/b.gms", "\tdeleted:    core/kept.gms",
                                                  "Unmerged paths:", "\tboth deleted:    modules/10_land/c.gms", WD,
                                                  "\tmodified:   core/a.gms", "\tturned round: core/odd.gms",
                                                  "Submodules changed but not updated:", "\t* sub 123...456 (1):",
                                                  "Untracked files:", "  (use \"git add <file>...\")", "\tcore/kept.gms", "\t(old) x.gms"], rev=c1))[0]
            g3 = line_of(o3, "  gams: ")
            return ("\n  untracked at start: not listed (git status at the run's start left them out): do not guess names\n" in o1
                    and "untracked at start (0" not in o1 and "\n  modified at start (1, from stats$status):\n    scripts/a.R\n" in o1
                    and "untracked at start: not listed" in o2 and "at run start the tree had no change to a tracked file in "
                    "modules/, core/ or main.gms, and untracked files were not listed (stats$status)" in o2
                    and "equal the run's commit's, and the run's tree had no other change" not in o2
                    and start_lists(o3)["modified"][1] == ["core/a.gms", "core/b.gms (copied from core/a.gms)",
                                                           "core/kept.gms (deleted in git's index only: the file is there, untracked)",
                                                           "modules/10_land/c.gms (both deleted)"]
                    and "\n  untracked at start (1, from stats$status):\n    (old) x.gms\n" in o3 and "had no change in modules/" not in o3
                    and "\n  in git status at start, 2 line(s) this tool does not understand:\n    turned round: core/odd.gms\n"
                        "    * sub 123...456 (1):\n" in o3
                    and g3.count("core/a.gms") == 1 and g3.count("core/kept.gms") == 1 and "modules/10_land/c.gms" in g3
                    and "4 file(s) the start scripts do not write" in g3 and "2 line(s) of it are not understood" in g3
                    and "they are the run's code" not in o3)
        case("START-LISTS untracked files are listed, none, or `not listed` (git status without them), never `none` for the last;"
             " `copied:` and `both deleted:` are named; no path stands twice; a line not understood is printed, and then"
             " nothing says that the tree had no change or is the run's code", lists_states)

        def no_bare_more() -> bool:
            """Nothing else in a --run report is cut without the command that prints the rest."""
            r = with_status("cut", many + ["Changes not staged for commit:"] + [f"\tmodified:   core/c{i}.gms" for i in range(9)]
                            + [f"\tmodified:   modules/{i:02d}_m/module.gms" for i in range(10, 20)])
            (r / "info.txt").write_text("".join(f"Used data set: r{i}.tgz\nmd5sum: {i:032d}\n" for i in range(9)),
                                        encoding="utf-8")
            out, _, _ = show(r)
            cut = re.findall(r"and \d+ more[^,;:]{0,8}.{0,60}", out)
            cmds = re.findall(r"and \d+ more \(all of them, from the model root: `(python3 [^`]* --all)`\)", out)
            if not cut or len(cmds) != len(cut) or len(set(cmds)) != 1:
                return False
            full_ = subprocess.run(["bash", "-c", cmds[0].replace("python3 ", f"{sys.executable} ", 1)], cwd=root,
                                   capture_output=True, text=True, env=penv).stdout
            return (not re.search(r"and \d+ more", full_) and "core/c8.gms" in line_of(full_, "  gams: ")
                    and "r8.tgz" in line_of(full_, "  input data: "))
        case("START-LISTS every other list a --run report cuts ('and N more') names the exact command that prints it whole,"
             " and that command's output cuts none", no_bare_more)

        def exact_cmd() -> bool:
            """The command is the hub's form in a standard checkout, and names the folder and the model elsewhere."""
            std = t / "std"
            (std / "magpie-agent").mkdir(parents=True)
            f = agent_commands.exact_command
            return (f(std / "magpie-agent", std, "gen/pins.py", "--run", std / "output" / "r 1", "--all")
                    == "python3 magpie-agent/gen/pins.py --run 'output/r 1' --all"
                    and f(std / "magpie-agent", root, "gen/pins.py", "--run", std / "r")
                    == f"python3 {std}/magpie-agent/gen/pins.py --magpie-root . --run {std}/r")
        case("START-LISTS the printed command: `python3 magpie-agent/...` with paths from the model root in a standard"
             " checkout; elsewhere the agent folder's own path and --magpie-root .", exact_cmd)

        def data_all() -> bool:
            d = compare_data([{"name": "s.tgz", "md5": "1" * 32}, {"name": "b.tgz", "md5": "2" * 32},
                              {"name": "q.tgz", "md5": "3" * 32}, {"name": "n.tgz", "md5": None}],
                             [{"name": "n.tgz", "md5": "5" * 32}, {"name": "q.tgz", "md5": "4" * 32},
                              {"name": "s.tgz", "md5": "1" * 32}, {"name": "h.tgz", "md5": "6" * 32}])
            txt = data_text(d)
            same = data_text(compare_data([{"name": "a.tgz", "md5": "1" * 32}], [{"name": "a.tgz", "md5": "1" * 32}]))
            dn = compare_data([{"name": "z.tgz", "md5": "1" * 32}, {"name": "k.tgz", "md5": None}],
                              [{"name": "k.tgz", "md5": "2" * 32}, {"name": "z.tgz", "md5": "1" * 32}])
            names = data_text(dn)
            r = run_folder("dsets", st=stats("2.0"))
            (r / "info.txt").write_text(info + "Used data set: extra.tgz\nmd5sum: " + "c" * 32 + "\n", encoding="utf-8")
            out, _, _ = show(r)
            return ("the run's info.txt names 4 data set(s): s.tgz (shared with the checkout), b.tgz (run only), q.tgz"
                    " (same name, other md5 sum), n.tgz (shared with the checkout by name, md5 not compared)" in txt
                    and dn["state"] == "names"
                    and "the run's info.txt names 2 data set(s): z.tgz (shared with the checkout), k.tgz (shared with the"
                    " checkout by name, md5 not compared)" in names
                    and "run only: b.tgz" in txt and "checkout only: h.tgz" in txt and "h.tgz (" not in txt
                    and "the run's info.txt names 1 data set(s): a.tgz (shared with the checkout)" in same
                    and "the run's info.txt names 2 data set(s): d1.tgz (shared with the checkout), extra.tgz (run only)"
                    in line_of(out, "  input data: "))
        case("DATA the input data line lists every data set of the run in its order (not sorted), the ones shared with"
             " the checkout included and so labelled (it used to list only the sets on one side), also when the sets are"
             " the same, and in the names state (an md5 NA) the set is labelled shared by name, md5 not compared",
             data_all)

        def data_unknown() -> bool:
            run_sets = [{"name": "y.tgz", "md5": "1" * 32}, {"name": "c.tgz", "md5": None}]
            d = compare_data(run_sets, None)
            txt = data_text(d)
            norun = data_text(compare_data(None, run_sets))
            empty = data_text(compare_data([], None))
            return (d["state"] == "unknown"
                    and "the checkout has no input/info.txt" in txt
                    and txt.endswith("; the run's info.txt names 2 data set(s) (not compared: no input/info.txt):"
                                     " y.tgz, c.tgz")
                    and "the run folder has no info.txt" in norun and "data set(s)" not in norun
                    and "data set(s)" not in empty)
        case("DATA the checkout has no input/info.txt: the run's data sets are still listed, in the run's order, labelled"
             " not compared (they were known but not listed); without the run's info.txt nothing is listed", data_unknown)

        # --- fix round 2: the one-sided fixtures mirrored, N4, N6, N7 ---
        def data_here_na() -> bool:
            d = compare_data([{"name": "a.tgz", "md5": "1" * 32}, {"name": "b.tgz", "md5": "2" * 32}],
                             [{"name": "a.tgz", "md5": None}, {"name": "b.tgz", "md5": "2" * 32}])
            return (d["state"] == "names" and d["md5_unchecked"] == ["a.tgz"]
                    and "a.tgz (shared with the checkout by name, md5 not compared), b.tgz (shared with the checkout)"
                    in data_text(d))
        case("DATA the checkout's input/info.txt records no md5 sum (NA) for a set the run records one for: names state,"
             " the set labelled shared by name, md5 not compared (only a run-side NA was tested)", data_here_na)

        def data_here_none() -> bool:
            d = compare_data([{"name": "y.tgz", "md5": "1" * 32}, {"name": "c.tgz", "md5": None}], [])
            txt = data_text(d)
            return (d["state"] == "unknown" and not d["here_missing"]
                    and txt.endswith("; the run's info.txt names 2 data set(s) (not compared: the checkout's"
                                     " input/info.txt names no data set): y.tgz, c.tgz")
                    and "no input/info.txt)" not in txt)
        case("DATA the checkout's input/info.txt exists but names no data set: the run's sets are listed in its order,"
             " labelled not compared because the checkout's file names none (they were known but not listed)",
             data_here_none)

        def data_twice() -> bool:
            a1, a2 = {"name": "a.tgz", "md5": "1" * 32}, {"name": "a.tgz", "md5": "2" * 32}
            b = {"name": "b.tgz", "md5": "3" * 32}
            run2 = compare_data([a1, b, a2], [b, a2])
            here2 = compare_data([b, a2], [a1, b, a2])
            eq2 = compare_data([b, a2, a2], [a2, b])
            txt = data_text(run2)
            return (run2["state"] == "differ" and run2["md5_twice"] == ["a.tgz"] and here2["state"] == "differ"
                    and "a.tgz (recorded twice with different md5 sums)" in txt
                    and "; recorded twice with different md5 sums: a.tgz" in txt
                    and "a.tgz (recorded twice with different md5 sums)" in data_text(here2)
                    and eq2["state"] == "same")
        case("DATA an info.txt (the run's or the checkout's) names a data set twice with different md5 sums: differ, the"
             " set so labelled (only the last md5 was kept, which could read as same); twice with one md5 stays same",
             data_twice)

        def n6() -> bool:
            outs = []
            for nm, ver in (("n6n", 2.0), ("n6s", "2.0")):
                r = run_folder(nm, m4={**E, "Version": ver}, st=stats("2.0"))
                out, rc, err = show(r)
                outs.append((out.replace(nm, "X"), rc, err))
            return (outs[0] == outs[1] and outs[0][0] and "Traceback" not in outs[0][2] and outs[0][1] == 0
                    and pkg_record({"Version": 2})["version"] == "2" and pkg_record({"Version": True})["version"] is None
                    and pkg_record({"Version": "2.0", "RemoteSha": 7})["sha"] == "7")
        case("N6 renv.lock records magpie4's Version as a JSON number (2.0): read as the text 2.0, the same line and exit as"
             " for \"2.0\" (it crashed with TypeError); a field of another type is read as not recorded", n6)

        def d5() -> bool:
            res = []
            for nm, m4 in (("d5c", {"Source": "GitHub", "RemoteType": "github", "RemoteSha": "9" * 40}),
                           ("d5l", {"Source": "Local", "RemoteType": "local", "RemoteUrl": "../src/magpie4"})):
                r = run_folder(nm, st=stats("2.0"), reports=later)
                f = dlock(r, t1 + 1000, "rds_report", m4)
                out, rc, _ = show(r)
                why = "it records no magpie4 version"
                res.append("  OTHER WRITER  magpie4" in out and f"| report writer unknown ({f.name}: {why})" in out
                           and f"no magpie4 can be read from {f.name}: {why}" in line_of(out, "OTHER WRITER means")
                           and "all 2 match" not in out and rc == 1)
            return all(res) and len(res) == 2
        case("D5 the dated lockfile the writer rule picks records magpie4 with no Version, once with a commit and once as"
             " a local build: an unreadable file, an unknown writer, OTHER WRITER, exit 1 (either kind let through gave"
             " no writer or a writer at no version)", d5)

        def d6() -> bool:
            r = run_folder("d6", st=stats("2.0"), reports=later)
            f = dlock(r, t1 + 1000, "rds_report", {})
            f.write_text('{"Packages": {"magpie4": {"Vers', encoding="utf-8")
            os.utime(f, (t1 + 1000, t1 + 1000))
            out, rc, _ = show(r)
            legend = line_of(out, "OTHER WRITER means")
            m4row = next(x for x in stat(r)["rows"] if x["package"] == "magpie4")
            named = [c for c in m4row.get("report_writers") or [] if c.get("unreadable")]
            return ("no clone can be shown to be that build" in legend and "the clone is not that magpie4" not in legend
                    and len(named) == 1 and named[0].get("unreadable", "").startswith(f.name)
                    and sorted(named[0]["files"]) == ["report.mif", "report.rds"] and rc == 1)
        case("D6 report.mif and report.rds are both named to the same unreadable dated lockfile: one grouped candidate"
             " (both reports), and the legend says no clone can be shown to be that build (not 'the clone is not that"
             " magpie4', which it said when dated_rec did not mark the record unknown)", d6)

        def hedge_diverged() -> bool:
            dv = t / "div"
            for d in ("modules/10_land/a", "core"):
                (dv / d).mkdir(parents=True)
            (dv / "main.gms").write_text("* m\n", encoding="utf-8")
            (dv / "core" / "x.gms").write_text("x\n", encoding="utf-8")
            subprocess.run(["git", "init", "-q", str(dv)], check=True, capture_output=True, env=genv)
            g(dv, "add", "-A")
            g(dv, "commit", "-qm", "base")
            base = g(dv, "rev-parse", "HEAD")
            (dv / "core" / "x.gms").write_text("run\n", encoding="utf-8")
            g(dv, "commit", "-qam", "run")
            run_c = g(dv, "rev-parse", "HEAD")
            g(dv, "checkout", "-q", "-b", "other", base)
            (dv / "core" / "y.gms").write_text("y\n", encoding="utf-8")
            g(dv, "add", "-A")
            g(dv, "commit", "-qm", "other")
            rec = gams_record(dv, {"revision": run_c, "status": [
                "On branch x", "Changes not staged for commit:", "\tmodified:   main.gms"]})
            txt = gams_text(rec)
            return (rec["state"] == "diverged" and "does not descend from" in txt
                    and "full.gms holds it as the run used it" in txt
                    and "without the run's commit" not in txt and "cannot be separated" not in txt)
        case("HEDGE the repository holds the run's commit but HEAD diverged from it (BAU_TCendo's state): no caveat, the"
             " commit is held", hedge_diverged)

        def hedge_nogit() -> bool:
            ng = t / "nogit"
            (ng / "modules").mkdir(parents=True)
            (ng / "main.gms").write_text("* m\n", encoding="utf-8")
            rec = gams_record(ng, {"revision": c1, "status": [
                "On branch x", "Changes not staged for commit:", "\tmodified:   main.gms"]})
            txt = gams_text(rec)
            return (rec["state"] == "no git" and "the model root is not a git repository here" in txt
                    and "full.gms holds it as the run used it (without the run's commit, a hand edit to it cannot be"
                    " separated from that rewrite here)" in txt and txt.count("without the run's commit") == 1)
        case("HEDGE the model root is not a git repository: the caveat prints (the run's commit is not held here)",
             hedge_nogit)
    return checks


def self_test_report_deps() -> list[tuple[str, bool]]:
    """GDPuc and gdx2 (REPORT_DEPS), cloned at input/renv.lock's pin, that magpie4 calls for its reports with the renv
    library's version (or, for a run, its renv.lock's): release-6 audit F2's fixture (gdx2 clone at input/renv.lock's
    0.5.0, the renv library's gdx2 0.6.0, where the row was counted as a match and not listed) and its controls."""
    checks: list[tuple[str, bool]] = []
    genv = {**fixture_env(), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "t",
            "GIT_AUTHOR_EMAIL": "t@example.org", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.org"}

    def g(repo: Path, *args: str) -> str:
        return subprocess.run(["git", "-C", str(repo), "-c", "commit.gpgsign=false", *args], check=True,
                              capture_output=True, text=True, env=genv).stdout.strip()

    def lock(path: Path, packages: dict) -> None:
        path.write_text(json.dumps({"Packages": packages}), encoding="utf-8")

    def installed(lib: Path, name: str, ver: str, sha: str) -> None:
        (lib / name).mkdir(parents=True, exist_ok=True)
        (lib / name / "DESCRIPTION").write_text(f"Package: {name}\nVersion: {ver}\nRemoteType: github\nRemoteSha: {sha}\n",
                                                encoding="utf-8")

    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        root = t / "magpie"
        (root / "modules").mkdir(parents=True)
        (root / "main.gms").write_text("* m\n", encoding="utf-8")
        (root / "input").mkdir()
        cl = t / "clones"
        sha = {}
        try:
            for name, ver in (("gdx2", "0.5.0"), ("GDPuc", "1.6.1"), ("magpie4", "2.76.4")):
                (cl / name).mkdir(parents=True)
                (cl / name / "DESCRIPTION").write_text(f"Package: {name}\nVersion: {ver}\n", encoding="utf-8")
                subprocess.run(["git", "init", "-q", str(cl / name)], check=True, capture_output=True, env=genv)
                g(cl / name, "add", "-A")
                g(cl / name, "commit", "-qm", "x")
                sha[name] = g(cl / name, "rev-parse", "HEAD")
        except (subprocess.CalledProcessError, FileNotFoundError) as e:
            return [(f"the git fixture of the GDPuc/gdx2 cases could be built ({e})", False)]
        pins_in = {"gdx2": {"Version": "0.5.0", "RemoteSha": sha["gdx2"]},
                   "GDPuc": {"Version": "1.6.1", "RemoteSha": sha["GDPuc"]},
                   "magpie4": {"Version": "2.76.4", "RemoteSha": sha["magpie4"]}}
        lock(root / "input" / "renv.lock", pins_in)
        lib = root / "renv" / "library" / "macos" / "R-4.5" / "aarch64-apple-darwin20"
        installed(lib, "gdx2", "0.6.0", "f" * 40)
        installed(lib, "GDPuc", "1.6.1", sha["GDPuc"])
        installed(lib, "magpie4", "2.76.4", sha["magpie4"])
        st = status(root, [cl], None)
        out = render(st)
        by = {r["package"]: r for r in st["rows"]}
        checks.append(("RD1 (audit F2) gdx2's clone at input/renv.lock's 0.5.0, the renv library's gdx2 0.6.0: the row is"
                       " not counted as a match of what magpie4 runs but listed, naming the library's version; the count"
                       " leaves it out; the legend says not to cite it as the code that ran; GDPuc, whose library version is"
                       " the clone, and magpie4 are counted; exit 0 for what is counted",
                       by["gdx2"].get("not_counted") is True and by["gdx2"]["verdict"] == "match"
                       and "GDPuc" not in st["not_counted"] and st["n"] == 2 and st["n_not_matching"] == 0
                       and "package pins (checkout): 2 of 2 clones match their pin (gdx2 not counted: see its row)" in out
                       and "  not counted   gdx2           pin 0.5.0 (input/renv.lock) | clone 0.5.0 | for magpie4's"
                       " reports: the renv library has gdx2 0.6.0, commit fffffffff, not the clone's" in out
                       and "  not counted: gdx2 matches its pin" in out
                       and "do not cite the clone as the code that ran" in out
                       and "GDPuc" not in out and exit_code(st) == 0))
        installed(lib, "gdx2", "0.5.0", sha["gdx2"])
        st_eq = status(root, [cl], None)
        out_eq = render(st_eq)
        checks.append(("RD2 NEGATIVE CONTROL: the renv library's gdx2 is the clone (same commit): counted, not listed, no"
                       " not-counted line",
                       not st_eq["not_counted"] and st_eq["n"] == 3 and "3 of 3 clones match their pin" in out_eq
                       and "not counted" not in out_eq and exit_code(st_eq) == 0))
        installed(lib, "gdx2", "0.5.0", "e" * 40)
        st_sc = status(root, [cl], None)
        checks.append(("RD3 the renv library's gdx2 has the clone's version at another commit: not counted (the commits"
                       " decide, as for magpie4)", st_sc["not_counted"] == ["gdx2"]
                       and "renv library has gdx2 0.5.0, commit eeeeeeeee, not the clone's" in render(st_sc)))
        shutil.rmtree(root / "renv")
        st_nl = status(root, [cl], None)
        out_nl = render(st_nl)
        checks.append(("RD4 no renv library in the model root: GDPuc and gdx2 are not counted (no version to compare), and"
                       " their rows say so; magpie4 keeps its no-library row; the 0-of-n line speaks of the counted"
                       " clones only",
                       st_nl["not_counted"] == ["GDPuc", "gdx2"] and st_nl["n"] == 1
                       and "(GDPuc and gdx2 not counted: see their rows)" in out_nl
                       and "  not counted   GDPuc          pin 1.6.1 (input/renv.lock) | clone 1.6.1 | for magpie4's"
                       " reports: the model root has no renv library to compare against" in out_nl
                       and "no installed magpie4: the model root has no renv library" in out_nl
                       and "0 of 1 means no counted clone matches its pin" in out_nl
                       and "only magpie4 was counted" not in out_nl))
        lock(root / "input" / "renv.lock", {**pins_in, "gdx2": {"Version": "0.4.0", "RemoteSha": "d" * 40}})
        lib.mkdir(parents=True)
        installed(lib, "gdx2", "0.5.0", sha["gdx2"])
        installed(lib, "GDPuc", "1.6.1", sha["GDPuc"])
        installed(lib, "magpie4", "2.76.4", sha["magpie4"])
        st_mm = status(root, [cl], None)
        checks.append(("RD5 a clone that does not match input/renv.lock stays a counted MISMATCH (exit 1), whatever the"
                       " library holds; its row also says the library's gdx2 is the clone's",
                       {r["package"]: r for r in st_mm["rows"]}["gdx2"]["verdict"] == "MISMATCH"
                       and not st_mm["not_counted"] and exit_code(st_mm) == 1
                       and "for magpie4's reports: the renv library has gdx2 0.5.0, commit " + sha["gdx2"][:9]
                       + ", the clone's" in render(st_mm)))
        # --run: the run's renv.lock decides what magpie4 calls (data sets the checkout's, so input/renv.lock judges
        # the preprocessing side)
        lock(root / "input" / "renv.lock", pins_in)
        info = "Used data set: d1.tgz\nmd5sum: " + "b" * 32 + "\n"
        (root / "input" / "info.txt").write_text(info, encoding="utf-8")
        run = root / "output" / "runR"
        run.mkdir(parents=True)
        (run / "info.txt").write_text(info, encoding="utf-8")
        (run / "full.gms").write_text("* full\n", encoding="utf-8")
        (run / "config.yml").write_text("title: runR\n", encoding="utf-8")
        nobin = t / "nobin"
        nobin.mkdir()
        lock(run / "renv.lock", {**pins_in, "gdx2": {"Version": "0.6.0", "RemoteSha": "f" * 40}})
        st_r = status(root, [cl], run, path_env=str(nobin))
        out_r = render(st_r, run)
        lock(run / "renv.lock", pins_in)
        st_r2 = status(root, [cl], run, path_env=str(nobin))
        checks.append(("RD6 --run: gdx2 is compared with the run's renv.lock (0.6.0 there: not counted, the row names"
                       " runR/renv.lock); with the run's renv.lock at the clone's commit it is counted",
                       st_r["not_counted"] == ["gdx2"]
                       and "for magpie4's reports: runR/renv.lock has gdx2 0.6.0, commit fffffffff, not the clone's" in out_r
                       and "with the version runR/renv.lock records" in out_r
                       and not st_r2["not_counted"] and st_r2["n"] == 3))
    return checks


DEC19 = ["sets", "  dr19 drivers", "  / agri19, forestry19,", "    urban19 /", ";", "alias(dr19, dr19b);",      # 121-126
         "parameters", " p19_a(j) a parameter (e.g., due19 to x)", " p19_b(j) another (1)", ";",                 # 127-130
         "$macro m19_fill(x) x(j) = 1;", "model m19_mod / all /;", "m19_mod.optfile = 0;", "$ontext",          # 131-134
         "parameter p19_hidden(j) commented out", "$offtext"]                                                    # 135-136
INP19 = ["$setglobal c19_sw  on", "table f19_t(j,dr19) a table", "$ondelim",                                    # 138-140
         '$include "./modules/19_dec/input/f19_t.cs3"', "$offdelim", ";", "parameter f19_on(j) on data", "/",  # (141) 144-147
         "$ondelim", '$if "%c19_sw%" == "on" $include "./modules/19_dec/input/f19_on.csv"', "$offdelim", "/;",  # 148, (149) 151-152
         "m19_fill(p19_b);", "p19_b(j) = p19_a(j);"]                                                           # 153-154


SEEN_LOCATE: list[str] = []          # every --locate output the self-test printed (for the phrase check)


def self_test_locate() -> list[tuple[str, bool]]:
    """--locate on a fixture run with the shapes of a real full.gms: a realization with code after a nested include, an
    input.gms the start scripts rewrote that holds a table whose data a .cs3 include supplies, then a declaration after
    it, a CONDITION WAS NEGATIVE marker, a file changed since the run's commit, a symbol, and a run whose commit this
    repository does not hold. Run through the command line, as the agent runs it."""
    checks: list[tuple[str, bool]] = []
    SEEN_LOCATE.clear()
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "magpie"
        env = {**fixture_env(), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "t",
               "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

        def g(*args: str) -> str:
            return subprocess.run(["git", "-C", str(root), "-c", "commit.gpgsign=false", *args], check=True,
                                  capture_output=True, text=True, env=env).stdout.strip()
        r1 = "modules/10_land/r1/"
        files = {
            "main.gms": "* main\n$include \"./modules/10_land/r1/realization.gms\"\n",
            r1 + "realization.gms": ("*' realization\n"
                                     f"$Ifi \"%phase%\" == \"declarations\" $include \"./{r1}declarations.gms\"\n"
                                     f"$Ifi \"%phase%\" == \"presolve\" $include \"./{r1}presolve.gms\"\n"
                                     f"$include \"./{r1}input.gms\"\n"
                                     f"$Ifi \"%phase%\" == \"equations\" $include \"./{r1}equations.gms\"\n"
                                     "scalar s10_after_nested / 3 /;\n"
                                     f"$Ifi \"%phase%\" == \"presolve\" $include \"./{r1}presolve.gms\"\n"
                                     f"$Ifi \"%phase%\" == \"scaling\" $include \"./{r1}scaling.gms\"\n"),
            r1 + "declarations.gms": "variables\n vm_land(j) land\n;\n",
            r1 + "presolve.gms": "VM_LAND.fx(j) = 0;\n",
            r1 + "input.gms": ("scalar s10_x / 1 /;\ntable f10_tab(j,k) tab\n$ondelim\n"
                               "$include \"./modules/10_land/input/f10_tab.cs3\"\n$offdelim\n;\n"
                               "parameter f10_after(j) after the table\n/ a 1 /;\n"),
            r1 + "equations.gms": "q10_land(j) ..\n  vm_land(j) =e= 1;\n",
            "modules/10_land/r2/presolve.gms": "* another realization, not the run's\n",
        }
        # a second module whose realization has the first one's name; a file with a nested include between its
        # parent's lines; a file empty at the commit; a core file; a realization with more files than a listing shows
        o1, mn = "modules/11_other/r1/", "modules/12_many/m1/"
        files.update({
            o1 + "realization.gms": (f"* r11 head\n$include \"./{o1}mid.gms\"\n$include \"./{o1}empty.gms\"\n"
                                     "scalar s11_tail / 1 /;\n"),
            o1 + "mid.gms": f"* mid head\n$include \"./{o1}equations.gms\"\ns11_mid = 2;\n",
            o1 + "equations.gms": "q11_x(j) ..\n  vm_land(j) =e= 2;\n",
            o1 + "empty.gms": "",
            "core/calculations.gms": "sm_x = 1;\n",
            mn + "realization.gms": "".join(f"$include \"./{mn}f{k:02d}.gms\"\n" for k in range(1, 12)),
            **{mn + f"f{k:02d}.gms": f"* file {k}\n" for k in range(1, 12)}})
        d1 = "modules/13_dup/d1/"                      # one line in two committed files
        files.update({d1 + "realization.gms": f"$include \"./{d1}a.gms\"\n$include \"./{d1}b.gms\"\n",
                      d1 + "a.gms": "s13_dup = 1;\n", d1 + "b.gms": "s13_dup = 1;\n"})
        # a realization with a declaration block, an input.gms with a block of scalars and a ten-line body (run-start
        # edits of every shape go there); a later module repeating one of its lines; a file whose including file has
        # a blank line right after its include
        s1, l1, c1 = "modules/14_sub/s1/", "modules/15_late/l1/", "modules/16_cut/c1/"
        body = ["* body head"] + [f"s14_{x} = {i};" for i, x in enumerate("abcdefghi", 1)]
        files.update({s1 + "realization.gms": "".join(f"$include \"./{s1}{f}.gms\"\n" for f in ("declarations", "input",
                                                                                                "body")) + "s14_tail = 9;\n",
                      s1 + "declarations.gms": "parameters\n p14_a(j) a parameter (1)\n p14_b(j) another (1)\n;\n",
                      s1 + "input.gms": "scalars\n s14_x  a block scalar (1) / 1 /\n s14_y  another (1) / 2 /\n;\n",
                      s1 + "body.gms": "\n".join(body) + "\n",
                      l1 + "realization.gms": "* late head\ns14_tail = 9;\ns15_late = 1;\n",
                      c1 + "realization.gms": f"$include \"./{c1}part.gms\"\n\ns16_after = 1;\n",
                      c1 + "part.gms": "s16_a = 1;\n\ns16_c = 3;\n"})
        files["main.gms"] += (f"$include \"./{o1}realization.gms\"\n$include \"./core/calculations.gms\"\n"
                              f"$include \"./{mn}realization.gms\"\n$include \"./{d1}realization.gms\"\n"
                              + "".join(f"$include \"./{x}realization.gms\"\n" for x in (s1, l1, c1)))
        # fix round 2: a file ending in a data include; one line in a declarations.gms and another file; GAMS
        # declarations of every kind; a file whose last line is also its including file's next line; two batincludes
        t1, x1, e1, k1 = "modules/17_more/m1/", "modules/18_sev/x1/", "modules/19_dec/d1/", "modules/20_ovl/o1/"
        files.update({
            t1 + "realization.gms": f"$include \"./{t1}tail.gms\"\ns17_after = 1;\n",
            t1 + "tail.gms": "* tail head\n$include \"./modules/17_more/input/f17.csv\"\n",
            x1 + "realization.gms": "".join(f"$include \"./{x1}{f}.gms\"\n" for f in ("declarations", "q", "r")) + "* r18 end\n",
            x1 + "declarations.gms": "s18_v = s18_a + 1;\n* d18 tail\n",
            x1 + "q.gms": "s18_v = s18_a + 1;\n* q18 tail\n",
            x1 + "r.gms": "* r18 body\ns18_w = 2;\n",
            e1 + "realization.gms": f"$include \"./{e1}declarations.gms\"\n$include \"./{e1}input.gms\"\n",
            e1 + "declarations.gms": "\n".join(DEC19) + "\n",
            e1 + "input.gms": "\n".join(INP19) + "\n",
            k1 + "realization.gms": f"$include \"./{k1}k.gms\"\n* sep20\ns20_after = 1;\n",
            k1 + "k.gms": "s20_k = 1;\n* sep20\n",
            "modules/21_bat/bat.gms": "* bat body\n",
            "modules/22_dat/a1/realization.gms": "$include \"./modules/22_dat/a1/dat.gms\"\n",
            "modules/22_dat/a1/dat.gms": "* dat head\n$include \"./modules/22_dat/input/f22.csv\"\ns22_after = 1;\n",
            "modules/23_two/w1/realization.gms": "$include \"./modules/23_two/w1/p.gms\"\ns23_g = 1;\n",
            "modules/23_two/w1/p.gms": "* p23 head\n$include \"./modules/23_two/w1/c.gms\"\n* p23 tail\n",
            "modules/23_two/w1/c.gms": "s23_g = 1;\n* c23 tail\n",
            "modules/24_psub/u1/realization.gms": "* p24 a\n* p24 b\n$include \"./modules/24_psub/u1/kid.gms\"\ns24_after = 1;\n",
            "modules/24_psub/u1/kid.gms": "s24_k = 1;\n"})
        files["main.gms"] += ("".join(f"$include \"./{x}realization.gms\"\n" for x in (t1, x1, e1, k1))
                              + "".join(f"$batinclude \"./modules/21_bat/bat.gms\" s21_{a}\n" for a in ("one", "two"))
                              + "".join(f"$include \"./modules/{x}/realization.gms\"\n" for x in ("22_dat/a1", "23_two/w1",
                                                                                                "24_psub/u1")))
        for f, t in files.items():
            (root / f).parent.mkdir(parents=True, exist_ok=True)
            (root / f).write_text(t, encoding="utf-8")
        subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True, capture_output=True, env=env)
        g("add", "-A")
        g("commit", "-qm", "run commit")
        rev = g("rev-parse", "HEAD")
        (root / r1 / "presolve.gms").write_text("VM_LAND.fx(j) = 1;\n", encoding="utf-8")   # edited since
        (root / x1 / "q.gms").write_text("s18_v = s18_a + 1;\n* q18 tail, edited since\n", encoding="utf-8")
        full = ["* main",                                                                          # 1
                f'*$include "./{r1}realization.gms" DONE!',                                        # 2
                "*' realization",                                                                  # 3
                f'*$Ifi "%phase%" == "declarations" $include "./{r1}declarations.gms" DONE!',      # 4
                "variables", " vm_land(j) land", ";",                                              # 5-7
                f'*$Ifi "%phase%" == "presolve" $include "./{r1}presolve.gms" CONDITION WAS NEGATIVE!',   # 8
                f'*$include "./{r1}input.gms" DONE!',                                              # 9
                "scalar s10_x / 2 /;", "table f10_tab(j,k) tab", "$ondelim",                       # 10-12
                '*$include "./modules/10_land/input/f10_tab.cs3" DONE!',                           # 13
                "j,k,v", "a,b,1",                                                                  # 14-15
                "$offdelim", ";", "parameter f10_after(j) after the table", "/ a 1 /;",           # 16-19
                f'*$Ifi "%phase%" == "equations" $include "./{r1}equations.gms" DONE!',            # 20
                "q10_land(j) ..", "  vm_land(j) =e= 1;",                                           # 21-22
                "scalar s10_after_nested / 3 /;",                                                  # 23
                f'*$Ifi "%phase%" == "presolve" $include "./{r1}presolve.gms" DONE!',              # 24
                "VM_LAND.fx(j) = 0;",                                                              # 25
                f'*$Ifi "%phase%" == "scaling" $include "./{r1}scaling.gms" CONDITION WAS NEGATIVE!']   # 26
        full += [f'*$include "./{o1}realization.gms" DONE!', "* r11 head",                                  # 27-28
                 f'*$include "./{o1}mid.gms" DONE!', "* mid head",                                          # 29-30
                 f'*$include "./{o1}equations.gms" DONE!', "q11_x(j) ..", "  vm_land(j) =e= 2;",            # 31-33
                 "s11_mid = 2;", f'*$include "./{o1}empty.gms" DONE!', "scalar s11_tail / 1 /;",            # 34-36
                 '*$include "./core/calculations.gms" DONE!', "sm_x = 1;",                                  # 37-38
                 f'*$include "./{mn}realization.gms" DONE!']                                                # 39
        for k in range(1, 12):                                                                              # 40-61
            full += [f'*$include "./{mn}f{k:02d}.gms" DONE!', f"* file {k}"]
        full += [f'*$include "./{d1}realization.gms" DONE!', f'*$include "./{d1}a.gms" DONE!', "s13_dup = 1;",   # 62-64
                 f'*$include "./{d1}b.gms" DONE!', "s13_dup = 1;"]                                          # 65-66
        full += [f'*$include "./{s1}realization.gms" DONE!', f'*$include "./{s1}declarations.gms" DONE!',      # 67-68
                 "parameters", " p14_a(j) a parameter (1)", " p14_b(j) another (1)", ";",                   # 69-72
                 f'*$include "./{s1}input.gms" DONE!', "scalars", " s14_x  a block scalar (1) / 1 /",        # 73-75
                 " s14_y  another (1) / 2 /", ";", f'*$include "./{s1}body.gms" DONE!'] + body               # 76-88
        full += ["s14_tail = 9;", f'*$include "./{l1}realization.gms" DONE!', "* late head", "s14_tail = 9;",  # 89-92
                 "s15_late = 1;", f'*$include "./{c1}realization.gms" DONE!', f'*$include "./{c1}part.gms" DONE!',  # 93-95
                 "s16_a = 1;", "", "s16_c = 3;", "", "s16_after = 1;"]                                      # 96-100
        full += [f'*$include "./{t1}realization.gms" DONE!', f'*$include "./{t1}tail.gms" DONE!', "* tail head",  # 101-103
                 '*$include "./modules/17_more/input/f17.csv" DONE!', "s17_row,1", "s17_row2,2", "s17_after = 1;"]  # 104-107
        full += [f'*$include "./{x1}realization.gms" DONE!', f'*$include "./{x1}declarations.gms" DONE!',      # 108-109
                 "s18_v = s18_a + 1;", "* d18 tail", f'*$include "./{x1}q.gms" DONE!', "s18_v = s18_a + 1;",  # 110-113
                 "* q18 tail", f'*$include "./{x1}r.gms" DONE!', "* r18 body", "s18_w = 2;", "* r18 end"]     # 114-118
        full += ([f'*$include "./{e1}realization.gms" DONE!', f'*$include "./{e1}declarations.gms" DONE!']       # 119-120
                 + DEC19 + [f'*$include "./{e1}input.gms" DONE!'] + INP19[:3]                                  # 121-140
                 + ['*$include "./modules/19_dec/input/f19_t.cs3" DONE!', "j,agri19", "urban19,1"] + INP19[4:9]  # 141-148
                 + ["*" + INP19[9] + " DONE!", "a,1"] + INP19[10:])                                            # 149-154
        full += [f'*$include "./{k1}realization.gms" DONE!', f'*$include "./{k1}k.gms" DONE!', "s20_k = 1;",     # 155-157
                 "* sep20", "* sep20", "s20_after = 1;"]                                                        # 158-160
        full += ['*$batinclude "./modules/21_bat/bat.gms" s21_one DONE!', "* bat body",                        # 161-162
                 '*$batinclude "./modules/21_bat/bat.gms" s21_two DONE!', "* bat body"]                        # 163-164
        full += ['*$include "./modules/22_dat/a1/realization.gms" DONE!', '*$include "./modules/22_dat/a1/dat.gms" DONE!',
                 "* dat head", '*$include "./modules/22_dat/input/f22.csv" DONE!', "x,1", "s22_after = 1;"]  # 165-170
        full += ['*$include "./modules/23_two/w1/realization.gms" DONE!', '*$include "./modules/23_two/w1/p.gms" DONE!',
                 "* p23 head", '*$include "./modules/23_two/w1/c.gms" DONE!', "s23_g = 1;", "* c23 tail", "* p23 tail",
                 "s23_g = 1;"]                                                                                  # 171-178
        full += ['*$include "./modules/24_psub/u1/realization.gms" DONE!', "* p24 a", "* p24 b",                 # 179-181
                 '*$include "./modules/24_psub/u1/kid.gms" DONE!', "s24_k = 1;", "s24_after = 1;"]              # 182-184
        fakebin = Path(td) / "bin"
        fakebin.mkdir()
        (fakebin / "Rscript").write_text("#!/bin/sh\nfor a in \"$@\"; do last=\"$a\"; done\n/bin/cat \"$last.txt\"\n",
                                         encoding="utf-8")
        (fakebin / "Rscript").chmod(0o755)
        runs = {}
        edited = full[:5] + [" vm_land(j) land, edited at the run's start"] + full[6:]   # declarations.gms line 2
        grown = full[:7] + [" vm_extra(j) a line appended at the run's start"] + full[7:]  # declarations.gms line 4
        # the f35 shape: input.gms (changed at the run's start) gained a block at its end, with a data include of its
        # own and a copy of a line of realization.gms; its including file's later lines move down by nine
        f35 = full[:19] + ["", "parameter f10_extra(j) appended at the run's start", "/", "$ondelim",       # 20-23
                           '*$include "./modules/10_land/input/f10_extra.csv" DONE!', "a,2", "$offdelim",  # 24-26
                           "/;", "scalar s10_after_nested / 3 /;"] + full[19:]                             # 27-28
        b0 = 78                                        # full.gms line = b0 + body.gms line, in the runs below
        runs_extra = {
            # a rewritten block-style scalar (input.gms line 2) and a parameter added inside a block (declarations.gms)
            "blk": (full[:70] + [" p14_new(j) added before the run (1)"] + full[70:74]
                    + [" s14_x  a block scalar (1) / 5 /"] + full[75:], [s1 + "input.gms", s1 + "declarations.gms"]),
            # body.gms, changed at the start: one value rewritten; two lines swapped; a line moved (same length); a
            # line copied below with an edit of the copy above it; most of the lines replaced
            "subs": (full[:b0 + 2] + ["s14_b = 20;"] + full[b0 + 3:], [s1 + "body.gms"]),
            "swap": (full[:b0 + 2] + [full[b0 + 3], full[b0 + 2]] + full[b0 + 4:], [s1 + "body.gms"]),
            "move": (full[:b0 + 2] + full[b0 + 3:b0 + 6] + ["* moved note"] + full[b0 + 6:], [s1 + "body.gms"]),
            "midcopy": (full[:b0 + 6] + ["s14_x2 = 3;", "s14_d = 4;"] + full[b0 + 6:], [s1 + "body.gms"]),
            "many": (full[:b0 + 1] + [f"s14_{x} = 1{i};" for i, x in enumerate("abcdef", 1)] + full[b0 + 7:],
                     [s1 + "body.gms"]),
            # body.gms grew at its end, its including file listed as changed too (so the new lines are not body's)
            "pgrow": (full[:b0 + 10] + ["s13_dup = 1;", "s15_late = 1;"] + full[b0 + 10:],
                      [s1 + "body.gms", s1 + "realization.gms"]),
            # the same growth with an unreadable start status; an empty file filled at the start, likewise
            "pgrow_de": (full[:b0 + 10] + ["s14_j = 10;"] + full[b0 + 10:], None),
            "filled_de": (full[:35] + ["s11_e1 = 1;", "s11_e2 = 2;"] + full[35:], None),
            # part.gms lost its last two lines; its including file's next line is blank, like the lost one
            "cut": (full[:96] + full[98:], [c1 + "part.gms"]),
            # realization.gms's line after body.gms rewritten; a later module holds its committed text
            "ptail": (full[:88] + ["s14_tail = 99;"] + full[89:], [s1 + "realization.gms"]),
            # a form feed inside a data line: line numbers are counted on newlines only
            "ff": (full[:13] + ["j,k\f,v"] + full[14:], []),
            # fix round 2. 18_sev: declarations.gms and q.gms lost their first line, r.gms gained it at its end
            "sev": (full[:109] + full[110:112] + full[113:117] + ["s18_v = s18_a + 1;"] + full[117:],
                    [x1 + f + ".gms" for f in ("declarations", "q", "r", "realization")]),
            # k.gms lost its last line, which its including file's next line repeats
            "ovl": (full[:157] + full[158:], [k1 + "k.gms"]),
            # main.gms lost its first batinclude of bat.gms (the second, with another argument, stays)
            "batlost": (full[:160] + full[162:], ["main.gms"]),
            # 11_other's realization.gms gained a line after its include of mid.gms (unchanged, found whole); the same
            # with mid.gms listed as changed too (whose line it is cannot be told)
            "ins": (full[:34] + ["s11_ins = 1;"] + full[34:], [o1 + "realization.gms"]),
            "gap": (full[:34] + ["s11_ins = 1;"] + full[34:], [o1 + "realization.gms", o1 + "mid.gms"]),
            # part.gms gained a copy of its including file's last two lines
            "absorb": (full[:98] + ["", "s16_after = 1;"] + full[98:], [c1 + "part.gms"]),
            # body.gms: a value rewritten and, further on, two lines swapped; half its lines rewritten
            "subswap": (full[:80] + ["s14_b = 20;"] + full[81:83] + [full[84], full[83]] + full[85:], [s1 + "body.gms"]),
            "half": (full[:79] + [f"s14_{x} = 10{i};" for i, x in enumerate("abcde", 1)] + full[84:], [s1 + "body.gms"]),
            # a file listed as changed at the start whose text is the commit's; the two header lines gms writes
            "listed": (full, [o1 + "equations.gms"]),
            "hdr": ([MERGED, ""] + full, [r1 + "input.gms"]),
            # end-of-line comments turned on; a declaration on a dollar-control line
            "eol": (full + ["$onEolCom"], [r1 + "input.gms"]),
            "dl": (full + ["$if set c19_sw parameter p19_dl(j) maybe;"], [r1 + "input.gms"]),
            # dat.gms, changed at the start, gained a line after its data include
            "datins": (full[:169] + ["s22_ins = 1;"] + full[169:], ["modules/22_dat/a1/dat.gms"]),
            # the ovl text with the including file listed as changed too: it may have lost its own line instead
            "ovl2": (full[:157] + full[158:], [k1 + "k.gms", k1 + "realization.gms"]),
            # an alias whose first name is declared nowhere; an assignment right after a declaration's ;
            "al": (full + ["alias(dr19c, dr19d);", "scalar s19_one / 1 /;", "s19_two = s19_one;"], [r1 + "input.gms"]),
            # p.gms differs at its first line though the start status lists it unchanged: its including file's next
            # line is then found in c.gms, which all_done compares from its own marker: two places for one line
            "two": (full[:172] + ["* p23 head changed"] + full[173:], [r1 + "input.gms"]),
            # q.gms gained a line at its end (a 'past' label naming a file this checkout changed since)
            "qpast": (full[:114] + ["s18_q = 5;"] + full[114:], [x1 + "q.gms"]),
            # body.gms line 3 rewritten to a line of two other files
            "subs2": (full[:80] + ["s13_dup = 1;"] + full[81:], [s1 + "body.gms"]),
            # 24_psub: its realization differs in place (the status lists only kid.gms), kid.gms gained a line; then
            # the realization's second line rewritten and a line inserted before kid.gms's include
            "psub": (full[:179] + ["* p24 a changed"] + full[180:183] + ["s24_grown = 1;"] + full[183:],
                     ["modules/24_psub/u1/kid.gms"]),
            "psub2": (full[:180] + ["* p24 b changed", "s24_ins = 1;"] + full[181:], ["modules/24_psub/u1/realization.gms"]),
            # 24_psub's realization differs before kid.gms's include (its comparison stops there) and kid.gms grew
            "orph": (full[:179] + ["* p24 a x", "* p24 b x"] + full[181:183] + ["s24_more = 1;"] + full[183:],
                     ["modules/24_psub/u1/realization.gms", "modules/24_psub/u1/kid.gms"]),
            # a ';' planted inside 14_sub's parameters block: the entry after it is outside any declaration statement
            "brk": (full[:70] + [";"] + full[70:], [s1 + "declarations.gms"]),
            # a '/' planted after 14_sub's scalars keyword: its entries become items of that list
            "brk2": (full[:74] + ["/"] + full[74:], [s1 + "input.gms"]),
            # the same ';' before an entry whose text holds an '=' (an assignment's '=' follows its name, never text)
            "brk3": (full[:69] + [";", " p14_eq(j) a switch (1=on 0=off)"] + full[69:], [s1 + "declarations.gms"]),
            # f17.csv's data begin with its including files' next line
            "dtwice": (full[:104] + ["s17_after = 1;"] + full[104:], [r1 + "input.gms"]),
            # fix round 3: the swap run with body.gms's including file listed as changed too
            "swapc": (full[:b0 + 2] + [full[b0 + 3], full[b0 + 2]] + full[b0 + 4:], [s1 + "body.gms", s1 + "realization.gms"]),
        }
        en = (f"status\tOn branch main\nstatus\tChanges not staged for commit:\nstatus\t\tmodified:   {r1}input.gms\n")
        de = (f"status\tAuf Branch main\nstatus\t\u00c4nderungen, die nicht zum Commit vorgemerkt sind:\n"
              f"status\t\tge\u00e4ndert:       {r1}input.gms\n")
        for name, r, text, st in (("held", rev, full, en), ("gone", "e" * 40, full, en), ("edited", rev, edited, en),
                                  ("german", rev, full, de), ("grown", rev, grown, en), ("f35", rev, f35, en)):
            run = root / "output" / name
            run.mkdir(parents=True)
            (run / "full.gms").write_text("\n".join(text) + "\n", encoding="utf-8")
            (run / "config.yml").write_text("model: main.gms\ntitle: x\n", encoding="utf-8")
            (run / "runstatistics.rda").write_bytes(b"")
            (run / "runstatistics.rda.txt").write_text(f"revision\t{r}\n{st}", encoding="utf-8")
            runs[name] = run
        for name, (text, changed) in runs_extra.items():
            st = (de if changed is None else "status\tOn branch main\nstatus\tChanges not staged for commit:\n"
                  + "".join(f"status\t\tmodified:   {c}\n" for c in changed))
            run = root / "output" / name
            run.mkdir(parents=True)
            (run / "full.gms").write_text("\n".join(text) + "\n", encoding="utf-8")
            (run / "config.yml").write_text("model: main.gms\ntitle: x\n", encoding="utf-8")
            (run / "runstatistics.rda").write_bytes(b"")
            (run / "runstatistics.rda.txt").write_text(f"revision\t{rev}\n{st}", encoding="utf-8")
            runs[name] = run
        cli = [sys.executable, str(HERE), "--magpie-root", str(root)]
        envp = {**env, "PATH": f"{fakebin}{os.pathsep}{env.get('PATH', '')}"}

        def loc(run: Path, *names: str) -> subprocess.CompletedProcess:
            r = subprocess.run(cli + ["--locate", str(run), *names], capture_output=True, text=True, env=envp)
            SEEN_LOCATE.append(r.stdout)
            return r
        h = loc(runs["held"], r1 + "equations.gms", r1 + "presolve.gms", r1 + "input.gms", r1 + "realization.gms",
                "vm_land", r1 + "scaling.gms", "f10_after", "s10_after_nested")
        out = h.stdout
        lines = out.splitlines()
        line_of = lambda key: next((x for x in lines if x.lstrip().startswith(key)), "")   # noqa: E731
        eq, pre, inp = (line_of(r1 + f) for f in ("equations.gms", "presolve.gms", "input.gms"))
        rea, sym, sca = line_of(r1 + "realization.gms"), line_of("vm_land"), line_of(r1 + "scaling.gms")
        after, nest = line_of("f10_after"), line_of("s10_after_nested")
        checks.append(("L1 --locate: a leaf file's lines in the run's full.gms end where the file at the run's commit ends"
                       " (the including file's next line is not counted), and a file unchanged since the run's commit"
                       " may be cited by its own name, with the line offset",
                       h.returncode == 0 and "full.gms:21-22;" in eq and "unchanged since the run's commit" in eq
                       and "file line = full.gms line - 20" in eq))
        checks.append(("L2 --locate: a file only behind CONDITION WAS NEGATIVE markers is reported as not included; one"
                       " also included elsewhere is located there (its untaken includes, one per other phase, unsaid); a"
                       " file edited since the run's commit is cited in full.gms, the module file named beside it",
                       "full.gms:26 not included" in sca and "full.gms:25" in pre and "not included" not in pre
                       and "changed since the run's commit" in pre and "name beside: yes; cite alone: no" in pre))
        checks.append(("L3 --locate: an input.gms holding a table whose data a .cs3 include supplies: its lines before and"
                       " after the data (full.gms:10-13, 16-19), cited in full.gms (the start scripts rewrite it), named"
                       " beside the line, its own content never offered for citation",
                       "full.gms:10-13, 16-19;" in inp and "a file the start scripts rewrite: cite full.gms" in inp and "unchanged since" not in inp
                       and "the run's text differs from the file at the run's commit at full.gms:10 (between lines found in"
                           " place)" in inp))
        checks.append(("L4 --locate: a file with nested includes and code after one: every segment of its own lines,"
                       " the line after the nested file included",
                       "full.gms:3-4, 8-9, 20, 23-24, 26;" in rea and "nested" in rea))
        checks.append(("L5 --locate: a symbol: its declaration and every line it occurs on, case-insensitive whole word,"
                       " each with the file whose lines hold it",
                       "declared full.gms:6" in sym and "22 (modules/10_land/r1/equations.gms:2)" in sym
                       and "25 (modules/10_land/r1/presolve.gms:1)" in sym and "21" not in sym.replace("full.gms:6", "")))
        checks.append(("L15 --locate: a symbol line's file label names the module folder, so two modules' realizations of"
                       " one name (r1/equations.gms) are told apart",
                       "22 (modules/10_land/r1/equations.gms:2)" in sym and "33 (modules/11_other/r1/equations.gms:2)" in sym))
        checks.append(("L5b --locate: a declaration after a data include in input.gms is found and labelled input.gms,"
                       " not the data file; code after a nested include is labelled with the including file",
                       "declared full.gms:18" in after and "(modules/10_land/r1/input.gms:7)" in after and "f10_tab.cs3" not in after
                       and "23 (modules/10_land/r1/realization.gms:6)" in nest))
        sx, dup = (next((x for x in loc(runs["held"], k).stdout.splitlines() if x.lstrip().startswith(k)), "")
                   for k in ("s10_x", "s13_dup"))
        checks.append(("L27 --locate: a symbol line whose text is in two committed files, both included above it,"
                       " is labelled with the file whose comparison found it in place, with its line (two files, no"
                       " established place: L35)",
                       "64 (modules/13_dup/d1/a.gms:1)" in dup and "66 (modules/13_dup/d1/b.gms:1)" in dup))
        checks.append(("L28 --locate: a line of input.gms whose value the start scripts rewrote, between lines of the file"
                       " found in place, is labelled with that file and its committed line, saying the text differs",
                       "10 (modules/10_land/r1/input.gms:1, its text differs from the committed line)" in sx))
        fo = loc(runs["f35"], "f10_extra", "s10_after_nested", r1 + "realization.gms", r1 + "input.gms").stdout.splitlines()
        f_ex, f_nest, f_rea, f_inp = (next((x for x in fo if x.lstrip().startswith(k)), "") for k in
                                      ("f10_extra", "s10_after_nested", r1 + "realization.gms", r1 + "input.gms"))
        checks.append(("L25 --locate, the f35 shape (input.gms changed at the run's start gained a block with a data"
                       " include at its end): a symbol declared in that block is 'not in the committed code', with the"
                       " files changed at the start that are included above it (input.gms first), never labelled with"
                       " the including realization.gms; that file keeps its verdict and its later lines, moved down",
                       "21 (not in the committed code)" in f_ex and "realization.gms" not in f_ex
                       and "nearest first: modules/10_land/r1/input.gms" in f_ex
                       and "full.gms:3-4, 8-9, 29, 32-33, 35;" in f_rea and "; confirmed" in f_rea
                       and "full.gms:10-13, 16-19;" in f_inp
                       and "full.gms lines 20 to 28 (between its last line found" in f_inp
                       and "a file the start scripts rewrite: cite full.gms" in f_inp))
        checks.append(("L26 --locate, the f35 shape: a line of the added block whose text is a line of another included"
                       " file (realization.gms) is never labelled firmly with that file: it says 'only in' and 'not"
                       " confirmed here'; the file's own line keeps its label",
                       "28 (only in modules/10_land/r1/realization.gms:6, not confirmed here)" in f_nest
                       and "32 (modules/10_land/r1/realization.gms:6)" in f_nest))
        typical = loc(runs["held"], r1 + "equations.gms", "vm_land").stdout
        checks.append(("L6 --locate: the output ends with one line stating the citation rule, and a typical call (a"
                       " file and a symbol) stays under 1,250 characters (the rule line itself is about 610)",
                       bool(lines) and lines[-1].startswith("rule: cite `full.gms:N`") and len(typical) < 1250
                       and sum("rule:" in x for x in lines) == 1))
        gone = next((x for x in loc(runs["gone"], r1 + "equations.gms").stdout.splitlines() if "equations.gms" in x), "")
        checks.append(("L7 --locate: a run whose commit this repository does not hold: where each inclusion starts and"
                       " no range (its end is not known: no range runs past the file), nothing confirmed, the module file"
                       " not offered",
                       "starts at full.gms:21" in gone and "21-" not in gone and "end is not known" in gone
                       and "not held here" in gone and "name beside: no; cite alone: no" in gone and "unchanged since" not in gone))
        HEDGE = "(file not confirmed (committed text unknown))"
        gs = loc(runs["gone"], "f10_after", "s10_after_nested", "vm_land").stdout.splitlines()
        g_after, g_nest, g_vm = (next((x for x in gs if x.lstrip().startswith(k)), "") for k in ("f10_after",
                                                                                                "s10_after_nested", "vm_land"))
        checks.append(("L16 --locate, the run's commit not held: a symbol after a data include (f10_after) or after a"
                       " nested include (s10_after_nested) is never labelled with a file (no committed text tells where"
                       " a file whose text is unknown ends): the label says the file is not confirmed; the declaration is"
                       " read from the run's own text all the same (a typed line, and an entry of a variables block)",
                       f"18 {HEDGE}" in g_after and "f10_tab.cs3" not in g_after and "declared full.gms:18;" in g_after
                       and "vm_land: declared full.gms:6;" in g_vm
                       and f"23 {HEDGE}" in g_nest and "realization.gms" not in g_nest))
        nor = Path(td) / "noR"                         # git and nothing else on PATH: runstatistics.rda unreadable
        nor.mkdir()
        (nor / "git").write_text(f"#!/bin/sh\nexec {shutil.which('git')} \"$@\"\n", encoding="utf-8")
        (nor / "git").chmod(0o755)
        nr = subprocess.run(cli + ["--locate", str(runs["held"]), "s11_tail", "vm_land"], capture_output=True,
                            text=True, env={**env, "PATH": str(nor)}).stdout.splitlines()
        SEEN_LOCATE.append("\n".join(nr))
        n_tail, n_vm = (next((x for x in nr if x.lstrip().startswith(k)), "") for k in ("s11_tail", "vm_land"))
        checks.append(("L17 --locate without R (the run's commit unknown): symbol lines carry no file label, each says"
                       " the file is not confirmed",
                       bool(nr) and "commit is unknown" in nr[0] and f"36 {HEDGE}" in n_tail
                       and "equations.gms" not in n_vm and HEDGE in n_vm))
        names = loc(runs["held"], "../" + r1 + "equations.gms", "10_land/r1/equations.gms", "./" + r1 + "equations.gms",
                    "modules/10_land/r2/presolve.gms", "modules/10_land/r1/nofile.gms").stdout.splitlines()
        checks.append(("L12 --locate: a path as the hub reads it (../modules/...), without modules/ or with ./ is the model"
                       " root's file; a file of the checkout the run did not include is 'not included by this run', and a"
                       " name that is no file 'no such file', each said apart",
                       len([x for x in names if x.startswith("  modules/10_land/r1/equations.gms: full.gms:21-22;")]) == 3
                       and any("modules/10_land/r2/presolve.gms: not included by this run" in x for x in names)
                       and any("modules/10_land/r1/nofile.gms: no such file" in x for x in names)))
        checks.append(("L13 --locate: one verdict vocabulary: each file line ends with 'name beside' and 'cite alone',"
                       " yes or no, and the rule line names exactly those words (an input.gms is named beside its lines,"
                       " never cited alone; an unchanged file both; a changed one named beside only)",
                       "name beside: yes; cite alone: yes" in eq and "name beside: yes; cite alone: no" in inp
                       and "name beside: yes; cite alone: yes" in rea
                       and "`name beside: yes`" in lines[-1] and "`cite alone: yes`" in lines[-1]
                       and "confirmed" not in lines[-1]))
        mod = loc(runs["held"], "10_land").stdout.splitlines()
        checks.append(("L14 --locate: a module lists its containers (realization.gms) with their own lines and verdict, and"
                       " its included files",
                       any(x.startswith("  modules/10_land/r1/realization.gms: container") and "full.gms:3-4" in x
                           and "cite alone: yes" in x for x in mod)
                       and any(x.startswith("  modules/10_land/r1/equations.gms: full.gms:21-22") for x in mod)))
        ed = next((x for x in loc(runs["edited"], r1 + "declarations.gms").stdout.splitlines() if "declarations" in x), "")
        checks.append(("L9 --locate: a file whose text in full.gms differs from the file at the run's commit is not"
                       " confirmed, with the first differing line and its whole range (not a range cut at that line)",
                       "full.gms:5-7;" in ed and "not confirmed" in ed and "from full.gms:6" in ed
                       and "unchanged since" not in ed))
        cm = {k: loc(runs["held"], k).stdout.splitlines() for k in ("core", "core/", "modules/", "r1")}
        checks.append(("L20 --locate: `core` and `core/` list the core files the run included, `modules/` asks for a module"
                       " or a file (neither is searched as a word), and a bare realization name says how to name it",
                       all(any(x.startswith("  core/calculations.gms: full.gms:38;") for x in cm[k]) for k in ("core", "core/"))
                       and any("name a module" in x for x in cm["modules/"]) and not any("line(s)" in x for x in cm["modules/"])
                       and any("10_land/r1" in x and "11_other/r1" in x for x in cm["r1"])))
        gr = loc(runs["grown"], r1 + "declarations.gms", r1 + "realization.gms").stdout.splitlines()
        g_dec, g_rea = (next((x for x in gr if x.startswith(f"  {r1}{f}")), "") for f in ("declarations", "realization"))
        checks.append(("L21 --locate: a nested file whose run text gained a line at its end (declarations.gms): that file"
                       " is not confirmed, with the extra line in its range, and its unchanged parent stays confirmed",
                       "full.gms:5-8;" in g_dec and "not confirmed" in g_dec and "from full.gms:8" in g_dec
                       and g_dec.endswith("name beside: no; cite alone: no")
                       and "full.gms:3-4, 9-10, 21, 24-25, 27;" in g_rea and "; confirmed" in g_rea and "differs" not in g_rea))
        (root / o1 / "equations.gms").unlink()        # deleted in the checkout since the run's commit
        try:
            dl = next((x for x in loc(runs["held"], o1 + "equations.gms").stdout.splitlines() if "equations" in x), "")
            dvm = next((x for x in loc(runs["held"], "vm_land").stdout.splitlines() if x.startswith("  vm_land")), "")
        finally:
            (root / o1 / "equations.gms").write_text(files[o1 + "equations.gms"], encoding="utf-8")
        checks.append(("L22 --locate: a file deleted from the checkout since the run's commit is said to be so, not"
                       " 'changed since', and never offered for citation alone",
                       "full.gms:32-33;" in dl and "deleted since the run's commit" in dl and "changed since" not in dl
                       and "cite alone: no" in dl and "33 (modules/11_other/r1/equations.gms:2)" in dvm
                       and "this checkout changed modules/10_land/r1/presolve.gms, modules/11_other/r1/equations.gms (deleted) since" in dvm))
        many = loc(runs["held"], "12_many/m1").stdout.splitlines()
        checks.append(("L23 --locate: a listing longer than ten files names the files it leaves out",
                       any("2 more included file(s)" in x and "f10.gms" in x and "f11.gms" in x for x in many)))
        em = next((x for x in loc(runs["held"], o1 + "empty.gms").stdout.splitlines() if "empty.gms" in x), "")
        checks.append(("L24 --locate: a file empty at the run's commit is included (at its marker), with no lines of its"
                       " own, not 'not included by this run'",
                       "included at full.gms:35" in em and "not included" not in em and "no lines of its own" in em))
        ge = next((x for x in loc(runs["german"], r1 + "equations.gms").stdout.splitlines() if "equations" in x), "")
        checks.append(("L10 --locate: when the run's start status cannot be read (git status in another language), a"
                       " file is never offered for citation by its own name: the line says the status could not be read",
                       "full.gms:21-22" in ge and "start status could not be read" in ge and "cite it or" not in ge))
        checks.extend(self_test_locate_edits(loc, runs, files, full, root, r1, o1, s1, l1, c1))
        checks.extend(self_test_locate_r2(loc, runs, root, cli, envp))
        checks.extend(self_test_locate_r3(Path(td), env, envp, loc, runs))
        checks.extend(self_test_locate_r4(Path(td), env, envp, loc, runs))
        # a partial (blob:none) clone at a later commit, its origin moved away: the run's equations.gms (another
        # blob than HEAD's) cannot be read offline, and that is not a difference
        (root / r1 / "equations.gms").write_text("q10_land(j) ..\n  vm_land(j) =e= 2;\n", encoding="utf-8")
        (root / o1 / "mid.gms").write_text(files[o1 + "mid.gms"] + "* later\n", encoding="utf-8")
        g("add", r1 + "equations.gms", o1 + "mid.gms")
        g("commit", "-qm", "later")
        g("config", "uploadpack.allowFilter", "true")
        part = Path(td) / "part"
        subprocess.run(["git", "clone", "-q", "--filter=blob:none", root.as_uri(), str(part)], check=True,
                       capture_output=True, env=env)
        prun = part / "output" / "held"
        shutil.copytree(runs["held"], prun)
        root.rename(Path(td) / "away")
        try:
            po = subprocess.run([sys.executable, str(HERE), "--magpie-root", str(part), "--locate", str(prun),
                                 r1 + "equations.gms", r1 + "realization.gms", o1 + "realization.gms", "s11_mid",
                                 "s11_tail"], capture_output=True, text=True, env=envp).stdout
        finally:
            (Path(td) / "away").rename(root)
        SEEN_LOCATE.append(po)
        p_mid = next((x for x in po.splitlines() if x.lstrip().startswith("s11_mid")), "")
        checks.append(("L18 --locate in a partial clone offline: a symbol on a line of a file git cannot read (mid.gms)"
                       " carries no file label, only that the file is not confirmed",
                       f"34 {HEDGE}" in p_mid and "mid.gms" not in p_mid and "realization.gms" not in p_mid))
        p_r11 = next((x for x in po.splitlines() if x.startswith(f"  {o1}realization.gms")), "")
        p_tail = next((x for x in po.splitlines() if x.lstrip().startswith("s11_tail")), "")
        checks.append(("L19 --locate in a partial clone offline: a readable file whose include (mid.gms, with a nested"
                       " include of its own) git cannot read keeps its own verdict and range (its second segment"
                       " starts after the unread file's last line), says it could not read that file, and is never"
                       " 'not confirmed ... differs'; its line after the unread file keeps its label",
                       "full.gms:28-29, 35-36;" in p_r11 and "; confirmed" in p_r11 and "differs" not in p_r11
                       and f"could not read {o1}mid.gms" in p_r11 and "unchanged since the run's commit" in p_r11
                       and "36 (modules/11_other/r1/realization.gms:4)" in p_tail))
        peq = next((x for x in po.splitlines() if "equations.gms" in x), "")
        prea = next((x for x in po.splitlines() if "realization.gms" in x), "")
        checks.append(("L11 --locate in a partial clone offline: a committed file git cannot read is reported as"
                       " 'could not read the committed file (partial clone, offline)', never as a difference, with its"
                       " start only; a file whose blob is there is located as usual",
                       "could not read the committed file (partial clone, offline)" in peq and "starts at full.gms:21" in peq
                       and "does not hold" not in peq and "differs" not in peq and "21-" not in peq
                       and "full.gms:3-4, 8-9, 20, 23-24, 26;" in prea))
        bad = subprocess.run(cli + ["--locate", str(root / "output" / "nope"), "x"], capture_output=True, text=True,
                             env=envp)
        checks.append(("L8 --locate: a folder that is not a run folder exits 2", bad.returncode == 2))
    return checks


def self_test_locate_edits(loc, runs, files, full, root, r1, o1, s1, l1, c1) -> list[tuple[str, bool]]:
    """--locate on run-start edits of every shape in the fixture's 14_sub body (lines 79-88 of the held run): each check
    fails on the version before it (or kills a mutant of the rule it names)."""
    checks: list[tuple[str, bool]] = []

    def line(run: str, key: str, *names: str) -> str:
        o = loc(runs[run], *(names or (key,))).stdout.splitlines()
        return next((x for x in o if x.lstrip().startswith(key)), "")
    held = loc(runs["held"], *sorted(p for p in files if p.endswith(".gms") and "/r2/" not in p)).stdout.splitlines()
    rea = next((x for x in held if x.startswith(f"  {r1}realization.gms")), "")
    seen = bad = 0
    for x in held:                                     # every offset printed maps each own line to its committed line
        m = re.match(r"^  (\S+): (?:container, its own lines )?full\.gms:([0-9, -]+);.*file line = full\.gms line - (\d+)\)", x)
        if not m:
            continue
        c, k = files[m.group(1)].split("\n")[:-1], int(m.group(3))
        for seg in m.group(2).split(", "):
            a, _, b = seg.partition("-")
            for n in range(int(a), int(b or a) + 1):
                seen += 1
                src = MARK_END.sub("", full[n - 1][1:]) if full[n - 1].startswith("*$") else full[n - 1]   # a marker:
                bad += not (0 < n - k <= len(c) and c[n - k - 1] == src)                                # its include line
    checks.append(("L29 --locate: a file included once whose own lines are in several segments (nested includes) prints no"
                   " offset; every offset printed maps each of its file's own lines to the committed line with that text",
                   "file line =" not in rea and "nested" in rea and seen >= 20 and bad == 0
                   and not any("file line =" in x and "nested" in x for x in held)))
    bx, by, bn = (line("blk", k, "s14_x", "s14_y", "p14_new") for k in ("s14_x", "s14_y", "p14_new"))
    checks.append(("L30 --locate: a declaration on a line whose value the start scripts rewrote, inside a scalars block"
                   " (no type keyword on the line), and a parameter added inside a parameters block before the run, are"
                   " each found as the declaration, through the file their label names",
                   "s14_x: declared full.gms:76;" in bx and "(modules/14_sub/s1/input.gms:2, its text differs" in bx
                   and "s14_y: declared full.gms:77;" in by
                   and "p14_new: declared full.gms:71;" in bn and "(modules/14_sub/s1/declarations.gms, not in its committed text)" in bn))
    sb, sbf = line("subs", "s14_b"), line("subs", s1 + "body.gms")
    checks.append(("L31 --locate: a file other than main.gms or an input.gms whose run text differs in place (one value"
                   " between lines found) is not confirmed, never cited alone, and its line says the text differs",
                   "81 (modules/14_sub/s1/body.gms:3, its text differs from the committed line)" in sb
                   and "full.gms:79-88; not confirmed; the run's text differs from the file at the run's commit at"
                       " full.gms:81 (between lines found in place); name beside: no; cite alone: no" in sbf))
    wc, wf, mc = line("swap", "s14_c"), line("swap", s1 + "body.gms"), line("move", "s14_c")
    checks.append(("L32 --locate: two lines swapped, or a line moved (the file's length unchanged), are not rewritten"
                   " values: the comparison stops there, and the moved lines get the file, the committed line their text"
                   " is, and 'not confirmed here', never 'its text differs' at a wrong line",
                   "81 (modules/14_sub/s1/body.gms, text of its committed line 4, not confirmed here)" in wc
                   and "its text differs" not in wc + mc
                   and "not confirmed (the run's text differs from the file at the run's commit from full.gms:81)" in wf
                   and "81 (modules/14_sub/s1/body.gms, text of its committed line 4, not confirmed here)" in mc))
    md = line("midcopy", "s14_d")
    checks.append(("L33 --locate: past a stopped comparison, a copied line whose text is at one committed line of the file"
                   " is never labelled with that file line firmly: its own label says 'not confirmed here'",
                   "83 (modules/14_sub/s1/body.gms:5), 86 (modules/14_sub/s1/body.gms, text of its committed line 5, not confirmed here)"
                   in md))
    ma = line("many", "s14_a")
    checks.append(("L34 --locate: when more than half of a stretch's lines differ, they are not taken as rewritten values"
                   " (nothing says 'its text differs'); the file's lines from there are not established",
                   "80 (modules/14_sub/s1/body.gms, not in its committed text)" in ma and "its text differs" not in ma))
    pd, pl, pb = (line("pgrow", k, "s13_dup", "s15_late", s1 + "body.gms") for k in ("s13_dup", "s15_late", s1 + "body.gms"))
    checks.append(("L35 --locate: lines after a file's last line found, its including file changed at the run's start, are"
                   " not the file's (no 'past' label): a line in two committed files lists both, no pick; a line whose"
                   " text only a file included below it holds is not in the committed code, with the files changed at"
                   " the start included above it nearest first; the file is never 'confirmed' while those lines exist",
                   "89 (in 2 committed files: modules/13_dup/d1/a.gms:1, modules/13_dup/d1/b.gms:1)" in pd
                   and "90 (not in the committed code)" in pl
                   and "nearest first: modules/14_sub/s1/body.gms, modules/14_sub/s1/realization.gms)" in pl
                   and "full.gms:79-88; not confirmed (where it ends is not established)" in pb
                   and "; full.gms lines 89 to 90 (between its last line found" in pb and "cite alone: no" in pb))
    gd, fe = line("pgrow_de", s1 + "body.gms"), line("filled_de", o1 + "empty.gms")
    checks.append(("L36 --locate, the start status unreadable: a file that grew at its end is not 'confirmed' and its"
                   " range is said to be incomplete; a file empty at the commit and filled at the start is never 'no"
                   " lines of its own'",
                   "full.gms:79-88; not confirmed" in gd and "; confirmed" not in gd
                   and "full.gms line 89 (between its last line found" in gd and "start status could not be read" in gd
                   and "no lines of its own" not in fe and "full.gms lines 36 to 37 (between its last line found" in fe
                   and "cite alone: no" in fe))
    cp, cr = line("cut", c1 + "part.gms"), line("cut", c1 + "realization.gms")
    checks.append(("L37 --locate: a file that lost its last lines, followed by its including file's blank line: the file's"
                   " lines stop at its last line whose text is at one line of the file (the blank is its including"
                   " file's, which resumes there and stays confirmed)",
                   cp.startswith(f"  {c1}part.gms: full.gms:96;") and "full.gms:95, 97-98;" in cr and "; confirmed" in cr))
    pt, ptr = line("ptail", "s14_tail"), line("ptail", s1 + "realization.gms")
    checks.append(("L38 --locate: an including file whose next lines are not found before a marker of a file outside it"
                   " (a later module) claims nothing past that marker, and that module's line keeps its own label",
                   "92 (modules/15_late/l1/realization.gms:2)" in pt and "92" not in ptr.split(";")[0]
                   and "not confirmed" in ptr))
    ff = line("ff", "f10_after")
    checks.append(("L39 --locate: a form feed inside a line does not shift the line numbers (lines are counted on"
                   " newlines, as grep -n counts them)", "declared full.gms:18;" in ff and "18 (modules/10_land/r1/input.gms:7)" in ff))
    dt = line("held", "modules/10_land/input/f10_tab.cs3")
    dt2 = line("held", "modules/10_land/input/f10_tab.cs3", "10_land/input/f10_tab.cs3")
    fx = line("held", "vm_land.fx")
    checks.append(("L40 --locate: a data file the run included is listed at its include marker, its end said not to be"
                   " established, never 'no included file'; a symbol with an attribute (vm_land.fx) is still a symbol",
                   "included at full.gms:13 (its include marker); data file: its end is not established; name beside: no;"
                   " cite alone: no" in dt and "no included file" not in dt + dt2 and "full.gms:13" in dt2
                   and "vm_land.fx: no declaration line found (an attribute of vm_land, which is declared at full.gms:6); 1 line(s): 25"
                       " (modules/10_land/r1/presolve.gms:1)" in fx))
    vm, st = line("held", "vm_land"), line("held", "s11_tail")
    checks.append(("L41 --locate: a symbol whose labels name a file changed in this checkout since the run's commit says"
                   " that their file lines are the run's commit's, naming that file; one whose files are unchanged does not",
                   "25 (modules/10_land/r1/presolve.gms:1)" in vm and "the file lines in its labels are at the run's commit, and"
                   " this checkout changed modules/10_land/r1/presolve.gms since" in vm and "run's commit, and" not in st))
    return checks


def self_test_locate_r2(loc, runs, root, cli, envp) -> list[tuple[str, bool]]:
    """--locate, fix round 2: declarations read from the run's text, include markers among a symbol's lines, bare file
    names and names that are no symbol, --all, where an including file resumes after a file it includes, and controls
    for rules no earlier check guarded (each fails on e4052c6, or kills a mutant of the rule it names)."""
    checks: list[tuple[str, bool]] = []

    def lines(run: str, *names: str, extra: tuple = ()) -> dict[str, str]:
        r = subprocess.run(cli + ["--locate", str(runs[run]), *names, *extra], capture_output=True, text=True, env=envp)
        SEEN_LOCATE.append(r.stdout)
        o = r.stdout.splitlines()
        return {k: next((x for x in o if x.startswith(f"  {k}")), "") for k in names} | {"": "\n".join(o)}
    e1, t1, x1, k1, o1 = ("modules/19_dec/d1/", "modules/17_more/m1/", "modules/18_sev/x1/", "modules/20_ovl/o1/",
                          "modules/11_other/r1/")
    d = lines("held", "dr19", "dr19b", "forestry19", "urban19", "due19", "p19_a", "p19_b", "m19_fill", "m19_mod",
              "p19_hidden", "f19_t", "c19_sw")
    checks.append(("L42 --locate: a declaration is read from the run's own text: a set (not its alias line, not a table's"
                   " domain), an alias's second name, a parameter in a block (not its assignment), a macro (not its"
                   " call), a model (not its attribute), a table's name (not its data rows); a set element, a name in"
                   " an $ontext block and a $setglobal switch are no declaration, each said; a name after a comma in a"
                   " declaration's text is declared there (GAMS reads it as a new name), said so",
                   "dr19: declared full.gms:122;" in d["dr19"] and "dr19b: declared full.gms:126;" in d["dr19b"]
                   and "forestry19: no declaration line found (full.gms:123 lists it: an element of set dr19, not a"
                       " declaration);" in d["forestry19"]
                   and "urban19: no declaration line found (full.gms:124 lists it: an element of set dr19" in d["urban19"]
                   and "due19: declared full.gms:128 (after a comma in a declaration's text, which GAMS reads as a new"
                       " name);" in d["due19"]
                   and "p19_a: declared full.gms:128;" in d["p19_a"] and "p19_b: declared full.gms:129;" in d["p19_b"]
                   and "m19_fill: declared full.gms:131;" in d["m19_fill"] and "m19_mod: declared full.gms:132;" in d["m19_mod"]
                   and "p19_hidden: no declaration line found;" in d["p19_hidden"]
                   and "f19_t: declared full.gms:139;" in d["f19_t"]
                   and "c19_sw: no declaration line found (a $setglobal switch, not a declaration: set at full.gms:138);"
                       in d["c19_sw"]))
    checks.append(("L43 --locate: a symbol on an include marker (a switch in its condition) lists that line with the"
                   " including file's line, and says which of its lines are include markers",
                   "2 line(s): 138 (modules/19_dec/d1/input.gms:1), 149 (modules/19_dec/d1/input.gms:10); on include markers (the"
                   " include lines of the files that include them): full.gms:149" in d["c19_sw"]))
    r = lines("held", "f19_on.csv", "realization.gms", "*", "vm_land(", "modules/10_land/input/nofile.cs3", "vm_land.fx")
    blank = lines("held", "", "/", "../")[""]
    checks.append(("L44 --locate: the bare name of an included data file is that file; a bare name several included files"
                   " share asks for a path; a data path the run did not include is no such file; an empty name, '*' or"
                   " 'vm_land(' is no symbol: nothing declared, nothing said absent",
                   "  modules/19_dec/input/f19_on.csv: included at full.gms:149 (its include marker); data file: its end"
                   " is not established; name beside: no; cite alone: no" in r[""]
                   and "realization.gms: 14 files the run includes have this name; name one by its path:" in r["realization.gms"]
                   and "no such file" in r["modules/10_land/input/nofile.cs3"]
                   and "not a symbol name" in r["*"] and "not a symbol name" in r["vm_land("]
                   and "vm_land.fx: no declaration line found (an attribute of vm_land, which is declared at full.gms:6);" in r["vm_land.fx"]
                   and blank.count("no name: give") == 3 and "declared" not in blank + r["*"] + r["vm_land("]
                   and "not found" not in blank + r["*"] + r["vm_land("]))
    mn = "modules/12_many/m1/realization.gms"
    a0, a1 = lines("held", mn, "j"), lines("held", mn, "j", extra=("--all",))
    checks.append(("L45 --locate: a range longer than six segments and a symbol on more than twelve lines say 'and N"
                   " more' and how to see them; with --all every segment and line is printed",
                   "full.gms:40, 42, 44, 46, 48, 50, and 5 more segment(s);" in a0[mn] and ", and " in a0["j"]
                   and "\nmore: --all prints" in a0[""]
                   and "full.gms:40, 42, 44, 46, 48, 50, 52, 54, 56, 58, 60;" in a1[mn] and "154" in a1["j"]
                   and " more" not in a1["j"] and "more: --all" not in a1[""]))
    i = lines("ins", o1 + "realization.gms", o1 + "mid.gms", "s11_ins")
    checks.append(("L46 --locate: lines after a file that was unchanged at the run's start and found whole, before its"
                   " including file's next line, are the including file's: it is not confirmed (they are not its"
                   " committed text), the included file stays confirmed and may be cited alone",
                   "full.gms:28-29, 35-37; not confirmed; the run's text differs from the file at the run's commit at"
                   " full.gms:35 (lines it gained after a file it includes); name beside: no; cite alone: no"
                   in i[o1 + "realization.gms"]
                   and "full.gms:30-31, 34; confirmed (nested includes: its own lines only); unchanged since the run's"
                       " commit; name beside: yes; cite alone: yes" in i[o1 + "mid.gms"]
                   and "35 (modules/11_other/r1/realization.gms, not in its committed text)" in i["s11_ins"]))
    g = lines("gap", o1 + "realization.gms", o1 + "mid.gms", "s11_ins")
    checks.append(("L47 --locate: the same lines with both files changed at the run's start: whose they are is not"
                   " established, and neither file is confirmed",
                   "not confirmed (where it ends is not established)" in g[o1 + "mid.gms"]
                   and "full.gms line 35 (between its last line found" in g[o1 + "mid.gms"]
                   and "full.gms:28-29, 36-37; not confirmed (where it resumes after a file it includes is not"
                       " established) (nested includes: its own lines only); changed at the run's start; full.gms line 35"
                       " (after a file it includes, before its own next line found) not established" in g[o1 + "realization.gms"]
                   and "; confirmed" not in g[o1 + "realization.gms"] + g[o1 + "mid.gms"]
                   and "35 (not in the committed code)" in g["s11_ins"]))
    c1 = "modules/16_cut/c1/"
    b = lines("absorb", c1 + "part.gms", c1 + "realization.gms", "s16_after")
    checks.append(("L48 --locate: a file that gained a copy of its including file's next lines: they occur twice, so"
                   " neither the file's end nor where its including file resumes is established; no 'confirmed'",
                   "full.gms:96-98; not confirmed (where it ends is not established); changed at the run's start;"
                   " full.gms lines 99 to 102 (between its last line found" in b[c1 + "part.gms"]
                   and "not confirmed (its next lines after a file it includes occur twice from full.gms:99" in b[c1 + "realization.gms"]
                   and "; confirmed" not in b[c1 + "part.gms"] + b[c1 + "realization.gms"]
                   and "100 (only in modules/16_cut/c1/realization.gms:3, not confirmed here)" in b["s16_after"]))
    v = lines("ovl", k1 + "k.gms", k1 + "realization.gms", "sep20")
    v2 = lines("ovl2", k1 + "k.gms", "sep20")
    checks.append(("L49 --locate: a file that lost its last line, which its unchanged including file's next line"
                   " repeats: that line is the including file's, and the file is not confirmed; with the including file"
                   " changed too (it may have lost its own line instead), whose line it is is not established",
                   "full.gms:157; not confirmed (the run's text differs from the file at the run's commit from"
                   " full.gms:158: its last committed line(s) are not there); name beside: no; cite alone: no" in v[k1 + "k.gms"]
                   and "158 (modules/20_ovl/o1/realization.gms:2)" in v["sep20"] and "k.gms" not in v["sep20"]
                   and "full.gms:156, 158-159; confirmed" in v[k1 + "realization.gms"]
                   and "158 (in 2 committed files: modules/20_ovl/o1/k.gms:2, modules/20_ovl/o1/realization.gms:2)" in v2["sep20"]
                   and "not confirmed (where it ends is not established)" in v2[k1 + "k.gms"]))
    bl, bh = lines("batlost", "s21_two"), lines("held", "s21_two")
    checks.append(("L50 --locate: an include marker is matched by its whole include line, arguments included: a"
                   " batinclude whose other argument is gone does not take its place",
                   "161 (only in main.gms:15, not confirmed here)" in bl["s21_two"] and "main.gms:14" not in bl["s21_two"]
                   and "163 (main.gms:15)" in bh["s21_two"]))
    sw = lines("subswap", "s14_e")
    checks.append(("L51 --locate: a stretch with a rewritten value and, after it, two swapped lines is not taken as"
                   " rewritten values (each differing line is checked, not only the first)",
                   "85 (modules/14_sub/s1/body.gms, text of its committed line 6, not confirmed here)" in sw["s14_e"]
                   and "its text differs" not in sw["s14_e"]))
    hf = lines("half", "s14_c")
    checks.append(("L52 --locate: exactly half of a stretch's lines rewritten is still read as rewritten values",
                   "82 (modules/14_sub/s1/body.gms:4, its text differs from the committed line)" in hf["s14_c"]))
    ls = lines("listed", o1 + "equations.gms")
    checks.append(("L53 --locate: a file the start status lists as changed is never cited alone, even when its run text"
                   " is the commit's",
                   "full.gms:32-33; confirmed; changed at the run's start; name beside: yes; cite alone: no"
                   in ls[o1 + "equations.gms"]))
    h = lines("hdr", "main.gms", "vm_land")
    checks.append(("L54 --locate: the two header lines gms::singleGAMSfile writes before main.gms are skipped: main.gms"
                   " is found from full.gms:3, and labels and declarations are counted from the header on",
                   "main.gms: full.gms:3-4, 29, 39, 41, 64, 69, and 11 more segment(s); a file the start scripts rewrite" in h["main.gms"]
                   and "vm_land: declared full.gms:8;" in h["vm_land"] and "24 (modules/10_land/r1/equations.gms:2)" in h["vm_land"]))
    t = lines("held", "modules/14_sub/s1/input.gms", t1 + "tail.gms", "s17_row")
    checks.append(("L55 --locate: an input.gms whose run text is the commit's is still never cited alone (the start"
                   " scripts rewrite it)",
                   "full.gms:74-77; a file the start scripts rewrite: cite full.gms; name beside: yes; cite alone: no"
                   in t["modules/14_sub/s1/input.gms"]))
    checks.append(("L56 --locate: a file that ends with a data include, unchanged: the lines after its marker are the"
                   " data's or its own, never its own lines found; its end is not established, so it is not cited alone",
                   "full.gms:103-104; not confirmed (where it ends is not established); unchanged since the run's"
                   " commit; full.gms lines 105 to 106 (between its last line found and its including file's next line)"
                   " not"
                   " established" in t[t1 + "tail.gms"] and t[t1 + "tail.gms"].endswith("name beside: yes; cite alone: no")
                   and "105 (not in the committed code)" in t["s17_row"]))
    sv = lines("sev", "s18_a", "s18_v")
    checks.append(("L57 --locate: a line in two committed files, one of them a declarations.gms: the 'changed since'"
                   " note names every file its label lists (here the second), and an assignment there is no declaration",
                   "116 (in 2 committed files: modules/18_sev/x1/declarations.gms:1, modules/18_sev/x1/q.gms:1)" in sv["s18_a"]
                   and "this checkout changed modules/18_sev/x1/q.gms since" in sv["s18_a"]
                   and "s18_v: no declaration line found; 1 line(s): 116 (in 2 committed files" in sv["s18_v"]))
    eo, dl, al = lines("eol", "vm_land"), lines("dl", "p19_dl"), lines("al", "dr19c", "dr19d", "s19_two")
    bk, bk2, bk3 = lines("brk", "p14_b"), lines("brk2", "s14_x"), lines("brk3", "p14_eq")
    checks.append(("L58 --locate: a full.gms that turns on end-of-line comments, and a declaration on a dollar-control"
                   " line, leave the declaration not checked (never a false 'declared' or 'no declaration'); an alias"
                   " declares its later names, not its first; a statement ends at its ';', and a line that reads like a"
                   " declaration after it, or a name in a scalar's / ... / list, leaves the declaration not checked",
                   "vm_land: declaration not checked (full.gms turns on end-of-line or in-line comments" in eo["vm_land"]
                   and "p19_dl: declaration not checked (full.gms:185 is a dollar-control line that may declare it)"
                       in dl["p19_dl"] and "dr19c: no declaration line found;" in al["dr19c"]
                   and "dr19d: declared full.gms:185;" in al["dr19d"] and "s19_two: no declaration line found;" in al["s19_two"]
                   and "p14_b: declaration not checked (full.gms:72 reads like a declaration line, outside any declaration"
                       " statement)" in bk["p14_b"]
                   and "s14_x: declaration not checked (full.gms:76 lists it in a scalar statement's / ... / list, which"
                       " holds one value)" in bk2["s14_x"]
                   and "p14_eq: declaration not checked (full.gms:71 reads like a declaration line" in bk3["p14_eq"]))
    dt, dh = lines("datins", "modules/22_dat/a1/dat.gms"), lines("held", "modules/22_dat/a1/dat.gms")
    checks.append(("L59 --locate: a file other than main.gms or an input.gms, changed at the run's start, with a data"
                   " include before its next lines: where the data ends and its own lines resume is not established, so"
                   " it is not confirmed; unchanged at the start, it is",
                   "full.gms:167-168, 171; not confirmed (where it resumes after a file it includes is not established)"
                   " (nested includes: its own lines only); changed at the run's start; full.gms lines 169 to 170 (after a"
                   " file it"
                   " includes, before its own next line found) not established" in dt["modules/22_dat/a1/dat.gms"]
                   and "full.gms:167-168, 170; confirmed (nested includes: its own lines only); unchanged since the run's"
                       " commit" in dh["modules/22_dat/a1/dat.gms"]))
    tw, qp, s2 = lines("two", "s23_g"), lines("qpast", "s18_q"), lines("subs2", "s13_dup")
    checks.append(("L60 --locate: where two comparisons place one line (an including file resuming inside a file that"
                   " its failed include includes, and that file from its own marker), neither is taken: the label lists"
                   " both files, no pick",
                   "175 (in 2 committed files: modules/23_two/w1/c.gms:1, modules/23_two/w1/realization.gms:2)" in tw["s23_g"]))
    checks.append(("L61 --locate: a line past a file's lines found ('past' label) whose file this checkout changed since:"
                   " the note names it; a value rewritten to another included file's line keeps its 'differs' label",
                   "115 (modules/18_sev/x1/q.gms, not in its committed text)" in qp["s18_q"]
                   and "this checkout changed modules/18_sev/x1/q.gms since" in qp["s18_q"]
                   and "81 (modules/14_sub/s1/body.gms:3, its text differs from the committed line)" in s2["s13_dup"]))
    ps, ps2 = lines("psub", "s24_grown", "modules/24_psub/u1/kid.gms"), lines("psub2", "s24_ins")
    checks.append(("L62 --locate: an including file whose text differs in place before a file it includes never hands"
                   " that file the lines after its last line found; a stretch with a rewritten line whose include line"
                   " does not follow is not taken as rewritten values",
                   "184 (not in the committed code)" in ps["s24_grown"]
                   and "not confirmed (where it ends is not established)" in ps["modules/24_psub/u1/kid.gms"]
                   and "182 (not in the committed code)" in ps2["s24_ins"] and "realization.gms:3" not in ps2["s24_ins"]))
    oo, dd = lines("orph", "modules/24_psub/u1/kid.gms"), lines("dtwice", "s17_after")
    checks.append(("L63 --locate: a file that may have changed at the run's start, after which no including file's"
                   " next lines are found (its including file's comparison stopped before it), is not confirmed: where"
                   " it ends is not established; an including file's next line that a data file's lines also hold is"
                   " found twice, so where it resumes is not established",
                   "full.gms:183; not confirmed (where it ends is not established); changed at the run's start;"
                   " full.gms lines 184 to 185 (between its last line found" in oo["modules/24_psub/u1/kid.gms"]
                   and "105 (only in modules/17_more/m1/realization.gms:2, not confirmed here)" in dd["s17_after"]))
    return checks


def self_test_locate_r3(td: Path, env: dict, envp: dict, loc, runs) -> list[tuple[str, bool]]:
    """--locate, fix round 3: the run's root model file, conditional compilation, the end of full.gms, resumes after a
    file that may have changed, --all, case-variant paths, a committed file git cannot filter, and controls for rules no
    earlier check guarded. Each runs on a small repository of its own (so the main fixture's lines stay put) and fails
    on 0f7d1f6, or kills a mutant of the rule it names."""
    checks: list[tuple[str, bool]] = []
    count = [0]

    def mini(files: dict, run: dict | None = None, changed: tuple = (), model: str | None = "main.gms",
             header: bool = True, setup=None, top: str | None = None) -> tuple[Path, Path, list[str]]:
        count[0] += 1
        d = td / f"r3_{count[0]}"
        root, rd = d / "magpie", d / "run"
        for f, t in files.items():
            (root / f).parent.mkdir(parents=True, exist_ok=True)
            (root / f).write_text("".join(x + "\n" for x in t), encoding="utf-8")
        (root / "modules").mkdir(parents=True, exist_ok=True)

        def gx(*a: str) -> str:
            return subprocess.run(["git", "-C", str(root), "-c", "commit.gpgsign=false", *a], check=True,
                                  capture_output=True, text=True, env=env).stdout.strip()
        subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True, capture_output=True, env=env)
        if setup:
            setup(gx, "before")
        gx("add", "-A")
        gx("commit", "-qm", "run commit")
        rev = gx("rev-parse", "HEAD")
        if setup:
            setup(gx, "after")
        text = {**files, **(run or {})}
        full = [MERGED, ""] if header else []

        def expand(p: str) -> None:
            for t in text[p]:
                m = INCLUDE_PATH.match(t)
                if m:
                    neg = "NEG" in t
                    full.append("*" + t + (" CONDITION WAS NEGATIVE!" if neg else " DONE!"))
                    if not neg:
                        expand(m.group(1))
                else:
                    full.append(t)
        expand(top or model or "main.gms")
        rd.mkdir(parents=True)
        (rd / "full.gms").write_text("".join(x + "\n" for x in full), encoding="utf-8")
        (rd / "config.yml").write_text((f"model: {model}\n" if model else "") + "title: r3\n", encoding="utf-8")
        (rd / "runstatistics.rda").write_bytes(b"")
        st = "status\tOn branch main\n" + ("status\tChanges not staged for commit:\n"
                                          + "".join(f"status\t\tmodified:   {c}\n" for c in changed) if changed
                                          else "status\tnothing to commit, working tree clean\n")
        (rd / "runstatistics.rda.txt").write_text(f"revision\t{rev}\n{st}", encoding="utf-8")
        return root, rd, full

    def go(fx: tuple, *names: str) -> dict[str, str]:
        r = subprocess.run([sys.executable, str(HERE), "--magpie-root", str(fx[0]), "--locate", str(fx[1]), *names],
                           capture_output=True, text=True, env=envp)
        SEEN_LOCATE.append(r.stdout)
        o = r.stdout.splitlines()
        return ({k: next((x for x in o if x.startswith(f"  {k}:")), "") for k in names if not k.startswith("--")}
                | {"": r.stdout, "rc": str(r.returncode)})

    # the run's root model file is not main.gms (cfg$model), with an include outside modules/ and core/; the same run
    # with no model: line in its config.yml
    sa = {"main.gms": ["* main r3", '$include "./core/c.gms"', "* main end"],
          "standalone/sa.gms": ["* standalone head", "$setglobal c_sa  on", '$include "./core/c.gms"',
                                '$include "./standalone/sub.gms"', "parameter p_sa(i) standalone parameter;",
                                "* standalone end"],
          "standalone/sub.gms": ["scalar s_sub / 1 /;"],
          "core/c.gms": ["set i / a, b /;"]}
    sarun = {"standalone/sa.gms": ["* standalone head", "$setglobal c_sa  off"] + sa["standalone/sa.gms"][2:]}
    fx = mini(sa, sarun, ("standalone/sa.gms",), model="standalone/sa.gms")
    r = go(fx, "standalone/sa.gms", "main.gms", "p_sa", "s_sub", "standalone/sub.gms")
    checks.append(("R1 --locate: a run whose root model file (config.yml model:) is not main.gms: that file is located"
                   " from full.gms's first line and cited in full.gms (the start scripts rewrite it), main.gms is not"
                   " included, its lines carry its labels, and an included file outside modules/ and core/ is read",
                   "  standalone/sa.gms: full.gms:3-5, 7, 9-10; a file the start scripts rewrite: cite full.gms;" in r[""]
                   and "the run's text differs from the file at the run's commit at full.gms:4" in r["standalone/sa.gms"]
                   and r["standalone/sa.gms"].endswith("name beside: yes; cite alone: no")
                   and "main.gms: not included by this run (no include marker in full.gms, and the run's root model file"
                       " is standalone/sa.gms)" in r["main.gms"]
                   and "(standalone/sa.gms:5)" in r["p_sa"] and "8 (standalone/sub.gms:1)" in r["s_sub"]
                   and "full.gms:8; confirmed; unchanged since the run's commit (file line = full.gms line - 7)"
                       in r["standalone/sub.gms"]
                   and "root: the run's root model file is standalone/sa.gms (its config.yml model:)" in r[""]))
    fx = mini(sa, sarun, ("standalone/sa.gms",), model=None, top="standalone/sa.gms")
    r = go(fx, "standalone/sa.gms", "main.gms", "p_sa", "core/c.gms")
    hedge = ("no include marker in full.gms, and the run's root model file is not known (its config.yml has no model:"
             " line): it may be this file, which full.gms would begin with; its lines are not established; name beside:"
             " no; cite alone: no")
    checks.append(("R2 --locate: a run whose root model file is not known (no model: line in its config.yml): no file"
                   " is taken to begin full.gms; main.gms and the root's candidates are hedged, a line in no file read"
                   " is 'not in a file this tool read', never 'not in the committed code'; included files keep theirs",
                   r["main.gms"].endswith(hedge) and r["standalone/sa.gms"].endswith(hedge)
                   and "9 (not in a file this tool read)" in r["p_sa"] and "committed code" not in r["p_sa"]
                   and "root: the run's root model file is not known (its config.yml has no model: line)" in r[""]
                   and "full.gms:6; confirmed; unchanged since the run's commit" in r["core/c.gms"]))
    # conditional compilation (GAMS compiles this text: line 10, not 6, declares p_alt; s_only_a, m_skip, s_dead and
    # s_after_exit are never declared); a $goto to a label only the command line names hedges nothing
    cc = ["* main r3 cc", "$if set RESTARTPOINT $goto %RESTARTPOINT%", "$setglobal mode  b", "set i / a, b /;",
          '$ifthen "%mode%" == "a"', "parameter p_alt(i) declared in the skipped branch;", "scalar s_only_a / 1 /;",
          "$macro m_skip(x) x", "$else", "parameter p_alt(i) declared in the taken branch;", "scalar s_only_b / 2 /;",
          "$endif", '$if "%mode%" == "a" $goto skipblock', "scalar s_live / 3 /;", "$goto after", "$label skipblock",
          "scalar s_dead / 4 /;", "$label after", "$label TimeLoop", "p_alt(i) = s_only_b + s_live;", "$exit",
          "scalar s_after_exit / 5 /;"]
    fx = mini({"main.gms": cc}, header=False)
    r = go(fx, "i", "p_alt", "s_only_a", "m_skip", "s_only_b", "s_live", "s_dead", "s_after_exit")
    ifb = "is inside conditional compilation: between $ifthen at full.gms:5 and its $endif at full.gms:12)"
    checks.append(("R3 --locate: a declaration GAMS may have skipped (between $ifthen and $endif, after a $goto before"
                   " its $label, after $exit) is not checked, never 'declared'; one after a $goto whose label only the"
                   " command line names (the restart point) is read as usual",
                   "i: declared full.gms:4;" in r["i"]
                   and f"p_alt: declaration not checked (full.gms:6 {ifb}" in r["p_alt"]
                   and f"(full.gms:7 {ifb}" in r["s_only_a"] and f"(full.gms:8 {ifb}" in r["m_skip"]
                   and f"(full.gms:11 {ifb}" in r["s_only_b"]
                   and "(full.gms:14 is inside conditional compilation: after $goto at full.gms:13, before its $label at"
                       " full.gms:16)" in r["s_live"]
                   and "(full.gms:17 is inside conditional compilation: after $goto at full.gms:15, before its $label at"
                       " full.gms:18)" in r["s_dead"]
                   and "(full.gms:22 is inside conditional compilation: after $exit at full.gms:21)" in r["s_after_exit"]
                   and "declared" not in "".join(r[k] for k in ("p_alt", "s_only_a", "m_skip", "s_dead"))))
    # a committed file whose text `cat-file --batch` reads but `cat-file --filters` cannot (a smudge filter that fails)
    def badfilter(gx, when: str) -> None:
        if when == "before":
            gx("config", "filter.bad.clean", "cat")
            (gx("rev-parse", "--show-toplevel") and None)
        else:
            gx("config", "filter.bad.smudge", "false")
            gx("config", "filter.bad.required", "true")
    fl = {"main.gms": ["* main r3 filter", '$include "./modules/25_unr/u1/special.gms"', "* main end"],
          "modules/25_unr/u1/special.gms": ["s25_x = 1;"], ".gitattributes": ["modules/25_unr/u1/special.gms filter=bad"]}
    fx = mini(fl, setup=badfilter)
    r = go(fx, "modules/25_unr/u1/special.gms")
    checks.append(("R4 --locate: a file whose committed text is read but cannot be filtered as the content test reads it"
                   " says so and is never cited alone",
                   "full.gms:5; confirmed; whether it changed since: could not read the committed file (partial clone,"
                   " offline); name beside: yes; cite alone: no" in r["modules/25_unr/u1/special.gms"]))
    # a $ondelim table's comma header row; a declaration keyword inside a / ... / list; an earlier 'not checked' line
    tb = {"main.gms": ["* main r3 tbl", "set t19 / y1 /;", "set i19 / r1 /;", "set s19 kinds / a19x, b19x /;",
                       "table f19_cd(t19,i19,s19) csv data", "$ondelim",
                       '$include "./modules/19_x/input/f19_cd.cs3"', "$offdelim", ";", "set k19 kinds /", " a19k",
                       " set x19k", "/;", "parameter p19e(i19) a parameter, z19u", ";",
                       "parameter z19u(i19) declared later;"]}
    fx = mini(tb, {"modules/19_x/input/f19_cd.cs3": ["dummy,dummy,a19x,b19x", "y1,r1,1,2"]})
    r = go(fx, "a19x", "b19x", "x19k", "z19u", "f19_cd")
    checks.append(("R5 --locate: a $ondelim table's comma header row declares nothing (its names are the table's"
                   " columns); a line in a / ... / list that starts with a declaration keyword is an element; an"
                   " earlier line that declares the name (after a comma in a declaration's text) is not passed over for"
                   " a later one",
                   "a19x: no declaration line found (full.gms:6 lists it: an element of set s19, not a declaration);"
                   " 2 line(s): 6 (main.gms:4), 10 (not in the committed code)"
                   in r["a19x"] and "b19x: no declaration line found (full.gms:6 lists it" in r["b19x"]
                   and "f19_cd: declared full.gms:7;" in r["f19_cd"]
                   and "x19k: no declaration line found; 1 line(s): 16" in r["x19k"]
                   and "z19u: declared full.gms:18 (after a comma in a declaration's text" in r["z19u"]))
    # full.gms ends inside a file that lost its first line at the run's start
    fx = mini({"main.gms": ["* main", '$include "./core/a.gms"'], "core/a.gms": ["a_first = 1;", "p_b(i) = 2;",
                                                                                  "* end of a"]},
              {"core/a.gms": ["p_b(i) = 2;", "* end of a"]}, ("core/a.gms",))
    r = go(fx, "p_b", "core/a.gms")
    checks.append(("R6 --locate: a comparison that runs past full.gms's end stops at its first line that differs: no"
                   " line whose text differs is taken as the file's",
                   "5 (only in core/a.gms:2, not confirmed here)" in r["p_b"] and "core/a.gms:1" not in r["p_b"]
                   and "core/a.gms: no line found in place; not confirmed (the run's text differs from the file at the"
                       " run's commit from full.gms:5" in r["core/a.gms"]))
    # the including file's next line found inside a changed file it includes, past that file's data include
    fx = mini({"main.gms": ["* main", '$include "./core/c6.gms"', ""],
               "core/c6.gms": ["z(i) = 0;", "", "x = 1;", '$include "./modules/62_d/input/f62.cs3"', "p_a = 3;"]},
              {"core/c6.gms": ["", "x = 1;", '$include "./modules/62_d/input/f62.cs3"', "p_a = 3;"],
               "modules/62_d/input/f62.cs3": ["EUR,6"]}, ("core/c6.gms",))
    r5 = go(fx, "main.gms")
    # lines moved from a file into the file it includes, both changed at the run's start
    f3 = {"main.gms": ["* main", '$include "./modules/17_m/r1/realization.gms"', "* end main"],
          "modules/17_m/r1/realization.gms": ["* realization", '$include "./modules/17_m/r1/presolve.gms"',
                                              "s17_flag = 1;", "* realization end"],
          "modules/17_m/r1/presolve.gms": ["p17_a(i) = 1;", "p17_b(i) = 2;"]}
    fx = mini(f3, {"modules/17_m/r1/realization.gms": f3["modules/17_m/r1/realization.gms"][:2],
                   "modules/17_m/r1/presolve.gms": ["p17_a(i) = 1;", "p17_b(i) = 2;", "s17_flag = 1;",
                                                    "* realization end"]},
              ("modules/17_m/r1/realization.gms", "modules/17_m/r1/presolve.gms"))
    r3 = go(fx, "modules/17_m/r1/realization.gms", "modules/17_m/r1/presolve.gms", "s17_flag")
    # a changed file that ends with an include gained a line after it, a copy of its including file's next line
    tg = {"main.gms": ["* main", '$include "./modules/18_m/r1/realization.gms"', "* end main"],
          "modules/18_m/r1/realization.gms": ["* r head", '$include "./modules/18_m/r1/p.gms"', "* r tail"],
          "modules/18_m/r1/p.gms": ["* p head", '$include "./modules/18_m/r1/k.gms"'],
          "modules/18_m/r1/k.gms": ["s18_k = 1;"]}
    fx = mini(tg, {"modules/18_m/r1/p.gms": tg["modules/18_m/r1/p.gms"] + ["* r tail"]}, ("modules/18_m/r1/p.gms",))
    rt = go(fx, "modules/18_m/r1/p.gms", "modules/18_m/r1/realization.gms")
    checks.append(("R7 --locate: where an including file resumes after a file that may have changed: its next line"
                   " found again past that file's own includes is found twice; right after the last line of a file"
                   " both of which changed, whose the lines are is not established; a changed file that ends with an"
                   " include is not confirmed when no including file's next line closes it",
                   "  main.gms: full.gms:3-4; a file the start scripts rewrite: cite full.gms; not confirmed (its next"
                   " lines after a file it includes occur twice from full.gms:5" in r5[""]
                   and "full.gms:5-6; not confirmed (where it resumes after a file it includes is not established)"
                       in r3["modules/17_m/r1/realization.gms"]
                   and "full.gms lines 9 to 10 (after a file it includes, before its own next line found) not established"
                       in r3["modules/17_m/r1/realization.gms"]
                   and "full.gms:7-8; not confirmed (where it ends is not established)" in r3["modules/17_m/r1/presolve.gms"]
                   and "9 (only in modules/17_m/r1/realization.gms:3, not confirmed here)" in r3["s17_flag"]
                   and "not confirmed (where it ends is not established)" in rt["modules/18_m/r1/p.gms"]
                   and "; confirmed" not in rt["modules/18_m/r1/p.gms"]
                   and "occur twice" in rt["modules/18_m/r1/realization.gms"]))
    # a changed file that lost its last line (a blank) after an unchanged file it includes: its including file has blank
    # lines later; the first is not taken for the lost one (the shape of Opus synth seed 3, tree 1152)
    lb = {"main.gms": ["* main", '$include "./modules/19_m/r1/m.gms"', "s19_main = 1;", "", "", "* main end"],
          "modules/19_m/r1/m.gms": ["* m head", '$include "./modules/19_m/r1/k.gms"', ""],
          "modules/19_m/r1/k.gms": ["s19_k = 1;"]}
    fx = mini(lb, {"modules/19_m/r1/m.gms": lb["modules/19_m/r1/m.gms"][:2]}, ("modules/19_m/r1/m.gms",))
    rl = go(fx, "modules/19_m/r1/m.gms", "s19_main")
    checks.append(("R11 --locate: an including file that may have changed, after an unchanged file it includes: its next"
                   " lines found again before the next marker are found twice, so lines its own including file has"
                   " there are never taken as lines it gained",
                   "not confirmed (its next lines after a file it includes occur twice from full.gms:8"
                   in rl["modules/19_m/r1/m.gms"] and "full.gms:5-6;" in rl["modules/19_m/r1/m.gms"]
                   and "8 (main.gms:3)" in rl["s19_main"]))
    # the file main.gms ends with (unchanged) includes a changed file that ends with an include and gained a copy of
    # its including file's next line: that line occurs twice, and no file resumes after either of them
    ec = {"main.gms": ["* main", '$include "./modules/27_e/r1/realization.gms"'],
          "modules/27_e/r1/realization.gms": ["* r head", '$include "./modules/27_e/r1/p.gms"', "* r27 tail"],
          "modules/27_e/r1/p.gms": ["* p head", '$include "./modules/27_e/r1/k.gms"'],
          "modules/27_e/r1/k.gms": ["s27_k = 1;"]}
    fx = mini(ec, {"modules/27_e/r1/p.gms": ec["modules/27_e/r1/p.gms"] + ["* r27 tail"]}, ("modules/27_e/r1/p.gms",))
    re_ = go(fx, "modules/27_e/r1/realization.gms", "modules/27_e/r1/p.gms")
    checks.append(("R12 --locate: an unchanged file whose next lines after a file it includes occur twice is never"
                   " cited alone, with no other note; a changed file that ends with an include, which no including file"
                   " closes, is not confirmed: where it ends is not established",
                   "full.gms:5-6; not confirmed (its next lines after a file it includes occur twice from full.gms:10"
                   in re_["modules/27_e/r1/realization.gms"]
                   and re_["modules/27_e/r1/realization.gms"].endswith("unchanged since the run's commit; name beside:"
                                                                        " yes; cite alone: no")
                   and "full.gms:7-8; not confirmed (where it ends is not established)" in re_["modules/27_e/r1/p.gms"]
                   and "; confirmed" not in re_["modules/27_e/r1/p.gms"]))
    # --all: NEGATIVE markers, 'only in' and several-file labels, $setglobal lines, lines that differ, long lines,
    # and --all among the names
    n1 = "modules/31_n/n1/"
    al = {"main.gms": ["* main r3 all"] + [f'$Ifi "%phase%" == "NEG" $include "./{n1}neg.gms"'] * 2
          + [f"$setglobal c31_sw  v{k}" for k in range(4)]
          + [f'$include "./{n1}d{k}.gms"' for k in range(1, 5)]
          + [f'$include "./{n1}{f}.gms"' for f in ("x", "y", "w")] + ["* main end"],
          n1 + "x.gms": ["s31_head = 0;", "s31_rep = 1;", "* x1", "s31_rep = 1;", "* x2", "s31_rep = 1;", "* x3",
                         "s31_rep = 1;", "s31_dup = 1;"],
          n1 + "y.gms": [f"s31_y{k} = {k};" for k in range(1, 6)] + ["* y end"],
          n1 + "w.gms": [f"w31 = w31 + {k};" for k in range(150)],
          n1 + "neg.gms": ["* never"], **{n1 + f"d{k}.gms": ["s31_dup = 1;"] for k in range(1, 5)}}
    fx = mini(al, {n1 + "x.gms": ["s31_rep = 1;"] * 4 + ["s31_dup = 1;"],
                   n1 + "y.gms": ["s31_y1 = 1;", "s31_y2 = 20;", "s31_y3 = 3;", "s31_y4 = 40;", "s31_y5 = 5;", "* y end"]},
              ("main.gms", n1 + "x.gms", n1 + "y.gms"))
    d0 = go(fx, n1 + "neg.gms", "s31_rep", "s31_dup", "c31_sw", n1 + "y.gms", "w31")
    da = go(fx, n1 + "neg.gms", "s31_rep", "--all", "s31_dup", "c31_sw", n1 + "y.gms", "w31")
    wl = [x for x in da[""].splitlines()]
    wi = next((i for i, x in enumerate(wl) if x.startswith("  w31:")), -1)
    wj = wi + 1
    while 0 <= wi and wj < len(wl) and wl[wj].startswith("    "):
        wj += 1
    wtext = " ".join(x.strip() for x in wl[wi:wj]) if wi >= 0 else ""
    checks.append(("R8 --locate --all (anywhere among the names) prints every NEGATIVE marker, every line of an 'only in'"
                   " label and every file of a several-file label, every $setglobal line and every line that differs,"
                   " and goes on over lines that start with four spaces when a line grows long; without it each says"
                   " 'and N more'",
                   "full.gms:4 not included (CONDITION WAS NEGATIVE, and 1 more)" in d0[n1 + "neg.gms"]
                   and "full.gms:4, 5 not included (CONDITION WAS NEGATIVE)" in da[n1 + "neg.gms"]
                   and f"(only in {n1}x.gms:2,4,6, and 1 more, not confirmed here)" in d0["s31_rep"]
                   and f"(only in {n1}x.gms:2,4,6,8, not confirmed here)" in da["s31_rep"]
                   and ", and 2 more)" in d0["s31_dup"] and f"{n1}x.gms:9, {n1}d" not in d0["s31_dup"]
                   and "(in 5 committed files: " in da["s31_dup"] and "more" not in da["s31_dup"]
                   and "set at full.gms:6, 7, 8, and 1 more)" in d0["c31_sw"] and "set at full.gms:6, 7, 8, 9)" in da["c31_sw"]
                   and "at full.gms:26 and 1 more line(s)" in d0[n1 + "y.gms"] and "at full.gms:26, 28 (" in da[n1 + "y.gms"]
                   and da["rc"] == "0" and wj - wi >= 4 and all(len(x) <= 1100 for x in wl)
                   and all(f"{n} (" in wtext for n in range(32, 182)) and "more" not in wtext
                   and "and 138 more" in d0["w31"]))
    # a path in another case than the file's
    cs = loc(runs["held"], "Modules/10_land/r1/equations.gms", "MAIN.GMS", "Modules/10_land/r2/presolve.gms").stdout
    checks.append(("R9 --locate: a path in another case names the included file of that spelling, said so; a file the"
                   " checkout holds only in another case is no such file (paths are case-sensitive)",
                   "  Modules/10_land/r1/equations.gms: no file of this spelling in full.gms (paths are case-sensitive);"
                   " the run includes modules/10_land/r1/equations.gms\n  modules/10_land/r1/equations.gms: full.gms:21-22;"
                   in cs and "  MAIN.GMS: no file of this spelling in full.gms (paths are case-sensitive); the run"
                   " includes main.gms\n  main.gms: full.gms:1-2," in cs
                   and "  Modules/10_land/r2/presolve.gms: no such file" in cs))
    # controls: a changed file whose comparison fails, not ambiguous, with no lines of its own after it (its including
    # file changed too); an unchanged file whose next lines occur twice after a data include it ends with
    sc = loc(runs["swapc"], "modules/14_sub/s1/body.gms").stdout
    dt = loc(runs["dtwice"], "modules/17_more/m1/realization.gms").stdout
    dtl = next((x for x in dt.splitlines() if x.startswith("  modules/17_more/m1/realization.gms")), "")
    checks.append(("R10 --locate: a changed file whose comparison stopped (no lines of its own past it, no found-twice"
                   " resume) says its lines from there are not established; an unchanged file whose including-file"
                   " resume is found twice is never cited alone",
                   "full.gms:79-80; not confirmed (the run's text differs from the file at the run's commit from"
                   " full.gms:81: its lines from there are not established)" in sc
                   and "not confirmed (its next lines after a file it includes occur twice from full.gms:105" in dtl
                   and "unchanged since the run's commit" in dtl and dtl.endswith("name beside: yes; cite alone: no")))
    return checks


CC_CASES: list[tuple[str, str, str]] = [   # (case, full.gms text, name:verdict ...), GAMS-checked
    ('o1_ifthen_unset', 'set i /a/;\n$ifthen set foo\nscalar s_a /1/;\n$endif\nscalar s_b /2/;\n',
     's_a:uc3,2,4 s_b:d5'),
    ('o1_ifthen_set_in_text', '$setglobal foo 1\nset i /a/;\n$ifthen set foo\nscalar s_a /1/;\n$endif\n',
     's_a:uc4,3,5'),
    ('o1_ifthenE', '$ifthenE 1+1==3\nscalar s_a /1/;\n$elseif 1==1\nscalar s_b /1/;\n$else\nscalar s_c /1/;\n$endif\n',
     's_a:uc2,1,7 s_b:uc4,1,7 s_c:uc6,1,7'),
    ('o1_ifthenI_label', '$setglobal x ABC\n$ifthenI.lb %x% == abc\nscalar s_a /1/;\n$ifthen.in %x% == ABC\nscalar s_n /1/;\n$endif.in\n$else.lb\nscalar s_b /1/;\n$endif.lb\n',
     's_a:uc3,2,9 s_b:uc8,2,9 s_n:uc5,4,6'),
    ('o1_IFTHEN_upper', '$IFTHEN set nope\nscalar s_a /1/;\n$ENDIF\n',
     's_a:uc2,1,3'),
    ('o1_goto_literal', '$goto skip\nscalar s_a /1/;\n$label skip\nscalar s_b /1/;\n',
     's_a:uc2,1,3 s_b:d4'),
    ('o1_goto_case', '$goto SKIP\nscalar s_a /1/;\n$label skip\nscalar s_b /1/;\n',
     's_a:uc2,1,3 s_b:d4'),
    ('o1_if_goto_false', '$if set nope $goto skip\nscalar s_a /1/;\n$label skip\n',
     's_a:uc2,1,3'),
    ('o1_goto_var_set_in_text', '$setglobal tgt skip\n$goto %tgt%\nscalar s_a /1/;\n$label skip\nscalar s_b /1/;\n',
     's_a:uc3,2,4 s_b:d5'),
    ('o1_goto_var_setlocal', '$set tgt skip\n$goto %tgt%\nscalar s_a /1/;\n$label skip\n',
     's_a:uc3,2,4'),
    ('o1_if_set_goto_var_set_in_text', '$setglobal RESTARTPOINT skip\n$if set RESTARTPOINT $goto %RESTARTPOINT%\nscalar s_a /1/;\n$label skip\nscalar s_b /1/;\n',
     's_a:uc3,2,4 s_b:d5'),
    ('o1_restart_unset', '$if set RESTARTPOINT $goto %RESTARTPOINT%\nscalar s_a /1/;\n$label TimeLoop\nscalar s_b /1/;\n',
     's_a:d2 s_b:d4'),
    ('o1_exit', 'scalar s_a /1/;\n$exit\nscalar s_b /1/;\n',
     's_a:d1 s_b:uc3,2'),
    ('o1_stop', 'scalar s_a /1/;\n$stop\nscalar s_b /1/;\n',
     's_a:d1 s_b:uc3,2'),
    ('o1_terminate', 'scalar s_a /1/;\n$terminate\nscalar s_b /1/;\n',
     's_a:d1 s_b:uc3,2'),
    ('o1_if_exit_false', 'scalar s_a /1/;\n$if set nope $exit\nscalar s_b /1/;\n',
     's_a:d1 s_b:uc3,2'),
    ('o1_nested', '$ifthen 1==1\n$ifthen 1==2\nscalar s_a /1/;\n$endif\nscalar s_b /1/;\n$endif\nscalar s_c /1/;\n',
     's_a:uc3,2,4 s_b:uc5,1,6 s_c:d7'),
    ('o1_lead_space_ifthen', 'set i /a/;\n $ifthen set nope\nscalar s_a /1/;\n $endif\n',
     's_a:d3'),
    ('o1_lead_space_goto', 'set i /a/;\n $goto skip\nscalar s_a /1/;\n $label skip\n',
     's_a:d3'),
    ('o1_tab_goto', 'set i /a/;\n\t$goto skip\nscalar s_a /1/;\n$label skip\n',
     's_a:d3'),
    ('o1_goto_backward_label_first', '$set cnt 0\n$label skip\n$eval cnt %cnt%+1\n$if %cnt%==1 $goto skip\nscalar s_a /1/;\n',
     's_a:d5'),
    ('o1_ifthen_in_ontext', '$ontext\n$ifthen set nope\n$offtext\nscalar s_a /1/;\n',
     's_a:d4'),
    ('o1_ifthen_on_stmt_line', '$ifthen set nope scalar s_a /1/;\n$else scalar s_b /1/;\n$endif\n',
     's_a:ud1 s_b:ud2'),
    ('o1_exit_in_false_ifthen', '$ifthen set nope\n$exit\n$endif\nscalar s_a /1/;\n',
     's_a:uc4,2'),
    ('o1_ifthen_dollarcomment_after_endif', '$ifthen set nope\nscalar s_a /1/;\n$endif  this is a comment\nscalar s_b /1/;\n',
     's_a:uc2,1,3 s_b:d4'),
    ('o1_elseif_e', '$ifthen set nope\nscalar s_a /1/;\n$elseifE 1==1\nscalar s_b /1/;\n$endif\n',
     's_a:uc2,1,5 s_b:uc4,1,5'),
    ('o1_ifthen_no_endif_goto', '$goto lbl\n$ifthen set nope\nscalar s_a /1/;\n$label lbl\nscalar s_b /1/;\n',
     's_a:uc3,2 s_b:uc5,2'),
    ('o1_iftheni_not', '$iftheni not set nope\nscalar s_a /1/;\n$endif\n',
     's_a:uc2,1,3'),
    ('o1_goto_label_in_skipped_ifthen', '$goto lbl\nscalar s_a /1/;\n$ifthen set nope\n$label lbl\n$endif\nscalar s_b /1/;\n',
     's_a:uc2,1,4 s_b:d6'),
    ('o1_dollar_semicolon_multi', '$if set nope $goto skip\n$onText\n$label skip\n$offText\nscalar s_a /1/;\n$label skip\nscalar s_b /1/;\n',
     's_a:uc5,1,6 s_b:d7'),
    ('o1_goto_system', '$goto %system.fn%\nscalar s_a /1/;\n$label t\nscalar s_b /1/;\n',
     's_a:uc2,1 s_b:d4'),
    ('o2_if_ontext', 'set i /a/;\n$if not set nope $ontext\nscalar s_a /1/;\n$offtext\nscalar s_b /1/;\n',
     's_a:uc3,2,4 s_b:d5'),
    ('o2_ifi_ontext', 'set i /a/;\n$ifi not set nope $onText\nscalar s_a /1/;\n$offText\nscalar s_b /1/;\n',
     's_a:uc3,2,4 s_b:d5'),
    ('o2_abort_noerror', 'scalar s_a /1/;\n$abort.noError\nscalar s_b /1/;\n',
     's_a:d1 s_b:uc3,2'),
    ('o2_if_stop_true', 'scalar s_a /1/;\n$if not set nope $stop\nscalar s_b /1/;\n',
     's_a:d1 s_b:uc3,2'),
    ('o2_exit_dot', 'scalar s_a /1/;\n$exit.noError\nscalar s_b /1/;\n',
     's_a:d1 s_b:uc3,2'),
    ('o2_goto_var_label_by_eval', '$eval n 1+1\n$goto L%n%\nscalar s_a /1/;\n$label L2\nscalar s_b /1/;\n',
     's_a:uc3,2 s_b:d5'),
    ('o2_goto_var_prefix', '$setglobal x 2\n$goto L%x%\nscalar s_a /1/;\n$label L1\nscalar s_c /1/;\n$label L2\nscalar s_b /1/;\n',
     's_a:uc3,2,6 s_b:d7 s_c:uc5,2,6'),
    ('o2_onechos', '$onEchoS > x.txt\n$ifthen set q\n$offEchoS\nscalar s_a /1/;\n',
     's_a:d4'),
    ('o2_ifthen_onmulti', '$ifThen.a set nope\nscalar s_a /1/;\n$elseIf.a 1==1\n$endIf.a\nscalar s_b /1/;\n',
     's_a:uc2,1,4 s_b:d5'),
    ('o2_iftheni_with_endifi', '$ifthen set nope\nset j /a/;\n$endif\nalias(j2, i2);\nset i2 /a/;\n',
     'j:uc2,1,3 i2:d4 j2:n'),
    ('o3_two_sets_one_line', 'Set i /a/ , j /b/;\n',
     'i:d1 j:d1'),
    ('o3_comma_in_text', 'Set i /a/;\nParameter p(i) "text, with comma" / a 1 /, p2 / 2 /;\n',
     'p:d2 p2:d2m'),
    ('o3_sets_list', 'Sets i1, j1;\nVariables x1, y1;\npositive variable v1;\nfree variable fv;\n',
     'i1:d1 j1:d1 x1:d2 y1:d2 v1:d3 fv:d4'),
    ('o3_singleton', 'Set i /a,b/;\nSingleton Set s(i) /a/;\n',
     's:d2'),
    ('o3_alias_multi', 'Set i /a/, j /b/;\nAlias (i,ii), (j,jj);\nAlias(i, iii, iiii);\n',
     'ii:d2 jj:d2 iii:d3 iiii:d3'),
    ('o3_scalars_list', 'Scalar s1 / 1 /, s2 / 2 /;\nScalars\n s3 text / 3 /\n s4 / 4 /\n;\n',
     's1:d1 s2:d1 s3:d3 s4:d4'),
    ('o3_model_all', 'Variable z; Equation e; e.. z =e= 1;\nModel mm / all /;\n',
     'mm:d2 z:d1 e:d1'),
    ('o3_after_semicolon', 'Scalar a0 /1/;\na0 = 1; scalar s5 /3/;\n',
     's5:d2'),
    ('o3_acronym_file', "Acronym ac1, ac2;\nFile fh / 'x.txt' /;\n",
     'ac1:d1 ac2:d1 fh:d2'),
    ('o3_table_plus', 'Set i /a,b/, j /c,d/;\nTable t(i,j) tab\n     c\na    1\n+    d\na    2\n;\nscalar after_t /1/;\n',
     't:d2 after_t:d8'),
    ('o3_text_unquoted_kw', 'Set i /a/;\nParameter p3(i) set of parameter values;\nParameter p4 variable thing / 1 /;\n',
     'p3:d2 p4:d3'),
    ('o3_paren_text', 'Set i /a/;\nParameters\n p5(i) share (1)\n p6(i) another (tDM per ha)\n;\n',
     'p5:d3 p6:d4'),
    ('o3_eq_decl_multi', 'Set i /a/;\nEquations\n q1(i) eq one\n q2 eq two\n;\n',
     'q1:d3 q2:d4'),
    ('o3_decl_after_data_list_newline', 'Set\n i2 / a\n b /\n j2 / c /\n;\n',
     'i2:d2 j2:d4'),
    ('o3_set_with_star', 'Set i3 / 1*3 /;\nSet k3(*) / x /;\n',
     'i3:d1 k3:d2'),
    ('o3_inline_comment_default', 'Set i4 /a/;\nscalar s6 /1/; # not a comment by default?\n',
     's6:d2'),
    ('o3_semicolon_in_list_text', "Set i5 / a 'x;y', b /;\nscalar s7 /1/;\n",
     'i5:d1 s7:d2'),
    ('o3_upper_kw', 'SETS I6 / a /;\nPARAMETER P7(I6);\n',
     'i6:d1 p7:d2'),
    ('o3_dollar_macro_cont', '$macro m1(x) x + \\\n  1\nscalar s8 / 1 /;\n',
     'm1:d1 s8:d3'),
    ('oe_goto_var', '* main\n$if set RESTARTPOINT $goto %RESTARTPOINT%\n$setglobal c_skip  skipblock\nset i / a, b /;\n$goto %c_skip%\nparameter p_dead(i) never compiled;\n$label skipblock\nparameter p_live(i) compiled;\n',
     'p_dead:uc6,5,7 p_live:d8 i:d4'),
    ('oe_if_ontext', '* main\nset i / a, b /;\n$if not set c_extra $ontext\nparameter p_dead(i) never compiled;\n$offtext\nparameter p_live(i) compiled;\n',
     'p_dead:uc4,3,5 p_live:d6 i:d2'),
    ('oe_abort_noerror', '* main\nset i / a, b /;\nparameter p_live(i) compiled;\n$abort.noError\nparameter p_dead(i) never compiled;\n',
     'p_dead:uc5,4 p_live:d3 i:d2'),
    ('op_cc_phr', '* main\n$if set RESTARTPOINT $goto %RESTARTPOINT%\nset i / a, b /;\n$ifthen set c_x\nvariable v_a(i);\n$endif\n$goto %system.fn%\nscalar s_g / 1 /;\n$label L1\n$ifthen set c_y\nparameter p_open(i);\nscalar s_st / 1 /;\n$if set c_z $stop\nparameter p_after(i);\nv_a.fx(i) = 0;\n',
     'v_a:uc5,4,6 s_g:uc8,7 p_open:uc11,10 p_after:uc14,13 s_st:uc12,10 i:d3'),
    ('f_A_ifthen_family', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\n$setglobal sw on\nscalar s_pre "before" /1/;\n$ifthen "%sw%" == "on"\nscalar s_a1 /1/;\n$else\nscalar s_a2 /1/;\n$endif\n$iftheni "%sw%" == "ON"\nscalar s_b1 /1/;\n$else\nscalar s_b2 /1/;\n$endif\n$ifthene 1>2\nscalar s_c1 /1/;\n$else\nscalar s_c2 /1/;\n$endif\n$ifthen.tag "%sw%" == "off"\nscalar s_d1 /1/;\n$elseif.tag "%sw%" == "on"\nscalar s_d2 /1/;\n$else.tag\nscalar s_d3 /1/;\n$endif.tag\n$iftheni.t2 "%sw%" == "OFF"\nscalar s_e1 /1/;\n$elseifi.t2 "%sw%" == "ON"\nscalar s_e2 /1/;\n$endif.t2\n$ifthenE.t3 1==2\nscalar s_f1 /1/;\n$elseife.t3 2==2\nscalar s_f2 /1/;\n$endif.t3\n$ifThen set nothing\nscalar s_m1 /1/;\n$elseIf set sw\nscalar s_m2 /1/;\n$else\nscalar s_m3 /1/;\n$endIf\nscalar s_post /1/;\n',
     's_pre:d4 s_a1:uc6,5,9 s_a2:uc8,5,9 s_b1:uc11,10,14 s_b2:uc13,10,14 s_c1:uc16,15,19 s_c2:uc18,15,19 s_d1:uc21,20,26 s_d2:uc23,20,26 s_d3:uc25,20,26 s_e1:uc28,27,31 s_e2:uc30,27,31 s_f1:uc33,32,36 s_f2:uc35,32,36 s_m1:uc38,37,43 s_m2:uc40,37,43 s_m3:uc42,37,43 s_post:d44'),
    ('f_B_nested', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\n$ifthen set nothing\n$ifthen 1 == 1\nscalar s_n1 /1/;\n$endif\nscalar s_n2 /1/;\n$else\n$iftheni a == A\nscalar s_n3 /1/;\n$else\nscalar s_n5 /1/;\n$endif\nscalar s_n6 /1/;\n$endif\nscalar s_n4 /1/;\n$iftheni x == y\nscalar s_n7 /1/;\n$ifthen 1 == 1\nscalar s_n8 /1/;\n$endif\nscalar s_n9 /1/;\n$endif\nscalar s_n10 /1/;\n',
     's_n1:uc5,4,6 s_n2:uc7,3,15 s_n3:uc10,9,13 s_n5:uc12,9,13 s_n6:uc14,3,15 s_n4:d16 s_n7:uc18,17,23 s_n8:uc20,19,21 s_n9:uc22,17,23 s_n10:d24'),
    ('f_C_goto', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\n$goto skip1\nscalar s_g1 /1/;\n$label skip1\nscalar s_g2 /1/;\n$if not set nothing $goto skip2\nscalar s_g3 /1/;\n$label skip2\n$if set nothing $goto skip3\nscalar s_g4 /1/;\n$label skip3\n$setglobal lab skip4\n$goto %lab%\nscalar s_g5 /1/;\n$label skip4\nscalar s_g6 /1/;\n$ifi "a" == "A" $goto skip5\nscalar s_g7 /1/;\n$label skip5\n$ife 1>0 $goto skip6\nscalar s_g8 /1/;\n$label skip6\n$Goto SKIP7\nscalar s_g9 /1/;\n$Label skip7\nscalar s_g10 /1/;\n',
     's_g1:uc4,3,5 s_g2:d6 s_g3:uc8,7,9 s_g4:uc11,10,12 s_g5:uc15,14,16 s_g6:d17 s_g7:uc19,18,20 s_g8:uc22,21,23 s_g9:uc25,24,26 s_g10:d27'),
    ('f_D_goto_var_two_branches', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\n$setglobal sw on\n$ifthen "%sw%" == "on"\n$setglobal lab far\n$else\n$setglobal lab near\n$endif\n$goto %lab%\nscalar s_h1 /1/;\n$label near\nscalar s_h2 /1/;\n$label far\nscalar s_h3 /1/;\n',
     's_h1:uc10,9 s_h2:uc12,9 s_h3:d14'),
    ('f_E_goto_var_conditional_set', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\n$setglobal lab near\n$if not set nothing $setglobal lab far\n$goto %lab%\nscalar s_i1 /1/;\n$label near\nscalar s_i2 /1/;\n$label far\nscalar s_i3 /1/;\n',
     's_i1:uc6,5 s_i2:uc8,5 s_i3:d10'),
    ('f_F_goto_var_scope', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\n$set lab far2\n$setglobal lab near2\n$goto %lab%\nscalar s_j1 /1/;\n$label near2\nscalar s_j2 /1/;\n$label far2\nscalar s_j3 /1/;\n',
     's_j1:uc6,5 s_j2:uc8,5 s_j3:d10'),
    ('f_G_goto_eval', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\n$eval n 1+1\n$goto lab%n%\nscalar s_k1 /1/;\n$label lab1\nscalar s_k2 /1/;\n$label lab2\nscalar s_k3 /1/;\n',
     's_k1:uc5,4 s_k2:uc7,4 s_k3:d9'),
    ('f_H_exit', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\nscalar s_x1 /1/;\n$if set nothing $exit\nscalar s_x2 /1/;\n$exit\nscalar s_x3 /1/;\n',
     's_x1:d3 s_x2:uc5,4 s_x3:uc7,4'),
    ('f_H_stop', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\nscalar s_y1 /1/;\n$stop\nscalar s_y2 /1/;\n',
     's_y1:d3 s_y2:uc5,4'),
    ('f_H_terminate', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\nscalar s_z1 /1/;\n$terminate\nscalar s_z2 /1/;\n',
     's_z1:d3 s_z2:uc5,4'),
    ('f_I_if_oneline', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\n$if set nothing scalar s_o1 /1/;\n$if not set nothing scalar s_o2 /1/;\n$ifi "a" == "A" parameter p_o3(*);\n$ife 1>2 parameter p_o4(*);\nscalar s_o5 /1/;\n',
     's_o1:ud3 s_o2:ud4 p_o3:ud5 p_o4:ud6 s_o5:d7'),
    ('f_J_goto_out_of_ifthen', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\n$ifthen 1 == 1\n$goto out1\nscalar s_q1 /1/;\n$endif\nscalar s_q2 /1/;\n$label out1\nscalar s_q3 /1/;\n',
     's_q1:uc5,3,6 s_q2:uc7,4,8 s_q3:d9'),
    ('f_K_ontext_in_skipped_branch', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\n$ifthen set nothing\n$ontext\n$endif\nscalar s_r1 /1/;\n$offtext\nscalar s_r2 /1/;\n',
     's_r1:n s_r2:uc8,3'),
    ('f_L_goto_setenv_cmd', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\n$if set RESTARTPOINT $goto %RESTARTPOINT%\nscalar s_s1 /1/;\n$label point1\nscalar s_s2 /1/;\n',
     's_s1:d4 s_s2:d6'),
    ('f_M_goto_backward_label_dup', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\n$label here\nscalar s_t0 /1/;\n$goto here2\nscalar s_t1 /1/;\n$label here2\nscalar s_t2 /1/;\n',
     's_t0:d4 s_t1:uc6,5,7 s_t2:d8'),
    ('f_N_ifthen_space_and_case', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\n$IFTHEN.a set nothing\nscalar s_u1 /1/;\n$ENDIF.a\n$IfThenI.b "x" == "X"\nscalar s_u2 /1/;\n$Else.b\nscalar s_u3 /1/;\n$EndIf.b\nscalar s_u4 /1/;\n',
     's_u1:uc4,3,5 s_u2:uc7,6,10 s_u3:uc9,6,10 s_u4:d11'),
    ('f_O_elseif_no_ifthen_variants', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\n$setglobal sw b\n$ifthen "%sw%" == "a"\nscalar s_v1 /1/;\n$elseifi "%sw%" == "B"\nscalar s_v2 /1/;\n$elseife 1==1\nscalar s_v3 /1/;\n$else\nscalar s_v4 /1/;\n$endif\nscalar s_v5 /1/;\n',
     's_v1:uc5,4,12 s_v2:uc7,4,12 s_v3:uc9,4,12 s_v4:uc11,4,12 s_v5:d13'),
    ('f_P_comment_char', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\nscalar s_w0 /1/;\n$comment #\n# scalar s_w1 /1/;\nscalar s_w2 /1/;\n',
     's_w0:d3 s_w1:n s_w2:d6'),
    ('f_Q_macro_in_branch', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\n$iftheni "a" == "b"\n$macro m_q1(x) (x+1)\nscalar s_q11 /1/;\n$endif\n$ifthen "a" == "b"\n$macro m_q2(x) (x+1)\n$endif\n$macro m_q3(x) (x+2)\nscalar s_q12 /1/;\n',
     'm_q1:uc4,3,6 s_q11:uc5,3,6 m_q2:uc8,7,9 m_q3:d10 s_q12:d11'),
    ('f_R_goto_two_ifs', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\n$if not set a $if not set b $goto r1\nscalar s_r11 /1/;\n$label r1\nscalar s_r12 /1/;\n',
     's_r11:uc4,3,5 s_r12:d6'),
    ('f_S_dollar_decl_block', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\n$if not set nothing scalars\ns_ss1 "x" /1/\n;\nset i_s / a, b /;\n$if not set nothing parameter\np_ss2(i_s) "y";\nscalar s_ss3 /1/;\n',
     's_ss1:ud3 i_s:d6 p_ss2:ud7 s_ss3:d9'),
    ('f_T_if_ontext', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\nscalar s_t10 /1/;\n$if not set nothing $ontext\nscalar s_t11 /1/;\n$offtext\nscalar s_t12 /1/;\n$if set nothing $ontext\nscalar s_t13 /1/;\n$if set nothing $offtext\nscalar s_t14 /1/;\n',
     's_t10:d3 s_t11:uc5,4,6 s_t12:d7 s_t13:uc9,8 s_t14:uc11,8'),
    ('f_U_if_macro', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\n$if not set nothing $macro m_u1(x) (x+1)\n$if set nothing $macro m_u2(x) (x+1)\nscalar s_u10 /1/;\n',
     'm_u1:ud3 m_u2:ud4 s_u10:d5'),
    ('f_V_dollar_char', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\nscalar s_v10 /1/;\n$dollar #\n#ifthen set nothing\nscalar s_v11 /1/;\n#endif\nscalar s_v12 /1/;\n',
     's_v10:d3 s_v11:uD4 s_v12:uD4'),
    ('f_W_exit_in_untaken_branch', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\n$ifthen set nothing\n$exit\n$endif\nscalar s_w10 /1/;\n',
     's_w10:uc6,4'),
    ('f_X_goto_in_untaken_branch', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\n$ifthen set nothing\n$goto far\n$endif\nscalar s_x10 /1/;\n$label far\nscalar s_x11 /1/;\n',
     's_x10:uc6,4,7 s_x11:d8'),
    ('f_Y_ifthen_e_untagged_nested_in_plain', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\n$ifthen 1 == 1\nscalar s_y10 /1/;\n$ifthene 1>2\nscalar s_y11 /1/;\n$endif\nscalar s_y12 /1/;\n$endif\nscalar s_y13 /1/;\n',
     's_y10:uc4,3,9 s_y11:uc6,5,7 s_y12:uc8,3,9 s_y13:d10'),
    ('f_Z_setglobal_inside_untaken_then_goto', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\n$setglobal lab far\n$ifthen set nothing\n$setglobal lab near\n$endif\n$goto %lab%\nscalar s_z10 /1/;\n$label near\nscalar s_z11 /1/;\n$label far\nscalar s_z12 /1/;\n',
     's_z10:uc8,7 s_z11:uc10,7 s_z12:d12'),
    ('f_ZA_decl_forms', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\nsets\n  i_s "first set" / a "a text", b, c /\n  j_s(i_s) subset , k_s(i_s) another\n;\nalias (i_s, i2_s), (j_s, j2_s);\nsingleton set one_s(i_s) / a /;\nscalars s_d1 "x, y" / 1 /, s_d2 / 2 /\n  s_d3 text here / 3 /;\nparameters\n  p_d1(i_s) "text" / a 1, b 2 /\n  p_d2(i_s,i2_s) some text (unit)\n  p_d3\n;\ntable p_t1(i_s,i2_s) a table\n     a   b\na    1   2\nb    3   4\n;\nfree variable v_d1(i_s); positive variables v_d2, v_d3(i_s) text;\nvariable v_d1;\nequations e_d1 "eq one", e_d2(i_s);\ne_d1.. sum(i_s, v_d1(i_s)) =e= 1;\ne_d2(i_s).. v_d3(i_s) =l= p_d1(i_s);\nmodel m_d1 / all /;\nmodel m_d2 "second" / e_d1, e_d2 /;\nfile f_d1 / "x.txt" /;\nacronym a_d1, a_d2;\nset l_s / l1*l3 /; parameter p_d4(l_s) / l1 1 /;\n',
     'i_s:d4 j_s:d5 k_s:d5m i2_s:d7 j2_s:d7 one_s:d8 s_d1:d9 s_d2:d9m s_d3:d10 p_d1:d12 p_d2:d13 p_d3:d14 p_t1:d16 v_d1:d21 v_d2:d21 v_d3:d21 e_d1:d23 e_d2:d23m m_d1:d26 m_d2:d27 f_d1:d28 a_d1:d29 a_d2:d29 l_s:d30 p_d4:d30'),
    ('f_ZB_iftheni_inside_plain_untaken', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\n$ifthen set nothing\n$iftheni "a" == "A"\nscalar s_zb1 /1/;\n$endif\nscalar s_zb2 /1/;\n$endif\nscalar s_zb3 /1/;\n',
     's_zb1:uc5,4,6 s_zb2:uc7,3,8 s_zb3:d9'),
    ('f_ZC_real_magpie_style', '* #### CODE MERGED WITH FUNCTION gms::singleGAMSfile ####\n\n$setglobal c_x  off\nsets i_s / a, b /;\n$ifthenI "%c_x%" == "on"\nparameter p_zc1(i_s) only when on;\n$else\nparameter p_zc2(i_s) only when off;\n$endif\nscalar s_zc3 /1/;\n',
     'i_s:d4 p_zc1:uc6,5,9 p_zc2:uc8,5,9 s_zc3:d10'),
]


def self_test_locate_cc() -> list[tuple[str, bool]]:
    """Every constructed conditional-compilation and declaration case of the two round-3 audits (CC_CASES), read by
    Decls: the verdict of every name as pinned, each `declared` at the line GAMS declares it, no `no declaration line
    found` where GAMS declares one (GAMS 51.4, `a=c rf=`, was the truth when the table was made)."""
    bad = []
    for cid, text, want in CC_CASES:
        full = text_lines(text)
        dec = Decls(full)
        for item in want.split():
            nm, exp = item.split(":", 1)
            w = re.compile(rf"(?<![\w]){re.escape(nm)}(?![\w])", re.I)
            v, ls, note = dec.classify(nm, [n for n, ln in enumerate(full, 1) if w.search(ln)])
            code = next((c for c, k in (("o", "end-of-line"), ("D", "$dollar"), ("c", "conditional compilation"),
                                        ("d", "dollar-control line"), ("m", "after a comma"), ("r", "reads like"),
                                        ("s", "scalar statement"), ("e", "lists it"), ("w", "$setglobal")) if k in note),
                        "")
            got = ({"declared": "d", "unsure": "u", "none": "n"}[v] + (str(ls[0]) if v == "declared" else "")
                   + (code + ",".join(re.findall(r"full\.gms:(\d+)", note)) if v != "declared" or note else ""))
            if got != exp:
                bad.append(f"{cid} {nm}: {got} (pinned {exp})")
    if bad:
        print("R13 verdicts that differ:", bad[:12], file=sys.stderr)
    return [("R13 --locate: every constructed case of the two round-3 audits (95 full.gms texts, 283 names: $ifthen,"
             " $iftheni and $ifthene with tags, nesting, $goto to literal and %name% labels set once, twice, under a $if or in a"
             " skipped span, $exit, $stop, $terminate and $abort with suffixes, a block a $if opens, a $if line that"
             " declares or opens a declaration, $dollar, names after a comma) is read as pinned: no `declared` where"
             " GAMS compiled no such declaration, no `no declaration line found` where it did",
             not bad and sum(len(w.split()) for _, _, w in CC_CASES) == 283)]


def self_test_locate_r4(td: Path, env: dict, envp: dict, loc, runs) -> list[tuple[str, bool]]:
    """--locate, fix round 4: conditional compilation printed, the root model file's first line and spelling, data
    folders, the not-established spans, a held resume after a stopped comparison, a labelled file whose committed text
    cannot be filtered, includes nested without end. Each fails on e3dda24 or kills a mutant of the rule it names."""
    checks: list[tuple[str, bool]] = self_test_locate_cc()
    count = [0]

    def mini(files: dict, run: dict | None = None, changed: tuple = (), model: str = "main.gms", rev: str | None = "",
             after: dict | None = None, setup=None) -> tuple[Path, Path, list[str]]:
        """A repository of `files`, committed (rev "": that commit; None: no commit recorded; else this one), then
        `after` written to its checkout, and a run whose full.gms expands `run` over `files` from the model file."""
        count[0] += 1
        d = td / f"r4_{count[0]}"
        root, rd = d / "magpie", d / "run"
        for f, t in files.items():
            (root / f).parent.mkdir(parents=True, exist_ok=True)
            (root / f).write_text("".join(x + "\n" for x in t), encoding="utf-8")
        (root / "modules").mkdir(parents=True, exist_ok=True)

        def gx(*a: str) -> str:
            return subprocess.run(["git", "-C", str(root), "-c", "commit.gpgsign=false", *a], check=True,
                                  capture_output=True, text=True, env=env).stdout.strip()
        subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True, capture_output=True, env=env)
        if setup:
            setup(gx, "before")
        gx("add", "-A")
        gx("commit", "-qm", "run commit")
        sha = gx("rev-parse", "HEAD")
        if setup:
            setup(gx, "after")
        for f, t in (after or {}).items():
            (root / f).write_text("".join(x + "\n" for x in t), encoding="utf-8")
        text = {**files, **(run or {})}
        full = [MERGED, ""]

        def expand(p: str, depth: int = 0) -> None:
            for t in text[p]:
                m = INCLUDE_PATH.match(t)
                if m and depth < 150:
                    full.append("*" + t + " DONE!")
                    expand(m.group(1), depth + 1)
                elif not m:
                    full.append(t)
        expand(model)
        rd.mkdir(parents=True)
        (rd / "full.gms").write_text("".join(x + "\n" for x in full), encoding="utf-8")
        (rd / "config.yml").write_text(f"model: {model}\ntitle: r4\n", encoding="utf-8")
        (rd / "runstatistics.rda").write_bytes(b"")
        st = "status\tOn branch main\n" + ("status\tChanges not staged for commit:\n"
                                          + "".join(f"status\t\tmodified:   {c}\n" for c in changed) if changed
                                          else "status\tnothing to commit, working tree clean\n")
        (rd / "runstatistics.rda.txt").write_text(("" if rev is None else f"revision\t{rev or sha}\n") + st,
                                                  encoding="utf-8")
        return root, rd, full

    def go(fx: tuple, *names: str) -> dict[str, str]:
        r = subprocess.run([sys.executable, str(HERE), "--magpie-root", str(fx[0]), "--locate", str(fx[1]), *names],
                           capture_output=True, text=True, env=envp)
        SEEN_LOCATE.append(r.stdout)
        o = r.stdout.splitlines()
        return ({k: next((x for x in o if x.startswith(f"  {k}:")), "") for k in names}
                | {"": r.stdout, "rc": str(r.returncode), "err": r.stderr})

    # conditional compilation as printed (GAMS 51.4 compiles this text: it declares i, s_live, s_i2, p_stray, due4
    # and z_u at its second declaration, and none of p_dead, p_txt, s_i1, s_after; m_u1 and s_ss1 come from $if lines)
    cc = ["* main r4 cc", "$if set RESTARTPOINT $goto %RESTARTPOINT%", "set i / a, b /;", "$setglobal c_skip  skipblock",
          "$goto %c_skip%", "parameter p_dead(i) never compiled;", "$label skipblock",
          "$if not set c_extra $ontext", "parameter p_txt(i) in a conditional comment;", "$offtext",
          "$if not set nothing $macro m_u1(x) (x+1)", "$if not set nothing scalars", 's_ss1 "x" / 1 /', ";",
          "$setglobal lab near", "$if not set nothing $setglobal lab far", "$goto %lab%", "scalar s_i1 / 1 /;",
          "$label near", "scalar s_i2 / 1 /;", "$label far", "scalar s_live / 1 /;",
          "parameter p_stray(i) a text, due4 to x;", "$if set c_x parameter z_u(i) maybe;",
          "parameter z_u(i) declared later;", "$stop.noError", "scalar s_after / 1 /;"]
    r = go(mini({"main.gms": cc}), "p_dead", "p_txt", "m_u1", "s_ss1", "s_i1", "s_i2", "s_live", "due4", "z_u",
           "s_after")
    ab = go(mini({"main.gms": ["* main r4 abort", "set i / a /;", "parameter p_and(i) a text, and more;",
                               '$if set nothing $abort "never"', "scalar s_ab / 1 /;", "$exit.noError", "$terminate"]}),
            "s_ab", "i", "and")
    dl = go(mini({"main.gms": ["* main r4 dollar", "scalar s_v10 / 1 /;", "$dollar #", "#ifthen set nothing",
                               "scalar s_v11 / 1 /;", "#endif", "#macro m_v(x) x"]}), "s_v10", "s_v11", "m_v")
    cm = go(mini({"main.gms": ["* main r4 cond table", "set t / y1 /;",
                               '$if "%c12_x%" == "coupling" parameter f12_x(t) a rate (% per yr)',
                               '$if "%c12_x%" == "coupling" /', '$if "%c12_x%" == "coupling" y1 1',
                               '$if "%c12_x%" == "coupling" /', '$if "%c12_x%" == "coupling" ;',
                               "parameter p12_after(t) declared after it;"]}), "f12_x", "p12_after")
    sk = text_lines("$ifthen set nothing\n$setglobal lab near\n$endif\n$goto %lab%\nscalar s_a /1/;\n$label near\n"
                    "scalar s_b /1/;\n$label far\nscalar s_c /1/;\n")
    skd = Decls(sk)
    skv = {nm: skd.classify(nm, [n for n, ln in enumerate(sk, 1) if nm in ln]) for nm in ("s_b", "s_c")}
    ci = "is inside conditional compilation"
    checks.append(("R14 --locate: the forms of conditional compilation round 3 left out, as printed: a $goto %name% whose"
                   " name the text sets once or under a $if, a $ontext a $if opens, $stop.noError, $abort under a $if,"
                   " a $macro and a declaration statement a $if line opens, $dollar; a name after a comma declared there"
                   " (a GAMS reserved word there is not checked); a statement whose every line repeats the $if"
                   " condition ends at its own ;, and a $goto %name% set only inside a skipped span goes up to any"
                   " $label",
                   f"p_dead: declaration not checked (full.gms:8 {ci}: after $goto at full.gms:7, before its $label at"
                   " full.gms:9);" in r["p_dead"]
                   and f"p_txt: declaration not checked (full.gms:11 {ci}: between a conditional $ontext at full.gms:10"
                       " and its $offtext at full.gms:12);" in r["p_txt"]
                   and "m_u1: declaration not checked (full.gms:13 is a dollar-control line that may declare it);"
                       in r["m_u1"]
                   and "s_ss1: declaration not checked (full.gms:14 is a dollar-control line that may declare it);"
                       in r["s_ss1"]
                   and f"s_i1: declaration not checked (full.gms:20 {ci}: after $goto at full.gms:19, up to a $label it"
                       " may name);" in r["s_i1"]
                   and f"s_i2: declaration not checked (full.gms:22 {ci}: after $goto at full.gms:19, up to a $label"
                       in r["s_i2"]
                   and "s_live: declared full.gms:24;" in r["s_live"]
                   and "due4: declared full.gms:25 (after a comma in a declaration's text, which GAMS reads as a new"
                       " name);" in r["due4"]
                   and "z_u: declaration not checked (full.gms:26 is a dollar-control line that may declare it);"
                       in r["z_u"]
                   and f"s_after: declaration not checked (full.gms:29 {ci}: after $stop at full.gms:28);" in r["s_after"]
                   and f"s_ab: declaration not checked (full.gms:7 {ci}: after $abort at full.gms:6);" in ab["s_ab"]
                   and "i: declared full.gms:4;" in ab["i"]
                   and "and: declaration not checked (full.gms:5 has it after a comma in a declaration's text, which GAMS"
                       " reads as a new name);" in ab["and"]
                   and "s_v10: declared full.gms:4;" in dl["s_v10"]
                   and "s_v11: declaration not checked (full.gms:5 changes the dollar-control character ($dollar), which"
                       " this reader does not follow);" in dl["s_v11"]
                   and "m_v: declaration not checked (full.gms:5 changes the dollar-control character" in dl["m_v"]
                   and "f12_x: declaration not checked (full.gms:5 is a dollar-control line that may declare it);"
                       in cm["f12_x"] and "p12_after: declared full.gms:10;" in cm["p12_after"]
                   and skv["s_b"] == ("unsure", [7], "full.gms:7 is inside conditional compilation: after $goto at"
                                                     " full.gms:4, up to a $label it may name")
                   and skv["s_c"] == ("declared", [9], "")))
    # the root model file's first line, with its commit not held or not known, and spelled in upper case; empty
    rf = {"main.gms": ["* main r4 root", '$include "./core/c.gms"', "* main end"], "core/c.gms": ["set i / a /;"]}
    gone, unk = go(mini(rf, rev="e" * 40), "main.gms"), go(mini(rf, rev=None), "main.gms")
    up = go(mini({**rf, "standalone/MAIN.GMS": rf["main.gms"]}, model="standalone/MAIN.GMS"), "standalone/MAIN.GMS",
            "i")
    upc = go(mini({**rf, "standalone/MAIN.GMS": rf["main.gms"]}, {"standalone/MAIN.GMS": rf["main.gms"] + ["s_new = 1;"]},
                  ("standalone/MAIN.GMS",), model="standalone/MAIN.GMS"), "s_new")
    em = go(mini({"main.gms": []}), "main.gms")
    checks.append(("R15 --locate: the root model file starts at full.gms:3 (after gms::singleGAMSfile's two header"
                   " lines) also where its committed text is not known or it is empty at the commit; a root spelled"
                   " .GMS is a model file, never a data file at full.gms:0",
                   "main.gms: starts at full.gms:3 (its end is not known: the run's commit is not held here); name"
                   " beside: no; cite alone: no" in gone["main.gms"]
                   and "main.gms: starts at full.gms:3 (its end is not known: the run's commit is unknown); name beside:"
                       " no" in unk["main.gms"]
                   and up["standalone/MAIN.GMS"].startswith("  standalone/MAIN.GMS: full.gms:3-4, 6; a file the start"
                                                            " scripts rewrite: cite full.gms;")
                   and "full.gms:0" not in up[""] and "data file" not in up["standalone/MAIN.GMS"]
                   and "5 (core/c.gms:1)" in up["i"]
                   and "7 (not in the committed code); not in the committed code: from a data file or a file changed at"
                       " the run's start (changed at the start and included above full.gms:7, nearest first:"
                       " standalone/MAIN.GMS)" in upc["s_new"]
                   and "main.gms: starts at full.gms:3 with no lines of its own (empty at the run's commit)"
                       in em["main.gms"]))
    # a data folder, and a module listing with its data file
    h = loc(runs["held"], "modules/10_land/input", "10_land/input", "10_land").stdout
    hl = h.splitlines()
    checks.append(("R16 --locate: a folder of data files the run included lists each at its include marker, never 'no"
                   " included file'; a module listing lists its data files after its .gms files",
                   sum(x == "  modules/10_land/input/f10_tab.cs3: included at full.gms:13 (its include marker); data"
                       " file: its end is not established; name beside: no; cite alone: no" for x in hl) == 3
                   and "no included file" not in h
                   and hl.index("  modules/10_land/input/f10_tab.cs3: included at full.gms:13 (its include marker); data"
                                " file: its end is not established; name beside: no; cite alone: no", 3) >
                       max(i for i, x in enumerate(hl) if x.startswith("  modules/10_land/r1/"))))
    # a line moved from an including file into the file it includes, which also changed its first line (its comparison
    # stops there): the including file's next line found later is not taken as its own (Opus round 3, m1)
    P_, C_ = "modules/10_a/r/realization.gms", "modules/10_a/r/c.gms"
    mv = go(mini({"main.gms": ["* main", f'$include "./{P_}"', "* main end"],
                  P_: ["* p head", f'$include "./{C_}"', "p_next = 1;", "* p tail"], C_: ["c1 = 1;"]},
                 {P_: ["* p head", f'$include "./{C_}"', "* p tail"], C_: ["c_new = 0;", "c1 = 1;", "p_next = 1;"]},
                 (P_, C_)), P_, C_, "p_next")
    nk = go(mini({"main.gms": ["* main", f'$include "./{P_}"', "* main end"],
                  P_: ["* p head", f'$include "./{C_}"', "p_next = 1;", "* p tail"]},
                 {P_: ["* p head", f'$include "./{C_}"', "* p tail"], C_: ["c1 = 1;", "p_next = 1;"]}, (P_,)), P_,
            "p_next")
    checks.append(("R17 --locate: after a file it includes whose comparison stopped, or whose committed text is not"
                   " known (new at the run's start), its including file changed at the start, the including file's next"
                   " lines found later are held (not established), never a bare file:line",
                   "9 (only in modules/10_a/r/realization.gms:3, not confirmed here)" in mv["p_next"]
                   and f"{P_}: full.gms:5-6; not confirmed (where it resumes after a file it includes is not established);"
                       " changed at the run's start; full.gms lines 7 to 10 (after a file it includes, before its own next"
                       " line found) not established" in mv[P_]
                   and "full.gms lines 7 to 10 (between its last line found and its including file's next line) not"
                       " established" in mv[C_]
                   and "8 (only in modules/10_a/r/realization.gms:3, not confirmed here)" in nk["p_next"]
                   and "full.gms lines 7 to 9 (after a file it includes, before its own next line found) not established"
                       in nk[P_]))
    # a labelled file whose committed text cannot be read as the content test reads it (a failing smudge filter)

    def badfilter(gx, when: str) -> None:
        if when == "before":
            gx("config", "filter.bad.clean", "cat")
        else:
            gx("config", "filter.bad.smudge", "false")
            gx("config", "filter.bad.required", "true")
    sp = "modules/25_unr/u1/special.gms"
    fl = go(mini({"main.gms": ["* main", f'$include "./{sp}"', "* main end"],
                  sp: ["* special header", "scalar s25_x a scalar / 1 /;", "s25_x = 2;"],
                  ".gitattributes": [f"{sp} filter=bad"]}, after={sp: ["* special header", "s25_x = 2;",
                                                                        "scalar s25_x a scalar / 1 /;"]},
                setup=badfilter), "s25_x")
    checks.append(("R18 --locate: a symbol whose labels name a file whose committed text cannot be read as the content"
                   " test reads it says that whether this checkout changed the file since is not known",
                   "6 (modules/25_unr/u1/special.gms:2), 7 (modules/25_unr/u1/special.gms:3); whether this checkout"
                   " changed modules/25_unr/u1/special.gms since is not known" in fl["s25_x"]))
    # a file that includes itself (full.gms nests it 150 deep)
    sf = go(mini({"main.gms": ["* main", '$include "./a.gms"'], "a.gms": ['$include "./a.gms"', "x = 1;"]}), "x",
            "a.gms")
    checks.append(("R19 --locate: includes nested deeper than the comparison follows (a file that includes itself)"
                   " give a clean message and the rule, exit 0, no traceback",
                   sf["rc"] == "0" and "Traceback" not in sf["err"] and "its includes nest more than 100 deep at"
                   " full.gms:" in sf[""] and "this tool compares nothing in it; cite full.gms:N alone" in sf[""]
                   and sf[""].rstrip().endswith(LOCATE_RULE)))
    checks.extend(self_test_locate_prose())
    return checks


def flat_text(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def self_test_locate_prose() -> list[tuple[str, bool]]:
    """The citation rule is stated word for word (wrapping aside) in the rule line, the usage text,
    rules/run_provenance.md and the hub's --locate paragraph; the hub's fallback for a run --locate did not cover does
    not lean on --locate; every phrase --locate printed in the self-test is one PHRASES lists, and every listed phrase
    that bears on a citation is defined in rules/run_provenance.md."""
    checks: list[tuple[str, bool]] = []
    texts = {}
    for k, f in (("provenance", REPO / "rules" / "run_provenance.md"), ("hub", REPO / "AGENT.md")):
        texts[k] = flat_text(f.read_text(encoding="utf-8")) if f.is_file() else ""
    texts["usage"] = flat_text(__doc__ or "")
    rule = flat_text(LOCATE_RULE_TEXT)
    hub = texts["hub"]
    fall = hub.split("by its rule line alone", 1)[-1].split("otherwise give the `full.gms` line alone", 1)[0]
    checks.append(("P1 --locate: the citation rule is stated word for word in the rule line, the usage text,"
                   " rules/run_provenance.md and the hub's --locate paragraph (a self-test fails when one drifts)",
                   LOCATE_RULE == "rule: " + LOCATE_RULE_TEXT and all(rule in texts[k] for k in ("usage", "provenance",
                                                                                                "hub"))
                   and "Its last line is the citation rule: " + rule in hub))
    checks.append(("P2 the hub: the cite-alone test names --locate's `cite alone: yes` where it ran; its fallback for a"
                   " run --locate did not cover does not refer to --locate",
                   "where you ran `--locate` on the run, its line says `cite alone: yes`" in hub
                   and "by its rule line alone" in hub and "--locate" not in fall and "`input.gms` line" in fall))
    prov = texts["provenance"]
    undefined = sorted(k for k in {k for ks, _ in PHRASES for k in ks} | {k for k, _ in LABELS}
                       if flat_text(k) not in prov)
    seen, nlab, unknown = 0, 0, []
    pats = [(k, re.compile(rx)) for k, rx in PHRASES]
    labs = [re.compile(rx) for _, rx in LABELS]
    for out in SEEN_LOCATE:
        for ln in re.sub(r"\n    ", " ", out).splitlines():      # a line --all wrapped, joined again
            if not ln.startswith("  ") or ln.startswith("    "):
                continue
            body = ln[2:].split(": ", 1)[1] if ": " in ln[2:] else ""
            for seg in segments(body):
                seen += 1
                hit = next((rx for _, rx in pats if rx.fullmatch(seg)), None)
                if hit is None:
                    unknown.append(seg)
                    continue
                for lab in re.findall(r"\d+ \(((?:[^()]|\([^()]*\))*)\)", seg) if seg[:1].isdigit() else []:
                    nlab += 1
                    if not any(x.fullmatch(lab) for x in labs):
                        unknown.append("label: " + lab)
    rtext = flat_text(LOCATE_RULE_TEXT)
    spans = [m.group(0) for out in SEEN_LOCATE for m in re.finditer(r"full\.gms:\d+(?:-\d+)?(?:, \d+(?:-\d+)?)*"
                                                                    r" \((?:between its last line found|after a file it"
                                                                    r" includes, before)", out)]
    checks.append(("P4 --locate: what the definitions say, not only that they are there: the offset is the full.gms line"
                   " minus K; conditional compilation is lines GAMS may not have compiled, every reason the tool prints"
                   " named; the header's `held here`, `not held here` and unknown commit; the hub never cites main.gms,"
                   " an input.gms or a file changed at the start alone; the usage text names acronym and file"
                   " statements; the limits of the text name labels as well as ranges; the rule names the file's own"
                   " lines (the list that follows its name) and the 'at the"
                   " run's commit' cue for that route, and no line prints a not-established span as a full.gms:a-b range",
                   "its line is the full.gms line minus K." in prov
                   and "The lines in its range, and the `file:line` labels, are its own as far as the text can tell."
                       in prov
                   and "`is inside conditional compilation`: the line is one GAMS may not have compiled:" in prov
                   and all(x in prov for x in ("between `$ifthen` and its `$endif` (or after a `$ifthen` that has none)",
                                               "`$ontext`, `$onecho`, `$onput` or `$onembeddedcode` that a `$if`"
                                               " condition opens", "or up to a `$label` it may name",
                                               "after `$exit`, `$stop`, `$terminate` or `$abort`",
                                               "`changes the dollar-control character ($dollar)`", "`held here`",
                                               "`not held here`", "`the run's commit is unknown: ...`"))
                   and "never for `main.gms`, an `input.gms` or a file the run had changed at its start: cite those in"
                       " the run's `full.gms`" in hub
                   and "a sets, parameters, scalars, variables, equations, acronym, file, table, model or alias"
                       " statement" in texts["usage"]
                   and "or the line lies in the file's own lines, the `full.gms:a-b, ...` list that follows its name on"
                       " a line that says `name beside: yes`" in rtext
                   and "say \"at the run's commit\" where that line says the file changed or was deleted since" in rtext
                   and not spans and len(SEEN_LOCATE) > 50))
    if spans:
        print("P4 not-established spans printed as ranges:", spans[:5], file=sys.stderr)
    checks.append(("P3 --locate: every phrase printed in this self-test is one PHRASES lists (no undefined phrase), and"
                   " each listed phrase that bears on a citation is defined in rules/run_provenance.md",
                   seen > 500 and nlab > 200 and not unknown and not undefined))
    if unknown or undefined:
        print("P3 undefined phrases:", sorted(set(unknown))[:12], "not in run_provenance.md:", undefined[:12],
              f"({seen} parts, {nlab} labels read)", file=sys.stderr)
    return checks


def segments(body: str) -> list[str]:
    """A --locate line's parts, split at '; ' outside parentheses."""
    out, depth, cur = [], 0, ""
    i = 0
    while i < len(body):
        c = body[i]
        depth += c == "("
        depth -= c == ")"
        if c == ";" and depth == 0 and body[i + 1:i + 2] == " ":
            out.append(cur)
            cur = ""
            i += 2
            continue
        cur += c
        i += 1
    out.append(cur)
    return out


def self_test() -> int:
    checks = []
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "magpie"
        (root / "modules").mkdir(parents=True)
        (root / "main.gms").write_text("* m\n")
        (root / "input").mkdir()
        (root / "input" / "renv.lock").write_text(json.dumps({"Packages": {
            "mrcommons": {"Version": "1.70.0", "RemoteSha": "a" * 40},
            "madrat": {"Version": "3.36.4"},
            "mrland": {"Version": "0.80.0", "RemoteSha": "c" * 40},
            "mrwater": {"Version": "1.0.0"},
            "magpie4": {"Version": "2.76.4", "RemoteSha": "b" * 40}}}))
        lib = root / "renv" / "library" / "macos" / "R-4.5" / "arch" / "magpie4"
        lib.mkdir(parents=True)
        (lib / "DESCRIPTION").write_text("Package: magpie4\nVersion: 2.74.1\nRepository: https://example.org/r\n")
        run = root / "output" / "runA"
        run.mkdir(parents=True)
        (run / "renv.lock").write_text(json.dumps({"Packages": {"magpie4": {"Version": "2.70.0"}}}))
        cl = Path(td) / "clones"
        for name, ver in (("mrcommons", "1.66.5"), ("madrat", "3.36.4"), ("magpie4", "2.76.4")):
            (cl / name).mkdir(parents=True)
            (cl / name / "DESCRIPTION").write_text(f"Package: {name}\nVersion: {ver}\n")
        st = status(root, [cl], None)
        by = {r["package"]: r for r in st["rows"]}
        checks.append(("a preprocessing clone behind the input lockfile is a MISMATCH", by["mrcommons"]["verdict"] == "MISMATCH"))
        checks.append(("NEGATIVE CONTROL: a clone at the locked version matches", by["madrat"]["verdict"] == "match"))
        checks.append(("magpie4 is judged against the renv library, not the input lockfile: the clone equals the input "
                       "lock (2.76.4) and is still a MISMATCH with the library (2.74.1)",
                       by["magpie4"]["verdict"] == "MISMATCH" and by["magpie4"]["pin_version"] == "2.74.1"))
        st2 = status(root, [cl], run)
        checks.append(("with a run folder, magpie4 is judged against the run's own lockfile",
                       {r["package"]: r for r in st2["rows"]}["magpie4"]["pin_version"] == "2.70.0"))
        st3 = status(root, [Path(td) / "nowhere"], None)
        checks.append(("a missing clone is reported, not skipped",
                       [r["verdict"] for r in st3["rows"] if r["package"] == "magpie4"] == ["CLONE MISSING"]))
        checks.append(("the root locator walks up from a nested directory", find_magpie_root(run) == root))
        st4 = status(root, [cl], None, expected=("madrat", "mrland", "mrwater"))
        by4 = {r["package"]: r for r in st4["rows"]}
        checks.append(("an expected preprocessing package with no clone is a row, CLONE MISSING; one with a clone is judged as before",
                       by4.get("mrland", {}).get("verdict") == "CLONE MISSING" and by4.get("mrland", {}).get("axis") == "preprocessing"
                       and by4.get("madrat", {}).get("verdict") == "match" and st4["n"] == st["n"] + 1
                       and "mrwater" not in by4))   # pinned without a commit: the clone script skips it
        cli = [sys.executable, str(HERE)]
        no_tree = subprocess.run(cli + ["--magpie-root", str(Path(td) / "clones")], capture_output=True, text=True)
        no_run = subprocess.run(cli + ["--magpie-root", str(root), "--run", str(root / "output" / "nope")], capture_output=True, text=True)
        cmd_rows = subprocess.run(cli + ["--magpie-root", str(root), "--clones", str(Path(td) / "nowhere"), "--json", str(Path(td) / "j.json")],
                                  capture_output=True, text=True)
        checks.append(("--clones lists only the clones found (no expected list)", json.loads((Path(td) / "j.json").read_text())["n"] == 1))
        checks.append(("the command refuses a folder that is not a model tree, and a run folder that is not there (exit 2 each)",
                       no_tree.returncode == 2 and "no MAgPIE tree" in no_tree.stderr
                       and no_run.returncode == 2 and "no run folder" in no_run.stderr))
        fake_agent = Path(td) / "agent"
        (fake_agent / "preproc" / "scripts").mkdir(parents=True)
        (fake_agent / "preproc" / "scripts" / "clone_packages.py").write_text(
            'import sys\nPACKAGES = [\n    "madrat",  # comment\n    "mrland",\n]\nsys.exit(9)\n')
        checks.append(("the expected list is read from clone_packages.py without running it; a missing file gives none",
                       preprocessing_packages(fake_agent) == ["madrat", "mrland"] and preprocessing_packages(Path(td) / "none") == []))
        (fake_agent / "gen").mkdir(exist_ok=True)
        for name in ("pins.py", "agent_commands.py", "model_root.py"):
            (fake_agent / "gen" / name).write_text((HERE.parent / name).read_text(encoding="utf-8"), encoding="utf-8")
        subprocess.run([sys.executable, str(fake_agent / "gen" / "pins.py"), "--magpie-root", str(root), "--json", str(Path(td) / "d.json")],
                       capture_output=True, text=True)
        dpk = {r["package"] for r in json.loads((Path(td) / "d.json").read_text())["rows"]}
        checks.append(("without --clones, the expected list comes from clone_packages.py (in a repository with no clone caches): "
                       "a package pinned with a commit is a row, one pinned without is not",
                       dpk == {"magpie4", "mrland"}))
        rootB = Path(td) / "magpieB"
        (rootB / "modules").mkdir(parents=True)
        (rootB / "main.gms").write_text("* m\n")
        broken = rootB / "renv" / "library" / "macos" / "R-4.6" / "arch"
        broken.mkdir(parents=True)
        (broken / "magpie4").symlink_to(Path(td) / "cache" / "v5" / "magpie4" / "2.99.0" / "0123abcd" / "magpie4")
        got = library_package(rootB, "magpie4")
        goodB = Path(td) / "goodB"
        (goodB / "magpie4").mkdir(parents=True)
        (goodB / "magpie4" / "DESCRIPTION").write_text("Package: magpie4\nVersion: 2.99.0\n")
        stB = status(rootB, [goodB], None)
        outB = render(stB)
        checks.append(("a broken renv library link still yields its version, from the link target, but not where the"
                       " package came from: SOURCE UNKNOWN at the clone's version, said so in the row and the legend, exit"
                       " 1 (it used to be a match by version, its note printed nowhere)",
                       got.get("version") == "2.99.0" and got.get("unknown") == UNKNOWN_LINK
                       and stB["rows"][0]["verdict"] == "SOURCE UNKNOWN" and exit_code(stB) == 1
                       and "  SOURCE UNKNOWN magpie4        pin 2.99.0, of unknown source (active renv library of the"
                       " checkout) | clone 2.99.0" in outB
                       and "the renv library link is broken" in next((x for x in outB.splitlines()
                                                                      if "SOURCE UNKNOWN means" in x), "")
                       and "you may cite" not in outB))
        # --- the legend: each message appears when its state occurs and not otherwise ---
        out = render(st)          # madrat match, magpie4 + mrcommons MISMATCH, no run
        out3 = render(st3)        # magpie4 only, CLONE MISSING
        good = Path(td) / "good"
        for name, ver in (("madrat", "3.36.4"), ("magpie4", "2.74.1")):   # 2.74.1: the library's version above
            (good / name).mkdir(parents=True)
            (good / name / "DESCRIPTION").write_text(f"Package: {name}\nVersion: {ver}\n")
        out_all = render(status(root, [good], None))
        out_none = render(status(root, [cl / "mrcommons", Path(td) / "nowhere"], None,
                                 expected=("mrcommons", "mrland")))   # mrland CLONE MISSING, magpie4 CLONE MISSING
        run2 = root / "output" / "runB"
        run2.mkdir(parents=True)
        (run2 / "renv.lock").write_text(json.dumps({"Packages": {"madrat": {"Version": "3.36.4"}}}))
        out_pm_run = render(status(root, [cl], run2), run2)
        root2 = Path(td) / "magpie2"
        (root2 / "modules").mkdir(parents=True)
        (root2 / "main.gms").write_text("* m\n")
        out_pm_lib = render(status(root2, [cl], None))   # no input/renv.lock, no renv library: every row PIN MISSING
        out_run = render(st2, run)
        line_of = lambda text, key: next((ln for ln in text.splitlines() if key in ln), "")   # noqa: E731
        checks.append(("legend MISMATCH: printed when a MISMATCH occurs, naming the re-clone commands, and not otherwise",
                       "MISMATCH means" in out and "clone_packages.py" in out and "--renv-lock <a lockfile" in out
                       and "MISMATCH means" not in out3 and "MISMATCH means" not in out_all))
        checks.append(("legend CLONE MISSING: printed when a clone is missing, with the command for its axis only, and not otherwise",
                       "CLONE MISSING means" in out3 and "sync_magpie4_clone.py" in line_of(out3, "CLONE MISSING means")
                       and "clone_packages.py" not in line_of(out3, "CLONE MISSING means")
                       and "clone_packages.py" in line_of(out_none, "CLONE MISSING means")
                       and "CLONE MISSING means" not in out and "CLONE MISSING means" not in out_all))
        checks.append(("legend PIN MISSING: printed with the actual cause (run lockfile; renv library; input/renv.lock), not otherwise",
                       "PIN MISSING means" in out_pm_run and "runB/renv.lock is absent" in out_pm_run
                       and "PIN MISSING means" in out_pm_lib and "renv/library holds no readable magpie4" in out_pm_lib
                       and "input/renv.lock is absent" in out_pm_lib
                       and "PIN MISSING means" not in out and "PIN MISSING means" not in out3))
        checks.append(("summary all match: printed when every clone matches, with no verdict legend and no exit line",
                       "all 2 match" in out_all and "means" not in out_all and "exit 1" not in out_all
                       and " match: each clone" not in out and " match: each clone" not in out3))
        checks.append(("summary 0 of 1: printed when only magpie4 is counted, and not for 0 of N",
                       "0 of 1 means only magpie4" in out3 and "0 of 1 means" not in out_none and "0 of 1 means" not in out))
        checks.append(("summary 0 of N: printed when no clone of several matches, and not otherwise",
                       "0 of 3 means no clone matches" in out_none and "means no clone matches" not in out3 and "means no clone matches" not in out))
        checks.append(("summary partial: the unlisted clones are said to match when some do",
                       "the 1 clone(s) not listed match" in out and "not listed match" not in out_all and "not listed match" not in out3
                       and "you may cite" not in out and "may be cited" not in out))
        checks.append(("--run line: says magpie4 is judged against the run's lockfile and the preprocessing clones against the"
                       " run's own records, not the checkout's input/renv.lock alone (it used to say 'still judged against"
                       " the checkout's input/renv.lock', which misled for a run made from other data); absent without --run",
                       "--run: magpie4 is judged against runA/renv.lock" in out_run
                       and "the preprocessing clones are judged against the run's own records" in out_run
                       and "still judged against the checkout's input/renv.lock" not in out_run and "--run:" not in out))
        checks.append(("exit 1 line: printed exactly when the exit is 1 (CLI agrees), absent at exit 0",
                       "exit 1: at least one" in out and "exit 1: at least one" in cmd_rows.stdout and cmd_rows.returncode == 1
                       and exit_code(status(root, [good], None)) == 0 and "exit 1" not in out_all))
        # --- dated lockfiles in a run folder (output.R's `<date>__<scripts>__renv.lock`) ---
        checks.append(("--run without dated lockfiles: no dated-lockfile line and no dated-lockfile legend, and the --run"
                       " line says that no such file does not prove renv.lock's magpie4 wrote a later report (a script run"
                       " directly leaves none)",
                       st2["dated_lockfiles"] == [] and "  dated lockfile " not in out_run
                       and "dated lockfiles: the verdict" not in out_run and "__renv.lock" not in out_run
                       and "written at the run's start" in line_of(out_run, "--run:")
                       and "none is left when an output script is run directly" in line_of(out_run, "--run:")
                       and "does not prove" in line_of(out_run, "--run:")))
        run3 = root / "output" / "runC"
        run3.mkdir(parents=True)
        (run3 / "renv.lock").write_text(json.dumps({"Packages": {"magpie4": {"Version": "2.70.0"}}}))
        def stamp(f: Path, date: str) -> None:          # the file time output.R gives it: its name's time
            tm = time.mktime(time.strptime(date, "%Y-%m-%dT%H%M%S"))
            os.utime(f, (tm, tm))
        (run3 / "2026-08-01T120000__rds_report__renv.lock").write_text(
            json.dumps({"Packages": {"magpie4": {"Version": "2.76.4"}}}))
        stamp(run3 / "2026-08-01T120000__rds_report__renv.lock", "2026-08-01T120000")
        out_one = render(status(root, [cl], run3), run3)
        one = [ln for ln in out_one.splitlines() if ln.startswith("  dated lockfile ")]
        checks.append(("--run with one dated lockfile: one line with its date, scripts, magpie4 version and the time used,"
                       " after the rows; the legend says the rows are judged against renv.lock and the report writer"
                       " lines, when output.R writes such a file, how to pick it by every script that writes a report (it"
                       " used to say 'holds exactly that script', one script per report), and how to clone it",
                       one == ["  dated lockfile 2026-08-01T120000: scripts rds_report | magpie4 2.76.4"
                               " (2026-08-01T120000__rds_report__renv.lock); time: its file time, which its name agrees with"]
                       and out_one.index("  dated lockfile ") < out_one.index("what the states mean")
                       and "dated lockfiles: the rows are judged against runC/renv.lock (the run's start) and the report"
                       " writer lines" in out_one
                       and "only when it runs in an active renv whose project is not the run folder" in out_one
                       and "lists a script writing that report, by exact name (report.mif: rds_report," in out_one
                       and "rds_report is not rds_report_iso" in out_one
                       and "holds exactly that script" not in out_one and "the verdict above is against" not in out_one
                       and "leaves none" in out_one
                       and "sync_magpie4_clone.py --renv-lock <that file>" in out_one))
        (run3 / "2026-09-02T080000__rds_report_iso--extra-disaggregation__renv.lock").write_text(
            json.dumps({"Packages": {"magpie4": {"Version": "2.77.0"}}}))
        stamp(run3 / "2026-09-02T080000__rds_report_iso--extra-disaggregation__renv.lock", "2026-09-02T080000")
        st_two = status(root, [cl], run3)
        out_two = render(st_two, run3)
        two = [ln for ln in out_two.splitlines() if ln.startswith("  dated lockfile ")]
        checks.append(("--run with two dated lockfiles (rds_report and rds_report_iso--extra-disaggregation): both listed, "
                       "oldest first, the script lists split at -- and printed exactly",
                       two == ["  dated lockfile 2026-08-01T120000: scripts rds_report | magpie4 2.76.4"
                               " (2026-08-01T120000__rds_report__renv.lock); time: its file time, which its name agrees with",
                               "  dated lockfile 2026-09-02T080000: scripts rds_report_iso, extra-disaggregation | magpie4"
                               " 2.77.0 (2026-09-02T080000__rds_report_iso--extra-disaggregation__renv.lock); time: its file"
                               " time, which its name agrees with"]
                       and [d["scripts"] for d in st_two["dated_lockfiles"]] == [["rds_report"],
                                                                                ["rds_report_iso", "extra-disaggregation"]]
                       and out_two.count("dated lockfiles: the rows are judged") == 1))
        checks.append(("exit 2 line: each refusal also says what exit 2 means",
                       no_tree.stderr.count("exit 2: nothing was compared") == 1 and no_run.stderr.count("exit 2: nothing was compared") == 1))
    checks += self_test_units()
    checks += self_test_key_rules()
    checks += self_test_provenance()
    checks += self_test_round1()
    checks += self_test_round2()
    checks += self_test_report_deps()
    checks += self_test_locate()
    fails = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"  {'ok  ' if ok else 'FAIL'} {n}")
    print(f"selftest: {'PASS' if not fails else 'FAIL'} ({len(fails)} failure(s) / {len(checks)} checks)")
    return 1 if fails else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--magpie-root", type=Path)
    ap.add_argument("--run", type=Path, help="a finished run folder: judge magpie4 against its renv.lock")
    ap.add_argument("--clones", type=Path, action="append", help="clone cache directory (repeatable)")
    ap.add_argument("--json", type=Path)
    ap.add_argument("--full", action="store_true",
                    help="print the whole legend (what each state means, and the clone commands) instead of the short"
                         " 'what to do' lines")
    ap.add_argument("--locate", nargs="+", metavar=("RUN", "NAME"),
                    help="a finished run folder, then module files, modules, realizations or symbols: their lines in the"
                         " run's full.gms and whether a module file may be named (see the docstring)")
    ap.add_argument("--all", action="store_true",
                    help="with --run or --locate: print every file, line and segment that the output otherwise leaves out"
                         " after \"and N more\"")
    ap.add_argument("--self-test", action="store_true")
    argv = sys.argv[1:]
    if "--locate" in argv:                             # --all may stand anywhere, also among the names
        flag = "--all" in argv
        argv = [x for x in argv if x != "--all"] + (["--all"] if flag else [])
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    model_root.forget_git_place()
    root = model_root.default_root(REPO, a.magpie_root)
    warning = model_root.elsewhere(root, a.magpie_root)
    if warning:
        print(warning, file=sys.stderr)
    if not (root / "main.gms").is_file() or not (root / "modules").is_dir():
        print("no MAgPIE tree found; pass --magpie-root", file=sys.stderr)
        print(EXIT2, file=sys.stderr)
        return 2
    if a.locate:
        lrun = Path(a.locate[0])
        if len(a.locate) < 2 or not (lrun / "full.gms").is_file():
            print("--locate takes a run folder that holds full.gms, then at least one name", file=sys.stderr)
            print(EXIT2, file=sys.stderr)
            return 2
        print(locate(root, lrun.resolve(), a.locate[1:], everything=a.all))
        return 0
    if a.run and not a.run.is_dir():
        print(f"no run folder at {a.run}", file=sys.stderr)
        print(EXIT2, file=sys.stderr)
        return 2
    if a.run and not is_run_folder(a.run):
        print(f"not a run folder: {a.run} holds neither full.gms nor config.yml (a MAgPIE run folder under output/ holds"
              " both)", file=sys.stderr)
        print(EXIT2, file=sys.stderr)
        return 2
    clones = a.clones or [REPO / ".cache" / "sources", REPO / "preproc" / ".cache" / "sources"]
    run = a.run.resolve() if a.run else None
    if run:
        LISTS.update(all=a.all, cmd=agent_commands.exact_command(REPO, root, "gen/pins.py", "--run", run, "--all"))
    st = status(root, [c.resolve() for c in clones], run, expected=() if a.clones else preprocessing_packages())
    print(render(st, run, full=a.full))
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(st, indent=1) + "\n", encoding="utf-8")
    return exit_code(st)


if __name__ == "__main__":
    sys.exit(main())
