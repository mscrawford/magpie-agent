# R61 Depth Audit — Adversarial Verification: `modules/module_59.md`

**Target doc**: `modules/module_59.md` (1108 lines)
**Ground truth**: MAgPIE `develop` read-only worktree (never the working tree)
**Role map**: `audit/integrated/depth_rolemap.json`
**Default realization**: `cellpool_jan23` (`config/default.cfg:1937`) — confirmed; the only alternative is `static_jan19` (`modules/59_som/` contains exactly `cellpool_jan23`, `static_jan19`, `input`, `module.gms`).

**Verdict tally**: 15 bugs adjudicated — **11 UPHELD**, **4 CORRECTED**, 0 REFUTED, 0 CITATION_FAILED, 0 NOT_REVIEWABLE. Every cited file:line reproduced.

---

## 0. Independent baseline re-derivation (used by bugs 1/2/16/17/51/52)

Full interface inventory of the default realization, derived mechanically rather than recalled:

```
rg -oN '\b(vm_|pm_|fm_|pcm_|im_)[a-zA-Z0-9_]+' modules/59_som/cellpool_jan23/ | sed 's/.*://' | sort -u
```

18 distinct identifiers. One of them, `vm_land_other`, appears **only** in `modules/59_som/cellpool_jan23/not_used.txt:2` (`vm_land_other,input,not needed`) — i.e. an explicit non-use, which confirms the doc's `:1085` "M35 is not a dependency of the default" and correctly excludes it from the set below.

**Inbound (read by `cellpool_jan23`, declared elsewhere) — 5 modules `{10, 29, 30, 45, 52}`:**

| Variable | Declared in | Sites in `cellpool_jan23` |
|---|---|---|
| `vm_land` | M10 | equations.gms:33,63 |
| `vm_lu_transitions` | M10 | equations.gms:51,73 |
| `vm_landexpansion` | M10 | equations.gms:91 |
| `pm_land_start` | M10 | preloop.gms:20,31,34,112 |
| `pcm_land` | M10 | presolve.gms:15,17,21,25,28 |
| `vm_area` | M30 | equations.gms:22,23,100 |
| `fm_croparea` | M30 | preloop.gms:17 |
| `vm_fallow` | M29 | equations.gms:25 |
| `vm_treecover` | M29 | equations.gms:26 |
| `pm_avl_cropland_iso` | M29 | preloop.gms:110 |
| `pm_climate_class` | **M45** | preloop.gms:16,61,74,89 |
| `fm_carbon_density` | **M52** | preloop.gms:12,34 |

**Outbound (populated by M59, read elsewhere) — 5 modules `{11, 50, 51, 52, 56}`:**

| Variable | Declared in | Read by |
|---|---|---|
| `vm_cost_scm` | M59 (`declarations.gms:41`) | M11 |
| `vm_nr_som` | M59 (`declarations.gms:45`) | M51 |
| `vm_nr_som_fertilizer` | M59 (`declarations.gms:46`) | M50 |
| `vm_carbon_stock` (`"soilc"` slice) | **M56** | **M52 and M56** |
| `pcm_carbon_stock` (`"soilc"` slice) | **M56** | **M52 and M56** |

Union = **9** distinct modules (M52 on both sides). This exactly reproduces the doc's own Quick Reference (`:22`, `:26-28`) and Dependency-Chains table (`:1073-1080`). §9 "Module Interfaces" is the stale copy.

Role-map cross-check (all agree with the greps):

```
vm_carbon_stock    {declared_in: 56_ghg_policy, populated_by: [29,31,32,34,35,59], read_by: [52,56,59]}
pcm_carbon_stock   {declared_in: 56_ghg_policy, populated_by: [56,59],             read_by: [52,56,59]}
pm_climate_class   {declared_in: 45_climate,    populated_by: [],                  read_by: [14,45,52,58,59]}
fm_carbon_density  {declared_in: 52_carbon,     populated_by: [52],                read_by: [14,29,30,31,32,35,52,56,59]}
pm_land_start      {declared_in: 10_land, read_by: [10,14,32,59,71]}
pcm_land           {declared_in: 10_land, read_by: [...,59,...]}
fm_croparea        {declared_in: 30_croparea, read_by: [14,17,30,59]}
pm_avl_cropland_iso{declared_in: 29_cropland, read_by: [13,29,30,59]}
vm_land_other      {declared_in: 35_natveg, read_by: [35,59]}   <- 59 only via static_jan19
```

