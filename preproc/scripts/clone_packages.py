#!/usr/bin/env python3
"""Clone canonical pik-piam package sources at renv.lock-pinned commits.

Usage:
  python3 magpie-agent/preproc/scripts/clone_packages.py                   # clone / update all in-scope packages
  python3 magpie-agent/preproc/scripts/clone_packages.py --check           # verify SHA alignment only, no changes
  python3 magpie-agent/preproc/scripts/clone_packages.py --renv-lock PATH  # use an explicit renv.lock file

Each run that clones from a renv.lock records the versions it used in preproc/project/version_pins.json
(git-ignored, machine-specific). No snapshot ships with the repository: that record, left by an earlier
run on this machine, is the only fallback when no renv.lock is found.
"""

import json, os, subprocess, sys, argparse, hashlib
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(1, str(Path(__file__).resolve().parents[2] / "gen"))
from agent_commands import CLONE_CMD, STATUS_CMD  # noqa: E402
import model_root  # noqa: E402
from magpie_root import magpie_root  # noqa: E402

PACKAGES = [
    # madrat framework
    "madrat",
    # mr* data packages
    "mrcommons", "mrmagpie", "mrland", "mrwater", "mrvalidation", "mrdownscale",
    # core data packages (provide calc* functions called by the mr* full* functions)
    "mrlandcore", "mrdrivers", "mrfaocore", "mrfactors", "mrsoil",
    # framework utilities
    "magclass", "gms", "magpiesets", "lucode2", "luscale", "piamenv",
    # tool* functions the mr* packages import (mrland: toolHoldConstantBeyondEnd, toolHarmonize2Baseline, ...)
    "mstools",
    # other packages whose functions make data values: currency conversion in calc*/convert* functions and in magpie4's
    # reports (GDPuc: toolConvertGDP, convertGDP), how magpie4 reads every GDX value (gdx2: readGDX), and LPJmL's
    # binary input format in mrlandcore's readLandInG (lpjmlkit: read_io)
    "GDPuc", "gdx2", "lpjmlkit",
]

# Cloned to be read, not parsed into index/r: they do not follow the madrat naming (calc*, read*, tool*, ...), or
# (GDPuc, gdx2) follow it by accident, so that their convertGDP or readGDX would read as madrat functions.
# preproc/scripts/build_index.R parses PACKAGES without these; gen/status.py's self-test checks that the two agree.
NOT_INDEXED = ["magclass", "gms", "magpiesets", "lucode2", "luscale", "piamenv", "GDPuc", "gdx2", "lpjmlkit"]

# A package whose repository is not github.com/pik-piam/<name> (input/renv.lock's RemoteUrl names it)
REPO_URLS = {"lpjmlkit": "https://github.com/PIK-LPJmL/lpjmlkit.git"}

def run(cmd, **kwargs):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kwargs)

def current_sha(repo_dir, full=False):
    # A read, with lazy fetching off (GIT_ALLOW_PROTOCOL=none for a git older than 2.44), so that it never fetches. Only the clone, fetch and checkout below go to the
    # network, on the user's word (the clones are partial: a checkout fetches the files it needs).
    result = subprocess.run(
        ["git", "-C", str(repo_dir), "rev-parse", "HEAD"],
        capture_output=True, text=True, env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": "none"}
    )
    if result.returncode != 0:
        return None
    sha = result.stdout.strip()
    return sha if full else sha[:10]


def write_clone_state(agent_dir, fallbacks, lock_source):
    """Write project/clone_state.json (under preproc/) with the current clone's fallback state.

    This replaces the file each run (snapshot semantics, not append-only).
    check_index_freshness.py reads it, through gen/status.py, to accept a
    recorded fallback commit and to surface the caveat on the `r` line only
    for the packages that actually fell back in this clone — never assume
    any specific package is at HEAD without checking.
    """
    lock_path = Path(lock_source)
    lock_hash = ""
    if lock_path.is_file():
        lock_hash = hashlib.sha256(lock_path.read_bytes()).hexdigest()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    state = {
        "schema_version": 1,
        "captured_at": now,
        "last_renv_lock_path": str(lock_path),
        "last_renv_lock_hash": lock_hash,
        "last_clone_run": now,
        "bootstrap_fallbacks": fallbacks,
        "env_overrides": {},
        "_documentation": {
            "purpose": "Records per-clone state that callers must consult instead of assuming.",
            "consumers": [
                "preproc/scripts/check_index_freshness.py, run by gen/status.py: a recorded fallback commit is accepted, and the r line names it",
            ],
            "lifecycle": "Refreshed by preproc/scripts/clone_packages.py whenever it runs. Replaces the bootstrap_fallbacks list each time.",
        },
    }
    state_file = agent_dir / "project" / "clone_state.json"
    state_file.parent.mkdir(parents=True, exist_ok=True)   # the project folder holds no tracked file and may be absent
    with open(state_file, "w") as f:
        json.dump(state, f, indent=2)
    print(f"Clone state written to {state_file} ({len(fallbacks)} fallback(s) recorded)")

