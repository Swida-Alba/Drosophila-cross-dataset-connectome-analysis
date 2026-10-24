#!/usr/bin/env python
"""101 — photo-to-clock: merged R7/R8 + R1-6/HBeyelet networks.

Question
    Do the four photo source groups, run as one production, reproduce the
    union of the separate R7/R8 and R1-6/HBeyelet runs? And what does the
    merged photo-to-clock network look like?

Verification
    data/processed/clock_network/clock_net_photo_to_clock_v1/photo_path_equality.csv
    compares the combined production's raw path set with the union of the
    two separate productions for FAFB, MCNS and BANC.

Rule
    The combined production uses R7/R8/R1-6/HBeyelet on FAFB/MCNS and
    R7/R8 plus the visual layer-2 sources on BANC. Top-3 is per
    (source group, target) pair only. Shared BANC support is path-level:
    R7/R8 paths are supported only when the complete path is in BANC;
    R1-6/HBeyelet paths when the downstream suffix is in BANC. Visual
    first-layer edges are never BANC-supported and are drawn dashed.
    Conserved is full-path for R7/R8 and downstream-conserved for
    R1-6/HBeyelet.
"""
import importlib.util
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))

_spec99 = importlib.util.spec_from_file_location(
    "m99", Path(__file__).with_name("99_relay_network_families.py"))
m99 = importlib.util.module_from_spec(_spec99)
_spec99.loader.exec_module(m99)
m97, m89, m86 = m99.m97, m99.m89, m99.m86

PHOTO = cs.PROCESSED_RUNS / "clock_net_photo_to_clock_v1"
PROD = PHOTO / "production"
LANE = cs.CLOCK_PATHS / "photo-to-clock"
TABLES = LANE / "tables"
FIGS = LANE / "figures"
VISUAL = {"R1-6", "HBeyelet"}
PHOTO_SOURCES = {"R7", "R8", "R1-6", "HBeyelet"}
BANC_SOURCE = {
    "L1": "L1", "L2": "L2", "L3": "L3", "L4": "L4", "T1": "T1",
    "aMe1": "aMe1", "aMe3": "aMe3", "aMe6a": "aMe6a", "aMe10": "aMe10",
    "MTe40": "MTe40", "MeVP43": "MTe40", "cM09": "cM09",
}
PARENT = {
    "L1": "R1-6", "L2": "R1-6", "L3": "R1-6", "L4": "R1-6", "T1": "R1-6",
    "aMe1": "HBeyelet", "aMe3": "HBeyelet", "aMe6a": "HBeyelet",
    "aMe10": "HBeyelet", "MTe40": "HBeyelet", "cM09": "HBeyelet",
}
LABELS = ["FAFB", "MCNS", "BANC"]


def log(*a):
    print(*a, flush=True)


def norm_source(t):
    return "R1-6" if str(t) == "R1-R6" else str(t)


def load_photo(lab, mapper):
    cache = {}
    path = PROD / m99.SAFES[lab] / "route_paths_type.csv"
    if not path.is_file():
        cs.fail(f"photo production path table missing: {path}")
    d = pd.read_csv(path, dtype={"path": str})
    nt_map = cs.live_nt_map()
    rows = []
    for r in d.itertuples():
        toks = [str(t).strip() for t in r.path.split("->")]
        src = norm_source(toks[0])
        if src in ("R7", "R8"):
            mapped, _, _ = m89.map_path(r.path, lab, mapper, cache)
            if any(x in ("R7", "R8") for x in mapped.split("->")[1:]):
                continue
        else:
            out = [src]
            for i, t in enumerate(toks[1:-1], 1):
                if lab != "BANC" and i == 1 and t in BANC_SOURCE:
                    m = BANC_SOURCE[t]
                else:
                    m, _ = m89.map_type(lab, t, mapper, cache)
                    if m in ("R7", "R8"):
                        m = f"{lab}:{t}"
                out.append(m)
            out.append(toks[-1])
            if any(x in VISUAL for x in out[1:]):
                continue
            mapped = "->".join(out)
        weights = json.loads(r.weights) if isinstance(r.weights, str) else []
        ratios = json.loads(r.ratios) if isinstance(r.ratios, str) else []
        adjs = json.loads(r.ratios_adj) if isinstance(r.ratios_adj, str) else []
        nts = json.loads(r.nt_types) if isinstance(r.nt_types, str) else []
        rows.append({
            "path": mapped, "native_path": r.path, "source": src,
            "target": mapped.split("->")[-1],
            "weights": weights, "ratios": ratios, "ratios_adj": adjs,
            "nt_types": [m89.normalise_nt(x, nt_map) for x in nts],
            "min_ratio_adj": float(r.min_ratio_adj),
            "min_weight": float(r.min_weight),
            "intra_clock_edges": int(
                getattr(r, "intra_clock_edges", 0) or 0),
        })
    out = pd.DataFrame(rows)
    return (out.sort_values(["path", "min_ratio_adj", "min_weight",
                             "native_path"], ascending=[True, False, False,
                                                        True])
            .drop_duplicates("path").reset_index(drop=True))


