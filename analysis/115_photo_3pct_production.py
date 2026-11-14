#!/usr/bin/env python
"""115 — photo-to-clock 3 % production, per-dataset source stores, 5 % summary.

Question
    Run the photo→clock lane at the new 3 % adjusted-ratio baseline and store
    each dataset's accepted source data for downstream analysis. Render the
    one main direct-edge-supported shared network and its 5 % summary.

Inputs
    data/processed/clock_network/clock_net_photo_to_clock_3pct_fm_banc_v1/
      production/<ds>/route_paths_type.csv, route_topk_pairs.csv (112 at 3 %)
    DROCAT direct connection fetch for BANC support

Outputs
    data/clock-paths/photo-to-clock/3pct/
      source_data/<ds>_{paths,edges,nodes}.csv + README.md
      tables/115_shared_{paths,edges,nodes,pair_budget,direct_edges,summary}.csv
      tables/5pct/115_shared_{paths,edges,nodes,summary}.csv
      figures/photo-to-clock_3pct_shared.html
      figures/photo-to-clock_5pct_shared.html
    records/<date>_type_mapper-photo-to-clock-3pct-preliminary/

Rule
    Shared = exact mapped FAFB+MCNS path at >3 %; BANC direct edge finding at
    >=3 synapses. Only the direct support is rendered. Edges carry per-dataset
    weight/ratio/adj; intermediate node labels are MCNS name newline (FAFB
    name) when different, with all per-dataset names in the node table. The
    5 % summary filters the stored 3 % paths; no pathfinding.
"""
import importlib.util
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import pandas as pd
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))

_spec113 = importlib.util.spec_from_file_location(
    "m113", Path(__file__).with_name("113_photo_2pct_three_banc_support_networks.py"))
m113 = importlib.util.module_from_spec(_spec113)
_spec113.loader.exec_module(m113)
m101, m89, m86 = m113.m101, m113.m89, m113.m86
m99 = m113.m99

ROOT = cs.PROCESSED_RUNS / "clock_net_photo_to_clock_3pct_fm_banc_v1"
PROD = ROOT / "production"
LANE = cs.CLOCK_PATHS / "photo-to-clock" / "3pct"
TABLES = LANE / "tables"
FIGS = LANE / "figures"
SRC = LANE / "source_data"
THRESHOLD = 0.03
SUMMARY = 0.05
SLUG = "photo-to-clock"
FORCE_ROLES = False
LABELS = ["FAFB", "MCNS", "BANC"]
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
         "BANC": "banc_v888"}
CLOCK = set(cs.CLOCK_TYPES)
PHOTO = set(m113.PHOTO_SOURCES)


def log(*a):
    print(*a, flush=True)


def _mode(series):
    s = series.dropna()
    return s.mode().iloc[0] if len(s) else None


def load_frames():
    if not (PROD / SAFES["FAFB"] / "route_paths_type.csv").is_file():
        cs.fail("3 % production missing; run `112 --threshold 0.03`")
    snap = m89.get_mapper_snapshot()
    if not snap.loaded:
        cs.fail(f"type mapper unavailable: {snap.metadata()}")
    mapper = snap.mapper
    m101.PROD = PROD
    raw = {lab: m101.load_photo(lab, mapper) for lab in LABELS}
    first = m101.first_edges(raw)
    combined = dict(raw)
    combined["BANC"] = m101.combine_banc(raw["BANC"], first)
    return raw, combined, snap


def source_path_table(lab, df):
    rows = []
    for r in df.itertuples(index=False):
        toks = str(r.path).split("->")
        rows.append({
            "path": r.path, "native_path": r.native_path,
            "source": toks[0], "target": toks[-1],
            "n_hops": len(toks) - 1,
            "min_ratio_adj": float(r.min_ratio_adj),
            "min_weight": float(r.min_weight),
            "intra_clock_edges": int(getattr(r, "intra_clock_edges", 0) or 0),
        })
    return pd.DataFrame(rows).sort_values(["source", "target", "path"])


