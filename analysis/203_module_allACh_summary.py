#!/usr/bin/env python
"""203 — all-ACh module summary networks at 1 %.

Collapse the all-ACh shared module paths to module-family <-> clock-type
edges. Relay neurons are not drawn. Each summary edge records its hop range
(on-edge label) and the number of all-ACh paths behind it (edge width).

All-ACh means every non-clock-presynaptic edge has the FAFB+MCNS consensus
ACh; clock-presynaptic edges are ignored when making that call.
"""
from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_paths_32types_support as cs32  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
sys.modules["_clock_network_support"] = cs32

SPEC = importlib.util.spec_from_file_location(
    "m86", Path(__file__).with_name("86_merged_conserved_network.py"))
m86 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m86)

SHARED = (Path("data/clock-paths-32types/modules/fm_shared_all/tables/1pct"))
SUMMARY = (Path("data/clock-paths-32types/modules/fm_shared_all/tables"
                "/module_network_summary.csv"))
LANE = cs32.CLOCK_PATHS / "module-summary"
TABLES, FIGS = LANE / "tables", LANE / "figures"
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0"}
ROOT = cs32.PROCESSED_RUNS
SPARSE_IN = ROOT / "clock_net_module_type_paths_1pct_sparse_input_v1"
DENSE_IN = ROOT / "clock_net_module_type_paths_1pct_dense_in_1pctscope_v1"
SPARSE_OUT_ND = ROOT / "clock_net_module_type_paths_1pct_sparse_output_nondesc_v1"
SPARSE_OUT_D = ROOT / "clock_net_module_type_paths_1pct_sparse_output_desc_v1"
CAPA_OUT = ROOT / "clock_net_module_type_paths_1pct_capa_out_v1"
EBFB_OUT = ROOT / "clock_net_module_type_paths_ebfb_output_1pct_v1"
ROOTS = {
    "input": [(SPARSE_IN, "input"), (DENSE_IN, "input")],
    "output": [(SPARSE_OUT_ND, "output_nondesc"),
               (SPARSE_OUT_D, "output_desc"),
               (CAPA_OUT, "output_nondesc"),
               (EBFB_OUT, "output_nondesc")],
}
ROOTS_1PCT = ROOTS
TYPE3 = ROOT / "clock_net_module_type_paths_3pct_v1"
ROOTS_3PCT = {
    "input": [(TYPE3, "input")],
    "output": [(TYPE3, "output_nondesc"), (TYPE3, "output_desc")],
}
THRESHOLD = 0.01
LANE_NAME = "module-summary"
CLOCK = set(cs32.CLOCK_TYPES)
# Clock types called ACh/excitatory by the FAFB/MCNS annotations. 5th-LNv and
# LNd_CRY+_ITP+ are explicitly included per the user; s-LNv/LNd_CRY- have no
# boundary output paths in this 1 % set.
EXCITATORY_CLOCKS = {"s-LNv", "5th-LNv", "LNd_CRY+_ITP+", "LNd_CRY+",
                     "LNd_CRY-", "LPN", "l-CPDN3"}
# ilPN types are ALPN/ACh in FAFB+MCNS and carry no verified neuropeptide in
# BANC; the curated peptide prefix `.*ilPN` was withdrawn 2026-11-03.
ILPN_MODULE_TYPE = re.compile(r"ilPN", re.I)
MODULE_LABELS = {
    "thermo_hygro": "HRNs/TRNs",
    "FB": "FB",
    "other_peptidergic": "peptidergic",
    "octopamine_tyramine": "OANs",
    "secretory_Hugin": "Hugin",
    "DN": "DNs",
    "serotonin": "5-HT",
    "dopamine": "DANs",
}
COLORS = cs32.normalized_clock_colors()


