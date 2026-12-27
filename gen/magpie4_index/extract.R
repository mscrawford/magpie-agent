#!/usr/bin/env Rscript
# extract.R - the parsing half of the magpie4 index (index/magpie4/gdx_readers.json).
#
# Reads the R source of a magpie4 clone with R's own parser (parse() and getParseData()), never with
# regular expressions, and writes the raw facts that gdx_readers.py turns into the product:
#   functions    every top-level function definition (`f <- function(...)`, also wrapped, as in
#                `f <- memoise(function(...))`): name, file, lines, formals (defaults classified)
#   local_functions  the functions defined inside a top-level function (`tmpCost <- function(...)` in
#                costs()), each a scope `owner/name` with its formals; every record below names the scope it
#                lies in, and calls to a local function are calls to that scope
#   gdx_calls    every readGDX() call (also gdx2::readGDX): its GDX argument, each symbol argument classified
#                (a string, c() of strings, a variable, `...`, a name built at run time, another expression),
#                its other named arguments (format, react, select, ...) as text, the if/else branches it sits
#                in (`conditions`, each with `test` when it compares a variable with literals), and `set_guard`
#                when it is `v <- readGDX(gdx, v)` (also wrapped in try() or suppressWarnings()) in the branch of
#                an `if` that runs only when `v`'s values are not all elements of what `v %in% ...` tests (the names
#                in `v` may be set elements, read only when they are not)
#   calls        calls from one package function to another: direct, written in a string (tryList("f(gdx)")),
#                or passed as a value to lapply() and the like; with the arguments matched to the callee's
#                formals by match.call(), and the if/else branches the call sits in
#   dispatch     calls of a function by a name held in a value: get(x, mode = "function"), match.fun(x) and
#                do.call(x, ...), with x classified (a string, a variable, another expression)
#   assignments  the assignments (and for-loop variables) of the variables that a readGDX call or a call to a
#                package function passes, with their positions and values classified
#   run_folder   dirname() of the GDX path: files read from the run folder, past the GDX
#   readers      calls to file readers (read.magpie, readRDS, ...), each with whether its path is traced to
#                the run folder (dirname of the GDX in the call, or in a variable assigned from it)
#   opaque       readGDX passed as a value or named in a string: reads this tool cannot follow
#   namespace    export() and exportPattern() of NAMESPACE; and the DESCRIPTION version
#
# Usage (status.py runs it): Rscript --vanilla gen/magpie4_index/extract.R --clone DIR --out FILE
# Start R OUTSIDE the MAgPIE checkout and this repository (their .Rprofile activates renv). Needs jsonlite.

suppressPackageStartupMessages(library(jsonlite))

args <- commandArgs(trailingOnly = TRUE)
arg_value <- function(flag) {
  i <- match(flag, args)
  if (is.na(i) || i == length(args)) stop("missing argument ", flag)
  args[[i + 1]]
}
clone <- normalizePath(arg_value("--clone"), mustWork = TRUE)
out_file <- arg_value("--out")

READ_GDX <- "readGDX"
# readGDX's arguments other than the GDX and the symbol names (`...`): the formals after `...` of
# gdx2::readGDX(gdx, ..., format, type, react, followAlias, spatial, temporal, magpieCells, select, restoreZeros,
# addAttributes), as gdx2 0.6.0 defines it (args(gdx2::readGDX)); this tool does not read gdx2 itself. Arguments
# after `...` match only by their full name, so any other named argument goes into `...`, and gdx2 0.6.0 reads
# c(...) as the symbol names: an argument of the older gdx package, such as `types = "sets"`, is a symbol name
# there (gdx_readers.py marks it `passed_as`).
READ_GDX_OPTIONS <- c("format", "type", "react", "followAlias", "spatial", "temporal", "magpieCells", "select",
                      "restoreZeros", "addAttributes")
DISPATCHERS <- c("get", "match.fun", "do.call")    # call a function named by a value
WRAPPERS <- c("try", "suppressWarnings", "suppressMessages", "invisible", "(")   # return the value they wrap
BUILDERS <- c("paste", "paste0", "sprintf", "gsub", "sub", "glue", "str_c", "toupper", "tolower", "format",
              "file.path", "rep", "sprintf")
HOFS <- c("lapply", "sapply", "vapply", "mapply", "Map", "mclapply", "parLapply", "do.call", "Reduce", "Filter",
          "outer", "apply")
PATH_BUILDERS <- c("file.path", "paste", "paste0", "normalizePath", "Sys.glob", "list.files", "sprintf", "dir",
                   "path.expand", "file.exists", "dir.exists", "(")
READERS <- c("read.magpie", "readRDS", "read.csv", "read.csv2", "read.table", "read.delim", "fread", "read_yaml",
             "loadConfig", "readLines", "read.report", "read.quitte", "nc_open", "rast", "raster", "brick", "load",
             "read_excel", "st_read", "scan")
