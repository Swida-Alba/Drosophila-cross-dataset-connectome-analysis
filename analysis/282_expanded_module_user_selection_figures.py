#!/usr/bin/env python
"""282 — six-panel comparator figures for CX, VNC and SEZ.

Question
    For the three new top-level modules, how do the threshold curves behave on
    the synapse-count and connection-ratio axes: edges per module type,
    pairwise Jaccard, and bilateral edge share? VNC has no FAFB series.

How
    Reuse 278's expanded assignments and brain+VNC edge union; aggregate to
    canonical type edges and re-prune at every t/r. The layout is the same
    2-row × 3-column grammar as the published module figures.

Outputs
    data/sub_brain_regional_expanded/figures/
        fig1_user_selection_{CX,VNC,SEZ}.{png,svg}
    records/2026-11-16_expanded-region-modules/run_manifest_282.json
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

OUT = be.PROJECT / "data" / "sub_brain_regional_expanded"
FIGURES = OUT / "figures"
TABLES = OUT / "tables"
PROC = be.PROCESSED / "sub_brain_regional_expanded"
RECORD = be.PROJECT / "records" / "2026-11-16_expanded-region-modules"
MODULES = ["CX", "VNC", "SEZ"]
VOLS = ["FAFB", "MCNS", "BANC"]
FLOORS = list(range(3, 101))
RATIOS_BP = list(range(1, 201))
PAIR_KEYS = [("FAFB", "MCNS"), ("FAFB", "BANC"), ("MCNS", "BANC")]
PAIR_LABEL = {("FAFB", "MCNS"): "FAFB–MCNS",
              ("FAFB", "BANC"): "FAFB–BANC",
              ("MCNS", "BANC"): "MCNS–BANC"}
SIDE_COL = {"FAFB": "hemisphere", "MCNS": "somaSide", "BANC": "Soma side"}
SAFE = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
        "BANC": "banc_v888"}


def load_250():
    spec = importlib.util.spec_from_file_location(
        "m250", Path(__file__).with_name("250_intra_clock_threshold_sweep.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_278():
    spec = importlib.util.spec_from_file_location(
        "m278", Path(__file__).with_name("278_expanded_module_connectivity.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def side_frame(vol: str) -> pl.DataFrame:
    d = pl.read_parquet(
        be.NEURON_INDEXES / SAFE[vol] / "neuron_index.parquet",
        columns=["bodyId", SIDE_COL[vol]])
    return (d.with_columns(
        pl.col("bodyId").cast(pl.Utf8, strict=False),
        pl.col(SIDE_COL[vol]).cast(pl.Utf8, strict=False).alias("side_raw"))
        .with_columns(
            pl.when(pl.col("side_raw").is_in(["left", "L"])).then(pl.lit("L"))
            .when(pl.col("side_raw").is_in(["right", "R"])).then(pl.lit("R"))
            .otherwise(pl.lit("U")).alias("pre_side"))
        .select("bodyId", "pre_side"))


def key_map(vol: str) -> dict:
    mp = pd.read_csv(
        be.PROJECT / "data" / "global_dataset_comparison" / "tables" /
        "mapping_native_types.csv")
    mp = mp[mp.volume == vol]
    return {str(r.native_type): str(r.canonical_key)
            for r in mp.itertuples(index=False)}


def add_keys(x: pl.DataFrame, vol: str) -> pl.DataFrame:
    key = key_map(vol)
    km = pl.DataFrame({"type": list(key), "ckey": list(key.values())})
    return (x.join(km.rename({"type": "type_pre", "ckey": "key_pre"}),
                   on="type_pre", how="left")
            .join(km.rename({"type": "type_post", "ckey": "key_post"}),
                  on="type_post", how="left")
            .with_columns(
                pl.coalesce(pl.col("key_pre"),
                            pl.concat_str([pl.lit(f"{vol}::"),
                                           pl.col("type_pre")])).alias("key_pre"),
                pl.coalesce(pl.col("key_post"),
                            pl.concat_str([pl.lit(f"{vol}::"),
                                           pl.col("type_post")])).alias("key_post")))


def main() -> int:
    FIGURES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    m = load_250()
    m._mpl()
    m.FIGURES = FIGURES
    m278 = load_278()
    sweeps = {v: {mod: {} for mod in MODULES} for v in VOLS}
    ratio_edges = {v: {mod: {} for mod in MODULES} for v in VOLS}
    share = {v: {mod: {"synapse": [], "ratio": []} for mod in MODULES}
             for v in VOLS}

    for vol in VOLS:
        print(f"[282] edges {vol}")
        a = m278.load_assign(vol)
        x_all = add_keys(m278.attach(m278.load_edges(vol, a), a, vol), vol)
        x_all = (x_all.filter(pl.col("pre_typed") & pl.col("post_typed"))
                 .join(side_frame(vol).rename({"bodyId": "bodyId_pre"}),
                       on="bodyId_pre", how="left")
                 .with_columns(pl.col("pre_side").fill_null("U")))
        x = x_all.filter((pl.col("module_pre") == pl.col("module_post"))
                         & pl.col("module_pre").is_in(MODULES))
        den = (x_all.filter(pl.col("weight") >= 3)
               .group_by("key_post")
               .agg(pl.col("weight").sum().alias("den")))

        for mod in MODULES:
            sub = x.filter(pl.col("module_pre") == mod)
            for t in FLOORS:
                g = (sub.filter(pl.col("weight") >= t)
                     .group_by(["key_pre", "key_post"])
                     .agg(pl.col("weight").sum().alias("weight")))
                sweeps[vol][mod][t] = {
                    f"{a}\x1f{b}": float(w)
                    for a, b, w in zip(g["key_pre"], g["key_post"], g["weight"])}
            base = (sub.filter(pl.col("weight") >= 3)
                    .group_by(["key_pre", "key_post"])
                    .agg(pl.col("weight").sum().alias("weight"),
                         (pl.col("pre_side") == "L").any().alias("has_L"),
                         (pl.col("pre_side") == "R").any().alias("has_R")))
            base = (base.join(den, on="key_post", how="left")
                    .with_columns((pl.col("weight") / pl.col("den")).alias("ratio")))
            for bp in RATIOS_BP:
                g = base.filter(pl.col("ratio") >= bp / 1000)
                ratio_edges[vol][mod][bp] = {
                    f"{a}\x1f{b}": float(w)
                    for a, b, w in zip(g["key_pre"], g["key_post"], g["weight"])}
            # Bilateral share, both axes.
            for t in FLOORS:
                g = (sub.filter(pl.col("weight") >= t)
                     .group_by(["key_pre", "key_post"])
                     .agg((pl.col("pre_side") == "L").any().alias("has_L"),
                          (pl.col("pre_side") == "R").any().alias("has_R")))
                n = g.height
                nsh = int((g["has_L"] & g["has_R"]).sum()) if n else 0
                share[vol][mod]["synapse"].append({
                    "volume": vol, "module": mod, "axis": "synapse",
                    "threshold": t, "n_type_edges": n, "n_shared": nsh,
                    "bilateral_edge_share": nsh / n if n else None})
            for bp in RATIOS_BP:
                g = base.filter(pl.col("ratio") >= bp / 1000)
                n = g.height
                nsh = int((g["has_L"] & g["has_R"]).sum()) if n else 0
                share[vol][mod]["ratio"].append({
                    "volume": vol, "module": mod, "axis": "ratio",
                    "threshold": bp, "n_type_edges": n, "n_shared": nsh,
                    "bilateral_edge_share": nsh / n if n else None})
        print(f"[282] {vol}: " + ", ".join(
            f"{m}={len(sweeps[vol][m][3])}" for m in MODULES))

    all_share = []
    for vol in VOLS:
        for mod in MODULES:
            all_share += share[vol][mod]["synapse"] + share[vol][mod]["ratio"]
    pd.DataFrame(all_share).to_csv(
        TABLES / "14_expanded_bilateral_edge_share.csv", index=False)

    for mod in MODULES:
        present = [v for v in VOLS if sweeps[v][mod][3]]
        # Jaccard scale.
        vals = []
        for a, b in PAIR_KEYS:
            if a not in present or b not in present:
                continue
            for t in FLOORS:
                vals.append(jaccard(set(sweeps[a][mod][t]),
                                    set(sweeps[b][mod][t])))
            for bp in RATIOS_BP:
                sa = set(ratio_edges[a][mod][bp])
                sb = set(ratio_edges[b][mod][bp])
                vals.append(jaccard(sa, sb))
        jmax = 1.0 if any(v is not None and v > 0.5 for v in vals) else 0.5
        jticks = ([0, 0.2, 0.4, 0.6, 0.8, 1.0] if jmax == 1.0
                  else [0, 0.1, 0.2, 0.3, 0.4, 0.5])
        fig, axes = m._panel_fig(3, nrows=2)
        # Panel 1: E(t).
        ax = axes[0]
        for ds in present:
            ys = [len(sweeps[ds][mod][t]) for t in FLOORS]
            npresent = max(int(pd.read_csv(TABLES / "03_module_scope.csv")
                               .query("volume == @ds and module == @mod")
                               ["n_types"].iloc[0]), 1)
            ys = [y / npresent if y else np.nan for y in ys]
            m._line(ax, FLOORS, ys, m.THEME[ds], ds, f"series-{ds}",
                    marker=m.DS_MARKER[ds], alpha=0.4)
        ax.set_yscale("log")
        ax.set_ylim(0.1, 200)
        ax.set_yticks([0.1, 1, 10, 100])
        ax.set_yticklabels(["0.1", "1", "10", "100"])
        ax.minorticks_off()
        ax.set_xlim(2, 101)
        ax.set_xticks([3, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100])
        ax.set_xlabel("synapse-count threshold t")
        ax.set_ylabel("edges per module type (log)")
        ax.legend(frameon=False, loc="upper right").set_gid("legend")
        m._despine(ax)

        # Panel 2: Jaccard(t).
        ax = axes[1]
        for a, b in PAIR_KEYS:
            if a not in present or b not in present:
                continue
            xs, ys = [], []
            for t in FLOORS:
                ja = jaccard(set(sweeps[a][mod][t]), set(sweeps[b][mod][t]))
                if ja is not None:
                    xs.append(t)
                    ys.append(ja)
            m._line(ax, xs, ys, m.PAIR_HUE[(a, b)], PAIR_LABEL[(a, b)],
                    f"series-jaccard-{a}-{b}", marker=m.PAIR_MARKER[(a, b)],
                    alpha=0.6)
        ax.set_ylim(0, jmax)
        ax.set_yticks(jticks)
        ax.set_xlim(2, 101)
        ax.set_xticks([3, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100])
        ax.set_xlabel("synapse-count threshold t")
        ax.set_ylabel("similarity")
        ax.legend(frameon=False, loc="upper left", fontsize=6.6).set_gid("legend")
        m._despine(ax)

        # Panel 3: bilateral share(t).
        share_df = pd.DataFrame(all_share)
        share_df = share_df[(share_df.module == mod) &
                            (share_df.volume.isin(present))]
        srp.draw(m, axes[2], share_df, "synapse", mod)

        # Panel 4: E(r).
        ax = axes[3]
        for ds in present:
            ys = []
            for bp in RATIOS_BP:
                ys.append(len(ratio_edges[ds][mod][bp]))
            npresent = max(int(pd.read_csv(TABLES / "03_module_scope.csv")
                               .query("volume == @ds and module == @mod")
                               ["n_types"].iloc[0]), 1)
            ys = [y / npresent if y else np.nan for y in ys]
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
            if a not in present or b not in present:
                continue
            xs, ys = [], []
            for bp in RATIOS_BP:
                ja = jaccard(set(ratio_edges[a][mod][bp]),
                             set(ratio_edges[b][mod][bp]))
                if ja is not None:
                    xs.append(bp / 10)
                    ys.append(ja)
            m._line(ax, xs, ys, m.PAIR_HUE[(a, b)], PAIR_LABEL[(a, b)],
                    f"series-jaccard-{a}-{b}", marker=m.PAIR_MARKER[(a, b)],
                    alpha=0.6)
        ax.set_ylim(0, jmax)
        ax.set_yticks(jticks)
        ax.set_xlim(-0.2, 20.2)
        ax.set_xticks([0.1, 5, 10, 15, 20])
        ax.set_xticklabels(["0.1", "5", "10", "15", "20"])
        ax.set_xlabel("adj. ratio threshold r (%)")
        ax.set_ylabel("similarity")
        ax.legend(frameon=False, loc="upper left", fontsize=6.6).set_gid("legend")
        m._despine(ax)

        # Panel 6: bilateral share(r).
        srp.draw(m, axes[5], share_df, "ratio", mod)
        _, svg = m._save(fig, f"fig1_user_selection_{mod}")
        if svg.read_text().count('id="panel_') != 6:
            raise SystemExit(f"[282] {mod}: expected six panel_N groups")
        print(f"[282] {mod} figure")

    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/282_expanded_module_user_selection_figures.py",
        "modules": MODULES,
        "outputs": [str(FIGURES / f"fig1_user_selection_{m}.{ext}")
                    for m in MODULES for ext in ("png", "svg")],
        "panels": ["per-type E(t)", "Jaccard(t)", "bilateral edge share(t)",
                   "per-type E(r)", "Jaccard(r)", "bilateral edge share(r)"],
        "vnc_note": "VNC has no FAFB series; only MCNS–BANC is drawn",
    }
    (RECORD / "run_manifest_282.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print("[282] done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
