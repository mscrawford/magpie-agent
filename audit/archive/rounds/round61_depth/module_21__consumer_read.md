# R61 Depth Audit — `modules/module_21.md` — lens: `consumer_read`

**Ground truth**: MAgPIE `develop` read-only worktree (HEAD `2c02843ec`, "Merge pull request #919 from
alexkoberle/dyn_reg_tau"). Referred to below as `<develop>`.
**Default realization** (`config/default.cfg:653`): `cfg$gms$trade <- "selfsuff_reduced"` — confirmed, and
the doc leads with it correctly.
**Attribution ground truth**: `audit/integrated/depth_rolemap.json`, then confirmed by BOTH-endpoints greps
(`NAME(` and `NAME.`) with positive controls.

**Claims verified**: ~115 load-bearing code-checkable claims.
**Bugs found**: 10 (1 Major, 7 Minor, 2 Informational). All confirmed with reproducible commands.

---

## What held up (so the negative space is visible)

The doc's core interface-attribution story is **correct** and survives an adversarial consumer-side entry:

- `vm_cost_trade_tariff` / `vm_cost_trade_margin` / `vm_cost_trade_feasibility` are **declared** in all
  three realizations of 21_trade, **populated** only by 21_trade equations, and **read** outside 21_trade
  by **exactly one** module — `modules/11_costs/default/equations.gms:30-32`. Verified by grepping both
  `NAME(` and `NAME.` across `modules/` + `core/`. The doc's "consumed only by M11" and "provides to 1
  module" claims are exact. No phantom consumer, no omitted consumer.
- `vm_supply` is declared `modules/16_demand/sector_may15/declarations.gms:11` and populated by six `=e=`
  equations in 16_demand; `vm_prod_reg` is declared `modules/17_production/flexreg_apr16/declarations.gms:10`
  and defined at `equations.gms:10-11`. The doc's producer attribution is right.
- The "8 more modules read `vm_prod_reg`" list (16, 17, 18, 20, 38, 50, 70, 71) is **exactly right** —
  matches both the role map and a fresh whole-tree grep. This is the kind of set-claim that usually breaks;
  it did not.
- The token inventory of 21_trade is closed: `rg -o --no-filename '\b(vm|pm|im|fm|sm|pcm)_[A-Za-z0-9_]+'
  modules/21_trade/` returns **only** `vm_cost_trade_{tariff,margin,feasibility}`, `vm_supply`,
  `vm_prod_reg`, `sm_fix_SSP2`. This independently confirms the doc's four "does NOT participate"
  conservation-law claims (no `vm_land`, no water, no carbon, no N variable is touched) — and is what
  surfaced BUG-01.
- All 9 default-realization equation names, formulas and `equations.gms` line citations verified verbatim.
  `m21_baseline_production` at `core/macros.gms:115-119` — exact. All 4 default scalars, all 10 bilateral22
  scalars, all 6 bilateral22 parameter dimensions, the `exo` 3-equation set, and the PR-#866 history
  (`vm_cost_trade`, `v21_cost_trade_reg`, `q21_cost_trade`, `q21_cost_trade_reg` all existed pre-`1c2e7031c`
  and are gone now) — all verified.
- `selfsuff_reduced_bilateral22/presolve.gms` really is absent (doc is right that it was deleted), and
  `s21_trade_bal_damper` really is consumed by **zero** `.gms` files (verified with `rg -n`, not `rg -rn`,
  plus an `s21_cost_import` positive control that returns 4 `.gms` hits).

---

## BUG-01 — Major — `attribution_read`

**Doc** `modules/module_21.md:623` and `:628`:
> "provides to **1 module**, depends on **2 modules**" … "**Depends On** (2 direct dependencies): 1. Module
> 16 (Demand) … 2. Module 17 (Production)"

**Reality**: Module 21's default realization has a **third** cross-module input. `preloop.gms` reads the
shared scalar `sm_fix_SSP2`, which is declared by **09_drivers**:

```
modules/09_drivers/aug17/input.gms:22
  sm_fix_SSP2  year until which all parameters are fixed to SSP2 values (year) / 2025 /

modules/21_trade/selfsuff_reduced/preloop.gms:12
 if(m_year(t_all) <= sm_fix_SSP2,
```

`sm_` is the **shared-scalar (interface)** prefix per `reference/GAMS_MAgPIE_Patterns.md:265`. 09_drivers has
a single realization `aug17`, which is the default (`config/default.cfg:210`). The dependency is
load-bearing, not incidental: it is the switch that decides whether `i21_trade_bal_reduction` comes from the
historical `l909090r808080` regime or from `%c21_trade_liberalization%`. The doc **documents this mechanism
in detail** at `module_21.md:302-318` ("Until `sm_fix_SSP2`, use the historical baseline regime … After
`sm_fix_SSP2`, switch to the scenario regime") while its dependency accounting denies the dependency exists.
The role map does not cover `sm_` names (it is scoped to `vm_/pm_/im_/pcm_/fm_`), so this class of read is
exactly the blind spot a consumer-side entry is meant to catch.

Also affects `modules/module_21.md:575-583` ("Upstream Dependencies (Variables Used)": only 17 and 16).

**Verify**:
```
cd <develop> && rg -o --no-filename '\b(vm|pm|im|fm|sm|pcm)_[A-Za-z0-9_]+' modules/21_trade/ | sort -u
  -> sm_fix_SSP2, vm_cost_trade_feasibility, vm_cost_trade_margin, vm_cost_trade_tariff,
     vm_prod_reg, vm_supply
cd <develop> && rg -n 'sm_fix_SSP2' modules/09_drivers/aug17/input.gms
  -> 22:  sm_fix_SSP2  ... / 2025 /
cd <develop> && rg -n 'sm_fix_SSP2' modules/21_trade/selfsuff_reduced/preloop.gms
  -> 10 (comment), 12 (if(m_year(t_all) <= sm_fix_SSP2,)
```

**Fix**: change both counts to **3**, and add to the Depends On / Upstream Dependencies lists:
"3. **Module 09 (Drivers)** — `sm_fix_SSP2` (shared scalar, `modules/09_drivers/aug17/input.gms:22`,
default 2025), read in `modules/21_trade/selfsuff_reduced/preloop.gms:12` to gate the switch from the
historical trade-balance-reduction regime to `%c21_trade_liberalization%`." Note it is a shared **scalar**,
not a variable, so the C5 cycle diagram is unaffected (the dependency is one-way, preloop-time).

---

## BUG-02 — Minor — `other`

**Doc** `modules/module_21.md:552`:
> "**Config note**: `config/default.cfg` also lists `cfg$gms$s21_trade_bal_damper` (0.65) **and a
> `c21_trade_scenario`-style scenario hook**."

**Reality**: `config/default.cfg` contains **no** `c21_trade_scenario` entry and no scenario hook of that
kind. The only `c21_` entry in the whole file is `c21_trade_liberalization` (line 673). The doc's own
parenthetical in the same sentence contradicts the claim ("`c21_trade_scenario` appears only in a
`modules/21_trade/selfsuff_reduced_bilateral22/realization.gms` comment"), which is true —
`realization.gms:37` is the sole occurrence. `s21_trade_scenario_adjustments`, the switch the bilateral22
code actually uses (`selfsuff_reduced_bilateral22/input.gms:26`), is likewise **not** in `default.cfg`.

**Verify**:
```
cd <develop> && rg -n 'trade_scenario' config/default.cfg          -> no output, exit 1
cd <develop> && rg -n 'c21_trade_liberalization' config/default.cfg  (positive control)
  -> 673:cfg$gms$c21_trade_liberalization  <- "l909090r808080"
cd <develop> && rg -n 's21_|c21_' config/default.cfg
  -> 659, 673, 676, 681, 685, 686, 688, 689, 691, 697, 701, 703, 704, 706, 707, 711  (no *_scenario_*)
```

**Fix**: replace with "`config/default.cfg:676` lists `cfg$gms$s21_trade_bal_damper <- 0.65`, which no
realization's `.gms` code consumes. Separately, `c21_trade_scenario` is named only in a comment at
`modules/21_trade/selfsuff_reduced_bilateral22/realization.gms:37` and exists in neither `default.cfg` nor
any `.gms` code; the live scenario-adjustment path is the `s21_trade_scenario_adjustments` switch
(`selfsuff_reduced_bilateral22/input.gms:26`, default 0), which is itself absent from `default.cfg`."

---

## BUG-03 — Minor — `citation`

**Doc** `modules/module_21.md:520` and `:800`:
> "Defaults below verified against `config/default.cfg:644-708` (2026-05)."

**Reality**: In current develop the 21_trade config block is **647-711**. The cited range was correct at the
doc's own stated verification commit `ee98739fd` (block 644-708 there) and has since drifted by 3 lines. The
drift is material in both directions: lines 644-646 are now the tail of the **20_processing** block
(`c20_scp_type`), and `cfg$gms$s21_min_trade_margin_forestry <- 62` — one of the four defaults the range is
claimed to verify — now sits at line **711**, outside the cited range.

**Verify**:
```
cd <develop> && rg -n 's21_|c21_|21_trade' config/default.cfg | head
  -> 647 (block header), 653 (cfg$gms$trade), 659, 673, 676, 681, 686, 691, 697, 701, 704, 707, 711
cd <develop> && git show ee98739fd:config/default.cfg | rg -n '21_trade|s21_min_trade_margin'
  -> 644 (block header) ... 708 (s21_min_trade_margin_forestry)   [3-line shift confirmed]
```

**Fix**: `config/default.cfg:647-711`.

---

## BUG-04 — Minor — `citation`

**Doc** `modules/module_21.md:444`:
> "**Source**: Cross-verified with Module 17 `equations.gms:17` and Module 16 `equations.gms`"

**Reality**: `modules/17_production/flexreg_apr16/equations.gms` is **15 lines long** — line 17 does not
exist. `vm_prod_reg` is defined at `modules/17_production/flexreg_apr16/equations.gms:10-11`
(`q17_prod_reg(i2,k) .. vm_prod_reg(i2,k) =e= sum(cell(i2,j2), vm_prod(j2,k));`). The *claim* (M17 provides
`vm_prod_reg`) is correct; only the citation is dead. Also violates MANDATE 16 (full-path citations): both
references are bare filenames with no module path.

**Verify**:
```
cd <develop> && wc -l < modules/17_production/flexreg_apr16/equations.gms   -> 15
cd <develop> && rg -n 'vm_prod_reg' modules/17_production/flexreg_apr16/equations.gms
  -> 11:vm_prod_reg(i2,k) =e= sum(cell(i2,j2), vm_prod(j2,k));
```

**Fix**: "Cross-verified with `modules/17_production/flexreg_apr16/equations.gms:10-11` (`q17_prod_reg`
defines `vm_prod_reg`) and `modules/16_demand/sector_may15/equations.gms:20,32,41,52,62,85` (six
`q16_supply_*` equations define `vm_supply`)."

---

## BUG-05 — Minor — `other`

**Doc** `modules/module_21.md:390-397` ("### Core Trade Parameters" table) lists **4** input files, followed
at `:406-408` by:
> "### Bilateral Trade Costs — `[⚠️ bilateral22 only]` … These input files are **not used** in the default
> `selfsuff_reduced` realization."

**Reality**: the default realization reads **six** `$include`d tables, not four. The Core table omits the two
that feed the default realization's cost equations:

```
modules/21_trade/selfsuff_reduced/input.gms:42-46
  table f21_trade_margin(h,kall) Costs of freight and insurance (USD17MER per tDM)
  $include "./modules/21_trade/input/f21_trade_margin.cs3"
modules/21_trade/selfsuff_reduced/input.gms:48-52
  table f21_trade_tariff(h,kall) Specific duty tariffs (USD17MER per tDM)
  $include "./modules/21_trade/input/f21_trade_tariff.cs3"
```

These are the sole data sources for `i21_trade_margin` / `i21_trade_tariff` (`preloop.gms:25,28`), hence for
`q21_cost_trade_margin` / `q21_cost_trade_tariff`. Because the *only* margin/tariff files the doc tabulates
are in the section explicitly labelled "not used in the default realization", a reader following the input
table concludes the default has no margin/tariff file input at all.

**Verify**:
```
cd <develop> && rg -n '\$include|^table|^parameter' modules/21_trade/selfsuff_reduced/input.gms
  -> 6 tables: f21_trade_bal_reduction, f21_self_suff, f21_dom_supply, f21_trade_balanceflow,
     f21_trade_margin, f21_trade_tariff
```

**Fix**: add two rows to the Core Trade Parameters table —
`f21_trade_margin.cs3` | `f21_trade_margin` | Freight + insurance costs | (h,kall) | USD17MER/tDM and
`f21_trade_tariff.cs3` | `f21_trade_tariff` | Specific duty tariffs | (h,kall) | USD17MER/tDM —
citing `modules/21_trade/selfsuff_reduced/input.gms:42-52`, and retitle the later section "Bilateral Trade
Cost **files** — bilateral22 only" so the "not used in the default realization" note is unambiguously scoped
to the `_bilat.cs5` files.

---

## BUG-06 — Minor — `default_value`

**Doc** `modules/module_21.md:753-756` (Limitation 6) and the Configuration Options tables at `:522-531`:
> "**What**: Emergency imports only allowed for wood and woodfuel … **Impact**: Other commodities cannot use
> feasibility valve, may cause infeasibilities"

**Reality**: `k_import21` is a **user-settable run-time switch**, not a hard-coded restriction.
`config/default.cfg:655-657` exposes it explicitly for both self-sufficiency realizations:

```
# * options for `selfsuff_reduced` and `selfsuff_reduced_bilateral22` realizations:
# * Commodities that can have additional imports to maintain feasibility
cfg$gms$k_import21 <- "wood, woodfuel"
```

`scripts/start_functions.R:346` calls `lucode2::manipulateConfig(file.path(ll, "input.gms"), cfg$gms)`, which
rewrites each realization's `input.gms` from `cfg$gms` — i.e. the set body at
`modules/21_trade/selfsuff_reduced/input.gms:12-13` is generated from that config entry.
`CHANGELOG.md:434` records the switch's introduction ("Replaced `cfg$gms$s21_trade_bal_damper` in favour of
`cfg$gms$k_import21`, which allows for additional imports to maintain feasibility"). "wood, woodfuel" is
therefore the **default**, not a structural bound — the capability-vs-default distinction the agent's own
guidance flags as the second-largest measured defect class. The Configuration Options tables omit
`k_import21` entirely.

**Verify**:
```
cd <develop> && rg -n 'k_import21' config/default.cfg
  -> 657:cfg$gms$k_import21 <- "wood, woodfuel"
cd <develop> && rg -n 'manipulateConfig' scripts/start_functions.R
  -> 337, 346 (346 = per-realization input.gms rewrite from cfg$gms)
cd <develop> && rg -n 'k_import21' CHANGELOG.md | head -2
  -> 434, 461 (introduction of cfg$gms$k_import21)
```

**Fix**: add a row to the "Applies to all / default realization" config table —
`k_import21` | Commodities allowed emergency feasibility imports | any subset of `k_trade` |
`wood, woodfuel` (`config/default.cfg:657`) — and reword Limitation 6 to
"By **default** only wood and woodfuel may use the feasibility valve (`cfg$gms$k_import21 <- "wood,
woodfuel"`, `config/default.cfg:657`, written into
`modules/21_trade/selfsuff_reduced/input.gms:12-13` at run start). The set is user-extensible; other
commodities cannot use the valve **unless** it is widened, at `s21_cost_import` = 1500 USD17MER/tDM each."

