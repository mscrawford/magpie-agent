"""gams_index.anomalies - the DETERMINISTIC anomaly report (facts the tree exposes; whether each
is a bug is a question for a person).

Every check here needs only the GAMS tree + config (no GAMS, no input data), so it can run in the
regeneration gate. Environment-dependent checks (compile-only per realization; set members vs
input-file columns) live in `ondemand.py` and are run explicitly with a recorded baseline.

Checks (plan §2.6 as revised by the six-lens audit, L3-1/L3-4/L3-8/L3-12/L5-8):
  A1 dead cfg$gms keys (Check 38's class)            A2 keys read as %key% but never declared
  A3 default.cfg assignments without the cfg$gms$ prefix (finding-4 class)
  A4 $setglobal switches never expanded anywhere      A5 declared static sets referenced nowhere
  A6 switch values branched on in code but not named in any comment/descriptor (s35_forest_damage 3)
  A7 $setglobal used as a quoted index literal whose documented options are not set members
     (finding-7 error-170 class)                      A8 cfg value vs code default (drift gate)
  A9 ghost / unwired realization directories          A10 phase files never compiled at default

Class 1 (2026-10-25; definitions frozen 2026-10-13). A value that cannot be resolved (an R
variable, a loop over a vector that is not literal, a computed string) goes into the class's
`unresolved` list, never a guess.
  A11 nonexistent_realization_set: an R script under scripts/ (runscript layer, `cfg$gms$<key>`)
      or a scenario-table column (`gms$<key>`) sets a MODULE key to a value that is neither the
      key's active realization nor one of its alternatives in the realization index. R quotes are
      stripped; a conditional value (`one of {...}`) is checked candidate by candidate, and so is
      a loop variable over a literal vector `c("a","b",...)` (every element is run; tagged `loop`).
      An unresolved script value carries the loop vector it varies over, when the layer saw one.
  A12 stale_realization_name: a token `<stem>_<mon><YY>` (stem: letters, digits, `_`; mon: jan..dec;
      YY: two digits) inside a `#` comment of config/default.cfg that names no directory holding
      a realization.gms under any module. Reported with the cfg key the comment belongs to: the
      `cfg$...` key on the same line, else the one right below the comment run, else the one
      right above (any `cfg$` key, not only `cfg$gms$`: a comment can belong to `cfg$recalibrate`).
      Known escape: a realization name without a month suffix (`biocorrect`) is outside the rule.
  A13 preset_input_revision: a scenario-table column that sets `input[...]` (also `input$x`,
      `input[["x"]]`, `cfg$input...`) to an archive whose revision (`rev<N>[.<N>...]`) differs from
      the revision of the same slot in default.cfg `cfg$input`. One item per column, with every
      differing slot; a slot without a revision on either side is unresolved.
  A14 set_partition_gap: every pair of active/core static sets with the same declared one-dimensional
      parent (sets index `domain`) whose names differ by ONE inserted negation token (n, no, non,
      not) - `kpr`/`knpr`, `k_trade`/`k_notrade`. Every pair examined is listed once, with the parent
      members in neither and in both (OK = an exact partition). Names, tokens, domains and member
      labels are compared as GAMS does, case-insensitively (labels are shown as declared: the
      parent's spelling for in-neither/in-both, the subset's for outside), and a domain is
      resolved through `alias(...)` first (`kpr(kall)` / `knpr(kall2)` with kall2 an alias of kall
      is a pair). Known out-of-rule
      pairs, not caught by design: `kfo`/`knf`, `crop_ann30`/`crop_per30`.
  A15 exact_year_test: `m_year(<time index>) = <rhs>` (also `eq`) in any .gms under modules/ (every
      realization, tagged), core/ and main.gms; column-0 comments and `$ontext` blocks excluded;
      `<>`, `>=`, `<=`, `=e=`/`=g=`/`=l=` are not in the class, nor is a longer name ending in
      `m_year(` (`pm_year(t) = 2020`). One item per line. Each test has a kind: `value` (the
      right-hand side is a number, a scalar, a quoted `m_year("y2020")`, or arithmetic on them) -
      such a test never fires when that year is not in the run's time set; `set-mapping` (the
      right-hand side contains `m_year` of an unquoted time index, lagged or not (`m_year(t-1)`), or is a bare set index, e.g.
      `m_year(t_all) = m_year(t)`) - it matches one year of one time set to another and is outside
      that claim (audit LOW-2; a quoted argument is one fixed year, fix-audit LOW-4). The item's
      kind is `set-mapping` when all its tests are; such items stay listed.
  A16 abort_sites: every run-time `abort` statement (`abort`, `abort$...`, `abort.noerror`) in
      core/*.gms, main.gms and every realization directory (active, and alternatives tagged as
      such - the bounds index's scope), with its own `$` condition, its message (the first quoted
      string), the symbols it displays, and the run-time blocks around it from the bounds index's
      block parser (`bounds.walk_blocks`). Compile-time `$abort` is not in the class.
"""
from __future__ import annotations

import re
from pathlib import Path

from .bounds import walk_blocks
from .common import gms_files, module_dirs, read_lines, rel, site_tag, strip_comments

