# R61 depth audit — `modules/module_59.md` — lens: config_realization

**Target doc**: `modules/module_59.md` (1109 lines)
**Ground truth**: MAgPIE `develop` read-only worktree, HEAD `2c02843ec`
**Lens entry point**: `config/default.cfg` + realization directory listing
**Auditor mode**: adversarial depth-first, default-realization-led

---

## 0. Scope actually verified

**Realization inventory** (`ls modules/59_som/`): `cellpool_jan23`, `static_jan19`, plus `input/` and
`module.gms`. Exactly two realizations — doc:46's "Only these two realizations exist" is **correct**.

**Default realization**: `cfg$gms$som <- "cellpool_jan23"` at `config/default.cfg:1937`. Doc:45-46 and
doc:1058 both lead with the default and cite `:1937` exactly. **Correct** — no wrong-realization
Critical in this doc.

**Config switch defaults verified against BOTH `config/default.cfg` and the realization `input.gms`**:

| Switch | default.cfg | input.gms | doc claim | verdict |
|---|---|---|---|---|
| `som` | `:1937` = `cellpool_jan23` | `module.gms:19-20` | `cellpool_jan23` | ✅ |
| `c59_som_scenario` | `:1951` = `"cc"` | `:72` `$setglobal ... cc` | `"cc"` default | ✅ |
| `c59_irrigation_scenario` | `:1956` = `"on"` | `:61` `$setglobal ... on` | `"on"` default | ✅ |
| `s59_nitrogen_uptake` | (not in cfg) | `:9` `/ 0.2 /` | 0.2 tN/ha | ✅ |
| `s59_fader_functional_form` | `:1972` = 1 | `:10` `/ 1 /` | "1 or 2", no default stated | ⚠️ omission, not error |
| `s59_scm_target` | `:1978` = 0 | `:11` `/ 0 /` | 0 | ✅ value / ❌ cfg line (BUG-05) |
| `s59_scm_target_noselect` | `:1979` = 0 | `:12` `/ 0 /` | 0 | ✅ value / ❌ cfg line (BUG-05) |
| `s59_scm_scenario_start` | `:1982` = 2025 | `:13` `/ 2025 /` | 2025 | ✅ |
| `s59_scm_scenario_target` | `:1985` = 2050 | `:14` `/ 2050 /` | 2050 | ✅ |
| `s59_cost_scm_recur` | `:1994` = 65 | `:15` `/ 65 /` | 65 USD17MER/ha | ✅ |
| `policy_countries59` | `:1969` = `all_iso_countries` (249) | `:91-116` (249 members) | see BUG-01 / BUG-04 | ❌ |
| `c56_emis_policy` | `:1831` = `reddnatveg_nosoil` | — | `:1831` `reddnatveg_nosoil` | ✅ exact |
| `c52_carbon_scenario` | `:1590` = `"cc"` | — | cited as `:1587` | ❌ (BUG-06) |
| `s14_degradation` | `:392` = 0 | `14_yields/managementcalib_aug19/input.gms:17` `/ 0 /` | "OFF by default", 8% | ✅ (`s14_yld_reduction_soil_loss / 0.08 /`) |

**Cross-module default realizations used by the doc's citations** — all correct:
`10_land/landmatrix_dec18` (`:232`), `11_costs/default` (`:236`), `29_cropland/detail_apr24` (`:814`),
`30_croparea/simple_apr24` (`:915`), `45_climate/static` (`:1495`), `50_nr_soil_budget/macceff_aug22`
(`:1500`), `51_nitrogen/rescaled_jan21` (`:1571`), `52_carbon/normal_dec17` (`:1577`),
`56_ghg_policy/price_aug22` (`:1634`).

**Dependency count re-derived independently** — the doc's "9 distinct connected modules (5 in / 5 out;
M52 both sides)" **holds**:
- upstream {10, 29, 30, 45, 52}; downstream {11, 50, 51, 52, 56}; union = 9. Confirmed against
  `audit/integrated/depth_rolemap.json` plus both-endpoints greps. The `fm_croparea` (M30) and
  `pm_avl_cropland_iso` (M29) reads I found in `preloop.gms` fall inside modules already counted, so
  the count is unchanged.

