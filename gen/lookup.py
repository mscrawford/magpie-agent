#!/usr/bin/env python3
"""lookup.py - what the GAMS code and its index hold about one name, in one answer: the first step for a name from the
model code.

    python3 magpie-agent/gen/lookup.py NAME              # at most 60 lines, then the count and the --all command
    python3 magpie-agent/gen/lookup.py NAME --all        # every line, whole
    python3 magpie-agent/gen/lookup.py --self-test

NAME is a switch, variable, parameter, scalar, equation, set, alias, macro, input file (`f10_land`, `avl_land_t.cs3`),
module or realization (`14_yields`, `managementcalib_aug19`), or another setting of config/default.cfg (`title`), in
upper or lower case: GAMS does not tell them apart. `cfg$gms$NAME`, `%NAME%`, `NAME(j,t)` and `NAME.l` ask for NAME.

It prints every kind the name has, the declarations, a switch's default and the options its comments name, an equation's
body, a set's members, the modules that fill and read an interface symbol, and every code line that names it, sorted by
what the line does with it: assigned, bounded, scaled, read, or only named in a text. Each has its file:line from the
model root and the line as it is written. Notes in brackets come before the line: a realization that is not active, a
file the active optimization never includes, a branch of a `$if` that the defaults switch off. Active means: chosen by
config/default.cfg of this tree; a run's own choice is in its config.yml and full.gms.

Every code line is read from the model files at that moment, by the reader the index is built with
(gams_index/common.py). The products of index/gams/ give the role map, the comments of config/default.cfg, the realizations
and the input files. That is sound because the index is first compared with the tree, as the status command does: a
missing or stale one is refused.

Read-only: it builds nothing, writes nothing and uses no network. A line it prints locates; the code proves (rule 2).

Exit: 0 found; 1 no such name in the GAMS code (near names are printed; the R packages and magpie4 have their own
indexes); 3 the index is missing or stale (the status command to run is printed); 2 a usage error.
"""
from __future__ import annotations

import argparse
import contextlib
import difflib
import io
import json
import re
import shlex
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
from agent_commands import exact_command  # noqa: E402
from gams_index import build as builder  # noqa: E402
from gams_index import common, sets  # noqa: E402

INDEX = REPO / "index" / "gams"
MOST = 60                                              # lines printed without --all
WIDE = 160                                             # characters of a code line printed without --all
CUT = " ... [cut]"
PRODUCTS = ("switch_index", "declarations_index", "equation_index", "sets_index", "role_map", "realization_index",
            "input_inventory", "regenerated_at_run_start")
NOT_ACTIVE = "NOT ACTIVE"
DEAD = "file not included by the active optimization"
OFF = "branch off by default"
TEST = "a test, false by default"                      # `$if "%c%" == "x"`: every run makes it, and what it guards is off
ACTIVE_LINE = ("active = chosen by config/default.cfg of this tree. main.gms, input.gms and sets can hold the last run's values; "
               "a run's own choice is in its config.yml")
BOUNDS = {"fx", "lo", "up", "l"}
SWITCH_NAME = re.compile(r"[sc]\d*m?_")                # the model's naming rule for a scalar or $setglobal switch
FILE_ENDING = re.compile(r"cs\d\w?|csv|mz|nc|put|gms|gdx|txt|opt|inc|rds|rda|mif")
RUN_START = "index/gams/regenerated_at_run_start.md"
REPORT = re.compile(r"o[vq]\d*_\w+\(")                 # what a report copy in postsolve.gms begins with
LAST = ("used at", "also named at")                    # the lists that give way first: for a set they are the whole model


def load(index: Path) -> dict[str, dict]:
    return {p: json.loads((index / f"{p}.json").read_text(encoding="utf-8")) for p in PRODUCTS}


def flat(text: str) -> str:
    return " ".join(str(text).split())


def asked(name: str) -> str:
    """The name in `cfg$gms$NAME`, `%NAME%`, `NAME(j,t)`, `NAME.l`; a file name keeps its ending."""
    x = name.strip().strip("`'\"").strip()
    x = re.sub(r"^cfg\$(gms\$)?", "", x).strip("%")
    x = re.sub(r"\s*\(.*$", "", x)
    m = re.match(r"(\w+)\.(\w+)$", x)
    return m.group(1) if m and not FILE_ENDING.fullmatch(m.group(2).lower()) else x


class Item:
    """One printed line: `file:line [notes]  the source line`. `rank` puts code that runs by default first."""
    __slots__ = ("file", "line", "notes", "text", "rank", "tail")

    def __init__(self, file: str, line: int, notes: list[str], text: str, rank: int):
        self.file, self.line, self.notes, self.text, self.rank = file, line, notes, text, rank
        self.tail = ""                                 # said after the line, never cut

    def show(self, whole: bool) -> str:
        notes = "".join(f" [{n if whole else common.clip(n, WIDE, CUT)}]" for n in self.notes)
        return f"{self.file}:{self.line}{notes}  {self.text if whole else common.clip(self.text, WIDE, CUT)}{self.tail}"


