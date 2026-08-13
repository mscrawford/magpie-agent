# R61 depth audit — `modules/module_21.md` — lens: `mechanism_direction`

**Ground truth**: read-only `develop` worktree @ `2c02843ec` ("Merge pull request #919 from alexkoberle/dyn_reg_tau").
**Default realization**: `selfsuff_reduced` (`config/default.cfg:653`, `cfg$gms$trade <- "selfsuff_reduced"`) — confirmed, doc leads with it correctly.
**Claims verified**: 118 load-bearing, code-checkable claims.
**Bugs found**: 10 (0 Critical, 4 Major, 5 Minor, 1 Informational).

---

## Verdict summary

The doc's **structural spine is accurate and unusually well maintained**. Everything in the highest-risk classes checked out clean:

- All **9 equation formulas** of the default realization transcribe the source verbatim, and all 9 file:line citations (`modules/21_trade/selfsuff_reduced/equations.gms:12-14, 18-19, 31-35, 39-42, 47-51, 56-58, 62-65, 69-72, 76-78`) are exact.
- The `m21_baseline_production` macro expansion matches `core/macros.gms:115-119` character-for-character.
- **Interface attribution is correct in all three roles.** `vm_cost_trade_tariff` / `_margin` / `_feasibility` are DECLARED in `modules/21_trade/selfsuff_reduced/declarations.gms:21-23`, POPULATED only by M21, READ outside M21 **only** by `modules/11_costs/default/equations.gms:30-32`. Both-endpoints greps and `audit/integrated/depth_rolemap.json` agree. "Provides to 1 module / depends on 2 modules" is correct at the `vm_` level.
- The blast-radius claim (doc:690-692) is exactly right: `vm_prod_reg` read_by = {16,17,18,20,21,38,50,70,71}; excluding M21 itself that is 8, plus M11 = 9.
- Set counts all correct: `k_notrade` = 8, `k_trade` = 33, `k_hardtrade21` = 16 (`modules/21_trade/selfsuff_reduced/sets.gms:11-29`).
- Equation counts 9 / 3 / 9 verified by enumeration in all three realizations; the bilateral22 equation table, its 6 parameter dimensions, and all 10 of its scalars with defaults are exact.
- Four "no longer exists" claims (`vm_cost_trade`, `v21_cost_trade_reg`, `q21_trade_bilat`, `f21_exp_shr` as a declared parameter) confirmed absent **with a positive control** (13 files match `vm_cost_trade_tariff` in the same tree).
- The config note at doc:552 is correct: `s21_trade_bal_damper` is orphaned (only `config/default.cfg:676` + CHANGELOG), and `c21_trade_scenario` survives only as a comment in `modules/21_trade/selfsuff_reduced_bilateral22/realization.gms:37`.

The bugs cluster where the doc stops transcribing and starts **narrating mechanism** — the "Participates In", "Circular Dependencies", and "Limitations" sections. Three of the four Major findings are mechanism/direction errors that the doc's own earlier sections contradict.

---

## BUG-01 — Major — `mechanism`

**doc**: `module_21.md:601`
> "**Global Production Constraint** (`q21_trade_glo`): Enforces that regional production plus net imports equals supply requirements"

**Reality**: `q21_trade_glo` is indexed on `(k_trade)` only and sums **globally** over `i2`; it is a `=g=` inequality; and there is **no import term** — the RHS addend is `f21_trade_balanceflow`, a domestic FAO mass-balance correction, not imports.

```gams
 q21_trade_glo(k_trade)..
  sum(i2 ,vm_prod_reg(i2,k_trade)) =g=
  sum(i2, vm_supply(i2,k_trade)) + sum(ct,f21_trade_balanceflow(ct,k_trade));
```

Three independent errors in one sentence: scope (regional → global), relation (equals → ≥), and an invented "net imports" term. The doc **contradicts itself two lines later** (`module_21.md:602` prints the correct global `=g=` form), and again at `module_21.md:102` ("Global production ≥ global supply + balance flows") and `module_21.md:111` ("Constraint Type: Greater-than-or-equal (≥)").

