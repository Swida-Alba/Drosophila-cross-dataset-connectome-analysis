#!/usr/bin/env python
"""41 — the validated `SMP227` split as a Net-Viz flow network, styled from the exported view state.

Question
    `SMP227` is one male-CNS `type` name covering six neurons that the FAFB->male-CNS mapping
    spreads over two FAFB clock types, and `26` published one settled letter per neuron. The
    user hand-wrote that reading as an edge list (`SMP227 -> each bodyId -> its settled type`).
    This run renders it as the interactive graph the UI > Visualization > Net-Viz tab produces,
    styled like the mapping graph the user arranges by hand, and files the edge list beside the
    figure so the pair has a versioned home.

Backend (AGENTS.md §1 — used, not reimplemented)
    DROCAT's Net-Viz producer: `vispath-subproject/src/vispath_pkg/vispath.py :: VisualizePath`,
    the class `ui/runner.py` drives for the tab (`plot_path` -> `vp.visualize()`), called headless
    through `visualize_network()` so only the network HTML is written (no Sankey, no heatmap, no
    data workbook). The view state is baked in through §2.20's shared helper
    `data/clock_native_and_mapper/tier_ladders_render.py :: apply_on_load` — imported, never copied.

Style source (the user's instruction of 2026-10-06: "use the exported layout file for styling")
    `figures/type_mapper-mapping_graph-20261003_230026-layout-bak.json` — the viewer's own
    network-state v2 export of the arranged mapping graph. Nothing is retyped from it: the group
    hues + node alpha come from its `groupDefaults`, the node geometry from the modal
    `nodeGeometry` pair, the edge base from its (uniform-checked) `edgeStyles`, and the style
    knobs from its `globalStyles`. `figures/type_mapper-flow_network-…-pptsafe.html` stays the
    reference for what the figure FAMILY looks like as a file (the same template generation, and
    the offline/self-contained property measured below).

    Why a state is baked rather than left in the browser: the current Net-Viz template never
    auto-fits (measured in the two files' page code — the 09-28 generation ends its init with
    `cy.fit(null, 50)`, the current one replaced that with "no auto-fit on load: the page opens at
    100% zoom" and `config.fit = false`), so a freshly exported view opens centred on the model
    origin with whatever the async layout left there. An arrangement that lives only in a reader's
    localStorage is not a deliverable (AGENTS.md §7), so this run writes the positions into the
    file and the viewer applies them on load.

Inputs
    `~/Downloads/SMP227_validated-edgelist.csv`  12 edges / 9 nodes, every weight 1 (curated).
    `data/clock_validated_expanded/MCNS_validated_245.csv`  the published table the list must
        reproduce (`26`); its `type`/`bodyId`/`settled_type` columns decide the node groups.
    `neuron_indexes/flywire_FAFB_v783/neuron_index.parquet`  §0's `circadian_clock` types, so a
        node that claims to be a FAFB clock type is checked against the axiom.

Outputs (the destination the user named; this folder IS tracked)
    `data/clock_validated_expanded/SMP227_validated_edgelist.csv`   the moved input
    `data/clock_validated_expanded/MCNS_validated_SMP227_network.html`  the view
    `data/raw/network_scenes/plot-network_<stem>_<stamp>/`  the working render (ignored)
    `records/<date>_<producer>-smp227-validated-network/{run_manifest.json, record.md,
        provenance.json}`

Gates — each refuses rather than drawing something that merely reads correctly
    1. the list is ONE male-CNS type: 9 nodes = 1 type name + 6 bodyIds + 2 FAFB types, and the
       six bodyIds are exactly that type's rows in the published table;
    2. every neuron->type edge equals that row's `settled_type` (the list says nothing new) and
       every type->neuron edge is present, so no neuron hangs unassigned;
    3. the two FAFB names are §0 `circadian_clock` types;
    4. every weight is 1 — the `09` caveat: uniform weights make link width schematic, and no
       flow quantity may be read off the figure;
    5. the style file supplies every key this figure claims (both group hues, a modal geometry,
       a UNIFORM edge base), else the run refuses;
    6. the RENDERED payload is re-read: node/edge census, each node's group + hue, the shape key
       vispath emits only for a non-circle generation, the edge base colour, and 0 external
       `<script src>`/`<link href=http>` references (the cited figure's offline property);
    7. the filed file is then driven in a headless browser and measured: the baked state must be
       what the viewer shows — node positions within 0.5 px of the authored ones, the applied
       background colour/opacity/shape/size, and the whole graph inside the canvas, so the figure
       cannot ship as the blank frame the un-fitted template produces;
    8. the move is byte-checked (SHA-256 before and after) and a differing file already at the
       destination refuses rather than overwriting (§3).

Usage
    python analysis/41_smp227_validated_network.py [--edgelist PATH] [--stamp NAME]
        [--dest-dir PATH] [--skip-move] [--no-browser-gate] [--dry-run]
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

DEFAULT_EDGELIST = Path("~/Downloads/SMP227_validated-edgelist.csv")
VALIDATED = be.PROJECT / "data/clock_validated_expanded/MCNS_validated_245.csv"
STYLE_STATE = be.FIGURES / "type_mapper-mapping_graph-20261003_230026-layout-bak.json"
GENERATION_REF = be.FIGURES / "type_mapper-flow_network-20260928_113705-pptsafe.html"
TIER_LIBRARY = be.PROJECT / "data/clock_native_and_mapper/tier_ladders_render.py"
DEST_DIR = be.PROJECT / "data/clock_validated_expanded"
CSV_NAME = "SMP227_validated_edgelist.csv"
HTML_NAME = "MCNS_validated_SMP227_network.html"
WORK_ROOT = be.RAW / "network_scenes"

#: Node kind -> the style file's group whose hue it inherits. The exported state colours by
#: DATASET SIDE (its node ids are `<id>|<dataset>|<type>`, and every male-CNS-side node is MCNS),
#: so the male-CNS type name and its six neurons share `MCNS` and the two FAFB letters are `FAFB`;
#: which node is which stays readable from the label and the three bands. The state's hand-set
#: orange borders (26 of 103 nodes) are a highlight on THAT figure, not a style, and are not
#: imported.
GROUP_OF_KIND = {"mcns_type": "MCNS", "mcns_neuron": "MCNS", "fafb_type": "FAFB"}

#: Authored arrangement: the template's own default inter-node gap, and bands far enough apart
#: that the 9-node graph sits inside a ~1300x880 canvas at the 100% zoom the template opens with.
GAP_X = 90
BAND_Y = 150
#: slack the browser gate leaves around the graph for a node label or an arrowhead
MARGIN_PX = 60

#: The authored view: true size, and the name the baked state carries.
ZOOM = 1.0
GRAPH_NAME = "smp227-validated"

CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

#: Any `YYYYMMDD_HHMMSS` in a name, wherever it sits: `\u2026-20260928_113705-pptsafe`,
#: `\u2026_network-20261007_173315`, `\u2026_20261007_173315`.
STAMP_IN_NAME = re.compile(r"[-_](\d{8}_\d{6})")


def versioned_name(src: Path, stamp: str) -> tuple[Path, str]:
    """The versioned file name for a view: EVERY timestamp folded out of the stem, then exactly
    one appended as the suffix. The user's rule of 2026-10-07 \u2014 a versioned copy carries one
    stamp, not the source's native one plus this run's. Idempotent, so a re-run replaces the stamp
    instead of stacking `-\u2026-2026\u2026` names. Shared by `42`, `43` and `44`."""
    base = STAMP_IN_NAME.sub("", src.stem)
    base = re.sub(r"-{2,}", "-", base).strip("-_")
    return src.parent / f"{base}-{stamp}.html", base


def newest_view(dest_dir: Path, base: str) -> Path | None:
    """The live generation of a view family: the highest `<base>-<stamp>.html`, or the plain
    `<base>.html` if no generation exists yet. Timestamps sort lexicographically = chronologically."""
    gens = sorted(dest_dir.glob(f"{base}-2*.html"))
    if gens:
        return gens[-1]
    plain = dest_dir / f"{base}.html"
    return plain if plain.is_file() else None


def archive_prior_generations(dest_dir: Path, base: str) -> list[str]:
    """Keep only the newest: every existing generation of this family moves to archive/ (\u00a73)
    before the new one is filed, so the folder never holds two stamps of the same view.

    A generation's sidecar bytes move WITH it, in the same archive folder. `44` files
    `<view stem>-layout-bak.json` beside the live view, so when a family is re-drawn the old
    backup would otherwise sit next to the NEW view describing an arrangement nothing live
    holds any more \u2014 and `44` would then write a SECOND live backup for one family, the exact
    "two backup paths" defect its own AGENTS row warns about. Measured on 2026-10-08, when
    `46`'s family gained its upstream FAFB layer and retired `\u2026-20261008_200855.html`
    together with the backup of that generation."""
    moved = []
    views = sorted(list(dest_dir.glob(f"{base}-2*.html"))
                   + ([dest_dir / f"{base}.html"] if (dest_dir / f"{base}.html").is_file() else []))
    for old in views:
        group = [old, old.with_name(f"{old.stem}-layout-bak.json"),
                 old.with_name(f"{old.stem}-graph.json")]
        for target in be.archive_superseded_all(group):
            moved.append(str(target.relative_to(be.PROJECT)))
    return moved



def load_tier_library():
    """Import §2.20's shared renderer — the only sanctioned home of `apply_on_load`."""
    spec = importlib.util.spec_from_file_location("tier_ladders_render", TIER_LIBRARY)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def read_style_state(path: Path, groups: tuple | None = None) -> dict:
    """The exported view state, checked for the keys this figure claims from it.

    `groups` defaults to the dataset sides this figure family colours by (`GROUP_OF_KIND`'s values);
    `46` asks for `BANC` and `FAFB` from the SAME file, so a fourth view's hues are imported rather
    than typed — the state's `groupDefaults` carries #2ca02c/#ff7f0e/#1f77b4 @60, which are exactly
    `04.BRAIN_MESH_HEX`'s three dataset hues.
    """
    want_groups = tuple(sorted(groups or set(GROUP_OF_KIND.values())))
    doc = json.loads(path.read_text(encoding="utf-8"))
    state = doc.get("state") or {}
    if doc.get("version") != "2.0" or not state.get("groupDefaults"):
        raise SystemExit(f"[41] {path.name} is not a network-state v2 export with group "
                         "defaults — nothing to style from")
    hues = {}
    for label in want_groups:
        g = state["groupDefaults"].get(label)
        if not g or not g.get("color"):
            raise SystemExit(f"[41] the style file declares no group {label!r} "
                             f"(has {sorted(state['groupDefaults'])})")
        hues[label] = {"color": str(g["color"]), "opacity": float(g.get("opacity", 100)) / 100.0}
    geo = Counter((x.get("width"), x.get("height")) for x in state.get("nodeGeometry", [])
                  if x.get("width") and x.get("height"))
    if not geo:
        raise SystemExit("[41] the style file carries no node geometry")
    (width, height), n = geo.most_common(1)[0]
    bases = {(x.get("baseColor"), x.get("baseOpacity")) for x in state.get("edgeStyles", [])}
    if len(bases) != 1 or None in bases:
        raise SystemExit(f"[41] the style file's edge base is not uniform ({bases}) — a "
                         "per-edge colour would have to be authored, not inherited")
    edge_color, edge_opacity = bases.pop()
    rgb = re.findall(r"\d+", edge_color)
    if len(rgb) != 3:
        raise SystemExit(f"[41] edge base {edge_color!r} is not an rgb() triple")
    edge_rgba = f"rgba({','.join(rgb)},{edge_opacity})"
    gs = state.get("globalStyles") or {}
    if not {"nodeShape", "nodeSize", "edgeWidth", "fontSize", "arrowSize",
            "edgeWidthScale"} <= set(gs):
        raise SystemExit(f"[41] the style file's globalStyles lack keys: {sorted(gs)}")
    return {
        "hues": hues,
        "node": {"width": width, "height": height,
                 "share": f"{n}/{sum(geo.values())} nodes of the style file"},
        "edge": {"baseColor": edge_color, "baseOpacity": edge_opacity, "rgba": edge_rgba},
        "globalStyles": {k: gs[k] for k in ("nodeShape", "nodeSize", "edgeWidth", "fontSize",
                                            "edgeLabelFontSize", "arrowSize", "edgeWidthScale",
                                            "metric") if k in gs},
        "source": {"path": str(path.relative_to(be.PROJECT)), "sha256": sha256(path),
                   "timestamp": doc.get("timestamp"), "graph": state.get("graphName"),
                   "nodes": len(state.get("positions", []))},
    }


