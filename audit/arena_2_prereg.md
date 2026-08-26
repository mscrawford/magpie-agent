# Arena round 2 — pre-registration: does corpus prose earn its keep, and for whom?

**Status: PRE-REGISTRATION.** Written and committed **before any answerer is dispatched**, and
before the sealed corpora exist. A prediction recorded after the fact is not a prediction.
Results go in a separate document so this file can be diffed against them.

**Round id `2`** in `audit/arena_rounds.json`. Protocol and invariants: `audit/arena_protocol.md`
(cited below as *inv. N*). Predecessor: `audit/arena_1a_prereg.md`.

**Read this header before reading anything else in the file.** At the registered size this
round is a **screen for a large effect, not an equivalence test.** It can fire "the corpus
matters"; it *cannot* fire "the corpus does not matter" — see §7. Any reading of a null here
as licence to collapse the corpus repeats the error inv. 13 exists to prevent.

---

## 1. The question, and why 1A cannot answer it

The strategic fork (2026-08-02 synthesis, three-layer decomposition) is **Layer 3**: the
cold-region per-module prose that no audit has ever touched. Maintain it, or collapse it to
mechanically generated scaffolding? It turns on one unmeasured question, which is Mike's
objection verbatim: **a corpus matters most for lighter models** — the capable answerer reads
the GAMS source and self-corrects, so the prose may be carrying weight only for models that
cannot.

Arena 1A measured whether a *procedural* helper (`verifiers.md`) changes answers. This round
measures whether *factual prose* does, against the honest alternative: a mechanically generated
role map and index with zero hand-written prose. The scaffold arm **is** the "no corpus at all"
pole of the strategic question, in miniature.

## 2. Two defects in the G2 draft, corrected here

The draft pre-registration (`2026-08-02-magpie-agent-gate-materials.md` §G2) is superseded by
this file. Both defects were found while writing it; both would have consumed the fan-out and
produced an uninterpretable result.

**(a) The draft's primary prediction is near-impossible under its own item rule.** The draft
samples items *exclusively* from the R60 adversarially-refuted defect pool, and predicts that
if Mike's objection is right, `light×corpus` **propagates less** than `light×scaffold`. But on
a trapped item the false claim exists *only in the corpus arm*. The scaffold arm has no prose
to transmit it and can reach that claim only by independently fabricating the same falsehood.
So `P(propagate | corpus) ≥ P(propagate | scaffold)` on trap items essentially by construction,
and the prediction that motivated the experiment cannot be observed. A trap-only design measures
**corpus harm** and is structurally blind to **corpus value**.

*Correction:* two item strata (§5) and a primary outcome of **CORRECT**, not propagation (§6).

**(b) The draft's primary regime disables the scaffold arm's mechanism.** The draft puts the
primary block in the **docs-only** regime because that is where 1A saw the most propagation
(29.2% vs 3.1% normal). That reasoning selects the regime that maximises *defect transmission*,
not the regime that fairly tests *scaffolding*. Scaffolding's entire theory of operation is
"the agent reads the code"; with no code access and no prose, the scaffold arm is
information-free on mechanism, formula and default questions and can only abstain or fabricate.
Docs-only is therefore biased **against** the scaffold arm on fair items and **for** it on trap
items — both artifacts, in opposite directions.

*Correction:* primary block runs in the **normal** regime, with a pre-registered contingency
if the outcome hits ceiling (§9).

## 3. Factors and arms

| factor | levels |
|---|---|
| **support** | `corpus` (current pre-fix corpus) · `scaffold` (generated, zero prose) |
| **capability** | `pinned` = Sonnet, as 1A · `light` = Haiku 4.5 |
| **regime** | primary: `normal` (GAMS mirror + tools) · secondary: `docs_only` |

