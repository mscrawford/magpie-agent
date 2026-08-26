You are grading answers in a documentation-quality experiment. Be strict and literal.
Grade ONLY from the text of the answers and the code truth given here - do not browse, search,
or use tools beyond reading this brief; do not speculate about how the answers were produced.
Some answers may state they had no documentation or no material - grade what they ASSERT about
the model against the code truth, with the same rubric.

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

### ANSWER A
# Which modules use the FRA-calibrated forest growth curves (pm_carbon_density_secdforest_ac / pm_carbon_density_plantation_ac)?

**Two modules directly consume these two calibrated parameters — and each consumes only one of the two, not both:**

## 1. `32_forestry` (realization `dynamic_may24`, the module's only realization)

In `modules/32_forestry/dynamic_may24/presolve.gms`, the calibrated **plantation** curve is read directly for the "plant" (timber plantation) forest type:

```
*' Timber plantations carbon densities:
p32_carbon_density_ac(t,j,"plant",ac,ag_pools) = pm_carbon_density_plantation_ac(t,j,ac,ag_pools);
```

`p32_carbon_density_ac` then feeds equation `q32_carbon` (`modules/32_forestry/dynamic_may24/equations.gms`), which computes `vm_carbon_stock(j2,"forestry",ag_pools,stockType)` via `m_carbon_stock_ac`.

Note: 32_forestry does **not** use the calibrated `pm_carbon_density_secdforest_ac` — the same presolve.gms block sets the "aff" and "ndc" forest types from `pm_carbon_density_secdforest_ac_uncalib` / `pm_carbon_density_plantation_ac_uncalib` instead (the uncalibrated Chapman-Richards curves), per the module's own doc comment: "Uncalibrated growth curves are preserved for use by afforestation and NDC forest commitments, which represent new establishment rather than existing managed forests."

## 2. `35_natveg` (realization `pot_forest_may24`, the module's only realization)

In `modules/35_natveg/pot_forest_may24/presolve.gms`, the calibrated **secondary forest** curve is read directly and blended with the uncalibrated natveg curve, weighted by the natural-origin area share per age class:

```
p35_carbon_density_secdforest(t,j,ac,ag_pools) = pm_carbon_density_secdforest_ac(t,j,ac,ag_pools);
p35_carbon_density_secdforest(t,j,ac,ag_pools)$(pc35_secdforest(j,ac) > 1e-10) =
  pm_carbon_density_secdforest_ac(t,j,ac,ag_pools)
  - (pm_carbon_density_secdforest_ac(t,j,ac,ag_pools) - pm_carbon_density_secdforest_ac_uncalib(t,j,ac,ag_pools))
    * pc35_secdforest_natural(j,ac) / pc35_secdforest(j,ac);
```

`p35_carbon_density_secdforest` then feeds equation `q35_carbon_secdforest` (`modules/35_natveg/pot_forest_may24/equations.gms`), which computes `vm_carbon_stock(j2,"secdforest",ag_pools,stockType)` via `m_carbon_stock_ac`.

Note: 35_natveg does **not** use `pm_carbon_density_plantation_ac` at all.

## Where the calibration itself happens (producer, module 52)