def payload_arrays(html: Path) -> tuple[list, list]:
    """(nodes, edges) of the embedded `const elements = {nodes: [...], edges: [...]}` payload."""
    text = html.read_text(encoding="utf-8", errors="replace")
    start = text.index("const elements = {")
    out = []
    for key in ("nodes:", "edges:"):
        j = text.index(key, start)
        k = text.index("[", j)
        depth = 0
        for x in range(k, len(text)):
            if text[x] == "[":
                depth += 1
            elif text[x] == "]":
                depth -= 1
                if depth == 0:
                    out.append(json.loads(text[k:x + 1]))
                    break
    return out[0], out[1]


def classify(node: str, mcns_types: set[str], body_ids: set[str], fafb_types: set[str]) -> str:
    if node in body_ids:
        return "mcns_neuron"
    if node in mcns_types:
        return "mcns_type"
    if node in fafb_types:
        return "fafb_type"
    raise SystemExit(f"[41] node {node!r} matches none of the three kinds the published "
                     "tables define, so its colour would be an unsupported claim")


def fafb_clock_types() -> set[str]:
    """§0's axiom, re-derived rather than trusted (AGENTS.md §0)."""
    df = pd.read_parquet(be.NEURON_INDEXES / "flywire_FAFB_v783/neuron_index.parquet",
                         columns=["cell_type", "type"])
    return set(df[df.cell_type == "circadian_clock"]["type"].astype(str))


