# R61 depth audit — `modules/module_35.md` — lens: citation_formula

**Auditor**: adversarial depth-first (citation + equation-formula fidelity)
**Ground truth**: MAgPIE `develop` read-only worktree; defaults from `config/default.cfg`
**Default realization confirmed**: `cfg$gms$natveg <- "pot_forest_may24"` (`config/default.cfg:1156`) — matches the doc's stated location.
**Claims verified**: ~170 (≈125 distinct `file:line` citations mechanically checked for existence + in-range + token presence; 32 equation bodies diffed character-by-character; ~15 presolve/preloop code-block quotes diffed; 11 default values; ~20 producer/consumer attributions; ~8 set-membership claims).

---

## Headline

**The citation layer of this doc is in very good shape.** Every one of the ~125 `file:line` citations resolves to a real file, an in-range line, and content that contains the claimed token. All 32 equation bodies quoted in §6 are verbatim-faithful to `modules/35_natveg/pot_forest_may24/equations.gms`, including subtleties an inattentive doc would get wrong (mode 4 uses `m_timestep_length`, not `m_timestep_length_forestry`; `q35_prod_other` reads two *different* M14 parameters; `m_carbon_stock_ac` is a mutually-exclusive `stockType` dispatch, not an additive double-sum). File-size figures (1,165 lines / 9 files) and the 32-equation count reconcile exactly against `wc -l` and `declarations.gms:42-73`.

**The defects are concentrated in the metadata sections (§Dependency Chains, §Circular Dependencies, Quick-Reference summary lines)** — producer/consumer sets and a serial-vs-parallel data-flow claim. Notably, the doc *already contains the correct statement* for three of these, elsewhere in the same file; the metadata blocks were not updated when the Quick Reference was corrected.

---

## Confirmed bugs

### B1 — Major — `attribution_populate`
**`module_35.md:967`** — "It writes slices of `vm_land`, `vm_carbon_stock`, `vm_bv`, `vm_landexpansion` and `vm_lu_transitions` — none of which it owns"

M35 **never populates** `vm_landexpansion` or `vm_lu_transitions`. Both appear in M35 only as READS: `vm_landexpansion` on the constraint LHS of `q35_max_forest_establishment` (`equations.gms:197`, an `=l=` inequality that does not *define* the variable) and on the RHS of `q35_other_regeneration` (`equations.gms:222`); `vm_lu_transitions` on the LHS of two `=g=` inequalities (`equations.gms:25-26`, `:31`) and as a solution-level read at `presolve.gms:58` (`vm_lu_transitions.l(j,"forestry","other")`). There is not a single assignment or `.fx`/`.l`/`.lo`/`.up` write to either in any M35 file. The defining equations live in Module 10 (`q10_landexpansion`, `modules/10_land/landmatrix_dec18/equations.gms:30-33`).

The doc contradicts itself: **`module_35.md:922`** states, correctly, "`vm_landexpansion` … declared and computed in Module 10 … **M35 does not produce it**."

This inflated write-set is the stated justification for the "Reaches 18 / Rank 3 of 46" centrality figure, which propagates into the Modification-Safety block at `module_35.md:1004`.

**Fix**: `module_35.md:967-968` → "It writes slices of `vm_land`, `vm_carbon_stock` and `vm_bv` — none of which it owns — and additionally *constrains* `vm_landexpansion` and `vm_lu_transitions` (both defined in Module 10) through its own inequality constraints."

---

### B2 — Major — `data_flow_direction`
**`module_35.md:991`** — "Cycle 3 … **Structure**: Module 35 → Module 52 (carbon stocks) → Module 56 (carbon pricing / avoided deforestation policy) → **back to Module 35**"

This is the R51 / MANDATE-21 serial-vs-parallel trap, on the same variable. Module 56 does **not** receive land-CO2 from Module 52. In the default realization `price_aug22` (`config/default.cfg:1634`), M56 computes its one-off CO2 pricing **directly** from `vm_carbon_stock`:

- `modules/56_ghg_policy/price_aug22/equations.gms:19-22` — `q56_emis_pricing_co2` reads `vm_carbon_stock(j2,land,c_pools,"%c56_carbon_stock_pricing%")`.
- `modules/52_carbon/normal_dec17/equations.gms:16-19` — `q52_emis_co2_actual` reads the **same** `vm_carbon_stock` independently, to populate `vm_emissions_reg(i2,emis_oneoff,"co2_c")`.

