#!/usr/bin/env python3
"""
build_liveness.py — pre-compute Active/Latent/Orphaned per calc* function.

AGENT.md rule 5 (capable is not active) classifies each calc* the agent answers about. Today the
agent does the three-step grep + production-script check at answer time.
Pre-computing once per build of index/r/ (gen/status.py builds it when it is missing or
stale) makes the rule "default-correct" rather than
"default-must-prove" and saves the cost on every answer.

Algorithm (rule 5, mechanized):
  1. Identify "production fulls" = the full* functions whose outputs
     appear as in_magpie=true entries in index/r/boundary.json. As of
     2026-05-05 these are {fullMAGPIE, fullCELLULARMAGPIE, fullVALIDATION}.
     Self-grounded — no hardcoding of production scope.
  2. BFS from production fulls (and from any calc_fn directly named in
     boundary.json) through `calcOutput("Token", ...)` calls in the
     cloned source, following only:
       - ungated calls, OR
       - calls inside `if (param == "value")` where "value" appears in
         a production path (magpie/scripts/{start,calibration,extra}/ or
         magpie/config/default.cfg).
  3. Classification:
       - Reachable in BFS                     → Active
       - Not reachable but has any caller     → Latent
       - No callers anywhere                  → Orphaned
  4. Branch-level Latent (a function Active overall with internal Latent
     branches) is NOT pre-computed; for one branch of a calc*, rule 5
     has the agent trace the callers in the clones itself.

Output: liveness.json in index/r/ at the top of the combined repository
(schema documented in the file's _schema_doc). It reads functions.json and
boundary.json from the same directory.

CLI:
  python3 magpie-agent/preproc/scripts/build_liveness.py                  # rebuild
  python3 magpie-agent/preproc/scripts/build_liveness.py --verbose        # progress + worked-example sample
  python3 magpie-agent/preproc/scripts/build_liveness.py --index-dir DIR  # read and write DIR instead of index/r/

Exit: 0 normal; 2 invocation error.
"""

from __future__ import annotations

import argparse
import bisect
import datetime as _dt
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
AGENT_DIR = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))
from magpie_root import magpie_root, r_index_dir  # noqa: E402

MAGPIE_DIR = magpie_root(AGENT_DIR) or AGENT_DIR.parent
SOURCES_DIR = AGENT_DIR / ".cache" / "sources"
INDEX_DIR = r_index_dir()   # index/r/ at the top of the combined repository; --index-dir names another

PRODUCTION_PATHS = [
    MAGPIE_DIR / "scripts" / "start",
    MAGPIE_DIR / "scripts" / "calibration",
    MAGPIE_DIR / "scripts" / "extra",
    MAGPIE_DIR / "scripts" / "output",   # 2026-05-08: fixes calcLandReport (Round 1 finding)
    MAGPIE_DIR / "config" / "default.cfg",
]

# 2026-05-08: detect retrieveData("FOO") calls in scripts/output/ to extend
# production_fulls beyond what boundary.json::in_magpie=true captures.
# Some full*'s (e.g. fullDOWNSCALEDMAGPIE) operate on MAgPIE outputs and so
# their products are not in_magpie=true, but they are still production-active
# via output-side dispatchers like magpie/scripts/output/extra/mrdownscale.R.
RETRIEVEDATA_RE = re.compile(
    r'retrieveData\s*\(\s*"([A-Za-z][\w.+-]*)"',
    re.DOTALL,
)

# Wrapper-dispatch detection: strings like downscaleRun(outputdir, "DOWNSCALEDMAGPIE")
# pass an uppercase token to a wrapper that dispatches retrieveData internally.
# Match any quoted uppercase token; the caller filters against the known full*
# set so we don't pick up unrelated string constants.
UPPERCASE_TOKEN_RE = re.compile(r'"([A-Z][A-Z0-9_]{2,})"')

# Match `calcOutput("Token", ...)` or `calcOutput(type = "Token", ...)`.
# Token captured exactly — madrat dispatches calcOutput("Foo") -> calcFoo.
# [A-Za-z0-9]: the type may begin with a digit (calcOutput("1stBioenergyPast")
# -> calc1stBioenergyPast); a letter-only first char missed those — the same
# B-8 gap build_index.R had (pipeline-audit R1, Lens 2).
CALCOUTPUT_RE = re.compile(
    r'calcOutput\s*\(\s*(?:type\s*=\s*)?"([A-Za-z0-9][\w.+-]*)"'
)

# Gate detection — condition-parsing helpers (see _gate_chain_by_line).
# A calcOutput call's gate is the chain of enclosing if/else-if conditions,
# found by brace-aware block scanning, NOT a fixed-line-window regex.
_IDENT_RE = re.compile(r"[A-Za-z.][\w.]*")
# `param == "value"`: one equality test (the building block of `eq` gates).
# The param group is [A-Za-z.][\w.]* so R's legal dotted identifiers
# (my.param) are captured whole, not split at the dot. (pipeline-audit R2-13.)
_COND_EQ_RE = re.compile(r'([A-Za-z.][\w.]*)\s*==\s*"([^"]*)"')
# `param %in% c("a", "b", ...)`: membership test.
_COND_IN_RE = re.compile(r'([A-Za-z.][\w.]*)\s*%in%\s*c\(([^)]*)\)')
# any double-quoted literal (used to pull values out of a c(...) list).
_COND_STR_RE = re.compile(r'"([^"]*)"')
# `name <- function(` — start of a function definition. Used to extract
# signature defaults: a gate `param == X` is reached by DEFAULT when X is
# param's default value, even if no production script sets param.
_FUNDEF_RE = re.compile(r"\w[\w.]*\s*(?:<-|=)\s*function\s*\(")


