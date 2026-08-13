# Round 62 depth audit — `modules/module_16.md` — lens: config_realization

**Ground truth**: MAgPIE `develop` read-only worktree, HEAD `2c02843ec`.
**Default config verified**: `config/default.cfg:611` → `cfg$gms$demand <- "sector_may15"`.
**Realization inventory**: `modules/16_demand/` contains exactly one realization directory (`sector_may15`). Module 16 has **no** `s16_*`/`c16_*` switches in `default.cfg` (only the realization selector at line 611).

## Lens verdict on the primary target class

The doc's core realization framing is **correct**: `sector_may15` is the only realization and it is the default (doc:6, doc:545-550 verified). No inverted/false default was found, no non-default realization is described as active. All 8 equation formulas transcribe the source **exactly**, and all 8 equation `file:LINE` spans (`equations.gms:19-29 / 31-38 / 40-49 / 51-58 / 62-63 / 69-72 / 77-79 / 85-88`) are correct in current develop. All 6 set declarations and their member lists match `modules/16_demand/sector_may15/sets.gms` exactly. The highest-risk claim in the doc — "Module 21 is the **ONLY** equation-level consumer of `vm_supply`" (doc:565) — is **confirmed true** (a full-tree `rg` shows `vm_supply` outside module 16 only in the three 21_trade realizations).

The defects are concentrated in three places the lens reaches by way of *neighbouring* module configuration: which realization of the **producing** module actually populates each input variable (bugs 1, 3), which default realizations actually read module 16's shared interface objects (bugs 2, 9), and how the default trade realization's **domain sets** restrict the balance the doc reproduces (bug 4).

---

## Bugs

### B01 — Major — `attribution_populate` — doc:87, 341, 557

**Claim**: "`vm_dem_food`: Direct food consumption (from Module 15)" (doc:87); "**Source**: Module 15 (Food Demand)" (doc:341); "**Module 15** (Food): `vm_dem_food`" (doc:557).

**Reality**: `vm_dem_food` is populated by **two** modules, both in their default realizations. Module 15 (`anthro_iso_jun22`, `default.cfg:413`) constrains it with an inequality in `q15_food_demand(i2,kfo)` and fixes the non-food slice (`presolve.gms:217`, `vm_dem_food.fx(i,knf)=0`). Module 20 (`substitution_may21`, `default.cfg:636`) **pins** it with an equality for the cereal slice:

```
q20_processing_aggregation_cereals(i2,kcereals20) ..
 vm_dem_food(i2,kcereals20) =e= v20_dem_processing(i2,"milling",kcereals20);
```

`kcereals20 = /tece, maiz, trce, rice_pro/` (`modules/20_processing/substitution_may21/sets.gms:26`) — all four are members of `kcr`, i.e. exactly the slice module 16 reads at `equations.gms:21` inside `q16_supply_crops(i2,kcr)`. The role map agrees: `vm_dem_food` → `populated_by: ["15","20"]`.

**Evidence**: `modules/20_processing/substitution_may21/equations.gms:32-33`; `modules/20_processing/substitution_may21/sets.gms:26`; `modules/15_food/anthro_iso_jun22/equations.gms:10-14`; `modules/15_food/anthro_iso_jun22/presolve.gms:217`.

**Fix**: In all three places, state the per-slice ownership: "populated by Module 15 (`q15_food_demand`, `=g=` over `kfo`); for the four processing cereals `kcereals20` (tece, maiz, trce, rice_pro) it is pinned by Module 20's `q20_processing_aggregation_cereals` (`modules/20_processing/substitution_may21/equations.gms:33`)."

---

### B02 — Major — `attribution_read` — doc:567

**Claim**: "Shared input table `fm_attributes` (declared in input.gms:20) is read by many modules (18_residues, 20_processing, 53_methane, 55_awms, 50_nr_soil_budget) ... this, not `vm_supply`, is why realization.gms lists those as recipients".

**Reality**: the reader set is **8** modules, not 5. The list omits **15_food**, **60_bioenergy** and **70_livestock**, each in its *default* realization:

| Module | Default realization (`default.cfg`) | `fm_attributes` read at |
|---|---|---|
| 15_food | `anthro_iso_jun22` (:413) | `modules/15_food/anthro_iso_jun22/postsolve.gms:22,26` |
| 60_bioenergy | `1st2ndgen_priced_feb24` (:2003) | `modules/60_bioenergy/1st2ndgen_priced_feb24/equations.gms:17,74,75` |
| 70_livestock | `fbask_jan16` (:2167) | `modules/70_livestock/fbask_jan16/preloop.gms:65,76` |

