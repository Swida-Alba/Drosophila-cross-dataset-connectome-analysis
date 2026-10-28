#!/usr/bin/env python
"""141 — the 32-type intra-clock network figures (per volume).

Question
    The per-volume pictures of `140`'s direct network: each volume's own
    32 x 32 clock matrix, as the synapse heatmap and as the dominant-
    transmitter heatmap. They mirror the 21-type per-volume pages
    (`clock_network_{FAFB,MCNS,BANC}_heatmap.html` and
    `..._transmitter_heatmap.html`) file-for-file.

How
    Network pages: `140`'s type-edge tables, every 32 x 32 cell filled with
    the volume key, a two-point white -> theme colormap pinned 0-800, axis
    names in the theme hue.
    Transmitter pages: the 65 bodyId pass (`nt_net_<ds>_v4`) re-labelled to
    the 32 types with the 32-type LabelMapper; per type-edge the dominant
    known presynaptic transmitter (unknown/unclear dropped, a tie = mixed),
    the 100% consistency rule for the dotted outline, white -> NT ramps, and
    the baked BANC transmitter preset (metric Adj. Ratio, sqrt, ceilings 0.30).
    The derived per-edge NT table is tracked beside the network tables.

Inputs
    `data/clock-network-32types/tables/01_baseline_network_<ds>_type_edges.csv`
    `data/processed/clock_network/nt_net_<abbrev>_v*/data_details/connection_info_bodyId.csv`
        (the 65 bodyId pass; only its per-edge `nt_type_pre` is used)
    `data/clock_validated_32types/LabelMapper_clock_32types_FAFB-MCNS-BANC.json`
    `data/clock_validated_32types/clock_32types_dictionary.csv` (type order)

Outputs
    `data/clock-network-32types/figures/clock_network_{FAFB,MCNS,BANC}_heatmap.html`
    `.../clock_network_{FAFB,MCNS,BANC}_transmitter_heatmap.html`
    `data/clock-network-32types/tables/07_nt_per_type_edge_<ds>.csv`
    `data/clock-network-32types/figures/README.md`
    record `<date>_type_mapper-clock-network-32types-figures-<stamp>/`.

Gates
    32 labels in every table/page; all 32 x 32 cells styled; the page carries
    the style machinery, the category colours and (transmitter) the dotted
    outline map; every 07 edge is one of the 32 network edges; every page is
    above 200 kB.
"""
import argparse
import importlib.util
import json
from datetime import datetime
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parents[0]
import sys
sys.path.insert(0, str(HERE))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
from vispath_pkg import VisualizePath  # noqa: E402


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


m65 = _load("m65", "65_clock_edge_transmitter.py")
m66 = _load("m66", "66_clock_conservation_heatmap.py")

VALIDATED32 = be.PROJECT / "data" / "clock_validated_32types"
DICTIONARY = VALIDATED32 / "clock_32types_dictionary.csv"
LABEL_MAP = VALIDATED32 / "LabelMapper_clock_32types_FAFB-MCNS-BANC.json"
DELIVERABLE = be.PROJECT / "data" / "clock-network-32types"
TABLES = DELIVERABLE / "tables"
FIGURES = DELIVERABLE / "figures"
NT_ROOT = be.PROCESSED / "clock_network"
DATASETS = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns:v1.0",
            "BANC": "banc_v888"}
ABBREV = {"flywire_FAFB_v783": "fafb_v783", "male-cns:v1.0": "mcns_v1_0",
          "banc_v888": "banc_v888"}
SAFE = {ds: cs.SAFE[ds] for ds in DATASETS.values()}
VOL = {"flywire_FAFB_v783": "FAFB", "male-cns:v1.0": "MCNS",
       "banc_v888": "BANC"}


def type_order():
    """The canonical order: the 32-type label map's own custom_label list."""
    labels = list(json.loads(LABEL_MAP.read_text(encoding="utf-8"))
                  ["source_mapping"]["custom_label"])
    if len(labels) != 32 or len(set(labels)) != 32:
        cs.fail(f"{LABEL_MAP.name}: not the 32 unique labels")
    return labels


