#!/usr/bin/env python
"""286 — 1-hop connectivity for the four global compartments.

Question
    What are the intra-module type edges, direct partners and 4×4 matrix for
    optic, central brain, VNC and GNG/SEZ at the ≥3-synapse 1-hop baseline?

How
    Use 285's bodyId partition. The edge set is the published brain graph plus
    full-volume edges touching a VNC bodyId, as in 278. Untyped endpoints are
    kept only for the reported untyped partner mass, not the 4×4 matrix.

Outputs
    data/global_module_compartments/tables/
        03_global_module_scope.csv
        04_intra_module_edges_<volume>.csv
        05_upstream_edges_<volume>.csv
        06_downstream_edges_<volume>.csv
        07_global_module_matrix_<volume>.csv
        08_global_module_top_partners.csv
    records/2026-11-16_global-module-compartments/run_manifest_286.json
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
import drocat_backend as be  # noqa: E402

be.use_drocat()

OUT = be.PROJECT / "data" / "global_module_compartments"
TABLES = OUT / "tables"
PROC = be.PROCESSED / "global_module_compartments"
EXP_PROC = be.PROCESSED / "sub_brain_regional_expanded"
RECORD = be.PROJECT / "records" / "2026-11-16_global-module-compartments"
MODULES = ["optic", "central_brain", "VNC", "GNG/SEZ"]
DATASETS = ["FAFB", "MCNS", "BANC"]


def load_278():
    spec = importlib.util.spec_from_file_location(
        "m278", Path(__file__).with_name("278_expanded_module_connectivity.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_all(vol: str) -> pl.DataFrame:
    a = pl.read_parquet(
        EXP_PROC / f"module_assignments_expanded_{vol}.parquet")
    g = pl.read_parquet(
        PROC / f"global_module_assignments_{vol}.parquet")
    a = a.with_columns(pl.col("bodyId").cast(pl.Utf8))
    g = g.with_columns(pl.col("bodyId").cast(pl.Utf8))
    a = a.join(g.select("bodyId", "global_module"), on="bodyId", how="left")
    return a.with_columns(
        pl.when(pl.col("typed"))
        .then(pl.col("global_module"))
        .otherwise(pl.lit("untyped")).alias("module"),
        pl.col("module_type").cast(pl.Utf8),
        pl.lit(True).alias("typed_flag"),
        pl.lit("").alias("cx_submodule"),
    ).select(
        "bodyId", "module", "module_type",
        pl.col("typed").alias("typed"),
        pl.lit(True).alias("_dummy"), "cx_submodule")


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)
    PROC.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    m278 = load_278()
    inventory = pd.read_csv(TABLES / "02_global_module_census.csv")
    scope, top_rows, gates = [], [], {}

    for vol in DATASETS:
        print(f"[286] {vol}")
        a = load_all(vol)
        # 278's attach expects len(typed) == rows; restore the boolean.
        a = a.with_columns(pl.col("typed"))
        allx = m278.attach(m278.load_edges(vol, a), a, vol)
        typed = allx.filter(pl.col("pre_typed") & pl.col("post_typed"))
        untyped = allx.filter(
            (pl.col("pre_typed") != pl.col("post_typed"))
            & pl.col("module_pre").is_not_null()
            & pl.col("module_post").is_not_null())

        te = (typed.group_by(
            ["module_pre", "module_post", "type_pre", "type_post"])
            .agg(pl.col("weight").sum().alias("weight"),
                 pl.len().alias("n_bodyId_edges"),
                 pl.col("bodyId_pre").n_unique().alias("n_pre_neurons"),
                 pl.col("bodyId_post").n_unique().alias("n_post_neurons")))
        den = (typed.group_by("type_post")
               .agg(pl.col("weight").sum().alias("den_post")))
        te = (te.join(den, on="type_post", how="left")
              .with_columns(
                  pl.when(pl.col("den_post") > 0)
                  .then(pl.col("weight") / pl.col("den_post"))
                  .otherwise(0.0).alias("connection_ratio_adj")))
        te.write_parquet(PROC / f"global_module_type_edges_{vol}.parquet")

        intra = (te.filter((pl.col("module_pre") == pl.col("module_post"))
                           & pl.col("module_pre").is_in(MODULES))
                 .with_columns(
                     pl.col("module_pre").alias("module"),
                     (pl.col("type_pre") == pl.col("type_post")).alias(
                         "same_native_type"))
                 .select("module", "type_pre", "type_post", "weight",
                         "n_bodyId_edges", "n_pre_neurons", "n_post_neurons",
                         "connection_ratio_adj", "same_native_type")
                 .sort(["module", "weight"], descending=[False, True]))
        intra.write_csv(TABLES / f"04_intra_module_edges_{vol}.csv")

        up_typed = (te.filter(pl.col("module_post").is_in(MODULES)
                              & (pl.col("module_pre") != pl.col("module_post")))
                    .group_by(["module_post", "module_pre", "type_pre"])
                    .agg([pl.col("weight").sum().alias("weight"),
                          pl.col("n_bodyId_edges").sum().alias("n_bodyId_edges"),
                          (pl.col("weight") * pl.col("connection_ratio_adj"))
                          .sum().alias("_wr")])
                    .with_columns(
                        pl.col("module_post").alias("module"),
                        pl.col("module_pre").alias("partner_module"),
                        pl.col("type_pre").alias("partner_type"),
                        (pl.col("_wr") / pl.col("weight")).alias("mean_ratio_adj"))
                    .drop("module_post", "module_pre", "type_pre", "_wr"))
        down_typed = (te.filter(pl.col("module_pre").is_in(MODULES)
                                & (pl.col("module_pre") != pl.col("module_post")))
                      .group_by(["module_pre", "module_post", "type_post"])
                      .agg([pl.col("weight").sum().alias("weight"),
                            pl.col("n_bodyId_edges").sum().alias("n_bodyId_edges"),
                            (pl.col("weight") * pl.col("connection_ratio_adj"))
                            .sum().alias("_wr")])
                      .with_columns(
                          pl.col("module_pre").alias("module"),
                          pl.col("module_post").alias("partner_module"),
                          pl.col("type_post").alias("partner_type"),
                          (pl.col("_wr") / pl.col("weight")).alias(
                              "mean_ratio_adj"))
                      .drop("module_pre", "module_post", "type_post", "_wr"))

        def untyped_rows(direction: str) -> pl.DataFrame:
            schema = {"module": pl.Utf8, "partner_module": pl.Utf8,
                      "partner_type": pl.Utf8, "weight": pl.Int64,
                      "n_bodyId_edges": pl.UInt32}
            if direction == "upstream":
                sub = untyped.filter(
                    pl.col("module_post").is_in(MODULES)
                    & (pl.col("module_pre") == "untyped"))
                g = (sub.group_by("module_post")
                     .agg(pl.len().alias("n_bodyId_edges"),
                          pl.col("weight").sum().alias("weight")))
                if not g.height:
                    return pl.DataFrame(schema=schema)
                return g.rename({"module_post": "module"}).with_columns(
                    pl.lit("untyped").alias("partner_module"),
                    pl.lit(f"UNKNOWN::{vol}").alias("partner_type"))
            sub = untyped.filter(
                pl.col("module_pre").is_in(MODULES)
                & (pl.col("module_post") == "untyped"))
            g = (sub.group_by("module_pre")
                 .agg(pl.len().alias("n_bodyId_edges"),
                      pl.col("weight").sum().alias("weight")))
            if not g.height:
                return pl.DataFrame(schema=schema)
            return g.rename({"module_pre": "module"}).with_columns(
                pl.lit("untyped").alias("partner_module"),
                pl.lit(f"UNKNOWN::{vol}").alias("partner_type"))

        up = pl.concat([up_typed, untyped_rows("upstream")],
                       how="diagonal_relaxed")
        down = pl.concat([down_typed, untyped_rows("downstream")],
                         how="diagonal_relaxed")
        for frame, name, target in ((up, "05_upstream", "up_full"),
                                    (down, "06_downstream", "down_full")):
            total = (frame.group_by("module")
                     .agg(pl.col("weight").sum().alias("_total")))
            frame = (frame.join(total, on="module", how="left")
                     .with_columns(
                         (pl.col("weight") / pl.col("_total")).alias(
                             "partner_share"))
                     .drop("_total")
                     .sort(["module", "weight"], descending=[False, True]))
            frame.write_csv(TABLES / f"{name}_edges_{vol}.csv")
            if target == "up_full":
                up_full = frame
            else:
                down_full = frame

        mat = (te.group_by(["module_pre", "module_post"])
               .agg(pl.len().alias("n_edges"),
                    pl.col("n_bodyId_edges").sum().alias("n_bodyId_edges"),
                    pl.col("weight").sum().alias("weight")))
        rows = []
        for s in MODULES:
            for t in MODULES:
                sub = mat.filter((pl.col("module_pre") == s)
                                 & (pl.col("module_post") == t))
                rows.append({
                    "source_module": s, "target_module": t,
                    "n_edges": int(sub["n_edges"].sum()) if sub.height else 0,
                    "n_bodyId_edges": int(sub["n_bodyId_edges"].sum())
                    if sub.height else 0,
                    "weight": int(sub["weight"].sum()) if sub.height else 0,
                })
        mm = pd.DataFrame(rows)
        inc = mm.groupby("target_module")["weight"].sum().rename(
            "incoming_weight")
        mm = mm.merge(inc, on="target_module", how="left")
        mm["connection_ratio"] = mm["weight"] / mm["incoming_weight"].replace(
            0, 1)
        mm.to_csv(TABLES / f"07_global_module_matrix_{vol}.csv", index=False)

        for direction, frame in (("upstream", up_full),
                                 ("downstream", down_full)):
            for module in MODULES:
                part = (frame.filter(pl.col("module") == module)
                        .sort("weight", descending=True).head(20))
                for rank, r in enumerate(part.iter_rows(named=True), 1):
                    top_rows.append({
                        "volume": vol, "module": module,
                        "direction": direction, "rank": rank,
                        "partner_type": r["partner_type"],
                        "partner_module": r["partner_module"],
                        "weight": int(r["weight"]),
                        "n_bodyId_edges": int(r["n_bodyId_edges"]),
                        "partner_share": float(r["partner_share"]),
                        "mean_ratio_adj": (float(r["mean_ratio_adj"])
                                           if r["mean_ratio_adj"] is not None
                                           else None),
                    })

        for module in MODULES:
            inv = inventory[(inventory.volume == vol)
                            & (inventory.module == module)]
            n = int(inv.n_neurons.sum()) if len(inv) else 0
            intr = intra.filter(pl.col("module") == module)
            upm = up_full.filter(pl.col("module") == module)
            dnm = down_full.filter(pl.col("module") == module)
            scope.append({
                "volume": vol, "module": module,
                "n_types": int(a.filter((pl.col("module") == module)
                                        & pl.col("typed"))["module_type"].n_unique()),
                "n_neurons": n,
                "intra_edges": int(intr.height),
                "intra_weight": int(intr["weight"].sum()),
                "upstream_edges": int(upm.height),
                "upstream_weight": int(upm["weight"].sum()),
                "downstream_edges": int(dnm.height),
                "downstream_weight": int(dnm["weight"].sum()),
                "untyped_upstream_weight": int(
                    upm.filter(pl.col("partner_module") == "untyped")["weight"].sum()),
                "untyped_downstream_weight": int(
                    dnm.filter(pl.col("partner_module") == "untyped")["weight"].sum()),
            })
        gates[f"typed_total_{vol}"] = int(a.filter(pl.col("typed")).height) == int(
            pd.DataFrame(scope).query("volume == @vol")["n_neurons"].sum())
        print(f"[286] {vol}: typed edges {typed.height:,}; intra {intra.height:,}; "
              f"up {up_full.height:,}; down {down_full.height:,}")

    sc = pd.DataFrame(scope)
    sc.to_csv(TABLES / "03_global_module_scope.csv", index=False)
    pd.DataFrame(top_rows).to_csv(
        TABLES / "08_global_module_top_partners.csv", index=False)
    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/286_global_module_connectivity.py",
        "modules": MODULES,
        "matrix_order": MODULES,
        "gates": {k: bool(v) for k, v in gates.items()},
        "outputs": sorted([p.name for p in TABLES.glob("*.csv")]),
    }
    (RECORD / "run_manifest_286.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print("[286] done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