Default realizations of every module named below, read from `config/default.cfg`:
`land` = `landmatrix_dec18` (:232) · `costs` = `default` (:236) · `cropland` = `detail_apr24` (:814) · `croparea` = `simple_apr24` (:915) · `climate` = `static` (:1495) · `nr_soil_budget` = `macceff_aug22` (:1500) · `nitrogen` = `rescaled_jan21` (:1571) · `carbon` = `normal_dec17` (:1577) · `ghg_policy` = `price_aug22` (:1636) · `som` = `cellpool_jan23` (:1937).

---

## module_59:1 — §9.2 omits M45 and M52 — **UPHELD** (Critical)

**Citation check (all pass):**

- `modules/59_som/cellpool_jan23/preloop.gms` — 116 lines. `grep -n pm_climate_class` → `16, 61, 74, 89`. `grep -n fm_carbon_density` → `12, 34`. Line 12 verbatim: `i59_subsoilc_density(t_all,j) = fm_carbon_density(t_all,j,"other","soilc") - f59_topsoilc_density(t_all,j);`
- `modules/45_climate/static/input.gms` — 13 lines. `:10` = `table pm_climate_class(j,clcl) Koeppen-Geiger climate classification on the simulation cluster level (1)`. Declaration confirmed.
- `modules/52_carbon/normal_dec17/input.gms` — 96 lines. `:16` = `table fm_carbon_density(t_all,j,land,c_pools) LPJmL carbon density for land and carbon pools (tC per ha)`.
- Doc `:575-596` read in full: §9.2 names Module 10 (3 vars), Module 30, Module 29. Nothing else.
- Doc `:1052-1056` read: the R58 callout does grade this omission Critical and claim it corrected; `:27` and `:1073-1080` carry the corrected set; §9.2 does not.

**Adjudication (consumer_set):** independently re-derived above — inbound set is `{10, 29, 30, 45, 52}`, §9.2 lists `{10, 29, 30}`. Both endpoints confirmed for each omission (declaration site + read site), role map agrees. Direction confirmed: M59 *reads* both; neither is populated by M59.

**Verdict: UPHELD.** Proposed fix is accurate, including `preloop.gms:34` for the non-cropland `pcm_carbon_stock` initialisation (`:34` = `fm_carbon_density("y1995",j,noncropland59,"soilc") * pm_land_start(j,noncropland59);`).

---

## module_59:2 — §9.1 names only M52 for the `soilc` slice — **UPHELD** (Major)

**Citation check (all pass):**

- `modules/56_ghg_policy/price_aug22/equations.gms` — 79 lines. `:19` = ` q56_emis_pricing_co2(i2,emis_oneoff) ..`; `:22` = `(pcm_carbon_stock(j2,land,c_pools,"actual") - vm_carbon_stock(j2,land,c_pools,"%c56_carbon_stock_pricing%"))/m_timestep_length);`
- `modules/52_carbon/normal_dec17/equations.gms` — 19 lines. `:16` = ` q52_emis_co2_actual(i2,emis_oneoff) ..`; `:19` = `... - vm_carbon_stock(j2,land,c_pools,"actual"))/m_timestep_length);`
- `modules/59_som/cellpool_jan23/preloop.gms:30,33` and `postsolve.gms:13` — all three assign `pcm_carbon_stock` on the LHS (postsolve `:13` = `pcm_carbon_stock(j,land,"soilc",stockType) = vm_carbon_stock.l(j,land,"soilc",stockType);`).

