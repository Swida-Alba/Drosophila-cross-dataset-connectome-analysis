#!/usr/bin/env python
"""76 — per-type bodyId coverage as presentation heatmaps.

Question
    Two type-edge coverages, per volume and averaged over the volumes:

      * PRESYNAPTIC — of the source type's neurons in that volume, what share
        sends at least one connection (at the >=3-synapse floor) to the target
        type?
      * POSTSYNAPTIC — of the target type's neurons, what share receives one
        from the source type?

    A cell exists only where a bodyId pair connects; an absent pair is blank,
    never a zero.

Inputs
    `data/clock-network/tables/15_bodyid_pair_edges_<ds>.csv` (74's >=3 floor
    bodyId pairs) and the LabelMapper rosters (`_clock_network_support`), so
    this is a read-only re-shape of published tables — no backend call.

Outputs
    `data/profiling_and_comparison/figures/coverage/` (git-ignored folder;
    force-add the finals):
      `clock_{presynaptic,postsynaptic}_coverage_{FAFB,MCNS,BANC}.{png,svg}` —
        one 21x21 heatmap per volume and coverage;
      `clock_{presynaptic,postsynaptic}_coverage_average.{png,svg}` — the mean
        over the three volumes (a volume without the pair contributes 0, so
        the average never exceeds 100);
      `coverage_manifest.json` — the values, the ramps and the provenance.

    Cell labels: one decimal, except exactly 100 which prints "100". Empty
    cells print nothing. Axes are the 21 types in plate order; x labels are
    vertical, tick marks and spines are off, and the colour scale is pinned
    0-100 % on every page so shades compare across volumes.

Style
    The lab's SWARM_BAR_PLOT_SPEC: Arial, `svg.fonttype='none'` (editable SVG
    text), transparent 300-dpi PNG, no grid. Volumes keep their brain-mesh
    hues for the ramp (white -> theme, imported from `04`); the three-volume
    average uses charcoal, so a summary page cannot be mistaken for a volume.

Gates
    label map re-pivots to its sources; every pair's endpoints are in the
    roster; a type absent from a roster fails; every coverage lies in
    [0, 100]; the average is the elementwise mean over the three volumes;
    both PNG and SVG are written above 20 KB.
"""
import argparse
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[0]))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["pdf.fonttype"] = 42
plt.rcParams["font.family"] = "Arial"

DATASETS = {"FAFB": "fafb_v783", "MCNS": "mcns_v1_0", "BANC": "banc_v888"}
DS_KEY = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns:v1.0",
          "BANC": "banc_v888"}
ORDER = ["FAFB", "MCNS", "BANC"]
TYPE_ORDER = [
    "l-LNv", "s-LNv", "5th-LNv", "LNd_CRY+_ITP+", "LNd_CRY+", "LNd_CRY-",
    "LPN", "DN1a", "DN1pA", "DN1pB", "DN1pC", "DN1pD", "DN1pE", "DN2",
    "APDN3", "l-CPDN3", "s-CPDN3A", "s-CPDN3B", "s-CPDN3C", "s-CPDN3D",
    "s-CPDN3E",
]
#: 04's brain-mesh hues, imported rather than retyped.
_spec = importlib.util.spec_from_file_location(
    "theme04", Path(__file__).with_name("04_export_clock_profiles.py"))
_p04 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_p04)
THEME_HEX = dict(_p04.BRAIN_MESH_HEX)
AVERAGE_HEX = "#3A3A3A"
OUT = be.PROJECT / "data" / "profiling_and_comparison" / "figures" / "coverage"
SPEC_PATH = ("/Users/apple/Desktop/Learning_Memory/Tmaze_LM_codes/"
             "SWARM_BAR_PLOT_SPEC.md")


def fmt_cell(v):
    """One decimal; exactly 100 prints without them (the user, 2026-10-20)."""
    s = f"{v:.1f}"
    return "100" if s == "100.0" else s


def coverage_matrix(pairs, roster, side):
    """21x21 coverage (%) for one volume: `side` picks the presynaptic or the
    postsynaptic reading. Absent pairs stay NaN (blank, never 0)."""
    m = pd.DataFrame(np.nan, index=TYPE_ORDER, columns=TYPE_ORDER, dtype=float)
    for (a, b), g in pairs.groupby(["type_pre", "type_post"]):
        if a not in roster or b not in roster:
            cs.fail(f"type missing from the roster: {a} / {b}")
        if side == "presynaptic":
            n, denom = g["bodyId_pre"].nunique(), len(roster[a])
        else:
            n, denom = g["bodyId_post"].nunique(), len(roster[b])
        if denom == 0:
            cs.fail(f"{a if side == 'presynaptic' else b}: empty roster")
        m.loc[a, b] = 100.0 * n / denom
    vals = m.to_numpy(dtype=float)
    if np.nanmin(vals) < 0 or np.nanmax(vals) > 100.0 + 1e-9:
        cs.fail(f"{side}: coverage outside [0, 100]")
    return m


