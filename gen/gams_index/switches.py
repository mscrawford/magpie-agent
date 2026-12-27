"""gams_index.switches - the switch index.

For every `cfg$gms$<key>` in config/default.cfg: default value, the cfg comment block ABOVE the
key's assignment group and BELOW the key (both untruncated), the trailing `# def =` note, the
declaration FORM found in the active realization (module selector / $setglobal / scalar / none =
dead key), and every reader site in the GAMS tree with comments stripped, tagged core / active /
inactive and sorted active-first. Also: switches declared in active realizations that have NO cfg
key (settable only with a check_config warning), and assignments in default.cfg that lack the
`cfg$gms$` prefix (they create an R variable and never reach GAMS - the finding-4 class).

Audit findings closed here: L1-5 (grouped keys lost their comment; 300-char truncation),
L5-5 (key-then-options comment attached to the next key), L2-4 (no-cfg-key switches,
prefix-less line, truncated option lists, no active/inactive tag), L1-10/L5-11 (module keys
matched as English words), L3-2 (whitespace-`*` continuation reads dropped), L5-7 (`=` keys).
"""
from __future__ import annotations

import re
from pathlib import Path

from .common import (gms_files, is_dollar_control, read_lines, rel, site_tag, strip_comments)

KEY_RE = re.compile(r"^\s*cfg\$gms\$(\w+)\s*(<-|=)\s*(.*)$")
BARE_RE = re.compile(r"^\s*([sc]\d{2}_\w+)\s*(<-|=)\s*(.*)$")
BANNER_RE = re.compile(r"^#\s*\*{3}")
SETGLOBAL_RE = re.compile(r"^\$setglobal\s+(\w+)\s*(.*?)\s*$", re.I)
SCALAR_DECL_RE = re.compile(r"^\s*([sc]\d{2}_\w+)\b(.*)$")
SLASH_VAL_RE = re.compile(r"/\s*([^/]*?)\s*/\s*$")
NUM_PREFIX_RE = re.compile(r"^[sc](\d\d)_")


def split_value(rest: str) -> tuple[str, str]:
    """(value, trailing comment) - split at the first `#` outside quotes."""
    q: str | None = None
    for i, ch in enumerate(rest):
        if ch in "\"'":
            q = None if q == ch else (q or ch)
        elif ch == "#" and q is None:
            return rest[:i].strip(), rest[i + 1:].strip()
    return rest.strip(), ""


def _comment_block(lines: list[str], j: int, step: int) -> list[str]:
    out: list[str] = []
    while 0 <= j < len(lines):
        s = lines[j].strip()
        if not s.startswith("#") or BANNER_RE.match(s):
            break
        out.append(s.lstrip("#").strip())
        j += step
    return out[::-1] if step < 0 else out


def parse_default_cfg(cfg_path: Path) -> tuple[list[dict], list[dict]]:
    """Return (keys, bare_assignments). keys: [{key, op, value, note, line, comment_before,
    comment_after}] in file order; bare_assignments: prefix-less `sNN_/cNN_` assignments."""
    lines = read_lines(cfg_path)
    keys: list[dict] = []
    bare: list[dict] = []
    is_key = [bool(KEY_RE.match(l)) and not l.lstrip().startswith("#") for l in lines]
    for i, line in enumerate(lines):
        if line.lstrip().startswith("#"):
            continue
        m = KEY_RE.match(line)
        if m:
            value, note = split_value(m.group(3))
            # comment ABOVE the contiguous group of assignments this key belongs to
            j = i - 1
            while j >= 0 and is_key[j]:
                j -= 1
            before = _comment_block(lines, j, -1)
            after = _comment_block(lines, i + 1, +1)
            keys.append({"key": m.group(1), "op": m.group(2), "value": value, "note": note,
                         "line": i + 1, "comment_before": before, "comment_after": after})
            continue
        b = BARE_RE.match(line)
        if b:
            value, note = split_value(b.group(3))
            bare.append({"name": b.group(1), "value": value, "line": i + 1})
    return keys, bare


GAMS_KW = {"scalar", "scalars", "parameter", "parameters", "set", "sets", "table", "tables",
           "variable", "variables", "positive", "negative", "binary", "integer", "free", "equation",
           "equations", "alias", "option", "options", "model", "solve", "display", "if", "elseif",
           "else", "loop", "while", "for", "repeat", "until", "abort", "execute_load",
           "execute_unload", "execute", "put", "putclose", "file", "sos1", "sos2", "singleton"}