def agent_commit() -> str:
    try:
        out = subprocess.run(
            ["git", "-C", str(AGENT_DIR), "rev-parse", "HEAD"],
            check=True, capture_output=True, text=True,
        )
        return out.stdout.strip()[:12]
    except subprocess.CalledProcessError:
        return "unknown"


def caller_files() -> list[Path]:
    """All *.R files under .cache/sources/*/R/. Every R file is scanned:
    calcOutput() calls also occur in convert*/correct*/read* functions, not
    only full*/calc*/tool*. (pipeline-audit R1, Lens 1 — calcEmiMac and
    calcMacBaseLandUse were misclassified Orphaned because their only callers
    are in convert* files, which the old full/calc/tool stem filter skipped.)"""
    files: list[Path] = []
    if not SOURCES_DIR.exists():
        return files
    for pkg_dir in sorted(SOURCES_DIR.iterdir()):
        rdir = pkg_dir / "R"
        if not rdir.is_dir():
            continue
        for f in rdir.iterdir():
            if f.is_file() and f.suffix == ".R":
                files.append(f)
    return files


def _mask_for_structure(raw_lines: list[str]) -> list[str]:
    """Length-preserving mask: blank the *contents* of string literals and
    of comments (keeping the quote characters and every structural char in
    place) so that `{` `}` `(` `)` inside strings or comments cannot fool
    the block scanner. Quote state is threaded across lines so multi-line
    string literals are masked correctly. Every line keeps its length, so
    character offsets stay aligned with the raw text 1:1.
    """
    out: list[str] = []
    quote: str | None = None
    for line in raw_lines:
        chars = list(line)
        i, n = 0, len(chars)
        while i < n:
            ch = chars[i]
            if quote is not None:
                if ch == "\\":
                    chars[i] = " "
                    if i + 1 < n:
                        chars[i + 1] = " "
                    i += 2
                    continue
                if ch == quote:
                    quote = None
                else:
                    chars[i] = " "
            elif ch in ("'", '"'):
                quote = ch
            elif ch == "#":
                for j in range(i, n):
                    chars[j] = " "
                break
            i += 1
        out.append("".join(chars))
    return out


def _read_parens(masked: str, start: int) -> tuple[int, int] | None:
    """From `start`, skip whitespace, expect `(`; return (open_pos, close_pos)
    of the balanced paren group, or None if there is no `(` or it never
    closes. Operates on structure-masked text, so parens inside strings are
    already neutralised.
    """
    i, n = start, len(masked)
    while i < n and masked[i].isspace():
        i += 1
    if i >= n or masked[i] != "(":
        return None
    depth, j = 0, i
    while j < n:
        c = masked[j]
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i, j
        j += 1
    return None


def _parse_condition(text: str) -> dict:
    """Parse an R if/else-if condition into {param, op, values, raw}.

    Recognised conservatively:
      param == "v"                       -> op "eq", values ["v"]
      param == "a" || param == "b" ...   -> op "eq", values ["a","b",...]  (one param)
      param %in% c("a","b",...)          -> op "in", values [...]
    Anything else (&&, !=, !, isFALSE(), grepl(), mixed params, numeric
    comparisons, ...) is not decomposable into a value set -> op "other",
    values [] (treated as an unresolvable gate downstream).
    """
    raw = text.strip()
    inm = _COND_IN_RE.search(raw)
    if inm is not None and inm.group(0).strip() == raw:
        return {"param": inm.group(1), "op": "in",
                "values": _COND_STR_RE.findall(inm.group(2)), "raw": raw}
    eqs = _COND_EQ_RE.findall(raw)
    if eqs:
        params = {p for p, _ in eqs}
        # Accept only if the WHOLE condition is `==` tests on ONE param,
        # joined by `||` — i.e. nothing else is left after removing them.
        residue = _COND_EQ_RE.sub("", raw)
        residue = residue.replace("||", "").replace("(", "").replace(")", "")
        if len(params) == 1 and residue.strip() == "":
            return {"param": eqs[0][0], "op": "eq",
                    "values": [v for _, v in eqs], "raw": raw}
    return {"param": None, "op": "other", "values": [], "raw": raw}


def _split_top_level(s: str, sep: str) -> list[str]:
    """Split `s` on `sep`, but only at bracket-depth 0 and outside string
    literals; used to split a function arg list on its top-level commas. A
    backslash-escaped quote inside a literal does not end the literal
    (escape handling: pipeline-audit R2-13)."""
    parts: list[str] = []
    depth = 0
    quote: str | None = None
    cur: list[str] = []
    i, n = 0, len(s)
    while i < n:
        ch = s[i]
        if quote is not None:
            cur.append(ch)
            if ch == "\\" and i + 1 < n:
                cur.append(s[i + 1])
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ("'", '"'):
            quote = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        if ch == sep and depth == 0:
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
        i += 1
    parts.append("".join(cur))
    return parts