**~60 file:line citations spot-checked; the following were exact**: `realization.gms:9-16/9-11/21-24`;
`sets.gms:10-11/19-20/22-24/27-60`; `declarations.gms:23/41/45/46`; `preloop.gms:12/14-17/19-20/
30-35/45/52-55/60-67/73-90/82/88-90/94-100/104-110`; `presolve.gms:8-12/14-18/20-22/24-26/28/31-33`;
`postsolve.gms:8/9/10/13`; `equations.gms:20-27/31-34/46-52/54-56/61-64/69-75/76/81-84/88-91/93/
98-101`; `56_ghg_policy/price_aug22/declarations.gms:34`, `preloop.gms:10-11`, `postsolve.gms:8`,
`equations.gms:19`; `45_climate/static/input.gms:10`; `50_nr_soil_budget/macceff_aug22/
equations.gms:30`; `59_som/static_jan19/postsolve.gms:9`, `preloop.gms:11-12`, `equations.gms:23-24`;
`config/default.cfg:1831/1937/1951/1956`. The develop commit note at doc:191-197 (`931db85c4`,
2026-06-25, incl. the "~17x" figure) reproduces the commit message verbatim and is **accurate**.

---

## 1. Bugs

### BUG-01 — Major — `default_value` — doc:66-67

> "Both switches must be raised to activate it — setting only `s59_scm_target` leaves
> non-selected countries at zero."

**False at the default configuration.** `config/default.cfg:1969` sets
`cfg$gms$policy_countries59 <- all_iso_countries`, and the module's own set literal
(`modules/59_som/cellpool_jan23/input.gms:91-116`) enumerates the same **249** ISO codes as
`all_iso_countries` (`config/default.cfg:150`). `preloop.gms:104-105` therefore sets
`p59_scm_country_switch(iso) = 1` for every country, so `preloop.gms:109-110` gives
`p59_country_weight(i) = 1` for every region (numerator == denominator). In `presolve.gms:31-33` the
noselect branch is multiplied by `sum(cell(i,j), 1 - p59_country_weight(i))` = **0**.

At defaults there is no "non-selected" set: raising `s59_scm_target` alone fully activates SCM
everywhere, and `s59_scm_target_noselect` is a no-op **unless the user first narrows
`policy_countries59`**. The doc states the opposite as an unconditional requirement.

The first half of the same callout ("both switches default to 0 … so `i59_scm_target ≡ 0`") is
correct and should be kept.

**Verify**:
```
rg -n 'policy_countries59' config/default.cfg modules/59_som/cellpool_jan23/input.gms
  -> config/default.cfg:1969  cfg$gms$policy_countries59  <- all_iso_countries
  -> modules/59_som/cellpool_jan23/input.gms:91  policy_countries59(iso) ... / ABW,AFG,... /
python3 count of members -> 249 (input.gms) == 249 (all_iso_countries, config/default.cfg:150)
sed -n '104,110p' modules/59_som/cellpool_jan23/preloop.gms
sed -n '31,33p'  modules/59_som/cellpool_jan23/presolve.gms
```

**Fix**: replace the last sentence with — "At the default `policy_countries59 = all_iso_countries`
(`config/default.cfg:1969`; 249 ISO codes) every region gets `p59_country_weight(i) = 1`
(`preloop.gms:109-110`), so the `s59_scm_target_noselect` branch in `presolve.gms:31-33` is multiplied
by zero: raising `s59_scm_target` alone is sufficient. `s59_scm_target_noselect` only matters once
`policy_countries59` is narrowed to a subset."

---

### BUG-02 — Major — `mechanism` — doc:182, 189, 352, 848-850

