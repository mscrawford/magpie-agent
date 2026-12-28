#!/usr/bin/env python3
"""gdx_readers.py - the analysis half of the magpie4 index: index/magpie4/gdx_readers.json and its .md view.

status.py builds the product: it runs extract.R (R's own parser over the magpie4 clone) and hands the raw
facts to build() here. By hand, from the agent folder (start R outside the model folder):

    Rscript --vanilla gen/magpie4_index/extract.R --clone .cache/sources/magpie4 --out <tmp>/raw.json
    python3 magpie-agent/gen/magpie4_index/gdx_readers.py --raw <tmp>/raw.json --out <dir>

The product maps
  symbols           each GDX symbol name to the readGDX calls that read it: the function, file:line in the
                    clone, the names the call is given together (fallbacks) and the ones it is given instead
                    (alternatives), its format, react and select arguments, the if/else branches it sits in, whether
                    the name may be a set element (a `v %in%` guard), whether a branch it sits in cannot run with
                    the value that names it (infeasible), and, for a name not written in the call itself, how it
                    was found (`via`)
  functions         each function to the symbols it reads (directly, and at its calls to helpers that take the
                    name as an argument), the package functions it calls (by name, in a string such as
                    tryList("reportX(gdx)"), passed to lapply() and the like, or by a name passed for an argument
                    the callee calls through get(), match.fun() or do.call()), whether it is a report function and
                    whether NAMESPACE exports it, and the symbols it reaches through those calls
  unresolved        every symbol argument whose name this tool could not find, and every call by a name it could
                    not read, with the reason, counted
  not_names         the arguments a callee calls by name when they hold a string, given an object instead (a
                    magpie object, a call's value): no call by name is made there, so they are not unresolved
  run_folder_reads  files read from the run folder past the GDX: dirname() of the GDX path, and file readers
A name is resolved only from literals: a string or c() of strings in the call; a variable whose every
assignment above the call in the same function is such a literal (a for loop over one counts); an argument's
literal default; or the literal a caller in magpie4 passes for that argument (followed through callers that pass
their own argument on). Anything else is unresolved. Flow is not tracked beyond "above the call", and a
variable with any other assignment above the call is unresolved, with its literal candidates listed. The
fields are explained in the product's how_to_read.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

GENERATOR_VERSION = "3"
PRODUCT = "gdx_readers.json"
VIEW = "gdx_readers.md"
REPORT_NAME = re.compile(r"^report[A-Z0-9_]")
OPTIONAL_REACT = {'"silent"', '"quiet"', "'silent'", "'quiet'"}
FIRST_FOUND = {'"first_found"', "'first_found'", '"f"', "'f'"}     # gdx2 takes "f" for "first_found"
GDX2_VERSION = "0.6.0"                           # the gdx2 whose readGDX the optional rule is read from
NOT_A_NAME = "not a name (an object)"
# calls whose value can be a string: an argument given one of them is not classified as an object
MAY_BE_STRING = {"ifelse", "if", "switch", "as.character", "identity", "names", "{"}
CITE = "magpie4/"
DISPATCH = "dispatch by name"
GETREPORT = re.compile(r"^getReport")


def _key(line: int, col: int) -> int:
    return int(line) * 100000 + int(col)


def _lit(v) -> str:
    return str(v)


class Analysis:
    """Scopes: a top-level function is a scope named by itself; a function defined inside one is a scope
    `owner/name` (`owner/outer/name` when nested). A variable is looked up in its scope and then in the
    enclosing ones.

    A resolved name is a dict: name, via, default_of, gid (the value it came from: "call" for a name written in the
    call, else one assignment, one for-loop element or one argument default), line (that value's line), arg (the
    position of the call's argument it came from), and the flags maybe (reached through a set guard), passed_as
    (the named argument it was passed as) and infeasible (a branch on the path cannot run with this value).

    A test is (condition, variable): a condition of a branch the read sits in, and the variable that holds the
    value being resolved in the scope of that condition. A condition that compares that variable with literals
    (extract.R's `test`) decides whether the branch can run with the value."""

    def __init__(self, raw: dict):
        self.raw = raw
        self.defs: dict[str, dict] = {}
        self.duplicates: list[str] = []
        for f in raw.get("functions") or []:
            if f["name"] in self.defs:
                self.duplicates.append(f["name"])
                continue
            self.defs[f["name"]] = f
        self.formals = {n: {fm["name"]: fm.get("default") for fm in (d.get("formals") or [])} for n, d in self.defs.items()}
        self.locals: dict[str, dict] = {}
        for sc in raw.get("local_functions") or []:
            self.locals.setdefault(sc["scope"], sc)
            self.formals.setdefault(sc["scope"], {fm["name"]: fm.get("default") for fm in (sc.get("formals") or [])})
        self.assigns: dict[tuple[str, str], list[dict]] = {}
        for x in raw.get("assignments") or []:
            self.assigns.setdefault((x.get("scope") or x["fn"], x["var"]), []).append(x)
        self.edges = [c for c in raw.get("calls") or [] if not c.get("local")]      # between package functions
        self.local_calls = [c for c in raw.get("calls") or [] if c.get("local")]
        self.incoming: dict[str, list[dict]] = {}
        for e in raw.get("calls") or []:
            self.incoming.setdefault(e["to"], []).append(e)
        self.reads: list[dict] = []
        self.unresolved: list[dict] = []
        self.not_names: list[dict] = []

    @staticmethod
    def chain(scope: str) -> list[str]:
        """The scope and the ones that enclose it, innermost first: a/b/c, a/b, a."""
        parts = scope.split("/")
        return ["/".join(parts[:k]) for k in range(len(parts), 0, -1)]

    def label(self, scope: str) -> str:
        if "/" not in scope:
            return f"{scope}()"
        owner, name = scope.split("/", 1)[0], scope.rsplit("/", 1)[1]
        return f"local function {name}() in {owner}()"

    def def_line(self, scope: str):
        return (self.defs.get(scope) or self.locals.get(scope) or {}).get("line")

    # ---- resolving one argument to names ----
    def resolve(self, scope: str | None, item: dict, at: int):
        """([resolved name], [(category, reason)], [(scope, forwarded argument)]) for one argument at position `at`
        (a _key) in `scope`."""
        kind = item.get("kind")
        if kind == "literal":
            return [{"name": _lit(v), "via": None, "default_of": None, "gid": "call", "line": None}
                    for v in item.get("values") or []], [], []
        if kind == "c":
            names, bad, fwd = [], [], []
            for p in item.get("parts") or []:
                n, b, f = self.resolve(scope, p, at)
                names += n
                bad += b
                fwd += f
            return names, bad, fwd
        if scope is None:
            return [], [("expression", "a call outside any function")], []
        if kind == "variable":
            v = item["name"]
            for sc in self.chain(scope):
                above = [x for x in self.assigns.get((sc, v), []) if _key(x["line_end"], x["col_end"]) < at]
                formal = v in self.formals.get(sc, {})
                if not above and not formal:
                    continue
                # an assignment of NULL gives no name; any other expression makes the variable unresolved
                others = [x for x in above if (x.get("value") or {}).get("kind") not in ("literal", "null")]
                if others:
                    cands = sorted({_lit(y) for x in above if x["value"].get("kind") == "literal" for y in x["value"]["values"]})
                    x = others[0]
                    txt = x["value"].get("text") or (f"`{x['value']['name']}`" if x["value"].get("name") else x["value"].get("kind"))
                    return [], [("variable assigned from an expression",
                                 f"variable `{v}` is assigned above the call from an expression (line {x['line']}: {txt})"
                                 + (f"; literal candidates: {', '.join(cands)}" if cands else ""))], []
                names = []
                for x in above:
                    vals = x["value"].get("values") or []
                    if x.get("loop"):              # one element per iteration: each its own value
                        names += [{"name": _lit(y), "via": f"variable `{v}` (the for loop at line {x['line']})",
                                   "default_of": None, "gid": ("loop", x["line"], x["col"], k), "line": x["line"]}
                                  for k, y in enumerate(vals)]
                    else:
                        names += [{"name": _lit(y), "via": f"variable `{v}` (the assignment at line {x['line']})",
                                   "default_of": None, "gid": ("assign", x["line"], x["col"]), "line": x["line"]}
                                  for y in vals]
                fwd = []
                if formal:
                    d = self.formals[sc][v]
                    if isinstance(d, dict) and d.get("kind") == "literal":
                        names += [{"name": _lit(y), "via": f"the default of argument `{v}` of {self.label(sc)}",
                                   "default_of": v if sc == scope.split("/")[0] else None, "gid": ("default", sc, v),
                                   "line": self.def_line(sc)} for y in d["values"]]
                    fwd.append((sc, v))
                return names, [], fwd
            return [], [("variable without a value in the function",
                         f"variable `{v}` has no assignment above the call in {self.label(scope)} and is no argument of it")], []
        if kind == "dots":
            for sc in self.chain(scope):
                if "..." in self.formals.get(sc, {}):
                    return [], [], [(sc, "...")]
            return [], [("expression", "`...` outside a function that takes it")], []
        if kind == "built":
            return [], [("built at run time", f"a name built at run time: {item.get('text')}")], []
        return [], [("expression", f"an expression: {item.get('text') or kind}")], []

    def _unresolved(self, fn, file, line, category, reason, read_at=None):
        rec = {"function": fn, "file": file, "line": line, "category": category, "reason": reason}
        if read_at:
            rec["read_at"] = read_at
        self.unresolved.append(rec)

    def _emit(self, names, fn, file, line, call: dict, via_prefix=None, read_at=None, scope=None, fixed=(),
              conditions=(), maybe=False):
        """One read entry per name. names_in_call: the names the call is given together in one evaluation (those
        written in it, `fixed`, and the names of the one value this name came from); alternatives: the names of
        the other values (other assignments, other for-loop iterations, the default) the same call is given
        instead."""
        opts = call.get("options") or {}
        fmt, react, select = opts.get("format"), opts.get("react"), opts.get("select")
        for n in names:
            # given together: the names written in the call, every value of the call's other arguments, and of
            # this name's own argument the one value it came from; that argument's other values are alternatives
            arg = n.get("arg", 0)
            if n["gid"] == "call":
                own = list(fixed) + [m["name"] for m in names]
                alts = []
            else:
                own = list(fixed) + [m["name"] for m in names
                                     if m["gid"] == "call" or m.get("arg", 0) != arg or m["gid"] == n["gid"]]
                alts = [{"name": m["name"], "line": m["line"], "via": m["via"]} for m in names
                        if m["gid"] != "call" and m.get("arg", 0) == arg and m["gid"] != n["gid"]]
            in_call = list(dict.fromkeys(own))
            # optional: gdx2 returns nothing without a warning or an error: react silent or quiet, or format
            # first_found (gdx2 0.6.0, on a missing name with any other format: warns and returns NULL, or leaves
            # that name out, when react is "warning", its default; stops when react is "error"; wildcards and
            # a type are matched against the GDX first)
            optional = (react in OPTIONAL_REACT) or (fmt in FIRST_FOUND and "type" not in opts
                                                     and not any("*" in x for x in in_call))
            vias = [x for x in (n["via"], via_prefix) if x]
            rec = {"_name": n["name"], "function": fn, "file": file, "line": line, "names_in_call": in_call,
                   "format": fmt, "react": react, "select": select, "optional": optional, "via": "; ".join(vias) or None}
            if alts:
                rec["alternatives"] = alts
            if n.get("passed_as"):
                rec["passed_as"] = n["passed_as"]
            if conditions:
                rec["conditional"] = True
                rec["conditions"] = [{k: v for k, v in c.items() if k != "test"} for c in conditions]
            if maybe or n.get("maybe"):
                rec["maybe_set_members"] = True
            if n.get("infeasible"):
                rec["infeasible"] = n["infeasible"]
            if scope and scope != fn:
                rec["in_local_function"] = scope.split("/", 1)[1]
            others = {k: v for k, v in opts.items() if k not in ("format", "react", "select")}
            if others:
                rec["other_arguments"] = others
            if call.get("gdx_arg") not in (None, "gdx"):
                rec["gdx_argument"] = call.get("gdx_arg")
            if read_at:
                rec["read_at"] = read_at
            if n["default_of"]:
                rec["default_of"] = n["default_of"]
            self.reads.append(rec)

    @staticmethod
    def _conds(e: dict) -> list[dict]:
        return [dict(c, file=e["file"]) for c in e.get("conditions") or []]

    @staticmethod
    def _assigned(names: list[dict]) -> bool:
        """Whether the names came (also) from an assignment or a for loop: the variable changes in the function."""
        return any(isinstance(x["gid"], tuple) and x["gid"][0] in ("assign", "loop") for x in names)

    @staticmethod
    def _mark_infeasible(names: list[dict], tests) -> None:
        """Mark a name infeasible when a test's branch cannot run with the value it came from: a single literal
        (a caller's, or an argument's default) that the condition's comparison rules out."""
        groups: dict = {}
        for x in names:
            g = x["gid"]
            if g == "call" or (isinstance(g, tuple) and g[0] == "default"):
                groups.setdefault(g, []).append(x)
        for xs in groups.values():
            if len(xs) != 1:                       # a vector: a condition on it is not a test of one value
                continue
            x = xs[0]
            for c, var in tests:
                t = c.get("test")
                if not t or t.get("var") != var:
                    continue
                holds = (x["name"] in (t.get("values") or [])) == (t.get("test") == "in")
                if c.get("branch") == "else":
                    holds = not holds
                if not holds:
                    x["infeasible"] = {"argument": var, "value": x["name"], "condition": c["condition"],
                                       "line": c["line"], "branch": c["branch"], "file": c["file"]}
                    break

    def forward(self, scope: str, param: str, call: dict, read_at: dict, chain: list[str], seen: set, fixed=(),
                conditions=(), maybe=False, tests=()):
        """The read at `read_at` takes its name from argument `param` of `scope`: follow every call to it. `tests`:
        the conditions on the path that test the value passed for `param` (see the class docstring)."""
        if (scope, param) in seen:
            return
        seen = seen | {(scope, param)}
        edges = self.incoming.get(scope, [])
        here = f"argument `{param}` of {self.label(scope)}"
        if not edges:
            d = (self.formals.get(scope) or {}).get(param)
            if not (isinstance(d, dict) and d.get("kind") == "literal"):
                where = f" (passed on as {' <- '.join(reversed(chain))})" if chain else ""
                self._unresolved(read_at["function"], read_at["file"], read_at["line"],
                                 "argument without a caller in magpie4",
                                 (f"the name is {here}" if param != "..." else
                                  f"the names come through `...` of {self.label(scope)}")
                                 + f", and nothing in magpie4 calls it{where}")
            return
        for e in edges:
            hop = chain + [f"{here} at {e['file']}:{e['line']}"]
            if e.get("via") == DISPATCH:
                self._unresolved(e["fn"], e["file"], e["line"], "dynamic dispatch",
                                 f"{self.label(scope)} is {e['match_error']}; the arguments it is given there are not "
                                 f"matched, so the value of {here} is unknown", read_at)
                continue
            if e.get("args") is None:
                self._unresolved(e["fn"], e["file"], e["line"], "call not matched",
                                 f"{self.label(scope)} is reached ({e.get('match_error') or 'arguments unknown'}), so "
                                 f"the value of {here} is unknown", read_at)
                continue
            arg = e["args"].get(param)
            if arg is None:
                if e.get("passes_dots") and param != "...":
                    self._unresolved(e["fn"], e["file"], e["line"], "passed through ...",
                                     f"the call passes `...` on, so {here} may come from its caller", read_at)
                continue                            # not passed: the default (resolved at the read) applies
            items = arg.get("items") if arg.get("kind") == "dots_list" else [arg]
            conds = list(conditions) + self._conds(e)
            for it in items or []:
                names, bad, fwd = self.resolve(e.get("scope") or e["fn"], it, _key(e["line"], e["col"]))
                via = "passed as " + " <- ".join(reversed(hop))
                q = it.get("name") if it.get("kind") == "variable" else None
                if q and self._assigned(names):
                    hop_tests = []                  # the variable changes in the caller: no test is safe
                else:
                    hop_tests = list(tests) + ([(c, q) for c in self._conds(e)] if q else [])
                for x in names:
                    x["arg"] = 0
                self._mark_infeasible(names, hop_tests)
                if names:
                    self._emit(names, e["fn"], e["file"], e["line"], call, via_prefix=via, read_at=read_at,
                               scope=e.get("scope"), fixed=fixed, conditions=conds, maybe=maybe)
                for cat, why in bad:
                    self._unresolved(e["fn"], e["file"], e["line"], cat, f"{why}; it is passed as {here}", read_at)
                for sc, p in fwd:
                    self.forward(sc, p, call, read_at, hop, seen, fixed, conds, maybe, hop_tests if q else ())

    # ---- calls by a name held in a value: get(x, mode = "function"), match.fun(x), do.call(x, ...) ----
    def _local_scope(self, scope: str, name: str) -> str | None:
        """The local function `name` that code in `scope` sees, or None."""
        for sc in self.chain(scope):
            if f"{sc}/{name}" in self.locals:
                return f"{sc}/{name}"
        return None

    def _dispatch_edge(self, fn, scope, file, line, col, target, how, conditions=(), passed=False):
        """An edge fn -> target, `how` saying through what it is called by name; `conditions`: the if/else
        branches the call site (file:line) sits in. `passed`: the name is passed to another function that calls
        it by name, which does not see a local function of fn."""
        local = self._local_scope(scope, target) if target not in self.defs else None
        if local and passed:
            ld = self.locals[local]
            self._unresolved(fn, file, line, "dynamic dispatch",
                             f"\"{target}\" names local function {target}() of {self.label(scope)} ({ld['file']}:{ld['line']}), "
                             f"and it is called by name {how}: R looks that name up from another function's "
                             f"environment, which does not hold the local functions of {self.label(scope)}, so the "
                             "call finds no such function unless one of that name is on that environment's search path")
            return
        if local:                                   # get() or do.call() of a local function in the same function
            self.local_calls.append({"fn": fn, "scope": scope, "to": local, "local": True, "file": file, "line": line,
                                     "col": col, "via": DISPATCH, "args": None, "match_error": f"called by name {how}",
                                     "passes_dots": False, "conditions": list(conditions)})
            return
        if target not in self.defs:
            return                                  # a function of another package, or none: not followed
        e = {"fn": fn, "scope": scope, "to": target, "local": False, "file": file, "line": line, "col": col,
             "via": DISPATCH, "args": None, "match_error": f"called by name {how}", "passes_dots": False,
             "conditions": list(conditions)}
        self.edges.append(e)
        self.incoming.setdefault(target, []).append(e)

    @staticmethod
    def _is_object(arg: dict) -> bool:
        """An argument that is a call or an indexing expression whose value cannot be a string (not a bare name)."""
        return arg.get("kind") == "expression" and bool(arg.get("fn")) and arg["fn"] not in MAY_BE_STRING

    def _dispatch_forward(self, scope, param, site, d, chain, seen):
        """`site` (get() at file:line) calls the function named by argument `param` of `scope`: every literal a
        caller passes for it is a call edge from that caller."""
        if (scope, param) in seen:
            return
        seen = seen | {(scope, param)}
        here = f"argument `{param}` of {self.label(scope)}"
        hop = chain + [here]
        what = f"{here}, which {site} calls as a function when it holds a name"
        edges = [e for e in self.incoming.get(scope, []) if e.get("via") != DISPATCH]
        if not edges:
            dflt = (self.formals.get(scope) or {}).get(param)
            if not (isinstance(dflt, dict) and dflt.get("kind") in ("literal", "null", "constant")):
                self._unresolved(d["fn"], d["file"], d["line"], "dynamic dispatch",
                                 f"{what}: nothing in magpie4 calls {self.label(scope)}")
            return
        for e in edges:
            if e.get("args") is None:
                self._unresolved(e["fn"], e["file"], e["line"], "dynamic dispatch",
                                 f"{self.label(scope)} is reached ({e.get('match_error') or 'arguments unknown'}), so "
                                 f"the value of {what} is unknown")
                continue
            arg = e["args"].get(param)
            if arg is None:
                if e.get("passes_dots") and param != "...":
                    self._unresolved(e["fn"], e["file"], e["line"], "dynamic dispatch",
                                     f"the call passes `...` on, so {what} may come from its caller")
                continue                            # not passed: the default (resolved at the dispatch) applies
            if arg.get("kind") in ("null", "constant", "missing"):
                continue                            # NULL or a number: no function is named
            if self._is_object(arg):                # a magpie object, a call's value: no function is named
                self.not_names.append({"function": e["fn"], "file": e["file"], "line": e["line"], "argument": param,
                                       "callee": self.label(scope), "value": arg.get("text"), "category": NOT_A_NAME,
                                       "reason": f"{what}; this call gives it an object (the value of `{arg.get('fn')}`), not a name"})
                continue
            names, bad, fwd = self.resolve(e.get("scope") or e["fn"], arg, _key(e["line"], e["col"]))
            for n in names:
                self._dispatch_edge(e["fn"], e.get("scope") or e["fn"], e["file"], e["line"], e["col"], n["name"],
                                    f"through {' <- '.join(reversed(hop))} ({site})", self._conds(e), passed=True)
            for _cat, why in bad:
                self._unresolved(e["fn"], e["file"], e["line"], "dynamic dispatch",
                                 f"this call passes {what}, a value this tool cannot name ({why})")
            for sc, p in fwd:
                self._dispatch_forward(sc, p, site, d, hop, seen)

    def dispatch(self) -> None:
        for d in self.raw.get("dispatch") or []:
            fn = d.get("fn")
            if fn is None:
                continue
            scope = d.get("scope") or fn
            site = f"{d['how']}() at {d['file']}:{d['line']}"
            item = d.get("arg") or {}
            names, bad, fwd = self.resolve(scope, item, _key(d["line"], d["col"]))
            if item.get("kind") == "variable" and bad and bad[0][0] == "variable without a value in the function":
                if d["how"] == "do.call":
                    continue                        # do.call(rbind, ...): a function of another package, by value
            for n in names:
                self._dispatch_edge(fn, scope, d["file"], d["line"], d["col"], n["name"], f"by {site}", self._conds(d),
                                    passed=d["how"] == "match.fun")
            for _cat, why in bad:
                self._unresolved(fn, d["file"], d["line"], "dynamic dispatch",
                                 f"{site} calls a function by a name this tool cannot read: {why}")
            for sc, p in fwd:
                self._dispatch_forward(sc, p, site, d, [], set())

    def run(self) -> None:
        self.dispatch()                             # first: its edges are calls the name search follows
        for g in self.raw.get("gdx_calls") or []:
            fn = g.get("fn")
            scope = g.get("scope") or fn
            at = _key(g["line"], g["col"])
            read_at = {"function": fn, "file": g["file"], "line": g["line"]}
            if scope and scope != fn:
                read_at["in_local_function"] = scope.split("/", 1)[1]
            guard = (g.get("set_guard") or {}).get("var")
            conds = self._conds(g)
            names, fwds = [], []
            for idx, item in enumerate(g.get("args") or []):
                n, bad, fwd = self.resolve(scope, item, at)
                maybe = bool(guard) and item.get("kind") == "variable" and item.get("name") == guard
                var = item.get("name") if item.get("kind") == "variable" else None
                tests = [(c, var) for c in conds] if var and not self._assigned(n) else []
                self._mark_infeasible(n, tests)
                for x in n:
                    x["maybe"] = maybe
                    x["arg"] = idx
                    if item.get("argname"):
                        x["passed_as"] = item["argname"]
                names += n
                for cat, why in bad:
                    self._unresolved(fn, g["file"], g["line"], cat, why)
                fwds += [(sc, p, maybe, tests) for sc, p in fwd]
            if not (g.get("args") or []):
                self._unresolved(fn, g["file"], g["line"], "expression", "readGDX called without a symbol name")
            if names:
                self._emit(names, fn, g["file"], g["line"], g, scope=scope, conditions=conds)
            fixed = [x["name"] for x in names if x["gid"] == "call"]
            for sc, p, maybe, tests in fwds:
                self.forward(sc, p, g, read_at, [], set(), fixed, conds, maybe, tests)
        for o in self.raw.get("opaque") or []:
            self._unresolved(o.get("fn"), o["file"], o["line"], "readGDX not called by name", o["what"])


def _exported(name: str, ns: dict) -> bool:
    if name in set(ns.get("exports") or []):
        return True
    for pat in ns.get("patterns") or []:
        try:
            if re.search(pat, name):
                return True
        except re.error:
            continue
    return False


def build(raw: dict, source: dict, generator: dict) -> dict:
    """The product from extract.R's raw facts. `source`: the clone (package, version, commit, dirty, content);
    `generator`: version and hash."""
    an = Analysis(raw)
    an.run()
    ns = raw.get("namespace") or {}
    return _assemble(an, raw, ns, source, generator)


def _closure(an: Analysis, out_edges: dict, direct: dict, through: dict, defaults: dict) -> dict[str, set]:
    """What a function reaches through its calls: U(f) = what f reads whatever its arguments (its direct reads and
    the reads resolved at its own calls to helpers) and, for every call f -> h, U(h) plus h's reads resolved from
    the default of an argument that this call does not pass (all of them when the call's arguments are unknown)."""
    uncond = {n: set(direct.get(n, set())) | set(through.get(n, set())) for n in an.defs}
    changed = True
    while changed:
        changed = False
        for f in an.defs:
            acc = set(uncond[f])
            for e in out_edges.get(f, []):
                h = e["to"]
                if h not in an.defs:
                    continue
                acc |= uncond[h]
                passed = set((e.get("args") or {}).keys()) if e.get("args") is not None else None
                for param, syms in (defaults.get(h) or {}).items():
                    if passed is not None and param in passed:
                        continue
                    acc |= syms
            if acc != uncond[f]:
                uncond[f] = acc
                changed = True
    return uncond


def report_functions(an: Analysis, called_by: dict, ns: dict) -> set:
    """report<Topic> functions that are not helpers. A helper is a report<Topic> function that NAMESPACE does not
    export and whose callers are all neither getReport* functions nor report functions (the tryReport() helpers
    reportError(), reportSuccess() and the like); an unexported one that nothing calls stays a report function."""
    rep = {n for n in an.defs if REPORT_NAME.match(n)}
    while True:
        drop = {n for n in rep if not _exported(n, ns) and called_by.get(n)
                and not any(c in rep or GETREPORT.match(c) for c in called_by[n])}
        if not drop:
            return rep
        rep -= drop


def _assemble(an: Analysis, raw: dict, ns: dict, source: dict, generator: dict) -> dict:
    symbols: dict[str, list[dict]] = {}
    # per function, by whether the name may be a set member: direct reads, reads at calls to helpers, and reads
    # resolved from an argument's default
    direct = ({}, {})
    through = ({}, {})
    defaults = ({}, {})
    for r in an.reads:
        sym = r.pop("_name")
        symbols.setdefault(sym, []).append(r)
        fn = r["function"]
        if fn is None or r.get("infeasible"):      # a read in a branch its value cannot take reaches nothing
            continue
        k = 1 if r.get("maybe_set_members") else 0
        if r.get("default_of"):                     # read only when the function's caller does not pass that argument
            defaults[k].setdefault(fn, {}).setdefault(r["default_of"], set()).add(sym)
        elif "read_at" in r:
            through[k].setdefault(fn, set()).add(sym)
        else:
            direct[k].setdefault(fn, set()).add(sym)
    for v in symbols.values():
        v.sort(key=lambda r: (r["function"] or "", r["file"], r["line"]))
    def excluded(r):
        return r.get("maybe_set_members") or r.get("infeasible")
    counted = {s for s, v in symbols.items() if any(not excluded(r) for r in v)}
    unresolved_by_fn: dict[str, int] = {}
    for u in an.unresolved:
        if u["function"]:
            unresolved_by_fn[u["function"]] = unresolved_by_fn.get(u["function"], 0) + 1
    paths = [{"function": p["fn"], "file": p["file"], "line": p["line"], "path": p["path"], "files": p.get("literals") or [],
              "taken_by": p.get("consumer")} for p in raw.get("run_folder") or []]
    readers = [{"function": r["fn"], "file": r["file"], "line": r["line"], "reader": r["reader"], "call": r["text"],
                "source": r["source"], **({"via_variable": r["via_variable"]} if r.get("via_variable") else {})}
               for r in raw.get("readers") or []]
    out_edges: dict[str, list[dict]] = {}
    for e in an.edges:
        out_edges.setdefault(e["fn"], []).append(e)
    uncond = _closure(an, out_edges, direct[0], through[0], defaults[0])
    uncond_maybe = _closure(an, out_edges, direct[1], through[1], defaults[1])
    called_by: dict[str, set] = {}
    for e in an.edges:
        called_by.setdefault(e["to"], set()).add(e["fn"])
    reports = report_functions(an, called_by, ns)
    functions = {}
    for n, d in sorted(an.defs.items()):
        own_defaults = set().union(*(defaults[0].get(n) or {}).values()) if defaults[0].get(n) else set()
        own_maybe = set().union(*(defaults[1].get(n) or {}).values()) if defaults[1].get(n) else set()
        through_calls = uncond[n] | own_defaults
        functions[n] = {
            "file": d["file"], "line": d["line"], "line_end": d["line_end"],
            "report": n in reports, "exported": _exported(n, ns),
            **({"wrapped_by": d["wrapper"]} if d.get("wrapper") else {}),
            "arguments": [fm["name"] for fm in d.get("formals") or []],
            "reads": sorted(direct[0].get(n, set())),
            "reads_by_argument_default": {p: sorted(s) for p, s in sorted((defaults[0].get(n) or {}).items())},
            "reads_at_calls_to_helpers": sorted(through[0].get(n, set())),
            "reads_through_calls": sorted(through_calls),
            "maybe_set_members_through_calls": sorted((uncond_maybe[n] | own_maybe) - through_calls),
            "calls": [{"to": e["to"], "line": e["line"], "via": e["via"],
                       **({"through": e["match_error"]} if e["via"] == DISPATCH else {}),
                       **({"conditional": True} if e.get("conditions") else {})} for e in
                      sorted(out_edges.get(n, []), key=lambda e: (e["line"], e["col"], e["to"], e["via"]))],
            "called_by": sorted(called_by.get(n, set())),
            "unresolved": unresolved_by_fn.get(n, 0),
        }
    cats: dict[str, int] = {}
    for u in an.unresolved:
        cats[u["category"]] = cats.get(u["category"], 0) + 1
    gdx_calls = raw.get("gdx_calls") or []
    entries = [r for v in symbols.values() for r in v]
    counts = {
        "files": len(raw.get("files") or []), "files_not_parsed": len(raw.get("parse_errors") or []),
        "functions": len(an.defs), "report_functions": sum(1 for f in functions.values() if f["report"]),
        "exported_functions": sum(1 for f in functions.values() if f["exported"]),
        "readGDX_calls": len(gdx_calls),
        "symbols": len(counted),
        "names_maybe_set_members": sum(1 for s, v in symbols.items() if s not in counted
                                       and any(r.get("maybe_set_members") and not r.get("infeasible") for r in v)),
        "names_infeasible": sum(1 for s, v in symbols.items() if s not in counted and all(r.get("infeasible") for r in v)),
        "read_entries": len(entries),
        "read_entries_via": {
            "variable": sum(1 for r in entries if (r.get("via") or "").startswith("variable")),
            "argument default": sum(1 for r in entries if r.get("default_of")),
            "caller": sum(1 for r in entries if "read_at" in r)},
        "read_entries_conditional": sum(1 for r in entries if r.get("conditional")),
        "read_entries_maybe_set_members": sum(1 for r in entries if r.get("maybe_set_members")),
        "read_entries_infeasible": sum(1 for r in entries if r.get("infeasible")),
        "read_entries_optional": sum(1 for r in entries if r.get("optional")),
        "read_entries_with_alternatives": sum(1 for r in entries if r.get("alternatives")),
        "unresolved": len(an.unresolved), "unresolved_by_category": dict(sorted(cats.items())),
        "not_names": len(an.not_names),
        "calls": {k: sum(1 for e in an.edges if e["via"] == k) for k in ("call", "string", "value", DISPATCH)},
        "calls_conditional": sum(1 for e in an.edges if e.get("conditions")),
        "dispatch_sites": len(raw.get("dispatch") or []),
        "local_functions": len(an.locals), "calls_to_local_functions": len(an.local_calls),
        "run_folder_paths": len(paths), "file_readers": len(readers),
        "file_readers_traced_to_run_folder": sum(1 for r in readers if r["source"] == "run folder"),
    }
    return {
        "product": "gdx_readers", "schema": 2, "generator": generator, "source": source,
        "r_version": raw.get("r_version"), "counts": counts,
        "how_to_read": HOW_TO_READ,
        "symbols": dict(sorted(symbols.items())),
        "functions": functions,
        "unresolved": sorted(an.unresolved, key=lambda u: (u["file"], u["line"], u["reason"])),
        "not_names": sorted(an.not_names, key=lambda u: (u["file"], u["line"], u["reason"])),
        "run_folder_reads": {"paths": paths, "file_readers": readers},
        "parse_errors": raw.get("parse_errors") or [],
        "duplicate_definitions": sorted(set(an.duplicates)),
    }


HOW_TO_READ = [
    "It locates; the code proves: open each cited line in the clone (magpie4/<file>:<line>) before relying on it. "
    "No list here is complete, and a name absent from it may still be read: search the clone before saying so. "
    "`how_to_read` is this list; every field name in the product is defined in it.",
    "`product` and `schema` name this product and its layout. `generator`: what built it (`version`, `key`: the "
    "generator version and a hash of its files, `built_by`). `source`: the clone it describes (`package`, "
    "`version`, `commit`, `dirty`: R/, NAMESPACE or DESCRIPTION differ from that commit, `content`: a hash of "
    "those files, `clone`: its folder). `r_version`: the R that parsed it. Every `file` and `line` is in that "
    "clone, which may not be the magpie4 of a given run (python3 magpie-agent/gen/pins.py --run <run-folder> says which one wrote a "
    "report).",
    "`symbols`: each name passed to readGDX, with its read entries. An entry's `function`, `file` and `line` give "
    "the readGDX call, or, for a name a caller passes in, the caller's call (`read_at` then names the readGDX "
    "call: its `function`, `file`, `line` and `in_local_function`). `in_local_function`: the call lies in a "
    "function defined inside `function`, named so. `gdx_argument`: the GDX argument as written, when it is not "
    "`gdx`.",
    "`names_in_call`: the names one evaluation of the readGDX call is given together: those written in the call, "
    "every value of its other symbol arguments, and, of the argument this name came from, the one value it came "
    "from (one assignment, one for-loop element, one argument default, one caller's literal). With format "
    "first_found the first one present in the GDX wins (fallback names). `alternatives`: the other values of that "
    "same argument (another assignment above the call, another for-loop element, the argument's default), each "
    "with its `name`, the `line` of its value and its `via`; the call is given them instead, not as fallbacks.",
    "`format`, `react` and `select`: those arguments of the call as written; null: the call does not pass it "
    "(gdx2's default applies). `other_arguments`: the call's other readGDX options (type, spatial, ...) as "
    "written. `passed_as`: the name was passed as this named argument, which gdx2 0.6.0's readGDX does not take "
    "(an argument of the older gdx package, such as types): it goes into `...`, and gdx2 0.6.0 reads it as a name.",
    "`optional`: true when a missing name makes gdx2's readGDX return nothing without a warning or an error: "
    "react is silent or quiet, or format is first_found (or \"f\"), with no type argument and no wildcard (*) in "
    "the names. This is read from gdx2 " + GDX2_VERSION + ": with any other format, its readGDX meets a missing "
    "name with a warning when react is \"warning\" (its default), and returns NULL (or, among several names, "
    "leaves that one out); it stops only when react is \"error\"; it matches wildcards and types against the "
    "GDX first. The lockfile that pins the magpie4 you read (the model root's `input/renv.lock` or `renv.lock`, or a run's "
    "`renv.lock`) may pin another gdx2 version, whose readGDX this tool has not checked, and this tool does not "
    "read gdx2. A try() or tryCatch() around the call is not taken into account.",
    "`conditional` and `conditions`: the readGDX call (or, for a name passed by a caller, that call) sits in an "
    "if or else branch; each condition gives its `condition` text, `file`, `line` and `branch` (if or else), "
    "innermost first. switch(), &&, ||, tryCatch() and branches on react are not tracked: read the lines around "
    "every entry (hub rule 5).",
    "`maybe_set_members`: the call is `v <- readGDX(gdx, v)` (also wrapped in try() or suppressWarnings()) in a "
    "branch that runs only when v's values are not all elements of what `v %in% ...` tests: the if branch of "
    "!all(v %in% ...), !(v %in% ...) or !any(v %in% ...), the else branch of all(v %in% ...). A name reached "
    "through v may then be a set element that is never read as a symbol (products = \"maiz\"). Such entries are "
    "counted apart (`names_maybe_set_members`); functions list them in `maybe_set_members_through_calls`.",
    "`infeasible`: the name comes from an argument's default or a caller's literal, and a branch the call sits in "
    "tests that argument against literals that rule the value out (the if branch of level == \"iso\" for the "
    "default \"regglo\"; the else branch of level == \"regglo\"; level %in% c(...) without it): that branch "
    "cannot run with this value. It gives the `argument`, the `value` and the `condition`, `line`, `branch` and "
    "`file` that rule it out. Only a single literal, and a variable not assigned above the call, are judged. Such "
    "entries are kept out of the counts of symbols (`names_infeasible`) and out of every function's lists.",
    "`via`: how a name not written in the call was found. `default_of`: the name is the default of this argument "
    "of `function`, read only when its caller does not pass that argument.",
    "`functions`: each function, with its `file`, `line` and `line_end`, `report` and `exported` (below), "
    "`wrapped_by` (memoise() and the like around its definition), its `arguments`, and: `reads`, the names its "
    "own readGDX calls read whatever its arguments; `reads_by_argument_default`, per argument, the names read "
    "from that argument's default; `reads_at_calls_to_helpers`, the names it passes to helpers that read them; "
    "`reads_through_calls` (below); `maybe_set_members_through_calls`, the names reached only as maybe set "
    "members; `calls`; `called_by`, the functions with a call to it; and `unresolved`, the number of its "
    "unresolved entries.",
    "`calls`: each call to a package function, with its target (`to`), its `line` and `via`: call (by name), "
    "string (written in a string, as tryList(\"reportX(gdx)\")), value (passed as a value to lapply() and the "
    "like), and dispatch by name: a string literal passed for an argument that the callee calls through "
    "get(x, mode = \"function\"), match.fun(x) or do.call(x, ...) (as gdxAggregate() calls its weight), with "
    "the arguments of that call not matched and `through` naming the path. `conditional`: the call, at the line "
    "given, sits in an if or else branch of the calling function; branches inside the callee (gdxAggregate()'s "
    "test of is.character(weight)) are not counted. Other calls by a name held in a value are listed in "
    "unresolved (dynamic dispatch); S3 or S4 method dispatch, eval(parse()) of a built string and functions "
    "stored in variables are not followed.",
    "`reads_through_calls`: the symbols a function reaches through the calls listed in calls, transitively, "
    "without a name read from an argument's default that a call overrides; a name built at run time, or reached "
    "through a call this tool does not follow, is in no list (see unresolved).",
    "`report`: a report<Topic> function that is not a helper. A helper is one that NAMESPACE does not export and "
    "whose every caller is neither a function whose name starts with getReport nor a report function (the "
    "tryReport() helpers reportError(), reportSuccess() and the like). `exported`: NAMESPACE exports it.",
    "`unresolved`: each symbol argument whose name this tool could not find and each call by a name it could not "
    "read: `function`, `file`, `line`, `category`, `reason`, and `read_at` for a name passed to a helper. The "
    "categories: built at run time, variable assigned from an expression, variable without a value in the "
    "function, argument without a caller in magpie4, passed through ..., call not matched, expression, readGDX "
    "not called by name, and dynamic dispatch (a call by a name this tool cannot read, or by the name of a local "
    "function that the function calling it does not see).",
    "`not_names`: the arguments a callee calls by name when they hold a string (as gdxAggregate()'s weight), "
    "given an object instead: a call or an indexing expression (land[, , \"cropland\"], mbind(...)), not a bare "
    "name; a call to ifelse(), switch() and the like, which can give a string, stays unresolved. No call by name "
    "is made there, so they are not unresolved and not counted with them. Each gives the `function`, `file` and "
    "`line` of the call, the `argument`, the `callee`, the `value` as written, the `category` (" + NOT_A_NAME
    + ") and the `reason`.",
    "`run_folder_reads`: `paths`, each dirname() of the GDX path, with its `function`, `file`, `line`, the `path` "
    "expression, the `files` it names and `taken_by`, what takes the path (`kind`: reader, assign or other, and "
    "its `name`); and `file_readers`, each call to a file reader, with its `reader`, the `call` as written and "
    "its `source`: run folder (traced to dirname() of the GDX, through `via_variable` when a variable carries "
    "it) or not traced, which may read anything.",
    "`parse_errors`: the files R could not parse (`file`, `error`); what they hold is not in the product. "
    "`duplicate_definitions`: the names defined at the top level more than once (the first is used).",
    "`counts`: `files`, `files_not_parsed`, `functions`, `report_functions`, `exported_functions`, "
    "`readGDX_calls`; `symbols`, the names with at least one entry that is neither maybe_set_members nor "
    "infeasible; `names_maybe_set_members`, the other names with a maybe_set_members entry; `names_infeasible`, "
    "the names all of whose entries are infeasible (the three add up to the names in symbols); `read_entries`, "
    "and of them `read_entries_via` (variable, argument default, caller), `read_entries_conditional`, "
    "`read_entries_maybe_set_members`, `read_entries_infeasible`, `read_entries_optional` and "
    "`read_entries_with_alternatives`; `unresolved` and `unresolved_by_category`; `not_names`; `calls` by via "
    "and `calls_conditional`; `dispatch_sites` (get(), match.fun() and do.call() calls); `local_functions` and "
    "`calls_to_local_functions`; `run_folder_paths`, `file_readers` and `file_readers_traced_to_run_folder`.",
]

# maps keyed by data (a symbol, a function, an argument, a category, an option): their keys are not field names
_DATA_MAPS = {"symbols", "functions", "reads_by_argument_default", "unresolved_by_category", "other_arguments"}
_ENUM_MAPS = {("counts", "calls"), ("counts", "read_entries_via")}


def product_keys(p: dict) -> set[str]:
    """Every field name in a product: the keys of its dicts, without the keys of the maps keyed by data."""
    keys: set[str] = set()

    def walk(x, path):
        if isinstance(x, dict):
            for k, v in x.items():
                if path and path[-1] in _DATA_MAPS:
                    walk(v, path + ("*",))
                    continue
                if path in _ENUM_MAPS:
                    continue
                keys.add(k)
                walk(v, path + (k,))
        elif isinstance(x, list):
            for v in x:
                walk(v, path)
    walk(p, ())
    return keys


def undefined_keys(p: dict) -> list[str]:
    """The field names of a product that how_to_read does not define (name them in backticks there)."""
    text = " ".join(p.get("how_to_read") or [])
    return sorted(k for k in product_keys(p) if f"`{k}`" not in text)


def problem(product: dict) -> str | None:
    """Why a product cannot be served, or None: it must hold functions and readGDX calls."""
    c = product.get("counts") or {}
    if not c.get("files"):
        return "the clone's R/ folder holds no R file"
    if not c.get("functions"):
        return "it came out empty (no function definitions found)"
    if not c.get("readGDX_calls"):
        return "it came out empty (no readGDX call found)"
    return None


def cite(file: str, line) -> str:
    return f"{CITE}{file}:{line}"


def render_md(p: dict) -> str:
    s, c = p["source"], p["counts"]
    head = (f"magpie4 {s.get('version') or 'unknown'} at {str(s.get('commit') or 'no commit')[:12]}"
            + (", with uncommitted changes" if s.get("dirty") else ""))
    L = [f"# GDX readers of magpie4 ({head})", "",
         f"Generated by {p['generator'].get('built_by') or 'an unknown builder'} (generator {p['generator']['version']}) "
         "from the clone; never edit. "
         "Each line locates; open the cited lines before relying on them.", "",
         f"{c['functions']} functions ({c['report_functions']} report*, {c['exported_functions']} exported) in "
         f"{c['files']} files; {c['readGDX_calls']} readGDX calls; {c['symbols']} symbols, "
         f"{c['names_maybe_set_members']} names that may be set elements (marked `maybe set member`, not counted) "
         f"and {c['names_infeasible']} names read only in a branch their value cannot take (marked `infeasible`, "
         f"not counted); {c['unresolved']} unresolved; {c['not_names']} arguments given an object where a function "
         f"name could be (not unresolved); {c['run_folder_paths']} run-folder paths; {c['file_readers']} file "
         "readers.", "",
         "How to read it: the product's how_to_read, in gdx_readers.json.", ""]
    L += ["## Symbols", "", "`symbol`: function (file:line) [names of the call] {format, react} (in the if or else "
          "branch of ...) (instead: alternatives) via ...", ""]
    for sym, entries in p["symbols"].items():
        bits = []
        for r in entries:
            b = f"{r['function']} ({cite(r['file'], r['line'])})"
            if len(r["names_in_call"]) > 1:
                b += " [" + ", ".join(r["names_in_call"]) + "]"
            opts = ", ".join(f"{k} = {r[k]}" for k in ("format", "react") if r.get(k))
            if opts:
                b += " {" + opts + "}"
            if r.get("conditional"):
                b += " (in the " + "; the ".join(f"{x['branch']} branch of `{x['condition']}`" for x in r["conditions"]) + ")"
            if r.get("maybe_set_members"):
                b += " (maybe set member)"
            if r.get("infeasible"):
                x = r["infeasible"]
                b += (f" (infeasible: `{x['argument']}` is \"{x['value']}\" here, which the {x['branch']} branch of "
                      f"`{x['condition']}` at line {x['line']} rules out)")
            if r.get("alternatives"):
                b += " (instead: " + ", ".join(f"{a['name']} at line {a['line']}" for a in r["alternatives"]) + ")"
            if r.get("via"):
                b += f" via {r['via']}"
            if r.get("read_at"):
                b += f" (read at {cite(r['read_at']['file'], r['read_at']['line'])})"
            bits.append(b)
        L.append(f"- `{sym}`: " + "; ".join(bits))
    L += ["", "## Report functions", "", "function (file:line): direct reads / reads through calls; exported or not", ""]
    for n, f in p["functions"].items():
        if f["report"]:
            L.append(f"- {n} ({cite(f['file'], f['line'])}): {len(f['reads'])} / {len(f['reads_through_calls'])}"
                     + ("; exported" if f["exported"] else "; not exported")
                     + (f"; {f['unresolved']} unresolved" if f["unresolved"] else ""))
    L += ["", "## Unresolved", ""]
    for u in p["unresolved"]:
        L.append(f"- {u['function']} ({cite(u['file'], u['line'])}): {u['category']}: {u['reason']}")
    L += ["", "## Objects where a function name could be (not unresolved)", ""]
    for u in p.get("not_names") or []:
        L.append(f"- {u['function']} ({cite(u['file'], u['line'])}): argument `{u['argument']}` of {u['callee']}: "
                 f"`{u['value']}`")
    L += ["", "## Run-folder reads", ""]
    for r in p["run_folder_reads"]["paths"]:
        L.append(f"- path, {r['function']} ({cite(r['file'], r['line'])}): {r['path']}")
    for r in p["run_folder_reads"]["file_readers"]:
        if r["source"] == "run folder":
            L.append(f"- reader {r['reader']}, {r['function']} ({cite(r['file'], r['line'])}): {r['call']}"
                     + (f" (through `{r['via_variable']}`)" if r.get("via_variable") else ""))
    if p["parse_errors"]:
        L += ["", "## Files R could not parse", ""] + [f"- {e['file']}: {e['error']}" for e in p["parse_errors"]]
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", type=Path, required=True, help="extract.R's output")
    ap.add_argument("--out", type=Path, required=True, help="the folder to write gdx_readers.json and .md into")
    a = ap.parse_args(argv)
    raw = json.loads(a.raw.read_text(encoding="utf-8"))
    p = build(raw, {"package": "magpie4", "version": raw.get("version")},
              {"version": GENERATOR_VERSION, "built_by": "gen/magpie4_index/gdx_readers.py, by hand"})
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / PRODUCT).write_text(json.dumps(p, indent=1) + "\n", encoding="utf-8")
    (a.out / VIEW).write_text(render_md(p), encoding="utf-8")
    bad = problem(p)
    print(bad or f"{p['counts']['functions']} functions, {p['counts']['symbols']} symbols, "
                 f"{p['counts']['unresolved']} unresolved")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
