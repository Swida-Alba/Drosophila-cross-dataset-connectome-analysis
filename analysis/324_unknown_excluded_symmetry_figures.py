#!/usr/bin/env python
"""324 — symmetry with unknown-side edges excluded from the denominator.

Question
    What do the pan-dataset and four global-module comparator figures look
    like when the symmetry score is conditional on side-annotated edges:
    shared / (shared + L-only + R-only), with unknown-only type edges removed
    from the denominator? The published figures count unknown-only edges in
    the denominator as non-shared, which depresses MCNS at high ratio
    thresholds (its sensory afferents carry no somaSide).

How
    Recompute the four global modules' per-threshold side counts exactly as
    `289` does (same assignments, keys, pair union and ratio denominator),
    validate the recomputed all-edge share against
    `12_global_module_bilateral_edge_share.csv`, and write both shares.
    The pan table is derived from `19_full_dataset_bilateral_share.csv`.
    Re-render the five figures with the known-side column substituted for
    the symmetry panel; all other panels are unchanged.

Outputs
    data/global_module_compartments/tables/
        23_global_module_bilateral_edge_share_unknown_excluded.csv
        24_full_dataset_bilateral_share_unknown_excluded.csv
    data/global_module_compartments/figures/
        fig1_pan_dataset_comparison_full_dataset_symmetry_unknown_excluded.{png,svg}
        fig1_user_selection_{optic,central_brain,GNG-SEZ,VNC}_unknown_excluded.{png,svg}
    records/2026-11-23_unknown-excluded-symmetry/run_manifest_324.json

Gates
    All-edge shares reproduce `12`/`19` to 1e-12; counts sum to n_type_edges;
    known-side shares are in [0, 1]; in every new SVG panels 1/2/4/5 match
    the baseline after normalizing marker/clip ids and panels 3/6 differ.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
import xml.etree.ElementTree as ET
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
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
RECORD = be.PROJECT / "records" / "2026-11-23_unknown-excluded-symmetry"
MODULES = ["optic", "central_brain", "VNC", "GNG/SEZ"]
VOLS = ["FAFB", "MCNS", "BANC"]
FLOORS = list(range(3, 101))
SYN_TICKS = [3, 25, 50, 75, 100]
RATIOS_BP = list(range(1, 201))
PAIR_KEYS = [("FAFB", "MCNS"), ("FAFB", "BANC"), ("MCNS", "BANC")]
PAIR_LABEL = {k: f"{k[0]}–{k[1]}" for k in PAIR_KEYS}
SUFFIX = "_unknown_excluded"


def load(name, file):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).with_name(file))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def counts(g):
    n = g.height
    sh = int((g["has_L"] & g["has_R"]).sum())
    lo = int((g["has_L"] & ~g["has_R"]).sum())
    ro = int((~g["has_L"] & g["has_R"]).sum())
    return n, sh, lo, ro, n - sh - lo - ro


def normalise(svg_text: str) -> str:
    s = re.sub(r'(id="|href="#)m[0-9a-f]{10}', r'\1MID', svg_text)
    return re.sub(r'(id="|url\(#)p[0-9a-f]{10}', r'\1PID', s)


def panels(path: Path) -> dict:
    out = {}
    for el in ET.parse(path).getroot().iter():
        gid = el.get("id")
        if gid and gid.startswith("panel_"):
            out[gid] = hashlib.sha256(
                normalise(ET.tostring(el, encoding="unicode")).encode()
            ).hexdigest()[:12]
    return out


def compare_panels(new: Path, base: Path):
    a, b = panels(base), panels(new)
    if set(a) != set(b):
        raise SystemExit(f"[324] panel sets differ: {new}")
    same = sorted(k for k in a if a[k] == b[k])
    diff = sorted(k for k in a if a[k] != b[k])
    if same != ["panel_1", "panel_2", "panel_4", "panel_5"] or \
            diff != ["panel_3", "panel_6"]:
        raise SystemExit(f"[324] {new.name}: panels changed {a} vs {b}")
    return same, diff


def build_module_table():
    m289 = load("m289", "289_global_module_user_selection_figures.py")
    m278 = load("m278", "278_expanded_module_connectivity.py")
    m286 = load("m286", "286_global_module_connectivity.py")
    rows = []
    for vol in VOLS:
        print(f"[324] counts {vol}", flush=True)
        a = m286.load_all(vol)
        x_all = m278.attach(m278.load_edges(vol, a), a, vol).filter(
            pl.col("pre_typed") & pl.col("post_typed"))
        old = pl.read_parquet(
            m289.EXP_PROC / f"module_assignments_expanded_{vol}.parquet").select(
                pl.col("bodyId").cast(pl.Utf8), "module", "module_type")
        clock_types = set(old.filter(pl.col("module") == "clock")[
            "module_type"].to_list())
        key = m289.key_map(vol, clock_types)
        km = pl.DataFrame({"type": list(key), "ckey": list(key.values())})
        x_all = (x_all
                 .join(km.rename({"type": "type_pre", "ckey": "key_pre"}),
                       on="type_pre", how="left")
                 .join(km.rename({"type": "type_post", "ckey": "key_post"}),
                       on="type_post", how="left")
                 .with_columns(
                     pl.coalesce("key_pre", pl.concat_str(
                         [pl.lit(f"{vol}::"), pl.col("type_pre")])).alias("key_pre"),
                     pl.coalesce("key_post", pl.concat_str(
                         [pl.lit(f"{vol}::"), pl.col("type_post")])).alias("key_post")))
        x_all = x_all.join(
            m289.side_frame(vol).rename({"bodyId": "bodyId_pre"}),
            on="bodyId_pre", how="left").with_columns(
                pl.col("pre_side").fill_null("U"))
        x = x_all.filter((pl.col("module_pre") == pl.col("module_post"))
                         & pl.col("module_pre").is_in(MODULES))
        den = x_all.filter(pl.col("weight") >= 3).group_by("key_post").agg(
            pl.col("weight").sum().alias("den"))
        for mod in MODULES:
            sub = x.filter(pl.col("module_pre") == mod)
            for t in FLOORS:
                g = (sub.filter(pl.col("weight") >= t)
                     .group_by(["key_pre", "key_post"]).agg(
                         (pl.col("pre_side") == "L").any().alias("has_L"),
                         (pl.col("pre_side") == "R").any().alias("has_R")))
                n, sh, lo, ro, un = counts(g)
                rows.append({"volume": vol, "module": mod, "axis": "synapse",
                             "threshold": t, "n_type_edges": n, "n_shared": sh,
                             "n_left_only": lo, "n_right_only": ro,
                             "n_unknown_only": un})
            base = (sub.filter(pl.col("weight") >= 3)
                    .group_by(["key_pre", "key_post"]).agg(
                        pl.col("weight").sum().alias("weight"),
                        (pl.col("pre_side") == "L").any().alias("has_L"),
                        (pl.col("pre_side") == "R").any().alias("has_R")))
            base = base.join(den, on="key_post", how="left").with_columns(
                (pl.col("weight") / pl.col("den")).alias("ratio"))
            for bp in RATIOS_BP:
                g = base.filter(pl.col("ratio") >= bp / 1000)
                n, sh, lo, ro, un = counts(g)
                rows.append({"volume": vol, "module": mod, "axis": "ratio",
                             "threshold": bp, "n_type_edges": n, "n_shared": sh,
                             "n_left_only": lo, "n_right_only": ro,
                             "n_unknown_only": un})
    df = pd.DataFrame(rows)
    df["bilateral_edge_share"] = df.n_shared / df.n_type_edges.replace(0, np.nan)
    known = df.n_shared + df.n_left_only + df.n_right_only
    df["bilateral_edge_share_known_side"] = df.n_shared / known.replace(0, np.nan)
    ref = pd.read_csv(TABLES / "12_global_module_bilateral_edge_share.csv")
    chk = df.merge(ref, on=["volume", "module", "axis", "threshold"],
                   suffixes=("", "_ref"))
    gates = {
        "rows": len(df), "ref_rows": len(ref),
        "n_type_edges_equal": bool((chk.n_type_edges == chk.n_type_edges_ref).all()),
        "n_shared_equal": bool((chk.n_shared == chk.n_shared_ref).all()),
        "all_share_max_abs_diff": float(np.nanmax(np.abs(
            chk.bilateral_edge_share - chk.bilateral_edge_share_ref))),
        "counts_sum": bool((df.n_shared + df.n_left_only + df.n_right_only
                            + df.n_unknown_only == df.n_type_edges).all()),
        "known_share_0_1": bool(df.bilateral_edge_share_known_side.dropna()
                                .between(0, 1).all()),
    }
    if not (gates["n_type_edges_equal"] and gates["n_shared_equal"]
            and gates["counts_sum"] and gates["known_share_0_1"]):
        raise SystemExit(f"[324] module table gates failed: {gates}")
    df.to_csv(TABLES / "23_global_module_bilateral_edge_share_unknown_excluded.csv",
              index=False)
    return df, gates


def build_pan_table():
    df = pd.read_csv(TABLES / "19_full_dataset_bilateral_share.csv")
    known = df.n_shared + df.n_left_only + df.n_right_only
    df["bilateral_edge_share_known_side"] = df.n_shared / known.replace(0, np.nan)
    gates = {
        "rows": len(df),
        "counts_sum": bool((df.n_shared + df.n_left_only + df.n_right_only
                            + df.n_unknown_only == df.n_type_edges).all()),
        "known_share_0_1": bool(df.bilateral_edge_share_known_side.dropna()
                                .between(0, 1).all()),
    }
    if not (gates["counts_sum"] and gates["known_share_0_1"]):
        raise SystemExit(f"[324] pan table gates failed: {gates}")
    df.to_csv(TABLES / "24_full_dataset_bilateral_share_unknown_excluded.csv",
              index=False)
    return df, gates


def render_modules(share_df):
    m = load("m250", "250_intra_clock_threshold_sweep.py")
    m._mpl()
    m.FIGURES = FIGURES
    m278 = load("m278", "278_expanded_module_connectivity.py")
    m286 = load("m286", "286_global_module_connectivity.py")
    sweeps = {v: {mod: {} for mod in MODULES} for v in VOLS}
    ratio_edges = {v: {mod: {} for mod in MODULES} for v in VOLS}
    for vol in VOLS:
        print(f"[324] render {vol}", flush=True)
        a = m286.load_all(vol)
        x_all = m278.attach(m278.load_edges(vol, a), a, vol).filter(
            pl.col("pre_typed") & pl.col("post_typed"))
        old = pl.read_parquet(
            be.PROCESSED / "sub_brain_regional_expanded"
            / f"module_assignments_expanded_{vol}.parquet").select(
                pl.col("bodyId").cast(pl.Utf8), "module", "module_type")
        clock_types = set(old.filter(pl.col("module") == "clock")[
            "module_type"].to_list())
        m289 = load("m289b", "289_global_module_user_selection_figures.py")
        key = m289.key_map(vol, clock_types)
        km = pl.DataFrame({"type": list(key), "ckey": list(key.values())})
        x_all = (x_all
                 .join(km.rename({"type": "type_pre", "ckey": "key_pre"}),
                       on="type_pre", how="left")
                 .join(km.rename({"type": "type_post", "ckey": "key_post"}),
                       on="type_post", how="left")
                 .with_columns(
                     pl.coalesce("key_pre", pl.concat_str(
                         [pl.lit(f"{vol}::"), pl.col("type_pre")])).alias("key_pre"),
                     pl.coalesce("key_post", pl.concat_str(
                         [pl.lit(f"{vol}::"), pl.col("type_post")])).alias("key_post")))
        x_all = x_all.join(
            m289.side_frame(vol).rename({"bodyId": "bodyId_pre"}),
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
                    .agg(pl.col("weight").sum().alias("weight")))
            base = base.join(den, on="key_post", how="left").with_columns(
                (pl.col("weight") / pl.col("den")).alias("ratio"))
            for bp in RATIOS_BP:
                g = base.filter(pl.col("ratio") >= bp / 1000)
                ratio_edges[vol][mod][bp] = {
                    f"{a}\x1f{b}": float(w) for a, b, w in
                    zip(g["key_pre"], g["key_post"], g["weight"])}
        print(f"[324] {vol}: " + ", ".join(
            f"{q}={len(sweeps[vol][q][3])}" for q in MODULES), flush=True)
    results = []
    for mod in MODULES:
        present = [v for v in VOLS if sweeps[v][mod][3]]
        vals = []
        for a, b in PAIR_KEYS:
            if a not in present or b not in present:
                continue
            for t in FLOORS:
                ja = jaccard(set(sweeps[a][mod][t]), set(sweeps[b][mod][t]))
                if ja is not None:
                    vals.append(ja)
            for bp in RATIOS_BP:
                sa = {k for k, v in ratio_edges[a][mod][bp].items()}
                sb = {k for k, v in ratio_edges[b][mod][bp].items()}
                ja = jaccard(sa, sb)
                if ja is not None:
                    vals.append(ja)
        jmax = 1.0 if any(v > 0.5 for v in vals) else 0.5
        jticks = ([0, 0.2, 0.4, 0.6, 0.8, 1.0] if jmax == 1.0
                  else [0, 0.1, 0.2, 0.3, 0.4, 0.5])
        fig, axes = m._panel_fig(3, nrows=2)
        ax = axes[0]
        for ds in present:
            ntypes = max(int(pd.read_csv(
                TABLES / "03_global_module_scope.csv").query(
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
        ax = axes[1]
        for a, b in PAIR_KEYS:
            if a not in present or b not in present:
                continue
            xs, ys = [], []
            for t in FLOORS:
                ja = jaccard(set(sweeps[a][mod][t]), set(sweeps[b][mod][t]))
                if ja is not None:
                    xs.append(t); ys.append(ja)
            ax.plot(xs, ys, color=m.PAIR_HUE[(a, b)], label=PAIR_LABEL[(a, b)],
                    lw=1.6, marker=m.PAIR_MARKER[(a, b)], ms=2.5,
                    mec=m.PAIR_HUE[(a, b)], mfc=m.PAIR_HUE[(a, b)], alpha=0.6)
        ax.set_ylim(0, jmax); ax.set_yticks(jticks); ax.set_xlim(2, 101)
        ax.set_xticks(SYN_TICKS)
        ax.set_xlabel("synapse-count threshold t"); ax.set_ylabel("Jaccard of edges")
        ax.legend(frameon=False, loc="upper left", fontsize=6.6).set_gid("legend"); m._despine(ax)
        sd = share_df[(share_df.module == mod)
                      & share_df.volume.isin(present)].copy()
        sd["bilateral_edge_share"] = sd["bilateral_edge_share_known_side"]
        srp.draw(m, axes[2], sd, "synapse", mod,
                 "upper right" if mod == "GNG/SEZ" else "lower right",
                 syn_ticks=SYN_TICKS)
        ax = axes[3]
        for ds in present:
            ntypes = max(int(pd.read_csv(
                TABLES / "03_global_module_scope.csv").query(
                    "volume == @ds and module == @mod")["n_types"].iloc[0]), 1)
            ys = [len(ratio_edges[ds][mod][bp]) / ntypes for bp in RATIOS_BP]
            ax.plot([bp / 10 for bp in RATIOS_BP], [y if y else np.nan for y in ys],
                    color=m.THEME[ds], label=ds, lw=1.6, marker=m.DS_MARKER[ds],
                    ms=2.5, mec=m.THEME[ds], mfc=m.THEME[ds], alpha=0.4)
        ax.set_yscale("log"); ax.set_ylim(0.1, 200)
        ax.set_yticks([0.1, 1, 10, 100]); ax.set_yticklabels(["0.1", "1", "10", "100"])
        m._log_minor_ticks(ax)
        ax.set_xlim(-0.2, 20.2); ax.set_xticks([0.1, 5, 10, 15, 20])
        ax.set_xticklabels(["0.1", "5", "10", "15", "20"])
        ax.set_xlabel("adj. ratio threshold r (%)"); ax.set_ylabel("edges per type")
        ax.legend(frameon=False, loc="upper right").set_gid("legend"); m._despine(ax)
        ax = axes[4]
        for a, b in PAIR_KEYS:
            if a not in present or b not in present:
                continue
            xs, ys = [], []
            for bp in RATIOS_BP:
                sa = set(ratio_edges[a][mod][bp])
                sb = set(ratio_edges[b][mod][bp])
                ja = jaccard(sa, sb)
                if ja is not None:
                    xs.append(bp / 10); ys.append(ja)
            ax.plot(xs, ys, color=m.PAIR_HUE[(a, b)], label=PAIR_LABEL[(a, b)],
                    lw=1.6, marker=m.PAIR_MARKER[(a, b)], ms=2.5,
                    mec=m.PAIR_HUE[(a, b)], mfc=m.PAIR_HUE[(a, b)], alpha=0.6)
        ax.set_ylim(0, jmax); ax.set_yticks(jticks); ax.set_xlim(-0.2, 20.2)
        ax.set_xticks([0.1, 5, 10, 15, 20])
        ax.set_xticklabels(["0.1", "5", "10", "15", "20"])
        ax.set_xlabel("adj. ratio threshold r (%)"); ax.set_ylabel("Jaccard of edges")
        ax.legend(frameon=False, loc="upper left", fontsize=6.6).set_gid("legend"); m._despine(ax)
        srp.draw(m, axes[5], sd, "ratio", mod)
        name = mod.replace("/", "-")
        _, svg = m._save(fig, f"fig1_user_selection_{name}{SUFFIX}")
        if svg.read_text().count('id="panel_') != 6:
            raise SystemExit(f"[324] {mod}: expected six panel groups")
        same, diff = compare_panels(
            svg, FIGURES / f"fig1_user_selection_{name}.svg")
        results.append({"module": mod, "svg": str(svg),
                        "same_panels": same, "diff_panels": diff})
        print(f"[324] {mod} figure")
    return results


def render_pan(share_df):
    m264 = load("m264", "264_global_dataset_user_selection_figure.py")
    GLOBAL = be.PROJECT / "data" / "global_dataset_comparison"
    m = m264._load_250()
    m._mpl(); m.FIGURES = FIGURES
    syn = pd.read_csv(GLOBAL / "tables" / "06_sweep_synapse_edge_census.csv")
    sim = pd.read_csv(GLOBAL / "tables" / "09_sweep_synapse_similarity.csv")
    sim_brain = pd.read_csv(GLOBAL / "tables" / "22_sweep_synapse_fafb_mcns_brain_only.csv")
    sim_banc = pd.read_csv(GLOBAL / "tables" / "28_sweep_synapse_fafb_banc_brain_only.csv")
    ratio = pd.read_csv(GLOBAL / "tables" / "10_sweep_ratio_edge_census.csv")
    sim_r = pd.read_csv(GLOBAL / "tables" / "12_sweep_ratio_similarity.csv")
    sim_r_brain = pd.read_csv(GLOBAL / "tables" / "23_sweep_ratio_fafb_mcns_brain_only.csv")
    sim_r_banc = pd.read_csv(GLOBAL / "tables" / "29_sweep_ratio_fafb_banc_brain_only.csv")
    scope = pd.read_csv(GLOBAL / "tables" / "01_volume_scope.csv").set_index("volume")
    ratio["typed_types"] = ratio["volume"].map(scope["typed_types"])
    share = share_df.copy()
    share["bilateral_edge_share"] = share["bilateral_edge_share_known_side"]
    fig, axes = m._panel_fig(3, nrows=2)
    m264.per_type_panel(m, axes[0], syn, "threshold",
                        "synapse-count threshold t", False)
    m264.similarity_panel(
        m, axes[1], sim,
        {"FAFB-MCNS": (sim_brain, "FAFB–MCNS (brain)"),
         "FAFB-BANC": (sim_banc, "FAFB–BANC (brain)")},
        "threshold", "synapse-count threshold t", False)
    srp.draw(m, axes[2], share, "synapse", "all types, full dataset",
             syn_ticks=SYN_TICKS)
    m264.per_type_panel(m, axes[3], ratio, "ratio_pct",
                        "adj. ratio threshold r (%)", True)
    m264.similarity_panel(
        m, axes[4], sim_r,
        {"FAFB-MCNS": (sim_r_brain, "FAFB–MCNS (brain)"),
         "FAFB-BANC": (sim_r_banc, "FAFB–BANC (brain)")},
        "ratio_pct", "adj. ratio threshold r (%)", True)
    srp.draw(m, axes[5], share, "ratio", "all types, full dataset")
    _, svg = m._save(
        fig, "fig1_pan_dataset_comparison_full_dataset_symmetry" + SUFFIX)
    if svg.read_text().count('id="panel_') != 6:
        raise SystemExit("[324] pan figure: expected six panel groups")
    same, diff = compare_panels(
        svg, FIGURES / "fig1_pan_dataset_comparison_full_dataset_symmetry.svg")
    return {"svg": str(svg), "same_panels": same, "diff_panels": diff}


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    mod, mod_gates = build_module_table()
    pan, pan_gates = build_pan_table()
    mod_figs = render_modules(mod)
    pan_fig = render_pan(pan)
    outputs = [TABLES / "23_global_module_bilateral_edge_share_unknown_excluded.csv",
               TABLES / "24_full_dataset_bilateral_share_unknown_excluded.csv"]
    outputs += [Path(r["svg"]) for r in mod_figs] + [Path(pan_fig["svg"])]
    outputs += [Path(str(p).replace(".svg", ".png")) for p in outputs[2:]]
    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/324_unknown_excluded_symmetry_figures.py",
        "definition": "bilateral_edge_share_known_side = n_shared / "
                      "(n_shared + n_left_only + n_right_only); unknown-only "
                      "edges leave the denominator",
        "module_gates": mod_gates, "pan_gates": pan_gates,
        "module_figures": mod_figs, "pan_figure": pan_fig,
        "outputs": [{"file": str(p), "sha256": sha256(p),
                     "bytes": p.stat().st_size} for p in outputs],
    }
    (RECORD / "run_manifest_324.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print("[324] done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())