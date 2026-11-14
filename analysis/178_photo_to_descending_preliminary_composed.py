#!/usr/bin/env python
"""178 — preliminary photo -> clock -> DN network composed from stored legs.

The direct photo -> descending type-level production is still running.  This
script gives the preliminary network the same session can use now by composing
the two already-validated type-level legs:

    photo -> clock        photo-to-clock 3 % shared paths (1,854)
    clock -> DN exact     clock-to-DN 1 % shared paths (56,621)

A composition is only made at a clock type that is both the photo leg's target
and the clock leg's source (13 junctions).  Non-clock relays are collapsed;
every clock hop and every exact DN type is kept.  The page is therefore a
clock-backbone network, not a continuous bodyId path topology.

Outputs
    data/clock-paths-32types/photo-to-descending/preliminary_composed/
      figures/photo-to-descending_preliminary_composed_overview.html
      figures/photo-to-descending_preliminary_composed_<family>.html
      tables/preliminary_summary.csv
      tables/preliminary_edges_<family>.csv
      tables/preliminary_nodes_<family>.csv
      tables/preliminary_edges_overview.csv
      tables/preliminary_nodes_overview.csv
      tables/preliminary_composed_backbones_<family>.csv
      tables/preliminary_photo_leg_paths.csv
      README.md

Thresholds
    photo leg 3 % adjusted ratio (the only photo-to-clock shared production),
    clock leg 1 % adjusted ratio.  The composed effective gate is 1 %.

BANC support
    Solid = a BANC direct type edge between the two displayed nodes at >=3
    synapses, read from the stored BANC connection tables of the two legs;
    dashed = no BANC direct edge.  No BANC path run is made here.
"""
from __future__ import annotations

import importlib.util
import json
import math
import sys
from collections import Counter, defaultdict, deque
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_paths_32types_support as cs32  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
sys.modules["_clock_network_support"] = cs32


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).with_name(filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


m86 = _load("m86", "86_merged_conserved_network.py")
m89 = _load("m89", "89_type_pruned_paths.py")
m166 = _load("m166", "166_photo_to_descending_views.py")

LANE = cs32.CLOCK_PATHS / "photo-to-descending" / "preliminary_composed"
TABLES = LANE / "tables"
FIGS = LANE / "figures"
CLOCK = set(cs32.CLOCK_TYPES)
PHOTO = {"R7", "R8", "R1-6", "HBeyelet"}
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
         "BANC": "banc_v888"}
FAMILIES = ["descending_DNc", "descending_DNd", "descending_DNg",
            "descending_DNge", "descending_DNp", "descending_DNpe",
            "descending_DN_other"]
PHOTO_SHARED = (cs32.CLOCK_PATHS / "photo-to-clock" / "3pct" / "tables"
                / "115_shared_paths.csv")
CLOCK_SHARED = (cs32.CLOCK_PATHS / "modules" / "1pct_sparse" / "tables"
                / "output")
PHOTO_CONN = cs32.PROCESSED_RUNS / "photo3pct" / "production"
CLOCK_CONN = (cs32.PROCESSED_RUNS
              / "clock_net_module_type_paths_1pct_sparse_output_desc_v1"
              / "production" / "output_desc")
PHOTO_THRESHOLD = 0.03
CLOCK_THRESHOLD = 0.01


def log(*a):
    print("[178]", *a, flush=True)


def _bb(path):
    toks = str(path).split("->")
    out = [toks[0]]
    out += [t for t in toks[1:-1] if t in CLOCK]
    out.append(toks[-1])
    return out, toks


def _positions(toks, bb):
    pos = []
    j = 0
    for i, t in enumerate(toks):
        if j < len(bb) and t == bb[j]:
            pos.append(i)
            j += 1
    if j != len(bb):
        cs32.fail(f"backbone not found in path: {toks} vs {bb}")
    return pos


