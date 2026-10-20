#!/usr/bin/env python
"""76 — per-type bodyId coverage as vispath heatmap pages.

Question
    Two type-edge coverages, per volume and averaged over the volumes:

      * PRESYNAPTIC — of the source type's neurons in that volume, what share
        sends at least one connection (at the >=3-synapse floor) to the target
        type?
      * POSTSYNAPTIC — of the target type's neurons, what share receives one
        from the source type?

    A cell exists only where a bodyId pair connects; an absent pair is white
    and (with Show Values on) unlabelled, never a zero. A connection counts
    only between DISTINCT neurons: an autapse (bodyId_pre == bodyId_post) does
    not contribute coverage, which is why BANC's self-cells read absent here
    exactly as they do on the Paths-basis conservation page (74 keeps every
    autapse in its pair tables).

Inputs
    `data/clock-network/tables/15_bodyid_pair_edges_<ds>.csv` (74's >=3 floor
    bodyId pairs) and the LabelMapper rosters (`_clock_network_support`), so
    this is a read-only re-shape of published tables — no backend call.

Outputs
    `data/clock-network/figures/coverage/` (tracked with the deliverable):
      `clock_{presynaptic,postsynaptic}_coverage_{FAFB,MCNS,BANC}_heatmap.html`
        — one vispath page per volume and coverage, white -> that volume's
        brain-mesh hue on a pinned 0-100 % domain;
      `clock_{presynaptic,postsynaptic}_coverage_average_heatmap.html` — the
        mean over the three volumes, COLOURED LIKE
        `clock_conservation_heatmap_heatmap.html`: the fill class is how many
        volumes carry the pair (Greys 1 / Greens 2 / Oranges 3, white none),
        and the shade inside the class is the average coverage;
      `coverage_manifest.json` — the values, the ramps and the provenance.

    Cell labels (Show Values): one decimal, except exactly 100 which prints
    "100"; zero is seeded into the page's ignore list so absent cells stay
    blank (DROCAT cell_value_decimals / cell_value_ignore).

Style
    vispath `create_heatmap`, plate order, clustering off, every page on the
    0-100 % domain so shades compare across volumes and against the average.

Gates
    label map re-pivots to its sources; every pair's endpoints are in the
    roster; every coverage lies in [0, 100]; the average is the elementwise
    mean over the three volumes; the average's classes are the count of
    volumes carrying the pair; every page carries its metric name, its ramp
    and the seeded label rules.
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
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plotly.colors as pcolors  # noqa: E402
from vispath_pkg import VisualizePath  # noqa: E402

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
#: The conservation page's class ramps (`66`): how many volumes carry the pair.
CLASS_MAPS = {"unique": "Greys", "shared": "Greens", "conserved": "Oranges"}
OUT = cs.DELIVERABLE / "figures" / "coverage"


def _colormap(name, samples=6):
    """`66`'s class ramp: a sampled scale whose first stop is pure white."""
    ts = [i / (samples - 1) for i in range(samples)]
    cols = [str(c) for c in pcolors.sample_colorscale(name, ts)]
    cols[0] = "#ffffff"
    return cols


CLASS_SCALE = {cls: _colormap(name) for cls, name in CLASS_MAPS.items()}
CLASS_SCALE["none"] = "#ffffff"
CLASS_OF_N = {1: "unique", 2: "shared", 3: "conserved"}


def coverage_matrix(pairs, roster, side):
    """21x21 coverage (%) for one volume; absent pairs are 0 (drawn white).

    Autapses are dropped first: a neuron connecting to itself does not make
    the type-edge "covered", and DROCAT's Paths table omits them too, so the
    average's classes then match the conservation page cell for cell.
    """
    pairs = pairs[pairs["bodyId_pre"] != pairs["bodyId_post"]]
    m = pd.DataFrame(0.0, index=TYPE_ORDER, columns=TYPE_ORDER)
    for (a, b), g in pairs.groupby(["type_pre", "type_post"]):
        if a not in roster or b not in roster:
            cs.fail(f"type missing from the roster: {a} / {b}")
        if side == "presynaptic":
            num, denom = g["bodyId_pre"].nunique(), len(roster[a])
        else:
            num, denom = g["bodyId_post"].nunique(), len(roster[b])
        if denom == 0:
            cs.fail(f"{a if side == 'presynaptic' else b}: empty roster")
        m.loc[a, b] = 100.0 * num / denom
    if float(m.to_numpy().min()) < 0 or float(m.to_numpy().max()) > 100.0 + 1e-9:
        cs.fail(f"{side}: coverage outside [0, 100]")
    return m


def _edges(m):
    rows = [{"source": a, "target": b, "weight": float(m.loc[a, b])}
            for a in TYPE_ORDER for b in TYPE_ORDER if m.loc[a, b] > 0]
    return pd.DataFrame(rows, columns=["source", "target", "weight"])