**Absence check with positive control:** `awk 'NR>=545 && NR<=600 && /Module 56|M56/'` over the doc returned **empty**; the positive control `/Module 52/` over the identical range returned the `**To Module 52 (Carbon)** via vm_carbon_stock...` line. §9 genuinely never names M56. Same method for `pcm_carbon_stock` over `NR>=551 && NR<=596` → empty, positive control `grep -c pcm_carbon_stock` over the whole doc → 7. Confirmed absent from §9, present elsewhere.

**Adjudication (consumer_set + direction):** MANDATE 21 check passed — M52 and M56 each read `vm_carbon_stock` **directly** off the shared interface in their own equations. Neither reads the other's output. This is parallel, not a hand-off through M52. Role map `read_by: [52,56,59]` agrees.

**Verdict: UPHELD.**

**Nuance recorded (does not alter the verdict):** at the shipped default `c56_emis_policy = "reddnatveg_nosoil"` (`config/default.cfg:1831`), `modules/56_ghg_policy/price_aug22/preloop.gms:89` multiplies `im_pollutant_prices` by `f56_emis_policy("%c56_emis_policy%",...)`, which zeroes the soil emission sources. M56's read of the `soilc` slice is structurally real but carries a zero price out of the box. If §9.1 is rewritten, that belongs in the entry.

---

## module_59:3 — `:1080` cites a re-assignment as the declaration — **UPHELD** (Major)

**Citation check (all pass):** `grep -n fm_carbon_density modules/52_carbon/normal_dec17/input.gms` → `16, 22, 23, 24, 31, 34(comment), 35`.
`:16` is the `table` declaration. `:31` is `fm_carbon_density(t_all,j,land_forest,c_pools)$(fm_carbon_density(t_all,j,land_forest,c_pools) = 0) = fm_carbon_density(t_all,j,"other",c_pools);` — a conditional override, not a declaration. Doc `:1080` verbatim: `| **M52** (carbon) | \`fm_carbon_density\` | declared \`52_carbon/normal_dec17/input.gms:31\` |`.

**Adjudication (producer_declaration):** DECLARE vs POPULATE conflation confirmed. Module attribution (M52) is correct; only the line is wrong.

**Verdict: UPHELD**, with one refinement to the proposed fix: the fix writes `re-assigned at ":22-24" (climate-scenario switch)`. `:22-23` are the `c52_carbon_scenario` overrides; `:24` is `m_fillmissingyears(fm_carbon_density,"j,land,c_pools");`, which is a different operation. Use `:22-23` for the scenario switch and list `:24` separately, or drop it.

---

## module_59:4 — §16 Test 1 / §12.3 mass-balance formula — **CORRECTED** (Major)

**Citation check (all pass):** `modules/59_som/cellpool_jan23/equations.gms` — 102 lines; `:46-52` is `q59_som_pool`. Doc `:936-938` verbatim:
```
Delta_SOM = v59_som_pool(t) - pc59_som_pool(t-1)
Expected = lossrate * (v59_som_target - pc59_som_pool) + transitions
Tolerance: < 0.1% of pool size
```
Doc `:816` verbatim: `Delta_SOM = lossrate * (target - previous) + transitions`. `i59_lossrate` set at `preloop.gms:45` = `1-0.85**m_yeardiff(t)`.

**Adjudication (formula_or_value).** Code identity, with `L = i59_lossrate` and `T̃ = Σ_land_from p59_carbon_density · vm_lu_transitions(·,land_from,land)`:

```
v59_som_pool = L·target + (1-L)·T̃  =  T̃ + L·(target - T̃)
```

Doc form: `L·(target - prev) + transitions`.
- If `transitions := T̃ - prev` (the natural reading), doc − code = `L·(T̃ - prev)`, non-zero exactly when transitions move carbon — the case the test targets. A reader running it at 0.1% tolerance gets a false failure.
- **But** if `transitions := (1-L)·(T̃ - prev)`, the doc form is algebraically *exact*. The auditor asserted the first reading is "the most charitable"; it is not — a reading exists under which the stated form is right.

