#!/usr/bin/env python
"""56 — top+front pair pages for the banc03 plate copy: one page inserted
after each of pages 2 and 3, each cell showing the page's own FRONT view
(duplicated bytes) beside the TOP view of the same scene.

Question
    The user, reviewing the banc03 plate copy (2026-10-11): "write new pages
    of 2,3, don't replace them" — then, asked which pages: "write pages of
    the top views + front views, inserted after the current pages 2 and 3,
    with the duplicated front views in pages 2 and 3."

How
    The top views are NOT new renders: `export_individuals_from_html`
    re-renders any view from a scene page's own payload with the dataset's
    cameras, so each column's tops come from the VERY scene folder that
    produced the page's front cells (`type_mapper-full5/FAFB` for the claims
    column both pages reuse, `type_mapper-banc213-banc03/{MCNS,BANC}` for
    page 2's roster columns, `type_mapper-validated2-banc03/{MCNS,BANC}` for
    page 3's validated columns). The tops are cropped by `05.crop_column`'s
    unified-bounds rule at `04.content_threshold(column)` — the same rule
    that cut the fronts. Each new page copies the source page's title band,
    row labels, L|R captions and column headers verbatim (deepcopied XML,
    formatting kept; the title's note line states the pairing; captions ride
    the front image at their source-relative offset; headers centre on their
    pair), re-embeds every front cell byte-for-byte from the source page, and
    places the top crop beside it at a common solved height. Inserted after
    page 2 and after page 3 (deck order 1, 2, NEW, 3, NEW, 4..9); the main
    deck and the expansion copy are untouched.

Inputs
    `figures/type_mapper-clock_profile_plate_banc03.pptx` (the tracked copy;
    pages 2 = `21`'s roster plate, 3 = `28`'s validated plate, 63 cells each)
    and the five scene folders above.

Outputs
    `data/raw/skeleton_profiles/type_mapper-topfront-banc03/<basis>-<COL>/`
        individual_profiles_top/top_<TYPE>.png (ignored) — raw top exports.
    `data/processed/type_mapper-plate_cells_topfront-banc03/` (ignored) —
        cropped tops, `<tag>_top_<TYPE>.png`.
    The deck copy: 9 -> 11 pages, previews `{1..11}.png` re-emitted
    (`28.preview_slide`).
    `records/<date>_type_mapper-topfront-plate-pages-banc03/{record.md,
    run_manifest.json, provenance.json}`.

Gates — refuse rather than write
    Cell mapping: 63 pictures per source page mapping 1:1 onto 21 rows x 3
    columns; per-row population counts parsed from the page's own row labels
    equal the tables behind that page's columns (roster / claims /
    validated). Tops: 21 per column at viewport x scale size; crop bounds
    measured per column.
Gates — refuse after writing
    Every front embed byte-identical to its source cell; every top embed
    byte-identical to its crop file; picture boxes on the new pages do not
    overlap; the pre-existing pages' picture-digest multiset is unchanged
    and each original page sits at its mapped new index; page count 11.
"""
import copy
import hashlib
import io
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402


def _load(name, file):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).resolve().parent / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


p04 = _load("p04_for56", "04_export_clock_profiles.py")
p05 = _load("p05_for56", "05_profile_plate_pptx.py")
p08 = _load("p08_for56", "08_banc_clock_sets_vs_mapped.py")
p28 = _load("p28_for56", "28_validated_plate_and_grid.py")

DECK = be.FIGURES / "type_mapper-clock_profile_plate_banc03.pptx"
PREVIEW_DIR = be.FIGURES / "type_mapper-clock_profile_plate_banc03"
RENDER_OUT = be.RAW / "skeleton_profiles" / "type_mapper-topfront-banc03"
CROP_OUT = be.PROCESSED / "type_mapper-plate_cells_topfront-banc03"

