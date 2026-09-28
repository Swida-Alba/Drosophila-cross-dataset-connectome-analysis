#!/usr/bin/env python
"""10 — who are the nine BANC-only clock neurons, in both mapping directions?

Question: `08` showed BANC annotates 162 neurons as `circadian_neuron` (set A) while FAFB's
`circadian_clock` claims 198 BANC neurons (set B). Nine are in A but not B (A−B). This script
names each of those nine and records what BOTH directions of the type mapper say about it,
because the two directions disagree and the disagreement is the finding:

  forward  FAFB `circadian_clock` -> BANC : is there a flow whose BANC target is this
           neuron's type, is that flow ADOPTED (`flow_is_claimed`), and is this bodyId inside
           its target pool? (in-pool-but-not-adopted = disclosure, per §9)
  reverse  BANC -> FAFB : does the mapper propose a FAFB type for this neuron's BANC type?

Inputs:  DROCAT's neuron indexes (banc_v888, flywire_FAFB_v783) read with bodyId as str (§9);
         `_compute_type_mapping` in mode `exact` both ways (§0: `contains` also matches
         BANC's differently-spelled clock label);
         `records/2026-09-27_type_mapper-banc-clock-sets-sets2/banc_clock_set_membership.csv`
         as the definition of set A / set B / A−B.
Outputs: data/raw/type_mapping/banc_only_clock_neurons.csv — one row per neuron, both
         directions (the article's per-neuron evidence table; force-added per AGENTS.md §3
         because a published claim rests on it), and
         records/<date>_<producer>-banc-only-clock-neurons-nine/{per_type_reverse.csv,
              record.md, run_manifest.json, provenance.json}

Gates: refuses if the A−B slice is not exactly 9 rows; refuses if a bodyId is missing from
the BANC index; and every claimed/pool/reverse cell is computed in this run, never typed.

Usage: python analysis/10_banc_only_clock_neurons.py
"""
from __future__ import annotations

import csv
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E404

FAFB, BANC = "flywire_FAFB_v783", "banc_v888"
MEMBERSHIP = ("records", "2026-09-27_type_mapper-banc-clock-sets-sets2",
              "banc_clock_set_membership.csv")
# Annotation columns worth carrying into a citation, in report order.
ANNOT = ["type", "Class", "Sub Class", "nt_type", "region", "root_region", "proofread",
         "fafb_cell_type", "fafb_alignment_cell_type", "Alternative Cell Type(s)",
         "hemibrain_cell_type", "malecns_cell_type", "manc_cell_type"]


def index_of(dataset: str) -> "pd.DataFrame":
    import pandas as pd
    p = be.DROCAT / "neuron_indexes" / dataset / "neuron_index.parquet"
    d = pd.read_parquet(p)
    d["bodyId"] = d["bodyId"].astype(str)          # §9: never widen an 18-digit id
    return d


