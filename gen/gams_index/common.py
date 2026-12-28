"""gams_index.common - shared, deterministic helpers for the scaffold-v2 generators.

Rules (six-lens audit 2026-08-27, L5-1/L5-9 determinism, L3-2 comment detection):
  * every directory walk is sorted by posix path (never os.walk / iterdir order);
  * every read is utf-8 with replacement (never locale-dependent);
  * a GAMS comment is `*` in COLUMN 0 only - whitespace + `*` is multiplication
    (the bug that dropped the only live read of s14_yld_past_switch);
  * `$ontext` ... `$offtext` blocks are comments; goxygen `*'` lines are column-0 comments too;
  * a realization is a directory that CONTAINS realization.gms and is WIRED in module.gms;
    an input-only directory under modules/XX/ is a ghost, never a realization.
"""
from __future__ import annotations

import re
from pathlib import Path

ENC = {"encoding": "utf-8", "errors": "replace"}


def read_text(p: Path) -> str:
    return p.read_text(**ENC)


def read_lines(p: Path) -> list[str]:
    return read_text(p).splitlines()


def rel(p: Path, root: Path) -> str:
    return p.relative_to(root).as_posix()


def sorted_files(base: Path, pattern: str) -> list[Path]:
    return sorted((p for p in base.rglob(pattern) if p.is_file()), key=lambda p: p.as_posix())


def gms_files(root: Path) -> list[Path]:
    """Every .gms under modules/ and core/ plus main.gms, sorted by relative posix path."""
    out: list[Path] = []
    for d in ("modules", "core"):
        if (root / d).is_dir():
            out.extend(sorted_files(root / d, "*.gms"))
    if (root / "main.gms").is_file():
        out.append(root / "main.gms")
    return sorted(out, key=lambda p: rel(p, root))


def strip_comments(src: list[str]) -> list[str]:
    """Blank every comment line, keeping the line count (line numbers stay valid)."""
    out: list[str] = []
    block = False
    for line in src:
        s = line.strip().lower()
        if block:
            out.append("")
            if s.startswith("$offtext"):
                block = False
            continue
        if s.startswith("$ontext"):
            block = True
            out.append("")
            continue
        if line.startswith("*"):
            out.append("")
            continue
        out.append(line)
    return out


# GAMS dollar-control options (the words after `$` that make a line compile-time control, not code): every
# word the tree uses (`grep -E '^\s*\$[a-zA-Z]'` over modules/, core/ and main.gms at 2c02843ec: 28 words,
# every one a control option) plus the other documented options. A `$` followed by anything else, `$(cond)`
# above all, is a run-time dollar condition continuing the statement on the line before it (43_water's
# v43_watavail.fx("ground",j), 21_trade's q21_excess_dem, the 58_peatland presolve, core/macros.gms).
DOLLAR_CONTROL_WORDS = frozenset("""
abort batinclude call clear clearerror comment dollar double drop dropenv dropglobal droplocal echo echon eject
else elseif elseife elseifi encrypt endif endwhile eolcom error escape eval evalglobal evallocal exit expose
funclibin gdxin gdxout gdxunload goto hidden hide if ife ifi ifthen ifthene iftheni include inlinecom kill
label libinclude lines load loaddc loaddcm loaddcr loadm loadr log macro maxcol maxgoto mincol
offdelim ondelim offdigit ondigit offdollar ondollar onechov onechos onecho offecho offeject oneject
offembedded onembedded offempty onempty offend onend offeolcom oneolcom offeps oneps offexpand onexpand
offglobal onglobal offinclude oninclude offinline oninline offlisting onlisting offlocal onlocal offlog onlog
offmacro onmacro offmargin onmargin offmulti onmulti offmultir onmultir offnestcom onnestcom offput onput
onputs onputv offrecurse onrecurse offstrictsingleton onstrictsingleton offsymlist onsymlist offsymxref
onsymxref offtext ontext offuellist onuellist offuelxref onuelxref offundf onundf offupper onupper
offverbatim onverbatim offwarning onwarning
phantom prefixpath protect purge remark set setargs setcomps setddlist setenv setglobal setlocal setnames
shift show single splitoption stars stop stitle sysinclude terminate title unload use205 use225 use999
version warning while
""".split())
DOLLAR_CONTROL_RE = re.compile(r"\$([A-Za-z]\w*)")


def is_dollar_control(line: str) -> bool:
    """True when `line` is a GAMS dollar-control line: `$` (after any indentation; the tree indents none at
    2c02843ec) followed by a control word (`$if`, `$include`, `$setglobal`, `$ifthen.tag`, ...), the
    word matched whole and case-insensitively. False for a dollar condition such as `$(cond)` or
    `$sameas(...)`, which is run-time code."""
    s = line.strip()
    if not s.startswith("$"):
        return False
    m = DOLLAR_CONTROL_RE.match(s)
    return bool(m) and m.group(1).lower() in DOLLAR_CONTROL_WORDS


