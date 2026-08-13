# R61 depth audit — `modules/module_35.md` — lens: `config_realization`

**Ground truth**: MAgPIE `develop` read-only worktree, HEAD `2c02843ec` ("Merge pull request #919 from alexkoberle/dyn_reg_tau").
**Doc sync footer**: `Last Verified: 2026-07-14 (sync 0d7ebeb90)`. 23 commits since; **0 of them touch `modules/35_natveg/`** (`git log --oneline 0d7ebeb90..HEAD -- modules/35_natveg/` → empty). The doc is *not* stale w.r.t. its own module.
**Claims verified**: ~112 load-bearing, code-checkable claims.
**Bugs**: 3 Major, 3 Minor, 2 Informational. 0 Critical.

---

## Verdict

`module_35.md` is unusually well-verified on its **primary lens surface**. Every module-35 realization name, switch default, file size, equation count and in-module file:line citation I checked is **exact against current develop**. The residual defects are concentrated in the *cross-module wiring* blocks (§10.1, "Dependency Chains") and in three imprecise config descriptions.

### Lens-surface results (all PASS)

| Claim | Code evidence | Result |
|---|---|---|
| Only realization = `pot_forest_may24` | `ls modules/35_natveg/` → `input/`, `module.gms`, `pot_forest_may24/` | ✅ |
| Default realization | `config/default.cfg:1156` `cfg$gms$natveg <- "pot_forest_may24"` | ✅ (doc leads with it) |
| `s35_forest_damage` def = 2 | `input.gms:27` `/ 2 /`; `default.cfg:1184` `<- 2` | ✅ |
| `s35_forest_damage_end` = 2050 | `input.gms:28`; `default.cfg:1186` | ✅ |
| `s35_hvarea` def = 2 (endogenous) | `input.gms:18` `/ 2 /`; `default.cfg:1192` | ✅ |
| `s35_natveg_harvest_shr` def = 1 | `input.gms:25` `/1/` (not in `default.cfg` → input.gms operative) | ✅ |
| `s35_secdf_distribution` def = 2 | `input.gms:26` `/ 2 /`; `default.cfg:1177` | ✅ |
| `s35_npi_ndc_reversal` def = Inf | `input.gms:29`; `default.cfg:1171` | ✅ |
| `c35_ad_policy` def = "npi", options none/npi/ndc | `input.gms:8`; `default.cfg:1162`; `sets.gms:17-18` `pol35 / none, npi, ndc /` | ✅ |
| `c35_pot_forest_scenario` def = "cc"; nocc→y1995; nocc_hist→`sm_fix_cc` | `input.gms:12, 64, 65`; `default.cfg:1206` | ✅ |
| `c35_shock_scenario` def = "none" | `input.gms:10`; `default.cfg:1200` | ✅ |
| Harvest costs 3690 / 3075 / 2460 USD17MER/ha | `input.gms:22-24` | ✅ |
| Mode 3 (`combined_loss`) exists in code | `presolve.gms:24-27`; `sets.gms:14-15` | ✅ (doc documents a mode that `input.gms:27` and `default.cfg` both omit — doc is *ahead* of upstream comments) |
| 32 equations | `declarations.gms:42-73` = 32 names; `equations.gms` 233 lines | ✅ |
| File sizes (9 files, 1165 lines total) | `wc -l modules/35_natveg/pot_forest_may24/*.gms` = 143/233/66/210/107/294/47/35/30 = 1165 | ✅ all 9 exact |
| 62 age classes `ac0…ac300, acx` at `core/sets.gms:269-275` | exact line range confirmed | ✅ |
| `ac_est`/`ac_sub` populated by M28 | `modules/28_ageclass/oct24/presolve.gms:9-13` | ✅ |
| M52 `s52_growingstock_calib = 1` by default | `modules/52_carbon/normal_dec17/input.gms:46` `/ 1 /` (absent from default.cfg) | ✅ |
| FRA calibration block = `52_carbon/normal_dec17/preloop.gms:23-73` | `:23` = `if(s52_growingstock_calib = 1,`; `:71-73` = the `pm_carbon_density_secdforest_ac` overwrite | ✅ exact |
| Chapman-Richards `A×(1-exp(-k·age))^m` | `52_carbon/normal_dec17/preloop.gms:57, 72-73` | ✅ |
| `s14_minimum_growing_stock` clamp | `14_yields/managementcalib_aug19/presolve.gms:81`; def 5 (`input.gms:19`, `default.cfg:406`) | ✅ |
| `im_growing_stock_ysf` — M35 sole consumer | repo-wide `rg im_growing_stock_ysf`: only M14 (populate) + `35_natveg/…/equations.gms:166` | ✅ |
| `vm_land_other` → M59 only in non-default `static_jan19` | `59_som/static_jan19/equations.gms:23-24`; `59_som/cellpool_jan23/not_used.txt:2` lists it as `not needed` | ✅ (excellent catch by the doc) |

