# R61 depth audit — `modules/module_21.md` — lens: citation_formula

**Auditor**: adversarial depth-first (citation + formula fidelity)
**Ground truth**: MAgPIE `develop` read-only worktree @ `2c02843ec` (Merge PR #919)
**Doc audited**: `modules/module_21.md` (802 lines)
**Default realization confirmed**: `selfsuff_reduced` (`config/default.cfg:653` → `cfg$gms$trade <- "selfsuff_reduced"`)
**Claims mechanically verified**: 78
**Bugs confirmed**: 12 (0 Critical, 0 Major, 10 Minor, 2 Informational)

---

## 1. What passed (the load-bearing core is clean)

The doc's spine is in very good shape. Everything below was checked against code this session
and is **correct**:

### All 9 default-realization equation formulas are verbatim-exact, at the exact cited lines

| Doc § | Equation | Doc citation | Verified |
|---|---|---|---|
| 1 | `q21_trade_glo` | `equations.gms:12-14` | ✅ exact |
| 2 | `q21_notrade` | `equations.gms:18-19` | ✅ exact |
| 3 | `q21_trade_reg` | `equations.gms:31-35` | ✅ exact |
| 4 | `q21_trade_reg_up` | `equations.gms:39-42` | ✅ exact |
| 5 | `q21_excess_dem` | `equations.gms:47-51` | ✅ exact |
| 6 | `q21_excess_supply` | `equations.gms:56-58` | ✅ exact |
| 7 | `q21_cost_trade_tariff` | `equations.gms:62-65` | ✅ exact |
| 8 | `q21_cost_trade_margin` | `equations.gms:69-72` | ✅ exact |
| 9 | `q21_cost_trade_feasibility` | `equations.gms:76-78` | ✅ exact |

(paths = `modules/21_trade/selfsuff_reduced/equations.gms`)

- **`m21_baseline_production` macro** (`core/macros.gms:115-119`): doc's expansion matches code
  lines 116-119 character-for-character, including both `$`-conditions.
- **Attribution** (checked against `audit/integrated/depth_rolemap.json` **first**, then both-endpoints grep):
  `vm_cost_trade_tariff` / `_margin` / `_feasibility` — declared in `21_trade`, populated by 21,
  read **only** by 11. Repo-wide grep returns exactly `modules/11_costs/default/equations.gms:30-32`
  as the sole external consumer. Doc's "provides to 1 module" ✅. `vm_prod_reg` (declared
  `17_production`) read by 16, 17, 18, 20, 21, 38, 50, 70, 71 → the doc's "8 more (16, 17, 18, 20,
  38, 50, 70, 71)" ✅ exactly. `vm_supply` declared/populated in `16_demand` ✅.
- **Module 21 reads exactly two interface variables** (`rg -o` over the whole realization returns
  only `vm_prod_reg`, `vm_supply`, plus core scalar `sm_fix_SSP2`) → "depends on 2 modules" ✅,
  and the ❌-marks for land/water/carbon balances are correct.
- **Set counts**: `k_notrade` = 8 ✅, `k_trade` = 33 ✅ (all 33 members listed correctly),
  `k_hardtrade21` = 16 ✅; citations `sets.gms:11-21`, `:12`, `:23-25`, `:26-29`, `:31-46` all land on
  the claimed content.
- **Equation counts**: `selfsuff_reduced` 9 ✅, `exo` 3 ✅, `selfsuff_reduced_bilateral22` 9 ✅
  (counted in each `declarations.gms` equations block *and* in each `equations.gms`).
- **All scalars & defaults**: default realization `s21_trade_tariff=1`, `s21_cost_import=1500`,
  `s21_min_trade_margin_forestry=62` (`input.gms:17-19`) ✅; `c21_trade_liberalization =
  l909090r808080` (`input.gms:8`, `config/default.cfg:673`) ✅; all **ten** bilateral22 scalars and
  their defaults at `selfsuff_reduced_bilateral22/input.gms:16-27` ✅ (incl. `s21_trade_scenario_adjustments = 0`);
  `exo` scalars at `exo/input.gms:8-11` ✅.
