#!/usr/bin/env python3
"""Power / MDE figures for arena round 2 (audit/arena_2_prereg.md sec 7).

Every number quoted in sec 7 of the pre-registration is produced here. Rule 4:
no figure without a persisted, re-runnable artifact.

The primary contrast (support type) varies WITHIN item -- the same item is asked
of both arms -- so the test is paired McNemar exact, two-sided, at the item level
(arena_protocol.md invariant 12).

    python3 audit/tools/arena2_power.py            # print the table quoted in the prereg
    python3 audit/tools/arena2_power.py --n 14 30  # per-stratum sizes of amendment 1
    python3 audit/tools/arena2_power.py --selftest # positive + negative controls

Run bare, the output is byte-identical to what sec 7 of the pre-registration quotes
(n = 22 / 11). `--n` prints the same tables for other per-stratum sizes; amendment 1
(audit/arena_2_prereg_amendment_1.md, strata 14 trap + 30 fair) quotes `--n 14 30`.
"""
from __future__ import annotations

import argparse
import math
import sys
from itertools import product

Z95 = 1.959963984540054


def mcnemar_exact_p(b: int, c: int) -> float:
    """Two-sided exact McNemar p. Conditional on b+c, b ~ Binomial(b+c, 1/2)."""
    n_d = b + c
    if n_d == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n_d, i) for i in range(k + 1)) / (2 ** n_d)
    return min(1.0, 2.0 * tail)


def min_one_directional(n_items: int, alpha: float = 0.05) -> int | None:
    """Smallest b with c=0 that reaches significance, or None if unreachable at n_items."""
    for b in range(1, n_items + 1):
        if mcnemar_exact_p(b, 0) <= alpha:
            return b
    return None


