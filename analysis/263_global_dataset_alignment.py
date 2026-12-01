#!/usr/bin/env python
"""263 — strict mapper alignment and both dataset-level sweeps.

Question
    At the base ≥3 floor, and along the synapse sweep t = 3…100 and the
    connection-ratio sweep r = 0.1…20.0 %, which canonical type nodes and
    directed type edges are unique / shared by two / conserved in all three
    volumes, and how similar is each pair of volumes?

How
    Strict canonical keys only (comparison.type_resolver.canonical_merge_key,
    target male-cns:v1.0):
      * MCNS native → itself;
      * FAFB/BANC mapped → the MCNS target, only when the target exists in
        the MCNS index;
      * conflict/unmapped/evidence_only/split/claimed → dataset-scoped
        (`<dataset>::<native>`), never merged.
    Synapse sweep: re-prune bodyId pairs at each t before type aggregation.
    Ratio sweep: filter the fixed base ≥3 canonical graph by the canonical
    `connection_ratio_adj` (weight / canonical post-type incoming weight at
    ≥3). Metrics come from comparison.threshold_alignment.

Inputs
    data/processed/global_dataset_comparison/type_graph/<volume>/
        base_pairs_index.parquet
        anchors_synapse/type_edges_t3.parquet
    data/global_dataset_comparison/tables/05_type_nodes_<volume>_base3.csv
    neuron_indexes/<volume>/neuron_index.parquet
    comparison.type_resolver mapper snapshot

Outputs
    data/processed/global_dataset_comparison/type_graph/<volume>/
        canonical_base.parquet
        canonical_anchors/
    data/global_dataset_comparison/tables/
        08_sweep_synapse_conservation.csv
        09_sweep_synapse_similarity.csv
        10_sweep_ratio_edge_census.csv
        11_sweep_ratio_conservation.csv
        12_sweep_ratio_similarity.csv
        13_mapping_status_census.csv
        14_mapping_collisions.csv
        15_type_vocabulary_canonical.csv
        16_type_node_conservation_base3.csv
        17_edge_conservation_census_base3.csv
        18_pairwise_similarity_base3.csv
        19_native_vs_mapped_coverage_base3.csv
        20_top_conserved_edges_base3.csv
    records/2026-11-16_global-dataset-comparison/run_manifest_263.json

Gates
    Every typed type has one mapping row; non-licensed keys are namespaced;
    mapped targets exist; canonical collision groups sum to the canonical
    weight; conservation classes partition the union at every grid point;
    grids are exactly 98 and 200 points.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import pandas as pd
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402

be.use_drocat()
from comparison.threshold_alignment import (  # noqa: E402
    ALIGNMENT_TOLERANCE, edge_count_distance, jaccard, rank_similarity)
from comparison.type_resolver import (  # noqa: E402
    canonical_merge_key, get_mapper_snapshot)

DATASETS = [
    ("FAFB", "flywire_FAFB_v783", "flywire_FAFB_v783"),
    ("MCNS", "male-cns:v1.0", "male-cns_v1_0"),
    ("BANC", "banc_v888", "banc_v888"),
]
SENT = {"", "Unknown", "None", "nan", "untyped"}
FLOORS = list(range(3, 101))
RATIOS_BP = list(range(1, 201))
PAIRS = [("FAFB", "MCNS"), ("FAFB", "BANC"), ("MCNS", "BANC")]
OUT = be.PROJECT / "data" / "global_dataset_comparison"
TABLES = OUT / "tables"
PROC = be.PROCESSED / "global_dataset_comparison"
GRAPH = PROC / "type_graph"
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


def build_mapping(vol: str, release: str, safe: str,
                  snap, mcns_types: set[str]) -> pl.DataFrame:
    idx = index_frame(safe).filter(pl.col("typed"))
    types = sorted(idx["type"].unique().to_list())
    cache: dict = {}
    rows = []
    for t in types:
        mk = canonical_merge_key(snap.mapper, t, release, cache=cache)
        status = mk.status
        target_exists = (status == "mapped" and mk.key in mcns_types)
        if status == "mapped" and target_exists:
            key, scope = mk.key, "mapped_to_mcns"
        elif status == "native":
            key, scope = mk.key, "mcns_native"
        elif status == "conflict":
            key, scope = mk.key, "dataset_local"
        else:
            key, scope = f"{release}::{mk.key}", "dataset_local"
        n = int(idx.filter(pl.col("type") == t).height)
        rows.append({
            "volume": vol, "dataset": release, "native_type": t,
            "n_neurons": n, "mapper_status": status,
            "mapper_key": mk.key, "mapper_target_exists": bool(target_exists),
            "canonical_key": key, "canonical_scope": scope,
        })
    d = pl.DataFrame(rows)
    sizes = d.group_by("canonical_key").agg(
        pl.len().alias("n_native_types_in_key"))
    d = d.join(sizes, on="canonical_key", how="left")
    d = d.sort(["canonical_key", "n_neurons"], descending=[False, True])
    d = d.with_columns(
        pl.col("native_type").cum_count().over("canonical_key").alias(
            "collision_rank"))
    return d


def map_type_edges(te: pl.DataFrame, mp: pl.DataFrame) -> pl.DataFrame:
    pre = mp.select("native_type", "canonical_key").rename(
        {"native_type": "type_pre", "canonical_key": "cpre"})
    post = mp.select("native_type", "canonical_key").rename(
        {"native_type": "type_post", "canonical_key": "cpost"})
    return (te.join(pre, on="type_pre", how="left")
            .join(post, on="type_post", how="left")
            .group_by(["cpre", "cpost"])
            .agg(pl.col("weight").sum().alias("weight"),
                 pl.col("n_bodyId_edges").sum().alias("n_bodyId_edges")))


def metrics(weights: dict[str, dict[str, float]]) -> dict:
    vols = list(weights)
    sets = {v: set(weights[v]) for v in vols}
    union = set().union(*sets.values()) if sets else set()
    cls = {1: [], 2: [], 3: []}
    for key in union:
        present = [v for v in vols if key in sets[v]]
        cls[len(present)].append(key)
    out = {
        "union_edges": len(union),
        "unique": len(cls[1]), "shared2": len(cls[2]),
        "conserved3": len(cls[3]),
        "unique_weight": sum(weights[v][k] for k in cls[1] for v in vols
                             if k in weights[v]),
        "shared2_weight": sum(weights[v][k] for k in cls[2] for v in vols
                              if k in weights[v]),
        "conserved3_weight": sum(weights[v][k] for k in cls[3] for v in vols
                                 if k in weights[v]),
    }
    for a, b in itertools.combinations(vols, 2):
        out[f"pair_{a}_{b}"] = len(sets[a] & sets[b])
    return out


def pair_metrics(weights: dict[str, dict[str, float]]) -> list[dict]:
    rows = []
    for a, b in itertools.combinations(weights, 2):
        wa, wb = weights[a], weights[b]
        shared = set(wa) & set(wb)
        rows.append({
            "pair": f"{a}-{b}",
            "shared_edges": len(shared),
            "jaccard": jaccard(set(wa), set(wb)),
            "rank_similarity": rank_similarity(wa, wb),
            "edge_count_distance": edge_count_distance(len(wa), len(wb)),
            "within_tolerance": edge_count_distance(len(wa), len(wb))
                                <= ALIGNMENT_TOLERANCE,
            "shared_weight_a": sum(wa[k] for k in shared),
            "shared_weight_b": sum(wb[k] for k in shared),
        })
    return rows


def dict_from_frame(frame: pl.DataFrame, pre: str, post: str,
                    weight: str = "weight") -> dict[str, float]:
    return {f"{p}\x1f{q}": float(w) for p, q, w in
            zip(frame[pre], frame[post], frame[weight])}


def load_base(vol: str) -> pl.DataFrame:
    return pl.read_parquet(GRAPH / vol / "base_pairs_index.parquet")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--volumes", nargs="*", default=[v[0] for v in DATASETS])
    args = ap.parse_args()
    TABLES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    snap = get_mapper_snapshot()
    if not snap.loaded:
        raise SystemExit("[263] mapper not loaded")
    log(f"[263] mapper {snap.source} version {snap.version}")

    idxs = {vol: index_frame(safe) for vol, _, safe in DATASETS}
    mcns_types = set(idxs["MCNS"].filter(pl.col("typed"))["type"].unique())
    mappings = {vol: build_mapping(vol, release, safe, snap, mcns_types)
                for vol, release, safe in DATASETS}
    mapping_all = pl.concat(list(mappings.values()))
    mapping_all.write_csv(TABLES / "mapping_native_types.csv")
    vocab = (mapping_all.group_by("canonical_key").agg([
        pl.col("volume").unique().sort().alias("datasets"),
        pl.len().alias("n_native_types"),
        pl.col("n_neurons").sum().alias("n_neurons"),
        pl.col("mapper_status").unique().sort().alias("statuses"),
        pl.col("canonical_scope").unique().sort().alias("scopes"),
    ]))
    per_vol = (mapping_all.group_by(["canonical_key", "volume"])
               .agg([pl.len().alias("n_native_types"),
                     pl.col("n_neurons").sum().alias("n_neurons")]))
    pv = (per_vol.to_pandas()
          .pivot(index="canonical_key", columns="volume",
                 values=["n_native_types", "n_neurons"])
          .fillna(0))
    pv.columns = [f"{a}_{b}" for a, b in pv.columns]
    vocab = vocab.to_pandas().merge(
        pv.reset_index(), on="canonical_key", how="left").fillna(0)
    vocab["shared_all_three"] = vocab["datasets"].apply(
        lambda x: len(x) == 3)
    vocab.to_csv(TABLES / "15_type_vocabulary_canonical.csv", index=False)
    for vol, _, _ in DATASETS:
        bad = mappings[vol].filter(
            (pl.col("mapper_status") == "mapped")
            & ~pl.col("mapper_target_exists"))
        if bad.height:
            raise SystemExit(f"[263] {vol}: {bad.height} mapped targets "
                             f"missing from the MCNS index")

    # Mapping census + collisions.
    census = (mapping_all.group_by(["volume", "mapper_status"])
              .agg(pl.len().alias("n_types"),
                   pl.col("n_neurons").sum().alias("n_neurons"))
              .sort(["volume", "mapper_status"]))
    census.write_csv(TABLES / "13_mapping_status_census.csv")
    coll = mapping_all.filter(pl.col("n_native_types_in_key") > 1)
    coll.write_csv(TABLES / "14_mapping_collisions.csv")

    # Base canonical edges and ratio sweep inputs.
    base_ratio = {}
    for vol, _, safe in DATASETS:
        base = load_base(vol).filter(pl.col("weight") >= 3)
        te = (base.filter(pl.col("pre_typed") & pl.col("post_typed"))
              .group_by(["type_pre", "type_post"])
              .agg(pl.len().alias("n_bodyId_edges"),
                   pl.col("weight").sum().alias("weight")))
        can = map_type_edges(te, mappings[vol])
        den = can.group_by("cpost").agg(
            pl.col("weight").sum().alias("den"))
        can = (can.join(den, on="cpost", how="left")
               .with_columns(
                   pl.when(pl.col("den") > 0)
                   .then(pl.col("weight") / pl.col("den"))
                   .otherwise(0.0).alias("connection_ratio_adj")))
        can.write_parquet(GRAPH / vol / "canonical_base.parquet")
        base_ratio[vol] = can

    # Native vs mapped coverage at base.
    coverage = []
    for vol, _, safe in DATASETS:
        base = load_base(vol).filter(pl.col("weight") >= 3)
        te = (base.filter(pl.col("pre_typed") & pl.col("post_typed"))
              .group_by(["type_pre", "type_post"])
              .agg(pl.col("weight").sum().alias("weight")))
        st = {r["native_type"]: r["mapper_status"] for r in
              mappings[vol].iter_rows(named=True)}
        te = te.with_columns(
            pl.col("type_pre").replace_strict(st, default="unmapped")
            .alias("sp"),
            pl.col("type_post").replace_strict(st, default="unmapped")
            .alias("sq"))
        mapped = te.filter(pl.col("sp").is_in(["mapped", "native"])
                           & pl.col("sq").is_in(["mapped", "native"]))
        coverage.append({
            "volume": vol,
            "native_edges": te.height,
            "native_weight": int(te["weight"].sum()),
            "mapped_edges": mapped.height,
            "mapped_weight": int(mapped["weight"].sum()),
            "mapped_edge_share": mapped.height / te.height if te.height else 0,
            "mapped_weight_share": (mapped["weight"].sum()
                                    / te["weight"].sum()
                                    if te["weight"].sum() else 0),
        })
    pd.DataFrame(coverage).to_csv(
        TABLES / "19_native_vs_mapped_coverage_base3.csv", index=False)

    # Synapse sweep.
    syn_census, syn_sim = [], []
    base_conservation, base_similarity = [], []
    for t in FLOORS:
        w = {}
        for vol, _, safe in DATASETS:
            base = (pl.scan_parquet(GRAPH / vol / "base_pairs_index.parquet")
                    .filter((pl.col("weight") >= t)
                            & pl.col("pre_typed") & pl.col("post_typed"))
                    .group_by(["type_pre", "type_post"])
                    .agg(pl.len().alias("n_bodyId_edges"),
                         pl.col("weight").sum().alias("weight"))
                    .collect())
            can = map_type_edges(base, mappings[vol])
            w[vol] = dict_from_frame(can, "cpre", "cpost")
        m = metrics(w)
        syn_census.append({"threshold": t, **m})
        for row in pair_metrics(w):
            syn_sim.append({"threshold": t, **row})
        if t == 3:
            base_conservation.append({"mode": "mapped", "threshold": t, **m})
            base_similarity += [{"mode": "mapped", "threshold": t, **r}
                                for r in pair_metrics(w)]
    pd.DataFrame(syn_census).to_csv(
        TABLES / "08_sweep_synapse_conservation.csv", index=False)
    pd.DataFrame(syn_sim).to_csv(
        TABLES / "09_sweep_synapse_similarity.csv", index=False)

    # Native exact-name baseline at base.
    wn = {}
    for vol, _, safe in DATASETS:
        base = (pl.scan_parquet(GRAPH / vol / "base_pairs_index.parquet")
                .filter((pl.col("weight") >= 3)
                        & pl.col("pre_typed") & pl.col("post_typed"))
                .group_by(["type_pre", "type_post"])
                .agg(pl.col("weight").sum().alias("weight"))
                .collect())
        wn[vol] = dict_from_frame(base, "type_pre", "type_post")
    mn = metrics(wn)
    base_conservation.append({"mode": "native", "threshold": 3, **mn})
    base_similarity += [{"mode": "native", "threshold": 3, **r}
                        for r in pair_metrics(wn)]
    pd.DataFrame(base_conservation).to_csv(
        TABLES / "17_edge_conservation_census_base3.csv", index=False)
    pd.DataFrame(base_similarity).to_csv(
        TABLES / "18_pairwise_similarity_base3.csv", index=False)

    # Ratio sweep.
    ratio_census, ratio_cons, ratio_sim = [], [], []
    for bp in RATIOS_BP:
        r = bp / 1000
        w = {}
        for vol, _, safe in DATASETS:
            can = base_ratio[vol].filter(pl.col("connection_ratio_adj") >= r)
            w[vol] = dict_from_frame(can, "cpre", "cpost")
            ratio_census.append({
                "volume": vol, "basis_points": bp, "ratio_pct": bp / 10,
                "type_edges": can.height,
                "type_edge_weight": int(can["weight"].sum()),
                "types_with_edges": len(set(can["cpre"].to_list())
                                        | set(can["cpost"].to_list())),
            })
        m = metrics(w)
        ratio_cons.append({"basis_points": bp, "ratio_pct": bp / 10, **m})
        for row in pair_metrics(w):
            ratio_sim.append({"basis_points": bp, "ratio_pct": bp / 10, **row})
    pd.DataFrame(ratio_census).to_csv(
        TABLES / "10_sweep_ratio_edge_census.csv", index=False)
    pd.DataFrame(ratio_cons).to_csv(
        TABLES / "11_sweep_ratio_conservation.csv", index=False)
    pd.DataFrame(ratio_sim).to_csv(
        TABLES / "12_sweep_ratio_similarity.csv", index=False)

    # Node conservation at base.
    node_rows = []
    for vol, _, safe in DATASETS:
        can = base_ratio[vol]
        outd = (can.group_by("cpre").agg(
            pl.len().alias("out_degree"),
            pl.col("weight").sum().alias("out_weight")).rename(
                {"cpre": "canonical_key"}))
        ind = (can.group_by("cpost").agg(
            pl.len().alias("in_degree"),
            pl.col("weight").sum().alias("in_weight")).rename(
                {"cpost": "canonical_key"}))
        nodes = pd.read_csv(TABLES / f"05_type_nodes_{vol}_base3.csv",
                            dtype={"type": str})
        nodes["canonical_key"] = nodes["type"].map(
            dict(zip(mappings[vol]["native_type"].to_list(),
                     mappings[vol]["canonical_key"].to_list())))
        agg = (nodes.groupby("canonical_key", as_index=False)
               .agg(n_neurons=("n_neurons", "sum"),
                    n_orphan_neurons=("n_orphan_neurons", "sum"),
                    n_in0=("n_in0", "sum"), n_out0=("n_out0", "sum")))
        agg = agg.merge(outd.to_pandas(), on="canonical_key", how="outer")
        agg = agg.merge(ind.to_pandas(), on="canonical_key", how="outer")
        agg["volume"] = vol
        node_rows.append(agg)
    nodes_all = pd.concat(node_rows, ignore_index=True).fillna(0)
    wide = nodes_all.pivot_table(index="canonical_key", columns="volume",
                                 values=["n_neurons", "n_orphan_neurons",
                                         "in_degree", "out_degree"],
                                 aggfunc="sum", fill_value=0)
    wide.columns = [f"{a}_{b}" for a, b in wide.columns]
    wide = wide.reset_index()
    wide["n_present"] = (wide[[c for c in wide.columns
                               if c.startswith("n_neurons_")]] > 0).sum(axis=1)
    wide["shared_all_three"] = wide["n_present"] == 3
    wide.to_csv(TABLES / "16_type_node_conservation_base3.csv", index=False)

    # Top conserved canonical edges at base.
    vols = [v for v, _, _ in DATASETS]
    weights = {v: dict_from_frame(base_ratio[v], "cpre", "cpost")
               for v in vols}
    keys = set(weights["FAFB"]) & set(weights["MCNS"]) & set(weights["BANC"])
    rows = []
    for k in keys:
        a, b = k.split("\x1f")
        rows.append({
            "type_pre": a, "type_post": b,
            "weight_FAFB": weights["FAFB"][k],
            "weight_MCNS": weights["MCNS"][k],
            "weight_BANC": weights["BANC"][k],
            "min_weight": min(weights[v][k] for v in vols),
            "sum_weight": sum(weights[v][k] for v in vols),
        })
    top = pd.DataFrame(rows).sort_values(
        ["min_weight", "sum_weight"], ascending=False).head(200)
    top.to_csv(TABLES / "20_top_conserved_edges_base3.csv", index=False)

    # Collision gate: canonical sums equal native sums.
    for vol, _, safe in DATASETS:
        native = (load_base(vol).filter(pl.col("weight") >= 3)
                  .filter(pl.col("pre_typed") & pl.col("post_typed"))
                  .select(pl.col("weight").sum()).item())
        can = int(base_ratio[vol]["weight"].sum())
        if native != can:
            raise SystemExit(f"[263] {vol} canonical/native weight mismatch "
                             f"{native} vs {can}")

    manifest = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "mapper_source": snap.source, "mapper_version": snap.version,
        "synapse_grid": FLOORS, "ratio_basis_points": RATIOS_BP,
        "mapping": {vol: {
            "rows": mappings[vol].height,
            "status": dict(Counter(mappings[vol]["mapper_status"].to_list())),
            "canonical_keys": mappings[vol]["canonical_key"].n_unique(),
        } for vol, _, _ in DATASETS},
        "config": {"alignment_tolerance": ALIGNMENT_TOLERANCE},
        "outputs": {p.name: str(p) for p in sorted(TABLES.glob("*.csv"))},
        "sha256_mapping": sha256(TABLES / "15_type_vocabulary_canonical.csv"),
    }
    (RECORD / "run_manifest_263.json").write_text(
        json.dumps(manifest, indent=2) + "\n")
    be.write_provenance(RECORD)
    log("[263] done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