The real defect is therefore that `transitions` is **undefined** and the natural reading is wrong, not that the doc states a definitively wrong identity.

**Second, independent problem the auditor missed:** `pc59_som_pool(t-1)` is not the post-solve previous pool at the time `q59_som_pool` is evaluated — `presolve.gms:14-26` mutates it first (primforest→secdforest and other→secdforest redistribution). "previous pool" is ambiguous in a second way.

**Verdict: CORRECTED.** Apply the proposed fix (state the explicit code identity at both `:816` and `:937`); it is correct as written. Drop the "most charitable reading" framing and add the `presolve` mutation caveat.

`corrected_claim`: §16 Test 1 and §12.3 state `Expected = lossrate*(target - previous) + transitions` with `transitions` undefined; under its natural reading (`T̃ - prev`) it differs from `q59_som_pool` (`equations.gms:46-52`) by `L·(prev - T̃)`, non-zero whenever land-use transitions occur. Replace with `v59_som_pool = L·v59_som_target + (1-L)·Σ_land_from p59_carbon_density·vm_lu_transitions`, `L = 1 - 0.85^m_yeardiff`, and note that `pc59_som_pool` is mutated in `presolve.gms:14-26` before the solve.

---

## module_59:16 — §9.2 omissions, extended list — **UPHELD** (Major)

**Citation check (all pass):** `preloop.gms:12,16,61,74,89` confirmed above. Extended claims re-verified individually:
- `pm_land_start` → `grep -n` gives `20, 31, 34, 112` — exact match.
- `pcm_land` → `grep -n presolve.gms` gives `15, 17, 21, 25, 28` — exact match.
- `fm_croparea` → `preloop.gms:17` — exact match.
- `pm_avl_cropland_iso` → `grep -n` gives `108 (comment), 110`. The cited range `109-110` contains the token on `:110`; `:109` is the first half of the same statement. Range citation acceptable; a bare `:109` would have failed.

**Adjudication (consumer_set):** identical to bug 1 plus the four additional interface parameters, all confirmed against the role map (`pm_land_start`/`pcm_land` → M10; `fm_croparea` → M30; `pm_avl_cropland_iso` → M29). The module set is unchanged at `{10,29,30,45,52}` — the extra variables enrich existing entries rather than adding modules.

**Verdict: UPHELD.** Severity reasoning (Major, not Critical, because the corrected set survives twice elsewhere in the same doc) is sound.

---

## module_59:17 — duplicate of :2 — **UPHELD** (Major)

Same citation checks pass. Additional claim verified: `core/sets.gms` — 362 lines; `:324` = `   c_pools Carbon pools`, `:325` = `   /vegc,litc,soilc/`. So the `soilc` slice is structurally inside the `emis_land(emis_oneoff,land,c_pools)` sum in `q56_emis_pricing_co2`. Doc `:26` and `:1068` do state the correct 2-module set; §9.1 is the stale copy.

**Verdict: UPHELD.**

---

## module_59:18 — `:1046` "Not in ... nitrogen (separate from soil N)" — **UPHELD** (Major)

**Citation check (all pass):**

- `modules/50_nr_soil_budget/macceff_aug22/equations.gms` — 97 lines. `:22` = `q50_nr_inputs(i2) ..`; `:30` = `                  + sum(cell(i2,j2),vm_nr_som_fertilizer(j2))`. So `vm_nr_som_fertilizer` is a **term of the cropland nitrogen input balance**, not merely adjacent to it.
- `modules/51_nitrogen/rescaled_jan21/equations.gms` — 91 lines. `grep -n som` → `55, 56, 58`. `:55` = ` q51_emissions_som(i2,n_pollutants_direct)..`; `:58` = `sum(cell(i2,j2),vm_nr_som(j2)) * sum(ct, i51_ef_n_soil(ct,i2,n_pollutants_direct,"som"))`.
- Both are the **default** realizations (`config/default.cfg:1500`, `:1571`).
- `cross_module/nitrogen_food_balance.md` — 336 lines. `:9` = `## Part 1: Nitrogen Balance (Modules 50, 51, 59)`; `:18` = `- **Module 59 (SOM)**: N release from soil organic matter turnover`; `:36` = `| **SOM Mineralization** | 59 | ...`; `:284` = `| **Nitrogen Balance** | Flow | None | 50, 51, 59 | N/A ... |`. All four contain M59 as a nitrogen-balance participant.
- Doc's own `:33-34`, `:238`, `:555-563` all describe the same flows.

