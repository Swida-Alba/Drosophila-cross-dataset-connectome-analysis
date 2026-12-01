#!/usr/bin/env python
"""288 — summary figures for the four global compartments.

Question
    What are the sizes, 4×4 matrices and I/O weights of optic, central brain,
    VNC and GNG/SEZ?

How
    Read 285–287 tables and draw with the 250 Arial/PPT-safe helper. VNC is
    absent in FAFB and is omitted from its log bars.

Outputs
    data/global_module_compartments/figures/
        fig1_global_module_inventory.{png,svg}
        fig2_global_module_matrix.{png,svg}
        fig3_global_module_io.{png,svg}
    records/2026-11-16_global-module-compartments/run_manifest_288.json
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

OUT = be.PROJECT / "data" / "global_module_compartments"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
RECORD = be.PROJECT / "records" / "2026-11-16_global-module-compartments"
MODULES = ["optic", "central_brain", "VNC", "GNG/SEZ"]
DS = ["FAFB", "MCNS", "BANC"]


def load_250():
    spec = importlib.util.spec_from_file_location(
        "m250", Path(__file__).with_name("250_intra_clock_threshold_sweep.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def val(scope, vol, module, col):
    q = scope[(scope.volume == vol) & (scope.module == module)]
    return int(q[col].iloc[0]) if len(q) else 0


def main() -> int:
    FIGURES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    m = load_250()
    m._mpl()
    m.FIGURES = FIGURES
    scope = pd.read_csv(TABLES / "03_global_module_scope.csv")

    fig, axes = m._panel_fig(2)
    x = np.arange(len(MODULES))
    width = 0.26
    for i, ds in enumerate(DS):
        axes[0].bar(x + (i - 1) * width,
                    [val(scope, ds, mod, "n_neurons") for mod in MODULES],
                    width=width, color=m.THEME[ds], label=ds, edgecolor="none")
        axes[1].bar(x + (i - 1) * width,
                    [val(scope, ds, mod, "n_types") for mod in MODULES],
                    width=width, color=m.THEME[ds], label=ds, edgecolor="none")
    axes[0].set_yscale("log")
    axes[0].set_ylim(1, 200000)
    axes[0].set_yticks([1, 10, 100, 1000, 10000, 100000])
    axes[0].set_yticklabels(["1", "10", "100", "1k", "10k", "100k"])
    axes[0].set_ylabel("neurons (log)")
    axes[1].set_ylim(0, 8000)
    axes[1].set_yticks([0, 2000, 4000, 6000, 8000])
    axes[1].set_ylabel("native types")
    for ax in axes:
        ax.set_xticks(x)
        ax.set_xticklabels(MODULES, rotation=20, ha="right")
        m._despine(ax)
    axes[0].legend(frameon=False, loc="upper right", fontsize=6.8).set_gid("legend")
    axes[1].legend(frameon=False, loc="upper left", fontsize=6.8).set_gid("legend")
    m._save(fig, "fig1_global_module_inventory")

    fig = plt.figure(figsize=(9.3, 3.25))
    w, h, gap, left, bottom = 2.2, 2.2, 0.35, 0.78, 0.75
    norm = Normalize(0, 1)
    for i, ds in enumerate(DS):
        ax = fig.add_axes([(left + i * (w + gap)) / 9.3, bottom / 3.25,
                           w / 9.3, h / 3.25])
        d = pd.read_csv(TABLES / f"07_global_module_matrix_{ds}.csv")
        piv = d.pivot(index="source_module", columns="target_module",
                      values="connection_ratio").reindex(
                          index=MODULES, columns=MODULES).fillna(0)
        ax.imshow(piv.values, cmap="Blues", vmin=0, vmax=1, aspect="auto")
        ax.set_xticks(range(len(MODULES)))
        ax.set_xticklabels(MODULES, rotation=35, ha="right", fontsize=6.0)
        ax.set_yticks(range(len(MODULES)))
        if i == 0:
            ax.set_yticklabels(MODULES, fontsize=6.0)
        else:
            ax.set_yticklabels([])
        ax.set_xlabel("target module")
        if i == 0:
            ax.set_ylabel("source module")
        ax.text(0.02, 1.02, ds, transform=ax.transAxes, ha="left",
                va="bottom", fontsize=7.2, color=m.THEME[ds])
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.tick_params(width=0.6, length=2)
    cax = fig.add_axes([0.965, bottom / 3.25, 0.012, h / 3.25])
    cb = fig.colorbar(ScalarMappable(norm=norm, cmap="Blues"), cax=cax)
    cb.set_label("connection ratio", fontsize=6.6)
    cb.ax.tick_params(labelsize=6.0, width=0.6, length=2)
    m._save(fig, "fig2_global_module_matrix")

    # Total = upstream + downstream; per-neuron = total / module neurons.
    scope = scope.copy()
    scope["total_weight"] = (
        scope["upstream_weight"] + scope["downstream_weight"])
    scope["upstream_per_neuron"] = (
        scope["upstream_weight"] / scope["n_neurons"].replace(0, np.nan))
    scope["downstream_per_neuron"] = (
        scope["downstream_weight"] / scope["n_neurons"].replace(0, np.nan))
    scope["total_per_neuron"] = (
        scope["total_weight"] / scope["n_neurons"].replace(0, np.nan))
    per = scope[["volume", "module", "n_neurons", "upstream_weight",
                 "downstream_weight", "total_weight", "upstream_per_neuron",
                 "downstream_per_neuron", "total_per_neuron"]].copy()
    per["threshold"] = 3
    per.to_csv(TABLES / "13_global_module_per_neuron_io.csv", index=False)

    fig, axes = m._panel_fig(2)
    settings = [
        (axes[0], "total_weight", "total synapses (up + down)",
         [(0, "0"), (5_000_000, "5M"), (10_000_000, "10M")], 11_500_000,
         "upper right"),
        (axes[1], "total_per_neuron", "total synapses / neuron",
         [(0, "0"), (200, "200"), (400, "400"), (600, "600"),
          (800, "800")], 850, "upper left"),
    ]
    for ax, col, ylabel, ticks, ymax, loc in settings:
        for i, ds in enumerate(DS):
            vals = [float(scope[(scope.volume == ds) & (scope.module == mod)]
                          [col].iloc[0]) if len(scope[(scope.volume == ds) &
                          (scope.module == mod)]) else 0.0
                    for mod in MODULES]
            vals = [0.0 if np.isnan(v) else v for v in vals]
            ax.bar(x + (i - 1) * width, vals, width=width,
                   color=m.THEME[ds], label=ds, edgecolor="none")
        ax.set_ylim(0, ymax)
        ax.set_yticks([t[0] for t in ticks])
        ax.set_yticklabels([t[1] for t in ticks])
        ax.set_ylabel(ylabel)
        ax.set_xticks(x)
        ax.set_xticklabels(MODULES, rotation=20, ha="right")
        ax.legend(frameon=False, loc=loc, fontsize=6.6).set_gid("legend")
        m._despine(ax)
    m._save(fig, "fig3_global_module_io")

    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/288_global_module_figures.py",
        "modules": MODULES,
        "outputs": [str(FIGURES / f"{n}.{ext}")
                    for n in ("fig1_global_module_inventory",
                              "fig2_global_module_matrix",
                              "fig3_global_module_io")
                    for ext in ("png", "svg")],
        "per_neuron_table": str(TABLES / "13_global_module_per_neuron_io.csv"),
    }
    (RECORD / "run_manifest_288.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print("[288] figures written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
