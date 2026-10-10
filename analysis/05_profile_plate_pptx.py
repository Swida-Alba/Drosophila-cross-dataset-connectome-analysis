#!/usr/bin/env python
"""05: assemble the 21x3 clock profile plate into an A4 portrait deck.

Question
    Turn 04's per-type profile PNGs into one figure: 21 rows (the §0 clock types)
    x 3 columns (FAFB, male-CNS, BANC), every cell cropped to the same size, with
    the type name printed beside its row.

Inputs
    ``data/raw/skeleton_profiles/<producer>-<stamp>/{FAFB,MCNS,BANC}/<TYPE>.png``
    and ``data/processed/<producer>-clock_profile_groups.json`` (for the per-cell neuron counts).

Outputs
    ``figures/<producer>-clock_profile_plate.pptx`` and
    ``figures/<producer>-clock_profile_plate_<n>.png``
    (the deck's own geometry, drawn so the layout can be inspected without
    PowerPoint). ``figures/`` holds the newest only: a previous deck is moved to
    ``archive/<date>_superseded/`` rather than overwritten. The record folder keeps
    ``record.md``, ``plate_manifest.json`` and ``provenance.json``; the cropped
    cells are regenerable and live under
    ``data/processed/<producer>-plate_cells_<stamp>/``.

Cropping — minimal, never square
    04 renders at a 1600x900 viewport, and a brain outline is roughly 2.4:1 wide,
    so padding each cell to a square wastes more than half the row on vertical
    white space. Instead every cell in a column is cut to that column's *shared*
    content box (DROCAT's ``_compute_unified_crop_bounds`` plus a small margin):
    one minimal crop per column, so cells are pixel-identical in size within a
    column and share one scale. In the deck each cell is then aspect-fitted into
    its slot rather than stretched, so the column's box height is what the anatomy
    needs, not what a square demands.

Why the deck is built here rather than by DROCAT
    ``VisualizeSkeleton._create_individual_pptx`` hardcodes a 13.333x7.5in
    widescreen slide and labels every image individually;
    ``src/utils/report_utils.py:img2pptx`` has an ``a4`` preset but that is A4
    *landscape*. Neither does a 3-column x 21-row grid, so A4 portrait is
    python-pptx here, reusing DROCAT's PNGs unchanged.
"""

import argparse
import csv
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

from PIL import Image
from pptx.util import Mm

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402


def _load(name, file):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


#: The mesh scheme (hue and per-column alpha) is `04`'s; the note below states what the pixels
#: were drawn with rather than restating a number.
p04 = _load("render04_for05", "04_export_clock_profiles.py")

# MCNS - FAFB - BANC: the reference volume sits in the middle, between
# the two it is being mapped onto.
COLUMNS = ("MCNS", "FAFB", "BANC")
COLUMN_LABEL = {"FAFB": "FAFB (v783)", "MCNS": "male-CNS (v1.0)", "BANC": "BANC (v888)"}
GROUP_KEY = {"FAFB": "fafb_bodyIds", "MCNS": "FAFB-to-MCNS", "BANC": "FAFB-to-BANC"}
CROP_MARGIN = 12  # px of white kept around the column's union content box

PAGE_W_MM, PAGE_H_MM = 210.0, 297.0     # A4 portrait
MARGIN_X_MM, TOP_BAND_MM, BOTTOM_MM = 12.0, 26.0, 10.0
GAP_MM, ROW_GAP_MM = 2.0, 3.0
LABEL_MM_GLOBAL = 34.0  # width of the type-name gutter; overridden by --label-mm


def prune_previews(deck, n_slides):
    """Delete `figures/<deck stem>/<n>.png` for n beyond the deck's last page.

    A deck that shrinks by a page leaves that page's preview behind, and a preview with no page is
    worse than none: a reader looks for slide 3. Returns the names removed.
    """
    gone = []
    for p in sorted(preview_dir(deck).glob("*.png")):
        if p.stem.isdigit() and int(p.stem) > n_slides:
            p.unlink()
            gone.append(p.name)
    return gone


