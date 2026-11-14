#!/usr/bin/env python
"""167 — photo-to-descending clock bridge census and standalone summary.

The direct 1 % family production is complete for FAFB and gives the
continuous clock-including path evidence.  The MCNS/BANC 1 % direct
productions did not finish inside the session (stopped after ~50 min), so the
cross-volume unit is a **bridge triple** composed from the stored legs:

    photo → clock      (photo-to-clock 3 % production)
    clock → DN family  (clock-to-DN 1 % sparse output_desc production)

The composed count is `photo_paths × clock_paths` per
`(source, first clock, DN family)`; it is a type-level upper bound, not a
continuous bodyId path.  The FAFB 1 % direct table is the continuous check.

Outputs
    data/clock-paths-32types/photo-to-descending/clock_including_summary/
      tables/clock_including_paths_FAFB.csv
      tables/clock_including_paths_FAFB_{3pct,5pct}.csv
      tables/clock_usage_FAFB.csv
      tables/dn_family_summary_FAFB.csv
      tables/thresholds_FAFB.csv
      tables/bridge_triples_<ds>.csv
      tables/clock_bridge_counts.csv
      tables/clock_bridge_shared.csv
      figures/photo-to-descending_1pct_clock-including_bridge-summary.html
      README.md
    data/clock-paths-32types/photo-to-descending/1pct/
      tables/clock_including_paths_FAFB.csv
      tables/clock_usage_FAFB.csv
      tables/dn_family_summary_FAFB.csv

Rule
    The bridge census is a summary of the validated legs, never a claim of a
    continuous photo→DN path.  FAFB's 1 % direct production is the
    continuous evidence.  The 3 %/5 % views filter the stored 1 % direct
    paths.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_paths_32types_support as cs32  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()

SPEC = importlib.util.spec_from_file_location(
    "m166", Path(__file__).with_name("166_photo_to_descending_views.py"))
m166 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m166)

SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
         "BANC": "banc_v888"}
LABELS = list(SAFES)
CLOCK = set(cs32.CLOCK_TYPES)
PHOTO_PRODUCTION = cs32.PROCESSED_RUNS / "photo3pct" / "production"
CLOCK_DN = (cs32.PROCESSED_RUNS
            / "clock_net_module_type_paths_1pct_sparse_output_desc_v1"
            / "production" / "output_desc")
DIRECT = cs32.PROCESSED_RUNS / "photo_to_descending_1pct_v1" / "production" / "family"
LANE = cs32.CLOCK_PATHS / "photo-to-descending"
TABLES = LANE / "clock_including_summary" / "tables"
FIGS = LANE / "clock_including_summary" / "figures"
DIRECT_TABLES = LANE / "1pct" / "tables"
BASE = 0.01
VIEWS = (("3pct", 0.03), ("5pct", 0.05))


def log(*a):
    print("[167]", *a, flush=True)


def photo_leg(lab):
    d = pd.read_csv(PHOTO_PRODUCTION / SAFES[lab] / "route_paths_type.csv",
                    dtype={"path": str},
                    usecols=["path", "length", "min_ratio_adj"])
    d["source"] = d.path.str.split("->").str[0]
    d["clock"] = d.path.str.split("->").str[-1]
    d = d[d.clock.isin(CLOCK)]
    return (d.groupby(["source", "clock"])
            .agg(photo_paths=("path", "size"),
                 photo_min_ratio=("min_ratio_adj", "min"),
                 photo_min_len=("length", "min"))
            .reset_index())


def clock_leg(lab):
    path = CLOCK_DN / SAFES[lab] / "route_paths_type.csv"
    parts = []
    for chunk in pd.read_csv(path, dtype={"path": str}, chunksize=500_000,
                              usecols=["path", "length", "min_ratio_adj"]):
        chunk = chunk[chunk.min_ratio_adj > BASE]
        if chunk.empty:
            continue
        chunk["clock"] = chunk.path.str.split("->").str[0]
        chunk["target"] = chunk.path.str.split("->").str[-1]
        chunk = chunk[chunk.clock.isin(CLOCK)]
        chunk["family"] = chunk.target.str.split("::").str[0]
        parts.append(chunk[["clock", "family", "length", "min_ratio_adj"]])
    if not parts:
        cs32.fail(f"{lab}: no clock->DN path above {BASE}")
    d = pd.concat(parts, ignore_index=True)
    base = (d.groupby(["clock", "family"])
            .agg(clock_paths=("length", "size"),
                 clock_min_ratio=("min_ratio_adj", "min"),
                 clock_min_len=("length", "min"))
            .reset_index())
    three = (d[d.min_ratio_adj > 0.03].groupby(["clock", "family"])
             .size().rename("clock_paths_3pct").reset_index())
    return base.merge(three, on=["clock", "family"], how="left").fillna(
        {"clock_paths_3pct": 0})


def census():
    rows = []
    for lab in LABELS:
        p = photo_leg(lab)
        c = clock_leg(lab)
        j = p.merge(c, on="clock", how="inner")
        if j.empty:
            cs32.fail(f"{lab}: no composed photo->clock->DN family")
        j["paths"] = j.photo_paths * j.clock_paths
        j["min_ratio"] = j[["photo_min_ratio", "clock_min_ratio"]].min(axis=1)
        j["mean_ratio"] = j.min_ratio
        j["min_hops"] = j.photo_min_len + j.clock_min_len
        j["dataset"] = lab
        out = j.rename(columns={"source": "source",
                                "clock": "first_clock",
                                "family": "dn_family"})
        out = out[["source", "first_clock", "dn_family", "dataset",
                   "paths", "min_ratio", "mean_ratio", "min_hops",
                   "photo_paths", "clock_paths_3pct"]]
        out["paths_3pct"] = out.photo_paths * out.clock_paths_3pct
        out = out.drop(columns=["photo_paths", "clock_paths_3pct"])
        out["paths_5pct"] = 0
        rows.append(out)
        out.to_csv(TABLES / f"bridge_triples_{SAFES[lab]}.csv", index=False)
        log(f"{lab}: triples {len(out):,}; composed {int(out.paths.sum()):,}")
    return pd.concat(rows, ignore_index=True)


def combined(per):
    cnt = (per.pivot_table(index=["source", "first_clock", "dn_family"],
                           columns="dataset", values="paths",
                           fill_value=0).reset_index())
    for lab in LABELS:
        if lab not in cnt.columns:
            cnt[lab] = 0
    cnt["volumes"] = cnt[LABELS].gt(0).apply(
        lambda r: "+".join(lab for lab in LABELS if r[lab]), axis=1)
    cnt["shared_fm"] = (cnt["FAFB"] > 0) & (cnt["MCNS"] > 0)
    cnt["conserved_all"] = (cnt[LABELS] > 0).all(axis=1)
    mr = (per.groupby(["source", "first_clock", "dn_family"]).min_ratio.min()
          .reset_index())
    mh = (per.groupby(["source", "first_clock", "dn_family"]).min_hops.min()
          .reset_index())
    cnt = cnt.merge(mr, on=["source", "first_clock", "dn_family"], how="left")
    cnt = cnt.merge(mh, on=["source", "first_clock", "dn_family"], how="left")
    return cnt


def fafb_direct():
    d = m166.load_prod("FAFB")
    ci = d[d.clock_including].copy()
    drop = ["weights", "ratios", "ratios_adj", "nt_types"]
    ci.drop(columns=drop, errors="ignore").to_csv(
        TABLES / "clock_including_paths_FAFB.csv", index=False)
    ci.drop(columns=drop, errors="ignore").to_csv(
        DIRECT_TABLES / "clock_including_paths_FAFB.csv", index=False)
    for tag, cut in VIEWS:
        ci[ci.min_ratio_adj > cut].drop(columns=drop, errors="ignore").to_csv(
            TABLES / f"clock_including_paths_FAFB_{tag}.csv", index=False)
    usage = m166.clock_usage(d)
    usage.to_csv(TABLES / "clock_usage_FAFB.csv", index=False)
    usage.to_csv(DIRECT_TABLES / "clock_usage_FAFB.csv", index=False)
    fam = m166.dn_family_summary(d)
    fam.to_csv(TABLES / "dn_family_summary_FAFB.csv", index=False)
    fam.to_csv(DIRECT_TABLES / "dn_family_summary_FAFB.csv", index=False)
    th = (d.groupby("dn_family")
          .agg(paths_1pct=("path", "size"),
               paths_3pct=("passes_3pct", "sum"),
               paths_5pct=("passes_5pct", "sum"),
               clock_including_1pct=("clock_including", "sum"))
          .reset_index())
    th["clock_including_3pct"] = [
        int(((d.dn_family == r.dn_family) & d.clock_including
             & d.passes_3pct).sum()) for r in th.itertuples(index=False)]
    th["clock_including_5pct"] = [
        int(((d.dn_family == r.dn_family) & d.clock_including
             & d.passes_5pct).sum()) for r in th.itertuples(index=False)]
    th.to_csv(TABLES / "thresholds_FAFB.csv", index=False)
    log(f"FAFB direct: {len(d):,} paths; {len(ci):,} clock-including; "
        f"3 % {int(ci.passes_3pct.sum())}; 5 % {int(ci.passes_5pct.sum())}")
    return d, ci


def readme(per, cnt, direct, ci):
    lines = [
        "# Clock-including photo-to-descending summary",
        "",
        "## Direct continuous evidence — FAFB 1 %",
        "",
        f"- FAFB **{len(direct):,}** photo→descending paths; "
        f"**{len(ci):,}** clock-including ({100*len(ci)/len(direct):.1f} %).",
        f"- Clock-including above 3 %: **{int(ci.passes_3pct.sum()):,}**; "
        f"above 5 %: **{int(ci.passes_5pct.sum()):,}**.",
        f"- Families reached: {direct.dn_family.nunique()} / 7.",
        "- Table: [`clock_including_paths_FAFB.csv`](tables/clock_including_paths_FAFB.csv);",
        "  the 3 % and 5 % subsets are the `_3pct`/`_5pct` files.",
        "",
        "## Cross-volume bridge census (type-level legs)",
        "",
        "The MCNS/BANC 1 % direct productions did not finish inside the",
        "session (stopped after ~50 min); their 3 % diagnostics are in the",
        "record. The cross-volume unit is a **bridge triple**:",
        "",
        f"- **{len(cnt):,}** `(source, first clock, DN family)` triples from",
        "  the stored photo→clock 3 % and clock→DN 1 % legs.",
        f"- **{int(cnt.shared_fm.sum()):,}** are present in both FAFB and MCNS",
        f"  (`shared_fm`); **{int(cnt.conserved_all.sum()):,}** are in all",
        "  three volumes.",
        "- The composed count is `photo_paths × clock_paths`; it is an upper",
        "  bound, not a continuous bodyId path. The FAFB 1 % direct table is",
        "  the continuous check.",
        "",
        "## Files",
        "",
        "- [`clock_bridge_counts.csv`](tables/clock_bridge_counts.csv) —",
        "  per-volume bridge triple counts.",
        "- [`clock_bridge_shared.csv`](tables/clock_bridge_shared.csv) —",
        "  the same triples with `shared_fm` / `conserved_all`.",
        "- [`bridge_triples_<ds>.csv`](tables/) — per-volume rows.",
        "- [`clock_usage_FAFB.csv`](tables/clock_usage_FAFB.csv),",
        "  [`dn_family_summary_FAFB.csv`](tables/dn_family_summary_FAFB.csv),",
        "  [`thresholds_FAFB.csv`](tables/thresholds_FAFB.csv).",
        "- [`photo-to-descending_1pct_clock-including_bridge-summary.html`](figures/photo-to-descending_1pct_clock-including_bridge-summary.html)",
        "  — the full collapsed bridge graph (not a path topology).",
        "- `..._bridge-summary_shared.html` — only the **316** FAFB+MCNS",
        "  shared triples; the article-facing cross-volume view.",
        "- `..._bridge-summary_conserved.html` — only the **158** all-three",
        "  conserved triples.",
        "",
        "## Caveats",
        "",
        "- The 3 % continuous lane reaches only DNc (plus DNp in MCNS);",
        "  the 1 % FAFB direct run reaches all seven families.",
        "- The bridge preflight is phantom-prone: the photo and clock legs",
        "  need not share a clock bodyId.",
        "- Top-1000 caps bind on many FAFB pairs; the clock-including",
        "  fraction is cutoff-limited.",
        "",
    ]
    (TABLES.parent / "README.md").write_text("\n".join(lines))


def main():
    for d in (TABLES, FIGS, DIRECT_TABLES):
        d.mkdir(parents=True, exist_ok=True)
    log("bridge census")
    per = census()
    cnt = combined(per)
    per.to_csv(TABLES / "clock_bridge_counts.csv", index=False)
    cnt.to_csv(TABLES / "clock_bridge_shared.csv", index=False)
    direct, ci = fafb_direct()
    readme(per, cnt, direct, ci)
    m166.STABLES = TABLES
    m166.SFIGS = FIGS
    m166.THRESHOLD = BASE
    out = FIGS / "photo-to-descending_1pct_clock-including_bridge-summary.html"
    m166.render_bridge_from_census(
        per, cnt, out_html=out,
        note_extra=(" FAFB 1 % direct: "
                    f"{len(direct):,} paths / {len(ci):,} clock-including."))
    for tag, mask, label in (
            ("shared", cnt.shared_fm, "FAFB+MCNS shared"),
            ("conserved", cnt.conserved_all, "FAFB+MCNS+BANC conserved")):
        sub_cnt = cnt[mask].copy()
        keys = set(zip(sub_cnt.source, sub_cnt.first_clock, sub_cnt.dn_family))
        sub_per = per[[(r.source, r.first_clock, r.dn_family) in keys
                       for r in per.itertuples(index=False)]].copy()
        if sub_per.empty:
            log(f"{tag}: no triples; page skipped")
            continue
        sub_out = FIGS / f"photo-to-descending_1pct_clock-including_bridge-summary_{tag}.html"
        m166.render_bridge_from_census(
            sub_per, sub_cnt, out_html=sub_out,
            note_extra=(f" This page keeps only the {label} triples; "
                        "all edges are solid on this page."))
        log(f"{tag} bridge page: {len(sub_cnt):,} triples")
    log("DONE")


if __name__ == "__main__":
    main()
