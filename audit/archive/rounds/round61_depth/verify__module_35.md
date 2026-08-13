# R61 depth — adversarial verification: `modules/module_35.md`

Ground truth: read-only MAgPIE `develop` worktree (never the working tree).
Role map: `audit/integrated/depth_rolemap.json` (139 interface objects).
Defaults read from `config/default.cfg`.

**Defaults established mechanically** (all from `config/default.cfg`):
`optimization = nlp_apr17` (:2303) · `carbon = normal_dec17` (:1577) · `ghg_policy = price_aug22` (:1634)
· `forestry = dynamic_may24` (:995) · `som = cellpool_jan23` (:1937) · `timber = default` (:2226)
· `water_demand = all_sectors_aug13` (:1340) · `water_availability = total_water_aug13` (:1427).

**Doc-line citation check** (`modules/module_35.md`, 1227 lines): lines 25, 26, 107, 679, 952, 972, 991 all
exist and carry the quoted text verbatim. No doc-side citation failures.

**Role-map derivation for M35** (recomputed from the map, not recalled):

| metric | set | n |
|---|---|---|
| Owns-out (readers of vars M35 **declares**) | 10, 11, 32, 59, 73 | 5 |
| Reaches-out (readers of vars M35 **writes**) | 10, 11, 13, 22, 29, 30, 31, 32, 34, 39, 44, 50, 52, 56, 58, 59, 71, 73 | 18 |
| DependsOn2 (owners of vars M35 **reads**) | 10, 14, 22, 28, 44, 52 | 6 |
| DependsOn3 (writers of vars M35 reads) | 10, 14, 22, 28, 29, 31, 32, 34, 44, 52 | 10 |

M35 declares exactly 6 interface objects (`declarations.gms:27,78,79,88,89,90`):
`pm_max_forest_est`, `vm_land_other`, `vm_landdiff_natveg`, `vm_prod_natveg`,
`vm_cost_hvarea_natveg`, `vm_natforest_reduction`.

---

## module_35:1 — doc:679 — "objective function penalizes large `vm_landdiff_natveg`" — **UPHELD**

Class: mechanism. citation_ok = **true**.

Mechanical citation check (all four exist, line in range, token present):

| citation | lines | line content check |
|---|---|---|
| `modules/80_optimization/nlp_apr17/not_used.txt:2` | 2 | `vm_landdiff,input,questionnaire` ✓ |
| `modules/80_optimization/nlp_apr17/solve.gms:34` | 109 | `solve magpie USING nlp MINIMIZING vm_cost_glo;` ✓ |
| `modules/80_optimization/lp_nlp_apr17/solve.gms:75-77` | 214 | 75 `vm_cost_glo.up = vm_cost_glo.l;` / 76 `solve … MINIMIZING vm_landdiff;` / 77 second solve ✓ |
| `modules/10_land/landmatrix_dec18/equations.gms:50-54` | 54 | 50 `q10_landdiff ..` / 53 `+ vm_landdiff_natveg` ✓ |

Adjudication:

- Repo-wide `rg -n 'vm_landdiff\b'` returns 14 hits total; **none in `modules/11_costs/`**. Positive control:
  `vm_cost_land_transition` IS present at `modules/11_costs/default/equations.gms:41`, so the search works
  in that directory. → `vm_landdiff` carries no term in `vm_cost_glo`. Confirmed.
- `rg -n 'solve magpie' modules/80_optimization/nlp_apr17/solve.gms` → lines 34, 36, 70, 71, **all four
  `MINIMIZING vm_cost_glo`**. The default realization never minimizes `vm_landdiff`.
- `vm_landdiff_natveg` (repo-wide, all forms): populated by `q35_landdiff`
  (`modules/35_natveg/pot_forest_may24/equations.gms:92`), read in exactly one equation —
  `q10_landdiff` (`modules/10_land/landmatrix_dec18/equations.gms:53`) — plus M35's own postsolve reporting.
  No `.fx/.up/.lo` bound anywhere.
- The active damping named in the proposed fix verifies: `q10_cost` at
  `modules/10_land/landmatrix_dec18/equations.gms:42-44` (1 USD/ha on `vm_landexpansion + vm_landreduction`),
  entering the objective at `modules/11_costs/default/equations.gms:41`.