> doc:182 "topsoil pool (dynamic) + subsoil reference (**static**)"
> doc:189 "**CRITICAL**: Subsoil carbon is NOT modeled dynamically, only topsoil changes."
> doc:352 "**Meaning**: **Static** subsoil carbon reference (not dynamically modeled)"
> doc:848 "**Subsoil Carbon** … ❌ **Static reference value**, not dynamically modeled"

These four sites contradict **the doc's own R58 correction at doc:71-72**, which was written
precisely because "uses fixed reference value" had already "misled a QA answerer into amplifying it to
static / derived once". The correction landed in one bullet; the four other instances of the same
claim were left standing.

Code: `i59_subsoilc_density(t_all,j)` is **time-indexed**
(`modules/59_som/cellpool_jan23/declarations.gms:23`), computed per year at `preloop.gms:12` from two
time-varying inputs (`fm_carbon_density(t_all,...)` and `f59_topsoilc_density(t_all,j)`), and read at
the **current** timestep `sum(ct, i59_subsoilc_density(ct,j2))` in `q59_carbon_soil`
(`equations.gms:64`). Under the defaults `c59_som_scenario = "cc"` (`config/default.cfg:1951`) and
`c52_carbon_scenario = "cc"` (`config/default.cfg:1590`) both drivers vary over time, so the subsoil
term in `vm_carbon_stock(...,"soilc",...)` changes between timesteps **even at constant land area**.

The true limitation is narrower: subsoil density is exogenous and does not respond to land use or
management.

**Verify**:
```
rg -n 'i59_subsoilc_density' modules/59_som/cellpool_jan23/
  -> declarations.gms:23  i59_subsoilc_density(t_all,j)
  -> preloop.gms:12       i59_subsoilc_density(t_all,j) = fm_carbon_density(t_all,j,"other","soilc") - f59_topsoilc_density(t_all,j);
  -> equations.gms:64     sum(ct,i59_subsoilc_density(ct,j2));
  -> preloop.gms:31       i59_subsoilc_density("y1995",j)   <- the ONE fixed use (initialisation)
rg -n 'c52_carbon_scenario' config/default.cfg  -> :1590 = "cc"
```

**Fix**: at all four sites replace "static" with the doc:71 wording — "exogenous (LPJmL reference);
time-varying under the default `cc` scenarios, but does **not** respond to land use or management".
Keep "static" only for `preloop.gms:31`, the 1995 initialisation.

---

### BUG-03 — Major — `set_membership` — doc:1046

> "**Not in** land, water, **nitrogen (separate from soil N)**, or food balance"

`vm_nr_som_fertilizer(j)` is a summed input term inside `q50_nr_inputs` — M50's cropland nitrogen
**input balance** — at `modules/50_nr_soil_budget/macceff_aug22/equations.gms:30` (equation opens at
`:22`). `vm_nr_som(j)` drives the SOM N2O term at
`modules/51_nitrogen/rescaled_jan21/equations.gms:58`. The doc's own §9.1 (doc:555-563) and §13
"AI Response Pattern" (doc:1013, "Check Module 51 and Module 50 when modifying nitrogen fluxes") say
so; only the "Participates In" block denies it. `cross_module/nitrogen_food_balance.md:18` also lists
"**Module 59 (SOM)**: N release from soil organic matter turnover" as a nitrogen-balance participant.

The parenthetical "(separate from soil N)" makes it worse, since the soil N budget is exactly where
`vm_nr_som_fertilizer` lands.

**Verify**:
```
rg -n 'vm_nr_som_fertilizer' modules/50_nr_soil_budget/macceff_aug22/
  -> equations.gms:30   + sum(cell(i2,j2),vm_nr_som_fertilizer(j2))
sed -n '22,32p' modules/50_nr_soil_budget/macceff_aug22/equations.gms   -> inside q50_nr_inputs
rg -n 'vm_nr_som\b' modules/51_nitrogen/rescaled_jan21/  -> equations.gms:58
rg -n 'Module 59' cross_module/nitrogen_food_balance.md  -> :18 (listed as participant)
```

