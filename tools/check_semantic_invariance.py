#!/usr/bin/env python3
"""check_semantic_invariance.py - did a prose rewrite change form but not meaning?

    python3 magpie-agent/tools/check_semantic_invariance.py --git-diff REF PATH [PATH ...] [--strict] [--magpie-root DIR]
    python3 magpie-agent/tools/check_semantic_invariance.py --before OLD.md --after NEW.md [--strict] [--magpie-root DIR]
    python3 magpie-agent/tools/check_semantic_invariance.py --self-test

Use it on trims and rewrites of the hand-written prose: `AGENT.md`, `rules/*.md`, `commands/*.md`, for
example `--git-diff HEAD rules/gams_magpie_conventions.md` before committing a rewrite of that file.
`--git-diff` compares each PATH as it was at REF with the file in the working tree.

The gate is deterministic, not a second reader: form may move, meaning may not. Four invariants are
compared as MULTISETS between the text before and after:

  (a) GAMS identifiers   vm_/pm_/fm_/im_/pcm_/sm_/cm_/ov_/s_ and module-scoped v14_/q70_/s32_/ov13_/oq10_/...
                         tokens
  (b) numeric literals   every number outside a citation
  (c) code-fence bodies  verbatim and in order (a .gms citation inside a fence is compared as in (d))
  (d) citations          `file.gms:N` compared as basename:line, and every full-path citation compared
                         verbatim: a full path that is changed (even to another existing file with the
                         same basename and line), dropped or cut back to a bare name is a violation. A
                         bare `file.gms:N` may be upgraded to a full path
                         (`modules/13_tc/exo/declarations.gms:N`) only if that path exists under the
                         MAgPIE root and basename and line are unchanged; each upgrade is listed for
                         review (and blocks under --strict, like any reviewed addition). R citations
                         (`<package>/R/<file>.R:<line>`, with any leading path) are compared verbatim:
                         no upgrade. Citations are masked before (a) and (b) are extracted, so the digits
                         of a path (`13_tc`, `calcLUH2v2.R`) never enter the identifier or number counts.

Three further checks close gaps that the four leave open, because none of the following is an
identifier, a number, a fence or a citation:

  (e) domain signatures  `pm_x(j,kve,w)` rewritten as `pm_x` drops the declared domain
  (f) hedges             `many`, `some`, `e.g.`, `including`, ... : a dropped hedge turns a partial list
                         into a claim of completeness
  (g) entity tokens      module directories (`22_land_conservation`) and realization names read from
                         the MAgPIE tree. A removal is a violation; an addition is listed for review
                         and blocks only under --strict.

A trim that removes content is expected to fail: the report lists every claim the trim dropped, which
is what a reviewer of the trim has to sign off.

The MAgPIE root is the nearest directory at or above the repository's parent that holds `main.gms` and
`modules/` (the same test as gen/pins.py and tools/notes.py), or --magpie-root. Without a tree, a new
full-path .gms citation cannot be verified and is rejected, and (g) knows no realization names; the
report says so.

The checks are token counts: they cannot see a negation or a reordered clause that keeps every token, so a
clean result says that the checked invariants hold, not that the meaning is unchanged. Citations are
compared as multisets, not by position: when a bare citation is upgraded in the same rewrite that
retargets a full path with the same basename and line, the retarget can show only as a REVIEW line,
so read every REVIEW line. Indented (four-space) code blocks are prose to these checks; only fenced
blocks are compared under (c).

Exit 0: the checked invariants hold (reviewed additions only, without --strict). Exit 1: a violation, or a
reviewed addition under --strict. Exit 2: usage error, or a --before/--after file that cannot be read.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[1]
CHECK_NAME = "check_semantic_invariance"


def find_magpie_root(start: Path) -> Path | None:
    for cand in (start, *start.parents):
        if (cand / "main.gms").is_file() and (cand / "modules").is_dir():
            return cand
    return None


# (a) Interface and module-scoped GAMS identifiers. Shape-based, not existence-based: the question is
# "did the token multiset change?", not "is the token real?".
IDENT_RE = re.compile(
    r"\b((?:vm_|pm_|fm_|im_|pcm_|sm_|cm_|ov_|s_|ic\d+_|oq\d+_|ov\d+_|pc\d+_"
    r"|[vpfiscqxo]\d+_)[a-zA-Z][a-zA-Z0-9_]*)"
)

# (d) A .gms citation, optionally with a path, optionally with a line or line range.
CITE_RE = re.compile(r"(?P<path>(?:[\w./-]*/)?)(?P<base>\w+\.gms)(?::(?P<lines>\d+(?:-\d+)?))?")

# (d) An R citation: <package>/R/<file>.R with an optional line or range, behind any leading path
# (`.cache/sources/magpie4/R/reportEmissions.R:40`). Compared verbatim.
R_CITE_RE = re.compile(r"(?<![\w./-])(?:[\w.-]+/)*[A-Za-z][\w.]*/R/[\w.-]+\.R(?::\d+(?:-\d+)?)?(?![\w/])")

# (c) Fenced code blocks. Group 1 = body.
FENCE_RE = re.compile(r"^```[^\n]*\n(.*?)^```", re.M | re.S)

# (b) Numeric literals not glued to a word character. The trailing guard is (?!\w), not (?![\w.]), so a
# number that ends a sentence ("Module 10.") is still seen; the greedy \d+(?:\.\d+)? captures "1.5" whole.
NUM_RE = re.compile(r"(?<![\w.])\d+(?:\.\d+)?(?!\w)")

# A citation path that is a placeholder, not a claim about a real file (`modules/NN_xxx/realization/
# file.gms:123`, `<module>/...`, `modules/*/...`). It cannot resolve and is not required to.
PLACEHOLDER_CITE_RE = re.compile(r"NN_|_xxx|/xxx|<|>|\*|\?|\bN+_|/realization/|/REAL/|\bfile\.gms", re.I)

# (e) Domain signatures: (identifier, domain) pairs; a bare mention pairs with "".
IDENT_DOMAIN_RE = re.compile(IDENT_RE.pattern + r"(\([^()\n]{0,120}?\))?")

# (f) Hedges and quantifiers.
HEDGE_RE = re.compile(
    r"\b(many|several|some|various|numerous|multiple|most|often|typically"
    r"|usually|generally|primarily|mainly|mostly|largely|including|includes"
    r"|such as|among others|e\.g\.|etc\.|at least|roughly|approximately"
    r"|about|indirectly|transitive|transitively|partially|effectively)\b",
    re.I,
)

# (g) Module-directory tokens in prose ("22_land_conservation" has no identifier and no number that NUM_RE
# sees, because of its (?!\w) guard).
MODDIR_RE = re.compile(r"(?<![\w/.])(\d{1,2}_[a-z][a-z0-9_]*)")

MASK = " \x00CITE\x00 "


def realization_names(root: Path | None) -> set[str]:
    """Realization directory names under <root>/modules/. Only names with a digit or an underscore count:
    `static`, `default`, `exo` are real realizations but also ordinary words."""
    out: set[str] = set()
    mod_root = root / "modules" if root else None
    if not mod_root or not mod_root.is_dir():
        return out
    for mod in mod_root.iterdir():
        if not mod.is_dir():
            continue
        for real in mod.iterdir():
            n = real.name
            if real.is_dir() and n != "input" and ("_" in n or any(c.isdigit() for c in n)):
                out.add(n)
    return out


def canon_cite(m: re.Match) -> str:
    """Canonical form of a .gms citation: 'basename:lines' (path dropped)."""
    lines = m.group("lines") or ""
    return f"{m.group('base')}:{lines}" if lines else m.group("base")


def extract_fences(text: str) -> tuple[list[str], str]:
    """(ordered fence bodies, text without fences). A .gms citation inside a fence is canonicalised, so the
    bare-to-full upgrade is allowed there too; everything else in a fence must stay byte-identical."""
    bodies = [CITE_RE.sub(canon_cite, m.group(1)) for m in FENCE_RE.finditer(text)]
    return bodies, FENCE_RE.sub("\n", text)


def extract_r_cites(text: str) -> tuple[list[str], str]:
    found: list[str] = []

    def _mask(m: re.Match) -> str:
        found.append(m.group(0))
        return MASK

    return found, R_CITE_RE.sub(_mask, text)


def extract_cites(text: str) -> tuple[list[tuple[str, str]], str]:
    """([(canonical, full match)], text with .gms citations masked)."""
    found: list[tuple[str, str]] = []

    def _mask(m: re.Match) -> str:
        found.append((canon_cite(m), m.group(0)))
        return MASK

    return found, CITE_RE.sub(_mask, text)


def cite_path_ok(full: str, root: Path | None) -> bool:
    """A bare citation needs no resolution; a placeholder path is not a claim; a full path must be a file
    under the MAgPIE root. Without a root a full path cannot be verified and is not ok."""
    path_part = full.split(":")[0]
    if "/" not in path_part:
        return True
    if PLACEHOLDER_CITE_RE.search(path_part):
        return True
    return bool(root) and (root / path_part).is_file()


def profile(text: str, reals: set[str]) -> dict:
    fences, rest = extract_fences(text)
    r_cites, rest = extract_r_cites(rest)
    cites, masked = extract_cites(rest)
    # raw .gms citations inside fences too, so a full path introduced in a fence is still checked on disk
    fence_raw = [m.group(0) for b in FENCE_RE.findall(text) for m in CITE_RE.finditer(b)]
    return {
        "fences": fences,
        "idents": Counter(IDENT_RE.findall(masked)),
        "nums": Counter(NUM_RE.findall(masked)),
        "cites": Counter(c for c, _ in cites),
        "cite_raw": [full for _, full in cites] + fence_raw,
        "gms_raw": Counter([full for _, full in cites] + fence_raw),
        "r_cites": Counter(r_cites),
        "domains": Counter((m.group(1), m.group(2) or "") for m in IDENT_DOMAIN_RE.finditer(masked)),
        "hedges": Counter(h.lower() for h in HEDGE_RE.findall(masked)),
        "entities": Counter(MODDIR_RE.findall(masked)) + Counter(w for w in re.findall(r"[\w.]+", masked) if w in reals),
    }


def _split_gms(raw: Counter) -> tuple[Counter, Counter]:
    """(full-path citations, bare citations), each a multiset of the raw text."""
    full: Counter = Counter()
    bare: Counter = Counter()
    for cite, n in raw.items():
        m = CITE_RE.fullmatch(cite)
        (full if m and m.group("path") else bare)[cite] += n
    return full, bare


def _canon_text(cite: str) -> str:
    m = CITE_RE.fullmatch(cite)
    return canon_cite(m) if m else cite


def _counter_delta(before: Counter, after: Counter) -> list[str]:
    out = []
    for tok, n in sorted((after - before).items()):
        out.append(f"    + {tok}" + (f" (x{n})" if n > 1 else ""))
    for tok, n in sorted((before - after).items()):
        out.append(f"    - {tok}" + (f" (x{n})" if n > 1 else ""))
    return out


def compare(before_text: str, after_text: str, root: Path | None, label: str = "",
            review: list[str] | None = None) -> list[str]:
    """Violations (empty list = invariance holds). `review` collects additions that are not violations but
    must be signed off (and block under --strict)."""
    reals = realization_names(root)
    b, a = profile(before_text, reals), profile(after_text, reals)
    v: list[str] = []
    review = review if review is not None else []

    if b["idents"] != a["idents"]:
        v.append("IDENTIFIERS changed:")
        v.extend(_counter_delta(b["idents"], a["idents"]))
    if b["nums"] != a["nums"]:
        v.append("NUMERALS changed:")
        v.extend(_counter_delta(b["nums"], a["nums"]))
    if b["fences"] != a["fences"]:
        if len(b["fences"]) != len(a["fences"]):
            v.append(f"CODE FENCES changed: {len(b['fences'])} before, {len(a['fences'])} after")
        else:
            for i, (fb, fa) in enumerate(zip(b["fences"], a["fences"])):
                if fb != fa:
                    v.append(f"CODE FENCE #{i + 1} body edited:")
                    v.append(f"    - {fb.strip()[:120]!r}")
                    v.append(f"    + {fa.strip()[:120]!r}")
    # (e) only pairs whose DOMAIN changed for identifiers whose counts did not, so this does not restate (a)
    if b["domains"] != a["domains"] and b["idents"] == a["idents"]:
        lost = [f"{i}{d}" for (i, d), _ in (b["domains"] - a["domains"]).items() if d]
        gained = [f"{i}{d}" for (i, d), _ in (a["domains"] - b["domains"]).items() if d]
        if lost or gained:
            v.append("DOMAIN SIGNATURES changed:")
            v.extend(f"    - {x}" for x in sorted(lost))
            v.extend(f"    + {x}" for x in sorted(gained))
    if b["hedges"] != a["hedges"]:
        v.append("HEDGES/QUANTIFIERS changed (a dropped hedge flattens a claim):")
        v.extend(_counter_delta(b["hedges"], a["hedges"]))
    ent_removed = b["entities"] - a["entities"]
    ent_added = a["entities"] - b["entities"]
    if ent_removed:
        v.append("MODULE-DIR / REALIZATION tokens REMOVED (claim dropped):")
        v.extend(f"    - {t}" + (f" (x{n})" if n > 1 else "") for t, n in sorted(ent_removed.items()))
    if ent_added:
        review.append("MODULE-DIR / REALIZATION tokens ADDED (verify each is correct):")
        review.extend(f"    + {t}" + (f" (x{n})" if n > 1 else "") for t, n in sorted(ent_added.items()))
    if b["cites"] != a["cites"]:
        v.append("CITATIONS changed (canonical basename:line form):")
        v.extend(_counter_delta(b["cites"], a["cites"]))
    # (d) full paths verbatim: only a bare -> full upgrade (same basename and line, path on disk) may add one
    b_full, b_bare = _split_gms(b["gms_raw"])
    a_full, a_bare = _split_gms(a["gms_raw"])
    pool = b_bare - a_bare            # bare citations that left; each may explain one upgrade
    gone = b_full - a_full
    unexplained: list[str] = []
    upgrades: list[str] = []
    for cite, n in sorted((a_full - b_full).items()):
        canon = _canon_text(cite)
        for _ in range(n):
            if pool[canon] > 0 and cite_path_ok(cite, root):
                pool[canon] -= 1
                upgrades.append(f"    + {canon} -> {cite}"
                                + (" (placeholder path, not a claim)" if PLACEHOLDER_CITE_RE.search(cite.split(":")[0]) else ""))
            else:
                unexplained.append(cite)
    if gone or unexplained:
        v.append("CITATION full paths changed (compared verbatim; only a bare -> full upgrade is allowed):")
        v.extend(f"    - {t}" + (f" (x{n})" if n > 1 else "") for t, n in sorted(gone.items()))
        v.extend(f"    + {t}" for t in unexplained)
    if upgrades:
        review.append("CITATION upgrades, bare -> full path (basename and line unchanged, path exists; verify each):")
        review.extend(upgrades)
    for p in [p for p in a["cite_raw"] if p not in b["cite_raw"]]:
        if not cite_path_ok(p, root):
            why = "does not resolve under the MAgPIE root" if root else "cannot be verified: no MAgPIE tree (pass --magpie-root)"
            v.append(f"CITATION path {why}: {p}")
    if b["r_cites"] != a["r_cites"]:
        v.append("R CITATIONS changed (compared verbatim):")
        v.extend(_counter_delta(b["r_cites"], a["r_cites"]))
    return [f"{label}: {s}" if label and not s.startswith("    ") else s for s in v]


# --------------------------------------------------------------------------- self-test

_BEFORE = """\
# Module 13 (tc)

