# Pre-registration — what is the defect rate of the "score-only" stratum?

**Written and committed BEFORE any audit agent is dispatched.** That is the point of the
file: a prediction recorded after the fact is not a prediction. Results go in a separate
document so this one can be diffed against them.

## The question

77 of 88 docs carry an audit record that is a **score**, not a **rate**. A sweep (rigour
level 1–2) samples a "high-value spine", finds some bugs, and emits `7/10, MOSTLY
ACCURATE`. A depth round (level 3) enumerates every code-checkable claim and emits `28 /
498 = 5.6%`. Only the second has a denominator.

So the defect density of the level-1/2 stratum is **unmeasured** — not stale, not clean.
This round estimates it.

**Why it is worth $60–90 rather than $2,300.** Auditing all 39 level-1/2 module docs at
depth would cost ~$1,200; the whole 77-doc stratum ~$2,300. We do not need every rate — we
need the population rate, which is a sampling problem.

## Frame and draw (performed before any audit; reproducible)

```
frame     : 39 module docs at rigour_level 1 or 2
            (audit/audit_history_measurement.json)
seed      : 20260803
procedure : random.Random(20260803).sample(sorted(frame), 3)
DRAW      : modules/module_21.md   level 2   rounds [34, 38]      refuted in 38
            modules/module_35.md   level 2   rounds [34, 35, 54]  refuted in 35, 54
            modules/module_59.md   level 1   rounds [34]          never refuted
```

Random within the stratum, **not** by centrality and not by intuition. Selection by
salience is the survivorship bias that R58 and R59 each recorded against themselves.

## Instrument

`audit/tools/doc_depth_audit.workflow.js`, **unchanged**, at the same configuration R60
used. A trend needs a fixed instrument; altering the lens set changes what is found and
silently redefines the quantity being measured.

**One-pass class assignment.** The claim-classifier and the defect-classifier must be the
same pass, or the per-class cells are unusable — the two-agent split is exactly what voided
R60's per-class rates and put R55's under suspicion. If one-pass is not achievable, report
the pooled rate only and say so.

## Built-in partial positive control

> ### ⛔ AMENDMENT 2026-08-13 — THIS CONTROL IS VOID. It was already stale when written.
>
> **Recorded while the resumed run was still in flight, before any lens, refuter or
> measurement result existed.** That timing is the point: an amendment written after
> results is not an amendment, it is a rationalisation.
>
> The claim below — that `modules/module_21.md:690` still carries the "8 downstream
> modules" defect — is **false, and was false on 2026-08-03 when this file was committed.**
> Commit `38e4735` ("Land the Provides-To doc pass: two columns, Owns and Reaches"),
> **2026-07-31**, three days *before* this pre-registration, rewrote those lines. `git blame
> -L 688,693 modules/module_21.md` attributes 690–692 to `38e4735`; 688 and 693 are still
> the 2025-10-27 originals, so the rewrite is exactly the control's target lines.
>
> The live text now reads: *"Changing trade balance equations → reaches 9 modules:
> `11_costs` reads M21's three declared cost variables, and 8 more (16, 17, 18, 20, 38, 50,
> 70, 71) read `vm_prod_reg`, which M21 writes into but `17_production` owns"* — i.e. it now
> makes explicitly the ownership distinction whose absence *was* the defect.
>
> **Consequences, stated before the numbers arrive:**
> 1. If the audit does **not** flag `module_21.md:690`, that is **not** a false-negative
>    observation. It is correct behaviour on already-corrected text. The pre-registered
>    inference "a miss ⇒ the headline rate is a floor" **does not apply** and must not be
>    invoked.
> 2. This round therefore has **no instrument-sensitivity check at all** — not a weak one,
>    none. Any statement about the instrument's false-negative rate is unsupported by this
>    round's design and must be recorded as UNDECIDED.
> 3. Nothing else changes. The frame, seed, draw, prediction, falsifier, power clause,
>    coverage requirement and decision rules are untouched and were committed before
>    dispatch (`ffd8673`). This amendment removes a control; it does not touch the test.
>
> **Whether the replacement text is itself correct is not asserted here** — that is the
> audit's job, and `module_21` is one of the three docs it is auditing. Only the narrow
> fact is asserted: the specific defect this control named is no longer present in the form
> it named.
>
> **How this got in.** The "known, confirmed, still-unfixed" status was carried forward
> from a 2026-07-16 backlog entry and written into a pre-registration without re-deriving
> it against the file. It is the same defect class this round exists to measure — a recorded
> verdict relayed as a fact — reproduced in the instrument that was supposed to detect it.
> A control must be re-verified against the artifact *at the moment it is pre-registered*,
> not inherited from a ledger.

`modules/module_21.md:690` carries a **known, confirmed, still-unfixed** defect (backlog,
2026-07-16): it claims `vm_prod` "affects 8 downstream modules" where the verified truth is
1. It was hand-verified as real and deliberately left unfixed.

If the audit **finds** it, that is weak evidence the instrument is working on this doc. If
the audit **misses** it, that is a direct false-negative observation and the round's
headline rate is a floor, not an estimate. Either outcome is recorded.

*Limit: one known defect is a weak control. It does not license "the instrument is sound",
only "it did/did not catch this one."*

## Coverage requirement — the third metric

