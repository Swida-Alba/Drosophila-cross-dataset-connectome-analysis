#!/usr/bin/env python
"""110 — photo→clock 2 % path-level pilot.

Question
    What remains of the photo-to-clock lane when the path-level adjusted
    ratio gate is raised from 1 % to 2 %, keeping only the per-dataset
    networks and the FAFB+MCNS shared network with path-level BANC support?

Inputs
    data/processed/clock_network/clock_net_photo_to_clock_v1/production/
      <ds>/route_paths_type.csv (the 1 % typed-lane production)

Outputs
    data/clock-paths/photo-to-clock/2pct-pilot/figures/
    data/clock-paths/photo-to-clock/2pct-pilot/tables/32_*
    records/<date>_type_mapper-photo-to-clock-2pct/

Rule
    Keep paths with exact realized `min_ratio_adj > 0.02`. The filter is
    applied per volume before the BANC visual bootstrap is combined, so a
    borrowed first hop must also clear 2 %. FAFB+MCNS shared = exact mapped
    path in both; BANC-supported shared = the same path in the filtered
    BANC set (complete path, or downstream suffix for the visual bootstrap).
    No conserved view is exported.
"""
import argparse
import importlib.util
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))

_spec101 = importlib.util.spec_from_file_location(
    "m101", Path(__file__).with_name("101_photo_to_clock.py"))
m101 = importlib.util.module_from_spec(_spec101)
_spec101.loader.exec_module(m101)
m99, m86 = m101.m99, m101.m86

THRESHOLD = 0.02
TAG = "2pct"
TABLE_PREFIX = "32"
LANE = cs.CLOCK_PATHS / "photo-to-clock" / f"{TAG}-pilot"
FIGS = LANE / "figures"
TABLES = LANE / "tables"
VIEWS = ["native_FAFB", "native_MCNS", "native_BANC",
         "shared_FAFB_MCNS_BANC"]


def log(*a):
    print(*a, flush=True)


def note(view, version):
    base = (f"Photo→clock pilot at the **{THRESHOLD*100:g} % path-level "
            "adjusted-ratio** threshold. ")
    if view == "shared_FAFB_MCNS_BANC":
        return (base + "FAFB+MCNS shared exact mapped paths; BANC support "
                "is path-level (complete path, or downstream suffix for "
                "R1-6/HBeyelet). Solid = BANC-supported; dashed = absent. "
                "Visual first-layer edges are never BANC-supported.")
    return (base + "The page contains this volume's native accepted paths "
            f"after the {THRESHOLD*100:g} % filter. R1-6/HBeyelet on BANC uses the "
            "downstream layer-2 bootstrap; the borrowed first hop is "
            "F/M-only and dashed.")


