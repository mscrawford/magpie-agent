#!/usr/bin/env python3
"""Locate the MAgPIE checkout this agent serves.

The scripts here used to assume the agent directory sat directly inside the checkout
(`<agent>/..`). Inside the combined repository the agent directory is one level deeper, and that
assumption points at the repository instead. Resolution order: the MAGPIE_DIR environment
variable, then, for a `start` in this repository, the model that gen/model_root.py finds (the one the user stands in
when its magpie-agent is this repository, also by a link), else the nearest directory above `start` that holds
`main.gms` and `modules/`.
Returns None when neither exists (a standalone clone with no model tree beside it).
Also: r_index_dir(), the R index's directory (`index/r/` in the combined repository).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(1, str(Path(__file__).resolve().parents[2] / "gen"))
import model_root  # noqa: E402


def magpie_root(start: Path) -> Path | None:
    env = os.environ.get("MAGPIE_DIR")
    if env:
        return Path(env).resolve()
    d = Path(start).resolve()
    if model_root.REPO in (d, *d.parents):
        root = model_root.default_root()
        return root if model_root.is_model(root) else None
    return model_root.find_magpie_root(d)


def r_index_dir() -> Path:
    """Where the R index lives: `index/r/` at the top of the combined repository, beside `index/gams/`.
    The scripts write and read it there unless a caller names another directory (gen/status.py builds
    into a temporary directory and moves the result into place)."""
    return Path(__file__).resolve().parents[2] / "index" / "r"


if __name__ == "__main__":
    r = magpie_root(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent)
    print(r if r else "not found")
    sys.exit(0 if r else 1)
