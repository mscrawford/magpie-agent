# madrat conventions

Load this file before you read preprocessing code. The hub governs (rules 3, 5, 7 and 8, and its sections on sources
outside the model and on boundaries); this file adds the mechanics of madrat itself, so that you can find the
function that really ran and read it correctly. Every framework function named here was read in the madrat clone. Functions of the mr* packages appear as placeholders
(`calc<Name>`, `read<Source>`, `full<MODEL>`); take real names from `index/r/functions.json` and the clones.

## Where to read

Read package source in `preproc/.cache/sources/<package>/R/`, never an installed package (the hub says why). The
file that holds a function need not carry its name: take `source_file` from `index/r/functions.json`, or search the
clones for `^<name> <- function`. Take a function's package from the index's `pkg` field and the clone, never from
memory. The R index parses only the madrat-convention packages listed in `index/r/build_log.json`
(`packages_parsed`); framework packages such as magclass and magpiesets are cloned but not parsed, so read them in the
clone.

## Function families

| Family | Called by | Contract |
|---|---|---|
| `download<Source>` | `downloadSource`, which `readSource` calls when the source folder is missing | Fetches raw data; returns metadata (url, title, license, version, ...) that is written to `DOWNLOAD.yml` in the source folder |
| `read<Source>` | `readSource` | Runs with the source folder as working directory; returns a magclass object or a list with `x` and `class` |
| `correct<Source>` | `readSource`, after the read and before the convert | Receives the read output as `x` |
| `convert<Source>` | `readSource`, last | Receives `x`; a magclass result must cover exactly madrat's ISO country list, or `readSource` stops |
| `calc<Name>` | `calcOutput` | Returns a list: `x`, `weight`, `unit`, `description`, and optional fields (below) |
| `full<MODEL>` | `retrieveData` | Bundles calculations and writes the files of one collection |
| `tool<Name>` | an ordinary call | A helper: no wrapper, no cache, no checks |

`readSource(type, convert = TRUE)` runs read, then correct and convert where they exist; `convert = "onlycorrect"`
stops after correct, `convert = FALSE` after read. Each stage is cached on its own.

## Dispatch: which function runs

`calcOutput("<Name>")` calls `calc<Name>`, `readSource("<Source>")` calls the `<Source>` family, and
`retrieveData("<model>")` calls `full<MODEL>`, upper-casing the model name. Otherwise the match on the type string is
exact and case-sensitive.

- **No export needed.** `getCalculations` lists every object, exported or internal, in the namespace of each package
  in `getConfig("packages")` (and the global environment if `globalenv` is set), and the call is made as
  `<package>:::<function>`. An unknown type stops with `Type "<Name>" is not a valid output type`.
- **How a package joins.** Each mr* package calls `madratAttach` from its `.onAttach`, which registers that package
  alone. `library()` also attaches the packages in its `Depends`; each registers only through its own `.onAttach`,
  and some (magclass, for one) have none. `<package>::` loads a namespace without attaching it, so it does not register
  the package.
- **Duplicates.** When two registered packages define the same function, the one listed last in
  `getConfig("packages")` wins, with a warning; the order follows attachment. `index/r/build_log.json` lists
  duplicate names. Say which copy runs and that it depends on the order of attachment.
- **Arguments.** `calcOutput` keeps its own arguments (`aggregate`, `years`, `round`, `file`, ...) and passes the
  rest to the calc function through `...`. A calc function that declares an argument of the same name as a
  `calcOutput` argument (often `years`) receives that value as well. In `readSource`, `subtype` and `subset` go to
  the stages that accept them, and a missing `subtype` takes the default in the function signature.
- **Calls the index does not see.** `index/r/callgraph.json` holds only `calcOutput` and `readSource` calls whose
  type is a literal string. A type built at run time (`do.call("calcOutput", ...)`, `paste0`) lands in
  `unresolved_calls`, or nowhere. A calc or tool function called directly runs without cache or checks and leaves no
  edge. Search the clones for the bare type string as well as the function name.

## Reading a calc function

Find its return list; that list decides what `calcOutput` does.

- `weight`: `NULL` means aggregation sums. A magclass weight means a weighted mean. With `mixed_aggregation = TRUE`,
  weight columns set to `NA` are summed. A zero weight sum triggers a warning by default.
- `unit` and `description` are free text copied into the file header. madrat never checks a unit against the
  arithmetic; confirm a unit by following the arithmetic and the units of the inputs.
