# GAMS conventions in MAgPIE

Load this file before you read or write MAgPIE GAMS code. It states how the code is put together and how its
names and idioms work. It holds no facts about the current tree: module numbers, realization names, switches,
defaults, symbols and set members come from `index/gams/` and are proved in the code (hub rules 2 and 3). Angle
brackets mark placeholders: `<module>`, `<realization>`, `vm_<name>`, `q<NN>_<name>`, `"<member>"`.

## How the program is assembled

GAMS works in two passes. It first compiles the whole program text: every `$` directive (`$include`,
`$batinclude`, `$setglobal`, `$if`, `$ifthen`, `$macro`) is resolved and every included file is pasted in. Only
then does it execute the ordinary statements (assignments, `if`, `loop`, `solve`), in text order. Two
consequences follow:

- A `$if` or `$ifthen` is decided once, at compile time, even when it sits inside a presolve file that runs every
  time step. Code it rejects is not in the program at all. A run-time `if (...)` is in the program and is tested
  each time execution reaches it.
- Every phase file is pasted in at compile time, wherever its `$batinclude` stands. A phase "runs" when execution
  reaches its place in the text: once if the place is before the time loop, once per time step if it is inside.
  The assignments in an `input.gms` execute at the start of execution, before anything in the later phases. The
  realization index labels a phase "compiled, not executed" or "compiled; generated at each solve" from the files
  of the active realizations only (declarations only, or equation definitions besides); a realization you switch to
  can hold assignments there, so read its files.

The chain of files:

1. `main.gms` sets one `$setglobal` per module naming its realization, includes `core/macros.gms` and the core
   sets and declarations, and then batincludes the phases that come before the model statement and the time loop.
2. `$batinclude "./modules/include.gms" <phase>` stores the phase name and includes every module's `module.gms`,
   in the order `modules/include.gms` lists them (module order).
3. Each `modules/<module>/module.gms` includes the `realization.gms` of the realization whose name matches the
   module's `$setglobal`, with a line of the form `$Ifi "%<key>%" == "<realization>" $include ...`.
4. Each `realization.gms` includes the file for the current phase, if the realization has one. A module without
   that phase file contributes nothing to that phase, silently.
5. `main.gms` ends by including `core/calculations.gms`, which batincludes the remaining one-off phases and then
   holds the time loop and its per-step phases.

The ordered phase list, with the line that batincludes each, the extra phases that only some optimization
realizations batinclude from inside their solve phase, and the phase files in active realizations that nothing
ever includes, are in `index/gams/realization_index.md`. The order of the phases that run before a solve, and why
it matters for tracing, is hub rule 7; the rule that a phase only some optimization realizations include is a
guard is hub rule 5.

Some files in a realization folder are not phases. A phase file can `$include` another file of its own
realization (a block shared by two phases, for example); such a file runs wherever it is included. Find who
includes it before you say when it runs.

Equations are different from statements. The equation definitions are compiled once, but GAMS generates the
model from them at each `solve`, with the parameter values and bounds current at that moment. A parameter that
appears in an equation therefore takes the value its last assignment before that solve gave it.

The `model` statement in `main.gms` decides which equations enter the main solve. A module can declare a model
of its own and solve it inside one of its own phases; the main model statement then leaves that model out. Search
for `model ` and `solve ` before you say what the optimization contains or how often a step solves. The solve
statement itself, its objective and any retry or recovery solves are in the active optimization realization's
`solve` phase; read it there.

## The module and realization contract

A module is a folder `modules/<NN>_<name>/` with a `module.gms`, one folder per realization, and usually an
`input/` folder whose `files` list names the input files the module expects (`index/gams/input_inventory.md`).
A realization is a folder with a `realization.gms` and the phase files it needs. Not every realization has every
phase: one with no optimization content has no `equations.gms`. A folder under `modules/<module>/` without a
`realization.gms` is not a selectable realization (the realization index lists such folders).

What each phase file is for, by convention:

