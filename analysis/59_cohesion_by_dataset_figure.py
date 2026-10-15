#!/usr/bin/env python
"""59 — draw the cohesion census, one figure per dataset.

Question
    `58` measured, for every settled clock type and every similarity
    definition, whether a type's own members score above its cross-type
    pairs. The tables answer it in 1,197 rows; this draws the same census so a
    reader can see WHERE a type fails — which metric, which volume, and at what
    actual similarity value.

Three panels, three encoding laws
    A — the census map. Rows = the 21 settled labels in the §0 order, columns =
        every cell that volume has a per-neuron matrix for (15 connectivity
        metric × direction, then one column per morphology method).
        **Lightness = AUC** (P(a within-type pair beats a between-type pair),
        chance 0.5); **hue = the similarity definition**. The channels are
        independent on purpose: the five connectivity metrics live on different
        scales (jaccard deltas ~0.1, rank_corr deltas reach 1.5) so no raw
        value can share one colour axis, while AUC is bounded and comparable —
        and a reader asking whether the blue cells sit above the green ones
        reads LIGHTNESS, which is literally one CIELAB L* series in every hue
        (the gate re-measures it). The ladder runs 0.5 → AUC_CAP and saturates
        above: the census is overwhelmingly at the ceiling (median AUC 0.995 in
        connectivity), so a linear 0.5-1.0 map would be one colour. The cap is
        on the key, in the panel title and in the manifest with the saturating
        count. Significance never rides on colour: hatch ``///`` = the rank test
        failed, ``...`` = the delta test failed, ``x`` = both failed (q > alpha
        after BH in its own family), heavy red frame = delta ≤ 0 — and every
        marked cell prints its own delta, so magnitude is in the figure too.
    S — the distributions, one axis per similarity definition (three for a
        volume, six for the cross lane, which share one axis scale because they
        are the same quantity). x = the settled label, y = **the similarity
        value on that metric's own scale**. For each label: the between-type
        pool as its exact quartile band, 5th-95th whisker and median tick, plus
        a seeded subsample swarm (that pool is 717-15,617 pairs, too many for
        one row, so the drawn size is printed on the panel and in the manifest);
        the within-type pool as a swarm of EVERY pair (up to 741 for a volume,
        1,443 for a cross cell), packed by `beeswarm_offsets` from
        `analysis/_symmetry_swarm.py`; and the two means as paired markers
        joined by a line, so the visible gap IS the delta. This panel exists
        because an AUC is a rank and a mean is one number: `58` measured 17-68 %
        exact zeros in the overlap family and `rank_corr` pinned near its floor,
        so the shape that produced the statistic is part of the result.
    K — the key. Every glyph is emitted as a proxy artist by the code that
        draws it, so the legend cannot drift from the marks; the three ramps,
        the expansion of every column code, the comparator definition (within =
        both endpoints this label, between = exactly one, outside = neither) and
        the test's own recipe sit in the same block.

Inputs
    `data/profiling_and_comparison/similarity_statistics/tables/similarity_per_cell_per_type.csv`
    (`58`). Each row names its own `source_matrix`, and the pair pools are read
    from THAT file — the figure draws the pairs the statistic tested, gated
    against the row's own means, medians and pair counts.
    `user_data/clock_neuron_palette.csv` through `04.load_palette()` for the
    row swatches. The ramp hues are the Okabe-Ito colour-blind-safe set, held
    at a measured distance from each other and from every mark colour.

Outputs
    `data/profiling_and_comparison/similarity_statistics/figures/{MCNS,FAFB,BANC,cross-dataset}.png`
        (+ `.svg`, editable text per the house `svg.fonttype='none'`)
    `data/profiling_and_comparison/similarity_statistics/figures/figure_manifest.json` —
        the input table digest, the L* ladder and hue table, the legend and
        abbreviation text as drawn, per-panel cell/point censuses, every axis's
        value range, and the gates
    `records/<date>_<producer>-cohesion-figures-<stamp>/{figure_manifest.json,
        provenance.json}` (the same JSON, filed as a record)

Gates — refuse rather than draw
    the table carries every (cell, type) it claims; the two-statistic columns
    are present (an older single-statistic table is refused); every `verdict`
    agrees with its own q pair and delta; an unknown failure statistic fails
    rather than drawing no mark; every `source_matrix` still exists; the
    recomputed within/between pools match the row's published means and medians
    (1e-9) and its pair counts exactly, so a swarm cannot be drawn from other
    pairs; every within pair is drawn and the between subsample is the published
    size; the three ramps share one L* ladder and are mutually distant, and
    distant from every mark colour; every swarm stays inside its column; every
    drawn glyph is documented in the key and every column code is expanded; one
    AUC ladder for all four figures; every PNG exists and is non-trivial.

Usage: python analysis/59_cohesion_by_dataset_figure.py [--stamp all685]
       [--alpha 0.05] [--dpi 300] [--between-swarm-n 150] [--seed 20261013]
       [--panel dataset|cross|all]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402


def _load(name, file):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).resolve().parent / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


p54 = _load("cmp54_for59", "54_connectivity_clock_comparison.py")
p58 = _load("stats58_for59", "58_intra_vs_inter_type_similarity.py")
p04 = _load("export04_for59", "04_export_clock_profiles.py")
swarm = _load("swarm_for59", "_symmetry_swarm.py")

STATS_HOME = be.PROJECT / "data" / "profiling_and_comparison" / "similarity_statistics"
TABLE = STATS_HOME / "tables" / "similarity_per_cell_per_type.csv"
LABELS = p58.LABELS
VOL = {"male-cns:v1.0": "MCNS", "flywire_FAFB_v783": "FAFB", "banc_v888": "BANC"}
CONN_COLUMNS = [(m, d) for m in p58.METRICS for d in p58.DIRECTIONS]
mpl.rcParams["svg.fonttype"] = "none"
mpl.rcParams["pdf.fonttype"] = 42
plt.rcParams["font.family"] = "Arial"

#: the census is overwhelmingly AUC >= 0.9, so a linear 0.5-1.0 map paints every
#: cell the top colour. The ladder runs 0.5 (chance) to AUC_CAP and saturates
#: above it; the marks, not the colour, carry the significance.
AUC_CAP = 0.85
METRIC_CODE = {"cosine": "COS", "jaccard": "JAC", "rank_corr": "RC",
               "rank_corr_union": "RCU", "weighted_jaccard": "WJAC",
               "vector_v2": "VEC", "nblast": "NB"}
DIRECTION_CODE = {"upstream": "U", "downstream": "D", "overall": "O",
                  "intra": "I", "cross": "X"}

#: hue = the similarity definition: Okabe-Ito (the colour-blind-safe set this
#: repo already leans on), at a measured distance from each other and from the
#: achromatic marks.
RAMP_HUES = {"connectivity": "#0072b2", "vector_v2": "#009e73",
             "nblast": "#e69f00", "morphology_cross": "#cc79a7"}
L_TOP, L_BOTTOM = 94.0, 41.0        # CIELAB L* at chance and at the cap
N_RAMP = 256
MARK_GREY = "#3f3f3f"
MARK_RED = "#b30000"
MARK_STYLE = {"both": (MARK_GREY, 1.0, "x"),       # both statistics failed
              "auc": (MARK_GREY, 1.0, "///"),      # only the rank test failed
              "delta": (MARK_GREY, 1.0, "..."),    # only the delta test failed
              "heavy": (MARK_RED, 1.8, "")}        # within not above between
MARK_MEANING = {"///": "the scale-free rank test failed (q_auc > alpha)",
                "...": "the delta test failed (q_delta > alpha)",
                "x": "both statistics failed",
                "frame": "delta <= 0 — the type's own members are no closer "
                         "than its cross-type pairs"}
KIND_LABEL = {"connectivity": "connectivity", "vector_v2": "morphology vector_v2",
              "nblast": "morphology NBLAST",
              "morphology_cross": "cross-dataset morphology vector_v2"}


def fail(msg):
    raise SystemExit(f"[GATE FAIL] {msg}")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ---------------------------------------------------------------- colour ramps
def srgb_to_lab(hex_s: str) -> tuple[float, float, float]:
    """8-bit sRGB -> CIELAB (D65), so a ramp is built at constant hue and
    chroma and varying, measurable lightness."""
    r, g, b = (int(hex_s[i:i + 2], 16) / 255 for i in (1, 3, 5))
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
           for c in (r, g, b)]
    X, Y, Z = (sum(m * v for m, v in zip(row, lin)) for row in
               ((0.4124564, 0.3575761, 0.1804375),
                (0.2126729, 0.7151522, 0.0721750),
                (0.0193339, 0.1191920, 0.9503041)))
    f = [t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
         for t in (X / 0.95047, Y, Z / 1.08883)]
    return 116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])


def lab_to_srgb(L: float, a: float, bb: float) -> str:
    fy = (L + 16) / 116
    fx, fz = a / 500 + fy, fy - bb / 200
    cub = [t ** 3 for t in (fx, fy, fz)]
    inv = [t if t > 0.008856 else (t - 16 / 116) / 7.787 for t in cub]
    X, Y, Z = 0.95047 * inv[0], inv[1], 1.08883 * inv[2]
    rgb = (sum(m * v for m, v in zip(row, (X, Y, Z))) for row in
           ((3.2404542, -1.5371385, -0.4985314),
            (-0.9692660, 1.8760108, 0.0415560),
            (0.0556434, -0.2040259, 1.0572252)))
    out = []
    for c in rgb:
        c = min(1.0, max(0.0, c))
        c = 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
        out.append(int(round(min(1.0, max(0.0, c)) * 255)))
    return "#{:02x}{:02x}{:02x}".format(*out)


def ladder(n: int = N_RAMP) -> np.ndarray:
    """The shared lightness series: AUC 0.5 … cap as L* L_TOP … L_BOTTOM.
    One array serves every hue, which is what makes the hues comparable."""
    return np.linspace(L_TOP, L_BOTTOM, n)


def build_ramps() -> dict:
    """{kind: (colormap, L* series, chroma)} — lightness from `ladder()`, hue
    and chroma from `RAMP_HUES`, chroma thinned toward the pale end so a
    near-chance cell does not fight the page."""
    Ls = ladder()
    ramps = {}
    for kind, hex_s in RAMP_HUES.items():
        _, a0, b0 = srgb_to_lab(hex_s)
        chroma = min(46.0, float(np.hypot(a0, b0)))
        ang = float(np.arctan2(b0, a0))
        # 1.0 at the dark end, 0.4 at chance: hue stays identifiable everywhere
        scale = 0.4 + 0.6 * (L_TOP - Ls) / (L_TOP - L_BOTTOM)
        cols = [lab_to_srgb(L, chroma * s * np.cos(ang),
                            chroma * s * np.sin(ang))
                for L, s in zip(Ls, scale)]
        ramps[kind] = (ListedColormap(cols, name=f"cohesion-{kind}"), Ls, chroma)
    return ramps


def rgb_of(hex_s: str) -> np.ndarray:
    return np.array([int(hex_s[i:i + 2], 16) for i in (1, 3, 5)], float) / 255


def colour_distance(a: str, b: str) -> float:
    return float(np.linalg.norm(rgb_of(a) - rgb_of(b)))


# ------------------------------------------------------------------ the inputs
def load_table(alpha: float) -> pd.DataFrame:
    if not TABLE.is_file():
        fail(f"{TABLE} is missing — run analysis/58 first")
    df = pd.read_csv(TABLE)
    need = {"lane", "dataset", "metric", "direction", "settled_label",
            "within_mean", "between_mean", "within_median", "between_median",
            "delta", "pairs_within", "pairs_between", "auc_within_gt_between",
            "q_bh_within_family", "verdict", "cohesive_after_bh",
            "source_matrix"}
    if missing := need - set(df.columns):
        fail(f"{TABLE.name} lacks columns {sorted(missing)}")
    for col in ("q_bh_auc", "auc_vs_whole_matrix", "failed_statistic",
                "z_delta_in_null_sd", "prevalence_within",
                "prevalence_between"):
        if col not in df.columns:
            fail(f"{TABLE.name} lacks column {col!r} — the figure would be "
                 "drawing an older, single-statistic census")
    if sorted(set(df["settled_label"])) != sorted(LABELS):
        fail("the table's label set is not the 21 clock types")
    for key, grp in df.groupby(["lane", "dataset", "metric", "direction"]):
        if len(grp) != len(LABELS):
            fail(f"cell {key} holds {len(grp)} types, expected {len(LABELS)}")
        for f in grp["source_matrix"].unique():
            if not (be.PROJECT / f).is_file():
                fail(f"cell {key} cites source_matrix {f}, which is gone — the "
                     "swarms read the matrix the row was computed on, so a "
                     "missing file means a stale table")
    expect = ((df["q_bh_within_family"] <= alpha) & (df["q_bh_auc"] <= alpha)
              & (df["delta"] > 0))
    wrong = df[expect != df["cohesive_after_bh"]]
    if len(wrong):
        fail(f"{len(wrong)} rows carry a verdict that contradicts their own q "
             f"pair and delta (e.g. {wrong.iloc[0]['settled_label']})")
    if len(bad := df[(df["verdict"] != "cohesive")
                     & (df["failed_statistic"].isna())]):
        fail(f"{len(bad)} failing rows name no failed statistic")
    if extra := set(df["verdict"]) - {"cohesive", "not-significant",
                                      "intra-not-above-inter"}:
        fail(f"unknown verdict values {sorted(extra)}")
    return df


_FRAMES: dict[Path, pd.DataFrame] = {}


def read_frame(src: Path, square: bool) -> pd.DataFrame:
    if src not in _FRAMES:
        _FRAMES[src] = (p58.read_matrix(src) if square
                        else p58.read_rect_matrix(src))
    return _FRAMES[src]


def pool_for(row: pd.Series, members: dict) -> dict:
    """The ACTUAL within/between pair values behind one table row, read from
    the matrix that row names."""
    src = be.PROJECT / row["source_matrix"]
    label = row["settled_label"]
    if row["lane"] == "morphology_cross":
        ds_src, ds_tgt = row["dataset"].split("->")
        frame = read_frame(src, square=False)
        A = frame.to_numpy(float)
        lab_src = {int(b): l for l, bs in members[ds_src].items() for b in bs}
        lab_tgt = {int(b): l for l, bs in members[ds_tgt].items() for b in bs}
        sel_r = np.array([lab_src[p54.bodyid_of(i)] == label
                          for i in frame.index])
        sel_c = np.array([lab_tgt[p54.bodyid_of(i)] == label
                          for i in frame.columns])
        w = A[np.ix_(sel_r, sel_c)].ravel()
        b = np.concatenate([A[np.ix_(sel_r, ~sel_c)].ravel(),
                           A[np.ix_(~sel_r, sel_c)].ravel()])
    else:
        frame = read_frame(src, square=True)
        A = frame.to_numpy(float)
        lab = {int(b_): l for l, bs in members[row["dataset"]].items()
               for b_ in bs}
        inv = np.array([LABELS.index(lab[p54.bodyid_of(i)])
                        for i in frame.index])
        r, c = np.triu_indices(A.shape[0], 1)
        v = A[r, c]
        i = LABELS.index(label)
        at_r, at_c = inv[r] == i, inv[c] == i
        w = v[at_r & at_c]
        b = v[at_r ^ at_c]
    return {"within": w, "between": b, "src": src}


def gate_pool(row, pool, swarm_n: int, seed: int, tally: dict):
    """Recompute and compare: a figure row that disagrees with the table is a
    figure drawn over the wrong pairs."""
    for name, vals, n_col, m_col, md_col in (
            ("within", pool["within"], "pairs_within", "within_mean",
             "within_median"),
            ("between", pool["between"], "pairs_between", "between_mean",
             "between_median")):
        if len(vals) != int(row[n_col]):
            fail(f"{row['settled_label']} @ {row['source_matrix']}: {len(vals)} "
                 f"{name} pairs in the matrix, the table publishes "
                 f"{int(row[n_col])}")
        for got, col, tol in ((float(vals.mean()), m_col, 1e-9),
                              (float(np.median(vals)), md_col, 1e-9)):
            if abs(got - float(row[col])) > tol:
                fail(f"{row['settled_label']} @ {row['source_matrix']}: the "
                     f"{name} {col.split('_')[-1]} recomputed from the matrix "
                     f"is {got:.12g}, the table publishes {float(row[col]):.12g}")
    tally["within_pairs"] += int(len(pool["within"]))
    tally["between_pairs"] += int(len(pool["between"]))
    tally["between_drawn"] += int(min(len(pool["between"]), swarm_n))
    tally["cells"] += 1


def subsample(values: np.ndarray, n: int, key: str, base_seed: int):
    """A deterministic subsample of a pool too large to swarm whole."""
    if len(values) <= n:
        return values
    h = int(hashlib.sha256(f"{base_seed}|{key}".encode()).hexdigest()[:12], 16)
    idx = np.random.default_rng(h).choice(len(values), size=n, replace=False)
    return np.sort(values[idx])


def _fan_reach(values: np.ndarray, dvalue: float) -> int:
    """How many pairs land inside one marker-height window at the densest
    point — the quantity that decides whether a beeswarm can fit at all. Exact
    on the sorted array, and O(n log n) where the packer itself is O(n²)."""
    if not len(values):
        return 0
    v = np.sort(values)
    j = np.searchsorted(v, v + dvalue, side="right")
    return int((j - np.arange(len(v))).max())


def _jitter(n: int, key: str, base_seed: int, amp: float) -> np.ndarray:
    """Seeded uniform offsets (category units) for a pool too dense to fan."""
    h = int(hashlib.sha256(f"{base_seed}|J|{key}".encode()).hexdigest()[:12], 16)
    return np.random.default_rng(h).uniform(-amp, amp, size=n)


def delta_text_colour(frac: float) -> str:
    """The delta rides inside its own cell, so it must read against that cell's
    lightness: dark ink on the pale near-chance cells, pale ink on the saturated
    ones (the census is mostly saturated, so a fixed dark ink disappears)."""
    return "#1a1a1a" if frac < 0.55 else "#f7f7f7"


def marks_of(row) -> str:
    """The mark one cell carries, named exactly as the key describes it."""
    if row["delta"] <= 0:
        return "heavy"
    if row["cohesive_after_bh"]:
        return ""
    if (stat := row["failed_statistic"]) not in MARK_STYLE:
        fail(f"cell {row['settled_label']} fails on {stat!r}, which the figure "
             "has no glyph for — add it to MARK_STYLE and MARK_MEANING together")
    return stat


# ------------------------------------------------------------------- panel A
def draw_census(ax, sub, columns, ramps, colors, used_marks, used_codes):
    auc = np.full((len(LABELS), len(columns)), np.nan)
    delta = np.full_like(auc, np.nan)
    marks = np.full(auc.shape, "", dtype=object)
    kinds = []
    for j, (lane, metric, direction) in enumerate(columns):
        grp = sub[(sub["lane"] == lane) & (sub["metric"] == metric)
                  & (sub["direction"] == direction)].set_index("settled_label")
        if metric not in METRIC_CODE or direction not in DIRECTION_CODE:
            fail(f"column {lane}/{metric}/{direction} has no code to expand")
        kinds.append("connectivity" if lane == "connectivity" else metric)
        for i, label in enumerate(LABELS):
            r = grp.loc[label]
            auc[i, j] = r["auc_within_gt_between"]
            delta[i, j] = r["delta"]
            marks[i, j] = marks_of(r)
    if not np.isfinite(auc).all():
        fail("a cell has no AUC to colour")
    img = np.empty(auc.shape + (3,))
    frac = np.clip((auc - 0.5) / (AUC_CAP - 0.5), 0, 1)
    for j, kind in enumerate(kinds):
        img[:, j] = ramps[kind][0](frac[:, j])[:, :3]      # RGBA -> RGB
    ax.imshow(img, aspect="auto")
    for i in range(auc.shape[0]):
        for j in range(auc.shape[1]):
            if (m := marks[i, j]) == "":
                continue
            edge, lw, hatch = MARK_STYLE[m]
            ax.add_patch(Rectangle((j - .5, i - .5), 1, 1, fill=False,
                                   edgecolor=edge, lw=lw, hatch=hatch))
            used_marks.add(m)
            pale = frac[i, j] < 0.55
            ax.text(j, i, f"{delta[i, j]:+.2f}", ha="center", va="center",
                    fontsize=4.5,
                    color=("#b30000" if pale else "#ff9d9d") if m == "heavy"
                    else delta_text_colour(frac[i, j]),
                    zorder=6)
    for j, (lane, metric, direction) in enumerate(columns):
        code = f"{METRIC_CODE[metric]}{DIRECTION_CODE[direction]}"
        used_codes.add(code)
        ax.text(j, -0.055, code, transform=ax.get_xaxis_transform(),
                ha="center", va="top", fontsize=6.2, color="#1a1a1a",
                rotation=90, zorder=5)
    groups, t = [], ax.get_xaxis_transform()
    for j, kind in enumerate(kinds):
        if groups and groups[-1][0] == kind:
            groups[-1][2] = j
        else:
            groups.append([kind, j, j])
    for kind, j0, j1 in groups:
        ax.add_patch(Rectangle((j0 - .5, 1.005), j1 - j0 + 1, 0.030,
                               transform=t, facecolor=RAMP_HUES[kind],
                               edgecolor="none", clip_on=False))
        for s in (j0 - .5, j1 + .5):
            ax.plot([s, s], [-0.012, 0.012], transform=t, color=RAMP_HUES[kind],
                    lw=0.9, clip_on=False, zorder=5)
    ax.set_xticks(np.arange(len(columns)))
    ax.set_xticklabels([])
    ax.set_yticks(np.arange(len(LABELS)))
    ax.set_yticklabels([])
    ax.set_ylim(len(LABELS) - .5, -.5)
    ax.set_xlim(-.5, len(columns) - .5)
    hue_t = ax.get_yaxis_transform()
    for i, label in enumerate(LABELS):
        ax.add_patch(Rectangle((-0.018, i - 0.30), 0.009, 0.60, transform=hue_t,
                               color=colors[label], clip_on=False, lw=0))
        ax.text(-0.024, i, label, transform=hue_t, ha="right", va="center",
                fontsize=6.8, color="#222222")
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_color("#bbbbbb")
    return {"rows": int(auc.shape[0]), "columns": int(auc.shape[1]),
            "marked": int((marks != "").sum()),
            "hue_groups": [[k, int(a), int(b)] for k, a, b in groups]}


# ---------------------------------------------------------------- the AUC key
def draw_auc_key(ax, ramps, kinds_present):
    """One lightness ladder, drawn once per hue present in the figure — the
    reader sees that hue is identity and lightness is the number. Rows follow
    the map's own left-to-right order, so the key reads as a legend for the
    columns and not as an alphabetical list."""
    ax.set_axis_off()
    Ls = ladder(96)
    frac = (Ls - L_TOP) / (L_BOTTOM - L_TOP)
    for k, kind in enumerate(kinds_present):
        row = ramps[kind][0](np.clip(frac, 0, 1))
        for x, c in enumerate(row):
            ax.add_patch(Rectangle((x, k), 1, 0.72, facecolor=c,
                                   edgecolor="none"))
        ax.text(-2, k + 0.36, KIND_LABEL[kind], ha="right", va="center",
                fontsize=5.6, color="#222222")
    pos = [(t - 0.5) / (AUC_CAP - 0.5) * (len(Ls) - 1)
           for t in (0.5, 0.6, 0.7, 0.8, AUC_CAP)]
    ax.set_xlim(-22, len(Ls) - 0.5)
    ax.set_ylim(len(kinds_present) - 0.2, -0.9)
    ax.set_xticks(pos)
    ax.set_xticklabels(["0.50", "0.60", "0.70", "0.80", f"≥{AUC_CAP}"],
                       fontsize=5.6)
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=2, pad=1)
    ax.set_xlabel("AUC that a within-type pair outscores a between-type pair "
                  "(lightness; 0.5 = chance; hue = the similarity definition)",
                  fontsize=5.8, labelpad=1)


# --------------------------------------------------------- panels S (the swarms)
def draw_swarms(ax, rows, pools, hue, ylab, show_labels, colors, cfg, tally,
                used_glyphs, ylim=None):
    """One similarity definition: every within pair swarmed, the between pool as
    quartiles + whisker + a seeded subsample, the two means joined."""
    if ylim is None:
        lo = min(float(np.concatenate([p["within"], p["between"]]).min())
                 for p in pools)
        hi = max(float(np.concatenate([p["within"], p["between"]]).max())
                 for p in pools)
        pad = 0.05 * (hi - lo or 1.0)
        ylim = (lo - pad, hi + pad)
    ax.set_ylim(*ylim)
    span = ylim[1] - ylim[0]
    ax.set_xlim(-0.6, len(rows) - 0.4)
    if ylim[0] < 0 < ylim[1]:
        ax.axhline(0, color="#9a9a9a", lw=0.6, zorder=1)
    fig = ax.figure
    h_in = ax.get_position().height * fig.get_figheight()
    col_in = ax.get_position().width * fig.get_figwidth() / len(rows)
    pts_in = np.sqrt(cfg["marker"]) / 72.0
    # the packer takes ONE diameter, but here the two axes differ: proximity is
    # measured on the value axis while the offsets are placed on the category
    # axis, so the raw offsets are rescaled by the ratio of the two unit sizes
    dvalue = pts_in / h_in * span * cfg["packing"]
    ratio = (pts_in / col_in) / dvalue
    # a tie-heavy pool (jaccard puts 11 % of a between pool on the value 0, and
    # one male-CNS label holds 741 within pairs) cannot fan out inside one
    # column: the dots would need more area than the column has. So the panel
    # picks ONE mode for all its labels — a true beeswarm when it fits, a seeded
    # jittered strip when it does not — and the mode is printed on the panel and
    # published in the manifest, because "every pair is drawn" means something
    # different in each: in jitter mode equal values coincide on purpose.
    half = col_in / 2
    plans, kmax = [], 0
    for row, pool in zip(rows, pools):
        w, b = pool["within"], pool["between"]
        bs = subsample(b, cfg["swarm_n"],
                       f"{row['source_matrix']}|{row['settled_label']}",
                       cfg["seed"])
        k = max(_fan_reach(w, dvalue), _fan_reach(bs, dvalue * 0.8))
        kmax = max(kmax, k)
        plans.append((row, w, b, bs, k))
    # the densest column decides the mode for the whole panel, so one panel
    # never mixes a fan-out with a jittered strip
    need_in = pts_in * kmax / 2 + pts_in / 2
    mode = "beeswarm" if need_in <= half * 0.94 else "jitter"
    drawn = []
    for row, w, b, bs, _ in plans:
        key = f"{row['source_matrix']}|{row['settled_label']}"
        if mode == "beeswarm":
            off_w = swarm.beeswarm_offsets(w, w, dvalue) * ratio
            off_b = swarm.beeswarm_offsets(bs, bs, dvalue * 0.8) * ratio
        else:
            off_w = _jitter(len(w), key + "|w", cfg["seed"], half * 0.86 / col_in)
            off_b = _jitter(len(bs), key + "|b", cfg["seed"], half * 0.72 / col_in)
        drawn.append((row, w, b, bs, off_w, off_b))
    plans = drawn
    edge = need_in if mode == "beeswarm" else half * 0.86 + pts_in / 2
    for i, (row, w, b, bs, off_w, off_b) in enumerate(plans):
        q1, med, q3 = np.percentile(b, [25, 50, 75])
        p05, p95 = np.percentile(b, [5, 95])
        ax.add_patch(Rectangle((i - 0.30, q1), 0.60, max(q3 - q1, span * 1e-4),
                               facecolor=hue, alpha=0.17, edgecolor="none",
                               zorder=2))
        ax.plot([i - 0.30, i + 0.30], [med, med], color=hue, lw=1.0,
                alpha=0.8, zorder=3)
        ax.plot([i, i], [p05, p95], color=hue, lw=0.5, alpha=0.55, zorder=2)
        # the within pool gets its own narrow band too: with a jittered strip a
        # reader needs the quartiles to see the mass, not just the points
        wq1, wmed, wq3 = np.percentile(w, [25, 50, 75])
        ax.add_patch(Rectangle((i - 0.19, wq1), 0.38,
                               max(wq3 - wq1, span * 1e-4), facecolor=hue,
                               alpha=0.30, edgecolor="none", zorder=3))
        ax.plot([i - 0.19, i + 0.19], [wmed, wmed], color="#111111", lw=1.0,
                alpha=0.85, zorder=4)
        ax.scatter(i + off_b, bs, s=cfg["marker"] * 0.55, color=hue,
                   alpha=0.32, linewidths=0, zorder=3)
        ax.scatter(i + off_w, w, s=cfg["marker"], color=hue,
                   alpha=0.9, linewidths=0, zorder=4)
        ax.plot([i, i], [row["between_mean"], row["within_mean"]],
                color="#111111", lw=0.9, zorder=5)
        ax.plot([i], [row["between_mean"]], marker="o", ms=3.0, mfc="white",
                mec="#222222", mew=0.8, zorder=6)
        ax.plot([i], [row["within_mean"]], marker="o", ms=4.2, color="#111111",
                zorder=6)
        if (m := marks_of(row)) != "":
            used_glyphs.add("heavy" if m == "heavy" else "ring")
            ax.plot([i], [row["within_mean"]], marker="o", ms=9.0, mfc="none",
                    mec=MARK_STYLE["heavy"][0] if m == "heavy" else MARK_GREY,
                    mew=1.7 if m == "heavy" else 0.9, zorder=7)
    ax.set_xticks(np.arange(len(rows)))
    ax.set_xticklabels([r["settled_label"] for r in rows] if show_labels
                       else [""] * len(rows), rotation=90, fontsize=5.4)
    if show_labels:
        t = ax.get_xaxis_transform()
        for i, r in enumerate(rows):
            ax.add_patch(Rectangle((i - 0.045, -0.075), 0.09, 0.055,
                                   transform=t, color=colors[r["settled_label"]],
                                   clip_on=False, lw=0))
    ax.set_ylabel(ylab, fontsize=6.2)
    ax.grid(axis="y", color="#e8e8e8", lw=0.5)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="both", labelsize=6.0, length=2)
    per_label = [len(p["between"]) for p in pools]
    return {"ylim": [round(ylim[0], 4), round(ylim[1], 4)],
            "swarm_mode": mode,
            "densest_column_pairs": int(kmax),
            "fan_width_needed_in": round(need_in, 4),
            "swarm_edge_in": round(edge, 4),
            "column_half_width_in": round(half, 4),
            "within_points": int(sum(len(p["within"]) for p in pools)),
            "within_max_per_label": int(max(len(p["within"]) for p in pools)),
            "between_points": int(sum(min(len(p["between"]), cfg["swarm_n"])
                                      for p in pools)),
            "between_pairs_total": int(sum(per_label)),
            "between_per_label": [int(min(per_label)), int(max(per_label))]}


# --------------------------------------------------------------------- the key
def glyph_legend(ax, used_glyphs):
    """Every glyph the panels drew, emitted from the constants they used, so
    the key cannot drift from the marks. Short labels: the long form of each
    meaning is in MARK_MEANING and reaches the manifest."""
    ax.axis("off")
    h = [Line2D([], [], marker="o", ms=4.2, color="#111111", ls="none",
                label="within-type mean"),
         Line2D([], [], marker="o", ms=3.0, mfc="white", mec="#222222", mew=0.8,
                ls="none", label="between-type mean (the comparator)"),
         Line2D([], [], color="#111111", lw=0.9, label="the delta = that gap"),
         Line2D([], [], marker="o", ms=1.6, color="#7a7a7a", alpha=0.9, ls="none",
                label="one within-type pair (all drawn)"),
         Patch(facecolor="#7a7a7a", alpha=0.30, edgecolor="none",
               label="within IQR band · median line"),
         Line2D([], [], marker="o", ms=1.3, color="#7a7a7a", alpha=0.35, ls="none",
                label="between pairs: seeded subsample"),
         Patch(facecolor="#7a7a7a", alpha=0.17, edgecolor="none",
               label="between IQR band · median · 5-95 pct"),
         Patch(facecolor="#eaeaea", edgecolor="#bbbbbb", lw=0.8,
               label="map cell: lightness = AUC, hue = definition")]
    for name in ("///", "...", "x"):
        h.append(Patch(facecolor="none", hatch=name, edgecolor=MARK_GREY, lw=0.9,
                       label=f"hatch {name}  {MARK_MEANING[name]}"))
    if "heavy" in used_glyphs:
        h.append(Patch(facecolor="none", hatch="", edgecolor=MARK_RED, lw=1.8,
                       label=f"red frame  {MARK_MEANING['frame']}"))
    if "ring" in used_glyphs:
        h.append(Line2D([], [], marker="o", ms=9.0, mfc="none", mec=MARK_GREY,
                        mew=0.9, ls="none",
                        label="open ring: not cohesive after BH"))
    ax.legend(handles=h, loc="upper left", fontsize=5.35, ncol=1, frameon=False,
              handlelength=1.0, handletextpad=0.35, labelspacing=0.30,
              borderaxespad=0.0)
    return [x.get_label() for x in h]


ABBREV_LINES = [
    ("column codes", "COS cosine · JAC jaccard · RC rank_corr · RCU "
                     "rank_corr_union · WJAC weighted_jaccard, each × U "
                     "upstream / D downstream / O overall; VEC vector_v2 · "
                     "NB nblast, both × I intra; the six cross panels are "
                     "× X cross"),
    ("what is compared", "within = both endpoints carry this label; between = "
                         "exactly one does; outside = neither (the comparator "
                         "of `58`'s swap table — never drawn here)"),
    ("the test", "label permutation with the 21 block sizes held fixed, "
                 "20,000 draws, a seeded stream per cell; Benjamini-Hochberg "
                 "inside the declared family = the 21 types of one cell; a "
                 "cell is cohesive only when BOTH its delta test and its rank "
                 "test clear q ≤ alpha"),
    ("why AUC and lightness", "P(a within-type pair outscores a between-type "
                              "pair): bounded, so five metrics and two shape "
                              "spaces share one axis; the map saturates at the "
                              "cap because most cells sit above it — read the "
                              "marks for the verdict, the swarm panels for the "
                              "values"),
]


def abbrev_block(ax, lines_used, extra):
    ax.axis("off")
    y = 1.0
    for k, v in lines_used:
        ax.text(0.0, y, k, fontsize=5.7, va="top", ha="left", color="#1a1a1a",
                fontweight="bold")
        ax.text(0.115, y, v, fontsize=5.7, va="top", ha="left", color="#333333")
        y -= 0.245
    ax.text(0.115, y + 0.02, extra, fontsize=5.7, va="top", ha="left",
            color="#333333")


# ------------------------------------------------------------------- assembly
def cells_for_volume(sub):
    columns = [("connectivity", m, d) for (m, d) in CONN_COLUMNS
               if len(sub[(sub["lane"] == "connectivity")
                          & (sub["metric"] == m)
                          & (sub["direction"] == d)])]
    for method in [m for m in p58.MORPH_METHODS
                   if m in set(sub[sub["lane"] == "morphology"]["metric"])]:
        columns.append(("morphology", method, "intra"))
    if not columns:
        fail("no connectivity cells in the table")
    return columns


def draw_dataset(df, ds, members, colors, ramps, cfg, out_dir, dpi):
    sub = df[df["dataset"] == ds]
    columns = cells_for_volume(sub)
    swarm_cells = [("connectivity", p58.PRIMARY_CONNECTIVITY[0],
                    p58.PRIMARY_CONNECTIVITY[1])]
    swarm_cells += [("morphology", m, "intra")
                    for m in sorted(set(sub[sub["lane"] == "morphology"]
                                        ["metric"]))]
    fig = plt.figure(figsize=(15.2, 11.4))
    ax = fig.add_axes([0.175, 0.615, 0.495, 0.30])
    key_ax = fig.add_axes([0.705, 0.775, 0.265, 0.16])
    leg_ax = fig.add_axes([0.705, 0.585, 0.27, 0.175])
    used_marks, used_codes, used_glyphs = set(), set(), set()
    census = draw_census(ax, sub, columns, ramps, colors, used_marks, used_codes)
    kinds_present = [k for k in ("connectivity", "vector_v2", "nblast",
                                 "morphology_cross")
                     if k in {("connectivity" if l == "connectivity" else m)
                              for l, m, d in columns}]
    draw_auc_key(key_ax, ramps, kinds_present)
    tally = {"within_pairs": 0, "between_pairs": 0, "between_drawn": 0,
             "cells": 0, "seed": cfg["seed"]}
    panels = []
    n = len(swarm_cells)
    for c, (lane, metric, direction) in enumerate(swarm_cells):
        grp = (sub[(sub["lane"] == lane) & (sub["metric"] == metric)
                   & (sub["direction"] == direction)]
               .set_index("settled_label").loc[LABELS].reset_index())
        records = grp.to_dict("records")
        pools = [pool_for(row, members) for _, row in grp.iterrows()]
        for row, pool in zip(records, pools):
            gate_pool(pd.Series(row), pool, cfg["swarm_n"], cfg["seed"], tally)
        kind = "connectivity" if lane == "connectivity" else metric
        hue = RAMP_HUES[kind]
        sax = fig.add_axes([0.175, 0.44 - c * 0.135, 0.785, 0.105])
        info = draw_swarms(sax, records, pools, hue,
                           _value_label(lane, metric, direction),
                           c == n - 1, colors, cfg, tally, used_glyphs)
        lo, hi = info["between_per_label"]
        sax.set_title(
            f"{KIND_LABEL[kind]} — every within-type pair swarmed "
            f"({info['within_points']:,} over the 21 labels, up to "
            f"{info['within_max_per_label']:,} for one label); the between pool "
            f"holds {lo:,}–{hi:,} pairs per label, "
            f"{min(hi, cfg['swarm_n'])} of each swarmed"
            f"{_packing_note(info)}",
            fontsize=6.4, loc="left", color=hue, pad=2)
        info["cell"] = f"{lane}:{metric} {direction}"
        panels.append(info)
    fig.text(0.175, 0.955,
             f"{VOL[ds]} — cohesion of the settled clock labels across "
             f"{census['columns']} similarity definitions × {census['rows']} types",
             fontsize=9.6, fontweight="bold")
    fig.text(0.175, 0.934,
             f"lightness = AUC (chance 0.5, saturating at {AUC_CAP}); hue = the "
             f"similarity definition; marks = the verdict; every marked cell "
             f"prints its own delta — {census['marked']} of "
             f"{census['rows'] * census['columns']} cells",
             fontsize=6.8, color="#444444")
    legend_labels = glyph_legend(leg_ax, used_glyphs)
    abbrev_block(fig.add_axes([0.175, 0.008, 0.785, 0.085]), ABBREV_LINES,
                 f"source: {TABLE.relative_to(be.PROJECT)} (sha256 "
                 f"{sha256(TABLE)[:12]}…) drawn against the per-neuron matrices "
                 f"named by each row's source_matrix column.")
    stem = out_dir / VOL[ds]
    fig.savefig(stem.with_suffix(".png"), dpi=dpi)
    fig.savefig(stem.with_suffix(".svg"))
    plt.close(fig)
    return {"figure": _rel(stem.with_suffix(".png")),
            "svg": _rel(stem.with_suffix(".svg")), **census,
            "column_labels": [f"{l}:{m} {d}" for l, m, d in columns],
            "kinds_in_key": kinds_present,
            "marks_drawn": sorted(used_marks), "glyphs_drawn": sorted(used_glyphs),
            "codes_drawn": sorted(used_codes),
            "legend_entries": legend_labels, "swarm_panels": panels,
            "tally": tally, "png_sha256": sha256(stem.with_suffix(".png"))}


def draw_cross(df, members, colors, ramps, cfg, out_dir, dpi):
    cross = df[df["lane"] == "morphology_cross"]
    if not len(cross):
        return {"skipped": "no morphology_cross rows in the table"}
    pairs = list(dict.fromkeys(cross["dataset"]))
    fig = plt.figure(figsize=(13.6, 11.4))
    ax = fig.add_axes([0.185, 0.615, 0.30, 0.30])
    key_ax = fig.add_axes([0.545, 0.795, 0.20, 0.115])
    leg_ax = fig.add_axes([0.545, 0.615, 0.42, 0.17])
    used_marks, used_codes, used_glyphs = set(), set(), set()
    census = _draw_cross_map(ax, cross, pairs, ramps, colors, used_marks,
                             used_codes, used_glyphs)
    draw_auc_key(key_ax, ramps, ["morphology_cross"])
    tally = {"within_pairs": 0, "between_pairs": 0, "between_drawn": 0,
             "cells": 0, "seed": cfg["seed"]}
    # one shared value axis for all six: same quantity, so the scale stays absolute
    pools_by_pair = {}
    for pair in pairs:
        grp = (cross[cross["dataset"] == pair].set_index("settled_label")
               .loc[LABELS].reset_index())
        pools = [pool_for(row, members) for _, row in grp.iterrows()]
        for row, pool in zip(grp.to_dict("records"), pools):
            gate_pool(pd.Series(row), pool, cfg["swarm_n"], cfg["seed"], tally)
        pools_by_pair[pair] = (grp, pools)
    lo = min(float(np.concatenate([p["within"], p["between"]]).min())
             for grp, ps in pools_by_pair.values() for p in ps)
    hi = max(float(np.concatenate([p["within"], p["between"]]).max())
             for grp, ps in pools_by_pair.values() for p in ps)
    pad = 0.05 * (hi - lo)
    panels = []
    for k, pair in enumerate(pairs):
        grp, pools = pools_by_pair[pair]
        rect = [0.185 + (k % 2) * 0.40, 0.415 - (k // 2) * 0.135, 0.36, 0.095]
        sax = fig.add_axes(rect)
        info = draw_swarms(sax, grp.to_dict("records"), pools,
                           RAMP_HUES["morphology_cross"],
                           "vector_v2 similarity\n(shared scale, all six pairs)",
                           k // 2 == 2, colors, cfg, tally, used_glyphs,
                           ylim=(lo - pad, hi + pad))
        if k % 2:
            sax.set_ylabel("")
        # the pair name is the whole title: the counts and the packing mode are
        # stated once for the figure, because a long title here lands on the
        # panel above's label row
        sax.set_title(_pair_label(pair), fontsize=6.6, loc="left",
                      color=RAMP_HUES["morphology_cross"], pad=2)
        info["cell"] = pair
        panels.append(info)
    modes = {p["swarm_mode"] for p in panels}
    fig.text(0.185, 0.560,
             "each panel: every within-type pair as a point, with the within "
             "IQR band and median line; the between pool's exact quartiles and "
             f"5th-95th pct over ALL its pairs, {cfg['swarm_n']} of them "
             f"swarmed per label. Packing: {' / '.join(sorted(modes))}.",
             fontsize=6.2, color="#444444")
    if panels and panels[0]["swarm_mode"] != "beeswarm":
        fig.text(0.185, 0.545, "ties are too dense to fan out at this column "
                 "width, so pairs sit on a seeded jittered strip and equal "
                 "values coincide by design.", fontsize=6.2, color="#444444")
    fig.text(0.185, 0.955, "Cross-dataset shape — does a label's own neuron in "
             "another volume beat a different-label neuron there?",
             fontsize=9.4, fontweight="bold")
    fig.text(0.185, 0.934, f"lightness = AUC (chance 0.5, saturating at "
             f"{AUC_CAP}); all six panels share one value axis because all six "
             f"are vector_v2; marks = the test's verdict",
             fontsize=6.8, color="#444444")
    legend_labels = glyph_legend(leg_ax, used_glyphs)
    abbrev_block(fig.add_axes([0.185, 0.010, 0.76, 0.075]), ABBREV_LINES,
                 "cross lane: the target labels are re-dealt, block sizes held; "
                 "the three volumes share no numeric bodyId, so no self-pair "
                 "is excluded.")
    stem = out_dir / "cross-dataset"
    fig.savefig(stem.with_suffix(".png"), dpi=dpi)
    fig.savefig(stem.with_suffix(".svg"))
    plt.close(fig)
    return {"figure": _rel(stem.with_suffix(".png")),
            "svg": _rel(stem.with_suffix(".svg")), **census,
            "pairs": [_pair_label(p) for p in pairs],
            "shared_ylim": [round(lo - pad, 4), round(hi + pad, 4)],
            "marks_drawn": sorted(used_marks), "glyphs_drawn": sorted(used_glyphs),
            "codes_drawn": sorted(used_codes),
            "legend_entries": legend_labels, "swarm_panels": panels,
            "tally": tally, "png_sha256": sha256(stem.with_suffix(".png"))}


def _draw_cross_map(ax, cross, pairs, ramps, colors, used_marks, used_codes,
                    used_glyphs):
    auc = np.full((len(LABELS), len(pairs)), np.nan)
    delta = np.full_like(auc, np.nan)
    marks = np.full(auc.shape, "", dtype=object)
    for j, pair in enumerate(pairs):
        grp = cross[cross["dataset"] == pair].set_index("settled_label")
        for i, label in enumerate(LABELS):
            r = grp.loc[label]
            auc[i, j] = r["auc_within_gt_between"]
            delta[i, j] = r["delta"]
            marks[i, j] = marks_of(r)
    frac = np.clip((auc - 0.5) / (AUC_CAP - 0.5), 0, 1)
    img = ramps["morphology_cross"][0](frac)
    ax.imshow(img, aspect="auto")
    for i in range(auc.shape[0]):
        for j in range(auc.shape[1]):
            if (m := marks[i, j]) == "":
                continue
            edge, lw, hatch = MARK_STYLE[m]
            ax.add_patch(Rectangle((j - .5, i - .5), 1, 1, fill=False,
                                   edgecolor=edge, lw=lw, hatch=hatch))
            used_marks.add(m)
            pale = frac[i, j] < 0.55
            ax.text(j, i, f"{delta[i, j]:+.2f}", ha="center", va="center",
                    fontsize=4.4,
                    color=("#b30000" if pale else "#ff9d9d") if m == "heavy"
                    else delta_text_colour(frac[i, j]),
                    zorder=6)
    ax.set_xticks(np.arange(len(pairs)))
    ax.set_xticklabels([_pair_label(p) for p in pairs], rotation=45,
                       ha="right", fontsize=5.8)
    ax.set_yticks(np.arange(len(LABELS)))
    ax.set_yticklabels([])
    ax.set_ylim(len(LABELS) - .5, -.5)
    hue_t = ax.get_yaxis_transform()
    for i, label in enumerate(LABELS):
        ax.add_patch(Rectangle((-0.020, i - 0.30), 0.010, 0.60, transform=hue_t,
                               color=colors[label], clip_on=False, lw=0))
        ax.text(-0.026, i, label, transform=hue_t, ha="right", va="center",
                fontsize=6.6, color="#222222")
    ax.tick_params(axis="x", length=0, pad=1)
    ax.set_xlabel("source → target volume", fontsize=6.6)
    used_codes.add("VEC" + DIRECTION_CODE["cross"])
    for s in ax.spines.values():
        s.set_color("#bbbbbb")
    return {"rows": int(auc.shape[0]), "columns": int(auc.shape[1]),
            "marked": int((marks != "").sum()), "hue_groups": []}


def _pair_label(pair):
    return (pair.replace("male-cns:v1.0", "MCNS").replace("flywire_FAFB_v783",
                                                          "FAFB")
                .replace("banc_v888", "BANC").replace("->", "→"))


def _value_label(lane, metric, direction):
    if lane == "connectivity":
        return f"{metric} ({direction})"
    return f"{metric} similarity" if direction == "intra" else metric


def _rel(p: Path) -> str:
    return str(p.relative_to(be.PROJECT))


def _packing_note(info) -> str:
    """What the within-pool dots actually are in this panel — a fan-out swarm,
    or a jittered strip because the ties are too dense to fan."""
    return ("" if info["swarm_mode"] == "beeswarm" else
            " — ties too dense to fan out here, so pairs are plotted as a "
            "seeded jittered strip (equal values coincide)")


# ----------------------------------------------------------------------- gates
def gate_encoding(ramps, panels_by_key):
    kinds = [k for k in RAMP_HUES]
    for a in range(len(kinds)):
        for b in range(a + 1, len(kinds)):
            d = colour_distance(RAMP_HUES[kinds[a]], RAMP_HUES[kinds[b]])
            if d < 0.18:
                fail(f"ramp hues {kinds[a]}/{kinds[b]} are {d:.3f} apart in "
                     "RGB — hue is the only channel telling the definitions "
                     "apart, so they must be readable as different")
    for kind, hex_s in RAMP_HUES.items():
        for mark in (MARK_GREY, MARK_RED):
            if colour_distance(hex_s, mark) < 0.15:
                fail(f"ramp hue {kind} ({hex_s}) is within "
                     f"{colour_distance(hex_s, mark):.3f} of the mark colour "
                     f"{mark}")
    Ls = ladder()
    for kind, (_, series, _) in ramps.items():
        if not np.array_equal(series, Ls):
            fail(f"ramp {kind} does not share the lightness ladder")
    facts = {}
    for key, panel in panels_by_key.items():
        for p in panel.get("swarm_panels", []):
            if p["swarm_mode"] not in ("beeswarm", "jitter"):
                fail(f"{key}/{p['cell']}: unknown swarm mode {p['swarm_mode']!r}")
            if p["swarm_edge_in"] > p["column_half_width_in"] + 1e-6:
                fail(f"{key}/{p['cell']}: the drawn points reach "
                     f"{p['swarm_edge_in']:.3f} in from a label centre but the "
                     f"column is {p['column_half_width_in']:.3f} in wide — dots "
                     "would sit on the neighbouring label")
            facts[f"{key}|{p['cell']}"] = {
                "mode": p["swarm_mode"],
                "densest_column_pairs": p["densest_column_pairs"],
                "fan_width_needed_in": p["fan_width_needed_in"],
                "edge_in": p["swarm_edge_in"],
                "column_half_width_in": p["column_half_width_in"]}
    return facts


def split_code(code: str) -> tuple[str, str]:
    """`WJACO` -> (`WJAC`, `O`) by longest-metric-prefix, because a fixed slice
    would read `WJO` and expand a code that does not exist."""
    hits = [m for m in METRIC_CODE.values() if code.startswith(m)
            and code[len(m):] in DIRECTION_CODE.values()]
    if len(hits) != 1:
        fail(f"column code {code!r} splits into {hits} — the metric and "
             "direction alphabets are no longer prefix-unique")
    return hits[0], code[len(hits[0]):]


def gate_key(panels):
    documented = " ".join(str(x) for p in panels.values()
                          for x in p.get("legend_entries", []))
    for name in ("///", "...", "x"):
        if name not in documented:
            fail(f"the key does not document hatch {name!r}")
    for p in panels.values():
        for m in p.get("marks_drawn", []):
            hatch = MARK_STYLE[m][2]
            if hatch and hatch not in documented:
                fail(f"{p['figure']}: hatch {hatch!r} was drawn but the key "
                     "does not carry it")
            if not hatch and "red frame" not in documented:
                fail(f"{p['figure']}: a red frame was drawn but not documented")
    expanded = " ".join(t for _, t in ABBREV_LINES)
    for p in panels.values():
        for code in p.get("codes_drawn", []):
            metric_code, direction_code = split_code(code)
            for token, what in ((metric_code, "metric"),
                                (direction_code, "direction")):
                if token not in expanded:
                    fail(f"column code {code} is drawn but its {what} "
                         f"{token!r} is not expanded in the abbreviation block")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stamp", default="all685")
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--dpi", type=int, default=300)
    ap.add_argument("--between-swarm-n", type=int, default=90, dest="swarm_n",
                    help="between-pair values swarmed per label (the pool "
                         "itself is summarised exactly, in full)")
    ap.add_argument("--seed", type=int, default=20261013)
    ap.add_argument("--marker", type=float, default=1.3,
                    help="within-pair marker size (points squared)")
    ap.add_argument("--packing", type=float, default=1.9,
                    help="beeswarm diameter as a multiple of the marker")
    ap.add_argument("--panel", default="all", choices=["dataset", "cross", "all"])
    args = ap.parse_args()
    if args.swarm_n < 30:
        fail(f"--between-swarm-n {args.swarm_n}: below 30 the subsample is "
             "smaller than the shape it is meant to show")

    cfg = {"swarm_n": args.swarm_n, "seed": args.seed, "marker": args.marker,
           "packing": args.packing}
    print(f"[59] cohesion figures — {datetime.now():%Y-%m-%d %H:%M:%S}")
    print(f"[59] table={_rel(TABLE)} alpha={args.alpha} dpi={args.dpi} "
          f"between-swarm-n={args.swarm_n} seed={args.seed} "
          f"marker={args.marker} packing={args.packing} panel={args.panel}")
    df = load_table(args.alpha)
    print(f"[59] {len(df)} rows, "
          f"{df.groupby(['lane','dataset','metric','direction']).ngroups} cells")
    _, members = p54.gate_label_map()
    colors = p04.load_palette(list(LABELS))
    if unknown := [t for t in LABELS if not colors.get(t)]:
        fail(f"the curated palette has no hue for {unknown}")
    ramps = build_ramps()
    above = int((df["auc_within_gt_between"] > AUC_CAP).sum())
    print(f"[59] AUC ladder L*{L_TOP:.0f}→L*{L_BOTTOM:.0f} shared by "
          f"{len(ramps)} hues; {above} of {len(df)} cells sit above the cap "
          f"{AUC_CAP} and saturate")

    out_dir = STATS_HOME / "figures"
    out_dir.mkdir(parents=True, exist_ok=True)
    panels = {}
    if args.panel in ("dataset", "all"):
        for ds in p54.DATASETS:
            panels[VOL[ds]] = draw_dataset(df, ds, members, colors, ramps, cfg,
                                           out_dir, args.dpi)
            p = panels[VOL[ds]]
            print(f"[59] drew {VOL[ds]}: {p['rows']}×{p['columns']} map cells "
                  f"({p['marked']} marked), {len(p['swarm_panels'])} swarm "
                  f"panels, {p['tally']['within_pairs']:,} within pairs drawn")
    if args.panel in ("cross", "all"):
        panels["cross-dataset"] = draw_cross(df, members, colors, ramps, cfg,
                                             out_dir, args.dpi)
        p = panels["cross-dataset"]
        if "figure" in p:
            print(f"[59] drew cross-dataset: {p['rows']}×{p['columns']} cells, "
                  f"{len(p['swarm_panels'])} swarm panels")
        else:
            print(f"[59] cross-dataset not drawn — {p['skipped']}")

    for name, p in panels.items():
        if "figure" not in p:
            continue
        png = be.PROJECT / p["figure"]
        if not png.is_file() or png.stat().st_size < 10_000:
            fail(f"{name}: {png} missing or trivially small")
        drawn = sum(t["within_points"] for t in p["swarm_panels"])
        if drawn != p["tally"]["within_pairs"]:
            fail(f"{name}: the swarm panels drew {drawn} within pairs, the "
                 f"tally gated {p['tally']['within_pairs']}")
        if p["tally"]["cells"] != len(p["swarm_panels"]) * len(LABELS):
            fail(f"{name}: {p['tally']['cells']} pools were gated, expected "
                 f"{len(p['swarm_panels'])} x {len(LABELS)}")
    spacing = gate_encoding(ramps, panels)
    gate_key(panels)

    man = {
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "stamp": args.stamp,
        "script": "analysis/59_cohesion_by_dataset_figure.py",
        "parameters": cfg | {"alpha": args.alpha, "dpi": args.dpi,
                             "panel": args.panel},
        "input_table": {"path": _rel(TABLE), "sha256": sha256(TABLE),
                        "rows": int(len(df))},
        "encoding": {
            "law": "lightness = AUC, hue = the similarity definition, marks = "
                   "the verdict; nothing about significance is carried by colour",
            "auc": {"statistic": "auc_within_gt_between (Mann-Whitney effect "
                                 "size: P(a within pair beats a between pair); "
                                 "0.5 = chance)",
                    "lo": 0.5, "cap": AUC_CAP, "cells_above_cap": above,
                    "why_cap": "the census sits at AUC ~0.995, so a linear "
                               "0.5-1.0 scale would be one colour"},
            "ramps": {k: {"hex": RAMP_HUES[k], "label": KIND_LABEL[k],
                          "chroma": round(v[2], 2)}
                      for k, v in ramps.items()},
            "lightness_ladder": {"L_star_at_chance": L_TOP,
                                 "L_star_at_cap": L_BOTTOM, "stops": N_RAMP,
                                 "shared_by_every_hue": True},
            "marks": {(v[2] or "red frame"): MARK_MEANING[v[2] or "frame"]
                      for v in MARK_STYLE.values()},
            "swarms": {"every_within_pair_drawn": True,
                       "between_pool": "exact quartiles + 5th-95th whisker + "
                                       "median over ALL pairs; the swarm is a "
                                       "seeded subsample of --between-swarm-n",
                       "within_pool": "its own IQR band + median line under "
                                      "the points, so the mass is readable even "
                                      "where points coincide",
                       "mode_rule": "a panel fans out (beeswarm, via "
                                    "analysis/_symmetry_swarm.beeswarm_offsets) "
                                    "only when the densest column's window fits "
                                    "its half-column; otherwise every column in "
                                    "that panel is a seeded jittered strip and "
                                    "the panel says so — the mode is published "
                                    "per panel in swarm_spacing",
                       "pools_from": "each table row's own source_matrix, gated "
                                     "against that row's means, medians and "
                                     "pair counts"},
        },
        "abbreviations": {k: t for k, t in ABBREV_LINES},
        "columns": {"metric_code": METRIC_CODE, "direction_code": DIRECTION_CODE},
        "palette": {"file": p04.PALETTE_FILE,
                    "sha1": hashlib.sha1((be.USER_DATA / p04.PALETTE_FILE)
                                         .read_bytes()).hexdigest(),
                    "loaded_through": "analysis/04.load_palette()"},
        "swarm_packing": spacing,
        "panels": panels,
        "gates": [
            "every cell of the table holds exactly the 21 labels",
            "every verdict recomputed from its own q pair and delta agrees",
            "an unknown failure statistic fails rather than drawing no mark",
            "every source_matrix named by a drawn row still exists",
            "pools recomputed from the matrices match the published means, "
            "medians and pair counts (1e-9 / exact)",
            "every within-type pair is drawn; the between subsample size is "
            "the one published on the panel",
            "the three ramps share one CIELAB L* ladder and are mutually "
            "distant, and distant from both mark colours",
            "no drawn point reaches past its column (measured in inches), and "
            "every panel states whether it fans out or jitters",
            "every drawn glyph is documented in the key and every column code "
            "is expanded in the abbreviation block",
            "one saturating AUC ladder shared by all four figures",
            "every PNG written and non-trivial"],
    }
    (out_dir / "figure_manifest.json").write_text(json.dumps(man, indent=2) + "\n",
                                                  encoding="utf-8")
    record = be.new_record(f"{be.PRODUCER}-cohesion-figures-{args.stamp}")
    prior = be.preserve_prior_manifest(record, "figure_manifest.json")
    if prior:
        man["same_folder_previous_run"] = prior
    (record / "figure_manifest.json").write_text(json.dumps(man, indent=2) + "\n",
                                                 encoding="utf-8")
    be.write_provenance(record)
    print(f"[59] figures: {_rel(out_dir)}")
    print(f"[59] record: {record.relative_to(be.PROJECT)}")
    print("[59] ALL GATES GREEN")


if __name__ == "__main__":
    main()
