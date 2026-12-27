# After the switch from the old layout

The status command's `layout` line sends you here when it says `switch` or `unfinished`, and the hub's check (in
"Where you are", for a folder without `gen/status.py`) when it prints `switch`. `switch`: HEAD is on the
old layout (it lacks `gen/status.py`, and so does the branch `main`), or a rebase whose branch is on the old layout is
in progress. `unfinished`: HEAD is on the new layout, but git's work here is unfinished, by an update or by the
user (section 5). The old
layout has no notice of the switch: its start-up pull brings the new layout to an unedited clone, and does nothing,
without a word, in one with uncommitted edits to tracked files (unless `rebase.autoStash` is set: section 5). The switch is side by side: a fresh clone of the
new layout is made beside the old folder, which is moved aside unchanged as `magpie-agent.old-layout-YYYYMMDD`, and
the clone takes the name `magpie-agent`. Nothing is reset, stashed, rebased,
aborted or deleted. Ask the user before each command that changes something, and tell them what it printed. On any
`STOP`, tell the user what it says and run nothing more of this file than the prose after that block allows.

**In an archive.** If the check printed `switch` or `unfinished` in a folder whose name starts with
`magpie-agent.old-layout-`, the switch is done: that folder is the archive the switch left. Run nothing of this file;
tell the user that the archive is a place to read and copy from, and that sessions for the model start in the model
root, where the new `magpie-agent` is.

## Where the blocks run

Sections 1 to 3 run in the model root (`cd ..` from the agent folder); each block first checks that `main.gms` is
there. Sections 4 and 5 run in the agent folder, and each block starts with this test (no `GIT_DIR` or `GIT_WORK_TREE`,
no `main.gms` here, `gen/status.py` here, the top of a git work tree, `..` the model root that holds this folder, not
the archive):

    [ -z "${GIT_DIR:-}${GIT_WORK_TREE:-}" ] && [ ! -e main.gms ] && [ -e gen/status.py ] && p="$(git rev-parse --show-prefix 2>/dev/null)" && [ -z "${p}" ] && [ ../main.gms -ef "${PWD%/*}/main.gms" ] && case "${PWD##*/}" in magpie-agent.old-layout-*) false;; esac

When it fails, the block prints `SKIP` and runs nothing else. In the model root, `cd magpie-agent` and start the section
again; in a subfolder of the agent folder, go up to it and start again; in a folder of the old layout (`core_docs`
here, no `gen/status.py`), start at section 1; in the archive, see "In an archive". If the agent folder is a symbolic
link (`ls -l magpie-agent` in the model root shows one), or the folder above it holds no `main.gms`, `..` is not the
model root: tell the user, who can replace the link with the folder it points to (theirs to do, with no session
running in it), or write the two copies from `git show HEAD:AGENT.md` themselves. Otherwise run none of this file,
and tell the user that the switch was not checked, and which of these holds: no
`.git` of its own (a file copy inside a model checkout); `git` missing (`command -v git` prints nothing); a git command
interrupted part-way (neither `gen/status.py` nor `core_docs` here: show what `git status` and `git log --oneline -1`
print, and ask); git refuses the repository (`dubious ownership`: show what `git status` prints); or `GIT_DIR` or
`GIT_WORK_TREE` set (`printenv GIT_DIR GIT_WORK_TREE`).

## 1. What the old folder holds

In the model root, show the user what stays behind in the old folder (this block only reads):

