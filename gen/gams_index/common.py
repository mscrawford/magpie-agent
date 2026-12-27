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


MOD_DIR_RE = re.compile(r"^\d\d_[A-Za-z0-9_]+$")
IFI_RE = re.compile(r'^\$ifi\s+"%(\w+)%"\s*==\s*"([^"]+)"\s*\$include\s+"([^"]+)"', re.I)
CFG_MOD_RE = re.compile(r'^\s*cfg\$gms\$(\w+)\s*(?:<-|=)\s*"([^"]+)"')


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
                cfg_map.setdefault(m.group(1), m.group(2))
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


def generator_version(extra_dirs: list[Path] | None = None) -> str:
    """Hash of the generator's own source, so an index knows which code built it."""
    import hashlib
    h = hashlib.sha256()
    here = Path(__file__).resolve().parent
    files = sorted(here.glob("*.py"))
    for d in extra_dirs or []:
        if d != here and d.is_dir():
            files += sorted(d.glob("*.py"))
    for p in files:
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