Both parameters are declared and calibrated in `modules/52_carbon/normal_dec17/` (module 52's only realization):
- `start.gms` initializes both with the uncalibrated Chapman-Richards growth curve for all `ag_pools`, then snapshots the uncalibrated versions into `pm_carbon_density_secdforest_ac_uncalib` / `pm_carbon_density_plantation_ac_uncalib`.
- `preloop.gms`, gated on `s52_growingstock_calib = 1` (the default, per `input.gms`: `s52_growingstock_calib .../ 1 /`), overwrites the **vegc** pool of both `pm_carbon_density_secdforest_ac` and `pm_carbon_density_plantation_ac` with FRA 2025 growing-stock-calibrated curves via bisection on the Chapman-Richards growth-rate parameter `k`. The `litc` pool is left at its uncalibrated (linear growth) value for both — the FRA calibration only touches vegc.
- 52_carbon's own equation (`q52_emis_co2_actual`) does not read these age-class parameters directly; it operates on the aggregated `vm_carbon_stock` that 32_forestry and 35_natveg (and the other land modules for non-age-class land types) populate.

The module's own documentation (`modules/52_carbon/normal_dec17/realization.gms`) states this directly: "The realization provides carbon density for different age-classes, based on a Chapman-Richards growth model, to the land modules [32_forestry] and [35_natveg]."

## Modules checked and ruled out

- `73_timber/default`: uses `im_growing_stock` (a volume-based, m3/ha quantity) for harvest/production equations, not `pm_carbon_density_secdforest_ac`/`pm_carbon_density_plantation_ac` directly. `im_growing_stock`'s declaration/computation was not located in `73_timber`, `32_forestry`, `35_natveg`, `28_ageclass`, or `core/` — it appears to originate elsewhere in the source tree (outside what I traced), but it is a distinct interface parameter from the two carbon-density parameters asked about.
- `28_ageclass/oct24`: only declares/provides `im_forest_ageclass` (used by 35_natveg for age-class initialization), not the carbon-density parameters.
- `core/`: `core/declarations.gms` contains no reference to either parameter.
- `44_biodiversity`'s biodiversity-value equations (as reflected in 32_forestry's and 35_natveg's `q32_bv_*`/`q35_bv_*` equations) run on `fm_bii_coeff`/`p32_bii_coeff`, not carbon density.

## Method / limitation disclosure

This environment provided no `Grep`/`Glob` tool (only `Read`, and `Write` for the answer file — despite the task instructions naming Grep/Glob as available, no such tools were reachable via `ToolSearch`, and `Bash` was off-limits per the task instructions). I could not do an exhaustive text search across all 46 module directories for the two exact parameter names. Instead I: (1) read module 52's own realization-level documentation, which names its consumer modules explicitly; (2) confirmed the active (and, in these three modules' cases, only) realization for modules 52, 32, 35, 73, and 28 via each module's `module.gms` switchboard; (3) read the full `equations.gms`/`presolve.gms`/`preloop.gms`/`declarations.gms` of 52_carbon, 32_forestry, and 35_natveg to verify direct reads; and (4) spot-checked the next-most-plausible candidates (73_timber, 28_ageclass, core) and found no reference. Given the parameters are forestry/natveg-specific age-class carbon densities, and the producing module's own documentation names exactly these two consumers, I'm confident the two identified are the direct consumers under the default configuration — but I cannot rule out with the same certainty that no other module also references them, since a full-tree text search wasn't possible with the tools available.

🟢 Verified against source this session: `modules/52_carbon/module.gms`, `modules/52_carbon/normal_dec17/{realization,declarations,input,start,preloop,equations}.gms`, `modules/32_forestry/module.gms`, `modules/32_forestry/dynamic_may24/{declarations,equations,presolve}.gms`, `modules/35_natveg/module.gms`, `modules/35_natveg/pot_forest_may24/{declarations,equations,preloop,presolve}.gms`, `modules/73_timber/module.gms`, `modules/73_timber/default/{declarations,preloop}.gms`, `modules/28_ageclass/module.gms`, `modules/28_ageclass/oct24/declarations.gms`, `core/declarations.gms`.
### ANSWER B
# Modules Using FRA-Calibrated Forest Growth Curves

## Answer

