# R61 depth audit — `modules/module_59.md` — lens: `consumer_read`

**Target doc**: `modules/module_59.md` (1109 lines)
**Ground truth**: MAgPIE `develop` read-only worktree, HEAD `2c02843ec` ("Merge pull request #919 from alexkoberle/dyn_reg_tau")
**Default realization**: `cellpool_jan23` (`config/default.cfg:1937`) — confirmed; only two realizations exist (`modules/59_som/module.gms:20-21`)
**Role map**: `audit/integrated/depth_rolemap.json` consulted first for every `vm_`/`pm_`/`fm_`/`pcm_` attribution claim, then confirmed with both-endpoints greps (`NAME(` **and** `NAME.`) plus a second method and a positive control for every absence claim.

**Claims verified**: 78
**Bugs found**: 12 (0 Critical, 4 Major, 6 Minor, 2 Informational)

---

## What is CORRECT (checked, do not re-litigate)

The doc is unusually well-verified in its equation layer. Every one of these was re-derived this round:

- All 8 equation citations land exactly: `equations.gms:20-27` (`q59_som_target_cropland`), `:31-34`, `:46-52`, `:61-64`, `:69-75`, `:81-84`, `:88-91`, `:98-101`; plus the comment anchors `:54-56`, `:76`, `:93`. All 8 equations enumerated in `modules/59_som/cellpool_jan23/declarations.gms:28-35`.
- All 12 `preloop.gms` / `presolve.gms` / `postsolve.gms:8-10` citations land exactly, including the 4 `pm_climate_class` read sites `preloop.gms:16,61,74,89` (doc:1079) — an unusually precise claim, and correct.
- All `input.gms` defaults: `s59_nitrogen_uptake = 0.2` (`:9`), `s59_scm_target = 0` (`:11`), `s59_scm_target_noselect = 0` (`:12`), `s59_scm_scenario_start = 2025` (`:13`), `s59_scm_scenario_target = 2050` (`:14`), `s59_cost_scm_recur = 65` (`:15`); `c59_irrigation_scenario` default `on` (`:61`), `c59_som_scenario` default `cc` (`:72`); the literature block `:18-40`; the `nocc` / `nocc_hist` / irrigation-off overrides at `:84`, `:85`, `:70`.
- The SCM capability-vs-default callout (doc:60-67) is exactly right: both `s59_scm_target` and `s59_scm_target_noselect` are 0 in `config/default.cfg`, so `i59_scm_target ≡ 0` and `vm_cost_scm = 0` at defaults.
- **Consumer sets for the three M59-declared interface variables are exactly right and complete** (two methods + positive control):
  - `vm_cost_scm` → **only** M11, `modules/11_costs/default/equations.gms:37` (inside `q11_cost_reg`). No phantom, no omission.
  - `vm_nr_som` → **only** M51, `modules/51_nitrogen/rescaled_jan21/equations.gms:58`.
  - `vm_nr_som_fertilizer` → **only** M50, `modules/50_nr_soil_budget/macceff_aug22/equations.gms:30` (inside `q50_nr_inputs`) — the doc's line-level citation at doc:238 is exact.
