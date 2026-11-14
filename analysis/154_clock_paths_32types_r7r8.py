#!/usr/bin/env python
"""154 — 32-type R7/R8→clock views (mirror of `99`).

Loads `99_relay_network_families.py` with `_clock_paths_32types_support` in
place of `_clock_network_support`, so every clock label, table path and figure
path is 32-type. The only visual override is the 32-class clock palette; the
21-type saved hemisphere palette cannot name 32 labels.
"""
import importlib.util
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_paths_32types_support as cs32  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))

# Every lane script imports this module name; substitute the 32-type proxy
# before loading `99` and its helpers.
sys.modules["_clock_network_support"] = cs32

SPEC = importlib.util.spec_from_file_location(
    "m99", Path(__file__).with_name("99_relay_network_families.py"))
m99 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m99)

ROOT = cs32.PROCESSED_RUNS / "r7r8" / "production"
LANE = cs32.CLOCK_PATHS / "R7_R8-to-clock"


def configure():
    cs32.PATH_LANE = LANE
    cs32.PATH_TABLES = LANE / "tables"
    cs32.PATH_FIGURES = LANE / "figures"
    cs32.PATH_REPORTS = LANE / "reports"
    m99.ROOT = ROOT
    m99.RECORD_TOPIC = f"{be.PRODUCER}-r7r8-relay-networks-32types"
    m99.DROCAT_NOTE = f"DROCAT {be.provenance()['drocat_sha'][:8]} clean"
    m99.cs = cs32
    colors = cs32.normalized_clock_colors()
    m99.m86.clock_color_map = lambda: colors
    m99.m86.CLOCK = set(cs32.CLOCK_TYPES)
    m99.m86.set_alpha_rules(0.01)
    m99.m89.CLOCK = set(cs32.CLOCK_TYPES)
    m99.m89.CLOCK_TYPES = list(cs32.CLOCK_TYPES)
    for d in (LANE / "tables", LANE / "figures"):
        d.mkdir(parents=True, exist_ok=True)


def main():
    configure()
    m99.main()


if __name__ == "__main__":
    main()
