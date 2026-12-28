"""gams_index.ondemand - ENVIRONMENT-DEPENDENT checks, run only on explicit build flags.

Neither product here is deterministic for a tree: `compile_matrix` needs a GAMS installation
(wall times, solver-dependent messages) and `input_columns` needs the downloaded input data (not in
git; bumped per `cfg$input` without any module change). Both therefore stay out of the default
product list and out of the regeneration gate (gate.py); they are run with
`build.py --compile` / `--input-columns` and read like a measurement with a recorded baseline.

compile_matrix (audit L1-2/L3-3, the nl_fix error-171 finding): compile-only (`gams main.gms a=c`)
on a SYMLINKED copy of the tree under a temp dir - GAMS writes its listing, log and `$onecho`
option files into the working directory, never into the tree. The default main.gms is the
BASELINE (on 2c02843ec it emits a `STRAY NAME ... OF TYPE PARAM` warning - recorded, not new);
then every alternative realization of every module is compiled by rewriting that module's
`$setglobal <key>` line, and the codes NEW relative to the baseline are reported with up to six
excerpts (the listing's `**** LINE n INCLUDE path` chain names the offending file and line). Phase
files that are dead at default (nl_fix / nl_release / nl_relax in active realizations) are
compiled by the 80_optimization alternative that batincludes their phase; because a phase
batinclude pulls in EVERY module's file at once, the (dead file) x (optimization realization) rows
are attributed by file path from that one compile, not compiled separately.

input_columns (audit L3-1, the refuted "ndcdelay policy unfed" report): for every `table` declared
in an active realization's input.gms/declarations.gms whose data comes from an `$include` in the
same statement block, the file's header row (the LAST domain set's labels) is compared with the
set's static members; `$if "%key%" == "value"` guards are resolved against config/default.cfg
(manipulateConfig overwrites the `$setglobal` at run start), then the same file's `$setglobal`,
then main.gms; `$if exist` guards mark a missing file as compile-safe. `parameter` declarations
read LIST-form files (`key,...,value`, no header) and get an existence check only. Files the R
start layer regenerates (the regeneration product) are reported under their own heading and are
never defects - in a fresh checkout they are placeholders.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import time
from collections import Counter
from pathlib import Path

from .common import is_dollar_control, module_dirs, read_lines, read_text, rel, strip_comments

# ----------------------------------------------------------------------------------------------
# compile matrix
# ----------------------------------------------------------------------------------------------

STAGE_LINKS = ("modules", "core", "config", "scripts", "input")
GAMS_ARGS = ["a=c", "lo=2"]  # compile-only; log to file
MARK_RE = re.compile(r"\$(\d{1,3})(?!\d)")  # GAMS codes are 1-3 digits ($12 `;` expected, $171)
SUMMARY_RE = re.compile(r"^\*\*\*\* +(\d{1,3})\s\s+(.*\S)\s*$")
CONT_RE = re.compile(r"^\*\*\*\* {5,}\S")  # continuation line of a multi-line summary message
LST_LINE_RE = re.compile(r"^\*\*\*\* LINE\s+(\d+)\s+(INCLUDE|BATINCLUDE|INPUT|LIBINCLUDE|SYSINCLUDE)\s+(.*\S)\s*$")
ERRCOUNT_RE = re.compile(r"^\*\*\*\* (\d+) ERROR\(S\)")
SRC_NUM_RE = re.compile(r"^\s*\d+\s+(.*)$")
VERSION_RE = re.compile(r"^GAMS\s+(\S+)")
NOISE_PREFIXES = ("**** FILE SUMMARY", "**** USER ERROR(S) ENCOUNTERED")
MAX_EXCERPTS = 6


def stage_tree(root: Path, work: Path) -> list[str]:
    """Symlink the top-level tree entries GAMS reads into `work`; main.gms is COPIED (rewritten per
    case). Returns the entries linked."""
    work.mkdir(parents=True, exist_ok=True)
    linked: list[str] = []
    for name in STAGE_LINKS:
        src = root / name
        if src.exists():
            (work / name).symlink_to(src, target_is_directory=src.is_dir())
            linked.append(name)
    shutil.copy2(root / "main.gms", work / "main.gms")
    return linked


def rewrite_setglobal(main_text: str, key: str, value: str) -> tuple[str, int]:
    """Replace the value of `$setglobal <key> <value>` in main.gms text; returns (text, matches)."""
    pat = re.compile(r"^(\$setglobal\s+)(" + re.escape(key) + r")(\s+)(\S+)(.*)$", re.I | re.M)
    n = len(pat.findall(main_text))
    new = pat.sub(lambda m: f"{m.group(1)}{m.group(2)}{m.group(3)}{value}{m.group(5)}", main_text)
    return new, n


def _relative(path_text: str, work: Path) -> str:
    """Tree-relative path from a listing path. GAMS prints the REAL cwd (`/private/tmp/...` on macOS
    for a `/tmp/...` work dir) plus the symlinked component, so both spellings of `work` are tried;
    the fallback keeps only the tree-relative tail. Never returns an absolute path."""
    t = path_text.strip().replace("\\", "/")
    for base in (work.as_posix(), os.path.realpath(work).replace(os.sep, "/")):
        if t.startswith(base + "/"):
            return t[len(base) + 1:]
    for anchor in ("/modules/", "/core/", "/config/", "/scripts/"):
        k = t.find(anchor)
        if k >= 0:
            return t[k + 1:]
    return t.rsplit("/", 1)[-1]


def parse_listing(text: str, work: Path) -> dict:
    """Every `****` line of a GAMS listing, classified: inline `$NNN` markers (with the source line
    above and the offending file:line from the `**** LINE` chain below), `**** NNN  message`
    summaries, the `N ERROR(S)` count, and code-less `****` lines (warnings such as STRAY NAME)."""
    lines = text.splitlines()
    codes: Counter[str] = Counter()
    summary: dict[str, str] = {}
    excerpts: list[dict] = []
    warnings: list[str] = []
    by_file: dict[str, Counter[str]] = {}
    star = 0
    errors_total: int | None = None
    last_summary: str | None = None
    version = None
    for line in lines[:3]:
        m = VERSION_RE.match(line)
        if m:
            version = m.group(1)
            break
    for i, line in enumerate(lines):
        if "****" not in line:
            continue
        star += 1
        if line.startswith(NOISE_PREFIXES):
            continue
        me = ERRCOUNT_RE.match(line)
        if me:
            errors_total = int(me.group(1))
            continue
        if LST_LINE_RE.match(line):
            continue  # consumed by the marker that precedes it
        found = MARK_RE.findall(line)
        if found:
            for c in found:
                codes[c] += 1
            src = ""
            if i > 0:
                ms = SRC_NUM_RE.match(lines[i - 1])
                src = (ms.group(1) if ms else lines[i - 1]).strip()
            floc: tuple[str, int] | None = None
            for j in range(i + 1, min(i + 4, len(lines))):
                ml = LST_LINE_RE.match(lines[j])
                if ml:
                    floc = (_relative(ml.group(3), work), int(ml.group(1)))
                    break
            if floc:
                by_file.setdefault(floc[0], Counter()).update(found)
            excerpts.append({"codes": found, "file": floc[0] if floc else None,
                             "line": floc[1] if floc else None, "source": src[:160]})
            continue
        ms2 = SUMMARY_RE.match(line)
        if ms2:
            summary.setdefault(ms2.group(1), ms2.group(2))
            last_summary = ms2.group(1)
            continue
        if CONT_RE.match(line) and last_summary is not None:
            summary[last_summary] += " " + line.strip("* ").strip()
            continue
        w = line.strip()
        if w not in warnings:
            warnings.append(w)
    return {"gams_version": version, "star_lines": star, "codes": dict(sorted(codes.items())),
            "summary": dict(sorted(summary.items())), "errors_total": errors_total,
            "warnings": warnings[:20], "excerpts": excerpts,
            "errors_by_file": {f: dict(sorted(c.items())) for f, c in sorted(by_file.items())}}


def compile_case(work: Path, gams: str, main_text: str, label: str, timeout: int = 600) -> dict:
    (work / "main.gms").write_text(main_text, encoding="utf-8")
    for f in ("main.lst", "main.log"):
        if (work / f).exists():
            (work / f).unlink()
    t0 = time.perf_counter()
    try:
        p = subprocess.run([gams, "main.gms", *GAMS_ARGS], cwd=str(work), capture_output=True,
                           text=True, timeout=timeout)
        rc: int | str = p.returncode
    except subprocess.TimeoutExpired:
        rc = f"timeout after {timeout}s"
    wall = round(time.perf_counter() - t0, 2)
    lst = work / "main.lst"
    out = {"label": label, "rc": rc, "wall_s": wall}
    if lst.is_file():
        out.update(parse_listing(read_text(lst), work))
    else:
        out.update({"error": "no listing produced", "codes": {}, "summary": {}, "warnings": [],
                    "excerpts": [], "errors_by_file": {}, "star_lines": 0, "errors_total": None,
                    "gams_version": None})
    return out


def compile_matrix(root: Path, active: dict[str, dict], ctx: dict, gams: str = "gams",
                   cases: list[str] | None = None) -> dict:
    """Baseline + every alternative realization (label `module/realization`) + dead-phase-file
    attribution rows. `cases` restricts the alternatives compiled (labels); the baseline always runs."""
    ri = ctx["realization_index"]
    main_text = read_text(root / "main.gms")
    alts: list[dict] = []
    with tempfile.TemporaryDirectory(prefix="gams_index_compile_") as td:
        work = Path(td) / "work"
        linked = stage_tree(root, work)
        base = compile_case(work, gams, main_text, "baseline")
        base_codes = set(base["codes"])
        base_warn = set(base["warnings"])
        for r in ri["rows"]:
            for alt in r["alternatives"]:
                label = f"{r['module']}/{alt}"
                if cases is not None and label not in cases:
                    continue
                text, n = rewrite_setglobal(main_text, r["key"], alt)
                if n != 1:
                    alts.append({"label": label, "module": r["module"], "key": r["key"], "realization": alt,
                                 "error": f"expected exactly one `$setglobal {r['key']}` line in main.gms, found {n}",
                                 "rc": None, "wall_s": 0.0, "codes": {}, "new_codes": [], "new_warnings": [],
                                 "excerpts": [], "errors_by_file": {}, "summary": {}, "errors_total": None})
                    continue
                res = compile_case(work, gams, text, label)
                res.update({"module": r["module"], "key": r["key"], "realization": alt,
                            "new_codes": sorted(set(res["codes"]) - base_codes),
                            "new_warnings": [w for w in res["warnings"] if w not in base_warn]})
                res["excerpts_total"] = len(res["excerpts"])
                res["excerpts"] = res["excerpts"][:MAX_EXCERPTS]
                alts.append(res)
    base["excerpts_total"] = len(base["excerpts"])
    base["excerpts"] = base["excerpts"][:MAX_EXCERPTS]
    # (dead phase file) x (optimization realization batincluding that phase): attributed by file
    by_label = {a["label"]: a for a in alts}
    dead_rows: list[dict] = []
    for d in ri["dead_phase_files"]:
        for opt_real, hits in ri["optimization_phases"].items():
            if d["phase"] not in {h["phase"] for h in hits}:
                continue
            row = {"file": d["file"], "phase": d["phase"], "optimization": opt_real}
            if opt_real == ri["active_optimization"]:
                row.update({"compiled": True, "note": "active optimization - covered by the baseline",
                            "codes": base["errors_by_file"].get(d["file"], {})})
            elif opt_real in by_label and "error" not in by_label[opt_real]:
                row.update({"compiled": True, "note": f"from the `{opt_real}` compile",
                            "codes": by_label[opt_real]["errors_by_file"].get(d["file"], {})})
            else:
                row.update({"compiled": False, "codes": {},
                            "note": "not compiled" + (" (restricted case list)" if cases is not None
                                                      else " (not a wired alternative)")})
            dead_rows.append(row)
    n_new = sum(1 for a in alts if a.get("new_codes"))
    return {"gams": gams, "gams_args": GAMS_ARGS, "gams_version": base.get("gams_version"),
            "staged_links": linked, "baseline": base, "alternatives": alts, "dead_phase_rows": dead_rows,
            "stats": {"compiles": 1 + sum(1 for a in alts if "error" not in a),
                      "wall_s_total": round(base["wall_s"] + sum(a["wall_s"] for a in alts), 1),
                      "alternatives_with_new_codes": n_new,
                      "rewrite_errors": sum(1 for a in alts if "error" in a),
                      "dead_phase_rows": len(dead_rows),
                      "dead_phase_rows_with_errors": sum(1 for r in dead_rows if r["codes"])}}


def _fmt_codes(codes: dict) -> str:
    return ", ".join(f"{c}x{n}" for c, n in codes.items()) if codes else "-"


def _excerpt_lines(res: dict) -> list[str]:
    L: list[str] = []
    for x in res["excerpts"]:
        loc = f"{x['file']}:{x['line']}" if x["file"] else "(location not shown in the listing)"
        L.append(f"  - `${'/$'.join(x['codes'])}` at {loc}: `{x['source']}`")
    if res.get("excerpts_total", 0) > len(res["excerpts"]):
        L.append(f"  - ... {res['excerpts_total'] - len(res['excerpts'])} more marker(s) not shown")
    return L


def render_compile(data: dict) -> str:
    b = data["baseline"]
    s = data["stats"]
    L = ["# Compile matrix (machine-generated, ENVIRONMENT-DEPENDENT: needs GAMS + input data; not gated)", "",
         f"`{data['gams']} main.gms {' '.join(data['gams_args'])}` (compile-only) on a symlinked copy of the tree; "
         f"GAMS {data.get('gams_version') or 'version unknown'}. Links staged: {', '.join(data['staged_links'])}. "
         "Error codes are GAMS compilation codes (`$171` = domain violation, `$140` = unknown symbol, "
         "`$257` = solve not checked after earlier errors, `$141` = symbol declared but never assigned - "
         "the last one cascades from any earlier error). Wall times are per compile on this machine.", "",
         f"Stats: {s['compiles']} compiles, {s['wall_s_total']} s total; {s['alternatives_with_new_codes']} "
         f"alternative realizations introduce codes absent from the baseline; {s['rewrite_errors']} "
         f"`$setglobal` rewrite errors; {s['dead_phase_rows_with_errors']}/{s['dead_phase_rows']} dead-phase-file "
         "rows carry errors.", "",
         "## Baseline (main.gms as checked in)", "",
         f"- return code {b['rc']}, {b['wall_s']} s, {b['star_lines']} `****` lines, "
         f"error markers: {_fmt_codes(b['codes'])}, `N ERROR(S)` count: {b['errors_total'] if b['errors_total'] is not None else 'not printed (clean compile)'}"]
    if b["warnings"]:
        L.append("- code-less `****` lines (the BASELINE warnings - recorded, not new):")
        L += [f"  - `{w}`" for w in b["warnings"]]
    if b["excerpts"]:
        L.append("- excerpts:")
        L += _excerpt_lines(b)
    L += ["", "## Alternative realizations (one compile each; codes NEW relative to the baseline)", "",
          "| module / realization | cfg key | rc | wall s | new codes | all markers | new code-less warnings |",
          "|---|---|---|---|---|---|---|"]
    for a in data["alternatives"]:
        if "error" in a:
            L.append(f"| {a['label']} | `{a['key']}` | - | - | REWRITE ERROR: {a['error']} | - | - |")
            continue
        L.append(f"| {a['label']} | `{a['key']}` | {a['rc']} | {a['wall_s']} | "
                 f"{', '.join('$' + c for c in a['new_codes']) or 'none'} | {_fmt_codes(a['codes'])} | "
                 f"{'; '.join(a['new_warnings']) or '-'} |")
    L.append("")
    L.append("### Excerpts (up to 6 per case; file:line from the listing's include chain)")
    L.append("")
    for a in data["alternatives"]:
        if "error" in a or not a["excerpts"]:
            continue
        L.append(f"- `{a['label']}`: " + "; ".join(f"`{c}` {t}" for c, t in a["summary"].items()))
        L += _excerpt_lines(a)
    if not any(a.get("excerpts") for a in data["alternatives"]):
        L.append("- none")
    L += ["", "## Phase files dead at default x optimization realization that batincludes their phase", "",
          "(errors attributed by file from the optimization-alternative compile - a phase batinclude "
          "compiles every module's file for that phase at once, so one compile covers all rows for that "
          "realization)", "",
          "| dead phase file | phase | optimization realization | compiled | error markers in this file | note |",
          "|---|---|---|---|---|---|"]
    for r in data["dead_phase_rows"]:
        L.append(f"| `{r['file']}` | {r['phase']} | `{r['optimization']}` | {'yes' if r['compiled'] else 'no'} "
                 f"| {_fmt_codes(r['codes'])} | {r['note']} |")
    if not data["dead_phase_rows"]:
        L.append("| - | - | - | - | - | none |")
    L.append("")
    return "\n".join(L)


# ----------------------------------------------------------------------------------------------
# input columns
# ----------------------------------------------------------------------------------------------

DECL_RE = re.compile(r"^\s*(table|parameters?)\s+([A-Za-z_]\w*)\s*\(([^)]*)\)", re.I)
INCLUDE_RE = re.compile(r'^\s*(?:(\$if\w*\s+[^$]*?)\s*)?\$include\s+"([^"]+)"', re.I)
GUARD_KEY_RE = re.compile(r'^\$if\w*\s+(not\s+)?"%(\w+)%"\s*==\s*"([^"]*)"\s*$', re.I)
GUARD_EXIST_RE = re.compile(r'^\$if\w*\s+(not\s+)?exist\s+"([^"]+)"\s*$', re.I)
SETGLOBAL_RE = re.compile(r"^\$setglobal\s+(\w+)\s*(.*?)\s*$", re.I)
CFG_ANY_RE = re.compile(r'^\s*cfg\$gms\$(\w+)\s*(?:<-|=)\s*(["\']([^"\']*)["\']|[^#\s]+)')


def _cfg_values(root: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    cfg = root / "config" / "default.cfg"
    if cfg.is_file():
        for line in read_lines(cfg):
            if line.lstrip().startswith("#"):
                continue
            m = CFG_ANY_RE.match(line)
            if m:
                out[m.group(1)] = m.group(3) if m.group(3) is not None else m.group(2)
    return out


def _setglobals(lines: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in lines:
        m = SETGLOBAL_RE.match(line.strip())
        if m:
            out.setdefault(m.group(1), m.group(2).strip('"'))
    return out


def _header_columns(path: Path, n_domains: int) -> tuple[list[str], list[str]] | None:
    """(placeholders, columns) from the first non-comment, non-empty line. In `$ondelim` table
    format the first n_domains-1 header cells stand for the row-key columns and are ignored by
    GAMS whatever their text (madrat writes `dummy`, hand-made files write e.g. `t_all`); every
    later cell is a column label - a surplus `dummy` there is a real extra column."""
    try:
        with path.open(encoding="utf-8", errors="replace") as fh:
            for _ in range(200):
                line = fh.readline()
                if not line:
                    return None
                if line.startswith("*") or not line.strip():
                    continue
                cells = [c.strip() for c in line.rstrip("\n").split(",")]
                k = max(n_domains - 1, 0)
                return cells[:k], [c for c in cells[k:] if c]
    except OSError:
        return None
    return None


def _static_sets(ctx: dict) -> tuple[dict[str, list[str]], dict[str, str]]:
    members: dict[str, list[str]] = {}
    for status in ("core", "active"):
        for x in ctx.get("sets_index", {}).get("static", []):
            if x.get("status") == status and x["name"] not in members:
                members[x["name"]] = list(x["members"]) + [m for _, right in x.get("pairs", []) for m in right]
    alias_of: dict[str, str] = {}
    for a in ctx.get("sets_index", {}).get("aliases", []):
        if a.get("status") == "alternative":
            continue
        base = a["alias"][0]
        for other in a["alias"][1:]:
            alias_of.setdefault(other, base)
    return members, alias_of


def input_columns(root: Path, active: dict[str, dict], ctx: dict) -> dict:
    cfg = _cfg_values(root)
    main_sg = _setglobals(strip_comments(read_lines(root / "main.gms"))) if (root / "main.gms").is_file() else {}
    regen = {x["path"] for x in ctx.get("regenerated_at_run_start", {}).get("items", [])}
    members, alias_of = _static_sets(ctx)
    rows: list[dict] = []
    for mod in module_dirs(root):
        info = active[mod.name]
        adir = info["active_dir"]
        if adir is None:
            continue
        for ph in ("input.gms", "declarations.gms"):
            f = adir / ph
            if not f.is_file():
                continue
            clean = strip_comments(read_lines(f))
            local_sg: dict[str, str] = {}
            cur: dict | None = None
            for n, line in enumerate(clean, 1):
                ms = SETGLOBAL_RE.match(line.strip())
                if ms:
                    local_sg.setdefault(ms.group(1), ms.group(2).strip('"'))
                md = DECL_RE.match(line)
                if md:
                    cur = {"kind": "table" if md.group(1).lower() == "table" else "parameter",
                           "name": md.group(2), "domain": [d.strip() for d in md.group(3).split(",")], "line": n}
                mi = INCLUDE_RE.match(line)
                if mi and cur is not None:
                    rows.append(_check_include(root, f, n, cur, mi.group(1) or "", mi.group(2), cfg, local_sg,
                                               main_sg, regen, members, alias_of, mod.name, info["active"]))
                if ";" in line and cur is not None and not is_dollar_control(line):
                    cur = None
    st = Counter(r["status"] for r in rows)
    return {"rows": rows, "cfg_keys_seen": len(cfg), "regen_paths": sorted(regen),
            "stats": {"includes": len(rows), **{k: st.get(k, 0) for k in
                      ("defect", "clean", "regenerated", "missing", "missing_exist_guarded", "skipped",
                       "list_form", "set_not_static", "guard_unresolved")}}}


def _check_include(root: Path, f: Path, n: int, cur: dict, guard: str, inc: str, cfg: dict, local_sg: dict,
                   main_sg: dict, regen: set, members: dict, alias_of: dict, module: str, realization: str) -> dict:
    relpath = inc[2:] if inc.startswith("./") else inc
    path = root / relpath
    row = {"module": module, "realization": realization, "where": f"{rel(f, root)}:{n}", "kind": cur["kind"],
           "name": cur["name"], "domain": ",".join(cur["domain"]), "set": cur["domain"][-1] if cur["domain"] else "",
           "file": relpath, "guard": guard.strip(), "guard_value": None, "guard_source": None,
           "regenerated": relpath in regen, "present": path.is_file(), "missing_members": [], "extra_columns": [],
           "n_columns": None, "n_members": None, "status": None, "note": ""}
    g = guard.strip()
    if g:
        mk = GUARD_KEY_RE.match(g)
        me = GUARD_EXIST_RE.match(g)
        if mk:
            neg, key, want = bool(mk.group(1)), mk.group(2), mk.group(3)
            if key in cfg:
                val, src = cfg[key], "config/default.cfg"
                if key in local_sg and local_sg[key] != val:
                    row["note"] = f"input.gms `$setglobal {key} {local_sg[key]}` differs from default.cfg `{val}` (cfg wins at run start)"
            elif key in local_sg:
                val, src = local_sg[key], rel(f, root)
            elif key in main_sg:
                val, src = main_sg[key], "main.gms"
            else:
                row.update({"status": "guard_unresolved", "note": f"`%{key}%` declared nowhere I looked"})
                return row
            row.update({"guard_value": val, "guard_source": src})
            live = (val.lower() == want.lower()) != neg
            if not live:
                row["status"] = "skipped"
                return row
        elif me:
            neg = bool(me.group(1))
            exists = (root / (me.group(2)[2:] if me.group(2).startswith("./") else me.group(2))).is_file()
            if exists == neg:
                row["status"] = "missing_exist_guarded" if not exists else "skipped"
                return row
        else:
            row.update({"status": "guard_unresolved", "note": "guard form not understood; file checked anyway"})
            # fall through and still check the file
    if not path.is_file():
        row["status"] = "missing"
        return row
    if cur["kind"] != "table":
        row["status"] = "list_form"
        return row
    sname = alias_of.get(row["set"], row["set"])
    if sname not in members or not members[sname]:
        row["status"] = "set_not_static"
        row["note"] = f"set `{sname}` has no static members in the sets index (data-defined or dynamic)"
        return row
    mem = members[sname]
    if any(" (" in m for m in mem):
        row["status"] = "set_not_static"
        row["note"] = f"set `{sname}` has an unexpanded range"
        return row
    hdr = _header_columns(path, len(cur["domain"]))
    if hdr is None:
        row["status"] = "missing"
        row["note"] = "file has no header line"
        return row
    placeholders, cols = hdr
    row["placeholders"] = placeholders
    if len(mem) != len(set(m.lower() for m in mem)):
        row["note"] = (f"sets index lists duplicate members for `{sname}` - upstream parse artifact "
                       "(sets.py), verify against the sets.gms line before reading this row")
    lc_cols = {c.lower() for c in cols}
    lc_mem = {m.lower() for m in mem}
    row["missing_members"] = [m for m in mem if m.lower() not in lc_cols]
    row["extra_columns"] = [c for c in cols if c.lower() not in lc_mem]
    row["n_columns"], row["n_members"] = len(cols), len(mem)
    if row["regenerated"]:
        row["status"] = "regenerated"
    elif row["missing_members"] or row["extra_columns"]:
        row["status"] = "defect" if row["status"] is None else row["status"]
    else:
        row["status"] = "clean" if row["status"] is None else row["status"]
    return row


def _ic_row(r: dict) -> str:
    g = f" guard `{r['guard']}`" if r["guard"] else ""
    gv = f" (= `{r['guard_value']}` from {r['guard_source']})" if r["guard_value"] is not None else ""
    return f"`{r['name']}({r['domain']})` <- `{r['file']}` [{r['where']}]{g}{gv}"


def render_input_columns(data: dict) -> str:
    s = data["stats"]
    rows = data["rows"]
    L = ["# Input columns (machine-generated, ENVIRONMENT-DEPENDENT: reads the downloaded input files; not gated)", "",
         "For each `table` declared in an ACTIVE realization whose data is `$include`d in the same statement, "
         "the file's header row is compared with the static members of the LAST domain set (GAMS labels are "
         "case-insensitive; the first n-1 header cells are row-key placeholders, whatever their text). `$if \"%key%\" == ...` guards are resolved with "
         "config/default.cfg first (manipulateConfig rewrites the `$setglobal` at run start), then the file's "
         "own `$setglobal`, then main.gms. `parameter` declarations read list-form files (no header) and get an "
         "existence check only. A file the R start layer regenerates can be a placeholder in a fresh checkout - "
         "its findings are listed separately and are NOT defects (regenerated_at_run_start says when each is "
         "rewritten).", "",
         "Stats: " + ", ".join(f"{k}={v}" for k, v in s.items()), ""]

    def section(title: str, status: str, fmt) -> None:
        sel = [r for r in rows if r["status"] == status]
        L.append(f"## {title} ({len(sel)})")
        L.append("")
        L.extend(fmt(r) for r in sel)
        if not sel:
            L.append("- none")
        L.append("")

    def fmt_cols(r: dict) -> str:
        parts = [f"- {_ic_row(r)}: set `{r['set']}` {r['n_members']} members vs {r['n_columns']} columns"]
        if r["missing_members"]:
            parts.append(f"members with NO column: {', '.join(r['missing_members'])}")
        if r["extra_columns"]:
            parts.append(f"columns with NO member: {', '.join(r['extra_columns'])}")
        if r["note"]:
            parts.append(r["note"])
        return "; ".join(parts)

    section("Defects - live include, file present, header disagrees with the set", "defect", fmt_cols)
    section("Regenerated at run start - can be a placeholder in a fresh checkout, NOT a defect", "regenerated", fmt_cols)
    section("Listed but missing on disk (hard `$include`: compilation would fail)", "missing",
            lambda r: f"- {_ic_row(r)}" + (f"; {r['note']}" if r["note"] else ""))
    section("Listed but missing on disk (`$if exist`-guarded: compiles, symbol stays empty)", "missing_exist_guarded",
            lambda r: f"- {_ic_row(r)}")
    section("Skipped - guard false at the current switch value", "skipped", lambda r: f"- {_ic_row(r)}")
    section("Guard not resolved", "guard_unresolved", lambda r: f"- {_ic_row(r)}; {r['note']}")
    section("Set has no static members - not checkable from the tree", "set_not_static",
            lambda r: f"- {_ic_row(r)}; {r['note']}")
    section("Checked clean", "clean",
            lambda r: f"- {_ic_row(r)}: {r['n_members']} members = {r['n_columns']} columns")
    section("List-form files (`parameter`, `key,...,value` rows): present, no header to check", "list_form",
            lambda r: f"- {_ic_row(r)}")
    return "\n".join(L)
