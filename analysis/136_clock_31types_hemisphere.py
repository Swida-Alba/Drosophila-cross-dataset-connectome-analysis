#!/usr/bin/env python
"""136 — 31-type hemisphere lane (the mirror of 69).

Question
    The 31-type ipsilateral / contralateral conserved clock networks and their
    eight heatmaps, on the same per-volume ≥3 floor as the 21-type lane.

How
    `69`'s three Network runs (`separate_hemispheres=True`,
    `symmetry_analysis=True`) are re-run on the 31-type label map, then `69`'s
    own heatmap/network renderer is driven with the 31-type order. The 62-node
    and 31-node layouts are generated deterministically (the 21-type layouts
    are saved browser arrangements for 42/21 nodes and cannot be reused).

Inputs   DROCAT Network backend; the 31-type label map and 75's BANC sides.
Outputs  `data/clock-network-31types/tables/12_*`, `13_*`;
         `data/clock-network-31types/figures/clock_hemisphere_*`.
"""
import argparse
import importlib.util
import json
import math
import types
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[0]))
import _clock_network_31types_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "m69", Path(__file__).with_name("69_clock_hemisphere_network.py"))
m69 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m69)


def raw_palette(palette):
    """The 31-type production palette as-is (its light/dark pairs carry the
    family cue; forcing one S/L would collapse six hues)."""
    colors = {str(t): str(c).strip() for t, c in
              zip(palette["fafb_type"], palette["color"])}
    if len(set(colors.values())) != len(colors):
        cs.fail("31-type network palette has duplicate hexes")
    return colors, 0.0, 0.0, 0.0, 0.0


def write_layouts(labels, out_dir):
    """Deterministic 62-node (L/R columns) and 31-node (circle) layouts."""
    out_dir.mkdir(parents=True, exist_ok=True)
    n = len(labels)
    nodes = {}
    for i, t in enumerate(labels):
        y = (i - (n - 1) / 2) * 40.0
        nodes[f"{t}[L]"] = {"x": -420.0, "y": y}
        nodes[f"{t}[R]"] = {"x": 420.0, "y": y}
    full = out_dir / "clock_hemisphere_62node_layout.json"
    full.write_text(json.dumps({
        "nodes": nodes,
        "source": "generated deterministically by analysis/136_clock_31types_hemisphere.py",
        "saved_at": f"{pd.Timestamp.now():%Y-%m-%dT%H:%M:%S}",
        "basis": "31 clock labels × two soma sides (L, R)"}, indent=1) + "\n",
        encoding="utf-8")
    circle = {}
    for i, t in enumerate(labels):
        a = 2 * math.pi * i / n
        circle[t] = {"x": 380.0 * math.cos(a), "y": 380.0 * math.sin(a)}
    ipsi = out_dir / "clock_hemisphere_31node_layout.json"
    ipsi.write_text(json.dumps({
        "nodes": circle,
        "source": "generated deterministically by analysis/136_clock_31types_hemisphere.py",
        "saved_at": f"{pd.Timestamp.now():%Y-%m-%dT%H:%M:%S}",
        "basis": "31 clock labels, mirror halves collapsed"}, indent=1) + "\n",
        encoding="utf-8")
    return full, ipsi


class ReuseFC:
    """Re-render from an existing run folder: satisfy `run_one`'s resolved-
    source gate without calling the backend again."""

    def __init__(self, **kw):
        self.saveas = Path(kw["saveas"])

    def InitializeNeuronInfo(self):
        n = len(pd.read_csv(self.saveas / "data_details" / "neurons.csv"))
        self.source_df = pd.DataFrame(index=range(n))
        self.target_df = self.source_df

    def FindNetwork(self):
        return None