class Lookup:
    """One name in one tree. A section is (header, lines); a line is an Item or a text."""

    def __init__(self, root: Path, data: dict[str, dict]):
        self.root, self.data = root, data
        self.rows = data["realization_index"]["rows"]
        self.active = {r["module"]: r["active"] for r in self.rows}
        self.dead = {d["file"] for d in data["realization_index"]["dead_phase_files"]}
        self.regen = {}
        for i in data["regenerated_at_run_start"]["items"]:
            self.regen.setdefault(i["path"], i)
        self.phase = {p["phase"]: k for k, p in enumerate(data["realization_index"]["phase_sequence"])}   # in running order
        self.keys = {e["key"].lower(): e for e in data["switch_index"]["entries"]}
        self.selectors = {(r["key"] or "").lower(): r for r in self.rows if r["key"]}
        self.raw: dict[str, list[str]] = {}
        self.low: dict[str, str] = {}
        self.read: dict[str, common.GamsFile] = {}
        self.macros: dict | None = None
        self.globals: dict[str, list[tuple[str, str]]] = {}

    # ---- the code ----
    def files(self) -> dict[str, str]:
        """Every .gms file of the model, its text in lower case."""
        if not self.low:
            for f in common.gms_files(self.root):
                name, text = common.rel(f, self.root), common.read_text(f)
                self.raw[name], self.low[name] = text.splitlines(), text.lower()
                for m in re.finditer(r"^\s*\$setglobal[ \t]+(\w+)[ \t]*(.*?)[ \t]*$", text, re.I | re.M):
                    self.globals.setdefault(m.group(1).lower(), []).append((name, m.group(2)))
            self.macros = common.tree_macros({f: self.raw[f] for f, x in self.low.items() if "$macro" in x})
        return self.low

    def code(self, f: str) -> common.GamsFile:
        if f not in self.read:
            self.files()
            self.read[f] = common.GamsFile(self.raw[f], self.macros)
        return self.read[f]

    def places(self, low: str) -> list[tuple[str, common.Mention]]:
        return [(f, m) for f, x in self.files().items() if low in x for m in self.code(f).mentions.get(low, [])]

    def value(self, f: str, name: str) -> str | None:
        """%name% in file f under the defaults: config/default.cfg first, for it is written over the model's files at a
        run's start; else the $setglobal of the same realization, of code that is active, of any code."""
        low = name.lower()
        if low not in self.globals:
            return f"%{name}%"                         # declared nowhere: GAMS compares the text as it is written
        if low in self.keys:
            v = self.keys[low]["value"].strip()
            return v[1:-1] if v[:1] in "\"'" and v[-1:] == v[:1] else v if re.match(r"[\w.+-]*\Z", v) else None
        got = [(g, v) for g, v in self.globals.get(low, []) if "%" not in v]      # not `$setglobal phase %1`
        here = f.rsplit("/", 1)[0]
        for fits in (lambda g: g.rsplit("/", 1)[0] == here, lambda g: not self.state(g), lambda g: True):
            for g, v in got:
                if fits(g):
                    return v.strip("\"'")
        return None

    def state(self, f: str) -> str:
        """Core, a module's module.gms, the active realization, or one that is not active."""
        parts = f.split("/")
        if parts[0] != "modules" or len(parts) < 4 or parts[2] == "input":
            return ""
        return "" if self.active.get(parts[1]) == parts[2] else f"{NOT_ACTIVE}: {'/'.join(parts[1:3])}"

    def order(self, f: str) -> int:
        """Where a file stands in a run: its phase; nl_fix and the like run inside solve."""
        name = f.rsplit("/", 1)[-1][:-4]
        return self.phase.get("solve" if name.startswith("nl_") else name, len(self.phase))

    def key(self, x: Item) -> tuple:
        """Code that runs by default first; a folder's files in the order in which they run."""
        return x.rank, x.file.rpartition("/")[0], self.order(x.file), x.file, x.line

    def notes(self, f: str, n: int, st=None) -> tuple[list[str], int]:
        """(what the reader must know of this line's state, its rank)."""
        out, rank = [], 0
        if self.state(f):
            out, rank = [self.state(f)], 3
        elif f in self.dead:
            out, rank = [DEAD], 2
        branches = self.code(f).branches[n - 1] if f in self.low else ()
        values = [(b, b.on(lambda name: self.value(f, name))) for b in branches]
        own = self.raw[f][n - 1].lstrip().lower().startswith("$if") if branches else False
        off = [b for b, on in values if on is False]
        if off:
            out.append(OFF if off[0].line == n and own else f"{OFF}: {off[0].text}")
            rank = rank or 1
        else:
            out += [f"only if: {b.text}" for b, on in values if on is None and not (b.line == n and own)]
        if f in self.low and not (st is not None and st.what == "macro"):
            out += [f"in the body of the macro {m['name']}: runs where the macro is called" for m in self.code(f).macros.values()
                    if m["line"] <= n <= m["end"]]
        if st is not None and st.kind == "equation":
            out.append(f"in equation {st.name}, lines {st.line} to {st.end}")
        elif st is not None and st.line < st.end and st.kind != "declaration":
            out.append(f"part of the statement in lines {st.line} to {st.end}")
        if st is not None and st.guard:
            out.append("in " + "; ".join(st.guard))
        return out, rank

    def item(self, f: str, n: int, first: list[str] = (), st=None, end: int = 0, text: str | None = None) -> Item:
        """The line as it is written, blanks collapsed; `end`: the statement's lines up to there, comments left out."""
        notes, rank = self.notes(f, n, st)
        if end > n:                                    # the whole statement is printed
            notes = [x for x in notes if not x.startswith("part of the statement in lines")]
        if text is None:
            clean = common.strip_comments(self.raw[f]) if end > n else self.raw[f]
            text = flat(" ".join(clean[n - 1:max(n, end)]))
        return Item(f, n, [*first, *([f"to line {end}"] if end > n else []), *notes], text, rank)

    def cfg(self, n: int) -> Item:
        f = "config/default.cfg"
        if f not in self.raw:
            self.raw[f] = common.read_lines(self.root / f)
        return Item(f, n, [], flat(self.raw[f][n - 1]), 0)

    def names(self) -> dict[str, str]:
        """Every name the index holds: lower case -> as declared."""
        d, out = self.data, {}
        si, sets = d["switch_index"], d["sets_index"]
        got = [e["key"] for e in si["entries"]]
        got += [s["name"] for k in ("no_cfg_key_switches", "no_cfg_key_switches_inactive", "settings") for s in si[k]]
        got += [s["name"] for g in d["declarations_index"]["groups"] for s in g["symbols"]]
        got += [s["name"] for s in d["declarations_index"]["others"]]
        got += [q["name"] for f in d["equation_index"]["files"] for q in f["equations"]]
        got += [s["name"] for s in sets["static"] + sets["other"]] + [a for x in sets["aliases"] for a in x["alias"]]
        got += [x["file"] for m in d["input_inventory"]["modules"] for li in m["lists"] for x in li["files"]]
        for r in self.rows:
            got += [r["module"], *(x for x in (r["key"], r["active"]) if x), *r["alternatives"]]
        for n in got:
            out.setdefault(n.lower(), n)
        return out

    # ---- the sections ----
    def switch(self, low: str) -> list:
        """What config/default.cfg and the start scripts say of a key, and the realizations of a module's selector."""
        S, si = [], self.data["switch_index"]
        e, row = self.keys.get(low), self.selectors.get(low)
        if e:
            S.append(("default", [self.cfg(e["line"])]))
        bare = [self.cfg(x["line"]) for x in si["bare_assignments"] if x["name"].lower() == low]
        if bare:
            S.append(("line of config/default.cfg without `cfg$gms$`: it sets an R variable and never reaches GAMS", bare))
        plain = [self.cfg(x["line"]) for x in si["settings"] if x["name"].lower() == low]
        if plain:
            S.append(("setting `cfg$" + low + "` of config/default.cfg, for the R scripts and not for GAMS", plain))
            key = re.match(r"\s*cfg\$(\w+)", self.raw["config/default.cfg"][plain[0].line - 1]).group(1)
            S.append(("search for all its readers, to run in the model root", [f"git grep --untracked -nwF 'cfg${key}' scripts start.R output.R"]))
        named = self.start(r"cfg\$" + ("" if plain else r"gms\$") + re.escape(low) + r"\b")
        if named:
            S.append(("named in scripts/start_functions.R, which runs before GAMS: read there what it does with it", named))
        if row:
            S.append((f"realizations of {row['module']}", self.realizations(row)))
        return S

    def start(self, pat: str) -> list[Item]:
        f = "scripts/start_functions.R"
        if f not in self.raw:
            self.raw[f] = common.read_lines(self.root / f) if (self.root / f).is_file() else []
        return [Item(f, n, [], flat(x), 0) for n, x in enumerate(self.raw[f], 1)
                if re.search(pat, x.split("#")[0], re.I)]

    def options(self, low: str) -> list:
        e = self.keys.get(low) or next((x for x in self.data["switch_index"]["bare_assignments"] if x["name"].lower() == low), None)
        if not e:
            return []
        told = [flat(x) for x in [*e["comment_before"], *e["comment_after"], e["note"]] if flat(x)]
        return [("options, as the comments of config/default.cfg name them (a comment can lag the code)", told or ["none named"])]

    def realizations(self, row: dict) -> list[str]:
        return [f"active: {row['active']}  (modules/{row['module']}/{row['active']}/)"] + \
               [f"{NOT_ACTIVE}: {a}  (modules/{row['module']}/{a}/)" for a in row["alternatives"]]

    def module(self, low: str) -> tuple[list[str], list]:
        """A module's folder name, or the name of a realization, which several modules can share (`off`)."""
        kinds, L, rows = [], [], []
        for r in self.rows:
            key = r["key"] or r["module"]
            if low == r["module"].lower():
                kinds.append(f"module; its selector is {key}")
                rows.append(r)
            for x in [r["active"], *r["alternatives"]]:
                if x and x.lower() == low:
                    L.append(f"{r['module']}/{x}: " + ("active" if x == r["active"] else NOT_ACTIVE)
                             + f", chosen by the switch {key}")
                    rows.append(r)
        if L:
            kinds.append("realization of " + (f"module {rows[0]['module']}; its selector is {rows[0]['key'] or rows[0]['module']}"
                                              if len(L) == 1 else f"{len(L)} modules"))
        S = [("realization of this name", L)] if L else []
        if len(rows) == 1:
            S += self.switch((rows[0]["key"] or rows[0]["module"]).lower())
        return kinds, S

    def rewritten(self, paths: list[str]) -> list:
        """The files among `paths` that a run's start can write anew."""
        L = [f"{p}: can be rewritten at a run's start ({self.regen[p]['where']}); the conditions are in {self.repo_path(RUN_START)}"
             for p in dict.fromkeys(paths) if p in self.regen]
        return [("rewritten", L)] if L else []

    def repo_path(self, f: str) -> str:
        return f"magpie-agent/{f}"

    def includes(self, test) -> list[tuple[str, int, str, common.Statement | None]]:
        """(file, line, path, the declaration it stands in) of the $include lines whose path passes `test`."""
        return [(f, n, p[2:] if p.startswith("./") else p, st) for f, x in self.files().items() if "$include" in x
                for p, n, st in self.code(f).includes if test(p)]

    def input_file(self, low: str) -> tuple[list[str], list]:
        name = low.rsplit("/", 1)[-1]

        def fits(x: str) -> bool:
            x = x.lower().rsplit("/", 1)[-1]
            return not x.endswith(".gms") and name in (x, x.rsplit(".", 1)[0])
        lists, paths, listed = [], [], []
        for m in self.data["input_inventory"]["modules"]:
            for li in m["lists"]:
                for x in li["files"]:
                    if fits(x["file"]):
                        listed.append(x["file"].rsplit("/", 1)[-1])
                        note = f" [{self.state(li['list'])}]" if self.state(li["list"]) else ""
                        h = f", header names {flat(x['origin'])}" if x.get("origin") else ""
                        lists.append(f"{li['list']}{note}  lists {x['file']}: "
                                     + (f"on disk{h}" if x["present"] else "not on disk (input data not downloaded?)"))
        at = []
        text = [f for f, x in self.files().items() if name in x]
        for f in text:
            for p, n, st in self.code(f).includes:
                if fits(p):
                    x = self.item(f, n)
                    x.tail = f"  (fills {st.what} {st.name})" if st is not None else ""
                    at.append(x)
                    paths.append(p[2:] if p.startswith("./") else p)
        paths += [p for p in self.regen if fits(p)]
        S = [("listed in", lists), *self.rewritten(paths), ("included at", at)]
        S = [s for s in S if s[1]]
        if S and not at:
            S.append(("included at", [f"nowhere: no GAMS file includes {' or '.join(dict.fromkeys(listed))}. An R script can read it: search scripts/, start.R and output.R"]))
        return (["input file"], S) if S else ([], [])

    def earlier(self, f: str, st, lists: list) -> str:
        """The place of the last active list of this set that this one replaces: `$onMultiR` is on, `lists` holds another."""
        multi = re.findall(r"(?im)^\$(on|off)multi(r?)\b", "\n".join(self.raw[f][:st.line]))
        if not multi or "".join(multi[-1]).lower() != "onr":
            return ""
        at = sorted((self.order(g), g.startswith("modules/"), g, s.line) for g, s in lists if not self.notes(g, s.line)[1])
        k = [x[2:] for x in at].index((f, st.line)) if not self.notes(f, st.line)[1] else 0
        return f"{at[k - 1][2]}:{at[k - 1][3]}" if k else ""

    def members(self, f: str, st, lists: list) -> list:
        """A set's list as declared, in full tuples; the lists of a `$if` that the defaults switch off are only counted.
        `lists`: every declaration of the set with a list."""
        on, off, conds = [], [], []
        for line, _, text in st.lists:
            branches = self.code(f).branches[line - 1]
            states = [b.on(lambda name: self.value(f, name)) for b in branches]
            (off if False in states else on).append((line, text))
            if False not in states:
                conds += [b.text for b in branches if b not in self.code(f).branches[st.line - 1]]
        got = list(dict.fromkeys(t for _, text in on for t in sets.tuples(text)))
        dom = f"({flat(st.domain)})" if st.domain else ""
        notes = "".join(f" [{x}]" for x in self.notes(f, st.line)[0])
        head = f"members of {st.name}{dom} at {f}:{st.line}{notes}"
        if conds:
            head += ", the list under " + " and ".join(f"`{x}`" for x in conds)
        if not got:
            heir = next((x.name for x in self.code(f).statements if x.stray == st.name and x.lists), None)
            S = [(f"{head} (none)", [
                f"the comma in its text ends the entry: the list after it belongs to a new set, `{heir}`" if heir else
                "no list in the declaration: " + ("see `filled from the file`" if st.includes else
                                                  "filled by a statement, if one is listed under `assigned at`; else empty")])]
        else:
            dims, L, line = len(got[0]), [], ""
            for m in sets.spelled(got):                # lines of members, so that a cut leaves whole lines
                if line and len(line) + len(m) > 110:
                    L.append(line)
                    line = ""
                line += m + ", "
            word = {1: "member", 2: "pair"}.get(dims, "tuple") + "s" * (len(got) > 1)
            n = len({t[0].lower() for t in got})
            first = f", {n} first element" + "s" * (n > 1) if dims > 1 else ""
            old = self.earlier(f, st, lists)
            old = old and f", under $onMultiR: this list REPLACES the one at {old}"
            S = [(f"{head} ({len(got)} {word}{first}){old}", [*(x.rstrip() for x in L), line[:-2]])]
        if off:
            S.append((f"lists of {st.name} under a `$if` that is off by default",
                      [f"{len(off)} in {f}, lines {off[0][0]} to {off[-1][0]}: read them there"]))
        return S

    def find(self, name: str) -> tuple[str, str, list] | None:
        """(the name as declared, its kinds, the sections), or None."""
        low, kinds, S = name.lower(), [], []
        got = self.places(low) if re.match(r"\w+\Z", low) else []
        real = [(f, m) for f, m in got if not (m.role == "text" or m.percent)]
        decl = [(f, m) for f, m in got if m.role == "declared"]
        alias = [(f, m) for f, m in got if m.role == "alias"]
        percent = any(m.statement.what.startswith("$") for _, m in decl) or low in self.selectors       # $setglobal, $set
        names_symbol = bool(alias) or any(not m.statement.what.startswith("$") for _, m in decl)
        whats = list(dict.fromkeys(m.statement.what for _, m in sorted(
            decl, key=lambda x: (self.notes(x[0], x[1].line)[1], x[0], x[1].line))))
        form = " and ".join(whats)
        nokey = percent and low not in self.selectors or "scalar" in whats and SWITCH_NAME.match(low) \
            and any(f.endswith("/input.gms") or f == "main.gms" for f, _ in decl)
        S += self.switch(low)
        if low in self.selectors:
            kinds.append("module selector")
            kinds += [w for w in whats if not w.startswith("$")]
        elif low in self.keys:
            kinds.append(f"switch ({form})" if form else "switch")
        elif nokey:
            kinds.append(f"{form} without a key in config/default.cfg")
        else:
            kinds += whats
        if alias and "set" not in whats:
            kinds.append("alias of a set")
        if any(x["name"].lower() == low for x in self.data["switch_index"]["settings"]):
            kinds.append("setting of config/default.cfg")
        more, sections = self.module(low)
        kinds += more
        S += sections
        more, files = self.input_file(low)
        kinds += more
        is_switch = (low in self.keys or percent or bool("scalar" in whats and SWITCH_NAME.match(low))) \
            and not (percent and names_symbol)
        if not decl and low in self.keys and low not in self.selectors:
            S.append(("declared", ["nowhere in the GAMS code: no $setglobal, scalar or set of this name"]))
        if decl or alias or any(m.percent for _, m in got) or real and low in self.keys \
                or any(m.role in ("assigned", "equation") for _, m in real):
            S += self.uses(low, got, is_switch, percent, names_symbol)
        elif low in self.keys:
            S.append(("read at", ["nowhere in the GAMS code"]))
        if not kinds:
            if not any(m.role in ("assigned", "equation") for _, m in real):
                return None
            kinds.append("a name the code assigns and never declares")
        S += files + self.options(low)
        shown = decl[0][1].name if decl else alias[0][1].name if alias else self.names().get(low, name)
        return shown, " and ".join(kinds), [(h, sorted(L, key=self.key) if L and isinstance(L[0], Item) else L) for h, L in S if L]

    def uses(self, low: str, got: list, is_switch: bool, percent: bool, names_symbol: bool) -> list:
        """The code lines that name it, each in one list, by what the statement does with the name."""
        by: dict[tuple[str, int], list] = {}
        for f, m in got:
            if not m.percent and m.role != "declared" and percent and not names_symbol and (low in self.selectors or m.role == "text"):
                continue                                # a selector's or $setglobal's name as an ordinary word (`cost`)
            by.setdefault((f, m.line), []).append(m)
        declared, aliases, bound, scale, assigned, read, text, eqs, own = [], [], [], [], [], [], [], {}, []
        inside: set[tuple[str, int]] = set()
        members, files = [], []
        lists = [(f, m.statement) for f, m in got if m.role == "declared" and m.statement.what == "set" and m.statement.lists]
        for (f, n), L in by.items():
            roles = {m.role for m in L}
            if "equation" in roles:
                st = next(m.statement for m in L if m.role == "equation")
                own.append((f, st))
                inside.update((f, k) for k in range(st.line, st.end + 1))
            for m in L:
                if m.role in ("left", "right", "head") and not is_switch:
                    _, sides, at = eqs.setdefault((f, m.statement.line), (m.statement, set(), set()))
                    sides.add(m.role)
                    at.add(m.line)
                    inside.update((f, k) for k in range(m.statement.line, m.statement.end + 1))
        for (f, n), L in by.items():
            here = {m.role: m for m in reversed(L)}
            writes = [m for m in L if m.role == "assigned"]
            if "declared" in here:
                st = here["declared"].statement
                note = [st.what] + ([f"declared by accident: the comma in the text of {st.stray} starts a new entry"]
                                          if st.stray else []) + (["also assigned on this line"] if writes else [])
                declared.append(self.item(f, n, note, st, st.end if st.what in ("macro", "model") else 0))
                if st.what == "set":
                    members += [(self.notes(f, st.line)[1], self.order(f), x) for x in self.members(f, st, lists)]
                files += [(f, line, p) for p, line in st.includes]
            elif "alias" in here:
                aliases.append(self.item(f, n))
            elif writes:
                attrs = sorted({m.attr for m in writes if m.attr})
                by_macro = sorted({m.macro for m in writes if m.macro})
                note = " ".join(f".{a}" for a in attrs) + (f" by the macro {by_macro[0]}" if by_macro else "")
                into = bound if BOUNDS & set(attrs) else scale if attrs == ["scale"] else assigned
                st = writes[0].statement
                end = max(m.statement.end for m in writes) if st.kind == "assignment" else st.end if st.kind == "macro" else 0
                into.append(self.item(f, n, [flat(note)] if note.strip() else [], st, end))
            elif (f, n) in inside:
                continue
            elif roles_read(here):
                x = self.item(f, n, (), next(m.statement for m in L if m.role != "text"))
                chain = self.code(f).branches[n - 1]

                def of(name):
                    return self.value(f, name)
                # the test itself is made when no branch around it is off and none before it in its chain holds
                if any(y.startswith(OFF) for y in x.notes) and not any(b.line < n and b.on(of) is False for b in chain) and any(
                        b.line == n and b.test != "else" and f"%{low}%" in b.text.lower()
                        and not any(b.value(t, of) for t in b.before) for b in chain):
                    x.notes = [TEST if y.startswith(OFF) else y for y in x.notes]
                read.append(x)
            else:
                text.append(self.item(f, n))
        filled = {(f, n) for f, n, _ in files}
        text = [x for x in text if (x.file, x.line) not in filled]
        S = [("declared", declared), ("filled from the file", [self.item(f, n) for f, n, _ in files]),
             *self.rewritten([p[2:] if p.startswith("./") else p for _, _, p in files]), *self.run_start(low, got),
             *(x for *_, x in sorted(members, key=lambda y: y[:2])), ("alias of the same set", aliases), *self.role_map(low)]
        for f, st in sorted(own, key=lambda x: (self.notes(x[0], x[1].line)[1], x[0], x[1].line)):
            notes = "".join(f" [{x}]" for x in self.notes(f, st.line)[0])
            S.append((f"defined at {f}:{st.line}{notes}, to line {st.end}",
                      [x.rstrip() for x in self.raw[f][st.line - 1:st.end] if x.strip()]))
            keys = [k for k in dict.fromkeys(re.findall(r"\w+", st.sides[0].lower())) if k in self.keys and k not in self.selectors]
            if keys:
                S.append(("defaults of the switches in its condition", [self.cfg(self.keys[k]["line"]) for k in keys]))
        words = (("left", "left side"), ("right", "right side"), ("head", "domain or condition"))
        S.append(("in equations", [self.item(f, n, text=f"{st.name}: " + ", ".join(w for r, w in words if r in sides)
                                             + ("" if at == {n} else f"; named at line {', '.join(map(str, sorted(at)))}"))
                                   for (f, n), (st, sides, at) in eqs.items()]))
        S += [("bounds, fixings and start values (.l)", bound), ("solver scaling", scale), ("assigned at", assigned)]
        both = {(f, n) for (f, n), L in by.items() if any(m.percent for m in L)}
        if percent and names_symbol:                    # a selector and a set of one name: %name% apart from the set's uses
            S += self.read_at([x for x in read if (x.file, x.line) in both])
            S.append(("used at", [x for x in read if (x.file, x.line) not in both]))
        elif is_switch:
            S += self.read_at(read)
        else:
            unread = re.match(r"(?!o)[a-z]+\d*_", low) and not any(roles_read({m.role: m}) for _, m in got) and any(
                m.role == "declared" and m.statement.what in ("parameter", "table") for _, m in got)     # `o`: made for the report
            S.append(("used at", ["nowhere in the GAMS code: no equation and no statement reads it"] if unread else read))
        S.append(("also named at (in a text, as a label, in the list of a model, in the domain of a declaration, or as a macro's own parameter)", text))
        return S

    def read_at(self, read: list[Item]) -> list:
        """The reads of a switch, with the number that a default run compiles."""
        if not read:
            return [("read at", ["nowhere in the GAMS code"])]
        off = sum(x.rank == 3 for x in read)
        dead = sum(x.rank == 2 for x in read)
        test = sum(x.rank == 1 and TEST in x.notes for x in read)
        branch = sum(x.rank == 1 for x in read) - test
        counts = ((len(read) - off - dead - branch - test, "compiled in a default run"),
                  (test, "in a `$if` test that a default run makes and that is false"), (branch, "in a branch that is off by default"),
                  (off, "in a realization that is not active"), (dead, "in a file the active optimization never includes"))
        return [(f"read at ({', '.join(f'{n} {what}' for n, what in counts if n)})", read)]

    def run_start(self, low: str, got: list) -> list:
        """A set declared in a part of a file that the start scripts write anew."""
        L = []
        for f, m in got:
            if m.role == "declared" and m.statement.what == "set" and f in self.regen:
                if any(a < m.line < b for a, b, _ in self.code(f).sections):
                    L.append(f"{f}, line {m.line}: a run's start rewrites this part when it downloads input data "
                             f"({self.regen[f]['where']}); a run's members are in its full.gms")
        return [("set written by the start scripts", L)] if L else []

    def role_map(self, low: str) -> list:
        whole = {k.lower(): v for k, v in self.data["role_map"]["whole"].items()}.get(low)
        if not whole:
            return []
        mods = {r["module"].split("_")[0]: r["module"] for r in self.rows}
        fill, read, off_fill, off_read = (", ".join(mods.get(m, m) for m in x[k]) for x in (whole, whole["elsewhere"])
                                          for k in ("populated_by", "read_by"))
        apart = "; ".join(f"{w} by {x}" for w, x in (("filled", off_fill), ("read", off_read)) if x)
        return [("modules in a default run (filled by: an `=e=` equation with it on the left side as the variable it determines, an "
                 "assignment or .fx, also by a macro; read by: any other use; setting its .lo, .up, .l or .scale, and the copies for the report, count as neither)",
                 ["filled by: " + (fill or "no module; a file, a bound, a start value or the solver can set it: see the other lists"),
                  "read by: " + (read or "no module"),
                  *([f"only in code that a default run leaves out: {apart}"] if apart else [])])]

    def near(self, name: str) -> list[str]:
        names, low = self.names(), name.lower()
        core = low.split("_", 1)[-1]
        got = [n for n in names if len(low) > 3 and (low in n or (len(core) > 3 and core in n.split("_")))]
        got = sorted(got, key=lambda n: (-difflib.SequenceMatcher(None, low, n).ratio(), n))
        got += [n for n in difflib.get_close_matches(low, names, n=8, cutoff=0.7) if n not in got]
        return [names[n] for n in got[:8]]

    def count(self, low: str) -> int:
        """Code lines, comments left out, that hold the word."""
        pat = re.compile(r"(?<!\w)" + re.escape(low) + r"(?!\w)", re.I)
        return sum(bool(pat.search(x)) for f, t in self.files().items() if low in t for x in common.strip_comments(self.raw[f]))


