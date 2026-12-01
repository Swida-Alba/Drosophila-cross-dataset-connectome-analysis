#!/usr/bin/env python
"""287 — cross-volume audit of the four global modules.

Question
    How consistent are the four 4×4 module matrices, how much native-type
    mapper coverage does each compartment have, and what is left outside the
    typed partition?

How
    Read 285/286 outputs and the strict mapper. The only residual after the
    typed partition is `untyped`; report it separately. No connectivity is
    recomputed.

Outputs
    data/global_module_compartments/tables/
        09_global_module_cross_volume.csv
        09_global_module_matrix_similarity.csv
        10_global_module_mapper_coverage.csv
        11_global_module_untyped.csv
    records/2026-11-16_global-module-compartments/run_manifest_287.json
"""
from __future__ import annotations

import itertools
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()
from comparison.threshold_alignment import jaccard, rank_similarity  # noqa: E402

OUT = be.PROJECT / "data" / "global_module_compartments"
TABLES = OUT / "tables"
PROC = be.PROCESSED / "global_module_compartments"
EXP_PROC = be.PROCESSED / "sub_brain_regional_expanded"
RECORD = be.PROJECT / "records" / "2026-11-16_global-module-compartments"
MODULES = ["optic", "central_brain", "VNC", "GNG/SEZ"]
DATASETS = ["FAFB", "MCNS", "BANC"]


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    scope = pd.read_csv(TABLES / "03_global_module_scope.csv")
    scope.to_csv(TABLES / "09_global_module_cross_volume.csv", index=False)
    mats = {}
    for vol in DATASETS:
        m = pd.read_csv(TABLES / f"07_global_module_matrix_{vol}.csv")
        mats[vol] = {(r.source_module, r.target_module): float(r.weight)
                     for r in m.itertuples()}
    rows = []
    for a, b in itertools.combinations(DATASETS, 2):
        wa, wb = mats[a], mats[b]
        nza = {k for k, v in wa.items() if v > 0}
        nzb = {k for k, v in wb.items() if v > 0}
        rows.append({
            "volume_a": a, "volume_b": b,
            "cells_a_nonzero": len(nza), "cells_b_nonzero": len(nzb),
            "shared_nonzero_cells": len(nza & nzb),
            "jaccard_nonzero_cells": jaccard(nza, nzb),
            "rank_similarity": rank_similarity(wa, wb),
        })
    pd.DataFrame(rows).to_csv(
        TABLES / "09_global_module_matrix_similarity.csv", index=False)

    mapping = pd.read_csv(
        be.PROJECT / "data" / "global_dataset_comparison" / "tables" /
        "mapping_native_types.csv")
    coverage = []
    for vol in DATASETS:
        a = pl.read_parquet(
            PROC / f"global_module_assignments_{vol}.parquet")
        old = pl.read_parquet(
            EXP_PROC / f"module_assignments_expanded_{vol}.parquet").select(
                pl.col("bodyId").cast(pl.Utf8), "module")
        a = a.join(old, on="bodyId", how="left")
        for module in MODULES:
            sub = a.filter(pl.col("global_module") == module)
            statuses = []
            for t in sub["module_type"].unique().to_list():
                if t is None:
                    statuses.append("unmapped")
                    continue
                em = sub.filter(pl.col("module_type") == t)["module"].to_list()
                if any(x == "clock" for x in em):
                    statuses.append("clock32")
                    continue
                q = mapping[(mapping.volume == vol)
                            & (mapping.native_type == str(t))]
                statuses.append(str(q.iloc[0].mapper_status)
                                if len(q) else "unmapped")
            vc = pd.Series(statuses).value_counts().to_dict()
            coverage.append({
                "volume": vol, "module": module,
                "n_types": len(statuses),
                "clock32": vc.get("clock32", 0),
                "mapped": vc.get("mapped", 0),
                "native": vc.get("native", 0),
                "evidence_only": vc.get("evidence_only", 0),
                "conflict": vc.get("conflict", 0),
                "unmapped": vc.get("unmapped", 0),
            })
    pd.DataFrame(coverage).to_csv(
        TABLES / "10_global_module_mapper_coverage.csv", index=False)

    on = []
    for vol in DATASETS:
        a = pl.read_parquet(
            EXP_PROC / f"module_assignments_expanded_{vol}.parquet")
        n = a.height
        u = int(a.filter(~pl.col("typed")).height)
        on.append({"volume": vol, "typed": n - u, "untyped": u,
                   "untyped_share": u / n if n else None,
                   "typed_other": 0})
    pd.DataFrame(on).to_csv(
        TABLES / "11_global_module_untyped.csv", index=False)
    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/287_global_module_comparison.py",
        "modules": MODULES,
        "matrix_similarity_rows": len(rows),
        "untyped": on,
        "outputs": [str(TABLES / f) for f in (
            "09_global_module_cross_volume.csv",
            "09_global_module_matrix_similarity.csv",
            "10_global_module_mapper_coverage.csv",
            "11_global_module_untyped.csv")],
    }
    (RECORD / "run_manifest_287.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print("[287] done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
