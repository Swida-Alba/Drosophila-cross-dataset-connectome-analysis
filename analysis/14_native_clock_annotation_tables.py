#!/usr/bin/env python
"""14: three native clock-annotation tables, one per volume, as the article's neuron-level input.

Question
    Which neurons does each volume call a clock neuron on its own annotation, named by bodyId?
      1  FAFB: every neuron whose `cell_type` is `circadian_clock` -- AGENTS.md §0's axiom, 242.
      2  male-CNS: the conventional clock nuclei by their own `type` names (52). male-CNS carries
         no clock column in any of its 53 index columns, so this is a curation of names, and the
         composite name `5thsLNv_LNd6` is carried through **separated** into the FAFB clock types
         the mapper claims for each of those four neurons.
      3  BANC: every neuron touched by ANY of `Class == 'circadian_neuron'`, `Sub Class == 'DN3'`,
         APDN3 (as `type` or `Sub Class`), `Sub Class == 'LPN'`.

Inputs
    `neuron_indexes/flywire_FAFB_v783/neuron_index.parquet` (the §0 index, read bodyIds as str);
    `neuron_indexes/male-cns_v1_0/neuron_index.parquet`;
    `datasets/banc_v888/banc_v888_allneurons_neuron_df.parquet`;
    `user_data/mcns_native_clock_types.csv` (the 10 names, read through 13's own matcher);
    `records/2026-10-02_type_mapper-mcns-clock-sets-mcns2/mcns_clock_set_membership.csv` for the
    separated FAFB names -- the claim basis, never a pool column (AGENTS.md §9).

Outputs
    `data/native_clock/{fafb_circadian_clock.csv, mcns_native_clock.csv, banc_clock_annotated.csv}`
    `records/<date>_native-clock-annotation-tables/{record.md, run_manifest.json, provenance.json}`

    Columns are the three the article names -- bodyId, type, instance -- plus the annotation
    columns that bear on clock identity in that volume, plus one boolean per membership criterion
    so a row states why it is in the table.

Versions
    DROCAT resolved through drocat_backend (never a hardcoded path); datasets
    `flywire_FAFB_v783`, `male-cns:v1.0`, `banc_v888`. Every name match is exact `==`, never
    `contains`: BANC's `type` column holds 22 peripheral `*_lPN` names that a `contains('LPN')`
    would sweep in beside the 7 clock LPNs, and `contains('DN3')` would fold `APDN3` into `DN3`.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

MCNS_CURATED = "mcns_native_clock_types.csv"
OUT_DIR = "native_clock"
MEMBERSHIP = ("records/2026-10-02_type_mapper-mcns-clock-sets-mcns2/"
              "mcns_clock_set_membership.csv")


def exact_set(df, column, value):
    """bodyIds where `column` equals `value` exactly -- the only match rule AGENTS.md §0 allows."""
    return set(df.loc[df[column].astype(str) == value, "bodyId"])


def prune_empty(df):
    """Drop columns with no value in any row: the article asked for annotation columns, and an
    all-empty one is a column that says nothing about any neuron. What was dropped is recorded.
    NaN has to be treated as empty here -- `astype(str)` turns it into the string 'nan', which is
    non-empty and would let a wholly-null column sail through."""
    def filled(series):
        s = series.dropna().astype(str).str.strip()
        return bool(((s != "") & (s.str.lower() != "nan")).any())

    blank = [c for c in df.columns if not filled(df[c])]
    return df.drop(columns=blank), blank


def str_ids(df):
    df = df.copy()
    df["bodyId"] = df.bodyId.astype(str)
    return df


def fafb_table():
    d = str_ids(pd.read_parquet(be.NEURON_INDEXES / "flywire_FAFB_v783" / "neuron_index.parquet"))
    sel = d[d.cell_type.astype(str) == "circadian_clock"].copy()
    cols = ["bodyId", "type", "instance", "cell_type", "super_class", "cell_class",
            "hemilineage", "post", "additional_type(s)"]
    sel = sel[cols].sort_values(["type", "instance", "bodyId"])
    sel, pruned = prune_empty(sel)
    return sel, {"n": len(sel), "types": int(sel.type.nunique()),
                 "instance_nonempty": int((sel.instance.astype(str).str.strip() != "").sum()),
                 "pruned_empty_columns": pruned}


def mcns_table():
    d = str_ids(pd.read_parquet(be.NEURON_INDEXES / "male-cns_v1_0" / "neuron_index.parquet"))
    cur = pd.read_csv(be.USER_DATA / MCNS_CURATED, dtype=str, keep_default_na=False)
    names = [r.value.strip() for r in cur.itertuples()]
    per_name = {}
    ids = set()
    for n in names:
        got = exact_set(d, "type", n)
        if not got:
            raise SystemExit(f"[14] {MCNS_CURATED}: type == {n!r} resolves to 0 male-CNS neurons")
        per_name[n] = len(got)
        ids |= got
    sel = d[d.bodyId.isin(ids)].copy()
    mem = pd.read_csv(be.PROJECT / MEMBERSHIP, dtype=str, keep_default_na=False)
    fafb_by_bodyid = dict(zip(mem.bodyId, mem.mapped_from_FAFB_clock_types))
    sel["fafb_clock_type"] = sel.bodyId.map(fafb_by_bodyid).fillna("")
    # `group` is left out deliberately: it holds a numeric cluster id, not an annotation, and it
    # arrives float-widened ("11901.0") -- the same trap AGENTS.md §9 records for bodyIds.
    cols = ["bodyId", "type", "instance", "fafb_clock_type", "class", "subclass", "superclass",
            "supertype", "status"]
    missing = [c for c in cols if c not in sel.columns]
    if missing:
        raise SystemExit(f"[14] male-CNS index lacks columns {missing}")
    sel = sel[cols].sort_values(["type", "instance", "bodyId"])
    split = sel[sel.type == "5thsLNv_LNd6"][["bodyId", "fafb_clock_type"]]
    sel, pruned = prune_empty(sel)
    return sel, {"pruned_empty_columns": pruned, "n": len(sel),
                 "types": int(sel.type.nunique()), "by_name": per_name,
                 "with_fafb_name": int((sel.fafb_clock_type != "").sum()),
                 "5thsLNv_LNd6_split": split.to_dict("records")}


def banc_table():
    d = str_ids(pd.read_parquet(be.DATASETS / "banc_v888" / "banc_v888_allneurons_neuron_df.parquet"))
    crit = {
        "in_Class_circadian_neuron": exact_set(d, "Class", "circadian_neuron"),
        "in_SubClass_DN3": exact_set(d, "Sub Class", "DN3"),
        "in_APDN3": exact_set(d, "type", "APDN3") | exact_set(d, "Sub Class", "APDN3"),
        "in_SubClass_LPN": exact_set(d, "Sub Class", "LPN"),
    }
    ids = set().union(*crit.values())
    sel = d[d.bodyId.isin(ids)].copy()
    for k, v in crit.items():
        sel[k] = sel.bodyId.isin(v)
    cols = ["bodyId", "type", "instance", "Class", "Sub Class", "cell_type", "region",
            "proofread", "status"] + list(crit)
    sel = sel[cols].sort_values(["Sub Class", "type", "instance", "bodyId"],
                                key=lambda s: s.astype(str))
    sel, pruned = prune_empty(sel)
    apdn3_type = exact_set(d, "type", "APDN3")
    apdn3_sub = exact_set(d, "Sub Class", "APDN3")
    lpn_periph = {v: int(d.type.astype(str).str.contains("LPN", case=False, regex=False).sum())
                  for v in ["contains LPN in type (the trap)"]}
    return sel, {"pruned_empty_columns": pruned, "n": len(sel), "criteria": {k: len(v) for k, v in crit.items()},
                 "apdn3_type_is_subset_of_subclass": bool(apdn3_type <= apdn3_sub),
                 "apdn3_by_type": len(apdn3_type), "apdn3_by_SubClass": len(apdn3_sub),
                 "union_equals_A_or_C": len(ids) == len(crit["in_Class_circadian_neuron"]
                                                     | crit["in_SubClass_DN3"]),
                 "contains_LPN_would_match_rows": lpn_periph,
                 "SubClass_partition": sel["Sub Class"].astype(str).value_counts().to_dict()}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    args = ap.parse_args()

    out = be.PROJECT / "data" / OUT_DIR
    out.mkdir(parents=True, exist_ok=True)
    tables, census = {}, {}
    for name, fn, path in (("FAFB circadian_clock", fafb_table, "fafb_circadian_clock.csv"),
                           ("male-CNS native clock", mcns_table, "mcns_native_clock.csv"),
                           ("BANC clock annotations", banc_table, "banc_clock_annotated.csv")):
        df, cen = fn()
        df.to_csv(out / path, index=False)
        tables[name] = str((out / path).relative_to(be.PROJECT))
        census[name] = dict(cen, file=path, columns=len(df.columns))
        print(f"[14] {name:24s} {len(df):4d} rows x {len(df.columns):2d} cols -> {path}")
        print(f"     {json.dumps(cen)[:300]}")

    record = be.new_record("native-clock-annotation-tables")
    man = {"stamp": args.stamp, "tables": tables, "census": census,
           "datasets": ["flywire_FAFB_v783", "male-cns:v1.0", "banc_v888"],
           "match_rule": "exact == only (AGENTS.md §0)",
           "membership_source": MEMBERSHIP}
    (record / "run_manifest.json").write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[14] record -> {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