**Evidence**: `modules/21_trade/selfsuff_reduced/equations.gms:12-14`
**verify_cmd**: `sed -n '12,14p' modules/21_trade/selfsuff_reduced/equations.gms` → prints the block above; `rg -n "=e=|=g=|=l=" modules/21_trade/selfsuff_reduced/equations.gms` → line 13 is `=g=`.
**Fix**: replace with — "Enforces that **global** production is at least global supply plus the domestic balance flow: `sum(i2, vm_prod_reg) =g= sum(i2, vm_supply) + f21_trade_balanceflow`. There is no import variable in this realization; the constraint is global, not regional, and is an inequality (production surplus is allowed)."

---

## BUG-02 — Major — `mechanism`

**doc**: `module_21.md:656-658`
> "- The coupled system of equations forms a square system (# variables = # equations) with unique solution
> - GAMS solver (CONOPT/IPOPT) solves all equations together in one optimization"

**Reality**: MAgPIE is a **cost-minimizing NLP**, not a square equation system. The solve is
`solve magpie USING nlp MINIMIZING vm_cost_glo;` (`modules/80_optimization/nlp_apr17/solve.gms:34`, the default realization per `config/default.cfg:2303` `cfg$gms$optimization <- "nlp_apr17"`). **8 of M21's 9 equations are inequalities** (`=g=` at equations.gms:13, 19, 32, 48, 63, 70, 77; `=l=` at 40) — only `q21_excess_supply` is `=e=`. A square system requires all `=e=`; here the solution is pinned by the *objective*, not by an equation count. Uniqueness is also not established: `solve.gms:53-70` retries with CONOPT4 alternate settings and falls back to CONOPT3 when `modelstat > 2`, which is local-optimum behaviour, not a unique-root guarantee.

The clause "optimized simultaneously in the same GAMS SOLVE statement" (doc:656, first half) **is** correct — the error is the square-system/unique-solution gloss appended to it.

**Evidence**: `modules/80_optimization/nlp_apr17/solve.gms:34`; `modules/21_trade/selfsuff_reduced/equations.gms:13,19,32,40,48,63,70,77`
**verify_cmd**: `rg -n "=e=|=g=|=l=" modules/21_trade/selfsuff_reduced/equations.gms` → 8 inequalities, 1 equality; `rg -n "solve magpie" modules/80_optimization/nlp_apr17/solve.gms` → `solve magpie USING nlp MINIMIZING vm_cost_glo;` (line 34).
**Fix**: "**Resolution Mechanism**: simultaneous constrained optimization. All three modules' variables are solved in one `solve magpie USING nlp MINIMIZING vm_cost_glo` (`modules/80_optimization/nlp_apr17/solve.gms:34`). The trade constraints are inequalities (8 of 9 in `selfsuff_reduced`), so the system is **not** square; the solution is determined by cost minimization subject to those bounds, and CONOPT4 returns a local optimum (with retry logic at `solve.gms:53-70`), not a provably unique one."

---

## BUG-03 — Major — `mechanism` (capability-vs-default inversion)

**doc**: `module_21.md:753-756`
> "### 6. Limited Feasibility Imports … **Impact**: Other commodities **cannot** use feasibility valve, may cause infeasibilities"

**Reality**: `k_import21` is a **user-facing config switch**, not a hard-coded limit. `config/default.cfg:657` sets `cfg$gms$k_import21 <- "wood, woodfuel"` under the header "*options for `selfsuff_reduced` and `selfsuff_reduced_bilateral22` realizations: Commodities that can have additional imports to maintain feasibility*". At run start `scripts/start_functions.R:339-349` walks every module realization and calls `lucode2::manipulateConfig(file.path(ll, "input.gms"), cfg$gms)` (line 346), which rewrites the `k_import21` set literal in `modules/21_trade/selfsuff_reduced/input.gms:12-13` from the config value.

The set-rewrite path is confirmed in the installed `lucode2` source, not merely inferred. For `.gms` targets `manipulateConfig` builds `_pattern2`:

```
((\n|^)[\t ]*(scalar|parameter|set|)s?[\t ]*<NAME>(|\([^\)]*\))(/|[\t ]+("[^"]*"|)[^"/;]*/))[^/]*
```

`set`/`sets` is an explicit alternative, and `(|\([^\)]*\))` matches the domain `(k_trade)` — i.e. it matches `k_import21(k_trade) Commodities … / wood, woodfuel /` exactly and replaces the value between the slashes (multi-element vectors are joined with `, `). `CHANGELOG.md:434` records the switch being introduced precisely for this purpose ("Replaced `cfg$gms$s21_trade_bal_damper` in favour of `cfg$gms$k_import21`, which allows for additional imports to maintain feasibility").

