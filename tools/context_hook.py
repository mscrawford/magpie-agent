#!/usr/bin/env python3
"""context_hook.py - Claude Code PreToolUse and PostToolUse hooks that enforce the hub's context rule.

    python3 magpie-agent/tools/context_hook.py [--post] [--magpie-root DIR] [--on-change context|deny]   (a hook: one event on stdin)
    python3 magpie-agent/tools/context_hook.py --install [--settings FILE] [--magpie-root DIR] [--on-change deny]
    python3 magpie-agent/tools/context_hook.py --installed [--settings FILE] [--magpie-root DIR] [--on-change deny]
    python3 magpie-agent/tools/context_hook.py --uninstall [--settings FILE]
    python3 magpie-agent/tools/context_hook.py --self-test

The hub tells the agent to run the status command (python3 magpie-agent/gen/status.py) once per reply, and again after
an edit, a pull or a branch switch, and to treat whatever it read under an old context token as void. A sentence can be skipped. This hook checks it.

Claude Code runs the hook before each Read, Grep, Glob and Bash call (PreToolUse), and passes the call as
JSON on standard input (session_id, cwd, tool_name, tool_input). A call touches this repository's index/
when it is a Read or Grep inside it, a Grep or Glob over a folder that contains it, a Glob whose pattern
names it or can match a path in it (../ind*/**, an absolute .../ind*, ** across folders, in Bash too), or a Bash command
that names it (in any letter case), names a path inside it (paths are compared by file identity, so INDEX/
on a case-insensitive file system is index/), has a glob that can match a path in it (cat ind*/gams/...,
cat */*/gams/... from the model root), or runs a recursive grep, rg, ag, ack, find or fd over a folder that
contains it (grep -rn pm_x . in the agent folder; rg is counted even where it would skip ignored files).
Globs are matched component by component against the index's own path, never by listing folders, so a
folder of many run folders beside the model costs nothing. A cd is followed (into a glob's first match too)
for the rest of its shell, and any command run inside index/ counts; a cd to a variable set outside the command makes the folder unknown, and relative
paths after it are not looked at. A variable the command line sets (X=..., export X=...) is put into the
paths that use it; one set from a command's output ($(...), read), used in a path of a reading tool (cat,
grep, ls, sed, python, ...), counts as a read that may touch index/; one set outside the command ($X from
the environment; $HOME and $PWD excepted) or a for loop's variable is not known, and its paths are not
looked at. The first 400 words of a command are resolved as paths; later ones only when they may name the
index (a component starting with "ind", or a glob character). Other calls cost one Python start and nothing else.
For those that do, the hook computes the context token the status command prints (gen/status.py
current_token: the same hashing, no build) and compares it with the token this session last saw:

  same token          nothing is said.
  another token       the agent is told, once for this change, that the tree changed (old -> new token),
                      that what it read under the old token is void, the result of this call included,
                      and to run the status command. The new token is then the one seen.
  no token seen yet   the agent is told, once per session, that no status run was seen before this read.

A status run is recorded after it ran, by the PostToolUse hook (--post, for Bash calls): the token seen
becomes the one the run printed (its "context <token>" line in tool_response's stdout, stderr, output or
content), whatever its exit code (the status command exits 1 or 3 after printing its lines when an index is
busy, not built or failed). Not recorded: a call that was denied (no PostToolUse event comes), interrupted
or failed (tool_response.interrupted or is_error true), or whose output has no context line. When the
event has none of these fields (no tool_response, or one with no output field and no exit code), the run
is counted with the token computed then, and the agent is told so once per session: the check fails open.
The PreToolUse hook records nothing for a status run and says nothing about it (a read of index/ in the
same command is left to the run's PostToolUse), unless the run hides its lines; then the command is judged
as a read.

A Bash command counts as a status run only when a Python interpreter (python, python3, python3.N, or a path
to one) starts a command with gen/status.py as its script (a file that exists where the command runs,
after any cd before it), checking the hook's model root (its --magpie-root, abbreviated or not, or the
default that gen/model_root.py gives for the folder it runs in), without --help, -h or --self-test (or an abbreviation of them,
--hel, --self), and when its lines reach the agent:
  - the run is certain: the first command, or after ; or a newline, or after && of cd, true or : (not
    after ||, nor && of another command, nor after exit, exec COMMAND, or set -e and a command that may
    fail; not in the background with &);
  - standard output is not redirected (>, >>, >|, &>, 1>), by the command, an enclosing ( ... ) or
    { ...; }, or an earlier exec >FILE in the same shell; not captured ($(...), backquotes);
  - a later stage of its pipe is cat (without files), tee, less, more or head of at least one line, with
    its own output not redirected (sort, tail, grep -v and the rest may drop the token line; the PostToolUse
    hook leaves those to the output it reads).
Reading the file (grep, sed, git diff, echo gen/status.py) is not a run. Calls of other tools pass untouched.

The message goes out as additionalContext, which Claude Code shows the agent with the tool's result: it
cannot stop the call it rides on, so it says that result is void too. --on-change deny refuses the one
call on which a change (or the missing status run) is found instead, with the message as the reason;
the agent sees it before acting, and the retry goes through. The default is context.

The hook never blocks a call by failing. An error inside it, standard input that is not UTF-8 included,
lets the call through and says so the first time in a session ("the context check could not run: ...");
later calls are still checked, and a later error is silent. A session's state is keyed by its session_id
(for an event that cannot be parsed, by the id found in its text, else by the calling process). The
load-compare-save of the state is serialised by a lock on the state file (fcntl.flock, waited for at most
2 s; without it the call goes on unlocked), so parallel calls tell a change once. It never builds an index:
the status command does that under its lock. Per-session state (the token seen, whether an error, a stale
entry, a missing model or a fallback was reported) is kept in .cache/context_hook/ (git-ignored; the
environment variable MAGPIE_AGENT_HOOK_STATE_DIR names another folder, as the self-test does), one small
file per session and model root, named by a hash; files older than 14 days are removed when a new one is
written. When that folder cannot be written, a folder in the system's temporary directory is used.

--install merges two hook entries into a Claude Code settings file (default: .claude/settings.local.json in
the model root, the folder most sessions start in; gen/model_root.py finds it, and where the model's magpie-agent is a
link to this folder, the entries name that model with --magpie-root): PreToolUse for Read|Grep|Glob|Bash and PostToolUse for
Bash. It leaves every other key and hook as it is, writes the file only when its content changes, keeps its
indent (spaces, a tab, or one line) and final newline, and puts the command shims beside it (below). It
refuses a model root without main.gms and modules/. Running it twice installs once. An entry is this hook's
only when its command has exactly the form --install writes (test -f HOOK && python3 HOOK [--post]
[--magpie-root ROOT] [--on-change deny] || true, HOOK a path ending in tools/context_hook.py, --on-change
only without --post), or is a command of the shipped settings. Such an entry is current when it is the one
entry of its event and has the matcher and command --install writes, with any positive timeout (a timeout
the user set is kept); any other entry of this hook is stale and is replaced, while a current one is left in
place. A command of the user's own that merely mentions this file, or the same words in other quoting, is
never touched. --installed says whether the file holds both current entries and the shims (exit 0) or not
(exit 1). --uninstall removes this hook's entries and shims and nothing else; a settings file left as {} is
removed, and so are a commands/ folder and a .claude/ folder left empty. The shim of a renamed command
(update.md, now magpie-update.md) is named by --installed and removed by --install and --uninstall, only when
this tool wrote it; a file of that name it did not write (an edited shim, or the user's own) is never removed, and
--installed and --install name it, since it clashes with Claude Code's built-in command of that name. A settings file that is not a JSON object, or whose hooks, hooks.PreToolUse or
hooks.PostToolUse has another type, is never rewritten (exit 2).
A symlinked settings file is written through the link. The command written runs `python3 <this file>` only
when the file exists and always ends with `|| true`: a missing or broken hook can never turn into a blocking
exit code.

The repository also ships .claude/settings.json, which runs this hook (with --shipped, and --shipped --post)
for sessions started in this folder. A shipped run steps aside when the launch folder's settings.local.json
holds an installed entry of the same event that would run (its hook file is this file, its --magpie-root is a
model tree, its matcher covers the event's tools), so that one hook runs, with the root the user gave. When
only the other event's installed entry would run, the shipped run does the work on that entry's root, so
that both write one session state. An installed entry that would not run, or a missing one beside one that
would, is stale: the shipped run then checks the session itself and says once which command repairs the
entry (--install --settings FILE) and which removes it (--uninstall --settings FILE). A shipped run that
finds no model tree (a session started in this folder with the model elsewhere, before /bootstrap) says
once that the check is not running.

Exit code: 0 as a hook, always (the process exits 0; the installed and shipped commands end with
|| true as well). --install, --uninstall: 0 done, 2 the settings file or the root cannot be used.
--installed: 0 current, 1 stale or absent, 2 the settings file cannot be used. --self-test: 0 when every
check passes, 1 otherwise. A bad flag beside one of those exits 2; any other internal error exits 2 (1 for
--self-test) with a message on standard error.
"""
from __future__ import annotations

import argparse
import contextlib
import fnmatch
import glob as globlib
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "gen"))             # gen -> `from agent_commands import`
import model_root  # noqa: E402
from agent_commands import HOOK_CMD, STATUS_CMD  # noqa: E402

INDEX_DIR = REPO / "index"
# The per-session state folder. STATE_ENV names another one; the self-test sets it to a temporary folder, for the
# hook processes it starts too, so that it leaves no .cache/context_hook/ in the checkout.
STATE_ENV = "MAGPIE_AGENT_HOOK_STATE_DIR"
STATE_DIR = Path(os.environ[STATE_ENV]) if os.environ.get(STATE_ENV) else REPO / ".cache" / "context_hook"
STATE_MAX_AGE = 14 * 86400
LOCK_WAIT = 2.0                         # seconds a call waits for another call's load-compare-save
TOOLS = ("Read", "Grep", "Glob", "Bash")
MATCHER = "|".join(TOOLS)                # the PreToolUse entry
POST_MATCHER = "Bash"                   # the PostToolUse entry: it records the token a status run printed
EVENTS = ("PreToolUse", "PostToolUse")
HOOK_TIMEOUT = 30                       # seconds Claude Code gives the hook (the token takes well under 1 s)
SHIPPED_COMMAND = ('test -f "$CLAUDE_PROJECT_DIR/tools/context_hook.py" && python3 '
                   '"$CLAUDE_PROJECT_DIR/tools/context_hook.py" --shipped || true')
SHIPPED_POST_COMMAND = ('test -f "$CLAUDE_PROJECT_DIR/tools/context_hook.py" && python3 '
                        '"$CLAUDE_PROJECT_DIR/tools/context_hook.py" --shipped --post || true')
ADMIN_FLAGS = ("--self-test", "--install", "--installed", "--uninstall")
NAMES_INDEX = re.compile(r"(?<![\w.-])index(?:/|(?=[\s'\";|&)<>]|$))", re.I)
MAX_WORDS = 400                         # words of a Bash command resolved as paths; later ones pass a string test first


# ---- paths: containment by file identity ----

def _real(p: str | os.PathLike, cwd: str | None) -> str:
    q = Path(os.path.expanduser(str(p)))
    if not q.is_absolute():
        q = Path(cwd or os.getcwd()) / q
    return os.path.realpath(q)


def _ident(p: str) -> tuple[int, int] | None:
    try:
        st = os.stat(p)
        return st.st_dev, st.st_ino
    except (OSError, ValueError):
        return None


def _inside(child: str, parent: str) -> bool:
    """child is parent or under it. Decided by identity (st_dev, st_ino) of child's nearest existing
    ancestors, so that a case variant of a name on a case-insensitive file system is the same folder; by
    the string when parent does not exist."""
    pid = _ident(parent)
    if pid is None:
        return child == parent or child.startswith(parent.rstrip(os.sep) + os.sep)
    c = child
    while True:
        if _ident(c) == pid:
            return True
        up = os.path.dirname(c)
        if up == c:
            return False
        c = up


# ---- a small shell lexer (enough to find commands, their words and their redirections) ----

_REDIR = re.compile(r"(\d*|&)(>>|>&|>\||<<<|<<-|<<|<&|<>|>|<)")
_OPS = ("&&", "||", "|&", ";;", "$(", ";", "|", "&", "(", ")", "`", "\n")
_STOP = set(" \t\n;&|()<>`")


def _lex(cmd: str) -> list[tuple]:
    """Tokens: ("word", text, has_unquoted_glob), ("op", text), ("redir", fd, op). Never raises."""
    toks: list[tuple] = []
    i, n = 0, len(cmd)
    while i < n:
        c = cmd[i]
        if c in " \t":
            i += 1
            continue
        if c == "#":
            j = cmd.find("\n", i)
            i = n if j < 0 else j
            continue
        m = _REDIR.match(cmd, i)
        if m and not cmd.startswith("&&", i):
            toks.append(("redir", m.group(1), m.group(2)))
            i = m.end()
            continue
        op = next((o for o in _OPS if cmd.startswith(o, i)), None)
        if op:
            toks.append(("op", op))
            i += len(op)
            continue
        buf, glob = [], False
        while i < n and cmd[i] not in _STOP:
            ch = cmd[i]
            if ch == "\\" and i + 1 < n:
                buf.append(cmd[i + 1])
                i += 2
            elif ch == "'":
                j = cmd.find("'", i + 1)
                j = n if j < 0 else j
                buf.append(cmd[i + 1:j])
                i = j + 1
            elif ch == '"':
                j = i + 1
                while j < n and cmd[j] != '"':
                    if cmd[j] == "\\" and j + 1 < n:
                        buf.append(cmd[j + 1])
                        j += 2
                        continue
                    buf.append(cmd[j])
                    j += 1
                i = j + 1
            elif ch == "$" and cmd.startswith("$(", i):
                break
            else:
                glob = glob or ch in "*?["
                buf.append(ch)
                i += 1
        toks.append(("word", "".join(buf), glob))
    return toks


def _parse(cmd: str) -> list[dict]:
    """The command as a tree. A list is [{"before": op, "after": op, "pipe": [stage, ...]}]; a stage is a
    simple command {"kind": "simple", "words": [(text, glob)], "redirs": [(fd, op, target)], "captures":
    [list, ...] (the $( ) and backquotes in it), "from_capture": {positions of words a capture follows}} or
    a group {"kind": "group", "subshell": bool, "body": list, "redirs": [...]} (( ... ) or { ...; }).
    Unbalanced input is closed at its end, and a token no rule takes is skipped. Never raises."""
    toks = _lex(cmd)
    pos = 0
    joins = (";", "\n", "&", "&&", "||", ";;")

    def is_close(t, ends) -> bool:
        return (t[0] == "op" and t[1] in ends) or ("}" in ends and t[0] == "word" and t[1] == "}" and not t[2])

    def redirs_after(node: dict) -> dict:
        nonlocal pos
        while pos < len(toks) and toks[pos][0] == "redir":
            t = toks[pos]
            pos += 1
            target = ""
            if pos < len(toks) and toks[pos][0] == "word":
                target = toks[pos][1]
                pos += 1
            node["redirs"].append((t[1], t[2], target))
        return node

    def parse_list(ends) -> list[dict]:
        nonlocal pos
        items, join = [], None
        while pos < len(toks):
            t = toks[pos]
            if is_close(t, ends):
                break
            if t[0] == "op" and t[1] in joins:
                if items:
                    items[-1]["after"] = t[1]
                join = t[1]
                pos += 1
                continue
            start = pos
            stages = parse_pipeline(ends)
            if pos == start:                    # a token no rule takes (a stray ")"): skip it
                pos += 1
                continue
            items.append({"before": join, "after": None, "pipe": stages})
            join = None
        return items

    def parse_pipeline(ends) -> list[dict]:
        nonlocal pos
        stages = [parse_command(ends)]
        while pos < len(toks) and toks[pos][0] == "op" and toks[pos][1] in ("|", "|&"):
            pos += 1
            stages.append(parse_command(ends))
        return stages

    def parse_command(ends) -> dict:
        nonlocal pos
        if pos < len(toks):
            t = toks[pos]
            if t[0] == "op" and t[1] == "(":
                pos += 1
                body = parse_list({")"})
                pos += pos < len(toks)          # the ")"
                return redirs_after({"kind": "group", "subshell": True, "body": body, "redirs": []})
            if t[0] == "word" and t[1] == "{" and not t[2]:
                pos += 1
                body = parse_list(set(ends) | {"}"})
                pos += pos < len(toks) and toks[pos][0] == "word" and toks[pos][1] == "}"
                return redirs_after({"kind": "group", "subshell": False, "body": body, "redirs": []})
        node = {"kind": "simple", "words": [], "redirs": [], "captures": [], "from_capture": set()}
        while pos < len(toks):
            t = toks[pos]
            if t[0] == "op" and t[1] in ends:
                break
            if t[0] == "word":
                if is_close(t, ends) and not node["words"]:
                    break
                node["words"].append((t[1], t[2]))
                pos += 1
            elif t[0] == "redir":
                redirs_after(node)
            elif t[1] in ("$(", "`"):
                pos += 1
                node["captures"].append(parse_list({")"} if t[1] == "$(" else {"`"}))
                pos += pos < len(toks)          # the ")" or "`"
                if node["words"]:
                    node["from_capture"].add(len(node["words"]) - 1)
            else:
                break
        return node

    return parse_list(set())


_PREFIXES = {"env", "time", "command", "exec", "nohup", "nice", "builtin"}
_ASSIGN = re.compile(r"^([A-Za-z_]\w*)=(.*)$", re.S)


def _command(words: list[str]) -> tuple[str, list[str]]:
    """(command name, its arguments), past variable assignments and wrappers such as env and time."""
    k = 0
    while k < len(words):
        w = words[k]
        if _ASSIGN.match(w) or (k and words[k - 1] in _PREFIXES and w.startswith("-")):
            k += 1
        elif w in _PREFIXES:
            k += 1
        else:
            break
    if k >= len(words):
        return "", []
    return os.path.basename(words[k]), words[k + 1:]


def _texts(node: dict) -> list[str]:
    return [w for w, _ in node.get("words", [])]