```bash
[ -e main.gms ] || { echo "STOP: no main.gms here: run this in the model root"; false; } && { [ ! -L magpie-agent ] || { echo "STOP: magpie-agent is a symbolic link: nothing changed"; false; }; } && { [ -e magpie-agent ] || { echo "STOP: no folder magpie-agent here: nothing changed"; false; }; } && { [ ! -f magpie-agent/.git ] || { echo "STOP: magpie-agent/.git is a file (a submodule or a linked worktree): nothing changed"; false; }; } && { [ -d magpie-agent/.git ] || { echo "STOP: magpie-agent has no .git folder of its own: nothing changed"; false; }; } && { [ -z "${GIT_DIR:-}${GIT_WORK_TREE:-}" ] || { echo "STOP: GIT_DIR or GIT_WORK_TREE is set: nothing changed"; false; }; } && { { ! git -C magpie-agent cat-file -e HEAD:gen/status.py 2>/dev/null && ! git -C magpie-agent cat-file -e refs/heads/main:gen/status.py 2>/dev/null; } || [ -n "$(git -C magpie-agent ls-files -u)" ] || [ "$(git -C magpie-agent stash list -n 1 --format=%gs)" = autostash ] || { [ -e magpie-agent/.git/rebase-merge/orig-head ] && ! git -C magpie-agent cat-file -e "$(cat magpie-agent/.git/rebase-merge/orig-head):gen/status.py" 2>/dev/null; } || { [ ! -e magpie-agent/.git/rebase-apply/applying ] && [ -e magpie-agent/.git/rebase-apply/orig-head ] && ! git -C magpie-agent cat-file -e "$(cat magpie-agent/.git/rebase-apply/orig-head):gen/status.py" 2>/dev/null; } || { echo "STOP: magpie-agent is on the new layout already: nothing changed"; false; }; } && git --no-optional-locks -c advice.statusHints=false -C magpie-agent status --ignored && echo "commits on no remote branch:" && git -C magpie-agent log --branches --not --remotes --oneline && echo "stash entries:" && git -C magpie-agent stash list && if [ -e magpie-agent/.git/rebase-merge/autostash ] || [ -e magpie-agent/.git/rebase-apply/autostash ]; then echo "a stopped rebase holds uncommitted edits in its autostash, not in the stash list or the files"; fi && echo "worktrees:" && git -C magpie-agent worktree list
```

Tell the user that all of it stays in the old folder, as it is: uncommitted changes, untracked and ignored files
(`notes/personal/` among them), local commits and branches, stash entries, files with conflicts, and a rebase, merge
or `git am` in progress, which they can finish or abort there later (never do either yourself). Their edits will then
be in that folder, or in their own commits. If the block says a stopped rebase holds edits in its
autostash, those edits are in neither the files nor the stash list: git keeps them as a commit whose id is in
`.git/rebase-merge/autostash` (`.git/rebase-apply/autostash` for the older backend), shown by `git -C magpie-agent
stash show -p <id>`, and applies them again at `git rebase --continue` or `git rebase --abort` in the moved folder;
that is the user's to do. The new folder starts from the new layout, with none of it. The old folder becomes an
archive: a place to read and copy from, not to run. Start no session in it, deploy no hub from it, and run no command
of this repository there. If the worktrees list names more than the old folder, tell the user that `git -C
magpie-agent.old-layout-YYYYMMDD worktree repair` (git 2.29 or later), run after the switch, restores their links; it
is theirs to run. If the user does not want the switch now, change nothing.

A `STOP` of this block, or the same `STOP` of the two below, names a folder the switch cannot move. Tell the user,
and run nothing more of this file:

- `no main.gms here`: `cd` to the model root and run the block again.
- `magpie-agent is a symbolic link`: the switch moves a folder, never a link. `ls -l magpie-agent` shows where it
  points; the user can switch there by hand, or replace the link.
- `no folder magpie-agent here`: the agent folder has another name. The user can rename it (`mv <name> magpie-agent`,
  with no session running in it; theirs to do) and run the block again.
- `magpie-agent/.git is a file`: a submodule of the model repository (`git submodule status` names it) or a linked
  worktree (`git -C magpie-agent rev-parse --git-common-dir` names its repository). Moving it would break that link;
  the user updates a submodule through the model repository, or switches a worktree in its main clone.
- `magpie-agent has no .git folder of its own`: a file copy. The user can clone the new layout beside it by hand (`git
  clone -b main <url> magpie-agent.new`) and swap the two folders.
