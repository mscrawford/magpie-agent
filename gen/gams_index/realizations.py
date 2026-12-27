"""gams_index.realizations - the active-realization index, the phase sequence, the
phase-inclusion matrix and the dead-phase-file list.

A realization is a directory that contains realization.gms AND is wired by an `$Ifi` line in
module.gms; directories that are neither (e.g. input-only ghosts) are listed as ghosts, never as
alternatives (L5-3/L4-8). Which phases are compiled at all is a fact about the tree: the standard
phases are batincluded from main.gms and core/calculations.gms; extra phases (nl_fix, nl_release,
nl_relax) only from the ACTIVE 80_optimization realization's solve.gms (L1-2/L3-3). A phase file
present in an active realization whose phase nobody batincludes is dead at default.

Every phase is compiled; phases differ in WHEN they execute. The phase sequence therefore labels
each phase by where its `$batinclude` stands relative to the run-time loops around it (read from
the code, not from the file name): before the time loop (executed once), in the time loop
(`loop (t...`: once per time step), or also inside a `while` within it (repeated while that
loop repeats, e.g. the intersolve loop around `solve`). A run-time loop over anything but `t`
(`loop (i, ...`) is not the time loop: a phase inside one only is labelled outside the time loop.
A phase before the time loop whose files in the active realizations hold declarations only (set,
parameter, variable, equation, model ... statements; no assignment, no `$include`) is labelled
"compiled, not executed": nothing in it runs at execution time. One whose files hold equation
definitions (`name(...) .. lhs =e= rhs;`) and otherwise declarations only, as the `equations` phase
does, is labelled "compiled; generated at each solve": the definitions are compiled once, and GAMS
generates the model from them at each `solve`, with the levels and parameter values current then.
Only the files of the active realizations decide, all of them, and only a phase before the time loop
is relabelled. `!!` is not a comment: GAMS reads it as one only after `$onEolCom`, which MAgPIE does
not set, so the parsers treat it as code (a `!!` comment in MAgPIE's code is a compilation error).
"""
from __future__ import annotations

import re
from pathlib import Path

from .common import (is_dollar_control, module_dirs, phase_files, read_lines, rel, statements, strip_comments)

BATINC_RE = re.compile(r'\$batinclude\s+"\./modules/include\.gms"\s+(\w+)', re.I)
INCLUDE_RE = re.compile(r'\$(?:bat)?include\s+"[^"]*/([A-Za-z0-9_]+)\.gms"', re.I)


def included_within(real_dir: Path) -> set[str]:
    """Stems of .gms files that another file of the SAME realization $include's (a file reached
    that way is live even though no phase of that name is batincluded - exodietmacro.gms)."""
    out: set[str] = set()
    for f in sorted(real_dir.glob("*.gms"), key=lambda p: p.name):
        if f.name == "realization.gms":
            continue  # its `$Ifi "%phase%" == ... $include` lines ARE the batinclude mechanism
        for line in strip_comments(read_lines(f)):
            for m in INCLUDE_RE.finditer(line):
                if m.group(1) != f.stem:
                    out.add(m.group(1))
    return out


KEYWORD_BEFORE_PAREN = re.compile(r"\b(loop|while|for|repeat|if)\s*$", re.I)


def enclosing_blocks(lines: list[str]) -> list[list[str]]:
    """For each (comment-stripped) line, the run-time blocks open at its start, outermost first,
    each as its keyword and header up to the first top-level comma (`loop (t$(m_year(t) > 0)`).
    Parentheses are counted outside quoted strings; `$` control lines are not run-time code."""
    stack: list[list] = []        # [keyword or None, header characters, header closed]
    out: list[list[str]] = []
    for line in lines:
        out.append([f"{kw} ({''.join(h).strip()}" for kw, h, _ in stack if kw])
        if is_dollar_control(line):
            continue
        quote = None
        for i, c in enumerate(line):
            if quote:
                quote = None if c == quote else quote
            elif c in "\"'":
                quote = c
            elif c == "(":
                for e in stack:
                    if not e[2]:
                        e[1].append(c)
                m = KEYWORD_BEFORE_PAREN.search(line[:i])
                stack.append([m.group(1).lower() if m else None, [], False])
                continue
            elif c == ")":
                if stack:
                    stack.pop()
            elif c == "," and stack and stack[-1][0] and not stack[-1][2]:
                stack[-1][2] = True      # a comma directly in a block's parentheses ends its header;
                continue                 # one inside a nested `(`, as in `max(1, 2)`, does not
            for e in stack:
                if not e[2]:
                    e[1].append(c)
    return out


ONCE = "before the time loop (once)"


