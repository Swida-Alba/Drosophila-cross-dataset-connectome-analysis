#!/usr/bin/env python
"""209 — descending DN family -> clock paths at 1 % (typed lane).

Question
    Do the seven descending DN families reach the 32 clock types, so that
    the module I/O view can treat DN as reciprocal (DN -> clock as well as
    clock -> DN)?

Inputs
    `data/clock-paths-32types/modules/census/module_scope_all.csv` (descending
    kept bodyIds) and the DROCAT type-pruned COMPLETE lane.

Outputs
    `data/processed/clock_network_32types_paths/
      clock_net_module_paths_descending_input_1pct_v1/`
      mappings/module_input_mapping.json
      scope/input/scope_common_<ds>.csv
      production/input/<ds>/route_paths_type.csv
      run_plan.csv

Rule
    Sources = the seven `descending_*` module groups; targets = the 32 clock
    types. Same module-lane gates as `103`: >=3 synapses, type-simple, exact
    realized min_ratio_adj > 1 %, top-1000 per pair, clock relays allowed.
    Discovery uses the module lane's 8-hop input cap; production uses the
    common max-Lt scope. This is a new production, not a reversal of the
    clock->DN output paths.
"""
from __future__ import annotations

import importlib.util
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402
import _clock_paths_32types_support as cs32  # noqa: E402

# `103` imports `_clock_network_support`; inject the 32-type support before it
# is loaded so its clock roster and processed-run root are the 32-type lane.
sys.modules["_clock_network_support"] = cs32

SPEC = importlib.util.spec_from_file_location(
    "m103", Path(__file__).with_name("103_module_path_runs.py"))
m103 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m103)

ROOT = (m103.cs.PROCESSED_RUNS
        / "clock_net_module_paths_descending_input_1pct_v1")
RECORD = be.PROJECT / "records" / "2026-11-03_type_mapper-descending-clock-paths"


def log(*a):
    print("[209]", *a, flush=True)


def configure():
    m103.configure(0.01)
    m103.ROOT = ROOT
    m103.MAPPINGS = ROOT / "mappings"
    m103.RUNS = ROOT / "runs"
    m103.DISCOVERY = ROOT / "discovery"
    m103.SCOPE = ROOT / "scope"
    m103.PRODUCTION = ROOT / "production"
    m103.DIRS = ("input",)


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    log(f"[209] descending -> clock paths — {datetime.now():%Y-%m-%d %H:%M:%S}")
    configure()
    _c, groups = m103.load_groups()
    descending = {g for g in groups if g.startswith("descending_")}
    if len(descending) != 7:
        raise SystemExit(f"expected 7 descending groups, got {sorted(descending)}")
    m103.INPUT_MODULES = descending
    m103.OUTPUT_MODULES = set()
    log(f"[209] source groups: {sorted(descending)}")
    log(f"[209] root: {ROOT}")
    m103.stage_mappings(groups)
    m103.stage_discover(groups)
    m103.stage_scope(groups)
    m103.stage_produce(groups)
    be.write_provenance(RECORD)
    log("[209] DONE")


if __name__ == "__main__":
    main()
