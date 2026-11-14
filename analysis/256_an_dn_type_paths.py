#!/usr/bin/env python
"""256 — AN / DN native-type → clock paths at 1 %.

Question
    Which native AN and DN types reach each of the 32 clock types under the
    same all-ACh rule as the module-type heatmap?

Rule
    The AN and descending lanes are group-level (`AN`, seven `descending_*`
    families), so type-level paths need a new production. Every group neuron
    is labelled `<group>::<canonical key>` (the type-mapper target is
    `male-cns:v1.0`), and only labels whose key exists in both FAFB and MCNS
    are run, because the heatmap is an exact shared lane. The group-level 1 %
    scope bounds are inherited pair by pair (`validation_cap`, no new
    discovery): `CorridorDeepDive` runs type-pruned paths at >=3 synapses,
    exact realized min_ratio_adj > 1 %, top-1000 per pair, clock relays
    allowed.

    Shared = exact FAFB+MCNS path strings; `shared_min_ratio_adj` is
    min(FAFB, MCNS), `shared_min_weight` is min(FAFB, MCNS). A path is
    all-ACh when every non-clock hop is FAFB+MCNS consensus acetylcholine.
    Paths are truncated at the first clock and deduplicated; a boundary
    cell's `n_full_paths` sums the full paths behind it, its ratio is
    full-path weighted, and its bottleneck is the minimum over full paths
    (never summed). Labels with no all-ACh boundary path are dropped — the
    heatmap shows in-path types only.

Outputs
    data/processed/clock_network_32types_paths/
      clock_net_module_type_paths_1pct_andn_input_v1/
        type_catalog.csv
        mappings/type_input_mapping.json
        scope/input/type_scope_<safe>.csv
        runs/input/<safe>/produce/parameters.txt
        production/input/<safe>/route_paths_type.csv
        gate_input.csv
    data/clock-paths-32types/module-summary/an-dn-type-paths/
        tables/shared_type_paths.csv
        tables/type_pair_metrics.csv
        tables/type_summary.csv
        README.md
    records/<date>_type_mapper-an-dn-type-paths/{record.md,
        run_manifest.json, provenance.json}

Datasets
    flywire_FAFB_v783, male-cns_v1_0, banc_v888 (BANC is diagnostic support
    only and never enters the shared metrics).
"""
from __future__ import annotations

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
import _clock_paths_32types_support as cs32  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
from comparison.type_resolver import (  # noqa: E402
    canonical_merge_key, get_mapper_snapshot)

PROC = cs32.PROCESSED_RUNS
AN_ROOT = PROC / "clock_net_module_paths_AN_1pct_v1"
DN_ROOT = PROC / "clock_net_module_paths_descending_input_1pct_v1"
ROOT = PROC / "clock_net_module_type_paths_1pct_andn_input_v1"
MAPPINGS, RUNS, SCOPE, PRODUCTION = (
    ROOT / "mappings", ROOT / "runs", ROOT / "scope", ROOT / "production")
OUT = cs32.CLOCK_PATHS / "module-summary" / "an-dn-type-paths"
TABLES = OUT / "tables"

LANES = [("AN", AN_ROOT, None)]
LANES += [("DN", DN_ROOT, "descending_")]
DATASETS = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns:v1.0",
            "BANC": "banc_v888"}
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
         "BANC": "banc_v888"}
LABELS = ["FAFB", "MCNS", "BANC"]
MAPPING_TARGET = "male-cns:v1.0"
UNKNOWN_TYPES = {"", "unknown", "nan", "none", "na", "n/a", "unclear"}
CLOCKS = list(cs32.CLOCK_TYPES)
CLOCK_SET = frozenset(CLOCKS)
THRESHOLD = 0.01
SCOPE_PAD = 1
ASKED = 3
GROUPS = ("AN", "descending_DN_other", "descending_DNc", "descending_DNd",
          "descending_DNg", "descending_DNge", "descending_DNp",
          "descending_DNpe")


def log(*a):
    print("[256]", *a, flush=True)


def fail(msg):
    raise SystemExit(f"[256] {msg}")