def statements(src: list[str]) -> list[tuple[int, str]]:
    """Split comment-stripped source into `;`-terminated statements: [(start_line, text)]. A dollar-control
    line (is_dollar_control) is a statement of its own; a line that starts with a dollar condition (`$(`)
    continues the statement it is in."""
    clean = strip_comments(src)
    out: list[tuple[int, str]] = []
    buf: list[str] = []
    start: int | None = None
    for n, line in enumerate(clean, 1):
        if is_dollar_control(line):
            # dollar control lines are statements of their own
            if buf and any(b.strip() for b in buf):
                out.append((start or n, " ".join(b.strip() for b in buf)))
            buf, start = [], None
            out.append((n, line.strip()))
            continue
        if start is None and line.strip():
            start = n
        buf.append(line)
        if ";" in line:
            out.append((start or n, " ".join(b.strip() for b in buf)))
            buf, start = [], None
    if buf and any(b.strip() for b in buf):
        out.append((start or len(clean), " ".join(b.strip() for b in buf)))
    return out


# ---- one reader of GAMS statements ------------------------------------------------------------------------------
# Used by gen/lookup.py, the switch index, the sets index and the role map. It reads whole statements, not lines: the
# heads that can stand before a statement (`$if ...`, `$else`, `if(...,`, `else`, `loop(...,`) are taken off, and every
# name gets a role from the place it has in its statement. A form it does not know loses no name: it gets the role "read"
# outside a declaration, and "text" inside one.
GAMS_TOKEN_RE = re.compile(r"""
    "[^"]*" | '[^']*' | %[\w.]+% | =[eglnxcb]=(?!=) | \.\. | \*\* | <= | >= | <> | == | &&
    | (?:\d+(?:\.(?!\.)\d*)?|\.\d+)(?:e[+-]?\d+)?(?!\w) | \w+ | \S""", re.I | re.X)
IDENT_RE = re.compile(r"[A-Za-z_]\w*\Z")
WORD_IN_TEXT_RE = re.compile(r"(?<![\w%.])[A-Za-z_]\w*")
PERCENT_RE = re.compile(r"%(\w+)%")
REL_TOKEN_RE = re.compile(r"=[eglnxcb]=\Z", re.I)
DECLARE = {"set": "set", "sets": "set", "scalar": "scalar", "scalars": "scalar", "parameter": "parameter",
           "parameters": "parameter", "table": "table", "tables": "table", "equation": "equation",
           "equations": "equation", "variable": "variable", "variables": "variable", "model": "model",
           "models": "model", "file": "file", "files": "file", "acronym": "acronym", "acronyms": "acronym"}
DECLARE_FIRST = {"positive", "negative", "binary", "integer", "free", "sos1", "sos2", "semicont", "semiint", "singleton"}
OTHER_WORDS = {"solve", "display", "option", "options", "abort", "put", "putclose", "put_utility", "putheader", "execute",
               "execute_unload", "execute_unloaddi", "execute_load", "execute_loaddc", "execute_loadpoint",
               "execute_loadhandle", "break", "continue"}
BLOCKS = {"loop", "while", "for", "if"}
CONDITION_RE = re.compile(r"""\s*(?P<not>not\s+)?(?:
    (?P<a>"[^"]*"|'[^']*'|[^\s"'=]+)\s*==\s*(?P<b>"[^"]*"|'[^']*'|[^\s"']+)
    | (?:exist|dexist|set|setglobal|setlocal|setenv|errorfree|errorlevel|warnings|gamsversion|declared|defined|solver
       |acrtype|equtype|funtype|partype|settype|vartype|modtype|dimension|decla_ok|uacc)
      \s+(?:"[^"]*"|'[^']*'|\S+)
    | errorfree )(?=\s|$)""", re.I | re.X)
BRANCH_RE = re.compile(r"\$(ifthene|iftheni|ifthen|elseife|elseifi|elseif|else|endif|ife|ifi|if)\b(?:\.\w+)?", re.I)


class Branch:
    """One compile-time condition (`$if`, `$ifthen`, `$elseif`, `$else`) and the ones before it in its chain."""
    __slots__ = ("text", "line", "test", "before")

    def __init__(self, text: str, line: int, test, before=()):
        self.text, self.line, self.test, self.before = text, line, test, tuple(before)

    @staticmethod
    def parse(word: str, cond) -> tuple | None:
        """(negated, left, right, case ignored), or None for a test that only a run can decide (`exist`, `set`, ...)."""
        if cond is None or cond.group("a") is None or word.lower().rstrip(".").endswith("e") and word.lower() != "else":
            return None
        return bool(cond.group("not")), cond.group("a").strip("\"'"), cond.group("b").strip("\"'"), word.lower().endswith("i")

    @staticmethod
    def value(test, values) -> bool | None:
        if test is None:
            return None
        negated, a, b, ignore = test
        out = []
        for x in (a, b):
            for name in PERCENT_RE.findall(x):
                v = values(name)
                if v is None:
                    return None
                x = x.replace(f"%{name}%", v)
            out.append(x.lower() if ignore else x)
        return (out[0] == out[1]) != negated

    def on(self, values) -> bool | None:
        """True, False, or None where the values given do not decide it. `values(name)` is the text of %name%."""
        seen = [self.value(t, values) for t in self.before]
        own = True if self.test == "else" else self.value(self.test, values)
        if own is False or any(x is True for x in seen):
            return False
        return None if None in seen else own


