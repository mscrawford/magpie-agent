"""gams_index.runscripts - the runscript layer: what real scenario runs actually set.

Per R script under scripts/ (every directory: start/, start/projects/, start/extra/, projects/,
output/, the helpers): every `setScenario(cfg, c(...))` call, its arguments matched by name
(`cfg=`, `scenario=`, `scenario_config=`) or else by position as R does (literal columns; bare
variables, flagged with their loop vector; any other expression `unresolved`, never mined for
quoted columns; a `scenario_config` path recorded, never a column), every `cfg$gms$X <- value` /
`= value` / `cfg$gms[["X"]]` assignment at the start of a line or after `{`, `;`, `if (...)` or
`for (...)` on it, but never inside a string (loop-variable values tagged `unresolved:<var>` with the
loop's literal vector when one is visible - only inside that loop's body: a loop variable used
after its loop is resolved as any other variable), multi-line `cfg$input <- c(...)` blocks, and
`source()`d helpers. Plus config/scenario_config.csv and config/projects/*.csv rendered column -> key = value,
so a `setScenario(cfg, c("SSP2","NDC"))` string resolves to the keys it sets.

Known limits (R is read with patterns, not parsed; three audits, 2026-10-25/26, found these with planted input; only the
last occurs in the tree at 2c02843ec): a loop header, a literal or a setScenario call on a line that continues a multi-line
call is not seen; a multi-line value that starts on such a line can be joined with the next statement; nested loops over
the same name, a `for` inside an expression, a `}` inside a string in a loop body and a `cfg <- setScenario(...)` as a
loop's one-statement body are resolved approximately; a variable used after its loop is `unresolved`, not its last
element; a `for` header that spans lines is not seen as a loop, so its variable is reported `unresolved`
(`scripts/start/projects/paper_peatlandTax.R`). Treat a surprising runscript-layer value as a lead and read the script.

Audit L2-5/L5-6: the prototype captured 0 of 298 setScenario calls in 38 of 43 project scripts,
printed loop-variable names as values, truncated multi-line cfg$input blocks, skipped the six
top-level scripts, and counted 451 non-gms fields in its "1,727 cfg assignments".
"""
from __future__ import annotations

import re
from pathlib import Path

from .common import read_lines, rel

SETSCEN_CALL_RE = re.compile(r"setScenario\s*\(")
SETSCEN_FORMALS = ("cfg", "scenario", "scenario_config")
NAMED_ARG_RE = re.compile(r"^\s*([A-Za-z_.][\w.]*)\s*=(?!=)\s*(.*?)\s*$", re.S)
R_LITERAL_RE = re.compile(r'^"([^"]*)"$|^\'([^\']*)\'$')
R_NAME_RE = re.compile(r"^[A-Za-z_.][\w.]*$")
ASSIGN_RE = re.compile(r'cfg\$(gms\$(\w+)|gms\[\["(\w+)"\]\]|(\w+))\s*(<-|=)(?!=)\s*')
IF_RE = re.compile(r"(?<![\w.])(?:if|for)\s*\(")
ELSE_RE = re.compile(r"(?<![\w.])else(?![\w.])")
FOR_RE = re.compile(r"for\s*\(\s*(\w+)\s+in\s+(c\((.*?)\)|[\w$]+)\s*\)")
LITERAL_ASSIGN_RE = re.compile(r'(?:^|\)\s*|\{\s*|;\s*)(\w+)\s*(<-|=)\s*("[^"]*"|-?\d+(?:\.\d+)?|TRUE|FALSE)\s*(?:$|;|\})')
SOURCE_RE = re.compile(r'source\s*\(\s*"([^"]+)"')


def _strip_comment(line: str) -> str:
    q: str | None = None
    for i, ch in enumerate(line):
        if ch in "\"'":
            q = None if q == ch else (q or ch)
        elif ch == "#" and q is None:
            return line[:i]
    return line


def _string_states(raw: list[str]) -> list[list[str | None]]:
    """For every character of every line, the R string it sits in (`"` or `'`), or None outside
    strings. A string may span lines (a multi-line `stop("...")` message), so the state carries
    from one line to the next; a backslash escapes the next character inside a string, and a `#`
    outside a string ends the line's code."""
    out: list[list[str | None]] = []
    q: str | None = None
    for line in raw:
        st: list[str | None] = []
        i = 0
        comment = False
        while i < len(line):
            ch = line[i]
            if comment:
                st.append(None)
            elif q is not None:
                st.append(q)
                if ch == "\\" and i + 1 < len(line):
                    st.append(q)
                    i += 2
                    continue
                if ch == q:
                    q = None
            elif ch in "\"'":
                q = ch
                st.append(q)
            else:
                if ch == "#":
                    comment = True
                st.append(None)
            i += 1
        out.append(st)
    return out