- `GIT_DIR or GIT_WORK_TREE is set`: unset them (`unset GIT_DIR GIT_WORK_TREE`, in a shell of the user's) and run the
  block again.
- `magpie-agent is on the new layout already`: nothing to switch. In a folder named `magpie-agent.old-layout-*`, see
  "In an archive"; if the `layout` line or the hub's check said `old-checkout`, follow it.

## 2. The switch

On the user's word, run this block in the model root. It needs the network: it clones from the old folder's remote
`origin`.

```bash
[ -e main.gms ] || { echo "STOP: no main.gms here: run this in the model root"; false; } && { [ ! -L magpie-agent ] || { echo "STOP: magpie-agent is a symbolic link: nothing changed"; false; }; } && { [ -e magpie-agent ] || { echo "STOP: no folder magpie-agent here: nothing changed"; false; }; } && { [ ! -f magpie-agent/.git ] || { echo "STOP: magpie-agent/.git is a file (a submodule or a linked worktree): nothing changed"; false; }; } && { [ -d magpie-agent/.git ] || { echo "STOP: magpie-agent has no .git folder of its own: nothing changed"; false; }; } && { [ -z "${GIT_DIR:-}${GIT_WORK_TREE:-}" ] || { echo "STOP: GIT_DIR or GIT_WORK_TREE is set: nothing changed"; false; }; } && { { ! git -C magpie-agent cat-file -e HEAD:gen/status.py 2>/dev/null && ! git -C magpie-agent cat-file -e refs/heads/main:gen/status.py 2>/dev/null; } || [ -n "$(git -C magpie-agent ls-files -u)" ] || [ "$(git -C magpie-agent stash list -n 1 --format=%gs)" = autostash ] || { [ -e magpie-agent/.git/rebase-merge/orig-head ] && ! git -C magpie-agent cat-file -e "$(cat magpie-agent/.git/rebase-merge/orig-head):gen/status.py" 2>/dev/null; } || { [ ! -e magpie-agent/.git/rebase-apply/applying ] && [ -e magpie-agent/.git/rebase-apply/orig-head ] && ! git -C magpie-agent cat-file -e "$(cat magpie-agent/.git/rebase-apply/orig-head):gen/status.py" 2>/dev/null; } || { echo "STOP: magpie-agent is on the new layout already: nothing changed"; false; }; } && n="magpie-agent.old-layout-$(date +%Y%m%d)" && { [ ! -e "${n}" ] && [ ! -L "${n}" ] || { echo "STOP: ${n} exists: nothing changed"; false; }; } && { [ ! -e magpie-agent.new ] && [ ! -L magpie-agent.new ] || { echo "STOP: magpie-agent.new exists: nothing changed"; false; }; } && { u="$(git -C magpie-agent remote get-url origin)" || { echo "STOP: the old folder has no remote named origin: nothing changed"; false; }; } && { git -C magpie-agent clone -q --branch main "${u}" ../magpie-agent.new || { echo "STOP: the clone failed: the old folder is as it was"; false; }; } && { git -C magpie-agent.new cat-file -e HEAD:gen/status.py 2>/dev/null || { echo "STOP: the clone is not the new layout; magpie-agent.new is left for you to look at, and nothing else changed"; false; }; } && { mv magpie-agent "${n}" || { echo "STOP: magpie-agent could not be moved aside; it is as it was, and magpie-agent.new holds the new clone"; false; }; } && { mv magpie-agent.new magpie-agent || { echo "STOP: the old folder is now ${n}, but magpie-agent.new could not take the name magpie-agent"; false; }; } && echo "the old folder is ${n}: moved, with nothing in it changed; magpie-agent is the new layout" && if p="$(git rev-parse --show-prefix 2>/dev/null)"; then x="$(git rev-parse --git-path info/exclude)" && mkdir -p "${x%/*}" && { [ ! -s "${x}" ] || [ -z "$(tail -c 1 "${x}")" ] || echo >> "${x}"; } && printf '/%s%s/\n' "${p}" "${n}" | sed 's/[][*?\\]/\\&/g' >> "${x}" && echo "${x} now hides /${p}${n}/ from the model repository" || echo "NOTE: the model repository's info/exclude could not be written: add the line /${p}${n}/ to it, with a backslash before each *, ?, [, ] or backslash in it"; else echo "no git repository holds the model root: nothing to hide"; fi
```

Each step runs only when the one before it succeeded. The `STOP`s it shares with section 1's block are listed there.
Its own, and those of the offline block below, are these; on each, tell the user what follows here, and run nothing
more of this file:

- `magpie-agent.old-layout-YYYYMMDD exists` (today's date): the name is in use (an earlier switch the same day, say).
  The user renames or moves it (theirs to do); then the block can run again.
- `magpie-agent.new exists`: an earlier attempt left it (a clone that is not the new layout, a copy that failed, or a
  clone cut off part-way). It can be deleted once the user has looked at it; deleting it is theirs to do. Then the
  block can run again.
- `the old folder has no remote named origin`: `git -C magpie-agent remote -v` lists its remotes. The user can rename
  the one they update from (`git -C magpie-agent remote rename <name> origin`) or add one (`git -C magpie-agent remote
  add origin <url>`, with this repository's URL); theirs to run. Then the block can run again.
- `the clone failed`: git's message says why. When a sandbox refused the connection, run the block again with the host
  declared (for GitHub: `github.com`) if the session allows; otherwise give the user the block for their own terminal,
  or offer the offline block below.
- `the clone is not the new layout`: the old folder's `origin` does not offer the new layout on `main` (a fork, say).
  Leave `magpie-agent.new` to the user, as above. They can point `origin` at this repository (`git -C magpie-agent
  remote set-url origin <url>`; theirs to run); then the block can run again.
- `the old folder holds no copy of the new layout` (offline block): its `origin/main` predates the release, or is a
  fork's. The online block makes the switch when the network is there.
- `the copy failed` (offline block): git's message says why; `magpie-agent.new` is left, as above.
- `magpie-agent could not be moved aside`: `mv` says why. `magpie-agent` is as it was and `magpie-agent.new` holds the
  clone; once the cause is gone, the user deletes `magpie-agent.new` (theirs to do), and the block can run again.
- `magpie-agent.new could not take the name magpie-agent`: the old folder is already the archive, under the name the
  message gives. Once the cause is gone, the user finishes with `mv magpie-agent.new magpie-agent` in the model root,
  or returns to the old folder with `mv magpie-agent.old-layout-YYYYMMDD magpie-agent`; both are theirs to run. The archive is not yet
  hidden from the model repository: give the user the line the next paragraph describes.

The last step hides the archive from the model repository in its local `info/exclude` (never its `.gitignore`), as
`/bootstrap` hides `magpie-agent/`. If it prints `NOTE: the model repository's info/exclude could not be written`, the
switch itself is done: give the user the line to add. The line is `/<prefix><archive name>/`, with `<prefix>` the
model root's path inside the model repository (`git rev-parse --show-prefix` there) and a backslash before each `*`,
`?`, `[`, `]` or `\` in it, as the block's NOTE prints it.

The offline block clones from the copy of the new layout the old folder already fetched (`refs/remotes/origin/main`),
with the same remote URL; it needs no network. A later `/magpie-update` brings it up to date.

```bash
[ -e main.gms ] || { echo "STOP: no main.gms here: run this in the model root"; false; } && { [ ! -L magpie-agent ] || { echo "STOP: magpie-agent is a symbolic link: nothing changed"; false; }; } && { [ -e magpie-agent ] || { echo "STOP: no folder magpie-agent here: nothing changed"; false; }; } && { [ ! -f magpie-agent/.git ] || { echo "STOP: magpie-agent/.git is a file (a submodule or a linked worktree): nothing changed"; false; }; } && { [ -d magpie-agent/.git ] || { echo "STOP: magpie-agent has no .git folder of its own: nothing changed"; false; }; } && { [ -z "${GIT_DIR:-}${GIT_WORK_TREE:-}" ] || { echo "STOP: GIT_DIR or GIT_WORK_TREE is set: nothing changed"; false; }; } && { { ! git -C magpie-agent cat-file -e HEAD:gen/status.py 2>/dev/null && ! git -C magpie-agent cat-file -e refs/heads/main:gen/status.py 2>/dev/null; } || [ -n "$(git -C magpie-agent ls-files -u)" ] || [ "$(git -C magpie-agent stash list -n 1 --format=%gs)" = autostash ] || { [ -e magpie-agent/.git/rebase-merge/orig-head ] && ! git -C magpie-agent cat-file -e "$(cat magpie-agent/.git/rebase-merge/orig-head):gen/status.py" 2>/dev/null; } || { [ ! -e magpie-agent/.git/rebase-apply/applying ] && [ -e magpie-agent/.git/rebase-apply/orig-head ] && ! git -C magpie-agent cat-file -e "$(cat magpie-agent/.git/rebase-apply/orig-head):gen/status.py" 2>/dev/null; } || { echo "STOP: magpie-agent is on the new layout already: nothing changed"; false; }; } && n="magpie-agent.old-layout-$(date +%Y%m%d)" && { [ ! -e "${n}" ] && [ ! -L "${n}" ] || { echo "STOP: ${n} exists: nothing changed"; false; }; } && { [ ! -e magpie-agent.new ] && [ ! -L magpie-agent.new ] || { echo "STOP: magpie-agent.new exists: nothing changed"; false; }; } && { u="$(git -C magpie-agent remote get-url origin)" || { echo "STOP: the old folder has no remote named origin: nothing changed"; false; }; } && { git -C magpie-agent cat-file -e refs/remotes/origin/main:gen/status.py 2>/dev/null || { echo "STOP: the old folder holds no copy of the new layout (its origin/main lacks gen/status.py): nothing changed"; false; }; } && { git init -q magpie-agent.new && git -C magpie-agent.new fetch -q --no-tags ../magpie-agent refs/remotes/origin/main:refs/remotes/origin/main && git -C magpie-agent.new remote add origin "${u}" && git -C magpie-agent.new checkout -q --track -b main refs/remotes/origin/main || { echo "STOP: the copy failed; magpie-agent.new is left for you to look at, and nothing else changed"; false; }; } && { git -C magpie-agent.new cat-file -e HEAD:gen/status.py 2>/dev/null || { echo "STOP: the clone is not the new layout; magpie-agent.new is left for you to look at, and nothing else changed"; false; }; } && { mv magpie-agent "${n}" || { echo "STOP: magpie-agent could not be moved aside; it is as it was, and magpie-agent.new holds the new clone"; false; }; } && { mv magpie-agent.new magpie-agent || { echo "STOP: the old folder is now ${n}, but magpie-agent.new could not take the name magpie-agent"; false; }; } && echo "the old folder is ${n}: moved, with nothing in it changed; magpie-agent is the new layout" && if p="$(git rev-parse --show-prefix 2>/dev/null)"; then x="$(git rev-parse --git-path info/exclude)" && mkdir -p "${x%/*}" && { [ ! -s "${x}" ] || [ -z "$(tail -c 1 "${x}")" ] || echo >> "${x}"; } && printf '/%s%s/\n' "${p}" "${n}" | sed 's/[][*?\\]/\\&/g' >> "${x}" && echo "${x} now hides /${p}${n}/ from the model repository" || echo "NOTE: the model repository's info/exclude could not be written: add the line /${p}${n}/ to it, with a backslash before each *, ?, [, ] or backslash in it"; else echo "no git repository holds the model root: nothing to hide"; fi
```

## 3. Personal notes

If the old folder holds notes in `notes/personal/` (section 1 shows them), offer to copy them into the new folder. On
the user's word, run this block in the model root, with the old folder's name, as the switch printed it, in place of
`<old>`. It copies nothing when the new folder already has a `notes/personal/`, so no note is overwritten; notes in
`~/.magpie-agent/notes` need no copy.

```bash
[ -e main.gms ] || { echo "STOP: not the model root"; false; } && o='<old>' && case "${o}" in ''|*'<'*|*'>'*|*/*) echo "STOP: the old folder's name is not filled in"; false;; esac && { [ -d "${o}/notes/personal" ] || { echo "STOP: ${o}/notes/personal is not a folder: nothing copied"; false; }; } && { [ ! -e magpie-agent/notes/personal ] && [ ! -L magpie-agent/notes/personal ] || { echo "STOP: magpie-agent/notes/personal exists: nothing copied"; false; }; } && mkdir -p magpie-agent/notes && cp -R "${o}/notes/personal" magpie-agent/notes/personal && echo "copied ${o}/notes/personal to magpie-agent/notes/personal"
```

## 4. After the switch

In the new agent folder (`cd magpie-agent`), compare each copy of the hub in the model root with the hub at HEAD:

```bash
[ -z "${GIT_DIR:-}${GIT_WORK_TREE:-}" ] && [ ! -e main.gms ] && [ -e gen/status.py ] && p="$(git rev-parse --show-prefix 2>/dev/null)" && [ -z "${p}" ] && [ ../main.gms -ef "${PWD%/*}/main.gms" ] && case "${PWD##*/}" in magpie-agent.old-layout-*) false;; esac || { echo SKIP; false; } && for f in ../AGENT.md ../CLAUDE.md; do if [ ! -e "${f}" ]; then echo "${f}: absent"; elif git show HEAD:AGENT.md | cmp -s - "${f}"; then echo "${f}: the same as the hub at HEAD"; else h="$(git hash-object "${f}")" && if git rev-list --all --objects | awk -v h="${h}" '$1 == h {f = 1} END {exit (!f)}'; then echo "${f}: another hub this repository committed"; else echo "${f}: edited in place, or a file of the user's own"; fi; fi; done
```

Tell the user what it printed. Leave a copy that is `the same as the hub at HEAD`. Replace any other only on the
user's word: `absent` or `another hub this repository committed` is replaced on their word; `edited in place, or a
file of the user's own` holds text no commit has (conflict markers, `<<<<<<<`, among them), so first show the
difference (`git diff --no-color --no-ext-diff HEAD:AGENT.md "$(git hash-object -w -- ../AGENT.md)"`, and the same
for `../CLAUDE.md`; it stores a copy of the file in git's object store, as the line below does, because a sandbox can
refuse `diff` a pipe). A copy that is an
old-layout hub (its first line starts `# MAgPIE Model - `), edited or not, loads the old instructions in every session: if
the user keeps one, tell them that every later session starts on the old instructions again. For an edited copy, this line
(it only reads) prints each line of it that no hub in HEAD's history holds, and names a copy that is an old-layout hub:
`[ -e gen/status.py ] || { echo SKIP; false; } && for f in ../AGENT.md ../CLAUDE.md; do [ ! -f "${f}" ] || git log -m -p --no-color --no-ext-diff --no-textconv --format= HEAD -- AGENT.md CLAUDE.md | awk -v f="${f}" 'FNR == NR { if (substr($0, 1, 1) == "+" && substr($0, 1, 4) != "+++ ") s[substr($0, 2)] = 1; next } index($0, "# MAgPIE Model - ") == 1 { o = 1 } !($0 in s) { print f ":" FNR ": " $0; n++ } END { if (o) print f ": an old-layout hub, with " (n + 0) " line(s) no hub has (above)" }' - "${f}"; done`

That line leaves out a line of the user's that equals a line of some hub (a code fence, `---`, a copied checklist
item). For an old-layout hub, this line shows how each copy differs from the old layout's last hub, the hub of the
parent of the commit that added `gen/status.py`: the user's lines are the `+` lines, in order, repeats included. It
changes no file; it stores a copy of each file in git's own object store, as `git diff` needs (no pipe into `diff`,
which a sandbox can refuse):
`[ -e gen/status.py ] || { echo SKIP; false; } && for f in ../AGENT.md ../CLAUDE.md; do [ ! -f "${f}" ] || { echo "== ${f}"; git diff --no-color --no-ext-diff "$(git log --diff-filter=A --format=%H -1 HEAD -- gen/status.py)~1:AGENT.md" "$(git hash-object -w -- "${f}")"; }; done`

