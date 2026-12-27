"""gams_index.bounds - the bounds index: every `.fx/.lo/.up/.l` assignment on a variable in the
active realizations and core, with its literal slice, right-hand side, file:line, phase, and the
run-time blocks (`if`, `else`, `loop`, `repeat`) the statement sits in.

541 such statements on 2c02843ec carry the answers to "is urban land optimized", "why can't X
convert to Y", "is tau fixed" and much infeasibility diagnosis; no product carried them (L2-8),
and the goxygen line above 10_land presolve.gms:13 ("No planted forest on natveg areas")
overstates the one bound beneath it - the index makes the exact statement visible.
"""
from __future__ import annotations

import re
from pathlib import Path

from .common import is_dollar_control, module_dirs, read_lines, rel, statements, strip_comments
from .realizations import compiled_phases, included_within

LHS_RE = re.compile(r"^\s*(v\w+)\.(fx|lo|up|l)\s*(.*)$", re.S)


def _split_assign(text: str) -> tuple[str, str] | None:
    """Split `lhs = rhs;` at the first `=` outside parentheses (a `$(ord(t)=1)` condition on the
    left-hand side must not be taken for the assignment)."""
    depth = 0
    for i, ch in enumerate(text):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == "=" and depth == 0:
            return text[:i], text[i + 1:]
    return None


def _first_paren_group(s: str) -> tuple[str, str]:
    """(content of the first (...) group, remainder after it)."""
    s = s.strip()
    if not s.startswith("("):
        return "", s
    depth = 0
    for i, ch in enumerate(s):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return s[1:i], s[i + 1:]
    return s[1:], ""


HEADER_RE = re.compile(r"^(if|loop|while|for)\s*\(", re.I)
REPEAT_RE = re.compile(r"^repeat\s*\(", re.I)
BARE_REPEAT_RE = re.compile(r"^repeat\b(?!\s*\()", re.I)
UNTIL_AT = re.compile(r"until\b", re.I)   # for .match(text, i): `^` would not match at a position i > 0
ELSE_RE = re.compile(r"^else\b", re.I)


def _header(text: str) -> tuple[str, str, str] | None:
    """If `text` opens a block (`if (cond, ...`, `loop(t, ...`), return (keyword, condition, rest).
    The condition ends at the first comma directly inside the opening parenthesis. `repeat(` opens
    a block with no condition: `repeat( stmt; ... until cond );` - its last statement, `until
    cond )`, carries the parenthesis that closes it, so the closing count in `walk_blocks` pops the
    repeat there and not the block around it (audit 2026-10-25, MEDIUM-3: before, `repeat(` was
    not a block, its first statement arrived glued to it, and the `)` of `until ...)` popped the
    enclosing `if` one statement early). A bare `repeat` (no parenthesis: `repeat stmt; ... until
    cond;`) opens a block of kind `bare-repeat`, closed in `walk_blocks` by the statement that starts
    with `until` (fix-audit LOW-2: before, its first statement arrived glued to `repeat`, so a bound
    or abort there was missed, and a block header in it was never pushed, so its `)` popped the
    enclosing block)."""
    r = REPEAT_RE.match(text)
    if r:
        return "repeat", "", text[r.end():]
    r = BARE_REPEAT_RE.match(text)
    if r:
        return "bare-repeat", "", text[r.end():]
    e = re.match(r"^elseif\b", text, re.I)
    if e:                              # `elseif cond,` sits inside the parenthesis of its `if`
        depth = 0
        for i in range(e.end(), len(text)):
            ch = text[i]
            depth += ch == "("
            depth -= ch == ")"
            if depth < 0:
                return None
            if ch == "," and depth == 0:
                return "elseif", _bare(" ".join(text[e.end():i].split())), text[i + 1:]
        return None
    m = HEADER_RE.match(text)
    if not m:
        return None
    depth = 0
    for i in range(m.end() - 1, len(text)):
        ch = text[i]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return None            # the parenthesis closed with no comma: not a block header
        elif ch == "," and depth == 1:
            return m.group(1).lower(), _bare(" ".join(text[m.end():i].split())), text[i + 1:]
    return None