def main() -> int:
    be.use_drocat()
    from ui.components.type_mapping_panel import _compute_type_mapping
    from comparison.mapping_visualization import mapping_pool_key, flow_is_claimed

    started = time.time()
    mem = list(csv.DictReader(open(be.PROJECT / Path(*MEMBERSHIP), newline="",
                                   encoding="utf-8")))
    nine = [r for r in mem if r["belonged_set"] == "A_only_native"]
    if len(nine) != 9:
        raise SystemExit(f"[10] A−B is {len(nine)} rows, expected 9 — membership export moved")
    in198 = {r["bodyId"] for r in mem if r["in_B_mapped_from_FAFB_clock"] == "True"}
    types = sorted({r["banc_type"] for r in nine})
    print(f"[10] A−B {len(nine)} neurons over {len(types)} BANC types: {types}")

    bidx = index_of(BANC)
    rows_by_id = {}
    for bid in (r["bodyId"] for r in nine):
        hit = bidx[bidx.bodyId == bid]
        if len(hit) != 1:
            raise SystemExit(f"[10] {bid} matched {len(hit)} BANC index rows")
        rows_by_id[bid] = hit.iloc[0]

    # Both directions of the mapper, one call each, mode exact (§0).
    fwd = _compute_type_mapping(["circadian_clock"], [FAFB, BANC], "exact")
    rev = _compute_type_mapping(types, [BANC, FAFB], "exact")
    fwd_flows = fwd["pair_flows"].get((FAFB, BANC)) or []
    rev_flows = rev["pair_flows"].get((BANC, FAFB)) or []
    print(f"[10] forward flows {len(fwd_flows)}; reverse flows for these types "
          f"{len(rev_flows)}: "
          + ", ".join(f"{f.get('source_type')}->{f.get('foreign_type')}" for f in rev_flows))

    rev_by_type = {}
    for f in rev_flows:
        rev_by_type.setdefault(f.get("source_type"), []).append(f)

    # Per-type census: BANC population, how many are in the 198, reverse verdict.
    type_rows = []
    for t in types:
        pop = bidx[bidx["type"].astype(str) == t]
        claimed = [b for b in pop.bodyId if b in in198]
        rf = rev_by_type.get(t) or []
        type_rows.append({
            "banc_type": t,
            "banc_population": len(pop),
            "in_198_claim_set": len(claimed),
            "a_minus_b_neurons": sum(1 for r in nine if r["banc_type"] == t),
            "reverse_fafb_types_proposed": "|".join(f.get("foreign_type") or "" for f in rf) or "none",
            "reverse_status": "|".join(f.get("mapping_status") or "" for f in rf) or "no flow",
        })

    OUT = ["bodyId", "banc_type", "banc_Class", "banc_sub_class", "transmitter_nt_type",
           "region", "root_region", "proofread", "fafb_cell_type_annotation",
           "fafb_alignment_cell_type", "banc_alternative_cell_types",
           "hemibrain_cell_type", "malecns_cell_type", "manc_cell_type",
           "forward_fafb_source_types", "forward_flow_status", "forward_flow_adopted",
           "forward_target_pool_size", "this_neuron_in_forward_pool",
           "reverse_fafb_type", "reverse_mapping_status",
           "type_population", "type_in_198", "why_not_in_198"]

    out_rows = []
    for r in nine:
        bid = r["bodyId"]
        row = rows_by_id[bid]
        t = str(r["banc_type"])
        hits = [f for f in fwd_flows if f.get("foreign_type") == t]
        pool_ids, statuses, adopted, srcs = [], [], [], []
        for f in hits:
            pool = (fwd["pools"].get(mapping_pool_key(FAFB, BANC, f.get("source_type"),
                                                      f.get("foreign_type"))) or {})
            pool_ids += [str(x) for x in (pool.get("target_body_ids") or [])]
            statuses.append(f"{f.get('source_type')}→{t} "
                            f"[{f.get('mapping_status')}"
                            f"{', adopted' if flow_is_claimed(f) else ', disclosure'}]")
            srcs.append(str(f.get("source_type")))
            adopted.append(bool(flow_is_claimed(f)))
        rf = rev_by_type.get(t) or []
        pop = bidx[bidx["type"].astype(str) == t]
        # why-not-in-198, decided from the measured cells — never asserted
        if hits and bid not in pool_ids and any(adopted):
            reason = ("the adopted same-name/annotation flow exists for this type, but this "
                      "bodyId is absent from its target pool")
        elif not hits:
            reason = "no forward flow reaches this BANC type at all from circadian_clock"
        elif not any(adopted):
            reason = ("forward flow exists but is disclosure, not adopted "
                      "(flow_is_claimed False), so its neurons never enter the 198")
        else:
            reason = "in a forward pool yet not in the 198 — check 03's group manifest"
        if str(row.get("fafb_cell_type")) in ("None", "nan", ""):
            reason += "; and its own `fafb_cell_type` annotation is empty"
        out_rows.append({
            "bodyId": bid, "banc_type": t, "banc_Class": row.get("Class"),
            "banc_sub_class": row.get("Sub Class"),
            "transmitter_nt_type": row.get("nt_type"), "region": row.get("region"),
            "root_region": row.get("root_region"), "proofread": row.get("proofread"),
            "fafb_cell_type_annotation": row.get("fafb_cell_type"),
            "fafb_alignment_cell_type": row.get("fafb_alignment_cell_type"),
            "banc_alternative_cell_types": row.get("Alternative Cell Type(s)"),
            "hemibrain_cell_type": row.get("hemibrain_cell_type"),
            "malecns_cell_type": row.get("malecns_cell_type"),
            "manc_cell_type": row.get("manc_cell_type"),
            "forward_fafb_source_types": "|".join(dict.fromkeys(srcs)) or "none",
            "forward_flow_status": "; ".join(statuses) or "no forward flow",
            "forward_flow_adopted": "|".join(str(a) for a in adopted) or "n/a",
            "forward_target_pool_size": len(set(pool_ids)),
            "this_neuron_in_forward_pool": bid in pool_ids,
            "reverse_fafb_type": "|".join(f.get("foreign_type") or "" for f in rf) or "none",
            "reverse_mapping_status": "|".join(f.get("mapping_status") or "" for f in rf) or "no flow",
            "type_population": len(pop), "type_in_198": sum(1 for b in pop.bodyId if b in in198),
            "why_not_in_198": reason,
        })

    rec = be.new_record(f"{be.PRODUCER}-banc-only-clock-neurons-nine")
    # The per-neuron table is the citable evidence, so it lives with the mapper's raw
    # material (data/raw/type_mapping/) and is force-added per §3; the type-level companion
    # and the run documents stay in the record folder.
    targets = [("banc_only_clock_neurons.csv", out_rows, OUT, be.RAW / "type_mapping"),
               ("per_type_reverse.csv", type_rows, list(type_rows[0]), rec)]
    for name, rows, fields, where in targets:
        dest = where / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        with open(dest, "w", newline="", encoding="utf-8") as fh:
            # LF, not csv's default CRLF: git normalizes CRLF on this machine, so a
            # CRLF table would show as modified after every re-run.
            w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        print(f"[10] {name}: {len(rows)} rows -> {dest.relative_to(be.PROJECT)}")

    (rec / "run_manifest.json").write_text(
        __import__("json").dumps({"script": "analysis/10_banc_only_clock_neurons.py",
                                  "membership_source": "/".join(MEMBERSHIP),
                                  "compute_seconds": round(time.time() - started, 1),
                                  "forward_flows": len(fwd_flows),
                                  "reverse_flows": len(rev_flows),
                                  "types": types}, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(rec)
    print(f"[10] compute {time.time() - started:.1f} s; record -> {rec.relative_to(be.PROJECT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
