# R61 depth audit — `modules/module_35.md` — lens: `declare_populate`

**Target doc**: `modules/module_35.md` (1228 lines)
**Ground truth**: MAgPIE `develop` read-only worktree, HEAD `2c02843ec`
**Default realization** (`config/default.cfg:1156`): `cfg$gms$natveg <- "pot_forest_may24"` — the doc leads with it correctly.
**Code-derived attribution reference**: `audit/integrated/depth_rolemap.json`, cross-checked with both-endpoint greps.

**Claims verified**: 128
**Bugs found**: 8 confirmed (3 Major, 4 Minor, 1 Informational) + 1 Informational
**False-positive discipline**: every "X does not consume Y" conclusion was confirmed with a second method and a positive control (recorded inline below).

---

## What checked out clean (so the fix pass does not re-litigate it)

Entering from the DECLARING/POPULATING side, the doc is unusually accurate on its own module:

- **All 32 equation citations verified line-exact** against `modules/35_natveg/pot_forest_may24/equations.gms` (233 lines; `declarations.gms:42-73` declares exactly 32 equations). Every quoted equation body matches the source verbatim, including the two 2026 changes (`p35_carbon_density_secdforest` in `q35_carbon_secdforest`, `im_growing_stock_ysf` in `q35_prod_other`).
- **All 6 M35-declared interface objects** match `declarations.gms` exactly in name, dimension and unit (`vm_land_other` :78, `vm_landdiff_natveg` :79, `vm_prod_natveg` :88, `vm_cost_hvarea_natveg` :89, `vm_natforest_reduction` :90, `pm_max_forest_est` :27).
- **`vm_natforest_reduction` → M32 claim (doc:665) is CORRECT**: `modules/32_forestry/dynamic_may24/equations.gms:79-80`, equation `q32_ndc_aff_limit`, body `sum(ct, p32_aff_pol_timestep(ct,j2)) * vm_natforest_reduction(j2) =e= 0;` — name, line and semantics all confirmed.
- **Quick-Reference consumer set (doc:25) is CORRECT and better than the summary section.** Per-variable `rg -ln` over `modules/`, excluding M35: `vm_land_other`→59 (`static_jan19/equations.gms:23-24`; `cellpool_jan23/not_used.txt` lists it "input, not needed" — the doc's default-vs-non-default caveat is right), `vm_landdiff_natveg`→10, `vm_prod_natveg`→73, `vm_cost_hvarea_natveg`→11, `vm_natforest_reduction`→32, `pm_max_forest_est`→32. Exactly {10, 11, 32, 59, 73}. Modules 22/28/52/56 reference **none** of them — confirmed twice (per-var `rg -ln` + the role map) with positive controls.
- **Centrality figures (doc:962-963) reproduce the persisted artifact exactly**: `python3 audit/tools/compute_module_centrality.py --table` → `| 3 | 35_natveg | 5 | 18 | +13 | 10 |`. Independently re-derived from `depth_rolemap.json`: Owns-out = {10,11,32,59,73} (5), Reaches = 18, DependsOn3 = 10.
- **All 14 defaults verified in code**: `s35_hvarea=2`, `s35_forest_damage=2`, `s35_forest_damage_end=2050`, `s35_natveg_harvest_shr=1`, `s35_secdf_distribution=2`, `s35_npi_ndc_reversal=Inf`, `c35_ad_policy=npi`, `c35_pot_forest_scenario=cc`, harvest costs 2460/3075/3690 USD17MER/ha (`input.gms:18,27,28,25,26,29,8,12,22-24`); `s52_growingstock_calib=1` (`modules/52_carbon/normal_dec17/input.gms:46`); `s14_minimum_growing_stock=5` (`modules/14_yields/managementcalib_aug19/input.gms:19`).
- **Cross-module citations all line-exact**: M14 `presolve.gms:44`, `:51-58`, `:64-71`, `:66`; M29 `detail_apr24/preloop.gms:46`, `detail_apr24/equations.gms:60`, `simple_apr24/equations.gms:49`; M32 `dynamic_may24/presolve.gms:59`, `:68`; M52 `normal_dec17/declarations.gms:10`, `start.gms:43`, `preloop.gms:23-73`, `input.gms:47`; M59 `cellpool_jan23/equations.gms:51`, `:73`; M10 `landmatrix_dec18/declarations.gms:20`, `equations.gms:30-33`, `presolve.gms:20-21`; `core/sets.gms:269-275` (62 age classes: 61 × 5-yr + `acx` — count confirmed); `core/macros.gms:99-101` / `:104-106`.
- **All 4 referenced commits exist** in develop: `c7731e234` (2026-04-20), `2fa7b8bea` (2026-04-28), `6b00f9dea` (2026-07-01), `0d7ebeb90` (2026-07-10).
- **All 9 file sizes correct** (`wc -l`: 143/233/66/210/107/294/47/35/30 = 1165).
- `im_growing_stock_ysf` sole-consumer claim (doc:935) confirmed: outside M14 (which declares and populates it, `managementcalib_aug19/declarations.gms:18`, `presolve.gms:64-71,80-81`), the only reference in the whole model is `modules/35_natveg/pot_forest_may24/equations.gms:166`.

---

## BUG-1 — Major — `mechanism` + capability-vs-default

**doc_line**: `module_35.md:679`

**claim_in_doc**:
> "This value is passed to Module 10 (land) to minimize land-use pattern oscillations between timesteps — **the objective function penalizes large `vm_landdiff_natveg` values to encourage stability**."

**reality_in_code**: There is no penalty on `vm_landdiff_natveg` anywhere in the objective, and in a **default** run nothing minimizes it at all.

1. `vm_landdiff_natveg` is read at exactly one place: `q10_landdiff` (`modules/10_land/landmatrix_dec18/equations.gms:50-54`), which sums it into the free variable `vm_landdiff`.
2. `vm_landdiff` does **not** appear in the cost objective — `modules/11_costs/default/equations.gms` has no `vm_landdiff` token (exit 1) while the positive control `vm_cost_hvarea_natveg` is present at `:35` (exit 0).
3. The default optimization realization is `nlp_apr17` (`config/default.cfg:2303`), and that realization declares `vm_landdiff` **unused**: `modules/80_optimization/nlp_apr17/not_used.txt` = `vm_landdiff,input,questionnaire`. Its only solve statements are `MINIMIZING vm_cost_glo` (`nlp_apr17/solve.gms:34,36,70,71`).
4. Only the **non-default** `lp_nlp_apr17` realization minimizes it, and even there it is a *lexicographic second solve with total cost pinned* — `vm_cost_glo.up = vm_cost_glo.l; solve magpie USING nlp MINIMIZING vm_landdiff;` (`modules/80_optimization/lp_nlp_apr17/solve.gms:75-77`, repeated at `:195-197`) — i.e. a zero-cost tie-breaker among cost-optimal solutions, not a penalty term traded off against cost.
5. The model *does* damp gross land-use change, but through a different object: `vm_cost_land_transition` (`modules/10_land/landmatrix_dec18/equations.gms:43-44`, 1 USD/ha on `vm_landexpansion + vm_landreduction`), which **is** in the objective (`modules/11_costs/default/equations.gms:41`). A reader hunting for the landdiff penalty would find this and mis-attribute it.

**file_evidence**: `modules/80_optimization/nlp_apr17/not_used.txt:2`; `modules/80_optimization/nlp_apr17/solve.gms:34`; `modules/80_optimization/lp_nlp_apr17/solve.gms:75-77`; `modules/10_land/landmatrix_dec18/equations.gms:50-54`

**verify_cmd**:
```
rg -n 'vm_landdiff' modules/11_costs/default/equations.gms ; echo exit=$?
  -> (no output) exit=1
rg -n 'vm_cost_hvarea_natveg' modules/11_costs/default/equations.gms ; echo exit=$?   # positive control
  -> 35:                   + vm_cost_hvarea_natveg(i2)   exit=0
cat modules/80_optimization/nlp_apr17/not_used.txt
  -> name,type,reason / vm_landdiff,input,questionnaire
rg -n 'MINIMIZING' modules/80_optimization/nlp_apr17/solve.gms
  -> 34,36,70,71 : all "MINIMIZING vm_cost_glo"
rg -n 'cfg\$gms\$optimization' config/default.cfg
  -> 2303:cfg$gms$optimization <- "nlp_apr17"              # def = nlp_apr17
```

**confirmed**: true

**proposed_fix**: Replace the second sentence of the Purpose with:
> "`vm_landdiff_natveg` is read only by `q10_landdiff` (`modules/10_land/landmatrix_dec18/equations.gms:50-54`), which folds it into the global `vm_landdiff`. ⚠️ **Not a cost penalty and OFF by default**: `vm_landdiff` carries no term in the objective (`vm_cost_glo`), and under the default optimization realization `nlp_apr17` it is explicitly unused (`modules/80_optimization/nlp_apr17/not_used.txt`) — every solve minimizes `vm_cost_glo` only. The non-default `lp_nlp_apr17` realization adds a *lexicographic second solve* that minimizes `vm_landdiff` with total cost pinned at its optimum (`modules/80_optimization/lp_nlp_apr17/solve.gms:75-77`), i.e. a tie-breaker among cost-optimal land patterns, not a cost trade-off. The damping of gross land-use change that *is* active by default comes from `vm_cost_land_transition` (1 USD/ha on `vm_landexpansion + vm_landreduction`, `modules/10_land/landmatrix_dec18/equations.gms:43-44`)."

**Tier note**: fires the Critical trigger "active mechanism claimed when actually OFF by default"; downgraded to Major per the rubric §1 tie-breaker because the doc's primary factual spine ("passed to Module 10") is correct and the error would misinform rather than misdirect an edit.

---

## BUG-2 — Major — `data_flow_direction`

**doc_line**: `module_35.md:991`

**claim_in_doc**:
> "**Structure**: Module 35 → Module 52 (carbon stocks) → Module 56 (carbon pricing / avoided deforestation policy) → **back to Module 35** (deforestation constraints)"

**reality_in_code**: The `M52 → M56` leg does not exist for carbon **stocks**. `vm_carbon_stock` is **declared in Module 56** (`modules/56_ghg_policy/price_aug22/declarations.gms:34`), **populated by Module 35** (and 29/31/32/34/59) via `q35_carbon_primforest`/`q35_carbon_secdforest`/`q35_carbon_other` (`modules/35_natveg/pot_forest_may24/equations.gms:42-55`), and then **read independently and in parallel** by:
- M52 `q52_emis_co2` — `modules/52_carbon/normal_dec17/equations.gms:19`
- M56 `q56_emis_pricing_co2` — `modules/56_ghg_policy/price_aug22/equations.gms:17-22`

M52 never populates `vm_carbon_stock`, so it cannot hand it onward: role map `vm_carbon_stock -> {"declared_in":"56_ghg_policy","populated_by":["29","31","32","34","35","59"],"read_by":["52","56","59"]}`. This is the exact R51 / verifiers MANDATE 21 pattern ("M52 routes to M56" was already found wrong once).

The one genuine M52→M56 edge is `fm_carbon_density`, read by M56 only to *initialize* `pcm_carbon_stock` (`modules/56_ghg_policy/price_aug22/preloop.gms:10`) — a density, not the endogenous stock.

The "back to Module 35" leg is also not a data hand-off: the complete set of external interface identifiers referenced anywhere in `modules/35_natveg/pot_forest_may24/*.gms` contains nothing produced by M56 (see verify_cmd). The M56→M35 feedback runs through the shared cost objective, inside one simultaneous solve.

**file_evidence**: `modules/56_ghg_policy/price_aug22/equations.gms:17-22`; `modules/56_ghg_policy/price_aug22/declarations.gms:34`; `modules/52_carbon/normal_dec17/equations.gms:19`; `modules/35_natveg/pot_forest_may24/equations.gms:42-55`

**verify_cmd**:
```
rg -n 'vm_carbon_stock' modules/56_ghg_policy/
  -> declarations.gms:34 (declaration); equations.gms:22 (read inside q56_emis_pricing_co2);
     preloop.gms:11 / postsolve.gms:8,11,25,39,53 (.l/.m attributes)
rg -n 'vm_carbon_stock' modules/52_carbon/
  -> equations.gms:19 (read); no assignment/LHS anywhere -> M52 never populates it
rg -oN '\b(vm|pm|im|fm|pcm|sm)_[a-zA-Z0-9_]+' modules/35_natveg/pot_forest_may24/*.gms | sed 's/.*://' | sort -u
  -> 24 identifiers; none owned/populated by 56 other than vm_carbon_stock (which M35 populates)
rg -n 'fm_carbon_density' modules/56_ghg_policy/
  -> price_aug22/preloop.gms:10   (the real, density-only M52->M56 edge)
```

**confirmed**: true

**proposed_fix**: Rewrite the Cycle-3 Structure line as:
> "**Structure**: M35 **populates** the natveg slices of `vm_carbon_stock` (declared in Module 56, `modules/56_ghg_policy/price_aug22/declarations.gms:34`) via `q35_carbon_*` (`equations.gms:42-55`). **M52 and M56 then read that same variable independently, in parallel — not serially**: M52 `q52_emis_co2` (`modules/52_carbon/normal_dec17/equations.gms:19`) and M56 `q56_emis_pricing_co2` (`modules/56_ghg_policy/price_aug22/equations.gms:17-22`). M52 never populates `vm_carbon_stock`, so nothing routes M52→M56 for stocks (the only M52→M56 edge is `fm_carbon_density`, used to initialize `pcm_carbon_stock` at `modules/56_ghg_policy/price_aug22/preloop.gms:10`). The M56→M35 leg is likewise not an interface hand-off — M35 reads no object produced by M56; the feedback is priced through the shared cost objective within one simultaneous solve."

---

## BUG-3 — Major — `attribution_read`

**doc_line**: `module_35.md:972`

**claim_in_doc**:
> "**Provides To**: Module 10 (Land), Module 11 (Costs), **Module 22** (Conservation - eligible restoration area), Module 32 (Forestry - max forest establishment potential), **Module 52** (Carbon - natural vegetation carbon stocks), **Module 56** (GHG policy - avoided deforestation potential), Module 73 (Timber - harvest production)"

**reality_in_code**: The code-derived `Owns`-out set for M35 — the modules that read a variable **M35 declares** — is exactly **{10, 11, 32, 59, 73}**. The doc's list adds three phantoms (22, 52, 56) and **omits Module 59**. `audit/tools/compute_module_centrality.py` states the governing rule in its own docstring: *"a prose claim 'provides to N modules' is checked against `Owns`"*.

This line also **directly contradicts the doc's own corrected Quick-Reference at `module_35.md:25`**, which states: "Modules 22, 28, 52, 56 do NOT directly consume any M35 interface variable — earlier doc claim removed", and which does list Module 59. Line 972 is the un-updated twin of that correction.

(22/52/56 do appear in the wider `Reaches` set of 18, because M35 writes slices of `vm_land`, `vm_carbon_stock`, `vm_bv`, `pm_land_conservation` and `vm_lu_transitions` — none of which it owns. If that broader meaning is intended it must be labelled `Reaches`/blast-radius, and it must then also list the other 13 modules, not a 7-member subset.)

**file_evidence**: `modules/59_som/static_jan19/equations.gms:23-24` (the omitted real consumer); `modules/32_forestry/dynamic_may24/equations.gms:80,86`; `modules/11_costs/default/equations.gms:35`; `modules/73_timber/default/equations.gms`; `modules/10_land/landmatrix_dec18/equations.gms:53`

**verify_cmd**:
```
for v in vm_land_other vm_landdiff_natveg vm_prod_natveg vm_cost_hvarea_natveg \
         vm_natforest_reduction pm_max_forest_est; do
  rg -ln "$v" modules/ | grep -v 35_natveg; done
  -> 59_som/static_jan19 + 59_som/cellpool_jan23/not_used.txt ; 10_land ; 73_timber ;
     11_costs ; 32_forestry ; 32_forestry   ==> {10,11,32,59,73}; nothing in 22/28/52/56
python3 audit/tools/compute_module_centrality.py --table
  -> | 3 | 35_natveg | 5 | 18 | +13 | 10 |     (Owns = 5)
# independent re-derivation from depth_rolemap.json
  -> Owns-out : ['10','11','32','59','73'] 5
```
Positive control for the 22/28/52/56 absence: the same `rg -ln` pattern *does* return `32_forestry` for `pm_max_forest_est` and `59_som` for `vm_land_other`, so the search works in those trees.

**confirmed**: true

**proposed_fix**: Replace line 972 with:
> "**Provides To** (modules reading a variable M35 *declares* — the `Owns` set, 5): Module 10 (Land — `vm_landdiff_natveg`), Module 11 (Costs — `vm_cost_hvarea_natveg`), Module 32 (Forestry — `pm_max_forest_est`, `vm_natforest_reduction`), Module 59 (SOM — `vm_land_other`, **non-default `static_jan19` only**; `cellpool_jan23` lists it in `not_used.txt`), Module 73 (Timber — `vm_prod_natveg`). Modules 22, 28, 52 and 56 consume **no** M35-declared variable; they appear in the wider `Reaches`-18 blast radius only because M35 writes slices of variables it does not own (`vm_land`, `vm_carbon_stock`, `vm_bv`, `pm_land_conservation`, `vm_lu_transitions`)."

---

## BUG-4 — Minor — `set_membership`

**doc_line**: `module_35.md:974`

**claim_in_doc**:
> "**Depends On**: Module 10 (Land ...), Module 22 (Conservation ...), Module 28 (Age Class ...), Module 32 (Forestry - land competition), Module 44 (Biodiversity ...), **plus 2 others**"

**reality_in_code**: 5 named + "2 others" = **7**, which contradicts the doc's own verified metric two lines above (`module_35.md:963`: "depends on 10") and the persisted artifact. The code-derived DependsOn3 set is **{10, 14, 22, 28, 29, 31, 32, 34, 44, 52}** (10). Under the narrower DependsOn2 (declaring module only) it is {10, 14, 22, 28, 44, 52} (6). **Module 14 and Module 52 are in both sets and are named in neither** — yet they are the two heaviest M35 inputs (`im_growing_stock` / `im_growing_stock_ysf`; all four carbon-density parameters), and the doc's own §10.2 documents both at length (`module_35.md:927-935`).

**file_evidence**: `modules/35_natveg/pot_forest_may24/equations.gms:147,156,165-166` (M14 inputs); `modules/35_natveg/pot_forest_may24/presolve.gms:117,240,242,248-252` (M52 inputs)

**verify_cmd**:
```
python3 -c "<re-derive DependsOn3 from audit/integrated/depth_rolemap.json>"
  -> DependsOn3 (reverse of Reaches): ['10','14','22','28','29','31','32','34','44','52'] 10
  -> DependsOn2 (reverse of Owns)   : ['10','14','22','28','44','52'] 6
python3 audit/tools/compute_module_centrality.py --table
  -> | 3 | 35_natveg | 5 | 18 | +13 | 10 |     (Depends On = 10)
```

**confirmed**: true

**proposed_fix**: Replace with the full code-derived list: "**Depends On** (10, = DependsOn3): Module 10 (Land), Module 14 (Yields — `im_growing_stock`, `im_growing_stock_ysf`), Module 22 (Conservation), Module 28 (Age Class), Module 29 (Cropland), Module 31 (Pasture), Module 32 (Forestry), Module 34 (Urban), Module 44 (Biodiversity), Module 52 (Carbon — all age-class carbon densities). Modules 29/31/32/34 enter because they co-write `vm_land`/`pcm_land`, which M35 reads."

---

## BUG-5 — Minor — `set_membership`

**doc_line**: `module_35.md:931`

**claim_in_doc**: "- `fm_carbon_density(t,j,land,ag_pools)` - Primary forest carbon density"

**reality_in_code**: `table fm_carbon_density(t_all,j,land,c_pools)` — `modules/52_carbon/normal_dec17/input.gms:16`. The pool dimension is `c_pools` (`/vegc,litc,soilc/`, `core/sets.gms:324-325`), **not** `ag_pools` (`ag_pools(c_pools) Above ground carbon pools`, a strict subset declared at `modules/56_ghg_policy/price_aug22/sets.gms:209`). The doc's signature silently drops `soilc` from a parameter that demonstrably carries it (`modules/52_carbon/normal_dec17/input.gms:35` writes `fm_carbon_density(t_all,j,"urban","soilc")`; M59 reads the `soilc` slice at `modules/59_som/static_jan19/equations.gms:23-24`). `ag_pools` is the slice the `m_carbon_stock` macro takes, not the parameter's own dimension.

**file_evidence**: `modules/52_carbon/normal_dec17/input.gms:16`; `modules/56_ghg_policy/price_aug22/sets.gms:209`; `core/sets.gms:324`

**verify_cmd**:
```
rg -n 'fm_carbon_density\(' modules/52_carbon/normal_dec17/input.gms
  -> 16:table fm_carbon_density(t_all,j,land,c_pools) LPJmL carbon density ... (tC per ha)
rg -n 'ag_pools' modules/*/*/sets.gms
  -> modules/56_ghg_policy/price_aug22/sets.gms:209:   ag_pools(c_pools) Above ground carbon pools
```

**confirmed**: true

**proposed_fix**: `fm_carbon_density(t_all,j,land,c_pools)` — LPJmL carbon density for all pools; `q35_carbon_primforest` reads only the `ag_pools` (above-ground) slice via the `m_carbon_stock` macro.

---

## BUG-6 — Minor — `set_membership`

**doc_line**: `module_35.md:938`

**claim_in_doc**: "- `fm_bii_coeff(bii_class,potnatveg)` - Biodiversity intactness coefficients"

**reality_in_code**: The set is `bii_class44`, not `bii_class`. Declaration: `table fm_bii_coeff(bii_class44,potnatveg)` at `modules/44_biodiversity/bv_btc_mar21/input.gms:15` (and `bii_target/input.gms:17`); the set itself is `bii_class44 bii coefficent land cover classes` at `modules/44_biodiversity/bv_btc_mar21/sets.gms:13`. No set named `bii_class` exists anywhere in `modules/` or `core/`. (The doc uses the real subset `bii_class_secd(bii_class44)` correctly in §6.4.)

**file_evidence**: `modules/44_biodiversity/bv_btc_mar21/input.gms:15`; `modules/44_biodiversity/bv_btc_mar21/sets.gms:13`

**verify_cmd**:
```
rg -n 'fm_bii_coeff' modules/44_biodiversity/*/input.gms
  -> bii_target/input.gms:17 + bv_btc_mar21/input.gms:15 : table fm_bii_coeff(bii_class44,potnatveg)
rg -n '\bbii_class\b' modules/ core/          -> (no matches; exit 1)
rg -n 'bii_class44' modules/44_biodiversity/bv_btc_mar21/sets.gms   # positive control
  -> 13:  bii_class44 bii coefficent land cover classes
```

**confirmed**: true

**proposed_fix**: `fm_bii_coeff(bii_class44,potnatveg)`.

---

## BUG-7 — Minor — `mechanism`

**doc_line**: `module_35.md:781`

**claim_in_doc**: "Module 22's `pm_land_conservation` binds Module 35 through (at least) four distinct **`vm_land.lo`** mechanisms, not a single blanket floor"

**reality_in_code**: Only three of the four listed mechanisms act on `vm_land.lo`. Item (2) — the per-age-class secondary-forest floor — sets **`v35_secdforest.lo`**, a module-internal variable, not `vm_land.lo`: `v35_secdforest.lo(j,ac_sub) = max(...)` at `modules/35_natveg/pot_forest_may24/presolve.gms:177` and `:179`. The doc's own §8.3 quotes this correctly, so the umbrella sentence contradicts its own sub-item.

**file_evidence**: `modules/35_natveg/pot_forest_may24/presolve.gms:162` (`vm_land.lo`, primforest), `:177,179` (`v35_secdforest.lo`), `:201` (`vm_land.lo`, secdforest), `:231` (`vm_land.lo`, other)

**verify_cmd**:
```
rg -n 'vm_land\.lo|v35_secdforest\.lo' modules/35_natveg/pot_forest_may24/presolve.gms
  -> bound-SETTING: 157,159,162 vm_land.lo(j,"primforest") ; 168,177,179 v35_secdforest.lo ;
     201 vm_land.lo(j,"secdforest") ; 231 vm_land.lo(j,"other")
  -> bound-READING (not mechanisms): 279,280 inside the s35_hvarea=1 branch
```

**confirmed**: true

**proposed_fix**: "... binds Module 35 through (at least) four distinct lower-bound mechanisms — three on `vm_land.lo` (`presolve.gms:162, 201, 231`) and one on the module-internal `v35_secdforest.lo` (`presolve.gms:177,179`) — not a single blanket floor."

---

## BUG-8 — Minor — `set_membership`

**doc_line**: `module_35.md:1181`

**claim_in_doc**: "**Dependencies**: VERY HIGH (8 modules) - **HIGH modification risk**"

**reality_in_code**: `8` matches none of the code-derived dependency counts. DependsOn3 = **10** (which the doc itself states at `:963` and which the persisted artifact confirms); DependsOn2 = 6. The doc now carries four mutually inconsistent numbers for the same quantity: 10 (`:963`), 7 (`:974`), 8 (`:1181`), 5 (`§10.2` enumeration, `:918-938`). Same root defect as BUG-4.

**file_evidence**: `audit/tools/compute_module_centrality.py` output row for `35_natveg` (Depends On = 10)

**verify_cmd**:
```
python3 audit/tools/compute_module_centrality.py --table
  -> | 3 | 35_natveg | 5 | 18 | +13 | 10 |
```

**confirmed**: true

**proposed_fix**: "**Dependencies**: VERY HIGH (depends on 10 modules; `Reaches` 18) — **HIGH modification risk**", and align `:974` and the `§10.2` enumeration to the same 10-member set (BUG-4).

---

## BUG-9 — Informational — `other`

**doc_line**: `module_35.md:62`

**claim_in_doc**: "3. Implements **4** disturbance modes (shifting agriculture, wildfire, generic shocks)"

**reality_in_code**: `s35_forest_damage` takes 5 values (0-4), which is what the doc's own Quick Reference says at `:18` ("**5 disturbance modes** (`s35_forest_damage` = 0-4)") and what §4 documents in five sub-sections. Four of the five *produce* damage (`presolve.gms:13-33` has if-blocks for 1, 2, 3, 4; mode 0 is the no-op). The two lines read as a contradiction.

**file_evidence**: `modules/35_natveg/pot_forest_may24/presolve.gms:13,19,24,30`; `modules/35_natveg/pot_forest_may24/input.gms:27`

**verify_cmd**:
```
rg -n 'if\(s35_forest_damage' modules/35_natveg/pot_forest_may24/presolve.gms
  -> 13: =1 ; 19: =2 ; 24: =3 ; 30: =4      (mode 0 = no if-block, i.e. no damage)
```

**confirmed**: true

**proposed_fix**: "3. Implements 5 disturbance modes (`s35_forest_damage` = 0-4; 4 of them apply damage: shifting agriculture, faded shifting agriculture, combined with wildfire, generic shocks)".

---

## BUG-10 — Informational — `other`

**doc_line**: `module_35.md:946`

**claim_in_doc**: "`vm_land_other(j,**othertype**,ac)`"

**reality_in_code**: The set is `othertype35` (`modules/35_natveg/pot_forest_may24/sets.gms:23-24`); the declaration is `vm_land_other(j,othertype35,ac)` (`declarations.gms:78`). The doc uses `othertype35` correctly everywhere else, including its own interface table at `:1215`.

**file_evidence**: `modules/35_natveg/pot_forest_may24/declarations.gms:78`; `modules/35_natveg/pot_forest_may24/sets.gms:23-24`

**verify_cmd**: `rg -n 'othertype35' modules/35_natveg/pot_forest_may24/sets.gms` → `23:  othertype35 Other land types` / `24:  / othernat, youngsecdf /`

**confirmed**: true

**proposed_fix**: `vm_land_other(j,othertype35,ac)`.

---

## Deferred (not bugs — flagged, not edited)

1. `module_35.md:900` "**To Module 10 (Land)**: `vm_land(j,land_natveg)`". M35 defines only the `"secdforest"` and `"other"` slices with equations (`equations.gms:11,13`); `"primforest"` it controls purely through bounds/level (`presolve.gms:40,157,159,162,163`). Whether bound-setting counts as "populating" for the purposes of a Provides-To line is a convention question this doc does not settle; §2.1 already explains the primforest bound mechanism correctly. Not flagged.
2. Doc-wide use of `(t,...)` where several parameters are declared over `t_all` (`pm_carbon_density_secdforest_ac`, `pm_carbon_density_secdforest_ac_uncalib`, `pm_carbon_density_other_ac`, `fm_carbon_density`, `f35_min_land_stock`). This looks like an established corpus-wide shorthand rather than a module_35-specific defect; would need a corpus-level ruling before mass-editing.
3. `module_35.md:982,994` — "3+ circular dependency cycles" and "MOST COMPLEX FEEDBACK LOOP in MAgPIE (5-module Forest-Carbon-Price cycle via Module 32)". No persisted artifact found for the cycle enumeration; `cross_module/circular_dependency_resolution.md` is cited but was outside this audit's scope. Note that BUG-2 changes the shape of Cycle 3, so the cycle inventory should be re-derived when that fix lands.
4. `module_35.md:518` — the regional direction of the pre-`6b00f9dea` youngsecdf yield bias. The doc already labels this as not re-verified by a run and tells the reader to check their own GDX; the premises (shared asymptote; `k` calibrated in both directions; `s52_k_high_secdf` comment "in most regions") all check out in code, but the regional sign claim needs a GDX, which this audit did not have.
5. `module_35.md:20` writes harvest costs with a bare `$` in the Quick Reference; §7.1 correctly gives USD17MER. Style, not a code discrepancy.
6. `modules/14_yields/dynRegPastrTau_apr26` is a second realization carrying `im_growing_stock_ysf` (`declarations.gms:18`, `presolve.gms:64`). The doc correctly cites the default `managementcalib_aug19`; whether the alternative deserves a mention is an editorial call, not an error.
