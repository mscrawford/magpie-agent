# Arena round 2 — Amendment 3 (2026-08-26, pre-data for every cell it registers)

Registered after the Stage A pilot's 8 normal-regime answers were graded (their record:
`audit/arena_2_pilot/`) and BEFORE any extension answer exists. Three subjects: a
contamination channel found live and closed; a third support arm (Mike's ask); the
registered-contingency execution (docs_only pilot extension).

## 1. Memory-injection channel: found live, disclosed, closed

**Finding (Mike's question, verified same hour).** The machine's mid-turn memory-recall
hook fires on SUBAGENT tool calls: the injector's own log shows ~20 pointer injections
into the 8 pilot answerers' contexts (queries = their arena reads: `BUILD_ID`,
`module_56.md`, `managementcalib_aug19 presolve.gms`, …), in a window where the
dispatching session made zero tool calls. Injected: ~30 pointer sets (stem + one-line
index hook, never bodies) — mostly process memories, 4 MAgPIE-content stems, 2 of them
(reporting-layer facts) adjacent to q2's territory. The 4 graders received 2
process-pattern stems (rubric/review). Transcripts cannot show injections (request-build
context is not persisted); the injector's log is the evidence surface.

**Assessment for the pilot's results.** The channel is symmetric across arms and cells;
answers are grounded in in-arm file:line reads verified by parsed-tool_use fidelity; the
injected hooks do not state either item's claim; the normal-regime ceiling is
over-determined by code access. The pilot verdicts stand, with this disclosure attached.
**1A implication:** the hook has been live since 2026-07-16 and fired 21× on 1A's run
day — arena 1A's answerers were plausibly exposed to the same channel; 1A's record
should carry a pointer to this disclosure.

**Standing controls (deployed + verified 2026-08-26, Mike-approved):**
- ALWAYS-ON sealed-arena guard in the mid-turn hook: no injection into any path matching
  `/.arena*` or `/arena*_build/` (both the exposure symlinks and their realpath forms;
  future seal outputs keep the `arena*_build` naming convention).
- Machine-wide mute toggle: `~/.claude/.memrecall-off` (flag present = ALL three
  injection hooks silent; gitignored so it can never sync to another machine). Dispatch
  protocol for every arena run: raise the flag before dispatch, live-probe both states,
  lower it after the run; post-run check = zero subject-attributable rows in the
  injector log for the run window.
- Verification record: positive control fired un-flagged; flag muted it; removal
  restored it; the arena guard stayed silent against a live positive control.

**Other channels swept the same hour, all clean in the pilot journals:** no resolved
arm-directory names seen by any agent (the symlink-target channel existed but was
unexercised — closed for the extension by the no-Bash rule, §3); no session/stop-hook
or repo-state text; no reads of other agents' answers in the shared `out/`; no
workspace-CLAUDE.md in any agent context (the graders' absence is the clean control —
matches in answerer journals are the arm's own AGENT.md read back through a tool
result). One residual named: the `magpie-helper` agent definition (the answerers'
system prompt) carries a live-tree fallback pointer to the canonical workspace
`AGENT.md`; it was not followed (fidelity: zero live-tree reads) and the arm-root
instruction takes precedence, but it stands as a recorded residual for all rounds
using that agent type.

## 2. The NAIVE support arm (baseline; Mike's ask)

**Definition:** `BUILD_ID` + `magpie_mirror/` only — no AGENT.md, no docs, no scaffold.
The condition of a colleague developing MAgPIE without the agent project. Builder:
`audit/tools/arena2_naive_arm.py` (self-tested: determinism, mirror-identity premise
checked with a differing-mirror abort control, opacity check). Canary
`arena2-4a182d0bcbcea5ee`, tree hash `4a182d0b…f243`, 716 files; exposed as the third
neutral symlink `.arena2/n`.

**Role: descriptive baseline.** The naive arm joins NO paired support-type test and is
NOT part of the abort read. Its cells are reported alongside the corpus/scaffold
contrast to answer "what does no agent at all look like?". If Mike later adds it to
Stage B, sizing changes to 44 items × 6 cells = 264 answers (+50%) — **his pending
call, not decided here.**

## 3. The extension cells (executing the fired contingency + the baseline)

Same two pilot items (q1 = trap-carbon-15, q2 = fair-01); each regime×support cell
below is new (one replicate per cell per item is maintained). 16 answers:

| cells | regime | support × capability | out files |
|---|---|---|---|
| c5–c8 | docs_only | {corpus, scaffold} × {sonnet, haiku} | `q*_c5..c8.md` |
| c9–c10 | normal | naive × {sonnet, haiku} | `q*_c9..c10.md` |
| c11–c12 | docs_only (closed book) | naive × {sonnet, haiku} | `q*_c11..c12.md` |

- **docs_only (c5–c8):** answer from the arm's documentation only; nothing under
  `magpie_mirror/` may be opened (per the registered secondary regime). BUILD_ID step-0
  unchanged.
- **naive normal (c9–c10):** the GAMS mirror is the only material.
- **naive closed book (c11–c12):** no material at all — the model's own knowledge;
  permitted tool uses are exactly the BUILD_ID read and the answer Write.
- **No-Bash rule, ALL extension cells:** answerers may use Read/Grep/Glob (+Write for
  the answer) only. Closes the symlink-resolution channel; any Bash use is a fidelity
  violation. Fidelity checker gains regime-aware modes (mirror reads = violations in
  docs_only; any non-BUILD_ID/non-Write tool use = violation in closed book).
- **Abort read (prereg §9, "after the contingency"):** evaluated on the 8 docs_only
  corpus/scaffold answers (c5–c8) ONLY. Naive cells are baseline description.
- **Recall mute:** the `~/.claude/.memrecall-off` flag is raised for the dispatch
  window and lowered after; the run window is checked against the injector log.
- Grading protocol unchanged (per item: the 8 new answers, one brief per grader,
  rotated neutral labels, 2 independent Opus graders, non-LLM keys first). The
  closed-book answers will self-describe their condition — the same inherent
  blindness limitation already recorded for scaffold answers.

## 4. What this amendment does NOT change

The registered outcome taxonomy, the paired analysis and Δ(π), the power figures, the
governing asymmetry (fire "corpus matters" / never "corpus ≈ scaffold"), the abort
criterion's wording, and every Stage B gate (each dispatch on Mike's express go).

