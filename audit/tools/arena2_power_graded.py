#!/usr/bin/env python3
"""Arena round 2: simulation MDE for the GRADED outcome (prereg sec 7, final paragraph).

The graded outcome is the un-anchored per-answer count of "anything else the code
contradicts" (prereg sec 6), a secondary continuous outcome, paired within item.
The registration obliges a simulation MDE at the final n, recorded in the prereg
BEFORE the pilot dispatches (amendment 1 sec 6.5, A-F12). Rule 4: every figure
quoted there is produced here.

Two details the registration left open are fixed HERE, deterministically, pre-data,
and committed with the figures (the precedent set by arena2_draw.py):

  1. THE TEST. Exact sign-flip permutation on the paired per-item count difference
     D_i = count(corpus_i) - count(scaffold_i): under H0 the two arms are
     exchangeable within pair, so all 2^n sign assignments of |D_i| are equally
     likely. Two-sided p = P(|sum| >= |observed sum|), computed EXACTLY by dynamic
     programming over the integer |D_i| (no Monte Carlo in the p-value; the only
     Monte Carlo is over simulated datasets). Zero differences drop out (a sign
     flip of 0 is the identity), which makes the test conservative when counts
     are sparse -- visible in the rho=1.0 calibration column of the report.
  2. THE DATA-GENERATING MODEL for power. Per item i a latent rate lambda_i,
     SHARED by both arms (that is what pairing buys); scaffold count ~
     Poisson(lambda_i), corpus count ~ Poisson(rho * lambda_i); effect = rate
     ratio rho. Heterogeneity variants: "poisson" (lambda_i = lambda, none) and
     "nb" (lambda_i ~ Gamma(shape 1, mean lambda) -- exponential mixing, i.e. a
     geometric/NB marginal, a deliberately strong overdispersion stress).

The per-answer base rate lambda is NOT known for round 2 -- the only measured
anchors are from round 1A (arena_1a_regrade.md sec 5): 261 raw grader flags over
77 answers ~ 3.4/answer (an UNVERIFIED candidate pool, "certainly contains false
positives") and 6 mechanically certain fabrications over 104 answers ~ 0.06/answer
(a floor). The MDE is therefore reported as a CURVE over lambda spanning those
anchors, never a point.

    python3 audit/tools/arena2_power_graded.py            # the table quoted in the prereg
    python3 audit/tools/arena2_power_graded.py --n 14 27  # explicit per-stratum sizes
    python3 audit/tools/arena2_power_graded.py --selftest # positive + negative controls

Power at each grid cell is estimated from R = 1500 simulated datasets (MC SE at
power 0.8 ~ 1.0 pp); seeds are fixed per cell, so the bare run is deterministic.
MDE = rate ratio at 80% power, alpha = 0.05 two-sided, linear interpolation on
the rho grid; also expressed as delta = lambda*(rho-1) added defects per answer.
"""
from __future__ import annotations

import argparse
import math
import random
import sys
import zlib

ALPHA = 0.05
POWER_TARGET = 0.80
R_DEFAULT = 1500
BASE_SEED = 20260826

# lambda grid: anchored below by 1A's mechanically-certain floor (6/104 = 0.06),
# above by 1A's raw un-anchored flag pool (261/77 = 3.4, unverified); two interior
# points. The as-graded round-2 rate is unknown and will sit somewhere in between.
LAMBDAS = (0.06, 0.5, 1.5, 3.4)
RHOS = (1.0, 1.25, 1.5, 2.0, 3.0, 4.0, 6.0)  # rho=1.0 = attained type-I (calibration)
DISPERSIONS = ("poisson", "nb")


def perm_p(diffs: list[int]) -> float:
    """Exact two-sided sign-flip permutation p for paired integer differences."""
    ds = [abs(d) for d in diffs if d != 0]
    t = abs(sum(diffs))
    if not ds:
        return 1.0
    probs = [1.0]
    offset = 0  # probs[i] = P(sum = i - offset)
    for d in ds:
        new = [0.0] * (len(probs) + 2 * d)
        for i, p in enumerate(probs):
            if p:
                new[i] += 0.5 * p
                new[i + 2 * d] += 0.5 * p
        probs = new
        offset += d
    return min(1.0, sum(p for i, p in enumerate(probs) if abs(i - offset) >= t))


def poisson_draw(rng: random.Random, lam: float) -> int:
    """Knuth's exact Poisson sampler (fine for the lambdas in play here)."""
    if lam <= 0:
        return 0
    limit = math.exp(-lam)
    k, p = 0, 1.0
    while True:
        p *= rng.random()
        if p <= limit:
            return k
        k += 1


