#!/usr/bin/env python
"""326 — set every panel spine in the updated deck to 0.75 pt.

Task
    Pages 4 and 12 of the updated deck carry panel axes exported from two
    different source figures. The pan panels (page 4 B-D/B'-D') have the
    Figure 2 reference spine weight of 0.75 pt; the optic and page-12 module
    panels were exported at 0.489 pt. This sets both spines of every one of
    the 30 panels on pages 4 and 12 to 0.75 pt, leaving ticks (0.4885 pt),
    series lines (1.1165/1.117 pt), markers and every other shape untouched.

Method
    In each panel group the axes subgroup is the only direct child holding
    exactly one vertical long-thin freeform (w<0.02, h>0.8 in) and one
    horizontal long-thin freeform (w>1.2, h<0.02 in). Those two are the
    spines; the data lines live in the series groups and are not matched.
    Set their DrawingML line width to 9525 EMU (0.75 pt).

Outputs
    article-level/KRL-clock-connectome-A4-20261122_fig2-DD-full-symmetry.pptx
    archive/2026-11-23_fig2-S1-known-side-before-spine-width/
        KRL-clock-connectome-A4-20261122_fig2-DD-full-symmetry.pptx
    records/2026-11-23_unknown-excluded-symmetry/run_manifest_326.json

Gates
    30 panels x 2 spines = 60 spines, all 0.75 pt; 48 changed from 0.489 pt
    and 12 were already 0.75 pt; every non-spine shape hash unchanged; 2
    slides, 3/8 pictures, page numbers 4/12; source 1122 deck unchanged.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

from pptx import Presentation  # noqa: E402
from pptx.util import Pt, Emu  # noqa: E402
from lxml import etree  # noqa: E402

DECK = be.PROJECT / "article-level" / "KRL-clock-connectome-A4-20261122.pptx"
OUT = (be.PROJECT / "article-level"
       / "KRL-clock-connectome-A4-20261122_fig2-DD-full-symmetry.pptx")
ARCHIVE = (be.PROJECT / "archive"
           / "2026-11-23_fig2-S1-known-side-before-spine-width")
RECORD = be.PROJECT / "records" / "2026-11-23_unknown-excluded-symmetry"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
GROUPS = {
    3: {"B": 9592, "B’": 9597, "C": 9593, "C’": 9596, "D": 9594, "D’": 9595,
        "F": 7565, "F’": 7570, "G": 7566, "G’": 7569, "H": 7567, "H’": 7568},
    11: {"B": 7911, "B’": 7902, "C": 7898, "C’": 7901, "D": 8262, "D’": 7900,
         "F": 7910, "F’": 7907, "G": 7904, "G’": 7906, "H": 7903, "H’": 7905,
         "J": 7909, "J’": 7896, "K": 7908, "K’": 7894, "L": 7895, "L’": 7893},
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fail(msg):
    raise SystemExit(f"[326] {msg}")


def find_shape(shapes, sid):
    for sh in shapes:
        if sh.shape_id == sid:
            return sh
        if str(sh.shape_type).startswith("GROUP"):
            got = find_shape(sh.shapes, sid)
            if got is not None:
                return got
    return None


def spine_pair(panel):
    found = []
    for ch in panel.shapes:
        try:
            kids = list(ch.shapes)
        except AttributeError:
            continue
        vert, horiz = [], []
        for k in kids:
            if "FREEFORM" not in str(k.shape_type):
                continue
            w = Emu(k.width).inches
            h = Emu(k.height).inches
            if w < 0.02 and h > 0.8:
                vert.append(k)
            if w > 1.2 and h < 0.02:
                horiz.append(k)
        if len(vert) == 1 and len(horiz) == 1:
            found.append((vert[0], horiz[0]))
    if len(found) != 1:
        fail(f"{panel.name}: {len(found)} axes groups")
    return found[0]


def flat_hashes(slide, exclude):
    out = {}
    def rec(shapes):
        for sh in shapes:
            if str(sh.shape_type).startswith("GROUP"):
                props = (etree.tostring(sh._element.find(f"{P}nvGrpSpPr"))
                         + etree.tostring(sh._element.find(f"{P}grpSpPr")))
                out[sh.shape_id] = hashlib.sha256(props).hexdigest()
                rec(sh.shapes)
            elif sh.shape_id not in exclude:
                out[sh.shape_id] = hashlib.sha256(
                    etree.tostring(sh._element)).hexdigest()
    rec(slide.shapes)
    return out


def main() -> int:
    if not OUT.is_file():
        fail(f"missing {OUT}")
    deck_sha = sha256(DECK)
    prs = Presentation(str(OUT))
    if len(prs.slides) != 2:
        fail(f"deck has {len(prs.slides)} slides, expected 2")
    panel_ids = [gid for grps in GROUPS.values() for gid in grps.values()]
    spines = {}
    spine_ids = set()
    for slide_idx, grps in GROUPS.items():
        slide = prs.slides[0] if slide_idx == 3 else prs.slides[1]
        for label, gid in grps.items():
            panel = find_shape(slide.shapes, gid)
            if panel is None:
                fail(f"page {slide_idx+1}: missing panel {label}")
            pair = spine_pair(panel)
            spines[(slide_idx, label)] = pair
            spine_ids |= {pair[0].shape_id, pair[1].shape_id}
    before = {}
    for slide_idx in GROUPS:
        slide = prs.slides[0] if slide_idx == 3 else prs.slides[1]
        for sid, h in flat_hashes(slide, spine_ids).items():
            before[(slide_idx, sid)] = h
    report = []
    for slide_idx, grps in GROUPS.items():
        for label in grps:
            vert, horiz = spines[(slide_idx, label)]
            for sh, axis in ((vert, "vertical"), (horiz, "horizontal")):
                old = sh.line.width / 12700 if sh.line.width else None
                sh.line.width = Pt(0.75)
                report.append({"page": slide_idx + 1, "panel": label,
                               "spine": axis, "id": sh.shape_id,
                               "old_pt": round(old, 3) if old else None,
                               "new_pt": 0.75})
    after = {}
    for slide_idx in GROUPS:
        slide = prs.slides[0] if slide_idx == 3 else prs.slides[1]
        for sid, h in flat_hashes(slide, spine_ids).items():
            after[(slide_idx, sid)] = h
    if before != after:
        changed = sorted(set(before) - set(after)) + [
            k for k in before if k in after and before[k] != after[k]]
        fail(f"non-spine shapes changed: {changed}")
    if len(report) != 60:
        fail(f"{len(report)} spines, expected 60")
    changed = [r for r in report if abs((r["old_pt"] or 0) - 0.75) > 1e-6]
    if len(changed) != 48:
        fail(f"{len(changed)} spines changed, expected 48")

    if OUT.exists():
        ARCHIVE.mkdir(parents=True, exist_ok=True)
        shutil.copy2(OUT, ARCHIVE / OUT.name)
    prs.save(str(OUT))
    if sha256(DECK) != deck_sha:
        fail("source deck changed during the run")

    check = Presentation(str(OUT))
    if len(check.slides) != 2:
        fail("new deck lost a slide")
    pics = [sum(1 for sh in s.shapes._spTree.iter(P + "pic"))
            for s in check.slides]
    if pics != [3, 8]:
        fail(f"pictures {pics}")
    checked = 0
    for slide_idx, grps in GROUPS.items():
        slide = check.slides[0] if slide_idx == 3 else check.slides[1]
        for label, gid in grps.items():
            panel = find_shape(slide.shapes, gid)
            for sh in spine_pair(panel):
                if abs(sh.line.width / 12700 - 0.75) > 1e-6:
                    fail(f"page {slide_idx+1} {label}: spine not 0.75")
                checked += 1
        num = "4" if slide_idx == 3 else "12"
        if num not in [sh.text_frame.text.strip() for sh in slide.shapes
                       if sh.has_text_frame]:
            fail(f"page {num} number missing")
    if checked != 60:
        fail(f"{checked} spines checked")

    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/326_fix_deck_spine_widths.py",
        "deck": {"path": str(OUT), "sha256": sha256(OUT),
                 "bytes": OUT.stat().st_size, "slides": 2,
                 "pictures": pics},
        "archived_previous_deck": str(ARCHIVE / OUT.name),
        "spines": {"total": len(report), "changed": len(changed),
                   "unchanged": len(report) - len(changed),
                   "old_widths": sorted({r["old_pt"] for r in report}),
                   "new_width_pt": 0.75},
        "by_page": {str(p): sum(1 for r in report if r["page"] == p)
                    for p in (4, 12)},
        "gates": {"panels": 30, "spines": 60, "changed_489_to_750": 48,
                  "non_spine_shapes_unchanged": True,
                  "source_deck_unchanged": True,
                  "pictures": pics, "page_numbers": [4, 12]},
        "source_deck_sha256": deck_sha,
    }
    (RECORD / "run_manifest_326.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print(f"[326] updated {OUT}: {len(changed)} spines -> 0.75 pt, "
          f"{len(report)} total")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())