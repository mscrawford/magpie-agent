"""gams_index.rolemap - the interface-variable role map, whole-variable AND per-slice.

Whole-variable roles (DECLARED in / POPULATED by / READ by) come from the agent repo's own
checker `rolemap_lib/check_attribution_omissions.py --dump-rolemap` (Check 31-34's engine); the
per-slice map from its `build_slice_role_map()` (the raw argument tuples each module writes or
reads - `vm_land(j2,"secdforest")` vs `vm_land(j2,"urban")`), which is what "which modules populate
the URBAN slice of vm_carbon_stock" needs (audit L2-9; MANDATE 18's per-slice corollary). Both are
run as subprocesses with MAGPIE_DIR pointed at the tree being indexed.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve()
REPO_DEFAULT = HERE.parents[2]


ENGINE = ("check_attribution_omissions.py", "check_gams_variables.py", "check_consumer_attribution.py",
          "check_attribution_prose.py", "gams_slices.py", "check_set_members.py")


def engine_dir(agent_root: Path, search: list[Path] | None = None) -> Path:
    """The role-map engine is six modules that import one another and must travel together. They are
    looked up next to this package first, then in the agent tree's scripts/ (their home while the
    documentation checkers that share them still exist). A missing engine is an error: an empty role
    map written with exit 0 reads as "no interface variables"."""
    for cand in (search if search is not None else [HERE.parent / "rolemap_lib", agent_root / "scripts"]):
        if all((cand / n).is_file() for n in ENGINE):
            return cand
    raise RuntimeError("role-map engine not found. It needs these six files together in "
                       "gen/gams_index/rolemap_lib/ or in the agent tree's scripts/: " + ", ".join(ENGINE))


def build(root: Path, active: dict[str, dict], ctx: dict | None = None) -> dict:
    agent_root = Path((ctx or {}).get("agent_root") or REPO_DEFAULT)
    lib = engine_dir(agent_root, (ctx or {}).get("lib_search"))
    env = dict(os.environ, MAGPIE_DIR=str(root))
    with tempfile.TemporaryDirectory() as td:
        outp = Path(td) / "rolemap.json"
        subprocess.run([sys.executable, str(lib / "check_attribution_omissions.py"), "--dump-rolemap", "--out", str(outp)],
                       check=True, capture_output=True, cwd=str(lib.parent), env=env)
        whole = json.loads(outp.read_text(encoding="utf-8"))
    code = ("import sys, json; sys.path.insert(0, sys.argv[1]); import check_attribution_omissions as c; "
            "print(json.dumps(c.build_slice_role_map(), sort_keys=True))")
    p = subprocess.run([sys.executable, "-c", code, str(lib)], check=True, capture_output=True, text=True,
                       cwd=str(lib.parent), env=env)
    slices = json.loads(p.stdout)
    return {"whole": whole, "slices": slices,
            "stats": {"variables": len(whole), "sliced": len(slices)}}


def _fmt_slices(sl: list) -> str:
    seen: list[str] = []
    for t in sl:
        s = "(" + ",".join(str(x) for x in t) + ")"
        if s not in seen:
            seen.append(s)
    return "; ".join(seen[:8]) + (" ..." if len(seen) > 8 else "")


def render(data: dict) -> str:
    L = ["# Role map (machine-generated: interface variables - DECLARED in / POPULATED by / READ by, "
         "whole-variable and per-slice)", "",
         "An interface variable has three roles that are routinely conflated: DECLARED (the line in a "
         "module's declarations.gms), POPULATED (assigned on an equation left-hand side or via .fx; a .l, .lo "
         "or .up write is not counted: see bounds_index) "
         "and READ (on a right-hand side). Different SLICES can have different owners: the per-slice "
         "rows list the raw index tuples each module writes or reads. A module absent from populated_by "
         "does not populate it; a parameter with no populated_by is exogenous (input data).", ""]
    L.append(f"Stats: {data['stats']['variables']} interface variables; {data['stats']['sliced']} with per-slice detail.")
    L.append("")
    for var in sorted(data["whole"]):
        w = data["whole"][var]
        L.append(f"### `{var}`")
        L.append(f"- declared in: {w.get('declared_in')}; populated by: {', '.join(w.get('populated_by', [])) or 'nobody (exogenous)'}; "
                 f"read by: {', '.join(w.get('read_by', [])) or 'nobody'}")
        sl = data["slices"].get(var, {})
        for mod in sorted(sl):
            roles = sl[mod]
            pop = roles.get("POPULATE", [])
            rd = roles.get("READ", [])
            parts = []
            if pop:
                parts.append(f"populates {_fmt_slices(pop)}")
            if rd:
                parts.append(f"reads {_fmt_slices(rd)}")
            if parts:
                L.append(f"  - module {mod}: " + "; ".join(parts))
        L.append("")
    return "\n".join(L)
