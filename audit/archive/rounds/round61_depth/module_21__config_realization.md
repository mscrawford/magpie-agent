# R61 depth audit — `modules/module_21.md` — lens: `config_realization`

**Auditor**: adversarial depth-first, single-doc.
**Ground truth**: MAgPIE `develop` read-only worktree (config + `modules/21_trade/**`, `modules/11_costs/default`, `core/macros.gms`, `scripts/start_functions.R`).
**Attribution ground truth**: `audit/integrated/depth_rolemap.json`.
**Claims verified**: ~95 (realization names/default, 9+3+9 equation formulas and their line citations, 14 config scalars/switches and defaults, 4 set definitions + member counts, 5 interface-variable role assignments, 8 input-file declarations, macro expansion, M11 consumption, dependency counts, all preloop/presolve/scaling/postsolve citations).

**Headline**: the doc's core is in good shape under this lens. Default realization is correct and led with (`cfg$gms$trade <- "selfsuff_reduced"`, `config/default.cfg:653`); all three realization directory names are real; all 9 default-realization equation formulas and their `file:line` citations are exact against current develop; the three `vm_cost_trade_*` interface variables and their sole M11 consumer match the role map and a both-endpoints grep; the "9 modules reached" blast-radius figure (M11 + 8 `vm_prod_reg` readers: 16, 17, 18, 20, 38, 50, 70, 71) matches the role map exactly. No Critical found.

11 defects confirmed: 2 Major, 8 Minor, 1 Informational.

---

## Verified-correct (no action) — recorded so the next round does not re-audit

| Claim | Doc line | Verification |
|---|---|---|
| Default realization `selfsuff_reduced` | 4, 11-12 | `config/default.cfg:653` |
| Realization dirs `exo`, `selfsuff_reduced`, `selfsuff_reduced_bilateral22` | 4, 466 | `ls modules/21_trade/` |
| Equation counts 9 / 3 / 9 | 7, 468, 785 | `declarations.gms` equations blocks of each realization |
| All 9 default equation formulas + line ranges (12-14, 18-19, 31-35, 39-42, 47-51, 56-58, 62-65, 69-72, 76-78) | 95-279 | byte-exact vs `modules/21_trade/selfsuff_reduced/equations.gms` |
| `m21_baseline_production` at `core/macros.gms:115-119`, expansion | 144-150 | exact |
| `vm_cost_trade_*` declared M21, populated M21, read by M11 only | 425-435, 626 | rolemap + `modules/11_costs/default/equations.gms:30-32` |
| `vm_prod_reg` other readers = 16,17,18,20,38,50,70,71 (8) | 690-692 | rolemap `read_by` minus 21 |
| `s21_trade_tariff`=1, `s21_cost_import`=1500, `s21_min_trade_margin_forestry`=62, `c21_trade_liberalization`=`l909090r808080` | 526-529 | `default.cfg:697,659,711,673` + `selfsuff_reduced/input.gms:17-19,8` |
| All 10 bilateral22 scalars + defaults, `input.gms:16-27` | 533-546 | exact |
| bilateral22 parameter dimensions (6 rows) | 507-512 | `selfsuff_reduced_bilateral22/declarations.gms:9-14` |
| `s21_trade_bal_damper` present in cfg but unused by any `.gms` | 552 | repo-wide `rg` → only `default.cfg:676` + CHANGELOG |
| `s21_trade_tariff_fadeout`, `vm_cost_trade`, `v21_cost_trade_reg`, `q21_trade_bilat` all removed | 14, 458, 501, 548 | repo-wide `rg` → 0 hits in `modules/` and `config/` |
| bilateral22 has no `presolve.gms` (phases list omits presolve) | 292, 435, 499 | `ls` + `realization.gms:68-74` |
| exo fixes `vm_cost_trade_feasibility.fx(i)=0` at `exo/presolve.gms:10` | 435, 482 | exact |
| Set counts: `k_notrade`=8, `k_trade`=33, `k_hardtrade21`=16 | 61, 70, 76 | `selfsuff_reduced/sets.gms:11-29` |
| M21 reads only `vm_prod_reg`, `vm_supply` (2 upstream modules) | 623, 628-630 | `rg -o` over the whole realization dir: only `vm_supply`, `vm_prod_reg`, own `vm_cost_trade_*`, `sm_fix_SSP2` |
| Land / water / carbon non-participation | 613-615 | no `vm_land`/`vm_carbon_stock`/water vars anywhere in M21 |

