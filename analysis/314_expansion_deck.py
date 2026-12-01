#!/usr/bin/env python
"""314 — assemble the upstream-expansion A4 deck.

Pages
    1. PRW041 pre/post sites, front view: MCNS and FAFB separate columns,
       rows merged / presynaptic-only / postsynaptic-only; GNG mesh purple.
    2. SMP582, same six-image grammar; GNG mesh purple.
    3. PRW041, same scenes as page 1 with the PRW (prow) mesh purple
       instead of GNG (images from analysis/317, suffix _prw).
    4. SMP582, same scenes as page 2 with the PRW mesh purple.
    5. MeVPMe12 contralateral intra-type connections: MCNS and FAFB
       separate columns, rows front / bottom; L orange, R blue.

Inputs
    figures/type_mapper-clock-upstream-expansion/images/*.png
    figures/type_mapper-clock-upstream-expansion/tables/captions.json

Output
    figures/type_mapper-clock-upstream-expansion.pptx
    records/2026-11-19_type_mapper-clock-upstream-expansion/
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

ROOT = be.PROJECT
FIG = ROOT / "figures" / "type_mapper-clock-upstream-expansion"
IMAGES = FIG / "images"
TABLES = FIG / "tables"
DECK = ROOT / "figures" / "type_mapper-clock-upstream-expansion.pptx"
RECORD = ROOT / "records" / "2026-11-19_type_mapper-clock-upstream-expansion"

W, H = 8.2677, 11.6929
NAVY = RGBColor(0x1F, 0x3A, 0x5F)
GRAY = RGBColor(0x55, 0x55, 0x55)
MID = RGBColor(0x88, 0x88, 0x88)
PRE = RGBColor(0xE6, 0x9F, 0x00)
POST = RGBColor(0x00, 0x72, 0xB2)
LCOL = RGBColor(0xCC, 0x79, 0xA7)
RCOL = RGBColor(0x00, 0x9E, 0x73)


def text(slide, value, x, y, w, h, size=8, bold=False,
         color=GRAY, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         font="Arial", italic=False):
    box = slide.shapes.add_textbox(
        Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = 0
    frame.margin_right = 0
    frame.margin_top = 0
    frame.margin_bottom = 0
    frame.vertical_anchor = anchor
    lines = str(value).split("\n")
    for index, line in enumerate(lines):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = align
        paragraph.space_before = Pt(0)
        paragraph.space_after = Pt(0)
        run = paragraph.add_run()
        run.text = line
        run.font.name = font
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = color
    return box


def picture_fit(slide, path: Path, x, y, w, h):
    image = Image.open(path)
    iw, ih = image.size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    left = x + (w - pw) / 2
    top = y + (h - ph) / 2
    slide.shapes.add_picture(
        str(path), Inches(left), Inches(top),
        width=Inches(pw), height=Inches(ph))
    return left, top, pw, ph


def line(slide, x, y, w, h, color, width=0.8):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(x), Inches(y),
        Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.color.rgb = color
    shape.line.width = Pt(width)
    shape.shadow.inherit = False
    return shape


def dot(slide, x, y, d, color, shape=MSO_SHAPE.OVAL):
    marker = slide.shapes.add_shape(
        shape, Inches(x), Inches(y), Inches(d), Inches(d))
    marker.fill.solid()
    marker.fill.fore_color.rgb = color
    marker.line.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    marker.line.width = Pt(0.5)
    marker.shadow.inherit = False
    return marker


def slide_header(slide, title, subtitle, page, title_size=14, total=3):
    text(slide, title, 0.35, 0.22, 7.55, 0.38,
         size=title_size, bold=True, color=NAVY)
    text(slide, subtitle, 0.35, 0.63, 7.55, 0.36,
         size=7, color=GRAY)
    text(slide, f"{page}/{total}", 7.55, 0.98, 0.4, 0.2,
         size=6.5, color=MID, align=PP_ALIGN.RIGHT)


def volume_headers(slide):
    text(slide, "MCNS", 1.45, 1.02, 3.05, 0.24,
         size=9, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    text(slide, "FAFB", 4.75, 1.02, 3.05, 0.24,
         size=9, bold=True, color=NAVY, align=PP_ALIGN.CENTER)


def site_legend(slide, mesh_label="GNG"):
    y = 10.78
    dot(slide, 0.38, y, 0.10, PRE, MSO_SHAPE.DIAMOND)
    text(slide, "presynaptic", 0.54, y - 0.01, 0.95, 0.16,
         size=6.5, color=GRAY)
    dot(slide, 1.40, y, 0.10, POST, MSO_SHAPE.OVAL)
    text(slide, "postsynaptic", 1.56, y - 0.01, 0.95, 0.16,
         size=6.5, color=GRAY)
    line(slide, 2.45, y + 0.04, 0.22, 0.012, RGBColor(0x20, 0x20, 0x20))
    text(slide, "skeleton", 2.73, y - 0.01, 0.65, 0.16,
         size=6.5, color=GRAY)
    line(slide, 3.38, y + 0.04, 0.22, 0.08, RGBColor(0x94, 0x67, 0xBD))
    text(slide, f"{mesh_label} mesh", 3.66, y - 0.01, 0.8, 0.16,
         size=6.5, color=GRAY)


def footer(slide, value=None):
    if value is None:
        value = (
            "Expansion of pages 29-31. All annotated cells of the type; "
            "MCNS and FAFB rendered separately. Source: clock-production; "
            "sites from local FAFB table and NeuPrint male-cns:v1.0."
        )
    text(slide, value, 0.35, 11.28, 7.55, 0.24,
         size=5.5, color=MID)


def site_page(prs, key, page, title, subtitle, captions,
              suffix="", mesh_label="GNG", total=3):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide_header(slide, title, subtitle, page, total=total)
    volume_headers(slide)
    rows = [
        ("merged", "merged\n(pre + post)"),
        ("pre", "presynaptic\nonly"),
        ("post", "postsynaptic\nonly"),
    ]
    y0, step, box_w, box_h = 1.38, 3.05, 3.05, 2.72
    for index, (state, label) in enumerate(rows):
        y = y0 + index * step
        text(slide, label, 0.35, y + 0.95, 1.0, 0.52,
             size=8.5, bold=True, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
        for col, volume in enumerate(("MCNS", "FAFB")):
            path = IMAGES / f"{volume}_{key}_{state}{suffix}.png"
            if not path.exists():
                raise SystemExit(f"[314 GATE FAIL] missing {path}")
            x = 1.45 + col * 3.30
            picture_fit(slide, path, x, y, box_w, box_h)
            cap = captions["part1"][f"{volume}_{key}"]
            if state == "merged":
                tag = f"pre {cap['pre']:,} · post {cap['post']:,}"
            elif state == "pre":
                tag = f"pre {cap['pre']:,}"
            else:
                tag = f"post {cap['post']:,}"
            text(slide, tag, x + 0.02, y + 0.02, box_w - 0.04, 0.16,
                 size=6.5, color=MID)
    site_legend(slide, mesh_label)
    footer(slide)
    return slide


def mevpm_page(prs, captions, page=3, total=3):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide_header(
        slide,
        f"Upstream expansion ({page}/{total}) — MeVPMe12 contralateral connections",
        "Front and bottom; full brain mesh, no VNC; MCNS and FAFB "
        "separate. L skeleton pink, R green; black dots = contralateral "
        "synapses (only).",
        page, title_size=13, total=total,
    )
    volume_headers(slide)
    rows = [("front", "front view", 1.30), ("bottom", "bottom view", 4.55)]
    for state, label, y in rows:
        text(slide, label, 0.35, y + 1.05, 0.85, 0.25,
             size=9, bold=True, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
        for col, volume in enumerate(("MCNS", "FAFB")):
            path = IMAGES / f"{volume}_MeVPMe12_{state}.png"
            if not path.exists():
                raise SystemExit(f"[314 GATE FAIL] missing {path}")
            x = 1.25 + col * 3.45
            left, top, pw, ph = picture_fit(
                slide, path, x, y, 3.35, 2.55)
            cap = captions["part2"][volume]
            summary = (
                f"{cap['n_neurons']} neurons "
                f"({cap['n_L']} L | {cap['n_R']} R) · "
                f"{cap['contra_pairs']} contra pairs / "
                f"{cap['synapses']} synapses"
            )
            text(slide, summary, x + 0.02, top + ph + 0.07, 3.30, 0.20,
                 size=6.2, color=MID)
    y = 9.55
    line(slide, 0.38, y + 0.04, 0.25, 0.018, LCOL)
    text(slide, "L hemisphere", 0.68, y - 0.02, 1.0, 0.16,
         size=6.5, color=GRAY)
    line(slide, 1.72, y + 0.04, 0.25, 0.018, RCOL)
    text(slide, "R hemisphere", 2.02, y - 0.02, 1.0, 0.16,
         size=6.5, color=GRAY)
    dot(slide, 3.15, y, 0.10, RGBColor(0x33, 0x33, 0x33), MSO_SHAPE.OVAL)
    text(slide, "contralateral synapse", 3.30, y - 0.02, 1.35, 0.16,
         size=6.5, color=GRAY)
    text(
        slide,
        "Paired L<->R synapses only, shown at their midpoints in one colour; "
        "full brain mesh, no VNC. No BANC.",
        0.35, 10.05, 7.5, 0.3, size=6, color=GRAY,
    )
    footer(
        slide,
        "Expansion of pages 29-31. DROCAT skeleton backend with paired "
        "synapses; only contralateral pairs; full brain mesh, no VNC.",
    )
    return slide


def main() -> int:
    log = lambda *a: print(*a, flush=True)
    log(f"[314] expansion deck — {datetime.now():%Y-%m-%d %H:%M:%S}")
    captions = json.loads((TABLES / "captions.json").read_text())
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    site_page(
        prs, "PRW041", 1,
        "300-synapse upstream expansion (1/5) — PRW041 pre/post sites",
        "All annotated cells; front view; full brain mesh, no VNC; "
        "MCNS and FAFB separate. FAFB mesh #FF7F0E, MCNS #1F77B4. "
        "Orange diamond = presynaptic; blue circle = postsynaptic; "
        "black = skeleton; purple = GNG.",
        captions, total=5,
    )
    site_page(
        prs, "SMP582", 2,
        "300-synapse upstream expansion (2/5) — SMP582 pre/post sites",
        "All annotated cells; front view; full brain mesh, no VNC; "
        "MCNS and FAFB separate. FAFB mesh #FF7F0E, MCNS #1F77B4. "
        "Orange diamond = presynaptic; blue circle = postsynaptic; "
        "black = skeleton; purple = GNG.",
        captions, total=5,
    )
    site_page(
        prs, "PRW041", 3,
        "300-synapse upstream expansion (3/5) — PRW041 sites, PRW mesh",
        "Same scenes as page 1 with the prow (PRW) mesh purple instead "
        "of GNG: the input just dorsal to GNG arrives in PRW/FLA, not "
        "GNG. All annotated cells; front view; full brain mesh, no VNC; "
        "MCNS and FAFB separate; purple = PRW.",
        captions, suffix="_prw", mesh_label="PRW", total=5,
    )
    site_page(
        prs, "SMP582", 4,
        "300-synapse upstream expansion (4/5) — SMP582 sites, PRW mesh",
        "Same scenes as page 2 with the prow (PRW) mesh purple instead "
        "of GNG: the input just dorsal to GNG arrives in PRW/FLA, not "
        "GNG. All annotated cells; front view; full brain mesh, no VNC; "
        "MCNS and FAFB separate; purple = PRW.",
        captions, suffix="_prw", mesh_label="PRW", total=5,
    )
    mevpm_page(prs, captions, page=5, total=5)
    DECK.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(DECK))
    log(f"[314] wrote {DECK} ({DECK.stat().st_size:,} B)")

    #: Reopen and gate picture counts + source hashes.
    import hashlib
    check = Presentation(str(DECK))
    if len(check.slides) != 5:
        raise SystemExit("[314 GATE FAIL] slide count")
    expected = {
        0: [
            IMAGES / "MCNS_PRW041_merged.png",
            IMAGES / "FAFB_PRW041_merged.png",
            IMAGES / "MCNS_PRW041_pre.png",
            IMAGES / "FAFB_PRW041_pre.png",
            IMAGES / "MCNS_PRW041_post.png",
            IMAGES / "FAFB_PRW041_post.png",
        ],
        1: [
            IMAGES / "MCNS_SMP582_merged.png",
            IMAGES / "FAFB_SMP582_merged.png",
            IMAGES / "MCNS_SMP582_pre.png",
            IMAGES / "FAFB_SMP582_pre.png",
            IMAGES / "MCNS_SMP582_post.png",
            IMAGES / "FAFB_SMP582_post.png",
        ],
        2: [
            IMAGES / "MCNS_PRW041_merged_prw.png",
            IMAGES / "FAFB_PRW041_merged_prw.png",
            IMAGES / "MCNS_PRW041_pre_prw.png",
            IMAGES / "FAFB_PRW041_pre_prw.png",
            IMAGES / "MCNS_PRW041_post_prw.png",
            IMAGES / "FAFB_PRW041_post_prw.png",
        ],
        3: [
            IMAGES / "MCNS_SMP582_merged_prw.png",
            IMAGES / "FAFB_SMP582_merged_prw.png",
            IMAGES / "MCNS_SMP582_pre_prw.png",
            IMAGES / "FAFB_SMP582_pre_prw.png",
            IMAGES / "MCNS_SMP582_post_prw.png",
            IMAGES / "FAFB_SMP582_post_prw.png",
        ],
        4: [
            IMAGES / "MCNS_MeVPMe12_front.png",
            IMAGES / "FAFB_MeVPMe12_front.png",
            IMAGES / "MCNS_MeVPMe12_bottom.png",
            IMAGES / "FAFB_MeVPMe12_bottom.png",
        ],
    }
    for index, paths in expected.items():
        pictures = [
            shape for shape in check.slides[index].shapes
            if shape.shape_type == 13
        ]
        if len(pictures) != len(paths):
            raise SystemExit(
                f"[314 GATE FAIL] slide {index + 1} pictures "
                f"{len(pictures)} != {len(paths)}")
        source_hashes = {
            hashlib.sha1(path.read_bytes()).hexdigest() for path in paths
        }
        deck_hashes = {
            hashlib.sha1(shape.image.blob).hexdigest()
            for shape in pictures
        }
        if source_hashes != deck_hashes:
            raise SystemExit(
                f"[314 GATE FAIL] slide {index + 1} image hash mismatch")
    log("[314] picture counts and source hashes match")

    RECORD.mkdir(parents=True, exist_ok=True)
    be.write_provenance(RECORD)
    manifest = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/314_expansion_deck.py",
        "deck": str(DECK.relative_to(ROOT)),
        "bytes": DECK.stat().st_size,
        "sha256": hashlib.sha256(DECK.read_bytes()).hexdigest(),
        "slides": 5,
        "pictures": {"1": 6, "2": 6, "3": 6, "4": 6, "5": 4},
        "inputs": {
            "captions": str((TABLES / "captions.json").relative_to(ROOT)),
            "images": sorted(path.name for path in IMAGES.glob("*.png")),
        },
        "gates": {
            "slide_count": 5,
            "picture_counts": [6, 6, 6, 6, 4],
            "image_hashes": "match",
        },
        "provenance": be.provenance(),
    }
    (RECORD / "run_manifest_314.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (FIG / "deck_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (RECORD / "record.md").write_text(
        "\n".join([
            "# 2026-11-19 — upstream expansion deck",
            "",
            "Five-page A4 expansion of pages 29-31. Pages 1-2: PRW041 and",
            "SMP582 pre/post sites (front; merged/pre/post; full brain mesh,",
            "no VNC; MCNS and FAFB separate) with the GNG mesh purple.",
            "Pages 3-4: the same PRW041 and SMP582 scenes with the prow",
            "(PRW) mesh purple instead of GNG — the input just dorsal to",
            "GNG arrives in PRW/FLA, not GNG (analysis/308; PRW images",
            "from analysis/317). Page 5: MeVPMe12 contralateral intra-type",
            "connections (front/bottom; L pink/R green; only contralateral",
            "paired synapses, one colour; full brain mesh, no VNC; MCNS and",
            "FAFB separate).",
            "",
            f"- Deck: `{DECK.relative_to(ROOT)}`",
            "- Images: `figures/type_mapper-clock-upstream-expansion/images/`",
            "- Captions/pairs: `figures/type_mapper-clock-upstream-expansion/tables/`",
            "- Producers: `analysis/314_expansion_deck.py`,",
            "  `analysis/313_expansion_images.py` (GNG/MeVPMe12),",
            "  `analysis/317_expansion_prw_images.py` (PRW purple)",
            "",
            "Gates: 5 slides; 6/6/6/6/4 pictures; every embedded picture",
            "hash matches its source image. Pages 1-2 images unchanged.",
            "No BANC data.",
            "",
        ]) + "\n", encoding="utf-8")
    log("[314] ALL GATES GREEN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())