BLOCK_KW = {"scalar": "scalar", "scalars": "scalar", "parameter": "parameter",
            "parameters": "parameter", "set": "set", "sets": "set", "table": "table", "tables": "table"}
DECL_RE = re.compile(r"^\s*(?:(scalars?|parameters?|sets?|tables?)\s+)?([A-Za-z_]\w*)\s*(\([^)]*\))?(.*)$")
ASSIGN_RE = re.compile(r"^\s*([A-Za-z_]\w*)\s*=\s*([^;=<>]+);")
TAG_ORDER = {"active": 0, "core": 1, "module": 2, "inactive": 3}


def _slash_block(lines: list[str], n: int, maxlines: int = 600) -> tuple[str | None, int]:
    """(text between the first two `/` starting at line n, index of the closing line)."""
    text = ""
    for k in range(n, min(n + maxlines, len(lines))):
        text += lines[k] + "\n"
        if text.count("/") >= 2:
            return text.split("/", 2)[1].strip(), k
        if k > n and ";" in lines[k]:
            break
    return None, n


def scan_declarations(root: Path, active: dict[str, dict],
                      corpus: list[tuple[Path, list[str], list[str]]]) -> dict[str, list[dict]]:
    """name -> declarations anywhere in the tree: {form, value, where, tag}.

    Forms are the three lucode2::manipulateConfig can bind, plus what the tree declares:
    `$setglobal NAME v`; a scalar / set / parameter block entry `NAME(dom) desc / v /`; and a
    bare assignment `NAME = v;`. Every realization is scanned (a key may be declared only in an
    inactive one - the c30_rotation_* / c37_labor_* class); the tag says where."""
    decls: dict[str, list[dict]] = {}
    for f, raw, clean in corpus:
        tag = site_tag(f, root, active)
        fr = rel(f, root)
        block: str | None = None
        skip_until = -1
        for n, line in enumerate(clean):
            s = line.strip()
            if not s or n <= skip_until:
                continue
            sm = SETGLOBAL_RE.match(s)
            if sm:
                decls.setdefault(sm.group(1), []).append(
                    {"form": "setglobal", "value": sm.group(2), "where": f"{fr}:{n + 1}", "tag": tag})
                continue
            if is_dollar_control(s):
                continue
            m = DECL_RE.match(line)
            if m:
                kw, name, dom, rest = m.group(1), m.group(2), m.group(3), m.group(4)
                if kw:
                    block = BLOCK_KW[kw.lower()]
                if name.lower() in GAMS_KW:
                    if name.lower() in BLOCK_KW:
                        block = BLOCK_KW[name.lower()]
                    elif block is None:
                        pass
                elif block in ("scalar", "set", "parameter", "table"):
                    val, end = _slash_block(clean, n)
                    if val is not None:
                        skip_until = end
                    form = block if block != "table" else "parameter"
                    if form == "parameter" and dom is None and val is not None:
                        form = "scalar"  # a domain-less parameter with a `/ v /` default is a scalar
                    if val is not None or form != "parameter":
                        decls.setdefault(name, []).append(
                            {"form": form, "value": val, "where": f"{fr}:{n + 1}", "tag": tag,
                             "domain": (dom or "").strip("()"), "desc": rest.split("/")[0].strip()})
                else:
                    am = ASSIGN_RE.match(line)
                    if am and "(" not in am.group(1):
                        decls.setdefault(am.group(1), []).append(
                            {"form": "assignment", "value": am.group(2).strip(),
                             "where": f"{fr}:{n + 1}", "tag": tag})
            if ";" in s:
                block = None
    return decls


def declaration_form(key: str, active: dict[str, dict], decls: dict[str, list[dict]]) -> dict:
    for mod, info in active.items():
        if info["key"] == key:
            return {"form": "module", "value": info["active"], "where": f"modules/{mod}/module.gms",
                    "tag": "module", "all": []}
    cands = sorted(decls.get(key, []), key=lambda d: (TAG_ORDER.get(d["tag"], 9), d["where"]))
    if not cands:
        return {"form": "none", "all": []}
    best = dict(cands[0])
    best["all"] = cands
    return best


