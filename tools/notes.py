#!/usr/bin/env python3
"""notes.py - a person's own notes about the model, checked against the tree in front of the agent.

    python3 magpie-agent/tools/notes.py --personal                  how many of your notes apply to this tree, and where they live
    python3 magpie-agent/tools/notes.py --personal --for NAME...    the notes about each symbol, file or word named
    python3 magpie-agent/tools/notes.py --personal --show ID        one note with all its quoted lines
    python3 magpie-agent/tools/notes.py --personal --stale          the notes that do not match this tree, and the lines they lost
    python3 magpie-agent/tools/notes.py --personal --add FILE       add a note (JSON, or `-` for standard input) after checking it
    python3 magpie-agent/tools/notes.py --personal --add FILE --replace ID    add the note, then remove the one it replaces
    python3 magpie-agent/tools/notes.py --personal --remove ID
    python3 magpie-agent/tools/notes.py --self-test

Every action takes --personal or --store DIR. Without either, no store is read or written: outside a
sealed copy, a read action says the personal notes were not read and exits 0, and --add and --remove
refuse and exit 2 (the exit table at the end gives each state). The hub's rules say when a session
passes --personal; a review, labelling or test session never passes it.

No note ships with this repository. A note is written by the agent with the person it works for:
when that person corrects a statement about the model, or when a trap is found that the index does
not show. It is a short claim with the code lines that make it true. It is a lead, never evidence:
open the quoted lines before relying on it.

The store is one JSON file per note. With --personal, a note is written to the first of these
that can be written:
  1. ~/.magpie-agent/notes            one store for all your checkouts
  2. notes/personal/ in this checkout  ignored by git; `git clean -fdx` deletes it
and notes are read from both; the environment variable MAGPIE_AGENT_NOTES, if set, names one store
instead. Without --personal, neither standard store is used and the variable is ignored, so an agent
that runs the tool in a live checkout does not get its user's notes by accident. The flag closes
that accidental route; it does not stop an agent that passes it. --store DIR names one store, with
or without --personal: it is then the only one read and written, and if it cannot be written that
is an error. An absent or empty store is a normal state.

In a sealed copy, neither standard store is read or written, even with --personal: a copy of this
repository made for an independent reviewer or a test run, marked by a file `.sealed_workspace` in
this repository's folder or a folder above it. There only a store named by --store on the command
line is used; the environment variable is ignored, since a session inherits it from its user's
shell. So this tool does not serve a session its user's notes unless the command names a store; it
cannot stop a session that reads the files or names their folder. Outside such a copy the tool
serves its user's notes when --personal is passed.

Whether a note applies is computed against the tree at hand, every time, and nothing is written
back. A quoted line is recorded as a whole line or as a part of one. A whole line matches a line
that says exactly that, white space aside; a part matches a line that contains it. A line that has
been commented out (`*` in column 1 in GAMS, a leading `#` elsewhere, or inside `$ontext`) does not
match. For each quote:

  exact   it is on its cited line
  moved   it left its line and is found again: a quote that was the only such line of its file,
          where it now stands alone; a quote that recurred in its file, at the same distance from
          the note's nearest other quote in that file as before
  gone    anything else: the file is gone, the text is nowhere, or its place cannot be told

A note is STALE on this tree when a quote is gone, or when it quotes a module whose default
realization is no longer the one recorded when the note was written. A stale note is not served as
a note: --for lists it apart, marked, with the lines it lost, so that it can be read again and
replaced or removed. It is never deleted by this tool; it may hold on another branch, and it is
served again there. A note whose evidence all lies outside the model tree (an R package written
`package::path`, a run folder written `run:name`) cannot be read back and is served as UNCHECKED.

--add refuses a note unless every quote inside the model tree is on its cited line. A quote that
is only a part of its line must also be at least MIN_QUOTE characters long and match no other line
of the file; quote the whole line when in doubt. --legacy drops the rule for parts of lines, for
notes that were read against the code before this tool existed; the first rule always holds. FILE
may hold one note, a list, or an object with a `notes` list.

Exit 0: done, including a read action that read no store. Exit 1: --add refused a note or could not
read FILE, an id was not found, or a note could not be removed; in a sealed copy without --store,
--show and --remove. Exit 2: an unreadable store, a malformed note file in a store, no store that
can be written (--add or --remove outside a sealed copy with neither --personal nor --store, or
--add in a sealed copy without --store), or no model tree. By state:

                                      status/--for/--stale/--json  --show       --add                         --remove
  no flag, outside a sealed copy      0 (not read)                 0 (not read) 2                             2
  --personal, outside a sealed copy   0                            0; 1 no id   0; 1 refused; 2*              0; 1 no id
  --store DIR, anywhere               0                            0; 1 no id   0; 1 refused; 2*              0; 1 no id
  sealed copy, no --store             0 (off)                      1            2 (1: bad FILE or --replace)  1
  (* no store that can be written; --personal changes nothing in a sealed copy)
  (an unreadable store or no model tree: 2 in every row; a note copy that cannot be removed under
  --remove: 1)

--self-test exits 0 when every check passes, 1 when one fails, and 4 when no temporary folder can be
written outside a sealed-copy marker (set TMPDIR to one).
"""
from __future__ import annotations

import argparse
import contextlib
import datetime
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "gen"))             # gen -> `import model_root`
import model_root  # noqa: E402
from model_root import find_magpie_root  # noqa: E402

ENV = "MAGPIE_AGENT_NOTES"
SEALED_MARK = ".sealed_workspace"
SEALED_OFF = "off in a sealed copy; to try the tool here, give it an empty folder with --store DIR"
SEALED_PERSONAL = "; --personal does not turn them on in a sealed copy"
NOT_ASKED = ("not read; they are read only with --personal, when the hub's rules say so; "
             "review and test sessions never pass it")
NOT_ASKED_WRITE = ("not written; they are written only with --personal, when the hub's rules say so, "
                   "or to a store named with --store DIR; review and test sessions never pass --personal")


def sealed_off(repo: Path | None = None) -> str:
    """The 'notes are off' message, naming the marker that turned them off."""
    m = sealed_copy(repo or REPO)
    return SEALED_OFF + (f" (marker: {tilde(m)})" if m else "")


def off_reason(personal: bool, repo: Path | None = None) -> str:
    """Why no store is used when --store names none: a sealed copy, or --personal not passed."""
    if sealed_copy(repo or REPO):
        return sealed_off(repo) + (SEALED_PERSONAL if personal else "")
    return NOT_ASKED
KINDS = ("pitfall", "what_breaks", "why", "absence", "operating_experience")
MIN_QUOTE = 10
SHOWN = 4                                   # quoted lines printed per note by --for; --show prints all
LIST_MAX = 6                                # above this many notes, --for prints one line per note
MODULE_DIR = re.compile(r"^modules/\d\d_([A-Za-z0-9_]+)/")
ID_OK = re.compile(r"^[a-z0-9][a-z0-9_.-]{0,63}$")


def outside_tree(name: str) -> bool:
    """An evidence path that names a package (`package::path`) or a run folder (`run:name`)."""
    return "::" in name or name.startswith("run:")


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def tilde(p: Path) -> str:
    """A path for printing, with the home directory written as `~`."""
    try:
        return "~/" + p.resolve().relative_to(Path.home().resolve()).as_posix()
    except ValueError:
        return p.as_posix()


# ---------------------------------------------------------------- the store

def sealed_copy(repo: Path = REPO) -> Path | None:
    """The `.sealed_workspace` marker in `repo` or a folder above it, or None."""
    for d in (repo, *repo.parents):
        if (d / SEALED_MARK).is_file():
            return d / SEALED_MARK
    return None


NO_TEMP = ("every temporary folder lies under a sealed-copy marker or cannot be written; "
           "set TMPDIR to a folder outside it")
NO_TEMP_EXIT = 4                            # the self-test's exit code when no temporary folder qualifies


def unsealed_tempdir(candidates: tuple[str, ...] | None = None) -> str | None:
    """A folder for a self-test's temporary files that can be written (tried with `writable`) and lies
    under no sealed-copy marker: the system's temporary folder if it does, else /tmp or /var/tmp.
    None if none qualifies."""
    for d in candidates or (tempfile.gettempdir(), "/tmp", "/var/tmp"):
        if os.path.isdir(d) and writable(Path(d)) and sealed_copy(Path(d).resolve()) is None:
            return d
    return None


def self_test_tempdir() -> str | None:
    """unsealed_tempdir() for a self-test, saying so in one line when it is not the default temporary
    folder, and printing NO_TEMP when there is none (the caller then exits NO_TEMP_EXIT)."""
    d = unsealed_tempdir()
    if d is None:
        print(NO_TEMP)
    elif d != tempfile.gettempdir():
        print(f"temporary files go to {d}, since the default temporary folder {tempfile.gettempdir()} "
              "lies under a sealed-copy marker or cannot be written")
    return d


def store_candidates(explicit: str | None = None, repo: Path = REPO, *, personal: bool = False) -> tuple[list[Path], bool]:
    """(the stores, in the order tried; whether the user named the store). Without `personal`, and
    in a sealed copy, no standard store is a candidate and the environment variable is ignored, so
    the list is empty unless --store names a store."""
    if explicit:
        return [Path(explicit).expanduser()], True
    if not personal or sealed_copy(repo):
        return [], False
    first = os.environ.get(ENV)
    if first:
        return [Path(first).expanduser()], True
    return [Path.home() / ".magpie-agent" / "notes", repo / "notes" / "personal"], False


def writable(d: Path) -> bool:
    """Could a note be written under `d`? Tried by writing and removing a file in `d`, or in its
    nearest ancestor that exists; no directory is created. Permission bits are not enough: a
    sandbox refuses writes that the bits allow."""
    probe = d
    while not probe.exists():
        if probe.parent == probe:
            return False
        probe = probe.parent
    if not probe.is_dir():
        return False
    try:
        fd, tmp = tempfile.mkstemp(dir=probe, prefix=".magpie-notes-probe-")
        os.close(fd)
        os.unlink(tmp)
        return True
    except OSError:
        return False


def write_store(candidates: list[Path]) -> Path | None:
    """Where a note would be written: the first store that can be written."""
    return next((d for d in candidates if writable(d)), None)