def _match_paren(s: str, i: int) -> int:
    """Index of the parenthesis closing the one at s[i], quote-aware; -1 when it does not close."""
    depth, q = 0, None
    k = i
    while k < len(s):
        ch = s[k]
        if q:
            if ch == "\\":
                k += 2
                continue
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return k
        k += 1
    return -1


def _split_top(s: str) -> list[str]:
    """Split an argument list at the commas outside parentheses, brackets and quotes."""
    parts, depth, q, cur = [], 0, None, ""
    k = 0
    while k < len(s):
        ch = s[k]
        if q:
            if ch == "\\" and k + 1 < len(s):
                cur += s[k:k + 2]
                k += 2
                continue
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif ch == "," and depth == 0:
            parts.append(cur.strip())
            cur = ""
            k += 1
            continue
        cur += ch
        k += 1
    if cur.strip():
        parts.append(cur.strip())
    return parts


def _setscenario_args(text: str) -> dict[str, str] | None:
    """The arguments of the first `setScenario(...)` call in `text`, matched to the formals
    (cfg, scenario, scenario_config) by name first and then by position, as R matches them."""
    m = SETSCEN_CALL_RE.search(text)
    if not m:
        return None
    close = _match_paren(text, m.end() - 1)
    if close < 0:
        return None
    named: dict[str, str] = {}
    positional: list[str] = []
    for a in _split_top(text[m.end():close]):
        nm = NAMED_ARG_RE.match(a)
        if nm and nm.group(1) in SETSCEN_FORMALS:
            named[nm.group(1)] = nm.group(2)
        else:
            positional.append(a)
    for formal in SETSCEN_FORMALS:
        if formal not in named and positional:
            named[formal] = positional.pop(0)
    return named


def _scenario_parts(arg: str, loops: dict[str, str]) -> tuple[list[str], list[dict], list[str]]:
    """(columns, variables, unresolved) of a setScenario `scenario` argument: a quoted literal is a
    column, a bare name is a variable (with the loop vector it varies over, if any), anything else
    (a call, an index, `$`) is unresolved - never mined for quoted substrings."""
    a = arg.strip()
    elems = _split_top(a[2:-1]) if a.startswith("c(") and _match_paren(a, 1) == len(a) - 1 else [a]
    cols, variables, unres = [], [], []
    for e in elems:
        lm = R_LITERAL_RE.match(e)
        if lm:
            cols.append(lm.group(1) if lm.group(1) is not None else lm.group(2))
        elif R_NAME_RE.match(e):
            variables.append({"name": e, "loop_values": loops.get(e)})
        elif e:
            unres.append(" ".join(e.split()))
    return cols, variables, unres


def _value_end(s: str, start: int) -> int:
    """End of an assignment's value: the first `;`, unmatched `}` or `else` outside brackets and
    quotes. An `else` ends the value only when the value opened no `if` of its own: in
    `if (c) cfg$gms$x <- "a" else cfg$gms$x <- "b"` it ends `"a"` (fix-audit LOW-3a), in
    `cfg$gms$x <- if (c) "a" else "b"` it belongs to the value."""
    depth, q = 0, None
    ifs = 0
    k = start
    while k < len(s):
        ch = s[k]
        if q:
            if ch == "\\":
                k += 2
                continue
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]":
            depth -= 1
        elif ch == "}":
            if depth == 0:
                return k
            depth -= 1
        elif ch == ";" and depth == 0:
            return k
        elif depth == 0 and ch in "ie" and not (k > 0 and (s[k - 1].isalnum() or s[k - 1] in "._")):
            if re.match(r"if(?![\w.])", s[k:]):
                ifs += 1
            elif ELSE_RE.match(s, k):
                if ifs == 0:
                    return k
                ifs -= 1
        k += 1
    return len(s)


