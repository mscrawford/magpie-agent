#!/usr/bin/env python3
"""check_attribution_omissions.py — role-resolved OMISSION + phantom checker.

The completeness complement to the two 2026-07-15 phantom checkers
(`check_attribution_tables.py`, `check_attribution_prose.py`). Those flag a
module claimed as related to a var it references NOWHERE (a PHANTOM). They
deliberately do NOT flag OMISSIONS — a *real* consumer/producer that a doc's
list leaves out — because `build_consumer_map` over-lists (declarer + comment
mentions), so a naive "in the code-set but not the doc-list" test is noisy.
That omission direction is exactly what hid **Module 58** from module_32's
cross-module graph in R54 (the highest-severity, longest-surviving bug class).

WHAT'S NEW: a ROLE-RESOLVED reference map computed from code
--------------------------------------------------------------------------
`build_role_map()` walks every *.gms under `<MAGPIE_DIR>/modules/`, strips
comments, and classifies each occurrence of a cross-module interface var
(vm_/pm_/im_/pcm_/fm_) as POPULATE or READ:

  * POPULATE  — the var is the LEADING identifier of a DEFINING equation LHS
                (`qNN.. VAR(dims) =e= ...`) or of an assignment LHS
                (`VAR(dims) = ...`; among attribute writes only `.fx` counts,
                see _POPULATING_ATTRS), or (2026-07-31) the endogenous vm_
                SUBJECT of a defining `=e=` balance equation whose lead token
                is `sum(...)`. INEQUALITIES NEVER POPULATE (R59(b) ruling,
                2026-08-14): `sum(vm_x) =l= vm_cap` bounds vm_x exactly as
                `.up` would, and `A =l= B` === `B =g= A`, so the side a var
                sits on carries no role information. A var inside a `$()`
                condition is NOT a false populate. Ambiguity (multi-line,
                macro, no clear LHS) defaults to READ — a false
                populate-omission is therefore structurally impossible.
  * READ      — anywhere else in a statement (RHS, `.l/.m` attribute reads,
                domain/condition, macro args).
  * excluded  — comment-only mentions never enter the role map (comments are
                stripped first). THIS is what makes the omission direction
                reliable where the referenced-anywhere map was too noisy.

DECLARE comes from `build_producer_map` (declarations.gms). REF_ANY (the
referenced-anywhere superset, incl. comments + declarer) is `build_consumer_map`
and is kept ONLY as the phantom denominator (conservative: if a module mentions
a var even in a comment, we do not call it a phantom).

DOC SIDE (precision over recall — honest coverage denominator on every run)
--------------------------------------------------------------------------
Parses the two highest-value MULTI-module attribution forms the single-module
prose checker throws away:
  (A) var-anchored list: a line naming EXACTLY ONE backticked cross-iface var
      with a consumer/producer trigger, e.g. (module_10.md:315-316)
        **Direct consumers of `vm_land`** (10 modules ...):
        - 22_land_conservation, 29_cropland, 30_croparea, ...
      binds the module list on that line AND the immediately-following bullet
      list to the var + direction (READ vs POPULATE).
  (B) inline single-var multi-module, e.g. (module_52.md:290)
        **Writes** `pm_..._ac` (... consumed by Module 14 `...` and Module 35 `...`)

Then, role-matched:
  * OMISSION  — a module in the code-derived role set (matching the stated
                direction) absent from the doc's list, minus the declarer and
                the doc's own module. Realization-scope aware: an omission whose
                only code references live in a NON-default realization is tagged
                low-confidence, not dropped.
  * PHANTOM   — a listed module absent from REF_ANY (references the var nowhere).

FP guards (each defends a live corpus class, mirrored from check_attribution_prose):
  negation ("does NOT consume"), historical/changelog wording, fenced code,
  de-backticking before module extraction (a `73_timber/default` path is not
  "Module 73"), partial-list hedges ("primary/key/e.g./etc" suppress OMISSIONS
  but not phantoms), declarer/doc-own-module exclusion.

Omissions are INHERENTLY lower-confidence than phantoms (a doc may legitimately
list only key consumers). They are ADVISORY and must pass adversarial refutation
+ human confirmation before any doc edit.

FORMERLY-KNOWN FP CLASS -- SLICE-SCOPED CLAIMS (RESOLVED mechanically, 2026-07-16)
  The role map above (`build_role_map`) is WHOLE-VARIABLE. A doc's consumer list
  is often scoped to ONE SLICE of a shared interface. A module can therefore
  read the VARIABLE without reading the SLICE the doc is about -> a spurious
  "omission". This USED to be handled by hand-adjudication + an allowlist entry
  (R55: module_52.md:443 / M57 / vm_emissions_reg). It is now resolved
  MECHANICALLY: `build_slice_role_map()` (below) captures each occurrence's raw
  argument tuple, and `scripts/gams_slices.py` (`build_set_index`,
  `resolve_index`, `slices_intersect`) resolves GAMS index tokens to member sets
  and tests whether two occurrences of the same var could plausibly overlap.
  In `diff_doc`, when the doc's own module NN POPULATES var V (NN present in the
  whole-variable role map with role POPULATE) and a READ-direction omission
  candidate M is found, the omission is suppressed IFF EVERY pair of
  (NN's write-slice, M's read-slice) resolves to `slices_intersect(...) is
  False` (provably disjoint on at least one dimension, every time). If ANY pair
  is True (a genuine overlap exists, e.g. a `.l`-postsolve dump over the bare
  declared sets) or None (unresolved -- aliases, macros, dynamic/mapping sets),
  the omission is KEPT (fall back to today's pre-slice behaviour) -- this
  mirrors `gams_slices`'s own binding precision rule (a wrong DISJOINT verdict
  would delete a real documented consumer, so disjointness must be proven on
  EVERY pair, never assumed). Verified against the real M57 case: M52 writes
  ONLY `(i2,emis_oneoff,"co2_c")`; M57's two occurrences
  (`(i2,emis_source,pollutants_maccs57)`, `(i2,emis_source_inorg_fert_n2o,
  "n2o_n_direct")`) both resolve disjoint (pollutants_maccs57 = {ch4,
  n2o_n_direct} excludes co2_c; "n2o_n_direct" != "co2_c") -> suppressed, no
  allowlist entry needed. Contrast module_58.md:391, where the same M57
  omission IS real (M58 writes `(i,"peatland",poll58)`, poll58 = {co2_c, ch4,
  n2o_n_direct}, peatland is in emis_annual -- overlapping/ambiguous, not
  disjoint -> correctly NOT suppressed, stays a real flag).
  STILL UNRESOLVED (honest limits, inherited from gams_slices.py -- see its
  module docstring "WHAT THIS DOES NOT DO"): no macro expansion
  (`%compiletime_macro%` tokens), no alias resolution (`i2`/`j2`/`ac2` never
  trace back to their parent set, so a dimension keyed only on an alias on both
  sides is ignored rather than compared), no dynamic/runtime set membership
  (`ct(t)`-style sets with no static `/ ... /` list), no relation/mapping-set
  flattening (2+-arity sets like `supreg(h,i)` are excluded entirely). Any of
  these makes a dimension resolve to None, which per the rule above KEEPS the
  omission (never wrongly suppresses) -- the mechanism is precision-first by
  construction, so genuinely ambiguous cases still surface for human review.

Ground truth: `<MAGPIE_DIR>/modules`. Point MAGPIE_DIR at a pinned develop
worktree for an authoritative run (the working tree can lag; see memory
magpie_agent_sync_against_develop):
    MAGPIE_DIR=/path/to/develop-worktree python3 check_attribution_omissions.py

Usage:
  python3 check_attribution_omissions.py [--summary-only] [--verbose]
  python3 check_attribution_omissions.py --dump-rolemap [--out FILE]   # JSON for the LLM layer
  python3 check_attribution_omissions.py --self-test                    # hermetic positive control

Exit: 0 always in scan mode (advisory). --self-test returns 0/1.
"""

from __future__ import annotations

import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from check_gams_variables import (  # noqa: E402
    GAMS_INTERFACE_RE,
    MAGPIE_DIR,
    read_text_or_empty,
)
from check_consumer_attribution import (  # noqa: E402
    build_consumer_map,
    build_producer_map,
    is_interface_var,
    strip_dims,
)
from check_attribution_prose import (  # noqa: E402
    BACKTICK_TOKEN_RE,
    CITE_PATH_RE,
    HISTORICAL_RE,
    MODNAME_RE,
    MODULE_WORD_RE,
    NEGATION_RE,
)
from gams_slices import (  # noqa: E402
    build_set_index,
    resolve_index,
    slices_intersect,
)

AGENT_DIR = SCRIPT_DIR.parent
DOCS_DIR = AGENT_DIR / "modules"
CROSS_DIR = AGENT_DIR / "cross_module"
ALLOWLIST_PATH = AGENT_DIR / "audit" / "advisory_allowlist.json"
CHECK_NAME = "check_attribution_omissions"


def load_allowlist() -> set[tuple[str, str]]:
    """{(file, "<NN>:<var>")} suppressed known FPs (see audit/advisory_allowlist.json).

    NOTE the real file keys its rows under "allowlist"; accept "entries" too so a
    schema change cannot silently empty the list (the sibling checkers read only
    "entries" and therefore never load any suppression at all).
    """
    if not ALLOWLIST_PATH.exists():
        return set()
    try:
        data = json.loads(ALLOWLIST_PATH.read_text())
    except (ValueError, OSError):
        return set()
    rows = data if isinstance(data, list) else (data.get("allowlist") or data.get("entries") or [])
    return {(e.get("file", ""), e.get("key", "")) for e in rows if e.get("check") == CHECK_NAME}

# Cross-module interface prefixes (MANDATE-18 core set + fm_ input params).
# Case-INSENSITIVE after the prefix (R57): the earlier `[a-z]` gate silently dropped
# vm_AEI -- a real interface var declared in M41 and consumed by M30 -- from the role
# map entirely, so every doc claim about it passed Checks 33/34/35 unverified. It also
# contradicted is_interface_var(), which resolves via the case-insensitive
# GAMS_INTERFACE_RE and returned True for the same name. Guarded by
# scripts/check_rolemap_completeness.py.
CROSS_IFACE_RE = re.compile(r"^(?:vm|pm|im|pcm|fm)_[a-zA-Z]")
# The ENDOGENOUS subset of the cross-interface prefixes. `vm_` is a GAMS
# variable the solver determines; pm_/im_/pcm_/fm_ are parameters, i.e. data.
# The distinction is what makes the balance-equation rule in
# `_classify_statement` safe: inside an equation LHS a parameter can only ever
# be a coefficient, never something the constraint determines.
ENDOGENOUS_IFACE_RE = re.compile(r"^vm_[a-zA-Z]")

# How far past a var-anchored header to gather list items. A bound, not the
# terminator: the loop stops on a blank line, a different var, a non-list line or
# the sibling-step guard. Sized off the longest real attribution list in the
# corpus (module_17.md's 8-bullet `vm_prod_reg` consumers) with headroom.
LIST_LOOKAHEAD = 30

# Any GAMS VARIABLE in MAgPIE naming: interface `vm_` or module-local `vNN_`.
# Used to tell a constraint's SUBJECT from a mere FACTOR in a product -- see
# `_is_bilinear_factor`.
ANY_VAR_RE = re.compile(r"\b(v[a-z]*\d*_[A-Za-z0-9_]+)\b")


