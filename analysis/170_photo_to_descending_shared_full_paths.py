#!/usr/bin/env python
"""170 — FAFB+MCNS shared clock-including full-path network (32-type lane).

The exact FAFB+MCNS full-path shared set is empty for photo→descending at
1 %: the non-clock relays differ between volumes.  The path-level shared
unit is therefore the **clock backbone**:

    same source | same ordered clock sequence | same DN family

For each shared backbone the page renders the UNION of its FAFB and MCNS
paths, with every relay node and every hop.  Edge line style is BANC direct
support at >=3 synapses (solid) / absent (dashed); edge hover carries
FAFB and MCNS weight/ratio/adj/NT plus BANC direct support, and node hover
carries FAFB/MCNS names/path counts plus BANC direct support.

Outputs
    data/clock-paths-32types/photo-to-descending/1pct/
      tables/shared_backbone_full_paths_{paths,edges,nodes}.csv
      figures/photo-to-descending_1pct_clock-including_shared-backbone_full-paths.html
"""
from __future__ import annotations

import importlib.util
import json
import sys
from collections import Counter, defaultdict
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

LANE = cs32.CLOCK_PATHS / "photo-to-descending" / "1pct"
TABLES = LANE / "tables"
FIGS = LANE / "figures"
CLOCK = set(cs32.CLOCK_TYPES)
PHOTO = {"R7", "R8", "R1-6", "HBeyelet"}
THRESHOLD = 0.01


def log(*a):
    print("[170]", *a, flush=True)


def _edge_rows(paths, by_path, direct):
    canon, vis = direct
    rec = defaultdict(lambda: {
        "paths": set(), "nf": 0, "nm": 0,
        "lab": defaultdict(lambda: {"w": 0.0, "r": 0.0, "a": 0.0,
                                    "nt": Counter()})})
    for p in paths:
        toks = p.split("->")
        for i, e in enumerate(zip(toks, toks[1:])):
            x = rec[e]
            x["paths"].add(p)
            for lab in ("FAFB", "MCNS"):
                if p not in by_path[lab].index:
                    continue
                r = by_path[lab].loc[p]
                if isinstance(r, pd.DataFrame):
                    r = r.iloc[0]
                x["nf" if lab == "FAFB" else "nm"] += 1
                z = x["lab"][lab]
                z["w"] += float(r.weights[i])
                z["r"] += float(r.ratios[i])
                z["a"] += float(r.ratios_adj[i])
                if r.nt_types[i]:
                    z["nt"][r.nt_types[i]] += 1
    rows = []
    for e, x in sorted(rec.items()):
        d = vis.get(e) if e[0] in m166.m113.VISUAL_LABELS else canon.get(e)
        supported = (d is not None
                     and e[0] not in m166.m113.VISUAL_SOURCES)
        votes = {}
        for lab in ("FAFB", "MCNS"):
            c = x["lab"][lab]["nt"]
            votes[lab] = c.most_common(1)[0][0] if c else None
        known = [v for v in votes.values() if v]
        if len(known) == 2 and known[0] == known[1]:
            consensus = known[0]
        elif len(known) == 1:
            consensus = known[0]
        else:
            consensus = None
        nf, nm = x["nf"], x["nm"]
        rf = x["lab"]["FAFB"]["r"] / nf if nf else None
        rm = x["lab"]["MCNS"]["r"] / nm if nm else None
        wf = x["lab"]["FAFB"]["w"] / nf if nf else None
        wm = x["lab"]["MCNS"]["w"] / nm if nm else None
        af = x["lab"]["FAFB"]["a"] / nf if nf else None
        am = x["lab"]["MCNS"]["a"] / nm if nm else None
        vals = [v for v in (rf, rm) if v is not None]
        weights = [v for v in (wf, wm) if v is not None]
        nt = d.get("banc_direct_nt") if d else None
        rows.append({
            "source": e[0], "target": e[1],
            "weight": sum(weights) / len(weights) if weights else 0,
            "ratio": sum(vals) / len(vals) if vals else 0,
            "ratio_adj": sum(vals) / len(vals) if vals else 0,
            "nt_type": consensus or nt or "unknown",
            "nt_consensus": consensus or "",
            "nt_agreement": (f"{len(known)}/{2 if nf and nm else 1}"
                             if consensus else "0/2"),
            "nt_votes": "; ".join(
                f"{lab} {votes[lab] or 'no call'}"
                for lab in ("FAFB", "MCNS")),
            "weight_FAFB": wf if wf is not None else float("nan"),
            "ratio_FAFB": rf if rf is not None else float("nan"),
            "adj_FAFB": af if af is not None else float("nan"),
            "nt_FAFB": votes.get("FAFB") or "",
            "weight_MCNS": wm if wm is not None else float("nan"),
            "ratio_MCNS": rm if rm is not None else float("nan"),
            "adj_MCNS": am if am is not None else float("nan"),
            "nt_MCNS": votes.get("MCNS") or "",
            "n_shared_paths": len(x["paths"]),
            "n_FAFB_paths": nf, "n_MCNS_paths": nm,
            "is_visual_first": False,
            "intra_clock": e[0] in CLOCK and e[1] in CLOCK,
            "banc_direct_support": supported,
            "banc_direct_weight": (float(d["banc_direct_weight"])
                                   if d else None),
            "banc_direct_n_edges": (int(d["banc_direct_n_edges"])
                                    if d else None),
            "banc_direct_weight_max": (float(d["banc_direct_weight_max"])
                                       if d else None),
            "banc_direct_nt": nt,
            "banc_direct_ratio": (d.get("banc_direct_ratio") if d else None),
            "banc_direct_adj": (d.get("banc_direct_adj") if d else None),
        })
    edges = pd.DataFrame(rows)
    edges["class"] = ["supported" if x else "absent"
                      for x in edges.banc_direct_support]
    edges["edge_group"] = ["BANC supported" if x else "Shared (BANC absent)"
                           for x in edges.banc_direct_support]
    edges["line_style"] = ["solid" if x else "dashed"
                           for x in edges.banc_direct_support]
    return m86.add_adj_alpha(edges)


