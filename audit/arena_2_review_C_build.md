# Arena round 2 — independent review C: the build tooling

**Reviewer C (independent session, no shared context with the producing sessions).**
Scope: `audit/tools/arena2_scaffold.py`, `arena2_seal.py`, `arena2_draw.py`,
`arena2_fair_items_check.py`, `arena2_power.py`, and the committed build record
`audit/arena_2_sealed_manifest.json`, read against `audit/arena_2_prereg.md`
(§3, §10) and `audit/arena_2_prereg_amendment_1.md`.

Method: adversarial code review, synthetic probes against real GAMS set syntax, a full
rebuild of both arms into a temporary directory outside any git work tree using the refs
the manifest records, a second rebuild with the scaffold layer forced to the pinned
commit, and all five self-tests. Nothing in the repo was modified; the three dirty
`sets.gms` files in the MAgPIE work tree were read, never touched. Absolute paths are
written here as `<tmp>/`.

**Verdict up front: NOT fit for pilot dispatch as it stands.** Two Critical findings must
be fixed first (C1, C2). The corpus arm is sound and reproduces exactly; the scaffold arm
is the problem in both cases. Everything else is fixable at low cost, and the statistical
tooling (`arena2_power.py`, `arena2_draw.py`) is the strongest work in the set.

---

## 1. Findings, ranked by severity

### C1 — CRITICAL. The scaffold arm is not built from pinned commits, and the manifest says it is.

**What the code does.** `arena2_seal.build_arm()` takes the doc layer from
`git archive <tag>` (correct) and the GAMS mirror from `git archive <magpie_ref>`
(correct). But the scaffold layer — the stubs' H1 titles, `rolemap.json`,
`module_index.md`, `sets_index.md` — is produced by

```python
arena2_scaffold.build(sc, corpus_root=REPO, gams_root=MAGPIE, force_in_tree=True)
```

`REPO` and `MAGPIE` are **working-tree paths** (`arena2_seal.py:41-42`), not archive
extractions. So three of the four scaffold products are read out of whatever state the two
working trees happen to be in at build time. `build_rolemap()` compounds this: it shells
out to `scripts/check_attribution_omissions.py` with `cwd=corpus_root`, and that checker
resolves its GAMS root from the live filesystem too.

**The manifest asserts the opposite**, and this sentence is the artifact's central
provenance claim:

> "both arms extracted from pinned COMMITS via git archive - local uncommitted edits in
> either working tree are excluded by construction"

**Demonstrated, not inferred.** The MAgPIE work tree currently carries three uncommitted
`sets.gms` edits (modules 56 and 60) that reorder set members. Those edits are inside set
definitions `sets_index.md` indexes. Building the scaffold indexes from the pinned commit
`2c02843ec` instead of the work tree changes the sealed arm:

| build | corpus arm tree hash | scaffold arm tree hash |
|---|---|---|
| committed manifest | `18a9abac…b515f9` | `3d7b84a6…83b639` |
| my rebuild, refs as recorded | `18a9abac…b515f9` ✅ | `3d7b84a6…83b639` ✅ |
| my rebuild, scaffold from the **pinned commit** | `18a9abac…b515f9` ✅ | `97cf0479…5d19b76` ❌ |

The canary changes with it: `arena2-scaffold-092e7a903945` (shipped) vs
`arena2-scaffold-8f956345ee1f` (pinned-clean). The divergence is confined to three lines
of `scaffold/sets_index.md` — the member ordering of `ghgscen56` and `scen2nd60` — but the
hash is a hash, so the whole arm fails verification.

**Failure scenario.** Mike stages, discards, or rebases those three files. A later session
follows the manifest's own instruction ("verify tree_hash instead of trusting a surviving
copy"), rebuilds with `--tag pre-fix-2026-08 --magpie-ref 2c02843ec`, and gets a scaffold
hash that matches nothing. There is no recorded cause, because the manifest states the
inputs are commits and does not record the work-tree state that was actually consumed. The
round's re-derivability claim collapses, and the natural (wrong) reading is that the
sealed arm was tampered with. This is inv. 1's failure mode wearing different clothes: the
build silently consumed an unpinned input while producing a plausible-looking corpus.