def source_edge_table(lab, df):
    rec = defaultdict(lambda: {"n": 0, "w": 0.0, "r": 0.0, "adj": 0.0,
                               "nt": Counter()})
    for r in df.itertuples(index=False):
        toks = str(r.path).split("->")
        for i, e in enumerate(zip(toks, toks[1:])):
            x = rec[e]
            x["n"] += 1
            x["w"] += float(r.weights[i])
            x["r"] += float(r.ratios[i])
            x["adj"] += (float(r.ratios_adj[i])
                         if r.ratios_adj[i] is not None else 0.0)
            if r.nt_types[i]:
                x["nt"][r.nt_types[i]] += 1
    rows = []
    for (a, b), x in sorted(rec.items()):
        rows.append({
            "source": a, "target": b, "n_paths": x["n"],
            "weight": x["w"] / x["n"], "ratio": x["r"] / x["n"],
            "ratio_adj": x["adj"] / x["n"],
            "nt_type": x["nt"].most_common(1)[0][0] if x["nt"] else "unknown",
        })
    return pd.DataFrame(rows)


def node_names(nodes, by_path, mapper):
    labels, info = m89.display_node_names(
        nodes, by_path, mapper, verbatim=CLOCK | PHOTO | set(m113.VISUAL_LABELS))
    present = {lab: {t for p in frame.index for t in str(p).split("->")}
               for lab, frame in by_path.items()}
    out = {}
    for n in nodes:
        inf = info.get(n, {})
        def pick(lab):
            return inf.get(lab) or (n if n in present.get(lab, set()) else "")
        fafb, mcns, banc = pick("FAFB"), pick("MCNS"), pick("BANC")
        if n in CLOCK or n in PHOTO:
            label = n
        elif mcns:
            label = mcns
            if fafb and fafb != mcns:
                label = f"{mcns}\n({fafb})"
        else:
            label = fafb or n
        out[n] = {"label": label, "name_FAFB": fafb, "name_MCNS": mcns,
                  "name_BANC": banc, "dataset_info": json.dumps(inf, sort_keys=True)
                  if inf else ""}
    return out


def source_nodes(lab, edges, names):
    rows = []
    nodes = sorted(set(edges.source) | set(edges.target))
    for n in nodes:
        role = ("source" if n in PHOTO or n in m113.VISUAL_LABELS
                else "target" if n in CLOCK else "relay")
        nm = names.get(n, {})
        rows.append({
            "node": n, "canonical": n,
            "name_FAFB": nm.get("name_FAFB", n),
            "name_MCNS": nm.get("name_MCNS", n),
            "name_BANC": nm.get("name_BANC", n),
            "role": role,
            "in_degree": int((edges.target == n).sum()),
            "out_degree": int((edges.source == n).sum()),
        })
    return pd.DataFrame(rows)


def add_banc_metrics(direct, bodies):
    cache = m113._bodyid_edges()
    bm = pl.from_pandas(bodies.dropna(subset=["canon"]))
    post = bm.select(pl.col("bodyId").alias("bodyId_post"),
                     pl.col("canon").alias("post"))
    den = (cache.join(post, on="bodyId_post", how="inner")
           .group_by("post").agg(pl.col("weight").sum().alias("denom")))
    den = {r["post"]: float(r["denom"]) for r in den.to_dicts()}
    for table in direct:
        for rec in table.values():
            d = den.get(rec.get("target") if "target" in rec else None)
            rec["banc_direct_denom"] = d
            rec["banc_direct_ratio"] = (
                float(rec["banc_direct_weight"]) / d if d else None)
            rec["banc_direct_adj"] = rec["banc_direct_ratio"]


def _banc_vote(d):
    """The BANC NT vote, only for a BANC-supported edge."""
    if not d:
        return None
    value = d.get("banc_direct_nt")
    if value is None or pd.isna(value):
        return None
    value = str(value).strip().lower()
    if value in ("", "unknown", "unclear", "none", "nan", "na", "n/a"):
        return None
    return value if value in m86.KNOWN_NTS else None


