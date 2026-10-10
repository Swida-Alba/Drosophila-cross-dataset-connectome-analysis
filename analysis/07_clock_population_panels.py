#!/usr/bin/env python
"""07: the clock population in one panel per volume, added as a new deck page.

Question
    The plate shows each of the 21 §0 clock types on its own row. What does the whole
    population look like in each volume at once?

Inputs
    ``data/processed/<producer>-clock_profile_groups.json`` (from 03), the newest
    ``records/*clock-profile-plate-*/plate_manifest.json`` (from 05, for the crop box
    and the stamp whose plate cells are the scale reference), and the saved deck
    itself (page 1's picture boxes).

Outputs
    ``data/raw/skeleton_profiles/<producer>-population-<stamp>/<COL>/`` — the whole
    scene page, its 3200x1800 profile, and the plate-fitted ``<COL>.png`` panel — a
    new LAST page on ``figures/<producer>-clock_profile_plate.pptx``, its preview
    ``figures/<producer>-clock_profile_plate_<n>.png``, and
    ``records/<date>_<producer>-clock-population-<stamp>/{run_manifest.json,
    provenance.json}``.

Same scale, by construction and then measured
    The panel comes from the SAME call 04 uses (``export_individuals_from_html``,
    granularity 'legend', 1600x900 at scale 2, auto_crop off), from a page whose 21
    layers all carry ONE legend name: at 'legend' granularity the profile key is the
    trace label, so the layers collapse into a single profile that still draws every
    neuron in its own colour. Same exporter, viewport, camera and mesh means the scene
    lands on the same pixels as the plate's cells, so the plate's own crop box (plus
    05's CROP_MARGIN) reproduces its framing exactly. The script then measures the
    drawn extent in the panel and in a plate cell with a threshold low enough to see a
    0.02 tint, and a mismatch over 6 px aborts the page.

Why not the aggregate export
    ``VisualizeSkeleton(export_views=['front'])`` does write a whole-scene PNG, but at
    a viewport pinned to 1200x900, and an all-neurons scene has a different data box
    from a per-type one — measured against a plate cell it came out a NON-uniform
    rescale (x 0.534 against y 0.412), which is not the plate's scale at a different
    zoom. ``export_png_webdriver()`` cannot be used at all: it waits for an element of
    class ``plotly`` while DROCAT's own pages carry ``plotly-graph-div``, so it times
    out on every page the toolkit writes.
"""

import argparse
import importlib.util
import json
import sys
import time
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

_SPEC = importlib.util.spec_from_file_location(
    "plate05", be.ANALYSIS / "05_profile_plate_pptx.py")
p05 = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(p05)   # reuse its crop/bbox/geometry gates, no duplication

_SPEC04 = importlib.util.spec_from_file_location(
    "render04", be.ANALYSIS / "04_export_clock_profiles.py")
p04 = importlib.util.module_from_spec(_SPEC04)
_SPEC04.loader.exec_module(p04)  # the palette, hues and rgba() the plate was built with

POP_NAME = "clock population"
MESH_THRESHOLD = 3   # the outline sits 4-19 levels off white at 04.MESH_ALPHA; 05's 12 misses it


def outline_bbox(image):
    """Extent of everything drawn, including the faint brain outline."""
    from PIL import ImageChops
    bg = Image.new("RGB", image.size, image.getpixel((1, 1)))
    diff = ImageChops.difference(image.convert("RGB"), bg).convert("L")
    return diff.point(lambda v: 255 if v > MESH_THRESHOLD else 0).getbbox()


def newest_plate_manifest():
    candidates = sorted(be.RECORDS.glob("*clock-profile-plate-*/plate_manifest.json"))
    if not candidates:
        raise SystemExit("[07] no plate manifest in records/ — run 05 first")
    return candidates[-1], json.loads(candidates[-1].read_text(encoding="utf-8"))


