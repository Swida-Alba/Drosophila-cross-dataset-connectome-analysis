#!/usr/bin/env python
"""301 — schematic: synapse-count threshold vs connection-ratio threshold.

Question
    What is the conceptual difference between thresholding a connection by
    its absolute synapse count and by its share of the postsynaptic target's
    total input?

How
    A toy network, no data. Four inputs (A–D = 50, 30, 10, 5 synapses) feed
    one target X whose total input is 500 synapses (the four plus 405 other).
    The left cell applies t = 10; the right cell applies r = 5 %. With
    Σ = 500 the ratio cut is 25 synapses, so C (10 synapses, 2 %) passes t
    but fails r. Single target, single row — the simplified concept view.
    Canvas width is 2/3 of the original 8.6 in (height and font sizes kept);
    both threshold modes share one blue; the SVG is gated PPT-safe (real
    Arial text, no pattern/raster fills).

Outputs
    data/global_module_compartments/figures/
        fig0_threshold_schematic.{png,svg}
    records/2026-11-16_global-module-compartments/run_manifest_301.json
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

OUT = be.PROJECT / "data" / "global_module_compartments" / "figures"
RECORD = be.PROJECT / "records" / "2026-11-16_global-module-compartments"
MODE_COLOR = "#1F6FA8"
MODE_TINT = "#DDEBF7"
GREY = "#BDBDBD"
INK = "#333333"
PAPER = "#FFFFFF"
CELL = "#FBFBFB"
CELL_EDGE = "#E3E3E3"

INPUTS = [("A", 50), ("B", 30), ("C", 10), ("D", 5)]
X_TOTAL = 500
X_OTHER = X_TOTAL - sum(count for _, count in INPUTS)
T_THRESHOLD = 10
R_THRESHOLD = 0.05
FIG_W = 8.6 * 2 / 3
FIG_H = 3.2


def _style():
    mpl.rcParams.update({
        "font.family": "Arial", "font.size": 8,
        "svg.fonttype": "none", "pdf.fonttype": 42, "ps.fonttype": 42,
        "figure.facecolor": PAPER, "axes.facecolor": PAPER,
        "savefig.facecolor": PAPER,
    })


def _cell(fig, rect):
    ax = fig.add_axes(rect)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.add_patch(FancyBboxPatch(
        (0.006, 0.006), 0.988, 0.988,
        boxstyle="round,pad=0.006,rounding_size=0.025",
        facecolor=CELL, edgecolor=CELL_EDGE, lw=0.6, zorder=0))
    return ax


def _edge_xy(y0, x, target_x=0.81, target_y=0.50):
    return y0 + (target_y - y0) * (x - 0.15) / (target_x - 0.15)


def _kept(rule, threshold):
    if rule == "t":
        return [name for name, count in INPUTS if count >= threshold]
    return [name for name, count in INPUTS
            if count / X_TOTAL >= threshold - 1e-12]


def _draw_cell(ax, target, total, rule, threshold, other):
    color = MODE_COLOR
    ys = [0.80, 0.60, 0.40, 0.20]
    gate_x = 0.54
    ax.plot([gate_x, gate_x], [0.10, 0.90], color="#666666", lw=0.9,
            dashes=(2.6, 2.2), zorder=1)
    for (name, count), y0 in zip(INPUTS, ys):
        share = count / total
        selected = (count >= threshold) if rule == "t" else (
            share >= threshold - 1e-12)
        edge_color = color if selected else GREY
        label = str(count) if rule == "t" else f"{share:.0%}"
        gate_y = _edge_xy(y0, gate_x)
        if selected:
            ax.plot([0.15, 0.81], [y0, 0.50], color=edge_color, lw=1.7,
                    solid_capstyle="round", zorder=3)
            dot_end = 0.79
        else:
            ax.plot([0.15, gate_x], [y0, gate_y], color=edge_color, lw=1.2,
                    dashes=(2.2, 2.0), zorder=3)
            ax.scatter([gate_x], [gate_y], marker="x", s=18,
                       color="#7A7A7A", linewidths=1.0, zorder=5)
            dot_end = gate_x - 0.03
        n = count
        xs = [0.31] if n == 1 else list(np.linspace(0.175, dot_end, n))
        dot_y = [_edge_xy(y0, x) for x in xs]
        ax.scatter(xs, dot_y, s=6, color=edge_color, edgecolors="none",
                   zorder=4)
        lx = 0.235
        ly = _edge_xy(y0, lx) + 0.022
        ax.text(lx, ly, label, ha="left", va="bottom", fontsize=6.8,
                color=color if selected else "#7A7A7A",
                fontweight="bold" if selected else "normal",
                bbox=dict(facecolor=PAPER, edgecolor="none", pad=0.3,
                          alpha=0.92), zorder=6)
    # nodes
    ax.scatter([0.10] * 4, ys, s=190, facecolor=PAPER, edgecolor=INK,
               linewidths=0.8, zorder=7)
    for (name, _), y0 in zip(INPUTS, ys):
        ax.text(0.10, y0, name, ha="center", va="center", fontsize=7.4,
                fontweight="bold", color=INK, zorder=8)
    ax.scatter([0.86], [0.50], s=460, facecolor=PAPER, edgecolor=INK,
               linewidths=0.9, zorder=7)
    ax.text(0.86, 0.50, target, ha="center", va="center", fontsize=9.5,
            fontweight="bold", color=INK, zorder=8)
    ax.text(0.86, 0.36, f"Σ = {total}", ha="center", va="top",
            fontsize=6.8, color=INK, zorder=8)
    if other:
        ax.text(0.86, 0.285, f"{other} other", ha="center", va="top",
                fontsize=6.4, color="#7A7A7A", zorder=8)
    kept = _kept(rule, threshold)
    badge = "kept: " + (", ".join(kept) if kept else "none")
    ax.text(0.5, 0.055, badge, ha="center", va="center", fontsize=7.2,
            color=color, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.28", facecolor=MODE_TINT,
                      edgecolor="none"),
            zorder=8)
    gate_label = (f"t = {threshold}" if rule == "t"
                  else f"r = {threshold:.0%}")
    ax.text(gate_x, 0.94, gate_label, ha="center", va="center", fontsize=8.2,
            color=color, fontweight="bold",
            bbox=dict(facecolor=PAPER, edgecolor="none", pad=0.5),
            zorder=9)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    _style()
    kept_t = _kept("t", T_THRESHOLD)
    kept_r = _kept("r", R_THRESHOLD)
    print(f"[301] toy inputs {INPUTS}; X total {X_TOTAL} ({X_OTHER} other); "
          f"t={T_THRESHOLD} keeps {kept_t}; r={R_THRESHOLD:.0%} keeps {kept_r}")
    fig = plt.figure(figsize=(FIG_W, FIG_H))
    fig.text(0.012, 0.99,
             "Thresholding a connection: synapse count vs connection ratio",
             ha="left", va="top", fontsize=11.2, fontweight="bold",
             color=INK)

    # Column-header pills.
    for x in (0.11, 0.57):
        fig.patches.append(FancyBboxPatch(
            (x, 0.775), 0.42, 0.13, transform=fig.transFigure,
            boxstyle="round,pad=0.008,rounding_size=0.012",
            facecolor=MODE_TINT, edgecolor="none", zorder=0))
    fig.text(0.32, 0.895, "Synapse-count threshold", ha="center", va="top",
             fontsize=10.2, fontweight="bold", color=MODE_COLOR)
    fig.text(0.32, 0.848, f"keep if w ≥ t    ·    t = {T_THRESHOLD}",
             ha="center", va="top", fontsize=8.1, color=MODE_COLOR)
    fig.text(0.32, 0.762, "absolute — a fixed synapse count", ha="center",
             va="top", fontsize=7.2, color="#666666", style="italic")
    fig.text(0.78, 0.895, "Connection-ratio threshold", ha="center",
             va="top", fontsize=10.2, fontweight="bold", color=MODE_COLOR)
    fig.text(0.78, 0.848, f"keep if w / Σ ≥ r    ·    r = {R_THRESHOLD:.0%}",
             ha="center", va="top", fontsize=8.1, color=MODE_COLOR)
    fig.text(0.78, 0.762, "relative — a share of the target's total input",
             ha="center", va="top", fontsize=7.2, color="#666666",
             style="italic")
    fig.text(0.012, 0.715,
             "w = synapses in the connection  ·  Σ = target's total incoming "
             "synapses  ·  solid = kept  ·  dashed × = below threshold",
             ha="left", va="top", fontsize=6.9, color="#666666")

    cells = [
        (0.11, 0.155, 0.42, 0.52, "X", X_TOTAL, "t", T_THRESHOLD, X_OTHER),
        (0.57, 0.155, 0.42, 0.52, "X", X_TOTAL, "r", R_THRESHOLD, X_OTHER),
    ]
    for rect in cells:
        _draw_cell(_cell(fig, rect[:4]), *rect[4:])

    fig.patches.append(FancyBboxPatch(
        (0.012, 0.012), 0.976, 0.10, transform=fig.transFigure,
        boxstyle="round,pad=0.004,rounding_size=0.008",
        facecolor="#F3F3F3", edgecolor="none", zorder=0))
    fig.text(0.026, 0.098,
             f"t = {T_THRESHOLD} keeps {', '.join(kept_t)}; "
             f"r = {R_THRESHOLD:.0%} keeps {', '.join(kept_r)} — with "
             f"Σ = {X_TOTAL}, the ratio cut is {R_THRESHOLD * X_TOTAL:.0f} "
             f"synapses, so C (2 %) drops out.",
             ha="left", va="top", fontsize=8.0, color=INK)
    fig.text(0.026, 0.055,
             "The absolute cut is a fixed count; the ratio cut scales with "
             "the target's total input.",
             ha="left", va="top", fontsize=7.2, color="#666666")

    png = OUT / "fig0_threshold_schematic.png"
    svg = OUT / "fig0_threshold_schematic.svg"
    fig.savefig(png, dpi=300, bbox_inches="tight", pad_inches=0.03,
                transparent=False)
    fig.savefig(svg, bbox_inches="tight", pad_inches=0.03,
                transparent=False)
    plt.close(fig)
    svg_text = svg.read_text(errors="ignore")
    n_text = svg_text.count("<text")
    ppt_safe = {
        "real_text": n_text > 0,
        "arial": "font-family: 'Arial'" in svg_text,
        "no_pattern": "<pattern" not in svg_text,
        "no_url_fill": "fill: url(#" not in svg_text,
        "no_raster": "<image" not in svg_text,
        "no_mask_filter": not any(t in svg_text for t in
                                  ("<mask", "<filter", "<foreignObject")),
        "self_contained": 'xlink:href="http' not in svg_text,
    }
    if not all(ppt_safe.values()):
        raise SystemExit(f"[301] SVG not PPT-safe: {ppt_safe}")
    print(f"[301] PPT-safe {ppt_safe}; <text>={n_text}")
    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/301_threshold_schematic.py",
        "kind": "conceptual schematic; no data",
        "figsize_in": [round(FIG_W, 4), FIG_H],
        "toy_inputs": {name: count for name, count in INPUTS},
        "target": {"X": {"total": X_TOTAL, "other": X_OTHER}},
        "rules": {"t": {"threshold": T_THRESHOLD, "kept": kept_t},
                  "r": {"threshold": f"{R_THRESHOLD:.0%}", "kept": kept_r}},
        "outputs": [str(png), str(svg)],
    }
    (RECORD / "run_manifest_301.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print(f"[301] wrote {png.name} + {svg.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())