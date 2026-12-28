#!/usr/bin/env Rscript
# Build boundary.json: maps each MAgPIE input file to the pik-piam function
# that produces it.
#
# Rewritten 2026-05-17 (pipeline-audit R1, Lens 1/2/5) from a regex scan to a
# static base::parse() AST scan. The regex version silently dropped
# `file = <variable>` calls, harvested phantom entries from commented-out
# calcOutput calls, missed save()/write.magpie() writers, and mis-balanced
# 2-level-nested parens. parse() ignores comments and nesting natively and the
# AST exposes the file= argument whatever its form — the same move that retired
# build_index.R's regex.
#
# By hand: Rscript --vanilla preproc/scripts/boundary_map_builder.R [--out DIR] [--sources DIR]
# --sources names the folder that holds the clones (default: preproc/.cache/sources).
# Writes boundary.json to index/r/ at the top of the combined repository (or to --out DIR).
# Start R OUTSIDE the MAgPIE checkout (its .Rprofile activates renv); set MAGPIE_DIR to name
# the checkout, else it is found above this script.

library(jsonlite)

get_script_dir <- function() {
  args <- commandArgs(trailingOnly = FALSE)
  file_flag <- grep("^--file=", args, value = TRUE)
  if (length(file_flag)) {
    dirname(normalizePath(sub("^--file=", "", file_flag[1])))
  } else {
    getwd()
  }
}

agent_dir  <- normalizePath(dirname(get_script_dir()))
source(file.path(agent_dir, "scripts", "lib", "magpie_root.R"))
magpie_dir <- find_magpie_root(agent_dir)
if (is.na(magpie_dir)) stop("MAgPIE checkout not found above ", agent_dir, " - set MAGPIE_DIR.")

if (!file.exists(file.path(agent_dir, "project", "version_pins.json"))) {
  stop("project/version_pins.json not found - from the model root, run python3 magpie-agent/preproc/scripts/clone_packages.py first.")
}
if (!dir.exists(file.path(magpie_dir, "modules"))) {
  stop("Cannot find magpie/modules/ — check directory structure")
}

cat("Building boundary map (static AST parse)...\n")
cat("  MAgPIE dir:", magpie_dir, "\n")

# ── 1. Collect MAgPIE input files ─────────────────────────────────────────────

input_patterns <- c(
  file.path(magpie_dir, "modules", "*", "input"),
  file.path(magpie_dir, "modules", "*", "*", "input"),
  file.path(magpie_dir, "input")
)

magpie_input_files <- character(0)
for (pat in input_patterns) {
  dirs <- Sys.glob(pat)
  for (d in dirs) {
    if (dir.exists(d)) {
      files <- list.files(d, full.names = FALSE)
      magpie_input_files <- c(magpie_input_files, files)
    }
  }
}
magpie_input_files <- unique(magpie_input_files)
all_input_files    <- magpie_input_files
magpie_input_files <- magpie_input_files[grepl("\\.(cs2b|cs2|cs3|cs4|cs5|csv|mz|rda|rds|mif)$", magpie_input_files, ignore.case = TRUE)]
# Self-audit (2026-05-16): warn on input-dir extensions not in the allowlist,
# so a newly added data format is loud rather than silently excluded.
known_non_data_ext <- c("files", "callr", "log", "ods", "txt",
                        "pucfiles", "md", "lock", "pdf")
dropped_ext <- setdiff(
  unique(tolower(sub(".*\\.", "", setdiff(all_input_files, magpie_input_files)))),
  known_non_data_ext)
if (length(dropped_ext)) {
  cat("  NOTE: unrecognized extension(s) in MAgPIE input dirs:",
      paste(dropped_ext, collapse = ", "),
      "- add to the allowlist above if data, else to known_non_data_ext\n")
}
cat("  MAgPIE input files found:", length(magpie_input_files), "\n")

# ── 2. AST helpers ────────────────────────────────────────────────────────────

# A `full* <- function(...)` top-level definition.
is_full_def <- function(e) {
  is.call(e) && length(e) >= 3 && is.symbol(e[[1]]) &&
    as.character(e[[1]]) %in% c("<-", "=") &&
    is.symbol(e[[2]]) && grepl("^full", as.character(e[[2]])) &&
    is.call(e[[3]]) && is.symbol(e[[3]][[1]]) &&
    as.character(e[[3]][[1]]) == "function"
}

