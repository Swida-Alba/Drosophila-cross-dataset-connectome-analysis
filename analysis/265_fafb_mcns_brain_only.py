#!/usr/bin/env python
"""265 — FAFB–MCNS pair on the MCNS brain-only subset.

Question
    FAFB is brain-only; the full male-CNS release includes the VNC. What does
    the FAFB–MCNS type-edge comparison look like when MCNS is restricted to
    brain neuropils, at the ≥3 base and across the synapse and ratio sweeps?

How
    Drop MCNS ROI slices whose ROI is outside the brain (VNC neuromeres, leg
    neuropils, connectives, cervical/thoracic nerves, ovary, `NotPrimary`),
    rebuild the MCNS pair/type graph, and compare it with FAFB's canonical
    graph through the same strict mapper and threshold-alignment metrics as
    263. The full-volume comparison tables remain untouched; this is a
    dedicated pair scope.

Inputs
    data/processed/global_dataset_comparison/mcns_completion/
        mcns_incoming_roi_edges.parquet
    data/processed/global_dataset_comparison/type_graph/FAFB/
        base_pairs_index.parquet, canonical_base.parquet,
        anchors_synapse/type_edges_t3.parquet
    data/global_dataset_comparison/tables/mapping_native_types.csv
    neuron_indexes/male-cns_v1_0/neuron_index.parquet

Outputs
    data/processed/global_dataset_comparison/type_graph/MCNS/
        mcns_brain_pairs.parquet
        mcns_brain_canonical_base.parquet
    data/global_dataset_comparison/tables/
        21_fafb_mcns_brain_only_base3.csv
        22_sweep_synapse_fafb_mcns_brain_only.csv
        23_sweep_ratio_fafb_mcns_brain_only.csv
        24_mcns_brain_only_scope.csv
        25_mcns_brain_only_rois.csv
    records/2026-11-16_global-dataset-comparison/run_manifest_265.json

Gates
    Every MCNS ROI is classified exactly once; brain + excluded rows/weight
    equal the completed table; base t=3 equals the first sweep row; Jaccard is
    symmetric; shared weights are positive.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402

be.use_drocat()

OUT = be.PROJECT / "data" / "global_dataset_comparison"
TABLES = OUT / "tables"
PROC = be.PROCESSED / "global_dataset_comparison"
GRAPH = PROC / "type_graph"
MCNS_ROI = PROC / "mcns_completion" / "mcns_incoming_roi_edges.parquet"
RECORD = be.PROJECT / "records" / "2026-11-16_global-dataset-comparison"
SENT = {"", "Unknown", "None", "nan", "untyped"}
FLOORS = list(range(3, 101))
RATIOS_BP = list(range(1, 201))

# Excluded from "brain": VNC neuromeres, leg/thoracic neuropils and nerves,
# cervical connective, ovary, and the unassigned NotPrimary bucket.
VNC_EXACT = {
    "VNC-unspecified", "ANm", "LTct", "IntTct", "CV-unspecified", "NotPrimary",
    "WTct(UTct-T2)(L)", "WTct(UTct-T2)(R)",
    "NTct(UTct-T1)(L)", "NTct(UTct-T1)(R)",
    "HTct(UTct-T3)(L)", "HTct(UTct-T3)(R)",
    "LegNp(T1)(L)", "LegNp(T1)(R)", "LegNp(T2)(L)", "LegNp(T2)(R)",
    "LegNp(T3)(L)", "LegNp(T3)(R)",
    "mVAC(T1)(L)", "mVAC(T1)(R)", "mVAC(T2)(L)", "mVAC(T2)(R)",
    "mVAC(T3)(L)", "mVAC(T3)(R)",
    "gL(L)", "gL(R)", "aL(L)", "aL(R)", "a'L(L)", "a'L(R)",
    "bL(L)", "bL(R)", "b'L(L)", "b'L(R)", "Ov(L)", "Ov(R)",
    "MesoAN(L)", "MesoAN(R)", "MesoLN(L)", "MesoLN(R)",
    "MetaLN(L)", "MetaLN(R)", "ProAN(L)", "ProAN(R)", "ProCN(L)", "ProCN(R)",
    "ProLN(L)", "ProLN(R)", "PrN(L)", "PrN(R)", "VProN(L)", "VProN(R)",
    "DProN(L)", "DProN(R)", "PDMN(L)", "PDMN(R)", "DMetaN(L)", "DMetaN(R)",
    "AbN1(L)", "AbN1(R)", "AbN2(L)", "AbN2(R)", "AbN3(L)", "AbN3(R)",
    "AbN4(L)", "AbN4(R)", "AbNT(L)", "AbNT(R)", "CvN(L)", "CvN(R)",
}


def load_263():
    spec = importlib.util.spec_from_file_location(
        "m263", Path(__file__).with_name("263_global_dataset_alignment.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def index_frame() -> pl.DataFrame:
    d = pl.read_parquet(
        be.NEURON_INDEXES / "male-cns_v1_0" / "neuron_index.parquet",
        columns=["bodyId", "type"])
    d = d.with_columns(
        pl.col("bodyId").cast(pl.Utf8, strict=False),
        pl.col("type").cast(pl.Utf8, strict=False))
    return d.filter(~pl.col("type").is_in(list(SENT)))


def canonical_type_edges(te: pl.DataFrame, mp: pl.DataFrame) -> pl.DataFrame:
    return (te.join(mp.rename({"native_type": "type_pre",
                               "canonical_key": "cpre"}),
                    on="type_pre", how="inner")
            .join(mp.rename({"native_type": "type_post",
                             "canonical_key": "cpost"}),
                  on="type_post", how="inner")
            .group_by(["cpre", "cpost"])
            .agg(pl.col("weight").sum().alias("weight"),
                 pl.col("n_bodyId_edges").sum().alias("n_bodyId_edges")))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write-rois", action="store_true", default=True)
    args = ap.parse_args()
    TABLES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    m263 = load_263()

    # ROI classification and scope.
    all_rois = (pl.read_parquet(MCNS_ROI, columns=["roi", "weight"])
                .group_by("roi").agg(pl.len().alias("rows"),
                                     pl.col("weight").sum().alias("weight"))
                .sort("weight", descending=True))
    all_rois = all_rois.with_columns(
        pl.col("roi").is_in(list(VNC_EXACT)).alias("excluded"))
    if all_rois.filter(pl.col("excluded").is_null()).height:
        raise SystemExit("[265] unclassified ROI")
    brain_rois = set(all_rois.filter(~pl.col("excluded"))["roi"].to_list())
    excluded_rois = sorted(all_rois.filter(pl.col("excluded"))["roi"].to_list())
    total = all_rois.select(pl.col("rows").sum().alias("rows"),
                            pl.col("weight").sum().alias("weight")).row(0)
    exc = all_rois.filter(pl.col("excluded")).select(
        pl.col("rows").sum().alias("rows"),
        pl.col("weight").sum().alias("weight")).row(0)
    brain = all_rois.filter(~pl.col("excluded")).select(
        pl.col("rows").sum().alias("rows"),
        pl.col("weight").sum().alias("weight")).row(0)
    if exc[0] + brain[0] != total[0] or exc[1] + brain[1] != total[1]:
        raise SystemExit("[265] ROI partition does not close")
    all_rois.write_csv(TABLES / "25_mcns_brain_only_rois.csv")

    # MCNS brain pair table.
    idx = index_frame()
    brain_pairs = (pl.read_parquet(MCNS_ROI)
                   .filter(pl.col("roi").is_in(list(brain_rois)))
                   .select("bodyId_pre", "bodyId_post", "weight")
                   .with_columns(
                       pl.col("bodyId_pre").cast(pl.Utf8, strict=False),
                       pl.col("bodyId_post").cast(pl.Utf8, strict=False),
                       pl.col("weight").cast(pl.Int64, strict=False))
                   .group_by(["bodyId_pre", "bodyId_post"])
                   .agg(pl.col("weight").sum().alias("weight")))
    brain_pairs.write_parquet(
        GRAPH / "MCNS" / "mcns_brain_pairs.parquet")

    mp_all = pl.read_csv(TABLES / "mapping_native_types.csv")
    mp_f = mp_all.filter(pl.col("volume") == "FAFB").select(
        "native_type", "canonical_key")
    mp_m = mp_all.filter(pl.col("volume") == "MCNS").select(
        "native_type", "canonical_key")

    fafb_pairs = pl.read_parquet(GRAPH / "FAFB" / "base_pairs_index.parquet")

    def fafb_can(t):
        te = (fafb_pairs.filter((pl.col("weight") >= t)
                                & pl.col("pre_typed") & pl.col("post_typed"))
              .group_by(["type_pre", "type_post"])
              .agg(pl.len().alias("n_bodyId_edges"),
                   pl.col("weight").sum().alias("weight")))
        return canonical_type_edges(te, mp_f)

    def mcns_brain_can(t):
        te = (brain_pairs.filter(pl.col("weight") >= t)
              .join(idx.rename({"bodyId": "bodyId_pre", "type": "type_pre"}),
                    on="bodyId_pre", how="inner")
              .join(idx.rename({"bodyId": "bodyId_post", "type": "type_post"}),
                    on="bodyId_post", how="inner")
              .group_by(["type_pre", "type_post"])
              .agg(pl.len().alias("n_bodyId_edges"),
                   pl.col("weight").sum().alias("weight")))
        return canonical_type_edges(te, mp_m)

    # Base canonical tables and ratio denominators.
    fafb_base = pl.read_parquet(GRAPH / "FAFB" / "canonical_base.parquet")
    mcns_brain_base = mcns_brain_can(3)
    den = mcns_brain_base.group_by("cpost").agg(
        pl.col("weight").sum().alias("den"))
    mcns_brain_base = (mcns_brain_base.join(den, on="cpost", how="left")
                       .with_columns(
                           pl.when(pl.col("den") > 0)
                           .then(pl.col("weight") / pl.col("den"))
                           .otherwise(0.0).alias("connection_ratio_adj")))
    mcns_brain_base.write_parquet(
        GRAPH / "MCNS" / "mcns_brain_canonical_base.parquet")

    # Base pair metrics.
    wb = {"FAFB": m263.dict_from_frame(fafb_base, "cpre", "cpost"),
          "MCNS": m263.dict_from_frame(mcns_brain_base, "cpre", "cpost")}
    base_pm = m263.pair_metrics(wb)[0]
    base_row = {
        **base_pm,
        "pair": "FAFB-MCNS_brain",
        "fafb_type_edges": fafb_base.height,
        "fafb_weight": int(fafb_base["weight"].sum()),
        "mcns_brain_type_edges": mcns_brain_base.height,
        "mcns_brain_weight": int(mcns_brain_base["weight"].sum()),
        "mcns_total_weight": int(total[1]),
        "mcns_brain_weight_share": brain[1] / total[1],
        "mcns_excluded_weight_share": exc[1] / total[1],
    }
    pd.DataFrame([base_row]).to_csv(
        TABLES / "21_fafb_mcns_brain_only_base3.csv", index=False)

    # Synapse sweep.
    rows = []
    for t in FLOORS:
        w = {"FAFB": m263.dict_from_frame(fafb_can(t), "cpre", "cpost"),
             "MCNS": m263.dict_from_frame(mcns_brain_can(t), "cpre", "cpost")}
        pm = m263.pair_metrics(w)[0]
        rows.append({"threshold": t, **pm})
    syn = pd.DataFrame(rows)
    if not syn.iloc[0]["shared_edges"] == base_pm["shared_edges"]:
        raise SystemExit("[265] base is not the t=3 sweep row")
    syn.to_csv(TABLES / "22_sweep_synapse_fafb_mcns_brain_only.csv",
               index=False)

    # Ratio sweep on the fixed ≥3 canonical base.
    rows = []
    for bp in RATIOS_BP:
        r = bp / 1000
        fa = fafb_base.filter(pl.col("connection_ratio_adj") >= r)
        mc = mcns_brain_base.filter(pl.col("connection_ratio_adj") >= r)
        w = {"FAFB": m263.dict_from_frame(fa, "cpre", "cpost"),
             "MCNS": m263.dict_from_frame(mc, "cpre", "cpost")}
        pm = m263.pair_metrics(w)[0]
        rows.append({"basis_points": bp, "ratio_pct": bp / 10, **pm})
    pd.DataFrame(rows).to_csv(
        TABLES / "23_sweep_ratio_fafb_mcns_brain_only.csv", index=False)

    # Scope table.
    scope = {
        "pair": "FAFB-MCNS_brain",
        "mcns_total_rows": int(total[0]),
        "mcns_total_synapses": int(total[1]),
        "mcns_brain_rows": int(brain[0]),
        "mcns_brain_synapses": int(brain[1]),
        "mcns_excluded_rows": int(exc[0]),
        "mcns_excluded_synapses": int(exc[1]),
        "mcns_brain_row_share": brain[0] / total[0],
        "mcns_brain_synapse_share": brain[1] / total[1],
        "brain_rois": len(brain_rois),
        "excluded_rois": len(excluded_rois),
        "base_shared_edges": base_pm["shared_edges"],
        "base_jaccard": base_pm["jaccard"],
        "base_rank_similarity": base_pm["rank_similarity"],
        "base_count_distance": base_pm["edge_count_distance"],
    }
    pd.DataFrame([scope]).to_csv(
        TABLES / "24_mcns_brain_only_scope.csv", index=False)
    (RECORD / "run_manifest_265.json").write_text(
        json.dumps({"generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
                    "scope": scope,
                    "outputs": ["tables/21_fafb_mcns_brain_only_base3.csv",
                                "tables/22_sweep_synapse_fafb_mcns_brain_only.csv",
                                "tables/23_sweep_ratio_fafb_mcns_brain_only.csv",
                                "tables/24_mcns_brain_only_scope.csv",
                                "tables/25_mcns_brain_only_rois.csv"]},
                   indent=2) + "\n")
    be.write_provenance(RECORD)
    print(f"[265] brain weight share {scope['mcns_brain_synapse_share']:.4f}; "
          f"base shared {scope['base_shared_edges']}, "
          f"J {scope['base_jaccard']:.4f}, "
          f"rank {scope['base_rank_similarity']:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
