"""gams_index.regen - files under the GAMS tree that the R START LAYER (re)writes at run start.

Three mechanisms in scripts/start_functions.R and scripts/npi_ndc/start_npi_ndc.R: `gms::writeSets`
rewrites sets.gms files from the input data; `write.magpie(..., f)` rewrites specific input files
(coupling prices, bioenergy demand) only when the run names a REMIND report for them (the `if` tests
around the write and the calls that reach it, parsed and cited per file; the report paths default to
NA in config/default.cfg, and the line says so when every test needs one set); the NPI/NDC policy files under modules/32_forestry/input and
modules/35_natveg/input are rewritten together, by one call of calc_NPI_NDC, when the one flag
`cfg$recalc_npi_ndc` is TRUE: set so in the configuration, or "ifneeded" and any one test of the
`ifneeded` block in scripts/start_functions.R holds. The tests read both files (a file or a slice of it
all zeros while its policy switch is not "none"), and the missing-column tests (affexp, ndcdelay) read
npi_ndc_aff_pol.cs3 only; since one flag rewrites both, a test on either file rewrites the other too.
This product parses the block and cites its lines, so each file's line states the joint condition as
the code writes it. A file on this list can legitimately
look wrong or incomplete in a fresh checkout (a dummy download with fewer columns than the set
declares, or all zeros) - the refuted "ndcdelay policy unfed" false bug report was exactly that
(audit L3-1). Any anomaly check on input columns must exclude these files.

This product reads no data values (the context token does not cover them, so a statement about them
would go stale unseen): what it says about a file's content is conditional, and it names the lines
that decide.
"""
from __future__ import annotations

import re
from pathlib import Path

from .common import read_lines, rel

WRITESETS_RE = re.compile(r'writeSets\s*\([^,]+,\s*"([^"]+)"')
ASSIGN_F_RE = re.compile(r'^\s*(\w+)\s*<-\s*"(\.?/?modules/[^"]+)"')
WRITEMAGPIE_RE = re.compile(r'write\.magpie\s*\(.*,\s*(\w+)\s*\)')
OUTFOLDER_RE = re.compile(r'(outfolder_\w+)\s*=\s*c\((.*?)\)')
OUTFILE_RE = re.compile(r'(out_\w+_file)\s*=\s*"([^"]+)"')
RECALC_RE = re.compile(r'cfg\$recalc_npi_ndc\s*(==|<-)\s*"?(\w+)"?')
IFNEEDED_RE = re.compile(r'if\s*\(\s*cfg\$recalc_npi_ndc\s*==\s*"ifneeded"\s*\)')
FLAG_FALSE_RE = re.compile(r'cfg\$recalc_npi_ndc\s*<-\s*FALSE')
RUN_RE = re.compile(r'if\s*\(\s*cfg\$recalc_npi_ndc\s*\)')
READ_RE = re.compile(r'(\w+)\s*<-\s*(?:magclass::)?read\.magpie\(\s*"([^"]+)"\s*\)')
SLICE_RE = re.compile(r'(\w+)\s*<-\s*(\w+)\[\s*,\s*,\s*"(\w+)"\s*\]')
ZERO_RE = re.compile(r'all\(\s*(\w+)\s*==\s*0\s*\)\s*&&\s*\(\s*cfg\$gms\$(\w+)\s*!=\s*"none"\s*\)')
ABSENT_RE = re.compile(r'\w+_missing\s*<-\s*!\s*file\.exists\(\s*"([^"]+)"\s*\)')
MISSING_RE = re.compile(r'(\w+_missing)\s*<-\s*\(\s*cfg\$gms\$(\w+)\s*==\s*"(\w+)"\s*\)')
GETNAMES_RE = re.compile(r'getNames\(\s*(\w+)\s*\)')
DEFAULT_RE = re.compile(r'^\s*cfg\$recalc_npi_ndc\s*<-\s*("?\w+"?)')
FILESVAR_RE = re.compile(r'(\w+)\s*<-\s*paste0\(\s*(outfolder_\w+)\s*,\s*(out_\w+_file)\s*\)')
WRITE_RE = re.compile(r'write\.magpie\(.*,\s*(\w+)\[1\]\s*\)')
FUNC_RE = re.compile(r'^\s*([.\w]+)\s*<-\s*function\s*\(([^)]*)\)')
IF_RE = re.compile(r'^\s*(?:\}\s*else\s+)?if\s*\((.*)\)\s*\{\s*$')
NOTNA_RE = re.compile(r'^\(?\s*!\s*is\.na\(\s*(\w+)\s*\)\s*\)?$')
CFG_DEFAULT_RE = re.compile(r'^\s*cfg\$(\w+)\s*<-\s*([^#]*?)\s*(?:#.*)?$')


