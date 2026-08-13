# R61 depth audit — `modules/module_35.md` — lens: `consumer_read`

**Ground truth**: MAgPIE `develop` read-only worktree (HEAD `2c02843ec`, "Merge pull request #919 from alexkoberle/dyn_reg_tau").
**Default realization confirmed**: `natveg = pot_forest_may24` (`config/default.cfg:1156`). Doc leads with it correctly.
**Claims verified**: ~124 (32 equation names + line citations, 9 file sizes, 11 scalar/global
defaults, ~25 presolve/preloop/postsolve/realization citations, ~18 producer/consumer grep
probes, 6 set definitions, 2 macros, 4 commit hashes, 10 realization names, 5 centrality
metrics re-derived from `audit/tools/compute_module_centrality.py`).

**Findings**: 11 (3 Major, 7 Minor, 1 Informational). All confirmed against code; two
initially-parked leads were priced and resolved rather than deferred (see Deferred §1, §3).

---

## Method notes (lens: consumer_read)

Entered from the consumer side for every M35-declared interface object
(`vm_land_other`, `vm_landdiff_natveg`, `vm_prod_natveg`, `vm_cost_hvarea_natveg`,
`vm_natforest_reduction`, `pm_max_forest_est`) with a whole-tree grep of both `NAME(`
and `NAME.` forms, then confirmed each hit at the consuming file.
`audit/integrated/depth_rolemap.json` was consulted first for every attribution claim.

**One map/grep disagreement, resolved in the doc's favour**: my first pass grepped
`vm_landdiff_natveg[(.]` and found no non-M35 hits, contradicting the role map's
`read_by: ["10","35"]`. Re-grepping the bare token (it is a scalar, never indexed) found
`modules/10_land/landmatrix_dec18/equations.gms:53` inside `q10_landdiff`. The map was
right; my regex was the false negative. Recorded because the same regex shape would
produce a phantom "zero consumers" finding on any scalar interface variable.

**Doc claims that survived adversarial checking** (worth recording — these are the
highest-risk class and they are correct):
- Line 25 "Modules 22, 28, 52, 56 do NOT directly consume any M35 interface variable" —
  **confirmed** by per-directory grep of all six names + `v35_` across
  `modules/22_land_conservation/`, `modules/28_ageclass/`, `modules/52_carbon/`,
  `modules/56_ghg_policy/` (all empty; positive control: `vm_land` appears 3× in
  `modules/22_land_conservation/area_based_apr22/presolve_ini.gms`).
- Line 25 "59 (SOM — only in the non-default `static_jan19` realization, via
  `vm_land_other`; the default `cellpool_jan23` consumes no M35 interface variable)" —
  **confirmed**: only hits are `modules/59_som/static_jan19/equations.gms:23-24`;
  `cellpool_jan23` has none (positive control: `vm_land` present there at
  `equations.gms:33`). Default is `cellpool_jan23` (`config/default.cfg:1937`).
- Line 935 "`im_growing_stock_ysf` … M35 is its sole consumer in the model" —
  **confirmed**: the only non-Module-14 reference in the tree is
  `modules/35_natveg/pot_forest_may24/equations.gms:166`.
- Line 411 `vm_lu_transitions` consumer list (M29 `detail_apr24/equations.gms:60`,
  `simple_apr24/equations.gms:49`; M59 `cellpool_jan23/equations.gms:51`, `:73`) —
  **all four citations exact**, and the set is complete.
- Lines 126–127 `pm_carbon_density_secdforest_ac` / `_uncalib` consumer lists — **all
  seven file:line citations exact**, module-level sets complete (the extra
  `14_yields/dynRegPastrTau_apr26` hits are a non-default realization of the same module 14).
- Line 665 `vm_natforest_reduction` → `modules/32_forestry/dynamic_may24/equations.gms:80`
  (`q32_ndc_aff_limit`, `sum(ct,p32_aff_pol_timestep(ct,j2)) * vm_natforest_reduction(j2) =e= 0`) — **exact**.
- Line 922 `vm_landexpansion` declared/computed in M10 (`declarations.gms:20`,
  `q10_landexpansion` at `equations.gms:30-33`), read by M35 at `equations.gms:197` and
  `:222`, "M35 does not produce it" — **exact and correct**.
