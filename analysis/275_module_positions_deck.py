"""Render empty male-CNS brain scenes with one module ROI highlighted, then build
the sub-brain module-position deck.

Question: where does each of the seven regional modules sit in the male-CNS brain
when the scene carries only the native brain envelope and the module's ROI mesh?

Inputs:
  - data/sub_brain_regional/tables/01_module_definitions.csv
  - data/sub_brain_regional/tables/03_module_scope.csv (MCNS counts)
Outputs:
  - data/processed/sub_brain_regional/module_positions/<module>_*/ (scene HTML,
    clean front/dorsal PNGs; ignored bulk)
  - figures/type_mapper-sub-brain-modules.pptx
  - records/2026-11-16_sub-brain-regional-analysis/run_manifest_275.json

DROCAT: `visualize_skeleton.VisualizeSkeleton` and `WebDriverExportSession`,
male-cns:v1.0, target DROCAT commit recorded by drocat_backend.provenance().
No neuron layers are rendered: the scene is brain mesh + ROI mesh only.
"""

from __future__ import annotations

import argparse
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

RECORD = ROOT / "records" / "2026-11-16_sub-brain-regional-analysis"
TABLES = ROOT / "data" / "sub_brain_regional" / "tables"
OUT_ROOT = ROOT / "data" / "processed" / "sub_brain_regional" / "module_positions"
DECK = ROOT / "figures" / "type_mapper-sub-brain-modules.pptx"

STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
PURPLE = RGBColor(0x94, 0x67, 0xBD)
INK = RGBColor(0x33, 0x33, 0x33)
MUTED = RGBColor(0x66, 0x66, 0x66)
LIGHT = RGBColor(0xF3, 0xEF, 0xF8)

MODULES = [
    {
        "key": "FB",
        "title": "Fan-shaped body (FB)",
        "rule": "FB* (MCNS native types)",
        "roi": "FB",
        "roi_label": "FB",
        "caption": "Fan-shaped body",
    },
    {
        "key": "EB",
        "title": "Ellipsoid body (EB)",
        "rule": "ER* | ExR* | EPG*",
        "roi": "EB",
        "roi_label": "EB",
        "caption": "Ellipsoid body",
    },
    {
        "key": "optic",
        "title": "Optic lobe",
        "rule": "intrinsic optic types",
        "roi": ["ME", "LO", "LOP", "AME"],
        "roi_label": "ME + LO + LOP + AME (L/R)",
        "caption": "Optic lobe",
        "note": "The optic lobe is drawn from its four component neuropils so the "
                "lobe remains legible; the lamina is removed and the parent Optic "
                "outline is not used.",
    },
    {
        "key": "MB",
        "title": "Mushroom body (MB)",
        "rule": "KC*",
        "roi": ["CA", "PED", "aL", "bL", "gL", "a'L", "b'L"],
        "roi_label": "CA + PED + lobes (L/R)",
        "caption": "Mushroom body",
        "note": "The male-CNS parent MB ROI has no mesh; the page composites the "
                "calyx, peduncle and lobe sub-ROIs.",
    },
    {
        "key": "clock",
        "title": "Clock network",
        "rule": "validated 32-type bodyIds",
        "roi": None,
        "roi_label": "no single ROI",
        "caption": "Clock network",
    },
    {
        "key": "LH",
        "title": "Lateral horn (LH)",
        "rule": "LH*",
        "roi": "LH",
        "roi_label": "LH(L/R)",
        "caption": "Lateral horn",
    },
    {
        "key": "AL",
        "title": "Antennal lobe (AL)",
        "rule": "ALPN | ALLN | ALIN | ALON",
        "roi": "AL",
        "roi_label": "AL(L/R)",
        "caption": "Antennal lobe",
    },
]

WHOLE_BRAIN = {
    "key": "whole_brain",
    "title": "Whole brain envelope",
    "rule": "whole male-CNS brain, no module filter",
    "roi": None,
    "roi_label": "whole brain (no ROI)",
    "caption": "Whole brain envelope",
    "note": "The full native brain envelope is drawn in purple at 30% opacity; "
            "there is no module ROI and no cell overlay.",
    "brain_color": (148, 103, 189, 0.3),
}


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