SETGLOBAL_RE = re.compile(r"^\$setglobal\s+(\w+)\s*(.*?)\s*$", re.I)
IFTHEN_RE = re.compile(r"^\$ifthen", re.I)
ELSEIF_RE = re.compile(r"^\$else", re.I)
ENDIF_RE = re.compile(r"^\$endif", re.I)
IFLINE_RE = re.compile(r"^\$if[a-z]*\b(?!then)", re.I)


def guard_stack(clean: list[str]) -> list[list[str]]:
    """For each line, the enclosing `$ifthen` / `$elseif` conditions (compile-time guards), plus a
    same-line `$if ... <statement>` condition. A `%key%` literal used only under a guard that
    tests that key is never compiled with a non-matching value."""
    out: list[list[str]] = []
    stack: list[str] = []
    for line in clean:
        s = line.strip()
        cur = list(stack)
        if IFTHEN_RE.match(s):
            stack.append(s)
            cur = list(stack)
        elif ELSEIF_RE.match(s) and stack:
            stack[-1] = stack[-1] + " | " + s
            cur = list(stack)
        elif ENDIF_RE.match(s):
            if stack:
                stack.pop()
        elif IFLINE_RE.match(s):
            cur = cur + [s]
        out.append(cur)
    return out
NUM_RE = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w.])")
SAFE_EXPR_RE = re.compile(r"^[\d\s.+\-*/()]+$")


def _corpus(root: Path):
    out = []
    for f in gms_files(root):
        raw = read_lines(f)
        out.append((rel(f, root), raw, strip_comments(raw)))
    return out


def _count_token(corpus, token: str, exclude: set[str]) -> list[str]:
    pat = re.compile(r"(?<![\w%])" + re.escape(token) + r"(?![\w%])")
    hits = []
    for fr, _, clean in corpus:
        for n, line in enumerate(clean, 1):
            if pat.search(line) and f"{fr}:{n}" not in exclude:
                hits.append(f"{fr}:{n}")
    return hits


def _near_miss(key: str, names: list[str]) -> list[str]:
    prefix = key.split("_", 1)[0]
    words = set(key.split("_")[1:])
    scored = []
    for t in names:
        if t == key or not t.startswith(prefix + "_"):
            continue
        overlap = len(words & set(t.split("_")[1:]))
        if overlap >= 2:
            scored.append((-overlap, t))
    return [t for _, t in sorted(scored)[:3]]


def _eval_cfg(value: str, cfg_values: dict[str, str]) -> float | None:
    v = value.strip().strip('"')
    v = re.sub(r"cfg\$gms\$(\w+)", lambda m: cfg_values.get(m.group(1), "nan"), v)
    if not SAFE_EXPR_RE.match(v) or "nan" in v:
        return None
    try:
        return float(eval(v, {"__builtins__": {}}, {}))  # noqa: S307 - digits/operators only
    except Exception:
        return None


MONTHS = "jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec"
REAL_TOKEN_RE = re.compile(r"(?<![\w.-])([A-Za-z0-9][A-Za-z0-9_]*?_(?:" + MONTHS + r")\d{2})(?!\w)")
CFG_KEY_RE = re.compile(r'^\s*(cfg\$(?:gms\$)?\w+)\s*(?:<-|=)')
REV_RE = re.compile(r"(?<![A-Za-z])rev\d+(?:\.\d+)*")
INPUT_KEY_RE = re.compile(r"""^(?:cfg\$)?input(?:\[\[?\s*['"](\w+)['"]\s*\]\]?|\$(\w+))$""")
NEG_TOKENS = ("n", "no", "non", "not")
YEAR_TEST_RE = re.compile(r"(?<!\w)m_year\(\s*([^()]+?)\s*\)\s*(?:=(?![=])(?![A-Za-z]=)|\beq\b)\s*", re.I)
M_YEAR_CALL_RE = re.compile(r"(?<!\w)m_year\s*\((?!\s*[\"'])[^()]+\)", re.I)   # of a time set (t, t-1), not a quoted year
ABORT_RE = re.compile(r"^abort(\.noerror)?\b", re.I)
PLAIN_VALUE_RE = re.compile(r"^[A-Za-z0-9_.+-]+$")


def _r_comment_start(line: str) -> int:
    """Index of the `#` that opens an R comment (outside quotes), or -1."""
    q: str | None = None
    for i, ch in enumerate(line):
        if ch in "\"'":
            q = None if q == ch else (q or ch)
        elif ch == "#" and q is None:
            return i
    return -1


def _strip_r_quotes(v: str) -> str:
    return str(v).strip().strip("\"'")


def _loop_literals(varies_over: str | None) -> list[str] | None:
    """The elements of a loop vector the runscript layer recorded, when every one is a quoted
    literal (`"a","b"` - the inside of `c(...)`); None for a variable or computed vector."""
    if not varies_over:
        return None
    parts = [p.strip() for p in str(varies_over).split(",")]
    if not parts or not all(re.fullmatch(r'"[^"]*"|\'[^\']*\'', p) for p in parts):
        return None
    vals = [_strip_r_quotes(p) for p in parts]
    return vals if all(PLAIN_VALUE_RE.match(v) for v in vals) else None


