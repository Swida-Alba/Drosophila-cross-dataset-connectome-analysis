#!/usr/bin/env python
"""28: the validated-basis plate page, the nine-snapshot grid, and the deck's page order.

Question
    Pages 1-2 draw each volume on the FAFB mapping's claims (male-CNS 204 / FAFB 242 / BANC 198) and
    pages 5-6 draw BANC on its own annotation (213). What do the same two views look like on the
    VALIDATED populations — male-CNS's **245**-neuron route population (`26`) and BANC's **198** after the
    curator's 15 uncorrected rejections come out (`27`) — with every neuron placed and coloured by the one
    FAFB clock type its `settled_type` names? Then: the three plate pages lead the deck, and the three
    population overlays fold into one nine-panel page so the three bases read at one scale.

Inputs
    ``data/clock_validated_expanded/MCNS_validated_245.csv`` and ``BANC_validated_198.csv`` (``26``/``27``:
    `16`'s columns plus the derived ``settled_type``), re-derived here against ``16.settled_type()`` — the
    rule's own home — so a table that drifted from its rule cannot be plated. FAFB's 242 cells and the
    204/242 overlay panels are reused byte-for-byte from the page-1 and roster population stamps
    (``--claims-overlay-stamp``, default ``pop2``; ``--roster-overlay-stamp``, default
    ``banc213``). Colours come from ``user_data/clock_neuron_palette.csv`` through
    `04`, keyed to the settled type (one of §0's 21). The live deck supplies page 1's geometry and the
    two earlier plate pages' measured boxes.

Outputs
    ``data/raw/skeleton_profiles/<producer>-<stamp>/{MCNS,BANC}/`` (the two new columns),
    ``<producer>-population-<stamp>/{MCNS,BANC}/`` (the two new panels),
    ``data/processed/<producer>-plate_cells_<stamp>/``, a plate page and a nine-panel page on
    ``figures/<producer>-clock_profile_plate.pptx``, the deck re-ordered so the three plates lead, every
    page preview re-emitted under its new number, and
    ``records/<date>_<producer>-validated-plate-and-grid-<stamp>/{record.md, validated_rows.csv,
    plate_manifest.json, run_manifest.json, provenance.json}``.

Versions
    `male-cns:v1.0`, `banc_v888`, `flywire_FAFB_v783`; mode `exact`; §0's axiom. The bases are named on
    the pages: 245 = 204 claims + 15 pooled + 26 route-added (`24`'s allocation letters); 198 = 27's 197
    + 1 verified (`35`). `BANC` reads
    the RE-PINNED-and-EXTENDED `BANC_validated_198.csv`: the curator's final 2026-10-05 pass was
    published as `BANC_validated_197.csv` (16 uncorrected rejections removed, 6 retyped kept), and
    `35` then added the one verified addition (`SMP540`, settled `DN1pD`) — so the live 198 = 197 + 1
    verified (182 claims + 2 pooled + 7 evidence-reached + 6 not mapped + 1 verified_added), a
    different table from the frozen morning cut of the same name (archived at
    `archive/2026-10-05_superseded-validated-198/`). The two manifests disambiguate the name.

Reuse, not a second copy
    `21` owns the render calls (parameterized by volume), the plate row placement (`compose_plate`) and
    the plate-page reader (`column_boxes`); `08` owns `own_slide`/`check_deck`/`caption_font`. What is new
    here is the validated membership, the 3 × 3 grid, the reorder, and a preview pass that re-renders
    every page after the order changes.
"""

import argparse
import csv
import hashlib
import importlib.util
import io
import json
import re
import shutil
import sys
import time
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402


