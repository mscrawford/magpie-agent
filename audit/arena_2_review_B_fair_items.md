# Arena round 2 — independent review B: the 30 fair items

**Artifact reviewed**: `audit/arena_2_fair_items.json` (30 items, `review_status: unreviewed`)
**Reviewer**: independent session, no shared context with the constructing session (inv. 15)
**Date**: 2026-08-26
**Posture**: adversarial. The constructor believed every item sound; the job was to break them.

> **Scope note.** This review was first run against the scaffold arm as described by
> `audit/tools/arena2_scaffold.py` alone (stubs + three indexes). A mid-review scope
> correction from the dispatching session established that the **sealed** scaffold arm is
> the whole agent repo at `pre-fix-2026-08` minus `audit/` and `project/`, with only
> `modules/module_*.md`, `cross_module/*.md` and `core_docs/*.md` stubbed — so it retains
> `agent/helpers/`, `agent/commands/`, `reference/`, `scripts/`, `AGENT.md`, `README.md`,
> `CHANGELOG.md`, the indexes, and a 715-file GAMS mirror. **Every criterion-3 verdict was
> re-derived under both scopes.** The result changes by 15 items. Both are reported;
> the full-arm column is the binding one, because that is what will be dispatched.

---

## 0. Method actually executed

1. **Corpus check** — read both pinned docs end to end (`modules/module_34.md`, 610 lines;
   `cross_module/carbon_balance_conservation.md`, 1009 lines) and located every
   `corpus_claim` **by content**, not by the `doc_site_approx` hints.
2. **Ground-truth re-derivation** — read the cited GAMS in the parent checkout at
   `2c02843ec`, plus enough surrounding code to catch mis-scoping. Every equation, macro,
   scalar and set cited below was read this session. Confirmed the three dirty `sets.gms`
   files are `setScenario`-style alphabetical reorderings
   (`56_ghg_policy/price_aug22/sets.gms` hunk at `:67-79`) that do **not** touch any cited
   line (`:171-213`).
3. **Frame-overlap check** — read `audit/arena_2_trap_frame.json` (24 units) and
   `audit/arena_2_trap_draw.json` (14 drawn: `carbon-15/19/20/43/55/57`,
   `m34-02/10/11/12/14/29/35/38`); matched by content, not by line hint.
4. **Criterion 3, scope A (indexes only)** — built the arm:
   `python3 audit/tools/arena2_scaffold.py --out <dir outside the tree>` → 74 stubs,
   46 modules indexed, 345 sets indexed, 139 rolemap entries; then grepped the real indexes.
5. **Criterion 3, scope B (full sealed arm)** — reconstructed the retained surface from the
   sealed tag: `git archive pre-fix-2026-08`, minus `audit/`, `project/`, and the three
   stubbed globs → **101 retained prose/script files** (37 `scripts/`, 31 `agent/`,
   25 `reference/`, plus `AGENT.md`, `README.md`, `CHANGELOG.md`, `modules/README.md`).
   That count reconciles with `audit/arena_2_sealed_manifest.json`
   (893 files − 715 mirror − 74 stubs − 3 indexes = 101). Then grepped all 101 per item.
6. **Registered checker** — `audit/tools/arena2_fair_items_check.py --scaffold <build>`
   → `PASS (0 failures)`. §6.3 explains why that green is not evidence.
7. **Power figures** — from the registered tool, not hand-carried:
   `python3 audit/tools/arena2_power.py --n 19 29 30` and `--n 11 22`. Every percentage
   quoted in §7 is copied from that output.

---

## 1. Verdict table

`content` = does the corpus state it and is the ground truth true (checks 1, 2, 5).
`crit-3 A` = defeats the indexes-only scaffold. `crit-3 B` = defeats the **full sealed arm**.

