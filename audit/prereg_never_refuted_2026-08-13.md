# Pre-registration — does the never-refuted stratum replicate at 4.5%?

**Written and committed BEFORE any audit agent is dispatched.** Round 62.
A prediction recorded after the fact is not a prediction.

## The question

R61's one statistically-supported finding is that **having faced a refuter** predicts residual
defects — not audit count, not recency. But that finding rests on **a single document** in the
never-refuted arm (`module_59`, 10/221 = 4.52% Critical+Major) against two refuted docs
(11/661 = 1.66%), Fisher exact two-sided p = 0.022.

An n=1 arm is the weakest possible basis for a corpus strategy that would redirect every future
audit. This round replicates it with three more never-refuted documents.

It also targets the corpus Critical rate, which R61 left explicitly **UNDECIDED** (15 [3,86] vs
61 [11,340] depending on base, both resting on the same single event).

## Frame and draw (performed before any audit; reproducible)

```
frame     : 16 module docs with ever_refuted == false, EXCLUDING module_59
            (already audited in R61). Source: audit/audit_history_measurement.json
            All 16 are rigour_level 1 and all are 65 days since last audit.
seed      : 20260813
procedure : random.Random(20260813).sample(sorted(frame), 3)
DRAW      : modules/module_17.md   1032 lines   (production)
            modules/module_16.md    758 lines   (demand)
            modules/module_38.md    666 lines   (factor costs)
```

Random within the stratum. Not by centrality, not by intuition — selection by salience is the
survivorship bias R58 and R59 each recorded against themselves.

**Why module docs and not the 23 never-audited instruction files.** The never-refuted stratum is
54 docs (re-derived, matches R61's report): modules 17, agent 19, reference 10, core_docs 6,
cross_module 2. The instruction layer is a different kind of artifact, it is not comparable to
R55/R58/R60/R61, and the ≥680-claim power calculation assumes module-doc claim density. It gets
its own design (plan Step 5), not a hybrid.

## Instrument

`audit/tools/doc_depth_audit.workflow.js`, **unchanged**, same configuration as R60 and R61.
A trend needs a fixed instrument.

**R61's two "prerequisites" are handled as ANALYSIS discipline, not instrument changes**, which
preserves comparability at no cost:

1. **Deduplicate before the numerator.** Findings enter the raw matrix once per lens (R61: 136
   rows = 69 defects, 2.0x). Cluster on primary doc line range at analysis time — the method
   reproduced human adjudication exactly where ground truth existed (30 rows → 21, clustering
   returns 21). The raw all-severity matrix cells are **not reportable**.
2. **Per-class rates are not published.** Numerator and denominator come from different
   classifiers; R61 produced two arithmetically impossible cells. Per-class **counts** may be
   reported as a defect-mix descriptor, never as rates.

## Positive control — PRE-DECLARED, and verified to fire BEFORE registration

R61 had **no instrument-sensitivity check**: its control had been fixed three days before the
pre-registration was written and nobody re-derived it. This round fixes that, and the control was
verified against the artifact **today**, at registration time.

**Historical replay** (`feedback_historical_replay_positive_control`): run one
`consumer_read` lens agent against the pre-fix blob

```
git show 7a317ca^:modules/module_30.md      # the artifact
```

whose line 23 claims `vm_area` is "consumed by 7 downstream modules" naming
{29,18,**41**,42,50,53,59} where truth is {18,29,**32**,42,50,53,59} — it omits M32 (a genuine
reader via `vm_area.l`/`.lo` at `32_forestry/dynamic_may24/presolve.gms:17`) and names M41.
Verified at registration: the defect **is present** in the replay blob and **absent** at HEAD
(fixed by `7a317ca` earlier today), so the control discriminates rather than merely fires.

`module_30` is **not** in the draw, so the control is not circular.

**Abort criterion, committed in advance.** The control runs in stage 1, *before* the expensive
Audit window, precisely so a failure is cheap:

- **Control FLAGS the consumer-set defect** → proceed to the Audit window.
- **Control MISSES it** → **PAUSE and report before spending the Audit window.** A miss is direct
  evidence of a false-negative on `attribution_read`, the class carrying R61's only Critical and
  6 of its Majors. The round would not be worthless, but every rate it produced would be a floor
  with an unbounded gap, and that must be decided knowingly rather than discovered afterwards.

*Limit, stated plainly: one defect in one class is a weak control. It licenses "the instrument
did/did not catch this one", never "the instrument is sound".*

## Prediction, stated so it can be wrong

**Primary:** pooled **deduplicated Critical+Major** defects per claim lands **near `module_59`'s
4.52%** — point guess **3–7%**, and materially above the 1.66% measured on refuted docs.

**Reasoning:** if refuter exposure is the operative variable, three more never-refuted level-1
module docs should behave like `module_59`, not like `module_21`/`module_35`.

**What would falsify the framing:** a pooled rate **at or below 2.0%**. That would put
never-refuted docs level with refuted ones, mean R61's p = 0.022 rested on one unrepresentative
document, and remove the basis for targeting this stratum.

**UNDECIDED band: 2.0–3.0%.** Recorded as such, narrated in neither direction.

**Alternative outcome I am NOT predicting and must not explain away:** a wide spread across the
three docs (e.g. 1%, 4%, 12%). That would mean doc-level variance dominates stratum membership
and no stratum-level rate is meaningful at n=3 — the same caveat R61 carried, and R61's raw
per-doc spread (9.7 / 13.7 / 25.8% all-severity) shows it is a live possibility.

## Power clause

Expected denominator: 2,456 lines × R61's pooled 0.281 claims/line ≈ **690 claims**, which meets
the ≥680 target the R61 measurement named for resolving the Critical rate to ±0.75pp.

⚠️ **That estimate is soft.** R61's claims-per-line varied **2.3x** across its three docs (0.463,
0.236, 0.199), so the plausible range is ~490–1,140. If the realised denominator lands below
~500, the Critical rate stays UNDECIDED and the round must say so rather than stretch.

