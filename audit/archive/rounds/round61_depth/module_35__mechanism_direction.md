# R61 depth audit — `modules/module_35.md` — lens: `mechanism_direction`

**Target doc**: `modules/module_35.md` (1228 lines)
**Ground truth**: MAgPIE `develop` read-only worktree; defaults from `config/default.cfg`
**Default realization**: `natveg <- "pot_forest_may24"` (`config/default.cfg:1156`) — the realization the doc covers. ✅
**Claims verified**: 127
**Bugs**: 4 Major, 6 Minor, 1 Informational

---

## Summary of what checked out

The doc is in good shape on its core surface. Everything below was re-derived from source this session and is **correct**:

- All **32 equation citations** (`equations.gms` file:line + quoted bodies) match current `develop` exactly. Equation count = 32 (verified by enumerating `equations.gms` and the `declarations.gms:42-73` equation block).
- All **9 file line counts** in §Quick Reference and §14 match (`presolve.gms` 294, `equations.gms` 233, `postsolve.gms` 210, `declarations.gms` 143, `preloop.gms` 107, `input.gms` 66, `realization.gms` 47, `scaling.gms` 35, `sets.gms` 30; total 1165).
- All **`input.gms` scalar defaults**: `s35_hvarea=2`, `s35_natveg_harvest_shr=1`, `s35_secdf_distribution=2`, `s35_forest_damage=2`, `s35_forest_damage_end=2050`, `s35_npi_ndc_reversal=Inf`, harvest costs 2460 / 3075 / 3690 USD17MER/ha, `c35_ad_policy=npi`, `c35_shock_scenario=none`, `c35_pot_forest_scenario=cc`.
- The whole **§5.1 natural-origin tracking** section (new-ish content): every lifecycle step, line citation, and the blend formula at `presolve.gms:248-252` are exact.
- The **`im_growing_stock` / `im_growing_stock_ysf`** attribution (§6.6, §10.2), including the "M35 is its sole consumer" claim and the `modules/14_yields/managementcalib_aug19/presolve.gms:51-58` / `:64-71` citations — all exact.
- The **`pm_carbon_density_secdforest_ac` / `_uncalib` consumer lists** at doc:126-127 — complete and correct (M14 `:44`/`:66`, M29 `detail_apr24/preloop.gms:46`, M32 `dynamic_may24/presolve.gms:59`/`:68`, M35 `:117`/`:242`/`:251`; declared M52 `declarations.gms:10`, snapshotted `start.gms:43`).
- The **`vm_natforest_reduction` → M32 `q32_ndc_aff_limit`** claim (doc:665) — exact, `modules/32_forestry/dynamic_may24/equations.gms:80`.
- The **M59 realization split** (doc:25) — `vm_land_other` read only by `modules/59_som/static_jan19/equations.gms:23-24`; the default `cellpool_jan23` lists it in `not_used.txt:2`. Correctly leads with the default.
- The **62-age-class** count (`core/sets.gms:269-275`), `ac_est2` alias (`core/sets.gms:360`), M28 populating `ac_est`/`ac_sub` (`modules/28_ageclass/oct24/presolve.gms:9-13`).
- The **macro dispatch** note at doc:454 (`core/macros.gms:99-101` / `:104-106`, mutually-exclusive `stockType` dispatch, not additive) — exact and a genuinely useful correction.
- The **stale-MAgPIE-comment flag** at doc:1121 (`realization.gms:30-34` still says the satellite age distribution "is not available for release yet" while `s35_secdf_distribution = 2` is the default) — correct, and exactly the right editorial move.
- `youngsecdf ∉ land_timber` (doc:552) — confirmed, `core/sets.gms:256-257`.
- `vm_lu_transitions` consumer list at doc:411 — M29 `detail_apr24/equations.gms:60` + `simple_apr24/equations.gms:49`, M59 `cellpool_jan23/equations.gms:51`+`:73`. Exact.
- `v35_*` confirmed module-local (no external reader; verified with exclusion grep + positive control).

---

## Bugs

### B1 — Major — `data_flow_direction` — doc:991 — Cycle 3 is described as a serial chain; the code is parallel

**Doc claims** (module_35.md:991):
> **Structure**: Module 35 → Module 52 (carbon stocks) → Module 56 (carbon pricing / avoided deforestation policy) → **back to Module 35** (deforestation constraints)