def _conn(dataset, root, safe, leg):
    p = Path(root) / safe / "route_connection_type.csv"
    d = pd.read_csv(p, usecols=[
        "type_pre", "type_post", "weight", "nt_type", "connection_ratio",
        "connection_ratio_adj", "pair_count"], dtype={"type_pre": str,
                                                      "type_post": str})
    d["dataset"] = dataset
    d["_leg"] = leg
    return d


def load_connections():
    frames = []
    for lab, safe in SAFES.items():
        frames.append(_conn(lab, PHOTO_CONN, safe, 0))
        frames.append(_conn(lab, CLOCK_CONN, safe, 1))
    d = pd.concat(frames, ignore_index=True)
    # Prefer the clock-leg row for a pair present in both legs: its floor and
    # NT are the ones used by the clock-to-DN evidence.
    d = d.sort_values("_leg").drop_duplicates(
        ["dataset", "type_pre", "type_post"], keep="last")
    nt_map = cs32.live_nt_map()
    d["nt_type"] = [m89.normalise_nt(x, nt_map) for x in d.nt_type]
    out = {}
    for lab, g in d.groupby("dataset"):
        out[lab] = g.set_index(["type_pre", "type_post"])
    return out


def load_shared_photo():
    d = pd.read_csv(PHOTO_SHARED)
    d = d[d.support_volumes.fillna("").str.contains("FAFB")
          & d.support_volumes.fillna("").str.contains("MCNS")].copy()
    d = d[d.target.isin(CLOCK)].copy()
    d["bb"] = d.path.map(lambda p: _bb(p)[0])
    d["toks"] = d.path.map(lambda p: _bb(p)[1])
    d["n_photo_hops"] = d.path.map(lambda p: len(str(p).split("->")) - 1)
    d["f_adj"] = pd.to_numeric(d.FAFB_min_ratio_adj, errors="coerce")
    d["m_adj"] = pd.to_numeric(d.MCNS_min_ratio_adj, errors="coerce")
    d["f_w"] = pd.to_numeric(d.FAFB_min_weight, errors="coerce")
    d["m_w"] = pd.to_numeric(d.MCNS_min_weight, errors="coerce")
    d = d.dropna(subset=["f_adj", "m_adj"])
    log(f"shared photo paths {len(d):,}; junctions "
        f"{d.target.nunique()}")
    return d


def load_shared_clock():
    frames = []
    for family in FAMILIES:
        p = CLOCK_SHARED / family / "full_paths.csv"
        if not p.is_file():
            cs32.fail(f"missing shared clock-to-DN table: {p}")
        frames.append(pd.read_csv(p))
    d = pd.concat(frames, ignore_index=True)
    d = d[d.support_volumes.fillna("").str.contains("FAFB")
          & d.support_volumes.fillna("").str.contains("MCNS")].copy()
    d = d[d.source.isin(CLOCK)].copy()
    d["bb"] = d.path.map(lambda p: _bb(p)[0])
    d["toks"] = d.path.map(lambda p: _bb(p)[1])
    d["n_clock_hops"] = d.path.map(lambda p: len(str(p).split("->")) - 1)
    d["f_adj"] = pd.to_numeric(d.min_ratio_adj_FAFB, errors="coerce")
    d["m_adj"] = pd.to_numeric(d.min_ratio_adj_MCNS, errors="coerce")
    d["f_w"] = pd.to_numeric(d.min_weight_FAFB, errors="coerce")
    d["m_w"] = pd.to_numeric(d.min_weight_MCNS, errors="coerce")
    d = d.dropna(subset=["f_adj", "m_adj"])
    d = d[d.f_adj > CLOCK_THRESHOLD].copy()
    log(f"shared clock paths {len(d):,}; sources {d.source.nunique()}; "
        f"DN types {d.target.nunique()}")
    return d


def _new_edge():
    return {
        "composed": 0.0, "photo_paths": 0, "clock_paths": 0,
        "f_adj": 0.0, "m_adj": 0.0, "f_w": 0.0, "m_w": 0.0,
        "direct": 0.0, "hop_min": 10 ** 9, "hop_max": 0,
        "inter_edges": 0.0, "inter_samples": Counter(),
        "last_pairs": Counter(),
    }