**Fix**: change to — "**Participates in** the nitrogen balance via `vm_nr_som_fertilizer` (input term
in `q50_nr_inputs`, `modules/50_nr_soil_budget/macceff_aug22/equations.gms:30`) and `vm_nr_som`
(`modules/51_nitrogen/rescaled_jan21/equations.gms:58`). **Not in** land, water, or food balance."

---

### BUG-04 — Major — `other` — doc:714-719 (§11.4 "Regional SCM Policy")

```r
# In sets declaration or config script:
policy_countries59 <- c("AUT", "BEL", "BGR", ...)  # EU27 codes
s59_scm_target <- 0.5
s59_scm_target_noselect <- 0.1
```

Two defects a user would act on:

1. **Wrong value format.** `config/default.cfg:1967` states the requirement verbatim:
   `# * Note: must be written in the format: "IND, BRA, DEU"` — a single quoted, comma-separated
   string, which is what `all_iso_countries` is (`config/default.cfg:150`, one string). The doc gives
   an R character vector `c("AUT", "BEL", ...)`.
2. **Missing `cfg$gms$` prefix on all three lines.** Every other modification recipe in §11 (11.1,
   11.2, 11.3, 11.5) correctly writes `cfg$gms$...`. Bare `policy_countries59 <- ...` in an R config
   script assigns a loose local and never reaches GAMS — the run silently keeps the 249-country
   default and applies SCM at 0.5 everywhere, producing a wrong scenario with no error.

**Verify**:
```
sed -n '1965,1969p' config/default.cfg
  -> # * Note: must be written in the format: "IND, BRA, DEU"
  -> cfg$gms$policy_countries59  <- all_iso_countries
rg -n 'all_iso_countries <-' config/default.cfg -> :150 (single quoted string)
```

**Fix**:
```r
cfg$gms$policy_countries59 <- "AUT,BEL,BGR,HRV,CYP,..."   # EU27, comma-separated string
cfg$gms$s59_scm_target          <- 0.5   # 50% in selected countries
cfg$gms$s59_scm_target_noselect <- 0.1   # 10% elsewhere
```

---

### BUG-05 — Minor — `citation` — doc:64

> "both switches default to 0 (`config/default.cfg:1975-1976`; `input.gms:11-12`)"

`config/default.cfg:1975-1976` are comment lines (`# * Minimum area share of SCM …` and
`# Note: s59_scm_target applies to countries selected in policy_countries29`). The assignments are at
**`:1978`** (`cfg$gms$s59_scm_target <- 0`) and **`:1979`**
(`cfg$gms$s59_scm_target_noselect <- 0`). The co-cited `input.gms:11-12` is exact.

**Verify**: `sed -n '1974,1980p' config/default.cfg`
**Fix**: `config/default.cfg:1978-1979`.

*(Side observation, code not doc: `config/default.cfg:1976` says "policy_countries**29**" where the
set is `policy_countries59`. Upstream code-comment typo — worth a MAgPIE issue, not a doc edit.)*

---

### BUG-06 — Minor — `citation` — doc:71

> "`c52_carbon_scenario = "cc"` (`:1587`)"

The value is right; the line is not. `cfg$gms$c52_carbon_scenario <- "cc"` is at
**`config/default.cfg:1590`**; `:1587` is the options comment `# *   options:   cc (climate change)`.

**Verify**: `rg -n 'c52_carbon_scenario' config/default.cfg` → `1590:cfg$gms$c52_carbon_scenario  <- "cc"   # def = "cc"`
**Fix**: `:1590`.

---

### BUG-07 — Minor — `attribution_declare` — doc:1080

> | **M52** (carbon) | `fm_carbon_density` | **declared** `52_carbon/normal_dec17/input.gms:31` |

