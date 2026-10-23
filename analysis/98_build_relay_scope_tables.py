#!/usr/bin/env python
"""98 — assemble the clock-relay common max Lt/Lt+1 scope tables.

Question
    The relay-inclusive discovery runs provide Lt_i per volume. What common
    max-of-local Lt and Lt+1 bound should the per-pair top-1000 production
    use?

Inputs
    data/processed/clock_network/clock_net_r7r8_relay_lt1_v1/
      discover/<ds>/scope_table.csv

Outputs
    data/processed/clock_network/clock_net_r7r8_relay_lt1_v1/
      external/scope_max_<ds>.csv
    records/<date>_type_mapper-r7r8-relay-scope-tables/

Rule
    Lt_i is the validated shortest type path in that volume with clock
    relays allowed; Lt = max_i Lt_i; the production bound is Lt + 1.
    No hard cap. `--type-revisit-policy simple` is the universe.
"""
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()

ROOT = (cs.PROCESSED_RUNS / "clock_net_r7r8_relay_lt1_v1")
LABELS = ["FAFB", "MCNS", "BANC"]
SAFES = {
    "FAFB": "flywire_FAFB_v783",
    "MCNS": "male-cns_v1_0",
    "BANC": "banc_v888",
}
PAD = 1
ASKED = 3
THRESHOLD = 0.01
OUT = ROOT / "external"


def log(*a):
    print(*a, flush=True)


def main():
    log(f"[98] relay scope tables — {datetime.now():%Y-%m-%d %H:%M:%S}")
    tables, hashes = {}, {}
    for lab in LABELS:
        p = ROOT / "discover" / SAFES[lab] / "scope_table.csv"
        d = pd.read_csv(p)
        if len(d) != 42 or d.duplicated(["source_type", "target_type"]).any():
            cs.fail(f"{lab}: expected 42 unique pairs, got {len(d)}")
        tables[lab] = d.set_index(["source_type", "target_type"])
        vals = set(d.type_map_sha.dropna().astype(str))
        if len(vals) != 1:
            cs.fail(f"{lab}: type_map_sha is not unique: {vals}")
        hashes[lab] = vals.pop()
    keys = sorted(tables["FAFB"].index)
    rows = []
    for key in keys:
        lts = {lab: (None if pd.isna(tables[lab].loc[key].Lt_i)
                     else int(tables[lab].loc[key].Lt_i))
               for lab in LABELS}
        present = [v for v in lts.values() if v is not None]
        if not present:
            lt = None
            bound = None
            status = "no_path"
        else:
            lt = max(present)
            bound = lt + PAD
            bad = [lab for lab in LABELS
                   if str(tables[lab].loc[key].status).lower()
                   not in ("exhausted", "capped")]
            status = "validation_cap" if bad else "exhausted"
        rows.append({
            "source_type": key[0], "target_type": key[1],
            "Lt_FAFB": lts["FAFB"], "Lt_MCNS": lts["MCNS"],
            "Lt_BANC": lts["BANC"], "Lt": lt, "max_hops": bound,
            "Lt_i": lts["FAFB"],
            "Lt_dataset": SAFES["FAFB"],
            "status": status,
            "asked": ASKED, "threshold": THRESHOLD,
            "scope_pad": PAD, "scope_hard_cap": 0,
            "scope_mode": "per_pair_shortest_plus_2",
            "scope_lt": "max_local_validated",
            "revisit_policy": "simple",
            "clock_relay_mode": "all",
        })
    frame = pd.DataFrame(rows)
    if len(frame) != 42:
        cs.fail(f"expected 42 pairs, got {len(frame)}")
    if not (frame.loc[frame.Lt.notna(), "max_hops"]
            == frame.loc[frame.Lt.notna(), "Lt"] + PAD).all():
        cs.fail("a bound is not Lt + 1")
    OUT.mkdir(parents=True, exist_ok=True)
    outputs = {}
    for lab in LABELS:
        d = frame.copy()
        d["Lt_i"] = d[f"Lt_{lab}"]
        d["Lt_dataset"] = SAFES[lab]
        d["type_map_sha"] = hashes[lab]
        p = OUT / f"scope_max_{SAFES[lab]}.csv"
        d.to_csv(p, index=False)
        outputs[lab] = p
    log(f"[98] {len(frame)} pairs; Lt "
        f"{frame.Lt.value_counts().sort_index().to_dict()}; bounds "
        f"{frame.max_hops.value_counts().sort_index().to_dict()}; "
        f"status {frame.status.value_counts().to_dict()}")
    rec = cs.write_record(
        f"{be.PRODUCER}-r7r8-relay-scope-tables",
        {
            "script": "analysis/98_build_relay_scope_tables.py",
            "operation": "assemble relay-inclusive common max Lt/Lt+1 scope",
            "drocat_head": be.provenance()["drocat_sha"],
            "inputs": str((ROOT / "discover").relative_to(be.PROJECT)),
            "outputs": {lab: str(p.relative_to(be.PROJECT))
                        for lab, p in outputs.items()},
            "counts": {
                "pairs": len(frame),
                "Lt": frame.Lt.value_counts().sort_index().to_dict(),
                "bounds": frame.max_hops.value_counts()
                .sort_index().to_dict(),
                "status": frame.status.value_counts().to_dict(),
                "type_map_sha": hashes,
            },
            "rule": {
                "clock_relay_mode": "all", "revisit_policy": "simple",
                "scope_pad": PAD, "hard_cap": 0,
                "asked": ASKED, "threshold": THRESHOLD,
            },
        },
        record_md_lines=[
            f"# 98 — relay-inclusive scope tables  "
            f"({datetime.now():%Y-%m-%d})",
            "",
            "**Question.** What common max Lt/Lt+1 scope should the"
            " clock-relay top-1000 production use?",
            "",
            "**Inputs.** The three `clock_net_r7r8_relay_lt1_v1/discover/"
            "<ds>/scope_table.csv` runs (`--allow-clock-relays`, type-"
            "simple, discovery cap 7, the exact 1 % gate).",
            "",
            f"**Result.** {len(frame)} pairs; common Lt "
            f"{frame.Lt.value_counts().sort_index().to_dict()}; bounds "
            f"{frame.max_hops.value_counts().sort_index().to_dict()}; "
            f"statuses {frame.status.value_counts().to_dict()}.",
            "",
            "**Rule.** `Lt = max(Lt_FAFB, Lt_MCNS, Lt_BANC)`, including"
            " intra-clock hops; production bound **Lt + 1**, no hard cap;"
            " per-volume `Lt_i` retained. Revisit policy `simple`.",
        ])
    log(f"[98] record: {rec}")
    log("[98] DONE")


if __name__ == "__main__":
    main()
