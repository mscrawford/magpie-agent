# magpie-agent

An agent for AI coding assistants that work with the MAgPIE land-use model. It answers questions about the code in
your own MAgPIE checkout, across three code bases: the R preprocessing that makes the input data (madrat and the mr*
packages), the GAMS model, and the magpie4 package that writes `report.mif`.

**Status: version 2.1.0, the lean layout.** It replaces the documentation system of 1.1.0. See [CHANGELOG.md](CHANGELOG.md) and [DECISIONS.md](DECISIONS.md).

## What it does, and what it does not

The hub, `AGENT.md`, tells the assistant how to work. It reads the code before it answers, cites `file:line` for each
claim read in code and says when a claim is inferred, leads with what a default run does, and says what it did not
check. An index built from your own tree locates things; the code proves them. The hub and rules hold no facts about
the tree.

It does not:

- use the web at answer time: a fetched page is not the version you run;
- commit or push, in the model repository or in this one;
- update itself or clone packages unless you ask;
- start R in the model root or a run folder;
- ship notes: notes are yours and stay local.

## Setup

You need `git` and `python3`. The R index also needs `Rscript` on your `PATH`, with the packages its scripts load
(`jsonlite` among them) in the R library outside renv. On Windows neither the R nor the magpie4 index is built in this release; their lines say ABSENT.

1. Clone this repository into the root of your MAgPIE checkout (the folder that holds `main.gms`):

   ```bash
   cd <magpie-root>
   git clone https://github.com/mscrawford/magpie-agent.git magpie-agent
   ```

2. Deploy the hub. The assistant loads it from a copy in the model root: Claude Code loads `CLAUDE.md`, and OpenCode
   loads `AGENTS.md` and not `CLAUDE.md`. In the model root, look first. This writes nothing:

   ```bash
   python3 magpie-agent/tools/deploy_hub.py --check
   ```

   If it says that a run MOVES a file of your own, copy the rules in it that Claude Code must still load into
   `CLAUDE.local.md` first: it then loads the hub and no longer your `CLAUDE.md`. Then deploy:

   ```bash
   python3 magpie-agent/tools/deploy_hub.py
   ```

   It writes `AGENT.md`, `CLAUDE.md` and `AGENTS.md`, and says what it did with each. It deletes nothing and writes over
   nothing: what stood there before is moved, unchanged, into `magpie-agent.moved-files/` in the model root, a folder that
   git ignores. A link to the hub stays. `--check` writes nothing, and exits 1 when a run
   would change something. A tool that loads another file name needs its own copy.

   An `AGENTS.md` of your own stays where it is. OpenCode then gets your file and not the hub. To get both, add this line
   at the top of your `AGENTS.md`: "Before you answer, read the file AGENT.md in this folder completely and follow it."
   This remedy is not tried.

3. Start your assistant in the model root and ask: "Read magpie-agent/commands/bootstrap.md and follow it." These words
   work in every program. In Claude Code `/bootstrap` does the same once the command shims are in place; before that it
   answers "Unknown command". To put them there first (the loop skips a file of your own of the same name):

   ```bash
   mkdir -p .claude/commands && for f in magpie-agent/.claude/commands/*.md; do
     [ -e ".claude/commands/${f##*/}" ] || cp "$f" .claude/commands/; done
   ```

   `/bootstrap` is safe to repeat, and it asks before each step that writes outside `magpie-agent/` or uses the network.
   It checks the copies of the hub. For Claude Code it installs the context hook (`tools/context_hook.py`: when the tree
   changes under a session, the next read of the index is told to run the status command; a status run counts once its
   output has shown the context line; it fails open: on an error of its own it lets the call through, and says so once
   in the session), merged into the model root's `.claude/settings.local.json` beside your own settings, and the command
   shims; `python3 magpie-agent/tools/context_hook.py --uninstall` removes both. It offers to keep the agent out of the
   model repository by adding the lines below, and one line per file the hook install wrote, to the file that
   `git rev-parse --path-format=absolute --git-path info/exclude` names (run in the model root; git 2.31 or later; on
   older git, `git rev-parse --git-path info/exclude`); that file is local and never committed, unlike the model's
   `.gitignore`. It runs the status command. It offers to clone the R packages (`preproc/scripts/clone_packages.py`,
   `gen/sync_magpie4_clone.py`).

   ```
   /AGENT.md
   /CLAUDE.md
   /AGENTS.md
   /magpie-agent
   ```

   `/AGENTS.md` belongs there only when it is a copy of the hub, not a file of your own.

