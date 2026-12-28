#!/usr/bin/env python3
"""Tree-fact checker: flag tree facts in the rules layer (the hub, the rule files, the commands),
which must teach how to look things up and hold no facts about the current tree.

A rules-layer file may state MECHANISM (how cfg reaches GAMS, what a phase is, the three
roles of an interface variable) but not FACTS ABOUT THE CURRENT TREE, which the generated products
carry and which drift: realization names, cfg$gms keys, interface-variable names, module
enumerations, and specific default values. The token classes come from the generated indexes
(never from a hand-written list), so the checker is exactly as current as the products. One class
goes the other way: `unknown_module` flags a module directory name (`<NN>_<name>`) that is NOT a
module of the tree, a name that is wrong rather than merely tree-bound. The report's coverage line
says how many files were scanned and how many module directory names were checked.

    python3 magpie-agent/tools/tree_fact_check.py --products DIR [--files f1 f2 ... | --list FILE | --layers L,L]
                                                   [--allowlist FILE] [--json OUT]
    python3 magpie-agent/tools/tree_fact_check.py --self-test

The default scan set is derived from tools/partition.py (layers framework + split), never from a
hand list: an earlier hand list scanned files the partition no longer had and omitted three command
files.

Exit 1 if any non-allowlisted hit remains. Always report per class and per file so a rewrite can be
sized.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[1]

DEFAULT_LAYERS = ("framework", "split")


def default_files(repo: Path, layers: tuple[str, ...] = DEFAULT_LAYERS) -> list[str]:
    """The files to scan = the partition's rules-layer layers (framework, and split files whose
    general halves are framework), read from tools/partition.py, never from a hand list."""
    sys.path.insert(0, str(HERE.parent))
    import partition  # noqa: E402
    rows = partition.build(repo)["rows"]
    return sorted(r["file"] for r in rows if r["layer"] in layers)


MODULE_ENUM_MIN = 6  # >= this many distinct module directory names in one file = an enumeration


def load_tokens(products: Path) -> dict[str, set[str]]:
    ri = json.loads((products / "realization_index.json").read_text(encoding="utf-8"))
    sw = json.loads((products / "switch_index.json").read_text(encoding="utf-8"))
    rm = json.loads((products / "role_map.json").read_text(encoding="utf-8"))
    reals: set[str] = set()
    mods: set[str] = set()
    for r in ri["rows"]:
        mods.add(r["module"])
        if r["active"]:
            reals.add(r["active"])
        reals.update(r["alternatives"])
    # keep only distinctive realization names (drop bare words like "off", "static", "default")
    reals = {x for x in reals if re.search(r"[_\d]", x) and len(x) >= 6}
    # every cfg$gms key except the module realization selectors (`land`, `yields` ... - bare words that
    # would hit everywhere); the old `^[sc]\d\d_` filter dropped the CORE switches `c_timesteps`, `c_past`,
    # `s_use_gdx`, the `sm_fix_*` scalars and the set-typed `<name>NN` keys (found 2026-08-29 in
    # a framework document by a second read)
    selectors = {r["module"].split("_", 1)[1] for r in ri["rows"] if "_" in r["module"]}
    keys = {e["key"] for e in sw["entries"] if e["key"] not in selectors}
    ivars = set(rm.get("whole", {}).keys())
    # module-private symbols (pNN_/vNN_/fNN_/iNN_/oqNN_/ovNN_/pcNN_ ... and sNN_ scalars WITHOUT a cfg key)
    # and equation names: declared in the tree, so a real one in a framework file is a tree fact the
    # 2026-08-28 rewriters had to hunt by hand (three reports named the gap independently).
    syms: set[str] = set()
    dp = products / "declarations_index.json"
    if dp.is_file():
        de = json.loads(dp.read_text(encoding="utf-8"))
        for g in de.get("groups", []):
            for s in g.get("symbols", []):
                n = s.get("name", "")
                # module-prefixed names, plus the postsolve output forms ov_*/oq_* (no module digits, but declared
                # per realization - `ov_land` slipped through on 2026-08-29)
                if (re.match(r"^[a-z]+\d\d_\w+$", n) or re.match(r"^o[vq]_\w+$", n)) and n not in keys and n not in ivars:
                    syms.add(n)
    ep = products / "equation_index.json"
    if ep.is_file():
        ee = json.loads(ep.read_text(encoding="utf-8"))
        for f in ee.get("files", []):
            for q in f.get("equations", []):
                n = q.get("name", "")
                if re.match(r"^q\d\d_\w+$", n):
                    syms.add(n)
    return {"realization": reals, "cfg_key": keys, "interface_var": ivars, "module": mods, "module_symbol": syms}


# GAMS source citations are tree facts in their own right (a line citation into MAgPIE source, or a
# file name of a realization, is a fact about one tree), and the token classes above cannot see them: the
# token regex deliberately refuses a token preceded by "/" (a doc path such as rules/<name>.md
# must not count), so `modules/14_yields/managementcalib_aug19/presolve.gms:17` produced NO hit while
# naming a realization, a phase file and a line. Found by the first D11 rewriter (2026-08-28), whose
# residual grep caught nine such citations after a green checker run. Two shapes:
#   C1  modules/<NN>_<dir>/<component>[/<component>...]  - a realization directory or a file under it
#       (placeholders never match: `XX`/`NN` are not digits, `<realization>` is not \w+)
#   C2  core/<file>.gms:<line> or main.gms:<line>        - a line citation into the core
CITATION_RES = [
    re.compile(r"(?<![\w/.-])modules/\d\d_\w+/[A-Za-z0-9_.]+(?:/[A-Za-z0-9_.]+)*(?::\d+(?:-\d+)?)?"),
    re.compile(r"(?<![\w/.-])(?:core/[A-Za-z0-9_.]+\.gms|main\.gms):\d+(?:-\d+)?"),
]


# One pass per line: every maximal \w-run that is not preceded by [\w/.-] and not followed by [\w-] is
# looked up in the class sets. Equivalent to the former per-token `(?<![\w/.-])TOKEN(?![\w-])` search
# (tokens are \w-only, so a match is always a maximal run with those neighbours) and ~2,000x fewer
# regex calls once the module_symbol class (1,478 tokens) joined (2026-08-28: 16 files took > 5 min).
WORD_RE = re.compile(r"(?<![\w/.-])(\w+)(?![\w-])")

# A MAgPIE module directory name, `<NN>_<name>` (`32_forestry`). One that is not a module directory of the
# tree (the index's realization rows list them all) is a wrong tree fact: a renamed, removed or made-up
# module. Placeholders (`NN_name`, `<NN>_<name>`) never match: they have no digits. A candidate is checked
#   - in a path (after `modules/`, or followed by `/`): always, the name running over hyphens
#     (`modules/99_fake-x/`);
#   - bare, in prose: the name ends at a hyphen (`32_forestri-specific` -> `32_forestri`), and the token is
#     checked only if it has the shape of a module mention: it is a module of the tree, or no module of the
#     tree has its number (`99_madeup`), or its name is that of a module of the tree under another number
#     (`45_biodiversity` where the tree has `44_biodiversity`: a wrong number), or its name is close to
#     that of the module with its number (`32_forestri`, `32_forestry_made_up`). `10_years`, where 10 is
#     another module (`10_land`) and no module is named `years`, is not a module mention.
# A token followed by a file extension (`01_introduction.md`) is a file name, never checked.
MODULE_DIR_RE = re.compile(r"(?<![\w.-])(\d\d_[A-Za-z][\w-]*)")
FILE_EXT_RE = re.compile(r"\.[A-Za-z0-9]")


def module_mentions(line: str, known: set[str]) -> list[str]:
    """The module directory names `line` mentions, by the rule above (each a token to look up)."""
    by_number: dict[str, list[str]] = {}
    for k in known:
        by_number.setdefault(k[:2], []).append(k[3:].lower())
    names = {k[3:].lower() for k in known}
    out: list[str] = []
    for m in MODULE_DIR_RE.finditer(line):
        tok, end = m.group(1), m.end(1)
        in_path = line[max(0, m.start(1) - 8):m.start(1)] == "modules/" or line[end:end + 1] == "/"
        if not in_path:
            tok = tok.split("-", 1)[0].rstrip("_")
            end = m.start(1) + len(tok)
        if FILE_EXT_RE.match(line, end) or not re.fullmatch(r"\d\d_[A-Za-z][\w-]*", tok):
            continue
        if not in_path and tok not in known:
            name, peers = tok[3:].lower(), by_number.get(tok[:2], [])
            if peers and name not in names and not any(name.startswith(p) or p.startswith(name)
                                 or difflib.SequenceMatcher(None, name, p).ratio() >= 0.7 for p in peers):
                continue
        out.append(tok)
    return out


def scan(text: str, tokens: dict[str, set[str]]) -> dict[str, dict[str, list[int]]]:
    hits: dict[str, dict[str, list[int]]] = {c: {} for c in tokens}
    hits["gms_citation"] = {}
    hits["gams_syntax"] = {}
    hits["unknown_module"] = {}
    known_modules = tokens.get("module", set())
    in_gams = False
    for n, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if s.startswith("```"):
            in_gams = (not in_gams) and s[3:].strip().lower() in ("gams", "gms")
            continue
        if in_gams and ("#" in line) and not s.startswith("*"):
            # `#` is not a comment in this model's GAMS (no $eolCom/$inlineCom anywhere at the pin); a
            # `#`-annotated statement in a ```gams block teaches a syntax the tree does not have (8 blocks
            # found 2026-08-29). A `#` inside a real `*` comment line is fine (`* RED FLAG #1`).
            hits["gams_syntax"].setdefault("# on a statement line inside a gams fence", []).append(n)
        for m in WORD_RE.finditer(line):
            w = m.group(1)
            for cls, toks in tokens.items():
                if w in toks:
                    hits[cls].setdefault(w, []).append(n)
        for rx in CITATION_RES:
            for m in rx.finditer(line):
                hits["gms_citation"].setdefault(m.group(0).rstrip("."), []).append(n)
        for tok in module_mentions(line, known_modules):
            hits.setdefault("_module_dirs_seen", {}).setdefault(tok, []).append(n)
            if tok not in known_modules:
                hits["unknown_module"].setdefault(tok, []).append(n)
    return hits


def check_file(path: Path, tokens: dict[str, set[str]], allow: set[tuple[str, str]], rel: str | None = None) -> dict:
    """`rel` = the repo-relative posix path the allowlist keys on; without it an absolute `path` never
    matches a `<file> <token>` line (the defect the 2026-08-28 D11 confirmation run exposed: 351 hits,
    0 allowed, with four allowlisted tokens present)."""
    text = path.read_text(encoding="utf-8", errors="replace")
    hits = scan(text, tokens)
    rel = rel or path.as_posix()
    seen = hits.pop("_module_dirs_seen", {})
    out = {"file": rel, "classes": {}, "n_hits": 0, "n_allowed": 0,
           "module_dirs_checked": len(seen), "module_dirs_unknown": len(hits["unknown_module"])}
    for cls, d in hits.items():
        if cls == "module":
            if len(d) < MODULE_ENUM_MIN:
                continue
            allowed = (rel, "module_enumeration") in allow
            out["classes"][cls] = {"distinct": sorted(d), "count": len(d), "allowed": allowed}
            out["n_allowed" if allowed else "n_hits"] += 1
            continue
        items = []
        for t, lines in sorted(d.items()):
            allowed = (rel, t) in allow or ("*", t) in allow
            items.append({"token": t, "lines": lines[:6], "allowed": allowed})
            out["n_allowed" if allowed else "n_hits"] += 1
        if items:
            out["classes"][cls] = items
    return out


def load_allowlist(path: Path | None) -> set[tuple[str, str]]:
    if path is None or not path.is_file():
        return set()
    allow: set[tuple[str, str]] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        f, _, t = line.partition("\t") if "\t" in line else line.partition(" ")
        allow.add((f.strip(), t.strip()))
    return allow


def run(products: Path, files: list[Path], allow: set[tuple[str, str]], repo: Path) -> dict:
    tokens = load_tokens(products)
    results = []
    for f in files:
        p = repo / f
        if p.is_file():
            results.append(check_file(p, tokens, allow, rel=p.relative_to(repo).as_posix()))
        else:
            results.append({"file": str(f), "missing": True, "classes": {}, "n_hits": 0, "n_allowed": 0})
    scanned = [r for r in results if not r.get("missing")]
    return {"token_counts": {k: len(v) for k, v in tokens.items()},
            "files": results, "total_hits": sum(r["n_hits"] for r in results),
            "total_allowed": sum(r["n_allowed"] for r in results),
            "coverage": {"files_scanned": len(scanned), "files_missing": len(results) - len(scanned),
                         "module_dirs_known": len(tokens.get("module", ())),
                         "module_dir_names_checked": sum(r["module_dirs_checked"] for r in scanned),
                         "module_dir_names_unknown": sum(r["module_dirs_unknown"] for r in scanned)}}


def print_report(rep: dict) -> None:
    print(f"framework check: token classes {rep['token_counts']}; "
          f"{rep['total_hits']} non-allowlisted hits, {rep['total_allowed']} allowlisted")
    c = rep["coverage"]
    print(f"coverage: {c['files_scanned']} files scanned, {c['files_missing']} missing; module directory names: "
          f"{c['module_dir_names_checked']} checked (counted once per file) against the {c['module_dirs_known']} in the index, "
          f"{c['module_dir_names_unknown']} not in the tree")
    if not c["module_dirs_known"]:
        print("coverage: WARNING - the index lists no module directory, so every <NN>_<name> is reported unknown")
    for r in rep["files"]:
        if r.get("missing"):
            print(f"  ?  {r['file']}: MISSING")
            continue
        if not r["classes"]:
            print(f"  ok {r['file']}")
            continue
        print(f"  {'--' if r['n_hits'] else 'ok'} {r['file']}: {r['n_hits']} hits")
        for cls, items in r["classes"].items():
            if cls == "module":
                print(f"       module enumeration ({items['count']} modules){' [allowed]' if items['allowed'] else ''}")
                continue
            shown = ", ".join(f"{x['token']}@{x['lines'][0]}{'*' if x['allowed'] else ''}" for x in items[:12])
            more = f" ... +{len(items) - 12}" if len(items) > 12 else ""
            print(f"       {cls} ({len(items)}): {shown}{more}")


def self_test() -> int:
    fails = []
    with tempfile.TemporaryDirectory() as td:
        prod = Path(td) / "p"
        prod.mkdir()
        (prod / "realization_index.json").write_text(json.dumps({"rows": [
            {"module": "14_yields", "active": "managementcalib_aug19", "alternatives": ["dynRegPastrTau_apr26"]},
            {"module": "80_optimization", "active": "nlp_apr17", "alternatives": ["lp_nlp_apr17"]},
            {"module": "34_urban", "active": "static", "alternatives": []}]}))
        (prod / "switch_index.json").write_text(json.dumps({"entries": [{"key": "s15_exo_diet"}, {"key": "yields"}]}))
        (prod / "role_map.json").write_text(json.dumps({"whole": {"vm_carbon_stock": {}}}))
        (prod / "declarations_index.json").write_text(json.dumps({"groups": [{"scope": "modules/14_yields/x/declarations.gms",
            "status": "active", "symbols": [{"name": "p14_foo"}, {"name": "s14_nocfg"}, {"name": "s15_exo_diet"}, {"name": "vm_carbon_stock"}, {"name": "sm_core"}, {"name": "ov_land"}]}]}))
        (prod / "equation_index.json").write_text(json.dumps({"files": [{"equations": [{"name": "q14_yield"}]}]}))
        doc = Path(td) / "doc.md"
        doc.write_text("Mechanism prose. The realization managementcalib_aug19 sets vm_carbon_stock when "
                       "s15_exo_diet = 1; see modules/14_yields and static realizations.\n"
                       "A path reference reference/dynRegPastrTau_apr26.md should not count.\n")
        tokens = load_tokens(prod)
        r = check_file(doc, tokens, set())
        got = {c: [x["token"] for x in v] for c, v in r["classes"].items() if c != "module"}
        fails += [f"realization hit missing: {got}"] * (got.get("realization") != ["managementcalib_aug19"])
        fails += [f"cfg key hit missing: {got}"] * (got.get("cfg_key") != ["s15_exo_diet"])
        fails += [f"interface var hit missing: {got}"] * (got.get("interface_var") != ["vm_carbon_stock"])
        fails += ["bare word 'static' must not count as a realization"] * ("static" in got.get("realization", []))
        fails += ["path-embedded token must not count"] * ("dynRegPastrTau_apr26" in got.get("realization", []))
        # module_symbol class: declared module-private names and equation names; cfg keys and interface
        # variables stay in their own classes; placeholders never match
        ms = Path(td) / "ms.md"
        ms.write_text("The parameter p14_foo feeds q14_yield; s14_nocfg is a scalar with no cfg key; s15_exo_diet is a switch.\n"
                      "Placeholders: p14_<name>, q<NN>_<balance>, s14_<scalar>, ov_<land>; sm_core is a core scalar (not module-prefixed).\n"
                      'readGDX(gdx, "ov_land") reads the postsolve output form.\n')
        rm_ = check_file(ms, tokens, set())
        msyms = sorted(x["token"] for x in rm_["classes"].get("module_symbol", []))
        fails += [f"module_symbol hits wrong: {msyms}"] * (msyms != ["ov_land", "p14_foo", "q14_yield", "s14_nocfg"])
        fails += ["cfg key must stay in cfg_key, not module_symbol"] * ("s15_exo_diet" in msyms)
        # gms_citation class: realization paths / line citations are tree facts the token classes miss
        cite = Path(td) / "cite.md"
        cite.write_text("See modules/14_yields/managementcalib_aug19/presolve.gms:17 and modules/80_optimization/nlp_apr17/solve.gms "
                        "and core/sets.gms:120 and main.gms:30.\n"
                        "Placeholders: modules/XX_name/<realization>/presolve.gms, modules/NN_dir/file.gms, core/sets.gms, "
                        "modules/14_yields (a bare module directory), reference/GAMS_Fundamentals.md.\n")
        rc = check_file(cite, tokens, set())
        cites = [x["token"] for x in rc["classes"].get("gms_citation", [])]
        for want in ("modules/14_yields/managementcalib_aug19/presolve.gms:17", "modules/80_optimization/nlp_apr17/solve.gms",
                     "core/sets.gms:120", "main.gms:30"):
            fails += [f"citation not flagged: {want} (got {cites})"] * (want not in cites)
        fails += [f"placeholder/bare path must not count as a citation: {cites}"] * (len(cites) != 4)
        rc2 = check_file(cite, tokens, {("*", "core/sets.gms:120")})
        fails += ["citation allowlist entry not applied"] * (rc2["n_allowed"] != 1)
        # gams_syntax: `#` inside a ```gams fence is a hit; outside (markdown, bash fences) it is not
        gs = Path(td) / "gs.md"
        gs.write_text("# A heading\n```gams\nx(j) = 1;  # not a GAMS comment\n* a real comment, RED FLAG #1 is fine\n```\n```bash\ngrep '#' file  # fine here\n```\n")
        rg = check_file(gs, tokens, set())
        gsh = rg["classes"].get("gams_syntax", [])
        fails += [f"gams_syntax must flag exactly the fenced line 3: {gsh}"] * (len(gsh) != 1 or gsh[0]["lines"] != [3])
        # core cfg keys without module digits are cfg_key hits; the module selectors are not
        (prod / "switch_index.json").write_text(json.dumps({"entries": [{"key": "s15_exo_diet"}, {"key": "yields"}, {"key": "c_timesteps"}, {"key": "sm_fix_cc"}]}))
        tk2 = load_tokens(prod)
        fails += [f"core cfg keys must be cfg_key tokens: {sorted(tk2['cfg_key'])}"] * (tk2["cfg_key"] != {"s15_exo_diet", "c_timesteps", "sm_fix_cc"})
        r2 = check_file(doc, tokens, {("*", "s15_exo_diet")})
        fails += ["allowlist not applied"] * (r2["n_allowed"] != 1)
        # POSITIVE control for a <file> <token> line THROUGH run(): files are repo-relative, the repo root absolute -
        # the allowlist must key on the relative path (2026-08-28: it keyed on the absolute one and never matched).
        repo = Path(td) / "repo"; (repo / "sub").mkdir(parents=True)
        (repo / "sub" / "doc.md").write_text(doc.read_text())
        r3 = run(prod, [Path("sub/doc.md")], {("sub/doc.md", "s15_exo_diet")}, repo)
        fails += [f"file-scoped allowlist entry not applied through run(): {r3['files'][0]}"] * (r3["files"][0]["n_allowed"] != 1 or r3["files"][0]["file"] != "sub/doc.md")
        r4 = run(prod, [Path("sub/doc.md")], {("other/doc.md", "s15_exo_diet")}, repo)
        fails += ["allowlist entry for ANOTHER file must not apply"] * (r4["files"][0]["n_allowed"] != 0)
        # scanner equivalence: the one-pass tokenizer must reproduce the per-token regex on every fixture doc
        for f in (doc, cite, ms):
            txt = f.read_text()
            slow = {c: {} for c in tokens}
            for n, line in enumerate(txt.splitlines(), 1):
                for cls, toks in tokens.items():
                    for tk in toks:
                        if re.search(r"(?<![\w/.-])" + re.escape(tk) + r"(?![\w-])", line):
                            slow[cls].setdefault(tk, []).append(n)
            fast = {c: v for c, v in scan(txt, tokens).items()
                    if c not in ("gms_citation", "gams_syntax", "unknown_module", "_module_dirs_seen")}
            fails += [f"tokenizer scan differs from per-token search on {f.name}: {fast} vs {slow}"] * (fast != slow)
        # unknown_module: a module directory name that does not exist in the tree is a hit; a real one is not
        um = Path(td) / "um.md"
        um.write_text("Real: 14_yields and modules/80_optimization/ pass. Made up: 32_forestry_made_up, and the path "
                      "modules/99_madeup/realization.gms.\n"
                      "Not module names: s14_nocfg, c56_x, file_15_food, 2026_x, NN_name, <NN>_<name>, 14_yields.md.\n")
        ru = check_file(um, tokens, set())
        unk = sorted(x["token"] for x in ru["classes"].get("unknown_module", []))
        fails += [f"PLANTED: unknown module directories not flagged exactly: {unk}"] * (unk != ["32_forestry_made_up", "99_madeup"])
        fails += ["a real module directory (14_yields, 80_optimization) must pass"] * any(
            t in unk for t in ("14_yields", "80_optimization"))
        fails += [f"module-directory coverage miscounted: {ru['module_dirs_checked']}, {ru['module_dirs_unknown']}"] * (
            ru["module_dirs_checked"] != 4 or ru["module_dirs_unknown"] != 2)
        # path names run over hyphens; bare names end at one; file names and other modules' numbers are not
        # module mentions (tokens with a 10_land and a 32_forestry, as the real tree has)
        um3 = Path(td) / "um3.md"
        um3.write_text("Paths: modules/99_fake-x/ and 14_yields-x/equations.gms. Prose: the 32_forestri-specific "
                       "costs, the 34_urbn module, 34_urban-level data, 32_forestry_made_up.\n"
                       "Not module mentions: 10_years of data, see 01_introduction.md and 14_yields.gms, "
                       "32_forestry. But a path is always checked: modules/10_yearly/.\n")
        tk3 = dict(tokens, module=set(tokens["module"]) | {"10_land", "32_forestry"})
        ru3 = check_file(um3, tk3, set())
        unk3 = sorted(x["token"] for x in ru3["classes"].get("unknown_module", []))
        fails += [f"PLANTED: hyphenated and misspelled module names not flagged exactly: {unk3}"] * (
            unk3 != ["10_yearly", "14_yields-x", "32_forestri", "32_forestry_made_up", "34_urbn", "99_fake-x"])
        fails += [f"module-name mentions miscounted in um3: {ru3['module_dirs_checked']}"] * (ru3["module_dirs_checked"] != 8)
        # a real module's name under another number is a wrong number, flagged; a real module and
        # a word after another module's number (`10_years`) are not
        um4 = Path(td) / "um4.md"
        um4.write_text("Wrong numbers: the 45_biodiversity module and 35_forestry costs. Right: 44_biodiversity, "
                       "45_climate, 32_forestry, 35_natveg.\nNot module mentions: 10_years of data, 45_climatic.md, "
                       "35_values.\n")
        tk4 = dict(tokens, module=set(tokens["module"]) | {"10_land", "32_forestry", "35_natveg", "44_biodiversity",
                                                           "45_climate"})
        ru4 = check_file(um4, tk4, set())
        unk4 = sorted(x["token"] for x in ru4["classes"].get("unknown_module", []))
        fails += [f"PLANTED: a module name under another module's number not flagged exactly: {unk4}"] * (
            unk4 != ["35_forestry", "45_biodiversity"])
        fails += [f"module-name mentions miscounted in um4: {ru4['module_dirs_checked']}"] * (ru4["module_dirs_checked"] != 6)
        ru2 = check_file(um, tokens, {("*", "99_madeup")})
        fails += ["an allowlisted unknown module must count as allowed"] * (ru2["n_allowed"] != 1)
        repo2 = Path(td) / "repo2"; repo2.mkdir()
        (repo2 / "um.md").write_text(um.read_text())
        r5 = run(prod, [Path("um.md"), Path("absent.md")], set(), repo2)
        fails += [f"run() coverage wrong: {r5.get('coverage')}"] * (r5.get("coverage") != {
            "files_scanned": 1, "files_missing": 1, "module_dirs_known": 3,
            "module_dir_names_checked": 4, "module_dir_names_unknown": 2})
        clean = Path(td) / "clean.md"
        clean.write_text("Only mechanism: a cfg key is substituted into input.gms by manipulateConfig.\n")
        fails += ["clean doc flagged"] * (check_file(clean, tokens, set())["n_hits"] != 0)
    # Default scan set comes from the partition (the rules layer), not a hand list.
    try:
        dflt = default_files(REPO)
        fw_only = default_files(REPO, ("framework",))
        fails += ["partition default is empty"] * (not dflt)
        fails += ["default scan set must contain every partition framework file"] * (not set(fw_only) <= set(dflt))
        missing = [f for f in dflt if not (REPO / f).is_file()]
        fails += [f"default scan set names files that do not exist: {missing[:5]}"] * bool(missing)
        rules_layer = ["AGENT.md"] + sorted(p.relative_to(REPO).as_posix()
                                            for d in ("commands", "rules") for p in (REPO / d).glob("*.md"))
        for f in rules_layer:
            fails += [f"regression: {f} (the rules layer) must be scanned"] * (f not in dflt)
        fails += ["regression: the rules layer must include the command and rule files"] * (len(rules_layer) < 3)
        sys.path.insert(0, str(HERE.parent))
        import partition  # noqa: E402
        bad_layers = {r["file"]: r["layer"] for r in partition.build(REPO)["rows"]
                      if r["file"] in set(dflt) and r["layer"] not in DEFAULT_LAYERS}
        fails += [f"default scan set contains files outside the rules layer: {bad_layers}"] * bool(bad_layers)
        print(f"  partition default: {len(dflt)} files ({len(fw_only)} framework); rules layer on disk: {len(rules_layer)}")
    except Exception as e:  # pragma: no cover - the partition tool is a sibling in this repo
        fails.append(f"default_files() failed: {e}")
    for f in fails:
        print("FAIL:", f)
    print(f"selftest: {'PASS' if not fails else 'FAIL'} ({len(fails)} failure(s))")
    return 1 if fails else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--products", type=Path, help="dir with the generated *.json products")
    ap.add_argument("--files", nargs="*", help="framework-tagged files (repo-relative); default = the partition's "
                    "rules-layer layers (--layers)")
    ap.add_argument("--list", type=Path, help="file with one repo-relative path per line")
    ap.add_argument("--layers", default=",".join(DEFAULT_LAYERS),
                    help="partition layers that form the default scan set (comma-separated; default framework,split)")
    ap.add_argument("--allowlist", type=Path, help="lines: <file or *> <token>")
    ap.add_argument("--json", type=Path)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.products:
        ap.error("--products required")
    files = [Path(x) for x in a.files] if a.files else \
        ([Path(x.strip()) for x in a.list.read_text().splitlines() if x.strip()] if a.list
         else [Path(x) for x in default_files(REPO, tuple(s.strip() for s in a.layers.split(",") if s.strip()))])
    rep = run(a.products, files, load_allowlist(a.allowlist), REPO)
    print_report(rep)
    if a.json:
        a.json.write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    return 1 if rep["total_hits"] else 0


if __name__ == "__main__":
    sys.exit(main())