def _signature_defaults(raw_lines: list[str]) -> dict[str, str]:
    """Parse the first `name <- function(...)` definition in a file and
    return {param: default} for parameters whose default is a string
    literal. A gate `param == X` is taken by DEFAULT (so it runs in a
    standard production call) when X is param's default value — the
    parameter need not be set by any production script.

    Only the first definition is parsed (madrat convention: one calc/full
    per file); only string-literal defaults are captured (numeric / NULL /
    TRUE / c(...) defaults never match a string-equality gate)."""
    masked = "\n".join(_mask_for_structure(raw_lines))
    raw = "\n".join(raw_lines)
    m = _FUNDEF_RE.search(masked)
    if m is None:
        return {}
    span = _read_parens(masked, m.end() - 1)
    if span is None:
        return {}
    defaults: dict[str, str] = {}
    for arg in _split_top_level(raw[span[0] + 1:span[1]], ","):
        name, eq, val = arg.partition("=")
        if not eq:
            continue
        sm = re.fullmatch(r"""\s*"([^"]*)"\s*|\s*'([^']*)'\s*""", val)
        if sm is not None:
            defaults[name.strip()] = sm.group(1) if sm.group(1) is not None else sm.group(2)
    return defaults


def _gate_intervals(raw_lines: list[str]) -> list[tuple[int, int, dict]]:
    """Return one (start_char, end_char, gate) per braced if/else-if/else
    block: the char offsets of its `{` and `}` in the joined source and the
    parsed condition. Intervals are sorted outermost-first (largest span
    first) so a call's gate chain reads outermost -> innermost.

    Char offsets, not line numbers: two sibling blocks on ONE line, e.g.
    `if (c) { calcOutput(...) } else { calcOutput(...) }`, keep distinct
    ranges. The earlier line-granularity model gave a same-line call both
    branches' gates (pipeline-audit R2-12). Offsets index the
    structure-masked join, which is length-preserving, so they match the
    char positions find_calls computes for calcOutput matches.

    A single brace-aware pass over structure-masked source: every `{` opens
    a frame; if it was preceded by `if (...)` / `else if (...)` the frame
    carries the parsed condition, `else {` carries an {op:"else"} gate, and
    `function/for/while {` plus bare `{` carry no gate; `}` closes a frame.

    Known limitations (both rare in pik-piam full*/calc* sources per the
    2026-05-17 gate-pattern survey): brace-less `if` bodies and `switch()`
    arms are not modelled; a call in either reads as gated only by whatever
    braced conditional encloses it.
    """
    masked = "\n".join(_mask_for_structure(raw_lines))
    raw = "\n".join(raw_lines)

    stack: list[dict] = []                       # frames: {"gate": dict|None, "start": int}
    intervals: list[tuple[int, int, dict]] = []  # (start_char, end_char, gate)
    pending: dict | None = None                  # condition dict awaiting its `{`
    saw_else = False
    i, n = 0, len(masked)
    while i < n:
        ch = masked[i]
        if ch == "{":
            if isinstance(pending, dict):
                gate: dict | None = pending
            elif saw_else:
                gate = {"param": None, "op": "else", "values": [], "raw": "else"}
            else:
                gate = None
            stack.append({"gate": gate, "start": i})
            pending, saw_else = None, False
            i += 1
        elif ch == "}":
            if stack:
                fr = stack.pop()
                if fr["gate"] is not None:
                    intervals.append((fr["start"], i, fr["gate"]))
            pending = None
            i += 1
        elif ch.isspace():
            i += 1
        elif ch.isalpha() or ch == ".":
            m = _IDENT_RE.match(masked, i)
            word = m.group(0)
            if word == "else":
                saw_else, pending = True, None
                i = m.end()
            elif word == "if":
                span = _read_parens(masked, m.end())
                if span is not None:
                    pending = _parse_condition(raw[span[0] + 1:span[1]])
                    i = span[1] + 1
                else:
                    pending = None
                    i = m.end()
                saw_else = False
            else:
                pending, saw_else = None, False
                i = m.end()
        else:
            pending, saw_else = None, False
            i += 1

    # Outermost-first (largest span first) so a chain reads outermost -> inner.
    intervals.sort(key=lambda iv: iv[1] - iv[0], reverse=True)
    return intervals


def _gate_chain_at(intervals: list[tuple[int, int, dict]],
                   pos: int) -> list[dict]:
    """The chain of gate conditions enclosing char offset `pos`, outermost
    first. `intervals` must be sorted outermost-first, as _gate_intervals
    returns it."""
    return [gate for start, end, gate in intervals if start < pos < end]


_MADRAT_PREFIXES = ("calc", "read", "convert", "full",
                    "correct", "download", "tool", "report")


def _file_token(rel: str) -> str:
    """File path -> the calcOutput token of the function it defines, e.g.
    'mrdownscale/R/calcLandReport.R' -> 'LandReport'."""
    stem = Path(rel).stem
    for p in _MADRAT_PREFIXES:
        if stem.startswith(p) and len(stem) > len(p):
            return stem[len(p):]
    return stem


def _mask_comments_keep_len(raw_lines: list[str]) -> list[str]:
    """Blank `#` comment text with spaces (length-preserving), leaving
    string-literal contents intact — so calcOutput tokens and argument
    values stay readable while commented-out code is ignored."""
    out: list[str] = []
    quote: str | None = None
    for line in raw_lines:
        chars = list(line)
        i, n = 0, len(chars)
        while i < n:
            ch = chars[i]
            if quote is not None:
                if ch == "\\":
                    i += 2
                    continue
                if ch == quote:
                    quote = None
            elif ch in ("'", '"'):
                quote = ch
            elif ch == "#":
                for j in range(i, n):
                    chars[j] = " "
                break
            i += 1
        out.append("".join(chars))
    return out


