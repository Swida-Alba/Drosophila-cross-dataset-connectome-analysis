#!/usr/bin/env python
"""173 — exact-DN-type top-3 shared network for the DNd pilot.

Reads the `172` DNd pilot productions (top-2000 per source→exact-DN-type
pair), selects the shared top-3 per `(source, exact DN type)` — exact full
paths when present, otherwise shared clock backbones — and renders the full
union topology with all relay nodes, BANC direct support and three-dataset
hover.

Outputs
    data/clock-paths-32types/photo-to-descending/2k_dnd/
      tables/shared_{,backbone_}top3_full_paths_{paths,edges,nodes}.csv
      figures/photo-to-descending_2k_dnd_clock-including_shared-backbone_top3_full-paths.html
      README.md
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from collections import Counter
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

ROOT = cs32.PROCESSED_RUNS / "photo_to_descending_2k_v1" / "pilot_dnd"
LANE = cs32.CLOCK_PATHS / "photo-to-descending" / "2k_dnd"
ALL_TYPES = False
TABLES = LANE / "tables"
FIGS = LANE / "figures"
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0"}
TOPN = 3
THRESHOLD = 0.01


def log(*a):
    print("[173]", *a, flush=True)


def load_types(lab):
    path = (ROOT / "production" / "type" / SAFES[lab]
            if ALL_TYPES else ROOT / "production" / SAFES[lab])
    path = path / "route_paths_type.csv"
    if not path.is_file():
        cs32.fail(f"missing pilot production: {path}")
    d = pd.read_csv(path, dtype={"path": str})
    nt_map = cs32.live_nt_map()
    rows = []
    for r in d.itertuples(index=False):
        toks = str(r.path).split("->")
        target = toks[-1]
        rows.append({
            "path": r.path, "native_path": r.path,
            "source": toks[0], "target": target,
            "dn_type": target, "dn_family": target.split("::")[0],
            "n_hops": len(toks) - 1,
            "weights": m166._json_list(r.weights),
            "ratios": m166._json_list(r.ratios),
            "ratios_adj": m166._json_list(r.ratios_adj),
            "nt_types": [m89.normalise_nt(x, nt_map)
                         for x in m166._json_list(r.nt_types)],
            "min_ratio_adj": float(r.min_ratio_adj),
            "min_weight": float(r.min_weight),
        })
    out = pd.DataFrame(rows)
    info = out.path.apply(m166.path_clock_info)
    out = pd.concat([out, pd.DataFrame(list(info))], axis=1)
    out["passes_3pct"] = out.min_ratio_adj > 0.03
    out["passes_5pct"] = out.min_ratio_adj > 0.05
    return out.drop_duplicates("path").reset_index(drop=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", default="pilot_dnd")
    ap.add_argument("--tag", default="2k_dnd")
    ap.add_argument("--all-types", action="store_true")
    args = ap.parse_args()
    global ROOT, LANE, TABLES, FIGS, ALL_TYPES
    ALL_TYPES = bool(args.all_types)
    if ALL_TYPES:
        ROOT = cs32.PROCESSED_RUNS / "photo_to_descending_2k_v1"
    else:
        ROOT = cs32.PROCESSED_RUNS / "photo_to_descending_2k_v1" / args.pilot
    LANE = cs32.CLOCK_PATHS / "photo-to-descending" / args.tag
    TABLES = LANE / "tables"
    FIGS = LANE / "figures"
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    f = load_types("FAFB")
    m = load_types("MCNS")
    fci = f[f.clock_including].copy()
    mci = m[m.clock_including].copy()
    for d in (fci, mci):
        d["backbone"] = (d.source + "|" + d.clock_sequence.fillna("")
                         + "|" + d.dn_type)
    exact = sorted(set(fci.path) & set(mci.path))
    if exact:
        rows = []
        for p in exact:
            fr = fci[fci.path == p].iloc[0]
            mr = mci[mci.path == p].iloc[0]
            rows.append({"path": p, "source": fr.source,
                         "dn_type": fr.dn_type,
                         "strength": min(float(fr.min_ratio_adj),
                                         float(mr.min_ratio_adj))})
        rank = pd.DataFrame(rows).sort_values(
            ["source", "dn_type", "strength"],
            ascending=[True, True, False])
        selected = rank.groupby(["source", "dn_type"]).head(TOPN)
        paths = sorted(selected.path)
        mode = "exact"
        unit = (f"exact shared full paths, top-{TOPN} per "
                f"source→DN-type pair: {len(paths):,}")
    else:
        keys = set(fci.backbone) & set(mci.backbone)
        rows = []
        for k in keys:
            fs = fci[fci.backbone == k]
            ms = mci[mci.backbone == k]
            if fs.empty or ms.empty:
                continue
            rows.append({"backbone": k, "source": fs.source.iloc[0],
                         "dn_type": fs.dn_type.iloc[0],
                         "strength": min(float(fs.min_ratio_adj.max()),
                                         float(ms.min_ratio_adj.max())),
                         "f_paths": len(fs), "m_paths": len(ms)})
        rank = pd.DataFrame(rows).sort_values(
            ["source", "dn_type", "strength", "f_paths", "m_paths"],
            ascending=[True, True, False, False, False])
        selected = rank.groupby(["source", "dn_type"]).head(TOPN)
        keys_sel = set(selected.backbone)
        ff = fci[fci.backbone.isin(keys_sel)]
        mf = mci[mci.backbone.isin(keys_sel)]
        paths = sorted(set(ff.path) | set(mf.path))
        mode = "backbone"
        unit = ("exact full-path shared empty; shared clock backbones "
                f"top-{TOPN} per source→DN-type pair: {len(keys_sel):,} "
                f"backbones / {len(paths):,} paths")
    log(f"{mode}: selected {len(selected):,}; paths {len(paths):,}")
    by_path = {lab: frames.drop_duplicates("path").set_index("path")
               for lab, frames in (("FAFB", f), ("MCNS", m))}
    pf = f.set_index("path")
    pm = m.set_index("path")
    rows = []
    for p in paths:
        fr = pf.loc[p] if p in pf.index else None
        mr = pm.loc[p] if p in pm.index else None
        if isinstance(fr, pd.DataFrame):
            fr = fr.iloc[0]
        if isinstance(mr, pd.DataFrame):
            mr = mr.iloc[0]
        r = fr if fr is not None else mr
        holders = []
        if fr is not None:
            holders.append("FAFB")
        if mr is not None:
            holders.append("MCNS")
        rows.append({"path": p, "source": r.source, "dn_type": r.dn_type,
                     "dn_family": r.dn_family,
                     "clock_sequence": r.clock_sequence,
                     "support_volumes": "+".join(holders),
                     "min_ratio_adj_FAFB": (float(fr.min_ratio_adj)
                                            if fr is not None else None),
                     "min_ratio_adj_MCNS": (float(mr.min_ratio_adj)
                                            if mr is not None else None)})
    path_df = pd.DataFrame(rows)
    direct = m166.direct_support(path_df)
    edges = m170._edge_rows(paths, by_path, direct)
    mapper = m89.get_mapper_snapshot().mapper
    names = m166.node_names(
        set(edges.source) | set(edges.target), by_path, mapper,
        m170.CLOCK | m170.PHOTO | set(path_df.dn_type))
    palette = cs32.normalized_clock_colors()
    dn_labels = set(path_df.dn_type)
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
        info = {
            "FAFB": f"paths: {len(paths_n)}; name: {nm.get('name_FAFB') or n}",
            "MCNS": f"paths: {len(paths_n)}; name: {nm.get('name_MCNS') or n}",
            "BANC": (f"direct edges: {len(supp)} / "
                     f"{supp.banc_direct_weight.sum():g} wt"
                     if len(supp) else "absent"),
        }
        node_rows.append({
            "node": n, "role": role, "color": color, "figure": True,
            "label": nm.get("label") or n,
            "name_FAFB": nm.get("name_FAFB") or n,
            "name_MCNS": nm.get("name_MCNS") or n,
            "name_BANC": nm.get("name_BANC") or n,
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
    out_html = FIGS / (f"photo-to-descending_{args.tag}_clock-including_"
                       f"{prefix}_top{TOPN}_full-paths.html")
    # all-type top-3 can exceed m86's 10k edge page cap; raise it so no
    # selected path is silently dropped.
    _orig_vp = m86.VisualizePath

    def _vp(*args, **kwargs):
        kwargs["edgeN_limit"] = 200000
        return _orig_vp(*args, **kwargs)

    m86.VisualizePath = _vp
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
            f"{args.tag} exact-type pilot; top-2000 per source→DN-type pair; "
            f"shared top-{TOPN} per pair; {unit}. Every relay node is "
            "included; solid = BANC direct support at >=3 synapses; dashed "
            "= absent. Edge hover carries FAFB/MCNS weight/ratio/adj/NT and "
            "BANC direct; node hover carries FAFB/MCNS names/path counts and "
            "BANC direct."),
        metric_label="Synapses (FAFB/MCNS mean)",
        unknown_nt_label="No NT consensus",
        network_layout="cose-bilkent", layout_randomize=True,
        group_colors={"BANC supported": "#6B7280",
                      "Shared (BANC absent)": "#6B7280"},
        out_dir=FIGS)
    stem = f"shared_{'backbone_' if mode == 'backbone' else ''}top{TOPN}_full_paths"
    path_df.to_csv(TABLES / f"{stem}_paths.csv", index=False)
    edges.to_csv(TABLES / f"{stem}_edges.csv", index=False)
    nodes.to_csv(TABLES / f"{stem}_nodes.csv", index=False)
    (LANE / "README.md").write_text("\n".join([
        f"# photo-to-descending — {args.tag} exact-type pilot",
        "",
        f"- Mode: **{mode}**; top-2000 per source→DN-type pair; shared "
        f"top-{TOPN} per pair.",
        f"- Paths **{len(paths):,}** / edges **{len(edges):,}** / nodes "
        f"**{len(nodes):,}** / BANC-supported **{int(edges.banc_direct_support.sum()):,}**.",
        f"- DN types: {', '.join(sorted(dn_labels))}.",
        "- Solid/dashed = BANC direct at >=3; hover carries FAFB/MCNS/BANC.",
        "",
        unit,
        "",
    ]))
    log(f"paths {len(paths):,} / edges {len(edges):,} / nodes {len(nodes):,}; "
        f"BANC {int(edges.banc_direct_support.sum())}; types {sorted(dn_labels)}")


if __name__ == "__main__":
    main()
