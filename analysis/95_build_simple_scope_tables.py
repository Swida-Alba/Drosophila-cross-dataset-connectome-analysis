#!/usr/bin/env python
"""95 — assemble the type-simple per-pair scope tables.

Question
    The simple-policy discovery runs write one `scope_table.csv` per volume.
    Which common max-of-local Lt and per-pair bound should the production
    runs consume?

Inputs
    data/processed/clock_network/clock_net_r7r8_grouped_scope_v1/
      scoped_simple_v1/discover/<ds>/scope_table.csv

Outputs
    scoped_simple_v1/external/scope_max_<ds>.csv
      (common max-of-local reference: Lt = max_i Lt_i)
    scoped_simple_v1/external_local/scope_local_<ds>.csv
      (per-volume production: Lt = that volume's Lt_i)
    records/<date>_type_mapper-r7r8-simple-scope-tables/

Rule
    Lt_i is the validated shortest length in that volume. The common
    reference uses Lt = max_i Lt_i; the per-volume production table uses
    that volume's own Lt_i so one deep volume cannot inflate another
    volume's enumeration. Both bound at min(Lt + 2, 8). A discovery row
    that is not exhausted is carried as validation_cap; a pair with no
    volume reaching a path has no bound and status no_path.
    `--type-revisit-policy simple` is the universe: no type-revisit paths.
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

ROOT = (cs.PROCESSED_RUNS / "clock_net_r7r8_grouped_scope_v1"
        / "scoped_simple_v1")
LABELS = ["FAFB", "MCNS", "BANC"]
SAFES = {
    "FAFB": "flywire_FAFB_v783",
    "MCNS": "male-cns_v1_0",
    "BANC": "banc_v888",
}
PAD = 2
HARD_CAP = 8
ASKED = 3
THRESHOLD = 0.01
OUT = ROOT / "external"
LOCAL_OUT = ROOT / "external_local"


def log(*a):
    print(*a, flush=True)


def main():
    log(f"[95] simple scope tables — {datetime.now():%Y-%m-%d %H:%M:%S}")
    tables = {}
    for lab in LABELS:
        p = ROOT / "discover" / SAFES[lab] / "scope_table.csv"
        if not p.is_file():
            cs.fail(f"discovery scope table missing: {p}")
        d = pd.read_csv(p)
        if len(d) != 42 or d.duplicated(["source_type", "target_type"]).any():
            cs.fail(f"{lab}: expected 42 unique pairs, got {len(d)}")
        tables[lab] = d.set_index(["source_type", "target_type"])
    keys = sorted(tables["FAFB"].index)
    for lab in LABELS[1:]:
        if sorted(tables[lab].index) != keys:
            cs.fail(f"{lab}: discovery pairs differ from FAFB")
    hashes = {}
    for lab in LABELS:
        vals = set(tables[lab].type_map_sha.dropna().astype(str))
        if len(vals) != 1:
            cs.fail(f"{lab}: discovery rows disagree on type_map_sha: "
                    f"{vals}")
        hashes[lab] = vals.pop()

    rows = []
    no_path = []
    for key in keys:
        lts = {}
        statuses = []
        for lab in LABELS:
            rec = tables[lab].loc[key]
            lt = None if pd.isna(rec.Lt_i) else int(rec.Lt_i)
            lts[lab] = lt
            statuses.append(str(rec.status).strip().lower())
        present = [v for v in lts.values() if v is not None]
        if not present:
            no_path.append(f"{key[0]}->{key[1]}")
            lt = None
            bound = None
            status = "no_path"
        else:
            lt = max(present)
            bound = min(lt + PAD, HARD_CAP)
            if "validation_cap" in statuses:
                status = "validation_cap"
            else:
                status = "exhausted"
        rows.append({
            "source_type": key[0], "target_type": key[1],
            "Lt_i": lts["FAFB"] if lts["FAFB"] is not None else (
                lts["MCNS"] if lts["MCNS"] is not None else lts["BANC"]),
            "Lt": lt,
            "Lt_dataset": SAFES["FAFB"],
            "Lt_FAFB": lts["FAFB"], "Lt_MCNS": lts["MCNS"],
            "Lt_BANC": lts["BANC"],
            "max_hops": bound, "status": status,
            "asked": ASKED, "threshold": THRESHOLD,
            "scope_pad": PAD, "scope_hard_cap": HARD_CAP,
            "scope_mode": "per_pair_shortest_plus_2",
            "scope_lt": "max_local_validated",
            "revisit_policy": "simple",
        })
    frame = pd.DataFrame(rows)
    if len(frame) != 42:
        cs.fail(f"assembled {len(frame)} pairs, expected 42")
    if frame.Lt.notna().any():
        has_lt = frame.Lt.notna()
        if not (frame.loc[has_lt, "max_hops"]
                == (frame.loc[has_lt, "Lt"] + PAD).clip(upper=HARD_CAP)).all():
            cs.fail("a bound is not min(Lt + 2, 8)")
    OUT.mkdir(parents=True, exist_ok=True)
    LOCAL_OUT.mkdir(parents=True, exist_ok=True)
    outputs = {"common": {}, "local": {}}
    for lab in LABELS:
        key_status = {
            (str(r.source_type), str(r.target_type)): str(r.status).lower()
            for r in tables[lab].reset_index().itertuples()}
        d = frame.copy()
        d["Lt_i"] = d[f"Lt_{lab}"]
        d["Lt_dataset"] = SAFES[lab]
        d["type_map_sha"] = hashes[lab]
        out = OUT / f"scope_max_{SAFES[lab]}.csv"
        d.to_csv(out, index=False)
        outputs["common"][lab] = out

        local = frame.copy()
        local["Lt_i"] = local[f"Lt_{lab}"]
        local["Lt"] = local[f"Lt_{lab}"]
        local["max_hops"] = (local["Lt"] + PAD).clip(upper=HARD_CAP)
        local["Lt_dataset"] = SAFES[lab]
        local["type_map_sha"] = hashes[lab]
        local["status"] = [
            ("no_path" if pd.isna(lt) else
             "validation_cap"
             if key_status.get((src, tgt)) == "validation_cap"
             else "exhausted")
            for src, tgt, lt in zip(local.source_type, local.target_type,
                                    local.Lt)]
        local = local.drop(columns=["Lt_FAFB", "Lt_MCNS", "Lt_BANC"])
        lout = LOCAL_OUT / f"scope_local_{SAFES[lab]}.csv"
        local.to_csv(lout, index=False)
        outputs["local"][lab] = lout
    log(f"[95] common {len(frame)} pairs; Lt "
        f"{frame.Lt.value_counts().sort_index().to_dict()}; bounds "
        f"{frame.max_hops.value_counts().sort_index().to_dict()}; "
        f"status {frame.status.value_counts().to_dict()}; "
        f"no_path {no_path}")
    for lab in LABELS:
        l = pd.read_csv(outputs["local"][lab])
        log(f"[95] {lab} local Lt "
            f"{l.Lt.value_counts(dropna=False).sort_index().to_dict()}; "
            f"bounds {l.max_hops.value_counts(dropna=False).sort_index().to_dict()}; "
            f"status {l.status.value_counts().to_dict()}")
    rec = cs.write_record(
        f"{be.PRODUCER}-r7r8-simple-scope-tables",
        {
            "script": "analysis/95_build_simple_scope_tables.py",
            "operation": "assemble simple-policy per-pair scope tables",
            "drocat_head": be.provenance()["drocat_sha"],
            "inputs": str((ROOT / "discover").relative_to(be.PROJECT)),
            "outputs": {
                kind: {lab: str(p.relative_to(be.PROJECT))
                       for lab, p in group.items()}
                for kind, group in outputs.items()},
            "counts": {
                "pairs": len(frame),
                "common_max_Lt": int(frame.Lt.max()),
                "common_bounds": frame.max_hops.value_counts()
                .sort_index().to_dict(),
                "common_statuses": frame.status.value_counts().to_dict(),
                "no_path": no_path,
                "type_map_sha": hashes,
            },
            "rule": {
                "revisit_policy": "simple",
                "scope_pad": PAD, "scope_hard_cap": HARD_CAP,
                "asked": ASKED, "threshold": THRESHOLD,
            },
        },
        record_md_lines=[
            f"# 95 — type-simple per-pair scope tables  "
            f"({datetime.now():%Y-%m-%d})",
            "",
            "**Question.** Build the common max-of-local Lt reference and"
            " each volume's local production bound for the type-simple"
            " scoped runs.",
            "",
            "**Inputs.** The three `scoped_simple_v1/discover/<ds>/"
            "scope_table.csv` runs (`--type-revisit-policy simple`,"
            " discovery cap 7, hard cap 8).",
            "",
            f"**Result.** {len(frame)} pairs. Common reference: Lt "
            f"{frame.Lt.value_counts().sort_index().to_dict()}; bounds "
            f"{frame.max_hops.value_counts().sort_index().to_dict()}; "
            f"statuses {frame.status.value_counts().to_dict()}; "
            f"no_path {no_path}. Per-volume type maps {hashes}.",
            "",
            "**Rule.** The common reference uses"
            " `Lt = max(Lt_FAFB, Lt_MCNS, Lt_BANC)`;"
            " `max_hops = min(Lt + 2, 8)`. The production tables use each"
            " volume's own `Lt_i` and `min(Lt_i + 2, 8)` so a deep pair in"
            " one volume cannot inflate another volume's enumeration."
            " A non-exhausted discovery row is"
            " carried as `validation_cap`; a pair with no volume reaching"
            " a path has no bound.",
            "",
            "**Caveat.** The revisit policy is `simple`: no type-revisit"
            " path is in this universe, unlike the earlier bounded-revisit"
            " scope tables.",
        ])
    log(f"[95] record: {rec}")
    log("[95] DONE")


if __name__ == "__main__":
    main()