So wood/woodfuel is the **default**, not a capability boundary. A user hitting an infeasibility on, say, `livst_rum` would be told by this doc that the valve is unavailable, when the fix is a one-line config edit.

Compounding: the **Configuration Options table** (`module_21.md:522-531`) omits `k_import21` entirely, and both places the set is cited (`module_21.md:377`, `module_21.md:755`) point only at `input.gms:12-13` without naming the config hook.

**Evidence**: `config/default.cfg:655-657`; `scripts/start_functions.R:346`; `modules/21_trade/selfsuff_reduced/input.gms:11-14`
**verify_cmd**: `rg -n "k_import21" config/default.cfg scripts/ CHANGELOG.md` → `config/default.cfg:657`, `CHANGELOG.md:434,461`; `grep -n "manipulateConfig" scripts/start_functions.R` → lines 337, 346; `Rscript -e 'print(deparse(lucode2::manipulateConfig))'` → `_pattern2` regex contains the `(scalar|parameter|set|)s?` alternation shown above (installed lucode2, R 4.5 library).
**Fix**: change the Impact line to "By **default** only wood and woodfuel may use the valve. This is configurable: `cfg$gms$k_import21` (`config/default.cfg:657`) is written into the `k_import21` set in `modules/21_trade/selfsuff_reduced/input.gms:12-13` at run start by `scripts/start_functions.R:346`. Adding commodities widens the valve at a cost of `s21_cost_import` = 1500 USD17MER/tDM." Add `k_import21` to the Configuration Options table.

---

## BUG-04 — Major — `mechanism` (capability-vs-default)

**doc**: `module_21.md:775`
> "### 10. No Bilateral Trade Policy Dynamics … **Where**: Tariffs and margins **can fade out** but not change structurally"

**Reality**: In the **default** `selfsuff_reduced` there is no tariff fade of any kind — tariffs are a single time-invariant superregional `(h,k)` rate switched on/off:

```gams
if ((s21_trade_tariff=1),
    i21_trade_tariff(h,k_trade) = f21_trade_tariff(h,k_trade);
elseif (s21_trade_tariff=0),
    i21_trade_tariff(h,k_trade) = 0;
);
```

There are no `startyear`/`targetyear`/`factor` scalars in `modules/21_trade/selfsuff_reduced/input.gms:16-20`. And **margins never fade in any realization** — they are copied once (`preloop.gms:25`) and floored for forestry (`preloop.gms:33-34`); bilateral22 is the same (`preloop.gms:12-14, 123-124`). Only bilateral22's *tariffs* fade (`modules/21_trade/selfsuff_reduced_bilateral22/preloop.gms:60-72`).

The doc **states the opposite correctly 434 lines earlier** at `module_21.md:341`: "*The bilateral dimensions and the `startyear`/`targetyear`/`factor` tariff-fade scalars do not exist in the default `selfsuff_reduced` realization*."

**Evidence**: `modules/21_trade/selfsuff_reduced/preloop.gms:25,27-31,33-34`; `modules/21_trade/selfsuff_reduced/input.gms:16-20`; `modules/21_trade/selfsuff_reduced_bilateral22/preloop.gms:60-72`
**verify_cmd**: `rg -n "s21_trade_tariff_factor|s21_trade_tariff_startyear|s21_trade_tariff_targetyear" modules/21_trade/selfsuff_reduced/` → **no match** (positive control: same pattern in `selfsuff_reduced_bilateral22/` returns input.gms:18-20 + preloop.gms:64,68-71).
**Fix**: "**Where**: In the default `selfsuff_reduced`, tariffs are only switched on/off (`s21_trade_tariff`, `preloop.gms:27-31`) — there is no fade. A linear tariff fade toward `s21_trade_tariff_factor` exists **only** in `selfsuff_reduced_bilateral22` (`preloop.gms:60-72`). Margins never fade in any realization."

---

## BUG-05 — Minor — `citation`

**doc**: `module_21.md:444`
> "**Source**: Cross-verified with Module 17 `equations.gms:17` and Module 16 `equations.gms`"