def _candidates(value: str, varies_over: str | None = None) -> tuple[list[str], str] | None:
    """Literal values an R assignment can take, with how: ([v], "") for a literal, (candidates,
    "conditional") for a conditional `one of {...}`, (elements, "loop") for a loop variable over a
    literal vector, or None when the value is not a literal (a variable, a computed string)."""
    v = str(value).strip()
    if v.startswith("unresolved:"):
        lits = _loop_literals(varies_over)
        return (lits, "loop") if lits else None
    if v.startswith("one of {"):
        inner = v[len("one of {"):v.rfind("}")]
        cands = [_strip_r_quotes(c) for c in inner.split(",")]
        return (cands, "conditional") if all(PLAIN_VALUE_RE.match(c) for c in cands) else None
    v = _strip_r_quotes(v)
    return ([v], "") if PLAIN_VALUE_RE.match(v) else None


def _rhs_until(text: str) -> str:
    """The operand after an `=` test: up to a closing parenthesis it did not open, a top-level
    comma, AND/OR, `;`, or the end of the line."""
    depth = 0
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "(":
            depth += 1
        elif ch == ")":
            if depth == 0:
                break
            depth -= 1
        elif depth == 0 and (ch in ",;" or re.match(r"\s+(?:and|or)\b", text[i:], re.I)):
            break
        i += 1
    return text[:i].strip()


def _abort_parts(text: str) -> tuple[str, str, str]:
    """(own `$` condition, message, displayed symbols) of a statement that starts with `abort`."""
    rest = ABORT_RE.sub("", text, count=1).lstrip()
    cond = ""
    if rest.startswith("$"):
        k = 1
        while k < len(rest) and rest[k] == " ":
            k += 1
        if k < len(rest) and rest[k] == "(":
            depth = 0
            for j in range(k, len(rest)):
                depth += rest[j] == "("
                depth -= rest[j] == ")"
                if depth == 0:
                    break
            cond, rest = rest[:j + 1], rest[j + 1:].lstrip()
        else:
            m = re.match(r"\$\s*[\w.]+(?:\([^()]*\))?", rest)
            cond, rest = m.group(0), rest[m.end():].lstrip()
    msg = ""
    m = re.match(r'"([^"]*)"|\'([^\']*)\'', rest)
    if m:
        msg = m.group(1) if m.group(1) is not None else m.group(2)
        rest = rest[m.end():].lstrip()
    disp = ""
    if rest.startswith(","):
        disp = rest[1:].split(";")[0].strip()
        while disp.count(")") > disp.count("("):
            disp = disp[:disp.rindex(")")].rstrip()
    elif not msg:
        disp = rest.split(";")[0].strip()
        while disp.count(")") > disp.count("("):
            disp = disp[:disp.rindex(")")].rstrip()
    return cond, msg, disp


def active_uses(uses: list[str], active: dict[str, dict]) -> list[str]:
    """The uses (`file:line`) a default run compiles: those outside a realization folder (core/, main.gms, a module's
    module.gms) and those in the ACTIVE realization of their module. A use in another realization is dropped
    (c70_feed_scen is also read in fbask_jan16_sticky, which a default run does not use)."""
    keep = []
    for u in uses:
        parts = Path(u.rsplit(":", 1)[0]).parts
        if len(parts) >= 4 and parts[0] == "modules" and active.get(parts[1], {}).get("active") not in (None, parts[2]):
            continue
        keep.append(u)
    return keep


def siblings_read(name: str, switches: list[dict]) -> list[dict]:
    """The switches of the same file that share the never-expanded switch's first and last name parts (`c35_..._policy`)
    and ARE expanded in GAMS, with their uses (the caller passes the uses in the active realization only). A name test,
    not a reading of intent, so the line gives it as a lead: the switch the code reads may be a sibling (c35_aolc_policy
    is never expanded; the minimum other-land stock it is named for reads c35_ad_policy), or neither (the substitution
    c70_cereal_scp_scen is named for runs through the scalar s70_cereal_scp_substitution, not the sibling c70_feed_scen)."""
    head, tail = name.split("_", 1)[0], name.rsplit("_", 1)[-1]
    if "_" not in name:
        return []
    return [{"name": s["name"], "uses": s["uses"][:6]} for s in switches
            if s["name"] != name and s["uses"] and "_" in s["name"]
            and s["name"].split("_", 1)[0] == head and s["name"].rsplit("_", 1)[-1] == tail]