def load_index(lab):
    d = pd.read_parquet(be.NEURON_INDEXES / SAFES[lab] / "neuron_index.parquet")
    d["bodyId"] = d["bodyId"].astype(str)
    d["type"] = d["type"].where(d["type"].notna()).astype(str).str.strip()
    return d.set_index("bodyId")["type"].to_dict()


def catalog(mapper):
    """One row per group neuron with its mapper canonical key."""
    frames = {lab: load_index(lab) for lab in LABELS}
    rows = []
    for lane, root, prefix in LANES:
        src = json.loads(
            (root / "mappings" / "module_input_mapping.json").read_text())
        sm = src["source_mapping"]
        groups = list(sm["custom_label"])
        for i, group in enumerate(groups):
            if prefix is not None and not group.startswith(prefix):
                continue
            if group not in GROUPS:
                continue
            for lab in LABELS:
                cache = {}
                ids = [str(x) for x in sm[DATASETS[lab]][i]]
                for body in ids:
                    native = frames[lab].get(body)
                    if not native:
                        continue
                    mk = canonical_merge_key(
                        mapper, native, DATASETS[lab], MAPPING_TARGET,
                        cache=cache)
                    key = str(mk.key).strip()
                    if key.lower() in UNKNOWN_TYPES:
                        continue
                    rows.append({
                        "dataset": lab, "bodyId": body, "group": group,
                        "lane": lane, "native_type": native,
                        "key": key, "label": f"{group}::{key}",
                        "mapping_status": str(mk.status).strip(),
                    })
    cat = pd.DataFrame(rows)
    if cat.empty:
        fail("no typed group neurons")
    present = (cat.groupby(["label", "dataset"]).size()
                  .unstack(fill_value=0))
    for lab in ("FAFB", "MCNS"):
        if lab not in present.columns:
            fail(f"no {lab} neurons")
    keep = present.index[(present["FAFB"] > 0) & (present["MCNS"] > 0)]
    cat = cat[cat.label.isin(keep)].copy()
    dup = cat.groupby("label").group.nunique()
    if int((dup > 1).any()):
        fail(f"label in more than one group: {dup[dup > 1].index.tolist()}")
    bare = cat.drop_duplicates("label")
    clash = bare.groupby("key").label.nunique()
    if int((clash > 1).any()):
        fail(f"bare key in more than one label: {clash[clash > 1].index.tolist()}")
    cat["module"] = cat.lane.map({"AN": "AN", "DN": "DN"})
    cat["module_family"] = cat.group
    return cat


def type_catalog(cat):
    rows = []
    for label, sub in cat.groupby("label", sort=True):
        counts = sub.groupby("dataset").bodyId.nunique().to_dict()
        rows.append({
            "label": label,
            "module": sub.module.iloc[0],
            "module_family": sub.group.iloc[0],
            "key": sub.key.iloc[0],
            "native_types": ";".join(sorted(set(sub.native_type))),
            "mapping_statuses": ";".join(sorted(set(sub.mapping_status))),
            "n_FAFB": int(counts.get("FAFB", 0)),
            "n_MCNS": int(counts.get("MCNS", 0)),
            "n_BANC": int(counts.get("BANC", 0)),
        })
    return pd.DataFrame(rows)


def source_mapping(cat, labels):
    gm = {"custom_label": labels}
    for lab in LABELS:
        gm[DATASETS[lab]] = [
            sorted(cat.loc[(cat.label == labem) & (cat.dataset == lab),
                           "bodyId"].astype(str))
            for labem in labels]
    return gm


def clock_mapping():
    d = json.loads(cs32.LABEL_MAP.read_text(encoding="utf-8"))
    if str(d.get("format")) != "drocat_custom_groups/v1":
        fail(f"{cs32.LABEL_MAP.name}: unexpected format")
    return d["source_mapping"]