**Reality**: `modules/17_production/flexreg_apr16/equations.gms` is **15 lines long** — line 17 does not exist. `vm_prod_reg` is defined at **lines 10-11**:

```gams
q17_prod_reg(i2,k) ..
vm_prod_reg(i2,k) =e= sum(cell(i2,j2), vm_prod(j2,k));
```

Also violates MANDATE-16 (bare `equations.gms:17` rather than the full `modules/NN_name/realization/file.gms:LINE` form used everywhere else in this doc).

**Evidence**: `modules/17_production/flexreg_apr16/equations.gms:10-11`
**verify_cmd**: `wc -l modules/17_production/flexreg_apr16/equations.gms` → `15`; `sed -n '10,11p'` → the `q17_prod_reg` block.
**Fix**: "**Source**: `vm_prod_reg` defined at `modules/17_production/flexreg_apr16/equations.gms:10-11` (`q17_prod_reg`); `vm_supply` populated in `modules/16_demand/sector_may15/`."

---

## BUG-06 — Minor — `data_flow_direction` (input inventory / realization mislabel)

**doc**: `module_21.md:392-397` (table) + `module_21.md:406-408`
> "### Bilateral Trade Costs — `[⚠️ bilateral22 only]` … These input files are **not used** in the default `selfsuff_reduced` realization." — with the table rows keyed on parameter names `f21_trade_margin` / `f21_trade_tariff`.

**Reality**: The literal statement about the two `.cs5` *files* is true, but the section attaches the parameter **names** `f21_trade_margin` / `f21_trade_tariff` exclusively to bilateral22 — and the default realization reads parameters of **exactly those names** from two `.cs3` files that appear in **no table anywhere in the doc**:

```gams
table f21_trade_margin(h,kall) Costs of freight and insurance (USD17MER per tDM)
$include "./modules/21_trade/input/f21_trade_margin.cs3"
table f21_trade_tariff(h,kall) Specific duty tariffs (USD17MER per tDM)
$include "./modules/21_trade/input/f21_trade_tariff.cs3"
```

The default realization reads **six** input tables; the "Core Trade Parameters" table lists only four. The two missing ones are precisely the parameters that drive `q21_cost_trade_tariff` and `q21_cost_trade_margin` — i.e. all of M21's contribution to the objective function.

**Evidence**: `modules/21_trade/selfsuff_reduced/input.gms:42-52` (vs. the four tables at `input.gms:22-40`)
**verify_cmd**: `rg -n "^table|^parameter|\\\$include" modules/21_trade/selfsuff_reduced/input.gms` → 6 `$include` directives: `f21_trade_bal_reduction.cs3`, `f21_trade_self_suff.cs3`, `f21_trade_domestic_supply.cs3`, `f21_trade_balanceflow.cs3`, `f21_trade_margin.cs3`, `f21_trade_tariff.cs3`.
**Fix**: add two rows to the Core Trade Parameters table — `f21_trade_margin.cs3` → `f21_trade_margin` (h,kall), USD17MER/tDM, `input.gms:42-46`; `f21_trade_tariff.cs3` → `f21_trade_tariff` (h,kall), USD17MER/tDM, `input.gms:48-52` — and retitle the bilateral section "Bilateral Trade Cost **files** (`*_bilat.cs5`) — bilateral22 only; the same parameter *names* are re-used in `selfsuff_reduced` with `(h,kall)` dimensions."

---

## BUG-07 — Minor — `formula`

**doc**: `module_21.md:667`
> "- ✅ Verify food balance holds: `sum(i, vm_prod_reg(i,k)) = sum(i, vm_supply(i,k))`"

**Reality**: The model never enforces this equality. `q21_trade_glo` is `=g=` **and** carries the `f21_trade_balanceflow` addend, so the correct identity is `sum(i, vm_prod_reg(i,k)) >= sum(i, vm_supply(i,k)) + f21_trade_balanceflow(ct,k)`. Running the doc's test as written produces false failures whenever production exceeds demand or the balance flow is non-zero. The **very next bullet** (`module_21.md:668`) states the correct `>=` version, so the two required tests contradict each other.

