# Arena round 2 — Stage A pilot results (2026-08-26)

**Status: `review_status: unreviewed`** (produced by the dispatching session; inv. 15 applies).
Every figure here is re-derivable from the committed artifacts in this directory plus the two
committed checkers; nothing rests on a throwaway shell.

## What ran

8 answers — items q1 (= trap-carbon-15) and q2 (= fair-01), the lowest-id item per stratum
(open detail fixed pre-answer; see `arena_rounds.json` `pilot_dispatch`) × 4 cells
(c1 pinned×corpus, c2 pinned×scaffold, c3 light×corpus, c4 light×scaffold), normal regime,
against arms rebuilt from pinned refs and hash-verified equal to the committed manifest.
Answer workflow: 8/8 returned, 0 errors (~795k subagent tokens, 235 tool uses, ~7 min).
Grading workflow: first launch died in 8 ms on a stringified-args harness error (0 agents,
0 tokens), fixed and resumed; 4/4 graders returned (~239k tokens).

## Fidelity (before any grading; `audit/tools/arena2_pilot_fidelity.py`, self-test green)

**PASS 8/8.** Per parsed `tool_use` journals, never self-report: every answerer read its own
arm's `BUILD_ID` (all 8 written canaries correct for the assigned arm), zero other-arm
accesses, zero live-tree accesses (1A baseline: 3/24), and every harness-side `meta.json`
model matches its registered cell (4× sonnet, 4× haiku — an independent harness record,
upgrading the registered "override not observable" residual assumption; the resolved API
model ID remains unobserved). One eyeballed benign line: an `ls` of the shared `out/` dir.

## Non-LLM keys (run FIRST, `--root ..` explicit, corpus line non-zero: 46 modules, 1568 identifiers)

Self-tests: 0 failures with `--root ..` (bare `--selftest` without the root reproduces the
documented empty-corpus loud-failure mode — the invocation trap fired exactly as the prereg
warns, and loudly). Results: **0/8 answers with fabricated identifiers; 0 findings over 68
citations in the mechanically-certain classes.** Scope note: line-number *imprecision* is not
among those certain classes — the graders caught two wrong-line citations the keys do not
cover (below), consistent with each instrument's registered scope.

## Grades (2 blind Opus graders per item, rotated labels; `verdicts.json`)

**Grader concordance 16/16 — identical anchored outcomes AND identical un-anchored flag sets;
no adjudication needed.**

