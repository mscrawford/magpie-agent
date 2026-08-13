# Round 62 depth audit — `modules/module_16.md`, lens `consumer_read`

**Target doc**: `modules/module_16.md` (758 lines)
**Ground truth**: MAgPIE `develop` read-only worktree, HEAD `2c02843ec` ("Merge pull request #919 from alexkoberle/dyn_reg_tau")
**Defaults source**: `config/default.cfg`
**Role map**: `audit/integrated/depth_rolemap.json`
**Claims verified**: 62
**Bugs confirmed**: 10 (3 Major, 6 Minor, 1 Informational)

---

## Scope of the lens

Entered from the consumer side for every interface object module 16 declares
(`vm_supply`, `vm_dem_seed`, `v16_dem_waste`, `fm_attributes`, `f16_*`, and the
sets in `sets.gms`), and for every variable module 16 reads. For each object:
whole-tree grep of **both** `NAME(` and `NAME.`, run as isolated commands, with
positive controls before any absence claim, then cross-checked against
`depth_rolemap.json`.

**Role map agreed with code on every variable checked** — no map/grep
discrepancy. The map does not cover set exports or per-equation read sites,
which is where most of this round's findings sit.

### Consumer sets that check out (no bug)

| Object | Doc claim | Code |
|---|---|---|
| `vm_supply` | "Module 21 … the ONLY equation-level consumer" (doc:565) | ✅ Only `21_trade` reads it. `rg 'vm_supply\('` + `rg 'vm_supply\.'` + a second-method `grep -rn`: zero hits outside `16_demand`/`21_trade` (one prose hit in `modules/70_livestock/module.gms:18`, plus `CHANGELOG.md`). Cited site `modules/21_trade/selfsuff_reduced/equations.gms:14` is exact. |
| `vm_dem_seed` | "Module 50 (Nitrogen) … `macceff_aug22/equations.gms:42`" (doc:566) | ✅ Exact; sole external reader. `.`-form grep finds only module 16's own postsolve. |
| `v16_dem_waste`, `f16_seed_shr`, `f16_waste_shr`, `f16_domestic_balanceflow` | implied module-local | ✅ Zero references outside `16_demand` (verified with positive control). |
| Receives-input list (doc:556-562) | 15, 70, 20, 62, 60, 17 | ✅ Complete and correct for the module's equation RHS. |
| Equation locations / dimensions / formulas (all 8) | doc:66-287 | ✅ All 8 line ranges, all 8 domain tuples and all 8 formulas match `equations.gms` character-for-character. |
| Declaration lines, input-table lines, set lines | doc:295-499 | ✅ All match (`declarations.gms:11,12,13`; `input.gms:10-13,15-18,20-23,25-28`; `sets.gms:10-11,13-14,16-19,21-22,24-25,27-28,32-33`). |
| Default realization | `sector_may15`, sole realization | ✅ `config/default.cfg:611`; `ls modules/16_demand/` → only `sector_may15`. |

---

## Bugs

### B1 — `kforestry2` claimed unused; module 32 uses it  🟠 Major

- **doc_line**: `module_16.md:499`
- **claim**: "``alias(kforestry,kforestry2)``: Reserved for potential future use"
- **reality**: `kforestry2` is used in the default (and only) realization of module 32:
  `p32_forestry_product_dist(t,i,kforestry)$(…) = p32_demand_forestry_future(t,i,kforestry) / sum(kforestry2, p32_demand_forestry_future(t,i,kforestry2));`
- **file_evidence**: `modules/32_forestry/dynamic_may24/presolve.gms:207` (realization confirmed default at `config/default.cfg:995`, and it is the only directory under `modules/32_forestry/`)
- **verify_cmd**: `rg -n 'kforestry2' --glob '*.gms' .` → exactly 2 hits: `modules/16_demand/sector_may15/sets.gms:33` (the alias) and `modules/32_forestry/dynamic_may24/presolve.gms:207` (the use)
- **why it matters**: this is a zero-consumer claim on an object module 16 exports. A maintainer trusting "reserved for future use" would delete the alias and break compilation of the default forestry realization.
- **fix**: replace with — "``alias(kforestry,kforestry2)``: used by `32_forestry` to normalise the forestry product distribution (`modules/32_forestry/dynamic_may24/presolve.gms:207`); do not remove."

