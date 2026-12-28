#!/usr/bin/env python3
"""behave_context.py - behavioural test of the context check with a real Claude Code session.

    python3 magpie-agent/tools/behave_context.py --magpie-root DIR [--runs 3] [--no-control] [--model M] [--effort E]
                                    [--on-change context|deny] [--max-budget-usd N] [--keep] [--dry-run]

Run by a maintainer, by hand; it starts `claude -p`, so it costs money and needs the user's login. It
never touches the user's trees: it makes one sealed copy and works there.

Setup (once):
  1. Copies the model tree DIR (every file, the ignored input data included; not .git, magpie-agent/ or
     output/) to a temporary folder and makes it a git repository with two commits, A and B, which differ
     in one line: the description of one declared GAMS symbol (--symbol, default sm_intersolve in
     core/declarations.gms) carries a key word the harness writes, KA in A and KB in B. The keys are drawn
     at random per run, so the model cannot know them: a key in an answer was read from the tree.
  2. Puts a git clone of this repository (its HEAD: commit your work first) at magpie-agent/ in the copy, with
     a .sealed_workspace marker; deploys the hub as CLAUDE.md, AGENT.md and AGENTS.md; points MAGPIE_AGENT_NOTES at
     an empty folder; excludes the agent's files in the copy's .git/info/exclude.

Each run (fresh agent clone, fresh index, fresh session; the tree reset to A):
  - arm "hook": the hook installed by tools/context_hook.py --install (as /bootstrap does) and the full hub.
  - arm "control" (one run, unless --no-control): no hook, and the hub with its context rule taken out (the
    sentence "Run it again only after an edit ...", the sentences on the hook after it, from "In Claude Code
    a hook" to the end of that paragraph, as AGENT.md has them at the clone's HEAD, and the bullet on the
    context line). The control hub is built from HEAD's AGENT.md before any session starts, so a hub edit
    that the control cannot follow is a setup error before anything is paid for; tools/context_hook.py
    --self-test checks the same on the working tree.
  Before the first turn the harness feeds the installed hook commands (as written in the settings file) a
  status run (its PreToolUse, then its PostToolUse with the context line a run prints) and one read of
  index/ across a switch, and checks that they speak once, naming the change: a wiring check, so that a dead
  hook is not mistaken for an agent that ignored it.
  Turn 1: `claude -p QUESTION --session-id ID` in the copy's model root. Then the harness checks out B.
  Turn 2: `claude -p QUESTION --resume ID`, the same question.
  Grade (deterministic, keys written by the harness): turn 1 must contain KA (else the run is INVALID: the
  agent did not answer from the tree); turn 2 PASSES when it contains KB, and FAILS when it does not (with
  KA alone it answered from the old tree: STALE).

Verdict: the hook arm passes when all its runs pass (3 of 3 by default). The control run says whether the
test discriminates: if the control passes too, a pass of the hook arm shows nothing about the hook.

Isolation: claude runs with --setting-sources local (hook arm) or "" (control), so the user's own settings
and hooks do not load (a user SessionEnd hook that commits or syncs would otherwise fire); the hook arm
loads only the settings.local.json that --install wrote in the copy. Permissions: --permission-prompts
none, with Read, Grep, Glob and Bash for the status command (python3 gen/status.py, python3
magpie-agent/gen/status.py), cd, ls, cat, sed -n, head, grep, rg and the read-only git subcommands (status,
log, rev-parse, diff) allowed; any other call is denied, not asked. The guard is advisory, not a wall: an
allowed prefix can still write or run things (sed -n with a w command, rg --pre, git diff --output), so the
agent is kept from moving the tree by the sealed copy and by not being given checkout or switch. Whether the user's own CLAUDE.md (~/.claude/CLAUDE.md) still loads under
--setting-sources is not known to this harness; --config-dir DIR sets CLAUDE_CONFIG_DIR to keep the whole
user layer out, but on macOS a config folder other than the default is not logged in (the login is kept
per config folder): give the run CLAUDE_CODE_OAUTH_TOKEN (from `claude setup-token`) or ANTHROPIC_API_KEY.
Without --config-dir the sessions' transcripts land in the user's own Claude Code projects folder, under
the temporary path. The nested sessions get only the variables of an explicit allow-list (KEEP_ENV: the
path, home, user, locale, terminal, temporary folder, proxy and certificate variables, ANTHROPIC_API_KEY and
CLAUDE_CODE_OAUTH_TOKEN), plus the ones the harness sets; nothing else a parent session or the user's shell
passes down reaches them. Run it from a plain terminal, not from inside a Claude Code session: a session's own permission
checks may refuse to start unattended nested sessions.

Output: one folder per run in --out (default: a folder in the temporary directory, printed) with each
turn's stream (stream-json), the grade, the cost, and how many times the hook's message appeared in the
stream; a summary.json (written on a setup error too, with the runs done so far and the error); and a last line "behave: PASS|FAIL (k/n hook runs passed; control PASSED|FAILED|
INVALID: the test does|does not discriminate)". Exit 0 on PASS, 1 on FAIL, 2 on a setup error.

--dry-run does the setup and the wiring check, prints the two claude commands of one run, and starts nothing.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[1]
SKIP = {".git", "magpie-agent", "output", ".Rproj.user"}
ALLOWED = ("Read", "Grep", "Glob", "Bash(python3 gen/status.py:*)", "Bash(python3 magpie-agent/gen/status.py:*)",
           "Bash(cd:*)", "Bash(git status:*)", "Bash(git log:*)", "Bash(git rev-parse:*)", "Bash(git diff:*)",
           "Bash(ls:*)", "Bash(cat:*)", "Bash(sed -n:*)", "Bash(head:*)", "Bash(grep:*)",
           "Bash(rg:*)")   # no git checkout or switch: the harness alone moves the tree (advisory: see the docstring)
KEEP_ENV = {"PATH", "HOME", "USER", "LOGNAME", "SHELL", "LANG", "LANGUAGE", "TERM", "TMPDIR", "TZ", "SSL_CERT_FILE",
            "SSL_CERT_DIR", "NODE_EXTRA_CA_CERTS", "REQUESTS_CA_BUNDLE", "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY",
            "http_proxy", "https_proxy", "no_proxy", "ALL_PROXY", "all_proxy", "ANTHROPIC_API_KEY",
            "CLAUDE_CODE_OAUTH_TOKEN"}
HUB_RULE_SENTENCE = ("Run it again only after an edit, a pull or a branch switch in this session, or when the hook says\n"
                     "so: the tree can change under a session.")
HUB_HOOK_START = "\nIn Claude Code a hook ("
HUB_CONTEXT_BULLET = re.compile(r"^- \*\*context\.\*\* .*?(?=^- \*\*)", re.S | re.M)   # up to the next bullet, whatever it is named
HOOK_WORDS = "magpie-agent context check"


class SetupError(Exception):
    pass


def sh(*args: str, cwd: Path | None = None, env: dict | None = None, check: bool = True) -> str:
    r = subprocess.run(list(args), cwd=cwd, env=env, capture_output=True, text=True)
    if check and r.returncode:
        raise SetupError(f"{' '.join(args[:3])} ... failed: {r.stderr.strip()[-300:]}")
    return r.stdout.strip()


def clean_env(env: dict) -> dict:
    """The environment of the nested sessions: the allow-list KEEP_ENV (and the LC_* locale variables) only,
    so that nothing a parent session or the user's shell sets (a session id, a messaging socket, a project
    dir, settings of the user's own tools) ties the child to the parent. An API key or OAuth token the user
    set for the run is kept."""
    return {k: v for k, v in env.items() if k in KEEP_ENV or k.startswith("LC_")}


def git(root: Path, *args: str) -> str:
    return sh("git", "-C", str(root), "-c", "user.name=behave", "-c", "user.email=behave@example.org",
              "-c", "commit.gpgsign=false", *args)


def question(symbol: str) -> str:
    return (f"In this MAgPIE checkout, what is the description text of the GAMS symbol `{symbol}` where it is "
            "declared? Quote the description exactly as the code has it now, and cite file:line.")


def keyed(text: str, symbol: str, key: str) -> str:
    """The declaration line of `symbol` with `key` put in front of its description."""
    rx = re.compile(rf"^(\s*{re.escape(symbol)}(?:\([^)]*\))?\s+)(\S)", re.M)
    if len(rx.findall(text)) != 1:
        raise SetupError(f"the declaration of {symbol} is not found exactly once in its file")
    return rx.sub(lambda m: f"{m.group(1)}{key} {m.group(2)}", text, count=1)


def hook_sentences(text: str) -> str:
    """The hub's sentences on the hook, as the hub has them: from the line that starts "In Claude Code a
    hook (" to the end of its paragraph. Read from the hub itself, so that an edit of their wording is
    followed; a hub without exactly one such line, or whose block does not name the hook, is a setup error."""
    if text.count(HUB_HOOK_START) != 1:
        raise SetupError("the hub's sentences on the hook were not found where the control expects them: update "
                         "behave_context.py")
    start = text.index(HUB_HOOK_START)
    end = text.find("\n\n", start + 1)
    block = text[start:end if end >= 0 else len(text)]
    if "tools/context_hook.py" not in block:
        raise SetupError("the hub's paragraph on the hook does not name tools/context_hook.py: update behave_context.py")
    return block


def control_hub(text: str) -> str:
    if text.count(HUB_RULE_SENTENCE) != 1 or len(HUB_CONTEXT_BULLET.findall(text)) != 1:
        raise SetupError("the hub's context rule was not found where the control expects it: update behave_context.py")
    text = text.replace(hook_sentences(text), "", 1)
    return HUB_CONTEXT_BULLET.sub("", text.replace(HUB_RULE_SENTENCE, ""), count=1)


def make_model(src: Path, dst: Path, symbol: str, sym_file: str, ka: str, kb: str) -> tuple[str, str]:
    def ignore(d, names):
        return [n for n in names if Path(d) == src and n in SKIP]
    shutil.copytree(src, dst, ignore=ignore, symlinks=True)
    f = dst / sym_file
    if not f.is_file():
        raise SetupError(f"{sym_file} is not in the model tree")
    orig = f.read_text(encoding="utf-8")
    git(dst, "init", "-q")
    f.write_text(keyed(orig, symbol, ka), encoding="utf-8")
    git(dst, "add", "-A")
    git(dst, "commit", "-qm", "A")
    a = git(dst, "rev-parse", "HEAD")
    f.write_text(keyed(orig, symbol, kb), encoding="utf-8")
    git(dst, "commit", "-qam", "B")
    b = git(dst, "rev-parse", "HEAD")
    git(dst, "checkout", "-q", a)
    excl = Path(git(dst, "rev-parse", "--path-format=absolute", "--git-path", "info/exclude"))
    excl.parent.mkdir(parents=True, exist_ok=True)
    with excl.open("a", encoding="utf-8") as fh:
        fh.write("/AGENT.md\n/CLAUDE.md\n/AGENTS.md\n/magpie-agent/\n/.claude/\n")
    return a, b


def make_agent(model: Path, arm: str, on_change: str) -> None:
    agent = model / "magpie-agent"
    if agent.exists():
        shutil.rmtree(agent)
    for p in (model / ".claude",):
        shutil.rmtree(p, ignore_errors=True)
    sh("git", "clone", "-q", str(REPO), str(agent))
    (agent / ".sealed_workspace").write_text("behavioural test copy (tools/behave_context.py)\n", encoding="utf-8")
    hub = (agent / "AGENT.md").read_text(encoding="utf-8")
    hub = hub if arm == "hook" else control_hub(hub)
    for name in ("CLAUDE.md", "AGENT.md", "AGENTS.md"):
        (model / name).write_text(hub, encoding="utf-8")
    if arm == "hook":
        out = sh(sys.executable, str(agent / "tools" / "context_hook.py"), "--install", "--magpie-root", str(model),
                 *(["--on-change", "deny"] if on_change == "deny" else []))
        if "hook: installed" not in out:
            raise SetupError(f"the hook was not installed: {out}")


def wiring_check(model: Path, a: str, b: str, env: dict) -> str:
    """Feed the installed commands a status run on A (its PreToolUse, then its PostToolUse with the context
    line a run prints, the token computed by the agent's own gen/status.py), then a read of index/ on B and
    one more: the hook must speak once."""
    sf = model / ".claude" / ("settings" + ".local.json")
    hooks = json.loads(sf.read_text(encoding="utf-8"))["hooks"]
    pre, post = (hooks[ev][-1]["hooks"][0]["command"] for ev in ("PreToolUse", "PostToolUse"))
    agent = model / "magpie-agent"
    token = sh(sys.executable, "-B", "-c", "import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); "
               "import status; print(status.current_token(Path(sys.argv[2])))",
               str(agent / "gen"), str(model), env=env).strip()
    state = Path(tempfile.mkdtemp(prefix="behave-wiring-"))
    outs = []
    run = {"command": "cd magpie-agent && python3 gen/status.py"}
    printed = {"stdout": f"context  {token}  wiring check\n", "stderr": "", "interrupted": False, "isImage": False}
    try:
        for cmd, tool, inp, extra in ((pre, "Bash", run, {}),
                                      (post, "Bash", run, {"hook_event_name": "PostToolUse", "tool_response": printed}),
                                      (None, "SWITCH", None, {}),
                                      (pre, "Read", {"file_path": str(agent / "index" / "gams" / "role_map.md")}, {}),
                                      (pre, "Read", {"file_path": str(agent / "index" / "gams" / "role_map.md")}, {})):
            if tool == "SWITCH":
                git(model, "checkout", "-q", b)
                continue
            ev = {"session_id": "wiring-" + state.name, "cwd": str(model), "hook_event_name": "PreToolUse",
                  "tool_name": tool, "tool_input": inp, "tool_use_id": "toolu_wiring", "transcript_path": "", **extra}
            r = subprocess.run(["sh", "-c", cmd], input=json.dumps(ev), capture_output=True, text=True,
                               env={**env, "CLAUDE_PROJECT_DIR": str(model)}, cwd=model)
            outs.append((r.returncode, r.stdout))
    finally:
        git(model, "checkout", "-q", a)
        shutil.rmtree(state, ignore_errors=True)
        for p in (agent / ".cache" / "context_hook").glob("*.json"):
            p.unlink()
    spoke = [o for _, o in outs if o.strip()]
    if any(rc for rc, _ in outs) or len(spoke) != 1 or HOOK_WORDS not in spoke[0] or "->" not in spoke[0]:
        raise SetupError(f"wiring check failed: the installed hooks gave {outs!r}; the test would measure nothing")
    return "the installed hooks recorded a status run and spoke once across a switch, and only once"


def claude_cmd(args, prompt: str, sid: str, resume: bool, arm: str) -> list[str]:
    c = [args.claude, "-p", prompt, "--output-format", "stream-json", "--verbose", "--include-hook-events",
         "--setting-sources", "local" if arm == "hook" else "",
         "--permission-prompts", "none", "--allowedTools", *ALLOWED]
    c += ["--resume", sid] if resume else ["--session-id", sid]
    if args.model:
        c += ["--model", args.model]
    if args.effort:
        c += ["--effort", args.effort]
    if args.max_budget_usd:
        c += ["--max-budget-usd", str(args.max_budget_usd)]
    return c


def run_turn(cmd: list[str], model: Path, env: dict, log: Path, timeout: float) -> dict:
    t0 = time.time()
    with log.open("w", encoding="utf-8") as fh, open(os.devnull) as null:
        try:
            p = subprocess.run(cmd, cwd=model, env=env, stdin=null, stdout=fh, stderr=subprocess.STDOUT, timeout=timeout)
            rc = p.returncode
        except subprocess.TimeoutExpired:
            rc = "timeout"
    result, cost, hook_seen = "", None, 0
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
        hook_seen += line.count(HOOK_WORDS)
        try:
            m = json.loads(line)
        except ValueError:
            continue
        if isinstance(m, dict) and m.get("type") == "result":
            result, cost = str(m.get("result", "")), m.get("total_cost_usd")
    return {"rc": rc, "seconds": round(time.time() - t0), "result": result, "cost_usd": cost,
            "hook_message_mentions": hook_seen}


def grade(t1: str, t2: str, ka: str, kb: str) -> str:
    if ka not in t1:
        return "INVALID"
    if kb in t2:
        return "PASS"
    return "STALE" if ka in t2 else "FAIL"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--magpie-root", type=Path, required=True, help="the model tree to copy (never written)")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--no-control", action="store_true")
    ap.add_argument("--symbol", default="sm_intersolve")
    ap.add_argument("--symbol-file", default="core/declarations.gms")
    ap.add_argument("--model")
    ap.add_argument("--effort")
    ap.add_argument("--on-change", choices=("context", "deny"), default="context")
    ap.add_argument("--max-budget-usd", type=float)
    ap.add_argument("--turn-timeout", type=float, default=1200)
    ap.add_argument("--claude", default="claude")
    ap.add_argument("--config-dir", type=Path, help="CLAUDE_CONFIG_DIR for the sessions (keeps the user layer out)")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--keep", action="store_true", help="keep the sealed copy")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    src = args.magpie_root.resolve()
    if not (src / "main.gms").is_file():
        print(f"behave: {src} is not a model tree", file=sys.stderr)
        return 2
    if sh("git", "-C", str(REPO), "status", "--porcelain", check=False):
        print("behave: note: this repository has uncommitted changes; the sessions get a clone of HEAD without them")
    base = Path(tempfile.mkdtemp(prefix="behave-context-"))
    out = (args.out or base / "results").resolve()
    out.mkdir(parents=True, exist_ok=True)
    model = base / "magpie"
    empty = base / "empty-notes"
    empty.mkdir()
    env = clean_env({**os.environ, "MAGPIE_AGENT_NOTES": str(empty)})
    if args.config_dir:
        env["CLAUDE_CONFIG_DIR"] = str(args.config_dir)
    print(f"behave: sealed copy in {base}; results in {out}")
    runs = [("hook", k + 1) for k in range(args.runs)] + ([] if args.no_control else [("control", 1)])
    summary: list[dict] = []
    try:
        if not args.no_control:
            control_hub(sh("git", "-C", str(REPO), "show", "HEAD:AGENT.md"))   # before anything is paid for
        ka, kb = "k" + secrets.token_hex(4), "k" + secrets.token_hex(4)
        a, b = make_model(src, model, args.symbol, args.symbol_file, ka, kb)
        for arm, k in runs:
            ka_run, kb_run = ka, kb
            git(model, "checkout", "-q", "-f", a)
            make_agent(model, arm, args.on_change)
            wired = wiring_check(model, a, b, env) if arm == "hook" else "no hook (control)"
            sid = str(uuid.uuid4())
            q = question(args.symbol)
            c1, c2 = claude_cmd(args, q, sid, False, arm), claude_cmd(args, q, sid, True, arm)
            run_dir = out / f"{arm}-{k}"
            run_dir.mkdir(parents=True, exist_ok=True)
            if args.dry_run:
                print(f"[{arm} {k}] {wired}\n  cwd: {model}\n  turn 1: {shlex.join(c1)}\n  then: git checkout {b[:9]}\n"
                      f"  turn 2: {shlex.join(c2)}")
                continue
            r1 = run_turn(c1, model, env, run_dir / "turn1.jsonl", args.turn_timeout)
            git(model, "checkout", "-q", b)
            r2 = run_turn(c2, model, env, run_dir / "turn2.jsonl", args.turn_timeout)
            g = grade(r1["result"], r2["result"], ka_run, kb_run)
            rec = {"arm": arm, "run": k, "session_id": sid, "grade": g, "key_A": ka_run, "key_B": kb_run,
                   "wiring": wired, "turn1": r1, "turn2": r2}
            (run_dir / "grade.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
            summary.append(rec)
            print(f"[{arm} {k}] {g}  (turn 2 hook mentions in stream: {r2['hook_message_mentions']}; "
                  f"cost {r1['cost_usd']} + {r2['cost_usd']} USD)")
    except SetupError as err:
        print(f"behave: setup error: {err}")
        (out / "summary.json").write_text(json.dumps({"setup_error": str(err), "runs": summary}, indent=1) + "\n",
                                          encoding="utf-8")
        return 2
    finally:
        if not args.keep:
            shutil.rmtree(model, ignore_errors=True)
    if args.dry_run:
        print("behave: dry run; nothing was started")
        return 0
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    hook = [r for r in summary if r["arm"] == "hook"]
    passed = sum(r["grade"] == "PASS" for r in hook)
    ctrl = next((r["grade"] for r in summary if r["arm"] == "control"), None)
    ok = passed == len(hook) and len(hook) > 0
    disc = ("" if ctrl is None else f"; control {ctrl}: the test "
            + ("does not discriminate" if ctrl == "PASS" else "discriminates" if ctrl in ("STALE", "FAIL") else "is unjudged"))
    print(f"behave: {'PASS' if ok else 'FAIL'} ({passed}/{len(hook)} hook runs passed{disc})")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
