#!/usr/bin/env python
"""316 — union-based rank-overlap inspection curves (all threshold-passing edges).

Question
    The top-k / RBO candidates re-select a top-N subset, which conflicts with the
    threshold being the inclusion rule. Plot instead the rank-aware agreement
    metrics that include EVERY edge passing the threshold in either volume (the
    union), with absent edges completed at the bottom (absence is caused by the
    threshold, so an absent edge is weaker than every passing edge):
      Jaccard (presence), rank_union (Spearman on the zero-filled union),
      partial Spearman-footrule similarity, partial Kendall similarity.
    A new INSPECTION folder; the published rank_correlation/ figures (315) are
    untouched and the top-k family there awaits a keep/drop decision.

How
    Coarse inspection grids (keeps Kendall tractable on the large module edge
    sets): modules/brain t = 3,5,10,20,30,50,75,100 and r = 0.1,1,3,5,10,15,20 %;
    intra-clock t = 1,3,5,10,20,30,50 (BANC from its native >=3) and
    r = 0,0.1,1,3,5,10 %. Modules/brain recompute weight dicts from the 286/278/
    292 loaders (t re-prunes bodyId edges; r filters the >=3 type-edge base);
    intra-clock filters the 250 extracts. Per volume pair and threshold:
      union U = keys_a | keys_b; absent weight 0.
      rank_union   = Spearman(ua, ub) on U (zero-filled).
      footrule_sim = 1 - sum|rank(ua)-rank(ub)| / (|U|^2 // 2), average ranks
                     (absent tied in the bottom block) = partial footrule,
                     bottom location.
      kendall_sim  = (tau_b + 1)/2 on the same completed rankings = partial
                     Kendall, bottom location.
    Figures: 2 rows (t, r) x 4 columns (Jaccard, rank_union, footrule, Kendall).

Outputs
    data/global_module_compartments/figures/union_rank_overlap/
        fig1_union_{optic,central_brain,VNC,GNG-SEZ,brain_only,intra_clock}.{png,svg}
        README.md
    data/global_module_compartments/tables/union_rank_overlap/
        01_union_pair_similarity.csv
    records/2026-11-20_union-rank-overlap-inspection/
        run_manifest_316.json  provenance.json
"""
from __future__ import annotations

import hashlib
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

OUT = be.PROJECT / "data" / "global_module_compartments"
FIGURES = OUT / "figures" / "union_rank_overlap"
TABLES = OUT / "tables" / "union_rank_overlap"
RECORD = be.PROJECT / "records" / "2026-11-20_union-rank-overlap-inspection"
EXP_PROC = be.PROCESSED / "sub_brain_regional_expanded"
MODULES = ["optic", "central_brain", "VNC", "GNG/SEZ"]
VOLS = ["FAFB", "MCNS", "BANC"]
PAIR_KEYS = [("FAFB", "MCNS"), ("FAFB", "BANC"), ("MCNS", "BANC")]
PAIR_LABEL = {k: f"{k[0]}–{k[1]}" for k in PAIR_KEYS}
SAFE = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
        "BANC": "banc_v888"}
T_MOD = [3, 5, 10, 20, 30, 50, 75, 100]
R_MOD = [0.1, 1, 3, 5, 10, 15, 20]
T_CLK = [1, 3, 5, 10, 20, 30, 50]
R_CLK = [0, 0.1, 1, 3, 5, 10]
CFG_MOD = dict(syn_x=(2, 101), syn_ticks=[3, 10, 30, 50, 100],
               rat_x=(-0.2, 20.2), rat_ticks=[0.1, 5, 10, 15, 20])
CFG_CLK = dict(syn_x=(0.5, 50.5), syn_ticks=[1, 10, 30, 50],
               rat_x=(-0.2, 10.2), rat_ticks=[0, 1, 3, 5, 10])
