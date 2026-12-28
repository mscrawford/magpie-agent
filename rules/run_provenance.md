# A finished run

Load this before you answer a question about a finished run: which code, inputs or package versions it used. The
run folder is the authority (hub rule 8). What its records show:

- `runstatistics.rda` holds an R list `stats` (read it with R started as in the hub's "Sources outside the model"): the model
  commit at run start (`stats$revision`) and the tree's `git status` then (`stats$status`), the run-end output window
  (`stats$timeOutputStart` to `stats$timeOutputEnd`), and the R session of the run's end
  (`stats$setup_info$sessionInfo`), whose magpie4 wrote a report modified inside that window when the run's
  `submit.R` runs `output.R` in that session (the pins tool checks). Without `renv.lock`, take the
  run's magpie4 from it.
- `renv.lock` is written at run start. `output.R`, run in an active renv that is not the run's own, leaves a dated
  `<date>__<scripts>__renv.lock`, at the run's end (dated inside the output window) or in a later output run, and
  deletes the copy when it equals `renv.lock`; other ways of running output leave none (the pins command's `--full`
  names them), so the absence of one proves nothing about a report written after the run ended. The pins command prints
  the rule (its `dated lockfiles` line) for which file names the magpie4 that wrote a report, by the report's
  modification time. Say which file you used, or that the magpie4 that wrote the report is unknown. The file the rule
  picks is a candidate: a later rerun that left no file can have written it.
- A run folder carries no input lockfile. When its `info.txt` names other data sets than `input/info.txt`, or a
  name with another `md5sum:` (the line after it),
  `index/r/` is not the run's code (it follows this checkout's pins). The `origin:` headers the run's `full.gms` keeps
  name the madrat and package version that made each included input file; the pins rows say which clone is at those
  versions. Other packages in the chain are unknown.
- A run folder can be renamed after the run: its `config.yml` keeps the original path as `results_folder` (and the
  run's `title`), and file names in the folder can carry that name.

`python3 magpie-agent/gen/pins.py --run <run>` reports which code here is the run's, code base by code base: follow it
(hub rule 8). It ends with the key rules, a short form of some rules below.
`python3 magpie-agent/gen/pins.py --locate <run> <name>...` finds module files, realizations and symbols in the run's
`full.gms` in one call: each file's own lines in full.gms (found in place by comparison with the files at the run's
commit), and whether the module file may be named beside them (`name beside: yes`) or cited alone (`cite alone: yes`:
the run's text is the file at the commit and the file is unchanged since, the content test of command 1); for a symbol,
its declaration and every line it occurs on, each with a label (a number without one has the label before it; file paths
from the model root). Its last line is the citation rule, and where you ran it, it decides over every other test, the
hub's included: cite `full.gms:N`; name a module file beside a full.gms line only where the line's label is `file:line`
alone (that file's line at the run's commit: say "at the run's commit" where the symbol's line says this checkout
changed the file since) or the line lies in the file's own lines, the `full.gms:a-b, ...` list that follows its name on
a line that says `name beside: yes` (--all prints the whole list; say "at the run's commit" where that line says the
file changed or was deleted since the run's commit); cite the module file alone only where its line says
`cite alone: yes`; otherwise `full.gms:N` alone. Any other label allows the file only by that list; outside it, give
`full.gms:N` alone. Copy its numbers rather than counting. What its phrases mean:
- Its first line names the run's commit: `held here` (this repository holds it, and every comparison below is with the
  files at that commit), `not held here` or `the run's commit is unknown: ...` (no committed text is read: no label
  names a file, and each file only `starts at full.gms:N`).
- A symbol line's labels. `file:line`: the place that file's comparison found, its line at the run's commit (other
  files may hold the same text). `only in file:N, not confirmed here`: one committed file holds the text, but no
  comparison placed the line there. `in N committed files: ...`: several do, no pick. `file:line, its text differs from
  the committed line`: a line of that file, between its lines found in place, with other text. `file, text of its
  committed line N, not confirmed here`, `file, not at one committed line`, `file, not in its committed text`: a line
  the file's comparison gives it past its lines found (or gained after a file it includes), where in the file not
  established. `not in the committed code`: in no file the run included, so from a data file or a file changed at the
  run's start (the note names those included above it, nearest first). `file not confirmed (committed text unknown)`:
  a file above it whose text is not known may hold it. `not in a file this tool read`: the run's root model file is
  not known, and it may hold the line.