- The `vm_carbon_stock` DECLARE/POPULATE split (doc:1068-1071) is correct: declared `modules/56_ghg_policy/price_aug22/declarations.gms:34`, M59 populates only the `"soilc"` slice at `modules/59_som/cellpool_jan23/equations.gms:62`.
- The `pcm_carbon_stock` carry-forward story (doc:191-197) is fully correct, including commit `931db85c4` ("59_som: carry soil pcm_carbon_stock forward each timestep", 2026-06-25), the `ag_pools = /vegc, litc/` split (`modules/56_ghg_policy/price_aug22/sets.gms:209-210`), and every file:line in it: `cellpool_jan23/postsolve.gms:13`, `static_jan19/postsolve.gms:9`, `56_ghg_policy/price_aug22/postsolve.gms:8`, `preloop.gms:10-11`, `static_jan19/preloop.gms:11-12`, `c56_emis_policy = reddnatveg_nosoil` at `config/default.cfg:1831`.
- `q56_emis_pricing_co2` cited at `modules/56_ghg_policy/price_aug22/equations.gms:19` is the equation header line (body at `:22`) — correct, not drift.
- The M52/M56 relationship is correctly described as **parallel, not serial**: both read `pcm_carbon_stock` / `vm_carbon_stock` independently (`modules/52_carbon/normal_dec17/equations.gms:19` and `modules/56_ghg_policy/price_aug22/equations.gms:22`). No false hand-off claim.
- Realization names all real and all default-correct: `landmatrix_dec18`, `default` (11_costs), `macceff_aug22`, `rescaled_jan21`, `normal_dec17`, `price_aug22`, `static` (45_climate).
- The M35 realization-aware note (doc:1085-1088) is right: `cellpool_jan23` reads no M35-declared variable; `static_jan19` reads `vm_land_other` at `modules/59_som/static_jan19/equations.gms:23-24` (`"othernat"` and `"youngsecdf"`) — exact.
- `static_jan19` = IPCC 2006 (`modules/59_som/static_jan19/realization.gms:8-9`) ✓; sets (`noncropland59`, `climate59`, `climate59_2019` incl. unused boreal zones) ✓; all `ov*`/`oq*` output names in §12.2 exist in `declarations.gms:51-63` ✓.

---

## BUGS

### BUG-1 — Major — `attribution_read` — §9.2 "Receives From" omits M45 and M52 (the exact set R58 corrected elsewhere in this doc)

**doc_line**: `module_59.md:575` (section spans 575-595)

**Claim**: §9.2 "Receives From (Inputs)" enumerates only three upstream modules — M10 (`vm_land`, `vm_lu_transitions`, `vm_landexpansion`), M30 (`vm_area`), M29 (`vm_fallow`, `vm_treecover`).

**Reality**: `cellpool_jan23` also reads two further modules' interfaces, both in `preloop`:
- `pm_climate_class` (declared `modules/45_climate/static/input.gms:10`, a `table`) read at `modules/59_som/cellpool_jan23/preloop.gms:16,61,74,89`;
- `fm_carbon_density` (declared `modules/52_carbon/normal_dec17/input.gms:16`) read at `modules/59_som/cellpool_jan23/preloop.gms:12`.

Plus three more M10/M29/M30 interfaces the section omits: `pm_land_start` (`preloop.gms:20,31,34,112`), `pcm_land` (`presolve.gms:15,17,21,25,28`), `fm_croparea` (`preloop.gms:17`), `pm_avl_cropland_iso` (`preloop.gms:109-110`).

This is the *same* omission the R58 callout at doc:1052-1056 declares fixed ("the previous 'Depends on' set omitted **M45 and M52**… Severity Critical by the R20 anchor"). The fix was applied to the Dependency-Chains table (doc:1073-1080) and the Quick Reference (doc:27) but **not** to §9.2, which is the section a reader lands on when asking "what does M59 consume?".

**verify_cmd**:
`rg -n 'pm_climate_class|fm_carbon_density|pm_land_start|pcm_land|fm_croparea|pm_avl_cropland_iso' modules/59_som/cellpool_jan23/` → `preloop.gms:12 (fm_carbon_density), :16,:61,:74,:89 (pm_climate_class), :17 (fm_croparea), :20,:31,:34,:112 (pm_land_start), :109,:110 (pm_avl_cropland_iso); presolve.gms:15,17,21,25,28 (pcm_land)`. Role map agrees on all six (`read_by` includes `59`).

**Tier note**: Critical by the strict R20 anchor (wrong consumer/producer set). Downgraded to Major under the rubric §1 tie-breaker because the correct set appears twice elsewhere in the same doc, prominently flagged.