**Reality in code**: `vm_carbon_stock` is **DECLARED in Module 56** (`modules/56_ghg_policy/price_aug22/declarations.gms:34`), **POPULATED** by M35 (among 29/31/32/34/59), and **READ independently and in parallel** by:
- M52 `q52_emis_co2_actual` — `modules/52_carbon/normal_dec17/equations.gms:19`
- M56 `q56_emis_pricing_co2` — `modules/56_ghg_policy/price_aug22/equations.gms:22`

M56 does **not** receive carbon stocks from M52 — it reads the same shared interface variable directly (in fact it owns the declaration). And M35 reads **nothing** declared in Module 56, so there is no direct `56 → 35` arrow either; the closure is through the shared cost objective (simultaneous optimization), not a data hand-off. This is the R51 / MANDATE-21 failure mode reproduced verbatim.

**Verify**:
```
rg -n 'vm_carbon_stock' modules/56_ghg_policy/ modules/52_carbon/
```
→ M56 `declarations.gms:34` (declare), `equations.gms:22` (read), `postsolve.gms:8` (`.l` read); M52 `equations.gms:19` (read). No M52→M56 hand-off anywhere.

**Fix**: Replace the arrow chain with:
> **Structure**: Module 35 **populates** `vm_carbon_stock(j,land_natveg,·,·)` — a variable **declared in Module 56** (`modules/56_ghg_policy/price_aug22/declarations.gms:34`). Modules 52 (`q52_emis_co2_actual`, `modules/52_carbon/normal_dec17/equations.gms:19`) and 56 (`q56_emis_pricing_co2`, `modules/56_ghg_policy/price_aug22/equations.gms:22`) read it **independently, in parallel** — M56 does not receive it via M52. M56 closes the loop back to M35 only through the cost objective (emission costs → `vm_cost_glo`), not through any interface variable M35 reads.

---

### B2 — Major — `mechanism` — doc:679 — `vm_landdiff_natveg` is not in the default objective function

**Doc claims** (module_35.md:679):
> This value is passed to Module 10 (land) to minimize land-use pattern oscillations between timesteps — the objective function penalizes large `vm_landdiff_natveg` values to encourage stability.

**Reality in code**: `vm_landdiff_natveg` feeds `q10_landdiff` (`modules/10_land/landmatrix_dec18/equations.gms:50-54`) → `vm_landdiff`. But under the **default** optimization realization `nlp_apr17` (`config/default.cfg:2303`), the solve statement is `solve magpie USING nlp MINIMIZING vm_cost_glo;` (`modules/80_optimization/nlp_apr17/solve.gms:34`), and that realization's `not_used.txt` explicitly declares `vm_landdiff,input,questionnaire` — i.e. **it does not use `vm_landdiff` at all**. `vm_landdiff` is a minimization objective only in the **non-default** `lp_nlp_apr17` realization (`modules/80_optimization/lp_nlp_apr17/solve.gms:76-77`, `:196-197`), and `s80_secondsolve = 0` by default (`config/default.cfg:2324`).

The oscillation damping that *is* active by default is a different mechanism: `q10_cost` charges 1 USD/ha on gross land change via `vm_landexpansion`/`vm_landreduction` (`modules/10_land/landmatrix_dec18/equations.gms:42-44`) — it does not read `vm_landdiff_natveg`.

**Verify**:
```
rg -n 'cfg\$gms\$optimization' config/default.cfg          -> :2303  "nlp_apr17"
rg -n 'MINIMIZING' modules/80_optimization/nlp_apr17/solve.gms -> vm_cost_glo (4x)
cat modules/80_optimization/nlp_apr17/not_used.txt         -> vm_landdiff,input,questionnaire
rg -n 'vm_landdiff\b' modules/ core/                       -> only M10 + M80 lp_nlp_apr17
```

**Fix**: "This value is passed to Module 10, where `q10_landdiff` (`modules/10_land/landmatrix_dec18/equations.gms:50-54`) aggregates it into `vm_landdiff`. ⚠️ Under the **default** `optimization = nlp_apr17`, `vm_landdiff` is *not* in the objective — the solve minimizes `vm_cost_glo` only, and `nlp_apr17/not_used.txt` lists `vm_landdiff` as unused. `vm_landdiff` is minimized only in the non-default `lp_nlp_apr17` realization. Default-run damping of land-pattern oscillation comes instead from the 1 USD/ha gross-change charge in `q10_cost`."

---

### B3 — Major — `mechanism` — doc:107 — "woodfuel only" from other land is a stated intent, not an enforced constraint

