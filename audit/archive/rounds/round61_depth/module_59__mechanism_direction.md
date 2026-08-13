# R61 depth audit — `modules/module_59.md` — lens: **mechanism_direction**

**Ground truth**: MAgPIE `develop` read-only worktree (all `file:line` below are that worktree unless the path starts with `audit/`, `cross_module/` or `modules/module_`, which are magpie-agent paths).
**Default realization**: `cellpool_jan23` (`config/default.cfg:1937`) — confirmed, doc leads with it correctly.
**Claims verified**: ~95 (35 file:line citations, 12 default values, 8 equation bodies, all 18 interface tokens read/populated by `cellpool_jan23`, 6 realization names, 4 file line counts, 2 cross-module registry entries).

**Verdict**: the doc's *headline* dependency arithmetic (9 distinct modules, 5 in / 5 out, M52 both sides) is **correct and reproducible** — I re-derived the full interface-token set for `cellpool_jan23` and it matches. The defects cluster in three places: (1) an **R58-badged advisory that is false at defaults**, (2) **§9 "Module Interfaces", which never received the R58 correction** and still carries the incomplete sets, and (3) a **"no optimization feedbacks / not in the nitrogen balance" pair of mechanism claims contradicted by both the GAMS code and the agent's own cross-module registry**.

16 bugs: 0 Critical, 6 Major, 9 Minor, 1 Informational.

---

## What I re-derived and found CORRECT (so it is not re-litigated later)

Full interface-token inventory of the default realization
(`grep -ohE '\b(vm|pm|pcm|fm|im|sm)_[a-zA-Z0-9_]+' modules/59_som/cellpool_jan23/*.gms | sort -u`) →
`fm_carbon_density, fm_croparea, pcm_carbon_stock, pcm_land, pm_avl_cropland_iso, pm_climate_class, pm_land_start, sm_fix_cc, vm_area, vm_carbon_stock, vm_cost_scm, vm_fallow, vm_land, vm_landexpansion, vm_lu_transitions, vm_nr_som, vm_nr_som_fertilizer, vm_treecover`.

- **Upstream = {10, 29, 30, 45, 52}** — confirmed. `vm_land`/`pcm_land`/`pm_land_start`/`vm_lu_transitions`/`vm_landexpansion` → M10 (`landmatrix_dec18`, `config/default.cfg:232`); `vm_area`/`fm_croparea` → M30; `vm_fallow`/`vm_treecover`/`pm_avl_cropland_iso` → M29; `pm_climate_class` → M45 (`45_climate/static/input.gms:10`, a `table` — doc citation **exact**); `fm_carbon_density` → M52.
- **Downstream = {11, 50, 51, 52, 56}** — confirmed at both endpoints: `vm_cost_scm` → `modules/11_costs/default/equations.gms:37`; `vm_nr_som_fertilizer` → `modules/50_nr_soil_budget/macceff_aug22/equations.gms:30`; `vm_nr_som` → `modules/51_nitrogen/rescaled_jan21/equations.gms:58`; `vm_carbon_stock(...,"soilc",...)` read **directly and in parallel** by `modules/52_carbon/normal_dec17/equations.gms:19` and `modules/56_ghg_policy/price_aug22/equations.gms:22` (not routed 59→52→56 — the doc gets this right at :1068, MANDATE 21 satisfied).
- **`vm_carbon_stock` declared in M56, populated by M59** (`56_ghg_policy/price_aug22/declarations.gms:34` — exact) — the DECLARED/POPULATED distinction at :1070-1071 is correct.
- **The `pcm_carbon_stock` split-ownership story (§3.4 + §6 Step 3b) is fully correct**: soil init `59_som/cellpool_jan23/preloop.gms:30-35` and `59_som/static_jan19/preloop.gms:11-12`; soil carry-forward `cellpool_jan23/postsolve.gms:13` and `static_jan19/postsolve.gms:9`; above-ground `ag_pools = /vegc, litc/` (`56_ghg_policy/price_aug22/sets.gms:209-210`) init `56_ghg_policy/price_aug22/preloop.gms:10-11`, carry-forward `postsolve.gms:8`. Consumers `q52_emis_co2_actual` (`52_carbon/normal_dec17/equations.gms:16-19`) and `q56_emis_pricing_co2` (`56_ghg_policy/price_aug22/equations.gms:19-22`) both confirmed.
- **Bug-fix note at :197 is accurate**: `git show 931db85c4` → "59_som: carry soil pcm_carbon_stock forward each timestep", **2026-06-25**, touching both realizations' `postsolve.gms`. Default `c56_emis_policy <- "reddnatveg_nosoil"` at `config/default.cfg:1831` — **exact**.
- **"M35 is not a dependency of the default"** (:1085) — confirmed: no M35-declared token appears in `cellpool_jan23`. The `static_jan19` counter-example (`vm_land_other` at `59_som/static_jan19/equations.gms:23-24`) — **exact**.
- All eight equation bodies quoted in §3 match `cellpool_jan23/equations.gms` verbatim at the cited line ranges; the lossrate math (56 % / 80 % / 96 %) is arithmetically right.