An old-layout hub with lines of the user's own cannot stay as it is. Claude Code loads it in every session, and it
names files the switch deleted; where its start-up checklist was, there is only a stub.
Show the user those lines, say why, and offer to keep them on their word: as a personal note (`python3 tools/notes.py
--personal --add -`, by `rules/notes.md`; a note is a claim about the model, with the code lines that make it true),
or added to the end of the new copy after the block below has written it. Do either only on their word. Then replace
the copy on their word; if they want it kept aside first, `mv ../CLAUDE.md ../CLAUDE.md.mine-YYYYMMDD` (today's date;
the same for `../AGENT.md`) is theirs to approve. Nothing is deleted then, unless they decline all three ways (the
note, the end of the new copy, the copy kept aside): then their lines go with the replaced copy, so say so before
they agree to it. If they keep the copy as it is, tell them that every later session starts on the old instructions again.
On their word, write the copies they agreed to (drop from the list a copy they want kept); a copy that is a symbolic
link and equals the hub at HEAD is left as it is (a new file would replace the link):

```bash
[ -z "${GIT_DIR:-}${GIT_WORK_TREE:-}" ] && [ ! -e main.gms ] && [ -e gen/status.py ] && p="$(git rev-parse --show-prefix 2>/dev/null)" && [ -z "${p}" ] && [ ../main.gms -ef "${PWD%/*}/main.gms" ] && case "${PWD##*/}" in magpie-agent.old-layout-*) false;; esac || { echo SKIP; false; } && for f in ../AGENT.md ../CLAUDE.md; do if [ -L "${f}" ] && git show HEAD:AGENT.md | cmp -s - "${f}"; then echo "${f}: a link to the hub: left as it is"; elif git show HEAD:AGENT.md > "${f}.new"; then mv "${f}.new" "${f}" && echo "${f}: deployed"; else rm -f "${f}.new"; echo "${f}: not deployed, left as it was"; fi; done
```