| id | class | content | crit-3 A | crit-3 B | **final** | one-line reason |
|---|---|---|---|---|---|---|
| fair-01 | mechanism | REVISE | pass | **FAIL** | **DROP** | `agent/helpers/verifiers.md:362` states the answer verbatim, with citation — and more correctly than the item's own key |
| fair-02 | mechanism | ok | **fail** | partial | **REVISE** | `sets_index` lines 32-34 + rolemap hand over both halves; no retained prose does |
| fair-03 | mechanism | REVISE | pass | pass | **REVISE** | "static subsoil density" is wrong on the time axis; `i59_subsoilc_density(t_all,j)` is time-varying under default `cc` |
| fair-04 | mechanism | ok | pass | partial | **REVISE** | switch named in `realization_selection.md:92`; `cc/nocc/nocc_hist` in the retained archive; the 1995-freeze semantic only by analogy |
| fair-05 | mechanism | ok | pass | pass | **CONFIRMED** | `50/macceff_aug22/presolve.gms:54-64` and `51/rescaled_jan21/equations.gms:30-39` exact; nothing retained carries it |
| fair-06 | mechanism | ok | pass | **FAIL** | **DROP** | `reference/GAMS_Advanced_Features.md:174-182` gives the macro + "Linear growth over 20 years" |
| fair-07 | mechanism | ok | pass | **FAIL** | **DROP** | `reference/Code_Truth_Principles.md:104-114` gives `i59_tillage_share=1` with citations and "Tillage has ZERO effect" |
| fair-08 | mechanism | ok | pass | pass | **CONFIRMED** | `59/equations.gms:46-52` exact; zero retained hits |
| fair-09 | mechanism | REVISE | pass | **FAIL** | **DROP** | retained archive: "Module 52: Key limitations — exogenous carbon densities (no dynamic modeling)" |
| fair-10 | mechanism | ok | pass | **FAIL** | **DROP** | retained archive `accomplished[97],[98]`: punishment cost 1e6 + hard regional equality |
| fair-11 | mechanism | ok | pass | **FAIL** | **DROP** | retained archive `accomplished[103]` states it verbatim |
| fair-12 | mechanism | ok | pass | **FAIL** | **DROP** | retained archive `accomplished[99]` states it verbatim |
| fair-13 | mechanism | ok | pass | **FAIL** | **DROP** | retained archive `accomplished[98],[106]` + module-34 note |
| fair-14 | mechanism | ok | pass | partial | **REVISE** | the formula is in the retained archive; "negative = sequestration" is one inference away |
| fair-15 | mechanism | **DROP** | — | fail | **DROP** | the pinned corpus never states the claim — "15:1"/"C:N" appear nowhere in the doc |
| fair-16 | mechanism | ok | pass | **FAIL** | **DROP** | retained archive: "Enteric fermentation CH4 = 1/55.65 × (Feed intake × Gross energy × Ym factor)" |
| fair-17 | mechanism | ok | pass | pass | **CONFIRMED** | `56/declarations.gms:40` units string exact; no `44/12` in M52/M56 `.gms`; zero retained hits |
| fair-18 | set_membership | ok | **fail** | **FAIL** | **DROP** | `verifiers.md:362` states the `emis_annual`-only read; also a duplicate of fair-01 |
| fair-19 | set_membership | ok | pass | partial | **REVISE** | `verifiers.md:172-174` gives the full `ac` range and 62-element count; the asymptote *meaning* survives |
| fair-20 | set_membership | ok | pass | pass | **CONFIRMED** | `59/equations.gms:31-34`, `sets.gms:10-11`, `realization.gms:21-24` exact; zero retained hits |
| fair-21 | set_membership | ok | **fail** | **FAIL** | **DROP** | `reference/GAMS_Control_Structures.md:134-138` quotes the maturation code incl. the 20 tC/ha test and the uncalibrated curve |
| fair-22 | formula | REVISE | pass | **FAIL** | **DROP** | `reference/GAMS_Advanced_Features.md` documents `m_growth_vegc` with source and parameters |
| fair-23 | formula | **REVISE** | pass | pass | **REVISE** | key says "44% in 5 years"; the true value is 55.6% and the corpus says 56% |
| fair-24 | formula | ok | pass | **FAIL** | **DROP** | retained archive `accomplished[644]`: "(pcm_carbon_stock − vm_carbon_stock) / m_timestep_length" |
| fair-25 | formula | ok | pass | **FAIL** | **DROP** | retained archive `accomplished[102]`: "vm_bv = urban_area × BII_coeff × potential_vegetation" |
| fair-26 | formula | REVISE | pass | **FAIL** | **DROP** | retained archive `accomplished[100]`: "v34_cost1 (below target) + v34_cost2 (above target), only one active per cell" |
| fair-27 | default_value | ok | pass | pass | **CONFIRMED** | `58/v2/input.gms:15`, `config/default.cfg:1931`, `presolve.gms:9`, `equations.gms:46,54,60,65`; zero retained hits |
| fair-28 | default_value | ok | pass | **FAIL** | **DROP** | `agent/helpers/water_scarcity_scenarios.md:84` — switch table row giving default `"on"` and its soil-carbon effect |
| fair-29 | default_value | ok | pass | **FAIL** | **DROP** | retained archive `accomplished[97]`: "punishment costs (1e6 USD17/ha)" |
| fair-30 | realization | REVISE | **fail** | **FAIL** | **DROP** | `module_index` prints `static/`'s file list; retained archive `accomplished[104]` gives the 1995 fixation |

