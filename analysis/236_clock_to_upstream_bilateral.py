#!/usr/bin/env python
"""236 — clock types projecting to the 14 bilateral upstream types (reverse lane).

Question
    The upstream->clock lane (`183`/`193`/`204`/`205`) asks which non-clock
    types feed the clock. This is the mirror: for each of the **14 selected
    bilateral upstream types** (the shipped top-10 + hub additions, `204`'s
    `43`), which **clock types** synapse onto it, at the same >=3-synapse and
    >1 % adjusted-ratio gate, and does the **upstream (receiving) side** get
    that feedback on both its left and its right cells (receiving-bilateral)?

Inputs
    DROCAT connection caches: cache/<safe>/connections.parquet (via `183`).
    DROCAT neuron indexes (native type, side).
    data/clock_validated_32types/LabelMapper_clock_32types_FAFB-MCNS-BANC.json.
    data/clock-upstream-2hop/bilateral/top10/tables/43_top14_coverage_bilateral_cells.csv
        (the 14 upstream keys, male-CNS namespace).

Outputs
    data/clock-upstream-2hop/bilateral/clock_to_upstream/
      README.md, manifest.json
      tables/01_clock_to_upstream_edges_<ds>.csv
      tables/02_upstream_receiving_bilateral_<ds>.csv
      tables/03_fmshared_clock_to_upstream.csv
    records/<date>_type_mapper-clock-to-upstream-bilateral/

Rule
    Identical aggregation to `183.build_volume` (cache scan, bodyId pairs
    collapsed across ROI slices at >=3, autapses removed from edges but kept
    in the denominator). `connection_ratio_adj` = the clock->upstream type
    edge's >=3 mass / the **upstream (post) type's** full >=3 incoming mass
    from all presynaptic bodyIds — the same adjusted ratio the forward lane
    uses, with the denominator on the target side. Gate strict > 0.01.
    Bilateral is on the **receiving** side: a clock->upstream edge is
    `bilateral_receiving` when that clock type contacts >=1 L and >=1 R
    upstream neuron; an upstream type `receives_bilateral` when its L and R
    cells both get clock feedback (any clock source). Sides: FAFB
    `hemisphere`, MCNS `somaSide` (+`rootSide` fallback), BANC release
    `Soma side`. Upstream types are AUTO-mapped to the male-CNS v1.0 namespace
    so FAFB+MCNS share keys; the FM-shared table keeps edges present in both.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402

be.use_drocat()


def _load(name, file):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).with_name(file))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


m183 = _load("m183", "183_clock_upstream_2hop.py")
m193 = _load("m193", "193_clock_upstream_bilateral.py")
m202 = _load("m202", "202_clock_upstream_hub_network.py")
cs = m183.cs

ROOT = be.PROJECT / "data" / "clock-upstream-2hop" / "bilateral"
OUT = ROOT / "clock_to_upstream"
TABLES = OUT / "tables"
ORDER = ["FAFB", "MCNS", "BANC"]


def log(*a):
    print(*a, flush=True)


def fail(msg):
    raise SystemExit(f"[236 GATE FAIL] {msg}")


def upstream14():
    p = ROOT / "top10" / "tables" / "43_top14_coverage_bilateral_cells.csv"
    d = pd.read_csv(p, dtype={"pre_key": str})
    if len(d) != 14:
        fail(f"`43` has {len(d)} types, expected 14")
    return d.pre_key.tolist(), dict(zip(d.pre_key,
                                       d.pre_display_bilateral_cells))


def _sides(lab):
    m = m193.META[lab]
    idx = pd.read_parquet(
        be.NEURON_INDEXES / m["safe"] / "neuron_index.parquet",
        columns=["bodyId", m["side_col"]]
        + (["rootSide"] if lab == "MCNS" else []))
    idx["bodyId"] = idx.bodyId.astype(str)
    side = [m193._side(v, lab) for v in idx[m["side_col"]]]
    if lab == "MCNS":
        side = [s if s != "U" else m193._side(r, lab)
                for s, r in zip(side, idx["rootSide"])]
    return dict(zip(idx.bodyId, side))


def build_volume(lab, snap, up14):
    meta = m183.DATASETS[lab]
    idx = m183._native_index(lab)
    native = dict(zip(idx.bodyId, idx.type))
    lm = json.loads(cs.LABEL_MAP.read_text(encoding="utf-8"))["source_mapping"]
    clock_of = {str(b): str(t) for t, ids in
                zip(lm["custom_label"], lm[meta["dsid"]]) for b in ids}
    canon = m183._canon_maker(lab, meta["dsid"], snap)
    keys = {n: canon(n) for n in sorted(set(native.values()))}
    lab_of = {b: (clock_of.get(b) or keys.get(native.get(b, ""), ""))
              for b in native}

    cache = m183._load_cache(lab)
    cache["pre_l"] = cache.bodyId_pre.map(lab_of).fillna("")
    cache["post_l"] = cache.bodyId_post.map(lab_of).fillna("")
    pairs = cache[cache.bodyId_pre != cache.bodyId_post].copy()
    typed = pairs[(pairs.pre_l != "") & (pairs.post_l != "")]
    den = (cache[cache.post_l != ""]
           .groupby("post_l", as_index=False).weight.sum()
           .rename(columns={"weight": "post_in"}))
    agg = (typed.groupby(["pre_l", "post_l"], as_index=False)
           .agg(weight=("weight", "sum"), n_bodyid_pairs=("weight", "size")))
    agg = agg.merge(den, on="post_l", how="left")
    agg["ratio_adj"] = agg.weight / agg.post_in
    agg["passes"] = agg.ratio_adj > m183.GATE
    if agg[["ratio_adj", "post_in"]].isna().any().any():
        fail(f"{lab}: a reverse type edge has no denominator")

    rev = agg[agg.pre_l.isin(m183.CLOCK) & agg.post_l.isin(up14)
              & agg.passes].copy()
    rev = rev.rename(columns={"pre_l": "clock_type",
                              "post_l": "upstream_key"})
    rev_keys = set(zip(rev.clock_type, rev.upstream_key))

    side = _sides(lab)
    rp = pairs[pairs.pre_l.isin(m183.CLOCK) & pairs.post_l.isin(up14)].copy()
    rp = rp[[(t, k) in rev_keys
             for t, k in zip(rp.pre_l, rp.post_l)]].copy()
    rp["post_side"] = rp.bodyId_post.map(side).fillna("U")

    #: Bilateral on the RECEIVING side: the upstream type gets clock input on
    #: both its L and its R cells. Per clock->upstream edge this means the
    #: clock type contacts >=1 L and >=1 R upstream neuron; per upstream type
    #: it means its L and R cells both receive clock feedback (any clock source).
    stats = (rp.groupby(["post_l", "pre_l"], as_index=False)
             .agg(n_clock_neurons=("bodyId_pre", "nunique"),
                  n_target_neurons=("bodyId_post", "nunique")))
    recvL = (rp[rp.post_side == "L"].groupby(["post_l", "pre_l"])
             .bodyId_post.nunique().rename("n_recv_L"))
    recvR = (rp[rp.post_side == "R"].groupby(["post_l", "pre_l"])
             .bodyId_post.nunique().rename("n_recv_R"))
    rev = rev.merge(stats, left_on=["upstream_key", "clock_type"],
                    right_on=["post_l", "pre_l"], how="left")
    rev = rev.merge(recvL, left_on=["upstream_key", "clock_type"],
                    right_index=True, how="left")
    rev = rev.merge(recvR, left_on=["upstream_key", "clock_type"],
                    right_index=True, how="left")
    rev = rev.drop(columns=[c for c in ("post_l", "pre_l")
                            if c in rev.columns])
    for c in ("n_recv_L", "n_recv_R"):
        rev[c] = rev[c].fillna(0).astype(int)
    rev["bilateral_receiving"] = (rev.n_recv_L > 0) & (rev.n_recv_R > 0)
    rev = rev.sort_values(["upstream_key", "ratio_adj"],
                          ascending=[True, False]).reset_index(drop=True)

    #: upstream-type receiving summary: does the type get clock feedback on
    #: both sides, and how many of its L/R cells receive it
    tl = (rp[rp.post_side == "L"].groupby("post_l")
          .agg(n_recv_L=("bodyId_post", "nunique"), syn_L=("weight", "sum")))
    tr = (rp[rp.post_side == "R"].groupby("post_l")
          .agg(n_recv_R=("bodyId_post", "nunique"), syn_R=("weight", "sum")))
    nclk = rp.groupby("post_l").pre_l.nunique().rename("n_clock_types")
    recv = (tl.join(tr, how="outer").join(nclk, how="outer")
            .fillna(0).reset_index().rename(columns={"post_l": "upstream_key"}))
    for c in ("n_recv_L", "n_recv_R", "n_clock_types"):
        recv[c] = recv[c].astype(int)
    recv["receives_bilateral"] = (recv.n_recv_L > 0) & (recv.n_recv_R > 0)
    recv = recv.sort_values("upstream_key").reset_index(drop=True)
    return rev, recv


def _clock_nt():
    """Majority canonical NT per clock type over FAFB+MCNS (presynaptic hue)."""
    from collections import Counter
    votes = defaultdict(Counter)
    for lab in ("FAFB", "MCNS"):
        meta = m183.DATASETS[lab]
        idx = m183._native_index(lab)
        lm = json.loads(cs.LABEL_MAP.read_text(encoding="utf-8"))["source_mapping"]
        clock_of = {str(b): str(t) for t, ids in
                    zip(lm["custom_label"], lm[meta["dsid"]]) for b in ids}
        nt = dict(zip(idx.bodyId, idx.nt_canon))
        for b, t in clock_of.items():
            votes[t][m202.norm_nt(nt.get(b, ""))] += 1
    out = {}
    for t, c in votes.items():
        c.pop("unknown", None)
        out[t] = c.most_common(1)[0][0] if c else "unknown"
    return out


def _reverse_edges(fm, vols):
    """Clock->upstream FM-shared edges in the `202` render grammar."""
    nt_of = _clock_nt()
    banc = {(r.clock_type, r.upstream_key): r.weight
            for r in vols["BANC"][0].itertuples()}
    rows = []
    for r in fm.itertuples():
        nt = nt_of.get(r.clock_type, "unknown")
        w = r.weight_fm_mean
        alpha = 0.35 if w < 100 else (0.65 if w < 200 else 1.0)
        solid = (r.clock_type, r.upstream_key) in banc
        banc_syn = banc.get((r.clock_type, r.upstream_key), 0.0)
        rows.append({
            "source": r.clock_type, "target": r.upstream_key,
            "weight": w, "weight_FAFB": r.weight_FAFB,
            "weight_MCNS": r.weight_MCNS, "syn_BANC": banc_syn,
            "ratio_adj_FAFB": r.ratio_adj_FAFB,
            "ratio_adj_MCNS": r.ratio_adj_MCNS,
            "conn_ratio_FAFB": getattr(r, "conn_ratio_FAFB", np.nan),
            "conn_ratio_MCNS": getattr(r, "conn_ratio_MCNS", np.nan),
            "banc_direct": solid,
            "nt": nt, "nt_label": m202.NT_LABELS[nt],
            "edge_group": m202.NT_LABELS[nt],
            "color": m202.NT_COLORS[nt], "arrow_color": m202.NT_COLORS[nt],
            "line_style": "solid" if solid else "dashed",
            "edge_alpha": alpha, "direction": "clock-to-upstream",
            "edge_label": (f"{r.clock_type}→{r.upstream_key} "
                           f"[{m202.NT_LABELS[nt]}]: "
                           f"FAFB {r.weight_FAFB:.0f} syn (adj {100*r.ratio_adj_FAFB:.1f}%), "
                           f"MCNS {r.weight_MCNS:.0f} syn (adj {100*r.ratio_adj_MCNS:.1f}%), "
                           f"BANC {banc_syn:.0f} syn; "
                           f"recv-bilateral F={'Y' if r.bilateral_receiving_FAFB else 'N'}"
                           f"/M={'Y' if r.bilateral_receiving_MCNS else 'N'}"),
        })
    return pd.DataFrame(rows)


#: upstream nodes that receive clock feedback (target of a clock->upstream edge)
FEEDBACK_COLOR = "#FFD600"


def render_combined(fm, vols, up14, display):
    """Feedforward (upstream->clock) + feedback (clock->upstream) in one page.

    Upstream nodes that receive clock input (the target of a clock->upstream
    edge) are coloured separately (yellow); upstream nodes that only feed the
    clock stay grey and clock nodes keep the 32-type palette.
    """
    figdir = OUT / "figures"
    figdir.mkdir(parents=True, exist_ok=True)
    m202.FIGURES = figdir
    fwd = pd.read_csv(ROOT / "top10_hub" / "tables"
                      / "14_top10_hub_edges.csv",
                      dtype={"pre_key": str, "clock_type": str})
    rev = _reverse_edges(fm, vols)
    receiving = sorted(set(rev.target))
    edges = pd.concat([fwd, rev], ignore_index=True)
    clock_colors = m193.cs.normalized_clock_colors()
    clock_set = set(fwd.clock_type) | set(rev.source)
    node_rows = [{"node": ct, "label": ct, "role": "clock", "class": "clock",
                  "color": clock_colors.get(ct, m202.CLOCK)}
                 for ct in sorted(clock_set)]
    for uk in up14:
        node_rows.append({
            "node": uk, "label": uk, "role": "upstream", "class": "upstream",
            "color": FEEDBACK_COLOR if uk in receiving else m202.PARTNER_GREY})
    nodes = pd.DataFrame(node_rows)
    nodes["receives_feedback"] = nodes.node.isin(receiving)
    page = m202.render(
        edges, nodes.assign(label=nodes.node), "clock_upstream_combined",
        note_extra=" Combined feedforward (upstream->clock, 68) + feedback "
                   "(clock->upstream, 21) FM-shared edges. YELLOW upstream "
                   "nodes receive clock input (clock->upstream edge): "
                   + ", ".join(receiving) + ". Grey upstream = no clock "
                   "feedback; clock nodes keep the palette.",
        layout="fcose", fm_only=True,
        node_legend_items=[{"label": "Receives clock feedback (yellow)",
                            "color": FEEDBACK_COLOR, "opacity": 1.0}])
    log(f"[236] combined: {page.name} ({len(edges)} edges / {len(nodes)} nodes; "
        f"receiving upstream = {receiving}")
    return page, receiving


def render_network(fm, vols, up14, display):
    """A clock->upstream network in the `205` grammar (NT hue, BANC support)."""
    figdir = OUT / "figures"
    figdir.mkdir(parents=True, exist_ok=True)
    m202.FIGURES = figdir
    edges = _reverse_edges(fm, vols)
    clock_colors = m193.cs.normalized_clock_colors()
    node_rows = [{"node": ct, "label": ct, "role": "clock", "class": "clock",
                  "color": clock_colors.get(ct, m202.CLOCK)}
                 for ct in sorted(set(edges.source))]
    reached = set(edges.target)
    for uk in up14:
        node_rows.append({"node": uk, "label": uk, "role": "upstream",
                          "class": "upstream",
                          "color": m202.PARTNER_GREY})
    nodes = pd.DataFrame(node_rows)
    nodes["orphan"] = ~nodes.node.isin(set(edges.source) | reached)
    page = m202.render(
        edges, nodes.assign(label=nodes.node), "clock_to_upstream_FMshared",
        note_extra=" Reverse of the upstream->clock network: clock types "
                   "presynaptic to the 14 bilateral upstream types at >1 % "
                   "adj ratio. Grey upstream nodes with no edge receive no "
                   "FM-shared clock feedback: "
                   + ", ".join(sorted(set(up14) - reached)) + ".",
        layout="fcose", fm_only=True)
    log(f"[236] network: {page.name} ({len(edges)} edges / {len(nodes)} nodes, "
        f"{int(nodes.orphan.sum())} orphan upstream)")
    return page


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    log(f"[236] clock -> 14 upstream — {datetime.now():%Y-%m-%d %H:%M:%S}")
    up14, display = upstream14()
    snap = m193.get_mapper_snapshot()
    if not snap.loaded:
        fail(f"type mapper unavailable: {snap.metadata()}")
    vols = {}
    for lab in ORDER:
        rev, recv = build_volume(lab, snap, up14)
        rev["upstream_display"] = rev.upstream_key.map(display)
        recv["upstream_display"] = recv.upstream_key.map(display)
        vols[lab] = (rev, recv)
        rev.to_csv(TABLES / f"01_clock_to_upstream_edges_{m193.META[lab]['safe']}.csv",
                   index=False)
        recv.to_csv(TABLES / f"02_upstream_receiving_bilateral_{m193.META[lab]['safe']}.csv",
                    index=False)
        log(f"[236] {lab}: {len(rev)} gated clock->upstream edges, "
            f"{int(rev.bilateral_receiving.sum())} bilateral-receiving edges; "
            f"{int(recv.receives_bilateral.sum())}/{len(recv)} upstream types "
            f"receive clock feedback on both sides")

    fa, mc = vols["FAFB"][0], vols["MCNS"][0]
    fk = {(r.clock_type, r.upstream_key): r for r in fa.itertuples()}
    mk = {(r.clock_type, r.upstream_key): r for r in mc.itertuples()}
    shared = sorted(set(fk) & set(mk))
    rows = []
    for ct, uk in shared:
        a, b = fk[(ct, uk)], mk[(ct, uk)]
        rows.append({
            "clock_type": ct, "upstream_key": uk,
            "upstream_display": display[uk],
            "ratio_adj_FAFB": a.ratio_adj, "ratio_adj_MCNS": b.ratio_adj,
            "weight_FAFB": a.weight, "weight_MCNS": b.weight,
            "weight_fm_mean": (a.weight + b.weight) / 2,
            "bilateral_receiving_FAFB": bool(a.bilateral_receiving),
            "bilateral_receiving_MCNS": bool(b.bilateral_receiving),
            "n_recv_L_FAFB": a.n_recv_L, "n_recv_R_FAFB": a.n_recv_R,
            "n_recv_L_MCNS": b.n_recv_L, "n_recv_R_MCNS": b.n_recv_R,
        })
    fm = pd.DataFrame(rows).sort_values(
        ["upstream_key", "weight_fm_mean"], ascending=[True, False])
    fm = m202.attach_connection_ratios(fm, post_col="upstream_key")
    fm.to_csv(TABLES / "03_fmshared_clock_to_upstream.csv", index=False)
    log(f"[236] FM-shared clock->upstream edges: {len(fm)}")
    net_page = render_network(fm, vols, up14, display)
    comb_page, receiving = render_combined(fm, vols, up14, display)

    readme = ["# `clock_to_upstream/` — clock output to the 14 bilateral upstream types",
              "",
              "The mirror of the upstream->clock lane: clock types presynaptic",
              "to the 14 selected upstream types (`204`'s `43`), at >=3 synapses",
              "and connection_ratio_adj > 1 % (denominator = the upstream",
              "type's full >=3 incoming mass). Bilateral is measured on the",
              "**receiving** side: an upstream type receives bilateral clock",
              "feedback when its L and its R cells both get clock input. `01`",
              "per-volume edges (with `bilateral_receiving` = the clock type",
              "contacts both L and R upstream cells), `02` the per-upstream-type",
              "receiving summary (`receives_bilateral`), `03` the FAFB+MCNS",
              "shared edges.",
              "",
              f"- FM-shared edges: **{len(fm)}**.",
              "- `figures/clock_to_upstream_FMshared_network.html`: the reverse",
              "  network in the `205` grammar — clock sources (palette) -> the 14",
              "  upstream targets (grey), edge hue = presynaptic clock NT,",
              "  all edges solid (FM-shared only, no BANC); default metric =",
              "  adjusted ratio (edge width, filter and opacity; bins 1-5 % /",
              "  5-10 % / >10 %). Each edge carries per volume the synapse",
              "  count, transmitter, plain connection ratio (threshold-free",
              "  post mass) and adjusted ratio (>=3 post mass, so adj >= conn);",
              "  the 6 upstream types with no FM-shared feedback are orphan",
              "  grey nodes.",
              "- `figures/clock_upstream_combined_network.html`: feedforward",
              "  (upstream->clock, 68) + feedback (clock->upstream, 21) in one",
              "  page (89 edges / 43 nodes). Upstream nodes that receive clock",
              "  feedback (target of a clock->upstream edge) are YELLOW; other",
              "  upstream grey; clock palette. Edge hover carries the same",
              "  per-volume synapse / conn / adj triple.",
              ""]
    (OUT / "README.md").write_text("\n".join(readme), encoding="utf-8")
    manifest = {
        "script": "analysis/236_clock_to_upstream_bilateral.py",
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "rule": "reverse of 183/193: clock->14 upstream type edges >=3 and "
                "ratio_adj>1% (post-type incoming denominator); bilateral on "
                "the receiving side = the upstream type's L and R cells both "
                "get clock input",
        "counts": {lab: {"edges": len(v[0]),
                         "bilateral_receiving_edges": int(v[0].bilateral_receiving.sum()),
                         "upstream_receiving_bilateral": int(v[1].receives_bilateral.sum())}
                   for lab, v in vols.items()},
        "fmshared_edges": len(fm),
        "receiving_upstream": receiving,
        "files": [str(p.relative_to(be.PROJECT)) for p in
                  sorted(TABLES.glob("*.csv"))
                  + [OUT / "README.md", net_page, comb_page]],
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    record = be.new_record("type_mapper-clock-to-upstream-bilateral")
    be.write_provenance(record)
    prov = be.provenance()
    (record / "record.md").write_text("\n".join([
        f"# 236 — clock -> 14 bilateral upstream ({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Which clock types project to the 14 selected bilateral",
        "upstream types, at the same >=3 / >1 % adjusted-ratio gate as the",
        "upstream->clock lane, and does the *upstream* side receive that",
        "feedback bilaterally (its L and R cells both get clock input)?",
        "",
        "**Result.** " + "; ".join(
            f"{lab} {len(v[0])} edges / {int(v[0].bilateral_receiving.sum())} "
            f"bilateral-receiving / {int(v[1].receives_bilateral.sum())} of "
            f"{len(v[1])} upstream types receive both sides"
            for lab, v in vols.items()) + f"; FM-shared {len(fm)}.",
        "",
        "**Networks.** `figures/clock_to_upstream_FMshared_network.html` (reverse",
        "only) and `figures/clock_upstream_combined_network.html` (feedforward 68",
        "+ feedback 21 = 89 edges / 43 nodes). Every edge hover carries, per",
        "volume, the synapse count, transmitter, plain connection ratio",
        "(threshold-free post mass) and adjusted ratio (>=3 post mass; adj >=",
        "conn by construction). The default metric is the adjusted ratio",
        "(edge width, filter and opacity; bins 1-5 % / 5-10 % / >10 %). In the",
        "combined page the upstream types that receive clock feedback (target",
        "of a clock->upstream edge) are yellow: " + ", ".join(receiving) + ".",
        "",
        "**Toolkit fix (DROCAT `b1174c7c`, 2026-11-08).** The embedded",
        "Cytoscape projected an anchored edge's arrow from the node centers",
        "while the line ran between manual rim endpoints, rotating the",
        "arrowhead against its own line (up to 9.9°); the vendored bundle is",
        "now patched at export to project from the manual endpoint (0° over",
        "all edges). The geometry panel's X/Y fields are display seeds, not",
        "live move commands, so a size edit no longer snaps a node back",
        "after a drag/nudge/align. A later layout restore also keeps the",
        "current **adj-ratio alpha**: the saved layout's synapse-count",
        "`baseOpacity` is overridden by the page's `edge_alpha` after the",
        "saved edge styles are applied (DROCAT `f5afdd4e`), so opacity and",
        "the strength legend cannot disagree.",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']}; script "
        "`analysis/236_clock_to_upstream_bilateral.py`.",
    ]) + "\n", encoding="utf-8")
    log(f"[236] record: {record}")
    log("[236] DONE")


if __name__ == "__main__":
    main()