#!/usr/bin/env python
"""303 — the threshold concept as DROCAT vispath networks (a new copy).

Question
    The same toy threshold concept as `301`'s matplotlib schematic, but drawn
    through DROCAT's own Net-Viz backend (`vispath_pkg.VisualizePath`) as
    interactive network pages, kept as a SEPARATE copy beside the accepted
    `fig0_threshold_schematic.{png,svg}` (which this script never touches).

How
    No data. Four toy inputs A–D = 50, 30, 10, 5 synapses feed one target X
    (Σ = 500, i.e. the four plus 405 other). One page per rule: t = 10 keeps
    A+B+C; r = 5 % keeps A+B (at Σ = 500 the 5 % cut is 25 synapses, so C
    drops). Edge weight = the rule's strength (synapses for t, share for r)
    and vispath scales edge width by it; kept edges are solid blue, dropped
    edges grey dashed. Nodes are neutral tinted round-squares.

Outputs
    data/global_module_compartments/figures/threshold_schematic_network/
        fig0_threshold_schematic_t_network.html
        fig0_threshold_schematic_r_network.html
        README.md
    records/2026-11-16_global-module-compartments/run_manifest_303.json
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

OUT = (be.PROJECT / "data" / "global_module_compartments" / "figures"
       / "threshold_schematic_network")
RECORD = be.PROJECT / "records" / "2026-11-16_global-module-compartments"
MODE_COLOR = "#1F6FA8"
MODE_TINT = "#DDEBF7"
GREY = "#BDBDBD"

INPUTS = [("A", 50), ("B", 30), ("C", 10), ("D", 5)]
X_TOTAL = 500
X_OTHER = X_TOTAL - sum(count for _, count in INPUTS)
T_THRESHOLD = 10
R_THRESHOLD = 0.05
NODES = [name for name, _ in INPUTS] + ["X"]


def _kept(rule):
    if rule == "t":
        return [n for n, c in INPUTS if c >= T_THRESHOLD]
    return [n for n, c in INPUTS if c / X_TOTAL >= R_THRESHOLD - 1e-12]


def _frame(rule):
    kept = set(_kept(rule))
    rows = []
    for name, count in INPUTS:
        share = count / X_TOTAL
        rows.append({
            "source": name, "target": "X",
            "weight": float(count if rule == "t" else share),
            "source_group": "neuron", "target_group": "neuron",
            "color": MODE_COLOR if name in kept else GREY,
            "line_style": "solid" if name in kept else "dashed",
        })
    return pd.DataFrame(rows)


def _payload_arrays(html: Path):
    text = html.read_text(encoding="utf-8", errors="replace")
    start = text.index("const elements = {")
    out = []
    for key in ("nodes:", "edges:"):
        j = text.index(key, start)
        k = text.index("[", j)
        depth = 0
        for x in range(k, len(text)):
            if text[x] == "[":
                depth += 1
            elif text[x] == "]":
                depth -= 1
                if depth == 0:
                    out.append(json.loads(text[k:x + 1]))
                    break
    return out[0], out[1]


def _page(rule):
    be.use_drocat()
    if str(be.VISPATH) not in sys.path:
        sys.path.insert(0, str(be.VISPATH))
    from vispath_pkg.vispath import VisualizePath  # noqa: E402

    frame = _frame(rule)
    kept = _kept(rule)
    threshold = T_THRESHOLD if rule == "t" else R_THRESHOLD
    note = (
        f"Concept-only toy network, no data. Inputs A–D = 50/30/10/5 synapses "
        f"into target X (Σ = {X_TOTAL}, the four plus {X_OTHER} other). "
        f"{'keep if w ≥ t, t = ' + str(T_THRESHOLD) if rule == 't' else 'keep if w / Σ ≥ r, r = 5%'} "
        f"→ kept: {', '.join(kept)}. Edge width ∝ strength; solid blue = kept, "
        f"grey dashed = below threshold. Do not cite these counts as data."
    )
    vp = VisualizePath(
        path_file=frame, output_folder=str(OUT), showfig=False, verbose=False,
        color_edges_by_nt=False, network_layout="hierarchical",
        node_shape="round-square", edgeN_limit=50,
        separate_hemispheres=False, merge_reciprocal_edges=False,
        network_node_universe=NODES,
        network_node_colors={n: MODE_TINT for n in NODES},
        node_groups=[{"name": "neuron", "label": "Toy neuron",
                      "color": MODE_TINT}],
        network_role_legend=False,
        network_edge_legend={"title": "Threshold", "items": [
            {"label": "kept (≥ threshold)", "color": MODE_COLOR,
             "opacity": 1.0, "line_style": "solid"},
            {"label": "below threshold", "color": GREY,
             "opacity": 1.0, "line_style": "dashed"}]},
        metric_option_label=("Synapses (w)" if rule == "t"
                             else "Connection ratio (w / Σ)"),
        metric_note=note,
        edge_weight_label=("synapse(s)" if rule == "t" else "share"),
    )
    vp.base_filename = f"fig0_threshold_schematic_{rule}"
    vp.build_network()
    page = Path(vp.create_network())

    nodes, edges = _payload_arrays(page)
    ids = {n["data"]["id"] for n in nodes}
    if ids != set(NODES) or len(edges) != len(INPUTS):
        raise SystemExit(f"[303] {rule}: renderer moved the graph "
                         f"({len(ids)} nodes / {len(edges)} edges)")
    kept_set = set(kept)
    for e in edges:
        d = e["data"]
        want_kept = d["source"] in kept_set
        if str(d.get("color", "")).lower() != (
                MODE_COLOR if want_kept else GREY).lower():
            raise SystemExit(f"[303] {rule}: edge colour wrong on {d['source']}")
        if (d.get("line_style") == "dashed") != (not want_kept):
            raise SystemExit(f"[303] {rule}: edge line_style wrong on "
                             f"{d['source']}")
    if page.stat().st_size < 20000:
        raise SystemExit(f"[303] {rule}: page suspiciously small")
    print(f"[303] {rule}: {page.name} nodes={len(ids)} edges={len(edges)} "
          f"kept={kept}")
    return page


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    pages = [_page("t"), _page("r")]
    readme = OUT / "README.md"
    readme.write_text(
        "# Threshold concept — vispath network copy\n\n"
        "Concept-only toy networks (no data), drawn through DROCAT's Net-Viz\n"
        "backend (`vispath_pkg.VisualizePath`, `build_network`/`create_network`)\n"
        "by `analysis/303_threshold_schematic_network.py`. A separate copy of\n"
        "`301`'s matplotlib schematic `../fig0_threshold_schematic.{png,svg}`,\n"
        "which is left untouched.\n\n"
        "- `fig0_threshold_schematic_t_network.html` — keep if w ≥ t, t = 10 →\n"
        "  kept A, B, C.\n"
        "- `fig0_threshold_schematic_r_network.html` — keep if w / Σ ≥ r,\n"
        "  r = 5 % → kept A, B (Σ = 500, so the cut is 25 synapses; C drops).\n\n"
        "Inputs A–D = 50/30/10/5 synapses into X (Σ = 500 = the four plus 405\n"
        "other). Edge weight = the rule's strength (synapses for t, share for\n"
        "r); vispath scales edge width by it. Solid blue = kept, grey dashed =\n"
        "below threshold. Nodes are neutral tinted round-squares.\n\n"
        "**Not citable:** the counts are invented to make the two rules differ.\n",
        encoding="utf-8")
    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/303_threshold_schematic_network.py",
        "kind": "conceptual schematic; no data; vispath network copy",
        "backend": "vispath_pkg.vispath.VisualizePath (build_network/create_network)",
        "toy_inputs": {n: c for n, c in INPUTS},
        "target": {"X": {"total": X_TOTAL, "other": X_OTHER}},
        "rules": {"t": {"threshold": T_THRESHOLD, "kept": _kept("t")},
                  "r": {"threshold": f"{R_THRESHOLD:.0%}", "kept": _kept("r")}},
        "outputs": [str(p) for p in pages] + [str(readme)],
    }
    (RECORD / "run_manifest_303.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print(f"[303] wrote {len(pages)} network pages + README into {OUT.name}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())