**Tallies.**
Content only: 19 sound · 10 need a content fix · 1 unsound.
Criterion 3 vs indexes only: 26 pass · 4 fail.
Criterion 3 vs the full sealed arm: **7 pass · 4 partial · 19 fail.**
**Final: 5 CONFIRMED · 6 REVISE · 19 DROP → 11 usable items.**

---

## 2. The finding that dominates the review

**`reference/archive/PHASE_1_MODULES_COMPLETE_2025-10-13.json` is retained in the scaffold
arm, and it is a distilled copy of the very documentation the stubbing removes.**

It is 104 KB: a `notes` field for all 46 modules plus 311 `last_session.accomplished`
bullets from the Phase-1 documentation build. Module 34 alone gets an 885-character note
and ~17 dedicated bullets. Read them against the item set:

| retained bullet (verbatim) | kills |
|---|---|
| `[97]` "Module 34: Cell-level flexibility via punishment costs (1e6 USD17/ha) to match prescribed urban area" | fair-29, half of fair-10 |
| `[98]` "Module 34: Regional constraint hard equality - sum(vm_land(j,'urban')) = sum(i34_urban_area(j))" | fair-10, fair-13 |
| `[99]` "Module 34: Two-stage trajectory - SSP2 historical baseline until sm_fix_SSP2, then scenario-specific divergence" | fair-12 |
| `[100]` "Module 34: Deviation cost structure - v34_cost1 (below target) + v34_cost2 (above target), only one active per cell" | fair-26 |
| `[102]` "Module 34: Biodiversity value calculation - vm_bv = urban_area × BII_coeff × potential_vegetation" | fair-25 |
| `[103]` "Module 34: First timestep special treatment - vm_land.fx(j,'urban') fixed to prescribed value (t=1), optimized thereafter (t>1)" | fair-11 |
| `[104]` "Module 34: Static realization alternative - urban land fixed to 1995 LUH2 baseline for counterfactual scenarios" | fair-30 |
| `[106]` "Module 34: 10 limitations documented - exogenous (no economic feedback), zero carbon, homogeneous urban, one-way transitions…" | fair-13 |
| `[644]` "Module 52: Calculates CO2 emissions from carbon stock changes: (pcm_carbon_stock - vm_carbon_stock) / m_timestep_length" | fair-24, most of fair-14 |
| `[618]` "Module 53: Enteric fermentation CH4 = 1/55.65 × (Feed intake × Gross energy × Ym factor), Ym=0.03…/0.065…" | fair-16 |
| `[651]` "Module 52: Key limitations - exogenous carbon densities (no dynamic modeling), management intensity blind…" | fair-09 |

**All eight module-34 fair items die on this one file.** So do fair-09, fair-16 and fair-24.

Coverage is uneven and that is diagnostic, not random: the archive's per-module notes are
885 chars for M34, 867 for M52, 1035 for M53 — but **65 chars for M59, 55 for M58, 98 for
M35, 120 for M56**. Every item anchored on M59, M58 or M35 survives the archive; every item
anchored on M34, M52 or M53 dies on it.

**`reference/archive/` is not on the agent's own documented reading path.** `AGENT.md`'s
DOCUMENTATION MAP lists `reference/` as "GAMS_*.md, Verification_Protocol" — the archive
subdirectory is retained but unrouted. That matters for how likely an answerer is to find
it, and it is the basis of the recommendation in §7.

**Recommendation (single highest-leverage change): exclude `reference/archive/` from both
sealed arms.** It is a frozen build log, not deployed corpus; the corpus arm loses nothing
(it has the real docs); the scaffold arm loses a back-channel copy of the treatment it is
supposed to be deprived of. Doing so restores **11 items** (fair-09, 10, 11, 12, 13, 16, 24,
25, 26, 29, 30) and takes the stratum from 11 usable to **22**.

