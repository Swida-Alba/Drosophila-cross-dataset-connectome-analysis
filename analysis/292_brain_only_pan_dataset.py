#!/usr/bin/env python
"""292 — brain-only pan-dataset comparison.

Question
    A six-panel pan-dataset comparison like the global all-type figure, but with
    no VNC in any volume. FAFB is brain by construction; MCNS/BANC use their
    brain pair tables and every VNC bodyId is removed.

How
    Attach canonical type keys to the three brain bodyId pair tables, drop VNC
    bodyIds, histogram bodyId edge weights, and re-prune type edges at every
    synapse threshold. Ratio and symmetry-score axes use the same brain-only
    base. No module extraction is involved.

Outputs
    data/global_module_compartments/tables/
        14_brain_only_synapse_sweep.csv
        15_brain_only_ratio_sweep.csv
        16_brain_only_pair_similarity.csv
        17_brain_only_bilateral_share.csv
        18_brain_only_scope.csv
    data/global_module_compartments/figures/
        fig1_pan_dataset_comparison_brain_only.{png,svg}
    records/2026-11-16_global-module-compartments/run_manifest_292.json
"""
from __future__ import annotations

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
from comparison.threshold_alignment import jaccard  # noqa: E402

OUT = be.PROJECT / "data" / "global_module_compartments"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
PROC = be.PROCESSED / "global_module_compartments"
GRAPH = be.PROCESSED / "global_dataset_comparison" / "type_graph"
RECORD = be.PROJECT / "records" / "2026-11-16_global-module-compartments"
VOLS = ["FAFB", "MCNS", "BANC"]
FLOORS = list(range(3, 101))
SYN_TICKS = [3, 25, 50, 75, 100]
RATIOS_BP = list(range(1, 201))
PAIR_KEYS = [("FAFB", "MCNS"), ("FAFB", "BANC"), ("MCNS", "BANC")]
PAIR_LABEL = {k: f"{k[0]}–{k[1]}" for k in PAIR_KEYS}
SIDE_COL = {"FAFB": "hemisphere", "MCNS": "somaSide", "BANC": "Soma side"}
SAFE = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
        "BANC": "banc_v888"}
PAIR_PATH = {
    "FAFB": GRAPH / "FAFB" / "base_pairs_index.parquet",
    "MCNS": GRAPH / "MCNS" / "mcns_brain_pairs.parquet",
    "BANC": GRAPH / "BANC" / "banc_brain_pairs.parquet",
}
SENT = {"", "Unknown", "None", "nan", "untyped"}