def _hides_stdout(redirs: list[tuple[str, str, str]]) -> bool:
    """Whether these redirections send standard output anywhere but the tool's result."""
    shown = ("/dev/stdout", "/dev/stderr", "/dev/fd/1", "/dev/fd/2")
    for fd, op, target in redirs:
        if fd == "&" and op in (">", ">>") and target not in shown:
            return True
        if fd in ("", "1") and op in (">", ">>", ">|") and target not in shown:
            return True
        if fd in ("", "1") and op == ">&" and target not in ("1", "2"):
            return True
    return False


# ---- variables, the working directory and the walk over a command ----

_SET = "<set in this command, value unknown>"   # a variable assigned in the command from a command's output
_VAR = re.compile(r"\$(?:\{([A-Za-z_]\w*)\}|([A-Za-z_]\w*))")
_GLOB_CHARS = set("*?[")


def _assignments(items: list[dict]) -> dict[str, str]:
    """NAME -> value for the variables a command line sets (NAME=value, export NAME=value, read NAME): _SET
    when the value comes from a command or is not a literal; None for a for loop's variable (not known)."""
    out: dict[str, str | None] = {}

    def visit(node, _here):
        words = _texts(node)
        k = 0
        while k < len(words) and _ASSIGN.match(words[k]):
            name, value = _ASSIGN.match(words[k]).groups()
            out[name] = _SET if ("$" in value or k in node["from_capture"]) else value
            k += 1
        head = words[k] if k < len(words) else ""
        if head in ("export", "local", "declare", "readonly", "typeset"):
            for j in range(k + 1, len(words)):
                m = _ASSIGN.match(words[j])
                if m:
                    out[m.group(1)] = _SET if ("$" in m.group(2) or j in node["from_capture"]) else m.group(2)
        elif head == "for" and k + 1 < len(words):
            out[words[k + 1]] = None            # its values are the words after "in", looked at as words already
        elif head == "read":
            for w in words[k + 1:]:
                if re.match(r"^[A-Za-z_]\w*$", w):
                    out[w] = _SET
    _visit(items, None, visit, track_cd=False)
    return out


def _subst(w: str, assigns: dict[str, str], here) -> str | None:
    """The word with its variables put in: those the command line sets, $HOME and $PWD. _SET when one was set
    from a command's output; None when one is not known here (set outside the command)."""
    if "$" not in w:
        return w
    unknown = []

    def rep(m):
        name = m.group(1) or m.group(2)
        if name in assigns:
            v = assigns[name]
        elif name == "HOME":
            v = os.path.expanduser("~")
        elif name == "PWD" and isinstance(here, str) and here != _SET:
            v = here
        else:
            v = None
        if v is None or v == _SET:
            unknown.append(v)
            return ""
        return v
    out = _VAR.sub(rep, w)
    if _SET in unknown:
        return _SET
    if unknown or "$" in out:
        return None
    return out


def _cd(args: list[str], here, assigns: dict[str, str]):
    """The directory a cd (or pushd) goes to: a real path, _SET (a variable set in the command from a command's
    output), or None (unknown: cd -, or a variable set outside the command)."""
    args = [a for a in args if a not in ("-P", "-L", "-e", "-@", "--")]
    if not args:
        return os.path.expanduser("~")
    t = args[0]
    if t == "-":
        return None
    t = _subst(t, assigns, here)
    if t is None or t == _SET:
        return t
    t = os.path.expanduser(t)
    if not os.path.isabs(t):
        if not isinstance(here, str) or here == _SET:
            return here if here == _SET else None
        t = os.path.join(here, t)
    if any(c in t for c in _GLOB_CHARS):
        hits = sorted(globlib.glob(t))          # cd takes the first match
        if hits:
            return os.path.realpath(hits[0])
    return os.path.realpath(t)


def _visit(items: list[dict], here, fn, assigns: dict[str, str] | None = None, track_cd: bool = True):
    """Calls fn(simple command, its working directory) for every simple command, in order, captures and
    groups included. A cd changes the directory of what follows it in the same shell: not out of a subshell,
    a capture or a stage of a pipeline of more than one command."""
    for it in items:
        stages = it["pipe"]
        for st in stages:
            h = _visit_one(st, here, fn, assigns, track_cd)
            if len(stages) == 1:
                here = h
    return here


def _visit_one(node: dict, here, fn, assigns, track_cd):
    if node["kind"] == "group":
        h = _visit(node["body"], here, fn, assigns, track_cd)
        return here if node["subshell"] else h
    for cap in node["captures"]:
        _visit(cap, here, fn, assigns, track_cd)
    fn(node, here)
    name, args = _command(_texts(node))
    if track_cd and name in ("cd", "pushd"):
        return _cd(args, here, assigns or {})
    return here


# ---- a run of the status command ----

_PY = re.compile(r"^python(?:3(?:\.\d+)?)?$")
_CANT_FAIL = {"true", ":"}
_ENDS_SHELL = {"exit", "return", "logout"}
_CONTEXT_LINE = re.compile(r"(?m)^\s*(?:\d+\s+)?context\s+([0-9a-f]{12})(?:\s|$)")


def _default_root_of(script: str, here: str | None = None, typed: str | None = None) -> str:
    """The model root gen/status.py at `script` checks without --magpie-root, typed as `typed` in the folder `here`
    (gen/model_root.py default_root)."""
    return str(model_root.default_root(Path(script).parents[1], cwd=here or os.path.dirname(script), typed=typed))


def _same(a: str, b: str) -> bool:
    ia, ib = _ident(a), _ident(b)
    return ia == ib if ia and ib else os.path.realpath(a) == os.path.realpath(b)


def _passes(stage: dict) -> bool:
    """A later stage of a pipeline that shows the status command's first line (its token): cat without files,
    tee, less, more, and head of at least one line, none with its own output redirected."""
    if stage["kind"] != "simple" or _hides_stdout(stage["redirs"]) or stage["captures"]:
        return False
    name, args = _command(_texts(stage))
    if name in ("less", "more", "tee"):
        return True
    if name == "cat":
        return all(a == "-" or a.startswith("-") for a in args)
    if name == "head":
        k = 0
        while k < len(args):
            a = args[k]
            k += 1
            if a in ("-n", "--lines"):
                v = args[k] if k < len(args) else ""
                k += 1
            elif a.startswith("--lines="):
                v = a[len("--lines="):]
            elif a.startswith("-n"):
                v = a[2:]
            elif re.match(r"^-\d+$", a):
                v = a[1:]
            elif a in ("-q", "--quiet", "--silent", "-v", "--verbose", "-"):
                continue
            else:
                return False                    # -c, --bytes and the rest, or a file (head prints it, not the pipe)
            if not re.match(r"^\+?\d+$", v) or int(v.lstrip("+")) < 1:
                return False
        return True
    return False


def _is_status(node: dict, here, ctx: dict) -> bool:
    """A simple command that starts gen/status.py with a Python interpreter, prints its lines (no --help or
    --self-test, abbreviated or not) and checks the hook's model root (ctx["root"]; any root when None)."""
    name, args = _command(_texts(node))
    if not _PY.match(name):
        return False
    rest = list(args)
    while rest and rest[0].startswith("-") and rest[0] != "-":
        rest.pop(0)                             # interpreter options (-u, -B, ...)
    if not rest:
        return False
    script = _subst(rest[0], ctx["assigns"], here)
    if script is None or script == _SET or not (script == "gen/status.py" or script.endswith("/gen/status.py")):
        return False
    script = os.path.expanduser(script)
    if not os.path.isabs(script) and (not isinstance(here, str) or here == _SET):
        return False                            # where the command runs is not known
    path = _real(script, here)
    if not os.path.isfile(path):
        return False                            # no such file where the command runs: it prints no token
    given, flags, k = None, rest[1:], 0
    while k < len(flags):
        a = flags[k]
        k += 1
        opt = a.split("=", 1)[0]
        if a == "-h" or (opt.startswith("--") and len(opt) >= 3
                         and ("--help".startswith(opt) or "--self-test".startswith(opt))):
            return False                        # argparse takes --hel for --help and --self for --self-test
        if opt.startswith("--") and len(opt) >= 3 and "--magpie-root".startswith(opt):
            if "=" in a:
                given = a.split("=", 1)[1]
            elif k < len(flags):
                given, k = flags[k], k + 1
            else:
                return False
    if ctx["root"] is None:
        return True
    if given is None:
        at = here if isinstance(here, str) and here != _SET else None
        if at and ctx.get("cwd") and os.path.realpath(ctx["cwd"]) == at:
            at = ctx["cwd"]                     # the event's own folder, which keeps the name of a link
        status_root = _default_root_of(path, at, script)
    else:
        v = _subst(given, ctx["assigns"], here)
        if v is None or v == _SET or (not os.path.isabs(os.path.expanduser(v)) and not isinstance(here, str)):
            return False
        status_root = _real(v, here)
    return _same(status_root, str(ctx["root"]))


def _status_list(items: list[dict], here, shown: bool, certain: bool, ctx: dict):
    """(found, the working directory after the list). ctx carries the shell's state: errexit, and stdout
    hidden by an earlier exec; a subshell gets a copy."""
    prev_certain, prev_ok, ended, risky = True, True, False, False
    for k, it in enumerate(items):
        before = it["before"]
        if ended or risky:
            run = False
        elif k == 0 or before in (None, ";", "\n", "&"):
            run = certain
        elif before == "&&":
            run = certain and prev_certain and prev_ok
        else:
            run = False                         # after ||: runs only when the command before failed
        stages = it["pipe"]
        item_shown = shown and not ctx["exec_hidden"] and it["after"] != "&"
        found, h = _status_pipe(stages, here, item_shown, run, ctx)
        if found:
            return True, here
        ok = False
        if len(stages) == 1 and stages[0]["kind"] == "simple":
            words = [w for w in _texts(stages[0]) if not _ASSIGN.match(w)]
            name, args = _command(_texts(stages[0]))
            if words[:1] == ["exec"]:
                if len(words) == 1:
                    ctx["exec_hidden"] = ctx["exec_hidden"] or _hides_stdout(stages[0]["redirs"])
                    ok = True
                else:
                    ended = True                # the shell is replaced: nothing after it runs
            elif name in ("cd", "pushd"):
                here = h if run else None
                ok = isinstance(here, str) and here != _SET and os.path.isdir(here)
            elif name in _ENDS_SHELL:
                ended = True
            elif name == "set" and (any(re.match(r"^-[A-Za-z]*e", a) for a in args) or "errexit" in args):
                ctx["errexit"] = ok = True
            else:
                ok = name in _CANT_FAIL or (name == "" and not stages[0]["captures"])
        elif len(stages) == 1:
            here = h
        if ctx["errexit"] and not ok:
            risky = True
        prev_certain, prev_ok = run, ok
    return False, here


def _status_pipe(stages: list[dict], here, shown: bool, certain: bool, ctx: dict):
    after = here
    for k, st in enumerate(stages):
        st_shown = shown and (not ctx["strict"] or all(_passes(x) for x in stages[k + 1:]))
        sub = ctx if len(stages) == 1 else dict(ctx)
        if st["kind"] == "group":
            found, h = _status_list(st["body"], here, st_shown and not _hides_stdout(st["redirs"]), certain,
                                    dict(sub) if st["subshell"] else sub)
            if found:
                return True, here
            if len(stages) == 1 and not st["subshell"]:
                after = h
        else:
            if certain and st_shown and not _hides_stdout(st["redirs"]) and _is_status(st, here, ctx):
                return True, here
            name, args = _command(_texts(st))
            if len(stages) == 1 and name in ("cd", "pushd"):
                after = _cd(args, here, ctx["assigns"])
    return False, after


def runs_status(event: dict, root=None, strict: bool = True) -> bool:
    """A Bash call that runs the status command so that its lines reach the agent (see the docstring).
    root: the hook's model root, which the run must check (None: any). strict: a later pipe stage must be
    one that shows the first line; the PostToolUse check, which reads the output, passes strict=False."""
    inp = event.get("tool_input")
    cmd = inp.get("command") if isinstance(inp, dict) else None
    if event.get("tool_name") != "Bash" or not isinstance(cmd, str) or "status.py" not in cmd:
        return False
    tree = _parse(cmd)
    ctx = {"errexit": False, "exec_hidden": False, "root": root, "strict": strict, "assigns": _assignments(tree),
           "cwd": event.get("cwd")}
    here = os.path.realpath(event.get("cwd") or os.getcwd())
    return _status_list(tree, here, True, True, ctx)[0]


def response_verdict(event: dict) -> tuple[str, str | None]:
    """What a PostToolUse event says of the status run it follows: ("seen", token) when the output carries
    the context line; ("refused", why) when the call was interrupted or failed, or its output has no context
    line; ("unknown", None) when the event has none of the fields this reads (tool_response, and in it
    stdout, stderr, output or content; interrupted, is_error; an exit code)."""
    if "tool_response" not in event:
        return "unknown", None
    resp = event["tool_response"]
    code = None
    if isinstance(resp, str):
        texts = [resp]
    elif isinstance(resp, dict):
        if resp.get("interrupted") is True or resp.get("is_error") is True or resp.get("isError") is True:
            return "refused", "the call was interrupted or failed"
        texts = [resp[k] for k in ("stdout", "stderr", "output", "content") if isinstance(resp.get(k), str)]
        code = next((resp[k] for k in ("exit_code", "exitCode", "returnCode", "return_code")
                     if isinstance(resp.get(k), int) and not isinstance(resp.get(k), bool)), None)
    else:
        return "unknown", None
    m = _CONTEXT_LINE.search("\n".join(texts))
    if m:
        return "seen", m.group(1)
    if texts:
        return "refused", "its output has no context line"
    if code is not None and code != 0:
        return "refused", f"it exited {code}"
    return "unknown", None


# ---- what a call touches ----

_RECURSIVE_ALWAYS = {"rg", "ag", "ack", "ack-grep", "fd", "fdfind"}
_GREPS = {"grep", "egrep", "fgrep", "ggrep"}
_GREP_VALUE_SHORT = set("ABCDdefm")            # short options of grep that take a value
_RG_VALUE_SHORT = set("ABCEefgjMmrTt")         # of rg (and, near enough, ag, ack and fd)
_VALUE_LONG = {"--regexp", "--file", "--glob", "--iglob", "--type", "--type-not", "--type-add", "--max-count",
               "--context", "--after-context", "--before-context", "--replace", "--include", "--exclude",
               "--exclude-dir", "--max-depth", "--encoding", "--max-filesize", "--threads", "--sort", "--sortr",
               "--color", "--colors", "--pre", "--pre-glob", "--engine", "--ignore-file", "--label", "--devices",
               "--directories", "--binary-files", "--max-columns", "--context-separator", "--path-separator"}


def _is_recursive_grep(args: list[str]) -> bool:
    for k, a in enumerate(args):
        if a == "--":
            break
        if a in ("--recursive", "--dereference-recursive", "--directories=recurse") or a.startswith("--directories=r"):
            return True
        if a == "-d" and k + 1 < len(args) and args[k + 1] == "recurse":
            return True
        if re.match(r"^-[A-Za-z0-9]*[rR]", a) and not a.startswith("--"):
            return True
    return False


def _search_paths(name: str, args: list[str]) -> list[str] | None:
    """The folders a recursive search reads (an empty list: the working directory), or None when the
    command is not a recursive search."""
    if name == "find":
        paths = []
        for a in args:
            if a.startswith("-") or a in ("(", "!", ")"):
                break
            paths.append(a)
        return paths
    if name in _GREPS and not _is_recursive_grep(args):
        return None
    if name not in _GREPS and name not in _RECURSIVE_ALWAYS:
        return None
    short_val = _GREP_VALUE_SHORT if name in _GREPS else _RG_VALUE_SHORT
    words, given, after_dd, k = [], False, False, 0
    while k < len(args):
        a = args[k]
        k += 1
        if after_dd or a == "-" or not a.startswith("-"):
            words.append(a)
        elif a == "--":
            after_dd = True
        elif a.startswith("--"):
            opt = a.split("=", 1)[0]
            if opt in ("--regexp", "--file", "--files", "--type-list"):
                given = True                    # the pattern comes with an option (or there is none)
            if "=" not in a and opt in _VALUE_LONG:
                k += 1                          # its value is the next word
        else:
            for j, ch in enumerate(a[1:], 1):
                if ch in short_val:
                    given = given or ch in "ef"
                    if j == len(a) - 1:
                        k += 1                  # -A 3, -e PATTERN, -g GLOB: the next word is the value
                    break
    return words if given else words[1:]


_READERS = {"cat", "less", "more", "head", "tail", "grep", "egrep", "fgrep", "ggrep", "rg", "ag", "ack", "sed", "awk",
            "gawk", "jq", "ls", "find", "fd", "fdfind", "wc", "sort", "uniq", "diff", "cut", "tr", "xxd", "od", "strings",
            "bat", "view", "vi", "vim", "nano", "emacs", "cp", "rsync", "tar", "zip", "source", ".", "xargs", "column"}
_MAYBE_INDEX = re.compile(r"(?:^|/)ind|[*?\[]", re.I)   # the cheap test for a word past the word budget


def _chain(pre: str, idx: str) -> list[tuple[str, str]] | None:
    """The folders from below `pre` down to `idx`, as (name, real path), when idx is under pre; else None."""
    pid = _ident(pre)
    if pid is None:
        return None
    out, c = [], idx
    while True:
        if _ident(c) == pid:
            return out[::-1]
        up = os.path.dirname(c)
        if up == c:
            return None
        out.append((os.path.basename(c), c))
        c = up


def _glob_reaches(pattern: str, base, idx: str, inside: bool, globstar: bool) -> bool:
    """Whether a glob pattern (relative to `base`) can match a path inside idx (inside=True), or also a
    folder that holds idx (inside=False: the folder a recursive search reads). Matched component by component
    against idx's own path, never by listing a folder: a folder of 300 run folders costs nothing. A pattern
    whose glob-free part is already inside idx counts; a pattern that matches nothing in idx yet (ind*/gams/
    absent.md) counts too, as the shell passes it on as written. globstar: ** matches any number of folders
    (the Glob tool, zsh, bash with globstar; taken for the shell too, as the safe reading), else one."""
    pat = os.path.expanduser(pattern)
    if not os.path.isabs(pat):
        if not isinstance(base, str) or base == _SET:
            return False
        pat = os.path.join(base, pat)
    parts = [p for p in pat.split(os.sep) if p not in ("", ".")]
    g = next((k for k, p in enumerate(parts) if any(c in p for c in _GLOB_CHARS)), len(parts))
    pre = os.path.realpath(os.sep + os.sep.join(parts[:g]))
    if _inside(pre, idx):
        return True
    rest, chain = parts[g:], _chain(pre, idx)
    if chain is None or not rest:
        return False

    def match(i: int, j: int) -> bool:
        if j == len(chain):
            return True                         # idx reached: the pattern names it or a path inside it
        if i == len(rest):
            return not inside                   # the pattern stops at a folder that holds idx
        r, (name, full) = rest[i], chain[j]
        if globstar and r == "**":
            return match(i + 1, j) or match(i, j + 1)
        if any(c in r for c in _GLOB_CHARS):
            ok = fnmatch.fnmatchcase(name, r) and not (name.startswith(".") and not r.startswith("."))
        else:
            ok = r == name or _ident(os.path.join(os.path.dirname(full), r)) == _ident(full)
        return ok and match(i + 1, j + 1)
    return match(0, 0)