def validate(n: dict) -> None:
    i = n.get("id", "?")
    if not isinstance(n.get("id"), str) or not ID_OK.match(n["id"]):
        raise ValueError(f"note {i!r}: an id is lower-case letters, digits, `.`, `_` and `-`")
    if not isinstance(n.get("text"), str) or not n["text"].strip():
        raise ValueError(f"note {i}: empty text")
    if n.get("kind") not in KINDS:
        raise ValueError(f"note {i}: kind must be one of {', '.join(KINDS)}")
    if not isinstance(n.get("evidence"), list) or not n["evidence"]:
        raise ValueError(f"note {i}: no evidence")
    for e in n["evidence"]:
        if not isinstance(e, dict) or not isinstance(e.get("path"), str) or not e["path"] \
                or not isinstance(e.get("line"), int) or isinstance(e.get("line"), bool) or e["line"] < 1 \
                or not isinstance(e.get("quote"), str) or not e["quote"].strip():
            raise ValueError(f"note {i}: an evidence entry needs a path, a line number and a quote")
        p = e["path"]
        if not outside_tree(p) and (p.startswith(("/", "~", "./")) or ".." in p.split("/") or "\\" in p):
            raise ValueError(f"note {i}: evidence path {p!r} is not a path inside the model tree, written from its root")
    if "anchors" in n and not (isinstance(n["anchors"], list) and all(isinstance(a, str) and a for a in n["anchors"])):
        raise ValueError(f"note {i}: anchors must be a list of names")


def load_store(dirs: list[Path]) -> list[dict]:
    """Every note in the stores that exist. The first store that holds an id wins. A file that is
    not `<id>.json` is ignored: the tool's own temporary files end in `.tmp`."""
    notes: dict[str, dict] = {}
    for d in dirs:
        if not d.is_dir():
            continue
        for f in sorted(d.glob("*.json")):
            try:
                n = json.loads(f.read_text(encoding="utf-8"))
                if not isinstance(n, dict):
                    raise ValueError("not a note object")
                validate(n)
            except (ValueError, OSError) as err:
                raise ValueError(f"{tilde(f)}: {err}") from None
            if n["id"] != f.stem:
                raise ValueError(f"{tilde(f)}: the file name and the note id {n['id']!r} differ")
            notes.setdefault(n["id"], n)
    return [notes[i] for i in sorted(notes)]


def save(d: Path, note: dict) -> Path:
    """Write one note as its own file. The file is written under another name and then linked into
    place, so a reader never sees half a note, and a note that is already there is never
    overwritten: of two sessions adding the same id, one is told."""
    d.mkdir(parents=True, exist_ok=True)
    target = d / f"{note['id']}.json"
    fd, tmp = tempfile.mkstemp(dir=d, prefix=f".{note['id']}-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(note, indent=1, sort_keys=True) + "\n")
        try:
            os.link(tmp, target)
        except FileExistsError:
            raise ValueError(f"note {note['id']}: already in the store") from None
        except OSError:                     # a file system without hard links
            if target.exists():
                raise ValueError(f"note {note['id']}: already in the store") from None
            os.replace(tmp, target)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return target


def remove(dirs: list[Path], note_id: str) -> tuple[list[Path], list[Path]]:
    """Delete a note from every store that holds it: (stores it was removed from, stores that refused)."""
    done, refused = [], []
    for d in dirs:
        f = d / f"{note_id}.json"
        if f.is_file():
            try:
                f.unlink()
                done.append(d)
            except OSError:
                refused.append(d)
    return done, refused


# ---------------------------------------------------------------- reading a note against a tree

_FILES: dict[str, tuple] = {}


def file_rows(f: Path) -> list[tuple[str, str, bool]] | None:
    """The lines of a file as (raw, normalised, inside an $ontext block), read once per run."""
    try:
        st = f.stat()
    except OSError:
        return None
    if not f.is_file():
        return None
    key = (st.st_mtime_ns, st.st_size)
    hit = _FILES.get(str(f))
    if hit and hit[0] == key:
        return hit[1]
    rows, off = [], False
    for raw in f.read_text(encoding="utf-8", errors="replace").splitlines():
        text = norm(raw)
        low = text.lower()
        if low.startswith("$ontext"):
            off = True
        rows.append((raw, text, off))
        if low.startswith("$offtext"):
            off = False
    _FILES[str(f)] = (key, rows)
    return rows


def says(quote: str, row: tuple[str, str, bool]) -> bool:
    """Does this line contain the quoted part of a line? `quote` is already normalised. (A quote
    that is a whole line is looked up by equality in `hits_of`.)"""
    raw, text, off = row
    if off or not quote:
        return False
    if quote not in text:
        return False
    switched_off = raw[:1] == "*" or text[:1] == "#"
    return not switched_off or quote[:1] == text[:1]


_INDEX: dict[int, tuple] = {}


def hits_of(rows: list, quote: str, whole: bool) -> list[int]:
    """The lines of a file that say `quote`. Whole-line quotes are looked up, not scanned for."""
    if not whole:
        return [n for n, row in enumerate(rows, 1) if says(quote, row)]
    hit = _INDEX.get(id(rows))
    if hit is None or hit[0] is not rows:
        index: dict[str, list[int]] = {}
        for n, (_, text, off) in enumerate(rows, 1):
            if not off and text:
                index.setdefault(text, []).append(n)
        hit = _INDEX[id(rows)] = (rows, index)
    return hit[1].get(quote, [])


def locate_all(root: Path, evidence: list[dict]) -> list[tuple[str, int | None, int]]:
    """For each quote: (exact | moved | gone | outside, the line it stands on now, lines it matches).
    Quotes of one file are read together, because a quote that recurs in its file can only be
    placed by its distance from a quote that does not."""
    out: list = [None] * len(evidence)
    by_file: dict[str, list[int]] = {}
    for k, e in enumerate(evidence):
        if outside_tree(e["path"]):
            out[k] = ("outside", None, 0)
        else:
            by_file.setdefault(e["path"], []).append(k)
    for path, ks in by_file.items():
        rows = file_rows(root / path)
        if rows is None:
            for k in ks:
                out[k] = ("gone", None, 0)
            continue
        hits = {k: hits_of(rows, norm(evidence[k]["quote"]), bool(evidence[k].get("whole"))) for k in ks}
        anchors: list[tuple[int, int]] = []          # (cited line, how far it moved) for quotes that stand alone
        for k in ks:
            e, h = evidence[k], hits[k]
            if e.get("recurs"):
                continue
            if e["line"] in h:
                out[k] = ("exact", e["line"], len(h))
                anchors.append((e["line"], 0))
            elif len(h) == 1:
                out[k] = ("moved", h[0], 1)
                anchors.append((e["line"], h[0] - e["line"]))
            else:
                out[k] = ("gone", None, len(h))
        for k in ks:                      # a recurring quote is placed by the note's nearest line that stands alone;
            e, h = evidence[k], hits[k]   # with none, it must be on its cited line. A looser rule (one shift that fits
            if not e.get("recurs"):       # all recurring quotes) was tried on 257 real notes: it let 16 deleted lines
                continue                  # read as moved, to save 8 notes from a false stale. Not worth it.
            above = [a for a in anchors if a[0] <= e["line"]]
            near = max(above) if above else min(anchors) if anchors else None
            shift = near[1] if near else 0
            now = e["line"] + shift
            out[k] = (("exact" if shift == 0 else "moved"), now, len(h)) if now in h else ("gone", None, len(h))
    return out


def defaults(root: Path) -> dict[str, str]:
    """The default realization of each module: `cfg$gms$<module> <- "<realization>"` in the
    configuration, for the names that are module directories."""
    cfg, mods = root / "config" / "default.cfg", root / "modules"
    if not cfg.is_file() or not mods.is_dir():
        return {}
    names = {m.group(1) for p in mods.iterdir() if p.is_dir() for m in [re.match(r"\d\d_(.+)$", p.name)] if m}
    found = re.findall(r'^cfg\$gms\$([A-Za-z0-9_]+)\s*<-\s*"([^"]*)"',
                       cfg.read_text(encoding="utf-8", errors="replace"), re.M)
    return {k: v for k, v in found if k in names}


def data_sets(root: Path) -> list[str]:
    """Names of the input data sets the tree was filled from, as input/info.txt records them."""
    info = root / "input" / "info.txt"
    if not info.is_file():
        return []
    return sorted(set(re.findall(r"^Used data set:\s*(\S+)", info.read_text(encoding="utf-8", errors="replace"), re.M)))


def git(root: Path, *args: str) -> str | None:
    try:
        return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True).stdout
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def modules_of(note: dict) -> set[str]:
    return {m.group(1) for e in note["evidence"] for m in [MODULE_DIR.match(e["path"])] if m}


def read_at(root: Path, note: dict) -> dict:
    """What a note records about the tree it was written in: the commit, how many files had
    uncommitted changes, the default realization of each module it quotes, the input data on disk."""
    now = defaults(root)
    commit = (git(root, "rev-parse", "--short=9", "HEAD") or "").strip() or None
    dirty = git(root, "status", "--porcelain", "--", "modules", "core", "config", "scripts", "main.gms")
    return {"model_commit": commit, "uncommitted": None if dirty is None else sum(1 for x in dirty.splitlines() if x.strip()),
            "data_sets": data_sets(root), "defaults": {m: now[m] for m in sorted(modules_of(note)) if m in now}}


def judge(note: dict, root: Path, now: dict[str, str] | None = None) -> dict:
    """The status of one note on this tree."""
    now = defaults(root) if now is None else now
    quotes = [{"path": e["path"], "line": e["line"], "quote": e["quote"], "status": st, "now": at, "hits": hits}
              for e, (st, at, hits) in zip(note["evidence"], locate_all(root, note["evidence"]))]
    inside = [q for q in quotes if q["status"] != "outside"]
    recorded = (note.get("read_at") or {}).get("defaults") or {}
    changed = {m: (was, now.get(m)) for m, was in sorted(recorded.items()) if now.get(m) != was}
    if any(q["status"] == "gone" for q in inside) or changed:
        status = "stale"
    elif not inside:
        status = "unchecked"
    elif any(q["status"] == "moved" for q in inside):
        status = "moved"
    else:
        status = "fresh"
    return {"id": note["id"], "status": status, "quotes": quotes, "default_changed": changed}


def summary(notes: list[dict], root: Path) -> dict:
    now = defaults(root)
    rows = [judge(n, root, now) for n in notes]
    counts = {s: sum(1 for r in rows if r["status"] == s) for s in ("fresh", "moved", "unchecked", "stale")}
    return {"notes": len(rows), "counts": counts, "apply": len(rows) - counts["stale"], "rows": rows}