def shared_edges(selected, by_path, direct, nodes_all):
    canon, vis = direct
    rec = defaultdict(lambda: {
        "paths": set(), "lab": defaultdict(
            lambda: {"w": 0.0, "r": 0.0, "adj": 0.0, "nt": Counter()})})
    for p in selected:
        toks = p.split("->")
        for i, e in enumerate(zip(toks, toks[1:])):
            x = rec[e]
            x["paths"].add(p)
            for lab in ("FAFB", "MCNS"):
                r = m113._row(by_path, lab, p)
                z = x["lab"][lab]
                z["w"] += float(r.weights[i])
                z["r"] += float(r.ratios[i])
                z["adj"] += (float(r.ratios_adj[i])
                             if r.ratios_adj[i] is not None else 0.0)
                if r.nt_types[i]:
                    z["nt"][r.nt_types[i]] += 1
    rows = []
    for e, x in sorted(rec.items()):
        d = (vis.get(e) if e[0] in m113.VISUAL_LABELS else canon.get(e))
        votes = {lab: (x["lab"][lab]["nt"].most_common(1)[0][0]
                       if x["lab"][lab]["nt"] else None)
                 for lab in ("FAFB", "MCNS")}
        # Shared pages use the third volume when BANC directly supports the
        # edge: two agreeing volumes are required among FAFB/MCNS/BANC.
        if d:
            votes["BANC"] = _banc_vote(d)
        known = Counter(v for v in votes.values() if v)
        top = known.most_common(1)
        consensus = top[0][0] if top and top[0][1] >= 2 else None
        n_votes = len(votes)
        n = len(x["paths"])
        rows.append({
            "source": e[0], "target": e[1],
            "weight": sum(x["lab"][lab]["w"]/n for lab in ("FAFB", "MCNS"))/2,
            "ratio": sum(x["lab"][lab]["r"]/n for lab in ("FAFB", "MCNS"))/2,
            "ratio_adj": sum(x["lab"][lab]["adj"]/n for lab in ("FAFB", "MCNS"))/2,
            "nt_type": consensus or "unknown",
            "nt_consensus": consensus or "",
            "nt_agreement": f"{top[0][1]}/{n_votes}" if consensus else f"0/{n_votes}",
            "nt_votes": "; ".join(f"{lab} {votes[lab] or 'no call'}"
                                  for lab in votes),
            "weight_FAFB": x["lab"]["FAFB"]["w"] / n,
            "ratio_FAFB": x["lab"]["FAFB"]["r"] / n,
            "adj_FAFB": x["lab"]["FAFB"]["adj"] / n,
            "nt_FAFB": votes.get("FAFB") or "",
            "weight_MCNS": x["lab"]["MCNS"]["w"] / n,
            "ratio_MCNS": x["lab"]["MCNS"]["r"] / n,
            "adj_MCNS": x["lab"]["MCNS"]["adj"] / n,
            "nt_MCNS": votes.get("MCNS") or "",
            "nt_BANC": votes.get("BANC") or "",
            "n_shared_paths": n,
            "is_visual_first": e[0] in m113.VISUAL_SOURCES,
            "intra_clock": e[0] in CLOCK and e[1] in CLOCK,
            "banc_direct_support": bool(d is not None),
            "banc_direct_weight": (float(d["banc_direct_weight"]) if d else None),
            "banc_direct_n_edges": (int(d["banc_direct_n_edges"]) if d else None),
            "banc_direct_weight_max": (float(d["banc_direct_weight_max"])
                                       if d else None),
            "banc_direct_nt": (d.get("banc_direct_nt") if d else None),
            "banc_direct_ratio": (d.get("banc_direct_ratio") if d else None),
            "banc_direct_adj": (d.get("banc_direct_adj") if d else None),
        })
    edges = pd.DataFrame(rows)
    edges["banc_direct_support"] = (
        edges.banc_direct_support & ~edges.is_visual_first)
    edges["class"] = ["supported" if x else "absent"
                      for x in edges.banc_direct_support]
    edges["edge_group"] = ["BANC supported" if x else "Shared (BANC absent)"
                           for x in edges.banc_direct_support]
    edges["line_style"] = ["solid" if x else "dashed"
                           for x in edges.banc_direct_support]
    return m86.add_adj_alpha(edges)


