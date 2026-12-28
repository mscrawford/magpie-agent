# /guide

Show the user this guide, in your own words and briefly. Point to `AGENT.md` for the full rules.

## What the agent does

It answers questions about the MAgPIE code you are running, across three code bases: the R preprocessing that makes
the input data, the GAMS model in this checkout, and the magpie4 package that writes `report.mif`. It reads the code
before it answers, cites `file:line` for each claim read in code and says when a claim is inferred. It leads with what a default run does, says when a mechanism
is switched off or a quantity is read from a file rather than computed, and says what it did not check.

Questions it suits:
- What does this equation do, and is it active in a default run?
- Where does this parameter come from: which input file, which R function, which source data?
- Which modules set this variable, and which read it?
- Which code wrote this report variable?
- Why did my run fail to compile, or turn infeasible?

## Commands

| Command | What it does |
|---|---|
| `/explain <equation or symbol>` | What it does, read from the code |
| `/trace <symbol, file or report variable>` | Its chains upstream and downstream, across the three code bases |
| `/sync` | Runs the status command, which rebuilds a stale index |
| `/magpie-update` | Updates the agent, on request, redeploys its copies in the model root, and repairs the context hook and the command shims |
| `/bootstrap` | First-time setup of a fresh checkout |
| `/guide` | This guide |

## The status line

The agent runs `python3 magpie-agent/gen/status.py` once per reply, and again after an edit, a pull or a branch switch.
It prints one line each for `context`, `agent`, `gams`, `r`, `magpie4`, `input`, `clones` and `notes` (and a `layout`
or `hub` line when the agent folder or a copy of the hub needs a step of yours): whether the indexes describe your tree,
which R package clones match what you run, and whether your input data match the configuration. At the end of an answer,
for each line whose state or note limits what the answer can claim (an index that could not be built or is partial,
clones or input data that do not match, a version to name, a source not known), the agent says in one plain sentence
what that means and quotes the line as printed; a healthy state with no such note is not reported, and when no line
limits the answer there is no Setup checks heading. `python3 magpie-agent/gen/status.py --help` explains every state.

## Your notes

No note ships with the agent. Notes are yours: when you correct the agent about the model, or it finds a trap the index
does not show, it writes a short note with the code lines that make it true, and tells you. It reads your notes only in
sessions that work for you, and treats each as a lead to check in the code, not as a fact. They are stored outside this
repository when possible (`python3 magpie-agent/tools/notes.py --personal` says where). `rules/notes.md` has the
details.

## What it will not do

- Use the web to answer: it reads only your local code, data and package clones.
- Commit or push, in the model repository or this one.
- Update itself, or clone packages from the network, unless you ask.
- Start R in the model root or a run folder, or run a command that the status line says is yours to run in the model
  folder: it gives you the command instead.
- Answer from memory: a name, a default or a line number it has not read in your code this session, it does not
  state.
