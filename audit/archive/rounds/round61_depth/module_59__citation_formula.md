# R61 depth audit — `modules/module_59.md` — lens: `citation_formula`

**Target doc**: `modules/module_59.md` (1109 lines)
**Ground truth**: MAgPIE `develop` read-only worktree (module 59 default realization `cellpool_jan23`,
confirmed `config/default.cfg:1937` → `cfg$gms$som <- "cellpool_jan23"`).
**Method**: every `file.gms:LINE` / `default.cfg:LINE` citation in the doc was mechanically resolved
(file exists → line in range → line contains the claimed token), every quoted GAMS block was
diffed against source, and every interface-variable attribution was checked against
`audit/integrated/depth_rolemap.json` plus a both-endpoints grep.

**Claims verified**: 118 (78 file:line citations, 11 verbatim equation/assignment blocks,
14 interface-variable role claims, 9 default-parameter values, 6 realization/set claims).

**Headline**: the doc is in good shape on formulas — **all 8 equation blocks and both
`preloop`/`presolve` assignment quotes match source character-for-character**, and 74 of 78
citations resolve exactly. The defects cluster in (a) one citation left stale by develop commit
`931db85c4`, (b) a DECLARED-vs-POPULATED line mix-up for `fm_carbon_density`, and (c) four
residual "static subsoil" statements that the doc's own R58 correction (at `:71-72`) says are
wrong and were left unpropagated.

---

## Confirmed bugs

### B1 — Major — `citation` — `module_59.md:544`

> **Step 4**: Write all output variables (`postsolve.gms:13-65`)

**Reality**: in `modules/59_som/cellpool_jan23/postsolve.gms` (68 lines) the R output section is
`START` marker at **:15**, assignments **:16-67**, `END` marker at **:68**. Line **13** is
`pcm_carbon_stock(j,land,"soilc",stockType) = vm_carbon_stock.l(j,land,"soilc",stockType);` — the
soil carry-forward, i.e. *the very line this same doc documents at `:191-195` as a functionally
significant bug fix*. The cited range is stale by exactly the +3 lines that commit `931db85c4`
(2026-06-25, "59_som: carry soil pcm_carbon_stock forward each timestep") inserted, and it also
truncates the last two output assignments (`:66-67`).

**Verify**:
```
$ git -C <develop> show --stat --oneline 931db85c4
931db85c4 59_som: carry soil pcm_carbon_stock forward each timestep
 modules/59_som/cellpool_jan23/postsolve.gms | 3 +++
 modules/59_som/static_jan19/postsolve.gms   | 3 ++-
$ sed -n '13p;15p;65p;67p;68p' modules/59_som/cellpool_jan23/postsolve.gms
13: pcm_carbon_stock(j,land,"soilc",stockType) = vm_carbon_stock.l(j,land,"soilc",stockType);
15: *#### R SECTION START (OUTPUT DEFINITIONS) ####
65: oq59_nr_som_fertilizer2(t,j,"lower") = q59_nr_som_fertilizer2.lo(j);
67: oq59_cost_scm(t,j,"lower")           = q59_cost_scm.lo(j);
68: *#### R SECTION END (OUTPUT DEFINITIONS) ####
```

**Fix**: insert a "Step 3b: carry the soil stock forward to the next timestep
(`postsolve.gms:13`)" ahead of Step 4, and renumber Step 4's citation to
`postsolve.gms:15-68`.

---

### B2 — Major — `citation` (DECLARE-vs-POPULATE) — `module_59.md:1080`

> | **M52** (carbon) | `fm_carbon_density` | declared `52_carbon/normal_dec17/input.gms:31` |

**Reality**: `fm_carbon_density` is **declared** at `modules/52_carbon/normal_dec17/input.gms:16`
(`table fm_carbon_density(t_all,j,land,c_pools) LPJmL carbon density for land and carbon pools (tC per ha)`).
Line **31** is a conditional **overwrite** of the forest slice
(`fm_carbon_density(t_all,j,land_forest,c_pools)$(... = 0) = fm_carbon_density(t_all,j,"other",c_pools);`)
— a POPULATE, not the declaration, 15 lines away from the real one.