def status_line(res: dict, dirs: list[Path], *, off: str | None = None) -> str:
    """How many notes apply, and where notes are written and read. `off` says why no store is used
    (off_reason); it is required when `dirs` is empty, so that no caller prints the sealed-copy text
    outside a sealed copy."""
    if not dirs:
        if not off:
            raise ValueError("status_line: no store and no reason given (pass off_reason(...))")
        return "personal notes: " + off
    target = write_store(dirs)
    where = f"notes are written to {tilde(target)}" if target else "NO STORE CAN BE WRITTEN HERE"
    also = [tilde(d) for d in dirs if d.is_dir() and d != target]
    if also:
        where += "; also read: " + ", ".join(also)
    c = res["counts"]
    if not res["notes"]:
        return f"personal notes: none yet; {where}"
    extra = [f"{c['moved']} shown at a moved line" if c["moved"] else "", f"{c['unchecked']} unchecked" if c["unchecked"] else ""]
    extra = ", ".join(x for x in extra if x)
    return (f"personal notes: {res['apply']} apply here" + (f" ({extra})" if extra else "")
            + f", {c['stale']} do not match this tree; {where}")


# ---------------------------------------------------------------- showing notes

def as_tree_path(name: str, root: Path) -> str:
    """`name` as a path from the model root, when it names something under it in any of the forms
    an agent uses (absolute, `./`, `../` from where it stands); else `name` unchanged."""
    if "/" not in name:
        return name
    # `modules/...` is a path from the model root, as the index writes it, even when the agent stands in a folder
    # inside the model root; only `./`, `../` and absolute names are read from where it stands
    name = os.path.expanduser(name)                    # `~/...` is a path from the home folder
    cwd_first = name.startswith(("./", "../")) or Path(name).is_absolute()
    for base in ((Path.cwd(), root) if cwd_first else (root, Path.cwd())):
        try:
            return (base / name).resolve().relative_to(root.resolve()).as_posix()
        except (ValueError, OSError):
            continue
    return name


def about(note: dict, name: str) -> bool:
    """Is this note about `name`? A symbol or word in its text or its quotes, an anchor, or a file it quotes."""
    key = name.lower()
    if any(key == a.lower() for a in note.get("anchors", [])):
        return True
    if any(key in e["path"].lower() for e in note["evidence"]):
        return True
    word = re.compile(r"(?<![A-Za-z0-9_])" + re.escape(key) + r"(?![A-Za-z0-9_])")
    return bool(word.search(note["text"].lower()) or any(word.search(e["quote"].lower()) for e in note["evidence"]))


STATUS_WORDS = {"fresh": "fresh", "moved": "moved: its lines shifted, shown where they stand now",
                "unchecked": "UNCHECKED: its evidence lies outside the model tree and was not read back",
                "stale": "STALE on this tree: read the code again before using it"}


def render(note: dict, row: dict, limit: int | None = None) -> str:
    """One note as text. With `limit`, only that many quoted lines are shown, lost ones first."""
    was = note.get("read_at") or {}
    out = [f"{note['id']} | {note['kind']} | {STATUS_WORDS[row['status']]}", note["text"].strip(),
           f"  written at model commit {was.get('model_commit') or 'unknown'}"
           + (f" with {was['uncommitted']} uncommitted file(s)" if was.get("uncommitted") else "")
           + (f", {note['added']}" if note.get("added") else "")
           + (f", read {note['reads']} time(s)" if note.get("reads") else "")
           + (f"; {note['origin']}" if note.get("origin") else "")]
    for m, (a, b) in row["default_changed"].items():
        out.append(f"  default realization of {m}: {a} when the note was written, {b or 'none'} here")
    quotes = sorted(row["quotes"], key=lambda q: q["status"] != "gone") if limit else row["quotes"]
    for q in quotes[:limit]:
        mark = {"exact": "", "outside": "  (not read back)",
                "moved": f"  (now on line {q['now']})",
                "gone": "  LOST: " + ("the text stands on several lines and its place cannot be told" if q["hits"] > 1
                                      else "not in the file")}[q["status"]]
        out.append(f"  {q['path']}:{q['line']}{mark}   {norm(q['quote'])[:110]}")
    if limit and len(quotes) > limit:
        out.append(f"  and {len(quotes) - limit} more quoted lines: --show {note['id']}")
    return "\n".join(out)


def brief(note: dict, row: dict) -> str:
    return f"  {note['id']} | {note['kind']} | {row['status']} | {norm(note['text'])[:110]}"


def show_for(notes: list[dict], root: Path, name: str, seen: set | None = None) -> str:
    """The notes about `name`. A note whose id is in `seen` (printed for an earlier name of the same call) is named, not
    printed again; the ids printed here are added to it."""
    name = as_tree_path(name, root)
    now = defaults(root)
    hits = [(n, judge(n, root, now)) for n in notes if about(n, name)]
    before = set(seen or ())
    if seen is not None:
        seen.update(n["id"] for n, _ in hits)
    live = [(n, r) for n, r in hits if r["status"] != "stale"]
    stale = [(n, r) for n, r in hits if r["status"] == "stale"]
    out = [f"{len(live)} note(s) about {name} apply to this tree" + (f"; {len(stale)} more do not match it" if stale else "")]
    short = len(hits) > LIST_MAX
    if short:
        out.append(f"more than {LIST_MAX}, so one line each; `--show ID` prints a note with its quoted lines")

    def one(n: dict, r: dict) -> list[str]:
        return [f"  {n['id']}: printed above"] if n["id"] in before else [brief(n, r)] if short else ["", render(n, r, SHOWN)]
    for n, r in live:
        out += one(n, r)
    if stale:
        out += ["", "--- not served as notes: these do not match this tree ---"]
        for n, r in stale:
            out += one(n, r)
    return "\n".join(out)


def show_stale(notes: list[dict], root: Path) -> str:
    now = defaults(root)
    rows = [(n, judge(n, root, now)) for n in notes]
    rows = [(n, r) for n, r in rows if r["status"] == "stale"]
    return "\n\n".join([f"{len(rows)} note(s) do not match this tree"] + [render(n, r) for n, r in rows])


# ---------------------------------------------------------------- adding a note

def new_id(text: str, evidence: list) -> str:
    """From the claim and where its lines are: the same claim written anew on other lines is another note."""
    where = ";".join(sorted(f"{e.get('path')}:{e.get('line')}" for e in evidence if isinstance(e, dict)))
    return "p-" + hashlib.sha1((norm(text) + "|" + where).encode("utf-8")).hexdigest()[:8]


def entries(obj) -> list[dict]:
    if isinstance(obj, dict) and isinstance(obj.get("notes"), list):
        return obj["notes"]
    if isinstance(obj, list):
        return obj
    if isinstance(obj, dict):
        return [obj]
    raise ValueError("expected a note, a list of notes, or an object with a `notes` list")


def exact_case(root: Path, rel: str) -> bool:
    """Is `rel` spelled as the tree spells it? A file system that ignores case would accept more."""
    here = root
    for part in rel.split("/"):
        try:
            if part not in os.listdir(here):
                return False
        except OSError:
            return False
        here = here / part
    return True


def admit(raw: dict, root: Path, legacy: bool = False, today: str | None = None) -> dict:
    """The note as it will be stored, or ValueError saying why it is refused."""
    if not isinstance(raw, dict):
        raise ValueError("a note is a JSON object")
    note = {k: raw[k] for k in ("id", "text", "kind", "anchors", "evidence", "active_at_default", "origin", "reads", "replaces")
            if k in raw}
    if "id" not in note and isinstance(note.get("text"), str) and isinstance(note.get("evidence"), list):
        note["id"] = new_id(note["text"], note["evidence"])
    validate(note)
    stored = []
    for e in note["evidence"]:
        e = {"path": e["path"], "line": e["line"], "quote": e["quote"], **({"version": e["version"]} if "version" in e else {})}
        stored.append(e)
        if outside_tree(e["path"]):
            continue
        where = f"note {note['id']}: {e['path']}:{e['line']}"
        rows = file_rows(root / e["path"])
        if rows is None:
            raise ValueError(f"{where}: the quote is not on that line (the file is not there)")
        if not exact_case(root, e["path"]):
            raise ValueError(f"{where}: write the path as the tree spells it, capitals included")
        quote = norm(e["quote"])
        cited = rows[e["line"] - 1] if e["line"] <= len(rows) else ("", "", False)
        whole = quote == cited[1]
        hits = hits_of(rows, quote, whole)
        if e["line"] not in hits:
            loose = hits_of(rows, quote, False)
            found = f"it is on line {loose[0]}" if len(loose) == 1 else \
                f"it stands on {len(loose)} other lines" if loose else "it is not in the file"
            raise ValueError(f"{where}: the quote is not on that line ({found})")
        if not whole and not legacy:
            if len(quote) < MIN_QUOTE:
                raise ValueError(f"{where}: a part of a line shorter than {MIN_QUOTE} characters; quote more of the line")
            if len(hits) > 1:
                raise ValueError(f"{where}: the quote matches {len(hits)} lines of the file; quote more of the line")
        e["whole"], e["recurs"] = whole, len(hits) > 1
    note["evidence"] = stored
    note.setdefault("reads", 1)
    note["added"] = today or datetime.date.today().isoformat()
    note["read_at"] = read_at(root, note)
    if legacy and isinstance(raw.get("checked_at"), str):
        note["read_at"]["imported_at"] = note["read_at"]["model_commit"]
        note["read_at"]["model_commit"] = raw["checked_at"]
    return note


def add(path: str, root: Path, dirs: list[Path], *, off: str | None, legacy: bool = False, replace: str | None = None) -> int:
    """Add the notes in `path` to the first store of `dirs` that can be written. `off` is why no store
    is used (off_reason), required when `dirs` is empty; None otherwise."""
    if not dirs and not off:
        raise ValueError("add: no store and no reason given (pass off_reason(...))")
    try:
        text = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
        raws = entries(json.loads(text))
    except (OSError, ValueError) as err:
        print(f"not added: {err}", file=sys.stderr)
        return 1
    have = {n["id"] for n in load_store(dirs)}
    if replace is not None and (replace not in have or len(raws) != 1):
        print(f"not added: no note {replace} to replace" if replace not in have else "not added: --replace takes one note",
              file=sys.stderr)
        return 1
    store = write_store(dirs)
    if store is None:
        print("no store can be written: " + (", ".join(tilde(d) for d in dirs) if dirs else "personal notes are " + off),
              file=sys.stderr)
        return 2
    added, refused = 0, 0
    for raw in raws:
        try:
            note = admit(dict(raw, replaces=replace) if replace and isinstance(raw, dict) else raw, root, legacy)
            if note["id"] in have:
                raise ValueError(f"note {note['id']}: already in the store")
            save(store, note)
        except ValueError as err:
            refused += 1
            print(f"refused: {err}", file=sys.stderr)
            continue
        have.add(note["id"])
        added += 1
        if len(raws) == 1:
            print(f"added {note['id']} to {tilde(store)}")
    if len(raws) > 1:
        print(f"added {added}, refused {refused}; store {tilde(store)}")
    if replace and added:
        done, kept = remove(dirs, replace)
        print(f"removed {replace}" if done and not kept else
              f"{replace} could not be removed from {', '.join(tilde(d) for d in kept)}: it is still read")
        return 1 if kept else 0
    return 1 if refused else 0


