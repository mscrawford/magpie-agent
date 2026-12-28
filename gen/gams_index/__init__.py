"""gams_index - the generators of the GAMS index, index/gams/ (deterministic, fixture-tested).

Entry point: python3 magpie-agent/gen/gams_index/build.py --out DIR [--gams-root ROOT] [--self-test]
On demand (environment-dependent, never gated): build.py --out DIR --compile / --input-columns (ondemand.py).
Regeneration gate: python3 magpie-agent/gen/gams_index/gate.py --magpie-ref SHA --products-dir DIR [--self-test].
"""
