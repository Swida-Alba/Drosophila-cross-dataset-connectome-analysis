#!/usr/bin/env python
"""151 — FMshared one-interlayer network at the 1 % path adjusted-ratio gate.

Question
    Which exact FAFB+MCNS shared one-interlayer paths survive a **path
    adjusted-ratio > 1 %** gate, and what network do they form with BANC
    direct-edge support?

Method
    `77`'s Complete-Paths run (`path_mode='all'`, `max_interlayer=1`,
    standard >=3, source = target = the 685 clock bodyIds) stores every
    path's `min_ratio_adj` in the per-pair `*_allpaths_type.csv` files. A
    path is kept when that path-level ratio clears **>1 % in both FAFB and
    MCNS**; relays are mapped through the same type-mapper classes as
    `149`, and an exact shared path is the same
    `(source clock type, resolved relay class, target clock type)` in both
    volumes. BANC support is a direct type edge at >=3 synapses from
    DROCAT's direct connection fetch (direction-aware), not BANC pathfinding.

    Clock-paths visual grammar (§4/§5a of `data/clock-paths/CRITERIA.md`):
    edge hue = FAFB+MCNS transmitter consensus, line style = BANC support
    (solid = supported, dashed = FM shared), and edge opacity = the **mean
    adjusted-ratio** band: 1–5 % 0.3, 5–10 % 0.6, >10 % 1.0.

Outputs
    `data/clock-network-32types/FMshared_BANCsupported/adj1pct/`
      clock_one_interlayer_FMshared_adj1pct_network.html
      tables/16_adj1pct_{paths,edges}.csv
      manifest.json, README.md
    records/2026-10-30_type_mapper-clock-network-32types-fmshared-adj1pct-v1/

Rule
    This is a **new variant**, additive to the three one-interlayer pages
    under `FMshared_BANCsupported/`; those keep their own gates and strength
    ladders.
    Unknown/numeric relays are not drawn (clock-paths lane rule).
"""
import importlib.util
import json
import math
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[0]))
sys.path.insert(0, str(Path(__file__).parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()
import _clock_network_32types_support as cs  # noqa: E402

sys.path.insert(0, str(be.VISPATH))
from vispath_pkg import VisualizePath  # noqa: E402


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).with_name(filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


m149 = _load("m149", "149_clock_32types_fmshared.py")

OUT = cs.DELIVERABLE / "FMshared_BANCsupported" / "adj1pct"
TABLES = OUT / "tables"
GATE = 0.01
ADJ_BINS = ((0.05, 0.3, "1–5%"), (0.10, 0.6, "5–10%"),
            (float("inf"), 1.0, ">10%"))
TYPE32 = list(cs.CLOCK_TYPES)


def log(*a):
    print(*a, flush=True)


def adj_band(value):
    for upper, alpha, label in ADJ_BINS:
        if value <= upper:
            return alpha, label
    return 1.0, ">10%"


def _allpaths_file(ds):
    root = (cs.PROCESSED_RUNS / "clock_net_one_interlayer_v2"
            / "dataset_data" / cs.SAFE[ds] / "minsyn_3")
    files = sorted(root.glob("*allpaths_type.csv"))
    if len(files) != 1:
        cs.fail(f"{ds}: expected one allpaths table in {root}, got {files}")
    return files[0]


def load_paths(data):
    """Path rows with their class, path-level adj ratio and hop weights."""
    support = data["support"]
    rows = []
    for lab, ds in (("FAFB", "flywire_FAFB_v783"),
                    ("MCNS", "male-cns:v1.0")):
        d = pd.read_csv(_allpaths_file(ds),
                        usecols=["path", "min_weight", "min_ratio_adj"])
        d = d[d["path"].str.count("->") == 2].copy()
        toks = d["path"].str.split("->", expand=True)
        d["source"], d["relay"], d["target"] = toks[0], toks[1], toks[2]
        d = d[d["source"].isin(cs.CLOCK_TYPE_SET)
              & d["target"].isin(cs.CLOCK_TYPE_SET)]
        d = d[d["relay"].map(
            lambda r: (lab, str(r)) in data["class_of"]
            and str(r) not in cs.CLOCK_TYPE_SET)]
        d = d[[(a, b) in support for a, b in zip(d["source"], d["target"])]]
        d["class"] = [data["class_of"][(lab, str(r))] for r in d["relay"]]
        d["volume"] = lab
        d["path_adj"] = pd.to_numeric(d["min_ratio_adj"], errors="coerce")
        d["min_weight"] = pd.to_numeric(d["min_weight"], errors="coerce")
        d = d.dropna(subset=["path_adj", "min_weight"])
        # One strongest row per exact native type path; bodyId routes behind
        # one type path are not separate paths.
        d = (d.sort_values(["path_adj", "min_weight"], ascending=False)
             .drop_duplicates(["source", "relay", "target"]))
        rows.append(d[["volume", "source", "relay", "target", "class",
                       "path_adj", "min_weight"]])
    out = pd.concat(rows, ignore_index=True)
    return out


def shared_paths(paths):
    """Best qualifying row per (volume, class path), shared in both volumes."""
    qual = paths[paths["path_adj"] > GATE].copy()
    qual = (qual.sort_values(["path_adj", "min_weight"], ascending=False)
            .drop_duplicates(["volume", "source", "class", "target"]))
    keys = {}
    for lab in ("FAFB", "MCNS"):
        sub = qual[qual["volume"] == lab]
        keys[lab] = set(zip(sub["source"], sub["class"], sub["target"]))
    shared = keys["FAFB"] & keys["MCNS"]
    if not shared:
        cs.fail("no exact shared one-interlayer path clears the 1 % gate")
    return qual[[(a, c, b) in shared for a, c, b in
                 zip(qual["source"], qual["class"], qual["target"])]], shared


def build_network(data):
    paths = load_paths(data)
    qual, shared = shared_paths(paths)
    rec = {}
    for r in qual.to_dict("records"):
        e1 = data["hops"][r["volume"]].loc[(r["source"], r["relay"])]
        e2 = data["hops"][r["volume"]].loc[(r["relay"], r["target"])]
        for u, v, typ_u, typ_v, e in (
                (r["source"], r["class"], r["source"], r["relay"], e1),
                (r["class"], r["target"], r["relay"], r["target"], e2)):
            z = rec.setdefault((u, v), {
                "w": {"FAFB": [], "MCNS": []},
                "ratio": {"FAFB": [], "MCNS": []},
                "adj": {"FAFB": [], "MCNS": []},
                "nt": {"FAFB": Counter(), "MCNS": Counter()},
                "paths": set(), "pairs": set()})
            z["w"][r["volume"]].append(float(e["weight"]))
            z["ratio"][r["volume"]].append(float(e["connection_ratio"]))
            z["adj"][r["volume"]].append(float(e["connection_ratio_adj"]))
            z["nt"][r["volume"]][m149.m79.canonical_nt(e["nt_type"])] += 1
            z["paths"].add((r["source"], r["class"], r["target"]))
            z["pairs"].add((r["source"], r["target"]))
    rows, labels = [], {}
    for (u, v), z in rec.items():
        w = {lab: float(np.mean(z["w"][lab])) for lab in ("FAFB", "MCNS")}
        adj = {lab: float(np.mean(z["adj"][lab])) for lab in ("FAFB", "MCNS")}
        ratio = {lab: float(np.mean(z["ratio"][lab])) for lab in ("FAFB", "MCNS")}
        votes = {lab: m149._majority_nt(z["nt"][lab]) for lab in ("FAFB", "MCNS")}
        nt = (votes["FAFB"] if votes["FAFB"]
              and votes["FAFB"] == votes["MCNS"] else "unknown")
        mean_adj = (adj["FAFB"] + adj["MCNS"]) / 2.0
        alpha, band = adj_band(mean_adj)
        sup = m149._banc_support(data, u, v)
        support = "BANC supported" if sup["supported"] else "FM shared"
        rows.append({
            "source": u, "target": v,
            "weight": (w["FAFB"] + w["MCNS"]) / 2.0,
            "ratio": (ratio["FAFB"] + ratio["MCNS"]) / 2.0,
            "ratio_adj": mean_adj,
            "nt_type": nt, "color": m149.NT_HEX.get(nt, m149.NT_HEX["unknown"]),
            "arrow_color": m149.NT_HEX.get(nt, m149.NT_HEX["unknown"]),
            "edge_alpha": alpha, "adj_band": band, "edge_group": support,
            "line_style": "solid" if sup["supported"] else "dashed"})
        labels[(u, v)] = {
            "FAFB": f"{m149._num(w['FAFB'])} syn (adj {100*adj['FAFB']:.1f}%)",
            "MCNS": f"{m149._num(w['MCNS'])} syn (adj {100*adj['MCNS']:.1f}%)",
            "BANC direct": (f"{m149._num(sup['weight'])} "
                            f"({sup['edges']} bodyId edges)"
                            if sup["supported"] else "absent"),
            "BANC support": support,
            "Adj. band": band,
            "NT votes": f"FAFB {votes['FAFB'] or 'none'}; "
                        f"MCNS {votes['MCNS'] or 'none'}",
            "Paths": len(z["paths"]),
            "Pairs": ", ".join(f"{a}→{b}" for a, b in sorted(z["pairs"]))}
    return pd.DataFrame(rows), labels, qual, shared


def strength_legend():
    return {"title": "Mean adjusted ratio",
            "items": [{"label": f"{label} ({int(round(alpha*100))}%)",
                       "color": "#6b7280", "opacity": alpha}
                      for _u, alpha, label in ADJ_BINS]}


def render(df, labels, qual, shared):
    used = set(df["source"]) | set(df["target"])
    clock_types = sorted(u for u in used if u in cs.CLOCK_TYPE_SET)
    classes = used - set(clock_types)
    colors = m149.palette32()
    node_colors = {t: colors[t] for t in clock_types}
    node_labels = {t: t for t in clock_types}
    node_info = {}
    for cls in sorted(classes):
        info = m149.shared_data()["classes"][cls]
        node_colors[cls] = "#E6E6E6"
        node_labels[cls] = m149.m79.class_label(info)
        node_info[cls] = m149.m79.class_dataset_names(info)
        node_info[cls]["Used in"] = "2 volumes"
    present_nt = sorted({r["nt_type"] for r in df.to_dict("records")})
    legend = [g for g in (m149._nt_legend(present_nt), strength_legend(),
                          m149._support_legend()) if g]
    vp = VisualizePath(path_file=df, output_folder=str(OUT), showfig=False,
                       verbose=False, color_edges_by_nt=False,
                       network_layout="klay", edgeN_limit=500,
                       separate_hemispheres=False,
                       hemisphere_desaturate_factor=0.0,
                       network_node_universe=clock_types + sorted(classes),
                       network_node_colors=node_colors,
                       network_node_labels=node_labels,
                       node_dataset_info=node_info,
                       node_groups=[{"name": "clock", "label": "Clock types",
                                     "color": "#333333"},
                                    {"name": "relay", "label": "Relay classes",
                                     "color": "#999999"}],
                       edge_group_legend=[{"label": "BANC supported",
                                           "color": "#6b7280"},
                                          {"label": "FM shared",
                                           "color": "#d1d5db"}],
                       network_role_legend=False,
                       network_edge_legend=legend,
                       edge_weight_label="hop synapses (FAFB+MCNS mean)",
                       metric_option_label="Hop Synapses (FAFB+MCNS mean)",
                       metric_note="Exact FAFB+MCNS shared one-interlayer "
                                   "paths with path min adj ratio >1%. Solid = "
                                   "BANC direct type edge at >=3 synapses; "
                                   "dashed = FM shared. Hue = FAFB+MCNS NT "
                                   "consensus; opacity = mean adjusted ratio "
                                   "(1–5% 0.3, 5–10% 0.6, >10% 1.0).",
                       edge_labels=labels)
    vp.base_filename = "clock_one_interlayer_FMshared_adj1pct"
    vp.build_network()
    page = Path(vp.create_network())
    if not (page.is_file() and page.stat().st_size > 100_000):
        cs.fail(f"{page}: page missing / too small")
    html = page.read_text(encoding="utf-8")
    flat = html.replace("\\u2013", "–").replace("\\u003e", ">")
    for needle in ("vpEdgeLegendHost", "Legend SVG",
                   "BANC direct edge support", "BANC supported (solid)",
                   "FM shared (dashed)", "Neurotransmitter",
                   "Mean adjusted ratio",
                   "1–5% (30%)", "5–10% (60%)", ">10% (100%)"):
        if needle not in flat:
            cs.fail(f"{page.name}: page lacks {needle!r}")
    nodes, edges = m149.m79.embedded_elements(page)
    if {n["data"]["id"] for n in nodes} != set(clock_types) | classes:
        cs.fail(f"{page.name}: node set mismatch")
    if len(edges) != len(df):
        cs.fail(f"{page.name}: {len(edges)} edges, expected {len(df)}")
    alphas = {e["data"].get("edge_alpha") for e in edges}
    if not alphas <= {0.3, 0.6, 1.0}:
        cs.fail(f"{page.name}: unexpected alphas {sorted(alphas)}")
    for e in edges:
        if e["data"].get("line_style") not in ("solid", "dashed"):
            cs.fail(f"{page.name}: edge without a line style")
    return page, len(nodes), len(edges)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    log(f"[151] FMshared 1% adj-ratio path network — "
        f"{pd.Timestamp.now():%Y-%m-%d %H:%M:%S}")
    data = m149.shared_data()
    df, labels, qual, shared = build_network(data)
    page, n_nodes, n_edges = render(df, labels, qual, shared)
    df.to_csv(TABLES / "16_adj1pct_edges.csv", index=False)
    qual.to_csv(TABLES / "16_adj1pct_paths.csv", index=False)
    classes = len({k[1] for k in shared})
    pairs = len({(a, b) for a, _c, b in shared})
    support = Counter(df["edge_group"])
    bands = Counter(df["adj_band"])
    manifest = {
        "script": "analysis/151_clock_32types_fmshared_adj1pct.py",
        "operation": "151 — FMshared one-interlayer network at path adj >1%",
        "gate": {"path_min_ratio_adj": GATE, "strict": True},
        "basis": "exact FAFB+MCNS shared one-interlayer class paths",
        "support": "BANC direct type edge >=3, DROCAT direct connection fetch",
        "alpha_bands": {label: alpha for _u, alpha, label in ADJ_BINS},
        "counts": {"shared_paths": len(shared), "pairs": pairs,
                   "classes": classes, "nodes": n_nodes, "edges": n_edges,
                   "support": dict(support), "adj_bands": dict(bands)},
        "paths_table": str((TABLES / "16_adj1pct_paths.csv").relative_to(be.PROJECT)),
        "edges_table": str((TABLES / "16_adj1pct_edges.csv").relative_to(be.PROJECT)),
        "figure": str(page.relative_to(be.PROJECT)),
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    readme = f"""# `FMshared_BANCsupported/adj1pct` — one-interlayer network at the 1 % path gate

`clock_one_interlayer_FMshared_adj1pct_network.html` is a new variant of the
FMshared one-interlayer network, additive to the three pages in `../`.

- **Gate:** exact FAFB+MCNS shared class paths whose path-level
  `min_ratio_adj` is **>1 % in both volumes** (`77`'s `*_allpaths_type.csv`).
- **Support:** solid = BANC direct type edge at >=3 synapses (DROCAT direct
  connection fetch, direction-aware); dashed = FM shared.
- **Colour:** FAFB+MCNS transmitter consensus (article NT palette).
- **Opacity:** mean adjusted-ratio band — 1–5 % 0.3, 5–10 % 0.6, >10 % 1.0.
- **Counts:** {len(shared)} shared paths / {pairs} pairs / {classes} classes;
  {n_nodes} nodes / {n_edges} edges ({support.get('BANC supported', 0)} solid,
  {support.get('FM shared', 0)} dashed). Bands: {dict(bands)}.

Hover carries each volume's hop synapses and adj ratio, BANC direct weight and
bodyId-edge count, NT votes, path count and pairs. Unknown/numeric relays are
not drawn. Per class path and volume the strongest native row is used;
bodyId routes behind one type path are not separate paths. The gate is strict
(`>1 %`; no path exactly at 1 %).
"""
    (OUT / "README.md").write_text(readme, encoding="utf-8")
    topic = ("type_mapper-clock-network-32types-fmshared-adj1pct-v1")
    record = be.new_record(topic)
    be.write_provenance(record)
    lines = [
        "# 151 — FMshared one-interlayer network at the 1 % path gate",
        "",
        "**Question.** Which exact FAFB+MCNS shared one-interlayer paths clear a "
        "path-level adjusted-ratio >1 % gate in both volumes, and what network "
        "do they form with BANC direct-edge support?",
        "",
        "**Method.** `77`'s `*_allpaths_type.csv` rows (length 3, one non-clock "
        "relay) with `min_ratio_adj > 0.01` in both FAFB and MCNS; relays mapped "
        "to the `149` type-mapper classes; exact shared path = the same "
        "`(source clock type, resolved relay class, target clock type)` in both "
        "volumes. BANC support = DROCAT direct type edge at >=3 (direction-aware). "
        "Clock-paths visual grammar: NT hue, solid = BANC supported / dashed = "
        "FM shared, opacity = mean adj ratio (1–5 % 0.3, 5–10 % 0.6, >10 % 1.0).",
        "",
        f"**Counts.** **{len(shared)} shared paths / {pairs} pairs / {classes} "
        f"classes**; **{n_nodes} nodes / {n_edges} edges** "
        f"({support.get('BANC supported', 0)} solid, "
        f"{support.get('FM shared', 0)} dashed); alpha bands {dict(bands)}.",
        "",
        "**Outputs.** `data/clock-network-32types/FMshared_BANCsupported/"
        "adj1pct/"
        "clock_one_interlayer_FMshared_adj1pct_network.html`, "
        "`tables/16_adj1pct_{paths,edges}.csv`, `manifest.json`, `README.md`.",
        "",
        "**Caveats.** The gate is path-level (`min_ratio_adj`), not an edge "
        "gate; a path's ratio is the realised minimum over its two hops. "
        "Unknown/numeric relays are not drawn (clock-paths rule). Per class path and "
        "volume the strongest native row is used; bodyId routes behind one type path "
        "are not separate paths. The gate is strict (`>1 %`). This variant is "
        "additive; the three pages in `FMshared_BANCsupported/` keep their own "
        "gates and strength ladders.",
    ]
    (record / "record.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    log(f"[151] wrote {page.relative_to(be.PROJECT)}")
    log(f"[151] record {record.relative_to(be.PROJECT)}")
    log("[151] DONE")


if __name__ == "__main__":
    main()