def resolve_version_source(agent_dir, explicit_path, root=None):
    """Find renv.lock or fall back to the pins an earlier run of this script recorded.

    Resolution order:
      1. --renv-lock <path>          explicit override
      2. <parent>/input/renv.lock    MAgPIE convention
      3. <parent>/renv.lock          standard renv location
      4. project/version_pins.json   the pins an earlier run on this machine recorded (none ships)

    `root` names the MAgPIE checkout; by default it is found from `agent_dir` (magpie_root).
    Returns (resolved_path, source_type) where source_type is "renv_lock" or "snapshot".
    """
    if explicit_path:
        p = Path(explicit_path).resolve()
        if not p.exists():
            sys.exit(f"--renv-lock: file not found at {p}")
        print(f"[clone_packages] using renv.lock from --renv-lock: {p}")
        return p, "renv_lock"

    if not root and not os.environ.get("MAGPIE_DIR") and Path(agent_dir).resolve() == model_root.REPO / "preproc":
        warning = model_root.elsewhere(model_root.default_root())
        if warning:                                   # this script takes no --magpie-root
            print(warning.replace("add --magpie-root", "set MAGPIE_DIR to"), file=sys.stderr)
    root = Path(root) if root else magpie_root(agent_dir)
    candidates = [root / "input" / "renv.lock", root / "renv.lock"] if root else []
    for c in candidates:
        resolved = c.resolve()
        if resolved.exists():
            print(f"[clone_packages] using renv.lock at {resolved}")
            return resolved, "renv_lock"

    snapshot = (agent_dir / "project" / "version_pins.json").resolve()
    if snapshot.exists():
        checked = ", ".join(str(c.resolve()) for c in candidates)
        print(f"[clone_packages] WARNING: no parent renv.lock found (checked: {checked})")
        print(f"[clone_packages]   Falling back to the pins an earlier run recorded: {snapshot}")
        print(f"[clone_packages]   They may not be what the model runs now. To clone at the versions a checkout "
              f"pins, run {CLONE_CMD} again with MAGPIE_DIR set to a MAgPIE checkout that "
              f"has input/renv.lock or renv.lock (or with this repository inside one), or with --renv-lock PATH; "
              f"then run {STATUS_CMD}, which rebuilds the R index.")
        return snapshot, "snapshot"

    checked = "\n  ".join(str(c.resolve()) for c in candidates)
    sys.exit(
        f"No renv.lock found, and no pins recorded by an earlier run. Checked:\n  {checked}\n  {snapshot}\n\n"
        "Set MAGPIE_DIR to a MAgPIE checkout that has input/renv.lock or renv.lock, place this repository "
        "inside one (as magpie-agent/ in the model root), or pass --renv-lock PATH. No snapshot ships with "
        "the repository."
    )