def write_mapping(cat, labels):
    MAPPINGS.mkdir(parents=True, exist_ok=True)
    payload = {
        "format": "drocat_custom_groups/v1",
        "groups_meta": {
            "origin": "analysis/256_an_dn_type_paths.py",
            "basis": "AN and seven descending_* group neurons labelled "
                     "<group>::<mapper canonical key>; only FAFB+MCNS "
                     "shared keys are kept",
            "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        },
        "source_mapping": source_mapping(cat, labels),
        "target_mapping": clock_mapping(),
    }
    path = MAPPINGS / "type_input_mapping.json"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def load_group_scopes(lab):
    frames = []
    for root in (AN_ROOT, DN_ROOT):
        p = root / "scope" / "input" / f"scope_common_{SAFES[lab]}.csv"
        if not p.is_file():
            fail(f"missing group scope: {p}")
        d = pd.read_csv(p)
        d["lane_root"] = str(root)
        frames.append(d)
    d = pd.concat(frames, ignore_index=True)
    return d.set_index(["source_type", "target_type"])


def build_scope(cat, labels, lab):
    group_scope = load_group_scopes(lab)
    family = cat.drop_duplicates("label").set_index("label")["group"].to_dict()
    rows = []
    for labem in labels:
        group = family[labem]
        for clock in CLOCKS:
            key = (group, clock)
            if key not in group_scope.index:
                lt, bound, status = None, None, "no_path"
            else:
                rec = group_scope.loc[key]
                if pd.isna(rec["Lt"]) or pd.isna(rec["max_hops"]):
                    lt, bound, status = None, None, "no_path"
                else:
                    lt, bound = int(rec["Lt"]), int(rec["max_hops"])
                    status = "validation_cap"
            rows.append({
                "source_type": labem, "target_type": clock,
                "Lt": lt, "max_hops": bound, "status": status,
                "asked": ASKED, "threshold": THRESHOLD,
                "scope_pad": SCOPE_PAD, "scope_hard_cap": 0,
                "scope_mode": "per_pair_shortest_plus_2",
                "scope_lt": "inherited_group_scope",
                "revisit_policy": "simple",
                "clock_relay_mode": "all",
            })
    out_dir = SCOPE / "input"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"type_scope_{SAFES[lab]}.csv"
    df = pd.DataFrame(rows, columns=[
        "source_type", "target_type", "Lt", "max_hops", "status", "asked",
        "threshold", "scope_pad", "scope_hard_cap", "scope_mode",
        "scope_lt", "revisit_policy", "clock_relay_mode"])
    df.to_csv(out, index=False)
    return out, len(df), int((df.status == "no_path").sum())


def write_parameters(path, lab, source, target, mapping, scope_table):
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
        f"custom mapping file: {mapping}",
        f"scope table: {scope_table}",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def run_cli(run_dir, out_dir, scope_table):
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
        "--trigger", "module-type-andn-input",
        "--allow-clock-relays",
    ]
    log("[256] " + " ".join(cmd))
    proc = subprocess.run(cmd, cwd=be.DROCAT, text=True, capture_output=True)
    run_log = out_dir / "run.log"
    with open(run_log, "w", encoding="utf-8") as fh:
        fh.write(proc.stdout)
        if proc.stderr:
            fh.write("\n--- stderr ---\n" + proc.stderr)
    if proc.returncode != 0:
        fail(f"type-level run failed ({proc.returncode}); see {run_log}")


def read_production(lab):
    p = PRODUCTION / "input" / SAFES[lab] / "route_paths_type.csv"
    if not p.is_file():
        fail(f"missing type-level production: {p}")
    return pd.read_csv(p, dtype={"path": str})


def gate(labels, lab, source):
    d = read_production(lab)
    src = d.path.str.split("->").str[0]
    tgt = d.path.str.split("->").str[-1]
    if set(tgt) - CLOCK_SET:
        fail(f"{lab}: non-clock type-level target")
    if set(src) - set(source):
        fail(f"{lab}: unknown type-level source")
    if (d.min_ratio_adj <= THRESHOLD).any():
        fail(f"{lab}: type-level path fails the >{THRESHOLD*100:g}% gate")
    return {
        "dataset": lab, "paths": len(d),
        "pairs_reached": int(d.groupby([src, tgt]).ngroups),
        "pairs_planned": len(source) * len(CLOCKS),
        "type_labels_source": len(source),
        "type_labels_target": len(CLOCKS),
        "min_ratio_adj_min": float(d.min_ratio_adj.min()),
        "drocat_head": be.provenance()["drocat_sha"],
    }