**Doc claims** (module_35.md:107, under **Other Land**):
> - **Harvest**: Woodfuel only, no industrial timber

**Reality in code**: nothing enforces this. `q35_prod_other` (`modules/35_natveg/pot_forest_may24/equations.gms:162-168`) constrains only `sum(kforestry, vm_prod_natveg(j2,"other",kforestry))` — the **sum** over `kforestry` = {wood, woodfuel}; the split is free for the optimizer. Downstream, `q73_prod_wood` (`modules/73_timber/default/equations.gms:44-51`) sums `vm_prod_natveg(j2,land_natveg,"wood")` over **all** `land_natveg`, which includes `"other"` (`core/sets.gms:262-263`). An exhaustive repo-wide grep finds **no** `.fx`/`.up`/`.lo` bound on `vm_prod_natveg` anywhere.

MAgPIE's own comments assert the restriction (`modules/35_natveg/pot_forest_may24/realization.gms:26-27`: "other land is only allowed to be harvested for woodfuel"; `equations.gms:171-172`: "no wood production should be realized from other land") — but they are aspirational, exactly like the stale `@limitations` comment the doc already flags at doc:1121.

**Verify**:
```
rg -n 'vm_prod_natveg' <repo-root>       -> 14 hits total; the only attribute
                                            forms are M35 postsolve .m/.l/.up/.lo
                                            output lines. No .fx / bound anywhere.
rg -n 'vm_prod_natveg\.' modules/        -> only postsolve.gms:37,83,129,175
sed -n '245,263p' core/sets.gms          -> land_natveg / primforest, secdforest, other /
```

**Fix**: "- **Harvest**: `realization.gms:26-27` states other land may be harvested for woodfuel only — but ⚠️ **no constraint implements this**. `q35_prod_other` (`equations.gms:162-168`) bounds only the sum over `kforestry`, and `q73_prod_wood` (`modules/73_timber/default/equations.gms:44-51`) sums `vm_prod_natveg(·,land_natveg,"wood")` over all `land_natveg` incl. `"other"`. The optimizer can book industrial roundwood from other land."

---

### B4 — Major — `mechanism` — doc:952 — the water feedback described does not exist in the code

**Doc claims** (module_35.md:952):
> **Water Balance**: ⚠️ **INDIRECT** - Natural vegetation changes affect water availability (deforestation reduces evapotranspiration)

**Reality in code**: modules 42 (`water_demand`) and 43 (`water_availability`) contain **zero** references to `vm_land`, `vm_land_other`, `vm_lu_transitions` or `vm_carbon_stock`. There is no land-cover → evapotranspiration → water-availability path anywhere in the GAMS code; water availability is exogenous input. This is precisely the "MAgPIE accounts for X" pattern AGENT.md's PRIMARY DIRECTIVE forbids (real-world mechanism asserted as model behaviour).

**Verify** (with positive control, per the absence-claim rule):
```
rg -n 'vm_land' modules/42_water_demand/ modules/43_water_availability/   -> no matches (exit 1)
grep -rl 'vm_land' modules/42_water_demand/ modules/43_water_availability/ -> no matches (exit 1)   [2nd method agrees]
rg -c 'vm_' modules/42_water_demand/ modules/43_water_availability/       -> matches in 10+ files  [positive control: search works]
```

**Fix**: "**Water Balance**: ⚠️ **INDIRECT, via land competition only** — modules 42/43 never read any land variable (no reference to `vm_land`/`vm_lu_transitions` in either module); water availability is exogenous. Natural vegetation affects water only by competing for area with cropland, which drives irrigation demand. MAgPIE does **not** model an evapotranspiration or land-cover feedback on water supply."

---

### B5 — Minor — `data_flow_direction` — doc:967-968 — M35 is said to "write" two variables it only constrains

**Doc claims** (module_35.md:967-968):
> It writes slices of `vm_land`, `vm_carbon_stock`, `vm_bv`, `vm_landexpansion` and `vm_lu_transitions` — none of which it owns

