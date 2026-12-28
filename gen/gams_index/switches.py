"""gams_index.switches - the switch index.

For every `cfg$gms$<key>` in config/default.cfg: default value, the cfg comment block ABOVE the
key's assignment group and BELOW the key (both untruncated; a block below that is the heading of
the next key is left out), the trailing `# def =` note, the declaration FORM found in the active realization (module selector / $setglobal / scalar / none =
dead key), and every site in the GAMS code (common.GamsFile) with its role - declaration, read,
assignment, or named only in a text - tagged core / active / inactive and sorted active-first. Also: switches declared in active realizations that have NO cfg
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

from .common import (GamsFile, clip, gms_files, is_dollar_control, read_lines, rel, site_tag, strip_comments,
                     tree_macros)

KEY_RE = re.compile(r"^\s*cfg\$gms\$(\w+)\s*(<-|=)\s*(.*)$")
BARE_RE = re.compile(r"^\s*([sc]\d{2}_\w+)\s*(<-|=)\s*(.*)$")
SETTING_RE = re.compile(r"^\s*cfg\$(?!gms\b)(\w+)(?:\$\w+)*\s*(?:<-|=(?!=))")
SELECTOR_RE = re.compile(r"^\s*cfg\$gms\$(?![sc]\d*m?_)")      # a module's realization, not a switch of a module
BANNER_RE = re.compile(r"^#\s*\*{3}")
SETGLOBAL_RE = re.compile(r"^\$setglobal\s+(\w+)\s*(.*?)\s*$", re.I)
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


def parse_default_cfg(cfg_path: Path) -> tuple[list[dict], list[dict], list[dict]]:
    """Return (keys, bare_assignments, settings). keys: [{key, op, value, note, line, comment_before,
    comment_after}] in file order; bare_assignments: prefix-less `sNN_/cNN_` assignments; settings:
    the other `cfg$name` lines, which the R scripts read."""
    lines = read_lines(cfg_path)
    keys: list[dict] = []
    bare: list[dict] = []
    settings: list[dict] = []
    is_key = [bool(KEY_RE.match(l)) and not l.lstrip().startswith("#") for l in lines]
    for i, line in enumerate(lines):
        if line.lstrip().startswith("#"):
            continue
        m = KEY_RE.match(line)
        if m:
            value, note = split_value(m.group(3))
            # comment ABOVE the contiguous group of assignments this key belongs to
            j = i - 1
            while j >= 0 and is_key[j] and not (SELECTOR_RE.match(lines[j]) and not SELECTOR_RE.match(line)):
                j -= 1
            gap = j > 0 and not lines[j].strip()           # one empty line between the comment and the group
            before = _comment_block(lines, j - gap, -1) if j >= 0 and not is_key[j] else []
            if gap and is_key[j - 1 - len(before)]:        # a comment right below another key speaks of that key
                before = []
            after = _comment_block(lines, i + 1, +1)
            keys.append({"key": m.group(1), "op": m.group(2), "value": value, "note": note,
                         "line": i + 1, "comment_before": before, "comment_after": after})
            continue
        s = SETTING_RE.match(line)
        if s:
            settings.append({"name": s.group(1), "line": i + 1})
        b = BARE_RE.match(line)
        if b:
            value, note = split_value(b.group(3))
            bare.append({"name": b.group(1), "value": value, "line": i + 1, "note": note, "comment_after": [],
                         "comment_before": _comment_block(lines, i - 1, -1)})
    # a block between two keys that is the heading of the second one says nothing about the first (C02)
    for a, b in zip(keys, keys[1:]):
        if a["comment_after"] and a["comment_after"] == b["comment_before"]:
            a["comment_after"] = []
    # keys on successive lines share the comment below the last of them
    for a, b in reversed(list(zip(keys, keys[1:]))):
        if b["line"] == a["line"] + 1 and not SELECTOR_RE.match(lines[a["line"] - 1]):
            a["comment_after"] = b["comment_after"]
    return keys, bare, settings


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


SITE_ROLE = {"declared": "declaration", "assigned": "assignment", "text": "text", "alias": "text", "include": "text"}


def reader_sites(key: str, form: str, sources: dict[str, tuple[list[str], GamsFile, str]],
                 dead_files: set[str] | None = None) -> list[dict]:
    """Every place in the code that names the switch, comments left out, one row for a line. A module selector is read
    only as `%key%`; a $setglobal so too, or as a bare name where the code uses it as one; a scalar as a bare name. The
    role is that of the name in its statement: only `read` counts as a read. `form` "none" is an unresolved key: either
    form counts (the c80_nlp_solver class). A read inside a phase file that is never compiled at default is tagged
    `active-dead-phase` (the s14_yld_past_switch/nl_fix lesson)."""
    dead_files = dead_files or set()
    sites: list[dict] = []
    rank = {"declaration": 0, "assignment": 1, "read": 2, "text": 3}
    for fr, (raw, gf, tag) in sources.items():
        found: dict[int, str] = {}
        for m in gf.mentions.get(key.lower(), []):
            role = SITE_ROLE.get(m.role, "read")
            if form in ("module", "setglobal") and not m.percent and (form == "module" or role == "text"):
                if role != "declaration":
                    continue
            if m.line not in found or rank[role] < rank[found[m.line]]:
                found[m.line] = role
        for n, role in found.items():
            sites.append({"where": f"{fr}:{n}", "role": role, "text": " ".join(raw[n - 1].split()),
                          "tag": "active-dead-phase" if tag == "active" and fr in dead_files else tag})
    order = {"core": 0, "module": 1, "active": 2, "active-dead-phase": 3, "inactive": 4}
    sites.sort(key=lambda d: (rank[d["role"]], order[d["tag"]], d["where"]))
    return sites


def no_cfg_key_switches(decls: dict[str, list[dict]], cfg_keys: set[str]) -> tuple[list[dict], list[dict]]:
    """$setglobal / scalar declarations in an input.gms or main.gms with no cfg$gms key: (those of the active realizations
    and main.gms, those that only a realization that is not active declares)."""
    out: list[dict] = []
    inactive: list[dict] = []
    for name in sorted(decls):
        if name in cfg_keys:
            continue
        got = [d for d in decls[name] if d["form"] in ("setglobal", "scalar")
               and (d["where"].split(":")[0].endswith("/input.gms") or d["where"].split(":")[0] == "main.gms")]
        on = [d for d in got if d["tag"] in ("active", "core")]
        for rows, into in ((on, out), ([] if on else got, inactive)):
            if rows:
                into.append({"name": name, **{k: rows[0][k] for k in ("form", "value", "where")}})
    return out, inactive


def build(root: Path, active: dict[str, dict], ctx: dict | None = None) -> dict:
    """ctx["dead_files"]: phase files never compiled at default (from the realization index)."""
    dead_files = set((ctx or {}).get("dead_files", ()))
    cfg_path = root / "config" / "default.cfg"
    keys, bare, settings = parse_default_cfg(cfg_path)
    corpus = []
    for f in gms_files(root):
        raw = read_lines(f)
        corpus.append((f, raw, strip_comments(raw)))
    decls = scan_declarations(root, active, corpus)
    macros = tree_macros({rel(f, root): raw for f, raw, _ in corpus})
    sources = {rel(f, root): (raw, GamsFile(raw, macros), site_tag(f, root, active)) for f, raw, _ in corpus}
    entries: list[dict] = []
    for k in keys:
        form = declaration_form(k["key"], active, decls)
        sites = reader_sites(k["key"], form["form"], sources, dead_files)
        reads = [s for s in sites if s["role"] == "read"]
        entries.append({**k, "declaration": form, "sites": sites,
                        "n_reads_active": sum(1 for s in reads if s["tag"] in ("active", "core", "module")),
                        "n_reads_dead_phase": sum(1 for s in reads if s["tag"] == "active-dead-phase"),
                        "n_reads_inactive": sum(1 for s in reads if s["tag"] == "inactive")})
    dead = [e["key"] for e in entries if e["declaration"]["form"] == "none"
            and not any(s["role"] == "read" for s in e["sites"])]
    undeclared_reads = [e["key"] for e in entries if e["declaration"]["form"] == "none"
                        and any(s["role"] == "read" for s in e["sites"])]
    nokey, nokey_inactive = no_cfg_key_switches(decls, {e["key"] for e in entries})
    forms = {}
    for e in entries:
        forms[e["declaration"]["form"]] = forms.get(e["declaration"]["form"], 0) + 1
    return {"entries": entries, "dead_keys": dead, "undeclared_reads": undeclared_reads,
            "no_cfg_key_switches": nokey, "no_cfg_key_switches_inactive": nokey_inactive,
            "bare_assignments": bare, "settings": settings,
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
                     f"{d.get('desc', '')} (code members: `{clip(' '.join((d['value'] or '').split()), 160)}`)")
        elif d["form"] in ("parameter", "assignment"):
            L.append(f"- form: {d['form']} at {where}{tagtxt} (code value `{clip(' '.join((d['value'] or '').split()), 120)}`)")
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
            L.append(f"  - [{x['tag']}] `{x['where']}` `{clip(x['text'], 160)}`")
        for role, word in (("assignment", "assigned in the code"), ("text", "only named, in a text or a label")):
            rows = [x for x in e["sites"] if x["role"] == role]
            if rows:
                L.append(f"- {word}: " + "; ".join(f"`{x['where']}` [{x['tag']}]" for x in rows))
        L.append("")
    L.append("## Switches declared in the active realizations with NO cfg$gms key")
    L.append("(settable via `cfg$gms$<name>` in a run config, with a gms::check_config 'Settings are "
             "unknown' warning; absent from default.cfg)")
    L.append("")
    for x in data["no_cfg_key_switches"]:
        L.append(f"- `{x['name']}` ({x['form']}, code default `{x['value']}`) at {x['where']}")
    L.append("")
    L.append("## Switches with NO cfg$gms key that only a realization that is not active declares")
    L.append("")
    for x in data["no_cfg_key_switches_inactive"]:
        L.append(f"- `{x['name']}` ({x['form']}, code default `{x['value']}`) at {x['where']}")
    L.append("")
    L.append("## Assignments in default.cfg WITHOUT the cfg$gms$ prefix (never reach GAMS)")
    L.append("")
    for x in data["bare_assignments"]:
        L.append(f"- config/default.cfg:{x['line']} `{x['name']} <- {x['value']}`")
    L.append("")
    L.append("## Other settings of config/default.cfg (`cfg$name`: read by the R scripts, not by GAMS)")
    L.append("")
    L.append(", ".join(f"`{x['name']}` (line {x['line']})" for x in data["settings"]))
    L.append("")
    return "\n".join(L)