def _bare(cond: str) -> str:
    """`(a = 1)` -> `a = 1`, when the outer parentheses enclose the whole condition."""
    while cond.startswith("(") and cond.endswith(")"):
        depth = 0
        for i, ch in enumerate(cond):
            depth += ch == "("
            depth -= ch == ")"
            if depth == 0 and i < len(cond) - 1:
                return cond
        cond = cond[1:-1].strip()
    return cond


def _guard(stack: list[dict]) -> str:
    """The run-time blocks a statement sits in, outermost first."""
    parts = []
    for b in stack:
        if b["kind"] in ("repeat", "bare-repeat"):
            parts.append("repeat")
        elif b["kind"] in ("loop", "while", "for"):
            parts.append(f"{b['kind']}({b['cond']})")
        elif b["branch"] == "if":
            parts.append(f"if ({b['cond']})")
        elif b["branch"] == "elseif":
            parts.append(f"elseif ({b['cond']}), after if ({b['first']})")
        else:
            parts.append(f"else of if ({b['first']})")
    return "; ".join(parts)


def walk_blocks(src: list[str]):
    """Yield (start_line, statement_text, guard) for every run-time statement of a file, with the
    run-time blocks (`if`, `elseif`, `else`, `loop`, `while`, `for`, `repeat`) around it, outermost first.
    A statement is what `common.statements` splits at `;`, so the first statement of a block
    arrives with the block's header in front of it (`if (cond, v.lo(...) = x;`): the header is
    taken off and remembered, and a closing parenthesis that no opening one matches ends the
    innermost block. Compile-time `$` lines are skipped. The text yielded has the block headers
    taken off but may still carry the closing parenthesis of a block it ends; a bare `repeat` ends
    at the statement that starts with `until` (which still sits inside it). Shared by the bounds
    index and the anomaly report's abort sites (A16): one block parser, not two. Known limit: a `; until` inside a
    string is read as a statement that ends a bare repeat (none in the tree at 2c02843ec; final audit
    2026-10-26, LOW-3). (`!!` is not a comment in MAgPIE, which sets no `$onEolCom`.)"""
    stack: list[dict] = []
    for start, text in statements(src):
        text = text.strip()
        if is_dollar_control(text):
            continue                   # a compile-time control line; not a run-time block
        while True:
            closed = 0
            while text.startswith(")"):
                closed += 1
                text = text[1:].lstrip()
            del stack[max(0, len(stack) - closed):]
            h = _header(text)
            if h:
                kind, cond, text = h[0], h[1], h[2].strip()
                if kind == "elseif" and stack:
                    stack[-1].update(branch="elseif", cond=cond)
                else:
                    stack.append({"kind": kind, "branch": "if", "cond": cond, "first": cond})
                continue
            if ELSE_RE.match(text) and stack:
                stack[-1]["branch"] = "else"
                text = text[4:].strip()
                continue
            break
        guard = _guard(stack)
        # an `until` that begins the statement or one of its `;`-separated parts ends a bare repeat, in reading order
        # with the parentheses: `until x);` pops the repeat, then the `)` the block around it; `stmt; until x;` (one
        # line, one statement) and `); until x;` (the `)` first) end it too (fix-audit 2026-10-25, MEDIUM-1)
        part_starts = {m.end() for m in re.finditer(r"(?:^|;)\s*", text)}
        depth = 0
        for i, ch in enumerate(text):  # parentheses left open or closed by this statement
            if (i in part_starts and depth == 0 and stack and stack[-1]["kind"] == "bare-repeat"
                    and UNTIL_AT.match(text, i)):
                stack.pop()
            if ch == "(":
                depth += 1
            elif ch == ")":
                if depth == 0:
                    if stack:
                        stack.pop()
                else:
                    depth -= 1
        yield start, text, guard


def parse_bounds(path: Path, root: Path, phase: str) -> list[dict]:
    """Every bound statement of a file, with the run-time blocks around it (see `walk_blocks`)."""
    out: list[dict] = []
    src = read_lines(path)
    clean = strip_comments(src)
    for start, text, guard in walk_blocks(src):
        m = LHS_RE.match(text)
        if not m or "=" not in m.group(3):
            continue
        parts = _split_assign(m.group(3))
        if parts is None:
            continue
        lhs, rhs = parts
        slc, cond = _first_paren_group(lhs)
        rhs = rhs.strip().rstrip(";").strip()
        while rhs.count(")") > rhs.count("("):      # the parenthesis that closed the block
            rhs = rhs[:rhs.rindex(")")].rstrip()
        token = f"{m.group(1)}.{m.group(2)}".lower()  # the line the bound itself begins on, not its header's
        line = next((k for k in range(start, len(clean) + 1) if token in clean[k - 1].lower()), start)
        out.append({"variable": m.group(1), "attr": m.group(2), "slice": slc.strip(),
                    "condition": cond.strip(), "guard": guard, "rhs": rhs,
                    "where": f"{rel(path, root)}:{line}", "phase": phase})
    return out