- Line 89 `modules/10_land/landmatrix_dec18/presolve.gms:20-21` (no transition creates
  primforest except the diagonal) — **exact**.
- All 32 equation names and every `equations.gms` line range in §6 — **exact**.
- All nine file sizes (1,165 total), all scalar defaults in §9, all four cited commit
  hashes (`c7731e234`, `2fa7b8bea`, `6b00f9dea`, `0d7ebeb90`) — **exact**.

---

## Bugs

### B1 — Major — `mechanism` — `vm_landdiff_natveg` presented as an active objective-function penalty; it is inert in the default configuration

**Doc** (`module_35.md:679`, §6.9 `q35_landdiff`):
> "This value is passed to Module 10 (land) to minimize land-use pattern oscillations
> between timesteps — the objective function penalizes large `vm_landdiff_natveg` values
> to encourage stability."

**Code**: the first half is right — `q10_landdiff`
(`modules/10_land/landmatrix_dec18/equations.gms:50-54`) sums `vm_landdiff_natveg` into
`vm_landdiff`. The second half is false for a default run:

1. `vm_landdiff` never appears in `modules/11_costs/` — it is **not** a term in `vm_cost_glo`.
2. The only solve that minimizes it is in the **non-default** realization:
   `modules/80_optimization/lp_nlp_apr17/solve.gms:76-77` and `:196-197`.
3. The **default** optimization realization is `nlp_apr17` (`config/default.cfg:2303`),
   whose `solve.gms` contains only `MINIMIZING vm_cost_glo` (lines 34, 36, 70, 71) and
   which explicitly declares the variable unused:
   `modules/80_optimization/nlp_apr17/not_used.txt` → `vm_landdiff,input,questionnaire`.

So in a default run `vm_landdiff_natveg` is a reported diagnostic with no influence on the
solution. (In `lp_nlp_apr17` it is a *lexicographic secondary objective* under
`vm_cost_glo.up = vm_cost_glo.l`, not a penalty term inside the cost objective — so even
there the wording overstates.)

**verify_cmd**
```
rg -nw 'vm_landdiff' <develop>/ modules/ core/
  -> only 10_land (q10_landdiff + postsolve/declarations/scaling) and 80_optimization/lp_nlp_apr17/solve.gms:76,77,196,197
grep -n "solve magpie" <develop>/modules/80_optimization/nlp_apr17/solve.gms
  -> 34,36,70,71 : all "MINIMIZING vm_cost_glo"
grep -n "vm_landdiff" <develop>/modules/80_optimization/nlp_apr17/solve.gms
  -> (no match; positive control: grep -c vm_cost_glo -> 8)
cat <develop>/modules/80_optimization/nlp_apr17/not_used.txt
  -> name,type,reason / vm_landdiff,input,questionnaire
grep -n 'cfg$gms$optimization' <develop>/config/default.cfg
  -> 2303: cfg$gms$optimization <- "nlp_apr17"
```

**Fix**: replace the clause with — "This value is summed into `vm_landdiff` by
`q10_landdiff` (`modules/10_land/landmatrix_dec18/equations.gms:50-54`). ⚠️ Under the
default `optimization = nlp_apr17` (`config/default.cfg:2303`) `vm_landdiff` is **not
optimized and not costed** — `nlp_apr17/not_used.txt` lists it as unused. Only the
non-default `lp_nlp_apr17` realization runs a second solve
(`modules/80_optimization/lp_nlp_apr17/solve.gms:76`) that minimizes `vm_landdiff` subject
to `vm_cost_glo.up = vm_cost_glo.l`, i.e. it picks the least-oscillating solution among
cost-equivalent optima."

---

### B2 — Major — `data_flow_direction` — Cycle 3 asserts a serial 35 → 52 → 56 hand-off; Module 56 reads `vm_carbon_stock` directly, in parallel with Module 52

**Doc** (`module_35.md:991`, "Circular Dependencies", Cycle 3):
> "**Structure**: Module 35 → Module 52 (carbon stocks) → Module 56 (carbon pricing /
> avoided deforestation policy) → **back to Module 35** (deforestation constraints)"