class Statement:
    """One statement, or one entry of a declaration, or one head of a block. `line` and `end` are its first and last line,
    `guard` the run-time blocks around it, outermost first. kind: declaration, alias, assignment, equation, macro (a call
    that stands as a statement), head, other."""
    __slots__ = ("kind", "name", "what", "attr", "line", "end", "guard", "domain", "description", "lists", "includes", "text",
                 "sides", "stray")

    def __init__(self, kind: str, name: str, line: int, guard: tuple = (), what: str = ""):
        self.kind, self.name, self.line, self.end, self.guard, self.what = kind, name, line, line, guard, what
        self.attr = self.domain = self.description = self.text = ""
        self.lists: list = []            # (line of the opening `/`, line of the closing one, the text between them)
        self.includes: list = []         # (path, line) of the $include lines inside a declaration
        self.sides = None
        self.stray = ""                  # the entry whose text holds the comma that starts this one


class Mention:
    """One name at one place. role: declared, assigned (attr: "" or fx, lo, up, l, scale, ...; macro: the macro that assigns
    it), equation (its own definition), left, right, head (the sides of an equation; head: its domain and condition), read,
    alias, include (the path of a $include), text (a description, a label, a list, a domain, a formal of a macro)."""
    __slots__ = ("name", "line", "role", "attr", "percent", "statement", "macro")

    def __init__(self, name, line, role, attr="", percent=False, statement=None, macro=""):
        self.name, self.line, self.role, self.attr = name, line, role, attr
        self.percent, self.statement, self.macro = percent, statement, macro


