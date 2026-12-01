#!/usr/bin/env python
"""278 — expanded 1-hop connectivity for CX, VNC and SEZ.

Question
    How do the expanded top-level modules (optic, MB, clock, LH, AL, CX, VNC,
    SEZ) connect inside themselves and to each other at the ≥3-synapse 1-hop
    baseline? CX is split into CX_FB/CX_EB/CX_other views.

How
    Join 277's bodyId assignments to each volume's full-volume indexed pair
    table. FAFB remains brain-only; MCNS/BANC use `base_pairs_index.parquet` so
    VNC is represented. Existing module diagonals are gated against the
    published seven-module lane. No paths, no multi-hop, no autapses.

Outputs
    data/sub_brain_regional_expanded/tables/
        03_module_scope.csv
        04_intra_module_edges_<volume>.csv
        04b_cx_submodule_edges_<volume>.csv
        05_upstream_edges_<volume>.csv
        06_downstream_edges_<volume>.csv
        07_module_matrix_<volume>.csv
        08_module_top_partners.csv
    data/processed/sub_brain_regional_expanded/module_type_edges_<volume>.parquet
    records/2026-11-16_expanded-region-modules/run_manifest_278.json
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

OUT = be.PROJECT / "data" / "sub_brain_regional_expanded"
TABLES = OUT / "tables"
PROC = be.PROCESSED / "sub_brain_regional_expanded"
OLD_PROC = be.PROCESSED / "sub_brain_regional"
GRAPH = be.PROCESSED / "global_dataset_comparison" / "type_graph"
RECORD = be.PROJECT / "records" / "2026-11-16_expanded-region-modules"
MODULES = ["optic", "MB", "clock", "LH", "AL", "CX", "VNC", "SEZ"]
MATRIX_ORDER = MODULES + ["other"]
PAIR_SOURCE = {
    "FAFB": {"brain": GRAPH / "FAFB" / "base_pairs_index.parquet"},
    "MCNS": {"brain": GRAPH / "MCNS" / "mcns_brain_pairs.parquet",
             "full": GRAPH / "MCNS" / "base_pairs_index.parquet"},
    "BANC": {"brain": GRAPH / "BANC" / "banc_brain_pairs.parquet",
             "full": GRAPH / "BANC" / "base_pairs_index.parquet"},
}
OLD_MODULES = ["optic", "MB", "clock", "LH", "AL"]


def load_assign(vol: str) -> pl.DataFrame:
    a = pl.read_parquet(PROC / f"module_assignments_expanded_{vol}.parquet")
    return a.with_columns(
        pl.col("bodyId").cast(pl.Utf8, strict=False),
        pl.col("module").cast(pl.Utf8, strict=False),
        pl.col("module_type").cast(pl.Utf8, strict=False),
        pl.col("cx_submodule").cast(pl.Utf8, strict=False).fill_null(""))


def _read_edges(path: Path) -> pl.DataFrame:
    return (pl.scan_parquet(path)
            .select("bodyId_pre", "bodyId_post", "weight")
            .with_columns(
                pl.col("bodyId_pre").cast(pl.Utf8, strict=False),
                pl.col("bodyId_post").cast(pl.Utf8, strict=False),
                pl.col("weight").cast(pl.Int64, strict=False))
            .filter((pl.col("weight") >= 3)
                    & (pl.col("bodyId_pre") != pl.col("bodyId_post")))
            .collect())


def load_edges(vol: str, a: pl.DataFrame) -> pl.DataFrame:
    """Brain graph plus full-volume edges touching a VNC bodyId.

    The published brain-only MCNS table is not a simple restriction of the full
    table (its brain-brain MB block is materially smaller), so use the published
    brain table for brain-brain edges and the full table only for VNC edges.
    """
    brain = _read_edges(PAIR_SOURCE[vol]["brain"])
    if vol == "FAFB":
        return brain
    vnc = set(a.filter(pl.col("module") == "VNC")["bodyId"].to_list())
    brain = brain.filter(
        ~pl.col("bodyId_pre").is_in(vnc) & ~pl.col("bodyId_post").is_in(vnc))
    full = _read_edges(PAIR_SOURCE[vol]["full"])
    vnc_e = full.filter(
        pl.col("bodyId_pre").is_in(vnc) | pl.col("bodyId_post").is_in(vnc))
    return pl.concat([brain, vnc_e], how="vertical_relaxed").unique(
        subset=["bodyId_pre", "bodyId_post"], keep="first")


def attach(e: pl.DataFrame, a: pl.DataFrame, vol: str):
    pre = a.select("bodyId", "module", "module_type", "typed",
                   "cx_submodule").rename(
        {"bodyId": "bodyId_pre", "module": "module_pre",
         "module_type": "type_pre", "typed": "pre_typed",
         "cx_submodule": "sub_pre"})
    post = a.select("bodyId", "module", "module_type", "typed",
                    "cx_submodule").rename(
        {"bodyId": "bodyId_post", "module": "module_post",
         "module_type": "type_post", "typed": "post_typed",
         "cx_submodule": "sub_post"})
    x = (e.join(pre, on="bodyId_pre", how="left")
         .join(post, on="bodyId_post", how="left"))
    missing = x.filter(pl.col("module_pre").is_null()
                       | pl.col("module_post").is_null())
    if missing.height:
        print(f"[278] {vol}: dropping {missing.height:,} edges with an "
              f"endpoint outside the expanded index")
        x = x.filter(pl.col("module_pre").is_not_null()
                     & pl.col("module_post").is_not_null())
    return x.with_columns(
        pl.col("pre_typed").fill_null(False),
        pl.col("post_typed").fill_null(False),
        pl.col("sub_pre").fill_null(""), pl.col("sub_post").fill_null(""))


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)
    PROC.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    inventory = pd.read_csv(TABLES / "02_module_type_inventory.csv")
    scope_rows, top_rows, gates = [], [], {}

    for vol in ("FAFB", "MCNS", "BANC"):
        print(f"[278] {vol}")
        a = load_assign(vol)
        allx = attach(load_edges(vol, a), a, vol)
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
        te.write_parquet(PROC / f"module_type_edges_{vol}.parquet")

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

        cx = (typed.filter((pl.col("module_pre") == "CX")
                           & (pl.col("module_post") == "CX"))
              .group_by(["sub_pre", "sub_post", "type_pre", "type_post"])
              .agg(pl.col("weight").sum().alias("weight"),
                   pl.len().alias("n_bodyId_edges"),
                   pl.col("bodyId_pre").n_unique().alias("n_pre_neurons"),
                   pl.col("bodyId_post").n_unique().alias("n_post_neurons"))
              .sort(["sub_pre", "sub_post", "weight"],
                    descending=[False, False, True]))
        cx.write_csv(TABLES / f"04b_cx_submodule_edges_{vol}.csv")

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
                        (pl.col("_wr") / pl.col("weight")).alias(
                            "mean_ratio_adj"))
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
        mat = mat.filter(pl.col("module_pre").is_in(MATRIX_ORDER)
                         & pl.col("module_post").is_in(MATRIX_ORDER))
        rows = []
        for s in MATRIX_ORDER:
            for t in MATRIX_ORDER:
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
        mm.to_csv(TABLES / f"07_module_matrix_{vol}.csv", index=False)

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

        typed_total = int(a.filter(pl.col("typed")).height)
        for module in MODULES:
            inv = inventory[(inventory.volume == vol)
                            & (inventory.module == module)]
            n_neurons = int(inv["n_neurons"].sum()) if len(inv) else 0
            n_types = int(inv.module_type.nunique()) if n_neurons else 0
            intr = intra.filter(pl.col("module") == module)
            upm = up_full.filter(pl.col("module") == module)
            dnm = down_full.filter(pl.col("module") == module)
            scope_rows.append({
                "volume": vol, "module": module,
                "n_types": n_types, "n_neurons": n_neurons,
                "neuron_share_typed": n_neurons / typed_total,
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
        # Gate the five published modules' diagonals against the old lane.
        for module in OLD_MODULES:
            old = pd.read_csv(
                OLD_PROC.parent.parent / "sub_brain_regional" / "tables" /
                f"04_intra_module_edges_{vol}.csv")
            old_w = int(old[old.module == module]["weight"].sum())
            new_w = int(intra.filter(pl.col("module") == module)["weight"].sum())
            gates[f"intra_{module}_{vol}"] = (old_w == new_w, old_w, new_w)
        print(f"[278] {vol}: typed edges {typed.height:,}; "
              f"intra {intra.height:,}; up {up_full.height:,}; "
              f"down {down_full.height:,}; untyped {untyped.height:,}")

    pd.DataFrame(scope_rows).to_csv(
        TABLES / "03_module_scope.csv", index=False)
    pd.DataFrame(top_rows).to_csv(
        TABLES / "08_module_top_partners.csv", index=False)
    gate_report = {k: {"pass": bool(v[0]), "old": v[1], "new": v[2]}
                   for k, v in gates.items() if isinstance(v, tuple)}
    sc = pd.DataFrame(scope_rows)
    gate_report["vnc_only_MCNS_BANC"] = {
        "pass": int(sc[sc.volume.eq("FAFB") & sc.module.eq("VNC")]
                    ["n_neurons"].iloc[0]) == 0,
        "note": "FAFB has no VNC row by design",
    }
    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/278_expanded_module_connectivity.py",
        "modules": MODULES, "matrix_order": MATRIX_ORDER,
        "pair_source": {k: {q: str(p) for q, p in v.items()}
                        for k, v in PAIR_SOURCE.items()},
        "scope": "FAFB brain-only; MCNS/BANC brain graph plus full-volume edges "
                 "touching a VNC bodyId",
        "gates": gate_report,
        "outputs": sorted([p.name for p in TABLES.glob("*.csv")]),
    }
    (RECORD / "run_manifest_278.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print("[278] done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