- `isocountries`: unless set, it is `TRUE` for anything but a single global region, and then `calcOutput` stops
  unless `x` covers exactly madrat's ISO country list. `FALSE` switches only that check off: the code still
  aggregates whenever `aggregate` is not `FALSE`, and stops if no mapping fits (madrat's own documentation says
  otherwise). A `class` other than `"magpie"` makes aggregation an error.
- `aggregationFunction` and `aggregationArguments` replace the default `toolAggregate`.
- `min`, `max` and `structure.*` only warn.

After the calculation (or the cache hit), `calcOutput` runs the checks, subsets `years` (missing years warn and are
dropped), aggregates, applies `temporalmapping`, rounds (`round`, `signif`), then writes `file`. Values in an input
file are therefore rounded as the call site says.

`aggregate = TRUE` maps to the region column of the region mapping. `aggregate = FALSE` returns the calc function's
own resolution (countries, cells or one global value), not necessarily countries. A string names mapping columns
(`"GLO"` and `"REG+GLO"` are aliases for global and region plus global) from `getConfig("regionmapping")`,
`getConfig("extramappings")` and the spatial subdimensions of `x`. A full function can add a mapping during its own
run with `addMapping`, so an aggregation target such as a cluster column may exist in no file of any clone: read the
`addMapping` call.

Weights and masks are content. A threshold inside the function that builds a weight changes what the output
represents. In every function you read, account for each hard-coded literal, threshold and condition, not only the
calls. Follow every `calcOutput` whose result enters `x` or `weight`; stop only for results used in metadata
alone, or for functions you have already read this session. `calcOutput(..., supplementary = TRUE)` returns the
whole list, so a caller can use a child's weight or unit.

## Tracing an input file to source data

1. **The header.** The `origin:` line is the `calcOutput` call, then madrat's version and the package and version of
   the calc function it called. It lists `calcOutput`'s own arguments that differ from `calcOutput`'s defaults, and every
   argument passed on to the calc function, whether or not it equals that function's default; when that is longer
   than `getConfig("maxLengthLogMessage")`, it shows the call as written instead (variable names, not values, and any
   defaults written out), and if that is still too long, the evaluated form cut off with `...`. It names the calc
   function, not the full function that wrote the file.
