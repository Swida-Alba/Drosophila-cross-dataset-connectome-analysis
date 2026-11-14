#!/usr/bin/env python
"""190 - typed-lane multi-hop MCNS clock -> BANC-supported leg-MN-driving DN paths.

Question
    The direct-edge scan in `189` left the clock -> BANC-supported
    leg-MN-driving DN link unresolved. This run uses DROCAT's typed lane
    (type-pruned, strongest-first top-k, per-pair scope) to find multi-hop
    MCNS paths from the 32 clock labels to the exact DN types that have
    BANC-supported leg-motor outputs, then joins each path to the MCNS
    DN -> leg-MN table and the BANC DN -> MN support.

Inputs
    data/clock-paths-32types/aMe12-masking/leg-circuit/tables/
      02_mcns_dn_leg_mn.csv, 03_banc_supported_dn_leg_by_family.csv,
      06_family_candidates.csv
    data/clock-paths-32types/modules/census/module_scope_descending.csv
    data/clock_validated_32types/LabelMapper_clock_32types_FAFB-MCNS-BANC.json
    DROCAT cache/male-cns_v1_0/connections.parquet
    DROCAT datasets/male-cns_v1_0/male-cns_v1_0_allneurons_neuron_df.parquet

Outputs
    data/processed/clock_network_32types_paths/clock_to_legDN_typed_v1/
      MCNS/{run,discovery,production}/
    data/clock-paths-32types/aMe12-masking/leg-circuit/typed-multihop/
      README.md, manifest.json
      tables/01_typed_paths.csv
      tables/02_typed_clock_DN_summary.csv
      tables/03_typed_clock_DN_legMN.csv
      tables/04_typed_top_chains.csv
    records/2026-11-02_type_mapper-ame12-typed-multihop-leg/

Rule
    Typed lane only: type-pruned, strongest-first per-pair top-k, per-pair
    scope (Lt + 2, hard cap 14), simple revisit, exact realized
    min_ratio_adj > 1 %, >=3 synapses, no full-scope second round. No
    direct-edge substitution. NT signs: E = ACh/Glut, I = GABA/Hist,
    M = DA/Ser/Oct/Tyr, U = unknown. BANC support is the DN -> MN support
    already stored in `189`; the clock -> DN path is MCNS multi-hop, not a
    BANC path run.
"""
from __future__ import annotations

import argparse
import ast
import importlib.util
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()

ROOT = be.PROJECT
LEG = ROOT / "data" / "clock-paths-32types" / "aMe12-masking" / "leg-circuit"
TABLES = LEG / "tables"
OUT = LEG / "typed-multihop"
OUT_TABLES = OUT / "tables"
TYPED_ROOT = be.PROCESSED / "clock_network_32types_paths" / "clock_to_legDN_typed_v1"
RUN = TYPED_ROOT / "MCNS" / "run"
DISCOVERY = TYPED_ROOT / "MCNS" / "discovery"
PRODUCTION = TYPED_ROOT / "MCNS" / "production"
FULL = TYPED_ROOT / "MCNS" / "summary"
RECORD = be.new_record("type_mapper-ame12-typed-multihop-leg")

LABEL_MAP = ROOT / "data" / "clock_validated_32types" / \
    "LabelMapper_clock_32types_FAFB-MCNS-BANC.json"
CENSUS = ROOT / "data" / "clock-paths-32types" / "modules" / "census" / \
    "module_scope_descending.csv"
CLI = be.SCRIPTS / "CorridorDeepDive.py"
CONNECTIONS = be.CACHE / "male-cns_v1_0" / "connections.parquet"
NEURON_TABLE = be.DATASETS / "male-cns_v1_0" / \
    "male-cns_v1_0_allneurons_neuron_df.csv"

E_NT = {"acetylcholine", "glutamate"}
I_NT = {"gaba", "histamine"}
M_NT = {"dopamine", "serotonin", "octopamine", "tyramine"}
U_NT = {"", "unknown", "mixed", "unclear", "nan", "none", "<na>"}