def _draw(matrix, title, subtitle, hex_ramp, stem, log):
    """One 21x21 heatmap, cell-labelled, editable SVG + 300-dpi PNG."""
    n = len(TYPE_ORDER)
    axes_w, axes_h = 4.9, 4.9
    left, bottom, top, right = 1.35, 1.45, 0.85, 1.05
    fig_w, fig_h = left + axes_w + right, bottom + axes_h + top
    fig = plt.figure(figsize=(fig_w, fig_h))
    ax = fig.add_axes([left / fig_w, bottom / fig_h, axes_w / fig_w,
                       axes_h / fig_h])
    cmap = LinearSegmentedColormap.from_list("coverage", ["#ffffff", hex_ramp])
    cmap.set_bad("white")
    data = np.ma.masked_invalid(matrix.to_numpy(dtype=float))
    im = ax.imshow(data, cmap=cmap, vmin=0, vmax=100, aspect="equal",
                   interpolation="nearest")
    ax.set_xticks(range(n))
    ax.set_yticks(range(n))
    ax.set_xticklabels(TYPE_ORDER, rotation=-90, fontsize=6.2)
    ax.set_yticklabels(TYPE_ORDER, fontsize=6.2)
    ax.tick_params(length=0, pad=1.5)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_xticks(np.arange(-0.5, n, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, n, 1), minor=True)
    ax.grid(which="minor", color="#ffffff", linewidth=0.4)
    ax.tick_params(which="minor", length=0)
    for i, row in enumerate(TYPE_ORDER):
        for j, col in enumerate(TYPE_ORDER):
            v = matrix.loc[row, col]
            if np.isnan(v):
                continue
            r, g, b, _ = cmap(min(v, 100.0) / 100.0)
            lum = 0.299 * r + 0.587 * g + 0.114 * b
            ax.text(j, i, fmt_cell(v), ha="center", va="center", fontsize=4.9,
                    color="#111111" if lum > 0.55 else "#ffffff")
    cax = fig.add_axes([(left + axes_w + 0.18) / fig_w, (bottom + axes_h * 0.22)
                        / fig_h, 0.16 / fig_w, (axes_h * 0.56) / fig_h])
    cb = fig.colorbar(im, cax=cax, ticks=[0, 25, 50, 75, 100])
    cb.ax.set_yticklabels(["0", "25", "50", "75", "100"])
    cb.ax.tick_params(length=0, labelsize=6.5)
    cb.outline.set_visible(False)
    cb.set_label("coverage (%)", fontsize=7)
    fig.text(0.02, 0.975, title, fontsize=10.5, va="top")
    fig.text(0.02, 0.935, subtitle, fontsize=7.2, va="top", color="#444444")
    png, svg = stem.with_suffix(".png"), stem.with_suffix(".svg")
    for p, kw in ((png, {"dpi": 300}), (svg, {})):
        fig.savefig(p, transparent=True, bbox_inches="tight", pad_inches=0.08,
                    **kw)
        if not (p.is_file() and p.stat().st_size > 20_000):
            cs.fail(f"{p.name}: export missing or too small")
    plt.close(fig)
    flat = np.ma.filled(data, np.nan)
    log(f"[76]   {png.name} + {svg.name}  "
        f"({int(np.count_nonzero(~np.isnan(flat)))} filled cells, "
        f"range {np.nanmin(flat):.1f}-{np.nanmax(flat):.1f})")
    return {"png": str(png.relative_to(be.PROJECT)),
            "svg": str(svg.relative_to(be.PROJECT)),
            "png_bytes": png.stat().st_size, "svg_bytes": svg.stat().st_size}


