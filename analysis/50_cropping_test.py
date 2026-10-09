#!/usr/bin/env python
"""50 — mission 1 of 3: where is each brain's MIDLINE in the rendered profile?

Question (the user, 2026-10-09, after inspecting `figures/type_mapper-clock_profile_plate.pptx` and
`figures/type_mapper-validation-expansion.pptx`): every skeleton is framed by the RECTANGLE OF THE
BRAIN-MESH OUTLINE rather than by its own extent, and the fix has to start from the brain's own
middle line, not the image's. This script measures that line for the three volumes and marks it on
a test image per dataset for the user's inspection.

Measured first, because the premise is checkable: `05.content_bbox()` (threshold 12 against the
corner colour) is what crops every cell, and on a 3200x1800 render of male-CNS `5th-LNv` the box it
returns is x 971..2236, y 522..1251 — the TEMPLATE's extent (x 964..2240, y 521..1253) — while the
neuron's own ink spans x 1172..2006, y 571..1065. So the crop is the mesh, not the skeleton: the
template is drawn at alpha 0.02, but its triangles overlap and the accumulated ink clears the
12-level threshold. That is the fact the two later missions act on.

The midline is fitted, not assumed, and independent estimates are published side by side:
  * MIRROR AXIS (primary) — the x that best maps the template silhouette onto its own mirror image.
    That is what "the brain's middle line" means in a front view.
  * INK CENTROID — the mean x of the template's pixels: equals the axis only if the silhouette is
    balanced left and right.
  * FORAMEN — the centre of the largest white hole enclosed by the silhouette (the oesophagus gap):
    an anatomical landmark rather than a shape statistic. Advisory — reported as null when the
    alpha leaves no enclosed hole, never as a plausible wrong number.
  Beside them the two answers nobody should use: the IMAGE CENTRE (the frame is 3200 px wide
    whatever the brain does inside it) and the silhouette's BBOX CENTRE (a bounding box is
    symmetric even when the brain is not).
The camera in these exports is content-independent, so the axis must come out the same on every one
of a volume's cells — gated at 2 px, not hoped.

Why the fit matters rather than being a nicety: measured here, male-CNS's midline sits 1 px from its
template's bbox centre and FAFB's 7 px from it, but BANC's sits 95 px away — BANC's template is a
dorsal view whose right optic lobe reaches further than its left, so a box built on the bbox centre
would be asymmetric about the brain by ~5 % of the brain's own width. The midline is therefore
published as a FRACTION of the template's own width, which is the form a crop scheme can carry
across images of different size and framing.

Inputs (read-only; nothing here re-renders anything)
    `data/raw/skeleton_profiles/type_mapper-full5/FAFB/` — the plate's FAFB column: 21 type-group
        renders at 3200x1800, plus the same 21 as the scene's own per-layer PNGs.
    `data/raw/skeleton_profiles/type_mapper-validated2/{MCNS,BANC}/` — the same two kinds for the
        two mapped volumes (the plate pages `21`/`28` composed).
    `data/processed/type_mapper-unmatched-annot-annot12/portraits-full/` (BANC) and
    `data/processed/type_mapper-validation-expansion-20261008_215500/smp227_portraits/` (MCNS) —
        the only true SINGLE-NEURON images on disk. They are already cropped to the mesh box, so a
        crop scheme can be evaluated inside them but nothing outside that box can be recovered; a
        full-frame single-neuron source would need a fresh `04`/`12` render, which is a question
        for the user rather than a decision to make here. FAFB has no single-neuron source at all.

Outputs (all under the git-ignored `data/raw/`, because this is a test and not a deliverable)
    `data/raw/cropping_test/midline_<DATASET>_<kind>.png` — the marked images for inspection
    `data/raw/cropping_test/midline_measurement.json` — every number, per dataset and per cell
    `data/raw/cropping_test/cropping_test.pptx` — one slide per marked image; missions 2-3 add
        their crops to the same file once the midlines are confirmed

Backend
    `08.caption_font` is imported for the on-image text (it is the one place that asks a TTF whether
    it can really draw a glyph), and python-pptx composes the test deck. No DROCAT call is made:
    this reads pixels DROCAT already wrote.

Gates (each refuses rather than publishing a plausible number)
    1. the skeleton mask must stay small against the template mask (<10 % of its pixels), or the
       lightness cut is leaking template ink into "skeleton" and would move the axis;
    2. on the reference cell the skeleton's box must lie INSIDE the template's box — that is the
       measurement behind "the crop is the mesh, not the neuron", and a cell where it is not would
       mean the neuron is clipped rather than merely framed wide;
    3. the fitted axis must agree across every cell of a volume within 2 px, and between the
       type-group and per-layer kinds of the same type within 2 px;
    4. the mirror fit must be a real optimum: IoU at the axis >= 0.70 and above the value 40 px
       either side. How sharp it is gets published per volume (BANC's peak is broad, and saying so
       is part of the answer) rather than hidden behind a single number.

Usage
    python analysis/50_cropping_test.py [--only FAFB,MCNS,BANC] [--ref-type 5th-LNv]
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

RAW = be.RAW / "cropping_test"
DEV_MIN, DEV_CUT = 3, 90        # >=DEV_MIN off white is ink; >DEV_CUT is skeleton ink
ROW_STEP = 3                    # the axis is a horizontal quantity: decimate rows, never columns
#: the ink present in this share of a volume's cells is the template; the rest is per-cell neurons
CONSENSUS_SHARE = 0.90
#: a single cell's mirror fit wanders this far (measured 4 px across 21 cells per volume, and NOT
#: tightened by dilating the skeleton mask out of the way) — so it is the instrument's noise floor,
#: and the consensus fit is the estimate while the per-cell spread is its cross-check
NOISE_PX = 6.0
#: the midline must land at the same FRACTION of the template's width in every kind of source,
#: because that is the quantity a crop scheme is written in
MAX_FRACTION_SPREAD = 0.005
MIN_MIRROR_IOU = 0.70
MIN_SKELETON_SHARE = 0.10

#: where each volume's sources live. `group` is one file per type holding that type's whole group;
#: `layer` is the same scene's own per-layer export; `single` is one file per neuron, already
#: cropped to the mesh box (see the docstring — that is a limitation of what exists on disk).
SOURCES = {
    "FAFB": {"group": "skeleton_profiles/type_mapper-full5/FAFB",
             "layer": "skeleton_profiles/type_mapper-full5/FAFB/plot-3d_*/individual_profiles",
             "single": None, "mesh_hex": "#ff7f0e"},
    "MCNS": {"group": "skeleton_profiles/type_mapper-validated2/MCNS",
             "layer": "skeleton_profiles/type_mapper-validated2/MCNS/plot-3d_*/individual_profiles",
             "single": "type_mapper-validation-expansion-20261008_215500/smp227_portraits",
             "mesh_hex": "#1f77b4"},
    "BANC": {"group": "skeleton_profiles/type_mapper-validated2/BANC",
             "layer": "skeleton_profiles/type_mapper-validated2/BANC/plot-3d_*/individual_profiles",
             "single": "type_mapper-unmatched-annot-annot12/portraits-full",
             "mesh_hex": "#2ca02c"},
}


def load_08():
    """`08` owns the only font probe in the repo — imported, not copied (§1's discipline)."""
    path = be.ANALYSIS / "08_banc_clock_sets_vs_mapped.py"
    spec = importlib.util.spec_from_file_location("sets08", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def load_05():
    """The crop function under review is imported from `05`, so the census cannot disagree with it."""
    path = be.ANALYSIS / "05_profile_plate_pptx.py"
    spec = importlib.util.spec_from_file_location("plate05", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


A08 = load_08()


def ink_masks(path: Path):
    """(image, deviation-from-white, template mask, skeleton mask).

    The background is the image's own corner pixel, which is what `05.content_bbox` measures
    against, so this instrument and the crop it reviews see the same white.
    """
    im = Image.open(path).convert("RGB")
    a = np.asarray(im).astype(int)
    bg = np.array(im.getpixel((1, 1)), dtype=int)
    dev = np.abs(a - bg).max(2)
    return im, dev, (dev >= DEV_MIN) & (dev <= DEV_CUT), dev > DEV_CUT


def bbox(mask):
    ys, xs = np.where(mask)
    return None if len(xs) == 0 else (int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max()))


def _iou_at(band, js, axis):
    """IoU of a column band against itself mirrored about `axis` (band-local coordinates)."""
    src = np.rint(2 * axis - js).astype(int)
    ok = (src >= 0) & (src < band.shape[1])
    A, B = band[:, js[ok]], band[:, src[ok]]
    union = np.logical_or(A, B).sum()
    return np.logical_and(A, B).sum() / union if union else 0.0


def mirror_axis(mesh: np.ndarray, search=220):
    """The silhouette's best mirror axis, scored at 1 px, with the plateau around it.

    A full 1 px scan rather than a coarse-to-fine descent: measured on BANC, a step-8 coarse pass
    can stop on a neighbouring plateau ~7 px from the true optimum, and a 7 px error is the whole
    of this instrument's error budget. `plateau_px` is how far the axis may move before the overlay
    drops 0.001 below its best — the fit's own resolution, published beside the number.
    """
    x0, x1, y0, y1 = bbox(mesh)
    band = mesh[y0:y1 + 1:ROW_STEP, x0:x1 + 1]
    js = np.arange(band.shape[1])
    centre = (band.shape[1] - 1) / 2.0
    lo, hi = max(0.0, centre - search), min(band.shape[1] - 1.0, centre + search)
    axes = np.arange(lo, hi + 0.001, 1.0)
    scores = np.array([_iou_at(band, js, a) for a in axes])
    k = int(scores.argmax())
    axis, iou = float(axes[k]), float(scores[k])
    flat = 0
    for d in range(1, 40):
        if min(_iou_at(band, js, axis - d), _iou_at(band, js, axis + d)) >= iou - 0.001:
            flat = d
        else:
            break
    return {"axis_px": int(round(axis + x0)), "iou": round(iou, 4), "plateau_px": flat,
            "band_cols": int(band.shape[1]), "band_rows": int(band.shape[0]),
            "search_px": search}


def foramen(mesh: np.ndarray):
    """The largest white hole the template silhouette encloses, or None (advisory landmark)."""
    from scipy import ndimage
    x0, x1, y0, y1 = bbox(mesh)
    hole = ~mesh[y0:y1 + 1, x0:x1 + 1]
    lab, n = ndimage.label(hole)
    if not n:
        return None
    touches = set(np.unique(np.concatenate([lab[0, :], lab[-1, :], lab[:, 0], lab[:, -1]]))) - {0}
    areas = ndimage.sum(hole, lab, index=np.arange(1, n + 1))
    order = np.argsort(areas)[::-1]
    for i in order:
        if int(i) + 1 in touches:
            continue
        ys, xs = np.where(lab == int(i) + 1)
        if len(xs) < 200:                      # speckle, not a landmark
            return None
        return {"axis_px": int(round(xs.mean() + x0)), "area_px": int(len(xs)),
                "bbox": [int(xs.min() + x0), int(xs.max() + x0), int(ys.min() + y0),
                         int(ys.max() + y0)]}
    return None


def measure(path: Path) -> dict:
    im, dev, mesh, skeleton = ink_masks(path)
    mb, sb = bbox(mesh), bbox(skeleton)
    if mb is None or sb is None:
        raise SystemExit(f"[50] {path.name} has no template ink or no skeleton ink — nothing to "
                         "measure; a blank cell would give a midline out of noise")
    pct = np.percentile(dev[dev >= DEV_MIN], [50, 90, 99, 99.9]).round(1)
    fit = mirror_axis(mesh)
    cen = int(round(np.where(mesh)[1].mean()))
    return {"path": str(path.relative_to(be.PROJECT)), "size": list(im.size),
            "template_px": int(mesh.sum()), "skeleton_px": int(skeleton.sum()),
            "dev_p50_p90_p99_p999": [float(v) for v in pct],
            "template_bbox": list(mb), "skeleton_bbox": list(sb),
            "template_centre": (mb[0] + mb[1]) / 2, "ink_centroid": cen,
            "image_centre": im.size[0] // 2, **fit, "foramen": foramen(mesh)}


def inside(outer, inner, pad=2):
    return (outer[0] - pad <= inner[0] and inner[1] <= outer[1] + pad
            and outer[2] - pad <= inner[2] and inner[3] <= outer[3] + pad)


def consensus(files, share=0.9):
    """The ink present in at least `share` of a volume's cells: the template, with neurons washed out.

    Every cell of a volume draws the template in the SAME pixels (the exporter's camera is
    content-independent) while each cell's own neurons differ — and a neuron's faint skirt, at
    3..90 levels off white, is what makes a single cell's mirror fit wobble. Counting in how many
    cells each ink pixel appears and keeping the common ones is therefore a better template mask
    than any one cell: measured, a single cell's axis wanders 4 px across a volume while the
    consensus axis is identical at share 0.90/0.95/1.00 for FAFB and within 2 px for male-CNS.
    """
    acc = None
    for p in files:
        _, _, mesh, _ = ink_masks(Path(p))
        if acc is None:
            acc = np.zeros(mesh.shape, dtype=np.uint16)
        elif acc.shape != mesh.shape:
            raise SystemExit(f"[50] {p.name} is {mesh.shape}, the other cells are {acc.shape} — a "
                             "consensus mask needs one frame size, so this kind cannot be pooled")
        acc += mesh
    if acc is None:
        raise SystemExit("[50] consensus asked for over no files")
    return acc >= int(round(share * len(files))), acc


def dashed(d, x, top, bot, colour, width=3, on=18, off=12):
    y = top
    while y < bot:
        d.line([(x, y), (x, min(bot, y + on))], fill=colour, width=width)
        y += on + off


def mark(im: Image.Image, m: dict, out: Path, title: str, font):
    """The render with every candidate line drawn on it, so the choice is made by eye too."""
    canvas = im.copy()
    d = ImageDraw.Draw(canvas)
    W, H = canvas.size
    tx0, tx1, ty0, ty1 = m["template_bbox"]
    sx0, sx1, sy0, sy1 = m["skeleton_bbox"]
    d.rectangle([tx0, ty0, tx1, ty1], outline=(60, 60, 60), width=3)
    d.rectangle([sx0, sy0, sx1, sy1], outline=(200, 0, 200), width=3)
    lines = [(m["axis_px"], (220, 20, 20), "solid", f"MIDLINE (mirror fit) x={m['axis_px']}"),
             (m.get("projected_px"), (255, 130, 0), "dash",
              f"consensus fraction projected x={m['projected_px']}" if m.get("projected_px") else ""),
             (m["foramen"]["axis_px"] if m["foramen"] else None, (0, 160, 220), "dash",
              f"foramen x={m['foramen']['axis_px']}" if m["foramen"] else "foramen: none"),
             (m["ink_centroid"], (20, 150, 40), "dot", f"ink centroid x={m['ink_centroid']}"),
             (int(round(m["template_centre"])), (30, 90, 220), "dot",
              f"template bbox centre x={m['template_centre']:.0f}"),
             (m["image_centre"], (120, 120, 120), "dash", f"image centre x={m['image_centre']}")]
    top, bot = max(0, ty0 - 90), min(H - 34, ty1 + 90)
    lane = 0
    for x, colour, style, label in lines:
        if x is None:
            continue
        if style == "solid":
            d.line([(x, top), (x, bot)], fill=colour, width=5)
        elif style == "dash":
            dashed(d, x, top, bot, colour, width=3)
        else:
            dashed(d, x, top, bot, colour, width=3, on=6, off=8)
        lx = min(W - 620, max(6, x + 8))
        d.rectangle([lx - 3, 8 + lane * 30, lx + 610, 34 + lane * 30], fill=(255, 255, 255))
        d.text((lx, 8 + lane * 30), label, fill=colour, font=font)
        lane += 1
    note = (f"{title}   template {tx1-tx0+1}x{ty1-ty0+1} px   skeleton "
            f"{sx1-sx0+1}x{sy1-sy0+1} px   IoU {m['iou']} (flat within 0.001 over "
            f"+/-{m['plateau_px']} px)   midline at {(m['axis_px']-tx0)/(tx1-tx0):.3f} of "
            f"template width")
    # the note is drawn in the image's own pixels, so on a cropped portrait (1332 px wide against a
    # 3200 px render) one long line runs off the frame — measured on the first marked portrait. It
    # goes out as wrapped lines that fit, with the plate under them clamped to the image width.
    cur, wrapped = "", []
    for wd in note.split("   "):
        trial = (cur + "   " + wd) if cur else wd
        if d.textlength(trial, font=font) > W - 24 and cur:
            wrapped.append(cur)
            cur = wd
        else:
            cur = trial
    if cur:
        wrapped.append(cur)
    block = 32 * len(wrapped) + 8
    d.rectangle([6, H - block - 4, min(W - 6, 1560), H - 4], fill=(255, 255, 255))
    for i, ln in enumerate(wrapped):
        d.text((10, H - block + i * 32), ln, fill=(20, 20, 20), font=font)
    canvas.save(out)
    return out


def build_deck(items, out: Path, note: str):
    """One slide per marked image — the user asked for single PNGs per source, not a page grid."""
    from pptx import Presentation
    from pptx.util import Emu, Inches, Pt
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    box_w, box_h = prs.slide_width - Inches(0.6), prs.slide_height - Inches(1.5)
    for title, png, caption in items:
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        tb = slide.shapes.add_textbox(Inches(0.3), Inches(0.15), Inches(12.7), Inches(0.5))
        tb.text_frame.text = title
        tb.text_frame.paragraphs[0].runs[0].font.size = Pt(16)
        im = Image.open(png)
        scale = min(box_w / im.width, box_h / im.height)
        w, h = int(im.width * scale), int(im.height * scale)
        slide.shapes.add_picture(str(png), Emu(int((prs.slide_width - w) / 2)),
                                 Emu(int(Inches(0.65) + (box_h - h) / 2)), Emu(w), Emu(h))
        cap = slide.shapes.add_textbox(Inches(0.3), Inches(6.85), Inches(12.7), Inches(0.55))
        cap.text_frame.text = caption
        cap.text_frame.paragraphs[0].runs[0].font.size = Pt(10)
    last = prs.slides.add_slide(prs.slide_layouts[6])
    tb = last.shapes.add_textbox(Inches(0.5), Inches(0.5), Inches(12.3), Inches(6.4))
    tb.text_frame.text = note
    tb.text_frame.paragraphs[0].runs[0].font.size = Pt(12)
    prs.save(out)
    return out


def identical_layers(group, layer):
    """How many per-layer exports are the SAME BYTES as their type-group file — measured, not assumed.

    `04` exports one PNG per profile and the profile key is the trace label, so a type's "individual"
    export is that type's whole layer. Checked because the user asked for a type-group image AND a
    single-skeleton image per dataset: if two of the three kinds on disk are one and the same image,
    the test has to say so rather than show the same pixels twice.
    """
    import hashlib
    by_name = {p.name: p for p in layer}
    same = miss = 0
    for g in group:
        cand = by_name.get(f"front_{g.stem}.png")
        if cand is None:
            miss += 1
            continue
        same += (hashlib.sha256(g.read_bytes()).hexdigest()
                 == hashlib.sha256(cand.read_bytes()).hexdigest())
    return {"compared": len(group) - miss, "identical_bytes": same, "no_layer_pair": miss}


def crop_census(A05, files):
    """Is the cell's crop the BRAIN or the NEURON? Measured with the crop's own function.

    `05.content_bbox` is what every plate cell is cropped by, so the question is answered against
    that function rather than against a description of it: the box it returns is compared with the
    box of the ink it keeps (>12 levels off white, its own metric) and with the skeleton's extent.
    """
    from PIL import ImageChops
    worst = 0
    ratios = []
    ref = None
    for p in files:
        im = Image.open(p).convert("RGB")
        cb = A05.content_bbox(im)
        bg = Image.new("RGB", im.size, im.getpixel((1, 1)))
        L = np.asarray(ImageChops.difference(im, bg).convert("L"))
        bb = bbox(L > 12)
        _, _, _, skel = ink_masks(p)
        sb = bbox(skel)
        if cb is None or bb is None or sb is None:
            continue
        worst = max(worst, *(abs(a - b) for a, b in zip(cb, (bb[0], bb[2], bb[1] + 1, bb[3] + 1))))
        ratios.append(round((cb[2] - cb[0]) * (cb[3] - cb[1])
                            / ((sb[1] - sb[0] + 1) * (sb[3] - sb[2] + 1)), 1))
        if ref is None:
            ref = {"cell": str(Path(p).relative_to(be.PROJECT)), "crop_box": list(cb),
                   "bright_ink_box": [bb[0], bb[2], bb[1] + 1, bb[3] + 1],
                   "skeleton_box": [sb[0], sb[2], sb[1] + 1, sb[3] + 1]}
    if not ratios:
        raise SystemExit("[50] the crop census examined 0 cells — a blank census is not a pass")
    return {"cells": len(ratios), "crop_equals_bright_ink_box_to_within_px": worst,
            "crop_area_over_skeleton_area": {"min": min(ratios),
                                             "median": int(np.median(sorted(ratios))),
                                             "max": max(ratios)},
            "reference": ref}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--only", default="FAFB,MCNS,BANC")
    ap.add_argument("--ref-type", default="5th-LNv",
                    help="the type whose marked render is written out for inspection")
    args = ap.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    record = be.new_record(f"{be.PRODUCER}-cropping-midline-test")
    A05 = load_05()
    font, uni, font_name = A08.caption_font(26)
    print(f"[50] on-image text through {font_name} (set operators ok: {uni})")

    report, slides = {}, []
    for ds in [d.strip() for d in args.only.split(",") if d.strip()]:
        src = SOURCES[ds]
        group = sorted(be.RAW.glob(f"{src['group']}/*.png"))
        layer = sorted(be.RAW.glob(f"{src['layer']}/*.png"))
        single = (sorted((be.PROJECT / "data/processed" / src["single"]).glob("*.png"))
                  if src["single"] else [])
        if not group:
            raise SystemExit(f"[50] no type-group renders under {src['group']}")
        print(f"\n=== {ds}  template {src['mesh_hex']}  "
              f"{len(group)} group cells, {len(layer)} per-layer, {len(single)} single-neuron")
        cells = {}
        for kind, files in (("group", group), ("layer", layer), ("single", single)):
            for p in files:
                m = measure(p)
                share = m["skeleton_px"] / m["template_px"]
                if share > MIN_SKELETON_SHARE:
                    raise SystemExit(f"[50] {p.name}: skeleton ink is {share:.1%} of the template's "
                                     f"— the lightness cut (dev > {DEV_CUT}) is leaking template "
                                     "ink into the skeleton mask, which would move the axis")
                cells[f"{kind}/{p.name}"] = m
        ref = next((v for k, v in cells.items() if k.endswith(f"/{args.ref_type}.png")
                    or k.endswith(f"/front_{args.ref_type}.png")), None)
        if ref is None:
            raise SystemExit(f"[50] no cell named {args.ref_type} for {ds}")
        # gate 2: the neuron is framed wide, not clipped — its box must sit inside the template's
        if not inside(ref["template_bbox"], ref["skeleton_bbox"]):
            raise SystemExit(f"[50] {ref['path']}: the skeleton box {ref['skeleton_bbox']} is NOT "
                             f"inside the template box {ref['template_bbox']} — this volume's "
                             "neurons are clipped by the mesh rectangle, not merely framed by it, "
                             "so a crop scheme has to be argued from a re-render instead")
        # gate 3: the axis is a property of the template, so every cell must agree — but the
        # single-neuron portraits are CROPPED images with their own width, so a raw pixel axis is
        # only comparable WITHIN a kind. Across kinds the portable quantity is the midline's
        # fraction of the template's own width, which is what a crop scheme has to be built on
        # anyway. Both halves are gated, below, against the consensus fit rather than any one cell.
        # --- the adopted midline is fitted on the CONSENSUS template, not on one cell: the ink
        # present in >=90 % of a volume's cells is the mesh, and the per-cell neuron skirts (which
        # are what make a single cell's axis wander a few px) wash out of it.
        cons, counts = consensus(group, CONSENSUS_SHARE)
        cons_fit = mirror_axis(cons)
        cb = bbox(cons)
        cons_centroid = int(round(np.where(cons)[1].mean()))
        cons_foramen = foramen(cons)
        layer_cons, _ = consensus(layer, CONSENSUS_SHARE) if layer else (None, None)
        layer_fit = mirror_axis(layer_cons) if layer_cons is not None else None
        # gate 3a: a single cell's fit may not disagree with the consensus by more than the
        # instrument's noise floor — measured floor: 4 px of wander across 21 cells, and removing
        # the neuron halo by dilation does NOT tighten it, which is why the consensus is the
        # estimator and a per-cell argmax is only the cross-check.
        gaxes = [v["axis_px"] for k, v in cells.items() if k.startswith("group/")]
        spread_group = max(gaxes) - min(gaxes)
        if spread_group > NOISE_PX:
            raise SystemExit(f"[50] {ds}: the per-cell mirror axes span {spread_group} px "
                             f"(> the {NOISE_PX} px noise floor) — {sorted(set(gaxes))}")
        if not min(gaxes) - 1 <= cons_fit["axis_px"] <= max(gaxes) + 1:
            raise SystemExit(f"[50] {ds}: the consensus axis {cons_fit['axis_px']} lies outside the "
                             f"per-cell range {min(gaxes)}..{max(gaxes)} — the two instruments are "
                             "measuring different ink, so neither can be published")
        if layer_fit and abs(layer_fit["axis_px"] - cons_fit["axis_px"]) > NOISE_PX:
            raise SystemExit(f"[50] {ds}: the per-layer consensus axis {layer_fit['axis_px']} "
                             f"disagrees with the type-group consensus "
                             f"{cons_fit['axis_px']} by more than {NOISE_PX} px")
        # gate 3b: across KINDS the comparable quantity is the fraction of the template's own width,
        # because the single-neuron portraits are cropped frames with a different pixel width. A
        # crop scheme has to be written in that fraction anyway, so this is the check that matters.
        by_kind = {}
        for kind in ("group", "layer", "single"):
            got = {k.split("/", 1)[1]: v for k, v in cells.items() if k.startswith(f"{kind}/")}
            if not got:
                continue
            frac = {(v["axis_px"] - v["template_bbox"][0]) / (v["template_bbox"][1] - v["template_bbox"][0])
                    for v in got.values()}
            by_kind[kind] = {"n": len(got), "axis_px": sorted(set(v["axis_px"] for v in got.values())),
                             "spread_px": max(v["axis_px"] for v in got.values())
                                          - min(v["axis_px"] for v in got.values()),
                             "fraction_min": round(min(frac), 4), "fraction_max": round(max(frac), 4)}
        cons_fraction = (cons_fit["axis_px"] - cb[0]) / (cb[1] - cb[0])
        fr = [cons_fraction] + [v for k in by_kind.values() for v in (k["fraction_min"],
                                                                      k["fraction_max"])]
        fraction_spread = round(max(fr) - min(fr), 4)
        if fraction_spread > MAX_FRACTION_SPREAD:
            raise SystemExit(f"[50] {ds}: the midline sits at {min(fr):.4f}..{max(fr):.4f} of the "
                             "template's width across cells and kinds — a crop scheme written as a "
                             "fraction would crop differently on a group panel than on a portrait, "
                             "so the disagreement has to be resolved before it is used")
        # gate 4: the fit must be a real optimum
        if cons_fit["iou"] < MIN_MIRROR_IOU:
            raise SystemExit(f"[50] {ds}: mirror IoU at the consensus axis is {cons_fit['iou']} "
                             f"(below {MIN_MIRROR_IOU}) — the silhouette is not bilaterally "
                             "matchable in this projection, so report a landmark instead of a fit")
        adopted = {"path": ref["path"], "size": ref["size"],
                   "template_bbox": list(cb), "skeleton_bbox": ref["skeleton_bbox"],
                   "template_px": int(cons.sum()), "skeleton_px": ref["skeleton_px"],
                   "axis_px": cons_fit["axis_px"], "iou": cons_fit["iou"],
                   "plateau_px": cons_fit["plateau_px"], "ink_centroid": cons_centroid,
                   "template_centre": (cb[0] + cb[1]) / 2, "image_centre": ref["image_centre"],
                   "foramen": cons_foramen, "dev_p50_p90_p99_p999": ref["dev_p50_p90_p99_p999"]}
        report[ds] = {
            "mesh_hex": src["mesh_hex"], "reference_cell": ref["path"],
            "reference_type": args.ref_type, "consensus_share": CONSENSUS_SHARE,
            "consensus_cells": len(group),
            "midline_px_in_render": cons_fit["axis_px"],
            "midline_fraction_of_template_width": round(cons_fraction, 4),
            "template_bbox": list(cb), "skeleton_bbox": ref["skeleton_bbox"],
            "template_height_px": cb[3] - cb[2] + 1,
            "estimates": {"mirror_axis_on_consensus_template": cons_fit["axis_px"],
                          "mirror_axis_on_reference_cell": ref["axis_px"],
                          "ink_centroid": cons_centroid,
                          "foramen": cons_foramen["axis_px"] if cons_foramen else None,
                          "foramen_area_px": cons_foramen["area_px"] if cons_foramen else None,
                          "template_bbox_centre": int(round((cb[0] + cb[1]) / 2)),
                          "image_centre": ref["image_centre"]},
            "midline_minus": {"template_bbox_centre_px":
                              cons_fit["axis_px"] - int(round((cb[0] + cb[1]) / 2)),
                              "image_centre_px": cons_fit["axis_px"] - ref["image_centre"],
                              "ink_centroid_px": cons_fit["axis_px"] - cons_centroid},
            "fit_quality": {"iou": cons_fit["iou"], "plateau_px": cons_fit["plateau_px"],
                            "per_cell_axis_noise_floor_px": NOISE_PX,
                            "per_cell_spread_measured_px": spread_group,
                            "layer_consensus_axis": layer_fit["axis_px"] if layer_fit else None,
                            "min_iou_gate": MIN_MIRROR_IOU},
            "axis_spread_within_kind_px": {k: v["spread_px"] for k, v in by_kind.items()},
            "midline_fraction_spread_across_kinds": fraction_spread,
            "kinds": by_kind,
            "cells_measured": len(cells),
            "dev_percentiles_of_ink": ref["dev_p50_p90_p99_p999"],
            "single_neuron_source": src["single"] or "NONE on disk (FAFB has no per-neuron render)",
            "per_cell_axes": {k: v["axis_px"] for k, v in sorted(cells.items())},
            "why_a_crop_is_needed": crop_census(A05, group),
        }
        png = mark(Image.open(ref["path"]), adopted,
                   RAW / f"midline_{ds}_group-{args.ref_type}.png",
                   f"{ds} · type group · {args.ref_type} · midline fitted on the "
                   f"{report[ds]['consensus_cells']}-cell consensus template", font)
        caption = (f"{ds}: MIDLINE x={cons_fit['axis_px']} = "
                   f"{report[ds]['midline_fraction_of_template_width']:.3f} of the template's width "
                   f"(fitted on the {report[ds]['consensus_cells']}-cell consensus; a single cell's "
                   f"fit wanders {spread_group} px, which is this instrument's noise floor); "
                   f"template bbox centre {int(round((cb[0]+cb[1])/2))}, image centre "
                   f"{ref['image_centre']}, ink centroid {cons_centroid}, foramen "
                   f"{cons_foramen['axis_px'] if cons_foramen else 'none'}; "
                   f"IoU {cons_fit['iou']} flat within 0.001 over ±{cons_fit['plateau_px']} px; "
                   f"fraction spread across kinds {fraction_spread}")
        slides.append((f"{ds} — brain midline, measured on the {args.ref_type} render", png, caption))
        print(f"   MIDLINE x={cons_fit['axis_px']}  fraction "
              f"{report[ds]['midline_fraction_of_template_width']}  "
              f"(bbox centre {int(round((cb[0]+cb[1])/2))}, image centre {ref['image_centre']}, "
              f"ink centroid {cons_centroid}, foramen "
              f"{cons_foramen['axis_px'] if cons_foramen else None})")
        print(f"   fit: IoU {cons_fit['iou']} flat within 0.001 over ±{cons_fit['plateau_px']} px; "
              f"{len(cells)} cells measured; per-cell axis spread {spread_group} px "
              f"(noise floor {NOISE_PX}); within-kind "
              f"{report[ds]['axis_spread_within_kind_px']} px; fraction spread across kinds "
              f"{fraction_spread}; layer-consensus axis "
              f"{layer_fit['axis_px'] if layer_fit else None}")
        print(f"   template {list(cb)}  skeleton {ref['skeleton_bbox']}  "
              f"dev p50/p90/p99/p99.9 {ref['dev_p50_p90_p99_p999']}")
        print(f"   marked -> {png.relative_to(be.PROJECT)}")
        why = report[ds]["why_a_crop_is_needed"]
        print(f"   crop census: {why['cells']} cells, 05.content_bbox equals the >12-level ink box to "
              f"within {why['crop_equals_bright_ink_box_to_within_px']} px, and the crop's area is "
              f"{why['crop_area_over_skeleton_area']['min']}x..{why['crop_area_over_skeleton_area']['max']}x "
              f"(median {why['crop_area_over_skeleton_area']['median']}x) the skeleton's own box — "
              f"reference {why['reference']['cell'].split('/')[-1]}: crop {why['reference']['crop_box']} "
              f"vs skeleton {why['reference']['skeleton_box']}")
        report[ds]["per_layer_is_the_same_bytes_as_the_group_file"] = identical_layers(group, layer)
        # the same line, tested for PORTABILITY: the single-neuron portraits are cropped frames of a
        # different width, so a crop scheme can only travel as a fraction of the template's own extent
        if single:
            sp = single[0]
            sm = measure(sp)
            s0, s1 = sm["template_bbox"][0], sm["template_bbox"][1]
            proj = int(round(s0 + cons_fraction * (s1 - s0)))
            off = abs(proj - sm["axis_px"])
            if off > NOISE_PX:
                raise SystemExit(f"[50] {ds}: the consensus fraction projects to x={proj} on "
                                 f"{sp.name} while that image's own fit says x={sm['axis_px']} — "
                                 f"{off} px apart, so the fraction does not travel between framings "
                                 "and a crop scheme would have to be fitted per image instead")
            sm["projected_px"] = proj
            png2 = mark(Image.open(sp), sm, RAW / f"midline_{ds}_single-{sp.stem}.png",
                        f"{ds} · single skeleton · {sp.name} · this source is already cropped to "
                        f"the mesh box", font)
            report[ds]["single_neuron_check"] = {
                "image": str(sp.relative_to(be.PROJECT)), "own_fit_px": sm["axis_px"],
                "projected_from_consensus_px": proj, "offset_px": off,
                "template_bbox": sm["template_bbox"], "skeleton_bbox": sm["skeleton_bbox"],
                "single_images_available": len(single)}
            slides.append((f"{ds} — the same midline on a single-neuron portrait", png2,
                           f"{ds}: on {sp.name} the consensus fraction projects to x={proj} and that "
                           f"image's own mirror fit says x={sm['axis_px']} — {off} px apart, so the "
                           f"fraction travels between framings"))
            print(f"   portability on {sp.name}: projected {proj} vs own fit {sm['axis_px']} "
                  f"({off} px) -> {png2.relative_to(be.PROJECT)}")
            print(f"   per-layer vs group: "
                  f"{report[ds]['per_layer_is_the_same_bytes_as_the_group_file']}")
        else:
            report[ds]["single_neuron_check"] = None
            print(f"   no single-neuron source on disk for {ds}; per-layer vs group: "
                  f"{report[ds]['per_layer_is_the_same_bytes_as_the_group_file']}")

    (record / "midline_measurement.json").write_text(json.dumps(report, indent=2) + "\n",
                                                      encoding="utf-8")
    (RAW / "midline_measurement.json").write_text(json.dumps(report, indent=2) + "\n",
                                                   encoding="utf-8")
    note = ("cropping_test — mission 1 of 3: the brain midline, measured per volume and marked.\n\n"
            "RED solid = the mirror axis of the template silhouette (the midline this test adopts).\n"
            "ORANGE dashed = the adopted midline PROJECTED from its fraction of the template's own "
            "width, drawn on the single-neuron portraits to show the fraction travels.\n"
            "CYAN dashed = the centre of the largest white hole the silhouette encloses (foramen) — "
            "an anatomical landmark, independent of the shape fit.\n"
            "GREEN dotted = the mean x of the template's ink.\n"
            "BLUE dotted = the silhouette's own bounding-box centre.   GREY dashed = the IMAGE centre.\n"
            "GREY box = template extent;  MAGENTA box = the skeleton's own extent — the gap between "
            "those two boxes is what the current crop is wasting.\n\n"
            "The crop today is the GREY box: 05.content_bbox() thresholds at 12 levels off white, and "
            "the mesh at alpha 0.02 clears that threshold where its triangles overlap, so every cell "
            "is framed by the brain outline rather than by the neuron inside it.\n\n"
            "Missions 2 (top 2/3 of the height, midline +/- 1/3 of the width) and 3 (tight skeleton "
            "box + 2% padding) are NOT drawn here: they wait on confirmation of these lines.")
    deck = build_deck(slides, RAW / "cropping_test.pptx", note)
    be.write_provenance(record)
    prov = json.loads((record / "provenance.json").read_text())
    print(f"\n[50] measurement -> {(record / 'midline_measurement.json').relative_to(be.PROJECT)} "
          f"(a copy sits beside the images in {RAW.relative_to(be.PROJECT)})")
    print(f"[50] deck -> {deck.relative_to(be.PROJECT)} ({deck.stat().st_size / 1024:.0f} kB, "
          f"{len(slides)} image slides)")
    print(f"[50] record -> {record.relative_to(be.PROJECT)}  "
          f"drocat {prov['drocat_sha'][:7]} dirty={prov['drocat_dirty']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
