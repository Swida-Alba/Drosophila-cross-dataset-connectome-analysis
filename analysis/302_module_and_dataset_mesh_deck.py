"""302 — rebuild the sub-brain deck as ROI-module pages PLUS full dataset meshes.

Question: where do the four global compartments sit (MCNS-basis ROI meshes),
and what does each dataset's full brain + VNC envelope look like — in one deck,
without either view replacing the other?

Inputs: data/global_module_compartments/tables/03_global_module_scope.csv
(MCNS membership counts); analysis/04_export_clock_profiles.py BRAIN_MESH_HEX
and MESH_ALPHA_ALL (theme hues; full-mesh alpha 0.02 FAFB/MCNS, 0.03 BANC);
DROCAT visualize_skeleton dataset_view_cameras (per-dataset front/top/bottom).
Outputs: figures/type_mapper-sub-brain-modules.pptx (8 slides: cover, optic,
central brain, VNC, GNG/SEZ, dataset mesh grid at 2/2/3%, dataset mesh grid
at 10%, summary); scenes under
data/processed/global_module_compartments/{module_positions,dataset_meshes}/;
records/2026-11-16_global-module-compartments/run_manifest_302.json.
Targets DROCAT v4.5.0 (ba000de7 at authoring); datasets male-cns:v1.0,
flywire_FAFB_v783, banc_v888.

Supersedes 297 (dataset meshes only) and restores 291's ROI-module pages as
column grids: the MCNS column carries the purple #9467bd ROI/VNC mesh at 30%
over the native male-CNS brain mesh in theme #1F77B4 at 5%, beside FAFB and
BANC columns carrying the SAME module ROI meshes in purple at 30% over their
native brain meshes at 5% (male-cns meshes bridged into FAFB/BANC space
by the backend; no VNC mesh on non-VNC pages). The VNC page omits FAFB
(brain-only dataset) and shows the BANC native VNC mesh in purple at 30%.
Dataset grid scenes carry the native brain + VNC mesh in the dataset theme at
2% (FAFB/MCNS) / 3% (BANC), and again at 10%.

The central-brain column uses a derived ``CBNOGNG`` mesh — the repaired union
of the 79 named CentralBrain child ROIs from the NeuPrint male-cns hierarchy
minus the GNG (built once per native space; stored under
data/processed/global_module_compartments/mesh_derivations/). The GNG region
is empty by construction rather than a cavity inside the envelope; the
unlabelled "CentralBrain-unspecified" territory has no mesh and is omitted.
All cameras come from the backend's per-dataset family at distance 2.5 —
297's hand-copied default-family eye (0,0,-1.75) was BANC's BOTTOM direction
and clipped the elongated brain+VNC; BANC front is eye (0,-2.5,0), up (0,0,1).
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import polars as pl
from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import drocat_backend as be

be.use_drocat()
from visualize_skeleton import (  # noqa: E402
    VisualizeSkeleton, WebDriverExportSession, dataset_view_cameras)

RECORD = ROOT / "records" / "2026-11-16_global-module-compartments"
TABLES = ROOT / "data" / "global_module_compartments" / "tables"
OUT_MOD = ROOT / "data" / "processed" / "global_module_compartments" / "module_positions"
OUT_DS = ROOT / "data" / "processed" / "global_module_compartments" / "dataset_meshes"
DECK = ROOT / "figures" / "type_mapper-sub-brain-modules.pptx"
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
RENDER_DATE = f"{STAMP[:4]}-{STAMP[4:6]}-{STAMP[6:8]}"
INK = RGBColor(0x33, 0x33, 0x33)
MUTED = RGBColor(0x66, 0x66, 0x66)
LIGHT = RGBColor(0xF3, 0xEF, 0xF8)
PURPLE = RGBColor(0x94, 0x67, 0xBD)
ROI_RGB = (148, 103, 189)
ROI_ALPHA = 0.30
ROI_BASE_ALPHA = 0.05
CAM_DISTANCE = 2.5

MODULES = [
    {"key": "optic", "title": "Optic lobe", "rule": "optic-dominant region",
     "roi": ["ME", "LO", "LOP", "AME"],
     "roi_label": "ME + LO + LOP + AME (L/R)",
     "note": "The optic page uses the four component neuropils; the lamina is excluded."},
    {"key": "central_brain", "title": "Central brain",
     "rule": "central-brain-dominant region",
     "roi": ["CBNOGNG"], "roi_label": "CentralBrain ROIs − GNG",
     "note": "The mesh is the union of the 79 named CentralBrain child ROIs "
             "(NeuPrint hierarchy minus GNG), repaired and unioned; the GNG "
             "region is empty. Unlabelled territory has no mesh and is omitted. "
             "The module includes CX, FB/EB, MB, LH, AL and clock."},
    {"key": "VNC", "title": "Ventral nerve cord (VNC)",
     "rule": "VNC-dominant; MCNS/BANC only",
     "roi": None, "vnc_mesh": True, "roi_label": "VNC envelope",
     "view2": "bottom",
     "note": "The second view is the ventral/bottom view. FAFB has no VNC module."},
    {"key": "GNG-SEZ", "data_key": "GNG/SEZ", "title": "GNG / SEZ",
     "rule": "GNG-majority; SEZ proxy",
     "roi": ["GNG"], "roi_label": "GNG",
     "note": "GNG is the gnathal ganglion; no dataset supplies a separate SEZ ROI."},
]

DATASETS = [
    {"key": "MCNS", "dataset": "male-cns:v1.0",
     "title": "Male-CNS", "label": "MCNS", "vnc": True},
    {"key": "FAFB", "dataset": "flywire_FAFB_v783",
     "title": "FAFB", "label": "FAFB", "vnc": False,
     "note": "FAFB is brain-only; no native VNC mesh exists."},
    {"key": "BANC", "dataset": "banc_v888",
     "title": "BANC", "label": "BANC", "vnc": True,
     "note": "BANC native axes: AP = Y (anterior at -Y), dorsal +Z. The front "
             "and bottom cameras are the backend's BANC family, not the "
             "FAFB/MCNS default family."},
]


def load_04():
    spec = importlib.util.spec_from_file_location(
        "m04", Path(__file__).with_name("04_export_clock_profiles.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_m04 = load_04()
THEME = _m04.BRAIN_MESH_HEX
FULL_ALPHA = dict(_m04.MESH_ALPHA_ALL)


def rgba(hex_color, alpha):
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (alpha,)


def clean_ui_js():
    return r"""
      var gd=document.querySelector('.js-plotly-plot');
      var keep=gd;
      while(keep.parentElement && keep.parentElement!==document.body){keep=keep.parentElement;}
      Array.from(document.body.children).forEach(function(el){
        if(el!==keep){el.style.display='none';}
      });
      gd.querySelectorAll('.modebar,.modebar-container,.legend').forEach(function(el){
        el.style.display='none';
      });
      gd.querySelectorAll('svg > g').forEach(function(el){
        var t=(el.textContent||'').trim();
        if(t.length<200 && (/^View:/.test(t) || /^Front/.test(t)
            || /^\ud83d\uddb1/.test(t) || /Drag: Rotate/.test(t))){
          el.style.display='none';
        }
      });
    """


def export_views(html, scene, key, view_names, cams):
    clean = scene / "clean"
    clean.mkdir(exist_ok=True)
    paths = {}
    width, height, scale = 1600, 1200, 2
    with WebDriverExportSession(width=width, height=height, scale=scale) as session:
        session.load_html(str(html), render_wait=3, background_color="white")
        session.driver.execute_script(
            """
            var gd=document.querySelector('.js-plotly-plot');
            Plotly.relayout(gd,{showlegend:false,margin:{l:0,r:0,t:0,b:0},
              width:arguments[0],height:arguments[1],
              paper_bgcolor:'white',plot_bgcolor:'white'});
            """, width * scale, height * scale)
        for name in view_names:
            cam = cams[name]
            session.driver.execute_script(
                """
                var gd=document.querySelector('.js-plotly-plot');
                Plotly.relayout(gd,{'scene.camera':{eye:arguments[0],up:arguments[1],
                  center:arguments[2]}});
                """, cam["eye"], cam["up"], cam["center"])
            time.sleep(1.5)
            session.driver.execute_script(clean_ui_js())
            time.sleep(0.4)
            path = clean / f"{key}_{name}.png"
            session.screenshot(str(path), auto_crop=True, margin=40,
                               background_color=(255, 255, 255))
            paths[name] = str(path.relative_to(ROOT))
    return paths


DERIVED = ROOT / "data" / "processed" / "global_module_compartments" / "mesh_derivations"
DERIVED_CACHE = {
    "MCNS": be.CACHE / "male-cns_v1_0" / "meshes",
    "FLYWIRE": be.CACHE / "flywire_FAFB_v783" / "meshes_transformed" / "FLYWIRE",
    "BANC": be.CACHE / "banc_v888" / "meshes_transformed" / "BANC",
}


def prepare_derived_meshes():
    """Install the derived CBNOGNG mesh where the skeleton backend reads it.

    The NeuPrint ``CentralBrain`` aggregate contains the GNG, and subtracting
    it leaves a cavity hidden inside the envelope. The deck instead uses the
    repaired UNION of the 79 named CentralBrain child ROIs (NeuPrint
    hierarchy minus GNG; ``tables/22_central_brain_rois_no_gng.csv``) in each
    native space, so the GNG region is simply empty. Built once in a
    throwaway venv (pymeshfix + manifold3d, full union resolution — no
    decimation, which visibly faceted the smooth outer shell) and stored
    under ``data/processed/global_module_compartments/mesh_derivations/``.
    """
    rows = {}
    for space, cache_dir in DERIVED_CACHE.items():
        src = DERIVED / space / "CBNOGNG.json"
        dst = cache_dir / "CBNOGNG.json"
        if not src.is_file():
            raise FileNotFoundError(f"derived mesh missing: {src}")
        if not dst.is_file() or sha256(dst) != sha256(src):
            cache_dir.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(src.read_bytes())
            print(f"[302] installed derived mesh {space} -> {dst}", flush=True)
        rows[space] = {"source": str(src.relative_to(ROOT)),
                       "cache": str(dst), "sha256": sha256(src)}
    return rows


def render_module(module):
    out_dir = OUT_MOD / f"{module['key']}_{STAMP}"
    out_dir.mkdir(parents=True, exist_ok=True)
    is_vnc = bool(module.get("vnc_mesh"))
    vs = VisualizeSkeleton(
        dataset="male-cns:v1.0",
        neuron_layers=[],
        mesh_roi=[] if module["roi"] is None else module["roi"],
        brain_mesh="native",
        brain_mesh_color=rgba(THEME["MCNS"], ROI_BASE_ALPHA),
        vnc_mesh=is_vnc,
        vnc_mesh_color=(ROI_RGB + (ROI_ALPHA,)) if is_vnc
        else rgba(THEME["MCNS"], ROI_BASE_ALPHA),
        mesh_color=ROI_RGB,
        mesh_alpha=ROI_ALPHA,
        skip_synapse=True,
        export_views=False,
        show_fig=False,
        saveas=f"{module['key']}_module",
        output_dir=str(out_dir),
        verbose="simple",
    )
    vs.plot_neurons()
    html = Path(str(vs.fig_path) + ".html")
    scene = Path(vs.save_folder)
    cams = dataset_view_cameras("male-cns:v1.0", brain_mesh="native",
                                distance=CAM_DISTANCE, lowercase=True)
    view_names = ["front", module.get("view2", "top")]
    views = export_views(html, scene, module["key"], view_names, cams)
    return {
        "module": module["key"], "roi": module["roi"],
        "roi_label": module["roi_label"], "vnc_mesh": is_vnc,
        "view2_name": view_names[1],
        "scene": str(scene.relative_to(ROOT)),
        "html": str(html.relative_to(ROOT)),
        "views": views, "cameras": {v: cams[v] for v in view_names},
        "neuron_layers": 0, "brain_mesh": "native",
        "roi_color": "#9467bd", "roi_alpha": ROI_ALPHA,
        "full_mesh_color": THEME["MCNS"], "full_mesh_alpha": ROI_BASE_ALPHA,
    }


def render_dataset(meta, alpha, variant="", view2="bottom"):
    key = meta["key"]
    out_dir = OUT_DS / f"{key}{variant}_{STAMP}"
    out_dir.mkdir(parents=True, exist_ok=True)
    colour = rgba(THEME[key], alpha)
    vs = VisualizeSkeleton(
        dataset=meta["dataset"],
        neuron_layers=[],
        mesh_roi=[],
        brain_mesh="native",
        vnc_mesh=meta["vnc"],
        brain_mesh_color=colour,
        vnc_mesh_color=colour,
        skip_synapse=True,
        export_views=False,
        show_fig=False,
        saveas=f"{key}{variant}_dataset",
        output_dir=str(out_dir),
        verbose="simple",
    )
    vs.plot_neurons()
    html = Path(str(vs.fig_path) + ".html")
    scene = Path(vs.save_folder)
    cams = dataset_view_cameras(meta["dataset"], brain_mesh="native",
                                distance=CAM_DISTANCE, lowercase=True)
    view_names = ["front", view2]
    views = export_views(html, scene, f"{key}{variant}", view_names, cams)
    return {
        "dataset": key, "release": meta["dataset"], "vnc": meta["vnc"],
        "theme_hex": THEME[key], "alpha": alpha, "variant": variant or "base",
        "scene": str(scene.relative_to(ROOT)),
        "html": str(html.relative_to(ROOT)),
        "views": views, "cameras": {v: cams[v] for v in view_names},
        "neuron_layers": 0, "brain_mesh": "native",
    }


def render_context(module, meta, vnc_purple):
    key = meta["key"]
    out_dir = OUT_DS / f"{module['key']}_{key}_ctx_{STAMP}"
    out_dir.mkdir(parents=True, exist_ok=True)
    alpha = ROI_BASE_ALPHA
    colour = rgba(THEME[key], alpha)
    vs = VisualizeSkeleton(
        dataset=meta["dataset"],
        neuron_layers=[],
        mesh_roi=[] if module["roi"] is None else module["roi"],
        brain_mesh="native",
        brain_mesh_color=colour,
        vnc_mesh=vnc_purple,
        vnc_mesh_color=(ROI_RGB + (ROI_ALPHA,)) if vnc_purple else colour,
        mesh_color=ROI_RGB,
        mesh_alpha=ROI_ALPHA,
        skip_synapse=True,
        export_views=False,
        show_fig=False,
        saveas=f"{module['key']}_{key}_ctx",
        output_dir=str(out_dir),
        verbose="simple",
    )
    vs.plot_neurons()
    html = Path(str(vs.fig_path) + ".html")
    scene = Path(vs.save_folder)
    cams = dataset_view_cameras(meta["dataset"], brain_mesh="native",
                                distance=CAM_DISTANCE, lowercase=True)
    view2 = "bottom" if vnc_purple else "top"
    view_names = ["front", view2]
    views = export_views(html, scene, f"{module['key']}_{key}_ctx", view_names, cams)
    return {
        "dataset": key, "release": meta["dataset"], "vnc": vnc_purple,
        "roi": module["roi"], "theme_hex": THEME[key], "alpha": alpha,
        "scene": str(scene.relative_to(ROOT)),
        "html": str(html.relative_to(ROOT)),
        "views": views, "cameras": {v: cams[v] for v in view_names},
        "neuron_layers": 0, "brain_mesh": "native",
        "roi_color": "#9467bd", "roi_alpha": ROI_ALPHA,
    }


def add_text(slide, x, y, w, h, lines, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, (text, size, bold, color) in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(4)
        r = p.add_run()
        r.text = text
        r.font.name = "Arial"
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
    return box


def add_rule(slide, y, color):
    bar = slide.shapes.add_shape(1, Inches(0.8), Inches(y), Inches(19.4), Inches(0.06))
    bar.fill.solid(); bar.fill.fore_color.rgb = color; bar.line.fill.background()
    return bar


def add_picture_fit(slide, path, x, y, w, h):
    with Image.open(path) as im:
        iw, ih = im.size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    return slide.shapes.add_picture(
        str(path), Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2),
        Inches(pw), Inches(ph))


def footer(slide, n, total):
    add_text(slide, 0.8, 28.75, 18.0, 0.4,
             [("module ROI meshes + full dataset meshes  ·  no neuron skeletons  ·  "
               f"native coordinates  ·  render {RENDER_DATE}", 9, False, MUTED)])
    add_text(slide, 19.2, 28.75, 1.0, 0.4,
             [(f"{n} / {total}", 9, False, MUTED)], align=PP_ALIGN.RIGHT)


def styled_table(slide, x, y, w, h, headers, widths, rows, header_color):
    table = slide.shapes.add_table(len(rows) + 1, len(headers),
                                   Inches(x), Inches(y), Inches(w), Inches(h)).table
    for i, cw in enumerate(widths):
        table.columns[i].width = Inches(cw)
    for j, head in enumerate(headers):
        cell = table.cell(0, j); cell.text = head
        cell.fill.solid(); cell.fill.fore_color.rgb = header_color
        for run in cell.text_frame.paragraphs[0].runs:
            run.font.name = "Arial"; run.font.size = Pt(13); run.font.bold = True
            run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for i, vals in enumerate(rows, start=1):
        for j, v in enumerate(vals):
            cell = table.cell(i, j); cell.text = str(v)
            cell.fill.solid()
            cell.fill.fore_color.rgb = LIGHT if i % 2 else RGBColor(0xFF, 0xFF, 0xFF)
            for run in cell.text_frame.paragraphs[0].runs:
                run.font.name = "Arial"; run.font.size = Pt(12)
                run.font.color.rgb = INK
    return table


def cover_sheet(mod_rows, ds_rows):
    margin, label_h = 24, 48
    m_w, m_h = 520, 400
    d_w, d_h = 700, 430
    sheet_w = 4 * m_w + 5 * margin
    row2_y = margin + m_h + label_h + margin
    sheet_h = row2_y + d_h + label_h + margin
    sheet = Image.new("RGB", (sheet_w, sheet_h), "white")
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 34)
    except OSError:
        font = ImageFont.load_default()
    for i, module in enumerate(MODULES):
        x = margin + i * (m_w + margin)
        with Image.open(ROOT / mod_rows[module["key"]]["views"]["front"]) as im:
            im = im.convert("RGB"); im.thumbnail((m_w, m_h))
            sheet.paste(im, (x + (m_w - im.width) // 2,
                             margin + (m_h - im.height) // 2))
        bbox = draw.textbbox((0, 0), module["title"], font=font)
        draw.text((x + (m_w - (bbox[2] - bbox[0])) / 2, margin + m_h + 4),
                  module["title"], fill="#333333", font=font)
    row2_w = 3 * d_w + 2 * margin
    x0 = (sheet_w - row2_w) // 2
    for i, meta in enumerate(DATASETS):
        x = x0 + i * (d_w + margin)
        with Image.open(ROOT / ds_rows[meta["key"]]["views"]["front"]) as im:
            im = im.convert("RGB"); im.thumbnail((d_w, d_h))
            sheet.paste(im, (x + (d_w - im.width) // 2,
                             row2_y + (d_h - im.height) // 2))
        label = f"{meta['label']}  {THEME[meta['key']]}  {FULL_ALPHA[meta['key']]:.0%}"
        bbox = draw.textbbox((0, 0), label, font=font)
        draw.text((x + (d_w - (bbox[2] - bbox[0])) / 2, row2_y + d_h + 4),
                  label, fill=THEME[meta["key"]], font=font)
    out = OUT_DS / "cover_modules_and_datasets.png"
    sheet.save(out)
    return out


def grid_page(prs, columns, title, subtitle, info_lines, idx, total):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    add_text(s, 0.8, 0.55, 19.4, 0.8, [(title, 32, True, INK)])
    add_rule(s, 1.5, INK)
    add_text(s, 0.8, 1.72, 19.4, 0.6, [(subtitle, 16, False, MUTED)])
    n = len(columns)
    col_w = (19.4 - 0.3 * (n - 1)) / n
    area_top, area_bottom = 2.9, 22.2
    captions = {"top": "Top — dorsal", "bottom": "Bottom — ventral"}
    for i, col in enumerate(columns):
        row, view2 = col["row"], col["view2"]
        x = 0.8 + i * (col_w + 0.3)
        add_text(s, x, 2.3, col_w, 0.5,
                 [(col["header"], col.get("size", 14), True, col["color"])],
                 align=PP_ALIGN.CENTER)
        sizes = {}
        for view in ("front", view2):
            with Image.open(ROOT / row["views"][view]) as im:
                sizes[view] = im.size
        avail_h = area_bottom - area_top - 0.85
        scale = min(col_w / sizes["front"][0], col_w / sizes[view2][0],
                    avail_h / (sizes["front"][1] + sizes[view2][1]))
        hf = sizes["front"][1] * scale
        hb = sizes[view2][1] * scale
        stack = hf + 0.35 + 0.15 + hb + 0.35
        y = area_top + max(0.0, (area_bottom - area_top - stack) / 2)
        add_picture_fit(s, ROOT / row["views"]["front"], x, y, col_w, hf)
        add_text(s, x, y + hf + 0.02, col_w, 0.3,
                 [("Front — anterior", 10, False, MUTED)], align=PP_ALIGN.CENTER)
        y2 = y + hf + 0.35 + 0.15
        add_picture_fit(s, ROOT / row["views"][view2], x, y2, col_w, hb)
        add_text(s, x, y2 + hb + 0.02, col_w, 0.3,
                 [(captions[view2], 10, False, MUTED)], align=PP_ALIGN.CENTER)
    add_text(s, 0.8, 22.9, 19.4, 4.8, info_lines)
    footer(s, idx, total)
    return s


def build(mod_rows, ds_rows, ds10_rows):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(21.0), Inches(29.7)
    blank = prs.slide_layouts[6]
    total = len(MODULES) + 4

    s = prs.slides.add_slide(blank)
    add_text(s, 0.8, 0.9, 19.4, 0.8,
             [("Sub-brain modules — ROI positions and dataset meshes", 34, True, INK)])
    add_rule(s, 1.85, PURPLE)
    add_text(s, 0.8, 2.15, 19.4, 1.2,
             [("MCNS ROI meshes at 30%  ·  full dataset meshes at 2% / 3%  ·  "
               "no neuron skeletons", 20, False, MUTED)])
    add_text(s, 0.8, 4.0, 19.4, 5.2, [
        ("Optic  ·  central brain  ·  VNC  ·  GNG/SEZ   +   MCNS  ·  FAFB  ·  BANC",
         18, True, PURPLE),
        ("Module pages restore the male-CNS-basis ROI meshes (purple #9467bd at "
         "30%) over the native male-CNS brain mesh in theme #1F77B4 at 5%, beside "
         "FAFB and BANC columns carrying the same ROI meshes in purple over their "
         "native brains at 5% (the VNC page omits FAFB and shows the BANC VNC "
         "mesh). Dataset pages add each volume's full native brain + VNC envelope "
         "in its theme hue at 2% (FAFB, MCNS) or 3% (BANC) — the 04 MESH_ALPHA_ALL "
         "convention. Neither view replaces the other. Pages 6-7 place the three "
         "volumes side by side (front + bottom): first at those alphas, then at "
         "10%.", 16, False, INK),
        ("All views use the skeleton backend's per-dataset camera family "
         "(distance 2.5): BANC's front looks along -Y, its bottom along -Z. "
         "FAFB is brain-only. No registration between datasets is applied.",
         16, False, INK),
    ])
    cover = cover_sheet(mod_rows, ds_rows)
    add_picture_fit(s, cover, 0.8, 9.4, 19.4, 15.0)
    add_text(s, 0.8, 25.0, 19.4, 1.6,
             [("Source: DROCAT Visualization → Skeleton; native coordinates; "
               "module meshes male-cns:v1.0, dataset meshes male-cns:v1.0 / "
               "flywire_FAFB_v783 / banc_v888.", 14, False, MUTED)])
    footer(s, 1, total)

    for idx, module in enumerate(MODULES, start=2):
        row = mod_rows[module["key"]]
        is_vnc = module["key"] == "VNC"
        view2 = row["view2_name"]
        columns = [{"header": f"MCNS  ·  {'VNC ' if is_vnc else ''}ROI 30% + brain 5%",
                    "color": PURPLE, "row": row, "view2": view2}]
        if is_vnc:
            columns.append({"header": "BANC  ·  VNC ROI 30% + brain 5%",
                            "color": RGBColor.from_string(THEME["BANC"].lstrip("#")),
                            "row": row["context"]["BANC"], "view2": "bottom"})
        else:
            columns.append({"header": "FAFB  ·  ROI 30% + brain 5%",
                            "color": RGBColor.from_string(THEME["FAFB"].lstrip("#")),
                            "row": row["context"]["FAFB"], "view2": "top"})
            columns.append({"header": "BANC  ·  ROI 30% + brain 5%",
                            "color": RGBColor.from_string(THEME["BANC"].lstrip("#")),
                            "row": row["context"]["BANC"], "view2": "top"})
        mesh_kind = "VNC mesh" if row["vnc_mesh"] else "ROI mesh"
        info = [
            (f"{mesh_kind}: {module['roi_label']}  ·  purple #9467bd  ·  "
             "30% opacity (MCNS column)", 16, True, PURPLE),
            (("FAFB omitted (brain-only dataset). BANC column: native VNC mesh in "
              "purple at 30% over the native brain mesh at 5%. MCNS column: VNC "
              "ROI over the native brain mesh at 5%.")
             if is_vnc else
             ("Context columns: the same module ROI meshes in purple at 30% "
              "(male-cns meshes bridged into FAFB/BANC native space by the "
              "backend) over each native brain mesh at 5%; no VNC mesh."),
             14, False, INK),
            ("No neuron skeletons, synapses or cell overlays. Brain envelopes are "
             "native; only the context ROI meshes are bridged (flybrains).",
             14, False, INK),
            (f"Membership count (MCNS): {row['n_neurons']:,} neurons / "
             f"{row['n_types']} native types. Mesh membership is context only.",
             14, False, INK),
        ]
        if module.get("note"):
            info.append((module["note"], 14, False, INK))
        info.append((f"Scene: {row['scene']}", 10, False, MUTED))
        for col in columns[1:]:
            info.append((f"Scene: {col['row']['scene']}", 10, False, MUTED))
        grid_page(prs, columns, module["title"],
                  f"{row['n_neurons']:,} MCNS neurons  ·  {row['n_types']} native types  ·  "
                  f"membership: {module['rule']}", info, idx, total)

    grid_note = ("FAFB is brain-only; no native VNC mesh exists. BANC front/bottom "
                 "use its native camera family (front eye -Y, bottom eye -Z). "
                 "Native coordinates; no registration between datasets.",
                 14, False, INK)
    ds_cols = [{"header": f"{m['label']}  {THEME[m['key']]}  {ds_rows[m['key']]['alpha']:.0%}",
                "color": RGBColor.from_string(THEME[m["key"]].lstrip("#")),
                "row": ds_rows[m["key"]], "view2": "bottom", "size": 16}
               for m in DATASETS]
    grid_page(
        prs, ds_cols, "Dataset meshes — full brain + VNC envelopes",
        "theme hues at the 04 MESH_ALPHA_ALL profile alpha  ·  front and bottom per volume",
        [("Full native brain + VNC meshes at 2% (FAFB, MCNS) and 3% (BANC). "
          "No neuron skeletons, synapses or cell overlays.", 14, False, INK),
         grid_note]
        + [(f"Scene: {ds_rows[m['key']]['scene']}", 10, False, MUTED) for m in DATASETS],
        len(MODULES) + 2, total)
    ds10_cols = [{"header": f"{m['label']}  {THEME[m['key']]}  {ds10_rows[m['key']]['alpha']:.0%}",
                  "color": RGBColor.from_string(THEME[m["key"]].lstrip("#")),
                  "row": ds10_rows[m["key"]], "view2": "bottom", "size": 16}
                 for m in DATASETS]
    grid_page(
        prs, ds10_cols, "Dataset meshes at 10% opacity",
        "the same three meshes, alpha 0.10  ·  hues and cameras unchanged",
        [("The page-6 meshes re-rendered at alpha 0.10 for a stronger envelope "
          "read; theme hues and per-dataset cameras are unchanged.", 14, False, INK),
         grid_note]
        + [(f"Scene: {ds10_rows[m['key']]['scene']}", 10, False, MUTED) for m in DATASETS],
        len(MODULES) + 3, total)

    s = prs.slides.add_slide(blank)
    add_text(s, 0.8, 0.55, 19.4, 0.8, [("Modules and dataset meshes", 32, True, INK)])
    add_rule(s, 1.5, PURPLE)
    styled_table(
        s, 0.8, 2.2, 19.4, 4.6,
        ["Module", "Mesh", "MCNS neurons", "Native types", "Membership rule"],
        [2.75, 4.3, 3.0, 2.8, 6.55],
        [[m["title"], m["roi_label"], f"{mod_rows[m['key']]['n_neurons']:,}",
          str(mod_rows[m["key"]]["n_types"]), m["rule"]] for m in MODULES],
        PURPLE)
    styled_table(
        s, 0.8, 7.6, 19.4, 3.6,
        ["Dataset", "Release", "Theme hex", "Alphas (p6 / p7)", "Views"],
        [2.8, 5.2, 2.7, 3.5, 5.2],
        [[d["label"], d["dataset"], THEME[d["key"]],
          f"{FULL_ALPHA[d['key']]:.2f} / 0.10",
          "front + bottom grid"] for d in DATASETS],
        INK)
    add_text(s, 0.8, 12.0, 19.4, 6.0, [
        ("Module ROI/VNC meshes: purple #9467bd at 30% opacity, male-cns:v1.0 "
         "native space (the 291 deck's meshes, restored), over base brain meshes "
         "at 5% in every column.", 14, False, INK),
        ("Module pages carry FAFB and BANC context columns with the same ROI "
         "meshes in purple at 30% (male-cns meshes bridged into each native "
         "space; no VNC mesh); the VNC page omits FAFB and shows the BANC native "
         "VNC mesh in purple.", 14, False, INK),
        ("Full dataset meshes: theme hues at 2% (FAFB, MCNS) and 3% (BANC) — the "
         "same per-volume brain-mesh alpha as the profile plates (04). Pages 6-7 "
         "grid the three volumes (front + bottom) at those alphas and at 0.10.",
         14, False, INK),
        ("Cameras: visualize_skeleton.dataset_view_cameras at distance 2.5. BANC "
         "front = eye (0,-2.5,0), up (0,0,1); BANC bottom = eye (0,0,-2.5), "
         "up (0,-1,0). The VNC module page's second view is ventral/bottom.",
         14, False, INK),
        ("Optic mesh excludes the lamina; central brain is the union of its 79 "
         "named child ROIs (GNG excluded, so the GNG region is empty) including "
         "CX, FB/EB, MB, LH, AL and clock; GNG is the SEZ proxy; FAFB has no VNC "
         "mesh. Brain envelopes are native; the context ROI meshes are male-cns "
         "meshes bridged into FAFB/BANC space by the backend.", 14, False, INK),
    ])
    footer(s, total, total)
    DECK.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(DECK))
    return len(prs.slides)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rebuild-only", action="store_true",
                    help="rebuild the deck from run_manifest_302.json scene rows "
                         "without re-rendering")
    ap.add_argument("--context-only", action="store_true",
                    help="re-render only the module context columns; all other "
                         "scene rows come from run_manifest_302.json")
    ap.add_argument("--roi-only", action="store_true",
                    help="re-render the MCNS module scenes and the context "
                         "columns; dataset grid rows come from run_manifest_302.json")
    args = ap.parse_args()
    OUT_MOD.mkdir(parents=True, exist_ok=True)
    OUT_DS.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    print(f"[302] full-mesh alpha {FULL_ALPHA}; ROI #9467bd at {ROI_ALPHA}; "
          f"camera distance {CAM_DISTANCE}", flush=True)
    scope = pl.read_csv(TABLES / "03_global_module_scope.csv")
    counts = {r["module"]: r for r in scope.filter(pl.col("volume") == "MCNS").to_dicts()}
    old = be.archive_superseded(DECK) if DECK.is_file() else None
    derived = None
    if args.rebuild_only or args.context_only or args.roi_only:
        prev = json.loads((RECORD / "run_manifest_302.json").read_text())
        mod_rows = prev["modules"]
        ds_rows = prev["datasets"]
        ds10_rows = prev["datasets_alpha10"]
        derived = prev.get("mesh_derivations")
    if args.rebuild_only:
        print("[302] rebuild-only: scene rows loaded from run_manifest_302.json",
              flush=True)
    else:
        if not (args.context_only or args.roi_only):
            mod_rows, ds_rows, ds10_rows = {}, {}, {}
            for meta in DATASETS:
                print(f"[302] rendering dataset {meta['key']} (base + 10%) ...", flush=True)
                ds_rows[meta["key"]] = render_dataset(meta, FULL_ALPHA[meta["key"]])
                ds10_rows[meta["key"]] = render_dataset(meta, 0.10, "_a10")
        derived = prepare_derived_meshes()
        if not args.context_only:
            if args.roi_only:
                mod_rows = {}
            for module in MODULES:
                print(f"[302] rendering module {module['key']} ...", flush=True)
                row = render_module(module)
                data_key = module.get("data_key", module["key"])
                row.update({"n_neurons": counts[data_key]["n_neurons"],
                            "n_types": counts[data_key]["n_types"]})
                mod_rows[module["key"]] = row
        for module in MODULES:
            key = module["key"]
            mod_rows[key]["context"] = {}
            for meta in DATASETS[1:]:
                if key == "VNC" and meta["key"] == "FAFB":
                    continue
                print(f"[302] rendering context {key} x {meta['key']} ...", flush=True)
                mod_rows[key]["context"][meta["key"]] = render_context(
                    module, meta, key == "VNC")
    n = build(mod_rows, ds_rows, ds10_rows)
    banc = ds_rows["BANC"]["cameras"]
    manifest = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "script": "analysis/302_module_and_dataset_mesh_deck.py",
        "deck": str(DECK.relative_to(ROOT)),
        "deck_sha256": sha256(DECK),
        "deck_slides": n,
        "old_deck_archived": str(old) if old else None,
        "theme_source": "analysis/04_export_clock_profiles.py BRAIN_MESH_HEX + "
                        "MESH_ALPHA_ALL; docs/color_guide.md",
        "roi_style": {"color": "#9467bd", "alpha": ROI_ALPHA},
        "roi_base_alpha": ROI_BASE_ALPHA,
        "full_mesh_alpha": FULL_ALPHA,
        "camera_source": "visualize_skeleton.dataset_view_cameras, distance 2.5",
        "mesh_derivations": derived or {},
        "modules": mod_rows,
        "datasets": ds_rows,
        "datasets_alpha10": ds10_rows,
        "gates": {
            "four_modules": len(mod_rows) == 4,
            "three_datasets": len(ds_rows) == 3,
            "roi_mesh_present": all(r["roi"] or r["vnc_mesh"] for r in mod_rows.values()),
            "roi_style": all(r["roi_alpha"] == ROI_ALPHA and r["roi_color"] == "#9467bd"
                             for r in mod_rows.values()),
            "central_brain_roi_derived": mod_rows["central_brain"]["roi"] == ["CBNOGNG"],
            "full_mesh_alpha_convention": all(
                r["alpha"] == FULL_ALPHA[k] for k, r in ds_rows.items())
                and all(r["full_mesh_alpha"] == ROI_BASE_ALPHA
                        for r in mod_rows.values())
                and all(c["alpha"] == ROI_BASE_ALPHA
                        for r in mod_rows.values() for c in r["context"].values()),
            "banc_front_is_anterior_eye": banc["front"]["eye"] == {"x": 0.0, "y": -2.5, "z": 0.0},
            "banc_bottom_is_ventral_eye": banc["bottom"]["eye"] == {"x": 0.0, "y": 0.0, "z": -2.5},
            "vnc_bottom_view": mod_rows["VNC"]["view2_name"] == "bottom",
            "non_vnc_pages_no_vnc_mesh": all(
                not mod_rows[k]["vnc_mesh"]
                and not mod_rows[k]["context"]["FAFB"]["vnc"]
                and not mod_rows[k]["context"]["BANC"]["vnc"]
                for k in ("optic", "central_brain", "GNG-SEZ")),
            "vnc_page_no_fafb": "FAFB" not in mod_rows["VNC"]["context"]
                and mod_rows["VNC"]["context"]["BANC"]["vnc"],
            "context_roi_purple": all(
                c["roi_alpha"] == ROI_ALPHA and c["roi_color"] == "#9467bd"
                and (c["roi"] or c["vnc"])
                for r in mod_rows.values() for c in r["context"].values()),
            "no_neuron_layers": all(r["neuron_layers"] == 0
                                    for r in list(mod_rows.values()) + list(ds_rows.values())),
            "deck_written": DECK.is_file(),
            "eight_slides": n == 8,
            "alpha10_page": all(r["alpha"] == 0.10 for r in ds10_rows.values()),
        },
    }
    (RECORD / "run_manifest_302.json").write_text(json.dumps(manifest, indent=2) + "\n")
    be.write_provenance(RECORD)
    print(f"[302] deck {DECK} ({DECK.stat().st_size / 1e6:.1f} MB, {n} slides)")
    print(f"[302] gates: {manifest['gates']}")


if __name__ == "__main__":
    main()