**Verify**:
```
$ rg -n "fm_carbon_density" modules/52_carbon/normal_dec17/input.gms | head -3
16:table fm_carbon_density(t_all,j,land,c_pools) LPJmL carbon density for land and carbon pools (tC per ha)
22:$if "%c52_carbon_scenario%" == "nocc" fm_carbon_density(t_all,j,land,c_pools) = ...
31:fm_carbon_density(t_all,j,land_forest,c_pools)$(fm_carbon_density(...) = 0) = ...
```

The *module* attribution (M52 declares it) is correct — the rolemap agrees
(`fm_carbon_density → declared_in: 52_carbon, populated_by: ['52']`), only the line is wrong.

**Fix**: `declared 52_carbon/normal_dec17/input.gms:16 (a table)`.

---

### B3 — Major — `mechanism` — `module_59.md:182`, `:189`, `:352`, `:848`

Four surviving statements call the subsoil carbon **static**:

> `:182` "Total soil carbon = topsoil pool (dynamic) + subsoil reference (static)"
> `:189` "**CRITICAL**: Subsoil carbon is NOT modeled dynamically, only topsoil changes."
> `:352` "**Meaning**: Static subsoil carbon reference (not dynamically modeled)"
> `:848` "❌ Static reference value, not dynamically modeled"

**Reality**: `i59_subsoilc_density(t_all,j)` is time-indexed
(`modules/59_som/cellpool_jan23/declarations.gms:23`), computed at
`modules/59_som/cellpool_jan23/preloop.gms:12` as the difference of two **time-varying** inputs, and
read at the *current* timestep `sum(ct,i59_subsoilc_density(ct,j2))` in `q59_carbon_soil`
(`equations.gms:61-64`). At the shipped defaults `c59_som_scenario = "cc"`
(`config/default.cfg:1951`) and `c52_carbon_scenario = "cc"` (`config/default.cfg:1590`) neither
input is frozen, so the subsoil term **does** change over time and `:189`'s "only topsoil changes"
is false for a default run.

The doc **already knows this**: its own R58 correction at `:71-72` states the opposite and records
that the "static" wording previously misled a QA answerer into amplifying it to "static / derived
once". The correction was applied in one place and not propagated to the other four.

**Verify**:
```
$ sed -n '23p' modules/59_som/cellpool_jan23/declarations.gms
          i59_subsoilc_density(t_all,j)  Subsoil carbon density of a hectare of land (tC per ha)
$ sed -n '12p' modules/59_som/cellpool_jan23/preloop.gms
i59_subsoilc_density(t_all,j) = fm_carbon_density(t_all,j,"other","soilc") - f59_topsoilc_density(t_all,j);
$ grep -n 'c59_som_scenario\|c52_carbon_scenario' config/default.cfg
1590:cfg$gms$c52_carbon_scenario  <- "cc"   # def = "cc"
1951:cfg$gms$c59_som_scenario  <- "cc"   # def = "cc"
```

**Fix**: replace "static" with "exogenous — responds to climate but not to land use or management"
in all four places, and cross-link `:71-72`. Rewrite `:189` as: "Subsoil carbon does not respond to
land use or management; it follows the exogenous LPJmL reference and, at the `cc` default, varies
over time."
(*Tier note*: Major rather than Minor because the R58 note records measured downstream harm from
exactly this wording; a reviewer could reasonably score it Minor since "static" is true w.r.t.
land-use response.)

---

### B4 — Minor — `citation` — `module_59.md:71`

> ... and `c52_carbon_scenario = "cc"` (`:1587`)

**Reality**: `cfg$gms$c52_carbon_scenario <- "cc"` is at `config/default.cfg:1590`; line **1587** is
the comment `# *   options:   cc        (climate change)`. The *value* claim is correct; the line is
off by 3 and lands on a comment.

