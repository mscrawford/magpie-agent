# /bootstrap

First-time setup of a fresh checkout of this repository. Every step is safe to repeat; skip a step whose check
already passes. Ask before each step that writes outside this folder or uses the network.

## 1. Find the agent folder and the model root

The agent folder is the one that holds `gen/status.py`, inside the model checkout (the folder with `main.gms`),
normally as `magpie-agent/`. Run every command below from it (the hub's "Where you are"). Check that `python3` runs.

Below, `<root>` stands for the model root: `..` when the model is the folder above this one, or else the folder
the user gave, which every command that takes it gets as `--magpie-root <root>` (the hub's section "The status
command"). Write each command with the real path in place of `<root>`, quoted if it holds spaces.

The session's launch folder is where Claude Code reads its project settings and commands: normally `<root>`, or this
folder when the session was started here.

## 2. Deploy the two copies of the hub

The hub is loaded from its copies in the model root, so they must match the hub at this folder's HEAD. First compare:

```bash
git show HEAD:AGENT.md | cmp - <root>/AGENT.md; git show HEAD:AGENT.md | cmp - <root>/CLAUDE.md
```

If a copy exists and differs, it may be an older hub or a file of the user's own: tell the user and ask before you
replace it. Then deploy and check. The copies are written from the commit, not the working tree (a file with conflict
markers, or an edit of the user's, must not become the hub), each through a new file, so that a failed `git show`
leaves the copy as it was. A copy that is a symbolic link and equals the hub at HEAD is left as it is (a new file
would replace the link):

```bash
[ -z "${GIT_DIR:-}${GIT_WORK_TREE:-}" ] && [ ! -e main.gms ] && [ -e gen/status.py ] && p="$(git rev-parse --show-prefix 2>/dev/null)" && [ -z "${p}" ] && case "${PWD##*/}" in magpie-agent.old-layout-*) false;; esac || { echo SKIP; false; } && { [ <root> != .. ] || [ ../main.gms -ef "${PWD%/*}/main.gms" ] || { echo "STOP: .. is not the model root that holds this folder: nothing deployed"; false; }; } && for f in <root>/AGENT.md <root>/CLAUDE.md; do if [ -L "${f}" ] && git show HEAD:AGENT.md | cmp -s - "${f}"; then echo "${f}: a link to the hub: left as it is"; elif git show HEAD:AGENT.md > "${f}.new"; then mv "${f}.new" "${f}" && echo "${f}: deployed"; else rm -f "${f}.new"; echo "${f}: not deployed, left as it was"; fi; done
git show HEAD:AGENT.md | cmp - <root>/AGENT.md && git show HEAD:AGENT.md | cmp - <root>/CLAUDE.md && echo "copies match"
```

The block is `/magpie-update`'s step 3; on `SKIP` or `STOP`, do what that command's steps 1 and 3 say. No tool
reports a copy that has drifted from the hub; `cmp` is the check. A tool that loads another file name needs its own
copy, which `/magpie-update` will not refresh.

## 3. Install the context hook and the command shims (Claude Code)

The hub's context rule (the `context` line) is enforced by a hook: before each Read, Grep, Glob or Bash call that
touches `index/`, `tools/context_hook.py` computes the context token, and when the tree changed under the session it
tells the agent, once, to run the status command; after a Bash call that ran the status command, it records the
token the run printed. The shims in `.claude/commands/` make this repository's commands
(`/trace`, `/explain` and the others) known to Claude Code, which answers a typed `/name` it does not know with
"Unknown command". For a session started in this folder, with the model at `..`, both are in place already
(`.claude/settings.json`, `.claude/commands/`): skip to step 4.

Otherwise the hook entry goes into the launch folder's `.claude/settings.local.json` and the shims into its
`.claude/commands/`. First check what is there:

```bash
python3 tools/context_hook.py --installed --magpie-root <root>
```

(leave out `--magpie-root` when `<root>` is `..`). It names the settings file and says whether the hook is
installed, stale or absent, and which shims are missing. To install, or to repair a stale install, ask the user
(it writes outside this folder), then run

```bash
python3 tools/context_hook.py --install --magpie-root <root>
```

When the session was started in this folder and the model is elsewhere, add `--settings .claude/settings.local.json`
to both commands (this repository's git ignores that file). The install refuses a `<root>` without `main.gms` and
`modules/` (exit 2). It merges two entries into the settings file (PreToolUse for Read, Grep, Glob and Bash;
PostToolUse for Bash) and leaves every other setting and hook as it is, including a hook of the user's own that
runs this file in another form, the file's indent and a timeout the user set on an entry; run twice, it installs
once and does not rewrite the file. A shim whose
name is taken by a file this tool did not write (the user's own, or an edited copy) is left alone, and the command
says so: tell the user that `/<name>` then runs that file. Relay what it prints. The hook and the shims take effect in the next session. To remove them,
`python3 tools/context_hook.py --uninstall` with the same flags.

## 4. Keep the agent out of the model repository

The copies, this folder and the files of step 3 are not part of the model (the hub's "This repository is public").
Check how the model repository sees them:

```bash
git -C <root> status --short --ignored -- AGENT.md CLAUDE.md magpie-agent .claude
```

Lines starting `??` mean git offers them for commit. Offer to add these lines to the model repository's exclude
file: `/AGENT.md`, `/CLAUDE.md`, `/magpie-agent/`, and one line for each file step 3 wrote in `<root>`, as a path from
the model root (`/.claude/settings.local.json`, `/.claude/commands/trace.md` and so on). Never exclude all of
`/.claude/`: it may hold files the user commits. The exclude file is local and never committed, unlike the model's
`.gitignore`. Write it only when the user agrees. Find it with

```bash
git -C <root> rev-parse --path-format=absolute --git-path info/exclude
```

(git 2.31 or later). Without `--path-format=absolute` git prints the path relative to `<root>`, and read from this
folder with `<root>` as `..` it names the agent repository's own exclude file. On older git, put `<root>/` in front
of what `git -C <root> rev-parse --git-path info/exclude` prints when it is relative. Then rerun the `git status`
check above: the excluded paths now start `!!`. When `.claude/` also holds a file of the user's own, a line `??
.claude/` stays, which is right: that file is still offered for commit (`git -C <root> status --short
--untracked-files=all -- .claude` names it).

## 5. Run the status command

Run the status command as the hub's section "The status command" says (with `--personal` only by its first
paragraph, and `--magpie-root <root>` unless `<root>` is `..`) and tell the user what it says. On a fresh checkout
it builds the GAMS index, or says why it did not. These lines need a step of their own:

- `r` ABSENT with no package clones: step 6.
- `clones` with not every clone matching: run `python3 gen/pins.py` (with `--magpie-root <root>` unless `<root>` is
  `..`) and follow it.
- `input` with no data on disk: step 6, after the clones.

## 6. Clone the R packages, if the user agrees

The clones need the network, so explain what they are for and run them only on the user's word. `rules/package_clones.md`
says which lockfile each script follows.

```bash
python3 preproc/scripts/clone_packages.py    # preprocessing packages -> preproc/.cache/sources/
python3 gen/sync_magpie4_clone.py            # magpie4 -> .cache/sources/magpie4/
```

When `<root>` is not `..`, run the first as `MAGPIE_DIR=<root> python3 preproc/scripts/clone_packages.py`, and give
the second `--renv-lock <root>/input/renv.lock` (or `<root>/renv.lock` when the model has no `input/renv.lock`): it
finds the model only as `..`.

Then run the status command again: it builds the R index from the new clones. Relay its `r` and `clones` lines. If the
magpie4 clone still does not match, run `python3 gen/pins.py` and follow it (`--full` names the clone commands): it
judges magpie4 against the checkout's own library, which the clone script follows only when given `--renv-lock`.

If the `input` line found no data on disk, the `r` line of this second run names how input data is fetched. That
command runs in the model folder, so it is the user's to run: give it to them and do not run it.

Without clones the agent still answers about the GAMS code; it cannot cite R source. If the user declines the clones
and the `input` line found no data, no line names how input data is fetched: when the model tree holds
`scripts/start/download_data.R`, give them `Rscript scripts/start/download_data.R`, theirs to run in the model
folder; otherwise ask how they download input data. Tell them what it changes. It deletes the old input files
before it downloads the new ones, so a download that fails leaves the model without those inputs (read
`download_distribute` in the `gms` clone, which `download_and_update` in `scripts/start_functions.R` calls). It
rewrites `input/info.txt`, and the R sections of `core/sets.gms`, of some module realizations' `sets.gms` files and
of `main.gms` (read `download_and_update` for the list), so uncommitted edits in those sections are lost too.

## What bootstrap never does

- Start R in the model root or a run folder (the hub's "Sources outside the model"). The status command starts R
  itself, safely.
- Commit or push, in either repository. Leave every commit to the user (the hub's "This repository is public").
- Replace a settings file or a command file of the user's own: the hook install merges its two entries, and leaves
  a shim out where the user's file has its name.

## When it is done

Tell the user what was deployed, what was installed (and that it takes effect in the next session), what the status
command said, and which steps were skipped and why. Point them to `/guide`.
