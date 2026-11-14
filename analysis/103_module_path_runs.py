#!/usr/bin/env python
"""103 — module input/output path productions.

Question
    Run the Stage-0 module groups to/from the 21 clock types with the
    DROCAT typed lane, one combined input production and one combined
    output production per volume, at top-1000 per pair.

Inputs
    data/clock-paths/modules/census/module_scope_all.csv (kept rows)
    data/clock_validated_expanded/LabelMapper_clock_FAFB-MCNS-BANC.json
    neuron_indexes/<ds>/neuron_index.parquet (through DROCAT)

Outputs
    data/processed/clock_network/clock_net_module_paths_v1/
      mappings/group_mapping.json
      scope/<direction>/scope_common_<ds>.csv
      discovery/<direction>/<ds>/scope_table.csv
      production/<direction>/<ds>/route_paths_type.csv
      module_path_manifest.json
    records/<date>_type_mapper-module-path-runs/

Stages
    mappings   build the group mapping and the run folders
    discover   run top-k=1 discovery per direction/volume
    scope      assemble the common max-Lt + 1 scope tables
    produce    run top-k=1000 productions with the external scope table
    all        mappings -> discover -> scope -> produce

Rule
    Input: module group -> 21 clock types, clock relays allowed.
    Output: 21 clock types -> module group, the module group is the first
    target (no relay-through-target). Both use >=3 synapses, type-simple,
    exact realized min_ratio_adj > 1 %, and top-1000 per pair. A group
    absent from a volume is not a pair in that volume. The common scope
    uses Lt = max(Lt_i) over the volumes holding the pair and
    max_hops = Lt + 1.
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
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()

CENSUS = cs.CLOCK_PATHS / "modules" / "census"
ROOT = cs.PROCESSED_RUNS / "clock_net_module_paths_v1"
MAPPINGS = ROOT / "mappings"
RUNS = ROOT / "runs"
DISCOVERY = ROOT / "discovery"
SCOPE = ROOT / "scope"
PRODUCTION = ROOT / "production"
LABELS = ["FAFB", "MCNS", "BANC"]
SAFES = {
    "FAFB": "flywire_FAFB_v783",
    "MCNS": "male-cns_v1_0",
    "BANC": "banc_v888",
}
DATASETS = {
    "FAFB": "flywire_FAFB_v783",
    "MCNS": "male-cns:v1.0",
    "BANC": "banc_v888",
}
INPUT_MODULES = {
    "thermo_hygro", "sensory_ascending", "visceral", "dopamine",
    "octopamine_tyramine", "serotonin", "other_peptidergic",
    "EB", "FB",
}
OUTPUT_MODULES = {
    "dopamine", "octopamine_tyramine", "serotonin",
    "other_peptidergic",
    "descending_DNge", "descending_DNpe", "descending_DNg",
    "descending_DNp", "descending_DNd", "descending_DNc",
    "descending_DN_other",
}
SECRETORY = {
    "secretory_DILP", "secretory_DH44", "secretory_DMS", "secretory_ITP",
    "secretory_CRZ", "secretory_DH31", "secretory_CAPA",
    "secretory_Hugin", "secretory_NSC_unknown",
}
INPUT_MODULES |= SECRETORY
OUTPUT_MODULES |= SECRETORY
ASKED = 3
THRESHOLD = 0.01
SCOPE_PAD = 1
SCOPE_HARD_CAP = 0
DISCOVERY_CAP = 8
DIRS = ("input", "output")

def configure(threshold):
    global THRESHOLD, ROOT, MAPPINGS, RUNS, DISCOVERY, SCOPE, PRODUCTION
    THRESHOLD = float(threshold)
    tag = f"{THRESHOLD*100:g}pct"
    ROOT = cs.PROCESSED_RUNS / f"clock_net_module_paths_{tag}_v1"
    MAPPINGS, RUNS = ROOT/"mappings", ROOT/"runs"
    DISCOVERY, SCOPE = ROOT/"discovery", ROOT/"scope"
    PRODUCTION = ROOT/"production"


def log(*a):
    print(*a, flush=True)


def group_name(row):
    if row.module == "secretory":
        return f"secretory_{row.module_label}"
    if row.module == "descending":
        return f"descending_{row.module_label}"
    if row.module == "sleep":
        return f"sleep_{row.module_label}"
    return row.module


def load_groups():
    c = pd.read_csv(CENSUS / "module_scope_all.csv",
                    dtype={"bodyId": str})
    c = c[c["kept"].astype(bool)].copy()
    c["group"] = c.apply(group_name, axis=1)
    groups = {}
    for group, sub in c.groupby("group"):
        groups[group] = {
            lab: sorted(sub.loc[sub.dataset == lab, "bodyId"].astype(str))
            for lab in LABELS
        }
    return c, groups


def clock_mapping():
    d = json.loads(cs.LABEL_MAP.read_text())
    return d["source_mapping"]


def group_mapping(groups):
    names = sorted(groups)
    out = {"custom_label": names}
    for lab in LABELS:
        out[DATASETS[lab]] = [groups[n][lab] for n in names]
    return out


def write_mapping(groups):
    MAPPINGS.mkdir(parents=True, exist_ok=True)
    path = MAPPINGS / "group_mapping.json"
    payload = {
        "format": "drocat_custom_groups/v1",
        "groups_meta": {
            "origin": "analysis/103_module_path_runs.py",
            "basis": "Stage-0 module_scope_all.csv kept bodyIds; "
                     "exclusive primary assignment",
            "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        },
        "source_mapping": group_mapping(groups),
        "target_mapping": group_mapping(groups),
    }
    path.write_text(json.dumps(payload, indent=2) + "\n")
    return path


def write_clock_mapping(groups, direction):
    """Input: groups are sources, clock labels targets.
    Output: clock labels sources, groups targets."""
    MAPPINGS.mkdir(parents=True, exist_ok=True)
    clock = clock_mapping()
    groups_map = group_mapping(groups)
    payload = {
        "format": "drocat_custom_groups/v1",
        "groups_meta": {
            "origin": "analysis/103_module_path_runs.py",
            "basis": f"{direction} module groups and the 21 clock labels",
            "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        },
    }
    if direction == "input":
        payload["source_mapping"] = groups_map
        payload["target_mapping"] = clock
    else:
        payload["source_mapping"] = clock
        payload["target_mapping"] = groups_map
    path = MAPPINGS / f"module_{direction}_mapping.json"
    path.write_text(json.dumps(payload, indent=2) + "\n")
    return path


def present_groups(groups, direction, lab):
    allowed = INPUT_MODULES if direction == "input" else OUTPUT_MODULES
    return {g: ids[lab] for g, ids in groups.items()
            if g in allowed and ids[lab]}


def selected_labels(groups, direction, lab):
    present = present_groups(groups, direction, lab)
    if direction == "input":
        return sorted(present), list(cs.CLOCK_TYPES)
    return list(cs.CLOCK_TYPES), sorted(present)


def write_parameters(path, lab, source_labels, target_labels, mapping,
                     scope_mode, scope_table=None, top_k=1):
    lines = [
        f"dataset: {DATASETS[lab]}",
        f"source neurons: {list(source_labels)!r}",
        f"target neurons: {list(target_labels)!r}",
        "min synapse number: 3",
        "max interlayer: 3",
        "path_mode: all",
        "type_pruned: True",
        "type prune basis: ratio_adj",
        f"type min ratio adj: {THRESHOLD}",
        "type min synapse: 0",
        "type min wmax: 0",
        f"type top k: {int(top_k)}",
        "type revisit policy: simple",
        "per pair scope: True",
        f"scope lt mode: {scope_mode}",
        f"scope pad: {SCOPE_PAD}",
        f"scope hard cap: {SCOPE_HARD_CAP}",
        f"scope discovery cap: {DISCOVERY_CAP}",
        f"custom mapping file: {mapping}",
    ]
    if scope_table is not None:
        lines.append(f"scope table: {scope_table}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")
    return path


def run_cli(run_dir, out_dir, top_k, direction, time_budget,
            scope_mode="discover", scope_table=None,
            discovery_cap=DISCOVERY_CAP, hard_cap=SCOPE_HARD_CAP):
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable, str(be.SCRIPTS / "CorridorDeepDive.py"),
        str(run_dir),
        "--out", str(out_dir),
        "--type-pruned", "--per-pair-scope",
        "--type-revisit-policy", "simple",
        "--type-min-ratio-adj", repr(float(THRESHOLD)),
        "--type-top-k", str(int(top_k)),
        "--scope-lt-mode", scope_mode,
        "--scope-pad", str(SCOPE_PAD),
        "--scope-hard-cap", str(int(hard_cap)),
        "--scope-discovery-cap", str(int(discovery_cap)),
        "--time-budget", str(int(time_budget)),
        "--trigger", f"module-{direction}",
    ]
    if scope_table is not None:
        cmd += ["--scope-table", str(scope_table)]
    if direction == "input":
        cmd.append("--allow-clock-relays")
    log("[103] " + " ".join(cmd))
    proc = subprocess.run(cmd, cwd=be.DROCAT, text=True,
                          capture_output=True)
    log_path = out_dir / "run.log"
    with open(log_path, "w") as fh:
        fh.write(proc.stdout)
        if proc.stderr:
            fh.write("\n--- stderr ---\n")
            fh.write(proc.stderr)
    if proc.returncode != 0:
        cs.fail(f"run failed ({proc.returncode}); see {log_path}")
    return proc


def stage_mappings(groups):
    mappings = {
        "input": write_clock_mapping(groups, "input"),
        "output": write_clock_mapping(groups, "output"),
    }
    rows = []
    for direction in DIRS:
        for lab in LABELS:
            source, target = selected_labels(groups, direction, lab)
            mapping = mappings[direction]
            run_dir = RUNS / direction / SAFES[lab] / "discover"
            write_parameters(run_dir / "parameters.txt", lab, source, target,
                             mapping, "discover", top_k=1)
            run_dir_p = RUNS / direction / SAFES[lab] / "produce"
            write_parameters(
                run_dir_p / "parameters.txt", lab, source, target, mapping,
                "external", scope_table=SCOPE / direction
                / f"scope_common_{SAFES[lab]}.csv", top_k=1000)
            rows.append({
                "direction": direction, "dataset": lab,
                "source_groups": len(source), "target_groups": len(target),
                "pairs": len(source) * len(target),
                "mapping": str(mapping.relative_to(be.PROJECT)),
            })
    pd.DataFrame(rows).to_csv(ROOT / "run_plan.csv", index=False)
    for direction, path in mappings.items():
        log(f"[103] {direction} mapping: {path}")
    log(pd.DataFrame(rows).to_string(index=False))


def stage_discover(groups):
    for direction in DIRS:
        for lab in LABELS:
            source, target = selected_labels(groups, direction, lab)
            run_dir = RUNS / direction / SAFES[lab] / "discover"
            out_dir = DISCOVERY / direction / SAFES[lab]
            if (out_dir / "scope_table.csv").is_file():
                log(f"[103] skip discovery {direction}/{lab}: exists")
                continue
            # The output target groups are large; a 6-hop discovery cap
            # keeps the per-pair shortest search tractable. Input groups
            # use the full 8-hop cap.
            cap = 8 if direction == "input" else 6
            run_cli(run_dir, out_dir, 1, direction, 1800,
                    scope_mode="discover", discovery_cap=cap,
                    hard_cap=(0 if direction == "input" else 6))


def stage_scope(groups):
    for direction in DIRS:
        out_dir = SCOPE / direction
        out_dir.mkdir(parents=True, exist_ok=True)
        tables, hashes = {}, {}
        for lab in LABELS:
            p = DISCOVERY / direction / SAFES[lab] / "scope_table.csv"
            if not p.is_file():
                cs.fail(f"discovery table missing: {p}")
            d = pd.read_csv(p)
            if d.duplicated(["source_type", "target_type"]).any():
                cs.fail(f"{p}: duplicate pairs")
            tables[lab] = d.set_index(["source_type", "target_type"])
            vals = set(d["type_map_sha"].dropna().astype(str))
            if len(vals) != 1:
                cs.fail(f"{p}: type_map_sha values {vals}")
            hashes[lab] = vals.pop()
        keys = sorted(set().union(*[set(d.index) for d in tables.values()]))
        for lab in LABELS:
            source, target = selected_labels(groups, direction, lab)
            expected = {(s, t) for s in source for t in target}
            got = set(tables[lab].index)
            if expected - got:
                cs.fail(f"{direction}/{lab}: discovery misses "
                        f"{sorted(expected - got)[:5]}")
            rows = []
            for key in sorted(expected):
                lts = {}
                statuses = []
                for other in LABELS:
                    if key not in tables[other].index:
                        lts[other] = None
                        continue
                    rec = tables[other].loc[key]
                    lts[other] = (None if pd.isna(rec["Lt_i"])
                                  else int(rec["Lt_i"]))
                    statuses.append(str(rec["status"]).strip().lower())
                present = [v for v in lts.values() if v is not None]
                if not present:
                    lt = None
                    bound = None
                    status = "no_path"
                else:
                    lt = max(present)
                    bound = lt + SCOPE_PAD
                    status = ("validation_cap"
                              if ("validation_cap" in statuses
                                  or "capped" in statuses)
                              else "exhausted")
                rows.append({
                    "source_type": key[0], "target_type": key[1],
                    "Lt_i": lts[lab], "Lt": lt,
                    "Lt_dataset": DATASETS[lab],
                    "Lt_FAFB": lts["FAFB"], "Lt_MCNS": lts["MCNS"],
                    "Lt_BANC": lts["BANC"],
                    "max_hops": bound, "status": status,
                    "asked": ASKED, "threshold": THRESHOLD,
                    "scope_pad": SCOPE_PAD,
                    "scope_hard_cap": SCOPE_HARD_CAP,
                    "scope_mode": "per_pair_shortest_plus_2",
                    "scope_lt": "max_local_validated",
                    "revisit_policy": "simple",
                    "clock_relay_mode": ("all" if direction == "input"
                                         else "off"),
                    "type_map_sha": hashes[lab],
                })
            frame = pd.DataFrame(rows)
            out = out_dir / f"scope_common_{SAFES[lab]}.csv"
            frame.to_csv(out, index=False)
            log(f"[103] scope {direction}/{lab}: {len(frame)} pairs, "
                f"no_path {int((frame.status == 'no_path').sum())}, "
                f"max_hops {frame.max_hops.max()}")


def stage_produce(groups):
    for direction in DIRS:
        for lab in LABELS:
            run_dir = RUNS / direction / SAFES[lab] / "produce"
            out_dir = PRODUCTION / direction / SAFES[lab]
            path_table = out_dir / "route_paths_type.csv"
            if path_table.is_file():
                log(f"[103] skip production {direction}/{lab}: exists")
                continue
            scope_table = (SCOPE / direction
                           / f"scope_common_{SAFES[lab]}.csv")
            run_cli(run_dir, out_dir, 1000, direction, 0,
                    scope_mode="external", scope_table=scope_table)


def gate_production(groups):
    rows = []
    for direction in DIRS:
        for lab in LABELS:
            p = PRODUCTION / direction / SAFES[lab] / "route_paths_type.csv"
            if not p.is_file():
                cs.fail(f"production path table missing: {p}")
            d = pd.read_csv(p, dtype={"path": str})
            src = d["path"].str.split("->").str[0]
            tgt = d["path"].str.split("->").str[-1]
            source, target = selected_labels(groups, direction, lab)
            if direction == "input":
                if set(tgt) - set(cs.CLOCK_TYPES):
                    cs.fail(f"{lab} input has a non-clock target")
                if set(src) - set(source):
                    cs.fail(f"{lab} input has an unknown source group")
            else:
                if set(src) - set(cs.CLOCK_TYPES):
                    cs.fail(f"{lab} output has a non-clock source")
                if set(tgt) - set(target):
                    cs.fail(f"{lab} output has an unknown target group")
            if (d["min_ratio_adj"] <= THRESHOLD).any():
                cs.fail(f"{lab} {direction}: a path fails the >{THRESHOLD*100:g}% gate")
            pairs = d.groupby(
                [d["path"].str.split("->").str[0],
                 d["path"].str.split("->").str[-1]]).size()
            scope = pd.read_csv(
                SCOPE / direction / f"scope_common_{SAFES[lab]}.csv")
            rows.append({
                "direction": direction, "dataset": lab,
                "paths": len(d), "pairs_reached": len(pairs),
                "pairs_planned": len(source) * len(target),
                "validation_cap_pairs": int(
                    (scope.status == "validation_cap").sum()),
                "no_path_pairs": int((scope.status == "no_path").sum()),
                "clock_sources": int(len(set(src) & set(cs.CLOCK_TYPES))),
                "clock_targets": int(len(set(tgt) & set(cs.CLOCK_TYPES))),
                "min_ratio_adj_min": float(d.min_ratio_adj.min()),
                "min_weight_min": float(d.min_weight.min()),
                "drocat_head": be.provenance()["drocat_sha"],
            })
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser(description="103 module path runs")
    ap.add_argument("--stage", default="all",
                    choices=["mappings", "discover", "scope", "produce",
                             "gate", "all"])
    ap.add_argument("--direction", default="both",
                    choices=["input", "output", "both"])
    ap.add_argument("--threshold", type=float, default=0.01,
                    help="exact realized adjusted-ratio gate (default 0.01)")
    args = ap.parse_args()
    configure(args.threshold)
    global DIRS
    DIRS = (("input", "output") if args.direction == "both"
            else (args.direction,))
    log(f"[103] module path runs — {datetime.now():%Y-%m-%d %H:%M:%S}  threshold={THRESHOLD*100:g}%  root={ROOT}")
    c, groups = load_groups()
    log(f"[103] kept groups: {len(groups)}; bodyIds {len(c):,}")
    if args.stage in ("mappings", "all"):
        stage_mappings(groups)
    if args.stage in ("discover", "all"):
        stage_discover(groups)
    if args.stage in ("scope", "all"):
        stage_scope(groups)
    if args.stage in ("produce", "all"):
        stage_produce(groups)
    if args.stage in ("gate", "all"):
        gate = gate_production(groups)
        gate.to_csv(ROOT / "production_gate.csv", index=False)
        log(gate.to_string(index=False))
        record = cs.write_record(
            f"{be.PRODUCER}-module-path-runs",
            {
                "script": "analysis/103_module_path_runs.py",
                "operation": "module input/output typed-lane productions",
                "drocat_head": be.provenance()["drocat_sha"],
                "inputs": str((cs.CLOCK_PATHS / "modules" / "census")
                              .relative_to(be.PROJECT)),
                "run_root": str(ROOT.relative_to(be.PROJECT)),
                "gate": gate.to_dict(orient="records"),
            },
            record_md_lines=[
                f"# 103 — module input/output path productions  "
                f"({datetime.now():%Y-%m-%d})",
                "",
                "**Question.** Run the Stage-0 module groups to/from the 21",
                "clock types at top-1000 per pair.",
                "",
                "**Rule.** One combined input and one combined output",
                "production per volume; >=3 synapses, type-simple, exact",
                f"realized `min_ratio_adj > {THRESHOLD*100:g} %`; input allows clock relays;",
                "output stops at the first module target. The common scope",
                "uses `Lt = max(Lt_i)` and `max_hops = Lt + 1`.",
                "",
                "**Counts.** " + "; ".join(
                    f"{r.dataset} {r.direction}: {r.paths:,} paths, "
                    f"{r.pairs_reached}/{r.pairs_planned} pairs"
                    for r in gate.itertuples()),
                "",
                "**Scope.** Input discovery used an 8-hop cap; output "
                "discovery used a 6-hop cap because the target groups are "
                "large. A capped pair is `validation_cap`, never complete: "
                + "; ".join(
                    f"{r.dataset} {r.direction} "
                    f"{r.validation_cap_pairs} cap / {r.no_path_pairs} no-path"
                    for r in gate.itertuples()) + ".",
                "",
                "**Outputs.** `run_plan.csv`, `scope/*/scope_common_*.csv`,",
                "`production/*/*/route_paths_type.csv`, and",
                "`production_gate.csv`.",
            ])
        log(f"[103] record: {record}")
    log("[103] DONE")


if __name__ == "__main__":
    main()
