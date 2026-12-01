#!/usr/bin/env python
"""274 — per-module left-source symmetry violins.

Question
    For every intra-module type edge pair at ≥3 synapses, what share of its
    synapses come from left-soma presynaptic neurons — (L→L + L→R) / total?

How
    Join MCNS/FAFB/BANC soma sides to the brain-only bodyId edges, restrict to
    edges whose pre and post types belong to the same module, aggregate to
    type pairs, and compute left_weight / (left_weight + right_weight) per
    pair. Only soma-side-known presynaptic edges enter the denominator; the
    unknown-side weight is reported separately. One violin per module, coloured
    by volume, with the median line and the 0.5 balanced reference.

Outputs
    data/sub_brain_regional/tables/
        16_module_symmetry_type_pairs.csv
        17_module_symmetry_summary.csv
    data/sub_brain_regional/figures/
        fig4_symmetry_violin_<module>.{png,svg}
    records/2026-11-16_sub-brain-regional-analysis/run_manifest_274.json
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
import pandas as pd
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402

be.use_drocat()

OUT = be.PROJECT / "data" / "sub_brain_regional"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
PROC = be.PROCESSED / "sub_brain_regional"
GRAPH = be.PROCESSED / "global_dataset_comparison" / "type_graph"
RECORD = be.PROJECT / "records" / "2026-11-16_sub-brain-regional-analysis"
MODULES = ["FB", "EB", "optic", "MB", "clock", "LH", "AL"]
VOLS = ["FAFB", "MCNS", "BANC"]
PAIR_SOURCE = {
    "FAFB": GRAPH / "FAFB" / "base_pairs_index.parquet",
    "MCNS": GRAPH / "MCNS" / "mcns_brain_pairs.parquet",
    "BANC": GRAPH / "BANC" / "banc_brain_pairs.parquet",
}
SIDE_COL = {"FAFB": "hemisphere", "MCNS": "somaSide", "BANC": "Soma side"}
SIDE_MAP = {"left": "L", "right": "R", "L": "L", "R": "R"}


def load_250_style():
    spec = importlib.util.spec_from_file_location(
        "m250", Path(__file__).with_name("250_intra_clock_threshold_sweep.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def side_frame(vol: str, safe: str) -> pl.DataFrame:
    d = pl.read_parquet(be.NEURON_INDEXES / safe / "neuron_index.parquet",
                        columns=["bodyId", SIDE_COL[vol]])
    d = d.with_columns(
        pl.col("bodyId").cast(pl.Utf8),
        pl.col(SIDE_COL[vol]).cast(pl.Utf8).alias("side_raw"))
    # FAFB: left/right; MCNS: L/R/M; BANC: left/right.
    d = d.with_columns(
        pl.when(pl.col("side_raw").is_in(["left", "L"])).then(pl.lit("L"))
        .when(pl.col("side_raw").is_in(["right", "R"])).then(pl.lit("R"))
        .otherwise(None).alias("side"))
    return d.select("bodyId", "side")


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    style = load_250_style()
    pairs_rows = []
    summary_rows = []

    for vol, safe in (("FAFB", "flywire_FAFB_v783"),
                      ("MCNS", "male-cns_v1_0"),
                      ("BANC", "banc_v888")):
        a = pl.read_parquet(PROC / f"module_assignments_{vol}.parquet")
        a = a.with_columns(
            pl.col("bodyId").cast(pl.Utf8),
            pl.col("module").cast(pl.Utf8),
            pl.col("module_type").cast(pl.Utf8))
        s = side_frame(vol, safe)
        e = (pl.scan_parquet(PAIR_SOURCE[vol])
             .select("bodyId_pre", "bodyId_post", "weight")
             .with_columns(
                 pl.col("bodyId_pre").cast(pl.Utf8),
                 pl.col("bodyId_post").cast(pl.Utf8),
                 pl.col("weight").cast(pl.Int64))
             .filter((pl.col("weight") >= 3)
                     & (pl.col("bodyId_pre") != pl.col("bodyId_post")))
             .collect())
        pre = a.select("bodyId", "module", "module_type", "typed").rename(
            {"bodyId": "bodyId_pre", "module": "module_pre",
             "module_type": "type_pre", "typed": "pre_typed"})
        post = a.select("bodyId", "module", "module_type").rename(
            {"bodyId": "bodyId_post", "module": "module_post",
             "module_type": "type_post"})
        e = (e.join(pre, on="bodyId_pre", how="inner")
             .join(post, on="bodyId_post", how="inner")
             .filter(pl.col("pre_typed"))
             .join(s.rename({"bodyId": "bodyId_pre", "side": "pre_side"}),
                   on="bodyId_pre", how="left")
             .with_columns(pl.col("pre_side").fill_null("U")))
        for mod in MODULES:
            sub = e.filter((pl.col("module_pre") == mod)
                           & (pl.col("module_post") == mod))
            g = (sub.group_by(["type_pre", "type_post"])
                 .agg(pl.col("weight").sum().alias("total_weight"),
                      pl.when(pl.col("pre_side") == "L")
                      .then(pl.col("weight")).otherwise(0).sum().alias("left_weight"),
                      pl.when(pl.col("pre_side") == "R")
                      .then(pl.col("weight")).otherwise(0).sum().alias("right_weight"),
                      pl.when(pl.col("pre_side") == "U")
                      .then(pl.col("weight")).otherwise(0).sum().alias("unknown_weight"),
                      pl.len().alias("n_bodyId_edges")))
            g = g.with_columns(
                (pl.col("left_weight") + pl.col("right_weight")).alias("known_weight"))
            g = g.filter(pl.col("known_weight") > 0)
            for r in g.iter_rows(named=True):
                left = int(r["left_weight"])
                right = int(r["right_weight"])
                pairs_rows.append({
                    "volume": vol, "module": mod,
                    "type_pre": r["type_pre"], "type_post": r["type_post"],
                    "total_weight": int(r["total_weight"]),
                    "left_weight": left, "right_weight": right,
                    "unknown_side_weight": int(r["unknown_weight"]),
                    "known_weight": int(r["known_weight"]),
                    "left_ratio": left / (left + right) if left + right else None,
                    "n_bodyId_edges": int(r["n_bodyId_edges"]),
                })
            df = pd.DataFrame([x for x in pairs_rows
                               if x["volume"] == vol and x["module"] == mod])
            vals = df["left_ratio"].dropna().astype(float).to_numpy()
            summary_rows.append({
                "volume": vol, "module": mod,
                "n_type_pairs": int(len(vals)),
                "n_bodyId_edges": int(df["n_bodyId_edges"].sum()),
                "total_weight": int(df["total_weight"].sum()),
                "left_weight": int(df["left_weight"].sum()),
                "right_weight": int(df["right_weight"].sum()),
                "unknown_side_weight": int(df["unknown_side_weight"].sum()),
                "median_left_ratio": float(np.median(vals)) if len(vals) else None,
                "mean_left_ratio": float(np.mean(vals)) if len(vals) else None,
                "q1_left_ratio": float(np.quantile(vals, 0.25)) if len(vals) else None,
                "q3_left_ratio": float(np.quantile(vals, 0.75)) if len(vals) else None,
                "frac_pairs_above_0.5": float(np.mean(vals > 0.5)) if len(vals) else None,
            })
        print(f"[274] {vol}: module symmetry points " + ", ".join(
            f"{m}={sum(1 for x in pairs_rows if x['volume']==vol and x['module']==m)}"
            for m in MODULES))

    pairs = pd.DataFrame(pairs_rows)
    summ = pd.DataFrame(summary_rows)
    pairs.to_csv(TABLES / "16_module_symmetry_type_pairs.csv", index=False)
    summ.to_csv(TABLES / "17_module_symmetry_summary.csv", index=False)

    # One violin per module.
    mpl.rcParams.update({
        "font.family": "Arial", "font.size": 7.5,
        "svg.fonttype": "none", "pdf.fonttype": 42, "ps.fonttype": 42,
        "axes.linewidth": 0.7, "axes.edgecolor": "#333333",
    })
    for mod in MODULES:
        fig, ax = plt.subplots(figsize=(2.2, 1.8))
        fig.subplots_adjust(left=0.28, right=0.97, bottom=0.23, top=0.93)
        d = pairs[pairs.module == mod].copy()
        d["volume"] = pd.Categorical(d["volume"], categories=VOLS, ordered=True)
        sns.violinplot(
            data=d,
            x="volume",
            y="left_ratio",
            hue="volume",
            order=VOLS,
            hue_order=VOLS,
            palette={v: style.THEME[v] for v in VOLS},
            inner="quartile",
            cut=0,
            density_norm="width",
            bw_adjust=0.8,
            linewidth=0.7,
            saturation=0.9,
            legend=False,
            ax=ax,
        )
        for i, vol in enumerate(VOLS):
            vals = d[d.volume == vol].left_ratio.dropna().astype(float)
            if len(vals):
                med = float(np.median(vals))
                ax.hlines(med, i - 0.18, i + 0.18, color="#333333", lw=1.2, zorder=5)
        ax.axhline(0.5, color="#999999", ls="--", lw=0.9, zorder=0)
        ax.set_xlim(-0.5, 2.5)
        ax.set_ylim(0, 1)
        ax.set_xticks(range(len(VOLS)))
        ax.set_xticklabels(VOLS)
        ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
        ax.set_ylabel("left-source share")
        ax.set_xlabel("")
        ax.text(0.02, 0.98, mod, transform=ax.transAxes, ha="left",
                va="top", fontsize=8)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.grid(False)
        ax.tick_params(length=3)
        fig.savefig(FIGURES / f"fig4_symmetry_violin_{mod}.png",
                    dpi=300, bbox_inches="tight", transparent=False)
        fig.savefig(FIGURES / f"fig4_symmetry_violin_{mod}.svg",
                    bbox_inches="tight", transparent=False)
        plt.close(fig)
        print(f"[274] {mod} violin")

    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/274_module_symmetry_swarm.py",
        "definition": "left_weight / (left_weight + right_weight) per type pair; pre-soma L vs R; bodyId edges >=3",
        "outputs": [str(TABLES / "16_module_symmetry_type_pairs.csv"),
                    str(TABLES / "17_module_symmetry_summary.csv")]
                   + [str(FIGURES / f"fig4_symmetry_violin_{m}.{e}")
                      for m in MODULES for e in ("png", "svg")],
    }
    (RECORD / "run_manifest_274.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print("[274] done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