def _split_terms(expr: str) -> list[str]:
    """Split an expression on top-level `+`/`-` (not inside parentheses)."""
    terms, depth, start = [], 0, 0
    for i, ch in enumerate(expr):
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        elif ch in "+-" and depth == 0:
            terms.append(expr[start:i])
            start = i + 1
    terms.append(expr[start:])
    return [t for t in terms if t.strip()]


def _is_bilinear_factor(lhs: str, cand: str) -> bool:
    """True if `cand` only ever appears MULTIPLIED BY ANOTHER VARIABLE on `lhs`.

    The equation-LHS rule credits a variable the constraint DETERMINES. That
    holds when the variable is the constraint's subject, including when it is
    scaled by a parameter -- `sum(ct,p32_aff_pol_timestep(ct,j2)) *
    vm_natforest_reduction(j2) =e= 0` pins the variable to zero, so M32 really
    does determine it.

    It does NOT hold when the variable is one factor of a product of VARIABLES.
    `sum(kcr, vm_prod(j2,kcr) * v38_laborhours_need(j2,kcr) * ...) =g= ...`
    (`q38_labor_share_target`) constrains a labor-share RATIO; `vm_prod` is an
    input to it and even appears on both sides. Crediting M38 as a populator of
    `vm_prod` is simply wrong -- production is determined by M30 and M17.

    Measured on the full population before being written: of the 33 distinct LHS
    forms this rule credits across the corpus, exactly ONE is bilinear, and it is
    that M38 case. So this drops one wrong edge and no right ones.

    Note this is a strictly narrower question than the operator (`=e=` vs
    `=l=`/`=g=`). Restricting by operator instead would drop six CORRECT edges --
    the trade balance, the SNV relocation floor, the forest-establishment cap,
    the restoration floors, the irrigation-infrastructure cap and the water
    availability constraint -- all canonical MAgPIE constraints that bind at the
    optimum and genuinely co-determine their variable.
    """
    saw = False
    for term in _split_terms(lhs):
        if cand not in term:
            continue
        saw = True
        others = {v for v in ANY_VAR_RE.findall(term)} - {cand}
        if not ("*" in term and others):
            return False  # at least one term has it as the subject
    return saw

# ---------------------------------------------------------------------------
# CODE SIDE — the role-resolved reference map
# ---------------------------------------------------------------------------

# GAMS relational operators (equation bodies). Case-insensitive for safety.
REL_OP_RE = re.compile(r"=[elgnELGN]=")
# Operators to MASK before locating a bare assignment '=' (same-length replace so
# offsets into the original statement stay valid).
_MASK_OPS_RE = re.compile(r"=[elgnELGN]=|==|>=|<=|=>|=<|<>")
# Leading identifier of an LHS (skip a leading sign / open paren).
_LEAD_ID_RE = re.compile(r"\s*[-+(]*\s*([A-Za-z][A-Za-z0-9_]*)")
# GAMS variable-attribute suffix on an LHS write, e.g. `vm_land.lo(j,land) = 0`.
# Longest-first alternation so `lo`/`l` and `stage`/`scale` cannot mis-bind.
_ATTR_SUFFIX_RE = re.compile(r"\s*\.\s*(scale|prior|stage|lo|up|fx|l|m)\b", re.I)
# Which attribute writes count as POPULATE. The test is whether the write
# DETERMINES THE VALUE A READER SEES:
#   .fx  -> yes. The solver cannot move a fixed variable, so a reader sees
#           exactly what was fixed -- whether a computed slice
#           (`vm_carbon_stock.fx(j,"past",..) = pcm_land*fm_carbon_density`)
#           or a constant zero from an `off` realization.
#   .lo/.up -> no. They bound a range; the solver still picks within it.
#   .l   -> no. A starting point the solve overwrites.
#   .scale/.m/.prior/.stage -> no. Solver numerics or outputs, not values.
# Non-populating attribute writes fall through to READ via the existing
# `read = _cross_vars(lhs) | ... - pop` fallback, matching this module's
# standing principle that ambiguity contributes READs, never a false POPULATE.
_POPULATING_ATTRS = frozenset({"fx"})


def _strip_comments(text: str) -> str:
    """Drop GAMS comments: column-1 `*` lines and `$ontext`/`$offtext` blocks."""
    out: list[str] = []
    in_block = False
    for line in text.splitlines():
        low = line.strip().lower()
        if low.startswith("$offtext"):
            in_block = False
            continue
        if low.startswith("$ontext"):
            in_block = True
            continue
        if in_block:
            continue
        if line[:1] == "*":  # column-1 comment (GAMS rule)
            continue
        out.append(line)
    return "\n".join(out)


def _is_glob_stem(base: str, fragment: str) -> bool:
    """True if `base` appears as a family glob (`base_*` / `base*`) — a stem, not a
    real var (e.g. `pm_carbon_density_*`, `vm_cost_prod_*`). Mirrors the wildcard
    skip in check_gams_variables.filter_doc_vars."""
    return f"{base}_*" in fragment or f"{base}*" in fragment


def _cross_vars(fragment: str) -> set[str]:
    """Cross-module interface var bases (vm_/pm_/im_/pcm_/fm_) in a text fragment."""
    out: set[str] = set()
    for tok in GAMS_INTERFACE_RE.findall(fragment):
        base = strip_dims(tok)
        if CROSS_IFACE_RE.match(base) and is_interface_var(base) and not _is_glob_stem(base, fragment):
            out.add(base)
    return out


def _mask_ops(s: str) -> str:
    return _MASK_OPS_RE.sub(lambda m: "\x00" * len(m.group()), s)


def _classify_statement(stmt: str) -> tuple[set[str], set[str]]:
    """Return (populate_vars, read_vars) for one `;`-delimited GAMS statement.

    POPULATE = the leading identifier of the LHS, IFF it is a cross-iface var.
    Everything else (LHS conditions, RHS, equation header) = READ. Ambiguous
    statements (no equation `..`+relop, no bare `=`) contribute only READs, so a
    false POPULATE cannot be manufactured.
    """
    idx_dd = stmt.find("..")
    relm = REL_OP_RE.search(stmt)
    is_equation = False
    # R59(b) ruling (Mike, 2026-08-14): only a DEFINING equation (`=e=`) can
    # populate. An inequality is the equation form of a bound, and this module
    # already rules that bounds do not populate (`_POPULATING_ATTRS`: .lo/.up
    # "bound a range; the solver still picks within it"). The clincher is
    # rewrite-invariance: `sum(vm_area) =l= vm_AEI` and `vm_AEI =g= sum(vm_area)`
    # are the SAME constraint, but a side-sensitive rule would credit a different
    # populator for each spelling -- so which side a variable sits on cannot
    # carry role information. Inequality membership contributes READs only.
    eq_defines = False
    if idx_dd != -1 and relm and relm.start() > idx_dd:
        is_equation = True
        header = stmt[:idx_dd]
        body = stmt[idx_dd + 2:]
        rel2 = REL_OP_RE.search(body)
        eq_defines = rel2.group().lower() == "=e="
        lhs = body[: rel2.start()]
        rest = body[rel2.end():] + " " + header
    else:
        masked = _mask_ops(stmt)
        eqi = masked.find("=")
        if eqi == -1:
            return set(), _cross_vars(stmt)
        lhs = stmt[:eqi]
        rest = stmt[eqi + 1:]

    pop: set[str] = set()
    lead = _LEAD_ID_RE.match(lhs)
    if lead:
        base = strip_dims(lead.group(1))
        # B4: an attribute-form write (`vm_x.lo(...) = 0`) is NOT population
        # unless it fixes the value. Without this the leading identifier alone
        # decided, so every bound/scale/level write manufactured a POPULATE
        # edge -- which more than DOUBLED the cross-module map (31 real edges
        # vs 34 spurious ones).
        attr_m = _ATTR_SUFFIX_RE.match(lhs[lead.end():])
        attr = attr_m.group(1).lower() if attr_m else None
        determines_value = attr is None or attr in _POPULATING_ATTRS
        # R59(b): a lead identifier on an INEQUALITY's left side does not
        # populate either -- `vm_x =l= cap` bounds vm_x exactly as `.up` would.
        if is_equation and not eq_defines:
            determines_value = False
        if determines_value and CROSS_IFACE_RE.match(base) and is_interface_var(base):
            pop.add(base)
    # Balance / aggregation equations (2026-07-31). When an EQUATION's LHS lead
    # token is not itself an interface var -- `sum(land, vm_land(j2,land)) =e= ...`
    # leads with `sum` -- the old rule found no populator, so a variable
    # determined by a constraint rather than by an assignment had NO writer at
    # all. That is the hole under the "Provides To" definition: M31 writes slices
    # of vm_land read by 21 modules, yet vm_land's own defining equation credited
    # nobody.
    #
    # Restricted to `vm_` deliberately, and this is the whole safety argument:
    # on an equation LHS a parameter can only be a coefficient. Verified against
    # ALL 26 real corpus pairs in this population -- 21 vm_ (genuine) and 5
    # pm_/im_/fm_ (coefficients: im_demography M15, fm_attributes M20,
    # pm_labor_prod / pm_productivity_gain_from_wages / pm_hourly_costs M38).
    # Crediting those 5 would introduce a NEW error, which is why a naive "credit
    # anything on the LHS" fix would be worse than the gap it closes.
    #
    # Only fires when the lead contributed nothing, so every statement the old
    # rule already classified keeps its exact previous answer.
    # Refined 2026-07-31 (second pass): `_is_bilinear_factor` excludes a
    # candidate that only ever appears multiplied by ANOTHER VARIABLE, which is a
    # factor in a product rather than the subject the constraint determines.
    # Narrowed 2026-08-14 (R59(b) ruling): the fallback fires for DEFINING
    # equations only. `sum(land, vm_land) =e= sum(pcm_land)` pins the aggregate
    # and genuinely determines the variable; `sum(kcr, vm_area(..,"irrigated"))
    # =l= vm_AEI` bounds it against another ENDOGENOUS variable -- no value
    # flows anywhere, exactly like a `.up` write, which this module already
    # refuses to credit as POPULATE. The 2026-07-31 "subject vs factor" framing
    # answered a different question (which var inside the LHS), not whether an
    # inequality's subject is populated at all.
    if is_equation and eq_defines and not pop:
        for cand in _cross_vars(lhs):
            if (ENDOGENOUS_IFACE_RE.match(cand) and is_interface_var(cand)
                    and not _is_bilinear_factor(lhs, cand)):
                pop.add(cand)
    read = (_cross_vars(lhs) | _cross_vars(rest)) - pop
    if lead and attr is not None and attr not in _POPULATING_ATTRS:
        # A pure bound/scale/level write is neither role: it does not determine
        # the value (that is why it is not POPULATE) and it does not consume the
        # value either, so calling it a READ would be equally wrong. Letting it
        # fall into READ is not neutral -- it inflates the DECLARER's
        # provides-to in exactly the backwards direction the "Provides To"
        # definition rejects (M51/M53/M58 bound vm_emissions_reg, and as READs
        # they made M56 appear to provide to them: truth 5 -> 8).
        # Only drop it when the var appears NOWHERE else in the statement, so
        # `vm_tech_cost.l(i) = vm_tech_cost.up(i)` keeps its genuine RHS read.
        bound_base = strip_dims(lead.group(1))
        if bound_base in read and bound_base not in _cross_vars(rest):
            read = read - {bound_base}
    return pop, read