**Evidence**: `modules/21_trade/selfsuff_reduced/equations.gms:12-14`
**verify_cmd**: `sed -n '12,14p' modules/21_trade/selfsuff_reduced/equations.gms` → `=g=` with the `f21_trade_balanceflow` term.
**Fix**: delete the equality bullet; amend the surviving bullet to include the balance-flow term.

---

## BUG-08 — Minor — `citation`

**doc**: `module_21.md:520` (and repeated in the footer, `module_21.md:800`)
> "Defaults below verified against `config/default.cfg:644-708` (2026-05)."

**Reality**: The 21_trade block runs `config/default.cfg:647-711`. Lines 644-646 belong to **20_processing** (`cfg$gms$c20_scp_type` at 645), and the cited range **stops short of line 711**, which is `cfg$gms$s21_min_trade_margin_forestry <- 62` — a default the doc itself tabulates at `module_21.md:529`. So the one config default most likely to be spot-checked falls outside the cited evidence range.

**Evidence**: `config/default.cfg:647` (section header), `:653`, `:711`, `:714` (next section header)
**verify_cmd**: `rg -n "s21_" config/default.cfg` → 659, 676, 681, 686, 691, 697, 701, 704, 707, **711**; `grep -n "21_trade\|22_land_conservation" config/default.cfg` → 647 and 714.
**Fix**: change both citations to `config/default.cfg:647-711`.

---

## BUG-09 — Minor — `mechanism`

**doc**: `module_21.md:738-740`
> "### 3. Bilateral Costs Are Static … **Where**: `i21_trade_margin`, `i21_trade_tariff` set in preloop"

**Reality**: The default realization has **no bilateral costs**. Both parameters are declared superregional:

```gams
 i21_trade_margin(h,k_trade)                    Trade margins (USD17MER per tDM)
 i21_trade_tariff(h,k_trade)                    Trade tariffs (USD17MER per tDM)
```

Bilateral `(i_ex,i_im,…)` dimensions exist only in `selfsuff_reduced_bilateral22/declarations.gms:9-10`. The doc states this correctly at `module_21.md:24` ("Margins and tariffs are applied at the superregional level `(h,k)` — **not** bilateral between region pairs"), so the heading contradicts the Key Design section.

**Evidence**: `modules/21_trade/selfsuff_reduced/declarations.gms:11-12`
**verify_cmd**: `sed -n '11,12p' modules/21_trade/selfsuff_reduced/declarations.gms` → `(h,k_trade)` for both.
**Fix**: retitle "### 3. Trade Costs Are Static" and add "in the default realization these are **superregional** `(h,k)`, not bilateral (`declarations.gms:11-12`); bilateral rates exist only in `selfsuff_reduced_bilateral22`."

---

## BUG-10 — Informational — `attribution_declare`

**doc**: `module_21.md:298-318` (Algorithm 1), `module_21.md:526`, `module_21.md:628-630`

The doc quotes `sm_fix_SSP2` four times as the switch that gates the trade-liberalization regime, and its Algorithm-1 logic ("Until `sm_fix_SSP2` … After `sm_fix_SSP2` …") is the module's central time-dependent mechanism — but it never says where `sm_fix_SSP2` comes from or what its value is.

**Reality**: `sm_fix_SSP2` is an `sm_`-prefixed **cross-module interface scalar owned by Module 09 (Drivers)**, declared with default 2025:

```gams
  sm_fix_SSP2               year until which all parameters are fixed to SSP2 values (year) / 2025 /
```

Read by M21 at `modules/21_trade/selfsuff_reduced/preloop.gms:12`.

Note: the "depends on **2 modules**" count at `module_21.md:623` is **not** itself wrong — the repo's own attribution tooling (`scripts/check_attribution_omissions.py`, prefix set `vm_/pm_/im_/pcm_/fm_`) scopes dependency counts to endogenous interface variables and excludes `sm_` scalars. Flagged as Informational only.

**Evidence**: `modules/09_drivers/aug17/input.gms:22`; `modules/21_trade/selfsuff_reduced/preloop.gms:12`
**verify_cmd**: `rg -n "sm_fix_SSP2" modules/09_drivers/` → `aug17/input.gms:22` (declaration, `/ 2025 /`) and `aug17/preloop.gms:37`.
**Fix**: at `module_21.md:314`, add "(`sm_fix_SSP2` = 2025 by default, declared in `modules/09_drivers/aug17/input.gms:22` — Module 09 Drivers)".

