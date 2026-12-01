#!/usr/bin/env python
"""280 — expanded-module figures.

Question
    What do the eight top-level modules look like by size, native-type count,
    9×9 connectivity matrix, upstream/downstream weight and CX submodule
    composition?

How
    Read the 277–279 tables and draw with the 250 Arial/PPT-safe helper. VNC is
    absent in FAFB by design (the bar is zero and omitted from the log panel).
    CX_FB/CX_EB/CX_other are views inside CX, not additional top-level modules.

Outputs
    data/sub_brain_regional_expanded/figures/
        fig1_module_inventory.{png,svg}
        fig2_module_matrix.{png,svg}
        fig3_module_io.{png,svg}
        fig4_cx_submodules.{png,svg}
    records/2026-11-16_expanded-region-modules/run_manifest_280.json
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

OUT = be.PROJECT / "data" / "sub_brain_regional_expanded"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
RECORD = be.PROJECT / "records" / "2026-11-16_expanded-region-modules"
MODULES = ["optic", "MB", "clock", "LH", "AL", "CX", "VNC", "SEZ"]
MATRIX = MODULES + ["other"]
SUBMODULES = ["CX_FB", "CX_EB", "CX_other"]
DS = ["FAFB", "MCNS", "BANC"]


def load_250():
    spec = importlib.util.spec_from_file_location(
        "m250", Path(__file__).with_name("250_intra_clock_threshold_sweep.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def val(scope, vol, module, col):
    return int(scope[(scope.volume == vol) & (scope.module == module)][col].iloc[0])


def main() -> int:
    FIGURES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    m = load_250()
    m._mpl()
    m.FIGURES = FIGURES
    scope = pd.read_csv(TABLES / "03_module_scope.csv")
    inventory = pd.read_csv(TABLES / "02_module_type_inventory.csv")

    # fig1: inventory.
    fig, axes = m._panel_fig(2)
    x = np.arange(len(MODULES))
    width = 0.26
    for i, ds in enumerate(DS):
        vals = [val(scope, ds, mod, "n_neurons") for mod in MODULES]
        axes[0].bar(x + (i - 1) * width, vals, width=width,
                    color=m.THEME[ds], label=ds, edgecolor="none")
        vals_t = [val(scope, ds, mod, "n_types") for mod in MODULES]
        axes[1].bar(x + (i - 1) * width, vals_t, width=width,
                    color=m.THEME[ds], label=ds, edgecolor="none")
    axes[0].set_yscale("log")
    axes[0].set_ylim(1, 200000)
    axes[0].set_yticks([1, 10, 100, 1000, 10000, 100000])
    axes[0].set_yticklabels(["1", "10", "100", "1k", "10k", "100k"])
    axes[0].set_ylabel("neurons (log)")
    axes[1].set_ylim(0, 4200)
    axes[1].set_yticks([0, 1000, 2000, 3000, 4000])
    axes[1].set_ylabel("native types")
    for ax in axes:
        ax.set_xticks(x)
        ax.set_xticklabels(MODULES, rotation=25, ha="right")
        m._despine(ax)
    axes[0].legend(frameon=False, loc="upper right", fontsize=6.8).set_gid("legend")
    axes[1].legend(frameon=False, loc="upper left", fontsize=6.8).set_gid("legend")
    m._save(fig, "fig1_module_inventory")

    # fig2: 9×9 matrix per volume.
    fig = plt.figure(figsize=(9.8, 3.35))
    w, h, gap, left, bottom = 2.55, 2.4, 0.32, 0.82, 0.8
    norm = Normalize(0, 1)
    for i, ds in enumerate(DS):
        ax = fig.add_axes([(left + i * (w + gap)) / 9.8, bottom / 3.35,
                           w / 9.8, h / 3.35])
        d = pd.read_csv(TABLES / f"07_module_matrix_{ds}.csv")
        piv = d.pivot(index="source_module", columns="target_module",
                      values="connection_ratio").reindex(
                          index=MATRIX, columns=MATRIX).fillna(0)
        ax.imshow(piv.values, cmap="Blues", vmin=0, vmax=1, aspect="auto")
        ax.set_xticks(range(len(MATRIX)))
        ax.set_xticklabels(MATRIX, rotation=45, ha="right", fontsize=5.8)
        ax.set_yticks(range(len(MATRIX)))
        ax.set_yticklabels(MATRIX, fontsize=5.8)
        ax.set_xlabel("target module")
        if i == 0:
            ax.set_ylabel("source module")
        ax.text(0.02, 1.02, ds, transform=ax.transAxes, ha="left",
                va="bottom", fontsize=7.2, color=m.THEME[ds])
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.tick_params(width=0.6, length=2)
    cax = fig.add_axes([0.97, bottom / 3.35, 0.012, h / 3.35])
    cb = fig.colorbar(ScalarMappable(norm=norm, cmap="Blues"), cax=cax)
    cb.set_label("connection ratio", fontsize=6.6)
    cb.ax.tick_params(labelsize=6.0, width=0.6, length=2)
    m._save(fig, "fig2_module_matrix")

    # fig3: I/O.
    fig, axes = m._panel_fig(2)
    for direction, ax in (("upstream", axes[0]), ("downstream", axes[1])):
        for i, ds in enumerate(DS):
            vals = [val(scope, ds, mod, f"{direction}_weight") for mod in MODULES]
            ax.bar(x + (i - 1) * width, vals, width=width,
                   color=m.THEME[ds], label=ds, edgecolor="none")
        ax.set_yscale("log")
        ax.set_ylim(1e3, 1e9)
        ax.set_yticks([1e3, 1e4, 1e5, 1e6, 1e7, 1e8])
        ax.set_yticklabels(["1k", "10k", "100k", "1M", "10M", "100M"])
        ax.set_ylabel(f"{direction} synapses (log)")
        ax.set_xticks(x)
        ax.set_xticklabels(MODULES, rotation=25, ha="right")
        ax.legend(frameon=False, loc="upper right", fontsize=6.8).set_gid("legend")
        m._despine(ax)
    m._save(fig, "fig3_module_io")

    # fig4: CX submodule counts and intra-CX diagonal weights.
    fig, axes = m._panel_fig(2)
    xs = np.arange(len(SUBMODULES))
    for i, ds in enumerate(DS):
        counts = []
        for sub in SUBMODULES:
            q = inventory[(inventory.volume == ds) &
                          (inventory.module == sub)]
            counts.append(int(q.n_neurons.sum()) if len(q) else 0)
        axes[0].bar(xs + (i - 1) * width, counts, width=width,
                    color=m.THEME[ds], label=ds, edgecolor="none")
        d = pd.read_csv(TABLES / f"04b_cx_submodule_edges_{ds}.csv")
        wts = []
        for sub in SUBMODULES:
            q = d[(d.sub_pre == sub) & (d.sub_post == sub)]
            wts.append(int(q.weight.sum()) if len(q) else 0)
        axes[1].bar(xs + (i - 1) * width, wts, width=width,
                    color=m.THEME[ds], label=ds, edgecolor="none")
    axes[0].set_ylabel("CX submodule neurons")
    axes[0].set_ylim(0, 2400)
    axes[1].set_yscale("log")
    axes[1].set_ylim(1, 2e6)
    axes[1].set_ylabel("synapses (log)")
    for ax in axes:
        ax.set_xticks(xs)
        ax.set_xticklabels(SUBMODULES, rotation=15, ha="right")
        m._despine(ax)
    axes[0].legend(frameon=False, loc="upper right", fontsize=6.8).set_gid("legend")
    axes[1].legend(loc="lower left", fontsize=6.8, frameon=True,
                   facecolor="white", edgecolor="none", framealpha=0.9).set_gid("legend")
    m._save(fig, "fig4_cx_submodules")

    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/280_expanded_module_figures.py",
        "modules": MODULES,
        "submodules": SUBMODULES,
        "outputs": [str(FIGURES / f"{n}.{ext}")
                    for n in ("fig1_module_inventory", "fig2_module_matrix",
                              "fig3_module_io", "fig4_cx_submodules")
                    for ext in ("png", "svg")],
    }
    (RECORD / "run_manifest_280.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print("[280] figures written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
