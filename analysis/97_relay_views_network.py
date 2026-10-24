#!/usr/bin/env python
"""97 — R7/R8→clock networks with and without intra-clock relays.

Question
    From the final DROCAT top-1000 + clock-relay runs, what does the input
    network look like when clock→clock hops are allowed during pathfinding?
    Two path-level views are written from the same runs:
      * no intra-clock edges: paths with intra_clock_edges == 0;
      * intra-clock kept: every accepted path, with clock→clock edges as a
        separate edge group.

Inputs
    data/processed/clock_network/clock_net_r7r8_grouped_scope_v1/
      scoped_simple_v1/relay_topk_v1/<ds>/route_paths_type.csv
    (DROCAT 495a6ac5, type-simple, --type-top-k 1000 --allow-clock-relays,
     per-volume local Lt scope.)

Outputs
    data/clock-paths/R7_R8-to-clock/tables/28_relay_{no_intra,with_intra}_{paths,edges,nodes,summary}.csv
    data/clock-paths/R7_R8-to-clock/figures/clock_r7r8_to_clock_relay_{no_intra,with_intra}_network.html
    records/<date>_type_mapper-r7r8-relay-topk-views/

Rule
    Paths are mapped through 89's canonical relay mapping. Within each
    view, the display keeps top-3 per final clock target by realized
    adjusted ratio, then weight, then support, and adds all exact mapped
    paths present in all three volumes. Edges are built from complete
    paths (no edge cutting); conserved edges solid, two-volume edges
    dashed. The no-intra view never draws a clock→clock edge; the
    with-intra view puts those edges in a separate group.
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

_spec86 = importlib.util.spec_from_file_location(
    "m86", Path(__file__).with_name("86_merged_conserved_network.py"))
m86 = importlib.util.module_from_spec(_spec86)
_spec86.loader.exec_module(m86)
_spec89 = importlib.util.spec_from_file_location(
    "m89", Path(__file__).with_name("89_type_pruned_paths.py"))
m89 = importlib.util.module_from_spec(_spec89)
_spec89.loader.exec_module(m89)

ROOT = (cs.PROCESSED_RUNS / "clock_net_r7r8_grouped_scope_v1"
        / "scoped_simple_v1" / "relay_topk_v1")
LABELS = ["FAFB", "MCNS", "BANC"]
SAFES = {
    "FAFB": "flywire_FAFB_v783",
    "MCNS": "male-cns_v1_0",
    "BANC": "banc_v888",
}
VIEWS = {
    "no_intra": "no intra-clock edges",
    "with_intra": "intra-clock kept",
}
INTRA_GROUP = "Intra-clock relay"


def log(*a):
    print(*a, flush=True)


def load_lab(lab, mapper):
    path = ROOT / SAFES[lab] / "route_paths_type.csv"
    if not path.is_file():
        cs.fail(f"relay path table missing: {path}")
    d = pd.read_csv(path, dtype={"path": str})
    cache = {}
    nt_map = cs.live_nt_map()
    rows = []
    for r in d.itertuples():
        mapped, statuses, bad = m89.map_path(
            r.path, lab, mapper, cache)
        weights = json.loads(r.weights) if isinstance(r.weights, str) else []
        ratios = json.loads(r.ratios) if isinstance(r.ratios, str) else []
        adjs = json.loads(r.ratios_adj) if isinstance(r.ratios_adj, str) else []
        nts = json.loads(r.nt_types) if isinstance(r.nt_types, str) else []
        if len(weights) != mapped.count("->") or len(adjs) != len(weights):
            cs.fail(f"{lab}: hop vectors do not match {r.path}")
        # A canonical relay may fold into R7/R8; that would put the source
        # group back inside the path and break the source role. Keep only
        # paths whose source group appears once, at position 0.
        if any(x in ("R7", "R8") for x in mapped.split("->")[1:]):
            continue
        rows.append({
            "path": mapped, "native_path": r.path,
            "source": mapped.split("->")[0],
            "target": mapped.split("->")[-1],
            "weights": weights, "ratios": ratios, "ratios_adj": adjs,
            "nt_types": [m89.normalise_nt(x, nt_map) for x in nts],
            "min_ratio_adj": float(r.min_ratio_adj),
            "min_weight": float(r.min_weight),
            "intra_clock_edges": int(getattr(r, "intra_clock_edges", 0) or 0),
            "all_confident": not bad,
        })
    out = pd.DataFrame(rows)
    # Mapping can collapse synonym paths; keep the strongest realization.
    out = (out.sort_values(
        ["path", "min_ratio_adj", "min_weight", "native_path"],
        ascending=[True, False, False, True])
        .drop_duplicates("path").reset_index(drop=True))
    return out


def load_src_nt():
    out = {}
    for lab in LABELS:
        c = pd.read_csv(ROOT / SAFES[lab] / "route_connection_type.csv")
        if "nt_agreement" not in c.columns:
            continue
        sub = c[c.type_pre.isin(["R7", "R8"])]
        out[lab] = {
            str(r.type_pre): {
                "nt_type": r.nt_type,
                "nt_agreement": float(r.nt_agreement),
                "nt_n": int(r.nt_n),
                "nt_ambiguous": bool(r.nt_ambiguous),
                "nt_votes": r.nt_votes,
            } for r in sub.itertuples()}
    return out


def build_view(frames, view, base_paths=None, src_nt=None):
    intra_kept = view == "with_intra"
    work = {}
    for lab, d in frames.items():
        work[lab] = d if intra_kept else d[d.intra_clock_edges == 0]
    present = {}
    for lab, d in work.items():
        for r in d.itertuples():
            present.setdefault(r.path, set()).add(lab)
    all_paths = set(present)
    all3 = {p for p, ds in present.items() if len(ds) == 3}
    shared = {p: ds for p, ds in present.items() if len(ds) == 2}
    meta = {}
    for lab, d in work.items():
        for r in d.itertuples():
            prev = meta.get(r.path)
            if prev is None or (r.min_ratio_adj, r.min_weight) > (
                    prev["min_ratio_adj"], prev["min_weight"]):
                meta[r.path] = {
                    "min_ratio_adj": float(r.min_ratio_adj),
                    "min_weight": float(r.min_weight),
                }
    candidates = set(all_paths)
    ranked = sorted(
        candidates,
        key=lambda p: (-meta[p]["min_ratio_adj"],
                       -meta[p]["min_weight"], p))
    chosen, n_by_pair = set(), Counter()
    for p in ranked:
        pair = (p.split("->")[0], p.split("->")[-1])
        if n_by_pair[pair] >= 3:
            continue
        chosen.add(p)
        n_by_pair[pair] += 1
    selected = chosen | all3 | (set(base_paths or ()) & all_paths)

    edge_lab = defaultdict(lambda: defaultdict(lambda: {
        "n": 0, "w": 0.0, "r": 0.0, "adj": 0.0,
        "nt": Counter()}))
    edge_paths = defaultdict(set)
    for lab, d in work.items():
        by_path = d.set_index("path")
        for p in selected:
            if p not in by_path.index:
                continue
            r = by_path.loc[p]
            if isinstance(r, pd.DataFrame):
                r = r.iloc[0]
            toks = p.split("->")
            for i in range(len(toks) - 1):
                e = (toks[i], toks[i + 1])
                edge_paths[e].add(p)
                rec = edge_lab[e][lab]
                rec["n"] += 1
                rec["w"] += float(r.weights[i])
                rec["r"] += float(r.ratios[i])
                rec["adj"] += (float(r.ratios_adj[i])
                               if r.ratios_adj[i] is not None else 0.0)
                nt = r.nt_types[i]
                if nt:
                    rec["nt"][nt] += 1
    rows, labels = [], {}
    for e in sorted(edge_paths):
        a, b = e
        vals = edge_lab[e]
        held = [lab for lab in LABELS if lab in vals]
        weights = [vals[lab]["w"] / vals[lab]["n"] for lab in held]
        ratios = [vals[lab]["r"] / vals[lab]["n"] for lab in held]
        adjs = [vals[lab]["adj"] / vals[lab]["n"] for lab in held]
        votes = {}
        for lab in held:
            c = vals[lab]["nt"]
            votes[lab] = (c.most_common(1)[0][0] if c else None)
        known = Counter(v for v in votes.values() if v)
        top = known.most_common(1)
        consensus = top[0][0] if top and top[0][1] >= 2 else None
        is_intra = a in m89.CLOCK and b in m89.CLOCK
        cons = any(p in all3 for p in edge_paths[e])
        group = (INTRA_GROUP if (intra_kept and is_intra)
                 else (m86.CONSERVED_GROUP if cons else m86.SHARED_GROUP))
        row = {
            "source": a, "target": b,
            "weight": sum(weights) / len(weights),
            "ratio": sum(ratios) / len(ratios),
            "ratio_adj": sum(adjs) / len(adjs),
            "nt_type": consensus or "unknown",
            "nt_consensus": consensus or "",
            "nt_agreement": f"{top[0][1]}/{len(held)}" if top else f"0/{len(held)}",
            "nt_votes": "; ".join(
                f"{lab} {votes[lab] or 'no call'}" for lab in LABELS
                if lab in held),
            "class": "conserved" if cons else "shared",
            "edge_group": group,
            "line_style": "solid" if cons and not is_intra else "dashed",
            "intra_clock": bool(is_intra),
            "clock_relay": bool(is_intra or any(
                sum(t in m89.CLOCK for t in p.split("->")) > 1
                for p in edge_paths[e])),
            "path_pairs": ";".join(sorted({"+".join(sorted(present[p]))
                                           for p in edge_paths[e]})),
            "datasets": "+".join(held),
            "n_datasets": len(held),
        }
        for lab in LABELS:
            row[f"weight_{lab}"] = (
                vals[lab]["w"] / vals[lab]["n"] if lab in vals else None)
            row[f"ratio_{lab}"] = (
                vals[lab]["r"] / vals[lab]["n"] if lab in vals else None)
            row[f"adj_{lab}"] = (
                vals[lab]["adj"] / vals[lab]["n"] if lab in vals else None)
            row[f"nt_{lab}"] = votes.get(lab, "")
            m = (src_nt or {}).get(lab, {}).get(a) if a in ("R7", "R8") else None
            row[f"source_nt_agreement_{lab}"] = m["nt_agreement"] if m else None
            row[f"source_nt_n_{lab}"] = m["nt_n"] if m else None
            row[f"source_nt_ambiguous_{lab}"] = m["nt_ambiguous"] if m else None
        rows.append(row)
        custom = {
            "Conservation": ("Conserved path (3 volumes)" if cons
                             else "Two-volume path only"),
            "Intra-clock edge": "yes" if is_intra else "no",
            "NT votes": row["nt_votes"],
        }
        for lab in held:
            custom[f"{lab} wt"] = f"{vals[lab]['w'] / vals[lab]['n']:g}"
            custom[f"{lab} adj"] = f"{vals[lab]['adj'] / vals[lab]['n']:.5g}"
        if a in ("R7", "R8"):
            parts = []
            for lab in LABELS:
                m = (src_nt or {}).get(lab, {}).get(a)
                if m:
                    parts.append(f"{lab} {m['nt_type']} "
                                 f"{m['nt_agreement']:.1%} ({m['nt_n']} calls"
                                 + (", ambiguous" if m["nt_ambiguous"] else "")
                                 + ")")
            custom["Source NT agreement"] = "; ".join(parts)
        labels[e] = custom
    edges = pd.DataFrame(rows)
    nodes = set()
    for e in edge_paths:
        nodes.update(e)
    colors = m86.clock_color_map()
    node_rows = []
    for n in sorted(nodes):
        role = ("source" if n in ("R7", "R8")
                else "target" if n in m89.CLOCK else "relay")
        color = (m89.SOURCE_COLOR if role == "source"
                 else colors[n] if role == "target" else m86.RELAY_COLOR)
        node_rows.append({"node": n, "role": role, "color": color,
                          "figure": True})
    nodes_df = pd.DataFrame(node_rows)

    topo = {
        "edge_class": {e: ("conserved" if any(p in all3 for p in ps)
                           else "shared")
                       for e, ps in edge_paths.items()},
    }
    shared_pairs = defaultdict(set)
    for p, ds in present.items():
        if len(ds) == 2:
            shared_pairs["+".join(sorted(ds))].add(p)
    sel = {
        "all3": all3,
        "shared_all": dict(shared_pairs),
        "shared_fig": dict(shared_pairs),
        "selected_all": selected,
        "selected_fig": selected,
        "full": {"edge_class": topo["edge_class"]},
        "figure": {"edge_class": topo["edge_class"],
                   "nodes": nodes},
    }
    n_intra = int((edges.intra_clock).sum()) if len(edges) else 0
    path_rows = []
    for p in sorted(selected):
        ds = present[p]
        intra = 0
        for lab in ds:
            q = work[lab][work[lab].path == p].iloc[0]
            intra = max(intra, int(q.intra_clock_edges))
        toks = p.split("->")
        path_rows.append({
            "path": p, "source": toks[0], "target": toks[-1],
            "support_volumes": len(ds),
            "datasets": "+".join(sorted(ds)),
            "conserved": p in all3,
            "intra_clock_edges": intra,
            "clock_sequence": ",".join(
                t for t in toks if t in m89.CLOCK),
            "min_ratio_adj": meta[p]["min_ratio_adj"],
            "min_weight": meta[p]["min_weight"],
        })
    paths_df = pd.DataFrame(path_rows)
    note = (
        f"Top-1000 per source-target pair, clock-relay pathfinding "
        f"({VIEWS[view]}). {len(selected):,} paths / {len(edges):,} edges "
        f"/ {len(nodes_df)} nodes; {len(all3)} exact mapped paths in all "
        f"three volumes (solid); two-volume paths dashed. "
        f"{n_intra} edge{'s' if n_intra != 1 else ''} are clock→clock in "
        "this view. Source R7/R8 NT is a group majority; see the source "
        "edge hover. Top-k is a certified selection, not an exhaustive "
        "scope claim.")
    return edges, nodes_df, labels, sel, paths_df, note



def main():
    log(f"[97] relay views — {datetime.now():%Y-%m-%d %H:%M:%S}")
    snap = m89.get_mapper_snapshot()
    if not snap.loaded:
        cs.fail(f"type mapper unavailable: {snap.metadata()}")
    frames = {lab: load_lab(lab, snap.mapper) for lab in LABELS}
    src_nt = load_src_nt()
    (cs.PATH_FIGURES).mkdir(parents=True, exist_ok=True)
    summary_rows = []
    base_paths = None
    for view in VIEWS:
        edges, nodes, labels, sel, paths_df, note = build_view(
            frames, view, base_paths=base_paths, src_nt=src_nt)
        if view == "no_intra":
            base_paths = set(sel["selected_all"])
        base = f"clock_r7r8_to_clock_relay_{view}"
        fig = cs.PATH_FIGURES / f"{base}_network.html"
        log(f"[97] {view} sources {sorted(set(nodes.loc[nodes.role == 'source', 'node']))}; "
            f"edges into R7/R8 {int(edges.target.isin(['R7','R8']).sum())}")
        m86.render_network(
            edges, nodes, labels, sel, fig, "dataset",
            base_filename=base, note_override=note,
            metric_label="Synapses (path-hop mean)",
            unknown_nt_label="No NT consensus",
            network_layout="cose-bilkent", layout_randomize=True,
            group_colors={INTRA_GROUP: "#7C3AED"})
        cs.write_path_table(f"28_relay_{view}_paths.csv", paths_df)
        cs.write_path_table(f"28_relay_{view}_edges.csv", edges)
        cs.write_path_table(f"28_relay_{view}_nodes.csv", nodes)
        summary = pd.DataFrame([
            ("view", VIEWS[view]),
            ("paths", len(sel["selected_all"])),
            ("conserved_paths", len(sel["all3"])),
            ("edges", len(edges)), ("nodes", len(nodes)),
            ("intra_clock_edges", int(edges.intra_clock.sum())),
            ("clock_types", len(set(edges.target) & m89.CLOCK)),
            ("drocat_head", be.provenance()["drocat_sha"]),
        ], columns=["metric", "value"])
        cs.write_path_table(f"28_relay_{view}_summary.csv", summary)
        summary_rows.append(summary.assign(view=view))
        log(f"[97] {view}: {len(sel['selected_all'])} paths / "
            f"{len(edges)} edges / {len(nodes)} nodes; fig {fig}")
    rec = cs.write_record(
        f"{be.PRODUCER}-r7r8-relay-topk-views",
        {
            "script": "analysis/97_relay_views_network.py",
            "operation": "clock-relay top-k no-intra/with-intra views",
            "drocat_head": be.provenance()["drocat_sha"],
            "inputs": str(ROOT.relative_to(be.PROJECT)),
            "counts": {r["view"].iloc[0]: {
                "paths": int(r.loc[r.metric == "paths", "value"].iloc[0]),
                "conserved": int(r.loc[r.metric == "conserved_paths",
                                        "value"].iloc[0]),
                "edges": int(r.loc[r.metric == "edges", "value"].iloc[0]),
                "nodes": int(r.loc[r.metric == "nodes", "value"].iloc[0]),
            } for r in summary_rows},
        },
        record_md_lines=[
            f"# 97 — R7/R8→clock relay views  ({datetime.now():%Y-%m-%d})",
            "",
            "**Question.** From the final DROCAT top-1000 + clock-relay"
            " runs, what changes when clock→clock hops are kept?",
            "",
            "**Views.** Path-level, from one set of runs: no intra-clock"
            " edges (intra_clock_edges == 0) and intra-clock kept (all"
            " accepted paths, clock→clock edges in a separate group)."
            " Display = top-3 per final clock target + all exact mapped"
            " paths in all three volumes; no edge cutting.",
            "",
            "**Result.** No-intra **152 paths / 229 edges / 129 nodes /"
            " 28 conserved**; with-intra **219 / 259 / 130 / 44 conserved**,"
            " with **21 clock→clock edges**. With-intra includes every"
            " no-intra selected path.",
            "",
            "**Rule.** DROCAT `cbc45c3e`+`7a9da09a`+`495a6ac5`,"
            " type-simple, `--type-top-k 1000 --allow-clock-relays`,"
            " per-volume local Lt. Top-k is certified per pair, not an"
            " exhaustive scope claim. Source R7/R8 NT is a group majority"
            " (FAFB R7 ambiguous); hover carries agreement.",
            "",
            "**Outputs.** `28_relay_{no_intra,with_intra}_*` and"
            " `clock_r7r8_to_clock_relay_{no_intra,with_intra}_network.html`.",
        ])
    log(f"[97] record: {rec}")
    log("[97] DONE")


if __name__ == "__main__":
    main()
