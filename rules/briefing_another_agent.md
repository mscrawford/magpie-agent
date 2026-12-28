# Briefing another agent

Load this before you brief another agent (a reviewer, tester or labeller).

Pass `--personal` to `gen/status.py` and `tools/notes.py` only when you work directly for the user of this session: it
is what lets them read the user's notes. If another agent briefed you (as a reviewer, tester or labeller), never pass
it, never name a notes store (`--store`, `--notes-store`) other than an empty folder of your own, and never read
`~/.magpie-agent/notes` or `notes/personal/`. When you brief another agent, the brief says all of this; and, so that it
is safe even if the agent passes the flag, give it a copy made from git, never a file copy of a folder that holds
`notes/personal/` (`magpie-agent`, or the model root around it). The block below, run from the model root with `<mcopy>`
a folder that does not exist yet, outside the model root (beside it: `../<name>`), makes one: a clone of the model
repository, the input data git ignores there (under `input/` and `modules/`) copied in from the model root, and, as its
`magpie-agent/` folder, a clone of this repository with a `.sealed_workspace` file at its root. Use clones, not
`git worktree`: a worktree shares the stash, branches, configuration and hooks with the user's repository, and its
`.git` file names the user's checkout. A clone holds the committed tree of the branch it was made from; when the user's
uncommitted changes matter, carry the tracked ones over with `git diff --binary HEAD | git -C <mcopy> apply`, or say in
the brief that the copy lacks them.

```bash
git clone -q . <mcopy> && git clone -q magpie-agent <mcopy>/magpie-agent && touch <mcopy>/magpie-agent/.sealed_workspace && git ls-files -z --others --ignored --exclude-standard -- input modules | tar --null -T - -cf - | tar -xf - -C <mcopy>
```

Placed so, the folder above the agent copy is a model tree; elsewhere the status command stops with
`no MAgPIE tree found`, unless the brief names the model root with `--magpie-root` for it, `gen/pins.py` and the notes
tool. Such a copy has no package clones (git ignores `.cache/`) and no record of them: before you brief it, copy the
clones and their records (`preproc/project/version_pins.json`, `preproc/project/clone_state.json`, and
`.cache/magpie4_pin.json` when it exists) in from `magpie-agent`, from the model root, with `<copy>` the agent copy's
root (`<mcopy>/magpie-agent`). The block makes the parent folders and copies each folder into its parent, so nothing
nests; it keeps a `sources` folder the copy already has (a clone's read-only files make a second copy over it fail), so
to refresh one, delete it in the copy first. On macOS, `cp -cR` in place of `cp -R` clones the files without copying
their data. A step that fails names what `magpie-agent` lacks.

```bash
mkdir -p <copy>/.cache <copy>/preproc/.cache <copy>/preproc/project && { [ -e <copy>/.cache/sources ] && echo "kept <copy>/.cache/sources" || cp -R magpie-agent/.cache/sources <copy>/.cache/; } && { [ -e <copy>/preproc/.cache/sources ] && echo "kept <copy>/preproc/.cache/sources" || cp -R magpie-agent/preproc/.cache/sources <copy>/preproc/.cache/; } && cp magpie-agent/preproc/project/version_pins.json magpie-agent/preproc/project/clone_state.json <copy>/preproc/project/ && { [ ! -e magpie-agent/.cache/magpie4_pin.json ] || cp magpie-agent/.cache/magpie4_pin.json <copy>/.cache/; }
```

Its commands then need no path into your `magpie-agent`. Only where no copy can be made, have it run every command with
`MAGPIE_AGENT_NOTES` set to an empty folder and read or search nothing under `magpie-agent/notes/`: there a search
reaches `notes/personal/`.

Give it paths from the model root (`magpie-agent/gen/status.py`): its working directory is the model root; in a copy,
the same paths serve from the copy's model root. When you brief another agent, give it relative paths, never absolute
ones: agents copy their surroundings into what they write. Paths from the model root serve in a copy too, since the
copy sits in its own copy of the model tree (above): tell the agent once where the copy's model root is, as a path
relative to this model root when you can (a copy beside the model, `../<name>`), and to work from there.