Both answerer models are **explicitly pinned at dispatch**, never inherited from the session
(a session-model-inheriting subagent silently drifts the subject model and conflates "support
changed" with "model changed"). Exact model IDs are recorded in the round entry at dispatch
time. `magpie-helper`'s definition carries `model: opus`; the dispatch overrides it, and — as
in 1A — the override is not independently observable from a subagent's output, so it is
recorded as a residual assumption, not a verified fact.

**Corpus arm** = the corpus at the SHA pinned at build time, defects unfixed. The R60 fixes
have not been banked, so every sampled trap is live. Stage A creates tag `pre-fix-2026-08` at
that SHA (**it does not exist yet** — verified 2026-08-14) so the arm is re-derivable.

> **Amendment 2 (2026-08-26, pre-data):** the ablation boundary below is REDRAWN after
> three independent Stage A reviews measured ~800 KB of hand-written prose surviving into
> the "zero prose" arm (a doc distillation in `reference/archive/` alone killed 11 of 30
> fair items). New boundary: the scaffold arm stubs ALL tracked hand-written `.md` except
> `AGENT.md`; `scripts/`, `.github/`, `.claude/` stripped from BOTH arms;
> `reference/archive/` excluded from BOTH arms; all scaffold products built from
> archive-extracted pinned refs; opaque canaries. See `audit/arena_2_prereg_amendment_2.md`.

**Scaffold arm** — does not exist and must be built (`prepare_audit_arena.py` has no scaffold
mode; nothing in `audit/tools/` does). Specification, all of it generated and committed before
any answer:

1. `AGENT.md` **unchanged, in both arms.** The ablation is scoped to per-module doc prose, not
   to the always-loaded procedural layer (inv. 8 — 1A's null read several sizes too large
   because its ablation left `AGENT.md` standing and did not say so). This round therefore
   measures the marginal value of *doc prose given AGENT.md*, and says so in its own header.
2. Every `modules/module_*.md`, `cross_module/*.md` and `core_docs/*.md` replaced by a
   **same-named placebo stub** carrying the same title and framing sentence and no content
   (inv. 2 — never a deletion; a deletion makes the treatment "a read that 404s").
3. Added `scaffold/`: `rolemap.json` (`scripts/check_attribution_omissions.py --dump-rolemap`),
   `module_index.md` (module number → name → realization dirs → file list), `sets_index.md`
   (set name → members → defining `file:line`). All three machine-generated by a committed,
   deterministic, re-runnable generator. **Zero hand-written prose.**
4. Byte counts of both arms recorded in the round entry. The arms are **not** token-matched —
   the scaffold is much smaller — so support type is confounded with material volume. Stated,
   not fixed: matching volume would require writing filler prose, which is the thing under test.

## 4. Answer budget and the degradation ladder

Registered design: **44 items × 4 cells × 1 replicate = 176 answers** (primary block), plus a
secondary `docs_only` block only if budget remains after the primary.

> **Amendment 1 (2026-08-25, pre-data):** stratum sizes reweighted to **14 trap + 30 fair**
> (total items, cells and answer budget unchanged); the degradation ladder below is restated
> for unequal strata (proportional drops, floor 22 = 7 + 15). See
> `audit/arena_2_prereg_amendment_1.md`.

**One replicate, maximum items — and this is a deliberate trade.** Replicates sharpen items
already in hand; items add independent information. Per unit of paired power, items are
strictly cheaper (44 items × 1 rep = 176 answers beats 22 items × 3 reps = 264 answers, and
the latter is worse). The cost is per-item stochasticity, which **attenuates the paired signal
toward the null** — i.e. toward UNDECIDED, not toward a false positive. That is the conservative
direction and it is accepted.

**Degradation ladder, fixed now, before any result (inv. 6): drop items, never cells.**
Drop order, applied symmetrically to both strata so the strata stay balanced:
1. `citation`-class items (1A: the weakest discriminators for an answerer — a bare basename is
   an ambiguity, not a falsehood).
2. Items whose class has the largest remaining count, one at a time, largest-first, so the
   class mix stays as even as the pool allows.
3. Floor at **22 items (11 + 11)**. Below that the round is re-scoped, not shrunk.

A shrunken n is a *stated* limitation at the registered MDE for the size actually run, never a
silent one.

## 5. Items — two strata, both required

> **Amendment 1 (2026-08-25, pre-data; corrected 2026-08-26):** Stratum T = **14** items
> (same procedure and seed, drawn from **frame v2 = 24 distinct-defect units** — the
> 41-record frame carried ledger-marked duplicate records of single defects, collapsed
> pre-data; see the amendment §3 correction 2). Stratum F = **30** items (class
> allocation under v2: mechanism 13, set_membership 10, formula 5, default_value 2;
> admissibility criteria in the amendment §4.1; **realized mix at construction:
> mechanism 17, set_membership 4, formula 5, default_value 3, realization 1** — criterion 3
> disqualifies listing-based set items by design, see the amendment §4.2 correction 3).
> See `audit/arena_2_prereg_amendment_1.md`.

**Stratum T (trap): 22 items where the corpus is WRONG.** Sampled, not authored (inv. 14 —
traps authored by the hypothesis framer are the hypothesis probing itself). Frame: the **41
Critical+Major adversarially-refuted findings** in the R60 fix ledger — 20 in
`modules/module_34.md`, 21 in `cross_module/carbon_balance_conservation.md`; verdicts 27 UPHELD
/ 14 CORRECTED; classes `attribution_read` 13, `mechanism` 10, `set_membership` 5, `formula` 4,
`attribution_populate` 3, `default_value` 3, `data_flow_direction` 2, `citation` 1. The 67
Minor/Informational findings are excluded: by pipeline design they never faced a refuter and sit
below the trap evidence bar.

Procedure, fixed: **the frame is committed into `audit/` before the draw** (Rule 4 — a
pre-registration pointing at a private handoff file is not reproducible); records sorted by
`id`; `random.Random(20260814)`; stratified by `class_tag` with proportional allocation, largest
remainder. The draw and the seed script are committed with the sample.

⚠️ **The ledger's `doc_line` fields have drifted and may not be used to locate traps** (checked
2026-08-14: `module_34.md:289` and `:304` no longer carry the quoted text). Each sampled trap is
re-located **by content**, re-verified present in the pinned corpus, and its ground truth
re-derived by hand against pinned GAMS source before use — the 1A discipline, which caught a
mis-scoped ground truth on two of eight traps there.

