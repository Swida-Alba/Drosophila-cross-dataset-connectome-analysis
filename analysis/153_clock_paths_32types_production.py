#!/usr/bin/env python
"""153 — 32-type clock-paths productions (R7/R8, R1-6/HBeyelet, photo).

Question
    Rerun the three photo-to-clock path lanes with the canonical **32-type**
    clock labels instead of the 21 settled types: do the same source groups
    reach the 32 subtypes, at the same thresholds and budgets?

Inputs
    data/clock_validated_32types/LabelMapper_clock_32types_FAFB-MCNS-BANC.json
    data/clock_validated_32types/combined_32types_per-dataset.csv
    the three native neuron indexes (source group membership)

Outputs
    data/processed/clock_network_32types_paths/<lane>/
      mappings/clock_32types_<lane>_<dataset>.json
      runs/<ds>/{discover,produce}/parameters.txt
      discovery/<ds>/scope_table.csv
      scope/scope_common_<ds>.csv
      production/<ds>/route_paths_type.csv
      gate.csv

Lanes
    r7r8   — R7/R8 -> 32 clock labels, 1 %, common max-of-local Lt + 1.
    r1r6   — R1-6 + HBeyelet -> 32 clock labels, 1 %, F/M common Lt, BANC
             bootstrapped from its 11 layer-2 source labels.
    photo  — R7/R8 + R1-6 + HBeyelet, 3 %, F/M common Lt, BANC R7/R8 + layer-2.
    ocg3pct — OCG01a-f + OCG02a-c (MCNS native OCG03 folded into OCG02a;
              BANC adds OCG08) -> 32 clock labels, 3 %, F/M common Lt.

Rule
    Type-pruned COMPLETE lane, >=3 synapses, type-simple, exactly one clock
    token at the final node, top-1000 per (source,target) pair, clock relays.
    The 32-label map is never rewritten; every production gates on 32 clock
    endpoints and the requested threshold. Mappings are per dataset: BANC-only
    visual-source labels (L1…, aMe*) are kept out of the FAFB/MCNS mappings so
    native FAFB/MCNS names are resolved by the type mapper, not turned into
    `T*` residuals. BANC support never changes the F/M path set; an unmapped
    BANC type only loses its support edge.
"""
import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_paths_32types_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()

TYPE32 = list(cs.CLOCK_TYPES)
LABEL_MAP = cs.LABEL_MAP
ROOT = cs.PROCESSED_RUNS
LABELS = ["FAFB", "MCNS", "BANC"]
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
         "BANC": "banc_v888"}
DATASETS = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns:v1.0",
            "BANC": "banc_v888"}

BANC_LAYER2 = ["L1", "L2", "L3", "L4", "T1", "aMe1", "aMe3", "aMe6a",
               "aMe10", "MTe40", "cM09"]

#: Ocellar-ganglion projection neurons, grouped at native type level. MCNS
#: calls the FlyWire OCG02a pair OCG03; BANC's single OCG08 has no F/M
#: counterpart and therefore stays a BANC-only source.
OCG_LABELS = ["OCG01a", "OCG01b", "OCG01c", "OCG01d", "OCG01e", "OCG01f",
              "OCG02a", "OCG02b", "OCG02c", "OCG08"]