---

## Bugs

### BUG-01 — Major — `default_value` — doc:66-67
> "Both switches must be raised to activate it — setting only `s59_scm_target` leaves non-selected countries at zero."

**False at defaults.** `config/default.cfg:1969` sets `cfg$gms$policy_countries59 <- all_iso_countries`, and `modules/59_som/cellpool_jan23/input.gms:91-116` enumerates **249** ISO codes that are **set-identical** to the core `iso` set (verified programmatically: symmetric difference empty). So `p59_scm_country_switch(iso)=1` ∀ iso (`preloop.gms:104-105`) ⇒ `p59_country_weight(i)=1` ∀ i (`preloop.gms:109-110`) ⇒ `presolve.gms:31-33` collapses to

```
i59_scm_target(t,j) = i59_scm_scenario_fader(t) * s59_scm_target
```

`s59_scm_target_noselect` carries weight **exactly 0** out of the box; there are **no** non-selected countries. Raising `s59_scm_target` alone fully activates SCM everywhere. The doc's own §11.1 recipe (:663-669) does exactly that and is the correct one — so the advisory contradicts the doc's own worked example. The claim only becomes true if the user first *narrows* `policy_countries59`, which the doc never mentions is settable (`cfg$gms$policy_countries59`).

**Verify**: `python3` set-diff of `policy_countries59` vs `core/sets.gms` `iso` → `count 249 / 249, in iso not in policy: [], in policy not in iso: []`; `grep -n 'policy_countries59' config/default.cfg` → `1969:cfg$gms$policy_countries59  <- all_iso_countries`.

**Fix**: replace with — "The default `policy_countries59` is **all** ISO countries (`config/default.cfg:1969`), so `p59_country_weight = 1` everywhere and `s59_scm_target_noselect` has zero weight: raising `s59_scm_target` alone activates SCM globally. `s59_scm_target_noselect` only bites if `cfg$gms$policy_countries59` is narrowed first."

### BUG-02 — Major — `mechanism` — doc:1092
> "**Circular Dependencies** — None (SOM dynamics are slow, no optimization feedbacks)"

Module 59's outputs are **decision variables inside the same simultaneous solve** and reach the objective by three independent routes:
1. `vm_cost_scm` → `modules/11_costs/default/equations.gms:37` (objective term, directly a function of `vm_area` via `equations.gms:98-101`);
2. `vm_nr_som_fertilizer` → `modules/50_nr_soil_budget/macceff_aug22/equations.gms:30`, a term of `q50_nr_inputs`, where it substitutes one-for-one against the **free** variable `vm_nr_inorg_fert_reg` (:29) → fertilizer cost;
3. `vm_carbon_stock(...,"soilc",...)` → `q56_emis_pricing_co2` / `q52_emis_co2_actual` → emission costs.

Meanwhile M59's targets are driven by `vm_area`, `vm_land`, `vm_lu_transitions` — the same solve's decision variables. That closes the loop *within* one optimization; "slow dynamics" is a statement about the inter-timestep pool, not about in-solve feedback. The agent's own registry already records the cycle: `cross_module/circular_dependency_resolution.md:756` → `| **C8** | 51-50-59 | Nitrogen-Soil-SOM | Temporal |`.

