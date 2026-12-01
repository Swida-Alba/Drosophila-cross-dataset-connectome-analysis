#!/usr/bin/env python
"""315 — labeled greedy copy of the 20-type cumulative coverage.

Question
    Show the 20-type cumulative coverage with the types ordered by the
    largest newly covered (uncovered) clock-neuron set at each step, rather
    than by each type's own total coverage.

Inputs
    data/.../bilateral-upstream-300synpases/tables/15_cumulative_coverage_top20.csv
    data/.../bilateral-upstream-300synpases/tables/01_coverage_top20_bilateral_cells.csv
    data/.../bilateral-upstream-300synpases/tables/03_coverage_vs_synapse_rank.csv

Outputs
    data/.../bilateral-upstream-300synpases/coverage_greedy/
      README.md
      fig1_cumulative_coverage_greedy.png|svg
      tables/01_greedy_coverage_order.csv
      manifest.json
    records/2026-11-23_type_mapper-cumulative-coverage-greedy/

Rule
    `15` is the output of `298`'s greedy walk on the strict-bilateral target
    sets: at each step it picks the type that adds the most previously
    uncovered clock neurons, using the FAFB/MCNS mean (`new_mean`) as the
    primary key. The new figure keeps that order and labels every type; the
    table also carries each type's own coverage rank for comparison. No
    connectivity is recomputed. The original SVG is not overwritten.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

ROOT = be.PROJECT
LANE = ROOT / "data" / "clock-upstream-2hop" / "bilateral-upstream-300synpases"
OUT = LANE / "coverage_greedy"
TABLES = OUT / "tables"
RECORD = ROOT / "records" / "2026-11-23_type_mapper-cumulative-coverage-greedy"
CUM = LANE / "tables" / "15_cumulative_coverage_top20.csv"
COVER = LANE / "tables" / "01_coverage_top20_bilateral_cells.csv"
RANK = LANE / "tables" / "03_coverage_vs_synapse_rank.csv"
ORIGINAL = LANE / "figures" / "cumulative_coverage_top20_bilateral_cells.svg"
FAFB = "#FF7F0E"
MCNS = "#1F77B4"


def log(*a):
    print(*a, flush=True)


def fail(msg: str):
    raise SystemExit(f"[315 GATE FAIL] {msg}")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    log(f"[321] greedy coverage copy — {datetime.now():%Y-%m-%d %H:%M:%S}")
    OUT.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    cum = pd.read_csv(CUM, dtype={"pre_key": str})
    cov = pd.read_csv(COVER, dtype={"pre_key": str})
    rank = pd.read_csv(RANK, dtype={"pre_key": str})
    if len(cum) != 20 or cum.pre_key.nunique() != 20:
        fail("15 is not 20 unique types")
    if set(cum.pre_key) != set(cov.pre_key) or set(cum.pre_key) != set(rank.pre_key):
        fail("coverage tables disagree on the type set")
    if list(cum["rank"]) != list(range(1, 21)):
        fail("15 is not ranks 1..20")
    new_mean = cum.new_mean.to_numpy(dtype=float)
    if (np.diff(new_mean) > 1e-9).any():
        fail("15 is not in non-increasing new-coverage order")
    if not np.allclose(new_mean, (cum.new_FAFB + cum.new_MCNS) / 2.0):
        fail("new_mean is not the FAFB/MCNS mean")
    if int(cum.cum_FAFB.iloc[-1]) != 207 or int(cum.cum_MCNS.iloc[-1]) != 218:
        fail("final cumulative totals changed")
    coverage_rank = cov.set_index("pre_key")["rank_coverage_bilateral_cells"]
    coverage_all65 = rank.set_index("pre_key")["published_coverage_rank"]
    if set(coverage_rank) != set(range(1, 21)):
        fail("type coverage rank is not 1..20")

    order = cum[[
        "rank", "pre_key", "pre_display_bilateral_cells",
        "targets_FAFB", "targets_MCNS", "new_FAFB", "new_MCNS",
        "new_mean", "cum_FAFB", "cum_MCNS", "frac_FAFB", "frac_MCNS",
    ]].copy()
    order = order.rename(columns={
        "rank": "greedy_rank",
        "pre_display_bilateral_cells": "type",
        "targets_FAFB": "type_coverage_FAFB",
        "targets_MCNS": "type_coverage_MCNS",
    })
    order["coverage_rank_type"] = order.pre_key.map(coverage_rank).astype(int)
    order["coverage_rank_all65"] = order.pre_key.map(coverage_all65).astype(int)
    order["rank_shift"] = order.coverage_rank_type - order.greedy_rank
    order["moved_earlier"] = order.rank_shift > 0
    order.to_csv(TABLES / "01_greedy_coverage_order.csv", index=False)

    mpl.rcParams.update({
        "svg.fonttype": "none", "pdf.fonttype": 42, "font.family": "Arial",
        "font.size": 8, "axes.linewidth": 0.8,
        "xtick.major.width": 0.8, "ytick.major.width": 0.8,
        "xtick.major.size": 3.5, "ytick.major.size": 3.5,
        "axes.facecolor": "white", "figure.facecolor": "white",
    })
    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(7.4, 5.2), sharex=True,
        gridspec_kw={"height_ratios": [1.45, 1.0]})
    ranks = order.greedy_rank.to_numpy()
    x = np.r_[0, ranks]
    for label, color, column in (
        ("FAFB (242 clock neurons)", FAFB, "cum_FAFB"),
        ("MCNS (245 clock neurons)", MCNS, "cum_MCNS"),
    ):
        ax1.step(x, np.r_[0, order[column].to_numpy()],
                 where="post", color=color, lw=1.6, alpha=0.75,
                 label=label)
        total = 242 if "FAFB" in label else 245
        ax1.axhline(total, color=color, ls=":", lw=1.0, alpha=0.9)
    ax1.set_ylabel("distinct clock neurons")
    ax1.set_ylim(-5, 262)
    ax1.set_xlim(0, 20.5)
    ax1.legend(frameon=False, fontsize=6.5, loc="lower right")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.set_title(
        "Cumulative coverage — types ordered by newly uncovered clock neurons",
        fontsize=9.5)

    width = 0.36
    ax2.bar(ranks - width / 2, order.new_FAFB, width=width,
            color=FAFB, alpha=0.75, edgecolor="none", label="FAFB")
    ax2.bar(ranks + width / 2, order.new_MCNS, width=width,
            color=MCNS, alpha=0.75, edgecolor="none", label="MCNS")
    ax2.plot(ranks, order.new_mean, color="#222222", marker="o",
             ms=2.5, lw=0.8, label="FM mean (ordering key)")
    for rank_value, value in zip(ranks, order.new_mean):
        if value > 0:
            ax2.text(rank_value, value + 1.0, f"{value:g}",
                     ha="center", va="bottom", fontsize=5.2,
                     color="#222222")
    ax2.axvline(13.5, color="#999999", ls=":", lw=0.8)
    ax2.text(13.65, ax2.get_ylim()[1] * 0.9,
             "no new\nneurons", fontsize=5.5, color="#666666",
             ha="left", va="top")
    ax2.set_ylabel("newly covered\nclock neurons")
    ax2.set_xlabel("types in greedy order (largest newly uncovered set first)")
    ax2.set_xticks(ranks)
    ax2.set_xticklabels(order.pre_key.tolist(), rotation=60,
                        ha="right", fontsize=6.8)
    ax2.set_xlim(0.4, 20.6)
    ax2.legend(frameon=False, fontsize=6.0, loc="upper right")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    fig.text(
        0.01, 0.005,
        "Order is the 298 greedy walk on the strict-bilateral target sets; "
        "type coverage rank is in the table. "
        f"Original: {ORIGINAL.name}.",
        fontsize=5.5, color="#666666", ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    base = OUT / "fig1_cumulative_coverage_greedy"
    fig.savefig(base.with_suffix(".png"), dpi=300, transparent=False,
                bbox_inches="tight", pad_inches=0.08)
    fig.savefig(base.with_suffix(".svg"), transparent=False,
                bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)

    readme = [
        "# Greedy cumulative coverage — 20 types",
        "",
        "The 20-type cumulative coverage with every type labeled in the",
        "greedy order used by `298`: at each step the type that adds the",
        "largest number of previously uncovered clock neurons is chosen",
        "(FAFB/MCNS mean; ties by total new neurons, then key).",
        "",
        "This is a **new copy** of `figures/cumulative_coverage_top20_bilateral_cells.svg`",
        "with the order made explicit; the original is untouched. The stored",
        "order comes from `tables/15_cumulative_coverage_top20.csv`; no",
        "connectivity was recomputed.",
        "",
        "## Files",
        "",
        "- `fig1_cumulative_coverage_greedy.png|svg` — cumulative curves with",
        "  labeled types and the per-step marginal bars.",
        "- `tables/01_greedy_coverage_order.csv` — greedy rank, new F/M/mean",
        "  coverage, cumulative F/M, type coverage rank, all-65 rank and shift.",
        "- `manifest.json` — source hashes, gates and provenance.",
        "",
        "## Reading the order",
        "",
        "The first 13 steps each add at least one new clock neuron; the",
        "remaining 7 types add none against this set. The table's",
        "`coverage_rank_type` is the type's own coverage rank (1–20), which",
        "differs from the greedy rank — for example DNpe053 is type-coverage",
        "#6 but greedy #3, SMP082 is #3 but greedy #4, aMe4 is #14 but greedy",
        "#7, and aMe12 is #17 but greedy #10.",
        "",
        "Producer: `analysis/321_cumulative_coverage_greedy.py`.",
        "Record: `records/2026-11-23_type_mapper-cumulative-coverage-greedy/`.",
        "",
    ]
    (OUT / "README.md").write_text("\n".join(readme), encoding="utf-8")
    record = [
        "# 2026-11-23 — greedy cumulative coverage copy",
        "",
        "## Question",
        "",
        "Write a new copy of the 20-type cumulative coverage ordered by the",
        "largest newly uncovered clock-neuron set, not by each type's own",
        "coverage.",
        "",
        "## Run",
        "",
        "- Script: `analysis/321_cumulative_coverage_greedy.py`",
        "- Source order: `15_cumulative_coverage_top20.csv` from `298`",
        "- Original figure: `figures/cumulative_coverage_top20_bilateral_cells.svg`",
        "- Output: `coverage_greedy/fig1_cumulative_coverage_greedy.png|svg`",
        "  and `coverage_greedy/tables/01_greedy_coverage_order.csv`.",
        "",
        "## Result",
        "",
        "- Greedy order: " + ", ".join(order.pre_key.tolist()) + ".",
        "- Final cumulative coverage: **207/242 FAFB**, **218/245 MCNS**.",
        "- First 13 steps add at least one new neuron; the remaining 7 add 0.",
        "- Type-coverage rank differs from greedy rank (e.g. DNpe053 #6→#3,",
        "  SMP082 #3→#4, aMe4 #14→#7, aMe12 #17→#10).",
        "",
        "## Gates",
        "",
        "- 20 unique types; greedy ranks 1–20; `new_mean` non-increasing.",
        "- `new_mean` equals (new_FAFB + new_MCNS)/2.",
        "- Final cumulative totals 207/218; type coverage ranks 1–20.",
        "",
    ]
    (RECORD / "record.md").write_text("\n".join(record), encoding="utf-8")
    be.write_provenance(RECORD)
    manifest = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/321_cumulative_coverage_greedy.py",
        "source_order": str(CUM.relative_to(ROOT)),
        "original": str(ORIGINAL.relative_to(ROOT)),
        "outputs": [
            {
                "path": str(path.relative_to(ROOT)),
                "bytes": path.stat().st_size,
                "sha256": sha256(path),
            }
            for path in (
                OUT / "fig1_cumulative_coverage_greedy.png",
                OUT / "fig1_cumulative_coverage_greedy.svg",
                TABLES / "01_greedy_coverage_order.csv",
                OUT / "README.md",
                RECORD / "record.md",
            )
        ],
        "gates": {
            "rows": 20,
            "greedy_order": order.pre_key.tolist(),
            "new_mean_nonincreasing": True,
            "final_FAFB": 207,
            "final_MCNS": 218,
            "type_coverage_rank": "1..20",
        },
        "provenance": be.provenance(),
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (RECORD / "run_manifest_321.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    log("[321] order: " + ", ".join(order.pre_key.tolist()))
    log("[321] wrote " + str(OUT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())