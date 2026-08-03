# QA policy — what runs by default, and what does not

**Status: proposed 2026-08-03 (Phase 0.5-C of the 2026-08 improvement plan). Not yet
adopted — pending review.**

This file exists because the project's default mode has been *improvement* — open-ended
audit rounds, new validators, new MANDATEs — and that mode does not converge. A depth
audit costs **$30/doc and 1.13M tokens** (measured 2026-08-02, `audit/corpus_investigation_plan.md`; an earlier draft quoted a $30-46 / 1.1-1.5M range whose upper bound has no artifact anywhere in the repo, so it was removed rather than sourced); 39 of 46 module docs have never had
one; and the highest-yield class those audits find is the class a generator would delete
outright. Meanwhile the instruments themselves accreted faster than they were verified
(R7's record, `audit/pipeline_audit_rounds.json`: the agent "accretes machinery faster than it verifies it").

**So the standing posture is measurement, not enumeration.** Audits stop being how the
corpus gets fixed and become how the corpus gets *known*.

---

## The three standing instruments

Everything else is off by default (see below).

### 1. The seatbelt — drift-triggered probe on newly-written prose

**When:** any session that writes or rewrites doc prose (a `/sync`, a fix batch, a new
section). **Mandatory.** Not budget-gated.

**Why it stays, when the wide-net safari does not:** it is the only instrument that
inspects *fresh inference*. A green syntactic validator, a fluent answer, and a confident
agent are jointly compatible with a doc that is simply wrong. R53 (2026-07-14) is the
anchor case: two probes on docs written hours earlier the same session found 1 Critical
(a **false bug report about a colleague's merged feature**, one step from being sent
upstream) and 1 Major — **both passed the full syntactic validator with 0 errors**.

**Rule:** score the **doc**, not the answer (`doc_error_answerer_beat_it`, rubric §1.5).
In R53 the answerers were flawless; they faithfully reproduced a wrong doc, which is
precisely how a doc error becomes invisible.

### 2. The quarterly sampling audit — trend measurement

**When:** roughly quarterly. **Size:** 1–2 docs. **Budget:** ~$30–90/quarter.

**Selection:** documented random draw *within RIGOUR strata* (seed recorded), from
`project/../audit/audit_history_measurement.json` -> `rigour_level`:

| level | meaning | what its record yields | module docs |
|---|---|---|---|
| 3 | claims enumerated + adversarially refuted | a **rate** (n/N) | 7 |
| 2 | swept + verified | a **score**, no denominator | 22 |
| 1 | swept only, never refuted | a **score**, no denominator | 17 |
| 0 | never claim-level audited | nothing | 0 module docs (23 elsewhere) |

Rigour measures **evidential weight, not predicted defect rate** -- prior level did not
predict the depth-measured rate in the 8 docs where both exist. The point of stratifying
is that a level-1/2 doc's "clean" verdict has no denominator behind it, so the population
rate for that stratum is *unmeasured*. Estimating it is the first sampling round's job.
Not by centrality, not by intuition: selection by salience is the survivorship bias R58
and R59 both recorded against themselves.json`). Not by centrality,
not by intuition — selection by salience is what produced the survivorship bias R58 and
R59 both had to record against themselves.

**Instrument:** `audit/tools/doc_depth_audit.workflow.js`, unchanged between runs. A
trend needs a fixed instrument; changing the lens set changes what is found and silently
redefines the quantity.

**Purpose is the trend, not the defects.** Findings get fixed if cheap, but the reason to
run is to know whether the exposure gradient (audited ~6% → cold ~19–32%) is moving.

**Ledger requirement:** emit a **per-claim ledger with one-pass class tags**. R55's `other`
bucket — 60 claims judged outside the taxonomy, the single most valuable bottom-up signal —
survives as one integer in one table cell, unrecoverable by construction. And any class
used in a *rate* must have numerator and denominator assigned by the **same** pass: the
two-agent split (one classifies claims, another classifies defects) is what voided R60's
per-class rates and put R55's under suspicion.

### 3. The decay re-probe — one-time, then re-decide

**When:** +3–6 months after Phase 0's fixes land. **Design:** R59 Arm A
(fix-verification on the rewritten regions), arms **never pooled**.

**Why it matters:** "the corpus decays with every upstream merge" is a load-bearing
premise of the scaffolding-first argument, and the only durability evidence measured so
far **cuts against fast decay** -- with a caveat that must travel with it. R59 Arm A was **5 probe questions**, not a claim-level audit; the ~720 sizes R58's *rewrite* (720 insertions across 5 commits), not an audit denominator. Arm A's own tally was 0 Critical / 2 Major / 4 Minor / 7 Info with 3 latent doc errors, and R59's record calls the arm contrast "a LEAD for a properly matched round, NOT an established rate". What it supports is narrow: no Critical resurfaced in rewritten regions. Also: once-attended-but-stale hubs sit at 7.7%, near the 5.6% floor rather
than the ~20% cold level). Decay speed is currently a lead, not a number. This probe
turns it into one and sets the long-run maintenance cadence.

---

## Off by default

The following require a **written reason plus Mike's go**, recorded in the round entry:

- open-ended / wide-net audit rounds over already-audited docs (the "safari")
- new validators, new gate checks, new MANDATEs
- taxonomy refinement or re-classification campaigns
- any multi-doc depth campaign

⚠️ **This reverses a live human decision, and that belongs at the gate.** The 2026-06-29 freeze was retired on 2026-07-17 **by Mike's instruction** -- he commissioned the R58 round, the automation and the fixes, and new validators went back on (Checks 38, 39). Putting "new validators" back to off-by-default is not the reinstatement of a lapsed policy; it is a reversal of a standing instruction, and needs an explicit decision rather than adoption by default.

**The freeze this replaces, diagnosed correctly.** The 2026-06-29 freeze was retired
because its premise ("corpus 9.52 = solved") was measured false. But its *error* was not
freezing too early — it was freezing the **audits** without mechanizing the classes that
carried the bugs. That is the whole explanation for R54/R55 finding 9-month-old Criticals
in a corpus scored 9.52. This policy is safe in a way that one demonstrably was not,
because the mechanizable classes now have checkers and (Phase 2) a generator.

**Not a moratorium on repair.** Fixing a known defect, wiring an existing check, or
hardening an existing instrument is maintenance, not a campaign, and needs no approval.

---

## What "the gate is green" actually means

Stated here because it is easy to over-read, and the project has already recorded the
problem against itself (`BACKLOG.md`, 2026-07-31, ORPHAN CHECK DECISIONS):

- **Three of four orphan checkers stay unwired by decision** (Check 37 bindability, 38
  cfg-GAMS wiring, 39 fenced identifiers). They are run OUT OF GATE by design -- on demand, feeding `handoff/MODEL_FINDINGS.md` (Check 38 was re-measured at full `config/default.cfg` scope: 3 dead keys of 312). The surfaces are not unscanned; they are unscanned *by the gate*, which is what a green gate otherwise implies. The BACKLOG's own words: *"'the gate is green' continues to mean less
  than it appears. That is the accounting problem, not a bug."*
- **CI does not block on validator failure** unless `VALIDATOR_STRICT=true`
  (`.github/workflows/validate.yml`). Guard health (`selftest_validator.sh`) IS always blocking; it is the DOC-DRIFT job that is advisory unless the flag is set. "Gating" is split, not uniformly toothless.
- **Mutation survival was 45.6% (502/1101 mutants, 29-checker roster, measured 2026-07-31, `audit/STATE_2026-07-31.md`, re-runnable via `audit/tools/mutate_checkers.py`)** against a <5% bar -- and it has drifted with the roster (54.9% -> 51.2% -> 46.1% -> 45.6%), so quote it with its date and roster or not at all. A check reporting zero findings is not licensed as evidence that the surface is clean.

**Rule:** never report a green gate as evidence of corpus quality without naming which
surfaces it does not cover.

---

## Cost accounting

Every round records its **measured** cost (dollars, tokens, wall clock) in its ledger
entry. Any quality or coverage figure written into a doc, commit message, or ledger needs
a persisted, re-runnable artifact behind it — a script or a result file. A number computed
in a throwaway shell and written down is an anecdote, and must be quoted as one. The
canonical failure is the **"9.52"**: one prose sentence, no computation, later cited ~35 times across 15 files (re-measured 2026-08-03: 43 mentions / 15 files; the earlier '14 files' was never itself verified), every citation reading as corroboration of a single unmeasured
claim.

---

*Related: `audit/corpus_investigation_plan.md` (the evidence this policy rests on),
`audit/flywheel_rubric.md` (§1.5 doc-vs-answer scoring), `audit/arena_protocol.md`
(measurement invariants), `project/audit_exposure.json` (the strata for sampling).*
