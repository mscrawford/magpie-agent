# Reading outputs

Load this file before you interpret a GDX file or a report. It covers the third code base: `fulldata.gdx` ->
magpie4 -> `report.mif`. The hub's rules hold throughout; this file adds the method for outputs.

## What a run folder holds

A run folder sits under `output/` in the model root by default (`cfg$results_folder`), elsewhere if the user set
it or moved it after the run (its `config.yml` keeps the original path as `results_folder`). As in the hub, model files are named from the model root, and
commands run there. GAMS writes `fulldata.gdx` with `Execute_Unload` in `core/calculations.gms`,
once per time step, after the postsolve phase of every module. Each write replaces the last, so the file holds the
state after the last finished time step. R output scripts (`scripts/output/`) then write the reports and the
gridded files. The folder also holds copies of input files, made at run start from a list in the configuration;
magpie4 reads some of them. So not every file in a run folder comes from the GDX.

For which model code, input data and magpie4 belong to a run, follow hub rule 8.

## Reading a GDX

Variables and output parameters are different symbols:

- A variable without a time dimension holds only the attributes of the last solve that wrote it: level, marginal,
  lower and upper bound.
- The postsolve files copy the modules' variables and equations into output parameters, between the `R SECTION START`
  and `R SECTION END` markers: `ov_<name>` for a variable (`ov<N>_<name>` when the variable is module-private) and
  `oq<N>_<name>` for an equation. An output parameter adds a time dimension and a last dimension, `type`, declared in
  `core/sets.gms`, that holds the four attributes. It keeps every time step.
- Other parameters are whatever their last assignment made them. Look for it in every phase: one may be computed
  before the solve, set from levels in postsolve, or read from an input file.

To map an output parameter to its variable or equation, read the assignment in the postsolve (for a finished run,
in its `full.gms`). The declarations index gives each output parameter's domain and unit. The role map gives who
declares, populates and reads the variable behind it (hub rule 4).

When you read a value:

- Select one attribute. Summing or plotting across `type` mixes levels with bounds, and an unbounded upper bound
  reads as infinity.
- GAMS does not store a zero entry of a parameter. An absent record reads as zero, not as missing.
- A marginal is zero where a constraint does not bind or a variable lies strictly between its bounds. Its sign and
  size make sense only against the objective the solve statement names. Hub rules 7 and 11 govern how you talk about
  levels and marginals.
- The optimization realization records the solver status of each time step. Read that record before trusting a
  step's values.

When a run aborts after a failed solve, the active optimization realization's solve phase writes `fulldata.gdx`
itself and stops. The postsolve of that step never runs. The output parameters therefore end at the previous step,
while the variables hold what the failed solve left. Read the abort condition in the solve phase of the active
realization before you say which statuses stop a run. A model that a module solves in its own phase can unload and
abort the same way (the anomaly report lists the abort sites). If that phase runs before the main solve, the main
solve never ran in that step: the main model's variables hold the previous step's solution, as changed by the
levels and bounds the phases before the abort assigned.

To read a GDX in R, start R as the hub says ("Sources outside the model"), never in the run folder. magpie4 reads with
`gdx2::readGDX`; to read an output parameter as it does, select the attribute:

```r
gdx2::readGDX(gdx, "ov_<name>", select = list(type = "level"))
```

## From a report variable to the code

A report variable reaches the model through three layers: the report function that names it, the symbols it reads,
and the GAMS code that sets those symbols. Trace them in this order.

### 1. Fix the version

Find which magpie4 wrote the report by hub rule 8: `python3 magpie-agent/gen/pins.py --run <run-folder>`. Its
`report writer` lines name, for each report in the folder, the magpie4 that wrote it, or say that it is unknown; with no
report in the folder they name none. When none names the run's R session, a `run-end session` line names its magpie4,
which ran the run-end output scripts and so is the code of the other files they wrote. Its magpie4 row says OTHER WRITER
when one of these lines names a magpie4 not shown to be the run's `renv.lock`'s (another version or commit, a commit
recorded on one side only, another kind of build). Read magpie4 only in its clone, `.cache/sources/magpie4/`. If the
clone's row does not match, either say which version you read or offer the user
`python3 magpie-agent/gen/sync_magpie4_clone.py --renv-lock <lockfile>`, with the lockfile
`python3 magpie-agent/gen/pins.py --run <run-folder> --full` names. Offer nothing for a row or a lockfile that says
LOCAL BUILD (installed from a local folder): its code was that folder on the machine that installed it, perhaps with
uncommitted changes, so it cannot be read here, and without a commit (no `RemoteSha`) the sync script refuses it; say
which version you read and that. The same holds for SOURCE UNKNOWN (no record of where the build came from: it may be a
local one). That command needs the network, and it replaces the only clone. Without `--renv-lock` it follows
`input/renv.lock` in the model root, the input data's lockfile, which can pin another magpie4 than the run's, else the
model root's `renv.lock`. `python3 magpie-agent/gen/sync_magpie4_clone.py --check` compares the clone only with that
lockfile; take the verdict from `gen/pins.py`.