# The effective function name of a call head: a bare symbol, or the name from
# a `pkg::fn` / `pkg:::fn` qualified head. NULL if neither.
call_head_name <- function(head) {
  if (is.symbol(head)) return(as.character(head))
  if (is.call(head) && length(head) == 3 && is.symbol(head[[1]]) &&
      as.character(head[[1]]) %in% c("::", ":::") && is.symbol(head[[3]])) {
    return(as.character(head[[3]]))
  }
  NULL
}

# Resolve a file= argument node to a concrete filename, or NA_character_ if it
# is dynamic (depends on a non-literal). Handles: a string literal; a variable
# bound to a string literal in the same function; paste()/paste0() of parts
# that all resolve to literals (a single-literal paste0 included — pipeline-
# audit R1 Lens 5).
resolve_file_arg <- function(arg, assigns) {
  if (is.character(arg) && length(arg) == 1) return(arg)
  if (is.symbol(arg)) {
    v <- assigns[[as.character(arg)]]
    return(if (is.null(v)) NA_character_ else v)
  }
  if (is.call(arg) && is.symbol(arg[[1]]) &&
      as.character(arg[[1]]) %in% c("paste0", "paste")) {
    al <- as.list(arg)[-1]
    nm <- names(al); if (is.null(nm)) nm <- rep("", length(al))
    parts <- al[!nm %in% c("sep", "collapse")]
    lits <- vapply(parts, function(p) {
      if (is.character(p) && length(p) == 1) return(p)
      if (is.symbol(p)) {
        v <- assigns[[as.character(p)]]
        return(if (is.null(v)) NA_character_ else v)
      }
      NA_character_
    }, character(1))
    if (length(lits) == 0 || any(is.na(lits))) return(NA_character_)
    sep <- if (as.character(arg[[1]]) == "paste") " " else ""
    return(paste(lits, collapse = sep))
  }
  NA_character_
}

# Walk a full* body in source order, collecting file-producing calls. The
# `assigns` env is updated as `var <- "literal"` statements are reached
# (last-wins), so a `file = <variable>` argument resolves to the literal
# bound at THAT call site: a variable reassigned between two producer calls
# yields the right filename for each. The old first-wins pre-pass recorded
# only the first literal and silently dropped later outputs (pipeline-audit
# R2-4). Returns list(method=, calc_type=, file=); file is NA when dynamic.
extract_producers <- function(node, assigns) {
  out <- list()
  if (is.call(node)) {
    # `var <- "literal"` (incl. `=`, `<<-`): update the binding last-wins,
    # in source order, before any later producer call reads it.
    if (length(node) >= 3 && is.symbol(node[[1]]) &&
        as.character(node[[1]]) %in% c("<-", "=", "<<-") &&
        is.symbol(node[[2]]) && is.character(node[[3]]) &&
        length(node[[3]]) == 1) {
      assign(as.character(node[[2]]), node[[3]], envir = assigns)
    }
    hn <- call_head_name(node[[1]])
    if (!is.null(hn) && hn %in% c("calcOutput", "write.magpie", "save")) {
      argl <- as.list(node)[-1]
      nm <- names(argl); if (is.null(nm)) nm <- rep("", length(argl))
      file_key <- if (hn == "write.magpie") "file_name" else "file"
      if (file_key %in% nm) {
        calc_type <- ""
        if (hn == "calcOutput") {
          if ("type" %in% nm) {
            t <- argl[[which(nm == "type")[1]]]
            if (is.character(t) && length(t) == 1) calc_type <- t
          } else {
            pos <- which(nm == "")
            if (length(pos)) {
              t <- argl[[pos[1]]]
              if (is.character(t) && length(t) == 1) calc_type <- t
            }
          }
        }
        out <- c(out, list(list(
          method    = hn,
          calc_type = calc_type,
          file      = resolve_file_arg(argl[[which(nm == file_key)[1]]], assigns)
        )))
      }
    }
    for (i in seq_along(node)) out <- c(out, extract_producers(node[[i]], assigns))
  }
  out
}