- **All six bilateral22 parameter dimensions** (`selfsuff_reduced_bilateral22/declarations.gms:8-14`) ✅ exact.
- **preloop/presolve/scaling citations**: `preloop.gms:11-19`, `:25`, `:27-31`, `:33-34`, `:36-38`, `:36`;
  `presolve.gms:11-12`; `scaling.gms:8-10`; `exo/presolve.gms:10`;
  `selfsuff_reduced_bilateral22/preloop.gms:60-72`; `selfsuff_reduced_bilateral22/input.gms:71-83`;
  `exo/declarations.gms:20-24`; `selfsuff_reduced/declarations.gms:21-23` — **all** land on the claimed content ✅.
- **Removed-identifier claims verified absent repo-wide** (with positive control): bare `vm_cost_trade`,
  `v21_cost_trade_reg`, `q21_trade_bilat` → 0 hits ✅. Pre-#866 tree (`git show 1c2e7031c^:…`) confirms
  the doc's history: `q21_cost_trade_reg` + `q21_cost_trade` existed and `vm_cost_trade` /
  `v21_cost_trade_reg` were declared ✅. `selfsuff_reduced_bilateral22/presolve.gms` really is gone ✅.
- **`s21_trade_bal_damper` not consumed by any `.gms`** — repo-wide `rg` (incl. `scripts/`, `.R`) finds it
  only in `config/default.cfg:676` and `CHANGELOG.md`; positive control (`s21_cost_import`) hits 4 `.gms`
  files ✅. The doc's "not yet wired into module code" verdict is **correct**.

---

## 2. Bugs

### B1 — Minor — citation — `module_21.md:444`

> **Claim**: "**Source**: Cross-verified with Module 17 `equations.gms:17` and Module 16 `equations.gms`"

`modules/17_production/flexreg_apr16/equations.gms` is **15 lines long** — line 17 does not exist.
Module 17 has exactly one realization, so there is no other file this could mean. `vm_prod_reg` is
defined by `q17_prod_reg` at lines 10-11.

- **verify**: `wc -l modules/17_production/flexreg_apr16/equations.gms` → `15`;
  `ls -d modules/17_production/*/` → only `flexreg_apr16/`;
  `sed -n '17p' modules/17_production/flexreg_apr16/equations.gms` → empty.
- **fix**: replace with
  `modules/17_production/flexreg_apr16/equations.gms:10-11` (`q17_prod_reg(i2,k) .. vm_prod_reg(i2,k) =e= sum(cell(i2,j2), vm_prod(j2,k));`)
  and `modules/16_demand/sector_may15/equations.gms:20-85` (`q16_supply_*` populate `vm_supply`).

### B2 — Minor — citation — `module_21.md:520` (repeated at `:800`)

> **Claim**: "Defaults below verified against `config/default.cfg:644-708`"

The `21_trade` block in current develop is **`config/default.cfg:647-711`**. Line 644 is inside the
`20_processing` block; more importantly `cfg$gms$s21_min_trade_margin_forestry <- 62` sits at **line 711**,
outside the cited range — and that default is one of the four rows the doc's own table documents.

- **verify**: `grep -n "21_trade\|s21_\|c21_" config/default.cfg` → header at 647, block ends at 711
  (`s21_min_trade_margin_forestry`), next section header `22_land_conservation` at 714.
- **fix**: change both occurrences to `config/default.cfg:647-711`.

### B3 — Minor — citation — `module_21.md:798`

> **Claim**: "**Verified Against**: … `../modules/21_trade/selfsuff_reduced_bilateral22/{declarations,equations,preloop,presolve,postsolve,sets,input,realization}.gms`"

`selfsuff_reduced_bilateral22/presolve.gms` **does not exist** — and the doc says so itself three
times (lines 292, 435, 499: "its `presolve.gms` was deleted/removed"). The footer contradicts the body.
The list also omits `scaling.gms`, which does exist.

- **verify**: `test -f modules/21_trade/selfsuff_reduced_bilateral22/presolve.gms` → `MISSING`;
  `ls modules/21_trade/selfsuff_reduced_bilateral22/` → declarations, equations, input, input/,
  postsolve, preloop, realization, scaling, sets.
- **fix**: `…/selfsuff_reduced_bilateral22/{declarations,equations,preloop,postsolve,scaling,sets,input,realization}.gms`.

### B4 — Minor — formula — `module_21.md:601-603`

> **Claim**: "**Global Production Constraint** (`q21_trade_glo`): Enforces that regional production plus
> net imports **equals** supply requirements — Formula: `… =g= sum(i2, vm_supply(i2,k_trade)) + f21_trade_balanceflow(ct,k_trade)`"