### 2. Use the index when it is served

When the `magpie4` line of the status command says fresh or built, start in `index/magpie4/gdx_readers.json` (or
its `.md` view) to find where to read. It locates; the code proves (hub rule 2). Open every line it cites before you
rely on it, and read the clone as below for whatever it does not resolve. Each field is a parser's claim about the
code, not about a run: its `how_to_read` defines every field.

- `symbols`: for each name passed to `readGDX`, the calls that read it, each with its function and `file:line`, its
  `format`, `react` and `select` arguments, and `names_in_call`: the names that call is given together (all its
  symbol arguments), which with `format = "first_found"` are fallbacks. Names one argument is given instead, from
  another assignment or another loop element, are `alternatives`, not fallbacks. A name that a helper takes as an
  argument is listed at the caller that passes it, with `read_at` naming the `readGDX` line; `via` says how a name
  not written in the call was found.
- `optional` says that a missing name makes `readGDX` return nothing without a warning or an error: `react` silent
  or quiet, or `format = "first_found"` (or `"f"`) with plain names (no wildcard `*`) and no `type` argument. It is
  read from gdx2 0.6.0; the input lockfile may pin another gdx2, and a `try()` around the call is not taken into
  account.
- `conditional` marks a read inside an `if` or `else` branch and gives the conditions. `maybe_set_members` marks a
  name reached through `v <- readGDX(gdx, v)` in a branch that runs only when `v`'s values are not all elements of
  the set it tests (the `if` branch of `!all(v %in% ...)`): such a name may be a set element that is never read as
  a symbol. `infeasible`
  marks a name from an argument's default or a caller's literal in a branch whose test rules that value out
  (`regglo` under `if (level == "iso")`); it is not counted and is in no function's list. None of these says
  whether a run takes the branch: read the lines around it (hub rule 5).
- `functions`: for each function, the symbols it reads, the package functions it calls and its callers. The calls
  it follows are those by name, those named in a string (as `getReport()` names its report functions), functions
  passed to `lapply()` and the like, and a function named by a string for an argument the callee calls through
  `get()`, `match.fun()` or `do.call()` (as `gdxAggregate()` calls its `weight`); `conditional` marks a call that
  sits in an `if` or `else` branch of the caller. `reads_through_calls` is what it reaches through those calls; a
  call it does not follow is not in it.
- `unresolved`: the symbol arguments it could not name, with the reason: names built with `paste0()`, variables
  assigned from an expression, arguments that no caller in magpie4 passes; and, as `dynamic dispatch`, calls by a
  name it could not read, among them a local function's name passed to another function's `get()`, which that
  `get()` does not see. An object given where a function name could be (`weight = land[, , "cropland"]`) makes no
  call by name: it is listed in `not_names`, not here. A symbol absent from `symbols` may still be read. Before you
  say that magpie4 does not read a symbol, search the clone (hub rule 9).
- `run_folder_reads`: `dirname()` of the GDX path, and the file readers it traced to the run folder (step 4). A
  reader marked `not traced` may read anything.

The product describes the clone, which need not be the magpie4 that wrote a run's report: step 1 decides that, from
the run folder (hub rule 8), and a clone that matches the checkout's pin can still differ from the run's. When the
clone is not the run's magpie4, or the line says it is not the pinned one, name the clone's version once per
answer, before the first line number you cite from it.

### 3. Find the report function

Find the output script that wrote the file: `report.mif` comes from
`scripts/output/rds_report.R`, which calls `getReport()`. The run's `config.yml` lists the output scripts started at
run end; a script run later may have left a dated lockfile (`rules/run_provenance.md`). That
function, in `R/getReport.R` of the clone, lists every `report<Topic>()` call the report makes. A report function
that is neither on that list nor called from one on it does not write `report.mif`; other top-level functions use
it for other reports. Other output scripts can append to `report.mif` later, so a variable with no source in
magpie4 may come from one of them: read the description lines of the scripts the run ran. Locate a function by its
definition (`<name> <- function`), not by the file name; a file can hold more than one.