Module 13 provides `vm_tau` to Module 14 and receives `pm_land_start` from
Module 10. The calibration runs over 140 iterations.

See declarations.gms:9 for the declaration.

```gams
q13_tech_cost(i2) .. vm_tech_cost(i2) =e= sum(kcr, p13_cost(i2,kcr));
```
"""

_FENCED = (
    "# Module 13 (tc)\n\n"
    "```gams\n"
    "* see declarations.gms:9\n"
    "q13_tech_cost(i2) .. vm_tech_cost(i2) =e= 140;\n"
    "```\n"
)

_R_BEFORE = "The input is computed in mrland/R/calcLUH2v2.R:45 and reported by magpie4/R/reportLandUse.R:12-30.\n"


def _self_test_cases() -> list[tuple[str, str, str, str | None, str]]:
    """(name, before, after, expected arm, root kind). The expected arm is a phrase one violation must
    contain (so each positive control proves the arm it is meant for), or None for a clean control that
    must pass. Root kind: 'fake' (a temporary MAgPIE root) or 'none'."""
    B = _BEFORE
    c: list[tuple[str, str, str, str | None, str]] = []
    # positive controls: a rewrite that silently changes meaning
    c.append(("identifier swapped (vm_tau -> vm_tau_hist)", B, B.replace("`vm_tau`", "`vm_tau_hist`"), "IDENTIFIERS", "fake"))
    c.append(("identifier dropped (claim omitted)", B, B.replace(" and receives `pm_land_start` from\nModule 10", ""), "IDENTIFIERS", "fake"))
    c.append(("numeral edited (140 -> 141 iterations)", B, B.replace("140 iterations", "141 iterations"), "NUMERALS", "fake"))
    c.append(("code fence body edited (=e= -> =g=)", B, B.replace("=e= sum(kcr", "=g= sum(kcr"), "CODE FENCE #1 body", "fake"))
    c.append(("code fence deleted", B, FENCE_RE.sub("", B), "CODE FENCES changed: 1 before, 0 after", "fake"))
    c.append(("citation line changed (:9 -> :19)", B, B.replace("declarations.gms:9", "declarations.gms:19"), "CITATIONS changed", "fake"))
    c.append(("citation upgraded to a path that does not exist", B,
              B.replace("declarations.gms:9", "modules/13_tc/no_such_realization/declarations.gms:9"), "does not resolve", "fake"))
    c.append(("module number changed in prose (Module 10 -> Module 11)", B, B.replace("from\nModule 10", "from\nModule 11"), "NUMERALS", "fake"))
    # clean controls: a change of form only
    c.append(("pure reflow and heading change", B,
              B.replace("# Module 13 (tc)", "# Module 13: Technological Change (`tc`)")
               .replace("to Module 14 and receives", "to Module 14\nand receives"), None, "fake"))
    c.append(("prose moved into a table", B, """\
