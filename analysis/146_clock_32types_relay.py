#!/usr/bin/env python
"""146 — 32-type one-interlayer relay lane (the mirror of 77 + 79).

Question
    Which 32-type clock pairs connect only through one non-clock neuron (no
    direct synapse at any weight), per volume and conserved across volumes;
    then the relay-resolved networks of the conserved routes.

How
    `77`'s Complete-Paths backend query (source = target = the 685 clock
    bodyIds, `max_interlayer=1`, standard ≥3) is re-run with the 32-type label
    map, then `79`'s page family is driven with the 32-type order and palette.
    `79`'s page gates now read their expected counts from the data (the
    21-type numbers stay the values it happens to produce).

Inputs   DROCAT Paths backend; the 32-type label map and `01` tables.
Outputs  `data/clock-network-32types/tables/16_one_interlayer_*`;
         `data/clock-network-32types/figures/clock_one_interlayer_*`.
"""
import argparse
import importlib.util
import json
import types
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[0]))
import _clock_network_32types_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402


def _load(name, file):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(file))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


m77 = _load("m77", "77_clock_one_interlayer.py")
m79 = _load("m79", "79_clock_relay_network.py")
m79.m69.WEIGHT_BINS = cs.PATH_WEIGHT_BINS


def raw_palette(palette):
    """The 32-type production palette as-is (its light/dark pairs are the
    family cue; forcing one S/L would leave only six distinct hues)."""
    colors = {str(t): str(c).strip() for t, c in
              zip(palette["fafb_type"], palette["color"])}
    if len(set(colors.values())) != len(colors):
        cs.fail("32-type network palette has duplicate hexes")
    return colors, 0.0, 0.0, 0.0, 0.0