ASSIGN_TOKENS <- c("LEFT_ASSIGN", "EQ_ASSIGN", "RIGHT_ASSIGN")
MAX_TEXT <- 200
MAX_PARSE <- 5000           # a text longer than this is not parsed again: it is no literal

short <- function(x) {
  x <- gsub("[[:space:]]+", " ", paste(x, collapse = " "))
  if (nchar(x) > MAX_TEXT) paste0(substr(x, 1, MAX_TEXT - 3), "...") else x
}
deparse_short <- function(e) short(deparse(e, width.cutoff = 200L, nlines = 5L))
reparse_text <- function(txt) {
  if (nchar(txt) >= MAX_PARSE) return(NULL)
  e <- tryCatch(parse(text = txt, keep.source = FALSE), error = function(err) NULL)
  if (is.null(e) || length(e) != 1) NULL else e[[1]]
}

fun_name <- function(e) {
  # the name of the function a call calls: f(), pkg::f(), pkg:::f(); NA otherwise
  f <- e[[1]]
  if (is.name(f)) return(as.character(f))
  if (is.call(f) && length(f) == 3 && as.character(f[[1]]) %in% c("::", ":::")) return(as.character(f[[3]]))
  NA_character_
}

classify <- function(e) {
  if (missing(e)) return(list(kind = "missing"))
  if (is.null(e)) return(list(kind = "null"))
  if (is.character(e)) {
    if (length(e) >= 1 && !anyNA(e)) return(list(kind = "literal", values = as.list(e)))
    return(list(kind = "constant", text = deparse_short(e)))
  }
  if (is.name(e)) {
    nm <- as.character(e)
    if (nm == "...") return(list(kind = "dots"))
    if (nm == "") return(list(kind = "missing"))
    return(list(kind = "variable", name = nm))
  }
  if (is.call(e)) {
    fn <- fun_name(e)
    if (!is.na(fn) && fn == "c") {
      parts <- lapply(as.list(e)[-1], function(p) classify(p))
      if (length(parts) && all(vapply(parts, function(p) identical(p$kind, "literal"), logical(1)))) {
        return(list(kind = "literal", values = unlist(lapply(parts, `[[`, "values"), recursive = FALSE)))
      }
      return(list(kind = "c", parts = parts, text = deparse_short(e)))
    }
    if (!is.na(fn) && fn %in% BUILDERS) return(list(kind = "built", fn = fn, text = deparse_short(e)))
    if (!is.na(fn) && fn == "(" && length(e) == 2) return(classify(e[[2]]))
    return(list(kind = "expression", fn = if (is.na(fn)) NULL else fn, text = deparse_short(e)))
  }
  list(kind = "constant", text = deparse_short(e))
}

all_vars <- function(e) if (is.null(e)) character(0) else tryCatch(all.vars(e), error = function(err) character(0))

# whether condition e, taken as true (neg FALSE) or as false (neg TRUE), implies that v's values are not all
# elements of what `v %in% ...` tests: the if branch of !all(v %in% s), !(v %in% s) or !any(v %in% s), the else
# branch of all(v %in% s); through `&&` and `&` in an if branch and `||` and `|` in an else branch
not_member <- function(e, v, neg) {
  if (!is.call(e)) return(FALSE)
  h <- if (is.name(e[[1]])) as.character(e[[1]]) else ""
  if (h == "(" && length(e) == 2) return(not_member(e[[2]], v, neg))
  if (h == "!" && length(e) == 2) return(not_member(e[[2]], v, !neg))
  if (h %in% c("all", "any", "isTRUE") && length(e) >= 2) return(not_member(e[[2]], v, neg))
  if (h == "%in%" && length(e) == 3) return(neg && identical(e[[2]], as.name(v)))
  if (h %in% c("&&", "&") && length(e) == 3) return(!neg && (not_member(e[[2]], v, FALSE) || not_member(e[[3]], v, FALSE)))
  if (h %in% c("||", "|") && length(e) == 3) return(neg && (not_member(e[[2]], v, TRUE) || not_member(e[[3]], v, TRUE)))
  FALSE
}
set_guarded <- function(e, v, branch) not_member(e, v, branch == "else")

# a condition that compares one variable with literals: `a == "x"`, `"x" == a`, `a != "x"`, `a %in% c("x", "y")`,
# possibly negated with ! or parenthesized; list(var, test = "in" or "not in", values), or NULL
cond_test <- function(e) {
  neg <- FALSE
  repeat {
    if (is.call(e) && length(e) == 2 && identical(e[[1]], as.name("("))) { e <- e[[2]]; next }
    if (is.call(e) && length(e) == 2 && identical(e[[1]], as.name("!"))) { e <- e[[2]]; neg <- !neg; next }
    break
  }
  if (!is.call(e) || length(e) != 3 || !is.name(e[[1]])) return(NULL)
  op <- as.character(e[[1]])
  if (!(op %in% c("==", "!=", "%in%"))) return(NULL)
  lhs <- e[[2]]
  rhs <- e[[3]]
  if (op != "%in%" && is.character(lhs) && is.name(rhs)) { tmp <- lhs; lhs <- rhs; rhs <- tmp }
  if (!is.name(lhs)) return(NULL)
  vals <- classify(rhs)
  if (!identical(vals$kind, "literal") || (op != "%in%" && length(vals$values) != 1)) return(NULL)
  isin <- op != "!="
  if (neg) isin <- !isin
  list(var = as.character(lhs), test = if (isin) "in" else "not in", values = vals$values)
}