def authored_positions(subject: str, settle: dict[str, str]) -> dict[str, dict]:
    """Three origin-centred bands: the type name, its neurons grouped by letter, the letters."""
    order = sorted(settle, key=lambda b: (settle[b], int(b)))
    by_letter: dict[str, list[str]] = {}
    for b in order:
        by_letter.setdefault(settle[b], []).append(b)
    pos: dict[str, dict] = {subject: {"x": 0, "y": -BAND_Y}}
    x = -GAP_X * (len(order) - 1) / 2
    for b in order:
        pos[b] = {"x": x, "y": 0}
        x += GAP_X
    for letter, members in by_letter.items():
        pos[letter] = {"x": sum(pos[m]["x"] for m in members) / len(members), "y": BAND_Y}
    return pos


def build_state(nodes: list[str], pos: dict, kinds: dict, style: dict, edges: int,
                zoom: float = 1.0, graph_name: str = "smp227-validated",
                groups: dict | None = None, edge_styles: list | None = None,
                edge_weight_labels: bool = False,
                edge_geometry: list | None = None) -> dict:
    """A network-state v2 in the style file's own shape, authored for THIS graph.

    `groups` maps NODE -> group name. Without it the group comes from `GROUP_OF_KIND[kind]`, which
    is the dataset-side vocabulary `41`/`42` draw on; a figure with more than the two dataset sides
    (`46` adds the fragments and non-clock outcome groups) passes its own map, so the state's
    `assignedGroups` and the renderer's declared groups come from one dict rather than two rules.

    `edge_weight_labels` turns the viewer's "Edge Weights" toggle on at load. `41`/`42`/`46`/`47`
    leave it off because every one of their weights is 1 and the number would be noise; `48`'s
    weights ARE the finding (a neuron count per edge), so the count is printed beside the ink that
    encodes it.

    `edge_geometry` is the same mechanism the user's hand-arranged mapping graph uses for NODE
    widths (`44`'s backup carries 50/55/75 px per-node overrides): a per-edge width authored as a
    cytoscape style BYPASS, which beats the stylesheet and so survives the viewer's own
    `updateEdgeWidths()`. `48` needs it because the renderer's "linear" scale is NOT proportional —
    it maps the data's own min and max onto `[0.2 x edgeWidth, edgeWidth]`, so the smallest weight
    in the figure always paints the floor whatever its value and the ink carries rank, not count.
    Left None for the four uniform figures, which emit no `edgeGeometry` key at all and keep their
    bytes.
    """
    group = {n: (groups[n] if groups else GROUP_OF_KIND[kinds[n]]) for n in nodes}
    state = {
        "version": 2,
        # The template's own init leaves the view at a measured zoom of 5 (its layouts run with
        # fit:false and the pre-layout fit collapses onto the model origin), so the zoom is
        # authored here rather than inherited: 1.0 keeps the graph at true size around the
        # origin-centred pan, which every canvas wider than the box below shows in full.
        "zoom": zoom,
        "positions": [{"id": n, "position": pos[n]} for n in nodes],
        "nodeGeometry": [{"id": n, "width": style["node"]["width"],
                          "height": style["node"]["height"]} for n in nodes],
        "colors": [{"id": n, "color": style["hues"][group[n]]["color"],
                    "opacity": style["hues"][group[n]]["opacity"]} for n in nodes],
        # `edge_styles` must be keyed by the RENDERED edge ids, not by the edge-list row order:
        # measured on 42's filed view, `edge_0` is `103556 -> s-CPDN3A` while CSV row 0 is
        # `CB4091 -> 18681`, so vispath reorders the edges it draws. A per-edge style authored by
        # row index would silently land on the wrong edges — uniform styles are why 41/42 never
        # noticed. `47` reads the payload and keys its two edge classes by endpoints instead.
        "edgeStyles": (edge_styles if edge_styles is not None else
                       [{"id": f"edge_{i}", "baseColor": style["edge"]["baseColor"],
                         "baseOpacity": style["edge"]["baseOpacity"]} for i in range(edges)]),
        "visibility": [{"id": n, "visible": True, "hidden": False} for n in nodes],
        "edgeVisibility": [{"id": f"edge_{i}", "visible": True, "hidden": False}
                           for i in range(edges)],
        "groupDefaults": {k: {"color": v["color"], "opacity": round(v["opacity"] * 100)}
                          for k, v in style["hues"].items()},
        "assignedGroups": group,
        "globalStyles": style["globalStyles"],
        "background": "#ffffff",
        "labelsVisible": True,
        "labelPosition": "center",
        "edgeWeightLabels": edge_weight_labels,
        "hemisphereMirrorEnabled": False,
        "graphName": graph_name,
    }
    if edge_geometry:
        state["edgeGeometry"] = edge_geometry
    return state