def npi_condition(lines: list[str], cfg_lines: list[str]) -> dict:
    """The `ifneeded` block of scripts/start_functions.R, parsed: its line range, the tests it combines into the one
    flag cfg$recalc_npi_ndc (each with the file, and slice, it reads), the line that runs the recalculation when the
    flag is TRUE, and the flag's default in config/default.cfg. Empty fields where the code does not match."""
    out: dict = {"block": None, "tests": [], "run": None, "default": None}
    start = next((n for n, l in enumerate(lines, 1) if IFNEEDED_RE.search(l)), None)
    if start is not None:
        end = next((n for n, l in enumerate(lines, 1) if n > start and FLAG_FALSE_RE.search(l)), None)
        if end is not None:
            out["block"] = (start, end)
            body = list(enumerate(lines, 1))[start - 1:end]
            reads, slices = {}, {}
            for n, l in body:
                m = READ_RE.search(l)
                if m:
                    reads[m.group(1)] = m.group(2).lstrip("./")
                m = SLICE_RE.search(l)
                if m:
                    slices[m.group(1)] = (m.group(2), m.group(3))

            def target(var: str) -> dict:
                if var in slices:
                    parent, sl = slices[var]
                    return {"file": reads.get(parent), "slice": sl}
                return {"file": reads.get(var), "slice": None}
            for n, l in body:
                for m in ZERO_RE.finditer(l):
                    out["tests"].append({"kind": "zeros", "line": n, "switch": m.group(2), **target(m.group(1))})
                m = ABSENT_RE.search(l)
                if m:
                    out["tests"].append({"kind": "absent", "line": n, "switch": None, "file": m.group(1).lstrip("./"), "slice": None})
                m = MISSING_RE.search(l)
                if m:
                    g = GETNAMES_RE.search(l + " " + (lines[n] if n < len(lines) else ""))
                    out["tests"].append({"kind": "missing", "line": n, "switch": m.group(2), "column": m.group(3),
                                         **(target(g.group(1)) if g else {"file": None, "slice": None})})
    out["run"] = next((n for n, l in enumerate(lines, 1) if RUN_RE.search(l)), None)
    for n, l in enumerate(cfg_lines, 1):
        m = DEFAULT_RE.match(l)
        if m:
            out["default"] = (m.group(1), n)
    return out


def _test_words(x: dict) -> str:
    f = (x["file"] or "a file the parser could not name").rsplit("/", 1)[-1]
    where = f"the \"{x['slice']}\" slice of {f}" if x.get("slice") else f
    if x["kind"] == "absent":
        return f"{where} not there (:{x['line']})"
    if x["kind"] == "zeros":
        return f"{where} all zeros while {x['switch']} is not \"none\" (:{x['line']})"
    return f"{where} lacking the column \"{x['column']}\" while {x['switch']} is \"{x['column']}\" (:{x['line']})"