def new_deck():
    """An empty A4 portrait Presentation — the page every deck in `figures/` uses."""
    from pptx import Presentation
    from pptx.util import Mm

    prs = Presentation()
    prs.slide_width = Mm(PAGE_W_MM)
    prs.slide_height = Mm(PAGE_H_MM)
    return prs


def preview_dir(deck):
    """`figures/<deck stem>/` — where a deck's page previews live.

    The pptx stays in `figures/` (AGENTS §2), its per-slide dumps do not: a 21-row plate used to
    leave eleven loose PNGs beside every other figure in the folder, and a re-run had to glob them
    back out of the listing to supersede them.
    """
    return Path(deck).parent / Path(deck).stem


def preview_file(deck, slide_no):
    """`figures/<deck stem>/<n>.png`, created on demand."""
    d = preview_dir(deck)
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{slide_no}.png"


def display_path(p):
    """A path as a record cites it: project-relative inside the project, absolute outside it.

    A `--out-deck` scratch lives outside the repo, and a builder that reports its previews with
    `relative_to(be.PROJECT)` raises on it — measured twice on `45`'s scratch composes (first in
    `45` itself, then in `22.build_portrait_deck`, which the first fix did not reach because the
    same predicate sat in a second file). Every builder another script may point at a scratch deck
    reports through here, so the rule has one owner: a page's identity check and its manifest may
    disagree about nothing, including how a path is spelled.
    """
    q = Path(p)
    return str(q.relative_to(be.PROJECT)) if q.is_relative_to(be.PROJECT) else str(q)


def content_bbox(image, threshold=12):
    """Non-background extent, measured against the image's own corner colour."""
    from PIL import ImageChops

    bg = Image.new("RGB", image.size, image.getpixel((1, 1)))
    diff = ImageChops.difference(image.convert("RGB"), bg).convert("L")
    return diff.point(lambda v: 255 if v > threshold else 0).getbbox()


def check_clipped(paths, min_margin=8, threshold=12):
    """Cells whose content touches the frame edge were cut by 04's viewport.

    Measured: a 900x900 viewport leaves a wide arbor at L=0 R=0, while 1600x900
    renders the same neuron with ~600px of margin. A crop cannot recover what was
    never rendered, so a clipped cell must be re-rendered rather than plated.
    Callers know their column, so they pass `04.content_threshold(column)` — the
    default 12 is the FAFB/MCNS value and reads the heavier BANC mesh as content.
    """
    suspects = []
    for path in paths:
        with Image.open(path) as image:
            box = content_bbox(image, threshold=threshold)
            if not box:
                suspects.append((path.name, "blank"))
                continue
            margins = (box[0], image.width - box[2], box[1], image.height - box[3])
            if min(margins) < min_margin:
                suspects.append((path.name, f"margins {margins}"))
    return suspects