LANES = {
    "r7r8": {
        "threshold": 0.01, "topk": 1000, "asked": 3, "scope": "all_common",
        "discovery_cap": {"FAFB": 7, "MCNS": 7, "BANC": 7},
        "sources": {"FAFB": ["R7", "R8"], "MCNS": ["R7", "R8"],
                    "BANC": ["R7", "R8"]},
        "source_labels": ["R7", "R8"],
    },
    "r1r6": {
        "threshold": 0.01, "topk": 1000, "asked": 3, "scope": "fm_common",
        "discovery_cap": {"FAFB": 8, "MCNS": 8, "BANC": 5},
        "sources": {"FAFB": ["R1-6", "HBeyelet"],
                    "MCNS": ["R1-6", "HBeyelet"],
                    "BANC": list(BANC_LAYER2)},
        "source_labels": ["R1-6", "HBeyelet"] + BANC_LAYER2,
    },
    "photo1pct": {
        "threshold": 0.01, "topk": 1000, "asked": 3, "scope": "fm_common",
        "discovery_cap": {"FAFB": 8, "MCNS": 8, "BANC": 8},
        "sources": {"FAFB": ["R7", "R8", "R1-6", "HBeyelet"],
                    "MCNS": ["R7", "R8", "R1-6", "HBeyelet"],
                    "BANC": ["R7", "R8"] + BANC_LAYER2},
        "source_labels": ["R7", "R8", "R1-6", "HBeyelet"] + BANC_LAYER2,
    },
    "photo3pct": {
        "threshold": 0.03, "topk": 1000, "asked": 3, "scope": "fm_common",
        "discovery_cap": {"FAFB": 8, "MCNS": 8, "BANC": 8},
        "sources": {"FAFB": ["R7", "R8", "R1-6", "HBeyelet"],
                    "MCNS": ["R7", "R8", "R1-6", "HBeyelet"],
                    "BANC": ["R7", "R8"] + BANC_LAYER2},
        "source_labels": ["R7", "R8", "R1-6", "HBeyelet"] + BANC_LAYER2,
    },
    "ocg3pct": {
        "threshold": 0.03, "topk": 1000, "asked": 3, "scope": "fm_common",
        "discovery_cap": {"FAFB": 8, "MCNS": 8, "BANC": 8},
        "sources": {
            "FAFB": [x for x in OCG_LABELS if x != "OCG08"],
            "MCNS": [x for x in OCG_LABELS if x != "OCG08"],
            "BANC": list(OCG_LABELS),
        },
        "source_labels": list(OCG_LABELS),
    },
}
NATIVE_SOURCE = {
    "R7": ("R7", "R7p", "R7y", "R7d", "R7_unclear"),
    "R8": ("R8", "R8p", "R8y", "R8d", "R8_unclear"),
    "R1-6": ("R1-6", "R1-R6"),
    "HBeyelet": ("HBeyelet",),
    **{t: (t,) for t in BANC_LAYER2},
    **{t: (t,) for t in OCG_LABELS if t != "OCG02a"},
    "OCG02a": ("OCG02a", "OCG03"),
}


def log(*a):
    print(*a, flush=True)


def lane_root(lane):
    return ROOT / lane


def dirs(lane):
    root = lane_root(lane)
    return root / "runs", root / "discovery", root / "scope", root / "production"


def label_members():
    labels, per_ds, _counts = cs.gate_label_map()
    return labels, per_ds


def native_index(lab):
    p = be.NEURON_INDEXES / SAFES[lab] / "neuron_index.parquet"
    d = pd.read_parquet(p, columns=["bodyId", "type"])
    d["bodyId"] = d.bodyId.astype(str)
    return d


def source_pools(lane, per_ds):
    """Per-volume source bodyIds by canonical source label."""
    pools = {}
    for lab in LABELS:
        idx = native_index(lab)
        labels = LANES[lane]["sources"][lab]
        out = {}
        for label in labels:
            native = set(NATIVE_SOURCE[label])
            ids = sorted(idx.loc[idx.type.isin(native), "bodyId"].unique())
            out[label] = ids
            if not ids:
                cs.fail(f"{lane}/{lab}: source label {label} has no bodyIds")
        pools[lab] = out
    return pools


def build_mapping(lane, pools, clock_members):
    """One mapping per dataset, holding only labels that dataset carries.

    A global mapping with BANC-only layer-2 labels and empty FAFB/MCNS lists
    makes DROCAT treat native FAFB/MCNS L1/L2/L3 (and aMe*) as residual
    collisions (`T*`). Per-dataset mappings keep those native names on the
    normal type-mapper path.
    """
    paths = {}
    for lab in LABELS:
        source_labels = [x for x in LANES[lane]["source_labels"]
                         if pools[lab].get(x)]
        if lane in ("r1r6", "photo1pct", "photo3pct") and lab in ("FAFB", "MCNS"):
            leaked = set(source_labels) & set(BANC_LAYER2)
            if leaked:
                cs.fail(f"{lane}/{lab}: BANC-only labels leaked into the "
                        f"F/M mapping: {sorted(leaked)}")
        labels = source_labels + TYPE32
        rows = [pools[lab][x] for x in source_labels]
        rows += [clock_members[DATASETS[lab]][x] for x in TYPE32]
        payload = {
            "format": "drocat_custom_groups/v1",
            "groups_meta": {
                "origin": "analysis/153_clock_paths_32types_production.py",
                "basis": "source groups + the canonical 32-type clock map",
                "lane": lane,
                "dataset": DATASETS[lab],
                "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
            },
            "source_mapping": {"custom_label": labels, DATASETS[lab]: rows},
            "target_mapping": {"custom_label": labels, DATASETS[lab]: rows},
        }
        path = lane_root(lane) / "mappings" / f"clock_32types_{lane}_{SAFES[lab]}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2) + "\n")
        paths[lab] = path
    return paths


