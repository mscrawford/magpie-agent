# /explain

`/explain <equation or symbol>`: say what an equation, variable, parameter, scalar or set does, read from the code.
To follow where a symbol comes from and where it goes, use `/trace`.

## Before you start

Run the status command (the hub's section "The status command") and follow what each line says. Load
`rules/gams_magpie_conventions.md`; for an R function, `rules/madrat_conventions.md` instead.

## Steps

1. **Locate.** Find the item in the index: an equation in `equation_index`, a symbol in `declarations_index`, an
   interface symbol's roles in `role_map`. If no product holds it, search the code by the hub's "When the index
   cannot help". If the name matches nothing, say so and list the near names the index holds; never explain a name
   you built.
2. **Fix the realization.** Find the active realization of the module and confirm it in the code (the hub's "How to
   answer", step 2). If the item exists in several realizations, explain the active one and list the others as not
   running. If the user runs a start script or scenario, take the realization from what it sets (the hub's "How to
   answer", step 1); for a finished run, from its `full.gms` (hub rule 8).
3. **Read the code.** Open the definition and read all of it: a statement can span many lines. Note its domain, its
   `$` conditions and its set slices. For each symbol in it, read the declaration: kind, domain, description, unit.
4. **Find the guards.** Name the switch, the `if` or `$if`, and the phase that decide whether the statement runs, with
   the switch's default (hub rule 5). If a default run does not reach it, say so first.
5. **Check what is computed.** For each parameter in it, say whether the model computes it or reads it from a file,
   and whether the model's own state changes it over time (hub rule 6).
6. **Name the roles.** For an interface symbol, say which modules declare, populate and read it, and which slices
   (hub rule 4). For an equation, say which variables it constrains, as structure: a solved level comes from the
   whole optimization (hub rule 7).
7. **Ask for notes.** When you work for the user, ask the notes tool about the item after your own reading (the hub's
   "How to answer", step 5).

## The answer

The hub's "Writing the answer" sets the order, length and form. This list is what the answer contains.

- The item's name, its module, the active realization and `file:line`, as the first Detailed answer subheading.
- The statement as written, copied as the hub's block rule allows.
- What it does, in the hub's two to four sentences: for an equation, what the relation (`=e=`, `=l=`, `=g=`)
  imposes; for a symbol, what it holds and in which unit.
- The symbols involved, in the chain list.
- The guards and what a default run does.
- What the code does not do, where a reader might assume it (hub rule 6).
- What you did not read, under Not checked (hub rule 9).

Cite every claim (hub rule 3) in the form the hub's "Writing the answer" sets, and say "level" and "marginal"
(hub rule 11). A parameter's value is read from a file
(the input data) or computed in the code (step 5 says which); if you did not read the file or the computation that
sets it, say so.