The only M52→M56 candidate is `vm_emissions_reg`, and it is empty for this channel: M52 populates only the `emis_oneoff` slice, while M56's `q56_emis_pricing` (`equations.gms:15-17`) reads only the `emis_annual` slice — and `emis_oneoff` / `emis_annual` are **disjoint** subsets of `emis_source` (`core/sets.gms:314-322`).

So M35 → {M52, M56} is **parallel** on `vm_carbon_stock`, not serial through M52. A user who wanted to change how deforestation is priced and edited Module 52 on the strength of this line would change nothing about the carbon price signal.

**Fix**: `module_35.md:991` → "**Structure**: Module 35 populates the natveg slices of `vm_carbon_stock` (`q35_carbon_primforest`/`_secdforest`/`_other`, `equations.gms:42-55`), which Module 52 (`modules/52_carbon/normal_dec17/equations.gms:19`, emissions reporting) and Module 56 (`modules/56_ghg_policy/price_aug22/equations.gms:22`, `q56_emis_pricing_co2`) read **independently and in parallel** — M56 does not receive land CO2 via M52. The loop closes back on Module 35 through the objective function (emission cost → land allocation), not through a direct M56→M35 interface read."

---

### B3 — Major — `attribution_read`
**`module_35.md:972`** — "**Provides To**: Module 10 (Land), Module 11 (Costs), **Module 22 (Conservation - eligible restoration area)**, Module 32 (Forestry …), Module 52 (Carbon …), Module 56 (GHG policy …), Module 73 (Timber …)"

Two problems:

1. **Module 22 consumes nothing from Module 35, under either framing.** The default realization `area_based_apr22` (`config/default.cfg:717`) contains no reference to any M35-declared object (`vm_land_other`, `vm_landdiff_natveg`, `vm_prod_natveg`, `vm_cost_hvarea_natveg`, `vm_natforest_reduction`, `pm_max_forest_est`, `v35_*`) — and it does not read the natveg slices of `vm_land` either. Its only `vm_` references are `vm_land.lo(j,"crop")` (`modules/22_land_conservation/area_based_apr22/presolve_ini.gms:86,97,108`) and `vm_treecover`. Positive control passed (the same grep finds `vm_land` in M22 at those three lines, proving the pattern works in that directory).
2. **Module 59 is omitted**, and it *is* a consumer — `vm_land_other` is read at `modules/59_som/static_jan19/equations.gms:23-24`. (Realization caveat applies: `static_jan19` is **not** the default; the default `cellpool_jan23` reaches M35 only through the shared `vm_land` / `vm_carbon_stock` slices.)

The list also flatly contradicts the corrected Quick-Reference statement at **`module_35.md:25`**: "Modules 22, 28, 52, 56 do NOT directly consume any M35 interface variable — earlier doc claim removed." The §Dependency-Chains block was evidently not updated in that pass, and it is unlabelled as to which framing (declared-vars vs written-slices) it uses. §10.1 "Provides To (Outputs)" (`module_35.md:897-916`) has the same M59 omission.

**Fix**: `module_35.md:972` → "**Provides To** (declared M35 interfaces): Module 10, Module 11, Module 32, Module 59 (`vm_land_other`, non-default `static_jan19` only), Module 73. **Additionally reached** via slices M35 writes into variables it does not own (`vm_land`, `vm_carbon_stock`, `vm_bv`): Module 52 and Module 56 (both read `vm_carbon_stock` directly), Module 44 (`vm_bv`), and 13 more — see the Reaches-18 note above. Module 22 is *not* reached: it consumes no M35 output (verified `area_based_apr22`)." Also add Module 59 to §10.1.

---

### B4 — Major — `attribution_read`
**`module_35.md:26`** — "**Receives from**: Modules 10 (land), 22 (conservation), 28 (age_class), 32 (forestry), 44 (biodiversity)"

Omits **Module 14** and **Module 52** — the two modules that supply every growing-stock and every carbon-density parameter M35 uses. Code-derived complete set of modules whose objects M35 reads: **{10, 14, 22, 28, 32, 44, 52}**.