METRICS = [("jaccard", "Jaccard of edges"),
           ("rank_union", "Spearman rank (union)"),
           ("footrule_sim", "footrule similarity"),
           ("kendall_sim", "Kendall similarity")]


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(file))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def key_map(vol, clock_types):
    m = pd.read_csv(be.PROJECT / "data" / "global_dataset_comparison" /
                    "tables" / "mapping_native_types.csv")
    m = m[m.volume == vol]
    key = {str(r.native_type): str(r.canonical_key)
           for r in m.itertuples(index=False)}
    for t in clock_types:
        key[t] = t
    return key


def _dict(g, pre="key_pre", post="key_post"):
    return {f"{a}\x1f{b}": float(w) for a, b, w in
            zip(g[pre], g[post], g["weight"])}


def _corr(a, b, method):
    if a.nunique() <= 1 or b.nunique() <= 1:
        return None
    v = float(a.corr(b, method=method))
    return v if v == v else None


def union_metrics(da, db):
    I = set(da) & set(db)
    U = set(da) | set(db)
    n = len(U)
    keys = sorted(U)
    ua = pd.Series([da.get(k, 0.0) for k in keys], dtype=float)
    ub = pd.Series([db.get(k, 0.0) for k in keys], dtype=float)
    ru = _corr(ua, ub, "spearman") if n >= 3 else None
    tau = _corr(ua, ub, "kendall") if n >= 3 else None
    ra = ua.rank(method="average").to_numpy()
    rb = ub.rank(method="average").to_numpy()
    fmax = n * n // 2
    foot = 1.0 - float(np.abs(ra - rb).sum()) / fmax if fmax else None
    return {"n_a": len(da), "n_b": len(db), "shared_edges": len(I),
            "union_edges": n,
            "jaccard": len(I) / n if n else None,
            "rank_union": ru,
            "footrule_sim": foot,
            "kendall_sim": (tau + 1) / 2 if tau is not None else None}


def module_dicts(m286, m278):
    syn = {v: {mod: {} for mod in MODULES} for v in VOLS}
    rat = {v: {mod: {} for mod in MODULES} for v in VOLS}
    for vol in VOLS:
        print(f"[316] modules {vol}", flush=True)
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
        x = x_all.filter((pl.col("module_pre") == pl.col("module_post"))
                         & pl.col("module_pre").is_in(MODULES))
        den = (x_all.filter(pl.col("weight") >= 3).group_by("key_post")
               .agg(pl.col("weight").sum().alias("den")))
        for mod in MODULES:
            sub = x.filter(pl.col("module_pre") == mod)
            for t in T_MOD:
                g = (sub.filter(pl.col("weight") >= t)
                     .group_by(["key_pre", "key_post"])
                     .agg(pl.col("weight").sum().alias("weight")))
                syn[vol][mod][t] = _dict(g)
            base = (sub.filter(pl.col("weight") >= 3)
                    .group_by(["key_pre", "key_post"])
                    .agg(pl.col("weight").sum().alias("weight")))
            base = base.join(den, on="key_post", how="left").with_columns(
                (pl.col("weight") / pl.col("den")).alias("ratio"))
            for pct in R_MOD:
                g = base.filter(pl.col("ratio") >= pct / 100.0)
                rat[vol][mod][pct] = _dict(g)
    return syn, rat


def brain_dicts(m292):
    syn = {v: {} for v in VOLS}
    rat = {v: {} for v in VOLS}
    for vol in VOLS:
        print(f"[316] brain-only {vol}", flush=True)
        body = m292.load_body(vol)
        hist = (body.group_by(["key_pre", "key_post", "weight"])
                .agg(pl.col("weight").sum().alias("body_weight")))
        base = (hist.filter(pl.col("weight") >= 3)
                .group_by(["key_pre", "key_post"])
                .agg(pl.col("body_weight").sum().alias("weight")))
        den = (hist.filter(pl.col("weight") >= 3)
               .group_by("key_post")
               .agg(pl.col("body_weight").sum().alias("den")))
        base = base.join(den, on="key_post", how="left").with_columns(
            (pl.col("weight") / pl.col("den")).alias("ratio"))
        for t in T_MOD:
            g = (hist.filter(pl.col("weight") >= t)
                 .group_by(["key_pre", "key_post"])
                 .agg(pl.col("body_weight").sum().alias("weight")))
            syn[vol][t] = _dict(g)
        for pct in R_MOD:
            g = base.filter(pl.col("ratio") >= pct / 100.0)
            rat[vol][pct] = _dict(g)
    return syn, rat


