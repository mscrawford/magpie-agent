# R61 depth audit — `modules/module_21.md` — lens: `declare_populate`

**Auditor**: adversarial depth-first, declaring/populating side
**Ground truth**: MAgPIE `develop` read-only worktree (HEAD `2c02843ec`)
**Default realization**: `selfsuff_reduced` (`config/default.cfg:653` → `cfg$gms$trade <- "selfsuff_reduced"`) — verified
**Claims verified**: ~95
**Bugs found**: 11 (0 Critical, 0 Major, 9 Minor, 2 Informational)

---

## Headline: the attribution core of this doc is CLEAN

The lens's primary target — who DECLARES / POPULATES / READS each interface variable, and whether
the equation bodies match the doc's described formulas — came back correct on every load-bearing
claim. This is worth stating explicitly, because it is the class that historically propagates.

Verified against `audit/integrated/depth_rolemap.json` **and** independently re-grepped
(both `NAME(` and `NAME.` forms, per-module, with positive controls):

| Variable | Doc claim | Code | Verdict |
|---|---|---|---|
| `vm_cost_trade_tariff` | declared M21, consumed **only** by M11 | declared `modules/21_trade/selfsuff_reduced/declarations.gms:21`; read_by = {11, 21} | ✅ |
| `vm_cost_trade_margin` | declared M21, consumed **only** by M11 | `declarations.gms:22`; read_by = {11, 21} | ✅ |
| `vm_cost_trade_feasibility` | declared M21, consumed **only** by M11 | `declarations.gms:23`; read_by = {11, 21} | ✅ |
| `vm_prod_reg` | declared/owned by `17_production`; M21 writes into it; 8 other readers **(16, 17, 18, 20, 38, 50, 70, 71)** | declared `17_production`; readers = {16,17,18,20,21,38,50,70,71} | ✅ exact |
| `vm_supply` | provided by M16 | declared `16_demand`, populated by 16 only | ✅ |

All three `vm_cost_trade_*` are declared as positive variables in **all three** realizations
(`selfsuff_reduced/declarations.gms:21-23`, `exo/declarations.gms:15-17`,
`selfsuff_reduced_bilateral22/declarations.gms:25-27`) — as the doc states — and all three are
summed individually into `q11_cost_reg` at `modules/11_costs/default/equations.gms:30-32`
(cite verified line-exact; `cfg$gms$costs <- "default"`).

**All 9 default-realization equation bodies match the doc verbatim**, and every one of the nine
`equations.gms:NN-NN` citations is line-exact (12-14, 18-19, 31-35, 39-42, 47-51, 56-58, 62-65,
69-72, 76-78). Equation counts are mechanically confirmed 9 / 3 / 9.
The `m21_baseline_production` macro expansion and its cite `core/macros.gms:115-119` are exact
(the file is 119 lines; the macro is its last statement).

Also verified clean: all four `preloop.gms` algorithm cites (11-19, 27-31, 33-34, 36-38);
`presolve.gms:11-12`; `scaling.gms:8-10` plus the "equation scaling commented out" claim;
`exo/presolve.gms:10`; the absence of `selfsuff_reduced_bilateral22/presolve.gms`;
all 3 default + all 10 bilateral22 scalar defaults; `k_notrade`=8 / `k_trade`=33 /
`k_hardtrade21`=16 with correct membership; the "`i21_exp_shr` is computed, not file-read" note;
and the whole "Config note" at doc:552 (`s21_trade_bal_damper` present in cfg but consumed by no
`.gms`; `c21_trade_scenario` only in a bilateral22 `realization.gms:37` comment) — all true.

The 11 findings below are peripheral: citation hygiene, one omitted upstream module, one omitted
input-file pair, and four places where prose contradicts the doc's own (correct) formulas or
describes bilateral22 behaviour as if it were the default.

---

## BUG-01 — `config/default.cfg:644-708` citation is drifted at both ends

- **Severity**: Minor · **Class**: citation
- **Doc**: `module_21.md:520` (repeated at `module_21.md:800`)
- **Claim**: "Defaults below verified against `config/default.cfg:644-708` (2026-05)."
- **Reality**: The `21_trade` block runs **647-711**. Line 644 is inside the *20_processing*
  block (`# * Mixed assumes equal shares of methane, sugar, cellulose and hydrogen`); line 708 is
  blank. `cfg$gms$s21_min_trade_margin_forestry <- 62` — one of the four defaults the table
  immediately below asserts — sits at **711**, outside the cited range.