def npi_mechanism(path: str, cond: dict, write: str) -> str:
    """One NPI/NDC file's line: the joint condition, as start_functions.R combines it, with what reads this file."""
    head = (f"NPI/NDC policy file, rewritten at run start by calc_NPI_NDC ({write}) when the one flag "
            f"cfg$recalc_npi_ndc is TRUE"
            + (f" at scripts/start_functions.R:{cond['run']}" if cond.get("run") else ""))
    if cond.get("default"):
        head += f" (default {cond['default'][0]}, config/default.cfg:{cond['default'][1]})"
    if not cond.get("block") or not cond.get("tests"):
        body = (": set so in the configuration, or \"ifneeded\" and a test of the start script holds; this product "
                "could not parse the tests: read the `ifneeded` block of scripts/start_functions.R")
    else:
        a, b = cond["block"]
        tests = cond["tests"]
        body = (f": set so in the configuration, or \"ifneeded\" and any one test of scripts/start_functions.R:{a}-{b} "
                f"holds: {'; '.join(_test_words(x) for x in tests)}. That one flag rewrites all NPI/NDC files together, "
                f"so this file is rewritten when any of these tests holds, also a test on another file")
    return (head + body + ". The downloaded file can be an all-zero dummy; this product does not read the values: "
            "read the files, and the switches in config/default.cfg, before saying what a run uses")


def _enclosing_ifs(lines: list[str], n: int) -> tuple[list[tuple[int, str]], int | None]:
    """The `if (...) {` lines that enclose line n (1-based), innermost first, up to the function that holds it, and
    that function's line (None at top level). Counts braces line by line: R code with braces in strings defeats it."""
    ifs: list[tuple[int, str]] = []
    need = 0
    for k in range(n - 1, 0, -1):
        line = lines[k - 1].split("#", 1)[0]
        need += line.count("}") - line.count("{")
        if need < 0:
            need = 0
            if FUNC_RE.match(line):
                return ifs, k
            m = IF_RE.match(line)
            if m:
                ifs.append((k, m.group(1).strip()))
    return ifs, None


def coupling_condition(lines: list[str], n: int, cfg_lines: list[str]) -> dict:
    """When the write.magpie at line n runs: the chains of `if` tests around it and around each call of the helper
    function that holds it (any one chain whole suffices), the configuration keys the outer function's parameters come
    from, their defaults, and whether every chain needs a parameter that defaults to NA to be set (`!is.na(x)` as one
    of its `&&` terms), so that a default run does not write the file."""
    out: dict = {"chains": [], "params": {}, "default_run": None}
    own, helper_at = _enclosing_ifs(lines, n)
    sites = [own]
    outer = None
    if helper_at is not None:
        helper = FUNC_RE.match(lines[helper_at - 1]).group(1)
        call = re.compile(r'(?<![\w.])' + re.escape(helper) + r'\s*\(')
        sites = []
        for k, l in enumerate(lines, 1):
            if k != helper_at and call.search(l.split("#", 1)[0]) and not FUNC_RE.match(l):
                ifs, outer_at = _enclosing_ifs(lines, k)
                sites.append(own + ifs)
                if outer_at is not None:
                    outer = FUNC_RE.match(lines[outer_at - 1])
    out["chains"] = sites if any(sites) else []
    if outer is not None:
        params = [x.split("=", 1)[0].strip() for x in outer.group(2).split(",") if x.strip()]
        call = re.compile(r'(?<![\w.])' + re.escape(outer.group(1)) + r'\s*\(([^)]*)\)')
        for k, l in enumerate(lines, 1):
            m = call.search(l)
            if m and not FUNC_RE.match(l):
                args = [a.strip() for a in m.group(1).split(",")]
                for prm, arg in zip(params, args):
                    if arg.startswith("cfg$"):
                        out["params"][prm] = {"key": arg[4:], "call": k, "default": None}
    for k, l in enumerate(cfg_lines, 1):
        m = CFG_DEFAULT_RE.match(l)
        if m:
            for v in out["params"].values():
                if v["key"] == m.group(1):
                    v["default"] = (m.group(2), k)

    def off_by_default(chain: list[tuple[int, str]]) -> bool:
        for _, test in chain:
            if "||" in test:
                continue
            for term in test.split("&&"):
                m = NOTNA_RE.match(term.strip())
                v = out["params"].get(m.group(1)) if m else None
                if v and v["default"] and v["default"][0] == "NA":
                    return True
        return False
    if out["chains"]:
        out["default_run"] = not all(c and off_by_default(c) for c in out["chains"])
    return out