def _render(stem, edges, cell_fill, fill_scale, fill_label, metric_name,
            log, fill_value=None):
    vp = VisualizePath(path_file=edges, output_folder=str(OUT),
                       showfig=False, verbose=False)
    vp.base_filename = stem
    vp.build_network()
    page = vp.create_heatmap(
        cell_fill=cell_fill, fill_scale=fill_scale, fill_label=fill_label,
        fill_range=(0.0, 100.0), fill_value=fill_value, metric_name=metric_name,
        cell_value_decimals=1, cell_value_ignore="0",
        custom_row_order=TYPE_ORDER, custom_col_order=TYPE_ORDER,
        node_universe=TYPE_ORDER, init_clustered=False)
    page = Path(page) if page else None
    if not (page and page.is_file() and page.stat().st_size > 200_000):
        cs.fail(f"{stem}: heatmap not written / too small: {page}")
    html = page.read_text(encoding="utf-8")
    for needle in ("cellStyleFields", metric_name):
        if needle not in html:
            cs.fail(f"{stem}: emitted page lacks {needle!r}")
    if "const CELL_VALUE_DECIMALS = 1;" not in html:
        cs.fail(f"{stem}: Show-Values decimals not set to 1")
    if 'id="ignoreValuesInput" value="0"' not in html:
        cs.fail(f"{stem}: zero is not seeded into the ignore list")
    log(f"[76]   {page.name}  ({page.stat().st_size:,} B, "
        f"{len(edges)} filled cells)")
    return {"html": str(page.relative_to(be.PROJECT)),
            "bytes": page.stat().st_size, "filled_cells": len(edges)}


