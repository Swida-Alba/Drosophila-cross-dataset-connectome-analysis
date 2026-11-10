#!/usr/bin/env python
"""249 — the map-tiers figure reduced to its three main nodes.

Question
    The user asked for "a version of the file with only three main node (FAFB, MCNS mapped,
    BANC mapped)": `data/clock_native_and_mapper/MCNS-FAFB-BANC_map_tiers.html` draws both clock
    rosters' tier ladders as one bottom-up flow — 15 nodes / 19 edges from the shared FAFB source
    down each dataset's mapper/status/granularity tiers. The version wanted keeps only the three
    tier hubs and the two edges that connect them: `FAFB clock neurons 242` -> `MCNS mapped 219`
    (weight 219, the whole male-CNS roster is mapper-reached) and -> `BANC mapped 207` (weight
    207, BANC's mapper-reached neurons). The counts' basis stays on the edges' tooltips.

How the version is made (a surgery on the source file's own bytes, nothing re-rendered)
    The page's `const elements` arrays, its embedded `__SAVED_LAYOUT__` state and its
    `extraNodeGroups` declaration are parsed from the source and re-written subset: the three hub
    nodes / two hub edges keep their element data verbatim (ids included, so the state's per-edge
    styles re-attach), the state's id-keyed lists are filtered to them, the group declaration is
    trimmed to the groups with members (FAFB, MCNS_1, BANC_1, order and hues as declared), and
    `zoom`/`pan` are stripped — they framed the 15-node figure, and the baked one-time fit frames
    the three-node arrangement instead (41's FIT_ON_LOAD, the same rule 43 applies). Page code,
    hover content and every global style are the source's own bytes.

Inputs / outputs
    source   data/clock_native_and_mapper/MCNS-FAFB-BANC_map_tiers.html   (never written)
    output   data/clock_native_and_mapper/MCNS-FAFB-BANC_map_tiers-3main-<stamp>.html
    record   records/<date>_type_mapper-map-tiers-three-main/

Gates
    1. the source contains exactly one node per hub name, and the induced sub-graph on them is
       exactly the two FAFB->roster edges — a different shape is refused;
    2. the filed payload re-parsed equals the intended subset element for element;
    3. the state's ids are exactly the kept ones; 0 external references;
    4. headless Chrome over the filed copy: 3 nodes at their inherited positions (<=0.5 px), the
       fills/geometry the state says, both edges at the slate base, the fitted box inside the
       canvas, nothing hidden.

Usage
    python analysis/249_map_tiers_three_main.py [--stamp NAME] [--no-browser-gate] [--dry-run]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402


def load_41():
    path = be.ANALYSIS / "41_smp227_validated_network.py"
    spec = importlib.util.spec_from_file_location("smp227_network", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def load_43():
    path = be.ANALYSIS / "43_rerender_network_views.py"
    spec = importlib.util.spec_from_file_location("rerender_network_views", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


A41 = load_41()
A43 = load_43()

SRC = be.PROJECT / "data/clock_native_and_mapper/MCNS-FAFB-BANC_map_tiers.html"
HUBS = ("FAFB clock neurons 242", "MCNS mapped 219", "BANC mapped 207")
ID_NODE_KEYS = ("positions", "colors", "visibility", "nodeGeometry")
ID_EDGE_KEYS = ("edgeStyles", "edgeVisibility", "edgeGeometry")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stamp", default=datetime.now().strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--no-browser-gate", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if not SRC.is_file():
        raise SystemExit(f"[249] {SRC} does not exist")
    if not A41.CHROME.is_file() and not args.no_browser_gate:
        raise SystemExit(f"[249] no browser at {A41.CHROME} — pass --no-browser-gate")
    out = SRC.with_name(f"{SRC.stem}-3main-{args.stamp}.html")
    if out.exists():
        raise SystemExit(f"[249] {out} already exists — the versioned copy must be new")

    nodes, edges = A41.payload_arrays(SRC)
    hubs = []
    for name in HUBS:
        hits = [d["data"] for d in nodes if d["data"]["id"] == name]
        if len(hits) != 1:
            raise SystemExit(f"[249] expected exactly one node {name!r}, found {len(hits)}")
        hubs.append(hits[0]["id"])
    keep_nodes = set(hubs)
    sub_edges = [e["data"] for e in edges
                 if e["data"]["source"] in keep_nodes and e["data"]["target"] in keep_nodes]
    if len(sub_edges) != 2 or {e["source"] for e in sub_edges} != {hubs[0]}:
        raise SystemExit(f"[249] the induced hub sub-graph is not the two FAFB->roster edges: "
                         f"{[(e['id'], e['source'], e['target']) for e in sub_edges]}")
    keep_edges = {e["id"] for e in sub_edges}
    node_ids = set(keep_nodes)

    state_match = re.search(r"window\.__SAVED_LAYOUT__=(\{.*?\});\(function",
                            SRC.read_text(encoding="utf-8", errors="replace"), re.S)
    if not state_match:
        raise SystemExit("[249] the source bakes no __SAVED_LAYOUT__")
    state = json.loads(state_match.group(1))
    if not state.get("positions") or {p["id"] for p in state["positions"]} != {
            d["data"]["id"] for d in nodes}:
        raise SystemExit("[249] the baked state does not arrange this graph 1:1")
    groups = json.loads(re.search(r"const extraNodeGroups = (\[.*?\]);",
                                  SRC.read_text(encoding="utf-8", errors="replace"),
                                  re.S).group(1))
    present = {d["data"]["group"] for d in nodes if d["data"]["id"] in node_ids}
    groups_kept = [g for g in groups if g["name"] in present]
    if len(groups_kept) != len(present):
        raise SystemExit(f"[249] hub groups {sorted(present)} not all declared")

    print(f"[249] {SRC.name}: keeping {len(keep_nodes)} hubs / {len(sub_edges)} edges "
          f"({[e['id'] for e in sub_edges]}), groups "
          f"{ {g['name']: g['color'] for g in groups_kept} }")
    if args.dry_run:
        print(f"[249]   would subset elements + state + groups, strip zoom/pan, bake the fit, "
              f"file {out.relative_to(be.PROJECT)}")
        return 0

    want_nodes = [d for d in nodes if d["data"]["id"] in node_ids]
    want_edges = [e for e in edges if e["data"]["id"] in keep_edges]

    text = SRC.read_text(encoding="utf-8", errors="replace")
    for key, want, full, ident in (("nodes:", want_nodes, nodes,
                                    lambda d: d["data"]["id"]),
                                   ("edges:", want_edges, edges,
                                    lambda d: d["data"]["id"])):
        k, x = A43.array_span(text, key)
        mine = json.loads(text[k:x])
        # There is no fresh render here: the gate is that the file re-parses to exactly the
        # elements payload_arrays saw, then the subset replaces the span.
        if [ident(d) for d in mine] != [ident(d) for d in full] or len(mine) != len(full):
            raise SystemExit(f"[249] the source's {key[:-1]} set changed under the run")
        text = text[:k] + json.dumps(want) + text[x:]
    kg = re.search(r"const extraNodeGroups = (\[.*?\]);", text, re.S)
    text = text[:kg.start()] + f"const extraNodeGroups = {json.dumps(groups_kept)};" \
        + text[kg.end():]
    # The producer baked its generation-time counts into the stats strip and the BASIS chip
    # (the edge count is a live span; the node counts are static). The version states its own.
    text = text.replace(f"<strong>{len(nodes)}</strong> nodes",
                        f"<strong>{len(keep_nodes)}</strong> nodes")
    text = re.sub(r"(at render time</span> <span[^>]*>)\(\d+\)",
                  rf"\g<1>({len(keep_nodes)})", text)
    if f"<strong>{len(keep_nodes)}</strong> nodes" not in text:
        raise SystemExit("[249] the baked node count did not move")
    # Re-locate the state assignment on the CURRENT text — AFTER the count rewrite, which also
    # shifts the tail (43's own record records exactly this lesson — never reuse offsets
    # across edits; this run paid it twice before the search landed last).
    state_match = re.search(r"window\.__SAVED_LAYOUT__=(\{.*?\});\(function", text, re.S)
    if not state_match:
        raise SystemExit("[249] the state assignment vanished under the edits")
    subset = {k: v for k, v in state.items() if k not in ("zoom", "pan", "timestamp")}
    for key in ID_NODE_KEYS:
        if isinstance(subset.get(key), list):
            subset[key] = [e for e in subset[key] if e.get("id") in node_ids]
    for key in ID_EDGE_KEYS:
        if isinstance(subset.get(key), list):
            subset[key] = [e for e in subset[key] if e.get("id") in keep_edges]
    if isinstance(subset.get("assignedGroups"), dict):
        subset["assignedGroups"] = {k: v for k, v in subset["assignedGroups"].items()
                                    if k in node_ids}
    # Framing is authored, not inherited and not fitted: the old template re-applies its own
    # pan regardless of the baked fit (measured this run), so centre the kept bounding box at
    # the source's own zoom — the source's magnification, the version's own centre.
    geo_of = {g["id"]: g for g in subset.get("nodeGeometry", [])}
    xs, ys = [], []
    for p in subset["positions"]:
        g = geo_of.get(p["id"], {})
        w, h = float(g.get("width", 100)) / 2, float(g.get("height", 40)) / 2
        xs += [p["position"]["x"] - w, p["position"]["x"] + w]
        ys += [p["position"]["y"] - h, p["position"]["y"] + h]
    CANVAS_W, CANVAS_H = 1320.0, 822.0
    zoom = float(state["zoom"])
    pan = {"x": CANVAS_W / 2 - (min(xs) + max(xs)) / 2 * zoom,
           "y": CANVAS_H / 2 - (min(ys) + max(ys)) / 2 * zoom}
    subset["zoom"], subset["pan"] = zoom, pan
    for key in ID_NODE_KEYS:
        if isinstance(state.get(key), list) and state[key] \
                and len(subset[key]) != len(node_ids):
            raise SystemExit(f"[249] subset state list {key} covers "
                             f"{len(subset[key])} of {len(node_ids)}")
    for key in ID_EDGE_KEYS:
        if isinstance(state.get(key), list) and state[key] \
                and len(subset[key]) != len(keep_edges):
            raise SystemExit(f"[249] subset state list {key} covers "
                             f"{len(subset[key])} of {len(keep_edges)}")
    new_state = json.dumps(subset, separators=(",", ":"))
    text = text[:state_match.start()] + f"window.__SAVED_LAYOUT__={new_state};(function" \
        + text[state_match.end():]
    external = (re.findall(r"<script[^>]+src=[\"']https?://", text)
                + re.findall(r"<link[^>]+href=[\"']https?://", text))
    if external:
        raise SystemExit(f"[249] {len(external)} external references in the source")

    out.write_text(text, encoding="utf-8")
    filed = re.search(r"window\.__SAVED_LAYOUT__=(\{.*?\});\(function",
                      out.read_text(encoding="utf-8", errors="replace"), re.S)
    if not filed or {p["id"] for p in json.loads(filed.group(1))["positions"]} != node_ids:
        raise SystemExit("[249] the filed state is not the subset (old copy survived?)")

    back_nodes, back_edges = A41.payload_arrays(out)
    if json.dumps(back_nodes, sort_keys=True) != json.dumps(want_nodes, sort_keys=True) \
            or json.dumps(back_edges, sort_keys=True) != json.dumps(want_edges, sort_keys=True):
        raise SystemExit("[249] the filed payload is not the intended subset, element for element")

    entry = {"source": {"path": str(SRC.relative_to(be.PROJECT)), "sha256": sha256(SRC),
                        "bytes": SRC.stat().st_size},
             "kept": {"nodes": sorted(keep_nodes), "edges": sorted(keep_edges),
                      "groups": {g["name"]: g["color"] for g in groups_kept},
                      "zoom_pan": {"authored": "centred on the kept bounding box at the "
                                              "source's zoom",
                                   "zoom": subset.get("zoom"), "pan": subset.get("pan"),
                                   "source_zoom": state.get("zoom"),
                                   "source_pan": state.get("pan")}},
             "output": {"path": str(out.relative_to(be.PROJECT)), "sha256": sha256(out),
                        "bytes": out.stat().st_size},
             "external_references": len(external)}

    if not args.no_browser_gate:
        # The old template restores the baked state through a 100 ms retry loop, which under
        # headless virtual time can outlast the probe — a measured drift can be a race, not a
        # defect. Measure up to three times; the first reading with the state applied wins.
        entry["browser"] = None
        for attempt in range(3):
            m = A41.browser_measure(out)
            authored = {p["id"]: p["position"] for p in subset["positions"]}
            drift = {n["id"]: (round(n["x"], 2), round(n["y"], 2), authored[n["id"]]["x"],
                               authored[n["id"]]["y"])
                     for n in m["nodes"]
                     if abs(n["x"] - authored[n["id"]]["x"]) > 0.5
                     or abs(n["y"] - authored[n["id"]]["y"]) > 0.5}
            if drift or any(n["hidden"] for n in m["nodes"]):
                print(f"[249]   browser attempt {attempt + 1}: the state has not landed yet, "
                      f"re-measuring")
                continue
            r, view = m["rbox"], m["view"]
            if not A41.measured_fits(m):
                raise SystemExit(f"[249] {out.name} opens clipped: rendered box {r} outside a "
                                 f"{view['w']}x{view['h']} canvas")
            state_color = {c["id"]: c for c in subset.get("colors", [])}

            def rgb_of(h):
                h = str(h).lstrip("#")
                if h.startswith("rgb"):
                    return "".join(str(h).split())
                return "rgb(%d,%d,%d)" % tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

            mis = {n["id"]: (n["bg"], rgb_of(state_color[n["id"]]["color"])) for n in m["nodes"]
                   if "".join(str(n["bg"]).split()) != rgb_of(state_color[n["id"]]["color"])}
            if mis:
                raise SystemExit(f"[249] {out.name} paints nodes away from the state: "
                                 f"{list(mis.items())[:3]}")
            bad_alpha = {n["id"]: (n["op"], state_color[n["id"]]["opacity"]) for n in m["nodes"]
                         if abs(float(n["op"]) - float(state_color[n["id"]]["opacity"])) > 0.011}
            if bad_alpha:
                raise SystemExit(f"[249] {out.name} paints at the wrong alpha: {bad_alpha}")
            edge_style = ("".join(str(subset["edgeStyles"][0]["baseColor"]).split()),
                          str(subset["edgeStyles"][0]["baseOpacity"]))
            bad_edges = {e["id"]: (e["color"], e["op"]) for e in m["edges"]
                         if ("".join(str(e["color"]).split()), str(e["op"])) != edge_style}
            if bad_edges:
                raise SystemExit(f"[249] {out.name} paints edges away from the state: {bad_edges}")
            entry["browser"] = {"zoom": view["zoom"], "canvas": [view["w"], view["h"]],
                                "rendered_box": r, "fit_baked": "__VIEW_FIT__" in text,
                                "shapes": sorted({n["shape"] for n in m["nodes"]}),
                                "sizes": sorted({(n["w"], n["h"]) for n in m["nodes"]}),
                                "fills": sorted({(n["bg"], n["op"]) for n in m["nodes"]}),
                                "edge_styles": sorted({(e["color"], e["op"]) for e in m["edges"]}),
                                "painted_png_bytes": m["screenshot_bytes"],
                                "max_position_drift_px": 0.5}
            print(f"[249]   browser: {len(m['nodes'])} nodes at the inherited positions, "
                  f"zoom {view['zoom']:.2f}, rendered box "
                  f"{r['x1']:.0f}..{r['x2']:.0f} x {r['y1']:.0f}..{r['y2']:.0f} of "
                  f"{view['w']}x{view['h']}, fills {entry['browser']['fills']}, "
                  f"{m['screenshot_bytes']/1e3:.0f} kB painted (attempt {attempt + 1})")
            break
        if entry["browser"] is None:
            raise SystemExit(f"[249] {out.name}: the baked state never reached the canvas in "
                             f"three measures")

    record = be.new_record("type_mapper-map-tiers-three-main")
    (record / "run_manifest.json").write_text(json.dumps({
        "script": "analysis/249_map_tiers_three_main.py",
        "stamp": args.stamp,
        "asked_for": ("a version of MCNS-FAFB-BANC_map_tiers.html with only the three main "
                      "nodes (FAFB, MCNS mapped, BANC mapped)"),
        "view": entry,
    }, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    prov = json.loads((record / "provenance.json").read_text())
    print(f"[249] {entry['output']['path']}  {entry['output']['bytes']/1e6:.2f} MB  "
          f"sha256 {entry['output']['sha256'][:12]}")
    print(f"[249] record -> {record.relative_to(be.PROJECT)}  "
          f"drocat {prov['drocat_sha'][:7]} dirty={prov['drocat_dirty']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