def coupling_words(cond: dict) -> str:
    """The condition of one coupling write, in words, with its lines."""
    if not cond["chains"]:
        return ("; this product found no `if` around the write or the calls that reach it: read "
                "scripts/start_functions.R before saying when a run rewrites it")
    chains = [" and ".join(f"`{test}` (:{k})" for k, test in sorted(c)) or "no test (a call outside any `if`)"
              for c in cond["chains"]]
    s = ("; only when " + ("all of these hold at scripts/start_functions.R: " if len(chains) == 1 else
                           "one of these sets of tests holds at scripts/start_functions.R, each set whole: ")
         + "; or ".join(chains))
    used = sorted({m.group(1) for c in cond["chains"] for _, test in c for m in re.finditer(r'\b(\w+)\b', test)
                   if m.group(1) in cond["params"]})
    if used:
        s += (". " + ", ".join(
            f"{p} is cfg${cond['params'][p]['key']} (passed at :{cond['params'][p]['call']}"
            + (f"; default {cond['params'][p]['default'][0]}, config/default.cfg:{cond['params'][p]['default'][1]})"
               if cond['params'][p]['default'] else "; no default found in config/default.cfg)")
            for p in used))
    if cond["default_run"] is False:
        s += ": every set needs a path that defaults to NA, so a default run does not rewrite this file"
    elif cond["default_run"] is None:
        s += ": whether a default run rewrites it this product could not decide; read the tests"
    return s


