#!/usr/bin/env python
"""03: the 21 profile groups — FAFB types and their claimed targets per volume.

Question
    Which bodyIds go into each of the 21 rows of the profile plate, and are the
    per-type target groups disjoint? "Grouped by the 21 source types" only
    reproduces the 198 / 204 claim sets if no target neuron is claimed for two
    source types, so this script reports per-group sizes, their sum, and their
    union.

Inputs
    ``_compute_type_mapping(['circadian_clock'], [FAFB, BANC, MCNS], 'exact')``,
    claimed by the panel's rule (``flow_is_claimed`` + ``mapping_pool_key`` →
    ``pools[...]["target_body_ids"]``, ``type_mapping_panel.py:404-428``); the
    FAFB side is the §0 population read from ``neuron_index.parquet``.

Outputs
    ``data/processed/clock_profile_groups.json`` — one entry per source type:
    ``fafb_bodyIds`` (all members), and per direction the claimed target bodyIds
    plus their display names; ``provenance.json`` beside it in the record.

Versions
    flywire_FAFB_v783 / banc_v888 / male-cns:v1.0; mode ``exact``; §0 axiom.
"""

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

SRC = "flywire_FAFB_v783"
DIRECTIONS = {"FAFB-to-MCNS": "male-cns:v1.0", "FAFB-to-BANC": "banc_v888"}
QUERY = "circadian_clock"
MODE = "exact"


def fafb_groups():
    index = pd.read_parquet(be.NEURON_INDEXES / "flywire_FAFB_v783" / "neuron_index.parquet")
    clock = index[index["cell_type"] == QUERY]
    return ({str(t): [str(b) for b in grp["bodyId"].tolist()]
             for t, grp in clock.groupby("type")},
            len(clock))


def main() -> int:
    be.use_drocat()
    from comparison.mapping_visualization import flow_is_claimed, mapping_pool_key
    from ui.components.type_mapping_panel import _compute_type_mapping

    groups, fafb_total = fafb_groups()
    outcome = _compute_type_mapping([QUERY], [SRC, *DIRECTIONS.values()], MODE)
    pools = outcome["pools"]

    claimed = {folder: {} for folder in DIRECTIONS}
    for folder, tgt in DIRECTIONS.items():
        for flow in outcome["pair_flows"].get((SRC, tgt)) or []:
            if not flow_is_claimed(flow):
                continue
            src_type = flow.get("source_type")
            pool = pools.get(mapping_pool_key(SRC, tgt, src_type,
                                              flow.get("foreign_type"))) or {}
            bucket = claimed[folder].setdefault(str(src_type), set())
            bucket.update(str(b) for b in (pool.get("target_body_ids") or []))

    manifest = {"query": QUERY, "mode": MODE, "source_dataset": SRC,
                "fafb_population_expected": 242, "fafb_population_measured": fafb_total,
                "directions": {}, "groups": {}}

    for folder, tgt in DIRECTIONS.items():
        sizes = {t: len(claimed[folder].get(t, set())) for t in groups}
        union = set().union(*claimed[folder].values()) if claimed[folder] else set()
        manifest["directions"][folder] = {
            "target_dataset": tgt,
            "per_group_sum": sum(sizes.values()),
            "claim_set_union": len(union),
            "groups_disjoint": sum(sizes.values()) == len(union),
            "empty_groups": sorted(t for t, n in sizes.items() if n == 0),
        }

    for src_type, fafb_ids in sorted(groups.items()):
        manifest["groups"][src_type] = {
            "fafb_bodyIds": sorted(fafb_ids, key=int),
            "fafb_neurons": len(fafb_ids),
            **{folder: sorted(claimed[folder].get(src_type, set()), key=int)
               for folder in DIRECTIONS},
        }

    out = be.PROCESSED / "clock_profile_groups.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    record = be.new_record("clock-profile-groups")
    be.write_provenance(record)
    (record / "groups_summary.json").write_text(
        json.dumps({k: v for k, v in manifest.items() if k != "groups"}, indent=2) + "\n",
        encoding="utf-8")

    print(f"FAFB population: {fafb_total} neurons / {len(groups)} types")
    for folder, info in manifest["directions"].items():
        print(f"{folder}: sum(per-group)={info['per_group_sum']} "
              f"union={info['claim_set_union']} disjoint={info['groups_disjoint']} "
              f"empty={info['empty_groups']}")
    widths = {t: (g["fafb_neurons"], len(g["FAFB-to-MCNS"]), len(g["FAFB-to-BANC"]))
              for t, g in manifest["groups"].items()}
    print("type: (FAFB, MCNS, BANC)")
    for t, w in sorted(widths.items(), key=lambda kv: -max(kv[1])):
        print(f"  {t:16s} {w}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