def _add(acc, toks, bb, contrib, row, leg):
    prefix = bb if bb[-1] == toks[-1] else bb[:-1]
    pos = _positions(toks, prefix)
    if len(pos) < len(bb):
        pos.append(len(toks) - 1)
    for k in range(len(bb) - 1):
        a, b = bb[k], bb[k + 1]
        x = acc[(a, b)]
        x["composed"] += contrib
        if leg == "photo":
            x["photo_paths"] += 1
        else:
            x["clock_paths"] += 1
        x["f_adj"] += contrib * float(row.f_adj)
        x["m_adj"] += contrib * float(row.m_adj)
        x["f_w"] += contrib * float(row.f_w)
        x["m_w"] += contrib * float(row.m_w)
        hops = pos[k + 1] - pos[k]
        if hops == 1:
            x["direct"] += contrib
        x["hop_min"] = min(x["hop_min"], hops)
        x["hop_max"] = max(x["hop_max"], hops)
        inter = toks[pos[k] + 1:pos[k + 1]]
        if inter:
            x["inter_edges"] += contrib * len(inter)
            x["inter_samples"].update(inter)
        x["last_pairs"][(toks[pos[k + 1] - 1], toks[pos[k + 1]])] += contrib


def _edge_frame(acc, conn, family, dn_labels):
    rows = []
    for (a, b), x in sorted(acc.items()):
        n = x["composed"]
        if n <= 0:
            continue
        f_adj = x["f_adj"] / n
        m_adj = x["m_adj"] / n
        f_w = x["f_w"] / n
        m_w = x["m_w"] / n
        direct_share = x["direct"] / n if n else 0.0
        last_pair = (x["last_pairs"].most_common(1)[0][0]
                     if x["last_pairs"] else (a, b))
        votes = {}
        for lab in ("FAFB", "MCNS"):
            votes[lab] = (conn[lab].loc[last_pair].nt_type
                          if last_pair in conn[lab].index else None)
            r = (conn[lab].loc[last_pair]
                 if last_pair in conn[lab].index else None)
            if isinstance(r, pd.DataFrame):
                votes[lab] = r.iloc[0].nt_type
        known = [v for v in votes.values() if v]
        if len(known) == 2 and known[0] == known[1]:
            consensus = known[0]
        elif len(known) == 1:
            consensus = known[0]
        else:
            consensus = None
        banc_row = conn["BANC"].loc[(a, b)] if (a, b) in conn["BANC"].index else None
        if isinstance(banc_row, pd.DataFrame):
            banc_row = banc_row.iloc[0]
        banc_nt = banc_row.nt_type if banc_row is not None else None
        nt = consensus or banc_nt or "unknown"
        rows.append({
            "source": a, "target": b,
            "weight": (f_w + m_w) / 2,
            "ratio": (f_adj + m_adj) / 2,
            "ratio_adj": (f_adj + m_adj) / 2,
            "nt_type": nt,
            "nt_consensus": nt if nt != "unknown" else "",
            "nt_agreement": (f"{len(known)}/2" if consensus else "0/2"),
            "nt_votes": "; ".join(
                [f"FAFB {votes['FAFB'] or 'no call'} (last hop)",
                 f"MCNS {votes['MCNS'] or 'no call'} (last hop)",
                 f"BANC direct {banc_nt or 'no call'}"]),
            "last_hop_pair": f"{last_pair[0]}->{last_pair[1]}",
            "weight_FAFB": f_w, "ratio_FAFB": f_adj, "adj_FAFB": f_adj,
            "nt_FAFB": votes["FAFB"] or "",
            "weight_MCNS": m_w, "ratio_MCNS": m_adj, "adj_MCNS": m_adj,
            "nt_MCNS": votes["MCNS"] or "",
            "n_shared_paths": int(n),
            "n_photo_leg_paths": x["photo_paths"],
            "n_clock_leg_paths": x["clock_paths"],
            "direct_share": direct_share,
            "hop_min": int(x["hop_min"]),
            "hop_max": int(x["hop_max"]),
            "mean_intermediates": (x["inter_edges"] / n if n else 0.0),
            "relay_samples": ", ".join(
                rel for rel, _ in x["inter_samples"].most_common(5)),
            "is_visual_first": False,
            "intra_clock": a in CLOCK and b in CLOCK,
            "banc_direct_support": banc_row is not None,
            "banc_direct_weight": (float(banc_row.weight)
                                   if banc_row is not None else None),
            "banc_direct_n_edges": (int(banc_row.pair_count)
                                    if banc_row is not None else None),
            "banc_direct_weight_max": (float(banc_row.weight)
                                       if banc_row is not None else None),
            "banc_direct_nt": banc_nt,
            "banc_direct_ratio": (float(banc_row.connection_ratio)
                                  if banc_row is not None else None),
            "banc_direct_adj": (float(banc_row.connection_ratio_adj)
                                if banc_row is not None else None),
            "family": family or "ALL",
        })
    edges = pd.DataFrame(rows)
    edges["class"] = ["supported" if x else "absent"
                      for x in edges.banc_direct_support]
    edges["edge_group"] = ["BANC supported" if x else "Shared (BANC absent)"
                           for x in edges.banc_direct_support]
    edges["line_style"] = ["solid" if x else "dashed"
                           for x in edges.banc_direct_support]
    return m86.add_adj_alpha(edges)