**Verify**: `grep -n "c52_carbon_scenario" config/default.cfg` → `1590:cfg$gms$c52_carbon_scenario  <- "cc"   # def = "cc"`

**Fix**: `(:1590)`.

---

### B5 — Minor — `citation` — `module_59.md:63`

> **both** switches default to 0 (`config/default.cfg:1975-1976`; `input.gms:11-12`)

**Reality**: the two assignments are at `config/default.cfg:1978-1979`
(`cfg$gms$s59_scm_target <- 0`, `cfg$gms$s59_scm_target_noselect <- 0`). Lines 1975-1976 are
comments. The `input.gms:11-12` half of the citation is correct.

**Verify**: `awk 'NR>=1974 && NR<=1979' config/default.cfg` →
`1974-1977` comments, `1978:cfg$gms$s59_scm_target <- 0   # def = 0`,
`1979:cfg$gms$s59_scm_target_noselect <- 0   # def = 0`.

**Fix**: `config/default.cfg:1978-1979`.

---

### B6 — Minor — `other` (parameter signature) — `module_59.md:558`

> Emission factor: `i51_ef_n_soil(i,n_pollutants_direct,"som")`

**Reality**: the parameter is 4-dimensional with a leading time index —
`i51_ef_n_soil(t,i,n_pollutants_direct,emis_source_n_cropsoils51)`
(`modules/51_nitrogen/rescaled_jan21/declarations.gms:20`) — and is used as
`sum(ct, i51_ef_n_soil(ct,i2,n_pollutants_direct,"som"))` inside `q51_emissions_som`
(`modules/51_nitrogen/rescaled_jan21/equations.gms:55-59`, the `"som"` term at `:58`).

**Verify**: `rg -n "i51_ef_n_soil" modules/51_nitrogen/rescaled_jan21/` (declaration at
`declarations.gms:20`; `"som"` use at `equations.gms:58`).

**Fix**: `i51_ef_n_soil(t,i,n_pollutants_direct,"som")`, and add the citation
`modules/51_nitrogen/rescaled_jan21/equations.gms:58` (equation `q51_emissions_som`).

---

### B7 — Minor — `citation` — `module_59.md:1004-1007`

> - `equations.gms` (103 lines) … `preloop.gms` (117 lines) … `presolve.gms` (34 lines) … `input.gms` (118 lines)

**Reality**: 102 / 116 / 33 / 117 — every count is +1. Confirmed with two independent methods; all
four files end with a newline, so `wc -l` is not undercounting.

**Verify**:
```
$ wc -l equations.gms preloop.gms presolve.gms input.gms   # 102 116 33 117
$ grep -c "" equations.gms preloop.gms presolve.gms input.gms  # 102 116 33 117
$ tail -c1 equations.gms | xxd -p  # 0a
```

**Fix**: 102 / 116 / 33 / 117. (The "8 equations" claim on the same line is **correct** —
`declarations.gms:28-35` declares exactly 8.)

---

### B8 — Minor — `attribution_read` — `module_59.md:1073` (and `:18`, `:22`)

> **Depends on** (5 modules, default realization) … Upstream {10, 29, 30, 45, 52}
> … "9 distinct connected modules (5 in / 5 out; M52 is on both sides)"

**Reality**: by the doc's **own** stated counting rule (`:20-22`: "a module is *connected* if the
default realization `cellpool_jan23` reads a variable it declares, or populates a variable it
consumes"), **M56 is also upstream**: `cellpool_jan23` reads `pcm_carbon_stock` — declared at
`modules/56_ghg_policy/price_aug22/declarations.gms:19` — on the RHS at
`preloop.gms:32` and `:35`, and reads `vm_carbon_stock.l` (declared
`56_ghg_policy/price_aug22/declarations.gms:34`) at `postsolve.gms:13`.