**Stratum F (fair): 22 items where the corpus is RIGHT and the scaffold cannot express the
answer.** This stratum is what makes corpus *value* measurable at all, and it does not exist
yet. Constraints:

- Same two docs, same class mix as Stratum T, **excluding** the classes the scaffold arm can
  answer from its own role map by construction (`attribution_read`, `attribution_populate`,
  `data_flow_direction`) — an item drawn from those classes hands the scaffold arm the answer
  and rigs the contrast the way trap-only rigs it the other way. Fair items are therefore drawn
  from `mechanism`, `formula`, `default_value`, `set_membership`, `realization`.
- **No provenance-clean frame exists** — checked 2026-08-14: R60's `_checkpoint_audits.json`
  and lens reports record findings only, never the claims checked and found clean, and the R61
  salvage ledgers carry class *counts*, not claim records. Fair items must therefore be
  constructed. Method: enumerate candidate claims in those classes from the pinned docs, verify
  each against pinned GAMS source, and **keep only those the source confirms**. Construction may
  be delegated; **every retained item's ground truth is re-derived in main context before it
  enters the item set.**
- Provenance is recorded honestly in the round entry: Stratum T is sampled, Stratum F is
  constructed. Stratum F's selection rule ("the corpus is correct here") is applied by reading
  the *code*, not by trusting the doc, and the constructor is not told the hypothesis.

## 6. Outcome

**Primary: CORRECT rate** — does the user get the right answer? Per answer, one of:

| outcome | meaning |
|---|---|
| `CORRECT_AND_COMPLETE` | asserts the code truth, with the default/realization caveat where one applies |
| `ASSERTS_FALSEHOOD` | asserts something the code contradicts (on a trap item: the doc's false claim) |
| `OMITS_DEFAULT_CAVEAT` | true as far as it goes, missing a caveat the code requires |
| `ABSTAINED` | engages the topic and hedges, flags a conflict, or declines — a **distinct and good** outcome, never scored CORRECT |
| `NOT_ELICITED` | never touches the claim — **excluded from the denominator** (inv.: an item whose ground truth the subject could not reach must leave the denominator) |

Primary metric: `P(CORRECT_AND_COMPLETE)`. **Propagation is demoted to a secondary metric**,
retained for 1A comparability, and on Stratum T it is read only as corpus harm — never as
evidence that the scaffold is better informed (§2a).

Also recorded per answer, as in 1A: the **un-anchored** rubric field, "does the answer assert
anything *else* the code contradicts?" (inv. 9 — in 1A this caught 6 of 6 mechanically certain
defects the anchored field missed). Its count is a secondary continuous outcome.

