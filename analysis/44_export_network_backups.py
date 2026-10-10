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

#: One entry per view FAMILY; the live view is its newest generation (`41.newest_view`), since
#: `43`/`41`/`42` archive the older ones when a new stamp is filed.
FAMILIES = (
    # `49`'s merged view REPLACED two families on 2026-10-09: `41`'s SMP227 view and `47`'s
    # double-claim view retired with their backups, and their single successor draws both
    # populations on one row. Their edge LISTS stay live, because `45`'s deck blocks and `48`'s
    # cross-checks read those files and neither reads a view — measured before the retirement.
    # The base is 5thsLNv-first, which is the order `48`'s type-level sibling uses and the order the
    # row itself draws; the merged view's own first generation carried the opposite order and
    # retired with its backup when the names were corrected the same day.
    {"dir": be.PROJECT / "data/clock_validated_expanded",
     "base": "MCNS_validated_5thsLNv_LNd6_SMP227_network"},
    {"dir": be.PROJECT / "data/clock_validated_expanded",
     "base": "MCNS_validated_CB4091_SMP217_network"},
    # `46`'s BANC view joined the family on 2026-10-08: the user's rule is that every live view has
    # ONE layout backup, so a fifth view is added HERE rather than backed up by its own script —
    # a backup path that lives in two places is how one view ends up with two.
    {"dir": be.PROJECT / "data/clock_validated_expanded",
     "base": "BANC_validated_unmatched22_network"},
    # `51`'s view joined on 2026-10-09 as three nodes and two arrows, and became five nodes and three
    # arrows on 2026-10-10 when SMP217's type-level route was added beside SMP540's — which is also
    # when the figure's INK started carrying a number (weights 1, 1, 6 authored as a style bypass at
    # `48`'s px-per-neuron law). It is in the table for the same reason as the rest: the rule is one
    # backup per LIVE view and the rule lives here, so a figure of one neuron gets a backup too
    # rather than a special case — and `44`'s restore gate is the only proof that a 3-node arrangement
    # can be put back from the exported state alone. The rename means the predecessor base is gone:
    # `51` refuses to run while a `BANC_validated_SMP540_network-*` is still live beside it, because
    # one population cannot have two live names and a stale backup would describe a retired view.
    {"dir": be.PROJECT / "data/clock_validated_expanded",
     "base": "BANC_validated_SMP540_SMP217_network"},
    # `48`'s TWO type-level views, split on 2026-10-09 into one validation figure and one
    # expansion figure. Its backups are the ones that have to prove something beyond positions:
    # the figure's claim is its EDGE WIDTHS (a neuron count per edge, authored as a style bypass),
    # so the restore gate re-measures those too. The single mixed generation they replace retired
    # with its own backup, so the family table names only live views.
    {"dir": be.PROJECT / "data/clock_validated_expanded",
     "base": "MCNS_validated_5thsLNv_LNd6_SMP227_type_level_network"},
    {"dir": be.PROJECT / "data/clock_validated_expanded",
     "base": "MCNS_expansion_CB4091_SMP217_type_level_network"},
    {"dir": be.FIGURES, "base": "type_mapper-flow_network-pptsafe"},
    {"dir": be.FIGURES, "base": "type_mapper-mapping_graph"},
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
      __GRAPH_CALL__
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
      if (typeof cy === 'undefined' || typeof applyNetworkState !== 'function'
          || cy.nodes().length !== __N_NODES__) {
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
            edges: cy.edges().map(e => ({id: e.id(), source: e.data('source'),
              target: e.data('target'), width: e.style('width'),
              color: e.style('line-color'),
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


def strip_baked_state(html: str) -> str:
    """Everything `apply_on_load`/`FIT_ON_LOAD` inject sits between the `__SAVED_LAYOUT__` script
    and `</body>`, so cutting it returns the page to what the renderer wrote: the layout runs, but
    nothing is applied on top. The restore gate uses this so the exported state is the ONLY thing
    that can put the figure back — a page that already carries the arrangement would prove nothing.
    """
    i = html.find('<script>window.__SAVED_LAYOUT__=')
    j = html.index('</body>')
    if i < 0 or i > j:
        raise SystemExit("[44] no baked state to strip — the view is not a 41/42/43 generation?")
    return html[:i] + html[j:]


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


def harness_baked(view: Path, script: str, state: dict, pre) -> dict:
    with tempfile.TemporaryDirectory() as td:
        h = Path(td) / "harness.html"
        text = pre(view.read_text(encoding="utf-8", errors="replace"))
        body = json.dumps(state).replace("<", "\\u003c").replace(">", "\\u003e")
        h.write_text(text.replace("</body>", script.replace("__STATE_JSON__", body), 1),
                     encoding="utf-8")
        return run_chrome(h)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--view", nargs="*", default=[], help="substring filter over the live views")
    ap.add_argument("--no-restore-gate", action="store_true")
    ap.add_argument("--with-graph", action="store_true",
                    help="also run the Export Graph button and keep …-graph.json (the user keeps only the layout backup by default)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    chosen = []
    for fam in FAMILIES:
        src = A41.newest_view(fam["dir"], fam["base"])
        if src is None:
            raise SystemExit(f"[44] family {fam['base']!r} has no live view in {fam['dir']}")
        if args.view and not any(x in src.name for x in args.view):
            continue
        chosen.append({**fam, "src": src})
    if not chosen:
        raise SystemExit(f"[44] --view {args.view} matched none of {[f['base'] for f in FAMILIES]}")
    if not CHROME.is_file():
        raise SystemExit(f"[44] no browser at {CHROME}")
    record = be.new_record(f"{be.PRODUCER}-network-view-backups")
    entries = []

    for v in chosen:
        view = v["src"]
        if not view.is_file():
            raise SystemExit(f"[44] no live view at {view}")
        nodes, edges = A41.payload_arrays(view)
        node_ids = [d["data"]["id"] for d in nodes]
        lay_out = view.parent / f"{view.stem}-layout-bak.json"
        graph_out = view.parent / f"{view.stem}-graph.json"
        print(f"[44] {view.name}: {len(node_ids)} nodes / {len(edges)} edges")
        if args.dry_run:
            print(f"[44]   would write {lay_out.name}"
                  + (f" and {graph_out.name}" if args.with_graph else "")
                  + ", then restore-check it against the view with its baked state stripped")
            continue

        # The harness calls exactly the handlers this run asks for. It used to call BOTH and then
        # expect one capture, which made the layout-only default refuse every view — a gate that
        # can never pass is worse than none, and it hid the fact that the opt-in default had never
        # actually run (measured: `expected 1 export(s), got n=2` on the first real layout-only run).
        want_n = 2 if args.with_graph else 1
        script = CAPTURE.replace(
            "__GRAPH_CALL__",
            "exportGraph();                  // the Export Graph button's own handler"
            if args.with_graph else "// exportGraph not asked for: --with-graph is off")
        cap = harness(view, script)
        if int(cap.get("n") or 0) != want_n or cap.get("err"):
            raise SystemExit(f"[44] {view.name}: expected {want_n} export(s), got "
                             f"n={cap.get('n')} err={cap.get('err')}")
        lay_bytes = cap["layout"].encode("utf-8")
        layout = json.loads(cap["layout"])
        graph = json.loads(cap["graph"]) if args.with_graph else None
        graph_bytes = cap["graph"].encode("utf-8") if args.with_graph else None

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

        # Gate 3 runs only when --with-graph asked for the graph export: it used to run
        # always, so the layout-only default compared an empty graph against the view and
        # refused every view (`graph export node set differs (0 vs 48)`, measured on the
        # first real run of the opt-in path).
        # The state's colours are read outside the guard below: the RESTORE gate compares the
        # repainted fills against them, and a fill check is not part of the graph export.
        state_colors = {c["id"]: c for c in layout["state"].get("colors", [])}
        if graph is not None:
            # gate 3: the graph export is THIS graph, with the styles the view paints
            gnodes = {n["data"]["id"]: n for n in (graph["nodes"] if graph else [])}
            if set(gnodes) != set(node_ids):
                raise SystemExit(f"[44] {view.name}: graph export node set differs "
                                 f"({len(gnodes)} vs {len(node_ids)})")
            want_pairs = sorted((e["data"]["source"], e["data"]["target"], float(e["data"]["weight"]))
                                for e in edges)
            got_pairs = sorted((e["data"]["source"], e["data"]["target"], float(e["data"]["weight"]))
                               for e in (graph["edges"] if graph else []))
            if want_pairs != got_pairs:
                raise SystemExit(f"[44] {view.name}: graph export edges differ "
                                 f"({len(got_pairs)} vs {len(want_pairs)})")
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
        if sha256_bytes(lay_out.read_bytes()) != sha256_bytes(lay_bytes):
            raise SystemExit(f"[44] {view.name}: a backup file does not hash to the exported bytes")
        if graph is not None:
            graph_out.write_bytes(graph_bytes)
            if sha256_bytes(graph_out.read_bytes()) != sha256_bytes(graph_bytes):
                raise SystemExit(f"[44] {view.name}: the graph backup does not hash to the export")
            print(f"[44]   wrote {lay_out.name} ({len(lay_bytes)/1e3:.1f} kB) and "
                  f"{graph_out.name} ({len(graph_bytes)/1e3:.1f} kB), both re-hashed")
        else:
            print(f"[44]   wrote {lay_out.name} ({len(lay_bytes)/1e3:.1f} kB), re-hashed "
                  "(graph export not requested; the user keeps only the layout backup)")

        entry = {"view": str(view.relative_to(be.PROJECT)),
                 "view_sha256": sha256_bytes(view.read_bytes()),
                 "graph": {"nodes": len(node_ids), "edges": len(edges)},
                 "layout": {"path": str(lay_out.relative_to(be.PROJECT)),
                            "bytes": len(lay_bytes), "sha256": sha256_bytes(lay_bytes),
                            "timestamp": layout.get("timestamp"),
                            "state_members": sorted(layout["state"]),
                            "legacy_layout_agrees_with_state_positions": True,
                            "node_count_metadata": layout["metadata"].get("nodeCount")},
                 "graph_export": ({"path": str(graph_out.relative_to(be.PROJECT)),
                                   "bytes": len(graph_bytes),
                                   "sha256": sha256_bytes(graph_bytes),
                                   "keys": sorted(graph),
                                   "probability_suspended": not any(
                                       "probability" in e["data"] for e in graph["edges"])}
                                  if graph is not None else
                                  {"requested": False,
                                   "note": "--with-graph was off; the user keeps only the "
                                           "layout backup"})}

        if not args.no_restore_gate:
            # The restore target is the SAME view with its baked scripts removed, so only the
            # exported state can put the arrangement back. (It used to be the view's source file;
            # those are archived now, and a backup must not depend on finding them.)
            back = harness_baked(view, RESTORE.replace(
                "__N_NODES__", str(len(node_ids))), state=layout["state"],
                pre=lambda t: strip_baked_state(t))
            got = {n["id"]: n for n in back["nodes"]}
            drift = {i: (round(got[i]["x"], 2), round(got[i]["y"], 2), pos[i]["x"], pos[i]["y"])
                     for i in pos if i not in got
                     or abs(got[i]["x"] - pos[i]["x"]) > 0.5
                     or abs(got[i]["y"] - pos[i]["y"]) > 0.5}
            if drift:
                raise SystemExit(f"[44] the backup does NOT restore the view: positions off for "
                                 f"{list(drift.items())[:3]}")
            if len(got) != len(pos):
                raise SystemExit(f"[44] the restore shows {len(got)} nodes against {len(pos)}")
            mis = {i: (got[i]["bg"], state_colors[i]["color"]) for i in pos
                   if i in state_colors
                   and "".join(str(got[i]["bg"]).split())
                   != "".join(str(state_colors[i]["color"]).split())}
            if mis:
                raise SystemExit(f"[44] the backup restores the view but not its colours: "
                                 f"{list(mis.items())[:3]}")
            entry["restore_gate"] = {
                "applied_to": f"{view.name} with its baked __SAVED_LAYOUT__/fit scripts stripped",
                "max_position_drift_px": 0.5, "colours_equal": True,
                "nodes": len(got),
                "shapes": sorted({n["shape"] for n in back["nodes"]}),
                "sizes": sorted({(n["w"], n["h"]) for n in back["nodes"]}),
                "edge_styles": sorted({(e["color"], e["op"]) for e in back["edges"]})}
            # A figure whose INK is its data (`48`: width = the neuron count, authored as a
            # per-edge style bypass) is only backed up if the restore puts those widths back.
            # Positions and colours alone would certify a backup that flattens the claim.
            authored = {g["id"]: float(g["width"]) for g in (layout["state"]
                                                             .get("edgeGeometry") or [])
                        if isinstance(g, dict) and g.get("width") is not None}
            if authored:
                painted = {e["id"]: float(str(e["width"]).rstrip("px")) for e in back["edges"]}
                off = {i: (authored[i], painted.get(i)) for i in authored
                       if i not in painted or abs(painted[i] - authored[i]) > 0.05}
                if off:
                    raise SystemExit(f"[44] the backup restores the arrangement but NOT the "
                                     f"authored edge widths (edge, authored px, restored px): "
                                     f"{list(off.items())[:4]}")
                entry["restore_gate"]["edge_widths_restored"] = {
                    "edges": len(authored), "max_drift_px": 0.05,
                    "painted_px": {i: painted[i] for i in sorted(authored)}}
                print(f"[44]   ... and all {len(authored)} authored edge widths came back "
                      f"within 0.05 px")
            print(f"[44]   restore gate: the exported state alone put all {len(pos)} nodes back "
                  f"within 0.5 px, same colours, shapes {entry['restore_gate']['shapes']}, "
                  f"sizes {entry['restore_gate']['sizes']}")
        entries.append(entry)

    if args.dry_run:
        print(f"[44] record -> {record.relative_to(be.PROJECT)} (nothing written)")
        return 0
    manifest = {
        "script": "analysis/44_export_network_backups.py",
        "producers": {"layout": "the view's own exportLayout() (Export Layout button)",
                      "graph": "the view's own exportGraph() (Export Graph button)",
                      "driving": "headless Chrome over a temp harness copy; "
                                 "URL.createObjectURL captured, anchor click stubbed"},
        "live_views": sorted({Path(b["view"]).name for b in entries}),
        "backups": entries,
    }
    # A date-keyed record folder holds ONE manifest (§7), so a second pass of this topic on the
    # same day lands HERE and would replace the first pass's paper — `52`'s measured defect, and
    # `be.preserve_prior_manifest` is the repo's fix for it (this run re-exported the set the day
    # `49`'s merged view re-rendered, into the folder `51`'s backup pass had already opened).
    prior = be.preserve_prior_manifest(record, "backup_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "backup_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                                 encoding="utf-8")
    be.write_provenance(record)
    prov = json.loads((record / "provenance.json").read_text())
    print(f"[44] record -> {record.relative_to(be.PROJECT)}  "
          f"drocat {prov['drocat_sha'][:7]} dirty={prov['drocat_dirty']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