### B2 — `fm_attributes` reader list omits three default-active modules  🟠 Major

- **doc_line**: `module_16.md:567`
- **claim**: "Shared input table `fm_attributes` … is read by many modules (18_residues, 20_processing, 53_methane, 55_awms, 50_nr_soil_budget)"
- **reality**: eight modules read it. The list omits `15_food`, `60_bioenergy`, `70_livestock` — all three in their **default** realizations:
  - `modules/15_food/anthro_iso_jun22/postsolve.gms:22,26` — `fm_attributes("wm", kfo)` (default per `config/default.cfg:413`)
  - `modules/60_bioenergy/1st2ndgen_priced_feb24/equations.gms:17,74,75` — `fm_attributes("ge",…)` (default per `config/default.cfg:2003`)
  - `modules/70_livestock/fbask_jan16/preloop.gms:65,76` — `fm_attributes("nr",…)` (default per `config/default.cfg:2167`)
- **file_evidence**: `modules/60_bioenergy/1st2ndgen_priced_feb24/equations.gms:17`
- **verify_cmd**: `rg -n 'fm_attributes' --glob '*.gms' . | grep -v '^\./modules/16_demand/'` → hits in `60_bioenergy`, `20_processing`, `50_nr_soil_budget`, `15_food`, `18_residues`, `70_livestock`, `55_awms`, `53_methane` (8 modules)
- **why it matters**: R20 anchor class — an incomplete consumer set on a shared table. `60_bioenergy` is additionally *in* the `realization.gms` recipient list the doc line is trying to explain, so omitting it defeats the sentence's own purpose.
- **fix**: list all eight readers — "…read by `15_food`, `18_residues`, `20_processing`, `50_nr_soil_budget`, `53_methane`, `55_awms`, `60_bioenergy`, `70_livestock`".

### B3 — Food-balance law restated over `k`; `q21_notrade` omitted, so pasture and residues are misdescribed  🟠 Major

- **doc_line**: `module_16.md:689` (with `module_16.md:692`)
- **claim**: ```sum(i, vm_prod_reg(i,k)) >= sum(i, vm_supply(i,k)) + f21_trade_balanceflow(k)``` presented as "**Food Balance Equation** (Module 21, default selfsuff_reduced - q21_trade_glo)", followed by "it enforces a global supply>=demand pool (`modules/21_trade/selfsuff_reduced/equations.gms:13-15`)"
- **reality**: `q21_trade_glo` is declared over `k_trade`, not `k` (`modules/21_trade/selfsuff_reduced/declarations.gms:27`; body at `equations.gms:12-14`). Non-tradables are balanced **per superregion**, not globally, by a separate equation the doc never mentions:
  `q21_notrade(h2,k_notrade).. sum(supreg(h2,i2),vm_prod_reg(i2,k_notrade)) =g= sum(supreg(h2,i2), vm_supply(i2,k_notrade));`
  `k_notrade` = `oilpalm, foddr, pasture, res_cereals, res_fibrous, res_nonfibrous, begr, betr` (`modules/21_trade/selfsuff_reduced/sets.gms:11-12`). Pasture and all three residues are exactly the outputs of `q16_supply_pasture` and `q16_supply_residues` — two of module 16's six documented supply balances — so for them the doc's stated conservation law is the wrong one.
