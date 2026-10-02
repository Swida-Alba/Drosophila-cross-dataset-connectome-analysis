#!/usr/bin/env python
"""16: native clock annotation + mapper status, one row per neuron, per target volume.

Question
    For each volume, which neurons are clock neurons **by its own annotation**, which does the
    FAFB mapping **reach**, and how far does it reach? One row per neuron, carrying the native
    columns plus `is_native`, `mapper_status` and `fafb_mapped_type`.

`mapper_status` -- three tiers, defined on DROCAT's own decision and verified against published
numbers rather than assumed:

  claimed            the neuron is in an **adopted flow's** pool -- `03`'s claim set, the only
                     basis AGENTS.md §9 allows behind "the mapping maps something". 198 / 204.
  pooled             not claimed, but it sits in the pool of a pair the decision DID adopt
                     (that pair claims other neurons). BANC 2, male-CNS 15.
  evidence_reached   not claimed, and reached only through pairs the decision never adopted --
                     disclosure flows. BANC 7, male-CNS 0.

  The three are disjoint and their union is exactly the export's pool union: 207 BANC / 219
  male-CNS, which is §9's published pool basis. BANC's 2 + 7 are checked against
  `data/raw/type_mapping/banc_only_clock_neurons.csv` -- the nine A-B neurons `10` published --
  and against its stated causes (7 on unadopted flows: LMTe01 4, LTe71 1, CB3767 2; 2 inside an
  adopted flow whose pool excludes their bodyId: CB3508, l-LNv). A tier boundary that does not
  reproduce that decomposition is a bug, and this script says so and stops.

  Note what the tiers are NOT keyed on: the export's `mapping_status` is a derivation label, not
  the adoption verdict (`flow_is_claimed` asks only whether the target is in
  `mapping_target_types`), and 139 of BANC's 198 claimed neurons sit on rows it labels
  `valid_split_evidence`. Adoption here comes from `15`'s `claimed_body_ids`.

Inputs
    `data/native_clock/{banc_clock_annotated.csv, mcns_native_clock.csv}` (`14`),
    `data/mapped_clock/fafb_clock_to_{banc_v888,mcns_v1_0}.csv` (`15`),
    `data/raw/type_mapping/banc_only_clock_neurons.csv` (`10`, the verification target),
    `user_data/banc_mapped_type_annotations.csv` and `user_data/mcns_{double_claimed_assignments,
    mapped_type_annotations}.csv` (hand assignments; the FAFB clock type set they are checked against
    is re-derived from `neuron_indexes/flywire_FAFB_v783/neuron_index.parquet`, not restated).

Outputs
    `data/clock_native_and_mapper/{BANC,MCNS}_native_and_mapper.csv`
    `records/<date>_native-and-mapper-clock-tables/{record.md, run_manifest.json, provenance.json}`

Versions
    targets `banc_v888` and `male-cns:v1.0`; source `flywire_FAFB_v783`; mode `exact`.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

VOLUMES = {
    "BANC": {
        "native": "data/native_clock/banc_clock_annotated.csv",
        "mapped": "data/mapped_clock/fafb_clock_to_banc_v888.csv",
        "target_dataset": "banc_v888",
        # the volume's own index, so a neuron the mapping brings in still carries its own
        # annotation instead of a blank -- is_native says whether that annotation makes it clock
        "index": lambda: (lambda d: d[["bodyId", "type", "instance", "Class", "Sub Class"]])(
            pd.read_parquet(be.DATASETS / "banc_v888"
                            / "banc_v888_allneurons_neuron_df.parquet")),
        "expect": {"claimed": 198, "pooled": 2, "evidence_reached": 7, "pool_union": 207},
        "cross_check": "data/raw/type_mapping/banc_only_clock_neurons.csv",
        "page3_check": True,
        # six assignments, all of them for `SMP217` -- the neurons no FAFB clock flow mentions at
        # all. They are extra-mapper by definition (see the gate in build()), and 17 of BANC's 23
        # ambiguous neurons still carry no decision, which stays the finding reported in the census
        "custom": ["user_data/banc_mapped_type_annotations.csv"],
    },
    "MCNS": {
        "native": "data/native_clock/mcns_native_clock.csv",
        "mapped": "data/mapped_clock/fafb_clock_to_mcns_v1_0.csv",
        "target_dataset": "male-cns:v1.0",
        "index": lambda: (lambda d: d[["bodyId", "type", "instance"]])(
            pd.read_parquet(be.NEURON_INDEXES / "male-cns_v1_0" / "neuron_index.parquet")),
        "expect": {"claimed": 204, "pooled": 15, "evidence_reached": 0, "pool_union": 219},
        "cross_check": None,
        "page3_check": False,
        "custom": ["user_data/mcns_double_claimed_assignments.csv",
                   # the second file annotates what the mapping left unresolved and is NOT an input
                   # to 03's claim set -- adopting 105297 into the claims would move B from 204
                   "user_data/mcns_mapped_type_annotations.csv"],
    },
}


def split(cell):
    return [s for s in str(cell).split(";") if s]


_CLOCK_TYPES = None


def fafb_clock_types():
    """AGENTS.md §0's 21 FAFB clock `type` values, re-derived from the index rather than restated --
    a curated annotation that names a type outside this set is a typo or a different vocabulary, and
    the gate below refuses it."""
    global _CLOCK_TYPES
    if _CLOCK_TYPES is None:
        d = pd.read_parquet(be.NEURON_INDEXES / "flywire_FAFB_v783" / "neuron_index.parquet",
                            columns=["type", "cell_type"])
        _CLOCK_TYPES = frozenset(d[d.cell_type == "circadian_clock"]["type"].dropna().astype(str))
    return _CLOCK_TYPES


def custom_map(cfg):
    """bodyId -> the FAFB clock type a person assigned where the mapper left more than one.

    Two curated files feed this, and they mean different things: the double-claim assignments are
    an input to `03` (they moved the claim set), the mapped-type annotations are not (B stays 204).
    A bodyId named by both must be named the same type by both.
    """
    out, src = {}, {}
    for rel in cfg.get("custom") or []:
        f = be.PROJECT / rel
        if not f.is_file():
            raise SystemExit(f"[16] {rel} is named as a custom source but does not exist")
        cur = pd.read_csv(f, dtype=str, keep_default_na=False)
        need = {"bodyId", "assigned_fafb_type"}
        if not need <= set(cur.columns):
            raise SystemExit(f"[16] {rel} lacks {sorted(need - set(cur.columns))}")
        for r in cur.itertuples():
            b, v = str(r.bodyId).strip(), str(r.assigned_fafb_type).strip()
            if b in out and out[b] != v:
                raise SystemExit(f"[16] {b}: curated sources disagree ({out[b]} vs {v})")
            out[b] = v
            src.setdefault(b, []).append(rel.split("/")[-1])
    return out, src


def tiers(cfg, mapped):
    """claimed / pooled / evidence_reached, plus the FAFB type names behind each."""
    claimed, by_type = set(), {}
    adopted_pairs = set()
    for _, r in mapped.iterrows():
        ids = split(r.claimed_body_ids)
        if ids:
            adopted_pairs.add((r.source_type, r.target_type))
        for i in ids:
            claimed.add(i)
            by_type.setdefault(i, []).append(r.source_type)
    pooled_map, evidence_map = {}, {}
    for _, r in mapped.iterrows():
        pair = (r.source_type, r.target_type)
        for i in split(r.pool_target_body_ids):
            if i in claimed:
                continue
            bucket = pooled_map if pair in adopted_pairs else evidence_map
            bucket.setdefault(i, []).append(r.source_type)
    status = {i: "claimed" for i in claimed}
    for i in pooled_map:
        status.setdefault(i, "pooled")
    for i in evidence_map:
        status.setdefault(i, "evidence_reached")
    # Merge, do not overwrite. The dict-unpack form of this line let evidence_map replace
    # pooled_map wholesale, so a neuron mentioned by three pools -- two adopted, one not --
    # printed only the non-adopted type. male-CNS 105297 (SMP227_R) is that case: s-CPDN3B and
    # s-CPDN3D claim other neurons and mention it, s-CPDN3C claims nothing and mentions it, and
    # the row read "s-CPDN3C" alone.
    fafb = {}
    for src in (by_type, pooled_map, evidence_map):
        for i, v in src.items():
            fafb.setdefault(i, []).extend(v)
    return status, fafb, {"adopted_pairs": len(adopted_pairs), "pairs": len(mapped)}


def build(vol, cfg):
    native = pd.read_csv(be.PROJECT / cfg["native"], dtype=str, keep_default_na=False)
    mapped = pd.read_csv(be.PROJECT / cfg["mapped"], dtype=str, keep_default_na=False)
    native_cols = list(native.columns)
    if native_cols[0] != "bodyId":
        raise SystemExit(f"[16] {cfg['native']}: first column is {native_cols[0]!r}, not bodyId")
    idx = cfg["index"]()
    idx["bodyId"] = idx.bodyId.astype(str)
    # NaN and "" are the same fact here -- an unannotated neuron -- but the parquet says NaN while
    # the CSV says "". Without this the agreement check below reports 51 disagreements on Class,
    # which is exactly the count of BANC's unannotated rows, not a real conflict.
    idx = idx.fillna("").astype(str)
    own = idx.set_index("bodyId").to_dict("index")
    native_ids = set(native.bodyId)
    status, fafb, meta = tiers(cfg, mapped)
    custom, custom_src = custom_map(cfg)
    # the mapper's own ambiguity: which FAFB clock types' pools mention each neuron, adopted or not
    reached = {}
    for _, r in mapped.iterrows():
        for i in split(r.pool_target_body_ids):
            reached.setdefault(i, set()).add(r.source_type)
    ambiguous = {i: sorted(v) for i, v in reached.items() if len(v) > 1}
    universe = sorted(native_ids | set(status))

    # A native row's own annotation must agree with the volume's index: `14` read that index, so a
    # disagreement means one of the two moved and the table would carry two answers at once.
    sample = next(iter(own.values())) if own else {}
    shared = [c for c in native_cols[1:] if c in sample]
    nat = native.set_index("bodyId")
    clash = {}
    for c in shared:
        bad = sum(1 for b in nat.index if str(own.get(b, {}).get(c, "")) != str(nat[c][b]))
        if bad:
            clash[c] = bad
    if clash:
        raise SystemExit(f"[16] {vol}: native table and the {cfg['target_dataset']} index "
                         f"disagree on {clash} -- regenerate 14 before 16")

    by_id = native.set_index("bodyId").to_dict("index")
    rows = []
    for b in universe:
        n = by_id.get(b, {})
        o = own.get(b, {})
        row = {"bodyId": b}
        for c in native_cols[1:]:
            # native rows keep 14's value; a mapped-only neuron still carries its own annotation
            row[c] = n.get(c, "") if b in native_ids else str(o.get(c, ""))
        row["is_native"] = str(b in native_ids).lower()
        row["mapper_status"] = status.get(b, "not_mapped")
        row["fafb_mapped_type"] = ";".join(sorted(set(fafb.get(b, []))))
        row["custom_annotation"] = custom.get(b, "")
        rows.append(row)
    out = pd.DataFrame(rows)
    # sorted by the FAFB clock type that reached each neuron, then by the volume's own `type`, so the
    # table reads as source type -> target cluster -> neuron; a multi-type cell sorts on its joined
    # string, and the neurons no flow reached sort last rather than to the top of an alphabetical sort
    out = (out.assign(_unreached=out.fafb_mapped_type.eq(""))
              .sort_values(["_unreached", "fafb_mapped_type", "type", "instance", "bodyId"])
              .drop(columns="_unreached").reset_index(drop=True))
    missing = out[out.type.astype(str).eq("") & out.is_native.eq("false")]
    counts = out.mapper_status.value_counts().to_dict()
    counts["rows_without_own_type"] = len(missing)
    problems = []
    # a custom annotation must be one of the types the mapper actually reached this neuron with,
    # and where it exists it must be what fafb_mapped_type now carries (03 applied it) -- a value
    # that matches neither would silently rewrite the mapping
    for r in out[out.custom_annotation != ""].itertuples():
        reach = reached.get(r.bodyId, set())
        if r.custom_annotation not in fafb_clock_types():
            problems.append(f"{r.bodyId}: custom_annotation {r.custom_annotation!r} is not one of "
                            f"the {len(fafb_clock_types())} FAFB clock types of AGENTS.md §0")
        if not reach:
            # Nothing reached this neuron, so any assignment is extra-mapper by definition -- that is
            # BANC's six SMP217. Legitimate, but it must be the not_mapped tier and the mapped-type
            # cell must be empty, or the file is rewriting what the mapper said.
            if r.mapper_status != "not_mapped" or r.fafb_mapped_type:
                problems.append(f"{r.bodyId}: annotated {r.custom_annotation!r} with no FAFB type "
                                f"reaching it, yet mapper_status={r.mapper_status!r} and "
                                f"fafb_mapped_type={r.fafb_mapped_type!r}")
            continue
        if r.custom_annotation not in reach:
            problems.append(f"{r.bodyId}: custom_annotation {r.custom_annotation!r} is not one of "
                            f"the FAFB types whose pool reached it {sorted(reach)}")
        if r.mapper_status == "claimed":
            # 03 applied the assignment, so a claimed row's annotation and its mapped type are the
            # same fact and must read the same
            if r.custom_annotation != r.fafb_mapped_type:
                problems.append(f"{r.bodyId}: custom_annotation {r.custom_annotation!r} != "
                                f"fafb_mapped_type {r.fafb_mapped_type!r}")
        elif r.custom_annotation not in r.fafb_mapped_type.split(";"):
            # pooled / evidence_reached rows list every type that reached them, so the annotation
            # must be one of that set rather than equal to it
            problems.append(f"{r.bodyId} ({r.mapper_status}): custom_annotation "
                            f"{r.custom_annotation!r} is not among fafb_mapped_type "
                            f"{r.fafb_mapped_type!r}")
    # Rival pools are not rival answers. If a target volume's own cluster name always lands on one
    # FAFB type, the "ambiguity" above is two flows mentioning the same pool and the decision taking
    # each cluster once -- corroborated. A name that DOES split is the real problem, so it is
    # reported rather than refused: 5thsLNv_LNd6 legitimately splits (the name conflates two groups)
    # and SMP227 splits because the mapper disagreed with itself.
    named = out[out.fafb_mapped_type != ""]
    per_name = named.groupby("type").fafb_mapped_type.nunique()
    counts["mapper_ambiguous_neurons"] = len(ambiguous)
    counts["cluster_names_split_across_fafb_types"] = {
        n: named[named.type == n].fafb_mapped_type.value_counts().to_dict()
        for n in per_name[per_name > 1].index}
    counts["ambiguous_with_custom_annotation"] = sum(
        1 for i in ambiguous if custom.get(i))
    counts["custom_annotations_written"] = int((out.custom_annotation != "").sum())
    # the annotated rows the mapper says nothing about -- reported so the table cannot be read as
    # "every annotation is a mapper result"
    counts["custom_annotations_without_mapper_evidence"] = int(sum(
        1 for b in out.loc[out.custom_annotation != "", "bodyId"] if not reached.get(b)))
    if len(missing):
        problems.append(f"{len(missing)} mapped rows carry no {vol} type/instance "
                        f"({list(missing.bodyId)[:4]}) -- the volume's index does not name them")
    for tier, want in cfg["expect"].items():
        got = counts.get(tier, 0) if tier != "pool_union" else int(out.mapper_status.ne(
            "not_mapped").sum())
        if got != want:
            problems.append(f"{tier}: got {got}, published basis says {want}")
    if cfg["cross_check"]:
        nine = set(out.loc[out.mapper_status.isin(["pooled", "evidence_reached"]), "bodyId"])
        pub = set(pd.read_csv(be.PROJECT / cfg["cross_check"], dtype=str,
                              keep_default_na=False).bodyId.unique())
        if nine != pub:
            problems.append(f"the 2+7 non-claimed neurons != 10's published A-B nine "
                            f"{sorted(nine ^ pub)[:4]}")
    # The strongest check available: `08` published (A u C) - B = 15 for this volume, the native
    # clock neurons the mapping does not claim. Here that same population is every native row the
    # mapper did not claim, so the two must agree neuron for neuron -- not just in count.
    page3 = sorted(be.RECORDS.glob("*_type_mapper-banc-clock-sets-*/"
                                  "banc_clock_set_membership.csv")) if cfg["page3_check"] else []
    if page3:
        mm = pd.read_csv(page3[-1], dtype=str, keep_default_na=False)
        t = lambda c: mm[c].str.upper() == "TRUE"
        ac_not_b = set(mm.loc[(t("in_A_native_circadian") | t("in_C_banc_subclass_DN3"))
                              & ~t("in_B_mapped_from_FAFB_clock"), "bodyId"])
        here = set(out.loc[out.is_native.eq("true") & out.mapper_status.ne("claimed"), "bodyId"])
        if ac_not_b != here:
            problems.append(f"native-but-not-claimed is {len(here)} neurons here vs `08`'s "
                            f"{len(ac_not_b)} for (A u C) - B; differs on "
                            f"{sorted(ac_not_b ^ here)[:4]}")
        else:
            counts["page3_ac_not_b_agreement"] = len(here)
    if problems:
        raise SystemExit(f"[16] {vol}: mapper tiers do not reproduce the published bases -- "
                         + "; ".join(problems))
    meta.update({"custom_annotation_sources": custom_src,
                 "ambiguous_neurons": sorted(ambiguous),
                 "ambiguous_unannotated": sorted(i for i in ambiguous if not custom.get(i))})
    return out, native_cols, counts, meta


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    args = ap.parse_args()

    out_dir = be.PROJECT / "data" / "clock_native_and_mapper"
    out_dir.mkdir(parents=True, exist_ok=True)
    census = {}
    for vol, cfg in VOLUMES.items():
        df, native_cols, counts, meta = build(vol, cfg)
        path = out_dir / f"{vol}_native_and_mapper.csv"
        df.to_csv(path, index=False)
        both = int((df.is_native.eq("true") & df.mapper_status.ne("not_mapped")).sum())
        census[vol] = {"file": path.name, "rows": len(df), "target_dataset": cfg["target_dataset"],
                       "native_columns": native_cols, "mapper_status": counts,
                       "native_only": int((df.is_native.eq("true")
                                           & df.mapper_status.eq("not_mapped")).sum()),
                       "mapped_only": int((df.is_native.eq("false")).sum()),
                       "both": both, "union_of_native_and_mapped": len(df), **meta}
        print(f"[16] {vol}: {len(df)} rows = native {int(df.is_native.eq('true').sum())} "
              f"+ mapped-only {census[vol]['mapped_only']}; both {both}")
        print(f"     mapper_status {json.dumps(counts)} | tiers verified against the "
              f"published bases")
        amb = meta["ambiguous_neurons"]
        print(f"     mapper ambiguity: {len(amb)} neurons reached by >1 FAFB clock type, "
              f"{counts['ambiguous_with_custom_annotation']} annotated in "
              f"{len(set(sum(meta['custom_annotation_sources'].values(), [])))} source file(s)"
              + (f"; unannotated: {meta['ambiguous_unannotated']}"
                 if meta["ambiguous_unannotated"] else "")
              + f" | cluster names split across two FAFB types: "
              f"{json.dumps(counts['cluster_names_split_across_fafb_types']) or '{}'}")

    record = be.new_record("native-and-mapper-clock-tables")
    man = {"stamp": args.stamp, "source_dataset": "flywire_FAFB_v783", "mode": "exact",
           "tier_definitions": {"claimed": "in 03's claim set (adopted flows)",
                                "pooled": "in an adopted pair's pool, not claimed",
                                "evidence_reached": "only in pools of pairs never adopted",
                                "not_mapped": "native annotation only; no mapper pool reached it"},
           "verified_against": {v: c["cross_check"] for v, c in VOLUMES.items() if c["cross_check"]},
           "census": census}
    (record / "run_manifest.json").write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[16] record -> {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
