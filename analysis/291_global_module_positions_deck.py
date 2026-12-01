"""Rebuild the sub-brain module-position deck for the four global compartments.

Pages: cover, optic, central brain, VNC, GNG/SEZ, summary. Empty scenes only:
native male-CNS brain envelope + one module mesh (or VNC mesh); no neurons.
VNC's second view is the ventral/bottom view.
"""
from __future__ import annotations

import hashlib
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
sys.path.insert(0, str(be.VISPATH))
from visualize_skeleton import VisualizeSkeleton, WebDriverExportSession  # noqa: E402

RECORD = ROOT / "records" / "2026-11-16_global-module-compartments"
TABLES = ROOT / "data" / "global_module_compartments" / "tables"
OUT_ROOT = ROOT / "data" / "processed" / "global_module_compartments" / "module_positions"
DECK = ROOT / "figures" / "type_mapper-sub-brain-modules.pptx"
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
PURPLE = RGBColor(0x94, 0x67, 0xBD)
INK = RGBColor(0x33, 0x33, 0x33)
MUTED = RGBColor(0x66, 0x66, 0x66)
LIGHT = RGBColor(0xF3, 0xEF, 0xF8)

MODULES = [
    {"key": "optic", "title": "Optic lobe", "rule": "optic-dominant region",
     "roi": ["ME", "LO", "LOP", "AME"],
     "roi_label": "ME + LO + LOP + AME (L/R)",
     "caption": "Optic lobe",
     "note": "The optic page uses the four component neuropils; the lamina is excluded."},
    {"key": "central_brain", "title": "Central brain",
     "rule": "central-brain-dominant region",
     "roi": ["CentralBrain"], "roi_label": "CentralBrain",
     "caption": "Central brain",
     "note": "This is the coarse central-brain envelope; it includes CX, FB/EB, MB, LH, AL and clock."},
    {"key": "VNC", "title": "Ventral nerve cord (VNC)",
     "rule": "VNC-dominant; MCNS/BANC only",
     "roi": None, "vnc_mesh": True, "roi_label": "VNC envelope",
     "caption": "Ventral nerve cord", "view2": "bottom",
     "note": "The second view is the ventral/bottom view. FAFB has no VNC module."},
    {"key": "GNG-SEZ", "data_key": "GNG/SEZ", "title": "GNG / SEZ",
     "rule": "GNG-majority; SEZ proxy",
     "roi": ["GNG"], "roi_label": "GNG",
     "caption": "GNG / SEZ",
     "note": "GNG is the gnathal ganglion; no dataset supplies a separate SEZ ROI."},
]


def clean_ui_js() -> str:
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