def all_excitatory(f_nts, m_nts, toks):
    if len(f_nts) != len(toks) - 1 or len(m_nts) != len(toks) - 1:
        fail(f"NT/hop length mismatch: {'->'.join(toks)}")
    keep = [i for i in range(len(f_nts)) if toks[i] not in CLOCK_SET]
    cons = [(f_nts[i] if (f_nts[i] and m_nts[i] and f_nts[i] == m_nts[i])
             else None) for i in keep]
    return bool(cons) and all(x == "acetylcholine" for x in cons)


def shared_paths():
    frames = {lab: read_production(lab) for lab in ("FAFB", "MCNS")}
    fmap = frames["FAFB"].drop_duplicates("path").set_index("path")
    mmap = frames["MCNS"].drop_duplicates("path").set_index("path")
    bpath = PRODUCTION / "input" / SAFES["BANC"] / "route_paths_type.csv"
    bmap = (pd.read_csv(bpath, dtype={"path": str})
            .drop_duplicates("path").set_index("path")
            if bpath.is_file() else pd.DataFrame(index=pd.Index([])))
    shared = sorted(set(fmap.index) & set(mmap.index))
    if not shared:
        fail("no exact FAFB+MCNS shared type-level path")
    rows = []
    for path in shared:
        toks = path.split("->")
        first = next((i for i, t in enumerate(toks) if t in CLOCK_SET), None)
        if first is None:
            fail(f"shared path reaches no clock: {path}")
        f, m = fmap.loc[path], mmap.loc[path]
        f_nts = json.loads(f["nt_types"])
        m_nts = json.loads(m["nt_types"])
        rows.append({
            "path": path,
            "label": toks[0],
            "group": toks[0].split("::")[0],
            "key": toks[0].split("::", 1)[1],
            "clock": toks[first],
            "boundary_path": "->".join(toks[:first + 1]),
            "n_hops": first,
            "shared_min_ratio_adj": min(float(f["min_ratio_adj"]),
                                        float(m["min_ratio_adj"])),
            "shared_min_weight": min(float(f["min_weight"]),
                                     float(m["min_weight"])),
            "all_excitatory": all_excitatory(f_nts, m_nts, toks),
            "BANC_path_support": path in bmap.index,
        })
    d = pd.DataFrame(rows)
    d["module"] = d.group.map({"AN": "AN"}).fillna("DN")
    return d


def aggregate(paths):
    exc = paths[paths.all_excitatory].copy()
    if exc.empty:
        fail("no all-excitatory shared type-level path")
    per_boundary = (exc.groupby(
        ["module", "group", "key", "clock", "boundary_path"], as_index=False)
        .agg(n_full_paths=("path", "size"),
             ratio_sum=("shared_min_ratio_adj", "sum"),
             bottleneck_min_synapses=("shared_min_weight", "min"),
             BANC_path_support=("BANC_path_support", "any")))
    cells = (per_boundary.groupby(
        ["module", "group", "key", "clock"], as_index=False)
        .agg(n_paths=("boundary_path", "size"),
             n_full_paths=("n_full_paths", "sum"),
             ratio_num=("ratio_sum", "sum"),
             bottleneck_min_synapses=("bottleneck_min_synapses", "min"),
             BANC_paths=("BANC_path_support", "sum")))
    cells["path_avg_min_adj_ratio"] = cells.ratio_num / cells.n_full_paths
    cells = cells.drop(columns="ratio_num")
    cells.insert(0, "direction", "input")
    cells["module_type"] = cells.key
    cells["module_family"] = cells.group
    cells["label"] = cells.group + "::" + cells.key
    return exc, per_boundary, cells