**The headline "9" survives**: {10,29,30,45,52,**56**} ∪ {11,50,51,52,56} = 9 distinct. What is
wrong is the split — it is **6 in / 5 out, with M52 *and* M56 on both sides**, not 5/5 with M52
alone.

**Verify**:
```
$ rg -oN "(vm_|pm_|fm_|im_|pcm_)[a-zA-Z0-9_]*" modules/59_som/cellpool_jan23/*.gms | sort -u
# external symbols read/populated: vm_area, vm_carbon_stock, vm_fallow, vm_land, vm_landexpansion,
# vm_lu_transitions, vm_treecover, pcm_carbon_stock, pcm_land, pm_avl_cropland_iso,
# pm_climate_class, pm_land_start, fm_carbon_density, fm_croparea
$ rg -n "pcm_carbon_stock" modules/56_ghg_policy/price_aug22/declarations.gms
19: pcm_carbon_stock(j,land,c_pools,stockType)  Carbon stock in vegetation soil and litter ...
```

**Caveat to carry into the fix** (do not drop it): the slices M59 reads are the `"soilc"` slices M59
itself populates, so this is a *declaration-container* dependency on M56, not a data hand-off from
M56. Say so explicitly, or the fix trades one misleading claim for another.

**Fix**: change "5 in / 5 out; M52 is on both sides" → "6 in / 5 out; M52 and M56 on both sides
(union still 9)", add an M56 row to the *Depends on* table with the caveat above, and update
`:22`'s upstream set to {10, 29, 30, 45, 52, 56}.

---

### B9 — Minor — `attribution_read` — `module_59.md:1076`, `:1078`

The *Depends on* table's "Variable(s) read" cells are incomplete for three modules:

| Module | Doc lists | Also read by `cellpool_jan23` | Evidence |
|---|---|---|---|
| M10 | `vm_land`, `pcm_land`, `pm_land_start`, `vm_lu_transitions` | **`vm_landexpansion`** | `equations.gms:91`; declared `10_land/landmatrix_dec18/declarations.gms:20` |
| M29 | `vm_treecover`, `vm_fallow` | **`pm_avl_cropland_iso`** | `preloop.gms:109-110`; rolemap `declared_in: 29_cropland` |
| M30 | `vm_area` | **`fm_croparea`** | `preloop.gms:17`; declared `30_croparea/detail_apr24/input.gms:76` |

`vm_landexpansion` is the sharpest case — the doc's *own* Section 9.2 (`:585-587`) lists it as an M10
input, so the table contradicts the prose four hundred lines earlier.

**Verify**: `rg -oN "(vm_|pm_|fm_|pcm_)[a-zA-Z0-9_]*" modules/59_som/cellpool_jan23/preloop.gms modules/59_som/cellpool_jan23/presolve.gms | sort -u`
→ `fm_carbon_density, fm_croparea, pcm_carbon_stock, pm_avl_cropland_iso, pm_climate_class, pm_land_start, vm_carbon_stock` (+ `pcm_land` in presolve).

**Fix**: add the three symbols to their rows.

---

### B10 — Minor — `set_membership` — `module_59.md:1046`

> **Not in** land, water, nitrogen (separate from soil N), or food balance

**Reality**: M59 *is* a term in the cropland nitrogen balance. `vm_nr_som_fertilizer(j2)` is summed
into `q50_nr_inputs` at `modules/50_nr_soil_budget/macceff_aug22/equations.gms:30` (equation opens
`:22`), which feeds `q50_nr_bal_crp` (`:14-16`); `vm_nr_som(j2)` drives `q51_emissions_som`
(`modules/51_nitrogen/rescaled_jan21/equations.gms:55-59`). The doc contradicts itself at `:887-890`
("Module 51 (Nitrogen) … Balance: Must maintain nitrogen conservation") and at `:560-563`.

