#!/usr/bin/env python
"""171 — photo→descending top-2000, shared top-3 full-path network.

Strategy (user, 2026-11-01):
    typed lane, top-2000 per source→DN-family pair; then keep the **shared
    top-3** per pair and build the all-node network with BANC support.

Exact FAFB+MCNS full-path shared is 0 at top-1000; top-2000 may add more
DN families/paths but not necessarily exact full-path matches.  This script
therefore selects:
    * exact shared paths top-3 per (source, DN family) when non-empty;
    * otherwise shared **clock backbones** top-3 per (source, DN family),
      ranked by the weaker volume's strongest path, and renders the union of
      both volumes' paths over the selected backbones.

All relay nodes are included.  Solid/dashed = BANC direct support at >=3
synapses; edge and node hover carry FAFB/MCNS/BANC values.

Outputs
    data/clock-paths-32types/photo-to-descending/2k/
      tables/shared_{,backbone_}top3_full_paths_{paths,edges,nodes}.csv
      figures/photo-to-descending_2k_clock-including_shared-top3_full-paths.html
      README.md
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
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
m170 = _load("m170", "170_photo_to_descending_shared_full_paths.py")

THRESHOLD = 0.01


def log(*a):
    print("[171]", *a, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="2k")
    ap.add_argument("--top-per-pair", type=int, default=3)
    ap.add_argument("--force-backbone", action="store_true")
    args = ap.parse_args()
    tag = args.tag
    topn = int(args.top_per_pair)
    root = cs32.PROCESSED_RUNS / f"photo_to_descending_{tag}_v1"
    m166.PRODUCTION = root / "production" / "family"
    lane = cs32.CLOCK_PATHS / "photo-to-descending" / tag
    tables = lane / "tables"
    figs = lane / "figures"
    tables.mkdir(parents=True, exist_ok=True)
    figs.mkdir(parents=True, exist_ok=True)
    f = m166.load_prod("FAFB")
    m = m166.load_prod("MCNS")
    fci = f[f.clock_including].copy()
    mci = m[m.clock_including].copy()
    for d in (fci, mci):
        d["backbone"] = (d.source + "|" + d.clock_sequence.fillna("")
                         + "|" + d.dn_family)
    exact = sorted(set(fci.path) & set(mci.path))
    if exact and not args.force_backbone:
        rows = []
        for p in exact:
            fr = fci[fci.path == p].iloc[0]
            mr = mci[mci.path == p].iloc[0]
            rows.append({
                "path": p, "source": fr.source,
                "dn_family": fr.dn_family,
                "strength": min(float(fr.min_ratio_adj),
                                float(mr.min_ratio_adj)),
            })
        rank = pd.DataFrame(rows).sort_values(
            ["source", "dn_family", "strength"],
            ascending=[True, True, False])
        selected = rank.groupby(["source", "dn_family"]).head(topn)
        paths = sorted(selected.path)
        mode = "exact"
        note_unit = (f"exact FAFB+MCNS shared clock-including full paths; "
                     f"top-{topn} per source→DN-family pair: {len(paths):,}")
    else:
        keys = set(fci.backbone) & set(mci.backbone)
        rows = []
        for k in keys:
            fs = fci[fci.backbone == k]
            ms = mci[mci.backbone == k]
            if fs.empty or ms.empty:
                continue
            rows.append({
                "backbone": k, "source": fs.source.iloc[0],
                "dn_family": fs.dn_family.iloc[0],
                "strength": min(float(fs.min_ratio_adj.max()),
                                float(ms.min_ratio_adj.max())),
                "f_paths": len(fs), "m_paths": len(ms),
            })
        rank = pd.DataFrame(rows).sort_values(
            ["source", "dn_family", "strength", "f_paths", "m_paths"],
            ascending=[True, True, False, False, False])
        selected = rank.groupby(["source", "dn_family"]).head(topn)
        keys_sel = set(selected.backbone)
        ff = fci[fci.backbone.isin(keys_sel)]
        mf = mci[mci.backbone.isin(keys_sel)]
        paths = sorted(set(ff.path) | set(mf.path))
        mode = "backbone"
        note_unit = (
            "exact FAFB+MCNS full-path shared set empty; shared clock "
            f"backbones top-{topn} per source→DN-family pair: "
            f"{len(keys_sel):,} backbones / {len(paths):,} paths. "
            "Non-clock relays differ; edge hover gives FAFB/MCNS/BANC.")
    log(f"{mode}: selected {len(selected):,} units; paths {len(paths):,}")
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
    edges = m170._edge_rows(paths, by_path, direct)
    mapper = m89.get_mapper_snapshot().mapper
    names = m166.node_names(
        set(edges.source) | set(edges.target), by_path, mapper,
        m170.CLOCK | m170.PHOTO | set(path_df.dn_family))
    palette = cs32.normalized_clock_colors()
    dn_labels = set(path_df.dn_family)
    node_rows = []
    for n in sorted(set(edges.source) | set(edges.target)):
        if n in m170.PHOTO:
            role, color = "source", m166.SOURCE_COLOR
        elif n in dn_labels:
            role, color = "target", m166.TARGET_COLOR
        elif n in m170.CLOCK:
            role, color = "relay", palette.get(n, m86.RELAY_COLOR)
        else:
            role, color = "relay", m86.RELAY_COLOR
        paths_n = [p for p in paths if n in p.split("->")]
        inc = edges[(edges.source == n) | (edges.target == n)]
        supp = inc[inc.banc_direct_support]
        nm = names.get(n, {})
        fafb_name = nm.get("name_FAFB") or n
        mcns_name = nm.get("name_MCNS") or n
        info = {
            "FAFB": f"paths: {len(paths_n)}; name: {fafb_name}",
            "MCNS": f"paths: {len(paths_n)}; name: {mcns_name}",
            "BANC": (f"direct edges: {len(supp)} / "
                     f"{supp.banc_direct_weight.sum():g} wt"
                     if len(supp) else "absent"),
        }
        node_rows.append({
            "node": n, "role": role, "color": color, "figure": True,
            "label": nm.get("label") or n, "name_FAFB": fafb_name,
            "name_MCNS": mcns_name, "name_BANC": nm.get("name_BANC") or n,
            "dataset_info": json.dumps(info, sort_keys=True),
            "n_edges": len(inc),
            "supported_edges": int(inc.banc_direct_support.sum()),
            "absent_edges": int((~inc.banc_direct_support).sum()),
        })
    nodes = pd.DataFrame(node_rows)
    role_map = dict(zip(nodes.node, nodes.role))
    edges["source_group"] = edges.source.map(role_map).fillna("intermediate")
    edges["target_group"] = edges.target.map(role_map).fillna("intermediate")
    labels = m170._edge_labels(edges)
    prefix = "shared" if mode == "exact" else "shared-backbone"
    out_html = figs / (f"photo-to-descending_{tag}_clock-including_"
                       f"{prefix}_top{topn}_full-paths.html")
    m86.apply_nt_palette()
    m86.CLOCK = set(m170.CLOCK)
    m86.clock_color_map = lambda: cs32.normalized_clock_colors()
    m86.set_alpha_rules(THRESHOLD)
    m86.render_network(
        edges, nodes, labels,
        {"all3": set(), "shared_fig": {"FAFB+MCNS": set(paths)},
         "shared_all": {"FAFB+MCNS": set(paths)},
         "selected_all": set(paths), "selected_fig": set(paths)},
        out_html, "support", base_filename=out_html.stem,
        note_override=(
            f"top-2000 per source→DN-family pair, shared top-{topn} per "
            f"pair; {note_unit}. Every relay node is included; solid = "
            "BANC direct support at >=3 synapses; dashed = absent. Edge "
            "hover carries FAFB/MCNS weight/ratio/adj/NT and BANC direct; "
            "node hover carries FAFB/MCNS names/path counts and BANC direct."),
        metric_label="Synapses (FAFB/MCNS mean)",
        unknown_nt_label="No NT consensus",
        network_layout="cose-bilkent", layout_randomize=True,
        group_colors={"BANC supported": "#6B7280",
                      "Shared (BANC absent)": "#6B7280"},
        out_dir=figs)
    stem = f"shared_{'backbone_' if mode == 'backbone' else ''}top{topn}_full_paths"
    path_df.to_csv(tables / f"{stem}_paths.csv", index=False)
    edges.to_csv(tables / f"{stem}_edges.csv", index=False)
    nodes.to_csv(tables / f"{stem}_nodes.csv", index=False)
    readme = [
        f"# photo-to-descending {tag}: top-2000, shared top-{topn}",
        "",
        f"- Mode: **{mode}**.",
        f"- Selected units: **{len(selected):,}**; paths: **{len(paths):,}**; "
        f"edges: **{len(edges):,}**; nodes: **{len(nodes):,}**; "
        f"BANC-supported edges: **{int(edges.banc_direct_support.sum()):,}**.",
        f"- Families: {', '.join(sorted(dn_labels))}.",
        "- Solid/dashed = BANC direct support at >=3 synapses.",
        "- Edge hover: FAFB/MCNS weight/ratio/adj/NT, path counts, BANC direct.",
        "- Node hover: FAFB/MCNS names/path counts, BANC direct support.",
        "",
        note_unit,
        "",
    ]
    (lane / "README.md").write_text("\n".join(readme))
    log(f"{prefix}: paths {len(paths):,} / edges {len(edges):,} / "
        f"nodes {len(nodes):,}; BANC-supported "
        f"{int(edges.banc_direct_support.sum()):,}; families {sorted(dn_labels)}")


if __name__ == "__main__":
    main()
