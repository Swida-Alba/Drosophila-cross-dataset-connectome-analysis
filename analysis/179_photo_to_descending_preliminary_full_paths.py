#!/usr/bin/env python
"""179 — hybrid top-3 full-path photo -> clock -> DN network.

This is the intermediate-node version of `178`.  Instead of collapsing
non-clock relays, every type on every selected path is drawn.

Selection is **hybrid top-3 per leg pair**:

    photo -> clock       top-3 per (photo source, clock target), 3 % shared
    clock -> DN          DNc / DNd: top-3 per (clock, exact DN type) at 1 %
                         other five: top-3 per (clock, exact DN type) at 3 %

"Top-3" is deterministic: within a pair sort by `min_ratio_adj` descending,
then the leg's minimum weight descending, then the path string.  The photo
leg has only a 3 % shared production; all its shared paths are >3 %.

Composition is type-simple: no type may be revisited across the junction.
The resulting graph is a type-level union, not a continuous bodyId topology.

Outputs
    data/clock-paths-32types/photo-to-descending/preliminary_composed/
      figures/photo-to-descending_preliminary_full-paths_hybrid_all.html
      figures/photo-to-descending_preliminary_full-paths_<family>.html
      tables/full_hybrid_edges_{all,<family>}.csv
      tables/full_hybrid_nodes_{all,<family>}.csv
      tables/full_hybrid_summary.csv
      README.md (updated by hand)

BANC support is the direct type edge in that leg's stored BANC connection
table (photo leg 3 %, clock leg 1 %, both >=3-synapse floor); no BANC path run.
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
m178 = _load("m178", "178_photo_to_descending_preliminary_composed.py")

LANE = m178.LANE
TABLES = m178.TABLES
FIGS = m178.FIGS
CLOCK = m178.CLOCK
PHOTO = m178.PHOTO
FAMILIES = m178.FAMILIES
THRESHOLDS = {
    "descending_DNc": 0.01,
    "descending_DNd": 0.01,
    "descending_DNg": 0.03,
    "descending_DNge": 0.03,
    "descending_DNp": 0.03,
    "descending_DNpe": 0.03,
    "descending_DN_other": 0.03,
}


def log(*a):
    print("[179]", *a, flush=True)


def top3(d, weight):
    d = d.sort_values(
        ["source", "target", "min_ratio_adj", weight, "path"],
        ascending=[True, True, False, False, True]).copy()
    d["top3_rank"] = d.groupby(["source", "target"]).cumcount() + 1
    return d[d.top3_rank <= 3].copy()


def prepare(photo, clock):
    for d in (photo, clock):
        d["key"] = d.bb.map(lambda seq: "->".join(seq))
    photo["aset_before"] = photo.toks.map(lambda toks: frozenset(toks[:-1]))
    clock["aset_after"] = clock.toks.map(lambda toks: frozenset(toks[1:-1]))
    pt = top3(photo, "mean_min_weight")
    return pt, clock


def valid_sets(pg, cg):
    pcount = defaultdict(Counter)
    qcount = defaultdict(Counter)
    for r in pg.itertuples(index=False):
        pcount[r.target][r.aset_before] += 1
    for r in cg.itertuples(index=False):
        qcount[r.source][r.aset_after] += 1
    valid_p = {}
    valid_q = {}
    composed = 0
    for j in set(cg.source):
        for pset, np_ in pcount[j].items():
            ok = sum(nq for qset, nq in qcount[j].items()
                     if pset.isdisjoint(qset))
            valid_q[(j, pset)] = ok
            composed += np_ * ok
        for qset, nq in qcount[j].items():
            valid_p[(j, qset)] = sum(
                np_ for pset, np_ in pcount[j].items()
                if qset.isdisjoint(pset))
    return valid_p, valid_q, composed


def _new_edge():
    return {"composed": 0, "photo": 0, "clock": 0,
            "f_adj": 0.0, "m_adj": 0.0, "f_w": 0.0, "m_w": 0.0,
            "photo_ids": set(), "clock_ids": set()}


def build(families, pt, clock):
    """Build one family (list of one) or the all-family union."""
    acc = defaultdict(_new_edge)
    photo_nodes = defaultdict(set)
    clock_nodes = defaultdict(set)
    used_photo = set()
    used_clock = set()
    rows = []
    for family in families:
        thr = THRESHOLDS[family]
        cg = top3(clock[(clock.module == family)
                        & (clock.min_ratio_adj > thr)].copy(), "min_weight")
        if cg.empty:
            log(f"{family}: no clock paths above {thr}")
            continue
        pg = pt[pt.target.isin(set(cg.source))].copy()
        if pg.empty:
            log(f"{family}: no usable photo paths")
            continue
        valid_p, valid_q, composed = valid_sets(pg, cg)
        n_photo = n_clock = 0
        for r in pg.itertuples(index=False):
            contrib = valid_q.get((r.target, r.aset_before), 0)
            if not contrib:
                continue
            n_photo += 1
            used_photo.add(r.path)
            for e in zip(r.toks, r.toks[1:]):
                x = acc[e]
                x["composed"] += contrib
                x["photo"] += 1
                x["f_adj"] += contrib * float(r.f_adj)
                x["m_adj"] += contrib * float(r.m_adj)
                x["f_w"] += contrib * float(r.f_w)
                x["m_w"] += contrib * float(r.m_w)
                x["photo_ids"].add(r.path)
            for n in set(r.toks):
                photo_nodes[n].add(r.path)
        for r in cg.itertuples(index=False):
            contrib = valid_p.get((r.source, r.aset_after), 0)
            if not contrib:
                continue
            n_clock += 1
            used_clock.add(r.path)
            for e in zip(r.toks, r.toks[1:]):
                x = acc[e]
                x["composed"] += contrib
                x["clock"] += 1
                x["f_adj"] += contrib * float(r.f_adj)
                x["m_adj"] += contrib * float(r.m_adj)
                x["f_w"] += contrib * float(r.f_w)
                x["m_w"] += contrib * float(r.m_w)
                x["clock_ids"].add(r.path)
            for n in set(r.toks):
                clock_nodes[n].add(r.path)
        rows.append({
            "family": family,
            "threshold": thr,
            "photo_paths": n_photo,
            "clock_paths": n_clock,
            "composed_paths": composed,
            "dn_targets": int(cg.target.nunique()),
        })
    edges = _edge_frame(acc)
    nodes = _nodes(edges, photo_nodes, clock_nodes)
    summary = pd.DataFrame(rows)
    summary.attrs["used_photo"] = len(used_photo)
    summary.attrs["used_clock"] = len(used_clock)
    return edges, nodes, summary


def _conn_row(conn, lab, a, b):
    idx = conn[lab].index
    if (a, b) not in idx:
        return None
    r = conn[lab].loc[(a, b)]
    return r.iloc[0] if isinstance(r, pd.DataFrame) else r


def _edge_frame(acc):
    conn = m178.load_connections()
    rows = []
    for (a, b), x in sorted(acc.items()):
        n = x["composed"]
        if n <= 0:
            continue
        # The shared paths are exact at the mapped canonical level; a
        # volume's native relay spelling can differ, so edge-specific
        # canonical rows are not guaranteed.  Use the contributing leg
        # paths' minima for F/M values (as the collapsed view does) and the
        # canonical row only for the transmitter call.
        f = _conn_row(conn, "FAFB", a, b)
        m = _conn_row(conn, "MCNS", a, b)
        bc = _conn_row(conn, "BANC", a, b)
        f_nt = f.nt_type if f is not None and pd.notna(f.nt_type) else None
        m_nt = m.nt_type if m is not None and pd.notna(m.nt_type) else None
        b_nt = bc.nt_type if bc is not None and pd.notna(bc.nt_type) else None
        known = [v for v in (f_nt, m_nt) if v]
        consensus = (known[0] if len(known) == 2 and known[0] == known[1]
                     else known[0] if len(known) == 1 else None)
        nt = consensus or b_nt or "unknown"
        f_adj = x["f_adj"] / n
        m_adj = x["m_adj"] / n
        f_w = x["f_w"] / n
        m_w = x["m_w"] / n
        rows.append({
            "source": a, "target": b,
            "weight": (f_w + m_w) / 2,
            "ratio": (f_adj + m_adj) / 2,
            "ratio_adj": (f_adj + m_adj) / 2,
            "nt_type": nt,
            "nt_consensus": nt if nt != "unknown" else "",
            "nt_agreement": f"{len(known)}/2" if consensus else "0/2",
            "nt_votes": "; ".join(
                [f"FAFB {f_nt or 'no call'}", f"MCNS {m_nt or 'no call'}",
                 f"BANC direct {b_nt or 'no call'}"]),
            "weight_FAFB": f_w, "ratio_FAFB": f_adj, "adj_FAFB": f_adj,
            "nt_FAFB": f_nt or "",
            "weight_MCNS": m_w, "ratio_MCNS": m_adj, "adj_MCNS": m_adj,
            "nt_MCNS": m_nt or "",
            "n_shared_paths": int(n),
            "n_photo_leg_paths": len(x["photo_ids"]),
            "n_clock_leg_paths": len(x["clock_ids"]),
            "direct_share": 1.0,
            "hop_min": 1, "hop_max": 1,
            "mean_intermediates": 0.0, "relay_samples": "",
            "last_hop_pair": f"{a}->{b}",
            "is_visual_first": False,
            "intra_clock": a in CLOCK and b in CLOCK,
            "banc_direct_support": bc is not None,
            "banc_direct_weight": (float(bc.weight) if bc is not None else None),
            "banc_direct_n_edges": (int(bc.pair_count) if bc is not None else None),
            "banc_direct_weight_max": (float(bc.weight) if bc is not None else None),
            "banc_direct_nt": b_nt,
            "banc_direct_ratio": (float(bc.connection_ratio)
                                  if bc is not None else None),
            "banc_direct_adj": (float(bc.connection_ratio_adj)
                                if bc is not None else None),
        })
    miss_nt = sum(1 for r in rows if not r["nt_FAFB"] and not r["nt_MCNS"])
    if miss_nt:
        log(f"{miss_nt} canonical edges have no FAFB/MCNS NT row")
    edges = pd.DataFrame(rows)
    edges["class"] = ["supported" if x else "absent"
                      for x in edges.banc_direct_support]
    edges["edge_group"] = ["BANC supported" if x else "Shared (BANC absent)"
                           for x in edges.banc_direct_support]
    edges["line_style"] = ["solid" if x else "dashed"
                           for x in edges.banc_direct_support]
    return m86.add_adj_alpha(edges)


def _nodes(edges, photo_nodes, clock_nodes):
    nodes = sorted(set(edges.source) | set(edges.target),
                   key=lambda n: (0 if n in PHOTO else
                                  1 if str(n).startswith("descending_") else
                                  2 if n in CLOCK else 3, n))
    palette = cs32.normalized_clock_colors()
    rows = []
    for n in nodes:
        if n in PHOTO:
            role, color = "source", m178.m166.SOURCE_COLOR
        elif str(n).startswith("descending_"):
            role, color = "target", m178.m166.TARGET_COLOR
        elif n in CLOCK:
            role, color = "relay", palette.get(n, m86.RELAY_COLOR)
        else:
            role, color = "relay", m86.RELAY_COLOR
        inc = edges[(edges.source == n) | (edges.target == n)]
        supp = inc[inc.banc_direct_support]
        if role == "target" and "::" in str(n):
            label = str(n).split("::")[-1]
        elif role == "target" and str(n).startswith("descending_"):
            label = str(n)[len("descending_"):]
        else:
            label = n
        info = {
            "FAFB": (f"shared photo paths: {len(photo_nodes.get(n, ()))}; "
                     f"shared clock paths: {len(clock_nodes.get(n, ()))}; "
                     f"name: {n}"),
            "MCNS": (f"shared photo paths: {len(photo_nodes.get(n, ()))}; "
                     f"shared clock paths: {len(clock_nodes.get(n, ()))}; "
                     f"name: {n}"),
            "BANC": (f"direct type edges: {len(supp)} / "
                     f"{supp.banc_direct_weight.sum():g} wt"
                     if len(supp) else "absent"),
        }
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
        def side(w, ra, nt):
            return (f"{int(r.n_shared_paths):,} composed / leg-min "
                    f"{float(w):g} wt / {float(ra):.4g} adj / "
                    f"{nt or 'no call'}")
        b = r.banc_direct_weight
        if b is None or not pd.notna(b):
            banc = "absent"
        else:
            banc = (f"{float(b):g} wt / {float(r.banc_direct_ratio):.5g} ratio"
                    f" / {float(r.banc_direct_adj):.5g} adj"
                    f" / {int(r.banc_direct_n_edges)} edges")
        out[(r.source, r.target)] = {
            "FAFB": side(r.weight_FAFB, r.adj_FAFB, r.nt_FAFB),
            "MCNS": side(r.weight_MCNS, r.adj_MCNS, r.nt_MCNS),
            "BANC direct": banc,
            "NT": r.nt_votes,
            "Composed shared": f"{int(r.n_shared_paths):,} paths",
            "Leg paths": (f"photo {r.n_photo_leg_paths} / clock "
                          f"{r.n_clock_leg_paths}"),
        }
    return out


def inject_fit(out_html):
    snippet = (
        "<script>(function(){function f(){if(typeof cy==='undefined')return;"
        "try{if(typeof labelsVisible!=='undefined'&&!labelsVisible&&"
        "typeof toggleLabels==='function')toggleLabels();}catch(e){}"
        "cy.fit(null,150);}"
        "setTimeout(f,1800);setTimeout(f,3500);})();</script>")
    html = out_html.read_text(encoding="utf-8")
    if "</body>" in html:
        out_html.write_text(html.replace("</body>", snippet + "</body>"),
                            encoding="utf-8")


def render(edges, nodes, out_html, note, threshold):
    labels = _edge_labels(edges)
    layout = "fcose"
    m86.apply_nt_palette()
    m86.CLOCK = set(CLOCK)
    m86.clock_color_map = lambda: cs32.normalized_clock_colors()
    m86.set_alpha_rules(threshold)
    m86.render_network(
        edges, nodes, labels,
        {"all3": set(), "shared_fig": {"FAFB+MCNS": set()},
         "shared_all": {"FAFB+MCNS": set()}, "selected_all": set(),
         "selected_fig": set()},
        out_html, "support", base_filename=out_html.stem,
        note_override=note,
        metric_label="Leg-min synapses (log edge width)",
        unknown_nt_label="No NT consensus",
        network_layout=layout, layout_randomize=False,
        group_colors={"BANC supported": "#374151",
                      "Shared (BANC absent)": "#9CA3AF"},
        out_dir=FIGS)
    inject_fit(out_html)


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    photo = m178.load_shared_photo()
    clock = m178.load_shared_clock()
    pt, clock = prepare(photo, clock)
    log(f"photo top3 paths {len(pt):,}; clock paths {len(clock):,}")
    summaries = []
    for family in FAMILIES:
        edges, nodes, summary = build([family], pt, clock)
        if edges.empty:
            continue
        out_html = (FIGS / f"photo-to-descending_preliminary_full-paths_"
                    f"{family}.html")
        note = (
            f"Hybrid top-3 full-path composition — {family} "
            f"({THRESHOLDS[family] * 100:g} % clock→DN top-3). Every relay "
            "node is displayed; edges are direct type→type contacts. Edge "
            "width = mean leg-min synapses; the hover gives the composed "
            "shared-path count. Photo→"
            "clock top-3 is per (source, target), 3 % shared. Type-simple "
            "composition; this is a type-level union, not a continuous "
            "bodyId path. Solid = BANC direct edge in that leg's stored "
            "BANC table (photo 3 %, clock 1 %, ≥3-synapse floor); dashed = "
            "absent. FAFB/MCNS edge values are leg-path minima and NT is "
            "the canonical edge call: the shared paths are exact at the "
            "mapped canonical level, while a volume's native relay spelling "
            "can differ.")
        render(edges, nodes, out_html, note, THRESHOLDS[family])
        edges.to_csv(TABLES / f"full_hybrid_edges_{family}.csv", index=False)
        nodes.to_csv(TABLES / f"full_hybrid_nodes_{family}.csv", index=False)
        summary["edges"] = len(edges)
        summary["nodes"] = len(nodes)
        summary["supported_edges"] = int(edges.banc_direct_support.sum())
        summary["supported_share"] = float(edges.banc_direct_support.mean())
        summary["page"] = str(out_html.relative_to(LANE))
        summaries.append(summary)
        log(f"{family}: photo {summary.photo_paths.iloc[0]} / clock "
            f"{summary.clock_paths.iloc[0]}; composed "
            f"{summary.composed_paths.iloc[0]:,}; edges {len(edges)} / nodes "
            f"{len(nodes)}; supported "
            f"{int(edges.banc_direct_support.sum())} -> {out_html.name}")
    edges, nodes, summary = build(FAMILIES, pt, clock)
    out_html = FIGS / "photo-to-descending_preliminary_full-paths_hybrid_all.html"
    note = (
        "Hybrid top-3 full-path composition — all seven families. DNc/DNd "
        "use 1 % clock→DN top-3; DNg/DNge/DNp/DNpe/DN_other use 3 %. Every "
        "relay node is displayed; edges are direct type→type contacts. "
        "Edge width = mean leg-min synapses; the hover gives the composed "
        "shared-path count. "
        "Photo→clock top-3 is per (source, target), 3 % shared. Type-simple "
        "composition; this is a type-level union, not a continuous bodyId "
        "path. Solid = BANC direct edge in that leg's stored BANC table "
        "(photo 3 %, clock 1 %, ≥3-synapse floor); dashed = absent. "
        "FAFB/MCNS edge values are leg-path minima: the shared paths are "
        "exact at the mapped canonical level, while a volume's native relay "
        "spelling can differ.")
    render(edges, nodes, out_html, note, 0.01)
    edges.to_csv(TABLES / "full_hybrid_edges_all.csv", index=False)
    nodes.to_csv(TABLES / "full_hybrid_nodes_all.csv", index=False)
    total = summary[["photo_paths", "clock_paths", "composed_paths"]].sum()
    allrow = {
        "family": "ALL (union)", "threshold": "mixed",
        "photo_paths": int(summary.attrs.get("used_photo", total.photo_paths)),
        "clock_paths": int(summary.attrs.get("used_clock", total.clock_paths)),
        "composed_paths": int(total.composed_paths),
        "dn_targets": int(len({t for t in edges.target
                               if str(t).startswith("descending_")})),
        "edges": len(edges), "nodes": len(nodes),
        "supported_edges": int(edges.banc_direct_support.sum()),
        "supported_share": float(edges.banc_direct_support.mean()),
        "page": str(out_html.relative_to(LANE)),
    }
    out_summary = pd.concat(summaries + [pd.DataFrame([allrow])],
                            ignore_index=True)
    out_summary.to_csv(TABLES / "full_hybrid_summary.csv", index=False)
    record = (Path(__file__).resolve().parents[1] / "records"
              / "2026-11-02_photo-to-descending-preliminary-composed")
    record.mkdir(parents=True, exist_ok=True)
    be.write_provenance(record)
    log(f"all: edges {len(edges)} / nodes {len(nodes)}; supported "
        f"{int(edges.banc_direct_support.sum())} -> {out_html.name}")


if __name__ == "__main__":
    main()