**Reality in code**: M35 genuinely populates `vm_land` (`equations.gms:11,13` LHS of `=e=`, plus `.lo/.up/.l` in presolve), `vm_carbon_stock` (`equations.gms:43,50,54`) and `vm_bv` (`equations.gms:59,63,68`, plus `.l` in presolve/preloop). It **never** assigns `vm_landexpansion` or `vm_lu_transitions`: they appear only inside constraint bodies (`equations.gms:25,26,31` LHS of `=g=`; `:197` LHS of `=l=`; `:222` RHS of `=e=`) and as a `.l` **read** at `presolve.gms:58`. Constraining a variable is not defining it. The doc contradicts itself at doc:922, which correctly states "M35 **reads** it … M35 does not produce it" about `vm_landexpansion`.

**Verify**:
```
rg -n 'vm_lu_transitions\.|vm_landexpansion\.' modules/35_natveg/
  -> only presolve.gms:58  p35_forest_recovery_area(...) = vm_lu_transitions.l(...)   [READ]
rg -n 'vm_lu_transitions|vm_landexpansion' modules/35_natveg/pot_forest_may24/*.gms
  -> equations.gms:25,26,31 (=g= LHS), :197 (=l= LHS), :222 (=e= RHS); presolve.gms:58
rg -n 'vm_landexpansion' modules/10_land/landmatrix_dec18/equations.gms -> :31 q10_landexpansion (=e= LHS)
```

**Fix**: "It **populates** slices of `vm_land`, `vm_carbon_stock` and `vm_bv` — none of which it owns — and additionally **constrains** (but does not populate) `vm_landexpansion` and `vm_lu_transitions`, both declared and defined in Module 10. 18 modules read the variables it touches."

---

### B6 — Minor — `formula` — doc:518 — calibrated-vs-uncalibrated does *not* reduce to `k` alone

**Doc claims** (module_35.md:518):
> Both curves share an asymptote, so calibrated-vs-uncalibrated reduces to the growth-rate parameter `k`

**Reality in code**: the asymptote claim is right (both → `fm_carbon_density(·,"secdforest","vegc")`), but the two curves differ in **three** places, not one:

| | uncalibrated (`modules/52_carbon/normal_dec17/start.gms:28`, via `m_growth_vegc`, `core/macros.gms:18`) | calibrated (`modules/52_carbon/normal_dec17/preloop.gms:69-71`) |
|---|---|---|
| form | `S + (A−S)·(1−exp(−k·age))^m` | `A·(1−exp(−k_calib·age))^m_avg` — **no `S` offset** |
| `k` | `sum(clcl, pm_climate_class(j,clcl)·f52_growth_par(clcl,"k","natveg"))` (cell) | `i52_k_calib_secdf(i)` (region, bisection) |
| `m` | cell-level clcl-weighted | `i52_m_avg_natveg(i)` — **region average** |

At `ac0` the uncalibrated curve returns `S` while the calibrated one returns 0. The section's *conclusion* ("the pre-fix bias does not point the same way everywhere") survives — only the "reduces to `k`" premise is wrong.

**Verify**:
```
rg -n 'm_growth_vegc' core/macros.gms  -> :18  $macro m_growth_vegc(S,A,k,m,ac) S + (A-S)*(1-exp(-k*(ac*5)))**m;
sed -n '26,29p'  modules/52_carbon/normal_dec17/start.gms    -> uncalib source (cell-level k and m, with S)
sed -n '68,71p'  modules/52_carbon/normal_dec17/preloop.gms  -> A * (1-exp(-k_calib*(ord(ac)-1)*5))**m_avg
```

**Fix**: change to "Both curves share the same asymptote `A = fm_carbon_density(·,"secdforest","vegc")`, but they differ in more than `k`: the calibrated form (`preloop.gms:69-71`) drops the start-value offset `S` present in `m_growth_vegc` and swaps the cell-level shape parameter `m` for a region average (`i52_m_avg_natveg`). The dominant difference is `k`, and the FRA calibration moves `k` up in some regions and down in others."

---

### B7 — Minor — `formula` — doc:873 and doc:1120 — `s35_secdf_distribution = 1` excludes `ac0`

**Doc claims** (module_35.md:873 and :1120):
> - 1 = equal distribution across all classes
> - Alternatives: 0 = all area in `acx`; 1 = equal across all age classes

**Reality in code** (`modules/35_natveg/pot_forest_may24/preloop.gms:16-17`):
```gams
* ac0 is excluded here. Therefore no initial shifting is needed.
  i35_secdforest(j,ac)$(not sameas(ac,"ac0")) = pcm_land(j,"secdforest")/(card(ac)-1);
```
Area is spread equally over **61 of the 62** age classes; `ac0` gets nothing, by design (`card(ac)-1` divisor). "All classes" is wrong.