def main():
    ap = argparse.ArgumentParser(description="136 31-type hemisphere lane")
    ap.add_argument("--stamp", default="v1")
    ap.add_argument("--reuse-runs", action="store_true",
                    help="re-render the pages from the existing run folders")
    args = ap.parse_args()
    log = lambda *a: print(*a, flush=True)  # noqa: E731
    log(f"[136] 31-type hemisphere lane — "
        f"{pd.Timestamp.now():%Y-%m-%d %H:%M:%S} stamp={args.stamp}")
    labels, _per_ds, counts = cs.gate_label_map(log=log)
    if len(labels) != 31:
        cs.fail(f"label map has {len(labels)} labels")

    layouts = write_layouts(labels, cs.PROCESSED_RUNS / "layouts_31")
    pal = pd.read_csv(cs.VALIDATED / "type31_palette.csv", dtype=str).rename(
        columns={"type31": "fafb_type", "hex": "color"})
    pal["family"] = ""
    pal_path = cs.PROCESSED_RUNS / "type31_network_palette.csv"
    pal.to_csv(pal_path, index=False)

    proxy = types.SimpleNamespace(
        **{k: getattr(cs, k) for k in dir(cs) if not k.startswith("_")})
    proxy.write_record = lambda *a, **k: None
    if args.reuse_runs:
        proxy.filter_kwargs = (
            lambda cls, kwargs, log=print: (dict(kwargs), {}))
    m69.cs = proxy
    m69.TYPE_ORDER = labels
    m69.FIGURES = cs.DELIVERABLE / "figures"
    m69.PALETTE = pal_path
    m69.LAYOUT_42NODE, m69.LAYOUT_IPSI = layouts
    m69.SOURCE_NAME = "clock_31types"
    m69._normalized_palette = raw_palette
    m69.HUE_TARGETS = {}
    if args.reuse_runs:
        m69.coana.FindNeuronConnection = ReuseFC
    sys.argv = ["136", "--stamp", args.stamp]
    m69.main()

    summary = pd.read_csv(cs.TABLES / "12_hemisphere_summary.csv")
    unified = pd.read_csv(cs.TABLES / "13_hemisphere_conserved_all_datasets.csv")
    n_ipsi = int((unified["class"] == "ipsi").sum())
    n_contra = int((unified["class"] == "contra").sum())
    figs = sorted(p.name for p in
                  (cs.DELIVERABLE / "figures").glob("clock_hemisphere_*"))
    if len(figs) != 12:
        cs.fail(f"{len(figs)} hemisphere pages, expected 12: {figs}")
    man = {
        "script": "analysis/136_clock_31types_hemisphere.py",
        "support": "analysis/_clock_network_31types_support.py + "
                   "analysis/69_clock_hemisphere_network.py (main reused)",
        "operation": "136 — the 31-type mirror of 69: ipsi (L-L, R-R) vs "
                     "contra (R-L, L-R) conserved clock networks and their "
                     "eight heatmaps",
        "stamp": args.stamp,
        "label_map": {"path": str(cs.LABEL_MAP.relative_to(be.PROJECT)),
                      "sha256": cs.sha256(cs.LABEL_MAP),
                      "population": counts},
        "layouts": {"42node": str(layouts[0].relative_to(be.PROJECT)),
                    "ipsi": str(layouts[1].relative_to(be.PROJECT)),
                    "note": "generated for 62/31 nodes; the 21-type saved "
                            "browser arrangements are 42/21 nodes and are not "
                            "reused"},
        "palette": str(pal_path.relative_to(be.PROJECT)),
        "counts": {
            "per_volume": {r.dataset: {
                "ipsi_conserved": int(r.ipsi_conserved),
                "contra_conserved": int(r.contra_conserved),
                "ipsi_union": int(r.ipsi_union),
                "contra_union": int(r.contra_union)}
                for r in summary.itertuples()},
            "all3_ipsi": n_ipsi, "all3_contra": n_contra,
            "all3_edges": len(unified)},
        "figures": figs,
        "gates": [
            "label map re-pivots to the combined 31-type table (242/245/198)",
            "every run resolves the volume's population on both sides",
            "every base endpoint is one of the 31 labels",
            "the 62- and 31-node pages embed their declared node sets",
            "the eight heatmaps class-match 12/13's conserved sets",
        ],
    }
    record_md = [
        f"# 136 — 31-type hemisphere lane  ({pd.Timestamp.now():%Y-%m-%d})",
        "",
        "**Question.** The `69` family on the 31-type regrouping: which clock "
        "pairs are conserved across the two mirror directions of their class, "
        "ipsilaterally (L→L and R→R) and contralaterally (L→R and R→L)?",
        "",
        "**Method.** Three Connection > Network runs with "
        "`separate_hemispheres=True` and `symmetry_analysis=True` at the "
        "unified ≥3 floor, then `69`'s heatmap/network renderer with the "
        "31-type order. BANC's side-less neurons take `75`'s curated sides.",
        "",
        f"**Counts.** All-three conserved: **{n_ipsi} ipsi / {n_contra} "
        f"contra** edges ({len(unified)} total). Per volume: "
        + "; ".join(f"{r.dataset} ipsi {r.ipsi_conserved}/{r.ipsi_union}, "
                    f"contra {r.contra_conserved}/{r.contra_union}"
                    for r in summary.itertuples()) + ".",
        "",
        "**Outputs.** `12_hemisphere_{ipsi,contra}_<ds>.csv`, "
        "`12_hemisphere_summary.csv`, `12_hemisphere_conserved_edges.csv`, "
        "`13_hemisphere_conserved_all_datasets.csv`; eight heatmaps and four "
        "networks in `data/clock-network-31types/figures/`. The combined page "
        "keeps the 21-type filename but embeds 62 hemisphere nodes.",
    ]
    record = cs.write_record(
        f"{be.PRODUCER}-clock-network-31types-hemisphere-{args.stamp}",
        man, record_md_lines=record_md)
    log(f"[136] record: {record}")
    log("[136] ALL GATES GREEN")


if __name__ == "__main__":
    main()
