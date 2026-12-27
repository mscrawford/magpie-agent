"""gams_index.sets - the sets index v2: static sets with ranges EXPANDED, mapping sets rendered as
pairs, aliases, and the DYNAMIC sets assigned at run time (`x(y) = yes$(...)`), each with its
defining file:line.

Stage A's index had no row for `j` (range syntax `CAZ_1*CAZ_5` unparsed), listed only the first
column of `cell(i,j)`, and omitted every dynamic set (i2, j2, ct, ac_est, ac_sub, ...) - the domains
of nearly every equation and the age-class pitfall behind the timing questions (L1-7, L2-6).
"""
from __future__ import annotations

import re
from pathlib import Path

from .common import is_dollar_control, module_dirs, read_lines, rel, statements, strip_comments

SET_BLOCK_RE = re.compile(r"^\s*sets?\b(.*)$", re.I)
OTHER_BLOCK_RE = re.compile(r"^\s*((?:positive|negative|binary|integer|free)\s+variables?|variables?|"
                            r"scalars?|parameters?|tables?|equations?)\b", re.I)
ENTRY_RE = re.compile(r"^\s*([A-Za-z_]\w*)\s*(\([^)]*\))?\s*(.*)$")
ALIAS_RE = re.compile(r"^\s*alias\s*\(([^)]*)\)\s*;", re.I)
DYN_RE = re.compile(r"^\s*([A-Za-z_]\w*)\s*\(([^)]*)\)\s*=\s*(yes|no)\b(.*);\s*$", re.I | re.S)
RANGE_RE = re.compile(r"^([A-Za-z_]*?)(\d+)\*\1(\d+)$")
MAX_EXPAND = 400


def expand_token(tok: str) -> list[str]:
    tok = tok.strip().strip('"')
    m = RANGE_RE.match(tok)
    if m:
        a, b = int(m.group(2)), int(m.group(3))
        if 0 <= b - a <= MAX_EXPAND:
            return [f"{m.group(1)}{i}" for i in range(a, b + 1)]
        return [tok + f" ({b - a + 1} elements)"]
    return [tok.split()[0]] if tok else []


def split_members(text: str) -> list[str]:
    """Split a member block on commas/newlines at parenthesis depth 0, treating quoted strings as
    atomic (`Aw "Tropical savanna, wet"` is one member with a description, not two)."""
    out: list[str] = []
    depth = 0
    quote: str | None = None
    buf = ""
    for ch in text:
        if quote:
            if ch == quote:
                quote = None
            buf += ch
            continue
        if ch in "\"'":
            quote = ch
            buf += ch
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch in ",\n" and depth == 0:
            if buf.strip():
                out.append(buf.strip())
            buf = ""
        else:
            buf += ch
    if buf.strip():
        out.append(buf.strip())
    return out


def parse_members(text: str) -> tuple[list[str], list[tuple[str, list[str]]]]:
    """(flat members, mapping pairs). A piece `A . (B1*B2, C)` or `A . B` is a mapping."""
    flat: list[str] = []
    pairs: list[tuple[str, list[str]]] = []
    for piece in split_members(text):
        if " . " in piece or re.search(r"\w\.\(", piece) or re.search(r"\)\.\w", piece):
            left, _, right = piece.partition(".")
            left = left.strip().strip('"')
            right = right.strip()
            if right.startswith("(") and right.endswith(")"):
                right = right[1:-1]
            members: list[str] = []
            for tok in split_members(right):
                members.extend(expand_token(tok))
            pairs.append((left.split()[0], members))
        else:
            flat.extend(expand_token(piece))
    return flat, pairs


def parse_sets_file(path: Path, root: Path) -> tuple[list[dict], list[dict]]:
    raw = read_lines(path)
    clean = strip_comments(raw)
    sets_out: list[dict] = []
    aliases: list[dict] = []
    in_sets = False
    i = 0
    while i < len(clean):
        line = clean[i]
        s = line.strip()
        if not s or is_dollar_control(s):
            i += 1
            continue
        am = ALIAS_RE.match(s)
        if am:
            aliases.append({"alias": [x.strip() for x in am.group(1).split(",")],
                            "where": f"{rel(path, root)}:{i + 1}"})
            i += 1
            continue
        if OTHER_BLOCK_RE.match(line):
            in_sets = False
        bm = SET_BLOCK_RE.match(line)
        if bm:
            in_sets = True
            line = bm.group(1)
            s = line.strip()
            if not s:
                i += 1
                continue
        if in_sets:
            em = ENTRY_RE.match(line)
            if em:
                name, dom, rest = em.group(1), (em.group(2) or "").strip("()"), em.group(3)
                # find the member block: `/ ... /` starting on this line or the following ones
                text = rest
                k = i
                while text.count("/") < 2 and k + 1 < len(clean) and k - i < 800:
                    k += 1
                    nxt = clean[k]
                    if text.count("/") == 0 and nxt.strip() and not nxt.strip().startswith("/"):
                        break  # next entry before any member block: this set has no static members
                    text += "\n" + nxt
                if text.count("/") >= 2:
                    desc = text.split("/", 1)[0].strip()
                    members_text = text.split("/", 2)[1]
                    flat, pairs = parse_members(members_text)
                    sets_out.append({"name": name, "domain": dom, "description": desc, "members": flat,
                                     "pairs": pairs, "where": f"{rel(path, root)}:{i + 1}"})
                    i = k + 1
                    continue
        if s.endswith(";"):
            in_sets = False
        i += 1
    return sets_out, aliases