def params(path, lane, lab, mode, topk, mapping, scope=None):
    cfg = LANES[lane]
    lines = [
        f"dataset: {DATASETS[lab]}",
        f"source neurons: {cfg['sources'][lab]!r}",
        f"target neurons: {TYPE32!r}",
        "min synapse number: 3", "max interlayer: 3", "path_mode: all",
        "type_pruned: True", "type prune basis: ratio_adj",
        f"type min ratio adj: {cfg['threshold']}",
        "type min synapse: 0", "type min wmax: 0",
        f"type top k: {topk}", "type revisit policy: simple",
        "type walk cap: 50000000", "per pair scope: True",
        f"scope lt mode: {mode}", "scope pad: 1", "scope hard cap: 0",
        "scope discovery cap: 8", f"custom mapping file: {mapping}",
    ]
    if scope is not None:
        lines.append(f"scope table: {scope}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")


def cli(run_dir, out, lane, topk, time_budget, scope=None):
    cfg = LANES[lane]
    lab = next(k for k, v in SAFES.items() if v == Path(out).name)
    cmd = [
        sys.executable, str(be.SCRIPTS / "CorridorDeepDive.py"), str(run_dir),
        "--out", str(out), "--type-pruned", "--per-pair-scope",
        "--type-revisit-policy", "simple",
        "--type-min-ratio-adj", repr(float(cfg["threshold"])),
        "--type-top-k", str(int(topk)), "--type-walk-cap", "50000000",
        "--scope-pad", "1", "--scope-hard-cap", "0",
        "--scope-discovery-cap", str(cfg["discovery_cap"][lab]),
        "--time-budget", str(int(time_budget)),
        "--asked", str(cfg["asked"]), "--allow-clock-relays",
        "--trigger", f"clock-paths-32types-{lane}",
    ]
    if scope is None:
        cmd += ["--scope-lt-mode", "discover"]
    else:
        cmd += ["--scope-lt-mode", "external", "--scope-table", str(scope)]
    out.mkdir(parents=True, exist_ok=True)
    log("[153] " + " ".join(cmd))
    p = subprocess.run(cmd, cwd=be.DROCAT, text=True, capture_output=True)
    (out / "run.log").write_text(
        p.stdout + ("\n--- stderr ---\n" + p.stderr if p.stderr else ""))
    if p.returncode != 0:
        cs.fail(f"run failed {p.returncode}: {out}/run.log")


def prepare(lane, mapping):
    runs, _disc, scope, _prod = dirs(lane)
    for lab in LABELS:
        params(runs / lab / "discover" / "parameters.txt", lane, lab,
               "discover", 1, mapping[lab])
        params(runs / lab / "produce" / "parameters.txt", lane, lab,
               "external", LANES[lane]["topk"], mapping[lab],
               scope / f"scope_common_{SAFES[lab]}.csv")


def discover(lane, only):
    _runs, disc, _scope, _prod = dirs(lane)
    runs, _disc, _scope, _prod = dirs(lane)
    for lab in only:
        out = disc / SAFES[lab]
        if (out / "scope_table.csv").is_file():
            log(f"[153] skip discover {lane}/{lab}")
            continue
        cli(runs / lab / "discover", out, lane, 1, 3600)


def _norm_source(lane, lab, value):
    if lane in ("r1r6", "photo1pct", "photo3pct") and lab == "MCNS" and value == "R1-R6":
        return "R1-6"
    return value


def scope(lane, only):
    _runs, disc, scope_dir, _prod = dirs(lane)
    tables = {}
    for lab in LABELS:
        p = disc / SAFES[lab] / "scope_table.csv"
        if not p.is_file():
            continue
        d = pd.read_csv(p)
        d["source_norm"] = [_norm_source(lane, lab, x) for x in d.source_type]
        tables[lab] = d.set_index(["source_norm", "target_type"])
    mode = LANES[lane]["scope"]
    for lab in only:
        p = disc / SAFES[lab] / "scope_table.csv"
        if not p.is_file():
            cs.fail(f"{lane}/{lab}: no discovery scope table")
        d = pd.read_csv(p)
        rows = []
        for r in d.itertuples(index=False):
            sn = _norm_source(lane, lab, r.source_type)
            holders = (["FAFB", "MCNS", "BANC"] if mode == "all_common"
                       else (["FAFB", "MCNS"] if lab in ("FAFB", "MCNS")
                             else [lab]))
            lts = [tables[x].loc[(sn, r.target_type)].Lt_i
                   for x in holders
                   if x in tables and (sn, r.target_type) in tables[x].index
                   and pd.notna(tables[x].loc[(sn, r.target_type)].Lt_i)]
            if not lts:
                lt = bound = None
                status = "no_path"
            else:
                lt = max(lts)
                bound = lt + 1
                status = "exhausted"
            rows.append({
                "source_type": r.source_type, "target_type": r.target_type,
                "Lt": lt, "max_hops": bound, "status": status,
                "asked": LANES[lane]["asked"],
                "threshold": LANES[lane]["threshold"],
                "scope_pad": 1, "scope_hard_cap": 0,
                "scope_mode": "per_pair_shortest_plus_2",
                "scope_lt": ("max_local_validated" if mode == "all_common"
                             else "max_fm_validated"),
                "revisit_policy": "simple", "clock_relay_mode": "all",
                "type_map_sha": r.type_map_sha,
            })
        out = scope_dir / f"scope_common_{SAFES[lab]}.csv"
        out.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(rows).to_csv(out, index=False)


