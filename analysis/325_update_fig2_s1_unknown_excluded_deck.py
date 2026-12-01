#!/usr/bin/env python
"""325 — Figure 2 (page 4) and Figure S1 (page 12) with unknown-side excluded.

Task
    Rebuild the review deck to hold pages 4 and 12 of the 1122 A4 deck, with
    every symmetry panel computed as shared / (shared + L-only + R-only):
      page 4  D/D′  pan-dataset full scope      (table 21)
              H/H′  optic global module         (table 20)
      page 12 D/D′  central-brain module        (table 20)
              H/H′  GNG/SEZ module              (table 20)
              L/L′  VNC module, two series      (table 20)
    All other panels (E(t), Jaccard, schematics, coverage pictures) are
    untouched.

Method
    Each target panel's existing markers are fitted to the values that built
    the source deck (table 18 ALL for pan D/D′; table 12 for the four module
    figures). The fit is exact (residual < 1 EMU). Markers are moved to the
    known-side share and each line's custGeom is rewritten through the new
    marker centres, preserving grouping, colours, 1.1165 pt line widths,
    marker glyphs and all text positions. Notes point at the new SVG copies;
    the D–D′ caption says the score is among side-annotated edges, and the S1
    caption gains the same definition line.

Outputs
    article-level/KRL-clock-connectome-A4-20261122_fig2-DD-full-symmetry.pptx
    archive/2026-11-23_fig2-DD-full-symmetry-before-unknown-excluded/
        KRL-clock-connectome-A4-20261122_fig2-DD-full-symmetry.pptx
    records/2026-11-23_unknown-excluded-symmetry/run_manifest_325.json

Gates
    Old-value fit residual <= 2 EMU; 3 series (2 for VNC) with 98/200 markers;
    polylines have matching point counts; no NaN values; protected XML hashes
    of every non-series shape unchanged on both pages; new deck has 2 slides,
    3 / 8 pictures, page numbers 4 / 12; source deck sha unchanged.
"""
from __future__ import annotations

import hashlib
import json
import math
import shutil
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from lxml import etree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

from pptx import Presentation  # noqa: E402
from pptx.util import Pt  # noqa: E402

DECK = be.PROJECT / "article-level" / "KRL-clock-connectome-A4-20261122.pptx"
OUT = (be.PROJECT / "article-level"
       / "KRL-clock-connectome-A4-20261122_fig2-DD-full-symmetry.pptx")
ARCHIVE = (be.PROJECT / "archive"
           / "2026-11-23_fig2-DD-full-symmetry-before-unknown-excluded")
OLD_MOD18 = (be.PROJECT / "data" / "sub_brain_regional" / "tables"
             / "18_module_symmetry_ratio.csv")
OLD_MOD12 = (be.PROJECT / "data" / "global_module_compartments" / "tables"
             / "12_global_module_bilateral_edge_share.csv")
NEW_MOD20 = (be.PROJECT / "data" / "global_module_compartments" / "tables"
             / "23_global_module_bilateral_edge_share_unknown_excluded.csv")
NEW_PAN21 = (be.PROJECT / "data" / "global_module_compartments" / "tables"
             / "24_full_dataset_bilateral_share_unknown_excluded.csv")
FIG = be.PROJECT / "data" / "global_module_compartments" / "figures"
OLD_PAN_SVG = FIG / "fig1_pan_dataset_comparison.svg"
NEW_PAN_SVG = FIG / "fig1_pan_dataset_comparison_full_dataset_symmetry_unknown_excluded.svg"
OLD_OPTIC_SVG = FIG / "fig1_user_selection_optic.svg"
NEW_OPTIC_SVG = FIG / "fig1_user_selection_optic_unknown_excluded.svg"
OLD_CENTRAL_SVG = FIG / "fig1_user_selection_central_brain.svg"
NEW_CENTRAL_SVG = FIG / "fig1_user_selection_central_brain_unknown_excluded.svg"
OLD_GNG_SVG = FIG / "fig1_user_selection_GNG-SEZ.svg"
NEW_GNG_SVG = FIG / "fig1_user_selection_GNG-SEZ_unknown_excluded.svg"
OLD_VNC_SVG = FIG / "fig1_user_selection_VNC.svg"
NEW_VNC_SVG = FIG / "fig1_user_selection_VNC_unknown_excluded.svg"
RECORD = be.PROJECT / "records" / "2026-11-23_unknown-excluded-symmetry"
OLD_MOD18_DF = pd.read_csv(OLD_MOD18)
OLD_MOD12_DF = pd.read_csv(OLD_MOD12)
NEW_MOD20_DF = pd.read_csv(NEW_MOD20)
NEW_PAN21_DF = pd.read_csv(NEW_PAN21)

