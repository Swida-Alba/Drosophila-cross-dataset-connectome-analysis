#!/usr/bin/env python
"""05: assemble the 21x3 clock profile plate into an A4 portrait deck.

Question
    Turn 04's per-type profile PNGs into one figure: 21 rows (the §0 clock types)
    x 3 columns (FAFB, male-CNS, BANC), every cell cropped to the same size, with
    the type name printed beside its row.

Inputs
    ``data/raw/skeleton_profiles/<stamp>/{FAFB,MCNS,BANC}/<TYPE>.png`` and
    ``data/processed/clock_profile_groups.json`` (for the per-cell neuron counts).

Outputs
    ``records/<date>_clock-profile-plate-<stamp>/clock_profile_plate.pptx`` plus
    the cropped cells under ``cropped/`` and ``provenance.json``.

Why the deck is built here rather than by DROCAT
    ``VisualizeSkeleton._create_individual_pptx`` hardcodes a 13.333x7.5in
    widescreen slide and labels every image individually;
    ``src/utils/report_utils.py:img2pptx`` has an ``a4`` preset but that is A4
    *landscape* (11.69x8.27in). Neither does a 3-column x 21-row grid, so A4
    portrait is python-pptx here, reusing DROCAT's PNGs unchanged.

Cropping
    04 renders with ``auto_crop=False``, so each cell arrives at one fixed
    viewport with the neuron floating wherever its native space puts it. Per
    column, DROCAT's own ``_compute_unified_crop_bounds`` gives the union content
    box (the same helper the video path uses); every cell in the column is cut to
    that box, then all cells across all columns are padded to one square and
    resized to a common pixel size. Same size, tight framing, no per-cell drift.
"""

import argparse
import json
import math
import sys
from pathlib import Path

from PIL import Image
from pptx.util import Mm

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

COLUMNS = ("FAFB", "MCNS", "BANC")
COLUMN_LABEL = {"FAFB": "FAFB (v783)", "MCNS": "male-CNS (v1.0)", "BANC": "BANC (v888)"}
GROUP_KEY = {"FAFB": "fafb_bodyIds", "MCNS": "FAFB-to-MCNS", "BANC": "FAFB-to-BANC"}
CROP_MARGIN = 20  # px of white kept around the column's union content box


def _digest(path):
    import hashlib

    if not path or not Path(path).is_file():
        return None
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def content_bbox(image, threshold=12):
    """Non-background extent, measured against the image's own corner colour."""
    from PIL import ImageChops

    bg = Image.new("RGB", image.size, image.getpixel((1, 1)))
    diff = ImageChops.difference(image.convert("RGB"), bg).convert("L")
    return diff.point(lambda v: 255 if v > threshold else 0).getbbox()


def check_clipped(paths, min_margin=8):
    """Cells whose content touches the frame edge were cut by the viewport.

    Measured on 04's own output: a 900x900 viewport leaves a wide arbor at
    L=0 R=0, while 1600x900 renders the same neuron with ~600px of margin. A
    clipped cell cannot be repaired by cropping, so it must be re-rendered.
    """
    suspects = []
    for path in paths:
        with Image.open(path) as image:
            box = content_bbox(image)
            if not box:
                suspects.append((path.name, "blank"))
                continue
            margins = (box[0], image.width - box[2], box[1], image.height - box[3])
            if min(margins) < min_margin:
                suspects.append((path.name, f"margins {margins}"))
    return suspects


def crop_column(by_type, work_dir, tag):
    """Cut one column's cells to their shared content box. Keyed by type name.

    ``tag`` namespaces the intermediates: the cells are named ``<TYPE>.png`` in
    every column, so without it FAFB, MCNS and BANC all write the same paths and
    the last column silently replaces the other two in the deck.
    """
    from visualize_skeleton import _compute_unified_crop_bounds

    paths = list(by_type.values())
    bounds = _compute_unified_crop_bounds([str(p) for p in paths])
    out = {}
    for type_name, path in by_type.items():
        image = Image.open(path).convert("RGB")
        if bounds:
            # The helper returns (row_min, row_max, col_min, col_max) — PIL's
            # crop() wants (left, upper, right, lower). Getting this backwards
            # silently crops every cell to a sliver.
            row_min, row_max, col_min, col_max = (int(round(v)) for v in bounds)
            left = max(col_min - CROP_MARGIN, 0)
            upper = max(row_min - CROP_MARGIN, 0)
            right = min(col_max + CROP_MARGIN, image.width)
            lower = min(row_max + CROP_MARGIN, image.height)
            if right > left and lower > upper:
                image = image.crop((left, upper, right, lower))
        target = work_dir / f"{tag}_{path.name}"
        image.save(target)
        out[type_name] = target
    return out, bounds


