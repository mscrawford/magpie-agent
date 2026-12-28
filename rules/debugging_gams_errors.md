# Debugging GAMS compile and execution errors

Load this file when a run does not compile, or an execution error stops it before a solve runs. GAMS reports an
`abort` as an execution error too, so route by the abort's message and what precedes it: if a solve ran and returned
an infeasible status, use `rules/debugging_infeasibility.md`. For GAMS idioms and the model's naming rules, load
`rules/gams_magpie_conventions.md`.

## Three stages, three places to look

1. Compile errors appear in the compilation section of `full.lst`. GAMS marks each with a `****` line and a
   `$<code>` under the offending token. The log reports `*** Status: Compilation error(s)`, and nothing executes.
2. Execution errors appear in the execution section of `full.lst` as `**** Exec Error at line <N>: <message>`, and
   in `full.log` as `*** Error at line <N>: <message>`. Examples: `log: FUNC SINGULAR: x = 0` (log of zero), `log: FUNC
   DOMAIN: x < 0` (log of a negative number), `division by zero (0)`, and `Execution halted: abort '<message>'` for
   an `abort` (`abort$1 '<message>'` for a conditional one). Each adds to the
   `execerror` count. Code can reset the count (`execerror = 0`), which hides earlier errors from every later test
   of it.
3. Solver infeasibility: the model compiled and executed, a solve ran, and its model status is infeasible. Only
   this case belongs in `rules/debugging_infeasibility.md`.

Before you treat a run as infeasible, search `full.lst` for `SOLVE from line`. Three forms mean the solve never ran:

- `ABORTED`, with `**** EXECERROR=<k>` on the next line: `k` errors were pending when GAMS reached the solve, and
  GAMS stopped. This is the form under the default execution-error limit (the `ExecErr` command-line option).
- `ABORTED, EXECERROR = <k>` on one line: generating this solve failed. Either a variable's lower bound exceeds its
  upper bound (`**** Matrix error - lower bound > upper bound`, then the variable with `(.LO, .L, .UP = ...)`; trace
  each bound with `bounds_index` and hub rule 7), or an `Exec Error` arose at an equation's line.
- `SKIPPED, EXECERROR = <k>` on one line: either cause, with `ExecErr` above the count. GAMS goes on. The skipped
  solve sets model status 14 and solver status 12, so an abort test on the status can report "infeasible", and the
  message misleads.

`full.log` shows `*** SOLVE aborted` or `*** SOLVE skipped`. If any of these is there, find the errors; do not relax
constraints or read marginals. Some solve phases test `execerror` before their solve and abort with their own
message; a solve in a module's own phase may have no such test. The anomaly report (`index/gams/`, section on abort
sites) lists each `abort` with its condition and message.

## Errors cascade: find the first one

A failed compile often reports hundreds of errors. The listing gives them in source order, not causal order, and
almost all follow from one or two root errors near the top. Do not start from the last error or from the count.

1. Search `full.lst` for `$`. GAMS marks the offending token by a `$<code>` in a marker line directly beneath the
   echoed source line:

   ```
   <line>  <echoed source line>
   ****        $170  $170
   ```

   The first marker in the file is usually the root error.
2. Tally the codes to see the shape of the failure. Under GAMS's default `errmsg=1`, each message sits under its
   marker line, so this works:

   ```bash
   command grep -oE '^\*\*\*\* +[0-9]+  ' <run>/full.lst | sort | uniq -c | sort -rn
   ```

   With `errmsg=0` the messages are listed at the end of the compilation output.
3. Read the context of the first marker only and propose a fix for it. The run is the user's (hub). To check that
   the fix compiles, apply it to a copy of the run's `full.gms` in a scratch folder outside the model root and run
   `gams full.gms a=c` there. The cascade usually disappears with its root.

## Common codes

These are GAMS meanings. The typical cause in a model that reads large data tables is given after each.

| Code | GAMS meaning | Typical cause |
|---|---|---|
| `170` | Domain violation for element | A data record or set element not in the declared domain, such as a year in a data file that the declared time set lacks |
| `171` | Domain violation for set | A symbol indexed by a set that is not a subset of its declared domain |
| `149` | Uncontrolled set entered as constant | A set with more than one element used as a bare index, outside a `sum` or loop that controls it |
| `455` | Bad or missing delimiter while reading delimited data records | A malformed delimited input file, for example a comment line that does not start with `*`, so the header and data are misread |
| `1` | Real number expected | Text, such as a column label, where GAMS expected a number, usually because header and data rows are misaligned |
| `141` | Symbol declared but no values have been assigned | Usually downstream of a root error that stopped the data from loading; it can also be a real missing assignment, and GAMS notes that a comma in a declaration's text can cause it (the comma ends the text and declares a new symbol; `declarations_index` flags such accidental declarations) |
| `257` | Solve statement not checked because of previous errors | Always downstream: fix the earlier errors |

## Attributing an execution error

The `<N>` in `**** Exec Error at line <N>` is GAMS's own line count, not a line of `full.gms`: compile-time
directives shift the two apart. The listing echoes no source for it, because the code turns listing off
(`$offlisting`), which hides every line but those with compile errors.
To find the statement:

- copy `full.gms` to a scratch folder outside the model root and the run folder, change `$offlisting` to
  `$onlisting` in the copy, and compile it only: `gams full_echo.gms a=c o=echo.lst`. The echoed lines in `echo.lst`
  carry the same numbers as the run's listing, for a run started from the top; find yours with
  `command grep -E '^ *<N> ' echo.lst` (the file is large). If the last "GAMS Parameters defined" block of `full.log` lists
  `Restart` and `--RESTARTPOINT`, the run restarted part-way and its numbers do not match a plain compile: say the
  line cannot be mapped this way;
- look at the values of the symbols the statement uses:

  ```bash
  gdxdump <run>/fulldata.gdx symb=<name> format=csv | head
  ```

  The zero, `Undf` or missing year behind the `log` or the division names the module that holds the bad value. A GDX
  stores only non-default values, so a missing record is zero.

Check which `fulldata.gdx` you read. The time loop writes it at the end of each finished time step
(`core/calculations.gms`), and some abort branches write it just before they abort. After an abort that does not
unload first, the file holds the last finished step, not the state at the error.
