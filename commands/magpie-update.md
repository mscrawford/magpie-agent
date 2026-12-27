# /magpie-update

Update this repository, redeploy the hub's two copies in the model root, repair the context hook and the command
shims, and run the status command. Do it only when the user asks (the hub's section "The status command"). It uses
the network. `/magpie-update` was `/update` until that name clashed with an alias of a built-in Claude Code
command.

Below, `<root>` stands for the model root, as in `/bootstrap`: `..` when the model is the folder above this one, or
else the folder the user gave, which every command that takes it gets as `--magpie-root <root>`.

## 1. Check the repository's state

From the agent folder. Each block that runs git starts with the test of `rules/after_the_switch.md`: `GIT_DIR` and
`GIT_WORK_TREE` unset, no `main.gms` here, a file of the new layout, this folder the top of its own git work tree, and
not the archive the switch leaves (`magpie-agent.old-layout-*`). When the test fails, the block prints `SKIP` and runs
nothing else, for one of these reasons. In the model root (`main.gms` is here), `cd magpie-agent` and start again. In a
subfolder of the agent folder (`rules/`, say), go up to the agent folder and start again. In a folder of the old layout
(`core_docs` is here, `gen/status.py` is not), `/magpie-update` does not take it to the new one: follow
`rules/after_the_switch.md` instead, which puts a fresh clone beside the old folder and changes nothing in it. In the
archive, update nothing: tell the user that the archive is not to be run, and that the new folder is `magpie-agent`.
Otherwise stop, run no git command of this file (those in the prose included) but the reads named below, and tell the
user which reason holds: the agent folder has no `.git` of its own (a file copy inside a model checkout, say), so
`/magpie-update` cannot update it, and a git command here would act on the repository around it, the model's; `git` is
missing (`command -v git` prints nothing); a git command was interrupted part-way (neither `gen/status.py` nor
`core_docs` is here, and git's lock `.git/index.lock` may remain: show the user what `git status` and `git log --oneline
-1` print, which only read); git refuses the repository (it reports `dubious ownership` when another user owns the
folder: run `git status` to see git's own message, and show it to the user); or `GIT_DIR` or `GIT_WORK_TREE` is set in
the environment (`printenv GIT_DIR GIT_WORK_TREE` prints them), pointing git at another repository or work tree. The
same holds when the status command's `layout` line, or the hub's check, said `skipped`. When it said `switch` or
`unfinished`, follow `rules/after_the_switch.md` instead of this file; when it said `old-checkout`, ask the user which
branch to update.

```bash
[ -z "${GIT_DIR:-}${GIT_WORK_TREE:-}" ] && [ ! -e main.gms ] && [ -e gen/status.py ] && p="$(git rev-parse --show-prefix 2>/dev/null)" && [ -z "${p}" ] && case "${PWD##*/}" in magpie-agent.old-layout-*) false;; esac || { echo SKIP; false; } && echo "uncommitted:" && git status --porcelain && echo "branch: $(git rev-parse --abbrev-ref HEAD)" && echo "upstream: $(git rev-parse --abbrev-ref '@{u}' 2>&1)"
```

The branch `HEAD` means detached; the upstream is the branch it pulls from.

- Uncommitted changes: tell the user which files, and stop until they say what to do. Never stash, reset or discard
  them yourself. The user's notes in `notes/personal/` are ignored by git and a pull leaves them alone; `git clean
  -fdx` (or `-fdX`) deletes them: never run `git clean` in any form here.
- Detached, or no upstream: ask which branch to update. For `main`, with another branch or none checked out,
  run `git fetch origin main:main && git switch main` (the local `main` can still be the old layout); when git refuses,
  show its message and stop. With `main` itself checked out and no upstream, offer `git branch
  --set-upstream-to=origin/main main`.

Also compare the copies now, before the pull changes `AGENT.md`:

```bash
git show HEAD:AGENT.md | cmp - <root>/AGENT.md; git show HEAD:AGENT.md | cmp - <root>/CLAUDE.md
```

A copy that differs was edited in place or never deployed. Tell the user, and ask before step 3 replaces it.

## 2. Pull

```bash
[ -z "${GIT_DIR:-}${GIT_WORK_TREE:-}" ] && [ ! -e main.gms ] && [ -e gen/status.py ] && p="$(git rev-parse --show-prefix 2>/dev/null)" && [ -z "${p}" ] && case "${PWD##*/}" in magpie-agent.old-layout-*) false;; esac || { echo SKIP; false; } && git fetch && { git cat-file -e '@{u}:gen/status.py' 2>/dev/null || { echo "STOP: the upstream does not hold the new layout: nothing changed"; false; }; } && echo "will arrive:" && git log --oneline 'HEAD..@{u}' && git -c merge.autoStash=false merge --ff-only --no-overwrite-ignore '@{u}'
```

If nothing arrives, say so, and go on to step 3. On `STOP: the upstream does not hold the new layout`, the branch it pulls
from has no `gen/status.py` (the release was taken back, or it is another branch or a fork): tell the user, and run
nothing more of this file.

The merge only fast-forwards, and refuses, changing nothing, when a file is in its way: an uncommitted change to a
file the update changes, or an untracked or ignored file at a path the update brings (`--no-overwrite-ignore`: git
would otherwise overwrite an ignored file there without a word; `merge.autoStash=false`: a user's configuration could
otherwise stash their changes and leave conflicts). Git names the files; tell the user, and stop until they say what
to do. If it refuses because the branch has local commits the upstream lacks (`git log --oneline '@{u}..HEAD'` lists
them), a rebase or a merge is the way on. Both overwrite, without a word, an ignored file at a path the upstream adds
(one the user's own excludes ignore: `.git/info/exclude`, `core.excludesFile`); `--no-overwrite-ignore` keeps such a
file only in a fast-forward (git 2.54), and a branch with local commits merges by a merge commit. So first list the
paths the upstream adds that exist here already, as files, folders or links, or that need a folder where a file or
link is (this block only reads):

```bash
[ -z "${GIT_DIR:-}${GIT_WORK_TREE:-}" ] && [ ! -e main.gms ] && [ -e gen/status.py ] && p="$(git rev-parse --show-prefix 2>/dev/null)" && [ -z "${p}" ] && case "${PWD##*/}" in magpie-agent.old-layout-*) false;; esac || { echo SKIP; false; } && l="$(git -c core.quotePath=false diff --name-only --no-renames --diff-filter=A HEAD '@{u}')" && printf '%s\n' "${l}" | while IFS= read -r f; do d="${f}"; while :; do if [ -L "${d}" ] || { [ -e "${d}" ] && { [ "${d}" = "${f}" ] || [ ! -d "${d}" ]; }; }; then echo "in the way: ${d}"; fi; case "${d}" in */*) d="${d%/*}";; *) break;; esac; done; done | sort -u | awk '{print} END {if (NR > 0) {print "STOP: the upstream adds these paths, and they exist here"; exit 1} else print "nothing in the way"}'
```

On `STOP`, name the paths to the user and stop: they are the user's to move or delete, and the block can run again
after. On `nothing in the way`, ask the user: rebase the local commits onto the upstream (`git -c
rebase.autoStash=false rebase '@{u}'`: onto the upstream step 2 fetched, which the block checked; it refuses while
files are uncommitted, never stashing them), merge (`git -c merge.autoStash=false merge --no-overwrite-ignore
'@{u}'`), or leave the branch as it is. The block, not a flag, is what keeps the user's files: run it again before
either if anything was fetched since. If a rebase stops on a conflict, list the conflicted files (`git status`) and
stop again; `git rebase --abort` returns the branch to where it was. Resolve a conflict only when the user asks, and
show them the result.

## 3. Redeploy the copies

From the commit, not the working tree (a file with conflict markers, or an edit of the user's, must not become the
hub), each copy through a new file, so that a failed `git show` leaves the copy as it was. A copy that is a symbolic
link and equals the hub at HEAD is left as it is (a new file would replace the link):

```bash
[ -z "${GIT_DIR:-}${GIT_WORK_TREE:-}" ] && [ ! -e main.gms ] && [ -e gen/status.py ] && p="$(git rev-parse --show-prefix 2>/dev/null)" && [ -z "${p}" ] && case "${PWD##*/}" in magpie-agent.old-layout-*) false;; esac || { echo SKIP; false; } && { [ <root> != .. ] || [ ../main.gms -ef "${PWD%/*}/main.gms" ] || { echo "STOP: .. is not the model root that holds this folder: nothing deployed"; false; }; } && for f in <root>/AGENT.md <root>/CLAUDE.md; do if [ -L "${f}" ] && git show HEAD:AGENT.md | cmp -s - "${f}"; then echo "${f}: a link to the hub: left as it is"; elif git show HEAD:AGENT.md > "${f}.new"; then mv "${f}.new" "${f}" && echo "${f}: deployed"; else rm -f "${f}.new"; echo "${f}: not deployed, left as it was"; fi; done
git show HEAD:AGENT.md | cmp - <root>/AGENT.md && git show HEAD:AGENT.md | cmp - <root>/CLAUDE.md && echo "copies match"
```

No tool reports a copy that has drifted from the hub; `cmp` is the check. A copy under another file name, for
another tool, is written the same way. With `<root>` as `..`, the block first checks that `..` is the model root
that holds this folder: when this folder is reached through a symbolic link, git and every command read `..` from
the link's target, which is not the model root. On `STOP: .. is not the model root`, tell the user, and deploy with
`<root>` as the model root's own path (the folder that holds `main.gms` and the link), or let them replace the link
with the folder it points to (theirs to do).

## 4. Repair the context hook and the command shims

A pull can change the hook's entry or the shims, and a moved checkout leaves an entry that points at the old place.
Check them as `/bootstrap` step 3 installed them, with the same flags (`--magpie-root <root>` unless `<root>` is
`..`; `--settings .claude/settings.local.json` for a session started in this folder with the model elsewhere):

```bash
python3 tools/context_hook.py --installed --magpie-root <root>
```

If it says the hook is stale, or names missing or stale shims (among them the old shim of a renamed command:
`/update`, now `/magpie-update`), run the same command with `--install` in place of `--installed`: it replaces this
hook's old entries and leaves every other setting and hook as it is. An install made before the hook had its
PostToolUse entry is stale; `--install` adds that entry. If it says the hook is not installed at all, the user never installed it or removed it: say so, and install it only when they
ask. Relay what it prints; a repair takes effect in the next session. For a session started in this folder with
the model at `..`, the hook and the shims come with the pull (`.claude/`), and there is nothing to repair, unless
this folder's `.claude/settings.local.json` holds an entry of this hook too. An entry there that would run makes the
shipped run step aside without a word, and that entry runs instead, with the root it names. Only an entry that would
not run, or one event's entry missing beside the other's that would, is reported: the hook says so once and names
the command that repairs it (`python3 tools/context_hook.py --install --settings
.claude/settings.local.json`, with `--magpie-root <root>` unless `<root>` is `..`) and the one that removes it
(`--uninstall --settings .claude/settings.local.json`). Run the one the user chooses.

## 5. Run the status command

Run it as the hub's section "The status command" says and relay its lines. A pull that changed the index generator
changes the context token and rebuilds the GAMS index; a pull that changed the R index scripts rebuilds the R index.

## Afterwards

Tell the user what arrived, what was repaired and what the status command said. This session still holds the hub
it loaded at its start: if `AGENT.md` changed, ask the user to start a new session so the new hub loads, and the
same holds for a repaired hook. Rule and command files are read when used, so they are current already.

`/magpie-update` does not refresh the R package clones (the `clones` line and `python3 gen/pins.py` say when to), does not
touch the model checkout beyond the copies and the files of step 4, and never commits or pushes.