# the character of source line s at parse-data column col: R counts a tab as reaching the next multiple of 8
col_index <- function(s, col) {
  if (!grepl("\t", s, fixed = TRUE)) return(col)
  ch <- strsplit(s, "", fixed = TRUE)[[1]]
  cur <- 0L
  for (k in seq_along(ch)) {
    cur <- cur + 1L
    if (ch[k] == "\t") cur <- ((cur + 7L) %/% 8L) * 8L
    if (cur >= col) return(k)
  }
  length(ch) + 1L
}

# the `function` expression an assignment's right-hand side defines: `function(...)` itself, or the first
# argument of a call that wraps one (memoise(function(...)), compiler::cmpfun(function(...)))
def_of <- function(rhs) {
  if (!is.call(rhs)) return(NULL)
  if (identical(rhs[[1]], as.name("function"))) return(list(def = rhs, wrapper = NULL))
  if (length(rhs) >= 2 && is.call(rhs[[2]]) && identical(rhs[[2]][[1]], as.name("function"))) {
    return(list(def = rhs[[2]], wrapper = fun_name(rhs)))
  }
  NULL
}

files <- sort(list.files(file.path(clone, "R"), pattern = "\\.[Rr]$", full.names = FALSE))

# ---- pass 1: the top-level function definitions of every file ----
parsed <- list()
parse_errors <- list()
fdefs <- list()
for (f in files) {
  path <- file.path(clone, "R", f)
  ex <- tryCatch(parse(path, keep.source = TRUE, encoding = "UTF-8"), error = function(e) e)
  if (inherits(ex, "error")) {
    msg <- gsub(path, paste0("R/", f), conditionMessage(ex), fixed = TRUE)
    parse_errors[[length(parse_errors) + 1]] <- list(file = paste0("R/", f), error = short(msg))
    next
  }
  parsed[[f]] <- ex
  srcs <- attr(ex, "srcref")
  for (i in seq_along(ex)) {
    e <- ex[[i]]
    if (!(is.call(e) && length(e) == 3 && as.character(e[[1]]) %in% c("<-", "=", "<<-") &&
          (is.name(e[[2]]) || is.character(e[[2]])))) next
    d <- def_of(e[[3]])
    if (is.null(d)) next
    sr <- as.integer(srcs[[i]])        # first line, first byte, last line, last byte, first column, last column
    fdefs[[length(fdefs) + 1]] <- list(name = as.character(e[[2]]), file = paste0("R/", f), line = sr[1],
                                       col = sr[5], line_end = sr[3], col_end = sr[6], def = d$def,
                                       wrapper = d$wrapper)
  }
}
fnames <- vapply(fdefs, `[[`, "", "name")
pkg_functions <- unique(fnames)

closures <- list()
for (d in fdefs) {
  if (is.null(closures[[d$name]])) {
    closures[[d$name]] <- tryCatch(eval(call("function", d$def[[2]], quote(NULL)), baseenv()),
                                   error = function(e) NULL)
  }
}

formals_of <- function(def) {
  fm <- def[[2]]
  if (is.null(fm)) return(list())
  lapply(names(fm), function(n) {
    list(name = n, default = if (identical(fm[[n]], quote(expr = ))) NULL else classify(fm[[n]]))
  })
}
formal_names <- lapply(fdefs, function(d) names(d$def[[2]]))
names(formal_names) <- fnames

match_args <- function(fun, cl) {
  if (is.null(fun)) return(list(args = NULL, error = "no definition to match against"))
  # a call that passes its own `...` on (f(x, ...)) is matched without it, and says so
  dots <- vapply(as.list(cl)[-1], function(a) identical(a, as.name("...")), logical(1))
  passes_dots <- any(dots)
  if (passes_dots) cl <- cl[c(TRUE, !dots)]
  mc <- tryCatch(match.call(fun, cl, expand.dots = FALSE), error = function(e) e)
  if (inherits(mc, "error")) return(list(args = NULL, error = short(conditionMessage(mc)), passes_dots = passes_dots))
  a <- as.list(mc)[-1]
  res <- list()
  for (n in names(a)) {
    if (n == "...") {
      items <- lapply(seq_along(a[[n]]), function(k) {
        item <- classify(a[[n]][[k]])
        nm <- names(a[[n]])[k]
        if (!is.null(nm) && !is.na(nm) && nzchar(nm)) item$argname <- nm
        item
      })
      res[["..."]] <- list(kind = "dots_list", items = items)
    } else {
      res[[n]] <- classify(a[[n]])
    }
  }
  list(args = if (length(res)) res else structure(list(), names = character(0)), error = NULL, passes_dots = passes_dots)
}

