#!/usr/bin/env python3
"""MEASUREMENT: per-doc audit history across the whole round archive.

This is a measurement artifact, not a gate input and not a doc-banner source.
Nothing consumes its output. It exists to answer one question the project has
never answered from its own records: **for each doc, when was it last audited at
claim level, by what kind of pass, and was that pass adversarially refuted?**

WHY IT EXISTS: on 2026-08-03 a tier system was built and withdrawn because it read
three round directories out of ~21 rounds of history, and therefore labelled 40 docs
"never claim-level audited" when every one of them had a per-doc audit artifact. This
script enumerates the archive instead of naming parts of it.

TWO EVIDENCE SOURCES, kept separate so disagreement stays visible:
  A. ARTIFACTS - per-doc files under audit/archive/rounds/*/ (several naming shapes)
  B. LEDGER    - audit/validation_rounds.json, whose `doc_centric_audit` /
                 `stage2_doc_audit` fields carry per-doc severity counts

KNOWN LIMIT, stated up front: the "age against a develop SHA" axis is only partly
derivable. Most rounds record a DATE; only a few record `code_base`. Age is reported in
days-since-audit, with the SHA where one exists and null where it does not. Do not
present a date-derived age as a SHA-anchored one.

SECOND KNOWN LIMIT: the presence of a refutation artifact does NOT mean every finding
in that round was adjudicated. Measured coverage ranges from 11% of a doc's findings to
100%. This script reports refutation as PRESENT/ABSENT only; it does not measure depth.

Usage:  python3 audit/tools/measure_audit_history.py [--json PATH] [--today YYYY-MM-DD]
"""
import json
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

AGENT_DIR = Path(__file__).resolve().parent.parent.parent
ROUNDS = AGENT_DIR / "audit" / "archive" / "rounds"
LEDGER = AGENT_DIR / "audit" / "validation_rounds.json"

# Every per-doc artifact naming shape in the archive. ORDER MATTERS: `verify__<doc>.md`
# also satisfies the lens pattern whenever <doc> is digit-free, so refutation shapes are
# matched first. (That collision is what corrupted the withdrawn 2026-08-03 derivation.)
SHAPES = [
    ("refutation", re.compile(r"^verify__(?P<doc>[a-z0-9_]+)\.md$")),
    ("refutation", re.compile(r"^(?P<doc>[a-z0-9_]+?)_refute\.md$")),
    ("audit", re.compile(r"^(?P<doc>[a-z0-9_]+?)_audit\.md$")),
    ("audit", re.compile(r"^(?P<doc>[a-z0-9_]+?)__(?P<lens>[a-z_]+)\.md$")),
    ("audit", re.compile(r"^(?P<doc>[a-z0-9_]+)\.md$")),
]
ROUND_RE = re.compile(r"^(?:pipeline_)?round(?P<n>\d+)_(?P<kind>\w+)$")

# ---------------------------------------------------------------------------
# RIGOUR LEVEL -- the axis that matters, per Mike 2026-08-03: "just because
# something was audited does not mean it was audited with the same methodology
# and rigour."
#
# Levels are about EVIDENTIAL WEIGHT, not predicted defect rate. Measured: prior
# rigour does NOT predict the depth-audited rate (module_52 was level 2 and came
# in low; module_34 was level 2 and came in at 19-32%). What the level tells you
# is how much a doc's audit record LICENSES.
#
#   3  claims ENUMERATED + adversarially refuted -> yields a RATE (n/N)
#   2  swept + a verify pass ran                 -> yields a SCORE (no denominator)
#   1  swept only, never refuted                 -> yields a SCORE
#   0  never claim-level audited
#
# The 1-vs-3 gap is not scope: R33's module_11 sweep checked attribution sets,
# per-variable citations, equation bodies and the default realization, with greps
# and positive controls -- the same classes R55's five lenses cover. The gap is
# that a sweep SAMPLES a "high-value spine" and scores it, where a depth round
# ENUMERATES every code-checkable claim. A score has no denominator.
#
# Decisive case on record: R37 swept module_34 -> "7/10, MOSTLY ACCURATE".
# R60 enumerated the same doc -> 19-32% of claims defective, 6 Criticals.
ENUMERATED_ROUNDS = {55, 58, 60}   # verified claim counts: 498, 595, 114/210

