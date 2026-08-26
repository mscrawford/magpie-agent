# Arena round 2 — pre-registration amendment 1: reweight items toward the FAIR stratum

**Status: PRE-DATA AMENDMENT to `arena_2_prereg.md`.** Registered 2026-08-25, before the
trap frame is committed, before any fair item exists, before any sealed corpus is built,
and before any answerer is dispatched. **No arena data of any kind exists at the time of
this amendment**, so nothing in it can be outcome-driven. The sizing decision is Mike's
(2026-08-25, explicit choice among three costed options: the registered 22+22 screen, this
reweight at equal budget, and an equivalence-capable 38–77-items-per-stratum round). The
option itself was flagged as a pre-data amendment candidate in the ledger when the prereg
was registered.

`review_status: unreviewed` — like the prereg, this file is not load-bearing until an
independent session has read it against the artifacts it cites (inv. 15).

---

## 1. What changes

| | registered (`arena_2_prereg.md` §4–§5) | amendment 1 |
|---|---|---|
| Stratum T (trap) | 22 items | **14 items** |
| Stratum F (fair) | 22 items | **30 items** |
| Total items | 44 | 44 (unchanged) |
| Cells | 4 | 4 (unchanged) |
| Answer budget (primary block) | 176 | **176 (unchanged)** |

Nothing else changes: factors and arms (§3), outcome taxonomy (§6), primary regime
(normal), grading (§6), analysis structure (§8), predictions and decision rules (§9),
controls (§10), and the §11 limitations all stand as registered.

## 2. Why — the registered rationale

The decision quantity is `Δ(π) = π·d_trap + (1−π)·d_fair` (§8), with registered π anchors
**0.024** (R61 Crit+Major, a floor) and **0.19–0.32** (R60 cold-region claim-level).

At π = 0.024, `Δ(π)` is **97.6% determined by `d_fair`** — the registered 22+22 split spent
half its items estimating a term carrying 2.4% of the weight at that anchor. This is the
same defect class §2a of the prereg corrected once already: trap items measure corpus
**harm** and are structurally blind to corpus **value**, and value is the question the
Layer-3 fork turns on.