def load_250():
    spec = importlib.util.spec_from_file_location(
        "m250", Path(__file__).with_name("250_intra_clock_threshold_sweep.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def index_frame(vol):
    d = pl.read_parquet(
        be.NEURON_INDEXES / SAFE[vol] / "neuron_index.parquet",
        columns=["bodyId", "type", SIDE_COL[vol]]).with_columns(
            pl.col("bodyId").cast(pl.Utf8),
            pl.col("type").cast(pl.Utf8),
            pl.col(SIDE_COL[vol]).cast(pl.Utf8).alias("side_raw"))
    return d.with_columns(
        pl.when(pl.col("side_raw").is_in(["left", "L"])).then(pl.lit("L"))
        .when(pl.col("side_raw").is_in(["right", "R"])).then(pl.lit("R"))
        .otherwise(pl.lit("U")).alias("pre_side")).select(
            "bodyId", "type", "pre_side")


def key_frame(vol):
    m = pd.read_csv(be.PROJECT / "data" / "global_dataset_comparison" /
                    "tables" / "mapping_native_types.csv")
    m = m[m.volume == vol]
    return pl.DataFrame({"type": m.native_type.astype(str).tolist(),
                         "ckey": m.canonical_key.astype(str).tolist()})


def vnc_ids(vol):
    q = pl.read_parquet(PROC / f"global_module_assignments_{vol}.parquet")
    return set(q.filter(pl.col("global_module") == "VNC")["bodyId"].to_list())


def load_body(vol):
    e = (pl.scan_parquet(PAIR_PATH[vol])
         .select("bodyId_pre", "bodyId_post", "weight").with_columns(
             pl.col("bodyId_pre").cast(pl.Utf8),
             pl.col("bodyId_post").cast(pl.Utf8),
             pl.col("weight").cast(pl.Int64))
         .filter((pl.col("weight") >= 3)
                 & (pl.col("bodyId_pre") != pl.col("bodyId_post"))).collect())
    idx = index_frame(vol)
    km = key_frame(vol)
    ex = vnc_ids(vol)
    if ex:
        e = e.filter(~pl.col("bodyId_pre").is_in(list(ex))
                     & ~pl.col("bodyId_post").is_in(list(ex)))
    pre = idx.rename({"bodyId": "bodyId_pre", "type": "type_pre"}).join(
        km, left_on="type_pre", right_on="type", how="left").select(
        "bodyId_pre", "type_pre", pl.col("ckey").alias("key_pre"), "pre_side")
    post = idx.rename({"bodyId": "bodyId_post", "type": "type_post"}).join(
        km, left_on="type_post", right_on="type", how="left").select(
        "bodyId_post", "type_post", pl.col("ckey").alias("key_post"))
    x = (e.join(pre, on="bodyId_pre", how="inner")
         .join(post, on="bodyId_post", how="inner")
         .filter(pl.col("key_pre").is_not_null()
                 & pl.col("key_post").is_not_null()))
    return x


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    m = load_250(); m._mpl(); m.FIGURES = FIGURES
    syn_sets = {v: {} for v in VOLS}
    ratio_sets = {v: {} for v in VOLS}
    syn_rows, ratio_rows, pair_rows, share_rows, scope_rows = [], [], [], [], []
    for vol in VOLS:
        print(f"[292] {vol}")
        body = load_body(vol)
        n_typed = int(pl.read_parquet(
            be.NEURON_INDEXES / SAFE[vol] / "neuron_index.parquet",
            columns=["type"]).filter(~pl.col("type").is_in(list(SENT))).height)
        ex = len(vnc_ids(vol))
        types = set(body["type_pre"].to_list()) | set(body["type_post"].to_list())
        types.discard(None)
        ntypes = len(types)
        hist = (body.group_by(["key_pre", "key_post", "weight"])
                .agg(pl.len().alias("n_bodyId_edges"),
                     pl.col("weight").sum().alias("body_weight")))
        base = (hist.filter(pl.col("weight") >= 3)
                .group_by(["key_pre", "key_post"])
                .agg(pl.col("body_weight").sum().alias("weight"),
                     pl.col("n_bodyId_edges").sum().alias("n_bodyId_edges")))
        den = (hist.filter(pl.col("weight") >= 3)
               .group_by("key_post")
               .agg(pl.col("body_weight").sum().alias("den")))
        base = base.join(den, on="key_post", how="left").with_columns(
            (pl.col("weight") / pl.col("den")).alias("ratio"))
        for t in FLOORS:
            g = (hist.filter(pl.col("weight") >= t)
                 .group_by(["key_pre", "key_post"])
                 .agg(pl.col("body_weight").sum().alias("weight"),
                      pl.col("n_bodyId_edges").sum().alias("n_bodyId_edges")))
            d = {f"{a}\x1f{b}": float(w) for a, b, w in
                 zip(g["key_pre"], g["key_post"], g["weight"])}
            syn_sets[vol][t] = d
            syn_rows.append({"volume": vol, "threshold": t,
                             "type_edges": len(d),
                             "type_edge_weight": int(sum(d.values())),
                             "typed_types": ntypes})
        for bp in RATIOS_BP:
            g = base.filter(pl.col("ratio") >= bp / 1000)
            d = {f"{a}\x1f{b}": float(w) for a, b, w in
                 zip(g["key_pre"], g["key_post"], g["weight"])}
            ratio_sets[vol][bp] = d
            ratio_rows.append({"volume": vol, "basis_points": bp,
                               "type_edges": len(d),
                               "type_edge_weight": int(sum(d.values())),
                               "typed_types": ntypes})
        left = (body.filter(pl.col("pre_side") == "L")
                .group_by(["key_pre", "key_post"])
                .agg(pl.col("weight").max().alias("max_L")))
        right = (body.filter(pl.col("pre_side") == "R")
                 .group_by(["key_pre", "key_post"])
                 .agg(pl.col("weight").max().alias("max_R")))
        side = base.join(left, on=["key_pre", "key_post"], how="left").join(
            right, on=["key_pre", "key_post"], how="left")
        for t in FLOORS:
            n = len(syn_sets[vol][t])
            nsh = int(side.filter((pl.col("max_L").fill_null(0) >= t)
                                  & (pl.col("max_R").fill_null(0) >= t)).height)
            share_rows.append({"volume": vol, "module": "all types",
                               "axis": "synapse", "threshold": t,
                               "n_type_edges": n, "n_shared": nsh,
                               "bilateral_edge_share": nsh / n if n else None})
        for bp in RATIOS_BP:
            sub = side.filter(pl.col("ratio") >= bp / 1000)
            n = sub.height
            nsh = int(sub.filter((pl.col("max_L").fill_null(0) >= 3)
                                 & (pl.col("max_R").fill_null(0) >= 3)).height)
            share_rows.append({"volume": vol, "module": "all types",
                               "axis": "ratio", "threshold": bp,
                               "n_type_edges": n, "n_shared": nsh,
                               "bilateral_edge_share": nsh / n if n else None})
        scope_rows.append({"volume": vol, "typed_bodyIds": n_typed,
                           "vnc_bodyIds_excluded": ex,
                           "brain_typed_types": ntypes,
                           "type_edges_t3": len(syn_sets[vol][3]),
                           "atom_edges": body.height})
        print(f"[292] {vol}: types {ntypes}, t3 edges {len(syn_sets[vol][3])}, "
              f"vnc excluded {ex}")
    for t in FLOORS:
        for a, b in PAIR_KEYS:
            ja = jaccard(set(syn_sets[a][t]), set(syn_sets[b][t]))
            pair_rows.append({"axis": "synapse", "threshold": t,
                              "pair": PAIR_LABEL[(a, b)], "jaccard": ja})
    for bp in RATIOS_BP:
        for a, b in PAIR_KEYS:
            ja = jaccard(set(ratio_sets[a][bp]), set(ratio_sets[b][bp]))
            pair_rows.append({"axis": "ratio", "threshold": bp / 10.0,
                              "pair": PAIR_LABEL[(a, b)], "jaccard": ja})
    pd.DataFrame(syn_rows).to_csv(
        TABLES / "14_brain_only_synapse_sweep.csv", index=False)
    pd.DataFrame(ratio_rows).to_csv(
        TABLES / "15_brain_only_ratio_sweep.csv", index=False)
    pd.DataFrame(pair_rows).to_csv(
        TABLES / "16_brain_only_pair_similarity.csv", index=False)
    share_df = pd.DataFrame(share_rows)
    share_df.to_csv(TABLES / "17_brain_only_bilateral_share.csv", index=False)
    pd.DataFrame(scope_rows).to_csv(
        TABLES / "18_brain_only_scope.csv", index=False)

    fig, axes = m._panel_fig(3, nrows=2)
    # Panel 1 E(t)
    ax = axes[0]
    for ds in VOLS:
        y = [len(syn_sets[ds][t]) / int(pd.read_csv(
            TABLES / "18_brain_only_scope.csv").query(
                "volume == @ds")["brain_typed_types"].iloc[0]) for t in FLOORS]
        m._line(ax, FLOORS, [v if v else np.nan for v in y], m.THEME[ds], ds,
                f"series-{ds}", marker=m.DS_MARKER[ds], alpha=0.4)
    ax.set_yscale("log"); ax.set_ylim(0.1, 200)
    ax.set_yticks([0.1, 1, 10, 100]); ax.set_yticklabels(["0.1", "1", "10", "100"])
    m._log_minor_ticks(ax)
    ax.set_xlim(2, 101); ax.set_xticks(SYN_TICKS)
    ax.set_xlabel("synapse-count threshold t"); ax.set_ylabel("edges per type")
    ax.legend(frameon=False, loc="upper right").set_gid("legend"); m._despine(ax)
    # Panel 2 Jaccard(t)
    pair_df = pd.DataFrame(pair_rows)
    ax = axes[1]
    for a, b in PAIR_KEYS:
        part = pair_df[(pair_df.axis == "synapse")
                       & (pair_df.pair == PAIR_LABEL[(a, b)])].sort_values("threshold")
        m._line(ax, part.threshold, part.jaccard, m.PAIR_HUE[(a, b)],
                PAIR_LABEL[(a, b)], f"series-jaccard-{a}-{b}",
                marker=m.PAIR_MARKER[(a, b)], alpha=0.6)
    ax.set_ylim(0, 0.6); ax.set_yticks([0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6])
    ax.set_xlim(2, 101); ax.set_xticks(SYN_TICKS)
    ax.set_xlabel("synapse-count threshold t"); ax.set_ylabel("Jaccard of edges")
    ax.legend(frameon=False, loc="upper left", fontsize=6.6).set_gid("legend"); m._despine(ax)
    # Panel 3 share(t)
    srp.draw(m, axes[2], share_df, "synapse", "all types",
             "lower right", syn_ticks=SYN_TICKS)
    # Panel 4 E(r)
    ax = axes[3]
    for ds in VOLS:
        ntypes = int(pd.read_csv(TABLES / "18_brain_only_scope.csv").query(
            "volume == @ds")["brain_typed_types"].iloc[0])
        y = [len(ratio_sets[ds][bp]) / ntypes for bp in RATIOS_BP]
        m._line(ax, [bp / 10 for bp in RATIOS_BP], [v if v else np.nan for v in y],
                m.THEME[ds], ds, f"series-{ds}", marker=m.DS_MARKER[ds], alpha=0.4)
    ax.set_yscale("log"); ax.set_ylim(0.1, 200)
    ax.set_yticks([0.1, 1, 10, 100]); ax.set_yticklabels(["0.1", "1", "10", "100"])
    m._log_minor_ticks(ax)
    ax.set_xlim(-0.2, 20.2)
    ax.set_xticks([0.1, 5, 10, 15, 20]); ax.set_xticklabels(["0.1", "5", "10", "15", "20"])
    ax.set_xlabel("adj. ratio threshold r (%)"); ax.set_ylabel("edges per type")
    ax.legend(frameon=False, loc="upper right").set_gid("legend"); m._despine(ax)
    # Panel 5 Jaccard(r)
    ax = axes[4]
    for a, b in PAIR_KEYS:
        part = pair_df[(pair_df.axis == "ratio")
                       & (pair_df.pair == PAIR_LABEL[(a, b)])].sort_values("threshold")
        m._line(ax, part.threshold, part.jaccard, m.PAIR_HUE[(a, b)],
                PAIR_LABEL[(a, b)], f"series-jaccard-{a}-{b}",
                marker=m.PAIR_MARKER[(a, b)], alpha=0.6)
    ax.set_ylim(0, 0.5); ax.set_yticks([0, 0.1, 0.2, 0.3, 0.4, 0.5])
    ax.set_xlim(-0.2, 20.2); ax.set_xticks([0.1, 5, 10, 15, 20])
    ax.set_xticklabels(["0.1", "5", "10", "15", "20"])
    ax.set_xlabel("adj. ratio threshold r (%)"); ax.set_ylabel("Jaccard of edges")
    ax.legend(frameon=False, loc="upper left", fontsize=6.6).set_gid("legend"); m._despine(ax)
    # Panel 6 share(r)
    srp.draw(m, axes[5], share_df, "ratio", "all types")
    _, svg = m._save(fig, "fig1_pan_dataset_comparison_brain_only")
    if svg.read_text().count('id="panel_') != 6:
        raise SystemExit("[292] expected six panels")
    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/292_brain_only_pan_dataset.py",
        "volumes": VOLS, "vnc_excluded": True,
        "typed_types": "distinct native types in brain bodyId edges",
        "outputs": [str(TABLES / f) for f in (
            "14_brain_only_synapse_sweep.csv", "15_brain_only_ratio_sweep.csv",
            "16_brain_only_pair_similarity.csv",
            "17_brain_only_bilateral_share.csv", "18_brain_only_scope.csv")]
        + [str(FIGURES / f"fig1_pan_dataset_comparison_brain_only.{e}")
           for e in ("png", "svg")],
        "scope": scope_rows,
    }
    (RECORD / "run_manifest_292.json").write_text(json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print("[292] done")


if __name__ == "__main__":
    raise SystemExit(main())