def _read_call_args(text: str, start: int) -> str | None:
    """From `start` (a `calcOutput` position), find the call's balanced
    (...) and return the raw arg-list text inside it, or None. Quote-aware,
    so parens inside string arguments do not unbalance the scan."""
    lp = text.find("(", start)
    if lp < 0:
        return None
    depth, quote, j, n = 0, None, lp, len(text)
    while j < n:
        c = text[j]
        if quote is not None:
            if c == "\\":
                j += 2
                continue
            if c == quote:
                quote = None
        elif c in ("'", '"'):
            quote = c
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return text[lp + 1:j]
        j += 1
    return None


def _collect_arg_bindings(raw_lines: list[str]) -> set[tuple[str, str, str]]:
    """Return {(token, param, value)} for every literal argument passed in
    a calcOutput("Token", ..., param = "value", ...) call in the file. A
    gate `param == value` inside calcToken is reached in production when
    some caller passes that argument — the inter-procedural signal the
    production-script search alone cannot see."""
    text = "\n".join(_mask_comments_keep_len(raw_lines))
    out: set[tuple[str, str, str]] = set()
    for m in CALCOUTPUT_RE.finditer(text):
        token = m.group(1)
        args = _read_call_args(text, m.start())
        if args is None:
            continue
        for arg in _split_top_level(args, ","):
            am = re.fullmatch(r'\s*(\w+)\s*=\s*"([^"]*)"\s*', arg)
            if am is not None:
                out.add((token, am.group(1), am.group(2)))
    return out


def _collect_forwarding_edges(raw_lines: list[str],
                              caller_token: str) -> set[tuple[str, str, str, str]]:
    """Return {(caller_token, caller_param, callee_token, callee_arg)} for every
    calcOutput("Callee", ..., Q = ident, ...) call in the file where `ident` is
    a bare identifier (a forwarded value, not a string literal) AND `ident` is
    not reassigned anywhere in the file.

    This is the inter-procedural complement to _collect_arg_bindings, which sees
    only *literal* arguments. A literal forwarded as `param = param` through an
    enclosing function is invisible to it — which is why calcNitrogenBudgetOcean
    was false-Latent: the "Nsurplus2" literal reaches its method=="Nsurplus2"
    gate only through a datasource->datasource->method->method forwarding chain
    (fullVALIDATION -> calcValidEmissions -> calcLandEmissions ->
    calcEmisNitrogenPast -> calcEmisNitrogenOceans). (R15_infra_1.)

    The reassignment guard skips any `ident` assigned (`<-`/`<<-`) anywhere in
    the file: calcEmisNitrogenWater, for instance, TRANSFORMS its `method`
    argument (`method <- "IPCC"`) before forwarding it, so propagating the
    incoming value through it would be wrong. Over-disqualification (dropping a
    valid forwarder because a same-named local is assigned elsewhere in the
    file) only suppresses propagation — it cannot manufacture a false Active.
    """
    text = "\n".join(_mask_comments_keep_len(raw_lines))
    nonident = {"TRUE", "FALSE", "NULL", "NA", "T", "F", "Inf", "NaN"}
    edges: set[tuple[str, str, str, str]] = set()
    for m in CALCOUTPUT_RE.finditer(text):
        callee = m.group(1)
        args = _read_call_args(text, m.start())
        if args is None:
            continue
        for arg in _split_top_level(args, ","):
            am = re.fullmatch(r'\s*(\w+)\s*=\s*([A-Za-z.][\w.]*)\s*', arg)
            if am is None:
                continue
            callee_arg, ident = am.group(1), am.group(2)
            if ident in nonident:
                continue
            # reassignment guard — `ident` on the LHS of <-/<<- anywhere here
            if re.search(r'(^|[^\w.])' + re.escape(ident) + r'\s*<<?-',
                         text, re.MULTILINE):
                continue
            edges.add((caller_token, ident, callee, callee_arg))
    return edges


def _propagate_bindings(
    literal_bindings: set[tuple[str, str, str]],
    forwarding_edges: set[tuple[str, str, str, str]],
) -> set[tuple[str, str, str]]:
    """Fixpoint-expand the literal arg-binding set through parameter-forwarding
    edges. A binding (Token, param, value) means some calcOutput("Token",
    param="value") call exists; a forwarding edge (C, P, Callee, Q) means
    `calcOutput("Callee", Q = P)` sits inside calcC. So whenever (C, P, V)
    holds, (Callee, Q, V) holds too. Worklist-iterated to a fixpoint; the
    binding set is finite so this terminates. (R15_infra_1.)
    """
    bindings = set(literal_bindings)
    by_src: dict[tuple[str, str], list[tuple[str, str]]] = defaultdict(list)
    for c_tok, c_param, callee_tok, callee_arg in forwarding_edges:
        by_src[(c_tok, c_param)].append((callee_tok, callee_arg))
    queue = list(bindings)
    while queue:
        b_tok, b_param, b_val = queue.pop()
        for callee_tok, callee_arg in by_src.get((b_tok, b_param), ()):
            new = (callee_tok, callee_arg, b_val)
            if new not in bindings:
                bindings.add(new)
                queue.append(new)
    return bindings


