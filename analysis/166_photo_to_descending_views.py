#!/usr/bin/env python
"""166 — photo-to-descending views and the clock-including summary.

Reads
    data/processed/clock_network_32types_paths/photo_to_descending_v1/
      production/family/<ds>/route_paths_type.csv
      production/family/<ds>/route_topk_pairs.csv
    the BANC connectivity cache (direct support only)

Writes
    data/clock-paths-32types/photo-to-descending/1pct/
      source_data/<ds>_{paths,edges,nodes}.csv
      tables/165_shared_{paths,edges,nodes,pair_budget,direct_edges,summary}.csv
      tables/thresholds/{3pct,5pct}/165_shared_*.csv
      figures/photo-to-descending_1pct_shared.html
      figures/thresholds/{3pct,5pct}/photo-to-descending_<tag>_shared.html
      clock_including_summary/
        README.md
        tables/clock_including_paths.csv
        tables/clock_bridge_counts.csv
        tables/clock_usage.csv
        tables/dn_family_summary.csv
        tables/thresholds.csv
        tables/clock_free_complement.csv
        figures/photo-to-descending_{1pct,3pct,5pct}_clock-including_shared.html

Rule
    Shared = exact FAFB+MCNS mapped path present at the 3 % gate.  BANC
    support = direct edge finding at >=3 synapses; only direct support is
    drawn.  Clock-including = at least one of the 32 clock labels at an
    interior path position.  The clock-free complement is reported so the
    summary can state the mediated fraction.  The full page keeps every
    shared path; the summary page keeps only the clock-including subset.
    Topology is path-level; no edge is cut to tidy the hierarchy.
"""
from __future__ import annotations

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
import _clock_paths_32types_support as cs32  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
sys.modules["_clock_network_support"] = cs32

import coana  # noqa: E402


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).with_name(filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


m86 = _load("m86", "86_merged_conserved_network.py")
m89 = _load("m89", "89_type_pruned_paths.py")
m113 = _load("m113", "113_photo_2pct_three_banc_support_networks.py")

ROOT = cs32.PROCESSED_RUNS / "photo_to_descending_1pct_v1"
PRODUCTION = ROOT / "production" / "family"
LANE = cs32.CLOCK_PATHS / "photo-to-descending"
TABLES = LANE / "1pct" / "tables"
FIGS = LANE / "1pct" / "figures"
SRC = LANE / "1pct" / "source_data"
SUMMARY = LANE / "clock_including_summary"
STABLES = SUMMARY / "tables"
SFIGS = SUMMARY / "figures"
CENSUS = cs32.CLOCK_PATHS / "modules" / "census" / "module_scope_all.csv"
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
         "BANC": "banc_v888"}
LABELS = list(SAFES)
CLOCK = set(cs32.CLOCK_TYPES)
PHOTO = {"R7", "R8", "R1-6", "HBeyelet", "L1", "L2", "L3", "L4", "T1",
         "aMe1", "aMe3", "aMe6a", "aMe10", "MTe40", "cM09"}
THRESHOLD = 0.01
VIEWS = (("3pct", 0.03), ("5pct", 0.05))
SOURCE_COLOR = "#5096E6"
TARGET_COLOR = "#B43030"


def log(*a):
    print("[166]", *a, flush=True)


def _json_list(value):
    if isinstance(value, str):
        try:
            return json.loads(value)
        except ValueError:
            return []
    return list(value) if value is not None else []


def load_prod(lab):
    path = PRODUCTION / SAFES[lab] / "route_paths_type.csv"
    if not path.is_file():
        cs32.fail(f"missing family production: {path}")
    d = pd.read_csv(path, dtype={"path": str})
    nt_map = cs32.live_nt_map()
    rows = []
    for r in d.itertuples(index=False):
        toks = str(r.path).split("->")
        rows.append({
            "path": r.path, "native_path": r.path,
            "source": toks[0], "target": toks[-1],
            "n_hops": len(toks) - 1,
            "weights": _json_list(r.weights),
            "ratios": _json_list(r.ratios),
            "ratios_adj": _json_list(r.ratios_adj),
            "nt_types": [m89.normalise_nt(x, nt_map)
                         for x in _json_list(r.nt_types)],
            "min_ratio_adj": float(r.min_ratio_adj),
            "min_weight": float(r.min_weight),
        })
    out = (pd.DataFrame(rows)
           .sort_values(["path", "min_ratio_adj", "min_weight"],
                        ascending=[True, False, False])
           .drop_duplicates("path").reset_index(drop=True))
    info = out.path.apply(path_clock_info)
    info = pd.DataFrame(list(info))
    out = pd.concat([out, info], axis=1)
    out["dn_family"] = out.target
    out["passes_3pct"] = out.min_ratio_adj > 0.03
    out["passes_5pct"] = out.min_ratio_adj > 0.05
    return out


