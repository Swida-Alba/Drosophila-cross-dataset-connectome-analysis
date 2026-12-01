#!/usr/bin/env python
"""269 — module definitions, native type inventories and bodyId assignments.

Question
    Which native types and bodyIds belong to FB, EB, optic lobe, MB, clock and
    LH in each brain-only volume, after the confirmed rules: intrinsic optic
    types only, and l-LNv assigned to clock only?

How
    Read the neuron indexes and the validated 32-type clock membership. Apply
    native type prefixes for FB/EB/MB/LH, the per-volume intrinsic optic field
    for optic, and bodyId membership for clock. Build exclusive bodyId
    assignments at native type level. No connectivity is read here.

Outputs
    data/sub_brain_regional/tables/
        01_module_definitions.csv
        02_module_type_inventory.csv
        12_clock32_membership.csv
        module_type_collisions.csv
    data/processed/sub_brain_regional/module_assignments_<volume>.parquet
    records/2026-11-16_sub-brain-regional-analysis/run_manifest_269.json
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

OUT = be.PROJECT / "data" / "sub_brain_regional"
TABLES = OUT / "tables"
PROC = be.PROCESSED / "sub_brain_regional"
RECORD = be.PROJECT / "records" / "2026-11-16_sub-brain-regional-analysis"
CLOCK_CSV = be.PROJECT / "data" / "clock_validated_32types" / \
    "combined_32types_per-dataset.csv"
SENT = {"", "Unknown", "None", "nan", "untyped"}
MODULES = ["FB", "EB", "optic", "MB", "clock", "LH", "AL"]
EXPECTED = {"FB": "FB", "EB": "EB", "optic": "optic",
            "MB": "MB", "clock": "distributed", "LH": "LH", "AL": "AL"}
DATASETS = [
    ("FAFB", "flywire_FAFB_v783", "FAFB_bodyIds"),
    ("MCNS", "male-cns_v1_0", "MCNS_bodyIds"),
    ("BANC", "banc_v888", "BANC_bodyIds"),
]
DEFINITIONS = [
    ("FB", "FB*; FAFB also CB.FB*", "FB"),
    ("EB", "ER* | ExR* | EPG*", "EB"),
    ("optic", "intrinsic optic types; l-LNv excluded", "optic"),
    ("MB", "KC*", "MB"),
    ("clock", "validated 32-type bodyIds", "distributed"),
    ("LH", "LH*", "LH"),
    ("AL", "ALPN | ALLN | ALIN | ALON (FAFB/MCNS); BANC AL Class categories", "AL"),
]


def load_index(safe: str) -> pl.DataFrame:
    d = pl.read_parquet(
        be.NEURON_INDEXES / safe / "neuron_index.parquet")
    d = d.with_columns(
        pl.col("bodyId").cast(pl.Utf8, strict=False),
        pl.col("type").cast(pl.Utf8, strict=False))
    return d


def al_mask(d: pl.DataFrame, vol: str) -> pl.Series:
    if vol == "FAFB":
        return d["cell_class"].cast(pl.Utf8).is_in(
            ["ALPN", "ALLN", "ALIN", "ALON"])
    if vol == "MCNS":
        return d["class"].cast(pl.Utf8).is_in(
            ["ALPN", "ALLN", "ALIN", "ALON"])
    return d["Class"].cast(pl.Utf8).is_in([
        "antennal_lobe_projection_neuron", "antennal_lobe_local_neuron",
        "antennal_lobe_centrifugal_neuron", "antennal_lobe_output_neuron"])


def optic_mask(d: pl.DataFrame, vol: str) -> pl.Series:
    t = d["type"]
    if vol == "FAFB":
        return ((d["super_class"].cast(pl.Utf8) == "optic")
                & ~t.is_in(["optic", "optic_lobes", "ocellar"])
                & (t != "l-LNv"))
    if vol == "MCNS":
        return ((d["superclass"].cast(pl.Utf8) == "ol_intrinsic")
                & (t != "l-LNv"))
    return ((d["super_class"].cast(pl.Utf8) == "optic_lobe_intrinsic")
            & (t != "l-LNv"))


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)
    PROC.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(DEFINITIONS, columns=["module", "rule", "expected_region"]).to_csv(
        TABLES / "01_module_definitions.csv", index=False)

    clock = pd.read_csv(CLOCK_CSV, dtype=str)
    clock_ids = {}
    clock_mem = []
    for lab, _, col in DATASETS:
        mapping = {}
        for r in clock.itertuples(index=False):
            for b in str(getattr(r, col)).split(";"):
                b = b.strip()
                if b:
                    if b in mapping and mapping[b] != r.type32:
                        raise SystemExit(f"[269] {lab}: clock bodyId {b} "
                                         f"has two labels")
                    mapping[b] = r.type32
        clock_ids[lab] = mapping
        for t32, grp in clock.groupby("type32"):
            n = sum(1 for b in mapping if mapping[b] == t32)
            clock_mem.append({"volume": lab, "type32": t32, "n_bodyIds": n})
        print(f"[269] {lab}: clock bodyIds {len(mapping)}, labels "
              f"{len(set(mapping.values()))}")
    pd.DataFrame(clock_mem).to_csv(
        TABLES / "12_clock32_membership.csv", index=False)

    inventory = []
    collisions = []
    for vol, safe, _ in DATASETS:
        d = load_index(safe)
        t = d["type"]
        type_mod = {}
        for typ in d["type"].unique().to_list():
            hits = []
            if (typ.startswith("FB") or (vol == "FAFB"
                                          and typ.startswith("CB.FB"))):
                hits.append("FB")
            if typ.startswith(("ER", "ExR", "EPG")):
                hits.append("EB")
            if typ.startswith("KC"):
                hits.append("MB")
            if typ.startswith("LH"):
                hits.append("LH")
            if len(hits) > 1:
                collisions.append({"volume": vol, "type": typ,
                                   "modules": ";".join(hits)})
            if hits:
                type_mod[typ] = hits[0]
        optic = optic_mask(d, vol)
        al = al_mask(d, vol)
        ck = d["bodyId"].map_elements(
            lambda b: clock_ids[vol].get(b), return_dtype=pl.Utf8)
        typed = ~t.is_in(list(SENT))
        module = []
        module_type = []
        for typ, c, opt, alflag, ty in zip(t.to_list(), ck.to_list(),
                                           optic.to_list(), al.to_list(),
                                           typed.to_list()):
            if not ty:
                module.append("untyped")
                module_type.append(f"UNKNOWN::{vol}")
            elif c is not None:
                module.append("clock")
                module_type.append(c)
            elif alflag:
                module.append("AL")
                module_type.append(typ)
            elif typ in type_mod:
                module.append(type_mod[typ])
                module_type.append(typ)
            elif opt:
                module.append("optic")
                module_type.append(typ)
            else:
                module.append("other")
                module_type.append(typ)
        assign = pl.DataFrame({
            "bodyId": d["bodyId"], "native_type": t,
            "module": module, "module_type": module_type,
            "typed": typed,
        })
        if assign.filter(pl.col("module") != "untyped").filter(
                pl.col("module_type").is_null()).height:
            raise SystemExit(f"[269] {vol}: null module_type")
        assign.write_parquet(PROC / f"module_assignments_{vol}.parquet")
        # module type inventory
        for module_name in MODULES:
            sub = assign.filter(pl.col("module") == module_name)
            if module_name == "clock":
                grp = sub.group_by("module_type").agg(
                    pl.len().alias("n_neurons"))
                for r in grp.iter_rows(named=True):
                    inventory.append({
                        "volume": vol, "module": module_name,
                        "module_type": r["module_type"],
                        "native_type": r["module_type"],
                        "n_neurons": r["n_neurons"],
                        "match_rule": "clock32_bodyid",
                        "expected_region": "distributed",
                        "is_clock": True,
                    })
            else:
                grp = sub.group_by("module_type", "native_type").agg(
                    pl.len().alias("n_neurons"))
                for r in grp.iter_rows(named=True):
                    inventory.append({
                        "volume": vol, "module": module_name,
                        "module_type": r["module_type"],
                        "native_type": r["native_type"],
                        "n_neurons": r["n_neurons"],
                        "match_rule": (
                            "intrinsic_field" if module_name == "optic"
                            else ("AL_class_field" if module_name == "AL"
                                  else ("FB_prefix+CB.FB" if module_name == "FB"
                                        and vol == "FAFB" else
                                        f"{module_name}_prefix"))),
                        "expected_region": EXPECTED[module_name],
                        "is_clock": False,
                    })
        print(f"[269] {vol}: " + ", ".join(
            f"{m}={assign.filter(pl.col('module')==m).height}"
            for m in MODULES + ["other", "untyped"]))

    pd.DataFrame(inventory).to_csv(
        TABLES / "02_module_type_inventory.csv", index=False)
    if collisions:
        pd.DataFrame(collisions).to_csv(
            TABLES / "module_type_collisions.csv", index=False)
    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "modules": MODULES,
        "clock_bodyids": {k: len(v) for k, v in clock_ids.items()},
        "inventory_rows": len(inventory),
        "collisions": collisions,
        "outputs": [str(TABLES / "01_module_definitions.csv"),
                    str(TABLES / "02_module_type_inventory.csv"),
                    str(TABLES / "12_clock32_membership.csv")],
    }
    (RECORD / "run_manifest_269.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print(f"[269] wrote {len(inventory)} inventory rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