**Adjudication (consumer_set):** M59 is a participant in the soil-N budget on both sides — it supplies an input term to `q50_nr_inputs` and drives the `"som"` emission source in M51. The parenthetical "(separate from soil N)" is inverted. Contradiction is internal to the corpus and to this doc.

**Verdict: UPHELD.** Proposed fix is correct.

---

## module_59:19 — "static subsoil", three sites — **CORRECTED** (Major)

**Citation check (all pass):** `modules/59_som/cellpool_jan23/declarations.gms` — 65 lines; `:23` = `          i59_subsoilc_density(t_all,j)        Subsoil carbon density of a hectare of land (tC per ha)` (t_all-indexed, confirmed). `preloop.gms:12` confirmed. `equations.gms:61-64` = `q59_carbon_soil`, with `:64` = `                     sum(ct,i59_subsoilc_density(ct,j2));`. `config/default.cfg:1951` = `cfg$gms$c59_som_scenario  <- "cc"   # def = "cc"`; `:1590` = `cfg$gms$c52_carbon_scenario  <- "cc"   # def = "cc"`. Overrides at `modules/59_som/cellpool_jan23/input.gms:84` and `modules/52_carbon/normal_dec17/input.gms:22` both gated on `nocc`, so neither fires. Doc `:182`, `:352`, `:848` read verbatim and match the quoted text.

**Adjudication (mechanism, 3-check):**
1. *Equation structure*: `i59_subsoilc_density(t_all,j)` is time-indexed and read at the current step via `sum(ct,...)` → temporally varying by construction.
2. *Parameter source*: difference of two exogenous LPJmL series (`lpj_carbon_stocks.cs3` minus `lpj_carbon_topsoil.cs2b`) → **parameterized, not mechanistic**. Nothing in it is computed from model state.
3. *Dynamic feedback*: none — no land-use or management term enters it.

So the correct label is **exogenous and unresponsive to land use/management, but not frozen in time at defaults**. "Static" is false in the temporal sense at all three cited sites.

**Verdict: CORRECTED**, because bug 19's own reasoning mis-reads one site: it asserts `:189` ("no land-use/management response") is *correct* and excludes it from the fix. `:189` actually reads **"CRITICAL: Subsoil carbon is NOT modeled dynamically, only topsoil changes."** Its second clause is a temporal claim and is false at defaults, so `:189` belongs in the fix list. (Its first clause, "not modeled dynamically", is defensible if read as "not an endogenous state variable" — that ambiguity is precisely why the wording should go.) Bugs 28/38/50 get this right.

`corrected_claim`: the "static" wording is wrong at **four** sites — `:182`, `:189`, `:352`, `:848` — not three. `:189` is not exempt: "only topsoil changes" is a temporal claim contradicted by `i59_subsoilc_density(t_all,j)` under the default `cc` scenarios. Replace with "exogenous LPJmL reference: time-varying with climate at defaults, but unresponsive to land use or management".

---

## module_59:27 — `s59_scm_target_noselect` is a no-op at defaults — **UPHELD** (Major)

**Citation check (all pass):**