**Code** — both endpoints opened:
- M52 `q52_emis_co2_actual` (`modules/52_carbon/normal_dec17/equations.gms:16-19`) reads
  `vm_carbon_stock(j2,land,c_pools,"actual")` and writes `vm_emissions_reg(i2,emis_oneoff,"co2_c")`.
- M56 `q56_emis_pricing_co2` (`modules/56_ghg_policy/price_aug22/equations.gms:19-22`)
  reads `vm_carbon_stock(j2,land,c_pools,"%c56_carbon_stock_pricing%")` **directly** and
  writes `v56_emis_pricing`. It does **not** consume M52's `vm_emissions_reg` on this path.

For the CO2 / avoided-deforestation channel the doc describes, M52 and M56 are **parallel
readers of the same M35-populated interface variable**, not a chain. (M56 *does* read
`vm_emissions_reg` from M52 — but only for **annual** pollutants, at
`modules/56_ghg_policy/price_aug22/equations.gms:15-17`, which is not the deforestation
channel.) This is the same defect class as R51 / verifiers MANDATE 21.

**verify_cmd**
```
sed -n '16,19p' <develop>/modules/52_carbon/normal_dec17/equations.gms
  -> q52_emis_co2_actual .. vm_emissions_reg(...) =e= sum(..., (pcm_carbon_stock - vm_carbon_stock(...,"actual"))/m_timestep_length)
sed -n '15,22p' <develop>/modules/56_ghg_policy/price_aug22/equations.gms
  -> q56_emis_pricing .. v56_emis_pricing(...) =e= vm_emissions_reg(i2,emis_annual,pollutants)   [annual only]
  -> q56_emis_pricing_co2 .. v56_emis_pricing(...,"co2_c") =e= sum(..., (pcm_carbon_stock - vm_carbon_stock(...,"%c56_carbon_stock_pricing%"))/m_timestep_length)
```

**Fix**: "**Structure**: Module 35 populates the natveg slices of `vm_carbon_stock`
(declared in `56_ghg_policy`). Module 52 (`q52_emis_co2_actual`,
`modules/52_carbon/normal_dec17/equations.gms:16-19`) and Module 56
(`q56_emis_pricing_co2`, `modules/56_ghg_policy/price_aug22/equations.gms:19-22`) read it
**in parallel** — M56 does not receive carbon stocks via M52. The loop closes through the
shared objective (emission costs → `vm_cost_glo`), not through a variable handed back to
M35."

---

### B3 — Major — `attribution_read` — Quick-Reference "Receives from" producer set: phantom Module 32, omits Modules 14 and 52

**Doc** (`module_35.md:26`):
> "- **Receives from**: Modules 10 (land), 22 (conservation), 28 (age_class), 32
> (forestry), 44 (biodiversity)"

**Code**: the complete set of external interface objects M35 references is
`vm_land`, `vm_lu_transitions`, `vm_landexpansion`, `pcm_land`, `fm_luh2_side_layers` (all
declared in `10_land`); `pm_land_conservation` (22); `im_forest_ageclass` (28);
`fm_bii_coeff` (44); `fm_carbon_density`, `pm_carbon_density_secdforest_ac`,
`pm_carbon_density_secdforest_ac_uncalib`, `pm_carbon_density_other_ac` (52);
`im_growing_stock`, `im_growing_stock_ysf` (14).

- **Module 32 is a phantom producer**: M35 references *no* token owned by Module 32.
  The 35↔32 coupling runs the other way — M32 reads M35's `pm_max_forest_est`
  (`modules/32_forestry/dynamic_may24/equations.gms:86`, `presolve.gms:22-23`) and
  constrains `vm_natforest_reduction` (`equations.gms:80`).
- **Modules 14 and 52 are omitted**, although they supply the growing-stock and
  carbon-density parameters that drive `q35_prod_*` and `q35_carbon_*` — and the doc's own
  §10.2 documents them in detail (lines 927–935).