def main():
    global THRESHOLD, TAG, TABLE_PREFIX, LANE, FIGS, TABLES
    ap = argparse.ArgumentParser(description="photo→clock threshold pilot")
    ap.add_argument("--threshold", type=float, default=0.02)
    ap.add_argument("--tag", default="2pct")
    ap.add_argument("--table-prefix", default="32")
    args = ap.parse_args()
    THRESHOLD = float(args.threshold)
    TAG = str(args.tag)
    TABLE_PREFIX = str(args.table_prefix)
    LANE = cs.CLOCK_PATHS / "photo-to-clock" / f"{TAG}-pilot"
    FIGS = LANE / "figures"
    TABLES = LANE / "tables"
    m86.apply_nt_palette()
    log(f"[110] photo→clock {TAG} pilot — {datetime.now():%Y-%m-%d %H:%M:%S}")
    FIGS.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    snap = m99.m89.get_mapper_snapshot()
    if not snap.loaded:
        cs.fail(f"type mapper unavailable: {snap.metadata()}")
    frames = {lab: m101.load_photo(lab, snap.mapper)
              for lab in m101.LABELS}
    before = {lab: len(d) for lab, d in frames.items()}
    for lab in m101.LABELS:
        frames[lab] = frames[lab][frames[lab].min_ratio_adj > THRESHOLD].copy()
    first = m101.first_edges(frames)
    frames["BANC"] = m101.combine_banc(frames["BANC"], first)
    frames["BANC"] = frames["BANC"][
        frames["BANC"].min_ratio_adj > THRESHOLD].copy()
    after = {lab: len(d) for lab, d in frames.items()}
    path_sets, by_path, edge_sets = m99.precompute(frames)
    shared = path_sets["FAFB"] & path_sets["MCNS"]
    src_nt = {}
    for lab in ("FAFB", "MCNS"):
        c = pd.read_csv(m101.PROD / m99.SAFES[lab]
                        / "route_connection_type.csv")
        if "nt_agreement" not in c.columns:
            continue
        sub = c[c.type_pre.isin(["R7", "R8", "R1-6", "R1-R6",
                                 "HBeyelet"])]
        src_nt[lab] = {
            m101.norm_source(r.type_pre): {
                "nt_type": r.nt_type,
                "nt_agreement": float(r.nt_agreement),
                "nt_n": int(r.nt_n),
                "nt_ambiguous": bool(r.nt_ambiguous),
            } for r in sub.itertuples()}
    bases = {
        "native_FAFB": path_sets["FAFB"],
        "native_MCNS": path_sets["MCNS"],
        "native_BANC": path_sets["BANC"],
        "shared_FAFB_MCNS_BANC": shared,
    }
    cov, made = [], []
    for view in VIEWS:
        base = bases[view]
        rank = m99.build_rank(base, m99.VIEW_HOLDERS[view], by_path)
        for version in ("top3", "all"):
            selected = (set(base) if version == "all"
                        else m99.select_top3(base, rank))
            edges, nodes, labels, sel, paths_df, _ = m99.network(
                selected, view, version, by_path, path_sets, edge_sets,
                m99.native_edge_stats(frames["BANC"]), rank, src_nt)
            base_name = f"photo_to_clock_{TAG}_{view}_{version}"
            fig = FIGS / f"{base_name}_network.html"
            m86.render_network(
                edges, nodes, labels, sel, fig, "dataset",
                base_filename=base_name, note_override=note(view, version),
                metric_label="Synapses (mean over path-holding volumes)",
                unknown_nt_label="No NT consensus",
                network_layout="cose-bilkent", layout_randomize=True,
                group_colors=m99.GROUP_COLORS)
            paths_df.to_csv(TABLES / f"{TABLE_PREFIX}_{view}_{version}_paths.csv",
                            index=False)
            edges.to_csv(TABLES / f"{TABLE_PREFIX}_{view}_{version}_edges.csv",
                         index=False)
            nodes.to_csv(TABLES / f"{TABLE_PREFIX}_{view}_{version}_nodes.csv",
                         index=False)
            pd.DataFrame([
                ("view", view), ("version", version),
                ("threshold", THRESHOLD),
                ("paths", len(selected)),
                ("edges", len(edges)), ("nodes", len(nodes)),
                ("intra_clock_edges", int(edges.intra_clock.sum())),
                ("solid_edges", int((edges.line_style == "solid").sum())),
                ("dashed_edges", int((edges.line_style == "dashed").sum())),
                ("banc_supported_paths",
                 len(set(selected) & path_sets["BANC"])
                 if view == "shared_FAFB_MCNS_BANC" else 0),
                ("banc_supported_edges",
                 int(edges.banc_supported.sum())
                 if view == "shared_FAFB_MCNS_BANC" else 0),
                ("clock_types", len(set(edges.target) & m99.m89.CLOCK)),
                ("drocat_head", be.provenance()["drocat_sha"]),
            ], columns=["metric", "value"]).to_csv(
                TABLES / f"{TABLE_PREFIX}_{view}_{version}_summary.csv", index=False)
            cov.extend(m99.coverage_rows(view, version, selected, edges,
                                         path_sets, edge_sets))
            made.append((view, version, len(selected), len(edges), len(nodes)))
            log(f"[110] {view}/{version}: {len(selected)} paths / "
                f"{len(edges)} edges / {len(nodes)} nodes")
    pd.DataFrame(cov).to_csv(TABLES / f"{TABLE_PREFIX}_network_coverage.csv", index=False)
    rows = []
    for lab in m101.LABELS:
        for src, n in frames[lab].source.value_counts().items():
            rows.append({"dataset": lab, "source": src, "paths": int(n)})
    pd.DataFrame(rows).to_csv(TABLES / f"{TABLE_PREFIX}_source_map.csv", index=False)
    rec = cs.write_record(
        f"{be.PRODUCER}-photo-to-clock-{TAG}",
        {
            "script": "analysis/110_photo_to_clock_2pct.py",
            "operation": f"photo→clock {TAG} path-level pilot",
            "drocat_head": be.provenance()["drocat_sha"],
            "threshold": THRESHOLD,
            "before": before, "after": after,
            "shared_paths": len(shared),
            "networks": [{"view": v, "version": ver, "paths": p,
                          "edges": e, "nodes": n}
                         for v, ver, p, e, n in made],
            "outputs": str(LANE.relative_to(be.PROJECT)),
        },
        record_md_lines=[
            f"# 110 — photo→clock {TAG} pilot  ({datetime.now():%Y-%m-%d})",
            "",
            "**Question.** What remains when the photo→clock path-level",
            f"adjusted-ratio threshold is raised from 1 % to {THRESHOLD*100:g} %?",
            "",
            f"**Rule.** Exact realized `min_ratio_adj > {THRESHOLD}`; the filter is",
            "applied per volume before the BANC visual bootstrap. Only",
            "per-dataset and FAFB+MCNS shared networks are exported; no",
            "conserved view.",
            "",
            f"**Counts.** FAFB {before['FAFB']:,}→{after['FAFB']:,}; "
            f"MCNS {before['MCNS']:,}→{after['MCNS']:,}; "
            f"BANC {before['BANC']:,}→{after['BANC']:,}; "
            f"shared FAFB+MCNS **{len(shared):,}** paths.",
            "",
            f"**Outputs.** `figures/photo_to_clock_{TAG}_{{view}}_{{version}}_network.html`",
            f"and `tables/{TABLE_PREFIX}_*`.",
        ])
    log(f"[110] record: {rec}")
    log("[110] DONE")


if __name__ == "__main__":
    main()