Three errors in one bullet, all contradicting the doc's own (correct) §1 at lines 95-111:
(a) the constraint is **global** — `sum(i2, …)` over all regions, not regional;
(b) there is **no import term** in it (`v21_import_for_feasibility` appears in `q21_trade_reg` /
`q21_excess_dem`, not here);
(c) it is `=g=`, not an equality — the restated formula also drops the `sum(ct, …)` wrapper, leaving a
dangling `ct` index outside any sum (conceptual-pseudocode class).

- **verify**: `modules/21_trade/selfsuff_reduced/equations.gms:12-14` →
  `q21_trade_glo(k_trade).. sum(i2 ,vm_prod_reg(i2,k_trade)) =g= sum(i2, vm_supply(i2,k_trade)) + sum(ct,f21_trade_balanceflow(ct,k_trade));`
- **fix**: "Enforces that **global** production is ≥ **global** supply plus balance flows" and restore
  `+ sum(ct,f21_trade_balanceflow(ct,k_trade))`.

### B5 — Minor — formula — `module_21.md:667`

> **Claim**: "✅ Verify food balance holds: `sum(i, vm_prod_reg(i,k)) = sum(i, vm_supply(i,k))`"

No such equality is imposed anywhere in the realization: the only `=e=` in
`selfsuff_reduced/equations.gms` is line 57 (`v21_excess_prod` definition). Global clearing is `=g=`
**plus** `sum(ct,f21_trade_balanceflow(ct,k_trade))`, so a modeller running this check would raise a
false alarm on every commodity with a non-zero balance flow. The very next bullet (line 668) states the
correct `>=` form, so the doc contradicts itself.

- **verify**: `rg -n "=e=|=g=|=l=" modules/21_trade/selfsuff_reduced/equations.gms` → `=e=` only at line 57.
- **fix**: drop the equality bullet, or restate as
  `sum(i, vm_prod_reg.l(i,k)) >= sum(i, vm_supply.l(i,k)) + f21_trade_balanceflow(t,k)`.

### B6 — Minor — citation — `module_21.md:552`

> **Claim**: "`config/default.cfg` also lists `cfg$gms$s21_trade_bal_damper` (0.65) and a
> `c21_trade_scenario`-style scenario hook… Treat these **two config entries** as not yet wired into module code."

`c21_trade_scenario` is **not in `config/default.cfg` at all**. Repo-wide it exists only as a dangling
reference inside a code comment at `modules/21_trade/selfsuff_reduced_bilateral22/realization.gms:37`
— which the sentence's own parenthetical says, making the sentence self-contradictory. Only one of the
"two config entries" is a config entry. (The `s21_trade_bal_damper` half of the claim is **correct** and verified.)

- **verify**: `rg -n "c21_trade_scenario" .` → single hit, `./modules/21_trade/selfsuff_reduced_bilateral22/realization.gms:37`;
  `grep -n "c21_" config/default.cfg` → only `c21_trade_liberalization` (line 673).
- **fix**: "`config/default.cfg:676` lists `cfg$gms$s21_trade_bal_damper` (0.65), which no realization
  consumes. Separately, `selfsuff_reduced_bilateral22/realization.gms:37` still refers to a
  `c21_trade_scenario` switch that exists neither in the config nor in any `.gms` file (the live path is
  `s21_trade_scenario_adjustments` + `f21_trade_scenario_adjustments`)."

### B7 — Minor — default_value — `module_21.md:754` (also `:377`, `:524-529`)

> **Claim**: Limitation 6 — "Emergency imports only allowed for wood and woodfuel … **Impact**: Other
> commodities cannot use feasibility valve"; the Configuration Options tables list no `k_import21` row.

`k_import21` is a **user-facing config switch**, not a hard-coded model property:
`config/default.cfg:657` → `cfg$gms$k_import21 <- "wood, woodfuel"`, and
`scripts/start_functions.R:346` runs `lucode2::manipulateConfig(file.path(ll, "input.gms"), cfg$gms)`
over every realization's `input.gms` at run start. `CHANGELOG.md:434` documents the switch as the
deliberate replacement for `s21_trade_bal_damper`. Presenting the wood/woodfuel restriction as a
structural limitation understates what a user can change without touching `.gms` code.

- **verify**: `rg -n "k_import21" .` → `config/default.cfg:657`, `CHANGELOG.md:434,461`, plus the two
  realizations' `input.gms:12-13`; `rg -n "manipulateConfig" scripts/start_functions.R` → lines 337, 346.
