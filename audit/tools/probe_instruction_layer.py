#!/usr/bin/env python3
"""PROBE: point the existing identifier checker at the never-scanned instruction layer.

Measured 2026-08-03 (`audit/audit_history_findings_2026-08-03.md`): 23 docs have never
had a claim-level audit, and none of them is a module doc. They are `agent/helpers/`,
`reference/` and 2 `core_docs/` — the surface AGENT.md auto-loads to shape the agent's
own behaviour, including `verifiers.md` itself.

MECHANICAL COVERAGE IS SPLIT, and an earlier draft of this file got it wrong by
generalising from one checker to all of them. Corrected 2026-08-03:
  - IDENTIFIER EXISTENCE is NOT checked there. `check_gams_variables` globs `module_*.md`
    inside `DOCS_DIR = AGENT_DIR/"modules"`, so helper files are invisible to it. (12 other
    checkers hardcode the same DOCS_DIR.)
  - CITATIONS ARE checked there. `check_gams_citations_impl.py` was extended in R5
    (2026-05-24) to scan `agent/helpers/`, `agent/commands/`, `reference/`, `core_docs/`
    and `AGENT.md`, precisely because 80% of 151 historical file:line drift bugs sat in
    non-module docs. Two of the gate's standing warnings are in `agent/helpers/`.
So "never audited" means never CLAIM-LEVEL audited, not never scanned.

This probe REUSES that checker's own validated machinery (`build_gams_index`, `DOC_VAR_RE`,
`filter_doc_vars`, `collect_per_doc_allow`) rather than reimplementing the extraction —
a fresh reimplementation would be a new instrument needing its own validation, and the
point here is to ask what the EXISTING instrument would have found.

It is a probe, not a gate check: read-only, wired to nothing.

POSITIVE CONTROL IS MANDATORY AND RUNS FIRST. A zero-finding result is otherwise
ambiguous between "the surface is clean" and "the probe is broken" — that ambiguity is
exactly what this repo's convention requires disambiguating before any corpus run.

Usage:  python3 audit/tools/probe_instruction_layer.py
"""
import importlib.util
import re
import sys
from pathlib import Path

AGENT_DIR = Path(__file__).resolve().parent.parent.parent
CHECKER = AGENT_DIR / "scripts" / "check_gams_variables.py"

# The never-audited instruction surface, per the 2026-08-03 measurement.
TARGET_DIRS = ("agent/helpers", "reference", "core_docs")


def load_checker():
    spec = importlib.util.spec_from_file_location("cgv", CHECKER)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["cgv"] = mod
    spec.loader.exec_module(mod)
    return mod


def scan_text(cgv, text, gams_index):
    """Apply the checker's own pipeline to one document's text."""
    doc_vars = set(cgv.DOC_VAR_RE.findall(text))
    allow = cgv.collect_per_doc_allow(text)
    missing = cgv.filter_doc_vars(text, doc_vars - gams_index, allow)
    return len(doc_vars), missing


# ---------------------------------------------------------------------------
# PROBE B: citations to the repo's OWN files (.py/.sh/.js/.yml/.json).
#
# `check_gams_citations_impl.py` validates citations whose target is a MAgPIE
# GAMS file. It does not validate a citation whose target is a file in THIS
# repo. So a doc that says `scripts/foo.py:100-120` is asserting a checkable
# fact that nothing checks -- and the MANDATE inventory found a live instance:
# `agent/helpers/verifiers.md:254` cites `scripts/check_gams_citations_impl.py:760-783`
# where the block actually sits at :761-785.
#
# This is a genuine coverage gap, distinct from the module-doc scoping gap.
# ---------------------------------------------------------------------------
SELF_CITE_RE = re.compile(
    r"(?P<path>(?:[A-Za-z0-9_.\-]+/)*[A-Za-z0-9_.\-]+\.(?:py|sh|js|ya?ml|json))"
    r":(?P<start>\d+)(?:-(?P<end>\d+))?\b"
)
SELF_CITE_DIRS = ("agent/helpers", "agent/commands", "reference", "core_docs")


def check_self_citation(text):
    """-> (n_resolved, n_skipped, skipped_samples, [ (cite, reason) ]).

    n_skipped is load-bearing: a probe that silently drops what it cannot resolve
    reports a tiny denominator and a clean result, which reads as "checked and fine"
    when it means "barely looked". Skipped items are counted and sampled, not dropped.
    """
    out, n, skipped, samples = [], 0, 0, []
    for m in SELF_CITE_RE.finditer(text):
        rel, start = m["path"], int(m["start"])
        end = int(m["end"]) if m["end"] else start
        target = AGENT_DIR / rel
        # Only adjudicate paths that mean THIS repo. A path resolving nowhere may be
        # MAgPIE-side, home-relative, or illustrative -- reporting it as a defect
        # would be a false positive, but dropping it silently hides the denominator.
        if not target.is_file():
            skipped += 1
            if len(samples) < 3:
                samples.append(m.group(0))
            continue
        n += 1
        nlines = len(target.read_text(encoding="utf-8", errors="ignore").splitlines())
        if start < 1 or end > nlines:
            out.append((m.group(0), f"out of range: {rel} has {nlines} lines"))
    return n, skipped, samples, out


