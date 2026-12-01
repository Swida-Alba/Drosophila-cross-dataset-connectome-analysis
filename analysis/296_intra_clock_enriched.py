#!/usr/bin/env python
"""296 — enriched six-panel intra-clock figure.

Question
    The four fig10_user_selection panels plus two symmetry-score panels:
    intra-clock E(t)/32, Jaccard(t), symmetry score(t), E(r)/32, Jaccard(r),
    symmetry score(r).

How
    Reuse the published 250 sweep tables for E and Jaccard. Compute the
    symmetry score from the floor bodyId tables: a type edge is shared when its
    presynaptic bodyIds include both L and R soma sides; unknown-side-only
    edges stay in the denominator. No new sweep is run.

Outputs
    data/global_module_compartments/tables/
        21_intra_clock_symmetry_score.csv
    data/global_module_compartments/figures/
        fig1_intra_clock_enriched.{png,svg}
    records/2026-11-16_global-module-compartments/run_manifest_296.json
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

OUT = be.PROJECT / "data" / "global_module_compartments"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
SWEEP = be.PROJECT / "data" / "clock-network-32types" / "threshold_sweep_1_50"
STABLES = SWEEP / "tables"
RECORD = be.PROJECT / "records" / "2026-11-16_global-module-compartments"
DS = ["FAFB", "MCNS", "BANC"]
SIDE_COL = {"FAFB": "hemisphere", "MCNS": "somaSide", "BANC": "Soma side"}
SAFE = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
        "BANC": "banc_v888"}
BODY_FILE = {"FAFB": "fafb_v783", "MCNS": "mcns_v1_0", "BANC": "banc_v888"}
SYN_TICKS = [1, 10, 20, 30, 40, 50]
RATIO_TICKS = [0, 2, 4, 6, 8, 10]


def load_250():
    spec = importlib.util.spec_from_file_location(
        "m250", Path(__file__).with_name("250_intra_clock_threshold_sweep.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def side_frame(vol):
    d = pl.read_parquet(
        be.NEURON_INDEXES / SAFE[vol] / "neuron_index.parquet",
        columns=["bodyId", SIDE_COL[vol]]).with_columns(
            pl.col("bodyId").cast(pl.Utf8),
            pl.col(SIDE_COL[vol]).cast(pl.Utf8).alias("_s"))
    return d.with_columns(
        pl.when(pl.col("_s").is_in(["left", "L"])).then(pl.lit("L"))
        .when(pl.col("_s").is_in(["right", "R"])).then(pl.lit("R"))
        .otherwise(pl.lit("U")).alias("pre_side")).select("bodyId", "pre_side")


def load_body(vol, path):
    d = pl.read_csv(path).with_columns(
            pl.col("bodyId_pre").cast(pl.Utf8),
            pl.col("weight").cast(pl.Int64))
    return d.join(side_frame(vol).rename({"bodyId": "bodyId_pre"}),
                  on="bodyId_pre", how="left").with_columns(
                      pl.col("pre_side").fill_null("U"))


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    m = load_250()
    m._mpl(); m.FIGURES = FIGURES
    surv = pd.read_csv(STABLES / "01_edge_survival.csv")
    sim = pd.read_csv(STABLES / "03_pairwise_similarity.csv")
    surv_r = pd.read_csv(STABLES / "04_adjratio_edge_survival.csv")
    sim_r = pd.read_csv(STABLES / "06_adjratio_pairwise_similarity.csv")
    share_rows = []
    for vol in DS:
        body = load_body(vol, m.BODYID[vol])
        # Side presence comes from all floor bodyId edges of the pair; the
        # thresholded type-edge set stays the published 250 type-level set.
        side = (body.group_by(["type_pre", "type_post"])
                .agg((pl.col("pre_side") == "L").any().alias("has_L"),
                     (pl.col("pre_side") == "R").any().alias("has_R")))
        te = pl.read_csv(m.EXTRACT[vol]).with_columns(
            pl.col("type_pre").cast(pl.Utf8),
            pl.col("type_post").cast(pl.Utf8),
            pl.col("weight").cast(pl.Int64),
            pl.col("connection_ratio_adj").cast(pl.Float64))
        for t in m.GRID:
            pairs = te.filter(pl.col("weight") >= t)
            g = pairs.join(side, on=["type_pre", "type_post"], how="left")
            n = g.height
            nsh = int((g["has_L"].fill_null(False)
                       & g["has_R"].fill_null(False)).sum()) if n else 0
            share_rows.append({
                "volume": vol, "axis": "synapse", "threshold": t,
                "n_type_edges": n, "n_shared": nsh,
                "symmetry_score": nsh / n if n else None})
        for pct in m.ADJ_PCT:
            pairs = te.filter(pl.col("connection_ratio_adj") >= pct / 1000.0)
            g = pairs.join(side, on=["type_pre", "type_post"], how="left")
            n = g.height
            nsh = int((g["has_L"].fill_null(False)
                       & g["has_R"].fill_null(False)).sum()) if n else 0
            share_rows.append({
                "volume": vol, "axis": "ratio", "threshold": pct / 10.0,
                "n_type_edges": n, "n_shared": nsh,
                "symmetry_score": nsh / n if n else None})
        # counts gate against the published sweep
        for t in (1, 3, 10, 50):
            pub = surv[surv.threshold == t][f"n_{vol}"].iloc[0]
            got = next(r["n_type_edges"] for r in share_rows
                       if r["volume"] == vol and r["axis"] == "synapse"
                       and r["threshold"] == t)
            if pd.notna(pub) and int(pub) != got:
                raise SystemExit(f"[296] {vol} t={t}: {got} != {int(pub)}")
    share = pd.DataFrame(share_rows)
    share.to_csv(TABLES / "21_intra_clock_symmetry_score.csv", index=False)

    fig, axes = m._panel_fig(3, nrows=2)
    # Panel 1: E(t)/32 linear (fig10 original style).
    ax = axes[0]
    for ds in DS:
        part = surv.sort_values("threshold")
        m._line(ax, part.threshold, part[f"n_{ds}"] / 32.0,
                m.THEME[ds], ds, f"series-{ds}", marker=m.DS_MARKER[ds],
                alpha=0.4)
    ax.set_yscale("log"); ax.set_ylim(0.1, 100)
    ax.set_yticks([0.1, 1, 10, 100]); ax.set_yticklabels(["0.1", "1", "10", "100"])
    m._log_minor_ticks(ax)
    ax.set_xlim(0.5, 50.5); ax.set_xticks(SYN_TICKS)
    ax.set_xlabel("synapse-count threshold t"); ax.set_ylabel("edges per type")
    ax.legend(frameon=False, loc="upper right").set_gid("legend"); m._despine(ax)
    # Panel 2: Jaccard(t).
    ax = axes[1]
    for a, b in m.PAIRS:
        part = sim[sim.pair == m.PAIR_LABEL[(a, b)]].sort_values("threshold")
        m._line(ax, part.threshold, part.jaccard, m.PAIR_HUE[(a, b)],
                m.PAIR_LABEL[(a, b)], f"series-jaccard-{a}-{b}",
                marker=m.PAIR_MARKER[(a, b)], alpha=0.6)
    ax.set_ylim(0, 1); ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_xlim(0.5, 50.5); ax.set_xticks(SYN_TICKS)
    ax.set_xlabel("synapse-count threshold t"); ax.set_ylabel("Jaccard of edges")
    ax.legend(frameon=False, loc="lower left", fontsize=6.6).set_gid("legend")
    m._despine(ax)
    # Panel 3: symmetry score(t).
    s = share[share.axis == "synapse"].copy()
    s["module"] = "clock"; s["bilateral_edge_share"] = s["symmetry_score"]
    srp.draw(m, axes[2], s, "synapse", "clock", "lower right",
             syn_ticks=SYN_TICKS, syn_xmin=0.5, syn_xmax=50.5)
    axes[2].set_ylim(0, 1.05)
    axes[2].set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    # Panel 4: E(r)/32.
    ax = axes[3]
    for ds in DS:
        part = surv_r.sort_values("threshold_pct")
        m._line(ax, part.threshold_pct, part[f"n_{ds}"] / 32.0,
                m.THEME[ds], ds, f"series-{ds}", marker=m.DS_MARKER[ds],
                alpha=0.4)
    ax.set_yscale("log"); ax.set_ylim(0.1, 100)
    ax.set_yticks([0.1, 1, 10, 100]); ax.set_yticklabels(["0.1", "1", "10", "100"])
    m._log_minor_ticks(ax)
    ax.set_xlim(-0.2, 10.2); ax.set_xticks(RATIO_TICKS)
    ax.set_xlabel("adj. ratio threshold r (%)"); ax.set_ylabel("edges per type")
    ax.legend(frameon=False, loc="upper right").set_gid("legend"); m._despine(ax)
    # Panel 5: Jaccard(r).
    ax = axes[4]
    for a, b in m.PAIRS:
        part = sim_r[sim_r.pair == m.PAIR_LABEL[(a, b)]].sort_values(
            "threshold_pct")
        m._line(ax, part.threshold_pct, part.jaccard, m.PAIR_HUE[(a, b)],
                m.PAIR_LABEL[(a, b)], f"series-jaccard-{a}-{b}",
                marker=m.PAIR_MARKER[(a, b)], alpha=0.6)
    ax.set_ylim(0, 1); ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_xlim(-0.2, 10.2); ax.set_xticks(RATIO_TICKS)
    ax.set_xlabel("adj. ratio threshold r (%)"); ax.set_ylabel("Jaccard of edges")
    ax.legend(frameon=False, loc="lower left", fontsize=6.6).set_gid("legend")
    m._despine(ax)
    # Panel 6: symmetry score(r).
    sr = share[share.axis == "ratio"].copy()
    # The shared panel expects basis points and divides by 10; this table is
    # already in percent, so convert 0-10 % -> 0-100 bp.
    sr["threshold"] = sr["threshold"] * 10.0
    sr["module"] = "clock"; sr["bilateral_edge_share"] = sr["symmetry_score"]
    srp.draw(m, axes[5], sr, "ratio", "clock", "lower right",
             ratio_ticks=RATIO_TICKS, ratio_xmax=10.2)
    axes[5].set_ylim(0, 1.05)
    axes[5].set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    _, svg = m._save(fig, "fig1_intra_clock_enriched")
    if svg.read_text().count('id="panel_') != 6:
        raise SystemExit("[296] expected six panel groups")
    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/296_intra_clock_enriched.py",
        "source": "250 threshold_sweep_1_50 tables + 15_bodyid_pair_edges",
        "panels": ["E(t)/32", "Jaccard(t)", "symmetry score(t)",
                   "E(r)/32", "Jaccard(r)", "symmetry score(r)"],
        "outputs": [str(TABLES / "21_intra_clock_symmetry_score.csv"),
                    str(FIGURES / "fig1_intra_clock_enriched.png"),
                    str(FIGURES / "fig1_intra_clock_enriched.svg")],
    }
    (RECORD / "run_manifest_296.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print("[296] done")


if __name__ == "__main__":
    raise SystemExit(main())
