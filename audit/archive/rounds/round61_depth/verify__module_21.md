# Adversarial verification — `modules/module_21.md` (R61 depth)

**Ground truth**: read-only develop worktree @ `2c02843ec` (`modules/…`, `config/default.cfg`,
`scripts/start_functions.R`, `CHANGELOG.md`). Role map: `audit/integrated/depth_rolemap.json`.
**Default realization**: `cfg$gms$trade <- "selfsuff_reduced"` (`config/default.cfg:653`).

**Headline**: 7/7 bugs **UPHELD**, 0 refuted, 0 citation failures. Two pairs are near-duplicates
(`:23`≡`:44` on doc line 657; `:22`≡`:45` on doc lines 753–756) and should be merged before fixing.
The strongest finding (`:22`/`:45`) was confirmed **empirically**, not by reading a regex.

---

## Global mechanical facts established once (reused below)

`modules/21_trade/selfsuff_reduced/equations.gms` (78 lines) — full enumeration, read this session:

| # | Equation | Name line | Relation | Relation line |
|---|----------|-----------|----------|---------------|
| 1 | `q21_trade_glo(k_trade)` | 12 | `=g=` | 13 |
| 2 | `q21_notrade(h2,k_notrade)` | 18 | `=g=` | 19 |
| 3 | `q21_trade_reg(h2,k_trade)` | 31 | `=g=` | 32 |
| 4 | `q21_trade_reg_up(h2,k_trade)` | 39 | `=l=` | 40 |
| 5 | `q21_excess_dem(k_trade)` | 47 | `=g=` | 48 |
| 6 | `q21_excess_supply(h2,k_trade)` | 56 | **`=e=`** | 57 |
| 7 | `q21_cost_trade_tariff(h2)` | 62 | `=g=` | 63 |
| 8 | `q21_cost_trade_margin(h2)` | 69 | `=g=` | 70 |
| 9 | `q21_cost_trade_feasibility(h2)` | 76 | `=g=` | 77 |

→ **9 equations, 8 inequalities (7×`=g=`, 1×`=l=`), exactly 1 equality.** Cross-checked against
`modules/21_trade/selfsuff_reduced/declarations.gms:27-35` (9 `q21_` declarations, no more).

Complete enumeration of cross-module interface identifiers referenced anywhere in
`modules/21_trade/selfsuff_reduced/*.gms`
(`rg -oN "\b(vm_|pm_|im_|fm_|sm_|pcm_)[A-Za-z0-9_]+"`, sorted unique):

- `vm_prod_reg` — read (equations.gms) → **M17**
- `vm_supply` — read (equations.gms) → **M16**
- `sm_fix_SSP2` — read (preloop.gms:12, prose at realization.gms:13) → **M09**
- `vm_cost_trade_tariff` / `_margin` / `_feasibility` — declared + populated by M21 (own outputs)

**There is no fourth cross-module input.** This is the closed set.

---

## `module_21:12` — Missing M09 dependency (`sm_fix_SSP2`) — **UPHELD**

### STEP A — mechanical citation check

| Citation | test -f | wc -l | Line content | OK |
|---|---|---|---|---|
| `modules/09_drivers/aug17/input.gms:22` | yes | 61 | `  sm_fix_SSP2               year until which all parameters are fixed to SSP2 values (year) / 2025 /` | ✅ |
| `modules/21_trade/selfsuff_reduced/preloop.gms:12` | yes | 38 | ` if(m_year(t_all) <= sm_fix_SSP2,` | ✅ |
| `config/default.cfg:210` (proposed-fix context) | yes | — | `cfg$gms$drivers <- "aug17"          # def = aug17` | ✅ |
| `reference/GAMS_MAgPIE_Patterns.md:265` | yes | 1059 | `| \`sm_\` | **Shared scalar** | \`sm_carbon_fraction\` |` | ✅ |

`citation_ok = true`.

### STEP B — class: `consumer_set` (module-level dependency set)

### STEP C — independent re-derivation

