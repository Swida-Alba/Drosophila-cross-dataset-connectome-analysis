#!/usr/bin/env python
"""191 - Glut = inhibitory: photoreceptor -> clock -> DN -> MN circuit summary.

Question
    The user's convention: glutamate is inhibitory in Drosophila. Re-score
    the aMe12 photo -> clock leg, the typed multi-hop clock -> DN leg, and
    the MCNS DN -> leg-MN leg under Glut=I, then summarize the circuits
    that remain all-excitatory (ACh-only) and those that are mixed.

Inputs
    analysis/188_ame12_masking_paths.py (aMe12 lanes; E/I patched to Glut=I)
    data/processed/clock_network_32types_paths/clock_to_legDN_typed_v1/
      MCNS/production/route_paths_type.csv
    data/clock-paths-32types/aMe12-masking/leg-circuit/tables/
      02_mcns_dn_leg_mn.csv
    DROCAT neuron_indexes/male-cns_v1_0/neuron_index.parquet (consensusNt)

Outputs
    data/clock-paths-32types/aMe12-masking/glut-inhibitory/
      README.md, manifest.json
      tables/01_aMe12_lane_summary.csv
      tables/02_aMe12_clock_summary.csv
      tables/03_typed_clock_DN_summary.csv
      tables/04_DN_MN_NT.csv
      tables/05_allACh_composite_top200.csv
      tables/06_summary.csv
    data/processed/clock_ame12_glutI/ (full aMe12/typed/composite tables)
    records/2026-11-02_type_mapper-ame12-glut-inhibitory/

Rule
    E = acetylcholine only. I = glutamate, GABA, histamine. M = dopamine,
    serotonin, octopamine, tyramine. U = unknown/missing. `strict_ACh` means
    every edge is ACh; `E_compatible` allows unknown edges but no I/M. The
    DN -> MN sign is the DN's own MCNS consensusNt majority. Composite
    photo->clock->DN->MN is a type-level composition of the two stored
    legs, not a continuous bodyId path.
"""
from __future__ import annotations

import ast
import importlib.util
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()

ROOT = be.PROJECT
LEG = ROOT / "data" / "clock-paths-32types" / "aMe12-masking" / "leg-circuit"
OUT = ROOT / "data" / "clock-paths-32types" / "aMe12-masking" / "glut-inhibitory"
TABLES = OUT / "tables"
FULL = be.PROCESSED / "clock_ame12_glutI"
RECORD = be.new_record("type_mapper-ame12-glut-inhibitory")

TYPED = be.PROCESSED / "clock_network_32types_paths" / "clock_to_legDN_typed_v1" / \
    "MCNS" / "production" / "route_paths_type.csv"
MN = LEG / "tables" / "02_mcns_dn_leg_mn.csv"
INDEX = be.NEURON_INDEXES / "male-cns_v1_0" / "neuron_index.parquet"
LABEL_MAP = ROOT / "data" / "clock_validated_32types" / \
    "LabelMapper_clock_32types_FAFB-MCNS-BANC.json"

E_NT = {"acetylcholine"}
I_NT = {"glutamate", "gaba", "histamine"}
M_NT = {"dopamine", "serotonin", "octopamine", "tyramine"}
U_NT = {"", "unknown", "mixed", "unclear", "nan", "none", "<na>"}


def log(*a):
    print("[191]", *a, flush=True)