def build_role_map() -> tuple[dict[str, dict[str, set[str]]], dict[str, dict[str, set[str]]]]:
    """Return (role, realiz).

    role[var][modnum]   = subset of {"POPULATE","READ"} observed in code.
    realiz[var][modnum] = realization dir names in which the var was seen.
    Both keyed by 2-digit-ish module number strings (e.g. "10").
    """
    role: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    realiz: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    modules_root = MAGPIE_DIR / "modules"
    if not modules_root.is_dir():
        return role, realiz
    for module_dir in sorted(modules_root.iterdir()):
        if not module_dir.is_dir():
            continue
        mnum = module_dir.name.split("_", 1)[0]
        if not mnum.isdigit():
            continue
        for path in module_dir.rglob("*.gms"):
            rel_parts = path.relative_to(module_dir).parts
            realization = rel_parts[0] if len(rel_parts) > 1 else ""
            code = _strip_comments(read_text_or_empty(path))
            if not code:
                continue
            for stmt in code.split(";"):
                stmt = stmt.strip()
                if not stmt:
                    continue
                pop, rd = _classify_statement(stmt)
                for v in pop:
                    role[v][mnum].add("POPULATE")
                    if realization:
                        realiz[v][mnum].add(realization)
                for v in rd:
                    role[v][mnum].add("READ")
                    if realization:
                        realiz[v][mnum].add(realization)
    return role, realiz


# ---------------------------------------------------------------------------
# SLICE-SCOPED role map - the complement to build_role_map() (see
# scripts/gams_slices.py for WHY: the role map above is WHOLE-VARIABLE, and a
# doc's consumer/producer claim is often scoped to ONE SLICE of a shared
# interface var). This section ADDS a per-occurrence, argument-tuple-carrying
# map alongside build_role_map(); it does not change build_role_map() itself
# (other checkers depend on its exact behaviour - see module docstring).
# ---------------------------------------------------------------------------

# A cross-module interface var CALL with an explicit parenthesized argument
# list: `VAR(a1,a2,...)`, optionally with a `.fx`/`.lo`/`.up`/`.l`/`.m`
# attribute between the name and the parens (the assignment-attribute forms
# _classify_statement's own docstring calls out). No nested parens inside the
# argument list - mirrors the `[^()]*` convention used elsewhere in this file
# (TABLE_ROW_RE, CRITICAL_CONSUMERS_RE) and is rare/absent for real GAMS index
# tuples (a literal, a bare set name, or a $-conditional fragment - none of
# which nest parens one level in).
_VAR_CALL_RE = re.compile(
    r"\b((?:vm|pm|im|pcm|fm)_[a-zA-Z0-9_]+)(?:\.(?:fx|lo|up|l|m))?\s*\(([^()]*)\)"
)


def _cross_var_calls(fragment: str) -> list[tuple[str, tuple[str, ...]]]:
    """Return [(var_base, (arg1, arg2, ...)), ...] for each cross-iface var CALL
    (an explicit `VAR(...)` occurrence, not a bare mention) in `fragment`.

    Filters the same way `_cross_vars` does (CROSS_IFACE_RE + is_interface_var
    + glob-stem skip), so the two never disagree about which names qualify.
    """
    out: list[tuple[str, tuple[str, ...]]] = []
    for m in _VAR_CALL_RE.finditer(fragment):
        base = m.group(1)
        if not (CROSS_IFACE_RE.match(base) and is_interface_var(base)):
            continue
        if _is_glob_stem(base, fragment):
            continue
        args = tuple(a.strip() for a in m.group(2).split(","))
        out.append((base, args))
    return out


def build_slice_role_map() -> dict[str, dict[str, dict[str, list]]]:
    """Return {var: {modnum: {"POPULATE": [slice_tuple,...], "READ": [slice_tuple,...]}}}.

    `slice_tuple` is the RAW argument tuple captured from one `VAR(a1,a2,...)`
    call occurrence (e.g. `("i2", "emis_oneoff", '"co2_c"')`) - not yet resolved
    to members. Resolve each position with `gams_slices.resolve_index` and
    compare with `gams_slices.slices_intersect` to test whether two documented
    occurrences of the SAME variable could plausibly refer to the same slice.

    Reuses `_strip_comments` + the ';'-statement split + `_classify_statement`
    (UNCHANGED - see its docstring) for the POPULATE/READ decision, so the
    slice-scoped map can never disagree with `build_role_map()` about which
    side a var is classified on for a given statement. This function only ADDS
    a second, per-occurrence pass over the SAME statement to also capture each
    call's raw argument tuple - it does not reimplement the classification
    logic, and it does not alter `build_role_map()` or `_classify_statement`.

    KNOWN LIMIT: `_classify_statement` returns per-statement ROLE SETS, not
    per-occurrence roles. If the SAME var appears more than once in one
    statement (rare for cross-module interface vars - e.g. a self-referential
    update `VAR(dims) = VAR(dims) + x;`), every occurrence of that var in the
    statement is bucketed under whichever single role (POPULATE xor READ,
    disjoint by construction in `_classify_statement`) it was assigned for the
    statement as a whole - so a genuinely distinct second occurrence's own
    slice could be filed under the wrong role. This mirrors a known limit of
    the whole-variable role map itself and has not been observed in the
    corpus for cross-module vars.
    """
    slice_role: dict[str, dict[str, dict[str, list]]] = defaultdict(
        lambda: defaultdict(lambda: defaultdict(list)))
    modules_root = MAGPIE_DIR / "modules"
    if not modules_root.is_dir():
        return {}
    for module_dir in sorted(modules_root.iterdir()):
        if not module_dir.is_dir():
            continue
        mnum = module_dir.name.split("_", 1)[0]
        if not mnum.isdigit():
            continue
        for path in module_dir.rglob("*.gms"):
            code = _strip_comments(read_text_or_empty(path))
            if not code:
                continue
            for stmt in code.split(";"):
                stmt = stmt.strip()
                if not stmt:
                    continue
                pop_bases, read_bases = _classify_statement(stmt)
                if not (pop_bases or read_bases):
                    continue
                for base, args in _cross_var_calls(stmt):
                    if base in pop_bases:
                        role = "POPULATE"
                    elif base in read_bases:
                        role = "READ"
                    else:
                        continue  # not classified as either side for this statement
                    slice_role[base][mnum][role].append(args)
    # Collapse the nested defaultdicts to plain dicts for a clean, JSON-able,
    # externally-safe return value (mirrors build_role_map's own contract).
    return {v: {m: dict(roles) for m, roles in mm.items()} for v, mm in slice_role.items()}


def build_default_realization_by_modnum() -> dict[str, str]:
    """{modnum: default_realization} from config/default.cfg + dir suffixes."""
    modules_root = MAGPIE_DIR / "modules"
    cfg = MAGPIE_DIR / "config" / "default.cfg"
    suffix_to_num: dict[str, str] = {}
    if modules_root.is_dir():
        for d in modules_root.iterdir():
            if d.is_dir() and "_" in d.name and d.name.split("_", 1)[0].isdigit():
                num, suffix = d.name.split("_", 1)
                suffix_to_num[suffix] = num
    out: dict[str, str] = {}
    if cfg.is_file():
        for m in re.finditer(r"cfg\$gms\$(\w+)\s*<-\s*\"([^\"]+)\"", read_text_or_empty(cfg)):
            key, realz = m.group(1), m.group(2)
            if key in suffix_to_num:
                out[suffix_to_num[key]] = realz
    return out


def _multi_realization_modnums() -> set[str]:
    modules_root = MAGPIE_DIR / "modules"
    out: set[str] = set()
    if not modules_root.is_dir():
        return out
    for d in modules_root.iterdir():
        if not (d.is_dir() and "_" in d.name and d.name.split("_", 1)[0].isdigit()):
            continue
        reals = [c for c in d.iterdir() if c.is_dir() and c.name not in ("input", ".git")]
        if len(reals) > 1:
            out.add(d.name.split("_", 1)[0])
    return out


def _ref_any_nums() -> dict[str, set[str]]:
    """var -> set of module-number strings referencing it ANYWHERE (phantom denom)."""
    out: dict[str, set[str]] = {}
    for var, dirs in build_consumer_map().items():
        base = strip_dims(var)
        nums = {d.split("_", 1)[0] for d in dirs if "_" in d and d.split("_", 1)[0].isdigit()}
        out.setdefault(base, set()).update(nums)
    return out


# ---------------------------------------------------------------------------
# DOC SIDE — parse multi-module attribution triples
# ---------------------------------------------------------------------------

# Direction triggers, tested against a de-backticked line/clause.
READ_TRIGGER_RE = re.compile(
    r"consumers?\s+of|consumed\s+by|read\s+by|reads?\b|provided\s+to|provides?\s+to|"
    r"used\s+by|passed\s+to|feeds?\s+(?:into|to)|sent\s+to|supplies|downstream",
    re.IGNORECASE)
POP_TRIGGER_RE = re.compile(
    r"populated?\s+by|populates?|calculated?\s+by|calculates?|computed?\s+by|computes?|"
    r"written\s+by|writes?|produced?\s+by|produces?|provided?\s+by|supplied\s+by",
    re.IGNORECASE)
# Partial-list hedges: the doc is intentionally listing a subset -> suppress
# omissions (phantoms still flagged). Mirrors check_consumer_attribution D2.
# NOTE: punctuation-ending alternatives (e.g.) get NO trailing \b (a `.`->` `
# transition is not a word boundary, which silently killed the match).
HEDGE_RE = re.compile(
    r"\b(?:primary|main|most important|key consumers?|key downstream|principal|"
    r"among others|including|includes|broadly|broader|wider|touched by|for example|"
    r"such as|like|others?)\b|e\.?g\.|\betc\b", re.IGNORECASE)
FENCE_RE = re.compile(r"^\s*(```|~~~)")
# A continuation line that is a list item / bare NN_name list (used to gather the
# following list under a var-anchored header).
LIST_CONT_RE = re.compile(r"^\s*(?:[-*]\s|\d+\.\s|\d{1,2}_[a-z])")
# An ORDERED list item, capturing its indentation. Consecutive ordered items at the
# same depth are SIBLINGS in a sequence -- never a header-and-its-members relation.
# Without this, a numbered PROCEDURE absorbs its own following steps as if they
# enumerated the anchor var's consumers. Real case, cross_module/
# modification_safety_guide.md:92-95 -- step 2 names `vm_land` and matches
# COMPLETENESS_RE ("...consumers of other Module 10 interface variables"), so it
# anchors; steps 4 and 5 name Module 52 and Module 11 while being the next
# instructions of the same procedure, not consumers of vm_land. Deeper-indented
# ordered items are still absorbed: those are genuine nesting, not siblings.
ORDERED_ITEM_RE = re.compile(r"^(\s*)\d+\.\s")
# An explicit COMPLETENESS claim — the line asserts the FULL set for the var, so
# an omission is a genuine bug. Merely naming "Module N" is NOT completeness
# (that would bypass the ownership gate and reintroduce the shared-var FP).
COMPLETENESS_RE = re.compile(
    r"consumers?\s+of|\(\s*\d+\s+modules|these\s+modules|all\s+(?:consumers|readers|"
    r"producers|modules)|full\s+list|authoritative|complete\s+list", re.IGNORECASE)


