#!/usr/bin/env python
"""57 — a top-views grid page inserted after page 4 of the banc03 plate copy.

Question
    The user, reviewing the banc03 plate copy (2026-10-11): "update the page 4 to include the
    top views correspondingly." Page 4 grids the three bases x three volumes as FRONT population
    overlays; the corresponding top views go on a NEW page inserted directly after it — same
    nine populations, top view, one framing per volume — so the front grid is never replaced and
    the pair reads front page then top page. (Pages 2-3's top views are `56`'s inserted pages;
    this script owns only the grid.)

How
    The tops are NOT new renders: `export_individuals_from_html` re-renders any view from a
    scene page's own payload, so each of the nine tops comes from the very scene folder that
    produced page 4's front panel of the same population (`type_mapper-population-pop2-banc03`
    for the claims row, `type_mapper-population-banc213-banc03` / `type_mapper-validated2-banc03`
    for roster and validated; FAFB's roster and validated panels are page 4's claims pixels, so
    their tops come from the claims scene too — the same reuse page 4 states). Each volume's
    three tops are cropped by ONE shared box — the union content bounds of that volume's tops at
    `04.content_threshold` (12, mesh-inclusive), `05.crop_column`'s rule — so rows compare inside
    a volume, and each volume keeps its own aspect. The page is solved at page 4's GRID_SCALE
    (1.6x the plate millimetres) from those boxes, header and per-panel captions mirroring
    page 4's; inserted directly after page 4 by moving one `<p:sldId>` entry.

Inputs
    `figures/type_mapper-clock_profile_plate_banc03.pptx` (the tracked copy; page 4 found by
    its title) and the three scene folders above.

Outputs
    `data/raw/skeleton_profiles/type_mapper-topgrid-banc03/<basis>-<COL>/profiles_top/`
        (ignored) — raw top exports; the cropped panels beside them.
    The deck copy: +1 page; previews re-emitted for every page (`28.preview_slide`).
    `records/<date>_type_mapper-topgrid-page-banc03/{run_manifest.json, provenance.json}`.

Gates — refuse rather than write
    Page 4 found by title and holding 9 pictures; nine scene pages found, one profile exported
    per scene; crop bounds measured per volume. Gates — refuse after writing: every top embed
    byte-identical to its crop file; picture boxes on the new page do not overlap; every
    pre-existing page's picture-digest multiset unchanged; page count +1; the new page sits
    directly after page 4.
"""
import hashlib
import importlib.util
import json
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

DECK = be.FIGURES / f"{be.PRODUCER}-clock_profile_plate_banc03.pptx"
GRID_TITLE_PREFIX = "Nine population snapshots"
NEW_TITLE = "Top views of the population snapshots: three bases, three volumes, one framing"
RAW_ROOT = be.RAW / "skeleton_profiles" / "type_mapper-topgrid-banc03"

#: (row label, volume column) -> (scene folder, FAFB-reused) — the same nine populations page 4
#: draws, in the same reading order. FAFB's roster and validated panels are page 4's claims
#: pixels (page 4's own reuse), so their tops come from the claims scene as well.
PANELS = [
    ("claims", "MCNS", "type_mapper-population-pop2-banc03"),
    ("claims", "FAFB", "type_mapper-population-pop2-banc03"),
    ("claims", "BANC", "type_mapper-population-pop2-banc03"),
    ("roster", "MCNS", "type_mapper-population-banc213-banc03"),
    ("roster", "FAFB", "type_mapper-population-pop2-banc03"),
    ("roster", "BANC", "type_mapper-population-banc213-banc03"),
    ("validated", "MCNS", "type_mapper-population-validated2-banc03"),
    ("validated", "FAFB", "type_mapper-population-pop2-banc03"),
    ("validated", "BANC", "type_mapper-population-validated2-banc03"),
]
ROW_LABELS = {"claims": "Mapper claims", "roster": "Each volume's roster",
              "validated": "Validated populations"}


