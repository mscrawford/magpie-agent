# /bootstrap

First-time setup of a fresh checkout of this repository. Every step is safe to repeat; skip a step whose check
already passes. Ask before each step that writes outside the agent folder or uses the network.

## 1. Find the agent folder and the model root

The agent folder is the one that holds `gen/status.py`, inside the model checkout (the folder with `main.gms`),
normally as `magpie-agent/`. Run every command below from the model root (the hub's "Where you are"). Check that
`python3` runs.

When the agent folder is not `magpie-agent/` in the model root, write its path in place of `magpie-agent` in each
command, and add `--magpie-root .` to those of `gen/status.py`, `gen/pins.py`, `tools/deploy_hub.py` and
`tools/context_hook.py` (the hub's section "The status command"). Where `magpie-agent` is a link to that folder, no
command needs this: each one takes the model you stand in.

The session's launch folder is where Claude Code reads its project settings and commands: normally the model root, or
the agent folder when the session was started there.

## 2. Deploy the copies of the hub

The hub is loaded from its copies in the model root, so they must match the hub at the agent folder's HEAD. Claude Code
loads `CLAUDE.md`. OpenCode loads `AGENTS.md` and not `CLAUDE.md`, so it needs that copy. First look, which writes
nothing:

```bash
python3 magpie-agent/tools/deploy_hub.py --check
```

It prints one line for each of `AGENT.md`, `CLAUDE.md` and `AGENTS.md`, with what a run would do. `AGENTS.md: not there`
is no error: an install made before the hub had this copy lacks it. Exit code 1 only means that a run would change
something. Tell the user what it printed. When a line says `MOVES`, ask before you go on: name the file, and say
that a run moves it aside unchanged and that lines of the user's own in it then no longer load. The script cannot tell an
old hub from one with the user's lines. Then deploy:

```bash
python3 magpie-agent/tools/deploy_hub.py
```

It writes the hub of the agent folder's last commit, not of its working tree. It deletes nothing and writes over nothing:
it moves what stood there into `magpie-agent.moved-files/` in the model root, a folder that git ignores, and leaves an
`AGENTS.md` that is not a copy of the hub. Relay each line. The
last one starts with `done:`; on `STOP` or `NOT DONE`, tell the user what it says and go on only when it is solved. A
user who wants one file left alone can have the others written: name them after the command (`CLAUDE.md AGENTS.md`).

When it says that OpenCode loads the user's own `AGENTS.md` and not the hub, tell them so. Offer this remedy, theirs to
make: a line at the top of their `AGENTS.md`, "Before you answer, read the file AGENT.md in this folder completely and
follow it." Say that this remedy is not tried.

`/magpie-update` runs the same command, and the status command's `hub` line reports a copy of another version. A tool
that loads another file name needs its own copy, which neither of them refreshes.

## 3. Install the context hook and the command shims (Claude Code)

Only for Claude Code: in any other program, skip to step 4.

The hub's context rule (the `context` line) is enforced by a hook: before each Read, Grep, Glob or Bash call that
touches `index/`, `tools/context_hook.py` computes the context token, and when the tree changed under the session it
tells the agent, once, to run the status command; after a Bash call that ran the status command, it records the
token the run printed. The shims in `.claude/commands/` make this repository's commands
(`/trace`, `/explain` and the others) known to Claude Code, which answers a typed `/name` it does not know with
"Unknown command". For a session started in the agent folder, inside the model root, both are in place already
(`.claude/settings.json`, `.claude/commands/`): skip to step 4.

Otherwise the hook entry goes into the launch folder's `.claude/settings.local.json` and the shims into its
`.claude/commands/`. First check what is there:

```bash
python3 magpie-agent/tools/context_hook.py --installed
```

It names the settings file and says whether the hook is
installed, stale or absent, and which shims are missing. To install, or to repair a stale install, ask the user
(it writes outside the agent folder), then run

```bash
python3 magpie-agent/tools/context_hook.py --install
```

When the session was started in the agent folder and the model is elsewhere, add
`--settings <agent folder>/.claude/settings.local.json` to both commands (this repository's git ignores that file). The
install refuses a model root without `main.gms` and `modules/` (exit 2). It merges two entries into the settings file
(PreToolUse for Read, Grep, Glob and Bash; PostToolUse for Bash) and leaves every other setting and hook as it is,
including a hook of the user's own that runs this file in another form, the file's indent and a timeout the user set on
an entry; run twice, it installs once and does not rewrite the file. A shim whose name is taken by a file this tool did
not write (the user's own, or an edited copy) is left alone, and the command says so: tell the user that `/<name>` then
runs that file. Relay what it prints. The hook and the shims take effect in the next session. To remove them,
`python3 magpie-agent/tools/context_hook.py --uninstall` with the same flags.

## 4. Keep the agent out of the model repository

The copies, the agent folder and the files of step 3 are not part of the model (the hub's "This repository is public").
Check how the model repository sees them:

```bash
git status --short --ignored -- AGENT.md CLAUDE.md AGENTS.md magpie-agent .claude
```

Lines starting `??` mean git offers them for commit. Offer to add these lines to the model repository's exclude file:
`/AGENT.md`, `/CLAUDE.md`, `/AGENTS.md` (only when it is a copy of the hub), `/magpie-agent` (without a final slash, so that a link is
matched too), and one line for each
file step 3 wrote in the model root, as a path from the model root (`/.claude/settings.local.json`,
`/.claude/commands/trace.md` and so on). Never exclude all of `/.claude/`: it may hold files the user commits. The
exclude file is local and never committed, unlike the model's `.gitignore`. Write it only when the user agrees. Find it
with

```bash
git rev-parse --path-format=absolute --git-path info/exclude
```

in the model root (git 2.31 or later; on older git, `git rev-parse --git-path info/exclude`, whose path is relative to
the model root). In the agent folder the same command names the agent repository's own exclude file. Then rerun the
`git status` check above: the excluded paths now start `!!`. When `.claude/` also holds a file of the user's own, a line
`?? .claude/` stays, which is right: that file is still offered for commit
(`git status --short --untracked-files=all -- .claude` names it).

## 5. Run the status command

Run the status command as the hub's section "The status command" says (with `--personal` only by its first
paragraph) and tell the user what it says. On a fresh checkout
it builds the GAMS index, or says why it did not. These lines need a step of their own:

- `r` ABSENT with no package clones: step 6.
- `clones` with not every clone matching: run `python3 magpie-agent/gen/pins.py` and follow it.
- `input` with no data on disk: step 6, before the clones.

## 6. Clone the R packages, if the user agrees

The clones need the network, so explain what they are for and run them only on the user's word. `rules/package_clones.md`
says which lockfile each script follows.

If the `input` line found no data on disk, the data come first: the versions to clone stand in `input/renv.lock`, which
comes with the data, and without a lockfile both commands below stop. When the model holds
`scripts/start/download_data.R`, give the user `Rscript scripts/start/download_data.R`, theirs to run in the model
folder: do not run it. Otherwise ask how they download input data. Tell them what it changes. It deletes the old input
files before it downloads the new ones, so a download that fails leaves the model without those inputs. It
rewrites `input/info.txt`, and the R sections of `core/sets.gms`, of some module realizations' `sets.gms` files and
of `main.gms` (read `download_and_update` for the list), so uncommitted edits in those sections are lost too.
Wait until they say that the download is done. If they do not want the data now, skip the clones and go on with "When it is done".

With a lockfile in place, clone:

```bash
python3 magpie-agent/preproc/scripts/clone_packages.py    # preprocessing packages -> preproc/.cache/sources/
python3 magpie-agent/gen/sync_magpie4_clone.py            # magpie4 -> .cache/sources/magpie4/
```

When the agent folder is elsewhere, put `MAGPIE_DIR=<absolute path of the model root>` in front of the first, and give
the second `--renv-lock input/renv.lock` (or `renv.lock` when the model has no `input/renv.lock`): it finds the model
only as the folder that holds the agent folder. Where `magpie-agent` in the model root is a link, both find the model
you stand in.

Then run the status command again: it builds the R index from the new clones. Relay its `r` and `clones` lines. If the
magpie4 clone still does not match, run `python3 magpie-agent/gen/pins.py` and follow it (`--full` names the clone
commands): it judges magpie4 against the checkout's own library, which the clone script follows only when given
`--renv-lock`.

Without clones the agent still answers about the GAMS code; it cannot cite R source.

## What bootstrap never does

- Start R in the model root or a run folder (the hub's "Sources outside the model"). The status command starts R
  itself, safely.
- Commit or push, in either repository. Leave every commit to the user (the hub's "This repository is public").
- Replace a settings file or a command file of the user's own: the hook install merges its two entries, and leaves
  a shim out where the user's file has its name.

## When it is done

Tell the user what was deployed, which files were moved and to what names, what was installed (and that it takes effect in the next session), what the status
command said, and which steps were skipped and why. Point them to `/guide`.
