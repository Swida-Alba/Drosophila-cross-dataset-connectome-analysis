#!/usr/bin/env python
"""162 — FMshared_noBANC at the ≥1 synapse floor.

Question
    The `160` no-BANC figure family re-based on **161's ≥1 backend layer**:
    FAFB and male-CNS both carry the connection at **synapse ≥ 1** (not ≥3)
    and BANC does not carry it. BANC's release is itself 3-floored, so
    "no BANC support" is the same predicate at both floors — what grows at
    ≥1 is the FAFB∧MCNS shared set itself (edges of 1–2 synapses enter).

How
    The lane tables are re-pointed at `161`'s staged `backend_tables/`
    (`01`/`11`/`07`/`12`/`15`/`20`, the exact ≥3 schemas at floor 1; the
    one-interlayer lane is not run at ≥1), `149`'s hemisphere-ratio reader
    is re-targeted at `network_<abbrev>_min1hemi`, and the `160` stages run
    unchanged: matrices (class / colormixer / transmitter), hemisphere
    heatmaps + four networks (saved 64/32-node layouts), the I/O heatmaps +
    re-rendered top-10 networks, the 150 coverage pipeline on the staged
    floor-1 bodyId pairs, and the hemisphere adj1pct variants. BANC is not
    consulted anywhere — no support classing, no outlines, no BANC hover
    fields. Strength bands and encodings follow the lane; heatmap domains
    re-derive from the ≥1 subset.

Outputs
    `data/clock-network-32types/FMshared_noBANC_min1/` — the `160` folder
    structure, its README, manifest, tables and this run's record.
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[0]))
sys.path.insert(0, str(Path(__file__).parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()
import _clock_network_32types_support as cs  # noqa: E402


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).with_name(filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


import importlib.util  # noqa: E402
m160 = _load("m160", "160_clock_32types_fmshared_noBANC.py")
m149 = m160.m149
m151 = m160.m151

STAGE = cs.DELIVERABLE / "FMshared_noBANC_min1" / "backend_tables"
OUT = cs.DELIVERABLE / "FMshared_noBANC_min1"


def log(*a):
    print(*a, flush=True)


def re_point():
    """Aim every lane-table read at 161's staged >=1 tables."""
    cs.TABLES = STAGE
    m160.OUT = OUT
    m160.TABLES = OUT / "tables"
    m160.ADJ_DIR = OUT / "adj1pct"

    def _run_ratios():
        out = {}
        for ds in ("flywire_FAFB_v783", "male-cns:v1.0"):
            p = (cs.PROCESSED_RUNS / f"network_{m149.ABBREV[ds]}_min1hemi"
                 / "data_details" / "connection_type.csv")
            if not p.is_file():
                cs.fail(f"missing >=1 hemisphere run table {p}")
            t = pd.read_csv(p)
            out[ds] = {(str(a), str(b)): (float(cr), float(ca))
                       for a, b, cr, ca in zip(
                           t["type_pre"], t["type_post"],
                           pd.to_numeric(t["connection_ratio"], errors="coerce"),
                           pd.to_numeric(t["connection_ratio_adj"],
                                         errors="coerce"))}
        return out

    m149._run_ratios = _run_ratios