- **Evidence**: `config/default.cfg:647` (block header), `config/default.cfg:711`
- **Verify**: `grep -n '21_trade\|s21_min_trade_margin_forestry' config/default.cfg`
  → `647:# ***---------------------    21_trade ---...`, `711:cfg$gms$s21_min_trade_margin_forestry <- 62`;
  `sed -n '644p;708p' config/default.cfg` → module-20 comment / blank
- **Fix**: Change both occurrences to `config/default.cfg:647-711`.

## BUG-02 — cite to `Module 17 equations.gms:17`; that file has 15 lines

- **Severity**: Minor · **Class**: citation
- **Doc**: `module_21.md:444`
- **Claim**: "**Source**: Cross-verified with Module 17 `equations.gms:17` and Module 16 `equations.gms`"
- **Reality**: `17_production` has exactly one realization (`flexreg_apr16`, and it is the config
  default), whose `equations.gms` is **15 lines** long. `vm_prod_reg` is defined at line **11**
  (`q17_prod_reg(i2,k) .. vm_prod_reg(i2,k) =e= sum(cell(i2,j2), vm_prod(j2,k));`, opening at
  line 10). Line 17 does not exist.
- **Evidence**: `modules/17_production/flexreg_apr16/equations.gms:10-11`
- **Verify**: `cat -n modules/17_production/flexreg_apr16/equations.gms` → 15 lines,
  `vm_prod_reg` at 11; `ls modules/17_production/` → `flexreg_apr16  module.gms`
- **Fix**: `modules/17_production/flexreg_apr16/equations.gms:10-11`.

## BUG-03 — verification footer lists a bilateral22 `presolve.gms` the doc itself says was deleted

- **Severity**: Minor · **Class**: citation
- **Doc**: `module_21.md:798`
- **Claim**: "`../modules/21_trade/selfsuff_reduced_bilateral22/{declarations,equations,preloop,presolve,postsolve,sets,input,realization}.gms`"
- **Reality**: `selfsuff_reduced_bilateral22/` contains no `presolve.gms`. The doc states this
  correctly twice elsewhere (`module_21.md:292`, `:499`: "its `presolve.gms` was deleted /
  removed"), so the footer is internally self-contradictory.
- **Evidence**: `modules/21_trade/selfsuff_reduced_bilateral22/` (no `presolve.gms`)
- **Verify**: `ls modules/21_trade/selfsuff_reduced_bilateral22/presolve.gms` → `No such file or
  directory`; positive control `ls modules/21_trade/selfsuff_reduced/presolve.gms` → found
- **Fix**: Drop `presolve` from the bilateral22 brace list (leave it in the `selfsuff_reduced` and
  `exo` lists, where the file exists).

## BUG-04 — "depends on 2 modules" omits `09_drivers` (`sm_fix_SSP2`)

- **Severity**: Minor · **Class**: attribution_read
- **Doc**: `module_21.md:623` ("provides to **1 module**, depends on **2 modules**") and
  `module_21.md:628` ("**Depends On** (2 direct dependencies)")
- **Claim**: M21's upstream set is exactly {16_demand, 17_production}.
- **Reality**: the default realization also reads the interface scalar `sm_fix_SSP2` at
  `modules/21_trade/selfsuff_reduced/preloop.gms:12`, and `sm_fix_SSP2` is declared **only** in
  `modules/09_drivers/aug17/input.gms:22` (`/ 2025 /`) — nowhere in `core/`. It is the switch that
  selects between the historical `l909090r808080` regime and `%c21_trade_liberalization%`, i.e. it
  is load-bearing for the doc's own Algorithm 1. bilateral22 reads it in five more places.
- **Caveat (stated so the reader can size this)**: `audit/integrated/depth_rolemap.json` indexes
  only `vm_/pm_/im_/fm_/pcm_` (139 vars, zero `sm_` entries), so the "2" may reflect a
  variables-only counting convention rather than an error. The doc's wording is
  module-level ("depends on 2 modules"), which is what makes it checkable and wrong.
- **Evidence**: `modules/21_trade/selfsuff_reduced/preloop.gms:12`;
  `modules/09_drivers/aug17/input.gms:22`
- **Verify**: `rg -n 'sm_fix_SSP2' --glob '*.gms' .` → only `modules/09_drivers/aug17/input.gms:22`
  declares it; positive control `rg -n -o 'sm_[a-z_0-9]+' core/` → `core/declarations.gms:9:sm_intersolve`
  (proves the search reaches `core/`, so the absence there is real)
- **Fix**: Either add "3. **Module 09 (Drivers)** — `sm_fix_SSP2` (read in `preloop.gms:12`, gates
  the trade-liberalization regime switch)" and change the count to 3, or state the convention
  explicitly ("2 interface *variables* upstream; plus the `sm_fix_SSP2` scalar from 09_drivers").