---

## Bugs

### B1 — Major — `default_value` — `cfg$gms$k_import21` is an undocumented config switch, and the doc states a hard limit where a default exists

**Doc** `module_21.md:756` (Limitation 6), reinforced at `:377-384` and by omission at `:516-531`:
> "**Impact**: Other commodities cannot use feasibility valve, may cause infeasibilities"

and Algorithm 4 (`:377-380`) presents the set as fixed code:
> "**Allowed Commodities** (`input.gms:12-13` …): `k_import21(k_trade) = / wood, woodfuel /`"

**Reality**: `k_import21` is a first-class user config switch with a documented default.
- `config/default.cfg:655-657`:
  ```
  # * options for `selfsuff_reduced` and `selfsuff_reduced_bilateral22` realizations:
  # * Commodities that can have additional imports to maintain feasibility
  cfg$gms$k_import21 <- "wood, woodfuel"
  ```
- The value is written into every realization's `input.gms` at run start: `scripts/start_functions.R:340-349` loops all module realization dirs and calls `lucode2::manipulateConfig(file.path(ll, "input.gms"), cfg$gms)` — which is exactly how `/ wood, woodfuel /` at `modules/21_trade/selfsuff_reduced/input.gms:13` gets its content.
- `CHANGELOG.md:434` documents it as a deliberate user-facing replacement: "Replaced `cfg$gms$s21_trade_bal_damper` in favour of `cfg$gms$k_import21`, which allows for additional imports to maintain feasibility".

So "wood, woodfuel" is the **default**, not a capability boundary. A reader wanting a feasibility valve on, say, `livst_rum` would follow this doc into editing GAMS source when the supported route is a one-line config change. This is the capability-vs-default class AGENT.md flags as the second-largest measured defect class — inverted (a default asserted as a hard limit).

**Verify**:
```
rg -n "k_import21" <develop>
→ config/default.cfg:657
  CHANGELOG.md:434,461
  modules/21_trade/selfsuff_reduced/input.gms:12         (set decl)
  modules/21_trade/selfsuff_reduced/preloop.gms:37,38    (.lo/.up bounds)
  modules/21_trade/selfsuff_reduced_bilateral22/input.gms:12
  modules/21_trade/selfsuff_reduced_bilateral22/preloop.gms:127,128
awk 'NR>=340 && NR<=349' scripts/start_functions.R
→ lucode2::manipulateConfig(file.path(ll, "input.gms"), cfg$gms)
```

**Fix**:
1. Add a row to the "Applies to all / default realization" table (`:522-529`):
   `| cfg$gms$k_import21 | Commodities eligible for feasibility imports (applies to selfsuff_reduced and selfsuff_reduced_bilateral22) | any subset of k_trade | wood, woodfuel |` with citation `config/default.cfg:657`.
2. Reword Limitation 6 (`:753-756`) to: "**What**: By default (`cfg$gms$k_import21 <- "wood, woodfuel"`, `config/default.cfg:657`) emergency imports are enabled only for wood and woodfuel. **Impact**: with the default config, other commodities have `v21_import_for_feasibility` fixed at 0 (`preloop.gms:36`) and cannot use the valve; the set is user-configurable, so this is a default rather than a structural limit."
3. In Algorithm 4 (`:377`), note that the set literal is rewritten from `cfg$gms$k_import21` at run start.

---

### B2 — Major — `mechanism` — "square system (# variables = # equations) with unique solution" is false; MAgPIE is a cost-minimizing NLP