def _load(name, file):
    spec = importlib.util.spec_from_file_location(name, be.ANALYSIS / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


p04 = _load("render04", "04_export_clock_profiles.py")
p05 = _load("plate05", "05_profile_plate_pptx.py")
p07 = _load("population07", "07_clock_population_panels.py")
p08 = _load("sets08", "08_banc_clock_sets_vs_mapped.py")
p13 = _load("sets13", "13_mcns_native_clock_sets.py")
p16 = _load("tables16", "16_native_and_mapper_tables.py")
p21 = _load("pages21", "21_banc_full_clock_pages.py")
p30 = _load("tiers30", "30_annotation_tiers_plate.py")

# 05 and 07 hold these as literals inside their own main(), so this is a restatement — which is why
# reorder() refuses rather than guessing: a renamed page title fails here, not as a silently
# mis-ordered deck (AGENTS.md §7's "two scripts joined by prose" register entry).
PAGE1_TITLE = "Circadian clock types across three connectomes"
PAGE2_TITLE = "Clock population, all 21 types overlaid"
PLATE_TITLE = "Validated clock populations plated on the 21 types"
GRID_TITLE = "Nine population snapshots: three bases, three volumes, one scale"

VALIDATED = {
    "MCNS": {"file": "data/clock_validated_expanded/MCNS_validated_245.csv", "neurons": 245,
             "tiers": {"claimed": 204, "pooled": 15, "route_added": 26},
             "basis": "male-CNS's 245-neuron route population (26)"},
    "BANC": {"file": "data/clock_validated_expanded/BANC_validated_198.csv", "neurons": 198,
             "tiers": {"claimed": 182, "pooled": 2, "evidence_reached": 7, "not_mapped": 6,
                       "verified_added": 1},
             "basis": "BANC's 198 validated neurons: 27's 197 + 35's one verified addition"},
}
# The grid's rows: (key, gutter label, panel source per column, the plate page that sets its scale).
# The label's SECOND line — the three counts — is never typed here: compose_grid draws it from
# panel_populations(), which derives every one from the table that defines it. A typed
# "204 / 242 / 213" would keep its numbers after a basis moved.
ROWS = (
    ("claims", "Mapper claims",
     {"MCNS": ("population-{claims}", "MCNS"), "FAFB": ("population-{claims}", "FAFB"),
      "BANC": ("population-{claims}", "BANC")}, PAGE1_TITLE),
    ("annotation", "Each volume's roster",
     {"MCNS": ("population-{roster}", "MCNS"), "FAFB": ("population-{claims}", "FAFB"),
      "BANC": ("population-{roster}", "BANC")}, p21.PAGE5_TITLE),
    ("validated", "Validated populations",
     {"MCNS": ("population-{stamp}", "MCNS"), "FAFB": ("population-{claims}", "FAFB"),
      "BANC": ("population-{stamp}", "BANC")}, PLATE_TITLE),
)
#: Which committed table supplies each panel's neurons AND each neuron's own `type` label. FAFB's
#: native column is its clock `type` — the 21 §0 names — so for FAFB native and mapped are one count.
FAFB_TABLE_14 = "data/clock_native/fafb_circadian_clock.csv"
POP_TABLE = {("claims", "MCNS"): p21.MCNS_TABLE_16, ("claims", "BANC"): p21.TABLE_16,
             ("annotation", "MCNS"): p21.MCNS_TABLE_16, ("annotation", "BANC"): p21.TABLE_16,
             ("validated", "MCNS"): VALIDATED["MCNS"]["file"],
             ("validated", "BANC"): VALIDATED["BANC"]["file"]}


def table_labels(rel):
    """bodyId -> that volume's OWN `type`, read from one of the committed neuron tables."""
    return {str(r["bodyId"]): (r.get("type") or "").strip()
            for r in csv.DictReader((be.PROJECT / rel).read_text(encoding="utf-8").splitlines())}


def panel_populations(groups, rows, basis):
    """The nine panels as neuron SETS, and from them both caption numbers.

    One derivation, two figures: `m neurons` and `k native types` come off the same id set, so they
    cannot end up describing different populations. Hardcoding 198/213/245 would let a page keep its
    old numbers after a table moved, and a fixed `/ 21 types` would state the FAFB row count where the
    reader is looking at a volume's own labels — BANC's 213 neurons carry 43 of them, male-CNS's 219
    carry 40, and only FAFB's own 21 are both native and mapped.
    """
    labels = {"FAFB": table_labels(FAFB_TABLE_14)}
    for key, rel in POP_TABLE.items():
        labels[key] = table_labels(rel)
    claims = {c: {str(b) for t in rows for b in groups[t][p05.GROUP_KEY[c]]} for c in p05.COLUMNS}
    pops = {}
    for column in p05.COLUMNS:
        pops[("claims", column)] = claims[column]
        pops[("annotation", column)] = claims[column]
        pops[("validated", column)] = claims[column]
    # The roster row is `16`'s own table read on each side: BANC's 213 clock annotation and male-CNS's
    # 219 neurons the mapping reaches (204 claims + 15 pool-only). The validated row is `26`/`27`.
    for column in ("MCNS", "BANC"):
        pops[("annotation", column)] = set(labels[("annotation", column)])
        pops[("validated", column)] = set(labels[("validated", column)])
    counts, natives = {r: {} for r, _, _, _ in ROWS}, {r: {} for r, _, _, _ in ROWS}
    for (row, column), ids in sorted(pops.items()):
        table = labels[column if column == "FAFB" else (row, column)]
        types, missing = set(), []
        for b in ids:
            t = table.get(b)
            if t is None:
                missing.append(b)
            elif not t:
                raise SystemExit(f"[28] {row}/{column}: {b} carries no native `type` in "
                                 f"{POP_TABLE.get((row, column), FAFB_TABLE_14)} — counting around a "
                                 "blank would make the caption's type number a guess")
            else:
                types.add(t)
        if missing:
            raise SystemExit(f"[28] {row}/{column}: {len(missing)} neuron(s) {missing[:3]} are in "
                             "this panel but not in the table that would name them — the panel and "
                             "its label source disagree about the population")
        counts[row][column] = len(ids)
        natives[row][column] = len(types)
    for column in ("MCNS", "BANC"):
        want = basis[column]["neurons"]
        if counts["validated"][column] != want:
            raise SystemExit(f"[28] the validated {column} panel holds {counts['validated'][column]} "
                             f"ids but `28`'s own reader counted {want} rows in "
                             f"{VALIDATED[column]['file']} — one of them is reading a duplicate")
    return counts, natives
# The deck's page set after this script runs. `07`'s and `21`'s single-basis overlay pages are DROPPED:
# page 4 holds all three bases' overlays in one view, so those two pages repeat panels the reader has
# already seen, and the panel FILES stay on disk as page 4's inputs.
DROP_TITLES = (PAGE2_TITLE, p21.PAGE6_TITLE)
# `30`'s two annotation-tier pages sit last. Their titles come from `30.TITLES` rather than
# being typed here, because `30` finds its own pages by exact title through `08.own_slide` -- a
# literal in this file could drift from the one that names them, and this tuple is the guard that
# refuses a reorder which would drop a page.
DECK_ORDER = (PAGE1_TITLE, p21.PAGE5_TITLE, PLATE_TITLE, GRID_TITLE,
              p08.PAGE_TITLE, p13.PAGE_TITLE, p30.TITLES["BANC"], p30.TITLES["MCNS"])
# Panels are drawn at 1.6× the plates' millimetres: at 1:1 the nine filled the top third of the sheet
# and the differences a grid exists to show were the size of a fingernail. The gutter and captions stay
# unscaled, so the block is 34 + 1.6 × (78.6 + 4.0) = 166 mm of the 186 mm usable width.
GRID_SCALE = 1.6
# Front-matter wording for the four pages this script leaves in front of the deck. One title line plus
# ONE 7 pt note line, because the band above the first image row is 13 mm on the plates (and the column
# headers live in its last 4 mm): a note that wraps lands on the images.
HEADER_TOP_MM, HEADER_H_MM = 1.5, 6.6
HEADER_TITLE_PT, HEADER_NOTE_PT = 11.5, 6.5
COLUMN_LABEL_TOP_MM, COLUMN_LABEL_H_MM = 8.6, 3.4
OUTLINE_GATE_PX = 6
SCALE_GATE_MM = 0.01
CAPTION_H_MM = 6.0


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def blob_digest(shape):
    """A picture's own bytes, truncated exactly as `digest()` truncates a file's.

    The two once disagreed (12 hex vs 16), which made a page that embedded its source files perfectly
    fail the check that says so — a comparison that can never be true is worse than no check, because
    the next author "fixes" the page instead of the predicate.
    """
    return hashlib.sha256(shape.image.blob).hexdigest()[:16]


# ------------------------------------------------------------------ membership

def load_validated(groups):
    """The two validated populations partitioned by `settled_type`, with the rule re-derived.

    `settled_type` is `16`'s rule published as a column by `26`/`27`. Re-running the rule is the only way
    a plate can know the column still means what the page says: the value is `custom_annotation` where one
    exists, else the mapper's sole named type, and NEVER the first token of a `;` cell (§9 — 5 of the 8
    multi-valued male-CNS cells settle away from their own first token).
    """
    import pandas as pd

    out = {}
    for column, cfg in VALIDATED.items():
        frame = pd.read_csv(be.PROJECT / cfg["file"], dtype=str, keep_default_na=False)
        if len(frame) != cfg["neurons"]:
            raise SystemExit(f"[28] {cfg['file']}: {len(frame)} rows, expected {cfg['neurons']}")
        tiers = frame.mapper_status.value_counts().to_dict()
        if tiers != cfg["tiers"]:
            raise SystemExit(f"[28] {cfg['file']}: tier census {tiers} != the published {cfg['tiers']} "
                             "— the table moved since 26/27 wrote it")
        per_type, rows_out, bad = {}, [], []
        for r in frame.to_dict("records"):
            want, basis = p16.settled_type(r["custom_annotation"], r["fafb_mapped_type"],
                                           r.get("match_annotation", ""))
            if want != r["settled_type"] or not want or want not in groups:
                bad.append((r["bodyId"], basis, want or "(blank)", r["settled_type"]))
                continue
            per_type.setdefault(want, []).append(r["bodyId"])
            rows_out.append({"volume": column, "bodyId": r["bodyId"], "settled_type": want,
                             "settled_basis": basis, "mapper_status": r["mapper_status"],
                             "instance": r["instance"], "fafb_mapped_type": r["fafb_mapped_type"],
                             "custom_annotation": r["custom_annotation"],
                             "match_annotation": r.get("match_annotation", "")})
        if bad:
            raise SystemExit(f"[28] {cfg['file']}: {len(bad)} row(s) disagree with 16.settled_type() "
                             f"or leave §0's 21 — {bad[:4]}")
        for bucket in per_type.values():
            bucket.sort(key=int)
        empty = sorted(set(groups) - set(per_type))
        if empty:
            raise SystemExit(f"[28] {column}: rows {empty} would plate with no neuron in them")
        out[column] = {
            "per_type": per_type,
            "counts": {t: len(per_type.get(t, [])) for t in groups},
            "rows": rows_out, "neurons": len(frame), "tiers": tiers,
            "basis_census": {b: sum(1 for r in rows_out if r["settled_basis"] == b)
                             for b in sorted({r["settled_basis"] for r in rows_out})}}
    return out


def plate_order(available):
    order_file = be.USER_DATA / "clock_plate_row_order.csv"
    wanted = [r["fafb_type"].strip() for r in csv.DictReader(
        order_file.read_text(encoding="utf-8").splitlines())]
    unknown = [t for t in wanted if t not in available]
    missing = [t for t in available if t not in wanted]
    if unknown or missing:
        raise SystemExit(f"[28] row-order file vs plated types: unknown={unknown} missing={missing}")
    return wanted


# ------------------------------------------------------------------ cells and panels

def crop_and_size(found, work, column, cell_px):
    """One column's shared minimal crop box, then the resample width page 1 used."""
    cut, bounds = p05.crop_column(found, work, column,
                                  threshold=p04.content_threshold(column))
    sized = {}
    for type_name, path in cut.items():
        with Image.open(path) as im:
            target = work / f"px_{column}_{type_name}.png"
            im.convert("RGB").resize((cell_px, max(1, round(im.height * cell_px / im.width))),
                                     Image.LANCZOS).save(target)
        sized[type_name] = target
    with Image.open(next(iter(sized.values()))) as probe:
        report = {"cells": len(sized), "unified_crop_bounds": bounds,
                  "cell_size_px": list(probe.size), "aspect": round(probe.width / probe.height, 3)}
    return cut, sized, report


def render_panel(per_type, rows, column, bounds, pop_root, args):
    """A volume's whole population as one profile, cropped with THIS plate column's box (07's route)."""
    view_w, view_h = (int(v) for v in args.viewport.lower().split("x"))
    row_min, row_max, col_min, col_max = bounds
    box = (max(col_min - p05.CROP_MARGIN, 0), max(row_min - p05.CROP_MARGIN, 0),
           min(col_max + p05.CROP_MARGIN, view_w * args.export_scale),
           min(row_max + p05.CROP_MARGIN, view_h * args.export_scale))
    whole, secs, drew = p21.render_overlay(per_type, rows, pop_root, args, column=column,
                                     basis=VALIDATED[column]["basis"], tag="[28]")
    with Image.open(whole) as im:
        want = [view_w * args.export_scale, view_h * args.export_scale]
        if list(im.size) != want:
            raise SystemExit(f"[28] {column} profile is {im.size}, expected {want}")
    out = pop_root / column / f"{column}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(whole) as im:
        im.convert("RGB").crop(box).save(out)
    return out, secs


# ------------------------------------------------------------------ the grid page

def grid_layout(boxes_by_row, label_mm, gap_h):
    """3 bases x 3 volumes, every panel at its plate's millimetres × GRID_SCALE.

    The scale is uniform across all nine, so the panels stay comparable with each other; the note says
    what one plate millimetre became here, because the plates above are at 1.0. The gutter and the
    captions are NOT scaled — at 1.6 the block is 34 + 1.6 × 82.6 = 166 mm of the 186 mm usable width.
    """
    gap_v = 3.0 * GRID_SCALE
    col_w = {c: max(boxes_by_row[r][c]["w_mm"] for r, _, _, _ in ROWS) * GRID_SCALE
             for c in p05.COLUMNS}
    row_h = {r: max(boxes_by_row[r][c]["h_mm"] for c in p05.COLUMNS) * GRID_SCALE
             for r, _, _, _ in ROWS}
    gap_h = gap_h * GRID_SCALE
    block_w = label_mm + sum(col_w.values()) + gap_h * (len(p05.COLUMNS) - 1)
    block_h = sum(row_h.values()) + CAPTION_H_MM * len(ROWS) + gap_v * (len(ROWS) - 1)
    margin_x = max(8.0, (p05.PAGE_W_MM - block_w) / 2)
    top = 24.0
    if block_w > p05.PAGE_W_MM - 2 * p05.MARGIN_X_MM:
        raise SystemExit(f"[28] the grid at {GRID_SCALE}x is {block_w:.1f} mm wide, over the "
                         f"{p05.PAGE_W_MM - 2 * p05.MARGIN_X_MM:.0f} mm the page allows")
    if top + block_h > p05.PAGE_H_MM - p05.BOTTOM_MM:
        raise SystemExit(f"[28] the grid needs {block_h:.1f} mm below the {top} mm header and the page "
                         f"stops at {p05.PAGE_H_MM - p05.BOTTOM_MM} mm — it would spill")
    slots, y = {}, top
    for row, _, _, _ in ROWS:
        x = margin_x + label_mm
        for column in p05.COLUMNS:
            b = boxes_by_row[row][column]
            slots[(row, column)] = {"x": x + (col_w[column] - b["w_mm"] * GRID_SCALE) / 2,
                                    "y": y + (row_h[row] - b["h_mm"] * GRID_SCALE) / 2,
                                    "w": b["w_mm"] * GRID_SCALE, "h": b["h_mm"] * GRID_SCALE,
                                    "cap_y": y + row_h[row] + 0.6}
            x += col_w[column] + gap_h
        y += row_h[row] + CAPTION_H_MM + gap_v
    return {"slots": slots, "col_w": col_w, "row_h": row_h, "block_w": block_w, "block_h": block_h,
            "margin_x": margin_x, "top": top, "label_mm": label_mm, "gap_h": gap_h, "gap_v": gap_v,
            "caption_h": CAPTION_H_MM, "scale": GRID_SCALE}


def compose_grid(prs, panels, captions, grid, note, counts_by_panel):
    from pptx.util import Mm, Pt
    from pptx.enum.text import PP_ALIGN
    from PIL import ImageDraw

    slide, existed = p08.own_slide(prs, GRID_TITLE, tag="[28]")
    head = slide.shapes.add_textbox(Mm(p05.MARGIN_X_MM), Mm(3), Mm(186), Mm(grid["top"] - 2)).text_frame
    head.text = GRID_TITLE
    head.paragraphs[0].font.size = Pt(14)
    head.paragraphs[0].font.bold = True
    para = head.add_paragraph()
    para.text = note
    para.font.size = Pt(8)

    px, font, _, font_name = 8, *p08.caption_font(11)
    canvas = Image.new("RGB", (int(p05.PAGE_W_MM * px), int(p05.PAGE_H_MM * px)), "white")
    draw = ImageDraw.Draw(canvas)
    draw.text((p05.MARGIN_X_MM * px, 4 * px), GRID_TITLE, fill="black", font=font)

    cursor = grid["margin_x"] + grid["label_mm"]
    for column in p05.COLUMNS:
        box = slide.shapes.add_textbox(Mm(cursor), Mm(grid["top"] - 6), Mm(grid["col_w"][column]),
                                       Mm(4)).text_frame
        box.text = p05.COLUMN_LABEL[column]
        box.paragraphs[0].font.size = Pt(7)
        box.paragraphs[0].alignment = PP_ALIGN.CENTER
        line = p05.COLUMN_LABEL[column]
        draw.text(((cursor + grid["col_w"][column] / 2) * px - draw.textlength(line, font=font) / 2,
                   (grid["top"] - 6) * px), line, fill="black", font=font)
        cursor += grid["col_w"][column] + grid["gap_h"]

    for index, (row, row_label, _, _) in enumerate(ROWS):
        y0 = grid["top"] + sum(grid["row_h"][r] + grid["caption_h"] + grid["gap_v"]
                               for r, _, _, _ in ROWS[:index])
        lab = slide.shapes.add_textbox(Mm(grid["margin_x"]), Mm(y0 + 1), Mm(grid["label_mm"] - 1),
                                       Mm(grid["row_h"][row])).text_frame
        first = row_label
        second = " / ".join(str(counts_by_panel[row][c]) for c in p05.COLUMNS)
        lab.text = first
        lab.paragraphs[0].font.size = Pt(7)
        lab.paragraphs[0].font.bold = True
        sub = lab.add_paragraph()
        sub.text = second
        sub.font.size = Pt(6)
        draw.text((grid["margin_x"] * px, (y0 + 1) * px), f"{first} {second}",
                  fill=(20, 20, 120), font=font)
        for column in p05.COLUMNS:
            s = grid["slots"][(row, column)]
            path = panels[(row, column)]
            slide.shapes.add_picture(str(path), Mm(s["x"]), Mm(s["y"]),
                                     width=Mm(s["w"]), height=Mm(s["h"]))
            cap = slide.shapes.add_textbox(Mm(s["x"]), Mm(s["cap_y"]), Mm(s["w"]),
                                           Mm(grid["caption_h"])).text_frame
            cap.text = captions[(row, column)]
            cap.paragraphs[0].font.size = Pt(6)
            cap.paragraphs[0].alignment = PP_ALIGN.CENTER
            with Image.open(path) as im:
                canvas.paste(im.convert("RGB").resize((int(s["w"] * px), int(s["h"] * px))),
                             (int(s["x"] * px), int(s["y"] * px)))
            line = captions[(row, column)]
            draw.text(((s["x"] + s["w"] / 2) * px - draw.textlength(line, font=font) / 2,
                       (s["cap_y"] + 0.5) * px), line, fill=(20, 20, 120), font=font)
    return slide, canvas, {"replaced_existing_page": existed, "caption_font": font_name}


# ------------------------------------------------------------------ reorder and previews

def slide_title(slide):
    return p08.page_title(slide)


def drop_pages(prs, titles):
    """Remove pages the grid now carries, addressed by title, and report what was already absent.

    The two single-basis overlay pages are subsumed by page 4's grid, but their PANEL files stay where
    they are: page 4 embeds them, so dropping the pages loses no content — the gate for that is page 4
    embedding its nine panels, which `main` checks after the save.

    The mechanics moved to `05.drop_pages` on 2026-10-09, because `52` needs the same removal to
    REPLACE its own pages and a slide-drop has one hazard worth owning in one file (append first, then
    drop, or python-pptx reuses a live partname). `05.first_lines` and `08.page_title` were measured
    equal on every page of both decks before this delegation, so the titles callers pass are read the
    same way they were.
    """
    return p05.drop_pages(prs, titles)


def reorder(prs, titles, optional=()):
    """Move whole <p:sldId> entries. Nothing is deleted and re-appended: that is how two pages once
    shared `slide4.xml` in this deck (08.own_slide's docstring), and the file still opened fine.

    `optional` titles may be absent (a page a later script has not added yet) and are the only
    titles allowed to exist in the deck without a place in `titles`."""
    id_list = prs.slides._sldIdLst
    elements = list(id_list)
    by_part = {str(s.part.partname): el for s, el in zip(prs.slides, elements)}
    part_by_title = {slide_title(s): str(s.part.partname) for s in prs.slides}
    missing = [t for t in titles if t not in part_by_title and t not in optional]
    if missing:
        raise SystemExit(f"[28] no page carries {missing} — the deck's titles and this script's order "
                         "disagree, so nothing is reordered")
    extra = [t for t in part_by_title if t not in titles]
    if extra:
        raise SystemExit(f"[28] pages {extra} are not in the requested order — refusing to drop them")
    for el in elements:
        id_list.remove(el)
    for title in titles:
        if title in part_by_title:
            id_list.append(by_part[part_by_title[title]])
    return {"order": [t for t in titles if t in part_by_title],
            "parts": [part_by_title[t] for t in titles if t in part_by_title]}


def preview_slide(slide, path):
    """A page as the deck holds it: pictures at their millimetres, the first two lines of each text
    box as text. The provenance paragraph is left out on purpose — the canvas exists to be looked at."""
    from PIL import ImageDraw

    px = 8
    canvas = Image.new("RGB", (int(p05.PAGE_W_MM * px), int(p05.PAGE_H_MM * px)), "white")
    draw = ImageDraw.Draw(canvas)
    font, _, _ = p08.caption_font(11)
    for shape in slide.shapes:
        if shape.left is None or shape.top is None:
            continue
        x, y = shape.left.mm * px, shape.top.mm * px
        if shape.shape_type == 13:
            with Image.open(io.BytesIO(shape.image.blob)) as im:
                w, h = max(1, int(shape.width.mm * px)), max(1, int(shape.height.mm * px))
                canvas.paste(im.convert("RGB").resize((w, h)), (int(x), int(y)))
        elif shape.has_text_frame:
            for k, line in enumerate([p.text for p in shape.text_frame.paragraphs
                                      if p.text.strip()][:2]):
                # The deck's text boxes wrap; the canvas does not. Draw what fits and say so, so a
                # cut-off provenance line in a preview is not read as a cut-off line on the page.
                limit = p05.PAGE_W_MM * px - x - 4
                marker = " ...(wraps in the deck)"
                # Reserve the marker's own width while trimming, or the line that says "I was cut"
                # is itself cut off — which is the defect this branch exists to avoid.
                while line and draw.textlength(line + marker, font=font) > limit:
                    line = line[:-1]
                if line and line != "".join(
                        [p.text for p in shape.text_frame.paragraphs if p.text.strip()][k:k + 1]):
                    line += marker
                draw.text((x, y + k * 12), line, fill=(20, 20, 120), font=font)
    canvas.save(path)
    return path


def picture_multiset(prs):
    """Each slide's picture digests, as a multiset of lists — keyed by CONTENT, not by part name.

    A reorder renumbers slide parts when the package is written: measured on this deck, the page that
    was `/ppt/slides/slide5.xml` in memory is `/ppt/slides/slide2.xml` on disk afterwards, so an
    invariant written against partnames fires on a perfectly correct deck and would have had me
    "restore from git" a deck that was right.
    """
    return sorted(tuple(blob_digest(x)
                        for x in s.shapes if x.shape_type == 13) for s in prs.slides)


def head_box(slide, title):
    """The page's title-and-note text box: the one whose FIRST paragraph is the title."""
    for shape in slide.shapes:
        if shape.has_text_frame and shape.text_frame.paragraphs:
            if shape.text_frame.paragraphs[0].text.strip() == title:
                return shape
    return None


def shorten_headers(prs, notes):
    """Rewrite the four front pages' headers so they fit the band above the images.

    Measured in a real render (LibreOffice → PDF): a 14 pt title in a `block_w`-wide box wraps to two
    lines, and python-pptx boxes do not clip, so the note beneath it drew straight through the first
    two rows of profiles and over the row gutters and column headers on pages 1-3, and over page 4's
    own column headers. The fix is a full-width box, a title that fits one line, and ONE note line;
    the provenance each page already carried is parsed forward rather than retyped here.
    """
    from pptx.util import Mm, Pt

    done = {}
    for title, build in notes.items():
        slide = next((s for s in prs.slides if slide_title(s) == title), None)
        if slide is None:
            raise SystemExit(f"[28] shorten_headers: no page carries {title!r}")
        box = head_box(slide, title)
        if box is None:
            raise SystemExit(f"[28] {title!r} has no title-and-note box to shorten")
        carried = " ".join(p.text for p in box.text_frame.paragraphs[1:])
        sha = re.search(r"DROCAT ([0-9a-f]{7})", carried)
        dirty = "dirty" if "dirty" in carried else "clean"
        box.left, box.top = Mm(p05.MARGIN_X_MM), Mm(HEADER_TOP_MM)
        box.width = Mm(p05.PAGE_W_MM - 2 * p05.MARGIN_X_MM)
        box.height = Mm(HEADER_H_MM)
        tf = box.text_frame
        tf.word_wrap = True
        for para in list(tf.paragraphs)[1:]:
            para._p.getparent().remove(para._p)
        tf.paragraphs[0].text = title
        tf.paragraphs[0].font.size = Pt(HEADER_TITLE_PT)
        tf.paragraphs[0].font.bold = True
        para = tf.add_paragraph()
        para.text = build(sha.group(1) if sha else "unknown", dirty)
        para.font.size = Pt(HEADER_NOTE_PT)
        # A python-pptx text box does not clip, and this band is 6.6 mm over an image row that starts
        # at 13 mm: the note may have TWO lines and no more. Measured here rather than left to a
        # LibreOffice render, which is how the last of these was found (AGENTS.md §7's register).
        width_mm = p05.PAGE_W_MM - 2 * p05.MARGIN_X_MM
        per_line = max(1, int(width_mm / (HEADER_NOTE_PT * 0.3527 * 0.5)))
        lines = -(-len(para.text) // per_line)
        title_per_line = max(1, int(width_mm / (HEADER_TITLE_PT * 0.3527 * 0.52)))
        info = {"note": para.text, "note_chars": len(para.text), "note_lines": lines,
                "note_chars_per_line": per_line,
                "carried_sha": sha.group(1) if sha else None, "column_labels_moved": 0}
        if lines > 2:
            raise SystemExit(f"[28] {title!r}'s note needs {lines} lines at {per_line} chars per "
                             f"line of {width_mm:.0f} mm — the third would draw on the panels: "
                             f"{para.text[:90]}…")
        if len(title) > title_per_line:
            raise SystemExit(f"[28] {title!r} is {len(title)} chars and wraps at "
                             f"{title_per_line}/line, which pushes the note onto the images")
        # The column headers sit in the same band on the PLATE pages (05/21 put them at top_band-5 =
        # 8 mm, height 4), and the note line lands on them — seen in the render. Nudge them to the
        # bottom of that band, still 1 mm clear of the first image row at 13 mm. The grid page's
        # headers belong just above its panels at 18 mm, so the test is "inside the plate band", not
        # "near the top of the page": a first version with `< 30 mm` dragged the grid's up into the
        # note and detached them from their panels.
        for shape in slide.shapes:
            if not shape.has_text_frame or shape.top is None:
                continue
            if shape.text_frame.text.strip() in set(p05.COLUMN_LABEL.values()):
                if COLUMN_LABEL_H_MM <= shape.top.mm < p05.PAGE_H_MM * 0.05:
                    shape.top = Mm(COLUMN_LABEL_TOP_MM)
                    shape.height = Mm(COLUMN_LABEL_H_MM)
                    info["column_labels_moved"] += 1
        done[title] = info
    return done


# ------------------------------------------------------------------ main

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stamp", default="validated1")
    ap.add_argument("--page1-stamp", default="full5",
                    help="the 04/05 stamp page 1 was built from; its render_params.json and "
                         "plate_cells folder supply page 3's FAFB crops and the palette chain")
    ap.add_argument("--claims-overlay-stamp", default="pop2",
                    help="07's population stamp behind the grid's claims row")
    ap.add_argument("--roster-overlay-stamp", default="banc213",
                    help="21's population stamp behind the grid's roster row")
    ap.add_argument("--neuron-alpha", type=float, default=p04.NEURON_ALPHA)
    ap.add_argument("--overlay-alpha", type=float, default=0.2)
    ap.add_argument("--viewport", default="1600x900")
    ap.add_argument("--export-scale", type=int, default=2)
    ap.add_argument("--cell-px", type=int, default=None)
    ap.add_argument("--allow-clipped", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-page", action="store_true", help="render and gate, do not touch the deck")
    ap.add_argument("--skip-render", action="store_true")
    ap.add_argument("--force-render", action="store_true")
    args = ap.parse_args()
    print(f"[28] stamp {args.stamp} · viewport {args.viewport} @ {args.export_scale} · plate alpha "
          f"{args.neuron_alpha} · overlay alpha {args.overlay_alpha}")
    be.use_drocat()

    groups = json.loads((be.PROCESSED / f"{be.PRODUCER}-clock_profile_groups.json")
                        .read_text(encoding="utf-8"))["groups"]
    basis = load_validated(groups)
    rows = plate_order(set(groups))
    counts = {"FAFB": {t: len(groups[t]["fafb_bodyIds"]) for t in rows},
              "MCNS": basis["MCNS"]["counts"], "BANC": basis["BANC"]["counts"]}
    claims = {c: {t: len(groups[t][p05.GROUP_KEY[c]]) for t in rows} for c in p05.COLUMNS}
    moved = [t for t in rows if counts["MCNS"][t] != claims["MCNS"][t]
             or counts["BANC"][t] != claims["BANC"][t]]
    print(f"[28] male-CNS {basis['MCNS']['neurons']} {basis['MCNS']['basis_census']} · BANC "
          f"{basis['BANC']['neurons']} {basis['BANC']['basis_census']} · FAFB 242 reused")
    print(f"[28] {len(moved)} of 21 rows differ from page 1's claim basis")
    for t in rows:
        print(f"     {t:16s} MCNS {claims['MCNS'][t]:3d} -> {counts['MCNS'][t]:3d}   "
              f"BANC {claims['BANC'][t]:3d} -> {counts['BANC'][t]:3d}")
    if args.dry_run:
        print("[28] --dry-run: gates passed, nothing written")
        return 0

    deck = be.FIGURES / f"{be.PRODUCER}-clock_profile_plate.pptx"
    if not deck.is_file():
        raise SystemExit(f"[28] {deck} missing — the chain is 05 → 07 → 08 → 13 → 21 → 28")
    full5_params = json.loads((be.RAW / "skeleton_profiles" / f"{be.PRODUCER}-{args.page1_stamp}"
                              / "render_params.json").read_text(encoding="utf-8"))
    palette_now = hashlib.sha1((be.USER_DATA / full5_params["palette_file"]).read_bytes()).hexdigest()
    if palette_now != full5_params.get("palette_sha1"):
        raise SystemExit("[28] the palette moved since page 1 rendered, so the three plates would not "
                         "share one colour key")
    plate_manifest_path = sorted(be.RECORDS.glob("*clock-profile-plate-*/plate_manifest.json"))[-1]
    plate = json.loads(plate_manifest_path.read_text(encoding="utf-8"))
    if plate.get("stamp") != args.page1_stamp:
        raise SystemExit(f"[28] newest plate manifest is stamp {plate.get('stamp')!r}, not "
                         f"{args.page1_stamp} — page 1's crops and boxes must come from the "
                         "deck's own page 1")
    src_cells = be.PROCESSED / f"{be.PRODUCER}-plate_cells_{args.page1_stamp}"
    cell_px = args.cell_px or plate["columns"]["MCNS"]["cell_size_px"][0]

    render_root = be.RAW / "skeleton_profiles" / f"{be.PRODUCER}-{args.stamp}"
    pop_root = be.RAW / "skeleton_profiles" / f"{be.PRODUCER}-population-{args.stamp}"
    work = be.PROCESSED / f"{be.PRODUCER}-plate_cells_{args.stamp}"
    work.mkdir(parents=True, exist_ok=True)
    run = {"stamp": args.stamp, "viewport": args.viewport, "export_scale": args.export_scale,
           "neuron_alpha": args.neuron_alpha, "overlay_alpha": args.overlay_alpha,
           "palette_sha1": palette_now, "plate_manifest_read": str(plate_manifest_path),
           "basis": {c: {k: basis[c][k] for k in ("neurons", "counts", "basis_census")}
                     for c in ("MCNS", "BANC")},
           "rows_moved_vs_page1": moved, "columns": {}, "renders": {}, "reused": {}}

    cells, cut_ref = {}, {}
    for column in ("MCNS", "BANC"):
        out_dir, secs, drew = p21.render_column(basis[column]["per_type"], rows, render_root,
                                                args,
                                          column=column, basis=VALIDATED[column]["basis"], tag="[28]")
        run["renders"][f"{column}_column"] = {"seconds": secs, "rendered_this_run": drew}
        found = {t: out_dir / f"{t}.png" for t in rows if (out_dir / f"{t}.png").is_file()}
        clipped = p05.check_clipped(list(found.values()),
                                    threshold=p04.content_threshold(column))
        if clipped and not args.allow_clipped:
            print(f"[28] {column}: {len(clipped)} cell(s) touch the frame edge, so the viewport cut "
                  f"them: {clipped[:6]}")
            return 2
        cut, sized, report = crop_and_size(found, work, column, cell_px)
        cells[column], cut_ref[column] = sized, cut
        report["neurons"] = basis[column]["neurons"]
        run["columns"][column] = report

    cells["FAFB"] = {}
    for type_name in rows:
        source = src_cells / f"px_FAFB_{type_name}.png"
        if not source.is_file():
            raise SystemExit(f"[28] page 1's FAFB crop {source} is missing")
        target = work / f"px_FAFB_{type_name}.png"
        shutil.copyfile(source, target)
        cells["FAFB"][type_name] = target
    with Image.open(cells["FAFB"][rows[0]]) as im:
        run["columns"]["FAFB"] = {"cells": len(rows),
                                  "unified_crop_bounds": plate["columns"]["FAFB"]["unified_crop_bounds"],
                                  "cell_size_px": list(im.size),
                                  "aspect": round(im.width / im.height, 3),
                                  "source": f"reused from type_mapper-plate_cells_{args.page1_stamp} "
                                            "(page 1's crops)"}
    run["reused"]["FAFB"] = {"n": len(rows), "dir": src_cells.name}

    collisions = [t for t in rows if len({digest(cells[c][t]) for c in p05.COLUMNS}) < 3]
    if collisions:
        raise SystemExit(f"[28] types with identical cells across columns: {collisions[:5]}")

    from pptx import Presentation
    prs = Presentation(str(deck))
    page1 = p21.column_boxes(next(s for s in prs.slides if slide_title(s) == PAGE1_TITLE), rows)
    p05.LABEL_MM_GLOBAL = page1["label_mm"]
    gap_v = round(page1["pitch_mm"] - page1["row_h_mm"], 3)
    aspects = {c: run["columns"][c]["aspect"] for c in p05.COLUMNS}
    F, col_h, row_h, col_w, block_w, per_slide = p05.plan_layout(
        aspects, len(rows), gap_v, page1["gap_h_mm"], True, page1["top_band_mm"])
    if per_slide < len(rows):
        raise SystemExit(f"[28] {len(rows)} rows do not fit at row {row_h:.2f} mm")
    layout = {"top_band_mm": page1["top_band_mm"], "row_h_mm": row_h, "gap_v_mm": gap_v,
              "gap_h_mm": page1["gap_h_mm"], "label_mm": page1["label_mm"],
              "margin_x_mm": max(8.0, (p05.PAGE_W_MM - block_w) / 2), "block_w_mm": block_w,
              "col_h_mm": col_h, "col_w_mm": col_w, "fafb_width_mm": F, "aspects": aspects}
    pairs = {"FAFB width (F) mm": (F, plate["fafb_width_mm"]),
             "row_h mm": (row_h, plate["row_h_mm"]),
             **{f"{c} w mm": (col_w[c], plate["column_widths_mm"][c]) for c in p05.COLUMNS},
             **{f"{c} h mm": (col_h[c], plate["column_heights_mm"][c]) for c in p05.COLUMNS}}
    worst = round(max(abs(a - b) for a, b in pairs.values()), 3)
    run["scale_vs_page1"] = {k: {"page_3": round(a, 3), "page_1": b} for k, (a, b) in pairs.items()}
    run["scale_max_delta_mm"] = worst
    run["rescaled"] = worst > SCALE_GATE_MM
    print(f"[28] page 3 layout: F {F:.2f} mm, row {row_h:.2f} mm, aspects {aspects} — "
          + (f"holds page 1's millimetres to {worst} mm" if worst <= SCALE_GATE_MM else
             f"RE-SCALED, {worst} mm off page 1: a column's crop box changed shape"))

    prov = be.provenance()
    dirty = " (dirty tree — working figure, not quotable)" if prov["drocat_dirty"] else ""
    note = (f"Same 21 rows, same column order and the same crop arithmetic as the two plates above it; "
            f"every neuron is placed and coloured by its `settled_type` — 16's rule, re-derived over all "
            f"{basis['MCNS']['neurons']} + {basis['BANC']['neurons']} rows here with 0 disagreements. "
            f"male-CNS = the 245-neuron route population (26): 204 claims + 15 pooled + 26 route-added, "
            f"the last settled to s-CPDN3 letters by 24's allocation. FAFB = §0's 242, page 1's pixels "
            f"unchanged. BANC = {basis['BANC']['neurons']} validated neurons (35): 16's roster minus "
            f"the removals 27 certified plus one verified addition, so "
            f"{basis['BANC']['tiers']['claimed']} claims + {basis['BANC']['tiers']['pooled']} pooled + "
            f"{basis['BANC']['tiers']['evidence_reached']} evidence-reached + "
            f"{basis['BANC']['tiers']['not_mapped']} not mapped + "
            f"{basis['BANC']['tiers']['verified_added']} verified-added. "
            f"* = the {len(moved)} rows that differ from page 1. Settled by a curated "
            f"assignment: male-CNS {basis['MCNS']['basis_census'].get('curated', 0)}, BANC "
            f"{basis['BANC']['basis_census'].get('curated', 0)}; by the mapper's sole named type: "
            f"{basis['MCNS']['basis_census'].get('mapper_unique', 0)} and "
            f"{basis['BANC']['basis_census'].get('mapper_unique', 0)}. Tube mode, brain mesh alpha "
            f"{p04.mesh_alpha_text(full5_params['mesh_alpha'])}, neuron alpha {args.neuron_alpha}. DROCAT "
            f"{prov['drocat_sha'][:7]}{dirty}, stamp {args.stamp}.")

    if args.no_page:
        record = be.new_record(f"{be.PRODUCER}-validated-plate-and-grid-{args.stamp}")
        finish(record, run, basis, note=note)
        print(f"[28] --no-page: record -> {record.name}")
        return 0

    slide3, preview3, meta3 = p21.compose_plate(prs, rows, cells, counts, layout, note,
                                                title=PLATE_TITLE, marked=moved, tag="[28]")

    boxes_by_row = {}
    for row, _, _, plate_title in ROWS:
        slide = slide3 if plate_title == PLATE_TITLE else next(
            s for s in prs.slides if slide_title(s) == plate_title)
        boxes_by_row[row] = p21.column_boxes(slide, rows)["boxes"]

    panels, captions = {}, {}
    for row, _, sources, _ in ROWS:
        for column in p05.COLUMNS:
            folder, which = sources[column]
            if row == "validated" and column in ("MCNS", "BANC"):
                continue  # rendered just below, cropped with this page's own box
            folder = folder.format(stamp=args.stamp, claims=args.claims_overlay_stamp,
                                   roster=args.roster_overlay_stamp)
            path = (be.RAW / "skeleton_profiles" / f"{be.PRODUCER}-{folder}"
                    / which / f"{column}.png")
            if not path.is_file():
                raise SystemExit(f"[28] grid panel {row}/{column}: {path} is missing")
            panels[(row, column)] = path
    for column in ("MCNS", "BANC"):
        path, secs = render_panel(basis[column]["per_type"], rows, column,
                                  run["columns"][column]["unified_crop_bounds"], pop_root, args)
        run["renders"][f"{column}_overlay"] = {"seconds": secs, "rendered_this_run": drew}
        reference = cut_ref[column][rows[0]]
        with Image.open(path) as a, Image.open(reference) as b:
            same_px = list(a.size) == list(b.size)
            delta = [abs(x - y) for x, y in zip(p07.outline_bbox(a), p07.outline_bbox(b))]
            clip = p05.check_clipped([path], threshold=p04.content_threshold(column))
        if not same_px or max(delta) > OUTLINE_GATE_PX or clip:
            raise SystemExit(f"[28] {column} panel: px {list(Image.open(path).size)} vs cell "
                             f"{list(Image.open(reference).size)}, outline delta {delta}, clip {clip} "
                             "— the grid would mix two framings")
        run["columns"][column]["panel"] = str(path.relative_to(be.PROJECT))
        run["columns"][column]["panel_px"] = list(Image.open(path).size)
        run["columns"][column]["panel_outline_delta_px"] = delta
        run["columns"][column]["panel_clipped"] = clip
        panels[("validated", column)] = path

    for (row, column), path in panels.items():
        expect = boxes_by_row[row][column]
        with Image.open(path) as im:
            got = im.width / im.height
        if abs(got - expect["w_mm"] / expect["h_mm"]) > 0.02:
            raise SystemExit(f"[28] panel {row}/{column} aspect {got:.3f} != its plate cell's "
                             f"{expect['w_mm'] / expect['h_mm']:.3f} — not the same framing")
    counts_by_panel, native_by_panel = panel_populations(groups, rows, basis)
    # A grid caption must equal what the plate page above it prints in its own gutters. This is the
    # check that the reused pop2/banc213 panels really are those pages' populations, not just files
    # with the right names.
    for row, _, _, plate_title in ROWS:
        slide = slide3 if plate_title == PLATE_TITLE else next(
            s for s in prs.slides if slide_title(s) == plate_title)
        printed = p21.label_counts(slide, set(rows))
        sums = {c: sum(printed[t].get(c, 0) for t in rows) for c in p05.COLUMNS}
        wrong = {c: (sums[c], counts_by_panel[row][c]) for c in p05.COLUMNS
                 if sums[c] != counts_by_panel[row][c]}
        if wrong:
            raise SystemExit(f"[28] grid row {row!r} disagrees with its own plate page: "
                             + ", ".join(f"{c} page says {a}, grid says {b}"
                                         for c, (a, b) in wrong.items()))
    for row, _, _, _ in ROWS:
        for column in p05.COLUMNS:
            captions[(row, column)] = (f"{counts_by_panel[row][column]} neurons / "
                                       f"{native_by_panel[row][column]} native types")

    grid = grid_layout(boxes_by_row, page1["label_mm"], page1["gap_h_mm"])
    sizes = ", ".join(f"{c} {boxes_by_row['claims'][c]['w_mm']:.2f} x "
                      f"{boxes_by_row['claims'][c]['h_mm']:.2f} mm" for c in p05.COLUMNS)
    grid_note = (f"Rows are the three bases, columns the three volumes, and every panel is drawn at "
                 f"the millimetres of the plate page that sets its row ({sizes} on the first row, the "
                 f"same boxes on the others) — so a panel compares with its own plate above it and "
                 f"with the other eight. Nothing is rescaled to fill the page. Colours key to the "
                 f"21 FAFB rows, which are what the 21 plate rows are; a caption's type count is "
                 f"instead the volume's OWN labels among the neurons it names "
                 f"({native_by_panel['annotation']['BANC']} for BANC's roster, "
                 f"{native_by_panel['annotation']['MCNS']} for male-CNS's, "
                 f"{native_by_panel['claims']['FAFB']} for FAFB, whose native names ARE the rows). "
                 f"Row 2 is each mapped volume's own `16` roster, so male-CNS and BANC are both "
                 f"re-drawn there and only FAFB's bytes carry over from row 1; the whole third row is "
                 f"the validated basis. DROCAT {prov['drocat_sha'][:7]}{dirty}, "
                 f"stamp {args.stamp}.")
    slide4, preview4, meta4 = compose_grid(prs, panels, captions, grid, grid_note,
                                           counts_by_panel)

    banc213_manifest = sorted(be.RECORDS.glob("*banc-213-pages-*/run_manifest.json"))[-1]
    banc213_basis = json.loads(banc213_manifest.read_text(encoding="utf-8"))["basis"]
    banc213_moved = len(banc213_basis["changed_rows"])
    notes = {
        PAGE1_TITLE: lambda sha, dirty: ("§0: 242 FAFB in 21 types · claimed targets 204 male-CNS / "
                                         f"198 BANC · tube, neuron α 0.6, mesh α "
                                         f"{p04.MESH_ALPHA} (BANC {p04.MESH_ALPHA_BANC}) · "
                                         f"DROCAT {sha} ({dirty})"),
        p21.PAGE5_TITLE: lambda sha, dirty: (
            f"Roster basis: BANC on its own annotation, 213 = 198 claims + 15 not claimed "
            f"(14/08/16), and male-CNS on the 219 `16` reaches = 204 claims + 15 pool-only · "
            f"* = the rows that differ from page 1 in either column · DROCAT {sha} ({dirty})"),
        PLATE_TITLE: lambda sha, dirty: (
            f"Validated: male-CNS 245 · FAFB 242 · BANC 198, placed and coloured by settled_type · "
            f"* = {len(moved)} rows differ from page 1 · DROCAT {sha} ({dirty})"),
        GRID_TITLE: lambda sha, dirty: (
            f"3 bases × 3 volumes at {GRID_SCALE}× the plates' millimetres (1 plate mm = "
            f"{GRID_SCALE} grid mm) · colours key to the 21 FAFB rows the plates are ordered by · "
            f"a caption's type count is each volume's OWN labels among the neurons it names "
            f"(FAFB {native_by_panel['claims']['FAFB']}, male-CNS "
            f"{native_by_panel['annotation']['MCNS']}, BANC "
            f"{native_by_panel['annotation']['BANC']}) · DROCAT {sha} ({dirty})"),
    }
    dropped = drop_pages(prs, DROP_TITLES)
    headers = shorten_headers(prs, notes)
    print(f"[28] dropped {len(dropped['dropped'])} overlay page(s) the grid subsumes "
          f"{[t[:34] for t in dropped['dropped']]}"
          + (f"; already absent: {[t[:34] for t in dropped['already_absent']]}"
             if dropped["already_absent"] else ""))
    for title, info in headers.items():
        print(f"[28] header {title[:34]!r}: {info['note_chars']} chars in {info['note_lines']} "
              f"line(s) of {info['note_chars_per_line']}, sha {info['carried_sha']}")

    before = picture_multiset(prs)
    structure = p08.check_deck(prs, tag="[28]")
    # `38`'s symmetry page may or may not exist yet (38 runs last); when present it sits after
    # the grid, and reorder treats it as the order's one optional title
    spec38 = importlib.util.spec_from_file_location(
        "p38_for28", Path(__file__).resolve().parent / "38_symmetry_counts_and_swarm.py")
    p38 = importlib.util.module_from_spec(spec38)
    sys.modules["p38_for28"] = p38
    spec38.loader.exec_module(p38)
    order = list(DECK_ORDER)
    order.insert(order.index(GRID_TITLE) + 1, p38.SWARM_TITLE)
    # `38`'s page is optional by design; the two tier titles are optional ON A FRESH DECK — a
    # from-scratch rebuild (05 → … → 28) cannot carry pages `30` has not appended yet, and the
    # final order still lands because `30` appends at the end and `38` inserts after the grid.
    # A deck that HAS the tier pages keeps them in `order`'s positions (they are in `titles`
    # either way); only their ABSENCE is tolerated, never an unordered presence.
    plan = reorder(prs, order, optional=(p38.SWARM_TITLE, p30.TITLES["BANC"], p30.TITLES["MCNS"]))
    prs.save(str(deck))

    after_prs = Presentation(str(deck))
    after = picture_multiset(after_prs)
    if after != before:
        lost = [lst for lst in before if before.count(lst) != after.count(lst)]
        raise SystemExit(f"[28] the save or reorder changed what the pages hold ({[len(x) for x in lost]}"
                         " pictures on the affected pages) — restore figures/ with git before retrying")
    titles_now = [slide_title(s) for s in after_prs.slides]
    if titles_now != [t for t in order if t in set(titles_now)]:
        raise SystemExit(f"[28] the deck reads {titles_now}, not the requested order")
    per_page = [len([x for x in s.shapes if x.shape_type == 13]) for s in after_prs.slides]
    if per_page[2] != 63 or per_page[3] != 9:
        raise SystemExit(f"[28] page 3 holds {per_page[2]} pictures (want 63) or page 4 holds "
                         f"{per_page[3]} (want 9)")
    page3 = {blob_digest(x) for x in after_prs.slides[2].shapes if x.shape_type == 13}
    if page3 != {digest(cells[c][t]) for c in p05.COLUMNS for t in rows}:
        raise SystemExit("[28] page 3 does not embed the 63 cells it was built from")
    page4 = {blob_digest(x) for x in after_prs.slides[3].shapes if x.shape_type == 13}
    if page4 != {digest(p) for p in panels.values()}:
        raise SystemExit("[28] page 4 does not embed the nine panels it was built from")
    overflow = p05.check_geometry(deck)

    previews = []
    for index, slide in enumerate(after_prs.slides, start=1):
        target = p05.preview_file(deck, index)
        preview_slide(slide, target)
        previews.append(target.name)
    pruned = p05.prune_previews(deck, len(after_prs.slides))
    post = p08.check_deck(after_prs, tag="[28]")
    print(f"[28] {deck.name}: {len(after_prs.slides)} pages, pictures/page {per_page}, "
          f"overflow {len(overflow)}, previews {previews}" + (f", pruned {pruned}" if pruned else ""))

    run.update({"deck": str(deck.relative_to(be.PROJECT)), "deck_pages": len(after_prs.slides),
                "deck_order": titles_now, "pictures_per_page": per_page,
                "deck_structure": structure, "deck_structure_after": post,
                "dropped_pages": dropped, "headers": headers,
                "grid_scale": GRID_SCALE,
                "reorder": plan, "previews": previews,
                "pruned_previews": pruned, "overflowing_shapes": overflow,
                "grid": {k: ({f"{a}|{b}": [round(z, 2) for z in (c["x"], c["y"], c["w"], c["h"])]
                              for (a, b), c in v.items()} if k == "slots" else
                          {kk: round(vv, 2) for kk, vv in v.items()} if isinstance(v, dict) else v)
                         for k, v in grid.items()},
                "panels": {f"{r}|{c}": str(pth.relative_to(be.PROJECT))
                           for (r, c), pth in panels.items()},
                "counts": {c: sum(counts[c].values()) for c in p05.COLUMNS},
                "grid_neurons": counts_by_panel, "grid_native_types": native_by_panel,
                "compose": {"plate": meta3, "grid": meta4}, "note": note, "grid_note": grid_note})
    record = be.new_record(f"{be.PRODUCER}-validated-plate-and-grid-{args.stamp}")
    # A second run of one stamp on one day lands in the SAME folder (`new_record` is date + topic),
    # which §5 allows -- "a follow-up run updates the same folder" -- but only if the folder says so.
    # Witness the bytes being replaced rather than letting the file imply it never happened.
    prior = record / "record.md"
    if prior.is_file():
        run["same_folder_previous_run"] = {
            "record_md_sha256_before": hashlib.sha256(prior.read_bytes()).hexdigest()[:16],
            "written_at": time.strftime("%Y-%m-%dT%H:%M:%S",
                                        time.localtime(prior.stat().st_mtime)),
            "note": "AGENTS.md §5 lets a follow-up run update this folder; record.md now describes "
                    "the deck as it stands after the later run, and the digest above proves the "
                    "earlier text existed and was replaced rather than lost without a trace"}
    finish(record, run, basis, note=note, plate_manifest={
        "stamp": args.stamp, "rows": rows, "columns": run["columns"], "note": note, "slides": 1,
        "rows_per_slide": len(rows), "fafb_width_mm": round(F, 2), "row_h_mm": round(row_h, 2),
        "column_heights_mm": {c: round(col_h[c], 2) for c in p05.COLUMNS},
        "column_widths_mm": {c: round(col_w[c], 2) for c in p05.COLUMNS},
        "block_width_mm": round(block_w, 1), "gap_v_mm": gap_v,
        "top_band_mm": round(layout["top_band_mm"], 2), "label_mm": layout["label_mm"],
        "margin_x_mm": round(layout["margin_x_mm"], 2), "page_mm": [p05.PAGE_W_MM, p05.PAGE_H_MM],
        "shapes_overflowing_page": overflow, "scale_max_delta_mm": worst,
        "deck_page_after_order": titles_now.index(PLATE_TITLE) + 1,
        "basis": "validated: male-CNS 245 (26) / FAFB 242 (§0) / BANC 198 verified (27+35), by settled_type"})
    print(f"[28] record -> {record.name}")
    return 2 if overflow else 0


def finish(record, run, basis, note, plate_manifest=None):
    columns = ["volume", "bodyId", "settled_type", "settled_basis", "mapper_status", "instance",
               "fafb_mapped_type", "custom_annotation"]
    with (record / "validated_rows.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        for column in ("MCNS", "BANC"):
            for row in sorted(basis[column]["rows"],
                              key=lambda r: (r["settled_type"], int(r["bodyId"]))):
                writer.writerow({k: row[k] for k in columns})
    if plate_manifest:
        (record / "plate_manifest.json").write_text(json.dumps(plate_manifest, indent=2) + "\n",
                                                    encoding="utf-8")
    (record / "run_manifest.json").write_text(json.dumps(run, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)


if __name__ == "__main__":
    raise SystemExit(main())