# ── 2b. Self-test ─────────────────────────────────────────────────────────────
# `Rscript scripts/boundary_map_builder.R --self-test` exercises
# extract_producers / resolve_file_arg on synthetic ASTs and exits. The R2-4
# positional file= fix is benign on today's sources (no production full
# reassigns a file= variable to distinct literals), so only a unit test can
# catch a regression of it. (pipeline-audit R2-4.)
run_self_test <- function() {
  ok <- TRUE
  report <- function(desc, cond) {
    cat(if (isTRUE(cond)) "  PASS: " else "  FAIL: ", desc, "\n", sep = "")
    if (!isTRUE(cond)) ok <<- FALSE
  }
  files_of <- function(node) {
    p <- extract_producers(node, new.env(parent = emptyenv()))
    vapply(p, `[[`, character(1), "file")
  }
  cat("boundary_map_builder.R --self-test\n\n")

  # R2-4: a file= variable reassigned between two producer calls resolves to
  # the literal live at each call site (source order, last-wins). The old
  # first-wins pre-pass gave both calls the FIRST literal.
  report("R2-4: reassigned file= variable resolves positionally",
         identical(files_of(quote({
           fname <- "first.mz"
           calcOutput("Alpha", file = fname)
           fname <- "second.mz"
           calcOutput("Beta", file = fname)
         })), c("first.mz", "second.mz")))

  # Regression guards: single binding, paste0() of literals, bare string
  # literal all still resolve; an unbound variable stays dynamic (NA).
  report("single literal binding resolves",
         identical(files_of(quote({
           out <- "only.mz"
           calcOutput("Gamma", file = out)
         })), "only.mz"))
  report("paste0() of literals resolves",
         identical(files_of(quote(
           calcOutput("Delta", file = paste0("pre_", "x", ".mz")))),
           "pre_x.mz"))
  report("bare string-literal file= resolves",
         identical(files_of(quote(
           calcOutput("Zeta", file = "lit.mz"))), "lit.mz"))
  report("unbound file= variable stays dynamic (NA)",
         is.na(files_of(quote(
           calcOutput("Eps", file = someUnboundVar)))))

  cat(if (ok) "\nself-test: all passed\n" else "\nself-test: FAILED\n")
  if (ok) 0L else 1L
}

if ("--self-test" %in% commandArgs(trailingOnly = TRUE)) {
  quit(save = "no", status = run_self_test())
}

# ── 3. Scan full* functions in all packages ───────────────────────────────────

pins <- fromJSON(file.path(agent_dir, "project", "version_pins.json"))

# Package-SHA provenance: copy version_pins.json SHAs into boundary.json so an
# auditor can pin this map to exact commits without cross-referencing
# build_log.json (written separately, minutes later, by build_index.R).
# (pipeline-audit R2-17.)
package_shas <- lapply(pins$packages, function(p) p$sha)

boundary <- list()
parse_errors <- 0L

mk_entry <- function(pkg, fn_name, rfile, p) {
  dynamic <- is.na(p$file)
  bn <- if (dynamic) "<dynamic>" else basename(p$file)
  list(
    file            = if (dynamic) "<dynamic>" else p$file,
    file_basename   = bn,
    in_magpie       = if (dynamic) NA else bn %in% magpie_input_files,
    producer_pkg    = pkg,
    producer_fn     = fn_name,
    producer_method = p$method,
    calc_type       = p$calc_type,
    calc_fn         = if (nchar(p$calc_type)) paste0("calc", p$calc_type) else "",
    dynamic         = dynamic,
    source_file     = paste0(pkg, "/R/", basename(rfile))
  )
}

sources_dir <- r_sources_dir(agent_dir)
parse_error_files <- character(0)
for (pkg in names(pins$packages)) {
  r_dir   <- file.path(sources_dir, pkg, "R")
  if (!dir.exists(r_dir)) next

  for (rfile in list.files(r_dir, pattern = "\\.R$", full.names = TRUE)) {
    parsed <- tryCatch(parse(rfile, keep.source = FALSE, encoding = "UTF-8"),
                       error = function(e) NULL)
    if (is.null(parsed)) {
      parse_errors <- parse_errors + 1L
      parse_error_files <- c(parse_error_files, paste0(pkg, "/R/", basename(rfile)))
      next
    }

    for (e in parsed) {
      if (!is_full_def(e)) next
      fn_name <- as.character(e[[2]])
      body    <- e[[3]]
      assigns <- new.env(parent = emptyenv())
      for (p in extract_producers(body, assigns)) {
        boundary[[length(boundary) + 1]] <- mk_entry(pkg, fn_name, rfile, p)
      }
    }
  }
  cat("  Scanned", pkg, "\n")
}
if (parse_errors) cat("  NOTE:", parse_errors, "file(s) failed to parse\n")