def _reaches(w: str, here, glob: bool, idx: str, inside: bool) -> bool:
    if not os.path.isabs(os.path.expanduser(w)) and (not isinstance(here, str) or here == _SET):
        return False
    if glob:
        return _glob_reaches(w, here, idx, inside, globstar=True)
    r = _real(w, here)
    return _inside(r, idx) or (not inside and _inside(idx, r))


def _bash_touches(cmd: str, cwd: str | None, idx: str) -> bool:
    if NAMES_INDEX.search(cmd):
        return True
    tree = _parse(cmd)
    assigns = _assignments(tree)
    looked, found, in_idx = [0], [False], {}

    def visit(node: dict, here) -> None:
        if found[0]:
            return
        name, args = _command(_texts(node))
        if name in ("cd", "pushd"):
            return
        if name and isinstance(here, str) and here != _SET:
            if here not in in_idx:
                in_idx[here] = _inside(here, idx)
            if in_idx[here]:
                found[0] = True                 # a command run inside index/ (cd ind* && ls) reads it by its cwd
                return
        globs = {w for w, g in node["words"] if g}
        roots = _search_paths(name, args)
        cands = args + [t for _, _, t in node["redirs"] if t]
        cands += [a.split("=", 1)[1] for a in args if a.startswith("-") and "=" in a]
        for w in cands:
            if not w or "\n" in w or len(w) > 4096 or w.startswith("-"):
                continue
            v = _subst(w, assigns, here)
            if v == _SET or (v is not None and here == _SET and not os.path.isabs(os.path.expanduser(v))):
                if name in _READERS or _PY.match(name):
                    found[0] = True             # a path from a command's output, read by a reading tool: may be index/
                    return
                continue
            if v is None:
                continue                        # a variable set outside the command: not known here
            if looked[0] >= MAX_WORDS and not _MAYBE_INDEX.search(v):
                continue
            looked[0] += 1
            if _reaches(v, here, w in globs or (v != w and any(c in v for c in _GLOB_CHARS)), idx, inside=True):
                found[0] = True
                return
        for w in (roots if roots else ["."]) if roots is not None else []:
            v = _subst(w, assigns, here)
            if isinstance(v, str) and v != _SET and _reaches(v, here, w in globs, idx, inside=False):
                found[0] = True
                return
    _visit(tree, os.path.realpath(cwd or os.getcwd()), visit, assigns)
    return found[0]


def touches_index(event: dict, index_dir: Path = INDEX_DIR) -> bool:
    """True when the call reads under index/ (see the docstring)."""
    tool, inp, cwd = event.get("tool_name"), event.get("tool_input") or {}, event.get("cwd")
    if not isinstance(inp, dict):
        return False
    idx = os.path.realpath(index_dir)
    if tool == "Read":
        fp = inp.get("file_path")
        return isinstance(fp, str) and bool(fp) and _inside(_real(fp, cwd), idx)
    if tool in ("Grep", "Glob"):
        where = inp.get("path") if isinstance(inp.get("path"), str) and inp.get("path") else (cwd or os.getcwd())
        target = _real(where, cwd)
        if _inside(target, idx) or _inside(idx, target):
            return True
        pat = inp.get("pattern") if tool == "Glob" else inp.get("glob")
        if not isinstance(pat, str) or not pat:
            return False
        if NAMES_INDEX.search(pat):
            return True
        return tool == "Glob" and _glob_reaches(pat, target, idx, inside=True, globstar=True)
    if tool == "Bash":
        cmd = inp.get("command")
        return isinstance(cmd, str) and _bash_touches(cmd, cwd, idx)
    return False


# ---- per-session state ----

def session_key(event, raw: str = "") -> str:
    sid = event.get("session_id") if isinstance(event, dict) else None
    if not sid and raw:
        m = re.search(r'"session_id"\s*:\s*"([^"\\]{1,200})"', raw)
        sid = m.group(1) if m else None
    return str(sid) if sid else f"unknown-{os.getppid()}"


def state_file(session: str, root: Path, state_dir: Path | None = None) -> Path:
    key = hashlib.sha256(f"{session}\0{root}".encode()).hexdigest()[:24]
    for d in ([state_dir] if state_dir else [STATE_DIR, Path(tempfile.gettempdir()) / f"magpie-agent-context-hook-{os.getuid() if hasattr(os, 'getuid') else 'u'}"]):
        try:
            d.mkdir(parents=True, exist_ok=True)
            probe = d / f".probe-{os.getpid()}"
            probe.write_text("", encoding="utf-8")
            probe.unlink()
            return d / f"{key}.json"
        except OSError:
            continue
    raise OSError("no folder for the hook's session state can be written")


@contextlib.contextmanager
def locked(f: Path, wait: float = LOCK_WAIT):
    """An exclusive lock on f's lock file for a load-compare-save. When it cannot be had (no fcntl, a folder
    that refuses the file, another call holding it past `wait`), the caller goes on unlocked: at worst a
    change is told twice. Closing the descriptor releases the lock."""
    try:
        import fcntl
        fd = os.open(str(f.with_suffix(".lock")), os.O_CREAT | os.O_RDWR, 0o600)
    except (ImportError, OSError):
        yield
        return
    try:
        end = time.monotonic() + wait
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() >= end:
                    break
                time.sleep(0.005)
        yield
    finally:
        os.close(fd)