def find_calls(production_full_files: set[str] | None = None) -> dict[str, list[dict]]:
    """Returns {token: [{file, line, gate}]}.

    Multi-line-aware: applies CALCOUTPUT_RE against the joined file text
    (re.DOTALL on `\\s*` already lets matches span newlines), then maps
    char positions back to 1-indexed line numbers via cumulative offsets.

    Comment-aware: lines starting with `#` (incl. roxygen `#'`) are masked
    to empty strings before pattern application.
    """
    production_full_files = production_full_files or set()
    by_token: dict[str, list[dict]] = defaultdict(list)
    arg_bindings: set[tuple[str, str, str]] = set()
    seed_bindings: set[tuple[str, str, str]] = set()
    forwarding_edges: set[tuple[str, str, str, str]] = set()
    for fpath in caller_files():
        try:
            raw_lines = fpath.read_text(
                encoding="utf-8", errors="replace"
            ).splitlines()
        except OSError:
            continue
        # Length-preserving comment mask: blanks comment text but keeps each
        # line's length, so a match's char position is a position in the raw
        # source, directly comparable to the gate intervals (R2-12).
        masked = _mask_comments_keep_len(raw_lines)
        # Build the joined text and a list of cumulative char offsets so we
        # can map a regex match's char position back to a 1-indexed line.
        joined = "\n".join(masked)
        # offsets[i] = char-index of start of line (i+1)
        offsets = [0]
        for line in masked:
            offsets.append(offsets[-1] + len(line) + 1)
        rel = str(fpath.relative_to(SOURCES_DIR))
        file_literals = _collect_arg_bindings(raw_lines)
        arg_bindings.update(file_literals)
        # Propagation seeds come ONLY from production full* files (R15_infra_1):
        # a literal flows in a standard run only if the full that sets it is a
        # production full. A literal in fullSCENARIOMIP/fullESM must not seed.
        if rel in production_full_files:
            seed_bindings.update(file_literals)
        # Gate of each call = the chain of enclosing if/else-if conditions,
        # found by a brace-aware block scan of the file (computed once).
        gate_intervals = _gate_intervals(raw_lines)
        # Tag each condition with default_reached (its value is the
        # enclosing function's signature default — the branch then runs
        # with no script setting the parameter) and enclosing_token (the
        # token of the function the gate sits in, for the arg-flow pass).
        sig_defaults = _signature_defaults(raw_lines)
        enclosing_token = _file_token(rel)
        forwarding_edges.update(
            _collect_forwarding_edges(raw_lines, enclosing_token))
        for _start, _end, cond in gate_intervals:
            dflt = sig_defaults.get(cond.get("param"))
            cond["default_reached"] = bool(
                dflt is not None and dflt in (cond.get("values") or []))
            cond["enclosing_token"] = enclosing_token
        for m in CALCOUTPUT_RE.finditer(joined):
            token = m.group(1)
            char_pos = m.start()
            # bisect_right(offsets, pos) gives the line number (1-indexed)
            # of the line CONTAINING char_pos.
            line_no = bisect.bisect_right(offsets, char_pos)
            if line_no < 1:
                line_no = 1
            by_token[token].append({
                "file": rel,
                "line": line_no,
                "gate": _gate_chain_at(gate_intervals, char_pos) or None,
            })
    # Inter-procedural propagation: expand the binding set through parameter-
    # forwarding edges, so a literal forwarded as `param = param` through one
    # or more enclosing functions still satisfies the gate it ultimately
    # reaches. (R15_infra_1 — calcNitrogenBudgetOcean.) Seeded ONLY from
    # production-full literals (seed_bindings): a non-production literal
    # (fullSCENARIOMIP/fullESM) must not propagate into a branch of a function
    # that production also reaches, or calcLandReportScenarioMIP false-flips
    # Active. Residual (accepted): a literal set in an Active calc and
    # forwarded multi-hop is not seeded — that under-classifies, the safe
    # direction (same failure mode as the bug this fixes, never a false Active).
    arg_bindings |= _propagate_bindings(seed_bindings, forwarding_edges)
    # Arg-flow pass: a gate `param == V` inside calcToken is satisfied when
    # some calcOutput("Token", param = "V") call passes that argument —
    # directly, or via the parameter-forwarding propagation above.
    for calls in by_token.values():
        for call in calls:
            for cond in (call["gate"] or []):
                tok = cond.get("enclosing_token")
                cond["arg_satisfied"] = any(
                    (tok, cond.get("param"), v) in arg_bindings
                    for v in (cond.get("values") or []))
    return by_token


def _appears_as_literal(value: str, text: str) -> bool:
    """True if `value` occurs as a quoted string literal ("value" or
    'value') in `text`. A precise-enough proxy for "a production script or
    config sets a parameter to this value", and immune to the substring
    false positives a bare `value in text` produces for short values
    (a one- or two-letter value otherwise matches inside countless words)."""
    return ('"' + value + '"') in text or ("'" + value + "'") in text


def production_satisfiers_for(value: str | None,
                              cache: dict[str, list[str]]) -> list[str]:
    """Return list of production paths (relative to MAGPIE_DIR) in which
    `value` appears as a quoted string literal. None value → empty list.
    Cached."""
    if value is None:
        return []
    if value in cache:
        return cache[value]
    hits: list[str] = []
    for root in PRODUCTION_PATHS:
        if not root.exists():
            continue
        if root.is_file():
            try:
                if _appears_as_literal(value, root.read_text(encoding="utf-8", errors="replace")):
                    hits.append(str(root.relative_to(MAGPIE_DIR)))
            except OSError:
                pass
            continue
        for p in root.rglob("*"):
            if not p.is_file():
                continue
            try:
                if _appears_as_literal(value, p.read_text(encoding="utf-8", errors="replace")):
                    hits.append(str(p.relative_to(MAGPIE_DIR)))
                    if len(hits) >= 5:  # cap noise
                        break
            except OSError:
                continue
        if len(hits) >= 5:
            break
    cache[value] = hits
    return hits