# Rounds whose artifacts are NOT per-doc claim-level audits. R59 is a split QA
# probe round (ledger type "split_qa_round"; its dir holds answers/ and audits/
# subdirectories, not doc audits) -- counting it would contaminate the level-1
# stratum that Step 1's random draw samples from.
NON_AUDIT_ROUND_KINDS = ("answers", "audits", "calibration", "lenses", "split")


# Artifact stems that abbreviate a doc name. Each mapping was VERIFIED by reading the
# artifact's own header, not inferred from the abbreviation (2026-08-03).
ALIASES = {
    "cdr": "cross_module/circular_dependency_resolution.md",
    "msg": "cross_module/modification_safety_guide.md",
    "nfb": "cross_module/nitrogen_food_balance.md",
    "carbon_balance": "cross_module/carbon_balance_conservation.md",
    "corearch": "core_docs/Core_Architecture.md",
    "qpat": "core_docs/Query_Patterns_Reference.md",
}
SEARCH_DIRS = ("modules", "cross_module", "core_docs", "agent/helpers", "reference")


def doc_path(stem):
    """Map an artifact stem to a repo-relative doc path, or None if no such doc exists.

    The on-disk existence requirement is the guard that rejects artifact names which
    look doc-shaped but name no doc (`qa_audit.md`, `REPORT.md`). A blocklist would be
    defeated by the next round's naming.
    """
    if stem in ALIASES and (AGENT_DIR / ALIASES[stem]).is_file():
        return ALIASES[stem]
    for sub in SEARCH_DIRS:
        cand = f"{sub}/{stem}.md"
        if (AGENT_DIR / cand).is_file():
            return cand
    return None


def scan_artifacts():
    """-> {doc: [event]}, plus the stems that matched a shape but name no doc."""
    events = defaultdict(list)
    unmatched = defaultdict(set)
    for d in sorted(p for p in ROUNDS.iterdir() if p.is_dir()):
        m = ROUND_RE.match(d.name)
        if not m:
            continue
        rnd = int(m["n"])
        # A dir whose kind is answers/audits holds Q&A probe records, not per-doc
        # claim-level audits; including them would inflate the history.
        if m["kind"] in NON_AUDIT_ROUND_KINDS:
            continue
        for f in sorted(x.name for x in d.iterdir() if x.is_file() and x.name.endswith(".md")):
            for shape_kind, rx in SHAPES:
                mm = rx.match(f)
                if not mm:
                    continue
                # KIND COMES FROM THE DIRECTORY, not the filename. A `*_verify/` dir holds
                # plain `module_XX.md` refutation reports; classifying on the filename alone
                # silently demotes them to ordinary audits (measured: 22 refutations -> 8).
                kind = "refutation" if (m["kind"] == "verify" or shape_kind == "refutation") \
                    else "audit"
                stem = mm["doc"]
                dp = doc_path(stem)
                if dp:
                    events[dp].append({"round": rnd, "kind": kind, "dir": d.name, "file": f})
                else:
                    unmatched[d.name].add(stem)
                break
    return events, {k: sorted(v) for k, v in unmatched.items()}


def scan_ledger():
    """-> ({doc: [record]}, {round: {date, code_base}}). Ledger is source B."""
    d = json.loads(LEDGER.read_text())
    per_doc = defaultdict(list)
    meta = {}
    for r in d["rounds"]:
        rnd = r.get("round")
        meta[rnd] = {"date": r.get("date"), "code_base": r.get("code_base")}
        dca = r.get("doc_centric_audit")
        if isinstance(dca, list):
            for e in dca:
                if isinstance(e, dict) and e.get("doc"):
                    per_doc[e["doc"]].append({"round": rnd, "counts": e.get("counts"),
                                              "source": "doc_centric_audit"})
        s2 = r.get("stage2_doc_audit")
        if isinstance(s2, dict):
            for e in (s2.get("per_doc") or []):
                if isinstance(e, dict) and e.get("doc"):
                    per_doc[e["doc"]].append({"round": rnd, "counts": e.get("counts"),
                                              "source": "stage2_doc_audit.per_doc"})
    return per_doc, meta