Most names are assembled at run time from pieces: a fixed prefix, display names, a unit string held in a variable.
A search for the full name will usually fail. Search the clone's `R/` folder for one distinctive piece instead: a
single level of `<Category>|<Subcategory>`, or the unit. Names in `report.mif` carry summation markers (`|+|`,
`|++|`), documented in `getReport()`; a name copied from a plot or a mapped export may lack them. Some display names
come from a lookup in the magpiesets package, not from magpie4's text; the clone's `NAMESPACE` lists what magpie4
imports from it. When a piece matches nowhere, search for the set element it displays.

### 4. Follow the calls down to the GDX

A report function rarely reads the GDX itself. It calls extractor and aggregation helpers, and they call `readGDX`.
The symbols read are mostly output parameters, other parameters and scalars, so a reported number is not always a
solved level. Follow every call until you reach the `readGDX` lines, and note for each:

- Every symbol name. A call can list several, with `format = "first_found"`: the first name present in the GDX wins.
  These fallback names cover older model versions, so check which one the run's GDX holds.
- The attribute selected (`select = list(type = ...)`): a level or a marginal.
- What happens when no name is found. Many calls pass `react = "silent"` and then branch on an empty result, so a
  missing symbol can drop a variable without an error.
- Any file read from the run folder directly, bypassing the GDX. Search the chain for `dirname(normalizePath(gdx))`.
  Some such files are copies of inputs; others are written by other output scripts, so the result depends on
  whether those scripts ran first. Some functions also read the run's `config.yml`.

Regional and global values are aggregated in R, often with weights. A value in the report can differ from the GDX
symbol because of that aggregation, a unit conversion, a fallback name or the status filter below. Say which.

### 5. Cross into GAMS

For an output parameter, read its postsolve assignment, then trace the variable by hub rules 4 and 7. For another parameter, find every assignment to it; for an input, follow it to its file and the R function
that produced it (hub rule 7 and the hub's "Boundaries between the code bases"). For a finished run, read the code in its
`full.gms`.

Cite magpie4 as `magpie4/R/<file>.R:<line>` (hub rule 3), and name the version you read, once per answer, when
the pins row does not match.

## When a variable is missing or empty

- `getReport()` runs each `report<Topic>()` call in its own error handler and prints one message line per call.
  Read every line of that list in the log of the script that wrote the report. A dropped function shows `ERROR ...`
  (it failed, or returned no magpie object, wrong years or regions, or data names that contain dots),
  `no return value`, or the text it returned. Only warnings are raised again, so zero warnings proves nothing. This
  code has changed between magpie4 versions: read `tryReport` and `tryList` in the clone at the run's version.
- `getReport()` takes a `filter` argument naming the solver statuses it accepts. From the first time step whose
  status is not accepted, every value of every later step is set to `NA`. Read the default in the clone and the
  status record in the GDX.
- A name without a unit gets an empty unit, `( )`, and a warning.
- Different magpie4 versions add, rename and drop variables, and change aggregations. Check the version (step 1)
  before you call an absence a model result.

## Before comparing runs

Check these before you read a difference as an effect of the scenario:

- Model code: compare the runs' `full.gms` files and `config.yml` files. A start script can set more than the switch
  the user names (hub, "How to answer").
- Input data: compare the `Used data set:` lines of each run's `info.txt` and the `md5sum:` line
  after each (`grep -A1 'Used data set' <run>/info.txt`): the same name can come with another md5 sum (`rules/run_provenance.md`). Clusters, regions and
  time steps come from the data and the configuration, so they can differ between runs.
- magpie4: run `python3 magpie-agent/gen/pins.py --run <run-folder>` for each run. Reports written by different versions
  differ for reasons outside the model.
- Status: read every time step's solver status in each run. A run with a failed step has `NA` from that step on, or
  an earlier end.
- Units and meaning: read the unit in each report name, and each GDX symbol's unit in the declarations index. Know
  whether a variable is a stock at a time step or a flow, and over which period.
- Resolution: the GDX holds cluster values; the report holds regions and a global total, aggregated in R; gridded
  files come from separate output scripts. Compare like with like.
- Marginals: a marginal from each of two runs comes from two separate optimizations. Do not explain their difference
  by one cause (hub rule 7).

The model's output scripts include scripts that merge or compare several runs. Read the one you use in
`scripts/output/` before you trust its output; it reads each run's own report files.