def build(root: Path, active: dict[str, dict]) -> dict:
    groups: list[dict] = []
    compiled = compiled_phases(root, active)
    for name in ("core/calculations.gms", "core/load_gdx.gms", "main.gms"):
        f = root / name
        if f.is_file():
            b = parse_bounds(f, root, Path(name).stem)
            if b:
                groups.append({"scope": name, "status": "core", "bounds": b})
    for mod in module_dirs(root):
        info = active[mod.name]
        reals = ([info["active"]] if info["active"] in info["present"] else []) + \
            [r for r in info["present"] if r != info["active"]]
        for real in reals:
            rows: list[dict] = []
            within = included_within(mod / real) if real == info["active"] else set()
            for f in sorted((mod / real).glob("*.gms"), key=lambda p: p.name):
                for b in parse_bounds(f, root, f.stem):
                    # compiled at default: an active realization's file whose phase a default run batincludes, or
                    # that another file of the realization includes; never a file of an alternative realization
                    b["compiled"] = real == info["active"] and (f.stem in compiled or f.stem in within)
                    rows.append(b)
            if rows:
                groups.append({"scope": f"modules/{mod.name}/{real}",
                               "status": "active" if real == info["active"] else "alternative", "bounds": rows})
    n = sum(len(g["bounds"]) for g in groups)
    n_active = sum(len(g["bounds"]) for g in groups if g["status"] != "alternative")
    n_dead = sum(1 for g in groups if g["status"] == "active" for b in g["bounds"] if not b.get("compiled", True))
    by_attr: dict[str, int] = {}
    for g in groups:
        for b in g["bounds"]:
            by_attr[b["attr"]] = by_attr.get(b["attr"], 0) + 1
    return {"groups": groups, "stats": {"bounds": n, "active_and_core": n_active,
                                        "active_not_compiled_at_default": n_dead, "by_attr": by_attr}}


def render(data: dict) -> str:
    L = ["# Bounds index (machine-generated: `.fx` / `.lo` / `.up` / `.l` assignments on variables in "
         "the active realizations and core)", "",
         "`.fx` fixes a variable (it is not optimized); `.lo`/`.up` bound it; `.l` sets a starting "
         "level. The slice is literal: a bound on `(j,\"primforest\",\"forestry\")` says nothing about "
         "other transitions. Phase = the file the statement lives in (presolve runs every time step; "
         "preloop once; nl_fix only when the active optimization realization batincludes it). "
         "Guard = the run-time blocks around the statement, outermost first: a bound under "
         "`if (s_x = 1)` applies only when that holds, so check the switch's default before saying "
         "the bound is active. `$if` lines (compile time) are not tracked here. A row whose phase file a "
         "default run does not compile (a phase the active optimization realization does not batinclude, "
         "or any file of an alternative realization) says so in its phase cell: `not compiled in default`.", "",
         f"Stats: {data['stats']['bounds']} statements; by attribute {data['stats']['by_attr']}.", ""]
    for g in data["groups"]:
        tag = {"core": "core", "active": "ACTIVE", "alternative": "alternative, not compiled at default"}[g["status"]]
        L.append(f"## {g['scope']}  ({tag})")
        L.append("")
        L.append("| variable | attr | slice | condition | guard | right-hand side | phase | where |")
        L.append("|---|---|---|---|---|---|---|---|")
        for b in g["bounds"]:
            rhs = b["rhs"].replace("|", "/")
            guard = b.get("guard", "").replace("|", "/")
            phase = b["phase"] + ("" if b.get("compiled", True) else " (not compiled in default)")
            L.append(f"| `{b['variable']}` | .{b['attr']} | `{b['slice']}` | `{b['condition'][:80]}` | {('`' + guard[:200] + '`') if guard else ''} | `{rhs[:160]}` | {phase} | {b['where']} |")
        L.append("")
    return "\n".join(L)