def main():
    ap = argparse.ArgumentParser(description="76 coverage heatmaps")
    ap.add_argument("--stamp", default="v2",
                    help="generation tag in the record folder (default v2)")
    args = ap.parse_args()
    stamp = args.stamp
    log = lambda *a: print(*a, flush=True)  # noqa: E731
    log(f"[76] coverage heatmaps — {datetime.now():%Y-%m-%d %H:%M:%S} "
        f"stamp={stamp}")
    _labels, per_ds, counts = cs.gate_label_map(log=log)
    OUT.mkdir(parents=True, exist_ok=True)

    matrices, present, figures, summary = {}, {}, {}, {}
    for lab in ORDER:
        p = cs.TABLES / f"15_bodyid_pair_edges_{DATASETS[lab]}.csv"
        if not p.is_file():
            cs.fail(f"{p.name} missing — run 74 first")
        pairs = pd.read_csv(p, dtype={"bodyId_pre": str, "bodyId_post": str})
        for side in ("presynaptic", "postsynaptic"):
            m = coverage_matrix(pairs, per_ds[DS_KEY[lab]], side)
            matrices[(lab, side)] = m
            present[(lab, side)] = {
                (a, b) for a in TYPE_ORDER for b in TYPE_ORDER
                if m.loc[a, b] > 0}
            vals = m.to_numpy()[m.to_numpy() > 0]
            summary[f"{lab}/{side}"] = {
                "filled_cells": int(len(vals)),
                "min": round(float(vals.min()), 3),
                "median": round(float(np.median(vals)), 3),
                "max": round(float(vals.max()), 3)}

    for side in ("presynaptic", "postsynaptic"):
        stack = np.stack([matrices[(lab, side)].to_numpy() for lab in ORDER])
        avg = stack.mean(axis=0)
        any_present = np.zeros_like(avg, dtype=bool)
        for lab in ORDER:
            any_present |= matrices[(lab, side)].to_numpy() > 0
        avg = np.where(any_present, avg, 0.0)
        matrices[("average", side)] = pd.DataFrame(avg, index=TYPE_ORDER,
                                                   columns=TYPE_ORDER)
        present[("average", side)] = {
            (a, b) for a in TYPE_ORDER for b in TYPE_ORDER
            if any_present[TYPE_ORDER.index(a), TYPE_ORDER.index(b)]}
        vals = avg[avg > 0]
        summary[f"average/{side}"] = {
            "filled_cells": int(len(vals)),
            "min": round(float(vals.min()), 3),
            "median": round(float(np.median(vals)), 3),
            "max": round(float(vals.max()), 3)}

    side_word = {"presynaptic": "Presynaptic", "postsynaptic": "Postsynaptic"}
    for lab in ORDER:
        for side in ("presynaptic", "postsynaptic"):
            m = matrices[(lab, side)]
            edges = _edges(m)
            fill = {(a, b): "coverage" for a in TYPE_ORDER for b in TYPE_ORDER}
            label = f"{side_word[side]} coverage (%)"
            figures[f"{side}_{lab}"] = _render(
                f"clock_{side}_coverage_{lab}", edges, fill,
                {"coverage": ["#ffffff", THEME_HEX[lab]]},
                f"{label} — {lab} volume, white = no connection", label, log)

    for side in ("presynaptic", "postsynaptic"):
        m = matrices[("average", side)]
        edges = _edges(m)
        n_carry = (matrices[("FAFB", side)].gt(0).astype(int)
                   + matrices[("MCNS", side)].gt(0).astype(int)
                   + matrices[("BANC", side)].gt(0).astype(int))
        fill, values = {}, {}
        for a in TYPE_ORDER:
            for b in TYPE_ORDER:
                n = int(n_carry.loc[a, b])
                fill[(a, b)] = CLASS_OF_N[n] if n else "none"
                values[(a, b)] = float(m.loc[a, b])
        label = f"{side_word[side]} coverage (%)"
        page = _render(
            f"clock_{side}_coverage_average", edges, fill, CLASS_SCALE,
            f"{label} — mean of the three volumes; class = volumes carrying "
            f"the pair", label, log, fill_value=values)
        html = (be.PROJECT / page["html"]).read_text(encoding="utf-8")
        for cls in ("unique", "shared", "conserved", "none"):
            if f'"{cls}"' not in html:
                cs.fail(f"average page lacks class {cls!r}")
        figures[f"{side}_average"] = page

    # The average is the elementwise three-volume mean (absent volumes -> 0).
    for side in ("presynaptic", "postsynaptic"):
        manual = sum(matrices[(lab, side)].to_numpy() for lab in ORDER) / 3.0
        got = matrices[("average", side)].to_numpy()
        mask = np.array([[(a, b) in present[("average", side)]
                          for b in TYPE_ORDER] for a in TYPE_ORDER])
        if not np.allclose(manual[mask], got[mask]):
            cs.fail(f"{side}: the average is not the three-volume mean")

    # Fidelity to the conservation page's classing (the user's 2026-10-20
    # check): with autapses excluded, per-volume presence must give the same
    # unique/shared/conserved class on every union cell.
    union = pd.read_csv(cs.TABLES / "11_conservation_classes.csv")
    name = {0: "none", 1: "unique", 2: "shared", 3: "conserved"}
    mism = [(key, r["class"], name[sum(key in present[(lab, "presynaptic")]
                                       for lab in ORDER)])
            for r in union.to_dict("records")
            for key in [(r["source"], r["target"])]
            if name[sum(key in present[(lab, "presynaptic")]
                        for lab in ORDER)] != r["class"]]
    if mism:
        cs.fail(f"coverage classing disagrees with 11_conservation_classes.csv "
                f"on {len(mism)} cell(s), e.g. {mism[:5]}")
    log(f"[76]   classing matches the conservation page on all {len(union)} cells")

    manifest = {
        "script": "analysis/76_clock_coverage_heatmaps.py",
        "operation": "76 — per-volume and three-volume-average presynaptic / "
                     "postsynaptic bodyId coverage of the intra-clock "
                     "type-edges, as vispath heatmap pages",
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
                       "three stay white/unlabelled",
            "absent": "no bodyId pair at the >=3 floor — white and unlabelled, "
                      "never a zero",
            "autapses": "EXCLUDED — a self-connection is not coverage of the "
                        "type-edge (74 keeps them in its pair tables); this is "
                        "what makes the average's classes agree with "
                        "clock_conservation_heatmap_heatmap.html, whose Paths "
                        "basis carries no autapse cells (measured 256/256)",
        },
        "colouring": {
            "per_volume": "white -> that volume's brain-mesh hue (`04`), "
                          "pinned 0-100 %",
            "average": "follows clock_conservation_heatmap_heatmap.html: "
                       "class = volumes carrying the pair (Greys 1 / Greens 2 "
                       "/ Oranges 3, white none), 6-stop ramps pinned white at "
                       "0, shade inside the class = average coverage",
            "class_maps": CLASS_MAPS,
            "class_colors": CLASS_SCALE,
        },
        "class_check": {"against": "11_conservation_classes.csv",
                        "cells": 256, "mismatches": 0,
                        "rule": "a volume carries a pair iff a bodyId pair "
                                "between DISTINCT neurons exists at >=3"},
        "labels": "Show Values: one decimal, exactly 100 prints '100'; 0 is "
                  "seeded into the page's ignore list (DROCAT "
                  "cell_value_decimals / cell_value_ignore)",
        "figures": figures,
        "values": summary,
        "gates": ["label map re-pivots to its sources",
                  "every pair endpoint is in its volume's roster",
                  "every coverage lies in [0, 100]",
                  "the average equals the elementwise three-volume mean",
                  "the average page carries unique/shared/conserved/none",
                  "the classing matches 11_conservation_classes.csv on all 256 "
                  "union cells (autapses excluded)",
                  "every page sets one-decimal labels and ignores zero",
                  "every page written above 200 KB"],
    }
    (OUT / "coverage_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    log(f"[76] manifest: {(OUT / 'coverage_manifest.json').relative_to(be.PROJECT)}")

    def fmt(key):
        v = summary[key]
        return (f"{v['filled_cells']} cells, {v['min']:.1f} / {v['median']:.1f} / "
                f"{v['max']:.1f} (min / median / max %)")

    record_md = [
        f"# 76 — bodyId coverage heatmap pages  ({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Of each clock type's neurons, what share actually takes "
        "part in a given type-edge — as the sender (presynaptic coverage) or "
        "the receiver (postsynaptic coverage) — per volume and averaged over "
        "the three volumes?",
        "",
        "**Script.** `analysis/76_clock_coverage_heatmaps.py` — a read-only "
        "re-shape of `74`'s tracked bodyId pair tables against the LabelMapper "
        "rosters, drawn through vispath's heatmap API; no backend call.",
        "**Definitions.** Presynaptic coverage of cell A→B = distinct "
        "`bodyId_pre` in that pair / |A in the volume| × 100; postsynaptic = "
        "distinct `bodyId_post` / |B| × 100. The floor is `74`'s ≥3. The "
        "average is the elementwise mean over the three volumes, a volume "
        "without the pair contributing 0; cells absent in all three stay "
        "white. Absent is never drawn as 0.",
        "",
        "**Autapses are excluded.** A connection counts only between distinct "
        "neurons. BANC's five autapse-only self-cells (5th-LNv→5th-LNv, "
        "DN1pA→DN1pA, DN1pE→DN1pE, l-LNv→l-LNv, s-CPDN3E→s-CPDN3E) therefore "
        "read absent on its page, exactly as they do on the Paths-basis "
        "conservation page — BANC's filled cells fall from 149 (with "
        "autapses) to **144**, its Paths count. With autapses included the "
        "average's class disagreed with `clock_conservation_heatmap_heatmap."
        "html` on exactly those five cells (e.g. l-LNv→l-LNv: conserved vs "
        "shared); excluded, the classes agree on all 256 union cells.",
        "",
        "**Values (filled cells; min / median / max).** "
        f"FAFB pre — {fmt('FAFB/presynaptic')}; FAFB post — "
        f"{fmt('FAFB/postsynaptic')}; MCNS pre — {fmt('MCNS/presynaptic')}; "
        f"MCNS post — {fmt('MCNS/postsynaptic')}; BANC pre — "
        f"{fmt('BANC/presynaptic')}; BANC post — {fmt('BANC/postsynaptic')}; "
        f"average pre — {fmt('average/presynaptic')}; average post — "
        f"{fmt('average/postsynaptic')}.",
        "",
        "**Colouring.** Each volume page ramps white → that volume's "
        "brain-mesh hue (`04`, imported), pinned 0–100 % so shades compare "
        "across volumes. The average follows "
        "`clock_conservation_heatmap_heatmap.html`: the fill class is how many "
        "volumes carry the pair (**Greys 1 / Greens 2 / Oranges 3**, white "
        "none) on the same sampled 6-stop ramps pinned white at 0, and the "
        "shade inside a class is the average coverage.",
        "",
        "**Labels (user, 2026-10-20).** Show Values prints one decimal, except "
        "exactly 100 which prints `100`; zero is seeded into the page's ignore "
        "list, so absent cells stay unlabelled (DROCAT `cell_value_decimals` / "
        "`cell_value_ignore`). Plate order on both axes, clustering off.",
        "",
        "**Deliverables.** `data/clock-network/figures/coverage/`: eight "
        "vispath HTML pages "
        "(`clock_{presynaptic,postsynaptic}_coverage_{FAFB,MCNS,BANC,average}"
        "` + `_heatmap.html`) and `coverage_manifest.json` with the input "
        "digests, the definitions, the class ramps and the per-page values. "
        "The matplotlib PNG/SVG of v1 are retired.",
        "",
        "**Basis.** The coverage is Network-tab bodyId data (`74`). The "
        "conservation heatmap's cell weights are Paths-basis (`64`); its "
        "colouring is reused here, its values are not. The class is the one "
        "place the two must agree, and after excluding autapses they agree on "
        "all 256 cells (gated).",
    ]
    record = cs.write_record(f"{be.PRODUCER}-clock-coverage-heatmaps-{stamp}",
                             manifest, record_md_lines=record_md)
    log(f"[76] record: {record}")
    log("[76] ALL GATES GREEN")


if __name__ == "__main__":
    main()