---

## BUG-07 — Minor — `mechanism`

**Doc** `modules/module_21.md:601`:
> "**Global Production Constraint** (`q21_trade_glo`): Enforces that regional production plus net imports
> equals supply requirements"

**Reality**: `q21_trade_glo` is a **global** inequality with no imports term:

```
modules/21_trade/selfsuff_reduced/equations.gms:12-14
 q21_trade_glo(k_trade)..
  sum(i2 ,vm_prod_reg(i2,k_trade)) =g=
  sum(i2, vm_supply(i2,k_trade)) + sum(ct,f21_trade_balanceflow(ct,k_trade));
```

Three errors in one sentence: (a) both sides are summed over **all** `i2` — it is global, not regional;
(b) there is **no** net-imports term, only `f21_trade_balanceflow`; (c) it is `=g=`, not an equality, which
is the whole point of the comparative-advantage pool (the doc itself says so correctly at `:111` — "allows
production surplus"). Regional/superregional balancing is done by `q21_notrade`, `q21_trade_reg` and
`q21_trade_reg_up`, not here. The correct formula appears on the very next doc line, so this is a summary
that contradicts its own quoted code.

**Verify**:
```
cd <develop> && sed -n '12,14p' modules/21_trade/selfsuff_reduced/equations.gms   (as quoted above)
```

**Fix**: "**Global Production Constraint** (`q21_trade_glo`): global production summed over all regions must
be at least global supply plus the exogenous domestic balance flow — the market-clearing floor for the
comparative-advantage pool. Regional/superregional balancing is enforced separately by `q21_notrade`,
`q21_trade_reg` and `q21_trade_reg_up`."

---

## BUG-08 — Minor — `other`

**Doc** `modules/module_21.md:410-413` (bilateral22 input table), Units column:
> `f21_trade_margin_bilat.cs5` | `f21_trade_margin` | Transport + admin costs | (i_ex,i_im,k) |
> **USD17MER/tDM**

**Reality**: the code declares this table in **USD05MER**:

```
modules/21_trade/selfsuff_reduced_bilateral22/input.gms:71
  parameter f21_trade_margin(i_ex,i_im,kall) Bilateral freight and insurance costs between region pairs (USD05MER per tDM)
```

The tariff table on the same page **is** USD17MER (`input.gms:78`), so the doc has flattened two different
declared unit labels into one. Note the code is itself internally inconsistent — the parameter this feeds,
`i21_trade_margin`, is declared "(USD17MER per tDM)" at `selfsuff_reduced_bilateral22/declarations.gms:9`,
with no conversion applied in `preloop.gms:12`. The doc should report the code's label, not silently
normalise it.

**Verify**:
```
cd <develop> && rg -n 'f21_trade_margin|f21_trade_tariff' modules/21_trade/selfsuff_reduced_bilateral22/input.gms
  -> 71: ... (USD05MER per tDM)      78: ... (USD17MER per tDM)
cd <develop> && rg -n 'i21_trade_margin' modules/21_trade/selfsuff_reduced_bilateral22/declarations.gms
  ->  9: i21_trade_margin(i_ex,i_im,k_trade) ... (USD17MER per tDM)
```

**Fix**: set the margin row's Units to "USD05MER/tDM **as declared** (`input.gms:71`)" and add a footnote:
"⚠️ the downstream parameter `i21_trade_margin` is declared USD17MER/tDM
(`selfsuff_reduced_bilateral22/declarations.gms:9`) and `preloop.gms:12` copies the values with no unit
conversion — an unresolved inconsistency in the code, not in this doc."

---

## BUG-09 — Informational — `mechanism`

**Doc** `modules/module_21.md:657`:
> "The coupled system of equations forms a square system (# variables = # equations) with unique solution"

**Reality**: MAgPIE is a **nonlinear optimization**, not a square algebraic system. Of module 21's nine
default equations, **eight are inequalities** (`=g=` ×7, `=l=` ×1) and only `q21_excess_supply` is `=e=`
(relational operators at `modules/21_trade/selfsuff_reduced/equations.gms:13,19,32,40,48,57,63,70,77` —
only line 57 is `=e=`). An inequality-dominated
constraint set cannot be square, and the constraints alone do not determine a unique point — the objective
`vm_cost_glo` (`modules/11_costs/default/equations.gms:10`) does the selecting, minimised by CONOPT4
(`modules/80_optimization/nlp_apr17/solve.gms:14`; default `cfg$gms$optimization <- "nlp_apr17"`,
`config/default.cfg:2303`). The neighbouring "(CONOPT/IPOPT)" at `:658` is defensible — `nlp_ipopt` is a real
alternative realization (`modules/80_optimization/nlp_ipopt/solve.gms:13`) — but it is not the default and is
not labelled as an alternative.

**Verify**:
```
cd <develop> && rg -c '=e=' modules/21_trade/selfsuff_reduced/equations.gms   -> 1
cd <develop> && rg -c '=g=|=l=' modules/21_trade/selfsuff_reduced/equations.gms -> 8
cd <develop> && rg -n 'gms\$optimization' config/default.cfg   -> 2303: "nlp_apr17"
```

**Fix**: "All three modules' variables are in the **same** `SOLVE` statement, so the coupling is resolved
simultaneously rather than iteratively. The system is not square — 8 of module 21's 9 equations are
inequalities — so the solution is pinned by cost minimisation of `vm_cost_glo`, solved by CONOPT4
(`modules/80_optimization/nlp_apr17/solve.gms:14`; `nlp_ipopt` is a non-default alternative)."

---

## BUG-10 — Informational — `citation`

**Doc** `modules/module_21.md:798` ("Verified Against"):
> "`../modules/21_trade/selfsuff_reduced_bilateral22/{declarations,equations,preloop,**presolve**,postsolve,
> sets,input,realization}.gms`"

**Reality**: `selfsuff_reduced_bilateral22/presolve.gms` **does not exist** — it was deleted, which this same
doc states twice (`:292` "its `presolve.gms` was deleted"; `:499` "The realization's `presolve.gms` was
**removed**"). The realization's phase list (`selfsuff_reduced_bilateral22/realization.gms:68-74`) has no
presolve include. A provenance list that names a file the doc elsewhere says is gone undercuts the
verification badge.

**Verify**:
```
cd <develop> && ls modules/21_trade/selfsuff_reduced_bilateral22/
  -> declarations.gms equations.gms input input.gms postsolve.gms preloop.gms realization.gms
     scaling.gms sets.gms trade_pools.png     (no presolve.gms)