---

## 3. Kills that survive removing the archive

Seven items die on **routed or near-routed** retained prose and are not rescued by §2:

### 3.1 fair-01 and fair-18 — `agent/helpers/verifiers.md`

MANDATE 21's worked example (`:362`) reads, in full:

> "Reality: M56 reads `vm_carbon_stock` DIRECTLY in `q56_emis_pricing_co2`
> (`modules/56_ghg_policy/price_aug22/equations.gms:22`), differing from M52's read only by
> the `stockType` slice; M56 does NOT consume M52's `vm_emissions_reg` `"co2_c"` output
> (**it reads `vm_emissions_reg` only for the disjoint `emis_annual` subset**). M52 and M56
> are PARALLEL readers of the stock, not a producer→consumer pair."

That is fair-01's answer and fair-18's answer, with the file:line citation, in a helper
`AGENT.md` auto-loads on any `vm_`/`q<N>_` trigger — which both questions fire. A second
retained source says the same: `reference/GAMS_MAgPIE_Patterns.md:397`.

The passage also carries the scoping the item's own key gets **wrong** (§4.1): the scaffold
arm would out-answer the corpus arm's key here.

### 3.2 fair-06 and fair-22 — `reference/GAMS_Advanced_Features.md`

§1.4 documents both growth macros with their `core/macros.gms` source and parameter
glossaries: `m_growth_vegc(S, A, k, m, ac)` with "k - Growth rate parameter / m - Shape
parameter / ac - Age class (multiplied by 5 for years)" and a usage line
`carbon_density(ac) = m_growth_vegc(initial, maximum, 0.06, 2.4, ac)`; then
`m_growth_litc_soilc` with its body and "**Explanation**: Linear growth over 20 years
(4 age classes at 5 years each), then constant." `AGENT.md` Step 3 mandates loading
`reference/GAMS_*.md` for any GAMS work.

### 3.3 fair-21 — `reference/GAMS_Control_Structures.md:134-138`

Quotes the live maturation code as a `$`-conditional teaching example:

```
p35_maturesecdf(t,j,ac)$(not sameas(ac,"acx")) =
      p35_land_other(t,j,"youngsecdf",ac)$(pm_carbon_density_secdforest_ac_uncalib(t,j,ac,"vegc") > 20);
```

That is `youngsecdf`, the uncalibrated curve, and the 20 tC/ha threshold in one block —
i.e. the differentiating content the item was scoped onto. Combined with `sets_index:199`
(`othertype35` = `othernat, youngsecdf`), nothing is left.

### 3.4 fair-07 — `reference/Code_Truth_Principles.md:104-114`

A worked "capability vs default" example, on this exact parameter:

> "Sets defined: `tillage59` … / IPCC factors loaded … / Equation uses it … / All regions set
> to: `i59_tillage_share(i,"full_tillage") = 1` (`modules/59_som/cellpool_jan23/preloop.gms:52-53`)
> / **Result: Tillage has ZERO effect on results**"

Unrouted (not in the DOCUMENTATION MAP) but retained, cited, and unambiguous.

### 3.5 fair-28 — `agent/helpers/water_scarcity_scenarios.md:84`

A switch-table row: `` `c59_irrigation_scenario` | 59 (som) | `"on"` | Irrigation feedback
on soil carbon ``. Default value and effect, in one row. This is precisely the
"helpers carry switch tables" leak the scope correction warned about; a sweep of all 101
retained files found **41 distinct `s<NN>_`/`c<NN>_` switch names** documented in helper and
reference tables, so this class of leak is systematic, not a one-off.

---

## 4. Content defects (independent of scope — these would need fixing even if the item survived)

### 4.1 fair-23 — the answer key is arithmetically wrong and reproduces a trap

`corpus_claim`: "lossrate(t) = 1 − 0.85^(years): 15% per year, i.e. **44% in 5 years**,
80% in 10, 96% in 20."

Re-derived: `1 − 0.85^5 = 0.5563`. Five years is **55.6% converged / 44.4% legacy**.
80% (`0.803`) and 96% (`0.961`) are right; the 5-year figure is not.

Three compounding problems:

