# Decisions

The owner's rulings behind the lean layout, 12 October to 27 December 2026, with their own identifiers.

## Shape

- **One repository (D1).** The GAMS agent and the preprocessing agent combine in `magpie-agent`, with one hub,
  `AGENT.md`. The deployed `../PREPROC_AGENT.md` is no longer read after the switch; the switch deletes nothing, so it
  stays in the model root for the user to delete.
- **Three prongs at parity:** preprocessing (madrat, mr* packages), the model (GAMS), postprocessing (magpie4).
  Each has an index from pinned sources and a rule file; magpie4's maps GDX symbols to the functions that read them
  (`index/magpie4/gdx_readers.json`, ruling O2).
- **Indexes are built per checkout, never committed (D4).** `gen/status.py` rebuilds a missing or stale one. A
  failed or empty build is a hard failure (exit 3) for its prong; the session goes on from the code and says so.
- **No tree facts in prose.** The hub and rules teach how to look things up; the index and the code supply the
  facts. Module documentation, cross-module prose, committed index products and audit machinery are deleted by an
  enumerated manifest (`tools/delete_manifest.py`); they remain at the tag of the last pre-lean commit.
- **General GAMS references stay deleted (D5).** One rule file covers MAgPIE's GAMS conventions.
- **No build command (O1);** the status command rebuilds. **It prints the agent's own commit and last update (O4).**

## Notes

- **No note ships (D7).** Notes are personal and local, kept by `tools/notes.py` in a per-user store outside the
  repository, served only when a command passes `--personal`. Reason: they were one person's notes, with no managed
  way for others to add, change or remove them. A managed shared store may come later.

## Commands and files kept

