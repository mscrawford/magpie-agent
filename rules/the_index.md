# The index

Load this before you search a product of `index/` in a session; `gen/lookup.py` (below) does not need it. The hub's rule 2 holds: the index locates, the code proves.

Built per checkout by the status command, never committed. Three products, one per code base:

- `index/gams/`: from the model tree. `MANIFEST.json` says what tree it was built from. Each product is a `.md` file
  for reading and a `.json` file for scripts.
- `index/r/`: `functions`, `callgraph`, `unresolved_calls` and `build_log`, from the clones of the packages the
  build covers (the `r` line names any it lacks); and, only when input data are on disk, `boundary` (which function
  produces which input file) and `liveness` (rule 5), which also read the input files and the model's scripts. Each
  is a `.json` file.
- `index/magpie4/`: `gdx_readers`, from the magpie4 clone (`rules/package_clones.md`): the `readGDX` calls that read each name, with
  their fallback names, the `if` and `else` branches around them, the names that may be set elements rather than
  symbols, and the reads in a branch that the value naming them rules out; what each function reads and which calls
  the parser follows; what it could not resolve; the files read from the run folder. A `.json` file, whose
  `how_to_read` defines every field, and a `.md` view. It
  describes the clone, whose version the `magpie4` line names; that need not be the magpie4 that wrote a run's
  report (rule 8).

For a name in the GAMS code (a switch, variable, parameter, equation, set or input file), first run
`python3 magpie-agent/gen/lookup.py NAME`. It prints what the model's files and `index/gams/` hold on that name: kind,
declaration, a switch's default and the options its comments name, who fills and reads it, the bounds, a set's members,
each with its `file:line`. It takes the name in the forms the code writes: `NAME.l`, `NAME(j)`, `%NAME%`, `cfg$gms$NAME`.
Beside a line it says when the line does not apply, or only sometimes:

- `[NOT ACTIVE: ...]`: in a realization that `config/default.cfg` does not choose.
- `[branch off by default: ...]`: under a compile-time `$if` that the defaults switch off.
- `[a test, false by default]`: the `$if` or `$elseif` test itself. A run that reaches the line makes it; what it guards is off.
- `[only if: ...]`: under a `$if` that the defaults do not decide.
- `[file not included by the active optimization]`: in a phase file that never runs with the chosen solver realization.
- `[in if (...)]`, `[in loop(...)]`: inside these run-time blocks.

Above 60 lines it prints the number left and the `--all` command that prints every line. A line that ends in `... [cut]`
is cut; `--all` prints it whole. It refuses a missing or stale index. Its lines locate; open the code before you cite
one. `filled by` and `read by` hold for a default run and are to be copied as they stand; `only in code that a default run
leaves out` names the modules whose other realization, or a branch that is off, does it.

For any other question, search the product (`command grep -n NAME magpie-agent/index/gams/<product>.md`) or
read the lines you need. Never open one whole: the larger ones hold 300 to 900 KB, more than a model's context can take.

| Question | Product |
|---|---|
| Which realizations exist, which is active | `realization_index` |
| A switch: its default, where it is declared, where it is read | `switch_index` |
| Who declares, populates and reads an interface symbol, by slice | `role_map` |
| An equation's body and the symbols on each side | `equation_index` |
| A symbol's domain, description, unit; the macros, models and output files | `declarations_index` |
| Bounds and fixings, each with its run-time guard and phase | `bounds_index` |
| Set members, in every dimension; the sets declared without a list, and the statements that fill them | `sets_index` |
| Which input files a module lists, and, for a file on disk, the R call its header names | `input_inventory` |
| Files the start scripts regenerate from data (sets, coupling inputs); they also rewrite `main.gms`, every `input.gms`, the output sections and the module embeddings, which this product does not list | `regenerated_at_run_start` |
| What a start script or scenario table sets | `runscript_layer` |
| The model's own documentation comments: the authors' intent, which can lag the code | `goxygen_extract` |
| Facts that look wrong: dead switches, names that point at nothing, sets that do not partition, and more | `anomaly_report` |
| Which R function produces an input file; which function reaches which by a `calcOutput` or `readSource` call with a literal type (no other calls); which `calc*` functions are active | `index/r/` |
| Where magpie4 reads a GDX symbol; what a report function reads and calls, as far as the parser follows | `index/magpie4/gdx_readers` |

Some products state what they could not resolve; none is complete. A gap in the index is not an absence in the code.
An R index the `r` line calls partial lacks the packages it names.

The bounds index gives each bound its guard (the `if`, `else` and `loop` blocks around the statement) and its phase.
A bound under a guard applies only when the guard holds, so look up the switch's default before saying the bound is
active; a bound in a phase file applies only if the active optimization realization includes that phase. A "phase"
that is not a phase name is a file another phase includes: find who includes it. The bounds index does not list
fixings made by macros (`core/macros.gms`), and it does not track compile-time `$if` lines; `gen/lookup.py` prints both.