Verdict **UPHELD**. The doc asserts an active objective-function penalty that does not exist; under the
default `nlp_apr17` nothing minimizes `vm_landdiff` at all. Proposed fix is accurate as written.

---

## module_35:2 — doc:991 — M35 → M52 → M56 chain — **CORRECTED** (fabricated equation name in the fix)

Class: data_flow_direction. citation_ok = **true**.

| citation | lines | check |
|---|---|---|
| `modules/56_ghg_policy/price_aug22/equations.gms:17-22` | 79 | 19 `q56_emis_pricing_co2(i2,emis_oneoff) ..` / 22 `… vm_carbon_stock(j2,land,c_pools,"%c56_carbon_stock_pricing%")` ✓ |
| `modules/56_ghg_policy/price_aug22/declarations.gms:34` | 64 | `vm_carbon_stock(j,land,c_pools,stockType)` under `positive variables` ✓ |
| `modules/52_carbon/normal_dec17/equations.gms:19` | 19 | `(pcm_carbon_stock(…) - vm_carbon_stock(…,"actual"))/m_timestep_length);` ✓ |
| `modules/35_natveg/pot_forest_may24/equations.gms:42-55` | 233 | `q35_carbon_primforest` (42), `q35_carbon_secdforest` (49), `q35_carbon_other` (53), each `vm_carbon_stock(…) =e=` ✓ |
| fix cite `modules/56_ghg_policy/price_aug22/preloop.gms:10` | 123 | `pcm_carbon_stock(…) = fm_carbon_density("y1995",…)*pcm_land(…)` ✓ |

Adjudication — substance holds:

- Role map: `vm_carbon_stock` → `declared_in 56_ghg_policy`, `populated_by [29,31,32,34,35,59]`,
  `read_by [52,56,59]`. **M52 never populates it.** Confirmed by grep: the only two hits in
  `modules/52_carbon/` are a comment (`equations.gms:14`) and the RHS read at `:19`. Positive control:
  `vm_emissions_reg` is found in the same directory at `:17`.
- Parallel-not-serial confirmed at both endpoints: `q52_emis_co2_actual` and `q56_emis_pricing_co2` each read
  the same `vm_carbon_stock` independently.
- "Back to M35" leg: role map shows M35 reads **no** object declared in `56_ghg_policy`
  (`im_pollutant_prices`, `pcm_carbon_stock`, `vm_carbon_stock`, `vm_emission_costs`, `vm_emissions_reg`,
  `vm_reward_cdr_aff` — none in M35's read set). Confirmed.
- Only M52→M56 edge: `fm_carbon_density` (declared `modules/52_carbon/normal_dec17/input.gms:16`) appears in
  `modules/56_ghg_policy/` exactly once, at `preloop.gms:10`. Confirmed.

**Defect in the finding itself**: the reality text and the proposed fix name M52's equation
`q52_emis_co2`. `rg -n 'q52_emis_co2' modules/52_carbon/` shows the actual name is **`q52_emis_co2_actual`**
(`normal_dec17/declarations.gms:30`, `equations.gms:16`, `scaling.gms:8`, `postsolve.gms:9-12`). A bare
`q52_emis_co2` exists nowhere. Applying the fix verbatim would inject a fabricated equation name
(verifiers.md equation-name MANDATE).

Verdict **CORRECTED** — see `corrected_claim`.

---

## module_35:3 — doc:972 — "Provides To" list — **CORRECTED** (core set right; one parenthetical mis-attributed)

Class: consumer_set. citation_ok = **true**.

| citation | lines | check |
|---|---|---|
| `modules/59_som/static_jan19/equations.gms:23-24` | — | 23-24 both `vm_land_other(j2,…)` inside `q59_soilcarbon_other` ✓ |
| `modules/32_forestry/dynamic_may24/equations.gms:80,86` | — | 80 `… * vm_natforest_reduction(j2) =e= 0;` / 86 `s32_annual_aff_limit * sum(ct, pm_max_forest_est(ct,j2));` ✓ |
| `modules/11_costs/default/equations.gms:35` | 69 | `+ vm_cost_hvarea_natveg(i2)` ✓ |
| `modules/10_land/landmatrix_dec18/equations.gms:53` | 54 | `+ vm_landdiff_natveg` ✓ |
| `modules/73_timber/default/equations.gms` (no line) | — | `vm_prod_natveg` at :27, :48, :57, :79 ✓ |

Adjudication:

- Owns-out recomputed from the role map = **{10, 11, 32, 59, 73}** — exactly the finding's set. Doc:972
  lists {10, 11, 22, 32, 52, 56, 73}: three additions, one omission (59).
- **Phantom check, each of the 6 M35-declared names against `modules/22_land_conservation/`,
  `modules/52_carbon/`, `modules/56_ghg_policy/`**: zero hits for all six. Positive controls in the same
  three directories return hits (`vm_land` in 22; `vm_carbon_stock` in 52 and 56). Same exercise against
  `modules/28_ageclass/`: zero for all six, positive control `im_forest_ageclass` returns 4 files.
  → 22, 28, 52, 56 consume **no** M35-declared variable. Confirmed twice.
- M59 is a real but **non-default** consumer: `som = cellpool_jan23` (`config/default.cfg:1937`), and
  `modules/59_som/cellpool_jan23/not_used.txt:2` reads `vm_land_other,input,not needed`. The consumer is
  `static_jan19` only. Confirmed — and doc:25 already says exactly this.
- Reaches-out recomputed = 18 modules, and it **does** contain 22, 52, 56 — so the finding's framing
  ("Reaches, not Owns") is right.
- doc:972 also inverts direction for Module 22: M35 *reads* `pm_land_conservation` (declared in 22), so 22
  is a producer, not a consumer.

**Defect in the finding itself**: the proposed fix writes "Module 32 (`pm_max_forest_est`,
`vm_natforest_reduction`)". M32 does **not read** `vm_natforest_reduction` — role map `read_by: ["35"]`, and
the single M32 occurrence (`dynamic_may24/equations.gms:80`) puts it on the **LHS of a constraint forcing it
to 0** under NPI/NDC afforestation. M32 enters Owns-out solely via `pm_max_forest_est`
(`equations.gms:86`, `presolve.gms:22-23`).