class _Reader:
    """The parser over the tokens of one file: (text, line, column)."""

    def __init__(self, toks: list, code: list[str], macros: dict, formals: frozenset = frozenset()):
        self.toks, self.code, self.macros, self.formals = toks, code, macros, formals
        self.T = [t[0].lower() for t in toks]
        self.role: list = [None] * len(toks)
        self.statements: list[Statement] = []
        self.last: Statement | None = None
        i = 0
        while i < len(self.T):
            i = max(self.block(i, frozenset(), ()), i + 1)
        self.unquoted: set[int] = set()                 # arguments `"a,b"` of a macro whose body writes `&&` before them
        for i, t in enumerate(self.T):
            if t in macros and self.t(i + 1) == "(":
                a, n = i + 2, 0
                while a < len(self.T):
                    b = self.comma(a)
                    if n in macros[t]["unquotes"] and b == a + 1:
                        self.unquoted.add(a)
                    if self.t(b) != ",":
                        break
                    a, n = b + 1, n + 1

    def t(self, i: int) -> str:
        return self.T[i] if 0 <= i < len(self.T) else ""

    def first(self, i: int) -> bool:
        return i == 0 or self.toks[i - 1][1] != self.toks[i][1]

    def ident(self, i: int) -> bool:
        return bool(IDENT_RE.match(self.t(i)))

    def text(self, a: int, b: int) -> str:
        """The source from token a up to, not including, token b, its lines joined with a line break."""
        b = min(b, len(self.toks))
        if a >= b:
            return ""
        (l1, c1), (t2, l2, c2) = self.toks[a][1:3], self.toks[b - 1][:3]
        out = [self.code[n - 1] for n in range(l1, l2 + 1)]
        out[-1] = out[-1][:c2 + len(t2)]
        out[0] = out[0][c1:]
        return "\n".join(out)

    def match(self, i: int) -> int:
        """The index after the parenthesis that closes the one at i."""
        depth = 0
        while i < len(self.T):
            depth += self.T[i] == "("
            depth -= self.T[i] == ")"
            i += 1
            if depth == 0:
                break
        return i

    def comma(self, i: int) -> int:
        """The first `,` at the depth of i, or the `)` that ends it."""
        while i < len(self.T) and self.T[i] not in (",", ")"):
            i = self.match(i) if self.T[i] == "(" else i + 1
        return i

    def declares(self, i: int) -> bool:
        """A declaration keyword that starts a statement here: a name, or the end of the line, follows it."""
        k = i + 1 if self.t(i) in DECLARE_FIRST else i
        return self.t(k) in DECLARE and (k + 1 >= len(self.T) or self.ident(k + 1) or self.first(k + 1)) \
            and self.t(k + 1) not in ("=", "(", ".", "..")

    def end(self, i: int, closers: frozenset) -> int:
        """Where the statement that starts at i ends: `;`, a `)` it did not open, `else`, `until`, or a keyword that starts a
        new line (GAMS lets the `;` before a keyword go)."""
        start = i
        while i < len(self.T):
            t = self.T[i]
            if t in (";", ")"):
                return i
            if i > start and self.first(i) and (t in closers or self.declares(i) or t in OTHER_WORDS or t == "alias"
                                                or t in BLOCKS and self.t(i + 1) == "("):
                return i
            i = self.match(i) if t == "(" else i + 1
        return i

    def mark(self, a: int, b: int, role: str, st: Statement) -> None:
        for i in range(a, min(b, len(self.T))):
            if self.role[i] is None:
                self.role[i] = (role, "", st, "")

    def add(self, st: Statement, a: int, b: int) -> Statement:
        st.text, st.end = self.text(a, b), self.toks[max(a, min(b, len(self.toks)) - 1)][1]
        self.statements.append(st)
        return st

    def block(self, i: int, closers: frozenset, guard: tuple) -> int:
        while i < len(self.T):
            t = self.T[i]
            if t in closers:
                return i
            if t in (";", ")"):
                i += 1
            else:
                i = max(self.statement(i, closers, guard), i + 1)
        return i

    def head(self, a: int, b: int, guard: tuple) -> str:
        if a < b:
            self.mark(a, b, "read", self.add(Statement("head", "", self.toks[a][1], guard), a, b))
        return " ".join(self.text(a, b).split())

    def statement(self, i: int, closers: frozenset, guard: tuple) -> int:
        t, line, nxt = self.T[i], self.toks[i][1], self.t(i + 1)
        if t == "$include":
            self.role[i] = ("include", "", None, "")
            return i + 1
        if t == "/" and self.last is not None:                  # `$if ... / a, b /;` after the entry it belongs to
            return self.data(i, self.last)
        if t in ("loop", "while", "for") and nxt == "(":
            j = self.comma(i + 2)
            if t == "for":
                k = i + 2 + (self.t(i + 2) == "(")
                st = Statement("assignment", self.toks[min(k, len(self.toks) - 1)][0], line, guard)
                self.role[min(k, len(self.role) - 1)] = ("assigned", "", st, "")
            cond = self.head(i + 2, j, guard)
            return self.block(j + 1, frozenset({")"}), guard + (f"{t}({cond})",)) + 1
        if t == "if" and nxt == "(":
            j, first, kind = i + 2, None, "if"
            while True:
                e = self.comma(j)
                cond = self.head(j, e, guard)
                first = first or cond
                inner = f"if ({cond})" if kind == "if" else f"elseif ({cond}), after if ({first})"
                e = self.block(e + 1, frozenset({")", "else", "elseif"}), guard + (inner,))
                if self.t(e) == "elseif":
                    j, kind = e + 1, "elseif"
                    continue
                if self.t(e) == "else":
                    e = self.block(e + 1, frozenset({")"}), guard + (f"else of if ({first})",))
                return e + 1
        if t == "repeat":
            wrapped = nxt == "("
            e = self.block(i + 1 + wrapped, frozenset({"until"}), guard + ("repeat",))
            stop = self.end(e + 1, closers)
            self.head(e + 1, stop, guard)
            return stop + 1 if wrapped else stop
        if t == "alias" and nxt == "(":
            e = self.match(i + 1)
            st = self.add(Statement("alias", "", line, guard), i, e)
            st.lists = [self.toks[k][0] for k in range(i + 2, e) if self.ident(k)]
            self.mark(i + 2, e, "alias", st)
            return e
        if self.declares(i):
            k = i + (t in DECLARE_FIRST)
            what = DECLARE[self.T[k]]
            return self.declaration(k + 1, f"{t} {what}" if k > i and t != "singleton" else what, guard)
        e = self.end(i + 1, closers)
        if t in OTHER_WORDS or not self.ident(i):
            st = self.add(Statement("other", t, line, guard), i, e)
            if t.startswith("execute_load") or t in ("option", "options"):
                for k in range(i + 1, e):
                    if self.ident(k) and (t.startswith("execute_load") and self.t(k - 1) == ","
                                          or self.t(k - 1) == "=" and self.t(k - 2) in ("clear", "kill")):
                        self.role[k] = ("assigned", "", st, "")
            self.mark(i, e, "read", st)
            return e
        op, k = None, i + 1                                     # the first `=` or `..` outside parentheses
        while k < e and op is None:
            if self.T[k] in ("=", ".."):
                op = k
            k = self.match(k) if self.T[k] == "(" else k + 1
        name = self.toks[i][0]
        if op is None:
            st = self.add(Statement("macro" if t in self.macros else "other", name, line, guard), i, e)
            if t in self.macros and nxt == "(":
                a, n = i + 2, 0
                while a < e:
                    b = self.comma(a)
                    if n in self.macros[t]["assigns"] and self.ident(a):
                        self.role[a] = ("assigned", self.macros[t]["assigns"][n], st, name)
                    if self.t(b) != ",":
                        break
                    a, n = b + 1, n + 1
            self.mark(i, e, "read", st)
            return e
        if self.T[op] == "..":
            st = self.add(Statement("equation", name, line, guard), i, e)
            k = op + 1
            while k < e and not REL_TOKEN_RE.match(self.T[k]):
                k = self.match(k) if self.T[k] == "(" else k + 1
            st.sides = (self.text(i + 1, op), self.text(op + 1, k), self.t(k), self.text(k + 1, e))
            self.role[i] = ("equation", "", st, "")
            self.mark(i + 1, op, "head", st)
            self.mark(op + 1, k, "left", st)
            self.mark(k, e, "right", st)
            return e
        st = self.add(Statement("assignment", name, line, guard), i, e)
        dots = [k for k in range(i + 1, op) if self.T[k] == "." and (k == i + 1 or self.T[k - 1] == ")")
                and self.match_from(i + 1, k)]
        st.attr = self.t(dots[0] + 1) if dots else ""
        self.role[i] = ("assigned", st.attr, st, "")
        self.mark(i + 1, e, "read", st)
        return e

    def match_from(self, a: int, k: int) -> bool:
        """True when token k follows the name at a - 1 directly, or its one parenthesis."""
        return k == a or self.t(a) == "(" and self.match(a) == k

    def data(self, i: int, st: Statement) -> int:
        """A list `/ ... /`: its text is kept with the entry it belongs to."""
        a = i + 1
        j = a
        while j < len(self.T) and self.T[j] != "/":
            if self.T[j] == "$include":
                st.includes.append((self.toks[j][3], self.toks[j][1]))
                self.role[j] = ("include", "", st, "")
            j += 1
        self.mark(a, j, "text", st)
        close = self.toks[min(j, len(self.toks) - 1)][1]
        st.lists.append((self.toks[i][1], close, self.text(a, j)))
        st.end = max(st.end, close)
        return j + 1

    def declaration(self, i: int, what: str, guard: tuple) -> int:
        self.last = None
        while i < len(self.T):
            t = self.T[i]
            if t == ";":
                return i + 1
            if self.first(i) and (self.declares(i) or t == "alias" and self.t(i + 1) == "("
                                  or t in OTHER_WORDS or t in BLOCKS and self.t(i + 1) == "("):
                return i
            if t == "/" and self.last is not None:
                i = self.data(i, self.last)
                continue
            if t == "$include":
                self.role[i] = ("include", "", self.last, "")
                if self.last is not None:
                    self.last.includes.append((self.toks[i][3], self.toks[i][1]))
                i += 1
                continue
            if not self.ident(i):
                i += 1
                continue
            before = self.last
            st = self.last = Statement("declaration", self.toks[i][0], self.toks[i][1], guard, what)
            if self.t(i - 1) == "," and before is not None and before.description and before.end == st.line \
                    and not before.lists:
                st.stray = before.name
            self.role[i] = ("declared", "", st, "")
            j = i + 1
            if self.t(j) == "(":
                e = self.match(j)
                st.domain = " ".join(self.text(j + 1, e - 1).split())
                self.mark(j, e, "text", st)
                j = e
            # the text ends with the line, at `/`, `;` or a comma, one inside parentheses too: what follows the comma is a
            # new entry (GAMS 51.3: `a(*) some set (e.g., due to x) / q1 /` declares `due`, and the list is due's)
            row, a = self.toks[j - 1][1], j
            while j < len(self.T) and self.toks[j][1] == row and self.T[j] not in ("/", ";", ",", "$include"):
                j += 1
            st.description = " ".join(self.text(a, j).split())
            self.mark(a, j, "text", st)
            if what == "table":
                a = j
                while j < len(self.T) and self.T[j] != ";":
                    if self.T[j] == "$include":
                        st.includes.append((self.toks[j][3], self.toks[j][1]))
                        self.role[j] = ("include", "", st, "")
                    j += 1
                self.mark(a, j, "text", st)
                st.end = self.toks[j - 1][1]
            self.statements.append(st)
            i = j
        return i


