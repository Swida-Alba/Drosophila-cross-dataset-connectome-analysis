#!/usr/bin/env python
"""226 — clock -> EB / clock -> FB output paths at the lane's 1 % criteria.

Question
    EB and FB are input-only modules in the module lane (`103`/`105` never
    query them as targets). Does the clock -> module direction find anything
    for them, and how much survives as exact FAFB+MCNS shared paths?

Rule
    The same lane rules as every other module, unchanged: >=3 synapses per
    edge, type-simple revisit, exact realized `min_ratio_adj` > 1 %, top-1000
    per type pair (the module lane's convention), no relay-through-target in
    the output direction, common
    max-Lt scope with pad 1, the 6-hop output discovery cap, and
    `--no-full-scope` (current DROCAT runs the additive synapse>=1 round by
    default; every published module run skipped it, so parity means skipping
    it here too). Membership is
    `102`'s census kept rows, read through `103`'s own `load_groups()`, so the
    EB/FB bodyId sets are identical to the input side.

    Volumes: **FAFB and male-CNS only**. BANC gets no pathfinding; it
    contributes post-hoc direct edge support for the shared paths (every hop
    looked up in BANC's >=3-synapse type edges), which is what `164`'s shared
    table carries as `banc_complete_path` / `min_ratio_adj_BANC`.

    Direct-edge context measured before this run (connections cache, ROI
    slices summed, >=3 synapses per bodyId pair): clock -> FB exists in all
    three volumes (FAFB 22 pairs / 103 synapses, male-CNS 42 / 202, BANC
    11 / 59) while clock -> EB is 0 in every volume, so an EB output lane can
    only ever be relayed.

Stages
    --stage paths  group-level (`103`) then type-level (`105`) production
    --stage fold   write the `1pct/output/{EB,FB}` shared tables and pages
                   through `164`'s own builder, and merge the two rows into
                   `module_network_summary.csv`
    --stage all    both

Outputs
    data/processed/clock_network_32types_paths/
      clock_net_module_paths_ebfb_output_1pct_v1/        (group level)
      clock_net_module_type_paths_ebfb_output_1pct_v1/   (type level)
    data/clock-paths-32types/modules/fm_shared_all/tables/1pct/output/{EB,FB}/
    data/clock-paths-32types/modules/fm_shared_all/figures/1pct/output/
      clock-to-{EB,FB}_1pct_shared.html
    data/clock-paths-32types/ebfb-output/1pct/{tables,README.md}
    records/2026-11-04_type_mapper-ebfb-output-paths/
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402
import _clock_paths_32types_support as cs32  # noqa: E402

# `103`/`105`/`164` import `_clock_network_support`; inject the 32-type one.
sys.modules["_clock_network_support"] = cs32


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).with_name(filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


m103 = _load("m103", "103_module_path_runs.py")
m105 = _load("m105", "105_module_type_paths.py")

GROUPS = ("EB", "FB")
THRESHOLD = 0.01
# Top-k per type pair: 1000, the module lane's convention. Every published
# module type-level run uses it; the only 2000 lane in the project is
# `photo_to_descending_2k_v1`. A 2000 pilot of this lane added 61-67 % more
# FAFB/male-CNS paths (top-1000 truncates wide target groups), but the
# convention is 1000, so this lane follows it.
TOP_K = 1000
GROUP_ROOT = (cs32.PROCESSED_RUNS
              / "clock_net_module_paths_ebfb_output_1pct_v1")
TYPE_ROOT = (cs32.PROCESSED_RUNS
             / "clock_net_module_type_paths_ebfb_output_1pct_v1")
OUT = cs32.CLOCK_PATHS / "ebfb-output" / "1pct"
TABLES = OUT / "tables"
SHARED_LANE = cs32.CLOCK_PATHS / "modules" / "fm_shared_all"
SHARED_TABLES = SHARED_LANE / "tables"
SUMMARY_CSV = SHARED_TABLES / "module_network_summary.csv"
RECORD = be.PROJECT / "records" / "2026-11-04_type_mapper-ebfb-output-paths"
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
         "BANC": "banc_v888"}
SAFE_BY_LABEL = SAFES
# BANC gets no pathfinding in this lane: it contributes post-hoc direct
# edge support for the FAFB+MCNS shared paths instead (164's model).
LABELS = ("FAFB", "MCNS")


def log(*a):
    print("[226]", *a, flush=True)


def fail(msg):
    raise SystemExit(f"[226] {msg}")


def group_sizes():
    _, groups = m103.load_groups()
    missing = [g for g in GROUPS if g not in groups]
    if missing:
        fail(f"census has no EB/FB group: {missing}")
    return {g: {lab: len(groups[g][lab]) for lab in m103.LABELS}
            for g in GROUPS}, groups


def stage_mappings(groups):
    """`103`'s mapping stage, with the produce knobs written at TOP_K.

    `103.stage_mappings`/`stage_produce` hardcode 1000; the parameter files are
    what DROCAT reads, so they must be written with the real top-k rather than
    rewritten afterwards.
    """
    mappings = {
        "input": m103.write_clock_mapping(groups, "input"),
        "output": m103.write_clock_mapping(groups, "output"),
    }
    rows = []
    for direction in m103.DIRS:
        for lab in m103.LABELS:
            source, target = m103.selected_labels(groups, direction, lab)
            mapping = mappings[direction]
            run_dir = m103.RUNS / direction / m103.SAFES[lab] / "discover"
            m103.write_parameters(run_dir / "parameters.txt", lab, source,
                                  target, mapping, "discover", top_k=1)
            run_dir_p = m103.RUNS / direction / m103.SAFES[lab] / "produce"
            m103.write_parameters(
                run_dir_p / "parameters.txt", lab, source, target, mapping,
                "external",
                scope_table=m103.SCOPE / direction
                / f"scope_common_{m103.SAFES[lab]}.csv", top_k=TOP_K)
            rows.append({
                "direction": direction, "dataset": lab,
                "source_groups": len(source), "target_groups": len(target),
                "pairs": len(source) * len(target),
                "type_top_k": TOP_K,
                "mapping": str(mapping.relative_to(be.PROJECT)),
            })
    pd.DataFrame(rows).to_csv(m103.ROOT / "run_plan.csv", index=False)
    log("[226] run plan:\n" + pd.DataFrame(rows).to_string(index=False))


def stage_produce(groups):
    """`103`'s produce stage at TOP_K per pair, skipping the synapse>=1 round.

    DROCAT's current default runs that additive second round; every published
    module run predates the default and records `full: skipped_not_requested`,
    so parity means passing `--no-full-scope` here too.
    """
    for direction in m103.DIRS:
        for lab in m103.LABELS:
            run_dir = m103.RUNS / direction / m103.SAFES[lab] / "produce"
            out_dir = m103.PRODUCTION / direction / m103.SAFES[lab]
            if (out_dir / "route_paths_type.csv").is_file():
                log(f"[226] skip production {direction}/{lab}: exists")
                continue
            scope_table = (m103.SCOPE / direction
                           / f"scope_common_{m103.SAFES[lab]}.csv")
            group_run_cli(run_dir, out_dir, direction, top_k=TOP_K,
                          lt_mode="external", hard_cap=0,
                          scope_table=scope_table)


def group_run_cli(run_dir, out_dir, direction, top_k, lt_mode, hard_cap,
                  scope_table=None, discovery_cap=None):
    """`103.run_cli` with `--no-full-scope` (the additive synapse>=1 round is
    skipped for parity with the published module runs)."""
    import subprocess
    if discovery_cap is None:
        discovery_cap = (8 if direction == "input" else 6)
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable, str(be.SCRIPTS / "CorridorDeepDive.py"),
        str(run_dir), "--out", str(out_dir),
        "--type-pruned", "--per-pair-scope",
        "--type-revisit-policy", "simple",
        "--type-min-ratio-adj", repr(float(m103.THRESHOLD)),
        "--type-top-k", str(int(top_k)),
        "--scope-lt-mode", lt_mode,
        "--scope-pad", str(m103.SCOPE_PAD),
        "--scope-hard-cap", str(int(hard_cap)),
        "--scope-discovery-cap", str(int(discovery_cap)),
        "--time-budget", "0",
        "--no-full-scope",
        "--trigger", f"module-{direction}",
    ]
    if scope_table is not None:
        cmd += ["--scope-table", str(scope_table)]
    if direction == "input":
        cmd.append("--allow-clock-relays")
    m103.log("[226] " + " ".join(cmd))
    proc = subprocess.run(cmd, cwd=be.DROCAT, text=True, capture_output=True)
    log_path = out_dir / "run.log"
    with open(log_path, "w") as fh:
        fh.write(proc.stdout)
        if proc.stderr:
            fh.write("\n--- stderr ---\n" + proc.stderr)
    if proc.returncode != 0:
        m103.cs.fail(f"group run failed ({proc.returncode}); see {log_path}")


def stage_discover(groups):
    """`103.stage_discover` with `--no-full-scope`."""
    for direction in m103.DIRS:
        cap = 8 if direction == "input" else 6
        for lab in m103.LABELS:
            run_dir = m103.RUNS / direction / m103.SAFES[lab] / "discover"
            out_dir = m103.DISCOVERY / direction / m103.SAFES[lab]
            if (out_dir / "scope_table.csv").is_file():
                log(f"[226] skip discovery {direction}/{lab}: exists")
                continue
            group_run_cli(run_dir, out_dir, direction, top_k=1,
                          lt_mode="discover",
                          hard_cap=(0 if direction == "input" else 6),
                          discovery_cap=cap)


def patch_type_lane_topk():
    """`105.run_cli` pins `--type-top-k 1000`; run it at TOP_K and skip the
    synapse>=1 second round, which every published module run skipped."""
    import subprocess
    orig = m105.run_cli

    def run_cli(run_dir, out_dir, direction, scope_table):
        out_dir.mkdir(parents=True, exist_ok=True)
        cmd = [
            sys.executable, str(be.SCRIPTS / "CorridorDeepDive.py"),
            str(run_dir), "--out", str(out_dir),
            "--type-pruned", "--per-pair-scope",
            "--type-revisit-policy", "simple",
            "--type-min-ratio-adj", repr(float(m105.THRESHOLD)),
            "--type-walk-cap", "50000000",
            "--scope-lt-mode", "external",
            "--scope-table", str(scope_table),
            "--type-top-k", str(TOP_K),
            "--scope-pad", str(m105.SCOPE_PAD),
            "--scope-hard-cap", "0",
            "--time-budget", "0",
            "--no-full-scope",
            "--trigger", f"module-type-{direction}",
        ]
        if direction == "input":
            cmd.append("--allow-clock-relays")
        m105.log("[226] " + " ".join(cmd))
        proc = subprocess.run(cmd, cwd=be.DROCAT, text=True,
                              capture_output=True)
        log_path = out_dir / "run.log"
        with open(log_path, "w") as fh:
            fh.write(proc.stdout)
            if proc.stderr:
                fh.write("\n--- stderr ---\n" + proc.stderr)
        if proc.returncode != 0:
            m105.cs.fail(f"type-level run failed ({proc.returncode}); "
                         f"see {log_path}")

    orig_parameters = m105.write_parameters

    def write_parameters(path, lab, source, target, mapping, scope_table,
                         direction):
        out = orig_parameters(path, lab, source, target, mapping,
                              scope_table, direction)
        text = out.read_text(encoding="utf-8").replace(
            "type top k: 1000", f"type top k: {TOP_K}")
        out.write_text(text, encoding="utf-8")
        return out

    m105.run_cli = run_cli
    m105.write_parameters = write_parameters
    return orig


def stage_scope(groups):
    """`103.stage_scope` for the two pathfound volumes.

    `103`'s version writes `Lt_BANC` from a BANC discovery table; BANC is not
    pathfound in this lane, so that column stays empty and `Lt` is the max over
    FAFB and male-CNS only.
    """
    for direction in m103.DIRS:
        out_dir = m103.SCOPE / direction
        out_dir.mkdir(parents=True, exist_ok=True)
        tables, hashes = {}, {}
        for lab in m103.LABELS:
            p = m103.DISCOVERY / direction / m103.SAFES[lab] / "scope_table.csv"
            if not p.is_file():
                m103.cs.fail(f"discovery table missing: {p}")
            d = pd.read_csv(p)
            if d.duplicated(["source_type", "target_type"]).any():
                m103.cs.fail(f"{p}: duplicate pairs")
            tables[lab] = d.set_index(["source_type", "target_type"])
            vals = set(d["type_map_sha"].dropna().astype(str))
            if len(vals) != 1:
                m103.cs.fail(f"{p}: type_map_sha values {vals}")
            hashes[lab] = vals.pop()
        for lab in m103.LABELS:
            source, target = m103.selected_labels(groups, direction, lab)
            expected = {(s, t) for s in source for t in target}
            got = set(tables[lab].index)
            if expected - got:
                m103.cs.fail(f"{direction}/{lab}: discovery misses "
                             f"{sorted(expected - got)[:5]}")
            rows = []
            for key in sorted(expected):
                lts = {}
                statuses = []
                for other in m103.LABELS:
                    if key not in tables[other].index:
                        lts[other] = None
                        continue
                    rec = tables[other].loc[key]
                    lts[other] = (None if pd.isna(rec["Lt_i"])
                                  else int(rec["Lt_i"]))
                    statuses.append(str(rec["status"]).strip().lower())
                present = [v for v in lts.values() if v is not None]
                if not present:
                    lt, bound, status = None, None, "no_path"
                else:
                    lt = max(present)
                    bound = lt + m103.SCOPE_PAD
                    status = ("validation_cap"
                              if ("validation_cap" in statuses
                                  or "capped" in statuses)
                              else "exhausted")
                rows.append({
                    "source_type": key[0], "target_type": key[1],
                    "Lt_i": lts[lab], "Lt": lt,
                    "Lt_dataset": m103.DATASETS[lab],
                    "Lt_FAFB": lts.get("FAFB"), "Lt_MCNS": lts.get("MCNS"),
                    "Lt_BANC": None,
                    "max_hops": bound, "status": status,
                    "asked": m103.ASKED, "threshold": THRESHOLD,
                    "scope_pad": m103.SCOPE_PAD,
                    "scope_hard_cap": m103.SCOPE_HARD_CAP,
                    "scope_mode": "per_pair_shortest_plus_2",
                    "scope_lt": "max_local_validated",
                    "revisit_policy": "simple",
                    "clock_relay_mode": ("all" if direction == "input"
                                         else "off"),
                    "type_map_sha": hashes[lab],
                    "scope_volumes": "+".join(m103.LABELS),
                })
            frame = pd.DataFrame(rows)
            frame.to_csv(out_dir / f"scope_common_{m103.SAFES[lab]}.csv",
                         index=False)
            log(f"[226] scope {direction}/{lab}: {len(frame)} pairs, "
                f"no_path {int((frame.status == 'no_path').sum())}, "
                f"max_hops {frame.max_hops.max()}")


def stage_paths():
    m103.configure(THRESHOLD)
    m103.ROOT = GROUP_ROOT
    m103.MAPPINGS = GROUP_ROOT / "mappings"
    m103.RUNS = GROUP_ROOT / "runs"
    m103.DISCOVERY = GROUP_ROOT / "discovery"
    m103.SCOPE = GROUP_ROOT / "scope"
    m103.PRODUCTION = GROUP_ROOT / "production"
    m103.DIRS = ("output",)
    m103.INPUT_MODULES = set()
    m103.OUTPUT_MODULES = set(GROUPS)
    m103.LABELS = list(LABELS)
    _, groups = group_sizes()
    subset = {g: groups[g] for g in GROUPS}
    stage_mappings(subset)
    stage_discover(subset)
    stage_scope(subset)
    stage_produce(subset)
    m103.gate_production(subset)

    m105.OUTPUT_MODULES = set(m105.OUTPUT_MODULES) | set(GROUPS)
    m105.LABELS = list(LABELS)
    patch_type_lane_topk()
    old_argv = sys.argv
    try:
        sys.argv = [
            "105_module_type_paths.py",
            "--threshold", str(THRESHOLD),
            "--group-root", str(GROUP_ROOT),
            "--root", str(TYPE_ROOT),
            "--stage", "all",
            "--direction", "output_nondesc",
            "--modules", ",".join(GROUPS),
        ]
        m105.main()
    finally:
        sys.argv = old_argv


def per_volume_counts():
    rows = []
    for lab in LABELS:
        safe = SAFES[lab]
        p = (TYPE_ROOT / "production" / "output_nondesc" / safe
             / "route_paths_type.csv")
        if not p.is_file():
            fail(f"missing type-level output table: {p}")
        seen = {g: set() for g in GROUPS}
        best = {g: 0.0 for g in GROUPS}
        low = {g: float("inf") for g in GROUPS}
        for chunk in pd.read_csv(p, chunksize=400_000,
                                 usecols=["path", "min_ratio_adj",
                                          "min_weight"], dtype={"path": str}):
            grp = chunk.path.str.split("->").str[-1].str.split("::").str[0]
            for module in GROUPS:
                sub = chunk[grp == module]
                if sub.empty:
                    continue
                seen[module].update(sub.path)
                best[module] = max(best[module], float(sub.min_ratio_adj.max()))
                low[module] = min(low[module], float(sub.min_weight.min()))
        for module in GROUPS:
            rows.append({
                "direction": "output", "dataset": lab, "module": module,
                "accepted_type_paths": len(seen[module]),
                "max_min_ratio_adj": best[module],
                "min_bottleneck_synapses": (low[module]
                                            if seen[module] else 0),
            })
    frame = pd.DataFrame(rows)
    frame.to_csv(TABLES / "ebfb_output_per_volume.csv", index=False)
    log("[226] per-volume accepted paths:\n" + frame.to_string(index=False))
    return frame


def banc_support_index(m164, idx):
    """Post-hoc BANC support for the FAFB+MCNS shared paths.

    BANC runs no pathfinding here. Every hop of a shared path is looked up in
    BANC's direct type edges at >=3 synapses; a path counts as
    `banc_complete_path` only when all of its hops are present. The synthetic
    index carries the weakest hop's `banc_direct_adj` / `banc_direct_weight` in
    the `min_ratio_adj` / `min_weight` slots, so `164`'s `shared_table` fills
    `min_ratio_adj_BANC` and `banc_complete_path` without a BANC path table.
    """
    shared = sorted(set(idx["FAFB"].path) & set(idx["MCNS"].path))
    hops = sorted({(a, b) for p in shared
                   for a, b in zip(p.split("->"), p.split("->")[1:])})
    log(f"[226] BANC support: {len(hops):,} distinct hop pairs over "
        f"{len(shared):,} shared paths")
    cat, c, _names = m164.m119.load_catalog()
    mapper = m164.m89.get_mapper_snapshot().mapper
    bodies = m164.m119.type_bodies(mapper, cat, c)
    direct, _rows = m164.m119.direct_tables(
        hops, bodies, "ebfb-output",
        direct_root=TYPE_ROOT / "banc_direct_finding_output",
        mapping=GROUP_ROOT / "mappings" / "module_output_mapping.json")
    support = {k: v for k, v in direct[0].items()
               if float(v.get("banc_direct_weight") or 0) >= 3}
    log(f"[226] BANC supports {len(support):,} / {len(hops):,} hop pairs")
    cols = ["path", "min_ratio_adj", "min_weight", "source", "target",
            "module"]
    if not support:
        return pd.DataFrame(columns=cols)
    fmap = idx["FAFB"].drop_duplicates("path").set_index("path")
    rows = []
    for path in shared:
        toks = path.split("->")
        hs = list(zip(toks, toks[1:]))
        if not all(h in support for h in hs):
            continue
        adj = [support[h].get("banc_direct_adj") for h in hs]
        adj = [float(x) for x in adj if x is not None]
        rows.append({
            "path": path,
            "min_ratio_adj": min(adj) if adj else float("nan"),
            "min_weight": min(float(support[h]["banc_direct_weight"])
                              for h in hs),
            "source": fmap.at[path, "source"],
            "target": fmap.at[path, "target"],
            "module": fmap.at[path, "module"],
        })
    frame = pd.DataFrame(rows, columns=cols)
    log(f"[226] {len(frame):,} shared paths with complete BANC hop support")
    return frame


def stage_fold():
    """Reuse 164's builder for just the two new module-direction pairs."""
    m164 = _load("m164", "164_module_fm_shared_views.py")
    m164.configure()
    m164.SOURCES_1P = {k: list(v) for k, v in m164.SOURCES_1P.items()}
    # EB/FB output paths exist only in this new root, and the published 1 %
    # sparse output tables are ~1.5 GB each, so the narrowed build reads just
    # the new one. 3 % stays as published (its tables are small and hold no
    # EB/FB output, which is what makes the 3 %/5 % pages explicit empties).
    m164.SOURCES_1P["output"] = [(TYPE_ROOT, "output_nondesc")]
    m164.INPUT_MODULES = set()
    m164.OUTPUT_MODULES = set(GROUPS)
    m164.THRESHOLDS = (("1pct", THRESHOLD),)
    # Only FAFB and MCNS were produced; BANC enters as post-hoc edge support.
    m164.SAFES = {lab: SAFES[lab] for lab in LABELS}
    m164.LABELS = list(LABELS)

    direct_csv = SHARED_TABLES / "direct_output.csv"
    before = (pd.read_csv(direct_csv) if direct_csv.is_file()
              else pd.DataFrame())

    idx1 = m164.index("output", m164.SOURCES_1P["output"])
    idx1["BANC"] = banc_support_index(m164, idx1)
    # The 3 % type lane has no EB/FB output run, so `164`'s 3 %/5 % pools would
    # be column-less empty frames and its builders would fault. Seed them from
    # the 1 % index and keep THRESHOLDS narrowed to 1 %: no 3 % or 5 % page,
    # table or summary row is written for these two modules.
    idx3 = idx1
    rows = m164.render_pages("output", idx1, idx3)
    new = pd.DataFrame(rows)

    # `164` rewrites `direct_output.csv` with only the narrowed edge set, so
    # restore the published rows and keep the new EB/FB edges beside them.
    if direct_csv.is_file():
        after = pd.read_csv(direct_csv)
        merged = (pd.concat([before, after], ignore_index=True)
                  .drop_duplicates(["source", "target"])
                  .sort_values(["source", "target"]))
        merged.to_csv(direct_csv, index=False)
        log(f"[226] direct_output.csv restored to {len(merged):,} rows")
    if not new.empty:
        old = (pd.read_csv(SUMMARY_CSV) if SUMMARY_CSV.is_file()
               else pd.DataFrame(columns=list(new.columns)))
        keep = old[~((old.direction == "output")
                    & old.module.isin(GROUPS)
                    & (old.threshold == THRESHOLD))] if len(old) else old
        out = pd.concat([keep, new], ignore_index=True)
        out = out.sort_values(["threshold", "direction", "module"])
        out.to_csv(SUMMARY_CSV, index=False)
        log(f"[226] summary rows for EB/FB output: "
            f"{new[['module', 'shared_paths', 'status']].to_dict('records')}")
    for module in GROUPS:
        p = SHARED_TABLES / "1pct" / "output" / module / "shared_paths.csv"
        if not p.is_file():
            fail(f"164 did not write the shared table: {p}")
        log(f"[226] {p.name}: {len(pd.read_csv(p)):,} shared paths")