def log(*a):
    print("[190]", *a, flush=True)


def clock_map():
    j = json.load(open(LABEL_MAP, encoding="utf-8"))
    labels = j["source_mapping"]["custom_label"]
    ids = j["source_mapping"]["male-cns:v1.0"]
    return {lab: [str(i) for i in row] for lab, row in zip(labels, ids)}


def target_set(top_n: int):
    c = pd.read_csv(TABLES / "06_family_candidates.csv", dtype=str)
    c["banc_weight"] = pd.to_numeric(c.banc_weight, errors="coerce").fillna(0)
    c["mcns_weight"] = pd.to_numeric(c.mcns_weight, errors="coerce").fillna(0)
    top = c.sort_values(["banc_weight", "mcns_weight"],
                        ascending=False).head(top_n)
    targets = list(dict.fromkeys(list(top.dn_type) + [
        "DNp25", "DNp48", "DNpe033", "DNpe048"]))
    census = pd.read_csv(CENSUS, dtype=str)
    census = census[(census.kept == "True") & (census.dataset == "MCNS")]
    present = set(census.type_key)
    return [t for t in targets if t in present]


def target_bodyids(targets):
    c = pd.read_csv(CENSUS, dtype=str)
    c = c[(c.kept == "True") & (c.dataset == "MCNS")]
    out = {}
    for t in targets:
        ids = sorted(set(c.loc[c.type_key == t, "bodyId"].astype(str)))
        if ids:
            out[t] = ids
    return out


def write_mapping(clock, targets, tids):
    labels = list(clock) + list(targets)
    rows = [clock[k] for k in clock] + [tids[k] for k in targets]
    payload = {
        "format": "drocat_custom_groups/v1",
        "groups_meta": {
            "origin": "analysis/190_ame12_typed_multihop_to_leg.py",
            "basis": "32 clock labels as sources + BANC-supported leg-MN-driving DN types as targets",
            "dataset": "male-cns:v1.0",
            "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        },
        "source_mapping": {"custom_label": labels, "male-cns:v1.0": rows},
        "target_mapping": {"custom_label": labels, "male-cns:v1.0": rows},
    }
    RUN.mkdir(parents=True, exist_ok=True)
    path = RUN / "mapping.json"
    path.write_text(json.dumps(payload, indent=2) + "\n")
    return path


def write_params(mapping, clock, targets, phase, top_k):
    lines = [
        "dataset: male-cns:v1.0",
        f"source neurons: {list(clock)!r}",
        f"target neurons: {list(targets)!r}",
        "min synapse number: 3",
        "max interlayer: 8",
        "path_mode: all",
        "type_pruned: True",
        "type prune basis: ratio_adj",
        "type min ratio adj: 0.01",
        "type min synapse: 0",
        "type min wmax: 0",
        f"type top k: {1 if phase == 'discover' else top_k}",
        "type revisit policy: simple",
        "type walk cap: 50000000",
        "per pair scope: True",
        f"scope lt mode: {'discover' if phase == 'discover' else 'external'}",
        "scope pad: 2",
        "scope hard cap: 14",
        "scope discovery cap: 10",
        f"custom mapping file: {mapping}",
    ]
    if phase != "discover":
        lines.append(f"scope table: {DISCOVERY / 'scope_table.csv'}")
    RUN.mkdir(parents=True, exist_ok=True)
    (RUN / "parameters.txt").write_text("\n".join(lines) + "\n")


def run_phase(phase, top_k):
    out = DISCOVERY if phase == "discover" else PRODUCTION
    out.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable, str(CLI), str(RUN),
        "--connections", str(CONNECTIONS),
        "--neuron-table", str(NEURON_TABLE),
        "--out", str(out),
        "--type-pruned", "--per-pair-scope",
        "--type-revisit-policy", "simple",
        "--type-min-ratio-adj", "0.01",
        "--type-top-k", str(1 if phase == "discover" else top_k),
        "--type-walk-cap", "50000000",
        "--scope-pad", "2",
        "--scope-hard-cap", "14",
        "--scope-discovery-cap", "10",
        "--time-budget", "1800" if phase == "discover" else "3600",
        "--asked", "1",
        "--no-full-scope",
        "--trigger", f"clock-to-legDN-typed-{phase}",
        "--quiet",
    ]
    if phase == "discover":
        cmd += ["--scope-lt-mode", "discover"]
    else:
        cmd += ["--scope-lt-mode", "external",
                "--scope-table", str(DISCOVERY / "scope_table.csv")]
    log("run:", " ".join(cmd))
    p = subprocess.run(cmd, cwd=be.DROCAT, text=True, capture_output=True)
    (out / "run.log").write_text(
        p.stdout + ("\n--- stderr ---\n" + p.stderr if p.stderr else ""))
    if p.returncode != 0:
        raise SystemExit(f"typed lane failed {p.returncode}: {out}/run.log")


