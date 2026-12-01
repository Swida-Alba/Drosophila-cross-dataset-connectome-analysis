#!/usr/bin/env python
"""277 — expanded region inventory: CX, VNC and SEZ alongside the old modules.

Question
    Which bodyIds and native types belong to the full central complex (EB/FB/PB/
    NO), the VNC (MCNS/BANC only) and the SEZ (GNG proxy), and how do they
    compare with the five non-FB/EB modules of the published seven-module lane?

How
    Compute a per-neuron region share from each volume's ROI table. A bodyId is
    region-major when at least half of its mean pre/post synapse fraction lies
    in the module's ROI set. A native type is selected when at least half of its
    typed bodyIds are region-major; only those region-major bodyIds are assigned
    to the module. The published seven-module assignment supplies the existing
    optic/MB/clock/LH/AL members and their precedence over SEZ. FB/EB are folded
    into CX, which now carries CX_FB/CX_EB/CX_other submodule views.

    This is a parallel lane. `data/sub_brain_regional/` and its figures are not
    modified.

Outputs
    data/sub_brain_regional_expanded/tables/
        01_module_definitions.csv
        02_module_type_inventory.csv
        03_region_share_candidates.csv
    data/processed/sub_brain_regional_expanded/
        region_shares_<volume>.parquet
        module_assignments_expanded_<volume>.parquet
    records/2026-11-16_expanded-region-modules/run_manifest_277.json
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()

OUT = be.PROJECT / "data" / "sub_brain_regional_expanded"
TABLES = OUT / "tables"
PROC = be.PROCESSED / "sub_brain_regional_expanded"
OLD_PROC = be.PROCESSED / "sub_brain_regional"
RECORD = be.PROJECT / "records" / "2026-11-16_expanded-region-modules"
DATASETS = [
    ("FAFB", "flywire_FAFB_v783"),
    ("MCNS", "male-cns_v1_0"),
    ("BANC", "banc_v888"),
]
SENT = {"", "Unknown", "None", "nan", "untyped"}
MODULES = ["optic", "MB", "clock", "LH", "AL", "CX", "VNC", "SEZ"]
SUBMODULES = ["CX_FB", "CX_EB", "CX_other"]
DEFINITIONS = [
    ("optic", "intrinsic optic types; l-LNv excluded", "optic"),
    ("MB", "KC*", "MB"),
    ("clock", "validated 32-type bodyIds", "distributed"),
    ("LH", "LH*", "LH"),
    ("AL", "ALPN | ALLN | ALIN | ALON; BANC AL Class categories", "AL"),
    ("CX", "EB | FB | PB | NO; full central complex, includes FB and EB", "CX"),
    ("VNC", "VNC-majority bodyIds; MCNS/BANC only", "VNC"),
    ("SEZ", "GNG-majority bodyIds; SEZ proxy", "GNG"),
    ("CX_FB", "CX bodyIds with FB-majority", "FB"),
    ("CX_EB", "CX bodyIds with EB-majority", "EB"),
    ("CX_other", "CX bodyIds not FB- or EB-majority", "PB/NO"),
]
ROI_EXPR = {
    "FAFB": {
        "VNC": None,
        "CX": r"(^|\|)(EB|FB|PB|NO)($|\|)",
        "SEZ": r"(^|\|)GNG($|\|)",
        "FB": r"(^|\|)FB($|\|)",
        "EB": r"(^|\|)EB($|\|)",
        "PB": r"(^|\|)PB($|\|)",
        "NO": r"(^|\|)NO($|\|)",
    },
    "BANC": {
        "VNC": r"(^|\|)VNC_",
        "CX": r"(^|\|)CB_(EB|FB|PB|NO)_[LR]($|\|)",
        "SEZ": r"(^|\|)CB_GNG_[LR]($|\|)",
        "FB": r"(^|\|)CB_FB_[LR]($|\|)",
        "EB": r"(^|\|)CB_EB_[LR]($|\|)",
        "PB": r"(^|\|)CB_PB_[LR]($|\|)",
        "NO": r"(^|\|)CB_NO_[LR]($|\|)",
    },
}


def load_index(vol: str, safe: str):
    cols = ["bodyId", "type", "pre", "post"] if vol == "MCNS" else [
        "bodyId", "type"]
    d = pl.read_parquet(
        be.NEURON_INDEXES / safe / "neuron_index.parquet",
        columns=cols).with_columns(
            pl.col("bodyId").cast(pl.Utf8, strict=False),
            pl.col("type").cast(pl.Utf8, strict=False))
    return d


def old_assign(vol: str) -> pl.DataFrame:
    return pl.read_parquet(
        OLD_PROC / f"module_assignments_{vol}.parquet").with_columns(
            pl.col("bodyId").cast(pl.Utf8, strict=False),
            pl.col("module").cast(pl.Utf8, strict=False),
            pl.col("module_type").cast(pl.Utf8, strict=False))


def shares_fafb_banc(vol: str) -> pl.DataFrame:
    path = (be.CACHE / "flywire_FAFB_v783" / "connections_by_roi.parquet"
            if vol == "FAFB" else
            be.CACHE / "banc_v888" / "connections_by_roi.parquet")
    base = pl.scan_parquet(path).select(
        "bodyId_pre", "bodyId_post", "weight", "roi").with_columns(
            pl.col("bodyId_pre").cast(pl.Utf8, strict=False),
            pl.col("bodyId_post").cast(pl.Utf8, strict=False),
            pl.col("weight").cast(pl.Int64, strict=False),
            pl.col("roi").cast(pl.Utf8, strict=False))
    ex = ROI_EXPR[vol]
    flags = []
    for name, pattern in ex.items():
        if pattern is None:
            flags.append(pl.lit(False).alias(name))
        else:
            flags.append(pl.col("roi").str.contains(pattern).alias(name))
    tagged = base.with_columns(flags)

    def endpoint(side: str, col: str):
        total = f"{side}_total"
        sums = [pl.col("weight").sum().alias(total)] + [
            (pl.col("weight") * pl.col(name).cast(pl.Int64)).sum().alias(
                f"{side}_{name}") for name in ex]
        return (tagged.group_by(col).agg(sums)
                .rename({col: "bodyId"}))

    pre = endpoint("pre", "bodyId_pre")
    post = endpoint("post", "bodyId_post")
    return pre.join(post, on="bodyId", how="full", coalesce=True).collect()


def shares_mcns() -> pl.DataFrame:
    path = (be.DATASETS / "male-cns_v1_0" /
            "male-cns_v1_0_allneurons_roi_count_df.parquet")
    d = pl.scan_parquet(path).select(
        "bodyId", "roi", "pre", "post").with_columns(
            pl.col("bodyId").cast(pl.Utf8, strict=False),
            pl.col("roi").cast(pl.Utf8, strict=False),
            pl.col("pre").cast(pl.Int64, strict=False),
            pl.col("post").cast(pl.Int64, strict=False))
    exact = {"VNC": "VNC", "CX": "CX", "SEZ": "GNG",
             "FB": "FB", "EB": "EB", "PB": "PB", "NO": "NO"}
    sums = [pl.col("pre").sum().alias("pre_total"),
            pl.col("post").sum().alias("post_total")]
    for name, token in exact.items():
        sums += [(pl.col("pre") * (pl.col("roi") == token).cast(pl.Int64))
                 .sum().alias(f"pre_{name}"),
                 (pl.col("post") * (pl.col("roi") == token).cast(pl.Int64))
                 .sum().alias(f"post_{name}")]
    return d.group_by("bodyId").agg(sums).collect()


def add_shares(s: pl.DataFrame, idx: pl.DataFrame, vol: str) -> pl.DataFrame:
    if vol == "MCNS":
        # The ROI table is hierarchical; use the index total as denominator.
        s = s.join(idx.select("bodyId", pl.col("pre").alias("idx_pre"),
                             pl.col("post").alias("idx_post")),
                   on="bodyId", how="left")
        s = s.with_columns(
            pl.coalesce("idx_pre", "pre_total").alias("pre_total"),
            pl.coalesce("idx_post", "post_total").alias("post_total"))
    else:
        s = s.with_columns(pl.col("pre_total").fill_null(0),
                           pl.col("post_total").fill_null(0))
    out = []
    for name in ("VNC", "CX", "SEZ", "FB", "EB", "PB", "NO"):
        out.append(
            (0.5 * (pl.col(f"pre_{name}").fill_null(0) /
                    pl.when(pl.col("pre_total") == 0).then(1)
                    .otherwise(pl.col("pre_total")) +
                    pl.col(f"post_{name}").fill_null(0) /
                    pl.when(pl.col("post_total") == 0).then(1)
                    .otherwise(pl.col("post_total")))).alias(f"{name.lower()}_share"))
    return s.with_columns(out)


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)
    PROC.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(DEFINITIONS, columns=["module", "rule", "expected_region"]).to_csv(
        TABLES / "01_module_definitions.csv", index=False)

    inventory = []
    candidates = []
    for vol, safe in DATASETS:
        print(f"[277] region shares {vol}")
        idx = load_index(vol, safe)
        s = (shares_mcns() if vol == "MCNS" else shares_fafb_banc(vol))
        s = add_shares(s, idx, vol)
        s.write_parquet(PROC / f"region_shares_{vol}.parquet")
        base = (idx.select("bodyId", "type")
                .join(s, on="bodyId", how="left")
                .with_columns(
                    pl.col("type").cast(pl.Utf8, strict=False),
                    *[pl.col(f"{m.lower()}_share").fill_null(0.0)
                      for m in ("VNC", "CX", "SEZ", "FB", "EB", "PB", "NO")]))
        typed = base.filter(~pl.col("type").is_in(list(SENT)))
        cand_start = len(candidates)
        # A native type is selected when at least half of its typed bodyIds are
        # region-major. Selected types enter whole, matching the existing
        # type-level module convention; the region-major share is the selector,
        # not a per-bodyId filter.
        sel = {}
        for mod in ("VNC", "CX", "SEZ"):
            flag = (pl.col(f"{mod.lower()}_share") >= 0.5)
            g = (typed.group_by("type").agg(
                pl.len().alias("n_typed"),
                flag.sum().alias("n_region")))
            g = g.with_columns(
                (pl.col("n_region") / pl.col("n_typed")).alias("region_share"),
                (pl.col("n_region") / pl.col("n_typed") >= 0.5).alias("selected"))
            sel[mod] = g
            if vol == "FAFB" and mod == "VNC":
                continue
            for r in g.iter_rows(named=True):
                candidates.append({
                    "volume": vol, "module": mod,
                    "native_type": r["type"], "n_typed": r["n_typed"],
                    "n_region": r["n_region"],
                    "region_share": r["region_share"],
                    "selected": r["selected"],
                })

        old = old_assign(vol)
        x = base.join(old, on="bodyId", how="left")
        vnc_types = set(sel["VNC"].filter(pl.col("selected"))["type"].to_list())
        cx_types = set(sel["CX"].filter(pl.col("selected"))["type"].to_list())
        sez_types = set(sel["SEZ"].filter(pl.col("selected"))["type"].to_list())

        rows = []
        for r in x.iter_rows(named=True):
            typ = r["type"]
            old_mod = r["module"] or "other"
            if typ in SENT:
                module, mtype, sub = "untyped", f"UNKNOWN::{vol}", ""
            elif old_mod in ("optic", "MB", "clock", "LH", "AL"):
                module, mtype, sub = old_mod, r["module_type"], ""
            elif old_mod == "untyped":
                module, mtype, sub = "untyped", f"UNKNOWN::{vol}", ""
            elif typ in vnc_types:
                module, mtype, sub = "VNC", typ, ""
            elif typ in cx_types:
                module, mtype = "CX", typ
                if r["fb_share"] >= 0.5:
                    sub = "CX_FB"
                elif r["eb_share"] >= 0.5:
                    sub = "CX_EB"
                else:
                    sub = "CX_other"
            elif typ in sez_types:
                module, mtype, sub = "SEZ", typ, ""
            else:
                module, mtype, sub = "other", typ, ""
            rows.append({
                "bodyId": r["bodyId"], "native_type": typ,
                "module": module, "module_type": mtype,
                "cx_submodule": sub, "typed": typ not in SENT,
                "old_module": old_mod,
                "vnc_share": r["vnc_share"], "cx_share": r["cx_share"],
                "sez_share": r["sez_share"], "fb_share": r["fb_share"],
                "eb_share": r["eb_share"],
            })
        a = pl.DataFrame(rows)
        a.write_parquet(PROC / f"module_assignments_expanded_{vol}.parquet")

        # Fill n_in_module in the candidate rows after precedence.
        cnt_map = {
            (r["module"], r["module_type"]): int(r["n_neurons"])
            for r in (a.filter(pl.col("module").is_in(["VNC", "CX", "SEZ"]))
                      .group_by("module", "module_type")
                      .agg(pl.len().alias("n_neurons"))
                      .iter_rows(named=True))}
        for i in range(cand_start, len(candidates)):
            row = candidates[i]
            row["n_in_module"] = cnt_map.get(
                (row["module"], row["native_type"]), 0)

        for mod in MODULES:
            part = a.filter(pl.col("module") == mod)
            if not part.height:
                inventory.append({"volume": vol, "module": mod,
                                  "module_type": None, "native_type": None,
                                  "n_neurons": 0})
                continue
            for r in (part.group_by("module_type").agg(pl.len().alias("n_neurons"))
                      .iter_rows(named=True)):
                inventory.append({"volume": vol, "module": mod,
                                  "module_type": r["module_type"],
                                  "native_type": r["module_type"],
                                  "n_neurons": r["n_neurons"]})
        for sub in SUBMODULES:
            part = a.filter(pl.col("cx_submodule") == sub)
            if part.height:
                for r in (part.group_by("module_type").agg(pl.len().alias("n_neurons"))
                          .iter_rows(named=True)):
                    inventory.append({"volume": vol, "module": sub,
                                      "module_type": r["module_type"],
                                      "native_type": r["module_type"],
                                      "n_neurons": r["n_neurons"]})
        print(f"[277] {vol}: " + ", ".join(
            f"{m}={a.filter(pl.col('module')==m).height}"
            for m in MODULES + ["other", "untyped"]))
        if vol != "FAFB":
            print(f"[277] {vol}: CX submodules " + ", ".join(
                f"{k}={a.filter(pl.col('cx_submodule')==k).height}"
                for k in SUBMODULES))

    pd.DataFrame(inventory).to_csv(
        TABLES / "02_module_type_inventory.csv", index=False)
    cd = pd.DataFrame(candidates)
    cd["n_in_module"] = cd["n_in_module"].fillna(0).astype(int)
    cd.to_csv(TABLES / "03_region_share_candidates.csv", index=False)

    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/277_expanded_module_inventory.py",
        "modules": MODULES, "submodules": SUBMODULES,
        "definitions": "CX=EB|FB|PB|NO; VNC=VNC-majority; SEZ=GNG proxy",
        "precedence": "clock > AL > LH > MB > optic > VNC > CX > SEZ > other",
        "outputs": [str(TABLES / "01_module_definitions.csv"),
                    str(TABLES / "02_module_type_inventory.csv"),
                    str(TABLES / "03_region_share_candidates.csv")],
        "region_share_method": "0.5*(pre region/pre total + post region/post total); "
                               "a type is selected when >=50% of its typed bodyIds "
                               "have share>=0.5 and then enters whole",
    }
    (RECORD / "run_manifest_277.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print("[277] done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