**Aggravating detail.** The call passes `force_in_tree=True`, which disables the inv. 1
guard on the one code path that builds the shipped scaffold. It is benign here (the target
is a tempdir), but it means the guard does not cover the production path.

**Fix.** Extract `<tag>` and `<magpie_ref>` to temporary directories and pass *those* as
`corpus_root` / `gams_root`; run the rolemap generator against the extracted GAMS root via
its documented `MAGPIE_DIR` override. Then re-run the seal and replace the manifest. Until
that is done, the manifest's `note` should be corrected rather than left asserting
something false — a wrong provenance note is worse than a missing one.

---

### C2 — CRITICAL. Criterion 3 is verified against the wrong surface; ~794 KB of hand-written prose survives in the "zero prose" arm.

`arena2_fair_items_check.py --scaffold DIR` is the Rule-4 artifact behind Stratum F's
admissibility stamp: "every item's fact-level tokens are ABSENT from a scaffold-arm build."
It is pointed at the **scaffold generator's output directory** — 74 stubs plus three
generated indexes. That is not the arm. `arena2_seal.build_arm()` starts from a full
`git archive` of the agent repo and strips only `audit/` and `project/`. `DOC_GLOBS`
covers `modules/module_*.md`, `cross_module/*.md`, `core_docs/*.md` — so everything else
survives the ablation into the scaffold arm:

| retained in the scaffold arm | files |
|---|---|
| `agent/helpers/*.md` (incl. `verifiers.md`, `realization_selection.md`, `water_scarcity_scenarios.md`) | 20 |
| `agent/commands/*.md` | 11 |
| `reference/**` (GAMS_*.md, `Code_Truth_Principles.md`, `dependency_analysis/`) | 25 |
| `AGENT.md`, `README.md`, `CHANGELOG.md`, `modules/README.md`, `.github/`, `.claude/` | 6 |
| `scripts/*.py` (37 checkers) | 37 |

**~794,000 bytes of hand-written MAgPIE prose**, against 15,675 bytes of stubs and a
2,456,872-byte doc layer removed. `modules/README.md` in particular is inside `modules/`
but outside `modules/module_*.md`, so it slips the glob.

**Measured consequence.** Re-running the checker's own token rule against the real sealed
scaffold arm (178 non-mirror files, 1.87 M chars):

- as the tool is run today: **0 failures / 30 items**;
- against the actual arm: **24 of 30 items have at least one criterion-3 token present** —
  by the checker's own semantics, 24 admissibility failures.

Restricting to *distinctive* tokens (≥10 chars or containing `_`) to strip generic-word
noise leaves **24 distinctive-token hits across 17 items**. Hand-verifying the strongest:

- **fair-07** (`mechanism`): `reference/Code_Truth_Principles.md` contains
  `i59_tillage_share(i,"full_tillage") = 1` *and* the exact code comment
  `So far it just tracks the subsystem component due to missing data` — the item's ground
  truth, verbatim, including its citation. Outright leak.
- **fair-28** (`default_value`): `agent/helpers/water_scarcity_scenarios.md` carries a
  switch table row giving `c59_irrigation_scenario` | 59 (som) | `"on"`. The item's ground
  truth is that this switch defaults to `on`. Outright leak.
- **fair-01** (`mechanism`): `agent/helpers/verifiers.md` states the
  "parallel readers, not a serial hand-off" default rule — the reasoning template the
  ground truth applies, though not the q56-specific fact. Partial.
- **fair-27** (`default_value`): `debugging_infeasibility.md` names `s58_fix_peatland` and
  its failure behaviour but not the default `2020`. Weak.

