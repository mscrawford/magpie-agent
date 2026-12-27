#!/usr/bin/env python3
"""Unit test for build_liveness gate detection: the brace-aware scanner
_gate_intervals and the char-offset gate lookup _gate_chain_at (2026-05-18
char-offset rewrite, pipeline-audit R2-12).

Asserts the scanner resolves the enclosing if/else-if chain for each
calcOutput call in tests/fixtures/gate_sample.R. Covers: ungated calls,
simple `==`, compound `||`, `%in%`, `else`, two-deep nesting, the
string/comment brace traps, a same-line `if(){}else{}` (each branch's call
must get ONLY its own gate - the bug the line-granularity model had), and a
dotted parameter name. Plus direct unit checks of _split_top_level escape
handling (pipeline-audit R2-13).

Run standalone (exit 0 = pass, 1 = fail) or with pytest.
"""
from __future__ import annotations

import sys
from pathlib import Path

AGENT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AGENT_DIR / "scripts"))

from build_liveness import (  # noqa: E402
    _gate_chain_at,
    _gate_intervals,
    _split_top_level,
)

FIXTURE = AGENT_DIR / "tests" / "fixtures" / "gate_sample.R"
LINES = FIXTURE.read_text(encoding="utf-8").splitlines()
INTERVALS = _gate_intervals(LINES)
# _gate_intervals offsets index the length-preserving structure mask, so a
# position found in the raw joined text lines up with them 1:1.
RAW = "\n".join(LINES)

# Expected enclosing-condition chain per calcOutput token, outermost first,
# as (op, param, values) triples.
EXPECTED: dict[str, list[tuple]] = {
    "Ungated": [],
    "SimpleEq": [("eq", "mode", ("n",))],
    "CompoundOr": [("eq", "mode", ("h", "w", "s"))],
    "MembershipIn": [("in", "mode", ("combined", "merged"))],
    "ElseBranch": [("else", None, ())],
    "Nested": [("eq", "dev", ("+special",)), ("eq", "mode", ("n",))],
    "AfterTraps": [],
    # R2-12: a one-line if(){}else{} - each branch's call gets ONLY its own
    # gate, not both. The earlier line-granularity model gave both.
    "SameLineIf": [("eq", "mode", ("n",))],
    "SameLineElse": [("else", None, ())],
    # R2-13: a dotted R identifier (my.param) as the gate parameter.
    "DottedParam": [("eq", "my.param", ("v",))],
}


def _chain_for(token: str) -> list[tuple]:
    needle = 'calcOutput("' + token + '"'
    pos = RAW.find(needle)
    if pos < 0:
        raise AssertionError(f"token not found in fixture: {token}")
    chain = _gate_chain_at(INTERVALS, pos)
    return [(c.get("op"), c.get("param"), tuple(c.get("values") or []))
            for c in chain]


def main() -> int:
    failures: list[str] = []
    for token, want in EXPECTED.items():
        got = _chain_for(token)
        if got != want:
            failures.append(f"  {token}: expected {want}, got {got}")

    # R2-13: _split_top_level must not end a string literal at a
    # backslash-escaped quote, so a separator inside the literal is protected.
    escaped = _split_top_level(r'a = "x\",y", b = 2', ",")
    if escaped != [r'a = "x\",y"', " b = 2"]:
        failures.append(f"  _split_top_level escaped-quote: got {escaped!r}")
    plain = _split_top_level("a, b, c", ",")
    if plain != ["a", " b", " c"]:
        failures.append(f"  _split_top_level plain: got {plain!r}")

    total = len(EXPECTED) + 2
    if failures:
        print(f"gate-detection test FAILED ({len(failures)}/{total}):")
        print("\n".join(failures))
        return 1
    print(f"gate-detection test: {total}/{total} checks OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