def make_nodes(edges, names):
    colors = m86.clock_color_map()
    rows = []
    for n in sorted(set(edges.source) | set(edges.target),
                    key=lambda x: (0 if x in PHOTO else 1 if x in CLOCK else 2, x)):
        role = "source" if n in PHOTO else "target" if n in CLOCK else "relay"
        color = (m113.m89.SOURCE_COLOR if role == "source"
                 else colors[n] if role == "target" else m86.RELAY_COLOR)
        inc = edges[(edges.source == n) | (edges.target == n)]
        nm = names.get(n, {})
        rows.append({
            "node": n, "role": role, "color": color, "figure": True,
            "label": nm.get("label", n),
            "name_FAFB": nm.get("name_FAFB", n),
            "name_MCNS": nm.get("name_MCNS", n),
            "name_BANC": nm.get("name_BANC", n),
            "dataset_info": nm.get("dataset_info", ""),
            "n_edges": len(inc),
            "supported_edges": int(inc.banc_direct_support.sum()),
            "absent_edges": int((~inc.banc_direct_support).sum()),
        })
    return pd.DataFrame(rows)


def edge_labels(edges):
    out = {}
    for r in edges.itertuples(index=False):
        out[(r.source, r.target)] = {
            "FAFB": f"{r.weight_FAFB:g} wt / {r.ratio_FAFB:.5g} ratio / "
                    f"{r.adj_FAFB:.5g} adj",
            "MCNS": f"{r.weight_MCNS:g} wt / {r.ratio_MCNS:.5g} ratio / "
                    f"{r.adj_MCNS:.5g} adj",
            "BANC direct": (f"{r.banc_direct_weight:g} wt / "
                            f"{r.banc_direct_ratio:.5g} ratio / "
                            f"{r.banc_direct_adj:.5g} adj"
                            if (pd.notna(r.banc_direct_weight)
                                and pd.notna(r.banc_direct_ratio))
                            else "absent"),
            "NT": r.nt_votes,
            "Shared paths": int(r.n_shared_paths),
        }
    return out


def shared_path_table(shared, combined):
    by_path = {lab: combined[lab].drop_duplicates("path").set_index("path")
               for lab in LABELS}
    banc_paths = set(combined["BANC"].path)
    rows = []
    for p in shared:
        toks = p.split("->")
        f, m = m113._row(by_path, "FAFB", p), m113._row(by_path, "MCNS", p)
        holders = ["FAFB", "MCNS"]
        ratios = [float(f.min_ratio_adj), float(m.min_ratio_adj)]
        weights = [float(f.min_weight), float(m.min_weight)]
        b = m113._row(by_path, "BANC", p) if p in banc_paths else None
        if b is not None:
            holders.append("BANC")
            ratios.append(float(b.min_ratio_adj))
            weights.append(float(b.min_weight))
        rows.append({
            "path": p, "source": toks[0], "target": toks[-1],
            "support_volumes": "+".join(holders),
            "conserved": len(holders) == 3,
            "n_hops": len(toks) - 1,
            "FAFB_min_ratio_adj": float(f.min_ratio_adj),
            "MCNS_min_ratio_adj": float(m.min_ratio_adj),
            "BANC_min_ratio_adj": (float(b.min_ratio_adj) if b is not None else None),
            "FAFB_min_weight": float(f.min_weight),
            "MCNS_min_weight": float(m.min_weight),
            "BANC_min_weight": (float(b.min_weight) if b is not None else None),
            "mean_min_ratio_adj": sum(ratios) / len(ratios),
            "min_ratio_adj": min(ratios),
            "shared_min_ratio_adj": min(ratios[0], ratios[1]),
            "conserved_min_ratio_adj": min(ratios) if len(ratios) == 3 else None,
            "mean_min_weight": sum(weights) / len(weights),
            "banc_complete_path": b is not None,
        })
    df = pd.DataFrame(rows)
    df = df.sort_values(["source", "target", "mean_min_ratio_adj",
                         "mean_min_weight", "path"],
                        ascending=[True, True, False, False, True])
    df["pair_rank"] = df.groupby(["source", "target"]).cumcount() + 1
    df["pair_accepted"] = df.groupby(["source", "target"])["path"].transform("size")
    return df


