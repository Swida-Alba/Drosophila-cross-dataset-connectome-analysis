#!/usr/bin/env python
"""163 — all-module FM shared networks at 1/3/5 %, exact native types.

Confirmed design (2026-10-31):
    * exact native-type nodes (`<module>::<canonical type>`),
    * the current 38 module-direction pairs (18 input / 20 output),
    * explicit empty-state pages when no FAFB+MCNS shared type path exists,
    * one unified 1 % type-level production with a union group scope;
      3 % and 5 % are filtered views, gated against the stored 3 % paths.

Stages
    scope    build a union group scope for audit/reference
    produce  run only the nine missing 1 % dense/CAPA groups at 1 % (--confirm)
    gate     assert every stored 3 % shared type path is in the 1 % set
    direct   BANC direct-edge support for all module-clock edges
    render   114 pages/tables at 1/3/5 %, including empty states
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_paths_32types_support as cs32  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
sys.modules["_clock_network_support"] = cs32

UNION_GROUP = (cs32.PROCESSED_RUNS / "clock_net_module_paths_1pct_union_v1")
OLD_GROUP_1 = cs32.PROCESSED_RUNS / "clock_net_module_paths_1pct_v1"
OLD_GROUP_3 = cs32.PROCESSED_RUNS / "clock_net_module_paths_3pct_v1"
DENSE_IN = cs32.PROCESSED_RUNS / "clock_net_module_type_paths_1pct_dense_in_1pctscope_v1"
CAPA_OUT = cs32.PROCESSED_RUNS / "clock_net_module_type_paths_1pct_capa_out_v1"
OLD_TYPE_3 = cs32.PROCESSED_RUNS / "clock_net_module_type_paths_3pct_v1"
LANE = cs32.CLOCK_PATHS / "modules" / "fm_shared_all"
TABLES = LANE / "tables"
FIGS = LANE / "figures"
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
         "BANC": "banc_v888"}
LABELS = list(SAFES)
THRESHOLDS = (0.01, 0.03, 0.05)
DIRECTIONS = ("input", "output")


def log(*a):
    print(*a, flush=True)


def union_scope_table(a, b):
    """Per pair: max Lt/max_hops; validation_cap if either side has a path."""
    cols = list(a.columns) if not a.empty else list(b.columns)
    both = pd.concat([a, b], ignore_index=True, sort=False)
    both = both[both["source_type"].notna() & both["target_type"].notna()]
    rows = []
    for key, g in both.groupby(["source_type", "target_type"], sort=False):
        lt = pd.to_numeric(g["Lt"], errors="coerce").max()
        hops = pd.to_numeric(g["max_hops"], errors="coerce").max()
        status = ("validation_cap"
                  if lt is not None and not pd.isna(lt) else "no_path")
        rec = g.iloc[0].to_dict()
        rec.update({"source_type": key[0], "target_type": key[1],
                    "Lt": (None if pd.isna(lt) else lt),
                    "max_hops": (None if pd.isna(hops) else hops),
                    "status": status})
        rows.append(rec)
    return pd.DataFrame(rows, columns=cols)


def stage_scope():
    for base in ("input", "output"):
        for lab, safe in SAFES.items():
            a = pd.read_csv(OLD_GROUP_1 / "scope" / base /
                            f"scope_common_{safe}.csv")
            b = pd.read_csv(OLD_GROUP_3 / "scope" / base /
                            f"scope_common_{safe}.csv")
            out = union_scope_table(a, b)
            path = UNION_GROUP / "scope" / base / f"scope_common_{safe}.csv"
            path.parent.mkdir(parents=True, exist_ok=True)
            out.to_csv(path, index=False)
            log(f"[163] union scope {base}/{lab}: {len(out)} pairs "
                f"({int((out.status == 'no_path').sum())} no_path)")
    (UNION_GROUP / "scope").mkdir(parents=True, exist_ok=True)
    (UNION_GROUP / "README.md").write_text(
        "# union group scope\n\n"
        "Per pair, `Lt = max(Lt_1pct, Lt_3pct)` and "
        "`max_hops = max(max_hops_1pct, max_hops_3pct)`, so the unified 1 % "
        "type-level production is a superset of the stored 1 % and 3 % "
        "scope universes. Used by `analysis/163_module_fm_shared_all.py`.\n")


def stage_produce():
    spec = importlib.util.spec_from_file_location(
        "m105", Path(__file__).with_name("105_module_type_paths.py"))
    m105 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m105)
    m105.cs.write_record = lambda *a, **k: None
    jobs = [
        (DENSE_IN, "input",
         "EB,FB,dopamine,octopamine_tyramine,other_peptidergic,serotonin,"
         "thermo_hygro,visceral"),
        (CAPA_OUT, "output_nondesc", "secretory_CAPA"),
    ]
    old_argv = sys.argv
    try:
        for root, direction, modules in jobs:
            sys.argv = [
                "105_module_type_paths.py",
                "--threshold", "0.01",
                "--group-root", str(OLD_GROUP_1),
                "--root", str(root),
                "--stage", "all",
                "--direction", direction,
                "--modules", modules,
            ]
            m105.main()
    finally:
        sys.argv = old_argv


def main():
    ap = argparse.ArgumentParser(description="module FM shared all")
    ap.add_argument("--stage", required=True,
                    choices=["scope", "produce"])
    ap.add_argument("--confirm", action="store_true")
    args = ap.parse_args()
    log(f"[163] {args.stage} — {datetime.now():%Y-%m-%d %H:%M:%S}")
    if args.stage == "scope":
        stage_scope()
    else:
        if not args.confirm:
            raise SystemExit("production requires --confirm")
        stage_produce()


if __name__ == "__main__":
    main()