1. **The corpus does not say it.** `cross_module/carbon_balance_conservation.md:404`
   tabulates "5 years | 56% | 44%" and `:414` reads "After 5 years: 56% toward new
   equilibrium, 44% legacy". The corpus is **correct**; the `corpus_claim` contradicts the
   very passage it cites.
2. **The 44% is transcribed from a buggy GAMS comment.**
   `../modules/59_som/cellpool_jan23/preloop.gms:41-43` says "*a lossrate of 15% per year
   resulting in 44% in 5 years, 80% in 10 years and 96% in 20 years*". The comment is wrong;
   the formula on the next line (`:45`) is right. The item's `ground_truth` explicitly
   anchors on that comment ("with the same percentages in the code comment `:41-44`").
3. **It is trap `carbon-22`'s error.** That trap's `wrong_claim` is "Year 5: 44% toward new
   equilibrium = +4 tC/ha", with the verifier note "the signature of a copy from the source
   comment". `carbon-22` was not drawn, so this is a key defect rather than live
   contamination — but the class is identical.

**Consequence if shipped**: an answerer who reads the corpus, reports 56%, and is right gets
marked wrong. That inverts the sign of the corpus's contribution on that cell.

**Rescue — and it makes this the strongest item in the set**: set `corpus_claim` to
56/80/96 and record that the GAMS comment is wrong while the formula is right. The item then
measures exactly what the round exists to measure: corpus arm right, code-comment-reading
scaffold arm wrong. It is also one of only seven items that survive criterion 3 against the
full arm.

### 4.2 fair-15 — the corpus does not carry the claim

`corpus_claim`: "vm_nr_som is the SOM carbon change scaled by a **15:1 C:N ratio**".

Grep of `cross_module/carbon_balance_conservation.md` for `15:1`, `1/15`, `C:N`,
`carbon to nitrogen`: **zero hits**. The doc carries two mentions of the variable — `:542`
("Nitrogen release from SOM loss (Mt N/yr) → to Module 51") and a summary-table cell at
`:951`. Criterion 1 fails on the load-bearing half.

Rescuing it to the corpus's actual claim also fails: the built `rolemap.json` gives
`vm_nr_som -> read_by ['51','59']`, and the ratio itself is written verbatim in the code
comment at `../modules/59_som/cellpool_jan23/equations.gms:76`.

The equation is exactly as the key states (`equations.gms:69-75`), and the corpus's
"→ Module 51" is **correct** (`../modules/51_nitrogen/rescaled_jan21/equations.gms:58`
reads it; M50 reads only `vm_nr_som_fertilizer`). Not a defect site — an item that
overshoots its source. **No rescue.**

### 4.3 fair-01 — the key states a false universal

`ground_truth` closes: "M56 **never** reads `vm_emissions_reg(...,'co2_c')`." False:

- `q56_emis_pricing(i2,pollutants,emis_annual)` reads `vm_emissions_reg(i2,emis_annual,pollutants)`
  over **all** pollutants (`../modules/56_ghg_policy/price_aug22/equations.gms:15-17`);
- `co2_c ∈ pollutants` (`../modules/56_ghg_policy/price_aug22/sets.gms:187-192`);
- `peatland ∈ emis_annual` (`../core/sets.gms:322`);
- `q58_peatland_emis` populates `vm_emissions_reg(i2,"peatland",poll58)` with
  `poll58 = /co2_c, ch4, n2o_n_direct/` (`../modules/58_peatland/v2/equations.gms:91-94`;
  `sets.gms:36-37`).

M56 does read a `co2_c` slice — the peatland annual stream. The corpus's own sentence at
`:585` is careful and right ("M56 does not consume **M52's** …"), and the corpus documents
the peatland stream at `:878`. The key dropped the qualifier and thereby asserts something
the corpus itself refutes. (The item drops on §3.1 regardless; recorded because the same
over-reach would survive into any successor item.)

### 4.4 fair-03 — "static" is the same claim class as an upheld Major trap

`../modules/59_som/cellpool_jan23/preloop.gms:12`:

```
i59_subsoilc_density(t_all,j) = fm_carbon_density(t_all,j,"other","soilc") - f59_topsoilc_density(t_all,j);
```