def page1_boxes(deck):
    """Per-column (left, width, height) in mm, measured from the plate's first page."""
    from pptx import Presentation
    from pptx.util import Emu

    prs = Presentation(str(deck))
    pics = [s for s in prs.slides[0].shapes if s.shape_type == 13]
    lefts = sorted({round(Emu(p.left).mm, 2) for p in pics})
    if len(lefts) < len(p05.COLUMNS):
        raise SystemExit(f"[07] page 1 has {len(lefts)} column positions, expected "
                         f"{len(p05.COLUMNS)} — run 05 first")
    boxes = {}
    for column, left in zip(p05.COLUMNS, lefts):
        same = [p for p in pics if abs(round(Emu(p.left).mm, 2) - left) < 0.2]
        boxes[column] = {"left_mm": left,
                         "w_mm": max(round(Emu(p.width).mm, 2) for p in same),
                         "h_mm": max(round(Emu(p.height).mm, 2) for p in same)}
    return boxes


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--neuron-alpha", type=float, default=0.2,
                    help="0.2 for the overlay (the plate's per-type cells use 0.5)")
    ap.add_argument("--viewport", default="1600x900",
                    help="must stay 1600x900: that is the frame 04 rendered the plate "
                         "cells into, and the plate's crop box is in its pixels")
    ap.add_argument("--export-scale", type=int, default=2)
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--columns", default=",".join(p05.COLUMNS))
    ap.add_argument("--no-page", action="store_true",
                    help="render and gate the panels without touching the deck")
    args = ap.parse_args()

    groups = json.loads((be.PROCESSED / f"{be.PRODUCER}-clock_profile_groups.json")
                        .read_text(encoding="utf-8"))["groups"]
    types = sorted(groups)
    plate_path, plate = newest_plate_manifest()
    bounds = {c: plate["columns"][c]["unified_crop_bounds"] for c in p05.COLUMNS}
    cells_dir = be.PROCESSED / f"{be.PRODUCER}-plate_cells_{plate.get('stamp', '')}"
    ref_cell = {c: sorted(cells_dir.glob(f"{c}_*.png")) for c in p05.COLUMNS}
    if not all(ref_cell.values()):
        raise SystemExit(f"[07] {cells_dir} holds no plate cells — run 05 --stamp "
                         f"{plate.get('stamp')} first; they are the scale reference")
    deck = be.FIGURES / f"{be.PRODUCER}-clock_profile_plate.pptx"
    if not args.no_page and not deck.is_file():
        raise SystemExit(f"[07] {deck} missing — run 05 first")

    # the same curated map the plate cells were rendered with — two sources of a type's colour is
    # how page 1 and page 2 would start disagreeing about what DN1pC looks like
    color_of = p04.load_palette(types)
    view_w, view_h = (int(v) for v in args.viewport.lower().split("x"))
    out_root = be.RAW / "skeleton_profiles" / f"{be.PRODUCER}-population-{args.stamp}"
    be.use_drocat()
    from visualize_skeleton import VisualizeSkeleton, export_individuals_from_html

    run = {"stamp": args.stamp, "neuron_alpha": args.neuron_alpha,
           "viewport": args.viewport, "export_scale": args.export_scale,
           "legend_name": POP_NAME,
           "plate_manifest": str(plate_path.relative_to(be.PROJECT)),
           "plate_cells": str(cells_dir), "crop_bounds": bounds, "columns": {}}

    for column in [c.strip() for c in args.columns.split(",") if c.strip()]:
        dataset, key = p04.COLUMN_OF_DATASET[column]
        named = [t for t in types if groups[t][key]]
        layers = [[int(b) for b in groups[t][key]] for t in named]
        out_dir = out_root / column
        out_dir.mkdir(parents=True, exist_ok=True)
        kwargs = dict(
            dataset=dataset, token="", output_dir=str(out_dir),
            neuron_layers=layers, custom_layer_names=[POP_NAME] * len(layers),
            neuron_colors=[color_of[t] for t in named],
            legend_mode="layer", skip_synapse=True, neuron_alpha=args.neuron_alpha,
            skeleton_mode="tube", synapse_mode="cone", brain_mesh="native",
            brain_mesh_color=p04.rgba(p04.BRAIN_MESH_HEX[column], p04.mesh_alpha(column)),
            vnc_mesh=False, mesh_roi=[], cache_neurons=True, cache_synapses=True,
            export_views=False, show_fig=False, verbose="simple",
            export_method="webdriver", export_scale=args.export_scale)
        n = sum(len(l) for l in layers)
        print(f"[07] {column} ({dataset}): {len(layers)} layers -> one profile "
              f"{POP_NAME!r}, {n} neurons, alpha {args.neuron_alpha}")
        t0 = time.time()
        VisualizeSkeleton(**kwargs).plot_neurons()
        pages = sorted(out_dir.glob("plot-3d_*/*.html"))
        if not pages:
            raise SystemExit(f"[07] {column}: no page HTML under {out_dir}")
        # Exactly one PNG is the proof the 21 layers collapsed into one legend
        # entry; the exporter sanitizes the label, so match on the count, not name.
        src_dir = out_dir / "profiles"
        export_individuals_from_html(str(pages[-1]), output_dir=str(src_dir),
                                     granularity="legend", views=["front"],
                                     scale=args.export_scale, width=view_w,
                                     height=view_h, auto_crop=False, verbose=False)
        wrote = sorted(src_dir.glob("*.png")) if src_dir.is_dir() else []
        if len(wrote) != 1:
            raise SystemExit(f"[07] {column}: expected ONE profile for {POP_NAME!r}, "
                             f"the exporter wrote {len(wrote)}: "
                             f"{[p.name for p in wrote][:6]}")
        whole = wrote[0]
        with Image.open(whole) as im:
            if list(im.size) != [view_w * args.export_scale,
                                 view_h * args.export_scale]:
                raise SystemExit(f"[07] {column}: profile is {im.size}, expected "
                                 f"{[view_w * args.export_scale, view_h * args.export_scale]}"
                                 f" — the plate's crop box would land on wrong pixels")
        row_min, row_max, col_min, col_max = bounds[column]
        box = (max(col_min - p05.CROP_MARGIN, 0), max(row_min - p05.CROP_MARGIN, 0),
               min(col_max + p05.CROP_MARGIN, view_w * args.export_scale),
               min(row_max + p05.CROP_MARGIN, view_h * args.export_scale))
        panel = out_dir / f"{column}.png"
        with Image.open(whole) as im:
            im.convert("RGB").crop(box).save(panel)

        with Image.open(panel) as a, Image.open(ref_cell[column][0]) as b:
            same_px = list(a.size) == list(b.size)
            ba, bb = outline_bbox(a), outline_bbox(b)
        deltas = [abs(x - y) for x, y in zip(ba, bb)] if ba and bb else [999]
        clipped = p05.check_clipped([panel])
        run["columns"][column] = {
            "dataset": dataset, "layers": len(layers), "neurons": n,
            "seconds": round(time.time() - t0, 1), "profile": str(whole),
            "panel": str(panel), "panel_px": list(Image.open(panel).size),
            "reference_cell": ref_cell[column][0].name,
            "panel_outline_bbox": list(ba or []), "cell_outline_bbox": list(bb or []),
            "outline_delta_px": deltas, "same_px": same_px, "clipped": clipped}
        print(f"[07] {column}: {run['columns'][column]['seconds']}s, panel "
              f"{Image.open(panel).size}, outline delta {max(deltas)} px vs "
              f"{ref_cell[column][0].name}, clip gate {clipped or 'clean'}")
        if not same_px:
            raise SystemExit(f"[07] {column}: panel {list(Image.open(panel).size)} is "
                             f"not the plate cell's box — the crop did not reproduce it")
        if max(deltas) > 6:
            raise SystemExit(f"[07] {column}: the drawn scene sits {max(deltas)} px "
                             f"apart in the panel and the plate cell, so the framing "
                             f"differs and the page would not be at the plate's scale")

    if args.no_page:
        record = be.new_record(f"{be.PRODUCER}-clock-population-{args.stamp}")
        (record / "run_manifest.json").write_text(json.dumps(run, indent=2) + "\n",
                                                  encoding="utf-8")
        be.write_provenance(record)
        print(f"[07] --no-page: record -> {record.name}")
        return 0

    # --- append the page ---
    from pptx import Presentation
    from pptx.util import Mm, Pt

    title = "Clock population, all 21 types overlaid"
    boxes = page1_boxes(deck)
    prs = Presentation(str(deck))
    for slide in prs.slides:
        first = next((s.text_frame.text for s in slide.shapes if s.has_text_frame), "")
        if first.strip().startswith(title):
            raise SystemExit("[07] the deck already holds a population page; re-run "
                             "05 (which rebuilds the deck) and then 07")
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    prov = be.provenance()
    total = sum(run["columns"][c]["neurons"] for c in run["columns"])
    note = (f"Same page, same crop box and same millimetres as the plate above, so "
            f"1 mm here is 1 mm there; only neuron alpha changes "
            f"({args.neuron_alpha}), because {total} arbors now share one frame. "
            f"Colours key to the type. DROCAT {prov['drocat_sha'][:7]}"
            f"{' (dirty tree — not quotable)' if prov['drocat_dirty'] else ''}, "
            f"stamp {args.stamp}.")
    head = slide.shapes.add_textbox(Mm(p05.MARGIN_X_MM), Mm(3), Mm(180), Mm(16)).text_frame
    head.text = title
    head.paragraphs[0].font.size = Pt(14)
    head.paragraphs[0].font.bold = True
    para = head.add_paragraph()
    para.text = note
    para.font.size = Pt(8)

    px_per_mm = 8
    preview = Image.new("RGB", (int(p05.PAGE_W_MM * px_per_mm),
                                int(p05.PAGE_H_MM * px_per_mm)), "white")
    for column in p05.COLUMNS:
        if column not in run["columns"]:
            continue
        path = Path(run["columns"][column]["panel"])
        box = boxes[column]
        top = (p05.PAGE_H_MM - box["h_mm"]) / 2
        slide.shapes.add_picture(str(path), Mm(box["left_mm"]), Mm(top),
                                 width=Mm(box["w_mm"]), height=Mm(box["h_mm"]))
        cap = slide.shapes.add_textbox(Mm(box["left_mm"]), Mm(top + box["h_mm"] + 1),
                                       Mm(box["w_mm"]), Mm(8)).text_frame
        cap.text = p05.COLUMN_LABEL[column]
        cap.paragraphs[0].font.size = Pt(7)
        cap.paragraphs[0].alignment = 1
        sub = cap.add_paragraph()
        sub.text = (f"{run['columns'][column]['neurons']} neurons / "
                    f"{run['columns'][column]['layers']} types")
        sub.font.size = Pt(6)
        sub.alignment = 1
        with Image.open(path) as im:
            preview.paste(im.resize((int(box["w_mm"] * px_per_mm),
                                     int(box["h_mm"] * px_per_mm))),
                          (int(box["left_mm"] * px_per_mm), int(top * px_per_mm)))
    from PIL import ImageDraw
    ImageDraw.Draw(preview).text((p05.MARGIN_X_MM * px_per_mm, 4 * px_per_mm),
                                 title, fill="black")
    prs.save(str(deck))
    n_slides = len(list(prs.slides))
    # The page previews live in figures/<deck stem>/, not loose beside the deck (05.preview_file).
    preview_path = p05.preview_file(deck, n_slides)
    preview.save(preview_path)
    over = p05.check_geometry(deck)
    print(f"[07] {deck.name}: {n_slides} pages, overflowing shapes: {len(over)}")

    record = be.new_record(f"{be.PRODUCER}-clock-population-{args.stamp}")
    run["deck"] = str(deck.relative_to(be.PROJECT))
    run["preview"] = str(preview_path.relative_to(be.PROJECT))
    (record / "run_manifest.json").write_text(json.dumps(run, indent=2) + "\n",
                                              encoding="utf-8")
    be.write_provenance(record)
    print(f"[07] record -> {record.name}; preview -> {preview_path.relative_to(be.PROJECT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