**Verify**: `rg -n '59' cross_module/circular_dependency_resolution.md` → line 756 as above; `rg -n 'vm_nr_som_fertilizer' modules/50_nr_soil_budget/` → `macceff_aug22/equations.gms:30`; `rg -n 'vm_cost_scm' modules/11_costs/` → `default/equations.gms:37`.

**Fix**: "**Circular Dependencies**: registered as **C8 (51-50-59, Nitrogen-Soil-SOM)** in `cross_module/circular_dependency_resolution.md`. The *inter-timestep* pool carry (`pc59_som_pool`, `pcm_carbon_stock`) is sequential, but M59 is **not** feedback-free within a solve: `vm_cost_scm` (M11), `vm_nr_som_fertilizer` (M50, substitutes against free `vm_nr_inorg_fert_reg`) and the `soilc` slice of `vm_carbon_stock` (M52/M56 emission costs) all reach the objective, while `vm_area`/`vm_land`/`vm_lu_transitions` drive M59's targets."

### BUG-03 — Major — `mechanism` — doc:1046
> "**Not in** land, water, nitrogen (separate from soil N), or food balance"

The parenthetical is backwards: the coupling *is* into the soil-N budget. `vm_nr_som_fertilizer` is an additive term of `q50_nr_inputs` — M50's cropland nitrogen **input balance** (`modules/50_nr_soil_budget/macceff_aug22/equations.gms:22-32`, the term at :30) — and `vm_nr_som` is an emission-driving term at `modules/51_nitrogen/rescaled_jan21/equations.gms:58`. The agent's own balance doc already lists it: `cross_module/nitrogen_food_balance.md:18` → "**Module 59 (SOM)**: N release from soil organic matter turnover".

**Verify**: `rg -n 'vm_nr_som|Module 59' cross_module/nitrogen_food_balance.md` → `18:- **Module 59 (SOM)**: N release from soil organic matter turnover`; `awk 'NR>=22 && NR<=32' modules/50_nr_soil_budget/macceff_aug22/equations.gms` shows `+ sum(cell(i2,j2),vm_nr_som_fertilizer(j2))` inside `q50_nr_inputs`.

**Fix**: "**Participates in** the nitrogen balance (`cross_module/nitrogen_food_balance.md`) via `vm_nr_som_fertilizer` → `q50_nr_inputs` and `vm_nr_som` → M51 N₂O. **Not in** land, water, or food balance."

### BUG-04 — Major — `mechanism` — doc:182, 189, 352, 848
> :182 "topsoil pool (dynamic) + subsoil reference (**static**)" · :189 "**CRITICAL**: Subsoil carbon is NOT modeled dynamically" · :352 "**Static** subsoil carbon reference" · :848 "**Static reference value**"

These four survive the R58 correction that the doc itself records at :71-72 — which states that this exact wording already "misled a QA answerer into amplifying it to *static / derived once*". `i59_subsoilc_density(t_all,j) = fm_carbon_density(t_all,j,"other","soilc") - f59_topsoilc_density(t_all,j)` (`cellpool_jan23/preloop.gms:12`): **both** RHS terms are `t_all`-indexed and both vary with climate under the defaults `c52_carbon_scenario <- "cc"` (`config/default.cfg:1590`) and `c59_som_scenario <- "cc"` (`:1951`); it is read at the *current* timestep via `sum(ct,i59_subsoilc_density(ct,j2))` (`equations.gms:64`). The correct distinction is **exogenous / unresponsive to land use and management** — not time-invariant.

**Verify**: `sed -n '12p' modules/59_som/cellpool_jan23/preloop.gms`; `grep -n 'c52_carbon_scenario\|c59_som_scenario' config/default.cfg` → `1590`, `1951` (both `"cc"`).

**Fix**: replace "static" with "exogenous (LPJmL reference; time-varying under the default `cc` scenario, but unresponsive to land use or management)" at all four sites, and cross-link :71.