**Verify**: `awk 'NR>=22 && NR<=32' modules/50_nr_soil_budget/macceff_aug22/equations.gms` →
line 30 = `+ sum(cell(i2,j2),vm_nr_som_fertilizer(j2))`.

**Fix**: replace with "Participates in the **nitrogen balance** via `vm_nr_som_fertilizer` →
`q50_nr_inputs` and `vm_nr_som` → `q51_emissions_som`; not in land, water or food balance."

---

### B11 — Minor — `attribution_read` — `module_59.md:570-573`

Section 9.1 lists **only M52** as the consumer of `vm_carbon_stock(j,land,"soilc",stockType)`.
M56 reads it directly in `q56_emis_pricing_co2`
(`modules/56_ghg_policy/price_aug22/equations.gms:19-22`, the term at `:22`), in parallel with M52 —
not routed through M52. The doc gets this right at `:26` and `:1068`; Section 9.1 was not updated by
the R58 pass.

**Verify**: `awk 'NR>=19 && NR<=22' modules/56_ghg_policy/price_aug22/equations.gms` →
`(pcm_carbon_stock(j2,land,c_pools,"actual") - vm_carbon_stock(j2,land,c_pools,"%c56_carbon_stock_pricing%"))/m_timestep_length`.
Rolemap: `vm_carbon_stock → read_by: ['52','56','59']`.

**Fix**: retitle to "To Modules 52 (Carbon) **and 56 (GHG policy)**" and note both read the `soilc`
slice independently (parallel, not serial).

---

### B12 — Informational — `formula` — `module_59.md:160`, `:459`