def browser_measure(html: Path) -> dict:
    """Drive the filed view in headless Chrome and read back what the viewer actually shows.

    The probe reports through the document title (base64 JSON) because `--dump-dom` and
    `--screenshot` cannot be asked of one launch; the screenshot pass is what proves the page
    paints, and its byte size is recorded beside the numbers.
    """
    probe = """
<script>
setTimeout(function(){
  try{
    const box = {x1: 1e9, y1: 1e9, x2: -1e9, y2: -1e9};
    cy.nodes().forEach(function(n){
      const p = n.position();
      const w = parseFloat(n.style('width')) / 2, h = parseFloat(n.style('height')) / 2;
      box.x1 = Math.min(box.x1, p.x - w); box.y1 = Math.min(box.y1, p.y - h);
      box.x2 = Math.max(box.x2, p.x + w); box.y2 = Math.max(box.y2, p.y + h);
    });
    const out = {nodes: cy.nodes().map(n=>({id:n.id(), x:n.position().x, y:n.position().y,
        bg:n.style('background-color'), op:n.style('background-opacity'),
        shape:n.style('shape'), w:n.style('width'), h:n.style('height'), hidden:n.hidden()})),
      edges: cy.edges().map(e=>({id:e.id(), source:e.data('source'), target:e.data('target'),
        color:e.style('line-color'),
        op:e.style('line-opacity'), width:e.style('width')})),
      view: {zoom:cy.zoom(), pan:cy.pan(), w:cy.width(), h:cy.height()},
      box: box,
      rbox: (function(){var r={x1:1e9,y1:1e9,x2:-1e9,y2:-1e9};
        cy.nodes().forEach(function(n){
          const q=n.renderedPosition?n.renderedPosition():n.position();
          const w=parseFloat(n.style('width'))*cy.zoom()/2, h=parseFloat(n.style('height'))*cy.zoom()/2;
          r.x1=Math.min(r.x1,q.x-w); r.y1=Math.min(r.y1,q.y-h);
          r.x2=Math.max(r.x2,q.x+w); r.y2=Math.max(r.y2,q.y+h);});
        return r;})(),
      fitted: !!window.__VIEW_FIT__};
    document.title = 'PROBE:' + btoa(unescape(encodeURIComponent(JSON.stringify(out))));
  }catch(e){document.title='PROBEERR:'+e.message}
}, 4000);
</script>
</body>"""
    with tempfile.TemporaryDirectory() as td:
        probed = Path(td) / "probed.html"
        probed.write_text(html.read_text(encoding="utf-8", errors="replace")
                          .replace("</body>", probe, 1), encoding="utf-8")
        shot = Path(td) / "shot.png"
        subprocess.run([str(CHROME), "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        "--window-size=1600,1000", "--virtual-time-budget=9000",
                        f"--screenshot={shot}", str(probed)], check=False, capture_output=True)
        run = subprocess.run([str(CHROME), "--headless=new", "--disable-gpu",
                              "--window-size=1600,1000", "--virtual-time-budget=9000",
                              "--dump-dom", str(probed)],
                             check=False, capture_output=True, text=True)
        size = shot.stat().st_size if shot.is_file() else 0
    m = re.search(r"<title>PROBE:?([^<]*)</title>", run.stdout)
    if not m:
        raise SystemExit("[41] the browser probe returned no title — the page never reached the "
                         "probe (did Chrome load the file?)")
    raw = m.group(1).strip()
    if raw.startswith("ERR") or not raw:
        raise SystemExit(f"[41] browser probe failed: {raw[:200]}")
    data = json.loads(base64.b64decode(raw).decode("utf-8"))
    data["screenshot_bytes"] = size
    return data


def measure_label_px(labels: list, font_size: float, tag: str = "[41]",
                     all_widths: bool = False):
    """The widest painted label, measured in Chrome with the canvas font the viewer uses.

    Cytoscape draws a node label centred on the node in the page's own font at `fontSize`, so
    `measureText` in the same engine is a measurement of the figure rather than an estimate of it.
    This exists because a node-box check cannot see text: `46`'s first render copied `42`'s 70 px
    gap and laid 18-digit bodyIds on top of each other while every box-level gate passed.

    `all_widths=True` returns the whole `{label: px}` map instead of the `(widest, text)` pair, for a
    figure whose nodes are NOT on one uniform pitch — `49`'s merged row spaces its letters at each
    group's mean x, so the question is not "is the gap wide enough for the widest label" but "do
    these two particular labels touch". Default False, so `46`/`47`/`48` keep their bytes and their
    call sites unchanged.
    """
    page = ("<!doctype html><meta charset=utf-8><title>t</title><body><script>"
            "const c=document.createElement('canvas').getContext('2d');"
            f"c.font='{font_size}px sans-serif';"
            f"const L={json.dumps(labels)};"
            "const w=L.map(s=>c.measureText(s).width); const i=w.indexOf(Math.max(...w));"
            "document.title='W:'+w[i].toFixed(1)+':'+encodeURIComponent(L[i])"
            "+'|ALL:'+encodeURIComponent(JSON.stringify(L.map((s,j)=>[s,+w[j].toFixed(1)])))"
            "</script></body>")
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "measure.html"
        f.write_text(page, encoding="utf-8")
        run = subprocess.run([str(CHROME), "--headless=new", "--disable-gpu",
                              "--window-size=400,200", "--virtual-time-budget=4000",
                              "--dump-dom", str(f)], check=False, capture_output=True, text=True)
    # `[^<|]`, not `[^<]`: the ALL map is appended to the same title, and a greedy match would hand
    # the widest-label TEXT back as "LNd_CRY%2B_ITP%2B|ALL:%5B%22..." to every existing caller.
    m = re.search(r"<title>W:([0-9.]+):([^<|]*)", run.stdout)
    if not m:
        raise SystemExit(f"{tag} the label-width probe returned nothing — Chrome did not run the "
                         "measurement page, so the gap cannot be gated")
    from urllib.parse import unquote
    if not all_widths:
        return float(m.group(1)), unquote(m.group(2))
    a = re.search(r"\|ALL:([^<]*)</title>", run.stdout)
    if not a:
        raise SystemExit(f"{tag} the label-width probe returned no ALL map — the per-label widths "
                         "cannot be gated")
    return {str(k): float(v) for k, v in json.loads(unquote(a.group(1)))}


