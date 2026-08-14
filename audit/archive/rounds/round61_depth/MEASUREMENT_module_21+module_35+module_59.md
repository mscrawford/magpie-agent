# R61 Depth Audit — Measurement Synthesis

**Docs measured (3):** `modules/module_21.md`, `modules/module_35.md`, `modules/module_59.md` — all class `module`.
**Artifacts read:** `audit/archive/rounds/round61_depth/_checkpoint_audits.json` (ledgers, lens coverage, 136 finding rows), `audit/archive/rounds/round61_depth/verify__module_{21,35,59}.md` (adjudications), `audit/audit_history_measurement.json` (prior exposure).
**Verdict: TARGETED_ONLY.**

---

## 0. Headline, and what it is not

| Quantity | Value (95% Wilson) | Verify-gated? | Usable? |
|---|---|---|---|
| Critical+Major **defects** per claim, pooled | **21/882 = 2.38% [1.56, 3.61]** | yes, 100% | **yes** |
| Critical **defects** per claim, pooled | 1/882 = 0.11% [0.02, 0.64] | yes, 100% | **UNDECIDED — n=1 event** |
| All-severity **rows** per claim, pooled | 136/882 = 15.42% [13.19, 17.95] | **no — 22%** | **refused** |
| All-severity **defects** per claim, pooled | 69/882 = 7.82% [6.23, 9.78] | **no — 22%** | **refused** |
| Any **per-class** rate | — | — | **refused, see §3** |

Two headline numbers that a casual reader would take from the residual-density matrix are not
supported by the artifacts behind it. The matrix's all-severity numerator (136) is **not**
verify-gated, and it counts the same defect up to seven times. Both corrections are quantified
below and both are large.

Pooling across the three docs is legitimate **here** and only here: lens coverage was identical
and complete — all five lenses (`declare_populate`, `consumer_read`, `config_realization`,
`citation_formula`, `mechanism_direction`) ran on all three docs, `dropped_lenses = 0` throughout.
Rows marked `POOLED*` below carry that condition. No pooling with earlier rounds is offered,
for the reasons in §6.

---

## 1. Verify coverage is severity-stratified, not uniform

The brief states the matrix was computed "from findings where only UPHELD/CORRECTED survive."
That is true of one stratum and false of the other. Counting the adjudicated bug sections in the
three `verify__*.md` files against the finding rows in the checkpoint:

| Doc | Finding rows | Rows adjudicated | Coverage | Crit+Major rows | Crit+Major coverage |
|---|---:|---:|---:|---:|---:|
| `module_21` | 51 | 7 | 13.7% | 7 | **100%** |
| `module_35` | 28 | 7 | 25.0% | 7 | **100%** |
| `module_59` | 57 | 16 | 28.1% | 16 | **100%** |
| **POOLED\*** | **136** | **30** | **22.1%** | **30** | **100%** |

The adjudicated set is *exactly* the Critical+Major set, doc by doc, with no residue. So:

- **Stratum A — Critical+Major (30 rows).** Fully refuter-tested. 0 REFUTED, 0 CITATION_FAILED,
  every cited `file:line` reproduced. This stratum meets the project's bar.
- **Stratum B — Minor+Informational (106 rows, 78% of the numerator).** **Zero** refuter coverage.
  These rows are auditor-confirmed only. The checkpoint's own `NOTE` says of that state:
  *"Auditor-confirmed, NOT adversarially refuted — Critical/Major are below this project's bar
  until a refuter verdict exists."*

**Therefore any all-severity rate is refused.** Its numerator mixes a fully-adjudicated stratum
with an unadjudicated one against a full ledger denominator. The bias runs **upward** (the mirror
of the partial-lens-coverage case the brief warns about): unrefuted findings inflate the numerator
while the denominator stays complete. The magnitude is unknown and cannot be borrowed from
Stratum A — Stratum A's 0/30 refutation rate is measured on the findings the auditors graded most
severe and therefore defended best, and `audit/audit_history_measurement.json` records that
across the corpus *"measured [refutation] coverage ranges 11%–100%"*, i.e. this project has no
stable knock-down prior to transfer.

**Defect-level completeness of Stratum A.** Every defect graded Critical or Major by *any* lens
contains at least one Critical/Major row and so entered verification. Stratum A is complete at
the defect level, not merely the row level. That is the strongest coverage claim this round
supports.

---

## 2. Duplicate inflation: the numerator counts defects once per lens

