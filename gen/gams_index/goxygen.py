"""gams_index.goxygen - the model's own `*'` documentation, gathered per module.

Walks module.gms first (@title/@description/@authors - what an asker reads first), then every
.gms file of each realization in realization.gms include order (active realizations first,
alternatives flagged), so files outside the classic phase list (exodietmacro.gms, intersolve.gms,
solve.gms) are not silently dropped (L1-6/L2-7/L5-4). `*' @code` ... `*' @stop` blocks keep the
code they annotate; in equations.gms each run of doc lines is followed by the name of the
equation it precedes. This is the model's prose, regenerated with the code and never audited here:
it can lag the code (three stale statements were found on 2c02843ec) - verify against the
equation and bounds indexes.
"""
from __future__ import annotations

import re
from pathlib import Path

from .common import module_dirs, phase_files, read_lines, rel

EQ_HEAD_RE = re.compile(r"^\s*(q\w+)\s*(?:\([^)]*\))?\s*(?:\$.*?)?\s*\.\.")


def extract_file(path: Path, root: Path) -> list[dict]:
    """[{kind: doc|code|next_equation, line, text}] in file order."""
    raw = read_lines(path)
    out: list[dict] = []
    in_code = False
    run_open = False
    for n, line in enumerate(raw, 1):
        if line.startswith("*'"):
            text = line[2:].rstrip()
            text = text[1:] if text.startswith(" ") else text
            if text.strip() == "@code":
                in_code = True
                out.append({"kind": "code_start", "line": n, "text": ""})
                continue
            if text.strip() == "@stop":
                in_code = False
                out.append({"kind": "code_stop", "line": n, "text": ""})
                continue
            out.append({"kind": "doc", "line": n, "text": text})
            run_open = True
            continue
        if in_code:
            out.append({"kind": "code", "line": n, "text": line})
            continue
        if run_open and path.name == "equations.gms":
            m = EQ_HEAD_RE.match(line)
            if m:
                out.append({"kind": "next_equation", "line": n, "text": m.group(1)})
                run_open = False
            elif line.strip() and not line.startswith("*"):
                run_open = False
    return out


def build(root: Path, active: dict[str, dict]) -> dict:
    mods: list[dict] = []
    total_doc = 0
    n_desc = 0
    for mod in module_dirs(root):
        info = active[mod.name]
        entry = {"module": mod.name, "module_gms": [], "realizations": []}
        mg = mod / "module.gms"
        if mg.is_file():
            entry["module_gms"] = extract_file(mg, root)
            total_doc += sum(1 for x in entry["module_gms"] if x["kind"] == "doc")
        reals = ([info["active"]] if info["active"] in info["present"] else []) + \
            [r for r in info["present"] if r != info["active"]]
        for real in reals:
            rd = mod / real
            files = ["realization"] + phase_files(rd)
            fl: list[dict] = []
            for ph in files:
                f = rd / f"{ph}.gms"
                if not f.is_file():
                    continue
                items = extract_file(f, root)
                docs = sum(1 for x in items if x["kind"] == "doc")
                markers = sum(1 for x in items if x["kind"] in ("code_start", "code_stop"))
                if docs or markers:
                    fl.append({"file": rel(f, root), "items": items, "doc_lines": docs, "marker_lines": markers})
                    total_doc += docs
                    if any("@description" in x["text"] for x in items if x["kind"] == "doc"):
                        n_desc += 1
            entry["realizations"].append({"realization": real,
                                          "status": "active" if real == info["active"] else "alternative",
                                          "files": fl})
        mods.append(entry)
    return {"modules": mods, "stats": {"doc_lines": total_doc, "files_with_description": n_desc}}


def render(data: dict) -> str:
    L = ["# Goxygen extract (machine-generated: the model's own `*'` doc comments, per module, in "
         "include order)", "",
         "This is MAgPIE's inline documentation as written by its developers. It regenerates with "
         "the code but is not verified against the code by anyone here - a line can lag the "
         "equation it describes. Treat it as intent; check the equation index and bounds index for "
         "what the code does. `@code` blocks keep their code; in equations.gms every run of doc lines "
         "names the equation it precedes.", "",
         f"Stats: {data['stats']['doc_lines']} doc lines; {data['stats']['files_with_description']} "
         f"files carry an @description.", ""]
    for m in data["modules"]:
        L.append(f"## modules/{m['module']}")
        L.append("")
        if m["module_gms"]:
            L.append(f"### modules/{m['module']}/module.gms")
            for x in m["module_gms"]:
                if x["kind"] == "doc":
                    L.append(x["text"])
            L.append("")
        for r in m["realizations"]:
            tag = "ACTIVE" if r["status"] == "active" else "alternative, not compiled at default"
            for f in r["files"]:
                L.append(f"### {f['file']}  ({tag}; {f['doc_lines']} doc lines)")
                in_code = False
                for x in f["items"]:
                    if x["kind"] == "doc":
                        L.append(x["text"])
                    elif x["kind"] == "code_start":
                        if not in_code:  # a second @code inside an open block (seen in the tree) opens nothing
                            L.append("```gams")
                        in_code = True
                    elif x["kind"] == "code":
                        L.append(x["text"])
                    elif x["kind"] == "code_stop":
                        if in_code:  # a bare @stop closes a @description/@limitations block, not a fence
                            L.append("```")
                        in_code = False
                    elif x["kind"] == "next_equation":
                        L.append(f"-> next equation: `{x['text']}` ({f['file']}:{x['line']})")
                if in_code:
                    L.append("```")
                L.append("")
    return "\n".join(L)