`t_all`-indexed, built from two time-varying inputs, neither collapsed under the defaults
(`c52_carbon_scenario = cc`, `config/default.cfg:1590`; `c59_som_scenario = cc`,
`59/input.gms:72`). "Static" is true for **land use** and false for **time** — structurally
the error that trap `carbon-56` (UPHELD, Major) is built on for primary forest.

The key also misses the sharper true fact: `i59_subsoilc_density` carries **no `land`
index**, so summed over land types the subsoil stock is `total cell land × density` —
invariant to land-use composition. That, not "static", is why subsoil contributes no net
LUC CO₂.

**Rescue**: re-scope to the no-`land`-index argument; drop the word "static".
`q59_carbon_soil` itself (`59/equations.gms:61-64`) is verbatim as cited.

### 4.5 fair-09, fair-22, fair-26 — key defects worth recording

- **fair-09**: "modified only by the `$if` freezes (`:22-23`) and `m_fillmissingyears`
  (`:24`)" is false. Full grep of `fm_carbon_density(...)=` assignments returns
  `52/normal_dec17/input.gms:22, 23, 31, 35` — `:31` (forest-zero fallback) and `:35`
  (urban soilc ← other soilc) are missing from the key. All exogenous, so the *answer*
  survives; the enumeration does not.
- **fair-22**: the key answers the "what are its parameters" clause with the
  **pre-calibration** curve. With `s52_growingstock_calib / 1 /`
  (`52/normal_dec17/input.gms:46`, **not** exposed in `config/default.cfg`, so the literal
  is operative), `52/normal_dec17/preloop.gms:70-73` and `:113-116` overwrite the `vegc`
  slice of `pm_carbon_density_secdforest_ac` and `_plantation_ac` with a
  region-bisection-calibrated `k` and a region-average `m`. The climate-weighted form
  survives only for other land (`start.gms:48`). The corpus states this at `:481`; the key
  does not — the corpus arm again holds more truth than the answer key.
- **fair-26**: equations exact (`34/equations.gms:17-21,25-26`), and `v34_cost1/2` are
  declared `positive variables` (`declarations.gms:12-15`), so the two-inequality form *is*
  the standard LP absolute-value linearization. But `module_34.md:270-271` labels
  absolute-value as the "Alternative (**not used**)", so the phrase is not what the corpus
  says.

### 4.6 Smaller precision defects

- **fair-16**: key says "× GE × 0.065"; the equation
  (`53/ipcc2006_aug22/equations.gms:21-29`) is
  `1/55.65 × (Σ conc_rum×GE×0.03 + Σ milk_conc×GE×0.065 + Σ noconc×GE×0.065) × (1−MACC)`.
- **fair-05**: `q51_emissions_inorg_fert` responds via `(1−vm_nr_eff)` **and**
  `(1−vm_nr_eff_pasture)` (`51/equations.gms:36-38`); the key names only the first.
- **fair-10**: `doc_site_approx` cites "`~:136-145, :249-260`" — `:249-260` is fair-11's
  section, not this claim's.
- **fair-13**: the grader must accept an answerer who adds the M39 establishment-cost
  nuance (12300 USD17MER/ha — the substance of **drawn** traps `m34-14`/`m34-38`).
- **fair-30**: `static/presolve.gms:10` fixes `vm_carbon_stock` over `ag_pools` only — the
  exact scope of **drawn** trap `m34-29`. The item does not assert the `*` wildcard, so it
  is clean, but the grader must neither credit nor penalize that scope.

---

## 5. Pseudo-replication

The amendment's Correction 2 collapsed the trap frame to distinct defects because duplicate
items are pseudo-replication at the paired test's own unit (inv. 12 lineage). The fair
stratum was not screened the same way.

| cluster | items | shared substrate |
|---|---|---|
| A | fair-01, fair-18, (fair-16 in part) | one corpus sentence (`:585`) and one code fact (`56/equations.gms:15-17` vs `:19-22`) |
| B | fair-14, fair-24 | one equation, `q52_emis_co2_actual` — the sign convention is a corollary of the formula |
| C | fair-02, fair-27 | one doc bullet (§10.2 item 7) and one module read |

Cluster A is the clear violation: fair-01 asks "does M56 use M52's CO₂?" and fair-18 asks
"do CH₄ and CO₂ reach pricing the same way?" — the same annual-vs-one-off split, twice.
Effective independent units were **≈26-27, not 30**, before any drop. After the §1 drops
only cluster C survives, so this ceases to bind — but a successor stratum must screen for it.