def main():
    today = date.today()
    if "--today" in sys.argv:
        today = date.fromisoformat(sys.argv[sys.argv.index("--today") + 1])

    art, unmatched = scan_artifacts()
    led, meta = scan_ledger()

    docs = sorted({f"{s}/{p.name}" for s in SEARCH_DIRS
                   for p in (AGENT_DIR / s).glob("*.md")
                   if not p.name.endswith("_notes.md") and p.name != "README.md"})

    out = []
    for dp in docs:
        ev = art.get(dp, [])
        rounds = sorted({e["round"] for e in ev} | {r["round"] for r in led.get(dp, [])})
        refuted_rounds = sorted({e["round"] for e in ev if e["kind"] == "refutation"})
        # rigour is per (doc, round): a round may refute some docs and not others
        per_round_rigour = {}
        for r in rounds:
            if r in ENUMERATED_ROUNDS:
                per_round_rigour[r] = 3
            elif r in refuted_rounds:
                per_round_rigour[r] = 2
            else:
                per_round_rigour[r] = 1
        rigour = max(per_round_rigour.values()) if per_round_rigour else 0
        last = max(rounds) if rounds else None
        last_date = (meta.get(last) or {}).get("date") if last else None
        age = (today - date.fromisoformat(last_date)).days if last_date else None
        out.append({
            "doc": dp,
            "n_rounds": len(rounds),
            "rounds": rounds,
            "last_round": last,
            "last_date": last_date,
            "days_since": age,
            "last_code_base": (meta.get(last) or {}).get("code_base"),
            "refutation_rounds": refuted_rounds,
            "rigour_level": rigour,
            "rigour_by_round": per_round_rigour,
            "rigour_meaning": {3: "enumerated+refuted (a RATE)", 2: "swept+verified (a SCORE)",
                               1: "swept only (a SCORE)", 0: "never claim-level audited"}[rigour],
            "ever_refuted": bool(refuted_rounds),
            "in_ledger": dp in led,
            "artifact_events": len(ev),
        })

    never = [e for e in out if e["n_rounds"] == 0]
    refuted = [e for e in out if e["ever_refuted"]]
    ages = [e["days_since"] for e in out if e["days_since"] is not None]
    summary = {
        "generated": today.isoformat(),
        "docs_in_scope": len(out),
        "with_any_claim_level_audit": len(out) - len(never),
        "never_audited": len(never),
        "never_audited_docs": [e["doc"] for e in never],
        "ever_adversarially_refuted": len(refuted),
        "coverage_note": (
            f"{len(out) - len(never)}/{len(out)} docs have >=1 per-doc audit artifact or "
            f"ledger record. A 0 in never_audited is NOT a claim that the corpus is clean; "
            f"it means every doc has been LOOKED at at least once."),
        "age_days": {"min": min(ages) if ages else None, "max": max(ages) if ages else None,
                     "median": sorted(ages)[len(ages) // 2] if ages else None},
        "sha_anchored_rounds": sorted({r for r, m in meta.items() if m.get("code_base")}),
        "sha_limit": ("Most rounds record only a date. Age below is days-since-audit, NOT "
                      "SHA-anchored drift. Do not report it as the latter."),
        "refutation_limit": ("ever_refuted means a refutation ARTIFACT exists, not that every "
                            "finding was adjudicated: measured coverage ranges 11%-100%."),
        "artifact_stems_naming_no_doc": unmatched,
    }

    path = AGENT_DIR / "audit" / "audit_history_measurement.json"
    if "--json" in sys.argv:
        path = Path(sys.argv[sys.argv.index("--json") + 1])
    path.write_text(json.dumps({"_summary": summary, "docs": out}, indent=1) + "\n")

    print(f"docs in scope            : {summary['docs_in_scope']}")
    print(f"with a claim-level audit : {summary['with_any_claim_level_audit']}")
    print(f"never audited            : {summary['never_audited']}  {summary['never_audited_docs'][:6]}")
    print(f"ever adversarially refuted: {summary['ever_adversarially_refuted']}")
    print(f"age (days since last)    : min {summary['age_days']['min']}, "
          f"median {summary['age_days']['median']}, max {summary['age_days']['max']}")
    print(f"rounds with a code_base SHA: {summary['sha_anchored_rounds']}")
    print(f"stems naming no doc (skipped): "
          f"{sum(len(v) for v in unmatched.values())} across {len(unmatched)} dirs")
    print(f"wrote {path.relative_to(AGENT_DIR)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