def render_scene(module):
    saveas = f"{module['key']}_module"
    out_dir = OUT_ROOT / f"{module['key']}_{STAMP}"
    out_dir.mkdir(parents=True, exist_ok=True)
    roi = [] if module["roi"] is None else module["roi"]
    vs = VisualizeSkeleton(
        dataset="male-cns:v1.0",
        neuron_layers=[],
        mesh_roi=roi,
        brain_mesh="native",
        vnc_mesh=bool(module.get("vnc_mesh", False)),
        vnc_mesh_color=(148, 103, 189, 0.3) if module.get("vnc_mesh") else "auto",
        mesh_color=(148, 103, 189),
        mesh_alpha=0.3,
        skip_synapse=True,
        export_views=False,
        show_fig=False,
        saveas=saveas,
        output_dir=str(out_dir),
        verbose="simple",
    )
    vs.plot_neurons()
    html = Path(str(vs.fig_path) + ".html")
    scene = Path(vs.save_folder)
    clean = scene / "clean"
    clean.mkdir(exist_ok=True)
    front = clean / f"{module['key']}_front.png"
    view2_name = module.get("view2", "top")
    view2 = clean / f"{module['key']}_{view2_name}.png"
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
        views = [("front", {"x": 0, "y": 0, "z": -1.75},
                  {"x": 0, "y": -1, "z": 0}, front)]
        if view2_name == "bottom":
            views.append(("bottom", {"x": 0, "y": 1.75, "z": 0},
                          {"x": 0, "y": 0, "z": -1}, view2))
        else:
            views.append(("top", {"x": 0, "y": -1.75, "z": 0},
                          {"x": 0, "y": 0, "z": 1}, view2))
        for _, eye, up, path in views:
            session.driver.execute_script(
                """
                var gd=document.querySelector('.js-plotly-plot');
                Plotly.relayout(gd,{'scene.camera':{eye:arguments[0],up:arguments[1],
                  center:{x:0,y:0,z:0}}});
                """, eye, up)
            time.sleep(1.5)
            session.driver.execute_script(clean_ui_js())
            time.sleep(0.4)
            session.screenshot(str(path), auto_crop=True, margin=40,
                               background_color=(255, 255, 255))
    return {
        "module": module["key"],
        "roi": module["roi"],
        "roi_label": module["roi_label"],
        "view2_name": view2_name,
        "scene": str(scene.relative_to(ROOT)),
        "html": str(html.relative_to(ROOT)),
        "front": str(front.relative_to(ROOT)),
        "view2": str(view2.relative_to(ROOT)),
        "neuron_layers": 0,
        "brain_mesh": "native",
        "vnc_mesh": bool(module.get("vnc_mesh", False)),
        "mesh_color": "#9467bd",
        "mesh_alpha": 0.3,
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


def add_rule(slide, y):
    bar = slide.shapes.add_shape(1, Inches(0.8), Inches(y), Inches(19.4), Inches(0.06))
    bar.fill.solid(); bar.fill.fore_color.rgb = PURPLE; bar.line.fill.background()
    return bar


def add_picture_fit(slide, path, x, y, w, h):
    with Image.open(path) as im:
        iw, ih = im.size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    return slide.shapes.add_picture(
        str(path), Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2),
        Inches(pw), Inches(ph))


def page_footer(slide, n, total):
    add_text(slide, 0.8, 28.75, 18.0, 0.4,
             [("male-CNS v1.0  ·  empty scene, no neuron skeletons  ·  "
               "native coordinates  ·  render 2026-11-16", 9, False, MUTED)])
    add_text(slide, 19.2, 28.75, 1.0, 0.4,
             [(f"{n} / {total}", 9, False, MUTED)], align=PP_ALIGN.RIGHT)


