# Round 62 depth audit — `modules/module_16.md`, lens `declare_populate`

**Target doc**: `modules/module_16.md` (758 lines)
**Ground truth**: MAgPIE `develop` read-only worktree; defaults from `config/default.cfg`
**Default realization confirmed**: `cfg$gms$demand <- "sector_may15"` (`config/default.cfg:611`) — module 16 has exactly one realization directory (`ls` of `modules/16_demand/` → `module.gms`, `sector_may15/`), so the doc's "no alternative realizations" claim (module_16.md:550) is **correct**.
**Role map consulted**: `audit/integrated/depth_rolemap.json` for every `vm_/pm_/fm_` attribution claim, then confirmed with both-endpoints greps (`NAME(` and `NAME.`).

---

## What checked out (no bug)

Recorded so a future auditor does not re-derive these:

- **All 8 equation bodies match the doc verbatim** — `q16_supply_crops` (19-29), `q16_supply_livestock` (31-38), `q16_supply_secondary` (40-49), `q16_supply_residues` (51-58), `q16_supply_pasture` (62-63), `q16_waste_demand` (69-72), `q16_seed_demand` (77-79), `q16_supply_forestry` (85-88) in `modules/16_demand/sector_may15/equations.gms`. Every cited line range is exact. This is the doc's strongest section.
- **Declarations**: `vm_supply` at `declarations.gms:11`, `v16_dem_waste` at `:12`, `vm_dem_seed` at `:13`; all `positive variables`, all `mio. tDM per yr`. 8 equations declared at `declarations.gms:17-24`. All doc citations exact.
- **`vm_supply` producer/consumer set is correct.** Role map: declared_in `16_demand`, populated_by [16], read_by [16, 21]. Independent grep of `vm_supply` across `modules/`, `core/`, `scripts/` returns hits only in 16 (equations + postsolve `.l/.m/.up/.lo`), 21 (all three realizations), and one prose comment in `modules/70_livestock/module.gms:18`. No `vm_supply.` attribute read outside module 16. The doc's "the ONLY equation-level consumer" (module_16.md:565) is **verified true**.
- **`vm_dem_seed` → Module 50** (module_16.md:566) verified: `modules/50_nr_soil_budget/macceff_aug22/equations.gms:42`, inside `q50_nr_withdrawals`, subtracting seed N. Module 50 default is `macceff_aug22` (`config/default.cfg:1500`). Citation exact.
- **`vm_supply` in Module 21** (module_16.md:565): `modules/21_trade/selfsuff_reduced/equations.gms:14`, inside `q21_trade_glo`. Trade default is `selfsuff_reduced` (`config/default.cfg:653`). Citation exact.
- **The "no `vm_import`/`vm_export`" negative claim (module_16.md:692) is true.** Grep for `vm_import|vm_export` across `modules/21_trade/` returns nothing; the only import-like variable is the penalty variable `v21_import_for_feasibility(h,k_trade)` (`modules/21_trade/selfsuff_reduced/declarations.gms:20`), fixed to 0 by default in `preloop.gms:36`. Positive control: `v21_import_for_feasibility` in the same grep returned 20 hits, so the search worked.
- **All 4 input tables** verified against `modules/16_demand/sector_may15/input.gms:10-13, 15-18, 20-23, 25-28` — names, dimensions, units, file paths, and FAO-FBS provenance all match the code's table descriptions.
- **All 6 sets + 2 aliases** verified line-for-line against `modules/16_demand/sector_may15/sets.gms:10-33`; member lists exact, including `fish` in `kap` and the 10-member `ksd`.
- **`kall` coverage is complete**: `core/sets.gms:228-235` lists 41 members = kcr + pasture + ksd(10) + kap(6) + kres(3) + kforestry(2); every one is covered by exactly one of the 6 supply-balance equations. No orphan commodity.
- **Direct-dependency list (Modules 15, 17, 20, 60, 62, 70)** matches the 7 read interface variables' declaring modules. Notably the doc is *more* accurate than `modules/16_demand/sector_may15/realization.gms:9-10`, which omits `20_processing`. No transitive module is falsely listed as direct (MANDATE 17 clean).