**verify_cmd**
```
rg -o --no-filename '\b(vm_|pm_|im_|fm_|pcm_|sm_)[a-zA-Z0-9_]+' <develop>/modules/35_natveg/pot_forest_may24/*.gms | sort -u
  -> 24 tokens; none owned by 32_forestry
rg -no '\b(i32_|p32_|v32_|s32_|c32_|f32_)[a-zA-Z0-9_]*' <develop>/modules/35_natveg/
  -> (NONE)
rg -n 'vm_landexpansion_forestry|vm_landreduction_forestry|vm_prod_forestry|vm_cost_fore|vm_land_forestry|vm_cdr_aff|pm_land_plantation|vm_landdiff_forestry' <develop>/modules/35_natveg/
  -> (NONE)   [positive control: those names all exist in modules/32_forestry/dynamic_may24/declarations.gms:59-83]
```

**Fix**: "- **Receives from**: Modules 10 (land — `vm_land`, `vm_lu_transitions`,
`vm_landexpansion`, `pcm_land`, `fm_luh2_side_layers`), 14 (yields — `im_growing_stock`,
`im_growing_stock_ysf`), 22 (conservation — `pm_land_conservation`), 28 (age_class —
`im_forest_ageclass`, plus the `ac_est`/`ac_sub` dynamic subsets), 44 (biodiversity —
`fm_bii_coeff`), 52 (carbon — `fm_carbon_density`, `pm_carbon_density_secdforest_ac`(`_uncalib`),
`pm_carbon_density_other_ac`). Module 32 is **not** an upstream producer: M35 reads no
M32-declared object; the coupling runs 35 → 32 (`pm_max_forest_est`,
`vm_natforest_reduction`) plus indirect land competition through `vm_land`."
Apply the same correction to line 974 ("Depends On"), where Module 32 is likewise listed.

---

### B4 — Minor — `attribution_populate` — "M35 writes slices of `vm_landexpansion` and `vm_lu_transitions`" is false (and contradicts line 922); the two variables that actually drive `Reaches 18` are missing from the list

> **Severity note**: downgraded from Major after re-deriving the metric (see below). The
> **numbers** on line 963 are correct and reproducible; only the prose justification is wrong.

**Doc** (`module_35.md:967-968`, the 2026-07-31 centrality-correction note):
> "It writes slices of `vm_land`, `vm_carbon_stock`, `vm_bv`, `vm_landexpansion`
> and `vm_lu_transitions` — none of which it owns"

**Code**: three of the five are genuine writes (`vm_land` via `q35_land_secdforest`/
`q35_land_other`, `vm_carbon_stock` via `q35_carbon_*`, `vm_bv` via `q35_bv_*` — all
LHS of `=e=`, plus `.l/.lo/.up` assignments in presolve). The other two are **reads**:

| ref | role |
|---|---|
| `modules/35_natveg/pot_forest_may24/equations.gms:25,26,31` | `vm_lu_transitions` on the LHS of two `=g=` **constraints** (`q35_secdforest_restoration`, `q35_other_restoration`) — constrains, does not define |
| `modules/35_natveg/pot_forest_may24/presolve.gms:58` | `vm_lu_transitions.l(...)` — solution-level **read** |
| `modules/35_natveg/pot_forest_may24/equations.gms:197` | `vm_landexpansion` on the LHS of a `=l=` **constraint** |
| `modules/35_natveg/pot_forest_may24/equations.gms:222` | `vm_landexpansion` on the **RHS** of `q35_other_regeneration` — read |

The defining equations are M10's: `q10_lu_transitions*`
(`modules/10_land/landmatrix_dec18/equations.gms:20,24`) and `q10_landexpansion` (`:30-33`).
There is no `=e=` LHS, `.fx`, `.l =` or `.lo/.up =` assignment to either variable anywhere
in `modules/35_natveg/`. The claim also contradicts the doc's own line 922 ("M35 does not
produce it", about `vm_landexpansion`). Note the role map's `populated_by` for these two
vars is an LHS-of-equation heuristic and should not be read as "populates".

Conversely, the two variables M35 genuinely **does** assign outside its own namespace are
absent from the list — and they are the ones that carry the metric:
`pcm_land` (`presolve.gms:39`, `:131`, `:137`) and `pm_land_conservation`
(`presolve.gms:149`, `:174`, `:197`, `:198`, `:221`, `:229`). Reconstructing `Reaches` from
the role map, the union of readers over M35's write-set is exactly the 18 modules
`{10, 11, 13, 22, 29, 30, 31, 32, 34, 39, 44, 50, 52, 56, 58, 59, 71, 73}` — and `pcm_land`
is the sole source of M71 (M13 comes from `pcm_land` and `pm_land_conservation`), i.e. the
two omitted variables carry members the listed five do not. By contrast `vm_lu_transitions`'s
readers `{10, 59}` are already covered by other vars, and `vm_landexpansion` contributes
only M39 — so the two wrongly-listed variables account for at most one member of the 18.