def load(f: Path) -> dict:
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def save(f: Path, d: dict) -> None:
    new = not f.exists()
    tmp = f.with_name(f".{f.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(d, sort_keys=True), encoding="utf-8")
    tmp.replace(f)
    if new:                                    # prune old sessions, only when a session starts
        now = time.time()
        for p in [*f.parent.glob("*.json"), *f.parent.glob("*.lock")]:
            try:
                if now - p.stat().st_mtime > STATE_MAX_AGE:
                    p.unlink()
            except OSError:
                pass


# ---- the messages ----

def change_words(old: str, new: str) -> str:
    return (f"magpie-agent context check: the model tree changed since this session last saw it (context token "
            f"{old} -> {new}). Everything read under {old}, index text and file contents alike, is void, and so is "
            f"the result of this call if it came from index/: the index has not been rebuilt. Run the status "
            f"command ({STATUS_CMD}, from the model root, as the hub says) before you use index/ or cite the "
            "code, relay its lines, and read again what your answer rests on.")


def baseline_words(token: str) -> str:
    return (f"magpie-agent context check: no run of the status command was seen in this session before this read "
            f"of index/ (context token now {token}). Run it ({STATUS_CMD}, from the model root, as the hub "
            "says) and relay its lines before you rely on index/.")


def error_words(err: str) -> str:
    return (f"magpie-agent context check: the check could not run ({err}); this call went through unchecked. Later "
            "calls are still checked, but if the check fails again in this session it says nothing more. Run the "
            f"status command ({STATUS_CMD}) yourself once per reply, and again after an edit, a pull or a branch "
            "switch, as the hub says.")


def fallback_words() -> str:
    return ("magpie-agent context check: the PostToolUse event of this status run carried none of the fields the "
            "check reads (tool_response with its output), so the run was counted as seen without checking that it "
            "ran and printed its lines; a refused or failed run counts too, for the rest of this session. Tell the "
            "user: this Claude Code may send another event format than the hook knows.")


def no_model_words(root) -> str:
    return (f"magpie-agent context check: no model tree was found for this folder ({root} has no main.gms and "
            "modules/), so the context check is not running in this session. /bootstrap installs it with the model "
            f"root; until then run the status command ({STATUS_CMD} --magpie-root DIR) yourself once per reply, and "
            "again after an edit, a pull or a branch switch, as the hub says.")


def stale_words(local: Path, why: list[str], root: str | None = None) -> str:
    fix = f"{HOOK_CMD} --install --settings {shlex.quote(str(local))}"
    fix += f" --magpie-root {shlex.quote(root)}" if root else ""
    return (f"magpie-agent context check: the hook entry installed in {local} would not run ({'; '.join(why)}), so "
            "this repository's own copy of the hook checks this session instead. Tell the user that, run from the "
            f"model root, `{fix}` repairs the entry (with --magpie-root DIR when the model is not the folder "
            f"above the agent folder, whose path then takes the place of magpie-agent), and `{HOOK_CMD} --uninstall --settings {shlex.quote(str(local))}` removes it; "
            "either takes effect in the next session.")


def emit(text: str, mode: str = "context", event: str = "PreToolUse") -> str:
    out = {"hookEventName": event}
    if mode == "deny" and event == "PreToolUse":
        out.update(permissionDecision="deny", permissionDecisionReason=text)
    else:
        out["additionalContext"] = text
    return json.dumps({"hookSpecificOutput": out, "systemMessage": text.split(". ", 1)[0] + "."})


# ---- the hook ----

def is_model(root: Path | str | None) -> bool:
    return root is not None and (Path(root) / "main.gms").is_file() and (Path(root) / "modules").is_dir()


def _would_run(p: dict, matcher, event: str = "PreToolUse") -> str | None:
    """Why an installed entry would not run (or would run another copy of this hook), or None when it would."""
    post = event == "PostToolUse"
    if p["post"] != post:
        return f"its {'--post ' if p['post'] else ''}command is listed under {event}"
    if not os.path.isfile(p["hook"]):
        return f"its hook file {p['hook']} does not exist"
    if Path(p["hook"]).resolve() != HERE:
        return f"its hook file {p['hook']} is another copy of this hook, not {HERE}"
    if p["root"] is not None and not is_model(p["root"]):
        return f"its model root {p['root']} is not a model tree"
    tools = ("Bash",) if post else TOOLS
    if not covers(matcher, tools):
        return f"its {event} matcher {matcher!r} does not cover {', '.join(tools)}"
    return None


def covers(matcher, tools: tuple[str, ...] = TOOLS) -> bool:
    """Whether a Claude Code matcher (a regular expression; "*" or empty for every tool) matches all the tools."""
    if matcher in (None, "", "*"):
        return True
    try:
        return isinstance(matcher, str) and all(re.fullmatch(matcher, t) for t in tools)
    except re.error:
        return False


def shipped_check(event: dict, post: bool = False) -> tuple[bool, str | None, str | None]:
    """(step aside, note, root). A shipped run (.claude/settings.json of this repository) leaves its event to
    an installed entry of the same event in the launch folder's local settings that would run, which carries
    the root the user gave. When only the entry of the other event would run, the shipped run does this
    event's work on that entry's root (root), so that both write one session state. An installed entry that
    would not run, or a missing one beside one that would, is reported once (note)."""
    proj = os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd")
    if not proj:
        return False, None, None
    local = Path(proj) / ".claude" / "settings.local.json"
    if not local.is_file():
        return False, None, None
    mine, other = ("PostToolUse", "PreToolUse") if post else ("PreToolUse", "PostToolUse")
    why, runs, roots = [], {}, []
    for e in our_entries(read_settings(local)[0] or {}):
        p = parse_command(e.get("command"))
        if not p or p["shipped"]:
            continue
        roots.append(p["root"])
        reason = _would_run(p, e.get("matcher"), e["event"])
        if reason is None:
            runs.setdefault(e["event"], p)
        else:
            why.append(reason)
    if mine in runs:
        return True, None, None
    if other in runs and not why:
        why.append(f"it has no {mine} entry")
    root = runs[other]["root"] if other in runs else None
    fix_root = next((r for r in roots if r and is_model(r)), None)
    return False, (stale_words(local, why, fix_root) if why else None), root


def _status_module():
    sys.path.insert(0, str(REPO / "gen"))
    import status  # noqa: E402 - imported only when needed: a call outside index/ costs no hashing
    return status


def decide(event: dict, root: Path | None, state_dir: Path | None = None, index_dir: Path = INDEX_DIR,
           mode: str = "context", token_fn=None, note: str | None = None, post: bool = False,
           shipped: bool = False) -> tuple[str, str]:
    """(text, mode) of the hook's message for one event ('' for nothing). Raises on internal errors; run()
    catches them. PreToolUse: a read of index/ compares the token; a status run is left to its PostToolUse.
    PostToolUse (post): a status run whose output shows the context line records that token."""
    inp = event.get("tool_input") if isinstance(event.get("tool_input"), dict) else {}
    cmd = inp.get("command") if event.get("tool_name") == "Bash" else None
    maybe_status = isinstance(cmd, str) and "status.py" in cmd
    reads = False if post else touches_index(event, index_dir)
    if not (maybe_status or reads or note):
        return "", "context"
    if token_fn is None:
        status = _status_module()
        root = Path(root) if root else model_root.default_root(REPO, cwd=event.get("cwd"))
        if not is_model(root):
            if not shipped:
                return "", "context"           # no model tree: the status command says so and the hub says what to do
            f = state_file(session_key(event), Path(root), state_dir)
            with locked(f):
                st = load(f)
                if st.get("nomodel_said"):
                    return "", "context"
                save(f, {**st, "nomodel_said": True})
            return no_model_words(root), "context"
        token_fn = lambda: status.current_token(root)  # noqa: E731
    root = Path(root or ".")
    status_run = maybe_status and runs_status(event, root, strict=not post)
    verdict = response_verdict(event) if (post and status_run) else ("", None)
    if not post and status_run:
        reads = False                           # its own PostToolUse records the token the run printed
    if not (reads or note or verdict[0] in ("seen", "unknown")):
        return "", "context"
    token = token_fn() if (reads or verdict[0] == "unknown") else verdict[1]
    f = state_file(session_key(event), root, state_dir)
    said, said_mode, upd = [], "context", {}
    with locked(f):
        st = load(f)
        seen = st.get("token")
        if verdict[0] in ("seen", "unknown"):
            if seen != token:
                upd["token"] = token
            if verdict[0] == "unknown" and not st.get("fallback_said"):
                upd["fallback_said"] = True
                said.append(fallback_words())
        elif reads and seen != token:
            upd["token"] = token
            said.append(baseline_words(token) if seen is None else change_words(seen, token))
            said_mode = mode
        if note and not st.get("stale_said"):
            upd["stale_said"] = True
            said.append(note)
        if upd:
            save(f, {**st, **upd})
    return "\n\n".join(said), said_mode


def run(stdin: str, root: Path | None, state_dir: Path | None = None, index_dir: Path = INDEX_DIR,
        mode: str = "context", shipped: bool = False, token_fn=None, post: bool = False,
        bad_input: str | None = None) -> str:
    """Never raises. An internal error becomes one message per session, then silence."""
    event: dict = {}
    hook_event = "PostToolUse" if post else "PreToolUse"
    try:
        if bad_input:
            raise ValueError(bad_input)
        event = json.loads(stdin) if stdin.strip() else {}
        if not isinstance(event, dict):
            raise ValueError("the event on standard input is not a JSON object")
        if event.get("tool_name") not in (("Bash",) if post else TOOLS):
            return ""
        note = None
        if shipped:
            aside, note, other_root = shipped_check(event, post)
            if aside:
                return ""
            root = root or (Path(other_root) if other_root else None)
        text, how = decide(event, root, state_dir, index_dir, mode, token_fn, note, post, shipped)
        return emit(text, how, hook_event) if text else ""
    except BaseException as err:  # noqa: BLE001 - the hook must never take a tool call down
        if isinstance(err, KeyboardInterrupt):
            return ""
        try:
            f = state_file(session_key(event, stdin if isinstance(stdin, str) else ""), Path(root or "."), state_dir)
            with locked(f):
                st = load(f)
                if st.get("error_said"):
                    return ""
                save(f, {**st, "error_said": True})
        except BaseException:  # noqa: BLE001 - no state: say it this time
            pass
        return emit(error_words(f"{type(err).__name__}: {err}"[:300]), "context", hook_event)


# ---- installing the entries in a settings file ----

def read_settings(f: Path) -> tuple[dict | None, str | None]:
    """(settings, problem). A missing or empty file is {}; a file that is not a JSON object is a problem."""
    if not f.exists():
        return {}, None
    try:
        text = f.read_text(encoding="utf-8")
        d = json.loads(text) if text.strip() else {}
    except (OSError, ValueError) as err:
        return None, f"{f} cannot be read as JSON ({err}); it was not changed"
    if not isinstance(d, dict):
        return None, f"{f} is not a JSON object; it was not changed"
    return d, None


def shape_problem(f: Path, d: dict) -> str | None:
    """A settings file whose hooks, hooks.PreToolUse or hooks.PostToolUse is of another type than Claude Code reads."""
    hooks = d.get("hooks")
    if hooks is not None and not isinstance(hooks, dict):
        return f"{f} has a 'hooks' key that is not an object; it was not changed"
    for ev in EVENTS:
        if isinstance(hooks, dict) and hooks.get(ev) is not None and not isinstance(hooks[ev], list):
            return f"{f} has a 'hooks.{ev}' key that is not a list; it was not changed"
    return None


def command_for(hook: str, root: str | None, mode: str = "context", post: bool = False) -> str:
    q = shlex.quote(hook)
    args = ((" --post" if post else "") + (f" --magpie-root {shlex.quote(root)}" if root else "")
            + (" --on-change deny" if mode == "deny" and not post else ""))
    return f"test -f {q} && python3 {q}{args} || true"


def hook_command(root: Path | None, mode: str = "context", post: bool = False) -> str:
    return command_for(str(HERE), str(root) if root else None, mode, post)


def parse_command(cmd) -> dict | None:
    """{"hook", "root", "mode", "shipped", "post"} when cmd has exactly the form this tool writes (or is one
    of the shipped commands), else None."""
    if not isinstance(cmd, str):
        return None
    if cmd in (SHIPPED_COMMAND, SHIPPED_POST_COMMAND):
        return {"hook": None, "root": None, "mode": "context", "shipped": True, "post": cmd == SHIPPED_POST_COMMAND}
    try:
        w = shlex.split(cmd)
    except ValueError:
        return None
    if len(w) < 8 or w[:2] != ["test", "-f"] or w[3:5] != ["&&", "python3"] or w[5] != w[2] or w[-2:] != ["||", "true"]:
        return None
    hook, rest, root, mode, post = w[2], w[6:-2], None, "context", False
    if rest[:1] == ["--post"]:
        post, rest = True, rest[1:]
    if rest[:1] == ["--magpie-root"] and len(rest) >= 2:
        root, rest = rest[1], rest[2:]
    if not post and rest == ["--on-change", "deny"]:
        mode, rest = "deny", []
    p = Path(hook)
    if rest or p.name != "context_hook.py" or p.parent.name != "tools" or not p.is_absolute():
        return None
    if command_for(hook, root, mode, post) != cmd:
        return None                             # the same words in another quoting: not a form this tool writes
    return {"hook": hook, "root": root, "mode": mode, "shipped": False, "post": post}


def entry(root: Path | None, mode: str = "context", post: bool = False) -> dict:
    return {"matcher": POST_MATCHER if post else MATCHER,
            "hooks": [{"type": "command", "command": hook_command(root, mode, post), "timeout": HOOK_TIMEOUT}]}


def wanted(root: Path | None, mode: str = "context") -> dict[str, dict]:
    """The entry of each event, as --install writes it."""
    return {"PreToolUse": entry(root, mode), "PostToolUse": entry(root, mode, post=True)}


def _ours(h) -> bool:
    return isinstance(h, dict) and parse_command(h.get("command")) is not None


def _groups(d: dict, ev: str) -> list:
    hooks = d.get("hooks")
    groups = hooks.get(ev) if isinstance(hooks, dict) else None
    return groups if isinstance(groups, list) else []


def our_entries(d: dict) -> list[dict]:
    """This hook's entries in a settings file, each with its event and its group's matcher."""
    out = []
    for ev in EVENTS:
        for g in _groups(d, ev):
            for h in (g.get("hooks") if isinstance(g, dict) and isinstance(g.get("hooks"), list) else []):
                if _ours(h):
                    out.append({"event": ev, "matcher": g.get("matcher"), **h})
    return out


def _timeout_ok(t) -> bool:
    return t is None or (isinstance(t, (int, float)) and not isinstance(t, bool) and t > 0)


def _exact(e: dict, want: dict) -> bool:
    """An installed entry as --install writes it: its matcher and command; a timeout of the user's own (any
    positive number) is kept, so it does not make the entry stale."""
    h = want["hooks"][0]
    return (e.get("matcher") == want["matcher"] and e.get("type") == h["type"] and e.get("command") == h["command"]
            and _timeout_ok(e.get("timeout")))


def without_ours(d: dict, keep=None) -> tuple[dict, int, set]:
    """(the settings with this hook's entries removed, how many were removed, the events of the entries kept).
    keep(event, entry) names one entry per event to leave in place; a group left empty by the removal goes."""
    d = json.loads(json.dumps(d))
    hooks, removed, kept = d.get("hooks"), 0, set()
    if not isinstance(hooks, dict):
        return d, 0, kept
    for ev in EVENTS:
        if not isinstance(hooks.get(ev), list):
            continue
        out = []
        for g in hooks[ev]:
            if isinstance(g, dict) and isinstance(g.get("hooks"), list):
                rest = []
                for h in g["hooks"]:
                    if not _ours(h):
                        rest.append(h)
                    elif keep and ev not in kept and keep(ev, {"matcher": g.get("matcher"), **h}):
                        kept.add(ev)
                        rest.append(h)
                    else:
                        removed += 1
                if not rest and g["hooks"]:
                    continue
                g = {**g, "hooks": rest}
            out.append(g)
        if out:
            hooks[ev] = out
        else:
            del hooks[ev]
    if not hooks:
        del d["hooks"]
    return d, removed, kept


def _indent_of(text: str):
    """The indent of a settings file's text, so that a rewrite keeps it: a number of spaces, a tab, or None
    for a file on one line; 2 for an empty file."""
    if not text.strip():
        return 2
    m = re.search(r"\n([ \t]+)\S", text)
    if not m:
        return None if "\n" not in text.strip() else 2
    return "\t" if m.group(1).startswith("\t") else len(m.group(1))


def write_settings(f: Path, d: dict, like: str | None = None) -> None:
    """Atomically, through a symlink (the link stays a link), keeping non-ASCII text as it is and the indent
    and final newline of `like` (the file's text before)."""
    real = Path(os.path.realpath(f))
    real.parent.mkdir(parents=True, exist_ok=True)
    tmp = real.with_name(f".{real.name}.{os.getpid()}.tmp")
    like = like or ""
    end = "\n" if (not like.strip() or like.endswith("\n")) else ""
    tmp.write_text(json.dumps(d, indent=_indent_of(like), ensure_ascii=False) + end, encoding="utf-8")
    if real.exists():
        os.chmod(tmp, real.stat().st_mode & 0o7777)
    tmp.replace(real)


def _text(f: Path) -> str:
    try:
        return f.read_text(encoding="utf-8")
    except OSError:
        return ""


def _hook_state(d: dict, root: Path | None, mode: str) -> str:
    """current: one entry per event, each as --install writes it (matcher, command; a timeout of the user's
    own kept); stale: other entries of this hook; absent: none (a shipped-form entry is not an install)."""
    ours = [e for e in our_entries(d) if not parse_command(e.get("command"))["shipped"]]
    if not ours:
        return "absent"
    want = wanted(root, mode)
    for ev, w in want.items():
        mine = [e for e in ours if e["event"] == ev]
        if len(mine) != 1 or not _exact(mine[0], w):
            return "stale"
    return "current" if len(ours) == len(want) else "stale"


# The command shims: Claude Code answers an unknown typed /name with "Unknown command", so each command of
# commands/ has a file in .claude/commands/ that points to it. They are deployed beside the settings file.
# A file there is this tool's only when its content is one this tool has written: the SHA-256 of every
# version of every shim ever shipped is listed here (the self-test fails when a shipped shim is missing).
SHIMS = REPO / ".claude" / "commands"


def shims_missing(shims: Path) -> str | None:
    """Why the self-test cannot check the shipped shims (a copy of this repository without .claude/), or None."""
    if shims.is_dir() and any(shims.glob("*.md")):
        return None
    return (f"the shipped command shims are missing ({shims} holds none): this copy has no .claude/commands/, so the"
            " shim and install checks cannot run; take the self-test from a checkout that has them")
SHIM_MARK = "magpie-agent command shim"
SHIM_VERSIONS = frozenset({
    "f9110a53e3a5df3acd860b482c8af41c34a2962a1a2f901883e7c16a250234f5",   # bootstrap.md
    "a2ce00af8f9e38250f608e290d42e96e823e3a1e78f96ea0b2bd9322e5aa3561",   # explain.md
    "a999d29a90a9d6bd6af76b772545bd4c99968f4ed09c8132b29c22b08537625d",   # guide.md
    "71121baebfb10e57a4756820f511530640503c42edfe9a0157995acac623c755",   # sync.md
    "d6f17a2555a489d34d764678e4bec36a570254f3395aeae054d36727dd0be8a5",   # trace.md
    "657720f825b03868dd9d6d95fe403adc251de446a55833bed66e492dcfb533f3",   # update.md (retired: renamed magpie-update.md)
    "56cc9407e65b91f29738de87cf7aed1602eb8e337cabd07585cd210f5ee36287",   # magpie-update.md
})
# Shims of commands that were renamed: old file name -> new file name. A file of an old name is removed by --install
# and --uninstall, and named by --installed, only when it is one this tool wrote (its SHA-256 in SHIM_VERSIONS).
RETIRED_SHIMS = {"update.md": "magpie-update.md"}   # update.md was renamed magpie-update.md (4 Nov 2026)


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def shim_plan(f: Path) -> list[tuple[Path, Path, str]]:
    """(source, target, state) for each shim, the target in the commands/ folder beside the settings file:
    same (the source itself, or a copy of it), ours (an older version this tool wrote), absent, or foreign
    (any other file: the user's own, or an edited copy; never replaced or removed)."""
    out = []
    dst = f.parent / "commands"
    for src in sorted(SHIMS.glob("*.md")):
        t = dst / src.name
        if not t.exists():
            state = "absent"
        elif os.path.realpath(t) == os.path.realpath(src) or t.read_bytes() == src.read_bytes():
            state = "same"
        else:
            try:
                state = "ours" if _sha(t.read_bytes()) in SHIM_VERSIONS else "foreign"
            except OSError:
                state = "foreign"
        out.append((src, t, state))
    return out


def retired_plan(f: Path, ours: bool = True) -> list[tuple[Path, str]]:
    """(target, new command) for each file of a renamed command's old name beside the settings file: with ours=True
    the shims this tool wrote (removed by --install and --uninstall), with ours=False every other file of that name
    (an edited shim, or a file of the user's own: never removed, but named, since its name is the old command's)."""
    out = []
    for old, new in sorted(RETIRED_SHIMS.items()):
        t = f.parent / "commands" / old
        try:
            if not (t.exists() or t.is_symlink()):
                continue
            mine = t.is_file() and not t.is_symlink() and _sha(t.read_bytes()) in SHIM_VERSIONS
        except OSError:
            mine = False
        if mine == ours:
            out.append((t, Path(new).stem))
    return out


# What a file of a retired name that this tool did not write clashes with: Claude Code's own command of that name.
# Keyed as RETIRED_SHIMS is.
RETIRED_CLASH = {old: "the alias update of Claude Code's built-in /restart"
                 for old, new in RETIRED_SHIMS.items() if new == "magpie-update.md"}


def leftover_words(t: Path, new: str) -> str:
    clash = RETIRED_CLASH.get(t.name)
    return (f"/{t.stem} ({t}): not written by this tool, left as it is; the command was renamed /{new}"
            + (f", and this file clashes with {clash}" if clash else ""))


def install(f: Path, root: Path | None, mode: str = "context") -> tuple[int, str]:
    eff = root
    if eff is None:
        eff = model_root.default_root(REPO)
    if not is_model(eff):
        return 2, (f"{eff} is not a MAgPIE model tree (no main.gms and modules/ there); nothing was installed. "
                   "Pass the model root with --magpie-root DIR.")
    d, problem = read_settings(f)
    if problem:
        return 2, problem
    problem = shape_problem(f, d)
    if problem:
        return 2, problem
    said = []
    state = _hook_state(d, root, mode)
    if state == "current":
        said.append(f"hook: already installed in {f}")
    else:
        want = wanted(root, mode)
        new, n, kept = without_ours(d, keep=lambda ev, e: _exact(e, want[ev]))
        added = [ev for ev in EVENTS if ev not in kept]
        for ev in added:
            new.setdefault("hooks", {}).setdefault(ev, []).append(want[ev])
        if new != d:
            write_settings(f, new, _text(f))
        if n:
            said.append(f"hook: repaired in {f} (replaced {n} stale entr{'y' if n == 1 else 'ies'})")
        elif kept:
            said.append(f"hook: repaired in {f} (added the {' and '.join(added)} entr{'y' if len(added) == 1 else 'ies'})")
        else:
            said.append(f"hook: installed in {f}")
    plan = shim_plan(f)
    for src, t, st in plan:
        if st in ("absent", "ours"):
            t.parent.mkdir(parents=True, exist_ok=True)
            t.write_bytes(src.read_bytes())
            said.append(f"command /{src.stem}: {'repaired' if st == 'ours' else 'installed'} in {t}")
        elif st == "foreign":
            said.append(f"command /{src.stem}: {t} is not a file this tool wrote (a file of your own, or an edited "
                        f"copy); it was left as it is, so /{src.stem} runs that file, not this agent's command")
    for t, new in retired_plan(f):
        t.unlink()
        said.append(f"command /{t.stem}: renamed /{new}; removed the old shim {t}")
    for t, new in retired_plan(f, ours=False):
        said.append("command " + leftover_words(t, new))
    if all(st == "same" for _, _, st in plan):
        said.append(f"commands: all {len(plan)} already in place")
    return 0, "\n".join(said)


def installed(f: Path, root: Path | None, mode: str = "context") -> tuple[int, str]:
    d, problem = read_settings(f)
    if problem:
        return 2, problem
    state = _hook_state(d, root, mode)
    said = [{"current": f"hook: installed in {f}",
             "stale": f"hook: STALE in {f}: an entry of this hook differs from the current one (--install repairs it)",
             "absent": f"hook: not installed in {f}"}[state]]
    plan = shim_plan(f)
    missing = [f"/{s.stem}" for s, _, st in plan if st in ("absent", "ours")]
    foreign = [f"/{s.stem}" for s, _, st in plan if st == "foreign"]
    retired = [f"/{t.stem} (now /{new})" for t, new in retired_plan(f)]
    leftover = [leftover_words(t, new) for t, new in retired_plan(f, ours=False)]
    said.append("commands: " + ("all in place" if not missing and not foreign and not retired and not leftover else
                                "; ".join(([f"missing or stale: {', '.join(missing)} (--install puts them in place)"] if missing else [])
                                          + ([f"not written by this tool (left as they are): {', '.join(foreign)}"] if foreign else [])
                                          + ([f"stale, of a renamed command: {', '.join(retired)} (--install removes it)"] if retired else [])
                                          + ([f"old name of a renamed command: {'; '.join(leftover)}"] if leftover else []))))
    return (0 if state == "current" and not missing and not retired else 1), "\n".join(said)


def uninstall(f: Path) -> tuple[int, str]:
    d, problem = read_settings(f)
    if problem:
        return 2, problem
    said = []
    n = len(our_entries(d))
    if n:
        rest = without_ours(d)[0]
        if rest == {} and not f.is_symlink():
            f.unlink()
            said.append(f"hook: removed {n} entr{'y' if n == 1 else 'ies'} and {f}, which held nothing else")
        else:
            write_settings(f, rest, _text(f))
            said.append(f"hook: removed {n} entr{'y' if n == 1 else 'ies'} from {f}; every other setting is as it was")
    else:
        said.append(f"hook: not installed in {f}; nothing to remove")
    for src, t, st in shim_plan(f):
        if st in ("same", "ours") and os.path.realpath(t) != os.path.realpath(src):
            t.unlink()
            said.append(f"command /{src.stem}: removed {t}")
    for t, new in retired_plan(f):
        t.unlink()
        said.append(f"command /{t.stem}: removed the old shim {t} (renamed /{new})")
    for folder in (f.parent / "commands", *([f.parent] if f.parent.name == ".claude" else [])):
        try:
            if folder.is_dir() and not folder.is_symlink() and not any(folder.iterdir()):
                folder.rmdir()
                said.append(f"removed the empty folder {folder}")
        except OSError:
            pass
    return 0, "\n".join(said)


# ---- self-test ----
#
# tools/mutate_checkers.py --target tools/context_hook.py leaves 24 mutants alive (of 670); each was read and
# judged equivalent or out of reach of a functional test:
#   defaults        shipped_check(post=), decide(post=, shipped=), _visit(track_cd=) in _assignments: every caller
#                   passes the value, or the directory is not used.
#   _status_list    the first values of prev_certain and prev_ok (read only from the second item on, after they are set).
#   _status_pipe    the cd branch's guard: a pipe stage's directory is not used by the caller.
#   _is_status      the guard of a --magpie-root value: a value it lets through resolves to no root that matches.
#   _assignments    `for` with no variable (a bare `for`): a syntax error the shell refuses.
#   _cd, match()    `not in` for `in` in "has a glob character": a literal path globbed, or a glob compared by name,
#                   resolves the same way.
#   _same           `or` for `and`: a path that exists and one that does not differ either way.
#   _glob_reaches   the guard of an unknown base: _reaches returns first for it, and the Glob tool's base is a path.
#   _reaches        `and` for `or` inside the unknown-directory test: the relative path resolves against the process's
#                   folder instead, which holds no index/ in a call that reaches this.
#   visit           the skip test of a word ("\n", length, leading "-"): the words it would skip resolve to no path
#                   inside index/; the glob test of a substituted word (a literal path matched as a glob is the same).
#   touches_index   `and` for `or` in the choice of a Grep or Glob path and of an empty pattern: an empty path resolves
#                   to the cwd, an empty pattern to the base.
#   session_key     `or` for `and`: the id found again in the raw text is the event's own.
#   save            sort_keys: the order of keys in the state file.
#   run             the error path's root (root or "."): another key, used consistently by that path.
#   install         mkdir(parents=False) for commands/: its parent holds the settings file just written.
#   uninstall       `or` for `and` in the removal of an empty folder: rmdir of a non-empty folder or a link
#                   fails and is ignored.
# A hand mutant also lives: `if new != d` before install's write is always true on the path that reaches it (a stale
# state always changes the file); a current one never writes, which the self-test checks by the file's mtime.

def _cli(*args: str, stdin: str = "", env: dict | None = None, script: Path | None = None) -> tuple[int, str]:
    """Run this file (or `script`) as a command; (exit code, stdout + stderr)."""
    r = subprocess.run([sys.executable, str(script or HERE), *args], input=stdin, capture_output=True, text=True,
                       env={**os.environ, **(env or {})}, timeout=120)
    return r.returncode, r.stdout + r.stderr


_RACE = r"""
import json, sys, time
sys.path.insert(0, sys.argv[1])
import context_hook as h
real_load = h.load
def slow_load(f):
    d = real_load(f)
    time.sleep(0.3)            # widen the window between load and save
    return d
h.load = slow_load
from pathlib import Path
ev = {"session_id": "race", "cwd": sys.argv[4], "tool_name": "Read", "tool_input": {"file_path": "index/gams/x.md"}}
print(h.run(json.dumps(ev), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[5]), token_fn=lambda: "zzzzzzzzzzzz"))
"""


def self_test() -> int:
    """The checks below, with the per-session state in a temporary folder (STATE_ENV), for this process and every hook
    process it starts, so that the checkout gains no .cache/context_hook/."""
    missing = shims_missing(SHIMS)
    if missing:
        print("FAIL " + missing)
        print("0/1 checks passed")
        return 1
    global STATE_DIR
    saved = (STATE_DIR, os.environ.get(STATE_ENV))
    in_repo = REPO / ".cache" / "context_hook"
    before = sorted(os.listdir(in_repo)) if in_repo.is_dir() else None
    with tempfile.TemporaryDirectory() as sd:
        STATE_DIR = Path(sd) / "context_hook"
        os.environ[STATE_ENV] = str(STATE_DIR)
        try:
            rc = _self_test()
        finally:
            STATE_DIR = saved[0]
            if saved[1] is None:
                os.environ.pop(STATE_ENV, None)
            else:
                os.environ[STATE_ENV] = saved[1]
    after = sorted(os.listdir(in_repo)) if in_repo.is_dir() else None
    clean = after == before
    print(("ok   " if clean else "FAIL ") + "the self-test left .cache/context_hook/ in the checkout as it found it "
          f"({'absent' if before is None else f'{len(before)} files'})")
    return rc if clean else 1


def _self_test() -> int:
    ok = total = 0

    def expect(name, cond):
        nonlocal ok, total
        total += 1
        ok += bool(cond)
        print(("ok   " if cond else "FAIL ") + name)

    sys.path.insert(0, str(REPO / "gen"))
    import status
    from gams_index import selftest as fixtures

    with tempfile.TemporaryDirectory() as tmp:
        td = Path(os.path.realpath(tmp))
        agent, idx, st = td / "model" / "magpie-agent", td / "model" / "magpie-agent" / "index", td / "state"
        (idx / "gams").mkdir(parents=True)
        (agent / "gen").mkdir()
        (agent / "gen" / "status.py").write_text("", encoding="utf-8")
        (agent / "tools").mkdir()
        (agent / "tools" / "other.py").write_text("", encoding="utf-8")
        cwd_model, cwd_agent = str(td / "model"), str(agent)
        model = td / "fixture"
        fixtures.write_fixture(model)
        case_blind = os.path.exists(str(idx).upper().replace(str(td).upper(), str(td)))

        def ev(tool, cwd=cwd_agent, session="s1", **inp):
            return {"session_id": session, "cwd": cwd, "hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": inp}

        def touches(tool, cwd=cwd_agent, **inp):
            return touches_index(ev(tool, cwd=cwd, **inp), idx)

        # what a call touches
        expect("Read inside index/, relative to the cwd, is a read of the index",
               touches("Read", file_path="index/gams/role_map.md"))
        expect("Read inside index/ from the model root, by an absolute path, too",
               touches("Read", cwd=cwd_model, file_path=str(idx / "gams" / "x.json")))
        expect("Read of model code is not", not touches("Read", cwd=cwd_model, file_path="modules/a.gms"))
        expect("Read of a sibling folder whose name starts with index is not",
               not touches("Read", file_path="index_old/x.md"))
        expect("on a case-insensitive file system a case variant of the path is the index (identity, not spelling)",
               not case_blind or (touches("Read", file_path="INDEX/gams/role_map.md")
                                  and touches("Read", cwd=cwd_model, file_path="Magpie-Agent/Index/gams/x.md")
                                  and touches("Grep", cwd=cwd_model, pattern="x", path="MAGPIE-AGENT/index")
                                  and touches("Bash", cwd=cwd_model, command="cat Magpie-Agent/Index/gams/x.md")))
        expect("Grep inside index/ is; Grep over the agent folder or the model root (which contain it) is too",
               touches("Grep", pattern="pm_x", path="index/gams") and touches("Grep", pattern="pm_x")
               and touches("Grep", cwd=cwd_model, pattern="pm_x", path="."))
        expect("Grep over ../modules is not", not touches("Grep", pattern="pm_x", path="../modules"))
        expect("Glob over index/ is; a Glob in modules/ is not",
               touches("Glob", pattern="*.md", path="index/gams")
               and not touches("Glob", cwd=cwd_model, pattern="*.gms", path="modules"))
        expect("Bash commands that name index/ are (cat, ls, a path through magpie-agent/)",
               all(touches("Bash", command=c) for c in
                   ("cat index/gams/role_map.md", "ls index", "python3 -c 'x' < magpie-agent/index/r/functions.json",
                    "grep -n pm_x \"index/gams/declarations_index.md\"")))
        expect("Bash commands that reach it without naming it are: a recursive grep, rg or find over a folder holding it, "
               "a glob that expands into it",
               all(touches("Bash", command=c) for c in
                   ("grep -rn pm_x .", "grep -R pm_x", "rg pm_x", "find . -name role_map.md", "cat ind*/gams/role_map.md",
                    "cd .. && grep -rn pm_x magpie-agent/", "grep -A 3 -rn pm_x .", "rg -e pm_x", "ls ./ind?x/gams"))
               and all(touches("Bash", cwd=cwd_model, command=c) for c in
                       ("grep -rn pm_x magpie-agent/", "grep -rn pm_x .", "rg -n pm_x", "find magpie-agent -name '*.md'",
                        "cat magpie-agent/ind*/gams/x.md", "grep --recursive pm_x magpie-*")))
        expect("Bash commands that do not are not (reindex, index.html, sed on model code, a recursive grep of modules/)",
               not any(touches("Bash", command=c) for c in
                       ("reindex/run", "cat index.html", "sed -n 1,5p ../modules/a.gms", "git status",
                        "grep -n pm_x .", "grep -rn pm_x ../modules", "rg pm_x ../modules", "find ../modules -name a.gms",
                        "cat ../mod*/a.gms"))
               and not any(touches("Bash", cwd=cwd_model, command=c) for c in
                           ("grep -rn pm_x modules core", "rg pm_x modules", "find modules -name '*.gms'")))
        expect("other tools and malformed inputs touch nothing",
               not touches("Edit", file_path="index/x")
               and not touches_index({"tool_name": "Read", "tool_input": "x"}, idx)
               and not touches_index({"tool_name": "Read", "tool_input": {"file_path": 3}}, idx))
        run_cmds = ("python3 gen/status.py", "python3 gen/status.py --personal", "python3 ./gen/status.py --no-build",
                    "MAGPIE_AGENT_NOTES=x python3 gen/status.py", "/usr/bin/python3 gen/status.py", "python3.11 -u gen/status.py 2>&1", "python3 gen/status.py 2>/dev/null",
                    "(python3 \"gen/status.py\")", "python3 gen/status.py | head -20",
                    "env X=1 python3 gen/status.py", "python gen/status.py >&2",
                    "echo start; python3 gen/status.py")
        expect("a status run is recognised: an interpreter at a command start, gen/status.py its script, output shown",
               all(runs_status(ev("Bash", command=c)) for c in run_cmds))
        not_runs = ("python3 gen/status.py --help", "python3 gen/status.py --self-test", "python3 gen/status.py -h",
                    "grep -n context_token gen/status.py", "sed -n 1,40p gen/status.py", "git diff gen/status.py",
                    "echo see gen/status.py", "cat gen/status.py", "python3 gen/status.py > /dev/null",
                    "python3 gen/status.py >/dev/null 2>&1", "python3 gen/status.py &> log.txt", "python3 gen/status.py >> log",
                    "python3 gen/status.py 1>out", "python3 gen/status.py | head -0", "python3 gen/status.py 2>&1 | head -n 0",
                    "python3 gen/status.py | true", "python3 gen/status.py | wc -l", "python3 gen/status.py | grep -q fresh",
                    "python3 gen/status.py | cat > out", "x=$(python3 gen/status.py)", "echo `python3 gen/status.py`",
                    "vi gen/status.py", "python3 tools/other.py gen/status.py", "echo 'python3 gen/status.py'",
                    "python3", "python3 -u", "python3 gen/status.py | grep --quiet fresh")
        expect("a status run is recognised from the model root too, through cd or the agent folder's path",
               all(runs_status(ev("Bash", cwd=cwd_model, command=c)) for c in
                   ("cd magpie-agent && python3 gen/status.py --personal", "python3 magpie-agent/gen/status.py --no-build",
                    f"python3 {agent}/gen/status.py", "cd magpie-agent; python3 gen/status.py | head -40",
                    "(cd magpie-agent; python3 \"gen/status.py\")")))
        expect("reading, naming or hiding it is not a status run (grep, sed, git diff, echo, > /dev/null, &>, | head -0, $(...)), "
               "nor is a run of a gen/status.py that is not there",
               not any(runs_status(ev("Bash", command=c)) for c in not_runs)
               and not runs_status(ev("Bash", cwd=cwd_model, command="python3 gen/status.py"))
               and not runs_status(ev("Read", file_path="gen/status.py")))

        # the shell reading, case by case (each line a construct the lexer or the option parser handles)
        lexed_runs = ("# a comment\npython3 gen/status.py", "python3 gen\\/status.py", "python3 gen/status.py 'unterminated",
                      'python3 "gen/status.py" "a\\"b"', "python3 gen/status.py --personal \\", "X=$PWD python3 gen/status.py",
                      "env -i PATH=/usr/bin python3 gen/status.py", "time python3 gen/status.py",
                      'python3 gen/status.py "x\\')
        lexed_not = ("echo hi # python3 gen/status.py", "python3 gen/status.py >", "python3 gen/status.py >& out.txt",
                     "echo a$(python3 gen/status.py)", "python3 gen/status.py | grep -c fresh")
        expect("the lexer: comments, escapes, quotes left open, $VAR and $( ), wrappers, redirections and pipes",
               all(runs_status(ev("Bash", command=c)) for c in lexed_runs)
               and not any(runs_status(ev("Bash", command=c)) for c in lexed_not))

        # a status run whose lines may not reach the agent is not one: each row a construct that hides them
        hidden = {
            "exec redirect before it": ("exec >/dev/null; python3 gen/status.py", "exec 1>log; python3 gen/status.py",
                                        "{ exec >/dev/null; }; python3 gen/status.py"),
            "redirect on a subshell or group": ("( python3 gen/status.py ) > /dev/null",
                                                "{ python3 gen/status.py; } >/dev/null", "(cd . && python3 gen/status.py) &>x",
                                                "{ cd .; python3 gen/status.py; } | head -0"),
            "a later stage that filters": ("python3 gen/status.py | sort | head -n 0", "python3 gen/status.py | head --lines 0",
                                           "python3 gen/status.py | xargs true", "python3 gen/status.py | tail -1",
                                           "python3 gen/status.py | grep -v context", "python3 gen/status.py | sort",
                                           "python3 gen/status.py 2>&1 | tail -n 40", "python3 gen/status.py | head -c 5",
                                           "python3 gen/status.py | cat notes.txt", "python3 gen/status.py | tee x > /dev/null",
                                           "python3 gen/status.py | head -n", "python3 gen/status.py |"),
            "a run that may not happen": ("false && python3 gen/status.py", "test -f x && python3 gen/status.py",
                                          "true || python3 gen/status.py", "set -e; false; python3 gen/status.py",
                                          "exit 0; python3 gen/status.py", "exec true; python3 gen/status.py",
                                          "ls && python3 gen/status.py", "python3 gen/status.py &"),
            "an abbreviated --help or --self-test": ("python3 gen/status.py --hel", "python3 gen/status.py --self",
                                                    "python3 gen/status.py --he", "python3 gen/status.py --s"),
            "a working directory not known": ('cd "$X" && python3 gen/status.py', "cd - && python3 gen/status.py",
                                              "cd $(pwd) && python3 gen/status.py", "python3 $D/gen/status.py"),
            "a capture around a list": ("x=$(cd . && python3 gen/status.py)", "echo `cd .; python3 gen/status.py`"),
        }
        for why, cmds in hidden.items():
            expect(f"not a status run: {why}", not any(runs_status(ev("Bash", command=c)) for c in cmds))
        shown_runs = ("true && python3 gen/status.py", "{ python3 gen/status.py; } 2>&1 | head -5", "exec 2>&1; python3 gen/status.py",
                      "python3 gen/status.py || true", "python3 gen/status.py | cat", "python3 gen/status.py | tee log",
                      "python3 gen/status.py | less", "python3 gen/status.py | head -n 3", "python3 gen/status.py | head --lines=1",
                      "X=gen; python3 $X/status.py", "cd ../ma*-agent && python3 gen/status.py", "ls; python3 gen/status.py")
        shown_runs += ("python3 gen/status.py | cat -n", "exec 2>&1 && python3 gen/status.py", "set -x; false; python3 gen/status.py",
                       "echo -e x; false; python3 gen/status.py", "( cd ..; ); python3 gen/status.py",
                       "set -e; python3 gen/status.py")
        expect("and the forms that show the lines are runs: true &&, a group into head, exec 2>&1, || after it, cat, tee, "
               "less, head of a line or more, a variable the line sets, a cd into a glob, set without -e, a subshell's cd",
               all(runs_status(ev("Bash", command=c)) for c in shown_runs))
        more_hidden = ("python3 -u; cat gen/status.py", "cd -; python3 gen/status.py", 'cd "$X"; python3 gen/status.py',
                       "(false) && python3 gen/status.py", "ls | wc && python3 gen/status.py",
                       f"cd {td}/no-such-dir && python3 {agent}/gen/status.py", "X=$(false) && python3 gen/status.py",
                       "{ cd ..; }; python3 gen/status.py", "cd - && cd magpie-agent && python3 gen/status.py")
        expect("nor: an interpreter without a script, a run after cd - or cd $X (the folder unknown), && after a group, a "
               "pipe, a cd into a missing folder or an assignment from a command; a group's cd moves the shell",
               not any(runs_status(ev("Bash", command=c)) for c in more_hidden)
               and runs_status(ev("Bash", command=f"cd -; python3 {agent}/gen/status.py --magpie-root {td / 'model'}"),
                               td / "model"))
        half = td / "half"
        (half / "magpie-agent" / "gen").mkdir(parents=True)
        (half / "magpie-agent" / "gen" / "status.py").write_text("", encoding="utf-8")
        (half / "magpie-agent" / "modules").mkdir()
        expect("the default root of a status script is a folder with main.gms and modules/, both (else the folder above "
               "its agent folder); _same compares missing paths by their real path",
               runs_status({"tool_name": "Bash", "cwd": str(half / "magpie-agent"),
                            "tool_input": {"command": "python3 gen/status.py"}}, half)
               and _same(str(td / "nope" / "x"), str(td / "nope" / "." / "x")) and not _same(str(td / "nope"), str(td)))

        def shape(items):
            return [(it["before"], it["after"], [stage(x) for x in it["pipe"]]) for it in items]

        def stage(x):
            if x["kind"] == "group":
                return ("()" if x["subshell"] else "{}", shape(x["body"]), x["redirs"])
            return (" ".join(w for w, _ in x["words"]), x["redirs"], [shape(c) for c in x["captures"]])
        expect("the parser: lists, pipes, subshells and groups with their redirections, captures in a word, a stray ), "
               "an unclosed group, a } that is an argument",
               shape(_parse("a | b && (c; d) > f; { e; } 2>&1 & x=$(g h) i `j k`")) == [
                   (None, "&&", [("a", [], []), ("b", [], [])]),
                   ("&&", ";", [("()", [(None, ";", [("c", [], [])]), (";", None, [("d", [], [])])], [("", ">", "f")])]),
                   (";", "&", [("{}", [(None, ";", [("e", [], [])])], [("2", ">&", "1")])]),
                   ("&", None, [("x= i", [], [[(None, None, [("g h", [], [])])], [(None, None, [("j k", [], [])])]])])]
               and shape(_parse(") ls")) == [(None, None, [("ls", [], [])])]
               and shape(_parse("{ a }")) == [(None, None, [("{}", [(None, None, [("a }", [], [])])], [])])]
               and shape(_parse("echo }")) == [(None, None, [("echo }", [], [])])]
               and shape(_parse("a $(b; (c)) d")) == [(None, None, [("a d", [], [[(None, ";", [("b", [], [])]),
                                                                                  (";", None, [("()", [(None, None, [("c", [], [])])], [])])]])])])
        expect("for the PostToolUse check (strict=False) a filtering stage is left to the output: | tail -n 40 may show it",
               runs_status(ev("Bash", command="python3 gen/status.py 2>&1 | tail -n 40"), strict=False)
               and not runs_status(ev("Bash", command="python3 gen/status.py > /dev/null"), strict=False))
        here_root, other_root = td / "model", td / "other"
        expect("the run must check the hook's model root: by default (the model above its folder) or by --magpie-root, "
               "abbreviated or with =; another root, or one in a variable, does not count",
               runs_status(ev("Bash", command="python3 gen/status.py"), here_root)
               and runs_status(ev("Bash", command="python3 gen/status.py --magpie-root .."), here_root)
               and runs_status(ev("Bash", command=f"python3 gen/status.py --magpie={here_root}"), here_root)
               and not runs_status(ev("Bash", command="python3 gen/status.py"), other_root)
               and not runs_status(ev("Bash", command=f"python3 gen/status.py --magpie-root {other_root}"), here_root)
               and not runs_status(ev("Bash", command='python3 gen/status.py --magpie-root "$R"'), here_root)
               and not runs_status(ev("Bash", command="python3 gen/status.py --magpie-root"), here_root))
        expect("the option parser: -d recurse, --, value options of grep and rg, --regexp, -e, find expressions",
               all(touches("Bash", command=c) for c in
                   ("grep -d recurse pm_x .", "grep --directories=recurse pm_x .", "rg -g '*.gms' pm_x",
                    "rg --glob '*.gms' pm_x", "rg --glob=*.gms pm_x", "grep -rn -- -x ."))
               and not any(touches("Bash", command=c) for c in
                           ("grep -rn -- -x ../modules", "grep -r --regexp pm_x ../modules", "rg --regexp=pm_x ../modules",
                            "grep -r -e pm_x ../modules", "rg -e pm_x ../modules", "find ../modules -newer .",
                            "rg -g '*.gms' pm_x ../modules", "grep -d skip pm_x .")))
        expect("Grep's glob and Glob's pattern are read as such: a Grep glob naming index/ counts, a Grep pattern does not",
               touches("Grep", pattern="x", path="../modules", glob="index/**")
               and not touches("Grep", pattern="index/", path="../modules", glob="*.gms")
               and touches("Glob", pattern="index/**", path="../modules"))

        # a realistic tree: an output/ folder of 300 run folders beside the agent folder, in the model root
        for k in range(300):
            (td / "model" / "output" / f"run_{k:03d}").mkdir(parents=True)
        elsewhere = td / "elsewhere"
        elsewhere.mkdir()
        pad = " ".join(f"w{k}" for k in range(MAX_WORDS + 50))
        expect("globs are matched against the index's path, not listed: */*/gams/... from the model root counts with 300 "
               "run folders beside it; globs into output/ do not",
               touches("Bash", cwd=cwd_model, command="cat */*/gams/role_map.md")
               and touches("Bash", cwd=cwd_model, command="ls output/*/ */ind?x")
               and not touches("Bash", cwd=cwd_model, command="ls output/*/ output/run_*/fulldata.gdx")
               and not touches("Bash", cwd=cwd_model, command="grep -rn pm_x output/*")
               and touches("Bash", cwd=cwd_model, command="grep -rln pm_x output/* m*-agent"))
        glink = td / "model" / "glink"
        glink.symlink_to(idx / "gams")
        expect("a path through a symlink into index/ counts, globbed or not; a cd to a variable set from a command keeps "
               "the folder unknown through a relative cd; a cd - leaves it unknown; an assignment alone in index/ is not a read",
               touches("Bash", command="cat ../glink/*.md") and touches("Bash", command="cat ../glink/role_map.md")
               and touches("Bash", command="D=$(dirname x); cd $D; cd gams && cat x.md")
               and not touches("Bash", command="cd -; ls x") and not touches("Bash", command="cd ind*; X=1")
               and touches("Bash", command=f"cd -; cat {glink}/role_map.md"))
        hid_idx = td / ".hidden" / "index"
        hid_idx.mkdir(parents=True)
        expect("a glob component matches a folder's name as the shell does: * not a dot folder, .* one; a literal "
               "component after a glob is compared by name, or by identity (a case variant on a case-insensitive file system)",
               not touches_index(ev("Bash", cwd=str(td), command="cat */ind*/x.md"), hid_idx)
               and touches_index(ev("Bash", cwd=str(td), command="cat .*/ind*/x.md"), hid_idx)
               and not touches("Bash", cwd=cwd_model, command="cat m*/nope/x.md")
               and (not case_blind or touches("Bash", cwd=str(td), command="cat */MAGPIE-AGENT/ind*")))
        expect("read and export from a command's output set a variable a reading tool may use to read index/; ** crosses "
               "folders in the shell too (zsh, bash with globstar); a glob that stops above index/ is not a read",
               touches("Bash", command="read D; cat $D/gams/x.md") and touches("Bash", command="export D=$(pwd); cat $D/x")
               and touches("Bash", command="export D=a$Y; cat $D/x")
               and touches("Bash", command="cat ../**/gams/role_map.md")
               and not touches("Bash", cwd=cwd_model, command="ls m*-agent")
               and touches("Bash", cwd=cwd_model, command="grep -rn pm_x m*")
               and not touches("Glob", pattern=f"{td}/m*", path=str(elsewhere)))
        expect("a cd into a glob is followed: cd ind* && cat gams/... or && ls; cd output/* stays outside",
               touches("Bash", command="cd ind* && cat gams/role_map.md") and touches("Bash", command="cd ind*/gams && ls")
               and not touches("Bash", command="cd ind* ; cd .. && ls")
               and touches("Bash", cwd=cwd_model, command="cd mag*-ag* && cat ind*/gams/x.md")
               and not touches("Bash", cwd=cwd_model, command="cd output/run_1* && cat gams/role_map.md"))
        expect(f"words past the budget of {MAX_WORDS} are still checked when they may name the index (ind..., a glob)",
               touches("Bash", command=f"echo {pad} ind*/gams/x.md")
               and touches("Bash", cwd=cwd_model, command=f"echo {pad} */ind*")
               and not touches("Bash", command=f"echo {pad} ../modules/a.gms"))
        expect("variables: one set in the command line is put in; one set from a command's output, read by a reading "
               "tool, may read the index; one set outside the command, or a for loop's, is left (not known)",
               touches("Bash", command="I=ind; cat ${I}ex/gams/x.md")
               and touches("Bash", command="export D=ind?x; ls $D/gams")
               and not touches("Bash", command="D=../modules; cat $D/a.gms")
               and touches("Bash", command="D=$(dirname x); cat $D/gams/x.md")
               and touches("Bash", command="D=$(dirname x); cd $D && cat gams/x.md")
               and not touches("Bash", command="D=$(dirname x); echo $D")
               and not touches("Bash", command="cat $SOMEWHERE/gams/x.md")
               and not touches("Bash", command="for f in a b; do cat $f; done")
               and touches("Bash", command="for f in ind*; do cat $f/gams/x.md; done")
               and touches("Bash", command="cat ${PWD}/ind*/gams/x.md"))
        expect("a Glob whose pattern reaches index/ counts: ../ind*, an absolute .../ind*, ** across folders; one that "
               "cannot does not",
               touches("Glob", cwd=cwd_model, pattern="../magpie-agent/ind*/**", path=str(td / "model" / "output"))
               and touches("Glob", pattern=f"{agent}/ind*/gams/*.md", path=str(elsewhere))
               and touches("Glob", pattern=f"{td}/**/gams/*.md", path=str(elsewhere))
               and touches("Glob", pattern=f"{td}/m*/*-agent/i*", path=str(elsewhere))
               and not touches("Glob", pattern=f"{td}/model/output/**/*.gdx", path=str(elsewhere))
               and not touches("Glob", pattern="**/*.gdx", path=str(td / "model" / "output")))

        # the decision, with a token the test controls
        tok = {"v": "aaaaaaaaaaaa"}

        def hook(e, mode="context", **kw):
            return run(json.dumps(e), td / "model", st, idx, mode, token_fn=lambda: tok["v"], **kw)

        def said(out):
            return json.loads(out)["hookSpecificOutput"].get("additionalContext", "") if out else ""
        expect("a call outside index/ says nothing and writes no state",
               hook(ev("Read", file_path="../main.gms")) == "" and not st.exists())
        def resp(t, **kw):
            """The tool_response of a Bash call that printed the status lines with token t."""
            return {"stdout": f"context  {t}  model tree at a commit\ngams     fresh\n", "stderr": "", "interrupted": False,
                    "isImage": False, **kw}

        def post(e, **kw):
            return run(json.dumps(e), td / "model", st, idx, token_fn=lambda: tok["v"], post=True, **kw)

        def status_run(session="s1", command="python3 gen/status.py", response=None):
            e = ev("Bash", session=session, command=command)
            pre = hook(e)
            return pre, post({**e, "hook_event_name": "PostToolUse", "tool_response": response or resp(tok["v"])})
        expect("a status run says nothing, before or after it ran; its PostToolUse records the token it printed",
               status_run() == ("", ""))
        expect("then reads of the index say nothing while the token holds",
               all(hook(ev("Read", file_path="index/gams/x.md")) == "" for _ in range(3)))
        tok["v"] = "bbbbbbbbbbbb"
        first = hook(ev("Read", file_path="index/gams/x.md"))
        expect("after a change the next read is told once, with both tokens, that it is void, and to run the status command",
               "aaaaaaaaaaaa -> bbbbbbbbbbbb" in said(first) and "void" in said(first) and STATUS_CMD in said(first))
        expect("the output is the JSON Claude Code reads: PreToolUse additionalContext, no permission decision, a systemMessage",
               json.loads(first)["hookSpecificOutput"]["hookEventName"] == "PreToolUse"
               and "permissionDecision" not in json.loads(first)["hookSpecificOutput"]
               and json.loads(first)["systemMessage"].startswith("magpie-agent context check"))
        expect("and only once: the next reads say nothing",
               all(hook(ev(t, **i)) == "" for t, i in (("Read", {"file_path": "index/gams/x.md"}),
                                                        ("Grep", {"pattern": "x", "path": "index"}),
                                                        ("Bash", {"command": "ls index/gams"}))))
        tok["v"] = "aaaaaaaaaaaa"
        expect("a change back is a change too, told once",
               "bbbbbbbbbbbb -> aaaaaaaaaaaa" in said(hook(ev("Glob", pattern="*", path="index")))
               and hook(ev("Glob", pattern="*", path="index")) == "")
        tok["v"] = "cccccccccccc"
        expect("a change found by a status run is not told (the agent is reading the status lines)",
               status_run() == ("", "") and hook(ev("Read", file_path="index/r/a.json")) == "")
        tok["v"] = "c2c2c2c2c2c2"
        expect("a command that only reads the status command's file, or hides its lines, does not record the token, even "
               "when its output holds a context line: the next read is told",
               status_run(command="grep -n context_token gen/status.py") == ("", "")
               and status_run(command="python3 gen/status.py > /dev/null", response=resp("", stdout="")) == ("", "")
               and status_run(command="cat old_status.txt") == ("", "")
               and "cccccccccccc -> c2c2c2c2c2c2" in said(hook(ev("Read", file_path="index/r/a.json"))))
        tok["v"] = "c3c3c3c3c3c3"
        refused = (hook(ev("Bash", command="python3 gen/status.py")),           # denied: PreToolUse, then no PostToolUse
                   status_run(response=resp("c3c3c3c3c3c3", interrupted=True))[1],
                   status_run(response={"is_error": True, "stdout": "context  c3c3c3c3c3c3  x\n"})[1],
                   status_run(response={"isError": True, "stdout": "context  c3c3c3c3c3c3  x\n"})[1],
                   status_run(response=resp("", stdout="Traceback (most recent call last):\n"))[1],
                   status_run(command="python3 gen/status.py | tail -1", response=resp("", stdout="Whatever you read\n"))[1],
                   status_run(response={"exit_code": 2})[1])
        expect("a refused, interrupted, failed or silent status run does not count (no PostToolUse, interrupted, is_error, "
               "no context line in its output, an exit code without output): the next read is told",
               refused == ("",) * 7 and "c2c2c2c2c2c2 -> c3c3c3c3c3c3" in said(hook(ev("Read", file_path="index/r/a.json"))))
        tok["v"] = "c4c4c4c4c4c4"
        expect("a run whose output shows the context line counts: with an exit code of 1 (BUSY, NOT BUILT), through "
               "| tail -n 40, or through cat -n",
               status_run(response=resp("c4c4c4c4c4c4", exit_code=1)) == ("", "")
               and hook(ev("Read", file_path="index/r/a.json")) == ""
               and status_run(command="python3 gen/status.py 2>&1 | tail -n 40", response=resp("c5c5c5c5c5c5"))[1] == ""
               and load(state_file("s1", td / "model", st)).get("token") == "c5c5c5c5c5c5"
               and status_run(command="python3 gen/status.py | cat -n",
                              response=resp("x", stdout="     1\tcontext  c4c4c4c4c4c4  y\n")) == ("", "")
               and load(state_file("s1", td / "model", st)).get("token") == "c4c4c4c4c4c4")
        tok["v"] = "c6c6c6c6c6c6"
        expect("a status run with a read of index/ after it is silent before it runs; a hidden one is not",
               hook(ev("Bash", command="python3 gen/status.py; cat index/gams/x.md")) == ""
               and "c4c4c4c4c4c4 -> c6c6c6c6c6c6" in said(hook(ev("Bash", command="python3 gen/status.py >/dev/null; cat index/gams/x.md"))))
        e_fb = {**ev("Bash", session="f1", command="python3 gen/status.py"), "hook_event_name": "PostToolUse"}
        fb1, fb2 = post(e_fb), post({**e_fb, "tool_response": {"isImage": False}})
        fb3 = post({**e_fb, "session_id": "f2", "tool_response": {"exit_code": 0}})
        expect("a PostToolUse without the fields the check reads (no tool_response, no output, an exit code of 0 alone) "
               "counts the run (fail open) and says so once",
               "carried none of the fields" in said(fb1) and fb2 == "" and "carried none of the fields" in said(fb3)
               and json.loads(fb1)["hookSpecificOutput"]["hookEventName"] == "PostToolUse"
               and load(state_file("f1", td / "model", st)).get("token") == tok["v"]
               and hook(ev("Read", session="f1", file_path="index/x")) == "")
        expect("a PostToolUse of a Bash call that runs no status command, or of another tool, says nothing and writes no state",
               post({**ev("Bash", session="q1", command="ls"), "tool_response": resp("x")}) == ""
               and post({**ev("Read", session="q1", file_path="index/x"), "tool_response": "x"}) == ""
               and not state_file("q1", td / "model", st).exists())
        out2 = hook(ev("Read", session="s2", file_path="index/gams/x.md"))
        expect("another session that reads the index before any status run is told so once",
               "no run of the status command" in said(out2) and hook(ev("Read", session="s2", file_path="index/gams/x.md")) == "")
        tok["v"] = "dddddddddddd"
        d = json.loads(hook(ev("Read", file_path="index/gams/x.md"), mode="deny"))["hookSpecificOutput"]
        expect("--on-change deny refuses the one call, with the message as the reason; the retry goes through",
               d.get("permissionDecision") == "deny" and "c6c6c6c6c6c6 -> dddddddddddd" in d.get("permissionDecisionReason", "")
               and hook(ev("Read", file_path="index/gams/x.md"), mode="deny") == "")

        # the state folder: created with its parents; a new session prunes state older than 14 days
        deep = td / "deep" / "er" / "state"
        old_f = deep / "0123456789abcdef01234567.json"

        def post_deep(session):
            return run(json.dumps({**ev("Bash", session=session, command="python3 gen/status.py"),
                                   "tool_response": resp("0f0f0f0f0f0f")}), td / "model", deep, idx,
                       token_fn=lambda: "0f0f0f0f0f0f", post=True)
        hook_out = post_deep("p0")
        old_f.write_text("{}", encoding="utf-8")
        (deep / "0123456789abcdef01234567.lock").write_text("", encoding="utf-8")
        recent = deep / "fedcba9876543210fedcba98.json"
        recent.write_text("{}", encoding="utf-8")
        then = time.time() - STATE_MAX_AGE - 60
        for p0 in (old_f, deep / "0123456789abcdef01234567.lock"):
            os.utime(p0, (then, then))
        post_deep("p1")
        expect("a state folder is made with its parents; a new session's first save prunes state and locks older than "
               "14 days, and only those",
               hook_out == "" and load(state_file("p0", td / "model", deep)).get("token") == "0f0f0f0f0f0f"
               and not old_f.exists() and not (deep / "0123456789abcdef01234567.lock").exists() and recent.exists())

        # parallel calls: the load-compare-save is locked, so a change is told once
        race_st = td / "race-state"
        race_st.mkdir()
        save(state_file("race", td / "model", race_st), {"token": "yyyyyyyyyyyy"})
        procs = [subprocess.Popen([sys.executable, "-c", _RACE, str(HERE.parent), str(td / "model"), str(race_st), cwd_agent,
                                   str(idx)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for _ in range(4)]
        outs = [p.communicate(timeout=60)[0] for p in procs]
        told = [o for o in outs if "yyyyyyyyyyyy -> zzzzzzzzzzzz" in o]
        expect(f"four parallel reads after one change: told exactly once (told {len(told)} times)",
               len(told) == 1 and all(p.returncode == 0 for p in procs))

        # errors: never raised, said once per session
        def boom():
            raise RuntimeError("hash failed")
        e1 = run(json.dumps(ev("Read", session="s3", file_path="index/gams/x.md")), td / "model", st, idx, token_fn=boom)
        e2 = run(json.dumps(ev("Read", session="s3", file_path="index/gams/x.md")), td / "model", st, idx, token_fn=boom)
        expect("an internal error lets the call through (no decision) and is said once per session",
               "could not run (RuntimeError: hash failed)" in said(e1) and e2 == ""
               and "permissionDecision" not in json.loads(e1)["hookSpecificOutput"])
        expect("the error message says that later calls are still checked and only a later error is silent",
               "Later calls are still checked" in said(e1) and "without another word" not in said(e1))
        expect("an error is never a deny, even in deny mode",
               "permissionDecision" not in json.loads(run(json.dumps(ev("Read", session="s4", file_path="index/x")), td / "model",
                                                          st, idx, "deny", token_fn=boom))["hookSpecificOutput"])
        bad = [run(x, td / "model", st, idx, token_fn=lambda: "t") for x in ("{not json", "[1, 2]")]
        expect("garbage on standard input is an error said once (per calling process), then silence",
               "could not run" in said(bad[0]) and bad[1] == "")
        g1 = run('{"session_id": "g1", "tool_name": broken', td / "model", st, idx, token_fn=lambda: "t")
        g2 = run('{"session_id": "g2", "tool_name": broken', td / "model", st, idx, token_fn=lambda: "t")
        expect("an unparseable event is keyed by the session id found in its text: another session is told too",
               "could not run" in said(g1) and "could not run" in said(g2)
               and run('{"session_id": "g1", "x": broken', td / "model", st, idx, token_fn=lambda: "t") == "")
        expect("an empty event or another tool passes silently",
               run("", td / "model", st, idx, token_fn=lambda: "t") == "" and hook(ev("Edit", file_path="index/x")) == "")
        ro = td / "ro"
        ro.mkdir()
        os.chmod(ro, 0o500)
        try:
            e3 = run(json.dumps(ev("Read", session="s5", file_path="index/x")), td / "model", ro / "sub", idx, token_fn=lambda: "t")
        finally:
            os.chmod(ro, 0o700)
        expect("a state folder that cannot be written is an error that lets the call through", "could not run" in said(e3))

        # real token from status.py on a fixture
        t1 = status.current_token(model)
        decl = model / "core" / "declarations.gms"
        decl_text = decl.read_text(encoding="utf-8")
        decl.write_text(decl_text + "* touched\n", encoding="utf-8")
        expect("status.current_token is the context line's token and moves with the tree",
               len(t1) == 12 and status.current_token(model) != t1
               and status.context_token(status.builder.identity(model)) == status.current_token(model))
        real_idx = td / "fixture-agent" / "index"
        real_idx.mkdir(parents=True)
        (real_idx.parent / "gen").mkdir()
        (real_idx.parent / "gen" / "status.py").write_text("", encoding="utf-8")
        e1 = ev("Bash", session="r1", cwd=str(real_idx.parent), command=f"python3 gen/status.py --magpie-root {model}")
        t_run = status.current_token(model)
        o1 = (run(json.dumps(e1), model, st, real_idx)
              + run(json.dumps({**e1, "tool_response": resp(t_run)}), model, st, real_idx, post=True))
        decl.write_text(decl.read_text(encoding="utf-8") + "* again\n", encoding="utf-8")
        o2 = run(json.dumps(ev("Read", session="r1", cwd=str(real_idx.parent), file_path="index/gams/x.md")), model, st, real_idx)
        expect("with status.py's own hashing: silent on the status run, told on the next read after an edit",
               o1 == "" and f"{t_run} -> {status.current_token(model)}" in said(o2))
        decl.write_text(decl_text, encoding="utf-8")
        expect("a root without a model tree says nothing",
               run(json.dumps(ev("Read", session="r2", file_path="index/x")), td / "nowhere", st, idx) == "")
        nm = [run(json.dumps(ev(t, session="r3", **i)), td / "nowhere", st, idx, shipped=True)
              for t, i in (("Glob", {"pattern": "*.gms", "path": "../modules"}), ("Read", {"file_path": "index/x"}),
                           ("Bash", {"command": "python3 gen/status.py"}), ("Read", {"file_path": "index/y"}))]
        expect("a shipped run without a model tree says once that the check is not running, on the first call it would check",
               nm[0] == "" and "is not running in this session" in said(nm[1]) and "--magpie-root" in said(nm[1])
               and nm[2:] == ["", ""])
        bad_utf8 = [subprocess.run([sys.executable, str(HERE), "--magpie-root", str(model), "--state-dir", str(td / "u8")],
                                   input=b'{"session_id": "u8", "tool_name": "Read", "tool_input": {"file_path": "\xff"}}',
                                   capture_output=True, timeout=60) for _ in range(2)]
        expect("standard input that is not UTF-8 is an error said once (with the reason), and the call goes through",
               all(r.returncode == 0 for r in bad_utf8) and b"not UTF-8" in bad_utf8[0].stdout and bad_utf8[1].stdout == b"")

        # the settings file
        sf = td / "proj" / ".claude" / "settings.local.json"
        expect("install refuses a root that is not a model tree, and writes nothing",
               install(sf, td / "model")[0] == 2 and "not a MAgPIE model tree" in install(sf, td / "model")[1]
               and not sf.exists())
        expect("install into a missing file creates it with two entries, PreToolUse and PostToolUse",
               install(sf, model)[0] == 0 and [e["event"] for e in our_entries(read_settings(sf)[0])] == list(EVENTS))
        cdir = sf.parent / "commands"
        expect("install puts the six command shims beside the settings file, copies of the shipped ones",
               sorted(p.name for p in cdir.iterdir()) == sorted(p.name for p in SHIMS.glob("*.md"))
               and all((cdir / p.name).read_bytes() == p.read_bytes() for p in SHIMS.glob("*.md")))
        expect("install twice installs once", install(sf, model)[1].startswith("hook: already installed")
               and "commands: all 6 already in place" in install(sf, model)[1]
               and len(our_entries(read_settings(sf)[0])) == 2 and installed(sf, model)[0] == 0
               and "commands: all in place" in installed(sf, model)[1])
        before = (sf.read_bytes(), sf.stat().st_mtime_ns)
        time.sleep(0.01)
        install(sf, model)
        expect("an install that changes nothing does not write the file", (sf.read_bytes(), sf.stat().st_mtime_ns) == before)

        # the installed command itself, run as Claude Code runs it, for each tool kind
        cmd, post_cmd = our_entries(read_settings(sf)[0])
        matcher = cmd["matcher"]
        expect("the installed matcher covers Read, Grep, Glob and Bash, and not Edit or Write",
               all(re.fullmatch(matcher, t) for t in TOOLS) and not any(re.fullmatch(matcher, t) for t in ("Edit", "Write")))
        kinds = {"Read": {"file_path": str(INDEX_DIR / "gams" / "role_map.md")},
                 "Grep": {"pattern": "pm_x", "path": str(INDEX_DIR)},
                 "Glob": {"pattern": "*.md", "path": str(INDEX_DIR)},
                 "Bash": {"command": "cat index/gams/role_map.md"}}
        sessions = []
        try:
            heard = {}
            for tool, inp in kinds.items():
                sid = f"selftest-installed-{os.getpid()}-{tool}"
                sessions.append(sid)
                e = {"session_id": sid, "cwd": str(REPO), "hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": inp}
                r = subprocess.run(["sh", "-c", cmd["command"]], input=json.dumps(e), capture_output=True, text=True,
                                   cwd=str(REPO), timeout=60)
                heard[tool] = (r.returncode, r.stdout)
            sid = f"selftest-installed-{os.getpid()}-status"
            sessions.append(sid)
            quiet = []
            run_cmd = {"command": f"python3 gen/status.py --magpie-root {model}"}
            for c, inp, extra in ((cmd, run_cmd, {}),
                                  (post_cmd, run_cmd, {"hook_event_name": "PostToolUse",
                                                       "tool_response": resp(status.current_token(model))}),
                                  (cmd, {"command": "cat index/gams/role_map.md"}, {})):
                e = {"session_id": sid, "cwd": str(REPO), "hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": inp,
                     **extra}
                r = subprocess.run(["sh", "-c", c["command"]], input=json.dumps(e), capture_output=True, text=True,
                                   cwd=str(REPO), timeout=60)
                quiet.append((r.returncode, r.stdout))
        finally:
            for sid in sessions:
                for d0 in (STATE_DIR, Path(tempfile.gettempdir()) / f"magpie-agent-context-hook-{os.getuid() if hasattr(os, 'getuid') else 'u'}"):
                    for ext in (".json", ".lock"):
                        with contextlib.suppress(OSError):
                            (d0 / (hashlib.sha256(f"{sid}\0{model}".encode()).hexdigest()[:24] + ext)).unlink()
        expect("the installed command, run by sh -c, tells each tool kind (Read, Grep, Glob, Bash) that no status run came first",
               all(rc == 0 and "no run of the status command" in said(o.strip()) for rc, o in heard.values()))
        expect("and after a status run (its PreToolUse and its PostToolUse, the installed commands) it is silent",
               len(quiet) == 3 and all(rc == 0 and not o.strip() for rc, o in quiet)
               and post_cmd["matcher"] == "Bash" and "--post" in post_cmd["command"])

        (cdir / "trace.md").write_text(f"an older {SHIM_MARK} for /trace\n", encoding="utf-8")
        (cdir / "guide.md").write_text(f"my own guide command, edited from the {SHIM_MARK}\n", encoding="utf-8")
        old_versions = SHIM_VERSIONS
        globals()["SHIM_VERSIONS"] = old_versions | {_sha((cdir / "trace.md").read_bytes())}
        try:
            st_now = installed(sf, model)
            msg = install(sf, model)[1]
        finally:
            globals()["SHIM_VERSIONS"] = old_versions
        expect("an older shim this tool wrote is repaired; any other file of that name is left and named, the shim mark "
               "in it notwithstanding",
               st_now[0] == 1 and "/trace" in st_now[1] and "/guide" in st_now[1]
               and "command /trace: repaired" in msg and "/guide" in msg and "not a file this tool wrote" in msg
               and (cdir / "trace.md").read_bytes() == (SHIMS / "trace.md").read_bytes()
               and SHIM_MARK in (cdir / "guide.md").read_text(encoding="utf-8")
               and (cdir / "guide.md").read_text(encoding="utf-8").startswith("my own guide command"))
        install(sf, model)
        old_name, new_name = next(iter(RETIRED_SHIMS.items()))
        new_cmd = Path(new_name).stem
        old_shim, old_cmd = cdir / old_name, "/" + Path(old_name).stem
        old_shim.write_text(f"an old {SHIM_MARK} for {old_cmd}\n", encoding="utf-8")
        globals()["SHIM_VERSIONS"] = old_versions | {_sha(old_shim.read_bytes())}
        try:
            st_ret = installed(sf, model)
            msg_ret = install(sf, model)[1]
            gone = not old_shim.exists()
            old_shim.write_text(f"an old {SHIM_MARK} for {old_cmd}\n", encoding="utf-8")
            msg_un = uninstall(sf)[1]
            gone_un = not old_shim.exists()
            install(sf, model)
            old_shim.write_text("my own command of that name\n", encoding="utf-8")
            st_own = installed(sf, model)
            msg_own = install(sf, model)[1]
            kept_own = old_shim.exists() and old_shim.read_text(encoding="utf-8") == "my own command of that name\n"
            old_shim.unlink(missing_ok=True)
        finally:
            globals()["SHIM_VERSIONS"] = old_versions
        expect("the old shim of a renamed command that this tool wrote: --installed names it as stale (exit 1), "
               "--install and --uninstall remove it",
               st_ret[0] == 1 and f"{old_cmd} (now /{new_cmd})" in st_ret[1] and "stale, of a renamed command" in st_ret[1]
               and f"renamed /{new_cmd}; removed the old shim" in msg_ret and gone
               and "removed the old shim" in msg_un and gone_un)
        expect("a file of the old name this tool did not write (an edited shim, or the user's own) is left as it is, "
               "and --installed and --install name it and its clash with the built-in alias (exit 0: nothing to repair)",
               st_own[0] == 0 and f"old name of a renamed command: {old_cmd} ({old_shim}): not written by this tool" in st_own[1]
               and "all in place" not in st_own[1] and "built-in /restart" in st_own[1]
               and f"command {old_cmd} ({old_shim}): not written by this tool" in msg_own
               and "removed the old shim" not in msg_own and kept_own)
        expect("every renamed command's new name is a shipped shim, and its old name is not",
               all((SHIMS / new).is_file() and not (SHIMS / old).exists() for old, new in RETIRED_SHIMS.items()))
        (cdir / "guide.md").write_text("my own guide command\n", encoding="utf-8")
        only_foreign = installed(sf, model)
        expect("with every shim in place but one file of the user's own, --installed names it and does not say all in place",
               only_foreign[0] == 0 and "not written by this tool" in only_foreign[1] and "all in place" not in only_foreign[1])
        old_cmd = command_for("/old/place/tools/context_hook.py", "/old/root")
        other = {"permissions": {"allow": ["Bash(ls:*)"]}, "note": "Grüße ✓", "hooks": {
            "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "echo mine"},
                                                         {"type": "command", "command": "python3 ~/my/tools/context_hook.py --mine"}]},
                           {"matcher": MATCHER, "hooks": [{"type": "command", "command": old_cmd, "timeout": 5},
                                                          {"type": "command", "command": "echo shared"}]}],
            "Stop": [{"hooks": [{"type": "command", "command": "echo stop"}]}]}}
        write_settings(sf, other)
        expect("a stale entry is reported as stale", installed(sf, model)[0] == 1 and "STALE" in installed(sf, model)[1])
        rc, msg = install(sf, model)
        d = read_settings(sf)[0]
        mine = {"type": "command", "command": "python3 ~/my/tools/context_hook.py --mine"}
        expect("install repairs a stale entry and keeps every other hook and key, a user's hook that names this file too",
               rc == 0 and msg.startswith("hook: repaired") and "replaced 1 stale entry" in msg and len(our_entries(d)) == 2
               and d["permissions"] == other["permissions"] and d["hooks"]["Stop"] == other["hooks"]["Stop"]
               and {"type": "command", "command": "echo mine"} in d["hooks"]["PreToolUse"][0]["hooks"]
               and mine in d["hooks"]["PreToolUse"][0]["hooks"]
               and {"type": "command", "command": "echo shared"} in d["hooks"]["PreToolUse"][1]["hooks"])
        expect("the rewrite keeps non-ASCII text as it is", "Grüße ✓" in sf.read_text(encoding="utf-8"))
        expect("the installed command is guarded: runs only when the file exists, and ends with || true",
               our_entries(d)[0]["command"].startswith("test -f ") and our_entries(d)[0]["command"].endswith("|| true")
               and "--magpie-root" in our_entries(d)[0]["command"])
        expect("an entry is this hook's only in the exact form --install writes (or a shipped one)",
               parse_command(hook_command(model)) and parse_command(hook_command(None, "deny"))
               and parse_command(hook_command(model, post=True))["post"] and parse_command(SHIPPED_COMMAND)
               and parse_command(SHIPPED_POST_COMMAND)["post"] and not parse_command(SHIPPED_COMMAND)["post"]
               and parse_command(hook_command(model, "deny"))["mode"] == "deny"
               and not any(parse_command(c) for c in (f"python3 {HERE}", hook_command(model) + " --bogus",
                                                      hook_command(model).replace("|| true", ""),
                                                      "python3 ~/my/tools/context_hook.py --mine",
                                                      command_for("/x/tools/other_hook.py", None), None, 3,
                                                      hook_command(model, post=True).replace(" --post", " --post --post"),
                                                      hook_command(model, post=True) + " --on-change deny")))
        expect("the same words in another quoting are not this hook's (the user's own command, never replaced): double "
               "quotes, a $VAR root",
               not parse_command('test -f "/x/tools/context_hook.py" && python3 "/x/tools/context_hook.py" || true')
               and not parse_command("test -f /x/tools/context_hook.py && python3 /x/tools/context_hook.py --magpie-root "
                                     "$HOME/m || true")
               and parse_command("test -f /x/tools/context_hook.py && python3 /x/tools/context_hook.py || true"))
        rc, msg = uninstall(sf)
        d = read_settings(sf)[0]
        expect("uninstall removes this hook's entries and its shims and nothing else",
               rc == 0 and "hook: removed 2 entries from" in msg and not our_entries(d) and d["permissions"] == other["permissions"]
               and sorted(p.name for p in cdir.iterdir()) == ["guide.md"]
               and d["hooks"]["Stop"] == other["hooks"]["Stop"]
               and [g["hooks"] for g in d["hooks"]["PreToolUse"]] == [[{"type": "command", "command": "echo mine"}, mine],
                                                                      [{"type": "command", "command": "echo shared"}]])
        expect("uninstall again changes nothing", uninstall(sf) == (0, f"hook: not installed in {sf}; nothing to remove"))
        sf.write_text("{broken", encoding="utf-8")
        expect("a settings file that is not JSON is never rewritten",
               install(sf, model)[0] == 2 and uninstall(sf)[0] == 2 and sf.read_text(encoding="utf-8") == "{broken")
        for bad_shape in ('{"hooks": {"PreToolUse": {"matcher": "x"}}}', '{"hooks": []}', '{"hooks": {"PostToolUse": "x"}}'):
            sf.write_text(bad_shape, encoding="utf-8")
            rc, msg = install(sf, model)
            expect(f"a settings file of another shape ({bad_shape}) is refused with exit 2 and a message, not changed",
                   rc == 2 and "not changed" in msg and sf.read_text(encoding="utf-8") == bad_shape)
        odd = {"hooks": {"PreToolUse": ["a string", {"hooks": "not a list"}, {"matcher": "Bash"}]}}
        write_settings(sf, odd)
        rc, _ = install(sf, model)
        d = read_settings(sf)[0]
        expect("groups of odd shapes inside PreToolUse are kept as they are, and the entry is added beside them",
               rc == 0 and d["hooks"]["PreToolUse"][:3] == odd["hooks"]["PreToolUse"] and len(our_entries(d)) == 2
               and uninstall(sf)[0] == 0 and read_settings(sf)[0] == odd)
        sf.write_text("", encoding="utf-8")
        (cdir / "guide.md").unlink()
        expect("an empty settings file is treated as {}", install(sf, model)[0] == 0 and len(our_entries(read_settings(sf)[0])) == 2)

        # ownership by matcher and timeout, the user's timeout and formatting kept
        def entry_with(ev, **kw):
            d0 = read_settings(sf)[0]
            for g in d0["hooks"][ev]:
                for h0 in g["hooks"]:
                    if _ours(h0):
                        h0.update({k: v for k, v in kw.items() if k != "matcher"})
                        if "matcher" in kw:
                            g["matcher"] = kw["matcher"]
            write_settings(sf, d0, _text(sf))
        entry_with("PreToolUse", matcher="Read|Grep|Glob")
        narrow_state = installed(sf, model)[0]
        install(sf, model)
        entry_with("PostToolUse", matcher="Read")
        narrow_post = installed(sf, model)[0]
        install(sf, model)
        entry_with("PreToolUse", timeout=0)
        zero_state = installed(sf, model)[0]
        install(sf, model)
        entry_with("PreToolUse", timeout=45)
        user_t = sf.read_bytes()
        user_state = installed(sf, model)[0]
        user_msg = install(sf, model)[1]
        expect("_hook_state compares matcher and timeout too: a narrower matcher (either event) or a timeout of 0 is "
               "stale; a timeout of the user's own (45) is current, and --install leaves the file as it is",
               narrow_state == narrow_post == zero_state == 1 and user_state == 0
               and user_msg.startswith("hook: already installed") and sf.read_bytes() == user_t)
        d0 = read_settings(sf)[0]
        del d0["hooks"]["PostToolUse"]
        write_settings(sf, d0, _text(sf))
        old_install = installed(sf, model)
        rc, msg = install(sf, model)
        expect("an install of the previous version (PreToolUse alone) is stale; --install adds the PostToolUse entry and "
               "keeps the PreToolUse one in place, the user's timeout included",
               old_install[0] == 1 and "STALE" in old_install[1] and rc == 0 and "added the PostToolUse entry" in msg
               and [e.get("timeout") for e in our_entries(read_settings(sf)[0])] == [45, HOOK_TIMEOUT])
        rc, msg = uninstall(sf)
        expect("an uninstall that leaves {} removes the file, and the empty commands/ and .claude/ folders",
               rc == 0 and "removed 2 entries and" in msg and not sf.exists() and not cdir.exists() and not sf.parent.exists())
        fmt = {}
        for name, text in (("four spaces", '{\n    "model": "x",\n    "n": [1, 2]\n}\n'), ("a tab", '{\n\t"model": "x"\n}'),
                           ("one line", '{"model": "x"}')):
            sf.parent.mkdir(parents=True, exist_ok=True)
            sf.write_text(text, encoding="utf-8")
            install(sf, model)
            fmt[name] = sf.read_text(encoding="utf-8")
            uninstall(sf)
            fmt[name + " back"] = sf.read_text(encoding="utf-8") if sf.exists() else None
        expect("a rewrite keeps the file's indent (four spaces, a tab, one line) and its final newline or none",
               '\n    "hooks": {\n        "PreToolUse"' in fmt["four spaces"] and fmt["four spaces"].endswith("}\n")
               and '\n\t"hooks": {\n\t\t"PreToolUse"' in fmt["a tab"] and not fmt["a tab"].endswith("\n")
               and "\n" not in fmt["one line"] and fmt["four spaces back"] == '{\n    "model": "x",\n    "n": [\n        1,\n        2\n    ]\n}\n'
               and fmt["a tab back"] == '{\n\t"model": "x"\n}' and fmt["one line back"] == '{"model": "x"}')
        sf.unlink()
        link_target = td / "dotfiles" / "settings.json"
        link_target.parent.mkdir()
        link_target.write_text('{"model": "x"}\n', encoding="utf-8")
        sl = td / "linked" / ".claude" / "settings.local.json"
        sl.parent.mkdir(parents=True)
        sl.symlink_to(link_target)
        rc, _ = install(sl, model)
        expect("a symlinked settings file is written through the link, which stays a link",
               rc == 0 and sl.is_symlink() and len(our_entries(read_settings(link_target)[0])) == 2
               and read_settings(link_target)[0]["model"] == "x")
        rc, _ = uninstall(sl)
        expect("and uninstall through the link leaves the link and the user's key", rc == 0 and sl.is_symlink()
               and read_settings(link_target)[0] == {"model": "x"})

        # the command line: documented exit codes outside hook mode, 0 as a hook
        cl = td / "cli" / ".claude" / "settings.local.json"
        rc_absent, _ = _cli("--installed", "--settings", str(cl))
        cl.parent.mkdir(parents=True)
        cl.write_text("{broken", encoding="utf-8")
        rc_broken, out_broken = _cli("--install", "--settings", str(cl), "--magpie-root", str(model))
        rc_un_broken, _ = _cli("--uninstall", "--settings", str(cl))
        cl.write_text('{"hooks": {"PreToolUse": {"matcher": "x"}}}', encoding="utf-8")
        rc_shape, out_shape = _cli("--install", "--settings", str(cl), "--magpie-root", str(model))
        cl.unlink()
        rc_root, out_root = _cli("--install", "--settings", str(cl), "--magpie-root", str(td / "nowhere"))
        rc_flag, _ = _cli("--install", "--bogus", "--settings", str(cl))
        rc_abbrev, _ = _cli("--uninst", "--settings", str(cl))
        rc_inst, _ = _cli("--install", "--settings", str(cl), "--magpie-root", str(model))
        rc_now, _ = _cli("--installed", "--settings", str(cl), "--magpie-root", str(model))
        rc_un, _ = _cli("--uninstall", "--settings", str(cl))
        expect("--installed: 1 for a file with no entry, 0 when current",
               rc_absent == 1 and rc_now == 0)
        expect("--install and --uninstall: 2 for a file that is not JSON, with the reason",
               rc_broken == 2 and rc_un_broken == 2 and "cannot be read as JSON" in out_broken)
        expect("--install: 2 for a PreToolUse that is an object, with the reason; 2 for a root that is not a model",
               rc_shape == 2 and "PreToolUse" in out_shape and rc_root == 2 and "not a MAgPIE model tree" in out_root)
        expect("--install with a bad flag, or an abbreviated flag, exits 2; --install and --uninstall exit 0 when done",
               rc_flag == 2 and rc_abbrev == 2 and rc_inst == 0 and rc_un == 0)
        bad_test = td / "cli" / "tools" / "context_hook.py"
        bad_test.parent.mkdir(parents=True)
        (td / "cli" / "gen").mkdir()                       # the files of gen/ it imports at its start
        for name in ("agent_commands.py", "model_root.py"):
            (td / "cli" / "gen" / name).write_text((REPO / "gen" / name).read_text(encoding="utf-8"), encoding="utf-8")
        src = HERE.read_text(encoding="utf-8")
        bad_test.write_text(src.replace("def self_test() -> int:\n", "def self_test() -> int:\n    return 1\n", 1),
                            encoding="utf-8")
        rc_fail, _ = _cli("--self-test", script=bad_test)
        bad_test.write_text(src.replace("def self_test() -> int:\n", "def self_test() -> int:\n    raise RuntimeError('x')\n", 1),
                            encoding="utf-8")
        rc_raise, out_raise = _cli("--self-test", script=bad_test)
        expect("--self-test exits 1 when a check fails, and non-zero, with the error, when it raises",
               rc_fail == 1 and rc_raise == 1 and "RuntimeError" in out_raise)
        hook_runs = [_cli("--magpie-root", str(model), "--state-dir", str(td / "cli-state"), stdin=x)
                     for x in ("{not json", json.dumps(ev("Read", session="c1", file_path="index/x")), "")]
        hook_runs.append(_cli("--bogus-flag", stdin=json.dumps(ev("Read", session="c2", file_path="index/x"))))
        expect("as a hook it exits 0, on garbage, on a call, on nothing and on a bad flag",
               all(rc == 0 for rc, _ in hook_runs) and "could not run" in hook_runs[0][1])

        # a copy without the shipped shims fails the self-test with a reason, not a traceback
        try:
            told = shims_missing(td / "no-shims")
        except NameError:
            told = None
        expect("a copy without .claude/commands/ is a named failure of the self-test, not a traceback",
               bool(told) and ".claude/commands/" in told and shims_missing(SHIMS) is None if told else False)
        # the shims of this repository: one per command file, each naming its own, each a listed version
        names = sorted(p.stem for p in (REPO / "commands").glob("*.md"))
        shim_ok = all(SHIM_MARK in (SHIMS / f"{n}.md").read_text(encoding="utf-8")
                      and f"`commands/{n}.md`" in (SHIMS / f"{n}.md").read_text(encoding="utf-8")
                      and "$ARGUMENTS" in (SHIMS / f"{n}.md").read_text(encoding="utf-8")
                      and (SHIMS / f"{n}.md").read_text(encoding="utf-8").startswith("---\ndescription: \"")
                      for n in names if (SHIMS / f"{n}.md").is_file())
        expect("every command file has a shim in .claude/commands/ and every shim a command file; each names its file",
               names and names == sorted(p.stem for p in SHIMS.glob("*.md")) and shim_ok)
        expect("every shipped shim's SHA-256 is in SHIM_VERSIONS (add the new one when a shim changes; keep the old)",
               all(_sha(p.read_bytes()) in SHIM_VERSIONS for p in SHIMS.glob("*.md")))
        sf2 = td / "agentlaunch" / ".claude" / "settings.local.json"
        saved_shims = SHIMS
        globals()["SHIMS"] = sf2.parent / "commands"
        try:
            (sf2.parent / "commands").mkdir(parents=True)
            for p in saved_shims.glob("*.md"):
                (sf2.parent / "commands" / p.name).write_bytes(p.read_bytes())
            plan = shim_plan(sf2)
        finally:
            globals()["SHIMS"] = saved_shims
        expect("installed where the shims already live (a session started in the agent folder), they are the same files",
               plan and all(st == "same" for _, _, st in plan))

        # the shipped settings of this repository, and the step-aside
        shipped = REPO / ".claude" / "settings.json"
        sd = read_settings(shipped)[0] if shipped.is_file() else None
        cmds = [e["command"] for e in our_entries(sd or {})]
        expect("the repository ships .claude/settings.json with two guarded --shipped entries: PreToolUse for "
               "Read|Grep|Glob|Bash, PostToolUse (--post) for Bash",
               cmds == [SHIPPED_COMMAND, SHIPPED_POST_COMMAND] and all("--shipped" in c and c.endswith("|| true")
                                                                       and "$CLAUDE_PROJECT_DIR" in c for c in cmds)
               and [(e["event"], e["matcher"]) for e in our_entries(sd)] == [("PreToolUse", MATCHER), ("PostToolUse", "Bash")])
        proj = td / "proj"
        sf = proj / ".claude" / "settings.local.json"
        copy_hook = td / "copy" / "tools" / "context_hook.py"
        copy_hook.parent.mkdir(parents=True)
        copy_hook.write_bytes(HERE.read_bytes())
        saved = os.environ.get("CLAUDE_PROJECT_DIR")
        os.environ["CLAUDE_PROJECT_DIR"] = str(proj)

        def with_pre(group):
            write_settings(sf, {"hooks": {"PreToolUse": [group], "PostToolUse": [entry(model, post=True)]}})

        def status_ev(session):
            return {**ev("Bash", session=session, command=f"python3 gen/status.py --magpie-root {model}"),
                    "tool_response": resp(tok["v"])}
        try:
            tok["v"] = "eeeeeeeeeeee"
            install(sf, model)
            aside = hook(ev("Read", session="s6", file_path="index/x"), shipped=True)
            aside_post = run(json.dumps(status_ev("s6")), None, st, idx, shipped=True, token_fn=lambda: tok["v"], post=True)
            with_pre(entry(td / "gone"))
            stale1 = hook(ev("Read", session="s7", file_path="index/x"), shipped=True)
            stale2 = hook(ev("Read", session="s7", file_path="index/x"), shipped=True)
            with_pre({**entry(model), "matcher": "Read"})
            stale3 = hook(ev("Bash", session="s8", command="ls"), shipped=True)
            with_pre({"matcher": MATCHER, "hooks": [{"type": "command", "command": command_for(
                "/gone/tools/context_hook.py", str(model))}]})
            missing_hook = hook(ev("Read", session="s12", file_path="index/x"), shipped=True)
            with_pre({"matcher": MATCHER, "hooks": [{"type": "command", "command": command_for(str(copy_hook), str(model))}]})
            other_copy = hook(ev("Read", session="s13", file_path="index/x"), shipped=True)
            with_pre({"matcher": MATCHER, "hooks": [{"type": "command", "command": hook_command(model, post=True)}]})
            wrong_event = hook(ev("Read", session="s14", file_path="index/x"), shipped=True)
            install(sf, model)
            d0 = read_settings(sf)[0]
            del d0["hooks"]["PostToolUse"]
            write_settings(sf, d0)
            pre_only = hook(ev("Read", session="s15", file_path="index/x"), shipped=True)
            pre_only_post = run(json.dumps(status_ev("s15")), None, st, idx, shipped=True, token_fn=lambda: tok["v"], post=True)
            install(sf, model)
            d0 = read_settings(sf)[0]
            d0["hooks"]["PostToolUse"][0]["matcher"] = "Read"
            write_settings(sf, d0)
            narrow_post = run(json.dumps(status_ev("s16")), None, st, idx, shipped=True, token_fn=lambda: tok["v"], post=True)
            install(sf, model)
            plain = hook(ev("Read", session="s9", file_path="index/x"))
            write_settings(sf, {"hooks": {"PreToolUse": [{"matcher": MATCHER, "hooks": [
                {"type": "command", "command": SHIPPED_COMMAND}]}]}})
            shipped_form = hook(ev("Read", session="s10", file_path="index/x"), shipped=True)
            shipped_form_state = installed(sf, model)
            uninstall(sf)
            acts = hook(ev("Read", session="s6", file_path="index/x"), shipped=True)
            os.environ.pop("CLAUDE_PROJECT_DIR", None)
            no_proj = run(json.dumps({"session_id": "s11", "tool_name": "Read", "tool_input": {"file_path": str(idx / "x")}}),
                          td / "model", st, idx, shipped=True, token_fn=lambda: tok["v"])
        finally:
            if saved is None:
                os.environ.pop("CLAUDE_PROJECT_DIR", None)
            else:
                os.environ["CLAUDE_PROJECT_DIR"] = saved
        fix = f"{HOOK_CMD} --install --settings {shlex.quote(str(sf))}"
        expect("a shipped run steps aside, before and after a call, when the launch folder holds installed entries that "
               "would run, and acts when there are none",
               aside == "" and aside_post == "" and not state_file("s6", model, st).exists()
               and "no run of the status command" in said(acts))
        expect("an installed entry whose root is gone does not make it step aside: it acts, and says once which command "
               "repairs the entry and which removes it",
               "no run of the status command" in said(stale1) and fix in said(stale1) and str(td / "gone") in said(stale1)
               and f"--uninstall --settings {shlex.quote(str(sf))}" in said(stale1) and not any("/" + Path(n).stem in said(stale1) for kv in RETIRED_SHIMS.items() for n in kv)
               and f"--magpie-root {shlex.quote(str(model))}" in said(stale1)
               and stale2 == "")
        expect("so does an installed entry whose matcher misses a tool, on any call of the four tools",
               fix in said(stale3) and "matcher" in said(stale3) and f"--magpie-root {shlex.quote(str(model))}" in said(stale3))
        expect("and one whose hook file is missing, or is another copy of this hook (another checkout), or whose command "
               "is listed under the other event",
               "does not exist" in said(missing_hook) and "another copy of this hook" in said(other_copy)
               and str(copy_hook) in said(other_copy) and "is listed under PreToolUse" in said(wrong_event))
        expect("an install of the previous version (PreToolUse alone): the shipped PreToolUse steps aside, the shipped "
               "PostToolUse records on the installed entry's root, and says once that the entry is stale",
               pre_only == "" and "no PostToolUse entry" in said(pre_only_post)
               and load(state_file("s15", model, st)).get("token") == tok["v"])
        expect("an installed PostToolUse entry whose matcher misses Bash: the shipped PostToolUse records and says so",
               "PostToolUse matcher" in said(narrow_post) and load(state_file("s16", model, st)).get("token") == tok["v"])
        expect("a run that is not shipped never steps aside; a shipped-form entry in the local settings is neither an "
               "install to step aside for nor a stale one; without a project folder a shipped run acts",
               "no run of the status command" in said(plain)
               and "no run of the status command" in said(shipped_form) and "--install" not in said(shipped_form)
               and shipped_form_state[0] == 1 and "not installed" in shipped_form_state[1]
               and "no run of the status command" in said(no_proj))
        expect("a matcher covers the four tools when it is their list, '*' or empty; a broken regex covers nothing",
               covers(MATCHER) and covers("*") and covers("") and covers(".*") and not covers("Read")
               and not covers("Read|Grep|Glob") and not covers("(") and not covers(3)
               and covers("Bash", ("Bash",)) and not covers("Read", ("Bash",)))

        # the behavioural harness's control arm: the hub sentences it takes out must be the hub's own
        sys.path.insert(0, str(HERE.parent))
        import behave_context
        hub = (REPO / "AGENT.md").read_text(encoding="utf-8")
        try:
            ctrl, cut = behave_context.control_hub(hub), behave_context.hook_sentences(hub)
        except behave_context.SetupError as err:
            ctrl, cut = "", str(err)
        offer = [x for x in re.split(r"(?<=\.)\s+(?=[A-Z])", " ".join(hub.split())) if "context_hook.py --install`" in x]
        expect("the hub's offer to install this hook begins with `Only in Claude Code`: no other program runs it",
               len(offer) == 1 and offer[0].startswith("Only in Claude Code"))
        expect("the behavioural control hub can be built from AGENT.md: the context rule, the hook sentences and the "
               "context bullet are taken out, and nothing else",
               ctrl and "context_hook.py" in cut and "context_hook.py" not in ctrl and "Run it again" not in ctrl
               and "- **context.**" not in ctrl and "\n- **gams" in ctrl
               and len(hub) - len(ctrl) < 2500)
    print(f"{ok}/{total} checks passed")
    return 0 if ok == total else 1


