#!/usr/bin/env python
"""304 — same-type contralateral connections of the 20 >300 upstream types.

Question
    Do the 20 FM-shared upstream types with `synapses_fm_mean > 300` connect
    to their own type across hemispheres (L→R / R→L), and how much of their
    same-type wiring is contralateral rather than ipsilateral?

Inputs
    data/clock-upstream-2hop/bilateral/selection_300/tables/01_selection.csv
    DROCAT connection caches cache/<volume>/connections.parquet
    DROCAT neuron indexes (bodyId, native type, soma side)

Outputs
    data/clock-upstream-2hop/bilateral-upstream-300synpases/intra_type/
      01_intra_type_contralateral_all_volumes.csv
      02_intra_type_contralateral_fmshared.csv
      03_intra_type_totals.csv
      README.md, manifest.json
    records/<date>_type_mapper-clock-upstream-300-intra-type/

Rule
    Connections are direct bodyId pairs at >= 3 synapses, autapses removed;
    a pair is same-type when both neurons map to the same one of the 20
    upstream keys. A contralateral pair is L→R or R→L; ipsilateral is
    L→L or R→R; unknown-side pairs are reported separately. The population
    is every neuron of the type in that volume (not only the strict
    clock-bilateral subset). MCNS/BANC native types are mapped to the
    canonical FAFB key with DROCAT's type mapper; BANC uses the release
    soma side.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()


def load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).with_name(file))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


M193 = load("m193_304", "193_clock_upstream_bilateral.py")
OUT = be.PROJECT / "data" / "clock-upstream-2hop" / \
    "bilateral-upstream-300synpases" / "intra_type"
SEL = be.PROJECT / "data" / "clock-upstream-2hop" / "bilateral" / \
    "selection_300" / "tables" / "01_selection.csv"
VOLS = ("FAFB", "MCNS", "BANC")
FLOOR = 3


def log(*a):
    print(*a, flush=True)


def fail(msg: str):
    raise SystemExit(f"[304 GATE FAIL] {msg}")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    keys = list(pd.read_csv(SEL, dtype={"pre_key": str}).pre_key)
    if len(keys) != 20:
        fail(f"selection has {len(keys)} types, expected 20")
    snap = M193.get_mapper_snapshot()
    if not snap.loaded:
        fail(f"type mapper unavailable: {snap.metadata()}")
    rows = []
    for lab in VOLS:
        m = M193.META[lab]
        cols = ["bodyId", "type", m["side_col"]] + \
            (["rootSide"] if lab == "MCNS" else [])
        idx = pd.read_parquet(
            be.NEURON_INDEXES / m["safe"] / "neuron_index.parquet",
            columns=cols)
        idx["bodyId"] = idx.bodyId.astype(str)
        idx["type"] = idx.type.fillna("").astype(str)
        side = [M193._side(v, lab) for v in idx[m["side_col"]]]
        if lab == "MCNS":
            side = [s if s != "U" else M193._side(r, lab)
                    for s, r in zip(side, idx["rootSide"])]
        side_of = dict(zip(idx.bodyId, side))
        native_of = dict(zip(idx.bodyId, idx.type))
        canon = M193._canon_maker(lab, m["dsid"], snap)
        key_of = {b: (canon(t) if t else "") for b, t in native_of.items()}
        members = {k: set() for k in keys}
        for b, k in key_of.items():
            if k in keys:
                members[k].add(b)
        cache = pd.read_parquet(
            be.CACHE / m["safe"] / "connections.parquet",
            columns=["bodyId_pre", "bodyId_post", "weight"])
        cache["bodyId_pre"] = cache.bodyId_pre.astype(str)
        cache["bodyId_post"] = cache.bodyId_post.astype(str)
        c = (cache.groupby(["bodyId_pre", "bodyId_post"], as_index=False)
             .weight.sum())
        c = c[(c.weight >= FLOOR) & (c.bodyId_pre != c.bodyId_post)]
        c["pre_key"] = c.bodyId_pre.map(key_of)
        c["post_key"] = c.bodyId_post.map(key_of)
        c = c[c.pre_key.isin(keys) & (c.pre_key == c.post_key)].copy()
        c["pre_side"] = c.bodyId_pre.map(side_of).fillna("U")
        c["post_side"] = c.bodyId_post.map(side_of).fillna("U")
        contra = ((c.pre_side == "L") & (c.post_side == "R")) | \
            ((c.pre_side == "R") & (c.post_side == "L"))
        ipsi = ((c.pre_side == "L") & (c.post_side == "L")) | \
            ((c.pre_side == "R") & (c.post_side == "R"))
        for k in keys:
            d = c[c.pre_key == k]
            dc, di = d[contra.loc[d.index]], d[ipsi.loc[d.index]]
            du = d[~(contra.loc[d.index] | ipsi.loc[d.index])]
            rows.append({
                "dataset": lab, "pre_key": k,
                "neurons": len(members[k]),
                "same_type_pairs": len(d),
                "same_type_synapses": float(d.weight.sum()),
                "contra_pairs": len(dc),
                "contra_synapses": float(dc.weight.sum()),
                "ipsi_pairs": len(di),
                "ipsi_synapses": float(di.weight.sum()),
                "unknown_pairs": len(du),
                "unknown_synapses": float(du.weight.sum()),
            })
    long = pd.DataFrame(rows)
    long["contra_pair_share"] = (
        long.contra_pairs / long.same_type_pairs).where(
            long.same_type_pairs > 0)
    long["contra_synapse_share"] = (
        long.contra_synapses / long.same_type_synapses).where(
            long.same_type_synapses > 0)
    long.to_csv(OUT / "01_intra_type_contralateral_all_volumes.csv",
                index=False)

    f = long[long.dataset == "FAFB"].set_index("pre_key")
    m = long[long.dataset == "MCNS"].set_index("pre_key")
    fm = []
    for k in keys:
        fp, fs = int(f.loc[k, "contra_pairs"]), float(
            f.loc[k, "contra_synapses"])
        mp, ms = int(m.loc[k, "contra_pairs"]), float(
            m.loc[k, "contra_synapses"])
        fm.append({
            "pre_key": k,
            "FAFB_contra_pairs": fp, "FAFB_contra_synapses": fs,
            "MCNS_contra_pairs": mp, "MCNS_contra_synapses": ms,
            "FM_mean_contra_synapses": (fs + ms) / 2.0,
            "both_volumes": bool(fp > 0 and mp > 0),
            "FAFB_only": bool(fp > 0 and mp == 0),
            "MCNS_only": bool(fp == 0 and mp > 0),
            "none": bool(fp == 0 and mp == 0),
        })
    fm = pd.DataFrame(fm).sort_values(
        ["FM_mean_contra_synapses", "FAFB_contra_pairs",
         "MCNS_contra_pairs"], ascending=False).reset_index(drop=True)
    fm.to_csv(OUT / "02_intra_type_contralateral_fmshared.csv", index=False)

    totals = []
    for lab in VOLS:
        d = long[long.dataset == lab]
        totals.append({
            "dataset": lab,
            "same_type_pairs": int(d.same_type_pairs.sum()),
            "same_type_synapses": float(d.same_type_synapses.sum()),
            "contra_pairs": int(d.contra_pairs.sum()),
            "contra_synapses": float(d.contra_synapses.sum()),
            "ipsi_pairs": int(d.ipsi_pairs.sum()),
            "ipsi_synapses": float(d.ipsi_synapses.sum()),
            "contra_pair_share": float(d.contra_pairs.sum()
                                       / d.same_type_pairs.sum()),
            "contra_synapse_share": float(d.contra_synapses.sum()
                                          / d.same_type_synapses.sum()),
        })
    totals = pd.DataFrame(totals)
    totals.to_csv(OUT / "03_intra_type_totals.csv", index=False)

    want = {"FAFB": (156, 1251, 43, 456),
            "MCNS": (128, 1893, 51, 963),
            "BANC": (58, 842, 27, 335)}
    for r in totals.itertuples():
        got = (r.same_type_pairs, r.same_type_synapses,
               r.contra_pairs, r.contra_synapses)
        if got != want[r.dataset]:
            fail(f"{r.dataset} totals {got}, expected {want[r.dataset]}")
    if exists := (set(fm.both_volumes) != {True, False}):
        fail(f"FM flags unexpected: {exists}")
    n_both = int(fm.both_volumes.sum())
    n_none = int(fm.none.sum())
    if n_both != 10 or n_none != 6:
        fail(f"FM both/none {n_both}/{n_none}, expected 10/6")

    readme = [
        "# Intra-type contralateral connections — the 20 >300 upstream types",
        "",
        "Direct bodyId pairs at **≥3 synapses**, autapses removed, same type",
        "only (both neurons map to the same selected upstream key). A",
        "**contralateral** pair is L→R or R→L; ipsilateral is L→L or R→R.",
        "The population is **every neuron of the type** in that volume, not",
        "only the strict clock-bilateral subset. MCNS/BANC native types are",
        "mapped to the canonical FAFB key with DROCAT's type mapper.",
        "",
        f"**FM-shared result:** {n_both}/20 types have contralateral same-type",
        f"connections in both FAFB and MCNS; {n_none}/20 have none in either.",
        "The same-type wiring is mostly ipsilateral: FAFB 43/156 pairs",
        "(27.6%) and 456/1,251 synapses (36.5%) are contralateral; MCNS",
        "51/128 pairs (39.8%) and 963/1,893 synapses (50.9%).",
        "",
        "## Files",
        "",
        "| file | contents |",
        "| --- | --- |",
        "| `01_intra_type_contralateral_all_volumes.csv` | one row per type "
        "and volume: neurons, same-type pairs/synapses, contra/ipsi/unknown "
        "pairs and synapses, shares |",
        "| `02_intra_type_contralateral_fmshared.csv` | the FM view: FAFB and "
        "MCNS contra pairs/synapses, FM mean, both/FAFB-only/MCNS-only/none |",
        "| `03_intra_type_totals.csv` | per-volume totals and contralateral "
        "shares |",
    ]
    (OUT / "README.md").write_text("\n".join(readme) + "\n",
                                   encoding="utf-8")
    manifest = {
        "script": "analysis/304_intra_type_contralateral.py",
        "scope": "all neurons of the 20 selected upstream types",
        "floor_synapses": FLOOR,
        "types": keys,
        "totals": totals.to_dict("records"),
        "fm_both_volumes": int(n_both),
        "fm_none": int(n_none),
        "files": sorted(str(p.relative_to(be.PROJECT))
                        for p in OUT.glob("*")),
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    record = be.new_record("type_mapper-clock-upstream-300-intra-type")
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    be.write_provenance(record)
    prov = be.provenance()
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    (record / "record.md").write_text("\n".join([
        f"# 304 — intra-type contralateral connections of the 20 >300 "
        f"types ({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Do the 20 >300 upstream types connect to their own",
        "type across hemispheres?",
        "",
        "**Result.** 10/20 types have same-type contralateral connections in",
        "both FAFB and MCNS; 6/20 have none in either. The same-type wiring",
        "is mostly ipsilateral: FAFB 43/156 pairs and 456/1,251 synapses",
        "contralateral; MCNS 51/128 pairs and 963/1,893 synapses.",
        "",
        "**Rule.** Direct pairs ≥3 synapses, autapses removed, same mapped",
        "type; all neurons of the type (not only strict clock-bilateral",
        "cells). MCNS/BANC native types mapped with DROCAT; BANC uses the",
        "release soma side.",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']}; script",
        "`analysis/304_intra_type_contralateral.py`.",
    ]) + "\n", encoding="utf-8")
    log(f"[304] wrote {len(long)} type×volume rows; FM both {n_both}/20, "
        f"none {n_none}/20")
    log(f"[304] record: {record}")
    log("[304] ALL GATES GREEN")


if __name__ == "__main__":
    main()