1. **Producer is unique.** `rg -n "sm_fix_SSP2" modules/ core/` → the only *declaration* is
   `modules/09_drivers/aug17/input.gms:22`; every other hit is a read (M13, M21, M22, M29, M57,
   M60, M70, M09's own preloop). `rg -n "sm_fix_SSP2" core/` → **exit 1**.
   *Positive control*: `rg -c "sm_" core/*.gms` → `core/declarations.gms:1`, `core/calculations.gms:3`
   — the search works in `core/`, the token is genuinely absent there.
2. **M09 has one realization and it is the default.** `ls modules/09_drivers/` → `aug17`, `input`,
   `module.gms`. `config/default.cfg:210` pins `aug17`. No realization ambiguity.
3. **It is a formal module-21 interface input, not incidental prose.**
   `modules/21_trade/exo/not_used.txt` reads exactly:
   ```
   name,type,reason
   sm_fix_SSP2,input,not needed
   ```
   The MAgPIE `not_used.txt` convention only lists **module inputs** a realization declines. That
   the `exo` realization must formally decline `sm_fix_SSP2` proves it is part of module 21's
   declared input interface — and `selfsuff_reduced` uses it.
4. **The role map cannot see this class.** `depth_rolemap.json` has 139 keys, **zero** beginning
   `sm_` (checked programmatically). The auditor's stated blind-spot rationale is correct; this is
   a true negative of the map, not a contradiction of it.
5. **Doc self-contradiction confirmed.** `modules/module_21.md:300-318` reproduces the
   `preloop.gms` block verbatim and explains the `sm_fix_SSP2` gate in prose, while
   `modules/module_21.md:623` ("depends on **2 modules**") and `:628` ("**Depends On** (2 direct
   dependencies)") deny it.

**Verdict: UPHELD.**

**One scoping refinement for the fix** (does not change the verdict): of the three doc anchors the
auditor lists, `:575-583` sits under the heading *"Upstream Dependencies (**Variables Used**)"* —
that subsection is explicitly variable-scoped, so omitting a shared **scalar** there is defensible.
The defect is squarely at `:623` and `:628`, which are **module**-level counts. Fix those two; at
`:575-583` add a note rather than a fourth numbered "variable".

---

## `module_21:22` — `k_import21` presented as a hard limit — **UPHELD (empirically)**

### STEP A — mechanical citation check

| Citation | test -f | wc -l | Line content | OK |
|---|---|---|---|---|
| `config/default.cfg:657` | yes | — | `cfg$gms$k_import21 <- "wood, woodfuel"` | ✅ |
| `config/default.cfg:655-656` | yes | — | 655 `# * options for \`selfsuff_reduced\` and \`selfsuff_reduced_bilateral22\` realizations:` / 656 `# * Commodities that can have additional imports to maintain feasibility` | ✅ |
| `scripts/start_functions.R:346` | yes | 674 | `          lucode2::manipulateConfig(file.path(ll, "input.gms"), cfg$gms)` | ✅ |
| `scripts/start_functions.R:340-349` | yes | 674 | the `for(l in l1) { for(ll in l2) { … } }` loop over every module dir | ✅ |
| `modules/21_trade/selfsuff_reduced/input.gms:12-13` | yes | 52 | 12 `  k_import21(k_trade) Commodities that can have additional imports to maintain feasibility` / 13 `                    / wood, woodfuel /` | ✅ |
| `modules/21_trade/selfsuff_reduced/preloop.gms:36-38` | yes | 38 | 36 `v21_import_for_feasibility.fx(h,k_trade) = 0;` / 37 `.lo(h,k_import21) = 0;` / 38 `.up(h,k_import21) = Inf;` | ✅ |
| `CHANGELOG.md:434` | yes | 1341 | `- **21_trade** Revision of trade module. Replaced \`cfg$gms$s21_trade_bal_damper\` in favour of \`cfg$gms$k_import21\`, which allows for additional imports to maintain feasibility` | ✅ |
| doc `modules/module_21.md:753-756`, `:377-380`, `:516-531` | yes | 801 | 753 `### 6. Limited Feasibility Imports`; 756 `**Impact**: Other commodities cannot use feasibility valve…`; 379 `k_import21(k_trade) = / wood, woodfuel /`; 516 `## Configuration Options` | ✅ |

`citation_ok = true`.

### STEP B — class: `formula_or_value` (a documented default misread as a structural boundary)

### STEP C — re-derivation, and the **decisive empirical test**

The auditor's premise chain rests on `lucode2::manipulateConfig` actually rewriting a **set**
declaration that carries a domain and a multi-line `/ … /` block. Per the "find the producer before
calling something fixed" rule I did not settle this by reading the regex — I **ran it**:

```
cp <develop>/modules/21_trade/selfsuff_reduced/input.gms $SCRATCH/input.gms
Rscript -e 'lucode2::manipulateConfig("$SCRATCH/input.gms",
             list(k_import21="wood, woodfuel, tece", s21_cost_import=999))'
```

Result (lines 11–19 of the rewritten file):

```gams
sets
  k_import21(k_trade) Commodities that can have additional imports to maintain feasibility
                    / wood, woodfuel, tece /
;

scalars
  s21_trade_tariff Trade tariff switch (1=on 0=off)  (1)                   / 1 /
  s21_cost_import Cost for additional imports to maintain feasibility (USD17MER per tDM) / 999 /
```

The set literal **was rewritten**. `k_import21` is a live, user-facing config switch whose default
value happens to be `wood, woodfuel`. Mechanism confirmed independently in
`lucode2/R/manipulateFile.R:25-28` (whole file joined by `\n`, `gsub(..., perl = TRUE)`, so the
`[^"/;]*` in `_pattern2` spans the newline between the description and the `/`).

Supporting: `rg -n "k_import21" config/ scripts/` → exactly one hit, `config/default.cfg:657`
(*positive control* `s21_cost_import` → `config/default.cfg:659`, proving the search works).
`grep -n "k_import21" modules/module_21.md` → lines 373, 374, 377, 379, 499, 755 — **absent from the
Configuration Options tables**, even though the table's own provenance note at `:520` claims
"Defaults below verified against `config/default.cfg:644-708`", a range that **contains** line 657.

**Verdict: UPHELD.** Proposed fix is accurate and adoptable as written.

---

## `module_21:23` — "square system … unique solution" — **UPHELD**

### STEP A — mechanical citation check

| Citation | test -f | wc -l | Line content | OK |
|---|---|---|---|---|
| `modules/80_optimization/nlp_apr17/solve.gms:34` | yes | 109 | `solve magpie USING nlp MINIMIZING vm_cost_glo;` | ✅ |
| `modules/21_trade/selfsuff_reduced/equations.gms:12,18,31,39,47,56,62,69,76` | yes | 78 | all 9 are `q21_*(…)..` **definition** lines (see table above) | ✅ |
| `config/default.cfg:2303` | yes | — | `cfg$gms$optimization <- "nlp_apr17"              # def = nlp_apr17` | ✅ |
| doc `modules/module_21.md:657` | yes | 801 | `- The coupled system of equations forms a square system (# variables = # equations) with unique solution` | ✅ |

`citation_ok = true`. Note the cited equation lines are the **name** lines, not the relation-operator
lines — they correctly anchor the 9-equation enumeration, so the citation stands; bug `:44` cites the
operator lines and is the more precise of the pair.

### STEP B — class: `mechanism`

### STEP C — re-derivation

Direct from the table: 8/9 inequalities. A square system in the linear-algebra sense the doc invokes
requires equalities; with 8 inequality constraints the count identity is meaningless — the solution
is pinned by the objective `MINIMIZING vm_cost_glo`, not by a determinacy argument. Uniqueness is
also unsupported: `modules/80_optimization/nlp_apr17/solve.gms:52-70` is a `modelstat > 2` retry
ladder (CONOPT4 default → CONOPT4 optfile → CONOPT4 with larger allowable value → **CONOPT3**),
which is local-solver behaviour, and `s80_secondsolve` re-solves from the previous point
(`solve.gms:36`). Nothing in the code establishes a unique optimum.

The adjacent doc line `:656` ("optimized **simultaneously** in the same GAMS SOLVE statement") is
**correct** — only the square-system justification at `:657` is false.

**Verdict: UPHELD.**

---

## `module_21:43` — `q21_trade_glo` mis-described — **UPHELD (three independent errors)**

### STEP A — mechanical citation check

`modules/21_trade/selfsuff_reduced/equations.gms:12-14` (file 78 lines) reads verbatim:

```gams
 q21_trade_glo(k_trade)..
  sum(i2 ,vm_prod_reg(i2,k_trade)) =g=
  sum(i2, vm_supply(i2,k_trade)) + sum(ct,f21_trade_balanceflow(ct,k_trade));
```

Doc `modules/module_21.md:601`: "**Global Production Constraint** (`q21_trade_glo`): Enforces that
regional production plus net imports equals supply requirements". `citation_ok = true`.

### STEP B — class: `formula_or_value`

### STEP C — re-derivation, error by error

1. **Scope.** Indexed on `(k_trade)` only; both sides `sum(i2, …)` over all regions → **global**,
   not regional. (The doc's own bold label on the same line says "Global", contradicting its own
   sentence four words later.)
2. **Relation.** `=g=`, not "equals". Production surplus is admissible.
3. **Invented term.** There is **no import variable anywhere in this equation**. The RHS addend is
   `f21_trade_balanceflow`, an input table — `modules/21_trade/selfsuff_reduced/input.gms:37`:
   `table f21_trade_balanceflow(t_all,kall) Domestic balance flows (mio. tDM per yr)`, loaded from
   `./modules/21_trade/input/f21_trade_balanceflow.cs3` (input.gms:39). Confirmed by the
   full-realization interface enumeration above: the only `vm_` reads are `vm_prod_reg` and
   `vm_supply`; the only import-like variable in the realization, `v21_import_for_feasibility`,
   appears in `q21_trade_reg`, `q21_excess_dem` and `q21_cost_trade_feasibility` — **not** in
   `q21_trade_glo`.

Doc self-contradiction confirmed at `modules/module_21.md:95-99` (formula quoted correctly),
`:102` ("Global production ≥ global supply + balance flows") and `:111` ("**Constraint Type**:
Greater-than-or-equal (≥), allows production surplus").

**Verdict: UPHELD.**

**Two wording refinements to the proposed fix** (neither affects the verdict):
- The fix writes `+ f21_trade_balanceflow`; the code has `+ sum(ct, f21_trade_balanceflow(ct,k_trade))`.
  Keep the `sum(ct, …)`.
- The fix's rationale text calls `f21_trade_balanceflow` a "domestic **FAO** mass-balance
  correction". `rg -ni "FAO" modules/21_trade/` (exit 0, 14 hits) shows the FAO mass-balance framing
  belongs to **`selfsuff_reduced_bilateral22`** (`equations.gms:18-28`, `input.gms:39`); in the
  default realization the only FAO reference is `equations.gms:54` (export **shares**). Describe it
  as the module's "domestic balance flow" input table and cite `input.gms:37`, without the FAO
  attribution.

---

## `module_21:44` — same defect as `:23`, more precise citations — **UPHELD**

### STEP A — mechanical citation check

| Citation | Line content | OK |
|---|---|---|
| `modules/80_optimization/nlp_apr17/solve.gms:34` | `solve magpie USING nlp MINIMIZING vm_cost_glo;` | ✅ |
| `equations.gms:13,19,32,48,63,70,77` claimed `=g=` | all 7 lines contain `=g=` (table above) | ✅ |
| `equations.gms:40` claimed `=l=` | ` sum(supreg(h2,i2),vm_prod_reg(i2,k_trade)) =l=` | ✅ |
| `solve.gms:53-70` claimed retry/fallback | 52 `if(s80_resolve_option = 1,` … 64 `elseif s80_resolve_option = 4,` 65 `display "… Retry solve with CONOPT3"` 66 `option nlp = conopt3;` 68 `);` 70 `solve magpie USING nlp MINIMIZING vm_cost_glo;` | ✅ |
| doc `:656-658` | 656 simultaneity (correct) / 657 square system / 658 `GAMS solver (CONOPT/IPOPT) solves all equations together in one optimization` | ✅ |

`citation_ok = true`. Every claimed relation operator is on the claimed line — this is the
better-evidenced member of the `:23`/`:44` pair.

### STEP B — class: `mechanism`

### STEP C

Same re-derivation as `:23`; UPHELD on identical evidence. The proposed rewrite is accurate.

**Bonus observation the audit did not flag** (offered, not asserted as a finding): doc `:658` names
"CONOPT/IPOPT" as if interchangeable. The **default** `nlp_apr17` uses CONOPT4 with a CONOPT3
fallback (`solve.gms:14,54,58,62,66`); IPOPT exists only in the **non-default** `nlp_ipopt`
realization (`modules/80_optimization/nlp_ipopt/solve.gms:13`, wired at
`modules/80_optimization/module.gms:26`). Worth a parenthetical when rewriting the block.

**Verdict: UPHELD.** Merge with `:23` — one edit at doc line 657 fixes both.

---

## `module_21:45` — same defect as `:22` — **UPHELD**

### STEP A — mechanical citation check

| Citation | Line content | OK |
|---|---|---|
| `config/default.cfg:655-657` | 655/656 the two comment lines, 657 `cfg$gms$k_import21 <- "wood, woodfuel"` | ✅ |
| `scripts/start_functions.R:346` | `lucode2::manipulateConfig(file.path(ll, "input.gms"), cfg$gms)` | ✅ |
| `modules/21_trade/selfsuff_reduced/input.gms:11-14` | 11 `sets` / 12 `k_import21(k_trade) …` / 13 `/ wood, woodfuel /` / 14 `;` | ✅ |
| `s21_cost_import = 1500` (in the fix text) | `input.gms:18` `/ 1500 /`; `config/default.cfg:659` `cfg$gms$s21_cost_import <- 1500` | ✅ |
| doc `:522-531` (Configuration Options table) | 522 `**Applies to all / default realization (\`selfsuff_reduced\`)**:`, rows 526–529, no `k_import21` row | ✅ |

`citation_ok = true`. The `_pattern2` regex quoted in the finding matches
`lucode2/R/manipulateConfig.R:46-49` verbatim.

### STEP B — class: `formula_or_value`

### STEP C

Identical to `:22`, and confirmed by the same executed R test (the set literal changed to
`/ wood, woodfuel, tece /`). **Verdict: UPHELD.** Merge with `:22`; apply one combined fix covering
doc `:377-380`, `:522-531` (add the row) and `:753-756` (reword).

---

## `module_21:46` — "Tariffs and margins can fade out" — **UPHELD**

### STEP A — mechanical citation check

| Citation | Line content | OK |
|---|---|---|
| `modules/21_trade/selfsuff_reduced/preloop.gms:25` | `i21_trade_margin(h,k_trade) = f21_trade_margin(h,k_trade);` | ✅ |
| `…/preloop.gms:27-31` | `if ((s21_trade_tariff=1),` / `i21_trade_tariff(h,k_trade) = f21_trade_tariff(h,k_trade);` / `elseif (s21_trade_tariff=0),` / `i21_trade_tariff(h,k_trade) = 0;` / `);` | ✅ |
| `…/preloop.gms:33-34` | the `wood` / `woodfuel` `s21_min_trade_margin_forestry` floors | ✅ |
| `…/input.gms:16-20` | 16 `scalars`, 17 `s21_trade_tariff … / 1 /`, 18 `s21_cost_import … / 1500 /`, 19 `s21_min_trade_margin_forestry … / 62 /`, 20 `;` | ✅ |
| `…_bilateral22/preloop.gms:60-72` (128 lines) | 60 `loop(t_all,` … 64-69 the linear interpolation `* (1 + (s21_trade_tariff_factor - 1) * (m_year - startyear) / (targetyear - startyear))`, 70-71 the post-target clamp, 72 `);` | ✅ |
| `…_bilateral22/preloop.gms:12-14` | 12 `i21_trade_margin(i_ex,i_im,k_trade) = f21_trade_margin(i_ex,i_im,k_trade);` / 14 the `< 1e-6` floor | ✅ |
| `…_bilateral22/preloop.gms:123-124` | the `wood` / `woodfuel` forestry margin floors | ✅ |
| doc `:775` | `**Where**: Tariffs and margins can fade out but not change structurally` | ✅ |

`citation_ok = true`. Every one of the seven code anchors landed on the claimed content.

### STEP B — class: `realization_structure`

### STEP C — re-derivation from the declarations (the decisive test)

The cleanest discriminator is the **index signature**, checked directly in the two
`declarations.gms`:

```
modules/21_trade/selfsuff_reduced/declarations.gms:11: i21_trade_margin(h,k_trade)
modules/21_trade/selfsuff_reduced/declarations.gms:12: i21_trade_tariff(h,k_trade)
modules/21_trade/selfsuff_reduced_bilateral22/declarations.gms:9:  i21_trade_margin(i_ex,i_im,k_trade)
modules/21_trade/selfsuff_reduced_bilateral22/declarations.gms:10: i21_trade_tariff(t_all,i_ex,i_im,k_trade)
```

A parameter with **no time index cannot fade** — the claim is closed structurally, not just by
absence of assignment code:

- **Default `selfsuff_reduced`**: both `i21_trade_margin(h,k_trade)` and `i21_trade_tariff(h,k_trade)`
  are time-invariant. Tariffs are only switched on/off (`preloop.gms:27-31`, `s21_trade_tariff` default
  `1`). No `startyear`/`targetyear`/`factor` scalars exist — the scalar block is exhaustively
  `input.gms:17-19` (three scalars, none of them a fade parameter).
- **`bilateral22`**: `i21_trade_tariff` gains `t_all` and **does** fade (`preloop.gms:60-72`);
  `i21_trade_margin` still has no time index, and its only assignments are the one-shot copy
  (`preloop.gms:12`), the `1e-6` floor (`:14`) and the forestry floors (`:123-124`).
- **Margins therefore never fade in any realization.**

Doc self-contradiction confirmed: `modules/module_21.md:341` states this correctly and in detail
("**The bilateral dimensions and the `startyear`/`targetyear`/`factor` tariff-fade scalars do not
exist in the default `selfsuff_reduced` realization**"), while `:775` asserts the opposite.

**Verdict: UPHELD.** Proposed fix is accurate as written.

---

## Verification hygiene notes

- Every absence claim was run as its **own** command with a **positive control**: `sm_fix_SSP2` in
  `core/` (exit 1) against `rg -c "sm_" core/*.gms` (exit 0, 2 files); `k_import21` in `config/` and
  `scripts/` (1 hit) against `s21_cost_import` (1 hit).
- One live instance of the documented grep trap occurred and was caught: an `rg … --include="*.gms"`
  probe (invalid rg flag) with an `||` fallback produced **no output at all**, which would have read
  as "FAO absent from module 21". Re-run isolated as `rg -ni "FAO" modules/21_trade/ ; echo EXIT=$?`
  → **14 hits, exit 0**. That result changed a fix-wording recommendation under `:43`.
- The `k_import21` mechanism was settled by **executing** `lucode2::manipulateConfig`, not by reading
  its regex — the auditor's regex reading was correct, but a read would have inherited its blind spot.
- `depth_rolemap.json` was consulted and correctly does **not** cover `sm_` (0 of 139 keys), so the
  `:12` finding is outside the map's domain rather than in conflict with it.