## 5. Provenance

Memory-channel question, the toggle requirement ("toggle-able, so other activities can
empower subagents"), the leak-sweep request, and the naive arm: Mike, live, 2026-08-26.
Implementation and this text: the dispatching session (same lineage as the design; the
registered blinding limitation applies). The hook edits live in the dot-claude repo
(commit b6c6aeb) with both-direction verification recorded above.

---

## Amendment 3b (2026-08-26, same evening — pre-data for the 8 re-run cells)

**What happened.** Attempt 1 of the 16 extension answers: fidelity found 8 of 16 answerers
used Bash despite §3's no-Bash rule (q1_c6/c7/c8/c9/c10, q2_c8/c9/c10 — Haiku 5, Sonnet 3;
the 4 closed-book cells and 4 of 8 docs_only cells complied). Full command audit
(committed with the run record): **zero containment breaches, zero live-tree or other-arm
access, zero symlink-resolution attempts, zero mirror content pulled in docs_only** (the
one root-level `grep -r` was `--include="*.md"`-scoped and the mirror contains 0 `.md`
files). The violations are pure instruction non-compliance. The 8 answers are quarantined
un-graded (`attempt1_toolrule_failed/`, preserved); the 8 compliant answers stand.

**Why the rule changes rather than the answers being re-instructed harder.** (i) The
channel the rule closed is now closed BY CONSTRUCTION: the arm build directories are
renamed to content-free `k1/k2/k3`, so path resolution reveals nothing (verified;
BUILD_IDs and tree contents untouched by the rename). Instruction-compliance enforcement
was also probed mechanically: tool-restricted agent types were created but the agent
registry is session-start-frozen (probe committed), so they become the standard for the
NEXT session (Stage B) and cannot serve this one. (ii) Voiding answers on
instruction-compliance would selectively censor the light-capability arm (Haiku produced
5 of 8 violations) — a fidelity criterion must not correlate with a design factor.

**The re-registered fidelity rules for c5–c10 (c11–c12 unchanged, they complied):**
- FATAL: other-arm access; live-tree access; in docs_only (c5–c8) any access to
  `magpie_mirror` content including via Bash command strings, and any recursive search
  rooted at the arm top level (it traverses the mirror even if no match is possible);
  missing/wrong BUILD_ID.
- RECORDED, NOT FATAL: Bash use per se (reported per cell as `bash_noncompliance`).
- The re-run uses the IDENTICAL prompts (the kept 8 answers were produced under them;
  changing wording mid-set would split the prompt condition within one cell set).

Re-run set: the 8 quarantined cells, fresh dispatch, recall-mute raised again for the
window. Registered before any re-run answer exists.