def crop_column(by_type, work_dir, tag, threshold=12, bounds=None):
    """Cut one column's cells to their shared minimal content box.

    ``tag`` namespaces the intermediates: cells are named ``<TYPE>.png`` in every
    column, so without it FAFB, MCNS and BANC all write the same paths and the
    last column silently replaces the other two in the deck.

    The unified bounds are measured HERE, at `threshold` (callers pass
    `04.content_threshold(column)`), not by DROCAT's `_compute_unified_crop_bounds`:
    that helper hardcodes tolerance 10, which the 0.03 BANC mesh crosses everywhere,
    and DROCAT pipeline code is not edited from an article session (AGENTS §1). The
    union semantics are the helper's: per-cell content boxes, min/max over all.
    `bounds` overrides the measurement — a follower page (21) crops with page 1's
    stored box so the pages share one framing exactly; the CROP_MARGIN band absorbs
    a basis whose own union runs a pixel or two past it.
    """
    if bounds is None:
        boxes = []
        for path in by_type.values():
            with Image.open(path) as image:
                b = content_bbox(image, threshold=threshold)
            if b:
                boxes.append(b)
        if boxes:
            # content_bbox is PIL order (left, upper, right, lower), right/lower
            # exclusive; the DROCAT helper's (row_min, row_max, col_min, col_max)
            # bounds are inclusive, so the maxima step down one pixel to match.
            bounds = (min(b[1] for b in boxes), max(b[3] for b in boxes) - 1,
                      min(b[0] for b in boxes), max(b[2] for b in boxes) - 1)
        else:
            bounds = None
    else:
        bounds = tuple(int(round(v)) for v in bounds)
    out = {}
    for type_name, path in by_type.items():
        image = Image.open(path).convert("RGB")
        if bounds:
            # The helper returns (row_min, row_max, col_min, col_max); PIL's
            # crop() wants (left, upper, right, lower). Unpacking it in PIL's
            # order still yields a valid-looking deck of 129x378 slivers.
            row_min, row_max, col_min, col_max = (int(round(v)) for v in bounds)
            box = (max(col_min - CROP_MARGIN, 0), max(row_min - CROP_MARGIN, 0),
                   min(col_max + CROP_MARGIN, image.width),
                   min(row_max + CROP_MARGIN, image.height))
            if box[2] > box[0] and box[3] > box[1]:
                image = image.crop(box)
        target = work_dir / f"{tag}_{path.name}"
        image.save(target)
        out[type_name] = target
    return out, ([int(v) for v in bounds] if bounds else None)


def fit(width, height, slot_w, slot_h):
    """Aspect-fit a cell into its slot; never stretch, never pad to square.

    Returns millimetres as floats: int() here truncated each cell by up to 1mm,
    which cost the tallest column ~8% of its height and widened the row pitch.
    """
    scale = min(slot_w / width, slot_h / height)
    return width * scale, height * scale