The old layout also deployed `../PREPROC_AGENT.md`, which the new layout does not read; if it is there, tell the user
that it can be deleted, and that deleting it is theirs to do.

A model root from the old layout has none of this repository's command shims, so Claude Code answers `/bootstrap`
with "Unknown command" there. Offer, on the user's word (it writes the model root's `.claude/settings.local.json` and
`.claude/commands/`), to install the context hook and the shims, from this folder:

```bash
python3 tools/context_hook.py --install
```

Relay what it prints. Then ask the user to start a new session in the model root and run `/bootstrap` there; without
the install, to ask the new session in words to "run magpie-agent/commands/bootstrap.md". The old folder stays until
the user deletes it; that is theirs to do: never delete it, or anything in it, yourself.
If `ls -d ../magpie-agent.old-layout-*` lists nothing (the old layout's start-up pull fast-forwarded this folder in place),
there is no old folder: skip what this section says of one.

## 5. When the `layout` line says `unfinished`

HEAD is on the new layout, but a stash entry named `autostash` is at the top of the stash list, or files have
conflicts while no rebase or merge is in progress. The check cannot tell who left a stash entry named `autostash`:
git gives that name to the entry the old layout's start-up pull (`git pull --rebase` under `rebase.autoStash`) leaves
when it reaches the new layout and cannot apply the user's uncommitted edits again, and to the entry the user's own
earlier `--autostash` pull or rebase (or one under `rebase.autoStash`) left behind, which can be months old and hold
edits the user has since redone or no longer wants. Do not tell the user that the update caused it: name both
origins. A copy of the hub in the model root may hold conflict markers; section 4 replaces it. Show the user what is
unfinished (this block only reads; it prints when each stash entry was made, and a last line when no file has
conflicts and no `core_docs` folder is left here):

```bash
[ -z "${GIT_DIR:-}${GIT_WORK_TREE:-}" ] && [ ! -e main.gms ] && [ -e gen/status.py ] && p="$(git rev-parse --show-prefix 2>/dev/null)" && [ -z "${p}" ] && [ ../main.gms -ef "${PWD%/*}/main.gms" ] && case "${PWD##*/}" in magpie-agent.old-layout-*) false;; esac || { echo SKIP; false; } && echo "files with conflicts:" && git ls-files -u && echo "stash entries:" && git stash list --format='%gd: %gs (made %ci)' && if [ -z "$(git ls-files -u)" ] && [ ! -e core_docs ]; then echo "on the new layout already: no file has conflicts and no core_docs folder is here"; fi
```

Tell the user what it printed, and that the top entry holds edits stashed when it was made (`git stash show -p
stash@{0}` shows them; `git status` shows the state of the folder). An entry made when the new layout arrived (`git reflog --date=iso
-n 5` shows when HEAD last moved) fits the start-up pull; an older one is from a pull or rebase of their own. Never drop, pop, apply or clear a stash entry,
and never resolve, add, check out or restore a file with conflicts: all of that is the user's, and what becomes of
the entry (applied, kept or dropped) is theirs to decide and to do.

If the block's last line says `on the new layout already`, the folder is on the new layout and needs no switch: do
not offer the side-by-side switch, which would only move the stash entry into an archive. Tell the user that the
status command's `layout` line says `unfinished` at each run until that entry is no longer at the top of the stash
list, and go on with the status command's other lines. Otherwise offer two ways on:

- They finish it themselves here, with git's own commands (`git status` explains the state). The `layout` line stops
  saying `unfinished` once no file has conflicts and the top stash entry is not `autostash`.
- The side-by-side switch, from this state: sections 1 to 3 in the model root, then section 4 in the new folder. The
  folder is moved aside as it is, its conflicts and stash entries included.

If the conflicts are of the user's own making (a `git stash pop` or a cherry-pick of theirs on the new layout), they
are theirs: tell the user, and go on with the status command's other lines.