def configure(threshold, lane_name):
    """Point the summary at a threshold's shared tables and production roots."""
    global THRESHOLD, LANE_NAME, LANE, TABLES, FIGS, SHARED, ROOTS
    THRESHOLD = float(threshold)
    LANE_NAME = lane_name
    LANE = cs32.CLOCK_PATHS / lane_name
    TABLES, FIGS = LANE / "tables", LANE / "figures"
    tag = {0.01: "1pct", 0.03: "3pct"}.get(THRESHOLD)
    if tag is None:
        fail(f"unsupported threshold {THRESHOLD}")
    SHARED = (Path("data/clock-paths-32types/modules/fm_shared_all/tables")
              / tag)
    ROOTS = ROOTS_3PCT if THRESHOLD == 0.03 else ROOTS_1PCT


def log(*a):
    print("[203]", *a, flush=True)


def fail(msg):
    raise SystemExit(f"[203] {msg}")


def normalise_nt(value, nt_map):
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    canon = nt_map.get(s.upper(), s.lower())
    if canon is None:
        return None
    canon = str(canon).strip().lower()
    if canon in ("unknown", "unclear", "none", "nan", "na", "n/a"):
        return None
    return canon if canon in m86.KNOWN_NTS else None


def load_shared():
    frames = []
    for direction in ("input", "output"):
        for p in sorted((SHARED / direction).glob("*/shared_paths.csv")):
            d = pd.read_csv(p, dtype={"path": str})
            d["direction"] = direction
            frames.append(d)
    out = pd.concat(frames, ignore_index=True)
    if out.empty:
        fail(f"no shared {THRESHOLD*100:g} % paths")
    return out


def load_nt_rows(shared):
    nt_map = cs32.live_nt_map()
    want = set(shared.path)
    rows = {lab: {} for lab in SAFES}
    for direction, roots in ROOTS.items():
        for lab, safe in SAFES.items():
            for root, part in roots:
                p = root / "production" / part / safe / "route_paths_type.csv"
                if not p.is_file():
                    fail(f"missing production: {p}")
                for chunk in pd.read_csv(
                        p, chunksize=200_000, dtype={"path": str},
                        usecols=["path", "nt_types"]):
                    sub = chunk[chunk.path.isin(want)]
                    for r in sub.itertuples(index=False):
                        if r.path in rows[lab]:
                            continue
                        nts = (json.loads(r.nt_types)
                               if isinstance(r.nt_types, str) else [])
                        rows[lab][r.path] = [
                            normalise_nt(x, nt_map) for x in nts]
    missing = want - set(rows["FAFB"]) | want - set(rows["MCNS"])
    if missing:
        fail(f"{len(missing)} shared paths missing from F/M productions")
    return rows


def modules_by_direction():
    s = pd.read_csv(SUMMARY)
    s = s[(s.threshold == THRESHOLD) & (s.status == "shared")]
    return {d: sorted(s[s.direction == d].module.unique())
            for d in ("input", "output")}


def classify(shared, rows):
    """All-ACh shared paths, ignoring clock-presynaptic edges."""
    out = []
    for r in shared.itertuples(index=False):
        toks = r.path.split("->")
        f = rows["FAFB"][r.path]
        m = rows["MCNS"][r.path]
        if len(f) != len(toks) - 1 or len(m) != len(toks) - 1:
            fail(f"NT/hop length mismatch: {r.path}")
        keep = [i for i in range(len(f)) if toks[i] not in CLOCK]
        cons = [
            (f[i] if (f[i] and m[i] and f[i] == m[i]) else None)
            for i in keep
        ]
        if cons and all(x == "acetylcholine" for x in cons):
            out.append({
                "direction": r.direction, "module": r.module,
                "clock": (toks[-1] if r.direction == "input" else toks[0]),
                "path": r.path, "n_hops": len(toks) - 1,
                "shared_min_ratio_adj": float(r.shared_min_ratio_adj),
                "shared_min_weight": float(r.shared_min_weight),
            })
    return pd.DataFrame(out)