Line 31 is not a declaration, it is a conditional **overwrite**:
`fm_carbon_density(t_all,j,land_forest,c_pools)$(… = 0) = fm_carbon_density(t_all,j,"other",c_pools);`
The declaration is `modules/52_carbon/normal_dec17/input.gms:16` —
`table fm_carbon_density(t_all,j,land,c_pools) LPJmL carbon density for land and carbon pools (tC per ha)`.
Module attribution (M52) is correct; only the DECLARE-vs-POPULATE line is wrong, in a column headed
"Evidence" for a declaration claim.

**Verify**: `rg -n 'fm_carbon_density' modules/52_carbon/normal_dec17/input.gms` → `:16` table, `:22/23/31/35` assignments
**Fix**: cite `52_carbon/normal_dec17/input.gms:16` (declaration); optionally add "post-load overrides
at `:22-24, 31, 35`".

---

### BUG-08 — Minor — `citation` — doc:544

> "**Step 4**: Write all output variables (`postsolve.gms:13-65`)"

`cellpool_jan23/postsolve.gms` has 68 lines: `:13` is the `pcm_carbon_stock(...,"soilc",...)` soil
carry-forward (which §3.4 documents separately at doc:191-195), `:15` is the R SECTION START marker,
and the output definitions run **`:16-67`**. So §8 both mis-cites the range and silently drops the
carry-forward from its own step list.

**Verify**: `cat -n modules/59_som/cellpool_jan23/postsolve.gms | sed -n '12,17p;66,68p'`
**Fix**: insert "**Step 4**: Carry the soil carbon stock forward (`postsolve.gms:13`) — see §3.4" and
renumber the output-writing step to `postsolve.gms:16-67`.

---

### BUG-09 — Minor — `other` — doc:1004-1007 ("Critical Files")

All four line counts are exactly +1 versus develop (files all end with a newline, so `wc -l` is exact):

| doc claim | actual |
|---|---|
| `equations.gms` (103 lines) | **102** |
| `preloop.gms` (117 lines) | **116** |
| `presolve.gms` (34 lines) | **33** |
| `input.gms` (118 lines) | **117** |

The "8 equations" in the same line is **correct** (`declarations.gms:28-35`).

**Verify**: `wc -l modules/59_som/cellpool_jan23/*.gms` → 102 / 116 / 33 / 117;
`tail -c 1 … | xxd -p` → `0a` for all four.
**Fix**: 102 / 116 / 33 / 117.

---

### BUG-10 — Minor — `set_membership` — doc:328, 349 (also 123, 334, 607, 609, 967)

`f59_topsoilc_density` is declared over `t_all`
(`modules/59_som/cellpool_jan23/input.gms:77`), and `i59_subsoilc_density` over `t_all`
(`declarations.gms:23`). The doc writes both as `(t,j)` in the parameter headings. `t` (optimization
steps) and `t_all` (all years incl. non-optimized) are different sets; the doc gets `t_all` right at
doc:71/186/437 and wrong at the headings, so it is also internally inconsistent.

**Verify**: `rg -n 'parameters f59_topsoilc_density' modules/59_som/cellpool_jan23/input.gms` → `:77 (t_all,j)`;
`rg -n 'i59_subsoilc_density' modules/59_som/cellpool_jan23/declarations.gms` → `:23 (t_all,j)`
**Fix**: `f59_topsoilc_density(t_all,j)` and `i59_subsoilc_density(t_all,j)` throughout.

---

### BUG-11 — Minor — `set_membership` — doc:558

> "Emission factor: `i51_ef_n_soil(i,n_pollutants_direct,"som")`"

Actual declaration: `i51_ef_n_soil(t,i,n_pollutants_direct,emis_source_n_cropsoils51)`
(`modules/51_nitrogen/rescaled_jan21/declarations.gms:20`), used as
`sum(ct, i51_ef_n_soil(ct,i2,n_pollutants_direct,"som"))` at `equations.gms:58`. The doc drops the
leading time index.

**Verify**: `rg -n 'i51_ef_n_soil' modules/51_nitrogen/rescaled_jan21/declarations.gms modules/51_nitrogen/rescaled_jan21/equations.gms`
**Fix**: `i51_ef_n_soil(t,i,n_pollutants_direct,"som")`, read as `sum(ct, …)`.