def _condition_status(cond: dict, cache: dict[str, list[str]]) -> str:
    """Classify one gate condition for the liveness BFS:
      'default'     — a value is the enclosing function's signature default
                      for this param, so the branch runs unless overridden,
      'arg'         — a value is passed as this argument by some
                      calcOutput("Token", param = "value") call (the
                      inter-procedural reach signal),
      'live'        — a value is set in a production script/config,
      'dead'        — every value is distinctive (>= 3 chars) and none of
                      the above — confidently not reached in production,
      'unconfirmed' — cannot tell: an `else`/`other` condition with no
                      extractable values, or a value too short (< 3 chars)
                      for a quoted-literal search to be reliable (e.g. a
                      one-letter `mode` derived from a bundle name).
    Only 'dead' makes an edge non-traversable.
    """
    if cond.get("default_reached"):
        return "default"
    if cond.get("arg_satisfied"):
        return "arg"
    values = cond.get("values") or []
    if not values:
        return "unconfirmed"
    if any(len(v) < 3 for v in values):
        return "unconfirmed"
    for v in values:
        if production_satisfiers_for(v, cache):
            return "live"
    return "dead"


def _edge_traversable(gate: list[dict] | None,
                      cache: dict[str, list[str]]) -> bool:
    """A calcOutput edge is traversable in the liveness BFS unless some
    enclosing condition is confidently 'dead'. Ungated edges, and gated
    edges whose conditions are all 'live' or 'unconfirmed', are traversable
    — the BFS errs toward Active when production-satisfaction cannot be
    proven, and the per-condition `production` tag in liveness.json flags
    the `unconfirmed` cases for manual review.
    """
    if not gate:
        return True
    return all(_condition_status(c, cache) != "dead" for c in gate)


def _emit_condition(cond: dict, cache: dict[str, list[str]]) -> dict:
    """Shape one gate condition for liveness.json, tagging it with its
    production-satisfaction status."""
    return {
        "param": cond.get("param"),
        "op": cond.get("op"),
        "values": cond.get("values") or [],
        "raw": cond.get("raw"),
        "production": _condition_status(cond, cache),
    }


def production_anchors_from_boundary(known_fulls: set[str] | None = None) -> tuple[set[str], set[str]]:
    """Read index/r/boundary.json AND magpie/scripts/output/ to identify the
    production scope.

    Returns (production_fulls, production_calc_fns):
      - production_fulls = full* function names that
        (a) produce in_magpie=true entries in boundary.json (the canonical
            "this output reaches GAMS" signal), OR
        (b) are dispatched via retrieveData("FOO") in magpie/scripts/output/
            (the output-side production path; e.g. fullDOWNSCALEDMAGPIE).
            Pattern: retrieveData("FOO") -> fullFOO. 2026-05-08 fix for
            calcLandReport (Round 1 Q6 finding).
        (c) [if known_fulls supplied] are dispatched via wrapper functions
            like downscaleRun(outputdir, "FOO") in magpie/scripts/output/,
            where "FOO" matches a known full<X> in the function index.
            Filter against known_fulls so we don't pick up unrelated
            uppercase string constants.
      - production_calc_fns = calc* function names cited as the calc layer
        for entries in (a) (when boundary.json could resolve the calc).

    Args:
      known_fulls: optional set of full* function names from
        index/r/functions.json. When supplied, enables case (c) wrapper-
        dispatch detection. Without it, only (a) and (b) are used.
    """
    bpath = INDEX_DIR / "boundary.json"
    fulls: set[str] = set()
    calcs: set[str] = set()
    if bpath.exists():
        with bpath.open(encoding="utf-8") as f:
            data = json.load(f)
        for entry in data.get("boundary", []):
            if not entry.get("in_magpie"):
                continue
            # example/test fulls (fullEXAMPLE) write a few files that land in
            # MAgPIE input dirs (fm_tau1995.cs4) but are not a production data
            # path — boundary_map_builder.R tags them
            # producer_priority=example_or_test. Skipping them keeps
            # fullEXAMPLE out of the BFS root set. (pipeline-audit R2-3.)
            if entry.get("producer_priority") == "example_or_test":
                continue
            if entry.get("producer_fn"):
                fulls.add(entry["producer_fn"])
            if entry.get("calc_fn"):
                calcs.add(entry["calc_fn"])

    # Augment with full*'s dispatched via retrieveData() or wrappers in
    # scripts/output/.
    output_root = MAGPIE_DIR / "scripts" / "output"
    if output_root.is_dir():
        for p in output_root.rglob("*.R"):
            try:
                text = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            # Pattern (b): direct retrieveData("FOO") call
            for m in RETRIEVEDATA_RE.finditer(text):
                fulls.add(f"full{m.group(1)}")
            # Pattern (c): wrapper dispatch with uppercase token, filtered
            # against known full*'s from the index.
            if known_fulls:
                for m in UPPERCASE_TOKEN_RE.finditer(text):
                    candidate = f"full{m.group(1)}"
                    if candidate in known_fulls:
                        fulls.add(candidate)

    return fulls, calcs


