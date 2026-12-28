"""gams_index.rolemap - the interface-variable role map, whole-variable AND per-slice.

Every statement of every module's .gms files is read, and gives the interface symbols (vm_, pm_, im_, pcm_, fm_) in it
their roles. A module that has a role only in code that a default run leaves out (a realization or a phase file that is
not active, a `$if` that the defaults switch off) is listed apart, under `elsewhere`:

  POPULATE  the symbol that leads the left side of an `=e=` equation, of an assignment or of a `.fx`; a `vm_` inside such
            an equation's left side when the leading name is none (`sum(land, vm_land(j2,land)) =e= ...`), unless it is
            there only as a factor of another variable; the argument that a called macro assigns (`m_boundfix`).
  READ      any other mention in a statement. An inequality bounds and does not populate, whichever side the symbol is on.
  neither   a statement that only sets the symbol's .lo, .up, .l, .m or .scale; a declaration; a copy for the report
            (`ov_x(...) = vm_x.l(...)` in postsolve.gms).

Per slice, the map lists the raw index tuples each module writes or reads: `vm_land(j2,"secdforest")` beside
`vm_land(j2,"urban")`. A symbol on both sides of one statement is filled and read there, each with its own slice.
"""
from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path

from . import common

NAME_RE = re.compile(r"\b(?:vm|pm|im|pcm|fm)_[a-zA-Z][a-zA-Z0-9_]*[a-zA-Z0-9]")
CALL_RE = re.compile(r"\b((?:vm|pm|im|pcm|fm)_[a-zA-Z][a-zA-Z0-9_]*[a-zA-Z0-9])(?:\.(?:fx|lo|up|l|m))?\s*\(([^()]*)\)")
VARIABLE_RE = re.compile(r"\b(v[a-z]*\d*_[A-Za-z0-9_]+)\b")
LEAD_RE = re.compile(r"\s*[-+(]*\s*([A-Za-z][A-Za-z0-9_]*)(?:\s*\.\s*(scale|prior|stage|lo|up|fx|l|m)\b)?", re.I)
RELATION_RE = re.compile(r"=[elgn]=", re.I)
REPORT_RE = re.compile(r"o[vq]\d*_", re.I)
NOT_ASSIGN_RE = re.compile(r"=[elgn]=|==|>=|<=|=>|=<|<>", re.I)


LEFT_OUT = " (only in code that a default run leaves out)"


def _names(text: str) -> set[str]:
    return set(NAME_RE.findall(text))


def _only_a_factor(lhs: str, name: str) -> bool:
    """Whether `name` stands on the left side only multiplied by another variable: then the equation does not determine
    it (`sum(kcr, vm_prod(j2,kcr) * v38_laborhours_need(j2,kcr))`)."""
    terms, depth = [""], 0
    for ch in lhs:
        depth += (ch in "([") - (ch in ")]")
        if ch in "+-" and depth == 0:
            terms.append("")
        else:
            terms[-1] += ch
    return all("*" in t and set(VARIABLE_RE.findall(t)) - {name} for t in terms if name in t)


def classify(text: str) -> tuple[set[str], set[str]]:
    """(populated, read) of one equation or assignment."""
    return roles_and_sides(text)[:2]


def roles_and_sides(text: str) -> tuple[set[str], set[str], str, str]:
    """(populated, read, the left side without a name that only gets a bound there, everything else)."""
    dots, rel = text.find(".."), RELATION_RE.search(text)
    equation = dots != -1 and rel is not None and rel.start() > dots
    if equation:
        rel = RELATION_RE.search(text, dots + 2)
        lhs, rest = text[dots + 2:rel.start()], text[rel.end():] + " " + text[:dots]
    else:
        eq = NOT_ASSIGN_RE.sub(lambda m: "\0" * len(m.group()), text).find("=")
        if eq == -1:
            return set(), _names(text), "", text
        lhs, rest = text[:eq], text[eq + 1:]
        if "$" in lhs:                                    # the condition of an assignment is read, its own symbol too
            cut = lhs.index("$")
            lhs, rest = lhs[:cut], lhs[cut:] + " " + rest
    defines = not equation or rel.group().lower() == "=e="
    lead = LEAD_RE.match(lhs)
    name, attr = (lead.group(1), (lead.group(2) or "").lower()) if lead else ("", "")
    pop = {name} if defines and attr in ("", "fx") and NAME_RE.fullmatch(name) else set()
    if equation and defines and not pop:                  # a parameter on this side can only be a coefficient
        pop = {n for n in _names(lhs) if n.startswith("vm_") and not _only_a_factor(lhs, n)}
    read = _names(lhs) - pop | _names(rest)
    if attr not in ("", "fx") and name not in _names(rest):       # a bound, a start value or a scale: no role
        read.discard(name)
    return pop, read, lhs[lead.end():] if attr not in ("", "fx") else lhs, rest


