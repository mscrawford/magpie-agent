#!/usr/bin/env python3
"""Locate the MAgPIE checkout this agent serves.

The scripts here used to assume the agent directory sat directly inside the checkout
(`<agent>/..`). Inside the combined repository the agent directory is one level deeper, and that
assumption points at the repository instead. Resolution order: the MAGPIE_DIR environment
variable, then the nearest directory above `start` that holds `main.gms` and `modules/`.
Returns None when neither exists (a standalone clone with no model tree beside it).
Also: r_index_dir(), the R index's directory (`index/r/` in the combined repository).
"""
from __future__ import annotations

import os
from pathlib import Path


def magpie_root(start: Path) -> Path | None:
    env = os.environ.get("MAGPIE_DIR")
    if env:
        return Path(env).resolve()
    d = Path(start).resolve()
    for cand in (d, *d.parents):
        if (cand / "main.gms").is_file() and (cand / "modules").is_dir():
            return cand
    return None


def r_index_dir() -> Path:
    """Where the R index lives: `index/r/` at the top of the combined repository, beside `index/gams/`.
    The scripts write and read it there unless a caller names another directory (gen/status.py builds
    into a temporary directory and moves the result into place)."""
    return Path(__file__).resolve().parents[2] / "index" / "r"


if __name__ == "__main__":
    import sys
    r = magpie_root(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent)
    print(r if r else "not found")
    sys.exit(0 if r else 1)
