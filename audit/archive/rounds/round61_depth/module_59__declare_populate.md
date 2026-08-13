# R61 depth audit — `modules/module_59.md` — lens: `declare_populate`

**Target doc**: `modules/module_59.md` (1109 lines)
**Ground truth**: MAgPIE `develop` read-only worktree, HEAD `2c02843ec` ("Merge pull request #919 from alexkoberle/dyn_reg_tau")
**Default realization** (verified `config/default.cfg:1937`): `cfg$gms$som <- "cellpool_jan23"`
**Role-map cross-check**: `audit/integrated/depth_rolemap.json` consulted first for every `vm_`/`pm_`/`fm_`/`pcm_` attribution claim, then confirmed by both-endpoints grep in code.

**Claims verified**: 118 load-bearing, code-checkable claims (all file:line citations in §§1-17 + the Interface/Dependency blocks; all 8 equation bodies; all 7 scalar defaults; all realization names; all producer/consumer attributions).
**Bugs found**: 15 (1 Critical, 3 Major, 8 Minor, 3 Informational). All confirmed with reproducible commands.

Overall the doc is unusually accurate on equation bodies and on `preloop`/`presolve`/`postsolve` line citations — every one of the ~35 `equations.gms` / `preloop.gms` / `presolve.gms` citations I checked is exact in current develop. The defect cluster is concentrated in **§9 "Module Interfaces"**, which was left behind when R58 corrected the dependency sets elsewhere in the same file.

---

## Verified-correct highlights (no action needed)

Recorded so a future auditor does not re-litigate these:

