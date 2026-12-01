#!/usr/bin/env python
"""311 — per-cell coverage and clock-targeted synapse distributions.

Question
    For the 20 >300-synapse bilateral upstream types, how are clock
    coverage and the number of synapses onto clock neurons distributed
    over their single strict bilateral cells?

Inputs
    data/.../bilateral-upstream-300synpases/tables/12_bilateral_cell_population.csv
        per-cell clock_targets (distinct clock neurons with >=3 synapses)
        and clock_types_strict for FAFB, MCNS and BANC strict cells.
    data/.../bilateral-upstream-300synpases/tables/17_output_share_by_cell_bilateral.csv
        per-cell total outgoing synapses, to-clock synapses and the
        to-clock share for the 188 FAFB+MCNS strict cells.

Outputs
    data/.../bilateral-upstream-300synpases/neuron_distributions/
      README.md
      tables/01_per_cell_coverage_and_to_clock_synapses.csv
      tables/02_distribution_summary.csv
      figures/fig1_coverage_distribution_by_neuron.png|svg
      figures/fig2_to_clock_synapses_distribution_by_neuron.png|svg
      manifest.json
    records/<date>_type_mapper-neuron-distributions/

Rule
    One point = one strict bilateral cell; FAFB+MCNS only, matching the
    `output_to_clock_share_bilateral_cells` page. BANC is excluded because
    `17` has no per-cell synapse field for BANC. Coverage is
    `12.clock_targets` (distinct clock targets with >=3 synapses); the
    synapse distribution is `17.to_clock_synapses` (all synapses onto
    clock neurons, including sub-3 contacts). It is not total outgoing
    (`17.total_synapses`) and not the strict >=3 clock-target sum
    (`12.synapses_total`). Figures use the sample page's grammar: per-cell
    points, volume-shaped markers, type median tick and a 25-75% cell IQR
    whisker.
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
from matplotlib.lines import Line2D

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

ROOT = be.PROJECT
LANE = ROOT / "data" / "clock-upstream-2hop" / "bilateral-upstream-300synpases"
TABLES = LANE / "tables"
OUT = LANE / "neuron_distributions"
OUT_TABLES = OUT / "tables"
FIGURES = OUT / "figures"
RECORD = ROOT / "records" / "2026-11-19_type_mapper-neuron-distributions"

POP = TABLES / "12_bilateral_cell_population.csv"
OUTSHARE = TABLES / "17_output_share_by_cell_bilateral.csv"
PER_TYPE = TABLES / "13_bilateral_cells_per_type.csv"

VOL_COLOR = {"FAFB": "#FF7F0E", "MCNS": "#1F77B4"}
METRICS = {
    "clock_targets": {
        "label": "clock neurons targeted per cell",
        "short": "coverage",
        "figure": "fig1_coverage_distribution_by_neuron",
        "title": "Clock coverage of single bilateral cells",
        "axis_max": 80,
        "axis_ticks": np.arange(0, 81, 10),
    },
    "to_clock_synapses": {
        "label": "synapses onto clock neurons per cell",
        "short": "clock-targeted synapses",
        "figure": "fig2_to_clock_synapses_distribution_by_neuron",
        "title": "Clock-targeted synapses of single bilateral cells",
        "axis_max": 900,
        "axis_ticks": np.arange(0, 801, 200),
    },
}


def log(*args):
    print(*args, flush=True)


def fail(message: str):
    raise SystemExit(f"[311 GATE FAIL] {message}")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_cells() -> pd.DataFrame:
    pop = pd.read_csv(POP, dtype={"bodyId_pre": str})
    out = pd.read_csv(OUTSHARE, dtype={"bodyId_pre": str})
    if len(pop) != 229:
        fail(f"population table: expected 229 rows, got {len(pop)}")
    if len(out) != 188 or out.dataset.nunique() != 2:
        fail(f"output table: expected 188 FAFB+MCNS rows, got {len(out)}")
    if set(out.dataset) != {"FAFB", "MCNS"}:
        fail(f"unexpected output volumes: {sorted(out.dataset.unique())}")
    if set(pop.dataset) != {"FAFB", "MCNS", "BANC"}:
        fail("population table must carry FAFB, MCNS and BANC")

    cells = out.merge(
        pop[[
            "dataset", "bodyId_pre", "pre_native", "clock_targets",
            "clock_targets_L", "clock_targets_R", "clock_types_strict",
        ]],
        on=["dataset", "bodyId_pre"], how="left", validate="one_to_one",
    )
    if cells[["clock_targets", "clock_types_strict"]].isna().any().any():
        fail("a strict cell has no population row")
    cells = cells.rename(columns={
        "pre_key": "type",
        "total_synapses": "total_outgoing_synapses",
    })
    cells["clock_targets"] = cells.clock_targets.astype(int)
    cells["clock_types_strict"] = cells.clock_types_strict.astype(int)
    cells["total_outgoing_synapses"] = cells.total_outgoing_synapses.astype(int)
    cells["to_clock_synapses"] = cells.to_clock_synapses.astype(int)
    cells["clock_targets_check"] = (
        cells.clock_targets_L + cells.clock_targets_R)
    if not (cells.clock_targets == cells.clock_targets_check).all():
        fail("clock_targets != clock_targets_L + clock_targets_R")
    if (cells.total_outgoing_synapses <= 0).any():
        fail("non-positive total outgoing synapse count")
    if (cells.to_clock_synapses > cells.total_outgoing_synapses).any():
        fail("to-clock synapses exceed total outgoing synapses")
    if cells.duplicated(["dataset", "bodyId_pre"]).any():
        fail("duplicate dataset/bodyId cell")
    return cells


def per_type_counts(cells: pd.DataFrame) -> pd.Series:
    expected = pd.read_csv(PER_TYPE)
    expected = expected[expected.dataset.isin(["FAFB", "MCNS"])]
    expected = (expected.groupby("pre_key").cells_bilateral.sum()
                .reindex(sorted(cells.type.unique())))
    observed = cells.groupby("type").size().reindex(expected.index)
    if expected.isna().any() or (observed.to_numpy() != expected.to_numpy()).any():
        fail("per-type cell counts disagree with 13_bilateral_cells_per_type")
    return observed


def add_orders(cells: pd.DataFrame) -> tuple[list[str], list[str]]:
    pooled = cells.groupby("type").agg(
        n=("bodyId_pre", "size"),
        coverage_median=("clock_targets", "median"),
        coverage_mean=("clock_targets", "mean"),
        synapse_median=("to_clock_synapses", "median"),
        synapse_mean=("to_clock_synapses", "mean"),
    )
    if len(pooled) != 20:
        fail(f"expected 20 types, got {len(pooled)}")
    coverage_order = list(
        pooled.sort_values(
            ["coverage_median", "coverage_mean", "n"],
            ascending=[False, False, False],
        ).index)
    synapse_order = list(
        pooled.sort_values(
            ["synapse_median", "synapse_mean", "n"],
            ascending=[False, False, False],
        ).index)
    cov_rank = {k: i + 1 for i, k in enumerate(coverage_order)}
    syn_rank = {k: i + 1 for i, k in enumerate(synapse_order)}
    cells["coverage_order"] = cells.type.map(cov_rank).astype(int)
    cells["synapse_order"] = cells.type.map(syn_rank).astype(int)
    return coverage_order, synapse_order


def summarize(cells: pd.DataFrame, coverage_order: list[str],
              synapse_order: list[str]) -> pd.DataFrame:
    rows = []
    for metric, spec in METRICS.items():
        order = coverage_order if metric == "clock_targets" else synapse_order
        for scope, part in (
            ("FAFB", cells[cells.dataset == "FAFB"]),
            ("MCNS", cells[cells.dataset == "MCNS"]),
            ("pooled", cells),
        ):
            for type_ in order:
                vals = part.loc[part.type == type_, metric].to_numpy(dtype=float)
                if len(vals) == 0:
                    fail(f"{metric}/{scope}/{type_}: no cells")
                q1, med, q3 = np.quantile(vals, [0.25, 0.5, 0.75])
                rows.append({
                    "metric": metric,
                    "scope": scope,
                    "type": type_,
                    "n": len(vals),
                    "min": float(vals.min()),
                    "q1": float(q1),
                    "median": float(med),
                    "q3": float(q3),
                    "max": float(vals.max()),
                    "mean": float(vals.mean()),
                    "coverage_order": coverage_order.index(type_) + 1,
                    "synapse_order": synapse_order.index(type_) + 1,
                })
    summary = pd.DataFrame(rows)
    if len(summary) != 120:
        fail(f"summary: expected 120 rows, got {len(summary)}")
    for metric in METRICS:
        sub = summary[summary.metric == metric]
        if sub[sub.scope == "pooled"].n.sum() != len(cells):
            fail(f"{metric}: pooled n does not sum to the cell count")
        if (sub.q1 > sub["median"]).any() or (sub["median"] > sub.q3).any():
            fail(f"{metric}: quantiles are not ordered")
    return summary


def plot_metric(cells: pd.DataFrame, metric: str, order: list[str],
                summary: pd.DataFrame):
    spec = METRICS[metric]
    pooled = summary[(summary.metric == metric)
                     & (summary.scope == "pooled")].set_index("type")
    pos = {k: i for i, k in enumerate(order)}
    y = np.arange(len(order))
    fig, ax = plt.subplots(figsize=(3.9, 4.6))
    mpl.rcParams.update({
        "svg.fonttype": "none", "pdf.fonttype": 42, "font.family": "Arial",
        "axes.linewidth": 0.8, "xtick.major.width": 0.8,
        "ytick.major.width": 0.8, "font.size": 8,
        "axes.edgecolor": "#000000", "text.color": "#000000",
        "axes.labelcolor": "#000000", "xtick.color": "#000000",
        "ytick.color": "#000000", "xtick.bottom": True,
        "ytick.left": True, "xtick.major.size": 3.5,
        "ytick.major.size": 3.5,
    })
    lw = 1.2
    rng = np.random.default_rng(7)
    cd = cells.sort_values(["type", "dataset", "bodyId_pre"]).reset_index(
        drop=True)
    for lab, marker in (("FAFB", "^"), ("MCNS", "o")):
        sub = cd[cd.dataset == lab]
        ax.scatter(
            sub[metric],
            [pos[k] + rng.uniform(-0.18, 0.18) for k in sub.type],
            s=14, marker=marker, color=VOL_COLOR[lab], alpha=0.6,
            linewidths=0, zorder=4, label=lab,
        )
    lo = pooled.loc[order, "q1"].to_numpy(dtype=float)
    med = pooled.loc[order, "median"].to_numpy(dtype=float)
    hi = pooled.loc[order, "q3"].to_numpy(dtype=float)
    ax.errorbar(
        med, y, xerr=[med - lo, hi - med],
        fmt="none", ecolor="#222222", elinewidth=lw, capsize=2.6,
        capthick=lw, zorder=6,
    )
    for v, yy in zip(med, y):
        ax.plot([v, v], [yy - 0.2, yy + 0.2], color="#222222", lw=lw,
                zorder=7, solid_capstyle="butt")

    ax.set_yticks(y)
    ax.set_yticklabels(order, fontsize=6.5)
    ax.invert_yaxis()
    ticks = spec["axis_ticks"]
    ax.set_xlim(0, spec["axis_max"])
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{v:.0f}" for v in ticks], fontsize=6)
    if cells[metric].max() > spec["axis_max"]:
        fail(f"a {metric} value exceeds the 0-{spec['axis_max']} axis")
    ax.tick_params(axis="x", which="major", width=0.8, length=3.5)
    ax.tick_params(axis="y", which="major", width=0.8, length=3.5)
    ax.set_xlabel(spec["label"], fontsize=7)
    ax.set_ylabel("upstream type (bilateral cells)", labelpad=2, fontsize=7)
    overall_med = float(cells[metric].median())
    if metric == "clock_targets":
        headline = f"median {overall_med:.0f} clock targets"
    else:
        headline = f"median {overall_med:,.0f} clock-targeted synapses"
    ax.set_title(
        f"{spec['title']}\n{len(cells)} FAFB+MCNS cells; "
        f"{len(order)} types; {headline}",
        fontsize=9,
    )
    ax.grid(False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    handles, labels = ax.get_legend_handles_labels()
    med_handle = Line2D([0], [0], color="#222222", lw=lw,
                        label="median (vertical), cell IQR capped")
    ax.legend(handles + [med_handle], labels + [med_handle.get_label()],
              frameon=False, fontsize=5.5, loc="lower right")
    fig.subplots_adjust(left=0.34, right=0.98, bottom=0.11, top=0.83)
    base = FIGURES / spec["figure"]
    fig.savefig(base.with_suffix(".png"), dpi=300, transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    fig.savefig(base.with_suffix(".svg"), transparent=True,
                bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)
    return base


def write_readme(cells: pd.DataFrame, coverage_order: list[str],
                 synapse_order: list[str], summary: pd.DataFrame):
    cov = summary[(summary.metric == "clock_targets")
                  & (summary.scope == "pooled")].set_index("type")
    syn = summary[(summary.metric == "to_clock_synapses")
                  & (summary.scope == "pooled")].set_index("type")
    lines = [
        "# Per-cell coverage and clock-targeted synapses",
        "",
        "Distributions behind the 20-type coverage sort. Each point is one",
        "**strict bilateral cell** of the 300 lane, the same FAFB+MCNS",
        "population as `../figures/output_to_clock_share_bilateral_cells.*`.",
        "BANC is excluded because `17_output_share_by_cell_bilateral.csv`",
        "has no per-cell synapse field for BANC.",
        "",
        f"- **{len(cells)} cells** ({(cells.dataset == 'FAFB').sum()} FAFB +",
        f"  {(cells.dataset == 'MCNS').sum()} MCNS), 20 types; 4-35 cells per type.",
        "- Coverage is `12.clock_targets`: distinct clock neurons with at",
        "  least 3 synapses from that cell. It is not the type-level union",
        "  in `01_coverage_top20_bilateral_cells.csv`.",
        "- Synapses are `17.to_clock_synapses`: all synapses onto clock",
        "  neurons, including contacts below the >=3 target floor. This is",
        "  not total outgoing (`17.total_synapses`) and not the strict >=3",
        "  clock-target sum (`12.synapses_total`).",
        "",
        "## Figures",
        "",
        "| figure | x | type order |",
        "| --- | --- | --- |",
        "| `fig1_coverage_distribution_by_neuron` | distinct clock targets per cell | descending type median coverage |",
        "| `fig2_to_clock_synapses_distribution_by_neuron` | synapses onto clock neurons per cell | descending type median clock-targeted synapses |",
        "",
        "Both pages use the example page's grammar: FAFB triangles, MCNS",
        "circles, a 25-75% cell IQR whisker and a vertical type-median tick.",
        "The IQR is over the pooled FAFB+MCNS cells of the type; the points",
        "are vertically jittered within the type row.",
        "",
        "## Headline values",
        "",
        f"- Coverage: median **{cells.clock_targets.median():.0f}** clock targets",
        f"  (IQR {cells.clock_targets.quantile(.25):.0f}-{cells.clock_targets.quantile(.75):.0f}),",
        f"  range {cells.clock_targets.min()}-{cells.clock_targets.max()}.",
        f"- Clock-targeted synapses: median **{cells.to_clock_synapses.median():,.0f}**",
        f"  (IQR {cells.to_clock_synapses.quantile(.25):,.0f}-{cells.to_clock_synapses.quantile(.75):,.0f}),",
        f"  range {cells.to_clock_synapses.min():,}-{cells.to_clock_synapses.max():,}.",
        f"- FAFB median coverage/clock-targeted synapses: "
        f"{cells[cells.dataset == 'FAFB'].clock_targets.median():.0f} /"
        f" {cells[cells.dataset == 'FAFB'].to_clock_synapses.median():,.0f};",
        f"  MCNS: {cells[cells.dataset == 'MCNS'].clock_targets.median():.0f} /"
        f" {cells[cells.dataset == 'MCNS'].to_clock_synapses.median():,.0f}.",
        "",
        "## Per-type medians",
        "",
        "| coverage order | type | n | coverage median (IQR) | synapse order | clock-targeted median (IQR) |",
        "| ---: | --- | ---: | ---: | ---: | ---: |",
    ]
    for type_ in coverage_order:
        c = cov.loc[type_]
        s = syn.loc[type_]
        lines.append(
            f"| {int(c.coverage_order)} | {type_} | {int(c.n)} | "
            f"{c['median']:.0f} ({c.q1:.0f}-{c.q3:.0f}) | "
            f"{int(s.synapse_order)} | "
            f"{s['median']:,.0f} ({s.q1:,.0f}-{s.q3:,.0f}) |"
        )
    lines += [
        "",
        "The rows are in coverage-median order; the clock-targeted-synapse",
        "order is shown as its own column because the two rankings differ.",
        "",
        "## Files",
        "",
        "- `tables/01_per_cell_coverage_and_to_clock_synapses.csv` — 188 rows;",
        "  type, dataset, bodyId, coverage, clock-targeted synapses, total",
        "  outgoing synapses, to-clock share and both type orders.",
        "- `tables/02_distribution_summary.csv` — 120 rows; per type x",
        "  volume/pooled n, min, Q1, median, Q3, max and mean for both metrics.",
        "- `figures/` — the two PNG/SVG pairs above.",
        "",
        "Producer: `analysis/311_neuron_distributions.py`.",
        f"Record: `records/{RECORD.name}/`.",
        "",
    ]
    (OUT / "README.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    OUT_TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    cells = load_cells()
    per_type_counts(cells)
    coverage_order, synapse_order = add_orders(cells)
    summary = summarize(cells, coverage_order, synapse_order)

    per_cell = cells.sort_values(
        ["coverage_order", "dataset", "bodyId_pre"])[[
            "coverage_order", "synapse_order", "type", "dataset",
            "bodyId_pre", "pre_native", "pre_soma_side", "clock_targets",
            "clock_types_strict", "to_clock_synapses",
            "total_outgoing_synapses", "share",
        ]].rename(columns={"share": "to_clock_share"})
    per_cell_path = OUT_TABLES / "01_per_cell_coverage_and_to_clock_synapses.csv"
    per_cell.to_csv(per_cell_path, index=False)
    summary_path = OUT_TABLES / "02_distribution_summary.csv"
    summary.to_csv(summary_path, index=False)

    fig1 = plot_metric(cells, "clock_targets", coverage_order, summary)
    fig2 = plot_metric(
        cells, "to_clock_synapses", synapse_order, summary)
    write_readme(cells, coverage_order, synapse_order, summary)

    if len(per_cell) != 188 or per_cell.type.nunique() != 20:
        fail("per-cell table is not 188 rows / 20 types")
    if per_cell.duplicated(["dataset", "bodyId_pre"]).any():
        fail("per-cell table has duplicate cells")
    if summary.shape[0] != 120:
        fail("summary table is not 120 rows")
    if (cells.clock_targets < 0).any():
        fail("negative coverage")
    if not (cells.clock_targets.max() == 78
            and cells.clock_targets.min() == 2):
        fail("coverage range changed from 2-78")
    if not (cells.to_clock_synapses.max() == 846
            and cells.to_clock_synapses.min() == 13):
        fail("clock-targeted synapse range changed from 13-846")
    if not (cells.total_outgoing_synapses.max() == 19409
            and cells.total_outgoing_synapses.min() == 142):
        fail("total outgoing synapse range changed from 142-19,409")
    for path in (fig1, fig2):
        png = path.with_suffix(".png")
        svg = path.with_suffix(".svg")
        if png.stat().st_size < 20_000:
            fail(f"{png.name} is unexpectedly small")
        if svg.stat().st_size < 10_000:
            fail(f"{svg.name} is unexpectedly small")
        svg_text = svg.read_text(encoding="utf-8")
        if "Arial" not in svg_text:
            fail(f"{svg.name}: Arial text is not embedded as text")
        missing = [k for k in coverage_order if k not in svg_text]
        if missing:
            fail(f"{svg.name}: missing type labels {missing}")

    coverage_top = max(
        coverage_order,
        key=lambda k: cells[cells.type == k].clock_targets.median())
    coverage_bottom = min(
        coverage_order,
        key=lambda k: cells[cells.type == k].clock_targets.median())
    synapse_top = max(
        synapse_order,
        key=lambda k: cells[cells.type == k].to_clock_synapses.median())
    synapse_bottom = min(
        synapse_order,
        key=lambda k: cells[cells.type == k].to_clock_synapses.median())

    record_lines = [
        "# 2026-11-19 — per-cell coverage and clock-targeted synapses",
        "",
        "## Question",
        "",
        "For the 20 >300-synapse bilateral upstream types, how are clock",
        "coverage and the number of synapses onto clock neurons distributed",
        "over their single strict bilateral cells?",
        "",
        "## Run",
        "",
        "- Script: `analysis/311_neuron_distributions.py`",
        "- Inputs: `12_bilateral_cell_population.csv` for per-cell",
        "  `clock_targets`, and `17_output_share_by_cell_bilateral.csv`",
        "  for per-cell `to_clock_synapses`.",
        "- Outputs: `neuron_distributions/` tables, two figures, README",
        "  and manifest.",
        "",
        "## Main results",
        "",
        f"- Population: {len(cells)} FAFB+MCNS strict bilateral cells",
        f"  ({(cells.dataset == 'FAFB').sum()} FAFB + {(cells.dataset == 'MCNS').sum()} MCNS),",
        "  20 types, 4-35 cells per type.",
        f"- Coverage: median {cells.clock_targets.median():.0f} clock targets",
        f"  (IQR {cells.clock_targets.quantile(.25):.0f}-{cells.clock_targets.quantile(.75):.0f}),",
        f"  range {cells.clock_targets.min()}-{cells.clock_targets.max()}.",
        f"  Highest type median: {coverage_top}"
        f" ({cells[cells.type == coverage_top].clock_targets.median():.0f});",
        f"  lowest: {coverage_bottom}"
        f" ({cells[cells.type == coverage_bottom].clock_targets.median():.0f}).",
        f"- Clock-targeted synapses: median"
        f" {cells.to_clock_synapses.median():,.0f}"
        f" (IQR {cells.to_clock_synapses.quantile(.25):,.0f}-"
        f"{cells.to_clock_synapses.quantile(.75):,.0f}),"
        f" range {cells.to_clock_synapses.min():,}-"
        f"{cells.to_clock_synapses.max():,}.",
        f"  Highest type median: {synapse_top}"
        f" ({cells[cells.type == synapse_top].to_clock_synapses.median():,.0f});",
        f"  lowest: {synapse_bottom}"
        f" ({cells[cells.type == synapse_bottom].to_clock_synapses.median():,.0f}).",
        "",
        "Coverage and clock-targeted synapse count rank the types",
        "differently; each figure is sorted by its own type median. The",
        "per-cell table carries both orders. The largest single-cell count",
        "is 846 (MCNS aMe8); the largest total outgoing cell is a different",
        "cell (MCNS DNpe053, 19,409 outgoing but 602 clock-targeted).",
        "",
        "## Scope",
        "",
        "- One point = one strict bilateral cell, FAFB+MCNS only, matching",
        "  the example output-share page. BANC has no per-cell synapse",
        "  field in `17`, so it is not plotted.",
        "- Coverage is `12.clock_targets` (distinct clock neurons with >=3",
        "  synapses).",
        "- Synapses are `17.to_clock_synapses`: all synapses onto clock",
        "  neurons, including sub-3 contacts. This is not total outgoing",
        "  and not the strict >=3 clock-target sum `12.synapses_total`.",
        "",
        "## Gates",
        "",
        "- 188 cells, 92 FAFB + 96 MCNS, 20 types; per-type counts equal",
        "  `13_bilateral_cells_per_type`.",
        "- `clock_targets` equals L+R for every cell; no duplicate",
        "  dataset/bodyId; to-clock never exceeds total outgoing.",
        "- Coverage is 2-78 and clock-targeted synapses 13-846; both",
        "  figures stay inside their pinned axes (0-80 and 0-900).",
        "- Both figure SVGs contain their 20 type labels; both PNG/SVG",
        "  pairs pass the size gate.",
        "",
    ]
    (RECORD / "record.md").write_text(
        "\n".join(record_lines), encoding="utf-8")
    be.write_provenance(RECORD)

    manifest = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/311_neuron_distributions.py",
        "rule": "one point per strict bilateral cell; FAFB+MCNS; coverage = "
                "12.clock_targets; synapses = 17.to_clock_synapses",
        "inputs": [
            {"path": str(path.relative_to(ROOT)),
             "bytes": path.stat().st_size, "sha256": sha256(path)}
            for path in (POP, OUTSHARE, PER_TYPE)
        ],
        "outputs": {
            str(path.relative_to(ROOT)): {
                "bytes": path.stat().st_size, "sha256": sha256(path)}
            for path in (per_cell_path, summary_path,
                         fig1.with_suffix(".png"), fig1.with_suffix(".svg"),
                         fig2.with_suffix(".png"), fig2.with_suffix(".svg"),
                         OUT / "README.md")
        },
        "counts": {
            "cells": len(cells),
            "FAFB": int((cells.dataset == "FAFB").sum()),
            "MCNS": int((cells.dataset == "MCNS").sum()),
            "types": int(cells.type.nunique()),
            "cells_per_type_min": int(cells.groupby("type").size().min()),
            "cells_per_type_max": int(cells.groupby("type").size().max()),
        },
        "coverage": {
            "overall_median": float(cells.clock_targets.median()),
            "q1": float(cells.clock_targets.quantile(.25)),
            "q3": float(cells.clock_targets.quantile(.75)),
            "min": int(cells.clock_targets.min()),
            "max": int(cells.clock_targets.max()),
            "order_top_to_bottom": coverage_order,
        },
        "to_clock_synapses": {
            "overall_median": float(cells.to_clock_synapses.median()),
            "q1": float(cells.to_clock_synapses.quantile(.25)),
            "q3": float(cells.to_clock_synapses.quantile(.75)),
            "min": int(cells.to_clock_synapses.min()),
            "max": int(cells.to_clock_synapses.max()),
            "order_top_to_bottom": synapse_order,
        },
        "provenance": be.provenance(),
    }
    manifest_path = OUT / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (RECORD / "run_manifest_311.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    log(f"[311] cells={len(cells)} types={cells.type.nunique()} "
        f"F={int((cells.dataset == 'FAFB').sum())} "
        f"M={int((cells.dataset == 'MCNS').sum())}")
    log(f"[311] coverage median={cells.clock_targets.median():.1f} "
        f"range={cells.clock_targets.min()}-{cells.clock_targets.max()}")
    log(f"[311] total outgoing median="
        f"{cells.total_outgoing_synapses.median():.1f} "
        f"range={cells.total_outgoing_synapses.min()}-"
        f"{cells.total_outgoing_synapses.max()}")
    log(f"[311] clock-targeted median="
        f"{cells.to_clock_synapses.median():.1f} "
        f"range={cells.to_clock_synapses.min()}-"
        f"{cells.to_clock_synapses.max()}")
    log(f"[311] coverage order: {coverage_order}")
    log(f"[311] synapse order: {synapse_order}")
    log(f"[311] wrote {per_cell_path}")
    log(f"[311] wrote {summary_path}")
    log(f"[311] wrote {fig1.with_suffix('.png')} and .svg")
    log(f"[311] wrote {fig2.with_suffix('.png')} and .svg")
    log(f"[311] record: {RECORD}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