def boundary_paths(all_ach):
    """Keep the first input clock or the last output clock; drop clock-clock hops.

    Several full paths can truncate to the same boundary path.  Keep
    n_full_paths, the mean of each full path's minimum adjusted ratio, and the
    minimum of each full path's bottleneck synapse count.
    """
    rows = []
    for r in all_ach.itertuples(index=False):
        toks = r.path.split("->")
        idx = [i for i, t in enumerate(toks) if t in CLOCK]
        if not idx:
            fail(f"path has no clock token: {r.path}")
        if r.direction == "input":
            j = idx[0]
            kept = toks[:j + 1]
            clock = kept[-1]
        else:
            j = idx[-1]
            kept = toks[j:]
            clock = kept[0]
        rows.append({
            "direction": r.direction, "module": r.module, "clock": clock,
            "path": "->".join(kept), "n_hops": len(kept) - 1,
            "_one": 1,
            "_ratio_sum": float(r.shared_min_ratio_adj),
            "_weight": float(r.shared_min_weight),
        })
    out = pd.DataFrame(rows)
    agg = (out.groupby(["direction", "module", "clock", "path"],
                       as_index=False)
              .agg(n_hops=("n_hops", "first"),
                   n_full_paths=("_one", "sum"),
                   ratio_sum=("_ratio_sum", "sum"),
                   bottleneck_min_synapses=("_weight", "min")))
    agg["mean_min_ratio_adj"] = agg.ratio_sum / agg.n_full_paths
    return agg[["direction", "module", "clock", "path", "n_hops",
                "n_full_paths", "mean_min_ratio_adj",
                "bottleneck_min_synapses"]]


def summary_edges(all_ach):
    rec = defaultdict(lambda: {"n": 0, "hops": Counter()})
    for r in all_ach.itertuples(index=False):
        key = (r.direction, r.module, r.clock)
        rec[key]["n"] += 1
        rec[key]["hops"][r.n_hops] += 1
    rows = []
    for (direction, module, clock), x in sorted(rec.items()):
        hs = sorted(x["hops"])
        label = (f"{hs[0]} hops" if len(hs) == 1
                 else f"{hs[0]}–{hs[-1]} hops")
        dist = "; ".join(f"{h} hops: {x['hops'][h]}" for h in hs)
        source, target = ((module, clock) if direction == "input"
                          else (clock, module))
        rows.append({
            "direction": direction, "module": module, "clock": clock,
            "source": source, "target": target,
            "weight": x["n"], "n_paths": x["n"],
            "hops_min": hs[0], "hops_max": hs[-1],
            "hops_label": label, "hop_distribution": dist,
            "nt_type": "acetylcholine", "nt_consensus": "acetylcholine",
            "nt_agreement": "2/2",
            "nt_votes": "FAFB acetylcholine; MCNS acetylcholine",
            "edge_alpha": 1.0,
            "line_style": "dashed" if hs[0] > 1 else "solid",
            "edge_group": "All-ACh", "class": "all-ACh",
            "color": "#FFA500", "ratio": 0.0, "ratio_adj": 0.0,
        })
    return pd.DataFrame(rows)


def make_nodes(direction, modules):
    rows = []
    role_module = "source" if direction == "input" else "target"
    role_clock = "target" if direction == "input" else "source"
    color_module = "#5096e6" if direction == "input" else "#b43030"
    for m in modules:
        rows.append({"node": m, "role": role_module, "color": color_module,
                     "figure": True, "label": MODULE_LABELS.get(m, m)})
    for t in sorted(CLOCK):
        rows.append({"node": t, "role": role_clock, "color": COLORS[t],
                     "figure": True, "label": t})
    return pd.DataFrame(rows)


def hop_label_script():
    return (
        "<script>(function(){function paint(){"
        "if(typeof cy==='undefined')return;"
        "cy.edges().forEach(function(e){var c=e.data('custom_labels')||{};"
        "var h=c['Hops'];if(h){e.data('display_label',h);"
        "e.addClass('wlabel');}});}"
        "if(document.readyState==='complete'){setTimeout(paint,1600);}"
        "else{window.addEventListener('load',function(){"
        "setTimeout(paint,1600);});}})();</script>"
        "<script>(function(){function big(){if(typeof cy==='undefined')return;"
        "cy.style().selector('edge.wlabel').style({'font-size':'12px',"
        "'text-max-width':'140px'}).update();}"
        "if(document.readyState==='complete'){setTimeout(big,1700);}"
        "else{window.addEventListener('load',function(){setTimeout(big,1700);});}})();</script>"
    )