class GamsFile:
    """One file read as statements. `branches[n - 1]` holds the compile-time conditions line n stands under (its own `$if`
    included), `mentions` every name with its place and role, by its lower-case spelling."""

    def __init__(self, src: list[str], macros: dict | None = None):
        clean = strip_comments(src)
        self.macros: dict[str, dict] = {}
        self.branches: list[tuple] = []
        self.sections = r_sections(src)
        self.mentions: dict[str, list[Mention]] = {}
        self.setglobals: list[tuple[str, str, int]] = []        # (name, value, line)
        self.includes: list[tuple[str, int, Statement | None]] = []
        toks, code, bodies = [], list(clean), []
        stack: list[Branch] = []
        echo = False
        n = 0
        while n < len(clean):
            n += 1
            line, own = clean[n - 1], []
            word = DOLLAR_CONTROL_RE.match(line.strip())
            word = word.group(1).lower() if word else ""
            if echo or word.startswith("onecho"):
                echo = not word.startswith("offecho")
                self.words(line, n, "text")
                self.branches.append(tuple(stack))
                code[n - 1] = ""
                continue
            at = 0
            while True:                                         # take the conditions off, one after the other
                m = BRANCH_RE.match(line, at + len(line[at:]) - len(line[at:].lstrip()))
                if not m or not is_dollar_control(line[at:]):
                    break
                w, at = m.group(1).lower(), m.end()
                if w == "endif":
                    if stack:
                        stack.pop()
                    continue
                if w == "else":
                    if stack:
                        b = stack.pop()
                        stack.append(Branch(f"$else of {b.text}", n, "else", (*b.before, b.test)))
                    continue
                cond = CONDITION_RE.match(line, at)
                text = " ".join(line[m.start():cond.end() if cond else len(line)].split())
                at = cond.end() if cond else len(line)
                self.words(line[m.end():at], n, "text")
                test = Branch.parse(w, cond)
                if w.startswith("ifthen"):
                    stack.append(Branch(text, n, test))
                elif w.startswith("elseif"):
                    b = stack.pop() if stack else Branch("", n, None)
                    stack.append(Branch(text, n, test, (*b.before, b.test)))
                else:
                    own.append(Branch(text, n, test))
            self.branches.append((*stack, *own))
            rest = line[at:]
            code[n - 1] = " " * at + rest
            if not is_dollar_control(rest):
                toks += [(m.group(0), n, m.start()) for m in GAMS_TOKEN_RE.finditer(code[n - 1])]
                continue
            code[n - 1] = ""
            word = DOLLAR_CONTROL_RE.match(rest.strip()).group(1).lower()
            if word == "macro":
                first, lines = n, [" " * at + rest]
                while lines[-1].rstrip().endswith("\\") and n < len(clean):
                    lines[-1] = lines[-1].rstrip()[:-1]
                    lines.append(clean[n])
                    n += 1
                    self.branches.append(self.branches[-1])
                    code[n - 1] = ""
                bodies.append((first, lines))
            elif word in ("setglobal", "setlocal", "set", "evalglobal"):
                part = rest.split(None, 2)
                if len(part) > 1:
                    self.setglobals.append((part[1], part[2].strip() if len(part) > 2 else "", n))
                    st = Statement("declaration", part[1], n, (), f"${word}")
                    self.mention(part[1], n, "declared", statement=st)
                    self.words(rest.split(part[1], 1)[1], n, "read")
            elif word == "include":
                path = rest.split(None, 1)[1].strip().strip('"\'') if len(rest.split(None, 1)) > 1 else ""
                toks.append(("$include", n, at, path))
                self.words(rest, n, "include")
            else:
                self.words(rest, n, "text")
                if re.search(r";\s*$", rest):                   # `$offdelim ;` ends the statement before it
                    toks.append((";", n, len(line.rstrip()) - 1))
        for first, lines in bodies:
            self.macro(first, lines)
        known = {**(macros or {}), **self.macros}
        r = _Reader(toks, code, known)
        self.statements = r.statements
        self.collect(r)

    def mention(self, name: str, line: int, role: str, attr: str = "", percent: bool = False, statement=None, macro: str = "") -> None:
        self.mentions.setdefault(name.lower(), []).append(Mention(name, line, role, attr, percent, statement, macro))

    def words(self, text: str, line: int, role: str, statement=None) -> None:
        """The names in a text: `%name%` is read there; any other word is only named."""
        for name in PERCENT_RE.findall(text):
            self.mention(name, line, "read", percent=True, statement=statement)
        for m in WORD_IN_TEXT_RE.finditer(PERCENT_RE.sub(lambda m: " " * len(m.group()), text)):
            self.mention(m.group(0), line, role if role == "include" else "text", statement=statement)

    def macro(self, first: int, lines: list[str]) -> None:
        text = "\n".join(lines)
        m = re.match(r"\s*\$macro\s+(\w+)(?:\(([^)]*)\))?", text, re.I)
        if not m:
            return
        formals = [x.strip().lower() for x in (m.group(2) or "").split(",") if x.strip()]
        blank = re.sub(r"[^\n]", " ", text[:m.end()])
        code = [""] * (first - 1) + (blank + text[m.end():]).split("\n")
        r = _Reader([(x.group(0), n, x.start()) for n, line in enumerate(code, 1) for x in GAMS_TOKEN_RE.finditer(line)], code, {})
        assigns = {}
        for i, role in enumerate(r.role):
            if role and role[0] == "assigned" and r.T[i] in formals:
                assigns.setdefault(formals.index(r.T[i]), role[1])
        st = Statement("declaration", m.group(1), first, (), "macro")
        st.end, st.text = first + len(lines) - 1, " ".join(text.split())
        self.macros[m.group(1).lower()] = {"name": m.group(1), "line": first, "end": st.end, "formals": formals,
                                           "assigns": assigns, "unquotes": {
                                               k for k, x in enumerate(formals)
                                               if re.search(r"&&\s*" + re.escape(x) + r"\b", text, re.I)}}
        self.mention(m.group(1), first, "declared", statement=st)
        for f in formals:
            self.mention(f, first, "text", statement=st)
        self.collect(r, frozenset(formals))

    def collect(self, r: _Reader, formals: frozenset = frozenset()) -> None:
        for i, tok in enumerate(r.toks):
            t, line = tok[0], tok[1]
            role, attr, st, macro = r.role[i] or ("text", "", None, "")
            if t == "$include":
                self.includes.append((tok[3], line, st))
            elif t[0] in "\"'" and i in r.unquoted:       # a list of sets handed to a macro: code once `&&` has taken the
                for m in WORD_IN_TEXT_RE.finditer(t[1:-1]):   # quotes off
                    self.mention(m.group(0), line, role, "", False, st)
            elif t[0] in "\"'":
                self.words(t[1:-1], line, "text", st)
            elif t[0] == "%" and len(t) > 2:
                self.words(t, line, "read", st)
            elif IDENT_RE.match(t) and not (r.t(i - 1) == "." and r.toks[i - 1][1:3] == (line, tok[2] - 1)):
                self.mention(t, line, "text" if t.lower() in formals else role, attr, False, st, macro)

    def on(self, line: int, values) -> bool | None:
        """Is line n compiled, with these values of the %names%: True, False, or None where they do not decide it."""
        got = [b.on(values) for b in self.branches[line - 1]]
        return False if False in got else None if None in got else True


