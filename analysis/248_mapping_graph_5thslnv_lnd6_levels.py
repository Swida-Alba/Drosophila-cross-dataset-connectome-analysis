#!/usr/bin/env python
"""248 — the 5thsLNv_LNd6 mapping levels as ONE mapping-graph-styled flow network.

Question
    The user asked for a "mapping level file" of the MCNS type **5thsLNv_LNd6**, drawn as
    **FAFB type -> MCNS type -> MCNS bodyId flow**, following the styling of the mapping graph
    HTML. The validated network of the 5thsLNv_LNd6 lane holds the membership but draws it in
    evidence direction (bodyId -> claimed FAFB type, plus HEADER legend nodes); the mapping graph
    holds the type-level edges in mapping direction but no bodyIds. `248` composes the two into
    one three-level figure: the two settled FAFB types on the left, the MCNS type in the centre,
    its four validated R-side bodyIds on the right.

What is inherited from where (nothing re-derived)
    NODE DATA — verbatim from the validated network
    `data/clock_validated_expanded/MCNS_validated_5thsLNv_LNd6_SMP227_network-<stamp>.html`
    (the family's newest generation): the `5thsLNv_LNd6` type node, its four bodyIds
    (`11901`, `12254`, `13531`, `14633`) and their claimed FAFB types (`5th-LNv`: 12254 + 13531,
    `LNd_CRY+_ITP+`: 11901 + 14633), element data key for key.
    MEMBERSHIP EDGES — verbatim from the same file (`5thsLNv_LNd6 -> bodyId`, weight 1, each
    carrying its `assigned side` custom label), ids re-keyed `edge_2`..`edge_5` in this figure's
    fixed order.
    TYPE-LEVEL EDGES — from the mapping graph family's newest generation
    (`figures/type_mapper-mapping_graph-<stamp>.html`, via `43`'s FAMILIES entry): its
    FAFB-type -> `5thsLNv_LNd6` edges, weight 2 (the two neurons each route carries) with the
    `maps via` tooltip tracing the route through the FAFB intermediate labels, composite ids
    substituted down to this figure's short names, re-keyed `edge_0`/`edge_1`.
    PAGE STYLING — the mapping-graph state (`43`'s FAMILIES state file) copied wholesale:
    slate `rgb(100,116,139)` @ 0.6 edges, font 8 / node 30 / edge width 3 / arrow 4 / log_e
    scale / round-square, group defaults. The per-element lists are AUTHORED for this figure's
    7 nodes / 6 edges: positions laid out left-to-right along the flow (FAFB types x -330, the
    MCNS type at the origin, bodyIds x 330 with each bodyId beside its type's band), fills at
    the mapping graph's dataset hues @ 0.6 (FAFB `rgb(255,127,14)`, MCNS `rgb(31,119,180)`),
    types 50 x 20, bodyIds 45 x 20. `zoom`/`pan`/`timestamp` stripped; the baked fit frames the
    figure on open. The validated network's HEADER legend nodes are not carried — the layout
    itself states the levels, which is the mapping-graph styling the user asked to follow.

Inputs / outputs
    sources  data/clock_validated_expanded/MCNS_validated_5thsLNv_LNd6_SMP227_network-<stamp>.html
             figures/type_mapper-mapping_graph-<stamp>.html (newest of each family)
             figures/type_mapper-mapping_graph-20261003_230026-layout-bak.json (43.FAMILIES)
    output   figures/type_mapper-mapping_graph_5thsLNv_LNd6-<stamp>.html (new family)
    working  data/raw/network_scenes/plot-network_mapping-graph-5thsLNv_LNd6_<stamp>/ (ignored)
    record   records/<date>_type_mapper-mapping-graph-5thslnv-lnd6/

Backend — shared, never copied
    `analysis/41_smp227_validated_network.py` for `render_network` / `payload_arrays` /
    `read_style_state` / `load_tier_library` / `FIT_ON_LOAD` / `browser_measure` /
    `measured_fits`; `analysis/43_rerender_network_views.py` for its FAMILIES entry,
    `read_state` and `array_span`.

Gates
    1. the validated network contains exactly one `5thsLNv_LNd6` node with exactly four
       membership edges, and each of those bodyIds claims exactly one FAFB type, the pair
       {5th-LNv, LNd_CRY+_ITP+} — a different shape is refused;
    2. the mapping graph contains exactly one type-level edge per FAFB type into
       `5thsLNv_LNd6`;
    3. the re-render drew the same 7-node / 6-edge graph (id set + `(source,target,weight)`
       multiset), then the composed arrays are written verbatim and re-parsed to prove it;
    4. the baked state's ids are exactly the figure's, 0 external references;
    5. headless Chrome over the filed copy: every node at its authored position (<=0.5 px), the
       fills/alpha the state names, edges at the slate base, rendered box inside the canvas.

Usage
    python analysis/248_mapping_graph_5thslnv_lnd6_levels.py [--stamp NAME] [--no-browser-gate] [--dry-run]
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402


def load_43():
    path = be.ANALYSIS / "43_rerender_network_views.py"
    spec = importlib.util.spec_from_file_location("rerender_network_views", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


A43 = load_43()
A41 = A43.A41

#: The MCNS type this figure maps, and the validated network family that owns its membership.
CENTER = "5thsLNv_LNd6"
VALIDATED_BASE = "MCNS_validated_5thsLNv_LNd6_SMP227_network"
VALIDATED_DIR = be.PROJECT / "data/clock_validated_expanded"

#: The authored left-to-right flow: FAFB types | the MCNS type | its bodyIds, each bodyId on
#: its type's band (the 5th-LNv pair above the LNd pair).
POS_X = {"fafb": -330.0, "center": 0.0, "bodyId": 330.0}
BODY_BAND = {"5th-LNv": (-135.0, -45.0), "LNd_CRY+_ITP+": (45.0, 135.0)}

#: The mapping graph's visible dataset hues @ 0.6 and slate edge base (the state's own forms).
FILL = {"FAFB": "rgb(255,127,14)", "MCNS": "rgb(31,119,180)", "BANC": "rgb(44,160,44)"}
EDGE_BASE = {"baseColor": "rgb(100,116,139)", "baseOpacity": 0.6}
TYPE_GEOMETRY = {"width": 50, "height": 20}
BODY_GEOMETRY = {"width": 45, "height": 20}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--with-banc", action="store_true",
                    help="also draw each FAFB type's BANC claim (type-level node + edge, from "
                         "the mapping graph)")
    ap.add_argument("--stamp", default=datetime.now().strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--no-browser-gate", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    val_src = A41.newest_view(VALIDATED_DIR, VALIDATED_BASE)
    if val_src is None:
        raise SystemExit(f"[248] no live view of {VALIDATED_BASE!r} in {VALIDATED_DIR}")
    fam = next(f for f in A43.FAMILIES if f["base"] == "type_mapper-mapping_graph")
    map_src = A41.newest_view(fam["dir"], fam["base"])
    if map_src is None:
        raise SystemExit(f"[248] family type_mapper-mapping_graph has no live view")
    if not A41.CHROME.is_file() and not args.no_browser_gate:
        raise SystemExit(f"[248] no browser at {A41.CHROME} — pass --no-browser-gate")

    val_nodes, val_edges = A41.payload_arrays(val_src)
    by_id = {d["data"]["id"]: d["data"] for d in val_nodes}
    centers = [d["data"] for d in val_nodes if d["data"].get("label") == CENTER]
    if len(centers) != 1:
        raise SystemExit(f"[248] expected exactly one {CENTER} node in the validated network, "
                         f"found {len(centers)}")
    center = centers[0]["id"]

    members = [e["data"] for e in val_edges if e["data"]["source"] == center]
    if len(members) != 4 or len({m["target"] for m in members}) != 4:
        raise SystemExit(f"[248] expected 4 membership edges out of {CENTER}, got "
                         f"{[m['id'] for m in members]}")
    member_ids = sorted(m["target"] for m in members)
    claims = {}
    for mid in member_ids:
        out = [e["data"] for e in val_edges
               if e["data"]["source"] == mid and by_id.get(e["data"]["target"], {}).get("node_type") == "FAFB"]
        if len(out) != 1:
            raise SystemExit(f"[248] bodyId {mid} does not claim exactly one FAFB type "
                             f"({[o['id'] for o in out]})")
        claims[mid] = out[0]["target"]
    types = sorted(set(claims.values()))
    if types != ["5th-LNv", "LNd_CRY+_ITP+"]:
        raise SystemExit(f"[248] the claimed FAFB types are {types}, not the settled pair")

    map_nodes, map_edges = A41.payload_arrays(map_src)
    map_by_id = {d["data"]["id"]: d["data"] for d in map_nodes}
    map_target = f"0|male-cns:v1.0|{CENTER}"
    type_edges = {}
    for t in types:
        hits = [e["data"] for e in map_edges if e["data"]["target"] == map_target
                and e["data"]["source"].endswith(f"|{t}")]
        if len(hits) != 1:
            raise SystemExit(f"[248] expected exactly one mapping edge {t!r} -> {CENTER!r}, "
                             f"found {[h['id'] for h in hits]}")
        d = dict(hits[0])
        d["source"], d["target"] = t, center
        type_edges[t] = d
    banc_claims = {}
    if args.with_banc:
        for t in types:
            hits = [e["data"] for e in map_edges
                    if e["data"]["source"] == f"1|flywire_FAFB_v783|{t}"
                    and e["data"]["target"].startswith("2|banc_v888|")]
            if len(hits) != 1:
                raise SystemExit(f"[248] expected exactly one BANC claim on FAFB {t!r}, found "
                                 f"{[h['id'] for h in hits]}")
            d = dict(hits[0])
            banc_node = dict(map_by_id[d["target"]], id=map_by_id[d["target"]]["label"])
            d["source"], d["target"] = t, banc_node["id"]
            banc_claims[t] = {"edge": d, "node": banc_node, "short": banc_node["id"]}

    out = be.FIGURES / f"type_mapper-mapping_graph_{CENTER}-{args.stamp}.html"
    if out.exists():
        raise SystemExit(f"[248] {out} already exists — the versioned copy must be new")
    work = A41.WORK_ROOT / f"plot-network_mapping-graph-{CENTER}_{args.stamp}"

    n_nodes = 7 + (2 if banc_claims else 0)
    n_edges = 6 + (2 if banc_claims else 0)
    print(f"[248] {val_src.name} + {map_src.name}: {CENTER} levels -> {n_nodes} nodes / "
          f"{n_edges} edges "
          f"({types[0]}: {sorted(m for m, t in claims.items() if t == types[0])}, "
          f"{types[1]}: {sorted(m for m, t in claims.items() if t == types[1])}"
          + (f"; BANC claims " + ", ".join(f"{t} -> {banc_claims[t]['short']}"
                                           for t in types) if banc_claims else "") + ")")
    if args.dry_run:
        print(f"[248]   would render -> {work.name}_network.html, compose the payload, bake "
              f"the authored state, file {out.relative_to(be.PROJECT)}")
        return 0

    frame = pd.DataFrame([{"source": t, "target": center, "weight": float(type_edges[t]["weight"]),
                           "source_group": "FAFB", "target_group": "MCNS"} for t in types]
                         + [{"source": center, "target": m, "weight": 1.0,
                             "source_group": "MCNS", "target_group": "MCNS"}
                            for m in member_ids]
                         + [{"source": t, "target": banc_claims[t]["short"],
                             "weight": float(banc_claims[t]["edge"]["weight"]),
                             "source_group": "FAFB", "target_group": "BANC"}
                            for t in types if t in banc_claims])
    style = A41.read_style_state(A41.STYLE_STATE)
    declared = [{"name": "FAFB", "label": "FAFB", "color": "#ff7f0e"},
                {"name": "MCNS", "label": "MCNS", "color": "#1f77b4"},
                {"name": "BANC", "label": "BANC", "color": "#2ca02c"}]
    drawn = A41.render_network(frame, declared, style, work, tag="[248]")

    # The composed payload: node data verbatim from the validated network (BANC claim nodes from
    # the mapping graph); edge data verbatim from the same sources, re-keyed to this figure's
    # fixed order.
    banc_shorts = [banc_claims[t]["short"] for t in types if t in banc_claims]
    data_of = dict(by_id)
    data_of.update({banc_claims[t]["short"]: banc_claims[t]["node"] for t in banc_claims})
    keep_ids = [center] + types + member_ids + banc_shorts
    want_nodes = [{"data": dict(data_of[i])} for i in keep_ids]
    want_edges = []
    for i, t in enumerate(types):                       # edge_0, edge_1: the type-level edges
        d = dict(type_edges[t]); d["id"] = f"edge_{i}"
        want_edges.append({"data": d})
    for i, m in enumerate(member_ids):                  # edge_2..5: membership, verbatim data
        src = next(e for e in val_edges if e["data"]["source"] == center
                   and e["data"]["target"] == m)["data"]
        d = dict(src); d["id"] = f"edge_{len(types) + i}"
        want_edges.append({"data": d})
    for i, t in enumerate([t for t in types if t in banc_claims]):
        d = dict(banc_claims[t]["edge"])                # edge_6, edge_7: the BANC claims
        d["id"] = f"edge_{len(types) + len(member_ids) + i}"
        want_edges.append({"data": d})

    text = drawn.read_text(encoding="utf-8", errors="replace")
    for key, want, ident in (("nodes:", want_nodes, lambda d: d["data"]["id"]),
                             ("edges:", want_edges,
                              lambda d: (d["data"]["source"], d["data"]["target"],
                                         float(d["data"]["weight"])))):
        k, x = A43.array_span(text, key)
        mine = json.loads(text[k:x])
        if {ident(d) for d in mine} != {ident(d) for d in want} or len(mine) != len(want):
            raise SystemExit(f"[248] the renderer drew a different {key[:-1]} set: "
                             f"{len(mine)} vs {len(want)}")
        text = text[:k] + json.dumps(want) + text[x:]
    drawn.write_text(text, encoding="utf-8")
    back_nodes, back_edges = A41.payload_arrays(drawn)
    if json.dumps(back_nodes, sort_keys=True) != json.dumps(want_nodes, sort_keys=True) \
            or json.dumps(back_edges, sort_keys=True) != json.dumps(want_edges, sort_keys=True):
        raise SystemExit("[248] the filed payload is not the composed one, element for element")
    print(f"[248]   payload identity: {len(want_nodes)} nodes / {len(want_edges)} edges "
          f"verbatim from their two sources")

    # The authored state: the mapping graph's page styling wholesale, this figure's elements.
    _, state_from = A43.read_state(map_src, fam["state"])
    doc = json.loads(Path(fam["state"]).read_text(encoding="utf-8"))
    state = {k: v for k, v in doc["state"].items() if k not in ("zoom", "pan", "timestamp")}
    # The mapping export sizes each node to its label (45/50/55/75 px there) — measure the
    # widths in the page's own font so nothing overflows its box.
    width_px = A41.measure_label_px([data_of[i]["label"] for i in keep_ids],
                                    float(state["globalStyles"].get("fontSize", 12)),
                                    tag="[248]", all_widths=True)
    state["positions"] = []
    state["colors"] = []
    state["visibility"] = []
    state["nodeGeometry"] = []
    fafb_y = {types[0]: -170.0, types[1]: 90.0} if banc_claims \
        else {types[0]: -70.0, types[1]: 70.0}
    banc_of_type = {banc_claims[t]["short"]: t for t in banc_claims}
    for nid in keep_ids:
        data = data_of[nid]
        if nid == center:
            level, y = "center", sum(fafb_y.values()) / len(fafb_y)
        elif nid in types:
            level, y = "fafb", fafb_y[nid]
        elif nid in banc_of_type:
            level, y = "fafb", fafb_y[banc_of_type[nid]] + 80.0
        else:
            level = "bodyId"
            y = BODY_BAND[claims[nid]][member_ids.index(nid) % 2]
        state["positions"].append({"id": nid, "position": {"x": POS_X[level], "y": y}})
        group = data["group"]
        state["colors"].append({"id": nid, "color": FILL[group], "opacity": 0.6})
        state["visibility"].append({"id": nid, "visible": True, "hidden": False})
        geo = dict(TYPE_GEOMETRY if data["node_type"] in ("FAFB",) or nid == center
                   or nid in banc_of_type else BODY_GEOMETRY)
        geo["width"] = max(int(geo["width"]), int(width_px[data["label"]]) + 10)
        geo.update({"id": nid, "borderStyle": "solid", "borderColor": "rgb(0,0,0)",
                    "borderOpacity": 1, "borderWidth": 1})
        state["nodeGeometry"].append(geo)
    n_edges = len(want_edges)
    state["edgeStyles"] = [dict(EDGE_BASE, id=f"edge_{i}") for i in range(n_edges)]
    state["edgeVisibility"] = [{"id": f"edge_{i}", "visible": True, "hidden": False}
                               for i in range(n_edges)]
    state["edgeGeometry"] = []
    state["assignedGroups"] = {nid: data_of[nid]["group"] for nid in keep_ids}
    for k in ("positions", "colors", "visibility", "nodeGeometry"):
        if len(state[k]) != len(keep_ids):
            raise SystemExit(f"[248] authored state list {k} is short")
    if len(state["edgeStyles"]) != n_edges or len(state["edgeVisibility"]) != n_edges:
        raise SystemExit("[248] authored state edge lists are short")

    lib = A41.load_tier_library()
    html = lib.apply_on_load(drawn.read_text(encoding="utf-8"), state)
    html = html.replace("</body>", A41.FIT_ON_LOAD.replace("__MARGIN__", str(A41.MARGIN_PX))
                        + "</body>", 1)
    drawn.write_text(html, encoding="utf-8")
    if "__SAVED_LAYOUT__" not in drawn.read_text(encoding="utf-8"):
        raise SystemExit("[248] the authored state did not land in the file")

    text = drawn.read_text(encoding="utf-8", errors="replace")
    external = (re.findall(r"<script[^>]+src=[\"']https?://", text)
                + re.findall(r"<link[^>]+href=[\"']https?://", text))
    if external:
        raise SystemExit(f"[248] {len(external)} external references in the new copy")

    # Keep one live generation per family: archive the previous one before filing (its sha is
    # taken first — after the move the path is gone).
    family_base = f"type_mapper-mapping_graph_{CENTER}"
    prior = A41.newest_view(be.FIGURES, family_base)
    prior_sha = sha256(prior) if prior is not None else None
    superseded = A41.archive_prior_generations(be.FIGURES, family_base)
    shutil.copy2(drawn, out)
    if sha256(drawn) != sha256(out):
        raise SystemExit("[248] the filed copy does not match what was rendered")

    entry = {"sources": {
                 "validated": {"path": str(val_src.relative_to(be.PROJECT)),
                               "sha256": sha256(val_src), "bytes": val_src.stat().st_size},
                 "mapping_graph": {"path": str(map_src.relative_to(be.PROJECT)),
                                   "sha256": sha256(map_src), "bytes": map_src.stat().st_size},
                 "state_from": state_from},
             "center": CENTER,
             "with_banc": bool(banc_claims),
             "banc_claims": {t: banc_claims[t]["short"] for t in banc_claims},
             "levels": {"fafb_types": types,
                        "members": {m: claims[m] for m in member_ids}},
             "superseded": {"moved": superseded, "prior_sha256": prior_sha},
             "output": {"path": str(out.relative_to(be.PROJECT)), "sha256": sha256(out),
                        "bytes": out.stat().st_size,
                        "working_render": str(drawn.relative_to(be.PROJECT))},
             "graph": {"nodes": len(want_nodes), "edges": len(want_edges)},
             "external_references": len(external)}

    if not args.no_browser_gate:
        m = A41.browser_measure(out)
        authored = {p["id"]: p["position"] for p in state["positions"]}
        drift = {n["id"]: (round(n["x"], 2), round(n["y"], 2), authored[n["id"]]["x"],
                           authored[n["id"]]["y"])
                 for n in m["nodes"]
                 if abs(n["x"] - authored[n["id"]]["x"]) > 0.5
                 or abs(n["y"] - authored[n["id"]]["y"]) > 0.5}
        if drift:
            raise SystemExit(f"[248] {out.name}: not at the authored positions {drift}")
        if any(n["hidden"] for n in m["nodes"]):
            raise SystemExit(f"[248] {out.name} hides nodes")
        r, view = m["rbox"], m["view"]
        if not A41.measured_fits(m):
            raise SystemExit(f"[248] {out.name} opens clipped: rendered box {r} outside a "
                             f"{view['w']}x{view['h']} canvas")
        want_fill = {n["id"]: FILL[data_of[n["id"]]["group"]] for n in m["nodes"]}
        mis = {n["id"]: (n["bg"], want_fill[n["id"]]) for n in m["nodes"]
               if "".join(str(n["bg"]).split()) != want_fill[n["id"]]}
        if mis:
            raise SystemExit(f"[248] {out.name} paints nodes away from the authored style: "
                             f"{list(mis.items())[:3]}")
        bad_alpha = {n["id"]: (n["op"], 0.6) for n in m["nodes"]
                     if abs(float(n["op"]) - 0.6) > 0.011}
        if bad_alpha:
            raise SystemExit(f"[248] {out.name} paints these at the wrong alpha: {bad_alpha}")
        want_edge = ("".join(EDGE_BASE["baseColor"].split()), str(EDGE_BASE["baseOpacity"]))
        bad_edges = {e["id"]: (e["color"], e["op"]) for e in m["edges"]
                     if ("".join(str(e["color"]).split()), str(e["op"])) != want_edge}
        if bad_edges:
            raise SystemExit(f"[248] {out.name} paints edges away from the slate base: "
                             f"{list(bad_edges.items())[:3]}")
        entry["browser"] = {"zoom": view["zoom"], "canvas": [view["w"], view["h"]],
                            "rendered_box": r, "fit_baked": "__VIEW_FIT__" in text,
                            "shapes": sorted({n["shape"] for n in m["nodes"]}),
                            "sizes": sorted({(n["w"], n["h"]) for n in m["nodes"]}),
                            "fills": sorted({(n["bg"], n["op"]) for n in m["nodes"]}),
                            "edge_styles": sorted({(e["color"], e["op"]) for e in m["edges"]}),
                            "painted_png_bytes": m["screenshot_bytes"],
                            "max_position_drift_px": 0.5}
        print(f"[248]   browser: {len(m['nodes'])} nodes at the authored positions, "
              f"zoom {view['zoom']:.2f}, rendered box "
              f"{r['x1']:.0f}..{r['x2']:.0f} x {r['y1']:.0f}..{r['y2']:.0f} of "
              f"{view['w']}x{view['h']}, fills {entry['browser']['fills']}, "
              f"{m['screenshot_bytes']/1e3:.0f} kB painted")

    record = be.new_record("type_mapper-mapping-graph-5thslnv-lnd6")
    (record / "run_manifest.json").write_text(json.dumps({
        "script": "analysis/248_mapping_graph_5thslnv_lnd6_levels.py",
        "stamp": args.stamp,
        "backend": {"module": "vispath_pkg.vispath.VisualizePath via analysis/41.render_network",
                    "drocat_root": str(be.DROCAT)},
        "asked_for": ("a mapping level file of 5thsLNv_LNd6 as FAFB type -> MCNS type -> "
                      "MCNS bodyId flow, following the mapping graph html's styling"),
        "view": entry,
    }, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    prov = json.loads((record / "provenance.json").read_text())
    print(f"[248] {entry['output']['path']}  {entry['output']['bytes']/1e6:.2f} MB  "
          f"sha256 {entry['output']['sha256'][:12]}")
    print(f"[248] record -> {record.relative_to(be.PROJECT)}  "
          f"drocat {prov['drocat_sha'][:7]} dirty={prov['drocat_dirty']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
