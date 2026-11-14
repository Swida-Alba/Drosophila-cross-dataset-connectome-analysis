#!/usr/bin/env python
"""105 — type-level module paths, grouped into module categories.

Question
    The module runs so far use one source/target label per module group.
    What happens when every kept module neuron is labelled by its
    type-mapper-resolved cell type, so the networks show types grouped by
    module?

Inputs
    data/clock-paths/modules/census/module_scope_all.csv (kept rows)
    data/processed/clock_network/clock_net_module_paths_3pct_v1/scope/{input,output}/
      scope_common_<ds>.csv (group-level bounds, inherited)

Outputs
    data/processed/clock_network/clock_net_module_type_paths_3pct_v1/
      mappings/type_{input,output}_mapping.json
      scope/{input,output_nondesc,output_desc}/type_scope_<ds>.csv
      production/<direction>/<ds>/route_paths_type.csv
      type_path_manifest.json
    records/<date>_type_mapper-module-type-paths/

Rule
    A type label is `<module group>::<type key>` (commas become `|`);
    EB uses the ER family, FB the mapper/normalized FAFB family, and
    AstA1 is an other-peptidergic type. The sleep module is removed. The module group keeps the exclusive
    assignment (secretory substance, DN family, EB/FB, or module).
    Every kept bodyId is in exactly one type label. Type-level paths use
    the group-level production bounds as an inherited, disclosed scope:
    no new `Lt` discovery, and every inherited pair is marked
    `validation_cap` because the bound is the module group's, not the
    type's. Input = type -> clock; output = clock -> type. Top-1000 per
    (source type, target type) pair; >=3 synapses, type-simple, exact
    realized min_ratio_adj > 3 %.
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
GROUP_ROOT = cs.PROCESSED_RUNS / "clock_net_module_paths_3pct_v1"
ROOT = cs.PROCESSED_RUNS / "clock_net_module_type_paths_3pct_v1"
MAPPINGS = ROOT / "mappings"
RUNS = ROOT / "runs"
SCOPE = ROOT / "scope"
PRODUCTION = ROOT / "production"
LABELS = ["FAFB", "MCNS", "BANC"]
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
         "BANC": "banc_v888"}
DATASETS = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns:v1.0",
            "BANC": "banc_v888"}
INPUT_MODULES = {
    "thermo_hygro", "sensory_ascending", "visceral", "dopamine",
    "octopamine_tyramine", "serotonin", "other_peptidergic",
    "EB", "FB",
}
SECRETORY = {
    "secretory_DILP", "secretory_DH44", "secretory_DMS", "secretory_ITP",
    "secretory_CRZ", "secretory_DH31", "secretory_CAPA",
    "secretory_Hugin", "secretory_NSC_unknown",
}
INPUT_MODULES |= SECRETORY
OUTPUT_MODULES = {
    "dopamine", "octopamine_tyramine", "serotonin",
    "other_peptidergic",
    "descending_DNge", "descending_DNpe", "descending_DNg",
    "descending_DNp", "descending_DNd", "descending_DNc",
    "descending_DN_other",
}
OUTPUT_MODULES |= SECRETORY
DESCENDING = {g for g in OUTPUT_MODULES if g.startswith("descending_")}
ASKED = 3
THRESHOLD = 0.03
SCOPE_PAD = 1


def log(*a):
    print(*a, flush=True)


def group_name(row):
    if row.module == "secretory":
        return f"secretory_{row.module_label}"
    if row.module == "descending":
        return f"descending_{row.module_label}"
    return row.module


def family_name(group):
    if group.startswith("secretory_"):
        return "secretory"
    if group.startswith("descending_"):
        return "descending"
    return group


def load_catalog():
    c = pd.read_csv(CENSUS / "module_scope_all.csv", dtype={"bodyId": str})
    c = c[c["kept"].astype(bool)].copy()
    c["group"] = c.apply(group_name, axis=1)
    c["family"] = c["group"].map(family_name)
    key_col = "type_key" if "type_key" in c.columns else "canonical_key"
    key = c[key_col].astype(str).str.replace(",", "|", regex=False)
    c["type_label"] = c["group"] + "::" + key
    if c.duplicated(["dataset", "bodyId"]).any():
        cs.fail("a bodyId is in more than one type label")
    cat = (c.groupby(["type_label", "group", "family"])
           .agg(native_types=("native_type", lambda s: ";".join(
                    sorted(set(s)))),
                canonical_key=("canonical_key", "first"),
                type_key=("type_key", "first"),
                n_FAFB=("dataset", lambda s: int((s == "FAFB").sum())),
                n_MCNS=("dataset", lambda s: int((s == "MCNS").sum())),
                n_BANC=("dataset", lambda s: int((s == "BANC").sum())))
           .reset_index())
    cat["support"] = (cat[["n_FAFB", "n_MCNS", "n_BANC"]] > 0).sum(axis=1)
    return c, cat


def clock_mapping():
    d = json.loads(cs.LABEL_MAP.read_text())
    return d["source_mapping"]


def type_mapping(c, direction):
    labels = sorted(c["type_label"].unique())
    gm = {"custom_label": labels}
    for lab in LABELS:
        gm[DATASETS[lab]] = [
            sorted(c.loc[(c.type_label == t) & (c.dataset == lab), "bodyId"]
                   .astype(str)) for t in labels]
    payload = {
        "format": "drocat_custom_groups/v1",
        "groups_meta": {
            "origin": "analysis/105_module_type_paths.py",
            "basis": "module group::canonical type labels; every kept "
                     "module bodyId appears once",
            "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        },
    }
    clock = clock_mapping()
    if direction == "input":
        payload["source_mapping"] = gm
        payload["target_mapping"] = clock
    else:
        payload["source_mapping"] = clock
        payload["target_mapping"] = gm
    MAPPINGS.mkdir(parents=True, exist_ok=True)
    path = MAPPINGS / f"type_{direction}_mapping.json"
    path.write_text(json.dumps(payload, indent=2) + "\n")
    return path


def subset_groups(direction):
    if direction == "input":
        return INPUT_MODULES
    if direction == "output_nondesc":
        return OUTPUT_MODULES - DESCENDING
    return DESCENDING


def present_types(c, direction, lab):
    c = c[c.dataset == lab]
    groups = subset_groups(direction)
    c = c[c.group.isin(groups)]
    return sorted(c["type_label"].unique())


def selected(direction, c, lab):
    types = present_types(c, direction, lab)
    if direction == "input":
        return types, list(cs.CLOCK_TYPES)
    return list(cs.CLOCK_TYPES), types


def write_parameters(path, lab, source, target, mapping, scope_table,
                     direction):
    lines = [
        f"dataset: {DATASETS[lab]}",
        f"source neurons: {list(source)!r}",
        f"target neurons: {list(target)!r}",
        "min synapse number: 3",
        "max interlayer: 3",
        "path_mode: all",
        "type_pruned: True",
        "type prune basis: ratio_adj",
        f"type min ratio adj: {THRESHOLD}",
        "type min synapse: 0",
        "type min wmax: 0",
        "type top k: 1000",
        "type revisit policy: simple",
        "per pair scope: True",
        "scope lt mode: external",
        f"scope pad: {SCOPE_PAD}",
        "scope hard cap: 0",
        "scope discovery cap: 8",
        f"scope table: {scope_table}",
        f"custom mapping file: {mapping}",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")
    return path


def build_scope(c, cat, direction, lab):
    base = "input" if direction == "input" else "output"
    group_scope = pd.read_csv(
        GROUP_ROOT / "scope" / base / f"scope_common_{SAFES[lab]}.csv")
    if direction == "input":
        group_scope = group_scope.set_index(["source_type", "target_type"])
    else:
        group_scope = group_scope.set_index(["source_type", "target_type"])
    source, target = selected(direction, c, lab)
    rows = []
    for s in source:
        for t in target:
            if direction == "input":
                gt = c.loc[c.type_label == s, "group"].iloc[0]
                gkey = (gt, t)
            else:
                gt = c.loc[c.type_label == t, "group"].iloc[0]
                gkey = (s, gt)
            if gkey not in group_scope.index:
                lt = None
                bound = None
                status = "no_path"
            else:
                rec = group_scope.loc[gkey]
                if pd.isna(rec["Lt"]) or pd.isna(rec["max_hops"]):
                    lt = None
                    bound = None
                    status = "no_path"
                else:
                    lt = int(rec["Lt"])
                    bound = int(rec["max_hops"])
                    status = "validation_cap"
            rows.append({
                "source_type": s, "target_type": t,
                "Lt": lt, "max_hops": bound, "status": status,
                "asked": ASKED, "threshold": THRESHOLD,
                "scope_pad": SCOPE_PAD, "scope_hard_cap": 0,
                "scope_mode": "per_pair_shortest_plus_2",
                "scope_lt": "inherited_group_scope",
                "revisit_policy": "simple",
                "clock_relay_mode": ("all" if direction == "input"
                                     else "off"),
            })
    out = SCOPE / direction / f"type_scope_{SAFES[lab]}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows, columns=[
        "source_type", "target_type", "Lt", "max_hops", "status", "asked",
        "threshold", "scope_pad", "scope_hard_cap", "scope_mode",
        "scope_lt", "revisit_policy", "clock_relay_mode"])
    df.to_csv(out, index=False)
    return out, len(df), int((df.status == "no_path").sum())


def run_cli(run_dir, out_dir, direction, scope_table):
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable, str(be.SCRIPTS / "CorridorDeepDive.py"),
        str(run_dir), "--out", str(out_dir),
        "--type-pruned", "--per-pair-scope",
        "--type-revisit-policy", "simple",
        "--type-min-ratio-adj", repr(float(THRESHOLD)),
        "--type-walk-cap", "50000000",
        "--scope-lt-mode", "external",
        "--scope-table", str(scope_table),
        "--type-top-k", "1000",
        "--scope-pad", str(SCOPE_PAD),
        "--scope-hard-cap", "0",
        "--time-budget", "0",
        "--trigger", f"module-type-{direction}",
    ]
    if direction == "input":
        cmd.append("--allow-clock-relays")
    log("[105] " + " ".join(cmd))
    proc = subprocess.run(cmd, cwd=be.DROCAT, text=True,
                          capture_output=True)
    log_path = out_dir / "run.log"
    with open(log_path, "w") as fh:
        fh.write(proc.stdout)
        if proc.stderr:
            fh.write("\n--- stderr ---\n" + proc.stderr)
    if proc.returncode != 0:
        cs.fail(f"type-level run failed ({proc.returncode}); see {log_path}")


def gate(c, direction):
    rows = []
    for lab in LABELS:
        source, target = selected(direction, c, lab)
        if not source or not target:
            continue
        p = PRODUCTION / direction / SAFES[lab] / "route_paths_type.csv"
        if not p.is_file():
            cs.fail(f"type-level path table missing: {p}")
        d = pd.read_csv(p, dtype={"path": str})
        src = d.path.str.split("->").str[0]
        tgt = d.path.str.split("->").str[-1]
        source, target = selected(direction, c, lab)
        if direction == "input":
            if set(tgt) - set(cs.CLOCK_TYPES):
                cs.fail(f"{lab}: non-clock type-level target")
            if set(src) - set(source):
                cs.fail(f"{lab}: unknown type-level source")
        else:
            if set(src) - set(cs.CLOCK_TYPES):
                cs.fail(f"{lab}: non-clock type-level source")
            if set(tgt) - set(target):
                cs.fail(f"{lab}: unknown type-level target")
        if (d.min_ratio_adj <= THRESHOLD).any():
            cs.fail(f"{lab}: type-level path fails the >{THRESHOLD*100:g}% gate")
        pairs = d.groupby([src, tgt]).size()
        rows.append({
            "direction": direction, "dataset": lab, "paths": len(d),
            "pairs_reached": len(pairs), "pairs_planned":
            len(source) * len(target),
            "type_labels_source": len(source),
            "type_labels_target": len(target),
            "min_ratio_adj_min": float(d.min_ratio_adj.min()),
            "drocat_head": be.provenance()["drocat_sha"],
        })
    return pd.DataFrame(rows)


def configure(threshold, group_root, root):
    global THRESHOLD, GROUP_ROOT, ROOT, MAPPINGS, RUNS, SCOPE, PRODUCTION
    THRESHOLD = float(threshold)
    GROUP_ROOT = Path(group_root).resolve()
    ROOT = Path(root).resolve()
    MAPPINGS = ROOT / "mappings"
    RUNS = ROOT / "runs"
    SCOPE = ROOT / "scope"
    PRODUCTION = ROOT / "production"


def main():
    ap = argparse.ArgumentParser(description="105 type-level module paths")
    ap.add_argument("--threshold", type=float, default=0.03)
    ap.add_argument("--group-root", default=str(GROUP_ROOT))
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--stage", default="all",
                    choices=["mappings", "scope", "produce", "gate", "all"])
    ap.add_argument("--direction", default="both",
                    choices=["input", "output_nondesc", "output_desc",
                             "both"])
    ap.add_argument("--modules", default="",
                    help="comma-separated module/group filter (testing or "
                         "staged runs)")
    args = ap.parse_args()
    configure(args.threshold, args.group_root, args.root)
    dirs = (("input", "output_nondesc", "output_desc")
            if args.direction == "both" else (args.direction,))
    log(f"[105] type-level module paths — {datetime.now():%Y-%m-%d %H:%M:%S}")
    c, cat = load_catalog()
    if args.modules:
        wanted = {x.strip() for x in args.modules.split(",") if x.strip()}
        c = c[c["group"].isin(wanted) | c["family"].isin(wanted)].copy()
        cat = cat[cat["group"].isin(wanted) | cat["family"].isin(wanted)]
    ROOT.mkdir(parents=True, exist_ok=True)
    cat.to_csv(ROOT / "type_catalog.csv", index=False)
    log(f"[105] type labels {cat.type_label.nunique()}; "
        f"bodyIds {len(c):,}; groups {cat.group.nunique()}")
    maps = {"input": type_mapping(c, "input"),
            "output": type_mapping(c, "output")}
    for d in dirs:
        base = "input" if d == "input" else "output"
        for lab in LABELS:
            source, target = selected(d, c, lab)
            if not source or not target:
                log(f"[105] {d}/{lab}: no type labels; skipped")
                continue
            scope, n, no_path = build_scope(c, cat, d, lab)
            run_dir = RUNS / d / SAFES[lab] / "produce"
            write_parameters(run_dir / "parameters.txt", lab, source,
                             target, maps[base], scope, d)
            log(f"[105] {d}/{lab}: {len(source)} x {len(target)} pairs, "
                f"scope {n} rows, no_path {no_path}")
    if args.stage in ("produce", "all"):
        for d in dirs:
            for lab in LABELS:
                source, target = selected(d, c, lab)
                if not source or not target:
                    continue
                run_dir = RUNS / d / SAFES[lab] / "produce"
                out_dir = PRODUCTION / d / SAFES[lab]
                if (out_dir / "route_paths_type.csv").is_file():
                    log(f"[105] skip {d}/{lab}: exists")
                    continue
                scope_table = SCOPE / d / f"type_scope_{SAFES[lab]}.csv"
                run_cli(run_dir, out_dir, d, scope_table)
    if args.stage in ("gate", "all"):
        all_gate = []
        for d in dirs:
            g = gate(c, d)
            g.to_csv(ROOT / f"gate_{d}.csv", index=False)
            log(g.to_string(index=False))
            all_gate.append(g)
        rec = cs.write_record(
            f"{be.PRODUCER}-module-type-paths",
            {
                "script": "analysis/105_module_type_paths.py",
                "operation": "type-level module paths with inherited group scope",
                "drocat_head": be.provenance()["drocat_sha"],
                "inputs": str(CENSUS.relative_to(be.PROJECT)),
                "outputs": str(ROOT.relative_to(be.PROJECT)),
                "gate": [r for g in all_gate for r in g.to_dict("records")],
                "scope": "inherited group-level max_hops; every pair is "
                         "validation_cap, not a type-specific Lt discovery",
            },
            record_md_lines=[
                f"# 105 — type-level module paths  ({datetime.now():%Y-%m-%d})",
                "",
                "**Question.** Label every kept module neuron by its",
                "type-mapper-resolved type, grouped by module, and find",
                "type-level paths to/from the clock.",
                "",
                "**Rule.** Type label = `<module group>::<canonical key>`.",
                "The group-level production bounds are inherited, so every",
                "pair is `validation_cap` (no type-specific discovery).",
                "Top-1000 per type pair, >=3 synapses, type-simple, exact",
                "realized min_ratio_adj > 3 %.",
                "",
                "**Outputs.** `type_catalog.csv`, `mappings/type_*_mapping.json`,",
                "`scope/*/type_scope_*.csv`, `production/*/*/route_paths_type.csv`,",
                "`gate_*.csv`.",
            ])
        log(f"[105] record: {rec}")
    log("[105] DONE")


if __name__ == "__main__":
    main()
