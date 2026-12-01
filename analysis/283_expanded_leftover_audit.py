#!/usr/bin/env python
"""283 — what remains after the expanded modules are extracted.

Question
    After optic, MB, clock, LH, AL, CX, VNC and SEZ, which bodyIds, native types
    and classes remain in `other`, and which are still `untyped`?

How
    Read the expanded bodyId assignments and each neuron index. Report typed
    `other` and `untyped` separately, with superclass/class composition, top
    native types and strict-mapper status. No connectivity is recomputed.

Outputs
    data/sub_brain_regional_expanded/tables/
        15_expanded_leftover_summary.csv
        16_expanded_leftover_superclass.csv
        17_expanded_leftover_top_types.csv
    records/2026-11-16_expanded-region-modules/run_manifest_283.json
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
RECORD = be.PROJECT / "records" / "2026-11-16_expanded-region-modules"
DATASETS = [("FAFB", "flywire_FAFB_v783"), ("MCNS", "male-cns_v1_0"),
            ("BANC", "banc_v888")]


def index_cols(vol: str):
    if vol == "FAFB":
        return ["bodyId", "type", "super_class", "cell_class"], "super_class", "cell_class"
    if vol == "MCNS":
        return ["bodyId", "type", "superclass", "class"], "superclass", "class"
    return ["bodyId", "type", "super_class", "Class"], "super_class", "Class"


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    mapping = pd.read_csv(
        be.PROJECT / "data" / "global_dataset_comparison" / "tables" /
        "mapping_native_types.csv")
    summary, super_rows, top_rows = [], [], []
    for vol, safe in DATASETS:
        print(f"[283] {vol}")
        a = pl.read_parquet(
            PROC / f"module_assignments_expanded_{vol}.parquet")
        cols, sc, cl = index_cols(vol)
        idx = (pl.read_parquet(be.NEURON_INDEXES / safe / "neuron_index.parquet",
                               columns=cols)
               .with_columns(pl.col("bodyId").cast(pl.Utf8),
                             pl.col("type").cast(pl.Utf8)))
        d = a.join(idx, on="bodyId", how="left")
        total = d.height
        for label, pred in (("other", pl.col("module") == "other"),
                            ("untyped", pl.col("module") == "untyped"),
                            ("leftover_all", pl.col("module").is_in(
                                ["other", "untyped"]))):
            sub = d.filter(pred)
            n_types = sub["module_type"].n_unique()
            summary.append({
                "volume": vol, "leftover_group": label,
                "n_neurons": sub.height,
                "share_of_volume": sub.height / total if total else None,
                "n_native_types": n_types,
            })
            for r in (sub.with_columns(
                    pl.col(sc).fill_null("none").alias("superclass"),
                    pl.col(cl).fill_null("none").alias("class"))
                    .group_by("superclass").agg(pl.len().alias("n"))
                    .sort("n", descending=True).iter_rows(named=True)):
                super_rows.append({
                    "volume": vol, "leftover_group": label,
                    "superclass": r["superclass"], "n_neurons": r["n"],
                    "share_within": r["n"] / sub.height if sub.height else None,
                })
        other = d.filter(pl.col("module") == "other")
        for r in (other.with_columns(
                pl.col(sc).fill_null("none").alias("superclass"),
                pl.col(cl).fill_null("none").alias("class"))
                .group_by("module_type").agg(
                    pl.len().alias("n_neurons"),
                    pl.col("superclass").mode().first().alias("superclass"),
                    pl.col("class").mode().first().alias("class"))
                .sort("n_neurons", descending=True).head(25)
                .iter_rows(named=True)):
            sub = mapping[(mapping.volume == vol)
                          & (mapping.native_type == str(r["module_type"]))]
            top_rows.append({
                "volume": vol, "rank": len(
                    [x for x in top_rows if x["volume"] == vol]) + 1,
                "module_type": r["module_type"], "n_neurons": r["n_neurons"],
                "superclass": r["superclass"], "class": r["class"],
                "mapper_status": (str(sub.iloc[0].mapper_status)
                                  if len(sub) else "unmapped"),
            })
    pd.DataFrame(summary).to_csv(
        TABLES / "15_expanded_leftover_summary.csv", index=False)
    pd.DataFrame(super_rows).to_csv(
        TABLES / "16_expanded_leftover_superclass.csv", index=False)
    pd.DataFrame(top_rows).to_csv(
        TABLES / "17_expanded_leftover_top_types.csv", index=False)
    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/283_expanded_leftover_audit.py",
        "groups": ["other", "untyped", "leftover_all"],
        "outputs": [str(TABLES / f) for f in (
            "15_expanded_leftover_summary.csv",
            "16_expanded_leftover_superclass.csv",
            "17_expanded_leftover_top_types.csv")],
    }
    (RECORD / "run_manifest_283.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print("[283] done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