**verify_cmd**
```
rg -n 'vm_landexpansion|vm_lu_transitions' <develop>/modules/35_natveg/
  -> equations.gms:25,26,31 (=g= LHS), 197 (=l= LHS), 222 (RHS); presolve.gms:58 (.l read). No assignment.
rg -n 'vm_landexpansion' <develop>/modules/ core/ | grep '=e='
  -> modules/10_land/landmatrix_dec18/equations.gms:31 (q10_landexpansion) only
sed -n '39p;131p;137p;149p' <develop>/modules/35_natveg/pot_forest_may24/presolve.gms
  -> 39:  pcm_land(j,"primforest") = pcm_land(j,"primforest") - p35_disturbance_loss_primf(t,j);
  -> 131: pcm_land(j,"secdforest") = sum(ac, pc35_secdforest(j,ac));
  -> 137: pcm_land(j,"other")      = sum((othertype35,ac), pc35_land_other(j,othertype35,ac));
  -> 149: pm_land_conservation(t,j,land_natveg,"protect")$(... > pcm_land(...)) = pcm_land(j,land_natveg);
python3 audit/tools/compute_module_centrality.py --table
  -> | 3 | **35_natveg** | 5 | 18 | +13 | 10 | Natural vegetation |   (line 963 reproduces exactly)
```