Five lenses ran independently over the same doc, and each filed its own row for a defect that
several of them found. The verify agents said so themselves — `module_59:17` is recorded as
*"duplicate of :2"*, `:51` as *"duplicate of :2/:17"*, `:52` as *"duplicate of :1/:16"*, and
`:28`/`:38`/`:50` as *"same four sites"* as `:19`.

Exact-string keys miss most of this, because each lens writes the line range differently
(`:575-596`, `:575`, `:575-595` for one defect). Clustering on the **primary** line range
(the range before any "(also …)" tail; transitive chains through scattered citation tails
excluded):

| Doc | Rows | Distinct defects | Excess | Inflation |
|---|---:|---:|---:|---:|
| `module_21` | 51 | 17 | 34 | 3.0x |
| `module_35` | 28 | 24 | 4 | 1.2x |
| `module_59` | 57 | 28 | 29 | 2.0x |
| **POOLED\*** | **136** | **69** | **67** | **2.0x** |

**Validation of the clustering method.** On Stratum A the verify agents named the duplicates
independently, giving ground truth: `module_21` 7 rows → 5 defects, `module_35` 7 → 7,
`module_59` 16 → 9; total 30 → **21**. The primary-range clustering returns **21** for the same
stratum. The method reproduces the human adjudication where the adjudication exists. That is the
only calibration available; on Stratum B the dedup is unvalidated and the `module_21` 3.0x figure
in particular should be read as a bound, not a point estimate.

> **⚠️ 2026-08-14 review amendment: the calibration above is an AGGREGATE-ONLY match, and the
> sentence "the method reproduces the human adjudication" is wrong at doc level.** Clustering
> gives 5/6/10 per doc; the verify agents give 5/7/9. The method disagrees with the human calls
> in BOTH docs where they differ — it merges `module_35` `:2`/`:22` (same line 991, but the
> verifier adjudicated them as two distinct defects: the M35→M52→M56 chain vs the
> `vm_emissions_reg` channel) and splits `module_59` `:38` out of the four-site cluster the
> verifier explicitly labels "duplicate of :28" (its primary line 189 differs from the cluster's
> 182). The +1/−1 cancel in the total. In both cases the documented human call withstands
> inspection, so the verify-call convention (5/7/9) is the ground truth and the clustering split
> is a mechanical proxy validated only by a cancelling coincidence. Consequence: §5's p = 0.022
> holds only under the proxy; under ground truth it is p = 0.0725 on these denominators
> (0.0784 on the re-scored ones) — see `RESCORE_common_unit_2026-08-14.md`, review block.

The largest single cluster is `module_59` `:1073–1080`, seven rows for one defect region, filed
under three different classes (`attribution_declare`, `attribution_read`, `set_membership`) and
two severities.

---

## 3. Per-class rates are refused — the classifier is lens-dependent

Two cells of the supplied matrix are arithmetically impossible:

| Doc | Class | Numerator | Denominator | Rate |
|---|---|---:|---:|---|
| `module_21` | `realization` | 2 | 1 | **200%** |
| `module_59` | `attribution_read` | 10 | 9 | **111%** |

A third, `module_59` `citation` at 14/18 = 78%, is not impossible but is driven almost entirely by
duplicates (doc `:71` filed 3x, `:63` 2x, `:544` 2x — 4 of the 14 rows are excess).

These are not arithmetic slips. They are the signature of **two different classifiers**: the
denominator was produced by a single enumeration pass over the doc's claims, the numerator by five
lenses each labelling its own findings. The two taxonomies are not tied together, so a numerator
row can land in a class whose denominator never counted the corresponding claim.

Direct evidence: **14 of 33 multi-row defect clusters (42%) carry inconsistent `bug_class` labels
across the lenses that found them.** The same defect at `module_59:570` is `attribution_read` to
two lenses and `data_flow_direction` to a third; at `:575` it is `attribution_read` to two and
`set_membership` to a third.

**Consequence:** every per-class rate in the matrix — not just the two impossible ones — is
computed on a numerator and denominator that do not share a class definition. All per-class
**rates** are refused. Per-class **counts** survive only as a coarse descriptor of the defect mix,
never as a rate, and never ranked against each other.

**Severity is unstable on the same evidence:** 15 of 33 multi-row clusters (45%) carry
inconsistent severity across lenses; one `module_21` cluster spans Informational, Minor **and**
Major. Stratum A's severities were re-assigned by an independent verifier and are sound. Stratum
B's are not, and one consequence bites Stratum A: a defect found by only one lens, which graded it
Minor, never entered verification even if a second lens would have called it Major. **21/882 is a
floor on the Critical+Major defect rate within this round**, not a point estimate.

---

## 4. Rates that survive