def render_network(frame: pd.DataFrame, declared: list[dict], style: dict, work: Path,
                   tag: str = "[41]", weight_unit: str = "edge(s)") -> Path:
    """The Net-Viz tab's own producer, headless: `VisualizePath.visualize_network()`.

    Shared with `42` (the expanded CB4091/SMP217 view) so both figures are drawn by one call with
    one set of style parameters — a second copy of this block is how two views drift apart.

    `weight_unit` is the word vispath prints after a weight in the hover ("Weight: 14 edge(s)").
    `41`/`42`/`46`/`47` carry weight 1 on every edge, so the word is a formality; `48`'s weights ARE
    neuron counts, so the unit has to say so rather than call a 14-neuron edge "14 edges".
    """
    be.use_drocat()
    vispath_src = str(be.VISPATH)
    if vispath_src not in sys.path:
        sys.path.insert(0, vispath_src)
    from vispath_pkg.vispath import VisualizePath  # noqa: E402

    work.parent.mkdir(parents=True, exist_ok=True)
    if work.is_dir():
        raise SystemExit(f"{tag} {work} already exists - pass a fresh --stamp (S3: an export is "
                         "written once, then never edited in place)")
    vp = VisualizePath(
        path_file=frame,
        output_folder=str(work),
        link_color=style["edge"]["rgba"],
        network_layout="hierarchical",
        node_shape="round-square",
        node_groups=declared,
        merge_reciprocal_edges=False,
        edge_weight_label=weight_unit,
        showfig=False,
        verbose=False,
    )
    return Path(vp.visualize_network())


def gate_payload(drawn: Path, nodes, n_edges: int, want: dict, style: dict,
                 tag: str = "[41]") -> dict:
    """Gate 6: the rendered payload, not the intent, is what gets certified."""
    gnodes, gedges = payload_arrays(drawn)
    got = {d["data"]["id"]: d["data"] for d in gnodes}
    if set(got) != set(nodes) or len(gedges) != n_edges:
        raise SystemExit(f"{tag} the renderer moved the graph: {len(got)} nodes / {len(gedges)} "
                         f"edges against the list's {len(nodes)}/{n_edges}")
    bad = {n: (d.get("group"), d.get("color")) for n, d in got.items()
           if str(d.get("color", "")).lower() != want[n]}
    if bad:
        raise SystemExit(f"{tag} node colour is not the style file's hue: {bad}")
    shapes = {str(d.get("shape")) for d in got.values()}
    if len(shapes) != 1 or shapes == {"None"}:
        raise SystemExit(f"{tag} the round-square geometry did not reach the payload: {shapes}")
    edge_hex = "#%02x%02x%02x" % tuple(int(c) for c in
                                       re.findall(r"\d+", style["edge"]["baseColor"]))
    if {str(d["data"].get("color", "")).lower() for d in gedges} != {edge_hex}:
        raise SystemExit(f"{tag} edge base is not the style file's "
                         f"{style['edge']['baseColor']} ({edge_hex}): "
                         f"{sorted({d['data'].get('color') for d in gedges})}")
    text = drawn.read_text(encoding="utf-8", errors="replace")
    external = (re.findall(r"<script[^>]+src=[\"']https?://", text)
                + re.findall(r"<link[^>]+href=[\"']https?://", text))
    if external:
        raise SystemExit(f"{tag} {len(external)} external library reference(s): the view would "
                         "not render offline, which is the cited figure's whole property")
    return got


#: Framing the viewer waits for: the current Net-Viz template never auto-fits, and its init
#: leaves a pan that centres the MODEL ORIGIN, not the authored box — measured on 42's 31-node
#: view: pan (50.5, 325.8) with a box spanning model x -707.5..707.5, so the figure opened
#: clipped at the left edge while every size-based check still passed. The fit runs only once the
#: baked state has landed (positions matching to 0.5 px), so it frames the arrangement rather
#: than the pre-layout origin, and it is the same action the viewer's own Fit button performs.
FIT_ON_LOAD = (
    "<script>(function(){var n=0;var t=setInterval(function(){n++;"
    "if(typeof cy==='undefined'||!window.__SAVED_LAYOUT__){if(n>200){clearInterval(t);}return;}"
    "var ps=window.__SAVED_LAYOUT__.positions||[];"
    "if(cy.nodes().length!==ps.length){if(n>200){clearInterval(t);}return;}"
    "for(var i=0;i<ps.length;i++){var nd=cy.getElementById(ps[i].id);"
    "if(!nd.length||Math.abs(nd.position().x-ps[i].position.x)>0.5"
    "||Math.abs(nd.position().y-ps[i].position.y)>0.5){if(n>200){clearInterval(t);}return;}}"
    "clearInterval(t);try{cy.resize();cy.fit(cy.elements(),__MARGIN__);"
    "window.__VIEW_FIT__=true;}catch(e){}"
    "},100);})();</script>"
)


def bake_view_state(drawn: Path, nodes, pos: dict, kinds: dict, style: dict, n_edges: int,
                    zoom: float, graph_name: str, tag: str = "[41]",
                    groups: dict | None = None, edge_styles: list | None = None,
                    edge_weight_labels: bool = False,
                    edge_geometry: list | None = None) -> None:
    """Author the arrangement, the style and the framing into the rendered file."""
    lib = load_tier_library()
    state = build_state(nodes, pos, kinds, style, n_edges, zoom=zoom, graph_name=graph_name,
                        groups=groups, edge_styles=edge_styles,
                        edge_weight_labels=edge_weight_labels, edge_geometry=edge_geometry)
    html = lib.apply_on_load(drawn.read_text(encoding="utf-8"), state)
    drawn.write_text(html.replace("</body>", FIT_ON_LOAD.replace("__MARGIN__", str(MARGIN_PX))
                                  + "</body>", 1),
                     encoding="utf-8")
    text = drawn.read_text(encoding="utf-8")
    if "__SAVED_LAYOUT__" not in text or "__VIEW_FIT__" not in text:
        raise SystemExit(f"{tag} the state or the fit did not land in the file")