- `config/default.cfg:1969` = `cfg$gms$policy_countries59  <- all_iso_countries`.
- `modules/59_som/cellpool_jan23/input.gms:91-116` = the `policy_countries59(iso)` set with the full ISO list. Counted mechanically: `sed -n '92,116p' ... | tr ',' '\n' | tr -d ' /' | grep -c '^[A-Z][A-Z][A-Z]$'` → **249**. Matches the claim exactly.
- `preloop.gms:104-110`: `:104` `p59_scm_country_switch(iso) = 0;`, `:105` `p59_scm_country_switch(policy_countries59) = 1;`, `:109-110` `p59_country_weight(i) = sum(i_to_iso(i,iso), p59_scm_country_switch(iso) * pm_avl_cropland_iso(iso)) / sum(i_to_iso(i,iso), pm_avl_cropland_iso(iso));`
- `presolve.gms:31-33` = `i59_scm_target(t,j) = i59_scm_scenario_fader(t) * (s59_scm_target * sum(cell(i,j), p59_country_weight(i)) + s59_scm_target_noselect * sum(cell(i,j), 1-p59_country_weight(i)));`
- Doc `:66-67` verbatim: "Both switches must be raised to activate it — setting only `s59_scm_target` leaves non-selected countries at zero."

**Adjudication (formula_or_value), re-derived from scratch:** `core/sets.gms:37+` defines `iso` with the same 249-code list, so `policy_countries59 ≡ iso` at defaults ⇒ `p59_scm_country_switch(iso) = 1 ∀ iso` ⇒ numerator = denominator in `:109-110` ⇒ `p59_country_weight(i) = 1 ∀ i` ⇒ the `s59_scm_target_noselect` term at `:33` is multiplied by `sum(cell(i,j), 1-1) = 0`. Raising `s59_scm_target` alone fully activates SCM. Scalars confirmed at `input.gms:11-12`: both default `/ 0 /`.

**Verdict: UPHELD.** The doc's first half (both default to 0 ⇒ `i59_scm_target ≡ 0`) is correct and must be kept; only the last sentence is wrong. Proposed fix is accurate.

*(Edge case, not a defect in the finding: `p59_country_weight = 1` presumes `Σ_iso∈i pm_avl_cropland_iso > 0` for every region; a zero-cropland region would give 0/0.)*

---

## module_59:29 — §11.4 R config snippet — **CORRECTED** (Major)

**Citation check (all pass):**

- `config/default.cfg:1965` = `# * Switch and specification of countries for selected policies in apply.`; `:1966` = `# * Options: list of iso-codes of countries where SCM should be applied`; `:1967` = `# * Note: must be written in the format: "IND, BRA, DEU"`; `:1968` = `# * Default: all iso countries`; `:1969` = the `cfg$gms$policy_countries59` assignment. The format note is verbatim as claimed.
- `config/default.cfg:150` = `all_iso_countries <- "ABW,AFG,AGO,...` — a single quoted comma-separated string spanning multiple physical lines. Confirmed. Same form at `:182` (`isoCountriesEUR <- "ALB,AUT,BEL,..."`).
- Convention cross-check: `rg -n 'cfg\$gms\$policy_countries' scripts/start/projects/` shows the established idiom is `cfg$gms$policy_countriesNN <- <string constant>` (e.g. `project_ABCDR.R:44-45`, `paper_peatlandTax.R:143-144`).
- Doc `:714-719` read verbatim; §11.1 (`:664-670`), §11.2, §11.3, §11.5 all use the `cfg$gms$` prefix. §11.4 is the only recipe that omits it.

**Adjudication (formula_or_value — a checkable config-format claim, not a style opinion):** both defects confirmed. (a) `c("AUT", ...)` is an R character vector; the codebase's own note demands a single comma-separated string. (b) All three lines lack `cfg$gms$`, so they set local R objects that never reach GAMS.

**Verdict: CORRECTED** — the defects are real, but the auditor's stated consequence is internally inconsistent. It says the run "silently keeps the 249-country default **and applies SCM at 0.5 everywhere**". If the bare assignments never reach GAMS, `s59_scm_target` also stays at its `input.gms:11` default of `0`, so `i59_scm_target ≡ 0` and SCM is **entirely off**, not 0.5 everywhere.