# ---- pass 2: each file's parse data ----
gdx_calls <- list()
calls <- list()
assigns <- list()
run_folder <- list()
readers <- list()
opaque <- list()
dispatch <- list()        # get(x, mode = "function"), match.fun(x), do.call(x, ...)
scopes <- list()          # the functions defined inside a top-level function

for (f in names(parsed)) {
  rel <- paste0("R/", f)
  ex <- parsed[[f]]
  pd <- utils::getParseData(ex, includeText = NA)
  if (is.null(pd) || !nrow(pd)) next
  pd <- pd[order(pd$line1, pd$col1, -pd$line2, -pd$col2), ]
  ids <- pd$id
  at <- integer(max(ids))
  at[ids] <- seq_along(ids)
  PAR <- pd$parent
  TOK <- pd$token
  TXT <- pd$text
  L1 <- pd$line1
  C1 <- pd$col1
  L2 <- pd$line2
  C2 <- pd$col2
  lines <- getSrcLines(attr(pd, "srcfile"), 1L, max(L2))
  che <- list2env(split(ids, PAR))
  mine <- which(vapply(fdefs, function(d) d$file == rel, logical(1)))
  fs <- vapply(fdefs[mine], function(d) d$line * 1e5 + d$col, 0)
  fe <- vapply(fdefs[mine], function(d) d$line_end * 1e5 + d$col_end, 0)
  owner <- function(i) {                       # the top-level function a parse-data row lies in
    k <- L1[i] * 1e5 + C1[i]
    hit <- which(fs <= k & fe >= k)
    if (length(hit)) fdefs[[mine[hit[1]]]]$name else NA_character_
  }
  up <- function(id) { if (id <= 0) return(0L); p <- PAR[at[id]]; if (p < 0) 0L else p }
  kids <- function(id) { k <- che[[as.character(id)]]; if (is.null(k)) integer(0) else k }
  text_of <- function(id) {                    # the source text of a parse-data row; columns count tabs as R does
    i <- at[id]
    l <- lines[L1[i]:L2[i]]
    n <- length(l)
    l[n] <- substr(l[n], 1, col_index(l[n], C2[i]))
    l[1] <- substr(l[1], col_index(l[1], C1[i]), 1000000L)
    paste(l, collapse = "\n")
  }
  reparse <- function(id) reparse_text(text_of(id))
  callee_of <- function(id) {                  # the function a call expression (an id) calls, or NA
    k <- kids(id)
    if (!length(k)) return(NA_character_)
    if (TOK[at[k[1]]] == "expr") {
      t <- kids(k[1])
      hit <- t[TOK[at[t]] == "SYMBOL_FUNCTION_CALL"]
      if (length(hit)) return(TXT[at[hit[1]]])
    }
    if (TOK[at[k[1]]] == "'('") return("(")
    NA_character_
  }
  pos <- function(i) list(line = L1[i], col = C1[i])
  # the if/else branches an expression (an id) sits in, innermost first, up to the function it lies in: each with
  # the condition's text and line, the branch ("if" or "else") and, when the condition compares a variable with
  # literals, that test (cond_test); an expression in a condition is in no branch of that if. switch(), &&, ||,
  # tryCatch() and loops are not tracked.
  conds_raw <- function(id) {
    out <- list()
    node <- id
    repeat {
      p <- up(node)
      if (p == 0) break
      pk <- kids(p)
      tk <- TOK[at[pk]]
      if (any(tk %in% c("FUNCTION", "'\\\\'"))) break
      if ("IF" %in% tk) {
        ex <- pk[tk %in% c("expr", "equal_assign", "expr_or_assign_or_help")]
        if (length(ex) >= 2 && node != ex[1]) {
          out[[length(out) + 1]] <- list(condition = short(text_of(ex[1])), line = L1[at[ex[1]]],
                                         branch = if (node == ex[2]) "if" else "else", id = ex[1],
                                         test = cond_test(reparse(ex[1])))
        }
      }
      node <- p
    }
    out
  }
  conds_of <- function(id) lapply(conds_raw(id), function(cd) cd[c("condition", "line", "branch", "test")])
  is_assign <- function(aid) any(TOK[at[kids(aid)]] %in% ASSIGN_TOKENS)
  sides <- function(i) {                       # (lhs id, rhs id) of the assignment whose operator is row i
    aid <- up(ids[i])
    ak <- kids(aid)
    ek <- ak[TOK[at[ak]] %in% c("expr", "equal_assign", "expr_or_assign_or_help")]
    if (length(ek) != 2) return(NULL)
    if (TOK[i] == "RIGHT_ASSIGN") c(ek[2], ek[1]) else ek
  }

  # ---- functions defined inside top-level functions (local helpers such as tmpCost in costs()) ----
  ldefs <- list()
  for (i in which(TOK %in% ASSIGN_TOKENS)) {
    aid <- up(ids[i])
    if (aid == 0 || up(aid) == 0) next          # a top-level assignment: pass 1 has it
    fn <- owner(at[aid])
    if (is.na(fn)) next
    sd <- sides(i)
    if (is.null(sd)) next
    lk <- kids(sd[1])
    if (!(length(lk) == 1 && TOK[at[lk]] %in% c("SYMBOL", "STR_CONST"))) next
    rtxt <- text_of(sd[2])
    if (!grepl("^(function\\s*\\(|[A-Za-z.:]+\\(\\s*function\\s*\\()", rtxt)) next
    d <- def_of(reparse_text(rtxt))
    if (is.null(d)) next
    ri <- at[sd[2]]
    ldefs[[length(ldefs) + 1]] <- list(owner = fn, name = gsub("^[\"'`]|[\"'`]$", "", TXT[at[lk]]),
                                       k1 = L1[ri] * 1e5 + C1[ri], k2 = L2[ri] * 1e5 + C2[ri], line = L1[ri],
                                       def = d$def)
  }
  for (j in seq_along(ldefs)) {                 # qualified names: owner/outer/inner
    d <- ldefs[[j]]
    outer <- Filter(function(o) o$owner == d$owner && o$k1 < d$k1 && o$k2 >= d$k2, ldefs)
    outer <- outer[order(vapply(outer, `[[`, 0, "k1"))]
    ldefs[[j]]$qname <- paste(c(d$owner, vapply(outer, `[[`, "", "name"), d$name), collapse = "/")
    ldefs[[j]]$closure <- tryCatch(eval(call("function", d$def[[2]], quote(NULL)), baseenv()), error = function(e) NULL)
    scopes[[length(scopes) + 1]] <- list(scope = ldefs[[j]]$qname, owner = d$owner, name = d$name, file = rel,
                                         line = d$line, formals = formals_of(d$def))
  }
  lk1 <- vapply(ldefs, `[[`, 0, "k1")
  lk2 <- vapply(ldefs, `[[`, 0, "k2")
  scope_of <- function(i) {                     # the innermost function a parse-data row lies in
    fn <- owner(i)
    if (is.na(fn) || !length(ldefs)) return(fn)
    k <- L1[i] * 1e5 + C1[i]
    hit <- which(lk1 <= k & lk2 >= k)
    if (!length(hit)) return(fn)
    ldefs[[hit[which.max(lk1[hit])]]]$qname
  }
  local_def <- function(name, fn) {             # the local function of this name in fn, or NULL
    for (d in ldefs) if (d$owner == fn && d$name == name) return(d)
    NULL
  }
  local_names <- unique(vapply(ldefs, `[[`, "", "name"))

  # ---- calls by name ----
  for (i in which(TOK == "SYMBOL_FUNCTION_CALL" & TXT %in% c(READ_GDX, pkg_functions, "dirname", READERS, local_names,
                                                           DISPATCHERS))) {
    name <- TXT[i]
    sib <- kids(up(ids[i]))
    pk <- sib[TOK[at[sib]] == "SYMBOL_PACKAGE"]
    pkg <- if (length(pk)) TXT[at[pk[1]]] else NA_character_
    cid <- up(up(ids[i]))
    if (cid == 0) next
    ci <- at[cid]
    fn <- owner(ci)
    sc <- scope_of(ci)
    ld <- if (is.na(pkg) && !is.na(fn)) local_def(name, fn) else NULL
    if (!is.null(ld)) {
      cl <- reparse(cid)
      m <- if (is.null(cl)) list(args = NULL, error = "the call could not be read back") else match_args(ld$closure, cl)
      calls[[length(calls) + 1]] <- c(list(fn = fn, scope = sc, to = ld$qname, local = TRUE, file = rel, via = "call",
                                           args = m$args, match_error = m$error, passes_dots = isTRUE(m$passes_dots),
                                           conditions = conds_of(cid)), pos(ci))
      next
    }
    if (name == READ_GDX && (is.na(pkg) || pkg %in% c("gdx2", "gdx"))) {
      cl <- reparse(cid)
      if (is.null(cl) || !is.call(cl)) {
        opaque[[length(opaque) + 1]] <- c(list(fn = fn, file = rel, what = "a readGDX call this tool could not read back"), pos(ci))
        next
      }
      a <- as.list(cl)[-1]
      nms <- names(a)
      if (is.null(nms)) nms <- rep("", length(a))
      gi <- which(nms == "gdx")
      if (!length(gi)) gi <- which(nms == "")[1]
      gdx_arg <- if (length(gi) && !is.na(gi)) deparse_short(a[[gi]]) else NA_character_
      sym_args <- list()
      opts <- list()
      for (j in seq_along(a)) {
        if (length(gi) && !is.na(gi) && j == gi) next
        if (nms[j] %in% READ_GDX_OPTIONS) {
          opts[[nms[j]]] <- deparse_short(a[[j]])
        } else {
          item <- if (identical(a[[j]], quote(expr = ))) list(kind = "missing") else classify(a[[j]])
          if (nzchar(nms[j])) item$argname <- nms[j]
          sym_args[[length(sym_args) + 1]] <- item
        }
      }
      cr <- conds_raw(cid)
      guard <- NULL                            # v <- readGDX(gdx, v) in a branch that runs when v is not in a set
      pa <- up(cid)                            # past try(), suppressWarnings() and the like to the assignment
      while (pa != 0 && !is_assign(pa) && isTRUE(callee_of(pa) %in% WRAPPERS)) pa <- up(pa)
      if (pa != 0 && is_assign(pa)) {
        ae <- reparse(pa)
        if (!is.null(ae) && is.call(ae) && length(ae) == 3 && is.name(ae[[2]])) {
          v <- as.character(ae[[2]])
          if (any(vapply(sym_args, function(s) identical(s$kind, "variable") && identical(s$name, v), logical(1)))) {
            for (cd in cr) {
              ce <- reparse(cd$id)
              if (!is.null(ce) && set_guarded(ce, v, cd$branch)) {
                guard <- list(var = v, condition = cd$condition, line = cd$line, branch = cd$branch)
                break
              }
            }
          }
        }
      }
      gdx_calls[[length(gdx_calls) + 1]] <- c(list(fn = fn, scope = sc, file = rel, gdx_arg = gdx_arg, args = sym_args,
                                                   options = if (length(opts)) opts else structure(list(), names = character(0)),
                                                   conditions = lapply(cr, function(cd) cd[c("condition", "line", "branch", "test")]),
                                                   set_guard = guard),
                                              pos(ci))
    } else if (name %in% pkg_functions && (is.na(pkg) || pkg == "magpie4")) {
      if (is.na(fn)) next
      cl <- reparse(cid)
      m <- if (is.null(cl)) list(args = NULL, error = "the call could not be read back") else match_args(closures[[name]], cl)
      calls[[length(calls) + 1]] <- c(list(fn = fn, scope = sc, to = name, local = FALSE, file = rel, via = "call",
                                           args = m$args, match_error = m$error, passes_dots = isTRUE(m$passes_dots),
                                           conditions = conds_of(cid)), pos(ci))
    } else if (name %in% DISPATCHERS && (is.na(pkg) || pkg == "base") && !is.na(fn)) {
      cl <- reparse(cid)
      mc <- if (is.null(cl) || !is.call(cl)) NULL else tryCatch(match.call(get(name, baseenv()), cl), error = function(e) NULL)
      first <- if (is.null(mc)) NULL else switch(name, get = mc$x, match.fun = mc$FUN, do.call = mc$what)
      by_name <- name != "get" || identical(mc$mode, "function")   # get() of a function, not of any object
      if (is.null(mc)) {
        dispatch[[length(dispatch) + 1]] <- c(list(fn = fn, scope = sc, file = rel, how = name, arg = list(kind = "expression",
                                              text = short(text_of(cid))), conditions = conds_of(cid)), pos(ci))
      } else if (!is.null(first) && by_name) {
        item <- classify(first)
        # do.call(f, ...) with f a function of this package is a call by value (below)
        if (!(name == "do.call" && identical(item$kind, "variable") && item$name %in% c(pkg_functions, local_names))) {
          dispatch[[length(dispatch) + 1]] <- c(list(fn = fn, scope = sc, file = rel, how = name, arg = item,
                                                     conditions = conds_of(cid)), pos(ci))
        }
      }
    }
    if (name == "dirname" && is.na(pkg)) {
      cl <- reparse(cid)
      v <- all_vars(cl)
      fv <- if (!is.na(fn)) formal_names[[fn]] else character(0)
      if (!(any(grepl("gdx", v, ignore.case = TRUE)) || (length(fv) && fv[1] %in% v))) next
      top <- cid                               # the outermost path builder around it, then who takes the path
      repeat {
        p <- up(top)
        if (p == 0 || TOK[at[p]] != "expr") break
        cal <- callee_of(p)
        if (is.na(cal) || !(cal %in% PATH_BUILDERS)) break
        top <- p
      }
      cons <- up(top)
      consumer <- list(kind = "other")
      if (cons != 0) {
        cal <- callee_of(cons)
        ck <- kids(cons)
        if (!is.na(cal) && cal %in% READERS) {
          consumer <- list(kind = "reader", name = cal)
        } else if (any(TOK[at[ck]] %in% ASSIGN_TOKENS)) {
          ae <- reparse(cons)
          if (!is.null(ae) && is.call(ae) && length(ae) == 3 && is.name(ae[[2]])) {
            consumer <- list(kind = "assign", name = as.character(ae[[2]]))
          }
        }
      }
      ti <- at[top]
      inside <- which(TOK == "STR_CONST" & (L1 > L1[ti] | (L1 == L1[ti] & C1 >= C1[ti])) &
                        (L2 < L2[ti] | (L2 == L2[ti] & C2 <= C2[ti])))
      lits <- vapply(TXT[inside], function(s) {
        v <- reparse_text(s)
        if (is.character(v)) v else s
      }, "", USE.NAMES = FALSE)
      run_folder[[length(run_folder) + 1]] <- c(list(fn = fn, file = rel, path = short(text_of(top)),
                                                     literals = as.list(lits), consumer = consumer), pos(ci))
    }
    if (name %in% READERS && !is.na(fn)) {
      txt <- text_of(cid)
      readers[[length(readers) + 1]] <- c(list(fn = fn, file = rel, reader = name, text = short(txt),
                                               vars = all_vars(reparse_text(txt)),
                                               dirname = grepl("dirname", txt, fixed = TRUE)), pos(ci))
    }
  }

  # ---- package functions (and readGDX) passed as values to lapply() and the like ----
  for (i in which(TOK == "SYMBOL" & TXT %in% c(pkg_functions, READ_GDX, local_names))) {
    cid <- up(up(ids[i]))
    if (cid == 0) next
    cal <- callee_of(cid)
    if (is.na(cal) || !(cal %in% HOFS)) next
    fn <- owner(i)
    ld <- if (!is.na(fn)) local_def(TXT[i], fn) else NULL
    if (!is.null(ld)) {
      calls[[length(calls) + 1]] <- c(list(fn = fn, scope = scope_of(i), to = ld$qname, local = TRUE, file = rel,
                                           via = "value", args = NULL, match_error = paste0("passed as a value to ", cal, "()"),
                                           passes_dots = FALSE, conditions = conds_of(ids[i])), pos(i))
    } else if (TXT[i] == READ_GDX) {
      opaque[[length(opaque) + 1]] <- c(list(fn = fn, file = rel, what = paste0("readGDX passed as a value to ", cal, "()")), pos(i))
    } else if (!is.na(fn)) {
      calls[[length(calls) + 1]] <- c(list(fn = fn, scope = scope_of(i), to = TXT[i], local = FALSE, file = rel,
                                           via = "value", args = NULL, match_error = paste0("passed as a value to ", cal, "()"),
                                           passes_dots = FALSE, conditions = conds_of(ids[i])), pos(i))
    }
  }

  # ---- calls written in strings (tryList("reportX(gdx)")); readGDX named in a string ----
  for (i in which(TOK == "STR_CONST" & (grepl("(", TXT, fixed = TRUE) | grepl("readGDX", TXT, fixed = TRUE)))) {
    s <- reparse_text(TXT[i])
    if (!is.character(s) || length(s) != 1) next
    fn <- owner(i)
    if (s == READ_GDX) {
      opaque[[length(opaque) + 1]] <- c(list(fn = fn, file = rel, what = "readGDX named in a string"), pos(i))
      next
    }
    if (is.na(fn)) next
    e <- reparse_text(s)
    if (is.null(e) || !is.call(e)) next
    nm <- fun_name(e)
    if (is.na(nm)) next
    if (nm == READ_GDX) {
      opaque[[length(opaque) + 1]] <- c(list(fn = fn, file = rel, what = "a readGDX call written in a string"), pos(i))
      next
    }
    if (!(nm %in% pkg_functions)) next
    m <- match_args(closures[[nm]], e)
    calls[[length(calls) + 1]] <- c(list(fn = fn, scope = scope_of(i), to = nm, local = FALSE, file = rel, via = "string",
                                         args = m$args, match_error = m$error, passes_dots = isTRUE(m$passes_dots),
                                         conditions = conds_of(ids[i])), pos(i))
  }

  # ---- assignments to variables, and for-loop variables (filtered below) ----
  for (i in which(TOK %in% ASSIGN_TOKENS)) {
    aid <- up(ids[i])
    if (aid == 0 || up(aid) == 0) next
    ai <- at[aid]
    fn <- owner(ai)
    if (is.na(fn)) next
    sd <- sides(i)
    if (is.null(sd)) next
    lhs <- sd[1]
    rhs <- sd[2]
    lk <- kids(lhs)
    if (length(lk) == 1 && TOK[at[lk]] %in% c("SYMBOL", "STR_CONST")) {
      var <- gsub("^[\"'`]|[\"'`]$", "", TXT[at[lk]])
      modify <- FALSE
    } else {
      # x[i] <- v, x$a <- v, names(x) <- v: x changes, to something this tool does not follow
      v <- all_vars(reparse(lhs))
      if (!length(v)) next
      var <- v[1]
      modify <- TRUE
    }
    rtxt <- text_of(rhs)
    re <- reparse_text(rtxt)
    is_fun <- !modify && (grepl("^function\\s*\\(", rtxt) || (!is.null(re) && !is.null(def_of(re))))
    value <- if (modify) list(kind = "expression", text = short(text_of(aid)))
             else if (is_fun) list(kind = "function")
             else if (identical(trimws(rtxt), "NULL")) list(kind = "null")   # reparse gives NULL for it, as for a failure
             else if (is.null(re)) list(kind = "expression", text = short(rtxt))
             else classify(re)
    assigns[[length(assigns) + 1]] <- list(fn = fn, scope = scope_of(ai), file = rel, var = var, line = L1[ai], col = C1[ai],
                                           line_end = L2[ai], col_end = C2[ai], value = value,
                                           rhs_vars = if (is_fun) character(0) else all_vars(re),
                                           dirname = grepl("dirname", rtxt, fixed = TRUE), loop = FALSE)
  }
  for (i in which(TOK == "forcond")) {
    fk <- kids(ids[i])
    sv <- fk[TOK[at[fk]] == "SYMBOL"]
    se <- fk[TOK[at[fk]] == "expr"]
    if (length(sv) != 1 || length(se) != 1) next
    fn <- owner(i)
    if (is.na(fn)) next
    stxt <- text_of(se)
    sq <- reparse_text(stxt)
    assigns[[length(assigns) + 1]] <- list(fn = fn, scope = scope_of(i), file = rel, var = TXT[at[sv]], line = L1[i], col = C1[i],
                                           line_end = L2[i], col_end = C2[i],
                                           value = if (is.null(sq)) list(kind = "expression", text = short(stxt)) else classify(sq),
                                           rhs_vars = all_vars(sq), dirname = grepl("dirname", stxt, fixed = TRUE),
                                           loop = TRUE)
  }
}