Denominators are the full claim ledgers; lens coverage is complete and identical on all three docs
(§0), so each cell's coverage denominator equals its ledger denominator.

### 4.1 Critical+Major — verify-gated, 0 refuted

| Doc | Rows/claims | Defects/claims (95% Wilson) | Ledger denominator |
|---|---|---|---:|
| `module_21` | 7/371 = 1.89% | **5/371 = 1.35% [0.58, 3.12]** | 371 |
| `module_35` | 7/290 = 2.41% | **6/290 = 2.07% [0.95, 4.44]** | 290 |
| `module_59` | 16/221 = 7.24% | **10/221 = 4.52% [2.48, 8.13]** | 221 |
| **POOLED\*** | 30/882 = 3.40% | **21/882 = 2.38% [1.56, 3.61]** | 882 |

(`module_59`'s defect count is 10 by clustering vs. 9 by the verify agent's own duplicate calls;
the one-cluster difference does not move the interval.)

### 4.2 Critical only

| Doc | Defects/claims (95% Wilson) |
|---|---|
| `module_21` | 0/371 = 0.00% [0.00, 1.02] |
| `module_35` | 0/290 = 0.00% [0.00, 1.31] |
| `module_59` | 1/221 = 0.45% [0.08, 2.52] |
| **POOLED\*** | 1/882 = 0.11% [0.02, 0.64] |

**The Critical rate is UNDECIDED.** It rests on one event. Its interval spans a factor of 30
pooled and a factor of 31 on the single doc that produced it. See §6 for the *n* that would
decide it.

The one Critical (`module_59:1`, UPHELD): doc §9.2 (`modules/module_59.md:575-596`) omits M45 and
M52 from the inbound dependency set of the default realization `cellpool_jan23` — `pm_climate_class`
is read at `modules/59_som/cellpool_jan23/preloop.gms:16,61,74,89` and `fm_carbon_density` at
`:12,34`. The verifier re-derived the full interface inventory mechanically, confirmed both
endpoints and the direction for each omission, and cross-checked against
`audit/integrated/depth_rolemap.json`.

### 4.3 Attribution classes — reported separately, and not as a quality score

Per the brief, the three attribution classes are broken out on their own. **These counts must
never be relayed as, or alongside, an answer-quality score**: they measure whether a doc names the
right module for the DECLARED / POPULATED / READ role of an interface variable, which is a
provenance property of the documentation, not a measure of whether an answer built on it would be
right.

| Doc | `attribution_declare` | `attribution_populate` | `attribution_read` | Total rows |
|---|---:|---:|---:|---:|
| `module_21` | 1 | 0 | 2 | 3 |
| `module_35` | 0 | 1 | 6 | 7 |
| `module_59` | 1 | 0 | 10 | 11 |
| **POOLED\*** | **2** | **1** | **18** | **21** |

**No rate is given for these cells.** `module_59`'s `attribution_read` is one of the two
impossible cells (10 rows against a 9-claim denominator, §3), and the `module_59:570` and `:575`
clusters show `attribution_read` and `set_membership`/`data_flow_direction` used interchangeably
by different lenses for identical evidence. The counts are a defect-mix descriptor: attribution
defects concentrate overwhelmingly in the READ role (18 of 21 rows), consistent with the standing
observation that consumer-set claims are the hardest role to get right. That directional statement
is all the data supports.

---

## 5. The audit-exposure gradient replicates inside this round

The brief supplies the R55/R58/R60 gradient as context and flags that R55-vs-R58 is confounded by
imposed-vs-open-ended taxonomy. R61 replicates the gradient **within a single round with the
taxonomy, the lens set and the verifier protocol all held constant**, which removes that confound.

Prior exposure from `audit/audit_history_measurement.json`:

| Doc | Prior rounds | Refutation rounds | Rigour | Days since | Crit+Major defect rate |
|---|---|---|---:|---:|---|
| `module_35` | 34, 35, 54 | 35, 54 | 2 (swept+verified) | 19 | 2.07% [0.95, 4.44] |
| `module_21` | 34, 38 | 38 | 2 (swept+verified) | 65 | 1.35% [0.58, 3.12] |
| `module_59` | 34 | **none** | **1 (swept only)** | 65 | **4.52% [2.48, 8.13]** |

- `module_59` — the only one of the three **never adversarially refuted** — carries 4.52%
  Crit+Major against 1.66% (11/661) for the two rigour-2 docs combined. Fisher exact two-sided
  **p = 0.022**. It also carries the round's only Critical, and its raw row density (25.8%) is
  2.7x `module_35`'s.
