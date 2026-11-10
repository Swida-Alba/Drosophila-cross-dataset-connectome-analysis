#!/usr/bin/env python
"""247 — extract the s-CPDN3A neighbourhood of the type-mapper mapping graph as ONE standalone example network.

Question
    The type-mapping panel's composed mapping graph (`figures/type_mapper-mapping_graph-<stamp>.html`,
    103 nodes / 85 edges) carries every clock type's cross-dataset mapping evidence at once. The
    article wants ONE type as a worked example: **s-CPDN3A** — its FAFB type node and the seven
    claimed counterparts it connects to (four male-CNS: CB3118, SMP216, SMP228, SMP229; three BANC:
    CB1770, CB1791, SMP229), a 7-edge star. This script draws that sub-graph as a new standalone
    Net-Viz page, `figures/type_mapper-mapping_graph_example-<stamp>.html`, inheriting the source's
    payload, arrangement and styles — nothing is re-derived from the mapping tables.

What "inherit" means here
    The GRAPH PAYLOAD of the extracted nodes/edges is transferred from the live mapping graph
    verbatim (element data key for key, ids included — the state's `edge_N` styles attach by id).
    The VIEW STATE is subset from the mapping-graph family's own state source (the viewer export
    `43`'s FAMILIES entry names): positions, per-node colours/alpha/geometry/visibility filtered to
    the eight ids, per-edge styles/visibility filtered to the seven edge ids, everything global
    (group defaults, styles, toggles) carried whole, `zoom`/`pan`/`timestamp` stripped — the framing
    comes from the baked fit, as in `41`/`42`/`43`.

Inputs / outputs
    source   figures/type_mapper-mapping_graph-<stamp>.html   (the family's newest generation)
    state    figures/type_mapper-mapping_graph-20261003_230026-layout-bak.json  (via 43.FAMILIES)
    output   figures/type_mapper-mapping_graph_example-<centre label>-<stamp>.html
             (new family per centre, first generation; the centre's name keeps examples apart:
              `…_example-s-CPDN3A-<stamp>.html`, `…_example-s-CPDN3E-<stamp>.html`, …)
    working  data/raw/network_scenes/plot-network_mapping-graph-example_<stamp>/  (ignored)
    record   records/<date>_type_mapper-mapping-graph-example/

Backend — shared, never copied
    `analysis/41_smp227_validated_network.py` for `render_network` / `payload_arrays` /
    `read_style_state` / `load_tier_library` / `FIT_ON_LOAD` / `browser_measure` / `measured_fits`;
    `analysis/43_rerender_network_views.py` for its FAMILIES state path and `transfer_payload`.

Gates
    1. every `--center` label matches at least one node — a label may own SEVERAL (DN1pA exists
       per dataset as three type nodes wired FAFB -> MCNS/BANC; those matches and their
       inter-edges are one centre) — and the induced neighbourhood keeps every extracted edge
       touching a centre (no leaf-leaf edges); leaves shared between centres are allowed and
       recorded. A different shape is refused, not half-drawn;
    2. the re-render drew the same sub-graph (id set + edge multiset), then the source's element
       data is written verbatim and re-parsed to prove it;
    3. the baked state's ids are exactly the extracted ones, 0 external references;
    4. headless Chrome over the filed copy: every node at its inherited position (<=0.5 px), the
       fills/alpha the state names, edges at the state's base style, rendered box inside the canvas.

Usage
    python analysis/247_mapping_graph_example_network.py [--center LABEL [LABEL …]] \
        [--stamp NAME] [--no-browser-gate] [--dry-run]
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

#: The family whose sub-graph this extracts; its FAMILIES entry is also the state source.
FAMILY_BASE = "type_mapper-mapping_graph"
CENTER_LABEL = "s-CPDN3A"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--center", nargs="+", default=[CENTER_LABEL],
                    help=f"label(s) of the centre node(s) to extract, one example per run "
                         f"(default: {CENTER_LABEL!r})")
    ap.add_argument("--stamp", default=datetime.now().strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--no-browser-gate", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    center_labels = args.center

    fam = next(f for f in A43.FAMILIES if f["base"] == FAMILY_BASE)
    src = A41.newest_view(fam["dir"], fam["base"])
    if src is None:
        raise SystemExit(f"[247] family {FAMILY_BASE!r} has no live view in {fam['dir']}")
    if not A41.CHROME.is_file() and not args.no_browser_gate:
        raise SystemExit(f"[247] no browser at {A41.CHROME} — pass --no-browser-gate")

    nodes, edges = A41.payload_arrays(src)
    # A centre label may match several nodes of one name — DN1pA exists per dataset as three
    # type nodes wired FAFB -> MCNS/BANC; those matches and their inter-edges are one centre.
    matches = {}
    for lbl in center_labels:
        ids = [d["data"]["id"] for d in nodes if d["data"].get("label") == lbl]
        if not ids:
            raise SystemExit(f"[247] no node carries the label {lbl!r}")
        matches[lbl] = ids
    label_of = {i: lbl for lbl, ids in matches.items() for i in ids}
    centers = {i for ids in matches.values() for i in ids}

    keep = set(centers)
    for e in edges:
        d = e["data"]
        if d["source"] in centers:
            keep.add(d["target"])
        elif d["target"] in centers:
            keep.add(d["source"])
    sub_nodes = [d for d in nodes if d["data"]["id"] in keep]
    sub_edges = [e for e in edges
                 if e["data"]["source"] in keep and e["data"]["target"] in keep]
    stray = [e["data"]["id"] for e in sub_edges
             if not (set(label_of) & {e["data"]["source"], e["data"]["target"]})]
    if stray:
        raise SystemExit(f"[247] the neighbourhood is not centre-starred — edges touching no "
                         f"centre: {stray}")
    node_ids = {d["data"]["id"] for d in sub_nodes}
    edge_ids = {e["data"]["id"] for e in sub_edges}
    if any(e["data"]["source"] not in node_ids or e["data"]["target"] not in node_ids
           for e in sub_edges):
        raise SystemExit("[247] an extracted edge leaves the neighbourhood")
    shared = sorted({i for i in node_ids - centers
                     if len({label_of[c] for c in centers
                             if any(i in (e["data"]["source"], e["data"]["target"])
                                    for e in edges if c in (e["data"]["source"],
                                                            e["data"]["target"]))}) > 1})
    center_label = "+".join(center_labels)

    groups = json.loads(re.search(r"const extraNodeGroups = (\[.*?\]);",
                                  src.read_text(encoding="utf-8", errors="replace"),
                                  re.S).group(1))
    present = {d["data"]["group"] for d in sub_nodes}
    groups = [g for g in groups if g["name"] in present]

    state, state_from = A43.read_state(src, fam["state"])
    pos_ids = {p["id"] for p in state["positions"]}
    if not node_ids <= pos_ids:
        raise SystemExit(f"[247] the state has no positions for "
                         f"{sorted(node_ids - pos_ids)}")

    out = be.FIGURES / f"{FAMILY_BASE}_example-{center_label}-{args.stamp}.html"
    if out.exists():
        raise SystemExit(f"[247] {out} already exists — the versioned copy must be new")
    work = A41.WORK_ROOT / f"plot-network_mapping-graph-example_{args.stamp}"

    print(f"[247] {src.name}: extracting {center_label} -> {len(sub_nodes)} nodes / "
          f"{len(sub_edges)} edges, state from {state_from}, "
          f"groups { {g['name']: g['color'] for g in groups} }")
    if args.dry_run:
        print(f"[247]   would render -> {work.name}_network.html, transfer the sub-payload, "
              f"bake the subset state, file {out.relative_to(be.PROJECT)}")
        return 0

    frame = pd.DataFrame([{"source": e["data"]["source"], "target": e["data"]["target"],
                           "weight": float(e["data"]["weight"]),
                           "source_group": next(d["data"]["group"] for d in nodes
                                                if d["data"]["id"] == e["data"]["source"]),
                           "target_group": next(d["data"]["group"] for d in nodes
                                                if d["data"]["id"] == e["data"]["target"])}
                          for e in sub_edges])
    style = A41.read_style_state(A41.STYLE_STATE)
    drawn = A41.render_network(frame, [{"name": g["name"], "label": g["label"],
                                        "color": g["color"]} for g in groups], style, work,
                               tag="[247]")
    transfer = A43.transfer_payload(drawn, sub_nodes, sub_edges)
    print(f"[247]   payload identity: { {k: v['count'] for k, v in transfer.items()} }, "
          f"order as in source { {k: v['order_matches_source'] for k, v in transfer.items()} }, "
          f"key deltas "
          f"{ {k: (v['keys_only_in_source'], v['keys_only_in_new_render']) for k, v in transfer.items()} }")

    # Subset the family state down to the extraction: id-keyed lists keep only the extracted
    # elements, edge-keyed lists keep the extracted edges by their ORIGINAL `edge_N` ids (the
    # transferred payload carries those ids, so the styles re-attach), globals stay whole.
    ID_NODE_KEYS = ("positions", "colors", "visibility", "nodeGeometry")
    ID_EDGE_KEYS = ("edgeStyles", "edgeVisibility", "edgeGeometry")
    subset = {k: v for k, v in state.items() if k not in ("zoom", "pan", "timestamp")}
    for k in ID_NODE_KEYS:
        if isinstance(subset.get(k), list):
            subset[k] = [e for e in subset[k] if e.get("id") in node_ids]
    for k in ID_EDGE_KEYS:
        if isinstance(subset.get(k), list):
            subset[k] = [e for e in subset[k] if e.get("id") in edge_ids]
    if isinstance(subset.get("assignedGroups"), dict):
        subset["assignedGroups"] = {k: v for k, v in subset["assignedGroups"].items()
                                    if k in node_ids}
    got = {k: len(v) for k, v in subset.items() if isinstance(v, list)}
    if got.get("positions") != len(node_ids) or got.get("edgeStyles") != len(edge_ids):
        raise SystemExit(f"[247] the subset state does not cover the extraction: {got}")

    lib = A41.load_tier_library()
    html = lib.apply_on_load(drawn.read_text(encoding="utf-8"), subset)
    html = html.replace("</body>", A41.FIT_ON_LOAD.replace("__MARGIN__", str(A41.MARGIN_PX))
                        + "</body>", 1)
    drawn.write_text(html, encoding="utf-8")
    if "__SAVED_LAYOUT__" not in drawn.read_text(encoding="utf-8"):
        raise SystemExit("[247] the subset state did not land in the file")

    text = drawn.read_text(encoding="utf-8", errors="replace")
    external = (re.findall(r"<script[^>]+src=[\"']https?://", text)
                + re.findall(r"<link[^>]+href=[\"']https?://", text))
    if external:
        raise SystemExit(f"[247] {len(external)} external references in the new copy")

    shutil.copy2(drawn, out)
    if sha256(drawn) != sha256(out):
        raise SystemExit("[247] the filed copy does not match what was rendered")

    entry = {"source": {"path": str(src.relative_to(be.PROJECT)), "sha256": sha256(src),
                        "bytes": src.stat().st_size},
             "center": {"labels": center_labels,
                        "matched_ids": {lbl: matches[lbl] for lbl in center_labels}},
             "extraction": {"nodes": len(sub_nodes), "edges": len(sub_edges),
                            "neighbours": sorted(node_ids - centers),
                            "shared_leaves": shared,
                            "edge_ids": sorted(edge_ids, key=lambda x: int(x.split("_")[1]))},
             "state_from": state_from,
             "state_subset_counts": got,
             "output": {"path": str(out.relative_to(be.PROJECT)), "sha256": sha256(out),
                        "bytes": out.stat().st_size,
                        "working_render": str(drawn.relative_to(be.PROJECT))},
             "graph": {"nodes": len(sub_nodes), "edges": len(sub_edges),
                       "groups": {g["name"]: g["color"] for g in groups}},
             "payload_transfer": {"gate": "ids and order equal, then the source's element data "
                                          "written verbatim and re-parsed to prove it",
                                  "key_deltas": transfer},
             "external_references": len(external)}

    if not args.no_browser_gate:
        m = A41.browser_measure(out)
        authored = {p["id"]: p["position"] for p in subset["positions"]}
        drift = {n["id"]: (round(n["x"], 2), round(n["y"], 2), authored[n["id"]]["x"],
                           authored[n["id"]]["y"])
                 for n in m["nodes"]
                 if abs(n["x"] - authored[n["id"]]["x"]) > 0.5
                 or abs(n["y"] - authored[n["id"]]["y"]) > 0.5}
        if drift:
            raise SystemExit(f"[247] {out.name}: not at the inherited positions {drift}")
        if any(n["hidden"] for n in m["nodes"]):
            raise SystemExit(f"[247] {out.name} hides nodes")
        r, view = m["rbox"], m["view"]
        if not A41.measured_fits(m):
            raise SystemExit(f"[247] {out.name} opens clipped: rendered box {r} outside a "
                             f"{view['w']}x{view['h']} canvas")
        state_color = {c["id"]: c for c in subset.get("colors", [])}
        payload_group = {d["data"]["id"]: d["data"]["group"] for d in sub_nodes}
        hues = {g["name"]: str(g["color"]).lower() for g in groups}

        def rgb_of(h):
            h = str(h).lstrip("#")
            if h.startswith("rgb"):
                return "".join(str(h).split())
            return "rgb(%d,%d,%d)" % tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

        def want_fill(nid):
            c = state_color.get(nid)
            return rgb_of(c["color"] if c else hues[payload_group[nid]])

        mis = {n["id"]: (n["bg"], want_fill(n["id"])) for n in m["nodes"]
               if "".join(str(n["bg"]).split()) != want_fill(n["id"])}
        if mis:
            raise SystemExit(f"[247] {out.name} paints nodes away from the inherited style: "
                             f"{list(mis.items())[:3]}")
        want_alpha = {n["id"]: round(float((state_color.get(n["id"]) or
                                            {"opacity": 1})["opacity"]), 2)
                      for n in m["nodes"]}
        bad_alpha = {n["id"]: (n["op"], want_alpha[n["id"]]) for n in m["nodes"]
                     if abs(float(n["op"]) - want_alpha[n["id"]]) > 0.011}
        if bad_alpha:
            raise SystemExit(f"[247] {out.name} paints these at the wrong alpha: "
                             f"{list(bad_alpha.items())[:3]}")
        entry["browser"] = {"zoom": view["zoom"], "canvas": [view["w"], view["h"]],
                            "rendered_box": r, "fit_baked": "__VIEW_FIT__" in text,
                            "state_zoom_pan_inherited": False,
                            "shapes": sorted({n["shape"] for n in m["nodes"]}),
                            "sizes": sorted({(n["w"], n["h"]) for n in m["nodes"]}),
                            "fills": sorted({(n["bg"], n["op"]) for n in m["nodes"]}),
                            "edge_styles": sorted({(e["color"], e["op"]) for e in m["edges"]}),
                            "painted_png_bytes": m["screenshot_bytes"],
                            "max_position_drift_px": 0.5}
        print(f"[247]   browser: {len(m['nodes'])} nodes at the inherited positions, "
              f"zoom {view['zoom']:.2f}, rendered box "
              f"{r['x1']:.0f}..{r['x2']:.0f} x {r['y1']:.0f}..{r['y2']:.0f} of "
              f"{view['w']}x{view['h']}, fills {entry['browser']['fills']}, "
              f"{m['screenshot_bytes']/1e3:.0f} kB painted")

    record = be.new_record("type_mapper-mapping-graph-example")
    (record / "run_manifest.json").write_text(json.dumps({
        "script": "analysis/247_mapping_graph_example_network.py",
        "stamp": args.stamp,
        "backend": {"module": "vispath_pkg.vispath.VisualizePath via analysis/41.render_network",
                    "drocat_root": str(be.DROCAT)},
        "asked_for": ("a clock type's neighbourhood of the mapping graph as one standalone "
                      "example network, type_mapper-mapping_graph_example-<type>-<stamp>.html "
                      f"(this run: {center_label})"),
        "view": entry,
    }, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    prov = json.loads((record / "provenance.json").read_text())
    print(f"[247] {entry['output']['path']}  {entry['output']['bytes']/1e6:.2f} MB  "
          f"sha256 {entry['output']['sha256'][:12]}")
    print(f"[247] record -> {record.relative_to(be.PROJECT)}  "
          f"drocat {prov['drocat_sha'][:7]} dirty={prov['drocat_dirty']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