# "Module(s) N, M, and P" enumeration — one verb, a comma/and list of numbers,
# EACH optionally followed by a "(label)". Real corpus forms:
#   module_52.md:484  "Consumers: Modules 14, 29, 30, ..."
#   module_12.md:878  "Module 13 (TC ...), 29 (cropland ...), 32 (...), ..."
# NOTE the ",\s*and" alternative MUST precede the bare "," (ordered alternation): an
# OXFORD list "Modules 14, 29, ..., 56, and 59" otherwise stops at 56 and reports the
# last member as omitted -- a real FP this checker produced on module_52.md:484.
# Separators: `,` `, and` `and` `&` and — added 2026-07-31 — `/`.
# The slash form ("Modules 38/57/70") is used in the live corpus and was
# silently unparsed: `module_36.md:1024` produced a FALSE OMISSION because
# _mod_nums returned only {'09'} from a line that names 09, 38, 57 and 70, and
# `:1025` parsed to the empty set, so that claim was never checked AT ALL --
# a coverage hole, which is the more dangerous of the two failure modes because
# it is invisible. Found by adversarial review of a Check 41 adjudication.
# The slash is safe in this position: it is only reached after `Modules?\s+\d`,
# so it cannot swallow a path or a unit like `tDM/ha`.
MODULE_LIST_RE = re.compile(
    r"\bModules?\s+(\d{1,2}(?:\s*\([^)]*\))?(?:\s*(?:,\s*and|,|and|&|/)\s*\d{1,2}(?:\s*\([^)]*\))?)+)",
    re.IGNORECASE)


def _mod_nums(fragment: str) -> set[str]:
    """Distinct module NUMBER strings in a de-backticked fragment."""
    nums: set[str] = set()
    for m in MODULE_WORD_RE.finditer(fragment):
        nums.add(f"{int(m.group(1)):02d}")
    for m in MODNAME_RE.finditer(fragment):
        nums.add(f"{int(m.group(1)):02d}")
    for m in MODULE_LIST_RE.finditer(fragment):
        # Strip the "(label)" parentheticals first so a number inside a label
        # (e.g. "(within 5 years)") is not read as a module.
        grp = re.sub(r"\([^)]*\)", " ", m.group(1))
        for n in re.findall(r"\d{1,2}", grp):
            nums.add(f"{int(n):02d}")
    return nums


def _debacktick(s: str) -> str:
    return BACKTICK_TOKEN_RE.sub(" ", s)


def _cross_vars_backticked(line: str) -> list[str]:
    """Cross-iface var bases that appear INSIDE backticks on the line (dedup, ordered).

    NARROW form. Kept EXACTLY as-is because three other checkers import it --
    check_dependent_direction, check_bindability, check_dependent_counts. Widening
    this function would silently widen all three, none of which has been measured.
    Widen a checker only after measuring it; see _cross_vars_on_line below.
    """
    out: list[str] = []
    for span in BACKTICK_TOKEN_RE.findall(line):
        for tok in GAMS_INTERFACE_RE.findall(span):
            base = strip_dims(tok)
            if (CROSS_IFACE_RE.match(base) and is_interface_var(base)
                    and not _is_glob_stem(base, span) and base not in out):
                out.append(base)
    return out


def _cross_vars_on_line(line: str) -> list[str]:
    """Cross-iface var bases on the line, BACKTICKED OR BARE (dedup, ordered).

    WIDE form -- used ONLY by parse_doc_triples in this module. Requiring backticks
    made recall hostage to a cosmetic convention: an author who wrote
    `... 10 direct vm_land consumers ...` unwrapped had the whole claim skipped.
    Precision does NOT depend on the backticks: every candidate must still pass
    CROSS_IFACE_RE (vm_/pm_/im_/pcm_/fm_ prefix) AND is_interface_var() against the
    real GAMS interface set, so ordinary English cannot match. Same widening
    already shipped in check_attribution_prose. check_role_attribution deliberately
    does NOT get it -- its var regex has no is_interface_var gate, so there the
    backticks ARE the precision mechanism.

    PREREQUISITE: the ORDERED_ITEM_RE sibling-step guard. Without it this widening
    makes a numbered procedure's step visible as a var anchor, and the procedure's
    own following steps get absorbed as if they enumerated that var's consumers.

    CITE_PATH_RE masking is mandatory, not cosmetic: a citation like
    modules/10_land/landmatrix_dec18/equations.gms:20 is a FILE LOCATION, not an
    attribution claim, and reading identifiers out of one inflates the coverage
    denominator with rows that were never claims. 36 such rows reached a shipped
    change in module_11 before this masking was added; every one was
    code-consistent, so they produced ZERO findings and stayed invisible.
    """
    out: list[str] = []
    bare = CITE_PATH_RE.sub(" ", line)
    for span in BACKTICK_TOKEN_RE.findall(line) + [bare]:
        for tok in GAMS_INTERFACE_RE.findall(span):
            base = strip_dims(tok)
            if (CROSS_IFACE_RE.match(base) and is_interface_var(base)
                    and not _is_glob_stem(base, span) and base not in out):
                out.append(base)
    return out


def parse_doc_triples(text: str) -> list[dict]:
    """Return attribution triples: {lineno, var, listed:set[str], direction, hedged, row}.

    direction in {"READ","POPULATE","UNKNOWN"}. Precision-first: only lines that
    name EXACTLY ONE backticked cross-iface var and carry a direction trigger are
    bound; for a var-anchored header ending in ':' / 'modules', the immediately
    following list lines (no new var) contribute their module numbers.
    """
    triples: list[dict] = []
    lines = text.splitlines()
    in_fence = False
    for i, line in enumerate(lines):
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence or HISTORICAL_RE.search(line):
            continue
        vars_here = [v for v in _cross_vars_on_line(line)]
        if len(vars_here) != 1:
            continue  # 0 or >1 vars on the line -> ambiguous binding -> skip
        deb = _debacktick(line)
        read_trig = READ_TRIGGER_RE.search(deb)
        pop_trig = POP_TRIGGER_RE.search(deb)
        if not (read_trig or pop_trig):
            continue
        if NEGATION_RE.search(deb):
            continue  # correct statement of absence, not an attribution
        var = vars_here[0]
        listed = _mod_nums(deb)
        # Var-anchored header: gather the following contiguous list (no new var).
        anchor = bool(line.rstrip().endswith(":") or COMPLETENESS_RE.search(deb))
        if anchor:
            anchor_ord = ORDERED_ITEM_RE.match(line)
            # Window is a SAFETY NET, not the terminator -- blank line, a different
            # var, a non-list line and the sibling-step guard below do the real
            # work. It was 8, which silently truncated real lists: module_17.md's
            # `vm_prod_reg` consumer list is 8 bullets, so the last one (M71) fell
            # outside the window and was reported as an omission it had declared.
            for j in range(i + 1, min(len(lines), i + LIST_LOOKAHEAD)):
                nxt = lines[j]
                if not nxt.strip():
                    break
                # Break on a DIFFERENT var only. A bullet that RE-STATES the
                # anchor's own var is part of its list, not a new binding --
                # `- **Module 30 (croparea)**: `vm_prod(j,kcr)` -- ...` under a
                # `... populate vm_prod`: header. Breaking on it collected ZERO
                # bullets and left `listed` holding only the module number in the
                # header SENTENCE SUBJECT ("Modules that Module 17 depends on"),
                # which is the consumer -- the exact opposite of a populator. That
                # produced 8 false omissions on one file.
                nxt_vars = set(_cross_vars_on_line(nxt))
                if nxt_vars and nxt_vars != {var}:
                    break
                if not LIST_CONT_RE.match(nxt):
                    break
                # Sibling-step guard: an ordered item cannot head the ordered items
                # that follow it at the same-or-shallower depth -- they are the next
                # steps of one procedure, not members of its list. See ORDERED_ITEM_RE.
                if anchor_ord:
                    nxt_ord = ORDERED_ITEM_RE.match(nxt)
                    if nxt_ord and len(nxt_ord.group(1)) <= len(anchor_ord.group(1)):
                        break
                listed |= _mod_nums(_debacktick(nxt))
        if not listed:
            continue
        # Direction = the trigger NEAREST the first module mention (handles a mixed
        # line like "Writes `pm_x` (consumed by Module 14 ...)": the listed modules
        # sit next to "consumed by" -> READ, not to "Writes" -> POPULATE).
        direction = _pick_direction(read_trig, pop_trig, _first_module_pos(deb))
        triples.append({
            "lineno": i + 1, "var": var, "listed": listed, "direction": direction,
            "anchor": anchor, "hedged": bool(HEDGE_RE.search(deb)),
            "source": "prose", "row": line.strip()[:160],
        })
    return triples


def _first_module_pos(deb: str) -> int:
    positions = [m.start() for m in MODULE_WORD_RE.finditer(deb)]
    positions += [m.start() for m in MODNAME_RE.finditer(deb)]
    positions += [m.start() for m in MODULE_LIST_RE.finditer(deb)]
    return min(positions) if positions else 0


def _pick_direction(read_trig, pop_trig, ref_pos: int) -> str:
    if read_trig and not pop_trig:
        return "READ"
    if pop_trig and not read_trig:
        return "POPULATE"
    if not (read_trig or pop_trig):
        return "UNKNOWN"
    return "READ" if abs(read_trig.start() - ref_pos) <= abs(pop_trig.start() - ref_pos) else "POPULATE"


# --- Table forms ("Provides To (Outputs)" / "Receives From (Inputs)"). Each row
# is (module(s), var). Aggregate the listed modules PER VAR within a section, so
# a var with several rows keeps its full listed set. This is where the R54
# Module-58 omission actually hid (a "Provides To" table).
_TBL_SECTION_RE = re.compile(
    r"^\s{0,3}(?:#{1,6}|\*\*|-)?\s*.*?(provides\s+to|receives\s+from)\b", re.IGNORECASE)
_TBL_ROW_RE = re.compile(r"^\s*\|(.+)\|\s*$")
_TBL_SEP_RE = re.compile(r"^\s*\|(?:\s*:?-+:?\s*\|)+\s*$")
_TBL_HEADER_CELL_RE = re.compile(
    r"^\s*\*{0,2}(module|to module|from module|source|target|consumer|producer|"
    r"variable|interface|receives|provides|from|to|use|file|desc)\b", re.IGNORECASE)


# --- Var-BLOCK form: a bolded heading names ONE var, then field bullets describe it:
#       **1b. pm_carbon_density_secdforest_ac_uncalib** (declarations.gms:10)
#       - **Dimensions**: `(t_all,j,ac,ag_pools)`
#       - **Consumers**: Module 32 (...), Module 29 (...)
# The Consumers bullet carries NO var of its own (it inherits the heading's), which is
# why the line-scoped parser skipped it -- and that block is exactly where the R55
# Critical hid (module_52.md:458 omits M14 + M35). A "**Consumers**:" FIELD LABEL is a
# completeness claim about that var -> anchor=True.
_VARBLOCK_HEAD_RE = re.compile(r"^\s*\*\*[^*]+\*\*")          # bolded heading (NOT "- **Field**:")
_MD_HEAD_RE = re.compile(r"^\s*#{1,6}\s")
_FIELD_READ_RE = re.compile(
    r"^\s*[-*]?\s*\*\*(?:consumers?|consumed\s+by|read\s+by|used\s+by)\*\*\s*:", re.IGNORECASE)
_FIELD_POP_RE = re.compile(
    r"^\s*[-*]?\s*\*\*(?:populated\s+by|produced\s+by|written\s+by)\*\*\s*:", re.IGNORECASE)