def build(root: Path, active: dict[str, dict], ctx: dict | None = None) -> dict:
    core = root / "core" / "macros.gms"
    macros = common.tree_macros({"core/macros.gms": common.read_lines(core)}) if core.is_file() else {}
    dead = set((ctx or {}).get("dead_files", ()))
    switches = (ctx or {}).get("switch_index", {})
    defaults = {s["name"].lower(): s["value"] for k in ("no_cfg_key_switches", "no_cfg_key_switches_inactive")
                for s in switches.get(k, []) if s["form"] == "setglobal"}
    defaults |= {e["key"].lower(): e["value"].strip("\"'") for e in switches.get("entries", [])}
    declared: dict[str, set] = defaultdict(set)
    roles: dict[str, dict] = defaultdict(lambda: defaultdict(set))
    slices: dict[str, dict] = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for mod in common.module_dirs(root):
        number = mod.name.split("_", 1)[0]
        for path in common.sorted_files(mod, "*.gms"):
            gf = common.GamsFile(common.read_lines(path), macros)
            chosen = active.get(mod.name, {}).get("active")
            left_out = common.rel(path, root) in dead or path.parent != mod and chosen not in (None, path.parent.name)
            by_macro: dict[int, set] = defaultdict(set)
            for m in (m for places in gf.mentions.values() for m in places):
                if m.role == "declared":
                    declared[m.name].add(mod.name)
                elif m.role == "assigned" and m.attr in ("", "fx") and NAME_RE.fullmatch(m.name):
                    by_macro[id(m.statement)].add(m.name)
            for st in gf.statements:
                if st.kind in ("declaration", "alias") or st.kind == "assignment" and REPORT_RE.match(st.name):
                    continue
                if st.kind in ("equation", "assignment"):
                    pop, read, left, rest = roles_and_sides(st.text)
                else:
                    pop = by_macro[id(st)]
                    read, left, rest = _names(st.text) - pop, st.text, ""
                off = left_out or gf.on(st.line, lambda name: defaults.get(name.lower())) is False
                for role, names in (("POPULATE", pop), ("READ", read)):
                    for n in names:
                        roles[n][role, off].add(number)
                for side in (left, rest):
                    for n, args in CALL_RE.findall(side):
                        if n in pop or n in read:
                            slices[n][number + LEFT_OUT * off]["POPULATE" if side is left and n in pop else "READ"].append(
                                [a.strip() for a in args.split(",")])
    for by_mod in slices.values():                        # a slice of the default run is not "only" in other code
        for key in [k for k in by_mod if k.endswith(LEFT_OUT)]:
            for role, got in by_mod[key].items():
                known = by_mod.get(key[:-len(LEFT_OUT)], {}).get(role, [])
                by_mod[key][role] = [x for x in got if x not in known]
    whole = {n: {"declared_in": next(iter(declared[n])) if len(declared[n]) == 1 else None,
                 "populated_by": sorted(r["POPULATE", False], key=int), "read_by": sorted(r["READ", False], key=int),
                 "elsewhere": {k: sorted(r[role, True] - r[role, False], key=int)
                               for k, role in (("populated_by", "POPULATE"), ("read_by", "READ"))}}
             for n, r in roles.items()}
    return {"whole": whole, "slices": slices, "stats": {"variables": len(whole), "sliced": len(slices)}}


def _fmt_slices(sl: list) -> str:
    seen: list[str] = []
    for t in sl:
        s = "(" + ",".join(str(x) for x in t) + ")"
        if s not in seen:
            seen.append(s)
    return "; ".join(seen)


def render(data: dict) -> str:
    L = ["# Role map (machine-generated: interface variables - DECLARED in / POPULATED by / READ by, "
         "whole-variable and per-slice)", "",
         "An interface variable has three roles that are routinely conflated: DECLARED (the line in a "
         "module's declarations.gms), POPULATED (assigned on an equation left-hand side or via .fx; a .l, .lo "
         "or .up write is not counted: see bounds_index) "
         "and READ (any other use in an equation or a statement; a copy for the report, ov_ or oq_, does not count). The lists "
         "hold for a default run; a module that does it only in code that a default run leaves out (a realization that is "
         "not active, say) is named apart. Different SLICES can have different owners: the per-slice "
         "rows list the raw index tuples each module writes or reads; one that a macro call gives apart from the name, as in `m_boundfix(vm_land,(j,land))`, is missing there. A module absent from populated_by "
         "does not populate it; one with no populated_by comes from an input file or is chosen by the solver.", ""]
    L.append(f"Stats: {data['stats']['variables']} interface variables; {data['stats']['sliced']} with per-slice detail.")
    L.append("")
    for var in sorted(data["whole"]):
        w = data["whole"][var]
        L.append(f"### `{var}`")
        fill = ", ".join(w.get("populated_by", [])) or ("no module by an `=e=` equation, an assignment or .fx (an input file, or "
                                                        "chosen by the solver)")
        L.append(f"- declared in: {w.get('declared_in')}; populated by: {fill}; "
                 f"read by: {', '.join(w.get('read_by', [])) or 'nobody'}")
        apart = [f"{word}: {', '.join(m)}" for word, k in (("populated by", "populated_by"), ("read by", "read_by"))
                 if (m := w.get("elsewhere", {}).get(k))]
        if apart:
            L.append(f"- only in code that a default run leaves out: {'; '.join(apart)}")
        sl = data["slices"].get(var, {})
        for mod in sorted(sl):
            roles = sl[mod]
            pop = roles.get("POPULATE", [])
            rd = roles.get("READ", [])
            parts = []
            if pop:
                parts.append(f"populates {_fmt_slices(pop)}")
            if rd:
                parts.append(f"reads {_fmt_slices(rd)}")
            if parts:
                L.append(f"  - module {mod}: " + "; ".join(parts))
        L.append("")
    return "\n".join(L)
