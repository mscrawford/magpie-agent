#!/usr/bin/env Rscript
# Build the structural index by STATIC PARSING of the cloned package source.
#
# Supersedes the madrat-introspection build_index.R (rewritten 2026-05-17).
# Bug classes B-6 + B-7: madrat::getCalculations()/getMadratGraph() introspect
# *loaded* packages — whatever version is on .libPaths(), not the renv.lock-
# pinned source that clone_packages.py placed in .cache/sources/. When the
# loaded library was stale the index carried phantom functions and missed real
# ones (B-7), and the getMadratGraph $from/$to columns were mapped to
# caller/callee inverted (B-6).
#
# This builder parses .cache/sources/<pkg>/R/*.R directly with base R parse():
# no package loading, no library-state dependency, always matches the pinned
# SHAs recorded in project/version_pins.json. parse() handles the two-line
# `name <-\n  function(...)` definition form natively (old bug B-3).
#
# Outputs, in index/r/ at the top of the combined repository (gitignored; built and
# kept fresh by `python3 magpie-agent/gen/status.py`), or in the directory `--out DIR` names:
#   functions.json        — every madrat-convention function definition
#   callgraph.json        — calcOutput()/readSource() dispatch edges (from -> to)
#   unresolved_calls.json — calcOutput/readSource calls with a non-literal type
#   build_log.json        — packages parsed, versions + actual cloned-source HEAD SHAs, parse errors
#
# By hand: Rscript --vanilla preproc/scripts/build_index.R [--out DIR] [--sources DIR]
# --sources names the folder that holds the clones (default: preproc/.cache/sources); the
# source_dir paths in project/version_pins.json are not followed.
# Start R OUTSIDE the MAgPIE checkout (its .Rprofile activates renv); paths are taken from the
# script's own location, so any working directory works.

suppressPackageStartupMessages(library(jsonlite))

# ── path setup ────────────────────────────────────────────────────────────────
get_script_dir <- function() {
  args <- commandArgs(trailingOnly = FALSE)
  file_flag <- grep("^--file=", args, value = TRUE)
  if (length(file_flag)) {
    dirname(normalizePath(sub("^--file=", "", file_flag[1])))
  } else {
    getwd()
  }
}
script_dir <- get_script_dir()
agent_dir  <- normalizePath(dirname(script_dir))
source(file.path(agent_dir, "scripts", "lib", "magpie_root.R"))
index_dir  <- r_index_dir(agent_dir)
sources_dir <- r_sources_dir(agent_dir)
dir.create(index_dir, showWarnings = FALSE, recursive = TRUE)

pins_path <- file.path(agent_dir, "project", "version_pins.json")
if (!file.exists(pins_path)) {
  stop("project/version_pins.json not found - from the model root, run python3 magpie-agent/preproc/scripts/clone_packages.py first.")
}
pins <- fromJSON(pins_path)

# madrat-convention packages: clone_packages.py's PACKAGES without its
# NOT_INDEXED (framework utilities such as magclass and gms, and GDPuc, gdx2
# and lpjmlkit, which do not follow the calc*/read*/... naming convention).
# gen/status.py's self-test fails when the two lists disagree.
PACKAGES <- c(
  "madrat",
  "mrcommons", "mrmagpie", "mrland", "mrwater", "mrvalidation", "mrdownscale",
  "mrlandcore", "mrdrivers", "mrfaocore", "mrfactors", "mrsoil",
  "mstools"
)
PREFIXES     <- c("calc", "read", "convert", "full", "correct", "download", "tool", "report")
# A madrat name is prefix + CamelCase type; the type may begin with a digit
# (calc1stBioDem, calc2ndBioDem) so the char after the prefix is [A-Z0-9].
# tool* additionally allows a lowercase char: madrat's toolstartmessage and
# toolendmessage logging helpers are lowercase-after-prefix. The other
# prefixes keep [A-Z0-9]; calc/read + lowercase would wrongly match
# `calculate`, `readline` etc. (pipeline-audit R2-14.)
fn_prefix_other <- setdiff(PREFIXES, "tool")
fn_prefix_re    <- paste0("^((", paste(fn_prefix_other, collapse = "|"),
                          ")[A-Z0-9]|tool[A-Za-z0-9])")
fn_type_re   <- paste0("^(", paste(PREFIXES, collapse = "|"), ").*")

# ── helpers ───────────────────────────────────────────────────────────────────