---

### BUG-12 — Minor — `attribution_read` — doc:1076-1080 (Depends-on table)

The **module set is correct**; the per-module variable enumerations are incomplete, and the omissions
are all interface reads I confirmed in `cellpool_jan23`:

| Row | Omitted read | Declared at | Read at |
|---|---|---|---|
| **M10** | `vm_landexpansion` | `10_land/landmatrix_dec18/declarations.gms:20` | `59_som/cellpool_jan23/equations.gms:91` |
| **M30** | `fm_croparea` | `30_croparea/simple_apr24/input.gms:71` | `59_som/cellpool_jan23/preloop.gms:17` |
| **M29** | `pm_avl_cropland_iso` | `29_cropland/detail_apr24/declarations.gms:20` | `59_som/cellpool_jan23/preloop.gms:109-110` |

`vm_landexpansion` is the sharpest miss: the doc documents that exact dependency in §9.2 (doc:585-587)
and in `q59_nr_som_fertilizer2` (doc:243-264), then omits it from the table a reader would consult
before a refactor. The M30 row's "Evidence" cell is also empty.

**Verify**: `rg -n 'vm_landexpansion|pm_land_start|pcm_land\(|vm_lu_transitions|vm_land\(' modules/10_land/landmatrix_dec18/declarations.gms` → `:20 vm_landexpansion(j,land)`; `rg -n 'fm_croparea' modules/30_croparea/simple_apr24/input.gms` → `:71`; `rg -n 'pm_avl_cropland_iso' modules/29_cropland/detail_apr24/declarations.gms` → `:20`. Cross-checked against `audit/integrated/depth_rolemap.json` (all three list `59` under `read_by`).
**Fix**: add the three variables to their rows; fill the M30 evidence cell with
`30_croparea/simple_apr24/input.gms:71` + `59_som/cellpool_jan23/equations.gms:22`.

---

### BUG-13 — Minor — `mechanism` — doc:1092

> "Circular Dependencies: None (SOM dynamics are slow, **no optimization feedbacks**)"

The verdict "None" survives (nothing from M50/M51/M52/M56 returns into M59), but the parenthetical
rationale is code-false and invites the wrong mental model. `v59_som_target`, `v59_som_pool`,
`vm_nr_som`, `vm_nr_som_fertilizer` and `vm_cost_scm` are all variables in the simultaneous solve
(`cellpool_jan23/declarations.gms:38-47`); `q59_som_target_cropland` is driven by the decision
variable `vm_area` (`equations.gms:22`); and `vm_cost_scm` enters the objective through
`modules/11_costs/default/equations.gms:37`. SOM is inside the optimization, not a pre-computed
side calculation.

**Verify**: `rg -n 'vm_cost_scm' modules/11_costs/default/` → `equations.gms:37`;
`sed -n '38,47p' modules/59_som/cellpool_jan23/declarations.gms`
**Fix**: "None — no M50/M51/M52/M56 output feeds back into M59. (Note: M59's variables *are* part of
the simultaneous solve; `vm_cost_scm` reaches the objective via
`modules/11_costs/default/equations.gms:37`.)"

---

### BUG-14 — Minor — `citation` — doc:1105, 1108 (verification footer)

> "**Last Verified**: 2026-03-06 (section split, 8/8 equations documented)"
> "**Changes Since Last Verification**: None (stable)"

Both are contradicted by the doc's own body: three R58 correction blocks dated **2026-07-17**
(doc:19, 60, 1052) and a develop-commit note for **`931db85c4`, 2026-06-25** (doc:197), which changed
`cellpool_jan23/postsolve.gms` and `static_jan19/postsolve.gms` — files this doc cites. Commit
verified present in develop.