def load_packages(lock_source, source_type):
    """Load package records from renv.lock or from the pins an earlier run recorded (version_pins.json).

    Returns a dict {pkg: {"Version": ..., "RemoteSha": ...}}.
    """
    with open(lock_source) as f:
        data = json.load(f)

    if source_type == "renv_lock":
        return data["Packages"]
    else:  # snapshot — translate to the same shape as renv.lock Packages
        return {
            pkg: {"Version": info["version"], "RemoteSha": info.get("sha", "")}
            for pkg, info in data.get("packages", {}).items()
        }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Check SHA alignment only")
    parser.add_argument("--renv-lock", metavar="PATH",
                        help="Explicit path to renv.lock (overrides candidate search)")
    args = parser.parse_args()

    agent_dir = Path(__file__).resolve().parent.parent
    cache_dir = agent_dir / ".cache" / "sources"

    lock_source, source_type = resolve_version_source(agent_dir, args.renv_lock)
    packages_dict = load_packages(lock_source, source_type)

    cache_dir.mkdir(parents=True, exist_ok=True)
    (agent_dir / "project").mkdir(parents=True, exist_ok=True)  # both state files go here
    errors = []
    # Per-clone fallback state. Populated when SHA / version-tag checkout
    # falls back to HEAD or to a tag. Written to project/clone_state.json
    # at end of run for check_index_freshness.py, which gen/status.py runs:
    # the r line names each recorded fallback.
    fallbacks = []
    captured_at = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    for pkg in PACKAGES:
        rec = packages_dict.get(pkg)
        if not rec:
            print(f"  WARNING: {pkg} not in version source — skipping")
            continue

        version = rec["Version"]
        sha = rec.get("RemoteSha", "")
        if not sha:
            print(f"  WARNING: {pkg} has no RemoteSha — skipping")
            continue

        dest = cache_dir / pkg

        if args.check:
            live_sha = current_sha(dest)
            aligned = live_sha and sha.startswith(live_sha) or (live_sha and live_sha.startswith(sha[:10]))
            status = "✓" if aligned else "✗ MISMATCH"
            print(f"  {pkg} v{version}: lock={sha[:10]} local={live_sha or 'not cloned'} {status}")
            if not aligned:
                errors.append(pkg)
            continue

        if (dest / ".git").exists():
            live_sha = current_sha(dest)
            if live_sha and sha.startswith(live_sha):
                print(f"  {pkg} v{version}: already at {sha[:10]} ✓")
                continue
            print(f"  {pkg} v{version}: fetching new commits...")
            try:
                run(["git", "-C", str(dest), "fetch", "--quiet", "origin"])
            except subprocess.CalledProcessError as e:
                print(f"  WARNING: fetch failed for {pkg}: {e.stderr.strip()}")
        else:
            print(f"  {pkg} v{version}: cloning @ {sha[:10]}...")
            try:
                run([
                    "git", "clone",
                    "--filter=blob:none", "--no-checkout", "--quiet",
                    REPO_URLS.get(pkg, f"https://github.com/pik-piam/{pkg}.git"),
                    str(dest),
                ])
            except subprocess.CalledProcessError as e:
                print(f"  ERROR cloning {pkg}: {e.stderr.strip()}")
                errors.append(pkg)
                continue

        checked_out = False
        # Try 1: SHA from renv.lock
        try:
            run(["git", "-C", str(dest), "checkout", "--quiet", sha])
            print(f"  {pkg} v{version} @ {sha[:10]} ✓")
            checked_out = True
        except subprocess.CalledProcessError:
            pass

        if not checked_out:
            # Try 2: version tag v{version}
            try:
                run(["git", "-C", str(dest), "fetch", "--tags", "--quiet", "origin"])
                run(["git", "-C", str(dest), "checkout", "--quiet", f"v{version}"])
                tag_sha = current_sha(dest, full=True) or ""
                print(f"  {pkg} v{version} @ tag (SHA unavailable) ✓")
                fallbacks.append({
                    "pkg": pkg,
                    "requested_sha": sha,
                    "actual_sha": tag_sha,
                    "requested_version": version,
                    "reason": "renv_lock_sha_unavailable_tag_used",
                    "captured_at": captured_at,
                })
                checked_out = True
            except subprocess.CalledProcessError:
                pass

        if not checked_out:
            # Try 3: HEAD of default branch — note version mismatch
            try:
                run(["git", "-C", str(dest), "checkout", "--quiet", "HEAD"])
                head_sha_full = current_sha(dest, full=True) or ""
                head_sha = head_sha_full[:10]
                print(f"  WARNING: {pkg} — SHA {sha[:10]} and tag v{version} unavailable; "
                      f"using HEAD ({head_sha}). Version may not match renv.lock.")
                fallbacks.append({
                    "pkg": pkg,
                    "requested_sha": sha,
                    "actual_sha": head_sha_full,
                    "requested_version": version,
                    "reason": "renv_lock_sha_unavailable_on_github",
                    "captured_at": captured_at,
                })
                checked_out = True
            except subprocess.CalledProcessError as e:
                print(f"  ERROR: all checkout strategies failed for {pkg}: {e.stderr.strip()}")
                errors.append(pkg)

    if errors:
        sys.exit(f"\nFailed packages: {', '.join(errors)}")
    elif not args.check:
        print("\nAll packages cloned successfully.")
        # Record the pins of this run. Skipped when the earlier record was the input, to avoid
        # overwriting it with itself (which would also erase the lock_file provenance path).
        if source_type != "snapshot":
            pins = {
                pkg: {
                    "version": packages_dict[pkg]["Version"],
                    "sha": packages_dict[pkg].get("RemoteSha", ""),
                    "source_dir": str(cache_dir / pkg),
                }
                for pkg in PACKAGES
                if pkg in packages_dict
            }
            pins_file = agent_dir / "project" / "version_pins.json"
            with open(pins_file, "w") as f:
                json.dump({"packages": pins, "lock_file": str(lock_source)}, f, indent=2)
            print(f"Version pins written to {pins_file}")

        # Write per-clone state regardless of source_type — clone_state.json
        # is meaningful even when bootstrap from a snapshot (it just records
        # zero fallbacks).
        write_clone_state(agent_dir, fallbacks, lock_source)

if __name__ == "__main__":
    main()