def build(root: Path, active: dict[str, dict], ctx: dict) -> dict:
    sw = ctx.get("switch_index", {})
    ri = ctx.get("realization_index", {})
    st = ctx.get("sets_index", {})
    corpus = _corpus(root)
    entries = sw.get("entries", [])
    by_key = {e["key"]: e for e in entries}
    declared_names = sorted({d for e in entries for d in [e["declaration"].get("where", "")]} | set())
    all_decl_names: list[str] = []
    for fr, raw, clean in corpus:
        for line in clean:
            m = re.match(r"^\s*([sc]\d{2}_\w+)\b", line)
            if m:
                all_decl_names.append(m.group(1))
    all_decl_names = sorted(set(all_decl_names))

    # A1-A3 from the switch index
    a1 = [{"key": k, "line": by_key[k]["line"], "did_you_mean": _near_miss(k, all_decl_names)} for k in sw.get("dead_keys", [])]
    a2 = [{"key": k, "line": by_key[k]["line"],
           "reads": [s["where"] for s in by_key[k]["sites"] if s["role"] == "read"][:6]} for k in sw.get("undeclared_reads", [])]
    a3 = list(sw.get("bare_assignments", []))

    # A4 $setglobal never expanded (active input.gms + main.gms)
    a4 = []
    scripts_text = ""
    sdir = root / "scripts"
    if sdir.is_dir():
        for f in sorted(sdir.rglob("*.R"), key=lambda p: p.as_posix()):
            scripts_text += f.read_text(encoding="utf-8", errors="replace")
    for fr, raw, clean in corpus:
        parts = Path(fr).parts
        is_active = fr == "main.gms" or (parts[0] == "modules" and len(parts) == 4 and parts[3] == "input.gms"
                                         and active.get(parts[1], {}).get("active") == parts[2])
        if not is_active:
            continue
        here = []
        for n, line in enumerate(clean, 1):
            m = SETGLOBAL_RE.match(line.strip())
            if not m or m.group(1).lower() == "phase":
                continue
            name = m.group(1)
            uses = [f"{f2}:{k}" for f2, _, c2 in corpus for k, l2 in enumerate(c2, 1) if f"%{name}%" in l2]
            here.append({"name": name, "uses": active_uses(uses, active)})
            if not uses:
                a4.append({"name": name, "where": f"{fr}:{n}", "value": m.group(2),
                           "r_consumed": bool(re.search(r"\b" + re.escape(name) + r"\b", scripts_text))})
        for x in a4:
            if x["where"].rsplit(":", 1)[0] == fr:
                x["siblings"] = siblings_read(x["name"], here)

    # A5 declared static sets referenced nowhere
    a5 = []
    for x in st.get("static", []):
        if x.get("status") == "alternative":
            continue
        hits = _count_token(corpus, x["name"], {x["where"]})
        if not hits:
            a5.append({"name": x["name"], "where": x["where"], "members": len(x["members"])})

    # A6 branched-vs-documented switch values (scalar cfg keys)
    a6 = []
    for e in entries:
        d = e["declaration"]
        if d.get("form") != "scalar":
            continue
        key = e["key"]
        cmp_re = re.compile(r"\b" + re.escape(key) + r"\s*(?:=|eq|<>|ne)\s*(-?\d+(?:\.\d+)?)\b", re.I)
        compared: dict[str, list[str]] = {}
        for fr, raw, clean in corpus:
            for n, line in enumerate(clean, 1):
                for m in cmp_re.finditer(line):
                    compared.setdefault(m.group(1), []).append(f"{fr}:{n}")
        if len(compared) < 2:
            continue
        doc_text = " ".join(e.get("comment_before", []) + e.get("comment_after", []) + [e.get("note", ""), d.get("desc", "")])
        documented = set(NUM_RE.findall(doc_text))
        undocumented = {v: w for v, w in compared.items() if v not in documented and str(float(v)) not in documented}
        if undocumented:
            a6.append({"key": key, "compared_values": sorted(compared), "documented_values": sorted(documented),
                       "undocumented": {v: w[:3] for v, w in undocumented.items()}})

    # A7 $setglobal used as a quoted index literal: resolve the SET the literal indexes (symbol ->
    # declared domain -> position), then check the current value and every documented option
    # against that set's static members. Sets with no static members (data-defined) are skipped.
    static_sets = {x["name"]: x for x in st.get("static", []) if x.get("status") != "alternative"}
    alias_of: dict[str, str] = {}
    for a in st.get("aliases", []):
        for other in a["alias"][1:]:
            alias_of[other] = a["alias"][0]
    decl_domain: dict[str, str] = {}
    for g in ctx.get("declarations_index", {}).get("groups", []):
        if g["status"] == "alternative":
            continue
        for sym in g["symbols"]:
            decl_domain.setdefault(sym["name"], sym["domain"])
    a7 = []
    for e in entries:
        d = e["declaration"]
        if d.get("form") != "setglobal":
            continue
        key = e["key"]
        lit = f'"%{key}%"'
        usages: list[tuple[str, str, str, bool]] = []  # (where, symbol, set, guarded)
        for fr, _, clean in corpus:
            guards = None
            for n, line in enumerate(clean, 1):
                if lit not in line:
                    continue
                if guards is None:
                    guards = guard_stack(clean)
                guarded = any(f"%{key}%" in g for g in guards[n - 1])
                for m in re.finditer(r"(\w+)\s*\(([^()]*)\)", line):
                    args = [a.strip() for a in m.group(2).split(",")]
                    if lit not in args:
                        continue
                    dom = decl_domain.get(m.group(1), "")
                    doms = [x.strip() for x in dom.split(",")] if dom else []
                    pos = args.index(lit)
                    if pos < len(doms):
                        sname = alias_of.get(doms[pos], doms[pos])
                        usages.append((f"{fr}:{n}", m.group(1), sname, guarded))
        unguarded = [u for u in usages if not u[3]]
        sets_hit = sorted({u[2] for u in unguarded if u[2] in static_sets})
        if not sets_hit:
            continue
        members = set()
        for sn in sets_hit:
            members.update(static_sets[sn]["members"])
            for _, right in static_sets[sn].get("pairs", []):
                members.update(right)
        cur = e["value"].strip().strip('"')
        opts = set()
        texts = list(e.get("comment_before", [])) + list(e.get("comment_after", []))
        # code-side option comment right after the $setglobal declaration (`* options: ann,nobgp`)
        wf, _, wl = d.get("where", "").partition(":")
        for fr, raw, _ in corpus:
            if fr == wf and wl.isdigit():
                for k in range(int(wl), min(int(wl) + 3, len(raw))):
                    if not raw[k].startswith("*"):
                        break
                    texts.append(raw[k][1:].strip())
        for c in texts:
            for q in re.findall(r'"([A-Za-z][\w-]*)"', c):
                opts.add(q)
            if "option" in c.lower():
                tail = c.rsplit(":", 1)[-1]
                for piece in tail.split(","):
                    words = piece.strip().strip("().;").split()
                    if 0 < len(words) <= 2 and re.match(r"^[A-Za-z][\w-]*$", words[0]) \
                            and words[0].lower() not in ("options", "option", "or", "and", "the", "default", "def", "see"):
                        opts.add(words[0].strip("()"))
        bad = sorted(o for o in opts if o not in members)
        if cur not in members or bad:
            a7.append({"key": key, "current_value": cur, "current_is_member": cur in members,
                       "sets": sets_hit, "documented_options_not_members": bad,
                       "used_as_index_at": sorted({u[0] for u in unguarded})[:4],
                       "guarded_usages": sorted({u[0] for u in usages if u[3]})[:4]})

    # A8 cfg value vs code default (scalar keys), with simple R arithmetic evaluated
    cfg_values = {e["key"]: e["value"] for e in entries}
    a8 = []
    for e in entries:
        d = e["declaration"]
        if d.get("form") != "scalar" or d.get("value") is None:
            continue
        cv = _eval_cfg(e["value"], cfg_values)
        dv = _eval_cfg(d["value"], {})
        if cv is None or dv is None:
            continue
        if abs(cv - dv) > 1e-9 * max(1.0, abs(dv)):
            a8.append({"key": key if False else e["key"], "cfg_value": e["value"], "code_default": d["value"],
                       "where": d.get("where")})

    # A9 / A10 from the realization index
    a9 = [{"module": r["module"], "dir": g, "kind": "ghost (no realization.gms)"} for r in ri.get("rows", []) for g in r["ghost_dirs"]] + \
         [{"module": r["module"], "dir": u, "kind": "unwired (not in module.gms)"} for r in ri.get("rows", []) for u in r["unwired_dirs"]]
    a10 = list(ri.get("dead_phase_files", []))

    # A11 a module key set to a realization the tree does not have
    real_of = {r["key"]: {r["active"], *r["alternatives"]} for r in ri.get("rows", []) if r.get("key")}
    rs = ctx.get("runscript_layer", {})
    a11: list[dict] = []
    a11_unres: list[dict] = []
    for sc in rs.get("scripts", []):
        for a in sc.get("gms_assignments", []):
            if a["key"] not in real_of:
                continue
            where = f"{sc['script']}:{a['line']}"
            cands = _candidates(a["value"], a.get("varies_over"))
            if cands is None:
                a11_unres.append({"where": where, "key": a["key"], "value": a["value"],
                                  **({"varies_over": a["varies_over"]} if a.get("varies_over") else {})})
                continue
            for v in cands[0]:
                if v not in real_of[a["key"]]:
                    a11.append({"where": where, "source": "script", "key": a["key"], "value": v,
                                "conditional": cands[1] == "conditional", "loop": cands[1] == "loop",
                                **({"varies_over": a["varies_over"]} if cands[1] == "loop" else {}),
                                "available": sorted(x for x in real_of[a["key"]] if x)})
    for t in rs.get("scenario_csvs", []):
        for col, ents in t.get("columns", {}).items():
            for e in ents:
                if not e["key"].startswith("gms$"):
                    continue
                key = e["key"][len("gms$"):]
                if key not in real_of:
                    continue
                v = _strip_r_quotes(e["value"])
                if not PLAIN_VALUE_RE.match(v):
                    a11_unres.append({"where": f"{t['file']} column {col}", "key": key, "value": e["value"]})
                elif v not in real_of[key]:
                    a11.append({"where": f"{t['file']} column {col}", "source": "scenario table", "key": key,
                                "value": v, "conditional": False, "loop": False, "available": sorted(x for x in real_of[key] if x)})

    # A12 realization-shaped tokens in default.cfg comments that name no realization directory
    real_dirs = {r for info in active.values() for r in info.get("present", [])}
    a12: list[dict] = []
    cfg_path = root / "config" / "default.cfg"
    cfg_lines = read_lines(cfg_path) if cfg_path.is_file() else []

    def _is_comment_line(k: int) -> bool:
        return 0 <= k < len(cfg_lines) and cfg_lines[k].lstrip().startswith("#")

    def _key_at(k: int) -> str | None:
        if 0 <= k < len(cfg_lines):
            m = CFG_KEY_RE.match(cfg_lines[k])
            return m.group(1) if m else None
        return None

    for k, line in enumerate(cfg_lines):
        c = _r_comment_start(line)
        if c < 0:
            continue
        toks = [m.group(1) for m in REAL_TOKEN_RE.finditer(line[c:]) if m.group(1) not in real_dirs]
        if not toks:
            continue
        key = _key_at(k)
        if key is None:
            j = k
            while _is_comment_line(j + 1):
                j += 1
            key = _key_at(j + 1)
            if key is None:
                j = k
                while _is_comment_line(j - 1):
                    j -= 1
                key = _key_at(j - 1)
        for tk in toks:
            a12.append({"where": f"config/default.cfg:{k + 1}", "token": tk, "key": key,
                        "comment": line[c:].strip()[:160]})

    # A13 scenario-table input archives whose revision differs from default.cfg's for the same slot
    def_inputs = ctx.get("input_inventory", {}).get("input_revision", {}) or {}
    def_rev = {slot: (REV_RE.search(v).group(0) if REV_RE.search(v) else None) for slot, v in def_inputs.items()}
    a13: list[dict] = []
    a13_unres: list[dict] = []
    for t in rs.get("scenario_csvs", []):
        for col, ents in t.get("columns", {}).items():
            diffs = []
            for e in ents:
                m = INPUT_KEY_RE.match(e["key"].strip())
                if not m:
                    continue
                slot = m.group(1) or m.group(2)
                rm = REV_RE.search(e["value"])
                rev = rm.group(0) if rm else None
                dr = def_rev.get(slot)
                if rev is None or dr is None:
                    a13_unres.append({"where": f"{t['file']} column {col}", "slot": slot, "value": e["value"],
                                      "default": def_inputs.get(slot),
                                      "why": "no revision in the column value" if rev is None else
                                      ("slot not in default.cfg cfg$input" if slot not in def_inputs else
                                       "no revision in the default.cfg value")})
                elif rev != dr:
                    diffs.append({"slot": slot, "revision": rev, "default_revision": dr, "archive": e["value"]})
            if diffs:
                a13.append({"where": f"{t['file']} column {col}", "file": t["file"], "column": col, "slots": diffs})

    # A14 negation-named subset pairs of one parent: partition or not. GAMS identifiers are
    # case-insensitive, so names, tokens and domains are compared lower-cased (audit LOW-1:
    # `kNotpl`/`kpl` was missed), a domain is alias-resolved before the comparison, and a pair
    # reachable from two insertion points (`nox` -> `no`+`nox` or `no`+`no`+`x`) is listed once.
    by_name: dict[str, list[dict]] = {}
    for x in st.get("static", []):
        if x.get("status") != "alternative":
            by_name.setdefault(x["name"].lower(), []).append(x)
    alias_l = {k.lower(): v.lower() for k, v in alias_of.items()}
    static_l = {k.lower(): v for k, v in static_sets.items()}
    a14: list[dict] = []
    a14_unres: list[dict] = []
    seen14: set[tuple[str, str]] = set()
    for a in sorted(by_name, key=lambda nm: by_name[nm][0]["name"]):
        for i in range(len(a) + 1):
            for tok in NEG_TOKENS:
                b = a[:i] + tok + a[i:]
                if b not in by_name or b == a or (a, b) in seen14:
                    continue
                xa, xb = by_name[a][0], by_name[b][0]
                dom_a, dom_b = xa.get("domain", "").strip().lower(), xb.get("domain", "").strip().lower()
                if not dom_a or "," in dom_a or alias_l.get(dom_a, dom_a) != alias_l.get(dom_b, dom_b):
                    continue
                seen14.add((a, b))
                parent_l = alias_l.get(dom_a, dom_a)
                parent = static_l[parent_l]["name"] if parent_l in static_l else \
                    alias_of.get(xa["domain"].strip(), xa["domain"].strip())
                pair = [xa["name"], xb["name"]]
                defs_differ = any(len({tuple(m.lower() for m in y["members"]) for y in by_name[nm]}) > 1 for nm in (a, b))
                if parent_l not in static_l or defs_differ:
                    a14_unres.append({"pair": pair, "parent": parent,
                                      "why": "parent is not a static set" if parent_l not in static_l
                                      else "a set of the pair has several active definitions that differ"})
                    continue
                # labels lower-cased for the comparison (fix-audit LOW-6: `TECE` in a subset was
                # "outside the parent" and its `tece` "in neither"), shown as declared
                pm = static_l[parent_l]["members"]
                pm_l = {m.lower() for m in pm}
                sa = {m.lower() for m in xa["members"]}
                sb = {m.lower() for m in xb["members"]}
                neither = [m for m in pm if m.lower() not in sa and m.lower() not in sb]
                both = [m for m in pm if m.lower() in sa and m.lower() in sb]
                outside_l: dict[str, str] = {}
                for m in list(xa["members"]) + list(xb["members"]):
                    if m.lower() not in pm_l:
                        outside_l.setdefault(m.lower(), m)
                outside = sorted(outside_l.values())
                status = "OK" if not neither and not both else \
                    ("gap+overlap" if neither and both else ("gap" if neither else "overlap"))
                a14.append({"pair": pair, "token": tok, "parent": parent, "parent_members": len(pm),
                            "status": status, "in_neither": neither, "in_both": both, "outside_parent": outside,
                            "where": [xa["where"], xb["where"]]})

    # A15 exact-year tests m_year(t) = x; a right-hand side that is itself a year of a time set
    # (`m_year(t)`) or a bare set index is a set mapping, not a fixed year
    set_names = {x["name"].lower() for x in st.get("static", [])} | \
        {x["name"].lower() for x in st.get("dynamic", [])} | \
        {nm.strip().lower() for a in st.get("aliases", []) for nm in a["alias"]}

    def _year_kind(rhs: str) -> str:
        bare = rhs.strip()
        while bare.startswith("(") and bare.endswith(")"):
            bare = bare[1:-1].strip()
        if M_YEAR_CALL_RE.search(rhs) or (re.fullmatch(r"\w+", bare) and bare.lower() in set_names):
            return "set-mapping"
        return "value"

    a15: list[dict] = []
    for fr, _, clean in corpus:
        tag = site_tag(root / fr, root, active)
        for n, line in enumerate(clean, 1):
            tests = []
            for m in YEAR_TEST_RE.finditer(line):
                rhs = _rhs_until(line[m.end():])
                tests.append({"index": m.group(1), "rhs": rhs, "kind": _year_kind(rhs)})
            if tests:
                a15.append({"where": f"{fr}:{n}", "status": {"inactive": "alternative"}.get(tag, tag),
                            "kind": "set-mapping" if all(x["kind"] == "set-mapping" for x in tests) else "value",
                            "tests": tests, "line": line.strip()[:200]})

    # A16 abort statements with their run-time guard
    a16: list[dict] = []
    files16: list[tuple[Path, str]] = []
    core = root / "core"
    if core.is_dir():
        files16 += [(f, "core") for f in sorted(core.glob("*.gms"), key=lambda p: p.name)]
    if (root / "main.gms").is_file():
        files16.append((root / "main.gms", "core"))
    for mod in module_dirs(root):
        info = active.get(mod.name, {})
        reals = ([info.get("active")] if info.get("active") in info.get("present", []) else []) + \
            [r for r in info.get("present", []) if r != info.get("active")]
        for real in reals:
            st16 = "active" if real == info.get("active") else "alternative"
            files16 += [(f, st16) for f in sorted((mod / real).glob("*.gms"), key=lambda p: p.name)]
    for f, st16 in files16:
        src = read_lines(f)
        clean = strip_comments(src)
        for start, text, guard in walk_blocks(src):
            if not ABORT_RE.match(text):
                continue
            line = next((k for k in range(start, len(clean) + 1) if re.search(r"\babort\b", clean[k - 1], re.I)), start)
            cond, msg, disp = _abort_parts(text)
            a16.append({"where": f"{rel(f, root)}:{line}", "status": st16, "phase": f.stem,
                        "noerror": bool(ABORT_RE.match(text).group(1)), "condition": cond,
                        "message": msg, "display": disp, "guard": guard})

    checks = [
        ("A1", "dead cfg$gms keys - declared nowhere, read nowhere; setting them changes nothing and nothing warns", a1),
        ("A2", "cfg$gms keys read as %key% but declared by no $setglobal - manipulateConfig has nothing to substitute", a2),
        ("A3", "default.cfg assignments without the cfg$gms$ prefix - an R variable, never reaches GAMS", a3),
        ("A4", "$setglobal switches (active realizations / main.gms) never expanded as %name% anywhere", a4),
        ("A5", "declared static sets referenced nowhere outside their definition", a5),
        ("A6", "scalar switch values compared in code that no cfg comment or descriptor names", a6),
        ("A7", "$setglobal used as a quoted index literal: current value / documented options vs set membership", a7),
        ("A8", "cfg value differs from the code default (informational drift gate)", a8),
        ("A9", "directories under modules/XX/ that are not selectable realizations", a9),
        ("A10", "phase files in active realizations never compiled at default (latent code)", a10),
        ("A11", "nonexistent_realization_set: a script or scenario column sets a module key to a realization the tree does not have", a11),
        ("A12", "stale_realization_name: a `<name>_<mon><YY>` token in a default.cfg comment that names no realization "
                "directory (a name without a month suffix, e.g. `biocorrect`, is outside the rule)", a12),
        ("A13", "preset_input_revision: a scenario column sets an input archive whose revision differs from default.cfg's for that slot", a13),
        ("A14", "set_partition_gap: every negation-named subset pair of one parent (n/no/non/not), partition or not "
                "(out of rule: `kfo`/`knf`, `crop_ann30`/`crop_per30`)", a14),
        ("A15", "exact_year_test: `m_year(<t>) = <x>` - when x is a number or scalar (kind `value`), the test never fires "
                "if that year is not in the run's time set; a test tagged `set-mapping` (x is `m_year(...)` of a time set, as `m_year(t-1)`, or a set index; `m_year(\"y2020\")` is a value) "
                "maps one time set onto another and is outside that claim", a15),
        ("A16", "abort_sites: every run-time `abort` statement, with its condition, message and guard", a16),
    ]
    unresolved = {"A11": a11_unres, "A13": a13_unres, "A14": a14_unres}
    return {"checks": [{"id": i, "title": t, "count": len(x), "items": x,
                        **({"unresolved": unresolved[i]} if i in unresolved else {})} for i, t, x in checks],
            "stats": {c[0]: len(c[2]) for c in checks},
            "unresolved": {k: len(v) for k, v in unresolved.items()}}


