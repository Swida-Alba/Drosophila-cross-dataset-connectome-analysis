#!/usr/bin/env python
"""239 — module summary, merged clocks, clock transmitter ignored.

Question
    A version of the merged-clock module summary (`238`) that does NOT restrict
    edges to all-ACh paths: every exact FAFB+MCNS shared module<->clock path is
    kept, so the clock's own transmitter (and the relay transmitters) are
    ignored. Non-ACh clocks therefore gain module edges instead of sitting
    isolated.

How
    Reads the full shared 1 % module paths via `203.load_shared()` and
    `203.boundary_paths()` (no ACh filter), aggregates module<->clock edges
    (weight = summed full paths, hop distribution over full paths), applies the
    same clock merge as `238` (s-CPDN3* except d1, DN1pB-E, APDN3*), and renders
    with `86.render_network`. Retained nodes reuse the saved merged-page layout;
    merged nodes sit at their members' centroid.

Inputs
    data/clock-paths-32types/modules/fm_shared_all/tables/1pct/{input,output}/
    data/clock-paths-32types/module-summary/figures/
        allACh_all_modules_summary_merged.html   (BAKED_LAYOUT only)

Outputs
    data/clock-paths-32types/module-summary/
      figures/all_modules_summary_merged_nt_ignored.html
      tables/allNTignored_merged_{edges,nodes,summary}.csv
      README.md (appended section)
    records/<date>_type_mapper-module-summary-merged-nt-ignored/
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "analysis"))
import _clock_paths_32types_support as cs32  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
sys.modules["_clock_network_support"] = cs32


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, ROOT / "analysis" / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


m86 = _load("m86", "86_merged_conserved_network.py")
m203 = _load("m203", "203_module_allACh_summary.py")
m206 = _load("m206", "206_module_allACh_combined.py")

LANE = cs32.CLOCK_PATHS / "module-summary"
TABLES, FIGS = LANE / "tables", LANE / "figures"
LAYOUT_SRC = FIGS / "allACh_all_modules_summary.html"
OUT_PAGE = FIGS / "all_modules_summary_merged_nt_ignored.html"
TAG = ""
CLOCK = set(cs32.CLOCK_TYPES)
EDGE_COLOR = "#FFA500"
IN_COLOR, OUT_COLOR, CLOCK_COLOR = "#5096e6", "#b43030", "#9CA3AF"
METRIC_COLORS = cs32.normalized_clock_colors()
MERGE_LABEL = {"s-CPDN3": "s-CPDN3 (merged)", "DN1p": "DN1pB-E",
               "APDN3": "APDN3 (merged)"}
GROUP = "All-shared (NT ignored)"


def log(*a):
    print("[239]", *a, flush=True)


def fail(msg):
    raise SystemExit(f"[239] {msg}")


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def merge_clock(t):
    if t.startswith("s-CPDN3") and t != "s-CPDN3d1":
        return MERGE_LABEL["s-CPDN3"]
    if t in {"DN1pB", "DN1pC", "DN1pD", "DN1pE"}:
        return MERGE_LABEL["DN1p"]
    if t.startswith("APDN3"):
        return MERGE_LABEL["APDN3"]
    return t


def main():
    global OUT_PAGE, TAG
    ap = argparse.ArgumentParser()
    ap.add_argument("--adj", type=float, default=0.01,
                    help="module<->clock adjusted-ratio gate (default 1 %%)")
    ap.add_argument("--tag", default="", help="variant suffix")
    args = ap.parse_args()
    TAG = f"_{args.tag}" if args.tag else ""
    OUT_PAGE = FIGS / f"all_modules_summary_merged_nt_ignored{TAG}.html"
    # Full shared boundary paths, NO transmitter filter; optional ratio gate.
    shared = m203.load_shared()
    shared = shared[shared["shared_min_ratio_adj"] >= args.adj]
    bp = m203.boundary_paths(shared)
    bp["clock_m"] = bp.clock.map(merge_clock)
    # Merge the descending DN families into one module node (as `206` does).
    bp["module"] = bp.module.map(
        lambda m: "DN" if str(m).startswith("descending_") else m)
    rows = []
    for (direction, module, cm), g in bp.groupby(
            ["direction", "module", "clock_m"], sort=True):
        hops = Counter()
        for r in g.itertuples(index=False):
            hops[int(r.n_hops)] += int(r.n_full_paths)
        hs = sorted(hops)
        label = f"{hs[0]} hops" if len(hs) == 1 else f"{hs[0]}–{hs[-1]} hops"
        source = f"IN::{module}" if direction == "input" else cm
        target = cm if direction == "input" else f"OUT::{module}"
        rows.append({
            "direction": direction, "module": module, "clock": cm,
            "source": source, "target": target,
            "weight": int(g.n_full_paths.sum()),
            "n_paths": int(g.n_full_paths.sum()),
            "hops_min": hs[0], "hops_max": hs[-1], "hops_label": label,
            "hops_short": label.replace(" hops", "h"),
            "hop_distribution": "; ".join(
                f"{h} hops: {hops[h]}" for h in hs),
            "nt_type": "unknown", "nt_consensus": "unknown",
            "nt_agreement": "ignored", "nt_votes": "transmitters ignored",
            "edge_alpha": 1.0,
            "line_style": "solid",
            "edge_group": GROUP, "class": GROUP,
            "color": EDGE_COLOR, "ratio": 0.0, "ratio_adj": 0.0,
            "merged_from": "; ".join(sorted(g.clock.unique())),
        })
    me = pd.DataFrame(rows)

    # nodes: input/output module nodes + merged clock nodes
    nrows, seen = [], set()
    for direction, pre, col in (("input", "IN::", IN_COLOR),
                                ("output", "OUT::", OUT_COLOR)):
        for module in sorted(me.loc[me.direction == direction, "module"].unique()):
            nid = f"{pre}{module}"
            if nid in seen:
                continue
            seen.add(nid)
            nrows.append({"node": nid, "role": direction, "color": col,
                          "figure": True,
                          "label": m206.MODULE_LABELS.get(module, module)})
    for cm in sorted(me.clock.unique()):
        if cm in seen:
            continue
        seen.add(cm)
        members = sorted(t for t in CLOCK if merge_clock(t) == cm)
        color = (METRIC_COLORS.get(members[0], METRIC_COLORS.get(cm, CLOCK_COLOR))
                 if members else CLOCK_COLOR)
        nrows.append({"node": cm, "role": "intermediate", "color": color,
                      "figure": True, "label": cm})
    mn = pd.DataFrame(nrows)

    me.to_csv(TABLES / f"allNTignored_merged_edges{TAG}.csv", index=False)
    mn.to_csv(TABLES / f"allNTignored_merged_nodes{TAG}.csv", index=False)

    labels = {}
    for r in me.itertuples(index=False):
        labels[(r.source, r.target)] = {
            "Hops": r.hops_short, "Shared paths (NT ignored)": int(r.n_paths),
            "Hop distribution": r.hop_distribution,
            "Merged clock types": r.merged_from,
        }
    note = (
        f"Module summary, merged clocks, TRANSMITTERS IGNORED: {len(me)} edges "
        f"/ {int(me.n_paths.sum()):,} shared paths / {len(mn)} nodes. Every "
        "exact FAFB+MCNS shared module<->clock path is kept (no ACh filter), so "
        "non-ACh clocks gain edges. s-CPDN3* merged except s-CPDN3d1; DN1pB-E "
        "merged; APDN3* merged; the descending DN families are merged into one "
        "DN node. Input modules left, output right, clocks centre; relays "
        "removed. Edge label = hops, width = shared path count, "
        f"all edges drawn solid. THRESHOLDS: exact FAFB+MCNS shared "
        f"paths at adjusted ratio >= {args.adj*100:g} %, >=3 synapses per edge, "
        "top-1000 per type pair.")
    m86.render_network(
        me, mn, labels,
        {"all3": set(), "shared_fig": {GROUP: set()},
         "shared_all": {GROUP: set()},
         "selected_all": set(), "selected_fig": set()},
        OUT_PAGE, "support", base_filename=OUT_PAGE.stem,
        note_override=note, metric_label="Shared paths (NT ignored)",
        unknown_nt_label="Transmitters ignored", network_layout="cose-bilkent",
        layout_randomize=True, group_colors={GROUP: EDGE_COLOR},
        out_dir=FIGS)
    html = OUT_PAGE.read_text(encoding="utf-8")
    html = html.replace("</body>", m206.hop_script() + "</body>")
    legend = [s for s in m206.legend_spec() if s.get("title") != "Edge style"]
    for s in legend:
        if s.get("title") == "Edge width":
            s["items"] = [dict(it, label="number of shared paths (NT ignored)")
                          for it in s["items"]]
        if s.get("title") == "Neurotransmitter":
            s["items"] = [dict(it, label="ignored") for it in s["items"]]
    spec = json.dumps(legend, separators=(",", ":"))
    html, n = re.subn(r"const edgeLegendSpec = \[.*?\];",
                      f"const edgeLegendSpec = {spec};", html, count=1,
                      flags=re.S)
    if n != 1:
        fail("edge legend spec not found")
    OUT_PAGE.write_text(html, encoding="utf-8")

    # refined deterministic layout: modules in two columns, clocks in two
    # central columns, evenly spaced (no dependency on a saved arrangement).
    in_mods = sorted(me.loc[me.direction == "input", "module"].unique())
    out_mods = sorted(me.loc[me.direction == "output", "module"].unique())
    clock_nodes = sorted(me.clock.unique())
    positions = []

    def place(items, x, step, prefix=""):
        n = len(items)
        for i, it in enumerate(items):
            positions.append({"id": f"{prefix}{it}",
                              "position": {"x": x,
                                           "y": (i - (n - 1) / 2) * step}})

    place(in_mods, -820.0, 110.0, "IN::")
    place(out_mods, 820.0, 110.0, "OUT::")
    rows_n = (len(clock_nodes) + 1) // 2
    for i, cm in enumerate(clock_nodes):
        positions.append({
            "id": cm,
            "position": {"x": -170.0 if i % 2 == 0 else 170.0,
                         "y": (i // 2 - (rows_n - 1) / 2) * 95.0}})
    baked = json.dumps({"version": 2, "positions": positions},
                       separators=(",", ":"))
    html = OUT_PAGE.read_text(encoding="utf-8")
    anchor = "        const portableNetwork = readPortableNetwork();\n"
    if anchor not in html:
        fail("portable-network anchor missing")
    html = html.replace(
        anchor, "        const BAKED_LAYOUT = " + baked + ";\n" + anchor, 1)
    old = """        } else {
            // One-time fit at open"""
    new = """        } else if (typeof BAKED_LAYOUT !== 'undefined' && BAKED_LAYOUT) {
            setTimeout(function() {
                applyNetworkState(BAKED_LAYOUT);
                cy.resize();
                cy.fit(null, 120);
                setTimeout(function() {
                    cy.resize();
                    cy.fit(null, 120);
                }, 1400);
            }, 250);
        } else {
            // One-time fit at open"""
    if old not in html:
        fail("open-view branch missing")
    html = html.replace(old, new, 1)
    OUT_PAGE.write_text(html, encoding="utf-8")

    summary = pd.DataFrame([
        ("shared_boundary_paths", len(bp)), ("merged_edges", len(me)),
        ("merged_nodes", len(mn)), ("paths", int(me.n_paths.sum())),
    ], columns=["metric", "value"])
    summary.to_csv(TABLES / f"allNTignored_merged_summary{TAG}.csv", index=False)
    readme = LANE / "README.md"
    heading = ("## Merged-clock, transmitter-ignored version"
               + (f" (module<->clock adj >= {args.adj*100:g}%)" if TAG else ""))
    block = (
        "\n\n" + heading + "\n\n"
        f"`figures/{OUT_PAGE.name}` — {len(me)} edges / "
        f"{int(me.n_paths.sum()):,} shared paths / {len(mn)} nodes at "
        f"adjusted ratio >= {args.adj*100:g} %. Unlike the all-ACh merged page, "
        "every exact FAFB+MCNS shared module<->clock path is kept (clock + "
        "relay transmitters ignored), so non-ACh clocks gain edges. Same clock "
        "merge as `238`. Tables "
        f"`tables/allNTignored_merged_{{edges,nodes,summary}}{TAG}.csv`.\n")
    text = readme.read_text() if readme.is_file() else ""
    if heading in text:
        start = text.index(heading)
        nxt = text.find("\n## ", start + len(heading))
        text = text[:start].rstrip() + block + (text[nxt:] if nxt != -1 else "")
    else:
        text = text.rstrip() + block
    readme.write_text(text)

    record = be.new_record(
        f"type_mapper-module-summary-merged-nt-ignored{TAG}")
    be.write_provenance(record)
    prov = be.provenance()
    man = {"script": "analysis/239_module_summary_merged_nt_ignored.py",
           "written_at": datetime.now().isoformat(timespec="seconds"),
           f"rule": (f"exact FAFB+MCNS shared module<->clock paths at adj >= "
                     f"{args.adj*100:g} %; transmitters ignored"),
           "merge": {"s-CPDN3": "all except s-CPDN3d1 -> one",
                     "DN1pB-E": "DN1pB/C/D/E -> one",
                     "APDN3": "APDN3a-d -> one",
                     "descending DNs": "descending_DN_* -> one DN node"},
           "counts": {"edges": len(me), "nodes": len(mn),
                      "paths": int(me.n_paths.sum()),
                      "adj_gate": args.adj},
           "files": {str(p.relative_to(ROOT)): {"sha256": sha256(p)}
                     for p in [OUT_PAGE,
                               TABLES / f"allNTignored_merged_edges{TAG}.csv",
                               TABLES / f"allNTignored_merged_nodes{TAG}.csv"]}}
    (record / "run_manifest.json").write_text(
        json.dumps(man, indent=2) + "\n", encoding="utf-8")
    (record / "record.md").write_text("\n".join([
        f"# 239 — module summary, merged clocks, transmitters ignored  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        f"**Result.** {len(me)} edges / {int(me.n_paths.sum()):,} shared paths / "
        f"{len(mn)} nodes. Every exact FAFB+MCNS shared module<->clock path kept "
        "(no ACh filter); non-ACh clocks gain edges. Same clock merge as `238`. "
        "Saved merged layout reused; merged nodes at member centroid.",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']}.",
    ]) + "\n", encoding="utf-8")
    log(f"{len(me)} edges / {len(mn)} nodes -> {OUT_PAGE}")
    log(f"record: {record}")
    log("DONE")


if __name__ == "__main__":
    main()
