"""gams_index.symbols - the declarations index: declared scalars, parameters, tables, variables and
equations with domain, description,
UNIT and code default, from core/declarations.gms, main.gms and each active realization's
declarations.gms + input.gms (alternatives flagged); and, in a list of their own, the macros, models
and files the code declares.

Units are the trailing parenthesised group of the description (`(mio. ha)`, `(1)`, `(USD17MER per
Mg)`); 1,291 of 1,328 declared symbols carry one on 2c02843ec. No Stage A/v2 product carried
declarations, so the debugger had no scaffold path to `(mio. ha)` vs `(1)` in p29_snv_relocation
(L1-4) or to vm_tau's domain (j,tautype), and units drift had no carrier after check_units.py was
retired (L3-10).
"""
from __future__ import annotations

import re
from pathlib import Path

from .common import GamsFile, gms_files, is_dollar_control, module_dirs, read_lines, rel, site_tag, strip_comments

BLOCK_RE = re.compile(r"^\s*((?:positive|negative|binary|integer|free)\s+variables?|variables?|"
                      r"scalars?|parameters?|tables?|equations?|sets?)\b(.*)$", re.I)
ENTRY_RE = re.compile(r"^\s*([A-Za-z_]\w*)\s*(\([^)]*\))?\s*(.*)$")
UNIT_RE = re.compile(r"\(([^()]*)\)\s*$")
GAMS_KW = {"if", "elseif", "else", "loop", "while", "for", "repeat", "until", "abort", "display",
           "option", "options", "model", "solve", "alias", "execute", "execute_load", "execute_unload",
           "put", "putclose", "file"}


def _kind(block: str) -> str:
    b = block.lower().split()
    if "variable" in b[-1]:
        return " ".join(b[:-1] + ["variable"])
    return {"scalar": "scalar", "scalars": "scalar", "parameter": "parameter", "parameters": "parameter",
            "table": "table", "tables": "table", "equation": "equation", "equations": "equation",
            "set": "set", "sets": "set"}[b[-1]]


QUOTED_RE = re.compile(r'"[^"]*"|\'[^\']*\'')
HEAD_RE = re.compile(r"^\s*(?:\$ifi?\b.*?\s)?(?:(?:positive|negative|binary|integer|free)\s+)?"
                     r"(?:variable|scalar|parameter|table|equation)s?\s+([A-Za-z_]\w*)", re.I)
# `$if <guard> parameter name(dom) text`: a declaration GAMS makes only when the guard holds. `set` is
# left out on purpose: `$if set <name>` is a test, not a declaration.
GUARDED_RE = re.compile(r"^\s*\$ifi?\b(.*?)\s((?:(?:positive|negative|binary|integer|free)\s+)?"
                        r"(?:variables?|scalars?|parameters?|tables?|equations?))\s+([A-Za-z_]\w*.*)$", re.I)
COMMA_NAME_RE = re.compile(r",\s*([A-Za-z_]\w*)")


def _slashes(text: str) -> int:
    """Unquoted `/` on a line: the delimiters of a data or member list."""
    return QUOTED_RE.sub("", text).count("/")


def _entry(line: str, block: str, path: Path, root: Path, n: int, accidental: list | None) -> dict | None:
    em = ENTRY_RE.match(line)
    if not em or em.group(1).lower() in GAMS_KW:
        return None
    name, dom, desc = em.group(1), (em.group(2) or "").strip("()"), em.group(3)
    default = None
    if "/" in desc:
        desc, _, tail = desc.partition("/")
        default = tail.split("/")[0].strip()
    desc = desc.strip().rstrip(";").strip()
    # GAMS ends an entry at a comma, inside parentheses or not: `p(i) text (e.g., due to x)` declares a
    # second symbol `due`. The index keeps the text as written and reports the accident.
    if accidental is not None and block != "set":
        for m in COMMA_NAME_RE.finditer(QUOTED_RE.sub("", desc)):
            if m.group(1).lower() not in GAMS_KW:
                accidental.append({"declared_by_accident": m.group(1), "in_description_of": name,
                                   "where": f"{rel(path, root)}:{n + 1}"})
                break
    um = UNIT_RE.search(desc)
    return {"name": name, "kind": block, "domain": dom, "description": desc,
            "unit": um.group(1).strip() if um else None, "default": default, "where": f"{rel(path, root)}:{n + 1}"}