I want to be precise about what I did *not* find: several hits are false positives
(fair-13's `never updated` matches a passage about tillage, not urban land; fair-04's
`fixed at 1995` matches module 41 irrigation, not carbon). The honest tally is **two
hand-verified outright leaks, several partial ones, and a checker that cannot see any of
them.**

**Failure scenario.** This is exactly inv. 8 repeating. The prereg says 1A's null "read
several sizes too large because its ablation left `AGENT.md` standing and did not say so."
Round 2 leaves `AGENT.md` standing *deliberately and disclosed* (§3.1, good) — and then
leaves `agent/helpers/`, `reference/` and `scripts/` standing **undisclosed**. Every byte
of that inflates the scaffold arm's CORRECT rate, shrinks `d_fair` toward zero, and pushes
the round toward UNDECIDED — the one outcome §7 says cannot be interpreted. A null result
would be uninterpretable for a reason nobody recorded.

**Fix, in order.** (a) Point `--scaffold` at the sealed arm, not the generator output.
(b) Decide and *register* the ablation boundary: either strip `reference/` and
`agent/helpers/` too, or keep them and state in the prereg's §11 limitations that the
scaffold arm retains ~794 KB of hand-written procedural and GAMS-reference prose, with the
bias direction named. (c) Re-run criterion 3 and re-admit Stratum F against whatever
boundary is chosen; on today's evidence at least fair-07 and fair-28 need replacing.

---

### H3 — HIGH. The arm directory is not blind, and `MANIFEST.json` sits next to it.

Three separate problems, all in the answerer's line of sight:

1. **`MANIFEST.json` is written to the seal output dir**, sibling to `corpus_arm/` and
   `scaffold_arm/`. It names the tag `pre-fix-2026-08`, both arm names, both canaries, and
   both byte counts. `leak_scan()` only walks *inside* an arm, so the tool's own leak-token
   list contains `pre-fix-2026-08` while the tool writes that string one directory up. The
   tag name alone telegraphs "these docs contain unfixed defects."
2. **The sibling arm is visible.** An agent that resolves `..` sees the other arm exists.
3. **`BUILD_ID` names the arm in plaintext**: `arena2-corpus-…` / `arena2-scaffold-…`.
   Prereg §10 requires the canary be read back and verified from parsed `tool_use` inputs,
   so it *will* be in the transcript; §6 requires graders "blind to arm." As built, those
   two controls contradict each other, and no scrub step exists anywhere in the tooling.

A concrete unblinding path I executed: running a retained checker inside the corpus arm
prints `Warning: <tmp>/rebuild1/config/default.cfg not found` — handing the answerer the
arm's real parent path, from which `ls` yields the sibling arm and the manifest.

**Fix.** Write `MANIFEST.json` outside the exposure root; make the canary arm-neutral
(hash only, no `corpus`/`scaffold` token) and keep the arm mapping in the manifest;
expose each arm from its own parent so `..` reveals nothing; extend `leak_scan()` to the
exposure root.

---

### H4 — HIGH. The registered blindness-grep control is unimplemented and has no owner.

Prereg §10 registers: *"Blindness grep before registration — every trap's identifiers
grepped out of every prompt surface and every ground-truth table,"* with the R62 cautionary
tale attached ("a non-blind control's PASS is near-vacuous"). No arena2 tool implements it.
Exactly one mentions it — `arena2_seal.py:16`, in a docstring that consciously scopes it
*out*: "The blindness controls in the prereg govern prompt and answer-key surfaces, not the
treatment text." That is a defensible boundary for the seal. The problem is that nothing
downstream picks the control back up: `arena2_fair_items_check.py` checks the inverse
direction (item tokens vs scaffold, not trap identifiers vs prompt surfaces), and there is
no Stage-B prompt-construction tool yet. The control was scoped out of the one tool aware
of it and landed nowhere.

This is the one registered control that is neither implemented nor visibly assigned to a
later stage. It should either be built now or written into the round entry as
explicitly deferred, with a named owner and a gate before dispatch.

---