| File | Holds |
|---|---|
| `sets.gms` | sets used by this realization |
| `declarations.gms` | parameters, variables, equations, each with a description that ends in its unit |
| `input.gms` | scalars and switches with their code defaults, and the tables read from input files |
| `equations.gms` | equation definitions |
| `scaling.gms` | `.scale` attributes of variables and equations |
| `start.gms`, `preloop.gms` | one-off calculations before the time loop |
| `presolve_ini.gms`, `presolve.gms` | per-step work before the solve: bounds, starting levels, parameters for this step |
| `intersolve.gms` | per-step work between solves within one time step |
| `postsolve.gms` | per-step work after the solve: carry solved levels forward, fill the output parameters |

The file name tells you when the code runs, not what it does.

Sibling realizations of one module differ in their equations, phase files and symbols, and a family of names
(`<stem>` and `<stem>_<variant>`) promises nothing. Describe a realization only from its own files; label a
non-active one as such (hub rule 5).

A realization may carry `not_used.txt`, a list of interface symbols (name, type, reason) that this realization
does not use. A hit there is not a reader.

Several sections of the code are written by the start scripts, between `R SECTION START` and `R SECTION END`
markers: the module list in `modules/include.gms`, the realization lines in each `module.gms`, the phase lines in
each `realization.gms`, the output declarations and definitions, the region- and cluster-dependent sets in the
core, and a few module sets whose members are read from input files.
`scripts/start_functions.R` regenerates them at every run start (with `gms::update_fulldataOutput`,
`gms::update_modules_embedding` and its own set updates). Never edit inside these markers by hand: the next run
overwrites the edit. The same scripts rewrite switch defaults in `main.gms` and every `input.gms` (hub rule 8 and
"How to answer", step 2).

Phase files share their names across every module and realization, so a bare file name is ambiguous. Cite the
full path from the model root.

## Names

The coding etiquette in the header of `main.gms` defines the naming system. Read it there; in short:

| First letter | Kind |
|---|---|
| `q` | equation |
| `v` | variable |
| `s` | scalar |
| `f` | file parameter: data as read from a file |
| `i` | input parameter: affects the optimization, not affected by it |
| `p` | processing parameter: affects the optimization and is affected by it |
| `o` | output parameter: affected by the optimization, no effect on it |
| `x` | output parameter that external postprocessing requires |
| `c` | switch from the configuration |
| `m` | macro |

A second part gives scope or form:

- `m` after the first letter (`vm_`, `pm_`, `im_`, `fm_`, `sm_`): an object shared between modules, or between a
  module and the core. Change these with care: other modules read them.
- a two-digit module number (`v<NN>_`, `p<NN>_`, `s<NN>_`, `c<NN>_`, `q<NN>_`): an object of that module only.
- `c` after the first letter (`pc<NN>_`, `pcm_`): a value for the current time step, without a time index, with a
  time-indexed counterpart. In practice most such parameters are set in postsolve from a solved level and read in
  the next step (see "Carrying values between steps").
- `ov_`, `ov<NN>_` and `oq<NN>_`: an output parameter holding the levels and marginals of a variable or an
  equation (see "Output parameters").

Suffixes give the level of aggregation: none for the most detailed form, `_reg` for regional, `_glo` for global,
`_<set>` for an aggregate over a set. A cell-level interface variable often has a regional counterpart read by
other modules than the cell-level one; check which of the two a reader actually uses.

Sets take no prefix. A set used in one module only carries that module's number as a suffix (`<name><NN>`); a set
used in more than one module carries none. A name without a suffix can still be declared inside a module, and
then it exists only when that module's realization is active. The name does not tell you where a set is declared;
the sets index does.

The prefix records what the authors intended. It is not proof of who reads a symbol: take the readers from the
role map and the code (hub rule 4). A name recalled from memory may have changed scope and prefix since (a file
parameter that gains a second reading module, for instance, moves from `f<NN>_` to `fm_`); look it up.

## Sets and indices

The core declares the regions `i`, the super-regions `h`, the clusters `j` and the mapping `cell(i,j)`; the start
scripts rewrite their members from the input data. Regional totals are written as `sum(cell(i2,j2), ...)` in
equations, and mostly as `sum(cell(i,j), ...)` in assignments.

`i2`, `j2` and `h2` are not aliases. They are dynamic subsets of `i`, `j` and `h`, set to every member in the core,
and equations are declared over them. An optimization realization can shrink them to solve one part of the world
at a time. Read an equation over `j2` as "over the clusters currently in the solve".