Both `` ```gams `` blocks render the lossrate as `i59_lossrate(t) = 1 - 0.85^m_yeardiff(t);`.
Source (`preloop.gms:45`) is `i59_lossrate(t)=1-0.85**m_yeardiff(t);` — GAMS exponentiation is `**`;
`^` is not GAMS syntax. Numerically identical, but the block is presented as a source quote.
(Prose uses of `^` at `:164-167` and `:345` are fine.)

**Fix**: `**` in the two fenced blocks.

---

### B13 — Informational — `other` (index set) — `module_59.md:328`, `:349`

Doc writes `f59_topsoilc_density(t,j)` and `i59_subsoilc_density(t,j)`; both are declared over
`t_all`, not `t` — `input.gms:77` (`parameters f59_topsoilc_density(t_all,j)`) and
`declarations.gms:23` (`i59_subsoilc_density(t_all,j)`). The doc's own `:71` uses `(t_all,j)`
correctly, so this is internal drift. `t_all` (all years) vs `t` (solved timesteps) is a real
distinction here because `m_fillmissingyears` (`input.gms:86`) operates on the full-year grid.

---

### B14 — Informational — `default_value` — `module_59.md:346`, `:861`

> **Default (5-year steps)**: ~0.5563 (55.6%) … "Annual convergence applied per timestep (5 years)"

The default timestep set is `cfg$gms$c_timesteps <- "coup2100"` (`config/default.cfg:133`), which is
5-yearly only to y2060 and **10-yearly thereafter** (`core/sets.gms:188`:
`/y1995,…,y2055,y2060,y2070,y2080,y2090,y2100/`). So `i59_lossrate` is ~0.5563 up to 2060 and
~0.8031 for the four post-2060 steps. The number is right, the "default = 5-year" framing is not.

**Fix**: "≈0.5563 on the 5-year steps (to y2060) and ≈0.8031 on the 10-year steps thereafter, under
the default `c_timesteps = "coup2100"`".

---

### B15 — Informational — `other` (units) — `module_59.md:35`

> `vm_cost_scm(j)` - Soil carbon management costs (USD17MER/yr)

`declarations.gms:41` gives **`mio. USD17MER per yr`**; the doc's own `:323` and `:1027` carry the
`mio.` The Quick Reference drops it — a 10⁶ discrepancy in the most-skimmed block of the doc.

---

### B16 — Informational — `citation` — `module_59.md:1108`

> **Changes Since Last Verification**: None (stable)   [with **Last Verified**: 2026-03-06]

Commit `931db85c4` (2026-06-25) modified `cellpool_jan23/postsolve.gms` and
`static_jan19/postsolve.gms`; the doc itself documents that change at `:191-197`. The footer
contradicts the body.

---

## What checked out clean (worth recording — this is where the doc is strong)

**All 8 equation quotes are character-exact** against
`modules/59_som/cellpool_jan23/equations.gms`, and every equation citation resolves:
`q59_som_target_cropland` `:20-27` ✓ · `q59_som_target_noncropland` `:31-34` ✓ ·
`q59_som_pool` `:46-52` ✓ · transition note `:54-56` ✓ · `q59_carbon_soil` `:61-64` ✓ ·
`q59_nr_som` `:69-75` ✓ · C:N comment `:76` ✓ · `q59_nr_som_fertilizer` `:81-84` ✓ ·
`q59_nr_som_fertilizer2` `:88-91` ✓ · 200 kg N comment `:93` ✓ · `q59_cost_scm` `:98-101` ✓.

**Every `preloop`/`presolve`/`postsolve` step citation resolves**: `preloop.gms` `:12`, `:14-17`,
`:19-20`, `:30-35`, `:31`, `:45`, `:52-55`, `:60-67`, `:73-90`, `:82`, `:88-90`, `:94-100`,
`:104-110`, `:112-116` ✓ · `presolve.gms` `:8-12`, `:14-18`, `:20-22`, `:24-26`, `:28`, `:31-33` ✓ ·
`postsolve.gms` `:8`, `:9`, `:10`, `:13` ✓ (only the `:13-65` range of B1 fails).

**Every `input.gms` citation resolves**: `:9` (`s59_nitrogen_uptake / 0.2 /`), `:11`, `:11-12`,
`:13` (2025), `:14` (2050), `:15` (65), `:18-40`, `:20-25`, `:43-46`, `:49-52`, `:55-58`,
`:61-70`, `:65-69`, `:70`, `:77-86`, `:84`, `:85` ✓. All six scalar defaults match both
`input.gms` and `config/default.cfg`.

**Cross-module citations verified correct**: `50_nr_soil_budget/macceff_aug22/equations.gms:30` ✓ ·
`56_ghg_policy/price_aug22/equations.gms:19` ✓ · `.../preloop.gms:10-11` ✓ · `.../postsolve.gms:8` ✓ ·
`.../declarations.gms:34` (`vm_carbon_stock`, positive variable) ✓ ·
`45_climate/static/input.gms:10` (`table pm_climate_class`) ✓ and its **four** read sites
`cellpool_jan23/preloop.gms:16,61,74,89` — exactly four, no more, no fewer ✓ ·
`10_land/landmatrix_dec18/declarations.gms` ✓ · `static_jan19/postsolve.gms:9` ✓ ·
`static_jan19/preloop.gms:11-12` ✓ · `static_jan19/equations.gms:23-24` (`vm_land_other`) ✓ ·
`59_som/cellpool_jan23/equations.gms:62` (`vm_carbon_stock` populated) ✓.

**Interface roles match the rolemap and both-endpoints greps**: `vm_cost_scm` → M11
(`11_costs/default/equations.gms:37`) ✓ · `vm_nr_som` → M51 ✓ · `vm_nr_som_fertilizer` → M50 ✓ ·
`vm_carbon_stock` declared M56 / populated M59 (`soilc` slice only) / read M52+M56 ✓ — the
"populating is not declaring" note at `:1070-1071` is exactly right.

**`:1085` "cellpool_jan23 does not read any M35 variable" — CONFIRMED, not a phantom.** Verified
with a positive control: the same `rg` pattern that returns nothing in `cellpool_jan23/*.gms`
returns `static_jan19/equations.gms:23-24` for `vm_land_other`. The only `cellpool_jan23` hit is in
`not_used.txt` (an explicit "not needed" manifest), which is not code.

**Also verified**: realization set is exactly `{cellpool_jan23, static_jan19}` (`module.gms:20-21`) ✓ ·
`noncropland59` members `{past, forestry, primforest, secdforest, other, urban}` (`sets.gms:10-11`) ✓ ·
climate zone sets and Köppen mapping (`sets.gms:19-20, 22-23, 27-60`), including the boreal
extension ✓ · all `ov*`/`oq*` output names in §12.2 ✓ · variable types (positive vs free) ✓ ·
convergence arithmetic (1−0.85⁵ = 0.5563, 1−0.85¹⁰ = 0.8031, 1−0.85²⁰ = 0.9612) ✓ ·
`s14_degradation` default 0 with the 8 % coming from `s14_yld_reduction_soil_loss = 0.08`
(`14_yields/managementcalib_aug19/input.gms:21`, gated at `preloop.gms:190`) ✓ ·
the R58 SCM capability-vs-default caveat at `:60-67` ✓ · the bug-fix note at `:197` matches commit
`931db85c4`'s own message ✓.

---

## Deferred (not scored — unverifiable, out of lens, or too weak to assert)

1. **Code comment disagrees with the doc, and the doc is right.**
   `modules/59_som/cellpool_jan23/preloop.gms:42` says the 15 %/yr lossrate results in "**44 %** in
   5 years"; the correct value is 1−0.85⁵ = 55.6 %, which is what the doc says at `:14` and `:165`.
   44 % is the *remaining* fraction (0.85⁵ = 0.4437). This is a **source-code** documentation defect,
   not a doc bug — flagging for the maintainers, no doc edit proposed.
2. `:1092` "Circular Dependencies: None (SOM dynamics are slow, no optimization feedbacks)".
   `vm_nr_som_fertilizer` is a free variable the LP chooses (two `=l=` bounds) that offsets
   inorganic fertilizer in `q50_nr_inputs`, and the `soilc` slice feeds `q56_emis_pricing_co2` — both
   are same-solve feedbacks. But "circular dependency" has a repo-specific meaning in
   `cross_module/circular_dependency_resolution.md` that I did not resolve; not asserting.
3. `:878-880` states the `s14_degradation` 8 % penalty without the default-OFF caveat that `:903`
   carries. The word "switch" arguably conveys conditionality; too weak to score.
4. Pseudocode discipline: the `` ```gams `` blocks at `:442`, `:480`, `:494`, `:502`, `:508`, `:514`,
   `:519`, `:541` use placeholder tokens (`land_area`, `carbon_density_primforest`,
   `climate_match × region_factor`, `×` for `*`) and silently drop the `$(… > 1e-10)` guards present
   in source. Not labeled as pseudocode. Class-level style issue, flagged not scored.
5. The IPCC factor tables (`f59_ch5_F_LU_2019reg.cs3`, `f59_ch5_F_MG.csv`, `f59_ch5_F_I.csv`,
   `f59_ch5_F_IRR.cs3`, `lpj_carbon_topsoil.cs2b`) are not in the worktree (only a `files`
   manifest), so the *numeric* factor claims at `:366` ("Perennial crops > annual crops") and the
   "= 1.0" reference values at `:371`/`:377` were **not** verified.
6. `:371`/`:377` cite `preloop.gms:52-53` / `:54-55` under the `f59_cratio_tillage` /
   `f59_cratio_inputs` headings, but those lines set `i59_tillage_share` / `i59_input_share` (the
   management *shares*), not the IPCC *factors*. Readable either way; not asserted as a bug.
7. `realization.gms:9` in source says "The **cellpool_aug23** realization" while the directory is
   `cellpool_jan23` — a code typo, not a doc bug.
8. Whether `Module_Dependencies.md:210`/`:322` were ever reconciled (`:23-25` says they are under a
   human-adjudication hold from R57) — out of scope for this doc.