### M5 — MEDIUM. `sets_index.md` gives *wrong* membership for 22 sets, not absent membership.

`parse_sets_file()` flattens members with `tok.split()[0]`, which destroys GAMS tuple
syntax and leaves stray punctuation:

- `emis_land(emis_oneoff,land,c_pools)` is a 3-D mapping (`crop_vegc . (crop) . (vegc)`).
  The index renders it as a flat list of 18 labels, silently dropping the mapping — which
  for a mapping set *is* the content.
- `i_to_iso(i,iso)` renders as `CAZ, CAN, HMD, NZL, SPM), CHA, HKG, MAC, TWN), EUR, …` —
  malformed tokens with unbalanced parens, region codes interleaved with ISO codes as if
  peers.
- `cell(i,j)` renders as 12 members (the regions). The set maps regions to 200 cells.
- Range syntax is never expanded: `maccs_steps` shows one "member" `1*201`;
  `j` shows 10 members like `CAZ_1*CAZ_5`.

22 of 278 distinct indexed sets are affected. **I checked the blast radius on the actual
item set and found it smaller than the defect looks**: 10 fair items and 8 trap units
mention one of these sets, but in every case I inspected the mention is incidental (a `(j)`
index in an equation), not the item's subject — fair-24 references `emis_land` but its
ground truth is `q52_emis_co2_actual`. So this is latent rather than currently biting.

It still matters, because the registered treatment is "zero prose plus *correct* machine
indexes." An index that asserts a false membership converts the scaffold arm's expected
behaviour from "cannot express the answer" (ABSTAINED, a good outcome) into
"asserts a falsehood" — contaminating the primary outcome in the arm that is supposed to
be the clean pole. It becomes decision-relevant the moment the item set changes.

**Fix.** Preserve tuple structure (render `a . b . c` verbatim), expand or explicitly
label `*` ranges, and add a `validate()` positive control over a multi-dimensional set.

---

### M6 — MEDIUM. `arena2_draw.py` run bare silently destroys a Rule-4 provenance record.

Running the generator with no arguments unconditionally overwrites
`audit/arena_2_trap_draw.json`. I compared a fresh `draw()` against the committed file
**without writing**:

- `drawn_ids`, `drawn`, and `_meta` are **identical** — the draw itself is fully
  deterministic and reproduces exactly. Good.