### BUG-05 — Major — `attribution_declare` — doc:1080
> "| **M52** (carbon) | `fm_carbon_density` | declared `52_carbon/normal_dec17/input.gms:31` |"

`fm_carbon_density` is **declared** at `modules/52_carbon/normal_dec17/input.gms:16` (`table fm_carbon_density(t_all,j,land,c_pools) LPJmL carbon density ...`). Line **31** is a conditional **re-assignment** — `fm_carbon_density(t_all,j,land_forest,c_pools)$(fm_carbon_density(...)=0) = fm_carbon_density(t_all,j,"other",c_pools);` — i.e. a POPULATE, not a DECLARE. 15-line drift onto a materially different statement kind, in the very table where the doc makes "populating is not declaring" load-bearing two lines later (:1070-1071). Module attribution itself is correct.

**Verify**: `rg -n 'table fm_carbon_density' modules/ core/` → single hit `modules/52_carbon/normal_dec17/input.gms:16`.

**Fix**: `declared 52_carbon/normal_dec17/input.gms:16 (a table); re-assigned for zero-forest cells at :31 and for urban soilc at :35`.

### BUG-06 — Major — `data_flow_direction` — doc:570-573 (§9.1 "Provides To")
> "**To Module 52 (Carbon)** via `vm_carbon_stock(j,land,"soilc",stockType)`"

§9.1 names **only M52**. `vm_carbon_stock` is read *directly and in parallel* by **M56** as well: `modules/56_ghg_policy/price_aug22/equations.gms:22` (`q56_emis_pricing_co2`), alongside `modules/52_carbon/normal_dec17/equations.gms:19` (`q52_emis_co2_actual`). The doc's own corrected table at :1068 lists both. `c_pools = /vegc, litc, soilc/` (`core/sets.gms:324-325`) and `emis_land` maps `crop_soilc` etc. (`core/sets.gms:332-335`), so the `soilc` slice genuinely reaches both.

**Verify**: rolemap `vm_carbon_stock.read_by = ['52','56','59']`; `rg -n 'vm_carbon_stock' modules/56_ghg_policy/price_aug22/equations.gms` → `:22`.

**Fix**: "**To Modules 52 (Carbon) and 56 (GHG policy)** via `vm_carbon_stock(j,land,"soilc",stockType)` — both read it *directly*, in parallel; M59 does not route through M52."

### BUG-07 — Major — `set_membership` — doc:575-595 (§9.2 "Receives From (Inputs)")
§9.2 enumerates only **M10, M30, M29** — it omits **M45** (`pm_climate_class`) and **M52** (`fm_carbon_density`), i.e. 2 of the 5 inbound modules. These are exactly the two modules the R58 correction added, and the correction landed in the Quick Reference (:27) and the "Depends on" table (:1073-1080) but **not** in §9 "Module Interfaces" — the section a reader most naturally consults for the interface inventory.

Reality: `pm_climate_class` read at `59_som/cellpool_jan23/preloop.gms:16,61,74,89`; `fm_carbon_density` read at `preloop.gms:12` and `:34`.

*Severity note*: the doc's own R58 block (:1052-1056) rates this omission **Critical** by the R20 anchor. I rate it **Major** here because the corrected set survives in two other places in the same doc (including :27, at the very top), so the "user misses two modules in a refactor" harm is not certain. A reviewer who weighs §9's authority higher should read this as Critical.

**Verify**: `grep -n 'pm_climate_class\|fm_carbon_density' modules/module_59.md` → hits at 27, 71, 186, 437, 453, 1079, 1080, 1082 — **none between 575 and 595**.

**Fix**: add to §9.2 — "**From Module 45 (Climate)** via `pm_climate_class(j,clcl)` — used in `preloop.gms:16,61,74,89` to map Köppen-Geiger cells onto IPCC climate zones" and "**From Module 52 (Carbon)** via `fm_carbon_density(t_all,j,land,c_pools)` — used at `preloop.gms:12` (subsoil density) and `preloop.gms:34` (non-cropland `pcm_carbon_stock` init)."

### BUG-08 — Minor — `citation` — doc:64
> "both switches default to 0 (`config/default.cfg:1975-1976`; `input.gms:11-12`)"