def main():
    ap = argparse.ArgumentParser(description="146 32-type relay lane")
    ap.add_argument("--stamp", default="v1")
    ap.add_argument("--skip-77", action="store_true",
                    help="reuse the existing 77 run folder")
    args = ap.parse_args()
    log = lambda *a: print(*a, flush=True)  # noqa: E731
    log(f"[146] 32-type relay lane — {pd.Timestamp.now():%Y-%m-%d %H:%M:%S} "
        f"stamp={args.stamp}")
    labels, _per_ds, counts = cs.gate_label_map(log=log)
    if len(labels) != 32:
        cs.fail(f"label map has {len(labels)} labels")

    def proxy():
        p = types.SimpleNamespace(
            **{k: getattr(cs, k) for k in dir(cs) if not k.startswith("_")})
        p.write_record = lambda *a, **k: None
        return p

    # 1) 77: the backend query + the 16_* tables.
    m77.cs = proxy()
    m77.CLOCK = set(labels)
    m77.EXPECTED_POOL = 684
    sys.argv = ["146", "--stamp", args.stamp] + (
        ["--reuse-run", f"clock_net_one_interlayer_{args.stamp}"]
        if args.skip_77 else [])
    m77.main()

    # 2) 79: the pair / relay / resolved / conserved pages.
    run_name = f"clock_net_one_interlayer_{args.stamp}"
    pal = pd.read_csv(cs.VALIDATED / "type32_palette.csv", dtype=str).rename(
        columns={"type32": "fafb_type", "hex": "color"})
    pal["color"] = pal["fafb_type"].map(cs.normalized_clock_colors())
    pal["family"] = ""
    cs.PROCESSED_RUNS.mkdir(parents=True, exist_ok=True)
    pal_path = cs.PROCESSED_RUNS / "type32_network_palette.csv"
    pal.to_csv(pal_path, index=False)
    m79.cs = proxy()
    m79.TYPE_ORDER = labels
    m79.FIGURES = cs.DELIVERABLE / "figures"
    m79.m69.PALETTE = pal_path
    m79.m69._normalized_palette = raw_palette
    m79.m69.HUE_TARGETS = {}
    sys.argv = ["146", "--stamp", args.stamp, "--run-root", run_name]
    m79.main()

    summary = pd.read_csv(cs.TABLES / "16_one_interlayer_summary.csv")
    shared = pd.read_csv(cs.TABLES / "16_one_interlayer_shared.csv")
    cons = shared[shared["volumes"] == 3]
    figs = sorted(p.name for p in
                  (cs.DELIVERABLE / "figures").glob("clock_one_interlayer_*"))
    if len(figs) != 6:
        cs.fail(f"{len(figs)} relay pages, expected 6: {figs}")

    man = {
        "script": "analysis/146_clock_32types_relay.py",
        "support": "analysis/_clock_network_32types_support.py + "
                   "analysis/77_clock_one_interlayer.py + "
                   "analysis/79_clock_relay_network.py (mains reused)",
        "operation": "146 — the 32-type mirror of 77 + 79: one-interlayer "
                     "non-clock relay connections at >=3 with no direct "
                     "synapse, and the relay networks",
        "stamp": args.stamp,
        "node_colors": cs.NODE_COLORS_NOTE,
        "node_hover": "relay nodes carry per-dataset names (FAFB / MCNS / BANC) in the node hover; class nodes add the volume count",
        "node_label_rule": "relay class nodes label MCNS(FAFB) when the two names differ, plain MCNS when equal; BANC spellings and multi-name sets stay in the hover",
        "edge_alpha": cs.PATH_STRENGTH_NOTE,
        "run_folder": str((cs.PROCESSED_RUNS / run_name).relative_to(be.PROJECT)),
        "label_map": {"path": str(cs.LABEL_MAP.relative_to(be.PROJECT)),
                      "sha256": cs.sha256(cs.LABEL_MAP),
                      "population": counts},
        "backend": "comparison.ComparisonAnalyzer, path_mode='all', "
                   "max_interlayer=1, standard >=3, source=target=685 clock "
                   "bodyIds",
        "counts": {
            "per_volume": {r.dataset: {
                "kept_pairs": int(r.kept_pairs),
                "kept_paths": int(r.kept_paths),
                "relays": int(r.relays),
                "strongest_min_weight": int(r.strongest_min_weight)}
                for r in summary.itertuples()},
            "shared_ge2": len(shared),
            "conserved_in_3": len(cons),
        },
        "figures": figs,
        "palette": str(pal_path.relative_to(be.PROJECT)),
        "gates": [
            "label map re-pivots to the combined 32-type table (242/245/198)",
            "the run resolves the 685 bodyIds",
            "each volume's length-1 pairs equal 01's 32-type edge set",
            "every kept path has one non-clock intermediate",
            "every kept pair has no direct synapse at any weight",
            "the six relay pages embed their declared nodes/edges",
        ],
    }
    record_md = [
        f"# 146 — 32-type one-interlayer relay lane  "
        f"({pd.Timestamp.now():%Y-%m-%d})",
        "",
        "**Question.** Which 32-type clock pairs connect only through one "
        "non-clock neuron — no direct synapse at any weight — and what do the "
        "conserved relay networks look like on the finer grouping?",
        "",
        "**Method.** `77`'s Complete-Paths run (`path_mode='all'`, "
        "`max_interlayer=1`, standard ≥3, source = target = the 685 clock "
        "bodyIds) with the 32-type label map, then `79`'s page family with "
        "the 32-type order and the production 32-type palette.",
        "",
        "**Counts.** "
        + "; ".join(f"{r.dataset} {r.kept_pairs} pairs / {r.kept_paths} "
                    f"paths over {r.relays} relays"
                    for r in summary.itertuples())
        + f". Qualifying in ≥2 volumes: **{len(shared)}**; conserved in all "
          f"three: **{len(cons)}**.",
        "",
        "**Outputs.** `16_one_interlayer_{paths,pairs,summary,shared}` tables "
        "and six pages: the conserved pair network, the resolved-intermediate "
        "page, the all-conserved-paths page and one relay page per volume.",
        "",
        cs.NODE_COLORS_MD,
        "",
        cs.STRENGTH_MD,
        cs.NODE_HOVER_MD,
        "",
        cs.NODE_LABEL_MD,
    ]
    record = cs.write_record(
        f"{be.PRODUCER}-clock-network-32types-relay-{args.stamp}",
        man, record_md_lines=record_md)
    log(f"[146] record: {record}")
    log("[146] ALL GATES GREEN")


if __name__ == "__main__":
    main()