def reader_sites(root: Path, key: str, form: str, active: dict[str, dict],
                 corpus: list[tuple[Path, list[str], list[str]]],
                 dead_files: set[str] | None = None) -> list[dict]:
    """Every site in comment-stripped source. Module-selector and $setglobal keys are read only
    as `%key%`; scalars as a bare token. A read inside a phase file that is never compiled at
    default is tagged `active-dead-phase` (the s14_yld_past_switch/nl_fix lesson)."""
    dead_files = dead_files or set()
    if form in ("module", "setglobal"):
        pat = re.compile(r"%" + re.escape(key) + r"%")
    elif form == "none":  # unresolved: either read form counts (the c80_nlp_solver class)
        pat = re.compile(r"%" + re.escape(key) + r"%|(?<![\w%])" + re.escape(key) + r"(?![\w%])")
    else:
        pat = re.compile(r"(?<![\w%])" + re.escape(key) + r"(?![\w%])")
    sites: list[dict] = []
    for f, raw, clean in corpus:
        fr = rel(f, root)
        for n, (r, c) in enumerate(zip(raw, clean), 1):
            if not pat.search(c):
                continue
            s = r.strip()
            sm = SETGLOBAL_RE.match(s)
            sc = SCALAR_DECL_RE.match(r)
            decl = bool(sm and sm.group(1) == key) or \
                (form == "scalar" and bool(sc) and sc.group(1) == key and SLASH_VAL_RE.search(c) is not None)
            tag = site_tag(f, root, active)
            if tag == "active" and fr in dead_files:
                tag = "active-dead-phase"
            sites.append({"where": f"{fr}:{n}", "tag": tag,
                          "role": "declaration" if decl else "read", "text": s[:140]})
    order = {"core": 0, "module": 1, "active": 2, "active-dead-phase": 3, "inactive": 4}
    sites.sort(key=lambda d: (d["role"] != "declaration", order[d["tag"]], d["where"]))
    return sites


def no_cfg_key_switches(decls: dict[str, list[dict]], cfg_keys: set[str]) -> list[dict]:
    """$setglobal / scalar declarations in ACTIVE input.gms or main.gms with no cfg$gms key."""
    out: list[dict] = []
    for name in sorted(decls):
        if name in cfg_keys:
            continue
        for d in decls[name]:
            f = d["where"].split(":")[0]
            if d["form"] in ("setglobal", "scalar") and d["tag"] in ("active", "core") \
                    and (f.endswith("/input.gms") or f == "main.gms"):
                out.append({"name": name, "form": d["form"], "value": d["value"], "where": d["where"]})
                break
    return out


def build(root: Path, active: dict[str, dict], ctx: dict | None = None) -> dict:
    """ctx["dead_files"]: phase files never compiled at default (from the realization index)."""
    dead_files = set((ctx or {}).get("dead_files", ()))
    cfg_path = root / "config" / "default.cfg"
    keys, bare = parse_default_cfg(cfg_path)
    corpus = []
    for f in gms_files(root):
        raw = read_lines(f)
        corpus.append((f, raw, strip_comments(raw)))
    decls = scan_declarations(root, active, corpus)
    entries: list[dict] = []
    for k in keys:
        form = declaration_form(k["key"], active, decls)
        sites = reader_sites(root, k["key"], form["form"], active, corpus, dead_files)
        reads = [s for s in sites if s["role"] == "read"]
        entries.append({**k, "declaration": form, "sites": sites,
                        "n_reads_active": sum(1 for s in reads if s["tag"] in ("active", "core", "module")),
                        "n_reads_dead_phase": sum(1 for s in reads if s["tag"] == "active-dead-phase"),
                        "n_reads_inactive": sum(1 for s in reads if s["tag"] == "inactive")})
    dead = [e["key"] for e in entries if e["declaration"]["form"] == "none"
            and not any(s["role"] == "read" for s in e["sites"])]
    undeclared_reads = [e["key"] for e in entries if e["declaration"]["form"] == "none"
                        and any(s["role"] == "read" for s in e["sites"])]
    nokey = no_cfg_key_switches(decls, {e["key"] for e in entries})
    forms = {}
    for e in entries:
        forms[e["declaration"]["form"]] = forms.get(e["declaration"]["form"], 0) + 1
    return {"entries": entries, "dead_keys": dead, "undeclared_reads": undeclared_reads,
            "no_cfg_key_switches": nokey, "bare_assignments": bare,
            "stats": {"keys": len(entries), "by_form": forms, "dead": len(dead),
                      "undeclared_reads": len(undeclared_reads), "no_cfg_key": len(nokey),
                      "bare": len(bare)}}


