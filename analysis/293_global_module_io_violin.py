#!/usr/bin/env python
"""293 — violin version of the four-module I/O figure.

Question
    What is the per-neuron distribution behind the merged I/O totals: how many
    upstream + downstream synapses does each typed module neuron carry at the
    ≥3-synapse floor?

How
    Use 286's bodyId partition and the brain+VNC edge union. For every typed
    module neuron, sum outgoing and incoming typed synapses; module neurons with
    no typed edge are kept at zero. Violins are drawn per module with volume
    hue and face alpha 0.6.

Outputs
    data/global_module_compartments/tables/
        19_global_module_per_neuron_summary.csv
    data/global_module_compartments/figures/
        fig3_global_module_io_violin.{png,svg}
    data/processed/global_module_compartments/per_neuron_io_<volume>.parquet
    records/2026-11-16_global-module-compartments/run_manifest_293.json
"""
from __future__ import annotations

import importlib.util
import argparse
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


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(file))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--figure-only", action="store_true",
                    help="read the per-neuron parquet files from the prior run")
    args = ap.parse_args()
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    m250 = load("m250", "250_intra_clock_threshold_sweep.py")
    m278 = load("m278", "278_expanded_module_connectivity.py")
    m286 = load("m286", "286_global_module_connectivity.py")
    m250._mpl()
    rows = []
    if args.figure_only:
        for p in sorted(PROC.glob("per_neuron_io_*.parquet")):
            rows.append(pl.read_parquet(p).select(
                "volume", "module", "bodyId", "upstream", "downstream",
                "total").to_pandas())
        print(f"[293] read {len(rows)} per-neuron parquet files")
    else:
      for vol in VOLS:
          print(f"[293] {vol}")
          a = m286.load_all(vol)
          e = m278.attach(m278.load_edges(vol, a), a, vol)
          e = e.filter(pl.col("pre_typed") & pl.col("post_typed"))
          for mod in MODULES:
              ids = a.filter((pl.col("module") == mod) & pl.col("typed")).select(
                  "bodyId")
              idset = set(ids["bodyId"].to_list())
              if not idset:
                  continue
              out = (e.filter(pl.col("bodyId_pre").is_in(idset))
                     .group_by("bodyId_pre").agg(
                         pl.col("weight").sum().alias("upstream"))
                     .rename({"bodyId_pre": "bodyId"}))
              inn = (e.filter(pl.col("bodyId_post").is_in(idset))
                     .group_by("bodyId_post").agg(
                         pl.col("weight").sum().alias("downstream"))
                     .rename({"bodyId_post": "bodyId"}))
              d = (ids.join(out, on="bodyId", how="left")
                   .join(inn, on="bodyId", how="left")
                   .with_columns(pl.col("upstream").fill_null(0),
                                 pl.col("downstream").fill_null(0),
                                 pl.lit(vol).alias("volume"),
                                 pl.lit(mod).alias("module")))
              d = d.with_columns(
                  (pl.col("upstream") + pl.col("downstream")).alias("total"))
              d.write_parquet(PROC / f"per_neuron_io_{vol}_{mod.replace('/', '-')}.parquet")
              pdf = d.select("volume", "module", "bodyId", "upstream",
                             "downstream", "total").to_pandas()
              rows.append(pdf)
              print(f"[293] {vol} {mod}: {len(pdf)} neurons, "
                    f"median total {pdf.total.median():.1f}, max {pdf.total.max()}")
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
    d["y"] = np.log10(d["total"].astype(float) + 1.0)
    d["volume"] = pd.Categorical(d.volume, categories=VOLS, ordered=True)
    d["module"] = pd.Categorical(d.module, categories=MODULES, ordered=True)
    mpl_theme = m250.THEME
    fig, ax = plt.subplots(figsize=(8.8, 2.65))
    fig.subplots_adjust(left=0.09, right=0.985, bottom=0.25, top=0.96)
    sns.violinplot(
        data=d, x="module", y="y", hue="volume",
        order=MODULES, hue_order=VOLS,
        palette={v: mpl_theme[v] for v in VOLS},
        inner="quartile", cut=0, density_norm="width", bw_adjust=0.8,
        linewidth=0.7, saturation=0.9, dodge=True, ax=ax,
    )
    for c in ax.collections:
        c.set_alpha(0.6)
    ax.set_xlabel("")
    ax.set_ylabel("synapses per neuron (log10, up + down)")
    ax.set_yticks([0, 1, 2, 3, 4, 5])
    ax.set_yticklabels(["0", "10", "100", "1k", "10k", "100k"])
    ax.set_xticks(range(len(MODULES)))
    ax.set_xticklabels(MODULES, rotation=15, ha="right")
    ax.legend(title=None, frameon=False, loc="upper right", fontsize=6.8)
    m250._despine(ax)
    fig.savefig(FIGURES / "fig3_global_module_io_violin.png", dpi=300,
                bbox_inches="tight", transparent=False)
    fig.savefig(FIGURES / "fig3_global_module_io_violin.svg",
                bbox_inches="tight", transparent=False)
    plt.close(fig)
    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/293_global_module_io_violin.py",
        "modules": MODULES,
        "face_alpha": 0.6,
        "threshold": 3,
        "outputs": [str(TABLES / "19_global_module_per_neuron_summary.csv"),
                    str(FIGURES / "fig3_global_module_io_violin.png"),
                    str(FIGURES / "fig3_global_module_io_violin.svg")],
    }
    (RECORD / "run_manifest_293.json").write_text(json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print("[293] done")


if __name__ == "__main__":
    raise SystemExit(main())