---

## Bugs

### B1 — `fm_attributes` consumer set omits three modules (Major, attribution_read)

**Doc** (module_16.md:567): "Shared input table `fm_attributes` (declared in input.gms:20) is read by many modules (18_residues, 20_processing, 53_methane, 55_awms, 50_nr_soil_budget) for nutrient/DM/energy conversion".

**Code**: `fm_attributes` is read by **eight** modules outside 16, not five. Missing: `15_food`, `60_bioenergy`, `70_livestock`.

```
rg -ln "fm_attributes" modules/   →  15_food/anthro_iso_jun22/postsolve.gms
                                     16_demand/sector_may15/input.gms
                                     18_residues/{flexcluster_jul23,flexreg_apr16}/equations.gms
                                     20_processing/substitution_may21/equations.gms
                                     50_nr_soil_budget/macceff_aug22/equations.gms
                                     53_methane/ipcc2006_aug22/equations.gms
                                     55_awms/ipcc2006_aug16/equations.gms
                                     60_bioenergy/{1st2ndgen_priced_feb24,1stgen_priced_dec18}/equations.gms
                                     70_livestock/{fbask_jan16,fbask_jan16_sticky}/preloop.gms
```

Concrete hits in the three omitted modules, all in default realizations:
- `modules/15_food/anthro_iso_jun22/postsolve.gms:22,26` — `* fm_attributes("wm", kfo)`
- `modules/60_bioenergy/1st2ndgen_priced_feb24/equations.gms:17,74,75` — `vm_dem_bioen(i2,kall) * fm_attributes("ge",kall)`; this is the **energy-unit conversion in the bioenergy demand constraint**, i.e. load-bearing
- `modules/70_livestock/fbask_jan16/preloop.gms:65,76` — `fm_attributes("nr",kcer70) / fm_attributes("nr","scp")`

The role map agrees exactly: `read_by: [15, 16, 18, 20, 50, 53, 55, 60, 70]`.

Compounding: the doc uses this list to explain why `realization.gms` names its recipients — but `modules/16_demand/sector_may15/realization.gms:11-12` explicitly lists `[60_bioenergy]`, which the doc's own list omits, so the explanation fails on its own terms.

**Severity note**: the R20 immutable anchor rates a wrong consumer set Critical. Downgraded to Major under the rubric tie-breaker because the doc writes "many modules (…)" without a count, so the parenthetical is arguably exemplary rather than exhaustive. A future auditor may reasonably re-tier this up.

**Fix**: replace the parenthetical with the full set and mark it as complete: "read by 15_food, 18_residues, 20_processing, 50_nr_soil_budget, 53_methane, 55_awms, 60_bioenergy and 70_livestock (all eight consumers, verified against develop)".

---

### B2 — `vm_dem_food` attributed solely to Module 15; Module 20 co-populates the cereal slice (Major, attribution_populate)

**Doc** (module_16.md:341, echoed at :87 and :557): "**Source**: Module 15 (Food Demand)".

**Code**: `vm_dem_food` is DECLARED in `modules/15_food/anthro_iso_jun22/declarations.gms:14` and constrained by `q15_food_demand` (`equations.gms:10-14`, a `=g=` on the calorie side) — but it is **also on the LHS of an `=e=` in Module 20**:

```
modules/20_processing/substitution_may21/equations.gms:32-33
 q20_processing_aggregation_cereals(i2,kcereals20) ..
  vm_dem_food(i2,kcereals20) =e= v20_dem_processing(i2,"milling",kcereals20);
```

`kcereals20 = /tece, maiz, trce, rice_pro/` (`modules/20_processing/substitution_may21/sets.gms:26-27`) — the four cereal crops, i.e. the largest single food-crop slice in `q16_supply_crops`. `substitution_may21` is the default (`config/default.cfg:636`). Module 15 additionally fixes the non-food slice: `vm_dem_food.fx(i,knf)=0` (`modules/15_food/anthro_iso_jun22/presolve.gms:217`).

Role map agrees: `vm_dem_food → populated_by: ["15","20"]`.

