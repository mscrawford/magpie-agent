# Package clones

Load this before you clone a package, refresh a clone, or judge one against a lockfile. `input/renv.lock`, `renv.lock`
and `renv/library` are in the model root; `preproc/`, `.cache/` and `index/` are in `magpie-agent/`. The hub's "Sources
outside the model" holds the rules for reading them.

- **The preprocessing packages** are cloned to `preproc/.cache/sources/` by
  `python3 magpie-agent/preproc/scripts/clone_packages.py`, at the versions `input/renv.lock` pins; without it, at those
  of `renv.lock`, which pins the model's own library, not the preprocessing; without both, at the pins an earlier run of
  the script recorded on this machine (none ships). `--renv-lock <file>` names another lockfile. The `r` line says when
  clones are missing, when one is a recorded fallback at another commit than its pin, and when they were judged only
  against that record. It does not say when the model root's `renv.lock` stood in: check whether `input/renv.lock`
  exists. A package's part of `index/r/` describes the pinned code only when its `gen/pins.py` row matches.
- **magpie4** is cloned to `.cache/sources/magpie4/` by `python3 magpie-agent/gen/sync_magpie4_clone.py`. Without
  `--renv-lock <file>` it clones at the commit `input/renv.lock` pins (the input data's lockfile, not the library the
  checkout runs), else the model root's `renv.lock`. `gen/pins.py` judges that clone against another record: the magpie4
  installed in the checkout's renv library (`renv/library`), or, with `--run`, the run's `renv.lock`. The two can
  differ, so a fresh clone can show MISMATCH there; then clone with `--renv-lock` naming the run's `renv.lock` (for the
  checkout's library, the `renv.lock` of a recent run started with the checkout's renv active: the start script
  snapshots that library into the run folder, `renv::snapshot` in `scripts/start_functions.R`, and the library can
  change after), or say which version you read. A row that says LOCAL BUILD was installed from a local folder, which no
  clone can be shown to be: say which version you read. The same holds for SOURCE UNKNOWN: nothing records where that
  build came from (renv's `Source: "unknown"`, a DESCRIPTION with no repository or remote field), so it may be a local
  one. The model root has no `renv.lock` by default (its `.Rprofile` says so). There is one magpie4 clone: cloning a
  run's version replaces the checkout's.
- **Git on a clone.** The clones are partial (`--filter=blob:none`): run every git command on one
  (`git show <rev>:<file>`, `git log -p`, `git diff`, `git diff-tree --stat <rev>`, `git blame`) with
  `GIT_NO_LAZY_FETCH=1 GIT_ALLOW_PROTOCOL=none` in front, or after `export GIT_NO_LAZY_FETCH=1 GIT_ALLOW_PROTOCOL=none`
  in the same command; without it git fetches a missing version over the network. When it fails, that version is not
  stored here.

Without a model tree found, pass `--magpie-root DIR` to the status command, to `gen/pins.py` and to the notes tool;
the preprocessing scripts take it as the environment variable `MAGPIE_DIR`, and `gen/sync_magpie4_clone.py` takes
`--renv-lock <file>`.