Aliases (`t2` for `t`, and others) let one set appear twice in an expression. Dynamic sets are reassigned at run
time, often per time step, so their members cannot be read from the declaration. The sets index lists the
aliases, and for each dynamic set the assignments it parsed; it can miss some, so search the code for `<set>(`
assignments as well.

When you name members, read every data statement of the set and give every member, with its exact label (hub rule 3
holds for labels as for names). A later data statement under `$onMulti` adds members, one under `$onMultiR` replaces
them, and the start scripts can write one; for a run, read every data statement of the set in its `full.gms`, in
order. Report `sum(<set>, ...)`
as written; do not expand it into members you remember, which drops or invents members. Some sets are declared under
`$if` on a switch, so their members depend on the configuration.

## Time

The time loop is in `core/calculations.gms`, not in `main.gms`. Its shape (a sketch, not the code):

```
loop(t,
    ct(t) = yes;
    <per-step phases before the solve>
    <solve phase and intersolve, inside a loop that can solve again>
    <postsolve phase>
    ct(t) = no;
);
```

Time sets:

- `t_all` is the steps a run can simulate, a subset of `t_ext`, which extends further for look-ahead data; `t` is the
  simulated time steps; `t_past` is the steps with observed data. `t` and `t_past` are both subsets of `t_all`, each
  filled under `$if` from a switch. They are not a partition: a step can be both simulated and historical, so a
  historical test is needed inside the loop. Read both sets for the configured switches before relying on either.
- `ct` is the current step: one member while a step runs. It is a plain set, not a GAMS `singleton set`.

Inside the loop, phase files index by `t`: the loop controls it, so `p<NN>_<name>(t,i)` is this step's slice.
Equations cannot see the loop index. They reach the current step through `ct`, and because `ct` is not in the
equation's domain it must be controlled by a sum:

```gams
q<NN>_<name>(i2) ..
    v<NN>_<name>(i2) =e= sum(ct, f<NN>_<factor>(ct,i2)) * vm_<name>_reg(i2);
```

Writing `f<NN>_<factor>(ct,i2)` bare in an equation is GAMS error 149, "Uncontrolled set entered as constant".
The same `sum(ct, ...)` wrapper appears in `$` conditions on equations.

Lags and tests:

- `t-1` is the previous member of `t`, the previous simulated step. Steps can be of different lengths, so `t-1`
  is not a fixed number of years back. At the first step it refers to nothing: it reads as zero on a right-hand
  side, and an assignment to it does nothing.
- `ord(t) = 1` is the first simulated step, not the first year of `t_all`.
- `sum(sameas(t_past,t),1) = 1` tests whether the current step is historical. The last historical step is found
  with `ord(t) = smax(t2, ord(t2)$(t_past(t2)))`.
- The time macros in `core/macros.gms` turn a step into a year (`m_year`), give the years since the previous step
  (`m_yeardiff`) and the length of the current step for use in equations (`m_timestep_length`). Read their bodies
  before relying on an edge case such as the first step.

A guard covers its own body and nothing else. A statement next to an `ord(t) = 1` block, or one indexed by a fixed
year label instead of `t`, can run every step and recompute from that fixed year each time. A statement that
reads like a bridge from history to projection can be unguarded. Read the enclosing `if` or `$if` before you
call a statement calibration, initialization or a transition.

## Carrying values between steps

The common pattern: postsolve copies a solved level into a parameter, and the next step's equations or presolve
read that parameter as the previous step's value.

```gams
* postsolve.gms
pc<NN>_<name>(j,<set>) = v<NN>_<name>.l(j,<set>);
```

The parameter is not necessarily what the solver returned. Its own module or another can rewrite it, or one slice
of it, in the rest of this step's `postsolve`, or in `presolve_ini` or `presolve` of the next step (in that order),
before the next solve reads it; `start` and `preloop` run once, before the time loop (`core/calculations.gms`). Trace
every assignment in phase and module order (hub rule 7), and take each slice's populator separately (hub rule 4).

