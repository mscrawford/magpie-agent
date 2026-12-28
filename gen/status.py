#!/usr/bin/env python3
"""status.py - what is in front of the agent right now, and are the indexes indexes of it?

    python3 magpie-agent/gen/status.py               check; build any index that is not fresh; print the lines below
    python3 magpie-agent/gen/status.py --no-build    report only
    python3 magpie-agent/gen/status.py --retry       build now even if a failed build is held back (6 hours)
    python3 magpie-agent/gen/status.py --personal    also count your own notes (the notes line)
    python3 magpie-agent/gen/status.py --self-test

Run it once per reply, before the first index read or code citation, and again after an edit, a pull or
a branch switch, or when the context hook says so: a session's tree can change under it. There is no separate build command: this
one builds a missing or stale index. The lines:

  context  a token for what the GAMS index is an index of: the content of the model tree (uncommitted
           changes included), the input data on disk, and the generator. Then the commit and
           branch, and the model folder all lines are about: --magpie-root, else the model you stand in when its
           magpie-agent is this folder or a link to it, else the one above this folder (gen/model_root.py). If the token differs from the one you last saw, whatever you read under the old
           one, index text and file contents alike, is void: read it again. The token does not
           cover the R package clones or a finished run folder.
  agent    this agent repository's own commit, branch and the date of that commit, and "uncommitted
           changes" when its tree has any; "detached at <commit>" without a branch; "no commit yet"
           in a repository without one; "no git: commit unknown" in a copy without its own .git.
  gams     the GAMS index (index/gams): fresh | restored from the cache | built | BUSY | NOT BUILT |
           FAILED. A missing or stale index is rebuilt; the first build in a checkout says "built in
           N s, served: the first index of this tree here", and a rebuild gives its reason in brackets.
           After a failed build there is no index/gams at all: say so and work from the code.
  r        the R index (index/r), built from the package clones by preproc/scripts/build_index.R
           (functions, callgraph, unresolved_calls, build_log) and, when input data is on disk,
           boundary_map_builder.R and build_liveness.py (boundary, liveness): fresh | built | BUSY |
           NOT BUILT | ABSENT | FAILED. It is stale when check_index_freshness.py says the lockfile pins or the
           clones moved, when the clone of any package the build covers (build_index.R's list and
           every pinned package) appeared, went away or moved, when the pinned set changed, when
           the R index scripts changed, or when boundary/liveness were built against other input
           data or model scripts; a stale or missing one is rebuilt. An index that lacks packages
           (no clone, or not in the pins of the last clone run) or files R could not parse is "fresh, partial" or
           "built, partial", and the line names what is missing. ABSENT: a prerequisite is missing
           (no Rscript on PATH, no package clones, clones that are not the pinned versions, an R
           that cannot start with --vanilla here or does not answer within 10 s, an R package the
           index scripts load that this R lacks, Windows); the line names it and what to do, and
           (when building is allowed) an index left from before is removed. Where the fix is to clone
           packages, the line says to ask the user first (cloning needs the network) and names the
           pins it would clone at: input/renv.lock; else renv.lock, which pins the model's own
           library; else pins an earlier clone run recorded on this machine; with none of these,
           that there are no pins to clone at. With clones but no
           input data (no input/info.txt) the four clone products are built and the line names
           the two that are not, and how input data is fetched. FAILED: a build passed those
           checks and then failed, came out empty or ran out of time, or the check itself raised
           an error; after a failed build there is no index/r at all. NOT BUILT: the deadline
           (below) left too little time for a build. An old preproc/index/ (where the R index used
           to be) is removed when it holds only files this tool used to generate, and the line says
           so once; otherwise it is named and left alone. Nothing reads it.
  magpie4  the magpie4 index (index/magpie4: gdx_readers.json and its .md view), built from the magpie4
           clone (.cache/sources/magpie4) by gen/magpie4_index/extract.R (R's parser) and gdx_readers.py:
           which functions read each GDX symbol, what each function reads and calls, what it could not
           resolve, and the files read from the run folder. fresh | built | BUSY | NOT BUILT | ABSENT |
           FAILED, by the R index's rules. A served line names the version and commit of the clone it
           describes and, when gen/pins.py says the clone is not the pinned magpie4, says so (a magpie4 the
           renv library holds as a local build, RemoteType local or Source Local, is named so, and one of
           unknown source, a DESCRIPTION with no repository or remote field or a broken renv library link,
           too: no clone can be shown to be either; with no renv
           library in the model root there is no pin: it says whether the clone is the magpie4 of
           input/renv.lock, else renv.lock, the lockfile gen/sync_magpie4_clone.py follows), and counts
           apart the names that may be set elements rather than symbols, the names read only in a branch
           their value cannot take, and the arguments given an object where a function name could be
           (no call by name, so not unresolved). It is stale when the clone's
           commit, its R files (R/, NAMESPACE, DESCRIPTION; uncommitted edits included) or its path, the
           generator (extract.R, gdx_readers.py and this file) or the R that built it (the Rscript on
           PATH and its version) changed; with no Rscript on PATH, R is not compared. ABSENT: no clone (to be made by
           gen/sync_magpie4_clone.py, which needs the network), no Rscript on PATH, an R that cannot start
           or lacks jsonlite, Windows. A file R cannot parse makes it "partial", named on the line.
  input    the input data sets on disk (input/info.txt) against the ones config/default.cfg names.
           After a branch switch they can differ; a statement about what a data file holds must then
           name the data it read. When not every input file the modules list (modules/*/input/files,
           as index/gams/input_inventory.md counts them) is on disk, it says how many are: a data set
           can be named in input/info.txt and not unpacked. It points to that file only when it is on
           disk (it is written when the gams index is built).
  clones   how many R package clones match what the user runs (gen/pins.py lists them), and the
           packages the clone script would clone (input/renv.lock pins them with a commit) that have
           no clone here. With no renv library in the model root, magpie4 has no installed version to
           compare against; when its clone is the lockfile's magpie4, the line says to cite it as that
           version (gen/pins.py's row says the same). GDPuc and gdx2, cloned at input/renv.lock's pin,
           are counted only when the renv library holds that version too, since magpie4 calls them
           for its reports; otherwise the line names them as not counted, with what it found.
  hub      only when AGENT.md or CLAUDE.md in the model root is a copy of another version of the hub, or a
           copy of the hub is there and AGENTS.md, the one OpenCode loads, is missing. It names the command
           that writes them (tools/deploy_hub.py). It is no error and changes no exit code; a file of the
           user's own is not reported.
  layout   only when this agent folder is not on the new layout with nothing unfinished (the old-layout check,
           which reads git refs and trees only): switch (the old layout, or a rebase of an old-layout branch in
           progress) and old-checkout (HEAD an old-layout commit, `main` on the new one) print the agent line and
           this line alone, check nothing else and exit 5; unfinished (conflicts, or an `autostash` entry on top of
           the stash list) and skipped (with the reason: GIT_DIR or GIT_WORK_TREE set, git missing or refusing the
           repository, no .git of its own) come after the notes line. Each says what to do.
  notes    how many of the user's own notes apply to this tree (tools/notes.py), with --personal;
           without it the line says the personal notes were not read. In a sealed copy they are
           off even with --personal; --notes-store DIR reads that store alone, flag or not.

Each index is built in a directory beside it (index/.gams-building-*, index/.r-building-*,
index/.magpie4-building-*) and moved
into place in one step (a swap where the system offers one) only when it passes, so a reader never
sees a half-built index and a failed build leaves none. A GAMS index passes when it passes the
freshness check; an R index when every product it should have made is there, is a JSON object and
holds a non-empty count, and its build_log passes check_index_freshness.py; a magpie4 index when it
holds function definitions and readGDX calls and the clone did not change while it was read. R is run as
`Rscript --vanilla` from a temporary working directory outside the model tree (R started inside it
activates renv), with the paths, the clone folder included, passed as arguments and the model folder
as MAGPIE_DIR; it therefore uses the R library outside renv, which must hold jsonlite. Before a
build, R is asked to start and to load every package the index scripts load, with the build's own
environment and working directory.

Time (a session start must not block): the whole run has one deadline, 90 s from the start of the
process, or the number of seconds in MAGPIE_AGENT_DEADLINE (at most 540). It covers hashing the
tree, the three checks and the builds; the other lines come after it and take well under a second. Once
the deadline has passed, nothing of the prongs starts: an R or magpie4 check not yet begun is NOT BUILT, and a
tree not yet hashed is not hashed after it (the context token is "unknown", with the reason). Each
build gets the smaller of its own budget and the time left (less a few seconds kept for the move
into place): the GAMS build at most 120 s (MAGPIE_AGENT_GAMS_BUDGET), all R steps together at most
60 s (MAGPIE_AGENT_R_BUDGET), the magpie4 build at most 60 s (MAGPIE_AGENT_MAGPIE4_BUDGET). Before an R
or magpie4 build, R gets at most 10 s to start and load its packages
(MAGPIE_AGENT_PREFLIGHT_CAP); an R that does not answer in that time is ABSENT ("R did not respond
within 10 s; the build did not start"), with no record. When the deadline leaves less than 3 s for a
build, it is not started: NOT BUILT, exit 1, and the next run builds it. A build that runs out of time (its budget or
the deadline) is killed with its whole process group, its building directory is removed, and a
record is left in index/ (index/.gams-failed.json, index/.r-failed.json, index/.magpie4-failed.json)
naming the tree, clones and input data it was building. For 6 hours, and only while that identity is unchanged, the command
does not build that index again by itself: it reports the recorded failure (FAILED, exit 3, with the
time; an index left from before that is not fresh is removed) and how to retry now (python3
magpie-agent/gen/status.py --retry, which deletes the record first). Any other outcome (built, ABSENT, a failure
that did not run out of time) removes the record; a cached GAMS index that passes its check is
restored whatever the record says. Every build also writes a marker (index/.gams-running.json,
index/.r-running.json, index/.magpie4-running.json: process, host, start, prong, the process groups it started) and removes it
when it ends. A run that finds the marker of a process that has ended (a session killed by SIGKILL,
for example) kills the process groups it lists whose leader's command line still holds the string
recorded for that step (never a group it cannot so identify), and, when the build had passed its
preflight, writes the record "interrupted: a previous session's build was killed at about HH:MM"; a
build stopped by SIGTERM or SIGINT writes such a record itself. One interruption (a user who stops the
session, a shell's own time limit) says little about the build, so the first does not hold the index back:
the next run builds it once more, and its line says so. A second interruption in a row, of the same
identity, holds it for 6 hours, as a build that ran out of time does. So a killed session cannot make
every later session start the same hanging build.

A lock beside each index (index/.gams.lock, index/.r.lock, index/.magpie4.lock) holds the builder's process id and host.
A session that finds a live lock waits at most 5 s (never past the deadline) and then reports BUSY
for that prong, with how long the lock has been held: it serves the index only if it is fresh, and
it never builds without the lock. A lock is stale, and is taken over, when it is older than 10 minutes whatever its process
id says (no build can run that long), or at once when it was taken on this host by a process that
has ended. SIGTERM and SIGINT kill the build's process group, remove the building directory and the
index it was to replace, and release the lock; building directories left by a process that has
ended are removed at the next run.

Windows: builds are not supported in this release. The R and magpie4 indexes are never built there
(their lines are ABSENT and say so), a lock's process is never probed (locks are judged by their age alone), and
the GAMS build runs without process-group control.

A built GAMS index is also kept in .cache/index/ under a key made of the three things the token
covers. A return to a branch is then a copy, not a build; a cached build is used only if it passes
the freshness check itself. Builds from trees without uncommitted changes and builds from edited
trees are kept apart (the newest KEEP_CLEAN and KEEP_DIRTY), so that an editing session does not
push the branches' builds out. The R index is not cached.

Exit codes, by prong:
  0  every prong is fresh, built, restored or ABSENT (ABSENT never changes the exit code).
  1  the GAMS, R or magpie4 index is stale or missing and not served: --no-build, BUSY (another
     session is building it), or NOT BUILT (the deadline left too little time). An R or magpie4 index
     whose prerequisites are missing is ABSENT, not missing.
  2  no model tree, or a notes store that cannot be read.
  3  a build failed (a recorded failure included) or a check raised an error: the GAMS index, the
     R index, the magpie4 index, or several. The output then ends with a line "exit 3: the <prongs> index build FAILED;
     indexes still served: <prongs>" (a check error is named "the <prong> index check"), so the
     prong that failed and the indexes still in place are named. 3 takes precedence over 2 and 1.
  5  the old-layout check printed switch or old-checkout: nothing else was checked (the layout line says what to do).
  128 + the signal number when SIGTERM or SIGINT stopped it (after the clean-up above).
--self-test exits 0 when every check passes, 1 when one fails, and 4 when no temporary folder can be
written outside a sealed-copy marker (set TMPDIR to one). The group that runs the real extract.R on a
fixture is skipped, and says so, only without an R that has jsonlite (the build on it is ABSENT); with
MAGPIE_AGENT_REQUIRE_R=1 (set in CI) that skip is a failure. A build on the fixture that fails or comes
out empty fails the self-test.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import math
import os
import re
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PROCESS_START = time.monotonic()                 # the run's deadline is measured from here
HERE = Path(__file__).resolve()
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))             # gen   -> `import pins`
sys.path.insert(0, str(HERE.parent / "gams_index"))  # -> `import build`
sys.path.insert(0, str(HERE.parent / "magpie4_index"))  # -> `import gdx_readers`
sys.path.insert(0, str(REPO / "tools"))          # tools -> `import notes`
sys.path.insert(0, str(REPO / "preproc" / "scripts"))  # -> `import check_index_freshness` (the R index's freshness rule)

import build as builder  # noqa: E402
import check_index_freshness as r_fresh  # noqa: E402
import deploy_hub  # noqa: E402
import gdx_readers as m4_product  # noqa: E402
import model_root  # noqa: E402
from agent_commands import (AGENT_GIT, CLONE_CMD, M4_SYNC_CMD, PINS_CMD, PINS_RUN_CMD, RETRY_CMD,  # noqa: E402
                            STATUS_CMD)
from model_root import find_magpie_root  # noqa: E402

KEEP_CLEAN, KEEP_DIRTY = 5, 2
LOCK_WAIT = 5                                    # seconds to wait for another session's build, then BUSY
LOCK_STALE = 600                                 # a lock, marker or building folder this old is stale, whoever holds it
DEADLINE = 90                                    # seconds for the whole run, from the start of the process
DEADLINE_ENV = "MAGPIE_AGENT_DEADLINE"
DEADLINE_MAX = 540                               # below LOCK_STALE, so no live build is ever taken for a stale one
GAMS_TIMEOUT = 120                               # at most this for the GAMS build (a real one takes about 13 s)
GAMS_BUDGET_ENV = "MAGPIE_AGENT_GAMS_BUDGET"
R_BUDGET = 60                                    # at most this for all R steps together (a real build takes about 5 s)
R_BUDGET_ENV = "MAGPIE_AGENT_R_BUDGET"
PREFLIGHT_CAP = 10                               # at most this for R to start and load its packages
PREFLIGHT_ENV = "MAGPIE_AGENT_PREFLIGHT_CAP"
RESERVE = 4                                      # seconds kept back from the deadline for the work after a build
MIN_START = 3                                    # a build that would get less than this is not started
ALARM_GRACE = 2                                  # the backstop alarm fires this long after the deadline
FAIL_HOLD = 6 * 3600                             # seconds a build that is held is not retried by itself (active_record)
WINDOWS = os.name == "nt"                        # builds are not supported there (see the docstring)
GAMS_BUILD = HERE.parent / "gams_index" / "build.py"
INDEX = REPO / "index" / "gams"
CACHE = REPO / ".cache" / "index"
R_INDEX = REPO / "index" / "r"
R_CORE = ("functions.json", "callgraph.json", "unresolved_calls.json", "build_log.json")   # from the package clones
R_INPUT = ("boundary.json", "liveness.json")                  # these also read the input data and the model's scripts
R_COUNTS = {"functions.json": ("functions", "no functions"), "callgraph.json": ("edges", "no edges"),
            "unresolved_calls.json": ("unresolved", None), "build_log.json": ("package_versions", "no package versions"),
            "boundary.json": ("boundary", "no producer entries"), "liveness.json": ("classifications", "no classifications")}
R_GENERATOR = ("preproc/scripts/build_index.R", "preproc/scripts/boundary_map_builder.R", "preproc/scripts/build_liveness.py",
               "preproc/scripts/lib/magpie_root.R", "preproc/scripts/magpie_root.py",
               "preproc/scripts/check_index_freshness.py", "preproc/scripts/clone_packages.py")
R_SCRIPTS = ("preproc/scripts/build_index.R", "preproc/scripts/boundary_map_builder.R")   # what R runs (and what they source)
OLD_R_INDEX_FILES = {"functions.json", "callgraph.json", "unresolved_calls.json", "build_log.json", "boundary.json",
                     "liveness.json", ".DS_Store"}   # all an old preproc/index/ ever held when this tool made it
DOWNLOAD_SCRIPT = "scripts/start/download_data.R"   # in the model tree (start.R runscripts=download_data runs the same)
NO_INPUT_CMD = "input data missing: ask the user how they download input data"
M4_INDEX = REPO / "index" / "magpie4"
M4_CLONE = REPO / ".cache" / "sources" / "magpie4"
M4_EXTRACT = HERE.parent / "magpie4_index" / "extract.R"
M4_GENERATOR = ("gen/magpie4_index/extract.R", "gen/magpie4_index/gdx_readers.py", "gen/status.py")   # status.py
# writes the product's source and the manifest
M4_PRODUCTS = (m4_product.PRODUCT, m4_product.VIEW)
M4_BUDGET = 60                                   # at most this for the magpie4 build (a real one takes about 5 s)
M4_BUDGET_ENV = "MAGPIE_AGENT_MAGPIE4_BUDGET"
M4_PACKAGES = ["jsonlite"]                       # what extract.R loads
REQUIRE_R_ENV = "MAGPIE_AGENT_REQUIRE_R"           # =1: the self-test fails instead of skipping its real-R group
HOST = socket.gethostname()
HOSTTAG = hashlib.sha256(HOST.encode()).hexdigest()[:8]
LEFTOVER = re.compile(r"^\.(?:gams|r|magpie4)-(?:building|incoming|old)-(?:(\d+)-([0-9a-f]{8})-)?")
CACHE_LEFTOVER = re.compile(r"^\.[0-9a-f]+-(?:incoming|old)-(\d+)-([0-9a-f]{8})-")   # a cache copy cut short
CWD_LEFTOVER = re.compile(r"^r-index-cwd-(\d+)-([0-9a-f]{8})-")


class DeadlineHit(BaseException):
    """The backstop alarm: the run's deadline passed (plus ALARM_GRACE) inside a step that has no timeout of
    its own (hashing, a git call). Unwinds like Interrupted; the prong that was running reports it."""


class Deadline:
    """The run's deadline: `total` seconds from `start` (time.monotonic())."""

    def __init__(self, total: float, start: float | None = None):
        self.total = total
        self.at = (time.monotonic() if start is None else start) + total

    def left(self) -> float:
        return self.at - time.monotonic()


def time_left(deadline: Deadline | None) -> float:
    return math.inf if deadline is None else deadline.left()


def env_seconds(env: dict, name: str, default: float, cap: float = math.inf) -> float:
    """A number of seconds from the environment: finite and positive, at most `cap`; else the default."""
    try:
        v = float(env.get(name) or default)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(v) or v <= 0:
        return default
    return min(v, cap)


def run_deadline(env: dict | None = None, start: float | None = None) -> Deadline:
    env = os.environ if env is None else env
    return Deadline(env_seconds(env, DEADLINE_ENV, DEADLINE, DEADLINE_MAX), start)


def _on_alarm(signum, frame):
    raise DeadlineHit()


@contextlib.contextmanager
def deadline_alarm(deadline: Deadline | None):
    """While the block runs, SIGALRM raises DeadlineHit ALARM_GRACE seconds after the deadline (main thread,
    not on Windows). The steps that start processes have their own, earlier timeouts; this catches the rest."""
    import threading
    usable = (deadline is not None and hasattr(signal, "setitimer")
              and threading.current_thread() is threading.main_thread())
    if not usable:
        yield
        return
    old = signal.signal(signal.SIGALRM, _on_alarm)
    signal.setitimer(signal.ITIMER_REAL, max(0.05, deadline.left() + ALARM_GRACE))
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)


def git(root: Path, *args: str) -> str | None:
    """git's output in `root`, None when it fails. Lazy fetching off (GIT_NO_LAZY_FETCH=1, and GIT_ALLOW_PROTOCOL=none
    for a git older than 2.44): the package clones are partial, and git would otherwise fetch an object they lack from
    the network without a word. No optional lock (--no-optional-locks): a `git status` must not rewrite the index of a
    clone or of the user's repository."""
    try:
        return subprocess.run(["git", "--no-optional-locks", "-C", str(root), *args], check=True, capture_output=True,
                              text=True,
                              env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": "none"}).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def cache_key(ident: dict) -> str:
    blob = json.dumps([ident["generator_version"], ident["content_hash"], ident["input"]], sort_keys=True, default=str)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def context_token(ident: dict | None) -> str:
    """The token of the context line: the first 12 digits of the cache key (generator, tree content, input
    data), or "unknown" without an identity. tools/context_hook.py compares the same token."""
    return cache_key(ident)[:12] if ident else "unknown"


def current_token(root: Path) -> str:
    """The context token of the tree as it is now. Hashes the tree, builds nothing (about 0.1 to 0.3 s)."""
    return context_token(builder.identity(root))


def default_root(given: Path | None = None) -> Path:
    """The model root the command checks (gen/model_root.py has the order: --magpie-root, the model the user stands in,
    the one above this repository), with a warning on standard error when the user stands in another model. For commands
    that print their answer: this script and gen/lookup.py."""
    root = model_root.default_root(REPO, given)
    warning = model_root.elsewhere(root, given)
    if warning:
        print(warning, file=sys.stderr)
    return root


def bucket(ident: dict) -> str:
    """Builds from edited trees are kept apart. A tree without git cannot be edited trees' kind."""
    return "dirty" if ident["dirty_files"] else "clean"


def evict(cache: Path) -> list[str]:
    """Keep the newest builds of each kind; returns the names removed."""
    gone = []
    for kind, keep in (("clean", KEEP_CLEAN), ("dirty", KEEP_DIRTY)):
        d = cache / kind
        if not d.is_dir():
            continue
        entries = sorted((p for p in d.iterdir() if p.is_dir() and not p.name.startswith(".")),
                         key=lambda p: (p.stat().st_mtime, p.name), reverse=True)
        for p in entries[keep:]:
            shutil.rmtree(p)
            gone.append(f"{kind}/{p.name}")
    return gone


def owner_tag() -> str:
    """Who made a temporary folder: this process and host, so a later run can tell whether its owner ended."""
    return f"{os.getpid()}-{HOSTTAG}"


def pid_alive(pid: int) -> bool:
    """Whether a process of this host runs under this id. Never called on Windows, where os.kill
    terminates the process it is asked about."""
    if pid == os.getpid():
        return True
    if WINDOWS:
        raise RuntimeError("pid_alive is not used on Windows")
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:                         # it exists, under another user
        return True
    except OSError:
        return False
    return True


def owner_ended(owner: dict | None, mtime: float) -> bool:
    """Whether the session that wrote a lock or a build marker is gone: the file is older than LOCK_STALE
    (no build runs that long, so an id that is alive again belongs to another process), or it names a
    process of this host that has ended. On Windows the age alone decides."""
    if time.time() - mtime > LOCK_STALE:
        return True
    if not WINDOWS and isinstance(owner, dict) and owner.get("host") == HOST and isinstance(owner.get("pid"), int):
        return not pid_alive(owner["pid"])
    return False


def sweep_leftovers(index_parent: Path, tmp: Path | None = None, cache: Path | None = None) -> list[str]:
    """Remove building, incoming and old folders beside the indexes (and in the cache) whose owner process
    has ended (same host), or that are older than LOCK_STALE; and R's temporary working directories of ended
    processes on this host. Returns the names removed."""
    gone = []
    places = [(index_parent, LEFTOVER, True), (tmp or Path(tempfile.gettempdir()), CWD_LEFTOVER, False)]
    if cache is not None:
        places += [(cache / "clean", CACHE_LEFTOVER, True), (cache / "dirty", CACHE_LEFTOVER, True)]
    for where, pat, by_age in places:
        try:
            entries = list(where.iterdir())
        except OSError:
            continue
        for d in entries:
            m = pat.match(d.name)
            if not m or d.is_symlink() or not d.is_dir():
                continue
            pid, tag = m.group(1), m.group(2)
            try:
                old = time.time() - d.stat().st_mtime > LOCK_STALE
            except OSError:
                continue
            if pid and tag == HOSTTAG and not WINDOWS:
                dead = old or not pid_alive(int(pid))
            elif by_age or (pid and tag == HOSTTAG):
                dead = old
            else:
                continue
            if dead:
                shutil.rmtree(d, ignore_errors=True)
                gone.append(d.name)
    return gone


def _exchange(a: Path, b: Path) -> bool:
    """Swap two paths in one system call where the system has one (macOS renamex_np, Linux renameat2)."""
    try:
        import ctypes
        libc = ctypes.CDLL(None, use_errno=True)
        if sys.platform == "darwin":
            return libc.renamex_np(os.fsencode(a), os.fsencode(b), 0x2) == 0              # RENAME_SWAP
        if sys.platform.startswith("linux"):
            return libc.renameat2(-100, os.fsencode(a), -100, os.fsencode(b), 0x2) == 0   # AT_FDCWD, RENAME_EXCHANGE
    except (OSError, AttributeError, TypeError):
        pass
    return False


@contextlib.contextmanager
def signals_held():
    """SIGTERM, SIGINT and the deadline alarm wait until the block ends (they are delivered then)."""
    sigs = {signal.SIGTERM, signal.SIGINT} | ({signal.SIGALRM} if hasattr(signal, "SIGALRM") else set())
    try:
        old = signal.pthread_sigmask(signal.SIG_BLOCK, sigs)
    except (AttributeError, OSError, ValueError):
        old = None
    try:
        yield
    finally:
        if old is not None:
            signal.pthread_sigmask(signal.SIG_SETMASK, old)


def swap_in(new: Path, dst: Path) -> None:
    """Move a finished directory into place in one step. Where the system can swap two paths, the new
    index and the served one change places at once and the old one is removed afterwards; elsewhere
    the served one is renamed away and the new one renamed in with SIGTERM and SIGINT held off
    between the two. The served index is never deleted before the new one is in place."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists():
        os.replace(new, dst)
        return
    if _exchange(new, dst):
        shutil.rmtree(new, ignore_errors=True)       # `new` now holds the index that was served
        return
    old = dst.with_name(f".{dst.name}-old-{owner_tag()}-{time.time_ns()}")
    with signals_held():
        os.replace(dst, old)
        os.replace(new, dst)
    shutil.rmtree(old, ignore_errors=True)


def copy_in(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(dir=dst.parent, prefix=f".{dst.name}-incoming-{owner_tag()}-"))
    try:
        shutil.copytree(src, tmp / "x")
        swap_in(tmp / "x", dst)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


class Lock:
    """One build at a time per index. The lock file holds the builder's process id and host. A session
    that finds a live lock waits at most LOCK_WAIT seconds; if it is still held, `held` stays False and
    the caller must not build (it reports BUSY). A lock is stale when it is older than LOCK_STALE
    seconds, whatever its process id says, or at once when it names a process of this host that has
    ended (owner_ended); a stale lock is taken over. On release the file is removed only if it is still
    this session's."""

    def __init__(self, path: Path, wait: float | None = None):
        self.path, self.wait, self.held, self.token, self.owner = path, wait, False, None, None
        self.owner_mtime = None

    def _create(self) -> bool:
        token = json.dumps({"pid": os.getpid(), "host": HOST, "since": time.time(), "nonce": os.urandom(6).hex()})
        try:
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
        except FileExistsError:
            return False
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(token)
        self.token, self.held = token, True
        return True

    def _take_over_if_stale(self) -> bool:
        """True when the lock was found gone or stale (and was removed): try to take it again. The file is
        looked at without following a link (a link at the lock path is somebody else's lock)."""
        try:
            st = os.lstat(self.path)
        except FileNotFoundError:
            return True
        except OSError:
            return False
        text = None
        if stat.S_ISREG(st.st_mode):
            try:
                text = self.path.read_text(encoding="utf-8")
            except FileNotFoundError:
                return True
            except OSError:
                text = None
        try:
            owner = json.loads(text) if text is not None else None
        except ValueError:
            owner = None
        self.owner = owner if isinstance(owner, dict) else None
        self.owner_mtime = st.st_mtime
        if not owner_ended(self.owner, st.st_mtime):
            return False
        grave = self.path.with_name(f"{self.path.name}.stale-{owner_tag()}-{time.time_ns()}")
        try:
            os.rename(self.path, grave)
        except FileNotFoundError:
            return True
        try:
            moved = os.lstat(grave)
            seen, got = ((x.st_ino, x.st_dev, x.st_mtime_ns, x.st_size) for x in (st, moved))
            if got != seen:                              # a lock another session took meanwhile (a new file can have the
                try:                                     # old one's number, so its time and size count too): put it back
                    os.link(grave, self.path, follow_symlinks=False)
                except (OSError, NotImplementedError):
                    pass
        finally:
            grave.unlink(missing_ok=True)
        return True

    def acquire(self) -> bool:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        deadline = time.monotonic() + (LOCK_WAIT if self.wait is None else self.wait)
        while True:
            if self._create():
                return True
            if self._take_over_if_stale() and self._create():
                return True
            if time.monotonic() >= deadline:           # checked on every pass, whatever the lock path holds
                return False
            time.sleep(0.2)

    def release(self) -> None:
        if not self.held:
            return
        self.held = False
        try:
            if self.path.read_text(encoding="utf-8") == self.token:
                self.path.unlink()
        except OSError:
            pass

    def who(self) -> str:
        o = self.owner or {}
        age = time.time() - self.owner_mtime if self.owner_mtime is not None else None
        held = "" if age is None else (f" for {max(0, int(age))} s" if age < 60 else f" for {int(age // 60)} min")
        if isinstance(o.get("pid"), int):
            where = "this host" if o.get("host") == HOST else "another host"
            holder = f"another session (process {o['pid']} on {where})"
        else:
            holder = "another session"
        return f"{holder} has held the lock{held}; a lock is taken over after {LOCK_STALE // 60} min"

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, *exc):
        self.release()


class Interrupted(BaseException):
    """SIGTERM or SIGINT arrived: unwinds through every `finally` (lock, building folder, child processes)."""

    def __init__(self, signum: int):
        super().__init__(signum)
        self.signum = signum


def _on_signal(signum, frame):
    for s in (signal.SIGTERM, signal.SIGINT):     # a second signal must not cut the clean-up short
        signal.signal(s, signal.SIG_IGN)
    raise Interrupted(signum)


def _end_group(p: subprocess.Popen) -> None:
    """Kill what is left of a step's process group and reap the step (bounded)."""
    if WINDOWS:
        with contextlib.suppress(OSError):
            p.kill()
    else:
        with contextlib.suppress(OSError):
            os.killpg(p.pid, signal.SIGKILL)
    with contextlib.suppress(subprocess.TimeoutExpired, OSError):
        p.wait(timeout=5)


def run_group(cmd: list[str], timeout: float, cwd: Path | None = None, env: dict | None = None,
              marker: "BuildMarker | None" = None, token: str | None = None) -> tuple[int, str, str]:
    """Run `cmd` in its own process group: (returncode, stdout, stderr). Its output goes to temporary files,
    not pipes, so a process it leaves behind that still holds them cannot delay the result: the step ends
    when its own process ends, and what is left of its group is killed then. On a timeout (raises
    subprocess.TimeoutExpired) or an interruption the whole group is killed first. With a marker, the group
    is recorded in it with `token` (a string unique to this step that its command line contains)."""
    if not timeout > 0:
        raise subprocess.TimeoutExpired(cmd, 0)
    with tempfile.TemporaryFile() as fo, tempfile.TemporaryFile() as fe:
        p = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=fo, stderr=fe,
                             start_new_session=not WINDOWS)
        try:
            if marker is not None:
                marker.add_group(p.pid, token)
            p.wait(timeout=timeout)
        except BaseException:
            _end_group(p)
            raise
        _end_group(p)                              # stragglers of a step that has ended
        fo.seek(0)
        fe.seek(0)
        return (p.returncode, fo.read().decode("utf-8", errors="replace"),
                fe.read().decode("utf-8", errors="replace"))


def record_path(out: Path) -> Path:
    return out.parent / f".{out.name}-failed.json"


def write_record(out: Path, reason: str, identity: str | None, at: float | None = None, approx: bool = False,
                 interrupted: int = 0) -> dict:
    """Hold the prong back: `identity` names what the build was building; the record applies only to it.
    `approx`: the time is when the build was last seen (a killed build), not when it ended. `interrupted`: how many
    builds in a row were interrupted (write_interrupted); 1 holds nothing back yet."""
    rec = {"prong": out.name, "reason": reason, "at": time.time() if at is None else at, "identity": identity,
           "host": HOST, "pid": os.getpid(), **({"approx": True} if approx else {}),
           **({"interrupted": interrupted} if interrupted else {})}
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.parent / f".{out.name}-failed.json.tmp-{owner_tag()}"
        tmp.write_text(json.dumps(rec) + "\n", encoding="utf-8")
        os.replace(tmp, record_path(out))
    except OSError:
        pass
    return rec


def read_record(out: Path, identity: str | None) -> dict | None:
    """The record of a build of this same identity, whatever its age, or None. A record of another identity, or
    without one, does not apply."""
    try:
        rec = json.loads(record_path(out).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(rec, dict) or not isinstance(rec.get("at"), (int, float)):
        return None
    return None if identity is None or rec.get("identity") != identity else rec


def active_record(out: Path, identity: str | None) -> dict | None:
    """The record that holds this build back: it ran out of time, or was interrupted for the second time in a row,
    less than FAIL_HOLD seconds ago. None when there is none; a first interruption holds nothing back."""
    rec = read_record(out, identity)
    if rec is None or rec.get("interrupted") == 1:
        return None
    return rec if 0 <= time.time() - rec["at"] < FAIL_HOLD else None


def write_interrupted(out: Path, reason: str, identity: str, at: float | None = None, approx: bool = False) -> dict:
    """The record of a build stopped by a signal or killed. The first one lets the next run build once more; one that
    follows it, with no build of this identity ended in between (any end removes the record or replaces it), holds."""
    before = (read_record(out, identity) or {}).get("interrupted", 0)
    n = 1 + (before if isinstance(before, int) else 0)
    times = "" if n == 1 else " twice in a row" if n == 2 else f" {n} times in a row"
    return write_record(out, f"interrupted{times}: {reason}", identity, at=at, approx=approx, interrupted=n)


def rebuild_words(out: Path, identity: str) -> str:
    """For the line of a build that is made because the one before it was interrupted; "" for any other."""
    rec = read_record(out, identity) or {}
    return (f"; the last build was interrupted at{' about' if rec.get('approx') else ''} {_clock(rec['at'])}, so this run "
            "built it once more" if rec.get("interrupted") else "")


def no_build_words(out: Path, identity: str) -> str:
    """For --no-build: what the marker of a killed build, or the record of the last build of this identity, says about the
    next run. It reads both and changes neither."""
    with contextlib.suppress(OSError, ValueError, AttributeError):
        p = marker_path(out)
        m = json.loads(p.read_text(encoding="utf-8"))
        if m.get("phase") == "build" and owner_ended(m, p.stat().st_mtime):
            return "; a build was killed: the next run without --no-build builds it again, unless it was the second in a row"
    rec = active_record(out, identity)
    once = read_record(out, identity) or {}
    if rec is None and once.get("interrupted") == 1:
        return (f"; a build was interrupted at{' about' if once.get('approx') else ''} {_clock(once['at'])}: the next "
                "run without --no-build builds it once more")
    if rec is None:
        return ""
    n = rec.get("interrupted")
    what = "timed out at" if not n else "was interrupted " + ("twice" if n == 2 else f"{n} times") + " in a row, last at"
    return f"; a build {what} {_clock(rec['at'])}"


def marker_path(out: Path) -> Path:
    return out.parent / f".{out.name}-running.json"


class BuildMarker:
    """A build in progress: index/.<prong>-running.json holds the process, host, start, prong, what it builds
    (identity), its phase (preflight | build) and the process groups it started, each with a string its
    command line contains. Written before the build starts and removed when it ends; a later run that finds
    it and whose owner has ended treats it as a build that was killed (reap_marker)."""

    def __init__(self, out: Path, identity: str):
        self.path = marker_path(out)
        self.data = {"pid": os.getpid(), "host": HOST, "since": time.time(), "prong": out.name,
                     "identity": identity, "phase": "build", "groups": []}

    def write(self, **changes) -> None:
        self.data.update(changes)
        tmp = self.path.with_name(f"{self.path.name}.tmp-{owner_tag()}")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp.write_text(json.dumps(self.data) + "\n", encoding="utf-8")
            os.replace(tmp, self.path)
        except OSError:
            with contextlib.suppress(OSError):
                tmp.unlink()

    def add_group(self, pgid: int, token: str | None) -> None:
        self.data["groups"].append({"pgid": pgid, "token": token})
        self.write()

    def remove(self) -> None:
        try:
            if json.loads(self.path.read_text(encoding="utf-8")).get("pid") == os.getpid():
                self.path.unlink()
        except (OSError, ValueError, AttributeError):
            pass


def proc_cmdline(pid: int) -> str | None:
    """The command line of a process of this host, or None when it cannot be read (Linux /proc, macOS sysctl)."""
    try:
        if sys.platform.startswith("linux"):
            return Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode("utf-8", "replace")
        if sys.platform == "darwin":
            import ctypes
            import struct
            libc = ctypes.CDLL(None, use_errno=True)
            mib = (ctypes.c_int * 3)(1, 49, pid)          # CTL_KERN, KERN_PROCARGS2
            size = ctypes.c_size_t(0)
            if libc.sysctl(mib, 3, None, ctypes.byref(size), None, 0) != 0 or not size.value:
                return None
            buf = ctypes.create_string_buffer(size.value)
            if libc.sysctl(mib, 3, buf, ctypes.byref(size), None, 0) != 0:
                return None
            raw = buf.raw[:size.value]
            argc = struct.unpack("i", raw[:4])[0]
            parts = [x for x in raw[4:].split(b"\0") if x]  # the executable path, then the arguments
            return b" ".join(parts[1:argc + 1]).decode("utf-8", "replace")
    except Exception:  # noqa: BLE001 - a process whose command line cannot be read is never killed
        return None
    return None


def kill_orphans(groups: list) -> list[int]:
    """Kill the process groups a dead owner's marker lists, but only a group that still exists and whose leader
    (the process whose id is the group id) is in that group and runs a command line holding the recorded
    token; never a group whose leader cannot be read. Returns the group ids killed."""
    killed = []
    if WINDOWS:
        return killed
    for g in groups if isinstance(groups, list) else []:
        pgid, token = (g.get("pgid"), g.get("token")) if isinstance(g, dict) else (None, None)
        if not isinstance(pgid, int) or pgid <= 1 or not isinstance(token, str) or not token:
            continue
        try:
            if os.getpgid(pgid) != pgid or pgid == os.getpgid(0):
                continue
        except OSError:
            continue
        cmd = proc_cmdline(pgid)
        if cmd is None or token not in cmd:
            continue
        try:
            os.killpg(pgid, signal.SIGKILL)
            killed.append(pgid)
        except OSError:
            pass
    return killed


def reap_marker(out: Path) -> dict | None:
    """The marker of a build whose owner has ended (owner_ended): kill the orphaned groups it lists
    (kill_orphans, this host only), remove it, and return it with its last-written time ("seen"); None when
    there is no marker or its owner is alive. The marker is claimed by a rename: of several sessions that find it, one
    gets it, so one killed build counts once."""
    p = marker_path(out)
    try:
        mtime, text = p.stat().st_mtime, p.read_text(encoding="utf-8")
    except OSError:
        return None
    try:
        m = json.loads(text)
    except ValueError:
        m = None
    if not isinstance(m, dict):
        if time.time() - mtime > LOCK_STALE:
            p.unlink(missing_ok=True)
        return None
    if not owner_ended(m, mtime):
        return None
    mine = p.with_name(f"{p.name}.claimed-{os.urandom(6).hex()}")
    try:
        os.rename(p, mine)
    except OSError:                                # another session was first
        return None
    try:
        if mine.read_text(encoding="utf-8") != text:    # the marker of a new build, written since: put it back
            try:                                        # (its session may have written a newer one already)
                os.link(mine, p)
            except FileExistsError:
                pass
            except OSError:                             # no hard links here
                if not p.exists():
                    os.rename(mine, p)
            return None
    except (OSError, ValueError):
        return None
    finally:
        with contextlib.suppress(OSError):
            mine.unlink()
    if m.get("host") == HOST:
        m["killed"] = kill_orphans(m.get("groups"))
    m["seen"] = mtime
    return m


def record_cut(out: Path, cut: dict | None) -> None:
    """A killed build (a marker reap_marker returned) that was past its preflight: record it as interrupted, for the
    identity it was building."""
    if cut and cut.get("phase") == "build" and isinstance(cut.get("identity"), str):
        write_interrupted(out, "a previous session's build was killed", cut["identity"], at=cut["seen"], approx=True)


def record_under_lock(out: Path, identity: str, retry: bool) -> dict | None:
    """Marker and record as they are now that the lock is held: while this run waited, the session that held it can have
    been stopped or killed, or have run out of time. The record that holds the build back, or None; with --retry
    none does."""
    record_cut(out, reap_marker(out))
    return None if retry else active_record(out, identity)


def clear_record(out: Path, identity: str | None = None) -> None:
    """Remove the record; with `identity`, only a record of that identity (a restore or another session's
    build of one tree leaves the record of another tree in place)."""
    try:
        if identity is not None:
            rec = json.loads(record_path(out).read_text(encoding="utf-8"))
            if not isinstance(rec, dict) or rec.get("identity") != identity:
                return
        record_path(out).unlink()
    except (OSError, ValueError):
        pass


def drop_unfresh(out: Path, fresh, lock: bool = False) -> bool:
    """After a failed or held-back build there is no index: remove the one left at `out` unless `fresh()` says it
    passes its freshness check (a check that raises does not pass); a fresh index is never removed. The caller
    holds the prong's lock, or with `lock` it is taken here without waiting (a lock another session holds leaves
    the index alone). True when a fresh index is in place."""
    if not os.path.lexists(out):
        return False
    if lock:
        with Lock(out.parent / f".{out.name}.lock", wait=0) as held:
            return drop_unfresh(out, fresh) if held.held else False
    try:
        if fresh():
            return True
    except Exception:  # noqa: BLE001 - an index that cannot be checked is not vouched for
        pass
    shutil.rmtree(out, ignore_errors=True)
    return False


def _clock(t: float) -> str:
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(t))


def timeout_words(rec: dict, recorded: bool) -> str:
    until = _clock(rec["at"] + FAIL_HOLD)
    when = " at about " if rec.get("approx") else " at "
    head = f"{rec.get('reason', 'timed out')}{when}{_clock(rec['at'])}" if recorded else rec.get("reason", "timed out")
    return f"{head}; not retried by itself until {until}; to retry now, from the model root: {RETRY_CMD}"


def limit_words(what: str, limit: float, budget: float, budget_env: str, deadline: Deadline | None) -> str:
    """Why a build ran out of time: its own budget, or the run's deadline."""
    if limit >= budget or deadline is None:
        return f"timed out after {limit:g} s (the {what} budget; {budget_env} sets it)"
    return f"cut off after {limit:.0f} s by the run's {deadline.total:g} s deadline ({DEADLINE_ENV} sets it)"


def deferred_words(prong: str, left: float, deadline: Deadline | None) -> str:
    total = f"{deadline.total:g} s " if deadline is not None else ""
    return (f"the run's {total}deadline left {max(left, 0):.0f} s, too little to build the {prong} index; "
            f"the next {STATUS_CMD} builds it")


def tail(stderr: str, root: Path, agent_root: Path) -> str:
    """The last lines of a failed build's output, with local paths taken out."""
    lines = [ln.strip() for ln in stderr.strip().splitlines() if ln.strip()][-3:]
    text = " | ".join(lines) or "the build left no fresh index"
    return text.replace(str(agent_root), "<agent>").replace(str(root), "<model>")


def lock_wait(deadline: Deadline | None) -> float:
    """How long to wait for another session's lock: LOCK_WAIT, but never past what the deadline leaves."""
    return max(0.0, min(LOCK_WAIT, time_left(deadline) - RESERVE))


def gams_budget() -> float:
    return env_seconds(os.environ, GAMS_BUDGET_ENV, GAMS_TIMEOUT, GAMS_TIMEOUT)


def ensure_index(root: Path, out: Path, cache: Path, agent_root: Path = REPO, build: bool = True,
                 build_args: tuple[str, ...] = (), retry: bool = False,
                 deadline: Deadline | None = None) -> tuple[str, str, dict]:
    """(fresh | restored | built | busy | deferred | failed | stale | missing, detail, identity of the tree)."""
    if retry and build:
        clear_record(out)                          # --retry: the record goes first
    if build:                                      # --no-build changes no file
        sweep_leftovers(out.parent, cache=cache)
        record_cut(out, reap_marker(out))          # a build killed in an earlier session
    ident = builder.identity(root)
    key = cache_key(ident)
    state, why = builder.check_index(out, root, ident)
    if state == "fresh":
        return state, why, ident
    rec = active_record(out, key)
    if not build:
        return state, why + no_build_words(out, key), ident
    cached = [cache / kind / key for kind in ("clean", "dirty") if (cache / kind / key).is_dir()]

    def is_fresh():
        return builder.check_index(out, root, ident)[0] == "fresh"
    if rec and not cached:                         # a checked cached index is restored whatever the record says
        if drop_unfresh(out, is_fresh, lock=True):     # the record holds: an index left from before is not served
            return "fresh", "", ident
        return "failed", timeout_words(rec, recorded=True), ident
    with Lock(out.parent / f".{out.name}.lock", wait=lock_wait(deadline)) as lock:
        if not lock.held:                          # never build without the lock
            if builder.check_index(out, root, ident)[0] == "fresh":
                return "fresh", "", ident
            return "busy", f"{lock.who()}; {why}", ident
        if builder.check_index(out, root, ident)[0] == "fresh":   # another session built it meanwhile
            clear_record(out, key)
            return "fresh", "", ident
        for kept in cached:                        # the same content may have been built before its commit
            try:
                good = builder.check_index(kept, root, ident)[0] == "fresh"
            except (OSError, ValueError):
                good = False
            if good:
                copy_in(kept, out)
                os.utime(kept)
                clear_record(out, key)
                return "restored", why, ident
            shutil.rmtree(kept, ignore_errors=True)   # under the right key but not an index of this tree: refuse it
        rec = record_under_lock(out, key, retry)
        if rec:
            drop_unfresh(out, is_fresh)                # not fresh (checked above under this lock): removed
            return "failed", timeout_words(rec, recorded=True), ident
        budget = gams_budget()
        left = time_left(deadline) - RESERVE
        limit = min(budget, left)
        if left < MIN_START:                       # the deadline, not a small budget, leaves too little
            return "deferred", deferred_words("gams", left, deadline), ident
        out.parent.mkdir(parents=True, exist_ok=True)
        work = None
        marker = BuildMarker(out, key)
        again = rebuild_words(out, key)
        t0 = time.time()
        try:
            marker.write(phase="build")
            work = Path(tempfile.mkdtemp(dir=out.parent, prefix=f".{out.name}-building-{owner_tag()}-"))
            try:                                   # the previous counts, for the build's own sharp-drop check
                shutil.copy(out / "MANIFEST.json", work / "MANIFEST.json")
            except OSError:
                pass
            sha = [] if builder.magpie_sha(root) or "--sha" in build_args else ["--sha", "tree-" + ident["content_hash"][:12]]
            try:
                rc, _, err = run_group([sys.executable, str(GAMS_BUILD), "--out", str(work), "--gams-root", str(root),
                                        *sha, *build_args],
                                       timeout=limit, marker=marker, token=str(work))
                fresh = rc == 0 and builder.check_index(work, root, ident)[0] == "fresh"
                if fresh:
                    swap_in(work, out)
            except (subprocess.TimeoutExpired, DeadlineHit) as cut:
                shutil.rmtree(out, ignore_errors=True)
                reason = (limit_words("GAMS", limit, budget, GAMS_BUDGET_ENV, deadline) if isinstance(cut, subprocess.TimeoutExpired)
                          else f"cut off by the run's {deadline.total if deadline else DEADLINE:g} s deadline ({DEADLINE_ENV} sets it)")
                rec = write_record(out, reason, key)
                return "failed", timeout_words(rec, recorded=False), ident
            except Interrupted as stop:
                drop_unfresh(out, is_fresh)                     # the lock is still held: the old index goes too
                write_interrupted(out, f"this session's build was stopped by signal {stop.signum}", key)
                raise
            if not fresh:
                shutil.rmtree(out, ignore_errors=True)          # no index is in place, and none is left to be opened
                clear_record(out)                               # a failure that did not run out of time holds nothing
                return "failed", f"exit {rc}: " + tail(err, root, agent_root), ident
        finally:
            if work is not None:
                shutil.rmtree(work, ignore_errors=True)
            marker.remove()
        clear_record(out)
        try:                                       # the index is in place; keeping a copy is a convenience
            copy_in(out, cache / bucket(ident) / key)
            evict(cache)
        except (OSError, DeadlineHit):
            pass
        return "built", f"{why}{again}; {time.time() - t0:.0f} s", ident


# ---- the R prong: index/r, built from the package clones (and, for two products, the input data) ----

def _sha256(f: Path) -> str:
    return hashlib.sha256(f.read_bytes()).hexdigest()


def r_inputs(root: Path) -> dict | None:
    """What boundary.json and liveness.json read besides the clones: the input data on disk (input/info.txt
    and the file names in the model's input folders) and the model scripts liveness.json scans. None when
    there is no input data (no input/info.txt)."""
    info = root / "input" / "info.txt"
    if not info.is_file():
        return None
    data = hashlib.sha256(info.read_bytes())
    for pat in ("modules/*/input", "modules/*/*/input", "input"):
        for d in sorted(root.glob(pat)):
            if d.is_dir():
                for name in sorted(q.name for q in d.iterdir()):
                    data.update(f"{d.relative_to(root)}/{name}\n".encode())
    scripts = hashlib.sha256()
    for rel in ("scripts/start", "scripts/calibration", "scripts/extra", "scripts/output", "config/default.cfg"):
        q = root / rel
        files = [q] if q.is_file() else sorted(f for f in q.rglob("*") if f.is_file()) if q.is_dir() else []
        for f in files:
            scripts.update(str(f.relative_to(root)).encode() + b"\0" + f.read_bytes())
    return {"data": data.hexdigest()[:16], "model_scripts": scripts.hexdigest()[:16]}


def r_identity(root: Path, repo: Path) -> dict:
    gen = hashlib.sha256()
    for rel in R_GENERATOR:
        f = repo / rel
        gen.update(rel.encode() + b"\0" + (f.read_bytes() if f.is_file() else b"<absent>") + b"\0")
    return {"generator": gen.hexdigest()[:16], "inputs": r_inputs(root)}


def r_pins(repo: Path) -> dict:
    try:
        pk = json.loads((repo / "preproc" / "project" / "version_pins.json").read_text(encoding="utf-8")).get("packages")
        return pk if isinstance(pk, dict) else {}
    except (OSError, ValueError, AttributeError):
        return {}


def r_sources(repo: Path) -> Path:
    """The clone folder the check looks at and the build is handed (--sources); never a path stored in
    version_pins.json or clone_state.json."""
    return repo / "preproc" / ".cache" / "sources"


def r_lock(root: Path, repo: Path) -> tuple[Path, str] | None:
    """The version source the clones are judged against, found as clone_packages.py finds it."""
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            return r_fresh.resolve_version_source(repo / "preproc", None, root=root)
    except SystemExit:
        return None


def fresh_reason(lines: list[str], clones: bool = False) -> str:
    """The freshness rule's verdict and first finding as one phrase; about the clones, not an index, when asked."""
    head = lines[0].strip().removeprefix("STALE: ").rstrip(":") if lines else "no verdict"
    first = next((ln.strip() for ln in lines[1:] if not ln.strip().startswith("Remediation")), "")
    text = f"{head}: {first}" if first else head
    if clones:
        text = (text.replace("the index drifts from", "the clones differ from").replace("index built against", "clone at")
                .replace("index built from", "clone at"))
    return text


def r_indexed_packages(repo: Path) -> list[str]:
    """The packages build_index.R parses (its PACKAGES vector), read, not run; [] when it cannot be read."""
    try:
        m = re.search(r"^PACKAGES\s*<-\s*c\((.*?)\)", (repo / "preproc" / "scripts" / "build_index.R").read_text(encoding="utf-8"),
                      re.M | re.S)
    except OSError:
        return []
    return re.findall(r'"([^"]+)"', m.group(1)) if m else []


def index_list_divergence(repo: Path) -> str:
    """"" when build_index.R's PACKAGES is clone_packages.py's PACKAGES without its NOT_INDEXED (both read, not run);
    else what differs. A package added to the clone set must either be parsed into index/r or be named not indexed."""
    import ast
    try:
        tree = ast.parse((repo / "preproc" / "scripts" / "clone_packages.py").read_text(encoding="utf-8"))
    except (OSError, SyntaxError) as err:
        return f"clone_packages.py could not be read: {err}"
    lists: dict[str, list] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.List):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id in ("PACKAGES", "NOT_INDEXED"):
                    lists[t.id] = [e.value for e in node.value.elts if isinstance(e, ast.Constant)]
    cloned, skipped, indexed = lists.get("PACKAGES", []), lists.get("NOT_INDEXED", []), r_indexed_packages(repo)
    want = [p for p in cloned if p not in skipped]
    parts = []
    if not cloned or not indexed:
        parts.append("a list is empty or could not be read (clone_packages.py PACKAGES, build_index.R PACKAGES)")
    if [p for p in skipped if p not in cloned]:
        parts.append("NOT_INDEXED names packages not cloned: " + ", ".join(p for p in skipped if p not in cloned))
    if [p for p in want if p not in indexed]:
        parts.append("cloned, not indexed and not in NOT_INDEXED: " + ", ".join(p for p in want if p not in indexed))
    if [p for p in indexed if p not in want]:
        parts.append("in build_index.R but not cloned, or in NOT_INDEXED: " + ", ".join(p for p in indexed if p not in want))
    return "; ".join(parts)


def _strip_comment(line: str) -> str:
    """An R line without its comment: the first # outside a string."""
    quote = None
    i = 0
    while i < len(line):
        c = line[i]
        if quote:
            if c == "\\":
                i += 1
            elif c == quote:
                quote = None
        elif c in "\"'`":
            quote = c
        elif c == "#":
            return line[:i]
        i += 1
    return line


R_STRING = re.compile(r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'')
R_LOAD_CALL = re.compile(r"\b(library|require|requireNamespace|loadNamespace)\(\s*([\"']?)([A-Za-z][A-Za-z0-9.]*)\2")
R_QUALIFIED = re.compile(r"(?<![A-Za-z0-9._])([A-Za-z][A-Za-z0-9.]*):::?(?=[A-Za-z._`])")


def r_code_packages(code: str) -> set[str]:
    """The packages one line of R code loads or uses: library(), require(), requireNamespace(), loadNamespace()
    with a package name (a variable, as with character.only = TRUE, is skipped), and pkg::f / pkg:::f outside
    strings and comments."""
    code = _strip_comment(code)
    found = set()
    for m in R_LOAD_CALL.finditer(code):
        fn, quoted, name = m.groups()
        close = code.find(")", m.end())
        rest = code[m.end(): close if close >= 0 else len(code)]
        if not quoted and (fn in ("requireNamespace", "loadNamespace") or "character.only" in rest):
            continue                               # a variable holding the name, not a name
        found.add(name)
    found.update(R_QUALIFIED.findall(R_STRING.sub('""', code)))
    return found


def r_script_packages(repo: Path) -> list[str]:
    """The R packages the index scripts load or use (r_code_packages over build_index.R, boundary_map_builder.R
    and the lib/ files they source), read, not run. jsonlite is always among them: both scripts write their
    products with it."""
    found = {"jsonlite"}
    files = [repo / rel for rel in R_SCRIPTS]
    seen = set()
    while files:
        f = files.pop()
        if f in seen or not f.is_file():
            continue
        seen.add(f)
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            found |= r_code_packages(line)
            for lib in re.findall(r'source\(file\.path\([^)]*"lib",\s*"([^"]+\.R)"', _strip_comment(line)):
                files.append(repo / "preproc" / "scripts" / "lib" / lib)
    return sorted(found)


def r_clone_record(repo: Path, pins: dict | None = None) -> dict:
    """The clone state of every package the build covers (build_index.R's list and every pinned package):
    the clone's git commit, "absent" when there is no clone with an R/ folder, or "not-git:<hash>" for a
    clone that is not a git checkout; and the pinned set. Any change makes an index stale."""
    pins = r_pins(repo) if pins is None else pins
    src = r_sources(repo)
    cover = sorted(set(r_indexed_packages(repo)) | set(pins))
    heads = r_fresh.clone_heads(src, [p for p in cover if (src / p / "R").is_dir()])
    clones = {}
    for p in cover:
        rdir = src / p / "R"
        if not rdir.is_dir():
            clones[p] = "absent"
        elif p in heads:
            clones[p] = heads[p]
        else:
            h = hashlib.sha256()                   # what build_index.R reads: R/ and NAMESPACE
            for f in sorted(rdir.rglob("*")) + [src / p / "NAMESPACE"]:
                if f.is_file():
                    h.update(str(f.relative_to(src / p)).encode() + b"\0" + f.read_bytes())
            clones[p] = "not-git:" + h.hexdigest()[:16]
    return {"clones": clones, "pinned": sorted(pins)}


def clone_change(then: dict, now: dict) -> str | None:
    """Why the clone record differs, in words, or None."""
    if then.get("pinned") != now["pinned"]:
        return "the pinned packages changed since this index was built"
    old, new = then.get("clones"), now["clones"]
    if not isinstance(old, dict):
        return "the index does not record the state of the package clones (built by an older status command)"

    def say(v):
        return "no clone" if v in (None, "absent") else "a copy that is not a git checkout" if str(v).startswith("not-git:") \
            else f"a clone at {str(v)[:12]}"
    diff = [f"{p}: {say(old.get(p))} then, {say(new.get(p))} now" for p in sorted(set(old) | set(new)) if old.get(p) != new.get(p)]
    if not diff:
        return None
    return "the package clones changed since this index was built (" + "; ".join(diff[:3]) \
        + (f"; {len(diff) - 3} more" if len(diff) > 3 else "") + ")"


CLONE_ASK = "ask the user first, it needs the network"


def clone_command(root: Path, repo: Path) -> str:
    """What to run to make the package clones, as the r line gives it: cloning needs the network and the user's word,
    and the pins it clones at are those clone_packages.py would find (input/renv.lock, else renv.lock, else the pins
    an earlier run recorded on this machine). With none of them there is nothing to clone at."""
    lock = r_lock(root, repo)
    if lock is None:
        return ("there are no pins to clone at: the model root has no input/renv.lock and no renv.lock, and no earlier "
                "clone run on this machine recorded any; ask the user for the lockfile the input data were made with, "
                f"then, with their word ({CLONE_ASK}), {CLONE_CMD} --renv-lock <that file>, then {STATUS_CMD}")
    path, kind = lock
    if kind == "snapshot":
        note = (" (the model root has no input/renv.lock and no renv.lock: it clones at the pins an earlier clone run "
                "recorded on this machine, which nothing verifies)")
    elif Path(path).name == "renv.lock" and Path(path).parent.name != "input":
        note = (" (the model root has no input/renv.lock: it clones at the pins of renv.lock, which pins the model's own "
                "R library, not the preprocessing that made the input data)")
    else:
        note = ""
    return f"{CLONE_ASK}: {CLONE_CMD}{note}, then {STATUS_CMD}"


def r_prereqs(root: Path, repo: Path, path_env: str) -> tuple[dict | None, tuple[str, str] | None]:
    """(what the build uses, None) or (None, (why the R index cannot be built here, the command that would build it)).
    These checks need no R; the R preflight (r_preflight) runs just before a build."""
    rscript = shutil.which("Rscript", path=path_env)
    if not rscript:
        return None, ("no R: Rscript is not on PATH", f"install R so that Rscript is on PATH, then {STATUS_CMD}")
    pins = r_pins(repo)
    src = r_sources(repo)
    have = [p for p in sorted(pins) if (src / p / "R").is_dir()]
    if not have:
        return None, ("no package clones (preproc/.cache/sources/ holds none, or preproc/project/version_pins.json is missing)",
                      clone_command(root, repo))
    lock = r_lock(root, repo)
    if lock is None:
        return None, ("no version source for the clones (no input/renv.lock or renv"
                      ".lock in the model root, and no pins recorded by an earlier clone run in preproc/project/version_pins.json)", clone_command(root, repo))
    record = {"package_versions": {p: pins[p].get("version") for p in have if isinstance(pins[p], dict)},
              "package_shas": r_fresh.clone_heads(src, have)}
    try:
        ok, lines = r_fresh.check(record, repo / "preproc", *lock)
    except Exception as err:  # noqa: BLE001 - a version source of the wrong shape is a missing prerequisite
        name = lock[0].name
        return None, (f"the version source {name} cannot be read ({type(err).__name__}: {err})",
                      f"ask the user to check {name} (the lockfile the clones are pinned against), then {STATUS_CMD}")
    if not ok:
        return None, ("the package clones are not the versions the lockfile pins (" + fresh_reason(lines, clones=True) + ")",
                      clone_command(root, repo))
    return {"rscript": rscript, "pins": pins, "src": src}, None


def check_r_index(out: Path, root: Path, repo: Path, ident: dict, now: dict | None = None) -> tuple[str, str, dict]:
    """(fresh | stale | missing, reason, manifest). Cheap: hashes files and asks git for the clones' commits.
    `now`: the clone record (r_clone_record) when the caller has it."""
    mf = out / "MANIFEST.json"
    if not mf.is_file():
        return "missing", ("no index on disk" if not out.exists() else
                           f"no MANIFEST.json in {out.name}/ (built by hand, or a build that did not finish)"), {}
    try:
        man = json.loads(mf.read_text(encoding="utf-8"))
        if not isinstance(man, dict):
            raise ValueError
    except (OSError, ValueError):
        return "missing", f"MANIFEST.json in {out.name}/ cannot be read (a build that did not finish)", {}
    if man.get("generator") != ident["generator"]:
        return "stale", "the R index scripts changed since this index was built", man
    for name, digest in (man.get("files") or {}).items():
        f = out / name
        if not f.is_file() or _sha256(f) != digest:
            return "stale", f"{name} is missing or was altered after the build", man
    listed = set(man.get("files") or {}) | {"MANIFEST.json"}
    for f in sorted(out.iterdir()):
        if f.name not in listed and not f.name.startswith("."):
            return "stale", f"{f.name} is in the index directory but was not written by this build", man
    if man.get("inputs") != ident["inputs"]:
        return "stale", ("input data is on disk now" if man.get("inputs") is None else
                         "no input data on disk now" if ident["inputs"] is None else
                         "the input data or the model scripts changed since this index was built"), man
    lock = r_lock(root, repo)
    if lock is None:
        return "stale", ("no version source for the clones (no input/renv.lock or renv"
                         ".lock in the model root, and no pins recorded by an earlier clone run in preproc/project/version_pins.json)"), man
    now = r_clone_record(repo) if now is None else now
    try:
        log = json.loads((out / "build_log.json").read_text(encoding="utf-8"))
        current = {p: h for p, h in now["clones"].items()
                   if p in (log.get("package_shas") or {}) and re.fullmatch(r"[0-9a-f]{40}", h)}
        ok, lines = r_fresh.check(log, repo / "preproc", *lock, current)
    except (OSError, ValueError, KeyError, AttributeError, TypeError) as err:
        return "stale", f"build_log.json cannot be checked: {err}", man
    if not ok:
        return "stale", fresh_reason(lines), man
    change = clone_change(man, now)
    if change:
        return "stale", change, man
    return "fresh", "", man


def r_product_problem(work: Path, names: tuple[str, ...]) -> str | None:
    """Why the products just built cannot be served, or None: each must exist, be a JSON object and hold
    a non-empty count."""
    for name in names:
        f = work / name
        if not f.is_file():
            return f"{name} was not written"
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return f"{name} is not valid JSON"
        key, empty = R_COUNTS[name]
        if not isinstance(d, dict) or key not in d:
            return f"{name} came out empty (no {key} field)"
        if empty and not d[key]:
            return f"{name} came out empty ({empty})"
        if name == "boundary.json" and not (d.get("summary") or {}).get("total_magpie_inputs"):
            return "boundary.json came out empty (it found no MAgPIE input files)"
    return None


class MissingRPackage(Exception):
    """A build step stopped because R has no package of this name (R's "there is no package called 'X'")."""

    def __init__(self, name: str):
        super().__init__(name)
        self.name = name


NO_PACKAGE = re.compile(r"there is no package called [\u2018'\"`]([A-Za-z][A-Za-z0-9.]*)[\u2019'\"`]")


def install_hint(pkgs: list[str]) -> str:
    vec = ", ".join(f'"{p}"' for p in pkgs)
    return (f"ask the user to install them for that R (from outside the model folder: Rscript --vanilla -e "
            f"'install.packages(c({vec}), repos = \"https://cloud.r-project.org\")'), then {STATUS_CMD}")


def r_step(cmd: list[str], env: dict, cwd: Path, root: Path, repo: Path, until: float,
           marker: BuildMarker | None = None, token: str | None = None) -> str | None:
    """None when the step exits 0, else why. Raises subprocess.TimeoutExpired when its time (until, a
    time.monotonic() value) runs out, and MissingRPackage when R says it has no package of some name."""
    try:
        rc, out, err = run_group(cmd, until - time.monotonic(), cwd=cwd, env=env, marker=marker, token=token)
    except OSError as e:
        return tail(str(e), root, repo)
    if rc != 0:
        m = NO_PACKAGE.search(err + "\n" + out)
        if m:
            raise MissingRPackage(m.group(1))
        return f"exit {rc}: " + tail(err if err.strip() else out, root, repo)
    return None


def outside_cwd() -> tuple[Path, bool]:
    """(a working directory for R that is not inside a model tree, whether it was made here). R started
    inside the model tree reads the model's .Rprofile, which activates renv (and can hang or install);
    --vanilla skips it too, and this keeps R out of the tree even so."""
    d = Path(tempfile.mkdtemp(prefix=f"r-index-cwd-{owner_tag()}-")).resolve()
    if find_magpie_root(d) is None:
        return d, True
    shutil.rmtree(d, ignore_errors=True)            # the temporary folder is inside a model tree: use the file system root
    return Path(os.path.abspath(os.sep)), False


def r_preflight(rscript: str, env: dict, cwd: Path, root: Path, repo: Path, until: float,
                marker: BuildMarker | None = None, pkgs: list[str] | None = None) -> tuple[str, str] | None:
    """Ask R, started exactly as the build starts it, to start (and make its temporary folder) and to load
    every package the index scripts load (`pkgs`, by default those of the R index scripts). (why it cannot
    build here, what to do) or None. Raises
    subprocess.TimeoutExpired when its time (until, a time.monotonic() value) runs out. Each call carries a
    token in its expression, so that a marker can name it (kill_orphans)."""
    def first_line(err: str, out: str) -> str:
        lines = [ln.strip() for ln in (err or out).splitlines() if ln.strip()] or ["no message"]
        text = lines[0] + (f" {lines[1]}" if lines[0].endswith(":") and len(lines) > 1 else "")   # "Error in x :" goes on
        return text.replace(str(repo), "<agent>").replace(str(root), "<model>")
    rs = [rscript, "--vanilla", "-e"]
    token = f"r-index-preflight-{owner_tag()}-{os.urandom(4).hex()}"
    rc, out, err = run_group(rs + [f'invisible("{token}")'], until - time.monotonic(), cwd=cwd, env=env,
                             marker=marker, token=token)
    if rc != 0:
        return (f"R cannot start here (Rscript --vanilla exits {rc}: {first_line(err, out)})",
                f"fix that R start-up (a TMPDIR that R can write to, a working R installation), then {STATUS_CMD}")
    pkgs = r_script_packages(repo) if pkgs is None else pkgs
    expr = (f'invisible("{token}"); p <- c(' + ", ".join(f'"{p}"' for p in pkgs) + "); m <- p[!vapply(p, "
            "requireNamespace, logical(1), quietly = TRUE)]; if (length(m)) { cat(m, sep = \" \"); "
            "quit(save = \"no\", status = 3) }")
    rc, out, err = run_group(rs + [expr], until - time.monotonic(), cwd=cwd, env=env, marker=marker, token=token)
    if rc == 3:
        missing = out.split() or pkgs
        return (f"R packages the index scripts load are not installed for Rscript --vanilla outside renv: {', '.join(missing)}",
                install_hint(missing))
    if rc != 0:
        return (f"R cannot check its packages (exit {rc}: {first_line(err, out)})", f"fix that R, then {STATUS_CMD}")
    return None


def input_command(root: Path) -> str:
    """How input data is fetched, only as the model tree shows it; never a guessed command."""
    if (root / DOWNLOAD_SCRIPT).is_file():
        return ("ask the user first; it downloads input data into the model folder: "
                f"Rscript {DOWNLOAD_SCRIPT} (run in the model folder), then {STATUS_CMD}")
    return NO_INPUT_CMD


def r_coverage(work: Path, repo: Path, pins: dict, clones: dict) -> dict:
    """What the index lacks: build_index.R's packages that have no clone or no pin, and the files R could not
    parse (build_log.json, and boundary.json's own list)."""
    log = json.loads((work / "build_log.json").read_text(encoding="utf-8"))
    indexed = r_indexed_packages(repo) or sorted(pins)
    errs = [e for e in (log.get("parse_errors") or []) if isinstance(e, dict)]
    not_pinned = sorted({str(e.get("file")) for e in errs if "not listed in" in str(e.get("error"))})
    no_r = {str(e.get("file", "")).split("/")[0] for e in errs if "R/ directory missing" in str(e.get("error"))}
    no_clone = sorted(no_r | {p for p, v in clones.items() if v == "absent" and p in pins})
    unparsed = {str(e.get("file")) for e in errs
                if "not listed in" not in str(e.get("error")) and "R/ directory missing" not in str(e.get("error"))}
    try:
        b = json.loads((work / "boundary.json").read_text(encoding="utf-8"))
        unparsed |= {str(f) for f in (b.get("parse_error_files") or [])}
    except (OSError, ValueError, AttributeError):
        pass
    parsed = log.get("packages_parsed")
    parsed = len(parsed) if isinstance(parsed, list) else len(log.get("package_versions") or {})
    return {"packages": len(indexed), "parsed": parsed, "no_clone": no_clone, "not_pinned": not_pinned,
            "unparsed": sorted(unparsed)}


def r_build(work: Path, root: Path, repo: Path, ident: dict, pre: dict, env: dict, cwd: Path,
            until: float, marker: BuildMarker | None = None) -> tuple[str | None, dict | None]:
    """Build every product the prerequisites allow into `work`. (failure reason, None) or (None, skipped).
    Raises subprocess.TimeoutExpired when its time runs out, MissingRPackage when R lacks a package."""
    scripts = repo / "preproc" / "scripts"
    rs = [pre["rscript"], "--vanilla"]
    src = ["--sources", str(pre["src"])]
    mk = {"marker": marker, "token": str(work)}
    err = r_step(rs + [str(scripts / "build_index.R"), "--out", str(work), *src], env, cwd, root, repo, until, **mk)
    if err:
        return f"build_index.R: {err}", None
    bad = r_product_problem(work, R_CORE)
    if bad:
        return bad, None
    skipped = None
    if ident["inputs"] is None:
        skipped = {"products": list(R_INPUT), "reason": "no input data (input/info.txt is missing)",
                   "command": input_command(root)}
    else:
        err = r_step(rs + [str(scripts / "boundary_map_builder.R"), "--out", str(work), *src], env, cwd, root, repo, until, **mk)
        if err:
            return f"boundary_map_builder.R: {err}", None
        err = r_step([sys.executable, str(scripts / "build_liveness.py"), "--index-dir", str(work), *src],
                     env, cwd, root, repo, until, **mk)
        if err:
            return f"build_liveness.py: {err}", None
        bad = r_product_problem(work, R_INPUT)
        if bad:
            return bad, None
    lock = r_lock(root, repo)
    log = json.loads((work / "build_log.json").read_text(encoding="utf-8"))
    current = r_fresh.clone_heads(pre["src"], (log.get("package_shas") or {}).keys())
    ok, lines = r_fresh.check(log, repo / "preproc", *lock, current) if lock else (False, ["no version source"])
    if not ok:
        return "the build does not match the pins: " + fresh_reason(lines), None
    return None, skipped


def r_budget(env: dict) -> float:
    return env_seconds(env, R_BUDGET_ENV, R_BUDGET, R_BUDGET)


def r_key(ident: dict, clones: dict) -> str:
    """What an R build builds: the generator, the input data and model scripts, and the clone record."""
    return hashlib.sha256(json.dumps([ident, clones], sort_keys=True, default=str).encode()).hexdigest()[:16]


def _fresh(man: dict) -> dict:
    return {"state": "fresh", "detail": "", "skipped": man.get("skipped"), "coverage": man.get("coverage")}


WINDOWS_ABSENT = ("building the R index is not supported on Windows in this release",
                  "work from the package source (preproc/.cache/sources/), or build it on macOS or Linux")


def ensure_r_index(root: Path, out: Path = R_INDEX, repo: Path = REPO, build: bool = True,
                   env: dict | None = None, retry: bool = False, deadline: Deadline | None = None) -> dict:
    """The R prong. state: fresh | built | busy | deferred | absent | failed | stale | missing (the last two
    only without building). A build runs in a directory beside `out` and is moved into place only when every
    product it should have made is there and not empty and the build passes the freshness check; a failed
    build leaves no index directory."""
    env = dict(os.environ if env is None else env)
    if retry and build:
        clear_record(out)                          # --retry: the record goes first
    if build:                                      # --no-build changes no file
        sweep_leftovers(out.parent)
        record_cut(out, reap_marker(out))          # a build killed in an earlier session
    ident = r_identity(root, repo)
    pins = r_pins(repo)
    clones = r_clone_record(repo, pins)
    state, why, man = check_r_index(out, root, repo, ident, clones)
    if state == "fresh":
        return _fresh(man)
    pre, absent = (None, WINDOWS_ABSENT) if WINDOWS else r_prereqs(root, repo, env.get("PATH", ""))
    key = r_key(ident, clones)
    rec = active_record(out, key)
    if not build:
        if absent and not out.exists():
            return {"state": "absent", "detail": absent[0], "command": absent[1]}
        return {"state": state, "detail": why + (f"; it cannot be built here: {absent[0]}; to build it: {absent[1]}" if absent else "")
                + no_build_words(out, key)}
    if rec and not absent and not retry:           # a missing prerequisite is said first: it is what to fix
        if drop_unfresh(out, lambda: check_r_index(out, root, repo, ident, clones)[0] == "fresh", lock=True):
            return _fresh(check_r_index(out, root, repo, ident, clones)[2])
        return {"state": "failed", "detail": timeout_words(rec, recorded=True), "recorded": True}
    with Lock(out.parent / f".{out.name}.lock", wait=lock_wait(deadline)) as lock:
        if not lock.held:                          # never build without the lock
            state, why, man = check_r_index(out, root, repo, ident, clones)
            if state == "fresh":
                return _fresh(man)
            return {"state": "busy", "detail": f"{lock.who()}; {why}"}
        state, why, man = check_r_index(out, root, repo, ident, clones)
        if state == "fresh":                       # another session built it meanwhile
            clear_record(out, key)
            return _fresh(man)
        if absent:
            return _r_absent(out, absent, why)
        rec = record_under_lock(out, key, retry)
        if rec:
            shutil.rmtree(out, ignore_errors=True)     # not fresh (checked above under this lock)
            return {"state": "failed", "detail": timeout_words(rec, recorded=True), "recorded": True}
        try:
            return _r_build_locked(root, out, repo, ident, pre, env, why, clones, key, deadline)
        except Exception as err:  # noqa: BLE001 - an unexpected error in a build is a failed build, not a crash
            shutil.rmtree(out, ignore_errors=True)
            return {"state": "failed", "detail": f"{type(err).__name__}: " + tail(str(err), root, repo)}


def _r_absent(out: Path, absent: tuple[str, str], why: str) -> dict:
    """A prerequisite is missing: an index that does not describe these clones is not served, and a record is
    moot (what to fix is the prerequisite)."""
    had = out.exists()
    shutil.rmtree(out, ignore_errors=True)
    clear_record(out)
    return {"state": "absent", "detail": absent[0], "command": absent[1], "removed": why if had else None}


def _r_build_locked(root: Path, out: Path, repo: Path, ident: dict, pre: dict, env: dict, why: str,
                    clones: dict, key: str, deadline: Deadline | None) -> dict:
    budget = r_budget(env)
    left = time_left(deadline) - RESERVE
    limit = min(budget, left)
    if left < MIN_START:                           # the deadline, not a small budget, leaves too little
        return {"state": "deferred", "detail": deferred_words("r", left, deadline)}
    start = time.monotonic()
    until = start + limit
    cap = env_seconds(env, PREFLIGHT_ENV, PREFLIGHT_CAP, PREFLIGHT_CAP)
    pf_limit = min(cap, limit)                     # its own cap, the R budget, or what the deadline leaves
    pf_until = start + pf_limit
    out.parent.mkdir(parents=True, exist_ok=True)
    work = cwd = None
    made = False
    marker = BuildMarker(out, key)
    again = rebuild_words(out, key)
    t0 = time.time()
    try:
        marker.write(phase="preflight")
        work = Path(tempfile.mkdtemp(dir=out.parent, prefix=f".{out.name}-building-{owner_tag()}-"))
        cwd, made = outside_cwd()
        renv = dict(env, MAGPIE_DIR=str(root))
        if made:
            renv["TMPDIR"] = str(cwd)                 # R's own temporary folder goes where the clean-up removes it
        try:
            pf = r_preflight(pre["rscript"], renv, cwd, root, repo, pf_until, marker)
        except (subprocess.TimeoutExpired, DeadlineHit) as cut:
            if isinstance(cut, subprocess.TimeoutExpired) and left >= min(cap, budget):   # not the deadline: R
                return _r_absent(out, (f"R did not respond within {pf_limit:g} s; the build did not start",
                                       f"check that Rscript --vanilla -e 'library(jsonlite)' returns at once when run "
                                       f"from outside the model folder (an R library on a slow network drive, or an R "
                                       f"that waits for input, can hold it), then {STATUS_CMD}"), why)
            total = f"{deadline.total:g} s " if deadline is not None else ""
            return {"state": "deferred", "detail": f"the run's {total}deadline ran out while R was starting ({DEADLINE_ENV} "
                                                   f"sets it); the next {STATUS_CMD} builds it"}
        if pf:
            return _r_absent(out, pf, why)
        marker.write(phase="build")
        try:
            err, skipped = r_build(work, root, repo, ident, pre, renv, cwd, until, marker)
        except (subprocess.TimeoutExpired, DeadlineHit) as cut:
            shutil.rmtree(out, ignore_errors=True)
            reason = (limit_words("R", limit, budget, R_BUDGET_ENV, deadline) if isinstance(cut, subprocess.TimeoutExpired)
                      else f"cut off by the run's {deadline.total if deadline else DEADLINE:g} s deadline ({DEADLINE_ENV} sets it)")
            rec = write_record(out, reason, key)
            return {"state": "failed", "detail": timeout_words(rec, recorded=False), "timeout": True}
        except MissingRPackage as miss:
            return _r_absent(out, (f"an R package the index scripts use is not installed for Rscript --vanilla outside "
                                   f"renv: {miss.name} (R: there is no package called '{miss.name}')",
                                   install_hint([miss.name])), why)
        except Interrupted as stop:
            drop_unfresh(out, lambda: check_r_index(out, root, repo, ident, clones)[0] == "fresh")   # lock still held
            write_interrupted(out, f"this session's build was stopped by signal {stop.signum}", key)
            raise
        if err:
            shutil.rmtree(out, ignore_errors=True)    # no index is in place, and none is left to be opened
            clear_record(out)                         # a failure that did not run out of time holds nothing
            return {"state": "failed", "detail": err}
        coverage = r_coverage(work, repo, pre["pins"], clones["clones"])
        files = sorted(f.name for f in work.iterdir() if f.is_file() and not f.name.startswith("."))
        man = {"generator": ident["generator"], "inputs": ident["inputs"], "skipped": skipped, "coverage": coverage,
               **clones, "files": {n: _sha256(work / n) for n in files}}
        (work / "MANIFEST.json").write_text(json.dumps(man, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        swap_in(work, out)
        clear_record(out)
    finally:
        if work is not None:
            shutil.rmtree(work, ignore_errors=True)
        if made:
            shutil.rmtree(cwd, ignore_errors=True)
        marker.remove()
    return {"state": "built", "detail": f"{why}{again}; {time.time() - t0:.0f} s", "skipped": skipped, "coverage": coverage}


def _names(xs: list[str], k: int = 3) -> str:
    return ", ".join(xs) if len(xs) <= k else f"{len(xs)}: {', '.join(xs[:k])} and {len(xs) - k} more"


def coverage_words(cov: dict | None) -> str:
    """", partial: ..." when the index lacks packages or files, else ""."""
    if not isinstance(cov, dict):
        return ""
    n, k = cov.get("packages", 0), cov.get("parsed", 0)
    no_clone, not_pinned, unparsed = cov.get("no_clone") or [], cov.get("not_pinned") or [], cov.get("unparsed") or []
    if k >= n and not (no_clone or not_pinned or unparsed):
        return ""
    bits = ([f"no clone: {_names(no_clone)}"] if no_clone else []) \
        + ([f"not in the pins of the last clone run: {_names(not_pinned)}"] if not_pinned else []) \
        + ([f"{len(unparsed)} file(s) R could not parse: {_names(unparsed)}"] if unparsed else [])
    count = f" {k} of {n} packages" if k < n else ""
    txt = f", partial:{count} ({'; '.join(bits)}): what is missing is not in it (index/r/build_log.json lists it)"
    if no_clone:
        txt += f"; {CLONE_CMD} clones the missing packages ({CLONE_ASK}), then {STATUS_CMD}"
    elif not_pinned:     # a package the clone set gained after the last clone run, or one the lockfile does not pin
        txt += (f"; {CLONE_CMD} clones those the lockfile pins ({CLONE_ASK}), then {STATUS_CMD}; the clones line names"
                " those with no clone")
    return txt


def r_words(r: dict) -> str:
    st, d = r["state"], r.get("detail", "")
    if st == "absent":
        txt = f"ABSENT: {d}; to build it: {r['command']}"
        return txt + (f" (the index that was here was removed: {r['removed']})" if r.get("removed") else "")
    if st == "failed":
        return f"FAILED, there is no r index ({d}): say so and work from the package source"
    if st == "error":
        return f"FAILED, the r index could not be checked ({d}): do not use index/r; work from the package source"
    if st == "busy":
        return (f"BUSY: another session is building it ({d}); no r index is served now: do not use index/r "
                f"until {STATUS_CMD} says it is fresh")
    if st == "deferred":
        return (f"NOT BUILT ({d}); no r index is served now: do not use index/r until {STATUS_CMD} says it is "
                "fresh; work from the package source meanwhile")
    if st == "stale":
        return f"STALE, not rebuilt ({d})"
    if st == "missing":
        return f"MISSING, not built ({d})"
    txt = ("fresh" if st == "fresh" else f"built ({d})") + coverage_words(r.get("coverage"))
    sk = r.get("skipped")
    if sk:
        cmd = sk.get("command") or NO_INPUT_CMD
        txt += (f"; without {', '.join(sk['products'])}: {sk['reason']}; "
                + (cmd if cmd == NO_INPUT_CMD else f"to build them: {cmd}"))
    return txt


def r_pin_notes(root: Path, out: Path, repo: Path) -> str:
    """What the r line adds about a served index that is not of the pinned code: for each package the freshness rule
    accepts as a recorded bootstrap fallback (its CAVEAT lines), that its part of index/r describes another commit,
    with the clone's version (its DESCRIPTION) and the pin's; and, when the clones were judged only against the pins
    an earlier clone run recorded on this machine (no input/renv.lock), that the index is unverified. "" when neither
    applies."""
    lock = r_lock(root, repo)
    if lock is None:
        return ""
    if lock[1] == "snapshot":
        return ("; judged only against preproc/project/version_pins.json, the record an earlier clone run left on this "
                "machine (there is no input/renv.lock): unverified, so do not take index/r as describing the versions that made the input data")
    try:
        log = json.loads((out / "build_log.json").read_text(encoding="utf-8"))
        _, lines = r_fresh.check(log, repo / "preproc", *lock)
        pinned = r_fresh.load_packages(*lock)
    except (OSError, ValueError, KeyError, AttributeError, TypeError):
        return ""
    notes = []
    for ln in lines:
        m = re.match(r"CAVEAT: (\S+) indexed at ", ln.strip())
        if not m:
            continue
        pkg = m.group(1)
        desc = r_sources(repo) / pkg / "DESCRIPTION"
        try:
            got = re.search(r"^Version:\s*(\S+)", desc.read_text(encoding="utf-8", errors="replace"), re.M)
        except OSError:
            got = None
        cv = got.group(1) if got else "unknown"
        pv = (pinned.get(pkg) or {}).get("Version") or "unknown"
        notes.append(f"; {pkg}'s part of index/r describes a clone at another commit than the pin (a recorded bootstrap "
                     f"fallback: clone {cv}, pin {pv}): line numbers from it need version {cv} named")
    return "".join(notes)


def old_preproc_index(repo: Path, build: bool) -> str | None:
    """An old preproc/index/ (where the R index used to be): removed when it holds only files this tool used to
    generate (OLD_R_INDEX_FILES), and said once; otherwise named and left alone. Nothing reads it."""
    d = repo / "preproc" / "index"
    if not d.exists() and not d.is_symlink():
        return None
    try:
        entries = sorted(d.iterdir()) if d.is_dir() and not d.is_symlink() else None
    except OSError:
        entries = None
    if entries is not None and all(e.is_file() and not e.is_symlink() and e.name in OLD_R_INDEX_FILES for e in entries):
        if not build:
            return f"an old preproc/index/ (the R index's earlier location) is still there; {STATUS_CMD} removes it"
        shutil.rmtree(d, ignore_errors=True)
        return ("removed the old preproc/index/ (the R index's earlier location; it held only generated files: "
                + (", ".join(e.name for e in entries) or "none") + ")")
    other = [e.name for e in (entries or []) if e.name not in OLD_R_INDEX_FILES or not e.is_file()]
    return ("an old preproc/index/ is still there and holds files this tool did not make"
            + (f" ({_names(other)})" if other else "") + ": it is not read; remove it by hand")


# ---- the magpie4 prong: index/magpie4, built from the magpie4 clone ----

def m4_clone_state(clone: Path) -> dict:
    """What the product describes: the clone's commit (None without its own git checkout), whether R/, NAMESPACE or
    DESCRIPTION differ from that commit, a hash of those files (what extract.R reads) and the DESCRIPTION version."""
    h = hashlib.sha256()
    rdir = clone / "R"
    files = sorted(f for f in rdir.rglob("*") if f.is_file()) if rdir.is_dir() else []
    for f in files + [clone / "NAMESPACE", clone / "DESCRIPTION"]:
        if f.is_file():
            h.update(str(f.relative_to(clone)).encode() + b"\0" + f.read_bytes() + b"\0")
    commit, dirty = None, False
    if (clone / ".git").exists():
        top = git(clone, "rev-parse", "--show-toplevel")
        if top and Path(top).resolve() == clone.resolve():
            commit = git(clone, "rev-parse", "HEAD")
            dirty = bool(git(clone, "status", "--porcelain", "--untracked-files=all", "--", "R", "NAMESPACE", "DESCRIPTION"))
    try:
        m = re.search(r"^Version:\s*(\S+)", (clone / "DESCRIPTION").read_text(encoding="utf-8", errors="replace"), re.M)
        version = m.group(1) if m else None
    except OSError:
        version = None
    return {"commit": commit, "dirty": dirty, "content": h.hexdigest()[:16], "version": version}


def m4_r(path_env: str) -> dict | None:
    """The R a magpie4 build would use: the Rscript on PATH (resolved) and the version it prints, which takes a few
    milliseconds (`Rscript --version` does not start R). None without an Rscript on PATH."""
    rscript = shutil.which("Rscript", path=path_env)
    if not rscript:
        return None
    try:
        out = subprocess.run([rscript, "--version"], capture_output=True, text=True, timeout=10)
        m = re.search(r"version\s+(\S+)", (out.stdout or "") + (out.stderr or ""))
        version = m.group(1) if m else None
    except (OSError, subprocess.SubprocessError):
        version = None
    return {"rscript": str(Path(rscript).resolve()), "version": version}


def m4_identity(clone: Path, env: dict | None = None) -> dict:
    """What a magpie4 build builds: the generator (its version and its files), the clone's state and path, and the R
    on the PATH of `env` (os.environ when None)."""
    gen = hashlib.sha256()
    for rel in M4_GENERATOR:
        f = REPO / rel
        gen.update(rel.encode() + b"\0" + (f.read_bytes() if f.is_file() else b"<absent>") + b"\0")
    path_env = (os.environ if env is None else env).get("PATH", "")
    return {"generator": f"{m4_product.GENERATOR_VERSION}:{gen.hexdigest()[:16]}",
            "clone": dict(m4_clone_state(clone), path=_m4_where(clone)), "r": m4_r(path_env)}


def m4_key(ident: dict) -> str:
    return hashlib.sha256(json.dumps(ident, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _m4_r_say(r: dict | None) -> str:
    return f"R {r.get('version') or 'of unknown version'} at {r.get('rscript')}" if r else "no R recorded"


def _m4_where(clone: Path) -> str:
    try:
        return str(clone.resolve().relative_to(REPO)) + "/"
    except ValueError:
        return str(clone) + "/"


def _m4_say(c: dict) -> str:
    return f"commit {str(c['commit'])[:9]}" if c.get("commit") else "no git checkout"


def check_m4_index(out: Path, ident: dict) -> tuple[str, str, dict]:
    """(fresh | stale | missing, reason, manifest). Cheap: hashes the clone's R files and asks git for its commit."""
    mf = out / "MANIFEST.json"
    if not mf.is_file():
        return "missing", ("no index on disk" if not out.exists() else
                           f"no MANIFEST.json in {out.name}/ (built by hand, or a build that did not finish)"), {}
    try:
        man = json.loads(mf.read_text(encoding="utf-8"))
        if not isinstance(man, dict):
            raise ValueError
    except (OSError, ValueError):
        return "missing", f"MANIFEST.json in {out.name}/ cannot be read (a build that did not finish)", {}
    if man.get("generator") != ident["generator"]:
        return "stale", "the magpie4 index generator changed since this index was built", man
    for name, digest in (man.get("files") or {}).items():
        f = out / name
        if not f.is_file() or _sha256(f) != digest:
            return "stale", f"{name} is missing or was altered after the build", man
    listed = set(man.get("files") or {}) | {"MANIFEST.json"}
    for f in sorted(out.iterdir()):
        if f.name not in listed and not f.name.startswith("."):
            return "stale", f"{f.name} is in the index directory but was not written by this build", man
    then, now = man.get("clone") if isinstance(man.get("clone"), dict) else {}, ident["clone"]
    if then.get("commit") != now["commit"]:
        return "stale", f"the magpie4 clone moved since this index was built ({_m4_say(then)} then, {_m4_say(now)} now)", man
    if then.get("content") != now["content"]:
        return "stale", ("the magpie4 clone's R files changed since this index was built"
                         + (" (uncommitted changes)" if now["dirty"] else "")), man
    if then.get("path") != now.get("path"):
        return "stale", (f"the magpie4 clone is read from another folder ({then.get('path') or 'none recorded'} then, "
                         f"{now.get('path')} now)"), man
    r_then, r_now = man.get("r"), ident.get("r")
    if r_now is not None and r_then != r_now:     # without an R on PATH nothing could rebuild it: not compared
        return "stale", f"the R that builds it changed ({_m4_r_say(r_then)} then, {_m4_r_say(r_now)} now)", man
    return "fresh", "", man


def m4_prereqs(clone: Path, path_env: str) -> tuple[dict | None, tuple[str, str] | None]:
    """(what the build uses, None) or (None, (why the magpie4 index cannot be built here, what would build it)).
    Both missing prerequisites are named when both are missing."""
    why, todo = [], []
    if not (clone / "R").is_dir():
        why.append(f"no magpie4 clone ({_m4_where(clone)} holds no R/ folder)")
        todo.append(f"ask the user first, it needs the network: {M4_SYNC_CMD}")
    rscript = shutil.which("Rscript", path=path_env)
    if not rscript:
        why.append("no R: Rscript is not on PATH")
        todo.append("install R so that Rscript is on PATH")
    if why:
        return None, ("; ".join(why), "; ".join(todo) + f", then {STATUS_CMD}")
    return {"rscript": rscript}, None


M4_WINDOWS_ABSENT = ("building the magpie4 index is not supported on Windows in this release",
                     "read magpie4 in its clone (.cache/sources/magpie4/), or build it on macOS or Linux")


def _m4_served(state: str, man: dict, detail: str = "") -> dict:
    return {"state": state, "detail": detail, "source": man.get("source"), "counts": man.get("counts"),
            "parse_errors": man.get("parse_errors") or []}


def ensure_m4_index(root: Path, clone: Path, out: Path, build: bool = True,
                    env: dict | None = None, retry: bool = False, deadline: Deadline | None = None) -> dict:
    """The magpie4 prong, by the R prong's rules. state: fresh | built | busy | deferred | absent | failed | stale |
    missing (the last two only without building). A build runs in a directory beside `out` and is moved into
    place only when the product holds functions and readGDX calls; a failed build leaves no index directory."""
    env = dict(os.environ if env is None else env)
    if retry and build:
        clear_record(out)                          # --retry: the record goes first
    if build:                                      # --no-build changes no file
        sweep_leftovers(out.parent)
        record_cut(out, reap_marker(out))          # a build killed in an earlier session
    ident = m4_identity(clone, env)
    state, why, man = check_m4_index(out, ident)
    if state == "fresh":
        return _m4_served("fresh", man)
    pre, absent = (None, M4_WINDOWS_ABSENT) if WINDOWS else m4_prereqs(clone, env.get("PATH", ""))
    key = m4_key(ident)
    rec = active_record(out, key)
    if not build:
        if absent and not out.exists():
            return {"state": "absent", "detail": absent[0], "command": absent[1]}
        return {"state": state, "detail": why + (f"; it cannot be built here: {absent[0]}; to build it: {absent[1]}" if absent else "")
                + no_build_words(out, key)}
    if rec and not absent and not retry:           # a missing prerequisite is said first: it is what to fix
        if drop_unfresh(out, lambda: check_m4_index(out, ident)[0] == "fresh", lock=True):
            return _m4_served("fresh", check_m4_index(out, ident)[2])
        return {"state": "failed", "detail": timeout_words(rec, recorded=True), "recorded": True}
    with Lock(out.parent / f".{out.name}.lock", wait=lock_wait(deadline)) as lock:
        if not lock.held:                          # never build without the lock
            state, why, man = check_m4_index(out, ident)
            if state == "fresh":
                return _m4_served("fresh", man)
            return {"state": "busy", "detail": f"{lock.who()}; {why}"}
        state, why, man = check_m4_index(out, ident)
        if state == "fresh":                       # another session built it meanwhile
            clear_record(out, key)
            return _m4_served("fresh", man)
        if absent:
            return _r_absent(out, absent, why)
        rec = record_under_lock(out, key, retry)
        if rec:
            shutil.rmtree(out, ignore_errors=True)     # not fresh (checked above under this lock)
            return {"state": "failed", "detail": timeout_words(rec, recorded=True), "recorded": True}
        try:
            return _m4_build_locked(root, clone, out, ident, pre, env, why, key, deadline)
        except Exception as err:  # noqa: BLE001 - an unexpected error in a build is a failed build, not a crash
            shutil.rmtree(out, ignore_errors=True)
            return {"state": "failed", "detail": f"{type(err).__name__}: " + tail(str(err), root, REPO)}


def _m4_build_locked(root: Path, clone: Path, out: Path, ident: dict, pre: dict, env: dict, why: str, key: str,
                     deadline: Deadline | None) -> dict:
    budget = env_seconds(env, M4_BUDGET_ENV, M4_BUDGET, M4_BUDGET)
    left = time_left(deadline) - RESERVE
    limit = min(budget, left)
    if left < MIN_START:                           # the deadline, not a small budget, leaves too little
        return {"state": "deferred", "detail": deferred_words("magpie4", left, deadline)}
    start = time.monotonic()
    until = start + limit
    cap = env_seconds(env, PREFLIGHT_ENV, PREFLIGHT_CAP, PREFLIGHT_CAP)
    pf_limit = min(cap, limit)
    out.parent.mkdir(parents=True, exist_ok=True)
    work = cwd = None
    made = False
    marker = BuildMarker(out, key)
    again = rebuild_words(out, key)
    t0 = time.time()

    def failed(detail: str) -> dict:
        shutil.rmtree(out, ignore_errors=True)    # no index is in place, and none is left to be opened
        clear_record(out)                         # a failure that did not run out of time holds nothing
        return {"state": "failed", "detail": detail}
    try:
        marker.write(phase="preflight")
        work = Path(tempfile.mkdtemp(dir=out.parent, prefix=f".{out.name}-building-{owner_tag()}-"))
        cwd, made = outside_cwd()
        renv = dict(env)
        if made:
            renv["TMPDIR"] = str(cwd)                 # R's own temporary folder goes where the clean-up removes it
        try:
            pf = r_preflight(pre["rscript"], renv, cwd, root, REPO, start + pf_limit, marker, pkgs=M4_PACKAGES)
        except (subprocess.TimeoutExpired, DeadlineHit) as cut:
            if isinstance(cut, subprocess.TimeoutExpired) and left >= min(cap, budget):   # not the deadline: R
                return _r_absent(out, (f"R did not respond within {pf_limit:g} s; the build did not start",
                                       f"check that Rscript --vanilla -e 'library(jsonlite)' returns at once when run "
                                       f"from outside the model folder, then {STATUS_CMD}"), why)
            total = f"{deadline.total:g} s " if deadline is not None else ""
            return {"state": "deferred", "detail": f"the run's {total}deadline ran out while R was starting ({DEADLINE_ENV} "
                                                   f"sets it); the next {STATUS_CMD} builds it"}
        if pf:
            return _r_absent(out, pf, why)
        marker.write(phase="build")
        raw_path = work / ".raw.json"
        try:
            err = r_step([pre["rscript"], "--vanilla", str(M4_EXTRACT), "--clone", str(clone), "--out", str(raw_path)],
                         renv, cwd, root, REPO, until, marker=marker, token=str(work))
            if err:
                return failed(f"extract.R: {err}")
            try:
                raw = json.loads(raw_path.read_text(encoding="utf-8"))
                if not isinstance(raw, dict):
                    raise ValueError("not a JSON object")
            except (OSError, ValueError) as bad:
                return failed(f"extract.R exited 0 but wrote no readable output ({type(bad).__name__})")
            now = m4_clone_state(clone)
            if now != {k: v for k, v in ident["clone"].items() if k != "path"}:
                return failed("the magpie4 clone changed while it was being read; the next run builds it again")
            src = ident["clone"]
            source = {"package": "magpie4", "version": raw.get("version") or src["version"], "commit": src["commit"],
                      "dirty": src["dirty"], "content": src["content"], "clone": _m4_where(clone)}
            product = m4_product.build(raw, source, {"version": m4_product.GENERATOR_VERSION, "key": ident["generator"],
                                                     "built_by": "gen/status.py"})
            bad = m4_product.problem(product)
            if bad:
                return failed(bad)
            raw_path.unlink()
            (work / m4_product.PRODUCT).write_text(json.dumps(product, indent=1) + "\n", encoding="utf-8")
            (work / m4_product.VIEW).write_text(m4_product.render_md(product), encoding="utf-8")
        except (subprocess.TimeoutExpired, DeadlineHit) as cut:
            shutil.rmtree(out, ignore_errors=True)
            reason = (limit_words("magpie4", limit, budget, M4_BUDGET_ENV, deadline) if isinstance(cut, subprocess.TimeoutExpired)
                      else f"cut off by the run's {deadline.total if deadline else DEADLINE:g} s deadline ({DEADLINE_ENV} sets it)")
            rec = write_record(out, reason, key)
            return {"state": "failed", "detail": timeout_words(rec, recorded=False), "timeout": True}
        except MissingRPackage as miss:
            return _r_absent(out, (f"an R package extract.R uses is not installed for Rscript --vanilla outside renv: "
                                   f"{miss.name} (R: there is no package called '{miss.name}')", install_hint([miss.name])), why)
        except Interrupted as stop:
            drop_unfresh(out, lambda: check_m4_index(out, ident)[0] == "fresh")   # the lock is still held
            write_interrupted(out, f"this session's build was stopped by signal {stop.signum}", key)
            raise
        c = product["counts"]
        man = {"generator": ident["generator"], "clone": ident["clone"], "r": ident["r"], "source": source,
               "counts": {k: c[k] for k in ("functions", "report_functions", "symbols", "names_maybe_set_members",
                                            "names_infeasible", "not_names", "readGDX_calls", "unresolved", "files",
                                            "files_not_parsed")},
               "parse_errors": [e.get("file") for e in product["parse_errors"]],
               "files": {n: _sha256(work / n) for n in M4_PRODUCTS}}
        (work / "MANIFEST.json").write_text(json.dumps(man, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        swap_in(work, out)
        clear_record(out)
    finally:
        if work is not None:
            shutil.rmtree(work, ignore_errors=True)
        if made:
            shutil.rmtree(cwd, ignore_errors=True)
        marker.remove()
    return _m4_served("built", man, f"{why}{again}; {time.time() - t0:.0f} s")


def m4_words(m: dict) -> str:
    st, d = m["state"], m.get("detail", "")
    if st == "absent":
        txt = f"ABSENT: {d}; to build it: {m['command']}; read magpie4 in its clone meanwhile, if there is one"
        return txt + (f" (the index that was here was removed: {m['removed']})" if m.get("removed") else "")
    if st == "failed":
        return f"FAILED, there is no magpie4 index ({d}): say so and read magpie4 in its clone"
    if st == "error":
        return f"FAILED, the magpie4 index could not be checked ({d}): do not use index/magpie4; read magpie4 in its clone"
    if st == "busy":
        return (f"BUSY: another session is building it ({d}); no magpie4 index is served now: do not use index/magpie4 "
                f"until {STATUS_CMD} says it is fresh")
    if st == "deferred":
        return (f"NOT BUILT ({d}); no magpie4 index is served now: do not use index/magpie4 until {STATUS_CMD} says it "
                "is fresh; read magpie4 in its clone meanwhile")
    if st == "stale":
        return f"STALE, not rebuilt ({d})"
    if st == "missing":
        return f"MISSING, not built ({d})"
    src, c = m.get("source") or {}, m.get("counts") or {}
    what = (f"magpie4 {src.get('version') or 'of unknown version'} at "
            + (f"commit {str(src['commit'])[:9]}" if src.get("commit") else "no git commit (a copy)")
            + (", with uncommitted changes" if src.get("dirty") else ""))
    txt = ("fresh" if st == "fresh" else f"built ({d})") + f": it describes the clone, {what}"
    pe = m.get("parse_errors") or []
    if pe:
        txt += f", partial: {len(pe)} file(s) R could not parse: {_names(pe)}: what they hold is not in it"
    maybe, infeasible, objects = (c.get(k) or 0 for k in ("names_maybe_set_members", "names_infeasible", "not_names"))
    apart = [f"{maybe} names that may be set elements"] if maybe else []
    apart += [f"{infeasible} names read only in a branch their value cannot take"] if infeasible else []
    txt += (f"; {c.get('functions', 0)} functions, {c.get('symbols', 0)} GDX symbols"
            + (f" (and {' and '.join(apart)}, not counted)" if apart else "")
            + f", {c.get('unresolved', 0)} names or calls it could not resolve (listed in it; open the code for those)"
            + (f"; {objects} arguments given an object where a function name could be (no call by name; listed "
               "apart, not unresolved)" if objects else ""))
    return txt


def m4_pin_notes(root: Path, clone: Path) -> str:
    """What the magpie4 line adds when the clone is not the pinned magpie4 (gen/pins.py's verdict), "" when it is."""
    import pins
    st = pins.status(root, [clone.parent], None)
    row = next((r for r in st["rows"] if r["package"] == "magpie4"), None)
    if not row or row["verdict"] == "match":
        return ""
    if row["verdict"] == "LOCAL BUILD":       # installed from a local folder: no clone can be shown to be it
        return (f"; the checkout's renv library holds magpie4 {row['pin_version'] or '-'} as a local build, installed from"
                f" {row.get('pin_local_url') or 'a folder not recorded'}"
                + (f" at commit {row['pin_local_sha']}" if row.get("pin_local_sha") else "")
                + " (RemoteType local or Source Local), which no clone can be shown to be (the folder may have held"
                f" uncommitted changes): name the clone's version ({row['clone_version'] or '-'}) with any line number"
                f" from it; {PINS_RUN_CMD} says which magpie4 wrote a run's report")
    if row["verdict"] == "SOURCE UNKNOWN":    # no record of where it came from: it may be a local build
        return (f"; the checkout's renv library holds magpie4 {row['pin_version'] or '-'} of unknown source"
                f" ({row.get('pin_unknown') or 'not recorded'}), which no clone can be shown to be (it may be a local"
                f" build): name the clone's version ({row['clone_version'] or '-'}) with any line number from it;"
                f" {PINS_RUN_CMD} says which magpie4 wrote a run's report")
    if row["verdict"] == "PIN MISSING" and st.get("m4_lock_note"):     # no renv library in the model root
        note = st["m4_lock_note"]
        return ("; no pin to compare (no renv library in the model root); " + note
                + (", so cite it as that version" if st.get("m4_lock_pin") else
                   ": name the clone's version with any line number from it")
                + f"; {PINS_RUN_CMD} says which magpie4 wrote a run's report")
    return (f"; the clone is not the pinned magpie4 ({row['verdict']}: pin {row['pin_version'] or '-'} from the "
            f"{row['pin_source']}, clone {row['clone_version'] or '-'}): name the clone's version with any line number "
            f"from it; {PINS_CMD} says what to do, and {PINS_RUN_CMD} which magpie4 "
            "wrote a run's report")


# ---- the agent's own checkout ----

def agent_line(repo: Path = REPO) -> str:
    """The agent repository's own commit, branch and commit date, and whether its tree has uncommitted
    changes. A copy without its own .git (a sealed export) says so, even when it sits inside another
    repository."""
    top = git(repo, "rev-parse", "--show-toplevel")
    if not top or Path(top).resolve() != repo.resolve():
        return "no git: commit unknown"
    sha = git(repo, "rev-parse", "--short=9", "HEAD")
    dirty = git(repo, "status", "--porcelain")
    if not sha:
        return "git repository with no commit yet" + (", uncommitted changes" if dirty else "")
    branch = git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    date = git(repo, "log", "-1", "--format=%cs")
    where = f"detached at {sha}" if branch == "HEAD" else f"{sha} on {branch}"
    return f"{where}, committed {date}" + (", uncommitted changes" if dirty else "")


# ---- the old-layout check (the hub's shell block until release-8e) ----

LAYOUT_WORDS = {
    "switch": ("switch: this folder is on the old layout, or a rebase of an old-layout branch is in progress here. Follow "
               f"rules/after_the_switch.md first (where it is missing, `{AGENT_GIT} show "
               "refs/remotes/origin/main:rules/after_the_switch.md` prints it), unless this folder's name starts with "
               "magpie-agent.old-layout-: that is the archive the switch left, and the switch is done; stop, and tell the "
               "user that sessions for the model start in the model root. Nothing else was checked"),
    "old-checkout": ("old-checkout: HEAD is an old-layout commit while `main` here is on the new one: "
                     f"`{AGENT_GIT} switch main` returns to it (theirs to run). Until then, answer from the code by \"When the index cannot help\". "
                     "Nothing else was checked"),
    "unfinished": ("unfinished: the folder is on the new layout, but files have conflicts here, or the top entry of its "
                   "stash list is named `autostash` (an update's or the user's own: the check cannot tell which). Follow "
                   "section 5 of rules/after_the_switch.md before you answer, unless this folder's name starts with "
                   "magpie-agent.old-layout-: that is the archive the switch left; stop, and tell the user that sessions "
                   "for the model start in the model root"),
}


def layout_check(repo: Path = REPO, env: dict | None = None) -> tuple[str, str]:
    """Whether the agent folder `repo` is on the new layout with nothing unfinished: ("", "") if so; else the state
    (switch, old-checkout, unfinished, skipped) and, for skipped, the reason. It reads git refs and trees only, never a
    file's contents, so a partial (blob:none) clone gives the same answer offline, and it fetches nothing."""
    e = os.environ if env is None else env
    if e.get("GIT_DIR") or e.get("GIT_WORK_TREE"):
        return "skipped", "GIT_DIR or GIT_WORK_TREE is set"
    if (repo / "main.gms").exists():
        return "skipped", "this folder holds main.gms: it is a model root, not the agent folder"
    if not ((repo / "gen" / "status.py").exists() or (repo / "core_docs").is_dir()):
        return "skipped", ("neither gen/status.py nor core_docs here: a git command interrupted part-way? show the user "
                           "what `git status` prints")
    genv = {**e, "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": "none"}

    def g(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", "--no-optional-locks", "-C", str(repo), *args], capture_output=True, text=True,
                              env=genv)

    def tree(spec: str) -> bool:
        return g("rev-parse", "-q", "--verify", spec).returncode == 0

    try:
        top = g("rev-parse", "--show-prefix")
    except FileNotFoundError:
        return "skipped", "git is missing"
    if top.returncode:
        return "skipped", ("git refuses this repository (dubious ownership)" if "dubious ownership" in top.stderr else
                           "no .git of its own here: a copy without git")
    if top.stdout.strip():
        return "skipped", "no .git of its own here: a file copy inside another repository"

    def git_path(name: str) -> Path:
        p = Path(g("rev-parse", "--git-path", name).stdout.strip())
        return p if p.is_absolute() else repo / p
    m, a, h = git_path("rebase-merge"), git_path("rebase-apply"), git_path("MERGE_HEAD")
    orig = ""
    if (m / "orig-head").exists():
        orig = (m / "orig-head").read_text(encoding="utf-8", errors="replace").strip()
    elif not (a / "applying").exists() and (a / "orig-head").exists():
        orig = (a / "orig-head").read_text(encoding="utf-8", errors="replace").strip()
    if not tree("HEAD:gen/status.py"):                       # HEAD is an old-layout commit
        return ("old-checkout" if tree("refs/heads/main:gen/status.py") else "switch"), ""
    if orig and not tree(f"{orig}:gen/status.py"):           # a rebase of an old-layout branch, stopped
        return "switch", ""
    if g("stash", "list", "-n", "1", "--format=%gs").stdout.strip() == "autostash":
        return "unfinished", ""
    if not m.exists() and not a.exists() and not h.exists() and g("ls-files", "-u").stdout.strip():
        return "unfinished", ""
    return "", ""


def layout_words(state: str, reason: str) -> str:
    """The `layout` line's text, "" when the folder is on the new layout with nothing unfinished."""
    if state == "skipped":                             # a copy without git: the agent line already says so
        return "" if reason.startswith("no .git of its own here: a copy without git") else (
            f"skipped ({reason}): the old-layout check did not run; report this line under Setup checks")
    return LAYOUT_WORDS.get(state, "")


def configured_inputs(root: Path) -> list[str]:
    """The data sets `cfg$input <- c(...)` names in config/default.cfg."""
    cfg = root / "config" / "default.cfg"
    if not cfg.is_file():
        return []
    m = re.search(r"^cfg\$input\s*<-\s*c\((.*?)\)", cfg.read_text(encoding="utf-8", errors="replace"), re.M | re.S)
    return sorted(set(re.findall(r'"([^"]+)"', m.group(1)))) if m else []


def module_inputs_missing(root: Path, inventory: bool = True) -> str:
    """"" when every input file the modules list (modules/*/input/files and each realization's, counted as
    index/gams/input_inventory.md counts them) is on disk, or when they list none; else how many are. input/info.txt
    names the data sets downloaded, not whether they were unpacked into modules/*/input/. `inventory`: whether
    index/gams/input_inventory.md is there to point to (it is written when the gams index is built)."""
    from gams_index import common as gcommon, inputs as ginputs
    try:
        st = ginputs.build(root, gcommon.active_realizations(root))["stats"]
    except Exception as err:  # noqa: BLE001 - a status line must not take the status command down
        return f"the module input files could not be counted ({type(err).__name__}: {err})"
    n, m = st["present_on_disk"], st["listed"]
    if not m or n == m:
        return ""
    if not n:
        return (f"none of the {m} module input files is on disk: the data sets are not unpacked into modules/*/input/, "
                "so no data file can be read")
    where = ("index/gams/input_inventory.md marks the others" if inventory else
             "index/gams/input_inventory.md will mark the others once the gams index is built")
    return (f"only {n} of the {m} module input files are on disk ({where}): a "
            "statement about a missing file's data cannot be checked")


def input_line(root: Path, inventory: bool = True) -> str:
    """The input line. `inventory`: whether index/gams/input_inventory.md is on disk to point to."""
    import notes as notes_tool
    disk, want = notes_tool.data_sets(root), configured_inputs(root)
    if not disk:
        return "no input data on disk (input/info.txt is missing): statements about data content cannot be checked"
    files = module_inputs_missing(root, inventory)
    if not want:
        return f"{len(disk)} data sets on disk; config/default.cfg names none that this tool can read" + (
            f"; {files}" if files else "")
    if disk == want:
        return f"the {len(disk)} data sets on disk are the ones config/default.cfg names" + (
            f", but {files}" if files else "")
    return ("DIFFERS from config/default.cfg. On disk only: " + (", ".join(sorted(set(disk) - set(want))) or "none")
            + ". Named only: " + (", ".join(sorted(set(want) - set(disk))) or "none") + (f". {files[0].upper()}{files[1:]}"
                                                                                         if files else ""))


def clones_line(root: Path, repo: Path | None = None) -> str:
    repo = repo or REPO
    try:
        import pins
        st = pins.status(root, [repo / ".cache" / "sources", repo / "preproc" / ".cache" / "sources"], None,
                         expected=pins.preprocessing_packages(repo))
    except Exception as err:  # noqa: BLE001 - a status line must not take the status command down
        return f"not checked: {err}"
    if not st["n"]:
        return "no package clones here"
    # a package the clone script clones (and the lockfile pins) with no clone here: its code cannot be read, so name it
    # (with no preprocessing clone at all, the count stands in for the list)
    prep = [r for r in st["rows"] if r["axis"] == "preprocessing"]
    absent = sorted(r["package"] for r in prep if r["verdict"] == "CLONE MISSING")
    if len(absent) > 1 and len(absent) == len(prep):
        absent_words = f"; none of the {len(absent)} packages the clone script clones has a clone, so their code"
    elif absent:
        absent_words = f"; no clone of {_and(absent)}, so {'its' if len(absent) == 1 else 'their'} code"
    else:
        absent_words = ""
    # no renv library to judge magpie4 by, and its clone is the lockfile's magpie4: counted as not matching (no pin),
    # but citable as that version, which gen/pins.py's row and the magpie4 line say too
    m4_cite = st.get("m4_lock_pin")
    # GDPuc or gdx2 at input/renv.lock's pin, which magpie4 calls for its reports with a version not shown to be the
    # clone (the renv library's, or none to compare): not counted as matching what you run, and named with what was found
    aside = [r for r in st["rows"] if r.get("not_counted")]
    one = len(aside) == 1
    aside_words = (f"; {_and([r['package'] for r in aside])} {'is' if one else 'are'} not counted: cloned at"
                   f" input/renv.lock's pin, the input data's, but magpie4 calls {'it' if one else 'them'} for its reports"
                   " with the version in the renv library ("
                   + (aside[0]["m4_use"]["text"] if len({r["m4_use"]["text"] for r in aside}) == 1 else
                      "; ".join(f"{r['package']}: {r['m4_use']['text']}" for r in aside)) + "), so for a report"
                   f" value do not cite the clone as the code that ran: say which version you read ({PINS_CMD})"
                   if aside else "")
    return (f"{st['n'] - st['n_not_matching']} of {st['n']} package clones match what you run"
            + (f"; name its version with any line number from one that does not ({PINS_CMD} lists them)"
               if st["n_not_matching"] > (1 if m4_cite else 0) else "")
            + (f"{', except' if st['n_not_matching'] > 1 else ';'} magpie4: there is no renv library in the model root to"
               f" compare it against, and its clone is at {m4_cite}, so cite it as that version" if m4_cite else "")
            + aside_words
            + (f"{absent_words} cannot be read here ({CLONE_ASK}: {CLONE_CMD}, then {STATUS_CMD})" if absent else ""))


def notes_line(root: Path, store: str | None = None, repo: Path | None = None, *, personal: bool = False) -> tuple[str, bool]:
    import notes as notes_tool
    repo = repo or notes_tool.REPO
    dirs, _ = notes_tool.store_candidates(store, repo=repo, personal=personal)
    try:
        res = notes_tool.summary(notes_tool.load_store(dirs), root)
    except ValueError as err:
        return f"UNREADABLE store: {err}", False
    off = None if dirs else notes_tool.off_reason(personal, repo)
    return notes_tool.status_line(res, dirs, off=off).replace("personal notes: ", ""), True


INDEX_WORDS = {"fresh": "fresh", "restored": "restored from the cache", "built": "built ({})",
               "failed": "FAILED, there is no gams index ({}): say so and work from the code",
               "error": "FAILED, the gams index could not be checked or built ({}): do not use index/gams; work "
                        "from the code",
               "deferred": "NOT BUILT ({}); no gams index is served now: do not use index/gams until "
                           f"{STATUS_CMD} says it is fresh; work from the code meanwhile",
               "busy": "BUSY: another session is building it ({}); no gams index is served now: do not use index/gams "
                       f"until {STATUS_CMD} says it is fresh",
               "stale": "STALE, not rebuilt ({})", "missing": "MISSING, not built ({})"}
SERVED = ("fresh", "restored", "built")
# The reasons a check gives for an index that is not on disk (gams_index/build.py check_index, check_r_index): a build
# made for one of them is the first index here, and its line leads with that, not with the reason.
FIRST_BUILD = re.compile(r"^(?:no MANIFEST\.json in \S+ \((?:never built|built by hand)[^)]*\)|no index on disk)"
                         r"(?:; (?P<secs>\d+ s))?$")


def gams_words(state: str, detail: str) -> str:
    """The gams line. A build where no index was on disk reads as what it is, the first build, served now; the
    reason follows, in plain words."""
    m = FIRST_BUILD.match(detail) if state == "built" else None
    if m:
        took = f" in {m.group('secs')}" if m.group("secs") else ""
        return (f"built{took}, served: the first index of this tree here (none was on disk: it had never been built "
                "here, or an earlier build stopped before it finished)")
    return INDEX_WORDS[state].format(detail)


def _and(xs: list[str]) -> str:
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def label(name: str, text: str) -> str:
    return f"{name:<7}  {text}"


def report(root: Path, out: Path = INDEX, cache: Path = CACHE, build: bool = True,
           build_args: tuple[str, ...] = (), notes_store: str | None = None,
           notes_personal: bool = False, notes_repo: Path | None = None, r_out: Path = R_INDEX,
           r_repo: Path = REPO, r_env: dict | None = None, agent_repo: Path = REPO,
           retry: bool = False, deadline: Deadline | None = None, m4_out: Path | None = None,
           m4_clone: Path | None = None, m4_env: dict | None = None) -> tuple[str, int, dict]:
    """The status lines, the exit code and the JSON record. SIGTERM and SIGINT raise Interrupted while it runs
    (in the main thread), so every lock, building folder and child process group is cleaned up first.
    `deadline`: the run's deadline (default: run_deadline() from now)."""
    import threading
    deadline = run_deadline() if deadline is None else deadline
    m4_out = M4_INDEX if m4_out is None else m4_out              # read at call time (the self-test sets them aside)
    m4_clone = M4_CLONE if m4_clone is None else m4_clone
    if threading.current_thread() is not threading.main_thread():
        return _report(root, out, cache, build, build_args, notes_store, notes_personal, notes_repo, r_out, r_repo,
                       r_env, agent_repo, retry, deadline, m4_out, m4_clone, m4_env)
    saved = {s: signal.signal(s, _on_signal) for s in (signal.SIGTERM, signal.SIGINT)}
    try:
        return _report(root, out, cache, build, build_args, notes_store, notes_personal, notes_repo, r_out, r_repo,
                       r_env, agent_repo, retry, deadline, m4_out, m4_clone, m4_env)
    finally:
        for s, h in saved.items():
            signal.signal(s, h)


def _report(root, out, cache, build, build_args, notes_store, notes_personal, notes_repo, r_out, r_repo, r_env,
            agent_repo, retry, deadline, m4_out=M4_INDEX, m4_clone=M4_CLONE, m4_env=None) -> tuple[str, int, dict]:
    lay_state, lay_reason = layout_check(agent_repo)
    lay = layout_words(lay_state, lay_reason)
    model_root.forget_git_place()                        # the layout line has said it; every git below is asked about its folder
    if lay_state in ("switch", "old-checkout"):          # rules/after_the_switch.md (or a switch back) comes first
        agent = agent_line(agent_repo)
        return "\n".join([label("agent", agent), label("layout", lay)]), 5, {"agent": agent, "layout": lay_state}
    ident = None
    late = f"the run's {deadline.total:g} s deadline ran out while the {{}} index was being checked ({DEADLINE_ENV} sets it)"
    state, detail = "deferred", late.format("gams")      # what stands when the alarm cuts a prong short
    r = {"state": "deferred", "detail": late.format("r")}
    m4 = {"state": "deferred", "detail": late.format("magpie4")}
    try:
        with deadline_alarm(deadline):                 # the prongs; the lines below take well under a second
            try:
                state, detail, ident = ensure_index(root, out, cache, build=build, build_args=build_args, retry=retry,
                                                    deadline=deadline)
            except DeadlineHit:
                state, detail = "deferred", late.format("gams")
            except Exception as err:  # noqa: BLE001 - a status line must not take the status command down
                state, detail = "error", f"{type(err).__name__}: " + tail(str(err), root, REPO)
            if time_left(deadline) <= 0:               # past the deadline (the one-shot alarm may be spent): no R step
                r = {"state": "deferred", "detail": deferred_words("r", 0, deadline)}
            else:
                try:
                    r = ensure_r_index(root, r_out, r_repo, build=build, env=r_env, retry=retry, deadline=deadline)
                except DeadlineHit:
                    r = {"state": "deferred", "detail": late.format("r")}
                except Exception as err:  # noqa: BLE001 - raised by the check, outside the lock: the index is left as it is
                    r = {"state": "error", "detail": f"{type(err).__name__}: " + tail(str(err), root, r_repo)}
            if time_left(deadline) <= 0:               # past the deadline: no magpie4 step
                m4 = {"state": "deferred", "detail": deferred_words("magpie4", 0, deadline)}
            else:
                try:
                    m4 = ensure_m4_index(root, m4_clone, m4_out, build=build, env=m4_env, retry=retry, deadline=deadline)
                except DeadlineHit:
                    m4 = {"state": "deferred", "detail": late.format("magpie4")}
                except Exception as err:  # noqa: BLE001 - raised by the check, outside the lock: the index is left as it is
                    m4 = {"state": "error", "detail": f"{type(err).__name__}: " + tail(str(err), root, REPO)}
    except DeadlineHit:                                # the alarm fired between the prongs and its disarming
        pass
    unhashed = ""
    if ident is None and time_left(deadline) <= 0:     # never hashed again after the deadline
        unhashed = (f" (the run's {deadline.total:g} s deadline ran out before the tree was hashed; "
                    f"the next {STATUS_CMD} prints it)")
    elif ident is None:
        try:
            with deadline_alarm(deadline):             # a fresh alarm: the prongs' one may be spent
                ident = builder.identity(root)
        except (Exception, DeadlineHit):  # noqa: BLE001
            ident = None
    pin_notes = ""
    if r["state"] in ("fresh", "built"):
        try:
            pin_notes = r_pin_notes(root, r_out, r_repo)
        except Exception as err:  # noqa: BLE001 - a status line must not take the status command down
            pin_notes = f"; whether index/r is of the pinned code could not be checked: {type(err).__name__}: {err}"
    m4_pins = ""
    if m4["state"] in ("fresh", "built"):
        try:
            m4_pins = m4_pin_notes(root, m4_clone)
        except Exception as err:  # noqa: BLE001 - a status line must not take the status command down
            m4_pins = f"; whether the clone is the pinned magpie4 could not be checked: {type(err).__name__}: {err}"
    try:
        old = old_preproc_index(r_repo, build)
    except OSError as err:
        old = f"an old preproc/index/ could not be checked: {err}"
    sha, branch = git(root, "rev-parse", "--short=9", "HEAD"), git(root, "rev-parse", "--abbrev-ref", "HEAD")
    dirty = ident["dirty_files"] if ident else 0
    where = (f"model {sha} on {branch}" if sha else "model tree without a git commit") \
        + (f", {dirty} uncommitted file(s)" if dirty else "") + f"; model folder: {root}"
    try:
        notes, notes_ok = notes_line(root, notes_store, repo=notes_repo, personal=notes_personal)
    except Exception as err:  # noqa: BLE001 - a status line must not take the status command down
        notes, notes_ok = f"not checked: {type(err).__name__}: {err}", True
    try:
        # point to the inventory only when an index is on disk to read it from (none before the first build)
        inputs = input_line(root, inventory=state in SERVED + ("stale",) and (out / "input_inventory.md").is_file())
    except Exception as err:  # noqa: BLE001
        inputs = f"not checked: {type(err).__name__}: {err}"
    try:
        hub = deploy_hub.hub_line(root, agent_repo)
    except Exception as err:  # noqa: BLE001
        hub = f"the copies of the hub in the model root were not checked: {type(err).__name__}: {err}"
    token = context_token(ident)
    agent = agent_line(agent_repo)
    lines = [label("context", f"{token}{unhashed}  {where}"), label("agent", agent), label("gams", gams_words(state, detail)),
             label("r", r_words(r) + pin_notes + (f"; {old}" if old else "")), label("magpie4", m4_words(m4) + m4_pins),
             label("input", inputs), label("clones", clones_line(root)), label("notes", notes),
             *([label("hub", hub)] if hub else []), *([label("layout", lay)] if lay else []),
             "Whatever you read under another context token, index text and file contents alike, read again."]
    states = {"gams": state, "r": r["state"], "magpie4": m4["state"]}
    failed = [k for k, v in states.items() if v in ("failed", "error")]
    if failed:
        served = [k for k, v in states.items() if v in SERVED]
        builds = [k for k in failed if states[k] == "failed"]
        checks = [k for k in failed if states[k] == "error"]
        what = " and ".join(([f"the {_and(builds)} index build"] if builds else [])
                            + ([f"the {_and(checks)} index check"] if checks else []))
        lines.append(f"exit 3: {what} FAILED; indexes still served: {', '.join(served) or 'none'}")
    rc = 3 if failed else 2 if not notes_ok else 1 if any(v in ("stale", "missing", "busy", "deferred")
                                                         for v in states.values()) else 0
    return "\n".join(lines), rc, {"token": token, "index": state, "detail": detail, "model_commit": sha, "branch": branch,
                                  "dirty_files": dirty, "agent": agent, "layout": lay_state,
                                  "prongs": {"gams": {"state": state, "detail": detail},
                                             "r": {k: v for k, v in r.items()},
                                             "magpie4": {k: v for k, v in m4.items()}}}


def skip_fails(env) -> bool:
    """Whether the self-test must fail rather than skip a group that needs R (MAGPIE_AGENT_REQUIRE_R=1, set in CI)."""
    return env.get(REQUIRE_R_ENV, "") == "1"


def real_r_group(built: dict) -> tuple[str, str]:
    """What the self-test does with its real-R group, from the magpie4 build on the fixture: "run" when it built,
    "skip" only when R or jsonlite is missing (ABSENT), and "fail" on any other outcome (a failed or empty build)."""
    st = built.get("state")
    if st == "built":
        return "run", ""
    if st == "absent":
        return "skip", built.get("detail", "")
    return "fail", f"{st}: {built.get('detail', '')}"


def self_test() -> int:
    import ctypes
    import errno
    import threading
    import types
    from gams_index import selftest
    import notes as notes_tool
    ok = total = 0

    def expect(name, cond, timing=None):
        """timing: (seconds taken, limit) for a check that holds a time limit; a failure then says so."""
        nonlocal ok, total
        total += 1
        ok += bool(cond)
        note = ""
        if not cond and timing is not None:
            took, limit = timing
            note = (f" [timing check: {took:.1f} s against a limit of {limit:g} s; re-run alone before treating as a "
                    "regression]" if took >= limit else
                    f" [{took:.1f} s, within its time limit of {limit:g} s: something other than the timing failed]")
        print(("ok   " if cond else "FAIL ") + name + note)

    def read_pids(path):
        """The pids a fake process wrote, or {} when it never wrote them (killed before it got there, as on a loaded
        machine): the check that needs them then FAILS with its own line instead of the suite stopping on a traceback."""
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    skipped = []

    def skip(name, why):
        if skip_fails(os.environ):                    # CI: a skipped real-R group is a failure
            expect(f"{name} (skipped: {why}; {REQUIRE_R_ENV}=1 requires it)", False)
            return
        skipped.append(name)
        print(f"skip {name} ({why})")
    saved_path = os.environ.get("PATH", "")

    tmp_dir = notes_tool.self_test_tempdir()             # under no sealed-copy marker
    if tmp_dir is None:
        return notes_tool.NO_TEMP_EXIT
    with tempfile.TemporaryDirectory(dir=tmp_dir) as tmp:
        td = Path(tmp).resolve()
        saved_home = os.environ.get("HOME")              # nothing here may touch the real home store,
        os.environ["HOME"] = str(td / "test-home")
        saved_env = os.environ.pop(notes_tool.ENV, None)  # nor a store the user's environment variable names
        saved_tempdir = tempfile.tempdir                  # nor the user's temporary folder (the sweep of R's working
        (td / "sys-tmp").mkdir()                          # folders, run_group's output files)
        tempfile.tempdir = str(td / "sys-tmp")
        root, out, cache = td / "model", td / "agent" / "index" / "gams", td / "agent" / ".cache" / "index"
        # the R prong of every report below: an index folder, a repository without clones and a PATH
        # without R, all in this folder (the R prong's own checks further down plant their cases)
        r_iso = {"r_out": td / "agent" / "index" / "r", "r_repo": td / "no-clones-agent", "r_env": {"PATH": str(td / "empty-bin")}}
        # the magpie4 prong of every report and command below: an index folder and a clone folder (absent) in this
        # folder, never the repository's own (its own checks further down plant their cases)
        saved_m4 = globals()["M4_INDEX"], globals()["M4_CLONE"]
        globals()["M4_INDEX"], globals()["M4_CLONE"] = td / "agent" / "index" / "magpie4", td / "no-magpie4-clone"

        def rep(*args, **kw):
            return report(*args, **{**r_iso, **kw})

        def L(text, name):                               # the line of the report with this label
            return next((ln for ln in text.splitlines() if ln.split(" ", 1)[0] == name), "")
        selftest.write_fixture(root)
        store = td / "notes-store"
        ns = str(store)                                  # the test never reads the user's own notes; named, not via the
        try:                                             # environment variable, which a sealed copy ignores
            def g(*args):
                return subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.org",
                                       "-c", "commit.gpgsign=false", *args], check=True, capture_output=True, text=True).stdout.strip()

            def go(**kw):
                return ensure_index(root, out, cache, build_args=("--expect", "none"), **kw)

            def cli(*argv):
                return main(["--magpie-root", str(root), "--index", str(out), "--cache", str(cache), "--expect", "none",
                             "--notes-store", ns, "--r-index", str(r_iso["r_out"]), "--r-repo", str(r_iso["r_repo"]),
                             "--magpie4-index", str(M4_INDEX), "--magpie4-clone", str(M4_CLONE), *argv])

            def index_text():
                return (out / "declarations_index.json").read_text(encoding="utf-8")

            def token():
                return rep(root, out, cache, build=False, notes_store=ns)[2]["token"]

            decl = root / "core" / "declarations.gms"
            g("init", "-q")
            g("add", "-A")
            g("commit", "-qm", "one")
            one = g("rev-parse", "HEAD")
            expect("nothing built yet: a report-only call says missing, builds nothing and exits 1",
                   go(build=False)[0] == "missing" and not out.exists() and cli("--no-build") == 1 and not out.exists())
            s1 = go()
            expect("first call builds the index", s1[0] == "built" and (out / "MANIFEST.json").is_file())
            first_line = gams_words(*s1[:2])
            expect("the first build's gams line leads with built and served, then says plainly why (no index on disk), "
                   "not like a failure; a rebuild keeps its reason in brackets",
                   first_line.startswith("built in ") and ", served: the first index of this tree here" in first_line
                   and "MANIFEST" not in first_line and "did not finish" not in first_line
                   and gams_words("built", "the tree changed; 3 s") == "built (the tree changed; 3 s)")
            expect("no building directory or lock is left beside the index",
                   sorted(p.name for p in out.parent.iterdir()) == ["gams"])
            expect("second call finds it fresh, and the command exits 0", go()[0] == "fresh" and cli() == 0 and cli("--no-build") == 0)
            expect("the build is kept under the clean bucket", len(list((cache / "clean").iterdir())) == 1)
            t1 = token()
            decl.write_text(decl.read_text(encoding="utf-8").replace("pm_x(j) x (1)", "pm_x(j) x (1)\n pm_newsym(j) y (1)"), encoding="utf-8")
            text, rc, info = rep(root, out, cache, build=False, notes_store=ns)
            expect("an uncommitted edit: report-only says STALE, exits 1, names the uncommitted file, and the token differs",
                   rc == 1 and "STALE, not rebuilt" in text and "1 uncommitted file(s)" in text.splitlines()[0]
                   and info["token"] != t1 and info["token"] in text.splitlines()[0])
            g("commit", "-qam", "two")
            two = g("rev-parse", "HEAD")
            s2 = go()
            expect("a second commit with a new symbol: stale, rebuilt, and the index has the new symbol",
                   s2[0] == "built" and "pm_newsym" in index_text() and s2[2]["content_hash"] != s1[2]["content_hash"])
            g("checkout", "-q", one)
            before = (cache / "clean" / cache_key(s1[2])).stat().st_mtime
            time.sleep(0.05)
            s3 = go()
            expect("back on the first commit: restored from the cache, without the new symbol, fresh, same token as before",
                   s3[0] == "restored" and "pm_newsym" not in index_text() and go()[0] == "fresh" and token() == t1)
            expect("a restore refreshes the age of the cached build",
                   (cache / "clean" / cache_key(s1[2])).stat().st_mtime > before)
            g("checkout", "-q", two)
            expect("forward again: restored, with the new symbol", go()[0] == "restored" and "pm_newsym" in index_text())
            for k in range(3):                     # three edited states of the tree
                decl.write_text(decl.read_text(encoding="utf-8").replace("pm_newsym", f"pm_edit{k}").replace(f"pm_edit{k - 1}", f"pm_edit{k}"),
                                encoding="utf-8")
                s4 = go()
            expect("uncommitted edits: rebuilt each time, kept in the dirty bucket, of which only the newest two stay",
                   s4[0] == "built" and "pm_edit2" in index_text() and s4[2]["dirty_files"] == 1
                   and len(list((cache / "dirty").iterdir())) == KEEP_DIRTY and len(list((cache / "clean").iterdir())) == 2)
            g("commit", "-qam", "three")
            three = g("rev-parse", "HEAD")
            expect("committing an edit changes nothing in the tree: the index is still fresh", go()[0] == "fresh")
            g("checkout", "-q", two)
            expect("back on the second commit: restored", go()[0] == "restored" and "pm_edit" not in index_text())
            g("checkout", "-q", three)
            expect("a build made before its commit is found again after it, in the other bucket, and restored",
                   go()[0] == "restored" and "pm_edit2" in index_text())
            g("checkout", "-q", two)
            go()

            # an index or a cached build that cannot be trusted
            g("checkout", "-q", one)
            kept = cache / "clean" / cache_key(builder.identity(root))
            man = json.loads((kept / "MANIFEST.json").read_text(encoding="utf-8"))
            (kept / "MANIFEST.json").write_text(json.dumps(dict(man, generator_version="another")), encoding="utf-8")
            expect("a cached build made by another generator version is refused and the index is built",
                   go()[0] == "built" and go()[0] == "fresh")
            g("checkout", "-q", two)
            go()
            g("checkout", "-q", one)
            kept = cache / "clean" / cache_key(builder.identity(root))
            (kept / "declarations_index.json").write_text("{}", encoding="utf-8")
            expect("a cached build with an altered product is refused", go()[0] == "built" and "pm_x" in index_text())
            g("checkout", "-q", two)
            go()
            g("checkout", "-q", one)
            kept = cache / "clean" / cache_key(builder.identity(root))
            (kept / "MANIFEST.json").write_text('{"cut sho', encoding="utf-8")
            expect("a cached build whose manifest cannot be read is refused, without a crash", go()[0] == "built")
            (out / "MANIFEST.json").write_text('{"cut sho', encoding="utf-8")
            expect("an index whose manifest cannot be read is missing, not a crash, and is rebuilt or restored",
                   go(build=False)[0] == "missing" and go()[0] in ("built", "restored") and go()[0] == "fresh")
            (out / "stray_product.md").write_text("left behind\n", encoding="utf-8")
            expect("a file in the index that the build did not write makes it stale; the rebuild leaves it out",
                   go(build=False)[0] == "stale" and go()[0] in ("built", "restored") and not (out / "stray_product.md").exists())

            # input data
            data = root / "modules/14_yields/input/f14_yields.cs3"      # a file the module's list names
            before_id, t_before = builder.identity(root), token()
            data.write_text(data.read_text(encoding="utf-8").replace("Yields", "Other yields", 1), encoding="utf-8")
            after_id = builder.identity(root)
            expect("other input data: same tree content, another key and another token, so no cache hit, and a rebuild",
                   before_id["content_hash"] == after_id["content_hash"] and cache_key(before_id) != cache_key(after_id)
                   and token() != t_before and go()[0] == "built")
            (root / "input").mkdir(exist_ok=True)
            (root / "input/info.txt").write_text("Used data set: rev1_a.tgz\nmd5sum: 0\n\nUsed data set: rev1_b.tgz\n", encoding="utf-8")
            cfg = root / "config/default.cfg"
            # the shared fixture names its own cfg$input (the anomaly report's A13 reads it); the
            # first block is the one read, so take it out before appending the ones under test
            base = re.sub(r"^cfg\$input\s*<-\s*c\(.*?\)\n", "", cfg.read_text(encoding="utf-8"), count=1, flags=re.M | re.S)
            cfg.write_text(base + 'cfg$input <- c(regional = "rev1_a.tgz",\n               cellular = "rev1_b.tgz")\n', encoding="utf-8")
            expect("input on disk as configured", "are the ones config/default.cfg names" in input_line(root))
            # the module input files: the fixture's list names f14_yields.cs3 (on disk) and f14_missing.cs3 (not)
            listed_on, listed_off = root / "modules/14_yields/input/f14_yields.cs3", root / "modules/14_yields/input/f14_missing.cs3"
            some_line = input_line(root)
            listed_off.write_text("* description: here now\n", encoding="utf-8")
            every_line = input_line(root)
            listed_off.unlink()
            on_text = listed_on.read_text(encoding="utf-8")
            listed_on.unlink()
            none_line = input_line(root)
            listed_on.write_text(on_text, encoding="utf-8")
            same = "the 2 data sets on disk are the ones config/default.cfg names"
            expect("every module input file on disk: the input line is the one it always was, word for word",
                   every_line == same)
            expect("no module input file on disk, though input/info.txt names the data sets: the line says so (not unpacked)",
                   none_line == same + ", but none of the 2 module input files is on disk: the data sets are not unpacked "
                   "into modules/*/input/, so no data file can be read")
            expect("some module input files on disk: the line says how many and where the others are marked",
                   some_line == same + ", but only 1 of the 2 module input files are on disk "
                   "(index/gams/input_inventory.md marks the others): a statement about a missing file's data cannot be checked")
            cfg.write_text(base + 'cfg$input <- c(regional = "rev1_a.tgz",\n               cellular = "rev2_b.tgz")\n', encoding="utf-8")
            line = input_line(root)
            expect("a configuration that names other input data gets the mismatch line",
                   line.startswith("DIFFERS") and "On disk only: rev1_b.tgz" in line and "Named only: rev2_b.tgz" in line)
            expect("the mismatch line also says how many module input files are on disk when not all are",
                   line.endswith("Named only: rev2_b.tgz. Only 1 of the 2 module input files are on disk "
                                 "(index/gams/input_inventory.md marks the others): a statement about a missing file's data "
                                 "cannot be checked"))
            # the pointer to index/gams/input_inventory.md: only when that file is on disk (none before the first build)
            no_ix = td / "agent-noindex" / "index" / "gams"
            nb_txt = rep(root, no_ix, td / "agent-noindex" / ".cache" / "index", build=False, notes_store=ns)[0]
            ix_txt = rep(root, out, cache, build=False, notes_store=ns)[0]
            expect("no gams index on disk yet (a first run with --no-build): the input line does not point to "
                   "index/gams/input_inventory.md as if it were there, but says it marks the others once the index is "
                   "built; with the index on disk it points to it",
                   L(nb_txt, "input").endswith("Only 1 of the 2 module input files are on disk (index/gams/input_inventory.md "
                                               "will mark the others once the gams index is built): a statement about a "
                                               "missing file's data cannot be checked")
                   and not no_ix.exists() and (out / "input_inventory.md").is_file()
                   and "(index/gams/input_inventory.md marks the others)" in L(ix_txt, "input"))
            (root / "input/info.txt").unlink()
            expect("no input record on disk is said", "no input data on disk" in input_line(root))
            cfg.write_text(base, encoding="utf-8")

            # a build that fails leaves no index
            go()
            decl.write_text(decl.read_text(encoding="utf-8") + "* touched\n", encoding="utf-8")
            bad = ensure_index(root, out, cache, build_args=("--expect", "full"))
            expect("a rejected build is FAILED with its reason, and no index directory is left to be opened",
                   bad[0] == "failed" and not out.exists() and "exit 3" in bad[1] and "floor" in bad[1])
            text, rc, info = rep(root, out, cache, build_args=("--expect", "full"), notes_store=ns)
            expect("the command then says FAILED, not fresh, and exits 3",
                   rc == 3 and "FAILED, there is no gams index" in L(text, "gams") and "fresh" not in L(text, "gams"))
            expect("the next call builds again", go()[0] == "built")
            expect("a failure message carries no local path",
                   str(td) not in tail(f"Traceback\n  File \"{REPO}/gen/x.py\"\nValueError: bad {root}/main.gms", root, REPO)
                   and tail("a\nb\nc\nd", root, REPO) == "b | c | d" and tail("", root, REPO) == "the build left no fresh index")

            # a tree without git
            bare = td / "archive"
            selftest.write_fixture(bare)
            bout = td / "agent2" / "index" / "gams"
            b1 = ensure_index(bare, bout, cache, build_args=("--expect", "none"))
            (bare / "core" / "declarations.gms").write_text("parameters\n pm_y(j) y (1)\n;\n", encoding="utf-8")
            b2 = ensure_index(bare, bout, cache, build_args=("--expect", "none"))
            expect("a model tree without git gets an index, and a new one after an edit, stamped with the tree's own hash",
                   b1[0] in ("built", "restored") and b2[0] == "built"
                   and json.loads((bout / "MANIFEST.json").read_text())["magpie_sha"] == "tree-" + b2[2]["content_hash"][:12])
            part = ensure_index(bare, td / "agent3" / "index" / "gams", td / "cache3",
                                build_args=("--expect", "none", "--products", "switch_index"))
            expect("a build that exits 0 without leaving a fresh index is FAILED all the same, and nothing is left",
                   part[0] == "failed" and "exit 0" in part[1] and not (td / "agent3" / "index" / "gams").exists())

            # two sessions
            lock = Lock(out.parent / ".gams.lock")
            with lock:
                held = lock.held and (out.parent / ".gams.lock").exists()
            expect("the lock is taken and released", held and not (out.parent / ".gams.lock").exists())

            # eviction
            ev = td / "evict"
            for kind, n in (("clean", 7), ("dirty", 4)):
                for k in range(n):
                    d = ev / kind / f"k{k}"
                    d.mkdir(parents=True)
                    os.utime(d, (1000 + k, 1000 + k))
            gone = evict(ev)
            expect("the newest five clean and two dirty builds are kept",
                   sorted(p.name for p in (ev / "clean").iterdir()) == ["k2", "k3", "k4", "k5", "k6"]
                   and sorted(p.name for p in (ev / "dirty").iterdir()) == ["k2", "k3"] and len(gone) == 4)

            go()
            text, rc, info = rep(root, out, cache, build=False, notes_store=ns)
            expect("the report has the eight lines and the token, and exits 0 when a fresh index is in place",
                   rc == 0 and [ln.split()[0] for ln in text.splitlines()[:8]]
                   == ["context", "agent", "gams", "r", "magpie4", "input", "clones", "notes"]
                   and info["token"] in text.splitlines()[0] and "none yet" in L(text, "notes"))
            hub_repo = td / "hub agent"                    # a small agent repository: its hub, and an older one
            (hub_repo / "gen").mkdir(parents=True)
            (hub_repo / "gen" / "status.py").write_text("x\n", encoding="utf-8")
            h_env = {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, "GIT_CONFIG_GLOBAL": os.devnull,
                     "GIT_CONFIG_NOSYSTEM": "1"}
            subprocess.run(["git", "init", "-q", str(hub_repo)], check=True, capture_output=True, env=h_env)
            for h_text in ("# MAgPIE agent\n\nold\n", "# MAgPIE agent\n\nnew\n"):
                (hub_repo / "AGENT.md").write_text(h_text, encoding="utf-8")
                for h_args in (["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@example.org", "commit", "-qm", "x"]):
                    subprocess.run(["git", "-C", str(hub_repo), *h_args], check=True, capture_output=True, env=h_env)
            h_got = {}
            for h_case, h_files in (("none", {}), ("same", {"AGENT.md": h_text, "CLAUDE.md": h_text, "AGENTS.md": h_text}),
                                    ("own", {"CLAUDE.md": "# MAgPIE project notes\n"}), ("no AGENTS.md", {"CLAUDE.md": h_text}),
                                    ("old", {"CLAUDE.md": "# MAgPIE agent\n\nold\n", "AGENTS.md": h_text})):
                for h_name, h_file in h_files.items():
                    (root / h_name).write_text(h_file, encoding="utf-8")
                h_txt, h_rc, _ = rep(root, out, cache, build=False, notes_store=ns, agent_repo=hub_repo)
                h_got[h_case] = (h_rc, [ln for ln in h_txt.splitlines() if ln.startswith("hub ")])
                for h_name in h_files:
                    (root / h_name).unlink()
            expect("a `hub` line only for a copy of another version of the hub, or for a copy without AGENTS.md; it names "
                   "tools/deploy_hub.py, and the exit code is as without it",
                   [h_got[x] for x in ("none", "same", "own")] == [(rc, [])] * 3
                   and all(h_got[x][0] == rc and len(h_got[x][1]) == 1 and "tools/deploy_hub.py" in h_got[x][1][0]
                           for x in ("no AGENTS.md", "old"))
                   and "AGENTS.md is missing" in h_got["no AGENTS.md"][1][0] and "another version" in h_got["old"][1][0])
            store.mkdir()
            (store / "bad.json").write_text("{", encoding="utf-8")
            text, rc, info = rep(root, out, cache, build=False, notes_store=ns)
            marked = td / "marked-agent"
            marked.mkdir()
            (marked / notes_tool.SEALED_MARK).write_text("sealed copy\n", encoding="utf-8")
            unmarked = td / "unmarked-agent"
            unmarked.mkdir()
            expect("the test reads no store outside its own folder: HOME and the store variable are set aside",
                   all(str(c).startswith(str(td) + os.sep)
                       for c in notes_tool.store_candidates(None, repo=unmarked, personal=True)[0]))
            expect("in a sealed copy the notes line says the notes are off; outside one it says they were not read",
                   notes_tool.sealed_copy(td) is None
                   and notes_line(root, repo=marked)[0].startswith("off in a sealed copy")
                   and notes_tool.SEALED_PERSONAL not in notes_line(root, repo=marked)[0]
                   and notes_line(root, repo=unmarked)[0] == notes_tool.NOT_ASKED)
            # --personal governs the notes line: a note in the (test) home store, one in notes/personal, one
            # in a store the environment variable names
            def note_file(d, i):
                d.mkdir(parents=True, exist_ok=True)
                (d / f"{i}.json").write_text(json.dumps({"id": i, "text": "t", "kind": "why", "evidence": [
                    {"path": "core/declarations.gms", "line": 1, "quote": "no such line here"}]}), encoding="utf-8")
            note_file(td / "test-home" / ".magpie-agent" / "notes", "h1")
            note_file(unmarked / "notes" / "personal", "l1")
            note_file(marked / "notes" / "personal", "m1")
            env_store = td / "env-notes"
            note_file(env_store, "e1")
            os.environ[notes_tool.ENV] = str(env_store)
            try:
                dflt_line, dflt_ok = notes_line(root, repo=unmarked)
                pers_line, _ = notes_line(root, repo=unmarked, personal=True)
                seal_line, _ = notes_line(root, repo=marked, personal=True)
                seal_store, _ = notes_line(root, str(env_store), repo=marked, personal=True)
            finally:
                del os.environ[notes_tool.ENV]
            both_line, _ = notes_line(root, repo=unmarked, personal=True)
            expect("the notes line without --personal says the notes were not read and names the flag, though notes and "
                   "the variable are there; it is no error",
                   dflt_line == notes_tool.NOT_ASKED and "--personal" in dflt_line and dflt_ok)
            expect("the notes line with --personal reads the variable's store, or without it both standard stores",
                   "1 do not match this tree" in pers_line and "env-notes" in pers_line
                   and "2 do not match this tree" in both_line and "~/.magpie-agent/notes" in both_line
                   and "unmarked-agent" in both_line)
            expect("the notes line in a sealed copy with --personal: off, and says --personal does not turn them on; "
                   "--notes-store still reads its store",
                   seal_line.startswith("off in a sealed copy") and notes_tool.SEALED_PERSONAL in seal_line
                   and "1 do not match this tree" in seal_store)
            text_d, rc_d, _ = rep(root, out, cache, build=False, notes_repo=unmarked)   # unmarked: holds in a sealed copy too
            expect("the report without --personal: the notes line says not read, and the exit code is unchanged (0)",
                   rc_d == 0 and L(text_d, "notes") == "notes    " + notes_tool.NOT_ASKED)
            text_m, rc_m, _ = rep(root, out, cache, build=False, notes_repo=marked)
            expect("the report reads the sealed state of the repository it is handed: a marked one gives the sealed notes line",
                   rc_m == 0 and L(text_m, "notes") == "notes    " + notes_tool.off_reason(False, marked)
                   and L(text_m, "notes").startswith("notes    off in a sealed copy"))
            # the command line end to end, without --notes-store: notes sit in the (test) home store, in notes/personal
            # of an unmarked repository standing in for this one, and in the store the variable names
            def cli_notes(*argv):
                buf = io.StringIO()
                saved_repo, notes_tool.REPO = notes_tool.REPO, unmarked
                os.environ[notes_tool.ENV] = str(env_store)
                try:
                    with contextlib.redirect_stdout(buf):
                        rc_c = main(["--magpie-root", str(root), "--index", str(out), "--cache", str(cache),
                                     "--r-index", str(r_iso["r_out"]), "--r-repo", str(r_iso["r_repo"]), "--magpie4-index", str(M4_INDEX), "--magpie4-clone", str(M4_CLONE),
                                     "--expect", "none", "--no-build", *argv])
                finally:
                    notes_tool.REPO = saved_repo
                    del os.environ[notes_tool.ENV]
                return rc_c, L(buf.getvalue(), "notes")
            c_dflt, c_pers = cli_notes(), cli_notes("--personal")
            expect("the command without --personal or --notes-store: the notes line says not read, though notes and the "
                   "variable are there; with --personal it reads the variable's store",
                   c_dflt == (0, "notes    " + notes_tool.NOT_ASKED)
                   and c_pers[0] == 0 and "1 do not match this tree" in c_pers[1] and "env-notes" in c_pers[1])
            fake = td / "fake-agent"
            (fake / "preproc" / "scripts").mkdir(parents=True)
            (fake / "preproc" / "scripts" / "clone_packages.py").write_text('PACKAGES = ["zz_test_pkg", "madrat"]\n', encoding="utf-8")
            (fake / ".cache" / "sources" / "zz_other_clone").mkdir(parents=True)   # a clone found only in the fake repository
            (fake / ".cache" / "sources" / "zz_other_clone" / "DESCRIPTION").write_text("Package: zz_other_clone\nVersion: 1\n", encoding="utf-8")
            (fake / ".cache" / "sources" / "zz_test_pkg").mkdir(parents=True)     # and one that matches its pin, only there
            (fake / ".cache" / "sources" / "zz_test_pkg" / "DESCRIPTION").write_text("Package: zz_test_pkg\nVersion: 1.0\n", encoding="utf-8")
            (root / "input").mkdir(exist_ok=True)
            (root / "input" / "renv.lock").write_text(json.dumps({"Packages": {"zz_test_pkg": {"Version": "1.0", "RemoteSha": "a" * 40},
                                                                       "madrat": {"Version": "2.0"}}}), encoding="utf-8")
            expect("the clones line expects every package the clone script would clone (pinned with a commit), clone or not",
                   clones_line(root, repo=fake).startswith("1 of 3 package clones"))   # magpie4, zz_other_clone, zz_test_pkg (matches)
            expect("every expected package has a clone, and one pinned without a commit (madrat, which the clone script "
                   "skips) is not named as missing", "no clone of" not in clones_line(root, repo=fake))
            # the real clone set: mrland imports mstools (toolHoldConstantBeyondEnd, ...). A lockfile pins it, no clone
            real = td / "real-clone-set"
            (real / "preproc" / "scripts").mkdir(parents=True)
            shutil.copy(REPO / "preproc" / "scripts" / "clone_packages.py", real / "preproc" / "scripts" / "clone_packages.py")
            (root / "input" / "renv.lock").write_text(json.dumps({"Packages": {"mstools": {"Version": "0.15.0", "RemoteSha": "b" * 40}}}),
                                                     encoding="utf-8")
            ms_line = clones_line(root, repo=real)
            import pins as pins_tool
            expect("mstools, which the mr* packages import, is in the clone script's set; pinned with no clone, the clones "
                   "line names it, with the clone command and the ask",
                   "mstools" in pins_tool.preprocessing_packages(real) and ms_line.startswith("0 of 2 package clones")
                   and ms_line.endswith("; no clone of mstools, so its code cannot be read here (ask the user first, it needs "
                                        "the network: python3 magpie-agent/preproc/scripts/clone_packages.py, then "
                                        "python3 magpie-agent/gen/status.py)"))
            (root / "input" / "renv.lock").write_text(json.dumps({"Packages": {p: {"Version": "1", "RemoteSha": "c" * 40}
                                                                               for p in ("mstools", "mrland", "madrat")}}),
                                                     encoding="utf-8")
            none_cl = clones_line(root, repo=real)
            expect("with no preprocessing clone at all, the clones line counts the missing ones instead of listing them",
                   none_cl.startswith("0 of 4 package clones") and "; none of the 3 packages the clone script clones has a "
                   "clone, so their code cannot be read here (ask the user first" in none_cl and "mstools" not in none_cl)
            # the other packages whose functions make data values (GDPuc's currency conversion in calc* functions and
            # magpie4's reports, gdx2's readGDX under every magpie4 report, lpjmlkit's read_io in readLandInG)
            (root / "input" / "renv.lock").write_text(json.dumps({"Packages": {p: {"Version": "1", "RemoteSha": "d" * 40}
                                                                               for p in ("GDPuc", "gdx2", "lpjmlkit", "mstools")}}),
                                                     encoding="utf-8")
            (real / ".cache" / "sources" / "mstools").mkdir(parents=True)          # one preprocessing clone, so the line lists
            (real / ".cache" / "sources" / "mstools" / "DESCRIPTION").write_text("Package: mstools\nVersion: 1\n", encoding="utf-8")
            data_cl = clones_line(root, repo=real)
            expect("GDPuc, gdx2 and lpjmlkit are in the clone script's set; pinned with no clone, the clones line names them",
                   {"GDPuc", "gdx2", "lpjmlkit"} <= set(pins_tool.preprocessing_packages(real))
                   and data_cl.startswith("1 of 5 package clones")
                   and "; no clone of GDPuc, gdx2 and lpjmlkit, so their code cannot be read here" in data_cl)
            shutil.rmtree(real / ".cache")
            # the R index parses the clone set without what clone_packages.py names NOT_INDEXED, and the two lists agree
            expect("build_index.R's PACKAGES is clone_packages.py's PACKAGES without its NOT_INDEXED: mstools is parsed "
                   "into index/r; GDPuc, gdx2, lpjmlkit and the framework utilities are cloned, not parsed",
                   index_list_divergence(REPO) == "" and "mstools" in r_indexed_packages(REPO)
                   and not {"GDPuc", "gdx2", "lpjmlkit", "magclass"} & set(r_indexed_packages(REPO)))
            div = td / "diverged-agent"
            (div / "preproc" / "scripts").mkdir(parents=True)
            (div / "preproc" / "scripts" / "build_index.R").write_text('PACKAGES <- c(\n  "madrat", "mrold"\n)\n', encoding="utf-8")
            (div / "preproc" / "scripts" / "clone_packages.py").write_text(
                'PACKAGES = ["madrat", "mrnew", "gms"]\nNOT_INDEXED = ["gms", "gone"]\n', encoding="utf-8")
            expect("NEGATIVE CONTROL: lists that diverge are reported, each way (a cloned package neither parsed nor named "
                   "NOT_INDEXED, a parsed one not cloned, a NOT_INDEXED one not cloned)",
                   index_list_divergence(div) == "NOT_INDEXED names packages not cloned: gone; cloned, not indexed and not "
                   "in NOT_INDEXED: mrnew; in build_index.R but not cloned, or in NOT_INDEXED: mrold")
            # magpie4 with no renv library in the model root: no installed version to compare; a clone at the lockfile's
            # pin is said to be citable as that version, here as in gen/pins.py's row and the magpie4 line
            m4a = td / "m4-agent"
            m4cl = m4a / ".cache" / "sources" / "magpie4"
            m4cl.mkdir(parents=True)
            (m4cl / "DESCRIPTION").write_text("Package: magpie4\nVersion: 2.76.4\n", encoding="utf-8")
            genv = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
            for args in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                                                         "commit", "-qm", "x"]):
                subprocess.run(["git", "-C", str(m4cl), *args], check=True, capture_output=True, env=genv)
            m4sha_cl = subprocess.run(["git", "-C", str(m4cl), "rev-parse", "HEAD"], check=True, capture_output=True,
                                      text=True, env=genv).stdout.strip()
            (root / "input" / "renv.lock").write_text(json.dumps({"Packages": {"magpie4": {"Version": "2.76.4",
                                                                                           "RemoteSha": m4sha_cl}}}), encoding="utf-8")
            m4_alone = clones_line(root, repo=m4a)
            m4_pins = pins_tool.render(pins_tool.status(root, [m4a / ".cache" / "sources"], None, repo=m4a))
            want_cite = f"input/renv.lock's pin (2.76.4, commit {m4sha_cl[:9]}), so cite it as that version"
            expect("no renv library, the magpie4 clone at input/renv.lock's pin: the clones line does not say 'do not print a "
                   "line number' for it but to cite it as that version, and gen/pins.py's row and legend say the same "
                   "(not a bare 'pin - (active renv library of the checkout)' and 'may be any version')",
                   m4_alone == "0 of 1 package clones match what you run; magpie4: there is no renv library in the model "
                   "root to compare it against, and its clone is at " + want_cite
                   and "  PIN MISSING   magpie4        pin - (no installed magpie4: the model root has no renv library to "
                   "compare against) | clone 2.76.4, at " + want_cite in m4_pins
                   and "PIN MISSING for magpie4 here means no installed magpie4 to compare against" in m4_pins
                   and "may be any version" not in m4_pins and "active renv library" not in m4_pins)
            (m4a / ".cache" / "sources" / "mrx").mkdir(parents=True)                # another clone that does not match
            (m4a / ".cache" / "sources" / "mrx" / "DESCRIPTION").write_text("Package: mrx\nVersion: 1\n", encoding="utf-8")
            m4_with = clones_line(root, repo=m4a)
            (root / "input" / "renv.lock").write_text(json.dumps({"Packages": {"magpie4": {"Version": "2.76.3",
                                                                                           "RemoteSha": "9" * 40}}}), encoding="utf-8")
            m4_other = clones_line(root, repo=m4a)
            expect("beside another clone that does not match, the line keeps 'name its version' (the hub's rule: a line"
                   " number from such a clone carries the version read) and excepts magpie4; a clone that is not the"
                   " lockfile's magpie4 is not called citable",
                   m4_with.startswith("0 of 2 package clones match what you run; name its version with any line number from"
                                      " one that does not (python3 magpie-agent/gen/pins.py lists them), except magpie4: there is no renv"
                                      " library")
                   and m4_other == "0 of 2 package clones match what you run; name its version with any line number from one"
                   " that does not (python3 magpie-agent/gen/pins.py lists them)")
            # gdx2 (and GDPuc), cloned at input/renv.lock's pin, are called by magpie4 for its reports with the renv
            # library's version: release-6 audit F2's fixture (clone 0.5.0 at the lockfile's commit, library 0.6.0),
            # where the line counted gdx2 as matching what you run
            rda = td / "rd-agent"
            (rda / "preproc" / "scripts").mkdir(parents=True)
            shutil.copy(REPO / "preproc" / "scripts" / "clone_packages.py", rda / "preproc" / "scripts" / "clone_packages.py")
            g2 = rda / ".cache" / "sources" / "gdx2"
            g2.mkdir(parents=True)
            (g2 / "DESCRIPTION").write_text("Package: gdx2\nVersion: 0.5.0\n", encoding="utf-8")
            for args in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                                                         "commit", "-qm", "x"]):
                subprocess.run(["git", "-C", str(g2), *args], check=True, capture_output=True, env=genv)
            g2sha = subprocess.run(["git", "-C", str(g2), "rev-parse", "HEAD"], check=True, capture_output=True, text=True,
                                   env=genv).stdout.strip()
            (rda / ".cache" / "sources" / "magpie4").mkdir(parents=True)
            (rda / ".cache" / "sources" / "magpie4" / "DESCRIPTION").write_text("Package: magpie4\nVersion: 2.0\n", encoding="utf-8")
            (root / "input" / "renv.lock").write_text(json.dumps({"Packages": {"gdx2": {"Version": "0.5.0", "RemoteSha": g2sha}}}),
                                                     encoding="utf-8")
            rlib = root / "renv" / "library" / "macos" / "R-4.5" / "aarch64-apple-darwin20"
            for name, extra in (("gdx2", "Version: 0.6.0\nRemoteType: github\nRemoteSha: " + "f" * 40),
                                ("magpie4", "Version: 2.0\nRepository: CRAN")):
                (rlib / name).mkdir(parents=True)
                (rlib / name / "DESCRIPTION").write_text(f"Package: {name}\n{extra}\n", encoding="utf-8")
            rd_other = clones_line(root, repo=rda)
            (rlib / "gdx2" / "DESCRIPTION").write_text(f"Package: gdx2\nVersion: 0.5.0\nRemoteType: github\nRemoteSha: {g2sha}\n",
                                                      encoding="utf-8")
            rd_same = clones_line(root, repo=rda)
            shutil.rmtree(root / "renv")
            rd_none = clones_line(root, repo=rda)
            expect("gdx2 at input/renv.lock's pin, the renv library's gdx2 another version (audit F2): the clones line does "
                   "not count it as matching what you run, names it with the library's version and says not to cite it as "
                   "the code that ran; with the library's gdx2 the clone's it is counted; with no renv library it is not",
                   rd_other == "1 of 1 package clones match what you run; gdx2 is not counted: cloned at input/renv.lock's "
                   "pin, the input data's, but magpie4 calls it for its reports with the version in the renv library (the "
                   "renv library has gdx2 0.6.0, commit fffffffff, not the clone's), so for a report value do not cite the "
                   "clone as the code that ran: say which version you "
                   "read (python3 magpie-agent/gen/pins.py)"
                   and rd_same == "2 of 2 package clones match what you run"
                   and "gdx2 is not counted" in rd_none
                   and "(the model root has no renv library to compare against)" in rd_none)
            (root / "input" / "renv.lock").unlink()
            expect("a notes store that cannot be read is said, and the command exits 2",
                   rc == 2 and "UNREADABLE store" in L(text, "notes") and cli("--no-build") == 2)

            # ---- the R prong (index/r): every case planted in this folder, with a stand-in repository whose
            # clones and scripts are fakes, a fake Rscript and the model fixture above ----
            ra = td / "r-agent"
            rscripts = ra / "preproc" / "scripts"
            (rscripts / "lib").mkdir(parents=True)
            for rel in R_GENERATOR:
                (ra / rel).write_text(f"# stand-in for {rel}\n", encoding="utf-8")
            (rscripts / "build_liveness.py").write_text(
                "import json, sys, pathlib\n"
                "d = pathlib.Path(sys.argv[sys.argv.index('--index-dir') + 1])\n"
                "assert '--sources' in sys.argv\n"
                "mode = (pathlib.Path(sys.argv[0]).parent / 'mode').read_text().strip()\n"
                "fns = json.loads((d / 'functions.json').read_text())['functions']\n"
                "cls = {} if mode == 'liveness_empty' else {f['name']: {'status': 'Active'} for f in fns}\n"
                "(d / 'liveness.json').write_text(json.dumps({'classifications': cls}))\n", encoding="utf-8")
            src = ra / "preproc" / ".cache" / "sources"
            clone = src / "mrfake"
            (clone / "R").mkdir(parents=True)
            (clone / "DESCRIPTION").write_text("Package: mrfake\nVersion: 1.0\n", encoding="utf-8")
            (clone / "R" / "calcA.R").write_text("calcA <- function() 1\n", encoding="utf-8")
            pin_sha = "c" * 40

            def set_pins(version="1.0", sha=None, lock_version=None, source_dir=None):
                sha = sha or pin_sha
                (ra / "preproc" / "project").mkdir(parents=True, exist_ok=True)
                (ra / "preproc" / "project" / "version_pins.json").write_text(json.dumps(
                    {"packages": {"mrfake": {"version": version, "sha": sha, "source_dir": source_dir or str(clone)}}}),
                    encoding="utf-8")
                (root / "input").mkdir(exist_ok=True)
                (root / "input" / "renv.lock").write_text(json.dumps(
                    {"Packages": {"mrfake": {"Version": lock_version or version, "RemoteSha": sha}}}), encoding="utf-8")
            set_pins()
            nobin, fakebin = td / "empty-bin", td / "fake-bin"
            nobin.mkdir(exist_ok=True)
            fakebin.mkdir()
            calls = fakebin / "calls.jsonl"
            (fakebin / "Rscript").write_text(f"#!{sys.executable}\nGIT = {shutil.which('git')!r}\n" + r'''
import json, os, subprocess, sys, pathlib, time
here = pathlib.Path(__file__).resolve().parent
args = sys.argv[1:]
if args == ["--version"]:                             # what the magpie4 freshness check asks (R does not start)
    print("Rscript (R) version 4.5.0 (fake)")
    sys.exit(0)
with open(here / "calls.jsonl", "a") as f:
    f.write(json.dumps({"args": args, "cwd": os.getcwd(), "magpie_dir": os.environ.get("MAGPIE_DIR"),
                        "tmpdir": os.environ.get("TMPDIR")}) + "\n")
mode = (here / "mode").read_text().strip()
if args[1] == "-e":                                   # the preflight: R starts; R loads the packages
    if mode == "nostart":
        print("Fatal error: cannot create 'R_TempDir'", file=sys.stderr)
        sys.exit(2)
    if "requireNamespace" in args[2] and mode == "nopkg":
        print("jsonlite", end="")
        sys.exit(3)
    if mode == "pfhang":                              # R never answers, with a grandchild in its process group
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(20)"])
        (here / "pids.tmp").write_text(json.dumps({"rscript": os.getpid(), "child": child.pid}))
        os.replace(here / "pids.tmp", here / "pids.json")       # whole, so a reader never sees it half written
        time.sleep(20)
    sys.exit(0)
script = pathlib.Path(args[1]).name
if script == "extract.R":                             # the magpie4 prong's parser
    outp = pathlib.Path(args[args.index("--out") + 1])
    clone_dir = pathlib.Path(args[args.index("--clone") + 1])
    if mode == "m4fail":
        print("Error in parse(path): R/a.R:3:1: unexpected '}'", file=sys.stderr)
        sys.exit(1)
    if mode == "m4nopkg":
        print("Error in loadNamespace(x) : there is no package called \u2018jsonlite\u2019", file=sys.stderr)
        sys.exit(1)
    if mode == "m4nothing":
        sys.exit(0)
    if mode == "m4garbage":
        outp.write_text("[1, 2")
        sys.exit(0)
    if mode == "m4sleep":
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(20)"])
        (here / "pids.tmp").write_text(json.dumps({"rscript": os.getpid(), "child": child.pid}))
        os.replace(here / "pids.tmp", here / "pids.json")
        time.sleep(20)
    if mode == "m4touch":                             # the clone changes while it is read
        with open(clone_dir / "R" / "a.R", "a") as f:
            f.write("# touched\n")
    raw = json.loads((here / "m4raw.json").read_text())
    if mode == "m4empty":
        raw = dict(raw, functions=[], gdx_calls=[], calls=[])
    outp.write_text(json.dumps(raw))
    sys.exit(0)
if mode == "nopkg_build" and script == "build_index.R":   # a package the preflight did not know of
    print("Error in loadNamespace(x) : there is no package called \u2018data.table\u2019", file=sys.stderr)
    print("Execution halted", file=sys.stderr)
    sys.exit(1)
if mode == "sleep" and script == "build_index.R":    # hangs, with a grandchild in its process group
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(20)"])
    (here / "pids.tmp").write_text(json.dumps({"rscript": os.getpid(), "child": child.pid}))
    os.replace(here / "pids.tmp", here / "pids.json")           # whole, so a reader never sees it half written
    time.sleep(20)
out = pathlib.Path(args[args.index("--out") + 1])
sources = pathlib.Path(args[args.index("--sources") + 1])
out.mkdir(parents=True, exist_ok=True)
def w(name, obj):
    (out / name).write_text(json.dumps(obj))
if mode == "fail" or (mode == "fail_boundary" and script == "boundary_map_builder.R"):
    print("Error in parse(rfile): unexpected symbol", file=sys.stderr)
    sys.exit(1)
if mode == "nothing":
    sys.exit(0)
if mode == "emptyjson":
    for n in ("functions.json", "callgraph.json", "unresolved_calls.json", "build_log.json", "boundary.json"):
        w(n, {})
    sys.exit(0)
pins = json.loads((pathlib.Path(args[1]).resolve().parents[1] / "project" / "version_pins.json").read_text())["packages"]
if script == "build_index.R":
    shas, parsed = {}, []
    for p, e in pins.items():
        d = sources / p                               # the clone folder it is handed, not e["source_dir"]
        if not (d / "R").is_dir():
            continue
        parsed.append(p)
        r = subprocess.run([GIT, "-C", str(d), "rev-parse", "HEAD"], capture_output=True, text=True)
        shas[p] = r.stdout.strip() if r.returncode == 0 and (d / ".git").exists() else e["sha"]
    errs = ([{"file": "mrfake/R/bad.R", "error": "<text>:1:5: unexpected symbol"},
             {"file": "mrnotpinned", "error": "not listed in project/version_pins.json"}] if mode == "parse_error" else [])
    w("functions.json", {"functions": [{"name": "calcA", "type": "calc", "pkg": "mrfake"}]})
    w("callgraph.json", {"edges": [{"from": "fullX", "to": "calcA"}]})
    w("unresolved_calls.json", {"unresolved": []})
    def own(p):                                       # the clone's DESCRIPTION version, as build_index.R records it
        import re as _re
        m = _re.search(r"^Version:\s*(\S+)", (sources / p / "DESCRIPTION").read_text(), _re.M) \
            if (sources / p / "DESCRIPTION").is_file() else None
        return m.group(1) if m else pins[p]["version"]
    w("build_log.json", {"package_versions": {p: "9.9" if mode == "wrongpins" else own(p) for p in parsed},
                         "package_shas": shas, "packages_parsed": parsed, "parse_errors": errs})
elif script == "boundary_map_builder.R":
    if mode == "boundary_empty":
        w("boundary.json", {"boundary": [{"file": "a.mz"}], "summary": {"total_magpie_inputs": 0}})
    else:
        w("boundary.json", {"boundary": [{"file": "a.mz", "producer_fn": "fullX"}], "summary": {"total_magpie_inputs": 1},
                            "parse_error_files": []})
''', encoding="utf-8")
            (fakebin / "Rscript").chmod(0o755)

            def mode(m):
                (fakebin / "mode").write_text(m, encoding="utf-8")
                (rscripts / "mode").write_text(m, encoding="utf-8")
            mode("ok")
            rr = td / "r-out" / "index" / "r"
            ns2 = str(td / "notes-store-2")                  # a store with nothing in it: the notes line does not set the exit code here

            def rkey():                                      # the identity an R build of the current state records
                return r_key(r_identity(root, ra), r_clone_record(ra))

            def rgo(path=fakebin, extra=None, **kw):
                return ensure_r_index(root, rr, ra, env={"PATH": str(path), **(extra or {})}, **kw)

            def rrep(path=fakebin, extra=None, **kw):
                kw.setdefault("notes_store", ns2)
                return report(root, out, cache, build_args=("--expect", "none"), r_out=rr, r_repo=ra,
                              r_env={"PATH": str(path), **(extra or {})}, **kw)

            def leftovers():                                 # building folders, a lock or a record left beside index/r
                return sorted(p.name for p in rr.parent.iterdir() if p.name.startswith(".")) if rr.parent.exists() else []

            def cleared():
                return not rr.exists() and leftovers() == []

            def ncalls():
                return len(calls.read_text(encoding="utf-8").splitlines()) if calls.exists() else 0
            info_txt = root / "input" / "info.txt"
            if info_txt.exists():
                info_txt.unlink()
            stamp = iter(range(100, 1000))

            def touch_input():                               # other input data on disk: the R index is stale
                info_txt.write_text(f"Used data set: rev{next(stamp)}_a.tgz\nmd5sum: 0\n", encoding="utf-8")
            text, rc, info = rrep(path=nobin)
            expect("R prong, no R: ABSENT names the missing Rscript and the command that would build it, leaves no "
                   "index/r, and the exit code stays 0 while the GAMS index is served",
                   L(text, "r").startswith("r        ABSENT: no R: Rscript is not on PATH; to build it: install R")
                   and STATUS_CMD in L(text, "r") and cleared() and rc == 0
                   and info["prongs"]["gams"]["state"] in SERVED and out.is_dir())
            os.replace(src, src.with_name("sources-off"))
            src.mkdir()
            text, rc, _ = rrep()
            expect("R prong, an empty clone folder: ABSENT names the missing clones and the clone command, exit 0",
                   L(text, "r").startswith("r        ABSENT: no package clones") and CLONE_CMD in L(text, "r")
                   and cleared() and rc == 0)
            src.rmdir()
            os.replace(src.with_name("sources-off"), src)
            calls.unlink(missing_ok=True)
            text, rc, _ = rrep()
            core = sorted(R_CORE + ("MANIFEST.json",))
            expect("R prong, no input data (no input/info.txt): the clone products are built, the line names "
                   "boundary.json and liveness.json as missing and why; the model tree has no download script, so it "
                   "says to ask the user how input data is fetched and guesses no command; exit 0",
                   rc == 0 and L(text, "r").startswith("r        built (no index on disk")
                   and "without boundary.json, liveness.json: no input data (input/info.txt is missing); " + NO_INPUT_CMD
                   in L(text, "r") and "Rscript" not in L(text, "r") and sorted(p.name for p in rr.iterdir()) == core
                   and leftovers() == [])
            (root / DOWNLOAD_SCRIPT).parent.mkdir(parents=True, exist_ok=True)
            (root / DOWNLOAD_SCRIPT).write_text("# stand-in\n", encoding="utf-8")
            with_script = input_command(root)
            (root / DOWNLOAD_SCRIPT).unlink()
            expect("R prong, a model tree with scripts/start/download_data.R: the command is that script, and the user "
                   "is asked first", with_script.startswith("ask the user first; it downloads input data into the model "
                                                            "folder: Rscript scripts/start/download_data.R (run in the model folder)")
                   and input_command(root) == NO_INPUT_CMD)
            rcalls = [json.loads(ln) for ln in calls.read_text(encoding="utf-8").splitlines()]
            expect("R is run as Rscript --vanilla, outside the model tree, with the model as MAGPIE_DIR and its temporary "
                   "folder in the working directory that is removed afterwards; first the two preflight calls (R starts; "
                   "R loads the packages), then build_index.R with --out and the clone folder as --sources",
                   rcalls and all(c["args"][0] == "--vanilla" and c["magpie_dir"] == str(root)
                                  and find_magpie_root(Path(c["cwd"])) is None and c["tmpdir"] == c["cwd"]
                                  and not Path(c["cwd"]).resolve().is_relative_to(root) and not Path(c["cwd"]).exists()
                                  for c in rcalls)
                   and [c["args"][1] for c in rcalls[:2]] == ["-e", "-e"] and "requireNamespace" in rcalls[1]["args"][2]
                   and '"jsonlite"' in rcalls[1]["args"][2] and len({c["cwd"] for c in rcalls}) == 1
                   and [Path(c["args"][1]).name for c in rcalls[2:]] == ["build_index.R"]
                   and rcalls[2]["args"][rcalls[2]["args"].index("--sources") + 1] == str(src)
                   and "--out" in rcalls[2]["args"])
            again = rgo()
            expect("R prong, a second call: fresh, and still names the products it lacks",
                   again["state"] == "fresh" and r_words(again).startswith("fresh; without boundary.json, liveness.json"))
            expect("R prong, a fresh index is served without R on PATH (no build is needed, so none is attempted)",
                   rgo(path=nobin)["state"] == "fresh" and rr.is_dir())
            info_txt.write_text("Used data set: rev1_a.tgz\nmd5sum: 0\n", encoding="utf-8")
            st, why, _ = check_r_index(rr, root, ra, r_identity(root, ra))
            r1 = rgo()
            expect("R prong, input data appears: stale for that reason, rebuilt with boundary.json and liveness.json",
                   st == "stale" and why == "input data is on disk now" and r1["state"] == "built" and not r1["skipped"]
                   and (rr / "boundary.json").is_file() and (rr / "liveness.json").is_file() and rgo()["state"] == "fresh")
            info_txt.write_text("Used data set: rev2_a.tgz\nmd5sum: 1\n", encoding="utf-8")
            expect("R prong, other input data: stale, so boundary and liveness are not served as of the old data",
                   check_r_index(rr, root, ra, r_identity(root, ra))[:2]
                   == ("stale", "the input data or the model scripts changed since this index was built"))
            mode("fail")
            text, rc, info = rrep()
            expect("R prong, a build that fails (Rscript exits 1): FAILED with the script and its error, the old "
                   "index removed and nothing partial left; exit 3, and the last line names r as failed and gams as served",
                   L(text, "r").startswith("r        FAILED, there is no r index (build_index.R: exit 1: Error in parse")
                   and cleared() and rc == 3 and info["prongs"]["gams"]["state"] in SERVED and out.is_dir()
                   and text.splitlines()[-1] == "exit 3: the r index build FAILED; indexes still served: gams")
            store_bad = td / "notes-store"                  # holds bad.json from above: it cannot be read (exit 2 alone)
            touch_input()
            text, rc, _ = rrep(notes_store=str(store_bad))
            expect("R prong, a failed build and a notes store that cannot be read: exit 3, not 2 (3 takes precedence)",
                   rc == 3 and "UNREADABLE store" in L(text, "notes") and "FAILED, there is no r index" in L(text, "r"))
            mode("ok")
            rgo()
            mode("fail_boundary")
            info_txt.write_text("Used data set: rev3_a.tgz\nmd5sum: 2\n", encoding="utf-8")
            fb = rgo()
            expect("R prong, a build whose clone products pass and whose boundary step fails: FAILED, and neither "
                   "the clone products nor the old index are left",
                   fb["state"] == "failed" and fb["detail"].startswith("boundary_map_builder.R: exit 1") and cleared())
            for m, want in (("nothing", "functions.json was not written"),
                            ("emptyjson", "functions.json came out empty (no functions field)"),
                            ("boundary_empty", "boundary.json came out empty (it found no MAgPIE input files)"),
                            ("liveness_empty", "liveness.json came out empty (no classifications)")):
                mode(m)
                e = rgo()
                expect(f"R prong, a build that exits 0 but comes out empty ({m}): FAILED ({want}), nothing left",
                       e["state"] == "failed" and e["detail"] == want and cleared())
            mode("ok")
            pins_f = ra / "preproc" / "project" / "version_pins.json"
            pj = json.loads(pins_f.read_text(encoding="utf-8"))
            pj["packages"]["mrmissing"] = {"version": "1.0", "sha": pin_sha, "source_dir": str(clone.with_name("mrmissing"))}
            pins_f.write_text(json.dumps(pj), encoding="utf-8")
            nc = rgo()
            fresh_nc = rgo()
            expect("R prong, a pinned package without a clone: built from the others; the line says partial, names it "
                   "and gives the clone command; the next call says fresh, partial, never plainly fresh",
                   nc["state"] == "built" and nc["coverage"]["no_clone"] == ["mrmissing"]
                   and ", partial: 1 of 2 packages (no clone: mrmissing): what is missing is not in it" in r_words(nc)
                   and f"{CLONE_CMD} clones the missing packages" in r_words(nc)
                   and fresh_nc["state"] == "fresh" and r_words(fresh_nc).startswith("fresh, partial: 1 of 2 packages (no clone: mrmissing)")
                   and r_indexed_packages(REPO)[:2] == ["madrat", "mrcommons"])
            (clone.with_name("mrmissing") / "R").mkdir(parents=True)        # the user clones it (a copy, not a git checkout)
            (clone.with_name("mrmissing") / "R" / "calcM.R").write_text("calcM <- function() 1\n", encoding="utf-8")
            st, why, _ = check_r_index(rr, root, ra, r_identity(root, ra))
            nc2 = rgo()
            expect("R prong, the missing package's clone appears: the partial index is stale for that reason and is "
                   "rebuilt with it, no longer partial",
                   st == "stale" and why.startswith("the package clones changed since this index was built (mrmissing: no clone then")
                   and nc2["state"] == "built" and coverage_words(nc2["coverage"]) == "" and rgo()["state"] == "fresh")
            shutil.rmtree(clone.with_name("mrmissing"))
            st_gone, why_gone, _ = check_r_index(rr, root, ra, r_identity(root, ra))
            expect("R prong, a clone that goes away after the build: stale",
                   st_gone == "stale" and "mrmissing: a copy that is not a git checkout then, no clone now" in why_gone)
            set_pins()
            mode("parse_error")
            pe = rgo()
            pe_fresh = rgo()
            expect("R prong, files R could not parse and a package that is not pinned: built, partial, both named; the "
                   "next call says fresh, partial with the same names",
                   pe["state"] == "built" and "not in the pins of the last clone run: mrnotpinned" in r_words(pe)
                   and "1 file(s) R could not parse: mrfake/R/bad.R" in r_words(pe)
                   and r_words(pe_fresh).startswith("fresh, partial: (not in the pins of the last clone run: mrnotpinned; 1 "
                                                    "file(s) R could not parse: mrfake/R/bad.R)"))
            expect("a package build_index.R parses that the last clone run did not pin (mstools, for a clone run made "
                   "before it joined the set): the r line does not say the lockfile lacks it, and gives the clone "
                   "command and the ask",
                   coverage_words({"packages": 13, "parsed": 12, "no_clone": [], "not_pinned": ["mstools"], "unparsed": []})
                   == (", partial: 12 of 13 packages (not in the pins of the last clone run: mstools): what is missing is "
                       f"not in it (index/r/build_log.json lists it); {CLONE_CMD} clones those the lockfile pins "
                       f"({CLONE_ASK}), then {STATUS_CMD}; the clones line names those with no clone"))
            mode("ok")
            info_txt.write_text("Used data set: rev3b_a.tgz\nmd5sum: 2\n", encoding="utf-8")   # stale again, so a build runs
            mode("emptyjson")
            text, rc, _ = rrep()                              # the mode is an empty build again
            expect("R prong, an empty build through the command: exit 3, and the line says FAILED",
                   rc == 3 and "FAILED, there is no r index" in L(text, "r") and "the r index build FAILED" in text)
            mode("wrongpins")
            wp = rgo()
            expect("R prong, a build whose build_log does not match the pins: FAILED by the freshness rule, nothing left",
                   wp["state"] == "failed" and wp["detail"].startswith("the build does not match the pins: the index drifts from renv.lock (1 package(s)): ")
                   and "mrfake: index built against 9.9" in wp["detail"] and cleared())
            mode("ok")
            set_pins(source_dir=str(td / "moved-away" / "mrfake"))   # pins written before the checkout was moved
            moved = rgo()
            expect("R prong, version_pins.json names its clones at an old absolute path: the build reads the clones the "
                   "check looked at (passed as --sources) and is built",
                   moved["state"] == "built" and not (td / "moved-away").exists())
            set_pins()
            expect("R prong, the R index scripts read the clone folder they are handed, never source_dir from "
                   "version_pins.json, and they load jsonlite (which the preflight checks)",
                   all("r_sources_dir(agent_dir)" in (REPO / rel).read_text(encoding="utf-8")
                       and "$source_dir" not in (REPO / rel).read_text(encoding="utf-8") for rel in R_SCRIPTS)
                   and "jsonlite" in r_script_packages(REPO))
            set_pins(version="1.0", lock_version="2.0")       # the lockfile moved; the clones did not
            st, why, _ = check_r_index(rr, root, ra, r_identity(root, ra))
            text, rc, info = rrep()
            expect("R prong, the lockfile pins another version: the index is stale; the clones are not the pinned "
                   "versions, so ABSENT with the clone command, the stale index removed, exit 0",
                   st == "stale" and "mrfake: index built against 1.0, renv.lock pins 2.0" in why
                   and L(text, "r").startswith("r        ABSENT: the package clones are not the versions the lockfile pins")
                   and CLONE_CMD in L(text, "r") and "was removed" in L(text, "r") and cleared() and rc == 0)
            set_pins()
            # the preflight: R must start and load the scripts' packages, as the build starts it
            for m, want, cmd in (("nostart", "R cannot start here (Rscript --vanilla exits 2: Fatal error: cannot create "
                                             "'R_TempDir')", "TMPDIR"),
                                 ("nopkg", "R packages the index scripts load are not installed for Rscript --vanilla "
                                           "outside renv: jsonlite", "install.packages(c(\"jsonlite\")")):
                rgo()
                touch_input()
                mode(m)
                n0 = ncalls()
                text, rc, _ = rrep()
                rc_names = [Path(json.loads(ln)["args"][1]).name for ln in calls.read_text(encoding="utf-8").splitlines()[n0:]]
                expect(f"R prong, preflight ({m}): ABSENT with R's own reason and what to do, no build started, the "
                       "stale index removed, exit 0, and no failure record",
                       L(text, "r").startswith(f"r        ABSENT: {want}; to build it: ") and cmd in L(text, "r")
                       and "build_index.R" not in rc_names and rc == 0 and cleared())
                mode("ok")
            g_c = ["git", "-C", str(clone), "-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "commit.gpgsign=false"]
            subprocess.run(g_c[:3] + ["init", "-q"], check=True, capture_output=True)
            subprocess.run(g_c + ["add", "-A"], check=True, capture_output=True)
            subprocess.run(g_c + ["commit", "-qm", "c1"], check=True, capture_output=True)
            head1 = subprocess.run(g_c[:3] + ["rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
            set_pins(sha=head1)
            expect("R prong, clones at the pinned commit: built", rgo()["state"] == "built")
            (clone / "R" / "calcB.R").write_text("calcB <- function() 2\n", encoding="utf-8")
            subprocess.run(g_c + ["add", "-A"], check=True, capture_output=True)
            subprocess.run(g_c + ["commit", "-qm", "c2"], check=True, capture_output=True)
            nb_text, nb_rc, _ = rrep(build=False)
            st, why, _ = check_r_index(rr, root, ra, r_identity(root, ra))
            expect("R prong, a clone moved to another commit after the build: stale (the freshness rule says so); "
                   "--no-build reports STALE, says why it cannot be rebuilt and the command, keeps the index, and exits 1",
                   st == "stale" and "moved since the index was built" in why and nb_rc == 1
                   and L(nb_text, "r").startswith("r        STALE, not rebuilt") and "cannot be built here" in L(nb_text, "r")
                   and f"to build it: {CLONE_ASK}: {CLONE_CMD}" in L(nb_text, "r") and rr.is_dir())
            subprocess.run(g_c[:3] + ["checkout", "-q", head1], check=True, capture_output=True)
            expect("R prong, the clone back at its pin: fresh again", rgo()["state"] == "fresh")
            pl_text, _, _ = rrep()
            expect("R prong, a plain pinned state: the r line names no fallback and no snapshot",
                   L(pl_text, "r").startswith("r        fresh") and "bootstrap fallback" not in L(pl_text, "r")
                   and "version_pins.json" not in L(pl_text, "r") and "unverified" not in L(pl_text, "r"))
            # a recorded bootstrap fallback: the pin's commit could not be fetched, the clone is at another commit
            # and another version; clone_state.json records it
            (clone / "DESCRIPTION").write_text("Package: mrfake\nVersion: 1.1\n", encoding="utf-8")
            subprocess.run(g_c + ["commit", "-qam", "fallback"], check=True, capture_output=True)
            head_fb = subprocess.run(g_c[:3] + ["rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
            want_sha = "d" * 40
            set_pins(version="1.0", sha=want_sha)
            cstate = ra / "preproc" / "project" / "clone_state.json"
            cstate.write_text(json.dumps({"bootstrap_fallbacks": [
                {"pkg": "mrfake", "requested_sha": want_sha, "actual_sha": head_fb, "requested_version": "1.0"}]}),
                encoding="utf-8")
            fb1_text, fb1_rc, _ = rrep()
            fb_log = json.loads((rr / "build_log.json").read_text(encoding="utf-8"))
            fb2_text, fb2_rc, _ = rrep()
            fb_note = ("mrfake's part of index/r describes a clone at another commit than the pin (a recorded bootstrap "
                       "fallback: clone 1.1, pin 1.0): line numbers from it need version 1.1 named")
            expect("R prong, a recorded bootstrap fallback at another version: built, then fresh (not rebuilt), with the "
                   "build_log recording the clone's own version; both r lines say its part of index/r is of another "
                   "commit, with both versions",
                   L(fb1_text, "r").startswith("r        built") and fb_note in L(fb1_text, "r")
                   and L(fb2_text, "r").startswith("r        fresh") and fb_note in L(fb2_text, "r")
                   and fb_log["package_versions"]["mrfake"] == "1.1" and fb1_rc == 0 and fb2_rc == 0)
            cstate.write_text(json.dumps({"bootstrap_fallbacks": [
                {"pkg": "mrfake", "requested_sha": "e" * 40, "actual_sha": head_fb}]}), encoding="utf-8")
            expect("R prong, a fallback record for another pin does not excuse the version difference: stale",
                   check_r_index(rr, root, ra, r_identity(root, ra))[0] == "stale")
            cstate.unlink()
            subprocess.run(g_c[:3] + ["checkout", "-q", head1], check=True, capture_output=True)   # DESCRIPTION 1.0 again
            set_pins(sha=head1)
            # no input/renv.lock: the clones are judged only against the pins an earlier clone run recorded
            (root / "input" / "renv.lock").unlink()
            sn_text, _, _ = rrep()
            expect("R prong, no input/renv.lock: the r line says the index was judged only against version_pins.json, "
                   "the record an earlier clone run left on this machine, and is unverified",
                   L(sn_text, "r").startswith(("r        fresh", "r        built"))
                   and "judged only against preproc/project/version_pins.json, the record an earlier clone run left on "
                       "this machine (there is no input/renv.lock): unverified" in L(sn_text, "r"))
            set_pins(sha=head1)
            # the clone command the r line gives: the network warning, and the pins it would clone at
            with tempfile.TemporaryDirectory() as ctd:
                croot, crepo = Path(ctd) / "model", Path(ctd) / "model" / "magpie-agent"
                (croot / "input").mkdir(parents=True)
                (crepo / "preproc" / "project").mkdir(parents=True)
                lockj = json.dumps({"Packages": {"madrat": {"Version": "1.0", "RemoteSha": "a" * 40}}})
                (croot / "input" / "renv.lock").write_text(lockj, encoding="utf-8")
                cc_input = clone_command(croot, crepo)
                (croot / "input" / "renv.lock").unlink()
                (croot / "renv.lock").write_text(lockj, encoding="utf-8")
                cc_model = clone_command(croot, crepo)
                (croot / "renv.lock").unlink()
                cc_none = clone_command(croot, crepo)
                (crepo / "preproc" / "project" / "version_pins.json").write_text(json.dumps(
                    {"packages": {"madrat": {"version": "1.0", "sha": "a" * 40}}}), encoding="utf-8")
                cc_snap = clone_command(croot, crepo)
            expect("R prong, the clone command: with input/renv.lock it warns that cloning needs the network and the "
                   "user's word, and names no fallback",
                   cc_input == f"{CLONE_ASK}: {CLONE_CMD}, then {STATUS_CMD}")
            # the words themselves, not the constant: a change of CLONE_ASK's wording must fail here
            expect("R prong, the clone command: every form of it says, in these words, to ask the user and that cloning "
                   "needs the network",
                   all("ask the user" in c and "network" in c for c in (cc_input, cc_model, cc_none, cc_snap)))
            expect("R prong, the clone command: with only the model root's renv.lock it says those pins are the model's "
                   "own library, not the preprocessing's",
                   cc_model.startswith(f"{CLONE_ASK}: {CLONE_CMD} (the model root has no input/renv.lock") and
                   "the model's own R library, not the preprocessing" in cc_model)
            expect("R prong, the clone command: with no lockfile and no recorded pins it says there are no pins to clone "
                   "at and asks for the lockfile, still with the network warning",
                   cc_none.startswith("there are no pins to clone at: the model root has no input/renv.lock and no "
                                      "renv.lock") and CLONE_ASK in cc_none and "--renv-lock" in cc_none)
            expect("R prong, the clone command: with only pins recorded on this machine it says so",
                   CLONE_ASK in cc_snap and "pins an earlier clone run recorded on this machine" in cc_snap)
            expect("R prong, the lockfile back: fresh, and neither note", rgo()["state"] in ("fresh", "built")
                   and "unverified" not in L(rrep()[0], "r"))
            shutil.rmtree(rr)
            nb_text, nb_rc, _ = rrep(build=False)
            expect("R prong, --no-build with everything a build needs but no index: MISSING, exit 1, nothing built",
                   L(nb_text, "r").startswith("r        MISSING, not built (no index on disk)") and nb_rc == 1 and not rr.exists())
            rr.mkdir(parents=True)
            for n in R_CORE + R_INPUT:
                shutil.copy(td / "r-agent" / "preproc" / "project" / "version_pins.json", rr / n)
            st, why, _ = check_r_index(rr, root, ra, r_identity(root, ra))
            expect("R prong, an index/r written by hand (no MANIFEST.json): missing, and rebuilt",
                   st == "missing" and "built by hand" in why and rgo()["state"] == "built")
            (rr / "functions.json").write_text('{"functions": []}', encoding="utf-8")
            st_alt = check_r_index(rr, root, ra, r_identity(root, ra))[:2]
            rgo()
            (rr / "stray.json").write_text("{}", encoding="utf-8")
            st_stray = check_r_index(rr, root, ra, r_identity(root, ra))[:2]
            expect("R prong, a product altered after the build, or a file the build did not write: stale, and the "
                   "rebuild leaves the stray file out",
                   st_alt == ("stale", "functions.json is missing or was altered after the build")
                   and st_stray == ("stale", "stray.json is in the index directory but was not written by this build")
                   and rgo()["state"] == "built" and not (rr / "stray.json").exists())
            (rscripts / "build_index.R").write_text("# stand-in, edited\n", encoding="utf-8")
            expect("R prong, the R index scripts changed: stale, rebuilt",
                   check_r_index(rr, root, ra, r_identity(root, ra))[1] == "the R index scripts changed since this index was built"
                   and rgo()["state"] == "built")

            # ---- locks: a live owner (BUSY), a dead owner, another host ----
            ended = subprocess.run([sys.executable, "-c", "import os; print(os.getpid())"], capture_output=True, text=True)
            dead_pid = int(ended.stdout.strip())
            holder = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"])
            rlock = rr.parent / ".r.lock"
            saved_wait = LOCK_WAIT
            globals()["LOCK_WAIT"] = 1
            try:
                rlock.write_text(json.dumps({"pid": dead_pid, "host": HOST, "since": time.time()}), encoding="utf-8")
                touch_input()
                expect("R prong, a lock whose process has ended (same host) is stale whatever its age: taken over, the "
                       "index built, the lock released", rgo()["state"] == "built" and leftovers() == [])
                live = json.dumps({"pid": holder.pid, "host": HOST, "since": time.time()})
                rlock.write_text(live, encoding="utf-8")
                expect("R prong, a live lock and a fresh index: the index is served (fresh), nothing waits",
                       rgo()["state"] == "fresh")
                touch_input()
                n0, t_busy = ncalls(), time.time()
                busy = rgo()
                t_busy = time.time() - t_busy
                text, rc, _ = rrep()
                expect("R prong, a live lock held by another session (same host) and a stale index: BUSY after the wait, "
                       "no build started, the other session's lock and the stale index left alone, exit 1",
                       busy["state"] == "busy" and ncalls() == n0 and rlock.read_text(encoding="utf-8") == live
                       and rr.is_dir() and t_busy < LOCK_WAIT + 3
                       and L(text, "r").startswith(f"r        BUSY: another session is building it (another session (process {holder.pid}")
                       and "no r index is served now" in L(text, "r") and rc == 1, timing=(t_busy, LOCK_WAIT + 3))
                rlock.write_text(json.dumps({"pid": 1, "host": "elsewhere.example", "since": time.time()}), encoding="utf-8")
                foreign_live = rgo()["state"]
                os.utime(rlock, (time.time() - LOCK_STALE - 60,) * 2)
                expect("R prong, a lock from another host is live for 10 minutes (BUSY), then stale (taken over, built)",
                       foreign_live == "busy" and rgo()["state"] == "built" and leftovers() == [])
                glock = out.parent / ".gams.lock"
                glock.write_text(live, encoding="utf-8")
                decl.write_text(decl.read_text(encoding="utf-8") + "* touched for the lock\n", encoding="utf-8")
                gb = go()
                glock.unlink()
                expect("GAMS prong, a live lock and a stale index: BUSY, not built", gb[0] == "busy" and go()[0] == "built")
                own = Lock(td / "own.lock")
                own.acquire()
                (td / "own.lock").write_text("another session's lock\n", encoding="utf-8")
                own.release()
                expect("a lock is released only while it is still this session's",
                       (td / "own.lock").read_text(encoding="utf-8") == "another session's lock\n")
            finally:
                globals()["LOCK_WAIT"] = saved_wait
                holder.kill()
                holder.wait()
                rlock.unlink(missing_ok=True)

            # ---- leftovers of ended processes ----
            priv = td / "priv-tmp"
            priv.mkdir()
            planted = {f".r-building-{dead_pid}-{HOSTTAG}-ab": True, f".gams-incoming-{dead_pid}-{HOSTTAG}-cd": True,
                       f".r-building-{os.getpid()}-{HOSTTAG}-ef": False, ".r-building-legacy1": True,
                       ".r-building-legacy2": False, f".r-building-{dead_pid}-00000000-gh": False}
            for name in planted:
                (rr.parent / name).mkdir()
            os.utime(rr.parent / ".r-building-legacy1", (time.time() - LOCK_STALE - 60,) * 2)
            (priv / f"r-index-cwd-{dead_pid}-{HOSTTAG}-x").mkdir()
            (priv / f"r-index-cwd-{os.getpid()}-{HOSTTAG}-y").mkdir()
            sw_cache = td / "sweep-cache"
            c_planted = {f"clean/.0123abcd0123abcd-incoming-{dead_pid}-{HOSTTAG}-z": True,
                         f"dirty/.0123abcd0123abcd-old-{dead_pid}-{HOSTTAG}-1": True,
                         f"clean/.0123abcd0123abcd-incoming-{os.getpid()}-{HOSTTAG}-w": False, "clean/0123abcd0123abcd": False}
            for name in c_planted:
                (sw_cache / name).mkdir(parents=True)
            gone = sweep_leftovers(rr.parent, tmp=priv, cache=sw_cache)
            expect("building folders of ended processes on this host, and old ones without an owner, are removed; live "
                   "ones, recent ones and another host's recent ones are kept; so are R's working folders; a cache copy "
                   "cut short by an ended process is removed, a live one and the cached builds are kept",
                   sorted(gone) == sorted([n for n, g in planted.items() if g] + [f"r-index-cwd-{dead_pid}-{HOSTTAG}-x"]
                                          + [n.split("/")[1] for n, g in c_planted.items() if g])
                   and all((rr.parent / n).exists() != g for n, g in planted.items())
                   and all((sw_cache / n).exists() != g for n, g in c_planted.items())
                   and (priv / f"r-index-cwd-{os.getpid()}-{HOSTTAG}-y").exists())
            for n in planted:
                shutil.rmtree(rr.parent / n, ignore_errors=True)
            a_dir, b_dir = td / "swap-a", td / "swap-b"
            for d, n in ((a_dir, "x"), (b_dir, "y")):
                d.mkdir()
                (d / n).write_text(n, encoding="utf-8")
            ctypes.set_errno(0)
            exchanged = _exchange(a_dir, b_dir)
            # some file systems (GPFS on clusters) answer EINVAL: there swap_in's second way is the right one
            refused = not exchanged and ctypes.get_errno() in (errno.EINVAL, errno.ENOSYS, errno.EOPNOTSUPP)
            swapped = (a_dir / "y").is_file() and (b_dir / "x").is_file()
            (td / "swap-c").mkdir()
            (td / "swap-c" / "z").write_text("z", encoding="utf-8")
            swap_in(td / "swap-c", b_dir)
            expect("the final move swaps the new index and the served one in one system call (macOS, Linux; not where the file system "
                   "refuses it); swap_in "
                   "leaves the new content in place and nothing beside it",
                   ((exchanged and swapped) or (refused and not swapped)
                    or (not exchanged and not sys.platform.startswith(("darwin", "linux"))))
                   and sorted(p.name for p in b_dir.iterdir()) == ["z"] and not (td / "swap-c").exists()
                   and not [p for p in td.iterdir() if p.name.startswith(".swap-b-old")])

            # ---- time budget: a build that runs out of time ----
            mode("sleep")
            (fakebin / "pids.json").unlink(missing_ok=True)
            touch_input()
            t_to = time.time()
            to = rgo(extra={R_BUDGET_ENV: "2"})
            t_to = time.time() - t_to
            pids = read_pids(fakebin / "pids.json")

            def ended_within(pid, secs=3.0):
                if pid is None:                       # the fake never wrote its pids (read_pids): not shown to have ended
                    return False
                stop = time.time() + secs
                while time.time() < stop:
                    if not pid_alive(pid):
                        return True
                    time.sleep(0.1)
                return False
            expect("R prong, a build that runs out of its budget (2 s here, set by the environment variable): FAILED "
                   "(timed out) with the retry command, killed with its whole process group (a grandchild included), "
                   "no index, no building folder, the lock released, and a failure record written",
                   to["state"] == "failed" and to["detail"].startswith(f"timed out after 2 s (the R budget; {R_BUDGET_ENV} sets it)")
                   and RETRY_CMD in to["detail"] and t_to < 10 and ended_within(pids.get("rscript")) and ended_within(pids.get("child"))
                   and not rr.exists() and leftovers() == [".r-failed.json"] and active_record(rr, rkey()) is not None, timing=(t_to, 10))
            mode("ok")
            n0 = ncalls()
            rec_r = rgo()
            text, rc, _ = rrep()
            expect("R prong, within 6 hours of a timeout: the recorded failure is reported (FAILED, with the time and "
                   "how to retry now), nothing is built, exit 3",
                   rec_r["state"] == "failed" and rec_r.get("recorded") and "not retried by itself until" in rec_r["detail"]
                   and ncalls() == n0 and rc == 3 and f"to retry now, from the model root: {RETRY_CMD}" in L(text, "r") and not rr.exists())
            nb_text, nb_rc, _ = rrep(build=False)
            rt = rgo(retry=True)
            expect("R prong, --no-build mentions the timed-out build; --retry builds at once and clears the record",
                   "a build timed out at" in L(nb_text, "r") and nb_rc == 1
                   and rt["state"] == "built" and not record_path(rr).exists() and leftovers() == [])
            touch_input()
            write_record(rr, "timed out after 60 s", rkey(), at=time.time() - FAIL_HOLD - 60)
            expect("R prong, a failure record older than 6 hours does not hold a build back",
                   rgo()["state"] == "built" and not record_path(rr).exists())
            ap_help = io.StringIO()
            with contextlib.redirect_stdout(ap_help):
                try:
                    main(["--help"])
                except SystemExit:
                    pass
            expect("--retry is a flag of the status command, and the docstring names the budget variable",
                   "--retry" in ap_help.getvalue() and R_BUDGET_ENV in __doc__ and "120 s" in __doc__ and "60 s" in __doc__
                   and DEADLINE_ENV in __doc__ and "90 s" in __doc__ and GAMS_BUDGET_ENV in __doc__ and PREFLIGHT_ENV in __doc__)

            # ---- SIGTERM during an R build: the lock, the building folder and the process group are cleaned up ----
            mode("sleep")
            (fakebin / "pids.json").unlink(missing_ok=True)
            touch_input()
            sig_tmp = td / "sig-tmp"
            sig_tmp.mkdir()
            sig_had = (rr / "MANIFEST.json").is_file()       # a stale index the build was to replace
            git_dir = os.path.dirname(shutil.which("git") or "/usr/bin/git")

            def r_stopped():                             # a status run stopped by SIGTERM during its R build
                (fakebin / "pids.json").unlink(missing_ok=True)
                proc = subprocess.Popen([sys.executable, str(HERE), "--magpie-root", str(root), "--index", str(out), "--cache",
                                         str(cache), "--expect", "none", "--notes-store", ns2, "--r-index", str(rr),
                                         "--r-repo", str(ra), "--magpie4-index", str(M4_INDEX), "--magpie4-clone", str(M4_CLONE)],
                                        env={"PATH": os.pathsep.join([str(fakebin), git_dir, "/usr/bin", "/bin"]),
                                             "TMPDIR": str(sig_tmp), "HOME": str(td / "test-home"), R_BUDGET_ENV: "60"},
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                stop = time.time() + 60
                while not (fakebin / "pids.json").exists() and time.time() < stop and proc.poll() is None:
                    time.sleep(0.1)
                spids = read_pids(fakebin / "pids.json")
                proc.send_signal(signal.SIGTERM)
                try:
                    _, s_err = proc.communicate(timeout=30)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    _, s_err = proc.communicate()
                return proc, spids, s_err
            proc, spids, s_err = r_stopped()
            expect("SIGTERM during an R build: exit 143, the lock released, no building folder, R's working folder "
                   "removed, the R process group (a grandchild included) killed",
                   spids and proc.returncode == 128 + signal.SIGTERM and "stopped by signal 15" in s_err
                   and not (rr.parent / ".r.lock").exists() and not [p for p in leftovers() if "-building-" in p]
                   and not [p for p in sig_tmp.iterdir() if p.name.startswith("r-index-cwd-")]
                   and ended_within(spids.get("rscript", 0) or dead_pid) and ended_within(spids.get("child", 0) or dead_pid))
            sig_gone = not rr.exists()
            sig_one, sig_nb = record_path(rr).is_file(), rgo(build=False)
            sig_again = r_stopped()                      # so the next run did start the build once more
            sig_text, _, _ = rrep()
            expect("SIGTERM during an R build that was to replace a stale index: the old index is removed as well, and "
                   "the next run's line says there is no r index, as on disk",
                   sig_had and sig_gone and "FAILED, there is no r index (interrupted twice in a row: " in L(sig_text, "r")
                   and not rr.exists())
            sig_rec = active_record(rr, rkey())
            expect("SIGTERM during an R build: the build writes its own record (interrupted, with the signal); the next "
                   "session starts the build once more, and when that one is stopped too, the one after it reports the "
                   "record with the retry command instead of starting the same build",
                   sig_one and "a build was interrupted at " in sig_nb["detail"] and bool(sig_again[1])
                   and sig_again[0].returncode == 128 + signal.SIGTERM
                   and sig_rec is not None and "stopped by signal 15" in sig_rec["reason"]
                   and rgo()["state"] == "failed" and not marker_path(rr).exists())
            mode("ok")
            rgo(retry=True)

            # ---- run_group: output through files, so a process left holding it cannot delay the result ----
            holder_py = td / "holder.py"
            holder_py.write_text("import subprocess, sys, pathlib\n"
                                 "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'], "
                                 "start_new_session=True)\n"
                                 "pathlib.Path(sys.argv[1]).write_text(str(p.pid))\n"
                                 "print('done')\n", encoding="utf-8")
            t_rg = time.monotonic()
            rg = run_group([sys.executable, str(holder_py), str(td / "holder.pid")], timeout=10)
            t_rg = time.monotonic() - t_rg
            escaped = [int((td / "holder.pid").read_text(encoding="utf-8"))]
            expect("a step that ends at once while a process it started in a session of its own still holds its output: "
                   "the result and its output come back at once, not as a timeout",
                   rg[0] == 0 and rg[1].strip() == "done" and t_rg < 3, timing=(t_rg, 3))

            straggler_py = td / "straggler.py"
            straggler_py.write_text("import subprocess, sys, pathlib\n"
                                    "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'])\n"
                                    "pathlib.Path(sys.argv[1]).write_text(str(p.pid))\n", encoding="utf-8")
            rg2 = run_group([sys.executable, str(straggler_py), str(td / "straggler.pid")], timeout=10)
            expect("a step that ends while a process it started in its own group still runs: that process is killed "
                   "with the group", rg2[0] == 0 and ended_within(int((td / "straggler.pid").read_text(encoding="utf-8"))))

            # ---- the GAMS build: its budget, its record, the cache, the identity the record names ----
            fake_build = td / "fake-gams" / "build.py"
            fake_build.parent.mkdir()
            gcalls = fake_build.parent / "calls.txt"
            fake_build.write_text(
                "import json, os, subprocess, sys, time, pathlib\n"
                "here = pathlib.Path(__file__).resolve().parent\n"
                "with open(here / 'calls.txt', 'a') as f:\n"
                "    f.write('x\\n')\n"
                "g = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(40)'], start_new_session=True)\n"
                "c = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(40)'])\n"
                "(here / 'pids.tmp').write_text(json.dumps({'build': os.getpid(), 'child': c.pid, 'escaped': g.pid}))\n"
                "os.replace(here / 'pids.tmp', here / 'pids.json')\n"
                "time.sleep(40)\n", encoding="utf-8")

            def ngams():
                return len(gcalls.read_text(encoding="utf-8").splitlines()) if gcalls.exists() else 0
            decl_text = decl.read_text(encoding="utf-8")
            state_a = go()
            key_a = cache_key(builder.identity(root))
            saved_build = GAMS_BUILD
            globals()["GAMS_BUILD"] = fake_build
            os.environ[GAMS_BUDGET_ENV] = "2"
            try:
                decl.write_text(decl_text + "* state B\n", encoding="utf-8")
                key_b = cache_key(builder.identity(root))
                t_g = time.monotonic()
                gt = go()
                t_g = time.monotonic() - t_g
                gp = read_pids(fake_build.parent / "pids.json")
                escaped.append(gp.get("escaped"))
                rec_b = active_record(out, key_b)
                expect("GAMS prong, a build that runs out of its budget (2 s here, MAGPIE_AGENT_GAMS_BUDGET), with a "
                       "process that left its group holding the output: FAILED with the retry command, back within the "
                       "budget, its group killed, no index, a record that names this tree, no marker left",
                       state_a[0] in SERVED and gt[0] == "failed"
                       and gt[1].startswith(f"timed out after 2 s (the GAMS budget; {GAMS_BUDGET_ENV} sets it)")
                       and RETRY_CMD in gt[1] and t_g < 6 and ended_within(gp.get("build")) and ended_within(gp.get("child"))
                       and not out.exists() and rec_b is not None and rec_b["identity"] == key_b
                       and not marker_path(out).exists(), timing=(t_g, 6))
                n0 = ngams()
                g2 = go()
                text_g, rc_g, _ = rep(root, out, cache, build_args=("--expect", "none"), notes_store=ns2)
                expect("GAMS prong, the same tree within 6 hours: the recorded failure is reported (FAILED, exit 3), no "
                       "build is started",
                       g2[0] == "failed" and "not retried by itself until" in g2[1] and ngams() == n0 and rc_g == 3
                       and f"to retry now, from the model root: {RETRY_CMD}" in L(text_g, "gams"))
                decl.write_text(decl_text, encoding="utf-8")
                g3 = go()
                expect("GAMS prong, back on a tree whose index is in the cache: restored though a record is in place "
                       "(a restore is a copy, not a build), and no build is started",
                       g3[0] == "restored" and ngams() == n0 and cache_key(builder.identity(root)) == key_a)
                decl.write_text(decl_text + "* state B\n", encoding="utf-8")
                g4 = go()
                decl.write_text(decl_text + "* state C\n", encoding="utf-8")
                g5 = go()
                expect("GAMS prong, the record holds only its own tree: state B again is FAILED (recorded), a changed "
                       "tree is built as usual (the build is started)",
                       g4[0] == "failed" and "not retried by itself until" in g4[1] and g5[0] == "failed"
                       and ngams() == n0 + 1 and active_record(out, cache_key(builder.identity(root))) is not None)
                escaped.append(read_pids(fake_build.parent / "pids.json").get("escaped"))
                decl.write_text(decl_text + "* state B\n", encoding="utf-8")
                go()                                    # B's record again (C's replaced it)
                decl.write_text(decl_text, encoding="utf-8")
                go()                                    # state A restored: a stale index for state B below
                decl.write_text(decl_text + "* state B\n", encoding="utf-8")
                g7_had = (out / "MANIFEST.json").is_file()
                junk = cache / "clean" / key_b
                junk.mkdir(parents=True, exist_ok=True)
                (junk / "MANIFEST.json").write_text("{}", encoding="utf-8")
                n1 = ngams()
                g7 = go()
                glock_b = out.parent / ".gams.lock"
                glock_b.write_text(json.dumps({"pid": os.getpid(), "host": HOST, "since": time.time()}), encoding="utf-8")
                t_g8 = time.monotonic()
                g8 = go()
                t_g8 = time.monotonic() - t_g8
                glock_b.unlink()
                expect("GAMS prong, a record and a cached entry under its key that fails its check: the entry is refused "
                       "and the record still holds (FAILED, no build, the stale index removed); with another session's "
                       "lock in place the record is reported at once, without waiting for the lock",
                       g7[0] == "failed" and "not retried by itself until" in g7[1] and ngams() == n1
                       and not junk.exists() and g7_had and not out.exists() and g8[0] == "failed" and "not retried by itself until" in g8[1]
                       and t_g8 < 2, timing=(t_g8, 2))
                gwrap = td / "gams_sigterm.py"
                gwrap.write_text(f"import sys; sys.path.insert(0, {str(HERE.parent)!r}); import status\n"
                                 f"from pathlib import Path\nstatus.GAMS_BUILD = Path({str(fake_build)!r})\n"
                                 f"sys.exit(status.main())\n", encoding="utf-8")
                decl.write_text(decl_text, encoding="utf-8")
                go()                                    # state A restored: an index the stopped build was to replace
                decl.write_text(decl_text + "* state G\n", encoding="utf-8")
                g_had = (out / "MANIFEST.json").is_file()
                key_g = cache_key(builder.identity(root))

                def gams_stopped():                     # a status run stopped by SIGTERM during its GAMS build
                    (fake_build.parent / "pids.json").unlink(missing_ok=True)
                    gproc = subprocess.Popen([sys.executable, str(gwrap), "--magpie-root", str(root), "--index", str(out),
                                              "--cache", str(cache), "--expect", "none", "--notes-store", ns2,
                                              "--r-index", str(r_iso["r_out"]), "--r-repo", str(r_iso["r_repo"]),
                                              "--magpie4-index", str(M4_INDEX), "--magpie4-clone", str(M4_CLONE)],
                                             env={"PATH": os.pathsep.join([git_dir, "/usr/bin", "/bin"]),
                                                  "HOME": str(td / "test-home")},
                                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    stop = time.time() + 30
                    while not (fake_build.parent / "pids.json").exists() and time.time() < stop and gproc.poll() is None:
                        time.sleep(0.1)
                    gsp = read_pids(fake_build.parent / "pids.json")
                    escaped.append(gsp.get("escaped"))
                    gproc.send_signal(signal.SIGTERM)
                    g_rc = gproc.wait(timeout=30)
                    return gsp, g_rc
                gsp, g_rc = gams_stopped()
                g_gone = not out.exists()
                g_free = active_record(out, key_g) is None and record_path(out).is_file()
                gsp2, g_rc2 = gams_stopped()            # the next run started the build once more
                g_rec = active_record(out, key_g)
                expect("SIGTERM during a GAMS build: exit 143, its group killed, no marker or lock left, and its own record "
                       "(interrupted, with the signal) for that tree; that record lets the next run build once more, and "
                       "holds after a second stop in a row",
                       g_rc == g_rc2 == 128 + signal.SIGTERM and ended_within(gsp.get("build")) and ended_within(gsp.get("child"))
                       and not marker_path(out).exists() and not (out.parent / ".gams.lock").exists()
                       and g_free and bool(gsp2) and ended_within(gsp2.get("build"))
                       and g_rec is not None and "stopped by signal 15" in g_rec["reason"])
                g_text, _, _ = rep(root, out, cache, build_args=("--expect", "none"), notes_store=ns2)
                expect("SIGTERM during a GAMS build that was to replace a stale index: the old index is removed as well, "
                       "and the next run's line says there is no gams index, as on disk",
                       g_had and g_gone and "FAILED, there is no gams index (interrupted twice in a row: " in L(g_text, "gams")
                       and not out.exists())
                decl.write_text(decl_text, encoding="utf-8")
                go()                                    # state A restored again
                decl.write_text(decl_text + "* state K\n", encoding="utf-8")
                gk_had = (out / "MANIFEST.json").is_file()

                def gams_killed():                      # a status run killed outright during its GAMS build
                    (fake_build.parent / "pids.json").unlink(missing_ok=True)
                    kproc = subprocess.Popen([sys.executable, str(gwrap), "--magpie-root", str(root), "--index", str(out),
                                              "--cache", str(cache), "--expect", "none", "--notes-store", ns2,
                                              "--r-index", str(r_iso["r_out"]), "--r-repo", str(r_iso["r_repo"]),
                                              "--magpie4-index", str(M4_INDEX), "--magpie4-clone", str(M4_CLONE)],
                                             env={"PATH": os.pathsep.join([git_dir, "/usr/bin", "/bin"]),
                                                  "HOME": str(td / "test-home")},
                                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    stop = time.time() + 30
                    while not (fake_build.parent / "pids.json").exists() and time.time() < stop and kproc.poll() is None:
                        time.sleep(0.1)
                    gk = read_pids(fake_build.parent / "pids.json")
                    escaped.append(gk.get("escaped"))

                    def gams_group_recorded():
                        try:
                            groups = json.loads(marker_path(out).read_text(encoding="utf-8")).get("groups") or []
                        except (OSError, ValueError):
                            return False
                        return any(".gams-building-" in str(x.get("token")) for x in groups)
                    stop = time.time() + 10
                    while not gams_group_recorded() and time.time() < stop:
                        time.sleep(0.05)
                    kproc.kill()
                    kproc.wait()
                    return gk
                gk = gams_killed()
                gk_left = out.is_dir()
                gk2 = gams_killed()                     # the next run kills the orphans and builds once more
                gk1 = go()
                gk_text, gk_rc, _ = rep(root, out, cache, build_args=("--expect", "none"), notes_store=ns2)
                gk_reaped = all(ended_within(x.get(y)) for x in (gk, gk2) for y in ("build", "child"))
                for pid in (gk.get("build"), gk.get("child"), gk2.get("build"), gk2.get("child")):
                    with contextlib.suppress(OSError):
                        if pid is not None and pid_alive(pid):
                            os.kill(pid, signal.SIGKILL)
                expect("a session killed with SIGKILL during a GAMS build that was to replace a stale index: the next run "
                       "kills the orphaned group and builds once more; when that session is killed too, the run after it "
                       "honours the record (FAILED, interrupted twice in a row) and removes that index; the line says there is no gams index, as on disk",
                       gk_had and gk_left and bool(gk2) and gk1[0] == "failed"
                       and gk1[1].startswith("interrupted twice in a row: a previous session's build was killed at about ")
                       and gk_reaped and not out.exists() and gk_rc == 3
                       and "FAILED, there is no gams index (interrupted twice in a row: " in L(gk_text, "gams"))
            finally:
                globals()["GAMS_BUILD"] = saved_build
                os.environ.pop(GAMS_BUDGET_ENV, None)
            g6 = go(retry=True)
            g6_ok = g6[0] == "built" and not record_path(out).exists()
            decl.write_text(decl_text + "* state F\n", encoding="utf-8")
            write_record(out, "timed out after 120 s", "another-tree")
            expect("GAMS prong, --retry deletes the record and builds; a build that fails quickly afterwards removes a "
                   "record (of another tree here) and leaves none (no hold)",
                   g6_ok and ensure_index(root, out, cache, build_args=("--expect", "full"))[0] == "failed"
                   and not record_path(out).exists() and go()[0] == "built")
            decl.write_text(decl_text, encoding="utf-8")

            # ---- R: timeout, then --retry, then another outcome, then a plain run ----
            mode("sleep")
            touch_input()
            s1 = rgo(extra={R_BUDGET_ENV: "2"})
            mode("nopkg")
            s2 = rgo(retry=True)
            s3_text, s3_rc, _ = rrep()
            expect("R sequence: a timeout (record), then --retry with an R package missing: ABSENT and the record gone; "
                   "the next plain run says ABSENT (exit 0), not the old timeout",
                   s1["state"] == "failed" and s1.get("timeout") and s2["state"] == "absent"
                   and not record_path(rr).exists() and L(s3_text, "r").startswith("r        ABSENT: R packages") and s3_rc == 0)
            mode("sleep")
            s4 = rgo(extra={R_BUDGET_ENV: "2"})
            mode("fail")
            s5 = rgo(retry=True)
            n0 = ncalls()
            s6 = rgo()
            expect("R sequence: a timeout, then --retry with a quick failure: FAILED with that failure and no record; the "
                   "next plain run builds again (the quick failure again, not a timeout)",
                   s4.get("timeout") and s5["state"] == "failed" and s5["detail"].startswith("build_index.R: exit 1")
                   and not record_path(rr).exists() and s6["state"] == "failed"
                   and s6["detail"].startswith("build_index.R: exit 1") and ncalls() > n0)
            mode("sleep")
            rgo(extra={R_BUDGET_ENV: "2"})
            mode("ok")
            held_r = rgo()
            ab_text, ab_rc, _ = rrep(path=nobin)
            expect("R sequence: a recorded timeout and then a prerequisite that goes missing (no R): ABSENT with what to "
                   "do (exit 0), not the old timeout",
                   L(ab_text, "r").startswith("r        ABSENT: no R: Rscript is not on PATH") and ab_rc == 0)
            ab_rec_gone = not record_path(rr).exists()
            n0 = ncalls()
            back = rgo()
            expect("R sequence without --retry: a timeout, then no R (ABSENT removes the record), then R again: built, "
                   "not the old timeout", held_r.get("recorded") and ab_rec_gone and back["state"] == "built"
                   and ncalls() > n0 and not record_path(rr).exists())
            touch_input()                                # stale again, so that the next build runs
            mode("sleep")
            rgo(extra={R_BUDGET_ENV: "2"})
            mode("ok")
            rlock.write_text(json.dumps({"pid": os.getpid(), "host": HOST, "since": time.time()}), encoding="utf-8")
            saved_wait = LOCK_WAIT
            globals()["LOCK_WAIT"] = 0.3
            try:
                busy_retry = rgo(retry=True)
            finally:
                globals()["LOCK_WAIT"] = saved_wait
                rlock.unlink()
            expect("--retry deletes the record before it runs, whatever comes next (here BUSY)",
                   busy_retry["state"] == "busy" and not record_path(rr).exists())
            mode("sleep")
            rgo(extra={R_BUDGET_ENV: "2"})
            mode("ok")
            held_r = rgo()
            touch_input()
            expect("R sequence: a record holds only the identity it names: other input data is built as usual, and the "
                   "record goes", held_r.get("recorded") and rgo()["state"] == "built" and not record_path(rr).exists())
            write_record(rr, "timed out after 60 s", "another-state")
            mode("fail")
            touch_input()
            ff = rgo()
            mode("ok")
            expect("a quick failure removes a record (of another state here): it holds nothing back",
                   ff["state"] == "failed" and ff["detail"].startswith("build_index.R: exit 1") and not record_path(rr).exists())
            marker_path(rr).write_text(json.dumps({"pid": dead_pid, "host": HOST, "phase": "preflight", "identity": rkey(),
                                                   "groups": []}), encoding="utf-8")
            pre_cut = rgo()
            expect("a killed session's marker from the preflight phase: removed, no record (only a build that passed the "
                   "preflight can hold the prong back), and the index is built",
                   pre_cut["state"] == "built" and not marker_path(rr).exists() and not record_path(rr).exists())

            # ---- the preflight: its own cap; a hang is ABSENT, not a failure ----
            mode("pfhang")
            # Under load the fake Rscript (a Python process) can take longer than the 1 s cap to start, and is then
            # killed before it writes pids.json, so the group kill cannot be checked. The case then runs once more with
            # a 3 s cap; what it asserts is the same, at that cap.
            for pf_cap in (1, 3):
                (fakebin / "pids.json").unlink(missing_ok=True)
                touch_input()
                n0 = ncalls()
                t_pf = time.monotonic()
                pf_text, pf_rc, _ = rrep(extra={PREFLIGHT_ENV: str(pf_cap)})
                t_pf = time.monotonic() - t_pf
                pf_pids = read_pids(fakebin / "pids.json")
                if pf_pids:
                    break
                print(f"note the fake R had not started within the {pf_cap} s cap (a loaded machine)"
                      + ("; the case runs again with a 3 s cap" if pf_cap == 1 else ""))
            expect(f"R prong, R does not answer the preflight within its cap ({pf_cap} s here): ABSENT 'R did not respond "
                   f"within {pf_cap} s; the build did not start' with what to do, its group killed, no build started, no "
                   "record, exit 0",
                   L(pf_text, "r").startswith(f"r        ABSENT: R did not respond within {pf_cap} s; the build did not "
                                              "start; to build it: check that Rscript --vanilla")
                   and pf_rc == 0 and t_pf < pf_cap + 4 and bool(pf_pids) and ended_within(pf_pids.get("rscript"))
                   and ended_within(pf_pids.get("child"))
                   and not record_path(rr).exists() and not rr.exists()
                   and "build_index.R" not in [Path(json.loads(ln)["args"][1]).name
                                               for ln in calls.read_text(encoding="utf-8").splitlines()[n0:]],
                   timing=(t_pf, pf_cap + 4))
            touch_input()
            pf_b = rgo(extra={R_BUDGET_ENV: "1.5"})
            expect("R prong, an R budget smaller than the preflight cap (1.5 s) and plenty of deadline: a preflight that "
                   "hangs is still ABSENT, 'within 1.5 s', with no record (the deadline did not cut it)",
                   pf_b["state"] == "absent" and pf_b["detail"] == "R did not respond within 1.5 s; the build did not start"
                   and not record_path(rr).exists())
            mode("nopkg_build")
            nb_text2, nb_rc2, _ = rrep()
            expect("R prong, a build that stops with R's \"there is no package called 'X'\": ABSENT naming X with the "
                   "install command, no record, exit 0",
                   L(nb_text2, "r").startswith("r        ABSENT: an R package the index scripts use is not installed for "
                                               "Rscript --vanilla outside renv: data.table")
                   and 'install.packages(c("data.table")' in L(nb_text2, "r") and nb_rc2 == 0
                   and not record_path(rr).exists())
            mode("ok")
            rgo()
            expect("the preflight finds the packages the index scripts use: library, require, requireNamespace, "
                   "pkg::f and pkg:::f; not a variable (character.only), nor a name inside a string or a comment",
                   r_code_packages('x <- data.table::fread("a"); y <- digest:::h(1)') == {"data.table", "digest"}
                   and r_code_packages('library(p, character.only = TRUE); requireNamespace(pkg)') == set()
                   and r_code_packages('cat("# n"); require("abc.def"); library(zz)') == {"abc.def", "zz"}
                   and r_code_packages('if (requireNamespace("crayon", quietly = TRUE)) 1') == {"crayon"}
                   and r_code_packages('m <- "base::parse"; k <- c("::", ":::")  # jsonlite::x') == set()
                   and r_script_packages(REPO) == ["jsonlite"])

            # ---- a session killed outright (SIGKILL) during a build ----
            mode("ok")
            rgo()                                        # an index in place, which the killed build was to replace
            mode("sleep")
            (fakebin / "pids.json").unlink(missing_ok=True)
            touch_input()
            kill_had = (rr / "MANIFEST.json").is_file()
            kill_tmp = td / "kill-tmp"
            kill_tmp.mkdir()
            proc = subprocess.Popen([sys.executable, str(HERE), "--magpie-root", str(root), "--index", str(out), "--cache",
                                     str(cache), "--expect", "none", "--notes-store", ns2, "--r-index", str(rr),
                                     "--r-repo", str(ra), "--magpie4-index", str(M4_INDEX), "--magpie4-clone", str(M4_CLONE)],
                                    env={"PATH": os.pathsep.join([str(fakebin), git_dir, "/usr/bin", "/bin"]),
                                         "TMPDIR": str(kill_tmp), "HOME": str(td / "test-home")},
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            stop = time.time() + 60
            while not (fakebin / "pids.json").exists() and time.time() < stop and proc.poll() is None:
                time.sleep(0.1)
            kpids = read_pids(fakebin / "pids.json")

            def build_group_recorded():                  # the marker names the build step's group (add_group has run)
                try:
                    groups = json.loads(marker_path(rr).read_text(encoding="utf-8")).get("groups") or []
                except (OSError, ValueError):
                    return False
                return any(".r-building-" in str(g.get("token")) for g in groups)
            stop = time.time() + 10
            while kpids and not build_group_recorded() and time.time() < stop:
                time.sleep(0.05)
            proc.kill()
            proc.wait()
            left_marker = json.loads(marker_path(rr).read_text(encoding="utf-8")) if marker_path(rr).exists() else {}
            orphan_alive = bool(kpids) and pid_alive(kpids.get("rscript"))
            mode("ok")
            n0 = ncalls()
            record_cut(rr, reap_marker(rr))              # the first interruption, a record that holds nothing
            k0 = rgo(build=False)
            marker_path(rr).write_text(json.dumps({**left_marker, "groups": []}), encoding="utf-8")    # the retry, killed too
            k1 = rgo()
            expect("a session killed with SIGKILL during an R build leaves its marker (process, host, start, prong, "
                   "phase build, the process groups it started); the next run kills the orphaned group (a grandchild "
                   "included), removes the marker and writes the record 'interrupted', which holds nothing yet; after a "
                   "second kill in a row it reports FAILED with the retry command, starting no build",
                   orphan_alive and left_marker.get("phase") == "build" and left_marker.get("prong") == "r"
                   and left_marker.get("host") == HOST and left_marker.get("groups")
                   and "the next run without --no-build builds it once more" in k0["detail"] and k1["state"] == "failed"
                   and k1["detail"].startswith("interrupted twice in a row: a previous session's build was killed at about ")
                   and RETRY_CMD in k1["detail"] and ended_within(kpids.get("rscript")) and ended_within(kpids.get("child"))
                   and not marker_path(rr).exists() and ncalls() == n0)
            k1_gone = not rr.exists()
            k2_text, k2_rc, _ = rrep()
            expect("after a killed R build that was to replace a stale index: the run that honours the record removes "
                   "that index, and the line says there is no r index, as on disk",
                   kill_had and k1_gone and "FAILED, there is no r index (interrupted twice in a row: " in L(k2_text, "r")
                   and not rr.exists())
            n_k2 = ncalls()
            k3 = rgo(retry=True)
            expect("after the second interrupted build: the next plain run reports the same record (exit 3, no build); --retry "
                   "builds", "interrupted twice in a row: a previous session's build was killed" in L(k2_text, "r") and k2_rc == 3
                   and n_k2 == n0 and k3["state"] == "built" and not record_path(rr).exists())
            sleeper = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)", "unrelated-sleeper"],
                                       start_new_session=True)
            try:
                kept = kill_orphans([{"pgid": sleeper.pid, "token": "r-index-preflight-not-this-one"},
                                     {"pgid": sleeper.pid, "token": ""}, {"pgid": 1, "token": "x"}, "junk"])
                alive_after = sleeper.poll() is None
                marker_path(rr).write_text(json.dumps({"pid": os.getpid(), "host": HOST, "phase": "build",
                                                       "identity": "x", "groups": [{"pgid": sleeper.pid,
                                                                                   "token": "unrelated-sleeper"}]}),
                                           encoding="utf-8")
                live_owner = reap_marker(rr) is None and marker_path(rr).exists() and sleeper.poll() is None
                marker_path(rr).unlink()
                killed = kill_orphans([{"pgid": sleeper.pid, "token": "unrelated-sleeper"}])
                expect("orphans are killed conservatively: a group whose leader's command line lacks the recorded token "
                       "is left alone, so is a marker whose owner is alive; a group whose leader matches is killed",
                       kept == [] and alive_after and live_owner and killed == [sleeper.pid]
                       and sleeper.wait(timeout=5) == -signal.SIGKILL)
            finally:
                with contextlib.suppress(OSError):
                    sleeper.kill()
                sleeper.wait()

            # ---- locks: age beats a recycled process id; how long a lock has been held; a link at the lock path ----
            saved_wait = LOCK_WAIT
            globals()["LOCK_WAIT"] = 1
            live_holder = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
            try:
                touch_input()
                rlock.write_text(json.dumps({"pid": live_holder.pid, "host": HOST, "since": time.time()}), encoding="utf-8")
                os.utime(rlock, (time.time() - 180,) * 2)
                busy3 = rgo()
                os.utime(rlock, (time.time() - LOCK_STALE - 60,) * 2)
                taken = rgo()
                expect("a same-host lock whose process id is alive (a recycled id): BUSY while it is younger than 10 "
                       "minutes, with how long it has been held; older than that it is stale and taken over",
                       busy3["state"] == "busy" and "has held the lock for 3 min" in busy3["detail"]
                       and "taken over after 10 min" in busy3["detail"] and taken["state"] == "built"
                       and not rlock.exists())
                os.symlink(td / "no-such-target", rlock)
                t_sym = time.monotonic()
                sym_lock = Lock(rlock)
                got = sym_lock.acquire()
                t_sym = time.monotonic() - t_sym
                rlock.unlink()
                expect("a link at the lock path (a dangling one) is somebody else's lock: the wait ends after LOCK_WAIT "
                       "(no endless loop) and the link is left", not got and t_sym < LOCK_WAIT + 2, timing=(t_sym, LOCK_WAIT + 2))
                dead_target = td / "dead-owner.json"
                dead_target.write_text(json.dumps({"pid": dead_pid, "host": HOST, "since": 0}), encoding="utf-8")
                os.symlink(dead_target, rlock)
                moves, real_rename = [], os.rename
                os.rename = lambda a, b: (moves.append(a), real_rename(a, b))[1]
                try:
                    linked = Lock(rlock, wait=0).acquire()
                finally:
                    os.rename = real_rename
                expect("a link at the lock path to a file naming an ended process is not followed: the lock is not taken "
                       "over, the link is never moved, it stays", not linked and rlock.is_symlink() and moves == [])
                rlock.unlink()

                class Spin(Lock):                        # a take-over that always reports success, a create that fails
                    def _create(self):
                        return False

                    def _take_over_if_stale(self):
                        return True
                t_spin = time.monotonic()
                spun = Spin(td / "spin.lock", wait=0.3).acquire()
                expect("the wait for a lock ends at its time whatever the take-over reports (no endless loop)",
                       not spun and time.monotonic() - t_spin < 2)
                race = td / "race.lock"
                race.write_text(json.dumps({"pid": dead_pid, "host": HOST, "since": 0}), encoding="utf-8")
                real_rename = os.rename

                def racing_rename(a, b):                 # another session takes the lock between our look and our move
                    os.rename = real_rename
                    Path(a).unlink()
                    Path(a).write_text("another session's new lock", encoding="utf-8")
                    real_rename(a, b)
                os.rename = racing_rename
                try:
                    raced = Lock(race, wait=0).acquire()
                finally:
                    os.rename = real_rename
                expect("a stale lock that another session replaces while it is taken over is put back: this session does "
                       "not get the lock", not raced and race.read_text(encoding="utf-8") == "another session's new lock")
                race.unlink()
                race.write_text(json.dumps({"pid": dead_pid, "host": HOST, "since": 0}), encoding="utf-8")
                os.utime(race, (time.time() - 5,) * 2)

                def racing_same_number(a, b):            # the same race where the new file gets the old file's number
                    os.rename = real_rename              # (Linux reuses a freed number at once; here the file is rewritten)
                    Path(a).write_text("another session's new lock", encoding="utf-8")
                    real_rename(a, b)
                os.rename = racing_same_number
                try:
                    raced = Lock(race, wait=0).acquire()
                finally:
                    os.rename = real_rename
                expect("the same when the new lock has the old one's file number: put back, not taken",
                       not raced and race.read_text(encoding="utf-8") == "another session's new lock")
                # Windows: a lock's process is never probed; locks are judged by age; the R index is not built
                globals()["WINDOWS"] = True
                real_kill = os.kill
                probed = []

                def no_probe(pid, sig):
                    probed.append(pid)
                    real_kill(pid, sig)
                os.kill = no_probe
                try:
                    wlock = td / "win.lock"
                    wlock.write_text(json.dumps({"pid": dead_pid, "host": HOST, "since": time.time()}), encoding="utf-8")
                    win_fresh = Lock(wlock, wait=0).acquire()
                    os.utime(wlock, (time.time() - LOCK_STALE - 60,) * 2)
                    win_old = Lock(wlock, wait=0).acquire()
                    touch_input()
                    win_r = rgo()
                finally:
                    os.kill = real_kill
                    globals()["WINDOWS"] = False
                expect("on Windows (planted): no process id is probed (os.kill is never called on it), a lock is taken "
                       "over only when it is old, and the R index is ABSENT (not supported there)",
                       probed == [] and not win_fresh and win_old and win_r["state"] == "absent"
                       and win_r["detail"] == WINDOWS_ABSENT[0])
                rgo()
            finally:
                globals()["LOCK_WAIT"] = saved_wait
                live_holder.kill()
                live_holder.wait()
                rlock.unlink(missing_ok=True)

            # ---- the swap: the served index is never deleted first; signals wait during the two-rename fallback ----
            sw_new, sw_dst = td / "sw-new", td / "sw-dst"
            removed = []
            real_rmtree = shutil.rmtree

            def spy_rmtree(p, *a, **k):
                removed.append((Path(p), sw_dst.is_dir() and any(sw_dst.iterdir())))
                return real_rmtree(p, *a, **k)
            saved_exchange = globals()["_exchange"]
            for forced in (False, True):
                for d, n in ((sw_new, "new"), (sw_dst, "old")):
                    d.mkdir()
                    (d / n).write_text(n, encoding="utf-8")
                removed.clear()
                shutil.rmtree = spy_rmtree
                if forced:
                    globals()["_exchange"] = lambda a, b: False
                try:
                    swap_in(sw_new, sw_dst)
                finally:
                    shutil.rmtree = real_rmtree
                    globals()["_exchange"] = saved_exchange
                expect(f"swap_in ({'the two-rename fallback' if forced else 'the one-call swap'}): the served index is "
                       "never removed, and whenever something is removed a served index is in place; the new one ends "
                       "up served", all(p != sw_dst and served for p, served in removed)
                       and sorted(x.name for x in sw_dst.iterdir()) == ["new"] and not sw_new.exists())
                real_rmtree(sw_dst)
            order = []
            for d, n in ((sw_new, "new"), (sw_dst, "old")):
                d.mkdir()
                (d / n).write_text(n, encoding="utf-8")
            real_replace = os.replace
            calls_r = []

            def replace_and_signal(a, b):
                calls_r.append(a)
                real_replace(a, b)
                order.append("rename")
                if len(calls_r) == 1:
                    os.kill(os.getpid(), signal.SIGTERM)
            old_term = signal.signal(signal.SIGTERM, lambda *_: order.append("signal"))
            globals()["_exchange"] = lambda a, b: False
            os.replace = replace_and_signal
            try:
                swap_in(sw_new, sw_dst)
            finally:
                os.replace = real_replace
                globals()["_exchange"] = saved_exchange
                signal.signal(signal.SIGTERM, old_term)
            expect("the two-rename fallback holds SIGTERM off between the renames: it is delivered after both",
                   order == ["rename", "rename", "signal"] and sorted(x.name for x in sw_dst.iterdir()) == ["new"])
            real_rmtree(sw_dst)
            expect("a change of the pinned set alone (the clones as before) makes an R index stale",
                   clone_change({"pinned": ["a"], "clones": {"a": "absent"}}, {"pinned": ["a", "b"], "clones": {"a": "absent"}})
                   == "the pinned packages changed since this index was built"
                   and clone_change({"pinned": ["a"], "clones": {"a": "absent"}}, {"pinned": ["a"], "clones": {"a": "absent"}})
                   is None)

            # ---- the run's deadline ----
            expect("the deadline and the budgets from the environment: a positive finite number of seconds, at most the "
                   "cap; anything else is the default",
                   env_seconds({"X": "30"}, "X", 90, DEADLINE_MAX) == 30 and env_seconds({"X": "inf"}, "X", 90, DEADLINE_MAX) == 90
                   and env_seconds({"X": "nan"}, "X", 90, DEADLINE_MAX) == 90
                   and env_seconds({"X": "-1"}, "X", 90, DEADLINE_MAX) == 90
                   and env_seconds({"X": "abc"}, "X", 90, DEADLINE_MAX) == 90
                   and env_seconds({"X": "9999"}, "X", 90, DEADLINE_MAX) == DEADLINE_MAX
                   and env_seconds({}, "X", 90, DEADLINE_MAX) == 90 and run_deadline({DEADLINE_ENV: "7"}).total == 7
                   and run_deadline({}).total == DEADLINE and r_budget({R_BUDGET_ENV: "600"}) == R_BUDGET)
            doc_cap = re.search(rf"{DEADLINE_ENV} \(at most (\d+)\)", __doc__)
            expect("the deadline's cap is below LOCK_STALE (no live build is taken for a stale one), the docstring states "
                   "that cap, and a larger MAGPIE_AGENT_DEADLINE is cut to it",
                   DEADLINE_MAX < LOCK_STALE and doc_cap is not None and float(doc_cap.group(1)) == DEADLINE_MAX
                   and run_deadline({DEADLINE_ENV: "9999"}).total == DEADLINE_MAX)
            saved_reserve, saved_min = RESERVE, MIN_START
            globals()["RESERVE"], globals()["MIN_START"] = 0.5, 0.5
            globals()["GAMS_BUILD"] = fake_build
            try:
                mode("sleep")
                touch_input()
                decl.write_text(decl_text + "* state D\n", encoding="utf-8")
                t_dl = time.monotonic()
                dl_text, dl_rc, dl_info = rep(root, out, cache, build_args=("--expect", "none"), notes_store=ns2, r_out=rr,
                                              r_repo=ra, r_env={"PATH": str(fakebin)}, deadline=Deadline(4))
                t_dl = time.monotonic() - t_dl
                escaped.append(read_pids(fake_build.parent / "pids.json").get("escaped"))
                expect("the deadline at scale (4 s here, standing in for 90 s): a GAMS build that hangs is cut off by the "
                       "deadline (FAILED, a record), the R build then gets too little time (NOT BUILT, no record), every "
                       "line is printed, and the run ends within the deadline",
                       t_dl < 4.5 and dl_rc == 3
                       and L(dl_text, "gams").startswith("gams     FAILED, there is no gams index (cut off after ")
                       and "deadline (MAGPIE_AGENT_DEADLINE sets it" in L(dl_text, "gams")
                       and active_record(out, cache_key(builder.identity(root))) is not None
                       and L(dl_text, "r").startswith("r        NOT BUILT (the run's 4 s deadline left ")
                       and not record_path(rr).exists()
                       and [ln.split()[0] for ln in dl_text.splitlines()[:8]]
                       == ["context", "agent", "gams", "r", "magpie4", "input", "clones", "notes"]
                       and dl_text.splitlines()[-1].startswith("exit 3: the gams index build FAILED"), timing=(t_dl, 4.5))
                globals()["GAMS_BUILD"] = saved_build
                decl.write_text(decl_text, encoding="utf-8")
                go()
                t_dl = time.monotonic()
                dl_text, dl_rc, _ = rep(root, out, cache, build_args=("--expect", "none"), notes_store=ns2, r_out=rr,
                                        r_repo=ra, r_env={"PATH": str(fakebin)}, deadline=Deadline(3))
                t_dl = time.monotonic() - t_dl
                expect("the deadline at scale: the GAMS index is fresh and an R build that hangs is cut off by the "
                       "deadline (FAILED, a record that says so), within the deadline",
                       t_dl < 3.5 and dl_rc == 3 and L(dl_text, "gams") == "gams     fresh"
                       and L(dl_text, "r").startswith("r        FAILED, there is no r index (cut off after ")
                       and active_record(rr, rkey()) is not None, timing=(t_dl, 3.5))
                touch_input()
                rlock.write_text(json.dumps({"pid": os.getpid(), "host": HOST, "since": time.time()}), encoding="utf-8")
                t_lw = time.monotonic()
                lw = rgo(deadline=Deadline(1.2))
                t_lw = time.monotonic() - t_lw
                rlock.unlink()
                expect("the wait for another session's lock never runs past the deadline (here 1.2 s, against a 5 s "
                       "LOCK_WAIT): BUSY sooner", saved_wait == LOCK_WAIT == 5 and lw["state"] == "busy" and t_lw < 2, timing=(t_lw, 2))
                decl.write_text(decl_text + "* state H\n", encoding="utf-8")
                key_h = cache_key(builder.identity(root))
                gd = go(deadline=Deadline(0.6))
                saved_start = PROCESS_START
                globals()["PROCESS_START"] = time.monotonic() - 1000
                try:
                    with contextlib.redirect_stdout(io.StringIO()):
                        late_rc = main(["--magpie-root", str(root), "--index", str(out), "--cache", str(cache),
                                        "--expect", "none", "--notes-store", ns2, "--r-index", str(r_iso["r_out"]),
                                        "--r-repo", str(r_iso["r_repo"]), "--magpie4-index", str(M4_INDEX), "--magpie4-clone", str(M4_CLONE)])
                finally:
                    globals()["PROCESS_START"] = saved_start
                expect("the GAMS build is not started when the deadline leaves too little (NOT BUILT, no record); the "
                       "command measures the deadline from the start of the process (one that started long ago builds "
                       "nothing and exits 1)",
                       gd[0] == "deferred" and active_record(out, key_h) is None and late_rc == 1
                       and builder.check_index(out, root)[0] != "fresh")
                decl.write_text(decl_text, encoding="utf-8")
                mode("pfhang")
                touch_input()
                pf_d = rgo(deadline=Deadline(2.5))
                expect("the deadline at scale: a preflight cut short by the deadline (not by its own cap) is NOT BUILT, "
                       "no record", pf_d["state"] == "deferred" and "while R was starting" in pf_d["detail"]
                       and active_record(rr, rkey()) is None)
                mode("ok")
                saved_inputs = globals()["r_inputs"]
                globals()["r_inputs"] = lambda _root: time.sleep(30)
                try:
                    t_dl = time.monotonic()
                    al_text, al_rc, _ = rep(root, out, cache, build_args=("--expect", "none"), notes_store=ns2, r_out=rr,
                                            r_repo=ra, r_env={"PATH": str(fakebin)}, deadline=Deadline(1))
                    t_dl = time.monotonic() - t_dl
                finally:
                    globals()["r_inputs"] = saved_inputs
                expect("the backstop alarm: a check that hangs inside Python (planted) is cut ALARM_GRACE after the "
                       "deadline; that prong is NOT BUILT and every line is printed, exit 1",
                       t_dl < 1 + ALARM_GRACE + 1.5 and al_rc == 1
                       and L(al_text, "r").startswith("r        NOT BUILT (the run's 1 s deadline ran out while the r index "
                                                      "was being checked")
                       and len(al_text.splitlines()) >= 9, timing=(t_dl, 1 + ALARM_GRACE + 1.5))
                saved_identity, saved_r_identity = builder.identity, globals()["r_identity"]
                hashes, r_checks = [], []

                def slow_identity(*a, **k):              # a hash that hangs (a slow file system, planted)
                    hashes.append(time.monotonic())
                    time.sleep(4)
                    return saved_identity(*a, **k)

                def counted_r_identity(*a, **k):
                    r_checks.append(time.monotonic())
                    return saved_r_identity(*a, **k)
                builder.identity, globals()["r_identity"] = slow_identity, counted_r_identity
                try:
                    t_dl = time.monotonic()
                    sh_text, sh_rc, _ = rep(root, out, cache, build_args=("--expect", "none"), notes_store=ns2, r_out=rr,
                                            r_repo=ra, r_env={"PATH": str(fakebin)}, deadline=Deadline(1))
                    t_dl = time.monotonic() - t_dl
                finally:
                    builder.identity, globals()["r_identity"] = saved_identity, saved_r_identity
                expect("the backstop alarm cuts a hash that hangs (planted, 4 s against a 1 s deadline); after it the tree "
                       "is not hashed again (the context token is unknown, with the reason) and no R check starts (NOT "
                       "BUILT); every line is printed, exit 1, within the deadline, ALARM_GRACE and a second",
                       t_dl < 1 + ALARM_GRACE + 1 and len(hashes) == 1 and not r_checks and sh_rc == 1
                       and L(sh_text, "context").startswith("context  unknown (the run's 1 s deadline ran out before the "
                                                            "tree was hashed")
                       and L(sh_text, "gams").startswith("gams     NOT BUILT (the run's 1 s deadline ran out while the "
                                                         "gams index was being checked")
                       and L(sh_text, "r").startswith("r        NOT BUILT (the run's 1 s deadline left 0 s")
                       and [ln.split()[0] for ln in sh_text.splitlines()[:8]]
                       == ["context", "agent", "gams", "r", "magpie4", "input", "clones", "notes"], timing=(t_dl, 1 + ALARM_GRACE + 1))
                wrapper = td / "status_scaled.py"
                wrapper.write_text(f"import sys; sys.path.insert(0, {str(HERE.parent)!r}); import status\n"
                                   f"from pathlib import Path\n"
                                   f"status.GAMS_BUILD = Path({str(fake_build)!r}); status.RESERVE = 0.5; status.MIN_START = 0.5\n"
                                   f"sys.exit(status.main())\n", encoding="utf-8")
                mode("sleep")
                touch_input()
                decl.write_text(decl_text + "* state E\n", encoding="utf-8")
                key_e = cache_key(builder.identity(root))
                t_dl = time.monotonic()
                wp = subprocess.run([sys.executable, str(wrapper), "--magpie-root", str(root), "--index", str(out),
                                     "--cache", str(cache), "--expect", "none", "--notes-store", ns2, "--r-index", str(rr),
                                     "--r-repo", str(ra), "--magpie4-index", str(M4_INDEX), "--magpie4-clone", str(M4_CLONE)], capture_output=True, text=True, timeout=60,
                                    env={"PATH": os.pathsep.join([str(fakebin), git_dir, "/usr/bin", "/bin"]),
                                         "TMPDIR": str(kill_tmp), "HOME": str(td / "test-home"), DEADLINE_ENV: "5"})
                t_dl = time.monotonic() - t_dl
                escaped.append(read_pids(fake_build.parent / "pids.json").get("escaped"))
                expect("the whole command at scale (MAGPIE_AGENT_DEADLINE=5, a hanging GAMS build whose escaped process "
                       "holds the output, a hanging R): it ends within the deadline, prints every line and writes the "
                       "GAMS record", t_dl < 5 + 1.5 and wp.returncode == 3
                       and [ln.split()[0] for ln in wp.stdout.splitlines()[:8]]
                       == ["context", "agent", "gams", "r", "magpie4", "input", "clones", "notes"]
                       and active_record(out, key_e) is not None and "cut off after" in L(wp.stdout, "gams"), timing=(t_dl, 5 + 1.5))
            finally:
                globals()["RESERVE"], globals()["MIN_START"] = saved_reserve, saved_min
                globals()["GAMS_BUILD"] = saved_build
                decl.write_text(decl_text, encoding="utf-8")
                mode("ok")
                for pid in escaped:
                    with contextlib.suppress(OSError):
                        if pid is not None:
                            os.kill(pid, signal.SIGKILL)
            go(retry=True)
            rgo(retry=True)

            # ---- a check that raises: the index is left on disk and not vouched for ----
            saved_inputs = globals()["r_inputs"]
            globals()["r_inputs"] = lambda _root: 1 / 0
            try:
                nb_text, nb_rc, _ = rrep(build=False)
                b_text, b_rc, _ = rrep()
            finally:
                globals()["r_inputs"] = saved_inputs
            expect("R prong, a check that raises (planted): FAILED, could not be checked, with the error; exit 3; the "
                   "index left on disk, with and without --no-build",
                   L(nb_text, "r").startswith("r        FAILED, the r index could not be checked (ZeroDivisionError")
                   and nb_rc == 3 and L(b_text, "r").startswith("r        FAILED, the r index could not be checked")
                   and b_rc == 3 and rr.is_dir() and "the r index check FAILED" in nb_text)

            saved_ensure, saved_input = globals()["ensure_index"], globals()["input_line"]
            globals()["ensure_index"] = lambda *a, **k: [][1]
            globals()["input_line"] = lambda _root, **_k: {}["x"]
            try:
                c_text, c_rc, _ = rrep(build=False)
            finally:
                globals()["ensure_index"], globals()["input_line"] = saved_ensure, saved_input
            expect("an error of any type in the GAMS prong or the input line does not take the command down: FAILED "
                   "(the GAMS prong, with the error's type), not checked (the input line), all lines printed, exit 3",
                   c_rc == 3 and L(c_text, "gams").startswith("gams     FAILED, the gams index could not be checked or built (IndexError")
                   and L(c_text, "input").startswith("input    not checked: KeyError")
                   and [ln.split()[0] for ln in c_text.splitlines()[:8]]
                   == ["context", "agent", "gams", "r", "magpie4", "input", "clones", "notes"])
            lock_f = root / "input" / "renv.lock"
            saved_lock = lock_f.read_text(encoding="utf-8")
            lock_f.write_text("[1, 2]", encoding="utf-8")
            touch_input()
            vs_text, vs_rc, _ = rrep()
            lock_f.write_text(saved_lock, encoding="utf-8")
            expect("R prong, a lockfile of the wrong shape: ABSENT, names the file and asks the user to check it (not "
                   "the clone command), exit 0",
                   L(vs_text, "r").startswith("r        ABSENT: the version source renv.lock cannot be read (TypeError")
                   and "ask the user to check renv.lock" in L(vs_text, "r") and CLONE_CMD not in L(vs_text, "r") and vs_rc == 0)
            rgo()

            # ---- an old preproc/index/ (the R index's earlier location) ----
            op = ra / "preproc" / "index"
            op.mkdir()
            for n in ("functions.json", "build_log.json"):
                (op / n).write_text("{}", encoding="utf-8")
            nb_text, _, _ = rrep(build=False)
            text1, rc1, _ = rrep()
            text2, _, _ = rrep()
            expect("an old preproc/index/ with only generated files: --no-build names it and leaves it; a build run "
                   "removes it and says so once",
                   "an old preproc/index/ (the R index's earlier location) is still there" in L(nb_text, "r")
                   and "removed the old preproc/index/" in L(text1, "r") and "build_log.json, functions.json" in L(text1, "r")
                   and not op.exists() and "preproc/index" not in L(text2, "r") and rc1 == 0)
            op.mkdir()
            (op / "functions.json").write_text("{}", encoding="utf-8")
            (op / "my_notes.txt").write_text("mine\n", encoding="utf-8")
            text, _, _ = rrep()
            expect("an old preproc/index/ that holds a file this tool did not make: named, left alone, not read",
                   "an old preproc/index/ is still there and holds files this tool did not make (my_notes.txt)" in L(text, "r")
                   and (op / "my_notes.txt").exists())
            shutil.rmtree(op)

            touch_input()
            decl.write_text(decl.read_text(encoding="utf-8") + "* touched again\n", encoding="utf-8")
            text, rc, info = report(root, out, cache, build_args=("--expect", "full"), notes_store=ns2, r_out=rr, r_repo=ra,
                                    r_env={"PATH": str(fakebin)})
            expect("the GAMS build fails and the R index is built: exit 3, the last line names gams as failed and r as served",
                   rc == 3 and info["prongs"]["r"]["state"] == "built" and rr.is_dir()
                   and text.splitlines()[-1] == "exit 3: the gams index build FAILED; indexes still served: r")
            mode("fail")
            info_txt.write_text("Used data set: rev6_a.tgz\nmd5sum: 5\n", encoding="utf-8")
            text, rc, info = report(root, out, cache, build_args=("--expect", "full"), notes_store=ns2, r_out=rr, r_repo=ra,
                                    r_env={"PATH": str(fakebin)})
            expect("both builds fail: exit 3, the last line names both and says no index is served",
                   rc == 3 and text.splitlines()[-1] == "exit 3: the gams and r index build FAILED; indexes still served: "
                                                        "none" and not out.exists() and cleared())
            mode("ok")
            expect("the magpie4 line of these reports is ABSENT (the test's clone folder is empty), names the clone "
                   "command, and nothing is built for it",
                   L(text, "magpie4").startswith("magpie4  ABSENT: no magpie4 clone (") and M4_SYNC_CMD in L(text, "magpie4")
                   and not M4_INDEX.exists() and not (td / "r-out" / "index" / "magpie4").exists())
            info_txt.unlink()
            (root / "input" / "renv.lock").unlink()

            # ---- the magpie4 prong (index/magpie4): a fixture package, the fake Rscript for the planted cases,
            # and the real R (when there is one) for the exact maps ----
            go()
            m4src = {
                "R/readers.R": (
                    "#' Land use (a fixture)\n"
                    "landUse <- function(gdx, level = \"reg\") {\n"
                    "  x <- readGDX(gdx, \"ov_land\", \"ov32_land\", format = \"first_found\", select = list(type = \"level\"))\n"
                    "  y <- gdx2::readGDX(gdx, c(\"pm_area\", \"f_area\"), react = \"silent\")\n"
                    "  x\n"
                    "}\n"
                    "built <- function(gdx, i = 1) {\n"
                    "  name <- paste0(\"p\", i, \"_x\")\n"
                    "  a <- readGDX(gdx, name)\n"
                    "  b <- readGDX(gdx, paste0(\"q\", i))\n"
                    "  a\n"
                    "}\n"
                    "helper <- function(gdx, symbol, unused = \"s_def\") {\n"
                    "  readGDX(gdx, symbol, react = \"quiet\")\n"
                    "}\n"
                    "localVar <- function(gdx) {\n"
                    "  v <- c(\"v_a\", \"v_b\")\n"
                    "  readGDX(gdx, v, format = \"first_found\")\n"
                    "}\n"
                    "withDefault <- function(gdx, products = \"kall\") {\n"
                    "  products <- readGDX(gdx, products)\n"
                    "  products\n"
                    "}\n"
                    "looped <- function(gdx) {\n"
                    "  for (s in c(\"l_1\", \"l_2\")) readGDX(gdx, s)\n"
                    "}\n"),
                "R/report.R": (
                    "reportLand <- function(gdx) {\n"
                    "  a <- landUse(gdx)\n"
                    "  b <- helper(gdx, \"ov_cost\")\n"
                    "  c <- helper(gdx, symbol = name2)\n"
                    "  d <- withDefault(gdx, products = \"kcr\")\n"
                    "  tmp <- function(gdx, nm) readGDX(gdx, nm)\n"
                    "  e <- tmp(gdx, \"ov_local\")\n"
                    "  cl <- readRDS(file.path(dirname(normalizePath(gdx)), \"clustermap.rds\"))\n"
                    "  f <- file.path(dirname(gdx), \"config.yml\")\n"
                    "  cfg <- loadConfig(f)\n"
                    "  a\n"
                    "}\n"
                    "getReport <- function(gdx) {\n"
                    "  tryList(\"reportLand(gdx)\", \"reportOther(gdx)\", gdx = gdx)\n"
                    "}\n"
                    "tryList <- function(..., gdx) list(...)\n"
                    "notCalled <- function(gdx, sym) readGDX(gdx, sym)\n"),
                "R/memo.R": "cached <- memoise(function(gdx) readGDX(gdx, \"ov_memo\"))\n",
                "R/cases.R": (                            # set guards, branches, alternatives, optional, dispatch
                    "guarded <- function(gdx, products = \"kset\") {\n"
                    "  if (!all(products %in% readGDX(gdx, \"kset\"))) products <- readGDX(gdx, products)\n"
                    "  products\n"
                    "}\n"
                    "usesGuard <- function(gdx) guarded(gdx, products = \"maiz\")\n"
                    "regLevels <- function(gdx, level = \"regglo\") {\n"
                    "  if (level == \"regglo\") {\n"
                    "    regs <- readGDX(gdx, \"i\")\n"
                    "  } else if (level == \"iso\") {\n"
                    "    regs <- readGDX(gdx, level)\n"
                    "  }\n"
                    "  reportOops(regs)\n"
                    "}\n"
                    "reportOops <- function(x) list(x)\n"
                    "reportOrphan <- function(gdx) NULL\n"
                    "branchy <- function(gdx, products = \"a\") {\n"
                    "  if (products == \"a\") var <- \"ov_a\"\n"
                    "  if (products == \"b\") var <- \"ov_b\"\n"
                    "  readGDX(gdx, var, format = \"first_found\")\n"
                    "}\n"
                    "single <- function(gdx) {\n"
                    "  x <- readGDX(gdx, \"ov_single\", format = \"first_found\")\n"
                    "  y <- readGDX(gdx, \"ov_quiet\", format = \"first_found\", react = \"silent\")\n"
                    "  z <- readGDX(gdx, \"s_old\", types = \"sets\")\n"
                    "  w <- readGDX(gdx, \"ov_wild*\", format = \"first_found\")\n"
                    "  t <- readGDX(gdx, \"ov_typed\", format = \"first_found\", type = \"parameter\")\n"
                    "  f <- readGDX(gdx, \"ov_f\", format = \"f\")\n"
                    "  x\n"
                    "}\n"
                    "aggr <- function(gdx, x, weight = NULL) {\n"
                    "  if (is.character(weight)) weight <- get(weight, mode = \"function\")\n"
                    "  weight(gdx)\n"
                    "}\n"
                    "usesAggr <- function(gdx) {\n"
                    "  a <- aggr(gdx, 1, weight = \"landUse\")\n"
                    "  b <- do.call(\"cached\", list(gdx))\n"
                    "  c <- aggr(gdx, 1, weight = a * 2)\n"
                    "  a\n"
                    "}\n"
                    "dyn <- function(gdx) {\n"
                    "  g <- paste0(\"land\", \"Use\")\n"
                    "  do.call(g, list(gdx))\n"
                    "}\n"),
                "R/more.R": (                             # infeasible branches, guard polarity and wrappers,
                    "elseLvl <- function(gdx, level = \"glo\") {\n"           # two variables in one call, objects,
                    "  if (level == \"glo\") {\n"                              # conditional and local dispatch
                    "    x <- readGDX(gdx, \"ov_glo\")\n"
                    "  } else {\n"
                    "    x <- readGDX(gdx, level)\n"
                    "  }\n"
                    "  x\n"
                    "}\n"
                    "inLvl <- function(gdx, type = \"a1\") {\n"
                    "  if (type %in% c(\"b1\", \"b2\")) y <- readGDX(gdx, type)\n"
                    "  y\n"
                    "}\n"
                    "callsLvl <- function(gdx) {\n"
                    "  a <- inLvl(gdx, type = \"b1\")\n"
                    "  b <- inLvl(gdx, type = \"c1\")\n"
                    "  a\n"
                    "}\n"
                    "wrapped <- function(gdx, prods = \"kw\") {\n"
                    "  if (!all(prods %in% readGDX(gdx, \"kwset\"))) {\n"
                    "    prods <- try(readGDX(gdx, prods))\n"
                    "  }\n"
                    "  prods\n"
                    "}\n"
                    "usesWrapped <- function(gdx) wrapped(gdx, prods = \"wmember\")\n"
                    "positive <- function(gdx, prods = \"kp\") {\n"
                    "  if (all(prods %in% readGDX(gdx, \"kpset\"))) prods <- suppressWarnings(readGDX(gdx, prods))\n"
                    "  prods\n"
                    "}\n"
                    "negParen <- function(gdx, prods = \"kn\") {\n"
                    "  if (!(prods %in% readGDX(gdx, \"knset\"))) prods <- readGDX(gdx, prods)\n"
                    "  prods\n"
                    "}\n"
                    "elsePositive <- function(gdx, prods = \"ke\") {\n"
                    "  if (all(prods %in% readGDX(gdx, \"keset\"))) {\n"
                    "    NULL\n"
                    "  } else {\n"
                    "    prods <- readGDX(gdx, prods)\n"
                    "  }\n"
                    "  prods\n"
                    "}\n"
                    "twoVars <- function(gdx) {\n"
                    "  v1 <- \"tv_new\"\n"
                    "  v2 <- \"tv_old\"\n"
                    "  readGDX(gdx, v1, v2, format = \"first_found\")\n"
                    "}\n"
                    "objWeights <- function(gdx, land) {\n"
                    "  a <- aggr(gdx, 1, weight = land[, , \"crop\"])\n"
                    "  b <- aggr(gdx, 1, weight = ifelse(TRUE, \"landUse\", \"cached\"))\n"
                    "  a\n"
                    "}\n"
                    "condDispatch <- function(gdx, w = TRUE) {\n"
                    "  if (w) a <- aggr(gdx, 1, weight = \"cached\")\n"
                    "  if (w) do.call(\"looped\", list(gdx))\n"
                    "}\n"
                    "localWeight <- function(gdx) {\n"
                    "  lw <- function(gdx) readGDX(gdx, \"ov_lw\")\n"
                    "  aggr(gdx, 1, weight = \"lw\")\n"
                    "}\n"
                    "localDirect <- function(gdx) {\n"
                    "  ld <- function(gdx) readGDX(gdx, \"ov_ld\")\n"
                    "  do.call(\"ld\", list(gdx))\n"
                    "}\n"
                    "getReportIso <- function(gdx) reportOnlyIso(gdx)\n"
                    "reportOnlyIso <- function(gdx) NULL\n"),
                "R/tabs.R": "tabbed <- function(gdx) {\n\tx <- readGDX(gdx, \"ov_tab\")\n\tif (TRUE) {\n\t\ty <- readGDX(gdx, \"ov_tab2\")\n\t}\n\tx\n}\n",
                "NAMESPACE": "export(getReport)\nexport(reportLand)\nexportPattern(\"^land\")\n",
                "DESCRIPTION": "Package: magpie4\nVersion: 9.9.9\n"}
            m4clone = td / "m4-sources" / "magpie4"
            for rel, text in m4src.items():
                (m4clone / rel).parent.mkdir(parents=True, exist_ok=True)
                (m4clone / rel).write_text(text, encoding="utf-8")
            g_m = ["git", "-C", str(m4clone), "-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "commit.gpgsign=false"]
            subprocess.run(g_m[:3] + ["init", "-q"], check=True, capture_output=True)
            subprocess.run(g_m + ["add", "-A"], check=True, capture_output=True)
            subprocess.run(g_m + ["commit", "-qm", "m1"], check=True, capture_output=True)
            m4sha = subprocess.run(g_m[:3] + ["rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()

            def at(rel, piece):                          # the line of the fixture that holds `piece`
                return next(i for i, ln in enumerate(m4src[rel].splitlines(), 1) if piece in ln)
            RD, RP, RC, RT, RM = "R/readers.R", "R/report.R", "R/cases.R", "R/tabs.R", "R/more.R"
            # what extract.R reports for the fixture, as the fake Rscript serves it (the real R must agree: below)
            m4raw = {"r_version": "4.5.0", "files": ["R/memo.R", RD, RP], "parse_errors": [], "version": "9.9.9",
                     "functions": [{"name": "landUse", "file": RD, "line": 2, "line_end": 6, "wrapper": None,
                                    "formals": [{"name": "gdx", "default": None},
                                                {"name": "level", "default": {"kind": "literal", "values": ["reg"]}}]}],
                     "local_functions": [], "calls": [], "assignments": [], "run_folder": [], "readers": [], "opaque": [],
                     "gdx_calls": [{"fn": "landUse", "scope": "landUse", "file": RD, "gdx_arg": "gdx", "line": 3, "col": 8,
                                    "args": [{"kind": "literal", "values": ["ov_land"]}], "options": {}}],
                     "namespace": {"exports": [], "patterns": ["^land"]}}
            (fakebin / "m4raw.json").write_text(json.dumps(m4raw), encoding="utf-8")
            mo = td / "m4-out" / "index" / "magpie4"

            def m4go(path=fakebin, extra=None, **kw):
                return ensure_m4_index(root, m4clone, mo, env={"PATH": str(path), **(extra or {})}, **kw)

            def m4rep(path=fakebin, clone=None, extra=None, **kw):
                kw.setdefault("notes_store", ns2)
                return report(root, out, cache, build_args=("--expect", "none"), r_out=r_iso["r_out"], r_repo=r_iso["r_repo"],
                              r_env=r_iso["r_env"], m4_out=mo, m4_clone=clone or m4clone,
                              m4_env={"PATH": str(path), **(extra or {})}, **kw)

            def m4left():
                return sorted(p.name for p in mo.parent.iterdir() if p.name.startswith(".")) if mo.parent.exists() else []

            def m4cleared():
                return not mo.exists() and m4left() == []
            mode("ok")
            text, rc, info = m4rep(path=nobin, clone=td / "m4-sources" / "absent")
            expect("magpie4 prong, no clone and no R: ABSENT names both and what fixes each (the clone command asks the user "
                   "first: it needs the network); nothing is built, and the exit code stays 0 while the GAMS index is served",
                   L(text, "magpie4").startswith("magpie4  ABSENT: no magpie4 clone (") and "no R: Rscript is not on PATH"
                   in L(text, "magpie4") and f"ask the user first, it needs the network: {M4_SYNC_CMD}; install R so that "
                   f"Rscript is on PATH, then {STATUS_CMD}" in L(text, "magpie4") and rc == 0 and m4cleared()
                   and info["prongs"]["magpie4"]["state"] == "absent" and info["prongs"]["gams"]["state"] in SERVED)
            text, rc, _ = m4rep(path=nobin)
            expect("magpie4 prong, a clone but no R: ABSENT names Rscript alone, exit 0, nothing built",
                   L(text, "magpie4").startswith("magpie4  ABSENT: no R: Rscript is not on PATH; to build it: install R")
                   and "no magpie4 clone" not in L(text, "magpie4") and rc == 0 and m4cleared())
            text, rc, _ = m4rep(path=fakebin, clone=td / "m4-sources" / "absent")
            expect("magpie4 prong, R but no clone: ABSENT names the clone and its command, exit 0, R is not started",
                   L(text, "magpie4").startswith("magpie4  ABSENT: no magpie4 clone (") and M4_SYNC_CMD in L(text, "magpie4")
                   and "Rscript is not on PATH" not in L(text, "magpie4") and rc == 0 and m4cleared())
            calls.unlink(missing_ok=True)
            text, rc, info = m4rep()
            m4calls = [json.loads(ln) for ln in calls.read_text(encoding="utf-8").splitlines()]
            expect("magpie4 prong, a build: built, the line names the clone's version and commit, the counts and the pin "
                   "state (no renv library here: no pin to compare, and no lockfile names a magpie4), exit 0; the product, "
                   "its .md view and a manifest are in place",
                   rc == 0 and L(text, "magpie4").startswith(f"magpie4  built (no index on disk; ")
                   and f"it describes the clone, magpie4 9.9.9 at commit {m4sha[:9]}; 1 functions, 1 GDX symbols, 0 names "
                   "or calls it could not resolve" in L(text, "magpie4")
                   and "; no pin to compare (no renv library in the model root); and no lockfile (input/renv.lock or "
                   "renv.lock) names a magpie4 either: name the clone's version with any line number from it" in L(text, "magpie4")
                   and "PIN MISSING" not in L(text, "magpie4")
                   and sorted(p.name for p in mo.iterdir()) == ["MANIFEST.json", "gdx_readers.json", "gdx_readers.md"]
                   and m4left() == [] and info["prongs"]["magpie4"]["state"] == "built")
            expect("magpie4 prong, R is run as Rscript --vanilla outside the model tree, its temporary folder removed: the "
                   "preflight asks for jsonlite alone, then extract.R with --clone and --out",
                   len(m4calls) == 3 and all(c["args"][0] == "--vanilla" and find_magpie_root(Path(c["cwd"])) is None
                                             and not Path(c["cwd"]).exists() and c["tmpdir"] == c["cwd"] for c in m4calls)
                   and 'p <- c("jsonlite")' in m4calls[1]["args"][2] and Path(m4calls[2]["args"][1]).name == "extract.R"
                   and m4calls[2]["args"][m4calls[2]["args"].index("--clone") + 1] == str(m4clone))
            prod = json.loads((mo / "gdx_readers.json").read_text(encoding="utf-8"))
            expect("magpie4 prong, the product records the clone (package, version, commit, clean) and the generator version",
                   prod["source"]["version"] == "9.9.9" and prod["source"]["commit"] == m4sha and prod["source"]["dirty"] is False
                   and prod["generator"]["version"] == m4_product.GENERATOR_VERSION
                   and list(prod["symbols"]) == ["ov_land"] and prod["functions"]["landUse"]["exported"] is True)
            text, rc, _ = m4rep(path=nobin)
            expect("magpie4 prong, a second call: fresh, served without R on PATH (nothing to build), exit 0",
                   L(text, "magpie4").startswith(f"magpie4  fresh: it describes the clone, magpie4 9.9.9 at commit {m4sha[:9]}")
                   and rc == 0 and mo.is_dir())
            libd = root / "renv" / "library" / "macos" / "R-4.5" / "arch" / "magpie4"
            libd.mkdir(parents=True)
            (libd / "DESCRIPTION").write_text("Package: magpie4\nVersion: 9.9.9\nRepository: https://example.org/r\n",
                                              encoding="utf-8")
            text_match, _, _ = m4rep()
            (libd / "DESCRIPTION").write_text("Package: magpie4\nVersion: 9.9.8\nRepository: https://example.org/r\n",
                                              encoding="utf-8")
            text_mis, _, _ = m4rep()
            (libd / "DESCRIPTION").write_text("Package: magpie4\nVersion: 9.9.9\n", encoding="utf-8")
            text_bare, _, _ = m4rep()
            (libd / "DESCRIPTION").write_text("Package: magpie4\nVersion: 9.9.9\nRemoteType: local\nRemoteUrl: local/m4\n",
                                              encoding="utf-8")
            text_local, _, _ = m4rep()
            shutil.rmtree(root / "renv")
            expect("magpie4 prong, the checkout's renv library holds the clone's version installed from a local folder"
                   " (RemoteType local): the line names it a local build with its folder, never a match (it used to"
                   " print no note: a match by version)",
                   "the checkout's renv library holds magpie4 9.9.9 as a local build, installed from local/m4 (RemoteType"
                   " local or Source Local), which no clone can be shown to be" in L(text_local, "magpie4")
                   and "name the clone's version (9.9.9) with any line number from it" in L(text_local, "magpie4"))
            expect("magpie4 prong, the checkout's renv library holds the clone's version with no repository or remote"
                   " field (as R CMD INSTALL of a folder leaves it): the line says it is of unknown source, which no clone"
                   " can be shown to be, never 'the clone is not the pinned magpie4' (it used to be a match by version)",
                   "the checkout's renv library holds magpie4 9.9.9 of unknown source (its DESCRIPTION records no"
                   " repository or remote" in L(text_bare, "magpie4")
                   and "which no clone can be shown to be" in L(text_bare, "magpie4")
                   and "the clone is not the pinned magpie4" not in L(text_bare, "magpie4"))
            expect("magpie4 prong, the pin note follows gen/pins.py: none when the checkout's renv library holds the clone's "
                   "version; MISMATCH with both versions when it holds another",
                   "pinned magpie4" not in L(text_match, "magpie4")
                   and "the clone is not the pinned magpie4 (MISMATCH: pin 9.9.8 from the active renv library of the "
                   "checkout, clone 9.9.9)" in L(text_mis, "magpie4"))
            nroot = td / "m4-nolib"
            (nroot / "modules").mkdir(parents=True)
            (nroot / "main.gms").write_text("* m\n", encoding="utf-8")
            (nroot / "input").mkdir()
            (nroot / "input" / "renv.lock").write_text(json.dumps(
                {"Packages": {"magpie4": {"Version": "9.9.9", "RemoteSha": m4sha}}}), encoding="utf-8")
            n_eq = m4_pin_notes(nroot, m4clone)
            (nroot / "input" / "renv.lock").write_text(json.dumps(
                {"Packages": {"magpie4": {"Version": "9.9.7", "RemoteSha": "7" * 40}}}), encoding="utf-8")
            n_ne = m4_pin_notes(nroot, m4clone)
            expect("magpie4 prong, no renv library in the model root: the note says there is no pin to compare and whether "
                   "the clone is input/renv.lock's magpie4 (equal commit: equals; another: is not, and name the version), "
                   "never 'PIN MISSING: pin - from the active renv library'",
                   n_eq == ("; no pin to compare (no renv library in the model root); the clone equals input/renv.lock's "
                            f"magpie4 (9.9.9, commit {m4sha[:9]}), so cite it as that version; python3 magpie-agent/gen/pins.py --run "
                            "<run-folder> says which "
                            "magpie4 wrote a run's report")
                   and n_ne.startswith("; no pin to compare (no renv library in the model root); the clone is not "
                                       "input/renv.lock's magpie4 (9.9.7, commit 777777777): name the clone's version")
                   and "PIN MISSING" not in n_eq + n_ne)
            gshim, glog = td / "git-shim", td / "git-shim.log"
            gshim.mkdir()
            (gshim / "git").write_text("#!/bin/sh\n" f"printf '%s %s\\n' \"${{GIT_NO_LAZY_FETCH:-unset}}\" "
                                       f"\"${{GIT_ALLOW_PROTOCOL:-unset}}\" >> '{glog}'\n"
                                       f"exec '{shutil.which('git')}' \"$@\"\n", encoding="utf-8")
            (gshim / "git").chmod(0o755)
            saved_path = os.environ.get("PATH", "")
            os.environ["PATH"] = f"{gshim}{os.pathsep}{saved_path}"
            try:
                seen_head = git(m4clone, "rev-parse", "HEAD")
            finally:
                os.environ["PATH"] = saved_path
            expect("the git helper runs every git command with lazy fetching off (GIT_NO_LAZY_FETCH=1, "
                   "GIT_ALLOW_PROTOCOL=none): the clones are partial, and a read must never fetch",
                   seen_head == m4sha and glog.is_file()
                   and glog.read_text(encoding="utf-8").splitlines() == ["1 none"])
            rfile = next(f for f in sorted((m4clone / "R").iterdir()) if f.is_file())
            idx = m4clone / ".git" / "index"
            old_t = time.time() - 1000
            os.utime(rfile, (old_t, old_t))          # same content, another file time: git status would refresh the index
            before = idx.read_bytes()
            m4_clone_state(m4clone)
            agent_line(m4clone)
            expect("the git helper takes no optional lock: m4_clone_state's and agent_line's git status leave the"
                   " clone's .git/index unchanged when a file's time changed (it used to rewrite it)",
                   idx.read_bytes() == before)
            # ---- one automatic retry after an interrupted build, in all three prongs ----
            edit = iter(range(1000))
            decl_now = decl.read_text(encoding="utf-8")
            for prong, o, run, edit_it, key_of in (
                    ("gams", out, go, lambda: decl.write_text(decl_now + f"* retry {next(edit)}\n", encoding="utf-8"),
                     lambda: cache_key(builder.identity(root))),
                    ("r", rr, rgo, touch_input, rkey),
                    ("magpie4", mo, m4go, lambda: (m4clone / "R" / "readers.R").write_text(
                        m4src[RD] + f"# retry {next(edit)}\n", encoding="utf-8"),
                     lambda: m4_key(m4_identity(m4clone, {"PATH": str(fakebin)})))):
                def told(**kw):                          # (state, detail) of a run of this prong
                    got = run(**kw)
                    return got[:2] if isinstance(got, tuple) else (got["state"], got.get("detail", ""))

                def killed():                            # what a session killed outright during a build leaves
                    marker_path(o).write_text(json.dumps({"pid": dead_pid, "host": HOST, "phase": "build", "prong": prong,
                                                          "identity": key_of(), "groups": []}), encoding="utf-8")
                edit_it()
                killed()
                (o.parent / f".{o.name}-building-{dead_pid}-{HOSTTAG}-ab").mkdir()

                def listing():                           # every file beside the index and in the cache, with its content
                    return {p: p.is_file() and p.read_bytes() for d in {o.parent, cache} for p in d.rglob("*")}
                had = listing()
                first = told(build=False), listing() == had, told(), record_path(o).exists()
                expect(f"{prong} prong, --no-build beside a killed build's marker and folder: it changes no file, and says that "
                       "a build was killed; the next run builds it once more, says so, and leaves no record",
                       first[0][0] in ("stale", "missing") and "a build was killed: " in first[0][1] and first[1]
                       and first[2][0] == "built" and "the last build was interrupted at about " in first[2][1]
                       and "this run built it once more" in first[2][1] and first[3] is False)
                edit_it()
                killed()
                record_cut(o, reap_marker(o))
                once = told(build=False)
                killed()                                 # the retry was interrupted too
                second = told(), told(build=False), told(retry=True)
                expect(f"{prong} prong, a second interruption in a row: held for {FAIL_HOLD // 3600:.0f} hours, as a build that ran "
                       "out of time: FAILED, says that it is the second, names the time and the retry command, builds "
                       "nothing; --retry builds",
                       second[0][0] == "failed"
                       and second[0][1].startswith("interrupted twice in a row: a previous session's build was killed at about ")
                       and "not retried by itself until" in second[0][1] and RETRY_CMD in second[0][1]
                       and "a build was interrupted twice in a row, last at" in second[1][1] and second[2][0] == "built"
                       and "the next run without --no-build builds it once more" in once[1])
                edit_it()                                # stopped twice by others while this run waits for the lock
                killed()
                record_cut(o, reap_marker(o))
                real_acquire, seen_there = Lock.acquire, []

                def late(self, at=o):
                    if self.path.name == f".{at.name}.lock" and not seen_there:
                        killed()
                        seen_there.append(1)
                    return real_acquire(self)
                Lock.acquire = late
                try:
                    waited = told()
                finally:
                    Lock.acquire = real_acquire
                expect(f"{prong} prong, a build killed while this run waited for the lock: marker and record are read again under "
                       "the lock, it counts as the second interruption, and nothing is built",
                       seen_there == [1] and waited[0] == "failed" and waited[1].startswith("interrupted twice in a row: ")
                       and not marker_path(o).exists() and not o.exists())
                edit_it()
                write_record(o, "timed out after 1 s", key_of())
                third = told(), told(build=False), told(retry=True)
                expect(f"{prong} prong, a build that ran out of time: held at once, never retried by itself, as before",
                       third[0][0] == "failed" and third[0][1].startswith("timed out after 1 s at ")
                       and "not retried by itself until" in third[0][1] and " timed out at " in third[1][1]
                       and third[2][0] == "built")
            decl.write_text(decl_now, encoding="utf-8")
            go()
            # one killed build, found by several sessions at once, and a marker that changes hands while it is judged
            race = td / "race" / "gams"
            race.parent.mkdir()
            real_ended, meet, taken = owner_ended, threading.Barrier(3), []
            dead_mark = json.dumps({"pid": dead_pid, "host": HOST, "phase": "build", "identity": "x", "groups": []})
            live_mark = json.dumps({"pid": os.getpid(), "host": HOST, "phase": "build", "identity": "y", "groups": []})

            def ended_together(owner, mtime):
                got = real_ended(owner, mtime)
                meet.wait(20)
                return got

            def ended_then_new(owner, mtime):
                got = real_ended(owner, mtime)
                BuildMarker(race, "y").write()
                return got
            marker_path(race).write_text(dead_mark, encoding="utf-8")
            try:
                globals()["owner_ended"] = ended_together
                team = [threading.Thread(target=lambda: taken.append(reap_marker(race))) for _ in range(3)]
                for t in team:
                    t.start()
                for t in team:
                    t.join(30)
                marker_path(race).write_text(dead_mark, encoding="utf-8")
                globals()["owner_ended"] = ended_then_new
                late_mark = reap_marker(race)
            finally:
                globals()["owner_ended"] = real_ended
            expect("one killed build that three sessions find at the same moment is claimed by one of them, and counts once",
                   len(taken) == 3 and sum(x is not None for x in taken) == 1)
            expect("a marker that another session's new build has replaced meanwhile is not claimed, and stays",
                   late_mark is None and marker_path(race).is_file()
                   and json.loads(marker_path(race).read_text(encoding="utf-8")).get("identity") == json.loads(live_mark)["identity"]
                   and [p.name for p in race.parent.iterdir()] == [marker_path(race).name])
            saved_m4_build = m4_product.build
            try:
                stops = []
                (m4clone / "R" / "readers.R").write_text(m4src[RD] + "# stopped\n", encoding="utf-8")

                def stopped(*_a, **_k):
                    raise Interrupted(signal.SIGTERM)
                m4_product.build = stopped
                for _ in range(2):
                    with contextlib.suppress(Interrupted):
                        stops.append(m4go())
                    stops.append(json.loads(record_path(mo).read_text(encoding="utf-8")).get("interrupted"))
                stops.append(m4go()["detail"])
            finally:
                m4_product.build = saved_m4_build
            expect("magpie4 prong, a build stopped by a signal twice in a row: the first record does not hold the next run "
                   "back, the second does, and names the signal",
                   stops[:2] == [1, 2] and stops[2].startswith("interrupted twice in a row: this session's build was stopped by signal 15"))
            m4go(retry=True)
            (m4clone / "R" / "readers.R").write_text(m4src[RD] + "# edited\n", encoding="utf-8")
            st, why, _ = check_m4_index(mo, m4_identity(m4clone, {"PATH": str(fakebin)}))
            e1 = m4go()
            expect("magpie4 prong, an uncommitted edit of the clone: stale for that reason, rebuilt, and the line says "
                   "'with uncommitted changes'",
                   (st, why) == ("stale", "the magpie4 clone's R files changed since this index was built (uncommitted changes)")
                   and e1["state"] == "built" and "9.9.9 at commit " + m4sha[:9] + ", with uncommitted changes" in m4_words(e1))
            subprocess.run(g_m + ["commit", "-qam", "m2"], check=True, capture_output=True)
            m4sha2 = subprocess.run(g_m[:3] + ["rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
            st, why, _ = check_m4_index(mo, m4_identity(m4clone, {"PATH": str(fakebin)}))
            e2 = m4go()
            expect("magpie4 prong, the clone moves to another commit: stale, naming both commits, and rebuilt",
                   st == "stale" and why == f"the magpie4 clone moved since this index was built (commit {m4sha[:9]} then, "
                                            f"commit {m4sha2[:9]} now)" and e2["state"] == "built" and m4go()["state"] == "fresh")
            fakebin2 = td / "fake-bin-r441"                 # another R on PATH
            fakebin2.mkdir()
            (fakebin2 / "Rscript").write_text("#!/bin/sh\necho 'Rscript (R) version 4.4.1'\n", encoding="utf-8")
            (fakebin2 / "Rscript").chmod(0o755)
            st_r = check_m4_index(mo, m4_identity(m4clone, {"PATH": str(fakebin2)}))[:2]
            st_n = check_m4_index(mo, m4_identity(m4clone, {"PATH": str(nobin)}))[:2]
            moved = td / "m4-moved" / "magpie4"
            shutil.copytree(m4clone, moved)
            st_p = check_m4_index(mo, m4_identity(moved, {"PATH": str(fakebin)}))[:2]
            shutil.rmtree(moved.parent)
            expect("magpie4 prong, stale when the R that builds it changed (another version on PATH) and when the same "
                   "commit is read from another folder; without an R on PATH, R is not compared; status.py, which writes "
                   "the manifest and the product's source, is part of the generator key",
                   st_r[0] == "stale" and st_r[1].startswith("the R that builds it changed (R 4.5.0 at ")
                   and "then, R 4.4.1 at " in st_r[1] and st_n == ("fresh", "")
                   and st_p[0] == "stale" and st_p[1].startswith("the magpie4 clone is read from another folder (")
                   and "gen/status.py" in M4_GENERATOR)
            expect("the real-R self-test group: skipped without R, but a failure with MAGPIE_AGENT_REQUIRE_R=1 (set in CI)",
                   skip_fails({REQUIRE_R_ENV: "1"}) and not skip_fails({}) and not skip_fails({REQUIRE_R_ENV: "0"})
                   and REQUIRE_R_ENV in __doc__)
            m4man = json.loads((mo / "MANIFEST.json").read_text(encoding="utf-8"))
            (mo / "MANIFEST.json").write_text(json.dumps(dict(m4man, generator="0:another")), encoding="utf-8")
            st_g = check_m4_index(mo, m4_identity(m4clone, {"PATH": str(fakebin)}))[:2]
            m4go()
            (mo / "stray.md").write_text("left\n", encoding="utf-8")
            st_s = check_m4_index(mo, m4_identity(m4clone, {"PATH": str(fakebin)}))[:2]
            m4go()
            (mo / "gdx_readers.json").write_text("{}", encoding="utf-8")
            st_a = check_m4_index(mo, m4_identity(m4clone, {"PATH": str(fakebin)}))[:2]
            expect("magpie4 prong, stale when the generator changed, when a file the build did not write is in the folder, "
                   "and when a product was altered; each is rebuilt",
                   st_g == ("stale", "the magpie4 index generator changed since this index was built")
                   and st_s == ("stale", "stray.md is in the index directory but was not written by this build")
                   and st_a == ("stale", "gdx_readers.json is missing or was altered after the build")
                   and m4go()["state"] == "built" and not (mo / "stray.md").exists())
            nb = m4go(build=False)
            shutil.rmtree(mo)
            nb2 = m4go(build=False)
            text, rc, _ = m4rep(build=False)
            expect("magpie4 prong, --no-build: fresh stays fresh; a missing index is MISSING, not built, exit 1",
                   nb["state"] == "fresh" and nb2["state"] == "missing" and rc == 1
                   and L(text, "magpie4").startswith("magpie4  MISSING, not built (no index on disk)") and not mo.exists())
            m4go()
            for m, want in (("m4fail", "extract.R: exit 1: Error in parse(path): R/a.R:3:1: unexpected '}'"),
                            ("m4nothing", "extract.R exited 0 but wrote no readable output (FileNotFoundError)"),
                            ("m4garbage", "extract.R exited 0 but wrote no readable output (JSONDecodeError)"),
                            ("m4empty", "it came out empty (no function definitions found)"),
                            ("m4touch", "the magpie4 clone changed while it was being read; the next run builds it again")):
                mode(m)
                (m4clone / "R" / "memo.R").write_text(m4src["R/memo.R"] + f"# {m}\n", encoding="utf-8")
                text, rc, info = m4rep()
                expect(f"magpie4 prong, a build that fails or comes out empty ({m}): FAILED with the reason, the old index "
                       "removed and nothing left; exit 3, and the last line names magpie4 as failed and gams as served",
                       L(text, "magpie4") == f"magpie4  FAILED, there is no magpie4 index ({want}): say so and read magpie4 "
                                             "in its clone"
                       and rc == 3 and m4cleared() and not record_path(mo).exists()
                       and text.splitlines()[-1] == "exit 3: the magpie4 index build FAILED; indexes still served: gams")
                (m4clone / "R" / "a.R").unlink(missing_ok=True)
            mode("m4nopkg")
            ab = m4go()
            mode("nopkg")
            ab2 = m4go()
            expect("magpie4 prong, an R without jsonlite (found by the preflight, or by the build): ABSENT with the install "
                   "command, not FAILED",
                   ab["state"] == "absent" and "an R package extract.R uses is not installed" in ab["detail"]
                   and "jsonlite" in ab["detail"] and "install.packages" in ab["command"]
                   and ab2["state"] == "absent" and "not installed for Rscript --vanilla outside renv: jsonlite" in ab2["detail"]
                   and m4cleared())
            mode("nostart")
            ab3 = m4go()
            expect("magpie4 prong, an R that cannot start: ABSENT, says so", ab3["state"] == "absent"
                   and ab3["detail"].startswith("R cannot start here (Rscript --vanilla exits 2"))
            mode("m4sleep")
            (fakebin / "pids.json").unlink(missing_ok=True)
            (m4clone / "R" / "memo.R").write_text(m4src["R/memo.R"] + "# sleep\n", encoding="utf-8")
            t_m4 = time.monotonic()
            to = m4go(extra={M4_BUDGET_ENV: "1.5"})
            t_m4 = time.monotonic() - t_m4
            m4pids = read_pids(fakebin / "pids.json")
            held = m4go()
            text, rc, _ = m4rep()
            expect("magpie4 prong, a build that runs out of its budget (MAGPIE_AGENT_MAGPIE4_BUDGET=1.5): killed with its "
                   "process group, FAILED with a record; the next run does not build again by itself (FAILED, exit 3, "
                   "with --retry named)",
                   to["state"] == "failed" and to["detail"].startswith("timed out after 1.5 s (the magpie4 budget; "
                                                                       "MAGPIE_AGENT_MAGPIE4_BUDGET sets it)")
                   and t_m4 < 6 and ended_within(m4pids.get("rscript")) and ended_within(m4pids.get("child"))
                   and held["state"] == "failed" and held.get("recorded") and rc == 3 and RETRY_CMD in L(text, "magpie4")
                   and not mo.exists() and record_path(mo).exists() and not marker_path(mo).exists(), timing=(t_m4, 6))
            mode("ok")
            rt = m4go(retry=True)
            expect("magpie4 prong, --retry deletes the record and builds", rt["state"] == "built" and not record_path(mo).exists())
            (m4clone / "R" / "memo.R").write_text(m4src["R/memo.R"] + "# busy\n", encoding="utf-8")
            m4lock = mo.parent / ".magpie4.lock"
            m4lock.write_text(json.dumps({"pid": os.getpid(), "host": HOST, "since": time.time()}), encoding="utf-8")
            bz = m4go(deadline=Deadline(RESERVE + 1.2))
            text, rc, _ = m4rep(deadline=Deadline(RESERVE + 1.2))
            m4lock.unlink()
            expect("magpie4 prong, another session's lock: BUSY (never a build without the lock), exit 1",
                   bz["state"] == "busy" and "has held the lock" in bz["detail"] and rc == 1
                   and L(text, "magpie4").startswith("magpie4  BUSY: another session is building it"))
            df = m4go(deadline=Deadline(RESERVE + 1))
            expect("magpie4 prong, a deadline that leaves too little: NOT BUILT, no record",
                   df["state"] == "deferred" and "too little to build the magpie4 index" in df["detail"]
                   and not record_path(mo).exists() and m4go()["state"] == "built")
            saved_state = globals()["m4_clone_state"]
            globals()["m4_clone_state"] = lambda _c: 1 / 0
            try:
                text, rc, _ = m4rep()
            finally:
                globals()["m4_clone_state"] = saved_state
            expect("magpie4 prong, a check that raises (planted): FAILED, could not be checked, exit 3, the index left alone",
                   L(text, "magpie4").startswith("magpie4  FAILED, the magpie4 index could not be checked (ZeroDivisionError")
                   and rc == 3 and mo.is_dir() and text.splitlines()[-1] == "exit 3: the magpie4 index check FAILED; indexes "
                                                                            "still served: gams")
            lo = mo.parent / f".magpie4-building-99999999-{HOSTTAG}-x"
            lo.mkdir()
            os.utime(lo, (time.time() - LOCK_STALE - 5, time.time() - LOCK_STALE - 5))
            m4go()
            expect("magpie4 prong, a building folder left by an ended session is swept", not lo.exists())
            expect("the docstring names the magpie4 budget variable and the magpie4 states",
                   M4_BUDGET_ENV in __doc__ and "magpie4  the magpie4 index" in __doc__)

            # the real R on the fixture: the exact maps (skipped, and said, without an R that has jsonlite)
            real_r = shutil.which("Rscript", path=saved_path)
            m4real = td / "m4-real" / "index" / "magpie4"
            rr_env = {"PATH": os.pathsep.join([os.path.dirname(real_r), "/usr/bin", "/bin"]), "HOME": saved_home or "",
                      **{k: os.environ[k] for k in ("R_LIBS", "R_LIBS_USER", "R_LIBS_SITE") if k in os.environ}} \
                if real_r else {}
            built_real = ensure_m4_index(root, m4clone, m4real, env=rr_env) if real_r else {"state": "absent", "detail": "no Rscript"}
            verdict, why_r = real_r_group(built_real)
            expect("the real-R group is skipped only when R or jsonlite is missing (ABSENT); a failed or empty build "
                   "fails it", real_r_group({"state": "absent", "detail": "no R"}) == ("skip", "no R")
                   and real_r_group({"state": "failed", "detail": "x"})[0] == "fail"
                   and real_r_group({"state": "built"})[0] == "run" and real_r_group({"state": "deferred"})[0] == "fail")
            if real_r:                                # planted: an extract.R that stops on every input
                stub_dir = td / "m4-stub"
                stub_dir.mkdir()
                (stub_dir / "extract.R").write_text('suppressPackageStartupMessages(library(jsonlite))\nstop("planted")\n',
                                                    encoding="utf-8")
                saved_extract = globals()["M4_EXTRACT"]
                globals()["M4_EXTRACT"] = stub_dir / "extract.R"
                try:
                    stubbed = ensure_m4_index(root, m4clone, td / "m4-stub-out" / "index" / "magpie4", env=rr_env)
                finally:
                    globals()["M4_EXTRACT"] = saved_extract
                expect("real R: an extract.R that stops on every input fails the real-R group (not a skip), without "
                       f"{REQUIRE_R_ENV}", stubbed["state"] == "absent" and verdict == "skip"
                       or real_r_group(stubbed)[0] == "fail")
            if verdict == "skip":
                skip("magpie4 prong, the real extract.R on the fixture (exact maps)", why_r)
            elif verdict == "fail":
                expect(f"magpie4 prong, the real extract.R builds on the fixture ({why_r})", False)
            else:
                P = json.loads((m4real / "gdx_readers.json").read_text(encoding="utf-8"))
                S, F = P["symbols"], P["functions"]

                def one(sym):
                    return [{k: v for k, v in r.items() if v is not None} for r in S.get(sym, [])]
                expect("real R: the name set is exactly the fixture's (no default of an argument readGDX does not take, "
                       "no name built at run time; a tab-indented file read as R reads it)",
                       sorted(S) == ["a1", "b1", "c1", "f_area", "glo", "i", "kall", "kcr", "ke", "keset", "kn", "knset",
                                     "kp", "kpset", "kset", "kw", "kwset", "l_1", "l_2", "maiz", "ov32_land", "ov_a",
                                     "ov_b", "ov_cost", "ov_f", "ov_glo", "ov_land", "ov_ld", "ov_local", "ov_lw",
                                     "ov_memo", "ov_quiet", "ov_single", "ov_tab", "ov_tab2", "ov_typed", "ov_wild*",
                                     "pm_area", "regglo", "s_old", "sets", "tv_new", "tv_old", "v_a", "v_b", "wmember"])
                expect("real R: a call with two names, format first_found and select: both names map to it, each with the "
                       "other as its fallback, optional",
                       one("ov_land") == [{"function": "landUse", "file": RD, "line": at(RD, '"ov_land"'),
                                           "names_in_call": ["ov_land", "ov32_land"], "format": '"first_found"',
                                           "select": 'list(type = "level")', "optional": True}]
                       and one("ov32_land") == [dict(one("ov_land")[0])])
                expect("real R: gdx2::readGDX with c() of names and react silent",
                       one("f_area") == [{"function": "landUse", "file": RD, "line": at(RD, "pm_area"),
                                          "names_in_call": ["pm_area", "f_area"], "react": '"silent"', "optional": True}])
                expect("real R: a name held in a variable and a for loop over names resolve, with the line that gives them",
                       one("v_b") == [{"function": "localVar", "file": RD, "line": at(RD, "readGDX(gdx, v,"),
                                       "names_in_call": ["v_a", "v_b"], "format": '"first_found"', "optional": True,
                                       "via": f"variable `v` (the assignment at line {at(RD, 'v <- c(')})"}]
                       and one("l_2") == [{"function": "looped", "file": RD, "line": at(RD, "for (s in"),
                                           "names_in_call": ["l_2"], "optional": False,
                                           "via": f"variable `s` (the for loop at line {at(RD, 'for (s in')})",
                                           "alternatives": [{"name": "l_1", "line": at(RD, "for (s in"),
                                                             "via": f"variable `s` (the for loop at line {at(RD, 'for (s in')})"}]}])
                expect("real R: an argument's default, and the name a caller passes for it (with the readGDX line it "
                       "reaches); the default is not charged to that caller",
                       one("kall") == [{"function": "withDefault", "file": RD, "line": at(RD, "products <- readGDX"),
                                        "names_in_call": ["kall"], "optional": False, "default_of": "products",
                                        "via": "the default of argument `products` of withDefault()"}]
                       and one("kcr") == [{"function": "reportLand", "file": RP, "line": at(RP, '"kcr"'),
                                           "names_in_call": ["kcr"], "optional": False,
                                           "via": f"passed as argument `products` of withDefault() at {RP}:{at(RP, chr(34) + 'kcr')}",
                                           "read_at": {"function": "withDefault", "file": RD, "line": at(RD, "products <- readGDX")}}])
                expect("real R: a helper's argument, passed a name by a caller, and a local function's argument",
                       one("ov_cost") == [{"function": "reportLand", "file": RP, "line": at(RP, '"ov_cost"'),
                                           "names_in_call": ["ov_cost"], "react": '"quiet"', "optional": True,
                                           "via": f"passed as argument `symbol` of helper() at {RP}:{at(RP, chr(34) + 'ov_cost')}",
                                           "read_at": {"function": "helper", "file": RD, "line": at(RD, "readGDX(gdx, symbol")}}]
                       and one("ov_local") == [{"function": "reportLand", "file": RP, "line": at(RP, '"ov_local"'),
                                                "names_in_call": ["ov_local"], "optional": False,
                                                "via": "passed as argument `nm` of local function tmp() in reportLand() at "
                                                       f"{RP}:{at(RP, chr(34) + 'ov_local')}",
                                                "read_at": {"function": "reportLand", "file": RP, "line": at(RP, "tmp <- function"),
                                                            "in_local_function": "tmp"}}])
                expect("real R: a function wrapped in memoise() is found and reads its symbol",
                       one("ov_memo") == [{"function": "cached", "file": "R/memo.R", "line": 1, "names_in_call": ["ov_memo"],
                                           "optional": False}] and F["cached"]["wrapped_by"] == "memoise")
                expect("real R: the unresolved reads and calls, exactly: a function named by a variable built by paste0 "
                       "for do.call(), by an ifelse() for an argument called by get(), and a local function's name passed "
                       "to another function's get() (dynamic dispatch), a variable built by paste0, a name built in the "
                       "call, a caller's variable with no value, an argument nobody in the package passes",
                       [(u["function"], u["file"], u["line"], u["category"]) for u in P["unresolved"]]
                       == [("dyn", RC, at(RC, "do.call(g,"), "dynamic dispatch"),
                           ("objWeights", RM, at(RM, "ifelse("), "dynamic dispatch"),
                           ("localWeight", RM, at(RM, 'weight = "lw"'), "dynamic dispatch"),
                           ("built", RD, at(RD, "readGDX(gdx, name)"), "variable assigned from an expression"),
                           ("built", RD, at(RD, 'paste0("q"'), "built at run time"),
                           ("reportLand", RP, at(RP, "name2"), "variable without a value in the function"),
                           ("notCalled", RP, at(RP, "notCalled"), "argument without a caller in magpie4")]
                       and P["counts"]["unresolved"] == 7
                       and P["counts"]["unresolved_by_category"]["dynamic dispatch"] == 3)
                expect("real R: the function map: report* and exported marked, calls by name and in strings (the local "
                       "function and the string that names no function left out), callers, direct and transitive reads; "
                       "a default a call overrides is not reached",
                       F["reportLand"]["report"] and F["reportLand"]["exported"] and not F["getReport"]["report"]
                       and F["getReport"]["exported"] and F["landUse"]["exported"] and not F["helper"]["exported"]
                       and F["reportLand"]["calls"] == [{"to": "landUse", "line": 2, "via": "call"},
                                                        {"to": "helper", "line": 3, "via": "call"},
                                                        {"to": "helper", "line": 4, "via": "call"},
                                                        {"to": "withDefault", "line": 5, "via": "call"}]
                       and F["getReport"]["calls"] == [{"to": "tryList", "line": at(RP, "tryList("), "via": "call"},
                                                       {"to": "reportLand", "line": at(RP, "tryList("), "via": "string"}]
                       and F["reportLand"]["called_by"] == ["getReport"] and F["reportLand"]["reads"] == []
                       and F["reportLand"]["reads_at_calls_to_helpers"] == ["kcr", "ov_cost", "ov_local"]
                       and F["getReport"]["reads_through_calls"] == F["reportLand"]["reads_through_calls"]
                       == ["f_area", "kcr", "ov32_land", "ov_cost", "ov_land", "ov_local", "pm_area"]
                       and F["withDefault"]["reads_by_argument_default"] == {"products": ["kall"]}
                       and F["withDefault"]["reads_through_calls"] == ["kall"])
                expect("real R: the run-folder reads: dirname() of the GDX path with the file it names and who takes the "
                       "path, and the readers traced to the run folder, one through a variable",
                       [(p["line"], p["files"], p["taken_by"]) for p in P["run_folder_reads"]["paths"]]
                       == [(at(RP, "clustermap"), ["clustermap.rds"], {"kind": "reader", "name": "readRDS"}),
                           (at(RP, "config.yml"), ["config.yml"], {"kind": "assign", "name": "f"})]
                       and [(r["reader"], r["line"], r["source"], r.get("via_variable")) for r in P["run_folder_reads"]["file_readers"]]
                       == [("readRDS", at(RP, "clustermap"), "run folder", None), ("loadConfig", at(RP, "loadConfig"), "run folder", "f")])
                expect("real R: the counts (a name reached only through a set guard is not counted as a symbol)",
                       {k: P["counts"][k] for k in ("files", "functions", "report_functions", "exported_functions",
                                                    "readGDX_calls", "symbols", "names_maybe_set_members",
                                                    "read_entries_maybe_set_members", "read_entries_with_alternatives")}
                       == {"files": 6, "functions": 37, "report_functions": 3, "exported_functions": 3, "readGDX_calls": 38,
                           "symbols": 37, "names_maybe_set_members": 5, "read_entries_maybe_set_members": 6,
                           "read_entries_with_alternatives": 4}
                       and {k: P["counts"][k] for k in ("names_infeasible", "read_entries_infeasible", "not_names",
                                                        "calls_conditional", "calls_to_local_functions")}
                       == {"names_infeasible": 4, "read_entries_infeasible": 4, "not_names": 2, "calls_conditional": 3,
                           "calls_to_local_functions": 2}
                       and P["counts"]["symbols"] + P["counts"]["names_maybe_set_members"] + P["counts"]["names_infeasible"]
                       == len(S)
                       and P["counts"]["calls"]["dispatch by name"] == 4 and P["counts"]["dispatch_sites"] == 5
                       and "(and 5 names that may be set elements and 4 names read only in a branch their value cannot "
                       "take, not counted)" in m4_words(built_real)
                       and "; 2 arguments given an object where a function name could be (no call by name; listed apart, "
                       "not unresolved)" in m4_words(built_real))
                guard_line = at(RC, "if (!all(products")
                guard_cond = [{"condition": '!all(products %in% readGDX(gdx, "kset"))', "line": guard_line, "branch": "if",
                               "file": RC}]

                def guard_ok(Q):                          # a guarded read, its name passed by a caller
                    return ([{k: v for k, v in r.items() if v is not None} for r in Q["symbols"].get("maiz", [])]
                            == [{"function": "usesGuard", "file": RC, "line": at(RC, '"maiz"'), "names_in_call": ["maiz"],
                                 "optional": False, "via": f"passed as argument `products` of guarded() at {RC}:{at(RC, chr(34) + 'maiz')}",
                                 "conditional": True, "conditions": guard_cond, "maybe_set_members": True,
                                 "read_at": {"function": "guarded", "file": RC, "line": guard_line}}]
                            and Q["functions"]["usesGuard"]["reads_through_calls"] == ["kset"]
                            and Q["functions"]["usesGuard"]["maybe_set_members_through_calls"] == ["maiz"])

                def cond_ok(Q):                           # a read in nested if/else branches its default cannot take
                    iso = {"condition": 'level == "iso"', "line": at(RC, 'level == "iso"'), "branch": "if", "file": RC}
                    return ([{k: v for k, v in r.items() if v is not None} for r in Q["symbols"].get("regglo", [])]
                            == [{"function": "regLevels", "file": RC, "line": at(RC, "readGDX(gdx, level)"),
                                 "names_in_call": ["regglo"], "optional": False,
                                 "via": "the default of argument `level` of regLevels()", "conditional": True,
                                 "conditions": [iso,
                                                {"condition": 'level == "regglo"', "line": at(RC, 'if (level == "regglo")'),
                                                 "branch": "else", "file": RC}], "default_of": "level",
                                 "infeasible": dict(iso, argument="level", value="regglo")}]
                            and "regglo" not in Q["functions"]["regLevels"]["reads_through_calls"]
                            and "regglo" not in Q["functions"]["regLevels"]["reads_by_argument_default"].get("level", []))

                def infeasible_ok(Q):                     # the else branch of ==, %in%, a caller's literal
                    def inf(sym):
                        return [r.get("infeasible") for r in Q["symbols"].get(sym, [])]
                    return (inf("glo") == [{"argument": "level", "value": "glo", "condition": 'level == "glo"',
                                            "line": at(RM, 'if (level == "glo")'), "branch": "else", "file": RM}]
                            and inf("a1") == [{"argument": "type", "value": "a1", "condition": 'type %in% c("b1", "b2")',
                                               "line": at(RM, "type %in%"), "branch": "if", "file": RM}]
                            and inf("c1") == [{"argument": "type", "value": "c1", "condition": 'type %in% c("b1", "b2")',
                                               "line": at(RM, "type %in%"), "branch": "if", "file": RM}]
                            and inf("b1") == [None] and inf("ov_glo") == [None]
                            and Q["functions"]["callsLvl"]["reads_at_calls_to_helpers"] == ["b1"]
                            and Q["functions"]["callsLvl"]["reads_through_calls"] == ["b1"]
                            and Q["counts"]["names_infeasible"] == 4 and "glo" not in Q["functions"]["elseLvl"]["reads_through_calls"])

                def polarity_ok(Q):                       # the guard's polarity, and a wrapped read under it
                    def maybe(sym):
                        return [bool(r.get("maybe_set_members")) for r in Q["symbols"].get(sym, [])]
                    return (maybe("kw") == [True] and maybe("wmember") == [True] and maybe("kn") == [True]
                            and maybe("ke") == [True] and maybe("kp") == [False]
                            and Q["functions"]["usesWrapped"]["maybe_set_members_through_calls"] == ["wmember"])

                def wrapper_ok(Q):
                    return [bool(r.get("maybe_set_members")) for r in Q["symbols"].get("kw", [])] == [True]

                def two_vars_ok(Q):                       # two variables in one call are fallbacks, not alternatives
                    rows = [{k: v for k, v in r.items() if v is not None} for r in Q["symbols"].get("tv_new", [])]
                    return rows == [{"function": "twoVars", "file": RM, "line": at(RM, "readGDX(gdx, v1, v2"),
                                     "names_in_call": ["tv_new", "tv_old"], "format": '"first_found"', "optional": True,
                                     "via": f"variable `v1` (the assignment at line {at(RM, 'v1 <- ')})"}]

                def optional_ok(Q):                       # gdx2 0.6.0: first_found never warns or stops on a plain name
                    return ([(r["optional"], r.get("format")) for r in Q["symbols"].get("ov_single", [])]
                            == [(True, '"first_found"')]
                            and [r["optional"] for r in Q["symbols"].get("ov_f", [])] == [True]
                            and [r["optional"] for r in Q["symbols"].get("ov_wild*", [])] == [False]
                            and [r["optional"] for r in Q["symbols"].get("ov_typed", [])] == [False])

                def objects_ok(Q):                        # an object for a weight is no call by name
                    return ([(u["function"], u["line"], u["argument"], u["callee"], u["value"], u["category"])
                             for u in Q["not_names"]]
                            == [("usesAggr", at(RC, "a * 2"), "weight", "aggr()", "a * 2", m4_product.NOT_A_NAME),
                                ("objWeights", at(RM, 'land[, , "crop"]'), "weight", "aggr()", 'land[, , "crop"]',
                                 m4_product.NOT_A_NAME)]
                            and not any(u["line"] in (at(RC, "a * 2"),) and u["file"] == RC for u in Q["unresolved"])
                            and Q["counts"]["not_names"] == 2)

                def cond_dispatch_ok(Q):                  # a dispatch edge carries its call site's branches
                    return ([(c["to"], c["via"], c.get("conditional")) for c in Q["functions"]["condDispatch"]["calls"]]
                            == [("aggr", "call", True), ("cached", "dispatch by name", True),
                                ("looped", "dispatch by name", True)]
                            and all(not c.get("conditional") for c in Q["functions"]["usesAggr"]["calls"]))

                def local_weight_ok(Q):                   # a local function's name passed to another function's get()
                    u = [x for x in Q["unresolved"] if x["function"] == "localWeight"]
                    return (len(u) == 1 and u[0]["category"] == "dynamic dispatch"
                            and u[0]["reason"].startswith(f'"lw" names local function lw() of localWeight() ({RM}:{at(RM, "lw <- function")})')
                            and Q["counts"]["calls_to_local_functions"] == 2)

                def getreport_ok(Q):                      # a caller whose name starts with getReport makes a report function
                    return Q["functions"]["reportOnlyIso"]["report"] and Q["functions"]["reportOnlyIso"]["called_by"] == ["getReportIso"]

                def dispatch_ok(Q):                       # a function named by a string for an argument called by get()
                    return (Q["functions"]["usesAggr"]["calls"]
                            == [{"to": "aggr", "line": at(RC, '"landUse"'), "via": "call"},
                                {"to": "landUse", "line": at(RC, '"landUse"'), "via": "dispatch by name",
                                 "through": f"called by name through argument `weight` of aggr() (get() at {RC}:{at(RC, 'get(weight')})"},
                                {"to": "cached", "line": at(RC, '"cached"'), "via": "dispatch by name",
                                 "through": f"called by name by do.call() at {RC}:{at(RC, chr(34) + 'cached')}"},
                                {"to": "aggr", "line": at(RC, "a * 2"), "via": "call"}]
                            and Q["functions"]["usesAggr"]["reads_through_calls"]
                            == ["f_area", "ov32_land", "ov_land", "ov_memo", "pm_area"]
                            and "usesAggr" in Q["functions"]["landUse"]["called_by"])
                expect("real R: a read under a set guard (v <- readGDX(gdx, v) under if (!all(v %in% ...))): the name a "
                       "caller passes is marked maybe_set_members and conditional with the guard's text, listed apart in "
                       "the caller's functions entry, and not counted as a symbol; the set read in the guard is unconditional, the "
                       "default read under it conditional and marked",
                       guard_ok(P) and "maiz" not in F["usesGuard"]["reads_through_calls"]
                       and [(r.get("conditional"), r.get("maybe_set_members"), r.get("default_of")) for r in S["kset"]]
                       == [(None, None, None), (True, True, "products")])
                expect("real R: a read in an else-if branch: conditional, both conditions innermost first, with branch; "
                       "the default it names is ruled out by the if branch (level == \"iso\" for \"regglo\"): infeasible, "
                       "with that condition, and in no list of the function",
                       cond_ok(P))
                expect("real R: infeasible: the else branch of level == \"glo\" for the default \"glo\", type %in% c(...) "
                       "for a default not in it, and a caller's literal not in it; a caller's literal in it is read; "
                       "infeasible names are not counted and in no function's list",
                       infeasible_ok(P))
                expect("real R: set guards by polarity: !all(v %in% ...), !(v %in% ...), the else branch of all(v %in% ...) "
                       "and a read wrapped in try() mark maybe_set_members; all(v %in% ...) in its if branch does not",
                       polarity_ok(P) and wrapper_ok(P))
                expect("real R: two variables in one readGDX call are names given together (fallbacks), not alternatives",
                       two_vars_ok(P))
                expect("real R: a call or an indexing expression passed for an argument called by get() is an object, "
                       "listed in not_names, not unresolved; an ifelse() stays unresolved",
                       objects_ok(P))
                expect("real R: dispatch edges carry their call site's branches (calls[].conditional)", cond_dispatch_ok(P))
                expect("real R: a local function's name passed to another function's get() is unresolved, with the "
                       "reason (that get() does not see it); do.call() of a local function in the same function is a "
                       "call to it", local_weight_ok(P))
                expect("real R: a report<Topic> function called only by a function whose name starts with getReport "
                       "(getReportIso) is a report function", getreport_ok(P))
                expect("real R: how_to_read defines every field name in the product (in backticks), and the check sees "
                       "a missing one", m4_product.undefined_keys(P) == []
                       and m4_product.undefined_keys(dict(P, how_to_read=P["how_to_read"][:-1])) != [])
                expect("real R: values from different assignments (if branches) and for-loop elements are alternatives, "
                       "not fallbacks: names_in_call holds the one value, alternatives the others with their lines",
                       one("ov_a") == [{"function": "branchy", "file": RC, "line": at(RC, "readGDX(gdx, var"),
                                        "names_in_call": ["ov_a"], "format": '"first_found"', "optional": True,
                                        "via": f"variable `var` (the assignment at line {at(RC, 'var <- ' + chr(34) + 'ov_a')})",
                                        "alternatives": [{"name": "ov_b", "line": at(RC, "var <- " + chr(34) + "ov_b"),
                                                          "via": f"variable `var` (the assignment at line {at(RC, 'var <- ' + chr(34) + 'ov_b')})"}]}])
                expect("real R: optional: a single name with format first_found (or \"f\") is optional, as gdx2 0.6.0 "
                       "neither warns nor stops then; a wildcard or a type argument makes it not; react silent makes it "
                       "so; an old-gdx argument (types) goes into ... and is a name, marked passed_as",
                       optional_ok(P)
                       and one("ov_single") == [{"function": "single", "file": RC, "line": at(RC, '"ov_single"'),
                                                 "names_in_call": ["ov_single"], "format": '"first_found"', "optional": True}]
                       and one("ov_quiet") == [{"function": "single", "file": RC, "line": at(RC, '"ov_quiet"'),
                                                "names_in_call": ["ov_quiet"], "format": '"first_found"', "react": '"silent"',
                                                "optional": True}]
                       and one("sets") == [{"function": "single", "file": RC, "line": at(RC, '"s_old"'),
                                            "names_in_call": ["s_old", "sets"], "optional": False, "passed_as": "types"}])
                expect("real R: dispatch by name: a string passed for an argument the callee calls through get(), and a "
                       "string given to do.call(), are call edges, and the caller reaches the callee's symbols",
                       dispatch_ok(P))
                expect("real R: report functions: report<Topic>, exported or uncalled; a helper that only a non-report "
                       "function calls (as tryReport() calls reportError()) is not one",
                       F["reportLand"]["report"] and F["reportOrphan"]["report"] and not F["reportOops"]["report"])
                expect("real R: a tab-indented file: its calls read back at R's columns (a tab reaches the next multiple "
                       "of 8), a condition's text included",
                       one("ov_tab") == [{"function": "tabbed", "file": RT, "line": 2, "names_in_call": ["ov_tab"],
                                          "optional": False}]
                       and one("ov_tab2") == [{"function": "tabbed", "file": RT, "line": 4, "names_in_call": ["ov_tab2"],
                                               "optional": False, "conditional": True,
                                               "conditions": [{"condition": "TRUE", "line": 3, "branch": "if", "file": RT}]}]
                       and not any(u["category"] == "readGDX not called by name" for u in P["unresolved"]))
                md = (m4real / "gdx_readers.md").read_text(encoding="utf-8")

                def md_ok(text):                          # the branches and the infeasible mark, in words
                    return ("(in the if branch of `TRUE`)" in text and "(if if" not in text
                            and '(infeasible: `level` is "regglo" here, which the if branch of `level == "iso"` at line '
                            f'{at(RC, "level == " + chr(34) + "iso")} rules out)' in text
                            and "argument `weight` of aggr(): `a * 2`" in text)
                expect("real R: the .md view says what built it, names each branch and the infeasible mark in words, and "
                       "lists the objects apart",
                       f"Generated by gen/status.py (generator {m4_product.GENERATOR_VERSION})" in md
                       and P["generator"]["built_by"] == "gen/status.py" and md_ok(md))
                # mutation: the same raw facts without the set guards, the conditions and the dispatch sites must turn
                # the three checks above red (they test the analysis, not a constant)
                rcwd = td / "m4-rcwd"
                rcwd.mkdir()
                rawf = rcwd / "raw.json"
                rr = subprocess.run([real_r, "--vanilla", str(M4_EXTRACT), "--clone", str(m4clone), "--out", str(rawf)],
                                    cwd=rcwd, env=dict(rr_env, TMPDIR=str(rcwd)), capture_output=True, text=True, timeout=120)
                raw_ok = json.loads(rawf.read_text(encoding="utf-8")) if rr.returncode == 0 else {}
                raw_mut = json.loads(json.dumps(raw_ok))
                for g in raw_mut.get("gdx_calls") or []:
                    g.pop("set_guard", None)
                    g["conditions"] = []
                raw_mut["dispatch"] = []
                src0 = {"package": "magpie4"}
                Q_ok = m4_product.build(raw_ok, src0, {"version": m4_product.GENERATOR_VERSION}) if raw_ok else None
                Q_mut = m4_product.build(raw_mut, src0, {"version": m4_product.GENERATOR_VERSION}) if raw_ok else None
                hand = td / "m4-hand"
                m4_product.main(["--raw", str(rawf), "--out", str(hand)]) if raw_ok else None
                expect("real R: mutation check: the raw facts as extracted pass the guard, condition and dispatch checks; "
                       "with the set guards, conditions and dispatch sites removed each turns red; built by hand, the .md "
                       "view says so" + ("" if raw_ok else f" (extract.R: exit {rr.returncode}: {rr.stderr.strip()[-200:]})"),
                       raw_ok and guard_ok(Q_ok) and cond_ok(Q_ok) and dispatch_ok(Q_ok)
                       and not guard_ok(Q_mut) and not cond_ok(Q_mut) and not dispatch_ok(Q_mut)
                       and "Generated by gen/magpie4_index/gdx_readers.py, by hand" in (hand / "gdx_readers.md").read_text())
                # mutants of the generator: each must turn its check red (the check tests the code, not a constant)
                gen0 = {"version": m4_product.GENERATOR_VERSION}
                py_src = Path(m4_product.__file__).read_text(encoding="utf-8")
                r_src = M4_EXTRACT.read_text(encoding="utf-8")

                def py_killed(subs, check):
                    mut = py_src
                    for old, new in subs:
                        if mut.count(old) != 1:
                            return f"not planted: {old[:40]!r}"
                        mut = mut.replace(old, new)
                    mod = types.ModuleType("gdx_readers_mutant")
                    exec(compile(mut, "gdx_readers.py (mutant)", "exec"), mod.__dict__)
                    try:
                        Q = mod.build(raw_ok, src0, gen0)
                        return not check(Q, mod)
                    except Exception as err:               # a crash is not a kill: the check must see the change
                        return f"crashed: {type(err).__name__}: {err}"

                def r_killed(tag, old, new, check):
                    if r_src.count(old) != 1:
                        return f"not planted: {old[:40]!r}"
                    mf, mo_raw = rcwd / f"extract_{tag}.R", rcwd / f"raw_{tag}.json"
                    mf.write_text(r_src.replace(old, new), encoding="utf-8")
                    r = subprocess.run([real_r, "--vanilla", str(mf), "--clone", str(m4clone), "--out", str(mo_raw)],
                                       cwd=rcwd, env=dict(rr_env, TMPDIR=str(rcwd)), capture_output=True, text=True,
                                       timeout=120)
                    if r.returncode != 0:
                        return f"extract.R mutant failed: {r.stderr.strip()[-200:]}"
                    return not check(m4_product.build(json.loads(mo_raw.read_text(encoding="utf-8")), src0, gen0), m4_product)
                Q_ok2 = m4_product.build(raw_ok, src0, gen0) if raw_ok else None
                md_old = "b += \" (in the \" + \"; the \".join(f\"{x['branch']} branch of"
                md_new = "b += \" (if \" + \"; \".join(f\"{x['branch']} of"
                mutants = {
                    "optional: first_found counts only with several names": (py_killed, [(
                        'optional = (react in OPTIONAL_REACT) or (fmt in FIRST_FOUND and "type" not in opts',
                        'optional = (react in OPTIONAL_REACT) or (fmt in FIRST_FOUND and len(in_call) > 1 and "type" not in opts')],
                        lambda Q, m: optional_ok(Q)),
                    "infeasible: never marked": (py_killed, [(
                        'if not holds:\n                    x["infeasible"]', 'if False:\n                    x["infeasible"]')],
                        lambda Q, m: infeasible_ok(Q) or cond_ok(Q)),
                    "infeasible: still in the closures": (py_killed, [(
                        'if fn is None or r.get("infeasible"):', 'if fn is None:')],
                        lambda Q, m: cond_ok(Q) and infeasible_ok(Q)),
                    "two variables in one call: alternatives": (py_killed, [
                        ('if m["gid"] == "call" or m.get("arg", 0) != arg or m["gid"] == n["gid"]]',
                         'if m["gid"] == "call" or m["gid"] == n["gid"]]'),
                        ('if m["gid"] != "call" and m.get("arg", 0) == arg and m["gid"] != n["gid"]]',
                         'if m["gid"] != "call" and m["gid"] != n["gid"]]')], lambda Q, m: two_vars_ok(Q)),
                    "objects: a call for a weight is unresolved": (py_killed, [(
                        'return arg.get("kind") == "expression" and bool(arg.get("fn"))',
                        'return False and bool(arg.get("fn"))')], lambda Q, m: objects_ok(Q)),
                    "dispatch edges: no conditions": (py_killed, [(
                        '"conditions": list(conditions)}\n        self.edges.append(e)',
                        '"conditions": []}\n        self.edges.append(e)')], lambda Q, m: cond_dispatch_ok(Q)),
                    "local function weight: dropped silently": (py_killed, [(
                        'local = self._local_scope(scope, target) if target not in self.defs else None', 'local = None')],
                        lambda Q, m: local_weight_ok(Q)),
                    "getReport: the whole name, not a prefix": (py_killed, [(
                        'GETREPORT = re.compile(r"^getReport")', 'GETREPORT = re.compile(r"^getReport$")')],
                        lambda Q, m: getreport_ok(Q)),
                    "the .md view: (if if of ...)": (py_killed, [(md_old, md_new)], lambda Q, m: md_ok(m.render_md(Q))),
                }
                r_mutants = {
                    "guard polarity ignored": (
                        "pol", 'set_guarded <- function(e, v, branch) not_member(e, v, branch == "else")',
                        'set_guarded <- function(e, v, branch) "%in%" %in% all.names(e) && v %in% all.vars(e)',
                        lambda Q, m: polarity_ok(Q)),
                    "no wrappers": ("wrap", 'WRAPPERS <- c("try", "suppressWarnings", "suppressMessages", "invisible", "(")',
                                    'WRAPPERS <- character(0)', lambda Q, m: wrapper_ok(Q)),
                    "no condition tests": ("test", "test = cond_test(reparse(ex[1])))", "test = NULL)",
                                           lambda Q, m: infeasible_ok(Q) or cond_ok(Q)),
                }
                kills = {k: (f(subs, chk) if raw_ok else "no raw facts") for k, (f, subs, chk) in mutants.items()}
                kills.update({k: (r_killed(tag, o, n, chk) if raw_ok else "no raw facts")
                              for k, (tag, o, n, chk) in r_mutants.items()})
                passes = bool(raw_ok) and all(chk(Q_ok2, m4_product) for _f, _s, chk in mutants.values()) \
                    and all(chk(Q_ok2, m4_product) for *_x, chk in r_mutants.values())
                expect("real R: mutants of the generator (optional, infeasible, two variables, objects, dispatch "
                       "conditions, local weights, getReport prefix, the .md wording, guard polarity, wrappers, condition "
                       "tests): the unmutated product passes every check and each mutant turns its check red"
                       + ("" if all(v is True for v in kills.values()) else
                          f" (not killed: {[(k, v) for k, v in kills.items() if v is not True]})"),
                       passes and all(v is True for v in kills.values()))
                (m4clone / "R" / "bad.R").write_text("broken <- function( {\n", encoding="utf-8")
                pe = ensure_m4_index(root, m4clone, m4real, env=rr_env)
                (m4clone / "R" / "bad.R").unlink()
                expect("real R: a file R cannot parse: built, partial, the file named on the line and in the product",
                       pe["state"] == "built" and ", partial: 1 file(s) R could not parse: R/bad.R" in m4_words(pe)
                       and json.loads((m4real / "gdx_readers.json").read_text())["parse_errors"][0]["file"] == "R/bad.R")
                shutil.rmtree(m4clone / "R")
                (m4clone / "R").mkdir()
                (m4clone / "R" / "x.R").write_text("x <- 1\n", encoding="utf-8")
                em = ensure_m4_index(root, m4clone, m4real, env=rr_env)
                expect("real R: a clone with no function (an empty build): FAILED, nothing left",
                       em["state"] == "failed" and em["detail"] == "it came out empty (no function definitions found)"
                       and not m4real.exists())
            subprocess.run(g_m[:3] + ["checkout", "-q", "--", "."], capture_output=True)
            mode("ok")

            # ---- the agent's own commit ----
            ga = td / "agent-git"
            ga.mkdir()
            (ga / "README.md").write_text("agent\n", encoding="utf-8")
            g_a = ["git", "-C", str(ga), "-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "commit.gpgsign=false"]
            subprocess.run(g_a[:3] + ["init", "-q"], check=True, capture_output=True)
            subprocess.run(g_a + ["checkout", "-qb", "topic"], check=True, capture_output=True)
            subprocess.run(g_a + ["add", "-A"], check=True, capture_output=True)
            subprocess.run(g_a + ["commit", "-qm", "a1"], check=True, capture_output=True)
            a_sha = subprocess.run(g_a[:3] + ["rev-parse", "--short=9", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
            a_date = subprocess.run(g_a[:3] + ["log", "-1", "--format=%cs"], check=True, capture_output=True, text=True).stdout.strip()
            clean_line = agent_line(ga)
            (ga / "README.md").write_text("agent, edited\n", encoding="utf-8")
            dirty_line = agent_line(ga)
            expect("the agent line in a git checkout: its own short commit, branch and commit date; 'uncommitted "
                   "changes' only when its tree has some",
                   clean_line == f"{a_sha} on topic, committed {a_date}" and re.fullmatch(r"\d{4}-\d\d-\d\d", a_date)
                   and dirty_line == clean_line + ", uncommitted changes")
            export = ga / "export"                            # a copy without its own .git, inside another repository
            export.mkdir()
            loose = td / "export-loose"                        # and one outside any repository
            loose.mkdir()
            expect("the agent line in a copy without .git says 'no git: commit unknown', also inside another repository",
                   agent_line(export) == "no git: commit unknown" and agent_line(loose) == "no git: commit unknown")
            (ga / "README.md").write_text("agent\n", encoding="utf-8")
            subprocess.run(g_a + ["checkout", "-q", "--detach"], check=True, capture_output=True)
            detached = agent_line(ga)
            subprocess.run(g_a + ["checkout", "-q", "topic"], check=True, capture_output=True)
            (ga / "README.md").write_text("agent, edited\n", encoding="utf-8")
            empty = td / "agent-empty"
            empty.mkdir()
            subprocess.run(["git", "-C", str(empty), "init", "-q"], check=True, capture_output=True)
            expect("the agent line on a detached HEAD says 'detached at', and in a repository without a commit says so",
                   detached == f"detached at {a_sha}, committed {a_date}"
                   and agent_line(empty) == "git repository with no commit yet")
            text, rc, _ = rep(root, out, cache, build=False, notes_store=ns2, agent_repo=ga)
            text2, _, _ = rep(root, out, cache, build=False, notes_store=ns2, agent_repo=loose)
            expect("the report carries the agent line second, in a git and a no-git fixture",
                   text.splitlines()[1] == "agent    " + dirty_line and text2.splitlines()[1] == "agent    no git: commit unknown")
        finally:
            globals()["M4_INDEX"], globals()["M4_CLONE"] = saved_m4
            tempfile.tempdir = saved_tempdir
            if saved_home is None:
                os.environ.pop("HOME", None)
            else:
                os.environ["HOME"] = saved_home
            if saved_env is not None:
                os.environ[notes_tool.ENV] = saved_env
    # the old-layout check, now run by this command (`layout_check`, `--layout DIR`), and the hub's tree-only fallback
    # line for a folder without gen/status.py. In a partial (blob:none) agent clone checked out at an old-layout commit
    # whose `main` (new layout) has no file contents stored: offline both print `old-checkout`, and online they fetch
    # nothing (they read trees only). Then every state on fixtures: switch (old layout; a stopped rebase of an
    # old-layout branch), unfinished (an autostash entry on top; conflicts outside a rebase or merge), skipped (GIT_DIR,
    # a copy inside another repository, the model root), clean; and the report: a layout line only when not clean, and
    # nothing else checked on switch or old-checkout
    hub = (REPO / "AGENT.md").read_text(encoding="utf-8")
    fb = [b for b in re.findall(r"```bash\n(.*?)\n```", hub, re.S) if "refs/heads/main:gen/status.py" in b]
    lay: dict = {}
    genv = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "t",
            "GIT_AUTHOR_EMAIL": "t@example.org", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.org",
            "GIT_EDITOR": "true"}
    for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_NO_LAZY_FETCH", "GIT_ALLOW_PROTOCOL"):
        genv.pop(k, None)

    def lcli(d: Path, extra: dict | None = None) -> str:
        return subprocess.run([sys.executable, str(HERE), "--layout", str(d)], capture_output=True, text=True,
                              env={**genv, **(extra or {})}).stdout.strip()

    def lfb(d: Path, extra: dict | None = None, cwd: Path | None = None) -> list[str]:
        """The hub's line in the agent folder `d`, or in the model root `cwd` that holds it."""
        return [subprocess.run([s, "-c", fb[0]], cwd=cwd or d, capture_output=True, text=True,
                               env={**genv, **(extra or {})}).stdout.strip()
                for s in ("bash", "zsh") if shutil.which(s)] if len(fb) == 1 else ["no fallback line in the hub"]
    with tempfile.TemporaryDirectory() as ltd:
        lt = Path(ltd)
        src, part = lt / "agent-src", lt / "agent-part"

        def lg(repo, *args, ok=True):
            r = subprocess.run(["git", "-C", str(repo), "-c", "commit.gpgsign=false", *args], capture_output=True,
                               text=True, env=genv)
            if ok and r.returncode:
                raise subprocess.CalledProcessError(r.returncode, args, r.stdout, r.stderr)
            return r.stdout.strip()

        def lmissing():
            out = subprocess.run(["git", "-C", str(part), "rev-list", "--objects", "--missing=print", "--all"],
                                 capture_output=True, text=True,
                                 env={**genv, "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": "none"}).stdout
            return sum(1 for x in out.splitlines() if x.startswith("?"))
        try:
            (src / "core_docs").mkdir(parents=True)
            (src / "core_docs" / "a.md").write_text("old layout\n", encoding="utf-8")
            (src / "AGENT.md").write_text("old hub\n", encoding="utf-8")
            subprocess.run(["git", "init", "-q", "-b", "main", str(src)], check=True, capture_output=True, env=genv)
            lg(src, "config", "uploadpack.allowFilter", "true")
            lg(src, "add", "-A")
            lg(src, "commit", "-qm", "old layout")
            old = lg(src, "rev-parse", "HEAD")
            lg(src, "rm", "-rq", "core_docs")
            (src / "gen").mkdir()
            (src / "gen" / "status.py").write_text("# new layout\n", encoding="utf-8")
            (src / "AGENT.md").write_text("new hub\n", encoding="utf-8")
            lg(src, "add", "-A")
            lg(src, "commit", "-qm", "new layout")
            new = lg(src, "rev-parse", "HEAD")
            subprocess.run(["git", "clone", "-q", "--no-checkout", "--filter=blob:none", src.as_uri(), str(part)],
                           check=True, capture_output=True, env=genv)
            lg(part, "checkout", "-q", "--detach", old)
            lay["missing0"] = lmissing()
            src.rename(lt / "away")
            lay["offline"] = [lcli(part)] + lfb(part)
            (lt / "away").rename(src)
            lay["online"] = [lcli(part)] + lfb(part)
            lay["missing1"] = lmissing()
            # an old-layout folder whose main is old too (a clone from before the release): switch, by both
            o1 = lt / "o1"
            subprocess.run(["git", "clone", "-q", src.as_uri(), str(o1)], check=True, capture_output=True, env=genv)
            lg(o1, "reset", "-q", "--hard", old)
            lay["old"] = [lcli(o1)] + lfb(o1)
            mr = lt / "mr"                               # the same folder as magpie-agent/ in a model root: run from there
            shutil.copytree(o1, mr / "magpie-agent", symlinks=True)
            (mr / "main.gms").write_text("* m\n", encoding="utf-8")
            lay["old_from_root"] = lfb(mr / "magpie-agent", cwd=mr)
            (o1 / "gen").mkdir()
            (o1 / "gen" / "status.py").write_text("an untracked file of the user's\n", encoding="utf-8")
            lay["old_untracked"] = lcli(o1)              # gen/status.py on disk, HEAD old: still switch
            # a stopped rebase of an old-layout branch onto the new layout: HEAD new, orig-head old
            (o1 / "gen" / "status.py").unlink()
            (o1 / "gen").rmdir()
            (o1 / "AGENT.md").write_text("old hub\nmy line\n", encoding="utf-8")
            lg(o1, "commit", "-qam", "my hub edit")
            lg(o1, "rebase", new, ok=False)
            lay["rebase"] = lcli(o1)
            # a new-layout clone: clean; an autostash entry on top: unfinished; conflicts with no rebase: unfinished
            n1 = lt / "n1"
            subprocess.run(["git", "clone", "-q", src.as_uri(), str(n1)], check=True, capture_output=True, env=genv)
            lay["clean"] = lcli(n1)
            (n1 / "AGENT.md").write_text("uncommitted\n", encoding="utf-8")
            lg(n1, "stash", "push", "-q", "-m", "autostash")
            lay["autostash_msg"] = lcli(n1)              # a stash entry the user named so: its message, not %gs
            lg(n1, "stash", "drop", "-q")
            (n1 / "AGENT.md").write_text("uncommitted\n", encoding="utf-8")
            sha = lg(n1, "stash", "create")
            lg(n1, "stash", "store", "-m", "autostash", sha)
            lg(n1, "checkout", "-q", "--", "AGENT.md")
            lay["autostash"] = lcli(n1)
            lay["autostash_fb"] = lfb(n1)               # gen/status.py there but failing: the fallback runs
            lg(n1, "stash", "drop", "-q")
            (n1 / "AGENT.md").write_text("main\n", encoding="utf-8")
            lg(n1, "commit", "-qam", "main")
            lg(n1, "checkout", "-qb", "side", "HEAD~1")         # the new-layout commit before it
            (n1 / "AGENT.md").write_text("side\n", encoding="utf-8")
            lg(n1, "commit", "-qam", "side")
            lg(n1, "merge", "main", ok=False)
            mh = Path(lg(n1, "rev-parse", "--git-path", "MERGE_HEAD"))
            (mh if mh.is_absolute() else n1 / mh).unlink()      # conflicts left, no merge in progress
            lay["conflicts"] = lcli(n1)
            lay["conflicts_fb"] = lfb(n1)
            lay["gitdir"] = lcli(n1, {"GIT_DIR": str(n1 / ".git")})
            (n1 / "tree" / "modules").mkdir(parents=True)       # a model without git, and GIT_DIR naming another repository
            (n1 / "tree" / "main.gms").write_text("* m\n", encoding="utf-8")
            shutil.copytree(n1 / "tree", Path(ltd) / "tree")
            lay["place"] = [subprocess.run([sys.executable, str(HERE), "--no-build", "--magpie-root", str(Path(ltd) / "tree"),
                                            "--index", str(Path(ltd) / "ix" / "gams")], capture_output=True, text=True,
                                           env={**genv, **x}).stdout.splitlines() for x in ({}, {"GIT_DIR": str(n1 / ".git")})]
            # a copy without its own .git inside another repository; the model root (main.gms here)
            cp = n1 / "copy"
            (cp / "gen").mkdir(parents=True)
            (cp / "gen" / "status.py").write_text("x\n", encoding="utf-8")
            (cp / "core_docs").mkdir()
            lay["copy"] = [lcli(cp)] + lfb(cp)
            (cp / "main.gms").write_text("* m\n", encoding="utf-8")
            lay["root"] = [lcli(cp)] + lfb(cp)
            lay["gitdir_fb"] = lfb(o1, {"GIT_DIR": str(o1 / ".git")})
        except (subprocess.CalledProcessError, OSError) as e:
            lay["error"] = f"{e} {getattr(e, 'stderr', '')}"
    if "error" in lay:
        print("  the layout fixture failed:", lay["error"][:500])
    expect("the old-layout check (status.py --layout, and the hub's fallback line under bash and zsh) in a partial agent"
           " clone at an old-layout commit whose `main` file contents are not stored prints old-checkout offline and"
           " online, and fetches nothing",
           "error" not in lay and len(lay.get("offline") or []) >= 2 and all(x == "old-checkout" for x in lay["offline"])
           and lay.get("online") == lay["offline"] and lay.get("missing0", 0) > 0
           and lay.get("missing1") == lay.get("missing0"))
    states_ok = ("error" not in lay and set(lay.get("old") or []) == {"switch"}
                 and set(lay.get("old_from_root") or []) == {"switch"} and lay.get("old_untracked") == "switch"
                 and lay.get("rebase") == "switch" and lay.get("clean") == "" and lay.get("autostash_msg") == ""
                 and lay.get("autostash") == "unfinished" and lay.get("conflicts") == "unfinished"
                 and lay.get("gitdir") == "skipped" and set(lay.get("copy") or []) == {"skipped"}
                 and set(lay.get("root") or []) == {"skipped"} and set(lay.get("gitdir_fb") or []) == {"skipped"}
                 and set(lay.get("autostash_fb") or []) == {"unfinished"}
                 and set(lay.get("conflicts_fb") or []) == {"unfinished"})
    if not states_ok:
        print("  the layout states found:", {k: v for k, v in lay.items() if not k.startswith("missing")})
    expect("the old-layout check's states: switch on the old layout (also with an untracked gen/status.py; the"
           " fallback run from the model root too) and in a stopped"
           " rebase of an old-layout branch; unfinished for an autostash entry on top and for conflicts outside a rebase"
           " or merge (the fallback too, for a gen/status.py that does not run); nothing on a clean new layout or for a"
           " stash entry merely named so; skipped for GIT_DIR, a copy inside another repository and a model root (the"
           " fallback too)",
           states_ok)
    with tempfile.TemporaryDirectory() as ltd2:
        lr: dict = {}
        try:
            fake = Path(ltd2) / "agent"
            (fake / "core_docs").mkdir(parents=True)
            subprocess.run(["git", "init", "-q", "-b", "main", str(fake)], check=True, capture_output=True, env=genv)
            subprocess.run(["git", "-C", str(fake), "commit", "-q", "--allow-empty", "-m", "x"], check=True,
                           capture_output=True, env=genv)
            mroot = Path(ltd2) / "m"
            (mroot / "modules").mkdir(parents=True)
            (mroot / "main.gms").write_text("* m\n", encoding="utf-8")
            t5, rc5, i5 = report(mroot, Path(ltd2) / "idx", Path(ltd2) / "cache", build=False,
                                 notes_store=str(Path(ltd2) / "notes"), agent_repo=fake)
            lr = {"text": t5, "rc": rc5, "info": i5}
        except (subprocess.CalledProcessError, OSError) as e:
            lr = {"error": str(e)}
    expect("GIT_DIR set to another repository: the context line is the same as without it, and a layout line says that it is set",
           "error" not in lay and lay["place"][0][0] == lay["place"][1][0] != "" and lay["place"][0][0].startswith("context")
           and any(x.startswith("layout") for x in lay["place"][1]))
    with tempfile.TemporaryDirectory() as ltd3:
        loose = Path(ltd3) / "agent"
        (loose / "gen").mkdir(parents=True)
        (loose / "gen" / "status.py").write_text("x\n", encoding="utf-8")
        loose_state = layout_check(loose, {**genv, "GIT_CEILING_DIRECTORIES": ltd3})
    expect("a copy without git of its own (not inside a repository) is skipped with a plain reason, without git's own"
           " error text, and prints no layout line (the agent line says 'no git'); a skipped check that matters (GIT_DIR"
           " set) goes under Setup checks; unfinished keeps the archive exception",
           loose_state[0] == "skipped" and "no .git of its own" in loose_state[1] and "fatal" not in loose_state[1]
           and layout_words(*loose_state) == ""
           and "under Setup checks" in layout_words("skipped", "GIT_DIR or GIT_WORK_TREE is set")
           and "magpie-agent.old-layout-" in layout_words("unfinished", ""))
    expect("on switch the report is the agent line and the layout line only (exit 5): it names rules/after_the_switch.md"
           " and the archive, and nothing else is checked; a clean agent repository prints no layout line",
           "error" not in lr and lr.get("rc") == 5
           and [x.split()[0] for x in lr.get("text", "").splitlines()] == ["agent", "layout"]
           and "rules/after_the_switch.md" in lr["text"] and "magpie-agent.old-layout-" in lr["text"]
           and layout_words("", "") == "" and "unfinished" in layout_words("unfinished", "")
           and "the top entry of its stash list is named `autostash`" in layout_words("unfinished", ""))
    expect("the hub keeps the old-layout check only as its tree-only fallback line: no shell block reads rebase-merge,"
           " and the line is for a folder without gen/status.py",
           len(fb) == 1 and "rebase-merge" not in hub and "orig-head" not in hub
           and "`gen/status.py` does not exist" in " ".join(hub.split()))
    # the hub's status command section names the report-only mode, so that a user who wants nothing changed can have it
    section = hub.split("## The status command", 1)[-1].split("\n## ", 1)[0] if "## The status command" in hub else ""
    expect("the hub's status command section says that --no-build reports without building (it writes index/ otherwise)",
           "`--no-build` reports without building" in " ".join(section.split()) and "--no-build" in __doc__)
    # the Setup checks scope, said alike in the hub, DECISIONS and the guide: a healthy state whose own note limits the
    # answer is reported; one version-naming rule covers status and gen/pins.py lines; one notes call for every name
    flat = {f: " ".join((REPO / f).read_text(encoding="utf-8").split()) if (REPO / f).is_file() else ""
            for f in ("AGENT.md", "DECISIONS.md", "commands/guide.md")}
    expect("the hub, DECISIONS and the guide report a line whose own note limits the answer (a version to name, a source"
           " not known) and leave out only a healthy state with no such note; the version-naming rule names status and"
           " gen/pins.py lines; the hub asks for the notes in one call",
           "whose state or own note limits" in flat["AGENT.md"] and "a version to name, a source not known" in flat["AGENT.md"]
           and all("a healthy state with no such note" in flat[f] for f in flat)
           and "a source not known" in flat["DECISIONS.md"] and "a source not known" in flat["commands/guide.md"]
           and "Where a status or `gen/pins.py` line asks you to name a version" in flat["AGENT.md"]
           and "in one call: `python3 magpie-agent/tools/notes.py --personal --for NAME...`" in flat["AGENT.md"])
    # release-8e: the Setup checks heading only when a status line limits the answer, said alike in the hub, the guide,
    # DECISIONS and CHANGELOG; no sentence for an answer that nothing limits; one status run per reply in hub and guide
    flat4 = {f: " ".join((REPO / f).read_text(encoding="utf-8").split()) if (REPO / f).is_file() else ""
             for f in ("AGENT.md", "DECISIONS.md", "commands/guide.md", "CHANGELOG.md", "rules/run_provenance.md")}
    expect("the hub, the guide, DECISIONS and CHANGELOG leave out the Setup checks heading when no status line limits"
           " the answer, and the hub no longer asks for a sentence saying that nothing limits it; the hub and the guide"
           " ask for one status run per reply",
           all("no Setup checks heading" in flat4[f] for f in flat4 if not f.startswith("rules/"))
           and "When nothing limits the answer, say so" not in flat4["AGENT.md"]
           and "once per reply" in flat4["AGENT.md"] and "once per reply" in flat4["commands/guide.md"]
           and "before each answer that cites the code" not in flat4["commands/guide.md"])
    # release-8e: the hub says each of these once; the rule stays where it is stated
    h8 = flat4["AGENT.md"]
    expect("the hub states once: lead with what a default run does (How to answer, not rule 5 too); how each claim is"
           " known, the index never cited and what was not checked (their rules, not repeated in How to answer); the"
           " dated-lockfile mechanics (gen/pins.py --run --full), while rules/run_provenance.md keeps that a missing file proves nothing,"
           " to say which file was used, and that the file the rule picks is a candidate",
           "Lead with what a default run does" not in h8 and h8.count("every answer leads with what a default run does") == 1
           and "(the paragraph after rule 13)" not in h8 and "Let the reader see how every claim is known" in h8
           and "Never cite the index as evidence" in h8 and "**9. Say what you did not check.**" in h8
           and "No such file is left when an output script is run directly" not in h8 and all(
               x in flat4["rules/run_provenance.md"] for x in ("the absence of one proves nothing",
               "Say which file you used, or that the magpie4 that wrote the report is unknown", "The file the rule picks is a candidate")))
    expect("the hub narrows searches of the model code: git grep, from the model root, on the paths that hold the code and"
           " config/ (the switch defaults), not a recursive search of the model root (one took 34 s), and keeps rule 9's search for an"
           " absence claim or a reader list",
           "`git grep --untracked -nw NAME main.gms core modules config scripts` (`-nwi` for GAMS names" in h8 and "No output counts only if no error came" in h8
           and "`no such path in the working tree` means the wrong folder" in h8
           and "`command grep -rnw NAME main.gms start.R output.R core modules config scripts` (`-rnwi` for GAMS)" in h8
           and "A search that gave an error" in h8
           and "not a recursive search of the model root" in h8 and "(rule 9's search)" not in h8
           and "for an absence claim or a reader list, use rule 9's search" in h8)
    hook = " ".join((REPO / "tools" / "context_hook.py").read_text(encoding="utf-8").split())
    dec = flat4["DECISIONS.md"]
    expect("release-8e audit: the hub's fallback names unfinished and a gen/status.py that does not run; a layout line is a"
           " Setup checks line; the hook says once per reply; DECISIONS says the hook sees index reads only",
           "`unfinished`: " in h8 and "does not run: show the user its error" in h8
           and "a `layout` line" in h8 and "or when the check cannot run" in h8
           and "before each answer that cites the index or the code" not in hook and "once per reply" in hook
           and "reads of `index/` only" in dec)
    print(f"{ok}/{total} checks passed" + (f"; {len(skipped)} group(s) skipped, named above" if skipped else ""))
    return 0 if ok == total else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--magpie-root", type=Path)
    ap.add_argument("--no-build", action="store_true", help="report only; do not rebuild or restore the index")
    ap.add_argument("--index", type=Path, default=INDEX, help="the index directory (default: index/gams)")
    ap.add_argument("--cache", type=Path, default=CACHE, help="where built indexes are kept (default: .cache/index)")
    ap.add_argument("--expect", choices=("full", "none"), default="full",
                    help="passed to the build: none for partial trees and fixtures")
    ap.add_argument("--json", type=Path)
    ap.add_argument("--notes-store", help="read this notes store alone, with or without --personal (for tests and reviewers)")
    ap.add_argument("--personal", action="store_true", help="count your own notes in the notes line (off in a sealed copy)")
    ap.add_argument("--r-index", type=Path, default=R_INDEX, help="the R index directory (default: index/r)")
    ap.add_argument("--r-repo", type=Path, default=REPO,
                    help="the repository whose preproc/ scripts and package clones build the R index (default: this one)")
    ap.add_argument("--magpie4-index", type=Path, default=M4_INDEX, help="the magpie4 index directory (default: index/magpie4)")
    ap.add_argument("--magpie4-clone", type=Path, default=M4_CLONE,
                    help="the magpie4 clone it is built from (default: .cache/sources/magpie4)")
    ap.add_argument("--retry", action="store_true",
                    help="delete the failure record and build now, even if a build timed out, or was interrupted twice in a "
                         "row, less than 6 hours ago (the command does not retry these by itself)")
    ap.add_argument("--layout", type=Path, metavar="DIR",
                    help="print only the old-layout check's state for the agent folder DIR (nothing when it is on the new"
                         " layout with nothing unfinished), and change nothing; for tests and rehearsals")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if a.layout:
        state = layout_check(a.layout.resolve())[0]
        if state:
            print(state)
        return 0
    root = default_root(a.magpie_root)
    if not (root / "main.gms").is_file() or not (root / "modules").is_dir():
        print("no MAgPIE tree found; pass --magpie-root", file=sys.stderr)
        return 2
    try:
        text, rc, info = report(root, a.index.resolve(), a.cache.resolve(), build=not a.no_build,
                                build_args=("--expect", a.expect) if a.expect != "full" else (), notes_store=a.notes_store,
                                notes_personal=a.personal, r_out=a.r_index.resolve(), r_repo=a.r_repo.resolve(),
                                retry=a.retry, deadline=run_deadline(start=PROCESS_START),
                                m4_out=a.magpie4_index.resolve(), m4_clone=a.magpie4_clone.resolve())
    except Interrupted as stop:
        print(f"status.py: stopped by signal {stop.signum}; the lock, the building folder and the build's processes "
              "were cleaned up", file=sys.stderr)
        return 128 + stop.signum
    print(text)
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(info, indent=1) + "\n", encoding="utf-8")
    return rc


if __name__ == "__main__":
    sys.exit(main())
