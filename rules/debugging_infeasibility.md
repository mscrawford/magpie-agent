# Debugging an infeasible run

Load this file when a run stops at or after a solve. GAMS reports every `abort` as an execution error
(`Execution halted: abort '<message>'`, status `Execution error(s)`), so route by the abort's message and what
precedes it: if the model never compiled, or an execution error came before the abort or kept a solve from running,
use `rules/debugging_gams_errors.md`. For levels and marginals of a solve see hub rule 7; for words (level, marginal,
penalty variable) see hub rule 11. Every name below in angle brackets is a placeholder: take the real one from the
index and confirm it in the code.

## 1. Did the solve run at all?

Search the run's `full.lst` for `SOLVE from line`. A line that says `ABORTED` or `SKIPPED` means the solve never
ran: execution errors were pending, or generating the solve failed. A skipped solve sets model status 14 and solver
status 12, so an abort test on the status can fire with a message that says "infeasible". Stop here and go to
`rules/debugging_gams_errors.md`, which gives the forms and what each means: relaxing constraints will not help.

Then find which abort fired. Its message is near the end of `full.log`. The anomaly report (`index/gams/`, section on
abort sites) lists every run-time `abort` with its condition, message and guard; locate the one that matches, then
read it in the code. A run can hold more than one model: a second model solved inside a module phase has its own
failure branch and its own messages.

## 2. Read the failure branch before you read the output

The solve phase of the active optimization realization (`realization_index`) decides what a failed run leaves. Read
it and note:

- the retry loop: whether it re-solves the same time step with other solver settings, and how many times;
- where it turns on the solution listing (`solprint`), and whether `limrow` and `limcol` (set in `main.gms`) leave
  any equation listing;
- the abort test: which model statuses end the run. A status it tolerates lets the run go on, so a finished run can
  hold non-optimal time steps. Read the recorded status of every step, not only the last;
- what it writes before it aborts: `fulldata.gdx`, an archive of the GAMS scratch directory, a GDX per solved step.

An abort that does not unload `fulldata.gdx` first leaves the one written at the end of the last finished time step
(`core/calculations.gms`). Check which case you have before you read the GDX.

GAMS model status codes: 1 optimal, 2 locally optimal, 3 unbounded, 4 infeasible, 5 locally infeasible, 6
intermediate infeasible, 7 feasible solution (not proven optimal), 13 error no solution, 14 no solution returned, 19
infeasible with no solution. A status of 5 or 6 from a nonconvex model is not proof: another start point may find a
feasible solution, which is why retry loops exist. With CONOPT, a solver message that the linear constraints are
infeasible is proof: no point satisfies the linear constraints and bounds, whatever the nonlinear terms do. Read the
solver's message in the solver report, not only the status.

## 3. Find the binding constraint in the listing

Diagnose from the failed solve in `full.lst`. Search for `MODEL STATUS`, `INFEASIBLE (INFES)` and the solver's
messages. A long run of infeasible solves is often the retry loop giving up on one time step; count the solves since
the last time step that solved.

1. Read the size of the failure in the `REPORT SUMMARY` of the last solve: the number of rows marked INFES and the
   sum of infeasibilities (SUM, and MAX where printed). One or two rows in one region point to a regional corner, not
   a global squeeze.
2. If the solution listing was printed, find each row marked `INFES` and walk up to the nearest `---- EQU` or
   `---- VAR` header. That header names the equation or variable; its prefix names the module. The row label names
   the region or cell.
3. Read that equation's body: find it in `equation_index`, then open the code of the realization the run used (hub
   rule 8: for a finished run, its `full.gms`).

Several tiny violations across different equations in one region point to that region being at a corner of its
budget, not to one bug.

## 4. Read `fulldata.gdx` with care

The failed time step is not a solution. Levels and marginals stored for it are the solver's last, least-infeasible
iterate. They depend on the path the solver took and can change order between runs. Take the name of the binding
constraint from the INFES rows; take explanations and the effects of levers from the last time step that solved.