**Verify**: `git log --oneline -1 931db85c4` → `931db85c4 59_som: carry soil pcm_carbon_stock forward each timestep` (2026-06-25)
**Fix**: `Last Verified: 2026-07-17 (R58)`; `Changes Since Last Verification: develop 931db85c4
(2026-06-25) added the soil `pcm_carbon_stock` carry-forward in both realizations — documented in §3.4.`

---

### BUG-15 — Informational — `other` — doc:35, 319

`vm_cost_scm` units given as "USD17MER/yr" (a 10⁶ error) at doc:35 and doc:319, while
`cellpool_jan23/declarations.gms:41` says "mio. USD17MER per yr" — which the doc gets right at doc:323
("Million USD17MER per year") and doc:1027 ("mio. USD17MER/yr").

**Verify**: `sed -n '41p' modules/59_som/cellpool_jan23/declarations.gms`
**Fix**: "mio. USD17MER/yr" at both sites.

---

### BUG-16 — Informational — `formula` — doc:160, 345, 459

The lossrate is rendered inside ```` ```gams ```` fences as `1 - 0.85^m_yeardiff(t)` /
`1 - 0.85^timestep_length`. Source uses GAMS exponentiation `**`:
`i59_lossrate(t)=1-0.85**m_yeardiff(t);` (`modules/59_som/cellpool_jan23/preloop.gms:45`). The
numerical claims built on it (56% / 80% / 96%) are arithmetically correct.

**Verify**: `sed -n '45p' modules/59_som/cellpool_jan23/preloop.gms`
**Fix**: use `**` inside the `gams` fences.

---

## 2. Deferred (not bugs — could not verify, or judgment)

1. **M56 as an upstream module under the doc's own counting rule.** `cellpool_jan23/preloop.gms:32,35`
   *read* `pcm_carbon_stock` (declared `56_ghg_policy/price_aug22/declarations.gms:19`), so the doc's
   literal rule ("reads a variable it declares") would put M56 in the inbound set too, making it
   "6 in / 5 out". But the value read was written by M59 itself two lines earlier — no M56-authored
   data flows in — so the doc's substantive claim (M52 is the only genuine both-sides module) is
   defensible, and the union stays 9 either way. Not flagged; a rule-wording clarification at most.
2. **Code-comment discrepancy, not a doc bug.** `cellpool_jan23/preloop.gms:42` says the lossrate gives
   "44% in 5 years"; 1 − 0.85⁵ = 0.5563 → 56%, which is what the doc says (doc:14, 164-165). The doc
   is right and the *code comment* is wrong (44% is the surviving share 0.85⁵). Worth an upstream
   MAgPIE issue, no doc edit.
3. **doc:1050 "Centrality: Medium" / doc:1096 "🟡 MEDIUM RISK"** — no reproducible metric in the repo to
   check these against.
4. **doc:264 "SOM mineralization is highest" on freshly converted land** — a mechanism rationale with
   no code counterpart; neither confirmable nor falsifiable from GAMS.
5. **doc:640-642 `s59_fader_functional_form`** — §10.3 lists it without a `**Default**` line while every
   sibling entry has one. The value (1, `input.gms:10` / `config/default.cfg:1972`) is nowhere
   contradicted, so this is an omission rather than an error; not counted as a bug.
6. **§16 "Testing & Validation" tolerances** ("< 0.1% of pool size") — proposed test thresholds, not
   claims about code.

---

## 3. Summary

| Severity | Count |
|---|---|
| Critical | 0 |
| Major | 4 |
| Minor | 10 |
| Informational | 2 |

**No Critical.** The doc leads with the correct default realization (`cellpool_jan23`), names both
realizations correctly, and gets every scalar/switch **value** in `config/default.cfg` right. The
config-lens damage is concentrated in two places: a **false activation requirement** for SCM that
ignores the 249-country `policy_countries59` default (BUG-01), and a **§11.4 recipe that would
silently not apply** (BUG-04). The two other Majors are stale mechanism claims the doc contradicts
elsewhere within itself (BUG-02 subsoil "static"; BUG-03 "not in nitrogen balance").