def _edge_labels(edges):
    out = {}
    for r in edges.itertuples(index=False):
        def lab(w, ra, ad):
            if w is None or pd.isna(w):
                return "absent"
            return f"{float(w):g} wt / {float(ra):.5g} ratio / {float(ad):.5g} adj"
        w = r.banc_direct_weight
        if w is None or not pd.notna(w):
            banc = "absent"
        else:
            ratio = r.banc_direct_ratio
            adj = r.banc_direct_adj
            banc = (f"{float(w):g} wt / "
                    f"{float(ratio):.5g} ratio / {float(adj):.5g} adj"
                    if (ratio is not None and pd.notna(ratio)
                        and adj is not None and pd.notna(adj))
                    else f"{float(w):g} wt / NA ratio / NA adj")
        out[(r.source, r.target)] = {
            "FAFB": lab(r.weight_FAFB, r.ratio_FAFB, r.adj_FAFB),
            "MCNS": lab(r.weight_MCNS, r.ratio_MCNS, r.adj_MCNS),
            "BANC direct": banc,
            "NT": r.nt_votes,
            "FAFB paths": int(r.n_FAFB_paths),
            "MCNS paths": int(r.n_MCNS_paths),
        }
    return out


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    f = m166.load_prod("FAFB")
    m = m166.load_prod("MCNS")
    fci = f[f.clock_including].copy()
    mci = m[m.clock_including].copy()
    for d in (fci, mci):
        d["backbone"] = (d.source + "|" + d.clock_sequence.fillna("")
                         + "|" + d.dn_family)
    exact = sorted(set(fci.path) & set(mci.path))
    if exact:
        mode = "exact"
        paths = exact
        note_unit = f"exact FAFB+MCNS shared clock-including full paths: {len(exact):,}"
    else:
        keys = set(fci.backbone) & set(mci.backbone)
        if not keys:
            cs32.fail("no exact shared path and no shared clock backbone")
        ff = fci[fci.backbone.isin(keys)]
        mf = mci[mci.backbone.isin(keys)]
        paths = sorted(set(ff.path) | set(mf.path))
        mode = "backbone"
        note_unit = (
            "exact FAFB+MCNS full-path shared set empty; this page shows the "
            f"UNION of FAFB/MCNS paths over {len(keys):,} shared clock "
            f"backbones (same source, ordered clock sequence, DN family): "
            f"{len(paths):,} paths. Non-clock relays differ between volumes; "
            "edge hover gives FAFB/MCNS/BANC.")
    log(f"{mode}: paths {len(paths):,}")
    by_path = {lab: frames.drop_duplicates("path").set_index("path")
               for lab, frames in (("FAFB", f), ("MCNS", m))}
    path_f = f.set_index("path")
    path_m = m.set_index("path")
    path_rows = []
    for p in paths:
        fr = path_f.loc[p] if p in path_f.index else None
        mr = path_m.loc[p] if p in path_m.index else None
        if isinstance(fr, pd.DataFrame):
            fr = fr.iloc[0]
        if isinstance(mr, pd.DataFrame):
            mr = mr.iloc[0]
        row = fr if fr is not None else mr
        holders = []
        if fr is not None:
            holders.append("FAFB")
        if mr is not None:
            holders.append("MCNS")
        path_rows.append({
            "path": p, "source": row.source, "dn_family": row.dn_family,
            "clock_sequence": row.clock_sequence,
            "backbone": row.source + "|" + str(row.clock_sequence) + "|"
                        + row.dn_family,
            "support_volumes": "+".join(holders),
            "min_ratio_adj_FAFB": (float(fr.min_ratio_adj)
                                   if fr is not None else None),
            "min_ratio_adj_MCNS": (float(mr.min_ratio_adj)
                                   if mr is not None else None),
        })
    path_df = pd.DataFrame(path_rows)
    direct = m166.direct_support(path_df)
    edges = _edge_rows(paths, by_path, direct)
    mapper = m89.get_mapper_snapshot().mapper
    names = m166.node_names(
        set(edges.source) | set(edges.target), by_path, mapper,
        CLOCK | PHOTO | set(path_df.dn_family))
    palette = cs32.normalized_clock_colors()
    dn_labels = set(path_df.dn_family)
    node_rows = []
    for n in sorted(set(edges.source) | set(edges.target)):
        if n in PHOTO:
            role, color = "source", m166.SOURCE_COLOR
        elif n in dn_labels:
            role, color = "target", m166.TARGET_COLOR
        elif n in CLOCK:
            role, color = "relay", palette.get(n, m86.RELAY_COLOR)
        else:
            role, color = "relay", m86.RELAY_COLOR
        paths_n = [p for p in paths if n in p.split("->")]
        inc = edges[(edges.source == n) | (edges.target == n)]
        supp = inc[inc.banc_direct_support]
        nm = names.get(n, {})
        fafb_name = nm.get("name_FAFB") or n
        mcns_name = nm.get("name_MCNS") or n
        banc_name = nm.get("name_BANC") or n
        info = {
            "FAFB": f"paths: {len(paths_n)}; name: {fafb_name}",
            "MCNS": f"paths: {len(paths_n)}; name: {mcns_name}",
            "BANC": (f"direct edges: {len(supp)} / {supp.banc_direct_weight.sum():g} wt"
                     if len(supp) else "absent"),
        }
        node_rows.append({
            "node": n, "role": role, "color": color, "figure": True,
            "label": nm.get("label") or n,
            "name_FAFB": fafb_name,
            "name_MCNS": mcns_name,
            "name_BANC": banc_name,
            "dataset_info": json.dumps(info, sort_keys=True),
            "n_edges": len(inc),
            "supported_edges": int(inc.banc_direct_support.sum()),
            "absent_edges": int((~inc.banc_direct_support).sum()),
        })
    nodes = pd.DataFrame(node_rows)
    role_map = dict(zip(nodes.node, nodes.role))
    edges["source_group"] = edges.source.map(role_map).fillna("intermediate")
    edges["target_group"] = edges.target.map(role_map).fillna("intermediate")
    labels = _edge_labels(edges)
    out_html = FIGS / ("photo-to-descending_1pct_clock-including_"
                       "shared-backbone_full-paths.html")
    m86.apply_nt_palette()
    m86.CLOCK = set(CLOCK)
    m86.clock_color_map = lambda: cs32.normalized_clock_colors()
    m86.set_alpha_rules(THRESHOLD)
    m86.render_network(
        edges, nodes, labels,
        {"all3": set(), "shared_fig": {"FAFB+MCNS": set(paths)},
         "shared_all": {"FAFB+MCNS": set(paths)},
         "selected_all": set(paths), "selected_fig": set(paths)},
        out_html, "support", base_filename=out_html.stem,
        note_override=(
            note_unit + " Every relay node is included; no bridge collapsing. "
            "Solid = BANC direct edge support at >=3 synapses; dashed = "
            "absent. Node hover carries FAFB/MCNS names/path counts and "
            "BANC direct support."),
        metric_label="Synapses (FAFB/MCNS mean)",
        unknown_nt_label="No NT consensus",
        network_layout="cose-bilkent", layout_randomize=True,
        group_colors={"BANC supported": "#6B7280",
                      "Shared (BANC absent)": "#6B7280"},
        out_dir=FIGS)
    path_df.to_csv(TABLES / "shared_backbone_full_paths_paths.csv", index=False)
    edges.to_csv(TABLES / "shared_backbone_full_paths_edges.csv", index=False)
    nodes.to_csv(TABLES / "shared_backbone_full_paths_nodes.csv", index=False)
    log(f"paths {len(paths):,} / edges {len(edges):,} / nodes {len(nodes):,}; "
        f"supported {int(edges.banc_direct_support.sum())}")


if __name__ == "__main__":
    main()