def write_readme(cat, paths, cells):
    n_labels = cat.label.nunique()
    lines = [
        "# AN / DN native-type → clock paths (1 %)",
        "",
        "Native-type expansion of the two module-level input rows: every AN and",
        "descending-group neuron is labelled `<group>::<mapper canonical key>`",
        "(target `male-cns:v1.0`), and only keys present in both FAFB and MCNS",
        "are run. Paths inherit the group's 1 % scope bounds (`validation_cap`, no",
        "new discovery), are type-pruned at >=3 synapses with exact realized",
        "min_ratio_adj > 1 % and top-1000 per pair, clock relays allowed.",
        "",
        f"Catalog: **{n_labels} labels** ({cat.group.nunique()} groups), "
        f"**{len(cat):,} labelled neurons**. "
        f"Shared exact FAFB+MCNS paths: **{len(paths):,}**, of which "
        f"**{int(paths.all_excitatory.sum()):,}** all-ACh. "
        f"Boundary cells: **{len(cells):,}** over **{cells.label.nunique()} "
        "in-path labels**; labels with no all-ACh path are not written.",
        "",
        "| module | labels | in-path labels | cells | paths | full paths |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for module, sub in cells.groupby("module"):
        labels = cat[cat.module == module].label.nunique()
        lines.append(
            f"| {module} | {labels} | {sub.label.nunique()} | {len(sub)} | "
            f"{int(sub.n_paths.sum()):,} | {int(sub.n_full_paths.sum()):,} |")
    lines += [
        "",
        "Shared metrics are `min(FAFB, MCNS)` for both the path ratio and the",
        "path bottleneck; the cell ratio is the full-path-count-weighted mean",
        "of the per-path minimum ratios and the cell bottleneck is the minimum",
        "over full paths, never a sum. BANC is diagnostic support only.",
        "",
        "Tables: `tables/shared_type_paths.csv` (path level),",
        "`tables/type_pair_metrics.csv` (one row per in-path label × clock),",
        "`tables/type_summary.csv` (one row per in-path label).",
        "",
        "Script: `analysis/256_an_dn_type_paths.py`.",
        "",
    ]
    (OUT / "README.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="256 AN/DN type-level paths")
    ap.add_argument("--stage", default="all",
                    choices=["catalog", "scope", "produce", "gate",
                             "shared", "all"])
    ap.add_argument("--datasets", default="FAFB,MCNS,BANC")
    ap.add_argument("--limit", type=int, default=0,
                    help="pilot: keep at most N labels per group")
    args = ap.parse_args()
    labs = [x.strip() for x in args.datasets.split(",") if x.strip()]
    for lab in labs:
        if lab not in LABELS:
            fail(f"unknown dataset {lab}")
    log(f"[256] AN/DN type-level paths — {datetime.now():%Y-%m-%d %H:%M:%S}")
    ROOT.mkdir(parents=True, exist_ok=True)
    snap = get_mapper_snapshot()
    if not snap.loaded:
        fail(f"type mapper unavailable: {snap.metadata()}")
    cat = catalog(snap.mapper)
    if args.limit:
        keep = []
        for _, sub in cat.drop_duplicates(["label", "group"]).groupby("group"):
            keep.extend(sorted(sub.label)[:args.limit])
        cat = cat[cat.label.isin(keep)].copy()
        log(f"[256] PILOT: {len(keep)} labels")
    type_catalog(cat).to_csv(ROOT / "type_catalog.csv", index=False)
    cat.to_csv(ROOT / "type_catalog_neurons.csv", index=False)
    labels = sorted(cat.label.unique())
    log(f"[256] labels {len(labels)}; neurons {len(cat):,}; "
        f"groups {cat.group.nunique()}")
    map_path = write_mapping(cat, labels)
    scope_tables = {}
    for lab in labs:
        present = sorted(cat.loc[cat.dataset == lab, "label"].unique())
        if not present:
            log(f"[256] {lab}: no labelled neurons; skipped")
            continue
        scope, n, no_path = build_scope(cat, present, lab)
        scope_tables[lab] = (scope, present)
        run_dir = RUNS / "input" / SAFES[lab] / "produce"
        write_parameters(run_dir / "parameters.txt", lab, present,
                         CLOCKS, map_path, scope)
        log(f"[256] {lab}: {len(present)} labels x {len(CLOCKS)} pairs; "
            f"scope {n} rows, no_path {no_path}")

    if args.stage in ("produce", "all"):
        for lab in labs:
            if lab not in scope_tables:
                continue
            out_dir = PRODUCTION / "input" / SAFES[lab]
            if (out_dir / "route_paths_type.csv").is_file() and not args.limit:
                log(f"[256] skip {lab}: production exists")
                continue
            scope, present = scope_tables[lab]
            run_dir = RUNS / "input" / SAFES[lab] / "produce"
            run_cli(run_dir, out_dir, scope)

    gates = []
    if args.stage in ("gate", "all"):
        for lab in labs:
            if lab not in scope_tables:
                continue
            scope, present = scope_tables[lab]
            gates.append(gate(labels, lab, present))
        g = pd.DataFrame(gates)
        g.to_csv(ROOT / "gate_input.csv", index=False)
        print(g.to_string(index=False))

    if args.stage in ("shared", "all"):
        TABLES.mkdir(parents=True, exist_ok=True)
        paths = shared_paths()
        exc, per_boundary, cells = aggregate(paths)
        paths.to_csv(TABLES / "shared_type_paths.csv", index=False)
        cells.to_csv(TABLES / "type_pair_metrics.csv", index=False)
        summary = (cells.groupby(["module", "module_family", "module_type"],
                                 as_index=False)
                   .agg(n_paths=("n_paths", "sum"),
                        n_full_paths=("n_full_paths", "sum"),
                        clocks=("clock", "nunique"),
                        bottleneck_min_synapses=(
                            "bottleneck_min_synapses", "min"),
                        BANC_paths=("BANC_paths", "sum")))
        summary.to_csv(TABLES / "type_summary.csv", index=False)
        write_readme(cat, paths, cells)
        log(f"[256] shared {len(paths):,} paths / {len(exc):,} all-ACh / "
            f"{len(cells):,} cells / {cells.label.nunique()} in-path labels")
        rec = cs.write_record(
            f"{be.PRODUCER}-an-dn-type-paths",
            {
                "script": "analysis/256_an_dn_type_paths.py",
                "operation": "type-level AN/DN paths with inherited group "
                             "scope, shared exact FAFB+MCNS and all-ACh cells",
                "drocat_head": be.provenance()["drocat_sha"],
                "drocat_dirty": bool(be.provenance()["drocat_dirty"]),
                "datasets": DATASETS,
                "threshold": THRESHOLD,
                "labels": int(cat.label.nunique()),
                "labelled_neurons": int(len(cat)),
                "groups": sorted(cat.group.unique()),
                "shared_paths": int(len(paths)),
                "all_excitatory_paths": int(paths.all_excitatory.sum()),
                "cells": int(len(cells)),
                "in_path_labels": int(cells.label.nunique()),
                "gate": gates,
                "rule": "inherited group Lt / max_hops (validation_cap); "
                        ">=3 synapses; exact realized min_ratio_adj > 1 %; "
                        "top-1000 per pair; clock relays allowed",
                "outputs": str(ROOT.relative_to(be.PROJECT)),
                "deliverable": str(OUT.relative_to(be.PROJECT)),
            },
            record_md_lines=[
                f"# 256 — AN / DN native-type → clock paths  ({datetime.now():%Y-%m-%d})",
                "",
                "**Question.** Which native AN and DN types reach each of the",
                "32 clock types under the module-type heatmap's all-ACh rule?",
                "",
                f"**Rule.** Every AN / descending-group neuron is labelled",
                f"`<group>::<mapper canonical key>` (target `male-cns:v1.0`);",
                f"only keys present in both FAFB and MCNS are run. The group's",
                f"1 % scope bounds are inherited pair by pair",
                f"(`validation_cap`, no new discovery). Type-pruned paths,",
                f">=3 synapses, exact realized min_ratio_adj > 1 %, top-1000",
                f"per pair, clock relays allowed.",
                "",
                f"**Result.** {len(labels)} labels over {cat.group.nunique()} groups;",
                f"{len(paths):,} shared exact paths, "
                f"{int(paths.all_excitatory.sum()):,} all-ACh, "
                f"{len(cells):,} cells over {cells.label.nunique()} in-path labels.",
                "",
                "**Outputs.** `type_catalog.csv`, `mappings/type_input_mapping.json`,",
                "`scope/input/type_scope_*.csv`, `production/input/*/route_paths_type.csv`,",
                "`gate_input.csv`; deliverable tables and README under",
                f"`{OUT.relative_to(be.PROJECT)}`.",
            ])
        log(f"[256] record: {rec}")
    log("[256] DONE")


if __name__ == "__main__":
    main()