## BUG-05 — the default realization's two trade-cost input files are missing from the input table

- **Severity**: Minor · **Class**: other (omission)
- **Doc**: `module_21.md:392-397` ("### Core Trade Parameters" table, 4 rows)
- **Claim**: implicitly, that the default realization's core inputs are
  `f21_trade_self_suff.cs3`, `f21_trade_domestic_supply.cs3`, `f21_trade_bal_reduction.cs3`,
  `f21_trade_balanceflow.cs3`.
- **Reality**: `selfsuff_reduced` also reads `f21_trade_margin.cs3` → `f21_trade_margin(h,kall)`
  and `f21_trade_tariff.cs3` → `f21_trade_tariff(h,kall)`
  (`modules/21_trade/selfsuff_reduced/input.gms:42-52`; both listed in
  `modules/21_trade/input/files`). These are the *only* sources for `i21_trade_margin` /
  `i21_trade_tariff`, i.e. for two of the three cost equations the doc documents. The only place
  the doc tabulates those two parameter names is the "`[⚠️ bilateral22 only]`" table that it
  explicitly labels "**not used** in the default `selfsuff_reduced` realization"
  (`module_21.md:408`), so a reader is actively steered away from the default's real inputs.
- **Evidence**: `modules/21_trade/selfsuff_reduced/input.gms:42-52`; `modules/21_trade/input/files`
- **Verify**: `sed -n '42,52p' modules/21_trade/selfsuff_reduced/input.gms` → both `table`
  declarations with `$include "./modules/21_trade/input/f21_trade_{margin,tariff}.cs3"`;
  `cat modules/21_trade/input/files` → lists both `.cs3` files
- **Fix**: Add two rows to the Core table: `f21_trade_margin.cs3` | `f21_trade_margin` | Costs of
  freight and insurance | (h,kall) | USD17MER/tDM; and `f21_trade_tariff.cs3` | `f21_trade_tariff`
  | Specific duty tariffs | (h,kall) | USD17MER/tDM.

## BUG-06 — `q21_trade_glo` prose describes a regional equality; the equation is a global inequality

- **Severity**: Minor · **Class**: mechanism
- **Doc**: `module_21.md:601`
- **Claim**: "**Global Production Constraint** (`q21_trade_glo`): Enforces that regional production
  plus net imports equals supply requirements"
- **Reality**: `q21_trade_glo(k_trade)` sums over **all** `i2` on both sides and is `=g=`, not
  `=e=`; there is no regional term and no net-import term anywhere in it. The doc's own formula on
  the very next line (`module_21.md:602`) is correct, and its Equations §1
  (`module_21.md:102`, "Global production ≥ global supply + balance flows") is correct — so this is
  one stray prose sentence contradicting two correct statements of the same equation.
- **Evidence**: `modules/21_trade/selfsuff_reduced/equations.gms:12-14`
- **Verify**: `sed -n '12,14p' modules/21_trade/selfsuff_reduced/equations.gms` →
  `sum(i2 ,vm_prod_reg(i2,k_trade)) =g= sum(i2, vm_supply(i2,k_trade)) + sum(ct,f21_trade_balanceflow(ct,k_trade));`
- **Fix**: "Enforces that **global** production is **at least** global supply plus the domestic
  balance flows."

## BUG-07 — testing protocol asserts a strict global equality the model does not enforce

- **Severity**: Minor · **Class**: formula
- **Doc**: `module_21.md:667`
- **Claim**: "✅ Verify food balance holds: `sum(i, vm_prod_reg(i,k)) = sum(i, vm_supply(i,k))`"
- **Reality**: the binding constraint is `=g=` **and** carries an additive
  `sum(ct,f21_trade_balanceflow(ct,k_trade))` on the demand side. A modifier running this check
  literally would see it fail on any commodity with a non-zero balance flow, or whenever the
  optimum sits off the constraint. The next bullet (`module_21.md:668`) states the `>=` form
  correctly but also drops the balanceflow term.
