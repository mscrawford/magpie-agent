"""gams_index.sets - the sets index v3: every declared set with its members as full tuples (ranges
EXPANDED, all dimensions), mapping sets also as pairs (first element -> the rest), aliases, and the
DYNAMIC sets assigned at run time (`x(y) = yes$(...)`), each with its defining file:line.

The statements are read by common.GamsFile, the members by `tuples`. `static` holds the sets whose
list needs no `$if`; `other` the declarations without a list, and those whose lists stand under a
`$if` (`t`, `t_past`), with the conditions. Stage A's index had no row for `j` (range syntax
`CAZ_1*CAZ_5` unparsed), listed only the first column of `cell(i,j)`, and omitted every dynamic set
(i2, j2, ct, ac_est, ac_sub, ...) - the domains of nearly every equation and the age-class pitfall
behind the timing questions (L1-7, L2-6). v2 split a mapping at its first dot: `supreg` and every
set of three dimensions came out wrong, and so did a pair without blanks round the dot (C43).
"""
from __future__ import annotations

import itertools
import re
from pathlib import Path

from .common import GamsFile, clip, module_dirs, read_lines, rel, tree_macros

RANGE_RE = re.compile(r"^(.*?)(\d+)\s*\*\s*(.*?)(\d+)$")
ITEM_RE = re.compile(r"""\s*("[^"]*"|'[^']*'|[^\s,.()"'/]+(?:\s*\*\s*[^\s,.()"'/]+)?|\()""")
DOT_RE = re.compile(r"\s*\.")
YES_NO_RE = re.compile(r"\)\s*(?:\$.*)?=\s*(?:yes|no)\b", re.I | re.S)
LONG_RANGE = 400                         # a longer run is printed as a range


def expand_token(tok: str) -> list[str]:
    """`a1*a3` -> a1, a2, a3; `"past ure"` -> past ure. A width is kept as GAMS does (`a01*a10`)."""
    tok = tok.strip()
    if tok[:1] in "\"'":
        return [tok[1:-1]]
    m = RANGE_RE.match(tok)
    if m and m.group(1).lower() == m.group(3).lower():
        a, b = m.group(2), m.group(4)
        width = len(a) if len(a) == len(b) and a.startswith("0") else 0
        return [f"{m.group(1)}{i:0{width}d}" for i in range(int(a), int(b) + 1)]
    return [tok] if tok else []


def tuples(text: str) -> list[tuple[str, ...]]:
    """The members of a list `/ ... /` as full tuples, in the order of the list, each once. `A . (b1*b2, c)` gives
    (A, b1), (A, b2), (A, c), in every position and for any number of dimensions. The explanatory text after an element,
    quoted or not, runs to the next comma or line end and is left out; a line that ends in a dot goes on in the next."""
    out: dict[tuple[str, ...], None] = {}
    i, n = 0, len(text)
    while i < n:
        if text[i] in ", \t\n\r":
            i += 1
            continue
        parts: list[list[str]] = []
        while True:
            m = ITEM_RE.match(text, i)
            if not m:
                break
            i = m.end()
            if m.group(1) == "(":
                group: list[str] = []
                while i < n and text[i] != ")":
                    g = ITEM_RE.match(text, i)
                    if g and g.group(1) != "(":
                        group += expand_token(g.group(1))
                        i = g.end()
                    else:
                        i += 1
                i += 1
                parts.append(group)
            else:
                parts.append(expand_token(m.group(1)))
            d = DOT_RE.match(text, i)
            if not d:
                break
            i = d.end()
        for t in itertools.product(*parts) if parts else ():
            out.setdefault(t)
        quote = ""
        while i < n and (quote or text[i] not in ",\n"):
            quote = ("" if text[i] == quote else quote) if quote else text[i] if text[i] in "\"'" else ""
            i += 1
        i += not parts
    return list(out)


def spell(t: tuple[str, ...]) -> str:
    """A tuple as GAMS writes it: `CAZ.CAZ_1`; an element with other characters in quotes."""
    return ".".join(x if re.fullmatch(r"[\w+-]+", x) else f'"{x}"' for x in t)