**Doc** `module_21.md:657`:
> "The coupled system of equations forms a square system (# variables = # equations) with unique solution"

**Reality**: MAgPIE resolves the C5 cycle by *optimization*, not by solving a determined equation system.
- `modules/80_optimization/nlp_apr17/solve.gms:34`: `solve magpie USING nlp MINIMIZING vm_cost_glo;` (default realization — `config/default.cfg:2303`, `cfg$gms$optimization <- "nlp_apr17"`).
- 8 of M21's 9 equations are *inequalities* (`=g=` / `=l=`); only `q21_excess_supply` is `=e=` (`modules/21_trade/selfsuff_reduced/equations.gms:12,18,31,39,47,56,62,69,76`). An inequality-constrained NLP is by construction not square, has no equation-count/variable-count identity, and its optimum need not be unique.

The surrounding claim that all variables are solved in one SOLVE (Type 2, simultaneous) is correct — only the "square system / unique solution" justification is wrong.

**Verify**:
```
rg -n "solve magpie" modules/80_optimization/nlp_apr17/solve.gms
→ 34: solve magpie USING nlp MINIMIZING vm_cost_glo;
grep -n "=e=\|=g=\|=l=" modules/21_trade/selfsuff_reduced/equations.gms
→ 8 inequality constraints, 1 equality (line 57)
```

**Fix**: replace the bullet with: "All coupled variables (`vm_supply`, `vm_prod_reg`, `v21_excess_prod`, `v21_excess_dem`) are solved in the same `solve magpie USING nlp MINIMIZING vm_cost_glo` statement (`modules/80_optimization/nlp_apr17/solve.gms:34`). The cycle is closed by cost minimization subject to the trade inequalities, not by a determined square system; the optimum is not guaranteed unique."

---

### B3 — Minor — `citation` — verification footer lists a file that does not exist

**Doc** `module_21.md:798`:
> "`../modules/21_trade/selfsuff_reduced_bilateral22/{declarations,equations,preloop,presolve,postsolve,sets,input,realization}.gms`"

**Reality**: `selfsuff_reduced_bilateral22/presolve.gms` does not exist and the realization declares no presolve phase — a fact the doc itself asserts three times (`:292`, `:435`, `:499`). Internal contradiction.

**Verify**:
```
ls modules/21_trade/selfsuff_reduced_bilateral22/presolve.gms
→ No such file or directory
grep -n "phase" modules/21_trade/selfsuff_reduced_bilateral22/realization.gms
→ 68-74: sets, declarations, input, equations, scaling, preloop, postsolve  (no presolve)
```

**Fix**: drop `presolve` from the bilateral22 brace list (optionally add `scaling`, which does exist).

---

### B4 — Minor — `citation` — `config/default.cfg:644-708` is the wrong line range

**Doc** `module_21.md:520` and `:800`:
> "Defaults below verified against `config/default.cfg:644-708`"

**Reality**: the `21_trade` block is **647-712** (`# ***--------- 21_trade ---------` at 647; next section header `22_land_conservation` at 714). Lines 644-646 belong to `20_processing` (`cfg$gms$c20_scp_type`). More materially, `cfg$gms$s21_min_trade_margin_forestry <- 62` — a default the doc documents at `:529` and `:545` — is at line **711**, outside the cited range.

**Verify**:
```
grep -n "21_trade\|s21_min_trade_margin_forestry\|22_land_conservation" config/default.cfg
→ 647 (section header), 711 (s21_min_trade_margin_forestry), 714 (next section)
```

**Fix**: change both occurrences to `config/default.cfg:647-712`.

---

### B5 — Minor — `default_value` — `c21_trade_scenario` is not in `config/default.cfg`

**Doc** `module_21.md:552`:
> "**Config note**: `config/default.cfg` also lists `cfg$gms$s21_trade_bal_damper` (0.65) and a `c21_trade_scenario`-style scenario hook."

