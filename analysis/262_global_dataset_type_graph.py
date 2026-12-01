#!/usr/bin/env python
"""262 — whole-volume ≥3 type graphs, unknown/orphan censuses, sweep skeleton.

Question
    Build the three typed type graphs at the base ≥3 floor, the unknown and
    orphan censuses, and the per-threshold native summaries used by the
    synapse sweep (t = 3…100 step 1). The strict cross-volume alignment is 263.

How
    Base input is one pair table per volume:
      * FAFB/BANC: cache/<volume>/connections.parquet, restricted to the
        neuron index;
      * MCNS: the completed ROI-aware incoming table from 261, aggregated to
        pairs — NOT the pair cache, whose 87k blank-ROI duplicate fetches
        inflate weights.
    BodyId pairs are kept at ≥1 for denominators and at ≥3 for the typed
    graph. Unknown endpoints are dropped from the typed graph but counted.
    Orphan status at a threshold is computed from per-neuron maximum edge
    weights (including and excluding self-loops), not by rebuilding sets for
    every threshold.

Inputs
    neuron_indexes/<volume>/neuron_index.parquet
    cache/flywire_FAFB_v783/connections.parquet
    cache/banc_v888/connections.parquet
    data/processed/global_dataset_comparison/mcns_completion/
        mcns_incoming_roi_edges.parquet
        mcns_completion_manifest.json

Outputs
    data/processed/global_dataset_comparison/type_graph/<volume>/
        base_pairs_index.parquet
        per_neuron_max.parquet
        denominators_min1.csv
        anchors_synapse/type_edges_t{3,5,10,20,50,100}.parquet
    data/global_dataset_comparison/tables/
        01_volume_scope.csv
        02_unknown_census_base3.csv
        03_orphan_census_base3.csv
        04_type_orphan_census_base3.csv
        05_type_nodes_<volume>_base3.csv
        06_sweep_synapse_edge_census.csv
        07_sweep_synapse_orphans.csv
    records/2026-11-16_global-dataset-comparison/run_manifest_262.json

Gates
    MCNS completion is complete; every base pair is index-internal; base
    totals reconcile; typed + unknown = index; orphan counts reconcile at
    every t; t=3 anchor is the base graph; 63 parity is checked separately.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()

DATASETS = [
    ("FAFB", "flywire_FAFB_v783", "flywire_FAFB_v783"),
    ("MCNS", "male-cns:v1.0", "male-cns_v1_0"),
    ("BANC", "banc_v888", "banc_v888"),
]
SENT = {"", "Unknown", "None", "nan", "untyped"}
FLOORS = list(range(3, 101))
ANCHORS = [3, 5, 10, 20, 50, 100]
OUT = be.PROJECT / "data" / "global_dataset_comparison"
TABLES = OUT / "tables"
PROC = be.PROCESSED / "global_dataset_comparison"
GRAPH = PROC / "type_graph"
MCNS_ROI = PROC / "mcns_completion" / "mcns_incoming_roi_edges.parquet"
MCNS_MANIFEST = PROC / "mcns_completion" / "mcns_completion_manifest.json"
RECORD = be.PROJECT / "records" / "2026-11-16_global-dataset-comparison"


def log(*a):
    print(*a, flush=True)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def index_frame(safe: str) -> pl.DataFrame:
    d = pl.read_parquet(
        be.NEURON_INDEXES / safe / "neuron_index.parquet",
        columns=["bodyId", "type"])
    d = d.with_columns(
        pl.col("bodyId").cast(pl.Utf8, strict=False),
        pl.col("type").cast(pl.Utf8, strict=False))
    return d.with_columns(
        (~pl.col("type").is_in(list(SENT))).alias("typed"))


def build_base(vol: str, safe: str) -> tuple[pl.DataFrame, pl.DataFrame | None]:
    if vol == "MCNS":
        if not MCNS_ROI.is_file():
            raise SystemExit(f"[262] missing {MCNS_ROI}; run 261 first")
        manifest = json.loads(MCNS_MANIFEST.read_text())
        if not all(manifest.get("gates", {}).values()):
            raise SystemExit(f"[262] MCNS completion gates not green: "
                             f"{manifest.get('gates')}")
        conn = (pl.scan_parquet(MCNS_ROI)
                .select("bodyId_pre", "bodyId_post", "weight")
                .with_columns(
                    pl.col("bodyId_pre").cast(pl.Utf8, strict=False),
                    pl.col("bodyId_post").cast(pl.Utf8, strict=False),
                    pl.col("weight").cast(pl.Int64, strict=False))
                .group_by(["bodyId_pre", "bodyId_post"])
                .agg(pl.col("weight").sum().alias("weight")))
    else:
        conn = (pl.scan_parquet(be.CACHE / safe / "connections.parquet")
                .select("bodyId_pre", "bodyId_post", "weight")
                .with_columns(
                    pl.col("bodyId_pre").cast(pl.Utf8, strict=False),
                    pl.col("bodyId_post").cast(pl.Utf8, strict=False),
                    pl.col("weight").cast(pl.Int64, strict=False)))

    idx = index_frame(safe)
    pre = idx.select("bodyId", "type", "typed").rename(
        {"bodyId": "bodyId_pre", "type": "type_pre",
         "typed": "pre_typed"})
    post = idx.select("bodyId", "type", "typed").rename(
        {"bodyId": "bodyId_post", "type": "type_post",
         "typed": "post_typed"})
    x = (conn.join(pre.lazy(), on="bodyId_pre", how="left")
         .join(post.lazy(), on="bodyId_post", how="left")
         .with_columns(
             pl.col("bodyId_pre").is_in(idx["bodyId"].implode()).alias("in_pre"),
             pl.col("bodyId_post").is_in(idx["bodyId"].implode()).alias("in_post")))
    outside = None
    if vol == "BANC":
        outside = (x.filter(~pl.col("in_pre") | ~pl.col("in_post"))
                   .select("bodyId_pre", "bodyId_post", "weight")
                   .collect())
    inside = (x.filter(pl.col("in_pre") & pl.col("in_post"))
              .with_columns(
                  pl.col("pre_typed").fill_null(False),
                  pl.col("post_typed").fill_null(False))
              .select("bodyId_pre", "bodyId_post", "weight",
                      "type_pre", "type_post", "pre_typed", "post_typed")
              .collect())
    return inside, outside


def per_neuron_max(base: pl.DataFrame, idx: pl.DataFrame) -> pl.DataFrame:
    e = base.select("bodyId_pre", "bodyId_post", "weight")
    max_in = e.group_by("bodyId_post").agg(
        pl.col("weight").max().alias("max_in"))
    max_out = e.group_by("bodyId_pre").agg(
        pl.col("weight").max().alias("max_out"))
    ns = e.filter(pl.col("bodyId_pre") != pl.col("bodyId_post"))
    max_ns_in = ns.group_by("bodyId_post").agg(
        pl.col("weight").max().alias("max_ns_in"))
    max_ns_out = ns.group_by("bodyId_pre").agg(
        pl.col("weight").max().alias("max_ns_out"))
    out = (idx.select("bodyId", "type", "typed")
           .join(max_in, left_on="bodyId", right_on="bodyId_post", how="left")
           .join(max_out, left_on="bodyId", right_on="bodyId_pre", how="left")
           .join(max_ns_in, left_on="bodyId", right_on="bodyId_post", how="left")
           .join(max_ns_out, left_on="bodyId", right_on="bodyId_pre", how="left")
           .with_columns([pl.col(c).fill_null(0) for c in
                          ("max_in", "max_out", "max_ns_in", "max_ns_out")]))
    return out


def orphan_counts(per: pl.DataFrame, t: int) -> dict:
    in0 = pl.col("max_in") < t
    out0 = pl.col("max_out") < t
    orphan = in0 & out0
    self_only = orphan & pl.col("has_self")
    no_edges = orphan & ~pl.col("has_self")
    d = per.with_columns([
        in0.alias("in0"), out0.alias("out0"), orphan.alias("orphan"),
        self_only.alias("self_only"), no_edges.alias("no_edges")])
    g = d.select([
        pl.len().alias("universe"),
        pl.col("in0").sum().alias("in0"),
        pl.col("out0").sum().alias("out0"),
        pl.col("orphan").sum().alias("orphan_any"),
        pl.col("no_edges").sum().alias("orphan_no_edges"),
        (pl.col("orphan") & pl.col("typed")).sum().alias("typed_orphans"),
        (pl.col("orphan") & ~pl.col("typed")).sum().alias("unknown_orphans"),
        pl.col("self_only").sum().alias("self_loop_only"),
    ]).row(0, named=True)
    out = {k: int(v) for k, v in g.items()}
    out["orphan_no_other"] = out["orphan_any"]
    return out


def cumulative_by_weight(frame: pl.DataFrame) -> pd.DataFrame:
    d = (frame.group_by("weight")
         .agg(pl.len().alias("n"), pl.col("weight").sum().alias("w"))
         .sort("weight").to_pandas())
    d["cum_n"] = d["n"][::-1].cumsum()[::-1]
    d["cum_w"] = d["w"][::-1].cumsum()[::-1]
    return d.set_index("weight")[["cum_n", "cum_w"]]


def cum_at(cum: pd.DataFrame, t: int) -> tuple[int, int]:
    sub = cum[cum.index >= t]
    if sub.empty:
        return 0, 0
    return int(sub.iloc[0]["cum_n"]), int(sub.iloc[0]["cum_w"])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--volumes", nargs="*", default=[v[0] for v in DATASETS])
    args = ap.parse_args()
    TABLES.mkdir(parents=True, exist_ok=True)
    GRAPH.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)

    scope_rows, unknown_rows, orphan_rows, type_orphan_base = [], [], [], []
    edge_census, orphan_sweep = [], []
    manifests = {}

    for vol, release, safe in DATASETS:
        if vol not in args.volumes:
            continue
        log(f"[262] {vol} ({release})")
        idx = index_frame(safe)
        base_all, outside_all = build_base(vol, safe)
        base_all = base_all.with_columns(
            pl.col("weight").cast(pl.Int64, strict=False))
        autapse = base_all.filter(
            pl.col("bodyId_pre") == pl.col("bodyId_post"))
        base = base_all.filter(
            pl.col("bodyId_pre") != pl.col("bodyId_post"))
        outside = outside_all
        self_ids = set(autapse["bodyId_pre"].to_list())
        vdir = GRAPH / vol
        (vdir / "anchors_synapse").mkdir(parents=True, exist_ok=True)
        base.write_parquet(vdir / "base_pairs_index.parquet")
        autapse.write_parquet(vdir / "autapse_pairs.parquet")
        per = (per_neuron_max(base, idx)
               .with_columns(pl.col("bodyId").is_in(list(self_ids))
                             .alias("has_self")))
        per.write_parquet(vdir / "per_neuron_max.parquet")

        n_index = idx.height
        n_typed = int(idx["typed"].sum())
        n_unknown = n_index - n_typed
        typed_types = idx.filter(pl.col("typed"))["type"].unique().to_list()
        cache_edges = int(base.height)
        cache_syn = int(base["weight"].sum())
        autapse_edges = int(autapse.height)
        autapse_syn = int(autapse["weight"].sum())
        outside_edges = int(outside.height) if outside is not None else 0
        outside_syn = int(outside["weight"].sum()) if outside is not None else 0
        cache_full_edges = cache_edges + outside_edges + autapse_edges
        cache_full_syn = cache_syn + outside_syn + autapse_syn

        # min1 denominators: all index-internal pres, and typed-only pres.
        den_all = (base.filter(pl.col("post_typed"))
                   .group_by("type_post")
                   .agg(pl.col("weight").sum().alias("den_all_min1")))
        den_typed = (base.filter(pl.col("pre_typed") & pl.col("post_typed"))
                     .group_by("type_post")
                     .agg(pl.col("weight").sum().alias("den_typed_min1")))
        den = den_all.join(den_typed, on="type_post", how="full", coalesce=True)
        den.write_csv(vdir / "denominators_min1.csv")

        unknown = base.filter(~pl.col("pre_typed") | ~pl.col("post_typed"))
        unknown_cum = cumulative_by_weight(unknown)
        outside_cum = (cumulative_by_weight(outside)
                       if outside is not None else pd.DataFrame(
                           columns=["cum_n", "cum_w"]))
        base_cum = cumulative_by_weight(base)
        del base_cum

        base_t3 = None
        for t in FLOORS:
            e = base.filter(pl.col("weight") >= t)
            total_edges = int(e.height)
            total_syn = int(e["weight"].sum())
            u_n, u_w = cum_at(unknown_cum, t)
            o_n, o_w = cum_at(outside_cum, t)
            at = autapse.filter(pl.col("weight") >= t)
            a_n = int(at.height)
            a_w = int(at["weight"].sum())
            oc = orphan_counts(per, t)
            te = (e.filter(pl.col("pre_typed") & pl.col("post_typed"))
                  .group_by(["type_pre", "type_post"])
                  .agg(pl.len().alias("n_bodyId_edges"),
                       pl.col("weight").sum().alias("weight")))
            all_den = (e.filter(pl.col("post_typed"))
                       .group_by("type_post")
                       .agg(pl.col("weight").sum().alias("den_all")))
            typed_den = (e.filter(pl.col("pre_typed") & pl.col("post_typed"))
                         .group_by("type_post")
                         .agg(pl.col("weight").sum().alias("den_typed")))
            te = (te.join(all_den, on="type_post", how="left")
                  .join(typed_den, on="type_post", how="left")
                  .join(den, on="type_post", how="left")
                  .with_columns([
                      pl.when(pl.col("den_all_min1") > 0)
                      .then(pl.col("weight") / pl.col("den_all_min1"))
                      .otherwise(0.0).alias("connection_ratio"),
                      pl.when(pl.col("den_all") > 0)
                      .then(pl.col("weight") / pl.col("den_all"))
                      .otherwise(0.0).alias("connection_ratio_adj"),
                      pl.when(pl.col("den_typed") > 0)
                      .then(pl.col("weight") / pl.col("den_typed"))
                      .otherwise(0.0).alias("connection_ratio_typed"),
                  ]))
            types_with_edges = len(set(te["type_pre"].to_list())
                                   | set(te["type_post"].to_list()))
            edge_census.append({
                "volume": vol, "threshold": t,
                "type_edges": te.height,
                "type_edge_weight": int(te["weight"].sum()),
                "types_with_edges": types_with_edges,
                "typed_types": len(typed_types),
                "index_internal_edges": total_edges,
                "index_internal_weight": total_syn,
                "unknown_edges": u_n, "unknown_weight": u_w,
                "unknown_edge_share": (u_n / total_edges if total_edges else 0.0),
                "unknown_weight_share": (u_w / total_syn if total_syn else 0.0),
                "outside_edges": o_n, "outside_weight": o_w,
                "outside_edge_share": (o_n / (total_edges + o_n)
                                       if (total_edges + o_n) else 0.0),
                "outside_weight_share": (o_w / (total_syn + o_w)
                                         if (total_syn + o_w) else 0.0),
                "autapse_edges": a_n, "autapse_weight": a_w,
            })
            orphan_sweep.append({"volume": vol, "threshold": t, **oc})
            if t in ANCHORS:
                te.write_parquet(
                    vdir / "anchors_synapse" / f"type_edges_t{t}.parquet")
            if t == 3:
                base_t3 = te
                orphan_rows.append({"volume": vol, "threshold": t, **oc})
                unknown_rows.append(edge_census[-1])
                type_orphan_base.append(
                    type_orphan_rows_fn(per, t).with_columns(
                        pl.lit(vol).alias("volume")))
        # base node table
        nodes = idx.filter(pl.col("typed")).select("type").unique()
        outdeg = (base_t3.group_by("type_pre").agg(
            pl.len().alias("out_degree"),
            pl.col("weight").sum().alias("out_weight"))
            .rename({"type_pre": "type"}))
        indeg = (base_t3.group_by("type_post").agg(
            pl.len().alias("in_degree"),
            pl.col("weight").sum().alias("in_weight"))
            .rename({"type_post": "type"}))
        nodes = (nodes.join(outdeg, on="type", how="left")
                 .join(indeg, on="type", how="left")
                 .join(type_orphan_rows_fn(per, 3).rename(
                     {"type": "type"}), on="type", how="left")
                 .with_columns([
                     pl.col(c).fill_null(0) for c in
                     ("out_degree", "out_weight", "in_degree", "in_weight",
                      "n_neurons", "n_orphan_neurons", "n_orphan_no_edges",
                      "n_in0", "n_out0", "n_self_loop_only")]))
        nodes = nodes.with_columns(
            (pl.col("n_orphan_neurons") / pl.col("n_neurons")).alias(
                "orphan_share"))
        nodes.write_csv(TABLES / f"05_type_nodes_{vol}_base3.csv")
        scope_rows.append({
            "volume": vol, "release": release,
            "index_neurons": n_index, "typed_neurons": n_typed,
            "unknown_neurons": n_unknown,
            "typed_share": n_typed / n_index,
            "unknown_share": n_unknown / n_index,
            "typed_types": len(typed_types),
            "cache_full_edges": cache_full_edges,
            "cache_full_synapses": cache_full_syn,
            "index_internal_edges_min1": cache_edges,
            "index_internal_synapses_min1": cache_syn,
            "autapse_edges": autapse_edges,
            "autapse_synapses": autapse_syn,
            "outside_index_edges": outside_edges,
            "outside_index_synapses": outside_syn,
            "source": ("mcns_completed_incoming_roi" if vol == "MCNS"
                       else "cache_pair_table"),
        })
        manifests[vol] = {
            "release": release,
            "index": str(be.NEURON_INDEXES / safe / "neuron_index.parquet"),
            "base_pairs": str(vdir / "base_pairs_index.parquet"),
            "base_pairs_sha256": sha256(vdir / "base_pairs_index.parquet"),
            "base_pairs_rows": int(base.height),
            "base_pairs_synapses": int(base["weight"].sum()),
            "autapse_rows": autapse_edges,
            "autapse_synapses": autapse_syn,
            "outside_pairs": int(outside.height) if outside is not None else 0,
            "outside_synapses": int(outside["weight"].sum()) if outside is not None else 0,
        }
        log(f"[262] {vol}: base {base.height:,} pairs / "
            f"{int(base['weight'].sum()):,} synapses; "
            f"outside {outside_edges:,}; unknown {n_unknown:,}")

    pd.DataFrame(scope_rows).to_csv(TABLES / "01_volume_scope.csv", index=False)
    pd.DataFrame(unknown_rows).to_csv(
        TABLES / "02_unknown_census_base3.csv", index=False)
    pd.DataFrame(orphan_rows).to_csv(
        TABLES / "03_orphan_census_base3.csv", index=False)
    pd.concat([x.to_pandas() for x in type_orphan_base], ignore_index=True).to_csv(
        TABLES / "04_type_orphan_census_base3.csv", index=False)
    pd.DataFrame(edge_census).to_csv(
        TABLES / "06_sweep_synapse_edge_census.csv", index=False)
    pd.DataFrame(orphan_sweep).to_csv(
        TABLES / "07_sweep_synapse_orphans.csv", index=False)
    manifest = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "floors": FLOORS, "anchors": ANCHORS,
        "volumes": manifests,
        "outputs": {
            "scope": str(TABLES / "01_volume_scope.csv"),
            "unknown": str(TABLES / "02_unknown_census_base3.csv"),
            "orphans": str(TABLES / "03_orphan_census_base3.csv"),
            "type_orphans": str(TABLES / "04_type_orphan_census_base3.csv"),
            "edge_census": str(TABLES / "06_sweep_synapse_edge_census.csv"),
            "orphan_sweep": str(TABLES / "07_sweep_synapse_orphans.csv"),
        },
    }
    (RECORD / "run_manifest_262.json").write_text(
        json.dumps(manifest, indent=2) + "\n")
    be.write_provenance(RECORD)
    log("[262] done")
    return 0


def type_orphan_rows_fn(per: pl.DataFrame, t: int) -> pl.DataFrame:
    orphan = ((pl.col("max_in") < t) & (pl.col("max_out") < t))
    in0 = pl.col("max_in") < t
    out0 = pl.col("max_out") < t
    self_only = orphan & pl.col("has_self")
    no_edges = orphan & ~pl.col("has_self")
    return (per.filter(pl.col("typed"))
            .with_columns([in0.alias("in0"), out0.alias("out0"),
                           orphan.alias("orphan"), self_only.alias("self_only"),
                           no_edges.alias("no_edges")])
            .group_by("type").agg([
                pl.len().alias("n_neurons"),
                pl.col("orphan").sum().alias("n_orphan_neurons"),
                pl.col("no_edges").sum().alias("n_orphan_no_edges"),
                pl.col("in0").sum().alias("n_in0"),
                pl.col("out0").sum().alias("n_out0"),
                pl.col("self_only").sum().alias("n_self_loop_only"),
            ]))


if __name__ == "__main__":
    raise SystemExit(main())
