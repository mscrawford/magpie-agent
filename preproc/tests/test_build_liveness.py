#!/usr/bin/env python3
"""Unit tests for build_liveness.py: file -> caller-function identity.

Locks the pipeline-audit round-2 R2-2 fix: build_file_to_caller maps a
source file to the full*/calc* function it DEFINES (functions.json's parsed
`name`), not the file stem. A file whose stem differs from the defined name
would otherwise bucket its outgoing BFS edges under a key no production root
or callee looks up, stranding them.

Source-free: build_file_to_caller takes the functions list as an argument,
so this test needs no .cache/sources/ and carries no renv.lock SHA lock
(unlike the smoke F-fixtures).

Run: python3 tests/test_build_liveness.py   (exit 0 = all pass)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from build_liveness import build_file_to_caller  # noqa: E402

passed = 0
failed = 0


def check(desc, cond):
    global passed, failed
    if cond:
        print(f"  PASS: {desc}")
        passed += 1
    else:
        print(f"  FAIL: {desc}")
        failed += 1


def fn(name, type_, source_file):
    return {"name": name, "type": type_, "source_file": source_file}


print("test_build_liveness.py")
print()
print("[R2-2] build_file_to_caller -- file maps to defined name, not stem")

# Stem-vs-name mismatch, single definition: mrland/R/SOMexogenous.R defines
# calcSOMexogenous. The file must map to the parsed name. Under the old
# stem-based code the stem `SOMexogenous` failed the full/calc filter, so the
# file's calcOutput calls were bucketed nowhere.
check("single-def stem!=name maps to the defined name (calcSOMexogenous)",
      build_file_to_caller(
          [fn("calcSOMexogenous", "calc", "mrland/R/SOMexogenous.R")])
      == {"mrland/R/SOMexogenous.R": "calcSOMexogenous"})

# Case-only mismatch: fullMADRATtoLPJml.R defines fullMADRATTOLPJML.
check("case-mismatch file maps to the defined name (fullMADRATTOLPJML)",
      build_file_to_caller(
          [fn("fullMADRATTOLPJML", "full",
              "mrvalidation/R/fullMADRATtoLPJml.R")])
      == {"mrvalidation/R/fullMADRATtoLPJml.R": "fullMADRATTOLPJML"})

# Botched upstream rename: calcValidPriceLand is defined in TWO files. Each
# file maps to the (same) parsed name; the two files stay distinguishable.
check("both files of a duplicated name map to that name",
      build_file_to_caller([
          fn("calcValidPriceLand", "calc",
             "mrvalidation/R/calcValidLandPrice.R"),
          fn("calcValidPriceLand", "calc",
             "mrvalidation/R/calcValidPriceLand.R"),
      ]) == {"mrvalidation/R/calcValidLandPrice.R": "calcValidPriceLand",
             "mrvalidation/R/calcValidPriceLand.R": "calcValidPriceLand"})

# Multi-def file (mrdrivers packs several calc* per file): the stem-matching
# function is the primary entry point and is chosen, reproducing the prior
# stem-based bucketing for these files.
check("multi-def file maps to the stem-matching primary (calcPopulationPast)",
      build_file_to_caller([
          fn("calcPopulationPast", "calc",
             "mrdrivers/R/calcPopulationPast.R"),
          fn("calcLabourPast", "calc", "mrdrivers/R/calcPopulationPast.R"),
          fn("calcUrbanPast", "calc", "mrdrivers/R/calcPopulationPast.R"),
      ]) == {"mrdrivers/R/calcPopulationPast.R": "calcPopulationPast"})

# Multi-def file with NO stem match: fall back to the first defined name
# (parse order, the file's main function).
check("multi-def file, no stem match, falls back to first defined name",
      build_file_to_caller([
          fn("calcAlpha", "calc", "mrxyz/R/calcWrapper.R"),
          fn("calcBeta", "calc", "mrxyz/R/calcWrapper.R"),
      ]) == {"mrxyz/R/calcWrapper.R": "calcAlpha"})

# Non-full/calc functions (tool*/read*/convert*) define no BFS caller node
# and must be absent from the map.
check("non-full/calc functions are excluded from the map",
      build_file_to_caller([
          fn("readFAO", "read", "mrcommons/R/readFAO.R"),
          fn("toolFoo", "tool", "madrat/R/toolFoo.R"),
          fn("convertFAO", "convert", "mrcommons/R/convertFAO.R"),
      ]) == {})

# An entry missing source_file (an older index) is skipped, not crashed on.
check("entry without source_file is skipped gracefully",
      build_file_to_caller([{"name": "calcFoo", "type": "calc"}]) == {})

# The R index products live in index/r/ (build_liveness.INDEX_DIR); a docstring or message that names
# index/<product>.json points the reader at a file that does not exist (index/boundary.json, 2026-11-04).
import re  # noqa: E402
_src = (Path(__file__).resolve().parent.parent / "scripts" / "build_liveness.py").read_text(encoding="utf-8")
_wrong = sorted(set(re.findall(r"(?<![\w/])index/(?!r/)[\w.]+\.json", _src)))
check("build_liveness.py names the R index products under index/r/, never index/<product>.json "
      f"(found: {_wrong})", _wrong == [])

print()
print(f"{passed} passed, {failed} failed")
sys.exit(0 if failed == 0 else 1)
