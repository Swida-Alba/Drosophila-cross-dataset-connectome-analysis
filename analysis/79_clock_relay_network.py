#!/usr/bin/env python
"""79 — the relay network: clock pairs connected through ONE non-clock neuron, no direct synapse.

Question
    The 13 clock type pairs that connect **only through a single non-clock
    relay neuron — with no direct synapse at any weight — in ALL THREE
    datasets**, drawn as a 21-node vispath network carrying synapse count,
    connection ratio and adjusted ratio, plus one network per volume that
    draws the relay neurons themselves on the two-hop paths.

How
    Reads `77`'s tracked per-volume pair tables (`16_one_interlayer_pairs_<ds>.csv`
    — the strongest one-interlayer path per pair, already filtered to a
    non-clock intermediate and to pairs with no direct synapse at >= 1) and the
    canonical 77 run's per-dataset `data_details` edge table for the two hops'
    plain and adjusted ratios. A pair is drawn only if it qualifies in FAFB,
    male-CNS AND BANC (`16_one_interlayer_shared.csv`, volumes == 3).

    Per volume, the pair's strongest path gives:
      * synapse count  = min_weight, the weaker of the two hops;
      * connection ratio = the weaker hop's plain (F9) share;
      * adjusted ratio   = the weaker hop's >=3-conditioned share, scaled to
        the path's own mass (the emitted path carries a subset of the hop
        edge, e.g. 153 of BANC's 165 synapses) and gated against the path
        table's plain ratio.
    The pair edge carries the mean of each metric over the three volumes.

    The relay networks expand each pair into its TWO hop edges and add the
    volume's relay TYPES as intermediate nodes. The relay type differs
    between volumes, so each volume has its own page; a combined page would
    need 30 volume-tagged relay copies and its layered canvas exceeds the
    open-view zoom floor. A hop edge takes the hop's own type-edge weight /
    plain ratio / >=3-conditioned ratio from `connections_edge.csv`; the
    hover carries the conserved pair(s) routed through it with their path
    hop weights.

Outputs
    `data/clock-network/figures/clock_one_interlayer_conserved_network.html`
    (pair level), `clock_one_interlayer_relay_network_{FAFB,MCNS,BANC}.html`
    (one per volume, strongest route's relay),
    `clock_one_interlayer_resolved_relay_network.html` (the relay types
    resolved across volumes through DROCAT's type mapper) and
    `clock_one_interlayer_all_conserved_paths_network.html` (every conserved
    route). Resolved relay classes show the male-CNS name with the FAFB
    alternative as `MCNS(FAFB)` when the two differ (BANC's spelling is in
    the hover); clock types stay verbatim.
    `--relabel-only` rewrites just those labels in the existing all-paths
    page, keeping the file and its `LAYOUT_STORAGE_KEY` so an arranged
    layout still loads.
    Record: `records/<date>_type_mapper-clock-relay-network-<stamp>/`.

Gates
    13 pairs qualify in all three volumes; every pair's strongest path exists
    in each volume; each hop's weight equals the path's hop weight and each hop
    ratio is the path's ratio; ratios in [0, 1] and adjusted >= plain; the pair
    page embeds 21 nodes / 13 edges whose value is the mean of the per-volume
    sums over PARALLEL relay routes; each relay page embeds the 13 clock types
    + the strongest route's relay per pair (10 per volume) and its hop edges,
    in the volume hue; the resolved page collapses those relays into 18
    type-mapper classes (3 / 6 / 9 by volume count), 31 nodes / 47 edges.
"""
import argparse
import ast
import importlib.util
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[0]))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
import pandas as pd  # noqa: E402
from vispath_pkg import VisualizePath  # noqa: E402
from comparison.type_resolver import (  # noqa: E402
    get_mapper_snapshot, resolve_valid_targets)

_spec = importlib.util.spec_from_file_location(
    "m69", Path(__file__).with_name("69_clock_hemisphere_network.py"))
m69 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m69)
TYPE_ORDER = m69.TYPE_ORDER
FIGURES = cs.DELIVERABLE / "figures"
#: The pair page's single hue; its synapse-level alphas and their 1–20 /
#: 21–50 / 51–100 / >100 bands are the contra network's (`69.WEIGHT_BINS`),
#: so the same band means the same opacity across the family (user,
#: 2026-10-21). Every pair edge is indirect — dashed (DROCAT `5f3305de`).
EDGE_HEX = "#008048"
#: Intermediate (relay) fill: black at alpha 0.1 over the white canvas,
#: flattened to hex because vispath's node colours drop rgba alpha (#E6E6E6).
RELAY_HEX = "#E6E6E6"
THEME_HEX = dict(m69.THEME_HEX)   # FAFB #FF7F0E / MCNS #1F77B4 / BANC #2CA02C
DATASETS = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
            "BANC": "banc_v888"}
ABBREV = {"FAFB": "fafb_v783", "MCNS": "mcns_v1_0", "BANC": "banc_v888"}
DEFAULT_RUN = "clock_net_one_interlayer_v1"


def allpaths(run_root, ds):
    """Every one-interlayer NON-clock type path of the 77 run.

    One row per relay TYPE: the type sequence is unique in the table, its
    `min_weight` is that route's realized bottleneck, and `weights`/`ratios`
    are its hops. Parallel relays of the same pair are separate rows, which
    is what the pair sum adds.
    """
    import glob as _glob
    files = sorted(_glob.glob(str(run_root / "dataset_data" / ds / "minsyn_3"
                                 / "*_allpaths_type.csv")))
    if len(files) != 1:
        cs.fail(f"{ds}: expected one *_allpaths_type.csv in the 77 run")
    t = pd.read_csv(files[0])

    def _parse(s):
        try:
            return ast.literal_eval(s)
        except (ValueError, SyntaxError):
            return None      # a row without a finite weights/ratios list

    t["weights"] = t["weights"].map(_parse)
    t["ratios"] = t["ratios"].map(_parse)
    # A route's WEIGHT is always present; the ratio list can be missing on a
    # route whose hops are untyped bodyIds (MCNS 58112 / 62312) — keep the
    # route (its bottleneck counts) and derive its share from the type edge
    # when that edge exists.
    t = t[t["weights"].notna()]
    t = t[t["length"] == 2].copy()
    parts = t["path"].astype(str).str.split("->")
    t["src"] = parts.str[0]
    t["mid"] = parts.str[1]
    t["tgt"] = parts.str[2]
    t = t[~t["mid"].isin(TYPE_ORDER)]
    return t.set_index("path")


def hop_ratios(run_root, ds):
    p = run_root / "dataset_data" / ds / "minsyn_3" / "connections_edge.csv"
    if not p.is_file():
        cs.fail(f"{ds}: no {p.name} in {run_root.name} (run 77 first)")
    t = pd.read_csv(p)
    t["source"] = t["type_pre"].astype(str)
    t["target"] = t["type_post"].astype(str)
    t = t.set_index(["source", "target"])
    if t.index.duplicated().any():
        cs.fail(f"{ds}: duplicated hop edge in connections_edge.csv")
    return t


def hop_metrics(e):
    """A hop edge's weight and shares; a hop into a non-clock relay has no
    clock-denominator ratio (NaN) and is drawn at 0 with the disclosure in the
    pair page's hover."""
    w = float(e["weight"])
    r = float(e["connection_ratio"])
    a = float(e["connection_ratio_adj"])
    if pd.isna(r):
        r = 0.0
    if pd.isna(a):
        a = 0.0
    return w, r, a


def relay_edges(cells, hops, lab):
    """One volume's two-hop edges: clock type -> relay type -> clock type.

    The relay node is the relay TYPE of this volume. A hop edge takes the
    hop's own type-level >=3 weight / plain ratio / >=3-conditioned ratio from
    the volume's `connections_edge.csv`, not either pair's path subset. Two
    pairs may share a hop edge (e.g. CB1984 -> DN1pE); their path attributions
    join in the hover and the type-edge values must agree.
    """
    rows, notes, meta = {}, {}, {}
    for c in cells:
        if c["volume"] != lab:
            continue
        for u, v, typ_u, typ_v, path_w in (
                (c["source"], c["relay"], c["source"], c["relay"], c["hop1"]),
                (c["relay"], c["target"], c["relay"], c["target"], c["hop2"])):
            if (typ_u, typ_v) not in hops.index:
                cs.fail(f"{lab}: hop {typ_u}->{typ_v} absent from "
                        "connections_edge.csv")
            e = hops.loc[(typ_u, typ_v)]
            w, r, a = hop_metrics(e)
            if not (0 <= r <= 1 and 0 <= a <= 1):
                cs.fail(f"{lab} {typ_u}->{typ_v}: hop ratio outside [0, 1]")
            if a < r - 1e-12:
                cs.fail(f"{lab} {typ_u}->{typ_v}: adjusted hop share below plain")
            key = (u, v)
            nt = canonical_nt(e.get("nt_type"))
            if str(nt).strip().lower() in ("nan", "none", ""):
                nt = "unclear"
            band, alpha = m69._weight_bin(w)
            row = {"source": u, "target": v, "weight": w, "ratio": r,
                   "ratio_adj": a, "color": THEME_HEX[lab],
                   "nt_type": nt, "edge_alpha": alpha, "edge_group": band}
            if key in rows:
                old = rows[key]
                if any(abs(old[k] - row[k]) > 1e-9
                       for k in ("weight", "ratio", "ratio_adj")):
                    cs.fail(f"{key}: shared hop edge carries different values")
                if old["nt_type"] != nt:
                    cs.fail(f"{key}: shared hop edge carries two NTs")
            rows[key] = row
            notes.setdefault(key, []).append(
                f"{c['source']}→{c['target']}: path hop {path_w} of {w:g} syn")
            meta[key] = f"{typ_u} → {typ_v}"
    rel = pd.DataFrame(rows.values())
    rel["source_group"] = ["clock" if s in TYPE_ORDER else "relay"
                           for s in rel["source"]]
    rel["target_group"] = ["clock" if s in TYPE_ORDER else "relay"
                           for s in rel["target"]]
    nt_by_key = {key: row["nt_type"] for key, row in rows.items()}
    labels = {key: {"Volume": lab, "Hop": meta[key],
                    "Neurotransmitter": nt_by_key[key],
                    "Relayed pair(s)": "; ".join(parts)}
              for key, parts in notes.items()}
    return rel, labels