This is the per-slice-ownership pattern the DECLARED/POPULATED/READ mandate exists for: for cereals, the value module 16 reads is pinned to Module 20's milling activity, not to Module 15's calorie constraint alone.

**Fix**: at module_16.md:341 write "**Declared in**: Module 15 (`modules/15_food/anthro_iso_jun22/declarations.gms:14`). **Populated by**: Module 15 via `q15_food_demand` for all `kfo`, and Module 20 via `q20_processing_aggregation_cereals` for the `kcereals20` slice (tece, maiz, trce, rice_pro), which equates food use of cereals to milling throughput (`modules/20_processing/substitution_may21/equations.gms:33`). Module 15 fixes `vm_dem_food` to 0 for non-food products (`presolve.gms:217`)." Mirror the correction at :87 and :557.

---

### B3 — `alias(kforestry,kforestry2)` claimed unused; it is used by the default forestry realization (Major, attribution_read)

**Doc** (module_16.md:499): "`alias(kforestry,kforestry2)`: Reserved for potential future use".

**Code**: the alias is declared at `modules/16_demand/sector_may15/sets.gms:33` and actively consumed in the default forestry realization (`cfg$gms$forestry <- "dynamic_may24"`, `config/default.cfg:995`):

```
modules/32_forestry/dynamic_may24/presolve.gms:207
p32_forestry_product_dist(t,i,kforestry)$(p32_demand_forestry_future(t,i,kforestry) > 0)
  = p32_demand_forestry_future(t,i,kforestry) / sum(kforestry2, p32_demand_forestry_future(t,i,kforestry2));
```

The alias is the denominator index that normalizes wood vs. woodfuel shares. Repo-wide grep for `kforestry2` returns exactly two hits: the declaration in module 16 and this use in module 32.

**Harm**: this is the one finding in this doc that could cause a bad edit. A maintainer trimming "unused" declarations from module 16's `sets.gms` on the doc's authority would break `modules/32_forestry/dynamic_may24/presolve.gms` at compile time. Rated Major rather than Critical only via the tie-breaker.

**Fix**: replace with "`alias(kap,kap4)`: used in the feed-demand summations in this module. `alias(kforestry,kforestry2)`: **declared here, consumed by Module 32** — `modules/32_forestry/dynamic_may24/presolve.gms:207` uses it as the summation index normalizing `p32_forestry_product_dist` across forestry products. Do not remove."

---

### B4 — Food-balance equation rendered over `k` when `q21_trade_glo` is defined only over `k_trade` (Major, set_membership)

**Doc** (module_16.md:687-690):
```
**Food Balance Equation** (Module 21, default selfsuff_reduced - q21_trade_glo):
sum(i, vm_prod_reg(i,k)) >= sum(i, vm_supply(i,k)) + f21_trade_balanceflow(k)
```

**Code** (`modules/21_trade/selfsuff_reduced/equations.gms:12-14`):
```
 q21_trade_glo(k_trade)..
  sum(i2 ,vm_prod_reg(i2,k_trade)) =g=
  sum(i2, vm_supply(i2,k_trade)) + sum(ct,f21_trade_balanceflow(ct,k_trade));
```

Two defects, one of them substantive:
1. **Domain**: the equation is over `k_trade`, not `k`. `k_notrade = /oilpalm, foddr, pasture, res_cereals, res_fibrous, res_nonfibrous, begr, betr/` (`modules/21_trade/selfsuff_reduced/sets.gms:11-12`) — 8 of 41 `kall` members are **excluded** from the global pool and are balanced *superregionally* instead, by `q21_notrade(h2,k_notrade)` at `equations.gms:18-19`. That excluded set contains **pasture, all three residue types, and both bioenergy crops** — precisely the commodities whose supply balances module_16.md devotes three of its eight equation sections to. A reader taking this rendering at face value would conclude that pasture and residue supply are globally pooled; they are not.
2. `f21_trade_balanceflow` carries a `ct` (time) index summed over in code; the doc drops it.