def r_sections(src: list[str]) -> list[tuple[int, int, str]]:
    """(first line, last line, name) of the parts between `R SECTION START (NAME)` and `R SECTION END (NAME)`."""
    out, start = [], None
    for n, line in enumerate(src, 1):
        m = re.match(r"\*.*\bR SECTION (START|END) \(([^)]*)\)", line)
        if m and m.group(1) == "START":
            start = n
        elif m and start is not None:
            out.append((start, n, m.group(2)))
            start = None
    return out


def tree_macros(texts: dict[str, list[str]]) -> dict[str, dict]:
    """Every `$macro` of the files given, by lower-case name, each with its `file`."""
    out: dict[str, dict] = {}
    for f, src in texts.items():
        if any("$macro" in x.lower() for x in src):
            for k, m in GamsFile(src).macros.items():
                out.setdefault(k, {**m, "file": f})
    return out


def clip(text: str, most: int, mark: str = " ... [cut]") -> str:
    """`text`, or its first `most` characters and a mark that says so."""
    return text if len(text) <= most else text[:most].rstrip() + mark


MOD_DIR_RE = re.compile(r"^\d\d_[A-Za-z0-9_]+$")
IFI_RE = re.compile(r'^\$ifi\s+"%(\w+)%"\s*==\s*"([^"]+)"\s*\$include\s+"([^"]+)"', re.I)
CFG_MOD_RE = re.compile(r'^\s*cfg\$gms\$(\w+)\s*(?:<-|=)\s*["\']([^"\']+)["\']')