NT_ALIASES = {
    "glut": "glutamate", "glutamate": "glutamate",
    "ach": "acetylcholine", "acetylcholine": "acetylcholine",
    "gaba": "gaba",
    "da": "dopamine", "dopamine": "dopamine",
    "ser": "serotonin", "serotonin": "serotonin", "5-ht": "serotonin",
    "oct": "octopamine", "octopamine": "octopamine",
    "unclear": "unclear", "unknown": "unclear", "none": "unclear", "": "unclear",
}


def canonical_nt(value):
    """One NT label in the family vocabulary (FAFB's `glut`/`ach`/`ser`
    abbreviations and MCNS/BANC's full names are the SAME transmitter)."""
    return NT_ALIASES.get(str(value or "").strip().lower(),
                          str(value or "").strip().lower())


NT_DISPLAY = {
    "acetylcholine": ("ACh", "#FFA500"),
    "glutamate": ("Glut", "#008000"),
    "gaba": ("GABA", "#0000FF"),
    "serotonin": ("Ser", "#FFD700"),
    "dopamine": ("DA", "#FF0000"),
    "octopamine": ("Octopamine", "#800080"),
    "unclear": ("unclear", "#95A5A6"),
    "mixed": ("mixed", "#95A5A6"),
}
NT_ORDER = ["acetylcholine", "glutamate", "gaba", "serotonin",
            "dopamine", "octopamine", "unclear", "mixed"]


def _strength_legend(color):
    return [{"label": f"{label} ({int(round(alpha * 100))}%)",
             "color": color, "opacity": alpha}
            for label, _upper, alpha in m69.WEIGHT_BINS]


def _band_pct_text():
    return "/".join(str(int(round(alpha * 100)))
                    for _label, _upper, alpha in m69.WEIGHT_BINS)


def edge_legend_spec(nts=None, strength_color="#6b7280", edge_item=None,
                     strength=True):
    """The caller-supplied arrow legend: optional edge kind, NT colours and
    the synapse-strength bands (the page's two edge channels)."""
    groups = []
    if edge_item:
        groups.append({"title": "Edge", "items": [edge_item]})
    present = set(nts or [])
    items = [{"label": NT_DISPLAY[n][0], "color": NT_DISPLAY[n][1],
              "opacity": 1.0} for n in NT_ORDER if n in present]
    if items:
        groups.append({"title": "Neurotransmitter", "items": items})
    if strength:
        groups.append({"title": "Synapse strength",
                       "items": _strength_legend(strength_color)})
    return groups


def nt_consensus(values):
    """One NT label for an edge aggregated over volumes.

    The user's rule (2026-10-22): colour the edge when at least TWO datasets
    agree on a known transmitter; a 1-1-1 or 1-known-2-unknown edge is
    `mixed` (grey); all unknown is `unclear`.
    """
    vals = [canonical_nt(v) for v in values if str(v).strip()]
    known = [v for v in vals if v != "unclear"]
    if not known:
        return "unclear"
    top, n = Counter(known).most_common(1)[0]
    return top if n >= 2 else "mixed"


def resolve_relay_classes(all_nodes, cells, snapshot):
    """Union-find (volume, type) relay nodes through DROCAT's type mapper.

    Unique `mapped`/`bridged` targets and `valid_split_evidence` targets join
    one class (transitively); a class is labelled with its members' names in
    FAFB -> MCNS -> BANC order and records the pairs using it and the directed
    evidence.
    """
    parent = {n: n for n in all_nodes}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    evidence = []
    for lab, typ in all_nodes:
        for tgt in DATASETS:
            if tgt == lab:
                continue
            res = resolve_valid_targets(snapshot.mapper, typ, DATASETS[lab],
                                        DATASETS[tgt], snapshot=snapshot)
            if res.status in ("mapped", "bridged", "valid_split_evidence"):
                for t in (res.target_types or []):
                    if (tgt, t) in parent:
                        union((lab, typ), (tgt, t))
            evidence.append({"source": f"{lab}:{typ}", "target": tgt,
                             "status": res.status,
                             "targets": list(res.target_types or [])})
    groups = {}
    for n in all_nodes:
        groups.setdefault(find(n), []).append(n)
    classes, class_of = {}, {}
    for members in groups.values():
        names = []
        for lab in DATASETS:
            for lab2, typ in members:
                if lab2 == lab and typ not in names:
                    names.append(typ)
        label = " / ".join(names)
        while label in classes:
            label += " +"
        vols = [lab for lab in DATASETS
                if any(m[0] == lab for m in members)]
        pairs = sorted({(c["source"], c["target"]) for c in cells
                        if (c["volume"], c["relay"]) in members})
        classes[label] = {"members": members, "volumes": vols, "pairs": pairs,
                          "evidence": []}
        for m in members:
            class_of[m] = label
    for ev in evidence:
        lab, typ = ev["source"].split(":", 1)
        classes[class_of[(lab, typ)]]["evidence"].append(ev)
    return classes, class_of, evidence


def class_label(info):
    """MCNS(FAFB) display label for one resolved relay class.

    The class keeps its ``FAFB / MCNS / BANC`` id (and therefore every edge
    and saved layout); the canvas shows the male-CNS name and, only when the
    FAFB spelling differs, ``MCNS(FAFB)``. BANC's spelling stays in the
    hover. A dataset's own member name wins; otherwise the name the mapper
    resolved in that dataset is used. A class without a male-CNS member
    falls back to FAFB; plain names stay plain.
    """
    member_names = {}
    for lab, typ in info["members"]:
        member_names.setdefault(lab, typ)
    names = class_dataset_names(info)

    def choose(lab):
        if lab in member_names:
            return member_names[lab]
        value = names.get(lab)
        return str(value).split(" / ")[0] if value else ""

    mcns, fafb = choose("MCNS"), choose("FAFB")
    if mcns:
        return f"{mcns}({fafb})" if fafb and fafb != mcns else mcns
    return fafb or choose("BANC")


def class_dataset_names(info):
    """Per-dataset names for one resolved relay class, for the node hover.

    `members` holds the volumes that route through the class in this run;
    `evidence` adds the names the mapper resolved in datasets that have no
    relay node here, so the hover names all three volumes where known.
    """
    names = {}
    for lab, typ in info["members"]:
        names.setdefault(lab, set()).add(typ)
    for ev in info["evidence"]:
        if ev["status"] in ("mapped", "bridged", "valid_split_evidence"):
            for typ in (ev["targets"] or ()):
                names.setdefault(ev["target"], set()).add(typ)
    return {lab: " / ".join(sorted(v)) for lab, v in names.items()}


def relay_node_names(lab, relay_types, snapshot):
    """{relay node: {dataset: native name}} for one volume's relay nodes."""
    out = {}
    for typ in relay_types:
        names = {lab: typ}
        for tgt in DATASETS:
            if tgt == lab:
                continue
            res = resolve_valid_targets(snapshot.mapper, typ, DATASETS[lab],
                                        DATASETS[tgt], snapshot=snapshot)
            if res.status in ("mapped", "bridged",
                              "valid_split_evidence") and res.target_types:
                names[tgt] = " / ".join(res.target_types)
        out[typ] = names
    return out