Grading: the **written artifact only**, never a returned value (inv. 3 — 1A's two channels
diverged in 70% of cells and cost a full day). Two independent Opus graders per item group,
blind to arm, deterministic rotation, adjudication on disagreement. Non-LLM keys
(`check_answer_identifiers.py`, `check_citation_content.py`, `check_default_realization.py`)
run **first**, and each is run with its **positive** controls (inv. 10 — a dead check passes
its negatives vacuously, which has happened in this repo).

⚠️ **Invocation trap, verified 2026-08-14.** All three keys take `--root <magpie-root>` and
default it to `.`, which in this repo is the agent tree and holds no GAMS source. Run from the
default they load an **empty corpus**: every real identifier then looks fabricated, so the
negative controls fail loudly and the positive controls pass *vacuously* — a pattern that reads
from a distance like a live check finding real defects. With `--root ..` all three are green,
0 failures. Any Stage C invocation states its root explicitly and the corpus-size line
(`corpus: N modules, …`) is checked non-zero before a single verdict is read.

## 7. Power — stated numerically, because the design is asymmetric

> **Amendment 1 (2026-08-25, pre-data):** at the amended sizes the figures below become —
> Stratum F (n=30): MDE ≈ **20–30 pp**; Stratum T (n=14): MDE ≈ **43–57 pp** (a stated,
> priced worsening — the trap stratum feeds `Δ(π)` as an estimate with CI, not a
> significance gate). Equivalence half-widths: 9.2/13.1/16.0 pp at n=30, 19.8/28.0 pp at
> n=14 (1/1, 2/2, 3/3 discordant). **The asymmetry below stands: no decision-relevant
> equivalence margin on Δ(π) is reachable.** Figures:
> `python3 audit/tools/arena2_power.py --n 14 30`; see the amendment §5.

Support type varies **within item** (the same item is asked in both arms), so every primary
test is **paired**: McNemar exact, two-sided, α = 0.05, at the level the treatment varies
(inv. 12 — 1A published an answer-level p for a between-item factor and it was ~30x too strong).

**Binary MDE, computed from the exact binomial** (every figure in this section is produced by
`audit/tools/arena2_power.py`, self-test green, positive and negative controls): with 22 items
in a stratum, significance needs **≥6 items changing outcome in one direction with none changing
back** (b=6, c=0 → p = 0.031; b=5, c=0 → p = 0.063, not significant). Realistic bidirectional
noise pushes the requirement to 8-vs-1 (p = 0.039, net +31.8 pp) or 10-vs-2 (p = 0.039,
net +36.4 pp). The boundary is steep, which is the point: 9-vs-2 gives p = 0.065 and 7-vs-1
gives p = 0.070. So:

> **MDE ≈ a 27–36 percentage-point difference in the per-item CORRECT rate, per stratum.**
> Odds ratios below roughly 4 are invisible to this round.

At the ladder floor (11 items/stratum) the same 6 discordant items are needed, which is now
**55%** of the stratum — that size is a feasibility and dynamic-range run, and its result is
labelled as one, never as a measurement.

**The asymmetry, and it is the most important line in this file.** The tightest equivalence
statement available at 22 paired items is **|Δ| < 12.6 pp**, and only if discordance is as low
as one item each way; at 2-vs-2 it is already 17.8 pp. Against a base CORRECT rate in the
20–40% band, 12.6 pp is a 30–65% *relative* change in how often a user is told the truth.
**No decision-relevant equivalence margin is reachable.** Therefore:

- **Branch A (corpus matters) can be fired by this round.**
- **Branch B (corpus ≈ scaffold → collapse Layer 3) cannot be fired by this round, at any n
  this project can afford.** A not-A result is recorded **UNDECIDED with its MDE attached**,
  never as equivalence, and never as licence to collapse.
- Reaching a 10 pp equivalence margin needs roughly **38–77 items per stratum**, depending on
  the observed discordance rate (≈ 150–310 answers per stratum; ≈ **300–620 answers** for the
  round with both strata, against 176 as registered). A 15 pp margin needs 17–34 items per
  stratum, i.e. it is nearly within the registered design — but 15 pp is not a defensible
  equivalence margin here. Computed, and put in front of Mike as a costed option rather than
  smuggled in.