def _nodes(edges, photo_paths, clock_paths, dn_labels):
    nodes = sorted(set(edges.source) | set(edges.target),
                   key=lambda n: (0 if n in PHOTO else
                                  1 if n in CLOCK else
                                  2 if n in dn_labels else 3, n))
    palette = cs32.normalized_clock_colors()
    rows = []
    for n in nodes:
        if n in PHOTO:
            role, color = "source", m166.SOURCE_COLOR
        elif n in dn_labels or str(n).startswith("descending_"):
            role, color = "target", m166.TARGET_COLOR
        elif n in CLOCK:
            role, color = "relay", palette.get(n, m86.RELAY_COLOR)
        else:
            role, color = "relay", m86.RELAY_COLOR
        inc = edges[(edges.source == n) | (edges.target == n)]
        supp = inc[inc.banc_direct_support]
        info = {
            "FAFB": (f"shared photo paths: {int(photo_paths.get(n, 0))}; "
                     f"shared clock paths: {int(clock_paths.get(n, 0))}; "
                     f"name: {n}"),
            "MCNS": (f"shared photo paths: {int(photo_paths.get(n, 0))}; "
                     f"shared clock paths: {int(clock_paths.get(n, 0))}; "
                     f"name: {n}"),
            "BANC": (f"direct type edges: {len(supp)} / "
                     f"{supp.banc_direct_weight.sum():g} wt"
                     if len(supp) else "absent"),
        }
        if role == "target" and "::" in str(n):
            label = str(n).split("::")[-1]
        elif role == "target" and str(n).startswith("descending_"):
            label = str(n)[len("descending_"):]
        else:
            label = n
        rows.append({
            "node": n, "role": role, "color": color, "figure": True,
            "label": label, "name_FAFB": n, "name_MCNS": n, "name_BANC": n,
            "dataset_info": json.dumps(info, sort_keys=True),
            "n_edges": len(inc),
            "supported_edges": int(inc.banc_direct_support.sum()),
            "absent_edges": int((~inc.banc_direct_support).sum()),
        })
    return pd.DataFrame(rows)