def build(root: Path, active: dict[str, dict]) -> dict:
    items: list[dict] = []
    sf = root / "scripts" / "start_functions.R"
    present = sf.is_file()
    if present:
        lines = read_lines(sf)
        cfg = root / "config" / "default.cfg"
        cfg_lines = read_lines(cfg) if cfg.is_file() else []
        fvars: dict[str, str] = {}
        # what calls the functions that write the sets
        load = next((n for n, l in enumerate(lines, 1) if re.match(r"\s*download_and_update\(", l)), None)
        when = " and ".join(f"`{t}`" for _, t in _enclosing_ifs(lines, load)[0]) if load else ""
        when = f"; only when {when} at scripts/start_functions.R:{load}" if when else ""
        for n, line in enumerate(lines, 1):
            m = WRITESETS_RE.search(line)
            if m:
                items.append({"path": m.group(1).lstrip("./"), "mechanism": "gms::writeSets (sets regenerated "
                              "from the input data at run start)" + when, "where": f"scripts/start_functions.R:{n}"})
            a = ASSIGN_F_RE.match(line)
            if a:
                fvars[a.group(1)] = a.group(2).lstrip("./")
                if "calib" in a.group(1):
                    key = next((k.group(1) for x in lines[n:n + 12] for k in [re.search(r"cfg\$(recalibrate\w*)\s*==", x)] if k), None)
                    is_ = next((f", {c.split('#')[0].split('<-', 1)[1].strip()} in config/default.cfg:{i}" for i, c in enumerate(cfg_lines, 1)
                                if key and re.match(rf"\s*cfg\${key}\s*<-", c)), "")
                    items.append({"path": fvars[a.group(1)], "mechanism": "calibration file, written only when the start calibrates: "
                                  + (f"`cfg${key}`{is_}; the lines after this one say what \"ifneeded\" tests" if key else "read there when it does"),
                                  "where": f"scripts/start_functions.R:{n}"})
            w = WRITEMAGPIE_RE.search(line)
            if w and w.group(1) in fvars:
                cc = coupling_condition(lines, n, cfg_lines)
                items.append({"path": fvars[w.group(1)], "mechanism": "write.magpie at run start "
                              "(coupling / demand input rewritten from a REMIND report)" + coupling_words(cc),
                              "where": f"scripts/start_functions.R:{n}",
                              "trigger": sorted({f"scripts/start_functions.R:{k}" for c in cc["chains"] for k, _ in c},
                                                key=lambda s: int(s.rsplit(":", 1)[1])),
                              "condition": [[{"line": k, "test": x} for k, x in sorted(c)] for c in cc["chains"]],
                              "default_run": cc["default_run"]})
        cond = npi_condition(lines, cfg_lines)
        trig = ([f"scripts/start_functions.R:{cond['block'][0]}-{cond['block'][1]}"] if cond["block"] else []) + \
               ([f"scripts/start_functions.R:{cond['run']}"] if cond["run"] else [])
        if not trig:
            trig = [f"scripts/start_functions.R:{n}" for n, l in enumerate(lines, 1) if RECALC_RE.search(l)]
    else:
        cond, trig = {"block": None, "tests": [], "run": None, "default": None}, []
    npi = root / "scripts" / "npi_ndc" / "start_npi_ndc.R"
    if npi.is_file():
        nlines = read_lines(npi)
        text = "\n".join(nlines)
        folders = {m.group(1): re.findall(r'"([^"]+)"', m.group(2)) for m in OUTFOLDER_RE.finditer(text)}
        files = {m.group(1): m.group(2) for m in OUTFILE_RE.finditer(text)}
        # the line that writes each file, and the line that copies it on into the module's input folder
        wvar = {m.group(3): m.group(1) for l in nlines for m in [FILESVAR_RE.search(l)] if m}
        wline: dict[str, list[int]] = {}
        for fil, var in wvar.items():
            w = next((n for n, l in enumerate(nlines, 1) if (m := WRITE_RE.search(l)) and m.group(1) == var), None)
            c = next((n for n, l in enumerate(nlines, 1) if w and n >= w and "file.copy(" in l and var in l), None)
            wline[fil] = [x for x in (w, c) if x]
        for fol, fil in ((m.group(2), m.group(3)) for l in nlines for m in [FILESVAR_RE.search(l)] if m):
            for d in folders.get(fol, []):
                if "modules/" in d and fil in files:
                    p = (d.split("modules/", 1)[1]).rstrip("/")
                    path = f"modules/{p}/{files[fil]}"
                    wl = wline.get(fil, [])
                    write = ("scripts/npi_ndc/start_npi_ndc.R writes it"
                             + (f" at :{wl[0]}" if wl else "")
                             + (f" and copies it into this folder at :{wl[1]}" if len(wl) == 2 else ""))
                    items.append({"path": path, "mechanism": npi_mechanism(path, cond, write),
                                  "where": "scripts/npi_ndc/start_npi_ndc.R" + (f":{wl[0]}" if wl else ""),
                                  "trigger": trig, "condition": cond["tests"]})
    items.sort(key=lambda d: (d["path"], d["where"]))
    return {"present": present, "items": items, "stats": {"files": len(items)}}


def render(data: dict) -> str:
    L = ["# Regenerated at run start (machine-generated: GAMS-tree files the R start layer rewrites)", ""]
    if not data["present"]:
        L.append("scripts/start_functions.R is not present in this tree - the start layer was not mirrored.")
        return "\n".join(L)
    L += ["These files are rewritten by `Rscript start.R` before GAMS compiles, each only under the "
          "condition named on its line. In a fresh checkout they may be placeholders (fewer columns "
          "than a set declares, all zeros, stale members in a sets.gms). This product reads no data values: "
          "whether a file on disk is one is for you to read. Reasoning about them from the checkout or from "
          "git history alone is unsafe: grep scripts/ for the file before calling an input missing or a "
          "policy unfed.", "",
          f"Stats: {data['stats']['files']} files.", ""]
    for x in data["items"]:
        trig = f"; condition: {', '.join(x['trigger'])}" if x.get("trigger") else ""
        L.append(f"- `{x['path']}` - {x['mechanism']} ({x['where']}{trig})")
    L.append("")
    return "\n".join(L)