**Proposed fix**: Add to §9.2, after the M29 entry:
```
**From Module 45 (Climate)** via `pm_climate_class(j,clcl)`:
- Used in: preloop factor construction (`preloop.gms:16,61,74,89`)
- Purpose: map Köppen-Geiger classes to IPCC climate zones for the stock change factors

**From Module 52 (Carbon)** via `fm_carbon_density(t_all,j,land,c_pools)`:
- Used in: `preloop.gms:12` (subsoil density) and `preloop.gms:34` (non-cropland stock init)
- Purpose: full-profile soil carbon reference

**Also from Module 10**: `pm_land_start` (`preloop.gms:20,31,34,112`), `pcm_land` (`presolve.gms:15-28`)
**Also from Module 30**: `fm_croparea` (`preloop.gms:17`) — 1995 crop areas for pool initialization
**Also from Module 29**: `pm_avl_cropland_iso` (`preloop.gms:109-110`) — SCM country weighting
```

---

### BUG-2 — Major — `attribution_read` — §9.1 "Provides To" omits M56 as a consumer of the `soilc` slice

**doc_line**: `module_59.md:570`

**Claim**: "**To Module 52 (Carbon)** via `vm_carbon_stock(j,land,"soilc",stockType)`" — M52 is the only named consumer.

**Reality**: M56 reads the same `vm_carbon_stock` slice directly in `q56_emis_pricing_co2`, in parallel with M52 — not through M52. The sum runs over `emis_land(emis_oneoff,land,c_pools)` and `c_pools = /vegc,litc,soilc/` (`core/sets.gms:324-325`), so the `soilc` slice is structurally read.

**file_evidence**: `modules/56_ghg_policy/price_aug22/equations.gms:19-22`
```gams
 q56_emis_pricing_co2(i2,emis_oneoff) ..
  v56_emis_pricing(i2,emis_oneoff,"co2_c") =e=
                 sum((cell(i2,j2),emis_land(emis_oneoff,land,c_pools)),
                 (pcm_carbon_stock(j2,land,c_pools,"actual") - vm_carbon_stock(j2,land,c_pools,"%c56_carbon_stock_pricing%"))/m_timestep_length);
```

The doc states the correct 2-module set at doc:26 and doc:1068; §9.1 is the stale copy. (Role map: `vm_carbon_stock.read_by = [52, 56, 59]`.)

**verify_cmd**: `rg -n 'vm_carbon_stock\(' modules/` → readers are `52_carbon/normal_dec17/equations.gms:19` and `56_ghg_policy/price_aug22/equations.gms:22`; all other hits are populate-side (29, 31, 32, 34, 35, 59) or the declaration (`56.../declarations.gms:34`). Cross-checked with `rg -n 'vm_carbon_stock\.' modules/` — no additional solution-level readers (`.l` hits in 56/59 are writes or output-dumping; `34`/`31` are `.fx` populates).

**Tier note**: Critical by strict R20; Major under the tie-breaker (correct set present twice elsewhere).

**Proposed fix**: Retitle doc:570 to "**To Module 52 (Carbon) and Module 56 (GHG policy)** via `vm_carbon_stock(j,land,"soilc",stockType)`" and add "- Used in: `q52_emis_co2_actual` (`modules/52_carbon/normal_dec17/equations.gms:19`) and `q56_emis_pricing_co2` (`modules/56_ghg_policy/price_aug22/equations.gms:22`) — **parallel reads of the same interface, not a hand-off through M52**."

---

### BUG-3 — Major — `set_membership` — "Not in … nitrogen … balance" is false; M59 is a nitrogen-balance participant

**doc_line**: `module_59.md:1046`

**Claim**: "**Not in** land, water, nitrogen (separate from soil N), or food balance"

**Reality**: `vm_nr_som_fertilizer` is a term of the cropland nitrogen **input** balance, and `vm_nr_som` drives the `"som"` soil-emission source:
- `modules/50_nr_soil_budget/macceff_aug22/equations.gms:30` — inside `q50_nr_inputs(i2)`: `+ sum(cell(i2,j2),vm_nr_som_fertilizer(j2))`
- `modules/51_nitrogen/rescaled_jan21/equations.gms:58` — `sum(cell(i2,j2),vm_nr_som(j2)) * sum(ct, i51_ef_n_soil(ct,i2,n_pollutants_direct,"som"))`