Verdict **CORRECTED** — see `corrected_claim`.

---

## module_35:11 — doc:26 — "Receives from" list — **CORRECTED** (set right; "not an upstream producer" overshoots)

Class: producer_declaration. citation_ok = **true**.

| citation | lines | check |
|---|---|---|
| `…/pot_forest_may24/equations.gms:147,156,165,166` | 233 | 147 `im_growing_stock(ct,j2,ac_sub,"secdforest")` / 156 `im_growing_stock(ct,j2,"acx","primforest")` / 165 `im_growing_stock(ct,j2,ac_sub,"other")` / 166 `im_growing_stock_ysf(ct,j2,ac_sub)` ✓ |
| `…/pot_forest_may24/presolve.gms:117,242,248-251` | 294 | 117 & 242 `pm_carbon_density_secdforest_ac_uncalib` / 248-251 `pm_carbon_density_secdforest_ac` + `_uncalib` ✓ (240 `pm_carbon_density_other_ac`) |
| `…/pot_forest_may24/preloop.gms:20` | 107 | `p35_secdf_ageclass(j,ac) = im_forest_ageclass(j,ac);` ✓ |
| `modules/32_forestry/dynamic_may24/declarations.gms:59-83` | — | M32-owned names present ✓ |

Adjudication:

- DependsOn2 recomputed from the role map = **{10, 14, 22, 28, 44, 52}** — exactly the finding's set.
  M35 reads: `vm_land`, `pcm_land`, `vm_landexpansion`, `vm_lu_transitions`, `fm_luh2_side_layers` (M10);
  `im_growing_stock`, `im_growing_stock_ysf` (M14); `pm_land_conservation` (M22); `im_forest_ageclass` (M28);
  `fm_bii_coeff` (M44); `fm_carbon_density`, `pm_carbon_density_secdforest_ac(_uncalib)`,
  `pm_carbon_density_other_ac` (M52). M14 and M52 are genuinely omitted by doc:26.
- **Both-endpoints phantom check**: extracted all 8 interface names declared in
  `modules/32_forestry/dynamic_may24/declarations.gms` (`pm_land_plantation`, `vm_cdr_aff`, `vm_cost_fore`,
  `vm_land_forestry`, `vm_landdiff_forestry`, `vm_landexpansion_forestry`, `vm_landreduction_forestry`,
  `vm_prod_forestry`) and searched each across all of `modules/35_natveg/`: **0 files each**. Positive
  control in the same directory: `pm_land_conservation` returns 3 files. → M35 references no M32-declared
  object. Confirmed.