def measured_fits(m: dict) -> bool:
    """Every node's rendered box inside the canvas — the check the size arithmetic cannot do."""
    r, v = m["rbox"], m["view"]
    return (r["x1"] >= -1 and r["y1"] >= -1 and r["x2"] <= v["w"] + 1
            and r["y2"] <= v["h"] + 1)


def gate_view(out_html: Path, baked: dict, want: dict, hues: dict, tag: str = "[41]") -> dict:
    """Gate 7: what the viewer SHOWS, measured in headless Chrome over the filed bytes."""
    m = browser_measure(out_html)
    drift = {n["id"]: (round(n["x"], 2), round(n["y"], 2), baked[n["id"]]["x"],
                       baked[n["id"]]["y"])
             for n in m["nodes"]
             if abs(n["x"] - baked[n["id"]]["x"]) > 0.5
             or abs(n["y"] - baked[n["id"]]["y"]) > 0.5}
    if drift:
        raise SystemExit(f"{tag} the view is not at the authored positions "
                         f"(measured, authored): {drift}")
    off = [n["id"] for n in m["nodes"] if n["hidden"]]
    if off:
        raise SystemExit(f"{tag} the view hides nodes: {off}")
    v, box = m["view"], m["box"]
    wide = (box["x2"] - box["x1"]) * v["zoom"] + 2 * MARGIN_PX
    high = (box["y2"] - box["y1"]) * v["zoom"] + 2 * MARGIN_PX
    if wide > v["w"] + 1 or high > v["h"] + 1:  # 1 px: the solve is exact
        raise SystemExit(f"{tag} the graph does not sit inside the canvas at open: box {box} "
                         f"at zoom {v['zoom']} needs {wide:.0f}x{high:.0f} px in a "
                         f"{v['w']}x{v['h']} canvas - 'press Fit' is not a deliverable")
    if not measured_fits(m):
        raise SystemExit(f"{tag} the figure opens clipped: rendered box "
                         f"{m['rbox']} is not inside a {v['w']}x{v['h']} canvas (fit ran: "
                         f"{m.get('fitted')}) — a size check alone cannot see this")
    want_rgb = {n: "rgb(%d,%d,%d)" % tuple(int(want[n][i:i + 2], 16)
                                           for i in (1, 3, 5)) for n in baked}
    mis = {n["id"]: (n["bg"], want_rgb[n["id"]]) for n in m["nodes"]
           if "".join(str(n["bg"]).split()) != want_rgb[n["id"]]}
    if mis:
        raise SystemExit(f"{tag} the viewer paints these nodes away from the style file's "
                         f"hue: {mis}")
    alpha = {round(float(n["op"]), 2) for n in m["nodes"]}
    if alpha != {v["opacity"] for v in hues.values()}:
        raise SystemExit(f"{tag} node alpha {alpha} is not the style file's per-group opacity")
    if any("round" not in str(n["shape"]) for n in m["nodes"]):
        raise SystemExit(f"{tag} shapes are not the round-square family: "
                         f"{sorted({n['shape'] for n in m['nodes']})}")
    print(f"{tag} browser: {len(m['nodes'])} nodes at the authored positions, "
          f"zoom {v['zoom']:.2f}, canvas {v['w']}x{v['h']}, "
          f"rendered box "
          f"{m['rbox']['x1']:.0f}..{m['rbox']['x2']:.0f} x {m['rbox']['y1']:.0f}..{m['rbox']['y2']:.0f}, "
          f"fit {'ran' if m.get('fitted') else 'DID NOT RUN'}, "
          f"shapes {sorted({n['shape'] for n in m['nodes']})}, "
          f"fills {sorted({(n['bg'], n['op']) for n in m['nodes']})}, "
          f"sizes {sorted({(n['w'], n['h']) for n in m['nodes']})}, "
          f"edges {sorted({(e['color'], e['op']) for e in m['edges']})}, "
          f"page {m['screenshot_bytes'] / 1e3:.0f} kB painted")
    return m