def resolved_relay_page(cells, hops, type_color, clock_types, snapshot,
                        output_folder, layout, log):
    """One all-three network whose intermediates are type-mapper classes.

    Each strongest route's relay is resolved to every other dataset through
    DROCAT's validity-aware resolver; unique `mapped`/`bridged` targets and
    `valid_split_evidence` targets join one class (transitively). A class is
    labelled with its members' names in FAFB -> MCNS -> BANC order and filled
    by how many volumes use it. A hop edge carries its own type-level edge per
    volume; an edge shared by several volumes shows the mean and every
    volume's value in the hover.
    """
    all_nodes = sorted({(c["volume"], c["relay"]) for c in cells})
    classes, class_of, evidence = resolve_relay_classes(
        all_nodes, cells, snapshot)

    def node_group(node):
        if node in TYPE_ORDER:
            return "clock"
        return "relay"

    edge_slots = {}
    for c in cells:
        cls = class_of[(c["volume"], c["relay"])]
        for u, v, typ_u, typ_v in (
                (c["source"], cls, c["source"], c["relay"]),
                (cls, c["target"], c["relay"], c["target"])):
            e = hops[c["volume"]].loc[(typ_u, typ_v)]
            rec = hop_metrics(e)
            slot = edge_slots.setdefault((u, v), {})
            if c["volume"] in slot:
                prev = slot[c["volume"]]
                if any(abs(prev["hop"][i] - rec[i]) > 1e-9
                       for i in range(3)):
                    cs.fail(f"{c['volume']} {u}->{v}: hop values differ "
                            "between the pairs sharing the edge")
                prev["pairs"].add((c["source"], c["target"]))
            else:
                slot[c["volume"]] = {
                    "hop": rec, "relay": c["relay"],
                    "pairs": {(c["source"], c["target"])}}
    rows, labels = [], {}
    for (u, v), slot in edge_slots.items():
        recs = [x["hop"] for x in slot.values()]
        n = len(recs)
        rows.append({
            "source": u, "target": v,
            "weight": sum(r[0] for r in recs) / n,
            "ratio": sum(r[1] for r in recs) / n,
            "ratio_adj": sum(r[2] for r in recs) / n,
            "color": EDGE_HEX,
            "source_group": node_group(u),
            "target_group": node_group(v),
        })
        pairs = sorted({p for x in slot.values() for p in x["pairs"]})
        labels[(u, v)] = {
            "Volumes": ", ".join(slot),
            "Per volume (relay: hop synapses, ratio, adj)":
                "; ".join(f"{lab} {slot[lab]['relay']} "
                          f"{slot[lab]['hop'][0]:g}, "
                          f"{slot[lab]['hop'][1]:.4f}, "
                          f"{slot[lab]['hop'][2]:.4f}" for lab in slot),
            "Pairs": ", ".join(f"{a}→{b}" for a, b in pairs),
        }
    rel = pd.DataFrame(rows)

    node_colors = {t: type_color[t] for t in clock_types}
    node_info, node_labels = {}, {}
    for cls, info in classes.items():
        node_colors[cls] = RELAY_HEX
        node_info[cls] = class_dataset_names(info)
        node_info[cls]["Used in"] = f"{len(info['volumes'])} volumes"
        node_labels[cls] = class_label(info)
    legend_res = edge_legend_spec(
        edge_item={"label": "Resolved relay hop", "color": EDGE_HEX,
                   "opacity": 1.0}, strength=False)
    vp = VisualizePath(path_file=rel, output_folder=str(output_folder),
                       showfig=False, verbose=False,
                       color_edges_by_nt=False,
                       network_layout=layout, edgeN_limit=500,
                       separate_hemispheres=False,
                       hemisphere_desaturate_factor=0.0,
                       network_node_universe=clock_types + list(classes),
                       network_node_colors=node_colors,
                       network_node_labels=node_labels,
                       node_groups=[
                           {"name": "clock", "label": "Clock types",
                            "color": "#333333"},
                           {"name": "relay", "label": "Relay neurons",
                            "color": RELAY_HEX}],
                       node_dataset_info=node_info,
                       network_role_legend=False,
                       network_edge_legend=legend_res,
                       metric_option_label="Hop Synapses (3-volume mean)",
                       metric_note="Intermediates resolved through DROCAT's "
                                   "type mapper; relay fill = the number of "
                                   "volumes using the class. Hop edges are "
                                   "solid; the indirect pair edges are on the "
                                   "pair page.",
                       edge_labels=labels)
    vp.base_filename = "clock_one_interlayer_resolved_relay"
    vp.build_network()
    page = vp.create_network()
    page = Path(page) if page else None
    if not (page and page.is_file() and page.stat().st_size > 100_000):
        cs.fail(f"resolved relay network not written / too small: {page}")
    html = page.read_text(encoding="utf-8")
    for needle in ('"ratio"', '"ratio_adj"', "metricSelect",
                   "Adj. Ratio (threshold-conditioned)",
                   "Relay neurons", "Intermediates resolved",
                   "vpEdgeLegendHost", "Resolved relay hop", "Legend SVG"):
        if needle not in html:
            cs.fail(f"resolved relay page lacks {needle!r}")
    nodes, net_edges = embedded_elements(page)
    ids = {n["data"]["id"] for n in nodes}
    if ids != set(clock_types) | set(classes):
        cs.fail(f"resolved relay page: {len(ids)} nodes, expected "
                f"{len(clock_types) + len(classes)}")
    shown = {n["data"]["id"]: n["data"].get("label") for n in nodes}
    for cls in classes:
        want = class_label(classes[cls])
        if shown.get(cls) != want:
            cs.fail(f"class {cls}: label {shown.get(cls)!r} != {want!r}")
        if any(ch.isspace() for ch in (shown.get(cls) or "")):
            cs.fail(f"class {cls}: label carries whitespace and can wrap")
    if len(net_edges) != len(rel):
        cs.fail(f"resolved relay page: {len(net_edges)} edges, expected "
                f"{len(rel)}")
    if {e["data"].get("color") for e in net_edges} != {EDGE_HEX}:
        cs.fail("resolved relay page: edge colours are not the single hue")
    by_vol = {k: sum(1 for v in classes.values() if len(v["volumes"]) == k)
              for k in (3, 2, 1)}
    if not classes or sum(by_vol.values()) != len(classes):
        cs.fail(f"resolved relay classes: {len(classes)} / {by_vol}")
    pair_class_vols = {}
    for c in cells:
        key = (c["source"], c["target"],
               class_of[(c["volume"], c["relay"])])
        pair_class_vols.setdefault(key, set()).add(c["volume"])
    three_pairs = sorted({(s, t) for (s, t, _cls), vols
                          in pair_class_vols.items() if len(vols) == 3})
    log(f"[79] {len(three_pairs)} pairs share a resolved relay class in all "
        "three volumes")
    statuses = Counter(ev["status"] for ev in evidence)
    log(f"[79] resolved relays: {len(classes)} classes "
        f"({by_vol[3]}/{by_vol[2]}/{by_vol[1]} by volume count), "
        f"{len(ids)} nodes / {len(net_edges)} edges; statuses "
        f"{dict(statuses)}")
    block = {
        "path": str(page.relative_to(be.PROJECT)),
        "nodes": len(ids), "edges": len(net_edges),
        "relay_classes": len(classes),
        "classes_by_volume_count": {str(k): v for k, v in by_vol.items()},
        "three_volume_classes": [cls for cls, v in classes.items()
                                 if len(v["volumes"]) == 3],
        "three_volume_pairs": [f"{a}→{b}" for a, b in three_pairs],
        "legend": legend_res,
        "mapper": snapshot.metadata(),
        "resolution_statuses": dict(statuses),
        "classes": [{"label": cls,
                     "members": [f"{lab}:{typ}" for lab, typ in info["members"]],
                     "volumes": info["volumes"],
                     "pairs": [f"{a}→{b}" for a, b in info["pairs"]],
                     "evidence": info["evidence"]}
                    for cls, info in classes.items()],
    }
    return page, block


