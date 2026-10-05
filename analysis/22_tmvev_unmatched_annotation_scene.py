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
    layer per mapped FAFB type) and `grouped` (`{FAFB type} :: {class}`).
    `data/processed/<producer>-unmatched-annot-<stamp>/` — everything the run derived, one folder:
    `portraits-<framing>/px_<bodyId>.png` (what the deck embeds; `content` = the arbor alone via
    `12.content_crop`, `full` = the exporter's whole-brain frame), `bytype/<FAFB type>.png` (the
    aggregate cells) and `layers.csv` (the grouped scene's layer inventory).
    `figures/<producer>-tmvev_unmatched-<scope>.pptx` — one deck: the per-mapped-type page first,
    then the individual portraits — with its page previews in
    `figures/<producer>-tmvev_unmatched-<scope>/<n>.png` (`05.preview_file`).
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
import math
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


def build_portrait_deck(portraits, out_pptx, *, title, note, prs=None, slide_start=1,
                        save=True, grid=None, px_per_mm=8):
    """An aspect-fit portrait grid on A4, built on 05's layout rules.

    `portraits` is a list of {"path", "code", "branch", "banc_type", "body_id"} dicts in plate
    order. Each picture is placed through `05.fit`, so a stub arbor stays small inside its slot
    instead of being blown up to fill it — the same rule that keeps 05's columns from lying about
    how big a neuron is. The framing (whole brain or content crop) is the caller's: the deck draws
    whatever pixels it is handed. `prs`/`slide_start` let it append after another page kind.

    `grid` is (columns, rows) from `--grid`; without it the grid is solved from the measured
    aspect. A stated grid is held to: if it cannot hold every portrait on one page the run stops
    rather than quietly spilling onto a second slide.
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
    if grid:
        cells_wide, cells_tall = grid
        if cells_wide * cells_tall < len(portraits):
            raise SystemExit(f"[22] --grid {cells_wide}x{cells_tall} holds "
                             f"{cells_wide * cells_tall} cells, not {len(portraits)} — "
                             "widen the grid rather than spill onto a second page")
    else:
        cells_wide = CELLS_WIDE
        cells_tall = plan_rows(aspects, (usable_w - GAP_H_MM * (cells_wide - 1)) / cells_wide)
    slot_w = (usable_w - GAP_H_MM * (cells_wide - 1)) / cells_wide
    per_slide = cells_wide * cells_tall
    row_h = (usable_h - GAP_V_MM * (cells_tall - 1)) / cells_tall
    img_h = row_h - CAPTION_MM
    block_w = cells_wide * slot_w + GAP_H_MM * (cells_wide - 1)
    margin_x = max(8.0, (PAGE_W_MM - block_w) / 2)

    if prs is None:
        prs = Presentation()
        prs.slide_width = Mm(PAGE_W_MM)
        prs.slide_height = Mm(PAGE_H_MM)
    blank = prs.slide_layouts[6]
    previews = {}

    for start in range(0, len(portraits), per_slide):
        chunk = portraits[start:start + per_slide]
        slide = prs.slides.add_slide(blank)
        slide_no = slide_start + start // per_slide
        head = slide.shapes.add_textbox(Mm(margin_x), Mm(3), Mm(block_w),
                                        Mm(TOP_BAND_MM - 5)).text_frame
        head.text = title if slide_no == slide_start else f"{title} (cont.)"
        para = head.add_paragraph()
        # The grid goes in the page's own text, not just the manifest: a stated --grid is a
        # decision about this figure, and a re-run that forgets it would silently re-solve it.
        para.text = f"{note} | grid {cells_wide} x {cells_tall}"
        para.font.size = Pt(8)

        # One canvas per slide: a shared canvas overprints the slides (AGENTS §7).
        preview = Image.new("RGB", (int(PAGE_W_MM * px_per_mm), int(PAGE_H_MM * px_per_mm)), "white")
        previews[slide_no] = preview
        pdraw = ImageDraw.Draw(preview)
        pdraw.text((margin_x * px_per_mm, 4 * px_per_mm),
                   title if slide_no == slide_start else f"{title} (cont.)", fill="black")

        for index, item in enumerate(chunk):
            row, col = divmod(index, cells_wide)
            with Image.open(item["path"]) as im:
                w_px, h_px = im.width, im.height
            w, h = m05.fit(w_px, h_px, slot_w, img_h)
            left = margin_x + col * (slot_w + GAP_H_MM) + (slot_w - w) / 2
            top = TOP_BAND_MM + row * row_h + (img_h - h) / 2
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
    return slides, col_h, written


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
                    help="comma list of per-neuron, per-type, grouped "
                         "(per-type = one aggregate layer per mapped FAFB type)")
    ap.add_argument("--framing", default="content", choices=["content", "full"],
                    help="content = 12.content_crop, the arbor alone (the plate's cells); "
                         "full = the exporter's own frame, which keeps the whole brain mesh "
                         "so the arbor's location in the brain stays readable")
    ap.add_argument("--scope", default="all", choices=["all", "annotated"],
                    help="all = every unmatched pool target (77); annotated = only the coded 17")
    ap.add_argument("--views", default="front")
    ap.add_argument("--grid", default="auto",
                    help="portrait grid as WxH (e.g. 3x6); 'auto' solves it from the measured "
                         "aspect, which is what the 77-neuron deck uses")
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
    deck_parts = {}
    order = pd.read_csv(be.USER_DATA / "clock_plate_row_order.csv",
                        dtype=str, keep_default_na=False)
    rank = {r.fafb_type.strip(): int(r.rank) for r in order.itertuples()}
    modes = [m.strip() for m in args.modes.split(",") if m.strip()]
    unknown = sorted(set(modes) - {"per-neuron", "per-type", "grouped"})
    if unknown:
        raise SystemExit(f"[22] --modes: unknown {unknown} "
                         "(per-neuron, per-type, grouped)")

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

        if mode == "per-type":
            # The aggregate page keeps the exporter's own frame: what an aggregate has to show is
            # WHERE IN THE BRAIN each type's arbours sit, and a content crop answers that question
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
                    out = cell_dir / f"{l.replace('/', '-')}.png"
                    im.convert("RGB").save(out)
                cells[l], counts[l] = out, len(g)
            if unmatched:
                raise SystemExit(f"[22] per-type: {unmatched[:2]} — a layer whose profile cannot be "
                                 "matched to its label cannot be placed on the page")
            if args.framing == "content":
                print("[22] per-type: keeping the full-brain frame — the aggregate's subject is "
                      "where the arbours sit, which a content crop removes")
            deck_parts["bytype"] = {"rows": labels, "cells": cells, "counts": counts,
                                    "col_h": None}
            print(f"[22] per-type: {len(labels)} rows "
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
        portraits.sort(key=lambda p: (rank[p["branch"].split("->")[0]],
                                      CLASS_ORDER.index(p["code"]), p["body_id"]))
        deck_parts["portraits"] = portraits
        print(f"[22] per-neuron: {len(portraits)} {args.framing}-framed portraits collected "
              "for the deck")

    # One deck per run, in this order: the per-type page first (it is the map — where each type's
    # arbours sit), then the individual portraits. Composing them together is the point: a reader
    # who gets the deck gets both halves of the same argument, and the two pages cannot drift apart
    # into different files with different titles.
    if deck_parts and not args.no_deck:
        m05 = load_mod("plate05", "05_profile_plate_pptx.py")
        deck = be.FIGURES / f"{be.PRODUCER}-tmvev_unmatched-{args.scope}.pptx"
        staged = deck.with_name(deck.stem + ".staged.pptx")
        head = (f"TM VEV FAFB->BANC {args.scope}: {len(rows)} unmatched pool targets, front view")
        # The grade used to be a hardcoded sentence claiming DROCAT was dirty; measured now, so a
        # clean head cannot be published as a dirty one and vice versa (AGENTS.md §5).
        prov = be.provenance()
        grade = (f"run DROCAT dirty (see records/2026-10-03_tmvev-grid2x2-family)"
                 if prov["drocat_dirty"] else f"drawn on DROCAT {str(prov['drocat_sha'])[:7]} clean")
        n_corr = sum(1 for r in rows if str(r.get("human_verified_type", "")).strip())
        note = (f"{CELL.split('/')[-1]} | colour = annotation class "
                f"({', '.join(f'{CLASS_SHORT[c]} {CLASS_HUE[c]}' for c in CLASS_ORDER)}) | "
                f"[is TYPE] = the mapping was rejected and a person verified TYPE by eye "
                f"({n_corr} of these) | "
                f"{'whole-brain frame' if args.framing == 'full' else 'content crop'} | "
                f"rows in plate order | {grade}")
        prs = m05.new_deck()
        page, want_pics = 1, 0
        entry = {"path": str(deck.relative_to(be.PROJECT)), "scope": args.scope,
                 "framing": args.framing, "pages": [], "previews": []}
        if "bytype" in deck_parts:
            bt = deck_parts["bytype"]
            t2 = (f"{head.rsplit(',', 1)[0]}, aggregated per mapped FAFB type")
            # `deck`, not `staged`: with save=False the path is only the ROOT the previews are
            # named from, and handing it the scratch name wrote them into
            # `figures/<stem>.staged/` — measured on the first combined build.
            n2, col_h2, prev2 = build_bytype_deck(
                bt["rows"], bt["cells"], bt["counts"], deck, title=t2,
                note=(f"{CELL.split('/')[-1]} | one row per mapped FAFB type, drawn in that "
                      f"type's plate colour | n = neurons pooled on that branch"),
                prs=prs, save=False)
            page += n2
            want_pics += len(bt["rows"])
            entry["pages"].append({
                "kind": "per-mapped-type", "slides": n2, "row_mm": round(col_h2, 2),
                "rows": [{"fafb_type": l, "n_neurons": bt["counts"][l], "color": hues[l],
                          "image": str(bt["cells"][l].relative_to(be.PROJECT))}
                         for l in bt["rows"]]})
            entry["previews"] += prev2
        if "portraits" in deck_parts:
            pr8 = deck_parts["portraits"]
            n3, cw, ct, prev3 = build_portrait_deck(
                pr8, deck, title=f"{head} — individual portraits", note=note,
                prs=prs, slide_start=page, save=False, grid=args.grid)
            entry["pages"].append({
                "kind": "individual portraits", "slides": n3,
                "grid": f"{cw} wide x {ct} tall", "cells_per_slide": cw * ct,
                "grid_source": (f"--grid {args.grid_raw}" if args.grid
                                else "solved from the measured aspect"),
                "portraits": [{"body_id": x["body_id"], "crop_px": x["crop_px"],
                               "path": str(x["path"].relative_to(be.PROJECT))} for x in pr8]})
            entry["previews"] += prev3
            want_pics += len(pr8)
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
