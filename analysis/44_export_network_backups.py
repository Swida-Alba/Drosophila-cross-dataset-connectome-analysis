#!/usr/bin/env python
"""44 — export a LAYOUT and a GRAPH backup for each live network view, through the viewer's own buttons.

Question
    The four live views (`43`'s generation) are self-contained HTML, but a backup that cannot be
    re-opened as a graph is a file, not a copy. The user asked for the two exports the Net-Viz
    viewer itself offers — the **Export Layout** button (`exportLayout()`, the `network-state` v2
    JSON: positions + colors/alpha + groups + filters + toggles + style controls, with the legacy
    `layout` map for older builds) and the **Export Graph** button (`exportGraph()`, the full
    node/edge data + positions + classes + applied styles + the current settings) — produced by
    those exact page functions, then verified.

How the buttons are driven (no DROCAT code is edited, nothing is re-implemented)
    The view is opened in headless Chrome with a harness that
      * replaces `URL.createObjectURL` with a capture and `HTMLAnchorElement.prototype.click` with
        a no-op, so the handler runs unchanged and its Blob is read back through the document title;
      * waits until the baked state has landed (`cy` exists and every node sits at the authored
        position) before calling `exportLayout()` and `exportGraph()` — an export of a half-applied
        view would be a bad backup;
      * then, in a SECOND pass, the exported state is applied to the view's SOURCE file (a page that
        opens without that arrangement) and the resulting positions/fills are measured: the backup
        must restore the figure, not merely describe it.

Inputs
    `figures/type_mapper-{flow_network-pptsafe, mapping_graph}-<stamp>.html`
    `data/clock_validated_expanded/MCNS_validated_{SMP227, CB4091_SMP217}_network-<stamp>.html`
    (the four live copies `43` filed; `--view` narrows the set)

Outputs (beside each view, named after it, following the `-layout-bak.json` convention `09` set)
    `<view stem>-layout-bak.json`   the Export Layout bytes, verbatim
    `<view stem>-graph.json`        the Export Graph bytes, verbatim
    `records/<date>_<producer>-network-view-backups/{backup_manifest.json, record.md,
        provenance.json}`

Gates
    1. the layout parses as `version 2.0` / `type network-state`, and its `state.positions` ids are
       set-equal to the view's nodes; `metadata.nodeCount` equals that count;
    2. the legacy `layout` map agrees with `state.positions` for EVERY node (the invariant `09`
       measured on the 09-28 pair — an old build must read the same arrangement);
    3. the graph export's node ids equal the view's, its edge `(source,target,weight)` multiset
       equals the view's, and every node's exported `background-color` equals what the view paints;
    4. RESTORE: applying the exported state to the source view reproduces the exported positions
       within 0.5 px and its colours exactly — measured in the browser, not assumed from the JSON;
    5. the two files are written verbatim from the captured bytes and re-hashed (the manifest cites
       the sha of what the button produced, not of a re-serialization).

Usage
    python analysis/44_export_network_backups.py [--view SUBSTR ...] [--no-restore-gate] [--dry-run]
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

LIVE_STAMP = "20261007_173315"
VIEWS = (
    {"src": be.PROJECT / f"data/clock_validated_expanded/MCNS_validated_SMP227_network-{LIVE_STAMP}.html",
     "restore_on": be.PROJECT / "data/clock_validated_expanded/MCNS_validated_SMP227_network.html"},
    {"src": be.PROJECT / f"data/clock_validated_expanded/MCNS_validated_CB4091_SMP217_network-{LIVE_STAMP}.html",
     "restore_on": be.PROJECT / "data/clock_validated_expanded/MCNS_validated_CB4091_SMP217_network.html"},
    {"src": be.FIGURES / f"type_mapper-flow_network-pptsafe-{LIVE_STAMP}.html",
     "restore_on": be.FIGURES / "type_mapper-flow_network-20260928_113705-pptsafe.html"},
    {"src": be.FIGURES / f"type_mapper-mapping_graph-{LIVE_STAMP}.html",
     "restore_on": be.FIGURES / "type_mapper-mapping_graph-20261003_230026.html"},
)

CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

CAPTURE = """
<script>
window.__CAP = [];
(function(){
  const orig = URL.createObjectURL.bind(URL);
  URL.createObjectURL = function(b){
    try { b.text().then(t => { window.__CAP.push(t); }); } catch(e) { window.__CAP_ERROR = String(e); }
    return 'data:application/json,';
  };
  HTMLAnchorElement.prototype.click = function(){};
})();
(function(){
  var tries = 0;
  var t = setInterval(function(){
    tries++;
    try {
      if (typeof cy === 'undefined' || typeof exportLayout !== 'function'
          || typeof exportGraph !== 'function' || !window.__SAVED_LAYOUT__) {
        if (tries > 200) { clearInterval(t); document.title = 'PROBEERR:never ready'; }
        return;
      }
      var ps = window.__SAVED_LAYOUT__.positions || [];
      if (cy.nodes().length !== ps.length) { if (tries > 200) { clearInterval(t);
          document.title = 'PROBEERR:node count ' + cy.nodes().length; } return; }
      for (var i = 0; i < ps.length; i++) {
        var nd = cy.getElementById(ps[i].id);
        if (!nd.length || Math.abs(nd.position().x - ps[i].position.x) > 0.5
            || Math.abs(nd.position().y - ps[i].position.y) > 0.5) {
          if (tries > 200) { clearInterval(t);
            document.title = 'PROBEERR:positions not landed'; } return; }
      }
      clearInterval(t);
      exportLayout();                       // the Export Layout button's own handler
      exportGraph();                        // the Export Graph button's own handler
      setTimeout(function(){
        try {
          var out = {layout: window.__CAP[0], graph: window.__CAP[1], n: window.__CAP.length,
                     err: window.__CAP_ERROR || null};
          document.title = 'PROBE:' + btoa(unescape(encodeURIComponent(JSON.stringify(out))));
        } catch(e){ document.title = 'PROBEERR:' + e.message; }
      }, 400);
    } catch(e){ document.title = 'PROBEERR:' + e.message; clearInterval(t); }
  }, 100);
})();
</script>
</body>"""

RESTORE = """
<script>
window.__STATE = __STATE_JSON__;
(function(){
  var tries = 0;
  var t = setInterval(function(){
    tries++;
    try {
      if (typeof cy === 'undefined' || typeof applyNetworkState !== 'function') {
        if (tries > 200) { clearInterval(t); document.title = 'PROBEERR:viewer never ready'; }
        return; }
      clearInterval(t);
      applyNetworkState(window.__STATE);
      setTimeout(function(){
        try {
          var out = {nodes: cy.nodes().map(n => ({id: n.id(), x: n.position().x,
              y: n.position().y, bg: n.style('background-color'),
              op: n.style('background-opacity'), shape: n.style('shape'),
              w: n.style('width'), h: n.style('height')})),
            edges: cy.edges().map(e => ({id: e.id(), color: e.style('line-color'),
              op: e.style('line-opacity')}))};
          document.title = 'PROBE:' + btoa(unescape(encodeURIComponent(JSON.stringify(out))));
        } catch(e){ document.title = 'PROBEERR:' + e.message; }
      }, 1200);
    } catch(e){ document.title = 'PROBEERR:' + e.message; clearInterval(t); }
  }, 100);
})();
</script>
</body>"""


def load_41():
    path = be.ANALYSIS / "41_smp227_validated_network.py"
    spec = importlib.util.spec_from_file_location("smp227_network", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


A41 = load_41()


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def run_chrome(html: Path, wait_ms: int = 9000) -> dict:
    """Open one page in headless Chrome and read the probe's answer out of the title."""
    with tempfile.TemporaryDirectory() as td:
        shot = Path(td) / "s.png"
        subprocess.run([str(CHROME), "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        "--window-size=1600,1000", f"--virtual-time-budget={wait_ms}",
                        f"--screenshot={shot}", str(html)], check=False, capture_output=True)
        run = subprocess.run([str(CHROME), "--headless=new", "--disable-gpu",
                              "--window-size=1600,1000", f"--virtual-time-budget={wait_ms}",
                              "--dump-dom", str(html)], check=False, capture_output=True,
                             text=True)
    m = re.search(r"<title>PROBE:?([^<]*)</title>", run.stdout)
    if not m:
        raise SystemExit(f"[44] {html.name}: the probe never reported — the page did not reach "
                         "the harness")
    raw = m.group(1).strip()
    if raw.startswith("ERR") or not raw:
        raise SystemExit(f"[44] {html.name}: probe failed: {raw[:200]}")
    return json.loads(base64.b64decode(raw).decode("utf-8"))