def parse_doc_varblock_triples(text: str) -> list[dict]:
    """Triples from var-scoped field bullets under a bolded var heading."""
    triples: list[dict] = []
    lines = text.splitlines()
    in_fence = False
    scope_var: str | None = None
    for i, line in enumerate(lines):
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if _MD_HEAD_RE.match(line):
            scope_var = None
            continue
        # A bolded heading line (not a "- **Field**:" bullet) opens/closes a var scope.
        if _VARBLOCK_HEAD_RE.match(line) and not (_FIELD_READ_RE.match(line) or _FIELD_POP_RE.match(line)):
            found: set[str] = set()
            for bold in re.findall(r"\*\*([^*]+)\*\*", line):
                found |= _cross_vars(bold)
            scope_var = next(iter(found)) if len(found) == 1 else None
            continue
        if not scope_var:
            continue
        rd, pp = _FIELD_READ_RE.match(line), _FIELD_POP_RE.match(line)
        if not (rd or pp):
            continue
        deb = _debacktick(line)
        if NEGATION_RE.search(deb) or HISTORICAL_RE.search(line):
            continue
        listed = _mod_nums(deb)
        if not listed:
            continue
        triples.append({
            "lineno": i + 1, "var": scope_var, "listed": listed,
            "direction": "READ" if rd else "POPULATE", "anchor": True,
            "hedged": bool(HEDGE_RE.search(deb)), "source": "varblock",
            "row": line.strip()[:160],
        })
    return triples


def parse_doc_table_triples(text: str) -> list[dict]:
    """Return attribution triples from Provides-To / Receives-From tables.

    direction: "Provides To" -> col-1 modules READ the var; "Receives From" ->
    col-1 modules POPULATE it. anchor=False (a table row is not, by itself, a
    completeness claim); the omission gate leans on ownership downstream.
    """
    triples: list[dict] = []
    lines = text.splitlines()
    in_table = armed = False
    direction: str | None = None
    acc: dict[str, dict] = {}

    def flush():
        for var, info in acc.items():
            triples.append({
                "lineno": info["line"], "var": var, "listed": info["modules"],
                "direction": info["dir"], "anchor": False, "hedged": False,
                "source": "table", "row": info["row"],
            })
        acc.clear()

    for i, line in enumerate(lines, start=1):
        sec = _TBL_SECTION_RE.match(line)
        if sec and "|" not in line:
            flush()
            armed, in_table = True, False
            direction = "READ" if "provides" in sec.group(1).lower() else "POPULATE"
            continue
        if _TBL_SEP_RE.match(line):
            if armed:
                in_table = True
            continue
        row = _TBL_ROW_RE.match(line)
        if not row:
            if line.strip() == "" or not line.lstrip().startswith("|"):
                flush()
                in_table = armed = False
            continue
        cells = [c.strip() for c in row.group(1).split("|")]
        if not cells:
            continue
        if _TBL_HEADER_CELL_RE.match(cells[0]):
            armed = True
            continue
        if not (in_table or armed) or len(cells) < 2 or direction is None:
            continue
        if HISTORICAL_RE.search(line) or NEGATION_RE.search(line):
            continue
        col1, col2 = cells[0], cells[1]
        mods = _mod_nums(col1)
        # A row may list SEVERAL vars in col-2 (consumer-perspective table: "M59
        # reads vm_land, pm_land_start, ..."). Bind the row's module(s) to EACH var
        # so per-var aggregation across the section is complete (missing this makes
        # a complete table look full of omissions).
        vars_c = _cross_vars_backticked(col2) or sorted(_cross_vars(col2))
        if not mods or not vars_c:
            continue
        for var in vars_c:
            info = acc.setdefault(var, {"modules": set(), "line": i, "dir": direction,
                                        "row": line.strip()[:160]})
            info["modules"] |= mods
    flush()
    return triples


# ---------------------------------------------------------------------------
# DIFF
# ---------------------------------------------------------------------------

SCAN_STATS = {"triples": 0, "docs_with_triples": 0, "unbound_docs": 0}


def _slice_disjoint_derivation(write_slices: list, read_slices: list,
                                set_index: dict) -> dict | None:
    """Test EVERY (write_slice, read_slice) pair. Return a derivation dict IFF
    every pair resolves to `slices_intersect(...) is False`; else None (a True
    or None verdict on ANY pair means the omission must be KEPT -- see the
    module docstring's "FORMERLY-KNOWN FP CLASS" section for the rationale).
    """
    if not write_slices or not read_slices:
        return None
    for w in write_slices:
        wr = tuple(resolve_index(tok, set_index) for tok in w)
        for r in read_slices:
            rr = tuple(resolve_index(tok, set_index) for tok in r)
            if slices_intersect(wr, rr) is not False:
                return None
    return {"write_slices": write_slices, "read_slices": read_slices,
            "sample_write": write_slices[0], "sample_read": read_slices[0]}


def diff_doc(text: str, rel_path: str, role, realiz, ref_any, producers,
             default_real, multi_real, allow=None, slice_role=None,
             set_index=None) -> tuple[list[dict], list[dict], list[dict], int]:
    """Return (omissions, phantoms, slice_suppressed, triples_evaluated) for one doc.

    `slice_role` / `set_index` are the outputs of `build_slice_role_map()` /
    `gams_slices.build_set_index()` respectively (both default to `{}`, which
    makes the slice-suppression path a no-op -- safe for any caller that does
    not have them built yet).
    """
    allow = allow or set()
    slice_role = slice_role or {}
    set_index = set_index or {}
    fname = os.path.basename(rel_path)
    mod_m = re.search(r"module_(\d{1,2})", fname)
    doc_own = f"{int(mod_m.group(1)):02d}" if mod_m else None

    omissions: list[dict] = []
    phantoms: list[dict] = []
    slice_suppressed: list[dict] = []
    triples = parse_doc_triples(text) + parse_doc_table_triples(text) + parse_doc_varblock_triples(text)
    for t in triples:
        var, listed, direction = t["var"], t["listed"], t["direction"]
        rolemap = role.get(var, {})
        read_nums = {m for m, r in rolemap.items() if "READ" in r}
        pop_nums = {m for m, r in rolemap.items() if "POPULATE" in r}
        role_any = read_nums | pop_nums
        declarer_dir = producers.get(var, "")
        declarer = declarer_dir.split("_", 1)[0] if "_" in declarer_dir else None
        exclude = {n for n in (declarer, doc_own) if n}

        # PHANTOM: listed module references the var nowhere in code (incl. comments).
        # Only for CLEANLY-BOUND triples — a table row (col1<->col2) or an explicit
        # anchor list. Non-anchor inline prose binds modules ambiguously (a "M16,
        # which feeds M17" transitive mention is not a claim about M17), and the
        # single-module / table phantom checkers already cover the clean cases.
        if t.get("source") == "table" or t.get("anchor"):
            refany = ref_any.get(var, set())
            for m in sorted(listed):
                if m in exclude:
                    continue
                if m not in refany:
                    phantoms.append({
                        "file": rel_path, "line": t["lineno"], "var": var,
                        "claimed_module": m, "row": t["row"],
                    })

        # OMISSION: a real member of the role set matching the direction, absent
        # from the list. Gated hard on CREDIBLE COMPLETENESS (omission over-flagging
        # is the primary failure mode). Only two credible cases:
        #   (1) an explicit var-anchored completeness header ("consumers of `V`
        #       (N modules): ...") — prose or wherever, direction as parsed;
        #   (2) a var's OWNER (declarer) listing its consumers in a Provides-To
        #       TABLE (source=table, direction=READ, doc_own==declarer) — this is
        #       exactly the R54 Module-58 class.
        # Everything else (partial provider rows for a shared var it doesn't own;
        # Receives-From producer lists; stray prose mentions) is PHANTOM-ONLY.
        if t["hedged"]:
            continue
        omission_ok = bool(t.get("anchor")) or (
            t.get("source") == "table" and direction == "READ"
            and doc_own is not None and doc_own == declarer
        )
        if not omission_ok:
            continue
        truth = read_nums if direction == "READ" else (pop_nums if direction == "POPULATE" else role_any)
        omitted = truth - listed - exclude
        for m in sorted(omitted):
            # Allowlisted known FP (legacy path -- the slice-scoped class below is
            # now mechanical; this stays for any FUTURE FP kind not yet mechanized).
            key = f"{m}:{var}"
            if (rel_path, key) in allow or (fname, key) in allow:
                continue
            # SLICE-SCOPED suppression (mechanical, see module docstring
            # "FORMERLY-KNOWN FP CLASS"): only applies to READ-direction omissions
            # where doc_own is itself a POPULATOR of var (its implicit write-slice
            # is the doc's real subject). Suppressed IFF every (doc_own write-slice,
            # m read-slice) pair is provably disjoint; any True/None pair keeps it.
            if direction == "READ" and doc_own is not None and doc_own in pop_nums:
                derivation = _slice_disjoint_derivation(
                    slice_role.get(var, {}).get(doc_own, {}).get("POPULATE", []),
                    slice_role.get(var, {}).get(m, {}).get("READ", []),
                    set_index,
                )
                if derivation is not None:
                    slice_suppressed.append({
                        "file": rel_path, "line": t["lineno"], "var": var,
                        "omitted_module": m, "direction": direction,
                        "doc_own": doc_own, "row": t["row"], "derivation": derivation,
                    })
                    continue
            # Realization-scope: if m is multi-realization and references the var
            # ONLY in non-default realizations, tag low-confidence.
            confidence = "high"
            if m in multi_real:
                seen = realiz.get(var, {}).get(m, set())
                dflt = default_real.get(m)
                if dflt and seen and dflt not in seen:
                    confidence = "non-default-realization"
            omissions.append({
                "file": rel_path, "line": t["lineno"], "var": var,
                "omitted_module": m, "direction": direction,
                "confidence": confidence, "listed": sorted(listed), "row": t["row"],
            })

    SCAN_STATS["triples"] += len(triples)
    return omissions, phantoms, slice_suppressed, len(triples)


# ---------------------------------------------------------------------------
# Output / CLI
# ---------------------------------------------------------------------------

def _iter_docs():
    for doc in sorted(DOCS_DIR.glob("module_*.md")):
        if not doc.name.endswith("_notes.md"):
            yield doc
    if CROSS_DIR.is_dir():
        yield from sorted(CROSS_DIR.glob("*.md"))


def dump_rolemap(out_path: str | None) -> int:
    """Emit the code-derived ground-truth attribution map as JSON (LLM context)."""
    role, _ = build_role_map()
    producers = build_producer_map()
    payload: dict[str, dict] = {}
    for var, rolemap in role.items():
        payload[var] = {
            "declared_in": producers.get(var, "") or None,
            "populated_by": sorted({m for m, r in rolemap.items() if "POPULATE" in r}, key=int),
            "read_by": sorted({m for m, r in rolemap.items() if "READ" in r}, key=int),
        }
    blob = json.dumps(payload, indent=1, ensure_ascii=True, sort_keys=True)
    if out_path:
        Path(out_path).write_text(blob + "\n")
        print(f"{CHECK_NAME}: wrote role map for {len(payload)} interface vars -> {out_path}")
    else:
        print(blob)
    return 0


