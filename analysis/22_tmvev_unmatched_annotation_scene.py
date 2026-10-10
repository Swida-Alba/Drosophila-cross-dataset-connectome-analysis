#!/usr/bin/env python
"""22: the hand-annotated `unmatched` BANC pool targets — front view, a portrait deck,
and one scene grouped and coloured by mapped FAFB type and annotation class.

Question
    The 2026-10-03 family/curated FAFB->banc_v888 cell leaves 77 of its 198 pool targets with
    `pool_categories.csv -> category == 'unmatched'`. The curator has gone through them by eye, and on
    the final 2026-10-05 pass codes **22** of the 77 (`f` fragments only 10, `x` wrong typing 12 — the
    letter `s` was retired that day) and leaves **55** blank, the blank meaning they FIT the morphology
    of the branch (`user_data/tmvev_banc_unmatched_annotations.csv`; the 10-03 first cut was 17/60).
    Those 22 are THREE dispositions, not two: `16.token_for()` splits the letter `x` on what the
    curator's second column said, so 6 of them are a wrong typing RETYPED by eye onto a clock type (the
    neuron stays in the validated table) and 6 are EXCLUDED, nothing clock-like named (the neuron is
    removed). Can all 77 be shown the way the run itself shows neurons — one labelled layer per neuron,
    plus scenes grouped by disposition and by (disposition, mapped FAFB type) — so the codes, and more
    importantly the 55 un-coded ones, are reviewable rather than asserted? A page grouped by LETTER
    would draw one panel for those two opposite outcomes, which is how the figure would end up arguing
    against the curation it is supposed to review.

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
    `--modes` picks the groupings. Everything but `per-type` groups on the DISPOSITION TOKEN that
    `16.token_for()` writes from the curator's letter plus what they verified beside it — not on the
    letter, because since the 2026-10-05 final pass the letter `x` is two opposite acts. The modes:
    `per-neuron` (one layer per neuron), `per-type` (one aggregate layer per mapped FAFB type),
    `per-class` (one aggregate panel per disposition — on this population three: `fragments only` 10,
    `wrong typing, retyped by eye` 6 and `wrong typing, excluded` 6), `class-by-type` (page 1's panels
    broken down by mapped FAFB type — ONE COLUMN PER DISPOSITION, each column's rows summing to the
    panel above it, coloured by the type's plate hue, and drawn at the portrait page's cell size: that
    box is GIVEN to the builder by the page which earned it, or measured out of the live deck by
    `portrait_cell_box()`, and `check_cell_equality()` reads both pages back out of the saved bytes, so
    a panel here and a portrait there are the same millimetres by measurement rather than by assertion)
    and `grouped` (`{FAFB type} :: {disposition}`,
    the validator's own convention). `--portrait-order class` draws the portrait page as ONE GRID PER
    DISPOSITION on a single page — 10 fragments, then the 6 the curator retyped, then the 6 excluded —
    each under a heading painted in its group hue, all sharing the `--grid` column count so a cell in
    any panel is the size of a cell in another — where the default `plate` keeps one grid in the
    anatomical order;
    the page's own note says which it drew, because a note claiming one order over a page drawn in
    another is the prose-vs-data defect. Pages come out in `--modes` order.
    `data/processed/<producer>-unmatched-annot-<stamp>/` — everything the run derived, one folder:
    `portraits-<framing>/px_<bodyId>.png` (what the deck embeds; `content` = the arbor alone via
    `12.content_crop`, `full` = the exporter's whole-brain frame), `bytype/<FAFB type>.png` (the
    aggregate cells) and `layers.csv` (the grouped scene's layer inventory).
    `figures/<producer>-tmvev_unmatched-<scope>.pptx` — one deck, its pages in `--modes` order (the
    2026-10-05 figure is `per-class,per-neuron,class-by-type`: the three disposition panels, the 22
    portraits in three grids, then the 14 type rows in three columns) — with its page previews in
    `figures/<producer>-tmvev_unmatched-<scope>/<n>.png` (`05.preview_file`). Every text box on the
    page is gated before it is drawn (`header_fits` for the header, a solved point size plus a refusal
    for a column heading): a python-pptx box does not clip, and an over-long line draws straight
    through the row beneath it.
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

# The axis EVERY page is organised on is the disposition TOKEN, not the curator's letter. Since the
# 2026-10-05 final pass one letter (`x`) records two opposite acts: a type of §0 verified by eye
# (`retyped_clock` — the neuron SURVIVES into the validated table on the human's letter) and nothing
# clock-like named (`unmatched_excluded` — the neuron is REMOVED). Grouping by letter would draw one
# panel for both, which is the figure contradicting the curation it reviews. `16.token_for()` decides
# the token and `22` never restates that rule (AGENTS §9).
GROUP_OF = {"unmatched_fragments": "fragments only",
            "unmatched_soma_location": "wrong soma location",
            "retyped_clock": "wrong typing, retyped by eye",
            "unmatched_excluded": "wrong typing, excluded",
            "fits_branch": "fits the morphology of the branch"}
GROUP_SHORT = {"unmatched_fragments": "fragment", "unmatched_soma_location": "wrong soma",
               "retyped_clock": "retyped", "unmatched_excluded": "excluded",
               "fits_branch": "fits branch"}
GROUP_ORDER = ["fits_branch", "unmatched_fragments", "unmatched_soma_location",
               "retyped_clock", "unmatched_excluded"]           # sound majority first
# Keyed to the DISPOSITION, not the type: the point of a per-neuron picture is which failure mode
# shows. The unannotated group keeps its own hue rather than the backend default — 55 of 77 rows are
# blank ON PURPOSE, and "no code" must not be drawable as "rendered badly".
# `unmatched_soma_location` keeps its entry and its hue after the curator retired the letter on
# 2026-10-05: a legend is vocabulary, not a census. The two halves of `x` are cyan against grey,
# because the pair is kept against removed — grey is what `x` always meant.
GROUP_HUE = {"unmatched_fragments": "#d62728", "unmatched_soma_location": "#1f77b4",
             "retyped_clock": "#17becf", "unmatched_excluded": "#7f7f7f",
             "fits_branch": "#bcbd22"}
_P16 = None


def native16():
    """`16` loaded once: it owns the letter-to-token rule, and a copy of it here would drift."""
    global _P16
    if _P16 is None:
        _P16 = load_mod("p16", "16_native_and_mapper_tables.py")
    return _P16


def group_of(code, verified_type=""):
    """The disposition token for one curated row — `16.token_for`, with blank spelled out."""
    code = str(code).strip()
    return native16().token_for(code, str(verified_type or "")) if code else "fits_branch"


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


def deck_path(scope: str) -> Path:
    """The deck's path — the ONE place this deck is named (the user's rename of 2026-10-08).

    It was `figures/<producer>-tmvev_unmatched-<scope>.pptx` until the deck became the article's
    VALIDATION-EXPANSION figure: the BANC `unmatched` curation (this script's own pages) plus the
    neurons the validation expanded INTO the published tables — male-CNS's 26 `route_added`
    (`42`/`26`) and BANC's 1 verified addition (`32`-`35`) — which `45` appends. The name lives here
    rather than in `45` because `22` still owns and rebuilds the first three pages: two scripts
    naming one deck is how a re-run files a second live copy beside the first (AGENTS §7, the
    naming-rule register entry). The `all` scope keeps its suffix so the two decks cannot collide.
    """
    suffix = "" if scope == "annotated" else f"-{scope}"
    return be.FIGURES / f"{be.PRODUCER}-validation-expansion{suffix}.pptx"


def load_mod(stem, filename):
    """Import a sibling analysis module by path, so 04/05/12's helpers are reused not restated."""
    p = Path(__file__).resolve().parent / filename
    spec = importlib.util.spec_from_file_location(stem, p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


#: The brain-mesh scheme — hue AND per-column alpha — is `04`'s; the render below passes BANC's
#: through instead of a hardcoded tuple.
A04 = load_mod("render04_for22", "04_export_clock_profiles.py")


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
COMPACT_GAP_MM = 6.0           # the clear a panel's caption needs from the panel below it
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
                        save=True, grid=None, px_per_mm=8, bands=None,
                        short=None, hue=None):
    """An aspect-fit portrait grid on A4, built on 05's layout rules.

    `portraits` is a list of {"path", "code", "branch", "banc_type", "body_id"} dicts. Each picture is
    placed through `05.fit`, so a stub arbor stays small inside its slot instead of being blown up to
    fill it — the same rule that keeps 05's columns from lying about how big a neuron is. The framing
    (whole brain or content crop) is the caller's: the deck draws whatever pixels it is handed.
    `prs`/`slide_start` let it append after another page kind.

    `short`/`hue` are the caption vocabulary keyed to `item["group"]`; they default to THIS figure's
    disposition maps. `45` appends a male-CNS page whose groups are FAFB letters, so it passes the
    letter itself and the plate hue — the layout stays one builder, only the vocabulary changes.

    `grid` is (columns, rows) from `--grid`; without it the grid is solved from the measured aspect. A
    stated grid is held to: if it cannot hold every portrait on one page the run stops rather than
    quietly spilling onto a second slide.

    `bands` splits the page into one GRID PER GROUP instead of one grid for all: a list of
    {"heading", "items"} dicts, each drawn under its own bold heading in the group's hue, sharing the
    column count so the two panels align. A stated grid must hold the LARGEST band, and every band
    must fit on the one page — the same refuse-rather-than-spill rule, applied twice.
    """
    SHORT = short or GROUP_SHORT
    HUE = hue or GROUP_HUE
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
    # The placed boxes, so the breakdown page can be built at THIS page's cell size rather than at a
    # number someone retyped (see `build_class_columns_deck`'s `cell_box`).
    placed = []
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
                placed.append((round(w, 2), round(h, 2)))
                preview.paste(Image.open(item["path"]).resize((max(1, int(w * px_per_mm)),
                                                               max(1, int(h * px_per_mm)))),
                              (int(left * px_per_mm), int(top * px_per_mm)))

                cap = slide.shapes.add_textbox(Mm(margin_x + col * (slot_w + GAP_H_MM)),
                                               Mm(top + h + 0.5), Mm(slot_w),
                                               Mm(CAPTION_MM)).text_frame
                line1 = f"{SHORT[item['group']]}  {item['branch']}"
                cap.text = line1
                cap.paragraphs[0].font.size = Pt(8)
                cap.paragraphs[0].font.bold = True
                cap.paragraphs[0].font.color.rgb = RGBColor.from_string(
                    HUE[item["group"]].lstrip("#").upper())
                sub = cap.add_paragraph()
                sub.text = f"{item['banc_type']}  {item['body_id']}{item.get('correction', '')}"
                sub.font.size = Pt(6)
                pdraw.text(((margin_x + col * (slot_w + GAP_H_MM)) * px_per_mm,
                            (top + h + 1) * px_per_mm), line1,
                           fill=tuple(int(HUE[item["group"]].lstrip("#")[i:i + 2], 16)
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
        written.append(m05.display_path(target))
    if save:
        out_pptx.parent.mkdir(parents=True, exist_ok=True)
        prs.save(out_pptx)
    from collections import Counter
    cell = Counter(placed).most_common(1)[0][0] if placed else None
    return len(previews), cells_wide, cells_tall, written, cell


def portrait_cell_box(deck):
    """The portrait page's placed cell size, measured out of a live deck.

    `--modes class-by-type` without `per-neuron` still owes the same-scale claim, so the box is read
    from the deck rather than defaulted: the page holding the most pictures is the portrait page, and
    its modal placed box is what the breakdown page must match. A deck with no such page refuses —
    an unmeasured cell size is the prose claim this helper exists to prevent.
    """
    from collections import Counter
    from pptx import Presentation

    if not deck.is_file():
        raise SystemExit(f"[22] the breakdown page takes its cell size from the portrait page, and "
                         f"neither was built this run nor exists at {deck.relative_to(be.PROJECT)} "
                         "— include per-neuron in --modes, or drop class-by-type")
    best, cell = 0, None
    for slide in Presentation(str(deck)).slides:
        pics = [(round(sh.width.mm, 2), round(sh.height.mm, 2))
                for sh in slide.shapes if sh.shape_type == 13]
        if len(pics) > best:
            best = len(pics)
            cell = Counter(pics).most_common(1)[0][0]
    if cell is None:
        raise SystemExit(f"[22] no picture to measure on {deck.name} — the breakdown page has no "
                         "cell size to match, so it cannot claim one")
    return cell


def build_bytype_deck(rows, cells, counts, out_pptx, *, title, note, prs=None, save=True,
                      slide_start=1, column="BANC"):
    """The per-mapped-type page, drawn by `05.build_deck` itself — the plate's own row builder.

    One column instead of three: `05.COLUMNS` is a module constant the builder loops over, so it is
    set to `(column,)` for the call and restored after. Reimplementing that loop here would be a
    second plate layout that can drift from the first, which is exactly what AGENTS §7's row-order
    note warns about. Row height and column width come from the measured aspects, because
    `05.plan_layout` solves for the male-CNS/FAFB/BANC triple and there is no triple here.

    `column` is the volume whose rows these are — `45` draws male-CNS rows through this same
    builder, and the count line under each label says `n MCNS` rather than inheriting `BANC`.
    `slide_start` is the deck page this builder is drawing: `05` used to number its previews from
    its own first page, so an appended aggregate wrote `1.png` over the deck's real page 1.
    """
    from PIL import Image
    from pptx.util import Pt

    m05 = load_mod("plate05", "05_profile_plate_pptx.py")
    usable_w = PAGE_W_MM - 2 * MARGIN_X_MM
    usable_h = PAGE_H_MM - TOP_BAND_MM - BOTTOM_MM
    col_w = usable_w - LABEL_MM_GLOBAL - 2.0
    gap_v = 3.0
    aspects = []
    for t in rows:
        with Image.open(cells[t]) as im:
            aspects.append(im.width / im.height)
    # A COMPACT page. `build_deck` derives each cell's width from its own aspect at a shared height, so
    # the height is the widest row's own fit and the row is that height plus its slack — NOT the band
    # divided by the row count, which gave three panels a 261 mm page and 85 mm rows, an empty figure
    # with three pictures in it. The page now ends where its last panel does.
    col_h = col_w / max(aspects)
    row_h = col_h + 2.0
    need = len(rows) * row_h + gap_v * (len(rows) - 1)
    # A page that cannot hold its rows at the panels' own height gives SLACK first and only then
    # pixels: the 3-letter male-CNS page is 3 x 93 mm against a 261 mm band, and the slack between
    # panels is what the band has spare, while shrinking a panel shrinks the arbor a reader is
    # comparing. Measured on 45's first compose: slack 2.0 -> 0.0 bought 6 mm and the page still
    # needed 18, so the height is then solved from the band and the refusal stays for a page whose
    # ROW COUNT cannot fit at any readable height.
    if need > usable_h and len(rows) > 1:
        shrink = (need - usable_h) / (len(rows) - 1)
        if shrink < gap_v:
            row_h -= shrink
            gap_v -= shrink
            need = len(rows) * row_h + gap_v * (len(rows) - 1)
    if need > usable_h:
        col_h = (usable_h - gap_v * (len(rows) - 1)) / len(rows) - 2.0
        if col_h < 0.5 * (col_w / max(aspects)):
            raise SystemExit(f"[22] {len(rows)} rows cannot be held by the {usable_h:.0f} mm band "
                             f"even at {col_h:.1f} mm per panel (the natural height is "
                             f"{col_w / max(aspects):.1f} mm) — fewer rows per page, not a stamp")
        row_h = col_h + 2.0
        need = len(rows) * row_h + gap_v * (len(rows) - 1)
        print(f"[22] {len(rows)} rows do not fit at their natural {col_w / max(aspects):.1f} mm, so "
              f"the page is solved to {col_h:.1f} mm per panel inside the {usable_h:.0f} mm band")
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
    m05.COLUMNS = (column,)
    try:
        slides, _, written = m05.build_deck(
            rows, {column: cells}, {column: counts}, out_pptx, title=title, note=note,
            col_h={column: col_h}, col_w={column: col_w}, row_h=row_h,
            rows_per_slide=len(rows), gap_v=gap_v, gap_h=0.0, top_band_mm=TOP_BAND_MM,
            slide_start=slide_start,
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


def build_class_columns_deck(columns, out_pptx, *, title, note, cell_box, prs=None,
                             slide_start=1, save=True, px_per_mm=8):
    """The breakdown page as ONE COLUMN PER DISPOSITION, drawn at the portrait page's cell size.

    `columns` is [{"heading", "hue", "rows": [{"label", "count", "cell", "color"}]}] and `cell_box` is
    the `(width, height)` in millimetres that `build_portrait_deck` fitted its pictures into. The box is
    PASSED, never retyped: the page's claim is that a `(disposition, type)` panel is at the SAME scale
    as the portraits above it, and a literal millimetre would turn that back into prose — the rule `30`
    follows when it measures the grid page's panel size out of the deck instead of restating it. Each
    cell is therefore built the way a portrait cell is: the picture aspect-fitted into the box and its
    two-line caption UNDER it, with a heading painted in the group hue over each column. The rows are
    distributed across the band, so the page fills without a single cell changing size.
    """
    from PIL import Image, ImageDraw
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Mm, Pt

    m05 = load_mod("plate05", "05_profile_plate_pptx.py")
    usable_w = PAGE_W_MM - 2 * MARGIN_X_MM
    usable_h = PAGE_H_MM - TOP_BAND_MM - BOTTOM_MM
    n_col = len(columns)
    slot_w, img_h = cell_box
    # The columns sit on the portrait page's OWN grid — same cell width, same gutter — so a panel here
    # falls under a panel there and a shape can be carried from one page to the other by eye.
    gutter = GAP_H_MM
    block_w = n_col * slot_w + gutter * (n_col - 1)
    if block_w > usable_w + 0.01:
        raise SystemExit(f"[22] {n_col} columns at the portrait page's {slot_w:.2f} mm cell need "
                         f"{block_w:.1f} mm of the {usable_w:.1f} mm text width — both sizes cannot "
                         "hold; fewer columns")
    margin_x = max(MARGIN_X_MM, (PAGE_W_MM - block_w) / 2)
    rows_max = max(len(c["rows"]) for c in columns)
    cell_need = img_h + CAPTION_MM
    # COMPACT, not stretched: a panel's caption needs clearing and that is all the gap the page is
    # given. The distributed version this replaced filled A4 by widening the air between rows until a
    # column of five panels read as five separate figures; the page now ends where its last caption
    # does, and the cell size — the claim of this page — is untouched.
    row_gap = COMPACT_GAP_MM
    need = PANEL_HEAD_MM + rows_max * cell_need + row_gap * (rows_max - 1)
    if need > usable_h:
        raise SystemExit(f"[22] {rows_max} compact rows of a {img_h:.1f} mm portrait cell plus their "
                         f"captions need {need:.0f} mm of the {usable_h:.0f} mm band — fewer rows per "
                         "column, not a smaller cell")
    fit = header_fits(usable_w, TOP_BAND_MM - 4, title, note)
    if not fit["fits"]:
        raise SystemExit(f"[22] the breakdown page's header needs {fit['need_mm']} mm of the "
                         f"{fit['box_mm']} mm band — shorten the note")
    # A column heading sits in the same kind of non-clipping box as the page header: at 10 pt a 58.67 mm
    # column holds about 32 characters, and "wrong typing, retyped by eye - 6 neurons" is 40 — its
    # second line would draw straight onto the first panel. Solved down to a floor size, then refused,
    # so the heading stays legible instead of merely present.
    longest = max(len(c["heading"]) for c in columns)
    head_pt = 10.0
    while head_pt > 7.5 and longest > slot_w / (head_pt * 0.3527 * 0.52):
        head_pt -= 0.5
    if longest > slot_w / (head_pt * 0.3527 * 0.52):
        raise SystemExit(f"[22] the longest column heading ({longest} chars) needs two lines even at "
                         f"{head_pt} pt in a {slot_w:.0f} mm column — shorten GROUP_OF")
    # The caption has the whole cell width now (the label moved UNDER the panel, as on the portrait
    # page), and it is one line by construction because the count sits below it.
    wide = [r["label"] for c in columns for r in c["rows"]
            if len(r["label"]) > slot_w / (8 * 0.3527 * 0.52)]
    if wide:
        raise SystemExit(f"[22] {wide[:3]} do not fit a {slot_w:.0f} mm caption line at 8 pt")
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
        x0 = margin_x + i * (slot_w + gutter)
        hb = slide.shapes.add_textbox(Mm(x0), Mm(TOP_BAND_MM), Mm(slot_w),
                                      Mm(PANEL_HEAD_MM - 1)).text_frame
        hb.text = colspec["heading"]
        hb.paragraphs[0].font.size = Pt(head_pt)
        hb.paragraphs[0].font.bold = True
        hue = colspec["hue"].lstrip("#").upper()
        hb.paragraphs[0].font.color.rgb = RGBColor.from_string(hue)
        pdraw.text((x0 * px_per_mm, TOP_BAND_MM * px_per_mm), colspec["heading"],
                   fill=tuple(int(hue[j:j + 2], 16) for j in (0, 2, 4)))
        y0 = TOP_BAND_MM + PANEL_HEAD_MM
        for j, row in enumerate(colspec["rows"]):
            top = y0 + j * (cell_need + row_gap)
            with Image.open(row["cell"]) as im:
                w_px, h_px = im.width, im.height
            # The same fit the portrait page applies, into the same box: the panel keeps its measured
            # aspect inside slot_w x img_h rather than being stretched to fill it.
            w, h = m05.fit(w_px, h_px, slot_w, img_h)
            left = x0 + (slot_w - w) / 2
            slide.shapes.add_picture(str(row["cell"]), Mm(left), Mm(top),
                                     width=Mm(w), height=Mm(h))
            preview.paste(Image.open(row["cell"]).resize((max(1, int(w * px_per_mm)),
                                                          max(1, int(h * px_per_mm)))),
                          (int(left * px_per_mm), int(top * px_per_mm)))
            cap = slide.shapes.add_textbox(Mm(x0), Mm(top + h + 0.5), Mm(slot_w),
                                           Mm(CAPTION_MM)).text_frame
            cap.text = row["label"]
            cap.paragraphs[0].font.size = Pt(8)
            cap.paragraphs[0].font.bold = True
            rc = row["color"].lstrip("#").upper()
            cap.paragraphs[0].font.color.rgb = RGBColor.from_string(rc)
            cnt = cap.add_paragraph()
            cnt.text = f"{row['count']} BANC"
            cnt.font.size = Pt(7)
            cnt.font.color.rgb = RGBColor(0x40, 0x40, 0x40)
            pdraw.text((x0 * px_per_mm, (top + h + 1) * px_per_mm), row["label"],
                       fill=tuple(int(rc[k:k + 2], 16) for k in (0, 2, 4)))
            # The count is the gated number (each column must sum to the panel above it), so the
            # review surface has to show it: a canvas that draws only the label cannot be checked
            # for the sum the page claims.
            pdraw.text((x0 * px_per_mm, (top + h + 4) * px_per_mm), f"{row['count']} BANC",
                       fill=(90, 90, 90))
        bottom = y0 + (len(colspec["rows"]) - 1) * (cell_need + row_gap) + cell_need
        if bottom > PAGE_H_MM - BOTTOM_MM:
            raise SystemExit(f"[22] column {colspec['heading']!r} ends at {bottom:.1f} mm, past the "
                             f"{PAGE_H_MM - BOTTOM_MM:.1f} mm page band")

    written = []
    target = m05.preview_file(out_pptx, slide_start)
    preview.save(target)
    written.append(m05.display_path(target))
    if save:
        out_pptx.parent.mkdir(parents=True, exist_ok=True)
        prs.save(out_pptx)
    return 1, img_h, written, {"cell_mm": [round(slot_w, 2), round(img_h, 2)],
                               "row_pitch_mm": round(cell_need + row_gap, 2),
                               "layout_mm": {"columns": n_col, "cell_w": round(slot_w, 2),
                                             "gutter": gutter, "row_gap": round(row_gap, 2),
                                             "caption_mm": CAPTION_MM,
                                             "margin_x": round(margin_x, 2)},
                               "heading_pt": head_pt, "columns": [
        {"heading": c["heading"], "rows": [{"label": r["label"], "count": r["count"],
                                            "color": r["color"],
                                            "image": str(r["cell"].relative_to(be.PROJECT))}
                                           for r in c["rows"]]} for c in columns]}


def check_cell_equality(path, entry):
    """Prove, out of the saved bytes, that the breakdown page's cells ARE the portrait page's size.

    The claim is geometric, so the check is: read the placed picture boxes back from the deck this run
    composed and compare the two pages' LARGEST box. Largest, not modal, because a cell is
    aspect-fitted into its box — a stub arbor draws smaller than a wide one on either page — while a
    cell that reaches the box width proves which box the page used. A manifest field repeating the
    number the builder was handed would pass while the page drew something else.
    """
    from pptx import Presentation

    prs = Presentation(str(path))
    kinds = []
    for page in entry["pages"]:
        kinds += [page["kind"]] * page["slides"]
    biggest = {}
    for slide, kind in zip(prs.slides, kinds):
        pics = [(round(sh.width.mm, 2), round(sh.height.mm, 2))
                for sh in slide.shapes if sh.shape_type == 13]
        if pics:
            best = max(pics)
            if kind in biggest and best != biggest[kind]:
                raise SystemExit(f"[22] the {kind!r} page draws two different cell boxes across its "
                                 f"slides ({biggest[kind]} and {best} mm) — a per-slide size drift")
            biggest.setdefault(kind, best)
    a = biggest.get("individual portraits")
    b = biggest.get("disposition-broken-down-by-mapped-type")
    out = {"portrait_cell_mm": a, "breakdown_cell_mm": b}
    if a and b and any(abs(x - y) > 0.02 for x, y in zip(a, b)):
        raise SystemExit(f"[22] the breakdown page's cells are {b} mm against the portrait page's "
                         f"{a} mm — the same-scale claim fails; fix the builder, not the message")
    return out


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
                    help="comma list of per-neuron, per-type, per-class, class-by-type, grouped "
                         "(per-type = one aggregate layer per mapped FAFB type; per-class = one "
                         "panel per disposition token, which is what `16` decides from the "
                         "curator's letter plus what they verified beside it)")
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
        live = deck_path(args.scope)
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

    # The disposition TOKEN per row, decided by `16` — the axis every page below groups on. The
    # curator's letter stays in `unmatched_annotation` (and in the manifest) so the two readings are
    # both on the record; only the grouping moves to the token.
    for r in rows:
        r["group"] = group_of(r["unmatched_annotation"], r.get("human_verified_type", ""))
    unknown_g = sorted({r["group"] for r in rows} - set(GROUP_ORDER))
    if unknown_g:
        raise SystemExit(f"[22] `16` returned tokens this figure has no words or colours for: "
                         f"{unknown_g} — add them to GROUP_OF/GROUP_HUE rather than drawing them "
                         "in the default hue")
    gcen = {g: sum(1 for r in rows if r["group"] == g) for g in GROUP_ORDER
            if any(r["group"] == g for r in rows)}
    print(f"[22] grouped on the disposition: "
          + ", ".join(f"{GROUP_SHORT[g]} {n}" for g, n in gcen.items())
          + f" (= {sum(gcen.values())} rows over {len(rows)} neurons; the letters are "
          + ", ".join(f"{c or 'blank'} "
                      f"{sum(1 for r in rows if r['unmatched_annotation'] == c)}"
                      for c in sorted({r["unmatched_annotation"] for r in rows})) + ")")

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
                "framing": args.framing, "group_definitions": GROUP_OF, "group_short": GROUP_SHORT,
                "group_hues": GROUP_HUE, "group_order": GROUP_ORDER,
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
            labels = [f"{GROUP_SHORT[r['group']]} "
                      f"{r['branch_source_type']}->{r['branch_target_type']} "
                      f"{r['target_bodyId']}{correction(r)}" for r in rows]
            groups = [[r["target_bodyId"]] for r in rows]
            colors = [GROUP_HUE[r["group"]] for r in rows]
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
            # One aggregate panel per DISPOSITION — the ways a mapping can fail, at the granularity
            # the curation actually decided. `per-type` answers WHERE the failure landed; this answers
            # WHAT the curator found, which since 2026-10-05 is three things on this population: the
            # trace is not a cell (fragments), the trace is a cell mislabelled AND a person settled a
            # clock type by eye (retyped — the neuron stays in the validated table), or it is
            # mislabelled and nothing clock-like stands behind it (excluded — the neuron is removed).
            # Colour keys to the disposition for that reason, the one place in this script where ink is
            # not the FAFB type's plate hue.
            gs = [g for g in GROUP_ORDER if any(r["group"] == g for r in rows)]
            labels = [GROUP_OF[g] for g in gs]
            groups = [[r["target_bodyId"] for r in rows if r["group"] == g] for g in gs]
            colors = [GROUP_HUE[g] for g in gs]
            # The groups are a partition of the shown rows: a neuron in two panels or in none would
            # make the panel counts a comparison of two different populations.
            if sum(len(g) for g in groups) != len(rows) or len({b for g in groups for b in g}) != len(rows):
                raise SystemExit(f"[22] per-class: {sum(len(g) for g in groups)} members over "
                                 f"{len(rows)} rows — the disposition groups must partition them exactly")
            granularity = "layer"
            want = len(labels) * len(views)
        elif mode == "class-by-type":
            # Page 1's panels, broken down by the FAFB type each failure sits on. The DISPOSITION leads
            # the label and the sort, because this page answers "what is inside the retyped panel?" —
            # `grouped` answers the opposite question (`{type} :: {disposition}`, the validator's own
            # layer convention) and stays untouched for that reason. Colour is the type's plate hue, so
            # a row here matches its row on the plate; the disposition is in the name, which is what
            # the ordering is for.
            keys_t = sorted({(r["group"], r["branch_source_type"]) for r in rows},
                            key=lambda k: (GROUP_ORDER.index(k[0]), rank[k[1]], k[1]))
            labels = [f"{GROUP_OF[g]} :: {t}" for g, t in keys_t]
            groups = [[r["target_bodyId"] for r in rows
                       if (r["group"], r["branch_source_type"]) == (g, t)]
                      for g, t in keys_t]
            colors = [hues[t] for _, t in keys_t]
            # The disposition each row belongs to, kept parallel to `labels` so the aggregate page can
            # group its rows into one column per disposition rather than one long list.
            class_keys = [g for g, _t in keys_t]
            if (sum(len(g) for g in groups) != len(rows)
                    or len({b for g in groups for b in g}) != len(rows)):
                raise SystemExit(f"[22] class-by-type: {sum(len(g) for g in groups)} members over "
                                 f"{len(rows)} rows — the (disposition, type) groups must partition them")
            granularity = "layer"
            want = len(labels) * len(views)
        else:
            # Layer label follows the run's own scene convention `{group} :: {category}`
            # (mapping_validation_visualize.py), so a reader can compare this page with the ones
            # the validator wrote without learning a second naming scheme.
            keys_g = sorted({(r["branch_source_type"], r["group"]) for r in rows},
                            key=lambda t: (t[0], GROUP_ORDER.index(t[1])))
            labels = [f"{t} :: {GROUP_SHORT[g]}" for t, g in keys_g]
            groups = [[r["target_bodyId"] for r in rows
                       if (r["branch_source_type"], r["group"]) == (t, g)]
                      for t, g in keys_g]
            # Colour is keyed to the FAFB type, the same ink the plate uses, so a portrait here
            # matches its row there; the disposition rides in the layer NAME. Keying colour
            # off the disposition instead would collapse the types into a few hues and lose the
            # grouping.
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
                brain_mesh_color=(44, 160, 44, A04.mesh_alpha_for(DATASET)),
                vnc_mesh=False, mesh_roi=[],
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
            pd.DataFrame([{"layer": l, "fafb_type": t, "disposition": c,
                           "disposition_definition": GROUP_OF[c],
                           "disposition_short": GROUP_SHORT[c],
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
            # panel per disposition", class-by-type says "page 1's panels, broken down". Hardcoding
            # any one of them would mislabel the other two.
            page_words = {
                "per-type": {"kind": "per-mapped-type",
                             "tail": "aggregated per mapped FAFB type",
                             "note": ("one row per mapped FAFB type, drawn in that type's plate "
                                      "colour | n = neurons pooled on that branch"),
                             "label": "fafb_type"},
                "per-class": {"kind": "per-disposition",
                              "tail": "grouped by what the curator found",
                              "note": ("one panel per disposition, drawn in that disposition's hue "
                                       "| n = neurons whose mapping failed that way | the curator's "
                                       "`x` is two panels: retyped by eye (kept) against excluded "
                                       "(removed)"),
                              "label": "disposition"},
                "class-by-type": {
                    "kind": "disposition-broken-down-by-mapped-type",
                    "tail": "the panels, broken down by mapped FAFB type",
                    "note": ("one column per disposition, one row per mapped FAFB type inside it, "
                             "each column summing to the panel above it, drawn in the type's plate "
                             "colour | n = neurons of that disposition on that branch"),
                    "label": "disposition_and_fafb_type"},
            }[mode]
            columns = None
            if mode == "class-by-type":
                # ONE COLUMN PER DISPOSITION: the page opens up the panels above it, so it is laid out
                # on the axis they are. A single long list made the reader match each type against its
                # panel by eye; a column per disposition puts every row under its own heading. The sum
                # is checked against the disposition counted from `rows`, not from the grouping's own
                # labels, because a grouping that silently lost a type would otherwise shrink a panel
                # without saying so.
                columns = []
                for g in [k for k in GROUP_ORDER if k in class_keys]:
                    at = [i for i, kc in enumerate(class_keys) if kc == g]
                    n_grp = sum(1 for r in rows if r["group"] == g)
                    n_col = sum(counts[labels[i]] for i in at)
                    if n_col != n_grp:
                        raise SystemExit(f"[22] class-by-type: the {GROUP_OF[g]!r} column sums to "
                                         f"{n_col} neurons over the {n_grp} that carry that token")
                    columns.append({"heading": f"{GROUP_OF[g]} - {n_grp} neurons",
                                    "hue": GROUP_HUE[g],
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
        # 12's own tool. Keyed by bodyId because a neuron unmatched on TWO branches is still ONE
        # portrait: the dict is the uniqueness check, so a repeated id cannot read as two neurons.
        rows_by_id = {r["target_bodyId"]: {"group": r["group"],
                                           "branch": f"{r['branch_source_type']}"
                                                     f"->{r['branch_target_type']}"} for r in rows}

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
                              "group": r["group"],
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
            # The 10 fragments first, then the 6 retyped, then the 6 excluded: the page reads in the
            # same order and the same hues as the panels above it. Inside a group the plate's
            # anatomical order still holds, so the re-grouping costs the reader nothing they had
            # before. (The flag value keeps the name `class`; what it groups on is the token.)
            portraits.sort(key=lambda p: (GROUP_ORDER.index(p["group"]),
                                          rank[p["branch"].split("->")[0]], p["body_id"]))
        else:
            portraits.sort(key=lambda p: (rank[p["branch"].split("->")[0]],
                                          GROUP_ORDER.index(p["group"]), p["body_id"]))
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
        deck = deck_path(args.scope)   # the ONE place the deck is named (2026-10-08 rename)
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
        # "plate order" over a disposition-ordered page is the prose-vs-data defect in the other
        # direction. The group HUES are listed only when the page is one grid: with a panel per group
        # each heading is already painted in its own hue, and repeating the legend is what overflowed
        # the band. The short forms are what fit — the page's own headings carry the full words, and
        # the note line is gated to the two/three lines the band can hold (`header_fits`).
        present = [g for g in GROUP_ORDER if any(r["group"] == g for r in rows)]
        census = {g: sum(1 for r in rows if r["group"] == g) for g in present}
        if args.portrait_order == "class":
            legend = f"{len(present)} grids by disposition: " + ", ".join(
                f"{GROUP_SHORT[g]} {census[g]}" for g in present)
        else:
            legend = ("colour = disposition ("
                      + ", ".join(f"{GROUP_SHORT[g]} {GROUP_HUE[g]}" for g in present) + ")")
        order_phrase = ("portraits in plate order (anatomical)"
                        if args.portrait_order == "plate" else "portraits in disposition order")
        # The correction clause is the reader's key between the two `x` grids, so it names the count
        # that decides them rather than describing them in prose. The whole note is gated to the lines
        # the band holds — 3 at this width, and `build_portrait_deck` appends the grid phrase to it —
        # so every clause here is as short as it can be and still say which act it grades.
        note = (f"{CELL.split('/')[-1]} | {legend} | "
                f"[is TYPE] = TYPE verified by eye ({n_corr}; "
                f"{census.get('retyped_clock', 0)} name a clock type = the retyped grid) | "
                f"{'whole-brain frame' if args.framing == 'full' else 'content crop'} | "
                f"{order_phrase} | {grade}")
        prs = m05.new_deck()
        page, want_pics = 1, 0
        # The cell size the breakdown page must draw at. Set by the portrait page when this run builds
        # one, otherwise measured out of the live deck — never a literal.
        cell_box = None
        entry = {"path": str(deck.relative_to(be.PROJECT)), "scope": args.scope,
                 "framing": args.framing, "pages": [], "previews": []}
        for kind, index in page_plan:
            if kind == "portraits":
                pr8 = deck_parts["portraits"]
                bands = None
                if args.portrait_order == "class":
                    # One GRID per disposition on the same page, each heading painted in its group hue
                    # and all sharing the column count, so a cell in any panel is the size of a cell in
                    # the others. The order flag implies the split: asking for disposition order and then
                    # drawing one 22-cell grid would sort the page and lose the panels.
                    present_c = [g for g in GROUP_ORDER if any(x["group"] == g for x in pr8)]
                    bands = [{"heading": f"{GROUP_OF[g]} - "
                                         f"{sum(1 for x in pr8 if x['group'] == g)} neurons",
                              "hue": GROUP_HUE[g],
                              "items": [x for x in pr8 if x["group"] == g]} for g in present_c]
                n3, cw, ct, prev3, cell_box = build_portrait_deck(
                    pr8, deck, title=f"{head} — individual portraits", note=note,
                    prs=prs, slide_start=page, save=False, grid=args.grid, bands=bands)
                entry["pages"].append({
                    "kind": "individual portraits", "slides": n3,
                    "order": args.portrait_order,
                    "cell_mm": list(cell_box) if cell_box else None,
                    "panels": [b.get("_geometry") for b in (bands or [])] or None,
                    "grid": f"{cw} wide x {ct} tall", "cells_per_slide": cw * ct,
                    "grid_source": (f"--grid {args.grid_raw}" if args.grid
                                    else "solved from the measured aspect"),
                    "portraits": [{"body_id": x["body_id"], "code": x["code"],
                                   "group": x["group"],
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
                # The cell size comes from the portrait page — this run's if it built one, otherwise
                # measured out of the deck on disk. `deck`, not `staged`: with save=False the path is
                # only the ROOT the previews are named from.
                box = cell_box or portrait_cell_box(deck)
                n2, col_h2, prev2, spec2 = build_class_columns_deck(
                    bt["columns"], deck, title=t2,
                    note=f"{CELL.split('/')[-1]} | {bt['note']}",
                    prs=prs, slide_start=page, save=False, cell_box=box)
                entry["pages"].append({"kind": bt["kind"], "slides": n2,
                                       "layout": "one column per disposition token, at the portrait "
                                                 "page's cell size",
                                       "cell_source": ("this run's portrait page" if cell_box
                                                       else "measured out of the live deck"),
                                       **spec2,
                                       "rows_flat": [{
                                           bt["label"]: l, "n_neurons": bt["counts"][l],
                                           "color": bt["colors"][l]} for l in bt["rows"]]})
            else:
                n2, col_h2, prev2 = build_bytype_deck(
                    bt["rows"], bt["cells"], bt["counts"], deck, title=t2,
                    note=f"{CELL.split('/')[-1]} | {bt['note']}",
                    prs=prs, save=False, slide_start=page)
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
        entry["cell_equality"] = check_cell_equality(staged, entry)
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