| Module | Object M35 reads | Evidence |
|---|---|---|
| 10 | `vm_land`, `vm_landexpansion`, `vm_lu_transitions`, `pcm_land`, `fm_luh2_side_layers` | `modules/10_land/landmatrix_dec18/input.gms:19` (side layers) |
| 14 | `im_growing_stock`, `im_growing_stock_ysf` | `modules/14_yields/managementcalib_aug19/declarations.gms:17-18` |
| 22 | `pm_land_conservation` | `modules/22_land_conservation/area_based_apr22/declarations.gms` |
| 28 | `im_forest_ageclass`; `ac_est`/`ac_sub` | `modules/28_ageclass/oct24/declarations.gms:9`; `.../oct24/presolve.gms:9-13` |
| 32 | `vm_land(j,"forestry")` + `pcm_land(j,"forestry")` slices; `pm_land_conservation(...,"secdforest","restore")` | `modules/32_forestry/dynamic_may24/equations.gms:56`; `.../presolve.gms:101`; `.../presolve.gms:214-216` |
| 44 | `fm_bii_coeff` | `modules/44_biodiversity/bii_target/input.gms:17` |
| 52 | `pm_carbon_density_secdforest_ac`, `..._uncalib`, `pm_carbon_density_other_ac`, `fm_carbon_density` | `modules/52_carbon/normal_dec17/declarations.gms:9-11` |