def cell_seed(n: int, lam: float, disp: str, rho: float) -> int:
    key = f"{n}|{lam:.4f}|{disp}|{rho:.4f}".encode()
    return BASE_SEED ^ zlib.crc32(key)


def simulate_power(n: int, lam: float, disp: str, rho: float,
                   reps: int = R_DEFAULT, seed: int | None = None) -> float:
    rng = random.Random(cell_seed(n, lam, disp, rho) if seed is None else seed)
    rej = 0
    for _ in range(reps):
        diffs = []
        for _i in range(n):
            li = lam if disp == "poisson" else rng.gammavariate(1.0, lam)
            corpus = poisson_draw(rng, rho * li)
            scaffold = poisson_draw(rng, li)
            diffs.append(corpus - scaffold)
        if perm_p(diffs) <= ALPHA:
            rej += 1
    return rej / reps


def mde_from_curve(rhos: tuple[float, ...], powers: list[float]) -> float | None:
    """Rate ratio at POWER_TARGET by linear interpolation; None if not reached."""
    for (r0, p0), (r1, p1) in zip(zip(rhos, powers), zip(rhos[1:], powers[1:])):
        if p0 < POWER_TARGET <= p1:
            return r0 + (r1 - r0) * (POWER_TARGET - p0) / (p1 - p0)
    if powers and powers[0] >= POWER_TARGET:
        return rhos[0]
    return None


def report(ns: list[int], reps: int = R_DEFAULT) -> int:
    print("arena round 2 -- graded-outcome simulation MDE "
          "(prereg sec 7 final paragraph; amendment 1 sec 6.5 A-F12)")
    print(f"exact sign-flip permutation, two-sided, alpha = {ALPHA}; "
          f"power target {POWER_TARGET:.0%}; R = {reps} datasets/cell; "
          "effect = rate ratio rho on the corpus arm\n")
    for n in ns:
        for disp in DISPERSIONS:
            label = ("Poisson (no item heterogeneity)" if disp == "poisson"
                     else "NB (Gamma shape 1 item mixing -- strong overdispersion)")
            print(f"n = {n} paired items, {label}")
            header = "  lambda | " + " ".join(f"rho={r:<4g}" for r in RHOS) \
                     + " |  MDE rho   delta/answer"
            print(header)
            for lam in LAMBDAS:
                powers = [simulate_power(n, lam, disp, rho, reps) for rho in RHOS]
                mde = mde_from_curve(RHOS, powers)
                mde_s = (f"{mde:8.2f}   {lam * (mde - 1):+.2f}" if mde is not None
                         else "     not reached at rho<=6")
                print(f"  {lam:6.2f} | " + " ".join(f"{p:7.1%} " for p in powers)
                      + f"| {mde_s}")
            print()
    print("reading guide: the rho=1.0 column is the ATTAINED type-I error --")
    print("far below alpha at small lambda because zero differences drop out of the")
    print("sign-flip test (conservatism, not a bug; the self-test pins it).")
    print("delta/answer = lambda*(MDE_rho - 1), the added mean defect count per answer")
    print("at the detection boundary. lambda anchors: 0.06 = 1A mechanically-certain")
    print("floor (6/104); 3.4 = 1A raw un-anchored flag pool (261/77, UNVERIFIED).")
    return 0