`cfg$gms$s59_scm_target <- 0` is at **:1978** and `cfg$gms$s59_scm_target_noselect <- 0` at **:1979**. Lines 1975-1976 are comments. (`input.gms:11-12` is exact.) The *values* are right.

**Verify**: `awk 'NR>=1970 && NR<=1996' config/default.cfg` → `1978: cfg$gms$s59_scm_target <- 0`, `1979: cfg$gms$s59_scm_target_noselect <- 0`.

**Fix**: `config/default.cfg:1978-1979`.

### BUG-09 — Minor — `citation` — doc:71
> "`c52_carbon_scenario = "cc"` (`:1587`)"

`cfg$gms$c52_carbon_scenario  <- "cc"` is at **:1590**; :1587 is the comment `# *   options:   cc        (climate change)`.

**Verify**: `grep -n 'c52_carbon_scenario' config/default.cfg` → `1590:cfg$gms$c52_carbon_scenario  <- "cc"   # def = "cc"`.

**Fix**: `:1590`.

### BUG-10 — Minor — `formula` — doc:558
> "Emission factor: `i51_ef_n_soil(i,n_pollutants_direct,"som")`"

The parameter is **4-dimensional**: `i51_ef_n_soil(t,i,n_pollutants_direct,emis_source_n_cropsoils51)` (`modules/51_nitrogen/rescaled_jan21/declarations.gms:20`), used as `sum(ct, i51_ef_n_soil(ct,i2,n_pollutants_direct,"som"))` (`equations.gms:58`). The doc drops the leading `t`; a reader grepping `i51_ef_n_soil(i,` finds nothing.

**Verify**: `rg -n 'i51_ef_n_soil' modules/51_nitrogen/` → declaration at `declarations.gms:20`, use at `equations.gms:58`.

**Fix**: `i51_ef_n_soil(t,i,n_pollutants_direct,"som")`, consumed as `sum(ct, ...)` at `modules/51_nitrogen/rescaled_jan21/equations.gms:58`.

### BUG-11 — Minor — `set_membership` — doc:1073-1080 ("Depends on" table)
The **module** set is right, but three variables `cellpool_jan23` actually reads are missing from the per-module "Variable(s) read" cells:
- `vm_landexpansion` (M10) — `equations.gms:91` (`q59_nr_som_fertilizer2`); present in §9.2 but not in this table;
- `fm_croparea` (M30) — `preloop.gms:17` (1995 cropland SOM initialisation) — **appears nowhere in the doc**;
- `pm_avl_cropland_iso` (M29) — `preloop.gms:110` (SCM country weighting) — **appears nowhere in the doc**.

**Verify**: `grep -ohE '\b(vm|pm|pcm|fm|im|sm)_[a-zA-Z0-9_]+' modules/59_som/cellpool_jan23/*.gms | sort -u` (18 tokens, listed above); `grep -n 'fm_croparea\|pm_avl_cropland_iso' modules/module_59.md` → no output.

**Fix**: M10 row → add `vm_landexpansion`; M30 row → add `fm_croparea` (`preloop.gms:17`); M29 row → add `pm_avl_cropland_iso` (`preloop.gms:110`).

### BUG-12 — Minor — `mechanism` — doc:218
> "Negative when cropland abandonment (transitions < target) → N sink"

`q59_nr_som` (`equations.gms:69-75`) sums **only** `vm_lu_transitions(j2,land_from,"crop")` — land that *is* cropland this timestep. Abandonment removes area from the legacy term **and** from `v59_som_target(j2,"crop")` symmetrically: at equilibrium the difference is 0, and while the pool is still converging downward (`p59_carbon_density(crop) > i59_cratio·f59_topsoilc_density`) it is **positive**, the opposite of the claim. Soil recovery on the now-non-crop land produces no `vm_nr_som` term at all. The sign actually turns negative when the cropland *target* rises above inherited legacy carbon — rising `f59_topsoilc_density` under the default `c59_som_scenario="cc"`, SCM activation, or a shift toward higher-`i59_cratio` crops / more `vm_treecover` / `vm_fallow`. The algebraic parenthetical "(transitions < target)" is correct; only the gloss is.