Assigning `.l` before a solve sets the solver's starting point. It constrains nothing: the solved level can end
anywhere the bounds allow, though in a nonlinear solve the start can decide which local solution is found. Bounds behave as the hub states (rule 7): each attribute keeps its last assignment,
across time steps, until something overwrites it. A bound set under a historical guard therefore stays in force
after history ends unless the code resets it in the `else` branch or later; never assume bounds are released.
Read the attribute itself: `.lo` keeps a variable at or above a value, `.fx` sets it, and "constrained to
history" can mean either.

## Switches

The switch index lists each configuration key with its default and its form. The form decides how the code
consumes it:

- `$setglobal <name> <value>`: text, substituted wherever `%<name>%` appears, at compile time. It is consumed in a
  `$if` or `$ifthen` test (the rejected code is not compiled), as a quoted label in an index
  (`p<NN>_<name>(t,"%c<NN>_<switch>%")`, which picks one slice of a parameter), or, for the realization
  selectors set in `main.gms`, in `module.gms`. `$if` compares case-sensitively and `$ifi` does not.
- a scalar with a default between slashes in `input.gms` (`s<NN>_<name> <description> / <value> /`): a number,
  tested at run time, typically `if (s<NN>_<name> = 1, ...)` or in a `$` condition. Some such scalars have no
  configuration key and change only when the source is edited; the switch index lists them apart.
- a set whose members the configuration replaces: membership selects where something applies.

The start scripts write the configuration's value into the source at run start, so a file after a run holds that
run's value, and the committed code default can differ from the configuration. For a default run the authority is
`config/default.cfg` (hub, "How to answer", step 2). Find the switch's readers before you describe what it does
(hub rule 5, and "When the index cannot help").

## Macros

All macros are defined in `core/macros.gms`, which `main.gms` includes before any module code. Macros named for a
module (`m<NN>_<name>`) are defined there too. A macro is text substitution at compile time, so:

- A macro can assign or fix. `m_boundfix(x, <domain>, <attribute>, <tolerance>)` fixes `x` at the attribute named by
  its third argument (`l`, `lo` or `up`) wherever the two bounds are closer than the tolerance. A search that skips
  macro arguments misses such writes (hub rule 4 and "When the index cannot help").
- A macro body can use names that are not among its arguments (`ct`, `t2`, `j2` and others). It works only where
  those names are in scope and controlled, and the body decides which set it reads.
- A macro body can hold constants (a step length, a horizon). Read the current body before you rely on an argument
  order or a constant; no index product carries the macro definitions.

Where a macro is expanded matters for hub rule 6. A growth or interpolation curve expanded in a parameter
assignment produces a coefficient the solve is handed; it is not solved. Check whether the expansion sits in an
equation or in an assignment before you say a module "models" the curve.

## Hub rule 6 in practice: computed, parameterized, hybrid, data

Say that MAgPIE "models X" only when X is computed during the run, in an equation or a phase-file assignment, by a
form that comes from a mechanism (a balance, kinetics, physiology, an optimization condition) and that responds to
the simulated state. Fitted constants that scale such a term do not undo this; name them. The shapes below are
illustrative, not code from the tree.

| Class | Shape | Say |
|---|---|---|
| Computed | `vm_<a>(j) =e= <form>(vm_<b>(j), ...)`, the form from a balance or an optimization condition | "the model computes X from ..." |
| Parameterized | a rate or factor read from an input file or fitted to data, standing in for the process, applied to a parameter or to data, with no variable the solve chooses: `p<NN>_<e>(t,i) = f<NN>_<ef>(i) * f<NN>_<n>(t,i)` | "applies a factor read from `<file>`" |
| Hybrid | an exogenous rate times a quantity the solve chooses (an area, an input): `vm_<e>(i) =e= f<NN>_<ef>(i) * vm_<n>(i)` | "the amount follows the chosen area; the rate per unit is read from `<file>`", and say which parts are decisions |
| Data | the value is an input, used as read | "taken from `<file>`" |

A mechanistic shape is not a mechanism. A growth curve expanded in a phase-file assignment, with its parameters read
from an input table, gives the solve a table of coefficients: a parameterization calibrated to data, though the
shape comes from biology (the section on macros says how to check where a curve is expanded). A rate computed in R
and read as a table is a parameterization whether the model evaluates it in the solve or before it; name the R
function that made it (hub rule 7).