def _edge_labels(edges):
    out = {}
    for r in edges.itertuples(index=False):
        def leg(w, ra, ad, n):
            return (f"{int(n):,} composed / adj {float(ra):.4g} / "
                    f"min-wt {float(w):.4g}")
        b = r.banc_direct_weight
        if b is None or not pd.notna(b):
            banc = "absent"
        else:
            banc = (f"{float(b):g} wt / {float(r.banc_direct_ratio):.5g} ratio"
                    f" / {float(r.banc_direct_adj):.5g} adj"
                    f" / {int(r.banc_direct_n_edges)} edges")
        collapsed = (f"{100 * r.direct_share:.0f}% direct; "
                     f"{int(r.hop_min)}-{int(r.hop_max)} actual hops; "
                     f"mean relays {r.mean_intermediates:.1f}")
        if r.relay_samples:
            collapsed += f" ({r.relay_samples})"
        out[(r.source, r.target)] = {
            "FAFB": leg(r.weight_FAFB, r.ratio_FAFB, r.adj_FAFB,
                        r.n_shared_paths),
            "MCNS": leg(r.weight_MCNS, r.ratio_MCNS, r.adj_MCNS,
                        r.n_shared_paths),
            "BANC direct": banc,
            "NT": r.nt_votes,
            "NT edge": f"last hop {r.last_hop_pair}",
            "Composed shared": f"{int(r.n_shared_paths):,} paths",
            "Leg paths": (f"photo {r.n_photo_leg_paths} / clock "
                          f"{r.n_clock_leg_paths}"),
            "Collapsed": collapsed,
        }
    return out


def build(family, photo, clock, conn):
    if family is None:
        cg = clock.copy()
        cg["bb"] = cg.bb.map(lambda seq: seq[:-1] + [seq[-1].split("::")[0]])
        dn_labels = set(cg.bb.map(lambda seq: seq[-1]))
        group_key = "FAMILY"
        label = "overview"
    else:
        cg = clock[clock.module == family].copy()
        dn_labels = set(cg.target)
        group_key = family
        label = family
    sources = set(cg.source)
    pg = photo[photo.target.isin(sources)].copy()
    if pg.empty or cg.empty:
        return None, None, None
    pg["aset_before"] = pg.toks.map(lambda toks: frozenset(toks[:-1]))
    cg["aset_after"] = cg.toks.map(lambda toks: frozenset(toks[1:-1]))
    pcount = defaultdict(Counter)
    qcount = defaultdict(Counter)
    for r in pg.itertuples(index=False):
        pcount[r.target][r.aset_before] += 1
    for r in cg.itertuples(index=False):
        qcount[r.source][r.aset_after] += 1
    valid_p = {}
    valid_q = {}
    revisit_pairs = 0
    for j in sources:
        for pset, np_ in pcount[j].items():
            ok = sum(nq for qset, nq in qcount[j].items()
                     if pset.isdisjoint(qset))
            valid_q[(j, pset)] = ok
            revisit_pairs += np_ * (sum(qcount[j].values()) - ok)
        for qset, nq in qcount[j].items():
            valid_p[(j, qset)] = sum(
                np_ for pset, np_ in pcount[j].items()
                if qset.isdisjoint(pset))
    acc = defaultdict(_new_edge)
    photo_nodes = Counter()
    clock_nodes = Counter()
    used_photo = used_clock = 0
    for r in pg.itertuples(index=False):
        contrib = valid_q.get((r.target, r.aset_before), 0)
        if not contrib:
            continue
        used_photo += 1
        _add(acc, r.toks, r.bb, contrib, r, "photo")
        photo_nodes.update(set(r.toks))
    for r in cg.itertuples(index=False):
        contrib = valid_p.get((r.source, r.aset_after), 0)
        if not contrib:
            continue
        used_clock += 1
        _add(acc, r.toks, r.bb, contrib, r, "clock")
        clock_nodes.update(set(r.toks))
    edges = _edge_frame(acc, conn, group_key, dn_labels)
    nodes = _nodes(edges, photo_nodes, clock_nodes, dn_labels)
    composed = int(sum(
        np_ * sum(nq for qset, nq in qcount[j].items()
                  if pset.isdisjoint(qset))
        for j in sources for pset, np_ in pcount[j].items()))
    summary = {
        "view": label,
        "junctions": len(sources),
        "shared_photo_paths": len(pg),
        "shared_clock_paths": len(cg),
        "photo_paths_used": used_photo,
        "clock_paths_used": used_clock,
        "composed_paths": composed,
        "revisit_skipped_pairs": revisit_pairs,
        "edges": len(edges),
        "nodes": len(nodes),
        "supported_edges": int(edges.banc_direct_support.sum()),
        "supported_share": (float(edges.banc_direct_support.mean())
                            if len(edges) else 0.0),
        "dn_targets": len(dn_labels),
    }
    return edges, nodes, summary


