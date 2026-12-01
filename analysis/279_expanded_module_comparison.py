#!/usr/bin/env python
"""279 — expanded-module cross-volume audit and mapper coverage.

Question
    Are the eight top-level expanded modules comparable across FAFB/MCNS/BANC,
    which native types are canonically mapped, where do CX/VNC/SEZ overlap the
    published seven-module lane, and do the new module types sit in their
    expected ROIs?

How
    Read 277/278's inventory, scope, matrix, partner and region-share tables.
    Reuse the strict mapper snapshot used by 271. CX/VNC/SEZ validation uses the
    same per-neuron region shares that selected the types (GNG is the SEZ proxy).
    No connectivity is recomputed.

Outputs
    data/sub_brain_regional_expanded/tables/
        09_module_cross_volume.csv
        09_module_matrix_similarity.csv
        09_module_partner_conservation.csv
        10_module_type_canonical.csv
        11_module_region_check.csv
        12_module_mapper_coverage.csv
        13_expanded_overlap_audit.csv
    records/2026-11-16_expanded-region-modules/run_manifest_279.json
"""
from __future__ import annotations

import itertools
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()
from comparison.threshold_alignment import (  # noqa: E402
    jaccard, rank_similarity)

OUT = be.PROJECT / "data" / "sub_brain_regional_expanded"
TABLES = OUT / "tables"
PROC = be.PROCESSED / "sub_brain_regional_expanded"
RECORD = be.PROJECT / "records" / "2026-11-16_expanded-region-modules"
MODULES = ["optic", "MB", "clock", "LH", "AL", "CX", "VNC", "SEZ"]
DATASETS = ["FAFB", "MCNS", "BANC"]
NEW_MODULES = ["CX", "VNC", "SEZ"]
OLD_TABLE = be.PROJECT / "data" / "sub_brain_regional" / "tables"


