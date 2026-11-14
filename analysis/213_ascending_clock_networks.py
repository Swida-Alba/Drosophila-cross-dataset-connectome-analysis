#!/usr/bin/env python
"""213 — AN <-> clock vispath networks from the `212` shared tables.

Question
    Draw the shared AN -> clock paths and the shared clock -> AN backbone as
    one AN node against the 32 clock types.

Inputs
    data/clock-paths-32types/ascending/1pct/tables/
      input_FM_shared_paths.csv
      output_clock_backbone_FM.csv

Outputs
    data/clock-paths-32types/ascending/1pct/figures/
      AN_to_clock_shared_paths_network.html
      clock_to_AN_backbone_network.html
    records/2026-11-03_type_mapper-ascending-clock-paths/

Style
    AN node coloured by direction (input blue #5096e6, output red #b43030);
    clock nodes keep the recorded palette. Edge width = shared path (or
    prefix) count; hover carries hops, all-excitatory, BANC support and the
    shared ratio.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402
import _clock_paths_32types_support as cs32  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))

SPEC = importlib.util.spec_from_file_location(
    "m86", Path(__file__).with_name("86_merged_conserved_network.py"))
m86 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m86)

OUT = cs32.CLOCK_PATHS / "ascending" / "1pct"
TABLES, FIGS = OUT / "tables", OUT / "figures"
RECORD = be.PROJECT / "records" / "2026-11-03_type_mapper-ascending-clock-paths"
CLOCKS = list(cs32.CLOCK_TYPES)
COLORS = cs32.normalized_clock_colors()
INPUT_COLOR = "#5096e6"
OUTPUT_COLOR = "#b43030"


def log(*a):
    print("[213]", *a, flush=True)


def fail(msg):
    raise SystemExit(f"[213] {msg}")


def hop_script():
    return (
        "<script>(function(){function paint(){"
        "if(typeof cy==='undefined')return;"
        "cy.edges().forEach(function(e){var c=e.data('custom_labels')||{};"
        "var h=c['Hops'];if(h){e.data('display_label',h);"
        "e.addClass('wlabel');}});"
        "cy.style().selector('edge.wlabel').style({"
        "'font-size':'11px','text-max-width':'130px'}).update();}"
        "if(document.readyState==='complete'){setTimeout(paint,1600);}"
        "else{window.addEventListener('load',function(){"
        "setTimeout(paint,1600);});}})();</script>"
    )


def render(edges, direction):
    color = INPUT_COLOR if direction == "input" else OUTPUT_COLOR
    nodes = [{"node": "AN", "role": "source" if direction == "input"
              else "target", "color": color, "figure": True, "label": "ANs"}]
    for t in CLOCKS:
        nodes.append({"node": t, "role": "intermediate",
                      "color": COLORS[t], "figure": True, "label": t})
    nodes = pd.DataFrame(nodes)
    labels = {}
    for r in edges.itertuples(index=False):
        labels[(r.source, r.target)] = {
            "Hops": r.hops_label,
            "Shared paths" if direction == "input" else "Shared prefixes":
                int(r.n_paths),
            "All-excitatory": int(r.all_excitatory),
            "BANC-supported": int(r.banc_supported),
            "Min shared ratio": round(float(r.ratio), 6),
            "Max shared min weight": int(r.weight),
        }
    stem = ("AN_to_clock_shared_paths" if direction == "input"
            else "clock_to_AN_backbone")
    out_html = FIGS / f"{stem}_network.html"
    if direction == "input":
        note = (
            f"AN -> clock shared network at 1 %: {len(edges)} clock edges "
            f"over {int(edges.n_paths.sum())} exact FAFB+MCNS shared paths. "
            "AN is the pooled ascending-neuron module; relays are removed. "
            "Edge width = shared path count, label = hop range, hover = "
            "all-excitatory, BANC support and the minimum shared ratio.")
    else:
        note = (
            f"clock -> AN shared backbone at 1 %: {len(edges)} clock edges "
            f"over {int(edges.n_paths.sum())} shared 2-hop clock->relay "
            "prefixes. Full clock->AN paths do not match across FAFB and "
            "male-CNS, so the shared unit is the first hop; edge width = "
            "prefix count (FAFB+MCNS), hover = F/M path counts, hops and the "
            "minimum shared ratio.")
    m86.render_network(
        edges, nodes, labels,
        {"all3": set(), "shared_fig": {"AN": set()},
         "shared_all": {"AN": set()}, "selected_all": set(),
         "selected_fig": set()},
        out_html, "support", base_filename=out_html.stem,
        note_override=note, metric_label="Shared paths",
        unknown_nt_label="No NT consensus", network_layout="cose-bilkent",
        layout_randomize=True,
        group_colors={edges.edge_group.iloc[0]: color}, out_dir=FIGS)
    html = out_html.read_text(encoding="utf-8")
    html = html.replace("</body>", hop_script() + "</body>")
    out_html.write_text(html, encoding="utf-8")
    if not out_html.is_file() or out_html.stat().st_size < 200_000:
        fail(f"network page not written: {out_html}")
    log(f"{direction}: {out_html.name} ({len(edges)} edges / "
        f"{int(edges.n_paths.sum())} paths)")


def input_edges():
    t = pd.read_csv(TABLES / "input_FM_shared_paths.csv")
    rows = []
    for clock, g in t.groupby("clock", sort=True):
        hops = Counter(int(x) for x in g.n_hops)
        hs = sorted(hops)
        label = f"{hs[0]} hops" if len(hs) == 1 else f"{hs[0]}–{hs[-1]} hops"
        rows.append({
            "source": "AN", "target": clock, "n_paths": len(g),
            "weight": len(g), "hops_min": hs[0], "hops_max": hs[-1],
            "hops_label": label,
            "all_excitatory": int(g.all_excitatory.sum()),
            "banc_supported": int(g.BANC_path_support.sum()),
            "ratio": float(g.shared_min_ratio_adj.min()),
            "ratio_adj": float(g.shared_min_ratio_adj.min()),
            "edge_alpha": 1.0, "line_style": "solid",
            "edge_group": "AN to clock", "class": "AN to clock",
            "color": INPUT_COLOR, "nt_type": "unknown", "nt_consensus": "",
            "nt_agreement": "", "nt_votes": "",
        })
    return pd.DataFrame(rows)


def output_edges():
    t = pd.read_csv(TABLES / "output_clock_backbone_FM.csv")
    rows = []
    for clock, g in t.groupby("clock", sort=True):
        rows.append({
            "source": clock, "target": "AN", "n_paths": len(g),
            "weight": int(g.FAFB_paths.sum() + g.MCNS_paths.sum()),
            "hops_min": int(g.n_hops_min.min()),
            "hops_max": int(g.n_hops_max.max()),
            "hops_label": (f"{int(g.n_hops_min.min())} hops"
                           if g.n_hops_min.min() == g.n_hops_max.max()
                           else f"{int(g.n_hops_min.min())}–"
                                f"{int(g.n_hops_max.max())} hops"),
            "all_excitatory": 0,
            "banc_supported": int(g.BANC_paths.sum()),
            "ratio": float(g.min_ratio_adj_min.min()),
            "ratio_adj": float(g.min_ratio_adj_min.min()),
            "edge_alpha": 1.0, "line_style": "dashed",
            "edge_group": "clock to AN", "class": "clock to AN",
            "color": OUTPUT_COLOR, "nt_type": "unknown", "nt_consensus": "",
            "nt_agreement": "", "nt_votes": "",
        })
    return pd.DataFrame(rows)


def main():
    FIGS.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    log("[213] AN <-> clock networks")
    render(input_edges(), "input")
    render(output_edges(), "output")
    be.write_provenance(RECORD)
    log("[213] DONE")


if __name__ == "__main__":
    main()