**Reality**: `c21_trade_scenario` appears exactly once in the whole repo, as prose inside a realization description — `modules/21_trade/selfsuff_reduced_bilateral22/realization.gms:37` ("via `f21_trade_scenario_adjustments` (controlled by `c21_trade_scenario`)"). It is **not** a `cfg$gms$` entry in `default.cfg`, so "`config/default.cfg` also lists … [it]" is false. (The doc's *own* parenthetical two clauses later correctly says it "appears only in a … `realization.gms` comment" — the sentence contradicts itself.) The `s21_trade_bal_damper` half of the claim is correct.

**Verify**:
```
rg -n "c21_trade_scenario" <develop>
→ modules/21_trade/selfsuff_reduced_bilateral22/realization.gms:37   (only hit; none in config/)
```

**Fix**: "`config/default.cfg` also lists `cfg$gms$s21_trade_bal_damper` (0.65), which no realization's `.gms` code consumes. A `c21_trade_scenario` switch is referenced in a `selfsuff_reduced_bilateral22/realization.gms:37` comment but exists nowhere in code or config; the live scenario-adjustment path is the `s21_trade_scenario_adjustments` scalar (`selfsuff_reduced_bilateral22/input.gms:26`, default 0) with the `f21_trade_scenario_adjustments` table."

---

### B6 — Minor — `default_value` — `s21_trade_scenario_adjustments` listed among `default.cfg` additions, but it is not a config entry

**Doc** `module_21.md:520` (the note is scoped by its own first sentence to `config/default.cfg`):
> "Defaults below verified against `config/default.cfg:644-708` (2026-05). PR #866 **removed** *s21_trade_tariff_fadeout* and **added** `s21_trade_tariff_factor`, `s21_stddev_lib_factor`, `s21_import_supply_scenario`, `s21_import_supply_scenario_targetyear`, `s21_trade_scenario_adjustments`."

**Reality**: four of the five listed switches *are* in `default.cfg` (`s21_trade_tariff_factor:701`, `s21_stddev_lib_factor:681`, `s21_import_supply_scenario:686`, `s21_import_supply_scenario_targetyear:691`). `s21_trade_scenario_adjustments` is **not** — it exists only as a GAMS scalar in `modules/21_trade/selfsuff_reduced_bilateral22/input.gms:26` (`/ 0 /`) and is read at `selfsuff_reduced_bilateral22/preloop.gms:94`. A user cannot set it from `default.cfg` as shipped.

**Verify**:
```
rg -n "s21_trade_scenario_adjustments" <develop>
→ modules/21_trade/selfsuff_reduced_bilateral22/input.gms:26
  modules/21_trade/selfsuff_reduced_bilateral22/preloop.gms:94
  (no hit in config/default.cfg)
```

**Fix**: move `s21_trade_scenario_adjustments` out of the default.cfg list and annotate it in the bilateral22 scalar table (`:546`) as "declared in `selfsuff_reduced_bilateral22/input.gms:26` only; **not exposed in `config/default.cfg`**".

---

### B7 — Minor — `other` — bilateral22 `f21_trade_margin` unit contradicts the code label

**Doc** `module_21.md:412`:
> "| `f21_trade_margin_bilat.cs5` | `f21_trade_margin` | Transport + admin costs | (i_ex,i_im,k) | USD17MER/tDM |"

**Reality**: `modules/21_trade/selfsuff_reduced_bilateral22/input.gms:71`:
```gams
parameter f21_trade_margin(i_ex,i_im,kall) Bilateral freight and insurance costs between region pairs (USD05MER per tDM)
```
Unit label is **USD05MER**, dimension is `kall` (not `k_trade`), and the description is "freight and insurance" (not "transport + admin"). The code is itself internally inconsistent — `preloop.gms:12` assigns `i21_trade_margin(i_ex,i_im,k_trade) = f21_trade_margin(...)` with **no** inflation factor, into a parameter declared USD17MER (`declarations.gms:9`) — but the doc silently picks one side without flagging it. Note the sibling row is right: `f21_trade_tariff` really is labelled USD17MER (`input.gms:78`).

**Verify**:
```
rg -n "f21_trade_margin|f21_trade_tariff" modules/21_trade/selfsuff_reduced_bilateral22/input.gms
→ 71: ... (USD05MER per tDM)
  78: ... (USD17MER per tDM)
sed -n '12p' modules/21_trade/selfsuff_reduced_bilateral22/preloop.gms
→ i21_trade_margin(i_ex,i_im,k_trade) = f21_trade_margin(i_ex,i_im,k_trade);   (no conversion)
```

**Fix**: set the row to `(i_ex,i_im,kall)` / `USD05MER/tDM (as declared)` and add a footnote: "the code labels the file USD05MER (`input.gms:71`) but assigns it 1:1 into `i21_trade_margin`, declared USD17MER (`declarations.gms:9`) — an unresolved unit-label inconsistency in the code; treat the effective unit as USD17MER-consistent with the rest of the module."

---

### B8 — Minor — `formula` — testing-protocol food-balance check states an equality the model does not enforce

**Doc** `module_21.md:667`:
> "✅ Verify food balance holds: `sum(i, vm_prod_reg(i,k)) = sum(i, vm_supply(i,k))`"

**Reality**: `q21_trade_glo` is `=g=` and carries a balance-flow term (`modules/21_trade/selfsuff_reduced/equations.gms:12-14`):
```gams
sum(i2 ,vm_prod_reg(i2,k_trade)) =g= sum(i2, vm_supply(i2,k_trade)) + sum(ct,f21_trade_balanceflow(ct,k_trade));
```
so global production may exceed global supply, and the RHS includes `f21_trade_balanceflow`. A user writing this equality check would get spurious failures. The doc's *next* bullet (`:668`) states the correct `>=` form, so the two bullets contradict each other; the equality bullet is the wrong one.

**Verify**: `sed -n '12,14p' modules/21_trade/selfsuff_reduced/equations.gms` → `=g=` with `+ sum(ct,f21_trade_balanceflow(ct,k_trade))`.

**Fix**: replace bullet 1 with "✅ Verify the global balance holds with its balance-flow term: `sum(i, vm_prod_reg.l(i,k)) >= sum(i, vm_supply.l(i,k)) + f21_trade_balanceflow(t,k)` (`q21_trade_glo` is `=g=`, not an equality)" and delete the now-duplicate bullet 2, or keep bullet 2 as the superregional `q21_notrade` check.

---

### B9 — Minor — `other` — "Core Trade Parameters" input table omits the default realization's margin and tariff files

**Doc** `module_21.md:392-397` lists exactly four input files for the default realization; the only margin/tariff file rows in the whole doc are in the section headed "Bilateral Trade Costs — `[⚠️ bilateral22 only]`" (`:406-413`), prefaced by "These input files are **not used** in the default `selfsuff_reduced` realization."

**Reality**: the default realization reads two more input files, both from the shared `modules/21_trade/input/` directory (`modules/21_trade/selfsuff_reduced/input.gms:42-52`):
```gams
table f21_trade_margin(h,kall) Costs of freight and insurance (USD17MER per tDM)   -> f21_trade_margin.cs3
table f21_trade_tariff(h,kall) Specific duty tariffs (USD17MER per tDM)            -> f21_trade_tariff.cs3
```
These are the inputs behind `i21_trade_margin` / `i21_trade_tariff` and therefore behind two of the three cost equations. As written, a reader consulting "Input Data Files" concludes the default realization has no trade-cost input file at all. (The doc does name the *parameters* at `:241`, `:264`, `:681` — the gap is the file table.)

**Verify**:
```
rg -n "f21_trade_margin|f21_trade_tariff" modules/21_trade/selfsuff_reduced/input.gms
→ 42,44,48,50
```

**Fix**: add two rows to the Core Trade Parameters table — `f21_trade_margin.cs3 | f21_trade_margin | Freight + insurance | (h,kall) | USD17MER/tDM` and `f21_trade_tariff.cs3 | f21_trade_tariff | Specific duty tariffs | (h,kall) | USD17MER/tDM`.

---

### B10 — Minor — `citation` — Limitation 1 sources the wrong lines of `realization.gms`

**Doc** `module_21.md:727-731`:
> "### 1. Fixed Trade Patterns … **Source**: `realization.gms:22-23`"

**Reality**: `modules/21_trade/selfsuff_reduced/realization.gms:22-23` defines what the self-sufficiency ratios *mean* ("The superregional self-sufficiency ratios `f21_self_suff` define / how much of the demand of each superregion `h` … is met by domestic production") — it says nothing about the pattern being predetermined or fixed. The statement the doc is paraphrasing is the realization's explicit `@limitations` block at **lines 33-34**:
```
*' @limitations This realization depends on predetermined self-sufficiency rates and export shares,
*' which leads to a relative fixed trade pattern.
```
Adjacent-but-different content.

**Verify**: `awk 'NR>=22 && NR<=23' ...` vs `awk 'NR>=33 && NR<=34' modules/21_trade/selfsuff_reduced/realization.gms` (outputs above).

**Fix**: change the source to `modules/21_trade/selfsuff_reduced/realization.gms:33-34`.

---

### B11 — Informational — `mechanism` — `q21_trade_glo` prose describes a regional equality; the constraint is global and one-sided

**Doc** `module_21.md:601`:
> "**Global Production Constraint** (`q21_trade_glo`): Enforces that regional production plus net imports equals supply requirements"

**Reality**: `q21_trade_glo(k_trade)` sums over **all** `i2` (global, not regional), uses `=g=` (not `equals`), and contains no import term — net imports appear nowhere in it; the RHS is global supply plus `f21_trade_balanceflow` (`modules/21_trade/selfsuff_reduced/equations.gms:12-14`). The correctly-quoted formula sits two lines below at `:602`, so the prose is a loose gloss rather than a load-bearing error.

**Fix**: "Enforces that **global** production is at least **global** supply plus the domestic balance-flow term (`=g=`); regional shortfalls are covered implicitly through the comparative-advantage pool, not by an import term in this equation."

---

## Deferred (not flagged — insufficient evidence or out of scope)

- `modules/21_trade/selfsuff_reduced/realization.gms:26` still describes "The superregional export shares `f21_exp_shr`", a parameter that no longer exists anywhere in code. This is a **stale code comment**, not a doc defect — the doc's note at `:501` and its `i21_exp_shr` clarification at `:218` are both correct. Worth an upstream MAgPIE issue, not a doc fix.
- Doc `:658` "GAMS solver (CONOPT/IPOPT)". Default is `cfg$gms$optimization <- "nlp_apr17"` with `cfg$gms$c80_nlp_solver <- "conopt4"` (`config/default.cfg:2303,2312`); IPOPT exists only via the non-default `modules/80_optimization/nlp_ipopt` realization. The doc lists both without asserting either is default — loose, but not a falsifiable claim. Not flagged.
- Doc `:522` heading "Applies to all / default realization" over a table containing `c21_trade_liberalization`: the switch is `$setglobal` in both `selfsuff_reduced/input.gms:8` and `selfsuff_reduced_bilateral22/input.gms:8`, but `%c21_trade_liberalization%` is expanded only in `selfsuff_reduced/preloop.gms:16-17`, and it does not exist in `exo` at all. The heading over-scopes, but `:550` corrects it for `exo`. Judgment call; not flagged.
- Doc `:322-324` prose glosses for the `free2000` / `regionalized` / `globalized` / `fragmented` regimes: their semantics live in `f21_trade_bal_reduction.cs3`, which is gitignored and regenerated at run start from `input.tgz`. Could not verify; not flagged (and not claimed missing — the `modules/21_trade/input/` directory legitimately ships only a `files` manifest in git).
- Numeric content of all `.cs3` / `.cs5` inputs is unverifiable from the repo for the same reason.
- Doc `:6` "Total Lines: ~79" vs actual 78 — within the stated tilde; not flagged.
