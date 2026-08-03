# Audit history, measured across the whole archive (2026-08-03)

**Status: measurement. Nothing consumes it.** Re-runnable:
`python3 audit/tools/measure_audit_history.py`. Data:
`audit/audit_history_measurement.json`.

**Why it was run.** A trust-tier system built earlier the same day was withdrawn after
adversarial review: it read 3 round directories out of ~21 rounds of history and so
labelled 40 module docs "never claim-level audited" when every one of them had a per-doc
audit artifact. Before deciding whether to rebuild it, the underlying question was worth
answering honestly from the records: **for each doc, when was it last audited, and was
that pass adversarially refuted?**

## Result

```
family              docs   never audited   ever refuted
modules/              46          0             29
cross_module/          6          0              4
core_docs/             7          2              1
agent/helpers/        19         13              0
reference/            10          8              0
                    ----        ---            ---
                      88         23             34
```

**Two findings, and the second is the important one.**

### 1. Module docs are not cold. They are STALE.

All 46 have had at least one claim-level audit; 29 have an adversarial refutation
artifact. What varies is *age*:

```
36 of 46 module docs   last audited 65 days ago   (R30-R38, 2026-05-29/30)
 9 of 46               last audited 17-19 days ago (R54/R55/R58)
 1 (module_34)         R60 - undated, because R60 is not in validation_rounds.json
```

So the axis both reviewers recommended is the right one: **audit AGE, not
audited-vs-never.** The withdrawn system's binary did not exist in the data.

### 2. The genuinely never-audited surface is the INSTRUCTION layer, not the docs.

23 docs have no claim-level audit of any kind. None of them is a module doc. They are
the helper and reference files — **the surface AGENT.md auto-loads to shape the agent's
own behaviour**:

- `agent/helpers/verifiers.md` — the 22 anti-confabulation MANDATEs, auto-loaded on
  every question naming a GAMS variable, equation, realization or default
- `agent/helpers/realization_selection.md`, `modification_impact_analysis.md`,
  `scenario_carbon_pricing.md`, `scenario_diet_change.md`, `debugging_gams_errors.md`,
  `interpreting_outputs.md`, `adding_new_crop.md`, and 6 more
- `core_docs/Response_Guidelines.md`, `core_docs/Bug_Taxonomy.md`
- 8 of 10 `reference/` files, including `Verification_Protocol.md` and 4 `GAMS_*.md`

Every audit campaign this project has run has pointed at the *answer* surface. The
*instruction* surface has never been checked against code at claim level.

**One consequence worth flagging, as a hypothesis rather than a finding.** Arena 1A
measured `verifiers.md` against a placebo stub and found no marginal effect (underpowered
— see `arena_rounds.json`). The standard reading is "the rules do not change behaviour."
An untested alternative: **the file has never been audited for accuracy.** A rule that
misstates a code fact would produce a null as readily as a rule that is ignored. Nothing
here decides between those; auditing it would.

## Limits — read before quoting any of this

- **Age is date-derived, not SHA-anchored.** Only rounds 52-56 record a `code_base`
  SHA. "65 days" means 65 days of calendar drift, not a measured diff against develop.
  Do not report it as the latter.
- **`ever_refuted` means a refutation ARTIFACT EXISTS.** It does not mean every finding
  was adjudicated. Measured coverage of individual verify files ranges from 11% of a
  doc's findings to 100%. This is a presence flag, not a depth measure.
- **An audit is not a clean bill.** "0 never audited" among module docs says every doc
  has been *looked at* once, not that its defects were found or fixed. R54 and R55 found
  9-month-old Criticals in docs that had been swept repeatedly.
- **Six artifact stems are abbreviations** (`cdr`, `msg`, `nfb`, `carbon_balance`,
  `corearch`, `qpat`). Each mapping was verified by reading the artifact's own header,
  not inferred. Two stems (`qa`, `qa_answers`) name no doc and are skipped; they are
  reported in `_summary.artifact_stems_naming_no_doc` rather than dropped silently.
- **Rounds whose directory kind is `answers`/`audits`/`lenses`/`calibration` are
  excluded** — those hold Q&A probe records, not per-doc claim-level audits. Including
  them would inflate the history.

## What this implies for the withdrawn tier system

The idea was right and the implementation was wrong in a way that matters: it asked
*whether* a doc had been audited, when the data only supports *when*. A rebuild should
key on age against a SHA (which requires rounds to start recording `code_base`
consistently — five of ~21 do), and should not use a green/cold badge at all, since tier
and measured defect density ran in opposite directions on this corpus.

**And it should probably not target module docs first.** On this measurement the
untouched surface is the instruction layer, which is loaded into sessions automatically
and has never been checked.