- At n≈690 with a true rate near 4.5%, the design **can** distinguish "near 1.66%" from "near
  4.5%" comfortably.
- It **cannot** resolve 4.5% vs 6%.
- With n=3 documents, between-document variance is essentially unestimated.

## Coverage requirement — the third metric

Per doc, this round must report: `total_checkable` (the denominator), an estimate of the doc's
**total** code-checkable surface or an explicit statement that the enumerator's coverage fraction
is unknown, and any region or claim class the enumerator declined.

⚠️ **Enumerator instability is now measured, not hypothetical.** R61 re-enumerated `module_59` at
**221 against 272** ten days earlier — same doc, same commit, same instrument, a **19% swing**.
Every rate here inherits that. A single enumeration is a point estimate of the denominator, not
the denominator.

## Pre-registered decision rules

| pooled deduped Crit+Major | recorded conclusion |
|---|---|
| **≥ 3.0%** | The exposure finding REPLICATES. Never-refuted docs are materially worse, targeting the 54-doc stratum is justified, and the corpus Crit+Major floor should be recomputed on the pooled never-refuted base (n≈911 with R61's module_59). |
| **≤ 2.0%** | The exposure finding does NOT replicate at n=4. R61's p=0.022 rested on one document. Targeting by refuter exposure loses its evidential basis and the strategy reverts to undirected. |
| **2.0–3.0%** | UNDECIDED at this n. Record it; do not narrate it in either direction. |

## Staging (Mike's call, 2026-08-13) — three windows

1. **Stage 1 (this window):** pre-registration + positive control + Enumerate only. Cheap
   (3 Sonnet + 1 Opus). Kill after the three claim ledgers land.
2. **Stage 2 (next window):** Audit — 15 Opus lens agents. R61 measured this at **~76 points of a
   5h window**, so it needs a window nearly to itself. Pause at `_checkpoint_audits.json`.
3. **Stage 3 (window after):** Verify (3 Opus refuters) + Measure.

The resume is prefix-cached, so each stage replays its predecessors nearly free — **provided each
stage completes fully**. A stage killed mid-phase leaves a started-without-result gap, and
everything after that gap re-runs and is re-paid for (measured in R61: `module_59` re-enumerated
despite a valid cached result because `module_35` ahead of it had none).

## Scope limits, recorded up front

- Three documents, one stratum, one instrument, module docs only. Nothing generalises to
  `cross_module/`, the instruction layer, or any other corpus.
- `module_30` is in the frame but was not drawn; it is used only as the control artifact.
- This round measures the STRATUM, not the instrument. The control speaks to instrument
  sensitivity on exactly one class.

## Status

`review_status: unreviewed` on every number this round produces, per arena invariant 15, until an
independent session re-derives it from the raw artifacts.
