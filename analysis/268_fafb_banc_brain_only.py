#!/usr/bin/env python
"""268 — FAFB–BANC pair on the BANC brain-only subset.

Question
    FAFB is brain-only; BANC includes the VNC. What does the FAFB–BANC
    type-edge comparison look like when BANC is restricted to brain neuropils,
    at the ≥3 base and across the synapse and ratio sweeps?

How
    Use BANC's raw per-ROI connectivity table, drop VNC_* and neck_* neuropils,
    rebuild the BANC pair/type graph, and compare it with FAFB's canonical
    graph through the strict mapper and threshold-alignment metrics of 263.
    The full-volume comparison tables remain untouched.

Inputs
    datasets/banc_v888/downloads/connections_v888.parquet
    data/processed/global_dataset_comparison/type_graph/FAFB/
        base_pairs_index.parquet, canonical_base.parquet
    data/global_dataset_comparison/tables/mapping_native_types.csv
    neuron_indexes/banc_v888/neuron_index.parquet

Outputs
    data/processed/global_dataset_comparison/type_graph/BANC/
        banc_brain_pairs.parquet
        banc_brain_canonical_base.parquet
    data/global_dataset_comparison/tables/
        27_fafb_banc_brain_only_base3.csv
        28_sweep_synapse_fafb_banc_brain_only.csv
        29_sweep_ratio_fafb_banc_brain_only.csv
        30_banc_brain_only_scope.csv
        31_banc_brain_only_rois.csv
    records/2026-11-16_global-dataset-comparison/run_manifest_268.json

Gates
    Brain + VNC + neck ROIs close to the raw release; base t=3 equals the
    first sweep row; Jaccard symmetric; shared edges positive.
"""
from __future__ import annotations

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
BANC_RAW = be.DATASETS / "banc_v888" / "downloads" / "connections_v888.parquet"
RECORD = be.PROJECT / "records" / "2026-11-16_global-dataset-comparison"
SENT = {"", "Unknown", "None", "nan", "untyped"}
FLOORS = list(range(3, 101))
RATIOS_BP = list(range(1, 201))