def main():
    ap = argparse.ArgumentParser(description="76 coverage heatmaps")
    ap.add_argument("--stamp", default="v1",
                    help="generation tag in the record folder (default v1)")
    args = ap.parse_args()
    stamp = args.stamp
    log = lambda *a: print(*a, flush=True)  # noqa: E731
    log(f"[76] coverage heatmaps — {datetime.now():%Y-%m-%d %H:%M:%S} "
        f"stamp={stamp}")
    _labels, per_ds, counts = cs.gate_label_map(log=log)
    OUT.mkdir(parents=True, exist_ok=True)

    matrices, figures, summary = {}, {}, {}
    for lab in ORDER:
        p = cs.TABLES / f"15_bodyid_pair_edges_{DATASETS[lab]}.csv"
        if not p.is_file():
            cs.fail(f"{p.name} missing — run 74 first")
        pairs = pd.read_csv(p, dtype={"bodyId_pre": str, "bodyId_post": str})
        for side in ("presynaptic", "postsynaptic"):
            m = coverage_matrix(pairs, per_ds[DS_KEY[lab]], side)
            matrices[(lab, side)] = m
            arr = m.to_numpy(dtype=float)
            summary[f"{lab}/{side}"] = {
                "filled_cells": int(np.count_nonzero(~np.isnan(arr))),
                "min": round(float(np.nanmin(arr)), 3),
                "median": round(float(np.nanmedian(arr)), 3),
                "max": round(float(np.nanmax(arr)), 3)}

    for side in ("presynaptic", "postsynaptic"):
        avg = (matrices[("FAFB", side)].fillna(0.0)
               + matrices[("MCNS", side)].fillna(0.0)
               + matrices[("BANC", side)].fillna(0.0)) / 3.0
        #: cells absent in all three volumes stay blank
        any_present = (matrices[("FAFB", side)].notna()
                       | matrices[("MCNS", side)].notna()
                       | matrices[("BANC", side)].notna())
        matrices[("average", side)] = avg.where(any_present)
        avg_arr = matrices[("average", side)].to_numpy(dtype=float)
        summary[f"average/{side}"] = {
            "filled_cells": int(np.count_nonzero(~np.isnan(avg_arr))),
            "min": round(float(np.nanmin(avg_arr)), 3),
            "median": round(float(np.nanmedian(avg_arr)), 3),
            "max": round(float(np.nanmax(avg_arr)), 3)}

    def subtitle(side, lab):
        if side == "presynaptic":
            text = ("share of the source type's neurons that send >=1 "
                    "intra-clock connection (>=3 synapses per bodyId pair) "
                    "to the target type")
        else:
            text = ("share of the target type's neurons that receive >=1 "
                    "intra-clock connection (>=3 synapses per bodyId pair) "
                    "from the source type")
        if lab == "average":
            text += "; mean of the three volumes (a volume without the pair "
            text += "contributes 0)"
        else:
            text += f"; {lab} only"
        if lab == "BANC":
            text += " — autapses included"
        return text

    for lab in ORDER + ["average"]:
        for side in ("presynaptic", "postsynaptic"):
            title = (f"{side.capitalize()} coverage"
                     + (" — mean of the three volumes" if lab == "average"
                        else f" — {lab}"))
            stem = OUT / f"clock_{side}_coverage_{lab}"
            ramp = AVERAGE_HEX if lab == "average" else THEME_HEX[lab]
            figures[f"{side}_{lab}"] = _draw(
                matrices[(lab, side)], title, subtitle(side, lab), ramp, stem,
                log)
    # Average check: elementwise mean over the three volumes.
    for side in ("presynaptic", "postsynaptic"):
        manual = sum(matrices[(lab, side)].fillna(0.0).to_numpy()
                     for lab in ORDER) / 3.0
        got = matrices[("average", side)].to_numpy(dtype=float)
        present = ~np.isnan(got)
        if not np.allclose(manual[present], got[present]):
            cs.fail(f"{side}: the average is not the elementwise three-volume mean")

    manifest = {
        "script": "analysis/76_clock_coverage_heatmaps.py",
        "operation": "76 — per-volume and three-volume-average presynaptic / "
                     "postsynaptic bodyId coverage of the intra-clock "
                     "type-edges, as presentation heatmaps",
        "stamp": stamp,
        "rendered_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "inputs": [{"path": str((cs.TABLES / f'15_bodyid_pair_edges_{ab}.csv')
                                .relative_to(be.PROJECT)),
                    "sha256": cs.sha256(cs.TABLES
                                        / f"15_bodyid_pair_edges_{ab}.csv")}
                   for ab in DATASETS.values()],
        "label_map": {"path": str(cs.LABEL_MAP.relative_to(be.PROJECT)),
                      "sha256": cs.sha256(cs.LABEL_MAP),
                      "population": counts},
        "definitions": {
            "presynaptic": "distinct bodyId_pre of the type pair / the source "
                           "type's roster size, per volume, x100",
            "postsynaptic": "distinct bodyId_post / the target type's roster "
                            "size, per volume, x100",
            "average": "elementwise mean over the three volumes; a volume "
                       "without the pair contributes 0; cells absent in all "
                       "three stay blank",
            "absent": "no bodyId pair at the >=3 floor — blank, never zero",
            "autapses": "included (BANC only; stated in its subtitle)",
        },
        "figures": figures,
        "values": summary,
        "style": {"spec": SPEC_PATH, "font": "Arial",
                  "svg_text": "editable (svg.fonttype='none')",
                  "ramp": "white -> volume theme hue; average = white -> "
                          f"{AVERAGE_HEX}",
                  "domain": [0, 100],
                  "cell_labels": "one decimal, except exactly 100 -> '100'",
                  "axes": "plate order, vertical x labels, no ticks/spines"},
        "gates": ["label map re-pivots to its sources",
                  "every pair endpoint is in its volume's roster",
                  "every coverage lies in [0, 100]",
                  "the average equals the elementwise three-volume mean",
                  "both PNG and SVG written above 20 KB"],
    }
    (OUT / "coverage_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    log(f"[76] manifest: {(OUT / 'coverage_manifest.json').relative_to(be.PROJECT)}")

    def fmt(key):
        v = summary[key]
        return (f"{v['filled_cells']} cells, {v['min']:.1f} / {v['median']:.1f} / "
                f"{v['max']:.1f} (min / median / max %)")

    record_md = [
        f"# 76 — bodyId coverage heatmaps  ({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Of each clock type's neurons, what share actually takes "
        "part in a given type-edge — as the sender (presynaptic coverage) or "
        "the receiver (postsynaptic coverage) — per volume and averaged over "
        "the three volumes?",
        "",
        "**Script.** `analysis/76_clock_coverage_heatmaps.py` — a read-only "
        "re-shape of `74`'s tracked bodyId pair tables against the LabelMapper "
        "rosters; no backend call.",
        "**Definitions.** Presynaptic coverage of cell A→B = distinct "
        "`bodyId_pre` in that pair / |A in the volume| × 100; postsynaptic = "
        "distinct `bodyId_post` / |B| × 100. The floor is `74`'s ≥3. The "
        "average is the elementwise mean over the three volumes, a volume "
        "without the pair contributing 0; cells absent in all three stay "
        "blank. Absent is never drawn as 0. Autapses are included (BANC only, "
        "stated on its pages).",
        "",
        "**Values (filled cells; min / median / max).** "
        f"FAFB pre — {fmt('FAFB/presynaptic')}; FAFB post — "
        f"{fmt('FAFB/postsynaptic')}; MCNS pre — {fmt('MCNS/presynaptic')}; "
        f"MCNS post — {fmt('MCNS/postsynaptic')}; BANC pre — "
        f"{fmt('BANC/presynaptic')}; BANC post — {fmt('BANC/postsynaptic')}; "
        f"average pre — {fmt('average/presynaptic')}; average post — "
        f"{fmt('average/postsynaptic')}.",
        "",
        "**Formatting (user, 2026-10-20).** Cell labels carry one decimal, "
        "except exactly 100 which prints `100`; empty cells print nothing. "
        "Plate order on both axes, x labels vertical, no tick marks or spines, "
        "colour scale pinned 0–100 % on every page so shades compare across "
        "volumes.",
        "",
        "**Colour.** Each volume ramps white → its brain-mesh hue (`04`), "
        "imported; the three-volume average ramps white → charcoal "
        f"`{AVERAGE_HEX}` so a summary page cannot be read as a volume. Arial, "
        "editable SVG text (`svg.fonttype='none'`), transparent 300-dpi PNG, "
        f"per the lab's `{SPEC_PATH}`.",
        "",
        "**Deliverables.** `data/profiling_and_comparison/figures/coverage/` "
        "(git-ignored folder, force-added): eight PNG + eight SVG pages "
        "(`clock_{presynaptic,postsynaptic}_coverage_{FAFB,MCNS,BANC,average}`) "
        "and `coverage_manifest.json` with the input digests, the definitions "
        "and the per-page value ranges.",
        "",
        "**Basis.** The coverage is Network-tab bodyId data (`74`). The "
        "conservation heatmap's cell weights are Paths-basis (`64`); the two "
        "agree cell for cell on FAFB and male-CNS but differ on 21 of the 256 "
        "union cells at BANC, so these pages stand on the Network basis and "
        "are not a decomposition of that page's shading.",
    ]
    record = cs.write_record(f"{be.PRODUCER}-clock-coverage-heatmaps-{stamp}",
                             manifest, record_md_lines=record_md)
    log(f"[76] record: {record}")
    log("[76] ALL GATES GREEN")


if __name__ == "__main__":
    main()