def render_view(selected, paths_df, combined, raw, direct, mapper, tag, out_html, note):
    by_path = {lab: combined[lab].drop_duplicates("path").set_index("path")
               for lab in LABELS}
    names_by_path = {lab: raw[lab].drop_duplicates("path").set_index("path")
                     for lab in LABELS}
    edges = shared_edges(selected, by_path, direct, set(selected))
    nodes_all = set(edges.source) | set(edges.target)
    names = node_names(nodes_all, names_by_path, mapper)
    nodes = make_nodes(edges, names)
    labels = edge_labels(edges)
    if FORCE_ROLES:
        # The viewer otherwise infers a role from in/out degree, which turns
        # a source that also receives an intra-source edge into an
        # intermediate. Pass the declared roles through the edge-list group
        # columns so every queried source is drawn and grouped as a source.
        role_map = dict(zip(nodes.node, nodes.role))
        edges = edges.copy()
        edges["source_group"] = edges.source.map(role_map).fillna("intermediate")
        edges["target_group"] = edges.target.map(role_map).fillna("intermediate")
    out_dir = out_html.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    m86.render_network(
        edges, nodes, labels,
        {"all3": set(), "shared_fig": {"FAFB+MCNS": set(selected)},
         "shared_all": {"FAFB+MCNS": set(selected)},
         "selected_all": set(selected), "selected_fig": set(selected)},
        out_html, "support", base_filename=out_html.stem,
        note_override=note, metric_label="Synapses (FAFB+MCNS mean)",
        unknown_nt_label="No NT consensus", network_layout="cose-bilkent",
        layout_randomize=True,
        group_colors={"BANC supported": "#6B7280",
                      "Shared (BANC absent)": "#6B7280"},
        out_dir=out_dir)
    return edges, nodes