def main() -> int:
    args = sys.argv[1:]
    summary_only = "--summary-only" in args
    verbose = "--verbose" in args

    if "--dump-rolemap" in args:
        out = None
        if "--out" in args:
            out = args[args.index("--out") + 1]
        return dump_rolemap(out)

    modules_root = MAGPIE_DIR / "modules"
    if not modules_root.is_dir():
        print(f"{CHECK_NAME}: WARNING GAMS modules not found at {MAGPIE_DIR} - skipping.")
        return 0

    role, realiz = build_role_map()
    ref_any = _ref_any_nums()
    producers = build_producer_map()
    default_real = build_default_realization_by_modnum()
    multi_real = _multi_realization_modnums()
    allow = load_allowlist()
    slice_role = build_slice_role_map()
    set_index = build_set_index()

    all_om: list[dict] = []
    all_ph: list[dict] = []
    all_supp: list[dict] = []
    n_docs = 0
    for doc in _iter_docs():
        n_docs += 1
        rel = str(doc.relative_to(AGENT_DIR))
        before = SCAN_STATS["triples"]
        om, ph, supp, ntrip = diff_doc(doc.read_text(encoding="utf-8", errors="ignore"),
                                        rel, role, realiz, ref_any, producers, default_real,
                                        multi_real, allow, slice_role, set_index)
        if ntrip:
            SCAN_STATS["docs_with_triples"] += 1
        all_om.extend(om)
        all_ph.extend(ph)
        all_supp.extend(supp)

    # Coverage denominator ALWAYS printed (a "0" over few triples is BLIND).
    print(f"{CHECK_NAME}: coverage = {SCAN_STATS['triples']} multi-module attribution "
          f"triples across {SCAN_STATS['docs_with_triples']}/{n_docs} docs "
          f"(var-anchored lists + inline multi-module forms only).")
    print(f"{CHECK_NAME}: role map = {len(role)} interface vars; ref-any = {len(ref_any)}.")

    high = [o for o in all_om if o["confidence"] == "high"]
    ndr = [o for o in all_om if o["confidence"] != "high"]

    if all_ph:
        print(f"\n{CHECK_NAME}: {len(all_ph)} PHANTOM(s) (listed module references the var nowhere):")
        for f in (all_ph if not summary_only else all_ph[:20]):
            print(f"  {f['file']}:{f['line']}  `{f['var']}` lists M{f['claimed_module']} "
                  f"but it references the var nowhere. Line: {f['row']}")
    else:
        print(f"\n{CHECK_NAME}: 0 phantoms within covered triples.")

    if high:
        print(f"\n{CHECK_NAME}: {len(high)} OMISSION(s) [high-confidence] (real member absent from list):")
        for f in (high if not summary_only else high[:30]):
            print(f"  {f['file']}:{f['line']}  `{f['var']}` [{f['direction']}] omits M{f['omitted_module']} "
                  f"(code shows it {f['direction'].lower()}s the var). Line: {f['row']}")
    else:
        print(f"\n{CHECK_NAME}: 0 high-confidence omissions within covered triples "
              f"(NOT a corpus-clean claim — see coverage above).")

    if ndr and verbose:
        print(f"\n{CHECK_NAME}: {len(ndr)} omission(s) [non-default-realization — advisory]:")
        for f in ndr:
            print(f"  {f['file']}:{f['line']}  `{f['var']}` omits M{f['omitted_module']} "
                  f"(references only in a non-default realization).")

    # SLICE-SUPPRESSED omissions: would be flagged by the whole-variable role map,
    # but the doc-own module's write-slice and the omitted module's read-slice are
    # provably disjoint (gams_slices.slices_intersect on EVERY pair) -- see the
    # module docstring "FORMERLY-KNOWN FP CLASS". Always print the COUNT (so a
    # reviewer can see the mechanism is live); print the derivation only with
    # --verbose.
    if all_supp:
        print(f"\n{CHECK_NAME}: {len(all_supp)} omission(s) SLICE-SUPPRESSED "
              f"(mechanically proven disjoint slice, not allowlisted):")
        if verbose:
            for f in all_supp:
                d = f["derivation"]
                print(f"  {f['file']}:{f['line']}  `{f['var']}` M{f['omitted_module']} SUPPRESSED "
                      f"-- M{f['doc_own']} writes {d['sample_write']}, M{f['omitted_module']} reads "
                      f"{d['sample_read']} (disjoint on >=1 dimension, every pair checked). "
                      f"Line: {f['row']}")
        else:
            print(f"  (rerun with --verbose to see each suppressed case + derivation)")
    else:
        print(f"\n{CHECK_NAME}: 0 slice-suppressed omissions.")

    print(f"\n{CHECK_NAME}: NOTE omissions are advisory + lower-confidence than phantoms; "
          f"confirm against develop + adversarial refute before any doc edit.")
    # Machine-greppable summary line (for validate_consistency.sh Check 34).
    print(f"{CHECK_NAME}: SUMMARY phantoms={len(all_ph)} omissions_high={len(high)} "
          f"omissions_advisory={len(ndr)} coverage_triples={SCAN_STATS['triples']} "
          f"slice_suppressed={len(all_supp)}")
    return 0


# ---------------------------------------------------------------------------
# Hermetic self-test (fixture-first positive control)
# ---------------------------------------------------------------------------