- The gradient predicts the **endpoint only**. Exposure ranks `module_35` most-audited, so it
  should show the *lowest* residual; measured, it is `module_21` that is lowest. Fisher exact on
  that pair gives **p = 0.55** — the two rigour-2 docs are not distinguishable, and the fine
  ordering within the audited tier is noise at this n.

The operative variable is **"has this doc ever faced a refuter,"** not round count and not recency
(`module_21` and `module_59` are both 65 days old and differ by 3.3x).

**Corpus-level relevance:** `audit/audit_history_measurement.json` records 88 docs in scope of
which **34 have ever been adversarially refuted** — leaving **54 docs (61%) at or below
`module_59`'s exposure level**, including 23 never audited at all. `module_59`, not the pooled
three, is the corpus-typical analogue.

---

## 6. Extrapolation to the corpus — every inherited numerator named

Two independent routes to corpus scale, from the module-doc tier only (46 docs,
`modules/module_*.md` excluding `*_notes.md`, 48,259 lines):

- **Route A** — 46 docs x mean 294 claims/doc (mean of 371, 290, 221) = **~13,500 claims**.
- **Route B** — 48,259 lines x 0.281 pooled claims/line (882/3,136) = **~13,600 claims**.

The routes agree, and the three audited docs average 1,045 lines against a corpus mean of 1,049,
so they are of typical length. **But claims-per-line varies 2.3x across the three (0.463, 0.236,
0.199)**, so the scale figure carries an unquantified error of its own that is *not* in the
intervals below. Treat ~13,500 as an order-of-magnitude anchor.

### Expected corpus Criticals

| Base | Inherited numerator | Rate (95% Wilson) | Corpus Criticals |
|---|---|---|---|
| Pooled R61 | **1 Critical** | 0.11% [0.02, 0.64] | **15 [3, 86]** |
| `module_59` alone (corpus-typical exposure, §5) | **1 Critical** | 0.45% [0.08, 2.52] | **61 [11, 340]** |

Both figures rest on **the same single Critical event** — `module_59:1`, the §9.2 dependency
omission. The two bases differ four-fold in point estimate and their intervals span an order of
magnitude, so the choice of base does as much work as the data. **This is UNDECIDED and I decline
to name a preferred point estimate.**

*n* **that would decide it:** resolving a ~1% Critical rate to ±0.75pp at 95% requires
**~680 claims** (±0.5pp → ~1,520; ±1.0pp → ~380). Drawn from the never-refuted stratum, ~680
claims is roughly **three more `module_59`-class docs**. Until then the corpus Critical count is
known only to lie between single digits and a few hundred.

### Expected corpus Critical+Major — better determined

| Base | Inherited numerator | Rate (95% Wilson) | Corpus Crit+Major |
|---|---|---|---|
| Pooled R61 | 21 defects | 2.38% [1.56, 3.61] | 321 [211, 488] |
| `module_59` alone (corpus-typical) | 10 defects | 4.52% [2.48, 8.13] | **611 [334, 1,097]** |

The `module_59` base is the defensible one for a corpus where 61% of docs have never been refuted.
Both are **floors**, for three stacked reasons: (i) §3's severity instability means Stratum B
plausibly contains true Majors that never reached a verifier; (ii) the exposure gradient runs
opposite to centrality, so the *less*-audited remainder should score worse than any doc measured
here; (iii) the 23 never-audited docs sit below even `module_59`'s exposure and are unrepresented
in this sample.

Cross-round pooling (R55 + R58 + R60 + R61 = 15 Criticals / 2,089 claims = 0.72%) is **not
offered as a result**. R55-vs-R58 is taxonomy-confounded per the brief; R60's numerator is itself
an unresolved range (22–37 findings, 6 Criticals); and refutation coverage differs per round
(11%–100% per `audit/audit_history_measurement.json`). Four incommensurable numerators do not make
one measurement.

---

## 7. Bookkeeping defects in the round's own records

Small, immaterial to the rates above, but they show the tallies were not machine-derived from the
artifacts:

1. `verify__module_59.md:8` states *"15 bugs adjudicated — 11 UPHELD, 4 CORRECTED."* The body
   carries **16** bug sections: 12 UPHELD + 4 CORRECTED.
2. The per-doc detail records `corrected: 1` for `module_21`, but `verify__module_21.md` returns
   **7 UPHELD and no CORRECTED verdict**. The closest candidate is a scope narrowing inside an
   UPHELD (`verify__module_21.md:90`).