def label_map():
    m = json.loads(LABEL_MAP.read_text(encoding="utf-8"))
    labels = list(m["source_mapping"]["custom_label"])
    per_ds = {ds: [list(x) for x in m["source_mapping"][ds]] for ds in DATASETS.values()}
    if len(labels) != 32:
        cs.fail(f"{LABEL_MAP.name}: {len(labels)} labels")
    return labels, per_ds


def nt_body_csv(ds, nt_run=None):
    """The 65 bodyId table for one volume (explicit run root or newest)."""
    abbrev = ABBREV[ds]
    if nt_run:
        roots = [Path(nt_run)]
    else:
        roots = sorted(NT_ROOT.glob(f"nt_net_{abbrev}_v*"),
                       key=lambda p: p.stat().st_mtime, reverse=True)
    for root in roots:
        for f in root.rglob("connection_info_bodyId.csv"):
            return f, root
    return None, None


def build_nt_table(ds, labels, members, nt_run, log, figure_only):
    """Per-edge NT counts for the 32 labels, from the 65 bodyId pass."""
    out = TABLES / f"07_nt_per_type_edge_{SAFE[ds]}.csv"
    base = pd.read_csv(TABLES / f"01_baseline_network_{SAFE[ds]}_type_edges.csv",
                       dtype={"type_pre": str, "type_post": str})
    base_pairs = set(zip(base["type_pre"], base["type_post"]))
    if figure_only and out.is_file():
        nt = pd.read_csv(out, dtype={"edge": str})
        log(f"[141] {ds}: reuse {out.name} ({len(nt)} NT edges)")
    else:
        body, root = nt_body_csv(ds, nt_run)
        if body is None:
            if out.is_file():
                log(f"[141] {ds}: no 65 bodyId run; reuse {out.name}")
                nt = pd.read_csv(out, dtype={"edge": str})
            else:
                cs.fail(f"{ds}: no 65 bodyId run and no {out.name}")
        else:
            label_of = {}
            for typ, ids in zip(labels, members[ds]):
                for bid in ids:
                    label_of[str(bid)] = typ
            body_df = pd.read_csv(body, dtype=str, keep_default_na=False)
            n0 = len(body_df)
            body_df = body_df[body_df.bodyId_pre.isin(label_of)
                              & body_df.bodyId_post.isin(label_of)].copy()
            if len(body_df) != n0:
                log(f"[141] {ds}: dropped {n0-len(body_df)} bodyId rows "
                    "outside the 32 roster")
            body_filtered = (cs.PROCESSED_RUNS
                             / f"nt_body_32types_{ABBREV[ds]}.csv")
            body_filtered.parent.mkdir(parents=True, exist_ok=True)
            body_df.to_csv(body_filtered, index=False)
            edges = m65.edge_transmitters(body_filtered, label_of,
                                          cs.live_nt_map(), log)
            keep = [e for e in edges if e.split(" -> ")[0] in set(labels)
                    and e.split(" -> ")[1] in set(labels)]
            if len(keep) != len(edges):
                cs.fail(f"{ds}: {len(edges)-len(keep)} NT edges outside the 32 labels")
            rows = []
            for edge in sorted(keep):
                v = edges[edge]
                rows.append({"edge": edge, "distinct_nts": v["distinct_nts"],
                             "n_distinct": v["n_distinct"],
                             "nt_counts": v["nt_counts"],
                             "n_edges": v["n_edges"],
                             "majority_nt": v["majority_nt"],
                             "consistent": v["consistent"]})
            nt = pd.DataFrame(rows)
            pairs = {tuple(e.split(" -> ")) for e in nt["edge"]}
            extra = pairs - base_pairs
            if extra:
                cs.fail(f"{ds}: {len(extra)} NT edges absent from the 32 network "
                        f"table: {sorted(extra)[:5]}")
            nt.to_csv(out, index=False)
            log(f"[141] {ds}: {out.name} <- {body.relative_to(be.PROJECT)} "
                f"({len(nt)} NT edges, {int((~nt['consistent']).sum())} "
                "inconsistent)")
    pairs = {tuple(e.split(" -> ")) for e in nt["edge"]}
    missing = base_pairs - pairs
    if missing:
        log(f"[141] {ds}: {len(missing)} network edges have no bodyId NT row "
            "(drawn unknown)")
    return nt