def _assign_starts(line: str, states: list[str | None]) -> list[int]:
    """Positions where a `cfg$...` assignment may start on a comment-stripped line: the line's
    first non-blank character, or right after a `{`, a `;`, an `else` or the closing parenthesis of
    an `if (...)` or a `for (...)` header (a brace-less loop body on the header's line) - each
    outside any string (a string may have opened on an earlier line)."""
    def outside(k: int) -> bool:
        return k >= len(states) or states[k] is None

    def skip(k: int) -> int:
        while k < len(line) and line[k] in " \t":
            k += 1
        return k
    starts = [skip(0)]
    for k, ch in enumerate(line):
        if ch in "{;" and outside(k):
            starts.append(skip(k + 1))
    for m in IF_RE.finditer(line):
        if outside(m.start()):
            close = _match_paren(line, m.end() - 1)
            if close > 0:
                starts.append(skip(close + 1))
    for m in ELSE_RE.finditer(line):
        if outside(m.start()):
            starts.append(skip(m.end()))
    return sorted({s for s in starts if s < len(line) and outside(s)})


def _loop_body_end(lines: list[str], states: list[list[str | None]], i: int, c: int) -> tuple[int, int]:
    """(line, column) of the last character of the body of a `for (...)` header that ends at
    lines[i][c]. A body that opens with `{` ends at the brace that closes it; a brace-less body is
    the single statement that follows (on the header's line or the next non-blank one), up to a
    top-level `;`, an unmatched closing bracket or the end of the line where its brackets balance.
    Quote-aware; a body that never closes runs to the end of the file (audit 2026-10-25 fix round,
    MEDIUM-1: the loop vector was used for the rest of the file)."""
    def outside(l: int, k: int) -> bool:
        return k >= len(states[l]) or states[l][k] is None
    l, k = i, c
    while l < len(lines):
        while k < len(lines[l]) and lines[l][k] in " \t":
            k += 1
        if k < len(lines[l]):
            break
        l, k = l + 1, 0
    if l >= len(lines):
        return (len(lines), 0)
    braced = lines[l][k] == "{"
    depth = 0
    while l < len(lines):
        s = lines[l]
        while k < len(s):
            if outside(l, k):
                ch = s[k]
                if ch in "([{":
                    depth += 1
                elif ch in ")]}":
                    depth -= 1
                    if depth == 0 and braced:
                        return (l, k)
                    if depth < 0:
                        return (l, k - 1)
                elif ch == ";" and depth == 0 and not braced:
                    return (l, k - 1)
            k += 1
        if depth == 0 and not braced:
            return (l, len(s))
        l, k = l + 1, 0
    return (len(lines), 0)