**Fix**: render the equation with the true domain and mark the companion constraint, e.g.
```
q21_trade_glo(k_trade):  sum(i2, vm_prod_reg(i2,k_trade)) =g= sum(i2, vm_supply(i2,k_trade)) + sum(ct, f21_trade_balanceflow(ct,k_trade))
q21_notrade(h2,k_notrade): sum(supreg(h2,i2), vm_prod_reg(i2,k_notrade)) =g= sum(supreg(h2,i2), vm_supply(i2,k_notrade))
```
and add: "`k_notrade` (oilpalm, foddr, pasture, res_cereals, res_fibrous, res_nonfibrous, begr, betr) is balanced superregionally, not in the global pool."

---

### B5 — Forestry note asserts the population/income mechanism is not implemented; it is (Major, mechanism)

**Doc** (module_16.md:284-285):
- "Comment at `equations.gms:81-83` indicates demand is based on population and income"
- "However, the equation simply takes material demand as exogenous (from Module 62)"

**Code**: the source comment is accurate; the "However" rebuts something the model actually does. The chain, all in default realizations:

```
modules/62_material/exo_flexreg_apr16/equations.gms:34-37
 q62_dem_material_forestry(i2,kforestry) ..
   vm_dem_material(i2,kforestry) =e= sum(ct, pm_demand_forestry(ct,i2,kforestry));
```
with `*' Demand for forestry products (wood and woodfuel) is provided by the timber module.` at `equations.gms:32`.

`pm_demand_forestry` is declared and populated in `73_timber` (`cfg$gms$timber <- "default"`, `config/default.cfg:2226`): `modules/73_timber/default/declarations.gms:11`; populated at `preloop.gms:49,51,83,85` from `p73_timber_demand_gdp_pop` (`preloop.gms:31,35,42`), whose realization header states it is "calculated based on demand equation from @lauri_timber_demand" (`modules/73_timber/default/realization.gms:9`). Active by default: `s73_timber_demand_switch = 1` (`config/default.cfg:2236`, declared `modules/73_timber/default/input.gms:18`).

So `vm_dem_material(i2,kforestry)` *is* a GDP/population-driven timber demand, merely pre-computed in `preloop` (hence exogenous to the optimization) and routed through Module 62. The doc's literal words — "takes material demand as exogenous (from Module 62)" — are each defensible; the "However" framing is what misleads, and it is the sentence a reader will carry away. Module 62 is a pass-through for this slice, not the origin.

Note (MANDATE 17): Module 73 is **not** a direct dependency of Module 16 — the read is 73 → 62 → 16. The doc's "Depends on: Modules 15, 17, 20, 60, 62, 70" is correct and must not gain a 73.

**Fix**: replace the second bullet with: "The comment is accurate, but the mechanism sits upstream: `vm_dem_material(i2,kforestry)` is set by `q62_dem_material_forestry` (`modules/62_material/exo_flexreg_apr16/equations.gms:35-37`) equal to `pm_demand_forestry`, which Module 73 (timber) computes from GDP and population in `preloop` (`modules/73_timber/default/preloop.gms:31,49,51`). It is therefore exogenous to the optimization but not exogenous to the scenario — Module 16 sees the endpoint of a 73 → 62 → 16 chain, not a flat input."

---

### B6 — `vm_dem_material` usage annotated "all supply balances"; the pasture balance has no material term (Minor, set_membership)

**Doc** (module_16.md:366): "**Usage**: `equations.gms:24,36,46,54,87` (all supply balances)".

**Code**: the five cited lines are correct (crops 24, livestock 36, secondary 46, residues 54, forestry 87), but `q16_supply_pasture` (`equations.gms:62-63`) contains only the feed term. `vm_dem_material` appears in 5 of the 6 supply balances. The neighbouring `vm_dem_feed` entry at module_16.md:349 gets this right ("all supply balances except forestry"), so the inconsistency is internal.

**Fix**: "(all supply balances except pasture)".

---

### B7 — Key Features per-product summary drops the waste term for livestock and residues (Minor, formula)

**Doc** (module_16.md:508, :510):
- "**Livestock**: Food + feed + material (no processing/bioenergy/seed)"
- "**Residues**: Non-food uses only (feed, material, bioenergy)"

