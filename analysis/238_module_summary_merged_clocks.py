#!/usr/bin/env python
"""238 — module summary with merged clock nodes (additive version).

Question
    A cleaner all-ACh module summary: merge the s-CPDN3* clock types into one
    node (keeping s-CPDN3d1 separate), merge DN1pB-E into one node, and merge
    APDN3* into one node, re-aggregating the module<->clock edges.

How
    Reads the `206` combined tables (`allACh_combined_{edges,nodes}.csv`),
    applies the clock merge map, sums edge path counts / weights and combines
    hop distributions per (direction, module, merged clock). Input/output
    module nodes are unchanged. The node arrangement baked in the current
    `allACh_all_modules_summary.html` is reused for retained nodes; a merged
    node sits at the centroid of its members.

Inputs
    data/clock-paths-32types/module-summary/tables/allACh_combined_edges.csv
    data/clock-paths-32types/module-summary/tables/allACh_combined_nodes.csv
    data/clock-paths-32types/module-summary/figures/allACh_all_modules_summary.html
        (BAKED_LAYOUT only)

Outputs
    data/clock-paths-32types/module-summary/
      figures/allACh_all_modules_summary_merged.html
      tables/allACh_merged_{edges,nodes,summary}.csv
      README.md (appended section), manifest merged block
    records/<date>_type_mapper-module-summary-merged-clocks/
"""
from __future__ import annotations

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
m206 = _load("m206", "206_module_allACh_combined.py")

LANE = cs32.CLOCK_PATHS / "module-summary"
TABLES, FIGS = LANE / "tables", LANE / "figures"
SRC_PAGE = FIGS / "allACh_all_modules_summary.html"
OUT_PAGE = FIGS / "allACh_all_modules_summary_merged.html"
CLOCK = set(cs32.CLOCK_TYPES)
COLORS = cs32.normalized_clock_colors()
EDGE_COLOR = "#FFA500"

MERGE_LABEL = {"s-CPDN3": "s-CPDN3 (merged)", "DN1p": "DN1pB-E",
               "APDN3": "APDN3 (merged)"}


def log(*a):
    print("[238]", *a, flush=True)


def fail(msg):
    raise SystemExit(f"[238] {msg}")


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


def parse_dist(s):
    c = Counter()
    for tok in str(s).split(";"):
        tok = tok.strip()
        if not tok:
            continue
        m = re.match(r"(\d+)\s*hops?:\s*(\d+)", tok)
        if m:
            c[int(m.group(1))] += int(m.group(2))
    return c