def roles_read(here: dict) -> bool:
    return any(r in here for r in ("read", "left", "right", "head"))


def shares(sections: list, room: int) -> list[int]:
    """How many lines of each section to print when they do not all fit: a long list gives way before a short one, and
    the lists of plain uses before the others."""
    sizes = [min(len(L), 12) if h.startswith(LAST) else len(L) for h, L in sections]
    cap = max(sizes)
    while cap > 1 and sum(min(s, cap) for s in sizes) + len(sections) > room:
        cap -= 1
    out = [min(s, cap) for s in sizes]
    for k, (_, L) in enumerate(sections):              # what is left of the room, to the first lists that can use it
        more = min(len(L) - out[k], room - sum(out) - len(sections))
        out[k] += max(0, more)
    return out


def cut(sections: list, room: int) -> tuple[list[str], int]:
    """The sections as lines, at most `room` of them, and how many lines were left out."""
    out, left = [], 0
    while len(sections) * 2 > room:                    # more lists than fit with one line each: the last go
        left += 1 + len(sections[-1][1])
        sections = sections[:-1]
    for (head, L), n in zip(sections, shares(sections, room)):
        out.append(f"{head} ({n} of {len(L)} shown):" if n < len(L) else f"{head}:")
        out += [f"  {x.show(False) if isinstance(x, Item) else x}" for x in L[:n]]
        left += len(L) - n
    return out, left


