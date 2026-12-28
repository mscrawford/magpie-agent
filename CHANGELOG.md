# Changelog

All notable releases of the **magpie-agent** are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/). For commit-level history, see the git log.

Releases up to 1.1.0 versioned a documentation system for MAgPIE. The lean layout below
replaces it with an agent that reads the code in the user's checkout.

## [2.1.0] - 2026-12-28

These changes let smaller open models use the agent. They hold for every model.

**The first update from 2.0.0:** if you edited `AGENT.md` or `CLAUDE.md` in the model root, copy it elsewhere first. That
update still runs the old `/magpie-update`, which replaces an edited copy after one yes and does not keep it. Later
updates keep it. When the update is done, the `hub` line of the status command says when `AGENTS.md` is missing. Run
`python3 magpie-agent/tools/deploy_hub.py` in the model root to add it.

New:

- `gen/lookup.py NAME` answers in one step what the code holds on a switch, variable, parameter, equation, set or input
  file. Each line gives its `file:line` and says when the line does not apply in a default run. It is the first step for
  a name in the GAMS code.
- The hub has a third copy in the model root, `AGENTS.md`. OpenCode 2.3.0 loads only this file and not `CLAUDE.md`
  (measured in December 2026), so with 2.0.0 it got no instructions from this agent.
- One script writes the copies of the hub: `python3 magpie-agent/tools/deploy_hub.py`. It deletes nothing and writes over
  nothing. What stood there before is moved, unchanged, into `magpie-agent.moved-files/` in the model root, a folder that
  git ignores. An `AGENTS.md` of your own stays, and the script says what OpenCode then loads. `--check` only says what a
  run would do.
- The status command prints a `hub` line when a copy of the hub is of another version, or when `AGENTS.md` is missing.
- The README has a section "Open models".

Changed:

- Every command runs from one folder, the model root: `python3 magpie-agent/gen/status.py`. The scripts print their own
  commands in this form. `tools/check_commands.py` runs every command of the texts there and fails when one does not work.
- Model code is searched with `git grep --untracked -nw NAME main.gms core modules config scripts` (`-nwi` for GAMS names).
  This finds a switch's default in `config/default.cfg` and a file that git does not track yet. In a wrong folder it stops
  with an error. The search behind an absence claim also covers `start.R` and `output.R`.
- Every script answers about the model you stand in, also when its `magpie-agent` is a link to a folder in another
  checkout. The `context` line names the model folder. A warning says when it is not the one you stand in.
- `gen/pins.py --run` names every file that was changed when the run started. A list that a report cuts names the command
  that prints it whole.
- An index build that was interrupted is tried once more by the next run of the status command. A second interruption in a
  row holds the index back for six hours, as a build that ran out of time does.
- `gen/status.py --no-build` changes no file.
- The line that keeps this folder out of the model repository is `/magpie-agent`, without the final slash, which did not
  match a link. `/AGENTS.md` goes in only when that file is a copy of the hub.
- The hub is shorter: `rules/run_provenance.md` says what the records of a finished run show.
- `/bootstrap` on a model without input data gives the command that downloads them before it clones the packages.

Corrected in the index; 2.0.0 has these faults:

- The role map said that no module fills `pm_interest`, `pm_past_mngmnt_factor`, `im_physical_inactivity` and
  `im_slaughter_feed_share`, and named them "exogenous". Modules compute all four. It also counted a module that only
  declares a symbol as a reader.
- The role map's lists hold for a default run now. It counted copies for the report (`ov_x = vm_x.l`) and code that a
  default run leaves out, and it missed a module that fills one slice of a symbol and reads another in one statement.
  Modules that do it only in code that is left out stand apart.
- The list of files that a run's start rewrites lacked `npi_ndc_aff_lock_share.cs3` and the calibration files, and one
  of the tests that decide it.
- Eight sets of pairs (mappings) had wrong members. Members are now whole tuples, in every dimension.
- A switch's options could hold the heading of the next switch, and seven switches lacked their comment. `c09_pop_scenario`
  and `c09_gdp_scenario` showed a comment of another setting.
- A realization set in `config/default.cfg` in single quotes, or set twice, was read wrongly. The last line wins, as in R.

## [2.0.0] - 2026-12-27

The lean layout: a new agent in place of the documentation system of 1.1.0.