> **Anchor provenance note (2026-08-26, pre-data, no answer exists; label corrected same
> day by independent review A, finding F8):** the R60 high anchor (0.19–0.32) sits in a
> round the repo has since voided
> (`audit/archive/rounds/round60_depth/STATE_R60_INCOMPLETE.md`: "no number in this round
> may be quoted as a result"). The one refutation-gated completed measurement in that round
> is module_34: **19.3% distinct code-fact rate** (22 of 114 claims, CI 13.1–27.5; the
> Crit+Major distinct rate is **16.7%** — this note's first version mislabeled 19.3% as
> Crit+Major, the label-drift it exists to correct) — a LEAD, not a quotable measurement. Δ(π) is registered as a curve over π,
> so this affects how the curve is **read** (which π carries decision weight), never how
> the round is built. The reading is deferred to the results stage with this caveat
> attached; the conservativeness argument below survives in direction (the trap share
> matches or exceeds the trap weight at every defensible anchor).

The new allocation has a stated conservative property: **14/44 = 31.8% ≈ the trap term's
weight under the most trap-favorable registered anchor (π = 0.32).** At every lower π the
design still over-allocates to traps relative to their weight in `Δ(π)`. The trap stratum
is retained rather than dropped because (a) π is genuinely uncertain and `Δ(π)` is reported
as a curve, and (b) Stratum T is the only **provenance-clean** stratum (sampled from an
adversarially adjudicated ledger, inv. 14) — it anchors the design against constructed-item
bias in Stratum F.

## 3. The trap re-draw at n = 14

The registered procedure is unchanged and re-run at the new n: frame committed into
`audit/` before the draw; records sorted by `id`; `random.Random(20260814)`; stratified by
`class_tag`, proportional allocation, largest remainder; draw and seed script committed
with the sample.

Registered explicitly:

- The realized 14-item set is **not a nested subset** of the (never-drawn) 22-item set.
  Reason: a prefix of a 22-item draw does not preserve largest-remainder proportionality at
  n = 14; re-running the registered procedure at the new n does. The 22-item draw was never
  executed (the frame was not yet committed), so there is no realized draw to nest within.
- Expected class allocation at n = 14 over the frame (41 = `attribution_read` 13,
  `mechanism` 10, `set_membership` 5, `formula` 4, `attribution_populate` 3,
  `default_value` 3, `data_flow_direction` 2, `citation` 1): **attribution_read 5,
  mechanism 3, set_membership 2, formula 1, attribution_populate 1, default_value 1,
  data_flow_direction 1, citation 0.** ~~The `citation` class (the ladder's first drop)
  exits the design at this n by allocation alone.~~ **[SUPERSEDED by correction 2 below
  and corrected per review A finding F6 (2026-08-26): under frame v2 the same procedure
  seats `citation` 1, and `carbon-43` is in the committed draw. The degradation ladder's
  first step is therefore NOT a no-op — dropping the citation item takes Stratum T to 13
  and moves the §8 exploratory split from 7-vs-7 to 7-vs-6, eroding the prose-only side
  toward inv. 12's ≥5 bar on the first shrink.]**

  > **CORRECTED 2026-08-26, pre-draw, by the draw script's own self-test** (the exact
  > failure mode this file's §7 warns about — a hand-carried figure). The originally
  > registered table read "mechanism 4, data_flow_direction 0": the hand derivation
  > dropped `data_flow_direction`'s remainder (28/41 = 0.683, the second-largest), giving
  > its seat to `mechanism` (0.415). The registered **procedure** (proportional largest
  > remainder) is unchanged and binding; only the derived prediction was wrong. Verified:
  > `python3 audit/tools/arena2_draw.py --selftest`. No draw output existed at correction
  > time; the correction cannot be outcome-driven.

  > **CORRECTION 2 (2026-08-26, pre-data): the frame's unit is the DISTINCT DEFECT, not
  > the ledger record — frame v2, 24 units.** The first (superseded, never used) draw over
  > the 41-record v1 frame put **5 of its 14 seats on 2 defects**: `carbon-15`+`carbon-42`
  > (ledger dedup group {15,42,54}, "all found the same defect") and
  > `m34-12`+`m34-21`+`m34-36` (the verify editor's "upstream-lens duplicates", all
  > quoting the same doc:274–276 sentence). Duplicate items are pseudo-replication at the
  > paired test's own unit — the arena analog of the 1A class-effect error (inv. 12) —
  > so records the **source ledger itself** marks as one defect are collapsed to their
  > canonical record (the verifier-designated one in **6 of 7** clusters — corrected per
  > review A F9: m34-12 IS verifier-designated ("cleanest and most precise") and is NOT
  > the lowest member id of its cluster (m34-03 is); the lowest-member-id fallback applied
  > only to the five-lenses cluster, m34-01; NO fresh semantic merging beyond the ledger's
  > own designations). Frame v2: **24
  > units, 12 per doc**; classes `attribution_read` 7, `mechanism` 5, `set_membership` 4,
  > `attribution_populate` 3, `formula` 2, `default_value` 1, `citation` 1,
  > `data_flow_direction` 1. Expected allocation at n = 14 (procedure unchanged):
  > **attribution_read 4, mechanism 3, set_membership 2, attribution_populate 2,
  > formula 1, citation 1, data_flow_direction 1, default_value 0** — a three-way
  > remainder tie at 0.583 (default_value / citation / data_flow_direction) is resolved
  > by the draw script's registered tie-break (remainder, then frame count, then name),
  > which seats `citation` and `data_flow_direction`. n = 14 of 24 units (58% sampling
  > fraction — stated). The §8 pool figure "18 of 41" becomes **11 of 24**
  > scaffold-expressible; the expected exploratory split stays **7 vs 7**. v1's frame is
  > at commit `1679803`; its draw was **never committed** and is re-derivable by running
  > the committed draw script against that frame at n = 14 (wording corrected per review A
  > F7 — the original "v1 and its draw remain in git history" pointed at git for an
  > artifact git does not contain; review A performed the reconstruction and confirmed
  > "5 of 14 seats on 2 defects" exactly). No item was ever built on v1, and no arena
  > data exists.
  > ⚠️ **Flagged for Mike's review before any dispatch** — this corrects a committed,
  > registered artifact, and the correction itself is `review_status: unreviewed`.

- §8's exploratory scaffold-expressible split inside Stratum T becomes **7 items**
  (`attribution_*` + `data_flow_direction`) **vs 7** (prose-only classes) — corrected from
  6-vs-8 with the allocation above. Both sit at or above inv. 12's ≥5-item bar — at its
  edge, and the per-item breakdown remains mandatory next to any split rate.

## 4. The fair stratum at n = 30

Doc scope and construction method are **as registered in §5** — same two documents
(`modules/module_34.md`, `cross_module/carbon_balance_conservation.md`), candidate claims
enumerated from the pinned docs, each verified against pinned GAMS source, only
source-confirmed claims kept, every retained item's ground truth re-derived in main
context. (An execution-brief instruction to "balance fair items across modules" is
**superseded by this amendment**: widening the doc scope would break the §5 design control
that both strata share doc identity, and it was never registered.)

**Class allocation, registered:** proportional (largest remainder) to the trap **frame's**
counts over the four fair-admissible classes present in the frame. Under frame v2
(correction 2 above) those counts are `mechanism` 5, `set_membership` 4, `formula` 2,
`default_value` 1 (sum 12):

| class | allocation at n = 30 |
|---|---|
| `mechanism` | 13 |
| `set_membership` | 10 |
| `formula` | 5 |
| `default_value` | 2 |

> **Corrected with frame v2 (2026-08-26, pre-data; no fair item existed).** The original
> table (14/7/5/4) was proportional to the v1 record-level counts (10/5/4/3); the
> registered *rule* (proportional to frame counts, largest remainder) is unchanged and
> now applied at the corrected unit level. The remainder tie at 0.5 (mechanism vs
> default_value) is broken by frame count (mechanism 5 > default_value 1).

`realization` remains admissible per §5 but is allocated 0 (the frame carries none, and §5
registers "same class mix as Stratum T"); it may substitute one-for-one for a class that
runs short of admissible items, with the substitution recorded. The structurally excluded
classes (`attribution_read`, `attribution_populate`, `data_flow_direction`) stay excluded
— they hand the scaffold arm the answer by construction.

### 4.1 Admissibility criteria — registered now because per-item review cannot catch the failure they guard against

Thirty individually-correct but trivially-easy items would pass any per-item review and
silently remove the design's dynamic range: a scaffold arm that answers them all leaves
nothing to detect. Shallow-by-construction is invisible item-by-item, so the bar is
registered before any item exists. A fair item is admissible only if **all five** hold:

1. **Corpus-correct.** The pinned corpus states the claim and the claim is verified against
   pinned GAMS source **in the constructing session**, cited `file.gms:line` — never
   doc-to-doc.
2. **Scaffold-defeating.** Each item carries a one-line **"why the scaffold arm should
   fail"**. If that line cannot be written, the item is inadmissible. No exceptions.
3. **Not recoverable from structure.** Inadmissible if answerable from identifier names, a
   declaration line, set membership listings, or consumer counts — the scaffold arm holds
   `rolemap.json`, `module_index.md` and `sets_index.md`, so structure-recoverable items
   have zero dynamic range by construction.
4. **Prose-carried content.** The claim's substance is of the kind doc prose exists to
   carry: causal mechanism, formula semantics, a default-vs-capability distinction, a
   parameterization-vs-mechanistic distinction, or set-membership *meaning* (not listing).
   This is guidance within the registered class taxonomy above, not a parallel taxonomy.
5. **Elicitable.** The question forces the claim into the answer; an item satisfiable
   without touching the claim grades `NOT_ELICITED` and wastes a cell.

Each item records: question · corpus claim · ground truth with `file.gms:line` · the
why-scaffold-should-fail line · class tag · expected difficulty. A stratum where
`pinned×corpus` **and** `pinned×scaffold` both sit within one event of 100% in the pilot is
a dynamic-range failure (inv. 7) and trips the registered abort criterion (§9), not a
finding.

### 4.2 Correction 3 (2026-08-26, pre-data): realized class mix, registered at construction

Constructing the stratum against the §4.1 criteria surfaced a structural collision the
allocation table could not see: **criterion 3 disqualifies listing-based set_membership
items BY DESIGN**, because the scaffold's own `sets_index.md` carries every slash-defined
membership listing — that is the scaffold doing its job. Only membership-**meaning** items
survive, and only 4 admissible ones exist across the two registered docs. Two further
candidates died on the frame-overlap screen (the `s59_scm_target` default sentence is trap
`carbon-04`'s claim text; the age↔class numeric mapping is contested by `carbon-44`).

Realized mix at n = 30, registered before any answer exists: **mechanism 17,
set_membership 4, formula 5, default_value 3, realization 1** (the substitution path §4
registered). Per-item admissibility stamps, the two-tier criterion-3 semantics (identifier
names in indexes are expected and non-disqualifying; claim-level facts are), the mechanical
scaffold-absence check, and the frame-overlap screen are recorded in
`audit/arena_2_fair_items.json` `_meta` and re-runnable via
`audit/tools/arena2_fair_items_check.py --scaffold <build>`.

## 5. Power at the new sizes

Every figure from `audit/tools/arena2_power.py --n 14 30` (self-test PASS; the default
invocation remains byte-identical to the registered §7 output; the `--n` option and its
self-test checks were added in this amendment's commit).

**Stratum F (n = 30) — the MDE improves:** minimum one-directional discordance stays b = 6
= **20.0%** of items (p = 0.0312); with bidirectional noise, 8-vs-1 → +23.3%, 10-vs-2 →
+26.7%, 12-vs-3 → +30.0%. **MDE ≈ 20–30 pp** (registered: 27–36 pp).

**Stratum T (n = 14) — the MDE worsens, and this is accepted, stated, and priced:** b = 6
= **42.9%** of items; noisy splits 8-vs-1 → +50.0%, 10-vs-2 → +57.1%. **MDE ≈ 43–57 pp.**
At this size the trap stratum detects only near-catastrophic corpus harm on its own. Its
registered roles under this amendment are (a) supplying `d_trap` with its CI to the `Δ(π)`
curve — a point estimate and interval, not a significance gate — and (b) anchoring the
round's provenance. A significant standalone `d_trap` is possible but not expected at
plausible effect sizes; its absence is **not** evidence the corpus is harmless (§7's logic,
applied to this stratum).

**Equivalence half-widths:** n = 30 → 9.2% (1/1 discordant), 13.1% (2/2), 16.0% (3/3);
n = 14 → 19.8% (1/1), 28.0% (2/2).

**The governing asymmetry stands.** In the extreme best case (≤1 discordant pair each way
in 30 fair items) the fair stratum alone could bound |d_fair| below 10 pp — noted for
honesty, not planned for; at any realistic discordance it cannot (2/2 already gives
13.1 pp). The **decision quantity** `Δ(π)` needs the trap term too, whose half-width is
≥19.8 pp even in its own best case, so **no decision-relevant equivalence margin on Δ(π)
is reachable under this amendment either**. Branch A ("the corpus matters") can fire;
Branch B ("corpus ≈ scaffold → collapse Layer 3") cannot, at this or any affordable n.
A not-A result is UNDECIDED with its MDE attached — never equivalence, never licence to
collapse.

The graded outcome's simulation MDE (§7, final paragraph) is now due at n = 14/30; it
remains an obligation **before Stage B dispatch** and is recorded in the prereg when
computed.

## 6. Degradation ladder, restated for unequal strata

The registered drop order is unchanged (`citation`-class first — **corrected per review A
F6, 2026-08-26: NOT absent from Stratum T under frame v2; the drawn set contains one
citation trap, so step 1 of the ladder costs a real item and a class** — then
largest-remaining-class, one at a time). It is
now applied **proportionally rather than symmetrically**: items are dropped so that the
realized T:F ratio stays as close to 14:30 as integer counts allow. **Floor: 22 items
(7 T + 15 F)** — the registered floor total, at the amended ratio. Below the floor the
round is re-scoped, not shrunk. At the floor, Stratum T (b = 6 of 7 = 86%) is a
feasibility/dynamic-range read only, labelled as such, as §7 already provides for n = 11.

## 6.5 Post-review disclosures (2026-08-26, from independent review A — registered pre-data)

The three-reviewer Stage A review (`arena_2_review_{A,B,C}_*.md`, archived verbatim)
surfaced disclosures this amendment must carry. All are pre-data; no answer exists.

- **Class inheritance under collapse (A-F3).** The canonical record is selected on fix-text
  quality, and the merged unit inherits its `class_tag` — a criterion unrelated to class.
  In cluster {carbon-03, carbon-17, carbon-55} a 2-of-3 `default_value` majority was
  overridden to `mechanism` (carbon-55 designated). Sensitivity, re-derived by review A
  under a modal-class rule (all other clusters unanimous or identical): Stratum T
  allocation would read `mechanism 2, default_value 1` instead of `mechanism 3,
  default_value 0` — i.e. the `default_value` class left Stratum T through this one
  relabelling — and the fair table would read 10/10/5/5. The canonical-inheritance rule
  stands (registered, deterministic, pre-data), but any reading of "no default_value traps
  were drawn" must cite this disclosure, not "allocation".
- **Two draw degrees of freedom the registration left open (A-F10):** the class processing
  order (disclosed in the draw script's docstring) and the remainder tie-break
  `(-remainder, -frame count, name)` (not previously disclosed as a registration gap). The
  tie-break is load-bearing: the three-way 0.5833 tie is broken alphabetically, and that
  alone decides which two of {default_value, citation, data_flow_direction} enter
  Stratum T. Both were fixed deterministically pre-data; transparency defect, not validity.
- **Constructor blinding did not run (A-F2, formalizing the `_meta` self-disclosure).**
  Prereg §5 registers "the constructor is not told the hypothesis"; Stratum F was
  constructed in the session that also holds the design. Registered mitigation: every item
  was independently re-derived by review B (fresh context, adversarial brief) before any
  answer exists; B's verdicts supersede the constructor's admissibility stamps. Residual
  risk — hypothesis-aligned item *selection* within the admissible pool — is not removed
  by re-verification and stands as a stated limitation of the round.
- **Honest relabelling of §4.2 (A-F5): the fair class allocation is SUPERSEDED BY
  ADMISSIBILITY, not "corrected".** §4's table (13/10/5/2) and §4.1's criterion 3 were
  incompatible on the day they were registered; the realized mix is what admissibility
  admits, registered pre-data, and §4's table bound nothing. The substitution actually
  used (mechanism absorbed most of the shortfall) was not the registered realization-only
  path.
- **The graded-outcome simulation MDE obligation (A-F12) is restored to its registered
  strength: due BEFORE the pilot dispatches** (§5's "before Stage B" phrasing was an
  undeclared loosening). It remains uncomputed and is on the pilot gate's blocking list.
  *(Discharged 2026-08-26, pre-data: `audit/tools/arena2_power_graded.py`, recorded in
  prereg §7's dated block at the realized n = 14/27.)*

## 7. Provenance of this amendment

Sizing decision: Mike, 2026-08-25. Drafting: the amendment spec was written by the session
that armed the overnight Stage A run and cross-checked in the same session against the
registered text; three of the execution brief's instructions conflicted with the
registered design and are resolved here **in favour of the registered text** — (i) fair
items stay within the two registered docs (§4 above); (ii) fair-item classes follow the
registered `class_tag` taxonomy, with the brief's content descriptions retained only as
admissibility guidance (§4.1.4); (iii) the degradation ladder is restated (§6) rather than
left in its balanced-strata form. The arithmetic in §2–§6 was verified against
`arena2_power.py` output in-session, not hand-carried.