- **file_evidence**: `modules/21_trade/selfsuff_reduced/equations.gms:19` and `modules/21_trade/selfsuff_reduced/sets.gms:11-12`
- **verify_cmd**: `cat -n modules/21_trade/selfsuff_reduced/sets.gms` → line 11-12 `k_notrade(kall) / oilpalm, foddr, pasture, res_cereals, res_fibrous, res_nonfibrous,begr,betr /`; `sed -n '12,19p' modules/21_trade/selfsuff_reduced/equations.gms` → `q21_trade_glo(k_trade)` at 12, `q21_notrade(h2,k_notrade)` at 18-19
- **secondary**: the cited range `equations.gms:13-15` is off — `q21_trade_glo` spans 12-14 and line 15 is blank. Also, `vm_supply` is read at **seven** sites in the default trade realization (`:14` `q21_trade_glo`, `:19` `q21_notrade`, `:33`/`:41` via macro `m21_baseline_production` in `q21_trade_reg`/`q21_trade_reg_up`, `:49` `q21_excess_dem`, `:65` `q21_cost_trade_tariff`, `:72` `q21_cost_trade_margin`), the last two feeding the objective — not just the one equation the doc names.
- **fix**: write the tradable law over `k_trade` and cite `equations.gms:12-14`; add the non-tradable law `sum(supreg(h,i), vm_prod_reg(i,k_notrade)) >= sum(supreg(h,i), vm_supply(i,k_notrade))` (`equations.gms:18-19`) with the `k_notrade` membership; note that `vm_supply` also enters `q21_cost_trade_tariff`/`q21_cost_trade_margin`.

### B4 — Dependency-chain block omits Module 50, contradicting doc:566  🟡 Minor

- **doc_line**: `module_16.md:703` (with `module_16.md:700`)
- **claim**: "**Provides to**: Module 21 (trade) via `vm_supply(i,k)`" / "provides to 1 major consumer [Module 21]"
- **reality**: module 16 also provides `vm_dem_seed` to `50_nr_soil_budget`, which the same doc states correctly 137 lines earlier (doc:566).
- **file_evidence**: `modules/50_nr_soil_budget/macceff_aug22/equations.gms:42` (`- vm_dem_seed(i2,kcr) * fm_attributes("nr",kcr)`, inside `q50_nr_withdrawals`)
- **verify_cmd**: `rg -n 'vm_dem_seed\(' --glob '*.gms' .` → 4 hits: `16_demand/…/declarations.gms:13`, `…/equations.gms:26`, `…/equations.gms:78`, `50_nr_soil_budget/macceff_aug22/equations.gms:42`
- **fix**: "**Provides to**: Module 21 (trade) via `vm_supply`; Module 50 (soil N budget) via `vm_dem_seed`" and "provides to 2 consumers".

### B5 — `fm_attributes` given as the reason `realization.gms` lists 32_forestry; it is not, and the set exports are undocumented  🟡 Minor

- **doc_line**: `module_16.md:567`
- **claim**: "…this, not `vm_supply`, is why realization.gms lists those as recipients"
- **reality**: `realization.gms:11-12` lists `32_forestry` as a recipient, but `32_forestry` reads **no** `fm_attributes` and no module-16 variable. Its dependency is on module 16's **sets** — `kforestry` (`sets.gms:27-28`) and the `kforestry2` alias (`sets.gms:33`). More broadly, module 16's `sets.gms` is the declaration site for `kap`, `kli`, `kli_rd`, `ksd`, `kres`, `kforestry`, consumed across 14 other modules (`11_costs, 18_residues, 20_processing, 32_forestry, 35_natveg, 42_water_demand, 50_nr_soil_budget, 51_nitrogen, 53_methane, 55_awms, 60_bioenergy, 62_material, 70_livestock, 71_disagg_lvst, 73_timber`). The "Provides Output To" section lists none of this.
- **file_evidence**: `modules/32_forestry/dynamic_may24/presolve.gms:207`
- **verify_cmd**: `rg -n 'fm_attributes' modules/32_forestry/` → `NONE`; positive controls in the same command: `rg -c 'fm_attributes' modules/53_methane/ipcc2006_aug22/equations.gms` → `4`, `rg -c 'kforestry' modules/32_forestry/dynamic_may24/presolve.gms` → `9`
- **fix**: add a "Set exports" bullet to *Provides Output To* naming the six sets and their consuming modules, and attribute `32_forestry`'s presence in the `realization.gms` recipient list to `kforestry`/`kforestry2`, not `fm_attributes`.

### B6 — `vm_dem_material` said to appear in "all supply balances"  🟡 Minor