def render32(base_df, cell_fill, cell_outline, fill_scale, name, log,
             fill_label=None, fill_range=None):
    present = set(zip(base_df["source"], base_df["target"]))
    labels = set(base_df["source"]) | set(base_df["target"])
    if labels - set(TYPE32):
        cs.fail(f"{name}: edges outside the 32 labels: "
                f"{sorted(labels - set(TYPE32))[:6]}")
    for key in list(cell_fill) + list(cell_outline):
        if key[0] not in TYPE32_SET or key[1] not in TYPE32_SET:
            cs.fail(f"{name}: style key {key} names a non-32 label")
    cats = {str(v) for v in cell_fill.values()}
    missing = cats - {str(k) for k in fill_scale}
    if missing:
        cs.fail(f"{name}: fill categories with no colour: {sorted(missing)}")
    log(f"[141] {name}: {len(present)} edges, {len(cell_fill)} filled, "
        f"{len(cell_outline)} outlined")
    FIGURES.mkdir(parents=True, exist_ok=True)
    vp = VisualizePath(path_file=base_df, output_folder=str(FIGURES),
                       showfig=False, verbose=False)
    vp.base_filename = name
    vp.build_network()
    out = vp.create_heatmap(cell_fill=cell_fill, cell_outline=cell_outline,
                            fill_scale=fill_scale, fill_label=fill_label,
                            fill_range=fill_range,
                            custom_row_order=TYPE32,
                            custom_col_order=TYPE32,
                            node_universe=TYPE32,
                            init_clustered=False)
    out = Path(out) if out else None
    if not (out and out.is_file() and out.stat().st_size > 200_000):
        cs.fail(f"{name}: heatmap not written / too small: {out}")
    html = out.read_text(encoding="utf-8")
    if "cellStyleFields" not in html:
        cs.fail(f"{name}: emitted page carries no style field")
    if cell_outline and "cellOutlineMap" not in html:
        cs.fail(f"{name}: emitted page lacks the outline map")
    for cat in cats:
        if f'"{cat}"' not in html:
            cs.fail(f"{name}: category {cat!r} missing from the page")
    for t in TYPE32:
        if f'"{t}"' not in html:
            cs.fail(f"{name}: label {t!r} missing from the page")
    if fill_label and fill_label not in html:
        cs.fail(f"{name}: fill label {fill_label!r} missing")
    log(f"[141]   wrote {out.relative_to(be.PROJECT)} "
        f"({out.stat().st_size:,} bytes)")
    return str(out.relative_to(be.PROJECT))


def network_page(ds, log):
    d = pd.read_csv(TABLES / f"01_baseline_network_{SAFE[ds]}_type_edges.csv")
    edges = pd.DataFrame({
        "source": d["type_pre"].astype(str).str.strip(),
        "target": d["type_post"].astype(str).str.strip(),
        "weight": pd.to_numeric(d["weight"], errors="coerce").fillna(0),
        "ratio": pd.to_numeric(d["connection_ratio"], errors="coerce").fillna(0),
        "ratio_adj": pd.to_numeric(d["connection_ratio_adj"],
                                    errors="coerce").fillna(0)})
    vol = VOL[ds]
    fill = {(a, b): vol for a in TYPE32 for b in TYPE32}
    page = render32(edges, fill, {}, {vol: ["#ffffff", m66.THEME_HEX[vol]]},
                    f"clock_network_{vol}", log,
                    fill_label=f"{vol} synapses", fill_range=m66.CLASS_RANGE)
    m66._apply_dataset_tick_color(page, m66.THEME_HEX[vol], log)
    return page