def main():
    ap = argparse.ArgumentParser(
        description="162 FMshared_noBANC at the >=1 floor")
    ap.add_argument("--stamp", default="v1")
    ap.add_argument("--only", default="matrices,hemi,io,coverage,adj1pct_hemi",
                    help="comma list of matrices,hemi,io,coverage,adj1pct_hemi")
    ap.add_argument("--separators-only", action="store_true",
                    help="inject the dashed group separators into the "
                         "existing heatmap pages without re-rendering")
    args = ap.parse_args()
    if args.separators_only:
        for p in sorted(OUT.rglob("*_heatmap.html")):
            m160.apply_group_separators(p)
        log("[162] separators-only done")
        return
    groups = {g.strip() for g in args.only.split(",") if g.strip()}
    log(f"[162] FMshared_noBANC >=1 — {datetime.now():%Y-%m-%d %H:%M:%S} "
        f"stamp={args.stamp} groups={sorted(groups)}")
    re_point()
    (OUT / "tables").mkdir(parents=True, exist_ok=True)
    cs.gate_label_map(log=log)
    colour = cs.normalized_clock_colors()
    m160.m108.cs = cs
    m160.m108.m86.clock_color_map = lambda: {t: colour[t] for t in colour}
    m149.CLASSES = {m160.FM_LABEL: m160.FM_HEX}
    figures, counts = {}, {}
    fm = m160.fm_classes()
    if "matrices" in groups:
        figures["FMshared_matrix"] = m160.render_class_page(fm)
        figures["colormixer"] = m160.render_mixer(fm)
        figures["transmitter"], tally = m160.render_transmitter(fm)
        counts["transmitter"] = tally
        counts["transmitter_ds"] = {}
        for ds in ("FAFB", "MCNS"):
            page, ds_tally = m160.render_transmitter_ds(fm, ds)
            figures[f"transmitter_{ds}"] = page
            counts["transmitter_ds"][ds] = ds_tally
            figures[f"FMshared_matrix_{ds}"] = m160.render_class_page_ds(fm, ds)
        counts["fm_edges"] = len(fm)
    if "hemi" in groups:
        hemi = m160.fm_hemi()
        counts["hemisphere"] = {cls: {"pairs": len(df)}
                                for cls, df in hemi.items()}
        figures.update(m160.render_hemi_heat(hemi)[0])
        for ds in ("FAFB", "MCNS"):
            figures.update(m160.render_hemi_heat_ds(hemi, ds)[0])
        figures.update(m160.hemi_networks(hemi))
    if "io" in groups:
        io_paths, n_io = m160.io_heatmaps()
        counts["io_edges"] = n_io
        counts["io_pages"] = io_paths
        figures.update({f"io_{k}": v for k, v in io_paths.items()})
    if "coverage" in groups:
        cov_figs, n_cov = m160.coverage(fm)
        counts["coverage_pages"] = len(cov_figs)
        counts["coverage_edges"] = n_cov
        figures.update({f"coverage_{k}": v["html"]
                        for k, v in cov_figs.items()})
    if "adj1pct_hemi" in groups:
        if "hemi" not in groups:
            m160.fm_hemi()
        hemi_counts, _figs = m160.adj1pct_hemi()
        counts["adj1pct_hemisphere"] = hemi_counts
    for p in sorted(OUT.rglob("*_heatmap.html")):
        m149.apply_heatmap_settings(p)
        m160.apply_group_separators(p)
    for lab in ("FAFB", "MCNS", "average"):
        m160.apply_scale_default(
            OUT / "coverage" / f"clock_connection_coverage_{lab}_heatmap.html",
            "linear")
    m160.apply_scale_default(
        OUT / "coverage" / "clock_bodyid_pair_strength_average_heatmap.html",
        "log10")
    man = {
        "script": "analysis/162_clock_32types_fmshared_noBANC_min1.py",
        "operation": "162 — the FMshared_noBANC family at the >=1 synapse floor",
        "stamp": args.stamp,
        "floor": 1,
        "node_colors": cs.NODE_COLORS_NOTE,
        "edge_alpha": cs.PATH_STRENGTH_NOTE,
        "basis": "the full FAFB∧MCNS shared set at synapse >=1 (161's "
                 "staged backend tables) drawn with NO BANC data — BANC is "
                 "ignored, not subtracted; no support classing, no outlines, "
                 "no BANC hover fields; the one-interlayer lane is not run "
                 "at >=1",
        "backend_tables": str(STAGE.relative_to(be.PROJECT)),
        "label_map": {"path": str(cs.LABEL_MAP.relative_to(be.PROJECT)),
                      "sha256": cs.sha256(cs.LABEL_MAP)},
        "counts": counts,
        "figures": figures,
        "group_separators": {
            "groups": [["5th-LNv", "LNd_CRY+_ITP+"],
                       ["APDN3a", "APDN3b", "APDN3c", "APDN3d"],
                       "s-CPDN3* (prefix)"],
            "closing_rule": "a group touching an axis end is closed against that end too (plate order: s-CPDN3 closes after s-CPDN3e2)",
            "style": "grey dashed lines, both axes, recomputed from the axis labels on every redraw (transpose/reorder safe)",
            "row_order": "top-down — the y axis is reversed (row 0, l-LNv, on top)",
            "ranges": "exact cell edges ([-0.5, n-0.5] and [n-0.5, -0.5]); no padding band beyond the boundary cells",
            "frame": "none (the outer outline was removed on the user's request)",
            "field_hex": "#fafafa (250,250,250) on the zero/none CELLS only; the plot background stays default white because Plotly's background rectangle extends a few px beyond the axes",
            "pages": "every *_heatmap.html in the folder",
        },
        "page_settings": {"scale": "sqrt", "show_cell_values": "on load",
                          "cell_value_ignore": "0", "square_cells": True},
        "encoding": m160_note_encoding(),
        "gates": ["32-label map re-pivots",
                  "every page holds the full FAFB+MCNS shared >=1 set",
                  "no BANC field, colour or line style reaches a page",
                  "each page's declared nodes/edges"],
    }
    (OUT / "manifest.json").write_text(json.dumps(man, indent=2) + "\n",
                                       encoding="utf-8")
    record_md = [
        "# 162 — FMshared_noBANC at the >=1 synapse floor "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** The `160` BANC-free family re-based on the "
        "**synapse ≥1** floor: the full FAFB∧MCNS shared set at ≥1 — "
        "1–2-synapse edges enter — drawn with BANC ignored (not "
        "subtracted).",
        "",
        "**Method.** `161`'s staged ≥1 backend tables re-pointed into the "
        "`160` stage functions; `149`'s hemisphere-ratio reader re-targeted "
        "at `network_<abbrev>_min1hemi`; coverage on the staged floor-1 "
        "bodyId pairs (`74`'s f1 runs); the one-interlayer lane is not run "
        "at ≥1 (user, 2026-11-11).",
        "",
        f"**Groups run:** {sorted(groups)}.",
        "",
        "**Outputs.** `data/clock-network-32types/FMshared_noBANC_min1/` "
        "(the `160` folder structure, README, manifest, tables).",
    ]
    rec = cs.write_record(
        f"{be.PRODUCER}-clock-network-32types-fmshared-noBANC-min1-{args.stamp}",
        man, record_md_lines=record_md)
    write_readme(man)
    log(f"[162] record: {rec.relative_to(be.PROJECT)}")
    log("[162] DONE")