def parse_paths():
    f = PRODUCTION / "route_paths_type.csv"
    d = pd.read_csv(f, dtype=str)
    if d.empty:
        return d
    d["n_hops"] = pd.to_numeric(d.length, errors="coerce")
    d["min_ratio_adj"] = pd.to_numeric(d.min_ratio_adj, errors="coerce")
    d["source_clock"] = d.path.str.split("->").str[0]
    d["target_dn"] = d.path.str.split("->").str[-1]
    d["multihop"] = d.n_hops > 1
    signs = []
    for x in d.nt_types:
        try:
            vals = ast.literal_eval(str(x))
        except (ValueError, SyntaxError):
            vals = []
        signs.append([str(v).strip().lower() for v in vals])
    d["signs"] = signs
    d["n_E"] = [sum(v in E_NT for v in s) for s in signs]
    d["n_I"] = [sum(v in I_NT for v in s) for s in signs]
    d["n_M"] = [sum(v in M_NT for v in s) for s in signs]
    d["n_U"] = [sum(v in U_NT for v in s) for s in signs]
    d["strict_all_E"] = [(nE > 0 and nI == 0 and nM == 0 and nU == 0)
                         for nE, nI, nM, nU in zip(d.n_E, d.n_I, d.n_M, d.n_U)]
    d["E_compatible"] = [(nE > 0 and nI == 0 and nM == 0)
                         for nE, nI, nM in zip(d.n_E, d.n_I, d.n_M)]
    d["mixed_E_I"] = [(nE > 0 and nI > 0) for nE, nI in zip(d.n_E, d.n_I)]
    return d