SCENES = {
    ("roster", "MCNS"): be.RAW / "skeleton_profiles" / "type_mapper-banc213-banc03" / "MCNS",
    ("roster", "BANC"): be.RAW / "skeleton_profiles" / "type_mapper-banc213-banc03" / "BANC",
    ("validated", "MCNS"): be.RAW / "skeleton_profiles" / "type_mapper-validated2-banc03" / "MCNS",
    ("validated", "BANC"): be.RAW / "skeleton_profiles" / "type_mapper-validated2-banc03" / "BANC",
    ("claims", "FAFB"): be.RAW / "skeleton_profiles" / "type_mapper-full5" / "FAFB",
}
PAGE_COLS = {
    2: {"MCNS": ("roster", "male-cns:v1.0"), "FAFB": ("claims", "flywire_FAFB_v783"),
        "BANC": ("roster", "banc_v888")},
    3: {"MCNS": ("validated", "male-cns:v1.0"), "FAFB": ("claims", "flywire_FAFB_v783"),
        "BANC": ("validated", "banc_v888")},
}
COLUMN_NAMES = ("MCNS", "FAFB", "BANC")
VIEWPORT = (1600, 900)
SCALE = 2
PAIR_GAP = 1.2
COL_GAP = 1.5
LEFT_X = 80.65          # the source plate's first column left, mm
RIGHT_MARGIN = 205.0    # mm
ROW_CENTER_OFFSET = 6.405  # source cells centre on row_top + 6.405 (BANC's +1.5 evens out)

#: the table behind each column basis, for the row-label population gate
ROWS_TABLES = {
    "roster-MCNS": ("records/2026-10-11_type_mapper-banc-213-pages-banc213-banc03/mcns219_rows.csv",
                    "fafb_row"),
    "roster-BANC": ("records/2026-10-11_type_mapper-banc-213-pages-banc213-banc03/banc213_rows.csv",
                    "fafb_row"),
    "validated-MCNS": ("records/2026-10-11_type_mapper-validated-plate-and-grid-validated2-banc03/validated_rows.csv",
                       "settled_type"),
    "validated-BANC": ("records/2026-10-11_type_mapper-validated-plate-and-grid-validated2-banc03/validated_rows.csv",
                       "settled_type"),
    "claims-FAFB": ("data/clock_native/fafb_circadian_clock.csv", "type"),
}


def fail(msg):
    raise SystemExit(f"[GATE FAIL] {msg}")