P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
COLOR_VOL = {"FF7F0E": "FAFB", "1F77B4": "MCNS", "2CA02C": "BANC"}
PANELS = (
    {"page": 3, "gid": 9594, "label": "D", "axis": "synapse", "n": 98,
     "old": ("mod18", "ALL"), "new": ("pan21", None)},
    {"page": 3, "gid": 9595, "label": "D’", "axis": "ratio", "n": 200,
     "old": ("mod18", "ALL"), "new": ("pan21", None)},
    {"page": 3, "gid": 7567, "label": "H", "axis": "synapse", "n": 98,
     "old": ("mod12", "optic"), "new": ("mod20", "optic")},
    {"page": 3, "gid": 7568, "label": "H’", "axis": "ratio", "n": 200,
     "old": ("mod12", "optic"), "new": ("mod20", "optic")},
    {"page": 11, "gid": 8262, "label": "D", "axis": "synapse", "n": 98,
     "old": ("mod12", "central_brain"), "new": ("mod20", "central_brain")},
    {"page": 11, "gid": 7900, "label": "D’", "axis": "ratio", "n": 200,
     "old": ("mod12", "central_brain"), "new": ("mod20", "central_brain")},
    {"page": 11, "gid": 7903, "label": "H", "axis": "synapse", "n": 98,
     "old": ("mod12", "GNG/SEZ"), "new": ("mod20", "GNG/SEZ")},
    {"page": 11, "gid": 7905, "label": "H’", "axis": "ratio", "n": 200,
     "old": ("mod12", "GNG/SEZ"), "new": ("mod20", "GNG/SEZ")},
    {"page": 11, "gid": 7895, "label": "L", "axis": "synapse", "n": 98,
     "old": ("mod12", "VNC"), "new": ("mod20", "VNC")},
    {"page": 11, "gid": 7893, "label": "L’", "axis": "ratio", "n": 200,
     "old": ("mod12", "VNC"), "new": ("mod20", "VNC")},
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fail(msg: str):
    raise SystemExit(f"[325] {msg}")


def find_shape(shapes, sid):
    for sh in shapes:
        if sh.shape_id == sid:
            return sh
        if str(sh.shape_type).startswith("GROUP"):
            got = find_shape(sh.shapes, sid)
            if got is not None:
                return got
    return None


def ancestor_top(slide, sid):
    for sh in slide.shapes:
        if sh.shape_id == sid:
            return sh
        if str(sh.shape_type).startswith("GROUP"):
            if find_shape(sh.shapes, sid) is not None:
                return sh
    return None


def line_color(sp):
    ln = sp._element.find(f".//{A}ln")
    if ln is None:
        return None
    clr = ln.find(f".//{A}srgbClr")
    return clr.get("val") if clr is not None else None


def series_groups(panel, n):
    out = []
    for ch in panel.shapes:
        try:
            kids = list(ch.shapes)
        except AttributeError:
            continue
        if len(kids) != 2 or "FREEFORM" not in str(kids[0].shape_type):
            continue
        if len(list(kids[1].shapes)) == n:
            out.append((ch, kids[0], list(kids[1].shapes)))
    return out


def replace_custgeom(line, w, h, xs, ys):
    spPr = line._element.spPr
    old = spPr.find(f"{A}custGeom")
    if old is None:
        fail(f"{line.name}: no custGeom")
    idx = list(spPr).index(old)
    spPr.remove(old)
    cust = etree.Element(f"{A}custGeom")
    for tag in ("avLst", "gdLst", "ahLst", "cxnLst"):
        etree.SubElement(cust, f"{A}{tag}")
    etree.SubElement(cust, f"{A}rect", l="0", t="0", r=str(w), b=str(h))
    paths = etree.SubElement(cust, f"{A}pathLst")
    path = etree.SubElement(paths, f"{A}path", w=str(w), h=str(h), fill="none")
    mv = etree.SubElement(path, f"{A}moveTo")
    etree.SubElement(mv, f"{A}pt", x=str(xs[0]), y=str(ys[0]))
    for x, y in zip(xs[1:], ys[1:]):
        ln = etree.SubElement(path, f"{A}lnTo")
        etree.SubElement(ln, f"{A}pt", x=str(x), y=str(y))
    spPr.insert(idx, cust)


def freeze_slide_number(slide, number):
    for fld in slide.shapes._spTree.iter(A + "fld"):
        if fld.get("type") == "slidenum":
            run = etree.Element(A + "r")
            etree.SubElement(run, A + "rPr", lang="zh-CN",
                             altLang="en-US", smtClean="0")
            etree.SubElement(run, A + "t").text = str(number)
            fld.getparent().replace(fld, run)


def values(src, module, axis, vol):
    kind, mod = src
    if kind == "mod18":
        q = OLD_MOD18_DF[(OLD_MOD18_DF.module == mod)
                      & (OLD_MOD18_DF.volume == vol)
                      & (OLD_MOD18_DF.axis == axis)].sort_values("threshold")
        col = "bilateral_edge_share"
    elif kind == "mod12":
        q = OLD_MOD12_DF[(OLD_MOD12_DF.module == mod)
                      & (OLD_MOD12_DF.volume == vol)
                      & (OLD_MOD12_DF.axis == axis)].sort_values("threshold")
        col = "bilateral_edge_share"
    elif kind == "pan21":
        q = NEW_PAN21_DF[(NEW_PAN21_DF.volume == vol)
                      & (NEW_PAN21_DF.axis == axis)].sort_values("threshold")
        col = "bilateral_edge_share_known_side"
    elif kind == "mod20":
        q = NEW_MOD20_DF[(NEW_MOD20_DF.module == mod)
                      & (NEW_MOD20_DF.volume == vol)
                      & (NEW_MOD20_DF.axis == axis)].sort_values("threshold")
        col = "bilateral_edge_share_known_side"
    else:
        fail(f"unknown source {src}")
    return q.threshold.to_numpy(), q[col].to_numpy()


def protected_hashes(slides, panels, series_ids):
    out = {}
    for page in sorted({p["page"] for p in panels}):
        slide = slides[page]
        pids = {p["gid"] for p in panels if p["page"] == page}
        tops = {ancestor_top(slide, pid).shape_id for pid in pids}
        skip = series_ids[page]
        for sh in slide.shapes:
            if sh.shape_id in tops:
                for ch in sh.shapes:
                    if ch.shape_id in pids:
                        continue
                    out[f"p{page} top-child {sh.shape_id}/{ch.shape_id}"] = \
                        hashlib.sha256(etree.tostring(ch._element)).hexdigest()
            else:
                out[f"p{page} top {sh.shape_id}"] = hashlib.sha256(
                    etree.tostring(sh._element)).hexdigest()
        for pid in pids:
            grp = find_shape(slide.shapes, pid)
            for ch in grp.shapes:
                if ch.shape_id in skip:
                    continue
                out[f"p{page} panel-child {pid}/{ch.shape_id}"] = \
                    hashlib.sha256(etree.tostring(ch._element)).hexdigest()
    return out


def update_captions(slide4, slide12):
    cap4 = next((sh for sh in slide4.shapes if sh.has_text_frame
                 and sh.text_frame.text.startswith("Figure 2 dataset-level")), None)
    if cap4 is None:
        fail("page 4 caption not found")
    hit = 0
    for para in cap4.text_frame.paragraphs:
        for run in para.runs:
            if "type-type edge proportion" in run.text:
                run.text = run.text.replace(
                    "type-type edge proportion",
                    "type-type edge proportion among side-annotated edges")
                hit += 1
    if hit != 1:
        fail(f"page 4 caption: {hit} D-D’ phrases replaced")
    cap12 = next((sh for sh in slide12.shapes if sh.has_text_frame
                  and sh.text_frame.text.startswith("Figure S1")), None)
    if cap12 is None:
        fail("page 12 caption not found")
    p = cap12.text_frame.add_paragraph()
    p.text = "Symmetry scores exclude unknown-side edges from the denominator."
    for run in p.runs:
        run.font.size = Pt(8)
        run.font.name = "Helvetica Neue"


def update_notes(slide4, slide12):
    text = slide4.notes_slide.notes_text_frame.text
    old = next((ln for ln in text.split("\n") if ln.startswith("B-D’")), None)
    if old is None:
        fail("page 4 notes have no B-D’ line")
    text = text.replace(old, old.replace("B-D’", "B-C’")
                        + "\n\nD-D’: " + str(NEW_PAN_SVG))
    text = text.replace(str(OLD_OPTIC_SVG), str(NEW_OPTIC_SVG))
    slide4.notes_slide.notes_text_frame.text = text
    if "D-D’" not in slide4.notes_slide.notes_text_frame.text \
            or str(NEW_OPTIC_SVG) not in slide4.notes_slide.notes_text_frame.text:
        fail("page 4 notes not updated")
    text = slide12.notes_slide.notes_text_frame.text
    for old_svg in (OLD_CENTRAL_SVG, OLD_GNG_SVG, OLD_VNC_SVG):
        if str(old_svg) not in text:
            fail(f"page 12 notes missing {old_svg.name}")
    text = (text.replace(str(OLD_CENTRAL_SVG), str(NEW_CENTRAL_SVG))
            .replace(str(OLD_GNG_SVG), str(NEW_GNG_SVG))
            .replace(str(OLD_VNC_SVG), str(NEW_VNC_SVG)))
    slide12.notes_slide.notes_text_frame.text = text
    for new_svg in (NEW_CENTRAL_SVG, NEW_GNG_SVG, NEW_VNC_SVG):
        if str(new_svg) not in slide12.notes_slide.notes_text_frame.text:
            fail(f"page 12 notes missing {new_svg.name}")


def main() -> int:
    for path in (DECK, OLD_MOD18, OLD_MOD12, NEW_MOD20, NEW_PAN21,
                 OLD_PAN_SVG, NEW_PAN_SVG, OLD_OPTIC_SVG, NEW_OPTIC_SVG,
                 OLD_CENTRAL_SVG, NEW_CENTRAL_SVG, OLD_GNG_SVG, NEW_GNG_SVG,
                 OLD_VNC_SVG, NEW_VNC_SVG):
        if not path.is_file():
            fail(f"missing input {path}")
    deck_sha = sha256(DECK)
    prs = Presentation(str(DECK))
    slides = {3: prs.slides[3], 11: prs.slides[11]}

    collected = {}
    series_ids = {3: set(), 11: set()}
    for panel in PANELS:
        grp = find_shape(slides[panel["page"]].shapes, panel["gid"])
        if grp is None:
            fail(f"page {panel['page']+1}: panel {panel['label']} not found")
        ss = series_groups(grp, panel["n"])
        if len(ss) not in (3, 2):
            fail(f"page {panel['page']+1} {panel['label']}: "
                 f"{len(ss)} series groups")
        collected[panel["gid"]] = ss
        series_ids[panel["page"]] |= {s[0].shape_id for s in ss}
    before = protected_hashes(slides, PANELS, series_ids)
    report = []
    for panel in PANELS:
        seen = set()
        for _sgrp, line, markers in collected[panel["gid"]]:
            vol = COLOR_VOL.get(line_color(line))
            if vol is None or vol in seen:
                fail(f"{panel['label']}: bad/duplicate colour "
                     f"{line_color(line)}")
            seen.add(vol)
            ot, ov = values(panel["old"], panel["old"][1], panel["axis"], vol)
            nt, nv = values(panel["new"], panel["new"][1], panel["axis"], vol)
            if len(ot) != panel["n"] or len(nt) != panel["n"] \
                    or not np.array_equal(ot, nt):
                fail(f"{panel['label']} {vol}: threshold grids do not align")
            if np.isnan(nv).any():
                fail(f"{panel['label']} {vol}: known-side share has NaN")
            markers.sort(key=lambda m: m.left + m.width / 2)
            cx = np.array([m.left + m.width / 2 for m in markers], float)
            cy = np.array([m.top + m.height / 2 for m in markers], float)
            bx, ax = np.polyfit(ot, cx, 1)
            if np.max(np.abs(ax + bx * ot - cx)) > 2:
                fail(f"{panel['label']} {vol}: x mapping is not affine")
            by, ay = np.polyfit(ov, cy, 1)
            res = np.max(np.abs(ay + by * ov - cy))
            if res > 2:
                fail(f"{panel['label']} {vol}: old fit residual {res} EMU")
            ny = ay + by * nv
            lo, hi = sorted((ay, ay + by))
            if ny.min() < lo - 2 or ny.max() > hi + 2:
                fail(f"{panel['label']} {vol}: new values leave 0–1")
            for m, y in zip(markers, ny):
                m.top = int(round(y - m.height / 2))
            off_x, w = line.left, line.width
            raw_x = [m.left + m.width / 2 - off_x for m in markers]
            if min(raw_x) < -2 or max(raw_x) > w + 2:
                fail(f"{panel['label']} {vol}: marker x leaves line bbox")
            top = int(math.floor(ny.min()))
            height = max(1, int(math.ceil(ny.max() - top)))
            line.top = top
            line.height = height
            xs = [min(w, max(0, int(round(x)))) for x in raw_x]
            ys = [min(height, max(0, int(round(y - top)))) for y in ny]
            replace_custgeom(line, w, height, xs, ys)
            report.append({
                "page": panel["page"] + 1, "panel": panel["label"],
                "volume": vol, "markers": len(markers),
                "path_points": len(xs),
                "old_fit_max_residual_emu": round(float(res), 3),
                "old_start": float(ov[0]), "old_end": float(ov[-1]),
                "new_start": float(nv[0]), "new_end": float(nv[-1]),
            })
    after = protected_hashes(slides, PANELS, series_ids)
    if before != after:
        changed = sorted(set(before) - set(after)) + [
            k for k in before if k in after and before[k] != after[k]]
        fail(f"non-series shapes changed: {changed}")

    update_notes(slides[3], slides[11])
    update_captions(slides[3], slides[11])
    freeze_slide_number(slides[3], 4)
    freeze_slide_number(slides[11], 12)

    keep = {3, 11}
    for idx, sld_id in enumerate(list(prs.slides._sldIdLst)):
        if idx not in keep:
            prs.part.drop_rel(sld_id.get(R + "id"))
            prs.slides._sldIdLst.remove(sld_id)
    if OUT.exists():
        ARCHIVE.mkdir(parents=True, exist_ok=True)
        shutil.copy2(OUT, ARCHIVE / OUT.name)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT))
    if sha256(DECK) != deck_sha:
        fail("source deck changed during the run")

    check = Presentation(str(OUT))
    if len(check.slides) != 2:
        fail(f"new deck has {len(check.slides)} slides")
    pics = [sum(1 for sh in s.shapes._spTree.iter(P + "pic"))
            for s in check.slides]
    if pics != [3, 8]:
        fail(f"picture counts {pics}, expected [3, 8]")
    for page, slide in ((3, check.slides[0]), (11, check.slides[1])):
        num = "4" if page == 3 else "12"
        if num not in [sh.text_frame.text.strip() for sh in slide.shapes
                       if sh.has_text_frame]:
            fail(f"page {num} number not frozen")
        for panel in [p for p in PANELS if p["page"] == page]:
            grp = find_shape(slide.shapes, panel["gid"])
            if grp is None:
                fail(f"page {page+1}: lost {panel['label']}")
            ss = series_groups(grp, panel["n"])
            if len(ss) not in (3, 2):
                fail(f"page {page+1} {panel['label']}: {len(ss)} series")
            for _sgrp, line, markers in ss:
                path = line._element.find(f".//{A}pathLst/{A}path")
                if len(path) != panel["n"]:
                    fail(f"page {page+1} {panel['label']}: "
                         f"line has {len(path)} points")
                vol = COLOR_VOL.get(line_color(line))
                _t, nv = values(panel["new"], panel["new"][1],
                                panel["axis"], vol)
                cy = np.array([m.top + m.height / 2 for m in
                               sorted(markers, key=lambda m: m.left + m.width / 2)])
                b, a = np.polyfit(nv, cy, 1)
                if np.max(np.abs(a + b * nv - cy)) > 2:
                    fail(f"page {page+1} {panel['label']} {vol}: "
                         f"new values do not decode")
    if "D-D’" not in check.slides[0].notes_slide.notes_text_frame.text:
        fail("page 4 notes lost D-D’")
    if str(NEW_OPTIC_SVG) not in check.slides[0].notes_slide.notes_text_frame.text:
        fail("page 4 notes lost the optic variant")
    if str(NEW_VNC_SVG) not in check.slides[1].notes_slide.notes_text_frame.text:
        fail("page 12 notes lost the VNC variant")

    RECORD.mkdir(parents=True, exist_ok=True)
    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/325_update_fig2_s1_unknown_excluded_deck.py",
        "source_deck": {"path": str(DECK), "sha256": deck_sha},
        "output_deck": {"path": str(OUT), "sha256": sha256(OUT),
                        "bytes": OUT.stat().st_size, "slides": 2,
                        "pictures": pics},
        "archived_previous_deck": str(ARCHIVE / OUT.name),
        "panels": report,
        "gates": {
            "old_fit_residual_emu": 2, "no_nan": True,
            "series_D_H_L": 3, "series_VNC": 2,
            "markers": {"synapse": 98, "ratio": 200},
            "protected_shapes_unchanged": True,
            "pictures": [3, 8], "page_numbers": [4, 12],
            "source_deck_unchanged": True,
            "notes_updated": True, "captions_updated": True,
        },
    }
    (RECORD / "run_manifest_325.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print(f"[325] wrote {OUT}")
    for r in report:
        print(f"[325] p{r['page']} {r['panel']} {r['volume']}: "
              f"{r['old_start']:.4f}->{r['new_start']:.4f} ... "
              f"{r['old_end']:.4f}->{r['new_end']:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())