The parenthetical "(separate from soil N)" is inverted: `vm_nr_som_fertilizer` *is* an input to the soil N budget. This also contradicts the canonical cross-module doc, which lists M59 as a nitrogen-balance participant in four places (`cross_module/nitrogen_food_balance.md:9,18,36,284`), and this doc's own doc:33-34, doc:238 and doc:560-563.

**verify_cmd**: `rg -n 'nr_som' modules/ --glob '!modules/59_som/**'` → exactly the two hits above (third hit is `modules/51_nitrogen/off/not_used.txt:8`, a non-realization note). `rg -n '59' cross_module/nitrogen_food_balance.md` → `9:## Part 1: Nitrogen Balance (Modules 50, 51, 59)`, `18:- **Module 59 (SOM)**: N release from soil organic matter turnover`, `36:| **SOM Mineralization** | 59 | …`, `284:| **Nitrogen Balance** | Flow | None | 50, 51, 59 |`.

**Proposed fix**: Replace doc:1041-1046 "Conservation Laws" block's closing line with:
```
**Nitrogen Balance (soil N)**
- **Role**: supplies `vm_nr_som_fertilizer` as an input term of `q50_nr_inputs`
  (`modules/50_nr_soil_budget/macceff_aug22/equations.gms:30`) and `vm_nr_som` as the
  driver of the `"som"` emission source in M51
  (`modules/51_nitrogen/rescaled_jan21/equations.gms:58`)
- **Details**: `cross_module/nitrogen_food_balance.md` Part 1

**Not in** land, water, or food balance
```

---

### BUG-4 — Major — `mechanism` — three residual "static subsoil" claims contradict the doc's own verified R58 correction and the code

**doc_line**: `module_59.md:182` (also `:352`, `:848`)

**Claims**:
- doc:182 — "Total soil carbon = topsoil pool (dynamic) + subsoil reference (**static**)"
- doc:352 — "**Meaning**: **Static** subsoil carbon reference (not dynamically modeled)"
- doc:848 — "❌ **Static reference value**, not dynamically modeled"

**Reality**: `i59_subsoilc_density(t_all,j)` is time-indexed (`modules/59_som/cellpool_jan23/declarations.gms:23`) and is the difference of two time-varying LPJmL series (`preloop.gms:12`). Under the defaults `c59_som_scenario = "cc"` (`config/default.cfg:1951`) and `c52_carbon_scenario = "cc"` (`config/default.cfg:1590`), neither collapse-to-1995 override fires (`modules/59_som/cellpool_jan23/input.gms:84` and `modules/52_carbon/normal_dec17/input.gms:22`), and `q59_carbon_soil` reads it at the current timestep `sum(ct, i59_subsoilc_density(ct,j2))` (`equations.gms:64`). The doc says exactly this at doc:71 and explicitly flags that the earlier "fixed reference value" wording "misled a QA answerer into amplifying it to 'static / derived once'". The correction was applied at doc:71-72 but not to these three sites.

The defensible half of the claim — subsoil does not respond to land use or management — is preserved by doc:189 ("NOT modeled dynamically"); it is the word **static** (temporally frozen) that is wrong.

**verify_cmd**:
`grep -n 'i59_subsoilc_density' modules/59_som/cellpool_jan23/*.gms` → `declarations.gms:23 (t_all,j)`, `preloop.gms:12,31`, `equations.gms:64`.
`grep -n 'c52_carbon_scenario\|c59_som_scenario' config/default.cfg` → `1590: cc`, `1951: cc` (so neither `$if …=="nocc"` line executes).

**Proposed fix**:
- doc:182 → "Total soil carbon = topsoil pool (endogenous) + subsoil reference (exogenous, time-varying with climate under the default `cc` scenario — see the correction at the top of this section)"
- doc:352 → "**Meaning**: exogenous subsoil reference — time-varying (LPJmL, `t_all`-indexed) but with no land-use or management response"
- doc:848 → "❌ Exogenous reference (no land-use/management response); **not** frozen in time under default `c59_som_scenario = "cc"`"