cd <develop> && rg -n 'phase' modules/21_trade/selfsuff_reduced_bilateral22/realization.gms
  -> 68-74: sets, declarations, input, equations, scaling, preloop, postsolve  (no presolve)
```

**Fix**: drop `presolve` from the bilateral22 brace-list; add `scaling.gms` (which exists and is not
listed).

---

## Deferred (not flagged — insufficient evidence, or judgment not code-checkable)

1. `module_21.md:690-692` "`vm_prod_reg`, which M21 **writes into** but `17_production` owns". Module 21
   never assigns `vm_prod_reg` (no `.fx`/`.l`/`.lo`, and no `=e=` with it on the LHS); it appears on the LHS
   of `=g=`/`=l=` **constraints** at `selfsuff_reduced/equations.gms:13,19,32,40`. Strictly, that is
   constraining, not populating. However `audit/integrated/depth_rolemap.json` lists `21` under
   `populated_by` for `vm_prod_reg` (its heuristic appears to treat any LHS position as populate — it also
   lists `18`, which only reads). Doc and role map agree, so I am not flagging; but the role map's
   `populated_by` for `vm_prod_reg` looks noisy and may deserve a separate check of the generator script.
2. `module_21.md:567` "Trade costs scaled to ~1-100 range for solver" — depends on solved magnitudes; needs
   a GDX, not readable from source.
3. `module_21.md:731` cites `realization.gms:22-23` as the source for Limitation 1 ("Fixed Trade Patterns").
   Lines 22-23 define `f21_self_suff`; the explicit `@limitations` statement that matches the claim is at
   `selfsuff_reduced/realization.gms:33-34`. Partial support, small drift — below my flagging bar.
4. `module_21.md:6` "Total Lines: ~79 (equations.gms)" — file is 78 lines; the tilde covers it.
5. `module_21.md:142` / `:177` say "**Regional** production" for `q21_trade_reg` / `q21_trade_reg_up`, which
   are indexed on `h2` (superregional). The quoted GAMS and Limitation 4 (`:743-746`) both state this
   correctly, so I read it as loose prose rather than a defect.
6. `module_21.md:520` lists `s21_trade_scenario_adjustments` among switches "added" in the sentence directly
   after "verified against `config/default.cfg`". It is in
   `selfsuff_reduced_bilateral22/input.gms:26` but **not** in `default.cfg`. Ambiguous antecedent
   ("added" to the module vs to the config) — flagged only obliquely via BUG-02's fix text.
7. `module_21.md:394-397` / `:158-161` abbreviate declared domains (`f21_self_suff(t,h,k)` for the declared
   `f21_self_suff(t_all,h,kall)`; likewise `f21_trade_balanceflow`). `t` vs `t_all` and `k` vs `kall` are
   genuinely different sets, but the doc uses this shorthand consistently and the equation blocks show the
   real indices — a house-style question for the maintainers, not a defect I will assert.
