#!/usr/bin/env python
"""160 — FMshared_noBANC: the FMshared set with every BANC-supported object dropped.

Question
    Which FAFB∧MCNS shared clock connections survive when BANC's support is
    removed entirely — the "FAFB+MCNS only" class of the `149` FMshared set,
    at the same ≥3 floor?

Basis (every page holds only FM-shared objects BANC does not carry)
    type edge / I/O: FAFB and MCNS both carry the directed type edge at ≥3
    and BANC does not carry it.
    hemisphere: the pair is mirror-paired in FAFB **and** MCNS and is **not**
    mirror-paired in BANC.
    relay (strict): an exact FAFB∧MCNS shared one-interlayer path survives
    only when **neither hop has a BANC direct type edge at ≥3** (DROCAT
    direct connection fetch, direction-aware) **and** BANC does not relay
    the pair either. A pair stays only if at least one of its paths
    survives, so no BANC-supported pair, path or hop appears anywhere in
    the folder. All relay edges are drawn dashed (FM shared).

Encoding
    Same page family, file names and settings as `FMshared_BANCsupported/`;
    every class collapses to one: **Oranges = FAFB+MCNS only**. Shade and
    every value stay the FAFB+MCNS mean. Heatmap domains are re-derived
    from the subset's own maxima (the type matrix keeps the shared 0–800
    domain); the 42/32-node hemisphere pages reuse `149`'s saved layouts.
    The I/O top-10 networks are re-rendered (not copied) with the same
    `108` grammar and all edges dashed; their files drop the `_BANC` part
    of the name.

Outputs
    `data/clock-network-32types/FMshared_noBANC/` — the same structure as
    `FMshared_BANCsupported/` (16 pages, coverage/, adj1pct/,
    adj1pct/hemisphere/, README, manifest, tables).
"""
import argparse
import importlib.util
import json
import math
import re
import shutil
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[0]))
import _clock_network_32types_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
from vispath_pkg import VisualizePath  # noqa: E402


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).with_name(filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


m149 = _load("m149", "149_clock_32types_fmshared.py")
m150 = _load("m150", "150_clock_32types_fmshared_coverage.py")
m151 = _load("m151", "151_clock_32types_fmshared_adj1pct.py")
m152 = _load("m152", "152_clock_32types_fmshared_hemi_adj1pct.py")
m108 = _load("m108", "108_clock_direct_io.py")
m66 = m149.m66
m69 = m149.m69
m79 = m149.m79

OUT = cs.DELIVERABLE / "FMshared_noBANC"
TABLES = OUT / "tables"
TYPE32 = list(cs.CLOCK_TYPES)
ORANGE = "#D95F02"       # FAFB+MCNS only — the one class this folder has
CLASS_LABEL = "FAFB+MCNS only"
FM_ONLY = "FAFB+MCNS only"

#: The relay rule: drop a path when EITHER hop has a BANC direct edge,
#: and drop a pair when BANC relays the pair at all.
RELAY_NOTE = ("Strict no-BANC rule: an exact FAFB+MCNS shared path survives "
              "only when neither hop has a BANC direct type edge at >=3 and "
              "BANC does not relay the pair either.")

# m149 render paths used by 160 draw only FM-only rows; trimming the class
# map makes their legends and group selectors name the one real class.
m149.CLASSES = {FM_ONLY: ORANGE}


def log(*a):
    print(*a, flush=True)


# --------------------------------------------------------------------------- #
# Type edges
# --------------------------------------------------------------------------- #
def fm_classes():
    """The FAFB∧MCNS shared type edges BANC does NOT carry."""
    d = pd.read_csv(cs.TABLES / "11_conservation_classes.csv",
                    dtype={"source": str, "target": str})
    fm = d[(d.fafb_present == 1) & (d.mcns_present == 1)
           & (d.banc_present == 0)].copy()
    ratios = m149.read_01()
    rows = []
    for r in fm.itertuples():
        key = (r.source, r.target)
        rr = [ratios[ds][key] for ds in ratios if key in ratios[ds]]
        if len(rr) != 2:
            cs.fail(f"{key}: missing a FAFB/MCNS ratio row")
        rows.append({
            "source": r.source, "target": r.target,
            "support": FM_ONLY,
            "banc_present": 0,
            "weight": (float(r.fafb_weight) + float(r.mcns_weight)) / 2.0,
            "ratio": float(np.mean([x[0] for x in rr])),
            "ratio_adj": float(np.mean([x[1] for x in rr])),
            "fafb_weight": float(r.fafb_weight),
            "mcns_weight": float(r.mcns_weight),
            "banc_weight": 0.0,
        })
    out = pd.DataFrame(rows)
    if out.empty:
        cs.fail("the FM-only set is empty")
    TABLES.mkdir(parents=True, exist_ok=True)
    out.to_csv(TABLES / "11_fm_shared_classes.csv", index=False)
    log(f"[160] FM-only: {len(out)} type edges (BANC absent everywhere)")
    return out


def render_class_page(fm):
    m66.cs = cs
    m66.TABLES = cs.TABLES
    m66.FIGURES = OUT
    m66.TYPE_ORDER = TYPE32
    present = {(r.source, r.target): FM_ONLY for r in fm.itertuples()}
    fill = {(a, b): present.get((a, b), "none")
            for a in TYPE32 for b in TYPE32}
    val = {(r.source, r.target): r.weight for r in fm.itertuples()}
    scale = {FM_ONLY: m66._colormap("Oranges"), "none": "#ffffff"}
    return m66.render(
        fm[["source", "target", "weight", "ratio", "ratio_adj"]],
        fill, {}, scale, "clock_FMshared_heatmap", log,
        fill_label="FAFB+MCNS only (both volumes carry the edge at the "
                   "3-synapse floor; BANC absent)",
        fill_value=val, fill_range=(0.0, 800.0))


def render_mixer(fm):
    present = {(r.source, r.target): "2 F+M" for r in fm.itertuples()}
    fill = {(a, b): present.get((a, b), "0 none")
            for a in TYPE32 for b in TYPE32}
    scale = {k: m66.MIXER_SCALE[k] for k in ("2 F+M", "0 none")}
    val = {(r.source, r.target): r.weight for r in fm.itertuples()}
    return m66.render(
        fm[["source", "target", "weight", "ratio", "ratio_adj"]],
        fill, {}, scale, "clock_FMshared_colormixer", log,
        fill_label="Datasets sharing the edge (F=FAFB, M=male-CNS; every "
                   "edge here is BANC absent)",
        fill_value=val, fill_range=(0.0, 800.0))


def render_transmitter(fm):
    lookups = {}
    for ds, stem in (("FAFB", "flywire_FAFB_v783"),
                     ("MCNS", "male-cns_v1_0")):
        t = pd.read_csv(cs.TABLES / f"07_nt_per_type_edge_{stem}.csv")
        lookups[ds] = {str(e).strip(): str(c)
                       for e, c in zip(t["edge"], t["nt_counts"])}
    fill, tally = {}, {}
    for r in fm.itertuples():
        edge = f"{r.source} -> {r.target}"
        votes = []
        for ds in ("FAFB", "MCNS"):
            nt, state = m66._majority_nt(lookups[ds][edge])
            votes.append(nt if state == "ok" else None)
        cat = votes[0] if votes[0] and votes[0] == votes[1] else "no agreement"
        fill[(r.source, r.target)] = cat
        tally[cat] = tally.get(cat, 0) + 1
    fill = {(a, b): fill.get((a, b), "none") for a in TYPE32 for b in TYPE32}
    scale = {"none": "#ffffff"}
    for cat in set(tally):
        if cat == "no agreement":
            scale[cat] = [m66.TX_NO_AGREEMENT, m66.TX_NO_AGREEMENT]
        elif cat in m66.TX_RAMPS:
            scale[cat] = m66.TX_RAMPS[cat]
        else:
            scale[cat] = ["#ffffff", m66.NT_COLORS.get(cat, "#95A5A6")]
    val = {(r.source, r.target): r.weight for r in fm.itertuples()}
    path = m66.render(
        fm[["source", "target", "weight", "ratio", "ratio_adj"]],
        fill, {}, scale, "clock_transmitter", log,
        fill_label="Transmitter agreed by FAFB and MCNS (shade = synapses; "
                   "every edge BANC absent)",
        fill_value=val, fill_range=(0.0, 800.0))
    return path, tally


# --------------------------------------------------------------------------- #
# Hemisphere
# --------------------------------------------------------------------------- #
def fm_hemi():
    ratios = m149._run_ratios()
    out = {}
    for cls in ("ipsi", "contra"):
        frames = {}
        for ds, ab in (("flywire_FAFB_v783", "fafb_v783"),
                       ("male-cns:v1.0", "mcns_v1_0"),
                       ("banc_v888", "banc_v888")):
            frames[ds] = pd.read_csv(
                cs.TABLES / f"12_hemisphere_{cls}_{ab}.csv",
                dtype={"base_pre": str, "base_post": str})
        f, m, b = frames["flywire_FAFB_v783"], frames["male-cns:v1.0"], frames["banc_v888"]
        bc = set(zip(b.loc[b["conserved"].astype(bool), "base_pre"],
                     b.loc[b["conserved"].astype(bool), "base_post"]))
        wcols = (("weight_L", "weight_R") if cls == "ipsi"
                 else ("weight_LR", "weight_RL"))
        dirs = m149._mirror(cls)
        mm = f.merge(m, on=["base_pre", "base_post"], suffixes=("_f", "_m"))
        rows = []
        for r in mm.itertuples():
            if not (bool(r.conserved_f) and bool(r.conserved_m)):
                continue
            key = (r.base_pre, r.base_post)
            if key in bc:
                continue
            w = [min(float(getattr(r, wcols[0] + "_f")),
                     float(getattr(r, wcols[1] + "_f"))),
                 min(float(getattr(r, wcols[0] + "_m")),
                     float(getattr(r, wcols[1] + "_m")))]
            rr = []
            for ds in ("flywire_FAFB_v783", "male-cns:v1.0"):
                vals = []
                for a, bb in dirs:
                    e = ratios[ds].get((f"{r.base_pre}_{a}",
                                        f"{r.base_post}_{bb}"))
                    if e is not None:
                        vals.append(e)
                rr.append(tuple(np.mean(vals, axis=0)) if vals else (0.0, 0.0))
            rows.append({
                "base_pre": key[0], "base_post": key[1],
                "support": FM_ONLY,
                "banc_supported": 0,
                "weight": float(np.mean(w)),
                "fafb_weight": w[0], "mcns_weight": w[1],
                "ratio": float(np.mean([x[0] for x in rr])),
                "ratio_adj": float(np.mean([x[1] for x in rr])),
            })
        df = pd.DataFrame(rows)
        out[cls] = df
        df.to_csv(TABLES / f"12_fm_hemisphere_{cls}.csv", index=False)
        log(f"[160] FM-only {cls}: {len(df)} pairs (BANC absent everywhere)")
    return out


def render_hemi_heat(hemi):
    m66.cs = cs
    m66.TABLES = cs.TABLES
    m66.FIGURES = OUT
    m66.TYPE_ORDER = TYPE32
    vals = pd.concat([hemi[cls]["weight"] for cls in hemi])
    dom = max(25.0, float(np.ceil(vals.max() / 25.0) * 25.0))
    scale = {FM_ONLY: m66._colormap("Oranges"), "none": "#ffffff"}
    paths = {}
    for cls in ("ipsi", "contra"):
        df = hemi[cls]
        present = df.set_index(["base_pre", "base_post"])["support"].to_dict()
        fill = {(a, b): present.get((a, b), "none")
                for a in TYPE32 for b in TYPE32}
        val = {(r.base_pre, r.base_post): r.weight for r in df.itertuples()}
        paths[f"{cls}_heat"] = m66.render(
            df.rename(columns={"base_pre": "source", "base_post": "target"})
              [["source", "target", "weight", "ratio", "ratio_adj"]],
            fill, {}, scale, f"clock_hemisphere_{cls}_FMshared_all", log,
            fill_label="FAFB+MCNS only (mirror-paired in both volumes; "
                       "BANC absent)",
            fill_value=val, fill_range=(0.0, dom))
    return paths, dom


def hemi_networks(hemi):
    colors = m149.palette32()
    lay_dir = cs.PROCESSED_RUNS / "layouts_32"
    full_layout = ipsi_layout = None
    if (lay_dir / "clock_hemisphere_64node_layout.json").is_file():
        full_layout = json.loads((lay_dir / "clock_hemisphere_64node_layout.json")
                                 .read_text())["nodes"]
    if (lay_dir / "clock_hemisphere_32node_layout.json").is_file():
        ipsi_layout = json.loads((lay_dir / "clock_hemisphere_32node_layout.json")
                                 .read_text())["nodes"]
    node_colors = {f"{t}[{s}]": colors[t] for t in TYPE32 for s in ("L", "R")}
    labels_full = {f"{t}[L]": f"{t}[L]" for t in TYPE32}
    labels_full.update({f"{t}[R]": t for t in TYPE32})
    labels_base = {t: t for t in TYPE32}
    base_colors = {t: colors[t] for t in TYPE32}
    bin_alpha = {label: alpha for label, _u, alpha in m69.WEIGHT_BINS}
    paths = {}

    def alpha(w):
        return bin_alpha[m69._weight_bin(float(w))[0]]

    def ds_labels(row):
        return {"FAFB": m149._num(row.fafb_weight),
                "MCNS": m149._num(row.mcns_weight), "BANC": "absent"}

    # combined 64-node
    rows, edge_labels = [], {}
    for cls in ("ipsi", "contra"):
        for r in hemi[cls].itertuples():
            lab = ds_labels(r)
            for a, b in m149._mirror(cls):
                rows.append({
                    "source": f"{r.base_pre}[{a}]",
                    "target": f"{r.base_post}[{b}]",
                    "base_pre": r.base_pre, "base_post": r.base_post,
                    "weight": r.weight, "ratio": r.ratio,
                    "ratio_adj": r.ratio_adj,
                    "support": r.support, "direction": f"{a}-{b}",
                    "color": ORANGE, "arrow_color": ORANGE,
                    "edge_alpha": alpha(r.weight),
                    "edge_group": r.support})
                edge_labels[(f"{r.base_pre}[{a}]",
                             f"{r.base_post}[{b}]")] = lab
    df = m149._edge_frame(rows)
    paths["42node"] = m149.render_network(
        df, [f"{t}[{s}]" for t in TYPE32 for s in ("L", "R")],
        node_colors, labels_full,
        "clock_hemisphere_FMshared_all_42node",
        "Synapse strength (FAFB+MCNS mean)",
        "FAFB∧MCNS FMshared pairs with no BANC mirror pair — every edge "
        "is FAFB+MCNS only. Both mirror directions are drawn.",
        hemi=True, preserved_layout=full_layout, edge_labels=edge_labels)

    # inter: right-sourced only
    rows, edge_labels = [], {}
    for cls in ("ipsi", "contra"):
        for r in hemi[cls].itertuples():
            if cls == "ipsi":
                src, tgt, direction = f"{r.base_pre}[R]", f"{r.base_post}[R]", "R-R"
            else:
                src, tgt, direction = f"{r.base_pre}[R]", f"{r.base_post}[L]", "R-L"
            rows.append({"source": src, "target": tgt,
                         "base_pre": r.base_pre, "base_post": r.base_post,
                         "weight": r.weight, "ratio": r.ratio,
                         "ratio_adj": r.ratio_adj, "support": r.support,
                         "direction": direction,
                         "color": ORANGE, "arrow_color": ORANGE,
                         "edge_alpha": alpha(r.weight),
                         "edge_group": r.support})
            edge_labels[(src, tgt)] = ds_labels(r)
    df = m149._edge_frame(rows)
    paths["inter"] = m149.render_network(
        df, [f"{t}[{s}]" for t in TYPE32 for s in ("L", "R")],
        node_colors, labels_full,
        "clock_hemisphere_inter_FMshared_all_42node",
        "Synapse strength (FAFB+MCNS mean)",
        "Right-sourced view; every pair is FAFB+MCNS only (BANC absent).",
        hemi=False, preserved_layout=full_layout, edge_labels=edge_labels)

    for cls in ("ipsi", "contra"):
        rows, edge_labels = [], {}
        for r in hemi[cls].itertuples():
            rows.append({"source": r.base_pre, "target": r.base_post,
                         "weight": r.weight, "ratio": r.ratio,
                         "ratio_adj": r.ratio_adj, "support": r.support,
                         "direction": r.support,
                         "color": ORANGE, "arrow_color": ORANGE,
                         "edge_alpha": alpha(r.weight),
                         "edge_group": r.support})
            edge_labels[(r.base_pre, r.base_post)] = ds_labels(r)
        df = m149._edge_frame(rows)
        paths[cls] = m149.render_network(
            df, TYPE32, base_colors, labels_base,
            f"clock_hemisphere_{cls}_FMshared_all",
            "Synapse strength (FAFB+MCNS mean)",
            "Mirror halves collapsed; every pair is FAFB+MCNS only "
            "(BANC absent).", hemi=False,
            preserved_layout=(ipsi_layout if cls == "ipsi" else None),
            edge_labels=edge_labels)
    return paths


# --------------------------------------------------------------------------- #
# Relay (strict: no BANC pair relay, no BANC direct hop)
# --------------------------------------------------------------------------- #
_NOBANC_SHARED = None


def hop_supported(direct, u, v):
    """True when the clock<->relay-class hop has a BANC direct edge at >=3.

    `direct` is `m149._banc_direct`'s records map, keyed
    `(clock label, relay class, direction)`.
    """
    clock = u if u in cs.CLOCK_TYPE_SET else v
    cls = v if clock == u else u
    direction = "output" if clock == u else "input"
    return bool(direct.get((clock, cls, direction)))


def shared_data():
    """Exact FAFB+MCNS shared one-interlayer paths with no BANC involvement."""
    global _NOBANC_SHARED
    if _NOBANC_SHARED is not None:
        return _NOBANC_SHARED
    shared = pd.read_csv(cs.TABLES / "16_one_interlayer_shared.csv",
                         dtype={"source": str, "target": str})
    fm = shared[shared["FAFB"].notna() & shared["MCNS"].notna()].copy()
    # support lists ONLY the pairs this folder may draw: BANC absent
    support = {(r.source, r.target): FM_ONLY
               for r in fm.itertuples() if pd.isna(r.BANC)}
    pair_vals = {(r.source, r.target):
                 {"FAFB": float(r.FAFB), "MCNS": float(r.MCNS),
                  "BANC": (float(r.BANC) if pd.notna(r.BANC) else None)}
                 for r in fm.itertuples()}
    paths, cells = {}, []
    for lab, ab in (("FAFB", "fafb_v783"), ("MCNS", "mcns_v1_0")):
        d = pd.read_csv(cs.TABLES / f"16_one_interlayer_paths_{ab}.csv",
                        dtype={"source": str, "target": str})
        d = d[[(a, b) in support and support[(a, b)] == FM_ONLY
               for a, b in zip(d["source"], d["target"])]].copy()
        paths[lab] = d
        for r in d.itertuples():
            cells.append({"volume": lab, "source": r.source,
                          "target": r.target, "relay": str(r.intermediate)})
    snapshot = m79.get_mapper_snapshot()
    if not snapshot.loaded:
        cs.fail(f"type mapper unavailable: {snapshot.load_error}")
    nodes = sorted({(c["volume"], c["relay"]) for c in cells})
    classes, class_of, _ = m79.resolve_relay_classes(nodes, cells, snapshot)
    reps = {lab: {} for lab in paths}
    for lab, d in paths.items():
        for r in d.itertuples():
            key = (r.source, class_of[(lab, str(r.intermediate))], r.target)
            rec = (float(r.min_weight), int(r.hop1), int(r.hop2),
                   str(r.intermediate))
            if key not in reps[lab] or rec[0] > reps[lab][key][0]:
                reps[lab][key] = rec
    keys = set(reps["FAFB"]) & set(reps["MCNS"])
    if not keys:
        cs.fail("no exact FAFB+MCNS shared one-interlayer path")
    direct = m149._banc_direct(classes)
    keys_nb = {k for k in keys
               if not hop_supported(direct, k[0], k[1])
               and not hop_supported(direct, k[1], k[2])}
    dropped_hops = len(keys) - len(keys_nb)
    pair_sums = {}
    for (a, _cls, b) in keys_nb:
        if support.get((a, b)) != FM_ONLY:
            continue
        rec = pair_sums.setdefault((a, b), {"FAFB": 0.0, "MCNS": 0.0,
                                            "paths": 0})
        for lab in ("FAFB", "MCNS"):
            rec[lab] += reps[lab][(a, _cls, b)][0]
        rec["paths"] += 1
    by_pair = {}
    for k in keys_nb:
        by_pair.setdefault((k[0], k[2]), []).append(k)
    rep_keys = {max(v, key=lambda k: (reps["FAFB"][k][0]
                                      + reps["MCNS"][k][0]) / 2.0)
                for v in by_pair.values()}
    _NOBANC_SHARED = {"classes": classes, "class_of": class_of, "reps": reps,
                      "keys": keys_nb, "rep_keys": rep_keys,
                      "pair_sums": pair_sums, "support": support,
                      "pair_vals": pair_vals, "hops": m149._hop_tables(),
                      "direct": direct}
    log(f"[160] shared paths: {len(keys_nb)} no-BANC paths over "
        f"{len(by_pair)} pairs ({dropped_hops} paths dropped on a "
        f"BANC-supported hop); {len(rep_keys)} strongest-per-pair")
    return _NOBANC_SHARED


def _hop_frame(keys, data):
    rec = {}
    for k in keys:
        for lab in ("FAFB", "MCNS"):
            _minw, h1, h2, relay = data["reps"][lab][k]
            for u, v, typ_u, typ_v, w in (
                    (k[0], k[1], k[0], relay, h1),
                    (k[1], k[2], relay, k[2], h2)):
                r = rec.setdefault((u, v), {
                    "w": {"FAFB": [], "MCNS": []},
                    "ratio": {"FAFB": [], "MCNS": []},
                    "adj": {"FAFB": [], "MCNS": []},
                    "nt": {"FAFB": Counter(), "MCNS": Counter()},
                    "paths": set(), "pairs": set()})
                r["w"][lab].append(float(w))
                e = data["hops"][lab].loc[(typ_u, typ_v)]
                r["ratio"][lab].append(float(e["connection_ratio"]))
                r["adj"][lab].append(float(e["connection_ratio_adj"]))
                nt = m79.canonical_nt(e.get("nt_type"))
                r["nt"][lab][nt] += 1
                r["paths"].add(k)
                r["pairs"].add((k[0], k[2]))
    if not rec:
        cs.fail("no hop survives the no-BANC shared-path set")
    bins = {label: alpha for label, _u, alpha in cs.PATH_WEIGHT_BINS}
    rows, labels = [], {}
    for (u, v), r in rec.items():
        w_f = float(np.mean(r["w"]["FAFB"]))
        w_m = float(np.mean(r["w"]["MCNS"]))
        w = (w_f + w_m) / 2.0
        votes = {lab: m149._majority_nt(r["nt"][lab]) for lab in ("FAFB", "MCNS")}
        nt = (votes["FAFB"] if votes["FAFB"]
              and votes["FAFB"] == votes["MCNS"] else "unknown")
        rows.append({
            "source": u, "target": v, "weight": w,
            "ratio": (float(np.mean(r["ratio"]["FAFB"]))
                      + float(np.mean(r["ratio"]["MCNS"]))) / 2.0,
            "ratio_adj": (float(np.mean(r["adj"]["FAFB"]))
                          + float(np.mean(r["adj"]["MCNS"]))) / 2.0,
            "nt_type": nt,
            "color": m149.NT_HEX.get(nt, m149.NT_HEX["unknown"]),
            "arrow_color": m149.NT_HEX.get(nt, m149.NT_HEX["unknown"]),
            "edge_alpha": bins[m69._weight_bin(w)[0]],
            "edge_group": "FM shared",
            "line_style": "dashed"})
        labels[(u, v)] = {
            "FAFB": m149._num(w_f), "MCNS": m149._num(w_m),
            "NT votes": f"FAFB {votes['FAFB'] or 'none'}; "
                        f"MCNS {votes['MCNS'] or 'none'}",
            "Shared paths": len(r["paths"]),
            "Pairs": ", ".join(f"{a}→{b}" for a, b in sorted(r["pairs"]))}
    return pd.DataFrame(rows), labels, rec


def relay_pair():
    data = shared_data()
    pairs = sorted(data["pair_sums"])
    nt_of = m149._pair_nt(data)
    bins = {label: alpha for label, _u, alpha in cs.PATH_WEIGHT_BINS}
    rows, edge_labels = [], {}
    for a, b in pairs:
        sums = data["pair_sums"][(a, b)]
        w = (sums["FAFB"] + sums["MCNS"]) / 2.0
        nt = nt_of.get((a, b), "unknown")
        rows.append({"source": a, "target": b, "weight": w,
                     "ratio": 0.0, "ratio_adj": 0.0,
                     "nt_type": nt,
                     "color": m149.NT_HEX.get(nt, m149.NT_HEX["unknown"]),
                     "arrow_color": m149.NT_HEX.get(nt, m149.NT_HEX["unknown"]),
                     "edge_alpha": bins[m69._weight_bin(w)[0]],
                     "edge_group": "FM shared",
                     "line_style": "dashed"})
        edge_labels[(a, b)] = {
            "FAFB": m149._num(sums["FAFB"]), "MCNS": m149._num(sums["MCNS"]),
            "Shared paths": sums["paths"]}
    df = pd.DataFrame(rows)
    df.to_csv(TABLES / "16_fm_relay_pairs.csv", index=False)
    colors = m149.palette32()
    present_nt = sorted({r["nt_type"] for r in rows})
    legend = [g for g in (m149._nt_legend(present_nt),
                          m149._strength_legend()) if g]
    vp = VisualizePath(path_file=df, output_folder=str(OUT), showfig=False,
                       verbose=False, color_edges_by_nt=False,
                       network_layout="distributed", edgeN_limit=500,
                       separate_hemispheres=False,
                       hemisphere_desaturate_factor=0.0,
                       network_node_universe=TYPE32,
                       network_node_colors=colors,
                       network_node_labels={},
                       edge_weight_label="synapses (FAFB+MCNS mean)",
                       edge_labels=edge_labels,
                       edge_group_legend=[{"label": "FM shared",
                                           "color": "#d1d5db"}],
                       network_role_legend=False,
                       network_edge_legend=legend,
                       metric_option_label="Shared-path Synapses (FAFB+MCNS mean)",
                       metric_note="All pair edges are indirect (one non-clock "
                                   "relay) and every pair is FAFB+MCNS only "
                                   "(dashed; BANC neither relays the pair nor "
                                   "carries a direct edge on either hop). "
                                   "Hue = dominant hop NT across the pair's "
                                   "shared paths. Value = mean over FAFB/MCNS "
                                   "of the summed bottleneck over the exact "
                                   "shared paths. " + RELAY_NOTE)
    vp.base_filename = "clock_one_interlayer_FMshared"
    vp.build_network()
    page = Path(vp.create_network())
    if not (page.is_file() and page.stat().st_size > 100_000):
        cs.fail("relay pair page missing")
    html = page.read_text(encoding="utf-8")
    for needle in ("vpEdgeLegendHost", "Legend SVG", "Neurotransmitter",
                   "Shared-path Synapses"):
        if needle not in html:
            cs.fail(f"relay pair page lacks {needle!r}")
    nodes, edges = m79.embedded_elements(page)
    if len(nodes) != 32 or len(edges) != len(df):
        cs.fail(f"relay pair page: {len(nodes)} nodes / {len(edges)} edges")
    log(f"[160]   {page.name}: {len(nodes)} nodes / {len(edges)} edges")
    return str(page.relative_to(be.PROJECT)), len(df)


def _render_hop(keys, name, note, title):
    data = shared_data()
    df, labels, rec = _hop_frame(keys, data)
    used = {e["source"] for e in df.to_dict("records")} | \
        {e["target"] for e in df.to_dict("records")}
    clock_types = sorted(u for u in used if u in cs.CLOCK_TYPE_SET)
    keep_classes = used - set(clock_types)
    colors = m149.palette32()
    node_colors = {t: colors[t] for t in clock_types}
    node_labels = {t: t for t in clock_types}
    node_info = {}
    for cls in sorted(keep_classes):
        info = data["classes"][cls]
        node_colors[cls] = "#E6E6E6"
        node_labels[cls] = m79.class_label(info)
        node_info[cls] = m79.class_dataset_names(info)
        node_info[cls]["Used in"] = f"{len(info['volumes'])} volumes"
    present_nt = sorted({e["nt_type"] for e in df.to_dict("records")})
    legend = [g for g in (m149._nt_legend(present_nt),
                          m149._strength_legend()) if g]
    vp = VisualizePath(path_file=df, output_folder=str(OUT), showfig=False,
                       verbose=False, color_edges_by_nt=False,
                       network_layout="klay", edgeN_limit=500,
                       separate_hemispheres=False,
                       hemisphere_desaturate_factor=0.0,
                       network_node_universe=clock_types + sorted(keep_classes),
                       network_node_colors=node_colors,
                       network_node_labels=node_labels,
                       node_dataset_info=node_info,
                       node_groups=[{"name": "clock", "label": "Clock types",
                                     "color": "#333333"},
                                    {"name": "relay", "label": "Relay classes",
                                     "color": "#999999"}],
                       edge_group_legend=[{"label": "FM shared",
                                           "color": "#d1d5db"}],
                       network_role_legend=False,
                       network_edge_legend=legend,
                       edge_weight_label="hop synapses (FAFB+MCNS mean)",
                       metric_option_label="Hop Synapses (FAFB+MCNS mean)",
                       metric_note=note,
                       edge_labels=labels)
    vp.base_filename = name
    vp.build_network()
    page = Path(vp.create_network())
    if not (page.is_file() and page.stat().st_size > 100_000):
        cs.fail(f"{name}: page missing")
    html = page.read_text(encoding="utf-8")
    for needle in ("vpEdgeLegendHost", "Legend SVG", "Neurotransmitter",
                   "Synapse strength", "line-style"):
        if needle not in html:
            cs.fail(f"{name}: page lacks {needle!r}")
    nodes, edges = m79.embedded_elements(page)
    if {n["data"]["id"] for n in nodes} != set(clock_types) | keep_classes:
        cs.fail(f"{name}: node set mismatch")
    if len(edges) != len(df):
        cs.fail(f"{name}: {len(edges)} edges, expected {len(df)}")
    if any(e["data"].get("line_style") != "dashed" for e in edges):
        cs.fail(f"{name}: a hop edge is not dashed")
    log(f"[160]   {page.name}: {len(nodes)} nodes / {len(edges)} edges")
    return str(page.relative_to(be.PROJECT)), len(keep_classes)


def relay_resolved():
    data = shared_data()
    return _render_hop(
        data["rep_keys"], "clock_one_interlayer_resolved_relay",
        "Strongest no-BANC exact FAFB+MCNS shared path per clock pair — "
        "neither hop has a BANC direct type edge at >=3 and BANC does not "
        "relay the pair. Hue = FAFB+MCNS NT consensus; opacity = strength "
        "band. Value = mean of the FAFB/MCNS hop synapses.", "resolved")


def relay_allpaths():
    data = shared_data()
    return _render_hop(
        data["keys"], "clock_one_interlayer_all_FMshared_paths",
        "Every no-BANC exact FAFB+MCNS shared one-interlayer path — neither "
        "hop has a BANC direct type edge at >=3 and BANC does not relay the "
        "pair. Hue = FAFB+MCNS NT consensus; opacity = strength band. Value "
        "= mean of the FAFB/MCNS hop synapses.", "all")


# --------------------------------------------------------------------------- #
# Direct I/O
# --------------------------------------------------------------------------- #
def _display_from_table(shared):
    """Partner labels and per-dataset name maps from the 20 table itself."""
    labels, info = {}, {}
    for r in shared.itertuples():
        p = str(r.partner)
        if p not in labels:
            labels[p] = (str(r.partner_display) if pd.notna(r.partner_display)
                         else p)
            info[p] = (json.loads(str(r.partner_names))
                       if pd.notna(r.partner_names) else {})
    if len(set(labels.values())) != len(labels):
        cs.fail("partner display labels are not unique")
    return labels, info


def _network_shared_nb(edges, labels, info, direction):
    """The 108 shared top-10 network, re-rendered with every edge dashed."""
    direction_words = ("partner → clock type" if direction == "input"
                       else "clock type → partner")
    m86 = m108.m86
    e = edges.copy()
    e["source"] = np.where(direction == "input", e.partner, e.clock_type)
    e["target"] = np.where(direction == "input", e.clock_type, e.partner)
    e["source_group"] = np.where(direction == "input", "partner", "clock")
    e["target_group"] = np.where(direction == "input", "clock", "partner")
    e["weight"] = e.weight_mean
    e["ratio_adj"] = e.ratio_adj_mean
    e["line_style"] = "dashed"
    e["edge_group"] = "Shared edge (BANC absent)"
    e["nt_consensus"] = e.nt_type.where(e.nt_type != "unknown", "")
    e["color"] = [m86.nt_hex(nt if nt != "unknown" else "unknown")
                  for nt in e.nt_type]
    e = m86.add_adj_alpha(e)
    partners = sorted(set(e.partner))
    colors = m108.m86.clock_color_map()
    node_colors = {t: colors[t] for t in TYPE32}
    node_colors.update({p: m108.PARTNER_GREY for p in partners})
    node_labels = {t: t for t in TYPE32}
    node_labels.update({p: labels[p] for p in partners})
    edge_labels = {}
    for r in e.itertuples():
        edge_labels[(r.source, r.target)] = {
            "Direction": direction_words,
            "BANC support": "no (BANC absent)",
            "Mean F/M synapses": f"{r.weight_mean:.1f}",
            "FAFB / MCNS synapses":
                f"{r.weight_FAFB:g} / {r.weight_MCNS:g}",
            "BANC synapses": "absent",
            "Adj. ratio F/M/B":
                f"{100*r.ratio_adj_FAFB:.2f}% / "
                f"{100*r.ratio_adj_MCNS:.2f}% / —",
            "NT consensus": f"{r.nt_type} ({r.nt_agreement})",
            "NT votes": r.nt_votes,
        }
    note = (
        f"FAFB+MCNS shared direct {direction}, top-10 partners per clock "
        f"type by mean F/M synapses (no 1 % gate), restricted to edges BANC "
        f"does not carry — every edge is dashed (BANC absent). Shared = the "
        f"same directed type edge at >=3 in FAFB and MCNS. Node labels: "
        f"clock types verbatim; partners use the auto mapper's male-CNS "
        f"main name with differing FAFB/BANC spellings in parentheses. "
        + m86.ADJ_ALPHA_NOTE)
    vp = VisualizePath(
        path_file=e, output_folder=str(OUT), showfig=False, verbose=False,
        color_edges_by_nt=False, network_layout="fcose", edgeN_limit=1000,
        network_node_universe=list(TYPE32) + partners,
        network_node_colors=node_colors,
        network_node_labels=node_labels,
        node_dataset_info={p: info[p] for p in partners},
        node_groups=[
            {"name": "clock", "label": "Clock types", "color": "#333333"},
            {"name": "partner", "label": "External partners",
             "color": m108.PARTNER_GREY}],
        network_role_legend=False, edge_labels=edge_labels,
        network_edge_legend=(
            m86.network_edge_legend(e, "No NT consensus") + [{
                "title": "BANC support",
                "items": [
                    {"label": "BANC-supported shared edge",
                     "color": m108.SUPPORTED_HEX, "line_style": "solid"},
                    {"label": "Shared edge (BANC absent)",
                     "color": m108.ABSENT_HEX, "line_style": "dashed"}]}]),
        metric_option_label="Mean F/M synapses", metric_note=note,
        adj_ratio_threshold=3, min_node_size=22, max_node_size=64,
        min_font_size=7, max_font_size=13,
        edge_label_font_size=8, min_edge_width=0.7, max_edge_width=11,
    )
    base = f"clock_io_{direction}_shared_FAFB_MCNS_top10"
    vp.base_filename = base
    vp.visualize(plot_network=True, plot_heatmap=False, plot_Sankey=False)
    cand = [c for c in OUT.glob(f"{base}*.html") if "heatmap" not in c.name]
    if not cand:
        cs.fail(f"{direction} shared network page missing")
    page = cand[0]
    html = page.read_text(encoding="utf-8")
    for needle in ("dataset_info", labels[partners[0]],
                   "Shared edge (BANC absent)", "Neurotransmitter"):
        if needle not in html:
            cs.fail(f"{direction} shared network lacks {needle!r}")
    log(f"[160]   {page.name}: {len(e)} edges / "
        f"{len(partners) + len(TYPE32)} nodes (all dashed)")
    return str(page.relative_to(be.PROJECT))


def io_heatmaps():
    shared = pd.read_csv(cs.TABLES / "20_direct_io_shared_fafb_mcns.csv",
                         dtype={"clock_type": str, "partner": str})
    shared = shared[~shared["supported"].astype(bool)].copy()
    shared["fm_weight"] = (shared["weight_FAFB"] + shared["weight_MCNS"]) / 2.0
    shared["fm_ratio_adj"] = (shared["ratio_adj_FAFB"]
                              + shared["ratio_adj_MCNS"]) / 2.0
    shared["banc_class"] = FM_ONLY
    shared.to_csv(TABLES / "20_fm_direct_io_shared.csv", index=False)
    labels, info = _display_from_table(shared)
    paths = {}
    for direction in ("input", "output"):
        d = shared[shared["direction"] == direction].copy()
        d["row_key"] = d["partner_display"].fillna(d["partner"]).astype(str)
        dup = d.groupby("row_key")["partner"].nunique()
        for key in dup[dup > 1].index:
            mask = d["row_key"] == key
            d.loc[mask, "row_key"] = (key + " ("
                                      + d.loc[mask, "partner"].astype(str) + ")")
        totals = d.groupby("row_key")["fm_weight"].sum().sort_values(
            ascending=False)
        total_partners = len(totals)
        order = totals.index.tolist()[:100]
        d = d[d["row_key"].isin(order)].copy()
        cols = TYPE32
        missing = [t for t in cols if t not in set(d["clock_type"])]
        extra = pd.DataFrame([{"row_key": order[0], "clock_type": t,
                               "fm_weight": 1e-6, "fm_ratio_adj": 0.0,
                               "banc_class": "none"} for t in missing])
        sel = ["row_key", "clock_type", "fm_weight", "fm_ratio_adj",
               "banc_class"]
        base = pd.concat([d[sel], extra], ignore_index=True) if missing else d[sel]
        fill = {(r.row_key, r.clock_type): r.banc_class for r in base.itertuples()}
        val = {(r.row_key, r.clock_type): float(r.fm_weight)
               for r in base.itertuples() if r.banc_class != "none"}
        scale = {FM_ONLY: m66._colormap("Oranges"), "none": "#ffffff"}
        hi = max(25.0, float(np.ceil(d["fm_weight"].max() / 25.0) * 25.0))
        name = f"clock_io_{direction}"
        edge_df = base.rename(columns={
            "row_key": "source", "clock_type": "target",
            "fm_weight": "weight", "fm_ratio_adj": "ratio_adj"})[
            ["source", "target", "weight", "ratio_adj"]]
        vp = VisualizePath(path_file=edge_df, output_folder=str(OUT),
                           showfig=False, verbose=False,
                           edgeN_limit=len(edge_df))
        vp.base_filename = name
        vp.build_network()
        page = Path(vp.create_heatmap(
            cell_fill=fill, fill_scale=scale,
            fill_label="FAFB+MCNS only (both volumes carry the edge at the "
                       "3-synapse floor; BANC absent)",
            fill_value=val, fill_range=(0.0, hi),
            custom_row_order=order, custom_col_order=cols,
            init_clustered=False, metric_name="Mean synapses",
            cell_value_decimals=0, cell_value_ignore=""))
        final = OUT / f"clock_io_{direction}_heatmap.html"
        html = page.read_text(encoding="utf-8")
        word = "input" if direction == "input" else "output"
        arrow = "partner → clock type" if direction == "input" \
            else "clock type → partner"
        title = (f"FAFB+MCNS shared direct {word} partners without BANC "
                 f"({arrow}) — top {len(order)} of {total_partners} partners "
                 f"x {len(cols)} clock types; every cell FAFB+MCNS only")
        old = f"Connection Matrix - {name}"
        if old not in html:
            cs.fail(f"{name}: title hook missing")
        html = html.replace(old, title)
        html = html.replace('<option value="weight">Synapse Count</option>',
                            '<option value="weight">Mean synapses</option>')
        height = max(1200, min(2400, 260 + 22 * len(order)))
        html, nw = re.subn(r"let currentWidth = 800;",
                           "let currentWidth = 1000;", html)
        html, nh = re.subn(r"let currentHeight = 800;",
                           f"let currentHeight = {height};", html)
        if nw != 1 or nh != 1:
            cs.fail(f"{name}: canvas hooks missing")
        if len(order) > 80:
            html = html.replace("const isLarge = true;", "const isLarge = false;")
            html = html.replace("let showLabels = !true;",
                                "let showLabels = true;")
        final.write_text(html, encoding="utf-8")
        if page != final:
            page.unlink()
        log(f"[160]   {final.name}: {len(order)} x {len(cols)}")
        paths[direction] = str(final.relative_to(be.PROJECT))
    for direction in ("input", "output"):
        d = shared[shared["direction"] == direction].copy()
        top = m108._top10(d)
        paths[f"{direction}_network"] = _network_shared_nb(
            top, labels, info, direction)
    return paths, len(shared)


# --------------------------------------------------------------------------- #
# Coverage (the 150 pipeline on the FM-only set)
# --------------------------------------------------------------------------- #
def coverage(fm):
    keys = set(zip(fm["source"], fm["target"]))
    labels, per_ds, counts = cs.gate_label_map(log=log)
    m76 = m150.m76
    m76.cs = cs
    m76.TYPE_ORDER = TYPE32
    m76.OUT = OUT / "coverage"
    tables = {}
    for lab, stem in (("FAFB", "fafb_v783"), ("MCNS", "mcns_v1_0")):
        t = pd.read_csv(cs.TABLES / f"15_bodyid_pair_edges_{stem}.csv",
                        dtype={"bodyId_pre": str, "bodyId_post": str})
        t = t[[(a, b) in keys for a, b in
               zip(t["type_pre"], t["type_post"])]].copy()
        got = set(zip(t["type_pre"], t["type_post"]))
        if got != keys:
            cs.fail(f"{lab}: FM-only type cells {len(got)} != {len(keys)}")
        tables[lab] = t
    mats = m150.matrices(tables, per_ds)
    cov_dir = OUT / "coverage"
    cov_dir.mkdir(parents=True, exist_ok=True)
    strength_peak = max(mats[lab]["strength"].to_numpy().max()
                        for lab in ("FAFB", "MCNS", "average"))
    strength_domain = max(25.0, math.ceil(float(strength_peak) / 25.0) * 25.0)
    support = {(r.source, r.target): FM_ONLY for r in fm.itertuples()}
    support = {(a, b): support.get((a, b), "none")
               for a in TYPE32 for b in TYPE32}
    scale_support = {FM_ONLY: m76._colormap("Oranges"), "none": "#ffffff"}
    figures, values = {}, {}
    side_word = {"presynaptic": "Presynaptic", "postsynaptic": "Postsynaptic",
                 "connection": "Connection"}
    for lab in ("FAFB", "MCNS", "average"):
        for side in ("presynaptic", "postsynaptic", "connection"):
            m = mats[lab][side]
            edges = m76._edges(m)
            if lab == "average":
                fill = support
                scale = scale_support
                label = "FAFB+MCNS only (BANC absent)"
            else:
                fill = {(a, b): "coverage" for a in TYPE32 for b in TYPE32}
                scale = {"coverage": ["#ffffff", m76.THEME_HEX[lab]]}
                label = (f"{side_word[side]} coverage (%) — {lab} volume "
                         "(FM-shared pairs without BANC)")
            fig = m76._render(
                f"clock_{side}_coverage_{lab}", edges, fill, scale, label,
                label, log, fill_value=None, fill_range=(0.0, 100.0))
            figures[f"{side}_{lab}"] = fig
            values[f"{side}_{lab}"] = {
                "filled_cells": int((m.to_numpy() > 0).sum()),
                "min": round(float(m[m > 0].min().min()), 3),
                "median": round(float(np.median(m.to_numpy()[m.to_numpy() > 0])), 3),
                "max": round(float(m.to_numpy().max()), 3)}
        m = mats[lab]["strength"]
        edges = m76._edges(m)
        if lab == "average":
            fill = support
            scale = scale_support
            label = "FAFB+MCNS only (BANC absent)"
        else:
            fill = {(a, b): "strength" for a in TYPE32 for b in TYPE32}
            scale = {"strength": ["#ffffff", m76.THEME_HEX[lab]]}
            label = (f"Mean bodyId-pair strength (synapses) — {lab} volume "
                     "(FM-shared pairs without BANC)")
        fig = m76._render(
            f"clock_bodyid_pair_strength_{lab}", edges, fill, scale, label,
            label, log, fill_value=None, fill_range=(0.0, strength_domain))
        figures[f"strength_{lab}"] = fig
        values[f"strength_{lab}"] = {
            "filled_cells": int((m.to_numpy() > 0).sum()),
            "min": round(float(m[m > 0].min().min()), 3),
            "median": round(float(np.median(m.to_numpy()[m.to_numpy() > 0])), 3),
            "max": round(float(m.to_numpy().max()), 3)}
    man = {
        "script": "analysis/160_clock_32types_fmshared_noBANC.py (coverage)",
        "operation": "160 — FMshared_noBANC coverage and mean bodyId-pair strength",
        "basis": f"the {len(keys)} FAFB∧MCNS shared type edges BANC does not "
                 "carry; FAFB/MCNS per volume and their elementwise average",
        "inputs": [str((cs.TABLES / f"15_bodyid_pair_edges_{ab}.csv")
                       .relative_to(be.PROJECT)) for ab in ("fafb_v783", "mcns_v1_0")],
        "counts": {"fm_only_edges": len(keys), "filled_cells": len(keys),
                   "coverage_range": [0.0, 100.0],
                   "strength_domain": [0.0, strength_domain],
                   "pages": len(figures)},
        "values": values,
        "figures": {k: v["html"] for k, v in figures.items()},
        "page_settings": {"scale": "sqrt", "show_cell_values": "on load",
                          "cell_value_ignore": "0", "square_cells": True},
        "gates": [f"the FM-only set is {len(keys)} type edges",
                  "both volumes carry all of them",
                  "coverage lies in [0, 100]", "twelve pages written"],
    }
    (cov_dir / "coverage_manifest.json").write_text(
        json.dumps(man, indent=2) + "\n", encoding="utf-8")
    return figures, len(keys)


# --------------------------------------------------------------------------- #
# 1 % path-adj variant (the 151 pipeline on the no-BANC set)
# --------------------------------------------------------------------------- #
ADJ_DIR = OUT / "adj1pct"


def adj1pct():
    data = shared_data()
    ADJ_DIR.mkdir(parents=True, exist_ok=True)
    (ADJ_DIR / "tables").mkdir(parents=True, exist_ok=True)
    paths = m151.load_paths(data)
    qual, shared = m151.shared_paths(paths)
    # strict hop filter: drop a shared path when either hop has a BANC
    # direct type edge at >=3
    kept = qual[[not hop_supported(data["direct"], r["source"], r["class"])
                 and not hop_supported(data["direct"], r["class"], r["target"])
                 for r in qual.to_dict("records")]].copy()
    if kept.empty:
        counts = {"shared_paths": len(shared), "pairs": len(shared),
                  "surviving_paths": 0,
                  "note": "every path clearing the >1% path gate uses at "
                          "least one BANC direct-supported hop (or relays a "
                          "BANC-relayed pair), so the strict no-BANC rule "
                          "leaves nothing to draw"}
        manifest = {
            "script": "analysis/160_clock_32types_fmshared_noBANC.py (adj1pct)",
            "operation": "160 — FMshared_noBANC one-interlayer network at the "
                         "1 % path gate",
            "gate": {"path_min_ratio_adj": m151.GATE, "strict": True},
            "counts": counts,
            "figures": {}, "tables": {}}
        (ADJ_DIR / "manifest.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        (ADJ_DIR / "README.md").write_text(
            "# `FMshared_noBANC/adj1pct` — empty at the 1 % path gate\n\n"
            f"{len(shared)} exact FAFB+MCNS shared one-interlayer paths clear "
            "the path-level `min_ratio_adj` **>1 %** gate in both volumes, "
            "but **every one of them** uses at least one hop on which BANC "
            "carries a direct type edge at >=3 (or relays a pair BANC also "
            "relays). Under `160`'s strict no-BANC rule no path survives, so "
            "this variant has no page here — the 1 %-gated set lives only in "
            "`../../FMshared_BANCsupported/adj1pct/`.\n",
            encoding="utf-8")
        log(f"[160] adj1pct: {len(shared)} paths clear >1% but all carry a "
            "BANC-supported hop — nothing survives the strict rule")
        return None, counts
    rec = {}
    for r in kept.to_dict("records"):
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
            z["nt"][r["volume"]][m79.canonical_nt(e["nt_type"])] += 1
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
        alpha, band = m151.adj_band(mean_adj)
        rows.append({
            "source": u, "target": v,
            "weight": (w["FAFB"] + w["MCNS"]) / 2.0,
            "ratio": (ratio["FAFB"] + ratio["MCNS"]) / 2.0,
            "ratio_adj": mean_adj,
            "nt_type": nt,
            "color": m149.NT_HEX.get(nt, m149.NT_HEX["unknown"]),
            "arrow_color": m149.NT_HEX.get(nt, m149.NT_HEX["unknown"]),
            "edge_alpha": alpha, "adj_band": band,
            "edge_group": "FM shared", "line_style": "dashed"})
        labels[(u, v)] = {
            "FAFB": f"{m149._num(w['FAFB'])} syn (adj {100*adj['FAFB']:.1f}%)",
            "MCNS": f"{m149._num(w['MCNS'])} syn (adj {100*adj['MCNS']:.1f}%)",
            "Adj. band": band,
            "NT votes": f"FAFB {votes['FAFB'] or 'none'}; "
                        f"MCNS {votes['MCNS'] or 'none'}",
            "Paths": len(z["paths"]),
            "Pairs": ", ".join(f"{a}→{b}" for a, b in sorted(z["pairs"]))}
    df = pd.DataFrame(rows)
    if df.empty:
        cs.fail("no no-BANC shared path clears the 1 % path gate")
    path_keys = {(r["source"], r["class"], r["target"])
                 for r in kept.to_dict("records")}
    pairs = sorted({(a, b) for a, _c, b in path_keys})
    classes = {k[1] for k in path_keys}
    kept[["volume", "source", "relay", "target", "class", "path_adj",
          "min_weight"]].to_csv(ADJ_DIR / "tables" / "16_adj1pct_paths.csv",
                                index=False)
    df.to_csv(ADJ_DIR / "tables" / "16_adj1pct_edges.csv", index=False)
    used = set(df["source"]) | set(df["target"])
    clock_types = sorted(u for u in used if u in cs.CLOCK_TYPE_SET)
    class_ids = used - set(clock_types)
    colors = m149.palette32()
    node_colors = {t: colors[t] for t in clock_types}
    node_labels = {t: t for t in clock_types}
    node_info = {}
    for cls in sorted(class_ids):
        info = data["classes"][cls]
        node_colors[cls] = "#E6E6E6"
        node_labels[cls] = m79.class_label(info)
        node_info[cls] = m79.class_dataset_names(info)
        node_info[cls]["Used in"] = "2 volumes"
    present_nt = sorted({r["nt_type"] for r in rows})
    legend = [g for g in (m149._nt_legend(present_nt),
                          m151.strength_legend()) if g]
    vp = VisualizePath(path_file=df, output_folder=str(ADJ_DIR), showfig=False,
                       verbose=False, color_edges_by_nt=False,
                       network_layout="klay", edgeN_limit=500,
                       separate_hemispheres=False,
                       hemisphere_desaturate_factor=0.0,
                       network_node_universe=clock_types + sorted(class_ids),
                       network_node_colors=node_colors,
                       network_node_labels=node_labels,
                       node_dataset_info=node_info,
                       node_groups=[{"name": "clock", "label": "Clock types",
                                     "color": "#333333"},
                                    {"name": "relay", "label": "Relay classes",
                                     "color": "#999999"}],
                       edge_group_legend=[{"label": "FM shared",
                                           "color": "#d1d5db"}],
                       network_role_legend=False,
                       network_edge_legend=legend,
                       edge_weight_label="hop synapses (FAFB+MCNS mean)",
                       metric_option_label="Hop Synapses (FAFB+MCNS mean)",
                       metric_note="No-BANC exact FAFB+MCNS shared one-interlayer "
                                   "paths with path min adj ratio >1%: neither hop "
                                   "has a BANC direct type edge at >=3 and BANC "
                                   "does not relay the pair. Hue = FAFB+MCNS NT "
                                   "consensus; opacity = mean adjusted ratio "
                                   "(1–5% 0.3, 5–10% 0.6, >10% 1.0); every edge "
                                   "dashed (FM shared).",
                       edge_labels=labels)
    vp.base_filename = "clock_one_interlayer_FMshared_adj1pct"
    vp.build_network()
    page = Path(vp.create_network())
    if not (page.is_file() and page.stat().st_size > 100_000):
        cs.fail(f"{page}: page missing / too small")
    html = page.read_text(encoding="utf-8")
    for needle in ("vpEdgeLegendHost", "Legend SVG", "Neurotransmitter",
                   "Mean adjusted ratio"):
        if needle not in html:
            cs.fail(f"adj1pct page lacks {needle!r}")
    nodes, edges = m79.embedded_elements(page)
    if len(edges) != len(df):
        cs.fail(f"adj1pct: {len(edges)} edges, expected {len(df)}")
    support_counts = {"FM shared": len(df)}
    bands = Counter(df["adj_band"])
    manifest = {
        "script": "analysis/160_clock_32types_fmshared_noBANC.py (adj1pct)",
        "operation": "160 — FMshared_noBANC one-interlayer network at the 1 % path gate",
        "gate": {"path_min_ratio_adj": m151.GATE, "strict": True,
                 "basis": "77's *_allpaths_type.csv: min_ratio_adj > 1 % in "
                          "both volumes; plus 160's strict no-BANC rule"},
        "counts": {"shared_paths": len(path_keys), "pairs": len(pairs),
                   "classes": len(classes), "nodes": len(nodes),
                   "edges": len(df), "support": support_counts,
                   "adj_bands": dict(bands)},
        "figures": {"adj1pct": str(page.relative_to(be.PROJECT))},
        "tables": {
            "paths": str((ADJ_DIR / "tables" / "16_adj1pct_paths.csv")
                         .relative_to(be.PROJECT)),
            "edges": str((ADJ_DIR / "tables" / "16_adj1pct_edges.csv")
                         .relative_to(be.PROJECT))},
    }
    (ADJ_DIR / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    readme = f"""# `FMshared_noBANC/adj1pct` — one-interlayer network at the 1 % path gate

`clock_one_interlayer_FMshared_adj1pct_network.html` is the no-BANC variant of
the FMshared one-interlayer network at the 1 % path gate: exact FAFB+MCNS
shared class paths whose path-level `min_ratio_adj` is **>1 % in both
volumes**, restricted by `160`'s strict rule — neither hop has a BANC direct
type edge at >=3 and BANC does not relay the pair. Every edge is dashed (FM
shared); hue = FAFB+MCNS transmitter consensus; opacity = mean adjusted-ratio
band (1–5 % 0.3, 5–10 % 0.6, >10 % 1.0).

**Counts:** {len(path_keys)} shared paths / {len(pairs)} pairs /
{len(classes)} classes; {len(nodes)} nodes / {len(edges)} edges (all dashed).
Bands: {dict(bands)}.

Hover carries each volume's hop synapses and adj ratio, NT votes, path count
and pairs. Unknown/numeric relays are not drawn. The gate is strict (`>1 %`).
Tables: `tables/16_adj1pct_{{paths,edges}}.csv`.
"""
    (ADJ_DIR / "README.md").write_text(readme, encoding="utf-8")
    log(f"[160] adj1pct: {len(path_keys)} paths / {len(pairs)} pairs / "
        f"{len(classes)} classes; {len(nodes)} nodes / {len(edges)} edges")
    return page, {"shared_paths": len(path_keys), "pairs": len(pairs),
                  "classes": len(classes), "nodes": len(nodes),
                  "edges": len(df), "adj_bands": dict(bands)}


# --------------------------------------------------------------------------- #
# 1 % pair-adj hemisphere variants (the 152 pipeline on the no-BANC set)
# --------------------------------------------------------------------------- #
def adj1pct_hemi():
    hemi_dir = ADJ_DIR / "hemisphere"
    (hemi_dir / "tables").mkdir(parents=True, exist_ok=True)
    counts, figures, tables = {}, {}, {}
    for cls in ("ipsi", "contra"):
        d = pd.read_csv(TABLES / f"12_fm_hemisphere_{cls}.csv",
                        dtype={"base_pre": str, "base_post": str})
        for col in ("weight", "ratio", "ratio_adj"):
            d[col] = pd.to_numeric(d[col], errors="raise")
        d = d[d["ratio_adj"] >= m151.GATE].copy()
        if d.empty:
            cs.fail(f"{cls}: no no-BANC pair clears adjusted-ratio >=1%")
        bands = [m151.adj_band(float(x)) for x in d["ratio_adj"]]
        d["edge_alpha"] = [b[0] for b in bands]
        d["adj_band"] = [b[1] for b in bands]
        d = d.reset_index(drop=True)
        lay = (cs.PROCESSED_RUNS / "layouts_32"
               / "clock_hemisphere_32node_layout.json")
        if not lay.is_file():
            cs.fail(f"missing saved 32-node layout {lay}")
        layout = json.loads(lay.read_text(encoding="utf-8"))["nodes"]
        rows, labels = [], {}
        for r in d.itertuples():
            rows.append({
                "source": r.base_pre, "target": r.base_post,
                "weight": float(r.weight), "ratio": float(r.ratio),
                "ratio_adj": float(r.ratio_adj), "support": r.support,
                "banc_supported": 0,
                "fafb_weight": float(r.fafb_weight),
                "mcns_weight": float(r.mcns_weight),
                "direction": r.support,
                "color": ORANGE, "arrow_color": ORANGE,
                "edge_alpha": float(r.edge_alpha), "adj_band": r.adj_band,
                "edge_group": r.support})
            lab = {"FAFB": m149._num(r.fafb_weight),
                   "MCNS": m149._num(r.mcns_weight), "BANC": "absent",
                   "Adj. ratio (F+M mean)": f"{100 * float(r.ratio_adj):.1f}%",
                   "Adj. band": r.adj_band}
            labels[(r.base_pre, r.base_post)] = lab
        df = m149._edge_frame(rows)
        legend = [{"title": "BANC support",
                   "items": [{"label": f"{FM_ONLY} (BANC absent)",
                              "color": ORANGE,
                              "opacity": 1.0, "line_style": "solid"}]},
                  m151.strength_legend()]
        page = m149.render_network(
            df, TYPE32, m149.palette32(), {t: t for t in TYPE32},
            f"clock_hemisphere_{cls}_FMshared_adj1pct",
            "Synapse strength (FAFB+MCNS mean)",
            "No-BANC FMshared mirror pairs with pair adjusted ratio >=1% "
            "(FAFB+MCNS mean); every edge is FAFB+MCNS only. Opacity = "
            "mean adjusted-ratio band (1–5% 0.3, 5–10% 0.6, >10% 1.0).",
            hemi=False, preserved_layout=layout,
            edge_labels=labels, legend=legend,
            legend_needles=("Mean adjusted ratio",), out=hemi_dir)
        html = (be.PROJECT / page).read_text(encoding="utf-8")
        flat = html.replace("\\u2013", "–").replace("\\u003e", ">")
        for needle in ("Mean adjusted ratio", "1–5% (30%)", "5–10% (60%)",
                       ">10% (100%)"):
            if needle not in flat:
                cs.fail(f"{page}: page lacks {needle!r}")
        tbl = df[["source", "target", "support", "banc_supported", "weight",
                  "fafb_weight", "mcns_weight", "ratio", "ratio_adj",
                  "edge_alpha", "adj_band"]].copy()
        tpath = hemi_dir / "tables" / f"17_adj1pct_hemisphere_{cls}.csv"
        tbl.to_csv(tpath, index=False)
        used = len(set(d["base_pre"]) | set(d["base_post"]))
        bands_c = Counter(df["adj_band"])
        counts[cls] = {
            "edges": len(df), "nodes_drawn": len(TYPE32),
            "nodes_with_edges": used,
            "support": {FM_ONLY: len(df)}, "adj_bands": dict(bands_c),
            "adj_range": [float(df["ratio_adj"].min()),
                          float(df["ratio_adj"].max())]}
        figures[cls] = page
        tables[cls] = str(tpath.relative_to(be.PROJECT))
        log(f"[160] adj1pct {cls}: {len(df)} edges / {used} connecting nodes")
    manifest = {
        "script": "analysis/160_clock_32types_fmshared_noBANC.py (adj1pct hemi)",
        "operation": "160 — FMshared_noBANC hemisphere networks at pair adj >=1%",
        "gate": {"pair_ratio_adj": m151.GATE, "strict": False,
                 "basis": "12_fm_hemisphere_* (the FM-only tables): mean of "
                          "FAFB and MCNS pair-level adjusted ratio"},
        "support": "none — every pair is FAFB+MCNS only (BANC absent)",
        "alpha_bands": {label: alpha for _u, alpha, label in m151.ADJ_BINS},
        "counts": counts,
        "figures": figures,
        "tables": tables,
    }
    (hemi_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    def line(cls):
        c = counts[cls]
        return (f"**{cls}:** {c['edges']} edges / {c['nodes_drawn']} nodes "
                f"drawn ({c['nodes_with_edges']} with a surviving edge); all "
                f"{c['edges']} FAFB+MCNS only; "
                f"bands 1–5 % {c['adj_bands'].get('1–5%', 0)} / "
                f"5–10 % {c['adj_bands'].get('5–10%', 0)} / "
                f">10 % {c['adj_bands'].get('>10%', 0)}; "
                f"adj {100 * c['adj_range'][0]:.2f}–"
                f"{100 * c['adj_range'][1]:.2f} %")

    readme = f"""# `FMshared_noBANC/adj1pct/hemisphere` — 1 % adjusted-ratio hemisphere variants

The no-BANC variants of the unfiltered per-volume hemisphere networks in
`../../`, built from the FM-only mirror pairs (BANC's mirror pair absent)
thresholded at the **pair-level mean adjusted ratio >= 1 %**.

- **Gate:** `ratio_adj >= 0.01` in `../../tables/12_fm_hemisphere_{{ipsi,contra}}.csv`
  (mean of FAFB and MCNS pair-level adjusted ratio; each volume's value is
  itself the mean over the two mirror directions).
- **Support / colour:** one class — orange = FAFB+MCNS only (BANC absent).
- **Opacity:** mean adjusted-ratio band — 1–5 % 0.3, 5–10 % 0.6, >10 % 1.0.
- **Nodes:** the whole 32-type universe is drawn on both pages, keeping
  `149`'s saved 32-node layout, so types with no surviving edge appear
  isolated (and the ipsi/contra pages share node positions).

{line("ipsi")}

{line("contra")}

Hover carries each volume's pair weight and the pair's adjusted ratio. These
pages are additive to `../../clock_hemisphere_{{ipsi,contra}}_FMshared_all_network.html`
(synapse-strength opacity), which keep their own encoding.
Tables: `tables/17_adj1pct_hemisphere_{{ipsi,contra}}.csv`.
"""
    (hemi_dir / "README.md").write_text(readme, encoding="utf-8")
    return counts, figures


# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(description="160 FMshared_noBANC figures")
    ap.add_argument("--stamp", default="v1")
    ap.add_argument("--only", default="matrices,hemi,io,relay,coverage,adj1pct",
                    help="comma list of matrices,hemi,io,relay,coverage,adj1pct")
    args = ap.parse_args()
    groups = {g.strip() for g in args.only.split(",") if g.strip()}
    OUT.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    log(f"[160] FMshared_noBANC — {pd.Timestamp.now():%Y-%m-%d %H:%M:%S} "
        f"stamp={args.stamp} groups={sorted(groups)}")
    cs.gate_label_map(log=log)
    colour = cs.normalized_clock_colors()
    m108.cs = cs
    m108.m86.clock_color_map = lambda: {t: colour[t] for t in colour}
    figures, counts = {}, {}
    if "matrices" in groups:
        fm = fm_classes()
        figures["FMshared_matrix"] = render_class_page(fm)
        figures["colormixer"] = render_mixer(fm)
        figures["transmitter"], tally = render_transmitter(fm)
        counts["transmitter"] = tally
        counts["fm_only_edges"] = len(fm)
        counts["fm_edges_basis"] = int(len(pd.read_csv(
            cs.TABLES / "11_conservation_classes.csv",
            usecols=["fafb_present", "mcns_present"]).query(
            "fafb_present == 1 and mcns_present == 1")))
    else:
        fm = fm_classes()
    if "hemi" in groups:
        hemi = fm_hemi()
        counts["hemisphere"] = {cls: {"pairs": len(df)} for cls, df in hemi.items()}
        figures.update(render_hemi_heat(hemi)[0])
        figures.update(hemi_networks(hemi))
    if "relay" in groups:
        page, n = relay_pair()
        figures["relay_pair"] = page
        counts["relay_pairs"] = n
        figures["relay_resolved"], ncls = relay_resolved()
        counts["relay_resolved_classes"] = ncls
        figures["relay_allpaths"], ncls2 = relay_allpaths()
        counts["relay_allpaths_classes"] = ncls2
    if "io" in groups:
        io_paths, n_io = io_heatmaps()
        counts["io_edges"] = n_io
        counts["io_pages"] = io_paths
        figures.update({f"io_{k}": v for k, v in io_paths.items()})
    if "coverage" in groups:
        cov_figs, n_cov = coverage(fm)
        counts["coverage_pages"] = len(cov_figs)
        counts["coverage_edges"] = n_cov
        figures.update({f"coverage_{k}": v["html"]
                        for k, v in cov_figs.items()})
    if "adj1pct" in groups:
        if "hemi" not in groups:
            fm_hemi()
        _page, adj_counts = adj1pct()
        counts["adj1pct"] = adj_counts
        hemi_counts, _figs = adj1pct_hemi()
        counts["adj1pct_hemisphere"] = hemi_counts
    # page settings on every heatmap the folder carries
    for p in sorted(OUT.rglob("*_heatmap.html")):
        m149.apply_heatmap_settings(p)
    man = {
        "script": "analysis/160_clock_32types_fmshared_noBANC.py",
        "operation": "160 — FAFB+MCNS-only figure set (no BANC support)",
        "stamp": args.stamp,
        "node_colors": cs.NODE_COLORS_NOTE,
        "node_hover": "relay nodes carry per-dataset names (FAFB / MCNS / BANC) "
                      "in the node hover; class nodes add the volume count",
        "node_label_rule": "relay class nodes label MCNS(FAFB) when the two "
                           "names differ, plain MCNS when equal; BANC "
                           "spellings and multi-name sets stay in the hover",
        "edge_alpha": cs.PATH_STRENGTH_NOTE,
        "basis": "FAFB∧MCNS shared with every BANC-supported object dropped "
                 "(type edge / mirror pair / I/O edge); the relay family is "
                 "strict — paths with a BANC direct hop or a BANC-relayed "
                 "pair are dropped, so no BANC-supported object appears",
        "label_map": {"path": str(cs.LABEL_MAP.relative_to(be.PROJECT)),
                      "sha256": cs.sha256(cs.LABEL_MAP)},
        "counts": counts,
        "figures": {k: v for k, v in figures.items()},
        "page_settings": {"scale": "sqrt", "show_cell_values": "on load "
                          "(deferred toggle; the initial render must stay off)",
                          "cell_value_ignore": "0", "square_cells": True},
        "encoding": {"heatmaps": "one class: Oranges = FAFB+MCNS only; shade "
                                 "= FAFB+MCNS mean synapses; domains "
                                 "re-derived from the subset",
                     "values": "every edge weight and every matrix cell is "
                               "the FAFB+MCNS mean",
                     "relay": RELAY_NOTE,
                     "io_networks": "re-rendered with the 108 grammar; every "
                                    "edge dashed (BANC absent); files drop "
                                    "the _BANC name part"},
        "gates": ["32-label map re-pivots",
                  "every page holds only FM-only objects",
                  "each page's declared nodes/edges",
                  "the strict no-BANC relay rule (no BANC direct hop, no "
                  "BANC-relayed pair)"],
    }
    (OUT / "manifest.json").write_text(json.dumps(man, indent=2) + "\n",
                                       encoding="utf-8")
    log("[160] manifest written")
    relay_counts = m["counts"].get("adj1pct", {})
    record_md = [
        "# 160 — FMshared_noBANC: the FMshared set with no BANC support "
        f"({pd.Timestamp.now():%Y-%m-%d})",
        "",
        "**Question.** Which FAFB∧MCNS shared clock connections survive when "
        "BANC's support is removed entirely — the FAFB+MCNS-only class of "
        "`149`'s FMshared set, at the same ≥3 floor?",
        "",
        "**Basis.** The same lane tables as `149`; every page holds only "
        "objects BANC does not carry (type edge / mirror pair / I/O edge). "
        "The relay family is strict: an exact shared path survives only when "
        "neither hop has a BANC direct type edge at ≥3 and BANC does not "
        "relay the pair either; 65 shared pairs → 34 without a BANC relay → "
        "**14 pairs / 15 paths** after the hop rule (35 paths die on a "
        "BANC-supported hop).",
        "",
        "**Counts.** Type edges **109** (of 264 FM-shared); transmitter Glut "
        "78 / ACh 14 / no agreement 17; hemisphere **88 ipsi / 20 contra** "
        "(networks 216/108/88/20 edges); relay pair page **14 edges**, "
        "resolved **25 hops / 11 classes**, all-paths **27 hops / 12 "
        "classes**, all dashed; direct I/O **1,444** edges (heatmaps top 100 "
        "of 375 input / 368 output partners; top-10 networks re-rendered, "
        "files drop the `_BANC` part); coverage **12 pages on 109 edges**; "
        "adj1pct **empty** (all 9 FM-only pairs clearing >1 % use a "
        "BANC-supported hop — manifest + README only); adj1pct hemisphere "
        "**ipsi 22 / contra 8**.",
        "",
        "**Encoding.** Same page family, file names, settings and FAFB+MCNS "
        "mean values as `FMshared_BANCsupported/`; every class collapses to "
        "one (Oranges = FAFB+MCNS only); heatmap domains re-derived from the "
        "subset (the type matrix keeps 0–800); saved 64/32-node layouts "
        "reused; heatmaps open on √ / values / 0 ignored / square cells.",
        "",
        "**Outputs.** `data/clock-network-32types/FMshared_noBANC/` (16 "
        "pages, coverage/, adj1pct/, adj1pct/hemisphere/, README, manifest, "
        "5 tables).",
    ]
    rec = cs.write_record(
        f"{be.PRODUCER}-clock-network-32types-fmshared-noBANC-{args.stamp}",
        man, record_md_lines=record_md)
    log(f"[160] record: {rec.relative_to(be.PROJECT)}")
    log("[160] DONE")


if __name__ == "__main__":
    main()