def parse_declarations(path: Path, root: Path, warnings: list[str] | None = None,
                       accidental: list | None = None) -> list[dict]:
    raw = read_lines(path)
    clean = strip_comments(raw)
    out: list[dict] = []
    block: str | None = None
    in_data = False   # inside a `/ ... /` list opened on an earlier line: every line is data, not a declaration
    opened_at = 0
    for n, line in enumerate(clean):
        s = line.strip()
        if is_dollar_control(s) and not in_data:
            gm = GUARDED_RE.match(line)
            if gm:   # a guarded one-line declaration; it does not open or close a block
                rec = _entry(gm.group(3), _kind(gm.group(2)), path, root, n, accidental)
                if rec:
                    rec["conditional"] = ("$if" + gm.group(1)).strip()
                    out.append(rec)
                    if _slashes(gm.group(3)) % 2 == 1:
                        in_data, opened_at = True, n + 1
        if not s or is_dollar_control(s):
            continue
        if in_data:
            if _slashes(s) % 2 == 1:   # the closing slash
                in_data = False
                if ";" in QUOTED_RE.sub("", s).rsplit("/", 1)[-1]:
                    block = None
            continue
        bm = BLOCK_RE.match(line)
        if bm:
            block = _kind(bm.group(1))
            rest = bm.group(2).strip()
            if not rest or rest == ";":
                if rest == ";":
                    block = None
                continue
            line = rest
        if block is None:
            continue
        rec = _entry(line, block, path, root, n, accidental)
        if rec and block != "set":
            out.append(rec)
        if _slashes(line) % 2 == 1:   # a list opens here and closes on a later line
            in_data, opened_at = True, n + 1
            continue
        if ";" in s:
            block = None
    if in_data and warnings is not None:
        warnings.append(f"{rel(path, root)}:{opened_at}: a `/` list opened here is not closed by the end of the file; "
                        "declarations after it were not read")
    return out


def head_census(path: Path) -> set[str]:
    """A cross-check, not an independent census: names that follow a declaration keyword on the same
    line (about a tenth of all symbols; names listed on later lines of a block are not seen). It
    catches a parser that skips past such a line. It shares the parser's reading of GAMS, so it cannot
    catch a construct both misread; the independent reference is GAMS's own symbol list
    (`gams main.gms a=c rf=FILE`), which needs GAMS and is not run here."""
    return {m.group(1) for line in strip_comments(read_lines(path)) for m in [HEAD_RE.match(line)]
            if m and m.group(1).lower() not in GAMS_KW}


