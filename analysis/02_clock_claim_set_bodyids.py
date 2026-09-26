#!/usr/bin/env python
"""02: the claim set, not the pool union — bodyId-level for the clock query.

Question
    How many bodyIds does the type mapper actually CLAIM for the §0 clock
    population in each target volume, as opposed to how many its pool columns
    mention? The pair table is disclosure-inclusive: a same-name rival the
    decision declined, or a valid-split fan-out it did not adopt, carries a pool
    too, and unioning those over-counts the mapping. DROCAT's panel names this
    exact defect (``ui/components/type_mapping_panel.py:404-408``: "205 vs 198 on
    circadian_clock → BANC").

Inputs
    ``_compute_type_mapping(['circadian_clock'], [FAFB, BANC, MCNS], 'exact')``
    — same call as 01 — then ``flow_is_claimed`` (adopted target ∈
    ``mapping_target_types``, ``src/comparison/mapping_visualization.py:73``) and
    the panel's own pool-key lookup over ``pools[...]['target_body_ids']``.

Outputs
    ``records/<date>_clock-claim-set-vs-pool-union/claim_set.json`` plus
    ``provenance.json``. Nothing is written into ``data/``: this is a recount of
    01's flows, not a new export.

Versions
    flywire_FAFB_v783 → banc_v888, male-cns:v1.0; mode ``exact``; source set =
    AGENTS.md §0 (242 neurons / 21 types).
"""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

SRC = "flywire_FAFB_v783"
TARGETS = {"FAFB-to-BANC": "banc_v888", "FAFB-to-MCNS": "male-cns:v1.0"}
QUERY = "circadian_clock"
MODE = "exact"


def main() -> int:
    be.use_drocat()
    from comparison.mapping_visualization import flow_is_claimed, mapping_pool_key
    from ui.components.type_mapping_panel import _compute_type_mapping

    started = time.time()
    outcome = _compute_type_mapping([QUERY], [SRC, *TARGETS.values()], MODE)
    pools = outcome["pools"]

    report = {"compute_seconds": round(time.time() - started, 1), "pairs": {}}
    for folder_name, tgt in TARGETS.items():
        flows = outcome["pair_flows"].get((SRC, tgt)) or []
        claimed_t, claimed_s = set(), set()
        disclosure_t = set()
        claim_rows = 0
        for flow in flows:
            key = mapping_pool_key(SRC, tgt, flow.get("source_type"),
                                   flow.get("foreign_type"))
            pool = pools.get(key) or {}
            tb = {int(b) for b in (pool.get("target_body_ids") or [])}
            sb = {int(b) for b in (pool.get("source_body_ids") or [])}
            if flow_is_claimed(flow):
                claim_rows += 1
                claimed_t |= tb
                claimed_s |= sb
            else:
                disclosure_t |= tb
        report["pairs"][folder_name] = {
            "target_dataset": tgt,
            "flows": len(flows),
            "claimed_flows": claim_rows,
            "claim_set_target_bodyIds": len(claimed_t),
            "claim_set_source_bodyIds": len(claimed_s),
            "source_neurons_out_map": 242 - len(claimed_s),
            "pool_union_target_bodyIds": len(claimed_t | disclosure_t),
            "disclosure_only_target_bodyIds": len(disclosure_t - claimed_t),
        }

    record = be.new_record("clock-claim-set-vs-pool-union")
    be.write_provenance(record)
    (record / "claim_set.json").write_text(json.dumps(report, indent=2) + "\n",
                                           encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