**Code**: `q16_supply_livestock` includes `+ v16_dem_waste(i2,kap)` (`equations.gms:35`) and `q16_supply_residues` includes `+ v16_dem_waste(i2,kres)` (`equations.gms:56`); both also carry the balance-flow term. The doc's own Overview (module_16.md:33, :35) and equation sections list waste correctly, so this is a skim-level contradiction inside the same document.

**Fix**: "**Livestock**: food + feed + waste + material + balanceflow (no processing/bioenergy/seed)" and "**Residues**: non-food uses only — feed + material + bioenergy + waste + balanceflow".

---

### B8 — Quality Metrics figures are unbacked and wrong by 1.4x and 2.3x (Minor, other)

**Doc** (module_16.md:654-655): "Documentation length: ~1050 lines (comprehensive)" / "File:line citations: 100+ (every claim sourced)".

**Measured** on the file itself:
- `wc -l modules/module_16.md` → **758** (not ~1050; 39% overstated)
- `grep -oE '[A-Za-z0-9_/]+\.gms:[0-9]+' modules/module_16.md | wc -l` → **44** total, 36 unique (not "100+"; 2.3x overstated)

This is the exact class AGENT.md's "NO FIGURE WITHOUT AN ARTIFACT" rule targets — figures written into a doc with no re-runnable artifact behind them, then read as corroboration.

**Fix**: either delete the two metric lines, or replace with the measured values plus the command that produces them, e.g. "Documentation length: 758 lines (`wc -l`)" / "File:line citations: 44 (36 unique) — `grep -oE '[A-Za-z0-9_/]+\.gms:[0-9]+' | sort -u | wc -l`".

---

### B9 — "Provides to" omits Module 50, contradicting the doc's own connections list (Minor, attribution_read)

**Doc** (module_16.md:703): "**Provides to**: Module 21 (trade) via `vm_supply(i,k)`" — and module_16.md:700 "provides to 1 major consumer [Module 21]".

**Code / doc**: module_16.md:566 itself documents Module 50 as a consumer of `vm_dem_seed` (verified above at `modules/50_nr_soil_budget/macceff_aug22/equations.gms:42`), and module_16.md:567 documents eight further consumers of `fm_attributes`. Role map: `vm_dem_seed → read_by: [16, 50]`. The Dependency-Chains block therefore understates the outbound surface it sits 137 lines below.

**Fix**: "**Provides to**: Module 21 (trade) via `vm_supply`; Module 50 (soil N budget) via `vm_dem_seed`; and eight modules via the shared `fm_attributes` table declared here."

---

### B10 — Citation `equations.gms:13-15` for `q21_trade_glo`, which spans 12-14 (Minor, citation)

**Doc** (module_16.md:692): "…it enforces a global supply>=demand pool (`modules/21_trade/selfsuff_reduced/equations.gms:13-15`)".