- The committed file is **not** byte-identical, because it was hand-augmented after
  generation with a `relocation` block: the 14/14 content-relocation record that prereg §5
  mandates in place of the drifted `doc_line` fields, including per-id needles and notes
  (e.g. carbon-15 present at two sites; carbon-43's needle failing on markdown bold).

So a future session doing the natural thing — "let me re-run the draw and confirm it
reproduces" — silently deletes the round's only record that the traps were located by
content in the pinned corpus. There is no `--check` mode, no refusal to overwrite, no
warning.

**Fix.** Add `--check` (regenerate, compare the generated subtree, exit non-zero on drift)
and make bare invocation refuse to clobber an existing file without `--force`. Better:
have the generator emit the `relocation` block's container so the file has one producer.

---

### M7 — MEDIUM. Retained checkers pass vacuously inside the arm, at exit code 0.

All 37 `scripts/check_*.py` ship into both arms. They resolve their GAMS root as
`dirname(AGENT_DIR)` or an env override — but the mirror is at `<arm>/magpie_mirror/`, one
level *down*, not up. Run in place inside the arm:

```
Warning: <tmp>/rebuild1/config/default.cfg not found
Error: Could not find MAgPIE modules directory
--- exit: 0 ---
```

Empty corpus, no findings, **exit 0**. This is precisely the invocation trap prereg §6
warns about ("reads from a distance like a live check finding real defects"), except it now
fires by default for any answerer in the `normal` regime who takes "GAMS mirror + tools" at
face value. With `MAGPIE_DIR=<arm>/magpie_mirror` the same checker works correctly
(`0 mismatches across 46 docs [8 closed sets: …]`), so the fix is cheap.

**Fix.** Ship a `MAGPIE_DIR`-setting shim or a one-line README at the arm root, and record
in the round entry that answerers were or were not given it — the two are different
treatments.

---

### M8 — MEDIUM. The corpus arm differentially primes exactly the two documents the items come from.

The seal deliberately retains doc status lines ("part of the corpus as deployed"). Both
trap-source documents therefore open with:

> **Status**: 🟢 Depth-audited R60 — claims enumerated and Critical/Major findings
> adversarially refuted. **This doc has a measured defect RATE**; see the round record.

The corpus arm tells the answerer, at the top of every document every item is drawn from,
that the document is known to contain defects. The scaffold arm's stub carries the opposite
prime ("Full documentation for this file is not available in this environment"). Both are
arm-revealing, and the corpus-side one plausibly raises hedging — which scores as
not-CORRECT *and* suppresses ASSERTS_FALSEHOOD, moving `d_trap` and `d_fair` in opposite
directions for a reason unrelated to prose content.

The retention is a defensible, documented ecological-validity choice; my objection is that
it is priced nowhere. It is absent from prereg §11 and from the manifest. It should be
named as a limitation, or the status line stripped and that recorded as the deviation.
(The pointer "see the round record" also dangles — the round record is in the stripped
`audit/`.)

---

### L9 — LOW. The sets parser is blind to one-line definitions, and `validate()` cannot detect it.

`SET_RE` ends `\s*([^/]*)$`, so **no line containing `/` can ever match**. Every
single-line definition — `set t_all all timesteps / y1995, y2000 /;` — is skipped
entirely. Synthetic probe:

| shape | indexed? |
|---|---|
| `c_pools carbon pools / vegc, litc, soilc /` (one line) | **no** |
| `ag_pools(c_pools) … / vegc, litc /` (one line) | **no** |
| name on one line, `/` on the next | yes |
| name, then `/` block over several lines | yes |

I predicted from code reading that this would be severe and **it is not**: MAgPIE's house
style is multi-line, and the real corpus contains only **5 one-line definitions out of 350**
(`w`, `wat_src`, `wat_dem`, `chap_par`, `type`, all in `core/sets.gms`) — 98.6% coverage,
1.4% silently missing. Reporting the measurement rather than my prior.

The structural point stands, though: `validate()`'s two sets-index positive controls
(`c_pools`, `ag_pools(c_pools)`) both happen to be multi-line definitions, so the self-test
exercises only the shape that works. A one-line positive control would have surfaced this
immediately. Note the missing sets bias in the *opposite* direction from C2 — they weaken
the scaffold arm — so the two defects do not cancel; they add noise in both directions.

---

### L10 — LOW. `LEAK_TOKENS` is narrow.

The six tokens catch the arena-2 artifacts by name. They do not catch the fact that this
corpus is adversarially audited. Counting files in the corpus arm (excluding the mirror)
that name the machinery: `adversarial` 32, `validation_rounds` 22, `flywheel` 15,
`refuted` 10, `R60` 6, `seeded_bug` 2, `arena round` 2, `arena_rounds` / `arena_protocol` /
`arena_1a` 1 each (`AGENT.md` and `agent/helpers/session_startup.md`).

None names a *specific* trap, so this is not a substrate defect. It does mean an answerer
can infer it is inside a measurement instrument. Worth a decision, not urgent.

---

### L11 — LOW. 65 dangling `audit/` and `project/` references.

Stripping those directories leaves 65 distinct dangling paths across the arm, 13 of them in
`AGENT.md` itself (`audit/validation_rounds.json`, `audit/flywheel_rubric.md`,
`audit/global/agent_lessons.md`, `project/sync_log.json`, …). `AGENT.md` instructs the
agent to consult several of them at session start. Interacts with the §10 "corpus
reachability as step 0, stop rather than substitute" control: an agent following AGENT.md
hits missing files immediately and may resolve them into the live tree — the 1A failure
(3 of 24 agents) that control exists to prevent. Both arms are affected equally, so it is
not a differential threat.

---

## 2. Rebuild verification

Built into `<tmp>/revC/rebuild1` (confirmed outside any git work tree) with the manifest's
own refs: `--tag pre-fix-2026-08 --magpie-ref 2c02843ec`. Build time 2.7 s.

| field | committed manifest | my rebuild | |
|---|---|---|---|
| `tag_sha` | `470cadd1…0ae209` | same | ✅ |
| `magpie_ref_sha` | `2c02843e…dcd5de` | same | ✅ |
| corpus `tree_hash` | `18a9abac…b515f9` | same | ✅ |
| corpus `canary_build_id` | `arena2-corpus-1e16d7d39c66` | same | ✅ |
| corpus `files` / `bytes_total` | 890 / 6,619,343 | same | ✅ |
| scaffold `tree_hash` | `3d7b84a6…83b639` | same | ⚠️ see below |
| scaffold `canary_build_id` | `arena2-scaffold-092e7a903945` | same | ⚠️ |
| scaffold `files` / `bytes_total` | 893 / 4,271,332 | same | ⚠️ |
| `mirror_files` (both arms) | 715 | same | ✅ |

**All eleven fields reproduce.** But the scaffold match is not evidence of pinning — it is
evidence that my work tree is in the same dirty state as the producing session's. The
diagnosis is C1: forcing the scaffold layer to the pinned commit changes the scaffold hash
to `97cf0479…5d19b76` and the canary to `arena2-scaffold-8f956345ee1f`, with the diff
confined to three `sets_index.md` lines carrying the uncommitted member reordering of
`ghgscen56` (module 56) and `scen2nd60` (module 60, both realizations).

**Reading: the corpus arm is verified reproducible from the recorded refs. The scaffold arm
reproduces only from (tag, magpie_ref, *plus the unrecorded work-tree state*), and the
manifest does not say so.**

Doc-layer drift was ruled out separately: `git diff pre-fix-2026-08..HEAD` over
`modules/module_*.md`, `cross_module/*.md`, `core_docs/*.md`, `AGENT.md` is empty, so the
74-file stub set matches the tag's doc set (890 + 3 scaffold files = 893 confirms it).

## 3. Self-test results

All five green, run this session from the repo root:

| tool | result | notes |
|---|---|---|
| `arena2_power.py --selftest` | **PASS** (0 failures) | Strongest of the set. Positive controls hand-derived from the binomial independently of the code path (`2·(1/2)^6`, `2·10/512`, `2·67/2048`); a real negative control (9-vs-2 must *not* be significant); an MDE-floor control (n=5 unreachable). I re-derived `mcnemar(6,0)=0.03125` and `mcnemar(9,2)=0.0654` by hand and both agree. |
| `arena2_draw.py --selftest` | **PASS** (0 failures) | Allocation matches the amendment table; determinism, no-duplicates, class-consistency, frame-v2 unit-independence, and a seed-1 negative control all present. Genuinely good. See M6 for the overwrite hazard, which the self-test cannot see. |
| `arena2_fair_items_check.py` (structural) | **PASS** (0 failures) | Structural checks are sound. |
| `arena2_fair_items_check.py --scaffold` | **PASS** (0 failures) | **Vacuous** — see C2. The same rule against the real arm gives 24 failures. |
| `arena2_scaffold.py --self-test` | **PASS** (0 failures) | 74 stubs, 46 modules, 345 sets. Has a real negative control (mutation hook injects prose, `validate()` must go red) and an in-tree guard control. Blind spots: positive controls only exercise multi-line set definitions (L9) and no control covers tuple sets (M5). |
| `arena2_seal.py --self-test` | **PASS** (0 failures) | Checks live traps present in corpus / absent in scaffold, strip, AGENT.md byte-identity across arms, mirror sanity (`not_used.txt` present, no `.cs3`), distinct canaries, and cross-build determinism. The determinism check cannot catch C1 because both builds read the same dirty tree. |

Repo hygiene after the run: `git status --porcelain` in `magpie-agent` is **empty**, and
neither guard-test directory (`audit/_scaffold_guard_test`, `audit/_seal_guard_test`) was
created — both self-tests raise before `mkdir`. No committed output was overwritten; the
draw comparison was done in memory.

## 4. Prereg §10 controls vs built reality

| registered control | status |
|---|---|
| Arena built outside any git work tree | **Implemented** — `in_git_tree()` guard in both tools, verified refusing. Caveat: the production scaffold call passes `force_in_tree=True` (C1). |
| …exposed by symlink | **Not implemented.** No tool creates the exposure. Deferred to dispatch, no owner. |
| Per-arm canary build ID | **Half implemented.** `BUILD_ID` is written; verification from parsed `tool_use` inputs is not built, and the canary names the arm (H3). |
| Corpus reachability as step 0 | **Not implemented** — prompt-side, Stage B. Undermined by L11 (65 dangling refs). |
| `audit/` + `project/` stripped | **Implemented** — verified in both arms. |
| Leak scan | **Implemented but narrow** — aborts the build on a hit, but scans only inside an arm, misses the sibling manifest (H3) and the audit-machinery vocabulary (L10). |
| **Blindness grep before registration** | **Not implemented, no owner (H4).** |
| Blind graders, rotated order, split rubric | **Not implemented** — Stage C, legitimately deferred; but H3 makes it unachievable without a scrub step. |
| Non-LLM keys run with positive controls first | **Not implemented as a gate.** The three checkers exist; nothing enforces the `--root ..` discipline §6 warns about, and M7 shows the trap now fires by default inside an arm. |

Two registered controls are silently unimplemented with no owner: the **blindness grep**
and the **non-LLM key positive-control gate**. The symlink exposure and canary verification
are reasonably deferred but should be named as Stage-B deliverables in the round entry
rather than left implicit.

## 5. Verdict

**Not fit for pilot dispatch until C1 and C2 are resolved.** Neither is a coding slip; both
are places where an artifact asserts a property it does not have — the manifest claims
commit-pinning it does not deliver, and the criterion-3 stamp certifies an absence it never
checked. That is the failure class this project's own invariants are built around, and it
is why an independent read was worth doing.

The rest is in good shape. `arena2_power.py` and `arena2_draw.py` are careful, well
controlled, and reproduce exactly. The corpus arm is sound and verified. The seal's strip,
mirror, and determinism machinery all work. The defects are concentrated in the scaffold
arm and in the boundary between what the tools check and what the experiment needs checked.

**Must change before the pilot, in order:**

1. **C1** — build the scaffold layer from extracted pinned commits; re-seal; correct the
   manifest note.
2. **C2** — repoint criterion 3 at the sealed arm; decide and register the ablation
   boundary for `agent/helpers/`, `reference/`, `scripts/`, `modules/README.md`; re-admit
   Stratum F (fair-07 and fair-28 fail today).
3. **H3** — move `MANIFEST.json` out of the exposure root, make the canary arm-neutral,
   and specify the grader scrub step.
4. **H4** — implement the blindness grep, or record it as deferred with a named owner and a
   pre-dispatch gate.

**Should change, cheaply, before the pilot:** M6 (`--check` mode on the draw, before
anyone re-runs it and loses the relocation record) and M7 (a `MAGPIE_DIR` shim in the arm).

**Should be recorded as limitations rather than fixed:** M8 (status-line prime) and L10,
unless the round wants to strip them.

**Can wait:** M5 and L9, both latent on the current item set — but M5 should be fixed
before any future round reuses `sets_index.md`, and L9's real lesson is that a
positive-control set should include the shapes the parser is *not* known to handle.

---

*Reviewer C (independent session, no shared context with the producing sessions).*
*All five self-tests run, both arms rebuilt from the recorded refs and from the pinned
commit, no repository file modified.*
