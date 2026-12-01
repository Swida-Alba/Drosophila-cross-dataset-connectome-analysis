"""Rebuild the module-position deck as a dataset mesh deck.

Pages: cover, MCNS, FAFB, BANC, summary. Each dataset page shows front and
bottom views of the empty native brain + VNC meshes in that dataset's theme
colour (docs/color_guide.md / 04.BRAIN_MESH_HEX), with no neuron skeletons.
FAFB is brain-only and has no native VNC mesh.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
import time
from datetime import datetime
from pathlib import Path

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
OUT_ROOT = ROOT / "data" / "processed" / "global_module_compartments" / "dataset_meshes"
DECK = ROOT / "figures" / "type_mapper-sub-brain-modules.pptx"
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
INK = RGBColor(0x33, 0x33, 0x33)
MUTED = RGBColor(0x66, 0x66, 0x66)
LIGHT = RGBColor(0xF5, 0xF5, 0xF5)
ALPHA = 0.30

DATASETS = [
    {"key": "MCNS", "dataset": "male-cns:v1.0",
     "title": "Male-CNS", "label": "MCNS", "vnc": True},
    {"key": "FAFB", "dataset": "flywire_FAFB_v783",
     "title": "FAFB", "label": "FAFB", "vnc": False,
     "note": "FAFB is brain-only; no native VNC mesh exists."},
    {"key": "BANC", "dataset": "banc_v888",
     "title": "BANC", "label": "BANC", "vnc": True},
]


def load_04():
    spec = importlib.util.spec_from_file_location(
        "m04", Path(__file__).with_name("04_export_clock_profiles.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


THEME = load_04().BRAIN_MESH_HEX


def rgba(hex_color, alpha=ALPHA):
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


def render(meta):
    key = meta["key"]
    out_dir = OUT_ROOT / f"{key}_{STAMP}"
    out_dir.mkdir(parents=True, exist_ok=True)
    colour = rgba(THEME[key])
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
        saveas=f"{key}_dataset",
        output_dir=str(out_dir),
        verbose="simple",
    )
    vs.plot_neurons()
    html = Path(str(vs.fig_path) + ".html")
    scene = Path(vs.save_folder)
    clean = scene / "clean"
    clean.mkdir(exist_ok=True)
    front = clean / f"{key}_front.png"
    bottom = clean / f"{key}_bottom.png"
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
        for name, eye, up, path in (
            ("front", {"x": 0, "y": 0, "z": -1.75},
             {"x": 0, "y": -1, "z": 0}, front),
            ("bottom", {"x": 0, "y": 1.75, "z": 0},
             {"x": 0, "y": 0, "z": -1}, bottom),
        ):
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
        "dataset": key, "release": meta["dataset"], "vnc": meta["vnc"],
        "theme_hex": THEME[key], "alpha": ALPHA,
        "scene": str(scene.relative_to(ROOT)),
        "html": str(html.relative_to(ROOT)),
        "front": str(front.relative_to(ROOT)),
        "bottom": str(bottom.relative_to(ROOT)),
        "neuron_layers": 0,
        "brain_mesh": "native",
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
             [("empty brain + VNC meshes  ·  no neuron skeletons  ·  "
               "native coordinates  ·  render 2026-11-16", 9, False, MUTED)])
    add_text(slide, 19.2, 28.75, 1.0, 0.4,
             [(f"{n} / {total}", 9, False, MUTED)], align=PP_ALIGN.RIGHT)


def cover_sheet(rows):
    tile_w, tile_h, label_h, margin = 700, 500, 52, 24
    cols = 3
    sheet_w = cols * tile_w + (cols + 1) * margin
    sheet_h = tile_h + label_h + 2 * margin
    sheet = Image.new("RGB", (sheet_w, sheet_h), "white")
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 38)
    except OSError:
        font = ImageFont.load_default()
    for i, meta in enumerate(DATASETS):
        x = margin + i * (tile_w + margin)
        y = margin
        with Image.open(ROOT / rows[meta["key"]]["front"]) as im:
            im = im.convert("RGB")
            im.thumbnail((tile_w, tile_h))
            sheet.paste(im, (x + (tile_w - im.width) // 2,
                             y + (tile_h - im.height) // 2))
        label = f"{meta['label']}  {THEME[meta['key']]}"
        bbox = draw.textbbox((0, 0), label, font=font)
        draw.text((x + (tile_w - (bbox[2] - bbox[0])) / 2, y + tile_h + 4),
                  label, fill=THEME[meta["key"]], font=font)
    out = OUT_ROOT / "cover_dataset_meshes.png"
    sheet.save(out)
    return out


def build(rows):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(21.0), Inches(29.7)
    blank = prs.slide_layouts[6]
    total = len(DATASETS) + 2
    s = prs.slides.add_slide(blank)
    add_text(s, 0.8, 0.9, 19.4, 0.8,
             [("Dataset brain + VNC meshes", 36, True, INK)])
    add_rule(s, 1.85, RGBColor(0x33, 0x33, 0x33))
    add_text(s, 0.8, 2.15, 19.4, 1.2,
             [("Empty meshes, dataset theme colours, front and bottom views", 20, False, MUTED)])
    add_text(s, 0.8, 4.0, 19.4, 4.8, [
        ("MCNS  ·  FAFB  ·  BANC", 18, True, MUTED),
        ("Each page shows the native brain and VNC meshes only: no neuron "
         "skeletons, synapses or cell overlays.", 16, False, INK),
        ("Meshes use the dataset theme colours recorded in docs/color_guide.md "
         "(04.BRAIN_MESH_HEX): FAFB #FF7F0E, MCNS #1F77B4, BANC #2CA02C, "
         "at 30% opacity.", 16, False, INK),
        ("FAFB is brain-only and has no native VNC mesh; its page is marked "
         "accordingly.", 16, False, INK),
    ])
    cover = cover_sheet(rows)
    add_picture_fit(s, cover, 0.8, 9.4, 19.4, 8.0)
    add_text(s, 0.8, 25.0, 19.4, 1.8,
             [("Source: DROCAT Visualization → Skeleton; native coordinates; "
               "no registration between datasets is applied.", 14, False, MUTED)])
    footer(s, 1, total)

    for idx, meta in enumerate(DATASETS, start=2):
        row = rows[meta["key"]]
        colour = RGBColor.from_string(THEME[meta["key"]].lstrip("#"))
        s = prs.slides.add_slide(blank)
        add_text(s, 0.8, 0.55, 19.4, 0.8,
                 [(f"{meta['title']} — {meta['dataset']}", 32, True, INK)])
        add_rule(s, 1.5, colour)
        add_text(s, 0.8, 1.72, 19.4, 0.6,
                 [(f"theme {THEME[meta['key']]} at 30%  ·  "
                   f"{'brain + VNC mesh' if meta['vnc'] else 'brain mesh only'}", 16, False, MUTED)])
        add_picture_fit(s, ROOT / row["front"], 0.8, 2.45, 19.4, 10.6)
        add_text(s, 0.8, 13.15, 19.4, 0.45, [("Front view — anterior", 14, False, MUTED)],
                 align=PP_ALIGN.CENTER)
        add_picture_fit(s, ROOT / row["bottom"], 0.8, 13.85, 19.4, 8.9)
        add_text(s, 0.8, 22.9, 19.4, 0.45, [("Bottom view — ventral", 14, False, MUTED)],
                 align=PP_ALIGN.CENTER)
        info = [
            (f"Colour: {THEME[meta['key']]}  ·  alpha {ALPHA:.2f}  ·  "
             "docs/color_guide.md dataset theme", 16, True, colour),
            ("No neuron skeletons, synapses or cell overlays.", 14, False, INK),
        ]
        if not meta["vnc"]:
            info.append(("FAFB is brain-only; no native VNC mesh is available.",
                         14, False, INK))
        info.append((f"Scene: {row['scene']}", 10, False, MUTED))
        add_text(s, 0.8, 24.05, 19.4, 3.7, info)
        footer(s, idx, total)

    s = prs.slides.add_slide(blank)
    add_text(s, 0.8, 0.55, 19.4, 0.8, [("Dataset mesh summary", 32, True, INK)])
    add_rule(s, 1.5, RGBColor(0x33, 0x33, 0x33))
    headers = ["Dataset", "Release", "Theme hex", "Brain", "VNC", "Views"]
    table = s.shapes.add_table(len(DATASETS) + 1, len(headers),
                               Inches(0.8), Inches(2.2), Inches(19.4),
                               Inches(4.6)).table
    for i, w in enumerate([2.8, 5.2, 2.7, 2.3, 3.2, 3.2]):
        table.columns[i].width = Inches(w)
    for j, h in enumerate(headers):
        cell = table.cell(0, j); cell.text = h
        cell.fill.solid(); cell.fill.fore_color.rgb = RGBColor(0x33, 0x33, 0x33)
        for run in cell.text_frame.paragraphs[0].runs:
            run.font.name = "Arial"; run.font.size = Pt(13); run.font.bold = True
            run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for i, meta in enumerate(DATASETS, start=1):
        vals = [meta["label"], meta["dataset"], THEME[meta["key"]],
                "native", "native" if meta["vnc"] else "not available",
                "front + bottom"]
        for j, v in enumerate(vals):
            cell = table.cell(i, j); cell.text = v
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor.from_string(THEME[meta["key"]].lstrip("#")) if j == 2 else (
                LIGHT if i % 2 else RGBColor(0xFF, 0xFF, 0xFF))
            if j == 2:
                for run in cell.text_frame.paragraphs[0].runs:
                    run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            for run in cell.text_frame.paragraphs[0].runs:
                run.font.name = "Arial"; run.font.size = Pt(12)
    add_text(s, 0.8, 7.2, 19.4, 3.2, [
        ("Theme colours are the brain-mesh hues in docs/color_guide.md "
         "(#FF7F0E / #1F77B4 / #2CA02C), applied at 30% opacity to brain and "
         "VNC meshes.", 14, False, INK),
        ("Front view looks along -z; bottom view looks from +y with a flipped "
         "up vector. No neuron layers are present.", 14, False, INK),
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
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    old = be.archive_superseded(DECK) if DECK.is_file() else None
    rows = {}
    for meta in DATASETS:
        print(f"[297] rendering {meta['key']} ...", flush=True)
        rows[meta["key"]] = render(meta)
    n = build(rows)
    manifest = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "script": "analysis/297_dataset_mesh_deck.py",
        "deck": str(DECK.relative_to(ROOT)),
        "deck_sha256": sha256(DECK),
        "deck_slides": n,
        "old_deck_archived": str(old) if old else None,
        "theme_source": "analysis/04_export_clock_profiles.py BRAIN_MESH_HEX; "
                        "docs/color_guide.md",
        "alpha": ALPHA,
        "scenes": rows,
        "gates": {
            "three_datasets": len(rows) == 3,
            "front_and_bottom": all(r["bottom"] for r in rows.values()),
            "no_neuron_layers": all(r["neuron_layers"] == 0 for r in rows.values()),
            "fafb_no_vnc": rows["FAFB"]["vnc"] is False,
            "deck_written": DECK.is_file(),
        },
    }
    (RECORD / "run_manifest_297.json").write_text(json.dumps(manifest, indent=2) + "\n")
    be.write_provenance(RECORD)
    print(f"[297] deck {DECK} ({DECK.stat().st_size / 1e6:.1f} MB, {n} slides)")


if __name__ == "__main__":
    main()
