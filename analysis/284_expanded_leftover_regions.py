#!/usr/bin/env python
"""284 — regional occupancy of the expanded-lane leftovers.

Question
    Which coarse regions and top ROIs do the typed `other` and `untyped`
    populations occupy? FAFB/BANC use synapse mass with ROI-set splitting;
    MCNS uses its disjoint top-level ROI weights.

How
    Lazy-join each volume's ROI table to the small leftover bodyId list, split
    `|`-separated FAFB/BANC ROI sets equally across their distinct tokens, and
    aggregate synapse mass by coarse region and ROI. No connectivity is
    recomputed.

Outputs
    data/sub_brain_regional_expanded/tables/
        18_expanded_leftover_region_occupancy.csv
        19_expanded_leftover_top_rois.csv
    records/2026-11-16_expanded-region-modules/run_manifest_284.json
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()

OUT = be.PROJECT / "data" / "sub_brain_regional_expanded"
TABLES = OUT / "tables"
PROC = be.PROCESSED / "sub_brain_regional_expanded"
RECORD = be.PROJECT / "records" / "2026-11-16_expanded-region-modules"


def ids_for(vol: str) -> pl.DataFrame:
    a = pl.read_parquet(
        PROC / f"module_assignments_expanded_{vol}.parquet")
    return (a.filter(pl.col("module").is_in(["other", "untyped"]))
            .select(pl.col("bodyId").cast(pl.Utf8),
                    pl.col("module").alias("leftover_group")))


def coarse_fafb():
    return (pl.when(pl.col("roi") == "GNG").then(pl.lit("GNG/SEZ"))
            .when(pl.col("roi").str.contains(
                r"^(ME|LO|LOP|AME|LA)(_[LR])?$")).then(pl.lit("optic_lobe"))
            .otherwise(pl.lit("central_brain")).alias("region"))


def coarse_banc():
    return (pl.when(pl.col("roi").str.starts_with("CB_GNG_"))
            .then(pl.lit("GNG/SEZ"))
            .when(pl.col("roi").str.starts_with("OL_"))
            .then(pl.lit("optic_lobe"))
            .when(pl.col("roi").str.starts_with("VNC_"))
            .then(pl.lit("VNC"))
            .when(pl.col("roi").str.starts_with("CB_"))
            .then(pl.lit("central_brain"))
            .otherwise(pl.lit("other")).alias("region"))


def pair_volume(vol: str):
    ids = ids_for(vol)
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
         .with_columns((pl.col("weight") / pl.col("tokens").list.len()).alias("w"))
         .explode("tokens").drop("roi").rename({"tokens": "roi"}))
    e = e.with_columns(coarse_fafb() if vol == "FAFB" else coarse_banc())
    reg = (e.group_by(["leftover_group", "region"])
           .agg(pl.col("w").sum().alias("synapses")).collect())
    top = (e.group_by(["leftover_group", "roi"])
           .agg(pl.col("w").sum().alias("synapses"))
           .sort(["leftover_group", "synapses"], descending=[False, True])
           .collect())
    return reg, top


def mcns_volume():
    ids = ids_for("MCNS")
    base = (pl.scan_parquet(
        be.DATASETS / "male-cns_v1_0" /
        "male-cns_v1_0_allneurons_roi_count_df.parquet")
        .select(pl.col("bodyId").cast(pl.Utf8), pl.col("roi").cast(pl.Utf8),
                (pl.col("pre") + pl.col("post")).cast(pl.Int64).alias("weight"))
        .join(ids.lazy(), on="bodyId", how="inner"))
    top_level = ["CentralBrain", "Optic(L)", "Optic(R)", "VNC", "GNG"]
    coarse = (base.filter(pl.col("roi").is_in(top_level))
              .with_columns(
                  pl.when(pl.col("roi") == "CentralBrain")
                  .then(pl.lit("central_brain"))
                  .when(pl.col("roi").str.starts_with("Optic"))
                  .then(pl.lit("optic_lobe"))
                  .otherwise(pl.col("roi")).alias("region"))
              .group_by(["leftover_group", "region"])
              .agg(pl.col("weight").sum().alias("synapses")).collect())
    top = (base.group_by(["leftover_group", "roi"])
           .agg(pl.col("weight").sum().alias("synapses"))
           .sort(["leftover_group", "synapses"], descending=[False, True])
           .collect())
    return coarse, top


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    regs, tops = [], []
    for vol in ("FAFB", "MCNS", "BANC"):
        print(f"[284] {vol}")
        r, t = mcns_volume() if vol == "MCNS" else pair_volume(vol)
        regs.append(r.with_columns(pl.lit(vol).alias("volume")))
        tops.append(t.with_columns(pl.lit(vol).alias("volume")))
    reg = pl.concat(regs, how="diagonal_relaxed").with_columns(
        (pl.col("synapses") / pl.col("synapses").sum().over(
            ["volume", "leftover_group"])).alias("share_within"))
    reg = reg.select("volume", "leftover_group", "region", "synapses",
                     "share_within").sort(
        ["volume", "leftover_group", "share_within"],
        descending=[False, False, True])
    reg.write_csv(TABLES / "18_expanded_leftover_region_occupancy.csv")
    top = pl.concat(tops, how="diagonal_relaxed").with_columns(
        (pl.col("synapses") / pl.col("synapses").sum().over(
            ["volume", "leftover_group"])).alias("share_within"))
    top = top.sort(["volume", "leftover_group", "synapses"],
                   descending=[False, False, True])
    top = (top.with_columns(pl.col("synapses").cum_count().over(
        ["volume", "leftover_group"]).alias("rank"))
        .filter(pl.col("rank") <= 25)
        .select("volume", "leftover_group", "rank", "roi", "synapses",
                "share_within"))
    top.write_csv(TABLES / "19_expanded_leftover_top_rois.csv")
    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/284_expanded_leftover_regions.py",
        "method": "FAFB/BANC equal split across distinct ROI tokens; MCNS "
                  "coarse share uses the disjoint top-level ROIs",
        "outputs": [str(TABLES / f) for f in (
            "18_expanded_leftover_region_occupancy.csv",
            "19_expanded_leftover_top_rois.csv")],
    }
    (RECORD / "run_manifest_284.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print("[284] done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