def render(data: dict) -> str:
    L: list[str] = ["# Switch index (machine-generated: config/default.cfg keys -> default, comments, "
                    "declaration form, reader sites)", "",
                    "Reader sites are found in comment-stripped GAMS source (column-0 `*` and "
                    "`$ontext` blocks removed; whitespace-`*` is multiplication). `[active]` = the "
                    "realization selected by default.cfg; `[inactive]` = another realization of the "
                    "same module; `[core]` = core/ or main.gms. A key whose declaration form is NONE "
                    "and that has no reader is DEAD: setting it changes nothing and nothing warns "
                    "(lucode2::manipulateConfig substitutes by regex; gms::check_config compares a "
                    "run cfg against default.cfg itself).", ""]
    s = data["stats"]
    L.append(f"Stats: {s['keys']} cfg$gms keys; by form {s['by_form']}; DEAD keys: {s['dead']} "
             f"-> {data['dead_keys']}; read but never declared: {s['undeclared_reads']} -> "
             f"{data['undeclared_reads']}; switches without a cfg key: {s['no_cfg_key']}; "
             f"prefix-less assignments in default.cfg: {s['bare']}.")
    L.append("")
    for e in data["entries"]:
        d = e["declaration"]
        L.append(f"### `{e['key']}`  (config/default.cfg:{e['line']}, default = `{e['value']}`)")
        where = d.get("where", "")
        tag = d.get("tag", "")
        tagtxt = "" if tag in ("active", "core", "module") else f" [declared in an INACTIVE realization]"
        if d["form"] == "module":
            L.append(f"- form: module selector; active realization `{d['value']}` ({where})")
        elif d["form"] == "setglobal":
            L.append(f"- form: `$setglobal` (code default `{d['value']}`) at {where}{tagtxt}")
        elif d["form"] == "scalar":
            L.append(f"- form: scalar (code default `/ {d['value']} /`) at {where}{tagtxt}: {d.get('desc', '')}")
        elif d["form"] == "set":
            L.append(f"- form: set `{e['key']}({d.get('domain', '')})` at {where}{tagtxt}: "
                     f"{d.get('desc', '')} (code members: `{(d['value'] or '')[:160]}`)")
        elif d["form"] in ("parameter", "assignment"):
            L.append(f"- form: {d['form']} at {where}{tagtxt} (code value `{(d['value'] or '')[:120]}`)")
        else:
            if e["key"] in data["dead_keys"]:
                L.append("- form: NONE - declared nowhere in the tree and never read: DEAD KEY")
            elif e["key"] in data["undeclared_reads"]:
                L.append("- form: NONE - read as `%key%`/token but declared by no `$setglobal` or block "
                         "anywhere: manipulateConfig has nothing to substitute (UNDECLARED READ)")
            else:
                L.append("- form: NONE")
        if len(d.get("all", [])) > 1:
            others = [x for x in d["all"] if x["where"] != where]
            L.append("- also declared: " + "; ".join(f"{x['form']} at {x['where']} [{x['tag']}]" for x in others))
        if e["note"]:
            L.append(f"- trailing note: {e['note']}")
        if e["comment_before"]:
            L.append("- cfg comment above: " + " ".join(e["comment_before"]))
        if e["comment_after"]:
            L.append("- cfg comment below: " + " ".join(e["comment_after"]))
        reads = [x for x in e["sites"] if x["role"] == "read"]
        L.append(f"- reads: {e['n_reads_active']} active/core, {e['n_reads_dead_phase']} in dead phase files, "
                 f"{e['n_reads_inactive']} inactive")
        for x in reads:
            L.append(f"  - [{x['tag']}] `{x['where']}` `{x['text']}`")
        L.append("")
    L.append("## Switches declared in the active realizations with NO cfg$gms key")
    L.append("(settable via `cfg$gms$<name>` in a run config, with a gms::check_config 'Settings are "
             "unknown' warning; absent from default.cfg)")
    L.append("")
    for x in data["no_cfg_key_switches"]:
        L.append(f"- `{x['name']}` ({x['form']}, code default `{x['value']}`) at {x['where']}")
    L.append("")
    L.append("## Assignments in default.cfg WITHOUT the cfg$gms$ prefix (never reach GAMS)")
    L.append("")
    for x in data["bare_assignments"]:
        L.append(f"- config/default.cfg:{x['line']} `{x['name']} <- {x['value']}`")
    L.append("")
    return "\n".join(L)