def make_cover_sheet(rows):
    tile_w, tile_h, label_h, margin = 900, 700, 60, 30
    cols = 2
    sheet_w = cols * tile_w + (cols + 1) * margin
    sheet_h = 2 * (tile_h + label_h) + 3 * margin
    sheet = Image.new("RGB", (sheet_w, sheet_h), "white")
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 44)
    except OSError:
        font = ImageFont.load_default()
    for i, module in enumerate(MODULES):
        col, row = i % cols, i // cols
        x = margin + col * (tile_w + margin)
        y = margin + row * (tile_h + label_h + margin)
        with Image.open(ROOT / rows[module["key"]]["front"]) as im:
            im = im.convert("RGB")
            im.thumbnail((tile_w, tile_h))
            sheet.paste(im, (x + (tile_w - im.width) // 2,
                             y + (tile_h - im.height) // 2))
        bbox = draw.textbbox((0, 0), module["title"], font=font)
        draw.text((x + (tile_w - (bbox[2] - bbox[0])) / 2, y + tile_h + 4),
                  module["title"], fill="#333333", font=font)
    out = OUT_ROOT / "cover_global_modules.png"
    sheet.save(out)
    return out


def build_deck(rows, counts):
    prs = Presentation()
    prs.slide_width = Inches(21.0)
    prs.slide_height = Inches(29.7)
    blank = prs.slide_layouts[6]
    total = len(MODULES) + 2
    s = prs.slides.add_slide(blank)
    add_text(s, 0.8, 0.9, 19.4, 0.8,
             [("Global module compartments — positions", 36, True, INK)])
    add_rule(s, 1.85)
    add_text(s, 0.8, 2.15, 19.4, 1.2,
             [("male-CNS brain mesh  ·  four global modules  ·  no neuron skeletons", 20, False, MUTED)])
    add_text(s, 0.8, 4.0, 19.4, 5.2, [
        ("Optic  ·  central brain  ·  VNC  ·  GNG/SEZ", 18, True, PURPLE),
        ("Each page carries the native male-CNS brain envelope and one module's "
         "ROI/VNC mesh in purple at 30% opacity. The scene is empty: no skeletons, "
         "synapses or cell overlays.", 16, False, INK),
        ("Central brain is the coarse umbrella including CX, FB/EB, MB, LH, AL and "
         "clock. GNG/SEZ uses GNG as the SEZ proxy. VNC uses the dedicated VNC "
         "mesh and the second view is the ventral/bottom view.", 16, False, INK),
    ])
    cover = make_cover_sheet(rows)
    add_picture_fit(s, cover, 0.8, 9.4, 19.4, 15.0)
    add_text(s, 0.8, 25.0, 19.4, 0.5,
             [("Four global modules — frontal views; second views on the module pages",
               14, False, MUTED)], align=PP_ALIGN.CENTER)
    add_text(s, 0.8, 26.0, 19.4, 1.6,
             [("Source: DROCAT Visualization → Skeleton; dataset male-cns:v1.0; "
               "brain mesh native; ROI/VNC colour #9467bd at 30% opacity.",
               14, False, MUTED)])
    page_footer(s, 1, total)

    for idx, module in enumerate(MODULES, start=2):
        row = rows[module["key"]]
        s = prs.slides.add_slide(blank)
        add_text(s, 0.8, 0.55, 19.4, 0.8, [(module["title"], 32, True, INK)])
        add_rule(s, 1.5)
        add_text(s, 0.8, 1.72, 19.4, 0.6,
                 [(f"{row['n_neurons']:,} MCNS neurons  ·  {row['n_types']} native types  ·  "
                   f"membership: {module['rule']}", 16, False, MUTED)])
        add_picture_fit(s, ROOT / row["front"], 0.8, 2.45, 19.4, 10.6)
        add_text(s, 0.8, 13.15, 19.4, 0.45, [("Front view — anterior", 14, False, MUTED)],
                 align=PP_ALIGN.CENTER)
        add_picture_fit(s, ROOT / row["view2"], 0.8, 13.85, 19.4, 8.9)
        label2 = ("Ventral view — bottom" if row["view2_name"] == "bottom"
                  else "Dorsal view — top")
        add_text(s, 0.8, 22.9, 19.4, 0.45, [(label2, 14, False, MUTED)],
                 align=PP_ALIGN.CENTER)
        info = [
            (f"{'VNC mesh' if row['vnc_mesh'] else 'ROI mesh'}: {module['roi_label']}  ·  "
             "purple #9467bd  ·  30% opacity", 16, True, PURPLE),
            ("Brain mesh: native male-CNS envelope, default colour and opacity. "
             "No neuron skeletons, synapses or cell overlays.", 14, False, INK),
            (f"Membership count (MCNS): {row['n_neurons']:,} neurons / "
             f"{row['n_types']} native types. Mesh membership is context only.",
             14, False, INK),
        ]
        if module.get("note"):
            info.append((module["note"], 14, False, INK))
        info.append((f"Scene: {row['scene']}", 10, False, MUTED))
        add_text(s, 0.8, 24.05, 19.4, 3.7, info)
        page_footer(s, idx, total)

    s = prs.slides.add_slide(blank)
    add_text(s, 0.8, 0.55, 19.4, 0.8, [("Four global modules", 32, True, INK)])
    add_rule(s, 1.5)
    add_text(s, 0.8, 1.8, 19.4, 0.5,
             [("A coarse partition of all typed neurons; the detailed seven- and "
               "eight-module lanes remain separate", 16, False, MUTED)])
    headers = ["Module", "Mesh", "MCNS neurons", "Native types", "Membership rule"]
    table_shape = s.shapes.add_table(len(MODULES) + 1, len(headers),
                                     Inches(0.8), Inches(2.65),
                                     Inches(19.4), Inches(5.8))
    table = table_shape.table
    for i, width in enumerate([2.75, 4.3, 3.0, 2.8, 6.55]):
        table.columns[i].width = Inches(width)
    for j, header in enumerate(headers):
        cell = table.cell(0, j)
        cell.text = header
        cell.fill.solid(); cell.fill.fore_color.rgb = PURPLE
        p = cell.text_frame.paragraphs[0]
        for run in p.runs:
            run.font.name = "Arial"; run.font.size = Pt(14); run.font.bold = True
            run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for i, module in enumerate(MODULES, start=1):
        row = rows[module["key"]]
        values = [module["title"], module["roi_label"], f"{row['n_neurons']:,}",
                  str(row["n_types"]), module["rule"]]
        for j, value in enumerate(values):
            cell = table.cell(i, j)
            cell.text = value
            cell.fill.solid()
            cell.fill.fore_color.rgb = LIGHT if i % 2 else RGBColor(0xFF, 0xFF, 0xFF)
            for run in cell.text_frame.paragraphs[0].runs:
                run.font.name = "Arial"; run.font.size = Pt(13)
                run.font.color.rgb = INK
    add_text(s, 0.8, 9.1, 19.4, 5.0, [
        ("Optic: region-based, includes all optic-dominant typed neurons; the "
         "lamina is excluded from the mesh.", 14, False, INK),
        ("Central brain: coarse umbrella including CX, FB/EB, MB, LH, AL and clock.",
         14, False, INK),
        ("VNC: MCNS/BANC only; FAFB has no VNC row. The page's second view is the "
         "ventral/bottom view.", 14, False, INK),
        ("GNG/SEZ: GNG is the gnathal ganglion and is used as the SEZ proxy.",
         14, False, INK),
    ])
    page_footer(s, total, total)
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
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    scope = pl.read_csv(TABLES / "03_global_module_scope.csv")
    counts = {r["module"]: r for r in scope.filter(pl.col("volume") == "MCNS").to_dicts()}
    old = be.archive_superseded(DECK) if DECK.is_file() else None
    rows = {}
    for module in MODULES:
        print(f"[291] rendering {module['key']} ...", flush=True)
        row = render_scene(module)
        data_key = module.get("data_key", module["key"])
        row.update({"n_neurons": counts[data_key]["n_neurons"],
                    "n_types": counts[data_key]["n_types"]})
        rows[module["key"]] = row
    n = build_deck(rows, counts)
    manifest = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "script": "analysis/291_global_module_positions_deck.py",
        "dataset": "male-cns:v1.0",
        "deck": str(DECK.relative_to(ROOT)),
        "deck_sha256": sha256(DECK),
        "deck_slides": n,
        "old_deck_archived": str(old) if old else None,
        "scenes": rows,
        "gates": {
            "four_modules": len(rows) == 4,
            "vnc_bottom_view": rows["VNC"]["view2_name"] == "bottom",
            "no_neuron_layers": all(r["neuron_layers"] == 0 for r in rows.values()),
            "deck_written": DECK.is_file(),
        },
    }
    (RECORD / "run_manifest_291.json").write_text(json.dumps(manifest, indent=2) + "\n")
    be.write_provenance(RECORD)
    print(f"[291] deck {DECK} ({DECK.stat().st_size / 1e6:.1f} MB, {n} slides)")


if __name__ == "__main__":
    main()