`corrected_claim`: copying `:714-719` verbatim produces a run in which **none** of the three settings reaches GAMS — `policy_countries59` keeps all 249 countries **and** `s59_scm_target` stays 0, so SCM is completely inactive and the run is silently identical to the default. The "0.5 everywhere" outcome would require the `cfg$gms$s59_scm_target` line to be correct while only the country list failed. The proposed replacement text is correct as written and should be applied.

---

## module_59:28 — "static subsoil", four sites — **UPHELD** (Major)

Citation check identical to :19 and passes at all four sites (`:182`, `:189`, `:352`, `:848`) plus `declarations.gms:23`, `preloop.gms:12`, `equations.gms:64`, `config/default.cfg:1951` and `:1590`. Adjudication as in :19 (3-check applied). This is the correctly-scoped version of the finding: it includes `:189`, which :19 wrongly exempts.

**Verdict: UPHELD.** Canonical version of the four near-duplicate "static subsoil" findings (:19, :28, :38, :50) — fix once at all four doc sites.

*Incidental citation drift noticed while verifying (out of scope for this bug, worth a separate fix):* doc `:71` cites `c52_carbon_scenario = "cc"` at `config/default.cfg:1587`; the switch is actually at `:1590` (`:1587-1589` are its option comments).

---

## module_59:38 — same four sites — **UPHELD** (Major)

Citations re-checked and pass (`declarations.gms:23`; `preloop.gms:12`; `equations.gms:61-64`; `config/default.cfg:1951,1590`). Reasoning is correct and it explicitly flags the Minor-vs-Major tension ("static" is true w.r.t. land-use response) — that tension is real and is exactly the ambiguity that makes the wording worth removing. **Verdict: UPHELD**; duplicate of :28.

---

## module_59:50 — same four sites — **UPHELD** (Major)

Citations re-checked and pass. Its distinguishing content — the explicit decomposition `i59_subsoilc_density = fm_carbon_density(t_all,j,"other","soilc") - f59_topsoilc_density(t_all,j)` with both RHS terms `t_all`-indexed and both climate-scenario-gated — is verified verbatim at `preloop.gms:12`. Its formulation of the correct distinction ("exogenous / unresponsive to land use and management, NOT time-invariant") is the most precise of the four. **Verdict: UPHELD**; duplicate of :28.

---

## module_59:49 — `:1092` "Circular Dependencies — None" — **CORRECTED** (Major)

**Citation check (all pass):**

- `modules/11_costs/default/equations.gms` — 69 lines; `:37` = `                   + sum(cell(i2,j2), vm_cost_scm(j2))`.
- `modules/50_nr_soil_budget/macceff_aug22/equations.gms:22-32` = `q50_nr_inputs`; `:29` = `+ vm_nr_inorg_fert_reg(i2,"crop")`, `:30` = `+ sum(cell(i2,j2),vm_nr_som_fertilizer(j2))`.
- `modules/56_ghg_policy/price_aug22/equations.gms:19-22` and `modules/52_carbon/normal_dec17/equations.gms:16-19` — confirmed above.
- `cross_module/circular_dependency_resolution.md` — 1040 lines; `:756` = `| **C8** | 51-50-59 | Nitrogen-Soil-SOM | Temporal |`.

**Adjudication (mechanism).** The core claim survives: M59's outputs are decision variables inside the same simultaneous solve, and M59's targets read `vm_area`/`vm_land`/`vm_lu_transitions` from that same solve. "No optimization feedbacks" is false. But three corrections are required before the fix text is applied:

1. **`vm_nr_inorg_fert_reg` is not a free variable.** `modules/50_nr_soil_budget/macceff_aug22/declarations.gms:9-10` places it under `positive variables`. The code's own prose comment at `equations.gms:20` calls it "a free variable" colloquially; the auditor inherited that word. The one-for-one substitution against `vm_nr_som_fertilizer` therefore holds only while it is off its zero lower bound.