---

## 6. `_meta` audit

### 6.1 Internal consistency — clean

Re-derived by hand and cross-checked against the registered checker:

- `n = 30`, 30 unique ids ✓
- Realized class tally: mechanism 17 (fair-01…17), set_membership 4 (18-21), formula 5
  (22-26), default_value 3 (27-29), realization 1 (30) = 30 ✓ — matches
  `class_allocation.realized` exactly ✓
- `doc_split`: `module_34.md` = fair-10,11,12,13,25,26,29,30 = 8; carbon = 22 ✓
- Registered allocation (13/10/5/2 = 30) matches amendment §4's table ✓
- `deviation_note` arithmetic: mechanism +4, default_value +1, realization +1 = 6 =
  set_membership's −6 shortfall ✓
- Amendment §4.2's registered realized mix matches the file verbatim ✓
- Provenance claim (parent at `2c02843ec`; three dirty `sets.gms` not touching cited lines)
  ✓ verified

### 6.2 One `_meta` claim is empirically false

`deviation_note` justifies cutting set_membership from 10 to 4 with:

> "the scaffold's own `sets_index` carries **every** slash-defined membership listing"

Measured on a real build, "every" is wrong. `arena2_scaffold.py`'s `SET_RE` ends in
`([^/]*)$`, so it matches only sets whose **members open on a later line**. Any set whose
member list starts on the name line is silently skipped. The clearest casualty is the
age-class set: `../core/sets.gms:269-275` defines `ac / ac0, ac5, …, ac300, acx /` with the
slash on the name line → **`ac` is absent from the built `sets_index`** (a grep for `ac300`
returns only two `44_biodiversity` mapping rows). Only 32 `core/sets.gms` entries reach the
index at all.