def module_dirs(root: Path) -> list[Path]:
    m = root / "modules"
    if not m.is_dir():
        return []
    return sorted((p for p in m.iterdir() if p.is_dir() and MOD_DIR_RE.match(p.name)),
                  key=lambda p: p.name)


def module_wiring(mod: Path) -> tuple[str | None, list[str]]:
    """(cfg key name used in module.gms, realizations wired there, in file order)."""
    key: str | None = None
    reals: list[str] = []
    mg = mod / "module.gms"
    if mg.is_file():
        for line in read_lines(mg):
            m = IFI_RE.match(line.strip())
            if m:
                key = key or m.group(1)
                reals.append(m.group(2))
    return key, reals


def realization_dirs(mod: Path) -> tuple[list[str], list[str]]:
    """(dirs that contain realization.gms, ghost dirs = other non-input subdirectories)."""
    real: list[str] = []
    ghost: list[str] = []
    for d in sorted((p for p in mod.iterdir() if p.is_dir()), key=lambda p: p.name):
        if d.name == "input" or d.name.startswith("."):   # dot-directories belong to tools, not to the model
            continue
        (real if (d / "realization.gms").is_file() else ghost).append(d.name)
    return real, ghost


def phase_files(real_dir: Path) -> list[str]:
    """Phase names in realization.gms include order; unlisted *.gms appended sorted."""
    order: list[str] = []
    rg = real_dir / "realization.gms"
    if rg.is_file():
        for line in read_lines(rg):
            m = IFI_RE.match(line.strip())
            if m and m.group(1).lower() == "phase":
                order.append(m.group(2))
    present = sorted(p.stem for p in real_dir.glob("*.gms") if p.name != "realization.gms")
    return [p for p in order if p in present] + [p for p in present if p not in order]