**Verify**: `awk 'NR>=69 && NR<=75' modules/59_som/cellpool_jan23/equations.gms` — the only transition index is `"crop"` as `land_to`.

**Fix**: "Negative (N sink) when the cropland equilibrium **rises above** the inherited legacy carbon — e.g. rising `f59_topsoilc_density` under `c59_som_scenario="cc"`, SCM activation, or a shift toward higher-`i59_cratio` crops / more treecover or fallow. Note the equation only sums transitions **into** `"crop"`: soil recovery on abandoned land is not an N sink here."

### BUG-13 — Minor — `formula` — doc:816 and doc:937
> :816 `Delta_SOM = lossrate * (target - previous) + transitions` · :937 `Expected = lossrate * (v59_som_target - pc59_som_pool) + transitions`

`q59_som_pool` (`equations.gms:46-52`) is `lossrate·v59_som_target + (1-lossrate)·Σ_{land_from} p59_carbon_density(ct,j,land_from)·vm_lu_transitions(j,land_from,land)`. The legacy term is the **transition-weighted density**, not `pc59_som_pool` of the previous timestep, and it is **multiplied by `(1-lossrate)`**, not added on. The doc's own §3.3 "Key Innovation" (:169) says exactly this — these two diagnostics contradict it and would not reproduce the model in any cell with land-use change.

**Fix**: `Expected = lossrate*v59_som_target(j,land) + (1-lossrate)*sum(land_from, p59_carbon_density(t,j,land_from)*vm_lu_transitions(j,land_from,land))`.

### BUG-14 — Minor — `citation` — doc:544
> "**Step 4**: Write all output variables (`postsolve.gms:13-65`)"

`cellpool_jan23/postsolve.gms:13` is the **`pcm_carbon_stock` soil carry-forward** (the line added by 931db85c4 and documented separately at doc:191-195), not an output write. The R-generated output block is **16-67** (START marker :15, END marker :68). §8 also omits the carry-forward from its step list entirely, so the doc's postsolve walkthrough silently drops its most consequential line.

**Verify**: `cat -n modules/59_som/cellpool_jan23/postsolve.gms` → `13: pcm_carbon_stock(...) = vm_carbon_stock.l(...)`, `15: R SECTION START`, `16: ov59_som_target(...,"marginal")`, `67: oq59_cost_scm(t,j,"lower")`, `68: R SECTION END`.

**Fix**: insert "**Step 4**: Carry the soil carbon stock forward (`postsolve.gms:13`) — see §3.4" and renumber the output-write step to `postsolve.gms:16-67`.

### BUG-15 — Minor — `default_value` — doc:713-719 (§11.4 "Regional SCM Policy")
```r
# In sets declaration or config script:
policy_countries59 <- c("AUT", "BEL", ...)
s59_scm_target <- 0.5
s59_scm_target_noselect <- 0.1
```
The handle is `cfg$gms$policy_countries59` (`config/default.cfg:1969`, default `all_iso_countries`) and `cfg$gms$s59_scm_target` / `cfg$gms$s59_scm_target_noselect` (`:1978-1979`) — every other recipe in §11 uses the `cfg$gms$` prefix. A bare `policy_countries59 <- c(...)` in a start script has no effect. The section also never states that the default is *all* countries, which is the root of BUG-01.

**Verify**: `rg -n 'policy_countries59' .` (repo root) → only `config/default.cfg:1969`, `modules/59_som/cellpool_jan23/input.gms:91`, `.../preloop.gms:105`.

**Fix**: prefix all three with `cfg$gms$` and add "the default is `all_iso_countries`, so `s59_scm_target_noselect` has zero weight until you narrow this."

### BUG-16 — Minor — `citation` — doc:1105-1108
> "**Last Verified**: 2026-03-06 … **Changes Since Last Verification**: None (stable)"

`git log --since=2026-03-01 -- modules/59_som/` returns **two** commits, including the functional `931db85c4` (2026-06-25) that added the soil `pcm_carbon_stock` carry-forward to **both** realizations' `postsolve.gms`. The doc documents that very change at :191-197, so the footer contradicts the body.