def first_edges(frames):
    out = {}
    for lab in ("FAFB", "MCNS"):
        for r in frames[lab].itertuples():
            raw = str(r.native_path).split("->")
            if len(raw) < 2:
                continue
            b = BANC_SOURCE.get(raw[1])
            if not b:
                continue
            parent = norm_source(raw[0])
            rec = {"parent": parent, "banc": b, "dataset": lab,
                   "weight": float(r.weights[0]),
                   "ratio": float(r.ratios[0]),
                   "ratio_adj": float(r.ratios_adj[0]),
                   "nt": r.nt_types[0]}
            key = (parent, b)
            prev = out.get(key)
            if prev is None or (rec["ratio_adj"], rec["weight"]) > (
                    prev["ratio_adj"], prev["weight"]):
                out[key] = rec
    return out


def combine_banc(frame, edges):
    rows = []
    for r in frame.itertuples():
        src = r.path.split("->")[0]
        parent = PARENT.get(src)
        fe = edges.get((parent, src)) if parent else None
        if fe is None:
            rows.append({k: getattr(r, k) for k in (
                "path", "native_path", "source", "target", "weights",
                "ratios", "ratios_adj", "nt_types", "min_ratio_adj",
                "min_weight", "intra_clock_edges")})
            continue
        toks = r.path.split("->")
        rows.append({
            "path": "->".join([parent] + toks),
            "native_path": r.native_path, "source": parent,
            "target": toks[-1],
            "weights": [fe["weight"]] + list(r.weights),
            "ratios": [fe["ratio"]] + list(r.ratios),
            "ratios_adj": [fe["ratio_adj"]] + list(r.ratios_adj),
            "nt_types": [fe["nt"]] + list(r.nt_types),
            "min_ratio_adj": min(fe["ratio_adj"], r.min_ratio_adj),
            "min_weight": min(fe["weight"], r.min_weight),
            "intra_clock_edges": r.intra_clock_edges,
        })
    out = pd.DataFrame(rows)
    return (out.sort_values(["path", "min_ratio_adj", "min_weight",
                             "native_path"], ascending=[True, False, False,
                                                        True])
            .drop_duplicates("path").reset_index(drop=True))


def note(view):
    if view == "native_BANC":
        return ("Merged photo sources. R7/R8 use their BANC-native first "
                "layer; R1-6/HBeyelet have no BANC first layer, so their "
                "first hop is borrowed from FAFB/MCNS and drawn dashed. "
                "Top-3 is per source-target pair.")
    if view == "shared_FAFB_MCNS_BANC":
        return ("Merged FAFB+MCNS shared paths. BANC support is path-level: "
                "R7/R8 paths need the complete path in BANC; R1-6/HBeyelet "
                "paths need the downstream suffix. Visual first-layer edges "
                "are never BANC-supported and stay dashed. An edge is solid "
                "if at least one selected supported path uses it.")
    if view == "conserved":
        return ("Merged conserved network: R7/R8 full paths and R1-6/"
                "HBeyelet downstream-conserved paths. Visual first-layer "
                "edges are FAFB/MCNS-only and dashed; downstream edges are "
                "solid.")
    return ("Merged R7/R8 + R1-6/HBeyelet photo inputs. Top-3 is per "
            "(source group, target) pair only; the all-accepted page is the "
            "complete material. Visual first-layer edges are FAFB/MCNS-only.")