def legend_spec():
    return [
        {"title": "Edge label",
         "items": [{"label": "n hops (range if mixed)", "color": "#FFA500",
                    "opacity": 1.0, "line_style": "solid"}]},
        {"title": "Edge width",
         "items": [{"label": "number of all-ACh paths",
                    "color": "#FFA500", "opacity": 1.0,
                    "line_style": "solid"}]},
        {"title": "Edge style",
         "items": [{"label": "has a 1-hop path (solid)", "color": "#FFA500",
                    "opacity": 1.0, "line_style": "solid"},
                   {"label": "min hop > 1 (dashed)", "color": "#FFA500",
                    "opacity": 1.0, "line_style": "dashed"}]},
        {"title": "Neurotransmitter",
         "items": [{"label": "Acetylcholine", "color": "#FFA500",
                    "opacity": 1.0, "line_style": "solid"}]},
    ]


def bake_radial(html_path, module, direction):
    """Bake a centre-and-ring layout into a per-module page."""
    import math
    nodes = [module] + sorted(CLOCK)
    n = len(nodes) - 1
    radius = 430.0
    positions = [{"id": module,
                  "position": {"x": 0.0, "y": 0.0}}]
    for i, node in enumerate(sorted(CLOCK)):
        theta = -math.pi / 2 + 2 * math.pi * i / n
        positions.append({
            "id": node,
            "position": {"x": radius * math.cos(theta),
                         "y": radius * math.sin(theta)},
        })
    baked = json.dumps({"version": 2, "positions": positions},
                       separators=(",", ":"))
    html = html_path.read_text(encoding="utf-8")
    marker = "        let savedLayoutJson = null;\n"
    if marker not in html:
        fail(f"layout marker missing in {html_path}")
    html = html.replace(
        marker,
        "        const BAKED_LAYOUT = " + baked + ";\n" + marker, 1)
    old = """        } else {
            // One-time fit at open"""
    new = """        } else if (typeof BAKED_LAYOUT !== 'undefined' && BAKED_LAYOUT) {
            setTimeout(function() {
                applyNetworkState(BAKED_LAYOUT);
                cy.resize();
                cy.zoom(0.72);
                cy.pan({x: cy.width() / 2, y: cy.height() / 2});
                showToast('Radial summary layout', 'success', {
                    label: 'Fit',
                    onClick: function() { cy.fit(null, 50); }
                });
                // Re-centre after the tool panels settle.
                setTimeout(function() {
                    cy.resize();
                    cy.zoom(0.72);
                    cy.pan({x: cy.width() / 2, y: cy.height() / 2});
                }, 1400);
            }, 250);
        } else {
            // One-time fit at open"""
    if old not in html:
        fail(f"open-view branch missing in {html_path}")
    html = html.replace(old, new, 1)
    html_path.write_text(html, encoding="utf-8")