def produce(lane, only):
    _runs, _disc, scope_dir, prod = dirs(lane)
    runs, _disc, _scope, _prod = dirs(lane)
    for lab in only:
        out = prod / SAFES[lab]
        if (out / "route_paths_type.csv").is_file():
            log(f"[153] skip produce {lane}/{lab}")
            continue
        cli(runs / lab / "produce", out, lane, LANES[lane]["topk"], 0,
            scope_dir / f"scope_common_{SAFES[lab]}.csv")


def gate(lane, only):
    _runs, _disc, _scope, prod = dirs(lane)
    cfg = LANES[lane]
    rows = []
    for lab in only:
        d = pd.read_csv(prod / SAFES[lab] / "route_paths_type.csv",
                        dtype={"path": str})
        src = d.path.str.split("->").str[0]
        tgt = d.path.str.split("->").str[-1]
        if set(tgt) - set(TYPE32):
            cs.fail(f"{lane}/{lab}: non-32 clock target")
        if set(src) - set(cfg["sources"][lab]):
            cs.fail(f"{lane}/{lab}: unknown source label")
        if lab in ("FAFB", "MCNS"):
            residual = {f"{x}*" for x in BANC_LAYER2}
            leaked = (set(src) | set(tgt)) & residual
            if leaked:
                cs.fail(f"{lane}/{lab}: BANC-only residual labels in the "
                        f"F/M paths: {sorted(leaked)}")
        if (d.min_ratio_adj <= cfg["threshold"]).any():
            cs.fail(f"{lane}/{lab}: path fails the threshold gate")
        rows.append({
            "lane": lane, "dataset": lab, "paths": len(d),
            "sources": int(src.nunique()), "targets": int(tgt.nunique()),
            "clock_types": len(set(tgt) & set(TYPE32)),
            "min_ratio_adj": float(d.min_ratio_adj.min()),
            "threshold": cfg["threshold"],
        })
    out = pd.DataFrame(rows)
    gate_path = lane_root(lane) / "gate.csv"
    out.to_csv(gate_path, index=False)
    log(f"[153] gate {lane}:\n" + out.to_string(index=False))


def main():
    ap = argparse.ArgumentParser(description="153 32-type clock path lanes")
    ap.add_argument("--lane", required=True, choices=sorted(LANES))
    ap.add_argument("--stage", default="all",
                    choices=["prepare", "discover", "scope", "produce",
                             "gate", "all"])
    ap.add_argument("--only", default="FAFB,MCNS,BANC")
    args = ap.parse_args()
    only = [x.strip() for x in args.only.split(",") if x.strip()]
    labels, clock_members = label_members()
    pools = source_pools(args.lane, clock_members)
    mapping = build_mapping(args.lane, pools, clock_members)
    root = lane_root(args.lane)
    root.mkdir(parents=True, exist_ok=True)
    log(f"[153] {args.lane} — {datetime.now():%Y-%m-%d %H:%M:%S} "
        f"threshold={LANES[args.lane]['threshold']} mapping="
        f"{ {k: str(v) for k, v in mapping.items()} }")
    if args.stage in ("prepare", "all"):
        prepare(args.lane, mapping)
    if args.stage in ("discover", "all"):
        discover(args.lane, only)
    if args.stage in ("scope", "all"):
        scope(args.lane, only)
    if args.stage in ("produce", "all"):
        produce(args.lane, only)
    if args.stage in ("gate", "all"):
        gate(args.lane, only)


if __name__ == "__main__":
    main()