A depth audit yields a rate over **the denominator its own enumerator chose**. If the
enumerator skips regions of a doc, the rate is conditional on that selection, and a clean
result is indistinguishable from a narrow look — which is structurally the same defect as
the score-vs-rate gap this round exists to measure. (Measured precedent in this repo: a
checker with 100% recall on 43.8% coverage.)

**Therefore this round must report, per doc:**

1. `total_checkable` — claims enumerated (the denominator).
2. An estimate of the doc's **total** code-checkable claim surface, or, failing that, an
   explicit statement that the enumerator's coverage fraction is unknown.
3. Any doc region, section or claim class the enumerator declined, and why.

**A rate reported without its coverage fraction is recorded as "n defects within the
enumerated set", never as the document's defect rate.** R60's own enumerator returned 157
claims for `module_56.md` in R55 and 594 in R60 — a 3.78x swing on a doc that changed by
±1% in length. Enumerator coverage is not stable across rounds and must not be assumed.

## Prediction, stated so it can be wrong

**Primary:** the pooled code-fact rate across the three docs lands **nearer R60's ~20% than
R55's 5.6%** — my point guess is 12–22%.

**Reasoning:** R60's two docs were themselves level-2 (module_34 via R37, carbon_balance
via R54, both with verify passes) and still came in at 19.3% and 20.5% code-fact. If that
generalises, sweeps do not establish accuracy.

**What would falsify my framing:** a pooled rate at or below ~8%. That would mean the
sweeps were adequate, R60's two docs were unrepresentative, and the "77 docs are
unmeasured" alarm is overstated.

**Alternative outcome I am NOT predicting but must not explain away:** a wide spread across
the three docs (e.g. 4%, 12%, 30%). That would mean doc-level variance dominates stratum
membership, and no stratum-level rate is meaningful at n=3.

## Power clause (invariant 13)

Expect ~100–200 code-checkable claims per doc, so ~300–500 pooled.

- At n≈400, the design **can** distinguish "near 5.6%" from "near 20%" comfortably.
- It **cannot** resolve differences of ~5 points (15% vs 20% is noise here).
- With n=3 documents, the between-document variance is essentially unestimated.

**Therefore:** any comparison finer than "near the hub floor" vs "near the R60 level" is
recorded as UNDECIDED at this n. A result in the 8–15% band is UNDECIDED, not a null, and
must not be reported as either vindication or refutation.

## Pre-registered decision rules

| pooled code-fact rate | recorded conclusion |
|---|---|
| **≥ 15%** | The score-only stratum is materially defective. The corpus's *measured-accurate* fraction is ~12 docs, not ~60. Measuring the rest costs ~$2,300, which strengthens generation-first for the mechanizable layer. |
| **≤ 8%** | Sweeps were adequate; R60's two docs were not representative of the stratum. My framing this session is wrong and the corpus is in better shape than the R60 result implied. |
| **8–15%** | UNDECIDED at this n. Record it as such; do not narrate it in either direction. |

## Scope limits, recorded up front

- Three documents, one stratum, one instrument, module docs only. Nothing here generalises
  to `cross_module/`, the instruction layer, or to any other corpus.
- The prose-key / code-fact bracket will be reported as a bracket, both bounds, as R60 did.
  A single point estimate from either bound alone is not the result.
- `module_59` is one of only six module directories whose GAMS code has commits since its
  audit date, so for that doc audit-staleness and code-churn are **confounded** and cannot
  be separated at n=1.
- This round measures the stratum, **not** the instrument. A low rate is equally consistent
  with "the docs are fine" and "the instrument under-finds on these docs" — which is what
  the module_21 control speaks to, weakly.

## Status

`review_status: unreviewed` on any number this round produces, per invariant 15, until an
independent session re-derives it from the raw artifacts.

---

## RUN STATUS — HALTED 2026-08-03 (compute budget)

Round 61 was launched (`wf_a06aeb86-3aa`) and **stopped during the Enumerate phase** at
Mike's instruction: compute unavailable until the following week. **No defect rate exists
for this round and none may be inferred from anything below.**

**Salvaged** (`audit/archive/rounds/round61_depth/PARTIAL_enumerate_salvage.json`): 2 of 3
claim ledgers — the denominators, which are the expensive part of Enumerate.

```
modules/module_21.md   total_checkable = 371 claims   (11 classes)
modules/module_59.md   total_checkable = 272 claims   (11 classes)
modules/module_35.md   agent started, killed before returning — NOT salvaged
```

**What this does and does not license.** It fixes two of the three denominators, so the
pooled n for a resumed round is already ~643 + module_35. That is *better* than the
pre-registration's estimate of 300–500 pooled claims, which strengthens the power clause:
at n≈900 the design separates "near 5.6%" from "near 20%" comfortably. It says **nothing**
about defect density — no lens ran, no refuter ran.

**The pre-registration above stands unmodified.** Prediction, decision rules, power clause
and coverage requirement were all committed before any agent was dispatched (`ffd8673`) and
are unchanged by this halt. Resuming does not re-open them.

**To resume** (next week, per Mike): re-invoke with `resumeFromRunId: 'wf_a06aeb86-3aa'`
**and the full args payload** — a resume replays cached agent results but does **not**
restore `args`, which is precisely the failure the workflow's vacuity guard was written
for after it produced an all-zero matrix that read as "the corpus is clean".