def transmitter_page(ds, nt, log):
    e = pd.read_csv(TABLES / f"01_baseline_network_{SAFE[ds]}_type_edges.csv")
    lut = {}
    for r in nt.itertuples():
        a_, b_ = [str(x).strip() for x in str(r.edge).split(" -> ", 1)]
        lut[f"{a_} -> {b_}"] = (str(r.nt_counts), bool(r.consistent))
    edges = pd.DataFrame({
        "source": e["type_pre"].astype(str).str.strip(),
        "target": e["type_post"].astype(str).str.strip(),
        "weight": pd.to_numeric(e["weight"], errors="coerce").fillna(0),
        "ratio": pd.to_numeric(e["connection_ratio"], errors="coerce").fillna(0),
        "ratio_adj": pd.to_numeric(e["connection_ratio_adj"],
                                    errors="coerce").fillna(0)})
    combo, cons, tally = {}, {}, {}
    for r in edges.itertuples():
        key = (r.source, r.target)
        row = lut.get(f"{r.source} -> {r.target}")
        if row is None:
            cat, consistent = "unknown", None
        else:
            nt_counts, consistent = row
            nt_name, state = m66._majority_nt(nt_counts)
            cat = (m66.NT_ABBREV.get(nt_name, nt_name) if state == "ok"
                   else ("mixed" if state == "tie" else "unknown"))
        combo[key] = cat
        cons[key] = consistent
        tally[cat] = tally.get(cat, 0) + 1
    outline = {(a_, b_): {"dash": "dot", "color": "#1A1A1A", "width": 2}
               for (a_, b_), c in cons.items() if c is False}
    scale = {}
    for cat in set(combo.values()):
        if cat == "unknown":
            scale[cat] = [m66.NT_COLORS["unknown"], m66.NT_COLORS["unknown"]]
        elif cat == "mixed":
            scale[cat] = ["#BFBFBF", "#BFBFBF"]
        else:
            raw = {v: k for k, v in m66.NT_ABBREV.items()}.get(cat, cat)
            scale[cat] = m66.TX_RAMPS.get(
                raw, ["#ffffff", m66.NT_COLORS[raw]])
    scale["0 none"] = "#ffffff"
    fill = {(a_, b_): combo.get((a_, b_), "0 none")
            for a_ in TYPE32 for b_ in TYPE32}
    vol = VOL[ds]
    page = render32(
        edges, fill, outline, scale, f"clock_network_{vol}_transmitter", log,
        fill_label=(f"{vol} dominant transmitter (shade = active metric; "
                    "dotted = not 100% consistent within the pair; "
                    "grey = unknown / mixed)"),
        fill_range=m66.CLASS_RANGE)
    m66._apply_dataset_tick_color(page, m66.THEME_HEX[vol], log)
    m66._apply_transmitter_preset(page, sorted(set(combo.values())), log)
    log(f"[141]   {vol} transmitter categories: {tally}")
    return page, tally, len(outline)