- `root:` (printed only when the run's root model file, `model:` in its config.yml, is not main.gms or not known):
  full.gms begins with that file. Not known, no file is taken to begin full.gms: a file with `no include marker in
  full.gms, and the run's root model file is not known (...): it may be this file` has no lines established.
- `declared full.gms:N`: the first line of full.gms that declares the name, read from the run's own text (a `sets`,
  `parameters`, `scalars`, `variables`, `equations`, `acronym`, `file`, `table`, `model` or `alias` statement, or a
  `$macro`); `no declaration line found`: no line does (a note says when it is a set element, a `$setglobal` switch,
  or an attribute such as `vm_land.fx`, whose base symbol's declaration the note names); `(after a comma in a
  declaration's text, which GAMS reads as a new name)`: GAMS declares a name there even when the comma was meant as
  text (it lists it as a stray name); `declaration not checked
  (...)`: the text could not be read for it, for the reason given (`is a dollar-control line that may declare it`: a
  `$if` line, on the line itself or in the statement it opens). `is inside conditional compilation`: the line is one
  GAMS may not have compiled: between `$ifthen` and its `$endif` (or after a `$ifthen` that has none), between a
  `$ontext`, `$onecho`, `$onput` or `$onembeddedcode` that a `$if` condition opens and its closer (or after one that has
  none), after a `$goto` before its `$label` (or up to a `$label` it may name, where the text does not tell which: a
  `%name%` the text sets more than once, under a `$if` or in such a span), or after `$exit`, `$stop`, `$terminate` or
  `$abort`; the branch taken is not read. A `$goto` to a label only the command line names (no line of the text sets
  its `%name%`, as MAgPIE's `$if set
  RESTARTPOINT $goto %RESTARTPOINT%`) is not counted: a restart continues a work file that the run saved after
  compiling those lines. `changes the dollar-control character ($dollar)`: no declaration after that line is checked.
- `full.gms:a-b, c, ...`: a file's own lines (`no line found in place`: none); `container, its own lines`: a module.gms
  or realization.gms in a listing, without the files it includes; `(N inclusions)`: it is included N times, all in
  that range; `and N more segment(s)`, and any `and N more`: left out here, printed by `--all` (which may stand
  anywhere among the arguments; a line too long then goes on over lines that start with four spaces); `(file line =
  full.gms line - K)`: for a file found whole once, in one segment, and unchanged since, its line is the full.gms line
  minus K. `included at full.gms:N (its include marker)`: where an inclusion starts (`with no lines of its own (empty
  at the run's commit)`; `empty at the run's commit; not confirmed`: lines after it may be its own, filled at the
  start); `data file: its end is not established`; `starts at full.gms:N (its end is not known: ...)`: its committed
  text is not known (the root model file starts at full.gms:3, after the two header lines gms::singleGAMSfile
  writes); `not included (CONDITION WAS NEGATIVE)`, `not included by this run`: no line of it was compiled.
- `confirmed`: its whole committed text was found in place, in order, with nothing else among its own lines; `(nested
  includes: its own lines only)`: the files it includes are not in its range; `not confirmed (...)`: what the
  parentheses name is not established (`where it ends`: lines after its last line found may be its own; `where it
  resumes after a file it includes`, `its next lines ... occur twice`: lines there may be its own or that file's;
  `the run's text differs ... from full.gms:N`: from N on its text is not the commit's, and where the parentheses add
  it, its lines from there are not established; `its last committed line(s) are not there`: it lost lines at its
  end). `not confirmed; the run's text differs from the file at the run's commit at full.gms:N` (`between lines found
  in place`, `lines it gained after a file it includes`): those lines are in its range, with other text than the
  commit's (`and K more line(s)`: as many again). `full.gms lines a to b (between its last line found and its
  including file's next line) not established`, `full.gms lines a to b (after a file it includes, before its own next
  line found) not established`: lines in no file's own lines, that may be its own or another file's; they never allow
  naming the file.
- The lines in its range, and the `file:line` labels, are its own as far as the text can tell. Text cannot tell apart,
  and the range or a label may then hold
  another file's line: a file changed at the run's start that lost its last lines while a data file it includes, or a
  file including it once before the next include marker, holds the same text; a file changed at the run's start that gained an exact copy of a line its including file has next,
  where that line occurs only once before the next include marker; lines moved between two files when the start
  status does not list both.
- `a file the start scripts rewrite: cite full.gms`: the root model file and every `input.gms`, which the start scripts
  rewrite at a run's start, whether or not this run's text differs (`name beside: yes`, never `cite alone: yes`).
  `changed at the run's start`, `the run's start status could not be read`, `changed since the run's commit`, `not in
  this checkout (deleted since the run's commit)`, `whether it changed since: could not read the committed file
  (partial clone, offline)`: why the file is not cited alone; `unchanged since the run's commit`: it is the commit's;
  `could not read <file> (partial clone, offline)`, `its include <file>: ...`: a file it includes whose text is not
  known.
- `on include markers`: those lines are include markers, each its including file's include line (as labelled). `the
  file lines in its labels are at the run's commit, and this checkout changed <file> since`: say "at the run's commit"
  with those lines; `whether this checkout changed <file> since is not known` (its committed text could not be read as
  the content test reads it): say it with those lines too. `no file of this spelling in full.gms (paths are
  case-sensitive)`: the file it names next is the
  one included. `its includes nest more than N deep`: a file that includes itself; nothing is compared, so cite
  `full.gms:N` alone.

These commands, from the model root, show the records behind its lines (`<rev>` is `stats$revision`):

1. `git cat-file -e '<rev>^{commit}'`: succeeding shows only that this repository holds the run's commit, not that the
   tree is the run's code; failing, nothing in the tree is shown to be the run's code. Once it succeeds, whether one
   model file is unchanged since the run: `git rev-parse -q --verify '<rev>:./<file>' >/dev/null` first (failing: the
   file is not at that commit; say so), then
   `GIT_NO_LAZY_FETCH=1 GIT_ALLOW_PROTOCOL=none git cat-file --filters '<rev>:./<file>' | cmp - <file>`: 0 unchanged, 1
   changed, 2 the working file is missing; after an error from git, say "could not read the committed file (partial
   clone, offline)", never that it is absent or changed. A file the run's start had changed (the two lists
   `modified at start` and `untracked at start` of the pins report, from `stats$status`) is not the run's code either.