def render(data: dict) -> str:
    L = ["# Anomaly report (machine-generated, deterministic from the tree + config)", "",
         "Each item is a FACT the tree exposes, not a verdict. Environment-dependent checks (compile-only "
         "per realization, set members vs input-file columns) are separate on-demand products. A file "
         "under modules/*/input/ can be regenerated at run start - see the regeneration product before "
         "reading any input-file finding as a bug.", "",
         "Stats: " + ", ".join(f"{k}={v}" for k, v in data["stats"].items()),
         "Unresolved: " + ", ".join(f"{k}={v}" for k, v in data.get("unresolved", {}).items()), ""]
    for c in data["checks"]:
        L.append(f"## {c['id']} - {c['title']} ({c['count']})")
        L.append("")
        for x in c["items"]:
            if c["id"] == "A1":
                dym = f" - did you mean: {', '.join(x['did_you_mean'])}" if x["did_you_mean"] else ""
                L.append(f"- `{x['key']}` (config/default.cfg:{x['line']}){dym}")
            elif c["id"] == "A2":
                L.append(f"- `{x['key']}` (config/default.cfg:{x['line']}) read at {', '.join(x['reads'])}")
            elif c["id"] == "A3":
                L.append(f"- config/default.cfg:{x['line']} `{x['name']} <- {x['value']}`")
            elif c["id"] == "A4":
                sib = "; ".join(f"`{s['name']}` at {', '.join(s['uses'])}" for s in x.get("siblings", []))
                L.append(f"- `{x['name']}` = `{x['value']}` at {x['where']}"
                         + (" - named in the R start layer (scripts/*.R), never expanded in GAMS" if x["r_consumed"] else "")
                         + (f"; a sibling of the same file is read in GAMS (in the active realization): {sib} - a lead, "
                            f"not a finding: check which switch or scalar the code reads before you attribute a "
                            f"behaviour to this switch or to the sibling" if sib else ""))
            elif c["id"] == "A5":
                L.append(f"- `{x['name']}` ({x['members']} members) at {x['where']}")
            elif c["id"] == "A6":
                und = "; ".join(f"`{v}` at {', '.join(w)}" for v, w in x["undocumented"].items())
                L.append(f"- `{x['key']}`: code compares against {x['compared_values']}, comments name "
                         f"{x['documented_values']}; undocumented: {und}")
            elif c["id"] == "A7":
                L.append(f"- `{x['key']}` = `{x['current_value']}` indexes set(s) {x['sets']}: "
                         f"{'current value is a member' if x['current_is_member'] else 'current value is NOT a member - compile error 170 when used'};"
                         f" documented options that are not members: {x['documented_options_not_members'] or 'none'};"
                         f" used at {', '.join(x['used_as_index_at'])}")
            elif c["id"] == "A8":
                L.append(f"- `{x['key']}`: cfg `{x['cfg_value']}` vs code `/ {x['code_default']} /` ({x['where']})")
            elif c["id"] == "A9":
                L.append(f"- modules/{x['module']}/{x['dir']}/ - {x['kind']}")
            elif c["id"] == "A10":
                L.append(f"- `{x['file']}`")
            elif c["id"] == "A11":
                L.append(f"- {x['where']} ({x['source']}): `{x['key']}` = `{x['value']}`"
                         + (" (one candidate of a conditional value)" if x["conditional"] else "")
                         + (f" (one element of a loop over `{x['varies_over']}`)" if x.get("loop") else "")
                         + f" - the tree has: {', '.join(x['available'])}")
            elif c["id"] == "A12":
                L.append(f"- {x['where']}: `{x['token']}`" + (f" (comment of `{x['key']}`)" if x["key"] else "")
                         + f" - `{x['comment']}`")
            elif c["id"] == "A13":
                L.append(f"- {x['where']}: " + "; ".join(
                    f"`{d['slot']}` {d['revision']} (default.cfg {d['default_revision']})" for d in x["slots"]))
            elif c["id"] == "A14":
                L.append(f"- `{x['pair'][0]}` / `{x['pair'][1]}` of `{x['parent']}` ({x['parent_members']} members): "
                         f"**{x['status']}**; in neither: {', '.join(x['in_neither']) or 'none'}; "
                         f"in both: {', '.join(x['in_both']) or 'none'}"
                         + (f"; outside the parent: {', '.join(x['outside_parent'])}" if x["outside_parent"] else ""))
            elif c["id"] == "A15":
                L.append(f"- {x['where']} [{x['status']}]: " + "; ".join(
                    f"`m_year({t['index']}) = {t['rhs']}`" + (" (set-mapping)" if t.get("kind") == "set-mapping" else "")
                    for t in x["tests"]))
            elif c["id"] == "A16":
                L.append(f"- {x['where']} [{x['status']}, {x['phase']}]: \"{x['message']}\""
                         + (f"; condition `{x['condition']}`" if x["condition"] else "")
                         + (f"; displays `{x['display']}`" if x["display"] else "")
                         + (f"; guard `{x['guard']}`" if x["guard"] else "; no run-time guard")
                         + (" (abort.noerror)" if x["noerror"] else ""))
        if not c["items"]:
            L.append("- none")
        if c.get("unresolved"):
            L.append("")
            L.append(f"Unresolved ({len(c['unresolved'])}; a value the tree does not fix, not a finding):")
            for u in c["unresolved"]:
                L.append("- " + ", ".join(f"{k}: `{v}`" for k, v in u.items()))
        L.append("")
    return "\n".join(L)
