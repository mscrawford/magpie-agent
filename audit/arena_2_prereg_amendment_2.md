# Arena round 2 — pre-registration amendment 2: the ablation boundary, redrawn

**Status: PRE-DATA AMENDMENT to `arena_2_prereg.md` and amendment 1.** Registered
2026-08-26, before any answerer is dispatched and before any arena answer exists.
Decided by Mike the same day, in full form, on the evidence of the three archived
independent Stage A reviews (`arena_2_review_A_registration.md`, `_B_fair_items.md`,
`_C_build.md` — commit `743b6d0`). `review_status: unreviewed` for the amendment text
itself; the underlying findings carry the reviews as evidence.

---

## 1. The defect this amendment closes

The registered treatment (prereg §3) removed the per-module doc prose and asserted the
scaffold arm carried "zero hand-written prose." The seal implemented that as: stub
`modules/module_*.md`, `cross_module/*.md`, `core_docs/*.md`; strip `audit/`, `project/`.
**Everything else survived into the "zero prose" arm** — measured by reviews B and C:

- `reference/archive/PHASE_1_MODULES_COMPLETE_2025-10-13.json` (104 KB): a distilled copy
  of the very docs the stubbing removes, stating multiple fair-item answers verbatim.
  Killed 11 of 30 fair items on its own.
- `agent/helpers/*.md`, `agent/commands/*.md`, `reference/*.md` (~700 KB): worked examples
  and switch tables stating further answers with citations (`verifiers.md:362` states
  fair-01/18's answer more correctly than the item's own key).
- `scripts/` (37 checkers): embedded ground-truth examples.

By the admissibility checker's own token rule run against the real arm, **24 of 30 fair
items failed criterion 3** (vs 0 as originally run — the checker was pointed at the
generator's output, not the arm; review C finding C2). This is inv. 8's 1A failure mode
repeating: an undisclosed ablation remainder that attenuates `d_fair` toward an
uninterpretable null.

## 2. The redrawn boundary (registered)

**Principle: the scaffold arm carries no hand-written prose except `AGENT.md`.** The
registered treatment statement — "the marginal value of doc prose *given AGENT.md*" —
is unchanged; this amendment makes the build match it.

| surface | corpus arm | scaffold arm |
|---|---|---|
| `modules/module_*.md`, `cross_module/*.md`, `core_docs/*.md` | real | stubbed (as registered) |
| `agent/helpers/*.md`, `agent/commands/*.md`, `reference/**/*.md`, `README.md`, `CHANGELOG.md`, `modules/README.md`, any other tracked `*.md` | real | **stubbed** (same placebo template) |
| `AGENT.md` | real | real (byte-identical — the registered shared layer) |
| `scaffold/` indexes | absent | generated |
| `audit/`, `project/` | stripped | stripped (as registered) |
| **`scripts/`, `.github/`, `.claude/`** | **stripped** | **stripped** (new; tooling, not knowledge corpus — symmetric) |
| **`reference/archive/`** | **excluded** | **excluded** (new; frozen 2025 build log, off `AGENT.md`'s reading path, not corpus-as-deployed, and by construction a distillation of the removed docs — review B's independently-motivated exclusion) |
| GAMS mirror | identical | identical (as registered) |

Two asymmetries only: doc prose (the treatment) and the `scaffold/` indexes (the
replacement support). Everything else is symmetric.

**Also registered here (review C findings C1, H3):**
- The seal builds ALL scaffold products — stubs, `rolemap.json`, `module_index.md`,
  `sets_index.md` — from **archive-extracted trees at the pinned refs**, never from
  working trees. The manifest's provenance claim becomes true by construction.
- **Opaque canaries**: `BUILD_ID` carries a hash prefix only, no arm name; the
  canary→arm mapping lives in the manifest, which sits outside both arms. Pilot brief
  rule: expose the arm directory only, never its parent.

## 3. `comment_carried` stratification (registered pre-data; review B §6.4)

At least 14 fair items have their ground truth written verbatim in a GAMS comment present
in both arms' mirrors. This violates no criterion — code access is the design — but it is
the mechanism by which `pinned` cells could ceiling and trip the registered abort. Each
fair item therefore carries `comment_carried: true/false` (B's enumerated table, spot-fixed
at repair time), and the Stratum F analysis reports the two subgroups alongside the pooled
rate. A comment-carried subgroup showing no arm difference while the non-comment-carried
subgroup shows one is a finding; pooled alone would be uninterpretable.

## 4. Pseudo-replication screen for Stratum F (review B §5)

The frame-v2 logic (one item per distinct substrate) now applies to the fair stratum:
cluster A (fair-01/fair-18 — same corpus sentence, same code fact) keeps **one** item
(fair-01, revised); cluster B (fair-14/fair-24 — one equation and its sign corollary)
keeps **one** (fair-24). Cluster C (fair-02/fair-27 — shared doc bullet, distinct facts:
accounting path vs default year) keeps both, with the shared substrate recorded on both
items (the m34-14/m34-38 "complementary, not duplicate" precedent).

## 5. Consequences for the item set (executed in the same fix round)

With this boundary, review B's 19 DROP verdicts decompose: the archive/helper/reference
kills revive (their killing surfaces no longer exist in the arm); the content defects are
repaired per B §4 (fair-23's key corrected to 56/80/96; fair-15 dropped — the corpus never
states its claim; fair-03 re-scoped off "static"; precision fixes per B §4.5–4.6); the
pseudo-replication screen (§4 above) drops fair-18 and fair-14. Every surviving item is
re-verified by the repaired checker against the **sealed arm** (excluding the shared GAMS
mirror and `BUILD_ID`, which are common to both arms by design). Realized counts, class
mix, and doc split are recorded in the items file `_meta` and the round entry — including
the doc-split imbalance review A flagged (F4), which stands as a registered limitation:
`Δ(π)` combines strata with different document mixes, so a support-type reading carries a
document-mix component that this round cannot separate.

## 6. What this amendment does NOT change

Factors and arms (support × capability), the primary regime (normal), the outcome
taxonomy, stratum sizes as amended (14 trap; fair = realized count above the 15 floor),
the paired analysis and Δ(π), all power figures at the realized n (recomputed at repair
time via `arena2_power.py --n`), predictions, decision rules, the governing asymmetry
(can fire "corpus matters", cannot fire "corpus ≈ scaffold"), and the abort criterion.

## 7. Provenance

Boundary decision: Mike, 2026-08-26, choosing the full form over archive-exclusion-only,
on the three reviews' evidence. Drafted by the producing-session lineage; the reviews that
motivated it are independent and archived unedited. The pilot remains gated on: trap items
built (review A F1), the graded-outcome simulation MDE computed (A F12, restored strength),
rebuilt arms verified, and Mike's express go.