def significant_splits(n_items: int, alpha: float = 0.05, max_total: int = 16):
    """Minimal significant (b, c) splits: for each c, the smallest b that reaches alpha."""
    out = []
    for c in range(0, max_total // 2 + 1):
        for b in range(c, n_items - c + 1):
            if b + c > min(max_total, n_items):
                break
            if mcnemar_exact_p(b, c) <= alpha:
                out.append((b, c, mcnemar_exact_p(b, c), (b - c) / n_items))
                break
    return out


def paired_ci_halfwidth(b: int, c: int, n_items: int) -> float:
    """95% CI half-width for the paired proportion difference (b-c)/n.

    SE = sqrt(b + c - (b-c)^2/n) / n  (Agresti's paired-difference SE).
    """
    var = (b + c) - ((b - c) ** 2) / n_items
    var = max(var, 0.0)
    return Z95 * math.sqrt(var) / n_items


def n_for_equivalence_margin(margin: float, psi: float) -> float:
    """Items needed so the CI half-width reaches `margin`, given discordance rate psi.

    half-width ~ z*sqrt(psi*n)/n = z*sqrt(psi/n)  ->  n = psi*(z/margin)^2
    """
    return psi * (Z95 / margin) ** 2


def report(ns: list[int] | None = None) -> int:
    custom = ns is not None
    print("arena round 2 -- MDE table (audit/arena_2_prereg.md sec 7"
          + (" via --n, amendment sizes)" if custom else ")"))
    print("paired McNemar exact, two-sided, alpha = 0.05, per stratum\n")

    for n_items in (ns if custom else (22, 11)):
        b_min = min_one_directional(n_items)
        print(f"n = {n_items} items per stratum")
        print(f"  minimum one-directional discordance (c=0): b = {b_min}"
              f"  -> p = {mcnemar_exact_p(b_min, 0):.4f}"
              f"  = {b_min / n_items:.1%} of items")
        print(f"  one below that:            b = {b_min - 1}"
              f"  -> p = {mcnemar_exact_p(b_min - 1, 0):.4f}  (not significant)")
        print("  minimal significant splits with noise in both directions:")
        for b, c, p, delta in significant_splits(n_items):
            if c == 0:
                continue
            print(f"    {b:2d} vs {c:<2d} -> p = {p:.4f}   net delta = {delta:+.1%}")
        print()

    print("nearby splits that do NOT reach significance (the boundary is steep):")
    for b, c in ((5, 0), (9, 2), (10, 3), (7, 1)):
        print(f"    {b:2d} vs {c:<2d} -> p = {mcnemar_exact_p(b, c):.4f}")
    print()

    for n_eq in (ns if custom else (22,)):
        print(f"equivalence: 95% CI half-width on the paired difference, n = {n_eq}")
        for b, c in ((0, 0), (1, 1), (2, 2), (3, 3)):
            print(f"    discordant {b}/{c} -> half-width = {paired_ci_halfwidth(b, c, n_eq):.1%}")
        print()

    print("items per stratum needed to reach a given equivalence margin:")
    for margin in (0.10, 0.15):
        for psi in (0.10, 0.20):
            n = n_for_equivalence_margin(margin, psi)
            print(f"    margin {margin:.0%}, discordance {psi:.0%} -> n ~ {n:.0f} items"
                  f"  ({n * 4:.0f} answers at 4 cells x 1 rep)")
    return 0


def selftest() -> int:
    fails = []

    def check(name, got, want, tol=1e-9):
        ok = abs(got - want) <= tol if isinstance(want, float) else got == want
        if not ok:
            fails.append(f"{name}: got {got!r}, want {want!r}")

    # POSITIVE controls -- values hand-derived from the binomial, independent of the code path.
    # b=6, c=0: 2 * (1/2)^6 = 0.03125
    check("mcnemar(6,0)", mcnemar_exact_p(6, 0), 2 * 0.5 ** 6)
    # b=5, c=0: 2 * (1/2)^5 = 0.0625  -- the first size that FAILS at alpha=.05
    check("mcnemar(5,0)", mcnemar_exact_p(5, 0), 2 * 0.5 ** 5)
    # b=8, c=1: 2 * (C(9,0)+C(9,1))/2^9 = 2*10/512
    check("mcnemar(8,1)", mcnemar_exact_p(8, 1), 2 * 10 / 512)
    # b=9, c=2: 2 * (1+11+55)/2^11 = 2*67/2048  -- NOT significant, guards the boundary
    check("mcnemar(9,2)", mcnemar_exact_p(9, 2), 2 * 67 / 2048)
    check("mcnemar(0,0)", mcnemar_exact_p(0, 0), 1.0)
    check("symmetry", mcnemar_exact_p(7, 2), mcnemar_exact_p(2, 7))

    # The threshold the prereg quotes.
    check("min_one_directional(22)", min_one_directional(22), 6)
    check("min_one_directional(11)", min_one_directional(11), 6)
    # Amendment 1 sizes: the minimum b does not depend on n (it is a binomial tail
    # in b alone), so it stays 6 -- what changes is the FRACTION of the stratum.
    check("min_one_directional(14)", min_one_directional(14), 6)
    check("min_one_directional(30)", min_one_directional(30), 6)
    # n=5 cannot reach alpha=.05 at all -- an MDE floor, not a small MDE.
    check("min_one_directional(5)", min_one_directional(5), None)

    # NEGATIVE control: a broken test that ignores c would call 9-vs-2 significant.
    if mcnemar_exact_p(9, 2) <= 0.05:
        fails.append("negative control: 9-vs-2 must NOT be significant at alpha=.05")

    # Equivalence arithmetic, checked against the closed form.
    check("n_for_margin(.10,.10)", n_for_equivalence_margin(0.10, 0.10),
          0.10 * (Z95 / 0.10) ** 2)
    hw = paired_ci_halfwidth(1, 1, 22)
    check("halfwidth(1,1,22)", hw, Z95 * math.sqrt(2) / 22)
    if not (0.10 < hw < 0.15):
        fails.append(f"halfwidth(1,1,22) = {hw:.4f} outside the ~13% quoted in the prereg")
    # Amendment 1 sizes, checked against the closed form at b=c=1.
    check("halfwidth(1,1,30)", paired_ci_halfwidth(1, 1, 30), Z95 * math.sqrt(2) / 30)
    check("halfwidth(1,1,14)", paired_ci_halfwidth(1, 1, 14), Z95 * math.sqrt(2) / 14)

    # Monotonicity: more items, tighter interval at fixed discordance.
    if not paired_ci_halfwidth(2, 2, 44) < paired_ci_halfwidth(2, 2, 22):
        fails.append("CI half-width must shrink as n grows at fixed discordance")
    if not paired_ci_halfwidth(2, 2, 30) < paired_ci_halfwidth(2, 2, 14):
        fails.append("CI half-width must shrink from n=14 to n=30 at fixed discordance")

    for f in fails:
        print("FAIL:", f)
    print(f"selftest: {'PASS' if not fails else 'FAIL'} "
          f"({len(fails)} failure(s))")
    return 1 if fails else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--n", nargs="+", type=int, default=None,
                    help="per-stratum item counts to tabulate (default: 22 11, "
                         "the registered sizes, with equivalence at 22 only)")
    args = ap.parse_args()
    return selftest() if args.selftest else report(args.n)


if __name__ == "__main__":
    sys.exit(main())