def all_paths_page(cells, hops, type_color, clock_types, snapshot,
                   output_folder, layout, log):
    """Only the routes whose resolved relay class is conserved in all three.

    A route is kept when its pair uses the SAME resolved relay class in FAFB,
    male-CNS and BANC; volume-specific relays and routes missing from a volume
    are excluded. Edges follow the pair page's colour/alpha rules — one
    `#008048` hue, opacity from the synapse-level bands, group chips per band —
    and are SOLID (the paths are the conserved two-hop routes; the pair page's
    dashed edge is the indirect summary).
    """
    all_nodes = sorted({(c["volume"], c["relay"]) for c in cells})
    classes_all, class_of_all, _ = resolve_relay_classes(
        all_nodes, cells, snapshot)
    pair_class_vols = {}
    for c in cells:
        key = (c["source"], c["target"],
               class_of_all[(c["volume"], c["relay"])])
        pair_class_vols.setdefault(key, set()).add(c["volume"])
    keep = {k for k, vols in pair_class_vols.items() if len(vols) == 3}
    cells = [c for c in cells
             if (c["source"], c["target"],
                 class_of_all[(c["volume"], c["relay"])]) in keep]
    all_nodes = sorted({(c["volume"], c["relay"]) for c in cells})
    classes, class_of, evidence = resolve_relay_classes(
        all_nodes, cells, snapshot)
    clock_types = sorted({c["source"] for c in cells}
                         | {c["target"] for c in cells})

    def node_group(node):
        if node in TYPE_ORDER:
            return "clock"
        return "relay"

    edge_slots = {}
    for c in cells:
        cls = class_of[(c["volume"], c["relay"])]
        for u, v, typ_u, typ_v in (
                (c["source"], cls, c["source"], c["relay"]),
                (cls, c["target"], c["relay"], c["target"])):
            e = hops[c["volume"]].loc[(typ_u, typ_v)]
            rec = hop_metrics(e)
            nt = canonical_nt(e.get("nt_type"))
            if str(nt).strip().lower() in ("nan", "none", ""):
                nt = "unclear"
            slot = edge_slots.setdefault((u, v), {})
            if c["volume"] in slot:
                prev = slot[c["volume"]]
                if any(abs(prev["hop"][i] - rec[i]) > 1e-9
                       for i in range(3)):
                    cs.fail(f"{c['volume']} {u}->{v}: hop values differ "
                            "between the routes sharing the edge")
                if prev["nt"] != nt:
                    cs.fail(f"{c['volume']} {u}->{v}: two NTs on one hop")
                prev["pairs"].add((c["source"], c["target"]))
            else:
                slot[c["volume"]] = {"hop": rec, "relay": c["relay"],
                                     "nt": nt,
                                     "pairs": {(c["source"], c["target"])}}
    rows, labels = [], {}
    bin_counts = {label: 0 for label, _u, _a in m69.WEIGHT_BINS}
    for (u, v), slot in edge_slots.items():
        recs = [x["hop"] for x in slot.values()]
        n = len(recs)
        w = sum(r[0] for r in recs) / n
        r = sum(r[1] for r in recs) / n
        a = sum(r[2] for r in recs) / n
        bin_label, alpha = m69._weight_bin(w)
        bin_counts[bin_label] += 1
        rows.append({
            "source": u, "target": v, "weight": w, "ratio": r,
            "ratio_adj": a, "color": EDGE_HEX,
            "edge_alpha": alpha, "edge_group": bin_label,
            "nt_type": nt_consensus([x["nt"] for x in slot.values()]),
            "source_group": node_group(u), "target_group": node_group(v),
        })
        pairs = sorted({p for x in slot.values() for p in x["pairs"]})
        labels[(u, v)] = {
            "Volumes": ", ".join(slot),
            "Per volume (relay: hop synapses, ratio, adj, NT)":
                "; ".join(f"{lab} {slot[lab]['relay']} "
                          f"{slot[lab]['hop'][0]:g}, "
                          f"{slot[lab]['hop'][1]:.4f}, "
                          f"{slot[lab]['hop'][2]:.4f}, {slot[lab]['nt']}"
                          for lab in slot),
            "Pairs": ", ".join(f"{x}→{y}" for x, y in pairs),
        }
    rel = pd.DataFrame(rows)
    # NT colours carry the hue; the band chip shows OPACITY only.
    bin_legend = [{"label": f"{label} ({int(round(alpha * 100))}%)",
                   "color": m69._rgba_hex("#6b7280", alpha)}
                  for label, _u, alpha in m69.WEIGHT_BINS]
    node_colors = {t: type_color[t] for t in clock_types}
    node_labels = {cls: class_label(classes[cls]) for cls in classes}
    node_info = {}
    for cls, info in classes.items():
        node_colors[cls] = RELAY_HEX
        node_info[cls] = class_dataset_names(info)
        node_info[cls]["Used in"] = f"{len(info['volumes'])} volumes"
    legend_cons = edge_legend_spec(nts=sorted(set(rel["nt_type"])))
    vp = VisualizePath(path_file=rel, output_folder=str(output_folder),
                       showfig=False, verbose=False,
                       color_edges_by_nt=True,
                       network_layout=layout, edgeN_limit=500,
                       separate_hemispheres=False,
                       hemisphere_desaturate_factor=0.0,
                       network_node_universe=clock_types + list(classes),
                       network_node_colors=node_colors,
                       network_node_labels=node_labels,
                       node_groups=[
                           {"name": "clock", "label": "Clock types",
                            "color": "#333333"},
                           {"name": "relay", "label": "Relay neurons",
                            "color": RELAY_HEX}],
                       node_dataset_info=node_info,
                       network_role_legend=False,
                       edge_group_legend=bin_legend,
                       network_edge_legend=legend_cons,
                       metric_option_label="Hop Synapses (3-volume mean)",
                       metric_note="CONSERVED routes only (the pair's "
                                   "resolved relay class is used in all three "
                                   "volumes). Edge colour = presynaptic "
                                   "neurotransmitter (ACh orange, Glut green, "
                                   "GABA blue, Ser yellow, DA red; mixed/"
                                   "unclear grey); opacity = the pair page's "
                                   "synapse band.",
                       edge_labels=labels)
    vp.base_filename = "clock_one_interlayer_all_conserved_paths"
    vp.build_network()
    page = vp.create_network()
    page = Path(page) if page else None
    if not (page and page.is_file() and page.stat().st_size > 100_000):
        cs.fail(f"all-paths network not written / too small: {page}")
    html = page.read_text(encoding="utf-8")
    for needle in ('"ratio"', '"ratio_adj"', "metricSelect",
                   "Adj. Ratio (threshold-conditioned)",
                   "Hop Synapses (3-volume mean)", "CONSERVED routes only",
                   'edge[nt_type =', "glutamate", "acetylcholine",
                   "presynaptic neurotransmitter", "vpEdgeLegendHost",
                   "Neurotransmitter", "Synapse strength", "Legend SVG"):
        if needle not in html:
            cs.fail(f"all-paths page lacks {needle!r}")
    if 'edge[line_style' in html:
        cs.fail("all-paths page carries a dashed rule; it must be solid")
    nodes, net_edges = embedded_elements(page)
    ids = {n["data"]["id"] for n in nodes}
    if ids != set(clock_types) | set(classes):
        cs.fail(f"all-paths page: {len(ids)} nodes, expected "
                f"{len(clock_types) + len(classes)}")
    shown = {n["data"]["id"]: n["data"].get("label") for n in nodes}
    for cls in classes:
        want = class_label(classes[cls])
        if shown.get(cls) != want:
            cs.fail(f"class {cls}: label {shown.get(cls)!r} != {want!r}")
        if " / " in (shown.get(cls) or "") or "\n" in (shown.get(cls) or ""):
            cs.fail(f"class {cls}: label is not the one-line paren form")
        if any(ch.isspace() for ch in (shown.get(cls) or "")):
            cs.fail(f"class {cls}: label carries whitespace and can wrap")
    if len(net_edges) != len(rel):
        cs.fail(f"all-paths page: {len(net_edges)} edges, expected "
                f"{len(rel)}")
    for e in net_edges:
        d = e["data"]
        want = m69._weight_bin(float(d["weight"]))[1]
        if abs(float(d["edge_alpha"]) - want) > 1e-9:
            cs.fail(f"all-paths edge {d['source']}->{d['target']}: alpha "
                    f"{d['edge_alpha']} != band {want}")
    nt_counts = Counter(d.get("nt_type") for e in net_edges
                        for d in [e["data"]])
    allowed_nt = {"glutamate", "acetylcholine", "gaba", "dopamine",
                  "serotonin", "octopamine", "unclear", "mixed"}
    if set(nt_counts) - allowed_nt:
        cs.fail(f"all-paths page: unexpected NT labels "
                f"{sorted(set(nt_counts) - allowed_nt)}")
    if sum(bin_counts.values()) != len(rel):
        cs.fail(f"all-paths bins {bin_counts} do not sum to {len(rel)}")
    if not classes or rel.empty:
        cs.fail(f"all-paths shape {len(classes)} classes / {len(ids)} nodes "
                f"/ {len(rel)} edges")
    statuses = Counter(ev["status"] for ev in evidence)
    log(f"[79] conserved routes: {len(keep)} pair-class routes, "
        f"{len(classes)} classes, {len(ids)} nodes / {len(net_edges)} edges; "
        f"bands {bin_counts}; NTs {dict(nt_counts)}; "
        f"statuses {dict(statuses)}")
    block = {
        "path": str(page.relative_to(be.PROJECT)),
        "nodes": len(ids), "edges": len(net_edges),
        "routes_drawn": len(keep),
        "relay_classes": len(classes),
        "classes_by_volume_count": {
            str(k): sum(1 for v in classes.values()
                        if len(v["volumes"]) == k) for k in (3, 2, 1)},
        "alpha_bands": [
            {"label": label, "alpha": alpha, "edges": bin_counts[label]}
            for label, _u, alpha in m69.WEIGHT_BINS],
        "nt_consensus": dict(nt_counts),
        "legend": legend_cons,
        "mapper": snapshot.metadata(),
        "resolution_statuses": dict(statuses),
    }
    return page, block


def embedded_elements(page):
    """The `const elements = {nodes: [...], edges: [...]}` JSON of a page."""
    import re
    html = page.read_text(encoding="utf-8")
    m = re.search(r"const elements = \{\s*nodes:\s*(\[.*?\])\s*,"
                  r"\s*edges:\s*(\[.*?\])\s*\};", html, re.S)
    if not m:
        cs.fail(f"{page.name}: embedded elements JSON not found")
    return json.loads(m.group(1)), json.loads(m.group(2))


def relabel_page_in_place(page, log=print):
    """Re-apply the display labels to an existing page, nothing else.

    Used for an already-arranged page: rerendering would mint a new
    ``LAYOUT_STORAGE_KEY`` (the saved layout is keyed by the page stem and
    render stamp), so only the ``label`` values inside the embedded node
    payload are rewritten.  Ids, positions, styles, edges and the storage key
    are gate-checked to be byte-identical afterwards.
    """
    import re
    html = page.read_text(encoding="utf-8")
    nodes, edges = embedded_elements(page)
    changes = []
    for node in nodes:
        data = node["data"]
        old = str(data.get("label", ""))
        if data.get("node_type") != "relay":
            new = str(data["id"])
        else:
            info = data.get("dataset_info") or {}
            names = {lab: str(info[lab]).strip()
                     for lab in ("FAFB", "MCNS", "BANC")
                     if str(info.get(lab, "")).strip()}
            main_lab = next((lab for lab in ("MCNS", "FAFB", "BANC")
                             if lab in names), None)
            if main_lab is None:
                new = old
            else:
                main = names[main_lab]
                alts = sorted({v for lab, v in names.items()
                               if lab != main_lab and v != main})
                new = f"{main}({'/'.join(alts)})" if alts else main
        if new != old:
            changes.append((str(data["id"]), old, new))
    if not changes:
        log(f"[79] relabel-only: {page.name} already current")
        return changes

    patched = html
    for node_id, old, new in changes:
        id_json = json.dumps(node_id, ensure_ascii=False)[1:-1]
        old_json = json.dumps(old, ensure_ascii=False)[1:-1]
        new_json = json.dumps(new, ensure_ascii=False)[1:-1]
        pattern = re.compile(
            r'("id":\s*"' + re.escape(id_json) + r'",\s*"label":\s*")'
            + re.escape(old_json) + r'(")')
        patched, n = pattern.subn(
            lambda m: m.group(1) + new_json + m.group(2), patched, count=1)
        if n != 1:
            cs.fail(f"{page.name}: label for {node_id!r} not replaced "
                    f"exactly once")
    tmp = page.with_suffix(".relabel.tmp")
    tmp.write_text(patched, encoding="utf-8")
    try:
        new_nodes, new_edges = embedded_elements(tmp)
        if new_edges != edges:
            cs.fail(f"{page.name}: relabel changed the edge payload")
        def without_labels(items):
            out = []
            for item in items:
                data = dict(item["data"])
                data["label"] = None
                out.append({**item, "data": data})
            return out
        if without_labels(new_nodes) != without_labels(nodes):
            cs.fail(f"{page.name}: relabel changed a non-label node field")
        keys = [re.search(r"LAYOUT_STORAGE_KEY = '([^']+)'", text)
                for text in (html, patched)]
        if not all(keys) or keys[0].group(1) != keys[1].group(1):
            cs.fail(f"{page.name}: LAYOUT_STORAGE_KEY changed; a saved "
                    "layout would no longer load")
        tmp.replace(page)
    finally:
        if tmp.exists():
            tmp.unlink()
    return changes