If the abort sits in a phase that runs before postsolve (check its site), postsolve does not run for the failed
step: the output parameters that postsolve assigns hold nothing for it. Read the variables and equations themselves. Their records hold level,
marginal, lower and upper as the solver saw them, with the bounds in force at the failed solve.
`gdxdump fulldata.gdx symb=<name> format=csv CSVAllFields` prints all fields; without `CSVAllFields` it prints the
level only. A GDX stores only non-default values, so a missing record is zero.

Under GAMS's default `solveopt` (merge), an instance of an indexed equation or variable that a solve did not generate
keeps the level and marginal of the last solve that generated it; a scalar equation whose `$` condition is false is
reset to zero. A nonzero marginal on a conditional equation does not prove the equation was
generated in that step: read its `$` condition. Check that the code does not set `solveopt`.

## 5. Separate data from structure

Heuristic, not proof: a failure in the first time step points to input data or calibration; a failure in a later
step to pressure that builds over time or a scenario that tightens.

For an equality or hard inequality on a fixed total (an area, a budget) with no penalty variable, test the
arithmetic outside the solver. Per region, add the lower bounds and fixings of the terms and compare the sum with the
total, from the records in `fulldata.gdx`. If the bounds alone exceed the total, no solver setting will help: the
cause is in what sets the bounds. Trace each bound with `bounds_index` (its guard and phase) and the ordering rule for
bounds in hub rule 7.

Then classify what feeds the binding constraint. Find each switch that reaches it in `switch_index` (its reader
sites), and ask what kind of reader it is:

- a `.lo`, `.up` or `.fx` line: a hard wall; a fixing makes a balance meet it exactly;
- a scenario column that raises a floor on a shared total: several modules' floors can stack on one total;
- a band on trade or self-sufficiency: it can remove the imports that would relieve a regional floor;
- a factor on a price or cost: a sign error can make the objective unbounded;
- the endpoints or denominator of a fader: where the macro's guard includes the endpoints, equal endpoints divide by
  zero (an execution error, see section 1) if their common year is one of the years the macro assigns. Read the
  macro body.

Combinations fail where each setting alone is feasible: only the sum of several floors exceeds what a region has, and
no single module's check can see it. Read what the scenario sets in `runscript_layer`, and the comments above each
switch it changes in `config/default.cfg`: some say that a value causes infeasibilities. Check the input data for the
failing region and step (zeros, negative values, missing years). If an earlier run of the same scenario solved,
compare the two runs' `full.gms` and the `Used data set:` lines of their `info.txt` with the `md5sum:` line after
each (`grep -A1 'Used data set' <run>/info.txt`; the same name can come with another md5 sum: `rules/run_provenance.md`) before you theorize.

## 6. Penalty variables

A penalty variable is a positive variable that enters a constraint on the side that relaxes it and enters a cost
equation with a large price. In a solved step, a nonzero level means the constraint it relaxes would otherwise be
violated: a warning of pressure. In a failed step, its level is part of the last iterate (section 4).

A constraint with an unbounded penalty variable cannot by itself make the model infeasible; it turns the violation
into cost. Infeasibility comes from constraints without one, or from a penalty variable that is fixed or bounded
above. Which constraints have one differs by module, by realization and by switch: some are fixed to zero unless a
switch turns their constraint on. Never assume one exists, or is missing. Find them: a module-private positive
variable that appears in a constraint and in a cost equation (`equation_index`, `declarations_index`), with any
fixing in `bounds_index`. Then read the code.

## 7. Test a hypothesis

- State the hypothesis as a prediction: which INFES rows should vanish or shrink, in which region and step.
- Propose one change per run. The runs are the user's: commands in the model folder are theirs, and a run start
  rewrites `main.gms` and every `input.gms` (hub). Where the code supports a start at a later time step (see
  `core/calculations.gms`), start from the step before the failure to save time.
- To find the binding group when the listing does not show it, relax one constraint group at a time. The first
  relaxation that solves shows a group that is sufficient to relieve the failure, not the only cause.
- In an over-determined corner, relieving the binding constraint often moves the infeasibility to the next one, and
  the run still fails. Diagnose again from the new failed solve; do not conclude that the fix failed.
- A fix that changes a default changes every run. Say so, and keep it apart from the diagnosis (hub rule 5).
- When the user works with you and you find a trap the index does not show, write a note (the hub's section on
  notes).
