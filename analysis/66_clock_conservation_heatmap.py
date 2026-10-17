#!/usr/bin/env python
"""66 — render the clock conservation + transmitter results as per-cell-styled
connection heatmaps, using the heatmap feature filed in
`DROCAT_issue_heatmap_per_cell_style.md` (DROCAT `798c025d`).

Question
    Can ONE connection-matrix heatmap read the tiers at a glance —
      * conservation: **fill** = present in BOTH FAFB and male-CNS, **outline** =
        that connection also appears in BANC; and
      * transmitter: **fill** = the bodyId-grounded transmitter status (agreeing /
        disagreeing / heterogeneous), **outline** = also agreed in BANC.

How
    Drive DROCAT's heatmap directly: `vispath_pkg.VisualizePath(path_file=<edges>)
    .build_network()` then `create_heatmap(cell_fill, cell_outline, fill_scale)`.
    The cross-dataset producer (`comparison_analyzer.visualize_conserved_paths`)
    only styles the all-three-conserved subset, which would make every cell both
    filled and outlined — so this builds the base edge matrix itself from `64`/`65`'s
    tracked tables and supplies the two per-cell maps (keyed by label, the renderer's
    reorder-safe contract).

Inputs
    `data/clock-network/tables/02_conserved_fafb_mcns.csv` (conserved edges +
        `banc_present`), `09_nt_conservation_fafb_mcns.csv` (per-edge transmitter
        `status` + `banc_status`); the label map via `_clock_network_support`.
Outputs
    `data/clock-network/figures/clock_conservation_heatmap_heatmap.html` (value =
        mean(FAFB, male-CNS) synapses, outline BANC) and
        `clock_transmitter_heatmap_heatmap.html` (fill transmitter status, outline
        BANC-agreed) — vispath appends `_heatmap` to `base_filename`;
    `records/<date>_...-clock-conservation-heatmap-<stamp>/`.
Gates
    base edges all within the 21 labels; every fill/outline key names a real
    label pair; each emitted HTML actually carries the outline map (styling was
    applied) and exceeds a byte floor; transmitter fill_scale prices every status
    present (a missing colour would raise in the renderer — pre-checked here).
"""
import argparse
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[0]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
from vispath_pkg import VisualizePath  # noqa: E402

TABLES = cs.TABLES
FIGURES = cs.DELIVERABLE / "figures"

# The colour tiers the renderer will price (transmitter page).
TRANSMITTER_SCALE = {"agreeing": "#2ca02c",             # both sides consistent + same
                     "disagreeing": "#ff7f0e",          # both consistent, different NT
                     "heterogeneous": "#b0b0b0"}        # a side not 100% consistent


def _load_edges(csv_path, weight_col):
    d = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
    out = pd.DataFrame({"source": d["source"].str.strip(),
                        "target": d["target"].str.strip()})
    if weight_col and weight_col in d.columns:
        out["weight"] = pd.to_numeric(d[weight_col], errors="coerce").fillna(0)
    else:
        out["weight"] = 1
    return d, out


def render(base_df, cell_fill, cell_outline, fill_scale, name, log):
    # label-set gate: every map key must name a real 21-label pair we drew
    present = set(zip(base_df["source"], base_df["target"]))
    all_labels = set(base_df["source"]) | set(base_df["target"])
    if all_labels - cs.CLOCK_TYPE_SET:
        cs.fail(f"{name}: base edges outside the 21 labels: "
                f"{sorted(all_labels - cs.CLOCK_TYPE_SET)[:6]}")
    for key in list(cell_fill) + list(cell_outline):
        if key[0] not in cs.CLOCK_TYPE_SET or key[1] not in cs.CLOCK_TYPE_SET:
            cs.fail(f"{name}: style key {key} names a non-clock label")
    # transmitter fill must price every category present or the renderer raises
    cats = {str(v) for v in cell_fill.values()}
    missing = cats - {str(k) for k in fill_scale}
    if missing:
        cs.fail(f"{name}: fill categories with no colour in scale: {sorted(missing)}")
    log(f"[66] {name}: {len(present)} edges, {len(cell_fill)} filled, "
        f"{len(cell_outline)} outlined")
    FIGURES.mkdir(parents=True, exist_ok=True)
    vp = VisualizePath(path_file=base_df, output_folder=str(FIGURES),
                       showfig=False, verbose=False)
    vp.base_filename = name
    vp.build_network()
    out = vp.create_heatmap(cell_fill=cell_fill, cell_outline=cell_outline,
                            fill_scale=fill_scale)
    out = Path(out) if out else None
    if not (out and out.is_file() and out.stat().st_size > 200_000):
        cs.fail(f"{name}: heatmap not written / too small: {out}")
    html = out.read_text(encoding="utf-8")
    if "cellOutlineMap" not in html:
        cs.fail(f"{name}: emitted page lacks the outline map (styling not applied)")
    log(f"[66]   wrote {out.relative_to(be.PROJECT)} ({out.stat().st_size:,} bytes)")
    return str(out.relative_to(be.PROJECT))


