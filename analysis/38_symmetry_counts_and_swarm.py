#!/usr/bin/env python
"""38: write the left/right counts onto deck pages 1-3, and the page 1-3 symmetry as a swarm figure after page 4.

Question
    `36`/`37` published the per-type left/right symmetry of the page 1-3 populations. Can the
    plates themselves carry those counts — one `left|right` caption per cell, 63 per page — and can
    the nine dataset-x-basis populations be summarised as a swarm figure (one point per type, one
    mean +/- sd errorbar per group, swarms coloured by each dataset's brain-mesh hue) inserted into
    the deck right after the nine-snapshot grid it corresponds to?

Ownership (the deck's run order grows one tail step)
    Pages 1-3 belong to `05`/`21`/`28`; this script ANNOTATES them additively — every picture
    digest is re-verified unchanged, and each count box is named `lr_count:*` so a re-run refuses
    rather than double-writing. Any owner rebuild wipes the annotations: re-run 38 last. The swarm
    page is 38's OWN page, inserted after `28`'s grid by moving its `<p:sldId>` entry; `28`'s
    `DECK_ORDER` lists `SWARM_TITLE` as the order's first OPTIONAL page, so `28` alone stays safe
    to re-run on a deck that has not met 38 yet.

Swarm style (per the user's SWARM_BAR_PLOT_SPEC.md, overridden where told)
    Matplotlib; bars = per-group mean with a visible opaque edge; errorbar = +/- sd across the 21
    types; swarm = one jittered point per type with `edgecolors='none'`, alpha 0.6, coloured by
    the brain-mesh hue of its dataset (`04.BRAIN_MESH_HEX`: MCNS #1F77B4, FAFB #FF7F0E, BANC
    #2CA02C); axes-area sizing; top/right spines hidden; Arial; `svg.fonttype='none'`; exported to
    SVG (PowerPoint-safe) and 300-dpi PNG.

Inputs
    `data/symmetry_per-type/{FAFB,MCNS,BANC}_symmetry_per_type.csv` (`36`, BANC sided via `37`),
    `figures/type_mapper-clock_profile_plate.pptx`, the plate constants of `05`/`21`/`28`.

Outputs
    the deck, annotated: pages 1-3 carry 63 count boxes each, and a new page 5 (after the grid)
    `figures/type_mapper-clock_profile_plate/{1..9}.png` re-emitted (8→9 pages)
    `data/processed/type_mapper-symmetry-swarm-<stamp>/{symmetry_swarm.svg, symmetry_swarm.png}`
    `records/<date>_<producer>-symmetry-counts-and-swarm/{run_manifest.json, record.md,
    provenance.json}`

Usage: python analysis/38_symmetry_counts_and_swarm.py [--dry-run]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402
import analysis._symmetry_swarm as swarm  # the spec-styled plotter (see below)

SYMMETRY_DIR = be.PROJECT / "data" / "symmetry_per-type"
STATS_CSV = SYMMETRY_DIR / "symmetry_statistics.csv"
DECK = be.PROJECT / "figures" / "type_mapper-clock_profile_plate.pptx"
SWARM_TITLE = ("Left/right symmetry of the page 1-3 populations: 21 types per dataset and basis")
SWARM_NOTE = ("Each point is one clock type's symmetry = |L-R|/(L+R) in that dataset and basis; "
              "bar = mean over the 21 types, errorbar = +/- 1 sd; swarm coloured by the dataset's "
              "brain-mesh hue. Data: 36/37 (BANC's 6 unclassified neurons sided by validated "
              "skeleton density). Corresponds to the nine-snapshot grid beside it.")
PAGE_LABEL = {"page1": "page 1 (claims)", "page2": "page 2 (roster)",
              "page3": "page 3 (validated)"}


def stats_markings() -> tuple[dict | None, str]:
    """`39`'s pairwise p values (Holm within basis) per page, and the note's test summary."""
    if not STATS_CSV.is_file():
        return None, SWARM_NOTE
    st = pd.read_csv(STATS_CSV, dtype=str, keep_default_na=False)
    marking: dict[str, list] = {}
    for page in ("page1", "page2", "page3"):
        comps = st[(st.page == page)
                   & st.test.str.startswith("Wilcoxon")]
        marking[page] = [(r.comparison.split(" vs ")[0], r.comparison.split(" vs ")[1],
                          float(r.p_holm_within)) for r in comps.itertuples()]
    fried = st[st.test == "Friedman omnibus"]
    summary = "; ".join(
        f"{PAGE_LABEL[r.page]}: Friedman p = {float(r.p_raw):.3g}"
        for r in fried.itertuples())
    note = (SWARM_NOTE + " Statistics per basis: Friedman omnibus over the 21 matched types ("
            + summary + "); post-hoc Wilcoxon signed-rank, Holm-corrected within each basis's "
            "3 comparisons — the brackets mark those p values (ns = not significant).")
    return marking, note


def mm(emu: int) -> float:
    """EMU -> millimetres: 914400 EMU to the inch, so 36000 to the millimetre."""
    return emu / 36000.0


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="run the gates, write nothing")
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    args = ap.parse_args()
    print(f"[38] stamp={args.stamp} dry_run={args.dry_run}")

    sym = {v: pd.read_csv(SYMMETRY_DIR / f"{v}_symmetry_per_type.csv", dtype=str,
                          keep_default_na=False)
           for v in ("FAFB", "MCNS", "BANC")}
    counts = {}
    for vol, df in sym.items():
        for r in df.itertuples():
            counts[(r.page, vol, r.type)] = (int(r.left), int(r.right), int(r.unclassified))

    from pptx import Presentation
    from pptx.util import Mm, Pt
    from pptx.dml.color import RGBColor
    prs = Presentation(str(DECK))
    import importlib.util

    def load(name: str, path: str):
        spec = importlib.util.spec_from_file_location(name, be.ANALYSIS / path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        return mod

    p05 = load("p05_for38", "05_profile_plate_pptx.py")
    p21 = load("p21_for38", "21_banc_full_clock_pages.py")
    p28 = load("p28_for38", "28_validated_plate_and_grid.py")
    slide_title = p28.slide_title
    brain_hex = p21.p04.BRAIN_MESH_HEX

    titles = [slide_title(s) for s in prs.slides]
    page_of = {t: i for i, t in enumerate(titles)}
    wanted = {"page1": p28.PAGE1_TITLE, "page2": p21.PAGE5_TITLE, "page3": p28.PLATE_TITLE}
    for basis, title in wanted.items():
        if title not in page_of:
            raise SystemExit(f"[38] no deck page carries {title!r} ({basis}'s plate)")

    # --- part A: the per-cell left|right captions on pages 1-3 --------------------------------
    problems: list[str] = []
    before_hashes = {t: p21.picture_hashes(s) for t, s in zip(titles, prs.slides)}
    for basis, title in wanted.items():
        slide = prs.slides[page_of[title]]
        stale = [s for s in slide.shapes if (s.name or "").startswith("lr_count")]
        if stale:
            # idempotent: an owner rebuild wipes the boxes, a re-run replaces them — never doubles
            for s_ in stale:
                s_._element.getparent().remove(s_._element)
            print(f"[38] {title[:40]}…: removed {len(stale)} stale count boxes for re-annotation")
    if problems:
        raise SystemExit("[38] " + "; ".join(problems))

    #    map rows: labels sorted by top give the type at each row; columns by left position
    added = {}
    for basis, title in wanted.items():
        slide = prs.slides[page_of[title]]
        types = sorted({t for (p, v, t) in counts if p == basis})
        lay = p21.column_boxes(slide, types)
        labels = p21.label_boxes(slide, types)
        row_order = [t for t, _ in sorted(labels.items(), key=lambda kv: kv[1].top)]
        pics = [s for s in slide.shapes if s.shape_type == 13]
        if len(pics) != 63:
            problems.append(f"{title[:30]}… holds {len(pics)} pictures, expected 63")
            continue
        page_hashes = p21.picture_hashes(slide)
        col_of_x = sorted(lay["boxes"], key=lambda c: lay["boxes"][c]["left_mm"])
        n = 0
        for pic in pics:
            left_mm = mm(pic.left)
            column = min(col_of_x, key=lambda c: abs(lay["boxes"][c]["left_mm"] - left_mm))
            same_col = sorted((p for p in pics
                               if abs(mm(p.left) - lay["boxes"][column]["left_mm"]) < 0.2),
                              key=lambda p: p.top)
            row = same_col.index(pic)
            if row >= len(row_order):
                problems.append(f"{title[:30]}…: picture row {row} beyond the {len(row_order)} "
                                "labelled rows")
                continue
            typ = row_order[row]
            left, right, unc = counts[(basis, column, typ)]
            box = slide.shapes.add_textbox(pic.left + Mm(0.15), pic.top + Mm(0.1),
                                           Mm(7.5), Mm(2.4))
            box.name = f"lr_count:{basis}:{column}:{typ}"
            tf = box.text_frame
            tf.word_wrap = False
            tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
            run = tf.paragraphs[0].add_run()
            run.text = f"{left}|{right}" + (f"|{unc}u" if unc else "")
            run.font.size = Pt(4.5)
            run.font.name = "Arial"
            run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
            n += 1
        added[title] = n
        if p21.picture_hashes(slide) != page_hashes:
            raise SystemExit(f"[38] annotating {title[:30]}… changed the page's pictures — "
                             "restore figures/ with git before retrying")
        print(f"[38] {title[:40]}…: {n} count boxes, pictures unchanged")
    if problems:
        raise SystemExit("[38] " + "; ".join(problems))
    annotations = sum(added.values())

    # --- part B: the swarm figure (SWARM_BAR_PLOT_SPEC style, brain-mesh colours) --------------
    out_dir = be.PROJECT / "data" / "processed" / f"type_mapper-symmetry-swarm-{args.stamp}"
    out_dir.mkdir(parents=True, exist_ok=True)
    marking, swarm_note = stats_markings()
    fig, _ = swarm.symmetry_figure(
        {v: sym[v] for v in ("FAFB", "MCNS", "BANC")},
        colors={"MCNS": brain_hex["MCNS"], "FAFB": brain_hex["FAFB"],
                "BANC": brain_hex["BANC"]},
        pairwise=marking)
    svg_path = out_dir / "symmetry_swarm.svg"
    png_path = out_dir / "symmetry_swarm.png"
    fig.savefig(svg_path, format="svg", transparent=True, bbox_inches="tight", pad_inches=0.1)
    fig.savefig(png_path, format="png", dpi=300, transparent=True, bbox_inches="tight",
                pad_inches=0.1)
    print(f"[38] swarm figure -> {svg_path.relative_to(be.PROJECT)} + .png")

    if args.dry_run:
        print(f"[38] --dry-run: {annotations} count boxes staged in memory, figure drawn; "
              "the deck and the outputs are not written")
        return 0

    # --- part C: the swarm page, inserted after the grid ----------------------------------------
    titles_before_add = [slide_title(s) for s in prs.slides]
    if SWARM_TITLE in titles_before_add:
        # the page exists: replace its figure and note IN PLACE (the own_slide lesson -- never
        # drop-and-re-append a page that other pages' partnames depend on)
        slide = prs.slides[titles_before_add.index(SWARM_TITLE)]
        for shape in list(slide.shapes):
            shape._element.getparent().remove(shape._element)
    # a blank layout: the deck's own template may not carry python-pptx's default index 6, so
    # take a layout with no placeholder shapes, falling back to the last one
    blank = next((ly for ly in prs.slide_layouts
                  if not any(ph.has_text_frame and ph.text for ph in ly.placeholders)),
                 prs.slide_layouts[-1])
    if SWARM_TITLE not in titles_before_add:
        slide = prs.slides.add_slide(blank)
    # an empty layout placeholder is still a text frame, and p08.page_title reads the FIRST text
    # frame on the page -- strip the placeholders so the title box is what the reader sees
    for ph in list(slide.placeholders):
        ph._element.getparent().remove(ph._element)
    head = slide.shapes.add_textbox(Mm(10), Mm(6), Mm(190), Mm(8))
    head.text_frame.word_wrap = True
    head.text_frame.paragraphs[0].text = SWARM_TITLE
    head.text_frame.paragraphs[0].runs[0].font.size = Pt(14)
    head.text_frame.paragraphs[0].runs[0].font.name = "Arial"
    note = slide.shapes.add_textbox(Mm(10), Mm(14), Mm(190), Mm(6))
    note.text_frame.word_wrap = True
    note.text_frame.paragraphs[0].text = swarm_note
    note.text_frame.paragraphs[0].runs[0].font.size = Pt(8)
    note.text_frame.paragraphs[0].runs[0].font.name = "Arial"
    from PIL import Image
    with Image.open(png_path) as im:
        w, h = im.size
    page_w, page_h = 190.0, 277.0  # usable A4 portrait area in mm, inside 10 mm margins
    scale = min(page_w / (w / 300 * 25.4), page_h / (h / 300 * 25.4))
    fig_h_mm = h / 300 * 25.4 * scale
    fig_w_mm = w / 300 * 25.4 * scale
    top_mm = max(24.0, (277.0 - fig_h_mm) / 2)  # centre vertically in the usable page
    pic = slide.shapes.add_picture(str(png_path), Mm((210 - fig_w_mm) / 2), Mm(top_mm),
                                   Mm(fig_w_mm), Mm(fig_h_mm))
    pic.name = "symmetry_swarm"

    # move the new slide after the grid, the way 28 moves whole <p:sldId> entries
    grid_title = p28.GRID_TITLE
    grid_idx = titles_before_add.index(grid_title)
    if SWARM_TITLE not in titles_before_add:
        id_list = prs.slides._sldIdLst
        elements = list(id_list)
        new_el = elements[-1]
        id_list.remove(new_el)
        id_list.insert(grid_idx + 1, new_el)

    titles_final = [slide_title(s) for s in prs.slides]
    if SWARM_TITLE in titles_before_add:
        expected = titles_before_add  # the in-place path keeps the page exactly where it was
    else:
        expected = (titles_before_add[:grid_idx + 1] + [SWARM_TITLE]
                    + titles_before_add[grid_idx + 1:])
    if titles_final != expected:
        raise SystemExit(f"[38] the deck reads {titles_final}, not the expected order")

    dest = str(DECK)
    superseded = be.archive_superseded(DECK)
    if superseded:
        print(f"[38] previous deck -> {superseded.relative_to(be.PROJECT)}")
    prs.save(dest)

    after_prs = Presentation(dest)
    # every pre-existing page keeps exactly its pictures; the new page carries the swarm PNG alone
    for i, t in enumerate(titles_final):
        now_hashes = p21.picture_hashes(after_prs.slides[i])
        if t == SWARM_TITLE:
            if now_hashes != [sha256(png_path)[:16]]:
                raise SystemExit("[38] the swarm page does not embed exactly the swarm PNG "
                                 f"({now_hashes})")
            continue
        if now_hashes != before_hashes[t]:
            raise SystemExit(f"[38] page {t[:30]}…'s pictures changed in the save")
    if len(p21.picture_hashes(after_prs.slides[grid_idx + 1])) != 1:
        raise SystemExit("[38] the swarm page holds more than one picture")

    previews = []
    for index, slide2 in enumerate(after_prs.slides, start=1):
        target = p05.preview_file(dest, index)
        p28.preview_slide(slide2, target)
        previews.append(target.name)
    pruned = p05.prune_previews(dest, len(after_prs.slides))
    print(f"[38] {DECK.name}: {len(after_prs.slides)} pages, previews {previews}"
          + (f", pruned {pruned}" if pruned else ""))

    record = be.new_record(f"{be.PRODUCER}-symmetry-counts-and-swarm")
    man = {
        "stamp": args.stamp,
        "written_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "deck": {"path": str(DECK.relative_to(be.PROJECT)), "pages": len(after_prs.slides),
                 "sha256": sha256(DECK),
                 "swarm_page_position": grid_idx + 2,
                 "annotations": added,
                 "swarm_title": SWARM_TITLE},
        "figure": {"svg": str(svg_path.relative_to(be.PROJECT)), "svg_sha256": sha256(svg_path),
                   "png": str(png_path.relative_to(be.PROJECT)), "png_sha256": sha256(png_path)},
        "inputs": {str(SYMMETRY_DIR.relative_to(be.PROJECT)): {
                        f.name: sha256(f) for f in sorted(SYMMETRY_DIR.glob("*.csv"))}},
        "counts_source": "36's per-page symmetry files; BANC's sides via 37's validated "
                         "skeleton-density assignment",
        "gates_passed": ["pictures unchanged on pages 1-3 after annotation",
                         "63 count boxes per plate page",
                         "titles order verified after the sldId move",
                         "the swarm page holds exactly one picture",
                         "previews re-emitted for all 9 pages"],
        "limits": [
            "an owner rebuild (05/21/28) wipes pages 1-3's count boxes and may drop the swarm "
            "page's position: re-run 38 last (the lr_count names make a double-write refuse)",
            "the swarm's mean +/- sd is over the 21 per-type values of that group; small-n types "
            "move a mean more than the sd suggests",
        ],
    }
    (record / "run_manifest.json").write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[38] record -> {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