### What the agent is now
- One agent for three code bases of your own MAgPIE checkout: the R preprocessing that makes the input data (madrat
  and the mr* packages), the GAMS model, and magpie4, which writes the reports. It reads the code before it answers,
  cites `file:line` for each claim read in code and says when a claim is inferred, and says what it did not check. It
  answers for your own setup: the start script or the finished run you name (from that run's own records), and what a
  default run does only when you name neither.
- The separate preprocessing agent, magpie-preproc-agent (deployed as `PREPROC_AGENT.md` in the model root), is
  retired. Its coverage is in this agent, and its trace commands are part of `/trace`.
- The hub, `AGENT.md`, and its rule files in `rules/` say how to look things up; they hold no facts about your tree.
  The facts come from the code and from indexes built from your own checkout: `index/gams/` from the model,
  `index/r/` from the R package clones, and `index/magpie4/` from the magpie4 clone (which functions read each GDX
  symbol). The indexes are never committed.
- `python3 gen/status.py`, the status command, rebuilds any index that is missing or stale and prints one line each
  on the context, this repository's own commit, the three indexes, your input data, the package clones and your
  notes; `--no-build` reports without building. `python3 gen/pins.py` says whether each package clone is the
  version you run, and, with `--run <run-folder>`, which of the code here is that run's.
- The R package clones also cover mstools, GDPuc, gdx2 and lpjmlkit, whose functions are called where input data
  or report values are made: mstools' `tool*` functions in the mr* packages, GDPuc's currency conversion, gdx2's
  `readGDX`, through which magpie4 reads the GDX file, and lpjmlkit's `read_io`, which reads LPJmL-format files
  for mrlandcore. mstools is in `index/r/`; the other three are cloned to be read. Like the other clones, all
  four are cloned at `input/renv.lock`'s pin; magpie4 calls GDPuc and gdx2 with the version of the renv library (or
  of a run's `renv.lock`), so `gen/pins.py` and the `clones` line count those two as matching only when that
  version is the clone's, and otherwise name them as not counted.
- Personal notes: when you correct the agent, it can keep a short note for you. Notes are off unless a command is
  given `--personal`, are kept in `~/.magpie-agent/notes/` (or the git-ignored `notes/personal/` when the home
  folder cannot be written) and are never shipped (`notes/README.md`).

### What changed for you
- The module documentation, the cross-module notes and the commands that maintained them (validation among them)
  are gone. They remain in the history, at tag `v1.1.0`.
- The commands are `/explain`, `/trace`, `/sync`, `/magpie-update`, `/bootstrap` and `/guide`.
  `/update` was renamed `/magpie-update`, since Claude Code's built-in `/restart` answers to `update`.
- An automatic check of draft answers was piloted and kept outside this release: it raised the cost of an answer by
  75% without a shown benefit.
- Answers to questions have a fixed form: Short answer, Detailed answer (the deciding code copied into a block, with
  the conditions around it), Versions (only when a version differs), Not checked and Setup checks (only when a
  status line limits the answer).
- Every answer is in simple technical English: short sentences with one idea each, common words, the model's own names
  explained at first use, and no condition or doubt dropped to make a sentence short.
- Under "Setup checks", each status line whose state or own note limits what the answer can claim is quoted as
  printed, after one plain sentence on what it means for the answer; a healthy state with no such note is not reported,
  and an answer that no line limits has no Setup checks heading.
- In Claude Code, a hook (`tools/context_hook.py`) tells the agent to run the status command again when your tree
  has changed under a session (a branch switch, a pull, an edit) before it reads `index/`.
- The status command checks the agent folder's own layout first and prints a `layout` line only when the folder is
  on the old layout, mid-rebase or otherwise unfinished; the agent runs it once per reply, and again only after an
  edit, a pull or a branch switch, or when the hook says so.
- `python3 gen/pins.py --locate <run> <name>...` finds a module file, a realization or a symbol in a finished run's
  `full.gms` in one call: each file's own lines, found by comparison with the files at the run's commit, whether
  the module file may be named beside them, each symbol line's file and line at the run's commit (or what is not
  confirmed), its declaration as the run's text has it, and the citation rule in one line; `--all` prints what it
  leaves out after "and N more". It reads the run's root model file from its config.yml and says when a declaration
  sits where GAMS may have skipped it (conditional compilation, `$abort` and `$dollar` included); a folder of data
  files lists each one the run included.
- `python3 gen/pins.py` prints a compact report by default: the run lines, the summary, the rows (one line per
  verdict and pin source) and one short "what to do" line per state; `--full` prints the whole legend, with the
  commands that would clone the pinned versions.
- `python3 gen/pins.py --run <run>` ends with the key rules for answers about a finished run (where to read a setting,
  the line finder, placeholder inputs, which data sets are current, and, where the checkout is not at the
  run's commit, the scripts), so that a model that does not open `rules/run_provenance.md` still gets them.
- The agent does not use the web to answer, commit or push, clone packages or update itself unless you ask, or
  start R in the model root or a run folder.

### What you need to do
- Normally nothing beyond running `/bootstrap` once, in a new session in the model root. It asks before each step
  that writes outside `magpie-agent/` or uses the network: for Claude Code it installs the context hook and the
  command shims; it offers to keep the agent out of the model repository's `git status`, runs the status command,
  and offers to clone the R packages. A first install is in README's "Setup".
- If your `magpie-agent/` folder is still on the old layout, its start-up pull brings this one at your next session, and
  you are on it from the session after that. The pull also puts the new hub copies in place; the agent then offers to install the context hook and the command shims, then `/bootstrap`. If you pulled
  `magpie-agent/` by hand with `git pull`, follow README's "Coming from the old layout": deploy the hub copies and run
  `python3 magpie-agent/tools/context_hook.py --install` from the model root, then `/bootstrap` in a new session.
- If you have edits in the old `magpie-agent/`, that pull can stop part-way, or do nothing and say nothing. Follow README's
  "Coming from the old layout" (it also names one case in which git overwrites a file of yours): the switch side by side keeps the old folder unchanged as
  `magpie-agent.old-layout-YYYYMMDD` for you to delete.
- If you cloned the R packages before this release, the status command's `clones` line names the packages new to
  the set that your `input/renv.lock` pins; `python3 preproc/scripts/clone_packages.py` clones them (it needs the
  network).
- `PREPROC_AGENT.md` in the model root is no longer read; delete it when you like.

## [1.1.0] - 2026-06-05

Headline: the documentation has been driven to a demonstrably-current,
accuracy-stabilized state, and the agent's reach now spans the full MAgPIE
pipeline (R preprocessing -> GAMS core -> R reporting).

### Validation
- Semantic-validation flywheel extended from **13 to 47 rounds**. Recent rounds
  R41-R47 scored **9.28-9.57** (R43 = 9.57, highest on record); the documentation
  periphery is stabilized; doc-quality is ~10; rounds now net few or zero doc bugs,
  all fixed in-round.
- Cumulative doc bugs across all rounds: **~892 found / ~653 fixed** (v1.0.0
  reported 291 / 256 at round 13).
- Syntactic validator hardened: **32 -> 43 checks, 0 errors**. Added a Check-10
  AGENT.md-vs-deployed-copy drift guard, equation-name drift pre-flag, comma-list
  multi-citation parsing, a body-citation false-positive guard, and advisory
  unit-claim and `.scale`-value checks; freshness re-anchored to canonical `develop`.
- Docs current with MAgPIE `develop` @ee98739fd (0 commits behind at release).

### Added
- **Twin-agent architecture.** A companion preprocessing agent (`PREPROC_AGENT.md`)
  now covers the R input-data pipeline (madrat, mrcommons, mrmagpie, mrland,
  mrwater, ...), with a twin-agent disambiguation protocol in `AGENT.md` to prevent
  misroutes between the two agents. (Absent at v1.0.0.)
- **magpie4 downstream reporting layer.** Version-pinned `report.mif` / IAMC-variable
  provenance via `agent/helpers/magpie4_reference.md` (`project/version_pins.json`,
  magpie4 2.70.0), guarded across rounds by regression questions G3/G4. (Absent at
  v1.0.0.)
- **Structural pipeline audits.** 8 rounds of multi-lens audits of the agent's own
  machinery, logged in `audit/pipeline_audit_rounds.json`. (New file since v1.0.0.)
- **20 anti-confabulation MANDATEs** in `agent/helpers/verifiers.md`, auto-loaded on
  GAMS-identifier / equation / realization / default triggers. (New helper since
  v1.0.0.)
- `/pipeline-audit` slash command.
- Auto-loading context helpers expanded from **12 to 17**.

### Changed
- **Open-work SSOT consolidated** into `audit/BACKLOG.md` (new since v1.0.0). The
  live `CURRENT_STATE.json` SSOT convention was retired (R6 audit, 2026-05-25) in
  favour of the `audit/` artifacts plus the git log; the v1.0 snapshot is kept as a
  frozen historical marker.
- `AGENT.md` trimmed under the auto-load size threshold, with binding rules hoisted
  into auto-loaded helpers (`verifiers.md`, etc.).

### Removed
- `/feedback` slash command (2026-05-24). The agent now records lessons directly into
  `modules/module_XX_notes.md`, helper `Lessons Learned` sections, and
  `audit/global/agent_lessons.md`; there is no external submission inbox.

(Slash-command count is unchanged at 10: `/pipeline-audit` added, `/feedback`
retired. Cross-module conservation docs unchanged at 6.)

## [1.0.0] - 2026-03-07

First release of the magpie-agent: a specialized AI assistant for the MAgPIE
land-use model.

### Added
- 46/46 module documentation files (230K+ words).
- 13-round semantic-validation flywheel (accuracy 6.7 -> 8.6 / 10).
- 291 doc bugs found, 256 fixed across validation rounds.
- 32-check syntactic validator (778 variables, 269 equations, 68 realizations,
  2231 citations).
- Three-layer maintenance protocol (syntactic + sync + semantic).
- 12 auto-loading context helpers.
- 10 slash commands: `/guide`, `/sync`, `/explain`, `/trace`, `/validate`,
  `/validate-module`, `/validate-semantic`, `/update`, `/feedback`, `/bootstrap`.
- 6 cross-module conservation / safety docs.
- Core architecture documentation suite.

[1.1.0]: https://github.com/mscrawford/magpie-agent/releases/tag/v1.1.0
[1.0.0]: https://github.com/mscrawford/magpie-agent/releases/tag/v1.0.0