def render_module(direction, module, directions_edges, modules):
    edges = directions_edges[
        (directions_edges.direction == direction)
        & (directions_edges.module == module)].copy()
    if edges.empty:
        return
    role_module = "source" if direction == "input" else "target"
    role_clock = "target" if direction == "input" else "source"
    color_module = "#5096e6" if direction == "input" else "#b43030"
    module_label = MODULE_LABELS.get(module, module)
    nodes = [{"node": module, "role": role_module, "color": color_module,
              "figure": True, "label": module_label}]
    nodes += [{"node": t, "role": role_clock, "color": COLORS[t],
               "figure": True, "label": t} for t in sorted(CLOCK)]
    nodes = pd.DataFrame(nodes)
    labels = {}
    for r in edges.itertuples(index=False):
        labels[(r.source, r.target)] = {
            "Hops": r.hops_label,
            "All-ACh paths": int(r.n_paths),
            "Hop distribution": r.hop_distribution,
        }
    arrow = "->" if direction == "input" else "<-"
    note = (
        f"All-ACh {module_label} {arrow} clock summary at "
        f"{THRESHOLD*100:g} %: "
        f"{len(edges)} clock-type edges over {int(edges.n_paths.sum()):,} "
        "all-ACh paths. Only this module node and the 32 clock-type nodes "
        "are shown; relays are removed. Edge label = full path hops (range "
        "when the pair has several lengths); edge width = number of all-ACh "
        "paths; edge style = solid only when the edge has a 1-hop path, "
        "dashed when every path is > 1 hop; hover "
        "gives the hop distribution. Clock-presynaptic edges "
        "are ignored, and clock-clock hops are removed: input paths stop at "
        "the first clock, output paths start at the last clock. Output is "
        "restricted to excitatory (ACh) clock sources."
    )
    out_html = FIGS / f"allACh_{direction}_{module}_summary.html"
    m86.render_network(
        edges, nodes, labels,
        {"all3": set(), "shared_fig": {"All-ACh": set()},
         "shared_all": {"All-ACh": set()},
         "selected_all": set(), "selected_fig": set()},
        out_html, "support", base_filename=out_html.stem,
        note_override=note, metric_label="All-ACh paths",
        unknown_nt_label="No NT consensus", network_layout="concentric",
        layout_randomize=False,
        group_colors={"All-ACh": "#FFA500"}, out_dir=FIGS)
    html = out_html.read_text(encoding="utf-8")
    if "</body>" in html:
        html = html.replace("</body>", hop_label_script() + "</body>")
    spec = json.dumps(legend_spec(), separators=(",", ":"))
    patched, n = re.subn(r"const edgeLegendSpec = \[.*?\];",
                         f"const edgeLegendSpec = {spec};", html, count=1,
                         flags=re.S)
    if n != 1:
        fail(f"edge legend spec not found in {out_html}")
    out_html.write_text(patched, encoding="utf-8")
    bake_radial(out_html, module, direction)
    log(f"[203] {direction}/{module}: {len(edges)} edges / "
        f"{int(edges.n_paths.sum())} paths / {len(nodes)} nodes -> {out_html}")

