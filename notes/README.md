# Notes

No note ships with this repository. Notes are personal: the agent writes them with the person it
works for, and they stay with that person. Nothing in this repository shares one person's notes
with another.

## What a note is

A short claim that no generator can produce, with the code lines that make it true: a trap that
costs a wrong answer or a wasted run, the reason something is built as it is, what breaks when it
is changed, something the model does not do, something learned from running it.

A note is a lead, never evidence. Open the quoted lines before relying on it.

## Where notes live

The tools read and write your notes only when a command is given `--personal` (or names a store
with `--store DIR`). Without it, `tools/notes.py` and `gen/status.py` say the personal notes were
not read outside a sealed copy (a sealed copy says the notes are off), and `--add` and `--remove`
refuse. Outside a sealed copy, read actions then exit 0 and `--add` and `--remove` exit 2; the
exit table at the end of the docstring of `tools/notes.py` gives each state. So an agent that runs
a tool in a live checkout does not get the notes by accident; the flag does not stop one that
passes it.

One JSON file per note, written to the first of these places that can be written:

1. `~/.magpie-agent/notes/`, one store for all your checkouts;
2. `notes/personal/` in this checkout, when the home directory cannot be written (a sandboxed
   agent). Git ignores it, and `git clean -fdx` deletes it.

Notes are read from both. `python3 magpie-agent/gen/status.py --personal` says where notes are written and what
else is read. To keep your notes somewhere else, for example in a private repository of your own,
set the environment variable `MAGPIE_AGENT_NOTES` to that directory: with `--personal` it is then
the only store read and written. Without `--personal` the variable is ignored. `--store DIR` names
one store for one command, with or without `--personal`.

In a sealed copy (a copy for an independent reviewer or a test run, marked by a file `.sealed_workspace` at or
above this repository), neither standard store is read or written and the environment variable is ignored, even
with `--personal`: only a store named with `--store` is used.

## Reading

The hub says when a session passes `--personal`; a review, labelling or test session never passes it.

```
python3 magpie-agent/tools/notes.py --personal --for NAME...   the notes about each symbol, file or word named
python3 magpie-agent/tools/notes.py --personal --show ID       one note with all its quoted lines
python3 magpie-agent/tools/notes.py --personal --stale         the notes that do not match this tree
```

Whether a note applies is computed against the tree in front of you every time, and nothing is
stored about it. Each note comes with one of four words:

- **fresh**: every quoted line is where it was.
- **moved**: the lines shifted and are shown where they stand now.
- **unchecked**: the evidence lies in an R package or a run folder, which the tool cannot read
  back. Treat such a note with more care than the others.
- **stale**: a quoted line is gone, or the note quotes a module whose default realization has
  changed since it was written. A stale note is not served as a note: `--for` lists it apart,
  marked, with the lines it lost. It is not deleted. It may hold on another branch, and it is
  served again there.

When you work on a file that a stale note quotes, read the code again. If the claim still holds,
write it anew with the present lines: `python3 magpie-agent/tools/notes.py --personal --add - --replace ID`
adds the new note and then removes the old one. If the claim no longer holds, `--personal --remove ID`.

A file may be named to `--for` from the model root, by its absolute path, or relative to where
you stand. When more than six notes match, `--for` prints one line each.

## Writing

Write a note when the user corrects a statement about the model, or when you find a trap that the
index does not show. Do not note what an index product already holds.

```
python3 magpie-agent/tools/notes.py --personal --add - <<'EOF'
{ ...the note, as below... }
EOF
```

Pass the note on standard input (`--add -`), as the hub says, so that no note file is left in this
public repository. If you write it to a file first, put the file outside the repository
(`--add - < ~/note.json`).

```json
{
  "text": "Two to four sentences: the claim, in terms of the code.",
  "kind": "pitfall",
  "evidence": [
    {"path": "modules/NN_name/realization/presolve.gms", "line": 12, "quote": "the whole line, as it stands"}
  ]
}
```

`kind` is one of `pitfall`, `what_breaks`, `why`, `absence`, `operating_experience`. A path is
relative to the model root; a file of an R package is written `package::path` and a file of a run
folder `run:name`, and neither is read back.

The tool refuses a note unless every quote is on its cited line. Quote whole lines: a whole line
is matched exactly, so a later edit of the line is noticed. A quote that is only a part of its
line must be at least ten characters long and match no other line of the file. Write paths from
the model root, as the tree spells them. The tool records the model commit, how many files had
uncommitted changes, the default realization of each module the note quotes, and the input data
on disk.

A line that occurs several times in its file is placed by its distance from another quoted line
of the same note that occurs once. Quote such a line together with a neighbour that stands alone,
or the note goes stale as soon as anything is inserted above it.

`--remove ID` and `--replace ID` delete a note. Nothing else does.

## What is not here yet

Sharing notes between people, and a check for notes that say something does not exist: such a
note stays fresh when the thing is added somewhere else. A store that everyone's agents add to and
learn from is a later stage.
