# Notes

Load this before you write, replace or remove a note.

No note ships with this repository. Notes are the user's own: you write them together, and the tool keeps them in the
user's store: `~/.magpie-agent/notes`, or, when that cannot be written, `notes/personal/` in `magpie-agent` (ignored by
git, read by every session in this checkout, deleted by `git clean -fdx` or `git clean -fdX`).
`python3 magpie-agent/tools/notes.py --personal` says which.

A note is a short claim that no generator can produce: why something is built as it is, what breaks when it is
changed, a trap that costs a wrong answer or a wasted run. It carries the code lines that make it true. A note is a
lead, not a fact: open the quoted lines before relying on it. For a quote in the model tree, the tool checks that it
still stands in its file, on its line or where it moved to; it does not check that the claim follows from the lines.
A quote in an R package or a run folder is not checked: it is marked "not read back", and a note whose quotes are all
such is shown as unchecked.

When you work for the user and they correct a statement of yours about the model, or you find a trap the index does not
show, write a note: the claim in two to four sentences and the lines that make it true, quoted whole, in the format of
`notes/README.md` ("Writing"). Pass it on standard input, `python3 magpie-agent/tools/notes.py --personal --add -`, so
that no file is left in this public repository; the tool refuses a note whose quotes in the model tree are not on the
cited lines. Open the lines of any other quote yourself first. Do not note what an index product already holds; if the
user asks for such a note, say which product holds it, and write it only if they still want it. Tell the user when a
note is saved.

The tool marks each note it shows (fresh, moved, unchecked or stale) and says what each mark means. Do not use a stale
note. When you work on a file that one quotes, read the code again; if the claim still holds, write it anew with
`--add - --replace ID`, and if not, ask the user before `--remove ID`: it deletes the note from every store, and a
stale note may still hold on another branch.
