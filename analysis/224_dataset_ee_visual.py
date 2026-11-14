#!/usr/bin/env python
"""224 — E→E visual / other split of the dataset-level non-clock rows.

Question
    The 34-row clock-bar comparison needs an E→E **visual** wedge for
    the FAFB and MCNS dataset rows. `222` saves the combined E→E share
    but not its source-category split. How much of each dataset's E→E
    L2 weight comes from visual sources, and what are the all-type
    equal-type-mean visual/other shares?

Inputs
    The `222` graph rebuilt through
    `analysis/222_dataset_2hop_shell.build_volume` (cache, mapper,
    type-edge aggregate).
    data/clock-upstream-2hop/dataset_baseline/tables/
        01_dataset_distribution.csv
        02_per_type_composition_<safe>.csv
    196 clock E→E visual/other per-type means (used by `223`, not here):
        data/clock-upstream-2hop/hypothesis_inhibition_wrap/thresholds/
        tables/07_per_clock_fafb_mcns_mean.csv

Outputs
    data/clock-upstream-2hop/dataset_baseline/tables/
        15_ee_visual_dataset_rows.csv
        16_ee_visual_by_type_<safe>.csv   (FAFB, MCNS)
    records/<date>_type_mapper-dataset-2hop-ee-visual/
        record.md, run_manifest.json, provenance.json

Method
    For FAFB and MCNS, the `222` L2 rows are filtered to the E→E cells
    (via E, source E); the source type's category is the `222`/`187`
    visual/central/sensory/other/unclassified mode. The visual and
    non-visual E→E weights are divided by the target's EIO weight.
    The dataset row is the **equal-type mean over every non-clock
    target**, including types with <5 bodies, matching the all-type
    rows requested for the 34-row figure.

Rule
    This is the same structural ≥3-synapse / >1 % graph as `222`; no
    new gate and no new NT call. The source category is a type metadata
    mode, not a claim about individual neurons. BANC is excluded here:
    it has no category metadata and its predicted NT is caveated.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ANALYSIS = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ANALYSIS))
import drocat_backend as be  # noqa: E402

be.use_drocat()

OUT = ROOT / "data" / "clock-upstream-2hop" / "dataset_baseline"
TABLES = OUT / "tables"
ORDER = ["FAFB", "MCNS"]
SAFE = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0"}


def log(*a):
    print(*a, flush=True)


def fail(msg: str):
    raise SystemExit(f"[224] FAIL: {msg}")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_module(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, ANALYSIS / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


m222 = _load_module("m222", "222_dataset_2hop_shell.py")


def split_volume(lab: str, snap) -> tuple[pd.DataFrame, pd.DataFrame]:
    v = m222.build_volume(lab, snap)
    per = v["per"]
    rows = v["rows"]
    src_cats = m222.category_map(lab, v["ctx"])
    rows = rows.copy()
    rows["src_category"] = rows["source"].map(src_cats).fillna(
        "unclassified")
    ee = rows[(rows.via_sign_his_i == "E")
              & (rows.src_sign_his_i == "E")].copy()
    ee["is_visual"] = ee.src_category.eq("visual")
    g = (ee.groupby(["target", "is_visual"]).weight_l2.sum()
         .unstack(fill_value=0.0))
    for col in (True, False):
        if col not in g.columns:
            g[col] = 0.0
    g = g.rename(columns={True: "EE_visual_weight",
                          False: "EE_other_weight"}).reset_index()
    d = per[["target", "category", "EIO_weight", "L2_weight",
             "EE_eio"]].merge(g, on="target", how="left")
    d[["EE_visual_weight", "EE_other_weight"]] = d[
        ["EE_visual_weight", "EE_other_weight"]].fillna(0.0)
    d["EE_visual_eio"] = np.where(
        d.EIO_weight > 0, d.EE_visual_weight / d.EIO_weight, np.nan)
    d["EE_other_eio"] = np.where(
        d.EIO_weight > 0, d.EE_other_weight / d.EIO_weight, np.nan)
    finite = d[["EE_eio", "EE_visual_eio", "EE_other_eio"]].dropna()
    dev = float((finite.EE_visual_eio + finite.EE_other_eio
                 - finite.EE_eio).abs().max()) if len(finite) else 0.0
    if dev > 1e-6:
        fail(f"{lab}: E→E split differs from EE_eio by {dev}")
    per_cols = ["target", "category", "EIO_weight", "L2_weight", "EE_eio",
                "EE_visual_weight", "EE_other_weight",
                "EE_visual_eio", "EE_other_eio"]
    return d[per_cols], rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stamp", default="v1")
    args = ap.parse_args()
    log("[224] start; E→E visual/other split of the dataset rows")
    snap = m222.get_mapper_snapshot()
    prov = be.provenance()
    log(f"[224] DROCAT {prov['drocat_sha'][:8]} dirty={prov['drocat_dirty']}")
    dist = pd.read_csv(TABLES / "01_dataset_distribution.csv")
    out_rows = []
    for lab in ORDER:
        per_split, rows = split_volume(lab, snap)
        per_split.to_csv(
            TABLES / f"16_ee_visual_by_type_{SAFE[lab]}.csv", index=False)
        r = dist[(dist.dataset == lab) & (dist.scope == "all")
                 & (dist.basis == "equal_type")].iloc[0]
        vis = float(per_split.EE_visual_eio.mean())
        oth = float(per_split.EE_other_eio.mean())
        ee = float(r.EE_eio)
        if abs(vis + oth - ee) > 1e-6:
            fail(f"{lab}: dataset split {vis}+{oth} != EE {ee}")
        out_rows.append({
            "dataset": lab, "n_types": int(r.n_types),
            "IE_eio": float(r.IE_eio), "II_eio": float(r.II_eio),
            "EI_eio": float(r.EI_eio), "O_eio": float(r.O_eio),
            "EE_eio": ee, "EE_visual_eio": vis,
            "EE_other_eio": oth,
            "EE_visual_fraction": (vis / (vis + oth) if (vis + oth) else 0.0),
            "U_all": float(r.U_all), "direct_eio": float(r.direct_eio),
            "all3_eio": float(r.all3_eio),
            "all3mod_eio": float(r.all3mod_eio),
        })
        log(f"[224] {lab}: n={int(r.n_types):,}; E→E visual "
            f"{100*vis:.2f}%, other {100*oth:.2f}%, combined {100*ee:.2f}%")
        del per_split, rows
    out = pd.DataFrame(out_rows)
    out.to_csv(TABLES / "15_ee_visual_dataset_rows.csv", index=False)

    record = be.new_record("type_mapper-dataset-2hop-ee-visual")
    be.preserve_prior_manifest(record)
    be.write_provenance(record)
    outputs = [TABLES / "15_ee_visual_dataset_rows.csv",
               TABLES / f"16_ee_visual_by_type_{SAFE['FAFB']}.csv",
               TABLES / f"16_ee_visual_by_type_{SAFE['MCNS']}.csv"]
    inputs = [TABLES / "01_dataset_distribution.csv",
              TABLES / f"02_per_type_composition_{SAFE['FAFB']}.csv",
              TABLES / f"02_per_type_composition_{SAFE['MCNS']}.csv"]
    run_manifest = {
        "stamp": args.stamp,
        "finished_at": datetime.now().isoformat(timespec="seconds"),
        "question": "E→E visual/other split of the dataset-level rows",
        "method": "222 L2 rows, via E + source E, source category visual "
                  "vs non-visual; equal-type mean over all targets",
        "inputs": [{"path": str(p.relative_to(ROOT)), "sha256": sha256(p),
                    "bytes": p.stat().st_size} for p in inputs],
        "outputs": [{"path": str(p.relative_to(OUT)), "sha256": sha256(p),
                     "bytes": p.stat().st_size} for p in outputs],
        "provenance": prov,
        "counts": json.loads(out.to_json(orient="records")),
    }
    (record / "run_manifest.json").write_text(
        json.dumps(run_manifest, indent=2) + "\n", encoding="utf-8")
    rec = [
        f"# 224 — E→E visual/other split of the dataset rows  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** The 34-row clock-bar comparison needs an E→E visual "
        "wedge for the FAFB and MCNS dataset rows; `222` saves only the "
        "combined E→E share.",
        "",
        "**Method.** Rebuild the `222` L2 rows, keep the E→E cells (via E, "
        "source E), split by the source type's `222`/`187` category "
        "(visual vs other), divide by the target EIO weight, and take the "
        "equal-type mean over **all** non-clock targets (including <5-body "
        "types). The clock E→E visual/other split is not recomputed here: "
        "it is the existing `196` per-clock mean used by `223`.",
        "",
        "**Result.** " + "; ".join(
            f"{r.dataset}: E→E visual **{100*r.EE_visual_eio:.2f}%**, "
            f"other **{100*r.EE_other_eio:.2f}%** "
            f"(combined {100*r.EE_eio:.2f}%, n={int(r.n_types):,})"
            for r in out.itertuples()) + ".",
        "",
        "**Outputs.** `tables/15_ee_visual_dataset_rows.csv`; "
        "`tables/16_ee_visual_by_type_<ds>.csv` (per-target evidence).",
        "",
        "**Caveats.** Source category is a type metadata mode; BANC has no "
        "category metadata and is excluded; anatomy, not physiology.",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']}; script "
        "`analysis/224_dataset_ee_visual.py`.",
    ]
    (record / "record.md").write_text("\n".join(rec) + "\n", encoding="utf-8")
    log(f"[224] record: {record}")
    log("[224] DONE")


if __name__ == "__main__":
    main()