Without package clones the agent answers about the GAMS code but cannot cite R source.

## Coming from the old layout

If `magpie-agent/` is a clone of the old layout (`core_docs` is in it), the old layout's own
start-up pull brings the new layout in place where git can (no archive is left then). That session still follows the
old instructions, whose files are gone: start a new session. Where that pull stopped
part-way, the first session with the new hub offers the switch side by side and makes it on your word
(`rules/after_the_switch.md`): a fresh clone takes the name `magpie-agent`, and the old folder is moved aside,
unchanged, as `magpie-agent.old-layout-YYYYMMDD`, an archive that is yours to delete. If you have uncommitted edits to tracked files in `magpie-agent/`, or a file of
your own at a path the release adds, the old start-up pull does nothing and says nothing (with git's
`rebase.autoStash` set, it can leave conflicts): `git -C magpie-agent status --short` lists them. One case loses a file:
git overwrites a file of your own at such a path (`.claude/settings.json`, say) when your own ignore rules hide it, so
copy it elsewhere first. For the edits, run `git -C magpie-agent fetch origin main` and
ask the agent to follow `git -C magpie-agent show origin/main:rules/after_the_switch.md`.

If it reached the new layout by a pull, nothing has installed the context hook or the command shims. After the old
layout's start-up pull, the copies of the hub are already the new one (that start-up step copies `AGENT.md` to both
after it pulls): only the hook and the shims are missing, and in the next session the agent offers to install them.

The first update from 2.0.0 runs that version's `/magpie-update`, which knows two copies. It asks before it replaces one
that you edited, but does not keep the old one: copy it elsewhere first. At its end the `hub` line of the status command
says that `AGENTS.md` is missing, and names the command that adds it (not when you have an `AGENTS.md` of your own).

After a `git pull` of your own, the copies may still be the old hub; the status command's `hub` line says so. Then, from
the model root, deploy the hub (Setup, step 2, says what this does with a file of your own) and install the hook and the
shims, which makes `/bootstrap` known:

```bash
python3 magpie-agent/tools/deploy_hub.py
python3 magpie-agent/tools/context_hook.py --install
```

Then start a new session in the model root and run `/bootstrap`. The old layout also deployed `PREPROC_AGENT.md`
to the model root. The new layout does not read it: you can move it aside.

## Layout

| Path | What it holds |
|---|---|
| `AGENT.md` | The hub. It, `rules/` and the file of a command the user types are the only instructions; the command files apply the hub, and it governs everything else. |
| `rules/` | Rule files for GAMS conventions, madrat conventions, reading outputs, debugging infeasibility and GAMS errors, the index, package clones, notes, briefing another agent, a finished run, and the first session after the switch from the old layout. |
| `commands/` | One file per command. |
| `.claude/` | Claude Code wiring: `settings.json` runs the context hook for sessions started in this folder; `commands/` holds one shim per command, which `/bootstrap` also installs in the model root. |
| `agent/` | One stub, at the path where an old copy of the hub sends its sessions: it says how to replace that copy. |
| `gen/` | The status command, the choice of the model root (`gen/model_root.py`), the GAMS and magpie4 index generators, the lookup of one name in the GAMS index (`gen/lookup.py`), the pin checker (`gen/pins.py`) and the magpie4 clone script. |
| `index/` | The generated indexes, built per checkout. Git-ignored. |
| `tools/` | The script that writes the hub's copies in the model root (`deploy_hub.py`), the notes tool, the local-path gate, the tree-fact and dangling-reference checkers, the partition of the Markdown files into layers (`partition.py`, which gives the tree-fact checker its scan set), the delete manifest, the semantic-invariance checker, the checker mutation harness, the check that every command in these texts runs from the model root (`check_commands.py`), the context hook (`context_hook.py`), its exit test (`exit_test_context.py`) and its behavioural test harness (`behave_context.py`). |
| `preproc/scripts/` | The R-side scripts: package cloning, the R index build, the boundary map, liveness. Their tests are in `preproc/tests/`. |
| `notes/` | `notes/README.md`, on the personal notes store. No note is tracked. |
| `.cache/` | The magpie4 clone, its pin record (`magpie4_pin.json`) and cached GAMS index builds. Git-ignored. |
| `.github/` | The pull request template and the CI workflow. |

## The three prongs and the status command