def render_scene(module: dict) -> dict:
    saveas = f"{module['key']}_module"
    out_dir = OUT_ROOT / f"{module['key']}_{STAMP}"
    out_dir.mkdir(parents=True, exist_ok=True)
    if module["roi"] is None:
        mesh_roi = []
    elif isinstance(module["roi"], list):
        mesh_roi = module["roi"]
    else:
        mesh_roi = [module["roi"]]
    vs = VisualizeSkeleton(
        dataset="male-cns:v1.0",
        neuron_layers=[],
        mesh_roi=mesh_roi,
        brain_mesh="native",
        brain_mesh_color=module.get("brain_color", "auto"),
        vnc_mesh=False,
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
    top = clean / f"{module['key']}_top.png"

    width, height, scale = 1600, 1200, 2
    with WebDriverExportSession(width=width, height=height, scale=scale) as session:
        session.load_html(str(html), render_wait=3, background_color="white")
        session.driver.execute_script(
            """
            var gd=document.querySelector('.js-plotly-plot');
            Plotly.relayout(gd,{showlegend:false,margin:{l:0,r:0,t:0,b:0},
              width:arguments[0],height:arguments[1],
              paper_bgcolor:'white',plot_bgcolor:'white'});
            """,
            width * scale,
            height * scale,
        )
        views = [
            ("front", {"x": 0, "y": 0, "z": -1.75}, {"x": 0, "y": -1, "z": 0}, front),
            ("top", {"x": 0, "y": -1.75, "z": 0}, {"x": 0, "y": 0, "z": 1}, top),
        ]
        for name, eye, up, path in views:
            session.driver.execute_script(
                """
                var gd=document.querySelector('.js-plotly-plot');
                Plotly.relayout(gd,{'scene.camera':{eye:arguments[0],up:arguments[1],
                  center:{x:0,y:0,z:0}}});
                """,
                eye,
                up,
            )
            time.sleep(1.5)
            session.driver.execute_script(clean_ui_js())
            time.sleep(0.4)
            session.screenshot(
                str(path), auto_crop=True, margin=40,
                background_color=(255, 255, 255),
            )
    return {
        "module": module["key"],
        "roi": module["roi"],
        "roi_label": module["roi_label"],
        "scene": str(scene.relative_to(ROOT)),
        "html": str(html.relative_to(ROOT)),
        "front": str(front.relative_to(ROOT)),
        "top": str(top.relative_to(ROOT)),
        "neuron_layers": 0,
        "brain_mesh": "native",
        "mesh_color": "#9467bd",
        "mesh_alpha": 0.3,
        "brain_color": module.get("brain_color", "auto"),
    }


def add_text(slide, x, y, w, h, lines, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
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
    bar.fill.solid()
    bar.fill.fore_color.rgb = PURPLE
    bar.line.fill.background()
    return bar


def add_picture_fit(slide, path, x, y, w, h):
    with Image.open(path) as im:
        iw, ih = im.size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    left = x + (w - pw) / 2
    top = y + (h - ph) / 2
    return slide.shapes.add_picture(
        str(path), Inches(left), Inches(top), Inches(pw), Inches(ph)
    )


def page_footer(slide, n, total):
    add_text(
        slide,
        0.8,
        28.75,
        18.0,
        0.4,
        [(
            "male-CNS v1.0  ·  empty scene, no neuron skeletons  ·  "
            "native coordinates  ·  render 2026-11-16",
            9,
            False,
            MUTED,
        )],
    )
    add_text(
        slide,
        19.2,
        28.75,
        1.0,
        0.4,
        [(f"{n} / {total}", 9, False, MUTED)],
        align=PP_ALIGN.RIGHT,
    )


def make_cover_sheet(rows: dict) -> Path:
    tile_w, tile_h, label_h, margin = 700, 500, 54, 22
    cols, grid_rows = 3, 3
    sheet_w = cols * tile_w + (cols + 1) * margin
    sheet_h = grid_rows * (tile_h + label_h) + (grid_rows + 1) * margin
    sheet = Image.new("RGB", (sheet_w, sheet_h), "white")
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype(
            "/System/Library/Fonts/Supplemental/Arial.ttf", 38
        )
    except OSError:
        font = ImageFont.load_default()
    tiles = MODULES + [WHOLE_BRAIN]
    for i, module in enumerate(tiles):
        col, row = i % cols, i // cols
        x = margin + col * (tile_w + margin)
        y = margin + row * (tile_h + label_h + margin)
        with Image.open(ROOT / rows[module["key"]]["front"]) as im:
            im = im.convert("RGB")
            im.thumbnail((tile_w, tile_h))
            left = x + (tile_w - im.width) // 2
            top = y + (tile_h - im.height) // 2
            sheet.paste(im, (left, top))
        label = "whole brain" if module["key"] == "whole_brain" else module["key"]
        bbox = draw.textbbox((0, 0), label, font=font)
        draw.text(
            (x + (tile_w - (bbox[2] - bbox[0])) / 2, y + tile_h + 4),
            label, fill="#333333", font=font,
        )
    x = margin + 2 * (tile_w + margin)
    y = margin + 2 * (tile_h + label_h + margin) + 170
    draw.multiline_text(
        (x + 40, y), "Purple = ROI / whole brain\n30% opacity",
        fill="#9467bd", font=font, spacing=12,
    )
    out = OUT_ROOT / "cover_module_positions.png"
    sheet.save(out)
    return out


def build_deck(rows, count_by_module):
    prs = Presentation()
    prs.slide_width = Inches(21.0)
    prs.slide_height = Inches(29.7)
    blank = prs.slide_layouts[6]
    total = len(MODULES) + 3

    s = prs.slides.add_slide(blank)
    add_text(
        s, 0.8, 0.9, 19.4, 0.8,
        [("Sub-brain module positions", 36, True, INK)],
    )
    add_rule(s, 1.85)
    add_text(
        s, 0.8, 2.15, 19.4, 1.2,
        [("male-CNS brain mesh  ·  module ROI meshes  ·  no neuron skeletons", 20, False, MUTED)],
    )
    add_text(
        s, 0.8, 4.0, 19.4, 3.8,
        [
            ("Seven modules:  FB  ·  EB  ·  optic lobe  ·  MB  ·  clock  ·  LH  ·  AL",
             18, True, PURPLE),
            ("Each module page carries the native male-CNS brain envelope and one "
             "module's ROI mesh in purple at 30% opacity. The scene is empty by request: "
             "no skeletons, synapses or cell overlays.", 16, False, INK),
            ("Two views per module, plus a whole-brain envelope page: a frontal view "
             "and a dorsal (top) view. Positions are in male-CNS native coordinates; "
             "no registration or cross-volume transform is applied.", 16, False, INK),
            ("ROI meshes are anatomical context, not membership filters. Cell and "
             "native-type counts come from the regional inventory (269–276).",
             16, False, INK),
            ("Clock exception: the clock module is a distributed 32-type population, "
             "not a single neuropil, so its page shows the brain mesh only.",
             16, False, INK),
        ],
    )
    cover_sheet = make_cover_sheet(rows)
    add_picture_fit(s, cover_sheet, 0.8, 7.9, 19.4, 14.2)
    add_text(
        s, 0.8, 22.25, 19.4, 0.45,
        [("All seven modules plus the whole-brain envelope — frontal views; dorsal "
          "views follow on each module page",
          14, False, MUTED)],
        align=PP_ALIGN.CENTER,
    )
    add_text(
        s, 0.8, 23.1, 19.4, 2.0,
        [(
            "Source: DROCAT Visualization → Skeleton; dataset male-cns:v1.0; "
            "brain mesh 'native'; module pages use the default brain colour, the "
            "whole-brain page uses purple #9467bd at 30% opacity; ROI colour #9467bd.",
            14, False, MUTED,
        )],
    )
    page_footer(s, 1, total)

    for idx, module in enumerate(MODULES, start=2):
        row = rows[module["key"]]
        s = prs.slides.add_slide(blank)
        add_text(
            s, 0.8, 0.55, 19.4, 0.8,
            [(module["title"], 32, True, INK)],
        )
        add_rule(s, 1.5)
        add_text(
            s, 0.8, 1.72, 19.4, 0.6,
            [(
                f"{row['n_neurons']:,} neurons  ·  {row['n_types']} native types  ·  "
                f"membership: {module['rule']}",
                16, False, MUTED,
            )],
        )

        add_picture_fit(s, ROOT / row["front"], 0.8, 2.45, 19.4, 10.6)
        add_text(
            s, 0.8, 13.15, 19.4, 0.45,
            [("Front view — anterior", 14, False, MUTED)],
            align=PP_ALIGN.CENTER,
        )

        add_picture_fit(s, ROOT / row["top"], 0.8, 13.85, 19.4, 8.9)
        add_text(
            s, 0.8, 22.9, 19.4, 0.45,
            [("Dorsal view — top", 14, False, MUTED)],
            align=PP_ALIGN.CENTER,
        )

        if module["roi"]:
            roi_line = (
                f"ROI mesh: {module['roi_label']}  ·  purple #9467bd  ·  30% opacity"
            )
        else:
            roi_line = (
                "ROI mesh: none  ·  the clock is a distributed 32-type population, "
                "not a single neuropil"
            )
        info = [
            (roi_line, 16, True, PURPLE),
            ("Brain mesh: male-CNS native envelope, default colour and opacity. "
             "No neuron skeletons, synapses or cell overlays are shown.",
             14, False, INK),
            (f"Membership count (MCNS): {row['n_neurons']:,} neurons / "
             f"{row['n_types']} native types. ROI membership is context only; "
             "it does not add or remove cells from the module.",
             14, False, INK),
        ]
        if module.get("note"):
            info.append((module["note"], 14, False, INK))
        info.append((f"Scene: {row['scene']}", 10, False, MUTED))
        add_text(s, 0.8, 24.05, 19.4, 3.7, info)
        page_footer(s, idx, total)

    wb = rows["whole_brain"]
    s = prs.slides.add_slide(blank)
    add_text(
        s, 0.8, 0.55, 19.4, 0.8,
        [("Whole brain envelope", 32, True, INK)],
    )
    add_rule(s, 1.5)
    add_text(
        s, 0.8, 1.72, 19.4, 0.6,
        [("Full male-CNS brain · no module filter · purple at 30% opacity",
          16, False, MUTED)],
    )
    add_picture_fit(s, ROOT / wb["front"], 0.8, 2.45, 19.4, 10.6)
    add_text(
        s, 0.8, 13.15, 19.4, 0.45,
        [("Front view — anterior", 14, False, MUTED)],
        align=PP_ALIGN.CENTER,
    )
    add_picture_fit(s, ROOT / wb["top"], 0.8, 13.85, 19.4, 8.9)
    add_text(
        s, 0.8, 22.9, 19.4, 0.45,
        [("Dorsal view — top", 14, False, MUTED)],
        align=PP_ALIGN.CENTER,
    )
    add_text(
        s, 0.8, 24.05, 19.4, 3.7,
        [
            ("Brain mesh: full native male-CNS envelope · purple #9467bd · 30% opacity",
             16, True, PURPLE),
            ("No module ROI, no neuron skeletons, synapses or cell overlays.", 14, False, INK),
            ("This is the same brain envelope used on the module pages, coloured "
             "purple at 30% opacity for a whole-brain reference view.", 14, False, INK),
            (f"Scene: {wb['scene']}", 10, False, MUTED),
        ],
    )
    page_footer(s, len(MODULES) + 2, total)

    s = prs.slides.add_slide(blank)
    add_text(
        s, 0.8, 0.55, 19.4, 0.8,
        [("Module ROI summary", 32, True, INK)],
    )
    add_rule(s, 1.5)
    add_text(
        s, 0.8, 1.8, 19.4, 0.5,
        [("One ROI mesh per module, except the distributed clock network", 16, False, MUTED)],
    )

    headers = ["Module", "ROI mesh", "MCNS neurons", "Native types", "Membership rule"]
    table_shape = s.shapes.add_table(
        len(MODULES) + 1, len(headers), Inches(0.8), Inches(2.65),
        Inches(19.4), Inches(7.7),
    )
    table = table_shape.table
    widths = [2.8, 4.0, 3.0, 2.8, 6.8]
    for i, width in enumerate(widths):
        table.columns[i].width = Inches(width)
    for j, header in enumerate(headers):
        cell = table.cell(0, j)
        cell.text = header
        cell.fill.solid()
        cell.fill.fore_color.rgb = PURPLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        for run in p.runs:
            run.font.name = "Arial"
            run.font.size = Pt(14)
            run.font.bold = True
            run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for i, module in enumerate(MODULES, start=1):
        row = rows[module["key"]]
        values = [
            module["title"],
            module["roi_label"],
            f"{row['n_neurons']:,}",
            str(row["n_types"]),
            module["rule"],
        ]
        for j, value in enumerate(values):
            cell = table.cell(i, j)
            cell.text = value
            cell.fill.solid()
            cell.fill.fore_color.rgb = LIGHT if i % 2 else RGBColor(0xFF, 0xFF, 0xFF)
            p = cell.text_frame.paragraphs[0]
            for run in p.runs:
                run.font.name = "Arial"
                run.font.size = Pt(13)
                run.font.color.rgb = INK
    add_text(
        s, 0.8, 10.9, 19.4, 4.0,
        [
            ("Clock: no single ROI mesh. The 32-type clock population is distributed "
             "across the brain; the clock page therefore carries the brain envelope only.",
             14, False, INK),
            ("Optic: the mesh is a composite of ME, LO, LOP and AME, one ROI per "
             "hemisphere. The lamina is not included. The module membership is intrinsic "
             "optic types only; photoreceptors, visual-projection and visual-centrifugal "
             "neurons are partners, not members.",
             14, False, INK),
            ("MB: the male-CNS parent MB ROI has no mesh, so the page composites CA, "
             "PED, aL, bL, gL, a'L and b'L. FB and EB use the unpaired parent ROI; "
             "LH and AL use bilateral halves.",
             14, False, INK),
            ("Whole brain: the final content page draws the full native envelope in "
             "purple at 30% opacity, with no ROI and no cells.", 14, False, INK),
        ],
    )
    page_footer(s, len(MODULES) + 3, total)

    DECK.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(DECK))
    return len(prs.slides)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        '--deck-only', action='store_true',
        help='rebuild the deck from the existing scene_index.json',
    )
    args = parser.parse_args()
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    definitions = {
        row["module"]: row
        for row in pl.read_csv(TABLES / "01_module_definitions.csv").to_dicts()
    }
    scope = pl.read_csv(TABLES / "03_module_scope.csv")
    counts = {
        row["module"]: row
        for row in scope.filter(pl.col("volume") == "MCNS").to_dicts()
    }
    for module in MODULES:
        assert module["key"] in definitions, module["key"]
        assert module["key"] in counts, module["key"]

    index_path = OUT_ROOT / "scene_index.json"
    if args.deck_only:
        rows = json.loads(index_path.read_text(encoding="utf-8"))["scenes"]
        for module in MODULES:
            rows[module["key"]].update(counts[module["key"]])
    else:
        rows = {}
        for module in MODULES:
            print(f"[275] rendering {module['key']} ...", flush=True)
            row = render_scene(module)
            row.update(counts[module["key"]])
            rows[module["key"]] = row
        print("[275] rendering whole brain ...", flush=True)
        whole = render_scene(WHOLE_BRAIN)
        whole.update({"n_neurons": None, "n_types": None})
        rows["whole_brain"] = whole

        index = {
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "dataset": "male-cns:v1.0",
            "definition": "empty brain mesh + module ROI mesh; no neuron skeletons",
            "stamp": STAMP,
            "scenes": rows,
        }
        index_path.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")

    n_slides = build_deck(rows, counts)
    output_paths = [DECK]
    for row in rows.values():
        output_paths.extend([ROOT / row["front"], ROOT / row["top"]])

    manifest = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "script": "analysis/275_module_positions_deck.py",
        "stamp": STAMP,
        "dataset": "male-cns:v1.0",
        "approach": "DROCAT visualize_skeleton; brain mesh native, ROI mesh purple alpha 0.3; no neuron layers",
        "deck": str(DECK.relative_to(ROOT)),
        "deck_sha256": sha256(DECK),
        "deck_slides": n_slides,
        "scene_index": str(index_path.relative_to(ROOT)),
        "cover_sheet": str((OUT_ROOT / "cover_module_positions.png").relative_to(ROOT)),
        "cover_sheet_sha256": sha256(OUT_ROOT / "cover_module_positions.png"),
        "scenes": [
            {
                "module": row["module"],
                "roi": row["roi"],
                "scene": row["scene"],
                "front": row["front"],
                "top": row["top"],
                "front_sha256": sha256(ROOT / row["front"]),
                "top_sha256": sha256(ROOT / row["top"]),
                "n_neurons": row["n_neurons"],
                "n_types": row["n_types"],
            }
            for row in rows.values()
        ],
        "gates": {
            "all_seven_modules_rendered": len([
                k for k in rows if k != "whole_brain"]) == 7,
            "whole_brain_scene": "whole_brain" in rows,
            "no_neuron_layers": all(r["neuron_layers"] == 0 for r in rows.values()),
            "brain_mesh_native": all(r["brain_mesh"] == "native" for r in rows.values()),
            "roi_mesh_purple_alpha_0_3": all(
                r["mesh_color"] == "#9467bd" and r["mesh_alpha"] == 0.3
                for r in rows.values()
            ),
            "whole_brain_purple_alpha_0_3": list(
                rows["whole_brain"].get("brain_color", "auto")) == [148, 103, 189, 0.3],
            "clock_has_no_roi": rows["clock"]["roi"] is None,
            "deck_written": DECK.is_file(),
            "deck_nonempty": DECK.stat().st_size > 1_000_000 if DECK.is_file() else False,
        },
        "provenance": be.provenance(),
    }
    manifest_path = RECORD / "run_manifest_275.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"[275] deck {DECK} ({DECK.stat().st_size / 1e6:.1f} MB, {n_slides} slides)")
    print(f"[275] manifest {manifest_path}")


if __name__ == "__main__":
    main()
