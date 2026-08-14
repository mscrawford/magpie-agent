# R61 re-scored on a common counting unit

**Question:** R61's denominators were produced under three different, unspecified counting
policies. Does its headline finding — that having faced a refuter predicts residual defects —
survive when all three docs are counted in the same unit?

**Answer: the effect survives almost unchanged. The p-value does not, and never did.**

> **⚠️ Same-day adversarial review (2026-08-14; every figure re-derived from the raw
> artifacts and reproduced). Three amendments to how this document may be cited:**
> 1. **The honest headline is sharper than "p ≈ 0.02–0.08".** The clustering numerator
>    (5/6/10) fails its own calibration: per-doc it contradicts the verify agents' duplicate
>    calls in 2 of the 3 docs (it merges `module_35` `:2`/`:22`, which the verifier
>    adjudicated as distinct defects on one line, and splits `module_59` `:38` out of the
>    four-site cluster the verifier calls one defect), and the two disagreements cancel
>    (+1/−1) to a lucky matching total of 21. The defensible statement is therefore: **not
>    significant under R61's own ground-truth numerator — p = 0.0725–0.0784 on every
>    denominator set; the ~2.2x ratio survives.** Do not cite the range as if both ends were
>    equally credible.
> 2. **The invariance check below is not a check for the pooled row.** Count =
>    21 × L_corpus/L_sample = 323.16 identically — the re-measured denominator cancels
>    algebraically, so that cell could not have failed under ANY re-enumeration. Read it as
>    a transcription checksum. The `module_59`-based row (614→596) can move, but it measures
>    cross-doc multiplicity homogeneity, not scoring validity.
> 3. **The denominators now have a persisted artifact.** The original commit wrote only the
>    totals into this markdown (a NO-FIGURE-WITHOUT-ARTIFACT violation); the three agents'
>    full ledgers were salvaged same-day, verbatim and path-scrubbed, into
>    `RESCORE_enumerate_salvage.json` (per-class splits + top restated-fact clusters with
>    line numbers; by_class sums verified).

## Method