2. **Only one of the three routes is active at defaults.**
   - *M11 / `vm_cost_scm`*: dead. `s59_scm_target = s59_scm_target_noselect = 0` (`input.gms:11-12`) ⇒ `i59_scm_target ≡ 0` ⇒ `vm_cost_scm ≡ 0` with zero gradient w.r.t. `vm_area`.
   - *M52/M56 / `soilc` carbon price*: dead. Default `c56_emis_policy = "reddnatveg_nosoil"` (`config/default.cfg:1831`) is applied at `modules/56_ghg_policy/price_aug22/preloop.gms:89` as a multiplier on `im_pollutant_prices`, zeroing the soil sources.
   - *M50 / `vm_nr_som_fertilizer`*: **live**. `s59_nitrogen_uptake = 0.2` (`input.gms:9`), so cropland expansion yields an SOM-N credit that displaces `vm_nr_inorg_fert_reg`, which is priced at `equations.gms:96` (`* s50_fertilizer_costs`) and reaches the objective. This single route is enough to falsify "None".

3. **The C8 registry entry is weak corroboration, not authority.** Its table header reads "Suspected Dependency", it types C8 as *Temporal* (not Simultaneous), and the surrounding text states that full enumeration of the 26 cycles is still "Action Required". Cite it as a cross-reference, not as the basis.

**Verdict: CORRECTED.**

`corrected_claim`: `:1092` "None (SOM dynamics are slow, no optimization feedbacks)" is wrong, but for one reason rather than three. At defaults the only **active** within-solve feedback is `vm_nr_som_fertilizer` → `q50_nr_inputs` (`modules/50_nr_soil_budget/macceff_aug22/equations.gms:30`), displacing the priced positive variable `vm_nr_inorg_fert_reg` (`:29`, priced at `:96`) — so cropland expansion earns a fertilizer credit inside the same optimization. The `vm_cost_scm` → M11 route (`modules/11_costs/default/equations.gms:37`) and the `soilc` → M52/M56 emission-cost route are structurally present but numerically inert at defaults (`i59_scm_target ≡ 0`; `c56_emis_policy = reddnatveg_nosoil` zeroes soil emission prices). Cross-reference C8 in `cross_module/circular_dependency_resolution.md:756` as a *suspected/temporal* registry entry, not as the evidence.

---

## module_59:51 — duplicate of :2/:17 — **UPHELD** (Major)

Citations pass, including the role-map quotation: `vm_carbon_stock.read_by = ["52","56","59"]` — verified against `audit/integrated/depth_rolemap.json` character-for-character. Set claims verified: `core/sets.gms:324-325` (`c_pools` = `/vegc,litc,soilc/`), `:332` (`emis_land(emis_oneoff,land,c_pools)` header) with `crop_soilc . (crop) . (soilc)` at `:335` — the cited range `:332-335` contains it. MANDATE 21 satisfied: both endpoints opened, both read the shared interface directly.

**Verdict: UPHELD.**

---

## module_59:52 — duplicate of :1/:16 — **UPHELD** (Major)

Citations pass: `preloop.gms:12, 16, 34, 61, 74, 89` — every listed line contains the claimed token. Set claim (2 of 5 inbound modules omitted) reproduces the independent baseline in §0. Its severity note (Major rather than Critical, because the corrected set survives at `:27` and `:1073-1080`) is a defensible reading of the rubric tie-breaker.

**Verdict: UPHELD.**

---

## Verification-method notes

- All greps were run as standalone commands (no `find -exec` chaining, no bare `grep -r` relied on alone); every absence claim was paired with a positive control in the same file/range.
- Both `NAME(` and `NAME.` forms were covered by using `rg -oN` over the whole realization directory rather than per-token greps, which is what surfaced the `vm_land_other` entry in `not_used.txt` and the `.l`-form reads/writes of `vm_carbon_stock` in `preloop.gms:32,35` and `postsolve.gms:13`.
- Producer search before any "missing/inactive" claim: `rg -n 'policy_countries' scripts/` was run before adjudicating bugs 27 and 29, confirming the R-side idiom rather than assuming it.
- Zero findings were refuted; zero citations failed. Four findings were corrected on reasoning, not on citation.
