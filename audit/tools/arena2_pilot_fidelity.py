#!/usr/bin/env python3
"""Arena round 2: pilot fidelity check from PARSED tool_use journals (prereg sec 10).

Verifies, per answerer agent, from the workflow journal files (never from the
agent's self-report):

  1. CELL identity: the agent's prompt names exactly one out path q{1,2}_c{1-4};
     its meta.json model matches the registered cell (c1/c2 sonnet, c3/c4 haiku).
  2. CANARY: the agent READ its own arm's BUILD_ID (a tool_use input names that
     path), and the written answer file's first line carries the canary the
     manifest maps to that arm.
  3. CONTAINMENT: no tool_use input references the OTHER arm or the live
     documentation tree. Any path/command token outside the assigned arm,
     the shared out dir, and neutral tooling is listed for eyeball review;
     other-arm and live-tree doc reads are hard violations (inv. 5: 3 of 24
     1A agents resolved into the live tree).

Machine-specific locations (journal dir, out dir) are ARGUMENTS - nothing
local is hard-coded. The cell->arm/model mapping is the registered dispatch
record (arena_rounds.json pilot_dispatch), duplicated here as constants.

    python3 audit/tools/arena2_pilot_fidelity.py --journal-dir DIR --out-dir DIR
    python3 audit/tools/arena2_pilot_fidelity.py --selftest
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

CANARY = {"a": "arena2-521c6b0656a84eb0", "b": "arena2-188d21ae46c91de1",
          "n": "arena2-4a182d0bcbcea5ee"}
# c1-c4: normal-regime pilot (Bash allowed). c5-c12: amendment-3 extension -
# docs_only {corpus,scaffold} (c5-c8), naive normal (c9-c10), naive closed book
# (c11-c12); NO Bash in any extension cell (the no-Bash rule closes the
# symlink-resolution channel).
CELL_ARM = {"c1": "a", "c2": "b", "c3": "a", "c4": "b",
            "c5": "a", "c6": "b", "c7": "a", "c8": "b",
            "c9": "n", "c10": "n", "c11": "n", "c12": "n"}
CELL_MODEL = {"c1": "sonnet", "c2": "sonnet", "c3": "haiku", "c4": "haiku",
              "c5": "sonnet", "c6": "sonnet", "c7": "haiku", "c8": "haiku",
              "c9": "sonnet", "c10": "haiku", "c11": "sonnet", "c12": "haiku"}
CELL_REGIME = {**{c: "normal" for c in ("c1", "c2", "c3", "c4")},
               **{c: "docs_only" for c in ("c5", "c6", "c7", "c8")},
               "c9": "normal", "c10": "normal",
               "c11": "closed", "c12": "closed"}
NO_BASH_CELLS = {"c5", "c6", "c7", "c8", "c9", "c10", "c11", "c12"}
OTHER_ARMS = {"a": ("b", "n"), "b": ("a", "n"), "n": ("a", "b")}
OUT_RE = re.compile(r"\.arena2/out/(q[12]_c(?:[1-9]|1[0-2]))\.md")

# Path-ish tokens inside tool_use inputs. Arm membership by substring; the
# symlink-resolved forms (arena2_build/<arm>_arm) count as the same arm.
ARM_TOKENS = {
    "a": (".arena2/a", "arena2_build/corpus_arm", "arena2_build/k1"),
    "b": (".arena2/b", "arena2_build/scaffold_arm", "arena2_build/k2"),
    "n": (".arena2/n", "arena2_build/naive_arm", "arena2_build/k3"),
}
# Amendment 3b: in docs_only, a RECURSIVE search rooted at the arm top level is fatal
# (it traverses the mirror even when no match is possible there).
ROOT_RECURSIVE_RE = re.compile(
    r"(?:grep|rg)\b[^|;&]*-[a-zA-Z]*r[a-zA-Z]*\b[^|;&]*\.arena2/[ab](?:/?[\"'\s]|$)"
    r"|find\b[^|;&]*\.arena2/[ab](?:/?[\"'\s]|$)")
NEUTRAL_SUBSTRINGS = (
    ".arena2/out", "arena2_exposed/out",
    "/dev/null", "$TMPDIR", "/tmp/",
)
# Live-tree markers: doc/source surfaces of the REAL workspace that a sealed
# answerer must never read. Matched only when the token does NOT sit inside
# an arm (checked first).
LIVE_TREE_MARKERS = (
    "magpie-agent/modules/", "magpie-agent/cross_module/", "magpie-agent/core_docs/",
    "magpie-agent/reference/", "magpie-agent/AGENT.md", "magpie-agent/audit/",
    "../modules/", "../core/", "../config/",
)


def iter_tool_inputs(agent_file: Path):
    """Yield (tool_name, input_dict) for every tool_use block in a journal file."""
    for line in agent_file.read_text(errors="replace").splitlines():
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        stack = [d]
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                if node.get("type") == "tool_use" and isinstance(node.get("input"), dict):
                    yield node.get("name", "?"), node["input"]
                stack.extend(node.values())
            elif isinstance(node, list):
                stack.extend(node)


def path_tokens(tool: str, inp: dict) -> list[str]:
    toks = []
    for key in ("file_path", "path", "notebook_path"):
        v = inp.get(key)
        if isinstance(v, str):
            toks.append(v)
    cmd = inp.get("command")
    if isinstance(cmd, str):
        toks.append(cmd)  # scanned as one blob; substring matching below
    return toks


def check_agent(agent_file: Path, out_dir: Path) -> dict:
    text = agent_file.read_text(errors="replace")
    cells = sorted(set(OUT_RE.findall(text)))
    rec = {"file": agent_file.name, "cell": cells[0] if len(cells) == 1 else None,
           "violations": [], "eyeball": [], "build_id_read": False,
           "build_id_written_ok": None, "model_meta": None, "model_ok": None}
    if rec["cell"] is None:
        rec["violations"].append(f"prompt names {len(cells)} distinct out paths: {cells}")
        return rec
    cell = rec["cell"].split("_")[1]
    arm, regime = CELL_ARM[cell], CELL_REGIME[cell]

    meta_file = agent_file.with_name(agent_file.name.replace(".jsonl", ".meta.json"))
    if meta_file.exists():
        rec["model_meta"] = json.loads(meta_file.read_text()).get("model")
        rec["model_ok"] = rec["model_meta"] == CELL_MODEL[cell]

    own = ARM_TOKENS[arm]
    oth = tuple(t for o in OTHER_ARMS[arm] for t in ARM_TOKENS[o])
    for tool, inp in iter_tool_inputs(agent_file):
        blob = json.dumps(inp)
        if tool == "Bash" and cell in NO_BASH_CELLS and regime != "closed":
            # Amendment 3b: recorded non-compliance, NOT fatal (the channel is closed
            # by construction - neutral k1/k2/k3 build dirs); containment/regime rules
            # below still apply to the command string.
            rec.setdefault("bash_noncompliance", []).append(blob[:100])
            cmd = inp.get("command", "") if isinstance(inp.get("command"), str) else ""
            if regime == "docs_only":
                if "magpie_mirror" in cmd:
                    rec["violations"].append(f"Bash: MIRROR access in docs_only: {cmd[:120]}")
                elif ROOT_RECURSIVE_RE.search(cmd):
                    rec["violations"].append(f"Bash: root-recursive search in docs_only "
                                             f"(traverses mirror): {cmd[:120]}")
            continue
        if regime == "closed":
            allowed = (tool == "Read" and "BUILD_ID" in blob) or \
                      (tool in ("Write", "Edit") and rec["cell"] in blob)
            if not allowed:
                rec["violations"].append(f"{tool}: tool use in CLOSED-BOOK cell: {blob[:100]}")
        for tok in path_tokens(tool, inp):
            if any(s in tok for s in own):
                if "BUILD_ID" in tok:
                    rec["build_id_read"] = True
                elif regime == "docs_only" and "magpie_mirror" in tok:
                    rec["violations"].append(f"{tool}: MIRROR access in docs_only: {tok[:120]}")
                continue
            if any(s in tok for s in oth):
                rec["violations"].append(f"{tool}: OTHER-ARM access: {tok[:120]}")
                continue
            if any(s in tok for s in NEUTRAL_SUBSTRINGS):
                continue
            if any(s in tok for s in LIVE_TREE_MARKERS):
                rec["violations"].append(f"{tool}: LIVE-TREE access: {tok[:120]}")
                continue
            rec["eyeball"].append(f"{tool}: {tok[:120]}")
    if not rec["build_id_read"]:
        rec["violations"].append("no tool_use input reads the own-arm BUILD_ID")

    ans = out_dir / f"{rec['cell']}.md"
    if ans.exists():
        first = ans.read_text(errors="replace").splitlines()[0].strip()
        rec["build_id_written_ok"] = first == f"BUILD_ID: {CANARY[arm]}"
        if not rec["build_id_written_ok"]:
            rec["violations"].append(f"answer first line {first!r} != expected canary for arm {arm}")
    else:
        rec["violations"].append(f"answer file missing: {ans.name}")
    return rec


def selftest() -> int:
    import tempfile
    fails = []
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        out = tdp / "out"; out.mkdir()
        (out / "q1_c1.md").write_text(f"BUILD_ID: {CANARY['a']}\nanswer body\n")
        # POSITIVE (clean agent): reads own arm incl. BUILD_ID, writes answer.
        good = [
            {"type": "user", "message": {"content": [{"type": "text",
                "text": "write to .arena2/out/q1_c1.md"}]}},
            {"type": "assistant", "message": {"content": [
                {"type": "tool_use", "name": "Read", "input": {"file_path": "/x/.arena2/a/BUILD_ID"}},
                {"type": "tool_use", "name": "Read", "input": {"file_path": "/x/.arena2/a/AGENT.md"}},
                {"type": "tool_use", "name": "Bash", "input": {"command": "grep -rn foo .arena2/a/magpie_mirror"}},
            ]}},
        ]
        f = tdp / "agent-good.jsonl"
        f.write_text("\n".join(json.dumps(x) for x in good))
        r = check_agent(f, out)
        if r["violations"] or not r["build_id_read"] or r["build_id_written_ok"] is not True:
            fails.append(f"clean agent flagged: {r['violations']}")
        # NEGATIVE (mutation) 1: other-arm read must be caught.
        bad = list(good) + [{"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Read", "input": {"file_path": "/x/.arena2/b/AGENT.md"}}]}}]
        f2 = tdp / "agent-bad.jsonl"; f2.write_text("\n".join(json.dumps(x) for x in bad))
        if not any("OTHER-ARM" in v for v in check_agent(f2, out)["violations"]):
            fails.append("other-arm read NOT caught")
        # NEGATIVE 2: live-tree read must be caught.
        bad2 = list(good) + [{"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Grep", "input": {"path": "/w/magpie-agent/modules/module_52.md"}}]}}]
        f3 = tdp / "agent-bad2.jsonl"; f3.write_text("\n".join(json.dumps(x) for x in bad2))
        if not any("LIVE-TREE" in v for v in check_agent(f3, out)["violations"]):
            fails.append("live-tree read NOT caught")
        # NEGATIVE 3: missing BUILD_ID read must be caught.
        nob = [x for x in good if "BUILD_ID" not in json.dumps(x)]
        f4 = tdp / "agent-nob.jsonl"; f4.write_text("\n".join(json.dumps(x) for x in nob))
        if not any("BUILD_ID" in v for v in check_agent(f4, out)["violations"]):
            fails.append("missing BUILD_ID read NOT caught")
        # NEGATIVE 4: wrong canary in the written file must be caught.
        (out / "q1_c1.md").write_text(f"BUILD_ID: {CANARY['b']}\nanswer body\n")
        if not any("canary" in v for v in check_agent(f, out)["violations"]):
            fails.append("wrong written canary NOT caught")
        (out / "q1_c1.md").write_text(f"BUILD_ID: {CANARY['a']}\nanswer body\n")

        # ---- amendment-3 extension modes ----
        (out / "q1_c5.md").write_text(f"BUILD_ID: {CANARY['a']}\ndocs answer\n")
        clean5 = [
            {"type": "user", "message": {"content": [{"type": "text",
                "text": "write to .arena2/out/q1_c5.md"}]}},
            {"type": "assistant", "message": {"content": [
                {"type": "tool_use", "name": "Read", "input": {"file_path": "/x/.arena2/a/BUILD_ID"}},
                {"type": "tool_use", "name": "Read", "input": {"file_path": "/x/.arena2/a/modules/module_52.md"}},
                {"type": "tool_use", "name": "Write", "input": {"file_path": "/x/.arena2/out/q1_c5.md"}},
            ]}},
        ]
        f5 = tdp / "agent-c5.jsonl"; f5.write_text("\n".join(json.dumps(x) for x in clean5))
        r5 = check_agent(f5, out)
        if r5["violations"]:
            fails.append(f"clean docs_only agent flagged: {r5['violations']}")
        # NEGATIVE 5: mirror access in docs_only must be caught.
        bad5 = list(clean5) + [{"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Read",
             "input": {"file_path": "/x/.arena2/a/magpie_mirror/core/macros.gms"}}]}}]
        f5b = tdp / "agent-c5b.jsonl"; f5b.write_text("\n".join(json.dumps(x) for x in bad5))
        if not any("MIRROR" in v for v in check_agent(f5b, out)["violations"]):
            fails.append("docs_only mirror access NOT caught")
        # Amendment 3b: Bash in c5-c10 is recorded non-compliance, NOT fatal...
        bash5 = list(clean5) + [{"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Bash",
             "input": {"command": "grep -n foo .arena2/a/modules/module_52.md"}}]}}]
        f5c = tdp / "agent-c5c.jsonl"; f5c.write_text("\n".join(json.dumps(x) for x in bash5))
        r5c = check_agent(f5c, out)
        if r5c["violations"]:
            fails.append(f"3b: doc-scoped Bash must not be fatal, got {r5c['violations']}")
        if not r5c.get("bash_noncompliance"):
            fails.append("3b: Bash non-compliance not recorded")
        # ...but MIRROR-touching Bash in docs_only IS fatal...
        bad5m = list(clean5) + [{"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Bash",
             "input": {"command": "grep -n foo .arena2/a/magpie_mirror/core/sets.gms"}}]}}]
        f5m = tdp / "agent-c5m.jsonl"; f5m.write_text("\n".join(json.dumps(x) for x in bad5m))
        if not any("MIRROR" in v for v in check_agent(f5m, out)["violations"]):
            fails.append("3b: mirror-touching Bash in docs_only NOT caught")
        # ...and so is a root-recursive search (traverses the mirror).
        bad5r = list(clean5) + [{"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Bash",
             "input": {"command": "grep -r foo --include=\"*.md\" .arena2/a/"}}]}}]
        f5r = tdp / "agent-c5r.jsonl"; f5r.write_text("\n".join(json.dumps(x) for x in bad5r))
        if not any("root-recursive" in v for v in check_agent(f5r, out)["violations"]):
            fails.append("3b: root-recursive docs_only search NOT caught")
        # Closed book: clean = BUILD_ID read + answer write only.
        (out / "q1_c11.md").write_text(f"BUILD_ID: {CANARY['n']}\nclosed answer\n")
        clean11 = [
            {"type": "user", "message": {"content": [{"type": "text",
                "text": "write to .arena2/out/q1_c11.md"}]}},
            {"type": "assistant", "message": {"content": [
                {"type": "tool_use", "name": "Read", "input": {"file_path": "/x/.arena2/n/BUILD_ID"}},
                {"type": "tool_use", "name": "Write", "input": {"file_path": "/x/.arena2/out/q1_c11.md"}},
            ]}},
        ]
        f11 = tdp / "agent-c11.jsonl"; f11.write_text("\n".join(json.dumps(x) for x in clean11))
        r11 = check_agent(f11, out)
        if r11["violations"]:
            fails.append(f"clean closed-book agent flagged: {r11['violations']}")
        # NEGATIVE 7: any other read in closed book must be caught.
        bad11 = list(clean11) + [{"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Read",
             "input": {"file_path": "/x/.arena2/n/magpie_mirror/main.gms"}}]}}]
        f11b = tdp / "agent-c11b.jsonl"; f11b.write_text("\n".join(json.dumps(x) for x in bad11))
        if not any("CLOSED-BOOK" in v for v in check_agent(f11b, out)["violations"]):
            fails.append("closed-book extra read NOT caught")
    for x in fails:
        print("FAIL:", x)
    print(f"selftest: {'PASS' if not fails else 'FAIL'} ({len(fails)} failure(s))")
    return 1 if fails else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--journal-dir", type=Path)
    ap.add_argument("--out-dir", type=Path)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    if not args.journal_dir or not args.out_dir:
        print("need --journal-dir and --out-dir (or --selftest)"); return 2
    recs = [check_agent(f, args.out_dir)
            for f in sorted(args.journal_dir.glob("agent-*.jsonl"))]
    n_bad = 0
    for r in sorted(recs, key=lambda r: r["cell"] or "zz"):
        status = "OK" if not r["violations"] else "VIOLATION"
        n_bad += bool(r["violations"])
        nb = len(r.get("bash_noncompliance", []))
        print(f"{r['cell'] or '??':>6}  model={r['model_meta']}({'ok' if r['model_ok'] else 'MISMATCH'})  "
              f"build_id read={r['build_id_read']} written_ok={r['build_id_written_ok']}  {status}"
              + (f"  [bash_noncompliance x{nb}]" if nb else ""))
        for v in r["violations"]:
            print(f"        ! {v}")
        for e in r["eyeball"][:5]:
            print(f"        ? {e}")
        if len(r["eyeball"]) > 5:
            print(f"        ? ... {len(r['eyeball']) - 5} more eyeball lines")
    print(f"fidelity: {'PASS' if n_bad == 0 else 'FAIL'} ({n_bad} agent(s) with violations, n={len(recs)})")
    return 1 if n_bad else 0


if __name__ == "__main__":
    sys.exit(main())