# Module 13 (tc)

Module 13 exchanges:

| Module | Variable | Direction |
|---|---|---|
| Module 14 | `vm_tau` | provides |
| Module 10 | `pm_land_start` | receives |

The calibration runs over 140 iterations.

See declarations.gms:9 for the declaration.

```gams
q13_tech_cost(i2) .. vm_tech_cost(i2) =e= sum(kcr, p13_cost(i2,kcr));
```
""", None, "fake"))
    c.append(("bare citation upgraded to a full path that exists", B,
              B.replace("declarations.gms:9", "modules/13_tc/exo/declarations.gms:9"), None, "fake"))
    c.append(("the same upgrade without a MAgPIE tree cannot be verified", B,
              B.replace("declarations.gms:9", "modules/13_tc/exo/declarations.gms:9"), "cannot be verified", "none"))
    # citations inside fences: canonicalised, but the rest of the fence stays immutable
    F = _FENCED
    c.append(("fence: bare citation -> full path that exists", F,
              F.replace("declarations.gms:9", "modules/13_tc/exo/declarations.gms:9"), None, "fake"))
    c.append(("fence: placeholder citation path (NN_xxx) introduced", F,
              F.replace("declarations.gms:9", "modules/NN_xxx/realization/declarations.gms:9"), None, "fake"))
    c.append(("fence: citation line changed (:9 -> :19)", F, F.replace("declarations.gms:9", "declarations.gms:19"), "CODE FENCE #1 body", "fake"))
    c.append(("fence: citation -> real-looking path that does not exist", F,
              F.replace("declarations.gms:9", "modules/13_tc/no_such_real/declarations.gms:9"), "does not resolve", "fake"))
    c.append(("fence: body still immutable around a citation (=e= -> =g=)", F, F.replace("=e= 140", "=g= 140"), "CODE FENCE #1 body", "fake"))
    # R citations: verbatim, no upgrade; masked before numbers are counted
    R = _R_BEFORE
    c.append(("R citation line changed (:45 -> :46)", R, R.replace("calcLUH2v2.R:45", "calcLUH2v2.R:46"), "R CITATIONS", "fake"))
    c.append(("R citation given a leading path (no upgrade rule for R)", R,
              R.replace("mrland/R/calcLUH2v2.R:45", ".cache/sources/mrland/R/calcLUH2v2.R:45"), "R CITATIONS", "fake"))
    c.append(("R citation dropped", R, R.replace(" and reported by magpie4/R/reportLandUse.R:12-30", ""), "R CITATIONS", "fake"))
    c.append(("R citations kept, prose reworded", R,
              "mrland/R/calcLUH2v2.R:45 computes the input; magpie4/R/reportLandUse.R:12-30 reports it.\n", None, "fake"))
    # (e)-(g), first as regressions of a real rewrite pass (a form change that dropped meaning), then each
    # arm alone, so that no other arm can catch the case in its place
    c.append(("regression: domain signature (j,kve,w) stripped while prose became a table",
              "**pm_yields_semi_calib(j,kve,w)** - 1995 calibrated yields (tDM/ha/yr)\n",
              "**Tertiary Output:** 1995 calibrated yields (tDM/ha/yr)\n\n| M 17 | `pm_yields_semi_calib` | sole consumer |\n",
              "NUMERALS", "fake"))
    c.append(("domain signature stripped, nothing else changed",
              "`pm_yields_semi_calib(j,kve,w)` holds calibrated yields.\n",
              "`pm_yields_semi_calib` holds calibrated yields.\n", "DOMAIN SIGNATURES", "fake"))
    c.append(("regression: hedge 'many' dropped while prose became a table",
              "Shared input table `fm_attributes` is read by many modules (18_residues, 20_processing) for conversion.\n",
              "| Module | Variable |\n|---|---|\n| 18_residues | `fm_attributes` |\n| 20_processing | `fm_attributes` |\n",
              "HEDGES", "fake"))
    c.append(("hedge dropped, nothing else changed",
              "`fm_attributes` is read by many modules.\n", "`fm_attributes` is read by the modules.\n", "HEDGES", "fake"))
    c.append(("realization token added (review, not reject)",
              "Module 17 is the sole consumer of `pm_yields_semi_calib`.\n",
              "Module 17 is the sole consumer of `pm_yields_semi_calib` (realization `flexreg_apr16`).\n", None, "fake"))
    c.append(("module-directory token removed (claim dropped)",
              "Handled by `22_land_conservation` during presolve.\n", "Handled during presolve.\n", "REMOVED", "fake"))
    c.append(("realization token removed (read from the tree)",
              "Only `flexreg_apr16` sets this.\n", "Only one realization sets this.\n", "REMOVED", "fake"))
    # full-path citations are compared verbatim: a retarget to another existing file is rejected
    BF = B.replace("declarations.gms:9", "modules/13_tc/exo/declarations.gms:9")
    c.append(("full path retargeted to another existing file, same basename and line", BF,
              BF.replace("modules/13_tc/exo/", "modules/14_yields/static/"), "CITATION full paths changed", "fake"))
    c.append(("full path cut back to a bare citation", BF, B, "CITATION full paths changed", "fake"))
    c.append(("full path dropped with its sentence", BF, BF.replace("See modules/13_tc/exo/declarations.gms:9 for the declaration.\n", ""),
              "CITATION full paths changed", "fake"))
    c.append(("full path kept, prose reworded", BF, BF.replace("for the declaration", "where it is declared"), None, "fake"))
    FF = F.replace("declarations.gms:9", "modules/13_tc/exo/declarations.gms:9")
    c.append(("fence: full path retargeted to another existing file", FF,
              FF.replace("modules/13_tc/exo/", "modules/14_yields/static/"), "CITATION full paths changed", "fake"))
    # new identifier families: ov_ and s_ (both in the tree: ov_land, s_use_gdx)
    c.append(("ov_ identifier swapped", "Reported as `ov_land`.\n", "Reported as `ov_area`.\n", "IDENTIFIERS", "fake"))
    c.append(("s_ scalar dropped", "Set by `s_use_gdx` and `s12_hist_interest_lic`.\n", "Set by `s12_hist_interest_lic`.\n",
              "IDENTIFIERS", "fake"))
    c.append(("oq/ov module-scoped identifiers swapped", "See `oq10_land_area` and `ov13_tau_consv`.\n",
              "See `oq10_landdiff` and `ov13_cost_tc`.\n", "IDENTIFIERS", "fake"))
    return c


def _self_test_root(td: Path) -> Path:
    root = td / "magpie"
    (root / "modules" / "13_tc" / "exo").mkdir(parents=True)
    (root / "modules" / "13_tc" / "exo" / "declarations.gms").write_text("* fixture\n")
    # the same basename in another module, so a retargeted full path resolves on disk (`static`: no digit or
    # underscore, so it is not read as a realization name)
    (root / "modules" / "14_yields" / "static").mkdir(parents=True)
    (root / "modules" / "14_yields" / "static" / "declarations.gms").write_text("* fixture\n")
    (root / "modules" / "17_production" / "flexreg_apr16").mkdir(parents=True)
    (root / "modules" / "17_production" / "input").mkdir(parents=True)
    (root / "modules" / "21_trade" / "selfsuff_reduced").mkdir(parents=True)
    (root / "modules" / "21_trade" / "module_2.gms").write_text("* a file, not a realization\n")
    (root / "main.gms").write_text("* fixture\n")
    return root


def self_test() -> int:
    """Positive controls must REJECT, clean controls must ACCEPT. No MAgPIE tree is needed: cases that
    resolve paths or read realization names use a temporary fake root."""
    fails: list[str] = []
    checks = skipped = 0
    with tempfile.TemporaryDirectory() as td:
        root = _self_test_root(Path(td))
        cases = _self_test_cases()
        for name, before, after, arm, kind in cases:
            checks += 1
            violations = compare(before, after, root if kind == "fake" else None, label="rules/x.md")
            ok = (not violations) if arm is None else any(arm in x for x in violations)
            tag = "clean" if arm is None else "positive"
            print(f"  {'ok  ' if ok else 'FAIL'} [{tag}] {name}" + (f"  -> {arm}" if ok and arm else ""))
            if not ok:
                fails.append(name)
                for line in violations:
                    print(f"         {line}")

        def check(name: str, ok: bool) -> None:
            nonlocal checks
            checks += 1
            print(f"  {'ok  ' if ok else 'FAIL'} {name}")
            if not ok:
                fails.append(name)

        # a bare -> full upgrade is accepted and listed for review, in prose and in a fence
        rev_up: list[str] = []
        viol_up = compare(_BEFORE, _BEFORE.replace("declarations.gms:9", "modules/13_tc/exo/declarations.gms:9"), root, review=rev_up)
        check("a bare -> full upgrade is not a violation and is listed for review",
              not viol_up and "    + declarations.gms:9 -> modules/13_tc/exo/declarations.gms:9" in rev_up)
        rev_upf: list[str] = []
        viol_upf = compare(_FENCED, _FENCED.replace("declarations.gms:9", "modules/13_tc/exo/declarations.gms:9"), root, review=rev_upf)
        check("a bare -> full upgrade inside a fence is listed too",
              not viol_upf and any("modules/13_tc/exo/declarations.gms:9" in r for r in rev_upf))
        rev_ret: list[str] = []
        BFx = _BEFORE.replace("declarations.gms:9", "modules/13_tc/exo/declarations.gms:9")
        compare(BFx, BFx.replace("modules/13_tc/exo/", "modules/14_yields/static/"), root, review=rev_ret)
        check("a retarget is never routed to review as an upgrade", not any("->" in r for r in rev_ret))
        # an addition routes to review, never to silence
        rev: list[str] = []
        viol = compare("Module 17 is the sole consumer.\n", "Module 17 (`flexreg_apr16`) is the sole consumer.\n", root, review=rev)
        check("an added realization token is not a violation but is listed for review",
              not viol and any("flexreg_apr16" in r for r in rev))
        # realization names come from the tree: digits/underscores only, `input` excluded
        check("realization names read from the fake tree: digit or underscore, directories only; `exo` and `input` left out",
              realization_names(root) == {"flexreg_apr16", "selfsuff_reduced"})
        check("no tree, no realization names", realization_names(None) == set())
        # masking: digits and identifier shapes inside citations never reach (a) or (b)
        p = profile("see mrfoo/R/v14_helper.R:3 and modules/13_tc/exo/declarations.gms:9 and calcLUH2v2.R\n", set())
        check("an R citation is masked before identifiers and numbers are counted",
              not p["idents"] and not p["nums"] and list(p["r_cites"]) == ["mrfoo/R/v14_helper.R:3"])
        check("a .gms citation's path digits are masked", p["cites"] == Counter({"declarations.gms:9": 1}))
        check("a bare R file name without /R/ is not an R citation", "calcLUH2v2.R" not in p["r_cites"])
        p2 = profile("Run 7 steps over 1.5 ha in module 10.\n", set())
        check("numbers are counted, including one that ends a sentence", p2["nums"] == Counter({"7": 1, "1.5": 1, "10": 1}))
        check("a full path under the fake root resolves; a missing one does not; a placeholder passes",
              cite_path_ok("modules/13_tc/exo/declarations.gms:9", root)
              and not cite_path_ok("modules/13_tc/nope/declarations.gms:9", root)
              and cite_path_ok("modules/NN_xxx/realization/declarations.gms:9", None)
              and cite_path_ok("declarations.gms:9", None))
        half = Path(td) / "half"
        half.mkdir()
        (half / "main.gms").write_text("* no modules/ beside it\n")
        check("find_magpie_root finds the fake root from below; not a main.gms without modules/, not an unrelated directory",
              find_magpie_root(root / "modules" / "13_tc") == root and find_magpie_root(half) is None
              and find_magpie_root(Path(td) / "elsewhere") is None)
        # report shape: findings carry the label, detail lines do not; repeats are counted
        v = compare("Values 5 and 5 with `pm_x(j)` and `pm_y(i)`.\n", "Values with `pm_x(j)`.\n", root, label="rules/x.md")
        check("a finding starts with the label, its detail lines are indented without it",
              v[:1] == ["rules/x.md: IDENTIFIERS changed:"] and "    - pm_y" in v)
        check("a repeated token is shown once with its count, removed or added",
              "    - 5 (x2)" in v and "    + 5 (x2)" in compare("Values.\n", "Values 5 and 5.\n", root))
        check("an identifier change is not restated as a domain change", not any("DOMAIN" in x for x in v))
        rv2: list[str] = []
        v2 = compare("By `22_land_conservation` and `22_land_conservation`.\n", "By the module.\n", root)
        compare("By the module.\n", "By `22_land_conservation` and `22_land_conservation`.\n", root, review=rv2)
        check("repeated entity tokens are counted in removals and in reviewed additions",
              "    - 22_land_conservation (x2)" in v2 and "    + 22_land_conservation (x2)" in rv2)
        # the command line, end to end, through --before/--after
        b, a, a2 = Path(td) / "b.md", Path(td) / "a.md", Path(td) / "a2.md"
        b.write_text(_BEFORE)
        a.write_text(_BEFORE.replace("140 iterations", "141 iterations"))
        a2.write_text(_BEFORE.replace("to Module 14 and receives", "to Module 14\nand receives"))
        rv = Path(td) / "rv.md"
        rv.write_text(_BEFORE + "\nThe realization `flexreg_apr16` is not involved.\n")
        base = [sys.executable, str(HERE), "--magpie-root", str(root), "--before", str(b), "--after"]

        def rc(*extra: str) -> int:
            return subprocess.run(base + list(extra), capture_output=True, text=True).returncode

        out = subprocess.run(base + [str(a)], capture_output=True, text=True).stdout
        check("CLI: a meaning change exits 1 and counts one finding, not its detail lines",
              rc(str(a)) == 1 and "1 violation(s) in 1 file(s)" in out)
        missing = subprocess.run([sys.executable, str(HERE), "--before", str(Path(td) / "no_such.md"), "--after", str(a)],
                                 capture_output=True, text=True)
        check("CLI: a missing --before file exits 2 with a message, not a traceback",
              missing.returncode == 2 and "cannot read" in missing.stderr and "Traceback" not in missing.stderr)
        check("CLI: --before without --after is a usage error",
              subprocess.run([sys.executable, str(HERE), "--before", str(b)], capture_output=True).returncode == 2)
        check("CLI: a form change exits 0", rc(str(a2)) == 0)
        check("CLI: a reviewed addition exits 0, and 1 under --strict", rc(str(rv)) == 0 and rc(str(rv), "--strict") == 1)
        # --git-diff, in a throwaway git repository (skipped, with a printed line, where git is absent)
        g = Path(td) / "g"
        (g / "rules").mkdir(parents=True)
        (g / "rules" / "r.md").write_text(_BEFORE)
        gq = ["-c", "user.name=selftest", "-c", "user.email=selftest@example.invalid", "-c", "commit.gpgsign=false"]
        try:
            for cmd in (["init", "-q"], ["add", "rules/r.md"], ["commit", "-q", "-m", "fixture"]):
                subprocess.run(["git", "-C", str(g), *gq, *cmd], check=True, capture_output=True)
            have_git = True
        except (OSError, subprocess.CalledProcessError):
            have_git = False
        if not have_git:
            print("  SKIP 5 --git-diff checks: git is not available")
            skipped += 5
        else:
            gd = [sys.executable, str(HERE), "--magpie-root", str(root), "--repo", str(g), "--git-diff"]

            def grc(*extra: str) -> int:
                return subprocess.run(gd + list(extra), capture_output=True, text=True).returncode

            check("--git-diff: an unchanged file exits 0", grc("HEAD", "rules/r.md") == 0)
            (g / "rules" / "r.md").write_text(_BEFORE.replace("140 iterations", "141 iterations"))
            check("--git-diff: a meaning change against REF exits 1", grc("HEAD", "rules/r.md") == 1)
            check("--git-diff: REF alone, without a path, is a usage error", grc("HEAD") == 2)
            check("--git-diff: a path missing from the working tree is an error", grc("HEAD", "rules/none.md") == 2)
            check("--git-diff: a REF that does not exist is an error", grc("no-such-ref", "rules/r.md") == 2)
    print(f"selftest: {'PASS' if not fails else 'FAIL'} ({len(fails)} failure(s) / {checks} checks"
          + (f", {skipped} skipped)" if skipped else ")"))
    return 1 if fails else 0


# --------------------------------------------------------------------------- command line

def _git_show(repo: Path, ref: str, path: str) -> str | None:
    r = subprocess.run(["git", "-C", str(repo), "show", f"{ref}:{path}"], capture_output=True, text=True)
    if r.returncode != 0:
        print(f"ERROR: cannot read {path} at {ref}: {r.stderr.strip()}", file=sys.stderr)
        return None
    return r.stdout


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--git-diff", nargs="+", metavar=("REF", "PATH"), help="REF then repository-relative paths")
    ap.add_argument("--before", type=Path)
    ap.add_argument("--after", type=Path)
    ap.add_argument("--strict", action="store_true", help="reviewed additions block (exit 1)")
    ap.add_argument("--magpie-root", type=Path, help="MAgPIE checkout (default: found at or above the repository's parent)")
    ap.add_argument("--repo", type=Path, default=REPO, help="git repository that --git-diff reads (default: this one)")
    a = ap.parse_args()
    if a.self_test:
        return self_test()

    pairs: list[tuple[str, str, str]] = []
    if a.git_diff:
        if len(a.git_diff) < 2:
            print("usage: --git-diff REF PATH [PATH ...]", file=sys.stderr)
            return 2
        ref, paths = a.git_diff[0], a.git_diff[1:]
        for p in paths:
            after_path = a.repo / p
            if not after_path.is_file():
                print(f"ERROR: missing working-tree file: {p}", file=sys.stderr)
                return 2
            before = _git_show(a.repo, ref, p)
            if before is None:
                return 2
            try:
                pairs.append((p, before, after_path.read_text(encoding="utf-8")))
            except (OSError, UnicodeDecodeError) as e:
                print(f"ERROR: cannot read {p}: {e}", file=sys.stderr)
                return 2
    elif a.before and a.after:
        texts = []
        for f in (a.before, a.after):
            try:
                texts.append(f.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError) as e:
                print(f"ERROR: cannot read {f}: {getattr(e, 'strerror', None) or e}", file=sys.stderr)
                return 2
        pairs.append((a.after.name, texts[0], texts[1]))
    else:
        ap.print_usage(sys.stderr)
        return 2

    root = a.magpie_root.resolve() if a.magpie_root else find_magpie_root(REPO.parent)
    if a.magpie_root and not (root / "main.gms").is_file():
        print(f"ERROR: --magpie-root has no main.gms: {a.magpie_root}", file=sys.stderr)
        return 2
    reals = realization_names(root)
    print(f"{CHECK_NAME}: MAgPIE tree {'found' if root else 'NOT found'}; {len(reals)} realization names known"
          + ("" if root else " (new full-path .gms citations will be rejected as unverifiable)"))
    total = total_review = 0
    for label, before, after in pairs:
        reviews: list[str] = []
        violations = compare(before, after, root, label=label, review=reviews)
        p = profile(before, reals)
        cov = (f"{len(p['idents'])} idents / {sum(p['nums'].values())} numerals / {len(p['fences'])} fences / "
               f"{sum(p['cites'].values())} gms cites / {sum(p['r_cites'].values())} R cites")
        if violations:
            total += sum(1 for x in violations if not x.startswith("    "))   # findings, not their detail lines
            print(f"\nREJECT  {label}   [{cov}]")
            for line in violations:
                print(f"  {line}")
            for line in reviews:
                print(f"  (also, pending review) {line}")
        elif reviews:
            total_review += 1
            print(f"\nREVIEW  {label}   [{cov}] invariant, but new claim surface:")
            for line in reviews:
                print(f"  {line}")
        else:
            print(f"ACCEPT  {label}   [{cov}] invariant")
    print()
    if total:
        print(f"{CHECK_NAME}: {total} violation(s) in {len(pairs)} file(s): the rewrite changed meaning.")
        return 1
    if total_review:
        print(f"{CHECK_NAME}: 0 violations, {total_review} file(s) add claim surface that needs sign-off"
              + (" (--strict: blocking)." if a.strict else "; verify each added token against the code."))
        return 1 if a.strict else 0
    print(f"{CHECK_NAME}: 0 violations across {len(pairs)} file(s): the checked invariants hold.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