def plan_layout(aspects, n_rows_page, gap_v, gap_h, single_page, top_band_mm):
    """Per-column heights and the base width that fills the page.

    Three rules, in order:
      1. male-CNS is scaled (aspect kept) until its *height* equals FAFB's, so the
         two read at the same vertical extent;
      2. BANC is drawn 20% larger than its own equal-width fit;
      3. the base width F (FAFB's width) is then solved so the rows exactly fill
         the page height, leaving only ``gap_v`` between them.

    Row height is the tallest column, which after (1) and (2) is still FAFB /
    male-CNS: 1.2/3.153 < 1/2.009. Widths follow from each column's aspect, so
    nothing is ever stretched.
    """
    usable_h = PAGE_H_MM - top_band_mm - BOTTOM_MM
    usable_w = PAGE_W_MM - 2 * MARGIN_X_MM
    aF, aM, aB = aspects["FAFB"], aspects["MCNS"], aspects["BANC"]
    BANC_BOOST = 1.2
    # block width as a multiple of F: w_MCNS = F*aM/aF, w_FAFB = F, w_BANC = 1.2F
    per_F = (aM / aF) + 1.0 + BANC_BOOST
    h_per_F = 1.0 / aF          # FAFB and male-CNS height per unit F
    row_per_F = max(h_per_F, BANC_BOOST / aB)

    if single_page:
        n = n_rows_page
        f_from_h = (usable_h - gap_v * (n - 1)) / (n * row_per_F)
        f_from_w = (usable_w - LABEL_MM_GLOBAL - gap_h * (len(COLUMNS) - 1)) / per_F
        F = min(f_from_h, f_from_w)
        rows_per_slide = n
    else:
        # Multi-page: the width budget sets F, and the rows per slide follows from
        # the resulting row height, capped by --max-rows-per-slide.
        F = (usable_w - LABEL_MM_GLOBAL - gap_h * (len(COLUMNS) - 1)) / per_F
        rows_per_slide = max(1, min(
            int((usable_h + gap_v) // (F * row_per_F + gap_v)), n_rows_page))

    col_h = {"FAFB": F * h_per_F, "MCNS": F * h_per_F, "BANC": F * BANC_BOOST / aB}
    row_h = max(col_h.values())
    widths = {c: col_h[c] * aspects[c] for c in COLUMNS}
    block_w = LABEL_MM_GLOBAL + sum(widths.values()) + gap_h * (len(COLUMNS) - 1)
    return F, col_h, row_h, widths, block_w, rows_per_slide


def build_deck(rows, cells, counts, out_pptx, *, title, note, col_h, col_w,
               row_h, rows_per_slide, gap_v, gap_h, top_band_mm, label_pt,
               block_w, prs=None, save=True, px_per_mm=8, slide_start=1):
    """Lay the plate's rows out on A4 and write the deck, or a page into a deck already open.

    `prs` lets another script compose a multi-kind deck (the by-type page, then portraits) through
    this one row layout instead of writing a second one; `save=False` leaves the file to that
    caller. Previews are written either way, because the canvas is built while the geometry is
    still in scope.
    """
    from pptx import Presentation
    from pptx.util import Mm, Pt
    from pptx.enum.text import PP_ALIGN

    if prs is None:
        prs = Presentation()
        prs.slide_width = Mm(PAGE_W_MM)
        prs.slide_height = Mm(PAGE_H_MM)
    blank = prs.slide_layouts[6]
    margin_x = max(8.0, (PAGE_W_MM - block_w) / 2)

    # One canvas per slide: a single shared canvas makes the slides overprint
    # each other, which reads as garbled labels in the preview but is not a
    # defect in the deck.
    previews = {}

    for start in range(0, len(rows), rows_per_slide):
        chunk = rows[start:start + rows_per_slide]
        slide = prs.slides.add_slide(blank)
        head = slide.shapes.add_textbox(Mm(margin_x), Mm(3),
                                        Mm(block_w), Mm(top_band_mm - 5)).text_frame
        head.text = title if start == 0 else f"{title} (cont.)"
        para = head.add_paragraph()
        para.text = note
        para.font.size = Pt(8)

        from PIL import ImageDraw
        # The deck's own page number, not this builder's internal count: an appended page that
        # numbered its previews from 1 would overwrite the page already at 1.png (AGENTS §7).
        slide_no = slide_start + start // rows_per_slide
        preview = Image.new("RGB", (int(PAGE_W_MM * px_per_mm),
                                    int(PAGE_H_MM * px_per_mm)), "white")
        previews[slide_no] = preview
        pdraw = ImageDraw.Draw(preview)

        for row_index, type_name in enumerate(chunk):
            slot_top = top_band_mm + row_index * (row_h + gap_v)
            label = slide.shapes.add_textbox(Mm(margin_x),
                                             Mm(slot_top + row_h / 2 - 4),
                                             Mm(LABEL_MM_GLOBAL), Mm(8)).text_frame
            pdraw.text(((MARGIN_X_MM + 1) * px_per_mm, (slot_top + row_h / 2 - 3) * px_per_mm),
                       type_name, fill=(20, 20, 120))
            label.text = type_name
            label.paragraphs[0].font.size = Pt(label_pt)
            label.paragraphs[0].font.bold = True
            sub = label.add_paragraph()
            sub.text = " / ".join(f"{counts[c].get(type_name, 0)} {c}" for c in COLUMNS)
            sub.font.size = Pt(max(5.0, label_pt - 4))

            x = margin_x + LABEL_MM_GLOBAL
            for column in COLUMNS:
                path = cells[column].get(type_name)
                if path and Path(path).is_file():
                    with Image.open(path) as im:
                        # Height is planned per column; the width follows from the
                        # image's own aspect, so the aspect ratio is preserved.
                        h = col_h[column]
                        w = h * im.width / im.height
                    left = x + (col_w[column] - w) / 2
                    top = slot_top + (row_h - h) / 2
                    slide.shapes.add_picture(str(path), Mm(left), Mm(top),
                                             width=Mm(w), height=Mm(h))
                    preview.paste(Image.open(path).resize(
                        (int(w * px_per_mm), int(h * px_per_mm))),
                        (int(left * px_per_mm), int(top * px_per_mm)))
                x += col_w[column] + gap_h

        header_x = margin_x + LABEL_MM_GLOBAL
        for column in COLUMNS:
            box = slide.shapes.add_textbox(Mm(header_x), Mm(top_band_mm - 5),
                                           Mm(col_w[column]), Mm(4)).text_frame
            box.text = COLUMN_LABEL[column]
            box.paragraphs[0].font.size = Pt(max(6.0, label_pt - 2))
            box.paragraphs[0].alignment = PP_ALIGN.CENTER
            header_x += col_w[column] + gap_h
        pdraw.text((margin_x * px_per_mm, 4 * px_per_mm),
                   (title if start == 0 else f"{title} (cont.)"), fill="black")

    written = []
    for slide_no, canvas in previews.items():
        target = preview_file(out_pptx, slide_no)
        canvas.save(target)
        written.append(display_path(target))
    if save:
        out_pptx.parent.mkdir(parents=True, exist_ok=True)
        prs.save(out_pptx)
    return math.ceil(len(rows) / rows_per_slide), row_h, written


def _digest(path):
    if not path or not Path(path).is_file():
        return None
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def page_pictures(prs):
    """Per slide, the ORDERED list of (picture digest, w_mm, h_mm) — a page's visual identity.

    This is what an append is measured against: a deck's pages are its embedded pictures, not its
    partnames (saving renumbers parts) and not the file's own digest (a save re-zips the package, so
    the container hash moves while no pixel does). `45` grew the check for its own append and `52`
    reads the same function, because two definitions of one contract is how they drift.
    """
    out = []
    for slide in prs.slides:
        out.append([(hashlib.sha256(sh.image.blob).hexdigest()[:16],
                     round(sh.width.mm, 2), round(sh.height.mm, 2))
                    for sh in slide.shapes if sh.shape_type == 13])
    return out


def first_lines(prs):
    """Each slide's first non-empty text line — how a page is identified across an append."""
    out = []
    for slide in prs.slides:
        out.append(next((sh.text_frame.text.strip().splitlines()[0]
                         for sh in slide.shapes
                         if sh.has_text_frame and sh.text_frame.text.strip()), ""))
    return out


def drop_pages(prs, titles):
    """Remove the pages whose title is in `titles`, and report what was already absent.

    The mechanics live here because three scripts now need them (`28` drops the pages a grid
    subsumes, `30` drops the basis its own pages replace, `52` replaces its pages when a layout
    changes), and a slide removal has one hazard worth owning in one place: dropping a non-last
    slide and then appending hands python-pptx a partname it believes is free while another slide
    still holds it (AGENTS §7, measured on `08`'s 4-page deck). Callers therefore APPEND first and
    drop after. A page is addressed by title, never by index, because an append or a drop shifts
    indices — the same reason `page_pictures` is keyed per page rather than per partname.

    Because append-then-drop is the order, a replace that rebuilds a page with an IDENTICAL title
    puts two slides with that title in the deck at the moment of the drop — measured on `52`'s first
    replace, where the map-by-title version deleted the NEW page and kept the OLD one, and only the
    "the deck's last pages are the pages this run built" check noticed. So the FIRST slide in
    document order matching each title is the one dropped, which is the old one by construction, and
    a title matching more than one slide is reported as ambiguous rather than resolved silently.
    """
    from pptx.oxml.ns import qn

    id_list = prs.slides._sldIdLst
    titles_now = first_lines(prs)
    counts = {t: titles_now.count(t) for t in set(titles_now)}
    remaining, dropped, ambiguous = list(titles), [], []
    for title, element in zip(titles_now, list(id_list)):
        if title in remaining:
            remaining.remove(title)
            if counts[title] > 1:
                ambiguous.append(title)
            r_id = element.get(qn("r:id"))
            id_list.remove(element)
            if r_id is not None:
                prs.part.drop_rel(r_id)
            dropped.append(title)
    return {"dropped": dropped, "already_absent": [t for t in titles if t not in dropped],
            "ambiguous_titles": sorted(set(ambiguous))}


def check_geometry(pptx_path):
    """Re-open the deck and report any shape that overruns the A4 page."""
    from pptx import Presentation

    prs = Presentation(str(pptx_path))
    bad = []
    for index, slide in enumerate(prs.slides, start=1):
        for shape in slide.shapes:
            if shape.left is None or shape.top is None:
                continue
            if (shape.left + (shape.width or 0) > prs.slide_width
                    or shape.top + (shape.height or 0) > prs.slide_height):
                bad.append(f"slide {index} shape {index}")
    return bad


def main() -> int:
    global LABEL_MM_GLOBAL
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--stamp", required=True, help="04's stamp")
    parser.add_argument("--cell-px", type=int, default=1400,
                        help="resample each cropped cell to this width")
    parser.add_argument("--label-mm", type=float, default=LABEL_MM_GLOBAL)
    parser.add_argument("--max-rows-per-slide", type=int, default=12)
    parser.add_argument("--single-page", action="store_true",
                        help="fit every row on one A4 page: the cell width is then "
                             "solved from the height budget instead of the width")
    parser.add_argument("--gap-mm", type=float, default=None,
                        help="vertical pitch between rows; with --single-page the "
                             "tallest column nearly touches the next, so ~0.25mm "
                             "(about 1px) is the floor")
    parser.add_argument("--top-band-mm", type=float, default=None,
                        help="header depth; defaults to 26mm, or 13mm with --single-page")
    parser.add_argument("--allow-clipped", action="store_true")
    parser.add_argument("--row-order", default="clock_plate_row_order.csv",
                        help="user_data file listing one FAFB type per line in plate "
                             "order; empty or absent falls back to alphabetical")
    args = parser.parse_args()
    LABEL_MM_GLOBAL = args.label_mm

    be.use_drocat()
    src_root = be.RAW / "skeleton_profiles" / f"{be.PRODUCER}-{args.stamp}"
    groups = json.loads((be.PROCESSED / f"{be.PRODUCER}-clock_profile_groups.json")
                        .read_text(encoding="utf-8"))
    all_types = sorted(groups["groups"])
    plated = [t for t in all_types
              if all((src_root / c / f"{t}.png").is_file() for c in COLUMNS)]
    if len(plated) < len(all_types):
        print(f"[05] plating {len(plated)}/{len(all_types)} types")

    # Row order is curated presentation, not a code constant: it lives in
    # user_data/ so the plate can be re-ordered without touching the script.
    rows = plated
    order_file = be.USER_DATA / args.row_order if args.row_order else None
    if order_file and order_file.is_file():
        wanted = [r["fafb_type"].strip() for r in csv.DictReader(
            order_file.read_text(encoding="utf-8").splitlines())]
        unknown = [t for t in wanted if t not in all_types]
        if unknown:
            raise SystemExit(f"[05] {order_file.name} names types outside the §0 "
                             f"population: {unknown}")
        missing = [t for t in plated if t not in wanted]
        if missing:
            raise SystemExit(f"[05] {order_file.name} omits plated types: {missing} "
                             f"(refusing to drop rows silently)")
        rows = [t for t in wanted if t in plated]
        print(f"[05] row order from {order_file.name}: {rows[0]} ... {rows[-1]}")

    record = be.new_record(f"{be.PRODUCER}-clock-profile-plate-{args.stamp}")
    # Intermediates are regenerable derived data, so they live under
    # data/processed/ (ignored) rather than inflating the record folder.
    work = be.PROCESSED / f"{be.PRODUCER}-plate_cells_{args.stamp}"
    work.mkdir(parents=True, exist_ok=True)

    cells, counts, report = {}, {}, {}
    for column in COLUMNS:
        found = {name: src_root / column / f"{name}.png" for name in rows
                 if (src_root / column / f"{name}.png").is_file()}
        clipped = check_clipped(list(found.values()),
                                threshold=p04.content_threshold(column))
        if clipped and not args.allow_clipped:
            print(f"[05] {column}: {len(clipped)} cell(s) touch the frame edge, so "
                  f"04's viewport cut them off — re-render wider or pass "
                  f"--allow-clipped:")
            for name, why in clipped[:8]:
                print(f"      {name}: {why}")
            return 2
        cut, bounds = crop_column(found, work, column,
                                  threshold=p04.content_threshold(column))
        # resample to a common width so every cell in the column is the same size
        sized = {}
        for type_name, path in cut.items():
            image = Image.open(path).convert("RGB")
            ratio = args.cell_px / image.width
            target = work / f"px_{column}_{type_name}.png"
            image.resize((args.cell_px, max(1, round(image.height * ratio))),
                         Image.LANCZOS).save(target)
            sized[type_name] = target
        cells[column] = sized
        counts[column] = {name: len(groups["groups"][name][GROUP_KEY[column]]) for name in rows}
        with Image.open(next(iter(sized.values()))) as probe:
            report[column] = {"cells": len(sized), "unified_crop_bounds": bounds,
                              "cell_size_px": list(probe.size),
                              "aspect": round(probe.width / probe.height, 3)}
        print(f"[05] {column}: {len(sized)} cells {report[column]['cell_size_px']} "
              f"aspect {report[column]['aspect']} crop={bounds}")

    collisions = [t for t in rows if len({_digest(cells[c].get(t)) for c in COLUMNS})
                  < len(COLUMNS)]
    if collisions:
        print(f"[05] {len(collisions)} type(s) have identical cells across columns "
              f"(intermediates colliding): {collisions[:5]}")
        return 2

    prov = be.provenance()
    # The note names the alphas the pixels were actually drawn with, so it comes from 04's own
    # render_params.json rather than a literal here: this sentence used to say "neuron alpha 0.5"
    # through three palette changes because nothing tied it to the render.
    params = json.loads((src_root / "render_params.json").read_text(encoding="utf-8"))
    # The pixels carry the palette they were rendered with; the file on disk may have moved since.
    # That is not hypothetical: a table edited after 04 ran yields a plate whose colours match
    # neither the render nor the record, and every count on the page still looks right.
    if not params.get("palette_file"):
        raise SystemExit(f"[05] {src_root.name}/render_params.json records no palette file — it "
                         f"predates the palette check. Re-run 04 so the render states which table "
                         f"it consumed.")
    now = hashlib.sha1((be.USER_DATA / params["palette_file"]).read_bytes()).hexdigest()
    if now != params.get("palette_sha1"):
        raise SystemExit(
            f"[05] {src_root.name} was rendered from a different {params['palette_file']} "
            f"(render {str(params.get('palette_sha1'))[:12]}…, on disk {now[:12]}…). Re-run 04 "
            f"before plating: page 1 would show colours no record attributes to these pixels.")
    note = (f"§0 clock population: 242 FAFB neurons in 21 types; claimed targets "
            f"204 male-CNS / 198 BANC. Native coordinates, tab-default brain mesh at "
            f"alpha {p04.mesh_alpha_text(params['mesh_alpha'])}, no VNC mesh, neuron alpha "
            f"{params['neuron_alpha']}, {params['skeleton_mode']} mode. "
            f"DROCAT {prov['drocat_sha'][:7]}"
            f"{' (dirty tree — not quotable)' if prov['drocat_dirty'] else ''}, "
            f"stamp {args.stamp}.")
    stem = f"{be.PRODUCER}-clock_profile_plate"
    deck = be.FIGURES / f"{stem}.pptx"
    deck.parent.mkdir(parents=True, exist_ok=True)
    # The previews live in figures/<stem>/, so the whole folder is superseded with the deck:
    # archiving only the pptx used to leave a previous generation's page PNGs beside the new deck.
    # The legacy loose figures/<stem>_<n>.png are swept too — 08/13/21 still write that shape until
    # their pending change lands, and a sweep that misses them leaves a superseded page on the
    # folder that nothing will ever clean.
    # One move for the folder, not one per file — archive_superseded() stamps each call with the
    # current second, so a run crossing that boundary would scatter one deck's pages over two
    # archive folders.
    moved_deck = be.archive_superseded(deck)
    png_dir = preview_dir(deck)
    pngs = sorted(png_dir.glob("*.png")) + sorted(be.FIGURES.glob(f"{stem}_[0-9]*.png"))
    moved = []
    if moved_deck:
        moved.append(moved_deck)
    if pngs and moved_deck:
        target = moved_deck.parent / png_dir.name
        target.mkdir(parents=True, exist_ok=True)
        for p in pngs:
            p.replace(target / p.name)      # a re-run inside the same second must not crash here
        if png_dir.is_dir():
            png_dir.rmdir()
        moved += [target / p.name for p in pngs]
    else:
        moved += [m for m in (be.archive_superseded(p) for p in pngs) if m]
    if moved:
        print(f"[05] superseded {len(moved)} previous deliverable(s) -> archive/")
    aspects = {c: report[c]["aspect"] for c in COLUMNS}
    gap_v = args.gap_mm if args.gap_mm is not None else (0.25 if args.single_page else 3.0)
    top_band = args.top_band_mm or (13.0 if args.single_page else TOP_BAND_MM)
    F, col_h, row_h, col_w, block_w, rows_per_slide = plan_layout(
        aspects, len(rows) if args.single_page else args.max_rows_per_slide,
        gap_v, GAP_MM, args.single_page, top_band)
    if args.single_page and rows_per_slide < len(rows):
        raise SystemExit(f"[05] --single-page cannot fit {len(rows)} rows: "
                         f"{rows_per_slide} fit at {row_h:.1f}mm")
    print(f"[05] aspects {aspects} -> FAFB width {F:.2f}mm; heights "
          + ", ".join(f"{c} {col_h[c]:.2f}mm/{col_w[c]:.2f}mm wide" for c in COLUMNS)
          + f"; row {row_h:.2f}mm, pitch {gap_v}mm, {rows_per_slide} rows/slide, "
            f"block {block_w:.1f}mm of {PAGE_W_MM}mm")
    slides, row_h, previews_written = build_deck(
        rows, cells, counts, deck,
        title="Circadian clock types across three connectomes", note=note,
        col_h=col_h, col_w=col_w, row_h=row_h, rows_per_slide=rows_per_slide,
        gap_v=gap_v, gap_h=GAP_MM, top_band_mm=top_band,
        label_pt=9.0 if args.single_page else 11.0, block_w=block_w)
    overflow = check_geometry(deck)
    be.write_provenance(record)
    (record / "plate_manifest.json").write_text(json.dumps(
        {"stamp": args.stamp, "rows": rows, "columns": report, "note": note,
         "slides": slides, "rows_per_slide": rows_per_slide,
         "fafb_width_mm": round(F, 2), "row_h_mm": round(row_h, 2),
         "column_heights_mm": {c: round(col_h[c], 2) for c in COLUMNS},
         "column_widths_mm": {c: round(col_w[c], 2) for c in COLUMNS},
         "block_width_mm": round(block_w, 1), "gap_v_mm": gap_v,
         "page_mm": [PAGE_W_MM, PAGE_H_MM],
         "shapes_overflowing_page": overflow,
         "previews": previews_written}, indent=2) + "\n", encoding="utf-8")
    print(f"[05] {deck.name}: {slides} slides x {rows_per_slide} rows, "
          f"rows {row_h:.2f}mm tall, overflow={len(overflow)}")
    return 2 if overflow else 0


if __name__ == "__main__":
    raise SystemExit(main())