def write_readme(per_volume):
    _, groups = group_sizes()
    counts = {g: {lab: len(groups[g][lab]) for lab in m103.LABELS}
              for g in GROUPS}
    shared_csv = (SHARED_TABLES / "1pct" / "output" / "EB"
                  / "shared_paths.csv")
    lines = [
        "# clock -> EB / clock -> FB output paths (1 %)",
        "",
        "EB and FB are input-only modules in `103`/`105`; this lane is the "
        "directional rerun that asks the clock -> module side for them under "
        "the same 1 % criteria (>=3 synapses per edge, type-simple revisit, "
        "exact realized `min_ratio_adj` > 1 %, **top-1000 per type pair**, no "
        "relay-through-target, common max-Lt scope with pad 1, 6-hop output "
        "discovery cap, and `--no-full-scope`: current DROCAT runs the "
        "additive synapse>=1 second round by default, but every published "
        "module run records `full: skipped_not_requested`, so it is skipped "
        "here for parity. Only 1 % is run: the 3 % and 5 % type lanes have no "
        "EB/FB output production.",
        "",
        "**Top-k follows the module lane: 1000 per type pair.** Every "
        "published module type-level run uses 1000 (threshold 1 %, top-k "
        "1000); the project's only 2000 lane is `photo_to_descending_2k_v1`. "
        "A 2000 pilot of this lane found 61-67 % more FAFB/male-CNS paths "
        "because EB/FB are wide target groups (278-416 bodies, 63-121 native "
        "target types), but the convention wins, so the published tables here "
        "are the top-1000 ones.",
        "",
        f"Membership is `102`'s census kept rows, identical to the input "
        f"side: {json.dumps(counts)}.",
        "",
        "**Volumes.** Pathfinding runs on FAFB and male-CNS only. BANC is "
        "not pathfound; it contributes post-hoc direct edge support for the "
        "shared paths (each hop must exist as a BANC type edge at >=3 "
        "synapses), which the shared table records as `banc_complete_path` "
        "and `min_ratio_adj_BANC` (the weakest hop's BANC adjusted ratio).",
        "",
        "**Direct-edge context** (connections cache, ROI slices summed, >=3 "
        "synapses per bodyId pair): clock -> FB exists in all three volumes "
        "(FAFB 22 pairs / 103 synapses, male-CNS 42 / 202, BANC 11 / 59); "
        "clock -> EB is 0 in every volume, so an EB output path can only be "
        "relayed.",
        "",
        "## Accepted type-level paths per volume",
        "",
        "| dataset | module | accepted paths | max min adj ratio | min bottleneck synapses |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    for r in per_volume.itertuples(index=False):
        lines.append(f"| {r.dataset} | {r.module} | "
                     f"{r.accepted_type_paths:,} | "
                     f"{r.max_min_ratio_adj:.4f} | "
                     f"{r.min_bottleneck_synapses:,} |")
    lines += [
        "",
        "## Fold into the module summary lane",
        "",
        "`../modules/fm_shared_all/tables/1pct/output/{EB,FB}/shared_paths.csv`",
        "and `figures/1pct/output/clock-to-{EB,FB}_1pct_shared.html` are",
        "written by `164`'s own builder (narrowed to these two pairs at 1 %)",
        "and the two rows are merged into `module_network_summary.csv`, so",
        "`203` -> `206` -> `207` -> `208` read them like any other module.",
        "",
        f"Shared table: `{shared_csv.relative_to(be.PROJECT)}`.",
        "",
        "Run: `analysis/226_module_ebfb_output.py --stage all`.",
    ]
    (OUT / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="EB/FB output lane")
    ap.add_argument("--stage", default="all",
                    choices=["paths", "fold", "all"])
    args = ap.parse_args()
    for d in (GROUP_ROOT, TYPE_ROOT, TABLES, RECORD):
        d.mkdir(parents=True, exist_ok=True)
    log(f"[226] clock -> EB/FB output lane — {datetime.now():%Y-%m-%d %H:%M:%S}"
        f" (stage {args.stage})")
    if args.stage in ("paths", "all"):
        stage_paths()
    per_volume = per_volume_counts()
    if args.stage in ("fold", "all"):
        stage_fold()
    write_readme(per_volume)
    be.write_provenance(RECORD)
    log("[226] DONE")


if __name__ == "__main__":
    main()