def main():
    ap = argparse.ArgumentParser(description="66 conservation/transmitter heatmap")
    ap.add_argument("--stamp", default=f"{datetime.now():%Y%m%d_%H%M%S}")
    ap.add_argument("--no-transmitter", action="store_true")
    args = ap.parse_args()
    log = lambda *a: print(*a, flush=True)  # noqa: E731

    log(f"[66] clock conservation heatmap — {datetime.now():%Y-%m-%d %H:%M:%S} "
        f"stamp={args.stamp}")
    cs.gate_label_map(log=log)

    figures = {}

    # (1) conservation: a NORMAL value heatmap — colour = the MEAN of the FAFB and
    # male-CNS synapse counts over the 174 conserved edges, outline = also present
    # in BANC. No categorical fill on this page (the user wants value-as-colour;
    # the discrete conserved/not recolor read as an inset/margin artifact).
    d02, edges02 = _load_edges(TABLES / "02_conserved_fafb_mcns.csv", "fafb_weight")
    fb = pd.to_numeric(d02["fafb_weight"], errors="coerce").fillna(0)
    mb = pd.to_numeric(d02["mcns_weight"], errors="coerce").fillna(0)
    edges02["weight"] = (fb + mb) / 2.0
    outline02 = {(str(r['source']).strip(), str(r['target']).strip()): True
                 for _, r in d02.iterrows() if str(r['banc_present']).strip() == "1"}
    figures["conservation"] = render(
        edges02, {}, outline02, {}, "clock_conservation_heatmap", log)

    # (2) transmitter: fill = status, outline = BANC agreed across all.
    if not args.no_transmitter:
        d09, edges09 = _load_edges(TABLES / "09_nt_conservation_fafb_mcns.csv", None)
        fill09 = {}
        outline09 = {}
        statuses = set()
        for _, r in d09.iterrows():
            key = (str(r["source"]).strip(), str(r["target"]).strip())
            st = str(r["status"]).strip()
            fill09[key] = st
            statuses.add(st)
            if str(r.get("banc_status", "")).strip() == "agreeing":
                outline09[key] = True
        figures["transmitter"] = render(
            edges09, fill09, outline09, TRANSMITTER_SCALE,
            "clock_transmitter_heatmap", log)

    topic = f"{be.PRODUCER}-clock-conservation-heatmap-{args.stamp}"
    manifest = {
        "script": "analysis/66_clock_conservation_heatmap.py",
        "backend": "vispath_pkg.VisualizePath.build_network()+create_heatmap("
                   "cell_fill, cell_outline, fill_scale) — DROCAT per-cell style "
                   "API (DROCAT_issue_heatmap_per_cell_style.md, commit 798c025d)",
        "operation": "66 — conservation + transmitter connection heatmaps",
        "stamp": args.stamp,
        "inputs": {"02": str((TABLES / '02_conserved_fafb_mcns.csv').relative_to(be.PROJECT)),
                   "09": str((TABLES / '09_nt_conservation_fafb_mcns.csv').relative_to(be.PROJECT))},
        "figures": figures,
        "encoding": {
            "conservation": "colour = mean(FAFB, male-CNS) synapse count over the "
                            "174 conserved edges (a normal value heatmap); outline "
                            "= also present in BANC",
            "transmitter": "fill = bodyId transmitter status (agreeing/disagreeing/"
                           "heterogeneous); outline = BANC agreed across all",
        },
        "counts": {"conserved_edges": len(d02), "banc_outlined": len(outline02),
                   "transmitter_edges": None if args.no_transmitter else len(d09)},
        "gates": [
            "label map re-pivots (242/245/198, 685 unique)",
            "base edges + every style key inside the 21 clock labels",
            "every fill category priced by its scale (no silent grey)",
            "each emitted HTML carries cellOutlineMap and exceeds the byte floor",
        ],
    }
    record_md = [
        f"# 66 — clock conservation + transmitter heatmaps  ({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Render the conservation tiers and the transmitter agreement "
        "as connection heatmaps using DROCAT's new per-cell fill+outline API.",
        "**Script.** `analysis/66_clock_conservation_heatmap.py`.",
        "**Backend.** `vispath_pkg.VisualizePath(...).build_network().create_heatmap("
        "cell_fill, cell_outline, fill_scale)` — the feature requested in "
        "`DROCAT_issue_heatmap_per_cell_style.md`, shipped in DROCAT `798c025d`.",
        "**Why direct, not the analyzer producer:** `visualize_conserved_paths` "
        "styles only the all-3-conserved subset (every cell would be filled AND "
        "outlined); this builds the conserved/transmitter base from `64`/`65`'s "
        "tracked tables and supplies the maps itself.",
        "",
        "**Figures.**",
        f"- conservation: `{figures['conservation']}` — a normal value heatmap, "
        f"colour = mean(FAFB, male-CNS) synapse count over the 174 conserved "
        f"edges; **outline = also in BANC ({len(outline02)}/174)**.",
    ]
    if "transmitter" in figures:
        record_md.append(
            f"- transmitter: `{figures['transmitter']}` — fill = transmitter status "
            "(agreeing 114 / disagreeing 22 / heterogeneous 38), outline = BANC agreed.")
    record_md += [
        "",
        "**Reproduce.** `DROOT=<drocat>; PYTHONNOUSERSITE=1 "
        "PYTHONPATH=\"$DROOT/src:$DROOT:$DROOT/vispath-subproject/src\" "
        "<env py> analysis/66_clock_conservation_heatmap.py`.",
    ]
    record = cs.write_record(topic, manifest, record_md_lines=record_md)
    log(f"[66] record: {record}")
    log("[66] ALL GATES GREEN")


if __name__ == "__main__":
    main()