def active_realizations(root: Path) -> dict[str, dict]:
    """module dir name -> {key, active, wired, present, ghost_dirs, active_dir}."""
    cfg_map: dict[str, str] = {}
    cfg = root / "config" / "default.cfg"
    if cfg.is_file():
        for line in read_lines(cfg):
            if line.lstrip().startswith("#"):
                continue
            m = CFG_MOD_RE.match(line)
            if m:
                cfg_map[m.group(1)] = m.group(2)          # as in R, a later line wins
    out: dict[str, dict] = {}
    for mod in module_dirs(root):
        key, wired = module_wiring(mod)
        present, ghost = realization_dirs(mod)
        active = cfg_map.get(key) if key else None
        adir = mod / active if active else None
        out[mod.name] = {
            "key": key, "active": active, "wired": wired, "present": present,
            "ghost_dirs": ghost,
            "active_dir": adir if adir is not None and (adir / "realization.gms").is_file() else None,
        }
    return out


def site_tag(path: Path, root: Path, active: dict[str, dict]) -> str:
    """core | module (module.gms) | active | inactive, from the file's location."""
    parts = Path(rel(path, root)).parts
    if parts[0] != "modules":
        return "core"
    if len(parts) < 4:
        return "module"
    mod, real = parts[1], parts[2]
    info = active.get(mod)
    if info and info["active"] == real:
        return "active"
    return "inactive"


READ_TOPS = ("modules", "core", "config", "scripts")
BUILD_STAMP: dict | None = None   # set by build.build_ctx for the build in progress


def read_files(root: Path):
    """Every file the generators read: all of modules/, core/, config/, scripts/ and main.gms, minus
    input DATA (anything inside an `input` directory except the `files` list) and dot-directories."""
    for top in READ_TOPS:
        d = root / top
        if not d.is_dir():
            continue
        for p in sorted(d.rglob("*"), key=lambda q: q.as_posix()):
            if not p.is_file():
                continue
            parts = p.relative_to(root).parts
            if any(x.startswith(".") for x in parts) or ("input" in parts[:-1] and p.name != "files"):
                continue
            yield p
    if (root / "main.gms").is_file():
        yield root / "main.gms"


def tree_state(root: Path) -> dict:
    """What a build was made from. A commit hash does not identify it: a working tree carries
    uncommitted edits and files rewritten at run start, so two different trees share one hash."""
    import hashlib
    import subprocess
    h = hashlib.sha256()
    n = 0
    for p in read_files(root):
        h.update(p.relative_to(root).as_posix().encode())
        h.update(b"\0")
        h.update(p.read_bytes())
        n += 1
    # realization_dirs() reads DIRECTORY names: an empty or input-only directory under a module is a
    # ghost realization in two products and contains no hashed file
    mods = root / "modules"
    if mods.is_dir():
        for m in sorted(p for p in mods.iterdir() if p.is_dir() and not p.name.startswith(".")):
            for d in sorted(p.name for p in m.iterdir() if p.is_dir() and not p.name.startswith(".")):
                h.update(f"D:{m.name}/{d}".encode())
                h.update(b"\0")
    dirty = None
    if (root / ".git").exists():
        try:
            # --no-optional-locks: a read must not rewrite .git/index (the context hook runs this on every read
            # of index/, and an index refresh would race the user's own git commands)
            r = subprocess.run(["git", "--no-optional-locks", "-C", str(root), "status", "--porcelain", "--",
                                *READ_TOPS, "main.gms"],
                               check=True, capture_output=True, text=True)
            dirty = sum(1 for line in r.stdout.splitlines() if line.strip())
        except (subprocess.CalledProcessError, FileNotFoundError):
            dirty = None
    return {"content_hash": h.hexdigest(), "files_hashed": n, "dirty_files": dirty}


def generator_version() -> str:
    """Hash of the generator's own source, so an index knows which code built it."""
    import hashlib
    h = hashlib.sha256()
    for p in sorted(Path(__file__).resolve().parent.glob("*.py")):
        h.update(p.name.encode())
        h.update(b"\0")
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


def header(product: str, sha: str | None, generator: str) -> str:
    """A product is stamped with the commit only. The full identity of a build (tree hash, uncommitted
    files, input revision, generator version) lives in MANIFEST.json beside the products, with each
    product's checksum, so that a product changes only when what it reads changes."""
    return (f"<!-- machine-generated by gen/gams_index/{generator}; product={product}; "
            f"magpie_sha={sha or 'unknown'}; regenerate, do not edit -->\n")