def build_file_to_caller(functions: list[dict]) -> dict[str, str]:
    """Map each R source file to the full*/calc* function it defines — the
    caller identity used to bucket calcOutput calls for the liveness BFS.

    The name is functions.json's parsed `name`, NOT the file stem. A file
    whose stem differs from the name it defines — mrvalidation's
    fullMADRATtoLPJml.R defines fullMADRATTOLPJML; calcValidLandPrice.R
    defines calcValidPriceLand; mrland's SOMexogenous.R defines
    calcSOMexogenous — would otherwise bucket its outgoing edges under a key
    no BFS root or callee looks up, stranding them. (pipeline-audit R2-2.)

    When a file defines several full*/calc* functions (mrdrivers packs
    calcPopulation/calcLabour/calcUrban into one file), the one whose name
    matches the file stem is the file's primary entry point and is used —
    this reproduces the prior stem-based bucketing for those files while
    fixing the stem-vs-name mismatches. With no stem match, the first
    defined name (parse order, the file's main function) is the fallback.
    """
    by_file: dict[str, list[str]] = defaultdict(list)
    for f in functions:
        if f.get("type") in ("full", "calc") and f.get("source_file"):
            by_file[f["source_file"]].append(f["name"])
    file_to_caller: dict[str, str] = {}
    for src_file, names in by_file.items():
        stem = Path(src_file).stem
        match = next((n for n in names if n.lower() == stem.lower()), None)
        file_to_caller[src_file] = match if match is not None else names[0]
    return file_to_caller


def calls_from_caller_index(
    calls: dict[str, list[dict]],
    file_to_caller: dict[str, str],
) -> dict[str, list[tuple[str, dict | None]]]:
    """Re-bucket calls by caller-function name.

    The caller of a calcOutput call is the full*/calc* function defined in
    the file the call sits in, resolved via file_to_caller (parsed name, not
    file stem — see build_file_to_caller). A call in a file that defines no
    full*/calc* function (a convert*/read*/tool* file) has no BFS caller
    node and is dropped, as before.

    Returns {caller_fn: [(callee_token, gate)]}.
    """
    out: dict[str, list[tuple[str, dict | None]]] = defaultdict(list)
    for token, call_list in calls.items():
        for c in call_list:
            caller = file_to_caller.get(c["file"])
            if caller is not None:
                out[caller].append((token, c["gate"]))
    return out


def compute_reachable(production_fulls: set[str],
                      production_calc_fns: set[str],
                      calls_from_caller: dict[str, list[tuple[str, list | None]]],
                      satisfier_cache: dict[str, list[str]]) -> set[str]:
    """BFS from production roots, following ungated or production-satisfied
    calcOutput edges. Returns the reachable set (calc<Token> function names)."""
    reachable = set(production_calc_fns)
    queue = list(production_fulls) + list(production_calc_fns)
    while queue:
        fn = queue.pop(0)
        for callee_token, gate in calls_from_caller.get(fn, []):
            callee_fn = f"calc{callee_token}"
            if callee_fn in reachable:
                continue
            if _edge_traversable(gate, satisfier_cache):
                reachable.add(callee_fn)
                queue.append(callee_fn)
    return reachable