def sha(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def mm(v: float) -> int:
    from pptx.util import Emu
    return Emu(int(round(v * 36000)))


def scene_html(folder: Path) -> Path:
    pages = sorted(folder.glob("plot-3d_*/*.html"))
    if len(pages) != 1:
        fail(f"{folder}: expected one scene page, got {[p.name for p in pages]}")
    return pages[0]


def export_tops(basis: str, column: str) -> dict:
    """Top view per type from the column's own scene (idempotent)."""
    out_dir = RENDER_OUT / f"{basis}-{column}" / "individual_profiles_top"
    out_dir.mkdir(parents=True, exist_ok=True)
    types = sorted(p.stem.removeprefix("top_") for p in out_dir.glob("top_*.png"))
    if len(types) == 21:
        return {t: out_dir / f"top_{t}.png" for t in types}
    be.use_drocat()
    from visualize_skeleton import export_individuals_from_html
    page = scene_html(SCENES[(basis, column)])
    export_individuals_from_html(
        str(page), output_dir=str(out_dir), granularity="layer",
        views=["top"], scale=SCALE, width=VIEWPORT[0], height=VIEWPORT[1],
        auto_crop=False, verbose=False)
    wrote = sorted(out_dir.glob("top_*.png"))
    if len(wrote) != 21:
        fail(f"{basis}/{column}: {len(wrote)} top exports, expected 21")
    for p in wrote:
        with Image.open(p) as im:
            if list(im.size) != [VIEWPORT[0] * SCALE, VIEWPORT[1] * SCALE]:
                fail(f"{p.name}: {im.size} != viewport x scale")
    print(f"[56] tops exported: {basis}/{column} (21)")
    return {p.stem.removeprefix("top_"): p for p in wrote}


def crop_tops(basis: str, column: str, tops: dict) -> dict:
    tag = f"top-{basis}-{column}"
    cells, bounds = p05.crop_column(dict(tops), CROP_OUT, tag=tag,
                                    threshold=p04.content_threshold(column))
    if not bounds:
        fail(f"{tag}: crop bounds came back empty")
    print(f"[56] cropped: {tag} bounds {bounds}")
    return cells


def population_counts(basis: str, column: str) -> dict:
    path, col = ROWS_TABLES[f"{basis}-{column}"]
    df = pd.read_csv(be.PROJECT / path, dtype=str)
    if basis == "validated":
        df = df[df["volume"] == column]
    return df.groupby(col).size().to_dict()


def parse_label_counts(text: str) -> dict:
    line2 = text.split("\n")[1]
    out = {}
    for part in line2.split("/"):
        n, name = part.strip().split(" ", 1)
        out[name.strip()] = int(n)
    return out


def collect_page(slide, page_no: int) -> dict:
    pics, texts = [], []
    for sh in slide.shapes:
        if sh.shape_type == 13:
            pics.append({"sh": sh, "left": sh.left.mm, "top": sh.top.mm,
                         "w": sh.width.mm, "h": sh.height.mm,
                         "sha": sha(sh.image.blob)})
        elif sh.has_text_frame and sh.text_frame.text.strip():
            texts.append({"sh": sh, "left": sh.left.mm, "top": sh.top.mm,
                          "w": sh.width.mm, "h": sh.height.mm,
                          "text": sh.text_frame.text})
    if len(pics) != 63:
        fail(f"page {page_no}: {len(pics)} pictures, expected 63")
    col_lefts = sorted({round(p["left"], 1) for p in pics})
    if len(col_lefts) != 3:
        fail(f"page {page_no}: column lefts {col_lefts} != 3")
    anchors = sorted({round(p["top"], 1) for p in pics
                      if abs(p["left"] - col_lefts[0]) < 0.5})
    if len(anchors) != 21:
        fail(f"page {page_no}: {len(anchors)} row anchors, expected 21")
    for p in pics:
        p["row"] = min(range(21), key=lambda i: abs(p["top"] - anchors[i]))
        p["col"] = min(range(3), key=lambda i: abs(p["left"] - col_lefts[i]))
    if len({(p["row"], p["col"]) for p in pics}) != 63:
        fail(f"page {page_no}: cell mapping is not 1:1")
    labels = [t for t in texts if "\n" in t["text"] and " MCNS / " in t["text"]]
    if len(labels) != 21:
        fail(f"page {page_no}: {len(labels)} row labels, expected 21")
    labels.sort(key=lambda t: t["top"])
    row_types = [(lab["text"].split("\n")[0].replace(" *", "").strip(),
                  parse_label_counts(lab["text"])) for lab in labels]
    cells = {(p["row"], COLUMN_NAMES[p["col"]]): p for p in pics}
    captions = [t for t in texts
                if "|" in t["text"] and t["text"].replace("|", "").isdigit()]
    if len(captions) != 63:
        fail(f"page {page_no}: {len(captions)} L|R captions, expected 63")
    cap_by_cell = {}
    for c in captions:
        best = min(cells.items(),
                   key=lambda kv: abs(kv[1]["left"] - c["left"])
                   + abs(kv[1]["top"] - c["top"]))
        cap_by_cell[best[0]] = c
    if len(cap_by_cell) != 63:
        fail(f"page {page_no}: captions did not map 1:1 onto cells")
    headers = [t for t in texts if t["text"] in
               ("male-CNS (v1.0)", "FAFB (v783)", "BANC (v888)")]
    if len(headers) != 3:
        fail(f"page {page_no}: {len(headers)} column headers, expected 3")
    title = [t for t in texts if t["left"] < 20 and t["top"] < 10]
    if len(title) != 1:
        fail(f"page {page_no}: {len(title)} title boxes, expected 1")
    return {"pics": pics, "labels": labels, "cells": cells,
            "row_types": row_types, "captions": cap_by_cell,
            "headers": headers, "title": title[0], "anchors": anchors}


def gate_populations(page_no: int, data: dict):
    for row, (type_name, counts) in enumerate(data["row_types"]):
        for col_name, (basis, _ds) in PAGE_COLS[page_no].items():
            want = counts[col_name]
            got = population_counts(basis, col_name).get(type_name)
            if got != want:
                fail(f"page {page_no} row {type_name!r}: label says "
                     f"{want} {col_name}, {basis} table says {got}")
    print(f"[56] page {page_no}: 21 row labels equal their tables")


def solve_layout(data: dict, top_sizes: dict):
    aspects = {}
    for col_name in COLUMN_NAMES:
        cell = next(p for (r, c), p in data["cells"].items() if c == col_name)
        tw, th = top_sizes[col_name]
        aspects[col_name] = (cell["w"] / cell["h"], tw / th)
    total_a = sum(f + t for f, t in aspects.values())
    h = (RIGHT_MARGIN - LEFT_X - 3 * PAIR_GAP - 2 * COL_GAP) / total_a
    h = min(h, 12.81)
    lefts, x = {}, LEFT_X
    for col_name in COLUMN_NAMES:
        a_f, a_t = aspects[col_name]
        lefts[col_name] = x
        x += h * (a_f + a_t) + PAIR_GAP + COL_GAP
    if lefts["BANC"] + h * sum(aspects["BANC"]) + PAIR_GAP > RIGHT_MARGIN:
        fail("pair layout overflows the right margin")
    return h, lefts, aspects


def add_pair_page(prs, page_no: int, data: dict, cropped: dict,
                  h: float, lefts: dict, aspects: dict):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    sp_tree = slide.shapes._spTree
    for t in data["labels"] + [data["title"]]:
        sp_tree.append(copy.deepcopy(t["sh"]._element))
    # title note line -> the pairing note
    new_title = next(s for s in slide.shapes if s.has_text_frame
                     and s.left.mm < 20 and s.top.mm < 10)
    paras = new_title.text_frame.paragraphs
    if len(paras) < 2 or not paras[1].runs:
        fail("title box has no note line with runs")
    note = (f"left: front (page {page_no} pixels, unchanged) | right: top view "
            f"of the same scene and settings")
    paras[1].runs[0].text = note
    for r in paras[1].runs[1:]:
        r.text = ""
    # headers: re-centre over each pair
    for hdr in data["headers"]:
        col_name = {"male-CNS (v1.0)": "MCNS", "FAFB (v783)": "FAFB",
                    "BANC (v888)": "BANC"}[hdr["text"]]
        el = copy.deepcopy(hdr["sh"]._element)
        sp_tree.append(el)
    placed = []
    for row in range(21):
        type_name, _counts = data["row_types"][row]
        y = data["anchors"][row] + ROW_CENTER_OFFSET - h / 2
        for col_name in COLUMN_NAMES:
            src = data["cells"][(row, col_name)]
            a_f, a_t = aspects[col_name]
            fx = lefts[col_name]
            tx = fx + h * a_f + PAIR_GAP
            fw, tw = h * a_f, h * a_t
            top_path = cropped[(col_name, type_name)]
            front_blob = _front_blob(src)
            top_blob = top_path.read_bytes()
            slide.shapes.add_picture(io.BytesIO(front_blob),
                                     mm(fx), mm(y), mm(fw), mm(h))
            slide.shapes.add_picture(io.BytesIO(top_blob),
                                     mm(tx), mm(y), mm(tw), mm(h))
            placed.append({"x": fx, "y": y, "w": fw, "h": h,
                           "sha": sha(front_blob), "kind": "front",
                           "cell": (row, col_name)})
            placed.append({"x": tx, "y": y, "w": tw, "h": h,
                           "sha": sha(top_blob), "kind": "top",
                           "cell": (row, col_name)})
            cap = data["captions"][(row, col_name)]
            sp_tree.append(copy.deepcopy(cap["sh"]._element))
            new_cap = list(slide.shapes)[-1]
            new_cap.left = mm(fx + (cap["left"] - src["left"]))
            new_cap.top = mm(y + (cap["top"] - src["top"]))
    # headers positioned now that lefts are known
    header_shapes = [s for s in slide.shapes if s.has_text_frame
                     and s.text_frame.text in
                     ("male-CNS (v1.0)", "FAFB (v783)", "BANC (v888)")]
    for hs in header_shapes:
        col_name = {"male-CNS (v1.0)": "MCNS", "FAFB (v783)": "FAFB",
                    "BANC (v888)": "BANC"}[hs.text_frame.text]
        a_f, a_t = aspects[col_name]
        pair_w = h * (a_f + a_t) + PAIR_GAP
        hs.left = mm(lefts[col_name] + pair_w / 2 - hs.width.mm / 2)
        hs.top = mm(8.6)
    return slide, placed


def _front_blob(src: dict) -> bytes:
    return src["sh"].image.blob


def check_overlaps(placed):
    boxes = [(p["x"], p["y"], p["x"] + p["w"], p["y"] + p["h"]) for p in placed]
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            if a[0] < b[2] - 0.05 and b[0] < a[2] - 0.05 \
                    and a[1] < b[3] - 0.05 and b[1] < a[3] - 0.05:
                fail(f"picture overlap at {placed[i]['cell']} vs "
                     f"{placed[j]['cell']}: {a} {b}")


def main():
    print(f"[56] top+front plate pages — {datetime.now():%Y-%m-%d %H:%M:%S}")
    from pptx import Presentation
    prs = Presentation(DECK)
    if len(prs.slides) != 9:
        fail(f"deck has {len(prs.slides)} pages, expected 9 (pre-insertion)")
    before_lists = [[sha(p.image.blob) for p in s.shapes if p.shape_type == 13]
                    for s in prs.slides]
    before_multiset = sorted(tuple(l) for l in before_lists)

    CROP_OUT.mkdir(parents=True, exist_ok=True)
    cropped_all, top_sizes = {}, {}
    for page_no, cols in PAGE_COLS.items():
        for col_name, (basis, _ds) in cols.items():
            tops = export_tops(basis, col_name)
            cropped = crop_tops(basis, col_name, tops)
            for t, p in cropped.items():
                cropped_all[(page_no, col_name, t)] = p
            with Image.open(next(iter(cropped.values()))) as im:
                top_sizes[(page_no, col_name)] = im.size
    print(f"[56] tops exported + cropped: {len(cropped_all)} cells")

    pages_data = {n: collect_page(prs.slides[n - 1], n) for n in (2, 3)}
    for n, data in pages_data.items():
        gate_populations(n, data)

    new_pages = {}
    for page_no in (2, 3):
        data = pages_data[page_no]
        col_sizes = {c: top_sizes[(page_no, c)] for c in COLUMN_NAMES}
        h, lefts, aspects = solve_layout(data, col_sizes)
        cropped = {(c, t): cropped_all[(page_no, c, t)]
                   for c in COLUMN_NAMES
                   for t, _ in data["row_types"]}
        slide, placed = add_pair_page(prs, page_no, data, cropped, h, lefts,
                                      aspects)
        check_overlaps(placed)
        fronts = [p for p in placed if p["kind"] == "front"]
        for p in fronts:
            if p["sha"] != data["cells"][p["cell"]]["sha"]:
                fail(f"front embed drift at {p['cell']}")
        tops = [p for p in placed if p["kind"] == "top"]
        for p in tops:
            t_name = data["row_types"][p["cell"][0]][0]
            file_sha = sha(cropped_all[(page_no, p["cell"][1], t_name)].read_bytes())
            if p["sha"] != file_sha:
                fail(f"top embed drift at {p['cell']}")
        new_pages[page_no] = placed
        print(f"[56] page {page_no} pair page composed: h={h:.2f} mm, "
              f"63 front + 63 top embeds verified")

    # insert: appended at 9/10 -> move to after page 2 and after page 3
    lst = prs.slides._sldIdLst
    ids = list(lst)
    lst.remove(ids[9])
    lst.insert(2, ids[9])
    ids = list(lst)
    lst.remove(ids[10])
    lst.insert(4, ids[10])
    if len(prs.slides) != 11:
        fail(f"deck now has {len(prs.slides)} pages, expected 11")
    after_lists = [[sha(p.image.blob) for p in s.shapes if p.shape_type == 13]
                   for s in prs.slides]
    new_tuples = [tuple(sorted([p["sha"] for p in new_pages[2]])),
                  tuple(sorted([p["sha"] for p in new_pages[3]]))]
    if sorted(tuple(sorted(l)) for l in after_lists) != sorted(
            [tuple(sorted(l)) for l in before_lists] + new_tuples):
        real = sorted(tuple(sorted(l)) for l in after_lists)
        want = sorted([tuple(sorted(l)) for l in before_lists] + new_tuples)
        only_real = [t for t in real if t not in want]
        only_want = [t for t in want if t not in real]
        fail("pre-existing pages' picture multiset changed: "
             f"only_real={[ (len(t), t[:2]) for t in only_real ]} "
             f"only_want={[ (len(t), t[:2]) for t in only_want ]}")
    mapped = {0: 0, 1: 1, 2: 3, 3: 5, 4: 6, 5: 7, 6: 8, 7: 9, 8: 10}
    for old_idx, new_idx in mapped.items():
        if before_lists[old_idx] != after_lists[new_idx]:
            fail(f"original page {old_idx + 1} digests changed at new "
                 f"position {new_idx + 1}")
    heights = {n: round(new_pages[n][0]["h"], 3) for n in (2, 3)}
    prs.save(DECK)
    print(f"[56] deck saved: {len(prs.slides)} pages, pair heights {heights}")

    check = Presentation(DECK)
    if len(check.slides) != 11:
        fail("saved deck page count drifted")
    saved_lists = [[sha(p.image.blob) for p in s.shapes if p.shape_type == 13]
                   for s in check.slides]
    if [sorted(l) for l in saved_lists] != [sorted(l) for l in after_lists]:
        fail("saved deck digest lists differ from the in-memory deck")
    print("[56] digest gates: originals unchanged, positions mapped")

    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    for i, s in enumerate(check.slides, start=1):
        p28.preview_slide(s, PREVIEW_DIR / f"{i}.png")
    print(f"[56] previews re-emitted: {PREVIEW_DIR}/{{1..11}}.png")

    record = be.new_record("type_mapper-topfront-plate-pages-banc03")
    manifest = {
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/56_top_front_plate_pages.py",
        "deck": str(DECK.relative_to(be.PROJECT)),
        "pages_before": 9, "pages_after": 11,
        "inserted_after": [2, 3],
        "pair_height_mm": heights,
        "scenes": {f"{b}-{c}": str(f.relative_to(be.PROJECT))
                   for (b, c), f in SCENES.items()},
        "tops_raw": str(RENDER_OUT.relative_to(be.PROJECT)),
        "tops_cropped": str(CROP_OUT.relative_to(be.PROJECT)),
        "gates": ["63 cells per source page map 1:1 onto 21 rows x 3 columns",
                  "row-label counts equal the roster/claims/validated tables",
                  "tops = 21 per column at viewport x scale, cropped by "
                  "05.crop_column at 04.content_threshold",
                  "front embeds byte-identical to the source cells",
                  "top embeds byte-identical to the crop files",
                  "no picture overlaps on the new pages",
                  "original pages' digest multiset unchanged and each at its "
                  "mapped new index",
                  "deck 9 -> 11 pages; previews 1..11 re-emitted"],
    }
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[56] record: {record}")
    print("[56] ALL GATES GREEN")


if __name__ == "__main__":
    main()