def path_clock_info(path):
    toks = str(path).split("->")
    interior = toks[1:-1]
    seq = [x for x in interior if x in CLOCK]
    return {
        "clock_including": bool(seq),
        "clock_sequence": "->".join(seq),
        "first_clock": seq[0] if seq else None,
        "last_clock": seq[-1] if seq else None,
        "n_clock_tokens": len(seq),
        "n_clock_types": len(set(seq)),
        "clock_free": not seq,
    }


SHARED_COLUMNS = [
    "path", "source", "dn_family", "dn_type", "support_volumes",
    "conserved", "n_hops", "clock_including", "clock_sequence",
    "first_clock", "last_clock", "n_clock_tokens", "n_clock_types",
    "clock_free", "min_ratio_adj_FAFB", "min_ratio_adj_MCNS",
    "min_ratio_adj_BANC", "min_weight_FAFB", "min_weight_MCNS",
    "min_weight_BANC", "mean_min_ratio_adj", "min_ratio_adj",
    "shared_min_ratio_adj", "passes_3pct", "passes_5pct",
    "conserved_min_ratio_adj", "mean_min_weight", "banc_complete_path",
    "pair_rank", "pair_accepted",
]


def shared_paths(frames):
    f = frames["FAFB"].set_index("path")
    m = frames["MCNS"].set_index("path")
    b = frames["BANC"].set_index("path")
    shared = sorted(set(f.index) & set(m.index))
    if not shared:
        log("no exact FAFB+MCNS shared photo->DN path; "
            "the bridge-triple summary is the cross-volume unit")
        return pd.DataFrame(columns=SHARED_COLUMNS)
    rows = []
    for p in shared:
        toks = p.split("->")
        fr, mr = f.loc[p], m.loc[p]
        br = b.loc[p] if p in b.index else None
        info = path_clock_info(p)
        holders = ["FAFB", "MCNS"] + (["BANC"] if br is not None else [])
        ratios = [float(fr.min_ratio_adj), float(mr.min_ratio_adj)]
        weights = [float(fr.min_weight), float(mr.min_weight)]
        if br is not None:
            ratios.append(float(br.min_ratio_adj))
            weights.append(float(br.min_weight))
        rows.append({
            "path": p, "source": toks[0],
            "dn_family": toks[-1], "dn_type": toks[-1],
            "support_volumes": "+".join(holders),
            "conserved": br is not None,
            "n_hops": len(toks) - 1,
            **info,
            "min_ratio_adj_FAFB": float(fr.min_ratio_adj),
            "min_ratio_adj_MCNS": float(mr.min_ratio_adj),
            "min_ratio_adj_BANC": (float(br.min_ratio_adj)
                                   if br is not None else None),
            "min_weight_FAFB": float(fr.min_weight),
            "min_weight_MCNS": float(mr.min_weight),
            "min_weight_BANC": (float(br.min_weight)
                                if br is not None else None),
            "mean_min_ratio_adj": sum(ratios) / len(ratios),
            "min_ratio_adj": min(ratios),
            "shared_min_ratio_adj": min(ratios[0], ratios[1]),
            "passes_3pct": bool(min(ratios[0], ratios[1]) > 0.03),
            "passes_5pct": bool(min(ratios[0], ratios[1]) > 0.05),
            "conserved_min_ratio_adj": (min(ratios)
                                        if len(ratios) == 3 else None),
            "mean_min_weight": sum(weights) / len(weights),
            "banc_complete_path": br is not None,
        })
    df = pd.DataFrame(rows).sort_values(
        ["dn_family", "source", "mean_min_ratio_adj",
         "mean_min_weight", "path"],
        ascending=[True, True, False, False, True])
    df["pair_rank"] = df.groupby(["source", "dn_family"]).cumcount() + 1
    df["pair_accepted"] = (df.groupby(["source", "dn_family"])["path"]
                           .transform("size"))
    return df


def bridge_counts(df):
    rows = []
    for (source, clock, family), g in df[df.clock_including].groupby(
            ["source", "first_clock", "dn_family"]):
        rows.append({
            "source": source, "first_clock": clock, "dn_family": family,
            "paths": len(g),
            "n_hops_min": int(g.n_hops.min()),
            "n_hops_mean": round(float(g.n_hops.mean()), 2),
            "shared_min_ratio_adj_min": float(g.shared_min_ratio_adj.min()),
            "shared_min_ratio_adj_mean": round(
                float(g.shared_min_ratio_adj.mean()), 5),
            "paths_3pct": int(g.passes_3pct.sum()),
            "paths_5pct": int(g.passes_5pct.sum()),
            "conserved_paths": int(g.conserved.sum()),
        })
    return pd.DataFrame(rows).sort_values(
        ["source", "dn_family", "paths"], ascending=[True, True, False])