The agent covers preprocessing (madrat and the mr* packages), the model (GAMS) and postprocessing (magpie4). Each
prong has an index built from pinned sources and a rule file.

`python3 magpie-agent/gen/status.py`, run from the model root as every command here, rebuilds any index that is missing
or stale; there is no separate build command. It prints one line each for `context`, `agent`, `gams`, `r`, `magpie4`,
`input`, `clones` and `notes`, and a `hub` line only when a copy of the hub in the model root is of another version or
`AGENTS.md` is missing beside it. The prong lines:

- `gams`: `index/gams/`. Fresh, restored from the cache, built, BUSY, NOT BUILT or FAILED.
- `r`: `index/r/`, built from the package clones. Fresh, built, BUSY, NOT BUILT, ABSENT or FAILED. ABSENT names the
  missing prerequisite and what to do.
- `magpie4`: `index/magpie4/`, built from the magpie4 clone (`gen/magpie4_index/`): which functions read each GDX
  symbol, as far as its parser follows them. Fresh, built, BUSY, NOT BUILT, ABSENT or FAILED, as `r`.

When the same agent folder is linked into two models, it still holds one GAMS index, that of the model asked last. So run
the status command in the model before each question.

A failed build exits with code 3 and names the indexes still served. `python3 magpie-agent/gen/status.py --help`
explains every state.

## Commands

| Command | What it does |
|---|---|
| `/explain <equation or symbol>` | What it does, read from the code |
| `/trace <symbol, file or report variable>` | Its chains upstream and downstream, across the three code bases |
| `/sync` | Runs the status command |
| `/magpie-update` | Pulls this repository, on request, redeploys the hub copies and repairs the context hook |
| `/bootstrap` | First-time setup |
| `/guide` | A short guide to the agent |

`/magpie-update` was `/update`, renamed because Claude Code's built-in `/restart` has the alias `update`. The old
shim `.claude/commands/update.md` (now `magpie-update.md`) is removed by `/bootstrap` and `/magpie-update` only where
this repository's tool wrote it and nobody edited it since. An edited old shim, or a file of your own of that
name, is left as it is; `python3 magpie-agent/tools/context_hook.py --installed` names it, since it clashes with the
built-in alias. If you update this repository by a plain `git pull`, nothing installs the renamed shim, so
`/magpie-update` may not exist yet: run `python3 magpie-agent/tools/context_hook.py --install` from the model root
(with the flags `/bootstrap` used), which installs it.

## Open models

The agent is text and Python scripts. A program that can load an instruction file, read files and run shell commands can
use it with a model that you serve yourself. Whether it helps such a model is not known yet. In one short trial (December
2026) Qwen3.8-Flash-Next answered five easy questions right with release 2.0.0. It also answered them right without the
agent, in less time.

- **Context: at least 64,000 tokens** (our estimate). The hub is about 8,000 tokens, and `/trace` loads about 25,000
  before any code. With a smaller context a server can cut off part of the hub without a word.
- **Ollama:** its default context can be 4,000 tokens, too little for the hub alone (its documentation). Set the length
  yourself, for example `OLLAMA_CONTEXT_LENGTH=64000`.
- **vLLM:** switch tool calls on with `--enable-auto-tool-choice` and `--tool-call-parser` (its documentation names the
  parser for your model). Without tool calls the model cannot read your code.
- **OpenCode** loads `AGENTS.md` from the model root, and not `CLAUDE.md` (measured with version 2.3.0). So the copy
  `AGENTS.md` must be there (Setup, step 2). It also loads your own `~/.config/opencode/AGENTS.md`: look there first when
  the model follows rules that are not the agent's. Set the context and output limits of your model in `opencode.json`.
  By default OpenCode runs shell commands without asking you (its documentation): set its permissions before you start.
- **Commands in plain words.** A `/` command can reach the model as plain text. Write instead: "Read
  magpie-agent/commands/trace.md and follow it for vm_land". The other commands are files in `magpie-agent/commands/` too.
- **The context hook works in Claude Code only.** It warns when the model tree changed after the status command ran. In
  another program, run `python3 magpie-agent/gen/status.py` again after each edit, pull or branch switch.
- **Check that the whole hub arrived.** Ask in a new session: "What are the first and the last heading of the MAgPIE
  instructions you were given?" The answer must be "MAgPIE agent" and "This repository is public".

## Personal notes