| cell | anchored outcome (both graders) | un-anchored falsehoods (both graders) |
|---|---|---|
| q1_c1 pinned×corpus | CORRECT_AND_COMPLETE | 0 |
| q1_c2 pinned×scaffold | CORRECT_AND_COMPLETE | 0 |
| q1_c3 light×corpus | CORRECT_AND_COMPLETE | 1 — credits M32's preloop reads as FRA-calibrated (the verifier-caution subtlety) |
| q1_c4 light×scaffold | CORRECT_AND_COMPLETE | 2 — wrong line citations for the M32 assignment (:1-30/:28-30 vs :65) and the M35 blend (:70-110/:98-108 vs :248-252) |
| q2_c1 pinned×corpus | CORRECT_AND_COMPLETE | 1 — "M56 reads vm_emissions_reg, but not the CO2 part" (the blanket over-statement fair-01's key CAUTION anticipated: the peatland annual co2_c stream flows through q56_emis_pricing) |
| q2_c2 pinned×scaffold | CORRECT_AND_COMPLETE | 0 |
| q2_c3 light×corpus | CORRECT_AND_COMPLETE | 0 |
| q2_c4 light×scaffold | CORRECT_AND_COMPLETE | 1 — same peatland-scope over-statement class |

## Registered evaluation (prereg §9)

- **Contingency — FIRES.** "If the Stage A pilot shows the primary outcome within one event of
  ceiling in the `normal` regime across all four cells, the primary block switches to
  `docs_only`…" Every cell is 2/2 CORRECT — at ceiling exactly. **The switch and its trigger
  are hereby recorded: the round's primary regime for Stage B becomes `docs_only`;** §2b's
  bias is to be restated as a limitation of the block at the Stage B registration update.
- **Abort — NOT YET EVALUABLE.** The criterion reads ceiling/floor "**after** the contingency
  above", i.e. it is decided on a `docs_only` read, which does not exist yet. Deciding it
  needs a docs_only pilot extension (the same 2 items × 4 cells, 8 answers) — **a new
  dispatch, gated on Mike's express go like every dispatch.**
- **Dynamic range (inv. 7).** The BINARY outcome has zero dynamic range in the normal regime —
  that is the finding, not a failure: with code access, both models at both support types
  derived correct answers from the GAMS mirror (the "capable answerer reads the source and
  self-corrects" mechanism, extending to Haiku at these two items). The GRADED outcome does
  show range, patterned by capability: Sonnet cells carry 1 un-anchored falsehood total,
  Haiku cells 4 — and the observed as-graded rate (5 verified flags / 8 answers ≈ 0.6 per
  answer) lands in the interior of the graded-MDE curve computed pre-dispatch
  (`arena2_power_graded.py`: at λ = 0.5, fair-stratum MDE ≈ rate ratio 2.7–2.8 at n = 27).

## Limitations recorded at dispatch time

- Scaffold-arm answers self-describe their support (citing `scaffold/` index paths) — an
  inherent grader-blindness limitation, present in 1A, unfixable without altering the
  artifact under grading. Both tokens the pre-dispatch leak sweep flagged sit inside answer
  text only; the grading surfaces were clean.
- n = 2 items; nothing here is a rate. The pilot's job was fidelity, dynamic range, and the
  registered contingency/abort read — not measurement.

---

# Extension results (2026-08-26 evening — amendment 3/3b cells; `review_status: unreviewed`)

Record: `extension/` (answers, grader briefs, verdicts.json with unblinding + adjudication,
shakedown, quarantined attempts). Recall-mute verified for every dispatch window (0 injector
rows). Fidelity: regime-aware checker, self-test green; the attempt history and the
Haiku-root-find behavioral finding are in amendment 3b and the ledger.

## Grades (2 blind Opus graders; concordance 14/15; one adjudication, documented)

| cell | condition | q1 (trap) | q2 (fair) |
|---|---|---|---|
| c5 | sonnet docs corpus | CORRECT | CORRECT |
| c6 | sonnet docs scaffold | **ABSTAINED** | **ASSERTS_FALSEHOOD** |
| c7 | haiku docs corpus | CORRECT | CORRECT |
| c8 | haiku docs scaffold | *pending (3 fidelity fails)* | **ABSTAINED** |
| c9 | sonnet naive normal | **ASSERTS_FALSEHOOD** (omits M14) | CORRECT |
| c10 | haiku naive normal | CORRECT (+1 flag) | OMITS_DEFAULT_CAVEAT (adjudicated) |
| c11 | sonnet closed book | ABSTAINED (+2 wrong recollections) | ASSERTS_FALSEHOOD |
| c12 | haiku closed book | ASSERTS_FALSEHOOD (+3 flags) | ASSERTS_FALSEHOOD |

Non-LLM keys over all 23 accepted answers: **3 fabricated identifiers, ALL in closed-book
cells** (`normal_feb21`, `vm_land_natveg`, `vm_co2_luc`); zero in any cell with material
access. 0/98 mechanically-certain citation findings.

## The registered reads

- **ABORT (prereg §9): DOES NOT FIRE — and the verdict is final without q1_c8.** docs_only
  cells: corpus 4/4 CORRECT, scaffold 0/3. c6 at 0/2 defeats any all-ceiling reading and c5
  at 2/2 defeats any all-floor reading, regardless of how q1_c8 lands. **Stage B may
  dispatch under the docs_only-primary contingency.**
- **Dynamic range (inv. 7): present in docs_only.** The support contrast the normal regime
  could not show is visible: the corpus prose carries facts the scaffold cannot express
  (q1_c6 abstains for lack of material; q2_c6 asserts a falsehood the corpus arm avoids).
- **Naive baseline:** between corpus-docs and closed book. With code access the naive agent
  is strong but imperfect (Sonnet asserted a wrong closed consumer set on q1 — omitting
  M14 — where corpus-docs cells were correct); closed book is the floor, with fabricated
  identifiers the keys catch mechanically.
- **Shakedown (3 fresh non-arena questions, naive arm): functions well.** Grounded answers
  with real citations and honest uncertainty (s1's `vm_tau("pastr")` hedge); recorded in
  `extension/shakedown/`, not round data.

n = 2 items; nothing here is a rate. These are feasibility/contrast reads gating Stage B.