# ---- which file reads are traced to the run folder: dirname() of the GDX in the call itself, or a variable
# assigned (directly or through other variables) from it ----
taint <- list()
for (r in run_folder) if (identical(r$consumer$kind, "assign")) taint[[r$fn]] <- unique(c(taint[[r$fn]], r$consumer$name))
repeat {
  grew <- FALSE
  for (a in assigns) {
    t <- taint[[a$fn]]
    if (!is.null(t) && !(a$var %in% t) && any(a$rhs_vars %in% t)) {
      taint[[a$fn]] <- c(t, a$var)
      grew <- TRUE
    }
  }
  if (!grew) break
}
for (k in seq_along(readers)) {
  r <- readers[[k]]
  via <- intersect(r$vars, taint[[r$fn]])
  readers[[k]]$source <- if (r$dirname) "run folder" else if (length(via)) "run folder" else "not traced"
  readers[[k]]$via_variable <- if (!r$dirname && length(via)) via[1] else NULL
  readers[[k]]$vars <- NULL
}

# ---- keep the assignments of the variables that are passed as symbol names or call arguments ----
wanted <- list()
want <- function(fn, item) {
  if (is.null(item) || is.null(fn) || is.na(fn)) return(invisible())
  if (identical(item$kind, "variable")) wanted[[fn]] <<- unique(c(wanted[[fn]], item$name))
  if (identical(item$kind, "c")) for (p in item$parts) want(fn, p)
  if (identical(item$kind, "dots_list")) for (p in item$items) want(fn, p)
}
for (g in gdx_calls) for (a in g$args) want(g$fn, a)
for (cl in calls) for (a in cl$args) want(cl$fn, a)       # by top-level function: a lookup climbs the scopes
for (d in dispatch) want(d$fn, d$arg)
assignments <- Filter(function(a) a$var %in% wanted[[a$fn]], assigns)
for (k in seq_along(assignments)) assignments[[k]]$rhs_vars <- NULL