def dynamic_sets(root: Path, active: dict[str, dict]) -> list[dict]:
    out: list[dict] = []
    files: list[Path] = sorted((root / "core").glob("*.gms"), key=lambda p: p.name) if (root / "core").is_dir() else []
    files.append(root / "main.gms")
    for mod in module_dirs(root):
        adir = active[mod.name]["active_dir"]
        if adir is not None:
            files.extend(sorted(adir.glob("*.gms"), key=lambda p: p.name))
    seen: set[tuple[str, str]] = set()
    for f in files:
        if not f.is_file():
            continue
        for start, text in statements(read_lines(f)):
            m = DYN_RE.match(text)
            if m and m.group(1).lower() not in ("option",):
                key = (m.group(1), f"{rel(f, root)}:{start}")
                if key in seen:
                    continue
                seen.add(key)
                out.append({"name": m.group(1), "domain": m.group(2).strip(),
                            "rule": text.strip()[:200], "where": key[1]})
    return sorted(out, key=lambda d: (d["name"], d["where"]))


def build(root: Path, active: dict[str, dict]) -> dict:
    files = [root / "core" / "sets.gms"]
    for mod in module_dirs(root):
        info = active[mod.name]
        for real in ([info["active"]] if info["active"] in info["present"] else []) + \
                [r for r in info["present"] if r != info["active"]]:
            for ph in ("sets.gms", "input.gms"):
                files.append(mod / real / ph)
    static: list[dict] = []
    aliases: list[dict] = []
    for f in files:
        if not f.is_file():
            continue
        s, a = parse_sets_file(f, root)
        parts = f.relative_to(root).parts
        status = "core" if parts[0] != "modules" else \
            ("active" if active[parts[1]]["active"] == parts[2] else "alternative")
        for x in s:
            x["status"] = status
        for x in a:
            x["status"] = status
        static.extend(s)
        aliases.extend(a)
    dyn = dynamic_sets(root, active)
    return {"static": static, "aliases": aliases, "dynamic": dyn,
            "stats": {"static": len(static), "mappings": sum(1 for x in static if x["pairs"]),
                      "aliases": len(aliases), "dynamic": len(dyn),
                      "members_total": sum(len(x["members"]) for x in static)}}


def render(data: dict) -> str:
    L = ["# Sets index (machine-generated: static sets with ranges expanded, mapping sets as pairs, "
         "aliases, and run-time DYNAMIC sets)", "",
         "`i` regions, `h` super-regions (via `supreg(h,i)`), `j` clusters (via `cell(i,j)`), `t` "
         "time steps. `h` is NOT a subset of `j`: an index written at `h` where a symbol is declared "
         "over `j` is a domain violation (GAMS error 171). Dynamic sets (`ct`, `i2`, `j2`, `ac_est`, "
         "`ac_sub`, ...) are (re)assigned at run time - their members depend on the time step; the rule "
         "and its file:line are listed.", "",
         f"Stats: {data['stats']['static']} static sets ({data['stats']['mappings']} mappings, "
         f"{data['stats']['members_total']} members), {data['stats']['aliases']} aliases, "
         f"{data['stats']['dynamic']} dynamic-set assignments.", "",
         "## Static sets", ""]
    for x in data["static"]:
        tag = "" if x["status"] in ("core", "active") else " [alternative realization]"
        dom = f"({x['domain']})" if x["domain"] else ""
        if x["pairs"]:
            L.append(f"- `{x['name']}{dom}` [{x['where']}]{tag}: {x['description']} - mapping, "
                     f"{len(x['pairs'])} left members:")
            for left, right in x["pairs"]:
                L.append(f"  - `{left}` -> {', '.join(right)}")
        else:
            L.append(f"- `{x['name']}{dom}` [{x['where']}]{tag}: {x['description']} - "
                     f"{len(x['members'])} members: {', '.join(x['members'])}")
    L.append("")
    L.append("## Aliases")
    L.append("")
    for a in data["aliases"]:
        L.append(f"- alias({', '.join(a['alias'])}) [{a['where']}]")
    L.append("")
    L.append("## Dynamic sets (assigned at run time; members depend on the time step)")
    L.append("")
    for d in data["dynamic"]:
        L.append(f"- `{d['name']}({d['domain']})` [{d['where']}]: `{d['rule']}`")
    L.append("")
    return "\n".join(L)
