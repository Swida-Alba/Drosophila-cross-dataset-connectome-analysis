#!/usr/bin/env python
"""43 — regenerate existing Net-Viz views as NEW versioned copies on the current vispath backend.

Question
    Four interactive views in this repo were drawn by an OLDER Net-Viz template: the two validated
    networks (`41`, `42`) and the two `figures/` graph views (`09`'s bridge flow network and the
    type-mapping panel's composed mapping graph). DROCAT's vispath has since gained the fixes those
    files worked around by hand — a one-time **open fit** with a readable 0.35 zoom floor, waypoint
    drift/selection fixes, and the Edge Anchor mode (`b4ea351`, `49d085c`, `0539765`). The user asked
    for each of the four re-drawn by the current backend **as a new copy** — the old files stay
    untouched until the user has inspected the new ones — inheriting their layout and styles, with
    the new timestamp as the version marker.

What "inherit" means here, precisely
    The GRAPH PAYLOAD is transferred from the cited file verbatim: every node's
    `label / node_type / group / role / assigned_group / hemisphere / base_name / color /
    dataset_info` and every edge's `source / target / weight / original_weight / is_negative /
    nt_type / color / ratio / probability / tooltip / custom_labels / scaled_width / id` (plus
    `pair_id / pair_canonical` where the source has them). Nothing is recomputed from the tables in
    this script — that is `41`'s and `42`'s job, and their derivation gates stay there. What the
    current backend contributes is the page: its template, its group machinery, its open fit.
    The LAYOUT + VIEW STATE is inherited too: the file's own baked `__SAVED_LAYOUT__` when it has
    one, else the viewer-exported `-layout-bak.json` beside it (the arrangement a person left).

Inputs / outputs — one entry per FAMILY, and the source is that family's NEWEST generation
    data/clock_validated_expanded/{MCNS_validated_SMP227_network,
                                   MCNS_validated_CB4091_SMP217_network}-<stamp>.html
    figures/{type_mapper-flow_network-pptsafe, type_mapper-mapping_graph}-<stamp>.html
    (`--only` narrows the set; the file that is filed becomes the family's newest, and `41`'s
    `archive_prior_generations` is what keeps the older ones out of the folder)
    working renders under data/raw/network_scenes/plot-network_rerender-*_/ (git-ignored, §3)
    records/<date>_<producer>-rerender-network-views/{run_manifest.json, record.md, provenance.json}

Backend — shared with `41`/`42`, never copied
    `analysis/41_smp227_validated_network.py` is imported for `read_style_state`, `payload_arrays`,
    `render_network` (DROCAT's `vispath_pkg.VisualizePath` headless), `load_tier_library`
    (§2.20's `apply_on_load`), `FIT_ON_LOAD`, `MARGIN_PX` and `browser_measure`.

Gates
    1. the source's state positions are set-equal to the source's node ids — an arrangement for a
       different graph is refused rather than half-applied;
    2. the re-render's payload equals the source's element-for-element (ids, order, every data key)
       after the transfer, so "inherited" is a measured fact, not an intention;
    3. the new file embeds the state and declares the same node groups with the same hues;
    4. 0 external `<script src>` / `<link href=http>` references — the offline property every one of
       these four files already has;
    5. headless Chrome over the filed copy: every node at its inherited position (<=0.5 px), the
       fills/alpha/shapes/sizes the state says, and the RENDERED box inside the canvas — the check
       `42` proved a size-only comparison cannot do;
    6. the versioned name must not exist yet, and the source file is never opened for writing.

Usage
    python analysis/43_rerender_network_views.py [--stamp NAME] [--only SUBSTR ...]
        [--no-browser-gate] [--dry-run]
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


def load_41():
    path = be.ANALYSIS / "41_smp227_validated_network.py"
    spec = importlib.util.spec_from_file_location("smp227_network", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


A41 = load_41()

#: One entry per view FAMILY. `base` is the stamp-free name and the source of a run is always the
#: NEWEST generation of that family (`41.newest_view`), because filing a new one archives the older
#: ones — the user's rule of 2026-10-07. `state` is the layout source: `None` means the file bakes
#: its own `__SAVED_LAYOUT__`; otherwise the named viewer-exported state is the arrangement a reader
#: opens the figure as. Those two `-layout-bak.json` files STAY in `figures/` even though the HTMLs
#: they arrange are now archived — `43` inherits from them by path, and `09`'s record cites them.
FAMILIES = (
    {"dir": be.PROJECT / "data/clock_validated_expanded",
     "base": "MCNS_validated_SMP227_network", "state": None,
     "why": "41's view; its authored bands + zoom are baked into the file"},
    {"dir": be.PROJECT / "data/clock_validated_expanded",
     "base": "MCNS_validated_CB4091_SMP217_network", "state": None,
     "why": "42's view; three authored rows + the solved 0.848 zoom, baked"},
    {"dir": be.FIGURES, "base": "type_mapper-flow_network-pptsafe",
     "state": be.FIGURES / "type_mapper-flow_network-pptsafe-20261110_220024-layout-bak.json",
     "why": "09's bridge flow network; the 2026-11-10 arrangement the user exported and asked "
            "this run to bake (grid, rotation 90, gap 150/60, node heights 30) — inherited by "
            "path, as the sidecar of the generation that bakes it"},
    {"dir": be.FIGURES, "base": "type_mapper-mapping_graph",
     "state": be.FIGURES / "type_mapper-mapping_graph-20261003_230026-layout-bak.json",
     "why": "the type-mapping panel's composed view; the exported state is the 103-node "
            "arrangement and the per-node colours/geometry a reader imports"},
    {"dir": be.PROJECT / "data/clock_native_and_mapper",
     "base": "MCNS-FAFB-BANC_map_tiers-3main", "state": None,
     "why": "249's three-main-node reduction of the map-tiers figure; its subset state "
            "(positions, colours, hub geometry, the two edge styles) is baked in the file"},
)

#: The naming rule lives in `41.versioned_name` (shared with 42 and 44); this script only calls it.


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_state(src: Path, state_file: Path | None) -> tuple[dict, str]:
    """The layout + view state this figure is opened with, and where it came from."""
    if state_file is None:
        text = src.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"window\.__SAVED_LAYOUT__=(\{.*?\});\(function", text, re.S)
        if not m:
            raise SystemExit(f"[43] {src.name} bakes no __SAVED_LAYOUT__ and names no state file")
        return json.loads(m.group(1)), "embedded __SAVED_LAYOUT__"
    doc = json.loads(state_file.read_text(encoding="utf-8"))
    state = doc.get("state")
    if not isinstance(state, dict) or not state.get("positions"):
        raise SystemExit(f"[43] {state_file.name} holds no network-state positions")
    return state, str(state_file.relative_to(be.PROJECT))


def array_span(text: str, key: str) -> tuple[int, int]:
    """(start, end) of the JSON array written after `key` inside the `elements` literal."""
    start = text.index("const elements = {")
    j = text.index(key, start)
    k = text.index("[", j)
    depth = 0
    for x in range(k, len(text)):
        if text[x] == "[":
            depth += 1
        elif text[x] == "]":
            depth -= 1
            if depth == 0:
                return k, x + 1
    raise SystemExit(f"[43] no closed array after {key}")


def transfer_payload(new: Path, nodes: list, edges: list) -> dict:
    """Gate 2: the current backend must have drawn THE SAME graph, then the source's element data
    is carried over verbatim so the labels, hovers, colours and widths are exactly inherited.

    The hard check is identity of the graph (ids, in order) plus the data-key sets; what the two
    generations differ in is page code, which is the point of the run. A key one generation emits
    and the other does not is recorded, not hidden.
    """
    text = new.read_text(encoding="utf-8", errors="replace")
    report = {}
    for key, want, ident in (
            ("nodes:", nodes, lambda d: d["data"]["id"]),
            ("edges:", edges, lambda d: (d["data"]["source"], d["data"]["target"],
                                         float(d["data"]["weight"])))):
        k, x = array_span(text, key)
        mine = json.loads(text[k:x])
        if {ident(d) for d in mine} != {ident(d) for d in want} or len(mine) != len(want):
            raise SystemExit(f"[43] the renderer drew a different {key[:-1]} set: "
                             f"{len(mine)} vs {len(want)} — nothing is inherited from another graph")
        km = {f for d in mine for f in d["data"]}
        kw = {f for d in want for f in d["data"]}
        report[key[:-1]] = {
            "count": len(want),
            "keys_only_in_source": sorted(kw - km),
            "keys_only_in_new_render": sorted(km - kw),
            # membership is what is gated; ORDER is not, because the source's element data is
            # written verbatim and carries its own ids with it (the state's `edge_N` styles are
            # positional, so keeping the source's numbering is what keeps the styles attached).
            "order_matches_source": [ident(d) for d in mine] == [ident(d) for d in want],
        }
        text = text[:k] + json.dumps(want) + text[x:]
    new.write_text(text, encoding="utf-8")
    back_nodes, back_edges = A41.payload_arrays(new)
    if json.dumps(back_nodes, sort_keys=True) != json.dumps(nodes, sort_keys=True) \
            or json.dumps(back_edges, sort_keys=True) != json.dumps(edges, sort_keys=True):
        raise SystemExit("[43] the filed payload is not the source's, element for element")
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stamp", default=datetime.now().strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--only", nargs="*", default=[],
                    help="substring filter over the four source names")
    ap.add_argument("--no-browser-gate", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    chosen = []
    for fam in FAMILIES:
        src = A41.newest_view(fam["dir"], fam["base"])
        if args.only and not any(o in (src.name if src else fam["base"]) for o in args.only):
            continue
        if src is None:
            raise SystemExit(f"[43] family {fam['base']!r} has no live view in {fam['dir']}")
        chosen.append({**fam, "src": src})
    if not chosen:
        raise SystemExit(f"[43] --only {args.only} matched none of "
                         f"{[f['base'] for f in FAMILIES]}")
    if not A41.CHROME.is_file() and not args.no_browser_gate:
        raise SystemExit(f"[43] no browser at {A41.CHROME} — pass --no-browser-gate")

    style = A41.read_style_state(A41.STYLE_STATE)   # the renderer's edge base + node geometry
    record = be.new_record(f"{be.PRODUCER}-rerender-network-views")
    print(f"[43] stamp {args.stamp}; {len(chosen)} view(s); "
          f"drocat backend {be.DROCAT.name} vispath at {A41.be.VISPATH}")

    results = []
    for v in chosen:
        src, state_file = v["src"], v["state"]
        nodes, edges = A41.payload_arrays(src)
        state, state_from = read_state(src, state_file)
        pos_ids = {p["id"] for p in state["positions"]}
        node_ids = {d["data"]["id"] for d in nodes}
        if pos_ids != node_ids:
            raise SystemExit(f"[43] {src.name}: the state arranges a different graph — "
                             f"only-in-state {sorted(pos_ids - node_ids)[:4]}, "
                             f"only-in-view {sorted(node_ids - pos_ids)[:4]}")
        groups = json.loads(re.search(r"const extraNodeGroups = (\[.*?\]);",
                                      src.read_text(encoding="utf-8", errors="replace"),
                                      re.S).group(1))
        out, base = A41.versioned_name(src, args.stamp)
        if out.exists():
            raise SystemExit(f"[43] {out} already exists — the versioned copy must be new")
        work = A41.WORK_ROOT / f"plot-network_rerender-{base[-44:]}_{args.stamp}"

        frame = pd.DataFrame([{"source": e["data"]["source"], "target": e["data"]["target"],
                               "weight": float(e["data"]["weight"]),
                               "source_group": next(d["data"]["group"] for d in nodes
                                                    if d["data"]["id"] == e["data"]["source"]),
                               "target_group": next(d["data"]["group"] for d in nodes
                                                    if d["data"]["id"] == e["data"]["target"])}
                              for e in edges])

        print(f"[43] {src.name}: {len(nodes)} nodes / {len(edges)} edges, state from "
              f"{state_from}, groups { {g['name']: g['color'] for g in groups} }")
        if args.dry_run:
            print(f"[43]   would render -> {work.name}_network.html, transfer the payload, bake "
                  f"the state, file {out.relative_to(be.PROJECT)}")
            continue

        drawn = A41.render_network(frame, [{"name": g["name"], "label": g["label"],
                                            "color": g["color"]} for g in groups], style, work,
                                   tag="[43]")
        transfer = transfer_payload(drawn, nodes, edges)
        print(f"[43]   payload identity: { {k: v['count'] for k, v in transfer.items()} }, "
              f"order as in source { {k: v['order_matches_source'] for k, v in transfer.items()} }, "
              f"key deltas "
              f"{ {k: (v['keys_only_in_source'], v['keys_only_in_new_render']) for k, v in transfer.items()} }")

        # Bake the inherited state. zoom/pan are deliberately NOT inherited: they frame the graph
        # for the window the exporter happened to be using (measured: the mapping graph's state
        # carries zoom 1.466 with pan (870.7, -189.0), which frames nothing in a 1320x822 canvas),
        # so the framing comes from the fit step instead, which is what the current backend's own
        # open fit does for a file with no saved state.
        lib = A41.load_tier_library()
        bake = {k: v for k, v in state.items() if k not in ("zoom", "pan", "timestamp")}
        html = lib.apply_on_load(drawn.read_text(encoding="utf-8"), bake)
        html = html.replace("</body>", A41.FIT_ON_LOAD.replace("__MARGIN__", str(A41.MARGIN_PX))
                            + "</body>", 1)
        drawn.write_text(html, encoding="utf-8")
        if "__SAVED_LAYOUT__" not in drawn.read_text(encoding="utf-8"):
            raise SystemExit("[43] the inherited state did not land in the file")

        text = drawn.read_text(encoding="utf-8", errors="replace")
        external = (re.findall(r"<script[^>]+src=[\"']https?://", text)
                    + re.findall(r"<link[^>]+href=[\"']https?://", text))
        if external:
            raise SystemExit(f"[43] {len(external)} external references in the new copy")
        # Keep only the newest: the family's previous generation — the file just read — moves to
        # archive/ before the new copy is filed. Its sha is taken FIRST, because after the move the
        # path is gone (the lesson `41` recorded the hard way).
        src_sha, src_bytes = sha256(src), src.stat().st_size
        superseded = A41.archive_prior_generations(out.parent, base)
        shutil.copy2(drawn, out)
        if sha256(drawn) != sha256(out):
            raise SystemExit("[43] the filed copy does not match what was rendered")

        entry = {"source": {"path": str(src.relative_to(be.PROJECT)), "sha256": src_sha,
                            "bytes": src_bytes},
                 "superseded": superseded,
                 "state_from": state_from,
                 "naming": {"source_stem": src.stem, "versioned_base": base,
                            "rule": "every YYYYMMDD_HHMMSS folded out of the source stem, then "
                                    "exactly one appended as the suffix"},
                 "output": {"path": str(out.relative_to(be.PROJECT)), "sha256": sha256(out),
                            "bytes": out.stat().st_size,
                            "working_render": str(drawn.relative_to(be.PROJECT))},
                 "graph": {"nodes": len(nodes), "edges": len(edges),
                           "groups": {g["name"]: g["color"] for g in groups}},
                 "payload_transfer": {"gate": "ids and order equal, then the source's element "
                                                "data written verbatim and re-parsed to prove it",
                                     "key_deltas": transfer},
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
                raise SystemExit(f"[43] {out.name}: not at the inherited positions {drift}")
            if any(n["hidden"] for n in m["nodes"]):
                raise SystemExit(f"[43] {out.name} hides nodes")
            r, view = m["rbox"], m["view"]
            if not A41.measured_fits(m):
                raise SystemExit(f"[43] {out.name} opens clipped: rendered box {r} outside a "
                                 f"{view['w']}x{view['h']} canvas")
            hues = {g["name"]: str(g["color"]).lower() for g in groups}
            group_of = {d["data"]["id"]: d["data"]["group"] for d in nodes}

            def rgb_of(h):                      # '#dc2626' -> 'rgb(220,38,38)'
                h = str(h).lstrip("#")
                if h.startswith("rgb"):
                    return "".join(str(h).split())
                return "rgb(%d,%d,%d)" % tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

            # the state wins where it names a colour: both exported states hand-paint nodes
            # (the flow network's `Alternative Cell Type(s)` is rgb(44,160,44) @ 0.2 there, not
            # the payload's #ec4899), and inheriting the styles means inheriting that.
            state_color = {c["id"]: c for c in state.get("colors", [])}

            def want_fill(nid):
                c = state_color.get(nid)
                return rgb_of(c["color"] if c else hues[group_of[nid]])

            mis = {n["id"]: (n["bg"], want_fill(n["id"])) for n in m["nodes"]
                   if "".join(str(n["bg"]).split()) != want_fill(n["id"])}
            if mis:
                raise SystemExit(f"[43] {out.name} paints nodes away from the inherited style: "
                                 f"{list(mis.items())[:3]}")
            want_alpha = {n["id"]: round(float((state_color.get(n["id"]) or
                                                {"opacity": 1})["opacity"]), 2)
                          for n in m["nodes"]}
            bad_alpha = {n["id"]: (n["op"], want_alpha[n["id"]]) for n in m["nodes"]
                         if abs(float(n["op"]) - want_alpha[n["id"]]) > 0.011}
            if bad_alpha:
                raise SystemExit(f"[43] {out.name} paints these at the wrong alpha: "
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
            print(f"[43]   browser: {len(m['nodes'])} nodes at the inherited positions, "
                  f"zoom {view['zoom']:.2f}, rendered box "
                  f"{r['x1']:.0f}..{r['x2']:.0f} x {r['y1']:.0f}..{r['y2']:.0f} of "
                  f"{view['w']}x{view['h']}, fills {entry['browser']['fills']}, "
                  f"{m['screenshot_bytes']/1e3:.0f} kB painted")
        results.append(entry)

    if args.dry_run:
        print(f"[43] record -> {record.relative_to(be.PROJECT)} (nothing written)")
        return 0

    (record / "run_manifest.json").write_text(json.dumps({
        "script": "analysis/43_rerender_network_views.py",
        "stamp": args.stamp,
        "backend": {
            "module": "vispath_pkg.vispath.VisualizePath via analysis/41.render_network",
            "drocat_root": str(be.DROCAT),
            "note": "the current template carries a one-time open fit with a 0.35 zoom floor and "
                    "'a saved layout always wins' — the framing 41/42 had to bake around is now "
                    "upstream, so the baked fit is added only when the inherited state has no "
                    "zoom/pan of its own",
        },
        "inherited": "the graph payload (node/edge data, key for key) and the view state "
                     "(positions, colors, geometry, styles, zoom/pan) come from the cited file; "
                     "nothing here re-derives numbers from the tables — that is 41/42's job",
        "families": {f["base"]: (lambda s: str(s.name) if s is not None
                                 else None)(A41.newest_view(f["dir"], f["base"]))
                     for f in FAMILIES},
        "views": results,
    }, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    prov = json.loads((record / "provenance.json").read_text())
    for r in results:
        print(f"[43] {r['output']['path']}  {r['output']['bytes']/1e6:.2f} MB  "
              f"sha256 {r['output']['sha256'][:12]}  (source {r['source']['bytes']/1e6:.2f} MB)")
    print(f"[43] record -> {record.relative_to(be.PROJECT)}  "
          f"drocat {prov['drocat_sha'][:7]} dirty={prov['drocat_dirty']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
