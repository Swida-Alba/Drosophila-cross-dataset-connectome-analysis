#!/usr/bin/env python
"""323 — Figure 2 (page 4) with D–D′ on the full-dataset symmetry panels.

Task
    Copy page 4 of `article-level/KRL-clock-connectome-A4-20261122.pptx` into a
    one-page PPTX and replace Figure 2's D and D′ panels with the new
    full-dataset symmetry plots (`322`), converted to native editable shapes.

Method
    The page's B–D′ panels are native freeforms from
    `fig1_pan_dataset_comparison.svg`: panel D is the symmetry-vs-t plot and
    D′ the symmetry-vs-r plot. Each panel group holds an axes group (two
    spines + ticks), three series groups (one polyline + 98/200 marker
    freeforms), and a tick-label group; the panel letter and legend are
    separate slide shapes, so they stay untouched.

    For D and D′ this script:
      * reads the existing marker centres and fits value -> y in the series
        group's child space against the old module-ALL table
        (`18_module_symmetry_ratio.csv`); the fit is exact (max residual
        0.5 EMU), which pins the conversion;
      * moves every marker to the full-dataset share from `19_...csv`,
        keeping its x, glyph and style;
      * rewrites each line's custGeom as a 98/200-point polyline through the
        new marker centres, keeping the line's colour, 1.1165 pt width,
        transparency and the series/label grouping;
      * keeps axes, ticks, tick labels, panel letters, legends, caption and
        all other page elements byte-identical.

    The source deck is never written. Other slides are dropped from the copy
    with the same `drop_rel` route as `320`; the new deck holds only page 4
    with its slide number frozen to "4".

Inputs
    article-level/KRL-clock-connectome-A4-20261122.pptx
    data/sub_brain_regional/tables/18_module_symmetry_ratio.csv
    data/global_module_compartments/tables/19_full_dataset_bilateral_share.csv
    data/global_module_compartments/figures/
        fig1_pan_dataset_comparison.svg
        fig1_pan_dataset_comparison_full_dataset_symmetry.svg

Outputs
    article-level/KRL-clock-connectome-A4-20261122_fig2-DD-full-symmetry.pptx
    records/2026-11-23_fig2-DD-full-symmetry/run_manifest_323.json

Gates
    Old-value fit residual <= 2 EMU; 3 series x (98 D, 200 D′) markers and
    three polylines with matching point counts; the new y stays inside the
    0–1 axis; every non-D/D′ top-level shape hash is unchanged; the new deck
    has 1 slide, 3 pictures, the page number reads 4, and the source deck's
    sha256 is unchanged.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from lxml import etree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

from pptx import Presentation  # noqa: E402

DECK = be.PROJECT / "article-level" / "KRL-clock-connectome-A4-20261122.pptx"
OUT = (be.PROJECT / "article-level"
       / "KRL-clock-connectome-A4-20261122_fig2-DD-full-symmetry.pptx")
OLD_TABLE = (be.PROJECT / "data" / "sub_brain_regional" / "tables"
             / "18_module_symmetry_ratio.csv")
NEW_TABLE = (be.PROJECT / "data" / "global_module_compartments" / "tables"
             / "19_full_dataset_bilateral_share.csv")
OLD_SVG = (be.PROJECT / "data" / "global_module_compartments" / "figures"
           / "fig1_pan_dataset_comparison.svg")
NEW_SVG = (be.PROJECT / "data" / "global_module_compartments" / "figures"
           / "fig1_pan_dataset_comparison_full_dataset_symmetry.svg")
RECORD = be.PROJECT / "records" / "2026-11-23_fig2-DD-full-symmetry"

P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
EMU = 914400.0
COLOR_VOL = {"FF7F0E": "FAFB", "1F77B4": "MCNS", "2CA02C": "BANC"}
PANELS = (
    {"key": "D", "group_id": 9594, "group_name": "Group 9593",
     "axis": "synapse", "n": 98},
    {"key": "D’", "group_id": 9595, "group_name": "Group 9594",
     "axis": "ratio", "n": 200},
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fail(msg: str):
    raise SystemExit(f"[323] {msg}")


def find_shape(shapes, sid):
    for sh in shapes:
        if sh.shape_id == sid:
            return sh
        if str(sh.shape_type).startswith("GROUP"):
            got = find_shape(sh.shapes, sid)
            if got is not None:
                return got
    return None


def line_color(sp) -> str | None:
    ln = sp._element.find(f".//{A}ln")
    if ln is None:
        return None
    clr = ln.find(f".//{A}srgbClr")
    return clr.get("val") if clr is not None else None


def series_groups(panel, n):
    out = []
    for ch in panel.shapes:
        kids = list(ch.shapes)
        if len(kids) != 2:
            continue
        line, markers = kids
        if "FREEFORM" not in str(line.shape_type):
            continue
        if len(list(markers.shapes)) == n:
            out.append((ch, line, list(markers.shapes)))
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


def update_notes(slide):
    text = slide.notes_slide.notes_text_frame.text
    old = next((ln for ln in text.split("\n") if ln.startswith("B-D’")), None)
    if old is None:
        fail("notes have no B-D’ source line")
    new = old.replace("B-D’", "B-C’") + "\n\nD-D’: " + str(NEW_SVG)
    slide.notes_slide.notes_text_frame.text = text.replace(old, new)
    if "D-D’" not in slide.notes_slide.notes_text_frame.text:
        fail("D-D’ source line was not written to the notes")


def ancestor_top(slide, sid):
    for sh in slide.shapes:
        if sh.shape_id == sid:
            return sh
        if str(sh.shape_type).startswith("GROUP"):
            if find_shape(sh.shapes, sid) is not None:
                return sh
    return None


def protected_hashes(slide, panel_ids, series_ids):
    tops = {ancestor_top(slide, pid).shape_id for pid in panel_ids}
    out = {}
    for sh in slide.shapes:
        if sh.shape_id in tops:
            for ch in sh.shapes:
                if ch.shape_id in panel_ids:
                    continue
                out[f"top-child {sh.shape_id}/{ch.shape_id}"] = hashlib.sha256(
                    etree.tostring(ch._element)).hexdigest()
        else:
            out[f"top {sh.shape_id}"] = hashlib.sha256(
                etree.tostring(sh._element)).hexdigest()
    for pid in panel_ids:
        grp = find_shape(slide.shapes, pid)
        for ch in grp.shapes:
            if ch.shape_id in series_ids:
                continue
            out[f"panel-child {pid}/{ch.shape_id}"] = hashlib.sha256(
                etree.tostring(ch._element)).hexdigest()
    return out


def main() -> int:
    for path in (DECK, OLD_TABLE, NEW_TABLE, OLD_SVG, NEW_SVG):
        if not path.is_file():
            fail(f"missing input {path}")
    deck_sha = sha256(DECK)
    old = pd.read_csv(OLD_TABLE)
    old = old[old.module == "ALL"]
    new = pd.read_csv(NEW_TABLE)

    prs = Presentation(str(DECK))
    slide = prs.slides[3]
    groups, collected = {}, {}
    for panel in PANELS:
        grp = find_shape(slide.shapes, panel["group_id"])
        if grp is None or grp.name != panel["group_name"]:
            fail(f"page 4: panel {panel['key']} group not found")
        groups[panel["group_id"]] = grp
        collected[panel["group_id"]] = series_groups(grp, panel["n"])
        if len(collected[panel["group_id"]]) != 3:
            fail(f"{panel['key']}: {len(collected[panel['group_id']])} "
                 f"series groups, expected 3")
    series_ids = {s[0].shape_id for v in collected.values() for s in v}
    before = protected_hashes(slide, set(groups), series_ids)
    report = []
    for panel in PANELS:
        series = collected[panel["group_id"]]
        seen = set()
        for _sgrp, line, markers in series:
            vol = COLOR_VOL.get(line_color(line))
            if vol is None or vol in seen:
                fail(f"{panel['key']}: bad/duplicate series colour "
                     f"{line_color(line)}")
            seen.add(vol)
            o = old[(old.volume == vol) & (old.axis == panel["axis"])].sort_values(
                "threshold")
            nw = new[(new.volume == vol) & (new.axis == panel["axis"])].sort_values(
                "threshold")
            if (len(o) != panel["n"] or len(nw) != panel["n"]
                    or not np.array_equal(o.threshold.to_numpy(),
                                          nw.threshold.to_numpy())):
                fail(f"{panel['key']} {vol}: threshold grids do not align")
            markers.sort(key=lambda m: m.left + m.width / 2)
            cx = np.array([m.left + m.width / 2 for m in markers], float)
            cy = np.array([m.top + m.height / 2 for m in markers], float)
            bx, ax = np.polyfit(o.threshold.to_numpy(), cx, 1)
            if np.max(np.abs(ax + bx * o.threshold.to_numpy() - cx)) > 2:
                fail(f"{panel['key']} {vol}: x mapping is not affine")
            by, ay = np.polyfit(o.bilateral_edge_share.to_numpy(), cy, 1)
            res = np.max(np.abs(ay + by * o.bilateral_edge_share.to_numpy() - cy))
            if res > 2:
                fail(f"{panel['key']} {vol}: old-value fit residual {res} EMU")
            vals = nw.bilateral_edge_share.to_numpy()
            ny = ay + by * vals
            lo, hi = sorted((ay, ay + by))
            if ny.min() < lo - 2 or ny.max() > hi + 2:
                fail(f"{panel['key']} {vol}: new values leave the 0–1 axis")
            for m, y in zip(markers, ny):
                m.top = int(round(y - m.height / 2))
            off_x, w = line.left, line.width
            raw_x = [m.left + m.width / 2 - off_x for m in markers]
            if min(raw_x) < -2 or max(raw_x) > w + 2:
                fail(f"{panel['key']} {vol}: marker x leaves the line bbox")
            top = int(math.floor(ny.min()))
            height = max(1, int(math.ceil(ny.max() - top)))
            line.top = top
            line.height = height
            xs = [min(w, max(0, int(round(x)))) for x in raw_x]
            ys = [min(height, max(0, int(round(y - top)))) for y in ny]
            replace_custgeom(line, w, height, xs, ys)
            report.append({
                "panel": panel["key"], "volume": vol,
                "markers": len(markers), "path_points": len(xs),
                "old_fit_max_residual_emu": round(float(res), 3),
                "new_share_t3_or_r01": float(vals[0]),
                "new_share_end": float(vals[-1]),
                "old_share_t3_or_r01": float(o.bilateral_edge_share.iloc[0]),
                "old_share_end": float(o.bilateral_edge_share.iloc[-1]),
            })
        if seen != set(COLOR_VOL.values()):
            fail(f"{panel['key']}: series volumes {seen}")

    after = protected_hashes(slide, set(groups), series_ids)
    if before != after:
        changed = sorted(set(before) - set(after)) + [
            k for k in before if k in after and before[k] != after[k]]
        fail(f"non-series shapes changed: {changed}")

    update_notes(slide)
    freeze_slide_number(slide, 4)
    keep = {3}
    for idx, sld_id in enumerate(list(prs.slides._sldIdLst)):
        if idx not in keep:
            prs.part.drop_rel(sld_id.get(R + "id"))
            prs.slides._sldIdLst.remove(sld_id)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT))
    if sha256(DECK) != deck_sha:
        fail("source deck changed during the run")

    check = Presentation(str(OUT))
    if len(check.slides) != 1:
        fail(f"new deck has {len(check.slides)} slides")
    slide = check.slides[0]
    pics = sum(1 for sh in slide.shapes._spTree.iter(P + "pic"))
    if pics != 3:
        fail(f"new page has {pics} pictures, expected 3")
    numbers = [sh.text_frame.text.strip() for sh in slide.shapes
               if sh.has_text_frame and sh.text_frame.text.strip()]
    if "4" not in numbers:
        fail("page number is not frozen to 4")
    for panel in PANELS:
        grp = find_shape(slide.shapes, panel["group_id"])
        if grp is None:
            fail(f"new page lost panel {panel['key']}")
        series = series_groups(grp, panel["n"])
        if len(series) != 3:
            fail(f"new page {panel['key']}: {len(series)} series groups")
        for _sgrp, line, markers in series:
            path = line._element.find(f".//{A}pathLst/{A}path")
            if len(path) != panel["n"]:
                fail(f"new page {panel['key']}: line has {len(path)} points")
    if "D-D’" not in slide.notes_slide.notes_text_frame.text:
        fail("notes lost the D-D’ source line")
    if "B-D’" in slide.notes_slide.notes_text_frame.text:
        fail("notes still cite B-D’ as one source")

    RECORD.mkdir(parents=True, exist_ok=True)
    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/323_fig2_DD_full_dataset_symmetry_deck.py",
        "source_deck": {"path": str(DECK), "sha256": deck_sha},
        "output_deck": {"path": str(OUT), "sha256": sha256(OUT),
                        "bytes": OUT.stat().st_size, "slides": 1},
        "inputs": [{"path": str(p), "sha256": sha256(p)}
                   for p in (OLD_TABLE, NEW_TABLE, OLD_SVG, NEW_SVG)],
        "panels": report,
        "gates": {
            "old_fit_max_residual_emu": 2,
            "series_per_panel": 3,
            "markers_D": 98, "markers_Dprime": 200,
            "other_top_level_shapes_unchanged": True,
            "pictures": 3, "slide_number": 4, "slides": 1,
            "source_deck_unchanged": True,
            "notes_split_B-C_and_D-D": True,
        },
    }
    (RECORD / "run_manifest_323.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print(f"[323] wrote {OUT}")
    for row in report:
        print(f"[323] {row['panel']} {row['volume']}: "
              f"{row['old_share_t3_or_r01']:.4f}->{row['new_share_t3_or_r01']:.4f}"
              f" ... {row['old_share_end']:.4f}->{row['new_share_end']:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())