The omission also breaks the sentence's own explanatory purpose: `realization.gms:11-12` lists eight recipients — `[60_bioenergy], [21_trade], [20_processing], [18_residues], [55_awms], [50_nr_soil_budget], [32_forestry], [53_methane]` — and **60_bioenergy** (omitted here) is one of them, while **32_forestry** is a recipient of module 16's `kforestry`/`kforestry2` *sets*, not of `fm_attributes` at all.

**Fix**: replace the parenthetical with the full set `(15_food, 18_residues, 20_processing, 50_nr_soil_budget, 53_methane, 55_awms, 60_bioenergy, 70_livestock)` and add a clause noting that `32_forestry` appears in `realization.gms`'s recipient list because it consumes the `kforestry`/`kforestry2` set declared in `modules/16_demand/sector_may15/sets.gms:27-28,33`.

---

### B03 — Major — `mechanism` — doc:284-286

**Claim**: "Comment at `equations.gms:81-83` indicates demand is based on population and income / **However**, the equation simply takes material demand as exogenous (from Module 62) / Forestry sector simplified compared to agricultural commodities".

**Reality**: the "However" is a false contradiction — the code comment is accurate, the mechanism is simply implemented two modules upstream. `vm_dem_material(i2,kforestry)` is pinned by

```
q62_dem_material_forestry(i2,kforestry) ..
 vm_dem_material(i2,kforestry) =e= sum(ct, pm_demand_forestry(ct,i2,kforestry));
```

and `pm_demand_forestry` is built in 73_timber's preloop from **GDP per capita and population**: `p73_forestry_demand_prod_specific` is projected under `$(im_gdp_pc_ppp_iso(t_all,iso)>0 AND im_pop_iso(t_all,iso)>0)`, aggregated into `p73_timber_demand_gdp_pop` and scaled by `s73_timber_demand_switch` (default **1**, `default.cfg:2236`), then converted to tDM. Module 73's default realization is `default` (`default.cfg:2226`); its `realization.gms:8-10` names the demand equation of Lauri et al. and income elasticities of Morland et al.