# ── 4a. Sort: production producers before example/test producers for the same
#        file (fm_tau1995.cs4 was once wrongly attributed to madrat::fullEXAMPLE;
#        the production producer is mrland::fullMAGPIE). Stable sort.
producer_fns <- vapply(boundary, `[[`, character(1), "producer_fn")
producer_priority <- ifelse(
  grepl("(EXAMPLE|TEST|DEMO)$|^fullEXAMPLE$", producer_fns, ignore.case = TRUE),
  1L, 0L)
for (i in seq_along(boundary)) {
  boundary[[i]]$producer_priority <-
    if (producer_priority[i] == 0L) "production" else "example_or_test"
}
boundary <- boundary[order(producer_priority)]

# ── 4b. MAgPIE inputs with no producer match ──────────────────────────────────

mapped_basenames <- vapply(boundary, `[[`, character(1), "file_basename")
unmapped <- setdiff(magpie_input_files, mapped_basenames)

# Summary metrics, reused by the JSON summary block and the console report.
# producer_entries counts call sites, NOT distinct files: validation.mif alone
# has 157 producer entries, so the former `mapped` field overcounted coverage
# against total_magpie_inputs. (pipeline-audit R2-10.)
is_dynamic     <- vapply(boundary, `[[`, logical(1), "dynamic")
distinct_files <- length(unique(
  vapply(boundary[!is_dynamic], `[[`, character(1), "file_basename")))
inputs_covered <- length(magpie_input_files) - length(unmapped)

# ── 5. Write output ───────────────────────────────────────────────────────────

ts <- format(Sys.time(), "%Y-%m-%dT%H:%M:%SZ", tz = "UTC")

out <- list(
  `_schema_doc` = paste(
    "boundary.json maps each preprocessing output file to its producing R function.",
    "Built by scripts/boundary_map_builder.R via static base::parse() AST scan of",
    "full* functions: calcOutput(file=), write.magpie(file_name=) and save(file=)",
    "calls. producer_method names which. in_magpie: TRUE iff the file basename is",
    "found in a MAgPIE modules/*/input or input/ directory with a recognized data",
    "extension (directory membership, NOT a claim about how directly it is consumed).",
    "producer_priority: 'production' vs 'example_or_test'. dynamic: filename depends",
    "on a non-literal, in_magpie is NA. Entries are sorted production-priority",
    "first; when a production and an example_or_test producer share a",
    "file_basename, the first (production) entry is authoritative. When several",
    "production fulls write the same basename (e.g. cropareaShr.mz) all entries",
    "are valid and 'first' is only stable-sort order, not a precedence claim.",
    "summary.producer_entries counts producer call sites, not distinct files (one",
    "basename written by N producers or written N times counts N; validation.mif",
    "alone accounts for 157). distinct_files_mapped counts distinct non-dynamic",
    "output basenames; distinct_inputs_covered counts MAgPIE input files with at",
    "least one producer (always <= total_magpie_inputs)."),
  last_built_at = ts,
  package_shas  = package_shas,
  boundary      = boundary,
  unmapped_inputs = unmapped,
  parse_error_files = I(parse_error_files),
  summary = list(
    total_magpie_inputs     = length(magpie_input_files),
    producer_entries        = length(boundary),
    distinct_files_mapped   = distinct_files,
    distinct_inputs_covered = inputs_covered,
    unmapped                = length(unmapped),
    dynamic                 = sum(is_dynamic)
  )
)

index_dir <- r_index_dir(agent_dir)
dir.create(index_dir, showWarnings = FALSE, recursive = TRUE)
write_json(out, file.path(index_dir, "boundary.json"), auto_unbox = TRUE, pretty = TRUE)

cat("\nBoundary map built at", ts, "\n")
cat("  MAgPIE inputs:", length(magpie_input_files), "\n")
cat("  Producer entries:", length(boundary), "\n")
cat("  Distinct inputs covered:", inputs_covered, "of", length(magpie_input_files), "\n")
cat("  Unmapped inputs:", length(unmapped), "\n")
cat("  Dynamic (manual review):", sum(is_dynamic), "\n")
cat("Output:", file.path(index_dir, "boundary.json"), "\n")