# ---------------------------------------------------------------- self-test

def self_test_units(base: Path) -> list[tuple[str, bool]]:
    """Unit controls added to kill mutation survivors. Equivalent mutants, with no check:
    - writable(): the `return False` when the walk up reaches the file-system root is unreachable (the
      root always exists, so the loop stops there first);
    - admit(): the third element of the empty row used for a cited line past the end of the file
      (`("", "", False)`) is never read: only its text is compared.
    gen/gams_index/build.py has one equivalent survivor too; its reason is in selftest.build_driver_checks."""
    import contextlib
    import io
    out: list[tuple[str, bool]] = []
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    base.mkdir(parents=True)
    # the tree locator needs main.gms and modules/
    (base / "half" / "sub").mkdir(parents=True)
    (base / "half" / "main.gms").write_text("* m\n", encoding="utf-8")
    out.append(("units: find_magpie_root needs both main.gms and modules/", find_magpie_root(base / "half" / "sub") is None))
    # writable: a folder that refuses a write
    ro = base / "ro"
    ro.mkdir()
    ro.chmod(0o500)
    try:
        probe_ok = True
        try:
            fd, tmpf = tempfile.mkstemp(dir=ro)
            os.close(fd)
            os.unlink(tmpf)
            probe_ok = False          # running as a user the bits do not bind (root): nothing to test
        except OSError:
            pass
        out.append(("units: writable() is False for a folder that refuses a write", (not probe_ok) or writable(ro) is False))
    finally:
        ro.chmod(0o700)
    # save writes sorted keys
    st = base / "store"
    f = save(st, {"id": "z1", "text": "t", "b": 1, "a": 2})
    txt = f.read_text(encoding="utf-8")
    out.append(("units: save() writes the note with sorted keys", txt == json.dumps(json.loads(txt), indent=1, sort_keys=True) + "\n"))
    # file_rows: cached while unchanged, re-read when changed; $offtext ends a block
    g = base / "f.gms"
    g.write_text("$ontext\nhidden line here\n$offtext\nvisible line here\n", encoding="utf-8")
    r1 = file_rows(g)
    out.append(("units: file_rows() is cached while the file is unchanged", file_rows(g) is r1))
    out.append(("units: file_rows(): lines inside $ontext are off, lines after $offtext are on",
                [x[2] for x in r1] == [True, True, True, False]))
    g.write_text("visible line here, longer now\n", encoding="utf-8")
    out.append(("units: file_rows() reads a changed file again", [x[0] for x in file_rows(g)] == ["visible line here, longer now"]))
    # says
    out.append(("units: says() is False on an off line, for an empty quote, and for text not on the line",
                not says("abc def", ("abc def", "abc def", True)) and not says("", ("abc", "abc", False))
                and not says("zzz", ("abc", "abc", False)) and says("abc", ("abc", "abc", False))))
    # hits_of: an index left for another list with the same id is not used
    rows = [("x", "q line", False), ("y", "q line", False)]
    _INDEX[id(rows)] = ([], {"q line": [99]})
    out.append(("units: hits_of() rebuilds an index that belongs to another list", hits_of(rows, "q line", True) == [1, 2]))
    # locate_all: a recurring quote follows the nearest standalone quote ABOVE it
    m = base / "tree"
    (m / "modules" / "10_x" / "r").mkdir(parents=True)
    (m / "main.gms").write_text("* m\n", encoding="utf-8")
    lines = ["l1", "pad", "ANCHOR above unique", "l4", "l5", "REPEATED", "l7", "l8", "l9", "l10", "pad2",
             "ANCHOR below unique", "l13", "REPEATED"]
    (m / "modules" / "10_x" / "r" / "e.gms").write_text("\n".join(lines) + "\n", encoding="utf-8")
    pth = "modules/10_x/r/e.gms"
    ev = [{"path": pth, "line": 2, "quote": "ANCHOR above unique", "whole": True},          # now on 3: +1
          {"path": pth, "line": 5, "quote": "REPEATED", "whole": True, "recurs": True},      # +1 -> 6
          {"path": pth, "line": 10, "quote": "ANCHOR below unique", "whole": True}]          # now on 12: +2
    out.append(("units: locate_all() places a recurring quote by the nearest standalone quote above it",
                locate_all(m, ev)[1] == ("moved", 6, 2)))
    # defaults: a tree with a configuration but no modules/ gives none
    c = base / "cfgonly"
    (c / "config").mkdir(parents=True)
    (c / "config" / "default.cfg").write_text('cfg$gms$land <- "x"\n', encoding="utf-8")
    out.append(("units: defaults() is empty without modules/", defaults(c) == {}))
    # git and read_at: a commit is read as text; outside git there is none
    gr = base / "gitroot"
    (gr / "modules").mkdir(parents=True)
    (gr / "main.gms").write_text("* m\n", encoding="utf-8")
    try:
        for args in (["init", "-q"], ["add", "main.gms"],
                     ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "x"]):
            subprocess.run(["git", "-C", str(gr), *args], check=True, capture_output=True, env=env)
        head = subprocess.run(["git", "-C", str(gr), "rev-parse", "--short=9", "HEAD"], check=True, capture_output=True,
                              text=True, env=env).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        head = f"fixture failed: {e}"
    note0 = {"evidence": []}
    out.append(("units: git() returns text in a repository and None outside one",
                (git(gr, "rev-parse", "--short=9", "HEAD") or "").strip() == head and git(c, "rev-parse", "HEAD") is None))
    out.append(("units: read_at() records the commit, or None outside git",
                read_at(gr, note0)["model_commit"] == head and read_at(c, note0)["model_commit"] is None))
    # status_line: a store that does not exist is not listed as also read
    s1, s2 = base / "s1", base / "s2-absent"
    s1.mkdir()
    sl = status_line({"counts": {"moved": 0, "unchecked": 0, "stale": 0}, "notes": [], "apply": 0}, [s1, s2])
    out.append(("units: status_line() lists no store that does not exist", "also read" not in sl))
    # render: without read_at, and with a commit
    row = {"status": "fresh", "default_changed": {}, "quotes": []}
    nb = {"id": "n1", "kind": "why", "text": "t"}
    out.append(("units: render() of a note without read_at says the commit is unknown; with one it names it",
                "written at model commit unknown" in render(nb, row)
                and "written at model commit abc" in render(dict(nb, read_at={"model_commit": "abc"}), row)))
    # exact_case: a path through a file is not in the tree
    (base / "afile").write_text("x", encoding="utf-8")
    out.append(("units: exact_case() is False for a path that runs through a file", exact_case(base, "afile/x") is False))
    # admit and add: the defaults are not legacy; the messages
    t = base / "adm"
    (t / "modules" / "10_land" / "real").mkdir(parents=True)
    (t / "main.gms").write_text("* m\n", encoding="utf-8")
    eqf = "modules/10_land/real/equations.gms"
    (t / eqf).write_text("* h\nq10_land(j2) .. sum(land, vm_land(j2,land)) =e= pm_total(j2);\nshort\n", encoding="utf-8")

    def try_admit(raw):
        try:
            admit(raw, t)
            return "admitted"
        except ValueError as err:
            return str(err)
    short = {"text": "x", "kind": "why", "evidence": [{"path": eqf, "line": 2, "quote": "vm_land"}]}
    wrong = {"text": "x", "kind": "why", "evidence": [{"path": eqf, "line": 1, "quote": "sum(land, vm_land"}]}
    out.append(("units: admit() refuses a short part of a line by default (not legacy)",
                "shorter than" in try_admit(short)))
    out.append(("units: admit() says where a part-of-line quote cited on the wrong line stands",
                "(it is on line 2)" in try_admit(wrong)))
    ok1 = {"text": "one", "kind": "why", "evidence": [{"path": eqf, "line": 2, "quote": "sum(land, vm_land(j2,land))"}]}
    ok2 = {"text": "two", "kind": "why", "evidence": [{"path": eqf, "line": 2, "quote": "=e= pm_total(j2);"}]}
    store = base / "addstore"

    def run_add(notes, replace=None):
        src = base / "in.json"
        src.write_text(json.dumps(notes), encoding="utf-8")
        o, e = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
            rc = add(str(src), t, [store], off=None, replace=replace)
        return rc, o.getvalue(), e.getvalue()
    rc_s, _, err_s = run_add([short])
    out.append(("units: add() refuses a short part of a line by default (not legacy)", rc_s == 1 and "shorter than" in err_s))
    rc2, o2, _ = run_add([ok1, ok2])
    out.append(("units: add() of two notes without --replace adds both and says so in one line",
                rc2 == 0 and "added 2, refused 0" in o2 and "added " + new_id("one", ok1["evidence"]) + " to" not in o2))
    stored = [json.loads(x.read_text(encoding="utf-8")) for x in sorted(store.glob("*.json"))]
    out.append(("units: a note added without --replace carries no replaces field", stored and all("replaces" not in n for n in stored)))
    id1 = new_id("one", ok1["evidence"])
    rc_n, _, e_n = run_add([dict(ok1, text="none such")], replace="no-such-id")
    rc_t, _, e_t = run_add([ok1, ok2], replace=id1)
    out.append(("units: --replace with an unknown id, or with two notes, is refused with its own message",
                rc_n == 1 and "no note no-such-id to replace" in e_n and rc_t == 1 and "--replace takes one note" in e_t))
    rc_r, o_r, _ = run_add([dict(ok1, text="one, rewritten")], replace=id1)
    out.append(("units: add() of one note prints its id; a replace removes the old note and says so",
                rc_r == 0 and "added " in o_r and " to " in o_r and f"removed {id1}" in o_r and not (store / f"{id1}.json").exists()))
    # a replace whose old note one store refuses to give up: removed from one, kept in the other, and said so
    sa, sb = base / "sa", base / "sb"
    sa.mkdir()
    sb.mkdir()
    old_note = next(iter(sorted(store.glob("*.json"))))
    oid = old_note.stem
    for d in (sa, sb):
        (d / old_note.name).write_text(old_note.read_text(encoding="utf-8"), encoding="utf-8")
    sb.chmod(0o500)
    try:
        refuses = True
        try:
            (sb / old_note.name).unlink()
            refuses = False              # the bits do not bind this user: nothing to test
        except OSError:
            pass
        if refuses:
            src = base / "in2.json"
            src.write_text(json.dumps([dict(ok2, text="two, rewritten")]), encoding="utf-8")
            o, e = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
                rc_k = add(str(src), t, [sa, sb], off=None, replace=oid)
            partial = rc_k == 1 and f"{oid} could not be removed from" in o.getvalue() and f"removed {oid}" not in o.getvalue()
        else:
            partial = True
        out.append(("units: a replace that one store refuses says the old note is still read (exit 1)", partial))
    finally:
        sb.chmod(0o700)
    return out


