"""gams_index.equations - the equation index with VERBATIM bodies.

One row per equation statement in every realization's equations.gms (active realizations first,
alternatives flagged): name, line, relation, LHS/RHS symbols - and the statement text itself,
because a symbol list without set slices, `$` conditions, macros and constants renders
q52_emis_co2_actual and q56_emis_pricing_co2 identical when the `"actual"` vs
`"%c56_carbon_stock_pricing%"` slice is the whole answer (L2-3). Symbols include `m_` macros and
`%setglobal%` references.
"""
from __future__ import annotations

import re
from pathlib import Path

from .common import module_dirs, read_lines, rel, strip_comments

SYM_RE = re.compile(r"\b(?:vm|v\d+|pm|p\d+|im|i\d+|fm|f\d+|sm|s\d+|pcm|pc\d+|m|cm|c\d+)_\w+|%\w+%")
HEAD_RE = re.compile(r"^\s*(q\w+)\s*(\([^)]*\))?\s*(\$.*?)?\s*\.\.", re.S)
REL_RE = re.compile(r"=[elg]=", re.I)


def parse_equations(path: Path, root: Path) -> list[dict]:
    raw = read_lines(path)
    clean = strip_comments(raw)
    out: list[dict] = []
    buf: list[tuple[int, str]] = []
    for n, line in enumerate(clean, 1):
        if not line.strip() and not buf:
            continue
        buf.append((n, line))
        if ";" in line:
            text = " ".join(l.strip() for _, l in buf)
            start, end = buf[0][0], buf[-1][0]
            buf = []
            if ".." not in text or not REL_RE.search(text):
                continue
            head, body = text.split("..", 1)
            hm = HEAD_RE.match(head + "..")
            rm = REL_RE.search(body)
            if not hm or not rm:
                continue
            lhs, rhs = body[:rm.start()], body[rm.end():]
            # skip leading blank raw lines inside the statement window
            while start < end and not raw[start - 1].strip():
                start += 1
            out.append({"name": hm.group(1), "domain": (hm.group(2) or "").strip("()"),
                        "condition": (hm.group(3) or "").strip(), "line": start, "end": end,
                        "rel": rm.group(0), "lhs": sorted(set(SYM_RE.findall(lhs))),
                        "rhs": sorted(set(SYM_RE.findall(rhs))),
                        "body": "\n".join(raw[start - 1:end]), "file": rel(path, root)})
    return out


def build(root: Path, active: dict[str, dict]) -> dict:
    files: list[dict] = []
    total = 0
    for mod in module_dirs(root):
        info = active[mod.name]
        for real in info["present"]:
            f = mod / real / "equations.gms"
            if not f.is_file():
                continue
            eqs = parse_equations(f, root)
            total += len(eqs)
            files.append({"module": mod.name, "realization": real,
                          "status": "active" if real == info["active"] else "alternative",
                          "file": rel(f, root), "equations": eqs})
    files.sort(key=lambda d: (d["status"] != "active", d["file"]))
    return {"files": files, "stats": {"equations": total, "files": len(files),
                                      "active_files": sum(1 for f in files if f["status"] == "active")}}


def render(data: dict) -> str:
    L = ["# Equation index (machine-generated: every equation statement, with its verbatim body)", "",
         "Rows list the symbols on each side (interface `vm_/pm_/im_/fm_`, module-private `vNN_/pNN_`, "
         "macros `m_`, `%setglobal%` references); the fenced block is the statement as written, so set "
         "slices, `$` conditions and constants are not lost. Active realizations first; alternatives are "
         "marked and are NOT compiled at default.", "",
         f"Stats: {data['stats']['equations']} equations in {data['stats']['files']} files "
         f"({data['stats']['active_files']} active).", ""]
    for f in data["files"]:
        tag = "ACTIVE" if f["status"] == "active" else "alternative, not compiled at default"
        L.append(f"## {f['file']}  ({tag})")
        L.append("")
        L.append("| equation | line | rel | LHS symbols | RHS symbols |")
        L.append("|---|---|---|---|---|")
        for e in f["equations"]:
            dom = f"({e['domain']})" if e["domain"] else ""
            L.append(f"| `{e['name']}{dom}` | {e['line']} | `{e['rel']}` | {', '.join(e['lhs'])} | {', '.join(e['rhs'])} |")
        L.append("")
        for e in f["equations"]:
            L.append(f"### `{e['name']}`  ({f['file']}:{e['line']}-{e['end']})")
            L.append("```gams")
            L.append(e["body"])
            L.append("```")
            L.append("")
    return "\n".join(L)
