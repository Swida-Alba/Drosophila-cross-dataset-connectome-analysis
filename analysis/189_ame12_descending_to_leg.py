#!/usr/bin/env python
"""189 - aMe12/photo-clock-DN circuits extended to MCNS descending -> leg motor.

Question
    The user's anchor: aMe12 VT-Kir + pan-clock silencing abolishes the
    morning lights-on startle. The photo->clock->DN inventory is in `188`;
    this run adds the VNC output side. Which FM-shared (FAFB+MCNS)
    photo->clock->DN family circuits can be connected to MCNS descending ->
    leg motor circuits, and which of those edges are BANC-supported?

Inputs
    data/clock-paths-32types/photo-to-descending/clock_including_summary/tables/
      clock_bridge_shared.csv, bridge_triples_banc_v888.csv
    data/clock-paths-32types/modules/census/module_scope_descending.csv
    data/clock-network-32types/tables/20_direct_io_edges_male-cns_v1_0.csv
    data/clock_validated_32types/LabelMapper_clock_32types_FAFB-MCNS-BANC.json
    DROCAT neuron indexes: male-cns_v1_0, banc_v888
    DROCAT connection caches: cache/male-cns_v1_0, cache/banc_v888

Outputs
    data/clock-paths-32types/aMe12-masking/leg-circuit/
      README.md, manifest.json
      tables/01_fm_shared_photo_clock_dn_families.csv
      tables/02_mcns_dn_leg_mn.csv
      tables/03_banc_supported_dn_leg_by_family.csv
      tables/04_mcns_exact_clock_dn_leg_routes.csv
      tables/05_gf_dnp01_ttmn.csv
      tables/06_family_candidates.csv
      tables/07_direct_clock_partner_gap.csv
    records/2026-11-02_type_mapper-ame12-descending-leg/

Rule
    FM-shared = the (source, first_clock, DN family) triple is present in both
    FAFB and MCNS in the stored bridge census. MCNS is used for the exact
    DN->leg-MN edges because it contains the VNC; FAFB is brain-only. BANC is
    support-only: a direct edge at >=3 synapses between the same DN type and
    the MCNS-mapped leg-MN type, never a BANC path run. BodyIds are strings.
    Anatomy, not physiology.

Literature anchor
    Tang et al. 2022 Sci Adv 8:eabo5506 (xCEOs; aMe12/VT-Kir is the user's
    anchor). Reinhard et al. 2024 Nat Commun 15:10392 (clock connectome).
    Jiang et al. 2025 Curr Biol 35:1750-1764.e3 (DNp27 pre-dawn brake).
    Namiki et al. 2018 eLife 7:e34272 and Cheong et al. 2026 eLife 13:e96084
    (descending->motor organization in the MANC). Bidell et al. 2024 iScience
    27:109819 and Rieger et al. 2003 J Biol Rhythms 18:377-391 (masking input).
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()

ROOT = be.PROJECT
PATHS = ROOT / "data" / "clock-paths-32types"
OUT = PATHS / "aMe12-masking" / "leg-circuit"
TABLES = OUT / "tables"
RECORD = be.new_record("type_mapper-ame12-descending-leg")

LABEL_MAP = ROOT / "data" / "clock_validated_32types" / \
    "LabelMapper_clock_32types_FAFB-MCNS-BANC.json"
CENSUS = PATHS / "modules" / "census" / "module_scope_descending.csv"
BRIDGE = PATHS / "photo-to-descending" / "clock_including_summary" / "tables"
IO = ROOT / "data" / "clock-network-32types" / "tables" / \
    "20_direct_io_edges_male-cns_v1_0.csv"

MCNS_INDEX = be.NEURON_INDEXES / "male-cns_v1_0" / "neuron_index.parquet"
BANC_INDEX = be.NEURON_INDEXES / "banc_v888" / "neuron_index.parquet"
MCNS_CACHE = be.CACHE / "male-cns_v1_0" / "connections.parquet"
BANC_CACHE = be.CACHE / "banc_v888" / "connections.parquet"

FLOOR = 3
LEG_NEUROMERES = {"T1", "T2", "T3"}


def log(*a):
    print("[189]", *a, flush=True)


def clock_map():
    j = json.load(open(LABEL_MAP, encoding="utf-8"))
    labels = j["source_mapping"]["custom_label"]
    out = {}
    for lab, ids in zip(labels, j["source_mapping"]["male-cns:v1.0"]):
        out[lab] = [str(i) for i in ids]
    return out


def banc_clock_map():
    j = json.load(open(LABEL_MAP, encoding="utf-8"))
    labels = j["source_mapping"]["custom_label"]
    out = {}
    for lab, ids in zip(labels, j["source_mapping"]["banc_v888"]):
        out[lab] = [str(i) for i in ids]
    return out


def load_indexes():
    m = pd.read_parquet(MCNS_INDEX,
                        columns=["bodyId", "type", "superclass",
                                 "somaNeuromere", "mancType"])
    m["bodyId"] = m.bodyId.astype(str)
    b = pd.read_parquet(BANC_INDEX,
                        columns=["bodyId", "type", "super_class",
                                 "Function", "manc_cell_type",
                                 "malecns_cell_type", "body_part_effector"])
    b["bodyId"] = b.bodyId.astype(str)
    return m, b


def load_cache(path: Path) -> pd.DataFrame:
    c = pd.read_parquet(path, columns=["bodyId_pre", "bodyId_post", "weight"])
    c["bodyId_pre"] = c.bodyId_pre.astype(str)
    c["bodyId_post"] = c.bodyId_post.astype(str)
    return c[c.weight >= FLOOR]


def fm_shared():
    b = pd.read_csv(BRIDGE / "clock_bridge_shared.csv", dtype=str)
    b = b[b.shared_fm == "True"].copy()
    b["BANC"] = pd.to_numeric(b.BANC, errors="coerce").fillna(0).astype(int)
    b["FAFB"] = pd.to_numeric(b.FAFB, errors="coerce").fillna(0).astype(int)
    b["MCNS"] = pd.to_numeric(b.MCNS, errors="coerce").fillna(0).astype(int)
    return b.drop_duplicates(subset=["source", "first_clock", "dn_family"])


def mcns_dn_leg(m, cache):
    dn = m[m.superclass == "descending_neuron"].copy()
    mn = m[(m.superclass == "vnc_motor")
           & (m.somaNeuromere.isin(LEG_NEUROMERES))].copy()
    dn_ids, mn_ids = set(dn.bodyId), set(mn.bodyId)
    e = cache[cache.bodyId_pre.isin(dn_ids) & cache.bodyId_post.isin(mn_ids)]
    e = e.groupby(["bodyId_pre", "bodyId_post"], as_index=False).weight.sum()
    e["dn_type"] = e.bodyId_pre.map(dict(zip(dn.bodyId, dn.type)))
    e["mn_type"] = e.bodyId_post.map(dict(zip(mn.bodyId, mn.type)))
    e["mn_manc_type"] = e.bodyId_post.map(dict(zip(mn.bodyId, mn.mancType)))
    e["mn_neuromere"] = e.bodyId_post.map(dict(zip(mn.bodyId, mn.somaNeuromere)))
    return e


def banc_dn_leg(b, cache):
    motor = b[(b.super_class == "motor")
              & ((b.Function.isin(["leg_motor", "jump_escape"]))
                 | (b.body_part_effector.isin(
                     ["front_leg", "middle_leg", "hind_leg"])))].copy()
    dn = b[b.super_class == "descending"].copy()
    dn_ids, mn_ids = set(dn.bodyId), set(motor.bodyId)
    e = cache[cache.bodyId_pre.isin(dn_ids) & cache.bodyId_post.isin(mn_ids)]
    e = e.groupby(["bodyId_pre", "bodyId_post"], as_index=False).weight.sum()
    e["dn_type"] = e.bodyId_pre.map(dict(zip(dn.bodyId, dn.type)))
    e["banc_mn_type"] = e.bodyId_post.map(dict(zip(motor.bodyId, motor.type)))
    e["mcns_mn_type"] = e.bodyId_post.map(dict(zip(motor.bodyId,
                                                   motor.manc_cell_type)))
    e["malecns_mn_type"] = e.bodyId_post.map(dict(zip(motor.bodyId,
                                                       motor.malecns_cell_type)))
    return e


def mcns_clock_dn_mn(clock, dn_leg, cache):
    dn = dn_leg[["bodyId_pre", "dn_type"]].drop_duplicates()
    dn_ids = set(dn.bodyId_pre)
    clock_ids = {i for ids in clock.values() for i in ids}
    cd = cache[cache.bodyId_pre.isin(clock_ids)
               & cache.bodyId_post.isin(dn_ids)]
    cd = cd.groupby(["bodyId_pre", "bodyId_post"], as_index=False).weight.sum()
    cd["clock_type"] = cd.bodyId_pre.map(
        {i: lab for lab, ids in clock.items() for i in ids})
    cd["dn_type"] = cd.bodyId_post.map(dict(zip(dn.bodyId_pre, dn.dn_type)))
    route = cd.merge(dn_leg, left_on="bodyId_post", right_on="bodyId_pre",
                     suffixes=("_clock_dn", "_dn_mn"))
    route = route.rename(columns={"dn_type_dn_mn": "dn_type",
                                  "weight_clock_dn": "weight_clock_dn",
                                  "weight_dn_mn": "weight_dn_mn"})
    return route


def family_of(dn_type, census):
    return census.get(dn_type, "")


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    be.preserve_prior_manifest(RECORD)
    clock = clock_map()
    clock_banc = banc_clock_map()
    m, b = load_indexes()
    cs = (pd.read_csv(CENSUS, dtype=str)
          .query("kept == 'True' and dataset == 'MCNS'"))
    census = dict(zip(cs.type_key, cs.module_label))
    shared = fm_shared()
    shared["family_short"] = shared.dn_family.str.replace(
        "descending_", "", regex=False)
    family_pairs = set(zip(shared.first_clock, shared.family_short))

    mcns_cache = load_cache(MCNS_CACHE)
    banc_cache = load_cache(BANC_CACHE)
    dn_leg = mcns_dn_leg(m, mcns_cache)
    dn_leg["dn_family"] = dn_leg.dn_type.map(census)
    banc_leg = banc_dn_leg(b, banc_cache)

    # BANC support for the exact DN type -> MCNS-mapped leg MN type.
    banc_leg = banc_leg.rename(columns={"dn_type": "banc_dn_type",
                                        "mcns_mn_type": "mn_type"})
    banc_leg = banc_leg.dropna(subset=["mn_type"])
    banc_agg = (banc_leg.groupby(["banc_dn_type", "mn_type"], as_index=False)
                .agg(banc_weight=("weight", "sum"),
                     banc_mn_type=("banc_mn_type", "first"),
                     n_banc_edges=("weight", "size")))
    pair = dn_leg.merge(banc_agg,
                        left_on=["dn_type", "mn_type"],
                        right_on=["banc_dn_type", "mn_type"], how="left")
    pair["banc_supported"] = pair.banc_weight.notna().astype(bool)
    pair.to_csv(TABLES / "02_mcns_dn_leg_mn.csv", index=False)
    pair_support = (pair.groupby(["dn_type", "mn_type"], as_index=False)
                    .agg(banc_supported=("banc_supported", "max"),
                         banc_weight=("banc_weight", "max"),
                         banc_mn_type=("banc_mn_type", "first")))
    pair_type = (pair.groupby(["dn_family", "dn_type", "mn_type"],
                              as_index=False)
                 .agg(mcns_weight=("weight", "sum"),
                      banc_supported=("banc_supported", "max"),
                      banc_weight=("banc_weight", "max"),
                      n_bodyid_pairs=("weight", "size")))

    # FM-shared family table.
    shared.to_csv(TABLES / "01_fm_shared_photo_clock_dn_families.csv",
                  index=False)

    # Exact MCNS clock->DN->leg-MN routes, restricted to FM-shared pairs.
    route = mcns_clock_dn_mn(clock, pair, mcns_cache)
    route["dn_family"] = route.dn_type.map(census)
    route = route[[(c, f) in family_pairs
                   for c, f in zip(route.clock_type, route.dn_family)]]
    route = (route.groupby(["clock_type", "dn_family", "dn_type", "mn_type"],
                           as_index=False)
             .agg(routes=("weight_clock_dn", "size"),
                  weight_clock_dn=("weight_clock_dn", "sum"),
                  weight_dn_mn=("weight_dn_mn", "sum"),
                  n_dn_bodyids=("bodyId_post_clock_dn", "nunique"),
                  n_mn_bodyids=("bodyId_post_dn_mn", "nunique")))
    # BANC flags for the exact route.
    io = pd.read_csv(IO, dtype=str)
    io = io[(io.direction == "output") & (io.pass_1pct == "True")
            & io.partner.str.startswith("DN", na=False)]
    # BANC clock->DN support from the BANC leg table is built below.
    banc_clock_ids = {i for ids in clock_banc.values() for i in ids}
    banc_cd = (banc_cache.merge(
        pd.DataFrame({"bodyId_pre": list(banc_clock_ids)}),
        on="bodyId_pre", how="inner")
        .merge(b[b.super_class == "descending"][["bodyId", "type"]]
               .rename(columns={"bodyId": "bodyId_post", "type": "dn_type"}),
               on="bodyId_post", how="inner")
        .groupby(["bodyId_pre", "dn_type"], as_index=False).weight.sum())
    banc_cd["clock_type"] = banc_cd.bodyId_pre.map(
        {i: lab for lab, ids in clock_banc.items() for i in ids})
    banc_cd = (banc_cd.groupby(["clock_type", "dn_type"], as_index=False)
               .agg(banc_clock_dn_weight=("weight", "sum")))
    route = route.merge(banc_cd, on=["clock_type", "dn_type"], how="left")
    route = route.merge(
        pair_support[["dn_type", "mn_type", "banc_supported",
                      "banc_weight", "banc_mn_type"]],
        on=["dn_type", "mn_type"], how="left")
    route["banc_clock_dn"] = route.banc_clock_dn_weight.notna()
    route["banc_dn_mn"] = route.banc_supported.fillna(False).astype(bool)
    route["banc_both"] = route.banc_clock_dn & route.banc_dn_mn
    route.to_csv(TABLES / "04_mcns_exact_clock_dn_leg_routes.csv", index=False)

    # BANC-supported family/DN summary (type-level, no bodyId double count).
    g = pair_type[pair_type.banc_supported].copy()
    fam_rows = []
    for fam, sub in g.groupby("dn_family"):
        if not fam:
            continue
        top_dn = (sub.groupby("dn_type").banc_weight.sum()
                  .sort_values(ascending=False).index[0])
        top_mn = (sub.groupby("mn_type").banc_weight.sum()
                  .sort_values(ascending=False).index[0])
        fam_rows.append(dict(
            dn_family=fam, dn_types=sub.dn_type.nunique(),
            mn_types=sub.mn_type.nunique(), pairs=len(sub),
            mcns_weight=float(sub.mcns_weight.sum()),
            banc_weight=float(sub.banc_weight.sum()),
            top_dn=top_dn, top_mn=top_mn))
    pd.DataFrame(fam_rows).sort_values("banc_weight", ascending=False).to_csv(
        TABLES / "03_banc_supported_dn_leg_by_family.csv", index=False)

    # GF / DNp01 -> TTMn-like motor neurons in MCNS and BANC.
    gf_rows = []
    for dataset, idx, cache in (("MCNS", m, mcns_cache),
                                ("BANC", b, banc_cache)):
        if dataset == "MCNS":
            dn_ids = set(idx[idx.type == "DNp01"].bodyId)
            mn = idx[idx.type.isin(["TTMn", "STTMm", "Tergotr. MN"])]
            mn_col = "type"
        else:
            dn_ids = set(idx[idx.type == "DNp01"].bodyId)
            mn = idx[idx.manc_cell_type.isin(["TTMn", "STTMm", "Tergotr. MN"])]
            mn_col = "manc_cell_type"
        mn_ids = set(mn.bodyId)
        e = cache[cache.bodyId_pre.isin(dn_ids) & cache.bodyId_post.isin(mn_ids)]
        mn_map = dict(zip(mn.bodyId, mn[mn_col]))
        for r in e.itertuples(index=False):
            gf_rows.append(dict(
                dataset=dataset, pre_type="DNp01",
                post_type=mn_map.get(r.bodyId_post),
                weight=int(r.weight)))
    pd.DataFrame(gf_rows).to_csv(TABLES / "05_gf_dnp01_ttmn.csv", index=False)

    # Family candidate table + direct-clock-partner gap.
    direct = io[["clock_type", "partner", "ratio_adj"]].drop_duplicates()
    direct["dn_family"] = direct.partner.map(census)
    direct_clock = direct.groupby(["partner", "dn_family"], as_index=False).agg(
        clock_types=("clock_type", lambda s: "|".join(sorted(set(s)))),
        max_ratio_adj=("ratio_adj", "max"))
    cand = g.groupby(["dn_family", "dn_type"], as_index=False).agg(
        mcns_weight=("mcns_weight", "sum"),
        banc_weight=("banc_weight", "sum"),
        n_mn_types=("mn_type", "nunique"),
        top_mn=("mn_type", lambda s: s.value_counts().index[0]))
    cand = cand.merge(direct_clock.rename(columns={"partner": "dn_type"}),
                      on=["dn_type", "dn_family"], how="left")
    cand["direct_clock_partner"] = cand.clock_types.notna()
    cand.to_csv(TABLES / "06_family_candidates.csv", index=False)

    gap = direct.merge(pair_support.rename(columns={"dn_type": "partner"}),
                       on="partner", how="left")
    gap = gap.groupby(["clock_type", "partner", "dn_family"], as_index=False).agg(
        ratio_adj=("ratio_adj", "max"),
        mn_types=("mn_type", "nunique"),
        banc_dn_mn=("banc_supported", "max"))
    gap.to_csv(TABLES / "07_direct_clock_partner_gap.csv", index=False)

    manifest = dict(
        script="analysis/189_ame12_descending_to_leg.py",
        written_at=datetime.now().isoformat(timespec="seconds"),
        anchor="aMe12 VT-Kir + pan-clock suppresses lights-on morning startle",
        fm_shared_triples=len(shared),
        mcns_dn_leg_rows=int(len(pair)),
        banc_supported_dn_leg_rows=int(pair.banc_supported.sum()),
        mcns_dn_leg_type_pairs=int(len(pair_type)),
        mcns_dn_leg_unique_type_pairs=int(
            len(pair[["dn_type", "mn_type"]].drop_duplicates())),
        banc_supported_type_pairs=int(pair_type.banc_supported.sum()),        mcns_exact_routes=int(len(route)),
        routes_with_banc_both=int(route.banc_both.sum()),
        gf_rows=int(len(gf_rows)),
        outputs=dict(
            readme="data/clock-paths-32types/aMe12-masking/leg-circuit/README.md",
            tables="data/clock-paths-32types/aMe12-masking/leg-circuit/tables/",
            record=str(RECORD.relative_to(ROOT)),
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