# Parse a package NAMESPACE -> list(explicit = export() names,
# patterns = exportPattern() regexes). A function is exported iff its name is
# in `explicit` or matches any `patterns` regex (mrdrivers, e.g., exports its
# read*/download*/calcGDP* functions via exportPattern).
namespace_exports <- function(ns_path) {
  explicit <- character(0)
  patterns <- character(0)
  if (file.exists(ns_path)) {
    exprs <- tryCatch(parse(ns_path, keep.source = FALSE), error = function(e) NULL)
    for (e in exprs) {
      if (is.call(e) && is.symbol(e[[1]])) {
        directive <- as.character(e[[1]])
        if (directive == "export") {
          for (i in seq_along(e)[-1]) explicit <- c(explicit, as.character(e[[i]]))
        } else if (directive == "exportPattern") {
          for (i in seq_along(e)[-1]) patterns <- c(patterns, as.character(e[[i]]))
        }
      }
    }
  }
  list(explicit = explicit, patterns = patterns)
}

is_exported_name <- function(name, ns) {
  name %in% ns$explicit ||
    any(vapply(ns$patterns, function(p) grepl(p, name), logical(1)))
}

# Recursively collect calcOutput()/readSource() calls in an AST node.
# Returns a list of list(via=, to=, resolved=).
extract_dispatch <- function(node) {
  out <- list()
  if (is.call(node)) {
    head <- node[[1]]
    # Effective call name — a bare symbol, or the function from a pkg::fn /
    # pkg:::fn qualified head (madrat::calcOutput etc.; pipeline-audit R1 Lens
    # 1/2-F4 found 3 such dispatch edges silently dropped).
    head_name <- if (is.symbol(head)) {
      as.character(head)
    } else if (is.call(head) && length(head) == 3 && is.symbol(head[[1]]) &&
               as.character(head[[1]]) %in% c("::", ":::") && is.symbol(head[[3]])) {
      as.character(head[[3]])
    } else {
      NA_character_
    }
    if (!is.na(head_name) && head_name %in% c("calcOutput", "readSource")) {
      via  <- head_name
      argl <- as.list(node)[-1]
      nm   <- names(argl)
      if (is.null(nm)) nm <- rep("", length(argl))
      typearg <- NULL
      if ("type" %in% nm) {
        typearg <- argl[[which(nm == "type")[1]]]
      } else {
        positional <- which(nm == "")
        if (length(positional)) typearg <- argl[[positional[1]]]
      }
      if (is.character(typearg) && length(typearg) == 1 && !is.na(typearg)) {
        prefix <- if (via == "calcOutput") "calc" else "read"
        out <- c(out, list(list(via = via, to = paste0(prefix, typearg),
                                resolved = TRUE)))
      } else {
        out <- c(out, list(list(via = via, to = "UNKNOWN", resolved = FALSE,
                                reason = "non_literal_type_arg")))
      }
    } else if (!is.na(head_name) && head_name == "do.call") {
      # do.call("calcOutput", ...) / do.call(calcOutput, ...): a dispatch the
      # bare/`pkg::` head check above does not see. The `what` argument names
      # the dispatched function; its type sits inside the do.call args list,
      # not statically resolvable here, so emit an unresolved entry rather
      # than a (false) edge. (pipeline-audit R2-11.)
      argl <- as.list(node)[-1]
      nm   <- names(argl)
      if (is.null(nm)) nm <- rep("", length(argl))
      what <- if ("what" %in% nm) {
        argl[[which(nm == "what")[1]]]
      } else if (any(nm == "")) {
        argl[[which(nm == "")[1]]]
      } else {
        NULL
      }
      what_name <- if (is.character(what) && length(what) == 1) {
        what
      } else if (is.symbol(what)) {
        as.character(what)
      } else {
        NA_character_
      }
      if (!is.na(what_name) && what_name %in% c("calcOutput", "readSource")) {
        out <- c(out, list(list(via = what_name, to = "UNKNOWN",
                                resolved = FALSE, reason = "do_call_dispatch")))
      }
    }
    for (i in seq_along(node)) out <- c(out, extract_dispatch(node[[i]]))
  }
  out
}

is_function_def <- function(e) {
  is.call(e) && length(e) >= 3 && is.symbol(e[[1]]) &&
    as.character(e[[1]]) %in% c("<-", "=", "<<-") &&
    is.symbol(e[[2]]) && is.call(e[[3]]) && is.symbol(e[[3]][[1]]) &&
    as.character(e[[3]][[1]]) == "function"
}