2. **The producer.** `index/r/boundary.json` (when the `r` line serves it) names the full function and the calc type
   for each file. Its `_schema_doc` defines the fields: `in_magpie` means the file lies in an input folder, not that
   GAMS reads it; for a `dynamic` entry, read the full function to see how the name is built. A file the map does not
   list: search the full functions in the clones for the literal file name, then for the name without its prefix,
   and search `../scripts` for the file name: the model's own scripts write some inputs (a calibration the start
   scripts can run writes into a module's `input/` folder). If nothing is found, say that no producer was found; do
   not invent one. The clustered `.mz` case is in the hub.

   When the producer is a model script (`scripts/...`, an R function the start scripts call, such as the NPI/NDC
   recalculation in `scripts/npi_ndc/`), describe it as such, not as a madrat function: when it runs (the condition
   in the start scripts that calls it, with the switch's default in `config/default.cfg`, cited by line), what data
   it reads (its own input files, named), and what it writes over (the file that came with the input data, rewritten
   in place, so the downloaded content is gone). The downloaded file's `origin:` header names the madrat call that made the download,
   not the script; a file the script has rewritten carries whatever header the script wrote, or none (read the
   file's head before you name its producer). The liveness product does not classify scripts (it covers `calc*`
   functions only), so say whether the script runs in a default run from the start-script condition you read.
3. **The call site.** Read the call in the full function: its arguments, and every enclosing `if`, including tests
   of `rev`. A collection made by `retrieveData` is named
   `[WARNINGS<n>_]rev<rev><dev>_<region code>[-<code>...]_[<hash>_]<model, lower case>[_debug][_<tag>].tgz`.
   `<hash>` (or a word label made from it) covers every argument of the full function but `rev` and `dev`, and is
   absent when there is none; `<tag>` is returned by the full function. The archive names in `../input/info.txt`
   therefore give `rev`, `dev` and the full function. Do not judge a producer from an archive's name: read the
   `origin:` headers of its files.
4. **The calc chain.** Follow every `calcOutput`, `readSource` and `toolGetMapping` in the calc function to the
   leaves.
5. **The source.** The read function runs in `<sourcefolder>/<Source>/` (a subfolder per `subtype` when that holds
   its own `DOWNLOAD.yml`), unless `getConfig("redirections")` points elsewhere. Source data are not in the clones:
   the read function shows file names and parsing, not values. The data vintage is in the `subtype` argument and in
   `DOWNLOAD.yml`, which only the user's source folder holds.
6. **Mappings.** `toolGetMapping(name, type, where)` with `where = "<package>"` reads
   `inst/extdata/<type>/<name>` (else `inst/extdata/<name>`) in that clone. `where = "mappingfolder"` reads the
   user's mapping folder, which no clone holds. With `where` unset it tries a local path, then the mapping folder,
   then the registered packages, and keeps the last package that has the file. A file in the mapping folder shadows
   the packaged copy.
7. **Sets.** magpiesets' `findset` reads the package's own `magpiesets.csv`, not the model's GAMS sets. The two are
   separate copies; do not assume they agree.

## The cache: when the code you read is not what ran

A cache file is named `<prefix><Type>-F<fingerprint>[-<hash>].rds` in `getConfig("cachefolder")`. The hash covers
only arguments that differ from their defaults. The fingerprint covers:

- the code of the function and of every read, correct, convert, download, calc and tool function that feeds it,
  found by a text search for literal `calcOutput`, `readSource` and `tool...(` calls;
- each source folder (per file: name, size and a hash of the first 300 bytes, or of the whole file when the folder
  holds `.fullhash`; a folder that holds `DONTFINGERPRINT` is skipped);
- the mapping files it reaches through `toolGetMapping`;
- functions named in a `"!# @monitor <package>:::<function>"` line, minus those in `"!# @ignore"`.

An edit to a madrat function in that graph does make the cache miss. The fingerprint misses edits to other functions
(magclass, local helpers), to dependencies reached through a type built at run time, and to source files whose size
and first 300 bytes did not change in a folder without `.fullhash`. With `forcecache` set (for a type, or globally, as
`retrieveData(cachetype = "rev")` does), madrat takes the newest cache file for the same type and arguments even when
the fingerprint differs, and `readSource` skips the source folder check: the result can come from older code.
`ignorecache` overrides it. `retrieveData` returns an existing archive of the same name without recomputing. With
`puc = TRUE` it may aggregate an existing unaggregated collection (`.puc`), which with `renv = TRUE` runs under the
package versions recorded in that file, not the current ones.

You cannot see a user's cache. When their output disagrees with the code you read, name these causes as
possibilities, not as the explanation.

## Warnings and failures

The data checks report through `vcat(0, ...)`, which raises an R warning; the data are still written. A
`calcOutput(..., try = TRUE)`, or `setConfig(debug = TRUE)`, lets the full function continue past a failed
calculation, and that file is then missing. `retrieveData(strict = TRUE)` prefixes an archive with `WARNINGS<n>_`,
counting the warnings that `withMadratLogging` caught during that run. A `suppressWarnings` inside a calc function
hides a warning from the count, and a calculation served from the cache does not rerun its body, so an archive
without the prefix does not prove a warning-free chain. Messages go to `diagnostics.log` in the collection. Data that
passed preprocessing are not shown to be sane.

## Liveness beyond the index

The liveness product (hub rule 5; only when the `r` line serves it) records each gate in `evidence.gates`. Only a gate
marked `dead` blocks; `arg`, `default`, `live` and `unconfirmed` pass, so an Active verdict can rest on a gate nobody
showed to hold in production. Read the gates before you rely on one. The product also lists madrat's own `calcOutput`
as an orphaned calc function: an artefact of the prefix, not a finding.

For a branch, or any verdict that matters, list each caller, one per line: caller, `file:line` with the condition
line quoted, the condition, and what satisfies it (the signature default, a value a caller passes, a value a script
sets). Do not collapse the list into one verdict: a function reached by several paths is active if any path's gates hold.

The arguments of a full function are set by whoever calls `retrieveData`, usually outside the model repository, so
finding no such call in `../scripts` is expected. Read `rev` and `dev` from the archive name. A branch that no script
you can see selects is latent in the checkout you can see; say that scope.

## Versions

The hub sets the rules. Compare the versions in an `origin:` line with the `Version:` field in the clone's
`DESCRIPTION`, never with `packageVersion()`.

## Signs you are guessing

You built a function name by analogy, or you say a calc function writes a file (files are written by
`calcOutput(..., file = ...)` or a write call in a full function). Stop, read, then answer.