def main():
    m86.apply_nt_palette()
    m86.set_alpha_rules(THRESHOLD)
    log(f"[115] {SLUG} 3 % production — {datetime.now():%Y-%m-%d %H:%M:%S}")
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    SRC.mkdir(parents=True, exist_ok=True)
    raw, combined, snap = load_frames()
    mapper = snap.mapper
    # Per-dataset source stores
    src_counts = {}
    for lab in LABELS:
        df = raw[lab]
        pt = source_path_table(lab, df)
        et = source_edge_table(lab, df)
        nt = node_names(set(et.source) | set(et.target),
                        {lab: df.drop_duplicates("path").set_index("path")},
                        mapper)
        nn = source_nodes(lab, et, nt)
        pt.to_csv(SRC / f"{lab}_paths.csv", index=False)
        et.to_csv(SRC / f"{lab}_edges.csv", index=False)
        nn.to_csv(SRC / f"{lab}_nodes.csv", index=False)
        src_counts[lab] = (len(pt), len(et), len(nn))
        log(f"[115] source {lab}: {len(pt)} paths / {len(et)} edges / {len(nn)} nodes")
    with (SRC / "README.md").open("w") as fh:
        fh.write(f"# {SLUG} 3 % source data\n\n"
                 "Per-dataset accepted paths, edges and nodes at the 3 % "
                 "adjusted-ratio gate. `native_path` preserves the DROCAT "
                 "spelling; `path` is the mapped path. BANC uses its native "
                 "source labels; the combined parent-prefixed "
                 "path is only used in the shared topology.\n\n"
                 "| Dataset | Paths | Edges | Nodes |\n| --- | ---: | ---: | ---: |\n")
        for lab, (np_, ne, nn_) in src_counts.items():
            fh.write(f"| {lab} | {np_} | {ne} | {nn_} |\n")
        fh.write("\n`<ds>_paths.csv`: path, native_path, source, target, n_hops, "
                 "min_ratio_adj, min_weight, intra_clock_edges.\n"
                 "`<ds>_edges.csv`: per-hop mean weight/ratio/adj, path count, NT.\n"
                 "`<ds>_nodes.csv`: canonical node, per-dataset names, role, degree.\n")
    # Shared topology
    path_sets = {lab: set(combined[lab].path) for lab in LABELS}
    shared = sorted(path_sets["FAFB"] & path_sets["MCNS"])
    if not shared:
        cs.fail("no FAFB+MCNS shared path at 3 %")
    bodies = m113._banc_body_types()
    base_pairs = list({(a, b) for p in shared
                       for a, b in zip(p.split("->"), p.split("->")[1:])})
    log(f"[115] shared {len(shared)} paths / {len(base_pairs)} edges; "
        "direct BANC finding")
    m113.DIRECT_ROOT = ROOT / "banc_direct_finding"
    m113.THRESHOLD = THRESHOLD
    direct = m113.banc_direct_edges_finddirect(
        base_pairs, {n for p in shared for n in p.split("->")}, bodies)
    for table in direct:
        for (a, b), rec in table.items():
            rec["target"] = b
    add_banc_metrics(direct, bodies)
    paths_df = shared_path_table(shared, combined)
    paths_df.to_csv(TABLES / "115_shared_paths.csv", index=False)
    main_edges, main_nodes = render_view(
        shared, paths_df, combined, raw, direct, mapper, "3pct",
        FIGS / f"{SLUG}_3pct_shared.html",
        f"3 % main shared network: {len(shared):,} FAFB+MCNS paths. "
        "Solid = BANC direct edge support at >=3 synapses; dashed = shared "
        "without BANC support. NT hue, strength alpha, per-dataset values in hover.")
    main_edges.to_csv(TABLES / "115_shared_edges.csv", index=False)
    main_nodes.to_csv(TABLES / "115_shared_nodes.csv", index=False)
    direct_rows = []
    for name, table in (("canonical", direct[0]), ("visual", direct[1])):
        for (a, b), r in table.items():
            direct_rows.append({"table": name, "source": a, "target": b,
                                **{k: r.get(k) for k in (
                                    "banc_direct_weight", "banc_direct_n_edges",
                                    "banc_direct_weight_max", "banc_direct_nt",
                                    "banc_direct_ratio", "banc_direct_adj")}})
    pd.DataFrame(direct_rows).to_csv(TABLES / "115_direct_edges.csv", index=False)
    m113.PROD = PROD
    m113.THRESHOLD = THRESHOLD
    budget = m113.pair_budget()
    budget.to_csv(TABLES / "115_pair_budget.csv", index=False)
    # 5 % summary
    sel5 = paths_df[paths_df.shared_min_ratio_adj > SUMMARY].path.tolist()
    if not sel5:
        cs.fail("no shared path above 5 %")
    p5 = paths_df[paths_df.shared_min_ratio_adj > SUMMARY].copy()
    m86.set_alpha_rules(SUMMARY)
    e5, n5 = render_view(
        sel5, p5, combined, raw, direct, mapper, "5pct",
        FIGS / f"{SLUG}_5pct_shared.html",
        f"5 % summary of the 3 % shared paths: {len(sel5):,} paths. "
        "Solid = BANC direct edge support at >=3 synapses; dashed = shared "
        "without BANC support. Same direct-only topology rules.")
    t5 = TABLES / "5pct"
    t5.mkdir(parents=True, exist_ok=True)
    p5.to_csv(t5 / "115_shared_paths.csv", index=False)
    e5.to_csv(t5 / "115_shared_edges.csv", index=False)
    n5.to_csv(t5 / "115_shared_nodes.csv", index=False)
    summary = pd.DataFrame([
        ("threshold", THRESHOLD), ("summary_threshold", SUMMARY),
        ("FAFB_raw", len(pd.read_csv(PROD / SAFES["FAFB"] / "route_paths_type.csv"))),
        ("MCNS_raw", len(pd.read_csv(PROD / SAFES["MCNS"] / "route_paths_type.csv"))),
        ("BANC_raw", len(pd.read_csv(PROD / SAFES["BANC"] / "route_paths_type.csv"))),
        ("shared_paths", len(shared)), ("shared_edges", len(main_edges)),
        ("shared_nodes", len(main_nodes)),
        ("3pct_direct_supported", int(main_edges.banc_direct_support.sum())),
        ("5pct_paths", len(sel5)), ("5pct_edges", len(e5)),
        ("5pct_nodes", len(n5)),
        ("5pct_direct_supported", int(e5.banc_direct_support.sum())),
    ], columns=["metric", "value"])
    summary.to_csv(TABLES / "115_summary.csv", index=False)
    log("[115]\n" + summary.to_string(index=False))
    log("[115] DONE")


if __name__ == "__main__":
    main()