def load_mn():
    m = pd.read_csv(TABLES / "02_mcns_dn_leg_mn.csv", dtype=str)
    m["weight"] = pd.to_numeric(m.weight, errors="coerce").fillna(0)
    m["banc_weight"] = pd.to_numeric(m.banc_weight, errors="coerce")
    m["banc_supported"] = m.banc_supported.astype(str).str.lower() == "true"
    g = (m.groupby(["dn_type", "mn_type"], as_index=False)
         .agg(mcns_weight=("weight", "sum"),
              banc_supported=("banc_supported", "max"),
              banc_weight=("banc_weight", "max"),
              n_bodyid_pairs=("weight", "size")))
    return g


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top-n", type=int, default=10,
                    help="top BANC-supported DN targets by BANC weight")
    ap.add_argument("--top-k", type=int, default=100,
                    help="typed-lane strongest paths per clock-target pair")
    ap.add_argument("--skip-run", action="store_true")
    args = ap.parse_args()

    OUT_TABLES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    be.preserve_prior_manifest(RECORD)
    clock = clock_map()
    targets = target_set(args.top_n)
    tids = target_bodyids(targets)
    targets = [t for t in targets if t in tids]
    log(f"clock labels {len(clock)} · targets {len(targets)}")
    mapping = write_mapping(clock, targets, tids)
    if not args.skip_run:
        write_params(mapping, clock, targets, "discover", args.top_k)
        run_phase("discover", args.top_k)
        write_params(mapping, clock, targets, "production", args.top_k)
        run_phase("production", args.top_k)

    paths = parse_paths()
    mn = load_mn()
    # Join every typed clock->DN path to the MCNS DN->leg-MN targets.
    join = paths.merge(mn, left_on="target_dn", right_on="dn_type",
                       how="left")
    join = join[join.mn_type.notna()].copy()
    join["banc_dn_mn"] = join.banc_supported.fillna(False)
    FULL.mkdir(parents=True, exist_ok=True)
    join.to_csv(FULL / "01_typed_paths_path_legMN.csv", index=False)
    top_paths = join.sort_values(
        ["banc_dn_mn", "strict_all_E", "min_ratio_adj"],
        ascending=False).head(200)
    top_paths.to_csv(OUT_TABLES / "01_typed_paths_top200.csv", index=False)

    summary = (paths.groupby(["source_clock", "target_dn"], as_index=False)
               .agg(paths=("path", "size"),
                    min_hops=("n_hops", "min"),
                    max_hops=("n_hops", "max"),
                    strict_all_E=("strict_all_E", "sum"),
                    E_compatible=("E_compatible", "sum"),
                    mixed_E_I=("mixed_E_I", "sum"),
                    best_min_ratio_adj=("min_ratio_adj", "max")))
    summary.to_csv(OUT_TABLES / "02_typed_clock_DN_summary.csv", index=False)

    chains = (join.groupby(["source_clock", "target_dn", "mn_type"],
                           as_index=False)
              .agg(paths=("path", "size"),
                   min_hops=("n_hops", "min"),
                   max_hops=("n_hops", "max"),
                   strict_all_E=("strict_all_E", "sum"),
                   E_compatible=("E_compatible", "sum"),
                   mcns_weight=("mcns_weight", "first"),
                   banc_dn_mn=("banc_dn_mn", "max"),
                   banc_weight=("banc_weight", "max"),
                   example_path=("path", "first")))
    chains.to_csv(FULL / "03_typed_clock_DN_legMN.csv", index=False)
    top = chains.sort_values(["banc_dn_mn", "E_compatible", "paths"],
                             ascending=False).head(50)
    top.to_csv(OUT_TABLES / "04_typed_top_chains.csv", index=False)
    chains.sort_values(["banc_dn_mn", "strict_all_E", "E_compatible", "paths"],
                       ascending=False).head(200).to_csv(
        OUT_TABLES / "03_typed_clock_DN_legMN_top200.csv", index=False)

    manifest = dict(
        script="analysis/190_ame12_typed_multihop_to_leg.py",
        written_at=datetime.now().isoformat(timespec="seconds"),
        dataset="male-cns:v1.0",
        clock_labels=len(clock),
        targets=targets,
        top_k=args.top_k,
        typed_paths=int(len(paths)),
        unique_paths=int(paths.path.nunique()) if not paths.empty else 0,
        unique_paths_with_legMN=int(join.path.nunique()) if not join.empty else 0,
        multihop_paths=int(paths.multihop.sum()) if not paths.empty else 0,
        strict_all_E=int(paths.strict_all_E.sum()) if not paths.empty else 0,
        unique_strict_all_E=int(paths[paths.strict_all_E].path.nunique()) if not paths.empty else 0,
        E_compatible=int(paths.E_compatible.sum()) if not paths.empty else 0,
        path_legMN_rows=int(len(join)),
        unique_banc_supported_paths=int(join[join.banc_dn_mn].path.nunique()) if not join.empty else 0,
        chains=int(len(chains)),
        banc_supported_chains=int(chains.banc_dn_mn.sum()) if not chains.empty else 0,
        record=str(RECORD.relative_to(ROOT)),
    )
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (RECORD / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(RECORD)
    log(manifest)
    log("wrote", OUT)


if __name__ == "__main__":
    main()