3. `verify__module_35.md`'s summary table names its classes `consumer_set` and
   `producer_declaration`, which are not members of the checkpoint's `bug_class` vocabulary —
   a second instance of the §3 taxonomy split.

**A finding worth carrying forward separately:** `verify__module_35.md` records that *"4 of the 7
proposed fixes need the amendment recorded above before they are applied — three of them … would
introduce a new verifiable error into the doc if pasted verbatim."* A CORRECTED verdict certifies
that the **defect** is real; it does not certify the **fix**. 9 of 30 Stratum A rows are CORRECTED.
Any downstream process that treats this round's output as ready-to-apply patches must gate on the
verify amendments, not on the finding count.

---

## 8. Answers to the brief's criteria

| Criterion | Result |
|---|---|
| Defect rate per claim, per doc, with 95% interval | §4.1 (Crit+Major), §4.2 (Critical). Delivered. |
| Defect rate per claim, **per class**, with 95% interval | **REFUSED** — §3. Numerator and denominator classifiers differ; 2 cells exceed 100%; 42% of multi-row clusters carry inconsistent class labels. |
| Coverage denominator stated for every cell | §4 — full claim ledgers; lens coverage complete and identical on all three docs (`dropped_lenses = 0`). |
| Rate biased downward by partial lens coverage | **Not present.** Lens coverage was complete. The bias here is the mirror image and runs **upward**: 78% of the all-severity numerator was never refuted (§1). |
| Attribution classes reported separately | §4.3, counts only, with the explicit prohibition on relaying them as or beside an answer-quality score. |
| Share-of-findings reported as a rate | Avoided throughout. Class counts in §4.3 are labelled counts. |
| Corpus extrapolation with every inherited numerator named + interval | §6. Criticals rest on **one event**, stated in the same sentence as the figure. |
| UNDECIDED where the data cannot decide | Corpus Critical count — §6, with the deciding *n* (~680 claims from never-refuted docs). |

---

## 9. Recommendation

**TARGETED_ONLY — audit the never-adversarially-refuted stratum; do not sweep uniformly; fix two
pipeline defects first.**

**Why not GO (uniform corpus sweep).** The one thing this round measures with significance is
that exposure, not centrality, predicts residual (§5, p = 0.022). 34 of 88 docs have already faced
a refuter and measure at 1.66% Crit+Major. A uniform sweep spends 39% of its budget re-confirming
that tier. And a uniform sweep cannot fix the Critical question either — that needs ~680 claims
concentrated in the *low*-exposure stratum, not spread thin.

**Why not NO_GO.** The Critical+Major signal is real, verify-gated, and 0/30 refuted:
21 defects across 3 docs, extrapolating to **334–1,097 corpus-wide** on the corpus-typical base,
as a floor. The one Critical is a dependency-set omission in a default realization — exactly the
class the project treats as highest-propagation.

**Targeting, in priority order:**

1. **The 54 never-refuted docs (61% of scope)**, `module_59`'s tier. Start with the 23
   never-audited docs listed in `audit/audit_history_measurement.json` — they sit below even
   `module_59`'s exposure and are unrepresented in every measurement to date.
2. **Size the first tranche at ≥680 claims (~3 docs)** so it resolves the corpus Critical rate to
   ±0.75pp. That is the smallest run that converts §6 from UNDECIDED to decided.
3. **Deprioritise rigour-2 docs.** Re-auditing `module_35`'s tier yields ~1.7% Crit+Major.

**Two pipeline fixes are prerequisites, not follow-ups:**

- **Deduplicate before the numerator.** Findings currently enter rate numerators once per lens,
  inflating the all-severity count 2.0x pooled and 3.0x on `module_21` (§2). Cluster on primary
  doc line range at emit time; the method reproduces human adjudication on the stratum where
  adjudication exists.
- **Tie the finding classifier to the ledger taxonomy, or stop publishing class rates.** Until
  numerator and denominator share a class definition, per-class rates are uninterpretable and
  two of them exceed 100% (§3).

**One protocol note.** Verification coverage was 100% of Critical+Major and 0% of
Minor+Informational. That stratification is defensible under budget — but it must be **recorded on
the matrix itself**, because a matrix that presents all four severity columns side by side reads as
uniformly gated when only half of it is. This report's §1 exists solely because that fact was not
recoverable from the matrix.

---

*Rates recomputed this session from `_checkpoint_audits.json` and the three `verify__*.md` files;
Wilson score intervals at 95%, z = 1.959964; Fisher exact two-sided for the group comparisons.
Prior-exposure figures read from `audit/audit_history_measurement.json` (generated 2026-08-03).
All computation is re-runnable from those four artifacts.*