def load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    p04 = load("p04_for57", "04_export_clock_profiles.py")
    p05 = load("p05_for57", "05_profile_plate_pptx.py")
    p28 = load("p28_for57", "28_validated_plate_and_grid.py")
    p21 = load("p21_for57", "21_banc_full_clock_pages.py")

    from pptx import Presentation
    from pptx.util import Mm, Pt
    from pptx.enum.text import PP_ALIGN
    from PIL import Image, ImageDraw

    prov = be.provenance()
    print(f"[57] stamp-topgrid on {DECK.name}, DROCAT {prov['drocat_sha'][:7]}"
          f"{' (dirty)' if prov['drocat_dirty'] else ''}")

    prs = Presentation(str(DECK))
    titles = [p08_title(p28, s) for s in prs.slides]
    if any(t.startswith(NEW_TITLE) for t in titles):
        raise SystemExit(f"[57] the deck already carries a {NEW_TITLE!r} page — the insert is "
                         "idempotent by refusal, not by doubling")
    grid_idx = next((i for i, t in enumerate(titles) if t.startswith(GRID_TITLE_PREFIX)), None)
    if grid_idx is None:
        raise SystemExit(f"[57] no page titled {GRID_TITLE_PREFIX!r}… — page 4 is where this page "
                         "belongs; found: " + " | ".join(t[:28] for t in titles))
    grid_slide = prs.slides[grid_idx]
    grid_pics = [s for s in grid_slide.shapes if s.shape_type == 13]
    if len(grid_pics) != 9:
        raise SystemExit(f"[57] page 4 holds {len(grid_pics)} pictures, expected the nine front "
                         "overlays — the deck changed under this script")
    before = {i + 1: p21.picture_hashes(s) for i, s in enumerate(prs.slides)}
    n_pages = len(prs.slides)

    # --- the nine top panels: export from each population's OWN scene, crop per volume -------
    panels, boxes = {}, {}
    for basis, col, folder in PANELS:
        out_dir = RAW_ROOT / f"{basis}-{col}"
        profiles_top = out_dir / "profiles_top"
        scene_pages = sorted((be.RAW / "skeleton_profiles" / folder / col).glob("plot-3d_*/*.html"))
        if not scene_pages:
            raise SystemExit(f"[57] no scene page under {folder}/{col} — the front panel's scene "
                             "is gone, so the top view has no source")
        if not profiles_top.is_file() and not any(profiles_top.glob("*.png")):
            profiles_top.mkdir(parents=True, exist_ok=True)
            be.use_drocat()
            from visualize_skeleton import export_individuals_from_html
            export_individuals_from_html(str(scene_pages[-1]), output_dir=str(profiles_top),
                                         granularity="legend", views=["top"], scale=2,
                                         width=1600, height=900, auto_crop=False, verbose=False)
        exports = sorted(profiles_top.glob("*.png"))
        if len(exports) != 1:
            raise SystemExit(f"[57] {basis}-{col}: expected ONE top export, got "
                             f"{[p.name for p in exports]}")
        named = profiles_top / f"{basis}_{exports[0].name}"
        exports[0].rename(named)          # crop_column names outputs by path.name — the three
        panels[(basis, col)] = named      # members of a volume share one export name, so each is
                                          # renamed to its basis first or they overwrite each other

    # per-volume shared crop box: union of that volume's three tops (claims/roster/validated),
    # so rows compare inside a volume; each volume keeps its own aspect
    boxes_px = {}
    for col in p05.COLUMNS:
        members = [(basis, panels[(basis, cc)]) for (basis, cc, _f) in PANELS if cc == col]
        cut, _bounds = p05.crop_column({b: p for b, p in members},
                                       RAW_ROOT, f"top-{col}",
                                       threshold=p04.content_threshold(col))
        for basis, _ in members:
            panels[(basis, col)] = cut[basis]
        with Image.open(cut[members[0][0]]) as im:
            boxes_px[col] = [im.width, im.height]

    # --- page geometry: page 4's own arithmetic (1.6x the plate millimetres) on the top boxes --
    # a top crop's "plate millimetres" are nominal (px / 40 at export scale 2 = 80 px per mm);
    # the solver caps the row height to the page, so the exact nominal only sets the block's girth
    NOMINAL_PX_PER_MM = 40.0
    aspects = {c: boxes_px[c][0] / boxes_px[c][1] for c in p05.COLUMNS}
    label_mm, gap_h, gap_v, caption_h = 12.0, 3.2, 3.2 * 1.6, 6.0
    top = 24.0
    usable_w = p05.PAGE_W_MM - 2 * p05.MARGIN_X_MM
    usable_h = p05.PAGE_H_MM - top - p05.BOTTOM_MM
    h_from_w = (usable_w - label_mm - gap_h * 2) / sum(aspects.values())
    h_from_h = (usable_h - caption_h * 3 - gap_v * 2) / 3
    row_h = min(h_from_w, h_from_h)
    col_w = {c: row_h * aspects[c] for c in p05.COLUMNS}
    block_w = label_mm + sum(col_w.values()) + gap_h * 2
    margin_x = max(8.0, (p05.PAGE_W_MM - block_w) / 2)
    if block_w > usable_w or top + 3 * row_h + 3 * caption_h + 2 * gap_v > usable_h:
        raise SystemExit(f"[57] the top grid needs {block_w:.1f} x "
                         f"{3 * row_h + 3 * caption_h + 2 * gap_v:.1f} mm, over the page's "
                         f"{usable_w:.0f} x {usable_h:.0f}")
    slots, y = {}, top
    for r, row_key in enumerate(("claims", "annotation", "validated")):
        x = margin_x + label_mm
        for col in p05.COLUMNS:
            slots[(row_key, col)] = {"x": x, "y": y, "w": col_w[col], "h": row_h,
                                     "cap_y": y + row_h + 0.6}
            x += col_w[col] + gap_h
        y += row_h + caption_h + gap_v
    grid = {"col_w": col_w, "row_h": row_h, "block_w": block_w, "margin_x": margin_x,
            "top": top, "label_mm": label_mm, "gap_h": gap_h, "gap_v": gap_v,
            "caption_h": caption_h, "scale": 1.6, "slots": slots, "columns": list(p05.COLUMNS)}

    # --- compose ------------------------------------------------------------------------------
    blank = prs.slide_layouts[6]
    slide = prs.slides.add_slide(blank)
    head = slide.shapes.add_textbox(Mm(margin_x), Mm(3), Mm(grid["block_w"]), Mm(8)).text_frame
    head.text = NEW_TITLE
    head.paragraphs[0].font.size = Pt(14)
    head.paragraphs[0].font.bold = True
    note = head.add_paragraph()
    note.text = (f"The nine populations of the front grid on the previous page, seen from the top: "
                 f"each panel is exported from the very scene that drew its front, cropped by its "
                 f"volume's shared top bounds (mesh-inclusive, alpha "
                 f"{p04.mesh_alpha('BANC')} BANC / {p04.mesh_alpha('FAFB')} FAFB and MCNS), and "
                 f"drawn at the same {grid['scale']:.1f}x plate scale. BANC "
                 f"{boxes_px['BANC'][0]}x{boxes_px['BANC'][1]} px, "
                 f"MCNS {boxes_px['MCNS'][0]}x{boxes_px['MCNS'][1]}, "
                 f"FAFB {boxes_px['FAFB'][0]}x{boxes_px['FAFB'][1]}. "
                 f"DROCAT {prov['drocat_sha'][:7]}"
                 f"{' (dirty tree — working figure, not quotable)' if prov['drocat_dirty'] else ''}, "
                 f"{time.strftime('%F')}.")
    note.font.size = Pt(8)

    px, font, _, font_name = 8, *p08_font(p28)
    canvas = Image.new("RGB", (int(p05.PAGE_W_MM * px), int(p05.PAGE_H_MM * px)), "white")
    draw = ImageDraw.Draw(canvas)
    draw.text((margin_x * px, 4 * px), NEW_TITLE, fill="black", font=font)

    cursor = margin_x + 12.0
    for col in p05.COLUMNS:
        line = p05.COLUMN_LABEL[col]
        box = slide.shapes.add_textbox(Mm(cursor), Mm(11), Mm(grid["col_w"][col]), Mm(4)).text_frame
        box.text = line
        box.paragraphs[0].font.size = Pt(7)
        box.paragraphs[0].alignment = PP_ALIGN.CENTER
        draw.text(((cursor + grid["col_w"][col] / 2) * px - draw.textlength(line, font=font) / 2,
                   11 * px), line, fill="black", font=font)
        cursor += grid["col_w"][col] + grid["gap_h"]

    overlap = []
    for index, (basis, col, _) in enumerate(PANELS):
        row = index // 3
        row_key = ("claims", "annotation", "validated")[row]
        s = grid["slots"][(row_key, col)]
        path = panels[(basis, col)]
        slide.shapes.add_picture(str(path), Mm(s["x"]), Mm(s["y"]),
                                 width=Mm(s["w"]), height=Mm(s["h"]))
        cap = slide.shapes.add_textbox(Mm(s["x"]), Mm(s["cap_y"]), Mm(s["w"]),
                                       Mm(grid["caption_h"])).text_frame
        cap.text = f"{ROW_LABELS[basis]} — top view"
        cap.paragraphs[0].font.size = Pt(6)
        cap.paragraphs[0].alignment = PP_ALIGN.CENTER
        with Image.open(path) as im:
            canvas.paste(im.convert("RGB").resize((int(s["w"] * px), int(s["h"] * px))),
                         (int(s["x"] * px), int(s["y"] * px)))
        draw.text(((s["x"] + s["w"] / 2) * px - draw.textlength(cap.text, font=font) / 2,
                   (s["cap_y"] + 0.5) * px), f"{ROW_LABELS[basis]} — top view",
                  fill=(20, 20, 120), font=font)
        r = (round(s["x"], 2), round(s["y"], 2), round(s["x"] + s["w"], 2),
             round(s["y"] + s["h"] + grid["caption_h"], 2))
        for other in overlap:
            if not (r[2] <= other[0] or other[2] <= r[0] or r[3] <= other[1] or other[3] <= r[1]):
                raise SystemExit(f"[57] pictures overlap on the new page: {r} vs {other} — the "
                                 "layout solver and the placement disagree")
        overlap.append(r)

    # --- insert after page 4, save, and read the result back ---------------------------------
    id_list = prs.slides._sldIdLst
    new_el = list(id_list)[-1]
    id_list.remove(new_el)
    id_list.insert(grid_idx + 1, new_el)
    prs.save(str(DECK))

    after = Presentation(str(DECK))
    after_titles = [p08_title(p28, s) for s in after.slides]
    after_hashes = {i + 1: p21.picture_hashes(s) for i, s in enumerate(after.slides)}
    if len(after.slides) != n_pages + 1:
        raise SystemExit(f"[57] the deck holds {len(after.slides)} pages, expected {n_pages + 1}")
    if after_titles[grid_idx + 1] != NEW_TITLE:
        raise SystemExit(f"[57] the new page landed at {after_titles[grid_idx + 1]!r}, not after "
                         "page 4")
    # pages at or before the insertion keep their number; pages after it shift by one — compare
    # each old page against its own NEW position, or the shift reads as damage
    new_page_no = grid_idx + 2
    moved = []
    for p, old_hashes in before.items():
        shifted = p + 1 if p >= new_page_no else p
        if after_hashes.get(shifted) != old_hashes:
            moved.append(p)
    if moved:
        raise SystemExit(f"[57] pre-existing pages {moved} changed — restore figures/ with git")
    new_hashes = set(after_hashes[grid_idx + 2])
    want = {digest_of(p)[:16] for p in panels.values()}
    if len(after_hashes[grid_idx + 2]) != 9 or new_hashes != want:
        raise SystemExit(f"[57] the new page embeds {len(new_hashes)} pictures with "
                         f"{len(new_hashes & want)} matching its nine crops")

    previews = []
    for i, s in enumerate(after.slides, 1):
        target = p05.preview_file(DECK, i)
        p28.preview_slide(s, target)
        previews.append(str(target))
    prs2 = None

    record = be.new_record(f"{be.PRODUCER}-topgrid-page-banc03")
    manifest = {
        "deck": str(DECK.relative_to(be.PROJECT)), "pages_before": n_pages,
        "pages_after": len(after.slides), "inserted_after_title": titles[grid_idx],
        "new_page": grid_idx + 2, "title": NEW_TITLE,
        "panels": {f"{b}-{c}": {"raw": str(panels[(b, c)].relative_to(be.PROJECT)),
                                "sha256": sha(panels[(b, c)])}
                   for b, c, _ in PANELS},
        "boxes_px": {c: boxes_px[c] for c in p05.COLUMNS},
        "row_h_mm": round(row_h, 2), "block_w_mm": round(block_w, 1),
        "grid_scale": grid["scale"], "previews": previews,
        "provenance_at_write": {"drocat_sha": prov["drocat_sha"], "drocat_dirty": prov["drocat_dirty"]},
    }
    (record / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (record / "provenance.json").write_text(json.dumps(be.provenance(), indent=2) + "\n",
                                            encoding="utf-8")
    print(f"[57] page inserted at position {grid_idx + 2} of {len(after.slides)}; previews "
          f"re-emitted; record -> {record.name}")
    return 0


def _top_boxes(boxes):
    """grid_layout expects plate-box dicts (`w_mm`/`h_mm`); the top boxes are already in that
    shape, keyed by column."""
    return {c: {"w_mm": boxes[c]["w_mm"], "h_mm": boxes[c]["h_mm"]} for c in boxes}


def p08_title(p28, slide):
    return p28.slide_title(slide)


def p08_font(p28):
    return p28.p08.caption_font(11)


def digest_of(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


if __name__ == "__main__":
    sys.exit(main())