def parse_script(path: Path, root: Path) -> dict:
    raw = read_lines(path)
    lines = [_strip_comment(l).rstrip() for l in raw]
    states = _string_states(raw)
    loops: dict[str, str] = {}          # every loop seen, by variable (the product's file-wide record)
    scopes: list[dict] = []             # each loop with the extent of its body
    literals: dict[str, list[str]] = {}

    def loop_vector(var: str, line_no: int, col: int) -> str | None:
        """The vector of the innermost loop over `var` whose body holds (line_no, col), or None."""
        inside = [s for s in scopes if s["var"] == var and s["start"] <= (line_no, col) <= s["end"]]
        return inside[-1]["vector"] if inside else None
    scen: list[dict] = []
    assigns: list[dict] = []
    inputs: list[dict] = []
    sources: list[str] = []

    def scan_assignments(i: int, k: int) -> int:
        """Record every `cfg$...` assignment that starts on line i; a value left open at the end of
        the line is joined with the lines after k. Returns the last line consumed."""
        line = lines[i]
        for p0 in _assign_starts(line, states[i]):
            am = ASSIGN_RE.match(line, p0)
            if not am:
                continue
            key = am.group(2) or am.group(3) or am.group(4)
            is_gms = am.group(1).startswith("gms")
            end = _value_end(line, am.end())
            text = line[am.end():end].strip()
            if end == len(line):            # the value may go on: join while a parenthesis is open
                while text.count("(") > text.count(")") and max(k, i) + 1 < len(lines):
                    k = max(k, i) + 1
                    text += " " + lines[k].strip()
                text = text[:_value_end(text, 0)]   # ... and end it at a `;`, `}` or `else` on the last line
            value = " ".join(text.split())
            entry = {"line": i + 1, "key": key, "value": value}
            if re.fullmatch(r"[A-Za-z_][\w.]*", value) and value not in ("TRUE", "FALSE", "NULL", "NA", "Inf"):
                vec = loop_vector(value, i, p0)
                if vec is not None:
                    entry["value"] = f"unresolved:{value}"
                    entry["varies_over"] = vec
                elif value in literals:
                    cands = literals[value]
                    entry["value"] = cands[0] if len(cands) == 1 else "one of {" + ", ".join(cands) + "} (conditional)"
                    entry["resolved_from"] = value
                else:
                    entry["value"] = f"unresolved:{value}"
            if is_gms:
                assigns.append(entry)
            elif key == "input":
                inputs.append(entry)
        return k

    consumed = -1                       # last line taken by a multi-line setScenario call or value
    i = 0
    while i < len(lines):
        line = lines[i]
        if i <= consumed:
            # A continuation line: its text belongs to the call or value above, but an assignment
            # may still start on it (`"NDC")); cfg$gms$x <- ...`; fix-audit LOW-3b: these lines
            # were skipped whole).
            consumed = max(consumed, scan_assignments(i, consumed))
            i += 1
            continue
        for m in FOR_RE.finditer(line):
            loops[m.group(1)] = m.group(3) if m.group(3) is not None else m.group(2)
            literals.pop(m.group(1), None)   # a literal set before the loop no longer holds after it: the variable
                                             # keeps the loop's last element (fix-audit 2026-10-25, MEDIUM-2)
            scopes.append({"var": m.group(1), "vector": loops[m.group(1)], "start": (i, m.end()),
                           "end": _loop_body_end(lines, states, i, m.end())})
        sm = SOURCE_RE.search(line)
        if sm:
            sources.append(sm.group(1))
        for lm in LITERAL_ASSIGN_RE.finditer(line):
            if any(f.group(1) == lm.group(1) and f.start() > lm.start() for f in FOR_RE.finditer(line)):
                continue                     # set before a loop over it on the same line: it no longer holds after the
                                             # loop (final audit 2026-10-26, LOW-2)
            if lm.group(1) not in ("cfg",) and not line.lstrip().startswith("cfg$"):
                vals = literals.setdefault(lm.group(1), [])
                if lm.group(3) not in vals:
                    vals.append(lm.group(3))
        s = line.strip()
        k = i
        if "setScenario(" in s:
            text = s
            while text.count("(") > text.count(")") and k + 1 < len(lines):
                k += 1
                text += " " + lines[k].strip()
            args = _setscenario_args(text)
            if args is None:
                cols, variables, unres, sconf = [], [], [" ".join(text.split())], None
            else:
                call_col = SETSCEN_CALL_RE.search(line).start() if SETSCEN_CALL_RE.search(line) else 0
                in_scope = {v: vec for v in loops if (vec := loop_vector(v, i, call_col)) is not None}
                cols, variables, unres = _scenario_parts(args.get("scenario", ""), in_scope)
                sconf = args.get("scenario_config")
            scen.append({"line": i + 1, "columns": cols, "variables": variables, "unresolved": unres,
                         "scenario_config": " ".join(sconf.split()) if sconf else None})
        consumed = scan_assignments(i, k)
        i += 1
    return {"script": rel(path, root), "setScenario": scen, "gms_assignments": assigns,
            "input_assignments": inputs, "sources": sources, "loops": loops}


def parse_scenario_csv(path: Path, root: Path) -> dict:
    rows = [l for l in read_lines(path) if l.strip()]
    if not rows:
        return {"file": rel(path, root), "columns": {}}
    header = rows[0].split(";")
    keycol = header[0]
    cols: dict[str, list[dict]] = {c: [] for c in header[1:]}
    for r in rows[1:]:
        cells = r.split(";")
        key = cells[0]
        for c, v in zip(header[1:], cells[1:]):
            if v.strip() != "":
                cols[c].append({"key": key, "value": v.strip()})
    return {"file": rel(path, root), "keycol": keycol, "columns": cols}


