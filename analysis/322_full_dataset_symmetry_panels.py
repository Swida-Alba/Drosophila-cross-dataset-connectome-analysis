#!/usr/bin/env python
"""322 — pan-dataset comparison with full-dataset symmetry panels.

Question
    A new copy of `fig1_pan_dataset_comparison` (264) whose last column —
    symmetry score vs t and vs r — is recomputed on each volume's full indexed
    pair table: every typed bodyId, VNC included for MCNS/BANC. The published
    figure's symmetry column instead came from 276's seven-module intra-module
    brain-only pool (`18_module_symmetry_ratio.csv`, module ALL), which covers
    only ~5-6% of the canonical type edges.

How
    BodyId edges at >=3 synapses, typed on both ends, no autapses, from
    `type_graph/<volume>/base_pairs_index.parquet` (the whole index, including
    VNC where the volume has one). Canonical keys follow 273/276: strict mapper
    `canonical_key`, volume-native `vol::type` fallback, clock = the 32-type
    inventory label. Presynaptic soma side comes from the neuron index.
    Per canonical type pair we keep the maximum weight overall and per side;
    every threshold row is then a count over those maxima, which reproduces
    276's re-pruned bodyId-edge counts exactly. The ratio-axis denominator is
    the full typed postsynaptic weight at t=3 (not the intra-module one).
    Panels 1/2/4/5 are read unchanged from 264's inputs.

Inputs
    data/processed/global_dataset_comparison/type_graph/<volume>/
        base_pairs_index.parquet
    neuron_indexes/<safe>/neuron_index.parquet
    data/global_dataset_comparison/tables/mapping_native_types.csv
    data/sub_brain_regional/tables/02_module_type_inventory.csv
    data/global_dataset_comparison/tables/01_volume_scope.csv,
        06_sweep_synapse_edge_census.csv, 09_sweep_synapse_similarity.csv,
        10_sweep_ratio_edge_census.csv, 12_sweep_ratio_similarity.csv,
        22_sweep_synapse_fafb_mcns_brain_only.csv,
        23_sweep_ratio_fafb_mcns_brain_only.csv,
        28_sweep_synapse_fafb_banc_brain_only.csv,
        29_sweep_ratio_fafb_banc_brain_only.csv

Outputs
    data/global_module_compartments/tables/
        19_full_dataset_bilateral_share.csv
    data/global_module_compartments/figures/
        fig1_pan_dataset_comparison_full_dataset_symmetry.{png,svg}
    records/2026-11-23_full-dataset-symmetry-panels/run_manifest_322.json

Gates
    98 x 3 synapse rows and 200 x 3 ratio rows; per row
    n_shared + n_left_only + n_right_only + n_unknown_only == n_type_edges;
    every share in [0, 1]; six `panel_N` groups in the SVG; the baseline
    `fig1_pan_dataset_comparison` and its source `fig1_user_selection` are
    untouched.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402

be.use_drocat()
import _symmetry_ratio_panel as srp  # noqa: E402

OUT = be.PROJECT / "data" / "global_module_compartments"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
GLOBAL = be.PROJECT / "data" / "global_dataset_comparison"
SUB = be.PROJECT / "data" / "sub_brain_regional"
GRAPH = be.PROCESSED / "global_dataset_comparison" / "type_graph"
RECORD = be.PROJECT / "records" / "2026-11-23_full-dataset-symmetry-panels"
VOLS = ["FAFB", "MCNS", "BANC"]
FLOORS = list(range(3, 101))
RATIOS_BP = list(range(1, 201))
SYN_TICKS = [3, 25, 50, 75, 100]
SAFE = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
        "BANC": "banc_v888"}
SIDE_COL = {"FAFB": "hemisphere", "MCNS": "somaSide", "BANC": "Soma side"}
PAIR_PATH = {v: GRAPH / v / "base_pairs_index.parquet" for v in VOLS}
STAMP = "fig1_pan_dataset_comparison_full_dataset_symmetry"


def load_264():
    spec = importlib.util.spec_from_file_location(
        "m264", Path(__file__).with_name("264_global_dataset_user_selection_figure.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def side_frame(vol: str) -> pl.DataFrame:
    d = pl.read_parquet(
        be.NEURON_INDEXES / SAFE[vol] / "neuron_index.parquet",
        columns=["bodyId", SIDE_COL[vol]])
    return (d.with_columns(
        pl.col("bodyId").cast(pl.Utf8),
        pl.col(SIDE_COL[vol]).cast(pl.Utf8).alias("side_raw"))
        .with_columns(
            pl.when(pl.col("side_raw").is_in(["left", "L"])).then(pl.lit("L"))
            .when(pl.col("side_raw").is_in(["right", "R"])).then(pl.lit("R"))
            .otherwise(pl.lit("U")).alias("pre_side"))
        .select("bodyId", "pre_side"))


def key_frame(vol: str) -> pl.DataFrame:
    mp = pd.read_csv(GLOBAL / "tables" / "mapping_native_types.csv")
    mp = mp[mp.volume == vol]
    key = {str(r.native_type): str(r.canonical_key)
           for r in mp.itertuples(index=False)}
    inv = pd.read_csv(SUB / "tables" / "02_module_type_inventory.csv")
    for ck in inv[inv.module == "clock"].module_type.astype(str):
        key[ck] = ck
    return pl.DataFrame({"type": list(key), "ckey": list(key.values())})


def pair_stats(vol: str) -> tuple[pl.DataFrame, dict]:
    idx = pl.read_parquet(
        be.NEURON_INDEXES / SAFE[vol] / "neuron_index.parquet",
        columns=["bodyId", "type"]).with_columns(
            pl.col("bodyId").cast(pl.Utf8),
            pl.col("type").cast(pl.Utf8))
    idx = idx.with_columns(
        (~pl.col("type").is_in(["", "Unknown", "None", "nan", "untyped"]))
        .alias("typed"))
    n_typed = int(idx["typed"].sum())
    km = key_frame(vol)
    x = (pl.scan_parquet(PAIR_PATH[vol])
         .select("bodyId_pre", "bodyId_post", "weight",
                 "type_pre", "type_post", "pre_typed", "post_typed")
         .with_columns(
             pl.col("bodyId_pre").cast(pl.Utf8),
             pl.col("bodyId_post").cast(pl.Utf8),
             pl.col("type_pre").cast(pl.Utf8),
             pl.col("type_post").cast(pl.Utf8),
             pl.col("weight").cast(pl.Int64))
         .filter((pl.col("weight") >= 3)
                 & (pl.col("bodyId_pre") != pl.col("bodyId_post"))
                 & pl.col("pre_typed") & pl.col("post_typed"))
         .join(km.rename({"type": "type_pre", "ckey": "ckey_pre"}).lazy(),
               on="type_pre", how="left")
         .join(km.rename({"type": "type_post", "ckey": "ckey_post"}).lazy(),
               on="type_post", how="left")
         .with_columns(
             pl.coalesce(pl.col("ckey_pre"),
                         pl.concat_str([pl.lit(f"{vol}::"), pl.col("type_pre")])
                         ).alias("key_pre"),
             pl.coalesce(pl.col("ckey_post"),
                         pl.concat_str([pl.lit(f"{vol}::"), pl.col("type_post")])
                         ).alias("key_post"))
         .join(side_frame(vol).rename({"bodyId": "bodyId_pre"}).lazy(),
               on="bodyId_pre", how="left")
         .with_columns(pl.col("pre_side").fill_null("U"))
         .group_by(["key_pre", "key_post"])
         .agg(
             pl.col("weight").max().alias("max_all"),
             pl.col("weight").filter(pl.col("pre_side") == "L").max()
             .alias("max_L"),
             pl.col("weight").filter(pl.col("pre_side") == "R").max()
             .alias("max_R"),
             pl.col("weight").sum().alias("weight"),
             pl.len().alias("n_body_edges"))
         .collect())
    scope = {"typed_bodyIds": n_typed,
             "body_edges_min3": int(x["n_body_edges"].sum()),
             "type_pairs_t3": x.height,
             "type_edge_weight_t3": int(x["weight"].sum())}
    return x, scope


def counts(ml: np.ndarray, mr: np.ndarray,
           keep: np.ndarray | None = None) -> dict:
    if keep is None:
        keep = np.ones(len(ml), dtype=bool)
    n = int(keep.sum())
    sh = int((keep & ml & mr).sum())
    lo = int((keep & ml & ~mr).sum())
    ro = int((keep & ~ml & mr).sum())
    return {"n_type_edges": n, "n_shared": sh, "n_left_only": lo,
            "n_right_only": ro, "n_unknown_only": n - sh - lo - ro}


def row(vol, axis, threshold, c):
    return {
        "volume": vol, "axis": axis, "threshold": int(threshold),
        "n_type_edges": c["n_type_edges"], "n_shared": c["n_shared"],
        "n_left_only": c["n_left_only"], "n_right_only": c["n_right_only"],
        "n_unknown_only": c["n_unknown_only"],
        "bilateral_edge_share": (
            c["n_shared"] / c["n_type_edges"] if c["n_type_edges"] else None),
    }


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def update_manifest(entries):
    path = OUT / "manifest.json"
    mf = json.loads(path.read_text())
    names = {e["file"] for e in entries}
    outs = [e for e in mf["outputs"] if e["file"] not in names]
    tables = [e for e in entries if e["file"].startswith("tables/")]
    figs = [e for e in entries if e["file"].startswith("figures/")]
    last_table = max((i for i, e in enumerate(outs)
                      if e["file"].startswith("tables/")), default=-1)
    for j, e in enumerate(tables):
        outs.insert(last_table + 1 + j, e)
    outs.extend(figs)
    mf["outputs"] = outs
    path.write_text(json.dumps(mf, indent=2) + "\n")


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    rows, scopes = [], {}
    for vol in VOLS:
        print(f"[322] {vol}")
        stats, scopes[vol] = pair_stats(vol)
        maxL = stats["max_L"].fill_null(0).to_numpy()
        maxR = stats["max_R"].fill_null(0).to_numpy()
        ma = stats["max_all"].to_numpy()
        for t in FLOORS:
            c = counts(maxL >= t, maxR >= t, ma >= t)
            rows.append(row(vol, "synapse", t, c))
        den = dict(stats.group_by("key_post").agg(
            pl.col("weight").sum().alias("den")).iter_rows())
        ratio = np.array([w / den[k] for w, k in
                          zip(stats["weight"], stats["key_post"])])
        for bp in RATIOS_BP:
            c = counts(maxL >= 3, maxR >= 3, ratio >= bp / 1000)
            rows.append(row(vol, "ratio", bp, c))
        r3 = [r for r in rows if r["volume"] == vol and r["axis"] == "synapse"
              and r["threshold"] == 3][0]
        print(f"[322] {vol}: {scopes[vol]}, t3 share "
              f"{r3['bilateral_edge_share']:.4f} "
              f"({r3['n_shared']}/{r3['n_type_edges']})")
    share = pd.DataFrame(rows)
    share.to_csv(TABLES / "19_full_dataset_bilateral_share.csv", index=False)
    checks = {
        "rows": len(share),
        "synapse_rows": int((share.axis == "synapse").sum()),
        "ratio_rows": int((share.axis == "ratio").sum()),
        "counts_sum": bool((share.n_shared + share.n_left_only
                            + share.n_right_only + share.n_unknown_only
                            == share.n_type_edges).all()),
        "share_in_0_1": bool(
            share.bilateral_edge_share.dropna().between(0, 1).all()),
    }
    if checks["rows"] != 894 or not checks["counts_sum"] or not checks["share_in_0_1"]:
        raise SystemExit(f"[322] share-table gates failed: {checks}")

    m264 = load_264()
    syn = pd.read_csv(GLOBAL / "tables" / "06_sweep_synapse_edge_census.csv")
    sim = pd.read_csv(GLOBAL / "tables" / "09_sweep_synapse_similarity.csv")
    sim_brain = pd.read_csv(
        GLOBAL / "tables" / "22_sweep_synapse_fafb_mcns_brain_only.csv")
    sim_banc = pd.read_csv(
        GLOBAL / "tables" / "28_sweep_synapse_fafb_banc_brain_only.csv")
    ratio = pd.read_csv(GLOBAL / "tables" / "10_sweep_ratio_edge_census.csv")
    sim_r = pd.read_csv(GLOBAL / "tables" / "12_sweep_ratio_similarity.csv")
    sim_r_brain = pd.read_csv(
        GLOBAL / "tables" / "23_sweep_ratio_fafb_mcns_brain_only.csv")
    sim_r_banc = pd.read_csv(
        GLOBAL / "tables" / "29_sweep_ratio_fafb_banc_brain_only.csv")
    scope = pd.read_csv(GLOBAL / "tables" / "01_volume_scope.csv").set_index(
        "volume")
    ratio["typed_types"] = ratio["volume"].map(scope["typed_types"])

    m = m264._load_250()
    m._mpl()
    m.FIGURES = FIGURES
    fig, axes = m._panel_fig(3, nrows=2)
    m264.per_type_panel(m, axes[0], syn, "threshold",
                        "synapse-count threshold t", False)
    m264.similarity_panel(
        m, axes[1], sim,
        {"FAFB-MCNS": (sim_brain, "FAFB–MCNS (brain)"),
         "FAFB-BANC": (sim_banc, "FAFB–BANC (brain)")},
        "threshold", "synapse-count threshold t", False)
    srp.draw(m, axes[2], share, "synapse", "all types, full dataset",
             syn_ticks=SYN_TICKS)
    m264.per_type_panel(m, axes[3], ratio, "ratio_pct",
                        "adj. ratio threshold r (%)", True)
    m264.similarity_panel(
        m, axes[4], sim_r,
        {"FAFB-MCNS": (sim_r_brain, "FAFB–MCNS (brain)"),
         "FAFB-BANC": (sim_r_banc, "FAFB–BANC (brain)")},
        "ratio_pct", "adj. ratio threshold r (%)", True)
    srp.draw(m, axes[5], share, "ratio", "all types, full dataset")
    png, svg = m._save(fig, STAMP)
    if svg.read_text().count('id="panel_') != 6:
        raise SystemExit("[322] expected six panel_N groups in the SVG")

    old = pd.read_csv(SUB / "tables" / "18_module_symmetry_ratio.csv")
    old = old[(old.module == "ALL") & (old.axis == "synapse")
              & (old.threshold == 3)].set_index("volume")
    new3 = share[(share.axis == "synapse") & (share.threshold == 3)].set_index(
        "volume")
    impact = {}
    for vol in VOLS:
        impact[vol] = {
            "module_pool_share": float(old.loc[vol, "bilateral_edge_share"]),
            "module_pool_edges": int(old.loc[vol, "n_type_edges"]),
            "full_share": float(new3.loc[vol, "bilateral_edge_share"]),
            "full_edges": int(new3.loc[vol, "n_type_edges"]),
        }
    print("[322] impact t=3:", json.dumps(impact))

    entries = []
    for p, nrows in ((TABLES / "19_full_dataset_bilateral_share.csv",
                      len(share)),
                     (FIGURES / f"{STAMP}.png", None),
                     (FIGURES / f"{STAMP}.svg", None)):
        e = {"file": str(p.relative_to(OUT)), "sha256": sha256(p),
             "bytes": p.stat().st_size}
        if nrows is not None:
            e["rows"] = nrows
        entries.append(e)
    update_manifest(entries)

    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/322_full_dataset_symmetry_panels.py",
        "question": "pan-dataset comparison with symmetry panels on full "
                    "typed edges (VNC included), not the seven-module pool",
        "scope": scopes,
        "definition": "shared = canonical type edge whose surviving "
                      "presynaptic bodyIds include both soma sides; unknown-"
                      "only stays in the denominator; ratio denominator = "
                      "full typed postsynaptic weight at t=3",
        "thresholds": {"synapse": [3, 100], "ratio_bp": [1, 200]},
        "gates": checks,
        "impact_t3_vs_module_pool": impact,
        "outputs": [str(p) for p in (TABLES /
                                    "19_full_dataset_bilateral_share.csv",
                                    FIGURES / f"{STAMP}.png",
                                    FIGURES / f"{STAMP}.svg")],
        "baseline_untouched": [
            "data/global_module_compartments/figures/"
            "fig1_pan_dataset_comparison.svg",
            "data/global_dataset_comparison/figures/fig1_user_selection.svg"],
    }
    (RECORD / "run_manifest_322.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print(f"[322] wrote {svg}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())