---

### BUG-5 — Minor — `citation` — §8 Step 4 output-block range `postsolve.gms:13-65` is the pre-`931db85c4` range

**doc_line**: `module_59.md:544`

**Claim**: "**Step 4**: Write all output variables (`postsolve.gms:13-65`)"

**Reality**: `modules/59_som/cellpool_jan23/postsolve.gms` is now 68 lines: `R SECTION START` at `:15`, output definitions `:16-67`, `R SECTION END` at `:68`. Line **13** is now the `pcm_carbon_stock(...,"soilc",...)` soil carry-forward — the very line the doc documents separately at doc:191-195. Commit `931db85c4` inserted lines 12-13 and shifted the block by 3.

**verify_cmd**:
`git show 931db85c4^:modules/59_som/cellpool_jan23/postsolve.gms | wc -l` → `65` (old file: START at 12, definitions 13-64, END 65 — matching the doc's stale range).
`awk 'END{print NR}' modules/59_som/cellpool_jan23/postsolve.gms` → `68`; `grep -n 'R SECTION' …/postsolve.gms` → `15`, `68`.

**Proposed fix**: `postsolve.gms:13-65` → `postsolve.gms:16-67`.

---

### BUG-6 — Minor — `citation` — `fm_carbon_density` "declared … input.gms:31" points at an assignment, not the declaration

**doc_line**: `module_59.md:1080`

**Claim**: "| **M52** (carbon) | `fm_carbon_density` | declared `52_carbon/normal_dec17/input.gms:31` |"

**Reality**: the `table` declaration is at `modules/52_carbon/normal_dec17/input.gms:16`:
```gams
table fm_carbon_density(t_all,j,land,c_pools) LPJmL carbon density for land and carbon pools (tC per ha)
```
Line **31** is a conditional *re-assignment* (`fm_carbon_density(t_all,j,land_forest,c_pools)$(… = 0) = fm_carbon_density(t_all,j,"other",c_pools);`) — a POPULATE, not a DECLARE. The module attribution (M52) is correct.

**verify_cmd**: `sed -n '16p;31p' modules/52_carbon/normal_dec17/input.gms` → `16: table fm_carbon_density(t_all,j,land,c_pools) …` / `31: fm_carbon_density(t_all,j,land_forest,c_pools)$(…)= …`.

**Proposed fix**: `input.gms:31` → `input.gms:16`.

---

### BUG-7 — Minor — `citation` — `config/default.cfg:1975-1976` for the two SCM switches is 3 lines stale

**doc_line**: `module_59.md:64`

**Claim**: "**both** switches default to 0 (`config/default.cfg:1975-1976`; `input.gms:11-12`)"

**Reality**: the assignments are at `config/default.cfg:1978-1979`. Lines 1975-1976 are comments (`# * Minimum area share of SCM on total cropland in target year` and `# Note: s59_scm_target applies to countries selected in policy_countries29`). The claimed **values are correct** — only the citation drifted.

**verify_cmd**: `grep -n 's59_scm_target' config/default.cfg` → `1976 (comment)`, `1978: cfg$gms$s59_scm_target <- 0   # def = 0`, `1979: cfg$gms$s59_scm_target_noselect <- 0   # def = 0`.

**Proposed fix**: `config/default.cfg:1975-1976` → `config/default.cfg:1978-1979`.

---

### BUG-8 — Minor — `citation` — `config/default.cfg:1587` for `c52_carbon_scenario` is 3 lines stale

**doc_line**: `module_59.md:71`

**Claim**: "and `c52_carbon_scenario = "cc"` (`:1587`)"

**Reality**: `cfg$gms$c52_carbon_scenario <- "cc"` is at `config/default.cfg:1590`; line 1587 is the comment `# *   options:   cc        (climate change)`. Value correct, citation drifted (same +3 shift as BUG-7). The adjacent `c59_som_scenario` citation `:1951` in the same sentence is **exact**.

**verify_cmd**: `grep -n 'c52_carbon_scenario' config/default.cfg` → `1590:cfg$gms$c52_carbon_scenario  <- "cc"   # def = "cc"`.

**Proposed fix**: `:1587` → `:1590`.

---

### BUG-9 — Minor — `formula` — `i51_ef_n_soil` signature drops the leading time index

**doc_line**: `module_59.md:558`

**Claim**: "Emission factor: `i51_ef_n_soil(i,n_pollutants_direct,"som")`"

**Reality**: the parameter is 4-dimensional with a leading `t`:
`i51_ef_n_soil(t,i,n_pollutants_direct,emis_source_n_cropsoils51)` (`modules/51_nitrogen/rescaled_jan21/declarations.gms:20`), and it is always used inside a `sum(ct, …)`:
`sum(ct, i51_ef_n_soil(ct,i2,n_pollutants_direct,"som"))` (`modules/51_nitrogen/rescaled_jan21/equations.gms:58`). It is also time-updated in presolve (`presolve.gms:11-15`), so the omitted index is load-bearing, not cosmetic.

**verify_cmd**: `rg -n 'i51_ef_n_soil' modules/51_nitrogen/rescaled_jan21/` → declaration at `declarations.gms:20` with 4 indices; 5 equation uses, all `sum(ct, i51_ef_n_soil(ct,i2,…))`.

**Proposed fix**: `i51_ef_n_soil(i,n_pollutants_direct,"som")` → `sum(ct, i51_ef_n_soil(ct,i2,n_pollutants_direct,"som"))` (`modules/51_nitrogen/rescaled_jan21/equations.gms:58`).

---

### BUG-10 — Minor — `other` — §11.4 config recipe would not work as written

**doc_line**: `module_59.md:716`

**Claim**:
```r
# In sets declaration or config script:
policy_countries59 <- c("AUT", "BEL", …)  # EU27 codes
s59_scm_target <- 0.5
s59_scm_target_noselect <- 0.1
```

**Reality**: `policy_countries59` is a first-class config switch — `cfg$gms$policy_countries59 <- all_iso_countries` (`config/default.cfg:1969`) — so no `sets.gms` edit is needed, and the bare `<-` assignments in this block will not reach GAMS. Every other recipe in §11 (11.1, 11.2, 11.3, 11.5) correctly uses the `cfg$gms$` prefix; only 11.4 drops it.

**verify_cmd**: `rg -n 'policy_countries59' config/default.cfg` → `1969:cfg$gms$policy_countries59  <- all_iso_countries`; `rg -n 'policy_countries59' modules/59_som/cellpool_jan23/input.gms` → `91` (the set is declared in the realization's `input.gms`, populated from the config switch).

**Proposed fix**:
```r
cfg$gms$policy_countries59 <- c("AUT", "BEL", …)  # EU27 codes; default = all_iso_countries
cfg$gms$s59_scm_target <- 0.5           # 50% in selected countries
cfg$gms$s59_scm_target_noselect <- 0.1  # 10% elsewhere
```
and drop the "# In sets declaration or config script" comment.

---

### BUG-11 — Informational — `citation` — all four "Critical Files" line counts are overstated by exactly 1

**doc_line**: `module_59.md:1004`

**Claim**: `equations.gms` (103 lines), `preloop.gms` (117 lines), `presolve.gms` (34 lines), `input.gms` (118 lines)

**Reality**: 102 / 116 / 33 / 117 respectively (all files end with a newline; `wc -l` and `awk END{print NR}` agree).

**verify_cmd**: `for f in equations preloop presolve input; do wc -l < modules/59_som/cellpool_jan23/$f.gms; done` → `102, 116, 33, 117`; cross-checked with `awk 'END{print NR}'` (identical) and `tail -c1 | xxd -p` → `0a` for each.

**Proposed fix**: 103→102, 117→116, 34→33, 118→117.

---

### BUG-12 — Informational — `other` — the doc's (correct) 5-year convergence figure silently contradicts the source comment

**doc_line**: `module_59.md:14` (also `:165`)

**Claim**: "15% annual convergence toward equilibrium (**56% in 5 yrs**, 80% in 10 yrs, 96% in 20 yrs)" / "**5 years**: ~56% (1 - 0.85^5 ≈ 0.5563)"

**Reality — the doc is right, the code comment is wrong.** `i59_lossrate(t) = 1-0.85**m_yeardiff(t)` (`modules/59_som/cellpool_jan23/preloop.gms:45`) gives 0.5563 at 5 years. But the adjacent source comment states a different number: `preloop.gms:42` — "*resulting in **44%** in 5 years, 80% in 10 years and 96% in 20 years*" (44% is `0.85^5`, the **remaining** fraction, and is inconsistent with its own 80%/96%). A reader cross-checking the doc against the source will hit the mismatch and may conclude the doc is wrong.

**verify_cmd**: `sed -n '41,45p' modules/59_som/cellpool_jan23/preloop.gms` → comment says 44%; `python3 -c "print(1-0.85**5, 1-0.85**10, 1-0.85**20)"` → `0.5563, 0.8031, 0.9612`.

**Proposed fix**: append to doc:167 — "Note: the source comment at `modules/59_som/cellpool_jan23/preloop.gms:42` states '44% in 5 years'; that is `0.85^5` (the fraction *remaining*), inconsistent with the same comment's 80%/96%. The formula's 5-year lossrate is 0.5563."

---

## Deferred (not scored; unresolved or judgment calls)

1. **`pcm_carbon_stock` read at `cellpool_jan23/preloop.gms:32,35` makes M56 technically "upstream" under the doc's own counting rule** (doc:19-25: "reads a variable it declares"). But the value M59 reads there is one M59 itself wrote two lines earlier (`preloop.gms:30-31,33-34`), so it is a self-sourced read, not a data dependency on M56. The headline union of **9** modules is unaffected either way; only the "5 in / 5 out" split would become "6 in / 5 out". Not flagged — the strict reading is pedantic and the data-flow reading supports the doc.
2. **Dependency-Chains table variable lists are incomplete** (doc:1076-1080): M10's row omits `vm_landexpansion` (`equations.gms:91`), M29's omits `pm_avl_cropland_iso`, M30's omits `fm_croparea`. The **module set is correct** and the count of 9 stands, so I did not raise it separately from BUG-1; fixing BUG-1 should sweep these in.
3. **"Circular Dependencies: None (SOM dynamics are slow, no optimization feedbacks)"** (doc:1092). Within a single LP solve there *is* a simultaneous loop (`vm_area`/`vm_land` → `q59_som_target_*` → `vm_carbon_stock`/`vm_nr_som_fertilizer` → M56 emission costs / M50 fertilizer costs → land allocation). Whether that counts as a "circular dependency" in this corpus's sense depends on `cross_module/circular_dependency_resolution.md`'s definition, which I did not adjudicate. Not flagged.
4. **`oq59_carbon_soil(t,j,land,stockType,"level")` recommended in §12.2 as the "Total soil C" monitor** (doc:803). It is an *equation* level, not a variable level; the variable-level output is `ov_carbon_stock(t,j,land,c_pools,stockType,"level")` (M56 postsolve). The name exists and is spelled correctly, so I did not flag it, but the recommendation may be the wrong handle.
5. **Whether `f59_topsoilc_density` / `fm_carbon_density` numerically vary across years** cannot be confirmed from source alone — the payloads are `input/*.cs2b` / `*.cs3` files I did not parse. BUG-4 rests on the structural argument (`t_all` indexing + the existence of the `nocc` collapse-to-1995 overrides, which would be no-ops on constant data), which is the same argument the doc's own R58 correction makes.
6. **`preloop.gms:52-53` cited as "Default: full_tillage = 1.0"** (doc:371, and the parallel doc:377): the cited lines set the *share* `i59_tillage_share(i,"full_tillage")=1`, not the IPCC *factor*. Ambiguous phrasing rather than a demonstrable error; not flagged.
