#!/usr/bin/env python
"""271 — cross-volume module summary, canonical types and ROI validation.

Question
    Are the six module-level patterns consistent across volumes, which native
    module types are canonically comparable, and do the module types sit in
    their expected neuropils?

How
    Read the 270 module scope/partner tables. Compare module matrices and
    partner sets pairwise. Map native module types through strict
    `mapping_native_types.csv`. For ROI validation, aggregate each volume's
    per-ROI synapse table by type and compare the expected-region share.

Outputs
    data/sub_brain_regional/tables/
        09_module_cross_volume.csv
        09_module_matrix_similarity.csv
        09_module_partner_conservation.csv
        10_module_type_canonical.csv
        11_module_region_check.csv
    records/2026-11-16_sub-brain-regional-analysis/run_manifest_271.json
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
    edge_count_distance, jaccard, rank_similarity)

OUT = be.PROJECT / "data" / "sub_brain_regional"
TABLES = OUT / "tables"
PROC = be.PROCESSED / "sub_brain_regional"
RECORD = be.PROJECT / "records" / "2026-11-16_sub-brain-regional-analysis"
MODULES = ["FB", "EB", "optic", "MB", "clock", "LH", "AL"]
MATRIX_ORDER = MODULES + ["other"]
DATASETS = [("FAFB", "flywire_FAFB_v783"),
            ("MCNS", "male-cns_v1_0"),
            ("BANC", "banc_v888")]
FAFB_RAW = be.DATASETS / "flywire_FAFB_v783" / "downloads" / \
    "connections_princeton_no_threshold.csv.gz"
MCNS_ROI = be.PROCESSED / "global_dataset_comparison" / "mcns_completion" / \
    "mcns_incoming_roi_edges.parquet"
BANC_RAW = be.DATASETS / "banc_v888" / "downloads" / "connections_v888.parquet"
SENT = {"", "Unknown", "None", "nan", "untyped"}

REGION = {
    "FB": {"FAFB": ("FB",), "MCNS": ("FB",),
           "BANC": ("CB_FB_L", "CB_FB_R")},
    "EB": {"FAFB": ("EB",), "MCNS": ("EB",),
           "BANC": ("CB_EB_L", "CB_EB_R")},
    "MB": {"FAFB": ("MB_CA_L", "MB_CA_R", "MB_ML_L", "MB_ML_R",
                     "MB_PED_L", "MB_PED_R", "MB_VL_L", "MB_VL_R"),
           "MCNS": ("CA(L)", "CA(R)", "PED(L)", "PED(R)"),
           "BANC": ("CB_MB-",)},
    "LH": {"FAFB": ("LH_L", "LH_R"), "MCNS": ("LH(L)", "LH(R)"),
           "BANC": ("CB_LH_L", "CB_LH_R")},
    "AL": {"FAFB": ("AL_L", "AL_R"), "MCNS": ("AL(L)", "AL(R)"),
           "BANC": ("CB_AL_L", "CB_AL_R")},
    "optic": {"FAFB": ("ME_L", "ME_R", "LO_L", "LO_R",
                       "LOP_L", "LOP_R", "AME_L", "AME_R"),
              "MCNS": ("ME(L)", "ME(R)", "LO(L)", "LO(R)",
                       "LOP(L)", "LOP(R)", "AME(L)", "AME(R)"),
              "BANC": ("OL_",)},
}


def index_frame(safe: str):
    d = pl.read_parquet(
        be.NEURON_INDEXES / safe / "neuron_index.parquet",
        columns=["bodyId", "type"]).with_columns(
            pl.col("bodyId").cast(pl.Utf8, strict=False),
            pl.col("type").cast(pl.Utf8, strict=False))
    return d.filter(~pl.col("type").is_in(list(SENT)))


def roi_type_weights(vol: str, safe: str) -> pl.DataFrame:
    """type -> roi -> synapse weight (pre and post endpoint rows)."""
    idx = index_frame(safe)
    if vol == "FAFB":
        d = pl.read_csv(FAFB_RAW, separator=",").select(
            pl.col("pre_root_id").cast(pl.Utf8).alias("pre"),
            pl.col("post_root_id").cast(pl.Utf8).alias("post"),
            pl.col("neuropil").cast(pl.Utf8).alias("roi"),
            pl.col("syn_count").cast(pl.Int64).alias("w"))
        pre = d.select(pl.col("pre").alias("bodyId"), "roi", "w")
        post = d.select(pl.col("post").alias("bodyId"), "roi", "w")
    elif vol == "MCNS":
        d = pl.read_parquet(MCNS_ROI, columns=[
            "bodyId_pre", "bodyId_post", "weight", "roi"]).with_columns(
                pl.col("bodyId_pre").cast(pl.Utf8),
                pl.col("bodyId_post").cast(pl.Utf8),
                pl.col("roi").cast(pl.Utf8),
                pl.col("weight").cast(pl.Int64).alias("w"))
        pre = d.select(pl.col("bodyId_pre").alias("bodyId"), "roi", "w")
        post = d.select(pl.col("bodyId_post").alias("bodyId"), "roi", "w")
    else:
        d = pl.read_parquet(BANC_RAW, columns=[
            "pre_root_id", "post_root_id", "neuropil", "num_synapses"
        ]).select(
            pl.col("pre_root_id").cast(pl.Utf8).alias("pre"),
            pl.col("post_root_id").cast(pl.Utf8).alias("post"),
            pl.col("neuropil").cast(pl.Utf8).alias("roi"),
            pl.col("num_synapses").cast(pl.Int64).alias("w"))
        pre = d.select(pl.col("pre").alias("bodyId"), "roi", "w")
        post = d.select(pl.col("post").alias("bodyId"), "roi", "w")
    both = pl.concat([pre, post], how="vertical_relaxed")
    return (both.join(idx, on="bodyId", how="inner")
            .group_by(["type", "roi"]).agg(pl.col("w").sum().alias("weight")))


def expected_mask(vol: str, module: str, roi: str) -> bool:
    vals = REGION[module][vol]
    if vol == "BANC" and module in ("MB", "optic"):
        return roi.startswith(vals[0])
    return roi in vals


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    scope = pd.read_csv(TABLES / "03_module_scope.csv")
    inv = pd.read_csv(TABLES / "02_module_type_inventory.csv")
    mapping = pd.read_csv(be.PROJECT / "data" / "global_dataset_comparison" / "tables" / "mapping_native_types.csv")

    # Cross-volume scope table.
    scope.to_csv(TABLES / "09_module_cross_volume.csv", index=False)

    # Module-matrix similarity.
    mats = {}
    for vol, _ in DATASETS:
        m = pd.read_csv(TABLES / f"07_module_matrix_{vol}.csv")
        mats[vol] = {(r.source_module, r.target_module): float(r.weight)
                     for r in m.itertuples()}
    rows = []
    for a, b in itertools.combinations(mats, 2):
        wa, wb = mats[a], mats[b]
        keys = set(wa) & set(wb)
        shared = {k for k in keys if wa[k] > 0 and wb[k] > 0}
        rows.append({
            "volume_a": a, "volume_b": b,
            "cells_a_nonzero": sum(v > 0 for v in wa.values()),
            "cells_b_nonzero": sum(v > 0 for v in wb.values()),
            "shared_nonzero_cells": len(shared),
            "jaccard_nonzero_cells": jaccard(
                {k for k, v in wa.items() if v > 0},
                {k for k, v in wb.items() if v > 0}),
            "rank_similarity": rank_similarity(wa, wb),
            "total_weight_a": sum(wa.values()),
            "total_weight_b": sum(wb.values()),
        })
    pd.DataFrame(rows).to_csv(
        TABLES / "09_module_matrix_similarity.csv", index=False)

    # Canonical module-type table.
    canon_rows = []
    for r in inv.itertuples(index=False):
        if r.module == "clock":
            key, status, scope_name = r.module_type, "clock32", "clock32"
        else:
            sub = mapping[(mapping.volume == r.volume)
                          & (mapping.native_type == r.native_type)]
            if sub.empty:
                key, status, scope_name = (f"{r.volume}::{r.native_type}",
                                           "unmapped", "dataset_local")
            else:
                s = sub.iloc[0]
                key, status, scope_name = (s.canonical_key, s.mapper_status,
                                           s.canonical_scope)
        canon_rows.append({
            "volume": r.volume, "module": r.module,
            "module_type": r.module_type, "native_type": r.native_type,
            "n_neurons": r.n_neurons, "canonical_key": key,
            "mapper_status": status, "canonical_scope": scope_name,
        })
    pd.DataFrame(canon_rows).to_csv(
        TABLES / "10_module_type_canonical.csv", index=False)

    # Canonical partner conservation.
    mp = {(r.volume, r.native_type): (r.canonical_key, r.mapper_status)
          for r in mapping.itertuples(index=False)}
    partner_sets = {}
    for vol, _ in DATASETS:
        for direction, fname in (("upstream", "05_upstream"),
                                 ("downstream", "06_downstream")):
            d = pd.read_csv(TABLES / f"{fname}_edges_{vol}.csv")
            for r in d.itertuples(index=False):
                if r.partner_module == "clock":
                    key, status = r.partner_type, "clock32"
                elif r.partner_module == "untyped":
                    key, status = r.partner_type, "untyped"
                else:
                    key, status = mp.get((vol, r.partner_type),
                                         (f"{vol}::{r.partner_type}",
                                          "unmapped"))
                partner_sets.setdefault((vol, r.module, direction), {})[
                    (key, status)] = (partner_sets.setdefault(
                        (vol, r.module, direction), {}).get(
                            (key, status), 0) + int(r.weight))
    rows = []
    for module in MODULES:
        for direction in ("upstream", "downstream"):
            for a, b in itertools.combinations([v for v, _ in DATASETS], 2):
                wa = partner_sets.get((a, module, direction), {})
                wb = partner_sets.get((b, module, direction), {})
                ka = {k[0] for k in wa}
                kb = {k[0] for k in wb}
                aga, agb = {}, {}
                for (key, _), weight in wa.items():
                    aga[key] = aga.get(key, 0) + weight
                for (key, _), weight in wb.items():
                    agb[key] = agb.get(key, 0) + weight
                rows.append({
                    "module": module, "direction": direction,
                    "volume_a": a, "volume_b": b,
                    "partners_a": len(ka), "partners_b": len(kb),
                    "shared_partners": len(ka & kb),
                    "jaccard": jaccard(ka, kb),
                    "rank_similarity": rank_similarity(aga, agb),
                    "unmapped_a": sum(1 for k in wa if k[1] in
                                      ("unmapped", "evidence_only",
                                       "conflict")),
                    "unmapped_b": sum(1 for k in wb if k[1] in
                                      ("unmapped", "evidence_only",
                                       "conflict")),
                })
    pd.DataFrame(rows).to_csv(
        TABLES / "09_module_partner_conservation.csv", index=False)

    # ROI validation, per module type.
    region_rows = []
    for vol, safe in DATASETS:
        print(f"[271] ROI validation {vol}")
        tr = roi_type_weights(vol, safe)
        totals = (tr.group_by("type").agg(pl.col("weight").sum().alias("total"))
                  .to_pandas().set_index("type")["total"].to_dict())
        inv_v = inv[inv.volume == vol]
        for r in inv_v.itertuples(index=False):
            if r.module == "clock":
                region_rows.append({
                    "volume": vol, "module": r.module,
                    "module_type": r.module_type,
                    "n_neurons": r.n_neurons,
                    "total_synapses": None, "expected_synapses": None,
                    "expected_share": None, "status": "distributed",
                })
                continue
            sub = tr.filter(pl.col("type") == r.module_type)
            total = int(sub["weight"].sum())
            exp = 0
            for row in sub.iter_rows(named=True):
                if expected_mask(vol, r.module, str(row["roi"])):
                    exp += int(row["weight"])
            share = exp / total if total else None
            region_rows.append({
                "volume": vol, "module": r.module,
                "module_type": r.module_type,
                "n_neurons": r.n_neurons,
                "total_synapses": total, "expected_synapses": exp,
                "expected_share": share,
                "status": ("ok" if share is not None and share >= 0.5
                           else ("low" if share is not None else "no_roi")),
            })
    pd.DataFrame(region_rows).to_csv(
        TABLES / "11_module_region_check.csv", index=False)

    manifest = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "modules": MODULES,
        "outputs": [str(TABLES / f) for f in (
            "09_module_cross_volume.csv", "09_module_matrix_similarity.csv",
            "09_module_partner_conservation.csv",
            "10_module_type_canonical.csv", "11_module_region_check.csv")],
    }
    (RECORD / "run_manifest_271.json").write_text(
        json.dumps(manifest, indent=2) + "\n")
    be.write_provenance(RECORD)
    print("[271] done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
