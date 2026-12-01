#!/usr/bin/env python
"""221 — the bilateral upstream groups as an A4 portrait deck.

Question
    Lay `219`'s groups on pages the article can use: one overview
    page of the group populations — each row naming the types it plots —
    one page of per-type rows per group, and the counts behind every cell.
    Every one of those pages ships twice: once cropped to the cell's ink,
    once to the full mesh.

Inputs
    data/clock-upstream-2hop/bilateral/groups/tables/24_upstream_type_groups.csv
    data/clock-upstream-2hop/bilateral/groups/scenes/profiles_<VOL>.json
    records/2026-10-09_type_mapper-cropping-midline-test/midline_measurement.json
    analysis/50_cropping_test.py + 52_crop_scheme_gallery.py (the crop rules)

Outputs
    figures/type_mapper-clock-upstream-groups.pptx
    figures/type_mapper-clock-upstream-groups/<page>.png   (one preview each)
    data/clock-upstream-2hop/bilateral/groups/
      tables/27_group_deck_crops.csv, tables/28_group_deck_counts.csv
      deck_manifest.json, README section
    records/<date>_type_mapper-clock-upstream-group-deck/

Rule
    The geometry is the DN3 sheet's: A4 portrait (210x297 mm), volumes as
    columns, rows aspect-fitted to the page, one shared layout function for
    the deck and its preview. Two crop schemes, in `27`'s `scheme` column:

    * **skeleton** (pages 1-4) — the cell's own ink box mirrored about the
      midline of THIS image and padded by 2 % of the source image (`50`'s
      `skeleton` scheme), so left and right hemispheres are comparable down a
      row. The ink is NOT only the strong skeleton: `MCNS/AN05B101`'s bottom
      arbor reached row 1111 while the `dev > 90` skeleton box stopped at
      1073, so the crop cut its faint terminal twigs — the fix unions the
      skeleton with the pixels that are `EXCESS_MIN` darker than the per-pixel
      MEDIAN of that volume and view's own type profiles (a fixed threshold
      cannot work, because the mesh itself is textured). `27` carries both
      boxes, so every page states what the excess term recovered.
    * **mesh** (the trailing copy of the same pages) — the template
      silhouette (`50`'s 3..90 off-white mask, i.e. the mesh itself) plus the
      same 2 % pad, so the whole brain and nerve cord are inside the panel
      with a margin instead of flush with its edge. **Not** `content_bbox`,
      whose luminance threshold drops the pale blue/green mesh edge and cut
      41-164 px off the silhouette in the 2026-11-08 deck. The box is unioned
      with the cell's ink, so nothing a cell reaches can be outside the frame;
      the cost is that a single type occupies a much smaller part of its panel.

    male-CNS and BANC render with the nerve cord (`220`'s `vnc_mesh`), so their
    upstream arbors have an outline below the brain; there the axis is the
    image's own mirror fit, because `50`'s volume constant was measured on a
    brain-only silhouette.
    The bottom and left panels use that own fit too — a side view has no front
    midline to inherit.
    Line mode is never used, the viewport is never 900x900, and a cell whose
    ink touches the render frame is reported: a crop cannot recover what the
    render cut. Lengths stay floats until python-pptx converts them.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Mm, Pt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()


def load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, be.ANALYSIS / file)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


M50 = load("crop50_for221", "50_cropping_test.py")
M52 = load("crop52_for221", "52_crop_scheme_gallery.py")
M08 = load("plate08_for221", "08_banc_clock_sets_vs_mapped.py")

ROOT = be.PROJECT / "data" / "clock-upstream-2hop" / "bilateral"
OUT = ROOT / "groups"
SCENES = OUT / "scenes"
SEL500 = ROOT / "selection_500"
SCENES500 = SEL500 / "scenes"
TABLES500 = SEL500 / "tables"
SEL300 = ROOT / "selection_300"
SCENES300 = SEL300 / "scenes"
TABLES300 = SEL300 / "tables"
TABLES = OUT / "tables"
PAGE500 = ["front", "bottom"]
#: the 12-type deck's hub groups, in the user's order. A type that reaches
#: two hubs joins the first group it matches (SMP523: DN1pA before s-CPDN3d1).
GROUPS500 = [
    ("DN1pA", "DN1pA upstream", "DN1pA", {"DN1pA"}),
    ("s-CPDN3d1", "s-CPDN3d1 upstream", "s-CPDN3d1", {"s-CPDN3d1"}),
    ("5th-LNv+LNd_CRY+_ITP++l-LNv",
     "5th-LNv + LNd_CRY+_ITP+ + l-LNv upstream",
     "5th-LNv + LNd_CRY+_ITP+ + l-LNv",
     {"5th-LNv", "LNd_CRY+_ITP+", "l-LNv"}),
    ("other", "Other clock upstream", "Other clock", set()),
]
DECK = be.PROJECT / "figures" / "type_mapper-clock-upstream-groups.pptx"
PREVIEW = be.PROJECT / "figures" / "type_mapper-clock-upstream-groups"
MEASUREMENT = (be.PROJECT / "records/2026-10-09_type_mapper-cropping-midline-test"
               / "midline_measurement.json")
VOLUMES = {"MCNS": "male-CNS (v1.0)", "FAFB": "FAFB (v783)",
           "BANC": "BANC (v888)"}
#: group order and page titles come from `219` definition table, so a new
#: hub group in `23` reaches the deck without an edit here
_def = pd.read_csv(ROOT / "groups" / "tables" / "23_group_definition.csv")
GROUP_ORDER = list(_def.group)
GROUP_TITLE = dict(zip(_def.group, _def.group_label))
if GROUP_ORDER[-1] != "others":
    raise SystemExit(f"[221 GATE FAIL] `23` group order is {GROUP_ORDER}; "
                     "the per-type pages assume `others` last")
BASE_COL_W = {"MCNS": 38.0, "FAFB": 42.0, "BANC": 50.0}
LABEL_W, GAP_H, ROW_GAP = 34.0, 2.0, 0.3
TOP_Y, BOTTOM_Y = 24.0, 10.0
ROWS_PER_PAGE = 16   # two rows (front, bottom) per type -> 8 types
MIN_CROP_PX = 60
EDGES_TOUCH_TOLERANCE = 3
PAD_FRACTION = 0.02


def log(*a):
    print(*a, flush=True)


def fail(msg: str):
    raise SystemExit(f"[221 GATE FAIL] {msg}")


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def ascii_label(text: str) -> str:
    return "".join(M08.ASCII_SUBSTITUTE.get(c, c) for c in text)


def volume_frame(mv: dict) -> dict:
    return {
        "template_bbox": mv["template_bbox"],
        "midline": mv["midline_px_in_render"],
        "pop_frac": mv["crop_schemes"]["population"]["as_fraction_of_template"],
        "block_frac": {M50.BLOCK_SCHEMES[g]:
                       mv["block_groups"][g]["as_fraction_of_template"]
                       for g in ("wide", "dorsal")},
    }


#: a cell's own ink is this much darker than what every cell of the volume
#: shows at the same pixel — the mesh is textured, so a fixed threshold
#: cannot separate a faint terminal twig from the template, but the
#: cell-specific EXCESS over the per-pixel median can (measured stable for
#: margins 8-20 on the MCNS front and bottom sets)
EXCESS_MIN = 12


def median_template(paths: list) -> np.ndarray:
    """Per-pixel median deviation-from-white across one volume and view."""
    stack = []
    for p in paths:
        im = Image.open(p).convert("RGB")
        a = np.asarray(im).astype(int)
        bg = np.array(im.getpixel((1, 1)), dtype=int)
        stack.append(np.abs(a - bg).max(2))
    return np.median(np.stack(stack), axis=0)


def skeleton_box(path: Path, frame: dict, view: str = "front",
                 vnc: bool = False, template: np.ndarray = None,
                 scheme: str = "skeleton"):
    """The skeleton's own box, mirrored about the midline of THIS image.

    Which axis counts as the midline depends on what the render shows:

    * **front, brain-only template** — the volume's fitted midline projected
      onto this image through its mesh silhouette, the lane's standing rule,
      gated against the image's own mirror fit (`50`'s 6 px noise floor).
    * **front, brain + VNC silhouette** (male-CNS, BANC) — the image's own
      mirror fit. `50`'s volume constant was measured on brain-only
      silhouettes, and the cord changes exactly the silhouette the constant
      is projected onto, so carrying it over would be a stale number, not a
      cross-check.
    * **bottom / left** — the image's own mirror fit, because the brain's
      middle line is the mirror axis of the FRONT projection only; a side or
      ventral view has no front midline to inherit.

    Where the projected axis is used and the two disagree past the noise
    floor, the cell is framed by all of its ink instead and the manifest says
    so — a page of mirrored arbors must not quietly contain one that is not.
    """
    im, dev, mesh, skel = M50.ink_masks(path)
    got = M52.frames_of(im, dev, mesh, skel, frame, "block-wide")
    if scheme == "mesh":
        # The full template silhouette, not `got["boxes"]["mesh"]`: that box is
        # `05.content_bbox`, which thresholds a LUMINANCE difference and so
        # drops the pale blue/green mesh edge (it cut 41-164 px off the mesh
        # here). The template mask is the 3..90 off-white band — exactly the
        # mesh, since a neuron is >90 — and the 2 % pad keeps the silhouette
        # inside the panel instead of flush with its edge. The cell's own ink
        # is unioned in so the one promise of this scheme still holds.
        core = M50.bbox(skel)
        mb = M50.bbox(mesh)
        if mb is None and core is None:
            fail(f"{path.name}: the mesh scheme found neither mesh nor ink")
        x0 = [v for v in (mb and mb[0], core and core[0]) if v is not None]
        y0 = [v for v in (mb and mb[1], core and core[1]) if v is not None]
        x1 = [v for v in (mb and mb[2], core and core[2]) if v is not None]
        y1 = [v for v in (mb and mb[3], core and core[3]) if v is not None]
        padx = int(round(PAD_FRACTION * im.width))
        pady = int(round(PAD_FRACTION * im.height))
        box = [max(0, min(x0) - padx), max(0, min(y0) - pady),
               min(im.width - 1, max(x1) + padx),
               min(im.height - 1, max(y1) + pady)]
        fit = M50.mirror_axis(mesh)
        return (box, got["midline"]["drift_px"], [],
                list(core) if core else box, False,
                "mesh silhouette + 2% pad", fit, box)
    core_strong = M50.bbox(skel)
    core = core_strong
    if template is not None:
        # faint cell-specific ink the dev>DEV_CUT cut misses: the union keeps
        # the old measure authoritative wherever the two disagree
        ink = skel | ((dev > template + EXCESS_MIN) & (dev >= M50.DEV_MIN))
        wide = M50.bbox(ink)
        if wide:
            core = (min(core_strong[0], wide[0]), min(core_strong[1], wide[1]),
                    max(core_strong[2], wide[2]), max(core_strong[3], wide[3]))
    fit = M50.mirror_axis(mesh)
    own = fit["axis_px"]
    projected = got["midline"]["projected"]
    drift = got["midline"]["drift_px"]
    padx = int(round(PAD_FRACTION * im.width))
    pady = int(round(PAD_FRACTION * im.height))
    touches = [name for name, hit in (
        ("left", core[0] <= EDGES_TOUCH_TOLERANCE),
        ("right", core[2] >= im.width - 1 - EDGES_TOUCH_TOLERANCE),
        ("top", core[1] <= EDGES_TOUCH_TOLERANCE),
        ("bottom", core[3] >= im.height - 1 - EDGES_TOUCH_TOLERANCE)) if hit]
    if view != "front":
        axis, basis, cross = own, f"own mirror fit ({view} view)", False
    elif vnc:
        axis, basis, cross = own, "own mirror fit (brain + VNC)", False
    else:
        axis, basis, cross = projected, "projected volume midline", True
    if cross and drift > M50.NOISE_PX:
        return ([int(x) for x in got["boxes"]["mesh"]], drift, touches,
                list(core), False, basis, fit, list(core))

    def mirrored(c):
        return [max(0, int(round(axis - max(axis - c[0], c[2] - axis))) - padx),
                max(0, c[1] - pady),
                min(im.width - 1,
                    int(round(axis + max(axis - c[0], c[2] - axis))) + padx),
                min(im.height - 1, c[3] + pady)]

    box = mirrored(core)
    #: what the old measure — skeleton ink only, no median-excess term — gave,
    #: so the table records how much fainter terminal ink the fix recovered
    box_strong = mirrored(core_strong) if core != core_strong else box
    if not (box[0] <= core[0] and box[2] >= core[2]
            and box[1] <= core[1] and box[3] >= core[3]):
        fail(f"mirrored box {box} does not hold {core} in {path.name}")
    return box, drift, touches, list(core), True, basis, fit, box_strong


#: the label column's text is measured against the real face, because a
#: python-pptx text box does not clip and a too-long type list would draw
#: straight through the row below
FONT_PATH = "/System/Library/Fonts/Supplemental/Arial.ttf"
FONT_BOLD_PATH = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
PT_TO_PX = 96.0 / 72.0
MM_TO_PX = 96.0 / 25.4
LINE_SPACING = 1.22


def wrap_text(text: str, size_pt: float, width_mm: float,
              bold: bool = False) -> list:
    """The lines `text` occupies in a `width_mm` column at `size_pt`."""
    if not text:
        return []
    font = ImageFont.truetype(FONT_BOLD_PATH if bold else FONT_PATH,
                               max(6, int(round(size_pt * PT_TO_PX))))
    limit = width_mm * MM_TO_PX
    lines, cur = [], 0.0
    space = font.getlength(" ")
    line = ""
    for word in str(text).split(" "):
        w = font.getlength(word)
        if cur and cur + space + w > limit:
            lines.append(line)
            line, cur = word, w
        else:
            cur = w if not cur else cur + space + w
            line = word if not line else line + " " + word
    if line:
        lines.append(line)
    return lines


def wrapped_lines(text: str, size_pt: float, width_mm: float,
                  bold: bool = False) -> int:
    """How many lines `text` occupies in a `width_mm` column at `size_pt`."""
    return len(wrap_text(text, size_pt, width_mm, bold))


def label_block_mm(spec: dict, layout: dict) -> float:
    """Height the label box actually draws, in mm."""
    parts = [(spec.get("label", ""), 7.5, True), (spec.get("note", ""), 5.5,
                                                        False),
             (spec.get("types", ""), 5.0, False)]
    return sum(wrapped_lines(text, pt, layout["label_w"], bold)
               * pt * LINE_SPACING * 25.4 / 72.0 for text, pt, bold in parts)


#: the page header is a 194 mm-wide box that does not clip either: the title
#: and subtitle wrap, and the block must stop above the volume column titles
#: at 15 mm
HEAD_X, HEAD_Y, HEAD_W = 8.0, 3.0, 194.0
HEAD_ROOM = 12.0
HEAD_PT = {"title": 13.0, "subtitle": 7.0}


def head_lines(title: str, subtitle: str) -> list:
    """The lines the page header actually draws, as `(text, pt, bold)`."""
    out = []
    for text, key, bold in ((title, "title", True), (subtitle, "subtitle",
                                                             False)):
        pt = HEAD_PT[key]
        for ln in wrap_text(text, pt, HEAD_W, bold):
            out.append((ln, pt))
    return out


def head_block_mm(lines) -> float:
    return sum(pt * LINE_SPACING * 25.4 / 72.0 for _, pt in lines)


def gate_head_fit(title: str, subtitle: str, label: str):
    """Refuse a page whose header block runs into the panels below it."""
    lines = head_lines(title, subtitle)
    need = head_block_mm(lines)
    if need > HEAD_ROOM + 0.05:
        fail(f"{label}: header block {need:.1f} mm overruns the "
             f"{HEAD_ROOM:.0f} mm above the column titles "
             f"({len(lines)} lines) — {title!r}")
    return lines


def gate_label_fit(rows, layout, label):
    """Refuse a page whose label block outgrows the box it is drawn in."""
    bad = []
    for i, spec in enumerate(rows):
        need = label_block_mm(spec, layout)
        room = layout["row_h"][i] / 2 + 3.4 if spec.get("types") else 7.2
        if need > room + 0.05:
            bad.append(f"row {i + 1} ({spec.get('label') or spec.get('note')})"
                       f" needs {need:.1f} mm, box holds {room:.1f}")
    if bad:
        fail(f"{label}: label text overflows its box — " + "; ".join(bad[:4]))
    return max(label_block_mm(s, layout) for s in rows)


def variable_layout(rows: list) -> dict:
    """Row height follows the tallest image in that row, scaled to the page.

    `rows` are row specs: `{"label", "note", "types", "crops": {vol: Path}}`.
    """
    natural = []
    for spec in rows:
        aspects = {}
        for vol, path in spec["crops"].items():
            with Image.open(path) as im:
                aspects[vol] = im.width / im.height
        natural.append(max([BASE_COL_W[v] / aspects[v] for v in aspects]
                           or [1.0]))
    avail = 297.0 - TOP_Y - BOTTOM_Y - (len(rows) - 1) * ROW_GAP
    scale_h = avail / sum(natural)
    scale_w = (194.0 - LABEL_W - 2 * GAP_H) / sum(BASE_COL_W.values())
    scale = min(scale_h, scale_w)
    col_w = {v: BASE_COL_W[v] * scale for v in VOLUMES}
    row_h = [h * scale for h in natural]
    row_y, y = [], TOP_Y
    for h in row_h:
        row_y.append(y)
        y += h + ROW_GAP
    block_w = LABEL_W + sum(col_w.values()) + 2 * GAP_H
    x0 = (210.0 - block_w) / 2
    xcol = {"MCNS": x0 + LABEL_W,
            "FAFB": x0 + LABEL_W + col_w["MCNS"] + GAP_H,
            "BANC": x0 + LABEL_W + col_w["MCNS"] + col_w["FAFB"] + 2 * GAP_H}
    return {"x0": x0, "xcol": xcol, "col_w": col_w, "label_w": LABEL_W,
            "row_h": row_h, "row_y": row_y, "scale": scale}


def key_origin(layout, rows) -> float:
    """The y where a coloured type key sits: just below the last panel row."""
    y = max(layout["row_y"][i] + layout["row_h"][i]
            for i in range(len(rows))) + 4.0
    if y + 8.0 > 287.0:
        fail(f"type key would need {y + 8.0:.1f} mm; the page ends at 287")
    return y


def name_segments(names_hues, prefix: str = ""):
    """`(text, hex)` runs: every type name in its own hue, separators grey."""
    segs = [(prefix, "#333333")] if prefix else []
    for i, (name, hexv) in enumerate(names_hues):
        segs.append((name, hexv))
        if i < len(names_hues) - 1:
            segs.append((", ", "#333333"))
    return segs


def add_runs(paragraph, segments, pt: float, bold: bool = False):
    for text, hexv in segments:
        run = paragraph.add_run()
        run.text = text
        run.font.size = Pt(pt)
        run.font.bold = bold
        run.font.color.rgb = RGBColor.from_string(hexv.lstrip("#").upper())


def draw_segments(draw, xy, segments, font, px, pt, max_w_mm=None):
    """PIL twin of `add_runs`, wrapped exactly like `wrap_text` on the text."""
    plain = "".join(t for t, _ in segments)
    colours = [c for t, c in segments for _ in t]
    x, y = xy
    if max_w_mm:
        lines = wrap_text(plain, pt, max_w_mm)
    else:
        lines = [plain]
    pos = 0
    for ln in lines:
        i, x = 0, x
        while i < len(ln):
            j = i
            while j < len(ln) and colours[pos + j] == colours[pos + i]:
                j += 1
            chunk = ln[i:j]
            draw.text((x * px, y * px), chunk, fill=colours[pos + i], font=font)
            x += draw.textlength(chunk, font=font) / px
            i = j
        pos += len(ln) + 1  # the wrap drops one space between lines
        y += 2.2


def image_page(prs, title: str, subtitle: str, rows: list,
               footnote: str = "", key_types=None):
    """One A4 portrait page of row specs.

    A row spec is `{"label", "note", "crops": {vol: Path},
    "cells": {vol: str}}` — the note carries the view, so a type that is
    drawn front and bottom is two rows with the same label.
    """
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    lines = gate_head_fit(title, subtitle, "page header")
    head = slide.shapes.add_textbox(Mm(HEAD_X), Mm(HEAD_Y), Mm(HEAD_W),
                                    Mm(head_block_mm(lines))).text_frame
    head.word_wrap = True
    head.text = title
    head.paragraphs[0].font.size = Pt(HEAD_PT["title"])
    head.paragraphs[0].font.bold = True
    sub = head.add_paragraph()
    sub.text = subtitle
    sub.font.size = Pt(HEAD_PT["subtitle"])
    layout = variable_layout(rows)
    for vol in VOLUMES:
        box = slide.shapes.add_textbox(Mm(layout["xcol"][vol]), Mm(15),
                                       Mm(layout["col_w"][vol]), Mm(6)).text_frame
        box.text = VOLUMES[vol]
        box.paragraphs[0].font.size = Pt(6.5)
        box.paragraphs[0].alignment = PP_ALIGN.CENTER
    for i, spec in enumerate(rows):
        y, row_h = layout["row_y"][i], layout["row_h"][i]
        # a row that names its types needs the box to run to the row's bottom,
        # because a python-pptx text box does not clip: gate_label_fit below
        # measures what the block actually draws and refuses an overflow
        box_h = (row_h / 2 + 3.4 if spec.get("types") else 7.2)
        lab = slide.shapes.add_textbox(
            Mm(layout["x0"]), Mm(y + row_h / 2 - 3.4),
            Mm(layout["label_w"]), Mm(box_h)).text_frame
        lab.word_wrap = True
        lab.text = spec["label"]
        lab.paragraphs[0].font.size = Pt(7.5)
        lab.paragraphs[0].font.bold = True
        note = lab.add_paragraph()
        note.text = spec["note"]
        note.font.size = Pt(5.5)
        if spec.get("types"):
            tp = lab.add_paragraph()
            if spec.get("type_hues"):
                segs = name_segments(spec["type_hues"])
                if "".join(t for t, _ in segs) != spec["types"]:
                    fail(f"{spec['label']}: coloured names do not spell the "
                         f"label's type list")
                add_runs(tp, segs, 5.0)
            else:
                tp.text = spec["types"]
                tp.font.size = Pt(5)
                tp.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
        for vol, path in spec["crops"].items():
            with Image.open(path) as im:
                aspect = im.width / im.height
            w = layout["col_w"][vol]
            h = w / aspect
            top = y + (row_h - h) / 2
            slide.shapes.add_picture(str(path), Mm(layout["xcol"][vol]),
                                     Mm(top), width=Mm(w), height=Mm(h))
            box = slide.shapes.add_textbox(
                Mm(layout["xcol"][vol] + 0.15), Mm(top + 0.1),
                Mm(9.0), Mm(2.4)).text_frame
            box.word_wrap = False
            box.margin_left = box.margin_right = 0
            box.margin_top = box.margin_bottom = 0
            run = box.paragraphs[0].add_run()
            run.text = spec["cells"].get(vol, "")
            run.font.size = Pt(4.5)
            run.font.name = "Arial"
            run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    if key_types:
        key_y = key_origin(layout, rows)
        frame = slide.shapes.add_textbox(Mm(8), Mm(key_y), Mm(194),
                                         Mm(8)).text_frame
        frame.word_wrap = True
        add_runs(frame.paragraphs[0],
                 name_segments(key_types, "Type colours: "), 6.0)
    if footnote:
        note = slide.shapes.add_textbox(Mm(8), Mm(283), Mm(194), Mm(10)).text_frame
        note.word_wrap = True
        note.text = footnote
        note.paragraphs[0].font.size = Pt(6)
        note.paragraphs[0].font.color.rgb = RGBColor(90, 90, 90)
    return slide, layout


def preview_page(path: Path, title: str, subtitle: str, rows: list,
                 layout: dict, footnote: str = "", px=6, key_types=None):
    """The same page on one canvas — never shared between pages."""
    canvas = Image.new("RGB", (210 * px, 297 * px), "white")
    draw = ImageDraw.Draw(canvas)
    font, uni, _ = M08.caption_font(13)
    small, _, _ = M08.caption_font(8)
    tiny, _, _ = M08.caption_font(7)
    side, _, _ = M08.caption_font(6)
    # the header is drawn as the lines the slide actually wraps it into,
    # so the PNG cannot show a one-line title the page does not have
    y = HEAD_Y
    for ln, pt in head_lines(title, subtitle):
        draw.text((HEAD_X * px, y * px),
                  ln if uni else ascii_label(ln),
                  fill="black" if pt >= 10 else (60, 60, 60),
                  font=font if pt >= 10 else tiny)
        y += pt * LINE_SPACING * 25.4 / 72.0
    for vol in VOLUMES:
        draw.text(((layout["xcol"][vol] + layout["col_w"][vol] / 2) * px,
                   15 * px), vol, fill="black", font=small, anchor="mm")
    for i, spec in enumerate(rows):
        y, row_h = layout["row_y"][i], layout["row_h"][i]
        draw.text((layout["x0"] * px, (y + row_h / 2 - 3.2) * px),
                  spec["label"], fill=(20, 20, 120), font=small)
        note = spec["note"]
        draw.text((layout["x0"] * px, (y + row_h / 2 + 1.2) * px),
                  note if uni else ascii_label(note), fill=(60, 60, 60),
                  font=tiny)
        # the preview must show what the slide shows, or it proves nothing —
        # including each type name's own hue
        if spec.get("types"):
            segs = (name_segments(spec["type_hues"])
                    if spec.get("type_hues")
                    else [(spec["types"], "#333333")])
            if not uni:
                segs = [(ascii_label(s), c) for s, c in segs]
            draw_segments(draw, (layout["x0"], y + row_h / 2 + 4.4), segs,
                          side, px, 5.0, layout["label_w"])
        for vol, pth in spec["crops"].items():
            with Image.open(pth) as im:
                aspect = im.width / im.height
                w = layout["col_w"][vol]
                h = w / aspect
                top = y + (row_h - h) / 2
                canvas.paste(im.resize((int(w * px), int(h * px))),
                             (int(layout["xcol"][vol] * px), int(top * px)))
                draw.text(((layout["xcol"][vol] + 0.3) * px, (top + 0.3) * px),
                          spec["cells"].get(vol, ""), fill=(51, 51, 51),
                          font=side)
    if key_types:
        segs = name_segments(key_types, "Type colours: ")
        if not uni:
            segs = [(ascii_label(s), c) for s, c in segs]
        draw_segments(draw, (8.0, key_origin(layout, rows)), segs, small, px,
                      6.0, 194.0)
    if footnote:
        draw.text((8 * px, 284 * px),
                  footnote if uni else ascii_label(footnote),
                  fill=(90, 90, 90), font=small)
    canvas.save(path)


def counts_page(prs, frame: pd.DataFrame, title: str, subtitle: str,
                subtotals: list):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    head = slide.shapes.add_textbox(Mm(8), Mm(3), Mm(194), Mm(9)).text_frame
    head.text = title
    head.paragraphs[0].font.size = Pt(12)
    head.paragraphs[0].font.bold = True
    sub = head.add_paragraph()
    sub.text = subtitle
    sub.font.size = Pt(6.5)
    cols = ["Upstream type", "class", "clock types", "male-CNS n (L / R)",
            "FAFB n (L / R)", "BANC n (L / R)", "syn F / M / B"]
    rows = [cols]
    for r in frame.itertuples():
        rows.append([
            r.pre_key, r.pre_class, str(int(r.clock_types_shared)),
            _n(r, "MCNS"), _n(r, "FAFB"), _n(r, "BANC"),
            f"{r.syn_FAFB:,.0f} / {r.syn_MCNS:,.0f} / {r.syn_BANC:,.0f}"])
    for x in subtotals:
        rows.append([x["label"], "", str(x["types"]), _n(x, "MCNS"),
                     _n(x, "FAFB"), _n(x, "BANC"), x["syn"]])
    n = len(rows)
    row_h = min(4.4, (297.0 - 30.0 - 12.0) / n)
    table = slide.shapes.add_table(n, 7, Mm(8), Mm(22), Mm(194),
                                   Mm(row_h * n)).table
    table.first_row = False
    table.horz_banding = False
    for i, width in enumerate((40.0, 20.0, 16.0, 30.0, 30.0, 28.0, 30.0)):
        table.columns[i].width = Mm(width)
    for r, row in enumerate(rows):
        table.rows[r].height = Mm(row_h)
        for c, value in enumerate(row):
            cell = table.cell(r, c)
            cell.text = str(value)
            cell.margin_left = Mm(1.2)
            cell.margin_right = Mm(1.2)
            cell.margin_top = 0
            cell.margin_bottom = 0
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            para = cell.text_frame.paragraphs[0]
            para.font.size = Pt(6.6 if r == 0 or r == n - 1 else 6.2)
            para.font.bold = r == 0 or r >= n - len(subtotals)
            para.alignment = PP_ALIGN.LEFT if c in (0, 1) else PP_ALIGN.CENTER
            cell.fill.solid()
            cell.fill.fore_color.rgb = (
                RGBColor(228, 228, 228) if r == 0 else
                RGBColor(242, 242, 242) if r >= n - len(subtotals) else
                RGBColor(255, 255, 255))
    return slide


def _n(row, lab: str) -> str:
    if isinstance(row, dict):
        cells, x, y, u = (row[f"cells_{lab}"], row[f"{lab}_L"], row[f"{lab}_R"],
                          row.get(f"{lab}_U", 0))
    else:
        cells = int(getattr(row, f"cells_{lab}"))
        x = int(getattr(row, f"{lab}_L"))
        y = int(getattr(row, f"{lab}_R"))
        u = cells - x - y
    if not cells:
        return "0"
    return f"{cells} ({x} / {y}" + (f" / {u}U)" if u else ")")


def preview_counts(path: Path, frame: pd.DataFrame, title: str,
                   subtotals: list, px=6):
    canvas = Image.new("RGB", (210 * px, 297 * px), "white")
    draw = ImageDraw.Draw(canvas)
    font, uni, _ = M08.caption_font(12)
    small, _, _ = M08.caption_font(7)
    cell, _, _ = M08.caption_font(6.5)
    draw.text((8 * px, 3 * px), title if uni else ascii_label(title),
              fill="black", font=font)
    rows = [["Upstream type", "class", "types", "male-CNS", "FAFB", "BANC",
             "syn F / M / B"]]
    for r in frame.itertuples():
        rows.append([r.pre_key, r.pre_class, str(int(r.clock_types_shared)),
                     _n(r, "MCNS"), _n(r, "FAFB"), _n(r, "BANC"),
                     f"{r.syn_FAFB:,.0f} / {r.syn_MCNS:,.0f} / {r.syn_BANC:,.0f}"])
    for t in subtotals:
        rows.append([t["label"], "", str(t["types"]), _n(t, "MCNS"),
                     _n(t, "FAFB"), _n(t, "BANC"), t["syn"]])
    y = 14
    widths = (40, 20, 16, 30, 30, 28, 30)
    placed = []
    for i, row in enumerate(rows):
        h = 4.2 if i else 4.6
        fill = ((228, 228, 228) if i == 0 else (242, 242, 242)
                if i >= len(rows) - len(subtotals) else (255, 255, 255))
        x = 8
        for c, value in enumerate(row):
            w = widths[c]
            draw.rectangle([x * px, y * px, (x + w) * px, (y + h) * px],
                           fill=fill, outline=(150, 150, 150))
            x += w
        placed.append((y, h, row))
        y += h
    #: text after every fill: a long group label otherwise disappears under
    #: the next column's rectangle (the slide table wraps it inside its cell)
    for y, h, row in placed:
        x = 8
        for c, value in enumerate(row):
            w = widths[c]
            draw.text(((x + 1.2) * px if c < 2 else x * px + w * px / 2,
                       y * px + h * px / 2),
                      value if uni else ascii_label(value), fill=(20, 20, 20),
                      font=cell, anchor="lm" if c < 2 else "mm")
            x += w
    canvas.save(path)


def gate_page(slide, rows: list, label: str):
    """Every picture on the page must be the crop its row asked for.

    `spec()` once read the view from a stale enclosing loop variable, so all
    twelve panels of page 1 were the bottom crop while the labels still said
    front and bottom. The deck was structurally valid and every count gate
    passed, because the counts were computed from the same wrong lookup the
    page used. This compares the bytes that actually landed on the slide with
    the files each row asked for.
    """
    want = []
    for spec_ in rows:
        for vol in VOLUMES:
            if vol in spec_["crops"]:
                want.append(sha(Path(spec_["crops"][vol]))[:16])
    got = [sha256_blob(sh.image.blob) for sh in slide.shapes
           if sh.shape_type == 13]
    if sorted(got) != sorted(want):
        fail(f"{label}: {len(set(got) - set(want))} picture(s) on the slide "
             f"are not the crops the rows asked for")


def sha256_blob(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()[:16]


def gate_pics(slide, expected: int, label: str):
    """A page that silently lost its panels is still a valid pptx.

    The deck builds even when every crop lookup misses, so the picture count
    is checked against what the page should hold before it ships.
    """
    got = sum(1 for sh in slide.shapes if sh.shape_type == 13)
    if got != expected:
        fail(f"{label}: {got} pictures, expected {expected}")


def _ink_composite(paths, out: Path) -> Path:
    """Per-pixel darker-tube pick of the per-type renders: one hue per pixel.

    vispath's per-neuron colour mode assigns colours in its own row order, so a
    colour list built outside it can scramble types (the user's report). Here
    every type is rendered as its own layer and, per pixel, the render with
    the darkest luminance wins. Unlike a per-channel `ImageChops.darker`
    merge, the winner contributes its own shaded RGB — so where two arbors
    cross the pixel keeps one type's hue instead of a channel-wise blend that
    reads as a third, muddy colour (the aMe12 / MeVPLo2 report), and identical
    mesh pixels survive because every render carries the same mesh.
    """
    if not paths:
        fail("composite with no images")
    ims = [Image.open(p).convert("RGB") for p in paths]
    size = ims[0].size
    if any(im.size != size for im in ims):
        fail("per-type images differ in size; cannot composite")
    #: integer luminance, kept element-wise: a BLAS matmul here (K=3) spends
    #: minutes spinning every core instead of seconds. int32, because
    #: 255 * 587 overflows int16 and turns the comparison into noise.
    best = best_lum = None
    for im in ims:
        a = np.asarray(im, dtype=np.int32)
        lum = a[..., 0] * 299 + a[..., 1] * 587 + a[..., 2] * 114
        if best is None:
            best, best_lum = a.copy(), lum
        else:
            take = lum < best_lum
            best[take] = a[take]
            best_lum[take] = lum[take]
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(best.astype(np.uint8)).save(out)
    return out


#: the deck's full-mesh pages draw the nerve cord only where an AN*/DN*
#: upstream cell is plotted (the user's rule, 2026-11-08). A group panel is a
#: composite, so it keeps the VNC scene for ALL its members if any member is
#: AN*/DN* — mixing the two scenes would mix two camera fits.
VNC_PREFIXES = ("AN", "DN")


def needs_vnc(name: str) -> bool:
    return name.upper().startswith(VNC_PREFIXES)


def _view_map(entry) -> dict:
    return {v: Path(x["path"]) for v, x in entry["views"].items()}


def profile_paths(vol: str, brain: bool = False):
    rec = json.loads((SCENES / f"profiles_{vol}.json").read_text(encoding="utf-8"))
    vnc_types = {k: _view_map(val) for k, val in rec["type_profiles"].items()}
    brain_types = {k: _view_map(val) for k, val in
                   rec.get("type_profiles_brain", rec["type_profiles"]).items()}
    #: per-type panels choose by the plotted type; a group composite chooses
    #: one scene for the whole group below
    types = ({k: (vnc_types[k] if needs_vnc(k) else brain_types[k])
              for k in vnc_types} if brain else vnc_types)
    #: group and all-types panels are composited from the per-type renders
    mem = pd.read_csv(OUT / "tables" / "24_upstream_type_groups.csv")
    group_of = dict(zip(mem.pre_key, mem.group))
    work = SCENES / "composites" / vol
    views = sorted({v for val in vnc_types.values() for v in val})
    groups = {}
    for g in sorted(set(group_of.values())):
        keys = [k for k in vnc_types if group_of.get(k) == g]
        src = (vnc_types if not brain or any(needs_vnc(k) for k in keys)
               else brain_types)
        groups[g] = {v: _ink_composite(
            [src[k][v] for k in keys],
            work / f"group_{g}_{v}{'_brain' if brain else ''}.png")
            for v in views}
    every = ({} if brain else
             {v: _ink_composite([vnc_types[k][v] for k in vnc_types],
                                work / f"all_{v}.png") for v in views})
    return rec, types, groups, every


def cell_text(entry) -> str:
    """The panel note: `n (L|R)` for that volume, or `0` where it has none."""
    if not entry:
        return "0"
    u = entry.get("U") or (entry["cells"] - entry["L"] - entry["R"])
    return (f"{entry['cells']} ({entry['L']}|{entry['R']}"
            + (f"|{u}u" if u else "") + ")")


def build_500_pages(prs, first_page: int, frames: dict, vnc: dict):
    """Append the 7-page 500-synapse section (pages 9-15) to the deck.

    Pages: overview front/bottom, per-type 8 + 4, counts, then the same three
    pages cropped to the full mesh. The 12 types are ordered by their
    to-clock synapse rank; every row note carries the FM-mean synapses and
    the published coverage rank; `†` marks the three types that are not in
    the shipped 14. Mesh pages draw the VNC only for AN*/DN* types.
    """
    sel = pd.read_csv(TABLES500 / "01_selection.csv", dtype={"pre_key": str})
    mem = pd.read_csv(TABLES500 / "02_membership.csv",
                      dtype={"pre_key": str, "bodyId_pre": str})
    colors = pd.read_csv(TABLES500 / "06_type_colors.csv",
                         dtype={"pre_key": str})
    keys = list(sel.sort_values("rank_syn").pre_key)
    if len(keys) != 12:
        fail(f"500 selection has {len(keys)} types, expected 12")
    hue = dict(zip(colors.pre_key, colors.type_color))
    new = set(colors.loc[colors.new_vs_14.astype(bool), "pre_key"])
    profiles = {vol: json.loads(
        (SCENES500 / f"profiles_{vol}.json").read_text(encoding="utf-8"))
        for vol in VOLUMES}
    types = {vol: {k: {v: Path(x["path"]) for v, x in val["views"].items()}
                   for k, val in profiles[vol]["type_profiles"].items()}
             for vol in VOLUMES}
    brain = {vol: {k: {v: Path(x["path"]) for v, x in val["views"].items()}
                   for k, val in profiles[vol]["type_profiles_brain"].items()}
             for vol in VOLUMES}
    sel_by = sel.set_index("pre_key")
    cells_by = {}
    for k in keys:
        r = sel_by.loc[k]
        cells_by[k] = {vol: {
            "cells": int(getattr(r, f"cells_{vol}")),
            "L": int(getattr(r, f"L_{vol}")),
            "R": int(getattr(r, f"R_{vol}")),
            "U": int(getattr(r, f"U_{vol}"))}
            for vol in VOLUMES if int(getattr(r, f"cells_{vol}"))}
    total = {vol: {
        "cells": int(sum(getattr(sel_by.loc[k], f"cells_{vol}") for k in keys)),
        "L": int(sum(getattr(sel_by.loc[k], f"L_{vol}") for k in keys)),
        "R": int(sum(getattr(sel_by.loc[k], f"R_{vol}") for k in keys)),
        "U": int(sum(getattr(sel_by.loc[k], f"U_{vol}") for k in keys))}
        for vol in VOLUMES}
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    work = be.PROCESSED / f"clock-upstream-500-deck-{stamp}"
    crops_root = work / "crops"
    crops_root.mkdir(parents=True, exist_ok=True)
    templates = {}
    for vol in VOLUMES:
        for view in PAGE500:
            paths = [types[vol][k][view] for k in types[vol]
                     if view in types[vol][k]]
            if len(paths) >= 3:
                templates[(vol, view)] = median_template(paths)
    all12 = {vol: {} for vol in VOLUMES}
    all12_brain = {vol: {} for vol in VOLUMES}
    for vol in VOLUMES:
        for view in PAGE500:
            all12[vol][view] = _ink_composite(
                [types[vol][k][view] for k in types[vol]],
                work / f"all12_{vol}_{view}.png")
            bpaths = [(types[vol][k][view] if needs_vnc(k)
                       else brain[vol][k][view]) for k in types[vol]]
            all12_brain[vol][view] = _ink_composite(
                bpaths, work / f"all12_brain_{vol}_{view}.png")
    c500 = {s: {vol: {} for vol in VOLUMES}
            for s in ("skeleton", "mesh")}
    rows_meta, cut = [], []

    def crop500(vol, name, src, view, scheme, vnc_mesh):
        box, drift, touches, core, sym, basis, fit, box_strong = skeleton_box(
            src, frames[vol], view, vnc=vnc[vol],
            template=templates.get((vol, view)), scheme=scheme)
        if touches:
            cut.append({"volume": vol, "row": name, "edges": ",".join(touches)})
        image = Image.open(src).convert("RGB")
        if box[0] < 0 or box[1] < 0 or box[2] >= image.width or \
                box[3] >= image.height:
            fail(f"300 {vol}/{name}: box {box} outside {image.size}")
        out = crops_root / f"{vol}__{name}__{view}__{scheme}.png"
        M50.save_crop(image, box, out)
        with Image.open(out) as im:
            w, h = im.size
        if w < MIN_CROP_PX or h < MIN_CROP_PX:
            fail(f"300 {vol}/{name}: crop {(w, h)}")
        c500[scheme][vol][(name, view)] = out
        rows_meta.append({"volume": vol, "row": name, "view": view,
                          "scheme": scheme, "vnc_mesh": bool(vnc_mesh),
                          "profile": str(src), "crop": str(out),
                          "box": json.dumps([int(x) for x in box]),
                          "ink_box": json.dumps([int(x) for x in core]),
                          "width": w, "height": h,
                          "sha256": sha(out)[:16]})

    for vol in VOLUMES:
        for view in PAGE500:
            crop500(vol, "all12", all12[vol][view], view, "skeleton", vnc[vol])
            crop500(vol, "all12", all12_brain[vol][view], view, "mesh",
                    bool(vnc[vol]))
        for k in types[vol]:
            for view in PAGE500:
                crop500(vol, k, types[vol][k][view], view, "skeleton",
                        vnc[vol])
                src = (types[vol][k][view] if needs_vnc(k)
                       else brain[vol][k][view])
                crop500(vol, k, src, view, "mesh",
                        bool(needs_vnc(k) and vnc[vol]))
    pd.DataFrame(rows_meta).to_csv(TABLES500 / "07_deck_crops.csv",
                                   index=False)
    for r in rows_meta:
        b, ink = json.loads(r["box"]), json.loads(r["ink_box"])
        if not (b[0] <= ink[0] and b[2] >= ink[2] and b[1] <= ink[1]
                and b[3] >= ink[3]):
            fail(f"500 {r['volume']}/{r['row']}/{r['scheme']}: box does not "
                 f"hold ink")

    def spec500(label, note, key, view, scheme):
        c = {vol: c500[scheme][vol][(key, view)] for vol in VOLUMES
             if (key, view) in c500[scheme][vol]}
        if key == "all12":
            cells = {vol: total[vol] for vol in c}
        else:
            cells = {vol: cells_by[key][vol] for vol in c}
        return {"label": label, "note": note, "types": "", "type_hues": None,
                "crops": c,
                "cells": {vol: cell_text(cells.get(vol)) for vol in c}}

    def panel_count(rows):
        return sum(len(r["crops"]) for r in rows)

    pages, ranges = [], {}
    no = first_page
    key_types = [(k, hue[k]) for k in keys]
    mark = lambda k: (k + "\u2020") if k in new else k
    syn_of = sel_by.synapses_fm_mean
    cov_of = sel_by.rank_coverage

    # page 9 - all 12, front & bottom
    rows = [spec500("All 12 types" if v == PAGE500[0] else "",
                    f"{v} view", "all12", v, "skeleton")
            for v in PAGE500]
    title = ("FM-shared upstream > 500 mean clock synapses \u2014 12 types, "
             "front & bottom")
    subtitle = ("58 FM-shared edges over 27 clock types; 56 FAFB + 52 MCNS "
                "strict bilateral cells. Types ordered by to-clock synapses; "
                "row notes give syn / coverage rank; \u2020 = not in the "
                "shipped 14.")
    slide, layout = image_page(prs, title, subtitle, rows, key_types=key_types)
    gate_label_fit(rows, layout, "500 overview")
    gate_pics(slide, panel_count(rows), "500 overview")
    gate_page(slide, rows, "500 overview")
    preview_page(PREVIEW / f"{no}.png", title, subtitle, rows, layout,
                 key_types=key_types)
    ranges["500_overview"] = no
    pages.append(title)
    no += 1

    chunks = [keys[i:i + 8] for i in range(0, len(keys), 8)]
    for ci, part in enumerate(chunks, 1):
        rows = []
        for k in part:
            for v in PAGE500:
                note = (f"{v} view \u00b7 syn {syn_of[k]:,.1f} \u00b7 "
                        f"cov #{int(cov_of[k])}") if v == PAGE500[0] else \
                    f"{v} view"
                rows.append(spec500(mark(k) if v == PAGE500[0] else "",
                                    note, k, v, "skeleton"))
        absent = len(part) * len(PAGE500) * len(VOLUMES) - panel_count(rows)
        title = (f"500-synapse upstream ({ci}/{len(chunks)}) \u2014 "
                 f"{len(part)} types, front & bottom")
        subtitle = ("Two rows per type, front above and bottom below; the "
                    "first note gives the FM-mean synapses and published "
                    "coverage rank. \u2020 = not in the shipped 14."
                    + (f" {absent} panel(s) absent: no cell in that volume."
                       if absent else ""))
        slide, layout = image_page(prs, title, subtitle, rows)
        gate_label_fit(rows, layout, "500 per-type")
        gate_pics(slide, panel_count(rows), title)
        gate_page(slide, rows, title)
        preview_page(PREVIEW / f"{no}.png", title, subtitle, rows, layout)
        ranges[f"500_types_{ci}"] = no
        pages.append(title)
        no += 1

    # counts page
    e10 = pd.read_csv(ROOT / "network" / "tables" / "10_fmshared_edges.csv",
                      dtype={"pre_key": str})
    t500 = []
    for k in keys:
        r = sel_by.loc[k]
        e = e10[e10.pre_key == k]
        row = {"pre_key": mark(k), "pre_class": r.pre_class,
               "clock_types_shared": int(e.clock_type.nunique()),
               "syn_MCNS": float(e.syn_MCNS.sum()),
               "syn_FAFB": float(e.syn_FAFB.sum()),
               "syn_BANC": float(e.banc_direct_syn.sum())}
        for lab in VOLUMES:
            row[f"cells_{lab}"] = int(getattr(r, f"cells_{lab}"))
            row[f"{lab}_L"] = int(getattr(r, f"L_{lab}"))
            row[f"{lab}_R"] = int(getattr(r, f"R_{lab}"))
        t500.append(row)
    t500 = pd.DataFrame(t500)
    subtotal = {"label": "All 12", "types": 12,
                "syn": " / ".join(f"{t500[f'syn_{lab}'].sum():,.0f}"
                                  for lab in ("FAFB", "MCNS", "BANC"))}
    for lab in VOLUMES:
        subtotal[f"cells_{lab}"] = int(t500[f"cells_{lab}"].sum())
        subtotal[f"{lab}_L"] = int(t500[f"{lab}_L"].sum())
        subtotal[f"{lab}_R"] = int(t500[f"{lab}_R"].sum())
    title = "FM-shared upstream > 500 \u2014 cells per volume"
    subtitle = ("syn = synapses onto clock neurons over the type's FM-shared "
                "edges (BANC direct support only); n (L / R) per volume. "
                "\u2020 = not in the shipped 14.")
    slide = counts_page(prs, t500, title, subtitle, [subtotal])
    preview_counts(PREVIEW / f"{no}.png", t500, title, [subtotal])
    ranges["500_counts"] = no
    pages.append(title)
    no += 1

    # mesh section
    rows = [spec500("All 12 types" if v == PAGE500[0] else "",
                    f"{v} view", "all12", v, "mesh")
            for v in PAGE500]
    title = ("FM-shared upstream > 500 \u2014 12 types, front & bottom, "
             "full mesh")
    subtitle = ("The same rows cropped to the FULL MESH box; the nerve-cord "
                "mesh is drawn only for AN*/DN* types (AN05B101, DNpe053). "
                "\u2020 = not in the shipped 14.")
    slide, layout = image_page(prs, title, subtitle, rows, key_types=key_types)
    gate_label_fit(rows, layout, "500 mesh overview")
    gate_pics(slide, panel_count(rows), "500 mesh overview")
    gate_page(slide, rows, "500 mesh overview")
    preview_page(PREVIEW / f"{no}.png", title, subtitle, rows, layout,
                 key_types=key_types)
    ranges["500_mesh_overview"] = no
    pages.append(title)
    no += 1

    for ci, part in enumerate(chunks, 1):
        rows = []
        for k in part:
            for v in PAGE500:
                note = (f"{v} view \u00b7 syn {syn_of[k]:,.1f} \u00b7 "
                        f"cov #{int(cov_of[k])}") if v == PAGE500[0] else \
                    f"{v} view"
                rows.append(spec500(mark(k) if v == PAGE500[0] else "",
                                    note, k, v, "mesh"))
        absent = len(part) * len(PAGE500) * len(VOLUMES) - panel_count(rows)
        title = (f"500-synapse upstream mesh ({ci}/{len(chunks)}) \u2014 "
                 f"{len(part)} types, front & bottom")
        subtitle = ("The same rows cropped to the FULL MESH box; VNC only for "
                    "AN*/DN* types. \u2020 = not in the shipped 14."
                    + (f" {absent} panel(s) absent: no cell in that volume."
                       if absent else ""))
        slide, layout = image_page(prs, title, subtitle, rows)
        gate_label_fit(rows, layout, "500 mesh per-type")
        gate_pics(slide, panel_count(rows), title)
        gate_page(slide, rows, title)
        preview_page(PREVIEW / f"{no}.png", title, subtitle, rows, layout)
        ranges[f"500_mesh_types_{ci}"] = no
        pages.append(title)
        no += 1

    meta = {"keys": keys, "new_vs_14": sorted(new),
            "crops": len(rows_meta), "cells": {v: total[v]["cells"]
                                               for v in VOLUMES},
            "edges": 58, "clock_types": 27, "page_ranges": ranges}
    return no - 1, pages, ranges, meta


def build_500_group_pages(prs, first_page: int, frames: dict, vnc: dict):
    """Append the 12-type hub-group section, in the 14-type group grammar.

    Four groups in the user's order — DN1pA, s-CPDN3d1, the 5th-LNv /
    LNd_CRY+_ITP+ / l-LNv trio, and Other — each drawn as one composite
    panel per volume (front/bottom), then the per-type rows inside those
    groups (8 + 4), a counts page with a subtotal per group, and the same
    three pages cropped to the full mesh. The first matching group wins
    (SMP523 reaches DN1pA and s-CPDN3d1; DN1pA is listed first).
    """
    sel = pd.read_csv(TABLES500 / "01_selection.csv", dtype={"pre_key": str})
    colors = pd.read_csv(TABLES500 / "06_type_colors.csv",
                         dtype={"pre_key": str})
    keys = list(sel.sort_values("rank_syn").pre_key)
    if len(keys) != 12:
        fail(f"500 selection has {len(keys)} types, expected 12")
    hue = dict(zip(colors.pre_key, colors.type_color))
    new = set(colors.loc[colors.new_vs_14.astype(bool), "pre_key"])
    scopes = pd.read_csv(TABLES500 / "03_edge_scopes.csv",
                         dtype={"pre_key": str, "clock_type": str})
    members, assigned = {}, {}
    for k in keys:
        for gid, _label, _short, hubs in GROUPS500:
            if hubs and k in set(scopes[scopes.clock_type.isin(hubs)]
                                 .pre_key):
                assigned[k] = gid
                break
        else:
            assigned[k] = "other"
    sel_by = sel.set_index("pre_key")
    for gid, *_ in GROUPS500:
        members[gid] = sorted(
            [k for k in keys if assigned[k] == gid],
            key=lambda k: (-float(sel_by.loc[k, "targets_bilateral_cells"]),
                           -float(sel_by.loc[k, "synapses_bilateral_cells"]),
                           k))
    if sum(len(v) for v in members.values()) != 12 or set(assigned) != set(keys):
        fail(f"500 groups do not cover the 12: {members}")
    log("[221] 500 groups: " + "; ".join(
        f"{label} = {', '.join(members[gid])}"
        for gid, label, _short, _hubs in GROUPS500))

    profiles = {vol: json.loads(
        (SCENES500 / f"profiles_{vol}.json").read_text(encoding="utf-8"))
        for vol in VOLUMES}
    types = {vol: {k: {v: Path(x["path"]) for v, x in val["views"].items()}
                   for k, val in profiles[vol]["type_profiles"].items()}
             for vol in VOLUMES}
    brain = {vol: {k: {v: Path(x["path"]) for v, x in val["views"].items()}
                   for k, val in profiles[vol]["type_profiles_brain"].items()}
             for vol in VOLUMES}
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    work = be.PROCESSED / f"clock-upstream-500-groups-{stamp}"
    work.mkdir(parents=True, exist_ok=True)
    group_vnc = {gid: any(needs_vnc(k) for k in members[gid])
                 for gid, *_ in GROUPS500}
    comp = {}
    for vol in VOLUMES:
        for view in PAGE500:
            for gid, label, _short, _hubs in GROUPS500:
                avail = [k for k in members[gid]
                         if k in types[vol] and view in types[vol][k]]
                if not avail:
                    continue
                comp[("skeleton", vol, view, gid)] = _ink_composite(
                    [types[vol][k][view] for k in avail],
                    work / f"grp_{gid}_skeleton_{vol}_{view}.png")
                src = types if group_vnc[gid] else brain
                avail = [k for k in members[gid]
                         if k in src[vol] and view in src[vol][k]]
                if avail:
                    comp[("mesh", vol, view, gid)] = _ink_composite(
                        [src[vol][k][view] for k in avail],
                        work / f"grp_{gid}_mesh_{vol}_{view}.png")

    templates = {}
    for vol in VOLUMES:
        for view in PAGE500:
            paths = [types[vol][k][view] for k in types[vol]
                     if view in types[vol][k]]
            if len(paths) >= 3:
                templates[(vol, view)] = median_template(paths)
    c = {s: {vol: {} for vol in VOLUMES} for s in ("skeleton", "mesh")}
    rows_meta, cut = [], []

    def crop(vol, name, src, view, scheme, vnc_mesh):
        box, drift, touches, core, sym, basis, fit, box_strong = skeleton_box(
            src, frames[vol], view, vnc=vnc[vol],
            template=templates.get((vol, view)), scheme=scheme)
        if touches:
            cut.append({"volume": vol, "row": name, "edges": ",".join(touches)})
        image = Image.open(src).convert("RGB")
        if box[0] < 0 or box[1] < 0 or box[2] >= image.width or \
                box[3] >= image.height:
            fail(f"500 group {vol}/{name}: box {box} outside {image.size}")
        out = work / "crops" / f"{vol}__{name}__{view}__{scheme}.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        M50.save_crop(image, box, out)
        with Image.open(out) as im:
            w, h = im.size
        if w < MIN_CROP_PX or h < MIN_CROP_PX:
            fail(f"500 group {vol}/{name}: crop {(w, h)}")
        c[scheme][vol][(name, view)] = out
        rows_meta.append({"volume": vol, "row": name, "view": view,
                          "scheme": scheme, "vnc_mesh": bool(vnc_mesh),
                          "profile": str(src), "crop": str(out),
                          "box": json.dumps([int(x) for x in box]),
                          "ink_box": json.dumps([int(x) for x in core]),
                          "width": w, "height": h, "sha256": sha(out)[:16]})

    for vol in VOLUMES:
        for view in PAGE500:
            for gid, *_ in GROUPS500:
                for scheme in ("skeleton", "mesh"):
                    src = comp.get((scheme, vol, view, gid))
                    if src:
                        crop(vol, f"grp_{gid}", src, view, scheme,
                             bool(group_vnc[gid] and vnc[vol])
                             if scheme == "mesh" else vnc[vol])
            for k in types[vol]:
                crop(vol, k, types[vol][k][view], view, "skeleton", vnc[vol])
                src = (types[vol][k][view] if needs_vnc(k)
                       else brain[vol][k][view])
                crop(vol, k, src, view, "mesh",
                     bool(needs_vnc(k) and vnc[vol]))
    pd.DataFrame(rows_meta).to_csv(TABLES500 / "08_group_deck_crops.csv",
                                   index=False)
    for r in rows_meta:
        b, ink = json.loads(r["box"]), json.loads(r["ink_box"])
        if not (b[0] <= ink[0] and b[2] >= ink[2] and b[1] <= ink[1]
                and b[3] >= ink[3]):
            fail(f"500 group {r['volume']}/{r['row']}/{r['scheme']}: box "
                 "does not hold ink")

    def gcells(gid):
        sub = sel_by.loc[members[gid]]
        return {vol: {"cells": int(sub[f"cells_{vol}"].sum()),
                      "L": int(sub[f"L_{vol}"].sum()),
                      "R": int(sub[f"R_{vol}"].sum()),
                      "U": int(sub[f"U_{vol}"].sum())}
                for vol in VOLUMES}

    cells_type = {}
    for k in keys:
        r = sel_by.loc[k]
        cells_type[k] = {vol: {"cells": int(getattr(r, f"cells_{vol}")),
                               "L": int(getattr(r, f"L_{vol}")),
                               "R": int(getattr(r, f"R_{vol}")),
                               "U": int(getattr(r, f"U_{vol}"))}
                         for vol in VOLUMES}

    def spec(label, note, key, view, scheme, types_txt="", hues=None,
             cells=None):
        pool = c[scheme]
        crops = {vol: pool[vol][(key, view)] for vol in VOLUMES
                 if (key, view) in pool[vol]}
        return {"label": label, "note": note, "types": types_txt,
                "type_hues": hues,
                "crops": crops,
                "cells": {vol: cell_text((cells or {}).get(vol))
                          for vol in crops}}

    def panel_count(rows):
        return sum(len(r["crops"]) for r in rows)

    pages, ranges = [], {}
    no = first_page
    mark = lambda k: (k + "\u2020") if k in new else k
    group_short = {gid: short for gid, _l, short, _h in GROUPS500}
    group_compact = {"DN1pA": "DN1pA", "s-CPDN3d1": "s-CPDN3d1",
                     "5th-LNv+LNd_CRY+_ITP++l-LNv": "LNv/LNd trio",
                     "other": "Other clock"}
    group_title = {gid: label for gid, label, _s, _h in GROUPS500}

    # group overview, skeleton
    rows = [spec(group_short[gid] if v == PAGE500[0] else "", f"{v} view",
                 f"grp_{gid}", v, "skeleton",
                 ", ".join(members[gid]) if v == PAGE500[0] else "",
                 [(k, hue[k]) for k in members[gid]]
                 if v == PAGE500[0] else None, gcells(gid))
            for gid, *_ in GROUPS500 for v in PAGE500]
    title = ("FM-shared upstream > 500 \u2014 the 4 groups, front & bottom, "
             "one panel per volume")
    subtitle = ("All strict bilateral upstream neurons of the group in that "
                "volume, skeleton ink mirrored about the image's midline. "
                "Cell colour = its type (`06_type_colors.csv`); panel note: "
                "cells (L|R); each row names its group and its types. "
                "A type reaching two hubs joins the first listed "
                "(SMP523 \u2192 DN1pA).")
    slide, layout = image_page(prs, title, subtitle, rows)
    gate_label_fit(rows, layout, "500 group overview")
    gate_pics(slide, panel_count(rows), "500 group overview")
    gate_page(slide, rows, "500 group overview")
    preview_page(PREVIEW / f"{no}.png", title, subtitle, rows, layout)
    ranges["500_group_overview"] = no
    pages.append(title)
    no += 1
    skel_group_no = ranges["500_group_overview"]

    # per-type rows inside the groups: 8 + 4
    ordered = [k for gid, *_ in GROUPS500 for k in members[gid]]
    chunks = [ordered[i:i + 8] for i in range(0, len(ordered), 8)]

    def type_pages(scheme):
        nonlocal no
        out = []
        for ci, part in enumerate(chunks, 1):
            rows, absent = [], 0
            for k in part:
                for v in PAGE500:
                    absent += sum(1 for vol in VOLUMES
                                  if (k, v) not in c[scheme][vol])
                    rows.append(spec(mark(k) if v == PAGE500[0] else "",
                                     f"{v} view", k, v, scheme,
                                     cells=cells_type[k]))
            gnames = [group_compact[gid] for gid, *_ in GROUPS500
                      if any(k in part for k in members[gid])]
            suffix = f" ({ci}/{len(chunks)})" if len(chunks) > 1 else ""
            title = (f"{' + '.join(gnames)}{suffix} \u2014 {len(part)} types, "
                     f"{' & '.join(PAGE500)}"
                     + ("" if scheme == "skeleton" else ", mesh"))
            subtitle = ("Two rows per upstream type: its strict bilateral "
                        "cells, front above and bottom below, "
                        + ("mirrored about the image's midline. "
                           if scheme == "skeleton" else
                           "cropped to the FULL MESH box so no arbor is cut; "
                           "VNC only where an AN*/DN* cell is plotted. ")
                        + "Each type carries its own colour; "
                        "\u2020 = not in the shipped 14.")
            if "5th-LNv+LNd_CRY+_ITP++l-LNv" in {
                    gid for gid, *_ in GROUPS500
                    if any(k in part for k in members[gid])}:
                subtitle += (" LNv/LNd trio = 5th-LNv + LNd_CRY+_ITP+ + "
                             "l-LNv.")
            if absent:
                subtitle += (f" {absent} panel(s) absent: no cell in that "
                             "volume.")
            slide, layout = image_page(prs, title, subtitle, rows)
            gate_label_fit(rows, layout, f"500 group types {ci}")
            gate_pics(slide, panel_count(rows), title)
            gate_page(slide, rows, title)
            preview_page(PREVIEW / f"{no}.png", title, subtitle, rows, layout)
            ranges[f"500_group_{'mesh_' if scheme == 'mesh' else ''}"
                   f"types_{ci}"] = no
            out.append(title)
            no += 1
        return out

    pages += type_pages("skeleton")

    # counts page, one subtotal per group
    e10 = pd.read_csv(ROOT / "network" / "tables" / "10_fmshared_edges.csv",
                      dtype={"pre_key": str})
    t500 = []
    for gid, *_ in GROUPS500:
        for k in members[gid]:
            r = sel_by.loc[k]
            e = e10[e10.pre_key == k]
            row = {"pre_key": mark(k), "pre_class": r.pre_class,
                   "clock_types_shared": int(e.clock_type.nunique()),
                   "syn_MCNS": float(e.syn_MCNS.sum()),
                   "syn_FAFB": float(e.syn_FAFB.sum()),
                   "syn_BANC": float(e.banc_direct_syn.sum())}
            for lab in VOLUMES:
                row[f"cells_{lab}"] = int(getattr(r, f"cells_{lab}"))
                row[f"{lab}_L"] = int(getattr(r, f"L_{lab}"))
                row[f"{lab}_R"] = int(getattr(r, f"R_{lab}"))
            t500.append(row)
    t500 = pd.DataFrame(t500)

    def subtotal(gid, label):
        sub = e10[e10.pre_key.isin(members[gid])]
        out = {"label": label, "types": len(members[gid]),
               "syn": (f"{sub.syn_FAFB.sum():,.0f} / "
                       f"{sub.syn_MCNS.sum():,.0f} / "
                       f"{sub.banc_direct_syn.sum():,.0f}")}
        for lab in VOLUMES:
            out[f"cells_{lab}"] = int(
                sel_by.loc[members[gid], f"cells_{lab}"].sum())
            out[f"{lab}_L"] = int(
                sel_by.loc[members[gid], f"L_{lab}"].sum())
            out[f"{lab}_R"] = int(
                sel_by.loc[members[gid], f"R_{lab}"].sum())
            out[f"{lab}_U"] = (out[f"cells_{lab}"] - out[f"{lab}_L"]
                               - out[f"{lab}_R"])
        return out

    subs = [subtotal(gid, group_title[gid]) for gid, *_ in GROUPS500]
    allsub = {"label": "All 12 types", "types": 12,
              "syn": " / ".join(f"{t500[f'syn_{lab}'].sum():,.0f}"
                                for lab in ("FAFB", "MCNS", "BANC"))}
    for lab in VOLUMES:
        allsub[f"cells_{lab}"] = int(t500[f"cells_{lab}"].sum())
        allsub[f"{lab}_L"] = int(t500[f"{lab}_L"].sum())
        allsub[f"{lab}_R"] = int(t500[f"{lab}_R"].sum())
        allsub[f"{lab}_U"] = (allsub[f"cells_{lab}"] - allsub[f"{lab}_L"]
                              - allsub[f"{lab}_R"])
    subs.append(allsub)
    title = "FM-shared upstream > 500 \u2014 cells per volume, by group"
    subtitle = ("One row per upstream type in its group order, then a "
                "subtotal per group. n and left/right soma side per volume; "
                "syn = synapses onto clock neurons over the type's FM-shared "
                "edges (BANC direct support only). \u2020 = not in the "
                "shipped 14.")
    slide = counts_page(prs, t500, title, subtitle, subs)
    preview_counts(PREVIEW / f"{no}.png", t500, title, subs)
    ranges["500_group_counts"] = no
    pages.append(title)
    no += 1

    # mesh copies of the group overview and per-type pages
    rows = [spec(group_short[gid] if v == PAGE500[0] else "", f"{v} view",
                 f"grp_{gid}", v, "mesh",
                 ", ".join(members[gid]) if v == PAGE500[0] else "",
                 [(k, hue[k]) for k in members[gid]]
                 if v == PAGE500[0] else None, gcells(gid))
            for gid, *_ in GROUPS500 for v in PAGE500]
    title = ("FM-shared upstream > 500 \u2014 the 4 groups, front & bottom, "
             "full mesh crop")
    subtitle = (f"The same rows as page {skel_group_no}, cropped to the FULL "
                "MESH box; VNC only where an AN*/DN* cell is plotted. "
                "Cell colour = its type; panel note: cells (L|R); each row "
                "names its types.")
    slide, layout = image_page(prs, title, subtitle, rows)
    gate_label_fit(rows, layout, "500 group mesh overview")
    gate_pics(slide, panel_count(rows), "500 group mesh overview")
    gate_page(slide, rows, "500 group mesh overview")
    preview_page(PREVIEW / f"{no}.png", title, subtitle, rows, layout)
    ranges["500_group_mesh_overview"] = no
    pages.append(title)
    no += 1
    pages += type_pages("mesh")

    meta = {"groups": {gid: members[gid] for gid, *_ in GROUPS500},
            "crops": len(rows_meta), "page_ranges": ranges,
            "group_vnc": group_vnc}
    return no - 1, pages, ranges, meta


def build_300_pages(prs, first_page: int, frames: dict, vnc: dict):
    """Append the 9-page 300-synapse section to the deck.

    Pages: overview front/bottom, per-type 8 + 8 + 4, counts, then the same pages
    cropped to the full mesh. The 20 types are ordered by their
    to-clock synapse rank; every row note carries the FM-mean synapses and
    the published coverage rank; `†` marks the nine types that are not in
    the shipped 14. Mesh pages draw the VNC only for AN*/DN* types.
    """
    sel = pd.read_csv(TABLES300 / "01_selection.csv", dtype={"pre_key": str})
    mem = pd.read_csv(TABLES300 / "02_membership.csv",
                      dtype={"pre_key": str, "bodyId_pre": str})
    #: every plotted cell must be strict-bilateral for its type: at least one
    #: left and one right >=3-synapse target of the same clock type (193's
    #: definition). A unilateral-only cell of the type is not in `02`.
    for lab, safe in (("FAFB", "flywire_FAFB_v783"),
                      ("MCNS", "male-cns_v1_0"),
                      ("BANC", "banc_v888")):
        raw = pd.read_csv(ROOT / "tables"
                          / f"01_bilateral_neurons_{safe}.csv",
                          dtype={"bodyId_pre": str, "pre_key": str})
        sub = mem[mem.dataset == lab]
        chk = sub.merge(raw[["clock_type", "pre_key", "bodyId_pre",
                             "n_targets_L", "n_targets_R"]],
                        on=["pre_key", "bodyId_pre"], how="left")
        side = chk.groupby(["pre_key", "bodyId_pre"]).agg(
            L=("n_targets_L", "max"), R=("n_targets_R", "max"))
        bad = side[(side.L < 1) | (side.R < 1) | side.L.isna()
                   | side.R.isna()]
        if len(bad):
            fail(f"300 {lab}: {len(bad)} membership cells are not strict "
                 f"bilateral: {bad.head(3).index.tolist()}")
    got_mem = mem.groupby("dataset").bodyId_pre.nunique().to_dict()
    if got_mem != {"FAFB": 92, "MCNS": 96, "BANC": 41}:
        fail(f"300 membership cells {got_mem}, expected 92/96/41")
    colors = pd.read_csv(TABLES300 / "06_type_colors.csv",
                         dtype={"pre_key": str})
    keys = list(sel.sort_values("rank_syn").pre_key)
    if len(keys) != 20:
        fail(f"300 selection has {len(keys)} types, expected 20")
    hue = dict(zip(colors.pre_key, colors.type_color))
    new = set(colors.loc[colors.new_vs_14.astype(bool), "pre_key"])
    profiles = {vol: json.loads(
        (SCENES300 / f"profiles_{vol}.json").read_text(encoding="utf-8"))
        for vol in VOLUMES}
    types = {vol: {k: {v: Path(x["path"]) for v, x in val["views"].items()}
                   for k, val in profiles[vol]["type_profiles"].items()}
             for vol in VOLUMES}
    brain = {vol: {k: {v: Path(x["path"]) for v, x in val["views"].items()}
                   for k, val in profiles[vol]["type_profiles_brain"].items()}
             for vol in VOLUMES}
    sel_by = sel.set_index("pre_key")
    cells_by = {}
    for k in keys:
        r = sel_by.loc[k]
        cells_by[k] = {vol: {
            "cells": int(getattr(r, f"cells_{vol}")),
            "L": int(getattr(r, f"L_{vol}")),
            "R": int(getattr(r, f"R_{vol}")),
            "U": int(getattr(r, f"U_{vol}"))}
            for vol in VOLUMES if int(getattr(r, f"cells_{vol}"))}
    total = {vol: {
        "cells": int(sum(getattr(sel_by.loc[k], f"cells_{vol}") for k in keys)),
        "L": int(sum(getattr(sel_by.loc[k], f"L_{vol}") for k in keys)),
        "R": int(sum(getattr(sel_by.loc[k], f"R_{vol}") for k in keys)),
        "U": int(sum(getattr(sel_by.loc[k], f"U_{vol}") for k in keys))}
        for vol in VOLUMES}
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    work = be.PROCESSED / f"clock-upstream-300-deck-{stamp}"
    crops_root = work / "crops"
    crops_root.mkdir(parents=True, exist_ok=True)
    templates = {}
    for vol in VOLUMES:
        for view in PAGE500:
            paths = [types[vol][k][view] for k in types[vol]
                     if view in types[vol][k]]
            if len(paths) >= 3:
                templates[(vol, view)] = median_template(paths)
    all20 = {vol: {} for vol in VOLUMES}
    all20_brain = {vol: {} for vol in VOLUMES}
    for vol in VOLUMES:
        for view in PAGE500:
            all20[vol][view] = _ink_composite(
                [types[vol][k][view] for k in types[vol]],
                work / f"all20_{vol}_{view}.png")
            bpaths = [(types[vol][k][view] if needs_vnc(k)
                       else brain[vol][k][view]) for k in types[vol]]
            all20_brain[vol][view] = _ink_composite(
                bpaths, work / f"all20_brain_{vol}_{view}.png")
    c500 = {s: {vol: {} for vol in VOLUMES}
            for s in ("skeleton", "mesh")}
    rows_meta, cut = [], []

    def crop500(vol, name, src, view, scheme, vnc_mesh):
        box, drift, touches, core, sym, basis, fit, box_strong = skeleton_box(
            src, frames[vol], view, vnc=vnc[vol],
            template=templates.get((vol, view)), scheme=scheme)
        if touches:
            cut.append({"volume": vol, "row": name, "edges": ",".join(touches)})
        image = Image.open(src).convert("RGB")
        if box[0] < 0 or box[1] < 0 or box[2] >= image.width or \
                box[3] >= image.height:
            fail(f"300 {vol}/{name}: box {box} outside {image.size}")
        out = crops_root / f"{vol}__{name}__{view}__{scheme}.png"
        M50.save_crop(image, box, out)
        with Image.open(out) as im:
            if im.width > 600:
                im.resize((600, round(im.height * 600 / im.width)),
                          Image.LANCZOS).save(out)
        with Image.open(out) as im:
            w, h = im.size
        if w < MIN_CROP_PX or h < MIN_CROP_PX:
            fail(f"300 {vol}/{name}: crop {(w, h)}")
        c500[scheme][vol][(name, view)] = out
        rows_meta.append({"volume": vol, "row": name, "view": view,
                          "scheme": scheme, "vnc_mesh": bool(vnc_mesh),
                          "profile": str(src), "crop": str(out),
                          "box": json.dumps([int(x) for x in box]),
                          "ink_box": json.dumps([int(x) for x in core]),
                          "width": w, "height": h,
                          "sha256": sha(out)[:16]})

    for vol in VOLUMES:
        for view in PAGE500:
            crop500(vol, "all20", all20[vol][view], view, "skeleton", vnc[vol])
            crop500(vol, "all20", all20_brain[vol][view], view, "mesh",
                    bool(vnc[vol]))
        for k in types[vol]:
            for view in PAGE500:
                crop500(vol, k, types[vol][k][view], view, "skeleton",
                        vnc[vol])
                src = (types[vol][k][view] if needs_vnc(k)
                       else brain[vol][k][view])
                crop500(vol, k, src, view, "mesh",
                        bool(needs_vnc(k) and vnc[vol]))
    pd.DataFrame(rows_meta).to_csv(TABLES300 / "07_deck_crops.csv",
                                   index=False)
    for r in rows_meta:
        b, ink = json.loads(r["box"]), json.loads(r["ink_box"])
        if not (b[0] <= ink[0] and b[2] >= ink[2] and b[1] <= ink[1]
                and b[3] >= ink[3]):
            fail(f"500 {r['volume']}/{r['row']}/{r['scheme']}: box does not "
                 f"hold ink")

    def spec500(label, note, key, view, scheme):
        c = {vol: c500[scheme][vol][(key, view)] for vol in VOLUMES
             if (key, view) in c500[scheme][vol]}
        if key == "all20":
            cells = {vol: total[vol] for vol in c}
        else:
            cells = {vol: cells_by[key][vol] for vol in c}
        return {"label": label, "note": note, "types": "", "type_hues": None,
                "crops": c,
                "cells": {vol: cell_text(cells.get(vol)) for vol in c}}

    def panel_count(rows):
        return sum(len(r["crops"]) for r in rows)

    pages, ranges = [], {}
    no = first_page
    key_types = [(k, hue[k]) for k in keys]
    mark = lambda k: (k + "\u2020") if k in new else k
    syn_of = sel_by.synapses_fm_mean
    cov_of = sel_by.rank_coverage

    # all 20, front & bottom
    rows = [spec500("All 20 types" if v == PAGE500[0] else "",
                    f"{v} view", "all20", v, "skeleton")
            for v in PAGE500]
    title = ("FM-shared upstream > 300 mean clock synapses \u2014 20 types, "
             "front & bottom")
    subtitle = ("75 FM-shared edges over 29 clock types; 92 FAFB + 96 MCNS "
                "strict bilateral cells plus 41 BANC. Types ordered by "
                "to-clock synapses; "
                "row notes give syn / coverage rank; \u2020 = not in the "
                "shipped 14.")
    slide, layout = image_page(prs, title, subtitle, rows, key_types=key_types)
    gate_label_fit(rows, layout, "300 overview")
    gate_pics(slide, panel_count(rows), "300 overview")
    gate_page(slide, rows, "300 overview")
    preview_page(PREVIEW / f"{no}.png", title, subtitle, rows, layout,
                 key_types=key_types)
    ranges["300_overview"] = no
    pages.append(title)
    no += 1

    chunks = [keys[i:i + 8] for i in range(0, len(keys), 8)]
    for ci, part in enumerate(chunks, 1):
        rows = []
        for k in part:
            for v in PAGE500:
                note = (f"{v} view \u00b7 syn {syn_of[k]:,.1f} \u00b7 "
                        f"cov #{int(cov_of[k])}") if v == PAGE500[0] else \
                    f"{v} view"
                rows.append(spec500(mark(k) if v == PAGE500[0] else "",
                                    note, k, v, "skeleton"))
        absent = len(part) * len(PAGE500) * len(VOLUMES) - panel_count(rows)
        title = (f"300-synapse upstream ({ci}/{len(chunks)}) \u2014 "
                 f"{len(part)} types, front & bottom")
        subtitle = ("Two rows per type, front above and bottom below; the "
                    "first note gives the FM-mean synapses and published "
                    "coverage rank. \u2020 = not in the shipped 14."
                    + (f" {absent} panel(s) absent: no cell in that volume."
                       if absent else ""))
        slide, layout = image_page(prs, title, subtitle, rows)
        gate_label_fit(rows, layout, "300 per-type")
        gate_pics(slide, panel_count(rows), title)
        gate_page(slide, rows, title)
        preview_page(PREVIEW / f"{no}.png", title, subtitle, rows, layout)
        ranges[f"300_types_{ci}"] = no
        pages.append(title)
        no += 1

    # counts page
    e10 = pd.read_csv(ROOT / "network" / "tables" / "10_fmshared_edges.csv",
                      dtype={"pre_key": str})
    t500 = []
    for k in keys:
        r = sel_by.loc[k]
        e = e10[e10.pre_key == k]
        row = {"pre_key": mark(k), "pre_class": r.pre_class,
               "clock_types_shared": int(e.clock_type.nunique()),
               "syn_MCNS": float(e.syn_MCNS.sum()),
               "syn_FAFB": float(e.syn_FAFB.sum()),
               "syn_BANC": float(e.banc_direct_syn.sum())}
        for lab in VOLUMES:
            row[f"cells_{lab}"] = int(getattr(r, f"cells_{lab}"))
            row[f"{lab}_L"] = int(getattr(r, f"L_{lab}"))
            row[f"{lab}_R"] = int(getattr(r, f"R_{lab}"))
        t500.append(row)
    t500 = pd.DataFrame(t500)
    subtotal = {"label": "All 20", "types": 20,
                "syn": " / ".join(f"{t500[f'syn_{lab}'].sum():,.0f}"
                                  for lab in ("FAFB", "MCNS", "BANC"))}
    for lab in VOLUMES:
        subtotal[f"cells_{lab}"] = int(t500[f"cells_{lab}"].sum())
        subtotal[f"{lab}_L"] = int(t500[f"{lab}_L"].sum())
        subtotal[f"{lab}_R"] = int(t500[f"{lab}_R"].sum())
    title = "FM-shared upstream > 300 \u2014 cells per volume"
    subtitle = ("syn = synapses onto clock neurons over the type's FM-shared "
                "edges (BANC direct support only); n (L / R) per volume. "
                "\u2020 = not in the shipped 14.")
    slide = counts_page(prs, t500, title, subtitle, [subtotal])
    preview_counts(PREVIEW / f"{no}.png", t500, title, [subtotal])
    ranges["300_counts"] = no
    pages.append(title)
    no += 1

    # mesh section
    rows = [spec500("All 20 types" if v == PAGE500[0] else "",
                    f"{v} view", "all20", v, "mesh")
            for v in PAGE500]
    title = ("FM-shared upstream > 300 \u2014 20 types, front & bottom, "
             "full mesh")
    subtitle = ("The same rows cropped to the FULL MESH box; the nerve-cord "
                "mesh is drawn only for AN*/DN* types (AN05B101, DNpe053). "
                "\u2020 = not in the shipped 14.")
    slide, layout = image_page(prs, title, subtitle, rows, key_types=key_types)
    gate_label_fit(rows, layout, "300 mesh overview")
    gate_pics(slide, panel_count(rows), "300 mesh overview")
    gate_page(slide, rows, "300 mesh overview")
    preview_page(PREVIEW / f"{no}.png", title, subtitle, rows, layout,
                 key_types=key_types)
    ranges["300_mesh_overview"] = no
    pages.append(title)
    no += 1

    for ci, part in enumerate(chunks, 1):
        rows = []
        for k in part:
            for v in PAGE500:
                note = (f"{v} view \u00b7 syn {syn_of[k]:,.1f} \u00b7 "
                        f"cov #{int(cov_of[k])}") if v == PAGE500[0] else \
                    f"{v} view"
                rows.append(spec500(mark(k) if v == PAGE500[0] else "",
                                    note, k, v, "mesh"))
        absent = len(part) * len(PAGE500) * len(VOLUMES) - panel_count(rows)
        title = (f"300-synapse upstream mesh ({ci}/{len(chunks)}) \u2014 "
                 f"{len(part)} types, front & bottom")
        subtitle = ("The same rows cropped to the FULL MESH box; VNC only for "
                    "AN*/DN* types. \u2020 = not in the shipped 14."
                    + (f" {absent} panel(s) absent: no cell in that volume."
                       if absent else ""))
        slide, layout = image_page(prs, title, subtitle, rows)
        gate_label_fit(rows, layout, "300 mesh per-type")
        gate_pics(slide, panel_count(rows), title)
        gate_page(slide, rows, title)
        preview_page(PREVIEW / f"{no}.png", title, subtitle, rows, layout)
        ranges[f"300_mesh_types_{ci}"] = no
        pages.append(title)
        no += 1

    meta = {"keys": keys, "new_vs_14": sorted(new),
            "crops": len(rows_meta), "cells": {v: total[v]["cells"]
                                               for v in VOLUMES},
            "edges": 75, "clock_types": 29, "page_ranges": ranges}
    return no - 1, pages, ranges, meta




def build_300_group_page(prs, page_no: int, frames: dict, vnc: dict):
    """The 300 page 20 parallel: four group composites, front + bottom, mesh.

    The same four groups as the 500 section, with the 20 types assigned by
    the first hub they reach. Mesh composites use one camera per group:
    the VNC scene for all members when any member is AN*/DN*, brain-only
    otherwise. Captions and cell counts come from the strict membership.
    """
    sel = pd.read_csv(TABLES300 / "01_selection.csv", dtype={"pre_key": str})
    scopes = pd.read_csv(TABLES300 / "03_edge_scopes.csv",
                         dtype={"pre_key": str, "clock_type": str})
    keys = list(sel.sort_values("rank_syn").pre_key)
    sel_by = sel.set_index("pre_key")
    groups = [("DN1pA", "DN1pA", {"DN1pA"}),
              ("s-CPDN3d1", "s-CPDN3d1", {"s-CPDN3d1"}),
              ("5th-LNv+LNd_CRY+_ITP++l-LNv",
               "5th-LNv + LNd_CRY+_ITP+ + l-LNv",
               {"5th-LNv", "LNd_CRY+_ITP+", "l-LNv"}),
              ("other", "Other clock", set())]
    assigned = {}
    for k in keys:
        for gid, _short, hubs in groups:
            if hubs and k in set(scopes[scopes.clock_type.isin(hubs)].pre_key):
                assigned[k] = gid
                break
        else:
            assigned[k] = "other"
    members = {gid: sorted([k for k in keys if assigned[k] == gid],
                           key=lambda k: (-float(sel_by.loc[
                               k, "targets_bilateral_cells"]),
                               -float(sel_by.loc[k,
                                                "synapses_bilateral_cells"]),
                               k)) for gid, _s, _h in groups}
    if sum(len(v) for v in members.values()) != 20:
        fail(f"300 groups do not cover the 20: {members}")
    profiles = {vol: json.loads(
        (SCENES300 / f"profiles_{vol}.json").read_text(encoding="utf-8"))
        for vol in VOLUMES}
    types = {vol: {k: {v: Path(x["path"]) for v, x in val["views"].items()}
                   for k, val in profiles[vol]["type_profiles"].items()}
             for vol in VOLUMES}
    brain = {vol: {k: {v: Path(x["path"]) for v, x in val["views"].items()}
                   for k, val in profiles[vol]["type_profiles_brain"].items()}
             for vol in VOLUMES}
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    work = be.PROCESSED / f"clock-upstream-300-group-{stamp}"
    work.mkdir(parents=True, exist_ok=True)
    templates = {}
    for vol in VOLUMES:
        for view in PAGE500:
            paths = [types[vol][k][view] for k in types[vol]
                     if view in types[vol][k]]
            if len(paths) >= 3:
                templates[(vol, view)] = median_template(paths)
    group_vnc = {gid: any(needs_vnc(k) for k in members[gid])
                 for gid, _s, _h in groups}
    crops, rows_meta = {}, []
    for gid, _short, _hubs in groups:
        crops[gid] = {}
        src = types if group_vnc[gid] else brain
        for view in PAGE500:
            for vol in VOLUMES:
                avail = [k for k in members[gid]
                         if k in src[vol] and view in src[vol][k]]
                if not avail:
                    continue
                comp = _ink_composite([src[vol][k][view] for k in avail],
                                      work / f"grp_{gid}_{vol}_{view}.png")
                box, drift, touches, core, sym, basis, fit, box_strong = \
                    skeleton_box(comp, frames[vol], view, vnc=vnc[vol],
                                 template=templates.get((vol, view)),
                                 scheme="mesh")
                if box[0] < 0 or box[1] < 0 or box[2] >= 3200 or \
                        box[3] >= 1800:
                    fail(f"300 group {gid}/{vol}/{view}: box outside")
                out = work / "deck" / f"{vol}__grp_{gid}__{view}.png"
                out.parent.mkdir(parents=True, exist_ok=True)
                M50.save_crop(Image.open(comp).convert("RGB"), box, out)
                with Image.open(out) as im:
                    if im.width > 600:
                        im = im.resize((600, round(im.height * 600
                                                   / im.width)),
                                       Image.LANCZOS)
                        im.save(out)
                crops[gid][(vol, view)] = out
                rows_meta.append({"volume": vol, "row": gid, "view": view,
                                  "scheme": "mesh",
                                  "vnc_mesh": bool(group_vnc[gid]
                                                   and vnc[vol]),
                                  "crop": str(out),
                                  "width": Image.open(out).width,
                                  "height": Image.open(out).height,
                                  "sha256": sha(out)[:16]})
    pd.DataFrame(rows_meta).to_csv(
        TABLES300 / "08_group_deck_crops.csv", index=False)

    def gcells(gid):
        sub = sel_by.loc[members[gid]]
        return {vol: {"cells": int(sub[f"cells_{vol}"].sum()),
                      "L": int(sub[f"L_{vol}"].sum()),
                      "R": int(sub[f"R_{vol}"].sum()),
                      "U": int(sub[f"U_{vol}"].sum())}
                for vol in VOLUMES}

    hue = dict(zip(sel.pre_key,
                   pd.read_csv(TABLES300 / "06_type_colors.csv",
                               dtype={"pre_key": str}).type_color))
    rows = []
    for gid, short, _hubs in groups:
        for v in PAGE500:
            c = {vol: crops[gid][(vol, v)] for vol in VOLUMES
                 if (vol, v) in crops[gid]}
            cells = gcells(gid)
            rows.append({
                "label": short if v == PAGE500[0] else "",
                "note": f"{v} view",
                "types": ", ".join(members[gid]) if v == PAGE500[0] else "",
                "type_hues": ([(k, hue[k]) for k in members[gid]]
                              if v == PAGE500[0] else None),
                "crops": c,
                "cells": {vol: cell_text(cells.get(vol)) for vol in c}})
    title = ("FM-shared upstream > 300 \u2014 the 4 groups, front & bottom, "
             "full mesh crop")
    subtitle = ("The same four groups as the 500 section: DN1pA, "
                "s-CPDN3d1, 5th-LNv + LNd_CRY+_ITP+ + l-LNv, and Other. "
                "Full mesh crop; VNC only where an AN*/DN* cell is plotted. "
                "Cell colour = its type; panel note: cells (L|R); each row "
                "names its types. A type reaching two hubs joins the first "
                "listed.")
    slide, layout = image_page(prs, title, subtitle, rows)
    gate_label_fit(rows, layout, "300 group overview")
    gate_pics(slide, sum(len(r["crops"]) for r in rows), "300 group overview")
    gate_page(slide, rows, "300 group overview")
    preview_page(PREVIEW / f"{page_no}.png", title, subtitle, rows, layout)
    return title, {"groups": {gid: members[gid] for gid, _s, _h in groups},
                   "crops": len(rows_meta), "page": page_no}


def main():
    log(f"[221] upstream group deck — {datetime.now():%Y-%m-%d %H:%M:%S}")
    t = pd.read_csv(OUT / "tables" / "24_upstream_type_groups.csv")
    t["_g"] = t.group.map({g: i for i, g in enumerate(GROUP_ORDER)})
    t = (t.sort_values(["_g", "targets_FAFB", "targets_MCNS"],
                       ascending=[True, False, False])
         .drop(columns="_g").reset_index(drop=True))
    counts_by_key = {r.pre_key: r._asdict() for r in t.itertuples()}
    counts = {}
    for r in t.itertuples():
        for lab in VOLUMES:
            c = int(getattr(r, f"cells_{lab}"))
            x = int(getattr(r, f"{lab}_L"))
            y = int(getattr(r, f"{lab}_R"))
            counts[(lab, r.pre_key)] = {"cells": c, "L": x, "R": y,
                                        "U": c - x - y}
    meas = json.loads(MEASUREMENT.read_text(encoding="utf-8"))
    frames = {vol: volume_frame(meas[vol]) for vol in VOLUMES}
    vnc = {vol: bool(json.loads((SCENES / f"profiles_{vol}.json")
                                .read_text(encoding="utf-8"))["vnc_mesh"])
           for vol in VOLUMES}
    log("[221] vnc mesh in the render: "
        + ", ".join(f"{v}={vnc[v]}" for v in VOLUMES))
    profiles = {vol: profile_paths(vol) for vol in VOLUMES}
    brain = {vol: profile_paths(vol, brain=True) for vol in VOLUMES}
    views = list(profiles["FAFB"][0]["all_views"])
    for vol in VOLUMES:
        log(f"[221] {vol}: {len(profiles[vol][1])} type profiles, "
            f"{len(profiles[vol][2])} group profiles, "
            f"{len(profiles[vol][3])} all-types views; mesh set draws VNC "
            f"for {[k for k in brain[vol][1] if needs_vnc(k)]}")
    log("[221] mesh pages: brain-only profiles for plots without an AN*/DN* "
        "cell; VNC kept for the AN*/DN* rows and for a group containing one")

    work = be.PROCESSED / f"clock-upstream-group-deck-{datetime.now():%Y%m%d_%H%M%S}"
    crops_root = work / "crops"
    crops_root.mkdir(parents=True, exist_ok=True)
    rows_meta, cut = [], []
    crops = {s: {vol: {} for vol in VOLUMES}
             for s in ("skeleton", "mesh")}
    #: one median dev image per volume and view, from its own type profiles
    templates = {}
    for vol in VOLUMES:
        _, types, _, _ = profiles[vol]
        for v in views:
            paths = [types[k][v] for k in types if v in types[k]]
            if len(paths) >= 3:
                templates[(vol, v)] = median_template(paths)
    log("[221] cell-specific ink measured against the per-pixel median of "
        + ", ".join(f"{vol}/{v} ({len([1 for k in profiles[vol][1] if v in profiles[vol][1][k]])} profiles)"
                    for (vol, v) in sorted(templates)))

    def crop(vol: str, name: str, src: Path, view: str = "front",
             kind: str = None, scheme: str = "skeleton",
             vnc_mesh: bool = None):
        box, drift, touches, core, sym, basis, fit, box_strong = skeleton_box(
            src, frames[vol], view, vnc=vnc[vol],
            template=templates.get((vol, view)), scheme=scheme)
        if not sym and scheme == "skeleton":
            log(f"[221] {vol}/{name}: midline drift {drift:.1f} px — framed by "
                f"all its ink, not symmetrized")
        if touches:
            cut.append({"volume": vol, "row": name, "edges": ",".join(touches)})
        image = Image.open(src).convert("RGB")
        if box[0] < 0 or box[1] < 0 or box[2] >= image.width or \
                box[3] >= image.height:
            fail(f"{vol}/{name}: box {box} outside {image.size}")
        out = (crops_root /
               f"{vol}__{name.replace('/', '_')}__{view}__{scheme}.png")
        M50.save_crop(image, box, out)
        with Image.open(out) as im:
            w, h = im.size
        if w < MIN_CROP_PX or h < MIN_CROP_PX:
            fail(f"{vol}/{name}: crop {(w, h)}")
        crops[scheme][vol][(name, view)] = out
        rows_meta.append({"volume": vol, "row": name, "view": view,
                          "kind": kind or kind_of(name), "scheme": scheme,
                          "vnc_mesh": bool(vnc[vol] if vnc_mesh is None
                                           else vnc_mesh),
                          "profile": str(src), "crop": str(out),
                          "box": json.dumps([int(x) for x in box]),
                          "ink_box": json.dumps([int(x) for x in core]),
                          "box_strong_ink_only":
                              json.dumps([int(x) for x in box_strong]),
                          "widened_px_w": max(0, (box[2] - box[0])
                                              - (box_strong[2] - box_strong[0])),
                          "widened_px_h": max(0, (box[3] - box[1])
                                              - (box_strong[3] - box_strong[1])),
                          "symmetrized": sym, "midline_basis": basis,
                          "mirror_iou": fit["iou"],
                          "mirror_plateau_px": fit["plateau_px"],
                          "touches_crop_edge": ",".join(touches) or "none",
                          "midline_drift_px": round(drift, 2),
                          "width": w, "height": h, "aspect": round(w / h, 4),
                          "sha256": sha(out)[:16]})

    def kind_of(name: str) -> str:
        return "group" if name in GROUP_ORDER else "type"

    group_members = t.groupby("group").pre_key.apply(list).to_dict()
    mesh_group_vnc = {g: any(needs_vnc(k) for k in group_members[g])
                      for g in GROUP_ORDER}
    for vol in VOLUMES:
        _, types, groups, every = profiles[vol]
        _, btypes, bgroups, _ = brain[vol]
        for v in views:
            crop(vol, "all 14 types", every[v], view=v, kind="all")
        for g in GROUP_ORDER:
            for v, path in groups[g].items():
                crop(vol, g, path, view=v)
            #: the mesh copy is one camera for the whole group: VNC if any
            #: member is AN*/DN*, brain-only otherwise
            for v, path in bgroups[g].items():
                crop(vol, g, path, view=v, scheme="mesh",
                     vnc_mesh=mesh_group_vnc[g] and vnc[vol])
        for r in t.itertuples():
            if r.pre_key in types:
                for v, path in types[r.pre_key].items():
                    crop(vol, r.pre_key, path, view=v)
                for v, path in btypes[r.pre_key].items():
                    crop(vol, r.pre_key, path, view=v, scheme="mesh",
                         vnc_mesh=needs_vnc(r.pre_key) and vnc[vol])
    manifest_rows = pd.DataFrame(rows_meta)
    manifest_rows.to_csv(TABLES / "27_group_deck_crops.csv", index=False)
    mesh_rows = manifest_rows[manifest_rows.scheme == "mesh"]
    brain_rows = mesh_rows[~mesh_rows.vnc_mesh]
    log(f"[221] mesh pages: {len(brain_rows)} of {len(mesh_rows)} crops are "
        "brain-only (no AN*/DN* cell); VNC kept for "
        + ", ".join(sorted(mesh_rows[mesh_rows.vnc_mesh].row.unique())))
    # no two volumes of one row may be the same picture
    for (row_name, grp, scheme), d in manifest_rows.groupby(["row", "kind",
                                                             "scheme"]):
        if d.sha256.nunique() != len(d):
            sizes = dict(zip(d.volume, d.sha256))
            log(f"[221] NOTE row {row_name} repeats across volumes: {sizes}")
    unsym = int((~manifest_rows[manifest_rows.scheme == "skeleton"]
                 .symmetrized).sum())
    n_skel = int((manifest_rows.scheme == "skeleton").sum())
    log(f"[221] {unsym} of {n_skel} skeleton-scheme cells are framed by full "
        f"ink (midline unfit); {len(cut)} touch the render frame")
    grew = manifest_rows[(manifest_rows.scheme == "skeleton")
                         & ((manifest_rows.widened_px_w > 0)
                            | (manifest_rows.widened_px_h > 0))]
    if len(grew):
        log(f"[221] the median-excess ink term widened {len(grew)} of {n_skel} "
            "skeleton boxes (largest: "
            + "; ".join(f"{r.volume}/{r.row}/{r.view} +{r.widened_px_w}x"
                        f"{r.widened_px_h} px"
                        for r in grew.sort_values(
                            ["widened_px_w", "widened_px_h"],
                            ascending=False).head(5).itertuples()) + ")")
    else:
        log(f"[221] the median-excess ink term widened no skeleton box "
            f"(all {n_skel} already held every dark-enough pixel)")
    #: every panel must hold the ink it was fitted to — the edge clamps in
    #: `skeleton_box` are the one way it could not (mesh rows carry the strong
    #: ink, since their frame is the silhouette, not a fit to the cell)
    for r in manifest_rows.itertuples():
        b, ink = json.loads(r.box), json.loads(r.ink_box)
        if not (b[0] <= ink[0] and b[2] >= ink[2] and b[1] <= ink[1]
                and b[3] >= ink[3]):
            fail(f"{r.volume}/{r.row}/{r.view}/{r.scheme}: crop box {b} does "
                 f"not hold the cell's own ink {ink}")
    an = manifest_rows[(manifest_rows.volume == "MCNS")
                       & (manifest_rows.row == "AN05B101")
                       & (manifest_rows.scheme == "skeleton")]
    for r in an.itertuples():
        log(f"[221] MCNS/AN05B101/{r.view}: ink {r.ink_box} in crop {r.box}; "
            f"strong-ink-only box was {r.box_strong_ink_only}")
    if cut:
        log(f"[221] NOTE {len(cut)} of {len(manifest_rows)} cells touch the "
            f"render frame (the viewport cut them): "
            + "; ".join(f"{c['volume']}/{c['row']}[{c['edges']}]"
                        for c in cut[:12])
            + (" ..." if len(cut) > 12 else ""))

    prs = Presentation()
    prs.slide_width, prs.slide_height = Mm(210), Mm(297)
    pages = []
    page_no = 1

    # page 1 - every group population, front and bottom, each row naming
    # the types it plots
    def spec(label, note, key, cells_by_vol, view, types="",
             scheme="skeleton", type_hues=None):
        pool = crops[scheme]
        c = {vol: pool[vol][(key, view)] for vol in VOLUMES
             if (key, view) in pool[vol]}
        return {"label": label, "note": note, "types": types,
                "type_hues": type_hues, "crops": c,
                "cells": {vol: cell_text(cells_by_vol.get(vol)) for vol in c}}

    #: the types each group row plots, in `24`'s order, written beside it
    group_types = {g: ", ".join(t.loc[t.group == g, "pre_key"])
                   for g in GROUP_ORDER}
    #: each name is written in its own skeleton hue (`24.type_color`)
    hue_of = dict(zip(t.pre_key, t.type_color))
    group_type_hues = {
        g: [(k, hue_of[k]) for k in t.loc[t.group == g, "pre_key"]]
        for g in GROUP_ORDER}
    #: every `23` group label ends in " upstream", which the page title has
    #: already said; in the 34 mm column it costs a second line and pushes
    #: the type list past the row's box (`gate_label_fit` measures bold)
    group_short = {g: re.sub(r"\s+upstream$", "", GROUP_TITLE[g])
                   for g in GROUP_ORDER}

    PAGE_VIEWS = ["front", "bottom"]
    gs = pd.read_csv(OUT / "tables" / "26_group_summary_by_volume.csv")
    g_cells = {(r.dataset, r.group): {"cells": int(r.cells),
                                      "L": int(r.cells_L),
                                      "R": int(r.cells_R), "U": int(r.cells_U)}
               for r in gs.itertuples()}
    skel_group_no = page_no   # set below, named here for the mesh copy

    def group_page(scheme, page_no):
        """The four group populations, front and bottom, one panel per volume."""
        rows = [spec(group_short[g] if v == PAGE_VIEWS[0] else "",
                     f"{v} view", g,
                     {vol: g_cells.get((vol, g)) for vol in VOLUMES}, v,
                     group_types[g] if v == PAGE_VIEWS[0] else "",
                     scheme=scheme,
                     type_hues=group_type_hues[g]
                     if v == PAGE_VIEWS[0] else None)
                for g in GROUP_ORDER for v in PAGE_VIEWS]
        views_tag = " & ".join(PAGE_VIEWS)
        title = (f"Bilateral clock upstream \u2014 the {len(GROUP_ORDER)} "
                 f"groups, {views_tag}, "
                 + ("one panel per volume" if scheme == "skeleton"
                    else "full mesh crop"))
        subtitle = (
            "All strict bilateral upstream neurons of the group in that "
            "volume, skeleton ink mirrored about the image's midline. male-CNS "
            "and BANC carry the nerve-cord outline. Cell colour = its type "
            "(`24.type_color`); panel note: cells (L|R); the row names the "
            "group and its types, in `24`'s order, each name in its type's hue."
            if scheme == "skeleton" else
            f"The same rows as page {skel_group_no}, cropped to the FULL MESH "
            "box — the whole template silhouette — so no arbor can be cut by a "
            "box fitted to another cell. The nerve-cord mesh is drawn only "
            "where an AN*/DN* cell is plotted. Cell colour = its type; panel "
            "note: cells (L|R); each row names its types.")
        # the mesh box is the template's own extent, so a midline fit is not
        # the basis of the crop and there is nothing to report as un-mirrored
        unsym_rows = (manifest_rows[(~manifest_rows.symmetrized)
                                    & (manifest_rows.view == "front")
                                    & (manifest_rows.kind != "all")
                                    & (manifest_rows.scheme == scheme)]
                      if scheme == "skeleton" else manifest_rows.iloc[0:0])
        foot = ("Front cells framed by all their ink rather than mirrored "
                "about the midline: " + (", ".join(
                    f"{r.volume}/{r.row}"
                    for r in unsym_rows.itertuples())
                    if len(unsym_rows) else "none") + ".") \
            if len(unsym_rows) else ""
        slide, layout = image_page(prs, title, subtitle, rows, footnote=foot)
        label_mm = gate_label_fit(rows, layout, "group overview page")
        log(f"[221] {scheme} group page: tallest label block "
            f"{label_mm:.1f} mm inside a {layout['label_w']:.0f} mm column")
        gate_pics(slide, len(rows) * len(VOLUMES), f"group overview ({scheme})")
        gate_page(slide, rows, f"group overview ({scheme})")
        preview_page(PREVIEW / f"{page_no}.png", title, subtitle, rows,
                     layout, footnote=foot)
        return title

    PREVIEW.mkdir(parents=True, exist_ok=True)
    pages.append(group_page("skeleton", page_no))

    # page 2 - every cell of the 14 types in one panel, three views
    a_cells = {vol: {"cells": int(t[f"cells_{vol}"].sum()),
                     "L": int(t[f"{vol}_L"].sum()),
                     "R": int(t[f"{vol}_R"].sum())} for vol in VOLUMES}
    rows = [spec(f"All {len(t)} types" if i == 0 else "", f"{v} view",
                 "all 14 types", a_cells, v)
            for i, v in enumerate(views)]
    title = (f"All {len(t)} upstream types together \u2014 "
             + ", ".join(views) + " views")
    subtitle = ("One panel per volume: every strict bilateral cell of the 14 "
                "top-10 + hub upstream types, in the front, bottom and left "
                "projections. Each panel is mirrored about its own silhouette "
                "axis; male-CNS and BANC include the nerve cord the "
                "descending cells reach. The key below names all 14 types in "
                "their cell colours.")
    #: this page has no per-row names, so it carries the 14-name colour key
    key_types = [(k, hue_of[k]) for k in t.pre_key]
    slide, layout = image_page(prs, title, subtitle, rows,
                               key_types=key_types)
    gate_pics(slide, len(views) * len(VOLUMES), "all-types page")
    gate_page(slide, rows, "all-types page")
    page_no += 1
    preview_page(PREVIEW / f"{page_no}.png", title, subtitle, rows, layout,
                 key_types=key_types)
    pages.append(title)

    # per-type pages - two rows per type (front, bottom). Types fill each
    # page up to the row budget in group order, so a fourth group can no
    # longer squeeze an over-full page.
    types_per_page = max(1, ROWS_PER_PAGE // len(PAGE_VIEWS))
    #: keep `24`'s own order (group, then descending targets) inside each page
    ordered = (t.assign(_g=t.group.map({g: i for i, g in enumerate(GROUP_ORDER)}))
                .sort_values(["_g"], kind="stable").drop(columns="_g")
                .reset_index(drop=True))
    chunks = [ordered.iloc[i:i + types_per_page]
              for i in range(0, len(ordered), types_per_page)]
    blocks = []
    for ci, part in enumerate(chunks):
        # the group titles all end in " upstream"; a page that spans two of
        # them says it once, or the bold title runs past the 194 mm header
        names = [re.sub(r"\s+upstream$", "", GROUP_TITLE[g])
                 for g in GROUP_ORDER if g in set(part.group)]
        blocks.append((" + ".join(names), part, ci + 1, len(chunks)))

    def type_pages(scheme, page_no):
        out = []
        for gname, part, ci, nchunks in blocks:
            if len(part) * len(PAGE_VIEWS) > ROWS_PER_PAGE:
                fail(f"page would hold {len(part)} types = "
                     f"{len(part) * len(PAGE_VIEWS)} rows over "
                     f"ROWS_PER_PAGE={ROWS_PER_PAGE}")
            rows, absent = [], 0
            for r in part.itertuples():
                per_vol = {vol: {"cells": int(getattr(r, f"cells_{vol}")),
                                 "L": int(getattr(r, f"{vol}_L")),
                                 "R": int(getattr(r, f"{vol}_R"))}
                           for vol in VOLUMES}
                for v in PAGE_VIEWS:
                    absent += sum(1 for vol in VOLUMES
                                  if (r.pre_key, v) not in crops[scheme][vol])
                    rows.append(spec(r.pre_key if v == PAGE_VIEWS[0] else "",
                                     f"{v} view", r.pre_key, per_vol, v,
                                     scheme=scheme))
            page_no += 1
            suffix = f" ({ci}/{nchunks})" if nchunks > 1 else ""
            title = (f"{gname}{suffix} \u2014 {len(part)} types, "
                     f"{' & '.join(PAGE_VIEWS)}"
                     + ("" if scheme == "skeleton" else ", mesh"))
            subtitle = ("Two rows per upstream type: its strict bilateral "
                        "cells, front above and bottom below, "
                        + ("mirrored about the image's midline. "
                           if scheme == "skeleton" else
                           "cropped to the FULL MESH box so no arbor is cut; "
                           "VNC only where an AN*/DN* cell is plotted. ")
                        + "Each type carries its own colour (`24`'s "
                        "`type_color`), not its group's.")
            if absent:
                subtitle += (f" {absent} panel(s) are absent because that "
                             "type has no cell in that volume.")
            slide, layout = image_page(prs, title, subtitle, rows)
            gate_pics(slide, len(rows) * len(VOLUMES) - absent, title)
            gate_page(slide, rows, title)
            preview_page(PREVIEW / f"{page_no}.png", title, subtitle, rows,
                         layout)
            out.append(title)
        return out

    pages += type_pages("skeleton", page_no)
    page_no += len(blocks)

    # one counts page: every type, then a subtotal per group and the total
    def total_of(frame, label):
        out = {"label": label, "types": int(len(frame)),
               "syn": (f"{frame.syn_FAFB.sum():,.0f} / "
                       f"{frame.syn_MCNS.sum():,.0f} / "
                       f"{frame.syn_BANC.sum():,.0f}")}
        for lab in VOLUMES:
            out[f"cells_{lab}"] = int(frame[f"cells_{lab}"].sum())
            out[f"{lab}_L"] = int(frame[f"{lab}_L"].sum())
            out[f"{lab}_R"] = int(frame[f"{lab}_R"].sum())
            out[f"{lab}_U"] = (out[f"cells_{lab}"] - out[f"{lab}_L"]
                               - out[f"{lab}_R"])
        return out

    subtotals = [total_of(t[t.group == g], GROUP_TITLE[g]) for g in GROUP_ORDER]
    subtotals.append(total_of(t, f"All {len(t)} types"))
    title = "Top-10 + hub bilateral upstream — cells per volume"
    counts_page(prs, t, title,
                "One row per upstream type in its group order, then a "
                "subtotal per group. n and left/right soma side per volume; "
                "syn = synapses onto clock neurons over that volume's "
                "FM-shared edges (BANC counts only its directly supported "
                "edges).", subtotals)
    page_no += 1
    preview_counts(PREVIEW / f"{page_no}.png", t, title, subtotals)
    pages.append(title)
    counts_no = page_no

    # trailing copies: the same rows cropped to the FULL MESH box, so no
    # cell's arbor can be cut by a box fitted to its own faint ink
    page_no += 1
    mesh_group_no = page_no
    pages.append(group_page("mesh", page_no))
    mesh_types_no = (page_no + 1, page_no + len(blocks))
    pages += type_pages("mesh", page_no)
    page_no += len(blocks)
    #: where each scheme's pages landed, so the record never names a stale range
    page_ranges = {"skeleton_group": 1, "all_types": 2,
                   "skeleton_types": (3, 3 + len(blocks) - 1),
                   "counts": counts_no, "mesh_group": mesh_group_no,
                   "mesh_types": mesh_types_no}
    if page_ranges["counts"] != 3 + len(blocks):
        fail(f"page map out of order: {page_ranges}")

    #: the 500-synapse section: pages 9-15, appended after the shipped 8
    if not (SCENES500 / "profiles_FAFB.json").is_file():
        fail(f"missing 500 profiles under {SCENES500}; run analysis/259")
    page_no, pages500, ranges500, meta500 = build_500_pages(
        prs, page_no + 1, frames, vnc)
    pages += pages500
    page_ranges["500"] = ranges500
    log(f"[221] 500-synapse section: pages "
        f"{min(ranges500.values())}-{max(ranges500.values())}, "
        f"{meta500['crops']} crops, cells {meta500['cells']}")

    #: the 12-type hub groups, in the 14-type group-page grammar
    page_no, pages500g, ranges500g, meta500g = build_500_group_pages(
        prs, page_no + 1, frames, vnc)
    pages += pages500g
    page_ranges["500_groups"] = ranges500g
    log(f"[221] 500-synapse group section: pages "
        f"{min(ranges500g.values())}-{max(ranges500g.values())}, "
        f"{meta500g['crops']} crops, "
        + "; ".join(f"{gid}={len(v)}" for gid, v in
                    meta500g["groups"].items()))

    #: the 20-type >300-synapse section, flat like the 500 section
    page_no, pages300, ranges300, meta300 = build_300_pages(
        prs, page_no + 1, frames, vnc)
    pages += pages300
    page_ranges["300"] = ranges300
    log(f"[221] 300-synapse section: pages "
        f"{min(ranges300.values())}-{max(ranges300.values())}, "
        f"{meta300['crops']} crops, cells {meta300['cells']}")

    #: the 300 page 20 parallel: four group composites, full-mesh crop
    page_no += 1
    title300g, meta300g = build_300_group_page(prs, page_no, frames, vnc)
    pages.append(title300g)
    page_ranges["300_groups"] = page_no
    log(f"[221] 300-synapse group page: page {page_no}, "
        f"{meta300g['crops']} crops")

    if len(prs.slides._sldIdLst) != page_no:
        fail(f"deck has {len(prs.slides._sldIdLst)} pages, expected {page_no}")
    prs.save(DECK)
    log(f"[221] wrote {DECK.name}: {page_no} pages, "
        f"{DECK.stat().st_size:,} B")
    counts_frame = t.copy()
    counts_frame.to_csv(TABLES / "28_group_deck_counts.csv", index=False)
    manifest = {
        "script": "analysis/221_upstream_group_deck.py",
        "deck": str(DECK.relative_to(be.PROJECT)),
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "pages": pages,
        "crop_scheme": ("skeleton: ink box (skeleton plus the cell-specific "
                        "dev excess over the per-pixel median of that "
                        "volume/view's profiles) symmetrized about the "
                        "volume midline, padded 2% of the source image "
                        "(50's skeleton scheme, widened); mesh: the full "
                        "template silhouette (50's 3..90 off-white mask) "
                        "unioned with the cell's ink and padded 2% of the "
                        "source image, on the trailing copy of the group and "
                        "per-type pages (not 05.content_bbox, whose luminance "
                        "threshold drops the pale mesh edge); the mesh pages "
                        "use brain-only profiles except where an AN*/DN* "
                        "cell is plotted"),
        "schemes_in_deck": ["skeleton", "mesh"],
        "page_ranges": {k: (list(v) if isinstance(v, tuple) else v)
                        for k, v in page_ranges.items()},
        "rows_per_page": ROWS_PER_PAGE,
        "group_page_labels": {GROUP_TITLE[g]: group_types[g] for g in GROUP_ORDER},
        "group_page_labels_500": {
            label: meta500g["groups"][gid]
            for gid, label, _s, _h in GROUPS500},
        "group_row_labels": group_short,
        "groups_500": {gid: members for gid, members in
                       meta500g["groups"].items()},
        "counts": {"crops": int(len(manifest_rows)),
                   "crops_by_scheme": {s: int((manifest_rows.scheme == s).sum())
                                       for s in ("skeleton", "mesh")},
                   "skeleton_boxes_widened_by_ink_excess": int(len(grew)),
                   "types": int(len(t)), "groups": len(GROUP_ORDER),
                   "cells_touching_render_edge": len(cut),
                   "types_500": 12, "crops_500": int(meta500["crops"]),
                   "types_500_groups": 12,
                   "groups_500": len(GROUPS500),
                   "crops_500_groups": int(meta500g["crops"]),
                   "types_300": 20, "crops_300": int(meta300["crops"]),
                   "crops_300_groups": int(meta300g["crops"]),
                   "groups_300": len(meta300g["groups"])},
        "pages_500": meta500,
        "pages_500_groups": meta500g,
        "pages_300": meta300,
        "pages_300_groups": meta300g,
        "mesh_vnc_scope": {
            "rule": ("the nerve-cord mesh is drawn only where an AN*/DN* "
                     "cell is plotted; a group panel uses the VNC scene for "
                     "all members if any member is AN*/DN*"),
            "vnc_types": [k for k in profiles["FAFB"][1] if needs_vnc(k)],
            "brain_only_types": [k for k in profiles["FAFB"][1]
                                 if not needs_vnc(k)],
            "vnc_groups": [g for g in GROUP_ORDER if mesh_group_vnc[g]],
            "brain_only_groups": [g for g in GROUP_ORDER
                                  if not mesh_group_vnc[g]],
            "brain_only_mesh_crops": int(len(brain_rows)),
            "vnc_mesh_crops": int(len(mesh_rows) - len(brain_rows))},
        "files": [str(DECK.relative_to(be.PROJECT))] + [
            str((PREVIEW / f"{i}.png").relative_to(be.PROJECT))
            for i in range(1, page_no + 1)] + [
            str((TABLES / "27_group_deck_crops.csv").relative_to(be.PROJECT)),
            str((TABLES500 / "07_deck_crops.csv").relative_to(be.PROJECT)),
            str((TABLES500 / "08_group_deck_crops.csv")
                .relative_to(be.PROJECT)),
            str((TABLES300 / "07_deck_crops.csv").relative_to(be.PROJECT)),
            str((TABLES300 / "08_group_deck_crops.csv")
                .relative_to(be.PROJECT)),
            str((TABLES / "28_group_deck_counts.csv").relative_to(be.PROJECT))],
        "edge_cut_rows": cut,
    }
    (OUT / "deck_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    record = be.new_record("type_mapper-clock-upstream-group-deck")
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    be.write_provenance(record)
    prov = be.provenance()
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    (record / "record.md").write_text("\n".join([
        f"# 221 — upstream group deck ({datetime.now():%Y-%m-%d})",
        "",
        "**Result.**",
    ] + [f"{i}. {p}" for i, p in enumerate(pages, 1)] + [
        "",
        f"{len(manifest_rows) + int(meta500['crops']) + int(meta500g['crops']) + int(meta300['crops']) + int(meta300g['crops'])} "
        f"crops over {page_no} A4 portrait pages "
        f"({len(manifest_rows)} + {int(meta500['crops'])} in the 500 section "
        f"+ {int(meta500g['crops'])} in the 500 group section "
        f"+ {int(meta300['crops'])} in the 300 section "
        f"+ {int(meta300g['crops'])} in the 300 group page); "
        f"{len(cut)} cells touch the render frame "
        f"({sorted({c['volume'] for c in cut})}).",
        "",
        "**Two crop schemes.** Pages "
        f"{page_ranges['skeleton_group']}-{page_ranges['skeleton_types'][1]} "
        "are the ink-fitted skeleton crops; pages "
        f"{page_ranges['mesh_group']}-{page_ranges['mesh_types'][1]} copy the "
        "group overview and every per-type page cropped to the FULL MESH "
        "silhouette plus a 2 % pad instead, so the whole brain — and the "
        "nerve cord where it renders — sits inside the panel with a margin, "
        "and nothing a cell reaches can fall outside its frame. "
        + (f"The median-excess ink term widened {len(grew)} of {n_skel} "
           "skeleton boxes." if len(grew) else
           "No skeleton box needed widening this generation.")
        + " `27`'s `box_strong_ink_only`, `widened_px_w` and `widened_px_h` "
        "columns carry the before/after box of every row.",
        "",
        "**Why the mesh box changed.** Its old box was `05.content_bbox`, "
        "which thresholds a LUMINANCE difference; the pale blue/green/orange "
        "mesh edge falls under that threshold and was cut — FAFB front lost "
        "164 px off the right edge (2116 vs the mask's 2280), MCNS front 41 px "
        "off the left (1173 vs 1132), FAFB bottom 27 px off the right (2354 vs "
        "2381), BANC bottom 16 px off the bottom (1532 vs 1548), MCNS bottom "
        "7 px (1498 vs 1505). The mesh pages therefore looked truncated. The "
        "box is now `50`'s 3..90 off-white template mask, unioned with the "
        "cell's own ink and padded 2 % of the 3200x1800 source (64 px across, "
        "36 px down), so the silhouette is complete and inside the panel.",
        "",
        "**VNC scope on the mesh pages.** The nerve-cord mesh is drawn only "
        "where an AN*/DN* upstream cell is plotted: per-type rows DNpe053 and "
        "AN05B101, and the s-CPDN3d1 and Other-clock group rows (their members "
        "DNpe053 / AN05B101). Every other mesh plot uses `220`'s brain-only "
        "`type_profiles_brain` (`vnc_mesh=False`), so the brain fills the "
        "panel instead of a cord the cell never enters; the DN1pA and 5th-LNv "
        "group rows are brain-only too. A group composite takes ONE scene for "
        "all its members (mixing the two would mix two camera fits), which is "
        "why the whole s-CPDN3d1 / Other-clock panel keeps the VNC. Skeleton "
        "pages, including their group composites, still use the VNC profiles.",
        "",
        "**500-synapse section (pages 9-15).** The 12 FM-shared upstream",
        "types with `synapses_fm_mean > 500` (SMP082, SMP517, aMe4, SLP270,",
        "SMP523, SMP509, MeVPaMe1, aMe12, MeVPMe12, AN05B101, DNpe053,",
        "AVLP594) form a second section: page 9 all 12 front+bottom, pages",
        "10-11 the per-type rows (8 + 4), page 12 the counts, then pages",
        "13-15 the same three pages as full-mesh crops. Row notes carry the",
        "FM-mean synapses and the published coverage rank; `†` marks the",
        "three types not in the shipped 14 (aMe4, MeVPaMe1, MeVPMe12). The",
        "mesh pages draw the VNC only for AN05B101/DNpe053. The 12 types are",
        "58 FM-shared edges / 27 clock types / 56 F + 52 M + 24 B strict",
        "cells; their profiles are `selection_500/scenes/` (259).",
        "",
        f"**500-synapse hub groups (pages "
        f"{min(ranges500g.values())}-{max(ranges500g.values())}).** The 12",
        "types are regrouped in the user's order — DN1pA, s-CPDN3d1, the",
        "5th-LNv / LNd_CRY+_ITP+ / l-LNv trio, and Other — and drawn in the",
        "14-type group grammar: one composite panel per group per volume",
        "(front + bottom), the per-type rows inside the groups (8 + 4), a",
        "counts page with a subtotal per group, then the same three pages",
        "as full-mesh crops. DN1pA = SLP270, SMP523; s-CPDN3d1 = DNpe053,",
        "SMP082, SMP517; the LNv/LNd trio = aMe4, MeVPMe12, aMe12; Other =",
        "SMP509, AVLP594, AN05B101, MeVPaMe1. SMP523 reaches DN1pA and",
        "s-CPDN3d1 and joins DN1pA (first listed). The group mesh composites",
        "keep one camera each: s-CPDN3d1 and Other use the VNC profiles",
        "(DNpe053 / AN05B101), the other two are brain-only.",
        "",
        f"**300-synapse section (pages "
        f"{min(ranges300.values())}-{max(ranges300.values())}).** The same",
        "flat pages for the 20 types above 300 FM-mean synapses: all-20",
        "overview, per-type rows in three pages (8 + 8 + 4), counts, then",
        "the same pages as full-mesh crops. The membership gate re-checks",
        "every plotted cell against `01_bilateral_neurons`: 92 FAFB + 96",
        "MCNS + 41 BANC, all strict-bilateral (a cell with only unilateral",
        "clock projection is not plotted). `†` marks the nine types outside",
        "the shipped 14.",
        "",
        f"**300-synapse group page (page {page_ranges['300_groups']}).** The",
        "same four groups as the 500 section (DN1pA, s-CPDN3d1, 5th-LNv +",
        "LNd_CRY+_ITP+ + l-LNv, Other) as full-mesh composites, front and",
        "bottom. The 20 types are assigned to the first hub they reach;",
        "each group uses one camera, VNC for s-CPDN3d1 and Other (DNpe053 /",
        "AN05B101), brain-only for DN1pA and the LNv/LNd trio.",
        "",
        "**Why the skeleton box changed.** `MCNS/AN05B101`'s ink reaches "
        "further than the strong `dev > 90` skeleton box — "
        + "; ".join(
            f"{r.view}: ink rows {json.loads(r.ink_box)[1]}-{json.loads(r.ink_box)[3]} "
            f"in crop rows {json.loads(r.box)[1]}-{json.loads(r.box)[3]}, "
            f"where the strong-ink-only box stopped at "
            f"{json.loads(r.box_strong_ink_only)[3]}"
            for r in manifest_rows[(manifest_rows.volume == "MCNS")
                                   & (manifest_rows.row == "AN05B101")
                                   & (manifest_rows.scheme == "skeleton")]
            .itertuples())
        + " — so its faint terminal twigs, which the old cut dropped, are now "
        "inside the frame.",
        "",
        "**Group row labels.** Each group row names the types it plots, in "
        "`24`'s order, under the view note — "
        + "; ".join(f"{group_short[g]}: {group_types[g]}" for g in GROUP_ORDER)
        + ". The row label is `23`'s group title with its trailing "
        "` upstream` dropped (the page title says it once for every row), "
        "because the **bold** face the slide actually uses wraps the long "
        "string to two lines and the block then overruns its box; "
        "`gate_label_fit` measures that bold face and refuses the overflow, "
        "and `gate_head_fit` holds the page header above the volume column "
        "titles. `preview_page` draws the same wrapped lines, so the PNG "
        "proves what the slide shows — a python-pptx text box does not clip.",
        "",
        "**Colour.** One hue per type (`24.type_color`), not one per group: "
        "every type is rendered as its own layer and the group and all-types "
        "panels are per-pixel darker-tube picks (the darkest-luminance render "
        "wins), so a panel holding several types separates cell by cell, a "
        "type keeps its hue in every panel, and overlapping arbors keep one "
        "type's hue instead of a per-channel blend. vispath's `per_neuron` "
        "mode is deliberately unused — it assigns colours in its own row "
        "order, which scrambles the types. The palette is chosen for "
        "separation and gated in `219` (within-group CIE76 dE >= 45; "
        "deck-wide >= 25); the floors as measured are in `219`'s record and "
        "`groups/README.md`. Page 1 writes each type name in its own hue, and "
        "page 2 carries the same 14-name key in colour.",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']};",
        "script `analysis/221_upstream_group_deck.py`.",
    ]) + "\n", encoding="utf-8")
    log(f"[221] record: {record}")
    log("[221] ALL GATES GREEN")


if __name__ == "__main__":
    main()