---

## Deferred (not bugs — unverifiable, ambiguous, or house convention)

1. **`=g=` paraphrased as `=` in "Meaning" lines** (`module_21.md:196`, `:236`, `:259`, `:281`). Each equation's formula block immediately above prints the correct `=g=`, and cost minimization drives these to bind, so a careful reader is not misled. Reported as a class note, not individual bugs. BUG-01 is flagged separately because it *also* gets the scope and the RHS terms wrong.
2. **"regional" used for superregional `(h2)` constraints** (`module_21.md:20`, `:142`, `:177`, `:218`). The doc self-corrects at `:125` and in Limitation 4 (`:743-746`), which names `q21_trade_reg`/`q21_trade_reg_up`/`q21_excess_supply` explicitly. Judged imprecision rather than error.
3. **Trade-regime glosses** (`module_21.md:321-324`: "`free2000` — Historical free trade baseline", "`globalized` — Full global trade", etc.). `modules/21_trade/selfsuff_reduced/sets.gms:31-46` lists the 13 members with no descriptions, and `config/default.cfg:661-668` documents only the three `l…r…` regimes. The semantics live in `f21_trade_bal_reduction.cs3`, which is gitignored/run-time-generated — not checkable offline. Cannot confirm or refute.
4. **`f21_trade_margin` unit in bilateral22.** Doc `module_21.md:412` says USD17MER/tDM; `modules/21_trade/selfsuff_reduced_bilateral22/input.gms:71` declares it "(USD05MER per tDM)" while `declarations.gms:9` says USD17MER for the `i21_` copy — and `preloop.gms:12` copies f→i with no conversion. The **code contradicts itself**; not attributable to the doc. Worth a separate code-side issue.
5. **"releases the fix on `vm_cost_trade_feasibility`"** (`module_21.md:290`). Faithfully restates the code comment at `modules/21_trade/selfsuff_reduced/presolve.gms:8-9`, but no `.fx` on `vm_cost_trade_feasibility` exists anywhere in `selfsuff_reduced` (only in `exo/presolve.gms:10`), so `presolve.gms:11-12` is a no-op on a positive variable. The stale comment is a code artifact, not a doc error.
6. **Stale `f21_exp_shr` in the code's own prose.** `modules/21_trade/selfsuff_reduced/realization.gms:26` still says "The superregional export shares `f21_exp_shr`" though no such parameter is declared. The doc is **right** (`module_21.md:218`, `:399-404`: computed internally as `i21_exp_shr` in `preloop.gms:21-23`). Suggest the doc add a one-line note flagging the stale code comment so future readers don't "correct" the doc back.
7. **`s21_trade_scenario_adjustments` in the PR-#866 sentence** (`module_21.md:520`). It exists at `modules/21_trade/selfsuff_reduced_bilateral22/input.gms:26` (default 0) and is consumed at `preloop.gms:94`, but it is **not** in `config/default.cfg` (verified: `rg -n "s21_trade_scenario_adjustments" .` → only those two module files). Whether the doc's "added" means "added to config" or "added as a module scalar" is genuinely ambiguous; not flagged.
8. **Provenance stamp `develop @ee98739fd`** (`module_21.md:623`). Current HEAD is `2c02843ec`; the referenced commit is not in this worktree's recent history. Not checkable as a correctness claim.
9. **`c21_trade_liberalization` = 0 edge case.** `q21_trade_reg_up` divides by `sum(ct,i21_trade_bal_reduction(ct,k_trade))` (`equations.gms:42`), so the doc's "Reduction factor = 0 → all to comparative advantage pool" (`module_21.md:317`) implies a division by zero. Whether any shipped regime actually reaches 0 depends on the gitignored `.cs3`. Code-side concern, not a doc error.

---

## Method notes

- All greps run as standalone commands (no `find … -exec … +` chaining, no bare `grep -r`).
- Every absence claim carries a positive control in the same directory (e.g. `vm_cost_trade_tariff` returns 13 files in `modules/` before concluding `vm_cost_trade` is absent).
- Interface attribution checked against `audit/integrated/depth_rolemap.json` **first**, then confirmed with both-endpoints `rg` on `NAME(` and `NAME.` forms. Map and code agreed on every variable checked; no discrepancies to report.