- **fix**: add a `k_import21 | Commodities allowed emergency imports | wood, woodfuel` row to the
  Configuration Options table, and reword Limitation 6's Impact to "Other commodities cannot use the
  feasibility valve **by default**; the set is configurable via `cfg$gms$k_import21` (`config/default.cfg:657`)."

### B8 — Minor — other — `module_21.md:392-397` (interacts with `:406-417`)

> **Claim**: "### Core Trade Parameters" table lists 4 input files; the only table naming
> `f21_trade_margin` / `f21_trade_tariff` is headed "### Bilateral Trade Costs — `[⚠️ bilateral22 only]`"
> with "These input files are **not used** in the default `selfsuff_reduced` realization."

The default realization reads **six** input tables, including
`./modules/21_trade/input/f21_trade_margin.cs3` → `f21_trade_margin(h,kall)` and
`./modules/21_trade/input/f21_trade_tariff.cs3` → `f21_trade_tariff(h,kall)`
(`modules/21_trade/selfsuff_reduced/input.gms:42-52`) — the direct sources of `i21_trade_margin` and
`i21_trade_tariff`, i.e. of every number in `q21_cost_trade_margin` / `q21_cost_trade_tariff`. As
written, a reader scanning the two tables concludes those two parameters are bilateral22-only, which
contradicts the doc's own lines 241 and 264. (The bilateral22 note is literally true — the `.cs5`
*files* differ — but the shared parameter names make the omission actively misleading.)

- **verify**: `sed -n '42,52p' modules/21_trade/selfsuff_reduced/input.gms` → both `table` declarations
  with `$include "./modules/21_trade/input/f21_trade_margin.cs3"` and `…f21_trade_tariff.cs3`.
- **fix**: add two rows to Core Trade Parameters —
  `f21_trade_margin.cs3 | f21_trade_margin | Freight + insurance | (h,kall) | USD17MER/tDM` and
  `f21_trade_tariff.cs3 | f21_trade_tariff | Specific duty tariffs | (h,kall) | USD17MER/tDM` — and add
  "(same parameter *names*, different dimensions and files, in bilateral22)" to the bilateral table's note.

### B9 — Minor — citation — `module_21.md:731`

> **Claim**: Limitation 1 "Fixed Trade Patterns" — "**Source**: `realization.gms:22-23`"