def self_test() -> int:
    ok = 0
    total = 0

    def expect(name, cond):
        nonlocal ok, total
        total += 1
        ok += bool(cond)
        print(("ok   " if cond else "FAIL ") + name)

    # the end-to-end checks run copies of this tool, which a marker above their folder would seal: so the
    # temporary folder is one that lies under no marker, wherever this copy itself stands
    tmp_dir = self_test_tempdir()
    if tmp_dir is None:
        return NO_TEMP_EXIT
    with tempfile.TemporaryDirectory(dir=tmp_dir) as tmp:
        base = Path(tmp).resolve()
        expect("the test's temporary folder lies under no sealed-copy marker, so the end-to-end checks hold in a sealed copy too",
               sealed_copy(base) is None)
        saved_home = os.environ.get("HOME")      # nothing in the self-test may read or write the real home store
        os.environ["HOME"] = str(base / "test-home")
        for name, cond in self_test_units(base / "units"):
            expect(name, cond)
        eq = "modules/10_land/real/equations.gms"
        body = ("* header\nq10_land(j2) ..\n  sum(land, vm_land(j2,land)) =e= pm_total(j2);\n =e=\n"
                " x(j) = 1;\n =e=\n pm_other(j) = 2;\n  * 2 continues;\n pm_other(j) = 2;\n")

        def tree(name, text=body, default="real"):
            root = base / name
            (root / "modules/10_land/real").mkdir(parents=True)
            (root / "modules/10_land/other").mkdir()
            (root / "config").mkdir()
            (root / "input").mkdir()
            (root / "main.gms").write_text("$title x\n", encoding="utf-8")
            (root / "config/default.cfg").write_text(f'cfg$gms$s10_switch <- 1\n  # indented <- 2\ncfg$gms$land <- "{default}"\n',
                                                     encoding="utf-8")
            (root / "input/info.txt").write_text("Used data set: rev1_a.tgz\nmd5sum: 0\n", encoding="utf-8")
            (root / eq).write_text(text, encoding="utf-8")
            return root

        root = tree("a")

        def raw(text, evidence, **kw):
            return dict({"text": text, "kind": "why", "evidence": evidence}, **kw)

        def refused(note, legacy=False, at=None):
            try:
                admit(note, at or root, legacy)
            except ValueError as err:
                return str(err)
            return ""

        land = {"path": eq, "line": 3, "quote": "sum(land,  vm_land(j2,land)) =e= pm_total(j2);"}
        good = raw("Land adds up.", [land])
        n = admit(good, root, today="2026-01-01")
        expect("a note whose quote is on its line is admitted, white space aside", n["id"].startswith("p-"))
        expect("it records the default realization of the module it quotes, the data sets and the date",
               n["read_at"]["defaults"] == {"land": "real"} and n["read_at"]["data_sets"] == ["rev1_a.tgz"]
               and n["added"] == "2026-01-01" and n["reads"] == 1)
        expect("each quote is recorded as a whole line or a part, and as recurring or not",
               n["evidence"][0]["whole"] is True and n["evidence"][0]["recurs"] is False
               and admit(raw("t", [{"path": eq, "line": 7, "quote": "pm_other(j) = 2;"}]), root)["evidence"][0]["recurs"] is True
               and admit(raw("t", [{"path": eq, "line": 3, "quote": "vm_land(j2,land)"}]), root)["evidence"][0]["whole"] is False)
        expect("the id follows from the text, white space aside, and from where the lines are",
               n["id"] == admit(raw("Land  adds up.", [land]), root)["id"]
               and n["id"] != admit(raw("Land adds up!", [land]), root)["id"]
               and n["id"] != admit(raw("Land adds up.", [land, {"path": eq, "line": 5, "quote": "x(j) = 1;"}]), root)["id"])
        expect("a quote on another line is refused, and the message says where it is",
               "it is on line 3" in refused(raw("t", [dict(land, line=2)])))
        expect("a quote that is not in the file is refused", "not in the file" in refused(raw("t", [dict(land, quote="vm_land(j2,land) =l= 1")])))
        expect("a missing file is refused", "the file is not there" in refused(raw("t", [dict(land, path="modules/99_x/y.gms")])))
        expect("a part of a line one character under the minimum is refused; at the minimum it is admitted",
               len("sum(land,") == MIN_QUOTE - 1 and "shorter than" in refused(raw("t", [{"path": eq, "line": 3, "quote": "sum(land,"}]))
               and len("um(land, v") == MIN_QUOTE and not refused(raw("t", [{"path": eq, "line": 3, "quote": "um(land, v"}])))
        expect("a short whole line is admitted; the same text as a part of a longer line is refused",
               not refused(raw("t", [{"path": eq, "line": 4, "quote": "=e="}]))
               and "shorter than" in refused(raw("t", [{"path": eq, "line": 3, "quote": "=e="}])))
        expect("a part of a line that matches other lines is refused",
               "matches 2 lines" in refused(raw("t", [{"path": eq, "line": 7, "quote": "pm_other(j)"}])))
        expect("--legacy admits a short part and a recurring part, but never a quote off its line",
               not refused(raw("t", [{"path": eq, "line": 3, "quote": "=e="}]), legacy=True)
               and not refused(raw("t", [{"path": eq, "line": 7, "quote": "pm_other(j)"}]), legacy=True)
               and "not on that line" in refused(raw("t", [dict(land, line=2)]), legacy=True))
        leg = admit(dict(good, id="c1-11", checked_at="abc123"), root, legacy=True)
        expect("a legacy note keeps the commit it was checked at", leg["read_at"]["model_commit"] == "abc123")
        expect("an unknown kind, an empty text, no evidence and a bad line number are refused, each for its own reason",
               "kind must be" in refused(dict(good, kind="note")) and "empty text" in refused(dict(good, text=" "))
               and "no evidence" in refused(dict(good, evidence=[]))
               and "needs a path" in refused(raw("t", [dict(land, line="3")])) and "needs a path" in refused(raw("t", [dict(land, line=0)])))
        expect("an absolute path, a home path, a `./` path and a path that climbs out are refused as paths, before any file is read",
               all("not a path inside the model tree" in refused(raw("t", [dict(land, path=p)]))
                   for p in ("/etc/passwd", "~/x.gms", "./" + eq, "modules/../../x.gms")))
        expect("an id with a slash or a capital is refused",
               "an id is" in refused(dict(good, id="../x")) and "an id is" in refused(dict(good, id="Abc")))
        expect("anchors that are not a list of names are refused", "anchors must be" in refused(dict(good, anchors=["ok", ""])))
        pkg = raw("magpie4 reads it.", [{"path": "magpie4::R/reportLandUse.R", "line": 5, "quote": "readGDX(gdx, \"ov_land\")"}])
        run = raw("The log says so.", [{"path": "run:full.log", "line": 9, "quote": "*** Optimal solution"}])
        expect("evidence in a package or a run folder is admitted without being read", not refused(pkg) and not refused(run))
        if (root / "Modules").exists():         # a file system that ignores case
            expect("a path spelled with other capitals is refused",
                   "as the tree spells it" in refused(raw("t", [dict(land, path=eq.replace("modules", "Modules"))])))

        # the store
        home, local = base / "home-store", base / "local-store"
        expect("the first candidate that can be written is the store, and looking creates nothing",
               write_store([home, local]) == home and not home.exists())
        blocked = base / "file-not-dir"
        blocked.write_text("x", encoding="utf-8")
        expect("a candidate that cannot be written is passed over", write_store([blocked / "notes", local]) == local)
        marked_tmp, open_tmp = base / "tmp-marked", base / "tmp-open"
        (marked_tmp / "inner").mkdir(parents=True)
        (marked_tmp / SEALED_MARK).write_text("sealed copy\n", encoding="utf-8")
        open_tmp.mkdir()
        expect("a temporary folder under a sealed-copy marker, or one that is no folder, is passed over for the self-test's files",
               unsealed_tempdir((str(marked_tmp / "inner"), str(blocked), str(open_tmp))) == str(open_tmp)
               and unsealed_tempdir((str(marked_tmp / "inner"), str(marked_tmp))) is None)
        user_env = os.environ.pop(ENV, None)            # the user's own setting must not decide these checks
        try:
            os.environ[ENV] = str(base / "env-store")
            plain = base / "plain-repo"
            plain.mkdir()
            dirs_env, was_explicit = store_candidates(repo=plain, personal=True)
            no_flag_env = store_candidates(repo=plain)
            no_flag_store = store_candidates(str(home), repo=plain)
            named_env_set = store_candidates(str(home), repo=plain, personal=True)
            del os.environ[ENV]
            dflt, not_explicit = store_candidates(repo=plain, personal=True)
            expect("without --personal no standard store is a candidate and the variable is ignored; --store still names one",
                   no_flag_env == ([], False) and store_candidates(repo=plain) == ([], False)
                   and no_flag_store == ([home], True))
            expect("--store names the only store with or without --personal, the variable set or not",
                   named_env_set == ([home], True) and store_candidates(str(home), repo=plain, personal=True) == ([home], True))
            expect("with --personal, a store named by the environment variable is the only store; without it the home store comes before notes/personal",
                   dirs_env == [base / "env-store"] and was_explicit and not not_explicit
                   and [d.name for d in dflt] == ["notes", "personal"] and dflt[0].parent.name == ".magpie-agent"
                   and dflt[1] == plain / "notes" / "personal"
                   and store_candidates(str(home), repo=plain) == ([home], True))
            # a sealed copy: the marker in the repository's own folder, or in a folder above it, turns the stores off
            sealed = base / "sealed-copy"
            (sealed / "agent" / "tools").mkdir(parents=True)
            expect("a folder without the marker is not a sealed copy", sealed_copy(sealed / "agent") is None)
            (sealed / "agent" / SEALED_MARK).mkdir()      # a FOLDER of that name is not the marker
            expect("a folder named like the marker is not the marker", sealed_copy(sealed / "agent") is None)
            (sealed / SEALED_MARK).write_text("sealed copy\n", encoding="utf-8")
            expect("the marker is found in a folder above the repository", sealed_copy(sealed / "agent") == sealed / SEALED_MARK)
            inrepo = base / "sealed-in-repo"
            (inrepo / "tools").mkdir(parents=True)
            (inrepo / SEALED_MARK).write_text("sealed copy\n", encoding="utf-8")
            expect("the marker is found in the repository's own folder, where the copy script writes it",
                   sealed_copy(inrepo) == inrepo / SEALED_MARK and store_candidates(repo=inrepo) == ([], False))
            os.environ[ENV] = str(base / "env-store")
            env_sealed = store_candidates(repo=sealed / "agent", personal=True)
            del os.environ[ENV]
            expect("in a sealed copy no standard store is a candidate and the variable is ignored, even with --personal; --store still names one",
                   store_candidates(repo=sealed / "agent", personal=True) == ([], False) and env_sealed == ([], False)
                   and store_candidates(str(home), repo=sealed / "agent") == ([home], True))
        finally:
            os.environ.pop(ENV, None)
            if user_env is not None:
                os.environ[ENV] = user_env
        expect("with no store, the status line gives the reason it is handed, and --add of a missing file exits 1",
               status_line(summary([], root), [], off=SEALED_OFF).startswith("personal notes: " + SEALED_OFF)
               and status_line(summary([], root), [], off=NOT_ASKED) == "personal notes: " + NOT_ASKED
               and add(str(base / "no-such-file.json"), root, [], off=NOT_ASKED) == 1)

        def no_reason(fn):
            try:
                fn()
            except ValueError:
                return True
            return False
        expect("with no store, the status line and --add require a reason, so neither falls back to the sealed-copy text",
               no_reason(lambda: status_line(summary([], root), [])) and no_reason(lambda: add("x", root, [], off=None)))
        one = base / "one-note.json"
        one.write_text(json.dumps(good), encoding="utf-8")
        err_buf = io.StringIO()
        with contextlib.redirect_stderr(err_buf):
            add_none = add(str(one), root, [], off=NOT_ASKED)
        expect("--add of a valid note with no store is refused for want of a store (exit 2), giving the reason it is handed "
               "and not the sealed-copy text", add_none == 2 and NOT_ASKED in err_buf.getvalue() and SEALED_OFF not in err_buf.getvalue())
        unstored = admit(raw("A note in no store.", [{"path": eq, "line": 2, "quote": "q10_land(j2) .."}]), root)
        fresh_one = base / "fresh-note.json"              # in no store: a broken guard would really write it
        fresh_one.write_text(json.dumps(unstored), encoding="utf-8")
        # end to end: the real command, in a marked copy and in an unmarked one, with a note in the (fake) home store
        fake_home = base / "fake-home"
        save(fake_home / ".magpie-agent" / "notes", n)
        env = {k: v for k, v in os.environ.items() if k != ENV}
        env["HOME"] = str(fake_home)

        def run(repo_dir, *extra, env_store=None):
            tool = repo_dir / "tools" / "notes.py"
            tool.parent.mkdir(parents=True, exist_ok=True)
            tool.write_text(HERE.read_text(encoding="utf-8"), encoding="utf-8")
            (repo_dir / "gen").mkdir(exist_ok=True)           # the one file of gen/ it imports
            (repo_dir / "gen" / "model_root.py").write_bytes(Path(model_root.__file__).read_bytes())
            r = subprocess.run([sys.executable, str(tool), "--magpie-root", str(root), *extra],
                               env=dict(env, **{ENV: str(env_store)}) if env_store else env, capture_output=True, text=True)
            return r.returncode, r.stdout + r.stderr
        open_rc, open_out = run(base / "e2e-open", "--personal")
        seal_dir = base / "e2e-sealed"
        seal_dir.mkdir()
        (seal_dir / SEALED_MARK).write_text("sealed copy\n", encoding="utf-8")
        seal_rc, seal_out = run(seal_dir)
        for_rc, for_out = run(seal_dir, "--for", "vm_land")
        add_rc, add_out = run(seal_dir, "--add", str(fresh_one))
        envv_rc, envv_out = run(seal_dir, "--for", "vm_land", env_store=fake_home / ".magpie-agent" / "notes")
        show_rc, _ = run(seal_dir, "--show", n["id"])
        seal_json = base / "sealed-status.json"
        json_rc, _ = run(seal_dir, "--json", str(seal_json))
        rm_rc, _ = run(seal_dir, "--remove", n["id"])
        expect("end to end: an ordinary checkout serves the home note; a sealed copy serves none, says so, and writes nothing",
               open_rc == 0 and "1 apply here" in open_out
               and seal_rc == 0 and "off in a sealed copy" in seal_out and "marker:" in seal_out
               and for_rc == 0 and "notes are off" in for_out and n["id"] not in for_out
               and add_rc == 2 and sorted(p.name for p in (fake_home / ".magpie-agent" / "notes").iterdir()) == [n["id"] + ".json"])
        expect("end to end: in a sealed copy --show and --remove say the notes are off and exit 1, and the home note survives",
               show_rc == 1 and rm_rc == 1 and (fake_home / ".magpie-agent" / "notes" / (n["id"] + ".json")).is_file())
        sj = json.loads(seal_json.read_text()) if seal_json.is_file() else {}
        expect("end to end: in a sealed copy --json records no store read, for the sealed-copy reason with its marker",
               json_rc == 0 and sj.get("read") is False and sj.get("notes") == 0
               and str(sj.get("reason", "")).startswith(SEALED_OFF) and "marker:" in sj.get("reason", "")
               and NOT_ASKED not in sj.get("reason", ""))
        expect("the marker is the file sealed_workspace.sh writes, by that exact name", SEALED_MARK == ".sealed_workspace")
        expect("a store named with ~ is expanded", store_candidates("~/my-notes", repo=base)[0] == [Path.home() / "my-notes"])
        expect("end to end: in a sealed copy the variable naming the home store is ignored",
               envv_rc == 0 and "notes are off" in envv_out and n["id"] not in envv_out)

        # --personal: without it (and without --store) no store is read or written, the variable ignored
        flag_repo = base / "e2e-flag"
        local_store, env_store, named_store = flag_repo / "notes" / "personal", base / "flag-env-store", base / "flag-named-store"
        n_local = admit(raw("Local note.", [{"path": eq, "line": 2, "quote": "q10_land(j2) .."}]), root)
        n_env = admit(raw("Env note.", [{"path": eq, "line": 5, "quote": "x(j) = 1;"}]), root)
        n_named = admit(raw("Named note.", [land]), root)
        save(local_store, n_local)
        save(env_store, n_env)
        save(named_store, n_named)
        home_store = fake_home / ".magpie-agent" / "notes"
        ids_all = (n["id"], n_local["id"], n_env["id"], n_named["id"])

        def snap():
            return {str(d): sorted(p.name for p in d.iterdir()) for d in (home_store, local_store, env_store, named_store)}

        def served(out):
            return tuple(i for i in ids_all if i in out)
        before = snap()
        flag_json = base / "flag-status.json"
        a_st = run(flag_repo, env_store=env_store)
        a_for = run(flag_repo, "--for", "equations.gms", env_store=env_store)
        a_show = run(flag_repo, "--show", n["id"], env_store=env_store)
        a_stale = run(flag_repo, "--stale", env_store=env_store)
        a_json = run(flag_repo, "--json", str(flag_json), env_store=env_store)
        expect("no --personal: status, --for, --show, --stale and --json read no store, though notes sit in the home store, "
               "notes/personal and the variable's store; each says so, naming --personal, and exits 0",
               all(rc == 0 and NOT_ASKED in out and "--personal" in out and served(out) == ()
                   for rc, out in (a_st, a_for, a_show, a_stale, a_json))
               and json.loads(flag_json.read_text())["notes"] == 0 and json.loads(flag_json.read_text())["read"] is False
               and json.loads(flag_json.read_text())["reason"] == NOT_ASKED and snap() == before)
        e_add = run(flag_repo, "--add", str(fresh_one), env_store=env_store)
        e_rm = run(flag_repo, "--remove", n["id"], env_store=env_store)
        e_add2 = run(flag_repo, "--add", str(fresh_one))
        expect("no --personal and no --store: --add and --remove refuse, name --personal and --store and the sessions that "
               "never pass --personal, write nothing, exit 2",
               all(rc == 2 and NOT_ASKED_WRITE in out and "--store DIR" in out
                   and "review and test sessions never pass --personal" in out for rc, out in (e_add, e_rm, e_add2))
               and snap() == before)
        b_both = run(flag_repo, "--personal", "--for", "equations.gms")
        b_env = run(flag_repo, "--personal", "--for", "equations.gms", env_store=env_store)
        b_st = run(flag_repo, "--personal")
        expect("--personal: both standard stores are read; with the variable set, only its store",
               b_both[0] == 0 and served(b_both[1]) == (n["id"], n_local["id"])
               and b_env[0] == 0 and served(b_env[1]) == (n_env["id"],)
               and b_st[0] == 0 and "2 apply here" in b_st[1] and snap() == before)
        seal_flag = base / "e2e-flag-sealed"
        (seal_flag / "notes" / "personal").mkdir(parents=True)
        save(seal_flag / "notes" / "personal", n_local)
        (seal_flag / SEALED_MARK).write_text("sealed copy\n", encoding="utf-8")
        c_for = run(seal_flag, "--personal", "--for", "equations.gms", env_store=env_store)
        c_st = run(seal_flag, "--personal", env_store=env_store)
        c_add = run(seal_flag, "--personal", "--add", str(fresh_one), env_store=env_store)
        expect("a sealed copy with --personal: nothing read, the variable ignored, and the output says --personal does not "
               "turn the notes on; --add still exits 2 and writes nothing",
               c_for[0] == 0 and served(c_for[1]) == () and "off in a sealed copy" in c_for[1] and SEALED_PERSONAL in c_for[1]
               and c_st[0] == 0 and SEALED_PERSONAL in c_st[1] and served(c_st[1]) == ()
               and c_add[0] == 2 and SEALED_PERSONAL in c_add[1] and snap() == before
               and sorted(p.name for p in (seal_flag / "notes" / "personal").iterdir()) == [n_local["id"] + ".json"])
        d_plain = run(flag_repo, "--store", str(named_store), "--for", "equations.gms", env_store=env_store)
        d_flag = run(flag_repo, "--personal", "--store", str(named_store), "--for", "equations.gms", env_store=env_store)
        d_seal = run(seal_flag, "--personal", "--store", str(named_store), "--for", "equations.gms", env_store=env_store)
        expect("--store reads that store only, with or without --personal, in a sealed copy too",
               all(rc == 0 and served(out) == (n_named["id"],) for rc, out in (d_plain, d_flag, d_seal)))
        d_add = run(flag_repo, "--store", str(named_store), "--add", str(one), env_store=env_store)
        expect("--store without --personal is written to: --add puts the note there and nowhere else",
               d_add[0] == 0 and (named_store / (n["id"] + ".json")).is_file()
               and {k: v for k, v in snap().items() if k != str(named_store)}
               == {k: v for k, v in before.items() if k != str(named_store)})
        d_rm = run(flag_repo, "--store", str(named_store), "--remove", n["id"], env_store=env_store)
        expect("--store without --personal: --remove deletes from that store only, and the home copy survives",
               d_rm[0] == 0 and snap() == before)
        f = save(home, n)
        expect("a note is one file named by its id, and no temporary file is left",
               f.name == n["id"] + ".json" and sorted(p.name for p in home.iterdir()) == [f.name])
        try:
            save(home, dict(n, text="a second writer"))
            twice = False
        except ValueError as err:
            twice = "already in the store" in str(err)
        expect("a note that is already there is never overwritten, and no temporary file is left",
               twice and json.loads(f.read_text())["text"] == "Land adds up." and len(list(home.iterdir())) == 1)
        other = admit(raw("Another.", [{"path": eq, "line": 2, "quote": "q10_land(j2) .."}]), root)
        save(local, other)
        save(local, dict(n, text="shadowed copy"))
        got = load_store([home, local])
        expect("notes are read from every store; the first store that holds an id wins",
               [x["id"] for x in got] == sorted([n["id"], other["id"]])
               and next(x for x in got if x["id"] == n["id"])["text"] == "Land adds up.")
        (home / ".p-killed-xyz.tmp").write_text('{"id": "p-kil', encoding="utf-8")
        expect("a write that was killed half-way leaves a file that is ignored", len(load_store([home, local])) == 2)
        expect("an absent store is an empty store", load_store([base / "nowhere"]) == [])
        done, kept = remove([home, local], n["id"])
        expect("remove deletes a note from every store that holds it, so no shadowed copy comes back",
               done == [home, local] and not kept and [x["id"] for x in load_store([home, local])] == [other["id"]])
        save(home, n)

        def malformed(name, text):
            d = base / ("bad-" + name)
            d.mkdir()
            (d / "x.json").write_text(text, encoding="utf-8")
            try:
                load_store([d])
            except ValueError:
                return True
            return False

        expect("a file that is not JSON, not a note, or named unlike its id is an error, not a skipped note",
               malformed("json", "{") and malformed("list", "[1]")
               and malformed("name", json.dumps(dict(n, id="y"))) and malformed("kind", json.dumps(dict(n, id="x", kind="k"))))

        # a note against a tree
        st = lambda note, at=None: judge(note, at or root)["status"]          # noqa: E731
        moved = admit(raw("Moved.", [{"path": eq, "line": 5, "quote": "x(j) = 1;"}]), root)
        recur = admit(raw("Recurs.", [{"path": eq, "line": 7, "quote": "pm_other(j) = 2;"}]), root)
        both = admit(raw("Recurs beside a line that stands alone.", [{"path": eq, "line": 5, "quote": "x(j) = 1;"},
                                                                     {"path": eq, "line": 7, "quote": "pm_other(j) = 2;"}]), root)
        outside = admit(pkg, root)
        expect("fresh on the tree it was written in", st(n) == "fresh" and st(moved) == "fresh" and st(both) == "fresh"
               and st(recur) == "fresh")
        expect("a note with package evidence only is unchecked, not fresh", st(outside) == "unchecked")
        shifted = tree("b", "* a new first line\n" + body)
        row = judge(moved, shifted)
        expect("a quote found once on another line is moved, and the new line is reported",
               row["status"] == "moved" and row["quotes"][0]["now"] == 6)
        row = judge(both, shifted)
        expect("a recurring line moves with the note's line that stands alone, so a new line at the top makes nothing stale",
               row["status"] == "moved" and [q["now"] for q in row["quotes"]] == [6, 8])
        expect("a recurring line with nothing to place it by, off its line, is gone", st(recur, shifted) == "stale")
        pair = admit(raw("Two recurring lines.", [{"path": eq, "line": 4, "quote": "=e="},
                                                  {"path": eq, "line": 7, "quote": "pm_other(j) = 2;"}]), root)
        expect("recurring lines with no line that stands alone must be on their cited lines: a shift makes the note stale",
               st(pair) == "fresh" and st(pair, shifted) == "stale")
        dropped = tree("c", body.replace(" pm_other(j) = 2;\n", "", 1))       # the cited copy on line 7 is deleted
        expect("when the cited copy of a recurring line is deleted, the other copy does not stand in for it",
               [q["status"] for q in judge(both, dropped)["quotes"]] == ["exact", "gone"] and st(recur, dropped) == "stale")
        expect("a whole-line quote does not match a longer line that contains it",
               st(moved, tree("d1", body.replace(" x(j) = 1;", " pm_x(j) = 1;"))) == "stale"
               and st(moved, tree("d2", body.replace(" x(j) = 1;", " if (s10_on = 1, x(j) = 1; );"))) == "stale"
               and st(moved, tree("d3", body.replace(" x(j) = 1;", " x(j) = 1; x(j) = 7;"))) == "stale")
        partial = admit(raw("Part.", [{"path": eq, "line": 3, "quote": "vm_land(j2,land)"}]), root)
        expect("a statement commented out in GAMS is gone, whole line or part",
               st(moved, tree("d", body.replace(" x(j) = 1;", "* x(j) = 1;"))) == "stale"
               and st(partial, tree("e", body.replace("  sum(land", "*  sum(land"))) == "stale" and st(partial) == "fresh")
        expect("a line inside $ontext is gone",
               st(moved, tree("d4", body.replace(" x(j) = 1;\n", "$ontext\n x(j) = 1;\n$offtext\n"))) == "stale")
        star = admit(raw("Star.", [{"path": eq, "line": 8, "quote": "2 continues"}]), root)
        expect("an indented `*` is a multiplication, not a comment: a part of that line is admitted and stays fresh",
               st(star) == "fresh")
        cfgnote = admit(raw("Switch.", [{"path": "config/default.cfg", "line": 1, "quote": "cfg$gms$s10_switch <- 1"}]), root)
        hashed = tree("f")
        (hashed / "config/default.cfg").write_text('# cfg$gms$s10_switch <- 1\n  # indented <- 2\ncfg$gms$land <- "real"\n', encoding="utf-8")
        expect("a line commented out with # is gone", st(cfgnote, hashed) == "stale" and st(cfgnote) == "fresh")
        expect("an indented # is a comment too: a part of it is refused as not on the line",
               "not on that line" in refused(raw("t", [{"path": "config/default.cfg", "line": 2, "quote": "indented <- 2"}])))
        comment = admit(raw("Header.", [{"path": eq, "line": 1, "quote": "* header"}], id="hdr"), root)
        expect("a comment quoted as a comment stays fresh", st(comment) == "fresh")
        switched = tree("g", default="other")
        row = judge(n, switched)
        expect("a changed default realization under a note makes it stale although its lines are fresh",
               row["status"] == "stale" and row["default_changed"] == {"land": ("real", "other")}
               and all(q["status"] == "exact" for q in row["quotes"]))
        expect("a note that quotes no module is not touched by that", st(cfgnote, switched) == "fresh")
        edited = tree("h", body.replace("=e= pm_total(j2)", "=l= pm_total(j2)"))
        expect("stale on a branch where the line changed, and fresh again back on the first tree",
               [st(n, edited), st(n, root)] == ["stale", "fresh"])
        one_lost = admit(raw("Two.", [land, {"path": eq, "line": 5, "quote": "x(j) = 1;"}]), root)
        expect("one lost quote among found ones is stale", st(one_lost, edited) == "stale")
        renamed = tree("i")
        (renamed / eq).rename(renamed / "modules/10_land/real/equations_old.gms")
        expect("a quoted file that is gone makes the note stale", st(n, renamed) == "stale")

        res = summary([n, moved, both, recur, outside], shifted)
        expect("the summary counts each status, and what applies is everything but the stale",
               res["counts"] == {"fresh": 0, "moved": 3, "unchecked": 1, "stale": 1} and res["apply"] == 4)
        res = summary([n, moved, outside], edited)
        line = status_line(res, [home, local])
        expect("the status line says how many apply, how many do not, where notes are written and what else is read",
               "2 apply here (1 unchecked), 1 do not match this tree; notes are written to " in line
               and line.index("home-store") < line.index("also read") < line.index("local-store"))
        expect("with an unwritable first store the status line names the store that is written",
               "notes are written to " + tilde(local) in status_line(res, [blocked / "notes", local]))
        expect("with no store that can be written the status line says so",
               "NO STORE CAN BE WRITTEN HERE" in status_line(res, [blocked / "notes"]))
        expect("an empty store reads as none yet", "none yet" in status_line(summary([], root), [home]))
        expect("a path under the home directory is printed with ~",
               tilde(Path.home() / ".magpie-agent" / "notes") == "~/.magpie-agent/notes")

        # showing
        expect("a note is found by a symbol in its text or quotes, by a file it quotes, whole words only",
               about(n, "vm_land") and about(n, "equations.gms") and about(n, "VM_LAND") and not about(n, "vm_lan")
               and not about(n, "m_land"))
        expect("and by an anchor", about(dict(n, anchors=["s10_switch"]), "s10_switch") and not about(n, "s10_switch"))
        expect("a file may be named from the root or by its absolute path; a symbol is left alone",
               as_tree_path(str(root / eq), root) == eq and as_tree_path(eq, root) == eq and as_tree_path("vm_land", root) == "vm_land")
        inside = root / "agent-folder"                  # the agent repository sits inside the model root
        inside.mkdir(exist_ok=True)
        here = Path.cwd()
        os.chdir(inside)
        try:
            from_inside = (as_tree_path(eq, root), as_tree_path("../" + eq, root), as_tree_path("./x/y.gms", root))
        finally:
            os.chdir(here)
        expect("a `~/...` name is expanded before it is compared with the model root",
               as_tree_path(str(root / eq).replace(str(Path.home()), "~", 1), root) == eq if str(root).startswith(str(Path.home())) else as_tree_path("~/nowhere/x.gms", root) == os.path.expanduser("~/nowhere/x.gms"))
        expect("standing in a folder inside the model root, `modules/...` is still read from the root; `../` and `./` from where one stands",
               from_inside == (eq, eq, "agent-folder/x/y.gms"))
        text = show_for([n, moved], edited, "equations.gms")
        expect("--for serves the notes that apply and lists the stale ones apart, with the lost line",
               text.startswith("1 note(s) about equations.gms apply to this tree; 1 more do not match it")
               and text.index(moved["id"]) < text.index("--- not served as notes") < text.index(n["id"])
               and "LOST: not in the file" in text and "STALE on this tree" in text)
        expect("--for finds a file named by its absolute path", show_for([n], root, str(root / eq)).startswith("1 note(s)"))
        text = show_stale([n, moved], edited)
        expect("--stale lists the stale notes and no others",
               text.startswith("1 note(s) do not match this tree") and n["id"] in text and moved["id"] not in text)
        many = admit(raw("Many.", [{"path": eq, "line": k, "quote": q} for k, q in
                                   ((1, "* header"), (2, "q10_land(j2) .."), (3, land["quote"]), (4, "=e="),
                                    (5, "x(j) = 1;"))]), root)
        text = show_for([many], edited, "q10_land")
        expect("--for prints a few quoted lines, the lost one first, and says how to see the rest",
               text.count("equations.gms:") == SHOWN and "and 1 more quoted lines: --show " + many["id"] in text
               and text.index("LOST") < text.index("* header"))
        expect("--show prints every quoted line", render(many, judge(many, root)).count("equations.gms:") == 5)
        crowd = [admit(raw(f"Crowd {k}.", [land]), root) for k in range(LIST_MAX + 1)]
        text = show_for(crowd, root, "vm_land")
        expect("above a handful of notes --for prints one line each and no quoted lines",
               "one line each" in text and text.count("\n") == LIST_MAX + 2 and "equations.gms:" not in text)
        expect("a moved quote is shown at its new line, and the note is marked moved",
               "(now on line 6)" in show_for([moved], shifted, "x") and "moved: its lines shifted" in show_for([moved], shifted, "x"))
        expect("an unchecked note is marked as such", "UNCHECKED" in show_for([outside], root, "magpie4"))
        expect("a recurring text whose place cannot be told says so",
               "the text stands on several lines" in show_for([recur], shifted, "pm_other"))
        expect("a changed default is named", "default realization of land: real when the note was written, other here"
               in show_for([n], switched, "vm_land"))

        # the command line
        print("--- command-line cases (their output follows) ---")
        store = base / "cli-store"

        def run_cli(*argv, at=None):
            return main(["--store", str(store), "--magpie-root", str(at or root), *argv])

        def files():
            return sorted(p.stem for p in store.glob("*.json"))

        nf = base / "new.json"
        nf.write_text(json.dumps(good), encoding="utf-8")
        expect("no arguments: exit 0 on an absent store, and nothing is created", run_cli() == 0 and not store.exists())
        expect("--add exits 0 and writes the note", run_cli("--add", str(nf)) == 0 and files() == [n["id"]])
        expect("--add of the same note again is refused, exit 1", run_cli("--add", str(nf)) == 1 and len(files()) == 1)
        nf.write_text(json.dumps({"notes": [raw("t", [dict(land, line=2)]), raw("Second.", [land])]}), encoding="utf-8")
        expect("--add of a list adds what passes, refuses the rest and exits 1", run_cli("--add", str(nf)) == 1 and len(files()) == 2)
        nf.write_text(json.dumps([dict(good, id="dup"), dict(good, id="dup")]), encoding="utf-8")
        expect("two notes with one id in one file: the second is refused", run_cli("--add", str(nf)) == 1 and files().count("dup") == 1)
        nf.write_text("{", encoding="utf-8")
        expect("--add of a file that is not JSON, or that is not there, exits 1 with a message",
               run_cli("--add", str(nf)) == 1 and run_cli("--add", str(base / "none.json")) == 1)
        expect("--for, --stale and --show exit 0", run_cli("--for", "vm_land") == 0 and run_cli("--stale") == 0
               and run_cli("--show", n["id"]) == 0)
        expect("--show of an unknown id exits 1", run_cli("--show", "nope") == 1)
        many_for = {}
        for label, argv in (("repeated", ("--for", "vm_land", "--for", eq)), ("listed", ("--for", "vm_land", eq))):
            buf = io.StringIO()
            try:
                with contextlib.redirect_stdout(buf):
                    many_for[label] = (run_cli(*argv), buf.getvalue())
            except SystemExit as stop:                   # argparse refusing the form
                many_for[label] = (stop.code, buf.getvalue())
        expect("--for takes several names, repeated or listed, and answers each (none silently dropped); a note about"
               " two of them is printed once, then named",
               len(many_for) == 2 and len(files()) >= 1
               and all(rc == 0 and "about vm_land apply" in out and f"about {eq} apply" in out
                       and ": printed above" in out and all(out.count(i + " | ") == 1 for i in files())
                       for rc, out in many_for.values()))
        out_json = base / "status.json"
        expect("--json writes the status of every note",
               run_cli("--json", str(out_json)) == 0 and json.loads(out_json.read_text())["notes"] == len(files())
               and json.loads(out_json.read_text())["read"] is True and "reason" not in json.loads(out_json.read_text()))
        nf.write_text(json.dumps(raw("Land adds up.", [dict(land, line=4)])), encoding="utf-8")
        expect("--replace adds the claim anew with its present lines and removes the old note",
               run_cli("--add", str(nf), "--replace", n["id"], at=shifted) == 0 and n["id"] not in files()
               and any(json.loads((store / (i + ".json")).read_text()).get("replaces") == n["id"] for i in files()))
        expect("--replace of an unknown id adds nothing and exits 1",
               run_cli("--add", str(nf), "--replace", "nope", at=shifted) == 1)
        victim = base / "victim.json"
        victim.write_text(json.dumps(n), encoding="utf-8")
        expect("--remove deletes only a note of the store: an unknown id or a path exits 1 and deletes nothing",
               run_cli("--remove", "nope") == 1 and run_cli("--remove", "../victim") == 1 and victim.is_file())
        before = len(files())
        expect("--remove deletes one note", run_cli("--remove", "dup") == 0 and len(files()) == before - 1)
        expect("a directory that is no model tree exits 2", main(["--store", str(store), "--magpie-root", str(store)]) == 2)
        nf.write_text(json.dumps(good), encoding="utf-8")
        expect("a named store that cannot be written: --add exits 2",
               main(["--store", str(blocked / "notes"), "--magpie-root", str(root), "--add", str(nf)]) == 2)
        (store / "bad.json").write_text("{", encoding="utf-8")
        expect("a malformed note file in the store exits 2", run_cli() == 2)
        if saved_home is None:
            os.environ.pop("HOME", None)
        else:
            os.environ["HOME"] = saved_home
    print(f"{ok}/{total} checks passed")
    return 0 if ok == total else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--for", dest="name", metavar="NAME", nargs="+", action="extend",
                    help="symbols, file names or words, one call for all (--for a b, or --for a --for b)")
    ap.add_argument("--show", metavar="ID")
    ap.add_argument("--stale", action="store_true")
    ap.add_argument("--add", metavar="FILE")
    ap.add_argument("--legacy", action="store_true", help="with --add: notes read against the code before this tool existed")
    ap.add_argument("--replace", metavar="ID", help="with --add: the note this one replaces; removed once the new one is in")
    ap.add_argument("--remove", metavar="ID")
    ap.add_argument("--personal", action="store_true",
                    help=f"read and write your own notes (${ENV}, else the two standard stores); off in a sealed copy")
    ap.add_argument("--store", help="one store directory, read and written alone, with or without --personal")
    ap.add_argument("--magpie-root")
    ap.add_argument("--json", help="with no other action: write the status of every note to this file")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    root = Path(args.magpie_root) if args.magpie_root else model_root.default_root(REPO)
    warning = model_root.elsewhere(root, args.magpie_root)
    if warning:
        print(warning, file=sys.stderr)
    if not (root / "main.gms").is_file() or not (root / "modules").is_dir():
        print("no MAgPIE tree found; pass --magpie-root", file=sys.stderr)
        return 2
    dirs, _ = store_candidates(args.store, personal=args.personal)
    off = None if dirs else off_reason(args.personal)
    if off == NOT_ASKED and (args.add or args.remove):
        print("personal notes " + NOT_ASKED_WRITE, file=sys.stderr)
        return 2
    try:
        if args.add:
            return add(args.add, root, dirs, off=off, legacy=args.legacy, replace=args.replace)
        notes = load_store(dirs)
    except ValueError as err:
        print(err, file=sys.stderr)
        return 2
    if not dirs and (args.name or args.stale or args.show or args.remove):
        print("personal notes are " + off)                 # say why, not "0 note(s)"
        return 0 if (args.name or args.stale or off == NOT_ASKED) else 1
    by_id = {n["id"]: n for n in notes}
    if args.remove:
        if args.remove not in by_id:
            print(f"no note {args.remove}", file=sys.stderr)
            return 1
        done, kept = remove(dirs, args.remove)
        for d in done:
            print(f"removed {args.remove} from {tilde(d)}")
        for d in kept:
            print(f"{args.remove} could not be removed from {tilde(d)}: it is still read", file=sys.stderr)
        return 1 if kept else 0
    if args.show:
        if args.show not in by_id:
            print(f"no note {args.show}", file=sys.stderr)
            return 1
        print(render(by_id[args.show], judge(by_id[args.show], root)))
        return 0
    if args.name:
        seen: set = set()
        print("\n\n".join(show_for(notes, root, nm, seen) for nm in args.name))
        return 0
    if args.stale:
        print(show_stale(notes, root))
        return 0
    res = summary(notes, root)
    print(status_line(res, dirs, off=off))
    if args.json:                                       # "read": false tells "no store read" from an empty store
        res = dict(res, read=bool(dirs), **({} if dirs else {"reason": off}))
        Path(args.json).write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