The mirror-image error sits in **§10.2 "Receives From (Inputs)"** (`module_35.md:918-938`), which lists {10, 22, 52, 14, 44} and **omits Modules 28 and 32** — even though §12 item 6 (`module_35.md:1119`) itself cites `im_forest_ageclass` (M28's interface).

**Fix**: make both lists the same code-derived set {10, 14, 22, 28, 32, 44, 52}; add to §10.2 a "From Module 28 (Age Class): `im_forest_ageclass(j,ac)` — GFAD 5-year age-class forest area, read at `preloop.gms:20`" entry and a "From Module 32 (Forestry): the `forestry` slices of `vm_land` / `pcm_land`, and M32's adjustment of `pm_land_conservation(t,j,"secdforest","restore")` (`modules/32_forestry/dynamic_may24/presolve.gms:214-216`)" entry.

---

### B5 — Minor — `set_membership`
**`module_35.md:33` and `module_35.md:913`** — "`vm_bv(j,land_natveg,potnatveg)`"

`vm_bv` is declared **`vm_bv(j,landcover44,potnatveg)`** (`modules/44_biodiversity/bii_target/declarations.gms:11`; identically in `bv_btc_mar21/declarations.gms:19`). `landcover44` has 13 members (`modules/44_biodiversity/bii_target/sets.gms:10-11`: crop_ann, crop_per, crop_tree, crop_fallow, manpast, rangeland, urban, aff_ndc, aff_co2p, primforest, secdforest, other, plant). `land_natveg` is a `land`-domain set (`core/sets.gms:262-263`) and never appears in `vm_bv`'s declaration; a reader grepping M44 for `land_natveg` finds nothing. M35 does populate exactly the primforest/secdforest/other slices, so the *content* is right — the signature is not.

Same class, lower prominence: **`module_35.md:938`** writes `fm_bii_coeff(bii_class,potnatveg)`; the declared domain is `bii_class44` (`modules/44_biodiversity/bii_target/input.gms:17`).

**Fix**: `vm_bv(j,landcover44,potnatveg)` — *M35 populates the `primforest`, `secdforest`, `other` slices*; and `fm_bii_coeff(bii_class44,potnatveg)`.

---

### B6 — Minor — `mechanism`
**`module_35.md:781`** — "Module 22's `pm_land_conservation` binds Module 35 through (at least) four distinct `vm_land.lo` mechanisms"

Mechanism (2) in that list is **not** a `vm_land.lo` bound: it is `v35_secdforest.lo(j,ac_sub)`, a module-internal per-age-class variable bound (`presolve.gms:176-180`). Only mechanisms (1), (3), (4) act on `vm_land.lo` (`presolve.gms:162`, `:201`, `:231`). The item-2 body and the §8.3 quote both show the correct `v35_secdforest.lo`, so a careful reader recovers — but the umbrella sentence mislabels a `v{N}_` bound as a `vm_` bound.

**Fix**: "…binds Module 35 through (at least) four distinct lower-bound mechanisms — three on `vm_land.lo` and one on the module-internal `v35_secdforest.lo` — not a single blanket floor".

---

### B7 — Informational — `other`
**`module_35.md:62`** — "3. Implements 4 disturbance modes (shifting agriculture, wildfire, generic shocks)" vs **`module_35.md:18`** — "**5 disturbance modes** (`s35_forest_damage` = 0-4)". Both are readable (4 non-zero settings vs 5 total settings) but the two summary lines disagree on the surface. Suggest: "Implements 4 active disturbance modes plus an off setting (`s35_forest_damage` = 0-4)".

---

## Citation sweep — clean results worth recording

All of the following were checked mechanically (file exists, line in range, claimed token present at the cited line) and **passed**:

- **All 32 equation citations** in §6 (`equations.gms:11, 13, 19-22, 24-28, 30-33, 42-44, 49-51, 53-55, 59-61, 63-66, 68-71, 78-80, 82, 84-85, 92-98, 100-102, 104-106, 108-110, 112-114, 116-118, 132-138, 144-147, 153-156, 162-168, 176-179, 181-184, 186-189, 196-201, 208-214, 218-223, 228-229, 231-232`) — and the quoted equation bodies are verbatim-identical to code.
- **All 30 presolve citations** (`:12-33, 13-16, 18-22, 24-27, 29-33, 35-39, 42-45, 48-78, 53-78, 84-97, 87-90, 99-102, 109-122, 113-115, 116-122, 117, 127-128, 140-234, 155-160, 157, 162, 163, 172-180, 175-180, 177,179, 191-198, 201, 231, 241-242, 242, 248-251, 248-252, 258-260, 262-266, 268-272, 274-282`).
- `preloop.gms:18-34, 19-20, 49-50, 70-71, 88`; `postsolve.gms:11-16, 14-16`; `sets.gms:14-15, 23-24, 26-28`; `input.gms:8-9, 10, 18, 22-24, 25, 26, 27, 27-28`; `realization.gms:17-23, 30-34, 35-36`; `module.gms:10-15`; `declarations.gms:16-17,29`.
- **Cross-module**: `modules/10_land/landmatrix_dec18/presolve.gms:20-21` (and the doc's reading of it — `primforest→crop/past/urban` unrestricted while `primforest→forestry`/`→other` are `.fx`-zeroed at `:13`/`:16` — is exactly right), `.../declarations.gms:20`, `.../equations.gms:30-33`; `modules/14_yields/managementcalib_aug19/presolve.gms:44, 51-58, 64-71, 66`; `modules/29_cropland/detail_apr24/preloop.gms:46`, `.../equations.gms:60`, `modules/29_cropland/simple_apr24/equations.gms:49`; `modules/32_forestry/dynamic_may24/presolve.gms:59, 68`, `.../equations.gms:80`; `modules/52_carbon/normal_dec17/declarations.gms:10`, `.../start.gms:43`, `.../preloop.gms:23-73`, `.../input.gms:47`; `modules/59_som/cellpool_jan23/equations.gms:51, 73`; `core/sets.gms:269-275`; `core/macros.gms:99-101, 104-106`.
- **Defaults** (all confirmed in `config/default.cfg` and/or `input.gms`): `s35_forest_damage = 2`, `s35_forest_damage_end = 2050`, `s35_hvarea = 2`, `s35_secdf_distribution = 2`, `s35_npi_ndc_reversal = Inf`, `c35_ad_policy = "npi"`, `c35_shock_scenario = "none"`, `c35_pot_forest_scenario = "cc"`, `s35_natveg_harvest_shr = 1` (input.gms only — not overridden in default.cfg), harvest costs 2460 / 3075 / 3690 USD17MER/ha, `s52_growingstock_calib = 1`.
- **Counts**: 62 age classes (`ac0`…`ac300`, `acx`) ✓; 32 equations ✓; 1,165 lines / 9 files ✓ (`143+233+66+210+107+294+47+35+30`).
- **Commit provenance**: `c7731e234` (2026-04-20, "Natural-origin tracking for secondary forest carbon density") ✓, `2fa7b8bea` ✓, `6b00f9dea` ("Fix youngsecdf wood production: use uncalibrated growing stock") ✓, `0d7ebeb90` ✓. The doc's `1e-12 → 1e-6` claim is confirmed: `git show c7731e234` has `> 1e-12`, current develop has `> 1e-6` (`presolve.gms:44`).
- **§5.1 natural-origin lifecycle** (the newest and highest-risk content): all six steps verified against code, including the non-obvious ones — the blend at `presolve.gms:248-252` is indeed an area-weighted interpolation that collapses to the calibrated curve at natural-share 0 and the uncalibrated curve at share 1; the `v35_secdforest.lo` floor does prevent harvest of the natural-origin portion (`v35_hvarea_secdforest ≤ v35_secdforest_reduction = pc35_secdforest − v35_secdforest ≤ pc35_secdforest − pc35_secdforest_natural`).
- **§6.6 `im_growing_stock_ysf`**: `youngsecdf` is confirmed *not* a member of `land_timber` (`core/sets.gms:256-257`: forestry, primforest, secdforest, other), so the doc's "separate parameter, not a slice" framing is exactly right. M35 is the sole external consumer (`equations.gms:166`) — M14 itself only clamps it (`managementcalib_aug19/presolve.gms:80-81`).

---

## Deferred (not verifiable here — no bug asserted, no edit proposed)

1. `module_35.md:962-963` — "Rank 3 of 46 … Owns 5 / Reaches 18 (gap +13) / depends on 10". No artifact cited; the metric definitions ("Owns", "Reaches") are not defined in-doc. M35 declares **6** interface objects (5 `vm_` + `pm_max_forest_est`), so "Owns 5" is either `vm_`-only or a different definition. Needs the centrality-artifact source before it can be checked or corrected.
2. `module_35.md:974` — "Depends On: [5 named] plus 2 others" (=7) vs `:963` "depends on 10" vs `:1181` "VERY HIGH (8 modules)". Three different counts; the correct *set* is 7 modules (see B4) but I cannot tell which metric each figure is quoting.
3. `module_35.md:228-232` — the interpretation of the `f35_forest_shock` scenario names as "0.2% / 0.4% / 0.8% / 1.6% annual loss linear to 2030". The set members are confirmed (`sets.gms:27`) but `modules/35_natveg/input/f35_forest_shock.csv` is a run-time input not present in the repo (`modules/35_natveg/input/files` lists it as required), so the numeric interpretation cannot be checked offline.
4. `module_35.md:475` — "`fm_bii_coeff("primary",potnatveg)` … has a coefficient of 1.0". Requires `modules/44_biodiversity/bii_target/input/f44_bii_coeff.cs3`, not present in the repo.
5. `module_35.md:515, 935, 127` — "Added 2026-07-14 (`6b00f9dea`)". The commit is authored 2026-07-01 and merged to develop 2026-07-06 (PR #911). If "2026-07-14" is the *doc-update* date this is fine; if read as the code date it is off by ~8-13 days. Convention unclear.
6. `module_35.md:994` — "MOST COMPLEX FEEDBACK LOOP in MAgPIE (5-module Forest-Carbon-Price cycle via Module 32)". Superlative; no artifact.
7. Note on the role map: `audit/integrated/depth_rolemap.json` lists `vm_natforest_reduction` `populated_by: ['32','35']` and `vm_landexpansion`/`vm_lu_transitions` `populated_by` including `35`. Both are LHS-of-equation heuristic artifacts — M32 only *constrains* `vm_natforest_reduction` in the inequality-like `q32_ndc_aff_limit` (`modules/32_forestry/dynamic_may24/equations.gms:80`), and M35 only constrains the other two. Code was trusted over the map in B1; flagging so the map's heuristic is not mistaken for a defining-assignment signal by later rounds.

---

## Style / presentation notes (no bug filed)

- §3's `presolve.gms:84-97` GAMS block is a **splice**, not a contiguous extract: it runs code lines 84-86, then jumps to 94-97, eliding the `p35_land_other` shift at 87-90. Every quoted line does exist in the cited range and the doc separately and correctly cites `presolve.gms:87-90` for the other-land leg, so this is not misleading — but a reader diffing the block against the file will see a gap.
- §5 "Step 4" (`module_35.md:287-291`) presents the two `pc35_land_other` lines in reverse code order (code: `othernat` subtract at `:77`, `youngsecdf` add at `:78`) with doc-authored `*`-prefixed comments inside a ```gams fence, which reads as if the comments were in the source. The comment "* Remainder becomes othernat (non-forest)" sits above a line that *subtracts* from othernat.
- §8.3's quote opens with `* Secondary forest conservation`, which is `presolve.gms:171` — one line above the cited `172-180` range — and skips the `p35_protection_dist(j,ac_sub) = 0;` reset at `:172`.
- `module_35.md:518` cites the M52 comment as bare `input.gms:47`; the doc's unqualified `input.gms` elsewhere means M35's own `input.gms` (66 lines; line 47 is `$offdelim`). Context disambiguates, but MANDATE 16 wants the full path.
