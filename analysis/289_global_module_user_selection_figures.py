#!/usr/bin/env python
"""289 — six-panel comparator figures for the four global compartments.

Question
    How do optic, central brain, VNC and GNG/SEZ behave on the synapse and
    connection-ratio axes: edges per type, Jaccard of edges and symmetry
    score? VNC has no FAFB series.

How
    Reuse 286's four-module assignments and brain+VNC edge union. Canonical
    keys are the strict mapper, with clock types kept at their 32-label keys.
    Layout is the same 2-row × 3-column grammar as the published module figures.

Outputs
    data/global_module_compartments/figures/
        fig1_user_selection_{optic,central_brain,VNC,GNG-SEZ}.{png,svg}
    records/2026-11-16_global-module-compartments/run_manifest_289.json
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

OUT = be.PROJECT / "data" / "global_module_compartments"
FIGURES = OUT / "figures"
TABLES = OUT / "tables"
RECORD = be.PROJECT / "records" / "2026-11-16_global-module-compartments"
EXP_PROC = be.PROCESSED / "sub_brain_regional_expanded"
MODULES = ["optic", "central_brain", "VNC", "GNG/SEZ"]
VOLS = ["FAFB", "MCNS", "BANC"]
FLOORS = list(range(3, 101))
SYN_TICKS = [3, 25, 50, 75, 100]
RATIOS_BP = list(range(1, 201))
PAIR_KEYS = [("FAFB", "MCNS"), ("FAFB", "BANC"), ("MCNS", "BANC")]
PAIR_LABEL = {k: f"{k[0]}–{k[1]}" for k in PAIR_KEYS}
SAFE = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
        "BANC": "banc_v888"}
SIDE_COL = {"FAFB": "hemisphere", "MCNS": "somaSide", "BANC": "Soma side"}


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(file))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def side_frame(vol):
    d = pl.read_parquet(
        be.NEURON_INDEXES / SAFE[vol] / "neuron_index.parquet",
        columns=["bodyId", SIDE_COL[vol]])
    return (d.with_columns(
        pl.col("bodyId").cast(pl.Utf8),
        pl.col(SIDE_COL[vol]).cast(pl.Utf8).alias("_s"))
        .with_columns(
            pl.when(pl.col("_s").is_in(["left", "L"])).then(pl.lit("L"))
            .when(pl.col("_s").is_in(["right", "R"])).then(pl.lit("R"))
            .otherwise(pl.lit("U")).alias("pre_side"))
        .select("bodyId", "pre_side"))


def key_map(vol, clock_types):
    m = pd.read_csv(be.PROJECT / "data" / "global_dataset_comparison" /
                    "tables" / "mapping_native_types.csv")
    m = m[m.volume == vol]
    key = {str(r.native_type): str(r.canonical_key)
           for r in m.itertuples(index=False)}
    for t in clock_types:
        key[t] = t
    return key


def main() -> int:
    FIGURES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    m = load("m250", "250_intra_clock_threshold_sweep.py")
    m._mpl(); m.FIGURES = FIGURES
    m278 = load("m278", "278_expanded_module_connectivity.py")
    m286 = load("m286", "286_global_module_connectivity.py")
    sweeps = {v: {mod: {} for mod in MODULES} for v in VOLS}
    ratio_edges = {v: {mod: {} for mod in MODULES} for v in VOLS}
    shares = []
    for vol in VOLS:
        print(f"[289] {vol}")
        a = m286.load_all(vol)
        x_all = m278.attach(m278.load_edges(vol, a), a, vol)
        x_all = x_all.filter(pl.col("pre_typed") & pl.col("post_typed"))
        old = pl.read_parquet(
            EXP_PROC / f"module_assignments_expanded_{vol}.parquet").select(
                pl.col("bodyId").cast(pl.Utf8), "module", "module_type")
        clock_types = set(old.filter(pl.col("module") == "clock")["module_type"].to_list())
        key = key_map(vol, clock_types)
        km = pl.DataFrame({"type": list(key), "ckey": list(key.values())})
        x_all = (x_all.join(km.rename({"type": "type_pre", "ckey": "key_pre"}),
                            on="type_pre", how="left")
                 .join(km.rename({"type": "type_post", "ckey": "key_post"}),
                       on="type_post", how="left")
                 .with_columns(
                     pl.coalesce("key_pre", pl.concat_str([pl.lit(f"{vol}::"), pl.col("type_pre")])).alias("key_pre"),
                     pl.coalesce("key_post", pl.concat_str([pl.lit(f"{vol}::"), pl.col("type_post")])).alias("key_post")))
        x_all = x_all.join(side_frame(vol).rename({"bodyId": "bodyId_pre"}),
                           on="bodyId_pre", how="left").with_columns(
                                   pl.col("pre_side").fill_null("U"))
        x = x_all.filter((pl.col("module_pre") == pl.col("module_post"))
                         & pl.col("module_pre").is_in(MODULES))
        den = (x_all.filter(pl.col("weight") >= 3).group_by("key_post")
               .agg(pl.col("weight").sum().alias("den")))
        for mod in MODULES:
            sub = x.filter(pl.col("module_pre") == mod)
            for t in FLOORS:
                g = (sub.filter(pl.col("weight") >= t)
                     .group_by(["key_pre", "key_post"])
                     .agg(pl.col("weight").sum().alias("weight")))
                sweeps[vol][mod][t] = {f"{a}\x1f{b}": float(w) for a, b, w in
                                       zip(g["key_pre"], g["key_post"], g["weight"])}
            base = (sub.filter(pl.col("weight") >= 3)
                    .group_by(["key_pre", "key_post"])
                    .agg(pl.col("weight").sum().alias("weight"),
                         (pl.col("pre_side") == "L").any().alias("has_L"),
                         (pl.col("pre_side") == "R").any().alias("has_R")))
            base = base.join(den, on="key_post", how="left").with_columns(
                (pl.col("weight") / pl.col("den")).alias("ratio"))
            for bp in RATIOS_BP:
                g = base.filter(pl.col("ratio") >= bp / 1000)
                ratio_edges[vol][mod][bp] = {f"{a}\x1f{b}": float(w)
                                             for a, b, w in zip(g["key_pre"], g["key_post"], g["weight"])}
            for t in FLOORS:
                g = (sub.filter(pl.col("weight") >= t)
                     .group_by(["key_pre", "key_post"])
                     .agg((pl.col("pre_side") == "L").any().alias("has_L"),
                          (pl.col("pre_side") == "R").any().alias("has_R")))
                n = g.height; ns = int((g["has_L"] & g["has_R"]).sum()) if n else 0
                shares.append({"volume": vol, "module": mod, "axis": "synapse",
                               "threshold": t, "n_type_edges": n,
                               "n_shared": ns, "bilateral_edge_share": ns / n if n else None})
            for bp in RATIOS_BP:
                g = base.filter(pl.col("ratio") >= bp / 1000)
                n = g.height; ns = int((g["has_L"] & g["has_R"]).sum()) if n else 0
                shares.append({"volume": vol, "module": mod, "axis": "ratio",
                               "threshold": bp, "n_type_edges": n,
                               "n_shared": ns, "bilateral_edge_share": ns / n if n else None})
        print(f"[289] {vol}: " + ", ".join(f"{q}={len(sweeps[vol][q][3])}" for q in MODULES))
    share_df = pd.DataFrame(shares)
    share_df.to_csv(TABLES / "12_global_module_bilateral_edge_share.csv", index=False)
    for mod in MODULES:
        present = [v for v in VOLS if sweeps[v][mod][3]]
        vals = []
        for a, b in PAIR_KEYS:
            if a not in present or b not in present:
                continue
            for t in FLOORS:
                vals.append(jaccard(set(sweeps[a][mod][t]), set(sweeps[b][mod][t])))
            for bp in RATIOS_BP:
                vals.append(jaccard(set(ratio_edges[a][mod][bp]), set(ratio_edges[b][mod][bp])))
        jmax = 1.0 if any(v is not None and v > 0.5 for v in vals) else 0.5
        jticks = [0, 0.2, 0.4, 0.6, 0.8, 1.0] if jmax == 1.0 else [0, 0.1, 0.2, 0.3, 0.4, 0.5]
        fig, axes = m._panel_fig(3, nrows=2)
        # Panel 1
        ax = axes[0]
        for ds in present:
            ntypes = max(int(pd.read_csv(TABLES / "03_global_module_scope.csv").query(
                "volume == @ds and module == @mod")["n_types"].iloc[0]), 1)
            ys = [len(sweeps[ds][mod][t]) / ntypes for t in FLOORS]
            ax.plot(FLOORS, [y if y else np.nan for y in ys], color=m.THEME[ds],
                    label=ds, lw=1.6, marker=m.DS_MARKER[ds], ms=2.5,
                    mec=m.THEME[ds], mfc=m.THEME[ds], alpha=0.4)
        ax.set_yscale("log"); ax.set_ylim(0.1, 200)
        ax.set_yticks([0.1, 1, 10, 100]); ax.set_yticklabels(["0.1", "1", "10", "100"])
        m._log_minor_ticks(ax)
        ax.set_xlim(2, 101); ax.set_xticks(SYN_TICKS)
        ax.set_xlabel("synapse-count threshold t"); ax.set_ylabel("edges per type")
        ax.legend(frameon=False, loc="upper right").set_gid("legend"); m._despine(ax)
        # Panel 2
        ax = axes[1]
        for a, b in PAIR_KEYS:
            if a not in present or b not in present:
                continue
            xs, ys = [], []
            for t in FLOORS:
                j = jaccard(set(sweeps[a][mod][t]), set(sweeps[b][mod][t]))
                if j is not None:
                    xs.append(t); ys.append(j)
            ax.plot(xs, ys, color=m.PAIR_HUE[(a, b)], label=PAIR_LABEL[(a, b)],
                    lw=1.6, marker=m.PAIR_MARKER[(a, b)], ms=2.5,
                    mec=m.PAIR_HUE[(a, b)], mfc=m.PAIR_HUE[(a, b)], alpha=0.6)
        ax.set_ylim(0, jmax); ax.set_yticks(jticks); ax.set_xlim(2, 101)
        ax.set_xticks(SYN_TICKS)
        ax.set_xlabel("synapse-count threshold t"); ax.set_ylabel("Jaccard of edges")
        ax.legend(frameon=False, loc="upper left", fontsize=6.6).set_gid("legend"); m._despine(ax)
        # Panel 3
        sd = share_df[(share_df.module == mod) & share_df.volume.isin(present)]
        srp.draw(m, axes[2], sd, "synapse", mod,
                 "upper right" if mod == "GNG/SEZ" else "lower right",
                 syn_ticks=SYN_TICKS)
        # Panel 4
        ax = axes[3]
        for ds in present:
            ntypes = max(int(pd.read_csv(TABLES / "03_global_module_scope.csv").query(
                "volume == @ds and module == @mod")["n_types"].iloc[0]), 1)
            ys = [len(ratio_edges[ds][mod][bp]) / ntypes for bp in RATIOS_BP]
            ax.plot([bp / 10 for bp in RATIOS_BP], [y if y else np.nan for y in ys],
                    color=m.THEME[ds], label=ds, lw=1.6, marker=m.DS_MARKER[ds],
                    ms=2.5, mec=m.THEME[ds], mfc=m.THEME[ds], alpha=0.4)
        ax.set_yscale("log"); ax.set_ylim(0.1, 200)
        ax.set_yticks([0.1, 1, 10, 100]); ax.set_yticklabels(["0.1", "1", "10", "100"])
        m._log_minor_ticks(ax)
        ax.set_xlim(-0.2, 20.2); ax.set_xticks([0.1, 5, 10, 15, 20]); ax.set_xticklabels(["0.1", "5", "10", "15", "20"])
        ax.set_xlabel("adj. ratio threshold r (%)"); ax.set_ylabel("edges per type")
        ax.legend(frameon=False, loc="upper right").set_gid("legend"); m._despine(ax)
        # Panel 5
        ax = axes[4]
        for a, b in PAIR_KEYS:
            if a not in present or b not in present:
                continue
            xs, ys = [], []
            for bp in RATIOS_BP:
                j = jaccard(set(ratio_edges[a][mod][bp]), set(ratio_edges[b][mod][bp]))
                if j is not None:
                    xs.append(bp / 10); ys.append(j)
            ax.plot(xs, ys, color=m.PAIR_HUE[(a, b)], label=PAIR_LABEL[(a, b)],
                    lw=1.6, marker=m.PAIR_MARKER[(a, b)], ms=2.5,
                    mec=m.PAIR_HUE[(a, b)], mfc=m.PAIR_HUE[(a, b)], alpha=0.6)
        ax.set_ylim(0, jmax); ax.set_yticks(jticks); ax.set_xlim(-0.2, 20.2)
        ax.set_xticks([0.1, 5, 10, 15, 20]); ax.set_xticklabels(["0.1", "5", "10", "15", "20"])
        ax.set_xlabel("adj. ratio threshold r (%)"); ax.set_ylabel("Jaccard of edges")
        ax.legend(frameon=False, loc="upper left", fontsize=6.6).set_gid("legend"); m._despine(ax)
        # Panel 6
        srp.draw(m, axes[5], sd, "ratio", mod)
        name = mod.replace("/", "-")
        _, svg = m._save(fig, f"fig1_user_selection_{name}")
        if svg.read_text().count('id="panel_') != 6:
            raise SystemExit(f"[289] {mod}: expected six panel groups")
        print(f"[289] {mod} figure")
    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/289_global_module_user_selection_figures.py",
        "modules": MODULES,
        "outputs": [str(FIGURES / f"fig1_user_selection_{m.replace('/', '-')}.{e}")
                    for m in MODULES for e in ("png", "svg")],
        "vnc_note": "VNC has no FAFB series",
    }
    (RECORD / "run_manifest_289.json").write_text(json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print("[289] done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
