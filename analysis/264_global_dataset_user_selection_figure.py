#!/usr/bin/env python
"""264 — user-selection figure for the global dataset comparison.

Question
    One six-panel, two-row figure in the grammar of
    `data/clock-network-32types/threshold_sweep_1_50/figures/
    fig10_user_selection.svg`:
      row 1 (synapse count): edges per type, pairwise Jaccard of edges,
          symmetry score, all vs t = 3…100;
      row 2 (connection ratio): the same three metrics vs r = 0.1…20 %.

How
    Import the fig10 style helpers from `250` (same Arial editable SVG, 1.8 x
    1.2 in axes, dataset/pair hues, 2.5 pt markers, 0.4/0.6 alpha, grouped
    panel/frame/tick-labels SVG) and plot the global comparison tables already
    produced by 262/263.

Inputs
    data/global_dataset_comparison/tables/01_volume_scope.csv
    data/global_dataset_comparison/tables/06_sweep_synapse_edge_census.csv
    data/global_dataset_comparison/tables/09_sweep_synapse_similarity.csv
    data/global_dataset_comparison/tables/10_sweep_ratio_edge_census.csv
    data/global_dataset_comparison/tables/12_sweep_ratio_similarity.csv
    data/global_dataset_comparison/tables/22_sweep_synapse_fafb_mcns_brain_only.csv
    data/global_dataset_comparison/tables/23_sweep_ratio_fafb_mcns_brain_only.csv
    data/global_dataset_comparison/tables/28_sweep_synapse_fafb_banc_brain_only.csv
    data/global_dataset_comparison/tables/29_sweep_ratio_fafb_banc_brain_only.csv

Outputs
    data/global_dataset_comparison/figures/fig1_user_selection.{png,svg}
    records/2026-11-16_global-dataset-comparison/run_manifest_264.json

Gates
    The grids are 3…100 (98 points) and 0.1…20.0 % (200 points); every panel
    has its three series; the SVG carries six `panel_N` groups, each with a
    `frame` and a `tick-labels` group.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402

be.use_drocat()
import _symmetry_ratio_panel as srp  # noqa: E402

OUT = be.PROJECT / "data" / "global_dataset_comparison"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
RECORD = be.PROJECT / "records" / "2026-11-16_global-dataset-comparison"
SYN_TICKS = [3, 25, 50, 75, 100]
RATIO_TICKS = [0.1, 5, 10, 15, 20]
PAIR_KEYS = [("FAFB", "MCNS"), ("FAFB", "BANC"), ("MCNS", "BANC")]
PAIR_LABEL = {"FAFB-MCNS": ("FAFB", "MCNS"),
              "FAFB-BANC": ("FAFB", "BANC"),
              "MCNS-BANC": ("MCNS", "BANC")}


def _load_250():
    spec = importlib.util.spec_from_file_location(
        "m250_style", Path(__file__).with_name(
            "250_intra_clock_threshold_sweep.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def per_type_panel(m, ax, frame, xcol, xlabel, adj):
    for ds in ("FAFB", "MCNS", "BANC"):
        part = frame[frame["volume"] == ds].sort_values(xcol)
        m._line(ax, part[xcol], part["type_edges"] / part["typed_types"],
                m.THEME[ds], ds, f"series-{ds}",
                marker=("o", "s", "^")[("FAFB", "MCNS", "BANC").index(ds)],
                alpha=0.4)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("edges per type")
    ax.set_yscale("log")
    ax.set_ylim(0.1, 200)
    ax.set_yticks([0.1, 1, 10, 100])
    ax.set_yticklabels(["0.1", "1", "10", "100"])
    m._log_minor_ticks(ax)
    ax.set_xlim((-0.2, 20.2) if adj else (2.0, 101.0))
    ax.set_xticks(RATIO_TICKS if adj else SYN_TICKS)
    if adj:
        ax.set_xticklabels(["0.1", "5", "10", "15", "20"])
    ax.legend(frameon=False, loc="upper right").set_gid("legend")
    m._despine(ax)


def similarity_panel(m, ax, frame, overrides, xcol, xlabel, adj):
    for key, label in PAIR_LABEL.items():
        part, shown = overrides.get(
            key, (frame, m.PAIR_LABEL[label]))
        part = part[part["pair"] == key].sort_values(xcol)
        m._line(ax, part[xcol], part["jaccard"], m.PAIR_HUE[label],
                shown, f"series-jaccard-{key}",
                marker=m.PAIR_MARKER[label], alpha=0.6)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Jaccard of edges")
    ax.set_ylim(0, 0.5)
    ax.set_yticks([0, 0.1, 0.2, 0.3, 0.4, 0.5])
    ax.set_xlim((-0.2, 20.2) if adj else (2.0, 101.0))
    ax.set_xticks(RATIO_TICKS if adj else SYN_TICKS)
    if adj:
        ax.set_xticklabels(["0.1", "5", "10", "15", "20"])
    ax.legend(frameon=False, loc="upper right", fontsize=6.8).set_gid("legend")
    m._despine(ax)


def main() -> int:
    syn = pd.read_csv(TABLES / "06_sweep_synapse_edge_census.csv")
    sim = pd.read_csv(TABLES / "09_sweep_synapse_similarity.csv")
    sim_brain = pd.read_csv(TABLES / "22_sweep_synapse_fafb_mcns_brain_only.csv")
    sim_banc = pd.read_csv(TABLES / "28_sweep_synapse_fafb_banc_brain_only.csv")
    ratio = pd.read_csv(TABLES / "10_sweep_ratio_edge_census.csv")
    sim_r = pd.read_csv(TABLES / "12_sweep_ratio_similarity.csv")
    sim_r_brain = pd.read_csv(TABLES / "23_sweep_ratio_fafb_mcns_brain_only.csv")
    sim_r_banc = pd.read_csv(TABLES / "29_sweep_ratio_fafb_banc_brain_only.csv")
    scope = pd.read_csv(TABLES / "01_volume_scope.csv").set_index("volume")
    symmetry = pd.read_csv(
        be.PROJECT / "data" / "sub_brain_regional" / "tables" /
        "18_module_symmetry_ratio.csv")
    ratio["typed_types"] = ratio["volume"].map(scope["typed_types"])
    if sorted(syn["threshold"].unique()) != list(range(3, 101)):
        raise SystemExit("[264] synapse grid is not 3…100")
    if sorted(ratio["basis_points"].unique()) != list(range(1, 201)):
        raise SystemExit("[264] ratio grid is not 1…200 basis points")

    m = _load_250()
    m._mpl()
    m.FIGURES = FIGURES
    fig, axes = m._panel_fig(3, nrows=2)
    per_type_panel(m, axes[0], syn, "threshold",
                   "synapse-count threshold t", False)
    overrides = {"FAFB-MCNS": (sim_brain, "FAFB–MCNS (brain)"),
                 "FAFB-BANC": (sim_banc, "FAFB–BANC (brain)")}
    similarity_panel(m, axes[1], sim, overrides, "threshold",
                     "synapse-count threshold t", False)
    srp.draw(m, axes[2], symmetry[symmetry.module == "ALL"], "synapse",
             "all modules", syn_ticks=SYN_TICKS)
    per_type_panel(m, axes[3], ratio, "ratio_pct",
                   "adj. ratio threshold r (%)", True)
    overrides_r = {"FAFB-MCNS": (sim_r_brain, "FAFB–MCNS (brain)"),
                   "FAFB-BANC": (sim_r_banc, "FAFB–BANC (brain)")}
    similarity_panel(m, axes[4], sim_r, overrides_r, "ratio_pct",
                     "adj. ratio threshold r (%)", True)
    srp.draw(m, axes[5], symmetry[symmetry.module == "ALL"], "ratio",
             "all modules")
    png, svg = m._save(fig, "fig1_user_selection")
    if svg.read_text().count('id="panel_') != 6:
        raise SystemExit("[264] expected six panel_N groups in the SVG")

    meta = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/264_global_dataset_user_selection_figure.py",
        "inputs": [str(TABLES / f) for f in (
            "01_volume_scope.csv", "06_sweep_synapse_edge_census.csv",
            "09_sweep_synapse_similarity.csv",
            "10_sweep_ratio_edge_census.csv",
            "12_sweep_ratio_similarity.csv",
            "22_sweep_synapse_fafb_mcns_brain_only.csv",
            "23_sweep_ratio_fafb_mcns_brain_only.csv",
            "28_sweep_synapse_fafb_banc_brain_only.csv",
            "29_sweep_ratio_fafb_banc_brain_only.csv")]
        + [str(be.PROJECT / "data" / "sub_brain_regional" / "tables" /
               "18_module_symmetry_ratio.csv")],
        "outputs": [str(png), str(svg)],
        "panels": ["E(t)/typed types", "Jaccard of edges(t)",
                   "symmetry score(t)",
                   "E(r)/typed types", "Jaccard of edges(r)",
                   "symmetry score(r)"],
        "layout": "2 rows x 3 columns; row 1 synapse count, row 2 ratio",
        "bilateral_edge_share": "n_shared / n_type_edges; shared = type edge "
                                "with both L and R presynaptic bodyIds",
        "brain_only_pairs": ["FAFB–MCNS", "FAFB–BANC"],
        "grids": {"synapse": [3, 100, 1, 98],
                  "ratio_pct": [0.1, 20.0, 0.1, 200]},
    }
    (RECORD / "run_manifest_264.json").write_text(
        json.dumps(meta, indent=2) + "\n")
    be.write_provenance(RECORD)
    print(f"[264] wrote {png} and {svg}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
