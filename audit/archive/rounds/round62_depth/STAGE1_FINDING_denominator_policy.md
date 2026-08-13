# Round 62 stage 1 — HALTED. The denominator is policy-dependent, and the policy is unspecified.

**Stage 1 was designed so a problem surfaces before the ~76-point Audit window. It did.**

## What stage 1 produced

| doc | lines | claims | claims/line | outcome |
|---|---|---|---|---|
| `module_16` | 758 | **213** | 0.281 | clean (`tool_use` stops only) |
| `module_17` | 1032 | **108** | 0.105 | clean (`tool_use` stops only) |
| `module_38` | 666 | — | — | **FAILED: 64,000 output-token ceiling** |

`module_38`'s enumerate agent hit `stop_reason: max_tokens` twice and then died with
*"API Error: Claude's response exceeded the 64000 output token maximum."* This is a
reproducible instrument limit, not a transient. `agent(...).catch(() => null)` swallowed it, the
`parallel()` barrier resolved with a **null ledger**, and the workflow proceeded into the Audit
phase regardless — 8+ Opus lens agents launched against a doc with **no denominator**. Downstream
that yields `total_checkable: 0` and findings computed against a zero denominator. The vacuity
guard covers an empty DOC LIST; it does not cover a null LEDGER.

## The finding that matters more

**The two successful ledgers used opposite counting policies, and the prompt specifies neither.**

- `module_16`: *"Near-duplicate claims in structurally distinct sections … counted **separately**
  as independently-checkable."*
- `module_17`: *"**Heavy dedup applied**: doc restates same facts 3-8x across sections
  (fish=0 ~8x, M38/M71 citations 4x each) — counted **once per distinct fact**."*

Neither truncated. 108 vs 213 is not sampling noise; it is **two different units of measurement**.

**R61 did the same thing, across three docs and two runs of one doc:**

| doc | n | policy (enumerator's own notes) |
|---|---|---|
| `module_21` | 371 | "counts each distinct assertion **occurrence**, incl. cross-section restatements … repeat 3-5x, **each counted**" |
| `module_35` | 290 | "verbatim restatements … **deduped** to one count at most-specific occurrence" |
| `module_59` (1st) | 272 | "near-verbatim repeats … counted **once**; doc-flagged double-statements counted **twice**" |
| `module_59` (2nd) | 221 | "restatements counted **separately** when adding new citations/specifics" + **excluded sections 11,13,15,16** |

Two axes vary per agent, both unspecified by `enumeratePrompt()`: **(a)** whether a restated fact
counts once or per occurrence, and **(b)** which doc regions are in scope at all. The 19%
`module_59` swing is now explained — it is mostly (b), a scope exclusion, not sampling.

## Why this challenges R61's headline — stated carefully

R61's per-doc Critical+Major rates, with each doc's counting policy attached:

| doc | rate | denominator policy | arm |
|---|---|---|---|
| `module_21` | 5/371 = **1.35%** | occurrence-counted → denominator INFLATED → rate DEFLATED | refuted |
| `module_35` | 6/290 = **2.07%** | fact-deduped | refuted |
| `module_59` | 10/221 = **4.52%** | scope-EXCLUDED → denominator SHRUNK → rate INFLATED | never-refuted |

**The confound runs in the same direction as the finding.** The doc that produced the low rate
used the policy that inflates denominators; the doc that produced the high rate used the policy
that shrinks them. This does **not** show the exposure finding is false. It shows the finding was
**not controlled for denominator policy and cannot now be cleared post hoc**.

*Illustrative only, NOT a measurement:* had `module_21` been fact-counted and `module_59` scored
on its own 272-claim enumeration, the gap would move from 1.35% vs 4.52% (3.3x) toward roughly
2% vs 3.7% (~1.85x). The direction of the effect likely survives; the Fisher p = 0.022 would not
obviously survive. **No conclusion is drawn from that reconstruction** — it is arithmetic on
hypothetical denominators, offered to size the risk, not to restate the result.

## Consequence, and why stage 1 stopped here

Spending the Audit window now would buy Critical+Major counts measured against denominators we
already know are policy-dependent and mutually incomparable. The pre-registration froze the
instrument **to preserve comparability with R55/R58/R60/R61** — but that comparability was
already illusory, because those rounds never fixed the counting unit either. The cost of
changing the instrument is therefore much lower than it appeared, and the cost of not changing
it is another round of uninterpretable denominators.

**Recommended, NOT done unilaterally** (it changes the measured quantity, which is Mike's call):

1. **Specify the counting unit in `enumeratePrompt()`** — one entry per DISTINCT CODE FACT,
   with restatements pooled and their sites listed. This matches the unit R61's own synthesizer
   had to reconstruct post hoc for the numerator (136 rows → 69 defects), so it makes numerator
   and denominator share a unit for the first time.
2. **Specify scope explicitly** — which section classes are in or out (prescriptive/testing/
   advisory sections drove the `module_59` swing).
3. **Fix the null-ledger hole** — a doc whose enumerate returns null must ABORT that doc, not
   proceed to Audit with denominator 0.
4. **Handle the 64k ceiling** — a fact-counted ledger is far smaller than an occurrence-counted
   one, so (1) may resolve `module_38` on its own; if not, the enumerator needs chunking.

Retro-fitting (1)+(2) to R61's raw artifacts is possible — its per-doc claim ledgers were
returned in full — so R61 could be re-scored on a common unit **without re-running any Opus
agent**. That is the cheapest way to find out whether the exposure finding survives.

## Status

`review_status: unreviewed`. Two ledgers exist and are NOT comparable to each other. **No rate
may be computed from them.** The round is paused at stage 1 pending the instrument decision.