**Fix**: "It writes slices of `vm_land`, `vm_carbon_stock`, `vm_bv`, `pcm_land` and
`pm_land_conservation` — none of which it owns — and 18 modules read those. (It also
*constrains* `vm_landexpansion` and `vm_lu_transitions`, both owned and populated by
Module 10, via `q35_max_forest_establishment` and the two restoration constraints — a
constraint on an inequality's LHS is not a write.)" **Do not change the numbers**: `Owns 5 /
Reaches 18 / gap +13 / depends on 10 / Rank 3` re-derive exactly from
`audit/tools/compute_module_centrality.py --table`.

---

### B5 — Minor — `attribution_read` — line 25's enumeration of "M35 interface variables" contains a phantom (`v35_*`) and omits the real one (`pm_max_forest_est`)

**Doc** (`module_35.md:25`):
> "… direct consumers of M35 interface variables (`vm_land_other`, `vm_prod_natveg`,
> `vm_cost_hvarea_natveg`, `vm_natforest_reduction`, `vm_landdiff_natveg`, `v35_*`) …"

**Code**: no `v35_` token appears anywhere outside `modules/35_natveg/` — by MAgPIE
convention `v{N}_` is module-local and cannot be an interface. Meanwhile
`pm_max_forest_est` — declared in
`modules/35_natveg/pot_forest_may24/declarations.gms:27` and read by Module 32 at
`modules/32_forestry/dynamic_may24/equations.gms:86` and `presolve.gms:22-23` — is missing
from the list, even though the doc's own §10.1 (line 916) and Interface Variables table
(line 1220) both include it. The **module set** {10, 11, 32, 59, 73} is unaffected and correct.

**verify_cmd**
```
rg -n 'v35_' <develop>/modules/ core/ | grep -v '^modules/35_natveg/'
  -> (NONE)   [positive control: rg -c 'v35_' modules/35_natveg/pot_forest_may24/equations.gms -> 34]
rg -n 'pm_max_forest_est' <develop>/modules/ core/ | grep -v '^modules/35_natveg/'
  -> modules/32_forestry/dynamic_may24/equations.gms:86, presolve.gms:22, presolve.gms:23
```

**Fix**: replace `` `v35_*` `` with `` `pm_max_forest_est` `` in the parenthetical.

---

### B6 — Minor — `attribution_read` — §10.2 "Receives From" omits Module 28 entirely, and omits three of the five Module-10 inputs

**Doc** (`module_35.md:918` §10.2, sub-heading `module_35.md:920`): the section has entries
for Modules 10, 22, 52, 14, 44 — **no Module 28 entry** — and the Module 10 entry lists
only `vm_lu_transitions` and `vm_landexpansion`.

**Code**: `im_forest_ageclass` (declared in `28_ageclass`, populated at
`modules/28_ageclass/oct24/preloop.gms`) is read at
`modules/35_natveg/pot_forest_may24/preloop.gms:20` — it is the GFAD age-class
initialisation the doc itself describes in §12.6. Module 28 also populates the dynamic
subsets `ac_est`/`ac_sub` (`modules/28_ageclass/oct24/presolve.gms:9-13`) on which most of
M35's presolve and every `ac_sub`-indexed equation depend — the doc states this at line 133
but §10.2 never records the dependency. From Module 10, M35 additionally reads `vm_land`,
`pcm_land` (throughout presolve) and `fm_luh2_side_layers` (`equations.gms:61,66,71`).

**verify_cmd**
```
rg -n 'im_forest_ageclass' <develop>/modules/35_natveg/
  -> pot_forest_may24/preloop.gms:20
rg -n 'ac_est\(ac\)|ac_sub\(ac\)' <develop>/modules/28_ageclass/oct24/presolve.gms
  -> 9,10 (ac_est), 12,13 (ac_sub)
grep -n "From Module" <target doc>  -> 920,924,927,933,937  (no Module 28)
```

**Fix**: add "**From Module 28 (Age Class)**: `im_forest_ageclass(j,ac)` — GFAD forest
area by 5-year age class, read at `preloop.gms:20` for `s35_secdf_distribution = 2`
(default); plus the dynamic subsets `ac_est`/`ac_sub`
(`modules/28_ageclass/oct24/presolve.gms:9-13`)." Extend the Module 10 entry with
`vm_land`, `pcm_land`, `fm_luh2_side_layers`.

---

### B7 — Minor — `attribution_read` — §10.1 routes `vm_carbon_stock` to Module 52 only; Module 56 reads the same M35-populated slices

**Doc** (`module_35.md:903-904`):
> "**To Module 52 (Carbon)**: `vm_carbon_stock(j,land_natveg,ag_pools,stockType)` - Carbon stocks"

**Code**: `vm_carbon_stock` is declared in `56_ghg_policy`
(`modules/56_ghg_policy/price_aug22/declarations.gms:34`). Its equation-level readers are
Module 52 (`normal_dec17/equations.gms:19`) **and** Module 56
(`price_aug22/equations.gms:22`); Module 56 and Module 59 additionally read `.l` in
postsolve/preloop. Naming only M52 understates the blast radius of a change to M35's
carbon-stock equations, and is the doc-level root of B2.

**verify_cmd**
```
rg -n 'vm_carbon_stock' <develop>/modules/52_carbon/ modules/56_ghg_policy/ modules/59_som/
  -> 52 reads at normal_dec17/equations.gms:19 ; 56 reads at price_aug22/equations.gms:22
     (+ 56/price_aug22/postsolve.gms:8,11,25,39,53 and preloop.gms:11 .l ; 59 populates the "soilc" slice)
```

**Fix**: "**To Modules 52 (Carbon) and 56 (GHG policy)**: `vm_carbon_stock(j,land_natveg,ag_pools,stockType)`
— declared in `56_ghg_policy`, populated by M35 for the natveg slices, read **independently**
by `q52_emis_co2_actual` and `q56_emis_pricing_co2`."

---

### B8 — Minor — `other` — §8.1 calls all four conservation floors `vm_land.lo` mechanisms; one of them is a `v35_secdforest.lo` bound

**Doc** (`module_35.md:781`):
> "Module 22's `pm_land_conservation` binds Module 35 through (at least) four distinct
> `vm_land.lo` mechanisms, not a single blanket floor:"

**Code**: items 1, 3, 4 are `vm_land.lo` (`presolve.gms:162`, `:201`, `:231`). Item 2 —
which the doc itself quotes correctly two paragraphs later — is a bound on a
**module-local** variable: `v35_secdforest.lo(j,ac_sub)` (`presolve.gms:177` and `:179`).
The `vm_` vs `v35_` distinction is a semantic-scope difference (interface vs internal).

**verify_cmd**
```
sed -n '160,180p' <develop>/modules/35_natveg/pot_forest_may24/presolve.gms
  -> 162: vm_land.lo(j,"primforest")$... ; 177/179: v35_secdforest.lo(j,ac_sub) = max(...)
sed -n '199,232p' ... -> 201: vm_land.lo(j,"secdforest") ; 231: vm_land.lo(j,"other")
```

**Fix**: "… through four distinct lower-bound mechanisms — three on `vm_land.lo`
(`presolve.gms:162`, `:201`, `:231`) and one on the module-local `v35_secdforest.lo`
(`presolve.gms:177/179`) — not a single blanket floor:"

---

### B9 — Minor — `set_membership` — `fm_bii_coeff(bii_class,potnatveg)`: no set named `bii_class` exists

**Doc** (`module_35.md:938`):
> "- `fm_bii_coeff(bii_class,potnatveg)` - Biodiversity intactness coefficients"

**Code**: declared as `fm_bii_coeff(bii_class44,potnatveg)`
(`modules/44_biodiversity/bii_target/input.gms:17`; same in the non-default
`bv_btc_mar21/input.gms:15`). The sets are `bii_class44` and its subset
`bii_class_secd(bii_class44)` (`modules/44_biodiversity/bii_target/sets.gms:13,16`). M35's
equations index it with `bii_class_secd` and the literal `"primary"`. There is no bare
`bii_class` set anywhere.

**verify_cmd**
```
rg -nw 'bii_class' <develop>/core/sets.gms <develop>/modules/*/*/sets.gms
  -> (no bare bii_class set)
rg -n 'bii_class' <develop>/modules/44_biodiversity/bii_target/sets.gms
  -> 13: bii_class44 ; 16: bii_class_secd(bii_class44) ; 19: ac_to_bii_class_secd(ac,bii_class_secd)
```

**Fix**: `` `fm_bii_coeff(bii_class44,potnatveg)` — BII coefficients; M35 indexes the
`bii_class_secd(bii_class44)` subset via `ac_to_bii_class_secd`, plus the literal `"primary"` class. ``

---

### B10 — Minor — `formula` — "calibrated-vs-uncalibrated reduces to the growth-rate parameter `k`": the two curves also differ in `m`

**Doc** (`module_35.md:518`):
> "Both curves share an asymptote, so calibrated-vs-uncalibrated reduces to the growth-rate
> parameter `k` …"

**Code**: with `m_growth_vegc(S,A,k,m,ac) = S + (A-S)*(1-exp(-k*ac*5))**m` (`core/macros.gms:18`)
and `pc52_carbon_density_start(...,"vegc") = 0` (`modules/52_carbon/normal_dec17/start.gms:9`):
- uncalibrated (`start.gms:28`): `A * (1-exp(-k_cell*5*ac))**m_cell`, where **both** `k` and
  `m` are cell-level climate-class-weighted (`sum(clcl, pm_climate_class(j,clcl)*f52_growth_par(clcl,·,"natveg"))`);
- calibrated (`preloop.gms:71-73`): `A * (1-exp(-k_calib_reg*5*ac))**m_avg_reg`, where
  `m_avg_reg = i52_m_avg_natveg(i)` is a **region average** (`preloop.gms:29`).

The shared-asymptote claim is correct (both → `A`), but the two curves differ in the
exponent `m` as well as in `k`, so they can differ even where `k_calib == k_cell`. The
paragraph's conclusion ("the bias does not point the same way everywhere") is unaffected.

**verify_cmd**
```
rg -n 'm_growth_vegc' <develop>/core/macros.gms
  -> 18: $macro m_growth_vegc(S,A,k,m,ac) S + (A-S)*(1-exp(-k*(ac*5)))**m;
sed -n '9p;28p' <develop>/modules/52_carbon/normal_dec17/start.gms
  -> 9: pc52_carbon_density_start(t_all,j,"vegc") = 0;
  -> 28: ... m_growth_vegc(..., sum(clcl,pm_climate_class*f52_growth_par(clcl,"k","natveg")), sum(clcl,...*"m"...), ord(ac)-1)
sed -n '29p;71,73p' <develop>/modules/52_carbon/normal_dec17/preloop.gms
  -> 29: i52_m_avg_natveg(i) = ... / sum(cell(i,j),1)   [region average m]
  -> 71-73: pm_carbon_density_secdforest_ac(...) = fm_carbon_density * (1-exp(-k_calib*(ord(ac)-1)*5))**i52_m_avg_natveg
```

**Fix**: "Both curves share the same asymptote `fm_carbon_density(...,"secdforest","vegc")`,
so the difference is confined to the shape parameters: the calibration replaces the
cell-level climate-weighted `k` with a region-calibrated `k` and the cell-level `m` with the
region average `i52_m_avg_natveg` (`modules/52_carbon/normal_dec17/preloop.gms:29,71-73`)."

---

### B11 — Informational — `set_membership` — `vm_land_other(j,othertype,ac)`: the set is `othertype35`

**Doc** (`module_35.md:946`): "`vm_land_other(j,othertype,ac)`".
**Code**: `vm_land_other(j,othertype35,ac)`
(`modules/35_natveg/pot_forest_may24/declarations.gms:78`); the set is `othertype35`
(`sets.gms:23-24`, members `othernat`, `youngsecdf`). The doc uses `othertype35` correctly
in ~15 other places, so this is a single-instance typo.

**verify_cmd**
```
rg -nw 'othertype' <develop>/modules/35_natveg/ -> (no such set; only othertype35 / othertype35,ac)
sed -n '78p' <develop>/modules/35_natveg/pot_forest_may24/declarations.gms
  -> vm_land_other(j,othertype35,ac)   Detailed stock of other land (mio. ha)
```
**Fix**: `othertype` → `othertype35`.

---

## Deferred (not verifiable / not re-derived here — no edit proposed)

1. ~~`Owns 5 / Reaches 18 (gap +13) / depends on 10`~~ — **RESOLVED, not a bug.** The
   persisted artifact is `audit/tools/compute_module_centrality.py`;
   `--table` prints `| 3 | **35_natveg** | 5 | 18 | +13 | 10 | Natural vegetation |`,
   reproducing line 963 exactly. Note the tool's `Owns` = readers of vars the module
   *declares* = `{10, 11, 32, 59, 73}` = 5, which matches my independent grep-derived set
   in line 25 — so `Owns` counts downstream *modules*, not declared objects (M35 declares
   6). `Depends On` there is `D3 in` (reverse of `Reaches`), a different notion from the
   read-side producer count of 6 in B3; the two are not in conflict. Only the *prose* at
   lines 967-968 needs fixing (B4).
2. **`fm_bii_coeff("primary",potnatveg) = 1.0` (`module_35.md:475`)** — **confirmed
   unverifiable here**: `git check-ignore -v` returns
   `.gitignore:7:*.cs*  modules/44_biodiversity/input/f44_bii_coeff.cs3`, and the
   `modules/44_biodiversity/input/` directory does not exist in the worktree (regenerated
   at run start). Value not checked either way — no edit proposed.
3. **PR #869 rename history (`module_35.md:520`, `pm_timber_yield` → `im_growing_stock`,
   flux → stock)** — present-tense parts **confirmed**: the current name is
   `im_growing_stock`, owner is Module 14
   (`modules/14_yields/managementcalib_aug19/declarations.gms:17`), `pm_timber_yield` is
   absent tree-wide, and all three `q35_prod_*` equations divide by
   `m_timestep_length_forestry` to recover an annual flux (`equations.gms:147`, `:156`,
   `:167`), consistent with a stock semantic. The historical claim itself
   (`git log -S pm_timber_yield` surfaces `75d7ee167`, whose message says "pm_timber_yield
   now in true tDM/ha") was not walked to the specific rename commit — the doc's PR number
   is unverified, but nothing in the current tree contradicts it.
4. **"FRA 2025" attribution (`module_35.md:305`)** — `f52_fra_nrf_gs` is an input `.cs4`;
   the calibration loop uses `fm_carbon_density("y2025",...)`. The vintage label is plausible
   but the source file is not readable here.
5. **§12.6's claim that the stale `@limitations` comment is stale** — the comment text at
   `modules/35_natveg/pot_forest_may24/realization.gms:30-34` and the default
   `s35_secdf_distribution = 2` (`input.gms:26`) are both confirmed; whether the upstream
   maintainers regard the comment as stale is a judgment, not a code fact.
