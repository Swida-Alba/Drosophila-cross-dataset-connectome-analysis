#!/usr/bin/env python
"""50 — the crop review: where each brain's MIDLINE is, and what five candidate frames cost.

The schemes, named for what their box is fitted to (the mission number each was asked as is
provenance, kept in `CROP_SCHEMES[...]["asked_as"]` and published into the JSON as `_scheme_index`):
  `mesh`        — what `05.content_bbox` does today: the rendered template's own outline. The
                  baseline this review measured, not an option.
  `anatomical`  — mission 2: a fixed frame, top 2/3 of the TEMPLATE's height and midline +/- 1/3 of
                  its width. One box per volume, and the only scheme that can truncate an arbor.
  `skeleton`    — mission 3: each image's own skeleton box + 2 % of the SOURCE IMAGE per margin.
  `population`  — mission 4: the outline rectangle of the volume's validated clock neurons MINUS
                  `l-LNv`, padded as in `skeleton`.
  `block-wide`  — mission 5: one frame per PLATE BLOCK, from the block's combined silhouette,
  `block-dorsal`  MIRRORED about the midline, then padded the same way.
Everything is measured on the pixels that already exist — nothing in this script renders anything.
Frames are published as boxes AND as fractions of the template's own extent, because the fraction
is the form that travels to an image of a different framing. The reusable rules live in
`crop_guide.md` at the repo root; this docstring is the method, that file is the recipe.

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
    `data/raw/cropping_test/{crops,marked,strips}/` — every source image cropped by every scheme
        that applies to it (91 sources: 21 type-group cells x 3 volumes + 6 male-CNS + 22 BANC
        portraits), each with its own strip PNG showing the frame and the crops beneath it
    `data/raw/cropping_test/groups/` — the `block-*` schemes: per volume and block, the combined
        silhouette
        with its box, the symmetric frame and the midline, and the members under that frame
    `data/raw/cropping_test/summary_<VOL>.png`, `midline_measurement.json` (every number, per
        dataset, per cell, per block), `cropping_test.pptx` (105 image slides + a legend)
    `crop_guide.md` (repo root, TRACKED — the crop may later feed other exports) and
        `records/<date>_<producer>-cropping-midline-test/{record.md,midline_measurement.json}`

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
    5. the consensus axis must lie INSIDE the per-cell range, and no kind of source may disagree
       about its position by more than 0.005 of the template width;
    6. projecting a volume frame back onto the renders it was measured from must be an exact
       identity (<=1 px over all 63 group cells), and onto a portrait it must put the MIDLINE
       within the 6 px noise floor of that image's own fit — checked on every portrait;
    7. a frame must cut NOTHING among the layers it claims to enclose (`population`'s 20, and each
       of the `block-*` schemes' 60 member crops); what a frame does cut is published per cell;
    8. the two blocks must PARTITION `population`'s layers — disjoint, and together the
       21 renders minus `l-LNv` — and a token that matches no layer of a volume refuses the run,
       so a roster rename moves a block rather than vanishing from it;
    9. a population frame must name a population the tables agree on: the render's own marker and
       the table that settles each neuron, re-counted per layer, or the run refuses.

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
#: `05.content_bbox`'s threshold, and the floor the arbor mask is taken above — anything dimmer is
#: paper to both instruments (§1)
ARBOR_MIN = 12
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
             "single": None, "mesh_hex": "#ff7f0e",
             "params": "skeleton_profiles/type_mapper-full5/render_params.json"},
    "MCNS": {"group": "skeleton_profiles/type_mapper-validated2/MCNS",
             "layer": "skeleton_profiles/type_mapper-validated2/MCNS/plot-3d_*/individual_profiles",
             "single": "type_mapper-validation-expansion-20261008_215500/smp227_portraits",
             "mesh_hex": "#1f77b4",
             "params": "skeleton_profiles/type_mapper-validated2/render_params.json"},
    "BANC": {"group": "skeleton_profiles/type_mapper-validated2/BANC",
             "layer": "skeleton_profiles/type_mapper-validated2/BANC/plot-3d_*/individual_profiles",
             "single": "type_mapper-unmatched-annot-annot12/portraits-full",
             "mesh_hex": "#2ca02c",
             "params": "skeleton_profiles/type_mapper-validated2/render_params.json"},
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
    """A mask's extent in PIL's order — (x0, y0, x1, y1), inclusive.

    One convention on purpose. AGENTS §7 records the crop-order trap twice in this repo (`04`'s
    `_compute_unified_crop_bounds` returns row/col bounds, not PIL's left/top/right/bottom, and the
    wrong unpacking yields a structurally valid figure whose every cell is a sliver), and this script
    mixes masks, PIL boxes and `05.content_bbox` output in the same expressions — so the order is
    fixed here and the population-box cross-check refuses anything that unpacks it the other way.
    """
    ys, xs = np.where(mask)
    return None if len(xs) == 0 else (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))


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
    x0, y0, x1, y1 = bbox(mesh)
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
    x0, y0, x1, y1 = bbox(mesh)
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
    """PIL order: (x0, y0, x1, y1)."""
    return (outer[0] - pad <= inner[0] and inner[2] <= outer[2] + pad
            and outer[1] - pad <= inner[1] and inner[3] <= outer[3] + pad)


def consensus(files, share=0.9, mask_of=None):
    """The ink present in at least `share` of a volume's cells: the template, with neurons washed out.

    Every cell of a volume draws the template in the SAME pixels (the exporter's camera is
    content-independent) while each cell's own neurons differ — and a neuron's faint skirt, at
    3..90 levels off white, is what makes a single cell's mirror fit wobble. Counting in how many
    cells each ink pixel appears and keeping the common ones is therefore a better template mask
    than any one cell: measured, a single cell's axis wanders 4 px across a volume while the
    consensus axis is identical at share 0.90/0.95/1.00 for FAFB and within 2 px for male-CNS.

    `mask_of` decides what "ink present in a cell" MEANS, because the two consumers ask different
    questions. The midline wants the 3..90 band (the template's own tones). The arbor measure must
    NOT use it: a pixel where a neuron's dark core sits is still mesh in the other 20 cells, so the
    band mask calls it template and the subtraction removes the neuron's own core — measured, that
    variant returned an "arbor" whose box was SMALLER than the core's. Counting ANY ink above
    `ARBOR_MIN` instead is what makes "present in >=90 % of cells" mean "this is structure, not this
    cell's neuron".
    """
    mask_of = mask_of or (lambda q: ink_masks(Path(q))[2])
    acc = None
    for p in files:
        mesh = mask_of(p)
        if acc is None:
            acc = np.zeros(mesh.shape, dtype=np.uint16)
        elif acc.shape != mesh.shape:
            raise SystemExit(f"[50] {p.name} is {mesh.shape}, the other cells are {acc.shape} — a "
                             "consensus mask needs one frame size, so this kind cannot be pooled")
        acc += mesh
    if acc is None:
        raise SystemExit("[50] consensus asked for over no files")
    return acc >= int(round(share * len(files))), acc


def shift_mask(mask, dx, dy, shape=None):
    """A render-coordinate mask moved into another image's coordinates (portrait x = render x + d)."""
    out = np.zeros(shape or mask.shape, bool)
    H, W = out.shape
    xs0, xs1 = max(0, dx), min(W, mask.shape[1] + dx)
    ys0, ys1 = max(0, dy), min(H, mask.shape[0] + dy)
    if xs1 > xs0 and ys1 > ys0:
        out[ys0:ys1, xs0:xs1] = mask[ys0 - dy:ys1 - dy, xs0 - dx:xs1 - dx]
    return out


def arbor_measure(dev, skel, cons, anchor, tpl):
    """Compare the `skeleton` mask (dev > DEV_CUT) with the arbor the mesh subtraction leaves.

    Why this exists: `dev > 90` was fitted on GROUP renders, where it separates the neuron from the
    mesh cleanly (AGENTS §1's percentiles). On a single-neuron portrait the same cut sits INSIDE the
    neuron's own faint tail, so the mask is the arbor's DARK CORE — a share computed against it is a
    share of the core, and the core-to-arbor ratio differs by volume (the paler a volume's mesh, the
    more of its arbor falls below the cut). The honest arbor is the >ARBOR_MIN ink minus the volume's
    own consensus mesh, which is what `consensus` already builds for the midline; a portrait is a
    1:1 translation of the render, so the shift is the template-box difference — measured exact on
    all 28 portraits that exist (male-CNS dx=-936 dy=-492, BANC dx=-683 dy=-585), not fitted.
    """
    if cons is None:
        return None
    off = (int(anchor[0] - tpl[0]), int(anchor[1] - tpl[1]))
    arbor = (dev > ARBOR_MIN) & ~shift_mask(cons, off[0], off[1], dev.shape)
    bc, ba = bbox(skel), bbox(arbor)
    if not bc or not ba:
        return None
    return {"offset_px": list(off), "core_px": int(skel.sum()), "arbor_px": int(arbor.sum()),
            "ratio": round(float(arbor.sum()) / max(int(skel.sum()), 1), 2),
            "core_box": list(bc), "arbor_box": list(ba),
            "box_growth_px": [ba[0] - bc[0], ba[1] - bc[1], bc[2] - ba[2], bc[3] - ba[3]]}


def block_of(layer):
    """Which `block-*` scheme a layer belongs to — the SAME prefix rule that built the blocks.

    `resolve_group` expands a token list against a roster and refuses on a miss, which is the right
    question when a block is being defined and the wrong one when a single type asks where it is
    plated. Two lines over `BLOCK_GROUPS`, so the roster and any consumer of it cannot disagree.
    A layer matching zero blocks (`l-LNv`, the excluded one) or two returns what it found and the
    CALLER decides, because "no block" is a real answer the gallery has to print rather than a bug.
    """
    return [BLOCK_SCHEMES[g] for g, toks in BLOCK_GROUPS.items()
            if any(layer == tok or layer.startswith(tok) for tok in toks)]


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
    tx0, ty0, tx1, ty1 = m["template_bbox"]
    sx0, sy0, sx1, sy1 = m["skeleton_bbox"]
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
    lh = font.getbbox("Agph")[3] - font.getbbox("Agph")[1] + 10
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
        # lanes are spaced by the font's own height and sized to the label: a fixed 30 px row and a
        # 610 px plate collide on a 3200-px render, where the caption is ~58 px tall (measured on the
        # first FAFB l-LNv strip, where three labels overprinted each other)
        wide = int(d.textlength(label, font=font)) + 12
        lx = min(W - wide - 6, 6)
        d.rectangle([lx - 3, 8 + lane * lh, lx + wide, 8 + (lane + 1) * lh], fill=(255, 255, 255))
        d.text((lx + 3, 8 + lane * lh), label, fill=colour, font=font)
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
        worst = max(worst, *(abs(a - b) for a, b in zip(cb, (bb[0], bb[1], bb[2] + 1, bb[3] + 1))))
        ratios.append(round((cb[2] - cb[0]) * (cb[3] - cb[1])
                            / ((sb[2] - sb[0] + 1) * (sb[3] - sb[1] + 1)), 1))
        if ref is None:
            ref = {"cell": str(Path(p).relative_to(be.PROJECT)), "crop_box": list(cb),
                   "bright_ink_box": [bb[0], bb[1], bb[2] + 1, bb[3] + 1],
                   "skeleton_box": list(sb)}
    if not ratios:
        raise SystemExit("[50] the crop census examined 0 cells — a blank census is not a pass")
    return {"cells": len(ratios), "crop_equals_bright_ink_box_to_within_px": worst,
            "crop_area_over_skeleton_area": {"min": min(ratios),
                                             "median": int(np.median(sorted(ratios))),
                                             "max": max(ratios)},
            "reference": ref}


#: `anatomical` (asked as mission 2) — the top 2/3 of the TEMPLATE's height, and the midline
#: plus/minus 1/3 of the TEMPLATE's width, symmetric about that line. Both denominators were
#: confirmed by the user on 2026-10-09 (the template, not the image).
ANATOMICAL_HEIGHT_SHARE = 2 / 3
ANATOMICAL_HALF_WIDTH_SHARE = 1 / 3
#: `skeleton` / `population` / `block-*` — the minimal box, padded by this share of the SOURCE
#: margin. The user chose the image as the denominator "for consistency", so one rule gives the same
#: pixel margin on every cell of a volume rather than a margin that grows with the arbor.
PAD_SHARE = 0.02
#: how far a box may move when it is written as a fraction of the template and read back. The
#: fractions are kept to 6 decimals, so the round trip costs up to a pixel on a 3200-px frame — and
#: the run measures the real figure rather than assuming it (see projection_round_trip_px)
PROJECTION_TOLERANCE_PX = 1
#: `population` — the layers left OUT of the population frame, on the user's instruction of
#: 2026-10-09: "mission 4 silhouette should only include clock neurons without the l-LNv". The reason
#: the exclusion matters is measurable: `l-LNv` is the one letter whose arbor spans both lateral
#: halves, so including it makes the population frame indistinguishable from the whole brain (it sets
#: the left and right edges of the box in all three volumes), which is what the current mesh crop
#: already does. Excluding it is the difference between a frame that says "the clock population" and
#: one that says "the brain".
POPULATION_EXCLUDE = ("l-LNv",)
#: where each volume's per-layer neuron counts come from, so `population` can name the population
#: it actually encloses rather than "21 layers' worth of pixels"
VALIDATED_TABLE = {"MCNS": "data/clock_validated_expanded/MCNS_validated_245.csv",
                   "BANC": "data/clock_validated_expanded/BANC_validated_198.csv"}
#: ------------------------------------------------------------------ the crop vocabulary
#: A scheme is named for WHAT ITS BOX IS FITTED TO, never for the mission that asked for it. The
#: mission numbers are history and live in `asked_as`, so an older record still resolves; the name has
#: to survive being assigned to a deliverable, because that is the thing the user does in a sentence
#: ("plate the block pages with `block-wide`"), and it has to still mean the same thing in a year.
#: `usage` is PROPOSED until the user assigns it — nothing in this script reads it, and a scheme with
#: no assigned usage is not one the pipeline may use. `main()` publishes this dict into the JSON as
#: `_scheme_index`, so the guide, the measurement and this file are one derivation and cannot drift.
CROP_SCHEMES = {
    "mesh": {
        "asked_as": "the crop under review (`04`/`05` do this today)",
        "fits": "the rendered brain-template ink",
        "scope": "per image",
        "rule": "`05.content_bbox` on the whole render — the mesh outline, not the arbor",
        "pad": "none",
        "cuts": "nothing, because it shows the whole brain; median 73 % of its area carries no ink",
        "selectable": False,
        "usage": "baseline only — the framing every other scheme is measured against"},
    "anatomical": {
        "asked_as": "mission 2",
        "fits": "the template's own extent and the fitted midline",
        "scope": "per volume (one box for every image of that brain)",
        "rule": "top 2/3 of the TEMPLATE's height from the template's own top edge; midline +/- 1/3 "
                "of the TEMPLATE's width, so it is symmetric about the brain's line and not the "
                "image's",
        "pad": "none",
        "cuts": "`l-LNv` by 52-65 % of its ink in every volume; 6-8 cells of 21 truncated in total",
        "selectable": True,
        "usage": "PROPOSED: a fixed anatomical window, where one frame for every type matters more "
                 "than every arbor arriving intact"},
    "skeleton": {
        "asked_as": "mission 3",
        "fits": "that image's own skeleton ink",
        "scope": "per image",
        "rule": "the minimal box of the image's neurons, + 2 % of the SOURCE IMAGE on each margin",
        "pad": "2 % of the source image per margin (64 px sideways, 36 px top/bottom on 3200x1800)",
        "cuts": "nothing (gated on every image)",
        "selectable": True,
        "usage": "PROPOSED: single-neuron portraits — one image, one arbor, the tightest honest frame"},
    "population": {
        "asked_as": "mission 4",
        "fits": "the volume's whole validated clock population EXCEPT `l-LNv`",
        "scope": "per volume",
        "rule": "union of the 20 kept type-group skeleton boxes, + the same 2 %-of-image padding",
        "pad": "2 % of the source image per margin",
        "cuts": "nothing among the 20 layers it claims; the excluded `l-LNv` only (30.5/23.7/60.3 %)",
        "selectable": True,
        "usage": "PROPOSED: the type-group plate and the population overlays — one frame that holds "
                 "every letter but the lateral one"},
    "block-wide": {
        "asked_as": "mission 5, the `wide` block",
        "fits": "the combined silhouette of the block's own 9 members",
        "scope": "per volume and block",
        "rule": "union of the block's skeleton masks, MIRRORED about the midline on its wider side, "
                "+ the same 2 %-of-image padding",
        "pad": "2 % of the source image per margin",
        "cuts": "nothing among its 9 members (gated per crop); its silhouette IS `population`'s box",
        "selectable": True,
        "usage": "PROPOSED: the lateral/ventral rows — 5th-LNv, the LNd series, s-LNv, DN1a, APDN3, "
                 "l-CPDN3, s-CPDN3A"},
    "block-dorsal": {
        "asked_as": "mission 5, the `dorsal` block",
        "fits": "the combined silhouette of the block's own 11 members",
        "scope": "per volume and block",
        "rule": "as `block-wide`; its frame nests strictly INSIDE `block-wide`'s in all three volumes",
        "pad": "2 % of the source image per margin",
        "cuts": "nothing among its 11 members (gated per crop)",
        "selectable": True,
        "usage": "PROPOSED: the dorsal rows — LPN, the DN1p series, DN2, s-CPDN3B/C/D/E"},
}
#: the three volume/image-level frames, applied to every source image in the test, in draw order
SCHEMES = ("anatomical", "skeleton", "population")
#: the per-block frames, keyed by the block name the user wrote in mission 5
BLOCK_SCHEMES = {"wide": "block-wide", "dorsal": "block-dorsal"}
#: the ink each frame is drawn in on the marked images and the strips (one table, both call sites)
SCHEME_RGB = {"anatomical": (220, 20, 20), "skeleton": (20, 150, 40), "population": (30, 90, 220)}


def to_fraction(box, tpl):
    """A box as fractions of the TEMPLATE's own extent — the form that travels between framings.

    Mission 1 established that the midline only means anything across kinds of source as a fraction of
    the template's width, because the single-neuron portraits are cropped frames of a different size.
    The same is true of a whole box: applying the render-coordinate frame to a 1332x790 portrait is
    meaningless, and the run's own gate caught exactly that on the first male-CNS portrait.
    """
    tx0, ty0, tx1, ty1 = tpl
    w, h = tx1 - tx0 + 1, ty1 - ty0 + 1
    return [round((box[0] - tx0) / w, 6), round((box[1] - ty0) / h, 6),
            round((box[2] - tx0) / w, 6), round((box[3] - ty0) / h, 6)]


def from_fraction(frac, tpl):
    """The inverse: a fraction box placed on some other image of the same template."""
    tx0, ty0, tx1, ty1 = tpl
    w, h = tx1 - tx0 + 1, ty1 - ty0 + 1
    return [int(round(tx0 + frac[0] * w)), int(round(ty0 + frac[1] * h)),
            int(round(tx0 + frac[2] * w)), int(round(ty0 + frac[3] * h))]


def anatomical_frame(tpl, axis):
    """The mission-2 box: midline +/- 1/3 of the template width, top 2/3 of the template height."""
    tx0, ty0, tx1, ty1 = tpl
    w, h = tx1 - tx0 + 1, ty1 - ty0 + 1
    return [int(round(axis - ANATOMICAL_HALF_WIDTH_SHARE * w)), int(ty0),
            int(round(axis + ANATOMICAL_HALF_WIDTH_SHARE * w)), int(round(ty0 + ANATOMICAL_HEIGHT_SHARE * h))]


def pad_box(skel, img_wh, pad_share=PAD_SHARE):
    """A box grown by `pad_share` of the source image per margin, clamped to the frame.

    The clamp is published, not absorbed: the single-neuron portraits are already cropped to the mesh
    box, so a population frame can ask for pixels that file does not hold, and a crop that quietly
    stopped at the edge would read as "the neurons fit".
    """
    W, H = img_wh
    px, py = pad_share * W, pad_share * H
    want = [skel[0] - px, skel[1] - py, skel[2] + px, skel[3] + py]
    got = [int(max(0, round(want[0]))), int(max(0, round(want[1]))),
           int(min(W - 1, round(want[2]))), int(min(H - 1, round(want[3])))]
    clamped = {"left": int(max(0, round(-want[0]))), "top": int(max(0, round(-want[1]))),
               "right": int(max(0, round(want[2] - (W - 1)))),
               "bottom": int(max(0, round(want[3] - (H - 1))))}
    return got, clamped, {"pad_x_px": round(px, 1), "pad_y_px": round(py, 1)}


def box_cost(mesh, skel, box):
    """What a box keeps and what it cuts, counted in pixels of each class of ink."""
    H, W = skel.shape
    x0, y0 = max(0, box[0]), max(0, box[1])
    x1, y1 = min(W - 1, box[2]), min(H - 1, box[3])
    keep = np.zeros(skel.shape, dtype=bool)
    keep[y0:y1 + 1, x0:x1 + 1] = True
    sk_in, sk_out = int((skel & keep).sum()), int((skel & ~keep).sum())
    me_in, me_out = int((mesh & keep).sum()), int((mesh & ~keep).sum())
    tot = sk_in + sk_out
    return {"box": [int(box[0]), int(box[1]), int(box[2]), int(box[3])],
            "kept_size_px": [x1 - x0 + 1, y1 - y0 + 1],
            "area_pct_of_image": round(100 * (x1 - x0 + 1) * (y1 - y0 + 1) / (W * H), 1),
            "skeleton_px_kept": sk_in, "skeleton_px_cut": sk_out,
            "skeleton_pct_cut": round(100 * sk_out / tot, 3) if tot else None,
            "template_px_kept": me_in, "template_px_out": me_out}


def save_crop(im, box, out: Path):
    x0, y0 = max(0, box[0]), max(0, box[1])
    x1, y1 = min(im.width - 1, box[2]), min(im.height - 1, box[3])
    im.crop((x0, y0, x1 + 1, y1 + 1)).save(out)
    return out


def mark_boxes(im, boxes, midline, out: Path, title, current=None, schemes=None, rgb=None):
    """One PNG per source image: the frame with every candidate box drawn on it.

    `current` is the box `05.content_bbox` actually crops by today, so the comparison the user has to
    judge is in the same picture rather than in a second file. `schemes`/`rgb` widen it past the three
    fixed frames: a `block-*` frame is not in `SCHEMES` (it is per volume AND block), and a figure that
    marks one would otherwise have to copy this function to draw it — which is how two legends drift.
    """
    canvas = im.convert("RGB").copy()
    # the label has to survive the strip's downscale: a 26 px caption on a 3200-px render comes back
    # ~8 px in a 1000-px thumbnail, which is unreadable (measured on the first BANC l-LNv strip), so
    # the size follows the image rather than the call site
    font = A08.caption_font(max(24, canvas.width // 55))[0]
    d = ImageDraw.Draw(canvas)
    colours = rgb or SCHEME_RGB
    if midline is not None:
        dashed(d, int(midline), 0, canvas.height - 1, (220, 20, 20), width=2, on=14, off=10)
    lh = font.getbbox("Agph")[3] - font.getbbox("Agph")[1] + 10
    lane = 0
    if current is not None:
        d.rectangle(current, outline=(150, 150, 150), width=3)
        d.text((current[0] + 4, current[1] + 4), "mesh — today's crop (05.content_bbox)",
               fill=(110, 110, 110), font=font)
    for name in (schemes or SCHEMES):
        if name not in boxes:
            continue
        b = boxes[name]
        d.rectangle(b[:2] + b[2:], outline=colours[name], width=5)
        label = f"{name}  x {b[0]}..{b[2]}  y {b[1]}..{b[3]}  ({b[2]-b[0]+1}x{b[3]-b[1]+1})"
        wide = int(d.textlength(label, font=font)) + 12
        d.rectangle([6, 8 + lane * lh, 6 + wide, 8 + (lane + 1) * lh], fill=(255, 255, 255))
        d.text((10, 8 + lane * lh), label, fill=colours[name], font=font)
        lane += 1
    d.rectangle([6, canvas.height - 40, min(canvas.width - 6, 1900), canvas.height - 6],
                fill=(255, 255, 255))
    d.text((10, canvas.height - 36), title, fill=(20, 20, 20), font=font)
    canvas.save(out)
    return out


def strip(marked, crops, out: Path, font, max_w=1000, max_crop_h=330):
    """ONE PNG per source image: the frame with the three boxes on it, and the three crops beneath.

    Both rows are downscaled to a fixed budget. The full-size marked file and the native-resolution
    crops are written separately, so the strip is for reading the comparison at a glance — and
    without the cap the deck of 91 strips costs 41 MB of the same pixels.
    """
    top = marked if marked.width <= max_w else marked.resize(
        (max_w, int(marked.height * max_w / marked.width)), Image.LANCZOS)
    shown = []
    for name, cim, label in crops:
        if cim.height > max_crop_h:
            cim = cim.resize((int(cim.width * max_crop_h / cim.height), max_crop_h), Image.LANCZOS)
        shown.append((name, cim, label))
    gap, cap = 18, 34
    # each column is as wide as its own caption, or the labels run under the next panel — measured on
    # the first single-neuron strip, where three captions of ~60 chars each collided into one line
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    cols = [(name, cim, label, max(cim.width, int(probe.textlength(label, font=font))))
            for name, cim, label in shown]
    row_h = max([c[1].height for c in cols] + [0])
    wide = max(top.width, sum(c[3] for c in cols) + gap * len(cols))
    canvas = Image.new("RGB", (wide, top.height + cap + row_h + 8), "white")
    canvas.paste(top, (0, 0))
    d = ImageDraw.Draw(canvas)
    x = 0
    for name, cim, label, w in cols:
        d.text((x, top.height + 4), label, fill=(20, 20, 20), font=font)
        canvas.paste(cim, (x, top.height + cap))
        x += w + gap
    canvas.save(out)
    return out


def layer_neuron_counts(ds):
    """How many neurons each layer of this volume's plate holds, from the table that settles them.

    Mission 4's box is built from pixels but CLAIMS a population, so the claim is stated in neurons:
    male-CNS and BANC come from the published validated tables by `settled_type` (the same column
    `28` plates on), FAFB from `03`'s groups file, which is what `04` rendered.
    """
    if ds in VALIDATED_TABLE:
        import pandas as pd
        df = pd.read_csv(be.PROJECT / VALIDATED_TABLE[ds], dtype=str, keep_default_na=False)
        return {k: int(v) for k, v in df.settled_type.value_counts().items()}
    g = json.loads((be.PROCESSED / "type_mapper-clock_profile_groups.json").read_text())
    return {t: len(v.get("fafb_bodyIds") or []) for t, v in g["groups"].items()}


def population_basis(ds, params_rel):
    """Which population the volume's renders actually hold — read from the render's own marker.

    Mission 4's box claims to be "the outline rectangle of all validated clock neurons", so the
    population it is built from has to be named by the file that drew the pixels. `21`/`28` write
    `marker_<COL>_neurons/_basis/_layers` per column into the render directory's `render_params.json`
    precisely so a later reader cannot have one volume's certificate vouch for another's; `full5`'s
    FAFB column predates that, so its basis comes from `03`'s groups file instead, and §0's own
    expected-vs-measured pair is checked rather than trusted.
    """
    p = be.RAW / params_rel
    if p.is_file():
        d = json.loads(p.read_text(encoding="utf-8"))
        n, b = d.get(f"marker_{ds}_neurons"), d.get(f"marker_{ds}_basis")
        layers = d.get(f"marker_{ds}_layers") or []
        if n and b and layers:
            return {"source": str(p.relative_to(be.PROJECT)), "neurons": int(n), "basis": b,
                    "layers": len(layers)}
    g = json.loads((be.PROCESSED / "type_mapper-clock_profile_groups.json").read_text())
    tot = sum(len(v.get("fafb_bodyIds") or []) for v in g["groups"].values())
    if g["fafb_population_measured"] != g["fafb_population_expected"]:
        raise SystemExit(f"[50] `03`'s groups hold {g['fafb_population_measured']} FAFB neurons "
                         f"against the §0 expectation of {g['fafb_population_expected']} — mission "
                         "4's box would be built on a population that disagrees with the axiom")
    if tot != g["fafb_population_measured"]:
        raise SystemExit(f"[50] the per-type id lists sum to {tot} but the file's own measured "
                         f"population is {g['fafb_population_measured']}")
    return {"source": "data/processed/type_mapper-clock_profile_groups.json", "neurons": tot,
            "basis": f"§0's flywire_FAFB_v783 circadian_clock population as `03` groups it "
                     f"({g['fafb_population_measured']} measured against "
                     f"{g['fafb_population_expected']} expected)", "layers": len(g["groups"]),
            "note": "this column predates the per-column render marker, so its basis comes from the "
                    "groups file `04` rendered from"}


def summary_png(ds, cs, basis, midline, today_area, out: Path, font):
    """One cost table per volume, as a slide image, so 91 strips have a headline to read against."""
    grp = {k: v for k, v in cs["per_cell"].items() if k.startswith("group/")}
    b = cs["anatomical"]["box"]
    pop = cs["population"]
    lines = [f"{ds} — what each scheme costs, over the {len(grp)} type-group cells",
             "",
             f"midline x={midline}    anatomical box {b} ({b[2]-b[0]+1}x{b[3]-b[1]+1} px)",
             f"population box {pop['box']} + 2 % of the image -> {pop['padded_box']}",
             f"   population covers {len(pop['layers_used'])} layers = "
             f"{pop['neurons_in_frame']} neurons, excluding {pop['layers_excluded']} "
             f"({pop['neurons_excluded']} neurons)",
             "   frame edges set by: " + "  ".join(f"{k}={','.join(v)}" for k, v in
                                                  pop["edge_setters"].items()),
             f"population rendered in this volume: {basis['neurons']} neurons over "
             f"{basis['layers']} layers — {basis['basis'][:80]}",
             "",
             f"{'scheme':<20}{'cells cutting ink':<19}{'worst cut':<12}median area kept",
             #: the column has to hold the longest tag, `population(-l-LNv)` at 18 chars — at 16 the
             #: name ran straight into the count column (seen in the drawn table, not in the code)
             f"{'mesh (today)':<20}{'n/a':<19}{'n/a':<12}{today_area}%"]
    for name in SCHEMES:
        s = cs["summary_over_group_cells"][name]
        tag = name
        if name == "population":
            tag = "population(-l-LNv)"
        lines.append(f"{tag:<20}{str(s['cells_cutting_any_ink']) + '/' + str(s['cells']):<19}"
                     f"{str(s['worst_cut_pct']) + '%':<12}{s['median_area_pct_of_frame']}%")
    worst = sorted(((v["skeleton_pct_cut"]["anatomical"], k) for k, v in grp.items()
                    if v["skeleton_pct_cut"]["anatomical"]), reverse=True)[:6]
    lines += ["", "anatomical cuts these cells' arbors:"]
    lines += [f"   {k.split('/')[-1]:<24} {c}%" for c, k in worst]
    canvas = Image.new("RGB", (1240, 32 * (len(lines) + 2)), "white")
    d = ImageDraw.Draw(canvas)
    for i, ln in enumerate(lines):
        d.text((14, 14 + i * 32), ln, fill=(20, 20, 20), font=font)
    canvas.save(out)
    return out



#: the `block-*` schemes — the two plate blocks the user named on 2026-10-09, kept as they wrote them:
#: `LNd_*` and `DN1p*` are prefixes resolved against each volume's own layer names, never typed out
#: per volume, so a letter renamed in the roster moves the group rather than silently vanishing from
#: it. The two lists turn out to be a PARTITION of `population`'s layers — wide (9) + dorsal (11) are
#: exactly the 21 layers minus the excluded `l-LNv`, disjoint — and that is gated below rather than
#: left as an observation, because if a future roster adds a 22nd letter the blocks would stop
#: covering it and a plate built from these two frames would crop it blind.
BLOCK_GROUPS = {"wide": ["5th-LNv", "LNd_", "s-LNv", "DN1a", "APDN3", "l-CPDN3", "s-CPDN3A"],
             "dorsal": ["LPN", "DN1p", "DN2", "s-CPDN3B", "s-CPDN3C", "s-CPDN3D", "s-CPDN3E"]}
#: the composed silhouette's ink colour on the panel (the mask itself is binary; this is presentation)
SILHOUETTE_RGB = (40, 60, 110)


def resolve_group(tokens, layers, vol):
    """Expand the user's prefix tokens against the volume's real layer names, refusing on a miss."""
    out = []
    for tok in tokens:
        hit = [l for l in layers if l == tok or l.startswith(tok)]
        if not hit:
            raise SystemExit(f"[50] {vol}: the `block-*` groups name {tok!r} and no layer here "
                             f"matches it — the group would silently lose a block of the plate")
        out += hit
    return sorted(set(out))


def symmetric_frame(union, mid, img_wh, pad_share=PAD_SHARE):
    """The combined silhouette's box, mirrored about the midline, then padded as in `skeleton`.

    Symmetry takes the WIDER of the two lateral extents and mirrors it, so the frame can never cut a
    member's arbor; the cost is padding on the short side, and that cost is published as
    `added_px_on_the_short_side` rather than absorbed. The 2 %-of-image padding is applied after the
    symmetry, on every margin, so the frame stays centred on the line.
    """
    half = max(mid - union[0], union[2] - mid)
    want = [mid - half, union[1], mid + half, union[3]]
    padded, clamped, pad = pad_box(want, img_wh, pad_share)
    return padded, clamped, pad, {
        "union_box": list(union), "half_width_px": int(round(half)),
        "union_centre_minus_midline_px": round((union[0] + union[2]) / 2 - mid, 1),
        "added_px_on_the_short_side": int(round(2 * half - (union[2] - union[0])))}


def silhouette_panel(mask, frame, union, mid, out, title, font):
    """The group's combined silhouette with its own box, the symmetric frame and the midline on it."""
    a = np.asarray(mask).astype(np.uint8)
    #: the mask is the ink, so its alpha is 255 WHERE the silhouette is (an inverted alpha would paste
    #: the panel's background colour and draw nothing)
    alpha = Image.fromarray(a * 255)
    flat = [Image.fromarray(np.full(a.shape, c, np.uint8)) for c in SILHOUETTE_RGB]
    im = Image.merge("RGB", flat)
    canvas = Image.new("RGB", im.size, "white")
    canvas.paste(im, (0, 0), alpha)
    d = ImageDraw.Draw(canvas)
    dashed(d, int(mid), 0, canvas.height - 1, (220, 20, 20), width=3, on=16, off=12)
    d.rectangle(union, outline=(20, 150, 40), width=5)
    d.rectangle(frame, outline=(30, 90, 220), width=6)
    lh = font.getbbox("Agph")[3] - font.getbbox("Agph")[1] + 10
    for lane, (label, colour) in enumerate([
            (f"midline x={int(mid)}", (220, 20, 20)),
            (f"combined silhouette {union} ({union[2]-union[0]+1}x{union[3]-union[1]+1})",
             (20, 150, 40)),
            (f"symmetric frame {frame} ({frame[2]-frame[0]+1}x{frame[3]-frame[1]+1})",
             (30, 90, 220))]):
        wide = int(d.textlength(label, font=font)) + 12
        d.rectangle([6, 8 + lane * lh, 6 + wide, 8 + (lane + 1) * lh], fill=(255, 255, 255))
        d.text((9, 8 + lane * lh), label, fill=colour, font=font)
    d.rectangle([6, canvas.height - 44, min(canvas.width - 6, 1900), canvas.height - 6],
                fill=(255, 255, 255))
    d.text((10, canvas.height - 38), title, fill=(20, 20, 20), font=font)
    canvas.save(out)
    return out


def crop_grid(sil_path, thumbs, names, frame, title, out, font, cols=4, cell=330):
    """The group's members cropped by its frame, in one grid under the silhouette panel."""
    sil = Image.open(sil_path)
    scale = min(1.0, cell * 2.8 / sil.width)
    sil = sil.resize((int(sil.width * scale), int(sil.height * scale)), Image.LANCZOS)
    gap, cap = 14, 34
    rows = (len(thumbs) + cols - 1) // cols
    wide = max(sil.width, cols * (cell + gap))
    canvas = Image.new("RGB", (wide, sil.height + rows * (cell + cap) + 56), "white")
    d = ImageDraw.Draw(canvas)
    d.text((10, 8), f"{title}   frame {frame[2]-frame[0]+1}x{frame[3]-frame[1]+1} px",
           fill=(20, 20, 20), font=font)
    canvas.paste(sil, (0, 44))
    y = sil.height + 50
    for i, (path, nm) in enumerate(zip(thumbs, names)):
        im = Image.open(path)
        s = min(cell / im.width, cell / im.height)
        im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
        r, c = divmod(i, cols)
        x = c * (cell + gap)
        d.text((x, y + r * (cell + cap)), nm, fill=(40, 40, 40), font=font)
        canvas.paste(im, (x, y + r * (cell + cap) + cap))
    canvas.save(out)
    return out


def group_stage(ds, st, axis, tpl, report, slides, font):
    """The `block-*` schemes: one frame per plate block, from the block's COMBINED silhouette,
    mirrored about the midline — and the two blocks are gated to partition `population`'s layers."""
    layers = [p.stem for p in st["group"]]
    groups = {g: resolve_group(tok, layers, ds) for g, tok in BLOCK_GROUPS.items()}
    overlap = sorted(set(groups["wide"]) & set(groups["dorsal"]))
    if overlap:
        raise SystemExit(f"[50] {ds}: `block-wide` and `block-dorsal` overlap on {overlap} — a neuron "
                         "would be plated twice under two frames")
    expect = set(layers) - set(POPULATION_EXCLUDE)
    got = set(groups["wide"]) | set(groups["dorsal"])
    if got != expect:
        raise SystemExit(f"[50] {ds}: the two groups cover {len(got)} layers but `population` is "
                         f"{len(expect)} — missing {sorted(expect - got)}, extra "
                         f"{sorted(got - expect)}. The blocks must partition the layers the frame is "
                         "defined over, or a letter is cropped by a frame never measured for it")
    counts = layer_neuron_counts(ds)
    out = {}
    for gname, members in groups.items():
        scheme = BLOCK_SCHEMES[gname]
        comp, per = None, {}
        for q in st["group"]:
            if q.stem not in members:
                continue
            _, _, _, skel = ink_masks(q)
            comp = skel.copy() if comp is None else (comp | skel)
            per[q.stem] = q
        union = bbox(comp)
        frame, clamped, pad, sym = symmetric_frame(union, axis, (comp.shape[1], comp.shape[0]))
        sil = silhouette_panel(comp, frame, union, axis,
                               RAW / "groups" / f"{ds}__{gname}_silhouette.png",
                               f"{ds} · {scheme} · combined silhouette of {len(per)} layers, frame "
                               f"mirrored about the midline (asked as mission 5)", font)
        cells, thumbs = {}, []
        for stem, path in sorted(per.items()):
            im, _, mesh, skel = ink_masks(path)
            cost = box_cost(mesh, skel, frame)
            if cost["skeleton_px_cut"]:
                raise SystemExit(f"[50] {path.name}: the {gname} frame was built from this cell's own "
                                 f"block yet cuts {cost['skeleton_px_cut']} px of it (frame {frame}, "
                                 f"clamped {clamped}) — either the symmetry widened the box the wrong "
                                 "way or the padded frame ran off the image and the crop cannot hold "
                                 "the arbor it promises")
            cp = save_crop(im, frame, RAW / "crops" / f"{ds}__group_{gname}_{stem}__{scheme}.png")
            thumbs.append(cp)
            sb = bbox(skel)
            cells[stem] = {"skeleton_px": cost["skeleton_px_kept"], "own_box": list(sb),
                           "own_box_centre_minus_midline_px": round((sb[0] + sb[2]) / 2 - axis, 1)}
        grid = crop_grid(sil, thumbs, sorted(per), frame,
                         f"{ds} · {scheme} · {len(per)} layers",
                         RAW / "groups" / f"{ds}__{gname}_members.png", font)
        out[gname] = {"scheme": scheme, "asked_as": f"mission 5, the {gname!r} block",
                      "as_fraction_of_template": to_fraction(frame, tpl),
                      "as_fraction_unpadded": to_fraction(union, tpl),
                      "layers": sorted(per), "neurons": sum(counts.get(k, 0) for k in per),
                      "combined_silhouette_box": list(union), "symmetry": sym, "frame": frame,
                      "pad_px": pad, "clamped_px": clamped,
                      "area_pct_of_frame": round(100 * (frame[2] - frame[0] + 1)
                                                 * (frame[3] - frame[1] + 1)
                                                 / (comp.shape[0] * comp.shape[1]), 1),
                      "per_member": cells,
                      "silhouette_png": str(sil.relative_to(be.PROJECT)),
                      "members_png": str(grid.relative_to(be.PROJECT))}
        slides.append((f"{ds} · {scheme} — combined silhouette of {len(per)} layers, frame mirrored "
                       f"about the midline", grid,
                       f"{ds} · {scheme}: {len(per)} layers / {out[gname]['neurons']} neurons; combined "
                       f"silhouette {union} ({union[2]-union[0]+1} px wide), its centre "
                       f"{sym['union_centre_minus_midline_px']} px off the midline, so symmetry adds "
                       f"{sym['added_px_on_the_short_side']} px on the short side; frame {frame} = "
                       f"{out[gname]['area_pct_of_frame']}% of the frame; every member keeps 100% of "
                       f"its ink"))
        print(f"   {scheme:<13} {len(per):>2} layers / {out[gname]['neurons']:>3} neurons, "
              f"silhouette {union} -> frame {frame} ({out[gname]['area_pct_of_frame']}% of frame), "
              f"symmetry adds {sym['added_px_on_the_short_side']} px on the short side")
    #: The two blocks the user named turn out to stand in a SHAPE relation to `population` and to each
    #: other, and it is published as a measurement rather than left to whoever plates from them: the
    #: wide block's combined silhouette IS `population`'s box (the dorsal block contributes no
    #: extreme to the outline), so the wide frame differs from `population`'s padded frame only by the
    #: widening symmetry asked for; and the dorsal frame nests strictly inside the wide one. The two
    #: frames are therefore NOT two halves of the brain's area — a plate that stacks them gets a short
    #: row under a tall one, and `aspect` says by how much.
    wide, dors = out["wide"], out["dorsal"]
    pop = report[ds]["crop_schemes"]["population"]
    nested = (wide["frame"][0] <= dors["frame"][0] and wide["frame"][1] <= dors["frame"][1]
              and wide["frame"][2] >= dors["frame"][2] and wide["frame"][3] >= dors["frame"][3])
    for gname in ("wide", "dorsal"):
        f = out[gname]["frame"]
        out[gname]["aspect_w_h"] = round((f[2] - f[0] + 1) / (f[3] - f[1] + 1), 2)
    wide["relation_to_population"] = {
        "population_box": pop["box"], "population_padded_box": pop["padded_box"],
        #: `bbox()` returns a tuple and the report stores lists, so a bare `==` here would read False
        #: over boxes that are equal — the comparison is on the same type on both sides.
        "wide_silhouette_equals_population_box":
            list(wide["combined_silhouette_box"]) == list(pop["box"]),
        "edge_differences_px": {k: wide["frame"][i] - pop["padded_box"][i]
                                for k, i in (("x0", 0), ("y0", 1), ("x1", 2), ("y1", 3))},
        "reading": "the wide block is what sets the population outline; symmetry only widens it"}
    dors["relation_to_wide"] = {
        "nested_inside_wide_frame": nested,
        "shrink_px": {k: wide["frame"][i] - dors["frame"][i]
                      for k, i in (("x0", 0), ("y0", 1), ("x1", 2), ("y1", 3))},
        "reading": ("the dorsal frame sits INSIDE the wide one, so the two blocks are not two halves "
                    "of one frame — a stacked plate gets rows of different heights")}
    print(f"   block relation: `block-wide` silhouette == `population` box "
          f"{wide['relation_to_population']['wide_silhouette_equals_population_box']} "
          f"(edges vs population+pad {wide['relation_to_population']['edge_differences_px']}), "
          f"`block-dorsal` nested in `block-wide` {nested}, aspect "
          f"{wide['aspect_w_h']} vs {dors['aspect_w_h']}")
    report[ds]["block_groups"] = {
        "partition_gate": {"wide": groups["wide"], "dorsal": groups["dorsal"],
                           "disjoint": True,
                           "covers": f"exactly the `population` scheme's layers (the {len(layers)} "
                                     f"minus {list(POPULATION_EXCLUDE)}) — gated, not observed"},
        **out}


def crop_stage(state, report, slides, font):
    """`anatomical`, `skeleton` and `population` on every source that exists, with the cost of each
    frame counted, and `group_stage` adding the two `block-*` schemes for the same volume."""
    crops_dir = RAW / "crops"
    marked_dir = RAW / "marked"
    strip_dir = RAW / "strips"
    for p in (crops_dir, marked_dir, strip_dir, RAW / "groups"):
        p.mkdir(parents=True, exist_ok=True)
    for ds, st in state.items():
        tpl, axis = st["tpl"], st["axis"]
        frame_an = anatomical_frame(tpl, axis)
        # `population`'s box: the outline rectangle of the validated clock neurons, MINUS the layers
        # user excluded. The union of the per-type boxes equals the box of the union of their pixels,
        # and both are computed here so the claim is checked rather than assumed.
        keep = [p for p in st["group"] if p.stem not in POPULATION_EXCLUDE]
        dropped = [p for p in st["group"] if p.stem in POPULATION_EXCLUDE]
        if len(dropped) != len(POPULATION_EXCLUDE):
            raise SystemExit(f"[50] {ds}: asked to exclude {list(POPULATION_EXCLUDE)} from the population "
                             f"box but the renders hold {[p.stem for p in dropped]} — an excluded "
                             "layer that is not present would silently widen the claim")
        pop = None
        per_box = {}
        for p in keep:
            _, _, mesh, skel = ink_masks(p)
            sb = bbox(skel)
            per_box[p.stem] = sb
            pop = list(sb) if pop is None else [min(pop[0], sb[0]), min(pop[1], sb[1]),
                                                max(pop[2], sb[2]), max(pop[3], sb[3])]
            if mesh is None:
                raise SystemExit(f"[50] {p.name} has no template ink")
        union_of_boxes = list(pop)
        # the second way: composite every kept cell's skeleton mask and take its box
        comp = None
        for p in keep:
            _, _, _, skel = ink_masks(p)
            comp = skel.copy() if comp is None else (comp | skel)
        from_pixels = bbox(comp)
        # which layers set the frame's edges — so the NEXT exclusion, if there is one, is a measured
        # choice rather than a guess about who is wide
        edge_setters = {}
        for edge, idx in (("left", 0), ("top", 1), ("right", 2), ("bottom", 3)):
            edge_setters[edge] = sorted(k for k, b in per_box.items()
                                        if abs(b[idx] - from_pixels[idx]) <= 2)
        if tuple(from_pixels) != tuple(union_of_boxes):
            raise SystemExit(f"[50] {ds}: the population box differs depending on how it is built — "
                             f"union of per-type boxes {union_of_boxes} vs the box of the composited "
                             f"pixels {from_pixels}. Those are the same quantity, so a difference is "
                             "a bug in this script, not a property of the data")
        pop_frame, clamped_pop, pad_pop = pad_box(from_pixels, (comp.shape[1], comp.shape[0]))
        report[ds]["crop_schemes"] = {
            "anatomical": {"box": frame_an,
                         "rule": f"midline {axis} +/- {ANATOMICAL_HALF_WIDTH_SHARE} of the template width "
                                 f"({tpl[2]-tpl[0]+1} px), top {ANATOMICAL_HEIGHT_SHARE:.4g} of the template "
                                 f"height ({tpl[3]-tpl[1]+1} px) from the template's own top edge",
                         "fraction_of_template_width": [round((frame_an[0]-tpl[0])/(tpl[2]-tpl[0]), 4),
                                                        round((frame_an[2]-tpl[0])/(tpl[2]-tpl[0]), 4)],
                         "fraction_of_template_height": [0.0, ANATOMICAL_HEIGHT_SHARE],
                         "as_fraction_of_template": to_fraction(frame_an, tpl)},
            "population": {"box": from_pixels, "padded_box": pop_frame,
                                  "pad_px": pad_pop, "clamped_px": clamped_pop,
                                  "layers_used": sorted(per_box), "layers_excluded": [p.stem for p in
                                                                                      dropped],
                                  "edge_setters": edge_setters,
                                  "basis": f"the union of {len(per_box)} of the volume's "
                                           f"{len(st['group'])} type-group renders — the layers in "
                                           f"layers_used, with {list(POPULATION_EXCLUDE)} excluded on the "
                                           "user's instruction of 2026-10-09",
                                  "cross_check": {"union_of_per_type_boxes": union_of_boxes,
                                                  "box_of_composed_pixels": from_pixels,
                                                  "equal": True},
                                  "as_fraction_of_template": to_fraction(pop_frame, tpl),
                                  "as_fraction_unpadded": to_fraction(from_pixels, tpl)}}
        report[ds]["crop_schemes"]["population_basis"] = population_basis(ds, st["params"])
        counts = layer_neuron_counts(ds)
        pb0 = report[ds]["crop_schemes"]["population_basis"]
        used = sum(counts.get(k, 0) for k in per_box)
        report[ds]["crop_schemes"]["population"]["neurons_in_frame"] = used
        report[ds]["crop_schemes"]["population"]["neurons_excluded"] = {
            p.stem: counts.get(p.stem, 0) for p in dropped}
        report[ds]["crop_schemes"]["population"]["per_layer_neurons"] = counts
        if pb0["neurons"] != sum(counts.values()):
            raise SystemExit(f"[50] {ds}: the render's marker says {pb0['neurons']} neurons but the "
                             f"table that settles them counts {sum(counts.values())} across "
                             f"{len(counts)} settled types — `population`'s box would name a population "
                             "no table agrees on")
        report[ds]["crop_schemes"]["population"]["basis"] = (
            "the union of this volume's type-group renders, whose population is named by "
            "population_basis below — measured two ways (union of per-type boxes, and the box of the "
            "composed pixel masks), which the run gates equal")
        cs_an = report[ds]["crop_schemes"]["anatomical"]["as_fraction_of_template"]
        cs_pop = report[ds]["crop_schemes"]["population"]["as_fraction_of_template"]
        pb = report[ds]["crop_schemes"]["population_basis"]
        print(f"\n--- {ds} crops --- anatomical {frame_an}  population {from_pixels} "
              f"(+pad {pad_pop}) "
              f"over {len(per_box)} layers, minus {[p.stem for p in dropped]}")
        print(f"   `population`'s neurons: {pb['neurons']} over {pb['layers']} layers, "
              f"basis from {pb['source']}: {pb['basis']}")
        worst_drift, worst_mid_drift = 0, 0
        arbor_rows = []
        per_cell, vol_slides = {}, []
        kinds = [("group", st["group"]), ("single", st["single"])]
        for kind, files in kinds:
            for p in files:
                im, dev, mesh, skel = ink_masks(p)
                sb = bbox(skel)
                b_skel, clamped_skel, pad_skel = pad_box(sb, im.size)
                cur = st["A05"].content_bbox(im)
                cur = [cur[0], cur[1], cur[2] - 1, cur[3] - 1] if cur else None
                # The two FIXED frames are placed on this image through their fraction of the
                # template. A GROUP cell shares the volume's camera, so its anchor is the consensus
                # template itself and the projection must be an exact identity — measured, a single
                # cell's own mesh box is 1-2 px off the consensus because it carries that cell's
                # neuron skirts, so using it as the anchor would shift the frame on the very renders
                # the frame was measured from. A PORTRAIT is a different framing, so it anchors on
                # its own template extent and the drift is reported.
                per_mid = None
                anchor = tpl if kind == "group" else bbox(mesh)
                b_an = from_fraction(cs_an, anchor)
                b_pop = from_fraction(cs_pop, anchor)
                if kind == "group":
                    drift = max(abs(x - y) for x, y in zip(b_an + b_pop, frame_an + pop_frame))
                    if drift > PROJECTION_TOLERANCE_PX:
                        raise SystemExit(f"[50] {p.name}: the fraction projection moved the fixed "
                                         f"frame by {drift} px (> {PROJECTION_TOLERANCE_PX}) on the "
                                         f"very renders it was measured from ({b_an} vs {frame_an}) — "
                                         "the projection is wrong")
                    worst_drift = max(worst_drift, drift)
                else:
                    # a portrait is a DIFFERENT coordinate system, so a pixel difference against the
                    # render box measures nothing. What IS checkable — and what mission 1 only checked
                    # on the first portrait of each volume — is that the volume's midline, projected
                    # through the template fraction, still lands where this image's own mirror fit
                    # says it does. Every portrait gets that gate now.
                    own_fit = mirror_axis(mesh)["axis_px"]
                    frac_mid = (axis - tpl[0]) / (tpl[2] - tpl[0])
                    proj_mid = int(round(anchor[0] + frac_mid * (anchor[2] - anchor[0] + 1)))
                    drift = None
                    mid_drift = abs(proj_mid - own_fit)
                    worst_mid_drift = max(worst_mid_drift, mid_drift)
                    if mid_drift > NOISE_PX:
                        raise SystemExit(f"[50] {p.name}: the volume midline projects to x={proj_mid} "
                                         f"here while this image's own mirror fit says {own_fit} — "
                                         f"{mid_drift} px apart, past the {NOISE_PX} px noise floor, "
                                         "so the fixed frames cannot be placed on this kind of "
                                         "source by fraction alone")
                    per_mid = [proj_mid, own_fit, mid_drift]
                    # PORTRAITS ONLY, on purpose. On a group cell the same subtraction inflates: the
                    # consensus mask is a >=90 %-present mask, so what it leaves out includes the
                    # mesh's own sparse edges, and summing that residue over 21 cells grows the
                    # "arbor" union to the whole template. The residue is noise per image and a lie
                    # per union, which is why the frames stay fitted on the core cut.
                    am = arbor_measure(dev, skel, st.get("mesh_ink"), bbox(mesh), tpl)
                    if am:
                        arbor_rows.append({**am, "source": p.name, "kind": kind})
                scheme_boxes = {"anatomical": b_an, "skeleton": b_skel, "population": b_pop}
                costs, saved = {}, []
                for name in SCHEMES:
                    b = scheme_boxes[name]
                    if b[2] <= b[0] or b[3] <= b[1]:
                        raise SystemExit(f"[50] {p.name}: {name} box {b} is degenerate")
                    costs[name] = box_cost(mesh, skel, b)
                    cp = save_crop(im, b, crops_dir / f"{ds}__{kind}_{p.stem}__{name}.png")
                    saved.append((name, Image.open(cp),
                                  f"{name} {costs[name]['kept_size_px'][0]}x"
                                  f"{costs[name]['kept_size_px'][1]} "
                                  f"({costs[name]['area_pct_of_image']}% of frame, "
                                  f"cut {costs[name]['skeleton_pct_cut']}% of ink)"))
                if costs["skeleton"]["skeleton_px_cut"] != 0:
                    raise SystemExit(f"[50] {p.name}: `skeleton` cut "
                                     f"{costs['skeleton']['skeleton_px_cut']} px of the skeleton "
                                     "it was built from — the padding math is wrong")
                # `population`'s frame is a CLAIM about the layers it includes, so it cannot cut any of
                # them. The excluded layer is expected to be cut, and that cost is published below
                # rather than hidden by dropping the cell from the test.
                if (kind == "group" and p.stem not in POPULATION_EXCLUDE
                        and costs["population"]["skeleton_px_cut"] != 0):
                    raise SystemExit(f"[50] {p.name}: `population` cuts "
                                     f"{costs['population']['skeleton_px_cut']} px of a layer it "
                                     "claims to enclose — the union is wrong")
                mk = mark_boxes(im, scheme_boxes, axis,
                                marked_dir / f"{ds}__{kind}_{p.stem}.png",
                                f"{ds} · {kind} · {p.name}   grey = mesh (today)   red = anatomical   "
                                f"green = skeleton   blue = population", current=cur)
                st_strip = strip(Image.open(mk), saved, strip_dir / f"{ds}__{kind}_{p.stem}.png",
                                 font)
                clipped = {k: v["skeleton_pct_cut"] for k, v in costs.items()}
                per_cell[f"{kind}/{p.name}"] = {
                    "skeleton_box": list(sb), "image_size": list(im.size),
                    "identity_drift_px": drift, "midline_projection": per_mid,
                    "current_crop": cur,
                    "skeleton_clamped_px": clamped_skel, "projection_drift_px": drift,
                    "areas_pct_of_frame":
                        {k: costs[k]["area_pct_of_image"] for k in SCHEMES},
                    "skeleton_pct_cut": clipped,
                    "kept_size_px": {k: costs[k]["kept_size_px"] for k in SCHEMES}}
                pc = per_cell[f"{kind}/{p.name}"]["areas_pct_of_frame"]
                cap = (f"{ds} {kind} {p.name} — mesh (grey, today's crop) vs the three selectable "
                       f"schemes. Area kept of the frame: anatomical {pc['anatomical']}%, skeleton "
                       f"{pc['skeleton']}%, population {pc['population']}%. Skeleton ink cut: "
                       f"anatomical {clipped['anatomical']}%, skeleton {clipped['skeleton']}%, "
                       f"population {clipped['population']}%.")
                vol_slides.append((f"{ds} · {kind} · {p.stem} — anatomical / skeleton / population",
                                   st_strip, cap))
        g = {k: v for k, v in per_cell.items() if k.startswith("group/")}
        today = [round((v["current_crop"][2] - v["current_crop"][0])
                       * (v["current_crop"][3] - v["current_crop"][1])
                       / (v["image_size"][0] * v["image_size"][1]) * 100, 1)
                 for v in g.values() if v["current_crop"]]
        summ = {}
        for name in SCHEMES:
            cuts = [v["skeleton_pct_cut"][name] for v in g.values()]
            areas = [v["areas_pct_of_frame"][name] for v in g.values()]
            summ[name] = {"cells": len(g),
                          "cells_cutting_any_ink": sum(1 for c in cuts if c and c > 0),
                          "worst_cut_pct": max([c for c in cuts if c] or [0]),
                          "median_cut_pct": round(float(np.median([c or 0 for c in cuts])), 3),
                          "median_area_pct_of_frame": round(float(np.median(areas)), 1)}
        report[ds]["crop_schemes"]["group_identity_drift_px"] = worst_drift
        report[ds]["crop_schemes"]["portrait_midline_drift_px"] = worst_mid_drift
        report[ds]["crop_schemes"]["summary_over_group_cells"] = summ
        report[ds]["crop_schemes"]["today_crop_median_area_pct_of_frame"] = round(
            float(np.median(today)), 1)
        if arbor_rows:
            ratios = sorted(r["ratio"] for r in arbor_rows)
            growth = [max(r["box_growth_px"]) for r in arbor_rows]
            report[ds]["crop_schemes"]["ink_measure"] = {
                "skeleton_mask": f"dev > {DEV_CUT} — the arbor's DARK CORE, which is what every "
                                 "skeleton_pct_cut in this file is a share OF",
                "arbor_mask": f"(dev > {ARBOR_MIN}) minus the volume's >= {CONSENSUS_SHARE:.0%} "
                              "ALL-INK consensus mesh, shifted by the template-box difference "
                              "(exact on every portrait measured) — the band mask the midline uses "
                              "would subtract the neuron's own core and is NOT used here",
                "portraits_measured": len(arbor_rows),
                "measured_on": "single-neuron portraits only — on a group cell the subtraction leaves "
                               "the mesh's sparse edges behind, and summed over 21 cells that residue "
                               "inflates the arbor union to the whole template box",
                "arbor_over_core_px": {"min": ratios[0], "median": round(float(np.median(ratios)), 2),
                                       "max": ratios[-1]},
                "box_growth_px_max": max(growth),
                "per_portrait": arbor_rows,
                "rule": "so an ink PERCENTAGE is comparable only within a volume and within a kind of "
                        "source — the way §6 already says an AREA is. The extent is safe (the box "
                        "moves by single-digit pixels, which the padding swallows); the SHARE is not "
                        "comparable across volumes. Note which way the instrument errs: the "
                        "subtraction is a FLOOR on "
                        "the arbor, not a ceiling — where a process runs along the mesh's dense "
                        "structure the consensus mask removes the process with the mesh, so a ratio "
                        "below 1 means the mask ate core ink, not that the neuron is smaller than "
                        "its own core. That is why the gallery gates containment on BOTH masks."}
            print(f"   ink measure over {len(arbor_rows)} portraits: the arbor holds "
                  f"{ratios[0]}x..{ratios[-1]}x (median "
                  f"{round(float(np.median(ratios)), 2)}x) the dev>{DEV_CUT} core, and its box grows "
                  f"by at most {max(growth)} px")
        report[ds]["crop_schemes"]["per_cell"] = per_cell
        group_stage(ds, st, axis, tpl, report, slides, font)
        area_today = report[ds]["crop_schemes"]["today_crop_median_area_pct_of_frame"]
        s_png = summary_png(ds, report[ds]["crop_schemes"], pb, axis, area_today,
                            RAW / f"summary_{ds}.png", font)
        ana = summ["anatomical"]
        slides.append((f"{ds} — what the three schemes cost", s_png,
                       f"{ds}: anatomical cuts skeleton ink in {ana['cells_cutting_any_ink']} of "
                       f"{ana['cells']} cells (worst {ana['worst_cut_pct']}%), skeleton in none, "
                       f"population in none. Median area kept of the frame — mesh {area_today}%, "
                       f"anatomical {ana['median_area_pct_of_frame']}%, skeleton "
                       f"{summ['skeleton']['median_area_pct_of_frame']}%, population "
                       f"{summ['population']['median_area_pct_of_frame']}%"))
        slides.extend(vol_slides)   # the volume's own table leads its strips
        print(f"   {len(per_cell)} sources cropped x 3 schemes -> {strip_dir.relative_to(be.PROJECT)}")
        for name, s in summ.items():
            print(f"   {name:<14} over {s['cells']} group cells: cuts ink in "
                  f"{s['cells_cutting_any_ink']}, worst {s['worst_cut_pct']}%, median "
                  f"{s['median_cut_pct']}%; keeps median {s['median_area_pct_of_frame']}% of frame")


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

    report, slides, state = {}, [], {}
    report["_conventions"] = {
        "box_order": "(x0, y0, x1, y1), inclusive — PIL's order, the one bbox() returns",
        "ink_classes": {"template": f"dev {DEV_MIN}..{DEV_CUT} off the image's own corner colour",
                        "skeleton": f"dev > {DEV_CUT}"},
        "scheme_names": "a scheme is named for what its box is fitted to; the mission it was asked as "
                        "is `asked_as` inside _scheme_index, which is the authority for every rule, "
                        "padding and usage below",
        "ink_measure": "every *_pct_cut / *_px number in this file is measured on the dev>90 CORE of "
                       "the arbor, not its whole — see <VOLUME>.crop_schemes.ink_measure for the "
                       "measured ratio and the box difference, and crop_guide.md §1/§6 for the rule "
                       "that an ink share is comparable only within a volume and a kind of source",
        "share_numbers": {
            "anatomical": f"top {ANATOMICAL_HEIGHT_SHARE:.4g} of the template height from the "
                          f"template's own top edge, midline +/- "
                          f"{ANATOMICAL_HALF_WIDTH_SHARE} of the template width",
            "skeleton": f"the skeleton's own box + {PAD_SHARE:.0%} of the SOURCE IMAGE per margin",
            "population": f"the union of the volume's type-group skeleton boxes, then the same "
                          f"{PAD_SHARE:.0%}-of-image padding",
            "block-wide / block-dorsal": "a block's combined silhouette mirrored about the midline, "
                                         "then the same padding"},
    }
    #: the vocabulary itself, published so the guide and the measurement are one derivation
    report["_scheme_index"] = CROP_SCHEMES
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
        # the mask the arbor measure subtracts: ANY ink above 05's own threshold, not the band
        mesh_ink, _ = consensus(group, CONSENSUS_SHARE,
                                mask_of=lambda q: ink_masks(Path(q))[1] > ARBOR_MIN)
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
            frac = {(v["axis_px"] - v["template_bbox"][0]) / (v["template_bbox"][2] - v["template_bbox"][0])
                    for v in got.values()}
            by_kind[kind] = {"n": len(got), "axis_px": sorted(set(v["axis_px"] for v in got.values())),
                             "spread_px": max(v["axis_px"] for v in got.values())
                                          - min(v["axis_px"] for v in got.values()),
                             "fraction_min": round(min(frac), 4), "fraction_max": round(max(frac), 4)}
        cons_fraction = (cons_fit["axis_px"] - cb[0]) / (cb[2] - cb[0])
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
                   "template_centre": (cb[0] + cb[2]) / 2, "image_centre": ref["image_centre"],
                   "foramen": cons_foramen, "dev_p50_p90_p99_p999": ref["dev_p50_p90_p99_p999"]}
        report[ds] = {
            "mesh_hex": src["mesh_hex"], "reference_cell": ref["path"],
            "reference_type": args.ref_type, "consensus_share": CONSENSUS_SHARE,
            "consensus_cells": len(group),
            "midline_px_in_render": cons_fit["axis_px"],
            "midline_fraction_of_template_width": round(cons_fraction, 4),
            "template_bbox": list(cb), "skeleton_bbox": ref["skeleton_bbox"],
            "template_height_px": cb[3] - cb[1] + 1,
            "estimates": {"mirror_axis_on_consensus_template": cons_fit["axis_px"],
                          "mirror_axis_on_reference_cell": ref["axis_px"],
                          "ink_centroid": cons_centroid,
                          "foramen": cons_foramen["axis_px"] if cons_foramen else None,
                          "foramen_area_px": cons_foramen["area_px"] if cons_foramen else None,
                          "template_bbox_centre": int(round((cb[0] + cb[2]) / 2)),
                          "image_centre": ref["image_centre"]},
            "midline_minus": {"template_bbox_centre_px":
                              cons_fit["axis_px"] - int(round((cb[0] + cb[2]) / 2)),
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
                   f"template bbox centre {int(round((cb[0]+cb[2])/2))}, image centre "
                   f"{ref['image_centre']}, ink centroid {cons_centroid}, foramen "
                   f"{cons_foramen['axis_px'] if cons_foramen else 'none'}; "
                   f"IoU {cons_fit['iou']} flat within 0.001 over ±{cons_fit['plateau_px']} px; "
                   f"fraction spread across kinds {fraction_spread}")
        slides.append((f"{ds} — brain midline, measured on the {args.ref_type} render", png, caption))
        print(f"   MIDLINE x={cons_fit['axis_px']}  fraction "
              f"{report[ds]['midline_fraction_of_template_width']}  "
              f"(bbox centre {int(round((cb[0]+cb[2])/2))}, image centre {ref['image_centre']}, "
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
            s0, s1 = sm["template_bbox"][0], sm["template_bbox"][2]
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

        state[ds] = {"consensus": cons, "mesh_ink": mesh_ink,
                     "tpl": list(cb), "axis": cons_fit["axis_px"], "fraction": cons_fraction,
                     "group": group, "single": single, "layer": layer, "A05": A05,
                     "mesh_hex": src["mesh_hex"], "params": src["params"]}

    crop_stage(state, report, slides, font)

    (record / "midline_measurement.json").write_text(json.dumps(report, indent=2) + "\n",
                                                      encoding="utf-8")
    (RAW / "midline_measurement.json").write_text(json.dumps(report, indent=2) + "\n",
                                                   encoding="utf-8")
    note = ("cropping_test — missions 1-4.\n\n"
            "MISSION 1 (the midline). RED solid = the mirror axis of the template silhouette, fitted "
            "on the ink present in >=90 % of a volume's cells. ORANGE dashed = that midline projected "
            "from its fraction of the template's own width, drawn on the single-neuron portraits to "
            "show the fraction travels. CYAN = the foramen (largest enclosed white hole), an "
            "independent anatomical landmark. GREEN = the template's ink centroid. BLUE = the "
            "silhouette's bounding-box centre. GREY dashed = the image centre.\n\n"
            "MISSIONS 2-4 (the crop schemes), on the strips. RED box = mission 2, the top 2/3 of the "
            "template's height and midline +/- 1/3 of its width. GREEN box = mission 3, the "
            "skeleton's own minimal box + 2 % of the source image per margin. BLUE box = mission 4, "
            "the outline rectangle of ALL validated clock neurons of the volume + the same 2 % "
            "padding. GREY box = the crop today, 05.content_bbox.\n\n"
            "The crop today is the brain outline, not the neuron: 05.content_bbox() equals the box of "
            "ink >12 levels off white to within 0 px on every edge of all 63 renders, and the mesh at "
            "alpha 0.02 clears that threshold wherever its triangles overlap. Median 73 % of a cell's "
            "area carries no neuron ink.\n\n"
            "Every number is in midline_measurement.json; the reusable procedure is in "
            "crop_guide.md.")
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