**Fix**: "**Changes Since Last Verification**: `931db85c4` (2026-06-25) — soil `pcm_carbon_stock` carry-forward added to both realizations; documented in §3.4."

### BUG-17 — Informational — `other` — doc:1004-1007 ("Critical Files")
Claimed vs actual line counts (all four files end with `0x0a`, so `wc -l` is exact): `equations.gms` 103→**102**, `preloop.gms` 117→**116**, `presolve.gms` 34→**33**, `input.gms` 118→**117**. All four are off by exactly +1 (systematic, likely a counting method that added a phantom final line). The "8 equations" figure is **correct** (`declarations.gms:28-35`).

**Verify**: `wc -l modules/59_som/cellpool_jan23/*.gms` → 102 / 116 / 33 / 117; `tail -c 1 … | xxd -p` → `0a` for all four.

---

## Deferred (not bugs — flagged for a human, no edit proposed)

1. **Code-comment contradiction, doc is right**: `cellpool_jan23/preloop.gms:42` says the 15 %/yr lossrate gives "**44 %** in 5 years"; the doc says **56 %** (:14, :165). The doc is arithmetically correct (`1-0.85⁵ = 0.5563`; 0.4437 is the *remaining* share) and consistent with the 80 %/96 % values the same comment gives. This is an upstream **code-comment** defect, not a doc defect. Worth a MAgPIE-side issue, not a doc edit.
2. **`s59_nitrogen_uptake` is the only s59_* switch the doc lists (§10.4, §11.3) that is absent from `config/default.cfg`** (verified: `grep -c` → 0, positive control `s59_cost_scm_recur` → 1, repo-wide `rg` finds it only in `cellpool_jan23/input.gms:9` and `equations.gms:91`). `gms::check_config` (`scripts/start_functions.R:243`) *warns* on unknown cfg settings (`check_config.R:86`), while `lucode2::manipulateConfig` (`start_functions.R:346`) would still substitute the scalar in `input.gms`. So §11.3's recipe probably works but emits a warning. I did not run it; asserting either outcome statically would be over-claiming.
3. **The doc's stated counting rule is looser than the sets it produces.** Read literally ("reads a variable it declares"), M56 would also be *upstream*, because `cellpool_jan23/preloop.gms:32,35` read `pcm_carbon_stock` on the RHS — but only values M59 itself wrote two lines earlier. The doc's 5-in/5-out split is substantively right; the rule wording could gain "…excluding values the module itself wrote in the same phase."
4. **Upstream code typo**: `cellpool_jan23/realization.gms:9` calls the realization "cellpool_**aug**23"; the directory and config value are `cellpool_jan23`. The doc correctly uses `jan23` throughout. Code-side, not doc-side.
5. **§14 (:879, :903) "8 % yield penalty"** — `s14_yld_reduction_soil_loss = 0.08` (`modules/14_yields/managementcalib_aug19/input.gms:21`, default realization per `config/default.cfg:357`) and `s14_degradation = 0` (`config/default.cfg:392`), so "8 %" and "OFF by default" are both right. The block at `preloop.gms:190-195` also applies a *pollinator-sufficiency* term the doc does not mention, and the 8 % scales the non-`soil_intact` share rather than applying flat. Marginal to Module 59; left alone.
6. Trivial, not worth an edit: :414 cites `sets.gms:22-24` for the 4 climate zones (declaration is 22-23, :24 is blank); :606-609 render `input.gms:84-85` with index `t` where the code uses `t_all`; :478-481 "Step 9 (`preloop.gms:112-116`)" includes :112, which initialises `pc59_land_before`, not a carbon density, and the pseudocode drops the `$(… > 1e-10)` guard present at :116.
7. §3.7's rationale sentence (:264) — "Existing cropland is assumed to already be at equilibrium" — is an interpretation not present in the code (the code comment at `equations.gms:93` only says "we assume a maximum of 200 kg on the expanded area"), and cropland at constant area but changing crop mix does generate non-zero `vm_nr_som` while receiving no fertilizer credit. Too interpretive to file as a bug.