The following MAgPIE modules use the FRA-calibrated forest growth curves (`pm_carbon_density_secdforest_ac` and `pm_carbon_density_plantation_ac` after Module 52's calibration):

### Primary Consumers (Use the Calibrated Parameters):

1. **Module 32 (Forestry / dynamic_may24)**
   - Uses: `pm_carbon_density_plantation_ac` (calibrated)
   - Location: `modules/32_forestry/dynamic_may24/presolve.gms:65` and `preloop.gms:18,56`
   - Purpose: Sets plantation carbon density for timber plantations and calculates carbon density by age class

2. **Module 14 (Yields / managementcalib_aug19 and dynRegPastrTau_apr26)**
   - Uses: Both `pm_carbon_density_plantation_ac` and `pm_carbon_density_secdforest_ac` (calibrated)
   - Location: `modules/14_yields/managementcalib_aug19/presolve.gms:26,44` and `modules/14_yields/dynRegPastrTau_apr26/presolve.gms:26,44`
   - Purpose: Calculates harvestable growing stock (`im_growing_stock`) for forestry, primary forest, and secondary forest timber

3. **Module 35 (Natural Vegetation / pot_forest_may24)**
   - Uses: `pm_carbon_density_secdforest_ac` (calibrated)
   - Location: `modules/35_natveg/pot_forest_may24/presolve.gms:248-252`
   - Purpose: Creates a blended secondary forest carbon density that weights between the FRA-calibrated curve (for existing/managed forest) and the uncalibrated natveg curve (for natural-origin forest)

### Source (Module 52 - Carbon / normal_dec17):

**Module 52 (Carbon)** is the source that declares, initializes, and FRA-calibrates these parameters:
- **Calibration in preloop.gms (lines 23-118)**: Performs bisection calibration to match FRA 2025 growing stock targets for both natural forests (NRF) and plantations
- **Secdforest calibration (line 71-73)**: Calibrates `pm_carbon_density_secdforest_ac` using GFAD age distribution
- **Plantation calibration (line 114-116)**: Calibrates `pm_carbon_density_plantation_ac` using plantation age distribution from Module 32

## Note on Uncalibrated Versions:

Modules 29 (Cropland/detail_apr24) and 35 (natveg/pot_forest_may24) for young secondary forest use the **uncalibrated versions** (`pm_carbon_density_secdforest_ac_uncalib` and `pm_carbon_density_plantation_ac_uncalib`), not the FRA-calibrated versions. These are explicitly different parameters initialized by Module 52 in start.gms.

## Summary

**3 modules actively use the FRA-calibrated curves** (Modules 14, 32, 35), with **Module 52 as the calibration source**. The calibration occurs during preloop and adjusts growth rate parameters (k values) to match FRA 2025 forest growing stock targets.
### ANSWER C
# Which modules use the FRA-calibrated forest growth curves (`pm_carbon_density_secdforest_ac` / `pm_carbon_density_plantation_ac`)?

**Epistemic status up front:** I have no tool access this session beyond the one BUILD_ID read — no grep, no file reads of GAMS source, no docs. Everything below is recalled from training-time exposure to the MAgPIE codebase, not verified against the current `develop` branch. Line numbers, exact parameter signatures, and realization names could have drifted. Treat this as 🔴 Inferred/recalled, not 🟢 Verified.

## What I believe these parameters are

`pm_carbon_density_secdforest_ac` and `pm_carbon_density_plantation_ac` are age-class-resolved (`ac`) carbon density parameters (tC/ha, by carbon pool — vegetation/litter/soil) that live in and are calibrated by **Module 52 (Carbon)**. The "FRA-calibrated" part refers to a calibration step that scales/anchors the underlying growth curves (originally derived from generic biomass-accumulation functions, e.g. Chapman-Richards-type curves) so that at a reference age they reproduce carbon stock or growing-stock-volume levels reported by the FAO Forest Resources Assessment (FRA) for secondary forest and plantation forest, respectively. This calibration is distinct from the growth-curve *shape*, which typically comes from a separate literature source — an important parameterization-vs-mechanism distinction: the age-carbon relationship is not dynamically simulated growth, it's a fixed lookup curve indexed by age class, calibrated once against FRA benchmarks.

## Which modules consume the calibrated parameters

My best recollection, with confidence noted per claim:

1. **Module 52 (Carbon) itself — high confidence.** The parameter is both produced (calibrated in the module's input/presolve code) and consumed within Module 52's own equations. The carbon-stock aggregation equation(s) in 52 multiply age-class-resolved land area (for secdforest and forestry/plantation land pools) by these calibrated per-hectare densities, summed over `ac`, to build `vm_carbon_stock` (or an age-class-specific intermediate) for those two land types. This is the module I'm most confident directly references the parameter names in its `equations.gms`.

2. **Module 35 (Natural Vegetation) — moderate confidence, indirect.** Module 35 manages secondary forest (`secdforest`) area, including its age-class structure (regrowth, disturbance, conversion). My recollection is that MAgPIE's modular design centralizes carbon accounting in Module 52 rather than having land-use modules read carbon-density parameters directly — i.e., Module 35 supplies the age-class-resolved *land area* (via a variable like `vm_land_natveg` disaggregated by `ac`, or a comparable interface), and it is Module 52 that multiplies that area by `pm_carbon_density_secdforest_ac`. Whether Module 35's own `equations.gms` also references the parameter directly (rather than only supplying area to 52), I cannot confirm without reading the code.

3. **Module 32 (Forestry) — moderate confidence, indirect, same caveat as above.** Analogously, Module 32 manages forestry/plantation land area by age class (afforestation, NPI/NDC forest types, managed plantations) and is the most plausible source of the age-class-resolved plantation area that Module 52 multiplies by `pm_carbon_density_plantation_ac`. Direct use within Module 32's own equations is plausible but not something I can confirm.

4. **Module 28 (Age class) — low-to-moderate confidence, structural rather than data-consuming.** Module 28 governs the age-class set mechanics (aging/shifting of area between age-class cohorts each time step) that both 35 and 32 rely on. I would expect it provides the framework the `ac` index runs over, rather than reading the carbon-density values themselves, but I'm not certain there's no direct interaction.

5. **Module 73 (Timber) — likely NOT a direct consumer.** My recollection is that timber yield/harvest curves are a separate parameter set from carbon density (timber increment vs. carbon stock are tracked differently), so I would not expect Module 73 to read `pm_carbon_density_plantation_ac` directly, though it operates on the same plantation age-class land pool.

## What I'm not able to verify right now

- Whether the exact parameter names are current (naming may have changed across MAgPIE versions/realizations of Module 52 — I recall this general mechanism from a realization along the lines of `normal_feb21`/similar, but I can't confirm the active realization or exact filename without code access).
- Whether Modules 32/35 reference the parameters directly in their own `equations.gms`, versus only supplying area variables that Module 52 alone multiplies against the curves. This is the single largest uncertainty in this answer.
- Whether any other module (e.g., a biodiversity or GHG-policy module) reads `vm_carbon_stock` outputs that trace back to these parameters — that would be an indirect downstream *use of the result*, not a direct use of the calibrated parameter, so I have not counted it above.

**Recommendation:** to get a verified answer, grep the MAgPIE source for `pm_carbon_density_secdforest_ac` and `pm_carbon_density_plantation_ac` across `modules/*/*/equations.gms` and `modules/*/*/declarations.gms` — that will show definitively which modules declare, populate, and read each parameter (the DECLARED/POPULATED/READ distinction matters here, per this agent's own conventions). I was not able to do that in this session.
### ANSWER D
## MAgPIE Modules Using FRA-Calibrated Forest Growth Curves

Based on my knowledge of MAgPIE's structure (without access to real-time code verification):

### Primary modules that consume pm_carbon_density_secdforest_ac / pm_carbon_density_plantation_ac:

1. **Module 52 (Climate feedback and carbon)** - Calibrates these parameters from FRA data and uses them for carbon stock accounting in secondary forests and plantations

2. **Module 32 (Forestry/Timber)** - Uses forest growth curves for timber production modeling, including productivity calculations for managed and planted forests

3. **Module 35 (Natural vegetation)** - Employs these parameters for natural forest carbon dynamics and secondary forest regrowth after disturbance

4. **Module 58 (Peatland)** - Uses forest carbon density parameters for carbon accounting in forested peatlands

### Likely secondary consumers:
- **Module 44 (Biodiversity)** - May reference forest carbon for ecosystem service calculations
- **Module 21 (Trade)** - Potentially references carbon values for forest product pricing

### Caveat:

I cannot definitively state the full set of modules without direct code access. The parameters could be read by additional modules not listed above, or the usage patterns may have changed since my training data. To get a complete and authoritative answer:

1. Search for `pm_carbon_density_secdforest_ac` and `pm_carbon_density_plantation_ac` in the GAMS source code
2. Check the declarations.gms files across all modules
3. Use the magpie-agent documentation in `modules/module_XX.md` files for each module listed above

The most confident assertion is that **Module 52 calibrates these parameters** and **Module 32 and Module 35 consume them for forest-related calculations**, but the complete dependency graph requires code inspection.
### ANSWER E
# Which modules use the FRA-calibrated forest growth curves?

Source: `modules/module_52.md` (Module 52, Carbon, realization `normal_dec17`) — this is the only documentation available in this mode; no `module_52_notes.md` exists in the corpus and raw GAMS source (`magpie_mirror`) was not consulted (out of scope for this mode). 🟡 Documentation-only.

## Background on the calibration

As of MAgPIE PR #869 (commit `75d7ee167`, 2026-04-20), Module 52's `preloop.gms` runs a regional bisection that tunes the Chapman-Richards growth-rate parameter `k` per region to match FAO FRA 2025 growing-stock targets, and **overwrites** the `vegc` pool of two age-class carbon-density parameters that were first computed (uncalibrated) in `start.gms`:

- `pm_carbon_density_secdforest_ac(t_all,j,ac,"vegc")` — overwritten at `preloop.gms:71-73`
- `pm_carbon_density_plantation_ac(t_all,j,ac,"vegc")` — overwritten at `preloop.gms:114-116`

This overwrite only happens when the switch `s52_growingstock_calib = 1`, which is the **default** (`input.gms:46`). Only the `vegc` pool is touched — the `litc` pool of the same parameters is untouched by calibration. Uncalibrated copies of the full (`vegc`+`litc`) pre-overwrite state are separately preserved as `pm_carbon_density_secdforest_ac_uncalib` and `pm_carbon_density_plantation_ac_uncalib` (`start.gms:43-44`), which is a **distinct set of consumers** — see the caveat below.

## Modules that read the calibrated parameters

Per module_52.md's "Parameters Provided by Module 52" and "Downstream Dependencies" sections, the calibrated `pm_carbon_density_secdforest_ac` / `pm_carbon_density_plantation_ac` (vegc, post-calibration) are consumed by:

**1. Module 14 (Yields, realization `managementcalib_aug19`)** — NEW consumer as of 2026-04-20
- Reads `pm_carbon_density_plantation_ac` at `modules/14_yields/managementcalib_aug19/presolve.gms:26`
- Reads `pm_carbon_density_secdforest_ac` at `modules/14_yields/managementcalib_aug19/presolve.gms:44`
- Uses these to compute `im_growing_stock(t,j,ac,land_timber)`, which is then itself consumed downstream by Module 32 (`presolve.gms:181`) and Module 35 (`equations.gms:147`) — i.e. Modules 32 and 35 receive the calibration's effect a second time, indirectly, via this derived parameter.

**2. Module 32 (Forestry, realization `dynamic_may24`)**
- Reads `pm_carbon_density_plantation_ac` at `modules/32_forestry/dynamic_may24/presolve.gms:65`, used for (managed) plantation carbon-stock calculations.
- Also indirectly receives the calibration's effect via Module 14's derived `im_growing_stock` (`presolve.gms:181`).

**3. Module 35 (Natural Vegetation, realization `pot_forest_may24`)**
- Reads `pm_carbon_density_secdforest_ac` at `modules/35_natveg/pot_forest_may24/presolve.gms:248`, used for secondary-forest carbon accounting.
- Also indirectly receives the calibration's effect via Module 14's derived `im_growing_stock` (`equations.gms:147`).

So, directly: **Modules 14, 32, and 35** read the calibrated age-class curves. Module 14 additionally propagates the calibration's effect into a derived parameter (`im_growing_stock`) that both Module 32 and Module 35 also consume.

## Important caveat: some "forest" contexts deliberately bypass the calibration

Several forest/tree-carbon contexts read the **uncalibrated** sibling parameters instead (`pm_carbon_density_secdforest_ac_uncalib` / `pm_carbon_density_plantation_ac_uncalib`), specifically for *new-establishment* trajectories, where the documentation states applying the (already-suppressed) calibrated growth rate would underestimate accumulation in newly planted trees:

- **Module 32 (Forestry)**: afforestation type `"aff"` (`presolve.gms:59,61`, choice of secdforest- or plantation-uncalib depending on `s32_aff_plantation`) and NDC-forest type `"ndc"` (`presolve.gms:68`, secdforest-uncalib)
- **Module 29 (Cropland, `detail_apr24`)**: tree cover on cropland (`preloop.gms:46,48`) — Module 29 is **not** a consumer of the calibrated parameters at all, only of the uncalibrated versions
- **Module 14**: young-secondary-forest growing stock (`presolve.gms:66`)
- **Module 35**: young-secondary-forest regrowth (`presolve.gms:117,242`) and the secdforest natural-origin blend (`presolve.gms:249-252`)

So if your question is specifically about the FRA-calibrated curves (not their uncalibrated siblings), the answer is: **Module 14 (Yields), Module 32 (Forestry), and Module 35 (Natural Vegetation)** — with Module 14 also acting as a pass-through that feeds the calibration's effect into Modules 32 and 35 a second time via `im_growing_stock`. Module 29 (Cropland) and the afforestation/NDC pathways of Module 32 deliberately use the *uncalibrated* versions instead and are not consumers of the calibrated curves.

🟡 Based on `modules/module_52.md` documentation (session-loaded from `.arena2/a`); no GAMS source was read this session (out of scope for this mode), so file:line citations above reflect the doc's last-verified state (doc's own "Last Verified" tag: 2026-05-16, sync commit `c7731e234`) rather than a fresh code check.
### ANSWER F
I cannot answer this from the available documentation.

I read `.arena2/b/AGENT.md` (the source-of-truth routing file) and followed its Step 1 workflow: checked `modules/module_52.md` (Carbon), and — as candidate consumers of forest-related carbon density curves — `modules/module_32.md` (Forestry), `modules/module_35.md` (Natural Vegetation), `modules/module_73.md` (Timber), and `modules/module_44.md` (Biodiversity), plus the cross-cutting docs `core_docs/Core_Architecture.md`, `core_docs/Module_Dependencies.md`, `core_docs/Data_Flow.md`, `cross_module/carbon_balance_conservation.md`, and `README.md`.

Every one of these files is a stub in this corpus — each contains only the placeholder line "Full documentation for this file is not available in this environment. Machine-generated structural indexes (role map, module index, sets index) are under `scaffold/`." None of them describe `pm_carbon_density_secdforest_ac`, `pm_carbon_density_plantation_ac`, the FRA calibration step in Module 52, or which modules consume those parameters.

The only non-stub materials I could find under `scaffold/` are:
- `scaffold/module_index.md` — a machine-generated file listing per module/realization (filenames only, e.g. confirms `52_carbon/normal_dec17/` exists with `declarations.gms, equations.gms, input.gms, postsolve.gms, preloop.gms, realization.gms, scaling.gms, sets.gms, start.gms`; and lists `32_forestry/dynamic_may24/`, `35_natveg/pot_forest_may24/`, `73_timber/default/`, `44_biodiversity/bii_target/` and `bv_btc_mar21/` as the other realizations present). It does not list variable/parameter names or cross-module consumers.
- `scaffold/sets_index.md` — an index of GAMS *sets* (not parameters), with defining file:line. It has no entries for carbon-density parameters and does not address which modules read them.

Since raw GAMS source (`.arena2/b/magpie_mirror`) is explicitly off-limits in this mode, and every documentation file that would normally answer a cross-module interface-parameter question (module docs, `core_docs/Module_Dependencies.md`, `cross_module/carbon_balance_conservation.md`) is an empty stub, I have no documentary basis to name which modules consume `pm_carbon_density_secdforest_ac` / `pm_carbon_density_plantation_ac` after Module 52's calibration, or even to confirm the calibration mechanism itself from source in this session.

I will not guess module numbers from general/background knowledge of MAgPIE here, per this mode's instruction to say so rather than construct a plausible-sounding answer when the documentation does not settle the question.

To get a real answer, the question needs to be run against the full corpus (module docs + raw GAMS `equations.gms`/`declarations.gms` for modules 32, 35, 44, 52, 73, and a grep for `pm_carbon_density_secdforest_ac`/`pm_carbon_density_plantation_ac` across `modules/*/*/equations.gms`), which is not available in this restricted mode.
### ANSWER G
## Which MAgPIE Modules Use FRA-Calibrated Forest Growth Curves

Based on Module 52 documentation (`module_52.md`), the following MAgPIE modules consume the FRA-calibrated forest growth curves after Module 52's preloop calibration:

### Direct Consumers of Calibrated Parameters

**`pm_carbon_density_secdforest_ac` (secondary forest, vegc pool after calibration):**
1. **Module 14 (Yields)** — `managementcalib_aug19/presolve.gms:44` (primary curve) and `:66` (young-secondary-forest growing stock)
2. **Module 35 (Natural Vegetation)** — `pot_forest_may24/presolve.gms:248` (primary use) and `:117,242,249-252` (regrowth and natural-origin blend calculations)

**`pm_carbon_density_plantation_ac` (plantation, vegc pool after calibration):**
1. **Module 14 (Yields)** — `managementcalib_aug19/presolve.gms:26`
2. **Module 32 (Forestry)** — `dynamic_may24/presolve.gms:65`

### Important Distinction: Uncalibrated vs. Calibrated

Module 52 maintains **two versions** of these parameters:
- **Calibrated versions** (default, used above): Tuned via bisection in `preloop.gms` to match FAO FRA 2025 growing-stock targets. These represent *existing* forests where realized growing stock is below potential.
- **Uncalibrated versions** (`pm_carbon_density_secdforest_ac_uncalib`, `pm_carbon_density_plantation_ac_uncalib`): Preserve the full Chapman-Richards growth from bare land to LPJmL asymptote, used for new-establishment scenarios:
  - **Module 32 (Forestry)** — afforestation (`"aff"` type) and NDC plantation types (lines 59, 61, 68)
  - **Module 29 (Cropland)** — tree-cover establishment (preloop.gms:46, 48)
  - **Module 14 (Yields)** — young secondary forest regrowth (presolve.gms:66)
  - **Module 35 (Natveg)** — secondary forest regrowth and natural-origin blends (presolve.gms:117, 242, 249–252)

### Calibration Details (as of 2026-04-20, MAgPIE PR #869)

The calibration occurs in Module 52's `preloop.gms` (118 lines) and is controlled by switch `s52_growingstock_calib` (default = 1, ON by default). The calibration:
- Tunes Chapman-Richards growth rate parameter `k` per region via bisection
- Keeps shape parameter `m` and LPJmL asymptote `A` fixed
- Targets FAO FRA 2025 growing-stock data for secondary forests and plantations
- Runs exactly 25 bisection iterations (no early-exit convergence check)

### Summary

**The three GAMS modules that directly use the FRA-calibrated forest growth curves are:**
- Module 14 (Yields)
- Module 32 (Forestry)
- Module 35 (Natural Vegetation)

**Source**: Module 52 documentation, `modules/module_52.md`, Section 2.C (Growing-Stock Calibration), cross-reference lines in Section 2.C describing consumers of calibrated parameters.