def backbones(family, photo, clock):
    cg = clock[clock.module == family].copy()
    sources = set(cg.source)
    pg = photo[photo.target.isin(sources)].copy()
    n_photo = pg.groupby("target").size().to_dict()
    n_clock = cg.groupby("source").size().to_dict()
    rows = []
    for j in sorted(sources):
        pp = pg[pg.target == j]
        cc = cg[cg.source == j]
        if pp.empty or cc.empty:
            continue
        pgroups = pp.groupby(["key", "aset_before"], dropna=False)
        cgroups = cc.groupby(["key", "aset_after"], dropna=False)
        for (pk, pset), pgrp in pgroups:
            for (ck, qset), cgrp in cgroups:
                if not pset.isdisjoint(qset):
                    continue
                c_row = cgrp.iloc[0]
                rows.append({
                    "junction": j, "family": family,
                    "photo_backbone": pk, "clock_backbone": ck,
                    "composed_backbone": (pk + "->" + str(ck).split("->", 1)[1]
                                          if "->" in str(ck) else pk),
                    "n_photo_paths": len(pgrp),
                    "n_clock_paths": len(cgrp),
                    "n_composed": len(pgrp) * len(cgrp),
                    "min_adj_FAFB": min(float(pgrp.f_adj.min()),
                                        float(cgrp.f_adj.min())),
                    "min_adj_MCNS": min(float(pgrp.m_adj.min()),
                                        float(cgrp.m_adj.min())),
                    "min_weight_FAFB": min(float(pgrp.f_w.min()),
                                           float(cgrp.f_w.min())),
                    "min_weight_MCNS": min(float(pgrp.m_w.min()),
                                           float(cgrp.m_w.min())),
                    "photo_hops": int(pgrp.n_photo_hops.min()),
                    "clock_hops": int(cgrp.n_clock_hops.min()),
                    "dn_target": c_row.target,
                })
    out = pd.DataFrame(rows)
    if not out.empty:
        out = (out.groupby(
            ["junction", "family", "photo_backbone", "clock_backbone",
             "composed_backbone", "dn_target"], as_index=False)
            .agg(n_photo_paths=("n_photo_paths", "sum"),
                 n_clock_paths=("n_clock_paths", "sum"),
                 n_composed=("n_composed", "sum"),
                 min_adj_FAFB=("min_adj_FAFB", "min"),
                 min_adj_MCNS=("min_adj_MCNS", "min"),
                 min_weight_FAFB=("min_weight_FAFB", "min"),
                 min_weight_MCNS=("min_weight_MCNS", "min"),
                 photo_hops=("photo_hops", "min"),
                 clock_hops=("clock_hops", "min"))
            .sort_values(["junction", "n_composed"],
                         ascending=[True, False]).reset_index(drop=True))
    return out