def main():
    edges = pd.read_csv(TABLES / "allACh_combined_edges.csv")
    nodes = pd.read_csv(TABLES / "allACh_combined_nodes.csv")
    edges["clock_m"] = edges.clock.map(merge_clock)
    rows = []
    for (direction, module, cm), g in edges.groupby(
            ["direction", "module", "clock_m"], sort=True):
        hops = Counter()
        for d in g.hop_distribution:
            hops.update(parse_dist(d))
        hs = sorted(hops)
        label = f"{hs[0]} hops" if len(hs) == 1 else f"{hs[0]}–{hs[-1]} hops"
        source = f"IN::{module}" if direction == "input" else cm
        target = cm if direction == "input" else f"OUT::{module}"
        base = g.iloc[0]
        rows.append({
            "direction": direction, "module": module, "clock": cm,
            "source": source, "target": target,
            "weight": int(g.n_paths.sum()), "n_paths": int(g.n_paths.sum()),
            "hops_min": hs[0], "hops_max": hs[-1], "hops_label": label,
            "hops_short": label.replace(" hops", "h"),
            "hop_distribution": "; ".join(
                f"{h} hops: {hops[h]}" for h in hs),
            "nt_type": "acetylcholine", "nt_consensus": "acetylcholine",
            "nt_agreement": "2/2",
            "nt_votes": "FAFB acetylcholine; MCNS acetylcholine",
            "edge_alpha": 1.0,
            "line_style": "dashed" if hs[0] > 1 else "solid",
            "edge_group": "All-ACh", "class": "all-ACh",
            "color": EDGE_COLOR, "ratio": 0.0, "ratio_adj": 0.0,
            "merged_from": "; ".join(sorted(g.clock.unique())),
        })
    me = pd.DataFrame(rows)
    # nodes: modules unchanged; clock nodes merged
    nrows = []
    seen = set()
    for r in nodes.itertuples(index=False):
        if r.node.startswith(("IN::", "OUT::")):
            nrows.append({"node": r.node, "role": r.role, "color": r.color,
                          "figure": True, "label": r.label})
            continue
        m = merge_clock(r.node)
        if m in seen:
            continue
        seen.add(m)
        nrows.append({"node": m, "role": "intermediate",
                      "color": COLORS.get(r.node, COLORS.get(m, "#9CA3AF")),
                      "figure": True, "label": m})
    mn = pd.DataFrame(nrows)
    if int(me.n_paths.sum()) != int(edges.n_paths.sum()):
        fail("merged edge path total differs from the source")
    me.to_csv(TABLES / "allACh_merged_edges.csv", index=False)
    mn.to_csv(TABLES / "allACh_merged_nodes.csv", index=False)

    labels = {}
    for r in me.itertuples(index=False):
        labels[(r.source, r.target)] = {
            "Hops": r.hops_short, "All-ACh paths": int(r.n_paths),
            "Hop distribution": r.hop_distribution,
            "Merged clock types": r.merged_from,
        }
    note = (
        f"All-ACh module summary with merged clock nodes: {len(me)} edges / "
        f"{int(me.n_paths.sum()):,} paths / {len(mn)} nodes. s-CPDN3* merged "
        "to one node except s-CPDN3d1; DN1pB-E merged; APDN3* merged. "
        "Input modules left, output modules right, clocks centre; relays "
        "removed. Edge label = hops, width = all-ACh path count, solid only "
        "with a 1-hop path. Retained nodes keep the saved layout; merged "
        "nodes sit at their members' centroid.")
    m86.render_network(
        me, mn, labels,
        {"all3": set(), "shared_fig": {"All-ACh": set()},
         "shared_all": {"All-ACh": set()},
         "selected_all": set(), "selected_fig": set()},
        OUT_PAGE, "support", base_filename=OUT_PAGE.stem,
        note_override=note, metric_label="All-ACh paths",
        unknown_nt_label="No NT consensus", network_layout="cose-bilkent",
        layout_randomize=True, group_colors={"All-ACh": EDGE_COLOR},
        out_dir=FIGS)
    html = OUT_PAGE.read_text(encoding="utf-8")
    html = html.replace("</body>", m206.hop_script() + "</body>")
    spec = json.dumps(m206.legend_spec(), separators=(",", ":"))
    html, n = re.subn(r"const edgeLegendSpec = \[.*?\];",
                      f"const edgeLegendSpec = {spec};", html, count=1,
                      flags=re.S)
    if n != 1:
        fail("edge legend spec not found")
    OUT_PAGE.write_text(html, encoding="utf-8")

    # layout: keep the CURRENT merged page's baked positions if it exists
    # (the user's saved arrangement); else fall back to the unmerged page.
    saved = {}
    layout_src = OUT_PAGE if OUT_PAGE.is_file() else SRC_PAGE
    m = re.search(r"const BAKED_LAYOUT = (\{.*?\});\s*\n",
                  layout_src.read_text(encoding="utf-8"), re.S)
    if m:
        saved = {e["id"]: e["position"]
                 for e in json.loads(m.group(1))["positions"]}
    members = {}
    for t in CLOCK:
        members.setdefault(merge_clock(t), []).append(t)
    positions = []
    for r in mn.itertuples(index=False):
        if r.node in saved:
            pos = saved[r.node]
        elif r.node in members and len(members[r.node]) > 1:
            pts = [saved[t] for t in members[r.node] if t in saved]
            pos = ({"x": sum(p["x"] for p in pts) / len(pts),
                    "y": sum(p["y"] for p in pts) / len(pts)}
                   if pts else {"x": 0.0, "y": 0.0})
        else:
            pos = {"x": 0.0, "y": 0.0}
        positions.append({"id": r.node, "position": pos})
    baked = json.dumps({"version": 2, "positions": positions},
                       separators=(",", ":"))
    html = OUT_PAGE.read_text(encoding="utf-8")
    marker = "        let savedLayoutJson = null;\n"
    if marker not in html:
        fail("layout marker missing")
    html = html.replace(
        marker, "        const BAKED_LAYOUT = " + baked + ";\n" + marker, 1)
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
        ("source_edges", len(edges)), ("merged_edges", len(me)),
        ("source_nodes", len(nodes)), ("merged_nodes", len(mn)),
        ("paths", int(me.n_paths.sum())),
    ], columns=["metric", "value"])
    summary.to_csv(TABLES / "allACh_merged_summary.csv", index=False)
    readme = LANE / "README.md"
    block = (
        "\n\n## Merged-clock version\n\n"
        f"`figures/{OUT_PAGE.name}` — {len(me)} edges / "
        f"{int(me.n_paths.sum()):,} paths / {len(mn)} nodes. s-CPDN3* merged "
        "to one node except s-CPDN3d1; DN1pB-E merged; APDN3* merged. "
        "Retained nodes keep the saved layout; merged nodes at member "
        "centroid. Tables `tables/allACh_merged_{edges,nodes,summary}.csv`.\n")
    text = readme.read_text() if readme.is_file() else ""
    if "## Merged-clock version" in text:
        text = text.split("## Merged-clock version")[0].rstrip()
    readme.write_text(text + block)

    record = be.new_record("type_mapper-module-summary-merged-clocks")
    be.write_provenance(record)
    prov = be.provenance()
    man = {"script": "analysis/238_module_summary_merged_clocks.py",
           "written_at": datetime.now().isoformat(timespec="seconds"),
           "merge": {"s-CPDN3": "all except s-CPDN3d1 -> one",
                     "DN1pB-E": "DN1pB/C/D/E -> one",
                     "APDN3": "APDN3a-d -> one"},
           "counts": {"edges": len(me), "nodes": len(mn),
                      "paths": int(me.n_paths.sum())},
           "files": {str(p.relative_to(ROOT)): {"sha256": sha256(p)}
                     for p in [OUT_PAGE, TABLES / "allACh_merged_edges.csv",
                               TABLES / "allACh_merged_nodes.csv"]}}
    (record / "run_manifest.json").write_text(
        json.dumps(man, indent=2) + "\n", encoding="utf-8")
    (record / "record.md").write_text("\n".join([
        f"# 238 — module summary, merged clock nodes  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        f"**Result.** {len(me)} edges / {int(me.n_paths.sum()):,} paths / "
        f"{len(mn)} nodes (from {len(edges)} edges / {len(nodes)} nodes). "
        "s-CPDN3* merged except s-CPDN3d1; DN1pB-E merged; APDN3* merged. "
        "Saved layout reused; merged nodes at member centroid.",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']}.",
    ]) + "\n", encoding="utf-8")
    log(f"{len(me)} edges / {len(mn)} nodes -> {OUT_PAGE}")
    log(f"record: {record}")
    log("DONE")


if __name__ == "__main__":
    main()