def _admin(argv: list[str]) -> bool:
    """One of the commands with documented exit codes (or a misspelt abbreviation of one), or --help."""
    return any(x in ("-h", "--help") or (len(x) > 4 and any(f.startswith(x.split("=", 1)[0]) for f in ADMIN_FLAGS))
               for x in argv)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    admin = _admin(argv)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                 allow_abbrev=False)
    ap.add_argument("--magpie-root", type=Path, help="the model root to check (default: as gen/status.py finds it)")
    ap.add_argument("--on-change", choices=("context", "deny"), default="context",
                    help="how a change is told: with the result (context, the default) or by refusing the call once (deny)")
    ap.add_argument("--shipped", action="store_true", help="run from the repository's own .claude/settings.json")
    ap.add_argument("--post", action="store_true", help="the PostToolUse hook: record the token a status run printed")
    ap.add_argument("--install", action="store_true", help="merge the hook entry into a settings file")
    ap.add_argument("--installed", action="store_true", help="say whether the settings file holds the current entry")
    ap.add_argument("--uninstall", action="store_true", help="remove this hook's entries from a settings file")
    ap.add_argument("--settings", type=Path, help="the settings file (default: <model root>/.claude/settings.local.json)")
    ap.add_argument("--state-dir", type=Path, help=argparse.SUPPRESS)      # for tests
    ap.add_argument("--index-dir", type=Path, help=argparse.SUPPRESS)      # for tests
    ap.add_argument("--self-test", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit as stop:
        return int(stop.code or 0) if admin else 0   # as a hook, a bad flag must not block a call
    if a.self_test:
        try:
            return self_test()
        except Exception as err:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            print(f"context_hook: the self-test raised {type(err).__name__}: {err}", file=sys.stderr)
            return 1
    if a.install or a.installed or a.uninstall:
        try:
            root = a.magpie_root.resolve() if a.magpie_root else None
            stands = model_root.default_root(REPO, root)
            if root is None and is_model(stands) and stands != model_root.home(REPO):
                root = stands                  # through a link: the entry names the model it is for, wherever the session goes
            target = a.settings or stands / ".claude" / "settings.local.json"
            warning = model_root.elsewhere(stands, a.magpie_root or a.settings)
            if warning:
                print(warning, file=sys.stderr)
            rc, msg = (uninstall(target) if a.uninstall else installed(target, root, a.on_change) if a.installed
                       else install(target, root, a.on_change))
        except Exception as err:  # noqa: BLE001
            print(f"context_hook: error: {type(err).__name__}: {err}", file=sys.stderr)
            return 2
        print(msg)
        return rc
    bad = None
    try:
        raw = sys.stdin.buffer.read()
        try:
            stdin = raw.decode("utf-8")
        except UnicodeDecodeError as err:
            stdin, bad = raw.decode("utf-8", "replace"), f"standard input is not UTF-8 ({err.reason} at byte {err.start})"
    except BaseException as err:  # noqa: BLE001
        stdin, bad = "", f"standard input cannot be read ({type(err).__name__})"
    out = run(stdin, a.magpie_root.resolve() if a.magpie_root else None, a.state_dir,
              (a.index_dir or INDEX_DIR), a.on_change, a.shipped, post=a.post, bad_input=bad)
    if out:
        sys.stdout.write(out + "\n")
    return 0  # the hook's exit code


if __name__ == "__main__":
    if _admin(sys.argv[1:]):
        sys.exit(main())                       # the documented exit codes
    try:
        code = main()
    except Exception:  # noqa: BLE001 - as a hook, never a blocking exit code
        code = 0
    sys.exit(code)
