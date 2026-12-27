"""gams_index.inputs - the input inventory, in two halves keyed by two different things.

Half 1 (SHA-keyed, gate-able): the tracked `modules/XX/input/files` and `modules/XX/REAL/input/files`
lists - which input files each module expects. Half 2 (keyed by the INPUT REVISION, not the SHA):
the header of each file that is actually on disk - `* description:`, `* unit:`, `* origin:` (the
madrat call that produced it). Input data are not in git (0 tracked `.cs3` on 2c02843ec; they are
downloaded per `cfg$input` in config/default.cfg, bumped without any module change), so half 2 can
only be regenerated from a checkout with downloaded inputs and is stamped "as of <revision>"
(audit L5-2). A file listed but absent is reported as such; a file absent on disk may still be a
run-start product (see the regeneration product).
"""
from __future__ import annotations

import re
from pathlib import Path

from .common import module_dirs, read_lines, rel

INPUT_RE = re.compile(r'^\s*cfg\$input\s*<-\s*c\((.*)$')
KV_RE = re.compile(r'(\w+)\s*=\s*"([^"]+)"')
HEADER_KEYS = ("description", "unit", "origin", "creation date")


def input_revision(root: Path) -> dict[str, str]:
    cfg = root / "config" / "default.cfg"
    if not cfg.is_file():
        return {}
    lines = read_lines(cfg)
    for i, line in enumerate(lines):
        m = INPUT_RE.match(line)
        if m:
            text = m.group(1)
            k = i
            while text.count("(") + 1 > text.count(")") and k + 1 < len(lines):
                k += 1
                text += " " + lines[k]
            return dict(KV_RE.findall(text))
    return {}


def header_of(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if path.suffix.lower() in (".mz", ".gdx", ".rds", ".rdata", ".zip", ".tgz", ".nc"):
        return out
    try:
        with path.open(encoding="utf-8", errors="replace") as fh:
            for _ in range(8):
                line = fh.readline()
                if not line.startswith("*"):
                    break
                body = line[1:].strip()
                for key in HEADER_KEYS:
                    if body.lower().startswith(key + ":"):
                        out[key] = body[len(key) + 1:].strip()
    except OSError:
        pass
    return out


def build(root: Path, active: dict[str, dict]) -> dict:
    rev = input_revision(root)
    mods: list[dict] = []
    n_listed = n_present = n_origin = 0
    for mod in module_dirs(root):
        lists: list[dict] = []
        cands = [mod / "input" / "files"] + [mod / r / "input" / "files" for r in active[mod.name]["present"]]
        for lf in cands:
            if not lf.is_file():
                continue
            entries: list[dict] = []
            for line in read_lines(lf):
                name = line.strip()
                if not name or name.startswith("*"):
                    continue
                f = lf.parent / name
                present = f.is_file()
                hdr = header_of(f) if present else {}
                n_listed += 1
                n_present += present
                n_origin += "origin" in hdr
                entries.append({"file": name, "present": present, **hdr})
            lists.append({"list": rel(lf, root), "files": entries})
        mods.append({"module": mod.name, "lists": lists})
    return {"input_revision": rev, "modules": mods,
            "stats": {"listed": n_listed, "present_on_disk": n_present, "with_origin": n_origin}}


def render(data: dict) -> str:
    rev = data["input_revision"]
    L = ["# Input inventory (machine-generated)", "",
         "Half 1 - which files each module lists as required (tracked `input/files`, keyed to the "
         "MAgPIE commit). Half 2 - what the file on disk says about itself (`description`, `unit`, "
         "`origin` = the madrat call that produced it), keyed to the INPUT REVISION below, not to the "
         "commit: input archives are downloaded at run start and bumped independently of the code. "
         "Values inside the files are not shown. A listed file that is absent here may be regenerated "
         "at run start (see the regeneration product) or simply not downloaded in this checkout.", "",
         "Input revision (config/default.cfg `cfg$input`): " +
         ("; ".join(f"`{k}` = `{v}`" for k, v in rev.items()) if rev else "not found"), "",
         f"Stats: {data['stats']['listed']} listed files, {data['stats']['present_on_disk']} present on disk, "
         f"{data['stats']['with_origin']} with an `origin:` header.", ""]
    for m in data["modules"]:
        if not m["lists"]:
            continue
        L.append(f"## {m['module']}")
        L.append("")
        for lst in m["lists"]:
            L.append(f"### {lst['list']}")
            L.append("")
            for f in lst["files"]:
                if not f["present"]:
                    L.append(f"- `{f['file']}` - NOT on disk in this checkout")
                    continue
                parts = [f"- `{f['file']}`"]
                if f.get("description"):
                    parts.append(f"{f['description']}")
                if f.get("unit"):
                    parts.append(f"unit: {f['unit']}")
                if f.get("origin"):
                    parts.append(f"origin: `{f['origin'][:220]}`")
                L.append(" | ".join(parts))
            L.append("")
    return "\n".join(L)