def spelled(members: list[tuple[str, ...]]) -> list[str]:
    """The members to print: a long run of numbers (`1*2200`) as a range, everything else one by one."""
    if len(members) > LONG_RANGE and len(members[0]) == 1:
        m, k = re.match(r"(.*?)(\d+)$", members[0][0]), len(members)
        if m and [x[0] for x in members] == [f"{m.group(1)}{i}" for i in range(int(m.group(2)), int(m.group(2)) + k)]:
            return [f"{members[0][0]}*{members[-1][0]}"]
    return [spell(t) for t in members]


def parse_members(text: str) -> tuple[list[str], list[tuple[str, list[str]]]]:
    """(members of a set of one dimension, pairs of a mapping: first element -> the rest, `b.c` for three dimensions)."""
    flat: list[str] = []
    pairs: dict[str, list[str]] = {}
    for t in tuples(text):
        if len(t) == 1:
            flat.append(t[0])
        else:
            pairs.setdefault(t[0], []).append(".".join(t[1:]))
    return flat, list(pairs.items())


def parse_sets_file(path: Path, root: Path, macros: dict | None = None) -> tuple[list[dict], list[dict], list[dict]]:
    """(sets with a list that needs no `$if`, the other set declarations, aliases)."""
    gf = GamsFile(read_lines(path), macros)
    sets_out: list[dict] = []
    other: list[dict] = []
    aliases: list[dict] = []
    for st in gf.statements:
        where = f"{rel(path, root)}:{st.line}"
        if st.kind == "alias":
            aliases.append({"alias": list(st.lists), "where": where})
        if st.kind != "declaration" or st.what != "set":
            continue
        row = {"name": st.name, "domain": st.domain, "description": st.description, "where": where}
        conds = [[b.text for b in gf.branches[n - 1] if b not in gf.branches[st.line - 1]] for n, _, _ in st.lists]
        if st.lists and not any(conds):
            text = "\n".join(x for _, _, x in st.lists)
            flat, pairs = parse_members(text)
            sets_out.append({**row, "members": flat, "pairs": pairs, "tuples": len(tuples(text))})
        else:
            other.append({**row, "lists": [{"line": n, "if": c, "members": spelled(tuples(x))}
                                           for (n, _, x), c in zip(st.lists, conds)]})
    return sets_out, other, aliases


def dynamic_sets(root: Path, active: dict[str, dict], names: set[str], macros: dict) -> list[dict]:
    """Every statement of core, main.gms and the active realizations that assigns a declared set (or an alias of one), or
    gives a name yes or no."""
    out: list[dict] = []
    files: list[Path] = sorted((root / "core").glob("*.gms"), key=lambda p: p.name) if (root / "core").is_dir() else []
    files.append(root / "main.gms")
    for mod in module_dirs(root):
        adir = active[mod.name]["active_dir"]
        if adir is not None:
            files.extend(sorted(adir.glob("*.gms"), key=lambda p: p.name))
    for f in files:
        if not f.is_file():
            continue
        for st in GamsFile(read_lines(f), macros).statements:
            if st.kind == "assignment" and not st.attr and (st.name.lower() in names or YES_NO_RE.search(st.text)):
                m = re.match(r"\s*\w+\s*\(([^()]*)\)", st.text)
                out.append({"name": st.name, "domain": m.group(1).strip() if m else "",
                            "rule": " ".join(st.text.split()), "guard": "; ".join(st.guard),
                            "where": f"{rel(f, root)}:{st.line}"})
    return sorted(out, key=lambda d: (d["name"], d["where"]))


