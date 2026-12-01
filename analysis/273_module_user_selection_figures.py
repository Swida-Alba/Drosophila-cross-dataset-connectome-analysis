#!/usr/bin/env python
"""273 — module-specific fig1_user_selection figures.

Question
    One six-panel, two-row figure for each module (FB, EB, optic, MB, clock,
    LH, AL) in the grammar of `data/global_dataset_comparison/figures/
    fig1_user_selection.svg`:
      row 1 (synapse count): intra-module edges per module type (log y),
          pairwise Jaccard, bilateral edge share, all vs t;
      row 2 (connection ratio): the same three metrics vs r.

How
    Brain-only ≥3 edges from the regional assignments. Module intra edges are
    canonicalized through the strict mapper (clock = type32). Sweeps are
    re-pruned at every t, as in the global figure. All volumes are brain-only,
    including MCNS–BANC.

Outputs
    data/global_dataset_comparison/figures/
        fig1_user_selection_{FB,EB,optic,MB,clock,LH,AL}.{png,svg}
    data/processed/sub_brain_regional/module_sweeps_<volume>.parquet
    records/2026-11-16_sub-brain-regional-analysis/run_manifest_273.json
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402

be.use_drocat()
import _symmetry_ratio_panel as srp  # noqa: E402
from comparison.threshold_alignment import jaccard  # noqa: E402

PROC = be.PROCESSED / "sub_brain_regional"
GLOBAL = be.PROJECT / "data" / "global_dataset_comparison"
TABLES = be.PROJECT / "data" / "sub_brain_regional" / "tables"
FIGURES = GLOBAL / "figures"
RECORD = be.PROJECT / "records" / "2026-11-16_sub-brain-regional-analysis"
MODULES = ["FB", "EB", "optic", "MB", "clock", "LH", "AL"]
VOLS = ["FAFB", "MCNS", "BANC"]
FLOORS = list(range(3, 101))
RATIOS_BP = list(range(1, 201))
PAIR_KEYS = [("FAFB", "MCNS"), ("FAFB", "BANC"), ("MCNS", "BANC")]
PAIR_LABEL = {"FAFB-MCNS": ("FAFB", "MCNS"),
              "FAFB-BANC": ("FAFB", "BANC"),
              "MCNS-BANC": ("MCNS", "BANC")}
PAIR_DIR = {
    "FAFB": be.PROCESSED / "global_dataset_comparison" / "type_graph" /
            "FAFB" / "base_pairs_index.parquet",
    "MCNS": be.PROCESSED / "global_dataset_comparison" / "type_graph" /
            "MCNS" / "mcns_brain_pairs.parquet",
    "BANC": be.PROCESSED / "global_dataset_comparison" / "type_graph" /
            "BANC" / "banc_brain_pairs.parquet",
}


def load_250():
    spec = importlib.util.spec_from_file_location(
        "m250", Path(__file__).with_name("250_intra_clock_threshold_sweep.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def build_edges(vol: str):
    a = pl.read_parquet(PROC / f"module_assignments_{vol}.parquet")
    a = a.with_columns(
        pl.col("bodyId").cast(pl.Utf8),
        pl.col("module").cast(pl.Utf8),
        pl.col("module_type").cast(pl.Utf8))
    e = (pl.scan_parquet(PAIR_DIR[vol])
         .select("bodyId_pre", "bodyId_post", "weight")
         .with_columns(
             pl.col("bodyId_pre").cast(pl.Utf8),
             pl.col("bodyId_post").cast(pl.Utf8),
             pl.col("weight").cast(pl.Int64))
         .filter((pl.col("weight") >= 3)
                 & (pl.col("bodyId_pre") != pl.col("bodyId_post")))
         .collect())
    pre = a.select("bodyId", "module", "module_type", "typed").rename(
        {"bodyId": "bodyId_pre", "module": "module_pre",
         "module_type": "type_pre", "typed": "pre_typed"})
    post = a.select("bodyId", "module", "module_type", "typed").rename(
        {"bodyId": "bodyId_post", "module": "module_post",
         "module_type": "type_post", "typed": "post_typed"})
    x = (e.join(pre, on="bodyId_pre", how="inner")
         .join(post, on="bodyId_post", how="inner")
         .filter(pl.col("pre_typed") & pl.col("post_typed")))
    # Strict canonical keys.
    mp = pd.read_csv(GLOBAL / "tables" / "mapping_native_types.csv")
    mp = mp[mp.volume == vol]
    key = {str(r.native_type): str(r.canonical_key)
           for r in mp.itertuples(index=False)}
    inv = pd.read_csv(TABLES / "02_module_type_inventory.csv")
    for ck in inv[inv.module == "clock"].module_type.astype(str):
        key[ck] = ck
    km = pl.DataFrame({"type": list(key), "ckey": list(key.values())})
    x = (x.join(km.rename({"type": "type_pre", "ckey": "ckey_pre"}),
                on="type_pre", how="left")
         .join(km.rename({"type": "type_post", "ckey": "ckey_post"}),
               on="type_post", how="left")
         .with_columns(
             pl.coalesce(pl.col("ckey_pre"),
                         pl.concat_str([pl.lit(f"{vol}::"), pl.col("type_pre")])
                         ).alias("key_pre"),
             pl.coalesce(pl.col("ckey_post"),
                         pl.concat_str([pl.lit(f"{vol}::"), pl.col("type_post")])
                         ).alias("key_post")))
    x = x.filter((pl.col("module_pre") == pl.col("module_post"))
                 & pl.col("module_pre").is_in(MODULES))
    return x


def module_edges(x: pl.DataFrame, t: int):
    g = (x.filter(pl.col("weight") >= t)
         .group_by(["module_pre", "key_pre", "key_post"])
         .agg(pl.col("weight").sum().alias("weight")))
    out = {}
    for mod in MODULES:
        sub = g.filter(pl.col("module_pre") == mod)
        out[mod] = {f"{a}\x1f{b}": float(w) for a, b, w in
                    zip(sub["key_pre"], sub["key_post"], sub["weight"])}
    return out


def main() -> int:
    FIGURES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    scope = pd.read_csv(TABLES / "03_module_scope.csv")
    symmetry = pd.read_csv(TABLES / "18_module_symmetry_ratio.csv")
    ntypes = {(r.volume, r.module): int(r.n_types)
              for r in scope.itertuples(index=False)}
    sweeps = {v: {m: {} for m in MODULES} for v in VOLS}
    ratio_edges = {v: {m: {} for m in MODULES} for v in VOLS}
    ratio_weights = {v: {m: {} for m in MODULES} for v in VOLS}

    for vol in VOLS:
        print(f"[273] edges {vol}")
        x = build_edges(vol)
        x.write_parquet(PROC / f"module_sweeps_{vol}.parquet")
        # Full canonical denominator at t=3.
        full = (x.filter(pl.col("weight") >= 3)
                .group_by("key_post")
                .agg(pl.col("weight").sum().alias("den")))
        den = dict(zip(full["key_post"], full["den"]))
        for t in FLOORS:
            sweeps[vol] = sweeps[vol]
            me = module_edges(x, t)
            for mod in MODULES:
                sweeps[vol][mod][t] = me[mod]
        # Ratio base at t=3.
        me3 = module_edges(x, 3)
        for mod in MODULES:
            for k, w in me3[mod].items():
                post = k.split("\x1f")[1]
                r = w / den.get(post, 0) if den.get(post, 0) else 0.0
                ratio_edges[vol][mod][k] = r
                ratio_weights[vol][mod][k] = w
        print(f"[273] {vol}: t3 module edges " + ", ".join(
            f"{m}={len(me3[m])}" for m in MODULES))

    m = load_250()
    m._mpl()
    m.FIGURES = FIGURES
    for mod in MODULES:
        fig, axes = m._panel_fig(3, nrows=2)
        # Jaccard is 0-0.5 when all values fit; 0-1 when a module exceeds it.
        vals = []
        for a, b in PAIR_KEYS:
            for t in FLOORS:
                vals.append(jaccard(set(sweeps[a][mod][t]),
                                    set(sweeps[b][mod][t])))
            for bp in RATIOS_BP:
                r = bp / 1000
                sa = {k for k, v in ratio_edges[a][mod].items() if v >= r}
                sb = {k for k, v in ratio_edges[b][mod].items() if v >= r}
                vals.append(jaccard(sa, sb))
        jmax = 1.0 if any(v is not None and v > 0.5 for v in vals) else 0.5
        jticks = ([0, 0.2, 0.4, 0.6, 0.8, 1.0] if jmax == 1.0
                  else [0, 0.1, 0.2, 0.3, 0.4, 0.5])
        # Panel 1: per-type E(t).
        ax = axes[0]
        for ds in VOLS:
            ys = [len(sweeps[ds][mod][t]) / ntypes[(ds, mod)]
                  for t in FLOORS]
            ys = [y if y > 0 else np.nan for y in ys]
            m._line(ax, FLOORS, ys, m.THEME[ds], ds, f"series-{ds}",
                    marker=m.DS_MARKER[ds], alpha=0.4)
        ax.set_yscale("log")
        ax.set_ylim(0.1, 200)
        ax.set_yticks([0.1, 1, 10, 100])
        ax.set_yticklabels(["0.1", "1", "10", "100"])
        ax.minorticks_off()
        ax.set_xlim(2.0, 101.0)
        ax.set_xticks([3, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100])
        ax.set_xlabel("synapse-count threshold t")
        ax.set_ylabel("edges per module type (log)")
        ax.legend(frameon=False, loc="upper right").set_gid("legend")
        m._despine(ax)

        # Panel 2: Jaccard(t).
        ax = axes[1]
        for a, b in PAIR_KEYS:
            xs, ys = [], []
            for t in FLOORS:
                ja = jaccard(set(sweeps[a][mod][t]), set(sweeps[b][mod][t]))
                if ja is not None:
                    xs.append(t)
                    ys.append(ja)
            m._line(ax, xs, ys, m.PAIR_HUE[(a, b)],
                    m.PAIR_LABEL[(a, b)], f"series-jaccard-{a}-{b}",
                    marker=m.PAIR_MARKER[(a, b)], alpha=0.6)
        ax.set_ylim(0, jmax)
        ax.set_yticks(jticks)
        ax.set_xlim(2.0, 101.0)
        ax.set_xticks([3, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100])
        ax.set_xlabel("synapse-count threshold t")
        ax.set_ylabel("similarity")
        ax.legend(frameon=False, loc="upper left", fontsize=6.6).set_gid("legend")
        m._despine(ax)

        # Panel 3: bilateral edge share(t).
        srp.draw(m, axes[2], symmetry[symmetry.module == mod], "synapse", mod)

        # Panel 4: per-type E(r).
        ax = axes[3]
        for ds in VOLS:
            ys = []
            for bp in RATIOS_BP:
                r = bp / 1000
                n = sum(1 for v in ratio_edges[ds][mod].values() if v >= r)
                v = n / ntypes[(ds, mod)]
                ys.append(v if v > 0 else np.nan)
            m._line(ax, [bp / 10 for bp in RATIOS_BP], ys, m.THEME[ds], ds,
                    f"series-{ds}", marker=m.DS_MARKER[ds], alpha=0.4)
        ax.set_yscale("log")
        ax.set_ylim(0.1, 200)
        ax.set_yticks([0.1, 1, 10, 100])
        ax.set_yticklabels(["0.1", "1", "10", "100"])
        ax.minorticks_off()
        ax.set_xlim(-0.2, 20.2)
        ax.set_xticks([0.1, 5, 10, 15, 20])
        ax.set_xticklabels(["0.1", "5", "10", "15", "20"])
        ax.set_xlabel("adj. ratio threshold r (%)")
        ax.set_ylabel("edges per module type (log)")
        ax.legend(frameon=False, loc="upper right").set_gid("legend")
        m._despine(ax)

        # Panel 5: Jaccard(r).
        ax = axes[4]
        for a, b in PAIR_KEYS:
            xs, ys = [], []
            for bp in RATIOS_BP:
                r = bp / 1000
                sa = {k for k, v in ratio_edges[a][mod].items() if v >= r}
                sb = {k for k, v in ratio_edges[b][mod].items() if v >= r}
                ja = jaccard(sa, sb)
                if ja is not None:
                    xs.append(bp / 10)
                    ys.append(ja)
            m._line(ax, xs, ys, m.PAIR_HUE[(a, b)],
                    m.PAIR_LABEL[(a, b)], f"series-jaccard-{a}-{b}",
                    marker=m.PAIR_MARKER[(a, b)], alpha=0.6)
        ax.set_ylim(0, jmax)
        ax.set_yticks(jticks)
        ax.set_xlim(-0.2, 20.2)
        ax.set_xticks([0.1, 5, 10, 15, 20])
        ax.set_xticklabels(["0.1", "5", "10", "15", "20"])
        ax.set_xlabel("adj. ratio threshold r (%)")
        ax.set_ylabel("similarity")
        ax.legend(frameon=False, loc="upper left", fontsize=6.6).set_gid("legend")
        m._despine(ax)

        # Panel 6: bilateral edge share(r).
        srp.draw(m, axes[5], symmetry[symmetry.module == mod], "ratio", mod)

        _, svg = m._save(fig, f"fig1_user_selection_{mod}")
        if svg.read_text().count('id="panel_') != 6:
            raise SystemExit(
                f"[273] {mod}: expected six panel_N groups in the SVG")
        print(f"[273] {mod} figure")

    # Audits: every panel-2/5 Jaccard input is an aggregated canonical
    # type-pair set.  The mapper coverage table records which status produced
    # each non-clock key.
    count_rows, jac_rows, map_rows = [], [], []
    inv = pd.read_csv(TABLES / "02_module_type_inventory.csv")
    mp = pd.read_csv(GLOBAL / "tables" / "mapping_native_types.csv")
    for mod in MODULES:
        for vol in VOLS:
            sub = inv[(inv.volume == vol) & (inv.module == mod)]
            if mod == "clock":
                status = sub.module_type.map(lambda _: "clock32")
                keys = sub.module_type.astype(str)
            else:
                st = {(r.volume, r.native_type): r.mapper_status
                      for r in mp.itertuples(index=False)}
                ck = {(r.volume, r.native_type): r.canonical_key
                      for r in mp.itertuples(index=False)}
                status = sub.native_type.map(lambda t: st.get((vol, t), "unmapped"))
                keys = sub.native_type.map(lambda t: ck.get((vol, t), f"{vol}::{t}"))
            counts = status.value_counts().to_dict()
            map_rows.append({
                "volume": vol, "module": mod,
                "n_types": len(sub), "canonical_keys": int(keys.nunique()),
                "clock32": counts.get("clock32", 0),
                "mapped": counts.get("mapped", 0),
                "native": counts.get("native", 0),
                "evidence_only": counts.get("evidence_only", 0),
                "conflict": counts.get("conflict", 0),
                "unmapped": counts.get("unmapped", 0),
            })
            for t in FLOORS:
                count_rows.append({
                    "volume": vol, "module": mod, "axis": "synapse",
                    "threshold": t, "type_edges": len(sweeps[vol][mod][t]),
                    "type_edge_weight": int(sum(sweeps[vol][mod][t].values())),
                })
            for bp in RATIOS_BP:
                r = bp / 1000
                ks = [k for k, v in ratio_edges[vol][mod].items() if v >= r]
                count_rows.append({
                    "volume": vol, "module": mod, "axis": "ratio",
                    "threshold": bp, "type_edges": len(ks),
                    "type_edge_weight": int(sum(ratio_weights[vol][mod][k]
                                                for k in ks)),
                })
        for a, b in PAIR_KEYS:
            for t in FLOORS:
                sa, sb = set(sweeps[a][mod][t]), set(sweeps[b][mod][t])
                ja = jaccard(sa, sb)
                jac_rows.append({
                    "module": mod, "axis": "synapse", "threshold": t,
                    "volume_a": a, "volume_b": b,
                    "type_edges_a": len(sa), "type_edges_b": len(sb),
                    "shared_type_edges": len(sa & sb),
                    "jaccard": ja,
                })
            for bp in RATIOS_BP:
                r = bp / 1000
                sa = {k for k, v in ratio_edges[a][mod].items() if v >= r}
                sb = {k for k, v in ratio_edges[b][mod].items() if v >= r}
                ja = jaccard(sa, sb)
                jac_rows.append({
                    "module": mod, "axis": "ratio", "threshold": bp,
                    "volume_a": a, "volume_b": b,
                    "type_edges_a": len(sa), "type_edges_b": len(sb),
                    "shared_type_edges": len(sa & sb),
                    "jaccard": ja,
                })
    pd.DataFrame(count_rows).to_csv(
        TABLES / "13_module_sweep_type_edges.csv", index=False)
    pd.DataFrame(jac_rows).to_csv(
        TABLES / "14_module_jaccard_audit.csv", index=False)
    pd.DataFrame(map_rows).to_csv(
        TABLES / "15_module_mapper_coverage.csv", index=False)

    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/273_module_user_selection_figures.py",
        "modules": MODULES,
        "outputs": [str(FIGURES / f"fig1_user_selection_{m}.{ext}")
                    for m in MODULES for ext in ("png", "svg")],
        "audits": [str(TABLES / "13_module_sweep_type_edges.csv"),
                   str(TABLES / "14_module_jaccard_audit.csv"),
                   str(TABLES / "15_module_mapper_coverage.csv"),
                   str(TABLES / "18_module_symmetry_ratio.csv")],
        "panel_2_5_basis": "aggregated canonical type-pair edges",
        "bilateral_edge_share": "n_shared / n_type_edges per module; shared = "
                                "type edge with both L and R presynaptic bodyIds",
        "panels": ["per-type E(t)", "Jaccard(t)", "bilateral edge share(t)",
                   "per-type E(r)", "Jaccard(r)", "bilateral edge share(r)"],
        "layout": "2 rows x 3 columns; row 1 synapse count, row 2 ratio",
    }
    (RECORD / "run_manifest_273.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print("[273] done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
