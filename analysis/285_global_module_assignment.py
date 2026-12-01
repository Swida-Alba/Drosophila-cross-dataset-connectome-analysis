#!/usr/bin/env python
"""285 — assign every typed neuron to one of four global compartments.

Question
    If the whole typed population is partitioned into optic, central brain
    (replacing CX), VNC and GNG/SEZ, how many neurons and native types does
    each compartment hold in FAFB/MCNS/BANC?

How
    Compute each typed bodyId's synapse mass in the four coarse compartments:
    FAFB/BANC split `|`-separated ROI sets equally; MCNS uses its disjoint
    top-level ROIs. The largest compartment wins (tie order GNG/SEZ, VNC,
    optic, central). Neurons with no ROI row fall back to their expanded-lane
    module. No connectivity is read.

Outputs
    data/global_module_compartments/tables/
        01_global_module_definitions.csv
        02_global_module_census.csv
    data/processed/global_module_compartments/
        global_module_assignments_<volume>.parquet
        global_module_region_weights_<volume>.parquet
    records/2026-11-16_global-module-compartments/run_manifest_285.json
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()

OUT = be.PROJECT / "data" / "global_module_compartments"
TABLES = OUT / "tables"
PROC = be.PROCESSED / "global_module_compartments"
EXP_PROC = be.PROCESSED / "sub_brain_regional_expanded"
RECORD = be.PROJECT / "records" / "2026-11-16_global-module-compartments"
MODULES = ["optic", "central_brain", "VNC", "GNG/SEZ"]
DATASETS = [("FAFB", "flywire_FAFB_v783"), ("MCNS", "male-cns_v1_0"),
            ("BANC", "banc_v888")]
PRIORITY = {"GNG/SEZ": 0, "VNC": 1, "optic": 2, "central_brain": 3}
DEFINITIONS = [
    ("optic", "optic-lobe ROI mass (ME/LO/LOP/AME/LA)"),
    ("central_brain", "central brain, including CX, FB/EB, MB, LH, AL and clock"),
    ("VNC", "ventral nerve cord; MCNS/BANC only"),
    ("GNG/SEZ", "gnathal ganglion / SEZ proxy"),
]


def coarse_fafb():
    return (pl.when(pl.col("roi") == "GNG").then(pl.lit("GNG/SEZ"))
            .when(pl.col("roi").str.contains(
                r"^(ME|LO|LOP|AME|LA)(_[LR])?$")).then(pl.lit("optic"))
            .otherwise(pl.lit("central_brain")).alias("region"))


def coarse_banc():
    return (pl.when(pl.col("roi").str.starts_with("CB_GNG_"))
            .then(pl.lit("GNG/SEZ"))
            .when(pl.col("roi").str.starts_with("OL_"))
            .then(pl.lit("optic"))
            .when(pl.col("roi").str.starts_with("VNC_"))
            .then(pl.lit("VNC"))
            .when(pl.col("roi").str.starts_with("CB_"))
            .then(pl.lit("central_brain"))
            .otherwise(pl.lit("central_brain")).alias("region"))


def typed_ids(vol: str) -> pl.DataFrame:
    a = pl.read_parquet(
        EXP_PROC / f"module_assignments_expanded_{vol}.parquet")
    return a.filter(pl.col("typed")).select(
        pl.col("bodyId").cast(pl.Utf8),
        pl.col("native_type").cast(pl.Utf8),
        pl.col("module_type").cast(pl.Utf8),
        pl.col("module").alias("expanded_module"))


def pair_weights(vol: str, ids: pl.DataFrame) -> pl.DataFrame:
    path = (be.CACHE / "flywire_FAFB_v783" / "connections_by_roi.parquet"
            if vol == "FAFB" else
            be.CACHE / "banc_v888" / "connections_by_roi.parquet")
    base = pl.scan_parquet(path).select(
        pl.col("bodyId_pre").cast(pl.Utf8),
        pl.col("bodyId_post").cast(pl.Utf8),
        pl.col("weight").cast(pl.Int64), pl.col("roi").cast(pl.Utf8))
    pre = (base.select(pl.col("bodyId_pre").alias("bodyId"), "weight", "roi")
           .join(ids.lazy(), on="bodyId", how="inner"))
    post = (base.select(pl.col("bodyId_post").alias("bodyId"), "weight", "roi")
            .join(ids.lazy(), on="bodyId", how="inner"))
    e = (pl.concat([pre, post], how="vertical_relaxed")
         .with_columns(pl.col("roi").str.split("|").list.unique().alias("tokens"))
         .with_columns((pl.col("weight") / pl.col("tokens").list.len()).alias("weight"))
         .explode("tokens").drop("roi").rename({"tokens": "roi"}))
    e = e.with_columns(coarse_fafb() if vol == "FAFB" else coarse_banc())
    return (e.group_by(["bodyId", "region"])
            .agg(pl.col("weight").sum().alias("weight")).collect())


def mcns_weights(ids: pl.DataFrame) -> pl.DataFrame:
    base = (pl.scan_parquet(
        be.DATASETS / "male-cns_v1_0" /
        "male-cns_v1_0_allneurons_roi_count_df.parquet")
        .select(pl.col("bodyId").cast(pl.Utf8), pl.col("roi").cast(pl.Utf8),
                (pl.col("pre") + pl.col("post")).cast(pl.Int64).alias("weight"))
        .join(ids.lazy(), on="bodyId", how="inner"))
    top = (base.filter(pl.col("roi").is_in(
        ["CentralBrain", "Optic(L)", "Optic(R)", "VNC", "GNG"]))
        .with_columns(
            pl.when(pl.col("roi") == "CentralBrain").then(pl.lit("central_brain"))
            .when(pl.col("roi").str.starts_with("Optic")).then(pl.lit("optic"))
            .when(pl.col("roi") == "GNG").then(pl.lit("GNG/SEZ"))
            .otherwise(pl.col("roi")).alias("region"))
        .group_by(["bodyId", "region"])
        .agg(pl.col("weight").sum().alias("weight")).collect())
    return top


def fallback(vol: str, ids: pl.DataFrame, w: pl.DataFrame,
             totals: pl.DataFrame) -> pl.DataFrame:
    # MCNS CentralBrain is a parent of GNG, so a GNG-majority cell would never
    # win a raw max. Give GNG/SEZ the same >=50% override used by the region
    # selector, using the neuron's full synapse total as denominator.
    w = w.join(totals, on="bodyId", how="left").with_columns(
        (pl.col("weight") / pl.col("total")).alias("_share"))
    gng = (w.filter(pl.col("region") == "GNG/SEZ")
           .select("bodyId", pl.col("_share").alias("gng_share")))
    chosen = (w.filter(pl.col("region") != "GNG/SEZ")
              .with_columns(
                  pl.col("region").replace_strict(PRIORITY, default=9,
                                                  return_dtype=pl.Int64).alias("prio"))
              .sort(["bodyId", "weight", "prio"], descending=[False, True, False])
              .unique(subset="bodyId", keep="first")
              .select("bodyId", pl.col("region").alias("_chosen")))
    chosen = (ids.select("bodyId").join(chosen, on="bodyId", how="left")
              .join(gng, on="bodyId", how="left")
              .with_columns(
                  pl.when(pl.col("gng_share").fill_null(0) >= 0.5)
                  .then(pl.lit("GNG/SEZ"))
                  .otherwise(pl.col("_chosen")).alias("global_module")))
    fb = ids.with_columns(
        pl.when(pl.col("expanded_module") == "optic").then(pl.lit("optic"))
        .when(pl.col("expanded_module") == "VNC").then(pl.lit("VNC"))
        .when(pl.col("expanded_module") == "SEZ").then(pl.lit("GNG/SEZ"))
        .otherwise(pl.lit("central_brain")).alias("global_module")
    ).select("bodyId", "global_module")
    return ids.select("bodyId", "native_type", "module_type").join(
        chosen, on="bodyId", how="left").join(
        fb, on="bodyId", how="left", suffix="_fb").with_columns(
        pl.coalesce("global_module", "global_module_fb").alias("global_module")
    ).select("bodyId", "native_type", "module_type", "global_module")


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)
    PROC.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(DEFINITIONS, columns=["module", "rule"]).to_csv(
        TABLES / "01_global_module_definitions.csv", index=False)
    census = []
    for vol, _ in DATASETS:
        print(f"[285] {vol}")
        ids = typed_ids(vol)
        w = mcns_weights(ids) if vol == "MCNS" else pair_weights(vol, ids)
        w.write_parquet(PROC / f"global_module_region_weights_{vol}.parquet")
        if vol == "MCNS":
            idx = pl.read_parquet(
                be.NEURON_INDEXES / "male-cns_v1_0" / "neuron_index.parquet",
                columns=["bodyId", "pre", "post"]).with_columns(
                pl.col("bodyId").cast(pl.Utf8),
                (pl.col("pre") + pl.col("post")).alias("total")).select(
                "bodyId", "total")
            totals = ids.select("bodyId").join(idx, on="bodyId", how="left")
        else:
            totals = (w.group_by("bodyId").agg(
                pl.col("weight").sum().alias("total")))
        a = fallback(vol, ids, w, totals)
        a = a.join(ids, on="bodyId", how="left")
        a.write_parquet(PROC / f"global_module_assignments_{vol}.parquet")
        n = a.height
        for mod in MODULES:
            k = int(a.filter(pl.col("global_module") == mod).height)
            census.append({"volume": vol, "module": mod, "n_neurons": k,
                           "share_typed": k / n if n else None})
        print(f"[285] {vol}: " + ", ".join(
            f"{m}={int(a.filter(pl.col('global_module')==m).height)}"
            for m in MODULES))
    pd.DataFrame(census).to_csv(
        TABLES / "02_global_module_census.csv", index=False)
    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/285_global_module_assignment.py",
        "modules": MODULES,
        "rule": "dominant coarse ROI mass; tie order GNG/SEZ > VNC > optic > central; "
                "fallback to expanded-lane module",
        "outputs": [str(TABLES / f) for f in (
            "01_global_module_definitions.csv", "02_global_module_census.csv")],
    }
    (RECORD / "run_manifest_285.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print("[285] done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
