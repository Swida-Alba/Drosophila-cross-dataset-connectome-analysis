#!/usr/bin/env python
"""120 — per-dataset top-3 diagnostic pages for modules without a shared page.

Question
    The shared type-level output is sparse; which modules have per-dataset
    type-level paths even when no exact FAFB+MCNS shared path exists?

Inputs
    the `119` type-level frames/catalog and its shared summary
    DROCAT direct connection fetch for BANC support

Outputs
    data/clock-paths/modules/3pct/figures/<direction>/<module>_<ds>_3pct_top3_diagnostic.html
    data/clock-paths/modules/3pct/tables/<direction>/<module>/<ds>_3pct_top3_diagnostic_{paths,edges,nodes}.csv
    data/clock-paths/modules/3pct/tables/diagnostic_summary.csv

Rule
    Diagnostic only: one volume, top-3 per (source type, target) pair, no
    shared-page claim. A module with a shared page is not repeated here.
"""
import argparse
import importlib.util
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))

spec = importlib.util.spec_from_file_location(
    "m119", Path(__file__).with_name("119_module_type_3pct_views.py"))
m119 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m119)
m86, m89, m117 = m119.m86, m119.m89, m119.m117

DIRS = ("input", "output")


def log(*a):
    print(*a, flush=True)


def dataset_edge_labels(edges, lab):
    out = {}
    for r in edges.itertuples(index=False):
        rec = {lab: (f"{getattr(r, 'weight_'+lab):g} wt / "
                     f"{getattr(r, 'ratio_'+lab):.5g} ratio / "
                     f"{getattr(r, 'adj_'+lab):.5g} adj"
                     if pd.notna(getattr(r, "weight_"+lab)) else "absent"),
               "BANC direct": (f"{r.banc_direct_weight:g} wt / "
                               f"{r.banc_direct_ratio:.5g} ratio / "
                               f"{r.banc_direct_adj:.5g} adj"
                               if (pd.notna(r.banc_direct_weight)
                                   and pd.notna(r.banc_direct_ratio))
                               else "absent"),
               "NT": r.nt_votes, "Paths": int(r.n_shared_paths)}
        out[(r.source, r.target)] = rec
    return out


def render_dataset_view(paths, by_path, direct, mapper, direction, module,
                        lab, threshold, out_html, cat, c, names,
                        note_extra=""):
    m119.m86.set_alpha_rules(threshold)
    edges = m117.shared_edges(paths, by_path, direct, (lab,))
    if edges.empty:
        return None, None
    relay_nodes = [n for n in set(edges.source) | set(edges.target)
                   if "::" not in n and n not in m119.CLOCK]
    relay_info = m117.node_names(relay_nodes, by_path, mapper) \
        if relay_nodes else {}
    names_all = dict(names)
    names_all.update(relay_info)
    nodes = m119.make_nodes(edges, names_all, direction, module, cat, c)
    labels = dataset_edge_labels(edges, lab)
    out_dir = out_html.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    m86.render_network(
        edges, nodes, labels,
        {"all3": set(), "shared_fig": {lab: set(paths)},
         "shared_all": {lab: set(paths)},
         "selected_all": set(paths), "selected_fig": set(paths)},
        out_html, "support", base_filename=out_html.stem,
        note_override=(
            f"{module} {'-> clock' if direction == 'input' else '<- clock'}"
            f", {lab} diagnostic (single volume), {threshold*100:g} %: "
            f"top-3 per pair, {len(paths)} paths. Not a shared page."
            + (f" {note_extra}" if note_extra else "")),
        metric_label=f"Synapses ({lab})",
        unknown_nt_label="No NT consensus", network_layout="cose-bilkent",
        layout_randomize=True,
        group_colors={"BANC supported": "#6B7280",
                      "Shared (BANC absent)": "#6B7280"},
        out_dir=out_dir)
    return edges, nodes


