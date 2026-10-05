#!/usr/bin/env python
"""22: the hand-annotated `unmatched` BANC pool targets — front view, a portrait deck,
and one scene grouped and coloured by mapped FAFB type and annotation class.

Question
    The 2026-10-03 family/curated FAFB->banc_v888 cell leaves 77 of its 198 pool targets with
    `pool_categories.csv -> category == 'unmatched'`. The curator has gone through them by eye, and on
    the final 2026-10-05 pass codes **22** of the 77 (`f` fragments only 10, `x` wrong typing 12 — the
    letter `s` was retired that day) and leaves **55** blank, the blank meaning they FIT the morphology
    of the branch (`user_data/tmvev_banc_unmatched_annotations.csv`; the 10-03 first cut was 17/60).
    Can all 77 be shown the way the run itself shows neurons — one labelled layer per neuron, plus
    a second scene grouped by (mapped FAFB type, annotation class) — so the codes, and more
    importantly the 55 un-coded ones, are reviewable rather than asserted?

Inputs
    `user_data/tmvev_banc_unmatched_annotations.csv` (the hand codes, versioned, and since 2026-10-05
    a `human_verified_type` beside a code — what the curator settled by eye after rejecting the
    mapper's, shown in the caption as `[is DN1pD]`. It may also name a type OUTSIDE the clock, tagged
    `(non-clock)`, and the caption prints that tag verbatim: `16` keeps such a neuron out of
    `custom_annotation`, but here the point is what the person said) and the run
    folder `data/type_mapping/full-map TM VEV/
    type-map-validation_FAFB_to_BANC_family_curated_20261003_000849/validation/
    pool_categories_annotation.csv` (the same codes on the export's own rows; it carries no type
    column, so the agreement check stays on `(bodyId, branch, code)`). The script reads
    BOTH and refuses if they disagree — the run folder is where the annotation was made, the
    user_data file is where it is versioned, and a silent divergence between them would put a
    published curation on top of a different table than the one it was read from. The comparison
    covers the blank code too: 55 of 77 rows are blank on purpose, so a check on the 22 coded
    rows alone could not see a lost annotation.
    `neuron_indexes/banc_v888` supplies the native `type`/`Class` and `Cable length (nm)`;
    `user_data/clock_neuron_palette.csv` (through `04.load_palette`) supplies the FAFB hues.

Outputs
    `data/raw/skeleton_profiles/<producer>-unmatched-annot-<stamp>/BANC/plot-3d_*/` — the scene
    pages (the HTML skeleton data, one per grouping) plus `individual_profiles/*.png`.
    `--modes` picks the groupings: `per-neuron` (one layer per neuron), `per-type` (one aggregate
    layer per mapped FAFB type), `per-class` (one aggregate panel per CURATOR CLASS — the letters the
    revalidation left, so on the final pass two panels: `fragments only` 10 and `wrong typing` 12),
    `class-by-type` (page 1's class panels broken down by mapped FAFB type — ONE COLUMN PER CLASS,
    each column's rows summing to the panel above it, coloured by the type's plate hue) and `grouped`
    (`{FAFB type} :: {class}`, the validator's own convention). `--portrait-order class` draws the
    portrait page as TWO GRIDS on one page, one per curator class — 10 fragments then 12 wrong
    typings, each under a heading painted in its class hue, both sharing the `--grid` column count so
    a cell in one panel is the size of a cell in the other — where the default `plate` keeps one grid
    in the anatomical order;
    the page's own note says which it drew, because a note claiming one order over a page drawn in
    another is the prose-vs-data defect. Pages come out in `--modes` order.
    `data/processed/<producer>-unmatched-annot-<stamp>/` — everything the run derived, one folder:
    `portraits-<framing>/px_<bodyId>.png` (what the deck embeds; `content` = the arbor alone via
    `12.content_crop`, `full` = the exporter's whole-brain frame), `bytype/<FAFB type>.png` (the
    aggregate cells) and `layers.csv` (the grouped scene's layer inventory).
    `figures/<producer>-tmvev_unmatched-<scope>.pptx` — one deck, its pages in `--modes` order (the
    2026-10-05 figure is `per-class,per-neuron,class-by-type`: the two class panels, the 22 portraits
    in two grids, then the 12 type rows in two columns) — with its page previews in
    `figures/<producer>-tmvev_unmatched-<scope>/<n>.png` (`05.preview_file`). Every page's header is
    gated before it is drawn (`header_fits`): a python-pptx text box does not clip, and an
    over-long note draws straight through the first row of panels.
    `records/<date>_<producer>-tmvev-unmatched-annotation-scene-<stamp>/{annotation_scene_manifest.json,
    record.md,provenance.json}`.

Versions
    Dataset `banc_v888`; source run = the 2026-10-03 grid cell (DROCAT `dc24a1d`, dirty; see
    `records/2026-10-03_tmvev-grid2x2-family/`). DROCAT side: `visualize_skeleton.
    VisualizeSkeleton` -> `plot_neurons()`, then module-level `export_individuals_from_html` —
    the same route `04`/`12` use, with `12.content_crop` imported rather than restated. The deck reuses `05`'s A4 frame and `05.fit` rather than inventing a second page
    geometry: same page, same margins, aspect-fit cells, one preview canvas per slide.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

CELL = ("data/type_mapping/full-map TM VEV/"
        "type-map-validation_FAFB_to_BANC_family_curated_20261003_000849")
HAND = "user_data/tmvev_banc_unmatched_annotations.csv"
DATASET = "banc_v888"

# The curator's own words, and a short ASCII form for the sheet/deck captions (PIL's bitmap font
# has no glyphs for non-ASCII and substitutes silently — AGENTS §7, preview typography).
DEFINITION = {"f": "fragments only", "s": "wrong soma location", "x": "wrong typing",
              "": "fits the morphology of the branch"}
CLASS_SHORT = {"f": "fragment", "s": "wrong soma", "x": "wrong typing", "": "fits branch"}
CLASS_ORDER = ["", "f", "s", "x"]           # sound majority first
# Keyed to the CODE, not the type: the point of a per-neuron picture is which failure mode shows.
# The unannotated class gets its own hue rather than the backend default — 55 of 77 rows are
# blank ON PURPOSE, and "no code" must not be drawable as "rendered badly". `s` keeps its entry and
# its hue after the curator retired the letter on 2026-10-05: a legend is vocabulary, not a census.
CLASS_HUE = {"f": "#d62728", "s": "#1f77b4", "x": "#7f7f7f", "": "#bcbd22"}


def correction(row):
    """`[is DN1pD]` when the curator rejected the type the mapper claimed AND verified one by eye.

    Since 2026-10-05 the curated file carries `human_verified_type` beside the code, so a portrait can
    show both acts: the hue and the class name stay the FAILURE (what the figure is about), and the
    corrected type rides in the caption. ASCII on purpose — the preview canvas draws these strings with
    PIL, whose bitmap font has no `→` and substitutes silently (AGENTS.md §7, preview typography).
    """
    v = str(row.get("human_verified_type", "") or "").strip()
    return f" [is {v}]" if v else ""

# 05's A4 frame, imported rather than restated so the two decks cannot drift apart.
PAGE_W_MM, PAGE_H_MM = 210.0, 297.0
MARGIN_X_MM, TOP_BAND_MM, BOTTOM_MM = 12.0, 26.0, 10.0
CELLS_WIDE, CAPTION_MM = 2, 6.0            # portrait grid: 2 columns, rows solved from the pixels
GAP_H_MM, GAP_V_MM = 5.0, 4.0
LABEL_MM_GLOBAL = 34.0                     # the by-type page's gutter, same as the plate's
MAX_CELLS_TALL = 8


def load_mod(stem, filename):
    """Import a sibling analysis module by path, so 04/05/12's helpers are reused not restated."""
    p = Path(__file__).resolve().parent / filename
    spec = importlib.util.spec_from_file_location(stem, p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def agree(hand, run):
    """Both copies of the curator's codes must be the same 77 (bodyId, branch, code) triples."""
    def key(d):
        col = "branch_source_type" if "branch_source_type" in d.columns else "source_type"
        return {(r["target_bodyId"], r[col], r["unmatched_annotation"]) for _, r in d.iterrows()}

    h, r = key(hand), key(run)
    if h != r:
        raise SystemExit(
            f"[22] the versioned table and the run folder disagree: "
            f"only-in-user_data={sorted(h - r)[:3]} only-in-run={sorted(r - h)[:3]}")
    return sorted(h)


def parse_grid(text):
    """`--grid 3x6` -> (3, 6). `auto` (or empty) means solve the grid from the pixels."""
    if not text or text.lower() == "auto":
        return None
    m = re.fullmatch(r"\s*(\d+)\s*[x×]\s*(\d+)\s*", text)
    if not m:
        raise SystemExit(f"[22] --grid wants WxH (e.g. 3x6), got {text!r}")
    w, h = int(m.group(1)), int(m.group(2))
    if w < 1 or h < 1:
        raise SystemExit(f"[22] --grid {text}: a grid needs at least one cell")
    return w, h


def stated_grid(deck):
    """The grid a live deck states in its own note line, or None.

    `annot5`'s 3 x 6 is a decision about the figure, and `--grid auto` would re-solve it from the
    pixels — measured on the 2026-10-05 rebuild, where the default put the 17 portraits back over
    three pages. The page text carries the grid (`| grid 3 x 6`), so the deck itself is the durable
    record of it.
    """
    if not deck.is_file():
        return None
    from pptx import Presentation

    for slide in Presentation(str(deck)).slides:
        for shape in slide.shapes:
            if not shape.has_text_frame:
                continue
            m = re.search(r"grid (\d+)\s*x\s*(\d+)", shape.text_frame.text)
            if m:
                return int(m.group(1)), int(m.group(2))
    return None


def plan_rows(aspects, slot_w):
    """Rows per page, from the pictures themselves.

    A full-brain frame is ~3:1, so four rows per page would leave half of A4 empty; a tight crop
    of a stub is near-square and wants the taller grid. The row count is the largest that still
    gives each cell its measured height plus the caption band, capped so a caption never has to
    shrink below the point where it stops being readable.
    """
    usable_h = PAGE_H_MM - TOP_BAND_MM - BOTTOM_MM
    a = sorted(aspects)[len(aspects) // 2]
    row_need = slot_w / a + CAPTION_MM + GAP_V_MM
    return max(1, min(MAX_CELLS_TALL, int((usable_h + GAP_V_MM) // row_need)))


PANEL_HEAD_MM = 6.0            # a portrait panel's own heading line
HEADER_TITLE_PT, HEADER_NOTE_PT = 12.0, 8.0


def header_fits(width_mm, box_h_mm, title, note, title_pt=HEADER_TITLE_PT, note_pt=HEADER_NOTE_PT):
    """Will this title+note pair stay inside the head box? A python-pptx box does not clip.

    Measured the way `28` measures it (AGENTS §7: a note that wraps past its band draws straight onto
    the first image row, and every numeric gate passes). The char-per-line factors are the same ones
    `28` uses, so the two scripts refuse the same overflow.
    """
    title_lines = -(-len(title) // max(1, int(width_mm / (title_pt * 0.3527 * 0.52))))
    note_lines = -(-len(note) // max(1, int(width_mm / (note_pt * 0.3527 * 0.5))))
    need = title_lines * title_pt * 0.3527 * 1.25 + note_lines * note_pt * 0.3527 * 1.25
    return {"title_lines": title_lines, "note_lines": note_lines, "title_pt": title_pt,
            "need_mm": round(need, 1), "box_mm": round(box_h_mm, 1),
            "fits": need <= box_h_mm}


def build_portrait_deck(portraits, out_pptx, *, title, note, prs=None, slide_start=1,
                        save=True, grid=None, px_per_mm=8, bands=None):
    """An aspect-fit portrait grid on A4, built on 05's layout rules.

    `portraits` is a list of {"path", "code", "branch", "banc_type", "body_id"} dicts. Each picture is
    placed through `05.fit`, so a stub arbor stays small inside its slot instead of being blown up to
    fill it — the same rule that keeps 05's columns from lying about how big a neuron is. The framing
    (whole brain or content crop) is the caller's: the deck draws whatever pixels it is handed.
    `prs`/`slide_start` let it append after another page kind.

    `grid` is (columns, rows) from `--grid`; without it the grid is solved from the measured aspect. A
    stated grid is held to: if it cannot hold every portrait on one page the run stops rather than
    quietly spilling onto a second slide.

    `bands` splits the page into one GRID PER GROUP instead of one grid for all: a list of
    {"heading", "items"} dicts, each drawn under its own bold heading in the group's hue, sharing the
    column count so the two panels align. A stated grid must hold the LARGEST band, and every band
    must fit on the one page — the same refuse-rather-than-spill rule, applied twice.
    """
    from PIL import Image, ImageDraw
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Mm, Pt

    m05 = load_mod("plate05", "05_profile_plate_pptx.py")
    usable_w = PAGE_W_MM - 2 * MARGIN_X_MM
    usable_h = PAGE_H_MM - TOP_BAND_MM - BOTTOM_MM
    aspects = []
    for item in portraits:
        with Image.open(item["path"]) as im:
            aspects.append(im.width / im.height)
    band_list = bands or [{"heading": None, "items": portraits}]
    if grid:
        cells_wide, cells_tall = grid
        too_big = [f"{b['heading'] or len(b['items'])} portraits"
                   for b in band_list if cells_wide * cells_tall < len(b["items"])]
        if too_big:
            raise SystemExit(f"[22] --grid {cells_wide}x{cells_tall} holds {cells_wide * cells_tall} "
                             f"cells; {', '.join(too_big)} — widen the grid rather than spill onto a "
                             "second page")
    else:
        cells_wide = CELLS_WIDE
        cells_tall = plan_rows(aspects, (usable_w - GAP_H_MM * (cells_wide - 1)) / cells_wide)
    slot_w = (usable_w - GAP_H_MM * (cells_wide - 1)) / cells_wide
    block_w = cells_wide * slot_w + GAP_H_MM * (cells_wide - 1)
    margin_x = max(8.0, (PAGE_W_MM - block_w) / 2)
    # Row height is solved over ALL the bands together, so a 10-panel and a 12-panel share one cell
    # size — two grids on one page that differ in scale would invite a comparison that is not there.
    rows_each = [-(-len(b["items"]) // cells_wide) for b in band_list]
    total_rows = sum(rows_each)
    row_h = ((usable_h - PANEL_HEAD_MM * len(band_list) - GAP_V_MM * (len(band_list) - 1)
              - GAP_V_MM * (total_rows - len(band_list))) / total_rows)
    img_h = row_h - CAPTION_MM
    if img_h <= 0:
        raise SystemExit(f"[22] {len(band_list)} bands x {total_rows} rows do not fit in "
                         f"{usable_h:.0f} mm (row {row_h:.1f} mm) — fewer panels or a wider grid")

    if prs is None:
        prs = Presentation()
        prs.slide_width = Mm(PAGE_W_MM)
        prs.slide_height = Mm(PAGE_H_MM)
    blank = prs.slide_layouts[6]
    previews = {}
    per_slide = cells_wide * cells_tall
    # A page is a LIST of panels. With `bands` every panel goes on ONE page (the grid gate above
    # proved the largest fits, and the row height is solved over all their rows together, so a cell
    # in one panel is the size of a cell in the other); without it the portraits split across pages
    # at `per_slide` cells, as this builder always has.
    pages = ([band_list] if bands else
             [[{"heading": None, "items": portraits[s:s + per_slide]}]
              for s in range(0, len(portraits), per_slide)])
    pitch = row_h + GAP_V_MM
    for page_no, page_bands in enumerate(pages):
        slide_no = slide_start + page_no
        slide = prs.slides.add_slide(blank)
        head = slide.shapes.add_textbox(Mm(margin_x), Mm(3), Mm(block_w),
                                        Mm(TOP_BAND_MM - 4)).text_frame
        title_text = title if page_no == 0 else f"{title} (cont.)"
        head.text = title_text
        head.paragraphs[0].font.size = Pt(HEADER_TITLE_PT)
        grid_words = (f"grid {cells_wide} x {cells_tall} per panel" if bands
                      else f"grid {cells_wide} x {cells_tall}")
        para = head.add_paragraph()
        # The grid goes in the page's own text, not just the manifest: a stated --grid is a
        # decision about this figure, and a re-run that forgets it would silently re-solve it.
        para.text = f"{note} | {grid_words}"
        para.font.size = Pt(HEADER_NOTE_PT)
        # `title_text`, NOT `head.text`: a text frame's `.text` joins every paragraph, so handing the
        # gate that would score the note as part of the title (measured: 5 "title lines" for an
        # 89-char title over a 340-char note).
        fit = header_fits(block_w, TOP_BAND_MM - 4, title_text, para.text)
        if not fit["fits"]:
            raise SystemExit(f"[22] the portrait page's header needs {fit['need_mm']} mm of the "
                             f"{fit['box_mm']} mm band ({fit['title_lines']} title + "
                             f"{fit['note_lines']} note lines) — the rest would draw on the first "
                             f"row: {para.text[:80]}…")

        # One canvas per slide: a shared canvas overprints the slides (AGENTS §7).
        preview = Image.new("RGB", (int(PAGE_W_MM * px_per_mm), int(PAGE_H_MM * px_per_mm)), "white")
        previews[slide_no] = preview
        pdraw = ImageDraw.Draw(preview)
        pdraw.text((margin_x * px_per_mm, 4 * px_per_mm),
                   title if page_no == 0 else f"{title} (cont.)", fill="black")

        cursor = TOP_BAND_MM
        for band in page_bands:
            chunk = band["items"]
            rows_b = -(-len(chunk) // cells_wide)
            band_top = cursor
            if band.get("heading"):
                hx, hy = margin_x, band_top
                hb = slide.shapes.add_textbox(Mm(hx), Mm(hy), Mm(block_w),
                                              Mm(PANEL_HEAD_MM - 1)).text_frame
                hb.text = band["heading"]
                hb.paragraphs[0].font.size = Pt(10)
                hb.paragraphs[0].font.bold = True
                hue = band.get("hue", "#000000").lstrip("#").upper()
                hb.paragraphs[0].font.color.rgb = RGBColor.from_string(hue)
                pdraw.text((hx * px_per_mm, hy * px_per_mm), band["heading"],
                           fill=tuple(int(hue[i:i + 2], 16) for i in (0, 2, 4)))
                band_top += PANEL_HEAD_MM

            for index, item in enumerate(chunk):
                row, col = divmod(index, cells_wide)
                with Image.open(item["path"]) as im:
                    w_px, h_px = im.width, im.height
                w, h = m05.fit(w_px, h_px, slot_w, img_h)
                left = margin_x + col * (slot_w + GAP_H_MM) + (slot_w - w) / 2
                top = band_top + row * pitch + (img_h - h) / 2
                slide.shapes.add_picture(str(item["path"]), Mm(left), Mm(top),
                                         width=Mm(w), height=Mm(h))
                preview.paste(Image.open(item["path"]).resize((max(1, int(w * px_per_mm)),
                                                               max(1, int(h * px_per_mm)))),
                              (int(left * px_per_mm), int(top * px_per_mm)))

                cap = slide.shapes.add_textbox(Mm(margin_x + col * (slot_w + GAP_H_MM)),
                                               Mm(top + h + 0.5), Mm(slot_w),
                                               Mm(CAPTION_MM)).text_frame
                line1 = f"{CLASS_SHORT[item['code']]}  {item['branch']}"
                cap.text = line1
                cap.paragraphs[0].font.size = Pt(8)
                cap.paragraphs[0].font.bold = True
                cap.paragraphs[0].font.color.rgb = RGBColor.from_string(
                    CLASS_HUE[item["code"]].lstrip("#").upper())
                sub = cap.add_paragraph()
                sub.text = f"{item['banc_type']}  {item['body_id']}{item.get('correction', '')}"
                sub.font.size = Pt(6)
                pdraw.text(((margin_x + col * (slot_w + GAP_H_MM)) * px_per_mm,
                            (top + h + 1) * px_per_mm), line1,
                           fill=tuple(int(CLASS_HUE[item["code"]].lstrip("#")[i:i + 2], 16)
                                      for i in (0, 2, 4)))
                pdraw.text(((margin_x + col * (slot_w + GAP_H_MM)) * px_per_mm,
                            (top + h + 4) * px_per_mm),
                           f"{item['banc_type']} {item['body_id']}{item.get('correction', '')}",
                           fill=(60, 60, 60))
            content_bottom = band_top + rows_b * pitch - GAP_V_MM
            if content_bottom > PAGE_H_MM - BOTTOM_MM:
                raise SystemExit(f"[22] the portrait page overflows: a panel ends at "
                                 f"{content_bottom:.1f} mm against the "
                                 f"{PAGE_H_MM - BOTTOM_MM:.1f} mm band — fewer panels, fewer rows, "
                                 "or a shorter grid")
            band["_geometry"] = {"heading": band.get("heading"), "portraits": len(chunk),
                                 "rows": rows_b, "cols": cells_wide, "row_mm": round(row_h, 2),
                                 "top_mm": round(band_top, 1),
                                 "bottom_mm": round(content_bottom, 1)}
            cursor = content_bottom + GAP_V_MM

    written = []
    for slide_no, canvas in previews.items():
        target = m05.preview_file(out_pptx, slide_no)
        canvas.save(target)
        written.append(str(target.relative_to(be.PROJECT)))
    if save:
        out_pptx.parent.mkdir(parents=True, exist_ok=True)
        prs.save(out_pptx)
    return len(previews), cells_wide, cells_tall, written


def build_bytype_deck(rows, cells, counts, out_pptx, *, title, note, prs=None, save=True):
    """The per-mapped-type page, drawn by `05.build_deck` itself — the plate's own row builder.

    One column instead of three: `05.COLUMNS` is a module constant the builder loops over, so it is
    set to ("BANC",) for the call and restored after. Reimplementing that loop here would be a
    second plate layout that can drift from the first, which is exactly what AGENTS §7's row-order
    note warns about. Row height and column width come from the measured aspects, because
    `05.plan_layout` solves for the male-CNS/FAFB/BANC triple and there is no triple here.
    """
    from PIL import Image
    from pptx.util import Pt

    m05 = load_mod("plate05", "05_profile_plate_pptx.py")
    usable_w = PAGE_W_MM - 2 * MARGIN_X_MM
    usable_h = PAGE_H_MM - TOP_BAND_MM - BOTTOM_MM
    col_w = usable_w - LABEL_MM_GLOBAL - 2.0
    gap_v = 3.0
    row_h = (usable_h - gap_v * (len(rows) - 1)) / len(rows)
    aspects = []
    for t in rows:
        with Image.open(cells[t]) as im:
            aspects.append(im.width / im.height)
    # build_deck derives each cell's width from its own aspect at a shared height, so the height
    # has to be one that keeps even the WIDEST row inside the column.
    col_h = min(row_h - 2.0, col_w / max(aspects))
    # 05 writes the page title at the layout default (18 pt), which over a 21 mm band leaves room for
    # ONE note line — and the 12-row class-by-type page needed two, so its third line drew across the
    # first row's label (seen in the LibreOffice render, invisible to every count). The header is
    # re-sized to 12 pt after the build and gated here before it, so the promise is checked, not hoped.
    fit = header_fits(col_w + LABEL_MM_GLOBAL, TOP_BAND_MM - 5, title, note)
    if not fit["fits"]:
        raise SystemExit(f"[22] the {title[:44]}… header needs {fit['need_mm']} mm of the "
                         f"{fit['box_mm']} mm band ({fit['title_lines']} title + "
                         f"{fit['note_lines']} note lines) — shorten the note or drop a row")
    saved = m05.COLUMNS
    m05.COLUMNS = ("BANC",)
    try:
        slides, _, written = m05.build_deck(
            rows, {"BANC": cells}, {"BANC": counts}, out_pptx, title=title, note=note,
            col_h={"BANC": col_h}, col_w={"BANC": col_w}, row_h=row_h,
            rows_per_slide=len(rows), gap_v=gap_v, gap_h=0.0, top_band_mm=TOP_BAND_MM,
            label_pt=11, block_w=LABEL_MM_GLOBAL + col_w, prs=prs, save=save)
    finally:
        m05.COLUMNS = saved
    # Apply the size the gate above measured against, to the page(s) this call just added: 05 leaves
    # the title at the layout default (18 pt), and at 12 rows per page that pushes the note's second
    # line across the first row's label.
    for slide in list(prs.slides)[len(prs.slides) - slides:]:
        for sh in slide.shapes:
            if sh.has_text_frame and sh.text_frame.text.startswith(title[:40]):
                sh.text_frame.paragraphs[0].font.size = Pt(HEADER_TITLE_PT)
    return slides, col_h, written


def build_class_columns_deck(columns, out_pptx, *, title, note, prs=None, slide_start=1,
                             save=True, px_per_mm=8):
    """The class breakdown page in ONE COLUMN PER CLASS — the panels above it, opened up.

    `columns` is [{"heading", "hue", "rows": [{"label", "count", "cell", "color"}]}]. 05's row builder
    is single-column by design (it plates three volumes side by side, not two lists), so this page
    composes its own grid the same way `build_portrait_deck` does: one gutter, equal row height across
    the columns so a panel in the short column is the size of one in the tall one, and the row's FAFB
    type as its colour while the COLUMN carries the class. Rows are labelled, not numbered, so a
    reader can match each row to its plate row by name.
    """
    from PIL import Image, ImageDraw
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Mm, Pt

    m05 = load_mod("plate05", "05_profile_plate_pptx.py")
    usable_w = PAGE_W_MM - 2 * MARGIN_X_MM
    usable_h = PAGE_H_MM - TOP_BAND_MM - BOTTOM_MM
    gutter, label_w, gap = 12.0, 34.0, 3.0
    col_w = (usable_w - gutter * (len(columns) - 1)) / len(columns)
    img_w = col_w - label_w - gap
    rows_max = max(len(c["rows"]) for c in columns)
    row_h = (usable_h - PANEL_HEAD_MM - gap * (rows_max - 1)) / rows_max
    if row_h <= CAPTION_MM:
        raise SystemExit(f"[22] {rows_max} rows x {len(columns)} columns do not fit the "
                         f"{usable_h:.0f} mm band (row {row_h:.1f} mm)")
    fit = header_fits(usable_w, TOP_BAND_MM - 4, title, note)
    if not fit["fits"]:
        raise SystemExit(f"[22] the breakdown page's header needs {fit['need_mm']} mm of the "
                         f"{fit['box_mm']} mm band — shorten the note")
    if prs is None:
        prs = Presentation()
        prs.slide_width = Mm(PAGE_W_MM)
        prs.slide_height = Mm(PAGE_H_MM)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    head = slide.shapes.add_textbox(Mm(MARGIN_X_MM), Mm(3), Mm(usable_w),
                                    Mm(TOP_BAND_MM - 4)).text_frame
    head.text = title
    head.paragraphs[0].font.size = Pt(HEADER_TITLE_PT)
    para = head.add_paragraph()
    para.text = note
    para.font.size = Pt(HEADER_NOTE_PT)

    preview = Image.new("RGB", (int(PAGE_W_MM * px_per_mm), int(PAGE_H_MM * px_per_mm)), "white")
    pdraw = ImageDraw.Draw(preview)
    pdraw.text((MARGIN_X_MM * px_per_mm, 4 * px_per_mm), title, fill="black")

    for i, colspec in enumerate(columns):
        x0 = MARGIN_X_MM + i * (col_w + gutter)
        hb = slide.shapes.add_textbox(Mm(x0), Mm(TOP_BAND_MM), Mm(col_w),
                                      Mm(PANEL_HEAD_MM - 1)).text_frame
        hb.text = colspec["heading"]
        hb.paragraphs[0].font.size = Pt(10)
        hb.paragraphs[0].font.bold = True
        hue = colspec["hue"].lstrip("#").upper()
        hb.paragraphs[0].font.color.rgb = RGBColor.from_string(hue)
        pdraw.text((x0 * px_per_mm, TOP_BAND_MM * px_per_mm), colspec["heading"],
                   fill=tuple(int(hue[j:j + 2], 16) for j in (0, 2, 4)))
        y0 = TOP_BAND_MM + PANEL_HEAD_MM
        for j, row in enumerate(colspec["rows"]):
            top = y0 + j * (row_h + gap)
            lb = slide.shapes.add_textbox(Mm(x0), Mm(top), Mm(label_w), Mm(row_h)).text_frame
            lb.text = row["label"]
            lb.paragraphs[0].font.size = Pt(8)
            lb.paragraphs[0].font.bold = True
            rc = row["color"].lstrip("#").upper()
            lb.paragraphs[0].font.color.rgb = RGBColor.from_string(rc)
            cnt = lb.add_paragraph()
            cnt.text = f"{row['count']} BANC"
            cnt.font.size = Pt(7)
            cnt.font.color.rgb = RGBColor(0x40, 0x40, 0x40)
            pdraw.text((x0 * px_per_mm, (top + 2) * px_per_mm), row["label"],
                       fill=tuple(int(rc[k:k + 2], 16) for k in (0, 2, 4)))
            # The count is the gated number (each column must sum to the panel above it), so the
            # review surface has to show it: a canvas that draws only the label cannot be checked
            # for the sum the page claims.
            pdraw.text((x0 * px_per_mm, (top + 7) * px_per_mm), f"{row['count']} BANC",
                       fill=(90, 90, 90))
            with Image.open(row["cell"]) as im:
                w_px, h_px = im.width, im.height
            w, h = m05.fit(w_px, h_px, img_w, row_h)
            left = x0 + label_w + gap + (img_w - w) / 2
            slide.shapes.add_picture(str(row["cell"]), Mm(left), Mm(top + (row_h - h) / 2),
                                     width=Mm(w), height=Mm(h))
            preview.paste(Image.open(row["cell"]).resize((max(1, int(w * px_per_mm)),
                                                          max(1, int(h * px_per_mm)))),
                          (int(left * px_per_mm), int((top + (row_h - h) / 2) * px_per_mm)))
        bottom = y0 + len(colspec["rows"]) * (row_h + gap) - gap
        if bottom > PAGE_H_MM - BOTTOM_MM:
            raise SystemExit(f"[22] column {colspec['heading']!r} ends at {bottom:.1f} mm, past the "
                             f"{PAGE_H_MM - BOTTOM_MM:.1f} mm page band")

    written = []
    target = m05.preview_file(out_pptx, slide_start)
    preview.save(target)
    written.append(str(target.relative_to(be.PROJECT)))
    if save:
        out_pptx.parent.mkdir(parents=True, exist_ok=True)
        prs.save(out_pptx)
    return 1, row_h, written, {"row_mm": round(row_h, 2), "columns": [
        {"heading": c["heading"], "rows": [{"label": r["label"], "count": r["count"],
                                            "color": r["color"],
                                            "image": str(r["cell"].relative_to(be.PROJECT))}
                                           for r in c["rows"]]} for c in columns]}


def pptx_identity(path):
    """Content identity of a .pptx: its entry names and CRCs, ignoring the zip timestamps.

    A pptx is a zip, and python-pptx stamps each entry with the current time, so two saves of a
    byte-identical deck hash differently. Measured: three re-compositions of decks that had not
    changed filed three archive copies under that test. Names+CRCs are content-only, so this is
    the comparison that actually answers "did the deck change?".
    """
    import zipfile

    with zipfile.ZipFile(path) as zf:
        return frozenset((i.filename, i.CRC) for i in zf.infolist())


def place_deck(staged, live):
    """Move a freshly built deck into `figures/`, archiving only a deck that really changed.

    Returns True when the live deck was replaced.
    """
    if live.is_file() and pptx_identity(live) == pptx_identity(staged):
        staged.unlink()
        return False
    be.archive_superseded(live)
    staged.replace(live)
    return True


def check_deck(pptx_path, n_expected):
    """Re-open the deck: every portrait must be embedded, and nothing may overrun the page."""
    from pptx import Presentation

    m05 = load_mod("plate05", "05_profile_plate_pptx.py")
    prs = Presentation(str(pptx_path))
    pics = sum(1 for s in prs.slides for sh in s.shapes if sh.shape_type == 13)
    bad = m05.check_geometry(pptx_path)
    if pics != n_expected:
        raise SystemExit(f"[22] deck embeds {pics} pictures for {n_expected} portraits — a cell "
                         "was dropped between the crop folder and the page")
    if bad:
        raise SystemExit(f"[22] deck geometry overruns A4: {bad[:3]}")
    return sum(1 for _ in prs.slides), pics


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--modes", default="per-neuron,grouped",
                    help="comma list of per-neuron, per-type, per-class, grouped "
                         "(per-type = one aggregate layer per mapped FAFB type; per-class = one "
                         "panel per curator class)")
    ap.add_argument("--framing", default="content", choices=["content", "full"],
                    help="content = 12.content_crop, the arbor alone (the plate's cells); "
                         "full = the exporter's own frame, which keeps the whole brain mesh "
                         "so the arbor's location in the brain stays readable")
    ap.add_argument("--scope", default="all", choices=["all", "annotated"],
                    help="all = every unmatched pool target (77); annotated = only the coded rows, "
                         "which is a moving count (22 on the curator's final 2026-10-05 pass) and is "
                         "printed by the run rather than assumed here")
    ap.add_argument("--views", default="front")
    ap.add_argument("--grid", default="auto",
                    help="portrait grid as WxH (e.g. 3x6); 'auto' solves it from the measured "
                         "aspect, which is what the 77-neuron deck uses")
    ap.add_argument("--portrait-order", default="plate", choices=["plate", "class"],
                    help="plate = the anatomical order of user_data/clock_plate_row_order.csv "
                         "(the default since annot1); class = the curator's letters, so the 10 "
                         "fragments precede the 12 wrong typings and the page matches the class "
                         "panels above it")
    ap.add_argument("--viewport", default="1600x900")
    ap.add_argument("--scale", type=int, default=2)
    ap.add_argument("--no-deck", action="store_true")
    ap.add_argument("--skip-render", action="store_true",
                    help="rebuild the sheets, the deck and the manifest from this stamp's own pixels")
    args = ap.parse_args()

    be.use_drocat()
    import pandas as pd

    if args.views != "front":
        print("[22] note: only the front view is kept — a side view of a fragment cannot be "
              "told from a fragment, so the second camera added no evidence")
    views = [v.strip() for v in args.views.split(",") if v.strip()]
    args.grid_raw, args.grid = args.grid, parse_grid(args.grid)
    if args.grid is None and not args.no_deck:
        live = be.FIGURES / f"{be.PRODUCER}-tmvev_unmatched-{args.scope}.pptx"
        inherited = stated_grid(live)
        if inherited:
            args.grid = inherited
            args.grid_raw = (f"{inherited[0]}x{inherited[1]} inherited from the live deck's "
                             f"note line ({live.name})")
            print(f"[22] --grid auto, but {live.name} states {inherited[0]} x {inherited[1]}: "
                  "keeping the grid the page declares, because re-solving it would rebuild this "
                  "figure into a different page count than the one it is cited as")

    hand = pd.read_csv(be.PROJECT / HAND, dtype=str, keep_default_na=False)
    run = pd.read_csv(be.PROJECT / CELL / "validation/pool_categories_annotation.csv",
                      dtype=str, keep_default_na=False)
    run = run[run["category"] == "unmatched"]
    print(f"[22] hand table {len(hand)} rows | run unmatched rows {len(run)} "
          f"| codes {dict(hand.unmatched_annotation.value_counts())}")
    keys = agree(hand, run)
    if len({b for b, _, _ in keys}) != len(keys):
        raise SystemExit("[22] a bodyId is annotated on more than one branch — the per-neuron "
                         "scene would draw it twice under two labels; decide the key before rendering")
    if args.scope == "annotated":
        hand = hand[hand.unmatched_annotation != ""]
    print(f"[22] scope {args.scope}: {len(hand)} neurons "
          f"| {hand.branch_source_type.nunique()} mapped FAFB types "
          f"| {len({(r.branch_source_type, r.branch_target_type) for r in hand.itertuples()})} branches")

    idx = pd.read_parquet(be.NEURON_INDEXES / DATASET / "neuron_index.parquet")
    idx["bodyId"] = idx["bodyId"].astype(str)
    k = idx.set_index("bodyId")
    missing = [b for b in hand.target_bodyId if b not in k.index]
    if missing:
        raise SystemExit(f"[22] {len(missing)} annotated bodyIds are not in {DATASET}: {missing[:3]}")

    rows = []
    for _, x in hand.iterrows():
        b = x.target_bodyId
        size = float(x.size_as_published_in_pool_categories or 0)
        rows.append({**x.to_dict(),
                     "banc_type": str(k.at[b, "type"]),
                     "banc_Class": str(k.at[b, "Class"]) if "Class" in k.columns else "",
                     "cable_nm": float(k.at[b, "Cable length (nm)"]),
                     "size_flag": "size<=0 in the export" if size <= 0 else "ok"})
    bad = [r for r in rows if r["size_flag"] != "ok"]
    if bad:
        print(f"[22] {len(rows)} neurons resolved | {len(bad)} carry a published size of 0 or negative "
              f"while their cable length is {min(r['cable_nm'] for r in bad):.0f}-"
              f"{max(r['cable_nm'] for r in bad):.0f} nm — the spatial-caliber gate reads that column")
    else:
        print(f"[22] {len(rows)} neurons resolved, all with a positive published size")

    pal = load_mod("exp04", "04_export_clock_profiles.py")
    want_types = sorted({r["branch_source_type"] for r in rows})
    hues = pal.load_palette(want_types)
    print(f"[22] palette: all {len(want_types)} mapped FAFB types resolved from "
          f"user_data/clock_neuron_palette.csv (plate colours, so a portrait here matches its "
          f"plate row)")

    out_root = be.RAW / "skeleton_profiles" / f"{be.PRODUCER}-unmatched-annot-{args.stamp}"
    # One folder per run under data/processed/, the way figures/ holds one folder per deck: the
    # crops, the aggregate cells and the layer inventory of a run belong together, so a superseded
    # run is one directory to move rather than four loose names to glob.
    run_dir = be.PROCESSED / f"{be.PRODUCER}-unmatched-annot-{args.stamp}"
    manifest = {"stamp": args.stamp, "cell": CELL, "scope": args.scope, "views": views,
                "framing": args.framing, "definitions": DEFINITION, "class_hues": CLASS_HUE,
                "fafb_hues": hues, "neurons": rows, "scenes": [], "run_dir": None, "deck": None}
    deck_parts = {"aggregates": []}
    # The page plan, not a fixed order: this deck can carry TWO aggregate pages (the class panels and
    # their type breakdown) and the portraits can sit between them, which a hardcoded
    # "aggregate then portraits" could not say. Each mode appends the page it produced, so
    # `--modes per-class,per-neuron,class-by-type` lays out exactly that order.
    page_plan = []
    order = pd.read_csv(be.USER_DATA / "clock_plate_row_order.csv",
                        dtype=str, keep_default_na=False)
    rank = {r.fafb_type.strip(): int(r.rank) for r in order.itertuples()}
    modes = [m.strip() for m in args.modes.split(",") if m.strip()]
    unknown = sorted(set(modes) - {"per-neuron", "per-type", "per-class", "class-by-type", "grouped"})
    if unknown:
        raise SystemExit(f"[22] --modes: unknown {unknown} "
                         "(per-neuron, per-type, per-class, class-by-type, grouped)")

    for mode in modes:
        if mode == "per-neuron":
            labels = [f"{CLASS_SHORT[r['unmatched_annotation']]} "
                      f"{r['branch_source_type']}->{r['branch_target_type']} "
                      f"{r['target_bodyId']}{correction(r)}" for r in rows]
            groups = [[r["target_bodyId"]] for r in rows]
            colors = [CLASS_HUE[r["unmatched_annotation"]] for r in rows]
            granularity = "legend"
            want = len(rows) * len(views)
        elif mode == "per-type":
            # One aggregate layer per MAPPED FAFB type: the plate's row, but for this population.
            # Members of a type keep that type's palette hue, so the row reads as one ink — the
            # same colour rule as 05/07, where a group is drawn in its type's colour.
            types = sorted({r["branch_source_type"] for r in rows}, key=lambda t: rank[t])
            labels = list(types)
            groups = [[r["target_bodyId"] for r in rows
                       if r["branch_source_type"] == t] for t in types]
            colors = [hues[t] for t in types]
            granularity = "layer"
            want = len(labels) * len(views)
        elif mode == "per-class":
            # One aggregate panel per CURATOR CLASS — the two ways a mapping can fail. `per-type`
            # answers WHERE the failure landed; this answers WHAT the curator saw, which is the split
            # the whole curation argues (fragments only = the trace is not a cell; wrong typing = the
            # trace is a cell, mislabelled). Colour keys to the class for that reason, the one place
            # in this script where ink is not the FAFB type's plate hue.
            codes = [c for c in CLASS_ORDER if any(r["unmatched_annotation"] == c for r in rows)]
            labels = [DEFINITION[c] for c in codes]
            groups = [[r["target_bodyId"] for r in rows if r["unmatched_annotation"] == c]
                      for c in codes]
            colors = [CLASS_HUE[c] for c in codes]
            # The classes are a partition of the shown rows: a neuron in two panels or in none would
            # make the panel counts a comparison of two different populations.
            if sum(len(g) for g in groups) != len(rows) or len({b for g in groups for b in g}) != len(rows):
                raise SystemExit(f"[22] per-class: {sum(len(g) for g in groups)} members over "
                                 f"{len(rows)} rows — the class groups must partition them exactly")
            granularity = "layer"
            want = len(labels) * len(views)
        elif mode == "class-by-type":
            # Page 1's panels, broken down by the FAFB type each failure sits on. The CLASS leads the
            # label and the sort, because this page answers "what is inside the fragment panel?" —
            # `grouped` answers the opposite question (`{type} :: {class}`, the validator's own layer
            # convention) and stays untouched for that reason. Colour is the type's plate hue, so a
            # row here matches its row on the plate; the class is in the name, which is what the
            # ordering is for.
            keys_t = sorted({(r["unmatched_annotation"], r["branch_source_type"]) for r in rows},
                            key=lambda k: (CLASS_ORDER.index(k[0]), rank[k[1]], k[1]))
            labels = [f"{DEFINITION[c]} :: {t}" for c, t in keys_t]
            groups = [[r["target_bodyId"] for r in rows
                       if (r["unmatched_annotation"], r["branch_source_type"]) == (c, t)]
                      for c, t in keys_t]
            colors = [hues[t] for _, t in keys_t]
            # The class each row belongs to, kept parallel to `labels` so the aggregate page can
            # group its rows into one column per class rather than one long list of twelve.
            class_keys = [c for c, _t in keys_t]
            if (sum(len(g) for g in groups) != len(rows)
                    or len({b for g in groups for b in g}) != len(rows)):
                raise SystemExit(f"[22] class-by-type: {sum(len(g) for g in groups)} members over "
                                 f"{len(rows)} rows — the (class, type) groups must partition them")
            granularity = "layer"
            want = len(labels) * len(views)
        else:
            # Layer label follows the run's own scene convention `{group} :: {category}`
            # (mapping_validation_visualize.py), so a reader can compare this page with the ones
            # the validator wrote without learning a second naming scheme.
            keys_g = sorted({(r["branch_source_type"], r["unmatched_annotation"]) for r in rows},
                            key=lambda t: (t[0], CLASS_ORDER.index(t[1])))
            labels = [f"{t} :: {CLASS_SHORT[c]}" for t, c in keys_g]
            groups = [[r["target_bodyId"] for r in rows
                       if (r["branch_source_type"], r["unmatched_annotation"]) == (t, c)]
                      for t, c in keys_g]
            # Colour is keyed to the FAFB type, the same ink the plate uses, so a portrait here
            # matches its row there; the annotation class rides in the layer NAME. Keying colour
            # off the class instead would collapse 11 types into 4 hues and lose the grouping.
            colors = [hues[t] for t, _ in keys_g]
            granularity = "layer"
            want = len(labels) * len(views)

        out_dir = out_root / "BANC"
        print(f"[22] {mode}: {len(labels)} layer(s), {want} profile PNGs expected")
        if args.skip_render:
            # Rebuild from THIS mode's scene only: taking every plot-3d_* under the stamp pooled
            # two different groupings into one sheet whose second half could not be captioned.
            scenes = [sc for sc in sorted(out_root.glob("BANC/plot-3d_*"))
                      if (sc / "viz_layer_info.csv").is_file()
                      and pd.read_csv(sc / "viz_layer_info.csv", dtype=str,
                                      keep_default_na=False).layer.nunique() == len(labels)]
            if not scenes:
                raise SystemExit(f"[22] --skip-render, but no {mode} scene with {len(labels)} "
                                 f"layers exists under {out_root}")
            scene, htmls, pngs = scenes[-1], sorted(scenes[-1].glob("*.html")), None
            if not htmls:
                raise SystemExit(f"[22] {scene.name} holds no page HTML")
            prof = scene / "individual_profiles"
            pngs = sorted(p for p in (prof.rglob("*.png") if prof.is_dir() else [])
                          if p.name.split("_")[0] in views)
            layers_drawn = None
            manifest["scenes"].append({"mode": mode, "scene": str(scene.relative_to(be.PROJECT)),
                                       "page": str(htmls[0].relative_to(be.PROJECT)),
                                       "granularity": granularity, "layers": len(labels),
                                       "layer_labels": labels, "profiles": len(pngs),
                                       "expected": want, "rebuilt": True})
            print(f"[22] {mode}: rebuilt from {scene.name} | {len(pngs)} profiles (expected {want})")
            if want and len(pngs) < want:
                raise SystemExit(f"[22] {mode}: {len(pngs)} PNGs on disk for {want} expected")
        else:
            out_dir.mkdir(parents=True, exist_ok=True)
            # DROCAT names the scene folder from its own clock and a layer-name digest, never from
            # --stamp, and the digest sorts by the FIRST label. So the new scene is found by
            # diffing the directory, not by taking sorted(...)[-1] — that picked the per-neuron
            # page for a second mode and silently re-exported the wrong profiles.
            before = {p.name for p in out_dir.glob("plot-3d_*")}
            from visualize_skeleton import VisualizeSkeleton, export_individuals_from_html

            vs = VisualizeSkeleton(
                dataset=DATASET, token="", output_dir=str(out_dir),
                neuron_layers=[[int(b) for b in g] for g in groups],
                custom_layer_names=labels, neuron_colors=colors,
                legend_mode="layer", skip_synapse=True, neuron_alpha=0.5,
                skeleton_mode="tube", synapse_mode="cone", brain_mesh="native",
                brain_mesh_color=(44, 160, 44, 0.02), vnc_mesh=False, mesh_roi=[],
                cache_neurons=True, cache_synapses=True,
                export_views=False, show_fig=False, verbose="simple",
                export_method="webdriver", export_scale=args.scale)
            vs.plot_neurons()
            fresh = sorted({p.name for p in out_dir.glob("plot-3d_*")} - before)
            if not fresh:
                raise SystemExit(f"[22] {mode}: plot_neurons() wrote no new scene folder in {out_dir}")
            scene = out_dir / fresh[-1]
            htmls = sorted(scene.glob("*.html"))
            if not htmls:
                raise SystemExit(f"[22] {mode}: {scene.name} holds no page HTML")
            page = htmls[0]
            w, h = (int(v) for v in args.viewport.lower().split("x"))
            export_individuals_from_html(
                str(page), output_dir=str(page.parent / "individual_profiles"),
                granularity=granularity, views=views, scale=args.scale, width=w, height=h,
                auto_crop=True, background_color=None, verbose=True)
            pngs = sorted(p for p in (page.parent / "individual_profiles").rglob("*.png")
                          if p.name.split("_")[0] in views)
            if want and len(pngs) < want:
                raise SystemExit(f"[22] exported {len(pngs)} PNGs for {want} — a skeleton fetch "
                                 "failed silently; do not cite the scene until that is resolved")
            layers_drawn = len({r.get("layer") for r in
                                pd.read_csv(scene / "viz_layer_info.csv",
                                            dtype=str, keep_default_na=False).to_dict("records")}) \
                if (scene / "viz_layer_info.csv").is_file() else None
            manifest["scenes"].append({"mode": mode, "scene": str(scene.relative_to(be.PROJECT)),
                                       "page": str(page.relative_to(be.PROJECT)),
                                       "granularity": granularity, "layers": len(labels),
                                       "layer_labels": labels,
                                       "layers_in_page_export": layers_drawn,
                                       "profiles": len(pngs), "expected": want})
            print(f"[22] {mode}: page {page.relative_to(be.PROJECT)} | {len(pngs)} profiles "
                  f"(expected {want}) | layers in page {layers_drawn}")

            # A profile cut by the viewport cannot be recovered by cropping (AGENTS §7): at
            # 900x900 a wide arbor lands on L=0 R=0. The gate is at 2 px, not 05's 8, because
            # export_individuals_from_html already auto-crops each cell to its own content.
            m05 = load_mod("plate05", "05_profile_plate_pptx.py")
            from PIL import Image
            cut = []
            for p in pngs:
                with Image.open(p) as im:
                    box = m05.content_bbox(im)
                    if box and min(box[0], im.width - box[2], box[1], im.height - box[3]) < 2:
                        cut.append(p.name)
            if cut:
                raise SystemExit(f"[22] {mode}: {len(cut)} profiles touch the frame "
                                 f"({cut[:3]}) — re-render at a wider viewport before citing them")

        if mode == "grouped":
            run_dir.mkdir(parents=True, exist_ok=True)
            inv = run_dir / "layers.csv"
            pd.DataFrame([{"layer": l, "fafb_type": t, "annotation_code": c,
                           "annotation_definition": DEFINITION[c],
                           "n_neurons": len(g), "body_ids": ";".join(g), "color": colors[i]}
                          for i, ((t, c), l, g) in enumerate(zip(keys_g, labels, groups))
                          ]).to_csv(inv, index=False, lineterminator="\n")
            manifest["layer_inventory"] = str(inv.relative_to(be.PROJECT))
            print(f"[22] grouped: {len(labels)} (FAFB type :: class) layers | "
                  f"{sum(len(g) for g in groups)} neurons | inventory -> "
                  f"{inv.relative_to(be.PROJECT)}")
            continue

        if mode in ("per-type", "per-class", "class-by-type"):
            # The aggregate page keeps the exporter's own frame: what an aggregate has to show is
            # WHERE IN THE BRAIN each group's arbours sit, and a content crop answers that question
            # by deleting it. `--framing content` therefore applies to the individual portraits
            # only, and says so here rather than silently cropping the map away.
            from PIL import Image

            run_dir.mkdir(parents=True, exist_ok=True)
            cell_dir = run_dir / "bytype"
            cell_dir.mkdir(parents=True, exist_ok=True)
            cells, counts, unmatched = {}, {}, []
            for l, g in zip(labels, groups):
                toks = [t for t in re.split(r"\W+", l) if t]
                hits = [p for p in pngs if all(t in p.name for t in toks)]
                if len(hits) != 1:
                    unmatched.append((l, [h.name for h in hits]))
                    continue
                with Image.open(hits[0]) as im:
                    # A label may carry " :: " (class-by-type), so the FILE name is sanitized to
                    # word chars — a colon is legal in a POSIX name and a nightmare in a Finder path.
                    out = cell_dir / f"{re.sub(r'[^0-9A-Za-z._-]+', '_', l)}.png"
                    im.convert("RGB").save(out)
                cells[l], counts[l] = out, len(g)
            if unmatched:
                raise SystemExit(f"[22] {mode}: {unmatched[:2]} — a layer whose profile cannot be "
                                 "matched to its label cannot be placed on the page")
            if args.framing == "content":
                print(f"[22] {mode}: keeping the full-brain frame — the aggregate's subject is "
                      "where the arbours sit, which a content crop removes")
            # The page's own words travel with the grouping, because each aggregate mode reads a
            # different question: per-type says "one row per mapped FAFB type", per-class says "one
            # panel per curator class", class-by-type says "page 1's panels, broken down". Hardcoding
            # any one of them would mislabel the other two.
            page_words = {
                "per-type": {"kind": "per-mapped-type",
                             "tail": "aggregated per mapped FAFB type",
                             "note": ("one row per mapped FAFB type, drawn in that type's plate "
                                      "colour | n = neurons pooled on that branch"),
                             "label": "fafb_type"},
                "per-class": {"kind": "per-annotation-class",
                              "tail": "grouped by what the curator found",
                              "note": ("one panel per curator class, drawn in that class's hue "
                                       "| n = neurons whose mapping failed that way | the class is "
                                       "the curator's letter, not the mapper's type"),
                              "label": "annotation_class"},
                "class-by-type": {
                    "kind": "class-broken-down-by-mapped-type",
                    "tail": "the class panels, broken down by mapped FAFB type",
                    "note": ("one column per curator class, one row per mapped FAFB type inside it, "
                             "each column summing to the panel above it, drawn in the type's plate "
                             "colour | n = neurons of that class on that branch"),
                    "label": "annotation_class_and_fafb_type"},
            }[mode]
            columns = None
            if mode == "class-by-type":
                # TWO COLUMNS, one per curator class: the page opens up the panels above it, so it is
                # laid out on the axis they are. A single 12-row list made the reader match each type
                # against the class by eye; a column per class puts every row under its own heading.
                # The sum is checked against the class counted from `rows`, not from the grouping's own
                # labels, because a grouping that silently lost a type would otherwise shrink a panel
                # without saying so.
                columns = []
                for c in [k for k in CLASS_ORDER if k in class_keys]:
                    at = [i for i, kc in enumerate(class_keys) if kc == c]
                    n_cls = sum(1 for r in rows if r["unmatched_annotation"] == c)
                    n_col = sum(counts[labels[i]] for i in at)
                    if n_col != n_cls:
                        raise SystemExit(f"[22] class-by-type: the {DEFINITION[c]!r} column sums to "
                                         f"{n_col} neurons over the {n_cls} that carry that class")
                    columns.append({"heading": f"{DEFINITION[c]} - {n_cls} neurons",
                                    "hue": CLASS_HUE[c],
                                    "rows": [{"label": labels[i].split(" :: ", 1)[1],
                                              "count": counts[labels[i]], "cell": cells[labels[i]],
                                              "color": colors[i]} for i in at]})
            deck_parts["aggregates"].append({"rows": labels, "cells": cells, "counts": counts,
                                             "col_h": None, "colors": dict(zip(labels, colors)),
                                             "columns": columns, **page_words})
            page_plan.append(("aggregate", len(deck_parts["aggregates"]) - 1))
            print(f"[22] {mode}: {len(labels)} panels "
                  f"({', '.join(f'{l} {counts[l]}' for l in labels)}) collected for the deck")
            continue

        m12 = load_mod("lookalike12", "12_route_lookalike_scene.py")
        # BodyId -> what a caption needs. The contact sheet that used to be built from this is
        # gone: the deck is the review surface for exactly these PNGs, and 12.build_sheet remains
        # 12's own tool. The map still carries the curator's class and the branch the neuron
        # failed on first, because that is what a caption must say.
        rows_by_id = {r["target_bodyId"]: {
            "banc_type": f"{CLASS_SHORT[r['unmatched_annotation']]} "
                         f"{r['branch_source_type']}->{r['branch_target_type']}",
            "banc_Class": r["banc_type"]} for r in rows}

        if args.no_deck:
            continue
        # Portraits: the deck embeds the intermediates it is built from, so those files are written
        # out first and can be hashed against the deck (AGENTS §7, row-order verification).
        # `--framing content` stores 12.content_crop (the arbor alone, the plate's cells);
        # `full` stores the exporter's frame, which keeps the whole brain mesh around it.
        crop_dir = run_dir / f"portraits-{args.framing}"
        crop_dir.mkdir(parents=True, exist_ok=True)
        from PIL import Image

        portraits = []
        for p in pngs:
            hits = [b for b in rows_by_id if b in p.name]
            if len(hits) != 1:
                raise SystemExit(f"[22] {p.name} maps to {len(hits)} neurons — a portrait that "
                                 "cannot be attributed cannot be captioned")
            r = next(x for x in rows if x["target_bodyId"] == hits[0])
            with Image.open(p) as im:
                pic = m12.content_crop(im) if args.framing == "content" else im.convert("RGB")
                target = crop_dir / f"px_{r['target_bodyId']}.png"
                pic.save(target)
            portraits.append({"path": target, "code": r["unmatched_annotation"],
                              "branch": f"{r['branch_source_type']}->{r['branch_target_type']}",
                              "banc_type": r["banc_type"], "body_id": r["target_bodyId"],
                              "correction": correction(r),
                              "crop_px": list(pic.size)})
        if len(portraits) != len(rows):
            raise SystemExit(f"[22] {len(portraits)} portraits for {len(rows)} neurons")
        # The deck reads in PLATE order (user_data/clock_plate_row_order.csv), not the export's
        # row order: a reader holding the deck and the plate should not have to relearn the
        # anatomical sequence. The scene keeps the export's order on purpose, so its legend can
        # be diffed line-for-line against pool_categories_annotation.csv. 05's rule applies —
        # a type missing from the curated order is an error, never a silently dropped row.
        unknown = sorted({p["branch"].split("->")[0] for p in portraits} - set(rank))
        if unknown:
            raise SystemExit(f"[22] user_data/clock_plate_row_order.csv has no rank for {unknown} "
                             "— sorting would drop those portraits")
        if args.portrait_order == "class":
            # The 10 fragments first, then the 12 wrong typings: the page reads in the same order and
            # the same two hues as the panels above it. Inside a class the plate's anatomical order
            # still holds, so the re-grouping costs the reader nothing they had before.
            portraits.sort(key=lambda p: (CLASS_ORDER.index(p["code"]),
                                          rank[p["branch"].split("->")[0]], p["body_id"]))
        else:
            portraits.sort(key=lambda p: (rank[p["branch"].split("->")[0]],
                                          CLASS_ORDER.index(p["code"]), p["body_id"]))
        deck_parts["portraits"] = portraits
        page_plan.append(("portraits", None))
        print(f"[22] per-neuron: {len(portraits)} {args.framing}-framed portraits collected "
              f"for the deck (order: {args.portrait_order})")

    # One deck per run, in the order the MODES were asked for: `page_plan` carries one entry per page
    # this run produced, so `--modes per-class,per-neuron,class-by-type` lays out class panels, then
    # the portraits, then their type breakdown. (Before annot10 the order was hardcoded as
    # "aggregate first, portraits last", which could not put a second aggregate page after them.)
    # Composing them in one run is the point: a reader who gets the deck gets every half of the same
    # argument, and the pages cannot drift apart into different files with different titles.
    if deck_parts and not args.no_deck:
        m05 = load_mod("plate05", "05_profile_plate_pptx.py")
        deck = be.FIGURES / f"{be.PRODUCER}-tmvev_unmatched-{args.scope}.pptx"
        staged = deck.with_name(deck.stem + ".staged.pptx")
        head = (f"TM VEV FAFB->BANC {args.scope}: {len(rows)} unmatched pool targets, front view")
        # The grade used to be a hardcoded sentence claiming DROCAT was dirty; measured now, so a
        # clean head cannot be published as a dirty one and vice versa (AGENTS.md §5).
        # Measured at COMPOSE time, though, while a `--skip-render` page's pixels belong to an earlier
        # render — so the two are named separately. Measured on annot10: annot9's render ran on a clean
        # `2154785e`, the recomposition of those same pixels ran on the same sha with the tree dirty,
        # and one word would have graded a clean render as an unquotable figure (or the reverse).
        prov = be.provenance()
        sha7 = str(prov["drocat_sha"])[:7]
        dirty = "dirty" if prov["drocat_dirty"] else "clean"
        drawn = sorted({m for s in manifest["scenes"] if s.get("rebuilt")
                        for m in re.findall(r"\d{8}_\d{6}", s["scene"])})
        # The scene stamps are DROCAT's own render clock, so the span names the pixels' provenance
        # without a second record. The source run is already the note's first field.
        grade = (f"pixels from the {drawn[0]}..{drawn[-1][-6:]} renders, composed on DROCAT "
                 f"{sha7} {dirty}" if len(drawn) > 1 else
                 f"pixels from the {drawn[0]} render, composed on DROCAT {sha7} {dirty}" if drawn else
                 f"pixels rendered here on DROCAT {sha7} {dirty}")
        n_corr = sum(1 for r in rows if str(r.get("human_verified_type", "")).strip())
        # The order the page is actually drawn in, said in the page's own words. A note that claims
        # "plate order" over a class-ordered page is the prose-vs-data defect in the other direction.
        # The class HUES are listed only when the page is one grid: with two panels each heading is
        # already painted in its class hue, and repeating the legend is what overflowed the band.
        present = [c for c in CLASS_ORDER if any(r["unmatched_annotation"] == c for r in rows)]
        census = {c: sum(1 for r in rows if r["unmatched_annotation"] == c) for c in present}
        if args.portrait_order == "class":
            legend = "two panels, one per curator class: " + ", ".join(
                f"{DEFINITION[c]} {census[c]}" for c in present)
        else:
            legend = ("colour = annotation class ("
                      + ", ".join(f"{CLASS_SHORT[c]} {CLASS_HUE[c]}" for c in present) + ")")
        order_phrase = ("portraits in plate order (anatomical)"
                        if args.portrait_order == "plate" else "portraits in class order")
        note = (f"{CELL.split('/')[-1]} | {legend} | "
                f"[is TYPE] = the mapping was rejected and a person verified TYPE by eye "
                f"({n_corr} of these) | "
                f"{'whole-brain frame' if args.framing == 'full' else 'content crop'} | "
                f"{order_phrase} | {grade}")
        prs = m05.new_deck()
        page, want_pics = 1, 0
        entry = {"path": str(deck.relative_to(be.PROJECT)), "scope": args.scope,
                 "framing": args.framing, "pages": [], "previews": []}
        for kind, index in page_plan:
            if kind == "portraits":
                pr8 = deck_parts["portraits"]
                bands = None
                if args.portrait_order == "class":
                    # One GRID per curator class on the same page, each heading painted in its class
                    # hue, both sharing the column count so a cell in one panel is the size of a cell
                    # in the other. The order flag implies the split: asking for class order and then
                    # drawing one 22-cell grid would sort the page and lose the panels.
                    present_c = [c for c in CLASS_ORDER if any(x["code"] == c for x in pr8)]
                    bands = [{"heading": f"{DEFINITION[c]} - "
                                         f"{sum(1 for x in pr8 if x['code'] == c)} neurons",
                              "hue": CLASS_HUE[c],
                              "items": [x for x in pr8 if x["code"] == c]} for c in present_c]
                n3, cw, ct, prev3 = build_portrait_deck(
                    pr8, deck, title=f"{head} — individual portraits", note=note,
                    prs=prs, slide_start=page, save=False, grid=args.grid, bands=bands)
                entry["pages"].append({
                    "kind": "individual portraits", "slides": n3,
                    "order": args.portrait_order,
                    "panels": [b.get("_geometry") for b in (bands or [])] or None,
                    "grid": f"{cw} wide x {ct} tall", "cells_per_slide": cw * ct,
                    "grid_source": (f"--grid {args.grid_raw}" if args.grid
                                    else "solved from the measured aspect"),
                    "portraits": [{"body_id": x["body_id"], "code": x["code"],
                                   "crop_px": x["crop_px"],
                                   "path": str(x["path"].relative_to(be.PROJECT))} for x in pr8]})
                entry["previews"] += prev3
                page += n3
                want_pics += len(pr8)
                continue
            bt = deck_parts["aggregates"][index]
            t2 = (f"{head.rsplit(',', 1)[0]}, {bt['tail']}")
            # `deck`, not `staged`: with save=False the path is only the ROOT the previews are
            # named from, and handing it the scratch name wrote them into
            # `figures/<stem>.staged/` — measured on the first combined build.
            if bt["columns"]:
                n2, col_h2, prev2, spec2 = build_class_columns_deck(
                    bt["columns"], deck, title=t2,
                    note=f"{CELL.split('/')[-1]} | {bt['note']}",
                    prs=prs, slide_start=page, save=False)
                entry["pages"].append({"kind": bt["kind"], "slides": n2,
                                       "layout": "one column per curator class",
                                       "columns_per_class": len(spec2["columns"]), **spec2,
                                       "rows_flat": [{
                                           bt["label"]: l, "n_neurons": bt["counts"][l],
                                           "color": bt["colors"][l]} for l in bt["rows"]]})
            else:
                n2, col_h2, prev2 = build_bytype_deck(
                    bt["rows"], bt["cells"], bt["counts"], deck, title=t2,
                    note=f"{CELL.split('/')[-1]} | {bt['note']}",
                    prs=prs, save=False)
                entry["pages"].append({
                    "kind": bt["kind"], "slides": n2, "row_mm": round(col_h2, 2),
                    "rows": [{bt["label"]: l, "n_neurons": bt["counts"][l], "color": bt["colors"][l],
                              "image": str(bt["cells"][l].relative_to(be.PROJECT))}
                             for l in bt["rows"]]})
            page += n2
            want_pics += len(bt["rows"])
            entry["previews"] += prev2
        prs.save(str(staged))
        n_slides, pics = check_deck(staged, want_pics)
        placed = place_deck(staged, deck)
        # Unlike 05, this run does not archive the preview folder first, so a deck that loses a
        # page (3 -> 2 when the portraits compact into one) would leave the old page 3 beside it.
        gone = m05.prune_previews(deck, n_slides)
        entry.update({"slides": n_slides, "pictures": pics, "replaced_a_deck": placed,
                      "pruned_previews": gone})
        manifest["deck"] = entry
        print(f"[22] deck {deck.relative_to(be.PROJECT)}: {n_slides} page(s), {pics} pictures "
              f"({' + '.join(p['kind'] for p in entry['pages'])}), "
              f"{'replaced a changed deck' if placed else 'deck unchanged'} | "
              f"previews {len(entry['previews'])} written"
              + (f" | pruned {gone}" if gone else ""))

    # The topic carries the stamp: a fixed topic makes a second run of the day overwrite the first's
    # manifest inside an already-described folder -- the same defect 01 carried until 2026-10-02.
    manifest["run_dir"] = str(run_dir.relative_to(be.PROJECT)) if run_dir.is_dir() else None
    rec = be.new_record(f"{be.PRODUCER}-tmvev-unmatched-annotation-scene-{args.stamp}")
    (rec / "annotation_scene_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(rec)
    print(f"[22] record -> {rec.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
