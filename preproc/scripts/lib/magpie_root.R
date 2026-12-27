# Locate the MAgPIE checkout this agent serves: the MAGPIE_DIR environment variable, else the
# nearest directory above `start` that holds main.gms and modules/. The scripts used to assume
# `<agent>/..`; inside the combined repository the agent directory is one level deeper.
# Returns NA_character_ when there is no model tree above `start`.
find_magpie_root <- function(start) {
  env <- Sys.getenv("MAGPIE_DIR", unset = "")
  if (nzchar(env)) return(normalizePath(env, mustWork = FALSE))
  d <- normalizePath(start, mustWork = FALSE)
  repeat {
    if (file.exists(file.path(d, "main.gms")) && dir.exists(file.path(d, "modules"))) return(d)
    up <- dirname(d)
    if (identical(up, d)) return(NA_character_)
    d <- up
  }
}

# The R index's directory: index/r/ at the top of the combined repository (the parent of the
# preproc agent directory), beside index/gams/. `--out DIR` on the command line names another one.
r_index_dir <- function(agent_dir, args = commandArgs(trailingOnly = TRUE)) {
  i <- match("--out", args)
  if (!is.na(i) && i < length(args)) return(normalizePath(args[i + 1], mustWork = FALSE))
  file.path(dirname(normalizePath(agent_dir, mustWork = FALSE)), "index", "r")
}

# The package clones the R index is built from: `--sources DIR` on the command line, else
# .cache/sources/ in the preproc agent directory. Never the absolute source_dir that
# project/version_pins.json recorded when it was written: after a checkout is moved that path
# names clones elsewhere (or none), while the status command checks the clones beside the scripts.
r_sources_dir <- function(agent_dir, args = commandArgs(trailingOnly = TRUE)) {
  i <- match("--sources", args)
  if (!is.na(i) && i < length(args)) return(normalizePath(args[i + 1], mustWork = FALSE))
  file.path(normalizePath(agent_dir, mustWork = FALSE), ".cache", "sources")
}
