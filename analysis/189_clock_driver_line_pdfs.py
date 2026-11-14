#!/usr/bin/env python
"""189 — PDFs for the validated clock lines and the low-specificity candidates.

Deliverable 1
    `clock_validated_32types_skeleton_flylight.pdf`: one A4-landscape page per
    validated type. Left/top: the type's FlyLight original (JRC2018 aligned
    stack) with its FAFB target skeletons; bottom: a skeleton-only reference of
    every FAFB cell of the type and the line/coverage/Yoshii-2019 metadata.
    APDN3a has no FlyLight original and falls back to the NeuronBridge CDM.

Deliverable 2
    `clock_driver_line_candidates.pdf`: the not-so-specific candidate list.
    Summary tables give (a) the top lines per classical clock group — more than
    one line per group, (b) the multi-group lines, and (c) the full Yoshii 2019
    cross-check. Then one page per candidate line with the union skeleton panel
    (all cells the line labels in any sample, coloured by group) and the
    FlyLight original/CDM of its best page sample with the page-sample
    skeletons, plus observed-vs-paper group counts.

Inputs
    data/clock_validated_32types/driver_lines/
        clock_32types_driver_lines.csv, s_cpdn3_broad_lines.csv,
        candidate_lines.csv, candidate_pages.csv, line_group_coverage.csv,
        line_cells.csv, yoshii2019_table1.csv
    data/processed/clock_driver_lines/{swc_fafb,lm_images,lm2em_cache,flylight}
    FlyWire FAFB v783 / male-CNS v0.9 / NeuronBridge v3_10_0 CDS 30k.

Run
    python analysis/189_clock_driver_line_pdfs.py --pdf validated
    python analysis/189_clock_driver_line_pdfs.py --pdf candidates
    python analysis/189_clock_driver_line_pdfs.py --pdf all
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from PIL import Image
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (Image as RLImage, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be

OUT = be.PROJECT / "data" / "clock_validated_32types" / "driver_lines"
WORK = be.PROCESSED / "clock_driver_lines"
TYPE_DIR = be.PROJECT / "data" / "clock_validated_32types"
SWC = WORK / "swc_fafb"
LM = WORK / "lm_images"
CACHE = WORK / "lm2em_cache"
PANELS = WORK / "pdf_panels"
SCALE = 0.518
PDF_VALID = OUT / "clock_validated_32types_skeleton_flylight.pdf"
PDF_CAND = OUT / "clock_driver_line_candidates.pdf"

GROUPS = ["DN1a", "DN1p", "DN2", "DN3", "LNd", "s-LNv", "l-LNv",
          "5ths-LNv", "LPN", "APDN3"]
GROUP_COLORS = {
    "DN1a": "#4c9be8", "DN1p": "#f08a2e", "DN2": "#43b76a",
    "DN3": "#e05252", "LNd": "#a06cd5", "s-LNv": "#b07a5a",
    "l-LNv": "#e06cb4", "5ths-LNv": "#9aa0a6", "LPN": "#b8b52c",
    "APDN3": "#2fc7c9",
}

final = pd.read_csv(OUT / "clock_32types_driver_lines.csv")
broad = pd.read_csv(OUT / "s_cpdn3_broad_lines.csv")
cand = pd.read_csv(OUT / "candidate_lines.csv")
cov = pd.read_csv(OUT / "line_group_coverage.csv")
paper = pd.read_csv(OUT / "yoshii2019_table1.csv")
pages_df = pd.read_csv(OUT / "candidate_pages.csv", dtype={"image_id": str})
line_cells = pd.read_csv(OUT / "line_cells.csv",
                         dtype={"source_bodyId": str, "bodyId": str})
fafb = pd.read_csv(TYPE_DIR / "FAFB_validated_242_32types.csv",
                   dtype={"bodyId": str})
mcns = pd.read_csv(TYPE_DIR / "MCNS_validated_245_32types.csv",
                   dtype={"bodyId": str})
roster = pd.concat([fafb.assign(ds="FAFB"), mcns.assign(ds="MCNS")],
                   ignore_index=True)
paper_idx = paper.drop_duplicates("line_norm").set_index("line_norm")

styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=styles["Title"], fontName="Helvetica-Bold",
                    fontSize=15, leading=18, spaceAfter=1)
H2 = ParagraphStyle("H2", parent=styles["Title"], fontName="Helvetica-Bold",
                    fontSize=20, leading=24, spaceAfter=4)
SUB = ParagraphStyle("SUB", parent=styles["Normal"], fontName="Helvetica",
                     fontSize=8, leading=10, textColor=colors.HexColor("#555555"))
BODY = ParagraphStyle("BODY", parent=styles["Normal"], fontName="Helvetica",
                      fontSize=8.2, leading=10.6)
SMALL = ParagraphStyle("SMALL", parent=styles["Normal"], fontName="Helvetica",
                       fontSize=6.4, leading=7.8)
SMALLB = ParagraphStyle("SMALLB", parent=styles["Normal"],
                        fontName="Helvetica-Bold", fontSize=6.4, leading=7.8)
TINY = ParagraphStyle("TINY", parent=styles["Normal"], fontName="Helvetica",
                      fontSize=5.9, leading=7.0)


def group_of(t: str) -> str:
    if not isinstance(t, str):
        return ""
    if t == "DN1a":
        return "DN1a"
    if t.startswith("DN1p"):
        return "DN1p"
    if t == "DN2":
        return "DN2"
    if t.startswith("s-CPDN3"):
        return "DN3"
    if t.startswith("LNd_CRY"):
        return "LNd"
    if t == "s-LNv":
        return "s-LNv"
    if t == "l-LNv":
        return "l-LNv"
    if t == "5th-LNv":
        return "5ths-LNv"
    if t == "LPN":
        return "LPN"
    if t.startswith("APDN3"):
        return "APDN3"
    return ""


def slug(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", str(s)).strip("_")


def segs(body_id: str):
    p = SWC / f"{body_id}.swc"
    if not p.exists():
        return None
    pts, par = {}, {}
    for line in open(p):
        if line.startswith("#"):
            continue
        q = line.split()
        if len(q) < 7:
            continue
        pts[int(q[0])] = (float(q[2]) / SCALE, float(q[3]) / SCALE)
        par[int(q[0])] = int(q[6])
    a = np.asarray([[pts[b], pts[a]] for a, b in par.items() if b in pts])
    return a if len(a) else None


def flat(ss):
    return [s for arr in ss for s in arr] if ss else []


def panel(out: Path, cells: dict[str, list[str]], colors_: dict[str, str],
          base: str | None = None) -> None:
    PANELS.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=(1210 / 200, 566 / 200), dpi=200)
    ax = fig.add_axes([0, 0, 1, 1])
    if base:
        ax.imshow(np.array(Image.open(base).convert("RGB")))
    else:
        fig.patch.set_facecolor("#050505")
        ax.set_facecolor("#050505")
    ax.set_xlim(0, 1210)
    ax.set_ylim(566, 0)
    ax.axis("off")
    drew = False
    for g, ids in cells.items():
        ss = [s for s in (segs(str(b)) for b in ids) if s is not None]
        if not ss:
            continue
        drew = True
        col = colors_.get(g, "#ffffff")
        if base:
            ax.add_collection(LineCollection(flat(ss), colors="#000000",
                                             linewidths=1.0, alpha=0.55))
        ax.add_collection(LineCollection(flat(ss), colors=col,
                                         linewidths=0.5, alpha=0.9))
    if not drew and base is None:
        ax.text(605, 283, "no FAFB skeleton available", color="#dddddd",
                fontsize=9, ha="center", va="center")
    fig.savefig(out, dpi=200, facecolor="black", pad_inches=0)
    plt.close(fig)


def cache_cells(iid: str, type_filter: str | None = None) -> pd.DataFrame:
    p = CACHE / f"{iid}.parquet"
    if not p.exists():
        return pd.DataFrame(columns=["ds", "type32", "bodyId", "score"])
    d = pd.read_parquet(p)
    d = d[d.score >= 30000]
    if type_filter is not None:
        if type_filter == "s-CPDN3-group":
            d = d[d.type32.astype(str).str.startswith("s-CPDN3")]
        else:
            d = d[d.type32 == type_filter]
    return d


def cells_by_group_from(df: pd.DataFrame, group_col: str = "group") -> dict:
    out = {}
    for g, x in df.groupby(group_col):
        ids = [str(b) for b in x.bodyId.drop_duplicates()]
        if ids:
            out[g] = ids
    return out


def default_mip(line: str, sample: str):
    sel = pd.read_csv(WORK / "flylight_selection.csv")
    x = sel[(sel.line == line) & (sel["sample"].astype(str) == str(sample))]
    if len(x):
        s = x.iloc[0]
        for col in ("multichannel", "signals"):
            fn = s.get(col)
            if isinstance(fn, str) and fn:
                p = WORK / "flylight" / line / fn
                if p.exists():
                    field = next((k for k in ("20x-brain", "40x-central", "20x-VNC",
                                              "40x-VNC", "40x-metathoracic")
                                  if k in fn), "MIP")
                    return p, field
    for pat in ("*multichannel_mip.png", "*signals_mip.png"):
        hits = sorted((WORK / "flylight" / line).glob(pat))
        if hits:
            fn = hits[0].name
            field = next((k for k in ("20x-brain", "40x-central", "20x-VNC",
                                      "40x-VNC", "40x-metathoracic")
                          if k in fn), "MIP")
            return hits[0], field
    return None, None

def paper_value(line: str, group: str):
    if line not in paper_idx.index:
        return "not in Yoshii Table 1"
    if group not in paper.columns:
        return "not tabulated"
    v = paper_idx.loc[line, group]
    if isinstance(v, pd.Series):
        v = v.iloc[0]
    return str(v)


def paper_label(line: str, group: str) -> str:
    if group == "APDN3":
        return "APDN3: not a Table 1 group"
    v = paper_value(line, group)
    return f"{group}: {v}"


def paper_line_groups(line: str) -> str:
    if line not in paper_idx.index:
        return "not in Table 1"
    v = paper_idx.loc[line, "paper_groups"]
    return str(v) if isinstance(v, str) else ""


def table(data, widths, font=SMALL, header=True, align="LEFT"):
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    style = [
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#c8c8c8")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("FONTSIZE", (0, 0), (-1, -1), 6.3),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2),
        ("TOPPADDING", (0, 0), (-1, -1), 1.2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1.2),
    ]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#24313b")),
                  ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                  ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
        for i in range(1, len(data)):
            if i % 2 == 0:
                style.append(("BACKGROUND", (0, i), (-1, i),
                              colors.HexColor("#f3f5f7")))
    t.setStyle(TableStyle(style))
    return t


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 6)
    canvas.setFillColor(colors.HexColor("#777777"))
    canvas.drawString(10 * mm, 5 * mm,
                      "clock-production · 2026-11-02 · NeuronBridge v3_10_0 CDS 30k · "
                      "FlyLight JRC2018 original · Yoshii/Sekiguchi 2019")
    canvas.drawRightString(287 * mm, 5 * mm, str(doc.page))
    canvas.restoreState()


def cover_validated() -> list:
    n_types = len(final)
    n_lines = final.recommended_line.nunique()
    n_img = sum(default_mip(r.recommended_line, r.best_sample_slide)[0] is not None
                for r in final.itertuples(index=False))
    story = [Spacer(1, 10 * mm), Paragraph("Validated clock neuron driver lines", H2),
             Paragraph("Skeleton + default FlyLight image for the 32 validated types", H1),
             Spacer(1, 5 * mm),
             Paragraph(
                 f"{n_types} validated types · {n_lines} recommended lines · "
                 f"{n_img}/{n_types} with a default FlyLight image · "
                 "242 FAFB + 245 male-CNS clock cells.", BODY),
             Spacer(1, 4 * mm),
             Paragraph(
                 "Each type page shows the default fluorescent image downloaded by "
                 "the DROCAT FlyLight tab (multichannel MIP, or signals MIP when the "
                 "multichannel is absent), plus a cyan skeleton-only reference of "
                 "every FAFB cell of the type. The MIP is an unaligned projection, so "
                 "the target skeletons are shown in the reference panel rather than "
                 "drawn on it; the registered overlay remains in the 187 2×2 panels. "
                 "Lines whose default set has no MIP (Gen1-only/APDN3a) use the "
                 "NeuronBridge CDM, where white target skeletons are overlaid. The "
                 "metadata gives the line class and coverage, off-clock and non-clock "
                 "counts at 30k/25k, and the line's reported count in the matching "
                 "group of Sekiguchi et al. (J Biol Rhythms 2020;35:207-213, "
                 "doi:10.1177/0748730419895154; online 2019), Table 1. Paper counts "
                 "are anti-GFP cells per hemisphere and are shown beside, not "
                 "substituted for, the cross-volume counts.", BODY),
             Spacer(1, 4 * mm)]
    legend = [["", "symbol", "meaning"]]
    legend.append([Paragraph('<font color="#66d9ef">■</font>', SMALL),
                   Paragraph("cyan", SMALL),
                   Paragraph("all FAFB cells of the type (skeleton reference)", SMALL)])
    legend.append([Paragraph('<font color="#ffffff">■</font>', SMALL),
                   Paragraph("white", SMALL),
                   Paragraph("FAFB target skeletons (CDM fallback page only)", SMALL)])
    legend.append([Paragraph('<font color="#e05252">■</font>', SMALL),
                   Paragraph("red", SMALL),
                   Paragraph("s-CPDN3 / DN3 (candidate pages)", SMALL)])
    story.append(table(legend, [10 * mm, 22 * mm, 220 * mm]))
    story.append(Spacer(1, 4 * mm))
    story.append(Paragraph(
        "APDN3a SS46059 has no default MIP for its 2022 sample: its page uses the "
        "NeuronBridge CDM and is marked as such. s-CPDN3a2 SS45015 is male-CNS-only "
        "in the matched sample, so no FAFB skeleton can be overlaid; the page says "
        "so.", SMALL))
    return story


def summary_validated() -> list:
    rows = [[Paragraph("Type", SMALLB), Paragraph("Line", SMALLB),
             Paragraph("Class", SMALLB), Paragraph("Cov.", SMALLB),
             Paragraph("Target F/M", SMALLB), Paragraph("Off 30k/25k", SMALLB),
             Paragraph("Non-clock", SMALLB), Paragraph("Yoshii 2019 (group: count)", SMALLB),
             Paragraph("Alternative", SMALLB)]]
    for r in final.itertuples(index=False):
        g = group_of(r.type32)
        pv = paper_label(r.recommended_line, g) if g else "APDN3: not a Table 1 group"
        rows.append([Paragraph(r.type32, SMALL),
                     Paragraph(r.recommended_line, SMALL),
                     Paragraph(r.specificity_class, SMALL),
                     Paragraph(f"{r.coverage:.0%}", SMALL),
                     Paragraph(f"{r.target_fafb}/{r.fafb_total} · "
                               f"{r.target_mcns}/{r.mcns_total}", SMALL),
                     Paragraph(f"{r.off_clock_30k} / {r.off_clock_25k}", SMALL),
                     Paragraph(str(r.nonclock_30k), SMALL),
                     Paragraph(pv, SMALL),
                     Paragraph(str(r.alternative_line) if isinstance(
                         r.alternative_line, str) else "", SMALL)])
    return [Paragraph("Validated list — one recommended line per type", H1),
            Spacer(1, 1.5 * mm),
            table(rows, [28 * mm, 17 * mm, 20 * mm, 10 * mm, 24 * mm,
                         18 * mm, 14 * mm, 88 * mm, 48 * mm])]


def validated_page(i: int, r) -> list:
    type32 = r.type32
    iid = str(r.best_image_id)
    ref_ids = roster[(roster.ds == "FAFB") & (roster.type32 == type32)].bodyId.tolist()
    skel_path = PANELS / f"valid_{i:02d}_{slug(type32)}_skel.png"
    panel(skel_path, {"target": ref_ids}, {"target": "#66d9ef"})
    ov_cells = cache_cells(iid, "s-CPDN3-group" if type32.startswith("s-CPDN3") else type32)
    ov_cells = ov_cells[ov_cells.ds == "FAFB"]
    target_ids = ov_cells.bodyId.drop_duplicates().tolist() if len(ov_cells) else []
    mip, field = default_mip(r.recommended_line, r.best_sample_slide)
    g = group_of(type32)
    pv = paper_label(r.recommended_line, g) if g else "APDN3: not a Table 1 group"
    n_target = len(target_ids)
    if mip is not None:
        base_label = f"Default FlyLight fluorescent image · {field} multichannel MIP (unaligned)"
        top = RLImage(str(mip), width=130 * mm, height=130 * mm)
        top.hAlign = "CENTER"
        overlay_label = f"{n_target} FAFB target skeletons in the reference panel (MIP unaligned)"
        subtitle = f"{base_label} · reference skeletons cyan"
    else:
        base = str(LM / f"{iid}.png")
        base_label = "NeuronBridge CDM — no default MIP for this sample"
        ov_path = PANELS / f"valid_{i:02d}_{slug(type32)}_overlay.png"
        panel(ov_path, {"target": target_ids}, {"target": "#ffffff"}, base=base)
        top = RLImage(str(ov_path), width=277 * mm, height=129.6 * mm)
        overlay_label = f"{n_target} FAFB skeletons · CDM"
        subtitle = f"{base_label} · target skeletons white · reference skeletons cyan"
    meta = [
        [Paragraph("Line", SMALLB), Paragraph(r.recommended_line, SMALL),
         Paragraph("Class", SMALLB), Paragraph(r.specificity_class, SMALL)],
        [Paragraph("Coverage", SMALLB),
         Paragraph(f"{r.coverage:.0%} · {r.target_fafb}/{r.fafb_total} FAFB · "
                   f"{r.target_mcns}/{r.mcns_total} male-CNS", SMALL),
         Paragraph("Image", SMALLB),
         Paragraph(overlay_label, SMALL)],
        [Paragraph("Off-clock", SMALLB),
         Paragraph(f"{r.off_clock_30k} at 30k · {r.off_clock_25k} at 25k", SMALL),
         Paragraph("Non-clock", SMALLB),
         Paragraph(f"{r.nonclock_30k} at 30k · precision {r.precision_clock_30k:.2f} "
                   f"clock / {r.precision_all_30k:.2f} all", SMALL)],
        [Paragraph("Yoshii 2019", SMALLB),
         Paragraph(pv, SMALL),
         Paragraph("Alternative", SMALLB),
         Paragraph(str(r.alternative_line) if isinstance(r.alternative_line, str) else "—", SMALL)],
        [Paragraph("Visual", SMALLB),
         Paragraph(str(r.visual_verdict) if isinstance(r.visual_verdict, str)
                   else "—", SMALL), "", ""],
    ]
    mt = table(meta, [20 * mm, 95 * mm, 18 * mm, 85 * mm], header=False)
    mt.setStyle(TableStyle([("SPAN", (1, 4), (3, 4)),
                            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#eef1f4")),
                            ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#eef1f4"))]))
    sk = RLImage(str(skel_path), width=72 * mm, height=33.7 * mm)
    bottom = Table([[sk, mt]], colWidths=[74 * mm, 203 * mm])
    bottom.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    return [Paragraph(f"{i}/32 · <b>{type32}</b> — {r.recommended_line}", H1),
            Paragraph(subtitle, SUB),
            Spacer(1, 1.5 * mm),
            top,
            Spacer(1, 1.5 * mm),
            bottom]


def build_validated() -> None:
    doc = SimpleDocTemplate(str(PDF_VALID), pagesize=landscape(A4),
                            leftMargin=10 * mm, rightMargin=10 * mm,
                            topMargin=7 * mm, bottomMargin=9 * mm,
                            title="Validated clock driver lines — skeleton + FlyLight")
    story = cover_validated()
    story.append(PageBreak())
    story += summary_validated()
    story.append(PageBreak())
    for i, r in enumerate(final.itertuples(index=False), 1):
        story += validated_page(i, r)
        story.append(PageBreak())
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(f"[189] wrote {PDF_VALID} ({PDF_VALID.stat().st_size / 1e6:.1f} MB)")


def candidate_cover() -> list:
    n_paper = len(paper)
    n_obs = cand.in_paper.sum()
    conf = cand.paper_status.str.startswith("confirmed").sum()
    part = cand.paper_status.str.startswith("partial").sum()
    notc = (cand.paper_status == "not confirmed").sum()
    only = (cand.paper_status == "paper only; no CDS group").sum()
    story = [Spacer(1, 8 * mm),
             Paragraph("Clock driver-line candidates", H2),
             Paragraph("More than one line per group, and lines spanning several groups", H1),
             Spacer(1, 4 * mm),
             Paragraph(
                 f"{len(cand):,} lines with at least one clock match; "
                 f"{(cand.n_groups >= 3).sum()} span ≥3 classical groups; "
                 f"{n_paper} lines in Yoshii/Sekiguchi 2019, of which {n_obs} are "
                 f"matched in NeuronBridge CDS ({conf} confirmed, {part} partial, "
                 f"{notc} not confirmed, {only} paper-only, {n_paper - n_obs} not in "
                 f"CDS).", BODY),
             Spacer(1, 3 * mm),
             Paragraph(
                 "<b>Union</b> counts every clock cell the line matches in any "
                 "NeuronBridge sample (EM→LM, best per cell). <b>Page</b> counts the "
                 "cells in the one sample shown on the line page (LM→EM cache where "
                 "available). The two differ: a line can reach more cells across "
                 "samples than in one brain. <b>Paper</b> is the anti-GFP count per "
                 "hemisphere in Table 1 of Sekiguchi et al. (J Biol Rhythms "
                 "2020;35:207-213; online 2019); counts are not equated.", BODY),
             Spacer(1, 3 * mm),
             Paragraph(
                 "Summary tables: (A) top lines for each classical group, including "
                 "several alternatives per group; (B) the multi-group lines; "
                 "(C) the complete Yoshii 2019 cross-check. The line pages then show "
                 "the union skeletons (left) and the default fluorescent FlyLight MIP "
                 "(unaligned) or the CDM fallback, with the page sample's counts in "
                 "the group table.", BODY),
             Spacer(1, 4 * mm)]
    legend = [["", "group", "", "group"]]
    half = (len(GROUPS) + 1) // 2
    for j in range(half):
        row = []
        for k in (j, j + half):
            if k < len(GROUPS):
                g = GROUPS[k]
                row += [Paragraph(f'<font color="{GROUP_COLORS[g]}">■</font>', SMALL),
                        Paragraph(g, SMALL)]
            else:
                row += ["", ""]
        legend.append(row)
    story.append(table(legend, [8 * mm, 40 * mm, 8 * mm, 40 * mm]))
    return story


def table_a() -> list:
    rows = [[Paragraph("Group", SMALLB), Paragraph("#", SMALLB),
             Paragraph("Line", SMALLB), Paragraph("Union n / group (%)", SMALLB),
             Paragraph("Page n", SMALLB), Paragraph("F/M union", SMALLB),
             Paragraph("Yoshii 2019 (group: count)", SMALLB),
             Paragraph("Paper status", SMALLB)]]
    for g in GROUPS:
        x = cov[cov.group == g].sort_values("n_union", ascending=False).head(6)
        for j, r in enumerate(x.itertuples(index=False), 1):
            cl = cand[cand.line == r.line]
            pv = paper_label(r.line, g)
            st = str(cl.paper_status.iloc[0]) if len(cl) and isinstance(
                cl.paper_status.iloc[0], str) else "not in Table 1"
            rows.append([Paragraph(g, SMALL), Paragraph(str(j), SMALL),
                         Paragraph(r.line, SMALL),
                         Paragraph(f"{r.n_union}/{r.denominator} ({r.coverage_union:.0%})", SMALL),
                         Paragraph(str(r.n_page), SMALL),
                         Paragraph(f"{r.n_union_fafb}/{r.n_union_mcns}", SMALL),
                         Paragraph(pv, SMALL), Paragraph(st, SMALL)])
    return [Paragraph("A · Lines per classical clock group (top 6 by union coverage)", H1),
            Paragraph("A line can appear under several groups; that is the point. "
                      "Union = any sample; page = the single sample used on its page.", SUB),
            Spacer(1, 1.5 * mm),
            table(rows, [13 * mm, 6 * mm, 16 * mm, 30 * mm, 12 * mm, 14 * mm,
                         86 * mm, 100 * mm])]


def table_b() -> list:
    x = cand[cand.n_groups >= 3].sort_values("total_clock", ascending=False).head(40)
    rows = [[Paragraph("Line", SMALLB), Paragraph("Union groups (cells)", SMALLB),
             Paragraph("Total", SMALLB), Paragraph("Yoshii 2019 groups", SMALLB),
             Paragraph("Paper status", SMALLB), Paragraph("Page", SMALLB)]]
    pm = pages_df.set_index("line").to_dict("index")
    for r in x.itertuples(index=False):
        rows.append([Paragraph(r.line, SMALL),
                     Paragraph(str(r.groups_summary).replace(",", ", "), SMALL),
                     Paragraph(str(r.total_clock), SMALL),
                     Paragraph(paper_line_groups(r.line), SMALL),
                     Paragraph(str(r.paper_status), SMALL),
                     Paragraph("yes" if r.line in pm else "—", SMALL)])
    return [Paragraph("B · Lines spanning several clock groups (top 40 by union)", H1),
            Paragraph("≥3 groups with at least 2 cells each. This is the "
                      "'not so specific' set: useful for broad labelling, not for "
                      "single-group targeting.", SUB),
            Spacer(1, 1.5 * mm),
            table(rows, [16 * mm, 105 * mm, 10 * mm, 70 * mm, 60 * mm, 10 * mm])]


def table_c() -> list:
    rows = [[Paragraph("Yoshii 2019 line", SMALLB), Paragraph("Paper counts (Table 1)", SMALLB),
             Paragraph("Observed union groups", SMALLB),
             Paragraph("Status", SMALLB), Paragraph("In CDS", SMALLB)]]
    cmap = cand.drop_duplicates("line").set_index("line").to_dict("index")
    for _, r in paper.iterrows():
        obs = cmap.get(r["line_norm"])
        gs = obs.get("groups_summary") if obs else None
        oc = str(gs).replace(",", ", ") if isinstance(gs, str) and gs else "—"
        st = str(obs["paper_status"]) if obs else "not in NeuronBridge CDS"
        counts = "; ".join(
            f"{g}:{r[g]}" for g in GROUPS[:9]
            if str(r[g]) not in ("0", "0.0", ""))
        rows.append([Paragraph(str(r["line"]), SMALL), Paragraph(counts, TINY),
                     Paragraph(oc, TINY), Paragraph(st, TINY),
                     Paragraph("yes" if obs else "no", SMALL)])
    return [Paragraph("C · Yoshii/Sekiguchi 2019 Table 1 cross-check", H1),
            Paragraph("All 75 reported lines. Paper counts are per hemisphere; "
                      "'—' / 'not in CDS' means NeuronBridge has no CDS match for "
                      "that line and the line cannot be validated here.", SUB),
            Spacer(1, 1.5 * mm),
            table(rows, [20 * mm, 95 * mm, 85 * mm, 60 * mm, 12 * mm])]


def candidate_page(r) -> list:
    line = r.line
    iid = str(r.image_id)
    u = line_cells[(line_cells.line == line) & (line_cells.ds == "FAFB")].copy()
    u = u.rename(columns={"source_bodyId": "bodyId"})
    u["group"] = u["group"].fillna(u.type32.map(group_of))
    u = u[u.type32.notna()]
    union = cells_by_group_from(u)
    pc = cache_cells(iid)
    pc = pc[(pc.ds == "FAFB") & pc.type32.notna()].copy()
    pc["group"] = pc.type32.map(group_of)
    pagecells = cells_by_group_from(pc)
    skel_path = PANELS / f"cand_{slug(line)}_skel.png"
    panel(skel_path, union, GROUP_COLORS)
    mip, field = default_mip(line, r.sample)
    if mip is not None:
        top = RLImage(str(mip), width=130 * mm, height=130 * mm)
        top.hAlign = "CENTER"
        subtitle = (f"Default FlyLight fluorescent image · {field} multichannel MIP "
                    f"(unaligned) · union skeletons left; page-sample skeletons are "
                    f"not overlaid")
    else:
        base = r.original if isinstance(r.original, str) and r.original else r.cdm
        if not isinstance(base, str) or not base:
            base = str(LM / f"{iid}.png")
        label = ("FlyLight aligned original (JRC2018)"
                 if isinstance(r.original, str) and r.original
                 else "NeuronBridge CDM — no original matched")
        ov_path = PANELS / f"cand_{slug(line)}_overlay.png"
        panel(ov_path, pagecells, GROUP_COLORS, base=base)
        top = RLImage(str(ov_path), width=277 * mm, height=129.6 * mm)
        subtitle = (f"{label} · group colours · union skeletons left, page-sample "
                    f"skeletons on the image")
    gx = cov[cov.line == line].copy()
    gx = gx[gx.group.isin(GROUPS)]
    gx = gx[(gx.n_union >= 2) | (gx.n_page >= 2)]
    gx["order"] = gx.group.map({g: i for i, g in enumerate(GROUPS)})
    gx = gx.sort_values("order")
    head = [Paragraph("Group", SMALLB), Paragraph("Union", SMALLB),
            Paragraph("Page", SMALLB), Paragraph("Paper", SMALLB)]
    mrows = [head]
    for q in gx.itertuples(index=False):
        pv = paper_value(line, q.group)
        if pv in ("not in Yoshii Table 1", "not tabulated"):
            pv = "—"
        mrows.append([
            Paragraph(f'<font color="{GROUP_COLORS.get(q.group, "#ffffff")}">■</font> '
                      f'{q.group}', SMALL),
            Paragraph(f"{q.n_union}/{q.denominator} ({q.coverage_union:.0%})", SMALL),
            Paragraph(f"{q.n_page}/{q.denominator} ({q.coverage_page:.0%})", SMALL),
            Paragraph(pv, SMALL)])
    if len(mrows) == 1:
        mrows.append([Paragraph("no group ≥2 cells", SMALL), "", "", ""])
    mt = table(mrows, [18 * mm, 28 * mm, 28 * mm, 34 * mm], header=True)
    meta = [
        [Paragraph("Line", SMALLB), Paragraph(line, SMALL),
         Paragraph("Page sample", SMALLB),
         Paragraph(str(r.sample) if isinstance(r.sample, str) and r.sample else "—", SMALL)],
        [Paragraph("Union", SMALLB),
         Paragraph(f"{int(r.union_total)} cells · {int(r.n_groups)} groups", SMALL),
         Paragraph("Why selected", SMALLB), Paragraph(str(r.why), SMALL)],
        [Paragraph("Yoshii 2019", SMALLB),
         Paragraph(paper_line_groups(line), SMALL),
         Paragraph("Status", SMALLB), Paragraph(str(r.paper_status), SMALL)],
    ]
    mt2 = table(meta, [14 * mm, 40 * mm, 14 * mm, 29 * mm], header=False)
    mt2.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#eef1f4")),
                             ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#eef1f4"))]))
    sk = RLImage(str(skel_path), width=70 * mm, height=32.7 * mm)
    bottom = Table([[sk, mt, mt2]], colWidths=[72 * mm, 108 * mm, 97 * mm])
    bottom.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                ("RIGHTPADDING", (0, 0), (-1, -1), 2)]))
    return [Paragraph(f"<b>{line}</b> — {int(r.n_groups)} clock groups, "
                      f"{int(r.union_total)} cells (union)", H1),
            Paragraph(subtitle, SUB),
            Spacer(1, 1.5 * mm),
            top,
            Spacer(1, 1.5 * mm),
            bottom]


def build_candidates() -> None:
    doc = SimpleDocTemplate(str(PDF_CAND), pagesize=landscape(A4),
                            leftMargin=10 * mm, rightMargin=10 * mm,
                            topMargin=7 * mm, bottomMargin=9 * mm,
                            title="Clock driver-line candidates — multiple lines and groups")
    story = candidate_cover()
    story.append(PageBreak())
    story += table_a()
    story.append(PageBreak())
    story += table_b()
    story.append(PageBreak())
    story += table_c()
    story.append(PageBreak())
    for r in pages_df.itertuples(index=False):
        story += candidate_page(r)
        story.append(PageBreak())
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(f"[189] wrote {PDF_CAND} ({PDF_CAND.stat().st_size / 1e6:.1f} MB)")


def manifest() -> None:
    path = OUT / "manifest.json"
    m = json.loads(path.read_text()) if path.exists() else {}
    m.setdefault("counts", {}).update(
        yoshii2019_lines=len(paper),
        candidate_lines=len(cand),
        multi_group_lines=int((cand.n_groups >= 3).sum()),
        candidate_pages=len(pages_df),
        pdf_validated=PDF_VALID.name,
        pdf_candidates=PDF_CAND.name,
    )
    m["pdfs"] = {
        "validated": {"file": PDF_VALID.name,
                      "bytes": PDF_VALID.stat().st_size if PDF_VALID.exists() else 0,
                      "pages": 2 + len(final)},
        "candidates": {"file": PDF_CAND.name,
                       "bytes": PDF_CAND.stat().st_size if PDF_CAND.exists() else 0,
                       "line_pages": len(pages_df)},
    }
    vm = [r for r in final.itertuples(index=False)
          if default_mip(r.recommended_line, r.best_sample_slide)[0] is not None]
    pm = [r for r in pages_df.itertuples(index=False)
          if default_mip(r.line, str(r.sample))[0] is not None]
    m["pdf_images"] = {
        "source": "DROCAT FlyLight tab default MIP (multichannel, else signals); CDM fallback",
        "validated_default_mip": len(vm),
        "validated_cdm": [r.type32 for r in final.itertuples(index=False)
                          if default_mip(r.recommended_line, r.best_sample_slide)[0] is None],
        "candidate_default_mip": len(pm),
        "candidate_cdm": [r.line for r in pages_df.itertuples(index=False)
                          if default_mip(r.line, str(r.sample))[0] is None],
    }
    m["files"] = sorted(p.name for p in OUT.iterdir() if p.is_file())
    path.write_text(json.dumps(m, indent=2))
    print(f"[189] manifest updated: {m['counts']['pdf_validated']}, "
          f"{m['counts']['pdf_candidates']}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pdf", choices=["validated", "candidates", "all"],
                    default="all")
    args = ap.parse_args()
    if args.pdf in ("validated", "all"):
        build_validated()
    if args.pdf in ("candidates", "all"):
        build_candidates()
    manifest()


if __name__ == "__main__":
    main()