def layered_positions(edges):
    """Three-band preset: photo | clock (BFS layers) | DN block.

    Dagre on a type graph with long clock chains produces one diagonal fan,
    which the page's 0.35x open-fit cannot frame.  The article view is a
    three-band graph, so place it explicitly: photo sources in column 0,
    clock types in their shortest-hop columns, exact DN types in a compact
    block on the right.
    """
    photo = sorted({n for n in set(edges.source) | set(edges.target)
                    if n in PHOTO})
    clock = sorted({n for n in set(edges.source) | set(edges.target)
                    if n in CLOCK and n not in PHOTO})
    dn = sorted({n for n in set(edges.source) | set(edges.target)
                 if n not in PHOTO and n not in CLOCK})
    adj = defaultdict(set)
    pred = defaultdict(set)
    for a, b in zip(edges.source, edges.target):
        adj[a].add(b)
        pred[b].add(a)
    dist = {p: 0 for p in photo}
    q = deque(photo)
    while q:
        u = q.popleft()
        if u in dn:
            continue
        for v in adj[u]:
            if v in dn or v in dist:
                continue
            dist[v] = dist[u] + 1
            q.append(v)
    layers = {n: 0 for n in photo}
    for n in clock:
        layers[n] = dist.get(n, 1)
    k = max([layers[n] for n in clock] or [1])
    for n in dn:
        layers[n] = k + 1
    order = {}
    order[0] = photo
    for level in range(1, k + 1):
        group = [n for n in clock if layers[n] == level]
        group.sort(key=lambda n: (
            sum(order[l].index(p) for p in pred[n]
                for l in range(1, level) if p in order[l])
            / max(1, sum(1 for p in pred[n]
                         for l in range(1, level) if p in order[l])), n))
        order[level] = group
    dn_sorted = sorted(dn, key=lambda n: (
        sum(order[l].index(p) for p in pred[n]
            for l in range(1, k + 1) if p in order[l])
        / max(1, sum(1 for p in pred[n]
                     for l in range(1, k + 1) if p in order[l])), n))
    pos = {}
    for level, group in order.items():
        step = 120 if level == 0 else 90
        for i, n in enumerate(group):
            pos[n] = {"x": level * 340,
                      "y": (i - (len(group) - 1) / 2) * step}
    rows = 18
    ncols = max(1, math.ceil(len(dn_sorted) / rows))
    for i, n in enumerate(dn_sorted):
        col, row = divmod(i, rows)
        height = min(rows, len(dn_sorted) - col * rows)
        pos[n] = {"x": (k + 1 + col) * 340,
                  "y": (row - (height - 1) / 2) * 90}
    return pos


def inject_layout(out_html, edges):
    pos = layered_positions(edges)
    payload = json.dumps(pos, separators=(",", ":"))
    snippet = (
        "<script>(function(){var POS=" + payload + ";"
        "function apply(){if(typeof cy==='undefined')return;"
        "try{if(typeof labelsVisible!=='undefined'&&!labelsVisible&&"
        "typeof toggleLabels==='function')toggleLabels();}catch(e){}"
        "cy.batch(function(){cy.nodes().forEach(function(n){"
        "var p=POS[n.id()];if(p){n.position(p);}});});"
        "cy.fit(null,180);}"
        "function later(t){setTimeout(function(){apply();"
        "if(t>1)later(t-1);},1800);}"
        "later(2);})();</script>")
    html = out_html.read_text(encoding="utf-8")
    if "</body>" in html:
        out_html.write_text(html.replace("</body>", snippet + "</body>"),
                            encoding="utf-8")