def canonical_key(mapping, vol, native_type):
    if native_type is None:
        return f"{vol}::None", "unmapped", "dataset_local"
    sub = mapping[(mapping.volume == vol)
                  & (mapping.native_type == str(native_type))]
    if sub.empty:
        return f"{vol}::{native_type}", "unmapped", "dataset_local"
    r = sub.iloc[0]
    return str(r.canonical_key), str(r.mapper_status), str(r.canonical_scope)


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    scope = pd.read_csv(TABLES / "03_module_scope.csv")
    inv = pd.read_csv(TABLES / "02_module_type_inventory.csv")
    inv = inv[inv.module.isin(MODULES) & (inv.n_neurons > 0)].copy()
    mapping = pd.read_csv(
        be.PROJECT / "data" / "global_dataset_comparison" / "tables" /
        "mapping_native_types.csv")
    scope.to_csv(TABLES / "09_module_cross_volume.csv", index=False)

    # Matrix similarity.
    mats = {}
    for vol in DATASETS:
        m = pd.read_csv(TABLES / f"07_module_matrix_{vol}.csv")
        mats[vol] = {(r.source_module, r.target_module): float(r.weight)
                     for r in m.itertuples()}
    rows = []
    for a, b in itertools.combinations(DATASETS, 2):
        wa, wb = mats[a], mats[b]
        keys = set(wa) & set(wb)
        nza = {k for k in keys if wa[k] > 0}
        nzb = {k for k in keys if wb[k] > 0}
        rows.append({
            "volume_a": a, "volume_b": b,
            "cells_a_nonzero": len(nza), "cells_b_nonzero": len(nzb),
            "shared_nonzero_cells": len(nza & nzb),
            "jaccard_nonzero_cells": jaccard(nza, nzb),
            "rank_similarity": rank_similarity(wa, wb),
            "total_weight_a": sum(wa.values()),
            "total_weight_b": sum(wb.values()),
        })
    pd.DataFrame(rows).to_csv(
        TABLES / "09_module_matrix_similarity.csv", index=False)

    # Canonical module types and mapper status coverage.
    canon = []
    for vol in DATASETS:
        for module in MODULES:
            sub = inv[(inv.volume == vol) & (inv.module == module)]
            for r in sub.itertuples(index=False):
                if module == "clock":
                    key, status, cscope = r.module_type, "clock32", "clock32"
                else:
                    key, status, cscope = canonical_key(
                        mapping, vol, r.native_type)
                canon.append({
                    "volume": vol, "module": module,
                    "module_type": r.module_type, "native_type": r.native_type,
                    "n_neurons": r.n_neurons, "canonical_key": key,
                    "mapper_status": status, "canonical_scope": cscope,
                })
    canon_df = pd.DataFrame(canon)
    canon_df.to_csv(TABLES / "10_module_type_canonical.csv", index=False)
    cov_rows = []
    for (vol, module), sub in canon_df.groupby(["volume", "module"]):
        vc = sub.mapper_status.value_counts().to_dict()
        cov_rows.append({
            "volume": vol, "module": module,
            "n_types": int(sub.native_type.nunique()),
            "canonical_keys": int(sub.canonical_key.nunique()),
            "clock32": vc.get("clock32", 0),
            "mapped": vc.get("mapped", 0),
            "native": vc.get("native", 0),
            "evidence_only": vc.get("evidence_only", 0),
            "conflict": vc.get("conflict", 0),
            "unmapped": vc.get("unmapped", 0),
        })
    cov = pd.DataFrame(cov_rows)
    fill = pd.MultiIndex.from_product(
        [DATASETS, MODULES], names=["volume", "module"]).to_frame(index=False)
    cov = fill.merge(cov, on=["volume", "module"], how="left").fillna(
        {"n_types": 0, "canonical_keys": 0, "clock32": 0, "mapped": 0,
         "native": 0, "evidence_only": 0, "conflict": 0, "unmapped": 0})
    cov.to_csv(TABLES / "12_module_mapper_coverage.csv", index=False)

    # Partner conservation.
    mp = {(r.volume, r.native_type): (r.canonical_key, r.mapper_status)
          for r in mapping.itertuples(index=False)}
    partner_sets = {}
    for vol in DATASETS:
        for direction, fname in (("upstream", "05_upstream"),
                                 ("downstream", "06_downstream")):
            d = pd.read_csv(TABLES / f"{fname}_edges_{vol}.csv")
            for r in d.itertuples(index=False):
                if r.partner_module == "clock":
                    key, status = r.partner_type, "clock32"
                elif r.partner_module == "untyped":
                    key, status = r.partner_type, "untyped"
                else:
                    key, status = mp.get(
                        (vol, r.partner_type),
                        (f"{vol}::{r.partner_type}", "unmapped"))
                bucket = partner_sets.setdefault(
                    (vol, r.module, direction), {})
                bucket[(key, status)] = bucket.get((key, status), 0) + int(
                    r.weight)
    rows = []
    for module in MODULES:
        for direction in ("upstream", "downstream"):
            for a, b in itertools.combinations(DATASETS, 2):
                wa = partner_sets.get((a, module, direction), {})
                wb = partner_sets.get((b, module, direction), {})
                if not wa or not wb:
                    continue
                aga, agb = {}, {}
                for (key, _), weight in wa.items():
                    aga[key] = aga.get(key, 0) + weight
                for (key, _), weight in wb.items():
                    agb[key] = agb.get(key, 0) + weight
                ka, kb = set(aga), set(agb)
                rows.append({
                    "module": module, "direction": direction,
                    "volume_a": a, "volume_b": b,
                    "partners_a": len(ka), "partners_b": len(kb),
                    "shared_partners": len(ka & kb),
                    "jaccard": jaccard(ka, kb),
                    "rank_similarity": rank_similarity(aga, agb),
                    "unmapped_a": sum(1 for k in wa if k[1] in
                                      ("unmapped", "evidence_only", "conflict")),
                    "unmapped_b": sum(1 for k in wb if k[1] in
                                      ("unmapped", "evidence_only", "conflict")),
                })
    pd.DataFrame(rows).to_csv(
        TABLES / "09_module_partner_conservation.csv", index=False)

    # Region validation for the new modules, old rows copied for the old five.
    region_rows = []
    old = pd.read_csv(OLD_TABLE / "11_module_region_check.csv")
    old = old[old.module.isin(["optic", "MB", "clock", "LH", "AL"])]
    region_rows += old.to_dict("records")
    for vol in DATASETS:
        a = pl.read_parquet(
            PROC / f"module_assignments_expanded_{vol}.parquet")
        a = a.filter(pl.col("module").is_in(NEW_MODULES))
        for module in NEW_MODULES:
            sub = a.filter(pl.col("module") == module)
            col = f"{module.lower()}_share"
            for r in (sub.group_by("module_type").agg(
                    pl.len().alias("n_neurons"),
                    pl.col(col).mean().alias("expected_share"),
                    (pl.col(col) >= 0.5).mean().alias("frac_region_major"))
                    .sort("module_type").iter_rows(named=True)):
                region_rows.append({
                    "volume": vol, "module": module,
                    "module_type": r["module_type"],
                    "n_neurons": r["n_neurons"],
                    "total_synapses": None, "expected_synapses": None,
                    "expected_share": float(r["expected_share"]),
                    "status": ("ok" if r["frac_region_major"] >= 0.5
                               else "low"),
                    "frac_region_major": float(r["frac_region_major"]),
                })
    pd.DataFrame(region_rows).to_csv(
        TABLES / "11_module_region_check.csv", index=False)

    # Overlap audit against the old seven-module lane.
    overlap_rows = []
    for vol in DATASETS:
        a = pl.read_parquet(
            PROC / f"module_assignments_expanded_{vol}.parquet")
        for module in NEW_MODULES:
            sub = a.filter(pl.col("module") == module)
            for old_mod in ["FB", "EB", "optic", "MB", "clock", "LH", "AL"]:
                n = int(sub.filter(pl.col("old_module") == old_mod).height)
                if n:
                    overlap_rows.append({
                        "volume": vol, "new_module": module,
                        "old_module": old_mod, "n_bodyIds": n,
                    })
        for m1, m2 in itertools.combinations(NEW_MODULES, 2):
            n = int(a.filter(pl.col("module").is_in([m1, m2]))
                    .group_by("bodyId").agg(pl.len().alias("n"))
                    .filter(pl.col("n") > 1).height)
            overlap_rows.append({
                "volume": vol, "new_module": f"{m1}+{m2}",
                "old_module": "", "n_bodyIds": n,
            })
    pd.DataFrame(overlap_rows).to_csv(
        TABLES / "13_expanded_overlap_audit.csv", index=False)

    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/279_expanded_module_comparison.py",
        "modules": MODULES,
        "canonical_rows": len(canon),
        "partner_conservation_rows": len(rows),
        "region_rows": len(region_rows),
        "overlap_rows": len(overlap_rows),
        "gates": {
            "vnc_absent_FAFB": bool(
                scope.query("volume == 'FAFB' and module == 'VNC'")[
                    "n_neurons"].iloc[0] == 0),
            "cx_contains_fb_eb": bool(
                any(r["new_module"] == "CX" and r["old_module"] in ("FB", "EB")
                    and r["n_bodyIds"] > 0 for r in overlap_rows)),
        },
        "outputs": sorted([p.name for p in TABLES.glob("*.csv")]),
    }
    (RECORD / "run_manifest_279.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print("[279] done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