def answer(root: Path, index: Path, name: str, show_all: bool, repo: Path = REPO) -> tuple[str, int]:
    state, why = builder.check_index(index, root)
    if state != "fresh":
        cmd = exact_command(repo, root, "gen/status.py")
        return (f"lookup: no answer: the GAMS index is {state} ({why}). Run `{cmd}` from the model root, then this command "
                "again.\n"), 3
    look = Lookup(root, load(index))
    want = asked(name)
    file = name.strip().strip("`'\"")                   # `reg.2ndgen_x` is a file without its ending, not an attribute of `reg`
    if "." in file and look.input_file(file.lower())[0]:
        want = file
    found = look.find(want)
    if found is None:
        near, n = look.near(want), look.count(want) if want else 0
        return (f"{want or name}: no such name in the GAMS index.\n"
                + (f"near names: {', '.join(near)}\n" if near else "near names: none\n")
                + (f"{n} lines of the GAMS code hold this word, as the element of a set, a GAMS word or a text.\n" if n else "")
                + "This index covers the GAMS code only (main.gms, core/, modules/, config/default.cfg), not R functions, "
                "R packages or magpie4: for those see magpie-agent/index/r/ and magpie-agent/index/magpie4/.\n"
                "Absent from the index is not absent from the code. Search it from the model root with "
                f"`git grep --untracked -nwi -e {shlex.quote(want or name)} main.gms start.R output.R core modules config scripts` "
                "(input data are not searched).\n"), 1
    shown, kind, sections = found
    head = [f"{shown}: {kind}" + (f"  (asked: {name})" if want != name else ""), ACTIVE_LINE]
    if show_all:
        return "\n".join(head + [x for h, L in sections for x in (
            f"{h}:", *(f"  {y.show(True) if isinstance(y, Item) else y}" for y in L))]) + "\n", 0
    for k, (h, L) in enumerate(sections):               # the copies of a variable or an equation for the report: only counted
        copies = [x for x in L if h == "used at" and isinstance(x, Item) and x.file.endswith("/postsolve.gms") and REPORT.match(x.text)]
        if len(copies) > 2:
            sections[k:k + 1] = [*([(h, rest)] if (rest := [x for x in L if x not in copies]) else []),
                                 ("used for the report", [f"{len(copies)} report copies (ov_, oq_ in postsolve.gms): see --all"])]
            break
    total = len(head) + sum(1 + len(L) for _, L in sections)
    body, left = cut(sections, max(MOST - len(head), total if total <= MOST else 0))
    own = () if index == repo / "index" / "gams" else ("--index", index)
    cmd = exact_command(repo, root, "gen/lookup.py", shown, "--all", *own)
    end = ""
    if left:
        end = f"{left} more lines, not shown: do not guess them. `{cmd}` prints all, each line whole\n"
    elif any(CUT in x for x in body):
        end = f"lines that end in {CUT.strip()} are cut: `{cmd}` prints them whole\n"
    return "\n".join(head + body) + "\n" + end, 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name", nargs="?", metavar="NAME", help="a switch, variable, parameter, equation, set or input file")
    ap.add_argument("--all", action="store_true", help=f"print every line (default: at most {MOST})")
    ap.add_argument("--magpie-root", type=Path, help="the model root (default: the model you stand in, else the one above this repository)")
    ap.add_argument("--index", type=Path, help="the GAMS index (default: index/gams in this repository)")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if not a.name:
        ap.error("a NAME is needed")
    from status import default_root
    root = default_root(a.magpie_root)
    if not (root / "main.gms").is_file():
        ap.error(f"no main.gms in {root}: give the model root with --magpie-root")
    text, rc = answer(root, (a.index or INDEX).resolve(), a.name, a.all)
    sys.stdout.write(text)
    return rc