def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--threshold", type=float, default=0.01)
    ap.add_argument("--lane", default="module-summary")
    args = ap.parse_args()
    configure(args.threshold, args.lane)
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    log(f"[203] all-ACh module summary at {THRESHOLD*100:g} % — "
        f"{datetime.now():%Y-%m-%d %H:%M:%S}")
    shared = load_shared()
    rows = load_nt_rows(shared)
    all_ach = classify(shared, rows)
    if all_ach.empty:
        fail("no all-ACh shared paths")
    pre_paths = len(all_ach)

    def module_side_is_ilpn(r):
        toks = r.path.split("->")
        side = toks[0] if r.direction == "input" else toks[-1]
        return bool(ILPN_MODULE_TYPE.search(side.split("::")[-1]))

    pre_ilpn = len(all_ach)
    all_ach = all_ach[~all_ach.apply(module_side_is_ilpn, axis=1)]
    all_ach = all_ach.reset_index(drop=True)
    ilpn_excluded = pre_ilpn - len(all_ach)
    pre_multi = 0
    pre_clock_hops = 0
    for r in all_ach.itertuples(index=False):
        n_clock = sum(t in CLOCK for t in r.path.split("->"))
        pre_multi += int(n_clock > 1)
        pre_clock_hops += max(0, n_clock - 1)
    all_ach = boundary_paths(all_ach)
    pre_output = int((all_ach.direction == "output").sum())
    all_ach = all_ach[
        (all_ach.direction == "input")
        | all_ach.clock.isin(EXCITATORY_CLOCKS)
    ].reset_index(drop=True)
    excluded_output = pre_output - int((all_ach.direction == "output").sum())
    modules = modules_by_direction()
    edges = summary_edges(all_ach)
    if int(edges.n_paths.sum()) != len(all_ach):
        fail("summary edge count does not equal all-ACh paths")
    all_ach.to_csv(TABLES / "allACh_paths.csv", index=False)
    edges.to_csv(TABLES / "allACh_edges.csv", index=False)
    for direction in ("input", "output"):
        d = edges[edges.direction == direction]
        n = make_nodes(direction, modules[direction])
        d.to_csv(TABLES / f"allACh_{direction}_edges.csv", index=False)
        n.to_csv(TABLES / f"allACh_{direction}_nodes.csv", index=False)
        for module in sorted(d.module.unique()):
            sub = d[d.module == module]
            sub_nodes = pd.DataFrame(
                [{"node": module, "role": "source" if direction == "input"
                  else "target", "color": "#5096e6" if direction == "input"
                  else "#b43030", "figure": True,
                  "label": MODULE_LABELS.get(module, module)}]
                + [{"node": t, "role": "target" if direction == "input"
                    else "source", "color": COLORS[t], "figure": True,
                    "label": t} for t in sorted(CLOCK)])
            sub.to_csv(TABLES / f"allACh_{direction}_{module}_edges.csv",
                       index=False)
            sub_nodes.to_csv(TABLES / f"allACh_{direction}_{module}_nodes.csv",
                             index=False)
            render_module(direction, module, edges, modules[direction])
    summary = pd.DataFrame([
        ("total_all_ACh_paths", len(all_ach)),
        ("input_all_ACh_paths", int((all_ach.direction == "input").sum())),
        ("output_all_ACh_paths", int((all_ach.direction == "output").sum())),
        ("untruncated_paths", pre_paths),
        ("paths_with_clock_clock_hops", pre_multi),
        ("clock_clock_hops_removed", pre_clock_hops),
        ("nonexcitatory_output_paths_excluded", excluded_output),
        ("ilpn_module_paths_excluded", ilpn_excluded),

        ("summary_edges", len(edges)),
        ("input_summary_edges", int((edges.direction == "input").sum())),
        ("output_summary_edges", int((edges.direction == "output").sum())),
    ], columns=["metric", "value"])
    summary.to_csv(TABLES / "allACh_summary.csv", index=False)
    lines = [
        f"# All-ACh module summary ({THRESHOLD*100:g} %)",
        "",
        "Per-module vispath pages: one module-family node at the centre and "
        "the 32 clock-type nodes on a ring; relays are removed. Edge labels "
        "show full-path hops (range if the pair mixes lengths), edge width = "
        "number of all-ACh paths, and edge style = solid only when the "
        "edge has a 1-hop path, dashed when every path is > 1 hop; hover carries "
        "the hop distribution. "
        "Clock-presynaptic edges are ignored, and clock-clock hops are "
        "removed (input stops at the first clock, output starts at the last), "
        "and output is restricted to excitatory (ACh) clock sources.",
        "",
        "Layout is baked as a radial `BAKED_LAYOUT` (module centre, clocks "
        "ring); the page opens at 0.72 zoom.",
        "",
    ]
    for direction in ("input", "output"):
        lines.append(f"## {direction}")
        lines.append("")
        for module in sorted(edges.loc[edges.direction == direction, "module"].unique()):
            sub = edges[(edges.direction == direction) & (edges.module == module)]
            noun = "edge" if len(sub) == 1 else "edges"
            lines.append(
                f"- `figures/allACh_{direction}_{module}_summary.html` — "
                f"{len(sub)} {noun} / {int(sub.n_paths.sum()):,} all-ACh paths")
        lines.append("")
    if THRESHOLD == 0.01:
        lines += [
            "The dense all-module overview pages are archived at "
            "`archive/2026-11-02_superseded/211330/`; the pre-excitatory "
            "3,200-path generation at `archive/2026-11-02_superseded/214442/`; "
            "the pre-truncation 8,165-path generation at "
            "`archive/2026-11-02_superseded/213037/`.",
            "",
        ]
    lines += [
        f"Total: **{len(all_ach):,} all-ACh shared paths** "
        f"(input {int((all_ach.direction == 'input').sum()):,}, output "
        f"{int((all_ach.direction == 'output').sum()):,}); "
        f"**{len(edges)} summary edges**.",
        "",
    ]
    (LANE / "README.md").write_text("\n".join(lines))
    log("[203] DONE")


if __name__ == "__main__":
    main()