2. `git diff --no-renames --relative --name-status '<rev>' HEAD -- modules core main.gms config scripts start.R output.R`:
   the committed differences between the run's commit and HEAD (`D`: a file only the run's side has), with paths for
   command 1, over more paths than the pins `gams` line, which compares `modules/`, `core/` and `main.gms` only. It
   leaves out uncommitted edits: the tree's, and the run's own at its start (`modified at start` and
   `untracked at start` in the pins report name every one; after `not listed` the run's untracked files are unknown).
3. A setting the run used: `grep -n '<name>' <run>/full.gms` (the run's main.gms and every input.gms as it ran them,
   includes expanded), beside the same line at the run's commit
   (`GIT_NO_LAZY_FETCH=1 GIT_ALLOW_PROTOCOL=none git show '<rev>:./<file>'`; an error as in command 1). A later line can
   reset a value: search the name to the end of the file (`fulldata.gdx` holds a parameter's or scalar's value at the
   end of the run, not a `$setglobal` switch). A value its `config.yml` sets is the start scripts' rewrite, as are the
   sections they regenerate (the `regenerated_at_run_start` files, the output sections, the module embedding and
   `main.gms`'s info block); any other difference in a setting of `main.gms` or an `input.gms` is an edit. When the
   commit is held, say which.
4. `grep 'origin:' <run>/full.gms | sort | uniq -c`: the `origin:` header lines of the run's input files; one ending
   in `(madrat ... | <package> ...)` names the versions that made that file, others a script or a manual source. Files
   without such a line (about a fifth on two real runs) are not listed, so a file missing here may still be included.
5. `python3 -c "import glob,json,sys; d=sys.argv[1]; [print(f.rsplit('/',1)[-1], {k: json.load(open(f))['Packages']['magpie4'].get(k) for k in ('Version','Source','RemoteType','RemoteUrl','RemoteSha')}) for f in [d+'/renv.lock']+sorted(glob.glob(d+'/*__renv.lock'))]" <run>`:
   the magpie4 recorded at run start (`renv.lock`) and at each later output run (`*__renv.lock`), by file name.
6. `grep -A1 'Used data set' <run>/info.txt input/info.txt`: the run's data sets and md5 sums beside those on
   disk; a shared name with another md5 sum is other data.

Three traps. A policy input that is all zero, with a header calling it a dummy file, is a placeholder the start
scripts may recompute before the run (the `regenerated_at_run_start` product names the switch and each test): for a
finished run, read the values in its `full.gms`, written after that step; never say a policy does nothing from the
file on disk. `input/source_files.log` lists the data sets unpacked in `input/`, the current ones first: they
need not be a run's (command 6); `input/info.txt` names the current ones, and archives (`.tgz`) lying in `input/`
can be older. When command 1 fails, today's `scripts/`, `start.R` and `output.R` are not the run's
either (pins compares only `modules/`, `core/` and `main.gms`): read the run's `full.gms` and `submit.R`, and call the
rest unknown. When the run folder has no `full.gms`, a value its `config.yml` does not give is unknown unless the run's
`fulldata.gdx` holds it.