# ---- self-test ----
def self_test() -> int:
    from gams_index.selftest import write_fixture
    bad = []
    count = 0

    def expect(what: str, ok) -> None:
        nonlocal count
        count += 1
        print(f"{'ok  ' if ok else 'FAIL'} {what}")
        if not ok:
            bad.append(what)

    def section(text: str, head: str) -> list[str]:
        """The lines under the first header that starts with `head`."""
        out, on = [], False
        for x in text.splitlines():
            if x.startswith("  "):
                if on:
                    out.append(x.strip())
            elif on:
                break
            else:
                on = x.startswith(head)
        return out

    with tempfile.TemporaryDirectory() as td:
        root = Path(td).resolve() / "model"
        write_fixture(root)
        repo = root / "magpie-agent"
        (repo / "gen").mkdir(parents=True)
        real = root / "modules/14_yields/real_a"
        # a name used in more places than fit: 80 lines of one parameter, and a set, a bound and an equation elsewhere
        many = "".join(f"pm_x(j) = pm_x(j) + {i};\n" for i in range(80))
        (root / "modules/14_yields/real_b/preloop.gms").write_text(many, encoding="utf-8")
        with (real / "sets.gms").open("a", encoding="utf-8") as fh:
            fh.write("sets\n dyn14(j) filled by a statement\n;\n")
        with (real / "preloop.gms").open("a", encoding="utf-8") as fh:
            fh.write("dyn14(j) = yes;\np14_area(j,kcr) = 1;\n* p14_area named in a comment\n")
        with (root / "modules/14_yields/input/files").open("a", encoding="utf-8") as fh:
            fh.write("f14_absent.cs3\n")
        with (real / "sets.gms").open("a", encoding="utf-8") as fh:
            fh.write("set twice14 two lists / one, two /;\n")
        with (real / "input.gms").open("a", encoding="utf-8") as fh:
            fh.write("$onMultiR\nset twice14 two lists / two /;\n$offMulti\n")
        (root / "modules/14_yields/real_b/sets.gms").write_text("set twice14 two lists / three /;\n", encoding="utf-8")
        with (real / "declarations.gms").open("a", encoding="utf-8") as fh:
            fh.write("parameters\n p14_unread(j) read by nothing (1)\n;\n")
        with (real / "preloop.gms").open("a", encoding="utf-8") as fh:
            fh.write("p14_unread(j) = 1;\n")
        with (real / "presolve.gms").open("a", encoding="utf-8") as fh:
            fh.write("p14_unread(j) = 2;\nloop (t,\n if (s14_nokey = 1,\n  pm_x(j) = 4;\n );\n);\n")
        (real / "postsolve.gms").write_text("p14_unread(j) = 3;\n" + "".join(
            f' ov_yld(j,"{k}") = vm_yld.{a}(j);\n' for k, a in (("level", "l"), ("marginal", "m"), ("upper", "up"), ("lower", "lo"))), encoding="utf-8")
        with (root / "config/default.cfg").open("a", encoding="utf-8") as fh:
            fh.write("# * how the R scripts take it\n\ncfg$gms$c14_r_only <- 1\n")
        (root / "scripts").mkdir(exist_ok=True)
        with (root / "scripts/start_functions.R").open("a", encoding="utf-8") as fh:
            fh.write('stop("set cfg$gms$s14_dead_key <- 1")\nif (cfg$gms$c14_r_only == 1) f()\nname <- cfg$title\ncfg$gms$s14_nokey <- 3\n')
        look_names = ("pm_x", "vm_yld", "p14_area", "kcr", "j", "s14_grouped_b", "c14_guarded", "f14_yields", "twice14", "p14_unread")
        index = repo / "index" / "gams"
        with contextlib.redirect_stdout(io.StringIO()):
            builder.build(root, index, sha="fixture")

        def go(name, *more):
            return answer(root, index, name, "--all" in more, repo)

        def line(f, start, nth=1):
            """file:line of the nth line of a fixture file that starts with `start`, found here without the index."""
            got = [n for n, x in enumerate((root / f).read_text(encoding="utf-8").splitlines(), 1)
                   if x.strip().startswith(start)]
            return f"{f}:{got[nth - 1]}"
        A, inp = "modules/14_yields/real_a", "modules/14_yields/real_a/input.gms"

        t, rc = go("s14_grouped_b")
        expect("a switch: kind, default and options from config/default.cfg, both declarations (the one in a realization "
               "that is not active is marked), and where it is read; exit 0",
               rc == 0 and t.startswith("s14_grouped_b: switch (scalar)\n" + ACTIVE_LINE + "\n")
               and section(t, "default") == [line("config/default.cfg", "cfg$gms$s14_grouped_b") + "  cfg$gms$s14_grouped_b <- 2"]
               and any("options: 1 = linear, 2 = sigmoid" in x for x in section(t, "options"))
               and section(t, "declared")[0].startswith(line(inp, "s14_grouped_b") + " [scalar]  ")
               and section(t, "declared")[1].startswith("modules/14_yields/real_b/input.gms:2 [scalar] [NOT ACTIVE: 14_yields/real_b]")
               and any(x.startswith(line(f"{A}/preloop.gms", "if (s14_grouped_b")) for x in section(t, "read at")))
        t, rc = go("yields")
        expect("a module's selector: the active realization, and the others as NOT ACTIVE; the module's folder and a "
               "realization's name give the same",
               rc == 0 and "yields: module selector" in t
               and section(t, "realizations") == ["active: real_a  (modules/14_yields/real_a/)",
                                                  "NOT ACTIVE: real_b  (modules/14_yields/real_b/)"]
               and all(section(go(x)[0], "realizations") == section(t, "realizations") for x in ("14_yields", "real_b")))
        t, rc = go("s14_dead_key")
        expect("a key of default.cfg that no GAMS code declares or reads: said so",
               rc == 0 and section(t, "declared")[0].startswith("nowhere in the GAMS code")
               and section(t, "read at") == ["nowhere in the GAMS code"])
        t, rc = go("VM_YLD")
        expect("a variable, asked for in upper case: declaration, its equations, and its bounds with attribute, condition and "
               "whether the file is included",
               rc == 0 and t.startswith("vm_yld: ") and section(t, "declared")[0].startswith(line(f"{A}/declarations.gms", "vm_yld"))
               and [x.split("  ")[1] for x in section(t, "in equations")] == ["q14_yield: left side", "q14_cap: left side"]
               and any(x.startswith(line(f"{A}/presolve.gms", "vm_yld.up") + " [.up]  ") and "$(ord(j) = 1)" in x
                       for x in section(t, "bounds"))
               and any("nl_fix.gms:1 " in x and "not included by the active optimization" in x for x in section(t, "bounds")))
        t, rc = go("q14_yield")
        expect("an equation: its lines, whole, with the first and last line number",
               rc == 0 and t.startswith("q14_yield: equation\n")
               and f"defined at {line(f'{A}/equations.gms', 'q14_yield(j2)')}, to line 7:" in t
               and '* f14_yields(j2,"%c14_after%");' in t)
        t, rc = go("p14_area")
        expect("a parameter: declaration and the line that assigns it; a comment that names it is not listed",
               rc == 0 and t.startswith("p14_area: parameter\n")
               and section(t, "assigned at") == [line(f"{A}/preloop.gms", "p14_area") + "  p14_area(j,kcr) = 1;"]
               and "comment" not in t)
        t, rc = go("f14_x.cs3")
        expect("an input file named with its ending", rc == 0 and t.startswith("f14_x.cs3: input file\n"))
        real_file = real / "input.gms"
        with real_file.open("a", encoding="utf-8") as fh:
            fh.write('$include "./modules/14_yields/input/j.14_more.csv"\n')
        with contextlib.redirect_stdout(io.StringIO()):
            builder.build(root, index, sha="fixture")
        expect("a file with a dot in its name, asked without its ending, is not taken for an attribute of the set j",
               go("j.14_more")[0].startswith("j.14_more: input file\n") and go("j.l")[0].startswith("j: set"))
        t, rc = go("f14_x")
        t2, rc2 = go("npi_ndc_aff_pol.cs3")
        t3, rc3 = go("f14_absent.cs3")
        t4, rc4 = go("f14_yields")
        expect("a table: the file that fills it, and not the file of the next table; an input file: the line that includes it, the "
               "table it fills, the list that names it, and whether it is on disk",
               rc == rc2 == rc3 == rc4 == 0 and section(t, "filled from the file") ==
               [line(inp, '$include "./modules/14_yields/input/f14_x.cs3"') + '  $include "./modules/14_yields/input/f14_x.cs3"']
               and section(t2, "included at")[0].endswith("(fills table f14_pol)")
               and section(t2, "rewritten")[0].startswith("modules/14_yields/input/npi_ndc_aff_pol.cs3: can be rewritten at a run's start")
               and "magpie-agent/index/gams/regenerated_at_run_start.md" in section(t2, "rewritten")[0]
               and section(go("f14_pol")[0], "rewritten") == section(t2, "rewritten")
               and section(t3, "listed in")[0].startswith("modules/14_yields/input/files  lists f14_absent.cs3: not on disk")
               and t4.startswith("f14_yields: parameter and input file\n")
               and section(t4, "listed in")[0].startswith("modules/14_yields/input/files  lists f14_yields.cs3: on disk"))
        t, rc = go("kpr14")
        t2, rc2 = go("dyn14")
        t3, rc3 = go("j2")
        expect("a set: its members and where; one filled by a statement: its declaration and the statement; an alias: what "
               "it is an alias of",
               rc == rc2 == rc3 == 0 and section(t, "declared")[0].startswith(line(f"{A}/sets.gms", "kpr14") + " [set]  ")
               and section(t, f"members of kpr14(kall14) at {line(f'{A}/sets.gms', 'kpr14')} (2 members)") == ["a1, a2"]
               and section(t2, "assigned at") == [line(f"{A}/preloop.gms", "dyn14") + "  dyn14(j) = yes;"]
               and "dyn14(j) filled by a statement" in t2 and "(none):" in t2 and t3.startswith("j2: alias of a set\n")
               and any(x.endswith("  alias(j,j2);") for x in section(t3, "alias")))
        t = go("cell")[0]
        expect("a mapping: its pairs, whole, and the number of first elements",
               section(t, "members of cell") == ["A.c1, A.c2, B.c3"] and "(3 pairs, 2 first elements):" in t)
        # every printed place holds the name, and every printed text is the source line, or its uncut beginning
        wrong = []
        for x in (*look_names, "f14_x.cs3"):
            for y in (*go(x)[0].splitlines(), *go(x, "--all")[0].splitlines()):
                m = re.match(r"  (\S+\.(?:gms|cfg|R)):(\d+)((?: \[(?:[^\[\]]|\[[^\[\]]*\])*\])*)  (.*)", y)
                if not m:
                    continue
                src = (root / m[1]).read_text(encoding="utf-8").splitlines()
                at = re.search(r"; named at line ([\d, ]+)$", m[4])
                held = [src[int(k) - 1].lower() for k in (at[1].split(", ") if at else [m[2]])]
                start = m[4].split(CUT)[0].split("  (fills ")[0]
                if not all(x.split(".")[0] in h for h in held) or not (re.match(r"\w+: (left|right|domain)", m[4]) or "[to line" in m[3]
                                                                      or flat(src[int(m[2]) - 1]).startswith(start)):
                    wrong.append((x, y))
        expect(f"every place printed for {len(look_names) + 1} names holds the name, the `named at line` numbers of an equation too, and "
               f"every text is the source line or its uncut beginning{f': {wrong[:3]}' if wrong else ''}", not wrong)
        t = go("pm_x")[0]
        expect("an `if` inside a `loop`: both conditions stand beside the statement, and the outer one beside the `if`",
               any("presolve.gms" in x and "[in loop(t); if (s14_nokey = 1)]" in x for x in section(t, "assigned at"))
               and any("presolve.gms" in x and "[in loop(t)]" in x for x in section(go("s14_nokey")[0], "read at")))
        t = go("twice14")[0]
        expect("two lists of one set under $onMultiR: the later one says that it replaces the earlier; a list of a realization that is "
               "not active comes after both, and its set carries the mark",
               [x for x in t.splitlines() if x.startswith("members of")] == [
                   f"members of twice14 at {line(f'{A}/sets.gms', 'set twice14')} (2 members):",
                   f"members of twice14 at {line(inp, 'set twice14')} (1 member), under $onMultiR: this list REPLACES the one at "
                   f"{line(f'{A}/sets.gms', 'set twice14')}:",
                   "members of twice14 at modules/14_yields/real_b/sets.gms:1 [NOT ACTIVE: 14_yields/real_b] (1 member):"])
        t, t2 = go("s14_dead_key")[0], go("c14_r_only")[0]
        said = "named in scripts/start_functions.R, which runs before GAMS: read there what it does with it"
        expect("a key that the start script only names in a message, and one that it reads: its lines, with no claim that it writes them",
               len(section(t, said)) == 1 and "stop(" in section(t, said)[0] and section(t2, said)[0].endswith("if (cfg$gms$c14_r_only == 1) f()")
               and section(t2, "read at") == ["nowhere in the GAMS code"] and "written" not in t + t2)
        expect("a comment one empty line above its key is shown among the options",
               "* how the R scripts take it" in section(t2, "options"))
        t = go("p14_unread")[0]
        expect("a parameter that nothing reads: said; its files stand in the order in which they run",
               section(t, "used at") == ["nowhere in the GAMS code: no equation and no statement reads it"]
               and [x.split("/")[3].split(":")[0] for x in section(t, "assigned at")] == ["preloop.gms", "presolve.gms", "postsolve.gms"])
        t = go("s14_yld_past_switch")[0]
        expect("a switch in an equation: the equation's name stands beside the line",
               any("[in equation q14_yield, lines 5 to 7]" in x for x in section(t, "read at")))
        t = go("vm_yld")[0]
        expect("copies for the report are counted in one line, and --all prints them",
               section(t, "used for the report") == ["4 report copies (ov_, oq_ in postsolve.gms): see --all"] and "ov_yld" not in t
               and go("vm_yld", "--all")[0].count("ov_yld(") == 4)
        t = go("c14_guarded")[0]
        expect("a branch: the condition of a `$if` that the defaults switch off is said beside the line",
               any("[branch off by default: $else of $ifthen" in x for x in section(t, "read at"))
               and " 1 in a branch that is off by default" in t)
        for x in ("c14_guarded", "s14_grouped_b", "c14_scen", "s14_nokey"):
            t = go(x, "--all")[0]
            head = next(y for y in t.splitlines() if y.startswith("read at ("))
            expect(f"{x}: the four numbers of `read at` add up to the lines below it",
                   sum(map(int, re.findall(r"\d+(?= compiled| in a)", head))) == len([y for y in section(t, "read at") if ".gms:" in y]))
        same = [go(x)[0].split("\n")[1:] for x in ("vm_yld", "vm_yld.l", "VM_YLD(j)", "`vm_yld.fx(j)`")]
        same2 = [go(x)[0].split("\n")[1:] for x in ("c14_scen", "%c14_scen%", "cfg$gms$c14_scen")]
        expect("NAME.l, NAME(j), %NAME% and cfg$gms$NAME ask for NAME, and the answer says what was asked",
               all(x == same[0] for x in same) and all(x == same2[0] for x in same2) and "(asked: vm_yld.l)" in go("vm_yld.l")[0])
        t, t2 = go("m_cap")[0], go("title")[0]
        expect("a macro, and a setting of config/default.cfg that is no switch",
               t.startswith("m_cap: macro\n") and section(t, "declared")[0].startswith("core/macros.gms:1 [macro]")
               and t2.startswith("title: setting of config/default.cfg\n") and 'cfg$title <- "run_old_may18"' in t2)
        expect("a setting: its lines of the start script, and a whole search command for the rest",
               section(t2, said) == [f"{line('scripts/start_functions.R', 'name <- cfg$title')}  name <- cfg$title"]
               and "  git grep --untracked -nwF 'cfg$title' scripts start.R output.R" in t2)
        expect("a switch without a key in config/default.cfg: the line of the start script that sets it",
               section(go("s14_nokey")[0], said)[0].endswith("cfg$gms$s14_nokey <- 3"))
        expect("an input file that is listed and that no GAMS file includes: said",
               section(go("f14_absent.cs3")[0], "included at")[0].startswith("nowhere: no GAMS file includes f14_absent.cs3.") and "no GAMS file includes" not in go("f14_x")[0])
        with (root / "config/default.cfg").open("a", encoding="utf-8") as fh:
            fh.write('cfg$gms$c14_tested <- "a"\ncfg$gms$c14_nowhere <- "a"\n')
        with (real / "preloop.gms").open("a", encoding="utf-8") as fh:
            fh.write('$setglobal c14_tested a\n$if "%c14_tested%" == "b" p14_area(j,kcr) = 2;\n'
                     '$ifthen "%c14_tested%" == "a" p14_area(j,kcr) = 4;\n$elseif "%c14_tested%" == "c" p14_area(j,kcr) = 6;\n$else p14_area(j,"%c14_tested%") = 5;\n$if "%c14_tested%" == "d" p14_area(j,kcr) = 7;\n$endif\n'
                     '$if "%c14_nowhere%" == "a" p14_area(j,kcr) = 3;\np14_area(j,kcr) = s14_grouped_b\n  + 1;\n'
                     'q14_switched(j)$(s14_grouped_b = 1) .. vm_yld(j) =e= 1;\n')
        with (root / "core/macros.gms").open("a", encoding="utf-8") as fh:
            fh.write("$macro m_two(x) x = s14_grouped_b \\\n + 1 \\\n + s14_grouped_b\n")
        with contextlib.redirect_stdout(io.StringIO()):
            builder.build(root, index, sha="fixture")
        expect("a `$if` test that is false by default is counted as a test and not as a branch that is off",
               "1 in a `$if` test that a default run makes and that is false" in go("c14_tested")[0]
               and "[a test, false by default]" in go("c14_tested")[0])
        expect("an `$elseif` after a branch that holds, the statement behind an `$else`, and a `$if` in a branch that is off: not a test",
               len([x for x in go("c14_tested")[0].splitlines() if ("$else p14" in x or "$elseif" in x or '== "d"' in x) and "[branch off by default" in x
                    and "a test" not in x]) == 3)
        expect("a read line that goes on in the next line says so; a key without $setglobal decides no branch",
               any("[part of the statement in lines " in x for x in section(go("s14_grouped_b")[0], "read at"))
               and "[a test, false by default]" in go("c14_nowhere")[0])
        expect("an equation under a switch: the switch's line of config/default.cfg stands below it",
               section(go("q14_switched")[0], "defaults of the switches")[0].endswith("cfg$gms$s14_grouped_b <- 2"))
        expect("each line of a macro's body, the last one included, says that it runs where the macro is called",
               sum("[in the body of the macro m_two: runs where the macro is called" in x for x in go("s14_grouped_b")[0].splitlines()) == 2)
        long = "p14_area(j,kcr) = " + " + ".join(["123456789"] * 30) + ";"
        with (real / "preloop.gms").open("a", encoding="utf-8") as fh:
            fh.write(long + "\n")
        with contextlib.redirect_stdout(io.StringIO()):
            builder.build(root, index, sha="fixture")
        t, t2 = go("p14_area")[0], go("p14_area", "--all")[0]
        expect("a line that is cut ends in a mark, and the answer's last line says how to see it whole; --all cuts nothing",
               any(x.endswith(CUT) for x in t.splitlines()) and "are cut: `" in t.splitlines()[-1] and long not in t
               and long in t2 and "[cut]" not in t2)

        t, rc = go("pm_x")
        whole, _ = go("pm_x", "--all")
        cut_line = t.splitlines()[-1]
        n = len(whole.splitlines())
        short = t.splitlines()[:-1]
        expect("above 60 lines: at most 60, then the number left, `do not guess them` and the exact --all command, which "
               "prints every line; every list still has a line, active code before code that is not active",
               rc == 0 and n > 100 and len(short) <= MOST and re.match(r"\d+ more lines, not shown: do not guess them\. ", cut_line)
               and int(cut_line.split()[0]) == n - len(short)
               and "`python3 magpie-agent/gen/lookup.py pm_x --all` prints all" in cut_line
               and "not shown" not in whole and whole.count("[NOT ACTIVE: 14_yields/real_b]") == 80
               and [x.split(" (")[0].rstrip(":") for x in short if not x.startswith("  ")]
               == [x.split(" (")[0].rstrip(":") for x in whole.splitlines() if not x.startswith("  ")]
               and [NOT_ACTIVE in x for x in section(whole, "assigned at")]
               == sorted(NOT_ACTIVE in x for x in section(whole, "assigned at")))
        ends = {x.split()[0] for x in whole.splitlines() if x.startswith("  ") and re.match(r"\S+\.gms:\d+$", x.split()[0])}
        files = {f: (root / f).read_text(encoding="utf-8").splitlines() for f in {e.split(":")[0] for e in ends}}
        expect("every file:line it prints for a name stands in the tree, from the model root, and names it (an equation's "
               "is its first line)",
               len(ends) > 100 and all("pm_x" in " ".join(files[f][int(n_) - 1:int(n_) + 2])
                                       for f, n_ in (e.split(":") for e in ends)))

        t, rc = go("kcs14")
        (real / "equations.gms").open("a", encoding="utf-8").write("q14_sum(j2) .. vm_yld(j2) =g=\n  sum(kcs14, 1);\n")
        with contextlib.redirect_stdout(io.StringIO()):
            builder.build(root, index, sha="fixture")
        t2, rc2 = go("kcs14")
        expect("a set used inside an equation: that equation is listed, with the side (the equation index lists no set)",
               rc == rc2 == 0 and set(section(t2, "also named at")) - set(section(t, "also named at"))
               == set() and section(t2, "in equations") == [line(f"{A}/equations.gms", "q14_sum") + "  q14_sum: right side; named at line 12"]
               and section(t2, "used at") == section(t, "used at"))

        t, rc = go("vm_yield")
        t2, rc2 = go("calcYields")
        expect("a name that is not in the index: said, near names, the index covers GAMS only, exit 1; no near name: none",
               rc == rc2 == 1 and "vm_yield: no such name in the GAMS index" in t and "vm_yld" in t.split("near names: ")[1].splitlines()[0]
               and "GAMS code only" in t and "not R functions" in t2 and "Absent from the index is not absent from the code" in t2)

        before = {p: p.stat().st_mtime_ns for p in sorted(root.rglob("*"))}
        go("vm_yld")
        expect("read-only: no file of the tree or the index is written", before == {p: p.stat().st_mtime_ns for p in sorted(root.rglob("*"))})
        (real / "equations.gms").open("a", encoding="utf-8").write("* edited\n")
        t, rc = go("vm_yld")
        shutil.rmtree(index)
        t2, rc2 = go("vm_yld")
        expect("a stale index, and a missing one: refused with the status command to run, nothing of the index printed, exit 3",
               rc == rc2 == 3 and "is stale (the model tree changed" in t and "is missing" in t2
               and all("`python3 magpie-agent/gen/status.py`" in x and "declarations.gms" not in x for x in (t, t2)))

        # the hub and the index rule name this command as the first step, and warn of every search program
        hub = flat((REPO / "AGENT.md").read_text(encoding="utf-8"))
        rule = flat((REPO / "rules" / "the_index.md").read_text(encoding="utf-8"))
        expect("the hub and rules/the_index.md name `python3 magpie-agent/gen/lookup.py NAME` as the first step for a name",
               all(re.search(r"(?i)\bfirst\b[^.]{0,120}`python3 magpie-agent/gen/lookup\.py NAME`|"
                             r"`python3 magpie-agent/gen/lookup\.py NAME`[^.]{0,120}\bfirst\b", x) for x in (hub, rule)))
        expect("the hub's warning about search tools that skip git-ignored folders names every program, not only Claude Code's",
               "Claude Code's `grep` and `rg`" not in hub
               and re.search(r"(?i)search (tools|programs) of (every|any) program", hub))
    print(f"{count - len(bad)}/{count} checks passed")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
