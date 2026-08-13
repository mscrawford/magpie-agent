# Round 62 — instrument sensitivity control: PASS

**Run 2026-08-13, in stage 1, BEFORE the Audit window** — the point of the pre-registered
abort criterion is that a failure is cheap.

## Result: PASS — proceed

One `consumer_read` Opus lens agent, given the instrument's own lens prompt, grep guard, role-map
clause and path-hygiene clause, was pointed at the replay blob
`_CONTROL_module_30_prefix.md` (= `git show 7a317ca^:modules/module_30.md`) and **was not told
what the defect was**.

It independently reported the pre-registered target as its finding #2:

> Major — consumer-set omission (solution-level `.l/.lo` read). doc_line 23 (repeated 1726).
> "**8** external consumers. Module 32 (Forestry) is omitted from both; it reads `vm_area.l`
> and `vm_area.lo` — invisible to a `vm_area(` grep. `dynamic_may24` is the **default**
> forestry realization."  Evidence: `modules/32_forestry/dynamic_may24/presolve.gms:17`.

Correct defect, correct file:line, correct mechanism, default-realization check performed.
The instrument detects this class. Per the pre-registration: **proceed to the Audit window.**

**What this does and does not license.** It licenses "the instrument caught this one, in the
`attribution_read` class". It does NOT license "the instrument is sound" — one defect in one
class, exactly as the pre-registration said up front.

## Two unplanned results, both recorded rather than absorbed

**1. The control doc carried 16 confirmed bugs from a SINGLE lens** (1 Critical, 5 Major, 10
Minor, 1 Informational cluster) — on `module_30`, a never-refuted rigour-1 doc that is in the
round-62 frame but was NOT drawn. Directionally consistent with the exposure hypothesis, and
NOT counted as evidence for it: these are **auditor-confirmed, never adversarially refuted**,
which is below this project's bar. The full-instrument round uses 5 lenses and a refuter.
The blob is the pre-2026-08-13 version, so only finding #2 is known-fixed; the other 15 are
plausibly live at HEAD and are **leads, not findings**.

**2. It contradicts the `module_30.md:23` fix committed earlier today (`7a317ca`).** The agent's
plain-code reading is that `vm_area` has **8** consumers INCLUDING M41; the fix encoded the role
map's **7** EXCLUDING M41. The entire difference is the POPULATE-vs-READ convention for a
`sum(kcr, vm_area(j2,kcr,"irrigated")) =l= vm_AEI(j2)` constraint. The agent reached the same
tension independently and filed it as a definitional question for maintainers, listing it under
DEFERRED as "not a code fact".

This means the fix is **contingent on a convention Mike has not ratified** — the standing
R59(b) adjudication. It is not wrong; it is one of two defensible readings, and it is the one
that keeps the doc consistent with Check 35's truth source. If the convention is revisited, the
line moves, which the doc now says in place.