def square_to(by_type, target_px, work_dir, tag):
    """Pad every cell to one square, then resize to a common pixel size."""
    side = 0
    for path in by_type.values():
        with Image.open(path) as im:
            side = max(side, im.width, im.height)
    squared = {}
    for type_name, path in by_type.items():
        image = Image.open(path).convert("RGB")
        canvas = Image.new("RGB", (side, side), "white")
        canvas.paste(image, ((side - image.width) // 2, (side - image.height) // 2))
        canvas = canvas.resize((target_px, target_px), Image.LANCZOS)
        out = work_dir / f"sq_{tag}_{path.name[len(tag) + 1:]}"
        canvas.save(out)
        squared[type_name] = out
    return squared, side


def build_deck(rows, cells, counts, out_pptx, *, label_mm, title, note, per_slide=7):
    from pptx import Presentation
    from pptx.util import Mm, Pt
    from pptx.enum.text import PP_ALIGN

    prs = Presentation()
    prs.slide_width = Mm(210)      # A4 portrait: 210 x 297 mm
    prs.slide_height = Mm(297)
    blank = prs.slide_layouts[6]
    margin_x, top_band, bottom_band = Mm(12), Mm(26), Mm(10)
    gap = Mm(3)

    # The cell size is derived from the page, not assumed: on A4 portrait the
    # rows bind long before the columns do (7 x 48mm would run to 357mm on a
    # 297mm page), so a fixed cell size silently overflows the bottom.
    usable_h = prs.slide_height - top_band - bottom_band
    usable_w = prs.slide_width - 2 * margin_x - label_mm - gap * (len(COLUMNS) - 1)
    cell = min(usable_h // per_slide - gap, usable_w // len(COLUMNS))
    row_pitch = cell + gap

    for start in range(0, len(rows), per_slide):
        chunk = rows[start:start + per_slide]
        slide = prs.slides.add_slide(blank)
        box = slide.shapes.add_textbox(margin_x, Mm(8), Mm(186), Mm(14))
        text = box.text_frame
        text.text = title if start == 0 else f"{title} (cont.)"
        para = text.add_paragraph()
        para.text = note
        para.font.size = Pt(8)
        para.font.color.rgb = _grey()

        grid_top = top_band
        for row_index, type_name in enumerate(chunk):
            y = grid_top + row_index * row_pitch
            label = slide.shapes.add_textbox(margin_x, y + cell // 2 - Mm(4),
                                             label_mm, Mm(8)).text_frame
            label.text = type_name
            label.paragraphs[0].font.size = Pt(11)
            label.paragraphs[0].font.bold = True
            sub = label.add_paragraph()
            sub.text = " / ".join(f"{counts[c].get(type_name, 0)} {c}" for c in COLUMNS)
            sub.font.size = Pt(7)
            sub.font.color.rgb = _grey()

            x = margin_x + label_mm
            for column in COLUMNS:
                path = cells[column].get(type_name)
                if path and Path(path).is_file():
                    slide.shapes.add_picture(str(path), x, y,
                                             width=cell, height=cell)
                x = x + cell + gap

        header_x = margin_x + label_mm
        for column in COLUMNS:
            box = slide.shapes.add_textbox(header_x, grid_top - Mm(6), cell, Mm(5)).text_frame
            box.text = COLUMN_LABEL[column]
            box.paragraphs[0].font.size = Pt(9)
            box.paragraphs[0].alignment = PP_ALIGN.CENTER
            header_x = header_x + cell + gap

    out_pptx.parent.mkdir(parents=True, exist_ok=True)
    prs.save(out_pptx)
    return math.ceil(len(rows) / per_slide), int(cell)


def _grey():
    from pptx.dml.color import RGBColor
    return RGBColor(0x60, 0x60, 0x60)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--stamp", required=True, help="04's stamp")
    parser.add_argument("--cell-px", type=int, default=900)
    parser.add_argument("--label-mm", type=float, default=34.0)
    parser.add_argument("--allow-clipped", action="store_true",
                        help="build the deck even if cells touch the frame edge")
    parser.add_argument("--require-all-columns", action="store_true", default=True,
                        help="only plate types present in all three columns")
    args = parser.parse_args()

    be.use_drocat()
    src_root = be.RAW / "skeleton_profiles" / args.stamp
    groups = json.loads((be.PROCESSED / "clock_profile_groups.json").read_text(encoding="utf-8"))
    all_types = sorted(groups["groups"])
    if args.require_all_columns:
        rows = [t for t in all_types
                if all((src_root / c / f"{t}.png").is_file() for c in COLUMNS)]
        if len(rows) < len(all_types):
            print(f"[05] plating {len(rows)}/{len(all_types)} types "
                  f"(missing cells in at least one column)")
    else:
        rows = all_types

    record = be.new_record(f"clock-profile-plate-{args.stamp}")
    work = record / "cropped"
    work.mkdir(parents=True, exist_ok=True)

    cells, counts, report = {}, {}, {}
    for column in COLUMNS:
        found = {name: src_root / column / f"{name}.png" for name in rows
                 if (src_root / column / f"{name}.png").is_file()}
        if not found:
            raise SystemExit(f"no {column} cells under {src_root / column}")
        clipped = check_clipped(list(found.values()))
        if clipped and not args.allow_clipped:
            print(f"[05] {column}: {len(clipped)} cell(s) touch the frame edge, "
                  f"so 04's viewport cut them off — re-render wider "
                  f"(--viewport) or pass --allow-clipped to publish as-is:")
            for name, why in clipped:
                print(f"      {name}: {why}")
            return 2
        cut, bounds = crop_column(found, work, column)
        squared, side = square_to(cut, args.cell_px, work, column)
        cells[column] = squared
        counts[column] = {name: len(groups["groups"][name][GROUP_KEY[column]]) for name in rows}
        report[column] = {"cells": len(squared),
                          "unified_crop_bounds": [int(v) for v in bounds] if bounds else None,
                          "content_side_px_before_square": int(side)}
        print(f"[05] {column}: {len(squared)} cells, crop={bounds}, square={side}")

    # Three columns of the same type must not be the same bytes. This gate exists
    # because the intermediates were once un-namespaced: every column wrote
    # <TYPE>.png into one folder, so the deck silently plated BANC three times.
    collisions = []
    for type_name in rows:
        digests = {column: _digest(cells[column].get(type_name))
                   for column in COLUMNS if cells[column].get(type_name)}
        if len(digests) == len(COLUMNS) and len(set(digests.values())) < len(COLUMNS):
            collisions.append(type_name)
    if collisions:
        print(f"[05] {len(collisions)} type(s) have identical cells across columns, "
              f"so the intermediates are colliding: {collisions[:5]}")
        return 2

    prov = be.provenance()
    note = (f"§0 clock population: 242 FAFB neurons in 21 types; claimed targets "
            f"204 male-CNS / 198 BANC (per-type groups overlap on 7 male-CNS neurons). "
            f"Profiles from DROCAT {prov['drocat_sha'][:7]}"
            f"{' (dirty tree — not quotable)' if prov['drocat_dirty'] else ''}, "
            f"native coordinates, no VNC mesh, stamp {args.stamp}.")
    deck = record / "clock_profile_plate.pptx"
    slides, cell_emu = build_deck(rows, cells, counts, deck,
                                  label_mm=Mm(args.label_mm),
                                  title="Circadian clock types across three connectomes",
                                  note=note)
    overflow = check_geometry(deck)
    be.write_provenance(record)
    (record / "plate_manifest.json").write_text(json.dumps(
        {"stamp": args.stamp, "rows": rows, "columns": report, "note": note,
         "slides": slides, "cell_px": args.cell_px,
         "cell_mm": round(cell_emu / 36000, 1), "page_mm": [210, 297],
         "shapes_overflowing_page": overflow}, indent=2) + "\n", encoding="utf-8")
    print(f"[05] {deck} ({slides} slides, {len(rows)} rows x {len(COLUMNS)} cols, "
          f"cell {cell_emu / 36000:.0f}mm)")
    if overflow:
        print(f"[05] WARNING {len(overflow)} shape(s) run past the page edge: "
              f"{overflow[:5]}")
        return 2
    return 0


def check_geometry(pptx_path):
    """Re-open the deck and report any shape that overruns the A4 page."""
    from pptx import Presentation

    prs = Presentation(str(pptx_path))
    bad = []
    for index, slide in enumerate(prs.slides, start=1):
        for shape in slide.shapes:
            if shape.left is None or shape.top is None:
                continue
            right = shape.left + (shape.width or 0)
            bottom = shape.top + (shape.height or 0)
            if right > prs.slide_width or bottom > prs.slide_height:
                bad.append(f"slide {index} {shape.shape_type} "
                           f"right={right / 36000:.0f}mm bottom={bottom / 36000:.0f}mm")
    return bad


if __name__ == "__main__":
    raise SystemExit(main())