functions_out <- lapply(fdefs, function(d) {
  list(name = d$name, file = d$file, line = d$line, line_end = d$line_end, wrapper = d$wrapper,
       formals = formals_of(d$def))
})

# ---- NAMESPACE and DESCRIPTION ----
exports <- character(0)
patterns <- character(0)
ns_path <- file.path(clone, "NAMESPACE")
if (file.exists(ns_path)) {
  ns <- tryCatch(parse(ns_path, keep.source = FALSE), error = function(e) NULL)
  for (e in ns) {
    if (!is.call(e)) next
    h <- as.character(e[[1]])
    vals <- vapply(as.list(e)[-1], function(x) as.character(x)[1], "")
    if (h == "export") exports <- c(exports, vals)
    if (h == "exportPattern") patterns <- c(patterns, vals)
  }
}
version <- NA_character_
desc <- file.path(clone, "DESCRIPTION")
if (file.exists(desc)) {
  d <- tryCatch(read.dcf(desc, fields = c("Package", "Version")), error = function(e) NULL)
  if (!is.null(d)) version <- unname(d[1, "Version"])
}

raw <- list(r_version = paste(R.version$major, R.version$minor, sep = "."), files = as.list(paste0("R/", files)),
            parse_errors = parse_errors, functions = functions_out, local_functions = scopes, gdx_calls = gdx_calls, calls = calls,
            assignments = assignments, run_folder = run_folder, readers = readers, opaque = opaque, dispatch = dispatch,
            namespace = list(exports = as.list(sort(unique(exports))), patterns = as.list(patterns)),
            version = version)
writeLines(toJSON(raw, auto_unbox = TRUE, null = "null", na = "null", digits = NA), out_file, useBytes = TRUE)
