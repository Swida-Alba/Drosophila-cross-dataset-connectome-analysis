#!/usr/bin/env python
"""15: the FAFB `circadian_clock` type-mapping results, one table per target volume.

Question
    What did the type mapper decide for §0's clock population, pair by pair, in each target
    volume -- stated on the **claim basis** (adopted flows only), which is the only basis AGENTS.md
    §9 allows an assertion that the mapping *maps* something?

    The committed exports answer a different question: their `*_body_ids` columns are pool
    columns, disclosure-inclusive, and union to 207 (BANC) / 219 (MCNS) rather than 198 / 204.
    So this table keeps the pair rows from the export and the claimed neurons from `03`'s
    manifest, and prints both bases per row so a reader cannot take one for the other.

    It carries a third column on purpose. `03` settles the neurons the mapper claimed for two FAFB
    clock types at once by moving each to one of them (`user_data/mcns_double_claimed_assignments.csv`,
    seven neurons), which makes the per-type groups a partition -- and leaves `claimed_body_ids`
    unable to show that the mapper ever hesitated. `valid_target_body_ids` is `01`'s all-valid union,
    so a double claim names the neuron in BOTH rows, and the gate below requires male-CNS's set of
    such neurons to equal `03`'s override roster exactly. A reader can therefore tell the mapper's
    answer from the curator's resolution of it, which is the distinction §9 exists to keep.

Inputs
    ``data/type_mapping/FAFB-to-{BANC,MCNS}/type_mapper_results/mapping_*.csv`` -- `01`'s
    immutable exports (pair metadata: bridge, relationship, status, pool counts);
    ``data/processed/type_mapper-clock_profile_groups.json`` -- `03`'s claim sets per source type,
    built with DROCAT's ``flow_is_claimed`` (and carrying `03`'s curated male-CNS override);
    the target volume's own index, to say which target type each claimed neuron is.

    Nothing here re-queries the mapper: a re-run of ``_compute_type_mapping`` would let a
    published table move under a cold cache rebuild. The claim decision is inherited from `03`.

Outputs
    ``data/clock_mapped/fafb_clock_to_banc_v888.csv``   one row per FAFB type -> BANC type pair
    ``data/clock_mapped/fafb_clock_to_mcns_v1_0.csv``   one row per FAFB type -> male-CNS type pair
    ``records/<date>_mapped-clock-type-tables/{record.md, run_manifest.json, provenance.json}``

Versions
    source ``flywire_FAFB_v783``; targets ``banc_v888`` and ``male-cns:v1.0`` (the two versions
    this repo pins -- see the dataset-version note in user_data/README.md); mode ``exact``.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

GROUPS = "type_mapper-clock_profile_groups.json"
DIRECTIONS = {
    "FAFB-to-BANC": {
        "csv": "data/type_mapping/FAFB-to-BANC/type_mapper_results/"
               "mapping_flywire_FAFB_v783_banc_v888_curated_20261003_192339.csv",
        "out": "fafb_clock_to_banc_v888.csv",
        "target_dataset": "banc_v888",
        "type_of": lambda: (lambda d: dict(zip(d.bodyId.astype(str), d.type.astype(str))))(
            pd.read_parquet(be.DATASETS / "banc_v888"
                            / "banc_v888_allneurons_neuron_df.parquet")),
    },
    "FAFB-to-MCNS": {
        "csv": "data/type_mapping/FAFB-to-MCNS/type_mapper_results/"
               "mapping_flywire_FAFB_v783_male-cns_v1.0_curated_20261003_192339.csv",
        "out": "fafb_clock_to_mcns_v1_0.csv",
        "target_dataset": "male-cns:v1.0",
        "type_of": lambda: (lambda d: dict(zip(d.bodyId.astype(str), d.type.astype(str))))(
            pd.read_parquet(be.NEURON_INDEXES / "male-cns_v1_0" / "neuron_index.parquet")),
    },
}
# These pins are the point. The published claim bases (B 198 / MCNS 204) are the CURATED
# generation, re-baselined on 2026-10-02 to one run and one DROCAT head, and re-baselined again
# on 2026-10-03 onto the current head (`20261003_192339`) at the user's request -- the two
# generations are **byte-identical** for both targets, so re-pinning moved no count and no pair.
# (Measured: same SHA-256, 42/43 rows, identical pair sets, 0 columns differing cell-for-cell,
# `target_body_ids` union 207/219 on both.) The 09-28 generation is in archive/, mirrored by
# path, and is what every pre-2026-10-02 number rests on. `01` writes its route scope into every
# filename, so a full-map export can never be mistaken for a newer generation of this one. If a
# pin ever carries `_full_`, the claim tables have moved mode -- refused here rather than
# discovered in a figure.
for _d, _spec in DIRECTIONS.items():
    if "_full_" in _spec["csv"]:
        raise SystemExit(f"[15] {_d}: the pinned export {_spec['csv'].split('/')[-1]} is a "
                         f"full-map run; the published basis is curated")
KEEP = ["source_type", "target_type", "matched_column", "relationship", "pair_derivation",
        "mapping_origin", "selected_bridge", "source_neurons", "target_neurons",
        "claimed_neurons", "claimed_body_ids", "pool_target_neurons", "pool_target_body_ids",
        # `01`'s all-valid union: the target neurons this pair maps under ANY supported bridge, not
        # only the selected one. This is the column that shows a double claim -- `s-CPDN3C -> SMP227`
        # and `s-CPDN3D -> SMP227` both name 42274/94735/124307 here, while `claimed_body_ids` gives
        # all three to D alone because `03`'s curated override settled the conflict. Two bases, two
        # columns, so a reader never takes the resolution for the mapper's answer (§9).
        "valid_target_neurons", "valid_target_body_ids"]


def ids(cell):
    return [s.strip() for s in str(cell).strip("{}").split(",") if s.strip()]


def build(direction, cfg, groups):
    m = pd.read_csv(be.PROJECT / cfg["csv"], dtype=str, keep_default_na=False)
    type_of = cfg["type_of"]()
    claimed_by_src = {t: [str(b) for b in (g.get(direction) or [])]
                      for t, g in groups["groups"].items()}
    rows = []
    for _, x in m.iterrows():
        pool = ids(x.target_body_ids)
        # `01`'s all-valid union: the target neurons this pair maps under ANY supported bridge, not
        # only the selected one. It is the column that shows a double claim -- `s-CPDN3C -> SMP227`
        # and `s-CPDN3D -> SMP227` both name 42274/94735/124307 here, while `claimed_body_ids` below
        # gives all three to D alone because `03`'s curated override settled the conflict. Kept as
        # its own column so the two bases are never read as one (AGENTS.md  9).
        valid = ids(x.all_valid_target_body_ids)
        src_claimed = set(claimed_by_src.get(x.source_type, []))
        # a claimed neuron belongs to this pair when the pair's own pool carries it AND the
        # target volume types it as this row's target_type
        claimed = [i for i in pool if i in src_claimed and type_of.get(i) == x.target_type]
        rows.append({"source_type": x.source_type, "target_type": x.target_type,
                     "matched_column": x.matched_column, "relationship": x.relationship,
                     # The export calls this `mapping_status`. It is renamed here because it is
                     # NOT the adoption verdict: `flow_is_claimed` asks only whether the target is
                     # in the decision's `mapping_target_types` (mapping_visualization.py:73), and
                     # 139 of BANC's 198 claimed neurons sit on rows labelled
                     # `valid_split_evidence`. Adoption is what `claimed_neurons` carries.
                     "pair_derivation": x.mapping_status,
                     "mapping_origin": x.mapping_origin,
                     "selected_bridge": x.selected_bridge,
                     "source_neurons": int(x.source_neurons or 0),
                     "target_neurons": int(x.target_neurons or 0),
                     "claimed_neurons": len(claimed),
                     "claimed_body_ids": ";".join(sorted(claimed)),
                     "pool_target_neurons": len(pool),
                     "pool_target_body_ids": ";".join(pool),
                     "valid_target_neurons": len(valid),
                     "valid_target_body_ids": ";".join(sorted(valid))})
    out = pd.DataFrame(rows)[KEEP].sort_values(["source_type", "target_type"])

    all_claimed = {i for r in rows for i in r["claimed_body_ids"].split(";") if i}
    expected = {str(b) for g in groups["groups"].values() for b in (g.get(direction) or [])}
    orphans = sorted(expected - all_claimed)
    if orphans:
        raise SystemExit(f"[15] {direction}: {len(orphans)} claimed neurons are attributed by 03 "
                         f"to no pair row here (first: {orphans[:5]}) -- the export and the claim "
                         f"manifest no longer describe the same mapping")
    pool_union = {i for r in rows for i in r["pool_target_body_ids"].split(";") if i}
    valid_union = {i for r in rows for i in r["valid_target_body_ids"].split(";") if i}
    by_valid, by_pool = {}, {}
    for r in rows:
        for i in r["valid_target_body_ids"].split(";"):
            if i:
                by_valid.setdefault(i, []).append(r["source_type"])
        for i in r["pool_target_body_ids"].split(";"):
            if i:
                by_pool.setdefault(i, []).append(r["source_type"])
    double_valid = {i: sorted(v) for i, v in by_valid.items() if len(v) > 1}
    outside = {i: sorted(set(v) - set(by_pool.get(i, [])))
               for i, v in by_valid.items() if set(v) - set(by_pool.get(i, []))}
    # `03`'s curated override is the record of which neurons the mapper could not decide between.
    # It moves a neuron out of every group and back into one, so the double claim survives only in
    # that record -- if this table's all-valid union stops naming exactly those neurons, the two
    # scripts are reading different mappings and the claim basis has moved under both.
    override = {str(m["bodyId"]) for m in (groups.get("assignment_override") or {}).get("moved", [])}
    matches_override = (sorted(double_valid) == sorted(override)) if direction == "FAFB-to-MCNS" \
        else None
    if direction == "FAFB-to-MCNS" and not matches_override:
        raise SystemExit(
            f"[15] the all-valid double claims are {sorted(double_valid)}, but 03's curated "
            f"override settled {sorted(override)} -- the table and the claim manifest no longer "
            "describe the same mapping (first difference: "
            f"{sorted(set(double_valid) ^ override)[:5]})")
    return out, {"pairs": len(out), "claimed_neurons": len(all_claimed),
                 "claim_basis_matches_03": all_claimed == expected,
                 "pool_union_neurons": len(pool_union),
                 "valid_union_neurons": len(valid_union),
                 "all_valid_outside_selected_pool": len(outside),
                 "double_claimed_neurons": len(double_valid),
                 "double_claimed_detail": double_valid,
                 "double_claims_match_03_override": matches_override,
                 "claimed_by_two_source_types": len(
                     [i for i in all_claimed
                      if sum(i in (set(claimed_by_src.get(s, [])))
                             for s in {r["source_type"] for r in rows}) > 1]),
                 "pair_derivation_counts": out.pair_derivation.value_counts().to_dict(),
                 "claimed_on_non_mapped_rows": int(out.loc[out.pair_derivation != "mapped",
                                                           "claimed_neurons"].sum())}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    args = ap.parse_args()

    groups = json.loads((be.PROCESSED / GROUPS).read_text(encoding="utf-8"))
    if groups["query"] != "circadian_clock" or groups["mode"] != "exact":
        raise SystemExit(f"[15] {GROUPS} is query={groups['query']!r} mode={groups['mode']!r}; "
                         f"this table is §0's exact-match clock query only")
    out_dir = be.PROJECT / "data" / "clock_mapped"
    out_dir.mkdir(parents=True, exist_ok=True)
    census = {}
    for direction, cfg in DIRECTIONS.items():
        df, cen = build(direction, cfg, groups)
        df.to_csv(out_dir / cfg["out"], index=False)
        cen["file"] = cfg["out"]
        cen["target_dataset"] = cfg["target_dataset"]
        cen["export"] = cfg["csv"]
        census[direction] = cen
        print(f"[15] {direction:12s} {cen['pairs']:3d} pairs, "
              f"claim set {cen['claimed_neurons']} neurons "
              f"(== 03: {cen['claim_basis_matches_03']}), pool union "
              f"{cen['pool_union_neurons']} -> {cfg['out']}")
        print(f"     pair derivation {json.dumps(cen['pair_derivation_counts'])}; "
              f"{cen['claimed_on_non_mapped_rows']} claimed neurons sit on rows not labelled "
              f"`mapped` (that label is not the adoption verdict)")
        print(f"     all-valid union {cen['valid_union_neurons']} neurons, "
              f"{cen['double_claimed_neurons']} of them named by two FAFB source types "
              f"({json.dumps({k: v for k, v in cen['double_claimed_detail'].items()})})"
              + (f" | equals 03's override roster: {cen['double_claims_match_03_override']}"
                 if cen['double_claims_match_03_override'] is not None else ""))

    record = be.new_record("mapped-clock-type-tables")
    man = {"stamp": args.stamp, "source_dataset": "flywire_FAFB_v783", "query": "circadian_clock",
           "mode": "exact", "claim_source": GROUPS, "census": census,
           "files": {d: str((out_dir / c["file"]).relative_to(be.PROJECT))
                     for d, c in census.items()}}
    (record / "run_manifest.json").write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[15] record -> {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
