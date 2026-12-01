#!/usr/bin/env python
"""294 — box-plot version of the four-module per-neuron I/O figure.

Question
    Show the per-neuron upstream + downstream synapse distribution without the
    long tails: a box plot with outliers hidden, face alpha 0.6, and the same
    module/volume grouping as the violin version.

How
    Reuse 293's cached per-neuron parquet files. No edge recomputation.
    Whiskers are 1.5×IQR; fliers are hidden.

Outputs
    data/global_module_compartments/tables/
        19_global_module_per_neuron_summary.csv
    data/global_module_compartments/figures/
        fig3_global_module_io_boxplot.{png,svg}
    records/2026-11-16_global-module-compartments/run_manifest_294.json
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
import pandas as pd
import polars as pl
import seaborn as sns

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
    m250 = load_250()
    m250._mpl()
    rows = []
    for p in sorted(PROC.glob("per_neuron_io_*.parquet")):
        rows.append(pl.read_parquet(p).select(
            "volume", "module", "bodyId", "upstream", "downstream",
            "total").to_pandas())
    df = pd.concat(rows, ignore_index=True)
    summary = (df.groupby(["volume", "module"]).total
               .agg(n="size", n_zero=lambda s: int((s == 0).sum()),
                    mean="mean", median="median",
                    q1=lambda s: s.quantile(0.25),
                    q3=lambda s: s.quantile(0.75),
                    p95=lambda s: s.quantile(0.95), max="max")
               .reset_index())
    summary.to_csv(TABLES / "19_global_module_per_neuron_summary.csv", index=False)

    d = df.copy()
    d["volume"] = pd.Categorical(d.volume, categories=VOLS, ordered=True)
    d["module"] = pd.Categorical(d.module, categories=MODULES, ordered=True)
    fig, ax = plt.subplots(figsize=(8.8, 2.65))
    fig.subplots_adjust(left=0.09, right=0.985, bottom=0.25, top=0.96)
    sns.boxplot(
        data=d, x="module", y="total", hue="volume",
        order=MODULES, hue_order=VOLS,
        palette={v: m250.THEME[v] for v in VOLS},
        width=0.7, linewidth=0.7, fliersize=0,
        showfliers=False, whis=1.5, dodge=True, ax=ax,
    )
    for patch in ax.patches:
        patch.set_alpha(0.6)
    ax.set_xlabel("")
    ax.set_ylabel("synapses per neuron (up + down)")
    ax.set_xticks(range(len(MODULES)))
    ax.set_xticklabels(MODULES, rotation=15, ha="right")
    ax.set_ylim(0, 8500)
    ax.set_yticks([0, 2000, 4000, 6000, 8000])
    ax.legend(title=None, frameon=False, loc="upper right", fontsize=6.8)
    m250._despine(ax)
    fig.savefig(FIGURES / "fig3_global_module_io_boxplot.png", dpi=300,
                bbox_inches="tight", transparent=False)
    fig.savefig(FIGURES / "fig3_global_module_io_boxplot.svg",
                bbox_inches="tight", transparent=False)
    plt.close(fig)
    old = be.archive_superseded_all([
        FIGURES / "fig3_global_module_io_violin.png",
        FIGURES / "fig3_global_module_io_violin.svg",
    ])
    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/294_global_module_io_boxplot.py",
        "modules": MODULES,
        "face_alpha": 0.6,
        "threshold": 3,
        "whisker": "1.5*IQR; outliers hidden",
        "outputs": [str(TABLES / "19_global_module_per_neuron_summary.csv"),
                    str(FIGURES / "fig3_global_module_io_boxplot.png"),
                    str(FIGURES / "fig3_global_module_io_boxplot.svg")],
        "violin_archived": [str(x) for x in old],
    }
    (RECORD / "run_manifest_294.json").write_text(json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print("[294] done")


if __name__ == "__main__":
    raise SystemExit(main())