def load_263():
    spec = importlib.util.spec_from_file_location(
        "m263", Path(__file__).with_name("263_global_dataset_alignment.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def index_frame() -> pl.DataFrame:
    d = pl.read_parquet(
        be.NEURON_INDEXES / "banc_v888" / "neuron_index.parquet",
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
    TABLES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    m263 = load_263()

    raw = pl.read_parquet(BANC_RAW)
    rois = (raw.group_by("neuropil")
            .agg(pl.len().alias("rows"),
                 pl.col("num_synapses").sum().alias("weight"))
            .with_columns(
                pl.col("neuropil").str.starts_with("VNC_").alias("vnc"),
                pl.col("neuropil").str.starts_with("neck").alias("neck"))
            .with_columns(
                pl.when(pl.col("vnc")).then(pl.lit("vnc"))
                .when(pl.col("neck")).then(pl.lit("neck"))
                .otherwise(pl.lit("brain")).alias("class")))
    total = rois.select(pl.col("rows").sum(), pl.col("weight").sum()).row(0)
    cls = rois.group_by("class").agg(
        pl.col("rows").sum().alias("rows"),
        pl.col("weight").sum().alias("weight"),
        pl.len().alias("rois"))
    brain = cls.filter(pl.col("class") == "brain").row(0, named=True)
    vnc = cls.filter(pl.col("class") == "vnc").row(0, named=True)
    neck = cls.filter(pl.col("class") == "neck").row(0, named=True)
    rois.write_csv(TABLES / "31_banc_brain_only_rois.csv")

    idx = index_frame()
    pairs = (raw.filter(~pl.col("neuropil").str.starts_with("VNC_")
                        & ~pl.col("neuropil").str.starts_with("neck"))
             .select(pl.col("pre_root_id").cast(pl.Utf8).alias("bodyId_pre"),
                     pl.col("post_root_id").cast(pl.Utf8).alias("bodyId_post"),
                     pl.col("num_synapses").cast(pl.Int64).alias("weight"))
             .group_by(["bodyId_pre", "bodyId_post"])
             .agg(pl.col("weight").sum().alias("weight"))
             .filter((pl.col("weight") >= 3)
                     & (pl.col("bodyId_pre") != pl.col("bodyId_post"))))
    pairs.write_parquet(GRAPH / "BANC" / "banc_brain_pairs.parquet")

    mp_all = pl.read_csv(TABLES / "mapping_native_types.csv")
    mp_f = mp_all.filter(pl.col("volume") == "FAFB").select(
        "native_type", "canonical_key")
    mp_b = mp_all.filter(pl.col("volume") == "BANC").select(
        "native_type", "canonical_key")
    fafb_pairs = pl.read_parquet(GRAPH / "FAFB" / "base_pairs_index.parquet")

    def fafb_can(t):
        te = (fafb_pairs.filter((pl.col("weight") >= t)
                                & pl.col("pre_typed") & pl.col("post_typed"))
              .group_by(["type_pre", "type_post"])
              .agg(pl.len().alias("n_bodyId_edges"),
                   pl.col("weight").sum().alias("weight")))
        return canonical_type_edges(te, mp_f)

    def banc_can(t):
        te = (pairs.filter(pl.col("weight") >= t)
              .join(idx.rename({"bodyId": "bodyId_pre", "type": "type_pre"}),
                    on="bodyId_pre", how="inner")
              .join(idx.rename({"bodyId": "bodyId_post", "type": "type_post"}),
                    on="bodyId_post", how="inner")
              .group_by(["type_pre", "type_post"])
              .agg(pl.len().alias("n_bodyId_edges"),
                   pl.col("weight").sum().alias("weight")))
        return canonical_type_edges(te, mp_b)

    fafb_base = pl.read_parquet(GRAPH / "FAFB" / "canonical_base.parquet")
    banc_base = banc_can(3)
    den = banc_base.group_by("cpost").agg(
        pl.col("weight").sum().alias("den"))
    banc_base = (banc_base.join(den, on="cpost", how="left")
                 .with_columns(
                     pl.when(pl.col("den") > 0)
                     .then(pl.col("weight") / pl.col("den"))
                     .otherwise(0.0).alias("connection_ratio_adj")))
    banc_base.write_parquet(
        GRAPH / "BANC" / "banc_brain_canonical_base.parquet")

    wb = {"FAFB": m263.dict_from_frame(fafb_base, "cpre", "cpost"),
          "MCNS": m263.dict_from_frame(banc_base, "cpre", "cpost")}
    # `pair_metrics` labels any two-volume dict FAFB-MCNS; override the label.
    base_pm = m263.pair_metrics(wb)[0]
    base_row = {
        **base_pm,
        "pair": "FAFB-BANC_brain",
        "fafb_type_edges": fafb_base.height,
        "fafb_weight": int(fafb_base["weight"].sum()),
        "banc_brain_type_edges": banc_base.height,
        "banc_brain_weight": int(banc_base["weight"].sum()),
        "banc_total_weight": int(total[1]),
        "banc_brain_weight_share": brain["weight"] / total[1],
        "banc_excluded_weight_share": (vnc["weight"] + neck["weight"])
                                      / total[1],
    }
    pd.DataFrame([base_row]).to_csv(
        TABLES / "27_fafb_banc_brain_only_base3.csv", index=False)

    rows = []
    for t in FLOORS:
        w = {"FAFB": m263.dict_from_frame(fafb_can(t), "cpre", "cpost"),
             "MCNS": m263.dict_from_frame(banc_can(t), "cpre", "cpost")}
        pm = m263.pair_metrics(w)[0]
        pm["pair"] = "FAFB-BANC"
        rows.append({"threshold": t, **pm})
    syn = pd.DataFrame(rows)
    if int(syn.iloc[0]["shared_edges"]) != int(base_pm["shared_edges"]):
        raise SystemExit("[268] base is not the t=3 sweep row")
    syn.to_csv(TABLES / "28_sweep_synapse_fafb_banc_brain_only.csv",
               index=False)

    rows = []
    for bp in RATIOS_BP:
        r = bp / 1000
        fa = fafb_base.filter(pl.col("connection_ratio_adj") >= r)
        ba = banc_base.filter(pl.col("connection_ratio_adj") >= r)
        w = {"FAFB": m263.dict_from_frame(fa, "cpre", "cpost"),
             "MCNS": m263.dict_from_frame(ba, "cpre", "cpost")}
        pm = m263.pair_metrics(w)[0]
        pm["pair"] = "FAFB-BANC"
        rows.append({"basis_points": bp, "ratio_pct": bp / 10, **pm})
    pd.DataFrame(rows).to_csv(
        TABLES / "29_sweep_ratio_fafb_banc_brain_only.csv", index=False)

    scope = {
        "pair": "FAFB-BANC_brain",
        "banc_total_rows": int(total[0]),
        "banc_total_synapses": int(total[1]),
        "banc_brain_rows": int(brain["rows"]),
        "banc_brain_synapses": int(brain["weight"]),
        "banc_vnc_rows": int(vnc["rows"]),
        "banc_vnc_synapses": int(vnc["weight"]),
        "banc_neck_rows": int(neck["rows"]),
        "banc_neck_synapses": int(neck["weight"]),
        "banc_brain_row_share": brain["rows"] / total[0],
        "banc_brain_synapse_share": brain["weight"] / total[1],
        "brain_rois": int(brain["rois"]),
        "vnc_rois": int(vnc["rois"]),
        "neck_rois": int(neck["rois"]),
        "base_shared_edges": base_pm["shared_edges"],
        "base_jaccard": base_pm["jaccard"],
        "base_rank_similarity": base_pm["rank_similarity"],
        "base_count_distance": base_pm["edge_count_distance"],
    }
    pd.DataFrame([scope]).to_csv(
        TABLES / "30_banc_brain_only_scope.csv", index=False)
    (RECORD / "run_manifest_268.json").write_text(
        json.dumps({"generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
                    "scope": scope,
                    "outputs": ["tables/27_fafb_banc_brain_only_base3.csv",
                                "tables/28_sweep_synapse_fafb_banc_brain_only.csv",
                                "tables/29_sweep_ratio_fafb_banc_brain_only.csv",
                                "tables/30_banc_brain_only_scope.csv",
                                "tables/31_banc_brain_only_rois.csv"]},
                   indent=2) + "\n")
    be.write_provenance(RECORD)
    print(f"[268] BANC brain weight share "
          f"{scope['banc_brain_synapse_share']:.4f}; "
          f"base shared {scope['base_shared_edges']}, "
          f"J {scope['base_jaccard']:.4f}, "
          f"rank {scope['base_rank_similarity']:.4f}, "
          f"dist {scope['base_count_distance']:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