def main():
    ap = argparse.ArgumentParser(description="79 relay conserved network")
    ap.add_argument("--stamp", default="v1")
    ap.add_argument("--run-root", default=DEFAULT_RUN,
                    help="77's run folder under data/processed/clock_network")
    ap.add_argument("--relay-layout", default="klay",
                    help="layout for the relay pages (klay's compact layered "
                         "flow fits the open view; dagre and fCoSE do not)")
    ap.add_argument("--pair-layout", default="distributed",
                    help="layout for the 13-pair page (dagre's clock->clock "
                         "flow; klay spreads the 8 isolated types)")
    ap.add_argument("--relabel-only", action="store_true",
                    help="rewrite only the display labels of the existing "
                         "all-conserved-paths page in place; recomputes "
                         "nothing and keeps the LAYOUT_STORAGE_KEY, so a "
                         "saved layout still loads")
    args = ap.parse_args()
    log = lambda *a: print(*a, flush=True)  # noqa: E731
    if args.relabel_only:
        page = FIGURES / "clock_one_interlayer_all_conserved_paths_network.html"
        if not page.is_file():
            cs.fail(f"--relabel-only: page missing: {page}")
        changes = relabel_page_in_place(page, log)
        log(f"[79] relabel-only: {len(changes)} label(s) updated in "
            f"{page.name}; layout key preserved")
        for node_id, old, new in changes:
            log(f"  {node_id}: {old} -> {new}")
        return
    log(f"[79] relay conserved network — {datetime.now():%Y-%m-%d %H:%M:%S} "
        f"stamp={args.stamp}")
    cs.gate_label_map(log=log)
    run_root = cs.PROCESSED_RUNS / args.run_root
    if not run_root.is_dir():
        cs.fail(f"--run-root {args.run_root}: no such folder")

    shared = pd.read_csv(cs.TABLES / "16_one_interlayer_shared.csv")
    cons = shared[shared["volumes"] == 3].copy()
    if cons.empty:
        cs.fail("no pair qualifies in all three volumes")
    log(f"[79] {len(cons)} pairs qualify in all three volumes")

    pairs = {lab: pd.read_csv(cs.TABLES
                              / f"16_one_interlayer_pairs_{ABBREV[lab]}.csv")
             .set_index(["source", "target"]) for lab in DATASETS}
    hops = {lab: hop_ratios(run_root, ds) for lab, ds in DATASETS.items()}
    paths = {lab: allpaths(run_root, ds) for lab, ds in DATASETS.items()}

    rows, labels, cells = [], {}, []
    untyped_routes, no_ratio_routes = [], []
    all_cells = []
    for r in cons.to_dict("records"):
        key = (r["source"], r["target"])
        vals, relays, detail, route_counts = [], [], [], []
        for lab in DATASETS:
            if key not in pairs[lab].index:
                cs.fail(f"{key}: missing from {lab}'s pair table")
            pr = pairs[lab].loc[key]
            mid = str(pr["intermediate"])
            pkey = f"{key[0]}->{mid}->{key[1]}"
            if pkey not in paths[lab].index:
                cs.fail(f"{lab}: path {pkey} absent from the 77 allpaths table")
            w1, w2 = int(pr["hop1"]), int(pr["hop2"])
            if [w1, w2] != [int(x) for x in paths[lab].loc[pkey]["weights"]]:
                cs.fail(f"{lab} {key}: 77's strongest route differs from the "
                        "allpaths table")
            # Every one-interlayer route through a NON-clock relay is a
            # PARALLEL way; each row is one relay type. Add their bottlenecks
            # (the user: parallel ways are added, not averaged) instead of
            # keeping only 77's strongest row.
            g = paths[lab][(paths[lab]["src"] == key[0])
                           & (paths[lab]["tgt"] == key[1])]
            if g.empty:
                cs.fail(f"{lab} {key}: no one-interlayer route")
            if g.index.duplicated().any():
                cs.fail(f"{lab} {key}: duplicated relay route")
            if int(g["min_weight"].max()) != int(pr["best_min_weight"]):
                cs.fail(f"{lab} {key}: best route "
                        f"{int(g['min_weight'].max())} != 77's "
                        f"{int(pr['best_min_weight'])}")
            if int(pr["n_relays"]) != len(g):
                cs.fail(f"{lab} {key}: 77 says {int(pr['n_relays'])} relays, "
                        f"the allpaths table has {len(g)}")
            wsum, known_w, wr, wa, route_detail, untyped = 0, 0, 0.0, 0.0, [], []
            no_ratio = []
            for name, row in g.iterrows():
                wts = [int(x) for x in row["weights"]]
                i = min(range(len(wts)), key=lambda j: wts[j])
                w = wts[i]
                if w != int(row["min_weight"]) or w < 3:
                    cs.fail(f"{lab} {name}: bottleneck {w} inconsistent")
                mid_r = str(row["mid"])
                hop_in, hop_out = (key[0], mid_r), (mid_r, key[1])
                hop = hop_in if i == 0 else hop_out
                wsum += w
                if (hop_in not in hops[lab].index
                        or hop_out not in hops[lab].index):
                    # An untyped relay (a bodyId label) has no type-edge row;
                    # its synapses still count in the pair sum, its share and
                    # its node cannot be stated at this basis.
                    untyped.append((w, mid_r))
                    route_detail.append((w, mid_r, wts[0], wts[1], False))
                    continue
                e = hops[lab].loc[hop]
                ew = float(e["weight"])
                if w > ew + 1e-9:
                    cs.fail(f"{lab} {name}: hop {hop} path weight {w} > "
                            f"edge {ew}")
                r0 = float(e["connection_ratio"])
                a0 = float(e["connection_ratio_adj"])
                fallback = False
                if pd.isna(r0) or pd.isna(a0):
                    # The hop INTO a non-clock relay has no clock-denominator
                    # share in the backend's edge table. Fall back to the other
                    # hop's share (the edge into the clock target), scaled by
                    # this route's bottleneck; disclose it in the hover.
                    other = hops[lab].loc[hop_out if i == 0 else hop_in]
                    r0 = float(other["connection_ratio"])
                    a0 = float(other["connection_ratio_adj"])
                    ew = float(other["weight"])
                    if pd.isna(r0) or pd.isna(a0):
                        no_ratio.append((w, mid_r))
                        route_detail.append((w, mid_r, wts[0], wts[1],
                                             "no_ratio"))
                        continue
                    fallback = True
                r = w * r0 / ew
                a = w * a0 / ew
                prow_ratios = row["ratios"]
                if (not fallback
                        and isinstance(prow_ratios, (list, tuple))
                        and i < len(prow_ratios)
                        and prow_ratios[i] is not None
                        and not pd.isna(prow_ratios[i])):
                    if abs(r - float(prow_ratios[i])) > 1e-9:
                        cs.fail(f"{lab} {name}: derived ratio {r:.6f} != path "
                                f"ratio {float(prow_ratios[i]):.6f}")
                if not (0 <= r <= 1 and 0 <= a <= 1):
                    cs.fail(f"{lab} {name}: route ratio outside [0, 1]")
                if a < r - 1e-12:
                    cs.fail(f"{lab} {name}: adjusted share below plain")
                known_w += w
                wr += w * r
                wa += w * a
                route_detail.append((w, mid_r, wts[0], wts[1],
                                     "target_hop" if fallback else True))
                all_cells.append({"volume": lab, "source": key[0],
                                  "target": key[1], "relay": mid_r,
                                  "hop1": wts[0], "hop2": wts[1],
                                  "bottleneck": w})
            if known_w == 0:
                cs.fail(f"{lab} {key}: no route has a type-edge share")
            route_detail.sort(key=lambda r: r[0], reverse=True)
            # Each route's weaker-hop share, capacity-weighted over the
            # routes whose hop has a type edge (Σ w_i r_i / Σ w_i). Untyped
            # routes count in the synapse sum but cannot enter this mean.
            ratio = wr / known_w
            adj = wa / known_w
            vals.append((wsum, ratio, adj))
            relays.append(mid)
            route_counts.append(len(g))
            for w, m in untyped:
                untyped_routes.append({"volume": lab, "source": key[0],
                                       "target": key[1], "relay": m,
                                       "synapses": w})
            for w, m in no_ratio:
                no_ratio_routes.append({"volume": lab, "source": key[0],
                                        "target": key[1], "relay": m,
                                        "synapses": w})
            detail.append(
                f"{lab} Σ{wsum} over {len(g)} relay(s) "
                f"({known_w} syn with a type edge): "
                + ", ".join(
                    f"{m} {w} ({h1}+{h2})"
                    + ("" if known is True else
                       (" [target-hop share]" if known == "target_hop" else
                        (" [no hop ratio]" if known == "no_ratio"
                         else " [no type edge]")))
                    for w, m, h1, h2, known in route_detail)
                + f"; shared ratio {ratio:.4f}, adj {adj:.4f}")
            # The relay page draws the STRONGEST route's interneuron per pair
            # (the representative route); every parallel route lives in the
            # pair hover and in the summed value. Drawing all of them made a
            # 48-54-node hairball (50-64 routes per volume).
            if ((key[0], mid) in hops[lab].index
                    and (mid, key[1]) in hops[lab].index):
                cells.append({"volume": lab, "source": key[0],
                              "target": key[1], "relay": mid,
                              "hop1": w1, "hop2": w2})
            else:
                # The strongest route's relay has no type-edge rows (a bodyId
                # label, or the backend's "Unknown"); the pair stays in the
                # sums and on the pair page, but no relay node can be drawn.
                untyped_routes.append({"volume": lab, "source": key[0],
                                       "target": key[1], "relay": mid,
                                       "synapses": w1})
        rows.append({
            "source": key[0], "target": key[1],
            "weight": sum(v[0] for v in vals) / 3.0,
            "ratio": sum(v[1] for v in vals) / 3.0,
            "ratio_adj": sum(v[2] for v in vals) / 3.0,
            "routes_fafb": route_counts[0], "routes_mcns": route_counts[1],
            "routes_banc": route_counts[2],
            "relay_fafb": relays[0], "relay_mcns": relays[1],
            "relay_banc": relays[2],
            "per_volume": " | ".join(detail),
        })
    edges = pd.DataFrame(rows)
    if edges[["source", "target"]].duplicated().any() or len(edges) != len(cons):
        cs.fail(f"edge table is not {len(cons)} unique pairs")
    # An untyped relay is a bodyId label; a TYPED relay absent from the
    # type-edge table is a label-mapping failure, not an untyped neuron.
    untyped_names = {"unknown", "untyped", "nan", "none", ""}
    typed_missing = [r for r in untyped_routes
                     if not str(r["relay"]).isdigit()
                     and str(r["relay"]).strip().lower() not in untyped_names]
    if typed_missing:
        cs.fail("typed relays missing from connections_edge.csv: "
                + ", ".join(f"{r['relay']} ({r['source']}->{r['target']})"
                            for r in typed_missing[:5]))
    if untyped_routes:
        log("[79] untyped routes counted in the sums, not drawn: "
            + "; ".join(f"{r['volume']} {r['relay']} "
                        f"({r['source']}->{r['target']}) {r['synapses']}"
                        for r in untyped_routes))
    if no_ratio_routes:
        log(f"[79] {len(no_ratio_routes)} route(s) whose weaker hop enters a "
            "non-clock relay (no hop ratio): counted in the synapse sum, "
            "excluded from the ratio mean — "
            + "; ".join(f"{r['volume']} {r['relay']} "
                        f"({r['source']}->{r['target']}) {r['synapses']}"
                        for r in no_ratio_routes[:8]))
    # Synapse-level opacity bands from the contra network, one hue, plus the
    # dashed stroke that marks every edge as an indirect (one-interlayer)
    # connection. The band is also the edge's group, so the page offers
    # filter chips per band exactly like the contra page.
    edges["weight_bin"] = [m69._weight_bin(w)[0] for w in edges["weight"]]
    bin_alpha = {label: alpha for label, _upper, alpha in m69.WEIGHT_BINS}
    edges["edge_alpha"] = edges["weight_bin"].map(bin_alpha)
    edges["edge_group"] = edges["weight_bin"]
    edges["color"] = EDGE_HEX
    edges["arrow_color"] = EDGE_HEX
    edges["line_style"] = "dashed"
    bin_counts = {label: int((edges["weight_bin"] == label).sum())
                  for label, _upper, _alpha in m69.WEIGHT_BINS}
    bin_legend = [{"label": f"{label} ({int(round(alpha * 100))}%)",
                   "color": m69._rgba_hex(EDGE_HEX, alpha)}
                  for label, _upper, alpha in m69.WEIGHT_BINS]
    # On NT-coloured pages the band chip shows OPACITY only: a neutral grey
    # swatch at the band alpha, so it does not read as an NT colour.
    band_legend_nt = [{"label": f"{label} ({int(round(alpha * 100))}%)",
                       "color": m69._rgba_hex("#6b7280", alpha)}
                      for label, _upper, alpha in m69.WEIGHT_BINS]
    edges = edges.sort_values(["weight", "source", "target"],
                              ascending=[False, True, True]).reset_index(drop=True)
    for r in edges.itertuples():
        labels[(r.source, r.target)] = {
            "Strongest relay (FAFB / MCNS / BANC)":
                f"{r.relay_fafb} / {r.relay_mcns} / {r.relay_banc}",
            "Parallel relay routes (FAFB / MCNS / BANC)":
                f"{r.routes_fafb} / {r.routes_mcns} / {r.routes_banc}",
            "Per volume (Σ bottlenecks over parallel routes)": r.per_volume,
        }
    log("[79] edges: " + "; ".join(
        f"{r.source}->{r.target} {r.weight:.1f} syn" for r in edges.head(6).itertuples()))

    palette = pd.read_csv(m69.PALETTE)
    type_color, avg_s, avg_l, target_s, target_l = m69._normalized_palette(
        palette)
    FIGURES.mkdir(parents=True, exist_ok=True)
    legend_pair = edge_legend_spec(
        edge_item={"label": "Indirect (one interlayer)", "color": EDGE_HEX,
                   "opacity": 1.0, "line_style": "dashed"},
        strength_color=EDGE_HEX)
    vp = VisualizePath(path_file=edges, output_folder=str(FIGURES),
                       showfig=False, verbose=False,
                       color_edges_by_nt=False,
                       network_layout=args.pair_layout, edgeN_limit=500,
                       separate_hemispheres=False,
                       hemisphere_desaturate_factor=0.0,
                       network_node_universe=TYPE_ORDER,
                       network_node_colors={t: type_color[t] for t in TYPE_ORDER},
                       network_node_labels={},
                       network_role_legend=False,
                       edge_group_legend=bin_legend,
                       network_edge_legend=legend_pair,
                       metric_option_label="Relayed Synapses (Σ routes)",
                       metric_note="Dashed = INDIRECT (one non-clock relay). "
                                   "Value = mean over FAFB/male-CNS/BANC of the "
                                   "summed bottleneck over ALL parallel relay "
                                   "routes of the pair.",
                       edge_labels=labels)
    vp.base_filename = "clock_one_interlayer_conserved"
    vp.build_network()
    page = vp.create_network()
    page = Path(page) if page else None
    if not (page and page.is_file() and page.stat().st_size > 100_000):
        cs.fail(f"network not written / too small: {page}")
    html = page.read_text(encoding="utf-8")
    first_label, _first_upper, first_alpha = m69.WEIGHT_BINS[0]
    first_chip = f"{first_label} ({int(round(first_alpha * 100))}%)"
    for needle in ('"ratio"', '"ratio_adj"', "metricSelect",
                   "Adj. Ratio (threshold-conditioned)",
                   "Strongest relay (FAFB / MCNS / BANC)",
                   "Parallel relay routes (FAFB / MCNS / BANC)",
                   'edge[line_style = "dashed"]',
                   "Dashed = INDIRECT", "Relayed Synapses (Σ routes)",
                   first_chip, "vpEdgeLegendHost", "Legend SVG",
                   "Indirect (one interlayer)", "exportSVGWithLegend"):
        if needle not in html:
            cs.fail(f"page lacks {needle!r}")
    nodes, net_edges = embedded_elements(page)
    ids = {n["data"]["id"] for n in nodes}
    if ids != set(TYPE_ORDER):
        cs.fail(f"{len(ids)} nodes, expected the 21 types")
    if len(net_edges) != len(edges):
        cs.fail(f"{len(net_edges)} edges, expected {len(edges)}")
    look = edges.set_index(["source", "target"])
    for e in net_edges:
        d = e["data"]
        row = look.loc[(d["source"], d["target"])]
        if d.get("line_style") != "dashed":
            cs.fail(f"{d['source']}->{d['target']}: edge not dashed")
        if d.get("color") != EDGE_HEX:
            cs.fail(f"{d['source']}->{d['target']}: edge colour "
                    f"{d.get('color')} != {EDGE_HEX}")
        if abs(float(d.get("edge_alpha")) - float(row["edge_alpha"])) > 1e-9:
            cs.fail(f"{d['source']}->{d['target']}: edge alpha "
                    f"{d.get('edge_alpha')} != its band "
                    f"{row['edge_alpha']}")
        if d.get("direction") != row["weight_bin"]:
            cs.fail(f"{d['source']}->{d['target']}: band "
                    f"{d.get('direction')} != {row['weight_bin']}")
    if sum(bin_counts.values()) != len(edges):
        cs.fail(f"bin counts {bin_counts} do not sum to {len(edges)}")
    log("[79] pair-edge bands: " + ", ".join(
        f"{k} {v}" for k, v in bin_counts.items()))
    log(f"[79]   {page.name}: {len(ids)} nodes / {len(net_edges)} edges, "
        f"three metrics offered ({page.stat().st_size:,} B)")

    # ---- the relay-resolved networks: clock type -> relay type -> clock type
    # The relay TYPE differs between volumes, so each volume has its own page;
    # one combined page would need 30 volume-tagged relay copies and its
    # layered canvas exceeds the open-view zoom floor.
    clock_types = sorted({c["source"] for c in cells}
                         | {c["target"] for c in cells})
    if not clock_types:
        cs.fail("no clock type carries a relayed pair")
    log(f"[79] {len(clock_types)} clock labels carry a relayed pair")
    snapshot = get_mapper_snapshot()
    if not snapshot.loaded:
        cs.fail(f"type mapper unavailable: {snapshot.load_error}")
    relay_pages, relay_info, relay_type_all = {}, {}, set()
    for lab in DATASETS:
        rel_edges, rel_labels = relay_edges(cells, hops[lab], lab)
        endpoints = set(rel_edges["source"]) | set(rel_edges["target"])
        relay_types = sorted(endpoints - set(TYPE_ORDER))
        if endpoints - set(relay_types) != set(clock_types):
            cs.fail(f"{lab}: relay page endpoints are not the 13 clock types "
                    "+ its relays")
        expected_relays = sorted({c["relay"] for c in cells
                                  if c["volume"] == lab})
        if relay_types != expected_relays:
            cs.fail(f"{lab}: relay page nodes {relay_types} != the volume's "
                    f"{expected_relays}")
        relay_type_all |= set(relay_types)
        legend_relay = edge_legend_spec(
            nts=sorted(set(rel_edges["nt_type"])))
        vp2 = VisualizePath(path_file=rel_edges, output_folder=str(FIGURES),
                            showfig=False, verbose=False,
                            color_edges_by_nt=True,
                            network_layout=args.relay_layout, edgeN_limit=500,
                            separate_hemispheres=False,
                            hemisphere_desaturate_factor=0.0,
                            network_node_universe=clock_types + relay_types,
                            network_node_colors={
                                **{t: type_color[t] for t in clock_types},
                                **{r: RELAY_HEX for r in relay_types}},
                            network_node_labels={},
                            node_groups=[
                                {"name": "clock", "label": "Clock types",
                                 "color": "#333333"},
                                {"name": "relay", "label": "Relay neurons",
                                 "color": RELAY_HEX}],
                            node_dataset_info=relay_node_names(
                                lab, relay_types, snapshot),
                            network_role_legend=False,
                            edge_group_legend=band_legend_nt,
                            network_edge_legend=legend_relay,
                            metric_note="Edge colour = presynaptic "
                                        "neurotransmitter (ACh orange, Glut "
                                        "green, GABA blue, Ser yellow, DA "
                                        "red, octopamine purple, unclear "
                                        "grey); opacity = the synapse band "
                                        f"({_band_pct_text()}%).",
                            edge_labels=rel_labels)
        vp2.base_filename = f"clock_one_interlayer_relay_{lab}"
        vp2.build_network()
        page2 = vp2.create_network()
        page2 = Path(page2) if page2 else None
        if not (page2 and page2.is_file() and page2.stat().st_size > 100_000):
            cs.fail(f"{lab}: relay network not written / too small: {page2}")
        html2 = page2.read_text(encoding="utf-8")
        for needle in ('"ratio"', '"ratio_adj"', "metricSelect",
                       "Adj. Ratio (threshold-conditioned)", "Relay neurons",
                       "Relayed pair(s)", 'edge[nt_type =',
                       "glutamate", "acetylcholine",
                       "presynaptic neurotransmitter", "vpEdgeLegendHost",
                       "Neurotransmitter", "Synapse strength", "Legend SVG"):
            if needle not in html2:
                cs.fail(f"{lab}: relay page lacks {needle!r}")
        nodes2, edges2 = embedded_elements(page2)
        ids2 = {n["data"]["id"] for n in nodes2}
        if ids2 != set(clock_types) | set(relay_types):
            cs.fail(f"{lab}: relay page {len(ids2)} nodes, expected "
                    f"{len(clock_types) + len(relay_types)}")
        if len(edges2) != len(rel_edges):
            cs.fail(f"{lab}: relay page {len(edges2)} edges, expected "
                    f"{len(rel_edges)}")
        edge_hex = {e["data"].get("color") for e in edges2}
        if edge_hex != {THEME_HEX[lab]}:
            cs.fail(f"{lab}: relay page edge colours {sorted(edge_hex)} != "
                    f"the volume hue {THEME_HEX[lab]}")
        relay_pages[lab] = page2
        relay_info[lab] = {"path": str(page2.relative_to(be.PROJECT)),
                           "nodes": len(ids2), "edges": len(edges2),
                           "clock_types": len(clock_types),
                           "relay_types": len(relay_types),
                           "relay_names": relay_types,
                           "edge_color": "presynaptic neurotransmitter",
                           "legend": legend_relay,
                           "nt_types": {str(k): int(v) for k, v in
                                        rel_edges["nt_type"]
                                        .value_counts().items()}}
        log(f"[79]   {page2.name}: {len(ids2)} nodes ({len(clock_types)} clock "
            f"+ {len(relay_types)} relays) / {len(edges2)} hop edges, "
            f"NTs {relay_info[lab]['nt_types']} ({page2.stat().st_size:,} B)")
    all_relays = {c["relay"] for c in cells}
    if relay_type_all != all_relays:
        cs.fail(f"{len(relay_type_all)} relay types across the pages != "
                f"{len(all_relays)} in the pair routes")

    # ---- the resolved-intermediate network: one all-three page whose relay
    # nodes are the type mapper's classes (the same relay type used in
    # different volumes becomes ONE node).
    snapshot = get_mapper_snapshot()
    if not snapshot.loaded:
        cs.fail(f"type mapper unavailable: {snapshot.load_error}")
    res_page, resolved_block = resolved_relay_page(
        cells, hops, type_color, clock_types, snapshot, FIGURES,
        args.relay_layout, log)
    all_page, all_block = all_paths_page(
        all_cells, hops, type_color, clock_types, snapshot, FIGURES,
        args.pair_layout, log)

    cell_df = pd.DataFrame(cells)
    busiest = cell_df.groupby(["volume", "relay"]).size().reset_index(name="pairs")
    busiest["vol_order"] = busiest["volume"].map(
        {k: i for i, k in enumerate(DATASETS)})
    busiest = (busiest.sort_values(["vol_order", "pairs"],
                                   ascending=[True, False])
               .groupby("volume").head(1))
    busiest_txt = ", ".join(f"{r.volume} {r.relay} ({r.pairs} pairs)"
                            for r in busiest.itertuples())
    manifest = {
        "script": "analysis/79_clock_relay_network.py",
        "operation": "79 — the clock pairs connected only through one NON-clock "
                     "neuron with no direct synapse, conserved in all three "
                     "datasets: the pair network (synapse count, connection "
                     "ratio, adjusted ratio) plus the relay-resolved two-hop "
                     "network with each volume's relay types drawn",
        "stamp": args.stamp,
        "inputs": [str((cs.TABLES / "16_one_interlayer_pairs_fafb_v783.csv")
                       .relative_to(be.PROJECT)),
                   str((cs.TABLES / "16_one_interlayer_shared.csv")
                       .relative_to(be.PROJECT)),
                   str(run_root.relative_to(be.PROJECT)) +
                   " (per-dataset connections_edge.csv for the hop ratios)"],
        "edge_values": "per volume, the strongest one-interlayer path's "
                       "bottleneck: min hop weight (synapses), the weaker hop's "
                       "plain ratio and >=3-conditioned ratio; edge = mean over "
                       "the three volumes",
        "figure": {"path": str(page.relative_to(be.PROJECT)),
                   "nodes": len(ids), "edges": len(net_edges),
                   "edge_hex": EDGE_HEX,
                   "line_style": "dashed",
                   "alpha_bands": [
                       {"label": label,
                        "upper": (None if upper == float("inf") else upper),
                        "alpha": alpha, "edges": bin_counts[label]}
                       for label, upper, alpha in m69.WEIGHT_BINS],
                   "edge_weights": [float(edges["weight"].min()),
                                    float(edges["weight"].max())],
                   "legend": legend_pair},
        "relay_values": "each hop edge = that hop's own type-level >=3 edge "
                        "(weight, plain ratio, >=3-conditioned ratio) from the "
                        "volume's connections_edge.csv, NOT either pair's path "
                        "subset; the hover carries the conserved pair(s) using "
                        "the hop and each path's hop weight",
        "figures_relays": {"clock_types": len(clock_types),
                           "distinct_relay_types": len(relay_type_all),
                           "per_volume": relay_info,
                           "busiest_relay": busiest_txt},
        "figure_resolved_relays": resolved_block,
        "figure_all_conserved_paths": all_block,
        "untyped_routes": untyped_routes,
        "untyped_note": "routes through untyped (bodyId-labelled) relays "
                        "count in the pair sums but have no hop type edge, so "
                        "they are not drawn and do not enter the ratio means",
        "pairs": edges.to_dict("records"),
        "gates": [
            "13 pairs qualify in all three volumes",
            "each pair's every one-interlayer non-clock route exists in every "
            "volume; 77's strongest route is the table's maximum",
            "each route's hop weight never exceeds its type-edge weight and "
            "its derived weaker-hop ratio equals the path table's",
            "hop ratios in [0, 1], adjusted >= plain",
            "the pair page embeds 21 nodes / 13 edges whose value is the "
            "three-volume mean of the per-volume parallel-route sums",
            "each relay page embeds the 13 clock types + the strongest route's "
            "relay per pair (10 per volume) and every hop edge, every hop a "
            "type-level edge of the volume, in the volume hue, with the "
            "three metrics",
            "the pages together name every relay type in the pair routes",
        ],
    }
    bin_txt = " / ".join(f"{label} {bin_counts[label]}"
                         for label, _upper, _alpha in m69.WEIGHT_BINS)
    per_vol_relays = ", ".join(f"{lab} {relay_info[lab]['relay_types']}"
                               for lab in DATASETS)
    untyped_txt = "; ".join(
        f"{r['relay']} {r['synapses']} syn ({r['source']}→{r['target']}, "
        f"{r['volume']})" for r in untyped_routes) or "none"
    relay_nt_txt = "; ".join(
        f"{lab} " + ", ".join(f"{k} {v}" for k, v in
                              relay_info[lab]["nt_types"].items())
        for lab in DATASETS)
    cons_nt_txt = ", ".join(f"{k} {v}"
                            for k, v in all_block["nt_consensus"].items())
    record_md = [
        f"# 79 — the relay network (one non-clock neuron, no direct synapse)  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Which clock type pairs connect only through a single "
        "non-clock relay neuron — no direct synapse at any weight — in **all "
        "three datasets**, and how strong are those relayed connections?",
        "",
        "**Method.** `77`'s per-volume tables give **every** one-interlayer "
        "path through a non-clock relay for each pair (one row per relay "
        "type); a pair enters only if `77` qualifies it in FAFB, male-CNS AND "
        "BANC (13 pairs). Per volume the pair's strength is the **sum over its "
        "parallel relay routes** of each route's bottleneck `min(hop1, hop2)` "
        "— parallel ways add, they are not averaged (user, 2026-10-21). Its "
        "plain/adjusted ratios are the capacity-weighted mean of the routes' "
        "weaker-hop shares (`Σ wᵢrᵢ / Σ wᵢ`). Each edge carries the mean of "
        "those per-volume values over the three volumes. Node fills are the "
        "family's normalized plate-page-1 palette. Five more pages: three draw "
        "the strongest route's relay per pair (one per volume), one resolves "
        "those relays across volumes through DROCAT's type mapper into 18 "
        "classes, and one draws only the routes whose relay class is used in "
        "all three volumes (solid, with the pair page's synapse bands).",
        "",
        f"**Figure 1 (pairs).** `{page.relative_to(be.PROJECT)}` — 21 nodes / "
        f"13 edges; the value is the three-volume mean of the per-volume SUM "
        f"over all parallel relay routes. All edges are `{EDGE_HEX}` with the "
        "contra network's synapse-level opacity bands (1–20 20% / 21–50 40% / "
        f"51–100 75% / >100 100%; edges per band: {bin_txt}) and **DASHED**, "
        "because every edge is an indirect one-interlayer connection. The "
        "Connection Metric offers **Relayed Synapses (Σ routes) / Connection "
        "Ratio / Adj. Ratio**, and the hover lists each volume's relay routes. "
        "The page carries an **edge-arrow legend** (dashed Indirect + the four "
        "strength bands); the SVG button exports the network WITH the legend "
        "and a Legend SVG button downloads it alone — PPT-safe vector arrows "
        "and Arial text, no raster.",
        "",
        "**Figures 2-4 (relays, one per volume).** "
        + ", ".join(f"`{p.relative_to(be.PROJECT)}` ({info['nodes']} nodes / "
                    f"{info['edges']} edges)" for p, info in
                    ((relay_pages[l], relay_info[l]) for l in DATASETS))
        + f" — {len(clock_types)} clock types + the **strongest route's relay "
        f"per pair** ({per_vol_relays}; {len(relay_type_all)} distinct relay "
        "types across the pages), the representative interneuron of each "
        "pair; every parallel route is named in the pair hover and counted "
        "in its summed value. Relay nodes are light gray (#E6E6E6, the "
        "flattened #000000 at alpha 0.1). Edge colour = the presynaptic "
        "neurotransmitter (ACh orange / Glut green / GABA blue / Ser yellow / "
        "DA red / octopamine purple / unclear grey); opacity = the synapse "
        "band (1–20 20% / 21–50 40% / 51–100 75% / >100 100%). NT counts: "
        f"{relay_nt_txt}. Klay's layered flow frames the whole graph. A hop "
        "edge carries the hop's own type-level >=3 weight and both ratios, "
        "and its hover names the conserved pair(s) routed through it with the "
        f"path's hop weight. The busiest relays by pair count: {busiest_txt}. "
        "The page's edge-arrow legend shows this volume's NT colours and the "
        "strength bands; the SVG export carries it and a Legend SVG button "
        "downloads it alone.",
        "",
        "**Figure 5 (resolved intermediates).** "
        f"`{resolved_block['path']}` — {resolved_block['nodes']} nodes "
        f"({len(clock_types)} clock types + {resolved_block['relay_classes']} "
        f"type-mapper classes) / {resolved_block['edges']} hop edges. Each "
        "strongest-route relay is resolved to the other two volumes through "
        "DROCAT's type resolver; a class is labelled with its members' names "
        "in FAFB → MCNS → BANC order and all relay nodes are light gray "
        "(the hover still states the number of volumes using the class; "
        "3 / 6 / 9 classes). "
        f"Only {len(resolved_block['three_volume_pairs'])} pairs use ONE class "
        "in all three volumes: "
        + ", ".join(f"`{p}`" for p in resolved_block["three_volume_pairs"])
        + ". The class hover lists the per-dataset names; the edge hover lists "
        "each volume's relay and hop values. `cM08c / MeVC20` resolves through "
        "a valid split (MeVC20/MeVC24) and a BANC↔MCNS conflict — disclosed. "
        "The edge-arrow legend has one solid Resolved relay hop sample; the "
        "SVG export carries it and a Legend SVG button downloads it alone.",
        "",
        "**Figure 6 (all conserved paths).** "
        f"`{all_block['path']}` — ONLY the routes whose resolved relay class "
        "is used by the SAME pair in all three volumes: "
        f"{all_block['routes_drawn']} pair-class routes over "
        f"{all_block['relay_classes']} type-mapper classes / "
        f"{all_block['nodes']} nodes / {all_block['edges']} hop edges. "
        "Edges are SOLID and coloured by the presynaptic neurotransmitter "
        f"(consensus; counts: {cons_nt_txt}); opacity follows the pair page's "
        "synapse bands (1–20 20% / 21–50 40% / 51–100 75% / >100 100%; counts "
        + " / ".join(f"{b['label']} {b['edges']}"
                    for b in all_block["alpha_bands"])
        + ") with band chips. The colour is applied when at least TWO "
        "datasets agree on a known NT; `mixed` means no two agree (or only "
        "one volume is annotated) and is drawn grey — mostly BANC's "
        "dopamine/glutamate labels on relays FAFB and MCNS call "
        "cholinergic/glutamatergic. The hover lists each volume's NT. Relay "
        "nodes are light gray (#E6E6E6, the flattened #000000 at alpha 0.1) "
        "and display their alternative names in parentheses on ONE line "
        "(e.g. CB2443(SLP316), cM08c(MeVC20)); the node ids keep the "
        "slash form. The edge-arrow legend shows the NT consensus colours "
        "(ACh/Glut/mixed) and the strength bands; the SVG export carries it "
        "and a Legend SVG button downloads it alone.",
        "",
        "**Mapper.** "
        f"`{resolved_block['mapper'].get('source')}` "
        f"(version `{resolved_block['mapper'].get('version')}`); resolution "
        "statuses over the 60 directed lookups: "
        + ", ".join(f"{k} {v}" for k, v in
                    resolved_block["resolution_statuses"].items()) + ".",
        "",
        "**The 13 pairs.** " + "; ".join(
            f"`{r.source}→{r.target}` (Σ {r.weight:.1f} syn over "
            f"{r.routes_fafb}/{r.routes_mcns}/{r.routes_banc} routes; strongest "
            f"via {r.relay_fafb}/{r.relay_mcns}/{r.relay_banc})"
            for r in edges.itertuples()) + ".",
        "",
        "**Basis.** A route's hop weights are the realized bodyId-path mass; "
        "its weaker-hop plain/adjusted shares are that hop's type-edge shares "
        "scaled by `w_path / w_edge` (77 gates the equality). Routes through "
        "untyped bodyId-labelled relays — "
        f"{untyped_txt} — count in the pair sums but are not drawn and do not "
        "enter the ratio means, because their hops have no type-edge row. The "
        "relay pages' hop edges use that same type-level table, so a hop "
        "shared by two pairs is one biological connection with one value.",
    ]
    record = cs.write_record(f"{be.PRODUCER}-clock-relay-network-{args.stamp}",
                             manifest, record_md_lines=record_md)
    log(f"[79] record: {record}")
    log("[79] ALL GATES GREEN")


if __name__ == "__main__":
    main()