def clock_dicts(m250):
    syn = {v: {} for v in VOLS}
    rat = {v: {} for v in VOLS}
    for vol in VOLS:
        te = pd.read_csv(m250.EXTRACT[vol], dtype={"type_pre": str, "type_post": str})
        for t in T_CLK:
            g = te[te.weight >= t]
            syn[vol][t] = {f"{a}\x1f{b}": float(w) for a, b, w in
                           zip(g.type_pre, g.type_post, g.weight)}
        for pct in R_CLK:
            g = te[te.connection_ratio_adj >= pct / 100.0]
            rat[vol][pct] = {f"{a}\x1f{b}": float(w) for a, b, w in
                             zip(g.type_pre, g.type_post, g.weight)}
    return syn, rat


def pair_rows(rows, cmp, syn, rat, t_grid, r_grid, flat=False):
    for a, b in PAIR_KEYS:
        if flat:
            present = [v for v in VOLS if syn[v].get(t_grid[0])]
        else:
            present = [v for v in VOLS if syn[v][cmp].get(t_grid[0])]
        if a not in present or b not in present:
            continue
        lab = PAIR_LABEL[(a, b)]
        for axis, grid, store in (("synapse", t_grid, syn), ("ratio", r_grid, rat)):
            for th in grid:
                da = store[a][th] if flat else store[a][cmp][th]
                db = store[b][th] if flat else store[b][cmp][th]
                m = union_metrics(da, db)
                rows.append(dict(comparator=cmp, axis=axis, threshold=th,
                                 pair=lab, dataset_a=a, dataset_b=b, **m))


def draw(m, name, df, cfg):
    fig, axes = m._panel_fig(4, nrows=2)
    jvals = df.jaccard.dropna().tolist()
    jm = 1.0 if any(v > 0.5 for v in jvals) else 0.5
    jt = [0, 0.2, 0.4, 0.6, 0.8, 1.0] if jm == 1.0 else [0, 0.1, 0.2, 0.3, 0.4, 0.5]
    rvals = df.rank_union.dropna().tolist()
    rmin = min(rvals) if rvals else 0.0
    if rmin < -0.5:
        rlo, rt = -1.0, [-1.0, -0.5, 0, 0.5, 1.0]
    elif rmin < -0.05:
        rlo, rt = -0.2, [-0.2, 0, 0.2, 0.4, 0.6, 0.8, 1.0]
    else:
        rlo, rt = 0.0, [0, 0.2, 0.4, 0.6, 0.8, 1.0]
    for row, (axis, xlim, xticks, xlabel) in enumerate([
            ("synapse", cfg["syn_x"], cfg["syn_ticks"], "synapse-count threshold t"),
            ("ratio", cfg["rat_x"], cfg["rat_ticks"], "adj. ratio threshold r (%)")]):
        for col, (key, ylabel) in enumerate(METRICS):
            ax = axes[row * 4 + col]
            for a, b in PAIR_KEYS:
                part = df[(df.pair == PAIR_LABEL[(a, b)])
                          & (df.axis == axis)].sort_values("threshold")
                if part.empty:
                    continue
                m._line(ax, part.threshold, part[key], m.PAIR_HUE[(a, b)],
                        PAIR_LABEL[(a, b)], f"series-{key}-{a}-{b}",
                        marker=m.PAIR_MARKER[(a, b)], alpha=0.6)
            if key == "jaccard":
                ax.set_ylim(0, jm); ax.set_yticks(jt)
            elif key == "rank_union":
                ax.set_ylim(rlo, 1.05); ax.set_yticks(rt)
            else:
                ax.set_ylim(0, 1.05); ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
            ax.set_xlim(*xlim); ax.set_xticks(xticks)
            ax.set_xlabel(xlabel); ax.set_ylabel(ylabel)
            ax.legend(frameon=False, loc="upper left", fontsize=6.0).set_gid("legend")
            m._despine(ax)
    _, svg = m._save(fig, f"fig1_union_{name}")
    txt = svg.read_text()
    if txt.count('id="panel_') != 8:
        raise SystemExit(f"[316] {name}: expected 8 panel groups")
    low = txt.lower()
    for bad in ("<image", "<pattern", "<mask", "<filter",
                'fill="url(#', "fill:url(#", 'stroke="url(#', "stroke:url(#"):
        if bad in low:
            raise SystemExit(f"[316] {name}: non-PPT-safe SVG ({bad})")
    if "<text" not in low:
        raise SystemExit(f"[316] {name}: no real text objects")