def m160_note_encoding():
    return {
        "heatmaps": "one class: FAFB+MCNS shared (>=1) in the 70/30 "
                    "FAFB/MCNS linear-RGB blend, darkened 20 % in HSL "
                    "lightness and raised to 65 % saturation (#D34D30); "
                    "shade = FAFB+MCNS mean synapses; domains "
                    "re-derived from the >=1 subset; zero/none cells "
                    "250,250,250",
        "networks": "one uniform style; each page's BANC legend group "
                    "states that BANC was not consulted",
        "io_networks": "re-rendered with the 108 grammar minus its BANC "
                       "fields",
    }


def write_readme(man):
    c = man["counts"]

    def g(key, sub=None, default="—"):
        v = c.get(key, default)
        if sub and isinstance(v, dict):
            v = v.get(sub, default)
        if isinstance(v, dict) and "pairs" in v:
            v = v["pairs"]
        return v

    text = f"""# `data/clock-network-32types/FMshared_noBANC_min1` — the BANC-free family at the ≥1 synapse floor

The `../FMshared_noBANC/` family re-based on **synapse ≥ 1** (161's backend
layer): the full FAFB∧MCNS shared set at the full-connection floor — 1–2
synapse edges enter — drawn with **BANC ignored, not subtracted**: no
support classing, no outlines, no BANC hover fields, no BANC fetch (BANC's
release is itself 3-floored, so "BANC ignored" needs no floor). The
**one-interlayer (relay) lane is not run at ≥1** (user, 2026-11-11). Same
page family, file names, settings and encodings as `FMshared_noBANC/`;
heatmap domains re-derived from the ≥1 set. Built by
`analysis/162_clock_32types_fmshared_noBANC_min1.py` from `backend_tables/`
(161's staged ≥1 lane tables).

## Counts

| object | at ≥3 (`../FMshared_noBANC/`) | **at ≥1 (this folder)** |
|---|---:|---:|
| directed type edges | 264 | **{g('fm_edges')}** |
| hemisphere ipsi | 140 | **{g('hemisphere', 'ipsi')}** |
| hemisphere contra | 43 | **{g('hemisphere', 'contra')}** |
| direct I/O edges | 2,267 | **{g('io_edges'):,}** |
| coverage cells per page | 264 | **{g('coverage_edges')}** |

## Files

Same layout as `FMshared_noBANC/` minus the three one-interlayer pages and
the `adj1pct/` one-interlayer variant: three matrix heatmaps, four
hemisphere networks + two heatmaps, two I/O heatmaps + two re-rendered
top-10 networks (`clock_io_*_shared_FAFB_MCNS_top10_network.html`, no
`_BANC` name part), 12 coverage pages, `adj1pct/hemisphere/` (the 1 %
pair-gate hemisphere variants, which are not one-interlayer), and
`tables/` (11 / 12 ipsi+contra / 20 I/O).

## Encoding

- **Scale defaults:** the three connection-coverage pages open on **linear**; the mean
  bodyId-pair-strength **average** page opens on **Log₁₀**; every other heatmap opens on √.
- **Per-dataset accessories:** every FM heatmap has FAFB and MCNS companion pages on the
  same rows/columns, coloured with the volume theme darkened 20 % in HSL lightness
  (`#D76500` / `#195F90`); the coverage per-volume pages use the same darkened hues.
- **Transmitter display:** adj. ratio as one-decimal percentage numbers on 0–20 % bars;
  the pages use the article NT palette (dopamine `#B41E1E`, serotonin `#B414B4`) and the
  family's own ACh / Glut ramps — ACh `#fdf4ba → #ff5005`, Glut `#e5f1ff → #25da52`.
- Dashed group separators. Every heatmap carries dashed grey lines around
  three 32-type blocks — 5th-LNv + LNd_CRY+_ITP+, APDN3a–d and the s-CPDN3
  group — on both axes (on the I/O pages, on whichever axis carries the clock
  labels); a block touching an axis end (the s-CPDN3 block in plate order,
  after s-CPDN3e2) is closed against that end too. Rows read **top-down**
  (row 0, l-LNv, at the top); every zero/none **cell** paints RGB
  250,250,250 (the plot background stays default white — Plotly draws its
  background rectangle a few px beyond the axes, which would otherwise show
  as a grey rim beyond the boundary cells), and the axis ranges end exactly
  on the outer cell edges — no padding band beyond the boundary cells, no
  outer frame. The lines are
  recomputed from each plot's own axis labels on every redraw, so transpose,
  re-cluster and reorder keep them on the group boundaries (the page's
  Background control can override the field colour).

## Caveats

- Only FAFB and male-CNS are re-run at ≥1; BANC contributes nothing to
  this folder by design.
- `backend_tables/` holds the staged ≥1 lane tables (≥3 schemas) — its
  `backend_manifest.json` documents the runs behind them.

Reproduce:

```bash
/Users/apple/anaconda3/envs/drocat-4.5.0/bin/python analysis/161_clock_32types_min1_backend.py --stamp v1
/Users/apple/anaconda3/envs/drocat-4.5.0/bin/python analysis/162_clock_32types_fmshared_noBANC_min1.py --stamp v1
```
"""
    (OUT / "README.md").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