- **Kept and rewritten after the hub (D11):** README, CHANGELOG, `/sync`, `/update` (renamed `/magpie-update` on 4 Nov
  2026), `/guide`, `.github/`, and `.claude/` (the context hook's settings and the command shims, tracked here).
- **Also kept:** `/trace` (it absorbs the preprocessing agent's trace commands), `/explain`, and `/bootstrap`
  (it never starts R in the model root).
- **Dropped:** the doc-fix, validation and pipeline-audit commands, and the semantic flywheel.
- **The preprocessing agent's scripts and tests (O6 part 2):** 10 files kept (the R-side scripts the status command
  runs or hashes, and the tests of `build_liveness.py` with their fixture), 23 deleted (its answer checkers,
  validation-round and smoke-test runners and renv-restore scripts, with their tests and question sets), by the
  manifest's rules.

## Release and rollout

- **Release on a new branch (D6).** Rehearse on a second checkout, then switch `main` with a version bump and a
  migration note.
- **One squashed public commit (D2).**
- **No notice before the switch (26 Dec 2026).** The owner chose one step: no last release of the old hub, no waiting
  time and no pilot group. The old layout's start-up pull fast-forwards an unedited clone to the release and deploys the
  new hub. A clone with edits is for README's "Coming from the old layout" and a message to the group. So O5 in the
  entries below is the last commit of the old layout on `main`, `fe1393e`, and what they say of a notice, of a minimum time on
  `main` and of a placeholder in the CI job no longer holds.
- **Taking the release back (26 Dec 2026).** Never by a revert: a user on the new layout who pulled it would lose the new
  files and keep the new hub. A fault is fixed by a later commit of the new layout. As a guard, step 2 of
  `/magpie-update` stops when the upstream does not hold `gen/status.py`.
- **A stub at the old start-up path (27 Dec 2026).** `agent/helpers/session_startup.md` is the only way the old hub updates
  itself, and the release deletes the old file there. A model root whose hub copies stay old (a `git pull` by hand, a
  second model that links to one agent folder, a shared folder) would start every session on instructions whose files
  are gone. So the release ships a stub at that path that leads to the new hub. It had to be in the release itself: such
  a user gets no later commit without another pull by hand.
- **A last release of the old hub (O5; not made, see above).** Before the switch, its notice fast-forwards to the new layout or, when git
  refuses, changes nothing and offers the side-by-side switch; on the user's word it copies their local edits to files
  the release deletes to a dated folder under `~/.magpie-agent/migration/`.
- **The switch never resets, stashes, rebases or deletes (5 Nov 2026).** O5's notice fast-forwards (`git -c
  merge.autoStash=false merge --ff-only --no-overwrite-ignore`), which either succeeds or refuses with nothing
  changed; on a refusal, and for every folder the new hub's check finds on the old layout, the switch is side by side:
  a fresh clone takes the name `magpie-agent`, and the old folder is moved aside, unchanged, under a dated name,
  hidden from the model repository by its `info/exclude`. It replaces an in-place guarded reset whose list of losing
  states kept growing over eight audit rounds. Evidence: two independent sealed reviews (one on users and releases,
  one on git mechanics) that both recommended it, each having reproduced losses on the pull and reset paths (an
  ignored file at a path the new layout tracks is overwritten); and a release gate run on the real trees (the new tree
  tracks no path the old layout's ignore rules match). Two further sealed audits (5 Nov) found that the switch block
  never checked that the folder it moves is the old layout (a session started in the archive prints `switch`, and the
  block then moved the live new folder aside, with the user's notes): the blocks now refuse a `magpie-agent` on the new
  layout, unless a rebase of an old-layout branch is in progress or an update left it unfinished (conflicts, or an
  `autostash` stash entry on top), which the hub's check reports as `unfinished`.
- **The release descends from O5 (5 Nov 2026).** The release commit's only parent is the then-current `origin/main`
  (O5, or a later commit on it), and it is pushed without force. A release outside O5's history would leave the
  users who took O5 with a refused fast-forward, and the O5 commit could no longer be read from the release's
  history. Release checklist: the release commit sets `O5_COMMIT` in `.github/workflows/checks.yml` to O5's commit id
  as it is on `main`; before the push, `git merge-base --is-ancestor <O5> <release>` succeeds (`<O5>` that commit,
  `<release>` the release commit); after it, the CI job `release-lineage` (on `main` only) passes. The job pins O5 by
  its id, fails on `main` while `O5_COMMIT` holds its placeholder, and runs after the push: it reports a history that
  lacks O5, and prevents nothing.
- **Release checklist: the warning stands in the release commit's subject.** The first update from 2.0.0 runs the old
  `/magpie-update`, which replaces an edited copy of the hub after one yes and keeps nothing. Every text that warns of
  it arrives with the pull, too late to be read. But the old command shows `git log --oneline` of what arrives before
  it replaces anything. So the release commit after 2.0.0 has a subject like "Version <x>. First copy an edited
  CLAUDE.md or AGENT.md elsewhere: this update replaces it".
- **Users who never pulled O5 (5 Nov 2026).** The old layout's start-up pull (`git pull --rebase origin main
  2>/dev/null`) refuses silently while a user has any uncommitted change to a tracked file, whatever files the pull
  would change (`git pull --rebase` refuses on a work tree that is not clean), so such a user never sees O5 or the
  release, and no commit can reach them. A user who never pulled O5 and whose own excludes (`.git/info/exclude`,
  `core.excludesFile`) ignore a path the new layout tracks loses that file to the same pull when it reaches the
  release: it fast-forwards over an ignored file without a word (the release gate checks only this repository's own
  ignore rules). Both are for the out-of-band notice (the channel and its words are the owner's call: an issue in this
  repository and a message to the known users are proposed), and O5 stays on `main` for a minimum time before the
  release, whose length the owner sets. A user whose configuration sets `rebase.autoStash` reaches the release with
  the edits in an `autostash` stash entry and files with conflicts; the hub's check prints `unfinished` for them, and a
  committed edit to `AGENT.md` stops that pull mid-rebase, which the check reports as `switch`.
- **`unfinished` names no cause (8 Nov 2026).** The check reads only the name of the top stash entry, and git names
  the old start-up pull's entry and one the user's own `--autostash` pull or rebase left behind alike: `autostash`.
  An old entry of the user's, on a clean folder that the notice then fast-forwards, makes every session print
  `unfinished` (final audit FA-6). The owner kept the check as it is. Section 5 of `rules/after_the_switch.md` names
  both origins and does not offer the side-by-side switch when no file has conflicts and no `core_docs` is left;
  what becomes of the stash entry is the user's to decide. Alternative not taken: a check that tells the two apart
  (none found: the start-up pull stashes on the old layout, as the user's earlier pull did).
- **Independent review of every step** by a sealed reviewer, with planted errors as a check on the reviewer; fixes
  get a fix-audit at the same tier. The hub passed its gate on 3 November.
- **Before release:** a usability screen of eight questions in a full checkout and a fresh clone (A4.0), then a
  regression check against the old agent's recorded baseline (A4.1).

## Answers (9 Nov 2026)

- **An answer checker was piloted and kept outside the release:** in the pilot it raised the cost per answer by 75%
  without a shown benefit.
- **Setup checks quote the line.** Each status line whose state limits what the answer can claim gets a plain sentence
  and the line as printed, so no version or state can drop out of a paraphrase, including a healthy state whose own
  note limits the answer (a version to name, a source not known); a healthy state with no such note (`fresh`,
  `built`, `restored from the cache`, matching) is not reported. When no line limits the answer there is no Setup
  checks heading (release-8e): the sentence "nothing limits this answer" was in every answer, and the clone
  sentence it invited was 6 of 35 graded errors.
- **Rule 9 asks for one search, not a second route.** Release-7 asked for a second route (a listing, another search,
  the file read) when one search finds nothing. It is left out to keep the hub short: the hub now names the search
  that does not skip git-ignored files, and the indirect use a whole-word search misses, a call name built from a
  string, is covered in `rules/madrat_conventions.md` ("Calls the index does not see"), loaded before preprocessing
  work.

## Economy (9 Nov 2026)

The owner: "a simple question should not take 10 minutes and 1m tokens." Release-8e cuts turns and tool output per
answer; the answer template and every protection stay.
- **The old-layout check runs inside the status command.** The hub's 1,004-character shell block was retyped at the
  start of every answer. `gen/status.py` now runs the same check (git refs and trees only, so offline-safe in a
  partial clone) and prints a `layout` line only when the folder is not on the new layout with nothing unfinished;
  on `switch` or `old-checkout` it checks nothing else (exit 5). The hub keeps one tree-only fallback line for a
  folder without `gen/status.py`, where `refs/heads/main:gen/status.py` separates `old-checkout` from `switch`.
  The status command runs once per reply, again only after an edit, a pull, a branch switch or a hook warning; a
  branch switch in the middle of a reply is left to the hook, which checks reads of `index/` only: a switch followed
  only by code reads is not caught (the second status run before writing, now dropped, caught it). The fallback keeps
  `unfinished` for a `gen/status.py` that does not run (conflict markers left by an update).
- **A run locator, `pins.py --locate`.** Run answers spent 2-5 turns hunting include markers in a 1.4M-line
  `full.gms`, and 7 of 35 graded errors were line cites off by 1-3. The locator replays the include stack (a file
  ends where its text at the run's commit ends; a data table ends at its parent's next line) and prints each file's
  own segments, the hub's module-file condition for it, a symbol's lines with the file that holds each, and the
  citation rule in one line. Checked against an independent stack reconstruction on demo7's two runs: every line's
  file, every range and every declaration agree (after the release-8e audit, which found the first version took the
  last marker of any kind as a line's file). The hub keeps its own module-file rule in full: the tool line is a second
  copy where the situation arises, not a replacement. Replaced after release-8e: the include markers show where a
  file starts, not where it ends, so ending a file after its committed line count mislabelled every later line once a
  file changed at the run's start had another length (seen on real runs). Each file's lines are now those found in place by
  comparison with the files at the run's commit (equal lines, a rewritten value between them, and lines past a file's
  last line found when its unchanged including file brackets them), and a symbol line's file is the file whose
  comparison places it, otherwise the committed file whose text it is; what no comparison establishes is said to be so.
  After a file it includes, an including file's next lines found twice, or over that file's last lines, leave where
  it resumes not established, and lines before them are the including file's only when the included file was
  unchanged at the start and found whole; after an included file whose comparison stopped or whose committed text is
  not known, both changed at the start, the including file's next lines are held (not established) wherever they
  are found (Opus round 3: a line moved into the included file got its old file:line). A declaration is read from the run's own text (the statement it stands in,
  outside `/ ... /` lists), not from file labels: the label rule took set elements, macro calls and model attributes
  for declarations on every real run, and an assignment when the real declaration line had no label. One citation
  rule: where `--locate` ran, its last line decides over the hub's marker test. The rule is one text
  (`LOCATE_RULE_TEXT`), stated word for word in the rule line, the usage text, `rules/run_provenance.md` and the hub's
  --locate paragraph; a self-test fails when one drifts, and when the tool prints a phrase its list (`PHRASES`) does
  not hold or the rule file does not define. full.gms begins with the run's root model file, `model:` in its
  config.yml (cfg$model; a standalone model such as `standalone/demand_model.gms` replaces main.gms): with no such
  line no file is taken to begin full.gms, and what main.gms would have decided is hedged, not assumed. Labels print
  paths from the model root (the hub cites model files so; dropping `modules/` saved eight characters and made the
  label a path the agent had to repair). A declaration GAMS may have skipped (between `$ifthen` and `$endif`, after a
  `$goto` before its `$label`, after `$exit`) is "not checked": the taken branch is not evaluated (the corpus has 15
  `$ifthen` blocks per run and no declaration in one); a `$goto` to a label only the command line names (MAgPIE's
  restart point) skips only lines a restart's work file already compiled, so it hedges nothing. Round 4 added the
  other forms the two audits compiled with GAMS (95 constructed texts, now a self-test table): `$iftheni`/`$ifthene`,
  a `$ontext` or `$onecho` a `$if` opens, `$stop`, `$terminate` and `$abort` with any suffix, a `$goto %name%` whose
  name the text sets more than once, under a `$if` or in a skipped span (hedged up to the last `$label` after it), a
  `$macro` or a declaration statement a `$if` line opens, and `$dollar` (every declaration after it is "not
  checked"). A name after a comma in a declaration's text is `declared` there, said so: GAMS declares it (a "stray
  name" when the comma was meant as text: `due`, `necessary` on every corpus run), except a GAMS reserved word. The
  span between a file's last line found and its including file's next line is printed as `full.gms lines a to b`, never
  as a `full.gms:a-b` range, and the rule names the file's own lines (the list after its name) as the only range
  that allows naming it. Known limits, left as
  they are:
  - an include path with a space or a `%name%` is not parsed (none in the include lines of MAgPIE's commits searched);
  - end-of-line or in-line comments
    make every declaration "not checked"; so do a line that reads like a declaration outside any declaration statement and a
    name in a scalar's `/ ... /` list (text GAMS would reject, as a `;` or `/` left inside a block makes it);
  - a block gained at the start around a data include stays "not established", its including file unchanged or not;
  - text cannot tell apart, and a range or a `file:line` label may then hold another file's line: a file changed at the start that lost its
    last lines while a data file it includes, or a file including it once before the next include marker, holds the
    same text; a changed file that gained an exact copy of a line
    its including file has next, where that line occurs once before the next include marker; lines moved between two
    files when the start status does not list both (rules/run_provenance.md lists them for the agent).
  Design choices kept after the fix-audits of round 2 (each forbids a citation that is correct, never allows a wrong
  one): a file changed at the run's start is never named beside lines outside its own range, even where most of its
  lines are at their committed lines; a block a run added to an input.gms after a data include is "not established";
  an input.gms the run did not change is still cited in full.gms, since the start scripts rewrite every input.gms;
  a symbol-only query does not name input.gms beside a rewritten value (its file query's range does).
- **A compact `pins.py` report by default.** It returned 8.4-13.8k characters and was piped to `head`; answers
  quoted only the verdict lines. The default keeps every run line, the summary and every package with its pin and
  clone versions (rows of one verdict and pin source on one line), the dated-lockfile rule, the not-counted and exit
  lines, and one short line per state with its action (say which version you read; for NOT THE RUN'S, never that no
  copy matches the run). `--full` prints the whole legend as before. On demo7's two runs: 8.6k to 6.3k characters;
  the run lines (about 4k) stay whole, since answers quote them.
- **Key rules at the end of a `pins.py --run` report.** In a test on seven run folders with three models (exploratory,
  December 2026) every run used the report, but the smallest model never opened `rules/run_provenance.md` (0 of 14).
  Its most frequent wrong answer on a point the report covers was the checkout's data sets, with old archives in
  `input/` named as current. The report now prints the rules it did not carry, under 1,400 characters; the self-test
  fails when the rule file no longer states one of them. Whether they change an answer is not measured.
- **Hub duplicates deleted, no rule moved.** "Lead with what a default run does" stays in How to answer, not also in
  rule 5; How to answer no longer restates the rules on how each claim is known, never citing the index and saying
  what was not checked (the rules themselves stand); when `output.R` writes a dated lockfile
  stands in `rules/run_provenance.md`.
- **Narrow searches.** One recursive search over the model root took 33.7 s, 40% of an answer. The hub asks for
  `git grep --untracked -nw NAME main.gms core modules config scripts` (`-nwi` for GAMS names). It finds a new file that
  git does not track yet, and skips ignored input data. It has no `--`: in a wrong folder git then stops with an error,
  where the form with `--` prints nothing, which reads as "not in the code".

## Smaller open models (28 Dec 2026)

- **One working folder, the model root.** Every assistant starts in the model root, so every command is written for it.
  With commands written for the agent folder, a program that forgets `cd magpie-agent` fails at the first one, and `git
  grep` on `../modules` stops with "outside repository". A shell block that needs the agent folder steps into it in a
  subshell, and still runs from the agent folder. That this helps a smaller model is a judgement, not measured.
- **A cut list names the command that prints it whole.** "and N more" in a report leaves a gap that a model can fill
  with names of its own. The files changed at a run's start are printed whole up to 60 paths a list.
- **One command looks a name up.** The index products are files of up to 0.9 MB, far beyond one page of a file read, and
  a name's facts lie in up to nine of them. `gen/lookup.py` prints one short answer, from the model files and the index;
  it checks the index against the tree first and refuses a stale one. It locates; the code still proves.
- **The lookup is tested over every name before a release.** Tests on a fixture passed while the answers for the real
  model held about 30 faults, and a random sample of 135 names showed none of the four worst. The test compares each
  answer with a second reader of the GAMS code. It is 1,800 lines and is kept outside this repository. The faults it
  missed are in the self-test of `gen/lookup.py`. Two readers can share a wrong rule: agreement is not proof.
- **A third copy of the hub, `AGENTS.md`.** OpenCode 2.3.0 sends a project's `AGENTS.md` whole and its `CLAUDE.md` not
  at all (measured against a stub server, December 2026; its documentation says that `CLAUDE.md` is a fallback). An
  `AGENTS.md` can be the user's own file for other tools, so nothing writes over one that is not a copy of the hub.
- **One script deploys the hub, and moves what stood there aside.** `tools/deploy_hub.py` never deletes a file or writes
  over one: an old copy, an edited copy or a user's own `CLAUDE.md` goes into `magpie-agent.moved-files/`, unchanged. A
  weaker model may not ask before it acts, so a wrong step must cost a move and no text. The script does not judge
  whether a text can go. An unedited old copy is moved too, and the user empties the folder.
- **One place chooses the model root (`gen/model_root.py`).** The model the user stands in comes first, also when its
  agent folder is a link into another checkout. One agent folder holds one GAMS index, so with a folder that serves two
  models the status command must run before each question. A user who stands in a model without this agent folder gets a
  warning, not a refusal: reading another model on purpose stays possible.
- **One automatic retry after an interrupted build.** One interruption (a user who stops the session, a shell's own time
  limit) says little about the build, and a model that does not act on the retry command would work without an index.
  The second interruption in a row holds, so that no session starts a hanging build again and again. It is rare: a run
  ends by itself after 90 seconds, and OpenCode's documentation gives a shell command two minutes (not tried).

## Licence

- **AGPL-3.0, as MAgPIE uses (without MAgPIE's license exception) (D10).**

## Open

- Whether the GAMS conventions rule file is trimmed further (owner review pending).
