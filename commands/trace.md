# /trace

`/trace <symbol, file or report variable>`: follow what the item depends on (upstream) and what depends on it
(downstream), across the R preprocessing, the GAMS model and magpie4, by the method of hub rule 7. Add `upstream` or
`downstream` to trace one side only.

## Before you start

Run the status command (the hub's section "The status command") and follow its lines. Load the rule files for the
code bases the trace crosses: `rules/gams_magpie_conventions.md`, `rules/madrat_conventions.md`,
`rules/reading_outputs.md`. For a named run, its folder is the authority (hub rule 8); for a start script or
scenario, find what it sets first (the hub's "How to answer", step 1).

## 1. Classify the item

Is it a GAMS symbol or equation, an input file, an R function, or a report variable? Take the kind from the index
(`declarations_index`, `equation_index`, `input_inventory`, `index/r/functions.json`) or, failing that, a search by the
hub's "When the index cannot help". If the name matches nothing, say so and list the near names the index holds;
never trace a name you built.

## 2. Fix the starting node

Find and confirm the active realization of each module involved (the hub's "How to answer", step 2). For a GAMS
symbol, name its three roles (hub rule 4) from `role_map`, then read each site; search for a symbol the role map
lacks.

## 3. Upstream

Follow each chain hub rule 7 lists, reading and citing every node:

- **From an input file.** Find the statement that reads the file: search the module's code for the file name
  (`input_inventory` lists the files each module requires, with their headers). Then follow
  `rules/madrat_conventions.md` ("Tracing an input file to source data"): the `origin:` line, the producer in
  `index/r/boundary.json`, the call site in the `full*` function, then every `calcOutput`, `readSource` and
  `toolGetMapping` down to `readSource` or plain arithmetic. The hub's "Boundaries between the code bases" covers
  files with no producer, files the start scripts overwrite, and clustered cellular files. In each function you read,
  account for every hard-coded number, condition and threshold in the computation, or say why it does not matter.
- **Between time steps.** From the postsolve that sets the parameter, through every assignment to it, in the order
  hub rule 7 gives. Check the switches that guard the two paths that are off by default.
- **Bounds and fixings.** Take them from `bounds_index`, with guard and phase, and decide which assignment holds by
  hub rule 7. A `.fx` that nothing later loosens sets the value: trace its right-hand side instead.
- **A variable set in the solve.** Name the equations that contain it and the bounds on it. That is where the chain
  enters the optimization; stop there (below).

For an R function, also say whether it is active, latent or orphaned (hub rule 5): `index/r/liveness.json` for a
`calc*` function as a whole, the callers in the clones for anything else.

## 4. Downstream

- **Within the step.** Take the readers from `role_map` (or a search) and read each site. A reader is an equation
  (where the symbol enters the solve), an assignment in a later phase, or a bound. Report only direct readers; a
  reader reached through another symbol is a further hop.
- **Across steps.** The postsolve assignments that carry it into the next step, and who reads those.
- **Into the outputs.** The output parameters filled from it in postsolve (`rules/gams_magpie_conventions.md`,
  "Output parameters"), and the `readGDX` calls that name them: locate them in `index/magpie4/gdx_readers` when the
  `magpie4` line serves it, then read each call in the clone (the index locates; the code proves). Without the
  index, search the clone; a text search finds names, not every reader: magpie4 uses fallback names and helper
  functions (`rules/reading_outputs.md`, step 4).

## A report variable

Trace it back by `rules/reading_outputs.md` ("From a report variable to the code"): fix the magpie4 version, find the
report function, follow the calls to the `readGDX` lines, then cross into GAMS and continue upstream as in step 3.

## Where the trace stops

By default:
- upstream in R, at `readSource` (the read function and the source folder it expects) or at plain arithmetic;
- upstream and downstream in GAMS, at the equations and bounds where each chain enters the optimization;
- downstream in magpie4, at the `readGDX` calls found in the clone.

Say where you stopped and why, and what would take it further. On request you can go on to:
- the structure inside the solve: which equations link the symbol to others, up to the objective. Describe it as
  structure; a solved level is set by the whole optimization (hub rule 7);
- whether a constraint binds in a run: its level and marginal in that run's `fulldata.gdx`
  (`rules/reading_outputs.md`; `rules/debugging_infeasibility.md` for a failed run);
- the source data below `readSource`: no clone holds them, only the user's source folder and its `DOWNLOAD.yml`;
- the report variables a magpie4 function writes from the symbols it reads.

A chain also stops where material is missing: an index not served, a clone absent or off its pin (run `python3
gen/pins.py` and follow it), no input data on disk. Say which; cloning needs the network, so run it only when the
user agrees.

## The answer

The hub's "Writing the answer" sets the order, length and form. What follows is what the answer contains.

Show each chain as an indented list from the item outward. Give each node its kind, `file:line` and any guard (hub
rule 5), and a symbol's roles once, where it first appears (hub rule 4); say where a value is read from a file (hub rule 6); mark where each chain stops. Lead with
what a default run does. When you work for the user, ask for their notes after your own reading (the hub's "How to
answer", step 5). Say
what you did not read under Not checked (hub rule 9). If the trace is too large to read, give the modules and counts
first and ask which branch to expand.