- All 8 equation bodies (`§3.1`-`§3.8`) reproduce `modules/59_som/cellpool_jan23/equations.gms:20-27, 31-34, 46-52, 61-64, 69-75, 81-84, 88-91, 98-101` verbatim, and every one of those line ranges is exact in current develop.
- `vm_cost_scm` → M11 (`modules/11_costs/default/equations.gms:37`), `vm_nr_som_fertilizer` → M50 (`modules/50_nr_soil_budget/macceff_aug22/equations.gms:30` — the doc's cited line is exact), `vm_nr_som` → M51 (`modules/51_nitrogen/rescaled_jan21/equations.gms:58`). Consumer sets are complete: role map + grep agree these three variables have exactly one external consumer each.
- **`soilc` slice ownership is exclusive to M59** — 38 `vm_carbon_stock` references exist outside `modules/59_som/`, none of them touch the `"soilc"` slice. The doc's "M59 owns only the `soilc` slice; other modules populate the other carbon pools" (`module_59.md:1070-1071`) is correct in both directions.
- `vm_carbon_stock` declared in M56 at `modules/56_ghg_policy/price_aug22/declarations.gms:34` — exact.
- `pcm_carbon_stock` carry-forward (`§3.4`) is exact: `cellpool_jan23/postsolve.gms:13` and `static_jan19/postsolve.gms:9`; init split `cellpool_jan23/preloop.gms:30-35` + `static_jan19/preloop.gms:11-12` vs M56's `price_aug22/preloop.gms:10-11` / `postsolve.gms:8`. The cited `q56_emis_pricing_co2` line `price_aug22/equations.gms:19` is the exact equation-header line.
- Bug-fix provenance claim verified: commit `931db85c4`, 2026-06-25, "59_som: carry soil pcm_carbon_stock forward each timestep", touching exactly the two `postsolve.gms` files + CHANGELOG.
- `pm_climate_class` declared `modules/45_climate/static/input.gms:10` (a `table`) and read at exactly 4 sites `cellpool_jan23/preloop.gms:16,61,74,89` — the doc's count and all four line numbers are exact.
- **"cellpool_jan23 does not read any M35 variable"** — confirmed, and independently corroborated by the realization's own `modules/59_som/cellpool_jan23/not_used.txt` (`vm_land_other,input,not needed`). The `static_jan19` counter-example at `static_jan19/equations.gms:23-24` is exact, and the set members `"othernat"` / `"youngsecdf"` are the real labels.
- All 7 scalar defaults exact (`input.gms:9,11,12,13,14,15` and `config/default.cfg:1951,1956,1978,1979,1982,1985,1994`): `s59_nitrogen_uptake=0.2`, `s59_scm_target=0`, `s59_scm_target_noselect=0`, `s59_scm_scenario_start=2025`, `s59_scm_scenario_target=2050`, `s59_cost_scm_recur=65`, `s59_fader_functional_form=1`. The **capability-vs-default** caveat at `module_59.md:60-67` (SCM identically zero at defaults) is correct.
- Only two realizations exist (`modules/59_som/module.gms:20-21`); `static_jan19` really is IPCC 2006 with instantaneous dynamics (`static_jan19/realization.gms:8-16`).
- M58 (peatland) really has **no** interaction with M59 — grep over `modules/58_peatland/` for `vm_nr_som|vm_cost_scm|v59_|i59_|p59_` returns nothing, with a positive control (`vm_land` matches in `modules/58_peatland/v2/equations.gms`) proving the search works in that directory.
- Climate sets (`sets.gms:10-11, 19-20, 22-23, 27-60`) and the boreal-unused claim are correct: `clcl_climate59` maps only into the 4-member `climate59`, so the two boreal members of `climate59_2019` are loaded but never selected.

---

## Bugs

### B1 — Critical — `attribution_read` — §9.2 "Receives From (Inputs)" omits M45 and M52

**Doc** `module_59.md:575-596`. The section enumerates inputs as: M10 (`vm_land`), M10 (`vm_lu_transitions`), M10 (`vm_landexpansion`), M30 (`vm_area`), M29 (`vm_fallow`, `vm_treecover`). **M45 (`pm_climate_class`) and M52 (`fm_carbon_density`) are absent.**

This is precisely the omission the doc's own R58 note (`module_59.md:1052-1056`) calls out and grades **Critical** by the R20 anchor — the correction was applied to the Quick Reference (`:27`) and the Dependency-Chains table (`:1073-1080`), but §9 "Module Interfaces", the canonically-titled place a reader looks for M59's interfaces, was never updated. A reader planning a refactor from §9.2 would not know M59 reads `pm_climate_class` four times and `fm_carbon_density` once.

**Reality in code**
- `pm_climate_class` — declared `modules/45_climate/static/input.gms:10`; read `modules/59_som/cellpool_jan23/preloop.gms:16,61,74,89`.
- `fm_carbon_density` — declared `modules/52_carbon/normal_dec17/input.gms:16`; read `modules/59_som/cellpool_jan23/preloop.gms:12` (and `:34`).

**Verify**
```
grep -n "pm_climate_class\|fm_carbon_density" modules/59_som/cellpool_jan23/preloop.gms
→ 12: i59_subsoilc_density(t_all,j) = fm_carbon_density(t_all,j,"other","soilc") - ...
  16,61,74,89: ... pm_climate_class(j,clcl)) ...
  34: fm_carbon_density("y1995",j,noncropland59,"soilc") * pm_land_start(...)
sed -n '575,596p' modules/module_59.md   → no "45", no "52", no pm_climate_class, no fm_carbon_density
```

**Mitigation (recorded honestly)**: the complete set *is* stated at `module_59.md:27` and `:1073-1080`, so a whole-doc reader recovers it. Severity is nonetheless Critical per the rubric's latent-doc-bug mandate ("a wrong producer/consumer set is Critical per the R20 anchor"), assessed by harm to a reader who consults §9.2 alone.

**Fix**: add to §9.2
```
**From Module 45 (Climate)** via `pm_climate_class(j,clcl)`:
- Used in: preloop.gms:16,61,74,89 (i59_cratio, i59_cratio_fallow, i59_cratio_scm, initial pool)
- Purpose: map Koeppen-Geiger classes onto the 4 IPCC climate zones

**From Module 52 (Carbon)** via `fm_carbon_density(t_all,j,land,c_pools)`:
- Used in: preloop.gms:12 (subsoil density = total soil C - topsoil C), preloop.gms:34 (non-cropland pcm init)
- Purpose: LPJmL reference soil carbon densities
```

---

### B2 — Major — `attribution_read` — §9.1 gives `vm_carbon_stock`'s `soilc` slice only one consumer (M52); M56 also reads it. `pcm_carbon_stock` is missing entirely.

**Doc** `module_59.md:570-573`: "**To Module 52 (Carbon)** via `vm_carbon_stock(j,land,"soilc",stockType)`". §9.1 lists four outputs (M51, M50, M11, M52) and never names M56.

**Reality in code**: M56 reads `vm_carbon_stock` **directly** — this is a parallel read, not routed through M52:
- `modules/52_carbon/normal_dec17/equations.gms:16-19` — `q52_emis_co2_actual`: `(pcm_carbon_stock(j2,land,c_pools,"actual") - vm_carbon_stock(j2,land,c_pools,"actual"))/m_timestep_length`
- `modules/56_ghg_policy/price_aug22/equations.gms:19-22` — `q56_emis_pricing_co2`: `(pcm_carbon_stock(j2,land,c_pools,"actual") - vm_carbon_stock(j2,land,c_pools,"%c56_carbon_stock_pricing%"))/m_timestep_length`

Additionally §9.1 omits the second interface M59 populates for those two consumers: `pcm_carbon_stock` (declared `modules/56_ghg_policy/price_aug22/declarations.gms:19`, populated by M59 at `cellpool_jan23/preloop.gms:30,33` and `postsolve.gms:13`).

**Verify**
```
rg -n 'vm_carbon_stock' modules/ | grep -v 59_som | grep -i soilc  → no matches (M59 owns the slice)
rg -n 'pcm_carbon_stock|vm_carbon_stock' modules/56_ghg_policy/price_aug22/equations.gms
  → 22: (pcm_carbon_stock(j2,land,c_pools,"actual") - vm_carbon_stock(j2,land,c_pools,"%c56_carbon_stock_pricing%"))
```

The later table (`module_59.md:1068`) has this right ("**M52** (carbon), **M56** (GHG policy)"); only §9.1 is stale.

**Fix**: retitle the §9.1 entry "**To Modules 52 (Carbon) and 56 (GHG policy)** via the `"soilc"` slice of `vm_carbon_stock` — read directly by `q52_emis_co2_actual` (`modules/52_carbon/normal_dec17/equations.gms:19`) and `q56_emis_pricing_co2` (`modules/56_ghg_policy/price_aug22/equations.gms:22`), in parallel, not in series", and add a `pcm_carbon_stock` entry pointing at §3.4.

---

### B3 — Major — `attribution_declare` — `fm_carbon_density` "declared" at a line that is a re-assignment, not a declaration

**Doc** `module_59.md:1080`: `| **M52** (carbon) | `fm_carbon_density` | declared `52_carbon/normal_dec17/input.gms:31` |`

**Reality in code**: `modules/52_carbon/normal_dec17/input.gms:31` is a conditional **populate/override**:
```
fm_carbon_density(t_all,j,land_forest,c_pools)$(fm_carbon_density(t_all,j,land_forest,c_pools) = 0) = fm_carbon_density(t_all,j,"other",c_pools);
```
The **declaration** is `modules/52_carbon/normal_dec17/input.gms:16`:
```
table fm_carbon_density(t_all,j,land,c_pools) LPJmL carbon density for land and carbon pools (tC per ha)
```

Exactly the DECLARED-vs-POPULATED conflation this lens targets, and it sits in an "Evidence" cell — the place a reader trusts most. The module attribution (M52) is correct.

**Verify**
```
grep -n "fm_carbon_density" modules/52_carbon/normal_dec17/input.gms
→ 16: table fm_carbon_density(t_all,j,land,c_pools) ...      ← DECLARE
  22,23,24,31,35: assignments/overrides                       ← POPULATE
grep -n "fm_carbon_density" modules/52_carbon/normal_dec17/declarations.gms → (none)
```

**Fix**: `declared 52_carbon/normal_dec17/input.gms:16 (a table); re-assigned at :22-24, :31, :35 (scenario switch, zero-forest fallback, urban soilc fix)`.

---

### B4 — Major — `formula` — the stated SOM mass-balance test does not follow from `q59_som_pool`

**Doc** `module_59.md:936-939` (§16 Test 1) and `:815-817` (§12.3):
```
Delta_SOM = v59_som_pool(t) - pc59_som_pool(t-1)
Expected  = lossrate * (v59_som_target - pc59_som_pool) + transitions
Tolerance: < 0.1% of pool size
```

**Reality in code** (`modules/59_som/cellpool_jan23/equations.gms:46-52`):
```
v59_som_pool(j2,land) =e= L * v59_som_target(j2,land)
                        + (1 - L) * sum((ct,land_from), p59_carbon_density(ct,j2,land_from) * vm_lu_transitions(j2,land_from,land))
```
with `L = sum(ct,i59_lossrate(ct))`. Writing `T̃` for the transition-carried pool, the code's identity is `pool = T̃ + L*(target − T̃)`. The doc's "Expected" applies the loss rate to `(target − pc59_som_pool)` (the *un*-transition-adjusted previous pool) **and** adds an unweighted `+ transitions` term. It does not reduce to the code identity under either reading of the placeholder: with `transitions ≡ T̃ − prev` the residual is `L*(prev − T̃)`, i.e. the test fails by construction exactly when transitions are nonzero — the case it is meant to check. A reader running Test 1 to its stated 0.1 % tolerance gets a false failure.

**Verify**
```
sed -n '46,52p' modules/59_som/cellpool_jan23/equations.gms
```
(algebra above re-derived by hand this session; no run needed)

**Fix**: replace both with the code's own identity —
```
Expected v59_som_pool(t,j,land) = L * v59_som_target(t,j,land)
                                + (1 - L) * sum(land_from, p59_carbon_density(t,j,land_from) * vm_lu_transitions(t,j,land_from,land))
where L = i59_lossrate(t) = 1 - 0.85^m_yeardiff(t)
```

---

### B5 — Minor — `attribution_read` — "5 in / 5 out; M52 is on both sides" understates: M56 is also on both sides under the doc's own counting rule

**Doc** `module_59.md:18` and `:993`; counting rule stated at `:20-22` ("a module is *connected* if the default realization `cellpool_jan23` reads a variable it declares, or populates a variable it consumes").

**Reality in code**: `pcm_carbon_stock` is declared in M56 (`modules/56_ghg_policy/price_aug22/declarations.gms:19`) and **read** by M59 at `modules/59_som/cellpool_jan23/preloop.gms:32,35`:
```
32: vm_carbon_stock.l(j,"crop","soilc",stockType) = pcm_carbon_stock(j,"crop","soilc",stockType);
35: vm_carbon_stock.l(j,noncropland59,"soilc",stockType) = pcm_carbon_stock(j,noncropland59,"soilc",stockType);
```
So under the doc's rule the split is **6 in / 5 out with two modules (M52, M56) on both sides**; `6 + 5 − 2 = 9`, so the headline "9 distinct connected modules" is **unchanged and correct**.

**Honest caveat**: the read at `:32,35` is a read-back of values M59 itself assigned two lines earlier (`:30,33`), so this is a *declaration*-scope dependency, not a data dependency. Either fix is defensible: (a) say "6 in / 5 out; M52 and M56 both sides", or (b) sharpen the rule to exclude read-backs of self-written slices and say so.

**Verify**
```
rg -n "pcm_carbon_stock" modules/59_som/cellpool_jan23/  → preloop 30,32,33,35 ; postsolve 13
grep -n "pcm_carbon_stock" modules/56_ghg_policy/price_aug22/declarations.gms → 19
```

---

### B6 — Minor — `attribution_read` — the "Depends on" table's per-module variable lists are incomplete

**Doc** `module_59.md:1076-1080`. Missing reads (module set is unaffected — all three modules are already listed):

| Missing variable | Declared in | Read by M59 at |
|---|---|---|
| `vm_landexpansion` | `10_land` | `cellpool_jan23/equations.gms:91` (`q59_nr_som_fertilizer2`) |
| `pm_avl_cropland_iso` | `29_cropland` (`detail_apr24/declarations.gms:20`) | `cellpool_jan23/preloop.gms:110` |
| `fm_croparea` | `30_croparea` (`simple_apr24/input.gms:71`, a `table`; `simple_apr24` is the default per `config/default.cfg:915`) | `cellpool_jan23/preloop.gms:17` |

`vm_landexpansion` is the notable one: §9.2 (`module_59.md:585`) *does* list it, so the two tables in this doc disagree.

**Verify**
```
rg -n "fm_croparea|pm_avl_cropland_iso" modules/59_som/cellpool_jan23/preloop.gms  → 17, 108(comment), 110
grep -n "vm_landexpansion" modules/59_som/cellpool_jan23/equations.gms             → 91
python3 -c "import json;d=json.load(open('audit/integrated/depth_rolemap.json'));print(d['fm_croparea']['declared_in'], d['pm_avl_cropland_iso']['declared_in'])"
→ 30_croparea 29_cropland
```

**Fix**: extend the rows — M10 `…, vm_landexpansion`; M29 `…, pm_avl_cropland_iso`; M30 `vm_area, fm_croparea`.

---

### B7 — Minor — `citation` — `config/default.cfg:1975-1976` is 3 lines short of the SCM switches

**Doc** `module_59.md:63`: "both switches default to 0 (`config/default.cfg:1975-1976`; `input.gms:11-12`)".
**Reality**: `config/default.cfg:1975-1976` are comment lines (`# * Sigmoid fader for minimum area share …` / `# * Minimum area share of SCM on total cropland in target year`). The assignments are at **1978-1979**. The *values* (0 and 0) are correct; only the line numbers drifted.

**Verify**
```
grep -nE "s59_scm_target(_noselect)? <-" config/default.cfg → 1978, 1979
sed -n '1975,1979p' config/default.cfg
```
**Fix**: `config/default.cfg:1978-1979`.

---

### B8 — Minor — `citation` — `config/default.cfg:1587` is 3 lines short of `c52_carbon_scenario`

**Doc** `module_59.md:71`: "`c52_carbon_scenario = "cc"` (`:1587`)".
**Reality**: line 1587 is the comment `# * carbon scenario`; the assignment `cfg$gms$c52_carbon_scenario  <- "cc"   # def = "cc"` is at **1590**. Value claim correct.

**Verify**
```
grep -n "c52_carbon_scenario" config/default.cfg → 1590
```
**Fix**: `(:1590)`.

---

### B9 — Minor — `citation` — §8 Step 4's `postsolve.gms:13-65` mislabels line 13 and stops 2 lines early

**Doc** `module_59.md:544`: "**Step 4**: Write all output variables (`postsolve.gms:13-65`)".
**Reality**: `cellpool_jan23/postsolve.gms:13` is the `pcm_carbon_stock` **carry-forward** (a state assignment, not a reporting write — the doc itself documents it correctly at `:191-195`); the R-SECTION output definitions run **16-67** (markers at 15 and 68).

**Verify**
```
sed -n '12,16p;66,68p' modules/59_som/cellpool_jan23/postsolve.gms
→ 13: pcm_carbon_stock(j,land,"soilc",stockType) = vm_carbon_stock.l(...)
  15: *#### R SECTION START (OUTPUT DEFINITIONS) ####
  16: ov59_som_target(t,j,land,"marginal") = ...
  67: oq59_cost_scm(t,j,"lower") = q59_cost_scm.lo(j);
```
**Fix**: insert a "Step 4: Carry the soil carbon stock forward (`postsolve.gms:13`) — see §3.4" and renumber the output-writes step to `postsolve.gms:16-67`.

---

### B10 — Minor — `set_membership` — `f59_topsoilc_density` and `i59_subsoilc_density` are shown over `(t,j)`; both are declared over `(t_all,j)`

**Doc** `module_59.md:123, 328, 605, 607, 609, 967` write `f59_topsoilc_density(t,j)`; `:349` writes `i59_subsoilc_density(t,j)`.
**Reality**: `parameters f59_topsoilc_density(t_all,j)` at `modules/59_som/cellpool_jan23/input.gms:77`; `i59_subsoilc_density(t_all,j)` at `cellpool_jan23/declarations.gms:23`. The doc gets `i59_subsoilc_density(t_all,j)` right at `:71`, so it contradicts itself. `t` is the optimization-timestep subset; `t_all` is the full horizon — the distinction matters for anyone writing new code against these parameters (the `nocc`/`nocc_hist` overrides at `input.gms:84-85` operate over `t_all`).

**Verify**
```
grep -n "f59_topsoilc_density" modules/59_som/cellpool_jan23/input.gms      → 77: parameters f59_topsoilc_density(t_all,j) ...
grep -n "i59_subsoilc_density" modules/59_som/cellpool_jan23/declarations.gms → 23: i59_subsoilc_density(t_all,j) ...
```
**Fix**: replace `(t,j)` with `(t_all,j)` at the six sites. While there, `:609`'s shorthand `f59_topsoilc_density(sm_fix_cc,j)` is not valid GAMS — `input.gms:85` uses the filter `f59_topsoilc_density(t_all,j)$(m_year(t_all) = sm_fix_cc)`; label it as prose or quote the code.

---

### B11 — Minor — `citation` — `i51_ef_n_soil` is cited with 3 dimensions; it has 4 (leading time index missing)

**Doc** `module_59.md:558`: "Emission factor: `i51_ef_n_soil(i,n_pollutants_direct,"som")`".
**Reality**: `modules/51_nitrogen/rescaled_jan21/declarations.gms:20` declares `i51_ef_n_soil(t,i,n_pollutants_direct,emis_source_n_cropsoils51)`; the consuming equation uses `sum(ct, i51_ef_n_soil(ct,i2,n_pollutants_direct,"som"))` (`rescaled_jan21/equations.gms:58`). Copied as written it is a domain-dimension error.

**Verify**
```
grep -n "i51_ef_n_soil" modules/51_nitrogen/rescaled_jan21/declarations.gms modules/51_nitrogen/rescaled_jan21/equations.gms
→ declarations.gms:20  i51_ef_n_soil(t,i,n_pollutants_direct,emis_source_n_cropsoils51)
  equations.gms:58     ... * sum(ct, i51_ef_n_soil(ct,i2,n_pollutants_direct,"som"))
```
**Fix**: `i51_ef_n_soil(ct,i2,n_pollutants_direct,"som")` (as used in `modules/51_nitrogen/rescaled_jan21/equations.gms:58`).

---

### B12 — Minor — `mechanism` — `vm_nr_som` drives all four direct N pollutants, not only N2O

**Doc** `module_59.md:557`: "Purpose: Calculate N2O emissions from soil organic matter turnover" (repeated at `:889`, "N mineralization → N2O emissions").
**Reality**: `q51_emissions_som(i2,n_pollutants_direct)` (`modules/51_nitrogen/rescaled_jan21/equations.gms:55-59`) is indexed over `n_pollutants_direct` = `{n2o_n_direct, nh3_n, no2_n, no3_n}` (`modules/56_ghg_policy/price_aug22/sets.gms:199-202`) — direct N2O **plus** ammonia, NO2 and nitrate leaching. The doc's own parameter reference on the next line already carries the `n_pollutants_direct` index, so the prose contradicts it.

**Verify**
```
sed -n '55,59p' modules/51_nitrogen/rescaled_jan21/equations.gms
grep -n -A4 "n_pollutants_direct(n_pollutants)" modules/56_ghg_policy/price_aug22/sets.gms
→ 199-202: / n2o_n_direct, nh3_n, no2_n, no3_n /
```
**Fix**: "Purpose: source term for all direct N pollutants from SOM turnover (`n_pollutants_direct` = n2o_n_direct, nh3_n, no2_n, no3_n) in `q51_emissions_som`".

---

### B13 — Informational — `other` — all four "Critical Files" line counts are +1

**Doc** `module_59.md:1004-1007`: `equations.gms` (103), `preloop.gms` (117), `presolve.gms` (34), `input.gms` (118).
**Reality**: 102 / 116 / 33 / 117. All four files end with a newline (last byte `0a`), so `wc -l` is the true count — this is not a trailing-newline artifact.

**Verify**
```
for f in equations preloop presolve input; do p=modules/59_som/cellpool_jan23/$f.gms; echo "$f $(wc -l < $p) lastbyte=$(tail -c1 $p | xxd -p)"; done
→ equations 102 0a | preloop 116 0a | presolve 33 0a | input 117 0a
```
(The "8 equations" claim on the same line is correct — `cellpool_jan23/declarations.gms:28-35`.)

---

### B14 — Informational — `other` — the doc's "56 % in 5 yrs" is right and the *source comment* is wrong; say so

**Doc** `module_59.md:14, 163-167, 347` — "56% in 5 yrs", "~56% (1 - 0.85^5 ≈ 0.5563)", "Default (5-year steps): ~0.5563".
**Reality**: `i59_lossrate(t)=1-0.85**m_yeardiff(t)` (`cellpool_jan23/preloop.gms:45`) gives 0.5563 at 5 years — **the doc is correct**. But the adjacent source comment `cellpool_jan23/preloop.gms:42` says "*a lossrate of 15% per year resulting in 44% in 5 years, 80% in 10 years and 96% in 20 years*" — 44 % is `0.85^5`, the *remaining* share, and is inconsistent with the same comment's own 80 %/96 % figures. A future maintainer comparing doc to comment will "fix" the doc in the wrong direction.

**Verify**
```
sed -n '41,45p' modules/59_som/cellpool_jan23/preloop.gms
python3 -c "print(1-0.85**5, 1-0.85**10, 1-0.85**20)" → 0.5563 0.8031 0.9612
```
**Fix**: keep the numbers; append "(note: the source comment at `cellpool_jan23/preloop.gms:42` states 44 % for 5 years — that is `0.85^5`, the surviving share, and contradicts the same comment's 80 %/96 %; the formula at `:45` gives 55.6 %)".

---

### B15 — Informational — `formula` — §16 Test 6 drops the `noselect` term

**Doc** `module_59.md:974`: `Check: i59_scm_target(s59_scm_scenario_target) = s59_scm_target * country_weight`.
**Reality** (`cellpool_jan23/presolve.gms:31-33`): at the target year the fader is 1, so
`i59_scm_target = s59_scm_target * weight + s59_scm_target_noselect * (1 - weight)`.
Moot at defaults (both switches 0) but wrong as a general check; the doc states the full form correctly at `:356`.

**Verify**
```
sed -n '30,33p' modules/59_som/cellpool_jan23/presolve.gms
```
**Fix**: add `+ s59_scm_target_noselect * (1 - country_weight)`.

---

## Deferred (not verified — no edit proposed)

- `magpie4::emisSOC` routing claim (`module_59.md:197`) — the magpie4 R package is outside this worktree; not checked.
- The "soil pools off by about 17x in a default H12 run" figure (`module_59.md:197`) — a run-derived number; no artifact available offline to re-derive.
- `module_59.md:1092` "Circular Dependencies: None (SOM dynamics are slow, no optimization feedbacks)" — `vm_cost_scm` enters the objective via M11 and the `soilc` slice enters emission pricing via M56, so "no optimization feedbacks" reads questionable; whether that constitutes a *circular dependency* depends on the convention in `cross_module/circular_dependency_resolution.md`, which I did not adjudicate. Flagging for a cross-module lens, not proposing an edit.
- `core_docs/Module_Dependencies.md:210` / `:322` ("8" / "5 dependencies") — the doc says these are under a human-adjudication hold from R57; left untouched, but note that the "9" derived here does reconcile with `:322`'s "5" only for the *inbound* count under the doc's rule, and B5 shows the inbound count is arguably 6.
- Whether `p59_carbon_density` / `pc59_carbon_density` guard thresholds (`> 1e-10`, `preloop.gms:116`, `presolve.gms:28`, `postsolve.gms:10`) matter for any doc claim — the doc's pseudocode drops the guard, which I judged acceptable simplification rather than an error.
