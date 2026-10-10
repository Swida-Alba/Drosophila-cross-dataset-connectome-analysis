#!/usr/bin/env python
"""12 — render the 14 BANC skeletons the transitive route reaches and the direct route does not.

Question: the FAFB-clock -> male-CNS -> BANC composition (the id lane over BANC's
`malecns_match` / `malecns_nblast_match`, `_plan/plan-mcns-clock-route-to-banc.md` §2) yields 79
BANC neurons, 14 of which are absent from the direct FAFB -> BANC pool union (207). The plan's
reading is that those 14 are an optic-lobe look-alike tail rather than clock gain — 0 of them
carry BANC's `circadian_neuron` class. This script renders exactly those 14 so the claim can be
looked at instead of argued.

Nothing is hardcoded: the population, the two lanes and the set difference are recomputed here
from the committed mapper exports and the two neuron indexes, and the script refuses to render
unless the difference is 14 ids that all resolve in the BANC index.

Inputs:  `data/type_mapping/FAFB-to-{MCNS,BANC}/type_mapper_results/mapping_*.csv`
         (pool cells are Python set literals — `ast.literal_eval`, never a comma split),
         `neuron_indexes/{male-cns_v1_0,banc_v888}/neuron_index.parquet` with bodyId read as str.
Outputs: `data/raw/skeleton_profiles/<producer>-<stamp>/BANC/plot-3d_BANC_*/` — the viewer page
         plus `individual_profiles/` PNGs (`--mode per-neuron` gives one layer and one image per
         skeleton, which is the review view; `--mode by-type` overlays same-type neurons into 8
         layers), and
         `records/<date>_<producer>-route-lookalike-scene/{lookalikes.csv,scene_manifest.json,
              record.md,provenance.json}`.

DROCAT side: `visualize_skeleton.VisualizeSkeleton` -> `plot_neurons()` (the scene), then the
module-level `export_individuals_from_html` for the PNGs — 04's route, because `plot_individuals()`
hardcodes a 900x900 viewport. `granularity='body'` is NOT the per-neuron switch: a layer exports as
one trace, so body granularity gave 8 images for 14 neurons (measured); per-neuron means per-layer.
Tube mode: line mode bakes a non-export-quality banner (AGENTS §7).

Usage: python analysis/12_route_lookalike_scene.py [--stamp lookalike2]
       [--mode per-neuron|by-type] [--views front] [--viewport 1200x900]
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

_spec04 = importlib.util.spec_from_file_location(
    "render04_for12", Path(__file__).resolve().parent / "04_export_clock_profiles.py")
p04 = importlib.util.module_from_spec(_spec04)
_spec04.loader.exec_module(p04)

MCNS_CSV = ("data/type_mapping/FAFB-to-MCNS/type_mapper_results/"
            "mapping_flywire_FAFB_v783_male-cns_v1.0_20260928_005147.csv")
BANC_CSV = ("data/type_mapping/FAFB-to-BANC/type_mapper_results/"
            "mapping_flywire_FAFB_v783_banc_v888_20260928_005147.csv")
ADDED_TYPES = ["CB4091", "SMP217"]          # the user's two additions to the route population
DIRECT_POOL = 207                            # measured union over the direct route's pool columns
TRANSITIVE = 79                              # measured id-lane union
EXPECTED = 14                                # TRANSITIVE - DIRECT_POOL
PALLETE = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b",
           "#e377c2", "#7f7f7f", "#bcbd22", "#17becf", "#aec7e8", "#ffbb78"]


def pool(cell) -> set:
    """Mapper pool columns are Python set literals ('{11901, 12254}'); a comma split would
    leave a '}' on the last id of every cell and fake orphan ids."""
    if cell is None or str(cell).strip() in ("", "nan", "None"):
        return set()
    return {str(x) for x in ast.literal_eval(str(cell))}


def content_crop(img, thresh=200, margin=10):
    """Trim a whole-brain render to the neuron's own pixels.

    The exported profile keeps the brain mesh, so a small arbor occupies a few percent of the
    frame; at sheet scale that reads as 'sparse neuron' when it is only 'small in the box'. The
    0.02-alpha mesh sits at 241-255 grey while a skeleton line is 80-200, so the cut is at 200 —
    at 236 the crop caught the mesh outline and every cell came out whole-brain sized.
    """
    g = img.convert("L").point(lambda v: 0 if v > thresh else 255)
    box = g.getbbox()
    if not box:
        return img
    l, t, r, b = box
    w, h = img.size
    return img.crop((max(0, l - margin), max(0, t - margin),
                     min(w, r + margin), min(h, b + margin)))


def build_sheet(pngs, rows_by_id, dest, cols=6, cell_w=900, cell_h=320, view_order=(),
                tight=False):
    """One labelled contact sheet over the per-neuron PNGs — 14 separate files are not a view.

    Cells are grouped **neuron first, then view**, so an arbor that collapses to a line in one
    camera is readable in its neighbour cell rather than being misread as a sparse neuron.

    Captions go through ASCII only: PIL's built-in bitmap font has no glyphs for non-ASCII
    characters and substitutes silently (AGENTS §7, preview typography).
    """
    from PIL import Image, ImageDraw

    def key(p):
        name = p.name
        bid = next((b for b in rows_by_id if b in name), "")
        view = name.split("_")[0]
        return (list(rows_by_id).index(bid) if bid in rows_by_id else 99,
                view_order.index(view) if view in view_order else 99)

    cells = []
    for p in sorted(pngs, key=key):
        bid = next((b for b in rows_by_id if b in p.name), "?")
        view = p.name.split("_")[0]
        info = rows_by_id.get(bid, {})
        label = f"{info.get('banc_type', '?')} / {info.get('banc_Class') or 'no class'}"
        img = Image.open(p).convert("RGBA")
        if tight:
            img = content_crop(img)
        w, h = img.size
        # Fit into the cell box rather than forcing the width: a tight crop of a stub is
        # smaller than the box, and scaling it up to 700 px wide made the sheet 14k tall.
        ratio = min(cell_w / w, cell_h / h)
        img = img.resize((max(1, int(w * ratio)), max(1, int(h * ratio))))
        cell = Image.new("RGBA", (cell_w, cell_h + 22), (255, 255, 255, 255))
        d = ImageDraw.Draw(cell)
        d.text((4, 4), f"{label}  {view}  {bid}", fill=(20, 20, 20, 255))
        cell.alpha_composite(img, ((cell_w - img.width) // 2, 22))
        cells.append(cell)
    wide = max(c.width for c in cells)
    tall = max(c.height for c in cells)
    grid = (len(cells) + cols - 1) // cols
    sheet = Image.new("RGBA", (wide * cols, tall * grid), (255, 255, 255, 255))
    for i, c in enumerate(cells):
        sheet.paste(c, ((i % cols) * wide, (i // cols) * tall))
    dest.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(dest)
    return dest, len(cells), sheet.size


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stamp", default="lookalike2")
    ap.add_argument("--mode", choices=("per-neuron", "by-type"), default="per-neuron",
                    help="per-neuron: one layer per skeleton (14 profile PNGs); "
                         "by-type: one layer per BANC type (8 PNGs, same-type neurons overlap)")
    ap.add_argument("--views", default="front")
    ap.add_argument("--skip-render", action="store_true",
                    help="reuse the newest existing lookalike scene and just rebuild the sheet")
    ap.add_argument("--viewport", default="1200x900")
    ap.add_argument("--scale", type=int, default=2)
    args = ap.parse_args()
    import pandas as pd

    be.use_drocat()
    started = time.time()

    # ---- rebuild the route, then take the difference (no hardcoded ids) ----
    mc = pd.read_csv(be.PROJECT / MCNS_CSV, dtype=str)
    bc = pd.read_csv(be.PROJECT / BANC_CSV, dtype=str)
    mc_pool = set().union(*[pool(c) for c in mc.target_body_ids])
    direct_pool = set().union(*[pool(c) for c in bc.target_body_ids])
    midx = pd.read_parquet(be.DROCAT / "neuron_indexes/male-cns_v1_0/neuron_index.parquet")
    midx["bodyId"] = midx["bodyId"].astype(str)
    pop = mc_pool | set(midx[midx.type.isin(ADDED_TYPES)].bodyId)
    bidx = pd.read_parquet(be.DROCAT / "neuron_indexes/banc_v888/neuron_index.parquet")
    bidx["bodyId"] = bidx["bodyId"].astype(str)
    sm = bidx.malecns_match.astype(str).str.strip()
    sn = bidx.malecns_nblast_match.astype(str).str.strip()
    transitive = set(bidx.loc[sm.isin(pop) | sn.isin(pop), "bodyId"])
    only = sorted(transitive - direct_pool)
    print(f"[12] route pop {len(pop)} | transitive {len(transitive)} | direct pool "
          f"{len(direct_pool)} | route-only {len(only)}")
    for label, want, got in (("transitive", TRANSITIVE, len(transitive)),
                             ("direct pool", DIRECT_POOL, len(direct_pool)),
                             ("route-only", EXPECTED, len(only))):
        if got != want:
            raise SystemExit(f"[12] {label} is {got}, expected {want} — the exports or the "
                             "indexes moved; re-measure the plan before rendering")

    rows = []
    for bid in only:
        r = bidx[bidx.bodyId == bid]
        if len(r) != 1:
            raise SystemExit(f"[12] {bid} matched {len(r)} BANC index rows")
        r = r.iloc[0]
        lane = "+".join(x for x, col in (("curated", sm), ("nblast", sn))
                        if set(bidx.loc[col == bid, "bodyId"]))
        pullers = sorted(set(midx[midx.bodyId.isin({sm[bidx.bodyId == bid].iloc[0],
                                                    sn[bidx.bodyId == bid].iloc[0]})].type.astype(str)))
        rows.append({"banc_bodyId": bid, "banc_type": str(r.type),
                     "banc_Class": str(r["Class"]), "banc_sub_class": str(r["Sub Class"]),
                     "region": str(r.get("region")), "root_region": str(r.get("root_region")),
                     "lane": lane, "pulled_in_by_mcns_types": "|".join(pullers) or "none",
                     "banc_native_clock": str(r["Class"]).lower() == "circadian_neuron"})
    clock = sum(1 for x in rows if x["banc_native_clock"])
    if clock:
        raise SystemExit(f"[12] {clock} of the route-only neurons carry BANC's own "
                         "circadian_neuron class, so this is not a look-alike tail any more — "
                         "re-read the plan's §2 before rendering")
    print(f"[12] {len(rows)} skeletons to render, classes "
          f"{Counter(x['banc_Class'] for x in rows).most_common()}, none circadian_neuron")

    # ---- layers: one per neuron by default, so each skeleton gets its own profile PNG ----
    # `granularity='body'` cannot split them: a layer is exported as ONE trace, so body
    # granularity yields one image per layer (measured: 8 PNGs for 14 neurons). Colour still
    # encodes the BANC type, so a per-neuron scene keeps the type grouping in its palette.
    type_of = {r["banc_bodyId"]: r["banc_type"] for r in rows}
    hue = {t: PALLETE[i % len(PALLETE)] for i, t in enumerate(sorted({r["banc_type"] for r in rows}))}
    if args.mode == "per-neuron":
        labels = [f"{r['banc_type']}"
                  f" ({r['banc_Class']}) · {r['banc_bodyId']}"
                  if r["banc_Class"] not in ("None", "nan", "")
                  else f"{r['banc_type']} · {r['banc_bodyId']}" for r in rows]
        by_label = {l: [r["banc_bodyId"]] for l, r in zip(labels, rows)}
        colors = [hue[type_of[r["banc_bodyId"]]] for r in rows]
        granularity = "legend"
    else:
        labels = sorted({f"{x['banc_type']} ({x['banc_Class']})"
                         if x["banc_Class"] not in ("None", "nan", "")
                         else x["banc_type"] for x in rows})
        by_label = {l: [r["banc_bodyId"] for r in rows
                        if l == (f"{r['banc_type']} ({r['banc_Class']})"
                                 if r["banc_Class"] not in ("None", "nan", "")
                                 else r["banc_type"])] for l in labels}
        colors = [hue[next(t for t in hue if l.startswith(t))] for l in labels]
        granularity = "layer"
    layers = [[int(b) for b in by_label[l]] for l in labels]
    views = [v.strip() for v in args.views.split(",") if v.strip()]
    want_pngs = (len(rows) if args.mode == "per-neuron" else len(labels)) * len(views)

    out_root = be.RAW / "skeleton_profiles" / f"{be.PRODUCER}-{args.stamp}"
    out_dir = out_root / "BANC"
    if args.skip_render:
        scenes = sorted((be.RAW / "skeleton_profiles").glob(
            f"{be.PRODUCER}-lookalike*/BANC/plot-3d_*"))
        if not scenes:
            raise SystemExit("[12] --skip-render, but no lookalike scene folder exists yet")
        page = sorted(scenes[-1].glob("*.html"))[0]
        pngs = sorted(scenes[-1].rglob("individual_profiles/*.png"))
    else:
        out_dir.mkdir(parents=True, exist_ok=True)
        from visualize_skeleton import VisualizeSkeleton

        vs = VisualizeSkeleton(
            dataset="banc_v888", token="", output_dir=str(out_dir),
            neuron_layers=layers, custom_layer_names=labels, neuron_colors=colors,
            legend_mode="layer", skip_synapse=True, neuron_alpha=0.5,
            skeleton_mode="tube", synapse_mode="cone", brain_mesh="native",
            brain_mesh_color=(44, 160, 44, p04.mesh_alpha_for("banc_v888")), vnc_mesh=False,
            mesh_roi=[],
            cache_neurons=True, cache_synapses=True,
            export_views=False, show_fig=False, verbose="simple",
            export_method="webdriver", export_scale=args.scale,
        )
        vs.plot_neurons()
        pages = sorted(out_dir.glob("plot-3d_*/*.html"))
        if not pages:
            raise SystemExit(f"no page HTML under {out_dir} — nothing to export")
        page = pages[-1]
        w, h = (int(v) for v in args.viewport.lower().split("x"))
        from visualize_skeleton import export_individuals_from_html
        export_individuals_from_html(
            str(page), output_dir=str(page.parent / "individual_profiles"),
            granularity=granularity, views=views, scale=args.scale, width=w, height=h,
            auto_crop=True, background_color=None, verbose=True)
        pngs = sorted((page.parent / "individual_profiles").rglob("*.png"))
    print(f"[12] page {page.relative_to(be.PROJECT)} | profile PNGs {len(pngs)} "
          f"({args.mode}, want {want_pngs})")
    if len(pngs) < want_pngs:
        raise SystemExit(f"[12] exported {len(pngs)} PNGs for {want_pngs} — a skeleton fetch "
                         "failed silently; check the log before citing the scene")
    sheets = []
    for tight, tag in ((False, ""), (True, "-tight")):
        sheet, n_cells, size = build_sheet(
            pngs, {r["banc_bodyId"]: r for r in rows},
            be.PROCESSED / f"{be.PRODUCER}-lookalike_sheet-{args.stamp}{tag}.png",
            view_order=views, tight=tight, cell_w=900 if not tight else 700,
            cell_h=320 if not tight else 420)
        sheets.append({"path": str(sheet.relative_to(be.PROJECT)), "cells": n_cells,
                       "pixels": list(size), "tight_crop": tight})
        print(f"[12] sheet {tag or ' (whole-brain)'}: {n_cells} cells {size[0]}x{size[1]} -> "
              f"{sheet.relative_to(be.PROJECT)}")

    # ---- is a "dot" a sparse arbor, or just a camera that sees it edge-on? ----
    # Measured per view: the skeleton's own pixel count and extent (mask < 200 grey, which is the
    # line, not the 0.02-alpha mesh), beside what the index already says about the reconstruction.
    import numpy as np
    from PIL import Image as _Image
    order = [r["banc_bodyId"] for r in rows]
    ext = {b: {} for b in order}
    for p in pngs:
        bid = next((b for b in order if b in p.name), None)
        if bid is None:
            continue
        arr = np.array(_Image.open(p).convert("L"))
        mask = arr < 200
        if mask.any():
            ys, xs = np.nonzero(mask)
            ext[bid][p.name.split("_")[0]] = (int(xs.max() - xs.min() + 1),
                                              int(ys.max() - ys.min() + 1), int(mask.sum()))
        else:
            ext[bid][p.name.split("_")[0]] = (0, 0, 0)
    keep = ["proofread", "status", "connection_count"]
    ext_rows = []
    for r in rows:
        bid = r["banc_bodyId"]
        idx_row = bidx[bidx.bodyId == bid].iloc[0]
        views = {k: v for k, v in ext[bid].items()}
        widest = max((v[0] for v in views.values()), default=0)
        tallest = max((v[1] for v in views.values()), default=0)
        px = sum(v[2] for v in views.values())
        row = {"banc_bodyId": bid, "banc_type": r["banc_type"],
               "banc_Class": r["banc_Class"],
               "views": "|".join(sorted(views)),
               "max_extent_px": f"{widest}x{tallest}", "skeleton_px_sum": px,
               "tiny_in_every_view": bool(views) and max(
                   (min(v[0], v[1]) for v in views.values()), default=999) < 100}
        row.update({k: str(idx_row.get(k)) for k in keep})
        ext_rows.append(row)
    stubs = [x for x in ext_rows if x["tiny_in_every_view"]]
    print(f"[12] extent: {len(stubs)} of {len(ext_rows)} are tiny in EVERY view "
          f"{[x['banc_type'] + '/' + x['banc_bodyId'][-6:] for x in stubs]}")

    rec = be.new_record(f"{be.PRODUCER}-route-lookalike-scene")
    import csv
    for name, data in (("lookalikes.csv", rows), ("render_extent.csv", ext_rows)):
        with open(rec / name, "w", newline="", encoding="utf-8") as fh:
            wr = csv.DictWriter(fh, fieldnames=list(data[0]), lineterminator="\n")
            wr.writeheader()
            wr.writerows(data)
    # Index every look-alike scene this stamp family holds (the by-type overview and the
    # per-neuron view are two views of one claim, not a supersession).
    scenes = sorted((be.RAW / "skeleton_profiles").glob(
        f"{be.PRODUCER}-lookalike*/BANC/plot-3d_*"))
    (rec / "scene_manifest.json").write_text(json.dumps({
        "scenes": [str(s.relative_to(be.PROJECT)) for s in scenes],
        "this_scene": str(page.parent.relative_to(be.PROJECT)),
        "dataset": "banc_v888", "skeleton_mode": "tube", "skip_synapse": True,
        "mode": args.mode, "granularity": granularity,
        "layers": {l: by_label[l] for l in labels},
        "route_only": {"transitive_banc": len(transitive), "direct_pool": len(direct_pool),
                       "difference": len(only), "banc_native_clock_in_difference": clock},
        "views": views, "viewport": args.viewport, "scale": args.scale,
        "contact_sheets": sheets,
        "tiny_in_every_view": [x["banc_bodyId"] for x in stubs],
        "render_extent": ext_rows,
        "pngs": len(pngs), "compute_seconds": round(time.time() - started, 1),
        "files": {f"{s.name}/{p.relative_to(s)}": {"bytes": p.stat().st_size,
                                                   "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
                  for s in scenes for p in sorted(x for x in s.rglob("*") if x.is_file())},
    }, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(rec)
    print(f"[12] record -> {rec.relative_to(be.PROJECT)} | total {time.time() - started:.0f} s")
    print(f"[12] open the scene: {page}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