**Defect in the finding itself** — two points, both in the proposed fix:

1. "Module 32 is NOT an upstream producer" is too strong. M32 **writes into two objects M35 reads**:
   it populates the `"forestry"` slice of `vm_land` (role map `vm_land.populated_by` includes 32) and
   `pcm_land`, and it constrains M35's own `vm_natforest_reduction`
   (`dynamic_may24/equations.gms:80`). The phantom verdict is correct only under the **D2 / declaring-owner**
   definition the doc's `Owns` / `DependsOn` convention uses. Recomputed DependsOn3 for M35 =
   {10, 14, 22, 28, 29, 31, 32, 34, 44, 52} (10 modules) — which **includes 32**, and which is the number
   doc:981 already prints ("depends on 10").
2. "the coupling runs 35->32 (`pm_max_forest_est`, `vm_natforest_reduction`)" mis-states the second object.
   `vm_natforest_reduction` is declared by M35 (`declarations.gms:90`) and populated by M35
   (`q35_natforest_reduction`, `equations.gms:84`); M32 does not receive it — M32 writes a constraint on it.
   Only `pm_max_forest_est` is a 35→32 hand-off.

Verdict **CORRECTED** — see `corrected_claim`.

---

## module_35:22 — doc:991 — same line, `vm_emissions_reg` channel — **UPHELD**

Class: data_flow_direction. citation_ok = **true**.

| citation | lines | check |
|---|---|---|
| `modules/56_ghg_policy/price_aug22/equations.gms:15-22` | 79 | 15 `q56_emis_pricing(i2,pollutants,emis_annual) ..` / 17 `vm_emissions_reg(i2,emis_annual,pollutants);` / 19-22 `q56_emis_pricing_co2` reading `vm_carbon_stock` ✓ |
| `modules/52_carbon/normal_dec17/equations.gms:16-19` | 19 | 16 `q52_emis_co2_actual(i2,emis_oneoff) ..` / 17 `vm_emissions_reg(i2,emis_oneoff,"co2_c") =e=` / 19 `vm_carbon_stock` ✓ |
| `core/sets.gms:314-322` | 362 | 314 `emis_oneoff(emis_source)` / 320 `emis_annual(emis_source)` ✓ |

Adjudication:

- Slice disjointness verified member-by-member from `core/sets.gms:315-318` vs `:321-322`:
  `emis_oneoff` = the 21 `*_vegc/_litc/_soilc` pools; `emis_annual` = {inorg_fert, man_crop, awms, resid,
  man_past, som, rice, ent_ferm, resid_burn, peatland}. **Intersection empty.**
- M52 populates `vm_emissions_reg` only over `emis_oneoff`; `q56_emis_pricing` reads only over `emis_annual`.
  All 7 `vm_emissions_reg` occurrences in `modules/56_ghg_policy/` enumerated: declaration (`:40`), the
  `emis_annual` read (`equations.gms:17`), one comment, four postsolve reporting lines. No `emis_oneoff` read.
  → the M52→M56 channel is genuinely empty.
- Equation names in this finding are all correct as spelled.

Verdict **UPHELD**. (Nit, not a defect: the fix cites `…/price_aug22/equations.gms:22` for
`q56_emis_pricing_co2`; the equation header is at :19 and :22 is the `vm_carbon_stock` term — the cited line
does contain the claimed token, so the citation stands.)

---

## module_35:24 — doc:107 — "Harvest: Woodfuel only, no industrial timber" — **UPHELD**

Class: mechanism. citation_ok = **true**.

| citation | lines | check |
|---|---|---|
| `…/pot_forest_may24/equations.gms:162-168` | 233 | 162 `q35_prod_other(j2)..` / 163 `sum(kforestry, vm_prod_natveg(j2,"other",kforestry))` ✓ |
| `modules/73_timber/default/equations.gms:44-51` | — | 43 `q73_prod_wood(j2)..` / 48 `sum((land_natveg),vm_prod_natveg(j2,land_natveg,"wood"))` ✓ |
| `core/sets.gms:262-263` | 362 | `land_natveg(land_timber) … / primforest, secdforest, other /` ✓ |
| `…/pot_forest_may24/realization.gms:26-27` | — | "other land is only allowed to be harvested / for woodfuel." ✓ |

Adjudication (3-check: equation structure / parameter source / dynamic feedback):

