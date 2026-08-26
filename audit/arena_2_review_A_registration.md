# Arena round 2 — independent review A: registration and statistics

**Reviewer posture: refutation.** Every claim below was treated as guilty until re-derived. I
share no conversational context with the sessions that wrote `audit/arena_2_prereg.md`,
`audit/arena_2_prereg_amendment_1.md`, or any Stage A artifact. Scope: the registration and
statistics layer (prereg + amendment + frame + draw + fair items + rounds entry). I did not
review scaffold-generator internals, grading machinery, or Stage B/C plumbing beyond what the
registration asserts about them.

**Method note.** Where a producing artifact reports on a source (the frame's `dedup` fields
reporting what the R60 verifier said), I went to the source itself
(`audit/archive/rounds/round60_depth/verify__*.md`) rather than accepting the frame's
self-report. That is what separates "the frame is internally consistent" from "the frame is
faithful", and it changed one of my verdicts in each direction.

**Reproducibility of this review.** Every command below runs from the agent-tree root.
The scaffold I built for the criterion-3 check went to a scratch directory outside the repo.
I modified no repository file except this one.

---

## 1. Verdict table

### 1.1 Power and statistics (amendment §5, prereg §7)

| # | Claim | Verdict | Evidence I personally derived |
|---|---|---|---|
| P1 | `arena2_power.py --selftest` green | **CONFIRMED** | `selftest: PASS (0 failure(s))` |
| P2 | `arena2_draw.py --selftest` green | **CONFIRMED** | `selftest: PASS (0 failure(s))` |
| P3 | n=30 MDE ≈ 20–30 pp | **CONFIRMED** | Script: b=6→20.0%, 8v1→+23.3%, 10v2→+26.7%, 12v3→+30.0%. Hand (exact binomial, two-sided McNemar): b=6,c=0 → 2·(1/2⁶)=0.03125; 8v1 → 2·(10/512)=0.0391, net 7/30=23.3%; 10v2 → 2·(79/4096)=0.0386, net 8/30=26.7%; 12v3 → 2·(576/32768)=0.0352, net 9/30=30.0%. All match. |
| P4 | n=14 MDE ≈ 43–57 pp | **CONFIRMED** | Script: b=6→42.9%, 8v1→+50.0%, 10v2→+57.1%. Hand: 6/14=42.86%, 7/14=50.0%, 8/14=57.14%. Match. |
| P5 | Equivalence half-widths 9.2/13.1/16.0 (n=30), 19.8/28.0 (n=14) | **CONFIRMED** | Script reproduces. Hand (Wald SE on the paired difference, SE=√(b+c−(b−c)²/n)/n, ×1.96): n=30 → √2/30·1.96=9.24%, 2/30·1.96=13.07%, √6/30·1.96=16.00%; n=14 → √2/14·1.96=19.80%, 2/14·1.96=28.00%. Match. |
| P6 | Prereg §7's own figures (22 items: 12.6/17.8 pp; 27.3%; 31.8/36.4; 9v2 p=.065; 7v1 p=.070; 38–77 items for a 10 pp margin; floor 11 → 55%) | **CONFIRMED** | Default invocation reproduces every one. Hand: √2/22·1.96=12.60%; 2/22·1.96=17.82%; 6/22=27.3%; 7/22=31.8%; 8/22=36.4%; 9v2 → 2·(67/2048)=0.0654; 7v1 → 2·(9/256)=0.0703; 6/11=54.5%. |
| P7 | "the default invocation remains byte-identical to the registered §7 output" | **CONFIRMED** | `git show 470cadd:audit/tools/arena2_power.py` run vs current: `diff` → IDENTICAL. The v0 script rejects `--n`, so the option is genuinely additive. |
| P8 | §2 weight arithmetic: 97.6% of Δ(π) from d_fair at π=0.024; 14/44 = 31.8% ≈ π=0.32 | **CONFIRMED** | 1−0.024 = 0.976. 14/44 = 0.31818. |
| P9 | "the trap share matches or exceeds the trap weight at every defensible anchor" | **CONFIRMED** | Requires π ≤ 0.318. The strongest available anchor is module_34's 19.3%, CI upper 27.5% (`STATE_R60_INCOMPLETE.md:91`) — below 31.8%. Direction survives. |

### 1.2 Allocation arithmetic (amendment §3, §4)