These call for the three checks of rule 6 before you write the sentence: the words "models", "simulates", "accounts
for", "responds to" or "is calculated from" followed by an environmental condition; an `f` or `i` prefix on the
right-hand side; a `$include`d data file. Each calls for a check, not a verdict.

## GAMS semantics you need to read the code

- `$` on the left of an assignment restricts which elements are assigned; the others keep their values:
  `a(j)$(<cond>) = <expr>;`. `$` on the right makes the term zero where the condition fails, and assigns every
  element: `a(j) = <expr>$(<cond>);`. The two differ wherever `a` already held a value. The same holds for a bound:
  `vm_<name>.fx(j)$(<cond>) = 0;` leaves the other elements' bounds as they were.
- `$` after an equation's domain (`q<NN>_<name>(j2)$(<cond>) ..`) decides which instances of the equation exist
  in the solve. Read it before you say a constraint applies everywhere.
- A bound on a slice covers only that slice: `.fx(j,"<from>","<to>")` says nothing about other pairs, while
  `.fx(j,<set>,"<to>")` covers every member of `<set>`, the diagonal included, and a later `.up` on the diagonal
  can reopen it.
- `sameas(a,b)` is true when two labels are equal; `ord` is a position in an ordered set; `card` is a set's size;
  `smax` and `smin` are maximum and minimum over a set.
- Attributes: `.l` level, `.m` marginal, `.lo` and `.up` bounds, `.fx` both bounds, `.scale` a scaling factor that
  acts only when the model's `scaleopt` is set (each model's own code sets it, not always in the same module). Words
  for them: hub rule 11.
- Input data enter through `table` or `parameter` statements whose data are `$include`d between `$ondelim` and
  `$offdelim`. This happens at compile time: the files on disk when the run compiles are the data the run uses.
  `$if exist "<file>"` makes a file optional.
- A `*` in the first column starts a comment, and `*'` is a documentation comment (collected in
  `index/gams/goxygen_extract.md`). `$ontext` and `$offtext` comment out a block. There is no end-of-line comment:
  `#` is not a comment, and a `*` inside a line is multiplication. A search hit on a commented line is not code.

## Interfaces between modules

Modules share data through interface symbols (the `m` second letter). Within a time step they meet in the
simultaneous solve: one module's equation populates a variable that another's equation reads, and the solver
settles both at once (hub rule 7 on single-cause stories). Across time steps they meet through parameters set in
postsolve and phases before the next solve.

A shared symbol read by two modules gives two parallel readers, not a hand-off from one to the other. A hand-off
needs the second module to read a symbol the first populates. Open both ends in the code before you draw a chain
of modules, and keep a module that contributes a slice to an aggregate apart from a module that reads the
aggregate.

## Output parameters

For each variable and equation that the output generator covers, the declarations gain a parameter named `o` plus
the symbol's name, with an `m` before the first underscore dropped (`ov_<name>`, `ov<NN>_<name>`, `oq<NN>_<name>`),
indexed by `t`, the symbol's own domain, and a last dimension `type` that selects the attribute (its members are in
the sets index). Postsolve fills them from `.l`, `.m` and the bounds of this step.
Both sections are generated (see the R sections above). How to read them in a GDX or a report:
`rules/reading_outputs.md`.

## Writing or changing code

- Put each statement in the phase that matches when it must run. A bound set for one step stays for later steps
  unless reset.
- Declare each symbol in `declarations.gms` (or a scalar in `input.gms`) with a description ending in its unit,
  and follow the prefix and suffix system. The etiquette in `main.gms` asks for units that keep values in a
  narrow range around one, and for the model's standard units.
- Declare equations over `i2` and `j2`, and reach time-indexed data through `sum(ct, ...)`.
- A change to an interface symbol touches every module that uses it, in every realization a user can select,
  not only the active ones. Take them all from the role map and read each site.
- A new switch needs its declaration in the source (`$setglobal` or a scalar default) and a key of the same name
  in `config/default.cfg`; the start scripts match the two by name.
- Input file names must be unique across the model (the etiquette in `main.gms`): input files are extracted into
  the same folder, where one would overwrite another.
- Reading the code is not a compile. Say that a change is untested until the user has compiled and run it.