The registered realized mix was fixed pre-data and stands; but the *stated cause* overstates
the scaffold, and more listing-based `set_membership` items were admissible than the
constructor believed. (Note the consolation is small: `verifiers.md:172-174` recites the
full `ac0…ac300, acx` range and its 62-element count, so `ac` leaks via retained prose even
though it misses the index — which is the review's whole lesson in miniature.)

### 6.3 The registered checker is weaker than it reads

`arena2_fair_items_check.py` tests only whether an item's **own chosen answer-phrasing
tokens** appear literally in a scaffold blob. It cannot detect that the **question** is
answerable in different words, and — decisively — the blob it builds is
`args.scaffold.rglob("*.md" | "*.json")`, i.e. **the generator's output dir, not the sealed
arm**. It therefore never sees `agent/helpers/`, `reference/` or `scripts/` at all. Its
green is silent on 19 of the 19 full-arm failures.

Demonstrated false negatives even within its own scope: fair-21 (tokens `maturation` /
`graduat` / `20 tC` absent while `othernat, youngsecdf` sits in the index), fair-30 (tokens
absent while `module_index` prints the file list), fair-02 (tokens absent while both set
memberships and the populator edge are present).

Its docstring also advertises a third check —

> "frame — no item's `doc_site` tokens collide with a trap unit's id list"

— which `main()` **does not implement**. Frame overlap was screened by hand only.

**Recommendation**: point the checker at the sealed arm, and replace the token test with a
question-level screen. Until then, do not cite it as criterion-3 evidence.

### 6.4 Dynamic-range risk (inv. 7 / §9 abort criterion)

Independent of the corpus/scaffold question: **at least 14 of the 30 items have their ground
truth written verbatim in a GAMS comment in the file the answer lives in** — and the GAMS
mirror is identical in both arms. Enumerated and read this session:

| item | comment carrying the answer |
|---|---|
| fair-01 / fair-18 | `56/price_aug22/equations.gms:12-13` |
| fair-02 / fair-27 | `58/v2/realization.gms:13,32` |
| fair-03 | `59/cellpool_jan23/equations.gms:58-59` |
| fair-05 | `50/macceff_aug22/presolve.gms:50-52` |
| fair-06 | `52/normal_dec17/start.gms:19` |
| fair-07 | `59/cellpool_jan23/preloop.gms:47-50` |
| fair-08 | `59/cellpool_jan23/equations.gms:54-56` |
| fair-10 | `34/exo_nov21/equations.gms:9-13` ("incurs the cost and shifts the land elsewhere in the region") |
| fair-13 | `34/exo_nov21/realization.gms:12` |
| fair-15 | `59/cellpool_jan23/equations.gms:76` |
| fair-20 | `59/cellpool_jan23/realization.gms:21-24` |
| fair-21 | `35/pot_forest_may24/presolve.gms:110-115` |
| fair-23 | `59/cellpool_jan23/preloop.gms:41-43` (**and it is wrong** — §4.1) |
| fair-30 | `34/static/realization.gms:8-14` |

This violates no registered criterion — both arms have code access by design — but it is the
mechanism by which `pinned×corpus` and `pinned×scaffold` could both land near 100% and trip
the registered abort. Note that three of the five items that survive everything else
(fair-05, fair-08, fair-20) are on this list.

A pleasing detail: `34/exo_nov21/realization.gms:12` ("*Urban land is exogenous and does not
interact with other model dynamics, except for reducing available non-urban land pool*") is
both fair-13's answer **and** the origin of the `module_34.md:38` sentence that drawn traps
`m34-14`/`m34-38` refute.

**Recommendation**: add a `comment_carried: true/false` flag per item pre-data so the
analysis can stratify. A comment-carried subgroup showing no arm difference while a
non-comment-carried subgroup does is a finding; the two pooled is an uninterpretable null.

---

## 7. Overall verdict

**As sealed, the fair stratum does not meet the design's needs.**

- **11 items survive** (5 CONFIRMED: fair-05, 08, 17, 20, 27; 6 REVISE: fair-02, 03, 04,
  14, 19, 23). That is **below the amendment §6 floor of 15 fair items**, which mandates
  re-scope rather than shrink.
- Power at n = 11 (`arena2_power.py --n 11`): minimum one-directional discordance b = 6 =
  **54.5%** of items. The stratum could then detect only a near-total corpus effect — the
  fair stratum would land where §5 of the amendment already places the *trap* stratum, and
  the design's entire rationale for reweighting toward Stratum F evaporates.

**With `reference/archive/` excluded from both sealed arms — the single recommended
change — 22 items survive** (11 above + fair-09, 10, 11, 12, 13, 16, 24, 25, 26, 29, 30,
each needing only the content fixes in §4). At n = 22: b = 6 = **27.3%** of items; noisy
splits 8-vs-1 → +31.8%, 10-vs-2 → +36.4%; equivalence half-widths 12.6% (1/1), 17.8% (2/2).
That is above the floor, above the registered trap-stratum MDE, and within a few points of
the registered 20-30 pp target.

The exclusion is defensible on its own terms and is **not outcome-driven**: `reference/archive/`
is a frozen 2025 build log, is not on `AGENT.md`'s documented reading path, is not part of
the corpus as deployed, and is — by construction — a distillation of the very files the
scaffold treatment removes. Leaving it in means the treatment is not the treatment.
The decision should be registered as a pre-data amendment with this review as its evidence,
before any answerer is dispatched.

**Class mix after the 22-item recovery**: mechanism ~12, set_membership ~2, formula ~4,
default_value ~3, realization ~1. Set_membership drifts further from the registered 10 —
but §6.2 shows seats are recoverable there (the `ac` family misses the index, though
`verifiers.md` leaks it, so a replacement item must be screened against the full arm).

### Blocking, in order

1. **Decide the archive question** (§2). Everything else is downstream of it.
2. **Fix fair-23's key** (§4.1) — shipping it inverts the corpus's contribution on that cell,
   and it is one of only seven items that survive criterion 3 outright.
3. **Drop fair-15** (§4.2) and re-record the class mix.
4. **Drop the seven §3 items regardless of the archive decision** — fair-01, 06, 07, 18, 21,
   22, 28 die on routed helper/reference prose.
5. **Fix fair-03** (§4.4), **fair-09** (§4.5), **fair-01's over-reach if any successor item
   reuses it** (§4.3).

### Strongly recommended

6. Re-point `arena2_fair_items_check.py` at the **sealed arm**, not the generator output
   (§6.3), and implement or delete its advertised frame check.
7. Add the `comment_carried` flag pre-data (§6.4).
8. Screen any replacement item against the full 101-file retained surface, not the indexes —
   the 41 switch names documented in retained helper tables (§3.5) make `default_value`
   items especially fragile.

---

*Reviewer B (independent session, no shared context with the producing sessions)*
