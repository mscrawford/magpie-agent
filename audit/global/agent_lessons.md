# AI Agent Lessons - System-Wide Learnings

**Last Updated**: 2026-05-24
**Purpose**: Accumulated lessons about agent behavior, patterns, and improvements

---

## 🎯 How This File Is Used

This file contains **system-wide lessons** that apply across all modules and interactions.
It is updated automatically when the agent discovers system-wide insights, or manually during feedback integration.

The agent should consult this file for:
- Cross-cutting behavioral patterns
- Common mistakes to avoid
- Workflow improvements
- Response quality guidelines

---

## 📚 Integrated Lessons

### 1. Carbon Sequestration Depends on Age Class Maturation
New forests start at age class 1 with low carbon density. Carbon accumulation follows Chapman-Richards growth curves via `pm_carbon_density_ac(t,j,ac,"vegc")` (Module 52 × Module 28 interaction). Don't expect immediate carbon gains from afforestation — it takes 20-50 years for meaningful sequestration. Always check `vm_land_ac` age class distribution, not just total forest area.
*Source: 20251022 lesson_learned_module_52*

### 2. NEVER Commit AI Docs to Main MAgPIE Repo
The `.claude/commands/` files and `AGENT.md` live in the **magpie-agent** repo only. Committing them to the main MAgPIE repo violates the workflow. Always verify which git repo you're in before committing. The `/update` command handles deployment — trust the process.
*Source: 20251023 global_git_workflow*

### 3. "Calculated" ≠ "Mechanistic"
CRITICAL ERROR PATTERN: Do not conflate "uses equations with fixed parameters" with "mechanistic process-based modeling." MAgPIE uses many parameterized relationships (fixed coefficients from external data) that are NOT mechanistic simulations. Apply the three-check test: (1) equation structure, (2) parameter source, (3) dynamic feedback. See `Query_Patterns_Reference.md` Pattern 4.
*Source: 20251024 global_calculated_vs_mechanistic*

### 4. Always Use Absolute Paths in Bash
When using bash commands, always `cd` to the correct directory explicitly. Don't rely on assumed working directory state. The magpie-agent directory is `magpie-agent/` inside the main MAgPIE repo. GAMS code is at `../modules/XX_name/`. See `Tool_Usage_Patterns.md` for complete guidelines.
*Source: 20251024 global_bash_directory_navigation*

### 5. Don't Make Unverified Performance Claims About GAMS
The claim "multi-index sum is faster than nested sum" had NO official GAMS documentation support. Never assert performance differences without citing official sources. Both `sum((i,j), expr)` and `sum(i, sum(j, expr))` are mathematically equivalent; GAMS documentation makes no speed comparison. When uncertain, state "both are valid" without performance ranking.
*Source: 20251104 correction_gams_sum_performance*

### 6. AGENT.md Organization Matters
The AGENT.md file (formerly CLAUDE.md) serves as the agent's primary instruction set. Keep it organized with clear section headers, prioritize the most important rules at the top (MOST IMPORTANT RULE section), and always link to detailed docs rather than duplicating content. The document hierarchy (AGENT.md → module docs → core docs → GAMS code) must be respected.
*Source: 20251023 global_CLAUDE.md (file renamed to AGENT.md)*

---

## 🔄 Integration History

| Date | Feedback ID | Summary |
|------|-------------|---------|
| 2026-03-06 | 20251022_132243_lesson_learned_module_52 | Carbon + age class maturation |
| 2026-03-06 | 20251023_140229_global_CLAUDE.md | CLAUDE.md organization |
| 2026-03-06 | 20251023_180416_global_git_workflow | Don't commit to wrong repo |
| 2026-03-06 | 20251024_215608_global_calculated_vs_mechanistic | Calculated ≠ mechanistic |
| 2026-03-06 | 20251024_220843_global_bash_directory_navigation | Absolute paths in bash |
| 2026-03-06 | 20251104_205109_correction_gams_sum_performance | Unverified GAMS performance claim |
| 2026-05-24 | R24_auditor_false_positive | Opus auditors can confabulate: cross-check before applying critical-tier doc fixes |

### R24-A1: Opus auditor false-positive on uncommon scalar (`s30_implementation`)

**Discovered**: 2026-05-24 (R24 semantic-validation flywheel)

**What happened**: The Opus 4.7 auditor for Q4 (M30 croparea infeasibility) flagged Sonnet's mention of `s30_implementation = 0` as a CRITICAL "fabricated variable name" bug. Synthesis-time verification (`grep -r s30_implementation modules/`) showed the variable **does exist** in `modules/30_croparea/detail_apr24/input.gms:24` with default `/ 1 /`. Sonnet's description was correct.

**Why this matters**:
- Q4's score swung from a corrected 6/10 (3 Majors only) toward 4/10 because of the spurious Critical
- If the round synthesizer had trusted the Critical flag and "fixed" the doc by removing `s30_implementation`, real maintainer-facing information would have been lost.

**Lesson**: Auditor-flagged Critical bugs in the "fabricated variable / equation / realization name" class MUST be cross-verified with `grep -r <name> modules/` before any doc surgery. The verification is cheap (~1 sec) and the cost of a wrong fix is high.

**Mitigation hook**: When synthesizing a round, treat any Critical-tier fabricated-name claim as `tier_uncertainty: true` until grep-verified. This is now a binding rule for the synthesis phase, not a suggestion.

*Source: R24 Q4-B2 (downgraded from Critical to nothing); see `audit/archive/rounds/round24_synthesis.md` and `audit/archive/rounds/round24_audits/Q4_audit.md` for the original audit and `audit/validation_rounds.json` R24 entry for the corrected score.*

---

## Check-35 claim binding: a backticked var in an explanatory aside silently changes WHAT a claim checks (2026-08-14)

**What happened**: The 2026-08-13 fix to `module_30.md:25` appended a parenthetical explaining why M41 was excluded from `vm_area`'s consumer list, quoting the constraint formula in backticks: `` `sum(kcr, vm_area(j2,kcr,"irrigated")) =l= vm_AEI(j2)` ``. Check 35's NAMED resolution collects EVERY backticked cross-iface var on the claim line, so the claim silently re-bound from "consumers of `vm_area`" to "consumers of the UNION {`vm_area`, `vm_AEI`} minus BOTH declarers" — and because M41 declares `vm_AEI`, M41 was excluded from truth by a different mechanism than the one under dispute. The line stayed checker-green before AND after the R59(b) ruling flipped the underlying convention, in both cases partly by accident.

**Why this matters**: the doc author, the checker, and the reader each believed the claim was about `vm_area` alone. A green checkmark on a claim whose binding drifted is worse than no check — it certifies the wrong proposition. This is the write-side twin of the count-vs-set cancellation this checker's membership mode was built to catch.

**Lesson**: on a line carrying a dependent-count claim, never backtick a cross-interface variable that is not the claim's subject. Reference equations by name (`q41_area_irrig` — a `q`-prefix token does not match the cross-iface regex) or name the second variable in plain prose. The `ac90bf8` rewrite of `module_30.md:25` does exactly this and now binds to `vm_area` alone (NAMED=[vm_area], truth 8, set-check green on merit).

**Mitigation hook**: when editing any line Check 35 evaluates, re-run the checker and confirm the claim's `named` list still contains exactly the intended subject — the probe is three lines of Python against `extract_claims()`.

*Source: 2026-08-14 adversarial review of `7a317ca`; fix landed in `ac90bf8`.*