def clock_usage(df):
    rows = []
    clock_df = df[df.clock_including]
    for clock in sorted(CLOCK):
        sub = clock_df[clock_df.clock_sequence.str.contains(
            rf"(?:^|->){re_escape(clock)}(?:->|$)", regex=True)]
        if sub.empty:
            continue
        rows.append({
            "clock_type": clock,
            "paths": len(sub),
            "as_first_clock": int((sub.first_clock == clock).sum()),
            "as_last_clock": int((sub.last_clock == clock).sum()),
            "as_middle_clock": int(((sub.first_clock != clock)
                                    & (sub.last_clock != clock)).sum()),
            "dn_families": sub.dn_family.nunique(),
            "sources": sub.source.nunique(),
            "paths_3pct": int(sub.passes_3pct.sum()),
            "paths_5pct": int(sub.passes_5pct.sum()),
            "conserved_paths": (int(sub["conserved"].sum())
                                if "conserved" in sub.columns else 0),
        })
    return pd.DataFrame(rows).sort_values("paths", ascending=False)


def re_escape(text):
    import re
    return re.escape(text)


def dn_family_summary(df):
    rows = []
    for family, g in df.groupby("dn_family"):
        ci = g[g.clock_including]
        rows.append({
            "dn_family": family, "paths_1pct": len(g),
            "paths_3pct": int(g.passes_3pct.sum()),
            "paths_5pct": int(g.passes_5pct.sum()),
            "clock_including_1pct": len(ci),
            "clock_including_3pct": int(ci.passes_3pct.sum()),
            "clock_including_5pct": int(ci.passes_5pct.sum()),
            "clock_including_pct": round(100 * len(ci) / len(g), 2),
            "clock_free": int((~g.clock_including).sum()),
            "clock_types": ci.clock_sequence.str.split("->").explode().nunique(),
            "top_clock": (ci.clock_sequence.str.split("->").explode()
                          .value_counts().index[0] if len(ci) else None),
            "conserved_paths": (int(g["conserved"].sum())
                                if "conserved" in g.columns else 0),
            "sources": g.source.nunique(),
        })
    return pd.DataFrame(rows).sort_values("paths_1pct", ascending=False)


def bridge_census(frames):
    """Per-volume source × first clock × DN family counts.

    This is the cross-volume unit when exact FAFB+MCNS full paths are absent:
    the non-clock relays may differ between volumes, but the bridge triple is
    comparable.
    """
    rows = []
    for lab, d in frames.items():
        ci = d[d.clock_including]
        if ci.empty:
            continue
        g = (ci.groupby(["source", "first_clock", "dn_family"])
             .agg(paths=("path", "size"),
                  min_ratio=("min_ratio_adj", "min"),
                  mean_ratio=("min_ratio_adj", "mean"),
                  min_hops=("n_hops", "min"),
                  paths_3pct=("passes_3pct", "sum"),
                  paths_5pct=("passes_5pct", "sum"))
             .reset_index())
        g["dataset"] = lab
        rows.append(g)
    if not rows:
        return pd.DataFrame(), pd.DataFrame()
    per = pd.concat(rows, ignore_index=True)
    cnt = (per.pivot_table(index=["source", "first_clock", "dn_family"],
                           columns="dataset", values="paths",
                           fill_value=0).reset_index())
    for lab in LABELS:
        if lab not in cnt.columns:
            cnt[lab] = 0
    cnt["volumes"] = cnt[LABELS].gt(0).apply(
        lambda r: "+".join(lab for lab in LABELS if r[lab]), axis=1)
    cnt["shared_fm"] = (cnt["FAFB"] > 0) & (cnt["MCNS"] > 0)
    cnt["conserved_all"] = (cnt[LABELS] > 0).all(axis=1)
    return per, cnt