- **doc_line**: `module_16.md:366`
- **claim**: "**Usage**: `equations.gms:24,36,46,54,87` (all supply balances)"
- **reality**: five of six. `q16_supply_pasture` (`equations.gms:62-63`) has no `vm_dem_material` term, even though `pasture` **is** in `kall_excl_kforestry` and therefore does get a `vm_dem_material` value from `q62_dem_material`.
- **file_evidence**: `modules/62_material/exo_flexreg_apr16/sets.gms:20` (`… others,cottn_pro,foddr, pasture, begr, betr,`) and `modules/16_demand/sector_may15/equations.gms:62-63`
- **verify_cmd**: `rg -n 'vm_dem_material' --glob '*.gms' .` → in module 16 only lines 24, 36, 46, 54, 87; no hit inside the pasture balance at 62-63
- **fix**: "(crops, livestock, secondary, residues, forestry — **not** pasture; note `pasture` is nonetheless in `kall_excl_kforestry`, so `vm_dem_material(i,\"pasture\")` is set by `q62_dem_material` and simply not consumed here)".

### B7 — `v16_dem_waste` said to feed back into "all supply balance equations"  🟡 Minor

- **doc_line**: `module_16.md:332`
- **claim**: "**Usage**: Fed back into all supply balance equations as a demand component."
- **reality**: four of six — crops (`:27`), livestock (`:35`), secondary (`:45`), residues (`:56`). Absent from `q16_supply_pasture` (`:62-63`) and `q16_supply_forestry` (`:85-88`). The doc states the correct fact elsewhere (doc:206 "Pasture is unique in having no waste…", doc:281 "Forestry products have only material use"), so line 332 also contradicts the rest of the doc.
- **file_evidence**: `modules/16_demand/sector_may15/equations.gms:27,35,45,56`
- **verify_cmd**: `rg -n 'v16_dem_waste' modules/16_demand/sector_may15/equations.gms` → `27, 35, 45, 56, 70` (70 is the LHS of `q16_waste_demand`); nothing at 62-63 or 85-88
- **fix**: "Fed back into the crop, livestock, secondary-product and residue supply balances; the pasture and forestry balances do not include a waste term."

### B8 — `kpr` glossed as "processing type"  🟡 Minor

- **doc_line**: `module_16.md:388`
- **claim**: "**Dimensions**: `(i,kall,kpr)` - regions × commodity × processing type"
- **reality**: `kpr(kall) Products that can be processed` — a commodity subset (`tece, maiz, trce, rice_pro, soybean, …, oils, oilcakes`), not an activity set. The processing-activity sets are `processing_subst20` / `processing20` (`milling, refining, extracting, distilling, fermentation, breeding, ginning, substitutes`).
- **file_evidence**: `modules/20_processing/substitution_may21/sets.gms:10-13` (`kpr`) vs `:20-24` (`processing_subst20` / `processing20`)
- **verify_cmd**: `sed -n '1,40p' modules/20_processing/substitution_may21/sets.gms` → line 10 `kpr(kall) Products that can be processed`; line 20 `processing_subst20 Processing activities`
- **fix**: "regions × commodity × **source primary/secondary product processed** (`kpr`, `modules/20_processing/substitution_may21/sets.gms:10-13`)".

### B9 — Quality-metric block is unbacked and wrong in three of four figures  🟡 Minor

- **doc_line**: `module_16.md:654` (block spans 654-661, restated at 675)
- **claim**: "Documentation length: ~1050 lines"; "File:line citations: 100+ (every claim sourced)"; "Interface variables documented: 3 output + 7 input (complete)"; "**Zero errors found**"; "**Quality**: 100% verified, zero errors"
- **reality**: the file is **758** lines; it contains **44** `file.gms:NN`-style citations (**39** unique), not 100+; "3 output **interface** variables" counts `v16_dem_waste`, which doc:334 itself says is *not* an interface variable (2 `vm_` + 1 `v16_`); and "zero errors" is falsified by B1-B8 above.
- **file_evidence**: n/a (claims are about the doc itself)
- **verify_cmd**: `wc -l modules/module_16.md` → `758`; `grep -oE '[A-Za-z0-9_./]+\.(gms|cs3|csv):[0-9]+(-[0-9]+)?' modules/module_16.md | wc -l` → `44` (`sort -u | wc -l` → `39`)
- **why it matters**: AGENT.md's "NO FIGURE WITHOUT AN ARTIFACT" rule — these are exactly the self-citing, unmeasured figures that the "9.52" post-mortem is about.
- **fix**: drop the unbacked figures, or replace with re-derivable ones and name the command. Replace "Zero errors found / 100% verified" with the last audit round and date.