def stage_of(blocks: list[str]) -> str:
    """Where a phase executes, from the run-time blocks around its `$batinclude`."""
    time_loop = [b for b in blocks if re.match(r"loop \(\s*t\b", b)]
    if not time_loop:
        return ONCE if not blocks else "outside the time loop, inside " + \
            ", ".join(f"`{b}, ...)`" for b in blocks) + " (each pass of it)"
    inner = blocks[blocks.index(time_loop[0]) + 1:]
    if not inner:
        return "in the time loop (each time step)"
    return "in the time loop, inside " + ", ".join(f"`{b}, ...)`" for b in inner) + " (each pass of it)"


DECL_KEYWORDS = {"set", "sets", "singleton", "alias", "parameter", "parameters", "scalar", "scalars", "table",
                 "variable", "variables", "positive", "negative", "free", "binary", "integer", "equation",
                 "equations", "model", "models", "acronym", "acronyms", "file", "files"}
COMPILED_ONLY = "before the time loop (compiled, not executed)"
GENERATED_AT_SOLVE = "compiled; generated at each solve"
# an equation definition, `q(j)$(cond) .. lhs =e= rhs;`: a head of a name, an optional domain and an optional
# `$` condition, then `..`, then a relation
EQ_HEAD_RE = re.compile(r"^[A-Za-z]\w*\s*(\(.*\))?\s*(\$.*)?$", re.S)
EQ_REL_RE = re.compile(r"=[eglnxcb]=", re.I)


def equation_definition(st: str) -> bool:
    m = re.search(r"(?<!\.)\.\.(?!\.)", st)
    return bool(m) and bool(EQ_HEAD_RE.match(st[:m.start()].strip())) and bool(EQ_REL_RE.search(st[m.end():]))


def phase_kind(files: list[Path]) -> str:
    """"declarations" when every statement of `files` is a declaration (a DECL_KEYWORDS statement, an empty
    `;`, or a `$` control line that includes nothing and guards no statement); "definitions" when the
    others are all equation definitions and there is at least one; else "executable". An assignment,
    a `display` or `option` statement, a model attribute (`m.solprint = 0;`) or an `$include` makes the
    files executable code."""
    kind = "declarations"
    for f in files:
        for _, st in statements(read_lines(f)):
            st = st.strip()
            if is_dollar_control(st):
                if re.search(r"include", st, re.I) or st.endswith(";"):
                    return "executable"
                continue
            if st.strip("; ") == "":
                continue
            m = re.match(r"[A-Za-z]\w*", st)
            if m and m.group(0).lower() in DECL_KEYWORDS:
                continue
            if equation_definition(st):
                kind = "definitions"
                continue
            return "executable"
    return kind


def declarations_only(files: list[Path]) -> bool:
    """True when every statement of `files` is a declaration (phase_kind)."""
    return phase_kind(files) == "declarations"


def phase_sequence(root: Path) -> list[dict]:
    out: list[dict] = []
    for name in ("main.gms", "core/calculations.gms"):
        f = root / name
        if not f.is_file():
            continue
        lines = strip_comments(read_lines(f))
        blocks = enclosing_blocks(lines)
        for n, line in enumerate(lines, 1):
            m = BATINC_RE.search(line)
            if m:
                out.append({"phase": m.group(1), "where": f"{name}:{n}", "blocks": blocks[n - 1],
                            "stage": stage_of(blocks[n - 1])})
    return out