- **Evidence**: `modules/21_trade/selfsuff_reduced/equations.gms:12-14`
- **Verify**: same as BUG-06 — the operator is `=g=` and the RHS includes
  `sum(ct,f21_trade_balanceflow(ct,k_trade))`
- **Fix**: Replace the first bullet with the enforced relation:
  `sum(i, vm_prod_reg.l(i,k)) >= sum(i, vm_supply.l(i,k)) + f21_trade_balanceflow(t,k)`, and delete
  the equality bullet (or relabel it "economic expectation, not an enforced identity").

## BUG-08 — Limitation 3 is titled "Bilateral Costs Are Static"; in the default realization they are superregional, not bilateral

- **Severity**: Minor · **Class**: realization
- **Doc**: `module_21.md:738-741`
- **Claim**: "### 3. Bilateral Costs Are Static … **Where**: `i21_trade_margin`,
  `i21_trade_tariff` set in preloop"
- **Reality**: in `selfsuff_reduced` both are declared `(h,k_trade)` — superregional, one rate per
  super-region per commodity, with no region-pair dimension. The doc itself says so at
  `module_21.md:24` ("Margins and tariffs are applied at the superregional level `(h,k)` — **not**
  bilateral between region pairs"). Only bilateral22 declares them bilaterally.
- **Evidence**: `modules/21_trade/selfsuff_reduced/declarations.gms:11-12`
  (`i21_trade_margin(h,k_trade)`, `i21_trade_tariff(h,k_trade)`) vs
  `modules/21_trade/selfsuff_reduced_bilateral22/declarations.gms:9-10`
  (`i21_trade_margin(i_ex,i_im,k_trade)`, `i21_trade_tariff(t_all,i_ex,i_im,k_trade)`)
- **Verify**: `sed -n '11,12p' modules/21_trade/selfsuff_reduced/declarations.gms` → both `(h,k_trade)`
- **Fix**: Retitle to "Trade Costs Are Static (and superregional in the default realization)".

## BUG-09 — Limitation 10 says tariffs and margins "can fade out"; the default realization has no fade

- **Severity**: Minor · **Class**: realization (capability vs default)
- **Doc**: `module_21.md:775`
- **Claim**: "**Where**: Tariffs and margins can fade out but not change structurally"
- **Reality**: in `selfsuff_reduced` the entire tariff logic is a binary on/off switch
  (`preloop.gms:27-31`) writing a **time-invariant** `i21_trade_tariff(h,k_trade)`; margins are
  never faded in **any** realization. The linear tariff fade exists only in bilateral22
  (`selfsuff_reduced_bilateral22/preloop.gms:60-72`, tariffs only), and the doc says exactly this
  at `module_21.md:341` and `:548` — so Limitation 10 imports a non-default capability into the
  default description. The old binary `s21_trade_tariff_fadeout` no longer exists anywhere.
- **Evidence**: `modules/21_trade/selfsuff_reduced/preloop.gms:27-31`;
  `modules/21_trade/selfsuff_reduced/declarations.gms:12` (no time index)
- **Verify**: `rg -n 's21_trade_tariff_fadeout' .` → no matches (absent);
  `sed -n '27,31p' modules/21_trade/selfsuff_reduced/preloop.gms` → `if ((s21_trade_tariff=1) … =
  f21_trade_tariff(h,k_trade); elseif (s21_trade_tariff=0) … = 0;)` — no interpolation
- **Fix**: "**Where**: in the default `selfsuff_reduced`, tariffs are an on/off switch and margins
  are fixed; only bilateral22 can fade tariffs linearly towards `s21_trade_tariff_factor`."

## BUG-10 — bilateral22 `f21_trade_margin` unit/description do not match the code declaration

- **Severity**: Informational · **Class**: other
- **Doc**: `module_21.md:412`
- **Claim**: "`f21_trade_margin_bilat.cs5` | `f21_trade_margin` | Transport + admin costs |
  (i_ex,i_im,k) | **USD17MER/tDM**"
- **Reality**: `parameter f21_trade_margin(i_ex,i_im,kall) Bilateral freight and insurance costs
  between region pairs (**USD05MER** per tDM)`. Two mismatches: the currency-year label and
  "transport + admin" vs "freight and insurance". Note the code is itself inconsistent here —
  `i21_trade_margin`, which is assigned straight from this parameter, is declared `USD17MER per
  tDM` (`selfsuff_reduced_bilateral22/declarations.gms:9`) — so the stale side may be the code
  comment. Reported as Informational because I cannot determine which label is correct without the
  input-data revision.
- **Evidence**: `modules/21_trade/selfsuff_reduced_bilateral22/input.gms:71`
- **Verify**: `sed -n '71p' modules/21_trade/selfsuff_reduced_bilateral22/input.gms` → `... (USD05MER per tDM)`
- **Fix**: Set the description to "Bilateral freight and insurance costs" and either write
  `USD05MER/tDM (as labelled in input.gms:71; note i21_trade_margin is declared USD17MER)` or raise
  the inconsistency upstream.

## BUG-11 — Limitation 6 presents a configurable default as a hard model limit

- **Severity**: Informational · **Class**: default_value
- **Doc**: `module_21.md:753-756`
- **Claim**: "**What**: Emergency imports only allowed for wood and woodfuel … **Impact**: Other
  commodities cannot use feasibility valve, may cause infeasibilities"
- **Reality**: `k_import21` is exposed as a run-configuration switch —
  `config/default.cfg:657: cfg$gms$k_import21 <- "wood, woodfuel"`, sitting under the comment
  "`# * options for selfsuff_reduced and selfsuff_reduced_bilateral22 realizations: # *
  Commodities that can have additional imports to maintain feasibility`". So `wood, woodfuel` is
  the **default** membership, not a structural limit; the `input.gms:12-13` literal the doc cites
  is the default that config overrides.
- **Evidence**: `config/default.cfg:655-657`;
  `modules/21_trade/selfsuff_reduced/input.gms:12-13`
- **Verify**: `grep -n 'k_import21' config/default.cfg` → `657:cfg$gms$k_import21 <- "wood, woodfuel"`
- **Fix**: "**What**: by default the feasibility valve is restricted to wood and woodfuel
  (`cfg$gms$k_import21`, `config/default.cfg:657`); other commodities can be added via config, but
  are excluded in a default run."

---

## Deferred (unverified — no bug filed)

1. Whether `cfg$gms$k_import21` is actually substituted into the module's `input.gms` at
   run-configure time (the lucode2 injection path was not inspected). Only the `default.cfg`
   exposure was verified. `s21_trade_bal_damper` is a live counterexample of a `cfg$gms$` entry in
   this same block with **no** consuming `.gms` code — hence BUG-11 is filed only as Informational.
2. Which side of the `USD05MER` / `USD17MER` mismatch in BUG-10 is stale — requires the input-data
   revision, not resolvable from source.
3. The doc's PR-#866 historical narrative (that `vm_cost_trade`, `v21_cost_trade_reg`,
   `q21_cost_trade_reg`, `q21_cost_trade`, `f21_exp_shr`, `q21_trade_bilat`,
   `s21_trade_tariff_fadeout` were removed by that specific PR). I confirmed all of these names are
   **absent** from current `develop`, and that CHANGELOG `[4.14.0] - 2026-05-05` carries
   "**21_trade** New implementation of bilateral trade realization, based on import-supply-ratio",
   but I did not attribute the removals to PR #866 via git archaeology.
4. The doc dates the bilateral22 feasibility-valve bugfix as "2026-05"; the CHANGELOG places it in
   `[Unreleased]` (i.e. after the 2026-05-05 4.14.0 release). Too weak to file.
5. Provenance stamp `develop @ee98739fd` (`module_21.md:623`): the commit exists (Merge PR #887) but
   predates HEAD `2c02843ec`. I re-derived the connectivity numbers against HEAD rather than
   auditing whether they changed in between.
6. Dimension shorthand used throughout the doc (`(t,h,k)` where code declares `(t_all,h,kall)`) is
   treated as the doc's accepted abbreviation convention, not flagged.
7. `module_21.md:731` cites `realization.gms:22-23` for Limitation 1; the `@limitations` block is
   actually at `realization.gms:33-34`, but 22-23 does discuss self-sufficiency ratios. Adjacent
   and topical — not filed.
8. Stale identifier `f21_exp_shr` in the **code** comment `selfsuff_reduced/realization.gms:26`
   (the parameter is `i21_exp_shr`, computed in preloop). This is a source-code defect, not a doc
   defect — the doc gets it right at `module_21.md:218` and `:399`. Noted for the maintainers.