- **Equation structure**: `q35_prod_other` is indexed `(j2)` and constrains only
  `sum(kforestry, vm_prod_natveg(j2,"other",kforestry))`. The `wood` vs `woodfuel` split inside that sum is
  unconstrained. `kforestry` = {wood, woodfuel}.
- **Bound search**: repo-wide `rg -n 'vm_prod_natveg'` returns 14 hits total — declaration, 4 postsolve
  reporting lines (`.m/.l/.up/.lo`), 3 M35 equation lines, 6 M73 lines. **No `.fx/.up/.lo` assignment
  anywhere.** A broadened `rg -n '[^m]prod_natveg'` finds nothing beyond `vm_`/`ov_` forms — i.e. no
  alternative bound mechanism.
- **Downstream**: `q73_prod_wood` (`modules/73_timber/default/equations.gms:43-50`) sums
  `vm_prod_natveg(j2,land_natveg,"wood")` over all of `land_natveg`, which includes `"other"`. So
  industrial-roundwood booked from other land is accepted by the timber balance.
- The restriction exists only as prose: `realization.gms:26-27` and the comment at `equations.gms:171-172`
  ("no wood production **should** be realized from other land").

Verdict **UPHELD**. Documented-intent-vs-implemented-constraint gap; proposed fix is accurate.

---

## module_35:25 — doc:952 — Water Balance / evapotranspiration — **CORRECTED** ("any land variable" is too broad)

Class: mechanism. citation_ok = **true** (directory-level absence citation; both directories exist, absence
verified by two independent methods plus positive controls).

Adjudication:

- Absence, method 1 (`rg -n 'vm_land' modules/42_water_demand/ modules/43_water_availability/`) → no match.
  Method 2 (`grep -rn`, same paths) → exit 1, no output. Same for `vm_land_other`, `vm_lu_transitions`,
  `vm_carbon_stock`, `vm_landexpansion`: zero in both modules.
- Positive control — the complete `vm_*` inventory of each module:
  - `modules/42_water_demand/` → `vm_area`, `vm_prod`, `vm_watdem`, `vm_water_cost`
  - `modules/43_water_availability/` → `vm_watdem` only
  So the searches do find tokens there; the land-cover absence is real.
- Water availability is exogenous: `v43_watavail.fx(…) = im_wat_avail(t,…)`
  (`modules/43_water_availability/total_water_aug13/presolve.gms:8-11`), sourced from the LPJmL input table
  `f43_wat_avail` (`…/total_water_aug13/input.gms:16-21`, `.cs2` include). The only endogenous term in
  `q43_water` (`…/equations.gms:10-11`) is `vm_watdem`. **No land-cover → ET → water-supply path exists.**

**Defect in the finding itself**: the proposed fix says "modules 42 and 43 never read any land variable".
Module 42's **default** realization `all_sectors_aug13` reads `vm_area(j2,kcr,"irrigated")` at
`modules/42_water_demand/all_sectors_aug13/equations.gms:12` — an area variable declared in Module 30
(`modules/30_croparea/simple_apr24/declarations.gms:18`, "Agricultural production area (mio. ha)"). Written
into the doc verbatim, that sentence would itself be false. Scope it to land-**cover** variables.

Verdict **CORRECTED** — see `corrected_claim`.

---

## Summary

| id | class | citation_ok | verdict |
|---|---|---|---|
| module_35:1 | mechanism | ✓ | UPHELD |
| module_35:2 | data_flow_direction | ✓ | CORRECTED (equation name `q52_emis_co2` → `q52_emis_co2_actual`) |
| module_35:3 | consumer_set | ✓ | CORRECTED (`vm_natforest_reduction` is not read by M32) |
| module_35:11 | producer_declaration | ✓ | CORRECTED (M32 is not a D2 producer, but is a D3 writer) |
| module_35:22 | data_flow_direction | ✓ | UPHELD |
| module_35:24 | mechanism | ✓ | UPHELD |
| module_35:25 | mechanism | ✓ | CORRECTED (M42 does read `vm_area`) |

0 citation failures. All 7 findings describe real doc defects. 4 of the 7 proposed fixes need the amendment
recorded above before they are applied — three of them (`q52_emis_co2`, `vm_natforest_reduction` direction,
"never read any land variable") would introduce a *new* verifiable error into the doc if pasted verbatim.
