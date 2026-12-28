#!/usr/bin/env python3
"""Clone magpie4 R package source at the renv.lock-pinned commit.

magpie4 is the R post-processing package that reads fulldata.gdx. The agent
answers questions about it by reading its source in a clone at the pinned
commit, not from function-level documentation.

This script keeps a clone of magpie4 at .cache/sources/magpie4/, at the commit
the model's renv.lock pins (input/renv.lock first, then renv.lock), and records
the pin, with the lockfile's sha256, in .cache/magpie4_pin.json (git-ignored,
local to the checkout, beside the clone it describes). `--check` compares that
record with the lockfile to tell whether the lockfile changed since the sync.
Which clone matches what a user runs is judged by gen/pins.py, not here.

Usage (from the model root):
  python3 magpie-agent/gen/sync_magpie4_clone.py             # clone/update to pinned SHA
  python3 magpie-agent/gen/sync_magpie4_clone.py --check     # SHA alignment only, no changes
  python3 magpie-agent/gen/sync_magpie4_clone.py --renv-lock PATH  # explicit renv.lock
  python3 magpie-agent/gen/sync_magpie4_clone.py --allow-head-fallback  # accept HEAD if SHA+tag both unavailable (default: refuse)
  python3 magpie-agent/gen/sync_magpie4_clone.py --self-test # offline controls of the pin record and its canary

Idempotent: re-running while already at the pinned SHA is a no-op.

Exit codes:
  0 - aligned (pinned SHA matches local HEAD, or sync completed at the SHA)
  1 - misaligned (local cache exists but HEAD does not match pin), or the pin
      record is stale (the lockfile changed since the sync)
  2 - not cloned (no local cache yet; only --check)
  3 - silent HEAD-fallback refused (SHA and tag both unavailable on GitHub
      and --allow-head-fallback not set). Callers can decide whether to
      retry, escalate, or accept the downgrade via the flag.
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model_root  # noqa: E402
from agent_commands import M4_SYNC_CMD  # noqa: E402

PACKAGE = "magpie4"
REPO_URL = f"https://github.com/pik-piam/{PACKAGE}.git"


def run(cmd, **kwargs):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kwargs)


def current_sha(repo_dir, full=False):
    # A read, with lazy fetching off (GIT_ALLOW_PROTOCOL=none for a git older than 2.44), so that it never fetches. Only the clone, fetch and checkout in main() go to the
    # network, on the user's word (the clone is partial: a checkout fetches the files it needs).
    result = subprocess.run(
        ["git", "-C", str(repo_dir), "rev-parse", "HEAD"],
        capture_output=True, text=True, env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": "none"}
    )
    if result.returncode != 0:
        return None
    sha = result.stdout.strip()
    return sha if full else sha[:10]


def resolve_renv_lock(agent_dir, explicit_path):
    """Locate renv.lock. Order: --renv-lock arg, then standard MAgPIE locations."""
    if explicit_path:
        p = Path(explicit_path).resolve()
        if not p.exists():
            sys.exit(f"--renv-lock: file not found at {p}")
        return p

    root = Path(agent_dir) / ".."
    if Path(agent_dir).resolve() == model_root.REPO:         # the model the user stands in, also through a link
        root = model_root.default_root()
        warning = model_root.elsewhere(root)
        if warning:                                          # this script takes no --magpie-root
            print(warning.replace("add --magpie-root", "give --renv-lock with the file input/renv.lock in"), file=sys.stderr)
    candidates = [root / "input" / "renv.lock", root / "renv.lock"]
    for c in candidates:
        resolved = c.resolve()
        if resolved.exists():
            return resolved

    checked = "\n  ".join(str(c.resolve()) for c in candidates)
    sys.exit(
        f"No renv.lock found. Checked:\n  {checked}\n\n"
        f"Re-pair this agent with a magpie/ working tree containing input/renv.lock."
    )


def load_magpie4_record(lock_path):
    with open(lock_path) as f:
        data = json.load(f)
    rec = data.get("Packages", {}).get(PACKAGE)
    if not rec:
        sys.exit(f"{PACKAGE} not found in {lock_path}")
    return rec


# The pin record: git-ignored (.cache/), beside the clone it describes, so the two are made and
# removed together. Older versions wrote project/version_pins.json, in a legacy directory; nothing
# reads that file any more.
PIN_RECORD = Path(".cache") / "magpie4_pin.json"


def pin_file(agent_dir):
    return Path(agent_dir) / PIN_RECORD


def write_version_pins(agent_dir, version, sha, source_dir, lock_path, resolution):
    """Write the pin record (.cache/magpie4_pin.json). Single-package shape."""
    captured_at = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    lock_bytes = Path(lock_path).read_bytes() if Path(lock_path).is_file() else b""
    lock_hash = hashlib.sha256(lock_bytes).hexdigest() if lock_bytes else ""
    pins = {
        "schema_version": 1,
        "captured_at": captured_at,
        "lock_file": str(lock_path),
        "lock_file_sha256": lock_hash,
        "packages": {
            PACKAGE: {
                "version": version,
                "sha": sha,
                "source_dir": source_dir,
                "resolution": resolution,
            },
        },
        "_documentation": {
            "purpose": "Records the pin the magpie4 clone was synced to, and the sha256 of the lockfile it came from.",
            "consumers": [
                "gen/sync_magpie4_clone.py --check (the pin canary: has the lockfile changed since the sync?)",
            ],
            "lifecycle": "Refreshed by gen/sync_magpie4_clone.py. Git-ignored; regenerate locally.",
            "resolution_values": {
                "sha": "Checked out at the exact RemoteSha from renv.lock.",
                "tag": "RemoteSha unavailable on GitHub; fell back to v<version> tag.",
                "head": "Both SHA and tag unavailable; using HEAD of default branch (version may not match).",
            },
        },
    }
    pins_file = pin_file(agent_dir)
    pins_file.parent.mkdir(parents=True, exist_ok=True)
    with open(pins_file, "w") as f:
        json.dump(pins, f, indent=2)
    return pins_file


def pin_canary(agent_dir, lock_path):
    """Compare the lockfile sha256 stored in the pin record with the lockfile's now.

    Returns (ok, message). A changed lockfile means the clone may no longer be the version the
    user's runs use: not ok. No record, or a record without a hash, is ok (nothing to compare),
    and the message says that nothing was compared.
    """
    pins_file = pin_file(agent_dir)
    if not pins_file.is_file():
        return True, (f"pin canary: not checked - no pin record at {PIN_RECORD}: "
                      f"run {M4_SYNC_CMD} once to write it")
    try:
        stored_hash = json.loads(pins_file.read_text()).get("lock_file_sha256", "")
    except (ValueError, AttributeError):
        return False, f"pin canary: UNREADABLE - {PIN_RECORD} is not a JSON object; re-run without --check"
    if not stored_hash:
        return True, f"pin canary: not checked - {PIN_RECORD} records no lockfile hash"
    live_hash = hashlib.sha256(Path(lock_path).read_bytes()).hexdigest()
    if stored_hash != live_hash:
        return False, (f"pin canary: STALE - {lock_path} sha256 changed since the pin record "
                       f"was written ({stored_hash[:10]} -> {live_hash[:10]}). "
                       f"Re-run without --check to refresh the pin + clone.")
    return True, f"pin canary: OK (renv.lock sha256 matches {PIN_RECORD})"


def checkout_pinned(dest, sha, version, allow_head_fallback=False):
    """Try SHA → tag → HEAD (if allowed). Return resolution string used or None if HEAD fallback refused."""
    try:
        run(["git", "-C", str(dest), "checkout", "--quiet", sha])
        return "sha"
    except subprocess.CalledProcessError:
        pass

    try:
        run(["git", "-C", str(dest), "fetch", "--tags", "--quiet", "origin"])
        run(["git", "-C", str(dest), "checkout", "--quiet", f"v{version}"])
        print(f"  WARNING: SHA {sha[:10]} not found on GitHub; checked out v{version} tag.")
        return "tag"
    except subprocess.CalledProcessError:
        pass

    if not allow_head_fallback:
        print(f"  ERROR: SHA {sha[:10]} and v{version} tag both unavailable on GitHub. "
              f"Refusing to silently downgrade to HEAD. Pass --allow-head-fallback "
              f"to accept the downgrade explicitly (the pin record will say "
              f"resolution='head'). Exit code 3.")
        return None

    head_sha = current_sha(dest) or "unknown"
    print(f"  WARNING: SHA {sha[:10]} and v{version} tag unavailable; using HEAD ({head_sha}). "
          f"Version may NOT match renv.lock pin.")
    return "head"


def self_test():
    """Offline controls: where the pin record goes, and what the canary says about it."""
    import tempfile
    checks = []

    def check(name, ok):
        checks.append((name, bool(ok)))
        print(f"  {'ok  ' if ok else 'FAIL'} {name}")

    with tempfile.TemporaryDirectory() as td:
        agent = Path(td) / "agent"
        agent.mkdir()
        lock = Path(td) / "renv.lock"
        lock.write_text('{"Packages": {"magpie4": {"Version": "1.0", "RemoteSha": "abc"}}}')
        ok0, msg0 = pin_canary(agent, lock)
        check("no record: the canary passes and says it compared nothing", ok0 and "not checked" in msg0)
        written = write_version_pins(agent, "1.0", "abc", str(agent / ".cache" / "sources" / PACKAGE), str(lock), "sha")
        check("the pin record is written to .cache/magpie4_pin.json", written == agent / ".cache" / "magpie4_pin.json"
              and written.is_file())
        check("nothing is written in a project folder (where older versions kept the record)", not (agent / "project").exists())
        rec = json.loads(written.read_text())
        check("the record carries the lockfile's sha256 and the package pin",
              rec["lock_file_sha256"] == hashlib.sha256(lock.read_bytes()).hexdigest()
              and rec["packages"][PACKAGE]["sha"] == "abc")
        doc = json.dumps(rec["_documentation"])
        check("the only path the record names as a consumer or writer is this script",
              {t.rstrip(".") for t in re.findall(r"[\w.-]+(?:/[\w.-]+)+", doc)} == {"gen/sync_magpie4_clone.py"})
        ok1, msg1 = pin_canary(agent, lock)
        check("lockfile unchanged: canary OK", ok1 and msg1.startswith("pin canary: OK"))
        lock.write_text(lock.read_text() + " ")
        ok2, msg2 = pin_canary(agent, lock)
        check("lockfile changed since the sync: canary STALE (positive control)", not ok2 and "STALE" in msg2)
        legacy = agent / "project" / "version_pins.json"
        legacy.parent.mkdir()
        legacy.write_text(json.dumps({"lock_file_sha256": hashlib.sha256(lock.read_bytes()).hexdigest()}))
        ok3, _ = pin_canary(agent, lock)
        check("a legacy project/version_pins.json is not read (its matching hash does not mask STALE)", not ok3)
        written.write_text(json.dumps({"packages": {}}))
        ok5, msg5 = pin_canary(agent, lock)
        check("a record with no lockfile hash: the canary passes and says it compared nothing",
              ok5 and "records no lockfile hash" in msg5)
        written.write_text("[]")
        ok4, msg4 = pin_canary(agent, lock)
        check("an unreadable record fails the canary", not ok4 and "UNREADABLE" in msg4)
    # every file of this repository the docstring names (from the model root, or from here) is one of these (paths under .cache/ and the model's
    # input/ are outside the tracked tree); an older layout's path fails here
    named = {t.removeprefix("magpie-agent/") for t in (x.rstrip(".") for x in re.findall(r"[\w.-]+(?:/[\w.-]+)+", __doc__ or ""))
             if re.search(r"\.(py|md|json|R|sh)$", t) and not t.startswith((".cache/", "input/"))}
    check("the docstring names no file of this repository but gen/pins.py and this script",
          named == {"gen/pins.py", "gen/sync_magpie4_clone.py"})
    check("current_sha, a read, runs git with lazy fetching off (GIT_NO_LAZY_FETCH=1, GIT_ALLOW_PROTOCOL=none; a shim "
          "git logs them): the clone is partial, and only the clone, fetch and checkout may go to the network",
          lazy_fetch_guard_holds())
    self_test_main(check)
    failed = [n for n, ok in checks if not ok]
    print(f"selftest: {'PASS' if not failed else 'FAIL'} ({len(failed)} failure(s) / {len(checks)} checks)")
    return 0 if not failed else 1


def lazy_fetch_guard_holds():
    """current_sha on a one-commit repository, with a shim git first on PATH that logs the two variables."""
    import shutil
    import tempfile
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    real = shutil.which("git")
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        repo, shim, log = td / "r", td / "shim", td / "git.log"
        try:
            subprocess.run(["git", "init", "-q", str(repo)], check=True, capture_output=True, env=env)
            (repo / "a.R").write_text("a <- 1\n")
            subprocess.run(["git", "-C", str(repo), "add", "a.R"], check=True, capture_output=True, env=env)
            subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.org", "-c",
                            "commit.gpgsign=false", "commit", "-qm", "x"], check=True, capture_output=True, env=env)
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False
        shim.mkdir()
        (shim / "git").write_text("#!/bin/sh\n"
                                  f"printf '%s %s\\n' \"${{GIT_NO_LAZY_FETCH:-unset}}\" \"${{GIT_ALLOW_PROTOCOL:-unset}}\" >> '{log}'\n"
                                  f"exec '{real}' \"$@\"\n")
        (shim / "git").chmod(0o755)
        saved = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{shim}{os.pathsep}{saved}"
        try:
            sha = current_sha(repo, full=True)
        finally:
            os.environ["PATH"] = saved
        return bool(sha) and log.is_file() and log.read_text().splitlines() == ["1 none"]


def self_test_main(check):
    """main() offline: a local repository stands in for GitHub, a written lockfile for the model's.

    Not covered here (each needs a network or a failure of git itself): the fetch-failure warning
    in main(), and resolve_renv_lock()'s search of ../input/renv.lock and ../renv.lock (every case
    passes --renv-lock).
    """
    import contextlib
    import io
    import os
    import shutil
    import tempfile

    saved = {k: os.environ.get(k) for k in ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM", "GIT_AUTHOR_NAME",
                                            "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL")}
    os.environ.update({"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
                       "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.org",
                       "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.org"})

    def call(argv, agent, url):
        """Run main(); return (exit code, stdout). A return without sys.exit is exit 0."""
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out):
                main(argv, agent_dir=agent, repo_url=url)
            code = 0
        except SystemExit as e:
            code = e.code if e.code is not None else 0
        return code, out.getvalue()

    try:
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            remote = td / "remote"
            run(["git", "init", "-q", str(remote)])
            (remote / "a.R").write_text("a <- 1\n")
            run(["git", "-C", str(remote), "add", "a.R"])
            run(["git", "-C", str(remote), "commit", "-q", "-m", "one"])
            sha1 = current_sha(remote, full=True)
            run(["git", "-C", str(remote), "tag", "v1.0"])
            (remote / "a.R").write_text("a <- 2\n")
            run(["git", "-C", str(remote), "commit", "-q", "-am", "two"])
            sha2 = current_sha(remote, full=True)
            url = str(remote)
            lock = td / "renv.lock"

            def lockfile(sha, version="1.0", package=PACKAGE):
                rec = {"Version": version}
                if sha:
                    rec["RemoteSha"] = sha
                lock.write_text(json.dumps({"Packages": {package: rec}}))

            agent = td / "agent"
            dest = agent / ".cache" / "sources" / PACKAGE
            L = ["--renv-lock", str(lock)]

            lockfile(sha1)
            code, out = call(L + ["--check"], agent, url)
            check("main --check before any clone: exit 2 (not cloned)", code == 2 and "Not cloned" in out)
            code, out = call(L, agent, url)
            rec = json.loads(pin_file(agent).read_text()) if pin_file(agent).is_file() else {}
            check("main sync: clones, checks out the pinned SHA, writes the record (resolution sha)",
                  code == 0 and current_sha(dest, full=True) == sha1
                  and rec.get("packages", {}).get(PACKAGE, {}).get("resolution") == "sha")
            code, out = call(L + ["--check"], agent, url)
            check("main --check, aligned and canary OK: exit 0, HEAD printed short",
                  code == 0 and f"local HEAD: {sha1[:10]} " in out and "pin canary: OK" in out)
            code, out = call(L, agent, url)
            check("main sync again at the pinned SHA: a no-op", code == 0 and "no-op" in out)
            lock.write_text(lock.read_text() + " ")
            code, out = call(L + ["--check"], agent, url)
            check("main --check, aligned but canary STALE: exit 1", code == 1 and "STALE" in out
                  and "aligned" in out and "MISMATCH" not in out)
            lockfile(sha1[:7])
            call(L, agent, url)
            code, out = call(L + ["--check"], agent, url)
            check("main --check with a short RemoteSha in the lockfile: aligned, exit 0", code == 0 and "aligned" in out)
            lockfile(sha2)
            code, out = call(L + ["--check"], agent, url)
            check("main --check, HEAD not at the pin: exit 1 (MISMATCH)", code == 1 and "MISMATCH" in out)
            code, out = call(L, agent, url)
            check("main sync to a new pin: fetches and checks it out (not a no-op)",
                  code == 0 and current_sha(dest, full=True) == sha2 and "no-op" not in out)
            shutil.rmtree(dest)
            code, out = call(L, agent, url)
            check("main sync after the clone was removed (its parent folder kept): clones again",
                  code == 0 and current_sha(dest, full=True) == sha2)
            pin_file(agent).unlink()
            code, out = call(L + ["--check"], agent, url)
            check("main --check with no pin record: exit 0, and it says how to write one",
                  code == 0 and f"no pin record at {PIN_RECORD}: run {M4_SYNC_CMD} once" in out)

            missing = "0" * 40
            lockfile(missing, version="1.0")
            code, out = call(L, agent, url)
            rec = json.loads(pin_file(agent).read_text())
            check("main sync, SHA absent but tag v1.0 present: resolution tag",
                  code == 0 and current_sha(dest, full=True) == sha1
                  and rec["packages"][PACKAGE]["resolution"] == "tag")
            lockfile(missing, version="9.9")
            before = pin_file(agent).read_text()
            code, out = call(L, agent, url)
            check("main sync, SHA and tag absent, no --allow-head-fallback: exit 3 (no resolution), record not written",
                  code == 3 and "Refusing" in out and pin_file(agent).read_text() == before)
            with contextlib.redirect_stdout(io.StringIO()):
                refused = checkout_pinned(dest, missing, "9.9")
            check("checkout_pinned refuses the HEAD fallback by default", refused is None)
            head = current_sha(dest)
            code, out = call(L + ["--allow-head-fallback"], agent, url)
            rec = json.loads(pin_file(agent).read_text())
            check("main sync with --allow-head-fallback: exit 0, resolution head, HEAD named",
                  code == 0 and rec["packages"][PACKAGE]["resolution"] == "head" and f"using HEAD ({head})" in out)

            lockfile("")
            code, _ = call(L, agent, url)
            check("a lockfile entry with no RemoteSha is refused", isinstance(code, str) and "no RemoteSha" in code)
            lockfile(sha1, package="other")
            code, _ = call(L, agent, url)
            check("a lockfile with no magpie4 entry is refused", isinstance(code, str) and "not found in" in code)
            code, _ = call(["--renv-lock", str(td / "absent.lock")], agent, url)
            check("a --renv-lock that does not exist is refused", isinstance(code, str) and "file not found" in code)
            lockfile(sha1)
            code, _ = call(L, td / "agent2", str(td / "no-such-remote"))
            check("a clone that fails exits with git's own message (text, not bytes)",
                  isinstance(code, str) and code.startswith("ERROR cloning") and "b'" not in code and 'b"' not in code
                  and len(code) > len(f"ERROR cloning {PACKAGE}: "))
            deep = td / "fresh" / "agent"
            write_version_pins(deep, "1.0", sha1, "x", str(lock), "sha")
            check("the pin record is written into an agent folder that does not exist yet", pin_file(deep).is_file())
    except subprocess.CalledProcessError as e:
        check(f"the git fixture for main() could be built ({e.stderr.strip()})", False)
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def main(argv=None, agent_dir=None, repo_url=REPO_URL):
    """The command line. `agent_dir` and `repo_url` default to this repository and GitHub; the
    self-test passes a temporary folder and a local repository, so that main() runs offline."""
    argv = sys.argv[1:] if argv is None else argv
    if "--self-test" in argv:
        sys.exit(self_test())
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true",
                        help="Verify SHA alignment only; no clone/checkout.")
    parser.add_argument("--renv-lock", metavar="PATH",
                        help="Explicit path to renv.lock (overrides candidate search).")
    parser.add_argument("--allow-head-fallback", action="store_true",
                        help="Accept HEAD fallback if SHA and version tag are both "
                             "unavailable on GitHub (default: refuse with exit 3).")
    parser.add_argument("--self-test", action="store_true",
                        help="Run the offline controls of the pin record and its canary, then exit.")
    args = parser.parse_args(argv)

    agent_dir = Path(__file__).resolve().parent.parent if agent_dir is None else Path(agent_dir)
    cache_dir = agent_dir / ".cache" / "sources"
    dest = cache_dir / PACKAGE

    lock_path = resolve_renv_lock(agent_dir, args.renv_lock)
    rec = load_magpie4_record(lock_path)
    version = rec["Version"]
    sha = rec.get("RemoteSha", "")
    if not sha:
        sys.exit(f"{PACKAGE} entry in {lock_path} has no RemoteSha. Cannot pin.")

    print(f"[sync_magpie4_clone] renv.lock: {lock_path}")
    print(f"[sync_magpie4_clone] pinned: {PACKAGE} v{version} @ {sha[:10]}")

    if args.check:
        live = current_sha(dest)
        if not live:
            print(f"  Not cloned. Run without --check to clone. Exit code 2.")
            sys.exit(2)
        aligned = sha.startswith(live) or live.startswith(sha[:10])
        print(f"  local HEAD: {live} {'✓ aligned' if aligned else '✗ MISMATCH'}")
        canary_ok, msg = pin_canary(agent_dir, lock_path)
        print(f"  {msg}")
        sys.exit(0 if (aligned and canary_ok) else 1)

    # Already at the pinned SHA? No-op.
    if (dest / ".git").exists():
        live = current_sha(dest)
        if live and sha.startswith(live):
            print(f"  {PACKAGE} v{version} already at {sha[:10]} — no-op.")
            # Refresh the pin record to keep captured_at current.
            pins_file = write_version_pins(
                agent_dir, version, sha, str(dest), str(lock_path), "sha"
            )
            print(f"  pin record refreshed: {pins_file}")
            return
        print(f"  {PACKAGE} v{version}: fetching to checkout {sha[:10]}...")
        try:
            run(["git", "-C", str(dest), "fetch", "--quiet", "origin"])
        except subprocess.CalledProcessError as e:
            print(f"  WARNING: fetch failed: {e.stderr.strip()}")
    else:
        cache_dir.mkdir(parents=True, exist_ok=True)
        print(f"  Cloning {repo_url} → {dest}...")
        try:
            run([
                "git", "clone",
                "--filter=blob:none", "--no-checkout", "--quiet",
                repo_url, str(dest),
            ])
        except subprocess.CalledProcessError as e:
            sys.exit(f"ERROR cloning {PACKAGE}: {e.stderr.strip()}")

    resolution = checkout_pinned(dest, sha, version, allow_head_fallback=args.allow_head_fallback)
    if resolution is None:
        # HEAD-fallback was refused. Do NOT write the pin record (caller
        # would otherwise consume a downgraded pin without realizing).
        sys.exit(3)

    final_sha = current_sha(dest)
    print(f"  {PACKAGE} v{version} cached at {dest} (HEAD: {final_sha}, resolution: {resolution})")

    pins_file = write_version_pins(
        agent_dir, version, sha, str(dest), str(lock_path), resolution
    )
    print(f"  pin record: {pins_file}")


if __name__ == "__main__":
    main()