def main() -> int:
    FIGURES.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    m = load("m250", "250_intra_clock_threshold_sweep.py")
    m._mpl(); m.FIGURES = FIGURES
    m286 = load("m286", "286_global_module_connectivity.py")
    m278 = load("m278", "278_expanded_module_connectivity.py")
    m292 = load("m292", "292_brain_only_pan_dataset.py")
    rows = []
    msyn, mrat = module_dicts(m286, m278)
    for mod in MODULES:
        pair_rows(rows, mod, msyn, mrat, T_MOD, R_MOD)
    bsyn, brat = brain_dicts(m292)
    pair_rows(rows, "brain_only", bsyn, brat, T_MOD, R_MOD, flat=True)
    csyn, crat = clock_dicts(m)
    pair_rows(rows, "intra_clock", csyn, crat, T_CLK, R_CLK, flat=True)
    df = pd.DataFrame(rows)
    df.to_csv(TABLES / "01_union_pair_similarity.csv", index=False)
    outputs = []
    for name, cfg in [("optic", CFG_MOD), ("central_brain", CFG_MOD),
                      ("VNC", CFG_MOD), ("GNG-SEZ", CFG_MOD),
                      ("brain_only", CFG_MOD), ("intra_clock", CFG_CLK)]:
        cmp_key = "GNG/SEZ" if name == "GNG-SEZ" else name
        draw(m, name, df[df.comparator == cmp_key], cfg)
        outputs += [str(FIGURES / f"fig1_union_{name}.{e}") for e in ("png", "svg")]
        print(f"[316] {name} union figure", flush=True)
    hashes = {str(p.relative_to(be.PROJECT)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(TABLES.glob("*.csv"))}
    hashes.update({str(p.relative_to(be.PROJECT)): hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in sorted(FIGURES.glob("fig1_*"))})
    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/316_union_rank_overlap.py",
        "status": "inspection draft; union = all threshold-passing edges, absent completed at bottom",
        "metrics": ["jaccard", "rank_union (Spearman union zero-fill)",
                    "footrule_sim (partial footrule, bottom location)",
                    "kendall_sim (partial Kendall tau-b, bottom location)"],
        "grids": {"modules_brain": {"t": T_MOD, "r_pct": R_MOD},
                  "intra_clock": {"t": T_CLK, "r_pct": R_CLK}},
        "note": "coarse inspection grid; rank_correlation/ (315) untouched, top-k keep/drop pending",
        "outputs": outputs,
        "table_sha256": hashes,
        "gates": {"svg_panel_groups_8": True, "svg_ppt_safe": True},
    }
    (RECORD / "run_manifest_316.json").write_text(json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print("[316] done", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())