def classify_function(fn_name: str, pkg: str,
                      calls: dict[str, list[dict]],
                      reachable: set[str],
                      satisfier_cache: dict[str, list[str]]) -> dict:
    """Classify one calc* function. Filters out self-references."""
    if not fn_name.startswith("calc"):
        return {"status": "skipped", "pkg": pkg,
                "reason": "not a calc* function"}
    token = fn_name[len("calc"):]
    raw_callers = calls.get(token, [])
    own_file_suffix = f"/R/{fn_name}.R"
    callers = [c for c in raw_callers if not c["file"].endswith(own_file_suffix)]

    caller_strs = [f"{c['file']}:{c['line']}" for c in callers]
    gates_emit = [
        {"caller": f"{c['file']}:{c['line']}",
         "conditions": [_emit_condition(cond, satisfier_cache)
                        for cond in c["gate"]]}
        for c in callers if c["gate"]
    ] or None

    if fn_name in reachable:
        status = "Active"
    elif callers:
        status = "Latent"
    else:
        status = "Orphaned"

    return {
        "status": status,
        "pkg": pkg,
        "evidence": {
            "callers": caller_strs,
            "gates": gates_emit,
        },
    }


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--verbose", action="store_true",
                        help="progress messages + worked-example sample at end")
    parser.add_argument("--index-dir", type=Path,
                        help="read functions.json/boundary.json from, and write liveness.json to, this "
                             "directory (default: index/r/ at the top of the combined repository)")
    parser.add_argument("--sources", type=Path,
                        help="the folder that holds the package clones (default: preproc/.cache/sources)")
    args = parser.parse_args(argv)
    global INDEX_DIR, SOURCES_DIR
    if args.index_dir:
        INDEX_DIR = args.index_dir.resolve()
    if args.sources:
        SOURCES_DIR = args.sources.resolve()

    fn_index = INDEX_DIR / "functions.json"
    if not fn_index.exists():
        print(f"missing: {fn_index}. From the model root, python3 magpie-agent/gen/status.py builds it.",
              file=sys.stderr)
        return 2

    with fn_index.open(encoding="utf-8") as f:
        index_data = json.load(f)
    calc_fns = [
        f for f in index_data.get("functions", [])
        if f.get("type") == "calc"
    ]
    # Build the known full* set from the function index — used by
    # production_anchors_from_boundary() for wrapper-dispatch detection.
    known_fulls = {
        f["name"] for f in index_data.get("functions", [])
        if f.get("type") == "full"
    }
    # Map each source file to the full*/calc* function it defines — the BFS
    # caller identity, by parsed name not file stem (pipeline-audit R2-2).
    file_to_caller = build_file_to_caller(index_data.get("functions", []))
    if args.verbose:
        print(f"Found {len(calc_fns)} calc* functions in functions.json")

    production_fulls, production_calc_fns = production_anchors_from_boundary(known_fulls=known_fulls)
    if args.verbose:
        print(f"Production scope from boundary.json:")
        print(f"  fulls   ({len(production_fulls)}): {sorted(production_fulls)}")
        print(f"  calc_fn ({len(production_calc_fns)}): {sorted(production_calc_fns)}")

    # Source files of the production full*s — find_calls seeds the arg-flow
    # propagation only from literals in these files (R15_infra_1).
    full_file_by_name = {
        f["name"]: f.get("source_file")
        for f in index_data.get("functions", [])
        if f.get("type") == "full"
    }
    production_full_files = {
        full_file_by_name[n] for n in production_fulls
        if full_file_by_name.get(n)
    }

    if args.verbose:
        print('Scanning caller files for calcOutput("<token>", ...) calls…')
    calls = find_calls(production_full_files)
    calls_by_caller = calls_from_caller_index(calls, file_to_caller)
    if args.verbose:
        n_sites = sum(len(v) for v in calls.values())
        print(f"  {n_sites} call sites across {len(calls)} unique tokens; "
              f"{len(calls_by_caller)} distinct caller functions")

    if args.verbose:
        print("BFS reachability from production roots…")
    satisfier_cache: dict[str, list[str]] = {}
    reachable = compute_reachable(
        production_fulls, production_calc_fns, calls_by_caller, satisfier_cache
    )
    if args.verbose:
        print(f"  {len(reachable)} calc functions reachable from production")

    if args.verbose:
        print("Classifying each calc*…")
    # Surface same-name calc* duplicates (an upstream defect; build_index.R
    # warns too). liveness.json keys classifications by name, so a duplicated
    # name yields one classification for two definitions. (pipeline-audit R2-2.)
    calc_by_name: dict[str, list[str]] = defaultdict(list)
    for fn in calc_fns:
        calc_by_name[fn["name"]].append(fn.get("source_file", "?"))
    for dup_name, dup_srcs in sorted(calc_by_name.items()):
        if len(dup_srcs) > 1:
            print(f"WARNING: calc* {dup_name} defined in {len(dup_srcs)} "
                  f"files ({', '.join(dup_srcs)}); liveness.json carries one "
                  f"classification for all. (pipeline-audit R2-2.)",
                  file=sys.stderr)
    classifications = {}
    for fn in calc_fns:
        result = classify_function(fn["name"], fn["pkg"], calls, reachable,
                                   satisfier_cache)
        classifications[fn["name"]] = result

    counts = {"Active": 0, "Latent": 0, "Orphaned": 0}
    for v in classifications.values():
        counts[v["status"]] = counts.get(v["status"], 0) + 1

    out = {
        "_schema_doc": (
            "Pre-computed Active/Latent/Orphaned per calc* function (AGENT.md "
            "rule 5, capable is not active). Active = reachable via an ungated (or production-"
            "satisfied) calcOutput chain from a production full. A production "
            "full is a full* function that either produces an in_magpie=true "
            "boundary.json entry tagged producer_priority=production "
            "(example/test producers such as fullEXAMPLE are excluded), or is "
            "dispatched via retrieveData()/wrapper calls in "
            "magpie/scripts/output/ (the output-side path, e.g. "
            "fullDOWNSCALEDMAGPIE). The resolved set for this build is listed "
            "in production_scope.fulls. Latent = has callers but not in the "
            "reachable set. Orphaned = zero callers other than itself (a "
            "self-edge in callgraph.json does not make a function non-Orphaned). "
            "Branch-level Latent (a function Active overall with internal "
            "Latent branches) is NOT captured — for one branch of a calc*, the "
            "agent traces the callers in the clones itself (rule 5). "
            "evidence.gates: one entry per conditionally-gated caller — "
            "{caller, conditions:[{param, op, values, raw, production}]}; "
            "conditions is the full enclosing if/else-if chain (outermost "
            "first); production is one of 'default' (the value is the "
            "param's function-signature default), 'arg' (the value is "
            "passed as this argument by some calcOutput call), 'live' (the "
            "value is set in a production script/config), 'unconfirmed' "
            "(value too short or condition not value-decomposable), or "
            "'dead' (distinctive value, none of the above). Only 'dead' "
            "blocks the liveness BFS."
        ),
        "captured_at": _dt.datetime.now(_dt.timezone.utc)
            .isoformat(timespec="seconds").replace("+00:00", "Z"),
        "captured_commit": agent_commit(),
        "production_scope": {
            "fulls": sorted(production_fulls),
            "calc_fns_named_in_boundary": sorted(production_calc_fns),
        },
        "count_by_status": counts,
        "classifications": classifications,
    }

    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    out_path = INDEX_DIR / "liveness.json"
    out_path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out_path.parent.name}/{out_path.name} — "
          f"{counts['Active']} Active, "
          f"{counts['Latent']} Latent, "
          f"{counts['Orphaned']} Orphaned "
          f"({sum(counts.values())} total)")

    if args.verbose:
        examples = ["calcFeedBaskets", "calcYieldsCalibrated", "calcForestFireShare"]
        print("\nWorked-example sanity check:")
        for name in examples:
            r = classifications.get(name)
            if not r:
                print(f"  {name}: not in index")
                continue
            evid = r.get("evidence", {})
            n_callers = len(evid.get("callers") or [])
            n_gates = len(evid.get("gates") or [])
            print(f"  {name:<30} {r['status']:<10} "
                  f"({n_callers} caller(s), {n_gates} gated)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