**Verify**: `sed -n '13,18p' modules/35_natveg/pot_forest_may24/preloop.gms`

**Fix**: "1 = equal distribution across all age classes **except `ac0`** (`preloop.gms:16-17`: divisor is `card(ac)-1`, so 61 of 62 classes)."

---

### B8 — Minor — `attribution_declare` — doc:903-904 vs doc:25 vs doc:972 — `vm_carbon_stock` ownership omitted, and the doc contradicts itself on M52/M56

**Doc claims**:
- module_35.md:903-904 — "**To Module 52 (Carbon)**: `vm_carbon_stock(j,land_natveg,ag_pools,stockType)` - Carbon stocks" (no mention of who declares it, no mention of M56/M59 readers)
- module_35.md:25 — "Modules 22, 28, 52, 56 do **NOT** directly consume any M35 interface variable"
- module_35.md:972 — "**Provides To**: … Module 52 (Carbon - natural vegetation carbon stocks), Module 56 (GHG policy - avoided deforestation potential)"

**Reality in code**: `vm_carbon_stock` is declared in `modules/56_ghg_policy/price_aug22/declarations.gms:34`; M35 **populates** three slices; readers are M52, M56, M59. Both doc statements are individually defensible under different definitions of "interface variable" (declared-by-M35 vs any variable M35 writes), but as written they read as a flat contradiction, and §10.1 never states the DECLARED/POPULATED/READ split the AGENT.md MANDATE requires.

**Verify**:
```
rg -n 'vm_carbon_stock' modules/56_ghg_policy/ modules/52_carbon/
  -> declared modules/56_ghg_policy/price_aug22/declarations.gms:34
  -> read     modules/52_carbon/normal_dec17/equations.gms:19,
              modules/56_ghg_policy/price_aug22/equations.gms:22
depth_rolemap.json: vm_carbon_stock declared_in=56_ghg_policy,
                    populated_by=[29,31,32,34,35,59], read_by=[52,56,59]
```

**Fix**: In §10.1 write: "**`vm_carbon_stock(j,land_natveg,ag_pools,stockType)`** — **DECLARED** in Module 56 (`modules/56_ghg_policy/price_aug22/declarations.gms:34`); M35 **POPULATES** the `primforest`/`secdforest`/`other` slices (`equations.gms:42-55`); **READ** by M52 (`normal_dec17/equations.gms:19`), M56 (`price_aug22/equations.gms:22`) and M59." Then reword doc:25 to "no module reads a variable *declared by* M35 other than 10/11/32/59/73" so it no longer appears to contradict doc:972.

---

### B9 — Minor — `set_membership` — doc:938 — `fm_bii_coeff` dimension named `bii_class`; the set is `bii_class44`

**Doc claims** (module_35.md:938):
> - `fm_bii_coeff(bii_class,potnatveg)` - Biodiversity intactness coefficients

**Reality in code**: `table fm_bii_coeff(bii_class44,potnatveg)` — `modules/44_biodiversity/bii_target/input.gms:17` (default realization, `config/default.cfg:1438`) and `modules/44_biodiversity/bv_btc_mar21/input.gms:15`. The set is `bii_class44` (`modules/44_biodiversity/bii_target/sets.gms:13`); no set named `bii_class` exists. The doc uses the correct `bii_class_secd` / `ac_to_bii_class_secd` elsewhere (doc:461, :486), so this is a local truncation.

**Verify**: `rg -n 'bii_class44|bii_class\b' modules/44_biodiversity/bii_target/sets.gms` → `:13 bii_class44`, `:16 bii_class_secd(bii_class44)`.

**Fix**: `fm_bii_coeff(bii_class44,potnatveg)`.

---

### B10 — Minor — `attribution_read` — doc:918-939 — §10.2 omits Module 28 as a provider

**Doc claims**: doc:26 lists "**Receives from**: Modules 10, 22, **28 (age_class)**, 32, 44", but §10.2 "Receives From (Inputs)" (module_35.md:918-939) lists only Modules 10, 22, 52, 14, 44 — **Module 28 is missing**.

**Reality in code**: M35 reads two things owned by Module 28:
- `im_forest_ageclass(j,ac)` — declared/populated in `28_ageclass`, read at `modules/35_natveg/pot_forest_may24/preloop.gms:20` (the default `s35_secdf_distribution = 2` initialisation path, which the doc itself documents at doc:1119).
- the dynamic subsets `ac_est(ac)` / `ac_sub(ac)`, populated at `modules/28_ageclass/oct24/presolve.gms:9-13` — every age-class equation in M35 depends on their membership.