def run_probe_b():
    print("\n" + "=" * 68)
    print("PROBE B: citations to this repo's own files (unchecked by any gate)")
    print("=" * 68)

    # positive control: a real file, an impossible line
    ctrl = f"see `audit/tools/probe_instruction_layer.py:999999`"
    n_c, _, _, hits_c = check_self_citation(ctrl)
    if not hits_c:
        print("ABORT: positive control FAILED -- planted out-of-range cite not flagged.")
        return 2
    print("positive control PASSED: planted out-of-range citation was flagged")
    # negative control: a real file, a valid line
    n_n, _, _, hits_n = check_self_citation("see `audit/tools/probe_instruction_layer.py:1`")
    if hits_n:
        print("ABORT: negative control FAILED -- valid citation was flagged.")
        return 2
    print("negative control PASSED: valid citation was not flagged\n")

    total = flagged = scanned = skipped_tot = 0
    findings = []
    skip_samples = []
    for sub in SELF_CITE_DIRS:
        d = AGENT_DIR / sub
        if not d.is_dir():
            continue
        for f in sorted(d.glob("*.md")):
            n, sk, samp, hits = check_self_citation(f.read_text(encoding="utf-8", errors="ignore"))
            scanned += 1
            total += n
            skipped_tot += sk
            skip_samples.extend(samp[:1])
            for cite, why in hits:
                flagged += 1
                findings.append((f"{sub}/{f.name}", cite, why))
    print(f"COVERAGE: {scanned} docs scanned, {total} citations RESOLVED and range-checked, "
          f"{skipped_tot} SKIPPED (path does not resolve inside this repo)")
    if skipped_tot:
        print(f"          skipped sample: {skip_samples[:5]}")
        print(f"          -> the resolved denominator is {total}/{total + skipped_tot}; "
              f"0 findings covers only that share")
    print(f"FLAGGED : {flagged}\n")
    for doc, cite, why in findings:
        print(f"  {doc}")
        print(f"      {cite}  ->  {why}")
    if not findings:
        print("  (none within the covered items)")
    print("\nSCOPE: existence + line-range only. A citation can resolve and still point "
          "at the wrong code.")
    return 0


def main():
    cgv = load_checker()
    print("building GAMS index via the checker's own builder ...")
    idx = cgv.build_gams_index()
    print(f"  GAMS identifiers indexed: {len(idx)}")
    if not idx:
        print("ABORT: empty GAMS index -- the MAgPIE tree is absent or unreadable.")
        print("A run against an empty index would report every identifier as missing.")
        return 2

    # ---- POSITIVE CONTROL (runs before any real scan) ----
    fake = "vm_thisdoesnotexist_probe"
    ctrl_text = f"Some prose mentioning `{fake}` inline.\n"
    n_ctrl, ctrl_missing = scan_text(cgv, ctrl_text, idx)
    if fake not in ctrl_missing:
        print(f"ABORT: positive control FAILED -- planted `{fake}` was not flagged.")
        print("The probe cannot distinguish a clean surface from a broken probe. Stop.")
        return 2
    print(f"positive control PASSED: planted `{fake}` was flagged\n")

    # Negative control: a real identifier must NOT be flagged.
    real = next(iter(sorted(i for i in idx if i.startswith("vm_"))), None)
    if real:
        _, neg = scan_text(cgv, f"Prose mentioning `{real}`.\n", idx)
        if real in neg:
            print(f"ABORT: negative control FAILED -- real `{real}` was flagged as missing.")
            return 2
        print(f"negative control PASSED: real `{real}` was not flagged\n")

    # ---- the real scan ----
    total_ids = total_flagged = scanned = 0
    findings = []
    for sub in TARGET_DIRS:
        d = AGENT_DIR / sub
        if not d.is_dir():
            continue
        for f in sorted(d.glob("*.md")):
            text = f.read_text(encoding="utf-8", errors="ignore")
            n, missing = scan_text(cgv, text, idx)
            scanned += 1
            total_ids += n
            if missing:
                total_flagged += len(missing)
                findings.append((f"{sub}/{f.name}", sorted(missing)))

    print(f"COVERAGE: {scanned} docs scanned, {total_ids} backticked GAMS-shaped "
          f"identifiers evaluated")
    print(f"FLAGGED : {total_flagged} identifier(s) not present in the GAMS index, "
          f"across {len(findings)} doc(s)\n")
    for doc, ids in findings:
        print(f"  {doc}")
        for i in ids:
            print(f"      {i}")
    if not findings:
        print("  (none within the covered items -- NOT a clean bill: this checks "
              "identifier EXISTENCE only, not attribution, defaults or citations)")
    print("\nSCOPE: identifier existence only. A name can exist in MAgPIE and still be "
          "attributed to the wrong module, given a wrong default, or cited at a wrong "
          "line -- none of which this probe can see.")
    return run_probe_b()


if __name__ == "__main__":
    sys.exit(main())