| # | Claim | Verdict | Evidence |
|---|---|---|---|
| A1 | Correction 1: the v1 hand table was wrong; correct v1 table is `attribution_read 5, mechanism 3, set_membership 2, formula 1, attribution_populate 1, default_value 1, data_flow_direction 1, citation 0` | **CONFIRMED** | Hand, quotas ×14/41: 4.439/3.415/1.707/1.366/1.024/1.024/0.683/0.341. Floors sum 11, short 3. Top-3 remainders: set_membership .707, **data_flow_direction .683**, attribution_read .439. `mechanism` (.415) ranks 4th and does not seat — exactly the dropped remainder the correction describes. |
| A2 | Correction 2: v2 table `attribution_read 4, mechanism 3, set_membership 2, attribution_populate 2, formula 1, citation 1, data_flow_direction 1, default_value 0`, with a 3-way tie at 0.583 | **CONFIRMED** | Hand, quotas ×14/24: 4.083/2.917/2.333/1.750/1.167/0.583/0.583/0.583. Floors sum 10, short 4. Seats: mechanism (.917), attribution_populate (.750), then 2 of the 3-way tie at .583 — all frame-count 1, so alphabetical: `citation`, `data_flow_direction`. `default_value` gets 0. Sums to 14. |
| A3 | Fair table at n=30 = 13/10/5/2, tie at 0.5 broken by frame count | **CONFIRMED** | Hand, counts 5/4/2/1 (sum 12), quotas ×2.5: 12.5/10.0/5.0/2.5. Floors 29, short 1. Tie mechanism .5 vs default_value .5 → frame count 5>1 → mechanism → 13. Sums to 30. |
| A4 | The superseded fair table was 14/7/5/4 (proportional to v1 counts 10/5/4/3) | **CONFIRMED** | Hand, quotas ×30/22: 13.636/6.818/5.455/4.091. Floors 28, short 2 → set_membership (.818), mechanism (.636) → 14/7/5/4. The amendment's account of what it superseded is accurate. |
| A5 | Frame v2 = 24 units, 12 per doc, classes 7/5/4/3/2/1/1/1 | **CONFIRMED** | Recomputed from the 24 records: attribution_read 7, mechanism 5, set_membership 4, attribution_populate 3, formula 2, default_value 1, citation 1, data_flow_direction 1 = 24. by_doc 12/12. 41 − 17 collapsed-away + 0 = 24 ✓. |
| A6 | "11 of 24" scaffold-expressible; drawn split "7 vs 7" | **CONFIRMED** | v2: 7+3+1 = 11 of 24. v1: 13+3+2 = 18 of 41 (prereg §8's figure also confirmed). Drawn: attribution_read 4 + attribution_populate 2 + data_flow_direction 1 = 7; mechanism 3 + set_membership 2 + formula 1 + citation 1 = 7. |
| A7 | Floor "22 = 7 T + 15 F" preserves the 14:30 ratio | **CONFIRMED** | 7+15 = 22; 7:15 = 14:30 exactly. |

### 1.3 The frame-unit correction (7 clusters, `arena_2_trap_frame.json`)

Checked against the **source verifier documents**, not the frame's `dedup` self-report.

| # | Cluster (canonical ← members) | Licensed? | Canonical rule followed? | Source evidence |
|---|---|---|---|---|
| C1 | carbon-15 ← {15, 42, 54} | **YES** | YES — verifier-designated | `verify__carbon_balance_conservation.md:336` enumerates `:15/:42/:54 are one (calibrated readers)`; record dedup carries `'Apply bug :15's fix text'` |
| C2 | carbon-19 ← {02, 19} | **YES** | YES — verifier-designated | Same line: `:2/:19 are one (growth table)`; verifier prefers `:19`'s hedged phrasing |
| C3 | carbon-21 ← {21, 31} | **YES** | YES — verifier-designated | Same line: `:21/:31 are one`; and `:271` — "The two bugs are the same finding; :21 has the better fix text" |
| C4 | carbon-55 ← {03, 17, 55} | **YES** | YES — verifier-designated | Same line: `:3/:17/:55 are one (fire)`; `':55 has the fullest fix text'` |
| C5 | carbon-56 ← {01, 16, 30, 56} | **YES** | YES — verifier-designated | Same line: `:1/:16/:30/:56 are one defect (primforest static)`; `':56 has the most complete evidence'` |
| C6 | m34-01 ← {01, 09, 19, 28, 34} | **YES** | YES — no designated best → lowest member id | `verify__module_34.md:369` (Note for the doc editor): "Bugs 34:1 / 34:9 / 34:19 / 34:24 / 34:30 are five lenses on one defect". All five frame records self-carry that designation. Verifier names a *worst* (`:19`, "highest-risk fix text"), never a best. m34-01 is the lowest id. |
| C7 | m34-12 ← {03, 12, 21, 30, 36} | **YES** (I initially suspected over-collapse; reversed on evidence) | **Executed correctly, but mis-described** — see F9 | The verifier's "four upstream-lens duplicates" are verify ids **34:3, 34:12, 34:26, 34:32**, each of which states the `:276 "None"` headline defect is real (`:126–127`, `:168`, `:230–233`, `:259–260`). The frame maps 5 raw records onto those 4 verify ids because one of {m34-03, m34-21} is an unmatched raw duplicate on the identical `:274–276` sentence. Collapsing all 5 is licensed by the ledger's own topic designation. |
| C8 | **No collapse is unlicensed**; no ledger-marked group was missed | **CONFIRMED** | `verify__carbon...:336` names exactly 5 carbon groups — all 5 collapsed. `verify__module_34.md` names exactly 2 m34 clusters — both collapsed. Both explicit **non**-merge rulings are respected: `:291` ("34:34 … Complementary to 34:14 rather than a pure duplicate") and `:136` ("it is not the same defect") — m34-14/m34-38 and m34-09's `:59` sub-claim remain separate. |
| C9 | Frame arithmetic reconciles to the ledger | **CONFIRMED with an undocumented divergence** — see F11 | m34: 19 adjudicated ids − 4 (5-lens) − 3 (upstream) = 12 units = frame's 12 ✓. carbon: 21 records, 14 in the 5 enumerated groups → 7 singletons + 5 = 12 = frame's 12 ✓. But the verifier's own headline at `:336` says "**thirteen** distinct defects" — inconsistent with its own enumeration. The frame is right and the ledger's headline is wrong; the frame does not say so. |

### 1.4 The draw (`arena_2_trap_draw.json`)

| # | Claim | Verdict | Evidence |
|---|---|---|---|
| D1 | The committed draw is what the registered procedure produces | **CONFIRMED** | Imported `arena2_draw.draw()` and compared without writing: `drawn_ids` match, `allocation` matches, and full `drawn` record list compares equal (`res['drawn'] == committed['drawn']` → True). |
| D2 | Determinism + negative control (seed 1 differs) + no unit overlap | **CONFIRMED** | Exercised by `--selftest`, which passes; the unit-overlap assertion is a real check over `unit_members`. |
| D3 | Relocation: "14/14 found" by content grep | **CONFIRMED** | I re-grepped all 14 needles myself with `grep -icF` against the two docs: 14/14 present, 0 mismatches. carbon-15's "present at TWO sites" note is correct — the block is byte-identical at `cross_module/carbon_balance_conservation.md:182` and `:481`. |
| D4 | Pinned docs "byte-identical to tag `pre-fix-2026-08`" | **CONFIRMED** | Blob SHAs identical at HEAD and tag for both docs (`68d00b4d…`, `b5393adc…`); worktree clean for both; line counts 610 + 1009 match the relocation block's stated positive control. |
| D5 | Tag `pre-fix-2026-08` exists and pins the corpus arm | **CONFIRMED** | `git tag -l` lists it; manifest `tag_sha` = `470cadd…` = the prereg registration commit. Prereg §3's "it does not exist yet — verified 2026-08-14" is therefore consistent with a tag created afterwards at that commit. |
| D6 | Frame counts quoted in prereg §5 (41 records; 20 m34 / 21 carbon; 27 UPHELD / 14 CORRECTED; class counts) | **CONFIRMED** | From the v1 frame: 41 records, by_doc 21/20, severity Critical 9 + Major 32 = 41, verdicts UPHELD 27 / CORRECTED 13 + "CORRECTED (tentative)" 1 = 14, class counts 13/10/5/4/3/3/2/1. All match. |

### 1.5 Pre-data story (git evidence)

| # | Claim | Verdict | Evidence |
|---|---|---|---|
| G1 | prereg → amendment → frame v1 **before any draw** → corrections → frame v2 **before the v2 draw output** | **CONFIRMED** | `470cadd 2026-08-14` prereg · `aaec230 2026-08-25 22:06` amendment · `1679803 2026-08-26 00:05` frame v1 — `--stat` shows **one file only**, no draw script and no draw output · `c72fd81 00:12` frame v2 + `arena2_draw.py` (first appearance) + doc updates · `562f189 00:15` draw output (first appearance) · `89ae881 00:34` fair items · `91e3bd6 00:37` seal · `8567779 00:39` rounds entry. No draw artifact precedes a frame commit at any point. |
| G2 | "No arena data of any kind exists" / no answer exists | **CONFIRMED** (as far as the repo can show) | `results: null` in the round entry; no answers/grading artifacts anywhere under `audit/`; no trap items file. Nothing in the history contradicts it. |
| G3 | Correction 2's factual claim: the v1 draw put "5 of its 14 seats on 2 defects" (`carbon-15`+`carbon-42`; `m34-12`+`m34-21`+`m34-36`) | **CONFIRMED — independently reproduced** | I ran the registered procedure over the v1 frame recovered from `1679803`. Allocation reproduces A1's corrected table; drawn ids = `carbon-01, carbon-02, carbon-03, carbon-15, carbon-42, m34-02, m34-10, m34-12, m34-14, m34-19, m34-21, m34-29, m34-36, m34-37`. `carbon-15`+`carbon-42` (group {15,42,54}) and `m34-12`+`m34-21`+`m34-36` (upstream cluster) = 5 seats, 2 defects. Exactly as described. |
| G4 | "v1 and its draw remain in git history" | **REFUTED** — see F7 | The v1 **frame** is in git. The v1 **draw** never was: `arena_2_trap_draw.json` first appears at `562f189` (the v2 draw), and `arena2_draw.py` first appears at `c72fd81`. Nothing in git holds the v1 draw. (It is *reconstructible* — I reconstructed it — but that is not what the sentence claims.) |
| G5 | Anchor note: R60 voided, "no number in this round may be quoted as a result" | **CONFIRMED** | `STATE_R60_INCOMPLETE.md:4–5`, verbatim (bolded, sentence-initial capital). |
| G6 | Anchor note: module_34 is the one refutation-gated completed measurement in R60 | **CONFIRMED** | `STATE_R60_INCOMPLETE.md:26` ("5/5 + REFUTED"), `:83–94`, `:29–32`. |
| G7 | Anchor note: "**19.3% Crit+Major** after refutation, CI 13.1–27.5" | **REFUTED on the label** — see F8 | `STATE_R60_INCOMPLETE.md:91` labels 19.3% (CI 13.1–27.5) as `distinct (code-fact)` — 22 of 114 claims. `:92` gives `Critical 6 Major 13` = 19 of those 22. The Crit+Major distinct rate is 19/114 = **16.7%**, not 19.3%. The CI belongs to the 19.3% figure. |
| G8 | Anchor note: "flagged 2026-08-22" | **UNVERIFIABLE** | No commit exists in the repo between 2026-08-20 and 2026-08-24, and the only occurrence of the string `2026-08-22` anywhere under `audit/` is the amendment itself. If the flag lives in an out-of-repo ledger, the note is uncheckable as written (Rule 4). |
| G9 | Protocol invariants 12, 14, 15 say what the prereg cites them as saying; inv. 15 is "proposed, adoption open" | **CONFIRMED** | `arena_protocol.md:87` (level of variation), `:108` (independent-instruments provenance), `:117` — inv. 15 is explicitly *"(PROPOSED 2026-08-03, not yet adopted)"*, which the prereg §12 reports accurately. |

### 1.6 Fair stratum (`arena_2_fair_items.json`, amendment §4)

| # | Claim | Verdict | Evidence |
|---|---|---|---|
| S1 | n=30, unique ids, every item carries ground truth + `why_scaffold_should_fail` | **CONFIRMED** | 30 items; 0 missing `why_scaffold_should_fail`; 0 missing `ground_truth`; **30/30** ground truths contain a `file.gms:line` citation (regex-checked). |
| S2 | `arena2_fair_items_check.py` structural check passes | **CONFIRMED** | `check (structural only): PASS (0 failure(s))` |
| S3 | Criterion-3 (scaffold-absence) stamps are real and re-runnable | **CONFIRMED — re-derived** | I built a scaffold myself (`arena2_scaffold.py --out <scratch> --corpus-root . --gams-root ..`; `built: {'stubs': 74, 'modules_indexed': 46, 'sets_indexed': 345}`) and ran `arena2_fair_items_check.py --scaffold <scratch>` → `check (structural + criterion-3): PASS (0 failure(s))`. |
| S4 | Scaffold generator self-test green | **CONFIRMED** | `arena2_scaffold.py --self-test` → `selftest: PASS (0 failure(s))`. (Note: the flag is `--self-test`; the rounds entry's phrasing "self-test" is fine, but `--selftest` errors.) |
| S5 | Ground truths are genuinely derived from pinned GAMS source | **CONFIRMED on a 4-item spot check** | Parent HEAD `2c02843ec`, as the items file states. `fair-27`: `s58_fix_peatland … / 2020 /` at `modules/58_peatland/v2/input.gms:15`, `config/default.cfg:1931` (`def = 2020`), gate at `presolve.gms:9` — all exact. `fair-28`: `$setglobal c59_irrigation_scenario on` at `modules/59_som/cellpool_jan23/input.gms:61`, `$if … "off" … = 1` at `:70`, `config/default.cfg:1956` — exact. `fair-29`: `s34_urban_deviation_cost … / 1e+06 /` at `modules/34_urban/exo_nov21/input.gms:12-14`, and `grep -c` in `config/default.cfg` → **0**, confirming the "not a config switch" half. `fair-30`: `static/` contains no `preloop.gms` and no `equations.gms` (`ls`), `vm_land.fx(j,"urban") = pcm_land(j,"urban")` at `static/presolve.gms:9`, `vm_cost_urban.fx(j) = 0` at `:14`, `pcm_land(j,land) = pm_land_start(j,land)` at `modules/10_land/landmatrix_dec18/start.gms:11`. |
| S6 | Realized class mix 17/4/5/3/1 | **CONFIRMED as recorded, but it is not the registered allocation** — see F5 | Recount: mechanism 17, set_membership 4, formula 5, default_value 3, realization 1 = 30. Registered was 13/10/5/2. |
| S7 | Registered blindness control "the constructor is not told the hypothesis" (prereg §5) | **REFUTED — control did not run** (self-disclosed) | `arena_2_fair_items.json` `_meta.review_note`: "Constructor = the session that also holds the design … the 'constructor not told the hypothesis' clause **could not be honoured**". |

### 1.7 Cross-artifact consistency

| # | Pair | Verdict |
|---|---|---|
| X1 | rounds entry ↔ amendment on sizes (14/30/4/1/176), floor (22 = 7+15), corrections 1–3, artifact paths | **CONFIRMED** — all agree; every listed artifact path exists |
| X2 | rounds entry byte counts ("2.46 MB vs 15.7 KB") ↔ manifest (`bytes_doc_layer` 2,456,872 / 15,675) | **CONFIRMED** — 2.457 MB and 15.7 KB |
| X3 | Sealed-manifest tree hashes, file counts, "identical 715-file GAMS mirrors" | **UNVERIFIABLE** — the arms are built outside the work tree (inv. 1) and are not present to hash. Internally self-consistent only (`mirror_files` 715 in both arms). The manifest's own instruction ("verify tree_hash instead of trusting a surviving copy") is the right posture; a Stage B session must actually do it. |
| X4 | Prereg's amendment-pointer blocks (§4, §5, §7, §8) ↔ amendment | **CONFIRMED** — each superseded figure carries an adjacent pointer block; no orphaned figure found |
| X5 | Amendment §3/§6 on the `citation` class ↔ frame v2 + committed draw | **CONTRADICTED** — see F6 |
| X6 | Frame `_meta.collapse_rule` ↔ what the collapse actually did | **CONTRADICTED** — see F9 |
| X7 | Fair-stratum doc split ↔ trap/frame doc splits | **CONTRADICTED in spirit** — see F4. F is 22 carbon / 8 m34; T is 6/8; frame v2 is 12/12. Unregistered and unrecorded as a deviation. |

---

## 2. Findings, ranked by severity

### F1 — BLOCKING. Stratum T items do not exist. The item set is 30 of 44.
There is no trap-items artifact anywhere under `audit/` (`ls` + repo-wide grep for `trap_items`
→ nothing). What exists is the **draw** (14 units selected) and a **presence** check. The
prereg §5 requires each sampled trap to be "re-located by content, re-verified present in the
pinned corpus, **and its ground truth re-derived by hand against pinned GAMS source before
use**"; the relocation block itself defers that ("Full claim-level re-verification +
ground-truth re-derivation … happens at item construction, before use"), and the frame's
`not_reverified` field confirms the ledger's findings were never re-checked against current
code. Half the design's provenance-clean stratum is unbuilt.
*Failure scenario:* a pilot dispatches on 30 fair items and 14 question stubs, and the trap
arm either silently drops or is improvised at dispatch time — the exact "authored by the
hypothesis framer" defect inv. 14 and the sampled-not-authored rule exist to prevent.

### F2 — HIGH. The registered blindness control on Stratum F did not run, and F carries the decision.
Prereg §5 registers: "the constructor is **not told the hypothesis**." The items file records
that this could not be honoured — the constructor is the session holding the design. Stratum F
is 30 of 44 items (68%) and, at the low π anchor, **97.6% of the decision quantity Δ(π)**. Each
item additionally carries a `why_scaffold_should_fail` line authored by that same session, which
is a direct channel from hypothesis to item selection. The disclosure is honest and sits in the
right place, but it is buried in `_meta.review_note` and is *not* surfaced in the amendment, the
prereg, or the rounds entry's review note.
*Failure scenario:* `d_fair > 0` is reported as evidence the corpus carries value, when the items
were chosen by someone who knew that was the wanted answer — unfalsifiable after the fact.
*Cheapest fix:* have an independent session re-derive each item's ground truth **and**
independently re-rate its `why_scaffold_should_fail` line before dispatch (the prereg already
demands the first half).

### F3 — MODERATE-HIGH. Canonical selection silently re-labels a merged unit's class, and that relabelling decides both allocation tables.
The canonical record is chosen on **fix-text quality**, a criterion with no relation to
`class_tag` — yet the unit inherits the canonical's class. In cluster C4 the members are
carbon-03 (`default_value`), carbon-17 (`default_value`), carbon-55 (`mechanism`): a 2-of-3
majority for `default_value`, overridden to `mechanism` because `:55` had "the fullest fix text".
The verifier's own name for the defect is "fire/disturbance is not active in a **default run**".
I recomputed both tables under a modal-class rule (all other clusters are unanimous or resolve
identically):

- Trap n=14 becomes `mechanism 2, default_value 1` instead of `mechanism 3, default_value 0` —
  i.e. the entire `default_value` class exits Stratum T *because of this one relabelling*.
- Fair n=30 becomes `10/10/5/5` instead of `13/10/5/2`.

Nothing discloses that collapsing changes class tags. Both choices are pre-data, so this is not
p-hacking; it is an undisclosed researcher degree of freedom with a large, demonstrated effect on
composition.
*Failure scenario:* the round reports "no `default_value` traps were drawn — allocation" when in
fact a fix-text-quality tie-break removed the class.

### F4 — MODERATE. The fair stratum's document split is unregistered and badly imbalanced against the trap stratum.
Stratum F: 22 `cross_module/carbon_balance_conservation.md` / 8 `modules/module_34.md` (73/27).
Stratum T: 6 / 8 (43/57). Frame v2: 12 / 12. Δ(π) = π·d_trap + (1−π)·d_fair therefore combines
two differences estimated over materially different document mixes (the docs also differ in kind
— cross-module vs module — and in size, 1009 vs 610 lines). Prereg §5 registers doc *identity*
between strata as a design control but never a doc *balance*; the items file's `deviation_note`
records only the class deviation, not this one.
*Failure scenario:* `d_fair − d_trap` is read as a support-type effect when part of it is a
document effect.
*Cheapest fix:* re-balance F toward 14–15 per doc, or register the imbalance as a stated
limitation in §11 before dispatch.

### F5 — MODERATE. The fair class allocation was effectively abandoned, and the substitution actually used was not the registered one.
Registered 13/10/5/2; realized 17/4/5/3/1. Only `formula` (5) matches. §4 registers exactly one
substitution path — `realization` may substitute one-for-one — but the 6-item `set_membership`
shortfall was absorbed by `mechanism` (+4), `default_value` (+1) and `realization` (+1). Nothing
registers `mechanism` as a substitute. The root cause is an internal inconsistency **inside the
amendment as registered**: §4 allocates `set_membership` 10 while §4.1 criterion 3 disqualifies
listing-based set items by construction — the two sections were incompatible on the day they were
written, and the collision surfaced only at construction.
*Failure scenario:* §4's table is cited later as the round's registered allocation when in
practice the stratum is 57% `mechanism` and the table bound nothing.
*Honest relabelling:* "class allocation superseded by admissibility; realized mix registered
pre-data" — not "allocation corrected".

### F6 — MODERATE. The amendment twice asserts `citation` is absent from the design; the committed draw contains a `citation` trap.
Amendment §3 ("The `citation` class … exits the design at this n by allocation alone") and §6
("`citation`-class first — already absent from both strata at these sizes by allocation") were
written against the **v1** table, where citation got 0 seats. Under frame v2 the same procedure
seats citation 1 — and `carbon-43` is in the committed `drawn_ids`. Correction 2 changed the
table but left both sentences standing.
*Consequence, and it is not cosmetic:* the degradation ladder's **first** step is no longer a
no-op. Dropping the citation item takes T to 13 and moves §8's exploratory split from 7-vs-7 to
7-vs-6, eroding the prose-only side toward inv. 12's ≥5 bar on the very first shrink.
*Failure scenario:* a budget-constrained session applies step 1 of the ladder believing it costs
nothing, and silently loses a trap item and a class.

### F7 — LOW-MODERATE. "v1 and its draw remain in git history" is false as written.
The v1 frame is at `1679803`. The v1 **draw** was never committed, and `arena2_draw.py` did not
exist in git until `c72fd81`. The substance is recoverable — I reconstructed the v1 draw and
confirmed correction 2's "5 of 14 seats on 2 defects" exactly — but a Rule-4 reproducibility
claim that points at git for an artifact git does not contain is the same defect class Rule 4
was written for.
*Failure scenario:* a future session takes the sentence at face value, cannot find the draw, and
either re-derives it wrongly or treats correction 2 as unverifiable.
*Fix:* either commit the reconstruction, or restate as "v1's frame is at `1679803`; its draw is
re-derivable by running the committed script against that frame at n=14."

### F8 — LOW-MODERATE. The anchor provenance note mislabels the quantity it was written to make honest.
It reports module_34 as "**19.3% Crit+Major** after refutation, CI 13.1–27.5". The source labels
19.3% as `distinct (code-fact)` — 22 of 114 claims — and separately reports `Critical 6 Major 13`
(= 19) among those 22. The Crit+Major distinct rate is **16.7%**. The error is in the
conservative direction for the design argument (a lower π strengthens F9's claim, not weakens
it), so no downstream number moves — but this is a provenance note, and it inherits the same
label-drift it exists to correct.

### F9 — LOW. The frame's stated canonical rule does not describe what the frame did.
`_meta.collapse_rule` says: *"Canonical = the record the verifier designated (**5 of 7**
clusters); else lowest member id (m34-01 five-lenses; **m34-12** carries the cluster-anchor
note)."* Two errors: (a) the count is **6 of 7** — m34-12 *is* verifier-designated
(`verify__module_34.md:126–127`, "Cleanest and most precise of the four upstream-lens
duplicates"); (b) m34-12 is filed under the lowest-member-id branch but is **not** the lowest
member id — `m34-03` is. Amendment §3 correction 2 repeats the "5 of 7". No numeric consequence
(m34-03 and m34-12 share `class_tag: attribution_read`, so the allocation is unaffected), but the
stated rule cannot be used to re-derive the frame.

### F10 — LOW. Two unregistered degrees of freedom in the draw, one of them load-bearing.
Prereg §5 registers "largest remainder" and nothing more. The script fixes two further details:
the class **processing order** (disclosed in its docstring as "one detail the registration left
open") and the **remainder tie-break** `(−remainder, −frame count, name)` (not disclosed as a
registration gap anywhere). The tie-break is load-bearing here: the three-way tie at 0.5833
between `default_value`, `citation` and `data_flow_direction` is broken **alphabetically**, and
that alone decides which two of the three enter Stratum T. Both were fixed pre-data and
deterministically, so this is a transparency defect, not a validity one.

### F11 — LOW. The frame diverges from the source ledger's headline count without saying so.
`verify__carbon_balance_conservation.md:336` states "Twenty-one bug records describe **thirteen**
distinct defects", but its own enumeration on the same line (5 groups covering 14 records, 7
singletons) yields **twelve**. The frame's 12 carbon units follow the enumeration — which is, in
my judgment, the correct call — but the discrepancy is nowhere recorded.
*Failure scenario:* a re-deriver anchors on "thirteen", finds twelve, and reports a dropped
defect.

### F12 — LOW. A registered pre-dispatch obligation was quietly relaxed and is still undone.
Prereg §7 requires the graded outcome's simulation MDE "recorded in this file **before
dispatch**". Amendment §5 restates it as "an obligation **before Stage B dispatch**". That is a
loosening of a registered gate, made in the amendment without being listed among §1's "what
changes". It remains uncomputed.

### Observation (not a finding)
Collapsing shifted the frame's verdict mix from 27 UPHELD / 14 CORRECTED (66% UPHELD) to
20 / 4 (83%), because canonical selection favours records the verifier praised and those skew
UPHELD. This is *favourable* — traps are drawn from a better-adjudicated pool — but it is an
undisclosed change in the frame's composition and belongs in the round entry.

---

## 3. Overall verdict

**The statistics are sound.** Every power figure, every equivalence half-width, and all four
largest-remainder allocations reproduce both from the committed scripts and from my own hand
arithmetic. The draw reproduces byte-for-byte. The self-tests are real checks with genuine
positive *and* negative controls, not vacuous passes. The governing asymmetry in prereg §7 —
Branch A can fire, Branch B cannot at any affordable n — is correctly derived and correctly
carried into the amendment. The three self-declared corrections are all substantively right:
I re-derived correction 1's allocation by hand, reproduced the v1 draw that motivated correction
2, and confirmed correction 3's realized mix.

**The frame-unit correction is the strongest work in the package.** I set out to refute it and
could not. All seven collapses are licensed by the verifier documents' own text — which I read
directly rather than trusting the frame's `dedup` summaries — no ledger-marked duplicate group
was missed, and both explicit *non*-merge rulings were respected. The one cluster I believed was
over-collapsed (C7, five records against a verifier who said "four") is correct: the four are
verify *ids*, the five are raw *records*, and the extra one is an unmatched duplicate on the same
sentence. The frame is also arithmetically right where its own source ledger is wrong (F11).

**The pre-data story holds.** The commit sequence supports every ordering claim: frame v1 landed
alone, with no draw script and no draw output in the tree; the draw script and output both
post-date the frame they operate on. Nothing in the history contradicts "no arena data exists".
The single history claim that fails (F7) fails on precision, not on substance.

**But the round cannot dispatch a pilot on this registration.** Two blocking reasons:

1. **F1 — the item set does not exist.** 30 of 44 items are built. Stratum T has a draw and a
   presence check, not items, and not one trap ground truth has been re-derived against pinned
   GAMS source as prereg §5 requires before use.
2. **F2 — the control protecting the stratum that carries the decision did not run.** Stratum F
   is 68% of items and up to 97.6% of Δ(π), and it was constructed by the session holding the
   hypothesis. This is disclosed but not mitigated.

**Conditions for dispatch.** I would clear a pilot once, in this order:

1. Stratum T items are constructed, each ground truth re-derived against pinned GAMS source, and
   each trap's *wrongness* (not merely its presence) re-verified — the presence grep is a
   necessary control that has passed, not a sufficient one. **(F1)**
2. An independent session re-derives Stratum F's ground truths and independently re-rates the
   `why_scaffold_should_fail` lines. My 4-item spot check came back clean 4-for-4, which is
   encouraging evidence about the *care* taken, but 4 of 30 is not coverage and cannot address
   selection bias at all. **(F2)**
3. Three text corrections land, all pre-data and cheap: the `citation` sentences in amendment
   §3/§6 **(F6)**, the git-history sentence **(F7)**, the "Crit+Major" label in the anchor note
   **(F8)**, and the collapse-rule statement in the frame `_meta` **(F9)**.
4. Two disclosures are added rather than fixed, because both choices are defensible and already
   pre-data: that canonical selection re-labels unit class and thereby set both allocation tables
   **(F3)**, and the remainder tie-break as a registration gap the script closed **(F10)**.
5. A decision is recorded on the fair stratum's 22/8 document split — re-balance, or register it
   in §11 as a stated limitation **(F4)** — and §4's allocation table is relabelled as superseded
   rather than corrected **(F5)**.
6. The graded-outcome simulation MDE is computed at n = 14/30 and recorded, per prereg §7's
   original "before dispatch" wording **(F12)**.

None of these require re-running anything already built, and none is evidence of outcome-driven
reasoning: no arena data exists, and every correction I checked moves in the conservative
direction. Conditions 1 and 2 are gates; 3–6 are edits.

**One thing this review cannot tell you** (X3): I could not verify the sealed arms. They are
built outside the work tree by design (inv. 1) and are not present to hash, so the manifest's
tree hashes, byte counts and "identical 715-file mirrors" are self-consistent assertions only.
The manifest's own instruction — verify `tree_hash` rather than trusting a surviving copy — is
correct and must actually be executed by whichever session dispatches, from the pinned
`(tag, magpie_ref)` pair. Treat that as a seventh condition.

---

*Reviewer A (independent session, no shared context with the producing sessions)*
*2026-08-26 · scope: registration + statistics · `review_status` of this file: unreviewed (inv. 15 applies to reviews too)*