def build(root: Path, active: dict[str, dict]) -> dict:
    files = [root / "core" / "sets.gms"]
    for mod in module_dirs(root):
        info = active[mod.name]
        for real in ([info["active"]] if info["active"] in info["present"] else []) + \
                [r for r in info["present"] if r != info["active"]]:
            for ph in ("sets.gms", "input.gms"):
                files.append(mod / real / ph)
    static: list[dict] = []
    other: list[dict] = []
    macro_file = root / "core" / "macros.gms"
    macros = tree_macros({"core/macros.gms": read_lines(macro_file)}) if macro_file.is_file() else {}
    aliases: list[dict] = []
    for f in files:
        if not f.is_file():
            continue
        s, o, a = parse_sets_file(f, root, macros)
        parts = f.relative_to(root).parts
        status = "core" if parts[0] != "modules" else \
            ("active" if active[parts[1]]["active"] == parts[2] else "alternative")
        for x in [*s, *o]:
            x["status"] = status
        for x in a:
            x["status"] = status
        static.extend(s)
        other.extend(o)
        aliases.extend(a)
    names = {x["name"].lower() for x in [*static, *other]} | {y.lower() for a in aliases for y in a["alias"]}
    dyn = dynamic_sets(root, active, names, macros)
    return {"static": static, "other": other, "aliases": aliases, "dynamic": dyn,
            "stats": {"static": len(static), "other": len(other), "mappings": sum(1 for x in static if x["pairs"]),
                      "aliases": len(aliases), "dynamic": len(dyn),
                      "members_total": sum(x["tuples"] for x in static)}}


def render(data: dict) -> str:
    L = ["# Sets index (machine-generated: static sets with ranges expanded, mapping sets as pairs, "
         "aliases, and run-time DYNAMIC sets)", "",
         "`i` regions, `h` super-regions (via `supreg(h,i)`), `j` clusters (via `cell(i,j)`), `t` "
         "time steps. `h` is NOT a subset of `j`: an index written at `h` where a symbol is declared "
         "over `j` is a domain violation (GAMS error 171). Dynamic sets (`ct`, `i2`, `j2`, `ac_est`, "
         "`ac_sub`, ...) are (re)assigned at run time - their members depend on the time step; the rule "
         "and its file:line are listed.", "",
         f"Stats: {data['stats']['static']} static sets ({data['stats']['mappings']} mappings, "
         f"{data['stats']['members_total']} members), {data['stats']['other']} other set declarations, {data['stats']['aliases']} aliases, "
         f"{data['stats']['dynamic']} dynamic-set assignments.", "",
         "## Static sets", ""]
    for x in data["static"]:
        tag = "" if x["status"] in ("core", "active") else " [alternative realization]"
        dom = f"({x['domain']})" if x["domain"] else ""
        if x["pairs"]:
            L.append(f"- `{x['name']}{dom}` [{x['where']}]{tag}: {x['description']} - mapping, "
                     f"{x['tuples']} tuples, {len(x['pairs'])} first elements:")
            for left, right in x["pairs"]:
                L.append(f"  - `{left}` -> {', '.join(right)}")
        else:
            L.append(f"- `{x['name']}{dom}` [{x['where']}]{tag}: {x['description']} - "
                     f"{len(x['members'])} members: {', '.join(spelled([(m,) for m in x['members']]))}")
    L += ["", "## Sets declared without a list, or with lists that stand under a `$if`", "",
          "A set without a list is filled by a statement (see the dynamic sets below), from a file, or never.", ""]
    for x in data["other"]:
        tag = "" if x["status"] in ("core", "active") else " [alternative realization]"
        dom = f"({x['domain']})" if x["domain"] else ""
        L.append(f"- `{x['name']}{dom}` [{x['where']}]{tag}: {x['description']}" + ("" if x["lists"] else " - no list"))
        for y in x["lists"]:
            L.append(f"  - line {y['line']}, only if `{' and '.join(y['if']) or 'always'}`: {', '.join(y['members'])}")
    L.append("")
    L.append("## Aliases")
    L.append("")
    for a in data["aliases"]:
        L.append(f"- alias({', '.join(a['alias'])}) [{a['where']}]")
    L.append("")
    L.append("## Dynamic sets (assigned at run time; members depend on the time step)")
    L.append("")
    for d in data["dynamic"]:
        L.append(f"- `{d['name']}({d['domain']})` [{d['where']}]: `{clip(d['rule'], 200)}`" + (f" in {clip(d['guard'], 120)}" if d["guard"] else ""))
    L.append("")
    return "\n".join(L)