def optimization_phases(root: Path, active: dict[str, dict]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for mod in module_dirs(root):
        if not mod.name.startswith("80_"):
            continue
        for real in active[mod.name]["present"]:
            hits: list[dict] = []
            for f in sorted((mod / real).glob("*.gms"), key=lambda p: p.name):
                for n, line in enumerate(strip_comments(read_lines(f)), 1):
                    m = BATINC_RE.search(line)
                    if m:
                        hits.append({"phase": m.group(1), "where": f"{rel(f, root)}:{n}"})
            out[f"{mod.name}/{real}"] = hits
    return out


def compiled_phases(root: Path, active: dict[str, dict]) -> set[str]:
    """The phases a default run compiles: those main.gms and core/calculations.gms batinclude, and those the ACTIVE
    80_optimization realization batincludes. A phase file of an active realization outside this set (and not included
    by another file of its realization, included_within) is not compiled at default."""
    included = {p["phase"] for p in phase_sequence(root)}
    opt = optimization_phases(root, active)
    for mod, info in active.items():
        if mod.startswith("80_") and info["active"] and f"{mod}/{info['active']}" in opt:
            included |= {p["phase"] for p in opt[f"{mod}/{info['active']}"]}
    return included


def build(root: Path, active: dict[str, dict]) -> dict:
    seq = phase_sequence(root)
    for p in seq:
        if p["stage"] == ONCE:
            files = [info["active_dir"] / f"{p['phase']}.gms" for info in active.values()
                     if info["active_dir"] and (info["active_dir"] / f"{p['phase']}.gms").is_file()]
            kind = phase_kind(files) if files else "executable"
            if kind == "declarations":
                p["stage"] = COMPILED_ONLY
            elif kind == "definitions":
                p["stage"] = GENERATED_AT_SOLVE
    opt = optimization_phases(root, active)
    active_opt = None
    for mod, info in active.items():
        if mod.startswith("80_") and info["active"]:
            active_opt = f"{mod}/{info['active']}"
    included = {p["phase"] for p in seq}
    if active_opt in opt:
        included |= {p["phase"] for p in opt[active_opt]}
    rows: list[dict] = []
    dead: list[dict] = []
    for mod in module_dirs(root):
        info = active[mod.name]
        wired_present = [r for r in info["wired"] if r in info["present"]]
        unwired_present = [r for r in info["present"] if r not in info["wired"]]
        wired_missing = [r for r in info["wired"] if r not in info["present"]]
        phases = phase_files(info["active_dir"]) if info["active_dir"] else []
        within = included_within(info["active_dir"]) if info["active_dir"] else set()
        for ph in phases:
            if ph not in included and ph not in within:
                dead.append({"module": mod.name, "realization": info["active"], "phase": ph,
                             "file": f"modules/{mod.name}/{info['active']}/{ph}.gms"})
        rows.append({"module": mod.name, "key": info["key"], "active": info["active"],
                     "alternatives": [r for r in wired_present if r != info["active"]],
                     "unwired_dirs": unwired_present, "wired_missing": wired_missing,
                     "ghost_dirs": info["ghost_dirs"], "phase_files": phases})
    return {"rows": rows, "phase_sequence": seq, "optimization_phases": opt,
            "active_optimization": active_opt, "included_phases": sorted(included),
            "dead_phase_files": dead,
            "stats": {"modules": len(rows), "multi_realization": sum(1 for r in rows if r["alternatives"]),
                      "ghost_dirs": sum(len(r["ghost_dirs"]) for r in rows),
                      "dead_phase_files": len(dead)}}


def render(data: dict) -> str:
    L: list[str] = ["# Realization index (machine-generated: module -> realization selected by "
                    "config/default.cfg -> alternatives wired in module.gms -> phase files)", ""]
    s = data["stats"]
    L.append(f"Stats: {s['modules']} modules; {s['multi_realization']} with alternatives; "
             f"{s['ghost_dirs']} ghost directories (not realizations); "
             f"{s['dead_phase_files']} phase files in active realizations that are never compiled at default.")
    L.append("")
    L.append("| module | cfg key | active (default.cfg) | alternatives (module.gms) | phase files in active |")
    L.append("|---|---|---|---|---|")
    for r in data["rows"]:
        L.append(f"| {r['module']} | `{r['key']}` | `{r['active']}` | {', '.join(r['alternatives']) or '-'} "
                 f"| {', '.join(r['phase_files'])} |")
    L.append("")
    ghosts = [(r["module"], g) for r in data["rows"] for g in r["ghost_dirs"]]
    unw = [(r["module"], u) for r in data["rows"] for u in r["unwired_dirs"]]
    L.append("## Directories under modules/XX/ that are NOT selectable realizations")
    L.append("")
    for m, g in ghosts:
        L.append(f"- modules/{m}/{g}/ : no realization.gms (input-only or stale directory) - "
                 f"`cfg$gms$... <- \"{g}\"` would fail")
    for m, u in unw:
        L.append(f"- modules/{m}/{u}/ : has realization.gms but is not wired in module.gms")
    if not ghosts and not unw:
        L.append("- none")
    L.append("")
    L.append("## Phase sequence (which phases are batincluded, in order)")
    L.append("(every phase is compiled; the label says when it executes. Most labels are read from the run-time "
             "loops around the phase's `$batinclude`. Two are read from the contents of the phase's files in the "
             f"active realizations, and only for a phase before the time loop: \"{COMPILED_ONLY}\" when they "
             f"hold declarations only, \"{GENERATED_AT_SOLVE}\" when they hold equation definitions and "
             "otherwise declarations only)")
    L.append("")
    for p in data["phase_sequence"]:
        L.append(f"- {p['stage']}: `{p['phase']}` ({p['where']})")
    L.append("")
    L.append("## Extra phases batincluded by each 80_optimization realization")
    L.append("")
    for real, hits in data["optimization_phases"].items():
        mark = " (ACTIVE)" if real == data["active_optimization"] else ""
        if hits:
            L.append(f"- `{real}`{mark}: " + ", ".join(f"`{h['phase']}` ({h['where']})" for h in hits))
        else:
            L.append(f"- `{real}`{mark}: none")
    L.append("")
    L.append("## Phase files in ACTIVE realizations that are never compiled at default")
    L.append("(their phase is batincluded neither by main.gms/core/calculations.gms nor by the active "
             "80_optimization realization; a bug there cannot surface in a default run)")
    L.append("")
    for d in data["dead_phase_files"]:
        L.append(f"- `{d['file']}` (phase `{d['phase']}`)")
    if not data["dead_phase_files"]:
        L.append("- none")
    L.append("")
    return "\n".join(L)