def build(root: Path, active: dict[str, dict]) -> dict:
    groups: list[dict] = []
    warnings: list[str] = []
    census_missing: list[str] = []
    accidental: list[dict] = []
    census_n = 0

    def read(f: Path) -> list[dict]:
        nonlocal census_n
        syms = parse_declarations(f, root, warnings, accidental)
        heads = head_census(f)
        census_n += len(heads)
        census_missing.extend(f"{rel(f, root)}: {h}" for h in sorted(heads - {d["name"] for d in syms}))
        return syms

    for name in ("core/declarations.gms", "main.gms", "core/macros.gms"):
        f = root / name
        if f.is_file():
            syms = read(f)
            if syms:
                groups.append({"scope": name, "status": "core", "symbols": syms})
    for mod in module_dirs(root):
        info = active[mod.name]
        reals = ([info["active"]] if info["active"] in info["present"] else []) + \
            [r for r in info["present"] if r != info["active"]]
        for real in reals:
            syms: list[dict] = []
            for ph in ("declarations.gms", "input.gms"):
                f = mod / real / ph
                if f.is_file():
                    syms.extend(read(f))
            if syms:
                groups.append({"scope": f"modules/{mod.name}/{real}",
                               "status": "active" if real == info["active"] else "alternative",
                               "symbols": sorted(syms, key=lambda d: d["name"])})
    others: list[dict] = []
    for f in gms_files(root):
        for places in GamsFile(read_lines(f)).mentions.values():
            for m in places:
                if m.role == "declared" and m.statement.what in ("macro", "model", "file"):
                    others.append({"name": m.name, "kind": m.statement.what, "where": f"{rel(f, root)}:{m.line}",
                                   "status": site_tag(f, root, active)})
    others.sort(key=lambda d: (d["kind"], d["where"].split(":")[0], int(d["where"].split(":")[1]), d["name"]))
    n = sum(len(g["symbols"]) for g in groups)
    nu = sum(1 for g in groups for s in g["symbols"] if s["unit"])
    return {"groups": groups, "parse_warnings": warnings, "census_missing": census_missing,
            "accidental_symbols": accidental, "others": others,
            "stats": {"symbols": n, "others": len(others), "with_unit": nu, "accidental_symbols": len(accidental),
                      "conditional": sum(1 for g in groups for s in g["symbols"] if s.get("conditional")),
                      "active_scopes": sum(1 for g in groups if g["status"] != "alternative"),
                      "census_heads": census_n, "census_missing": len(census_missing),
                      "parse_warnings": len(warnings)}}


def render(data: dict) -> str:
    L = ["# Declarations index (machine-generated: every declared symbol with domain, description, "
         "unit and code default)", "",
         "Units are taken from the trailing parenthesis of the description as the developers wrote it. "
         "A sum that mixes `(mio. ha)` with `(1)` is a unit error. Interface symbols "
         "(`vm_ pm_ im_ fm_ sm_ pcm_`) are shared across modules; `vNN_ pNN_ iNN_ fNN_ sNN_` are "
         "module-private. Active realizations first; alternatives are marked.", "",
         f"Stats: {data['stats']['symbols']} symbols, {data['stats']['with_unit']} with a unit.", "",
         f"Cross-check: {data['stats']['census_heads']} of the {data['stats']['symbols']} symbols follow a "
         f"declaration keyword on their own line and were looked for a second way; "
         f"{data['stats']['census_missing']} of those are missing from this index; "
         f"{data['stats']['parse_warnings']} parse warnings. The other symbols were read once. "
         f"{data['stats']['conditional']} symbols are declared only under a `$if` guard (marked conditional). "
         f"Macros, models and files stand at the end.", ""]
    for a in data["accidental_symbols"]:
        L.append(f"- ACCIDENTAL DECLARATION: a comma in the description of `{a['in_description_of']}` makes GAMS "
                 f"declare a second symbol `{a['declared_by_accident']}` and cut the description there ({a['where']})")
    for w in data["parse_warnings"]:
        L.append(f"- PARSE WARNING: {w}")
    for m in data["census_missing"]:
        L.append(f"- MISSING FROM INDEX: {m}")
    if data["parse_warnings"] or data["census_missing"] or data["accidental_symbols"]:
        L.append("")
    for g in data["groups"]:
        tag = {"core": "core", "active": "ACTIVE", "alternative": "alternative, not compiled at default"}[g["status"]]
        L.append(f"## {g['scope']}  ({tag})")
        L.append("")
        L.append("| symbol | kind | domain | description | unit | default | where |")
        L.append("|---|---|---|---|---|---|---|")
        for s in g["symbols"]:
            d = s["description"].replace("|", "/")
            if s.get("conditional"):
                d += f" [conditional: {s['conditional']}]"
            L.append(f"| `{s['name']}` | {s['kind']} | {s['domain']} | {d} | {s['unit'] or ''} | "
                     f"{('`' + s['default'] + '`') if s['default'] is not None else ''} | {s['where']} |")
        L.append("")
    L += ["## Macros, models and files", ""]
    L += [f"- `{x['name']}` ({x['kind']}) at {x['where']}" for x in data["others"]]
    L.append("")
    return "\n".join(L)