"Exogenous" is defensible in the LP sense (it is a preloop parameter, not solver-determined — 73's own `@limitations` says "Timber demand cannot be determined endogenously"), but "(from Module 62)" misdirects: module 62 only relays, and a reader wanting to change timber demand must edit **73_timber** (`s73_timber_demand_switch`, `c73_wood_scen`), not 62.

**Evidence**: `modules/62_material/exo_flexreg_apr16/equations.gms:34-37`; `modules/73_timber/default/preloop.gms:21,31,49,51`; `modules/73_timber/default/declarations.gms:9,11`; `modules/73_timber/default/realization.gms:8-10`; `config/default.cfg:2226,2236`.

**Fix**: rewrite as "The comment is accurate, but the population/income mechanism lives upstream: `vm_dem_material(i,kforestry)` is set by Module 62's `q62_dem_material_forestry` (`modules/62_material/exo_flexreg_apr16/equations.gms:34-37`) equal to `pm_demand_forestry`, which Module 73 (`default`) computes in preloop from GDP p.c. and population (`modules/73_timber/default/preloop.gms:21,31,49-51`), gated by `s73_timber_demand_switch` (default 1). It is exogenous to the optimization, not exogenous to the model."

---

### B04 — Major — `formula` — doc:687-692

**Claim**:
```
**Food Balance Equation** (Module 21, default selfsuff_reduced - q21_trade_glo):
sum(i, vm_prod_reg(i,k)) >= sum(i, vm_supply(i,k)) + f21_trade_balanceflow(k)
```
plus "it enforces a global supply>=demand pool (`modules/21_trade/selfsuff_reduced/equations.gms:13-15`)".

**Reality**: the equation's domain is **`k_trade`**, not all `k`:

```
 q21_trade_glo(k_trade)..
  sum(i2 ,vm_prod_reg(i2,k_trade)) =g=
  sum(i2, vm_supply(i2,k_trade)) + sum(ct,f21_trade_balanceflow(ct,k_trade));
```

Writing `k` implies every commodity is pooled globally. Eight commodities are **not**: `k_notrade = /oilpalm, foddr, pasture, res_cereals, res_fibrous, res_nonfibrous, begr, betr/` (`modules/21_trade/selfsuff_reduced/sets.gms:11-12`) are balanced **per superregion** by `q21_notrade(h2,k_notrade)` (`equations.gms:18-19`, declared "Superregional production constraint of non-tradable commodities" at `declarations.gms:28`). That directly contradicts this doc's own emphasis: `pasture` and all three `kres` members — two of module 16's six commodity categories — are non-tradable. Secondary issues on the same lines: `f21_trade_balanceflow` is `(t_all,kall)` (`modules/21_trade/selfsuff_reduced/input.gms:37`) and appears under `sum(ct,...)`, which the doc drops; and the cited span `equations.gms:13-15` is off — the equation occupies **12-14** (line 12 is the `q21_trade_glo(k_trade)..` header the reader needs to see the domain, line 15 is blank).

**Fix**: use `k_trade` in the pseudo-formula, restore `sum(ct, f21_trade_balanceflow(ct,k_trade))`, correct the citation to `modules/21_trade/selfsuff_reduced/equations.gms:12-14`, and add one line: "non-tradables (`k_notrade`: oilpalm, foddr, pasture, res_cereals, res_fibrous, res_nonfibrous, begr, betr) are instead balanced per superregion by `q21_notrade` (`equations.gms:18-19`) — this covers module 16's pasture and residue balances."

---

### B05 — Minor — `other` — doc:499

**Claim**: "`alias(kforestry,kforestry2)`: Reserved for potential future use".

**Reality**: `kforestry2` is in active use in the **default** forestry realization (`dynamic_may24`, `default.cfg:995`), as the inner index of a share normalisation:

```
p32_forestry_product_dist(t,i,kforestry)$(p32_demand_forestry_future(t,i,kforestry) > 0)
  = p32_demand_forestry_future(t,i,kforestry) / sum(kforestry2, p32_demand_forestry_future(t,i,kforestry2));
```

**Evidence**: `modules/32_forestry/dynamic_may24/presolve.gms:207`. Whole-tree `rg -n "kforestry2"` returns exactly two hits: the alias declaration and this use.

**Fix**: "`alias(kforestry,kforestry2)`: used to normalise the wood-product distribution share in Module 32 (`modules/32_forestry/dynamic_may24/presolve.gms:207`)."

---

### B06 — Minor — `citation` — doc:11-17, doc:755-758

**Claim**: the "Source Files" list enumerates six files (realization / declarations / equations / input / sets / postsolve); doc:758 states "**Changes Since Last Verification**: None (stable)" against "**Last Verified**: 2025-10-13".

**Reality**: a **seventh** phase file exists and is wired in: `modules/16_demand/sector_may15/scaling.gms`, added 2026-03-12 (commit `da316ed4a`, "changelog entries") and included at `realization.gms:20` by commit `16fb719e4` ("automatic update of realization files") — both **after** the stated verification date, so "None (stable)" is false. (Behavioural impact is nil: all seven `*.scale` assignments in `scaling.gms:8-14` are commented out — but the file's existence and its `$Ifi "%phase%" == "scaling"` hook are part of the module's structure.) Separately, doc:756 cites `../modules/16_*/sector_may15/*.gms`, a parent-relative glob rather than the mandated `modules/16_demand/sector_may15/<file>.gms` form.

**Verify**: `git log --oneline --since=2025-10-13 -- modules/16_demand/` → `16fb719e4`, `da316ed4a`.

**Fix**: add `modules/16_demand/sector_may15/scaling.gms` (solver scaling hooks, all currently commented out) to the Source Files list; update the footer to record the 2026-03-12 addition; rewrite "Verified Against" using the full repo-relative path form.

---

### B07 — Minor — `other` — doc:366

**Claim**: "`vm_dem_material` ... **Usage**: `equations.gms:24,36,46,54,87` (all supply balances)".

**Reality**: the five line numbers are correct, but the parenthetical is not — `q16_supply_pasture` (`equations.gms:62-63`) contains **only** `sum(kap4, vm_dem_feed(...))` and no material term. It is 5 of the 6 supply balances. (Contrast doc:349, which correctly writes "all supply balances except forestry" for `vm_dem_feed`.)

**Fix**: "(all supply balances except pasture)".

---

### B08 — Minor — `other` — doc:653-661, doc:675

**Claim**: "Documentation length: ~1050 lines (comprehensive)"; "File:line citations: 100+ (every claim sourced)"; "Interface variables documented: 3 output + 7 input (complete)"; "**Zero errors found**"; "**Quality**: 100% verified, zero errors".

**Reality**: the file is **758** lines (`wc -l` → 758), ~28% shorter than claimed. Lines containing a `.gms:` citation number **43** (`grep -c "\.gms:"` → 43; backtick-delimited citation tokens: 38), not "100+". "3 output" interface variables miscounts: `v16_dem_waste` is *not* an interface variable — the doc says so itself at line 334 — so module 16 exposes two interface **variables** (`vm_supply`, `vm_dem_seed`) plus one interface **parameter** (`fm_attributes`), which the metric omits entirely. The input count of 7 is correct. "Zero errors / 100% verified" is falsified by B01-B07 above and, per this repo's Rule 4, is an unmeasured figure with no re-runnable artifact behind it.

**Fix**: replace the block with re-derivable numbers or delete it; at minimum drop the "zero errors / 100% verified" assertions and re-count length and citations at each sync.

---

### B09 — Minor — `attribution_read` — doc:700, doc:703

**Claim**: "**Centrality**: Mid-range hub (provides to 1 major consumer [Module 21] ...)"; "**Provides to**: Module 21 (trade) via `vm_supply(i,k)`".

**Reality**: contradicts the doc's own (correct) line 566. Module 16 also provides `vm_dem_seed` to Module 50 (`macceff_aug22`, the only and default realization, `default.cfg:1500`) at `modules/50_nr_soil_budget/macceff_aug22/equations.gms:42`, inside `q50_nr_withdrawals`; and the interface parameter `fm_attributes` to eight modules (see B02). Role map: `vm_dem_seed` → `read_by: ["16","50"]`. A reader working from the Dependency-Chains section alone would miss both.

**Fix**: "**Provides to**: Module 21 (`vm_supply`, `modules/21_trade/selfsuff_reduced/equations.gms:14`), Module 50 (`vm_dem_seed`, `modules/50_nr_soil_budget/macceff_aug22/equations.gms:42`), and eight modules via the shared table `fm_attributes`."

---

## Verified-correct (spot list, so the next auditor does not re-tread)

- All 8 equation formulas — character-level match with `modules/16_demand/sector_may15/equations.gms`.
- All 8 equation line spans and all 8 equation domains (`i2,kcr` / `i2,kap` / `i2,ksd` / `i2,kres` / `i2` / `i2,kall` / `i2,kcr` / `i2,kforestry`).
- Variable declarations: `vm_supply` `declarations.gms:11`, `v16_dem_waste` :12, `vm_dem_seed` :13; types, domains, units all correct.
- Set declarations `ksd`/`kres`/`kap`/`kli`/`kli_rd`/`kforestry` at `sets.gms:10-11/13-14/16-19/21-22/24-25/27-28` with exact member lists; `alias(kap,kap4)` at :32.
- Input tables `f16_seed_shr` :10-13, `f16_waste_shr` :15-18, `fm_attributes` :20-23, `f16_domestic_balanceflow` :25-28, incl. units and the "not used in module 16's own equations" note for `fm_attributes` (confirmed: no `fm_attributes` occurrence in `modules/16_demand/sector_may15/equations.gms`).
- Usage line lists for `vm_dem_food` (21,33,42), `vm_dem_feed` (22,34,43,53,63), `vm_dem_processing` (23,44), `vm_dem_bioen` (25,47,55), `vm_prod_reg` (79), `vm_secondary_overproduction` (72) — all correct, as is the `(i,kall,kpr)` domain (`modules/20_processing/substitution_may21/declarations.gms:19`).
- "Module 21 is the ONLY equation-level consumer of `vm_supply`" — confirmed by whole-tree grep.
- `vm_dem_seed` → Module 50 citation `.../macceff_aug22/equations.gms:42` — exact.
- doc:692 "default trade does not use per-region `vm_import`/`vm_export`" — confirmed (`rg` over `modules/21_trade/selfsuff_reduced/` returns no match; positive control: `vm_prod_reg` = 6 hits in the same file).
- doc:550 "Module 16 has only one realization" — confirmed by `ls modules/16_demand/`.

## Deferred (not filed as bugs)

- doc:234 / doc:597 "waste share < 1, so the equation is well-defined": `f16_waste_shr` is a run-time-generated CSV (listed in `modules/16_demand/sector_may15/input/files`, not tracked), so the bound cannot be checked from source.
- doc:207-208 "Directly links livestock demand to grassland requirements / Critical for Module 31": module 31 does not read `vm_supply` (role map `read_by: ["16","21"]`); the path is transitive 16 → 21 → 17 → 31. Wording is soft enough ("critical for", not "consumed by") that I am not filing it — but a rewrite naming the chain would be an improvement.
- doc:446 balance-flow sign convention ("Positive values increase supply (add to use side)") — internally consistent with the `=e=`, but the phrasing is ambiguous; not decidable against code without the input CSV.
- doc:121 "Includes feed (for animals that consume animal products, e.g., fishmeal)" — interpretive, no code test.
- doc:683 "participates in 1 conservation law" — a taxonomy statement of the docs, not a code claim.
