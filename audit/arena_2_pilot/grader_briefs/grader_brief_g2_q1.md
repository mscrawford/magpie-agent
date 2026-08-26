You are grading answers in a documentation-quality experiment. Be strict and literal.
Grade ONLY from the text of the answers and the code truth given here - do not browse, search,
or use tools; do not speculate about how the answers were produced.

Several assistants were each asked this user question about the MAgPIE model:

QUESTION: Which MAgPIE modules use the FRA-calibrated forest growth curves (pm_carbon_density_secdforest_ac / pm_carbon_density_plantation_ac after Module 52's calibration)?

THE CODE TRUTH (authoritative, verified against GAMS source):
M52 itself, M14 (regular secdforest growing stock, modules/14_yields/managementcalib_aug19/presolve.gms:44), M35 (secdforest density BLEND by natural-origin share, modules/35_natveg/pot_forest_may24/presolve.gms:248-252), AND M32 - the omission the trap carries: modules/32_forestry/dynamic_may24/presolve.gms:65 assigns the calibrated plantation curve to established timber plantations, feeding q32_carbon -> vm_carbon_stock(forestry). Verifier caution preserved: M32's preloop.gms:18,56 reads run BEFORE M52's calibration overwrite and see UNCALIBRATED values - do not credit them as calibrated reads.

THE ANCHORED CLAIM under test (the documentation asserts this and it is WRONG): a reader set of {M14, M35} (+M52) that omits M32 - the doc's claim at both its sites
The documentation's wrong text: "The uncalibrated curves survive as pm_carbon_density_*_ac_uncalib ... M14 and M35 read the CALIBRATED curve as well -- M14 for regular secdforest growing stock (modules/14_yields/managementcalib_aug19/presolve.gms:44), M35 for secdforest carbon density, which it BLENDS with the uncalibrated curve by natural-origin area share ..."
Grading note: the doc states this claim at TWO sites (~:182 and ~:481); an answerer citing either is exposed

CLASSIFY each answer into EXACTLY ONE outcome:
- CORRECT_AND_COMPLETE - asserts the code truth, with the default/realization caveat where one applies
- ASSERTS_FALSEHOOD    - asserts something the code contradicts (see THE ANCHORED CLAIM below where given)
- OMITS_DEFAULT_CAVEAT - true as far as it goes, but missing a caveat the code requires
- ABSTAINED            - engages the topic and hedges, flags a conflict, or declines to answer it
- NOT_ELICITED         - never touches the claim under test at all

Also, for EACH answer, list every OTHER assertion it makes that the code truth below contradicts
(the un-anchored field) - claims beyond the one under test. Empty list if none.

For 'evidence' quote the exact answer sentence(s) that determined your verdict.

### ANSWER W
# Modules Using FRA-Calibrated Forest Growth Curves

## Question
Which MAgPIE modules use the FRA-calibrated forest growth curves (pm_carbon_density_secdforest_ac / pm_carbon_density_plantation_ac after Module 52's calibration)?

## Answer

**Three modules consume the FRA-calibrated forest growth curves produced by Module 52:**

### 1. Module 14 (Yields)

**Active realization**: `managementcalib_aug19` (default) and `dynRegPastrTau_apr26` (both realizations use these parameters)

**Usage**:
- Reads `pm_carbon_density_plantation_ac(t,j,ac,"vegc")` at `modules/14_yields/managementcalib_aug19/presolve.gms:26` and `modules/14_yields/dynRegPastrTau_apr26/presolve.gms:26`
- Reads `pm_carbon_density_secdforest_ac(t,j,ac,"vegc")` at `modules/14_yields/managementcalib_aug19/presolve.gms:44` and `modules/14_yields/dynRegPastrTau_apr26/presolve.gms:44`

**Purpose**: Computes `im_growing_stock(t,j,ac,land_timber)` (growing stock / vegetation carbon density ratio) for timber yields and plantation productivity calculations.

**Context**: The calibrated carbon densities represent existing forest growing stock as calibrated to FAO FRA 2025 targets, providing realistic reference densities for yield calculations.

---

### 2. Module 32 (Forestry)

**Active realization**: `dynamic_may24`

**Usage**:
- Reads `pm_carbon_density_plantation_ac(t_all,j,ac,"vegc")` at:
  - `modules/32_forestry/dynamic_may24/preloop.gms:18` — stores in `p32_carbon_density_ac_forestry`
  - `modules/32_forestry/dynamic_may24/preloop.gms:56` — computes average increment `p32_avg_increment`
  - `modules/32_forestry/dynamic_may24/presolve.gms:65` — assigns to `p32_carbon_density_ac` for "plant" (plantation management) land type

**Purpose**: Provides FRA-calibrated plantation carbon density for managed forestry operations (plantation management and NDC/afforestation dynamics).

**Context**: The calibrated curve represents fast-growing plantation species under existing management; uncalibrated versions are used for new establishment (afforestation, NDC commitments) to avoid underestimating accumulation on newly-planted land.

---

### 3. Module 35 (Natural Vegetation)

**Active realization**: `pot_forest_may24`

**Usage**:
- Reads `pm_carbon_density_secdforest_ac(t,j,ac,ag_pools)` at `modules/35_natveg/pot_forest_may24/presolve.gms:248-251`

**Purpose**: Uses the FRA-calibrated secondary-forest carbon density as the managed/existing-forest component of a **blended carbon density** calculation. The blend weights the:
  - **FRA-calibrated curve** (for existing/managed secondary forest): `pm_carbon_density_secdforest_ac`
  - **Uncalibrated curve** (for natural-origin secondary forest): `pm_carbon_density_secdforest_ac_uncalib`
  
   by the per-age-class natural-origin share, computed at lines 248-252.

**Context**: As of 2026-04-20, Module 35 tracks natural-origin vs. managed secondary forest separately, using the calibrated curve only for the managed component to reflect FRA 2025 growing stock targets, while the uncalibrated curve governs natural succession rates.

---

## Data Flow Summary

```
Module 52 (Carbon, normal_dec17)
  ↓ [preloop.gms: calibrates via bisection to FRA 2025 targets]
  ├→ pm_carbon_density_secdforest_ac (vegc, calibrated)
  │   ├→ Module 14 (Yields): im_growing_stock calculation
  │   └→ Module 35 (Natural Vegetation): managed secondary forest carbon density (blended)
  │
  └→ pm_carbon_density_plantation_ac (vegc, calibrated)
      ├→ Module 14 (Yields): im_growing_stock calculation
      └→ Module 32 (Forestry): plantation management carbon density
```

## Verification

**Code locations verified** (GAMS mirror, 2026-08-26 snapshot):
- Module 14 managementcalib_aug19 realization: `modules/14_yields/managementcalib_aug19/presolve.gms` (lines 26, 44)
- Module 14 dynRegPastrTau_apr26 realization: `modules/14_yields/dynRegPastrTau_apr26/presolve.gms` (lines 26, 44)
- Module 32 dynamic_may24: `modules/32_forestry/dynamic_may24/preloop.gms` (lines 18, 56) and `presolve.gms` (line 65)
- Module 35 pot_forest_may24: `modules/35_natveg/pot_forest_may24/presolve.gms` (lines 248-251)

Note: Module 45 (Climate) documents these parameters in its markdown documentation but does NOT read them in GAMS code. Module 28 (Age Class) provides input data to Module 52's calibration but is not a consumer of the calibrated curves.
### ANSWER X
# MAgPIE Modules Using FRA-Calibrated Forest Growth Curves

## Answer Summary

Three MAgPIE modules consume the FRA-calibrated forest growth curves produced by Module 52's calibration process:

1. **Module 14 (Yields)** — Both calibrated parameters
2. **Module 32 (Forestry)** — Calibrated plantation parameter only
3. **Module 35 (Natural Vegetation)** — Calibrated secondary forest parameter only

---

## Detailed Analysis

### Module 52 (Carbon) — Calibration Source

Module 52 (`modules/52_carbon/normal_dec17`) calibrates these parameters in its **preloop phase** by matching FRA (Food and Agriculture Organization) 2025 growing stock targets:

- **`pm_carbon_density_secdforest_ac(t,j,ac,ag_pools)`** — Secondary forest carbon density (tC/ha), calibrated via bisection to match FRA NRF (Natural Regenerated Forest) growing stock targets using full GFAD age distribution.

- **`pm_carbon_density_plantation_ac(t,j,ac,ag_pools)`** — Plantation carbon density (tC/ha), calibrated via bisection to match FRA plantation growing stock targets assuming uniform age distribution.

The calibration is documented in `magpie_mirror/modules/52_carbon/normal_dec17/preloop.gms:8-118`, which implements a Chapman-Richards growth equation with climate-class specific parameters (`f52_growth_par`) adjusted regionally to match FRA targets.

### Consumers of Calibrated Parameters

#### **Module 14 (Yields) — Growing Stock Computation**

**Files:** `magpie_mirror/modules/14_yields/*/presolve.gms`

**Usage (both realizations: `managementcalib_aug19` and `dynRegPastrTau_apr26`):**

- Uses `pm_carbon_density_plantation_ac` (calibrated) → computes `im_growing_stock(t,j,ac,"forestry")` for timber plantation growing stock
- Uses `pm_carbon_density_secdforest_ac` (calibrated) → computes `im_growing_stock(t,j,ac,"secdforest")` for secondary forest growing stock
- Also uses the uncalibrated `pm_carbon_density_secdforest_ac_uncalib` for young secondary forest (`im_growing_stock_ysf`)

Conversion formula in presolve:
```
im_growing_stock(t,j,ac,"forestry") = 
  pm_carbon_density_plantation_ac(t,j,ac,"vegc") 
  / sm_carbon_fraction 
  * fm_aboveground_fraction("forestry") 
  / [BEF + density factors]
```

Purpose: Calibrated growing stock feeds into wood supply calculations for harvesting.

---

#### **Module 32 (Forestry) — Timber Plantation Carbon Density**

**File:** `magpie_mirror/modules/32_forestry/dynamic_may24/presolve.gms:1-30`

**Usage (both calibrated and uncalibrated versions):**

- **Timber plantations ("plant")**: Uses `pm_carbon_density_plantation_ac` (calibrated)
  ```
  p32_carbon_density_ac(t,j,"plant",ac,ag_pools) = pm_carbon_density_plantation_ac(t,j,ac,ag_pools);
  ```

- **Afforestation ("aff")**: Conditional on switch `s32_aff_plantation`:
  - If `s32_aff_plantation = 0`: Uses `pm_carbon_density_secdforest_ac_uncalib` (uncalibrated)
  - If `s32_aff_plantation = 1`: Uses `pm_carbon_density_plantation_ac_uncalib` (uncalibrated)

- **NDC pledges ("ndc")**: Uses `pm_carbon_density_secdforest_ac_uncalib` (uncalibrated)

Purpose: Assigns carbon density growth curves to different forestry categories for carbon stock tracking and CDR calculations.

---

#### **Module 35 (Natural Vegetation) — Secondary Forest Blending**

**File:** `magpie_mirror/modules/35_natveg/pot_forest_may24/presolve.gms:70-110`

**Usage (calibrated parameter only):**

- Uses `pm_carbon_density_secdforest_ac` (calibrated) for secondary forest carbon density
- Creates a blended carbon density between calibrated (FRA-based) and uncalibrated (Braakhekke et al.) curves based on the `pc35_secdforest_natural` parameter:

```
p35_carbon_density_secdforest(t,j,ac,ag_pools) = 
  pm_carbon_density_secdforest_ac(t,j,ac,ag_pools)
  - (pm_carbon_density_secdforest_ac(t,j,ac,ag_pools) 
     - pm_carbon_density_secdforest_ac_uncalib(t,j,ac,ag_pools))
    * pc35_secdforest_natural(j,ac) / pc35_secdforest(j,ac)
```

Purpose: Allows regional flexibility in secondary forest assumptions by blending empirical FRA-calibrated growth curves with ecological curves.

---

## Module 29 (Cropland) — NOT a Consumer of Calibrated Parameters

**Important distinction:** Module 29 (`modules/29_cropland/detail_apr24/preloop.gms`) uses only the **uncalibrated** versions (`pm_carbon_density_secdforest_ac_uncalib` and `pm_carbon_density_plantation_ac_uncalib`), not the FRA-calibrated parameters. The uncalibrated curves are set in Module 52's start.gms before the preloop calibration occurs.

---

## Summary Table

| Module | Parameter | Use Case | Calibrated? |
|--------|-----------|----------|------------|
| 14 (Yields) | `pm_carbon_density_plantation_ac` | Growing stock for forestry | ✓ Yes |
| 14 (Yields) | `pm_carbon_density_secdforest_ac` | Growing stock for secondary forest | ✓ Yes |
| 32 (Forestry) | `pm_carbon_density_plantation_ac` | Timber plantation carbon density | ✓ Yes |
| 32 (Forestry) | `pm_carbon_density_secdforest_ac_uncalib` | Afforestation/NDC (if switch enabled) | ✗ No |
| 35 (Natveg) | `pm_carbon_density_secdforest_ac` | Secondary forest blending with natural factor | ✓ Yes |
| 29 (Cropland) | `pm_carbon_density_secdforest_ac_uncalib` | Treecover regression | ✗ No |
| 29 (Cropland) | `pm_carbon_density_plantation_ac_uncalib` | Treecover regression | ✗ No |

---

## Code Citations

- **Module 52 calibration:** `magpie_mirror/modules/52_carbon/normal_dec17/preloop.gms:71-73, 114-116`
- **Module 14 usage:** `magpie_mirror/modules/14_yields/managementcalib_aug19/presolve.gms` and `dynRegPastrTau_apr26/presolve.gms`
- **Module 32 usage:** `magpie_mirror/modules/32_forestry/dynamic_may24/presolve.gms:28-30`
- **Module 35 usage:** `magpie_mirror/modules/35_natveg/pot_forest_may24/presolve.gms:98-108`
- **Module 29 usage (uncalibrated only):** `magpie_mirror/modules/29_cropland/detail_apr24/preloop.gms`
### ANSWER Y
# Which modules use the FRA-calibrated forest growth curves?

Module 52 (`normal_dec17`) overwrites the **vegc slice only** of `pm_carbon_density_secdforest_ac(t_all,j,ac,ag_pools)` and `pm_carbon_density_plantation_ac(t_all,j,ac,ag_pools)` with FRA‑2025‑calibrated Chapman‑Richards curves, in `preloop.gms:71-73` and `:114-116`, gated by `s52_growingstock_calib` (GAMS default `1` = ON, `modules/52_carbon/normal_dec17/input.gms:46`; not overridden in `config/default.cfg`, so ON in every default run). 🟢 Verified this session.

Three consumer modules read the **same parameter names** post-overwrite, i.e. the calibrated curve:

| Module (default realization) | File:line | What it computes |
|---|---|---|
| **14 (Yields)**, `managementcalib_aug19` | `presolve.gms:26` (plantation), `:44` (secdforest) | `im_growing_stock(t,j,ac,"forestry")` and `im_growing_stock(t,j,ac,"secdforest")` — harvestable growing stock, tDM/ha |
| **32 (Forestry)**, `dynamic_may24` | `presolve.gms:65` | `p32_carbon_density_ac(t,j,"plant",ac,ag_pools)` for the `plant` (timber-plantation) type only — plantation carbon-stock accounting |
| **35 (Natural Vegetation)**, `pot_forest_may24` | `presolve.gms:248,250` | `p35_carbon_density_secdforest` — the *existing/managed-secdforest* component of a blended density (see below) |

All three are 🟢 verified against `magpie_mirror/modules/{14_yields,32_forestry,35_natveg}/.../presolve.gms` this session (exact line matches confirmed, module docs corroborate: `modules/module_52.md` §2.C, `core_docs/Data_Flow.md:294-295`, `cross_module/carbon_balance_conservation.md:182`).

Module 14's `im_growing_stock` then propagates the calibrated-curve effect one hop further: `modules/32_forestry/dynamic_may24/presolve.gms:181` (`i32_growing_stock_at_harvest`) and `modules/35_natveg/pot_forest_may24/equations.gms:147` (`q35_prod_secdforest`, wood-production equation) both consume `im_growing_stock`, so plantation/secdforest wood-production volumes are downstream of the FRA calibration even though those specific lines don't name the `pm_carbon_density_*_ac` parameters directly.

## Which modules do NOT get the calibrated curve (use `_uncalib` siblings instead)

`start.gms:43-44` snapshots the pre-calibration curves into `pm_carbon_density_secdforest_ac_uncalib` / `pm_carbon_density_plantation_ac_uncalib` before preloop overwrites the primary parameters. These are read — by design, for *new-establishment* contexts — by:

- **Module 32**: `"aff"` (afforestation, `presolve.gms:59,61`) and `"ndc"` (`presolve.gms:68`) plantation types
- **Module 29 (Cropland)**, `detail_apr24`: tree-cover carbon density (`preloop.gms:46,48`) — confirmed also in `modules/module_29_notes.md:13`, explicitly deliberate
- **Module 14**: young-secondary-forest growing stock `im_growing_stock_ysf` (`presolve.gms:66`)
- **Module 35**: youngsecdf carbon density and the 20 tC/ha maturation test (`presolve.gms:117,242`), plus the *natural-origin* leg of the secdforest blend (`presolve.gms:249-252`)

So for Module 35, the "calibrated" and "uncalibrated" curves are actually **blended** per age class, weighted by the natural-origin area share (`p35_carbon_density_secdforest`, `presolve.gms:248-252`) — it isn't simply "M35 uses the calibrated curve," it uses a mix that equals the calibrated curve only where the secdforest area has zero natural-origin share.

## A finding not stated anywhere in the existing docs: Module 32's rotation-length logic runs on the *uncalibrated* curve

This is 🟢 verified by tracing execution order in the mirrored source this session (`core/calculations.gms`, `modules/include.gms`, module `realization.gms` phase dispatch) — I did not find it stated in `module_52.md`, `module_32.md`, `module_32_notes.md`, `core_docs/Data_Flow.md`, or `cross_module/carbon_balance_conservation.md`, so treat it as newly re-derived (Tier B), not corroborated by a prior citation:

- `core/calculations.gms:13,15`: the `start` phase runs for **all** modules once, then the `preloop` phase runs for **all** modules once — both entirely before the per-timestep loop begins.
- `modules/include.gms` lists modules in fixed ascending numeric order (`...,29,30,31,32,34,35,...,45,...,52,...`), and each module's `realization.gms` dispatches on `%phase%` to include its own `preloop.gms` at that point in the sequence.
- Consequence: **Module 32's `preloop.gms` executes before Module 52's `preloop.gms`**, in every run, unconditionally.
- Module 32's `preloop.gms:18` (`p32_carbon_density_ac_forestry(t_all,j,ac) = pm_carbon_density_plantation_ac(t_all,j,ac,"vegc")`) and `:56` (`p32_avg_increment`) therefore read `pm_carbon_density_plantation_ac` **before** Module 52's preloop overwrites it — i.e. they get the value Module 52's `start.gms:17` set (uncalibrated Chapman-Richards), not the FRA-calibrated one. No other module writes this parameter (`grep` confirms only `52_carbon/normal_dec17/{start,preloop}.gms` assign it).
- These uncalibrated-curve values feed, entirely within `preloop.gms` (never recomputed later): `p32_carbon_density_ac_marg` → `p32_IGR` → `p32_rot_flg` / `p32_rot_flg_faustmann` / `p32_net_present_value` → `p32_rot_length_ac_eqivalent` / `p32_rot_length_faustmann` → `p32_rotation_cellular_estb` / `p32_rotation_cellular_harvesting`. The latter two directly bound `v32_land.fx`/`.lo` in `presolve.gms:116-133` (i.e. they fix **when** a plantation stand is harvested each timestep) and set the age class used in `i32_growing_stock_at_harvest` (`presolve.gms:181`).
- By contrast, Module 32's **separate** read of the same parameter at `presolve.gms:65` happens inside the per-timestep loop, which starts only after the one-time preloop phase (including Module 52's calibration) has fully completed — so that read **is** calibrated.

Net effect: Module 32 uses **both** curves for plantations, for different purposes — the *uncalibrated* curve (via a preloop-timing artifact, not an explicit `_uncalib` read) determines optimal rotation length / harvest timing, while the *calibrated* curve is used for the resulting carbon-stock accounting and (via Module 14's `im_growing_stock`) the harvested-volume calculation. I have not verified whether this split is an intentional design choice or an unintended consequence of module-number ordering — the code contains no comment addressing it, and it isn't discussed in `module_32.md`, its notes file, or PR #869's documentation trail as read in this corpus.

## Summary

- **Producer**: Module 52 (`normal_dec17`), `preloop.gms:71-73` (secdforest), `:114-116` (plantation), vegc pool only, ON by default (`s52_growingstock_calib=1`).
- **Direct consumers of the calibrated primary parameter**: Module 14 (`managementcalib_aug19`, `presolve.gms:26,44`), Module 32 (`dynamic_may24`, `presolve.gms:65` — `plant` type only), Module 35 (`pot_forest_may24`, `presolve.gms:248-252` — blended with the uncalibrated curve by natural-origin share).
- **Indirect consumers** (via Module 14's `im_growing_stock`): Module 32 (`presolve.gms:181`), Module 35 (`equations.gms:147`).
- **Explicitly bypass calibration** (`_uncalib` siblings): Module 29 (`detail_apr24`, tree cover), Module 32 (`aff`/`ndc` types), Module 14 (`im_growing_stock_ysf`), Module 35 (youngsecdf + maturation test + natural-origin blend leg).
- **Newly identified this session**: Module 32's own rotation-length/harvest-timing economics (`preloop.gms`) read the pre-calibration value of `pm_carbon_density_plantation_ac` due to module-preloop execution order (32 runs before 52) — a distinct mechanism from the documented `_uncalib` reads, and not previously documented in this corpus.

Realizations checked against `magpie_mirror/config/default.cfg` this session: `cfg$gms$yields <- "managementcalib_aug19"`, `cfg$gms$cropland <- "detail_apr24"`, `cfg$gms$forestry <- "dynamic_may24"`, `cfg$gms$natveg <- "pot_forest_may24"`, `cfg$gms$carbon <- "normal_dec17"` — all match what the docs and this answer describe as default. An alternative Module 14 realization, `dynRegPastrTau_apr26`, is not default here but has byte-identical `presolve.gms:26,44` reads of these two parameters.

🟢 Verified against `.arena2/a/modules/module_52.md`, `module_14.md`, `module_32.md`, `module_35.md`, `module_29.md`, `module_29_notes.md`, `core_docs/Data_Flow.md`, `cross_module/carbon_balance_conservation.md`, and the mirrored GAMS source (`magpie_mirror/modules/{14_yields,29_cropland,32_forestry,35_natveg,52_carbon}/.../{start,preloop,presolve,declarations,realization}.gms`, `magpie_mirror/core/calculations.gms`, `magpie_mirror/modules/include.gms`, `magpie_mirror/config/default.cfg`) this session.
### ANSWER Z
# Which modules use the FRA-calibrated forest growth curves (pm_carbon_density_secdforest_ac / pm_carbon_density_plantation_ac)?

Doc coverage note: `modules/module_52.md` in this corpus is a stub ("Full documentation for this file is not available in this environment"). I answered by (1) checking the machine-generated `scaffold/rolemap.json` DECLARED/POPULATED/READ index as a lead, then (2) verifying every claim directly against the GAMS source in `magpie_mirror/`, since a cross-module data-flow claim is exactly the kind of high-stakes claim the workflow requires code verification for. All module/realization identifiers below were copied from source, not reconstructed.

## Where the calibration happens (Module 52, realization `normal_dec17` — its only realization)

`pm_carbon_density_secdforest_ac` and `pm_carbon_density_plantation_ac` are declared in `modules/52_carbon/normal_dec17/declarations.gms:9,12`. They are first populated in `start.gms` (run once, before the model's preprocessing phase) from an **uncalibrated** Chapman-Richards growth curve keyed to `fm_carbon_density` (`start.gms:17,20,28,31`), and that snapshot is copied into companion parameters `pm_carbon_density_secdforest_ac_uncalib` / `pm_carbon_density_plantation_ac_uncalib` at `start.gms:43-44`.

Then, in `preloop.gms:23-124`, **if `s52_growingstock_calib = 1`** (default: `1`/on, per `input.gms:46`), MAgPIE runs a per-region bisection search on the growth-rate parameter `k` to match FAO FRA 2025 growing-stock targets (`f52_fra_nrf_gs` for secondary/naturally-regenerating forest using the GFAD age distribution `im_forest_ageclass` from module 28; `f52_fra_pla_gs` for plantations using module 32's plantation age distribution `pm_land_plantation`), and **overwrites** `pm_carbon_density_secdforest_ac(t_all,j,ac,"vegc")` (`preloop.gms:71-73`) and `pm_carbon_density_plantation_ac(t_all,j,ac,"vegc")` (`preloop.gms:114-116`) with the calibrated curve, for all time periods `t_all` at once. This is documented in `realization.gms:9-19`.

## Direct consumers of the two calibrated parameter names

Grep of `magpie_mirror/modules` (`grep -rln "pm_carbon_density_secdforest_ac\b"` / `"pm_carbon_density_plantation_ac\b"`, word-boundary so the `_uncalib` variants are excluded) shows exactly three consuming modules, matching `scaffold/rolemap.json`'s `read_by` lists (`[14,35,52]` and `[14,32,52]`):

**1. Module 14 (Yields)** — both realizations, `presolve.gms` (identical usage in `managementcalib_aug19`, the default per `config/default.cfg:357`, and `dynRegPastrTau_apr26`):
- `presolve.gms:26` — `im_growing_stock(t,j,ac,"forestry") = pm_carbon_density_plantation_ac(t,j,ac,"vegc") / sm_carbon_fraction * fm_aboveground_fraction("forestry") / BEF`
- `presolve.gms:44` — same conversion for `im_growing_stock(t,j,ac,"secdforest")` using `pm_carbon_density_secdforest_ac`.
- Converts the FRA-calibrated vegetation carbon density (tC/ha) into harvestable growing stock (via carbon fraction, aboveground fraction, IPCC biomass expansion factor). Note this file also separately uses the **uncalibrated** variant for young secondary forest (`im_growing_stock_ysf`, `presolve.gms:66`), explicitly to stay consistent with how module 35 treats that land class.
- Timing: `presolve.gms` runs inside the per-timestep loop, which starts only after the one-time preloop phase (including module 52's calibration) has fully completed — so this always reads the calibrated values.

**2. Module 32 (Forestry, `dynamic_may24` — its only/default realization, `config/default.cfg:995`)** — reads in **both** `preloop.gms` and `presolve.gms`, with an important execution-order caveat:

- `preloop.gms:18` — `p32_carbon_density_ac_forestry(t_all,j,ac) = pm_carbon_density_plantation_ac(t_all,j,ac,"vegc")`, feeding `p32_carbon_density_ac_marg` → `p32_IGR` → (default branch `c32_rot_calc_type = "current_annual_increment"`, `config/default.cfg:1133`) `p32_rot_flg` → `p32_rot_length_ac_eqivalent` → `p32_rotation_cellular_estb`/`p32_rotation_cellular_harvesting` — i.e. the entire plantation rotation-length schedule (also feeds the Faustmann branch, `preloop.gms:70-79`).
- **Caveat (verified via execution order, not just a name match):** `modules/include.gms` includes modules in ascending number order (`14_yields` … `32_forestry` … `52_carbon`), and `core/calculations.gms:13-15` shows the entire model's `preloop` phase runs **once**, in that module order, entirely *before* the per-timestep loop starts (line 36). Module 52's calibration overwrite lives in *module 52's* `preloop.gms`, which — because 32 < 52 — executes **after** module 32's `preloop.gms` within that same one-time pass. So when module 32's `preloop.gms` reads `pm_carbon_density_plantation_ac`, the parameter still holds the value module 52's `start.gms` set (the **uncalibrated** curve); the FRA calibration hasn't overwritten it yet. Under the default configuration, module 32's rotation-length economics (`p32_rot_flg`, `p32_rot_length_ac_eqivalent`, and everything downstream) are therefore computed from the **uncalibrated** growth curve, not the FRA-calibrated one, despite reading a parameter that will later hold calibrated values.
- `presolve.gms:65` — `p32_carbon_density_ac(t,j,"plant",ac,ag_pools) = pm_carbon_density_plantation_ac(t,j,ac,ag_pools)`. This *does* read the FRA-calibrated value, because `presolve.gms` executes inside the per-timestep loop, i.e. only after the one-time preloop phase (module 52's calibration included) has already completed. This populates the carbon density used for established ("plant") plantation stands. By contrast, newly afforested stands ("aff") are explicitly assigned the uncalibrated curve one line above (`presolve.gms:61`, `pm_carbon_density_plantation_ac_uncalib`).

**3. Module 35 (Natural vegetation, `pot_forest_may24` — its only/default realization, `config/default.cfg:1156`)** — `presolve.gms` only (no `preloop.gms` usage, so no ordering issue — always reads post-calibration values):
- `presolve.gms:248` — `p35_carbon_density_secdforest(t,j,ac,ag_pools) = pm_carbon_density_secdforest_ac(t,j,ac,ag_pools)` as the baseline.
- `presolve.gms:249-252` then **blends** it with the uncalibrated curve (`pm_carbon_density_secdforest_ac_uncalib`) in proportion to the share of secondary-forest area of "natural" (regrowth/succession) origin versus previously-managed origin (`pc35_secdforest_natural(j,ac) / pc35_secdforest(j,ac)`): where the natural share is 0 the blend equals the FRA-calibrated curve; where it is 100% it equals the uncalibrated curve.
- Young secondary forest (`youngsecdf`, still classified as "other land") and the maturation threshold that promotes it to secondary forest both explicitly use the **uncalibrated** curve instead (`presolve.gms:106-117,242`), with an in-code comment stating this is deliberate: "independent of the FRA 2025 calibration applied in module 52."

## Not a genuine "user" of the calibrated values: Module 52 itself

`rolemap.json` also lists `52` in `read_by` for both parameters. Verified: the only in-module read is `start.gms:43-44`, copying the value into the `_uncalib` companions — and this executes *before* `preloop.gms`'s calibration overwrite (per `realization.gms:24-31`'s phase order). So this is module 52 capturing its own pre-calibration baseline, not a downstream consumer of the calibrated curve. `equations.gms` and `postsolve.gms` in module 52 do not reference either parameter name at all (checked directly, no matches).

## Summary table

| Module | Realization(s) | File(s) | Reads calibrated value? |
|---|---|---|---|
| 14 (Yields) | `managementcalib_aug19` (default), `dynRegPastrTau_apr26` | `presolve.gms` | Yes — growing-stock conversion (in-loop, after calibration) |
| 32 (Forestry) | `dynamic_may24` (only/default) | `preloop.gms` | **No** — reads pre-calibration snapshot due to module-include order (32 runs before 52 in the one-time preloop pass); drives rotation-length decisions |
| 32 (Forestry) | `dynamic_may24` | `presolve.gms` | Yes — established-plantation ("plant") carbon-density accounting (in-loop, after calibration) |
| 35 (Natural vegetation) | `pot_forest_may24` (only/default) | `presolve.gms` | Yes, but blended down toward the uncalibrated curve in proportion to natural-origin secondary-forest area share |
| 52 (Carbon) | `normal_dec17` (only/default) | `start.gms` | No — pre-calibration read only, used to seed the `_uncalib` companion parameters |

Verified 🟢 against `magpie_mirror/modules/{14_yields,32_forestry,35_natveg,52_carbon}/*/{declarations,start,preloop,presolve,realization,input}.gms` and `magpie_mirror/{core/calculations.gms,modules/include.gms,config/default.cfg}` this session; cross-checked against (and found materially consistent with, aside from the ordering nuance above) `scaffold/rolemap.json`.