# Actual git HEAD of a cloned package. build_log.json::package_shas must
# record what was PARSED — the clone's real HEAD — not version_pins.json's
# requested/pinned SHA. For a bootstrap-fallback package (clone_packages.py
# fell back to a tag/HEAD because the pinned SHA was unreachable) the two
# differ, and recording the pin silently misrepresents the parsed source.
# (R15_infra_3.) Returns the 40-hex HEAD, or NA if it cannot be determined.
clone_head_sha <- function(source_dir) {
  res <- tryCatch(
    suppressWarnings(system2("git", c("-C", source_dir, "rev-parse", "HEAD"),
                             stdout = TRUE, stderr = FALSE,
                             # lazy fetching off: the clones are partial, and a read must never fetch
                             env = c("GIT_NO_LAZY_FETCH=1", "GIT_ALLOW_PROTOCOL=none"))),
    error = function(e) character(0))
  if (length(res) == 1 && grepl("^[0-9a-f]{40}$", res)) res else NA_character_
}

# The clone's own Version from its DESCRIPTION; `fallback` (the pinned version)
# when the file is missing, unreadable or names no Version.
clone_version <- function(source_dir, fallback) {
  v <- tryCatch(read.dcf(file.path(source_dir, "DESCRIPTION"), fields = "Version")[1, 1],
                error = function(e) NA_character_, warning = function(w) NA_character_)
  v <- unname(v)
  if (length(v) == 1 && !is.na(v) && nzchar(trimws(v))) trimws(v) else fallback
}

# ── parse every package ───────────────────────────────────────────────────────
cat("Building structural index by static parse of .cache/sources/ …\n")
all_functions   <- list()
edges_raw       <- list(); edge_keys  <- character(0)
unresolved_raw  <- list(); unres_keys <- character(0)
parse_errors    <- list()
pkg_versions    <- list(); pkg_shas   <- list()
packages_parsed <- character(0)
exportpattern_pkgs <- character(0)

for (pkg in PACKAGES) {
  entry <- pins$packages[[pkg]]
  if (is.null(entry)) {
    parse_errors[[length(parse_errors) + 1]] <-
      list(file = pkg, error = "not listed in project/version_pins.json")
    next
  }
  pkg_dir <- file.path(sources_dir, pkg)
  r_dir <- file.path(pkg_dir, "R")
  if (!dir.exists(r_dir)) {
    parse_errors[[length(parse_errors) + 1]] <-
      list(file = paste0(pkg, "/R"), error = "cloned source R/ directory missing")
    next
  }
  packages_parsed     <- c(packages_parsed, pkg)
  # Record the clone's OWN version (its DESCRIPTION), not the pin: they differ for a bootstrap fallback.
  # The pinned version stands in only when DESCRIPTION cannot be read.
  pkg_versions[[pkg]] <- clone_version(pkg_dir, entry$version)
  # Record the clone's ACTUAL git HEAD, not version_pins.json's pinned SHA —
  # they differ for bootstrap-fallback packages. (R15_infra_3.)
  head_sha            <- clone_head_sha(pkg_dir)
  pkg_shas[[pkg]]     <- if (!is.na(head_sha)) head_sha else entry$sha

  ns <- namespace_exports(file.path(pkg_dir, "NAMESPACE"))
  if (length(ns$patterns)) exportpattern_pkgs <- c(exportpattern_pkgs, pkg)

  n_fn <- 0L
  for (rfile in list.files(r_dir, pattern = "\\.R$", full.names = TRUE)) {
    parsed <- tryCatch(parse(rfile, keep.source = FALSE, encoding = "UTF-8"),
                       error = function(e) conditionMessage(e))
    if (is.character(parsed)) {              # parse() returns an expression; a
      parse_errors[[length(parse_errors) + 1]] <-   # character means it errored
        list(file = paste0(pkg, "/R/", basename(rfile)), error = parsed)
      next
    }

    for (e in parsed) {
      if (!is_function_def(e)) next
      fn_name <- as.character(e[[2]])
      if (!grepl(fn_prefix_re, fn_name)) next       # not a madrat-convention name
      is_exported <- is_exported_name(fn_name, ns)
      all_functions[[length(all_functions) + 1]] <- list(
        pkg         = pkg,
        name        = fn_name,
        type        = sub(fn_type_re, "\\1", fn_name),
        scope       = if (is_exported) "exported" else "internal",
        call        = paste0(pkg, if (is_exported) "::" else ":::", fn_name),
        # source_file disambiguates same-name entries (mrvalidation defines
        # calcValidPriceLand in two files) and lets build_liveness map a call
        # site to its caller by parsed name, not file stem. (pipeline-audit R2-2.)
        source_file = paste0(pkg, "/R/", basename(rfile))
      )
      n_fn <- n_fn + 1L

      for (d in extract_dispatch(e[[3]])) {
        if (d$resolved) {
          key <- paste(fn_name, d$to, pkg, d$via, sep = "\x1f")
          if (!(key %in% edge_keys)) {
            edge_keys <- c(edge_keys, key)
            edges_raw[[length(edges_raw) + 1]] <-
              list(from = fn_name, to = d$to, from_pkg = pkg, via = d$via)
          }
        } else {
          key <- paste(fn_name, pkg, d$via, d$reason, sep = "\x1f")
          if (!(key %in% unres_keys)) {
            unres_keys <- c(unres_keys, key)
            unresolved_raw[[length(unresolved_raw) + 1]] <-
              list(from = fn_name, to = "UNKNOWN", from_pkg = pkg, via = d$via,
                   reason = d$reason)
          }
        }
      }
    }
  }
  cat(sprintf("  %-13s v%-9s %4d functions\n", pkg, entry$version, n_fn))
}