def selftest() -> int:
    fails: list[str] = []

    # POSITIVE controls on the exact p -- hand-enumerated tiny cases.
    # |d| = [1, 2]: T in {-3, -1, 1, 3} each 1/4 -> p(|T|>=3) = 0.5, p(|T|>=1) = 1.
    if abs(perm_p([1, 2]) - 0.5) > 1e-12:
        fails.append(f"perm_p([1,2]) = {perm_p([1, 2])}, want 0.5")
    if abs(perm_p([1, -2]) - 1.0) > 1e-12:
        fails.append(f"perm_p([1,-2]) = {perm_p([1, -2])}, want 1.0")
    # zeros are the identity under sign flip: [0, 2] -> T in {-2, +2} -> p = 1.
    if abs(perm_p([0, 2]) - 1.0) > 1e-12:
        fails.append(f"perm_p([0,2]) = {perm_p([0, 2])}, want 1.0")
    if perm_p([0, 0, 0]) != 1.0:
        fails.append("perm_p on all-zero diffs must be 1.0")
    # one-directional stack: n equal diffs give p = 2 * (1/2)^n (binary boundary).
    if abs(perm_p([1] * 6) - 2 * 0.5 ** 6) > 1e-12:
        fails.append(f"perm_p([1]*6) = {perm_p([1] * 6)}, want {2 * 0.5 ** 6}")
    if perm_p([1] * 5) > ALPHA:
        pass  # 0.0625 > alpha -- consistent with the binary table (b=5 fails)
    else:
        fails.append("perm_p([1]*5) must NOT be significant at alpha=.05")

    # Poisson sampler mean check (mechanical, seeded).
    rng = random.Random(7)
    m = sum(poisson_draw(rng, 1.5) for _ in range(20000)) / 20000
    if not 1.45 < m < 1.55:
        fails.append(f"poisson_draw mean {m:.3f}, want ~1.5")

    # CALIBRATION (validity): at rho=1 the rejection rate must not exceed alpha
    # beyond MC noise; at sparse lambda it must be deeply conservative.
    r0 = simulate_power(27, 1.5, "poisson", 1.0, reps=3000)
    if not 0.005 <= r0 <= 0.065:
        fails.append(f"type-I at n=27, lambda=1.5: {r0:.3f} outside [0.005, 0.065]")
    r0s = simulate_power(14, 0.06, "poisson", 1.0, reps=3000)
    if r0s > 0.03:
        fails.append(f"type-I at n=14, lambda=0.06: {r0s:.3f}, want <= 0.03 (sparse)")

    # NEGATIVE control (mutation): a broken test that rejects whenever the sum is
    # nonzero would blow past alpha at rho=1 -- the harness must be able to see that.
    rng = random.Random(99)
    broken_rej = 0
    for _ in range(1000):
        diffs = [poisson_draw(rng, 1.5) - poisson_draw(rng, 1.5) for _ in range(27)]
        if sum(diffs) != 0:  # the "broken" criterion
            broken_rej += 1
    if broken_rej / 1000 < 0.3:
        fails.append("mutation control: broken test's false-positive rate should "
                     f"exceed 30%, got {broken_rej / 1000:.1%} -- harness insensitive")

    # POWER positive control: a huge effect must be seen.
    p_big = simulate_power(27, 1.5, "poisson", 6.0, reps=400)
    if p_big < 0.95:
        fails.append(f"power at rho=6, lambda=1.5, n=27: {p_big:.2f}, want >= 0.95")

    # Monotonicity: in rho, and in n (14 -> 27), with MC slack.
    p_lo = simulate_power(27, 1.5, "poisson", 1.5, reps=800)
    p_hi = simulate_power(27, 1.5, "poisson", 3.0, reps=800)
    if not p_hi > p_lo + 0.05:
        fails.append(f"power must rise with rho: {p_lo:.2f} -> {p_hi:.2f}")
    p14 = simulate_power(14, 1.5, "poisson", 2.0, reps=800)
    p27 = simulate_power(27, 1.5, "poisson", 2.0, reps=800)
    if not p27 > p14 - 0.03:
        fails.append(f"power at n=27 ({p27:.2f}) must not fall below n=14 ({p14:.2f})")

    # Determinism: identical cell, identical result.
    if simulate_power(14, 0.5, "nb", 2.0, reps=200) != \
       simulate_power(14, 0.5, "nb", 2.0, reps=200):
        fails.append("simulate_power is not deterministic for a fixed cell")

    # MDE interpolation arithmetic.
    got = mde_from_curve((1.0, 2.0, 3.0), [0.1, 0.6, 0.9])
    want = 2.0 + (0.8 - 0.6) / (0.9 - 0.6)
    if got is None or abs(got - want) > 1e-12:
        fails.append(f"mde_from_curve: got {got}, want {want}")
    if mde_from_curve((1.0, 2.0), [0.1, 0.5]) is not None:
        fails.append("mde_from_curve must return None when target is never reached")

    for f in fails:
        print("FAIL:", f)
    print(f"selftest: {'PASS' if not fails else 'FAIL'} ({len(fails)} failure(s))")
    return 1 if fails else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--n", nargs="+", type=int, default=[14, 27],
                    help="per-stratum paired-item counts (default: 14 27, the "
                         "realized sizes -- 14 trap, 27 active fair items)")
    ap.add_argument("--reps", type=int, default=R_DEFAULT,
                    help="simulated datasets per grid cell (default %(default)s)")
    args = ap.parse_args()
    return selftest() if args.selftest else report(args.n, args.reps)


if __name__ == "__main__":
    sys.exit(main())