def write_figures_readme(figures, tallies, outlines):
    rows = []
    for ds, vol in VOL.items():
        rows.append(f"| `clock_network_{vol}_heatmap.html` | {vol}'s 32 x 32 "
                    "matrix, two-point white -> theme over 0–800 |")
        rows.append(f"| `clock_network_{vol}_transmitter_heatmap.html` | "
                    f"{vol}'s 32 x 32 matrix, dominant known presynaptic NT; "
                    "white -> NT ramps; dotted = not 100% consistent; the "
                    f"baked BANC preset (Adj. Ratio, sqrt, 0.30 ceilings); "
                    f"{tallies[ds]}, {outlines[ds]} dotted edges |")
    text = """# `data/clock-network-32types/figures`

The per-volume pictures of the 32-type intra-clock direct network (`140`),
mirroring the 21-type per-volume pages in `../../clock-network/figures/`.

| file | encoding |
|---|---|
""" + "\n".join(rows) + """

The network pages use `140`'s type-edge tables; every 32 x 32 cell is priced
by the volume key, so absent cells read white at 0 and the shared 0–800 scale
matches the 21-type pages. The transmitter pages map the 65 bodyId pass
(`nt_net_<ds>_v4`) to the 32 labels, take the majority known presynaptic
transmitter after dropping unknown/unclear (a tie among known calls is
`mixed`, no known call is `unknown`), and use the 65 100% rule: any bodyId
disagreement inside the type pair gets a dotted outline, even when a majority
names a transmitter. Row/column names are drawn in the volume's theme hue.
The derived per-edge NT table is `../tables/07_nt_per_type_edge_<ds>.csv`.
"""
    (FIGURES / "README.md").write_text(text, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="141 32-type network figures")
    ap.add_argument("--only", default="fafb,mcns,banc")
    ap.add_argument("--stamp", default="v1")
    ap.add_argument("--nt-run", default=None,
                    help="explicit 65 bodyId run folder (default: newest nt_net_<ds>_v*)")
    ap.add_argument("--figure-only", action="store_true",
                    help="redraw from the tracked 07 tables without re-reading the bulk bodyId run")
    args = ap.parse_args()
    pick = {"fafb": "flywire_FAFB_v783", "mcns": "male-cns:v1.0",
            "banc": "banc_v888"}
    want = [pick[k.strip()] for k in args.only.split(",") if k.strip()]
    log = lambda *a: print(*a, flush=True)  # noqa: E731
    global TYPE32, TYPE32_SET
    TYPE32 = type_order()
    TYPE32_SET = frozenset(TYPE32)
    labels, members = label_map()
    if labels != TYPE32:
        cs.fail("the 32-type dictionary and LabelMapper disagree on order")
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    log(f"[141] 32-type network figures — {datetime.now():%Y-%m-%d %H:%M:%S} "
        f"stamp={args.stamp}")

    figures, tallies, outlines = {}, {}, {}
    for ds in want:
        nt = build_nt_table(ds, labels, members, args.nt_run, log,
                            args.figure_only)
        page = network_page(ds, log)
        tpage, tally, n_out = transmitter_page(ds, nt, log)
        figures[ds] = {"network": page, "transmitter": tpage}
        tallies[ds] = tally
        outlines[ds] = n_out
    write_figures_readme(figures, tallies, outlines)

    topic = f"{be.PRODUCER}-clock-network-32types-figures-{args.stamp}"
    manifest = {
        "script": "analysis/141_clock_32types_figures.py",
        "operation": "141 — per-volume pictures of the 32-type intra-clock "
                     "direct network: the synapse matrix and the dominant-"
                     "transmitter matrix, mirroring the 21-type pages",
        "stamp": args.stamp,
        "inputs": {
            "network_tables": [str((TABLES / f"01_baseline_network_{SAFE[ds]}_type_edges.csv")
                                   .relative_to(be.PROJECT)) for ds in want],
            "nt_tables": [str((TABLES / f"07_nt_per_type_edge_{SAFE[ds]}.csv")
                              .relative_to(be.PROJECT)) for ds in want],
            "label_map": str(LABEL_MAP.relative_to(be.PROJECT)),
            "type_order": str(LABEL_MAP.relative_to(be.PROJECT)),
        },
        "figures": figures,
        "transmitter_categories": {ds: tallies[ds] for ds in want},
        "dotted_outlines": outlines,
        "gates": [
            "32 labels in every table and page",
            "all 32 x 32 cells are styled",
            "every 07 edge is one of the 32 network edges",
            "the network pages are white->theme on 0-800; the transmitter "
            "pages carry the white->NT ramps and the dotted outline map",
            "every page is above 200 kB",
        ],
    }
    record_md = [
        f"# 141 — 32-type intra-clock network figures  ({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** What do the 32-type intra-clock direct network's three "
        "volumes look like as matrices, on the same visual basis as the "
        "21-type per-volume pages?",
        "",
        "**Pages.** `data/clock-network-32types/figures/`: for each volume a "
        "`clock_network_<ds>_heatmap.html` (32 x 32, white -> theme, 0-800) "
        "and a `clock_network_<ds>_transmitter_heatmap.html` (dominant known "
        "presynaptic NT, white -> NT ramps, dotted = not 100% consistent, "
        "baked BANC preset). See `figures/README.md`.",
        "",
        "**Method.** Network pages read `140`'s type-edge tables. Transmitter "
        "pages map the 65 bodyId pass to the 32 labels and apply the same "
        "majority/100% rule as the 21-type pages; the derived per-edge NT "
        "table is `tables/07_nt_per_type_edge_<ds>.csv`.",
        "",
        f"**Transmitter tallies.** " + "; ".join(
            f"{ds}: {tallies[ds]} ({outlines[ds]} dotted)"
            for ds in want) + ".",
        "",
        "**Scope.** Only the per-volume intra-clock pages are mirrored; the "
        "conservation/hemisphere/relay pages remain 21-type.",
    ]
    record = cs.write_record(topic, manifest, record_md_lines=record_md)
    log(f"[141] record: {record}")
    log("[141] ALL GATES GREEN")


if __name__ == "__main__":
    main()