if (length(exportpattern_pkgs)) {
  cat("  note: applied exportPattern() NAMESPACE rules for:",
      paste(exportpattern_pkgs, collapse = ", "), "\n")
}

fn_names  <- vapply(all_functions, `[[`, character(1), "name")
fn_pkgs   <- vapply(all_functions, `[[`, character(1), "pkg")
fn_files  <- vapply(all_functions, `[[`, character(1), "source_file")
dup_names <- sort(unique(fn_names[duplicated(fn_names)]))

# Same-package + same-name duplicates are an upstream defect: two files in one
# package define the same function, so R sources one over the other and the
# index carries an indistinguishable duplicate. Different-package same-name
# pairs (e.g. downloadUN_PopDiv in mrcommons and mrdrivers) are normal
# namespacing and are NOT flagged. (pipeline-audit R2-2.)
pkg_name_key  <- paste(fn_pkgs, fn_names, sep = "\x1f")
same_pkg_dups <- sort(unique(pkg_name_key[duplicated(pkg_name_key)]))
same_pkg_dup_detail <- lapply(same_pkg_dups, function(k) {
  parts <- strsplit(k, "\x1f", fixed = TRUE)[[1]]
  list(pkg = parts[1], name = parts[2],
       source_files = unname(fn_files[pkg_name_key == k]))
})

cat(sprintf("\n  %d functions, %d edges, %d unresolved, %d parse error(s).\n",
            length(all_functions), length(edges_raw), length(unresolved_raw),
            length(parse_errors)))
if (length(parse_errors)) {
  cat("  PARSE ERRORS (see build_log.json):\n")
  for (pe in parse_errors) cat("    ", pe$file, ": ", pe$error, "\n", sep = "")
}
if (length(same_pkg_dups)) {
  cat("  WARNING: same-package duplicate function name(s).\n")
  cat("    Upstream defect: two files in one package define the same name.\n")
  for (d in same_pkg_dup_detail) {
    cat("    ", d$name, " (", d$pkg, "): ",
        paste(d$source_files, collapse = ", "), "\n", sep = "")
  }
}

# ── emit JSON ─────────────────────────────────────────────────────────────────
now      <- format(Sys.time(), "%Y-%m-%dT%H:%M:%SZ", tz = "UTC")
built_by <- "build_index.R (static parse)"

write_json(list(
  last_built_at   = now,
  built_by        = built_by,
  packages_parsed = packages_parsed,
  functions       = all_functions
), file.path(index_dir, "functions.json"), pretty = TRUE, auto_unbox = TRUE)

write_json(list(
  last_built_at    = now,
  built_by         = built_by,
  `_schema_doc`    = paste(
    "edges: 'from' is the caller, 'to' is the calc*/read* dispatched to via",
    "calcOutput()/readSource(); 'via' names which. Built by static parse of",
    "literal type arguments — non-literal types are in unresolved_calls."),
  packages_parsed  = packages_parsed,
  edges            = edges_raw,
  unresolved_calls = unresolved_raw
), file.path(index_dir, "callgraph.json"), pretty = TRUE, auto_unbox = TRUE)

write_json(list(
  last_built_at = now,
  built_by      = built_by,
  unresolved    = unresolved_raw
), file.path(index_dir, "unresolved_calls.json"), pretty = TRUE, auto_unbox = TRUE)

write_json(list(
  built_at              = now,
  built_by              = built_by,
  packages_parsed       = packages_parsed,
  package_versions      = pkg_versions,
  package_shas          = pkg_shas,
  exportpattern_packages = exportpattern_pkgs,
  function_count        = length(all_functions),
  edge_count            = length(edges_raw),
  unresolved_count      = length(unresolved_raw),
  duplicate_names       = dup_names,
  same_package_duplicates = same_pkg_dup_detail,
  parse_errors          = parse_errors
), file.path(index_dir, "build_log.json"), pretty = TRUE, auto_unbox = TRUE)

cat("Wrote functions.json, callgraph.json, unresolved_calls.json, build_log.json to", index_dir, "\n")
cat("The boundary map is built separately; python3 magpie-agent/gen/status.py, from the model root, builds both.\n")