def main():
    ap = argparse.ArgumentParser(description="120 diagnostics")
    ap.add_argument("--split-threshold", type=int, default=100)
    args = ap.parse_args()
    log(f"[120] diagnostics — {datetime.now():%Y-%m-%d %H:%M:%S}")
    snap = m89.get_mapper_snapshot()
    if not snap.loaded:
        cs.fail("type mapper unavailable")
    mapper = snap.mapper
    cat, c, names = m119.load_catalog()
    m86.apply_nt_palette()
    shared_summary = pd.read_csv(m119.TABLES / "module_network_summary.csv")
    bodies = m119.type_bodies(mapper, cat, c)
    rows = []
    for direction in DIRS:
        frames = m119.load_frames(direction, mapper, cat, names)
        by_path = {lab: frames[lab].drop_duplicates("path").set_index("path")
                   for lab in m119.LABELS}
        have = set(shared_summary.loc[shared_summary.direction == direction,
                                      "module"])
        wanted = (m119.INPUT_MODULES if direction == "input"
                  else m119.OUTPUT_MODULES) - have
        if not wanted:
            continue
        # one direct table for all diagnostic edges in this direction
        all_edges = set()
        for lab in m119.LABELS:
            df = frames[lab]
            for p in df.path:
                toks = p.split("->")
                if ((direction == "input" and toks[0].split("::", 1)[0] in wanted)
                        or (direction == "output"
                            and toks[-1].split("::", 1)[0] in wanted)):
                    all_edges |= set(zip(toks, toks[1:]))
        direct, direct_rows = m119.direct_tables(all_edges, bodies, f"{direction}-diag")
        out_dir = m119.TABLES / direction
        direct_rows.to_csv(out_dir / "diagnostic_direct_edges.csv", index=False)
        for module in sorted(wanted):
            for lab in m119.LABELS:
                df = frames[lab]
                df = df[(df.source_group == module) if direction == "input"
                        else (df.target_group == module)]
                if df.empty:
                    continue
                df = df.sort_values(
                    ["source", "target", "min_ratio_adj", "min_weight", "path"],
                    ascending=[True, True, False, False, True])
                df["pair_rank"] = df.groupby(["source", "target"]).cumcount() + 1
                df["pair_accepted"] = df.groupby(
                    ["source", "target"])["path"].transform("size")
                top3 = df[df.pair_rank <= 3].copy()
                if top3.empty:
                    continue
                stem = (f"{module}-to-clock_{lab}_3pct_top3_diagnostic"
                        if direction == "input"
                        else f"clock-to-{module}_{lab}_3pct_top3_diagnostic")
                # Split a dense diagnostic by its clock endpoint; the
                # combined page is removed, not kept as a hairball.
                groups = [("", top3)]
                dense = (len(top3) > args.split_threshold
                         or len({(a, b) for p in top3.path
                                 for a, b in zip(p.split("->"), p.split("->")[1:])}) > 150)
                if dense:
                    key = "target" if direction == "input" else "source"
                    groups = [(str(k), g) for k, g in top3.groupby(key)]
                for suffix, part in groups:
                    safe = ("".join(ch if ch.isalnum() or ch in "-_+." else "_"
                                    for ch in suffix) if suffix else "")
                    pstem = stem + (f"_{safe}" if safe else "")
                    page = m119.FIGS / direction / f"{pstem}.html"
                    edges, nodes = render_dataset_view(
                        part.path.tolist(), by_path, direct, mapper, direction,
                        module, lab, 0.03, page, cat, c, names,
                        note_extra=(f"Clock endpoint: {suffix}." if suffix else ""))
                    if edges is None:
                        continue
                    mdir = out_dir / module
                    mdir.mkdir(parents=True, exist_ok=True)
                    tag = lab + "_3pct_top3_diagnostic" + (f"_{safe}" if safe else "")
                    part.to_csv(mdir / f"{tag}_paths.csv", index=False)
                    edges.to_csv(mdir / f"{tag}_edges.csv", index=False)
                    nodes.to_csv(mdir / f"{tag}_nodes.csv", index=False)
                    rows.append({
                        "direction": direction, "module": module,
                        "dataset": lab, "clock_endpoint": suffix,
                        "top3_paths": len(part), "edges": len(edges),
                        "nodes": len(nodes),
                        "supported_edges": int(edges.banc_direct_support.sum()),
                        "page": str(page.relative_to(m119.LANE)),
                    })
                    log(f"[120] {direction}/{module}/{lab}/{suffix or 'all'}: "
                        f"{len(part)} paths / {len(edges)} edges")
                if dense:
                    old_page = m119.FIGS / direction / f"{stem}.html"
                    if old_page.is_file():
                        old_page.unlink()
    out = pd.DataFrame(rows).sort_values(["direction", "module", "dataset"])
    out.to_csv(m119.TABLES / "diagnostic_summary.csv", index=False)
    log("[120] summary rows " + str(len(out)))
    log("[120] DONE")


if __name__ == "__main__":
    main()