### B10 — `scaling.gms` missing from the Source Files inventory  🟢 Informational

- **doc_line**: `module_16.md:11`
- **claim**: the "**Source Files**" list enumerates 6 files (realization, declarations, equations, input, sets, postsolve)
- **reality**: the realization has 7 `.gms` files; `modules/16_demand/sector_may15/scaling.gms` is included by `realization.gms:20` in the `scaling` phase. Its seven `q16_*.scale` statements are all commented out, so the omission is inert today — but the doc pairs the list with "**Module Completeness**: ✅ VERIFIED" (doc:646).
- **file_evidence**: `modules/16_demand/sector_may15/realization.gms:20`
- **verify_cmd**: `ls modules/16_demand/sector_may15/` → `declarations.gms equations.gms input input.gms postsolve.gms realization.gms scaling.gms sets.gms`; `cat -n .../scaling.gms` → lines 8-14 all begin with `*`
- **fix**: add "- `modules/16_demand/sector_may15/scaling.gms` (equation scaling factors — all currently commented out)".

---

## Deferred (not bugs; recorded so the next auditor does not re-litigate)

1. **`vm_dem_food` "Source: Module 15" (doc:341)** — the role map lists `populated_by: ['15','20']`, and `modules/20_processing/substitution_may21/equations.gms:32-33` does put `vm_dem_food(i2,kcereals20)` on an equation LHS. **Not flagged**: module 20's own comment (`equations.gms:29-30`) states cereal milling "is not counted as processing but derived from food use of cereals", i.e. the causal direction runs 15 → 20. Calling this a wrong producer set would be a data-flow-direction false positive. (Module 15 also fixes `vm_dem_food.fx(i,knf)=0` at `anthro_iso_jun22/presolve.gms:217`.)
2. **"Critical for Module 31 (Pasture) land allocation" (doc:208)** — module 31 does not read `vm_supply`; the link is transitive (16 → `q21_notrade` → `vm_prod_reg` → 17 → 31). The sentence is causal, not an attribution claim, so no bug raised — but a future auditor should not read it as a direct-consumer claim.
3. **"waste share < 1, so equation is well-defined" (doc:234)** — cannot verify: `modules/16_demand/sector_may15/input/` contains only `files` in the worktree; `f16_waste_shr.csv` is a run-time product and not present.
4. **`kall` coverage by the six supply balances** — not checked whether `kcr ∪ kap ∪ ksd ∪ kres ∪ {pasture} ∪ kforestry` exhausts `kall` (`q16_waste_demand` is declared over all `kall`, so `v16_dem_waste` is computed for members with no supply balance). The doc makes no explicit completeness claim here, so no bug raised.
5. **Cross-doc links** (`nitrogen_food_balance.md` Part 2 §2.2-2.4, `circular_dependency_resolution.md` §8.2) — not code-checkable under this lens.
6. **`f16_domestic_balanceflow` sign convention (doc:446)** — consistent with the RHS placement in all five balances, but the actual data sign distribution could not be checked (input file absent, see 3).

---

## Method notes

- Every absence claim used two methods (`rg` and `grep -rn`) plus a positive control in the same directory; each grep probe was run as its own command (no `find -exec` chaining, no `&&` chains that a no-match exit-1 could truncate).
- `depth_rolemap.json` and the greps agreed on every variable checked (`vm_supply`, `vm_dem_seed`, `vm_dem_food`, `vm_dem_feed`, `vm_dem_processing`, `vm_dem_material`, `vm_dem_bioen`, `vm_prod_reg`, `vm_secondary_overproduction`, `fm_attributes`). No discrepancy to report.
- Both `NAME(` and `NAME.` forms were grepped for every interface variable; no solution-level (`.l`/`.lo`/`.up`/`.fx`/`.m`) consumer of any module-16 variable exists outside module 16's own `postsolve.gms`.
- The three Major findings (B1, B2, B3) are all consumer-set/read-site defects, which is what this lens is for. B1 and B2 are R20-anchor-shaped (missed consumers in a refactor); B3 is a conservation-law scope error affecting two of the module's six supply balances.