The expensive half was reused, not re-run: the **21 adjudicated Critical+Major defects** already
survived refutation and are unchanged. Only the denominator was re-measured — three Sonnet
agents (matching R61's enumerate tier, to avoid introducing a model confound), each given the
same explicit unit:

> **ONE ENTRY PER DISTINCT CODE FACT.** A restated fact is ONE fact with several SITES.
> Two assertions differ if they differ in any checkable particular. Scope decided by CONTENT
> TYPE, never by section number.

⚠️ **A denominator re-score cannot be done from the archived artifacts alone.** The
`LEDGER_SCHEMA` returns `total_checkable` and `by_class` — counts only, no per-claim list. An
earlier note in this repo claiming otherwise was wrong and is corrected here. The docs were
verified unchanged since 2026-08-03, so the numerator still aligns.

## Denominators

| doc | original | common unit | change | sites | multiplicity | arm |
|---|---:|---:|---:|---:|---:|---|
| `module_21` | 371 | **193** | **−48%** | 352 | 1.82x | refuted |
| `module_35` | 290 | **255** | −12% | 394 | 1.55x | refuted |
| `module_59` | 221 | **156** | −29% | 345 | 2.21x | never-refuted |
| **pooled** | 882 | **604** | −32% | | | |

`module_21` — whose own notes said it counted "each distinct assertion **occurrence** … repeat
3-5x, each counted" — took by far the largest correction, exactly as predicted. What was **not**
predicted is that every doc shrank, which is why the ratio holds.

## The result

Both numerator conventions are reported because R61's own report used them inconsistently
(§2 gives 5/7/9 from the verify agents' duplicate calls and calls that ground truth; §4.1 gives
5/6/10 from clustering; both sum to 21).

| numerator | unit | refuted | never-refuted | ratio | Fisher 2-sided |
|---|---|---|---|---:|---:|
| clustering (5/6/10) | original | 11/661 = 1.66% | 10/221 = 4.52% | 2.72x | **p = 0.022** |
| clustering (5/6/10) | **common** | 11/448 = 2.46% | 10/156 = 6.41% | **2.61x** | **p = 0.038** |
| verify calls (5/7/9) | original | 12/661 = 1.82% | 9/221 = 4.07% | 2.24x | **p = 0.073** |
| verify calls (5/7/9) | **common** | 12/448 = 2.68% | 9/156 = 5.77% | **2.15x** | **p = 0.078** |

**1. The exposure effect SURVIVES the common unit.** The ratio moves 2.72x → 2.61x, or
2.24x → 2.15x. Both arms' denominators shrank, so the gap is essentially untouched. Absolute
rates roughly double, because the same defects are now measured against fewer, larger units.

**2. My own prediction was WRONG, and the confound did not drive the result.** The stage-1 note
warned the confound "runs in the same direction as the finding" and offered an explicitly
illustrative reconstruction putting the gap at ~1.85x. Measured, it is 2.61x. The reconstruction
assumed `module_21`'s denominator would fall while the others held; in fact all three fell. The
hypothesis that denominator policy manufactured the exposure finding is **refuted**.

**3. But the significance claim was never robust — to the NUMERATOR, not the denominator.**
R61's headline `p = 0.022` holds only with the clustering numerator. With the verify agents' own
duplicate calls — which R61's report itself names as ground truth — it is **p = 0.073 on R61's
own original denominators**, before any re-scoring. The honest statement of R61's result is
**p ≈ 0.02–0.08, straddling 0.05, contingent on a one-defect adjudication in each of two docs.**
That should have been reported as a range and was not.

## Corpus consequence — and a sanity check that passes

| base | unit | rate | corpus module-tier Crit+Major |
|---|---|---:|---|
| `module_59` (corpus-typical) | original | 4.52% | 614 [336, 1,103] |
| `module_59` (corpus-typical) | **common** | 6.41% | **596 [327, 1,059]** |
| pooled | original | 2.38% | 323 [212, 490] |
| pooled | **common** | 3.48% | **323 [212, 489]** |

Claims-per-line falls 0.281 → 0.193, so the corpus scale falls ~13,600 → ~9,300. Rate and scale
move in opposite directions and **the absolute defect COUNT is invariant** — 614 vs 596, and
323 vs 323. That is the correct behaviour: changing the unit of measurement must not change how
many defects exist. It is a genuine check on both the original and this re-score, and both pass.

## What this means for round 62

**Strengthened, not weakened.** The effect is a consistent ~2.2–2.6x across every combination of
conventions, but at n=3 documents it is **not statistically established** — the p-value straddles
0.05 depending on an adjudication judgement. Replication with three more never-refuted docs is
exactly what would settle it, which is what round 62 was pre-registered to do.

The instrument fix still matters, but for a different reason than I argued in stage 1: not
because the unit corrupted the finding (it did not), but because uninterpretable denominators
make every future rate incomparable and forced this re-score in the first place.

## Status

`review_status: re-derived 2026-08-14` — a same-day adversarial review recomputed every figure
from `_checkpoint_audits.json` + the three `verify__*.md` and reproduced all of them (Fisher,
Wilson, both numerator conventions, the corpus tables). Caveat on independence: the reviewing
session inherited the producing session's compacted summary, so under the strictest reading of
arena invariant 15 this is not yet a clean `second_read`; Mike's ruling is on the decision
ledger. Numerator reused from R61's adjudicated set; denominators measured 2026-08-14 by three
Sonnet agents (full ledgers: `RESCORE_enumerate_salvage.json`), each self-reporting roughly
±15% precision — wider than the gap between the two numerator conventions, and under
differential worst cases (±15% opposite directions per arm) the Fisher p spans ~0.004–0.15 and
the ratio ~1.9–3.5x, so no significance statement survives the stated precision; the direction
and rough magnitude do.