def read_rows(edgelist: Path) -> dict:
    """The gated `SMP227` reading — the curated list, `26`'s published table and §0, in one place.

    `main()` calls this, and so does `45`'s `smp227` deck block: the network and the deck pages are
    then ONE derivation rather than two readings that can drift (the relationship `47` documents for
    its own double-claim figure). Every refusal below is a gate, not a print: a list that names a
    neuron the table does not settle, or wires it to another letter, stops the run.
    """
    edgelist = Path(edgelist)
    table = pd.read_csv(VALIDATED, dtype=str).fillna("")
    edges = pd.read_csv(edgelist, dtype=str)
    if list(edges.columns[:3]) != ["source", "target", "weight"]:
        raise SystemExit(f"[41] {edgelist.name} must start source,target,weight — got "
                         f"{list(edges.columns)}")
    nodes = sorted(set(edges.source) | set(edges.target))
    body_ids = set(table.bodyId)
    fafb_types = fafb_clock_types()

    kinds = {n: classify(n, set(table.type), body_ids, fafb_types) for n in nodes}
    type_names = [n for n, k in kinds.items() if k == "mcns_type"]
    if len(type_names) != 1:
        raise SystemExit(f"[41] the list names {len(type_names)} male-CNS type nodes; it must "
                         "be ONE type's split")
    subject = type_names[0]
    rows = table[table.type == subject].set_index("bodyId")
    listed = {n for n, k in kinds.items() if k == "mcns_neuron"}
    if listed != set(rows.index):
        raise SystemExit(f"[41] {subject}: the list has neurons "
                         f"{sorted(listed - set(rows.index))} the published table does not, and "
                         f"omits {sorted(set(rows.index) - listed)}")

    settle = {r.source: r.target for r in edges.itertuples() if r.source in listed}
    wrong = {b: (t, rows.loc[b, "settled_type"]) for b, t in settle.items()
             if t != rows.loc[b, "settled_type"]}
    if wrong:
        raise SystemExit(f"[41] {subject}: a neuron is wired to {wrong} while "
                         "MCNS_validated_245.csv settles it elsewhere (list, table)")
    if set(settle) != listed:
        raise SystemExit(f"[41] {subject}: neurons with no settled-type edge: "
                         f"{sorted(listed - set(settle))}")
    fan = {r.target for r in edges.itertuples() if r.source == subject}
    if fan != listed:
        raise SystemExit(f"[41] {subject} points at {sorted(fan)} but the list holds "
                         f"{sorted(listed)}")
    weights = {int(w) for w in pd.to_numeric(edges.weight)}
    if weights != {1}:
        raise SystemExit(f"[41] weights {sorted(weights)}: this figure's link width is only "
                         "schematic while every weight is 1 (the 09 caveat)")
    # Every letter the list settles on is a §0 type, re-derived rather than trusted from the table.
    letters = set(settle.values())
    if not letters <= fafb_types:
        raise SystemExit(f"[41] {subject}: {sorted(letters - fafb_types)} is not a §0 clock type in "
                         "the current flywire_FAFB_v783 index")
    return {"subject": subject, "edges": edges, "nodes": nodes, "kinds": kinds,
            "settle": settle, "rows": rows, "listed": listed, "weights": weights,
            "letters": sorted(letters),
            "settled_census": {str(k): int(v) for k, v in rows.settled_type.value_counts().items()},
            "edgelist": edgelist, "table_sha256": sha256(VALIDATED),
            "edgelist_sha256": sha256(edgelist)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--edgelist", default=str(DEFAULT_EDGELIST))
    ap.add_argument("--stamp", default=datetime.now().strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--dest-dir", default=str(DEST_DIR))
    ap.add_argument("--skip-move", action="store_true",
                    help="the edge list is already filed at the destination; render from it")
    ap.add_argument("--no-browser-gate", action="store_true",
                    help="skip gate 7 (headless Chrome); records the view as unmeasured")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    stamp = args.stamp
    dest_dir = Path(args.dest_dir)
    src_el = Path(args.edgelist).expanduser()
    filed_el = dest_dir / CSV_NAME
    el_path = filed_el if args.skip_move or (filed_el.is_file() and not src_el.is_file()) else src_el
    if not el_path.is_file():
        raise SystemExit(f"[41] no edge list at {el_path}")
    if not CHROME.is_file() and not args.no_browser_gate:
        raise SystemExit(f"[41] no browser at {CHROME} for gate 7 — pass --no-browser-gate")

    style = read_style_state(STYLE_STATE)
    hues = style["hues"]

    # The gated reading lives in read_rows(), which 45's deck block calls too — the network and the
    # deck pages are one derivation, so a re-derivation cannot quietly move a neuron's letter.
    got_rows = read_rows(el_path)
    subject, edges, nodes, kinds = (got_rows["subject"], got_rows["edges"], got_rows["nodes"],
                                    got_rows["kinds"])
    settle, rows = got_rows["settle"], got_rows["rows"]

    pos = authored_positions(subject, settle)
    if set(pos) != set(nodes):
        raise SystemExit(f"[41] the authored layout covers {sorted(set(pos) ^ set(nodes))} — "
                         "every node must have a band position")
    baked = pos

    frame = edges.copy()
    frame["weight"] = pd.to_numeric(frame["weight"]).astype(float)
    frame["source_group"] = frame.source.map(lambda n: GROUP_OF_KIND[kinds[n]])
    frame["target_group"] = frame.target.map(lambda n: GROUP_OF_KIND[kinds[n]])
    declared = [{"name": g, "label": g, "color": hues[g]["color"]}
                for g in sorted({GROUP_OF_KIND[k] for k in kinds.values()})]
    settled = got_rows["settled_census"]
    print(f"[41] {subject}: {len(nodes)} nodes / {len(edges)} edges, weight all 1; settled split "
          f"{settled}")
    print(f"[41] style from {STYLE_STATE.name}: groups "
          f"{ {g: h['color'] + '@' + str(h['opacity']) for g, h in hues.items()} }, "
          f"node {style['node']['width']}x{style['node']['height']} "
          f"(the file's modal geometry, {style['node']['share']}), "
          f"edge {style['edge']['baseColor']}@{style['edge']['baseOpacity']}, "
          f"global {style['globalStyles']}")

    work = WORK_ROOT / f"plot-network_smp227-validated-{subject.lower()}_{stamp}"
    out_html, view_base = versioned_name(dest_dir / HTML_NAME, stamp)
    record = be.new_record(f"{be.PRODUCER}-smp227-validated-network")

    if args.dry_run:
        print(f"[41] would render with VisualizePath -> {work}/{work.name}_network.html")
        print(f"[41] would bake the state through tier_ladders_render.apply_on_load "
              f"({len(nodes)} positions, {len(edges)} edge styles)")
        print(f"[41] would file the view -> {out_html}")
        if not args.skip_move and el_path == src_el:
            print(f"[41] would MOVE {src_el} -> {filed_el}")
        print(f"[41] record -> {record.relative_to(be.PROJECT)}")
        return 0

    want = {n: hues[GROUP_OF_KIND[kinds[n]]]["color"].lower() for n in nodes}
    drawn = render_network(frame, declared, style, work)
    got = gate_payload(drawn, nodes, len(edges), want, style)
    bake_view_state(drawn, nodes, pos, kinds, style, len(edges), ZOOM, GRAPH_NAME)

    # the move, byte-verified, only once every gate above has passed
    moved = None
    if el_path == src_el and not args.skip_move:
        before = sha256(src_el)
        if filed_el.exists():
            if filed_el.read_bytes() != src_el.read_bytes():
                raise SystemExit(f"[41] {filed_el} already holds DIFFERENT bytes — §3 forbids "
                                 "overwriting a filed file; pick a fresh name")
        else:
            filed_el.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src_el), str(filed_el))
            if sha256(filed_el) != before:
                raise SystemExit("[41] the moved copy does not hash to the source")
            moved = {"from": str(src_el), "to": str(filed_el.relative_to(be.PROJECT)),
                     "sha256": before}
            el_path = filed_el  # the source path no longer exists
    else:
        print(f"[41] edge list already filed at {filed_el.relative_to(be.PROJECT)}; not moving")

    # Keep only the newest: any earlier generation of this family (plain-named or
    # stamped) moves to archive/ before the new view is filed.
    superseded = archive_prior_generations(dest_dir, view_base)
    shutil.copy2(drawn, out_html)
    if sha256(drawn) != sha256(out_html):
        raise SystemExit("[41] the filed view does not match what the renderer drew")

    # gate 7: what the viewer SHOWS, measured in a browser over the filed bytes
    measured = gate_view(out_html, baked, want, hues) if not args.no_browser_gate else None

    manifest = {
        "script": "analysis/41_smp227_validated_network.py",
        "stamp": stamp,
        "subject_type": subject,
        "backend": {
            "module": "vispath_pkg.vispath.VisualizePath (DROCAT's UI > Visualization > Net-Viz)",
            "entry": "visualize_network() -> create_network() -> _plot_cytoscape_network()",
            "state_baker": "data/clock_native_and_mapper/tier_ladders_render.py :: apply_on_load",
            "drocat_root": str(be.DROCAT),
            "constructor_params": {
                "path_file": "edge-list DataFrame (source,target,weight,source_group,target_group)",
                "network_layout": "hierarchical", "node_shape": "round-square",
                "merge_reciprocal_edges": False, "showfig": False,
                "edge_weight_label": "edge(s)", "link_color": style["edge"]["baseColor"] + "@0.6",
                "node_groups": declared,
            },
        },
        "style_source": style["source"],
        "style_imported": {
            "group_hues": hues,
            "node_geometry": style["node"],
            "edge_base": style["edge"],
            "global_styles": style["globalStyles"],
            "not_imported": "the state file's 26 hand-set orange borders and its "
                            "spacingX/spacingY/rotation, which describe the 103-node arrangement",
            "generation_reference": {
                "file": str(GENERATION_REF.relative_to(be.PROJECT)),
                "why": "the figure family's file shape and its offline property; its init ends "
                       "with cy.fit(null,50) while the current template replaced that with "
                       "'no auto-fit on load', which is why a state is baked here",
            },
        },
        "authored_layout": {
            "rule": "three origin-centred bands: the male-CNS type name, its neurons grouped by "
                    "settled letter, the two FAFB letters under their members",
            "gap_x_px": GAP_X, "band_y_px": BAND_Y,
            "positions": baked,
        },
        "inputs": {
            "edgelist": {"path": str(el_path), "sha256": sha256(el_path), "moved": moved},
            "published_table": {"path": str(VALIDATED.relative_to(be.PROJECT)),
                                "sha256": sha256(VALIDATED), "rows_for_subject": len(rows),
                                "settled_split": settled},
            "fafb_axiom": {"source": "flywire_FAFB_v783 cell_type=='circadian_clock'",
                           "types_named_by_the_list": got_rows["letters"],
                           "re_derived_and_gated_in": "read_rows()"},
        },
        "graph": {"nodes": len(nodes), "edges": len(edges),
                  "weight_values": sorted(got_rows["weights"]),
                  "node_kinds": kinds, "groups": {n: GROUP_OF_KIND[kinds[n]] for n in nodes},
                  "rendered_payload": {
                      n: {"group": d.get("group"), "role": d.get("role"), "color": d.get("color"),
                          "shape": d.get("shape")}
                      for n, d in sorted(got.items())}},
        "browser_gate": ({"ran": True, "zoom": measured["view"]["zoom"],
                          "canvas": [measured["view"]["w"], measured["view"]["h"]],
                          "graph_box_model_px": measured["box"],
                          "graph_box_rendered_px": measured["rbox"],
                          "fit_ran": measured["fitted"],
                          "fills": sorted({(n["bg"], n["op"]) for n in measured["nodes"]}),
                          "shapes": sorted({n["shape"] for n in measured["nodes"]}),
                          "sizes": sorted({(n["w"], n["h"]) for n in measured["nodes"]}),
                          "edge_styles": sorted({(e["color"], e["op"])
                                                 for e in measured["edges"]}),
                          "painted_png_bytes": measured["screenshot_bytes"],
                          "max_position_drift_px": 0.5,
                          "margin_px": MARGIN_PX}
                         if measured else {"ran": False}),
        "outputs": {
            "view": {"path": str(out_html.relative_to(be.PROJECT)),
                     "bytes": out_html.stat().st_size, "sha256": sha256(out_html),
                     "working_render": str(drawn.relative_to(be.PROJECT))},
            "edge_list": {"path": str(filed_el.relative_to(be.PROJECT)),
                          "sha256": sha256(filed_el)},
        },
        "superseded": superseded,
        "caveats": [
            "every weight is 1, so link width is schematic and no flow quantity may be read off",
            "the list restates MCNS_validated_245.csv; it adds no evidence, and gate 2 refuses "
            "if it ever disagrees",
            "colour is dataset side, as in the style file: the type name and its six neurons "
            "share the male-CNS hue and are told apart by label and band, not by colour",
            "the roles (1 source / 6 intermediate / 2 target) come from graph degree and show in "
            "the hover only",
        ],
    }
    (record / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                              encoding="utf-8")
    be.write_provenance(record)
    prov = json.loads((record / "provenance.json").read_text())
    print(f"[41] view -> {out_html.relative_to(be.PROJECT)} "
          f"({out_html.stat().st_size/1e6:.2f} MB, offline, sha256 {sha256(out_html)[:12]})")
    if moved:
        print(f"[41] moved {CSV_NAME} -> {moved['to']} (sha256 {moved['sha256'][:12]})")
    print(f"[41] work -> {work.relative_to(be.PROJECT)} (git-ignored)")
    print(f"[41] record -> {record.relative_to(be.PROJECT)}  "
          f"drocat {prov['drocat_sha'][:7]} dirty={prov['drocat_dirty']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