def harness(view: Path, script: str, state: dict | None = None) -> dict:
    with tempfile.TemporaryDirectory() as td:
        h = Path(td) / "harness.html"
        text = view.read_text(encoding="utf-8", errors="replace")
        if state is not None:
            body = json.dumps(state).replace("<", "\\u003c").replace(">", "\\u003e")
            script = script.replace("__STATE_JSON__", body)
        h.write_text(text.replace("</body>", script, 1), encoding="utf-8")
        return run_chrome(h)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--view", nargs="*", default=[], help="substring filter over the live views")
    ap.add_argument("--no-restore-gate", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    chosen = [v for v in VIEWS if not args.view
              or any(s in v["src"].name for s in args.view)]
    if not chosen:
        raise SystemExit(f"[44] --view {args.view} matched none of "
                         f"{[v['src'].name for v in VIEWS]}")
    if not CHROME.is_file():
        raise SystemExit(f"[44] no browser at {CHROME}")
    record = be.new_record(f"{be.PRODUCER}-network-view-backups")
    entries = []

    for v in chosen:
        view, restore_on = v["src"], v["restore_on"]
        if not view.is_file():
            raise SystemExit(f"[44] no live view at {view}")
        nodes, edges = A41.payload_arrays(view)
        node_ids = [d["data"]["id"] for d in nodes]
        lay_out = view.parent / f"{view.stem}-layout-bak.json"
        graph_out = view.parent / f"{view.stem}-graph.json"
        print(f"[44] {view.name}: {len(node_ids)} nodes / {len(edges)} edges")
        if args.dry_run:
            print(f"[44]   would write {lay_out.name} and {graph_out.name}, then restore-check "
                  f"{restore_on.name}")
            continue

        cap = harness(view, CAPTURE)
        if int(cap.get("n") or 0) != 2 or cap.get("err"):
            raise SystemExit(f"[44] {view.name}: expected two exports, got n={cap.get('n')} "
                             f"err={cap.get('err')}")
        lay_bytes = cap["layout"].encode("utf-8")
        graph_bytes = cap["graph"].encode("utf-8")
        layout = json.loads(cap["layout"])
        graph = json.loads(cap["graph"])

        # gate 1/2: the layout is a v2 network-state whose two position forms agree
        if layout.get("version") != "2.0" or layout.get("type") != "network-state":
            raise SystemExit(f"[44] {view.name}: Export Layout produced "
                             f"{layout.get('version')}/{layout.get('type')}, not a v2 "
                             "network-state")
        pos = {p["id"]: p["position"] for p in layout["state"]["positions"]}
        if set(pos) != set(node_ids):
            raise SystemExit(f"[44] {view.name}: the layout arranges a different node set "
                             f"({len(pos)} vs {len(node_ids)})")
        if layout["metadata"].get("nodeCount") != len(node_ids):
            raise SystemExit(f"[44] {view.name}: metadata.nodeCount "
                             f"{layout['metadata'].get('nodeCount')} != {len(node_ids)}")
        legacy = layout.get("layout") or {}
        off = {k: (legacy.get(k), pos[k]) for k in pos
               if legacy.get(k) is None or abs(legacy[k]["x"] - pos[k]["x"]) > 1e-9
               or abs(legacy[k]["y"] - pos[k]["y"]) > 1e-9}
        if off:
            raise SystemExit(f"[44] {view.name}: the legacy `layout` map disagrees with "
                             f"state.positions for {list(off)[:4]}")

        # gate 3: the graph export is THIS graph, with the styles the view paints
        gnodes = {n["data"]["id"]: n for n in graph["nodes"]}
        if set(gnodes) != set(node_ids):
            raise SystemExit(f"[44] {view.name}: graph export node set differs "
                             f"({len(gnodes)} vs {len(node_ids)})")
        want_pairs = sorted((e["data"]["source"], e["data"]["target"], float(e["data"]["weight"]))
                            for e in edges)
        got_pairs = sorted((e["data"]["source"], e["data"]["target"], float(e["data"]["weight"]))
                           for e in graph["edges"])
        if want_pairs != got_pairs:
            raise SystemExit(f"[44] {view.name}: graph export edges differ "
                             f"({len(got_pairs)} vs {len(want_pairs)})")
        state_colors = {c["id"]: c for c in layout["state"].get("colors", [])}
        bad_color = {i: (str(gnodes[i]["style"].get("background-color")),
                         state_colors[i]["color"] if i in state_colors else None)
                     for i in gnodes
                     if i in state_colors and "".join(
                         str(gnodes[i]["style"].get("background-color")).split())
                     != "".join(str(state_colors[i]["color"]).split())}
        if bad_color:
            raise SystemExit(f"[44] {view.name}: the graph export disagrees with the state's "
                             f"colours: {list(bad_color.items())[:3]}")

        lay_out.write_bytes(lay_bytes)
        graph_out.write_bytes(graph_bytes)
        if sha256_bytes(lay_out.read_bytes()) != sha256_bytes(lay_bytes) or \
                sha256_bytes(graph_out.read_bytes()) != sha256_bytes(graph_bytes):
            raise SystemExit(f"[44] {view.name}: a backup file does not hash to the exported bytes")
        print(f"[44]   wrote {lay_out.name} ({len(lay_bytes)/1e3:.1f} kB) and "
              f"{graph_out.name} ({len(graph_bytes)/1e3:.1f} kB), both re-hashed")

        entry = {"view": str(view.relative_to(be.PROJECT)),
                 "view_sha256": sha256_bytes(view.read_bytes()),
                 "graph": {"nodes": len(node_ids), "edges": len(edges)},
                 "layout": {"path": str(lay_out.relative_to(be.PROJECT)),
                            "bytes": len(lay_bytes), "sha256": sha256_bytes(lay_bytes),
                            "timestamp": layout.get("timestamp"),
                            "state_members": sorted(layout["state"]),
                            "legacy_layout_agrees_with_state_positions": True,
                            "node_count_metadata": layout["metadata"].get("nodeCount")},
                 "graph_export": {"path": str(graph_out.relative_to(be.PROJECT)),
                                  "bytes": len(graph_bytes), "sha256": sha256_bytes(graph_bytes),
                                  "keys": sorted(graph),
                                  "probability_suspended": not any(
                                      "probability" in e["data"] for e in graph["edges"])}}

        if not args.no_restore_gate:
            back = harness(restore_on, RESTORE, state=layout["state"])
            got = {n["id"]: n for n in back["nodes"]}
            drift = {i: (round(got[i]["x"], 2), round(got[i]["y"], 2), pos[i]["x"], pos[i]["y"])
                     for i in pos if i not in got
                     or abs(got[i]["x"] - pos[i]["x"]) > 0.5
                     or abs(got[i]["y"] - pos[i]["y"]) > 0.5}
            if drift:
                raise SystemExit(f"[44] the backup does NOT restore {restore_on.name}: positions "
                                 f"off for {list(drift.items())[:3]}")
            mis = {i: (got[i]["bg"], state_colors[i]["color"]) for i in pos
                   if i in state_colors
                   and "".join(str(got[i]["bg"]).split())
                   != "".join(str(state_colors[i]["color"]).split())}
            if mis:
                raise SystemExit(f"[44] the backup restores {restore_on.name} but not its "
                                 f"colours: {list(mis.items())[:3]}")
            entry["restore_gate"] = {
                "applied_to": str(restore_on.relative_to(be.PROJECT)),
                "max_position_drift_px": 0.5, "colours_equal": True,
                "shapes": sorted({n["shape"] for n in back["nodes"]}),
                "sizes": sorted({(n["w"], n["h"]) for n in back["nodes"]}),
                "edge_styles": sorted({(e["color"], e["op"]) for e in back["edges"]})}
            print(f"[44]   restore gate: applying the exported state to {restore_on.name} put "
                  f"all {len(pos)} nodes back within 0.5 px, same colours, shapes "
                  f"{entry['restore_gate']['shapes']}, sizes {entry['restore_gate']['sizes']}")
        entries.append(entry)

    if args.dry_run:
        print(f"[44] record -> {record.relative_to(be.PROJECT)} (nothing written)")
        return 0
    (record / "backup_manifest.json").write_text(json.dumps({
        "script": "analysis/44_export_network_backups.py",
        "producers": {"layout": "the view's own exportLayout() (Export Layout button)",
                      "graph": "the view's own exportGraph() (Export Graph button)",
                      "driving": "headless Chrome over a temp harness copy; "
                                 "URL.createObjectURL captured, anchor click stubbed"},
        "live_generation": LIVE_STAMP,
        "backups": entries,
    }, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    prov = json.loads((record / "provenance.json").read_text())
    print(f"[44] record -> {record.relative_to(be.PROJECT)}  "
          f"drocat {prov['drocat_sha'][:7]} dirty={prov['drocat_dirty']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