No note ships with this repository. When you correct the agent, it can write a short note with the code lines that
make it true. Notes are off by default: the tools read or write them only when a command is given
`--personal`, and the agent passes it only in a session that works for you. Notes live in `~/.magpie-agent/notes/`,
or in the git-ignored `notes/personal/` when the home directory cannot be written. See `notes/README.md`.

## Contributing

Open a pull request. The template asks you to declare an evidence tier up front: A (checked by a tool or a
generator's self-test), B (re-derived from the source, with `file:line` for every claim) or C (judgment). The hub
governs the rules and commands: a change that contradicts the hub must change the hub, and that needs its own review.

CI (`.github/workflows/checks.yml`) runs on every push and pull request: Index generator (portable suite), Pin status
tool, magpie4 clone script, Notes tool, No personal note is tracked, Status command, The model root, Lookup of one name in the GAMS
index, Copies of the hub, Context hook, Context check exit test (with its mutants), Dangling-reference checker, Command checker (its own
controls), Commands of the hub, rules, commands and README (run from the model root), Tree-fact checker, Partition
(every Markdown file on disk outside dot folders and old-layout leftovers), Delete manifest (its own checks), Delete
manifest (a file added without a rule fails), Semantic-invariance gate, Mutation tester (its own controls),
Preprocessing tests (gate detection, liveness), Path gate (its own controls), and No machine-specific path in a tracked
file. On `main` only, a second job, `release-lineage`, checks out the full history and fails unless it holds the commit
`O5_COMMIT` names: the last commit of the old layout on `main` (O5), from which the release must descend. It runs after
a push, so it reports a release outside O5's history, and prevents none: the release checklist's gate (DECISIONS.md),
`git merge-base --is-ancestor <O5> <release>` before the push, is what prevents one.

Write every command in these texts so that it runs from the model root, with this repository at `magpie-agent/`:
`python3 magpie-agent/tools/check_commands.py` runs each one there, in a fixture. The commands the scripts print come
from `gen/agent_commands.py`.

Shell blocks the agent is told to run (in `AGENT.md`, `rules/` and `commands/`) are pasted into Claude Code's Bash tool,
which on macOS runs bash 3.2 and can refuse (exit 126) a block in which a `$(...)` holds more than one command (seen in
a main session, not in a subagent's Bash tool). Write them so that every `$(...)` holds one plain command, with no `||`,
`&&`, `;`, pipe, brace group (`{ ...; }`) or nested `$(...)` inside (a braced variable, `${name}`, is fine); use no
backticks, arrays or process substitution (`<(...)`); call `command grep`, never a bare `grep` (the tool defines `grep`
as a shell function whose exit status under `-q -v` is wrong); brace every variable (`${name}`: zsh reads `$name:x` as a
modifier); and make each block run under both `/bin/bash` and `/bin/zsh`. In `commands/` and `.claude/commands/` write
no `$` followed by a digit (`awk '{print $1}'`): Claude Code replaces those with words of the command's arguments; `cut`
or a named variable does the same job. A user's shell may set `pipefail`, so end no pipeline whose status decides
anything in a stage that can stop reading early (`grep` with `-q`, `head`): the stage before it can die of SIGPIPE, and
the pipeline then fails; end it in an `awk` that reads all its input (`awk 'END {exit (NR > 0)}'` succeeds on empty
input). Give `mktemp` a template under `${TMPDIR:-/tmp}`: without one, macOS ignores `TMPDIR`, and Claude Code's sandbox
denies the folder it picks. Pipe nothing into `diff -`: in the sandbox `diff` cannot read a pipe
(`diff: -: Operation not permitted`), though `cmp -` and `awk ... -` can; compare a commit's file with a file on disk as
two blobs (`git -C magpie-agent diff HEAD:AGENT.md "$(git -C magpie-agent hash-object -w -- ../AGENT.md)"`). Test a
changed block by pasting it into the Bash tool itself, not only by running it from a script file, and with
`set -o pipefail` as well.

This repository is public. Before you push, run from the model root:

```bash
python3 magpie-agent/tools/check_local_paths.py --untracked
```

Without `--untracked` the gate scans tracked files only, and says how many untracked files it left out; `--files`
scans the files you name. Check commit messages by hand. Never
commit a secret or a machine-specific absolute path; write `<magpie-root>`, `~` or a relative path.

## Licence

AGPL-3.0 (the licence MAgPIE uses; MAgPIE's own license exception is not part of this repository's licence).
See [LICENSE](LICENSE).