def pair_budget():
    frames = []
    for lab in LABELS:
        p = PRODUCTION / SAFES[lab] / "route_topk_pairs.csv"
        if not p.is_file():
            continue
        d = pd.read_csv(p)
        d["dataset"] = lab
        frames.append(d)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def write_tables(frames):
    for d in (TABLES, STABLES, SRC):
        d.mkdir(parents=True, exist_ok=True)
    shared = shared_paths(frames)
    shared.to_csv(TABLES / "165_shared_paths.csv", index=False)
    ci = shared[shared.clock_including].copy()
    ci.to_csv(STABLES / "clock_including_paths.csv", index=False)
    shared[~shared.clock_including].to_csv(
        STABLES / "clock_free_complement.csv", index=False)
    bridge_counts(ci).to_csv(STABLES / "clock_bridge_counts.csv", index=False)
    clock_usage(shared).to_csv(STABLES / "clock_usage.csv", index=False)
    dn_family_summary(shared).to_csv(
        STABLES / "dn_family_summary.csv", index=False)
    # Per-volume clock-including tables and the cross-volume bridge census.
    for lab, d in frames.items():
        d[d.clock_including].to_csv(
            TABLES / f"clock_including_paths_{lab}.csv", index=False)
        clock_usage(d).to_csv(STABLES / f"clock_usage_{lab}.csv", index=False)
        dn_family_summary(d).to_csv(
            STABLES / f"dn_family_summary_{lab}.csv", index=False)
    per, cnt = bridge_census(frames)
    per.to_csv(STABLES / "clock_bridge_counts.csv", index=False)
    cnt.to_csv(STABLES / "clock_bridge_shared.csv", index=False)
    budget = pair_budget()
    budget.to_csv(TABLES / "165_pair_budget.csv", index=False)
    # Per-dataset source stores
    counts = {}
    for lab in LABELS:
        d = frames[lab]
        d.drop(columns=["weights", "ratios", "ratios_adj", "nt_types"]).to_csv(
            SRC / f"{lab}_paths.csv", index=False)
        counts[lab] = len(d)
    # Threshold views from the stored 1 % paths; no pathfinding.
    for tag, cut in VIEWS:
        d = TABLES / "thresholds" / tag
        d.mkdir(parents=True, exist_ok=True)
        s = shared[shared.shared_min_ratio_adj > cut]
        s.to_csv(d / "165_shared_paths.csv", index=False)
        c = s[s.clock_including]
        c.to_csv(d / "165_clock_including_paths.csv", index=False)
    # Per-family threshold table from the per-volume bridge census.
    if not per.empty:
        fam = (per.groupby(["dn_family", "dataset"])
               .agg(paths_1pct=("paths", "sum"),
                    paths_3pct=("paths_3pct", "sum"),
                    paths_5pct=("paths_5pct", "sum"),
                    min_ratio=("min_ratio", "min"))
               .reset_index())
    else:
        fam = pd.DataFrame()
    fam.to_csv(STABLES / "thresholds.csv", index=False)
    # Core summary
    pct = round(100 * len(ci) / len(shared), 2) if len(shared) else 0.0
    rows = [
        ("base_threshold", THRESHOLD),
        ("FAFB_paths", len(frames["FAFB"])),
        ("MCNS_paths", len(frames["MCNS"])),
        ("BANC_paths", len(frames["BANC"])),
        ("shared_paths_1pct", len(shared)),
        ("shared_paths_3pct", int(shared.passes_3pct.sum())),
        ("shared_paths_5pct", int(shared.passes_5pct.sum())),
        ("shared_conserved", int(shared.conserved.sum())),
        ("clock_including_1pct", len(ci)),
        ("clock_including_3pct", int(ci.passes_3pct.sum())),
        ("clock_including_5pct", int(ci.passes_5pct.sum())),
        ("clock_free_1pct", int((~shared.clock_including).sum())),
        ("clock_including_pct_1pct", pct),
        ("clock_types_used", ci.clock_sequence.str.split("->").explode().nunique()),
        ("dn_families_reached", int(frames["FAFB"].dn_family.nunique()
                                    | frames["MCNS"].dn_family.nunique()
                                    | frames["BANC"].dn_family.nunique())),
        ("sources", shared.source.nunique()),
        ("bridge_triples", len(cnt)),
        ("bridge_triples_shared_fm",
         int(cnt.shared_fm.sum()) if "shared_fm" in cnt.columns else 0),
        ("bridge_triples_conserved",
         int(cnt.conserved_all.sum()) if "conserved_all" in cnt.columns else 0),
    ]
    pd.DataFrame(rows, columns=["metric", "value"]).to_csv(
        TABLES / "165_summary.csv", index=False)
    log(f"shared {len(shared):,}; clock-including {len(ci):,} "
        f"({pct:.1f} %); bridge triples {len(cnt):,}")
    return shared


# ---------------------------------------------------------------------------
# Direct BANC support
# ---------------------------------------------------------------------------
def dn_census():
    d = pd.read_csv(CENSUS, dtype={"bodyId": str})
    d = d[(d.module == "descending") & (d.kept.astype(bool))].copy()
    d["label"] = "descending_" + d.module_label.astype(str)
    return d


def banc_bodies_with_dn():
    bodies = m113._banc_body_types()
    dn = dn_census()
    dn = dn[dn.dataset == "BANC"][["bodyId", "label"]]
    mp = dict(zip(dn.bodyId.astype(str), dn.label))
    mask = bodies.bodyId.isin(mp)
    bodies.loc[mask, "canon"] = bodies.loc[mask, "bodyId"].map(mp)
    bodies.loc[mask, "vis"] = bodies.loc[mask, "bodyId"].map(mp)
    return bodies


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
            d = den.get(rec.get("target"))
            rec["banc_direct_denom"] = d
            rec["banc_direct_ratio"] = (
                float(rec["banc_direct_weight"]) / d if d else None)
            rec["banc_direct_adj"] = rec["banc_direct_ratio"]


def direct_support(shared):
    bodies = banc_bodies_with_dn()
    pairs = list({(a, b) for p in shared.path
                  for a, b in zip(p.split("->"), p.split("->")[1:])})
    nodes = {n for p in shared.path for n in p.split("->")}
    m113.DIRECT_ROOT = ROOT / "banc_direct_finding"
    m113.MAPPING = cs32.LABEL_MAP
    m113.THRESHOLD = THRESHOLD
    direct = m113.banc_direct_edges_finddirect(pairs, nodes, bodies)
    add_banc_metrics(direct, bodies)
    return direct