`modules/21_trade/selfsuff_reduced/realization.gms:22-23` is the *definition* of `f21_self_suff`
("The superregional self-sufficiency ratios `f21_self_suff` define how much of the demand …"). The
statement the doc is sourcing — predetermination causing fixed trade patterns — is the `@limitations`
block at **lines 33-34** ("This realization depends on predetermined self-sufficiency rates and export
shares, which leads to a relative fixed trade pattern").

- **verify**: `sed -n '22,23p;33,34p' modules/21_trade/selfsuff_reduced/realization.gms`.
- **fix**: cite `modules/21_trade/selfsuff_reduced/realization.gms:33-34` (optionally 22-27 as context).

### B10 — Minor — mechanism — `module_21.md:657`

> **Claim**: "The coupled system of equations forms a square system (# variables = # equations) with unique solution"

MAgPIE resolves C5 by **optimization**, not by solving a square system:
`modules/80_optimization/nlp_apr17/solve.gms:34` → `solve magpie USING nlp MINIMIZING vm_cost_glo;`
(default `cfg$gms$optimization <- "nlp_apr17"`, `config/default.cfg:2303`). Eight of module 21's nine
equations are inequalities (`=g=`/`=l=`), so variables strictly outnumber binding constraints and
neither squareness nor uniqueness holds. The surrounding claim ("all optimized simultaneously in the
same SOLVE") is correct — only the square-system/uniqueness gloss is wrong.
(Checked and **not** flagged: the "CONOPT/IPOPT" mention at line 658 is legitimate — `nlp_ipopt` is a
real non-default realization, `modules/80_optimization/nlp_ipopt/solve.gms:13`.)

- **verify**: `rg -n "solve magpie" modules/80_optimization/`; `rg -n "=e=|=g=|=l=" modules/21_trade/selfsuff_reduced/equations.gms` → 1×`=e=`, 8× inequality.
- **fix**: "All coupled variables are solved **simultaneously** in one `solve magpie USING nlp MINIMIZING
  vm_cost_glo` (`modules/80_optimization/nlp_apr17/solve.gms:34`); the cycle is resolved by the optimizer,
  not by sequential iteration. (Constraints are inequalities, so this is a cost-minimizing NLP, not a
  square equation system.)"

### B11 — Informational — other — `module_21.md:412`

> **Claim**: bilateral table row — `f21_trade_margin_bilat.cs5 | f21_trade_margin | … | USD17MER/tDM`

The code declares this parameter as **USD05MER**:
`modules/21_trade/selfsuff_reduced_bilateral22/input.gms:71` →
`parameter f21_trade_margin(i_ex,i_im,kall) Bilateral freight and insurance costs between region pairs (USD05MER per tDM)`,
and `preloop.gms:12` assigns it **unconverted** to `i21_trade_margin`, which `declarations.gms:9`
labels USD17MER. The unit mismatch is inside the code; the doc silently picks one side. Not asserting
which label is right — flagging that the doc contradicts the declaration it cites.

- **verify**: `sed -n '71p' …/selfsuff_reduced_bilateral22/input.gms`; `sed -n '9p;12p' …/declarations.gms …/preloop.gms`.
- **fix**: keep USD17MER but add "(the `f21_trade_margin` declaration in `…/input.gms:71` still says
  USD05MER while `i21_trade_margin` (`declarations.gms:9`) says USD17MER and `preloop.gms:12` applies no
  conversion — an unresolved label inconsistency upstream)".

### B12 — Informational — citation — `module_21.md:34, 51, 53, 59, 76, 85, 220, 264, 286, 320, 343, 362, 377, 731, 755`

Roughly 15 citations use a **bare filename** (`sets.gms:11-21`, `input.gms:8`, `preloop.gms:25`,
`realization.gms:31`, `equations.gms:53-54`, …) while the rest of the doc uses the required full form
`modules/21_trade/selfsuff_reduced/<file>.gms:LINE` (verifiers MANDATE 16). All of the bare ones resolve
correctly to the default realization *in context*, but three realizations own same-named files here, so
the bare form is ambiguous when a line is quoted out of context (this is exactly how the `input.gms:12-13`
citation at lines 377/755 acquired its inline "(k_import21 is declared in selfsuff_reduced/input.gms,
not sets.gms)" patch).

- **verify**: all 15 checked; each resolves to the `selfsuff_reduced` file and the claimed content is present.
- **fix**: mechanical prefix pass — `modules/21_trade/selfsuff_reduced/` in front of each bare filename.

---

## 3. Deferred (not verifiable / not flagged)

- Trade-regime glosses at `module_21.md:321-326` ("free2000 – Historical free trade baseline",
  "l909090r808080 – livestock 90/90/90, rest 80/80/80"): the set members exist verbatim
  (`sets.gms:31-46`) but carry no descriptions in code. The `l909090r808080` gloss is consistent with
  `config/default.cfg:662-664`; `free2000`'s is unverifiable from the repo.
- `f21_trade_balanceflow` sign: the `.cs3` inputs are run-time products (`modules/21_trade/input/` holds
  only `files`), so I could not check whether balance flows can be negative — this is why B5's proposed
  replacement keeps the balance-flow term explicit rather than asserting `production >= supply`.
- "Total Lines: ~79" (`module_21.md:6`) vs `wc -l` = 78 — approximate by construction, not flagged.
- `develop @ee98739fd` provenance stamp at `module_21.md:623`: a stale-by-design audit marker, not a
  code claim. Current develop head is `2c02843ec`.
- `f21_exp_shr` (`module_21.md:501`, "no longer exist[s]"): correct as a *parameter* claim; the token
  does survive in a stale code comment at `modules/21_trade/selfsuff_reduced/realization.gms:26`. That is
  an upstream code-comment defect, not a doc defect.
- Doc §"Common Issues" and §"Required Testing" advisory content: judgment/advisory, no code counterpart.

---

## 4. Net assessment

The equation layer — the part a user would act on — is **clean**: 9/9 formulas verbatim, 9/9 line
ranges exact, macro expansion exact, and the interface-variable attribution (declared/populated/read,
producer and consumer sets, 1-provides/2-depends topology) matches both the role map and independent
both-endpoints greps. No Critical or Major bug survived verification.

The defects cluster in **secondary, non-equation prose**: verification footers (B3, B2), cross-doc
"Source" lines (B1, B9), the conservation-law restatement and testing protocol (B4, B5), and two places
where a configurable default is presented as a fixed property (B7) or an input table is incomplete (B8).
Six of the twelve are one-line mechanical fixes.