**Verify**:
```
depth_rolemap.json: im_forest_ageclass declared_in=28_ageclass,
                    populated_by=[28], read_by=[28,35,52]
rg -n 'ac_est\(ac\)|ac_sub\(ac\)' modules/28_ageclass/*/*.gms
  -> modules/28_ageclass/oct24/presolve.gms:9,10,12,13
```

**Fix**: add to §10.2 —
```
**From Module 28 (Age Class)**:
- `im_forest_ageclass(j,ac)` — GFAD forest area by 5-yr age class; read at `preloop.gms:20`
  for the default `s35_secdf_distribution = 2` initialisation
- `ac_est(ac)` / `ac_sub(ac)` — dynamic establishment / non-establishment age-class subsets,
  populated in `modules/28_ageclass/oct24/presolve.gms:9-13`
```

---

### B11 — Informational — `formula` — doc:948 — Chapman-Richards form omits the start-value offset

**Doc claims** (module_35.md:948): `vegc(age) = A × (1-exp(-k×age))^m`

**Reality in code**: this is exactly the **calibrated** form (`modules/52_carbon/normal_dec17/preloop.gms:69-71`, active under the default `s52_growingstock_calib = 1`), so it is right for the default path. The generic macro is `m_growth_vegc(S,A,k,m,ac) = S + (A−S)·(1−exp(−k·(ac·5)))^m` (`core/macros.gms:18`), i.e. the **uncalibrated** curve — the one §5.1 now leans on for natural-origin secdforest and youngsecdf — retains the start-value offset `S`. Given §5.1 makes the two-curve distinction load-bearing, worth one clause.

**Verify**: `rg -n 'm_growth_vegc' core/macros.gms` → `:18`.

**Fix**: append "— this is the FRA-calibrated form (default `s52_growingstock_calib = 1`); the uncalibrated curve keeps the start-value offset, `S + (A−S)·(1−exp(−k·age))^m` (`core/macros.gms:18`)."

---

## Deferred (not verified — no bug asserted, no edit proposed)

- **doc:962-963, :1004** — "Rank 3 of 46 (by `Reaches`)", "Owns 5 / Reaches 18 / depends on 10". These are audit-artifact metrics whose generating script and metric definitions I did not locate; I could not re-derive them. Two observations short of a bug: (i) `declarations.gms` declares **6** interface objects (`vm_land_other`, `vm_landdiff_natveg`, `vm_prod_natveg`, `vm_cost_hvarea_natveg`, `vm_natforest_reduction`, `pm_max_forest_est`), not 5, so "Owns 5" may be counting `vm_*` only; (ii) doc:963 says "depends on 10" while doc:1181 says "Dependencies: VERY HIGH (**8 modules**)" — an internal inconsistency, but I cannot say which metric is intended.
- **doc:982-994** — "3+ circular dependency cycles", "MOST COMPLEX FEEDBACK LOOP (5-module Forest-Carbon-Price cycle via Module 32)". Cycle enumeration depends on `cross_module/circular_dependency_resolution.md`'s methodology, not re-derivable from GAMS alone. (B1 above addresses only the Cycle-3 *arrow direction*, which is code-checkable.)
- **doc:475** — "`fm_bii_coeff("primary",potnatveg)` … has a coefficient of 1.0". The value lives in `modules/44_biodiversity/*/input/f44_bii_coeff.csv`, which I did not read.
- **doc:8, :125, :303, :325, :515, :520, :1204, :1207** — commit-hash / PR claims (`c7731e234`, `2fa7b8bea`, `6b00f9dea`, PR #869, sync `0d7ebeb90`) and the "`1e-12` → `1e-6`" history claim. Current code state matches all the *content* claims (verified above); the git provenance itself was not checked.
- **doc:286-291** — §5 "Step 4" presents the two `pc35_land_other` assignments in reverse source order (code is `presolve.gms:77` othernat−, then `:78` youngsecdf+) with doc-authored inline comments that do not exist in source. Cosmetic; the arithmetic shown is correct, so no bug filed.
- **doc:946** — "`vm_land_other(j,othertype,ac)`" writes `othertype`; the set is `othertype35`. Sub-Informational typo (correct everywhere else in the doc, e.g. doc:31, :103); no edit proposed to avoid noise.