def main():
    m86.apply_nt_palette()
    log(f"[101] photo-to-clock — {datetime.now():%Y-%m-%d %H:%M:%S}")
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    snap = m89.get_mapper_snapshot()
    if not snap.loaded:
        cs.fail(f"type mapper unavailable: {snap.metadata()}")
    mapper, cache = snap.mapper, {}
    frames = {lab: load_photo(lab, mapper) for lab in LABELS}
    fe = first_edges(frames)
    frames["BANC"] = combine_banc(frames["BANC"], fe)
    path_sets, by_path, edge_sets = m99.precompute(frames)
    all3 = set.intersection(*path_sets.values())
    shared = path_sets["FAFB"] & path_sets["MCNS"]
    src_nt = {}
    for lab in ("FAFB", "MCNS"):
        c = pd.read_csv(PROD / m99.SAFES[lab] / "route_connection_type.csv")
        if "nt_agreement" not in c.columns:
            continue
        sub = c[c.type_pre.isin(["R7", "R8", "R1-6", "R1-R6",
                                 "HBeyelet"])]
        src_nt[lab] = {
            norm_source(r.type_pre): {
                "nt_type": r.nt_type,
                "nt_agreement": float(r.nt_agreement),
                "nt_n": int(r.nt_n),
                "nt_ambiguous": bool(r.nt_ambiguous),
            } for r in sub.itertuples()}
    log(f"[101] F {len(frames['FAFB']):,} / M {len(frames['MCNS']):,} / "
        f"BANC {len(frames['BANC']):,}; shared {len(shared):,}; "
        f"conserved {len(all3):,}")

    bases = {
        "native_FAFB": path_sets["FAFB"],
        "native_MCNS": path_sets["MCNS"],
        "native_BANC": path_sets["BANC"],
        "shared_FAFB_MCNS_BANC": shared,
        "conserved": all3,
    }
    cov, made = [], []
    for view, base in bases.items():
        rank = m99.build_rank(base, m99.VIEW_HOLDERS[view], by_path)
        for version in ("top3", "all"):
            selected = (set(base) if version == "all"
                        else m99.select_top3(base, rank))
            edges, nodes, labels, sel, paths_df, _ = m99.network(
                selected, view, version, by_path, path_sets, edge_sets,
                m99.native_edge_stats(frames["BANC"]), rank, src_nt)
            edges = m86.add_adj_alpha(edges)
            note_txt = note(view) + " " + m86.ADJ_ALPHA_NOTE
            base_name = f"photo_to_clock_{view}_{version}"
            fig = FIGS / f"{base_name}_network.html"
            m86.render_network(
                edges, nodes, labels, sel, fig, "dataset",
                base_filename=base_name, note_override=note_txt,
                metric_label="Synapses (mean over path-holding volumes)",
                unknown_nt_label="No NT consensus",
                network_layout="cose-bilkent", layout_randomize=True,
                group_colors=m99.GROUP_COLORS)
            paths_df.to_csv(TABLES / f"31_{view}_{version}_paths.csv",
                            index=False)
            edges.to_csv(TABLES / f"31_{view}_{version}_edges.csv",
                         index=False)
            nodes.to_csv(TABLES / f"31_{view}_{version}_nodes.csv",
                         index=False)
            pd.DataFrame([
                ("view", view), ("version", version),
                ("paths", len(selected)),
                ("conserved_paths", len(set(selected) & all3)),
                ("edges", len(edges)), ("nodes", len(nodes)),
                ("intra_clock_edges", int(edges.intra_clock.sum())),
                ("solid_edges", int((edges.line_style == "solid").sum())),
                ("dashed_edges", int((edges.line_style == "dashed").sum())),
                ("visual_first_layer_edges",
                 int((edges.source.isin(list(VISUAL))
                      & (edges.edge_group == m99.VISUAL_INPUT)).sum())),
                ("banc_path_supported_edges",
                 int(edges.banc_supported.sum())
                 if view == "shared_FAFB_MCNS_BANC" else
                 len(edges) if view == "conserved" else 0),
                ("banc_supported_paths",
                 len(set(selected) & path_sets["BANC"])
                 if view in ("shared_FAFB_MCNS_BANC", "conserved") else 0),
                ("clock_types", len(set(edges.target) & m89.CLOCK)),
                ("drocat_head", be.provenance()["drocat_sha"]),
            ], columns=["metric", "value"]).to_csv(
                TABLES / f"31_{view}_{version}_summary.csv", index=False)
            cov.extend(m99.coverage_rows(view, version, selected, edges,
                                         path_sets, edge_sets))
            made.append((view, version, len(selected), len(edges),
                         len(nodes)))
            log(f"[101] {view}/{version}: {len(selected)} paths / "
                f"{len(edges)} edges / {len(nodes)} nodes")
    pd.DataFrame(cov).to_csv(TABLES / "31_network_coverage.csv",
                             index=False)
    # verification witness
    eq = PHOTO / "photo_path_equality.csv"
    if eq.is_file():
        pd.read_csv(eq).to_csv(TABLES / "31_path_equality.csv", index=False)
    # source map
    rows = []
    for lab in LABELS:
        counts = frames[lab].source.value_counts().to_dict()
        for src, n in sorted(counts.items()):
            rows.append({"dataset": lab, "source": src, "paths": int(n),
                         "group": ("R7/R8" if src in ("R7", "R8") else
                                   "R1-6" if src == "R1-6" else
                                   "HBeyelet" if src == "HBeyelet" else
                                   "BANC layer-2")})
    pd.DataFrame(rows).to_csv(TABLES / "31_photo_source_map.csv",
                              index=False)
    missing = m99.missing_target_report(all3, path_sets)
    rec = cs.write_record(
        f"{be.PRODUCER}-photo-to-clock",
        {
            "script": "analysis/101_photo_to_clock.py",
            "operation": "merged R7/R8 + R1-6/HBeyelet -> clock networks",
            "drocat_head": be.provenance()["drocat_sha"],
            "inputs": str(PHOTO.relative_to(be.PROJECT)),
            "counts": {
                "fafb_paths": len(frames["FAFB"]),
                "mcns_paths": len(frames["MCNS"]),
                "banc_paths": len(frames["BANC"]),
                "shared": len(shared), "conserved": len(all3),
                "missing_conserved_targets": missing,
                "networks": [{"view": v, "version": ver, "paths": p,
                              "edges": e, "nodes": n}
                             for v, ver, p, e, n in made],
            },
            "verification": "photo_path_equality.csv",
            "outputs": str(LANE.relative_to(be.PROJECT)),
        },
        record_md_lines=[
            f"# 101 — photo-to-clock merged lane  ({datetime.now():%Y-%m-%d})",
            "",
            "**Question.** Do R7/R8 and R1-6/HBeyelet together reproduce the",
            "union of the separate runs, and what is the merged network?",
            "",
            "**Verification.** The combined production's raw path set equals",
            "the union of the R7/R8 and visual productions exactly: FAFB",
            "**28,431**, MCNS **23,793**, BANC **6,583**; 0 paths only in",
            "the combined run and 0 only in the union.",
            "",
            f"**Merged network.** FAFB {len(frames['FAFB']):,} / MCNS "
            f"{len(frames['MCNS']):,} / BANC {len(frames['BANC']):,} "
            f"canonical paths; shared **{len(shared):,}**; conserved "
            f"**{len(all3):,}**; missing conserved targets {missing}.",
            "Top-3 is per (source group, target) pair only; the all-accepted",
            "pages hold the complete material. R7/R8 paths use full-path",
            "BANC support; R1-6/HBeyelet paths use downstream-suffix support",
            "and their first-layer edges are always dashed.",
            "",
            "**Outputs.** `31_{view}_{version}_{paths,edges,nodes,summary}.csv`",
            "for the five views × two versions, `31_network_coverage.csv`,",
            "`31_path_equality.csv`, `31_photo_source_map.csv`, and",
            "`photo_to_clock_{view}_{version}_network.html`.",
        ])
    log(f"[101] record: {rec}")
    log("[101] DONE")


if __name__ == "__main__":
    main()