**Code**: `q21_trade_glo` occupies lines **12-14**; line 12 is the equation declaration (which the doc's range omits) and line 15 is blank. The cited 13-14 do contain the constraint body, so a careful reader recovers — off-by-one at both ends.

**Fix**: `modules/21_trade/selfsuff_reduced/equations.gms:12-14`.

---

### B11 — Waste circularity described as resolved by iteration; the system is solved simultaneously (Minor, mechanism)

**Doc** (module_16.md:519): "Resolved: waste share < 1, so iterative calculation converges"; module_16.md:597: "this creates implicit iteration within the solver".

**Code / structure**: `q16_waste_demand` (`equations.gms:69-72`) and the six supply balances are all constraints in the single MAgPIE optimization block; there is no fixed-point loop between them — no `preloop`/`presolve` recursion, no `.l` seeding of `v16_dem_waste` anywhere (module 16 has no presolve/preloop file at all; `ls modules/16_demand/sector_may15/` → declarations, equations, input, postsolve, realization, scaling, sets). The doc states this correctly 200 lines later at module_16.md:722 ("Resolution: **Simultaneous equations** - all solved together in one optimization"), so the document contradicts itself.

**Fix**: at :519 and :597 replace the iteration language with "Resolved structurally: waste and the supply balances are simultaneous constraints in the same solve, not a fixed-point loop (see 'Circular Dependencies' below)." Keep the waste-share observation separate — it is about well-posedness, not about iteration.

---

### B12 — Source Files list omits `scaling.gms` (Informational, other)

**Doc** (module_16.md:11-17) lists 6 files. **Code**: `modules/16_demand/sector_may15/` contains 7 `.gms` files; `scaling.gms` is missing from the doc, and it *is* wired into the phase dispatcher (`realization.gms:20`). Its contents are entirely commented out (all seven `.scale` assignments in `scaling.gms:8-14` are prefixed `*`), which is itself worth stating — a reader looking for equation scaling in module 16 should know it is present-but-disabled.

**Fix**: add "- `modules/16_demand/sector_may15/scaling.gms` (equation scaling — all seven `.scale` statements are commented out in develop, so no scaling is applied)".

---

### B13 — "Zero errors found" / "100% verified" overclaim, plus a miscount of interface variables (Informational, other)

**Doc** (module_16.md:657, :661, :675): "Interface variables documented: 3 output + 7 input (complete)" / "**Zero errors found**" / "**Quality**: 100% verified, zero errors".

**Reality**: only **2** of the three documented output variables are interface variables (`vm_supply`, `vm_dem_seed`); `v16_dem_waste` is module-internal, as the doc itself states at module_16.md:334. And this audit records 13 findings, five of them Major, so the "zero errors" stamp is stale as of this round. The 7 input variables are correct.

**Fix**: "Variables documented: 2 interface outputs (`vm_supply`, `vm_dem_seed`) + 1 internal (`v16_dem_waste`) + 7 read interfaces." Replace the "zero errors" stamps with the round and date of the last completed audit.

---

### B14 — Equation-section citations omit the module path (Informational, citation)

`modules/module_16.md` cites bare `equations.gms:19-29`, `declarations.gms:11`, `sets.gms:10-11`, `input.gms:10-13` throughout the Equations / Variables / Sets / Input Data sections (about 30 of the 44 citations). MANDATE 16 requires `modules/NN_name/realization/file.gms:LINE`. The Source Files block at module_16.md:11-17 establishes the base path, so this is recoverable, but the citations do not survive being quoted out of context — and this doc *is* quoted out of context, by the answering agent, one claim at a time.

**Fix**: prefix with `modules/16_demand/sector_may15/`. Mechanical; a single sed over the four sections.

---

## Deferred (not verifiable here — no bug claimed)

- **"waste share < 1"** (module_16.md:234, :519, :597): `f16_waste_shr.csv` is not in the worktree — `modules/16_demand/sector_may15/input/` holds only the `files` manifest (the four data files are run-time products). Cannot confirm the numeric bound. The *structural* half of the claim is what B11 addresses; the numeric half stands unverified in both directions.
- **`f16_domestic_balanceflow` sign convention** (module_16.md:446): consistent with the `=e=` structure (the term is additive on the use side, so a positive value raises `vm_supply`), but the empirical sign distribution in the data file cannot be checked for the same reason.
- **`f16_seed_shr` interpretation** (module_16.md:406, "higher values indicate crops that require more seed per unit production, e.g. root crops vs. cereals"): the concrete crop comparison is a data claim; input file unavailable.
- **`fm_attributes` attribute-set membership** (module_16.md:431, "N, P, K, C, DM, WM, GE, etc."): the code's table description enumerates "N P K C DM WM or GJ GE", matching, but the actual `attributes` set members live in the `.cs3` header, unavailable. Uses observed in code (`"nr"`, `"wm"`, `"ge"`) are consistent.
- **Module 21's `k_notrade`/`k_trade` sets are realization-local** (`modules/21_trade/selfsuff_reduced/sets.gms`); B4's membership list is correct for the default realization only. `selfsuff_reduced_bilateral22` and `exo` were not audited for set differences.
- **Literature claims** (module_16.md:625-640, FAO FBS methodology mirroring) are not code-checkable and were not assessed.