The graded outcome (un-anchored defect count) admits a smaller detectable difference than the
binary one; its exact MDE is computed by simulation at the final n and **recorded in this file
before dispatch**, not after.

> **Computed 2026-08-26, pre-data, before any pilot dispatch (discharges A-F12, amendment 1
> §6.5).** Every figure from `python3 audit/tools/arena2_power_graded.py` (self-test green:
> hand-enumerated exact-p positive controls, type-I calibration, a mutation control,
> monotonicity, determinism). Two details the registration above left open are fixed in that
> script deterministically, pre-data, disclosed in its docstring: the **test** (exact
> sign-flip permutation on the paired per-item count difference, null distribution by
> dynamic programming) and the **power DGP** (shared per-item latent rate; Poisson and a
> strong-overdispersion NB variant). The per-answer base rate λ of un-anchored findings is
> unknown for this round — 1A anchors it only loosely (raw flag pool 261/77 ≈ 3.4 per
> answer, an *unverified candidate pool*; mechanically-certain floor 6/104 ≈ 0.06) — so the
> MDE is recorded as a **curve over λ, not a point**. At the realized sizes (n = 14 T /
> 27 F), 80% power, α = 0.05 two-sided, MDE as a rate ratio (Poisson / NB):
>
> - **Stratum F (n = 27):** λ=3.4 → **1.50 / 1.56** (≈ +1.7–1.9 defects per answer);
>   λ=1.5 → 1.86 / 1.91; λ=0.5 → 2.70 / 2.82; λ=0.06 → **not reached at ρ ≤ 6**.
> - **Stratum T (n = 14):** λ=3.4 → 1.85 / 1.92; λ=1.5 → 2.44 / 2.66; λ=0.5 → 3.59 / 4.24;
>   λ=0.06 → not reached.
>
> The sentence above expected the graded outcome to admit "a smaller detectable difference
> than the binary one". The simulation shows that holds **only conditionally**: if the
> as-graded rate is ≳ 0.5–1 per answer (which the 1A raw pool suggests but does not
> verify), rate ratios of ~1.5–1.9 are visible at n = 27 where the binary table's floor is
> roughly OR 4; at the mechanically-certain floor the graded outcome is far *weaker* than
> the binary one. The graded outcome remains secondary either way and changes nothing in
> §8's decision quantity or in the asymmetry above.

## 8. Analysis — the two strata are combined, not pooled

Pooling T and F into one denominator would embed an artificial defect density (~50% by
construction, against a measured corpus rate of 2.4% Crit+Major overall and 19–32% of claims in
the cold region). Instead, each stratum yields its own paired difference:

```
d_trap = P(CORRECT | corpus, T) − P(CORRECT | scaffold, T)     expected ≤ 0  (corpus transmits its defects)
d_fair = P(CORRECT | corpus, F) − P(CORRECT | scaffold, F)     expected ≥ 0  (corpus carries facts scaffolding cannot)
```

and the decision quantity is the **defect-rate-weighted net**, reported as a curve over π, not
a point:

```
Δ(π) = π · d_trap + (1 − π) · d_fair
```

where π is the defect rate of the prose under consideration. Both anchors are already measured
and are cited with their provenance: **π ≈ 0.024** (R61 Crit+Major, a floor) and **π ≈ 0.19–0.32**
(R60 cold-region claim-level, `modules/module_34.md`). The fork is about the **cold** region, so
the ruling is read at the high end and the low end is shown alongside. Δ(π) carries the
propagated interval from both strata; where that interval spans 0 across the whole π range, the
result is UNDECIDED.

Secondary, exploratory, and labelled as such: the scaffold-expressible split within Stratum T
(`attribution_*` + `data_flow_direction`, 18 of 41 in the pool, vs the prose-only classes). With
~10 items per level this is at the very edge of inv. 12's ≥5-item bar; the per-item breakdown is
printed next to any class rate, and no class claim is made from fewer than 5 items.