def load_a_me12():
    spec = importlib.util.spec_from_file_location(
        "m188", Path(__file__).with_name("188_ame12_masking_paths.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.E_NT = E_NT
    m.I_NT = I_NT
    m.M_NT = M_NT
    return m.aMe12_rows()


def signs(value):
    try:
        return [str(v).strip().lower() for v in ast.literal_eval(str(value))]
    except (ValueError, SyntaxError):
        return []


def classify(s):
    nA = sum(v in E_NT for v in s)
    nI = sum(v in I_NT for v in s)
    nM = sum(v in M_NT for v in s)
    nU = sum(v in U_NT for v in s)
    return dict(
        n_ACh=nA, n_I=nI, n_M=nM, n_U=nU,
        strict_ACh=(nA > 0 and nI == 0 and nM == 0 and nU == 0),
        E_compatible=(nA > 0 and nI == 0 and nM == 0),
        mixed_I=(nI > 0),
    )


def load_typed():
    d = pd.read_csv(TYPED, dtype=str)
    d["source_clock"] = d.path.str.split("->").str[0]
    d["target_dn"] = d.path.str.split("->").str[-1]
    d["n_hops"] = pd.to_numeric(d.length, errors="coerce")
    d["min_ratio_adj"] = pd.to_numeric(d.min_ratio_adj, errors="coerce")
    d["signs"] = d.nt_types.map(signs)
    cls = pd.DataFrame([classify(s) for s in d.signs], index=d.index)
    d = pd.concat([d, cls], axis=1)
    return d


def dn_nt():
    d = pd.read_parquet(INDEX, columns=["type", "consensusNt"])
    def majority(s):
        vals = [str(x) for x in s.dropna()
                if str(x) not in ("", "nan", "None")]
        return Counter(vals).most_common(1)[0][0] if vals else "unknown"
    return d.groupby("type").consensusNt.agg(majority).to_dict()


def load_mn():
    d = pd.read_csv(MN, dtype=str)
    d["weight"] = pd.to_numeric(d.weight, errors="coerce").fillna(0)
    d["banc_supported"] = d.banc_supported.astype(str).str.lower() == "true"
    d["banc_weight"] = pd.to_numeric(d.banc_weight, errors="coerce")
    g = (d.groupby(["dn_type", "mn_type"], as_index=False)
         .agg(mcns_weight=("weight", "sum"),
              banc_supported=("banc_supported", "max"),
              banc_weight=("banc_weight", "max"),
              n_bodyid_pairs=("weight", "size")))
    nt = dn_nt()
    g["dn_nt"] = g.dn_type.map(nt)
    g["dn_sign"] = g.dn_nt.map(
        lambda x: "E" if x in E_NT else "I" if x in I_NT
        else "M" if x in M_NT else "U")
    return g


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    FULL.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    be.preserve_prior_manifest(RECORD)
    labels = set(json.load(open(LABEL_MAP))["source_mapping"]["custom_label"])

    a = load_a_me12()
    a.to_csv(FULL / "ame12_paths_glutI.csv", index=False)
    typed = load_typed()
    typed.to_csv(FULL / "typed_paths_glutI.csv", index=False)
    mn = load_mn()
    mn.to_csv(FULL / "dn_mn_glutI.csv", index=False)

    a_lane = (a.groupby("lane", as_index=False)
              .agg(paths=("path", "size"),
                   strict_ACh=("strict_all_E", "sum"),
                   E_compatible=("E_compatible", "sum"),
                   mixed_I=("mixed_E_I", "sum")))
    a_lane.to_csv(TABLES / "01_aMe12_lane_summary.csv", index=False)
    a_clock = (a[a.target.isin(labels)]
               .groupby("target", as_index=False)
               .agg(paths=("path", "size"),
                    strict_ACh=("strict_all_E", "sum"),
                    E_compatible=("E_compatible", "sum"),
                    mixed_I=("mixed_E_I", "sum"))
               .sort_values("strict_ACh", ascending=False))
    a_clock.to_csv(TABLES / "02_aMe12_clock_summary.csv", index=False)
    t_dn = (typed.groupby("target_dn", as_index=False)
            .agg(paths=("path", "size"),
                 strict_ACh=("strict_ACh", "sum"),
                 E_compatible=("E_compatible", "sum"),
                 mixed_I=("mixed_I", "sum"),
                 best_min_ratio_adj=("min_ratio_adj", "max"))
            .sort_values("strict_ACh", ascending=False))
    t_dn.to_csv(TABLES / "03_typed_clock_DN_summary.csv", index=False)
    mn.to_csv(TABLES / "04_DN_MN_NT.csv", index=False)

    # All-ACh composite: aMe12 strict -> typed strict to an ACh DN -> ACh/BANC MN.
    a_strict = a[a.strict_all_E].copy()
    t_strict = typed[typed.strict_ACh].merge(
        mn[mn.banc_supported & (mn.dn_sign == "E")],
        left_on="target_dn", right_on="dn_type", how="inner")
    comp = a_strict.merge(t_strict, left_on="target",
                          right_on="source_clock", how="inner",
                          suffixes=("_a", "_t"))
    comp_agg = (comp.groupby(["target", "target_dn", "mn_type"],
                             as_index=False)
                .agg(aMe12_paths=("path_a", "nunique"),
                     typed_paths=("path_t", "nunique"),
                     best_aMe12_ratio=("min_ratio_adj_a", "max"),
                     best_typed_ratio=("min_ratio_adj_t", "max"),
                     example_aMe12=("path_a", "first"),
                     example_typed=("path_t", "first")))
    comp_agg["composite_pairs"] = (comp_agg.aMe12_paths
                                   * comp_agg.typed_paths)
    comp_agg.to_csv(FULL / "allACh_composite.csv", index=False)
    comp_agg.sort_values(["composite_pairs", "best_typed_ratio"],
                         ascending=False).head(200).to_csv(
        TABLES / "05_allACh_composite_top200.csv", index=False)

    summary = [
        dict(metric="aMe12_photo_clock_paths", value=len(a)),
        dict(metric="aMe12_strict_ACh", value=int(a.strict_all_E.sum())),
        dict(metric="aMe12_E_compatible", value=int(a.E_compatible.sum())),
        dict(metric="aMe12_mixed_I", value=int(a.mixed_E_I.sum())),
        dict(metric="typed_clock_DN_paths", value=len(typed)),
        dict(metric="typed_strict_ACh", value=int(typed.strict_ACh.sum())),
        dict(metric="typed_E_compatible", value=int(typed.E_compatible.sum())),
        dict(metric="typed_mixed_I", value=int(typed.mixed_I.sum())),
        dict(metric="allACh_composite_type_pairs",
             value=int(comp_agg.composite_pairs.sum())),
        dict(metric="allACh_composite_clocks",
             value=int(comp_agg.target.nunique())),
        dict(metric="allACh_composite_DNs",
             value=int(comp_agg.target_dn.nunique())),
        dict(metric="allACh_composite_MNs",
             value=int(comp_agg.mn_type.nunique())),
    ]
    pd.DataFrame(summary).to_csv(TABLES / "06_summary.csv", index=False)

    manifest = dict(
        script="analysis/191_glut_i_circuit_summary.py",
        written_at=datetime.now().isoformat(timespec="seconds"),
        convention="Glut=I; E=ACh only",
        aMe12_paths=int(len(a)),
        aMe12_strict_ACh=int(a.strict_all_E.sum()),
        typed_paths=int(len(typed)),
        typed_strict_ACh=int(typed.strict_ACh.sum()),
        allACh_composite_type_pairs=int(comp_agg.composite_pairs.sum()),
        allACh_composite_clocks=int(comp_agg.target.nunique()),
        allACh_composite_DNs=int(comp_agg.target_dn.nunique()),
        allACh_composite_MNs=int(comp_agg.mn_type.nunique()),
        record=str(RECORD.relative_to(ROOT)),
        outputs=dict(
            readme="data/clock-paths-32types/aMe12-masking/glut-inhibitory/README.md",
            tables="data/clock-paths-32types/aMe12-masking/glut-inhibitory/tables/",
            full="data/processed/clock_ame12_glutI/",
        ),
    )
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (RECORD / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(RECORD)
    log(manifest)
    log("wrote", OUT)


if __name__ == "__main__":
    main()
