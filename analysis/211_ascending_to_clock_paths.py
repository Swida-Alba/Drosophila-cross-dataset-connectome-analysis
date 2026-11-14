#!/usr/bin/env python
"""211 — ascending neuron (AN) module paths to and from the 32 clock types.

Question
    Which all-ACh typed paths connect the ascending-neuron module to the 32
    clock types — AN -> clock and clock -> AN — and how many survive as exact
    FAFB+MCNS shared paths?

Inputs
    neuron_indexes/<ds>/neuron_index.parquet (DROCAT)
    The 32-type clock label map and the module-lane typed pipeline.

Outputs
    data/processed/clock_network_32types_paths/
      clock_net_module_paths_AN_1pct_v1/{mappings,runs,discovery,scope,production}
    data/clock-paths-32types/ascending/1pct/tables/AN_scope.csv
    records/2026-11-03_type_mapper-ascending-clock-paths/

Rule
    AN = every neuron whose superclass label contains "ascending":
    FAFB `super_class == "ascending"`; MCNS `superclass` in
    {ascending_neuron, sensory_ascending, efferent_ascending,
    sensory_ascending_tbc}; BANC `super_class` in {ascending,
    sensory_ascending, ascending_visceral_circulatory}. Both directions run
    through `103`'s module lane: >=3 synapses, type-simple, exact realized
    min_ratio_adj > 1 %, top-1000 per pair, input with clock relays allowed,
    output with no relay-through-target, common max-Lt scope.
"""
from __future__ import annotations

import importlib.util
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402
import _clock_paths_32types_support as cs32  # noqa: E402

# `103` imports `_clock_network_support`; inject the 32-type support first.
sys.modules["_clock_network_support"] = cs32

SPEC = importlib.util.spec_from_file_location(
    "m103", Path(__file__).with_name("103_module_path_runs.py"))
m103 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m103)

ROOT = cs32.PROCESSED_RUNS / "clock_net_module_paths_AN_1pct_v1"
OUT = cs32.CLOCK_PATHS / "ascending" / "1pct"
RECORD = be.PROJECT / "records" / "2026-11-03_type_mapper-ascending-clock-paths"
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
         "BANC": "banc_v888"}
GROUP = "AN"


def log(*a):
    print("[211]", *a, flush=True)


def configure():
    m103.configure(0.01)
    m103.ROOT = ROOT
    m103.MAPPINGS = ROOT / "mappings"
    m103.RUNS = ROOT / "runs"
    m103.DISCOVERY = ROOT / "discovery"
    m103.SCOPE = ROOT / "scope"
    m103.PRODUCTION = ROOT / "production"
    m103.DIRS = ("input", "output")
    m103.INPUT_MODULES = {GROUP}
    m103.OUTPUT_MODULES = {GROUP}


def an_scope():
    rows = []
    for lab, ds in SAFES.items():
        path = (be.DROCAT / "neuron_indexes" / ds
                / "neuron_index.parquet")
        idx = pd.read_parquet(path)
        col = "super_class" if "super_class" in idx.columns else "superclass"
        sup = idx[col].astype(str)
        if lab == "FAFB":
            mask = sup.eq("ascending")
        else:
            mask = sup.str.contains("ascending", case=False, na=False)
        part = pd.DataFrame({
            "dataset": lab,
            "bodyId": idx.loc[mask, "bodyId"].astype(str),
            "native_type": idx.loc[mask, "type"].astype(str),
            "superclass": sup[mask],
        })
        if part.bodyId.duplicated().any():
            raise SystemExit(f"[211] duplicate bodyIds in {lab}")
        rows.append(part)
        log(f"{lab}: {len(part):,} ascending neurons, "
            f"{part.native_type.nunique():,} native types")
    return pd.concat(rows, ignore_index=True)


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    (OUT / "tables").mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    log(f"[211] ascending module paths — {datetime.now():%Y-%m-%d %H:%M:%S}")
    configure()
    scope = an_scope()
    groups = {GROUP: {lab: sorted(scope.loc[scope.dataset == lab, "bodyId"])
                      for lab in SAFES}}
    counts = {lab: len(groups[GROUP][lab]) for lab in SAFES}
    if not all(counts.values()):
        raise SystemExit(f"[211] empty AN group in a volume: {counts}")
    log(f"[211] AN group sizes: {counts}")
    scope.to_csv(OUT / "tables" / "AN_scope.csv", index=False)
    m103.stage_mappings(groups)
    m103.stage_discover(groups)
    m103.stage_scope(groups)
    m103.stage_produce(groups)
    m103.gate_production(groups)
    be.write_provenance(RECORD)
    log("[211] DONE")


if __name__ == "__main__":
    main()