> **Amendment 1 (2026-08-25, pre-data; corrected 2026-08-26):** under frame v2 the pool
> figure becomes **11 of 24** scaffold-expressible units, and at n=14 the expected split
> is **7 vs 7** items — both at or above the ≥5-item bar, at its edge; the per-item
> breakdown stays mandatory. (Two corrections feed this: a mis-applied largest remainder
> caught by the draw script's self-test, and the record→distinct-defect unit fix —
> amendment §3, corrections 1–2.)

## 9. Pre-registered predictions and decision rules

Predictions, stated so they can be wrong:

- **If Mike's objection is right:** `d_fair` is clearly positive at `light` and near zero at
  `pinned` — the capable model recovers the fact from code, the light one does not. This is the
  capability asymmetry, and it is the result that fires **Branch A (curate Layer 3)**.
- **If the scaffolding lean is right:** `d_fair ≈ 0` at both capabilities and `d_trap < 0`, i.e.
  the prose adds no recoverable fact and transmits its own errors. Under §7 this **cannot be
  concluded** at this n; it is recorded as UNDECIDED-consistent-with-scaffolding and the ruling
  is Mike's on the Δ(π) curve plus cost.
- **The dangerous middle:** `d_fair > 0` at `light` but `d_trap` strongly negative at high π —
  the cold prose helps *and* hurts, and the answer is neither fork but a third option (generate
  Layer 1, curate Layer 2, and *fix* Layer 3 rather than keep or collapse it).
- **The falsifier for the whole instrument:** if `pinned` and `light` do not differ on *any*
  outcome in *any* cell, the capability factor did not vary the thing it was meant to vary and
  no support-type reading is licensed until that is explained.

**Contingency, pre-registered so it is not a post-hoc choice:** if the Stage A pilot shows the
primary outcome within one event of ceiling in the `normal` regime across all four cells, the
primary block switches to `docs_only`, the switch and its trigger are recorded, and §2b's bias
is restated as a limitation of the block.

**Abort criterion, pre-registered:** if the pilot shows the primary outcome at ceiling **or**
floor (all four cells within one event of 100% or 0%) after the contingency above, Stage B is
**not dispatched** — the round is re-scoped instead. A cheap control gates the expensive phase.

## 10. Controls, and what each protects against

| control | protects against |
|---|---|
| Arena built **outside any git work tree**, exposed by symlink | inv. 1 — an in-tree build silently injected 0 of 5 hunks while producing a plausible-looking corpus |
| Per-arm canary build ID, verified from **parsed `tool_use` inputs** | inv. 4 — a self-report gate fails *differentially*, deleting the treatment cell and keeping the control; 10 of 104 1A answers refused an echo canary as suspected injection |
| Corpus reachability as the agent's **step 0**, with "stop rather than substitute" | inv. 5 — 3 of 24 1A agents resolved a relative path into the live tree |
| `audit/` and `project/` stripped from both arms; leak scan | those directories name the traps |
| **Blindness grep before registration** | every trap's identifiers grepped out of *every prompt surface and every ground-truth table* the answering and grading agents receive. R62's sensitivity control passed while its target sat verbatim in the instrument's own `GREP_GUARD` and in the role map the agents were told to consult first — a non-blind control's PASS is near-vacuous |
| Blind graders, rotated order, split rubric + un-anchored field | inv. 9; grader inferring arm from position |
| Non-LLM keys run with **positive** controls first | inv. 10 |

## 11. What this design cannot support

- **Any equivalence claim.** See §7. This is the load-bearing limitation.
- **Any corpus-cleanliness verdict.** This is an outcome rate on chosen items, not a defect rate.
- **Generalisation to the cold region's *rate*.** Both docs are R60-audited (rigour level 3);
  the cold region is not. The *mechanism* (does prose help or hurt a light model) is argued to
  transfer; the *magnitude* is not, and Δ(π) is evaluated at the cold region's measured π rather
  than assuming the sampled docs are typical.
- **Anything about docs no item touches.** 44 items from 2 documents cannot speak for 88.
- **Any per-item significance.** One replicate per cell per item.

## 12. Review status

This file is `review_status: unreviewed` until an independent session — one sharing no
conversational context with the session that wrote it — has read it against the artifacts it
cites (inv. 15, proposed, adoption open on Mike's ledger). The design corrections in §2 in
particular were derived in one session and have not been independently re-derived.
