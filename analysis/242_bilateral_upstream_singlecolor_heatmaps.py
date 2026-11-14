#!/usr/bin/env python
"""242 — single-colormap heatmaps of the bilateral upstream<->clock lanes.

Question
    The exported upstream->clock heatmaps (`205`) colour each cell by the
    presynaptic transmitter (multi-colormap) with a BANC-direct outline.
    This writes plain single-colormap versions (one white->blue ramp, shade
    = synapses, no transmitter hue and no BANC outline) for the same two
    scopes, plus the mirror clock->upstream heatmap from `236`'s FM-shared
    reverse edges.

Inputs
    data/clock-upstream-2hop/bilateral/top10_hub/tables/16_top10_hub_matrix.csv
        (whole-type FM-shared synapses, 14 upstream x 27 clock)
    data/clock-upstream-2hop/bilateral/top10_hub/tables/17_top10_hub_matrix_bilateral_cells.csv
        (the same matrix over the strict bilateral cells only)
    data/clock-upstream-2hop/bilateral/clock_to_upstream/tables/03_fmshared_clock_to_upstream.csv
        (clock->upstream FM-shared edges, weight_fm_mean)

Outputs
    data/clock-upstream-2hop/bilateral/top10_hub/figures/
      clock_top10_hub_FMshared_singlecolor_heatmap.html
      clock_top10_hub_bilateral_cells_singlecolor_heatmap.html
    data/clock-upstream-2hop/bilateral/clock_to_upstream/
      tables/04_clock_to_upstream_matrix.csv
      figures/clock_to_upstream_FMshared_singlecolor_heatmap.html
    records/<date>_type_mapper-bilateral-upstream-singlecolor-heatmaps/

Rule
    Identical matrices and row/column order to `205`'s exported heatmaps;
    the reverse matrix uses the canonical clock order restricted to `03`'s
    feedback senders as rows (these include forward-matrix orphans such as
    DN1a) and the same 14 upstream types as columns, filled from `03`'s
    `weight_fm_mean`. Rendering drops `cell_fill`/`fill_scale`/`cell_outline`
    so a single white->#1F4E79 ramp encodes strength only.
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
from vispath_pkg.vispath import VisConnMatInteractive  # noqa: E402

import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location(
    "m193", Path(__file__).with_name("193_clock_upstream_bilateral.py"))
m193 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m193)

ROOT = be.PROJECT / "data" / "clock-upstream-2hop" / "bilateral"
HUB = ROOT / "top10_hub"
REV = ROOT / "clock_to_upstream"
BLUE = "#1F4E79"


def log(*a):
    print(*a, flush=True)


def fail(msg):
    raise SystemExit(f"[242 GATE FAIL] {msg}")


def single_heatmap(mat, page, title, metric_name, margin_left=150):
    page.parent.mkdir(parents=True, exist_ok=True)
    VisConnMatInteractive(
        cmat=mat, filename=str(page), title=title,
        matrices_dict=None, showfig=False, verbose=False,
        init_clustered=False,
        color_scale=[[0, "#ffffff"], [1, BLUE]],
        zmin=0.0, zmax=float(mat.values.max()),
        metric_name=metric_name,
        square_cells=False, inline_plotly=True,
        margin_left=margin_left, margin_bottom=190,
        init_width=1500, init_height=780,
        cell_value_decimals=0, cell_value_ignore="0",
        cell_value_integers_bare=True)
    if not page.is_file() or page.stat().st_size < 100_000:
        fail(f"heatmap page missing or too small: {page}")
    text = page.read_text(encoding="utf-8", errors="ignore")
    for needle in (metric_name, "single colormap"):
        if needle not in text:
            fail(f"heatmap page lacks {needle!r}: {page}")
    log(f"[242]   {page.name}  ({int((mat.values > 0).sum())} filled cells, "
        f"{float(mat.values.sum()):,.1f} synapses)")
    return page


def main():
    log(f"[242] single-colormap upstream<->clock heatmaps — "
        f"{datetime.now():%Y-%m-%d %H:%M:%S}")
    whole = pd.read_csv(HUB / "tables" / "16_top10_hub_matrix.csv",
                        index_col=0)
    cells = pd.read_csv(HUB / "tables" /
                        "17_top10_hub_matrix_bilateral_cells.csv", index_col=0)
    if whole.shape != (14, 27) or cells.shape != (14, 27):
        fail(f"forward matrices drifted: {whole.shape} / {cells.shape}")

    pages = []
    pages.append(single_heatmap(
        whole, HUB / "figures" / "clock_top10_hub_FMshared_singlecolor_heatmap.html",
        "Top-10 + hub upstream — FM-shared synapses (single colormap, "
        "no transmitter)", "synapses (FAFB+MCNS mean)"))
    pages.append(single_heatmap(
        cells, HUB / "figures" /
        "clock_top10_hub_bilateral_cells_singlecolor_heatmap.html",
        "Top-10 + hub upstream — bilateral-cell synapses (single colormap, "
        "no transmitter)", "bilateral-cell synapses (FAFB+MCNS mean)",
        margin_left=180))

    # Reverse: clock rows x upstream columns. The feedback senders include
    # clock types that are orphans in the forward matrix (e.g. DN1a), so the
    # row set is the canonical clock order restricted to `03`'s senders; the
    # columns stay the forward matrix's 14 upstream types.
    rev_edges = pd.read_csv(REV / "tables" / "03_fmshared_clock_to_upstream.csv",
                            dtype={"clock_type": str, "upstream_key": str})
    senders = set(rev_edges.clock_type)
    if not senders <= set(m193.cs.CLOCK_TYPES):
        fail(f"reverse sender outside the clock roster: "
             f"{sorted(senders - set(m193.cs.CLOCK_TYPES))}")
    clock_order = [c for c in m193.cs.CLOCK_TYPES if c in senders]
    up_order = [str(i).rstrip("*") for i in whole.index]
    rev = pd.DataFrame(0.0, index=clock_order, columns=up_order)
    seen = set()
    for r in rev_edges.itertuples():
        if r.clock_type not in rev.index or r.upstream_key not in rev.columns:
            fail(f"reverse edge outside the forward scope: "
                 f"{r.clock_type} -> {r.upstream_key}")
        rev.loc[r.clock_type, r.upstream_key] = float(r.weight_fm_mean)
        seen.add((r.clock_type, r.upstream_key))
    if len(seen) != len(rev_edges):
        fail("duplicate reverse edge in the matrix")
    (REV / "tables").mkdir(parents=True, exist_ok=True)
    rev.to_csv(REV / "tables" / "04_clock_to_upstream_matrix.csv")
    pages.append(single_heatmap(
        rev, REV / "figures" / "clock_to_upstream_FMshared_singlecolor_heatmap.html",
        "Clock -> bilateral upstream — FM-shared synapses (single colormap, "
        "no transmitter)", "synapses (FAFB+MCNS mean)", margin_left=140))

    record = be.new_record("type_mapper-bilateral-upstream-singlecolor-heatmaps")
    be.write_provenance(record)
    prov = be.provenance()
    (record / "record.md").write_text("\n".join([
        f"# 242 — single-colormap upstream<->clock heatmaps "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Plain single-colormap versions of the exported",
        "upstream->clock heatmaps (no transmitter hue, no BANC outline) and",
        "the mirror clock->upstream heatmap.",
        "",
        f"**Result.** {len(pages)} pages: whole-type and bilateral-cell",
        "upstream->clock (14 x 27, same matrices/order as `205`), and",
        f"clock->upstream ({rev.shape[0]} x {rev.shape[1]}, "
        f"{int((rev.values > 0).sum())} filled cells from `236`'s `03`).",
        "One white->#1F4E79 ramp encodes strength only.",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']}; script "
        "`analysis/242_bilateral_upstream_singlecolor_heatmaps.py`.",
    ]) + "\n", encoding="utf-8")
    log(f"[242] record: {record}")
    log("[242] DONE")


if __name__ == "__main__":
    main()