def self_test() -> int:
    """Positive + negative controls with INJECTED code-side maps (no repo needed).

    Ground truth mirrors real fixtures. The headline positive control replicates
    the R54 'Module 58 absent' hider: vm_land_forestry is READ by {32,58}; a doc
    listing only {32} must flag 58 as an OMISSION.
    """
    ok = True

    # ---- _mod_nums separators, incl. the `/` form (added 2026-07-31) --------
    # Regression control for a real corpus bug: "Modules 38/57/70" parsed to the
    # EMPTY set, so module_36.md:1024 raised a false OMISSION and :1025 was never
    # checked at all. The last two cases are false-positive guards -- a unit like
    # tDM/ha and a file path must not have their slashes read as separators.
    for frag, want in [
        ("- **Receives from**: Module 09 (GDP), Modules 38/57/70 (labor costs)", {"09", "38", "57", "70"}),
        ("- **Provides to**: Modules 38/57/70 (wages)", {"38", "57", "70"}),
        ("- **Depends on**: Modules 10, 29 and 30", {"10", "29", "30"}),
        ("yields in tDM/ha per yr, used by Modules 10, 11", {"10", "11"}),
        ("see modules/14_yields/managementcalib_aug19/input.gms", set()),
    ]:
        got = _mod_nums(frag)
        if got != want:
            print(f"FAIL _mod_nums({frag[:44]!r}) -> {sorted(got)}, want {sorted(want)}")
            ok = False

    # ---- _classify_statement: POPULATE vs attribute-form writes (B4) --------
    # This extractor had NO direct test; the role map was always injected below.
    # The rule: POPULATE means the write DETERMINES THE VALUE A READER SEES.
    #   .fx   -> POPULATE. The solver cannot move a fixed variable, so a reader
    #            sees exactly what was fixed (whether computed or constant 0).
    #   .lo/.up -> NOT. Bounds a range; the solver still picks within it.
    #   .l    -> NOT. An initial point the solve overwrites.
    #   .scale/.m/.prior/.stage -> NOT. Solver numerics / outputs.
    # Every case is a real corpus statement, cited, so this is a replay control
    # rather than a fixture: getting these wrong is what inflated cross-module
    # POPULATE edges from 31 to 65.
    classify_cases = [
        # (label, statement, expect_populate, expect_read_contains)
        ("equation populate",
         'q29_x(j) .. vm_prod(j,kcr) =e= vm_area(j,kcr,w) * vm_yld(j,kcr,w)',
         {"vm_prod"}, {"vm_area", "vm_yld"}),
        ("plain assignment populate",
         'vm_land(j,land) = pcm_land(j,land)',
         {"vm_land"}, set()),
        # 31_past/static/presolve.gms — computes the pasture slice. REAL provision.
        (".fx computed slice is POPULATE",
         'vm_carbon_stock.fx(j,"past",ag_pools) = pcm_land(j,"past")*fm_carbon_density(t,j,"past",ag_pools)',
         {"vm_carbon_stock"}, set()),
        # 51_nitrogen/off/preloop.gms — an `off` realization pinning zero is still
        # what the reader sees, so it is still provision.
        (".fx zeroing is POPULATE",
         'vm_emissions_reg.fx(i,emis_source,n_pollutants) = 0',
         {"vm_emissions_reg"}, set()),
        # 71_disagg_lvst/foragebased_jul23/preloop.gms — the live B4 instance.
        (".lo bound is neither POPULATE nor READ",
         'vm_prod_reg.lo(i,kall) = 0',
         set(), set()),
        # 14_yields/managementcalib_aug19 — bounds, not values.
        (".up bound is neither POPULATE nor READ",
         'vm_yld.up(j,kve,w) = Inf',
         set(), set()),
        # 10_land/landmatrix_dec18/presolve.gms — a starting point, overwritten.
        (".l initial value is neither (RHS read still kept)",
         'vm_land.l(j,land) = pcm_land(j,land)',
         set(), set()),
        # Same var on BOTH sides: the RHS read is genuine and must survive.
        (".l write keeps a genuine RHS read of itself",
         'vm_tech_cost.l(i) = vm_tech_cost.up(i)',
         set(), {"vm_tech_cost"}),
        # 11_costs — pure solver numerics.
        (".scale is neither POPULATE nor READ",
         'vm_cost_glo.scale = 1e7',
         set(), set()),
        # ---- Balance/aggregation equations (2026-07-31) -------------------
        # The variable is the SUMMAND, not the lead token, so before this fix
        # a constraint-determined variable had no populator at all — the hole
        # under the "Provides To" definition. The discriminator is
        # endogenous-vs-parameter, verified against ALL 26 real corpus pairs:
        # 21 are vm_ (genuinely constrained by the equation) and 5 are
        # pm_/im_/fm_ coefficients. Crediting the coefficients would be a NEW
        # error, so the last two cases below are negative controls that must
        # keep passing.
        # 10_land/landmatrix_dec18/equations.gms
        ("summed vm_ on an equation LHS is POPULATE",
         'q10_land_area(j2) .. sum(land, vm_land(j2,land)) =e= sum(land, pcm_land(j2,land))',
         {"vm_land"}, {"pcm_land"}),
        # 21_trade/selfsuff_reduced/equations.gms -- R59(b) ruling 2026-08-14:
        # an inequality bounds, it does not populate. vm_prod_reg's defining
        # `=e=` lives in 17_production; M21's trade balance READS it.
        ("summed vm_ with =g= is READ, not POPULATE (R59(b))",
         'q21_trade_glo(k_trade).. sum(i2 ,vm_prod_reg(i2,k_trade)) =g= '
         'sum(i2, vm_supply(i2,k_trade)) + sum(ct, f21_trade_balanceflow(ct,k_trade))',
         set(), {"vm_prod_reg", "vm_supply"}),
        # 41_area_equipped_for_irrigation/endo_apr13/equations.gms -- THE R59(b)
        # anchor case (Mike, 2026-08-14): M41 is a CONSUMER of vm_area; the
        # constraint is the equation form of a bound against endogenous vm_AEI.
        # `sum(vm_area) =l= vm_AEI` === `vm_AEI =g= sum(vm_area)`, so a rule
        # that keys on the side would credit a different populator per spelling.
        ("summed vm_ with =l= is READ, not POPULATE (R59(b))",
         'q41_area_irrig(j2) .. sum(kcr, vm_area(j2,kcr,"irrigated")) =l= vm_AEI(j2)',
         set(), {"vm_area", "vm_AEI"}),
        # 15_food/anthro_iso_jun22/equations.gms — lead is a module-LOCAL v15_
        # variable; im_demography is a coefficient inside the LHS sum.
        ("im_ coefficient on an equation LHS stays READ, never POPULATE",
         'q15_intake(iso).. v15_kcal_intake_total_regr(iso) * '
         'sum((sex,age,ct), im_demography(ct,iso,sex,age)) =e= sum(ct,i15_kcal_pregnancy(ct,iso))',
         set(), {"im_demography"}),
        # 20_processing/substitution_may21/equations.gms — lead is `sum`, and the
        # only cross-iface symbol on the LHS is a parameter inside a product.
        ("fm_ coefficient inside a summed product stays READ, never POPULATE",
         'q20_processing_substitution_protein(i2) .. sum(oilcake_substitutes20, '
         'v20_dem_processing(i2,"substitutes",oilcake_substitutes20) * '
         'fm_attributes("nr",oilcake_substitutes20) ) =g= sum(kpr, '
         'v20_secondary_substitutes(i2,"oilcakes",kpr) * fm_attributes("nr",kpr))',
         set(), {"fm_attributes"}),
        # --- SUBJECT vs FACTOR (2026-07-31; reframed 2026-08-14) ---------------
        # Two orthogonal questions decide the fallback. (1) R59(b): does the
        # equation DEFINE (`=e=`) or merely BOUND (`=l=`/`=g=`)? Only defining
        # equations populate. (2) Within an `=e=`, is the variable the LHS's
        # SUBJECT or one FACTOR of a product of variables? The q38 case below
        # now fails both tests; q32 passes both and pins the factor logic.
        #
        # 38_factor_costs/sticky_labor/equations.gms — q38_labor_share_target.
        # `v38_laborhours_need` is a VARIABLE, so this is a bilinear product, and
        # `vm_prod` appears on BOTH sides. The constraint fixes a labor-share
        # ratio; production is determined by M30 and M17, never by M38.
        ("vm_ multiplied by another VARIABLE is a factor, not POPULATE",
         'q38_labor_share_target(j2) .. sum(kcr, vm_prod(j2,kcr) * '
         'v38_laborhours_need(j2,kcr) * sum((ct, cell(i2,j2)), '
         'pm_hourly_costs(ct,i2,"scenario"))) =g= sum(ct, p38_min_labor_share(ct,j2)) '
         '* sum(kcr, vm_prod(j2,kcr) * v38_laborhours_need(j2,kcr))',
         set(), {"vm_prod"}),
        # 32_forestry/dynamic_may24/equations.gms — scaled by a PARAMETER only,
        # which pins the variable to zero. Still the subject, so still POPULATE.
        # This is the control that stops the fix above from over-correcting into
        # "anything multiplied is excluded".
        ("vm_ scaled by a PARAMETER is still the subject, so POPULATE",
         'q32_natforest_reduction(j2) .. sum(ct, p32_aff_pol_timestep(ct,j2)) '
         '* vm_natforest_reduction(j2) =e= 0',
         {"vm_natforest_reduction"}, set()),
    ]
    for label, stmt, want_pop, want_read in classify_cases:
        got_pop, got_read = _classify_statement(stmt)
        if got_pop != want_pop:
            print(f"SELF-TEST FAIL [_classify_statement/{label}]: "
                  f"POPULATE={sorted(got_pop)}, want {sorted(want_pop)}")
            ok = False
        missing = want_read - got_read
        if missing:
            print(f"SELF-TEST FAIL [_classify_statement/{label}]: "
                  f"READ missing {sorted(missing)} (got {sorted(got_read)})")
            ok = False

    # var -> modnum -> roles
    role = {
        "vm_land": {"10": {"POPULATE"}, "29": {"READ"}, "30": {"READ"}, "32": {"READ"},
                    "35": {"READ"}, "58": {"READ"}},
        "vm_land_forestry": {"32": {"POPULATE", "READ"}, "58": {"READ"}},
        "pm_carbon_density_ac": {"52": {"POPULATE"}, "14": {"READ"}, "35": {"READ"}},
        "vm_prod": {"17": {"POPULATE"}, "18": {"READ"}, "30": {"READ"}},
        "vm_tau": {"13": {"POPULATE"}, "14": {"READ"}},
        # Real R55/Check-34 fixture (module_52.md:443): M52 POPULATEs a slice of a
        # var DECLARED in M56; M56/57/58/59 all READ it (whole-variable). Used
        # below for the slice-suppression self-tests.
        "vm_emissions_reg": {"52": {"POPULATE"}, "56": {"READ"}, "57": {"READ"},
                              "58": {"READ"}, "59": {"READ"}},
    }
    realiz = {v: {m: {"only_dec18"} for m in role[v]} for v in role}
    ref_any = {v: set(role[v].keys()) for v in role}
    ref_any["vm_land"] |= {"11"}  # M11 mentions vm_land only in a comment -> ref_any but not role
    producers = {"vm_land": "10_land", "vm_land_forestry": "32_forestry",
                 "pm_carbon_density_ac": "52_carbon", "vm_prod": "17_production",
                 "vm_tau": "13_tc", "vm_emissions_reg": "56_ghg_policy"}
    default_real: dict[str, str] = {}      # treat all as single-realization here
    multi_real: set[str] = set()

    # Hermetic slice-role / set-index fixtures (mirrors the REAL M52/M57 case
    # verified live against MAGPIE_DIR=/private/tmp/magpie_develop_ro): M52 writes
    # ONLY (i2,emis_oneoff,"co2_c"). M57's read is DISJOINT (pollutants_maccs57
    # excludes co2_c) -> must suppress. M58's read is IDENTICAL (co2_c) -> a real
    # overlap exists -> must NOT suppress (kept). M59's read has an UNRESOLVED
    # 3rd-position token -> ambiguous -> must NOT suppress (kept, never a false
    # DISJOINT).
    slice_role_fixture = {
        "vm_emissions_reg": {
            "52": {"POPULATE": [("i2", "emis_oneoff", '"co2_c"')]},
            "57": {"READ": [("i2", "emis_oneoff", "pollutants_maccs57")]},
            "58": {"READ": [("i2", "emis_oneoff", '"co2_c"')]},
            "59": {"READ": [("i2", "emis_oneoff", "unresolved_tok")]},
        },
    }
    set_index_fixture = {
        "emis_oneoff": frozenset({"co2_c"}),
        "pollutants_maccs57": frozenset({"ch4", "n2o_n_direct"}),
    }

    def run(text, fname="modules/module_TEST.md", use_slice=True):
        SCAN_STATS["triples"] = 0
        sr = slice_role_fixture if use_slice else None
        si = set_index_fixture if use_slice else None
        return diff_doc(text, fname, role, realiz, ref_any, producers, default_real, multi_real,
                         None, sr, si)

    cases = []
    # POSITIVE 1 — the M58 hider: consumers-of header + list omits a real reader.
    cases.append((
        "pos-omission-m58",
        "**Direct consumers of `vm_land_forestry`** (1 module):\n- 32_forestry\n",
        {"omit": {("vm_land_forestry", "58")}, "phantom": set()},
    ))
    # POSITIVE 2 — var-anchored consumer list omits several real readers.
    cases.append((
        "pos-omission-list",
        "**Consumers of `vm_land`** (2 modules):\n- 29_cropland, 30_croparea\n",
        {"omit": {("vm_land", "32"), ("vm_land", "35"), ("vm_land", "58")}, "phantom": set()},
    ))
    # POSITIVE 3 — phantom: a listed module references the var nowhere.
    cases.append((
        "pos-phantom",
        "**Consumers of `vm_tau`**: Module 14 and Module 99.\n",
        {"omit": set(), "phantom": {("vm_tau", "99")}},
    ))
    # POSITIVE 4 — populate-direction omission.
    cases.append((
        "pos-populate-omission",
        "`pm_carbon_density_ac` is populated by Module 52.\n"
        "wait that is wrong, list should include the readers not populators\n",
        {"omit": set(), "phantom": set()},  # single populator listed, correct -> no omission
    ))
    cases.append((
        "pos-populate-omission-2",
        "**Provided by** modules populating `vm_prod`: Module 17.\n",
        {"omit": set(), "phantom": set()},  # 17 is the sole populator; correct
    ))
    # NEGATIVE 1 — complete consumer list -> no omission, no phantom.
    cases.append((
        "neg-complete",
        "**Consumers of `vm_land`** (5 modules):\n- 29_cropland, 30_croparea, 32_forestry, 35_natveg, 58_peatland\n",
        {"omit": set(), "phantom": set()},
    ))
    # NEGATIVE 2 — negation clause: correct absence, not a phantom/omission.
    cases.append((
        "neg-negation",
        "Module 99 is NOT a consumer of `vm_land`; it reads the aggregate instead.\n",
        {"omit": set(), "phantom": set()},
    ))
    # NEGATIVE 3 — partial-list hedge suppresses omissions (phantom still on).
    cases.append((
        "neg-hedge",
        "Key consumers of `vm_land` include e.g. Module 29 and Module 30.\n",
        {"omit": set(), "phantom": set()},
    ))
    # NEGATIVE 4 — historical wording skipped.
    cases.append((
        "neg-historical",
        "Previously the consumers of `vm_land` were listed as Module 29 (corrected R54).\n",
        {"omit": set(), "phantom": set()},
    ))
    # NEGATIVE 5 — fenced code skipped.
    cases.append((
        "neg-fence",
        "```\n**Consumers of `vm_land`**: Module 29\n```\n",
        {"omit": set(), "phantom": set()},
    ))
    # NEGATIVE 6 — >1 var on the line -> ambiguous binding -> skip.
    cases.append((
        "neg-multivar",
        "`vm_land` and `vm_prod` are both consumed by Module 29.\n",
        {"omit": set(), "phantom": set()},
    ))
    # NEGATIVE 7 — backticked realization path is not "Module 32".
    cases.append((
        "neg-backticked-realization",
        "**Consumers of `vm_land_forestry`** (`32_forestry/dynamic_may24`): Module 32, Module 58.\n",
        {"omit": set(), "phantom": set()},
    ))
    # NEGATIVE 8 — declarer/doc-own excluded (doc is module_10, vm_land declared in 10).
    cases.append((
        "neg-declarer-docown",
        "**Consumers of `vm_land`**: Module 29, 30, 32, 35, 58.\n",  # complete minus M10 (declarer/own)
        {"omit": set(), "phantom": set()},
        "modules/module_10.md",
    ))
    # POSITIVE 6 — TABLE form, the real R54 shape: a Provides-To table attributes a
    # forestry-specific var (owned by the doc's module) to M10 (phantom) and omits
    # its true sole consumer M58. Both a phantom AND an omission must fire.
    cases.append((
        "pos-table-m58",
        "#### Provides To (Outputs)\n"
        "| To Module | Variable | Use | File |\n"
        "| --- | --- | --- | --- |\n"
        "| **10_land** | vm_land_forestry | wrong: only M58 reads it | equations.gms:55 |\n",
        {"omit": {("vm_land_forestry", "58")}, "phantom": {("vm_land_forestry", "10")}},
        "modules/module_32.md",
    ))
    # NEGATIVE 9 — TABLE, a SHARED var the doc's module does NOT own: a partial
    # provider list is legitimate -> NO omission (ownership gate), and the listed
    # consumer is real -> NO phantom.
    cases.append((
        "neg-table-shared-var",
        "#### Provides To (Outputs)\n"
        "| To Module | Variable | Use | File |\n"
        "| --- | --- | --- | --- |\n"
        "| **29_cropland** | vm_land | forestry slice feeds land balance | equations.gms:55 |\n",
        {"omit": set(), "phantom": set()},
        "modules/module_32.md",
    ))

    # NOTE: the case-execution loop was HOISTED below (after every cases.append()
    # call, see "Run every case" further down) -- it used to sit HERE, which meant
    # every case appended AFTER this point (POSITIVE 7 / NEGATIVE 10 / NEGATIVE 11
    # below, plus the new slice-suppression cases) was silently never executed
    # (Python iterates the list object as it stood at loop-start; later appends to
    # the SAME list are invisible to an already-running `for`). Found while wiring
    # in slice-suppression (2026-07-16): self-test claimed "19 cases / PASS" but
    # only 16 assertions (15 cases + coverage-counter) actually ran. Fixed by
    # moving the loop after ALL appends.

    # POSITIVE 7 — VAR-BLOCK form: the var comes from a bolded heading and the
    # "**Consumers**:" bullet carries NO var of its own. This is the exact shape that
    # carried the R55 Critical (module_52.md:458, omitting M14+M35) and that the
    # line-scoped parser skipped entirely.
    cases.append((
        "pos-varblock-consumers",
        "**1b. vm_land_forestry** (NEW 2026-04-20, declarations.gms:10)\n"
        "- **Description**: uncalibrated variant\n"
        "- **Dimensions**: `(j,type32)`\n"
        "- **Consumers**: Module 32 (afforestation)\n",
        {"omit": {("vm_land_forestry", "58")}, "phantom": set()},
    ))
    # NEGATIVE 10 — OXFORD list: "Modules A, B, ..., and Z" must parse the LAST
    # member. Without the ",\\s*and" alternative the list stops before 58 and reports
    # it omitted — a real FP this checker produced on module_52.md:484.
    cases.append((
        "neg-oxford-list",
        "**Consumers of `vm_land`**: Modules 29, 30, 32, 35, and 58.\n",
        {"omit": set(), "phantom": set()},
    ))
    # NEGATIVE 11 — a bolded NON-var heading must CLOSE a var scope, so a later
    # "**Consumers**:" bullet is not bound to a stale var.
    cases.append((
        "neg-varblock-scope-closes",
        "**1. vm_land_forestry** (declarations.gms:10)\n"
        "- **Dimensions**: `(j,type32)`\n"
        "\n"
        "**Some Unrelated Section**\n"
        "- **Consumers**: Module 32\n",
        {"omit": set(), "phantom": set()},
    ))

    # NEGATIVE 12 — SIBLING-STEP guard. Verbatim shape of cross_module/
    # modification_safety_guide.md:91-95: a numbered remediation PROCEDURE whose
    # step 2 names vm_land and matches COMPLETENESS_RE ("consumers of other Module
    # 10 interface variables"), so it anchors. Steps 4/5 name Module 52 and Module
    # 11 -- next instructions, NOT consumers of vm_land. On the REAL doc, absorbing
    # them reports 2 phantoms (M52 + M11); in THIS hermetic world only M52 can
    # surface, because the fixture deliberately puts M11 in ref_any (comment-only
    # reference, see the `ref_any["vm_land"] |= {"11"}` line above). One sentinel
    # is enough to detect guard failure -- do not "fix" the missing M11.
    # This case is the reason ORDERED_ITEM_RE exists; it must stay clean whether or
    # not the backtick requirement on the anchor is relaxed.
    cases.append((
        "neg-sibling-ordered-steps",
        "**FIX**: Update land type across ALL modules\n"
        "1. Update `core/sets.gms` (global land set)\n"
        "2. Update ALL consumer modules to handle new type (10 direct `vm_land`"
        " consumers; 18 total when including consumers of other Module 10"
        " interface variables)\n"
        "3. Update land balance conservation constraint\n"
        "4. Update carbon pools (Module 52) if new type stores carbon\n"
        "5. Update cost accounting (Module 11) for new land costs\n",
        {"omit": set(), "phantom": set()},
    ))
    # POSITIVE 9 — the guard must NOT eat genuine NESTING. Same ordered-anchor
    # shape as NEGATIVE 12, but the members are INDENTED sub-items: a real
    # header-and-its-members relation, so they MUST still be gathered. M36
    # (employment) references vm_land nowhere in the GAMS code (verified against
    # the live role map + ref-any), so it can only surface as a phantom if the
    # nested list was actually read -- if the guard over-fired, `listed` would be
    # empty, no triple would be emitted, and this case would silently pass as a
    # false negative. Anchored by the trailing ':'; "among others" hedges it, which
    # suppresses OMISSION reporting (checked at :851) while leaving the phantom arm
    # live (computed at :830, before the hedge gate) -- so this case pins the one
    # property under test without also pinning the full vm_land reader set, which
    # would make it brittle against unrelated GAMS changes.
    cases.append((
        "pos-nested-ordered-still-gathered",
        "1. Modules that read `vm_land`, among others:\n"
        "   1. Module 30 (croparea)\n"
        "   2. Module 36 (employment)\n",
        {"omit": set(), "phantom": {("vm_land", "36")}},
    ))

    # POSITIVE 10 — a bullet that RE-STATES THE ANCHOR'S OWN VAR is part of the
    # list. The lookahead used to break on ANY var in a following line, so a list
    # written in the very common `- **Module NN (name)**: `var(dims)` -- gloss`
    # style collected ZERO items; `listed` kept only the module number in the
    # header's sentence SUBJECT, and every real member was reported as an
    # omission. That shape produced 8 false omissions in module_17.md alone.
    # M36 (employment) references vm_land NOWHERE, so it can surface as a phantom
    # only if the bullets were actually read -- if the break fires, no triple is
    # emitted at all and this silently passes as a false negative. "among others"
    # hedges the omission arm so the case pins only the property under test.
    cases.append((
        "pos-bullet-restating-anchor-var-is-gathered",
        "Modules that populate `vm_land`, among others:\n"
        "- **Module 30 (croparea)**: `vm_land(j,\"crop\")` -- cropland slice\n"
        "- **Module 36 (employment)**: `vm_land(j,land)` -- references it nowhere\n",
        {"omit": set(), "phantom": {("vm_land", "36")}},
    ))

    # POSITIVE 11 — the lookahead window must outlast a real list. It was 8, which
    # gathered only the first SEVEN items after a header; module_17.md's
    # `vm_prod_reg` consumer list is 8 bullets, so its final member fell outside
    # and was reported as an omission the doc had in fact declared.
    # The seven fillers are exactly the modules the FIXTURE role map above has for
    # vm_land (plus M11, which is ref_any-only), so none of them can surface. M36
    # sits at position EIGHT -- one past the old window -- and references vm_land
    # nowhere, so it can appear as a phantom only if the window now reaches it.
    cases.append((
        "pos-list-longer-than-the-old-window",
        "Modules that read `vm_land`, among others:\n"
        "- Module 29 (cropland)\n"
        "- Module 30 (croparea)\n"
        "- Module 32 (forestry)\n"
        "- Module 35 (natveg)\n"
        "- Module 58 (peatland)\n"
        "- Module 10 (land)\n"
        "- Module 11 (costs)\n"
        "- Module 36 (employment)\n",
        {"omit": set(), "phantom": {("vm_land", "36")}},
    ))

    # POSITIVE 8 / MANDATORY slice-suppression controls (the real M52/M57 case,
    # verified live against MAGPIE_DIR=/private/tmp/magpie_develop_ro before this
    # fixture was written): a var-block "Consumers" field (doc_own=52, which
    # POPULATEs the var) omits 3 real whole-variable readers. M57's read-slice is
    # PROVABLY DISJOINT from M52's write-slice -> suppressed (never surfaces as an
    # omission, and never needs an allowlist entry). M58's read-slice is IDENTICAL
    # (a genuine overlap exists) -> kept. M59's read-slice has an unresolved token
    # -> ambiguous -> kept (never a false suppress).
    cases.append((
        "pos-slice-suppress-m57-keep-58-59",
        "**1. vm_emissions_reg** (Module 56 declarations.gms)\n"
        "- **Dimensions**: `(i,emis_source,pollutants)`\n"
        "- **Consumers**: Module 56 (GHG Policy)\n",
        {"omit": {("vm_emissions_reg", "58"), ("vm_emissions_reg", "59")}, "phantom": set(),
         "suppress": {("vm_emissions_reg", "57")}},
        "modules/module_52.md",
    ))
    # NEGATIVE 12 (critical) — the SAME doc, but with the slice maps NOT wired in
    # (use_slice=False, mirrors any OTHER caller that hasn't built them yet): the
    # slice-suppression path must be a total no-op, so M57 reverts to a plain
    # (unsuppressed) omission alongside M58/M59 -- proves the feature is additive,
    # never silently mandatory.
    cases.append((
        "neg-slice-suppress-disabled-without-maps",
        "**1. vm_emissions_reg** (Module 56 declarations.gms)\n"
        "- **Consumers**: Module 56 (GHG Policy)\n",
        {"omit": {("vm_emissions_reg", "57"), ("vm_emissions_reg", "58"),
                  ("vm_emissions_reg", "59")}, "phantom": set()},
        "modules/module_52.md",
        False,  # use_slice=False
    ))

    # Run every case (hoisted here so appends above are all visible -- see the
    # NOTE left at the loop's old, premature location).
    for case in cases:
        label, text, expect = case[0], case[1], case[2]
        fname = case[3] if len(case) > 3 else "modules/module_TEST.md"
        use_slice = case[4] if len(case) > 4 else True
        om, ph, supp, _ = run(text, fname, use_slice)
        got_om = {(o["var"], o["omitted_module"]) for o in om if o["confidence"] == "high"}
        got_ph = {(p["var"], p["claimed_module"]) for p in ph}
        got_supp = {(s["var"], s["omitted_module"]) for s in supp}
        miss_om = expect["omit"] - got_om
        extra_om = got_om - expect["omit"]
        miss_ph = expect["phantom"] - got_ph
        extra_ph = got_ph - expect["phantom"]
        exp_supp = expect.get("suppress", set())
        miss_supp = exp_supp - got_supp
        extra_supp = got_supp - exp_supp
        if not (miss_om or extra_om or miss_ph or extra_ph or miss_supp or extra_supp):
            print(f"  SELF-TEST PASS [{label}]")
        else:
            ok = False
            print(f"  SELF-TEST FAIL [{label}]: "
                  f"om_missing={sorted(miss_om)} om_extra={sorted(extra_om)} "
                  f"ph_missing={sorted(miss_ph)} ph_extra={sorted(extra_ph)} "
                  f"supp_missing={sorted(miss_supp)} supp_extra={sorted(extra_supp)}")

    # Coverage-counter sanity.
    SCAN_STATS["triples"] = 0
    run("**Consumers of `vm_land`**: Module 29\n")
    if SCAN_STATS["triples"] < 1:
        ok = False
        print("  SELF-TEST FAIL [coverage-counter]: evaluated 0 triples on a bound line")
    else:
        print("  SELF-TEST PASS [coverage-counter]")

    if ok:
        print(f"{CHECK_NAME} self-test: PASS")
        print(f"SELFTEST_OK {CHECK_NAME}")
        return 0
    print(f"{CHECK_NAME} self-test: FAIL")
    return 1


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        sys.exit(self_test())
    sys.exit(main())