# ---------------------------------------------------------------------------
# Edges and nodes
# ---------------------------------------------------------------------------
def _row(by_path, lab, path):
    r = by_path[lab].loc[path]
    return r.iloc[0] if isinstance(r, pd.DataFrame) else r


def shared_edges(selected, by_path, direct):
    canon, vis = direct
    rec = defaultdict(lambda: {
        "paths": set(),
        "lab": defaultdict(lambda: {"w": 0.0, "r": 0.0, "adj": 0.0,
                                    "nt": Counter()})})
    for p in selected:
        toks = p.split("->")
        for i, e in enumerate(zip(toks, toks[1:])):
            x = rec[e]
            x["paths"].add(p)
            for lab in ("FAFB", "MCNS"):
                r = _row(by_path, lab, p)
                z = x["lab"][lab]
                z["w"] += float(r.weights[i])
                z["r"] += float(r.ratios[i])
                z["adj"] += float(r.ratios_adj[i])
                if r.nt_types[i]:
                    z["nt"][r.nt_types[i]] += 1
    rows = []
    for e, x in sorted(rec.items()):
        d = (vis.get(e) if e[0] in m113.VISUAL_LABELS else canon.get(e))
        votes = {lab: (x["lab"][lab]["nt"].most_common(1)[0][0]
                       if x["lab"][lab]["nt"] else None)
                 for lab in ("FAFB", "MCNS")}
        known = Counter(v for v in votes.values() if v)
        top = known.most_common(1)
        consensus = top[0][0] if top and top[0][1] >= 2 else None
        n = len(x["paths"])
        rows.append({
            "source": e[0], "target": e[1],
            "weight": sum(x["lab"][lab]["w"] / n for lab in ("FAFB", "MCNS")) / 2,
            "ratio": sum(x["lab"][lab]["r"] / n for lab in ("FAFB", "MCNS")) / 2,
            "ratio_adj": sum(x["lab"][lab]["adj"] / n
                             for lab in ("FAFB", "MCNS")) / 2,
            "nt_type": consensus or "unknown",
            "nt_consensus": consensus or "",
            "nt_agreement": f"{top[0][1]}/{len(votes)}" if consensus else "0/2",
            "nt_votes": "; ".join(f"{lab} {votes[lab] or 'no call'}"
                                  for lab in ("FAFB", "MCNS")),
            "weight_FAFB": x["lab"]["FAFB"]["w"] / n,
            "ratio_FAFB": x["lab"]["FAFB"]["r"] / n,
            "adj_FAFB": x["lab"]["FAFB"]["adj"] / n,
            "nt_FAFB": votes.get("FAFB") or "",
            "weight_MCNS": x["lab"]["MCNS"]["w"] / n,
            "ratio_MCNS": x["lab"]["MCNS"]["r"] / n,
            "adj_MCNS": x["lab"]["MCNS"]["adj"] / n,
            "nt_MCNS": votes.get("MCNS") or "",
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


def node_names(nodes, by_path, mapper, verbatim):
    labels, info = m89.display_node_names(
        nodes, by_path, mapper, verbatim=verbatim)
    present = {lab: {t for p in frame.index for t in str(p).split("->")}
               for lab, frame in by_path.items()}
    out = {}
    for n in nodes:
        inf = info.get(n, {})
        def pick(lab):
            return inf.get(lab) or (n if n in present.get(lab, set()) else "")
        fafb, mcns, banc = pick("FAFB"), pick("MCNS"), pick("BANC")
        if n in verbatim:
            label = n
        elif mcns:
            label = mcns
            if fafb and fafb != mcns:
                label = f"{mcns}\n({fafb})"
        else:
            label = fafb or n
        out[n] = {"label": label, "name_FAFB": fafb, "name_MCNS": mcns,
                  "name_BANC": banc,
                  "dataset_info": json.dumps(inf, sort_keys=True) if inf else ""}
    return out


def make_nodes(edges, names, dn_labels):
    colors = m86.clock_color_map()
    rows = []
    for n in sorted(set(edges.source) | set(edges.target),
                    key=lambda x: (0 if x in PHOTO else
                                   1 if x in dn_labels else
                                   2 if x in CLOCK else 3, x)):
        if n in PHOTO:
            role, color = "source", SOURCE_COLOR
        elif n in dn_labels:
            role, color = "target", TARGET_COLOR
        elif n in CLOCK:
            role, color = "relay", colors.get(n, m86.RELAY_COLOR)
        else:
            role, color = "relay", m86.RELAY_COLOR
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


def render_view(shared_df, selected, by_path, raw, direct, mapper,
                out_html, note, dn_labels, threshold):
    edges = shared_edges(selected, by_path, direct)
    nodes_all = set(edges.source) | set(edges.target)
    names = node_names(nodes_all, by_path, mapper, CLOCK | PHOTO | dn_labels)
    nodes = make_nodes(edges, names, dn_labels)
    labels = edge_labels(edges)
    out_dir = out_html.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    m86.set_alpha_rules(threshold)
    m86.render_network(
        edges, nodes, labels,
        {"all3": set(shared_df.loc[shared_df.conserved, "path"])
         & set(selected),
         "shared_fig": {"FAFB+MCNS": set(selected)},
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


def render_bridge_from_census(per, cnt, out_html=None, note_extra="",
                              layout="dagre"):
    """Collapsed source → first clock → DN family summary page.

    This page is the cross-volume unit when no exact FAFB+MCNS full path
    exists.  Its edge weight is a composed path count (stored photo→clock
    paths × stored clock→DN paths), not a continuous bodyId path; the note
    on the page says so.  The path-level continuous evidence stays in the
    per-volume `clock_including_paths_<ds>.csv` tables.
    """
    m86.apply_nt_palette()
    m86.CLOCK = set(CLOCK)
    m86.clock_color_map = lambda: cs32.normalized_clock_colors()
    if per.empty:
        cs32.fail("no clock-including paths for the bridge summary")
    shared_map = {(r.source, r.first_clock, r.dn_family): bool(r.shared_fm)
                  for r in cnt.itertuples()}
    agg = {}
    for r in per.itertuples(index=False):
        sh = shared_map.get((r.source, r.first_clock, r.dn_family), False)
        for e in ((r.source, r.first_clock), (r.first_clock, r.dn_family)):
            x = agg.setdefault(e, {"w": 0.0, "ra": 0.0, "n": 0,
                                   "shared": False})
            x["w"] += float(r.paths)
            x["ra"] += float(r.mean_ratio) * float(r.paths)
            x["n"] += int(r.paths)
            x["shared"] |= sh
    rows = []
    for (a, b), x in sorted(agg.items()):
        ra = x["ra"] / x["w"] if x["w"] else 0.0
        rows.append({
            "source": a, "target": b, "weight": x["w"], "ratio": ra,
            "ratio_adj": ra, "nt_type": "unknown", "nt_consensus": "",
            "nt_agreement": "0/2", "nt_votes": "",
            "weight_FAFB": x["w"], "ratio_FAFB": ra, "adj_FAFB": ra,
            "nt_FAFB": "", "weight_MCNS": x["w"], "ratio_MCNS": ra,
            "adj_MCNS": ra, "nt_MCNS": "",
            "n_shared_paths": x["n"], "is_visual_first": False,
            "intra_clock": a in CLOCK and b in CLOCK,
            "banc_direct_support": False, "banc_direct_weight": None,
            "banc_direct_n_edges": None, "banc_direct_weight_max": None,
            "banc_direct_nt": None, "banc_direct_ratio": None,
            "banc_direct_adj": None,
        })
    edges = pd.DataFrame(rows)
    # The edge itself is shared if any contributing triple was shared; the
    # per-edge marker is a summary flag, not a path-level conservation.
    edge_shared = {}
    for r in per.itertuples(index=False):
        sh = shared_map.get((r.source, r.first_clock, r.dn_family), False)
        for e in ((r.source, r.first_clock), (r.first_clock, r.dn_family)):
            edge_shared[e] = edge_shared.get(e, False) or sh
    edges["class"] = ["shared" if edge_shared.get((r.source, r.target), False)
                      else "volume" for r in edges.itertuples(index=False)]
    edges["edge_group"] = ["F+M shared" if c == "shared" else "Volume-only"
                           for c in edges["class"]]
    edges["line_style"] = ["solid" if c == "shared" else "dashed"
                           for c in edges["class"]]
    edges = m86.add_adj_alpha(edges)
    colors = m86.clock_color_map()
    dn_labels = set(per.dn_family)
    nodes = []
    for n in sorted(set(edges.source) | set(edges.target)):
        if n in PHOTO:
            role, color = "source", SOURCE_COLOR
        elif n in dn_labels:
            role, color = "target", TARGET_COLOR
        elif n in CLOCK:
            role, color = "relay", colors.get(n, m86.RELAY_COLOR)
        else:
            role, color = "relay", m86.RELAY_COLOR
        inc = edges[(edges.source == n) | (edges.target == n)]
        nodes.append({"node": n, "role": role, "color": color,
                      "figure": True, "label": n, "name_FAFB": n,
                      "name_MCNS": n, "name_BANC": n, "dataset_info": "",
                      "n_edges": len(inc), "supported_edges": 0,
                      "absent_edges": len(inc)})
    nodes = pd.DataFrame(nodes)
    if out_html is None:
        out_html = (SFIGS
                    / "photo-to-descending_1pct_clock-including_bridge-summary.html")
    m86.set_alpha_rules(THRESHOLD)
    m86.render_network(
        edges, nodes, {},
        {"all3": set(), "shared_fig": {"FAFB+MCNS": set()},
         "shared_all": {"FAFB+MCNS": set()}, "selected_all": set(),
         "selected_fig": set()},
        out_html, "support", base_filename=out_html.stem,
        note_override=(
            "Collapsed bridge summary of clock-including photo-to-descending "
            "paths: source → first interior clock → DN family. Edge weight is "
            "the composed path count from the stored photo→clock (3 %) and "
            "clock→DN (1 %) legs; solid = a triple present in FAFB+MCNS, "
            "dashed = one volume only. This is a summary graph, not a "
            "continuous bodyId path topology; the per-volume continuous "
            "tables are in the same folder." + note_extra),
        metric_label="Composed paths (stored legs)",
        unknown_nt_label="n/a (summary graph)",
        network_layout=layout, layout_randomize=False,
        group_colors={"F+M shared": "#6B7280",
                      "Volume-only": "#9CA3AF"},
        out_dir=out_html.parent)
    edges.to_csv(STABLES / "clock_bridge_edges.csv", index=False)
    nodes.to_csv(STABLES / "clock_bridge_nodes.csv", index=False)
    html = out_html.read_text(encoding="utf-8")
    fit = ("<script>/*bridgeFit*/setTimeout(function(){"
           "if(typeof cy!=='undefined'){cy.fit(cy.elements(),40);"
           "cy.center(cy.elements());}},1500);</script>")
    if "</body>" in html and "/*bridgeFit*/" not in html:
        out_html.write_text(html.replace("</body>", fit + "</body>"),
                            encoding="utf-8")
    log(f"bridge summary page: {len(edges)} edges / {len(nodes)} nodes")
    return out_html


def render_bridge_page(frames, by_path=None, mapper=None):
    per, cnt = bridge_census(frames)
    return render_bridge_from_census(per, cnt)


def write_pages(shared, frames):
    by_path = {lab: load_prod(lab).drop_duplicates("path").set_index("path")
               for lab in LABELS}
    raw = by_path
    snap = m89.get_mapper_snapshot()
    if not snap.loaded:
        cs32.fail(f"type mapper unavailable: {snap.metadata()}")
    mapper = snap.mapper
    m86.apply_nt_palette()
    m86.CLOCK = set(CLOCK)
    m86.clock_color_map = lambda: cs32.normalized_clock_colors()
    m89.CLOCK = set(CLOCK)
    if shared.empty:
        log("no exact FAFB+MCNS shared path; rendering the bridge summary")
        return
    direct = direct_support(shared)
    dn_labels = set(shared.dn_family)
    # 1 % base: full shared page + clock-including summary
    full = shared.path.tolist()
    e, n = render_view(
        shared, full, by_path, raw, direct, mapper,
        FIGS / "photo-to-descending_1pct_shared.html",
        f"1 % shared photo-to-descending network: {len(full):,} FAFB+MCNS "
        "paths (clock-including and clock-free). Solid = BANC direct edge "
        "support at >=3 synapses; dashed = no BANC direct support. "
        "Interior clock nodes use the 32-type palette; DN families are red.",
        dn_labels, THRESHOLD)
    e.to_csv(TABLES / "165_shared_edges.csv", index=False)
    n.to_csv(TABLES / "165_shared_nodes.csv", index=False)
    ci = shared[shared.clock_including]
    sel = ci.path.tolist()
    if sel:
        e2, n2 = render_view(
            shared, sel, by_path, raw, direct, mapper,
            SFIGS / "photo-to-descending_1pct_clock-including_shared.html",
            f"Clock-including photo-to-descending summary at 1 %: {len(sel):,} "
            f"of {len(shared):,} shared FAFB+MCNS paths carry at least one "
            "of the 32 clock labels in an interior position. This is the "
            "standalone summary; the full page keeps the clock-free "
            "complement. Solid = BANC direct support; dashed = absent.",
            dn_labels, THRESHOLD)
        e2.to_csv(STABLES / "clock_including_edges.csv", index=False)
        n2.to_csv(STABLES / "clock_including_nodes.csv", index=False)
    else:
        log("no clock-including exact shared path; bridge page only")
    # 3 % / 5 % views: filter the stored 1 % shared paths, no rerun.
    for tag, cut in VIEWS:
        fdir = FIGS / "thresholds" / tag
        sdir = SFIGS
        view = shared[shared.shared_min_ratio_adj > cut]
        view_ci = view[view.clock_including]
        if view.empty:
            log(f"{tag}: no shared path above {cut:.0%}; page skipped")
            continue
        ev, nv = render_view(
            shared, view.path.tolist(), by_path, raw, direct, mapper,
            fdir / f"photo-to-descending_{tag}_shared.html",
            f"{tag} view of the shared photo-to-descending network: "
            f"{len(view):,} paths above {cut:.0%}, filtered from the stored "
            "1 % paths; no pathfinding rerun.",
            dn_labels, cut)
        td = TABLES / "thresholds" / tag
        ev.to_csv(td / "165_shared_edges.csv", index=False)
        nv.to_csv(td / "165_shared_nodes.csv", index=False)
        if not view_ci.empty:
            ec, nc = render_view(
                shared, view_ci.path.tolist(), by_path, raw, direct, mapper,
                sdir / f"photo-to-descending_{tag}_clock-including_shared.html",
                f"{tag} view of the clock-including summary: "
                f"{len(view_ci):,} shared paths above {cut:.0%}, filtered "
                "from the stored 1 % paths.",
                dn_labels, cut)
            ec.to_csv(STABLES / f"clock_including_edges_{tag}.csv", index=False)
            nc.to_csv(STABLES / f"clock_including_nodes_{tag}.csv", index=False)
        else:
            log(f"{tag}: no clock-including shared path above {cut:.0%}")
    # Direct support table
    rows = []
    for name, table in (("canonical", direct[0]), ("visual", direct[1])):
        for (a, b), r in table.items():
            rows.append({"table": name, "source": a, "target": b,
                         **{k: r.get(k) for k in (
                             "banc_direct_weight", "banc_direct_n_edges",
                             "banc_direct_weight_max", "banc_direct_nt",
                             "banc_direct_ratio", "banc_direct_adj")}})
    pd.DataFrame(rows).to_csv(TABLES / "165_direct_edges.csv", index=False)
    log(f"pages: full {len(full):,} paths; summary {len(sel):,}; "
        f"5 % {len(ci5):,}; edges {len(e2):,}; nodes {len(n2):,}")


def write_summary_readme(shared):
    ci = shared[shared.clock_including]
    pct = 100 * len(ci) / len(shared) if len(shared) else 0.0
    lines = [
        "# Clock-including photo-to-descending summary",
        "",
        "The lane base is the **1 %** module-descending threshold; 3 % and",
        "5 % are filtered views of the stored 1 % paths.",
        "",
        f"- Exact FAFB+MCNS shared full paths: **{len(shared):,}**",
        f"  ({len(ci):,} clock-including, {pct:.1f} %).",
        "- The exact full-path shared set can be empty: the photo prefix and",
        "  the non-clock relays may differ between volumes even when the",
        "  clock bridge does not. In that case the cross-volume unit is the",
        "  **bridge triple** `(source, first clock, DN family)`:",
        "  [`clock_bridge_shared.csv`](tables/clock_bridge_shared.csv).",
        "- Continuous path evidence for each volume is in",
        "  `clock_including_paths_<ds>.csv` (source × clock sequence × DN",
        "  family, with per-path ratios).",
        "",
        "## Definition",
        "",
        "- `clock_including` = a path token `p1 … p(n-1)` is one of the",
        "  32 canonical clock labels; the source is a photo label and the",
        "  target is a DN family.",
        "- `clock_sequence` is the ordered interior clock tokens; a path may",
        "  cross several clock types.",
        "- The clock-free complement is in",
        "  [`clock_free_complement.csv`](tables/clock_free_complement.csv);",
        "  it is context, not the claim.",
        "",
        "## Files",
        "",
        "- [`clock_including_paths_<ds>.csv`](tables/) — per-volume",
        "  continuous clock-including paths, 1 % base.",
        "- [`clock_bridge_counts.csv`](tables/clock_bridge_counts.csv) —",
        "  per-volume `(source, first clock, DN family)` counts.",
        "- [`clock_bridge_shared.csv`](tables/clock_bridge_shared.csv) —",
        "  the same triples with FAFB/MCNS/BANC counts and `shared_fm`.",
        "- [`clock_usage_<ds>.csv`](tables/) and",
        "  [`dn_family_summary_<ds>.csv`](tables/) — per-volume clock/DN",
        "  summaries.",
        "- [`thresholds.csv`](tables/thresholds.csv) — per-family 1/3/5 %",
        "  counts.",
        "- [`photo-to-descending_1pct_clock-including_shared.html`](figures/photo-to-descending_1pct_clock-including_shared.html)",
        "  when the exact shared set is non-empty; the bridge summary page",
        "  is `photo-to-descending_1pct_clock-including_bridge-summary.html`.",
        "",
        "## Rule",
        "",
        "The path set is the direct photo-to-descending typed search at the",
        "exact 1 % realized gate; 3 %/5 % are filters, not new pathfinding.",
        "BANC support on path pages is direct edge finding at >=3 synapses.",
        "The bridge summary page is a collapsed graph, not a continuous",
        "bodyId path topology; its note says so.",
        "",
    ]
    (SUMMARY / "README.md").write_text("\n".join(lines))


def main():
    for d in (TABLES, FIGS, SRC, STABLES, SFIGS):
        d.mkdir(parents=True, exist_ok=True)
    for tag, _cut in VIEWS:
        (TABLES / "thresholds" / tag).mkdir(parents=True, exist_ok=True)
        (FIGS / "thresholds" / tag).mkdir(parents=True, exist_ok=True)
    log(f"views — {datetime.now():%Y-%m-%d %H:%M:%S}")
    frames = {lab: load_prod(lab) for lab in LABELS}
    shared = write_tables(frames)
    write_summary_readme(shared)
    write_pages(shared, frames)
    render_bridge_page(frames, None, None)
    log("DONE")


if __name__ == "__main__":
    main()