def build(root: Path, active: dict[str, dict]) -> dict:
    scripts: list[dict] = []
    sd = root / "scripts" / "start"
    if sd.is_dir():
        # Every R file under scripts/, sorted by path. Until 2026-10-25 only scripts/start/*.R and
        # scripts/start/projects/*.R were read, so scripts/start/extra/test_n.R (cfg$gms$nitrogen =
        # "ipcc2006_sep16", a realization the tree does not have) and the cfg$gms lines of
        # scripts/projects/, scripts/output/extra/ and the helpers were never seen.
        for f in sorted((p for p in (root / "scripts").rglob("*.R") if p.is_file()
                         and not any(x.startswith(".") for x in p.relative_to(root).parts)),
                        key=lambda p: rel(p, root)):
            scripts.append(parse_script(f, root))
    csvs: list[dict] = []
    for f in [root / "config" / "scenario_config.csv"] + \
            sorted((root / "config" / "projects").glob("*.csv"), key=lambda p: p.name):
        if f.is_file():
            csvs.append(parse_scenario_csv(f, root))
    n_scen = sum(len(s["setScenario"]) for s in scripts)
    n_ass = sum(len(s["gms_assignments"]) for s in scripts)
    n_unres = sum(1 for s in scripts for a in s["gms_assignments"] if a["value"].startswith("unresolved:"))
    return {"scripts": scripts, "scenario_csvs": csvs,
            "present": sd.is_dir(),
            "stats": {"scripts": len(scripts), "with_setScenario": sum(1 for s in scripts if s["setScenario"]),
                      "setScenario_calls": n_scen, "gms_assignments": n_ass,
                      "unresolved_values": n_unres, "csv_files": len(csvs),
                      "csv_columns": sum(len(c["columns"]) for c in csvs)}}


def render(data: dict) -> str:
    L = ["# Runscript layer (machine-generated: what real scenario runs set)", ""]
    if not data["present"]:
        L.append("scripts/start/ is not present in this tree - the runscript layer was not mirrored.")
        return "\n".join(L)
    L += ["A run is `Rscript start.R` with one of these scripts. `gms::setScenario(cfg, c(...))` applies "
          "whole COLUMNS of a scenario CSV (every non-empty cell in the column becomes a cfg setting, "
          "including `input[...]` archive swaps); explicit `cfg$gms$<key> <- value` lines follow. A value "
          "shown as `unresolved:<var>` is a variable, usually a loop over the vector shown. "
          "`lucode2::manipulateConfig` then substitutes every `cfg$gms` key into the GAMS files by name; "
          "a key with no GAMS counterpart is silently dropped.", "",
          f"Stats: {data['stats']['scripts']} scripts, {data['stats']['with_setScenario']} call setScenario "
          f"({data['stats']['setScenario_calls']} calls); {data['stats']['gms_assignments']} cfg$gms "
          f"assignments ({data['stats']['unresolved_values']} with variable values); "
          f"{data['stats']['csv_files']} scenario CSVs, {data['stats']['csv_columns']} columns.", ""]
    L.append("## Scenario CSV columns (what one setScenario column sets)")
    L.append("")
    for c in data["scenario_csvs"]:
        L.append(f"### {c['file']}")
        L.append("")
        for col, items in c["columns"].items():
            if not items:
                continue
            L.append(f"- `{col}`: " + "; ".join(f"`{x['key']}` = `{x['value']}`" for x in items))
        L.append("")
    L.append("## Scripts")
    L.append("")
    quiet = [s["script"] for s in data["scripts"]
             if not (s["setScenario"] or s["gms_assignments"] or s["input_assignments"] or s["sources"])]
    for s in data["scripts"]:
        if s["script"] in quiet:
            continue
        L.append(f"### {s['script']}")
        for sc in s["setScenario"]:
            var = "".join(f", {v['name']} (varies over {v['loop_values']})" if v["loop_values"] else f", {v['name']} (variable)"
                          for v in sc["variables"])
            unr = "".join(f", unresolved `{u[:120]}`" for u in sc.get("unresolved", []))
            conf = f"; scenario_config `{sc['scenario_config']}`" if sc.get("scenario_config") else ""
            L.append(f"- line {sc['line']}: setScenario columns {', '.join('`' + c + '`' for c in sc['columns'])}{var}{unr}{conf}")
        for a in s["gms_assignments"]:
            extra = f" (varies over `{a['varies_over']}`)" if a.get("varies_over") else \
                (f" (via variable `{a['resolved_from']}`)" if a.get("resolved_from") else "")
            L.append(f"- line {a['line']}: `cfg$gms${a['key']}` = `{a['value'][:120]}`{extra}")
        for a in s["input_assignments"]:
            L.append(f"- line {a['line']}: `cfg$input` = `{a['value'][:200]}`")
        for src in s["sources"]:
            L.append(f"- sources helper `{src}`")
        L.append("")
    if quiet:
        L.append(f"## Scripts read with nothing to list ({len(quiet)})")
        L.append("")
        L.append(", ".join(f"`{q}`" for q in quiet))
        L.append("")
    return "\n".join(L)
