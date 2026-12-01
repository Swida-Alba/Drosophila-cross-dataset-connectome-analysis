#!/usr/bin/env python
"""295 — median/IQR bar companion for the per-neuron I/O distribution.

Question
    What are the median and interquartile range of total upstream + downstream
    synapses per module neuron, on a linear axis?

How
    Read 293's cached per-neuron distributions. Bars are medians; asymmetric
    error bars are Q1–Q3. No edge recomputation.

Outputs
    data/global_module_compartments/tables/
        20_global_module_median_quartile.csv
    data/global_module_compartments/figures/
        fig3_global_module_io_median_bar.{png,svg}
    records/2026-11-16_global-module-compartments/run_manifest_295.json
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402

be.use_drocat()

OUT = be.PROJECT / "data" / "global_module_compartments"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
PROC = be.PROCESSED / "global_module_compartments"
RECORD = be.PROJECT / "records" / "2026-11-16_global-module-compartments"
MODULES = ["optic", "central_brain", "VNC", "GNG/SEZ"]
VOLS = ["FAFB", "MCNS", "BANC"]


def load_250():
    spec = importlib.util.spec_from_file_location(
        "m250", Path(__file__).with_name("250_intra_clock_threshold_sweep.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    m = load_250()
    m._mpl()
    rows = []
    for p in sorted(PROC.glob("per_neuron_io_*.parquet")):
        rows.append(pl.read_parquet(p).select(
            "volume", "module", "bodyId", "total").to_pandas())
    df = pd.concat(rows, ignore_index=True)
    stat = (df.groupby(["volume", "module"]).total
            .agg(n="size", median="median",
                 q1=lambda s: s.quantile(0.25),
                 q3=lambda s: s.quantile(0.75))
            .reset_index())
    stat.to_csv(TABLES / "20_global_module_median_quartile.csv", index=False)

    fig, ax = plt.subplots(figsize=(8.8, 2.65))
    fig.subplots_adjust(left=0.09, right=0.985, bottom=0.25, top=0.96)
    x = np.arange(len(MODULES))
    width = 0.24
    for j, vol in enumerate(VOLS):
        med, lo, hi = [], [], []
        for mod in MODULES:
            q = stat[(stat.volume == vol) & (stat.module == mod)]
            if not len(q):
                med.append(np.nan); lo.append(np.nan); hi.append(np.nan)
                continue
            r = q.iloc[0]
            med.append(float(r["median"]))
            lo.append(float(r["median"] - r["q1"]))
            hi.append(float(r["q3"] - r["median"]))
        xpos = x + (j - 1) * width
        ax.bar(xpos, med, width=width, color=m.THEME[vol], label=vol,
               alpha=0.6, edgecolor="none",
               yerr=[lo, hi], capsize=2.2,
               error_kw={"elinewidth": 0.8, "capthick": 0.8,
                         "ecolor": "#333333"})
    ax.set_ylabel("median synapses per neuron (up + down)")
    ax.set_xticks(x)
    ax.set_xticklabels(MODULES, rotation=15, ha="right")
    ax.set_ylim(0, 4000)
    ax.set_yticks([0, 1000, 2000, 3000, 4000])
    ax.legend(frameon=False, loc="upper right", fontsize=6.8)
    ax.text(0.01, 0.97, "bar = median; error = Q1–Q3",
            transform=ax.transAxes, ha="left", va="top", fontsize=6.0,
            color="#555555")
    m._despine(ax)
    fig.savefig(FIGURES / "fig3_global_module_io_median_bar.png", dpi=300,
                bbox_inches="tight", transparent=False)
    fig.savefig(FIGURES / "fig3_global_module_io_median_bar.svg",
                bbox_inches="tight", transparent=False)
    plt.close(fig)
    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/295_global_module_io_median_bar.py",
        "modules": MODULES, "threshold": 3,
        "metric": "median total upstream + downstream synapses per neuron; "
                  "error bars Q1-Q3; linear y",
        "outputs": [str(TABLES / "20_global_module_median_quartile.csv"),
                    str(FIGURES / "fig3_global_module_io_median_bar.png"),
                    str(FIGURES / "fig3_global_module_io_median_bar.svg")],
    }
    (RECORD / "run_manifest_295.json").write_text(json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print("[295] done")


if __name__ == "__main__":
    raise SystemExit(main())
