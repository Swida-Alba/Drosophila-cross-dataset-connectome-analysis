#!/usr/bin/env python
"""272 — sub-brain regional figures.

Question
    Visual summaries of the six-module inventory, module-to-module matrices and
    upstream/downstream weights.

How
    Read the 269–271 tables and draw with the 250 style helpers: Arial
    editable SVG, no grid/top-right spines, theme hues, 2.5 pt markers where
    markers are used. Matrices use the module connection ratio (0–1).

Outputs
    data/sub_brain_regional/figures/
        fig1_module_inventory.{png,svg}
        fig2_module_matrix.{png,svg}
        fig3_module_io.{png,svg}
    records/2026-11-16_sub-brain-regional-analysis/run_manifest_272.json
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402

be.use_drocat()

OUT = be.PROJECT / "data" / "sub_brain_regional"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
RECORD = be.PROJECT / "records" / "2026-11-16_sub-brain-regional-analysis"
MODULES = ["FB", "EB", "optic", "MB", "clock", "LH", "AL"]
MATRIX = MODULES + ["other"]
DS = ["FAFB", "MCNS", "BANC"]


def load_250():
    spec = importlib.util.spec_from_file_location(
        "m250", Path(__file__).with_name("250_intra_clock_threshold_sweep.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    m = load_250()
    m._mpl()
    m.FIGURES = FIGURES
    scope = pd.read_csv(TABLES / "03_module_scope.csv")

    # fig1: inventory bars.
    fig, axes = m._panel_fig(2)
    x = np.arange(len(MODULES))
    width = 0.26
    for i, ds in enumerate(DS):
        vals = [int(scope[(scope.volume == ds) & (scope.module == mod)
                          ].n_neurons.iloc[0]) for mod in MODULES]
        axes[0].bar(x + (i - 1) * width, vals, width=width,
                    color=m.THEME[ds], label=ds, edgecolor="none")
        vals_t = [int(scope[(scope.volume == ds) & (scope.module == mod)
                            ].n_types.iloc[0]) for mod in MODULES]
        axes[1].bar(x + (i - 1) * width, vals_t, width=width,
                    color=m.THEME[ds], label=ds, edgecolor="none")
    axes[0].set_yscale("log")
    axes[0].set_ylim(100, 200000)
    axes[0].set_yticks([100, 1000, 10000, 100000])
    axes[0].set_yticklabels(["100", "1k", "10k", "100k"])
    axes[0].set_ylabel("neurons (log)")
    axes[1].set_ylim(0, 460)
    axes[1].set_yticks([0, 100, 200, 300, 400])
    axes[1].set_ylabel("native types")
    for ax in axes:
        ax.set_xticks(x)
        ax.set_xticklabels(MODULES, rotation=0)
        ax.legend(frameon=False, loc="upper right", fontsize=6.8).set_gid("legend")
        m._despine(ax)
    m._save(fig, "fig1_module_inventory")

    # fig2: 7x7 module ratio heatmaps.
    fig = plt.figure(figsize=(8.4, 3.15))
    w, h, gap, left, bottom = 2.15, 2.15, 0.35, 0.75, 0.75
    norm = Normalize(0, 1)
    im = None
    for i, ds in enumerate(DS):
        ax = fig.add_axes([(left + i * (w + gap)) / 8.4, bottom / 3.15,
                           w / 8.4, h / 3.15])
        d = pd.read_csv(TABLES / f"07_module_matrix_{ds}.csv")
        piv = d.pivot(index="source_module", columns="target_module",
                      values="connection_ratio").reindex(
                          index=MATRIX, columns=MATRIX).fillna(0)
        im = ax.imshow(piv.values, cmap="Blues", vmin=0, vmax=1,
                       aspect="auto")
        ax.set_xticks(range(len(MATRIX)))
        ax.set_xticklabels(MATRIX, rotation=45, ha="right", fontsize=6.0)
        ax.set_yticks(range(len(MATRIX)))
        ax.set_yticklabels(MATRIX, fontsize=6.0)
        ax.set_xlabel("target module")
        if i == 0:
            ax.set_ylabel("source module")
        ax.text(0.02, 1.02, ds, transform=ax.transAxes, ha="left",
                va="bottom", fontsize=7.2, color=m.THEME[ds])
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.tick_params(width=0.6, length=2)
    cax = fig.add_axes([0.96, bottom / 3.15, 0.012, h / 3.15])
    cb = fig.colorbar(ScalarMappable(norm=norm, cmap="Blues"), cax=cax)
    cb.set_label("connection ratio", fontsize=6.6)
    cb.ax.tick_params(labelsize=6.0, width=0.6, length=2)
    m._save(fig, "fig2_module_matrix")

    # fig3: module upstream/downstream weights.
    fig, axes = m._panel_fig(2)
    for direction, ax in (("upstream", axes[0]),
                          ("downstream", axes[1])):
        for i, ds in enumerate(DS):
            vals = [int(scope[(scope.volume == ds) & (scope.module == mod)
                              ][f"{direction}_weight"].iloc[0])
                    for mod in MODULES]
            ax.bar(x + (i - 1) * width, vals, width=width,
                   color=m.THEME[ds], label=ds, edgecolor="none")
        ax.set_yscale("log")
        ax.set_ylim(1e4, 1e8)
        ax.set_yticks([1e4, 1e5, 1e6, 1e7])
        ax.set_yticklabels(["10k", "100k", "1M", "10M"])
        ax.set_ylabel(f"{direction} synapses (log)")
        ax.set_xticks(x)
        ax.set_xticklabels(MODULES, rotation=0)
        ax.legend(frameon=False, loc="upper right", fontsize=6.8).set_gid("legend")
        m._despine(ax)
    m._save(fig, "fig3_module_io")

    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/272_module_figures.py",
        "outputs": [str(FIGURES / f) for f in (
            "fig1_module_inventory.png", "fig1_module_inventory.svg",
            "fig2_module_matrix.png", "fig2_module_matrix.svg",
            "fig3_module_io.png", "fig3_module_io.svg")],
    }
    (RECORD / "run_manifest_272.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print("[272] figures written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
