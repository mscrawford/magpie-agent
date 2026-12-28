#!/usr/bin/env python3
"""Check that the R structural index was built against the renv.lock-pinned versions.

The index (functions.json / callgraph.json) is built by static parse of the
cloned package source in preproc/.cache/sources/, pinned at clone time (versions
recorded in build_log.json). If the current renv.lock has moved since that
clone, or a clone has been moved to another commit since the build, the index is
silently stale and may mis-report functions. This script turns that mismatch
into a hard, loud failure.

The index lives in index/r/ at the top of the combined repository; gen/status.py
builds it and applies `check()` below as one part of its freshness rule. The status
command also marks the index stale when the R index scripts, the input data or the
set of package clones changed, which this script does not look at: for the whole
verdict run `python3 magpie-agent/gen/status.py` from the model root.

Usage:
  python3 magpie-agent/preproc/scripts/check_index_freshness.py                   # resolved renv.lock
  python3 magpie-agent/preproc/scripts/check_index_freshness.py --renv-lock PATH  # explicit lockfile
  python3 magpie-agent/preproc/scripts/check_index_freshness.py --index-dir DIR   # another index directory

Exit 0 = index matches renv.lock pins. Exit 1 = stale, or no version record.
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

# Reuse the renv.lock resolver/parser from clone_packages.py (same scripts/ dir).
# clone_packages.py guards its entrypoint with `if __name__ == "__main__"`, so
# importing it has no side effects.
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(1, str(Path(__file__).resolve().parents[2] / "gen"))
from agent_commands import CLONE_CMD, STATUS_CMD  # noqa: E402
from clone_packages import resolve_version_source, load_packages  # noqa: E402
from magpie_root import r_index_dir  # noqa: E402


def clone_heads(sources_dir, packages):
    """The current git HEAD of each package clone under `sources_dir` that is a git checkout."""
    heads = {}
    for pkg in packages:
        d = Path(sources_dir) / pkg
        if not (d / ".git").exists():
            continue
        # lazy fetching off (GIT_ALLOW_PROTOCOL=none for a git older than 2.44): the clones are partial; a read never fetches
        r = subprocess.run(["git", "-C", str(d), "rev-parse", "HEAD"], capture_output=True, text=True,
                           env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": "none"})
        if r.returncode == 0 and r.stdout.strip():
            heads[pkg] = r.stdout.strip()
    return heads


def check(build_log, agent_dir, lock_source, source_type, current_shas=None):
    """(ok, lines). `build_log` is the index's build record (package_versions, package_shas).
    The index is stale when a package's version or commit differs from the pin in `lock_source`
    (a commit recorded as a bootstrap fallback for that pin in project/clone_state.json excepted, whose version
    may differ: it is a CAVEAT line), or, when
    `current_shas` is given, when a clone's current HEAD differs from the commit the index was
    built from. `lines` are the messages, the verdict first."""
    index_versions = build_log.get("package_versions")
    if not index_versions:
        return False, ["STALE: build_log.json has no 'package_versions' record.",
                       "  The index predates the freshness check (built by an older build_index.R).",
                       f"  Remediation: rebuild the index with {STATUS_CMD}."]
    pinned = load_packages(lock_source, source_type)
    index_shas = build_log.get("package_shas") or {}
    fallbacks = {}
    cs_path = Path(agent_dir) / "project" / "clone_state.json"
    if cs_path.is_file():
        try:
            with cs_path.open() as f:
                for fb in json.load(f).get("bootstrap_fallbacks", []):
                    if fb.get("pkg"):
                        fallbacks[fb["pkg"]] = fb
        except (OSError, json.JSONDecodeError, AttributeError):
            pass

    def is_fallback(pkg, rec):
        """The index was built from the commit clone_state.json records as the fallback for this exact pin."""
        fb = fallbacks.get(pkg)
        return bool(fb and rec.get("RemoteSha") and fb.get("requested_sha") == rec.get("RemoteSha")
                    and index_shas.get(pkg) and fb.get("actual_sha") == index_shas.get(pkg))

    drift, missing = [], []
    for pkg, idx_ver in sorted(index_versions.items()):
        rec = pinned.get(pkg)
        if not rec:
            missing.append(pkg)
            continue
        pin_ver = rec.get("Version")
        # a recorded bootstrap fallback is another commit and may be another version (build_index.R records the
        # clone's own version): accepted here, reported as a CAVEAT below
        if pin_ver and idx_ver and pin_ver != idx_ver and not is_fallback(pkg, rec):
            drift.append((pkg, idx_ver, pin_ver))
    if drift:
        lines = [f"STALE: the index drifts from {Path(str(lock_source)).name} ({len(drift)} package(s)):"]
        lines += [f"  {pkg}: index built against {idx_ver}, renv.lock pins {pin_ver}" for pkg, idx_ver, pin_ver in drift]
        lines += ["  Existence/liveness answers are unreliable until the index is rebuilt.",
                  f"  Remediation: re-run {CLONE_CMD}, then {STATUS_CMD}."]
        return False, lines

    lines = []
    if missing:
        lines.append(f"WARNING: {len(missing)} indexed package(s) absent from the version source: {', '.join(missing)}")

    # SHA check (R15_infra_4): version match alone does not prove the index
    # was built from the renv.lock-pinned commit — a bootstrap fallback has
    # the right version label but a different SHA. Compare actual cloned-
    # source HEADs (build_index.R records them in build_log::package_shas as
    # of R15_infra_3) against renv.lock RemoteSha, treating any package
    # listed in clone_state.json::bootstrap_fallbacks as an expected caveat.
    sha_drift, sha_caveats = [], []
    for pkg, idx_sha in sorted(index_shas.items()):
        rec = pinned.get(pkg)
        if not rec:
            continue
        pin_sha = rec.get("RemoteSha")
        if not (pin_sha and idx_sha) or pin_sha == idx_sha:
            continue
        fb = fallbacks.get(pkg)
        if fb and fb.get("actual_sha") == idx_sha and fb.get("requested_sha") == pin_sha:
            sha_caveats.append((pkg, idx_sha, pin_sha))
        else:
            sha_drift.append((pkg, idx_sha, pin_sha))
    if sha_drift:
        lines = [f"STALE: {len(sha_drift)} package(s) built from a SHA that is "
                 f"neither the renv.lock pin nor a recorded bootstrap fallback:"]
        lines += [f"  {pkg}: index built from {idx_sha[:12]}, renv.lock pins "
                  f"{pin_sha[:12]}, not in clone_state.json bootstrap_fallbacks" for pkg, idx_sha, pin_sha in sha_drift]
        lines.append(f"  Remediation: re-run {CLONE_CMD}, then {STATUS_CMD}.")
        return False, lines

    # A clone moved to another commit after the build: the index no longer describes the source on disk.
    moved = [(pkg, index_shas[pkg], head) for pkg, head in sorted((current_shas or {}).items())
             if index_shas.get(pkg) and head != index_shas[pkg]]
    if moved:
        lines = [f"STALE: {len(moved)} package clone(s) moved since the index was built:"]
        lines += [f"  {pkg}: index built from {idx[:12]}, clone now at {head[:12]}" for pkg, idx, head in moved]
        lines.append(f"  Remediation: re-run {CLONE_CMD}, then {STATUS_CMD}.")
        return False, lines

    lines += [f"CAVEAT: {pkg} indexed at {idx_sha[:12]} (a recorded bootstrap "
              f"fallback in clone_state.json), not the renv.lock pin "
              f"{pin_sha[:12]} — expected; build_log.json records version {index_versions.get(pkg)}, the pin is "
              f"{(pinned.get(pkg) or {}).get('Version')}." for pkg, idx_sha, pin_sha in sha_caveats]
    n = len(index_versions) - len(missing)
    if sha_caveats:
        lines.insert(0, f"OK (with {len(sha_caveats)} fallback caveat(s) below): index versions match {source_type} ({n} packages checked).")
    else:
        lines.insert(0, f"OK: index matches {source_type} ({n} packages checked).")
    return True, lines


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--renv-lock", metavar="PATH",
                        help="Explicit path to renv.lock (overrides candidate search)")
    parser.add_argument("--index-dir", metavar="DIR", type=Path,
                        help="the index directory (default: index/r/ at the top of the combined repository)")
    args = parser.parse_args()

    agent_dir = Path(__file__).resolve().parent.parent
    build_log_path = (args.index_dir.resolve() if args.index_dir else r_index_dir()) / "build_log.json"

    if not build_log_path.is_file():
        where = f"{build_log_path.parent.parent.name}/{build_log_path.parent.name}"
        print(f"STALE: no build_log.json in {where}/ - the index has not been built. "
              f"Run {STATUS_CMD} from the model root.")
        sys.exit(1)

    with open(build_log_path) as f:
        build_log = json.load(f)

    lock_source, source_type = resolve_version_source(agent_dir, args.renv_lock)
    current = clone_heads(agent_dir / ".cache" / "sources", (build_log.get("package_shas") or {}).keys())
    ok, lines = check(build_log, agent_dir, lock_source, source_type, current)
    print("\n".join(lines))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
