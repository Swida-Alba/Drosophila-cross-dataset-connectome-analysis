"""The SWARM_BAR_PLOT_SPEC-styled plotter for `38`'s symmetry figure.

Style (the user's spec, overridden only in colour): Matplotlib bars with a visible opaque edge,
swarm = one jittered point per type with no edge line and alpha 0.6, axes-area sizing (the width/
height parameters size the AXES, not the canvas), top/right spines hidden, Arial,
`svg.fonttype='none'` so SVG text stays editable, exported to SVG + 300-dpi PNG. The caller picks
the colours: here the datasets' brain-mesh hues, so the figure reads against the deck.
"""
from __future__ import annotations

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np

mpl.rcParams["svg.fonttype"] = "none"
mpl.rcParams["pdf.fonttype"] = 42
plt.rcParams["font.family"] = "Arial"

PAGE_LABEL = {"page1": "page 1\n(claims)", "page2": "page 2\n(roster)",
              "page3": "page 3\n(validated)"}
VOLS = ("MCNS", "FAFB", "BANC")


def make_figure_with_axes_size(axes_width: float, axes_height: float,
                               left: float = 0.7, right: float = 0.4,
                               bottom: float = 0.7, top: float = 0.25):
    """The spec's sizing contract: width/height describe the axes area, not the canvas."""
    fig_width = left + axes_width + right
    fig_height = bottom + axes_height + top
    fig, ax = plt.subplots(figsize=(fig_width, fig_height))
    fig.subplots_adjust(left=left / fig_width, right=1 - right / fig_width,
                        bottom=bottom / fig_height, top=1 - top / fig_height)
    return fig, ax


def beeswarm_offsets(values: np.ndarray, y: np.ndarray, diameter: float) -> np.ndarray:
    """Greedy symmetric jitter: points that would overlap in y are pushed apart in x."""
    order = np.argsort(y)
    offsets = np.zeros(len(y))
    placed: list[tuple[float, float]] = []  # (y, x) already placed, in sorted order
    for i in order:
        yi = y[i]
        candidates = [0.0]
        for yj, xj in placed:
            if abs(yj - yi) < diameter:
                candidates.extend([xj + diameter, xj - diameter])
        best = min(candidates, key=lambda c: abs(c))
        while any(abs(yj - yi) < diameter and abs(xj - best) < diameter for yj, xj in placed):
            best += diameter
        offsets[i] = best
        placed.append((yi, best))
    return offsets


def stars(p: float) -> str:
    return "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else "ns"


def symmetry_figure(sym_frames: dict, colors: dict, axes_width: float = 6.4,
                    axes_height: float = 3.0, font_size: float = 8.0,
                    swarm_alpha: float = 0.6, bar_face: str = "#D9D9D9",
                    bar_edge: str = "#4D4D4D", bar_face_alpha: float = 1.0,
                    marker_size: float = 22.0, y_max: float = 1.0,
                    pairwise: dict | None = None):
    """Nine groups — 3 page bases x 3 datasets — bar = mean symmetry over the 21 types,
    errorbar = +/- 1 sd, one swarm point per type coloured by its dataset's brain-mesh hue.

    `pairwise` marks the post-hoc p values: {page: [(vol_a, vol_b, p_holm), ...]} — one bracket
    per comparison, stacked above each page cluster, labelled stars + exact p."""
    fig, ax = make_figure_with_axes_size(axes_width, axes_height)
    centers, xs, ticklabels = [], [], []
    x = 0.0
    for page in ("page1", "page2", "page3"):
        for vol in VOLS:
            df = sym_frames[vol]
            rows = df[df.page == page]
            vals = rows.symmetry.astype(float).to_numpy()
            mean, sd = float(vals.mean()), float(vals.std(ddof=0))
            centers.append((x, vol, page, mean, sd, len(vals)))
            xs.append(x)
            ticklabels.append(f"{vol}\n{PAGE_LABEL[page].splitlines()[0]}")
            x += 1.0
        x += 0.6  # the page clusters breathe
    centers_arr = np.array([c[0] for c in centers])
    means = np.array([c[3] for c in centers])
    sds = np.array([c[4] for c in centers])
    ax.bar(centers_arr, means, width=0.72, color=bar_face, alpha=bar_face_alpha,
           edgecolor=bar_edge, linewidth=1.0, zorder=1)
    ax.errorbar(centers_arr, means, yerr=sds, fmt="none", ecolor=bar_edge,
                elinewidth=1.0, capsize=3.0, zorder=2)
    for (cx, vol, page, mean, sd, n) in centers:
        df = sym_frames[vol]
        rows = df[df.page == page]
        vals = rows.symmetry.astype(float).to_numpy()
        jitter = beeswarm_offsets(vals, np.round(vals / 0.012).astype(float), 0.028)
        ax.scatter(cx + jitter, vals, s=marker_size, c=colors[vol], alpha=swarm_alpha,
                   edgecolors="none", linewidths=0, zorder=3)
    ax.set_xticks(centers_arr)
    ax.set_xticklabels([f"{c[1]}\n{PAGE_LABEL[c[2]]}" for c in centers], fontsize=font_size * 0.9)
    ax.set_ylabel("per-type symmetry  |L−R|/(L+R)", fontsize=font_size)
    ax.set_ylim(0, y_max)
    ax.tick_params(length=3, labelsize=font_size * 0.9)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    handles = [plt.Line2D([], [], marker="o", linestyle="none", markersize=6,
                          markerfacecolor=colors[v], markeredgecolor="none", alpha=swarm_alpha,
                          label=v) for v in VOLS]
    ax.legend(handles=handles, frameon=False, fontsize=font_size * 0.9, loc="upper left",
              ncols=3, columnspacing=1.0, handletextpad=0.2)

    # the post-hoc brackets: within each page cluster, one per compared pair, stacked by level
    bracket_top = y_max
    if pairwise:
        level_of = {frozenset((0, 1)): 0, frozenset((1, 2)): 0, frozenset((0, 2)): 1}
        for page, comps in pairwise.items():
            cluster = [c for c in centers if c[2] == page]
            if len(cluster) != 3:
                continue
            pos = {c[1]: (c[0], c[3] + c[4]) for c in cluster}  # vol -> (x, mean+sd)
            # the brackets must clear the DOTS, not just the errorbars: a swarm's top point can
            # sit far above mean+sd (that is the whole point of a swarm)
            dot_max = max(float(df.loc[(df.page == page) & (df.type == t), "symmetry"]
                                 .astype(float).max())
                          for t in set(df[df.page == page].type))
            base = max(max(h for _, h in pos.values()), dot_max)
            for (a, b, p_h) in comps:
                ia, ib = VOLS.index(a), VOLS.index(b)
                x1, x2 = sorted((pos[a][0], pos[b][0]))
                y = base + 0.045 + 0.085 * level_of[frozenset((ia, ib))]
                ax.plot([x1, x1, x2, x2], [y, y + 0.014, y + 0.014, y],
                        color=bar_edge, linewidth=0.9, zorder=4)
                p = float(p_h)
                label = f"p = {p:.3f}" if p >= 0.001 else "p < 0.001"
                ax.text((x1 + x2) / 2, y + 0.016, f"{stars(p)}  {label}",
                        ha="center", va="bottom", fontsize=font_size * 0.78, color=bar_edge,
                        zorder=4)
                bracket_top = max(bracket_top, y + 0.014 + 0.05)
    ax.set_ylim(0, bracket_top + 0.04)
    return fig, ax