### Cross-module citations spot-checked — all exact

`14_yields/managementcalib_aug19/presolve.gms:44, 51-58, 64-71, 66` · `29_cropland/detail_apr24/preloop.gms:46` · `29_cropland/detail_apr24/equations.gms:60` · `29_cropland/simple_apr24/equations.gms:49` · `32_forestry/dynamic_may24/presolve.gms:59, 68` · `32_forestry/dynamic_may24/equations.gms:80` · `52_carbon/normal_dec17/declarations.gms:10` · `52_carbon/normal_dec17/start.gms:43` · `52_carbon/normal_dec17/input.gms:47` · `59_som/cellpool_jan23/equations.gms:51, 73` · `10_land/landmatrix_dec18/declarations.gms:20`, `equations.gms:30-33`, `presolve.gms:20-21` · `core/macros.gms:99-101, 104-106`.

All ~33 in-module `equations.gms:NN` and ~25 `presolve.gms:NN` citations verified exact. **Zero citation drift found.**

### Attribution claims that survived hostile re-derivation

- **Doc:25** "Modules 22, 28, 52, 56 do NOT directly consume any M35 interface variable" — confirmed. `depth_rolemap.json` for all six `declared_in: 35_natveg` objects gives `read_by ⊆ {10, 11, 32, 35, 59, 73}`.
- **Doc:26 / :974** listing **Module 32** as a source — I attempted to falsify this (M35 references *zero* M32-declared variables; two grep methods + positive control confirmed every `forestry` token in M35 is a member label on an M10 variable or `kforestry`/`m_*_forestry`). **But the dependency is real**: M32 writes `pcm_land(j,"forestry")` (`32_forestry/dynamic_may24/presolve.gms:101`) which M35 reads at `presolve.gms:258-259`, and M32 rewrites `pm_land_conservation(t,j,"secdforest","restore")` (`:214-216`) which M35 reads at `presolve.gms:186`. M32's presolve precedes M35's → genuine serial hand-off. **Not a bug.** (Recorded so a future auditor doesn't re-open it.)

---

## Bugs

### B1 — Major — `data_flow_direction` — doc line 991

**Claim**: `**Structure**: Module 35 → Module 52 (carbon stocks) → Module 56 (carbon pricing / avoided deforestation policy) → **back to Module 35**`

**Reality**: Module 56 does **not** receive carbon stocks from Module 52. `vm_carbon_stock` is **declared in Module 56** (`modules/56_ghg_policy/price_aug22/declarations.gms:34`) and `pcm_carbon_stock` likewise (`:19`, populated in M56's own `preloop.gms:10` / `postsolve.gms:8`). M52 and M56 each read those two objects **directly and in parallel**:

- `modules/52_carbon/normal_dec17/equations.gms:19` — `q52_emis_co2_actual`
- `modules/56_ghg_policy/price_aug22/equations.gms:22` — `q56_emis_pricing_co2`

M35 populates the `primforest`/`secdforest`/`other` × `ag_pools` slices; **both** M52 and M56 read them. Nothing on this path flows M52 → M56.

This is the exact R51 / verifiers MANDATE-21 anchor ("M52 routes to M56" was wrong). A user tracing the avoided-deforestation carbon-price feedback would search M52 for the hand-off to M56 and find none.

**Fix**: replace the Cycle-3 structure line with:
`Module 35 populates vm_carbon_stock (declared in M56, price_aug22/declarations.gms:34) → M52 (q52_emis_co2_actual, normal_dec17/equations.gms:19) and M56 (q56_emis_pricing_co2, price_aug22/equations.gms:22) read it **in parallel, both directly** → M56's carbon price feeds back to M35 via the land-conversion/deforestation cost channel. M52 does NOT route carbon stocks to M56.`

---

### B2 — Major — `attribution_read` — doc line 972 (vs. doc line 25)

**Claim (972)**: `**Provides To**: Module 10 (Land), Module 11 (Costs), **Module 22 (Conservation - eligible restoration area)**, Module 32 (Forestry…), **Module 52 (Carbon…)**, **Module 56 (GHG policy…)**, Module 73 (Timber…)`

**Reality**: this flatly contradicts doc line 25 ("Modules 22, 28, 52, 56 do NOT directly consume any M35 interface variable — earlier doc claim removed"). The two blocks apply different, unstated criteria; a reader doing impact analysis gets opposite answers from the same page.

Under code:

- **M22 is unsupported under *either* criterion.** M35 writes `pm_land_conservation(t,j,"secdforest"/"other","restore")` at `35_natveg/pot_forest_may24/presolve.gms:197-198`, but M22's *only* references to `pm_land_conservation` are in `22_land_conservation/area_based_apr22/presolve_ini.gms:54-121` (self-writes + self-reads) and `declarations.gms:15`. M22 never reads M35's modifications. Nothing M35 writes reaches M22.
- **M52 and M56 are supported only under the data-flow criterion** (they read the `vm_carbon_stock` slices M35 populates — see B1), not under line 25's "M35 interface variable" criterion.
- **Line 972 also omits Module 44** — M35 populates `vm_bv(j,"primforest"/"secdforest"/"other",potnatveg)` (`equations.gms:59-71`), and M44 is its sole reader (`depth_rolemap`: `vm_bv` `read_by: ['44']`) — **and Module 59** (`static_jan19`, via `vm_land_other`), which line 25 does include.

**Fix**: rewrite line 972 with the criterion made explicit:
`**Provides To** — modules reading an interface object M35 *declares*: 10 (vm_landdiff_natveg), 11 (vm_cost_hvarea_natveg), 32 (pm_max_forest_est, vm_natforest_reduction), 59 (vm_land_other — non-default static_jan19 only), 73 (vm_prod_natveg). Modules receiving M35 output through variables **declared elsewhere** that M35 populates: 44 (vm_bv, declared M44), 52 + 56 (vm_carbon_stock, declared M56), 10 (vm_land / vm_landexpansion / vm_lu_transitions, declared M10). **Module 22 receives nothing from M35** — it writes pm_land_conservation in presolve_ini and never re-reads M35's later modification.`

---

### B3 — Major — `attribution_declare` — doc line 26

**Claim**: `**Receives from**: Modules 10 (land), 22 (conservation), 28 (age_class), 32 (forestry), 44 (biodiversity)`

**Reality**: omits **Module 52** and **Module 14** — the two modules supplying *every* carbon density and *every* growing stock that M35's carbon and timber equations run on. The doc's own §10.2 (lines 927-935) lists both, so the page contradicts itself in its most-skimmed block.

Confirmed sources (role map + both-endpoints grep):

- **M52** → `pm_carbon_density_secdforest_ac` (`presolve.gms:248, 250`), `pm_carbon_density_secdforest_ac_uncalib` (`presolve.gms:117, 242, 251`), `pm_carbon_density_other_ac` (`presolve.gms:240`), `fm_carbon_density` (`equations.gms:44`)
- **M14** → `im_growing_stock` (`equations.gms:147, 156, 165`), `im_growing_stock_ysf` (`equations.gms:166`)

Symmetrically, §10.2 omits Modules **28** and **32** which line 26 has. Union of the two lists = {10, 14, 22, 28, 32, 44, 52} = 7, matching line 974's "5 named + plus 2 others".

**Fix**: make line 26 the complete set — `**Receives from**: Modules 10 (land), 14 (yields — growing stock), 22 (conservation), 28 (age_class), 32 (forestry — via pcm_land(j,"forestry") and its rewrite of pm_land_conservation), 44 (biodiversity), 52 (carbon densities)` — and add 28 + 32 to §10.2 so both blocks carry the same 7.

---

### B4 — Minor — `default_value` — doc lines 873 and 1120

**Claim (873)**: `- 1 = equal distribution across all classes`
**Claim (1120)**: `- Alternatives: 0 = all area in \`acx\`; 1 = equal across all age classes`

**Reality**: option 1 excludes `ac0` — it spreads over 61 of the 62 age classes, not all 62:

```gams
elseif s35_secdf_distribution = 1,
* ac0 is excluded here. Therefore no initial shifting is needed.
  i35_secdforest(j,ac)$(not sameas(ac,"ac0")) = pcm_land(j,"secdforest")/(card(ac)-1);
```
(`modules/35_natveg/pot_forest_may24/preloop.gms:15-17`; the same `$(not sameas(ac,"ac0"))` guard is on option 2 at `:34`.)

The exclusion is load-bearing for age-class mass-balance reasoning (Test 1, doc line 1132) — it is why no initial shift is needed.

**Fix**: `1 = equal distribution across all age classes **except `ac0`** (area / (card(ac)-1) = 61 classes; `ac0` is excluded so no initial shift is needed — `preloop.gms:16-17`)`.

---

### B5 — Minor — `default_value` — doc lines 717-720 (§7.2 Mode 1)

**Claim**: `**Mode 1**: Exogenous harvest (fixed rates) — \`s35_hvarea_secdforest\`: Annual harvest rate (%) / \`s35_hvarea_primforest\`: … / \`s35_hvarea_other\`: …`

**Reality**: all three rate scalars **default to 0**, and none of them appears in `config/default.cfg` (so `input.gms` is operative):

```gams
s35_hvarea_secdforest annual secdforest harvest rate for s35_hvarea equals 1 (percent per year) / 0 /
s35_hvarea_primforest annual primforest harvest rate for s35_hvarea equals 1 (percent per year) / 0 /
s35_hvarea_other      annual other land harvest rate for s35_hvarea equals 1 (percent per year) / 0 /
```
(`modules/35_natveg/pot_forest_may24/input.gms:19-21`)

Setting `cfg$gms$s35_hvarea <- 1` alone therefore produces **zero** harvest from natural vegetation — which is why `config/default.cfg:1190` describes mode 1 as *"No timber production from natveg but with age-class shifting"*, not "exogenous harvest". The doc's mechanism description is right about the code (`presolve.gms:279-281`) but omits the default that determines the outcome.

**Fix**: append to each bullet — `(default **0**, `input.gms:19-21`; not overridable from default.cfg — with the defaults, mode 1 yields **no** harvest, which is why default.cfg:1190 calls it "No timber production from natveg but with age-class shifting")`.

---

### B6 — Minor — `mechanism` — doc lines 229-232

**Claim**: `` `002lin2030`: 0.2% annual loss linear **to 2030** `` (and the 004/008/016 analogues)

**Reality**: the maintainers' own description has the ramp running *from* 2030, over 20 years:

```
# * ("002lin2030") Disturbance applied to 0p2 percent per year linear phase-in over 20yrs from 0 in 2030
```
(`config/default.cfg:1196-1199`)

The percentages match; the ramp **window and direction are inverted** (0.2%/yr reached by 2050 starting from 0 in 2030, vs. the doc's "linear to 2030"). A user picking a shock scenario would mis-date the disturbance onset by ~20 years.

**Caveat on evidence**: the underlying table `modules/35_natveg/input/f35_forest_shock.csv` is **not present in the repo** (`ls modules/35_natveg/input/` → `files` only; run-time product). The discrepancy is confirmed against `config/default.cfg` only, not against the data.

**Fix**: mirror the cfg wording — `` `002lin2030`: linear phase-in over 20 yrs from 0 in 2030, reaching 0.2 %/yr `` (same pattern for 0.4 / 0.8 / 1.6), and cite `config/default.cfg:1195-1199` rather than paraphrasing.

---

### B7 — Informational — `other` — §9.4 (doc lines 876-884)

`c35_aolc_policy` ("Avoided Other Land Conversion policy", default `"npi"`, `config/default.cfg:1168`, `input.gms:9`) is absent from §9.4 Configuration Options. The doc is **not wrong** — §8.2's quote of `preloop.gms:70-71` correctly shows `%c35_ad_policy%` driving *both* `p35_min_forest` **and** `p35_min_other`. But the code-verified fact worth stating is that **`c35_aolc_policy` is inert inside GAMS**: repo-wide `rg -n 'c35_aolc_policy'` returns exactly three hits — `config/default.cfg:1168`, `modules/35_natveg/pot_forest_may24/input.gms:9` (`$setglobal`, never dereferenced — `%c35_aolc_policy%` appears nowhere), and `scripts/start_functions.R:387` (only gates the `recalc_npi_ndc` decision). `scripts/npi_ndc/start_npi_ndc.R:163-186` writes *all* policy columns into `npi_ndc_ad_aolc_pol.cs3`; GAMS selects the column with `%c35_ad_policy%`. Positive control (`c35_ad_policy`) returns 5 hits including the two `preloop.gms` dereferences.

**Fix**: add to §9.4 — `**c35_aolc_policy** (global setting, default "npi", config/default.cfg:1168): declared in input.gms:9 but **never dereferenced in GAMS**. Other-land minimum stock is selected by \`%c35_ad_policy%\` (preloop.gms:71), so changing c35_aolc_policy alone has **no effect on the optimisation** — it only influences whether scripts/start_functions.R:387 triggers an NPI/NDC recalculation.`

---

### B8 — Informational — `other` — doc line 62 (vs. doc line 18)

Line 18: `**5 disturbance modes** (\`s35_forest_damage\` = 0-4)`. Line 62: `Implements 4 disturbance modes (shifting agriculture, wildfire, generic shocks)` — which then names three mechanisms. Neither is flatly false (5 switch settings; 4 damage-applying settings; 3 mechanisms) but the page carries two different counts of the same thing.

**Fix**: line 62 → `Implements 5 disturbance settings (\`s35_forest_damage\` 0-4): none, shifting agriculture, faded-out shifting agriculture (default), shifting agriculture + wildfire, generic shock scenarios`.

---

## Deferred (not verifiable / not a bug — do not edit)

1. **Centrality figures** — doc lines 962-969 ("Rank 3 of 46 by `Reaches`; Owns 5 / Reaches 18 / depends on 10"). I could not locate the artifact defining `Reaches` / `depends on`, so I cannot re-derive them. From `depth_rolemap.json`, M35 reads objects declared in 6 modules (10, 14, 22, 28, 44, 52) plus M32's shared-parameter writes = 7 — which does not obviously match "depends on 10". Flagging as *unverified*, not wrong.
2. **`config/default.cfg:1189` claims `s35_hvarea = 0` means "no age-class shifting".** M35's age-class shift (`presolve.gms:84-102`) is unconditional, and `m_timestep_length_forestry` / `m_yeardiff_forestry` (`core/macros.gms:57, 45`) do not reference `s35_hvarea`. This looks like a stale *MAgPIE* cfg comment, not a doc defect — the doc never repeats it. Worth an upstream note, not a doc edit.
3. **`input.gms:19-21` label the rates "(percent per year)"** while `presolve.gms:279-281` uses them as a bare multiplier (a fraction). The doc inherits "(%)" from the code label. Code-side labelling issue; out of scope.
4. **Doc lines 287-291 (§5 Step 4)** reorder the two code statements (`presolve.gms:77-78`) and add the gloss `* Remainder becomes othernat (non-forest)` above a line that *subtracts* from `othernat`. Content is right; the gloss is loose. Below the flag threshold.
5. **Doc line 994** — "MOST COMPLEX FEEDBACK LOOP … 5-module Forest-Carbon-Price cycle" — qualitative, no artifact to check against.
6. **Doc lines 903-904 (§10.1 "To Module 52")** lists only M52 as recipient of `vm_carbon_stock`. Module 56 also reads it directly (`price_aug22/equations.gms:22`). Not filed separately — it is the same defect as **B1** and B1's fix should carry through to §10.1. (Module 59 is *not* a consumer here: `59_som/cellpool_jan23/equations.gms:62` puts `vm_carbon_stock(...,"soilc",...)` on the **LHS** of `q59_carbon_soil` — M59 co-*populates* a different pool slice. Recorded to prevent a future auditor filing it as a missing consumer.)

---

## Path hygiene

All file references in this report are repo-relative. No absolute machine paths written.