def render_view(edges, nodes, summary, out_html, family):
    if edges is None or edges.empty:
        return
    labels = _edge_labels(edges)
    m86.apply_nt_palette()
    m86.CLOCK = set(CLOCK)
    m86.clock_color_map = lambda: cs32.normalized_clock_colors()
    m86.set_alpha_rules(CLOCK_THRESHOLD)
    exact_note = (
        "every clock hop and every exact DN type of this family is kept"
        if family != "overview" else
        "the exact DN types are collapsed to the seven families on this "
        "overview; the per-family pages keep the exact types")
    note = (
        "Preliminary type-level composition of the stored shared legs: "
        f"photo→clock 3 % ({summary['photo_paths_used']:,} of "
        f"{summary['shared_photo_total']:,} shared paths usable at the "
        "junctions) × "
        f"clock→DN 1 % ({summary['clock_paths_used']:,} of "
        f"{summary['shared_clock_total']:,} shared paths in this view) at "
        f"{summary['junctions']} shared junction clocks; "
        f"{summary['composed_paths']:,} type-simple composed paths "
        f"({summary['revisit_skipped_pairs']:,} pairs dropped where a type "
        "would be revisited across the junction; only the 13 clock types "
        "with shared clock→DN paths can be junctions, so the other 19 do "
        "not extend to a DN here). Non-clock relays are "
        f"collapsed, but {exact_note}; edge hover gives the leg path minima, "
        "actual hop range and relay samples. Edge width = mean leg-min "
        "synapses; the hover gives the composed shared-path count. Solid = "
        "BANC direct type edge "
        "between the displayed pair in that leg's stored BANC connection "
        "table (≥3-synapse floor; photo leg 3 %, clock leg 1 %); dashed = "
        "absent. This is not a continuous bodyId path; the "
        "direct type-level production is the continuous check.")
    m86.render_network(
        edges, nodes, labels,
        {"all3": set(), "shared_fig": {"FAFB+MCNS": set()},
         "shared_all": {"FAFB+MCNS": set()}, "selected_all": set(),
         "selected_fig": set()},
        out_html, "support", base_filename=out_html.stem,
        note_override=note,
        metric_label="Leg-min synapses (log edge width)",
        unknown_nt_label="No NT consensus",
        network_layout="dagre", layout_randomize=False,
        group_colors={"BANC supported": "#374151",
                      "Shared (BANC absent)": "#9CA3AF"},
        out_dir=FIGS)
    inject_layout(out_html, edges)


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    conn = load_connections()
    photo = load_shared_photo()
    clock = load_shared_clock()
    photo["aset_before"] = photo.toks.map(lambda toks: frozenset(toks[:-1]))
    clock["aset_after"] = clock.toks.map(lambda toks: frozenset(toks[1:-1]))
    for d in (photo, clock):
        d["key"] = d.bb.map(lambda seq: "->".join(seq))
    drop = ["bb", "toks", "aset_before", "aset_after"]
    (photo.drop(columns=[c for c in drop if c in photo.columns])
     .to_csv(TABLES / "preliminary_photo_leg_paths.csv", index=False))
    summaries = []
    for family in FAMILIES:
        edges, nodes, summary = build(family, photo, clock, conn)
        if edges is None:
            log(f"{family}: no composable shared clock path; skipped")
            continue
        summary["shared_photo_total"] = len(photo)
        summary["shared_clock_total"] = len(clock)
        out_html = FIGS / f"photo-to-descending_preliminary_composed_{family}.html"
        render_view(edges, nodes, summary, out_html, family)
        edges.to_csv(TABLES / f"preliminary_edges_{family}.csv", index=False)
        nodes.to_csv(TABLES / f"preliminary_nodes_{family}.csv", index=False)
        bb = backbones(family, photo, clock)
        bb.to_csv(TABLES / f"preliminary_composed_backbones_{family}.csv",
                  index=False)
        summary["unique_composed_backbones"] = len(bb)
        summary["page"] = str(out_html.relative_to(LANE))
        summaries.append(summary)
        log(f"{family}: junction paths photo {summary['shared_photo_paths']} / "
            f"clock {summary['shared_clock_paths']}; composed "
            f"{summary['composed_paths']:,}; edges {summary['edges']} / "
            f"nodes {summary['nodes']}; supported "
            f"{summary['supported_edges']} -> {out_html.name}")
    edges, nodes, summary = build(None, photo, clock, conn)
    if edges is not None and not edges.empty:
        summary["shared_photo_total"] = len(photo)
        summary["shared_clock_total"] = len(clock)
        out_html = FIGS / "photo-to-descending_preliminary_composed_overview.html"
        render_view(edges, nodes, summary, out_html, "overview")
        edges.to_csv(TABLES / "preliminary_edges_overview.csv", index=False)
        nodes.to_csv(TABLES / "preliminary_nodes_overview.csv", index=False)
        summary["unique_composed_backbones"] = None
        summary["page"] = str(out_html.relative_to(LANE))
        summaries.append(summary)
        log(f"overview: edges {summary['edges']} / nodes {summary['nodes']}; "
            f"supported {summary['supported_edges']} -> {out_html.name}")
    s = pd.DataFrame(summaries)
    s.to_csv(TABLES / "preliminary_summary.csv", index=False)
    record = (Path(__file__).resolve().parents[1] / "records"
              / "2026-11-02_photo-to-descending-preliminary-composed")
    record.mkdir(parents=True, exist_ok=True)
    be.write_provenance(record)
    log(f"summary -> {TABLES / 'preliminary_summary.csv'}")


if __name__ == "__main__":
    main()
