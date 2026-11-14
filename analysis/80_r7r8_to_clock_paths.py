#!/usr/bin/env python
"""80 — R7/R8 photoreceptors to the 21 clock types, complete paths.

Question
    Which type-level routes lead from R7 and R8 photoreceptors to the 21
    settled clock types in FAFB, male-CNS and BANC — at synapse >= 3 and at
    most THREE intermediate layers — and which part of that route space is
    found by the budgeted Complete pipeline versus the corridor (Fast) lane?

How
    One Complete-Paths run of the Paths backend
    (`coana.FindNeuronConnection` per volume, `path_mode='all'`,
    `pathfinding='StrongestFirst'`,
    `max_interlayer=3`, `threshold_mode='standard'`, `thresholds=[3]`,
    `corridor_mode='both'`). Source = every R7/R8-family bodyId of the three
    volumes; target = the 685 clock bodyIds of `53`'s LabelMapper (the 21
    settled types). `53`'s LabelMapper is passed as an overlay, so the clock
    targets take the settled labels while R7/R8 sources keep the dataset's
    native type spelling.

    R7/R8 naming differs by volume and is preserved in the census:
      * FAFB  — `R7`, `R8`.
      * male-CNS — `R7y`, `R7p`, `R7d`, `R7_unclear`; `R8y`, `R8p`, `R8d`,
        `R8_unclear`; plus `R7R8_unclear`, which belongs to neither group and
        is EXCLUDED from the source pool (it is counted and disclosed).
      * BANC — mostly `R7`, `R8`, plus single-cell `R7p`, `R7y`,
        `R7_unclear`, `R8_unclear`.
    Post-hoc grouping maps `R7*` -> R7 and `R8*` -> R8; `R7R8_unclear` never
    enters the run.

    What the two outputs mean — they are NOT interchangeable:
      * **budgeted** (`dataset_data/<ds>/minsyn_3/*_allpaths_type.csv`) is the
        Complete pipeline: StrongestFirst enumeration on the bodyId graph,
        budgeted at 1,000,000 paths (`max_paths_bodyid=0` -> auto) and
        1,000,000 bodyId edges (`graph_edge_limit_bodyid`). If a budget bites,
        the run reports the applied tau and the output is exactly "all intact
        paths with bottleneck >= tau"; `all_attributes.json` carries the
        bitten flag. `paths_complete` says whether the asked floor was met.
      * **corridor** (`.../minsyn_3/route_scope_paths/route_paths_type.csv`)
        is the Fast-mode lane: route-strength pruning in the type quotient, a
        sampled witness table of validated type-level corridors, not a
        per-bodyId path census and not a connection weight. Its own
        `route_provenance.json` says what was sampled / truncated.

Inputs
    `neuron_indexes/<ds>/neuron_index.parquet` (native R7/R8 type names);
    DROCAT connection caches (census synapse mass);
    `data/clock_validated_expanded/LabelMapper_clock_FAFB-MCNS-BANC.json`
    and its three source tables (the 685 clock bodyIds).

Outputs
    `data/clock-paths/R7_R8-to-clock/tables/` (small finals):
      18_r7r8_census.csv                     native R7/R8 census per volume
      18_r7r8_clock_pairs_<ds>.csv            R7/R8 group -> clock type pairs
      18_r7r8_clock_targets_<ds>.csv           per clock target, both groups
      18_r7r8_clock_summary.csv               per-dataset run accounting
      18_r7r8_clock_shared.csv                pairs present in >= 2 volumes
      18_r7r8_budgeted_vs_corridor.csv        unique type-path set differences
      18_r7r8_clock_typed_only.csv            per-pair typed-relay sensitivity
      18_r7r8_clock_top_paths.csv             top 100 paths per mode/volume
    Bulk (ignored): `data/processed/clock_network/clock_net_r7r8_to_clock_<stamp>/`
      including the full kept path tables under `tables/`.
    Record: `records/<date>_type_mapper-r7r8-to-clock-<stamp>/`.

Gates
    label map re-pivots (242/245/198, 685 unique); R7/R8 native labels are
    exactly the known family (an unknown R7/R8 label fails, never gets
    dropped); no bodyId collision across volumes; every kept path's source is
    an R7/R8 native label, its target is one of the 21 clock labels, its
    length is <= 4 edges, its weights count equals its length, and
    min_weight equals min(hop weights). A budget-bitten run is NOT a failure:
    it is recorded with its tau and disclosed in the record.
"""
import argparse
import ast
import json
import random
import re
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[0]))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
import pandas as pd  # noqa: E402
import pyarrow.dataset as pads  # noqa: E402
from coana import FindNeuronConnection  # noqa: E402
from comparison.label_mapper import LabelMapper  # noqa: E402

DATASETS = ["flywire_FAFB_v783", "male-cns:v1.0", "banc_v888"]
LABEL = {"flywire_FAFB_v783": "FAFB", "male-cns:v1.0": "MCNS",
         "banc_v888": "BANC"}
ABBREV = {"flywire_FAFB_v783": "fafb_v783", "male-cns:v1.0": "mcns_v1_0",
          "banc_v888": "banc_v888"}
CLOCK = set(cs.CLOCK_TYPES)

#: The full native R7/R8 families seen in the three indexes. An index label
#: that starts with R7/R8 but is not here fails the run instead of being
#: silently omitted.
FAMILY = {
    "R7": ("R7", "R7p", "R7y", "R7d", "R7_unclear"),
    "R8": ("R8", "R8p", "R8y", "R8d", "R8_unclear"),
}
EXCLUDED = ("R7R8_unclear",)
ALL_KNOWN = {t for ts in FAMILY.values() for t in ts} | set(EXCLUDED)

MAX_INTERLAYER = 3
THRESHOLD = 3
SOURCE_SEED = 20261021


def log(*a):
    print(*a, flush=True)


def _read_index(ds):
    idx = pd.read_parquet(be.NEURON_INDEXES / cs.SAFE[ds]
                          / "neuron_index.parquet")
    idx["bodyId"] = idx["bodyId"].astype(str)
    # Never turn a missing type into the literal string "nan": the family
    # discovery below must see it as absent, not as a label.
    idx["type"] = idx["type"].where(idx["type"].notna()).astype(str)
    return idx


def _cache_stats(ds, ids):
    """Outgoing / incoming row counts and synapse mass for one id set."""
    path = be.CACHE / cs.SAFE[ds] / "connections.parquet"
    if not path.is_file():
        cs.fail(f"{ds}: no connection cache at {path}")
    dset = pads.dataset(path)
    out = dset.to_table(
        columns=["bodyId_pre", "bodyId_post", "weight"],
        filter=pads.field("bodyId_pre").isin(ids)).to_pandas()
    inc = dset.to_table(
        columns=["bodyId_pre", "bodyId_post", "weight"],
        filter=pads.field("bodyId_post").isin(ids)).to_pandas()
    out["bodyId_pre"] = out["bodyId_pre"].astype(str)
    inc["bodyId_post"] = inc["bodyId_post"].astype(str)
    return {
        "out_rows": out.groupby("bodyId_pre").size().to_dict(),
        "out_syn": out.groupby("bodyId_pre")["weight"].sum().to_dict(),
        "in_rows": inc.groupby("bodyId_post").size().to_dict(),
        "in_syn": inc.groupby("bodyId_post")["weight"].sum().to_dict(),
    }


def build_source_pools():
    """Census + per-dataset R7/R8 bodyId pools. Fails on unknown R7/R8 labels."""
    census, pools, native_labels, excluded = [], {}, {}, {}
    for ds in DATASETS:
        idx = _read_index(ds)
        labels = set(idx["type"])
        discovered = {t for t in labels if re.fullmatch(r"(?i)R[78].*", t)}
        unknown = discovered - ALL_KNOWN
        if unknown:
            cs.fail(f"{ds}: unknown R7/R8-family label(s) {sorted(unknown)} — "
                    "classify them in FAMILY/EXCLUDED before running; refusing "
                    "to drop them silently.")
        if not discovered:
            cs.fail(f"{ds}: no R7/R8-family labels found")
        groups = {}
        all_ids = []
        for group, types in FAMILY.items():
            sub = idx[idx["type"].isin(types)]
            ids = sorted(sub["bodyId"].unique())
            groups[group] = ids
            all_ids += ids
            stats = _cache_stats(ds, ids)
            for native in types:
                nids = sorted(sub.loc[sub["type"] == native, "bodyId"].unique())
                if not nids:
                    continue
                census.append({
                    "dataset": ds, "volume": LABEL[ds], "group": group,
                    "native_type": native, "n_neurons": len(nids),
                    "n_with_outgoing": sum(1 for b in nids
                                           if b in stats["out_rows"]),
                    "n_with_incoming": sum(1 for b in nids
                                           if b in stats["in_rows"]),
                    "outgoing_synapses": int(sum(
                        stats["out_syn"].get(b, 0) for b in nids)),
                    "incoming_synapses": int(sum(
                        stats["in_syn"].get(b, 0) for b in nids)),
                    "included_in_paths": True, "note": "",
                })
        sub = idx[idx["type"].isin(EXCLUDED)]
        xids = sorted(sub["bodyId"].unique())
        excluded[ds] = xids
        if xids:
            stats = _cache_stats(ds, xids)
            census.append({
                "dataset": ds, "volume": LABEL[ds], "group": "R7R8_unclear",
                "native_type": EXCLUDED[0], "n_neurons": len(xids),
                "n_with_outgoing": sum(1 for b in xids
                                       if b in stats["out_rows"]),
                "n_with_incoming": sum(1 for b in xids
                                       if b in stats["in_rows"]),
                "outgoing_synapses": int(sum(
                    stats["out_syn"].get(b, 0) for b in xids)),
                "incoming_synapses": int(sum(
                    stats["in_syn"].get(b, 0) for b in xids)),
                "included_in_paths": False,
                "note": "R7/R8-lineage unclear; belongs to neither group",
            })
        if len(all_ids) != len(set(all_ids)):
            cs.fail(f"{ds}: duplicate bodyIds across R7/R8 groups")
        pools[ds] = groups
        native_labels[ds] = {
            g: sorted(set(types) & labels) for g, types in FAMILY.items()
        }
        log(f"[80] {LABEL[ds]}: R7 {len(groups['R7'])} "
            f"({', '.join(f'{t}={len(idx[idx.type == t])}' for t in native_labels[ds]['R7'])}); "
            f"R8 {len(groups['R8'])} "
            f"({', '.join(f'{t}={len(idx[idx.type == t])}' for t in native_labels[ds]['R8'])}); "
            f"excluded {len(xids)}")
    # The flat pool must not collide across volumes: the backend resolves the
    # same list against each volume, so a collision would enroll a neuron in
    # the wrong dataset.
    seen = {}
    for ds, groups in pools.items():
        for group, ids in groups.items():
            for b in ids:
                if b in seen and seen[b] != ds:
                    cs.fail(f"bodyId {b} appears in both {seen[b]} and {ds}")
                seen[b] = ds
    return pd.DataFrame(census), pools, native_labels, excluded


def _pilot_pools(pools, n, seed=SOURCE_SEED):
    rng = random.Random(seed)
    out = {}
    for ds, groups in pools.items():
        out[ds] = {}
        for group, ids in groups.items():
            k = min(n, len(ids))
            out[ds][group] = sorted(rng.sample(ids, k))
    return out


def run_paths(pools, stamp, pilot, logf, reuse=None, max_paths=0,
              edge_budget=1_000_000, corridor_mode="both"):
    """Drive the Paths engine once per volume, into one comparison-shaped root.

    `FindNeuronConnection` is called directly rather than through
    `ComparisonAnalyzer`: the analyzer's cross-dataset reports are not needed
    here, and its delegated call does not expose `pathN_to_show`, which is the
    only thing that keeps a 48k-path Phase-4 visualization from running for
    tens of minutes. The composition is the same one `run_path_analysis`
    builds (see its call), including the label-mapper overlay.

    `custom_mapping_file` is passed alongside `label_mapper` for one reason:
    the in-run corridor lane is a subprocess that reconstructs its mapper
    from the run's recorded `custom mapping file`. Without that record the
    lane silently falls back to native labels (measured on the pilot: MCNS
    corridor reported `5thsLNv_LNd6`, not `5th-LNv`).
    """
    saveas = ("clock_net_r7r8_to_clock_pilot_" if pilot
              else "clock_net_r7r8_to_clock_") + stamp
    root = cs.PROCESSED_RUNS / saveas
    if reuse:
        root = Path(reuse)
        if not root.is_absolute():
            root = cs.PROCESSED_RUNS / reuse
        if not root.is_dir():
            cs.fail(f"--reuse-run {reuse}: no such folder")
        logf(f"[80] REUSING run folder {root.name} (backend not re-run)")
        return root, {}, 0.0, {}
    _, clock_per_ds, _ = cs.gate_label_map(log=logf)
    clock_ids = cs.queried_ids(clock_per_ds, DATASETS)
    if len(clock_ids) != 685:
        cs.fail(f"clock pool is {len(clock_ids)} ids, expected 685")
    source_ids = [b for ds in DATASETS for g in ("R7", "R8")
                  for b in pools[ds][g]]
    logf(f"[80] source pool {len(source_ids)} bodyIds "
         f"({len(set(source_ids))} unique); clock targets {len(clock_ids)}")
    mapper = LabelMapper(overall_mapping_json=str(cs.LABEL_MAP))
    root.mkdir(parents=True, exist_ok=True)
    params = {
        "sourceNeurons": source_ids, "targetNeurons": clock_ids,
        "custom_source_name": "", "custom_target_name": "",
        "max_interlayer": MAX_INTERLAYER,
        "min_synapse_num": THRESHOLD, "min_ratio": 0.0,
        "min_traversal_probability": 0.0, "weight_basis": "synapse",
        "skip_bodyId": True, "label_mapper": mapper,
        "custom_mapping_file": str(cs.LABEL_MAP),
        "pathfinding": "StrongestFirst",
        "graph_edge_limit_bodyid": edge_budget,
        "max_paths_bodyid": max_paths,
        "corridor_mode": corridor_mode,
        "edgeN_limit": 200, "pathN_to_show": 500,
        "search_columns": "auto", "cache_only": False,
        "separate_hemispheres": False, "symmetry_analysis": False,
        "keep_only_hemisphere_conserved_connections": False,
        "find_reciprocal": False, "drop_untyped": False,
        "exclude_autapses": True, "capture_density": True,
        "verbose_mode": "simple",
    }
    kept, dropped = cs.filter_kwargs(FindNeuronConnection, params, log=logf)
    logf(f"[80] Complete Paths: max_interlayer={MAX_INTERLAYER}, "
         f"threshold>={THRESHOLD}, corridor_mode={corridor_mode}, "
         f"max_paths_bodyid={max_paths or 'auto(1M)'}, "
         f"edge_budget={edge_budget}")
    t_all, timings = time.time(), {}
    for ds in DATASETS:
        folder = root / "dataset_data" / cs.SAFE[ds] / f"minsyn_{THRESHOLD}"
        folder.mkdir(parents=True, exist_ok=True)
        logf(f"[80] --- {LABEL[ds]}: {len(source_ids)} queries, "
             f"output {folder.relative_to(be.PROJECT)}")
        t0 = time.time()
        fnc = FindNeuronConnection(dataset=ds, saveas=str(folder), **kept)
        fnc.InitializeNeuronInfo()
        fnc.FindAllPath()
        timings[ds] = round(time.time() - t0, 1)
        logf(f"[80] --- {LABEL[ds]} done in {timings[ds] / 60:.1f} min")
    runtime = time.time() - t_all
    (root / "run_manifest.json").write_text(json.dumps({
        "script": "analysis/80_r7r8_to_clock_paths.py",
        "composition": "coana.FindNeuronConnection per dataset (not "
                       "ComparisonAnalyzer; pathN_to_show cap)",
        "datasets": DATASETS, "source_bodyids": len(source_ids),
        "target_bodyids": len(clock_ids),
        "params": {k: (str(v) if k == "label_mapper" else v)
                   for k, v in kept.items() if k != "sourceNeurons"
                   and k != "targetNeurons"},
        "source_len": len(source_ids), "target_len": len(clock_ids),
        "runtime_s": timings,
    }, indent=2) + "\n", encoding="utf-8")
    logf(f"[80] run finished in {runtime / 60:.1f} min: {root.name}")
    return root, dropped, runtime, timings


def _seq(value):
    s = str(value).strip()
    if not s or s.lower() in ("nan", "none"):
        return []
    if s.startswith("["):
        try:
            return list(ast.literal_eval(s))
        except (ValueError, SyntaxError):
            pass
    return [x.strip().strip("'\"") for x in s.strip("[]").split(",")
            if x.strip()]


def _tokens(path):
    return [t.strip() for t in str(path).replace("→", "->").split("->")
            if t.strip()]


def _tau_table(root):
    """Budget / tau provenance from each per-dataset `all_attributes.json`."""
    keys = ("tau", "tau_canonical", "strongest_first_budget",
            "strongest_first_budget_bitten", "strongest_first_tau",
            "strongest_retained_bottleneck", "strongest_dropped_bottleneck",
            "edge_budget", "edge_budget_applied", "edge_weight_floor",
            "paths_complete", "path_mode", "max_paths_bodyid",
            "graph_edge_limit_bodyid", "pathN_to_show", "drop_untyped",
            "graph_pruning_record")
    out = {}
    for ds in DATASETS:
        p = (root / "dataset_data" / cs.SAFE[ds] / f"minsyn_{THRESHOLD}"
             / "all_attributes.json")
        if not p.is_file():
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        out[ds] = {k: d.get(k) for k in keys}
        out[ds]["tau"] = d.get("tau_canonical",
                               d.get("strongest_first_tau"))
    return out


def _corridor_status(root, ds):
    d = root / "dataset_data" / cs.SAFE[ds] / f"minsyn_{THRESHOLD}"
    prov = d / "route_scope_paths" / "route_provenance.json"
    if not prov.is_file():
        return {"status": "absent", "path": str(prov)}
    try:
        p = json.loads(prov.read_text(encoding="utf-8"))
    except ValueError:
        return {"status": "unreadable", "path": str(prov)}
    keep = {}
    for k in ("status", "asked_threshold", "floor", "floor_next",
              "route_count", "routes", "walk_count", "walks", "mode",
              "max_interlayer", "elapsed_s", "error", "stop"):
        if k in p:
            keep[k] = p[k]
    keep["path"] = str(prov)
    return keep


def extract(ds, root, labels, logf):
    """Read budgeted + corridor tables, gate every row, return one frame."""
    folder = root / "dataset_data" / cs.SAFE[ds] / f"minsyn_{THRESHOLD}"
    main = sorted(folder.glob("*_allpaths_type.csv"))
    if len(main) != 1:
        cs.fail(f"{ds}: expected one *_allpaths_type.csv, found {len(main)}")
    frames = []

    def read(path, mode):
        d = pd.read_csv(path, dtype={"path": str})
        if d.empty:
            logf(f"[80]   {LABEL[ds]} {mode}: empty table {path.name}")
            return pd.DataFrame()
        rows = []
        bad_source = bad_target = bad_len = bad_w = 0
        for r in d.itertuples(index=False):
            toks = _tokens(getattr(r, "path"))
            if len(toks) < 2:
                bad_len += 1
                continue
            src, tgt = toks[0], toks[-1]
            group = next((g for g, ts in labels[ds].items() if src in ts), None)
            if group is None:
                bad_source += 1
                continue
            if tgt not in CLOCK:
                bad_target += 1
                continue
            n_edges = len(toks) - 1
            if n_edges > MAX_INTERLAYER + 1:
                bad_len += 1
                continue
            weights = [float(x) for x in _seq(getattr(r, "weights"))]
            if len(weights) != n_edges:
                bad_w += 1
                continue
            min_w = float(getattr(r, "min_weight"))
            if abs(min(weights) - min_w) > 1e-6:
                bad_w += 1
                continue
            hop_ratios = [float(x) for x in _seq(getattr(r, "ratios"))]
            hop_ratios_adj = ([float(x) for x in _seq(getattr(r, "ratios_adj"))]
                              if hasattr(r, "ratios_adj") else [])
            # A digit-only relay (an untyped bodyId node) has no type-edge
            # ratio; keep the path, mark it ratio-incomplete, and let the
            # typed-only report/network exclude it. A missing ratio on a
            # fully typed path is still a gate failure.
            ratio_complete = len(hop_ratios) == n_edges
            if not ratio_complete:
                if any(str(t).isdigit() or str(t).endswith("*")
                       for t in toks):
                    hop_ratios, hop_ratios_adj = [], []
                else:
                    bad_w += 1
                    continue
            if hop_ratios_adj and len(hop_ratios_adj) != n_edges:
                bad_w += 1
                continue
            inter = toks[1:-1]
            rows.append({
                "dataset": ds, "volume": LABEL[ds], "mode": mode,
                "source_type": src, "source_group": group, "target": tgt,
                "n_edges": n_edges, "n_intermediates": len(inter),
                "intermediates": "->".join(inter),
                "first_relay": inter[0] if inter else "",
                "n_clock_intermediates": sum(1 for t in inter if t in CLOCK),
                "n_untyped_relays": sum(
                    1 for t in inter if str(t).strip().lower() == "unknown"),
                "hop_weights": ",".join(
                    f"{w:g}" for w in weights),
                "hop_ratios": ",".join(
                    f"{x:.12g}" for x in hop_ratios),
                "hop_ratios_adj": ",".join(
                    f"{x:.12g}" for x in hop_ratios_adj),
                "ratio_complete": ratio_complete,
                "min_weight": min_w,
                "min_ratio": (float(getattr(r, "min_ratio"))
                              if hasattr(r, "min_ratio")
                              and pd.notna(getattr(r, "min_ratio")) else None),
                "min_ratio_adj": (float(getattr(r, "min_ratio_adj"))
                                  if hasattr(r, "min_ratio_adj")
                                  and pd.notna(getattr(r, "min_ratio_adj"))
                                  else None),
                "nt_types": str(getattr(r, "nt_types", "")),
                "coverage": str(getattr(r, "coverage", "")),
                "path": "->".join(toks),
                "applied_tau": (float(getattr(r, "applied_tau"))
                                if hasattr(r, "applied_tau") else None),
                "route_h": (int(getattr(r, "route_h"))
                            if hasattr(r, "route_h") else None),
                "plan_rank": (int(getattr(r, "plan_rank"))
                              if hasattr(r, "plan_rank") else None),
                "chain_revisit": (bool(getattr(r, "chain_revisit"))
                                  if hasattr(r, "chain_revisit") else None),
            })
        gate = {"rows_read": len(d), "kept": len(rows),
                "bad_source": bad_source, "bad_target": bad_target,
                "bad_length": bad_len, "bad_weights": bad_w}
        if any(gate[k] for k in ("bad_source", "bad_target", "bad_length",
                                 "bad_weights")):
            cs.fail(f"{ds} {mode}: extraction gate failed {gate}")
        logf(f"[80]   {LABEL[ds]} {mode}: {len(rows)} kept rows "
             f"({d['path'].nunique()} unique paths)")
        return pd.DataFrame(rows)

    frames.append(read(main[0], "budgeted"))
    lane = folder / "route_scope_paths" / "route_paths_type.csv"
    if lane.is_file():
        frames.append(read(lane, "corridor"))
    else:
        logf(f"[80]   {LABEL[ds]} corridor: NO route_paths_type.csv")
    out = pd.concat([f for f in frames if not f.empty], ignore_index=True)
    return out


def aggregate(paths):
    if paths.empty:
        return paths, pd.DataFrame(), pd.DataFrame()
    paths = paths.copy()
    paths["unique_path"] = paths["path"]
    paths["typed"] = paths["n_untyped_relays"] == 0
    pairs = (paths.groupby(["dataset", "volume", "source_group", "target"])
             .agg(n_rows=("path", "size"),
                  n_paths=("unique_path", "nunique"),
                  best_min_weight=("min_weight", "max"),
                  median_min_weight=("min_weight", "median"),
                  min_hops=("n_edges", "min"),
                  max_hops=("n_edges", "max"),
                  n_distinct_chains=("intermediates", "nunique"),
                  n_clock_relay_paths=("n_clock_intermediates",
                                       lambda s: int((s > 0).sum())),
                  n_untyped_relay_paths=("n_untyped_relays",
                                         lambda s: int((s > 0).sum())),
                  modes=("mode", lambda s: "+".join(sorted(set(s))))
                  ).reset_index())
    top = (paths.groupby(["dataset", "volume", "source_group", "target"])
           ["first_relay"].agg(lambda s: s.value_counts().index[0])
           .rename("top_first_relay").reset_index())
    chain = (paths.groupby(["dataset", "volume", "source_group", "target"])
             ["intermediates"].agg(
                 lambda s: s.value_counts().index[0] if len(s) else "")
             .rename("top_chain").reset_index())
    pairs = pairs.merge(top, on=["dataset", "volume", "source_group",
                                 "target"], how="left")
    pairs = pairs.merge(chain, on=["dataset", "volume", "source_group",
                                   "target"], how="left")
    # Typed-relay sensitivity: a path through an `Unknown` intermediate is
    # kept in the main tables (drop_untyped=False, the 77 convention) but its
    # relay identity is not interpretable. Quote the typed-only value when
    # the relay matters. FAFB/male-CNS have zero such paths; BANC does not.
    typed = paths[paths["typed"]]
    tk = ["dataset", "volume", "source_group", "target"]
    tstats = (typed.groupby(tk)
              .agg(n_typed_paths=("unique_path", "nunique"),
                   best_typed_min_weight=("min_weight", "max"),
                   top_typed_first_relay=("first_relay",
                                          lambda s: (s.value_counts().index[0]
                                                     if len(s) else "")))
              .reset_index())
    pairs = pairs.merge(tstats, on=tk, how="left")
    pairs["n_typed_paths"] = pairs["n_typed_paths"].fillna(0).astype(int)
    pairs["typed_share"] = (pairs["n_typed_paths"] /
                            pairs["n_paths"].replace(0, pd.NA)).astype(float)
    pairs = pairs.sort_values(["best_min_weight", "n_paths"],
                              ascending=False).reset_index(drop=True)
    targets = (paths.groupby(["dataset", "volume", "target"])
               .agg(n_paths=("unique_path", "nunique"),
                    best_min_weight=("min_weight", "max"),
                    n_source_groups=("source_group", "nunique"),
                    groups=("source_group",
                            lambda s: "+".join(sorted(set(s)))),
                    min_hops=("n_edges", "min"),
                    max_hops=("n_edges", "max"))
               .reset_index()
               .sort_values(["best_min_weight", "n_paths"],
                            ascending=False).reset_index(drop=True))
    return paths, pairs, targets


def shared_table(pairs):
    if pairs.empty:
        return pd.DataFrame()
    wide_best = pairs.pivot_table(
        index=["source_group", "target"], columns="volume",
        values="best_min_weight", aggfunc="max")
    wide_n = pairs.pivot_table(
        index=["source_group", "target"], columns="volume",
        values="n_paths", aggfunc="sum")
    w = wide_best.copy()
    for v in LABEL.values():
        if v not in w.columns:
            w[v] = pd.NA
    w = w.reindex(columns=list(LABEL.values()))
    w["volumes"] = w.notna().sum(axis=1)
    for v in LABEL.values():
        w[f"n_{v}"] = wide_n[v] if v in wide_n.columns else pd.NA
    w = w.reset_index()
    w = w.sort_values(["volumes", "source_group", "target"],
                      ascending=[False, True, True]).reset_index(drop=True)
    return w


def mode_diff(paths):
    rows = []
    for ds in DATASETS:
        d = paths[paths["dataset"] == ds]
        b = set(d.loc[d["mode"] == "budgeted", "unique_path"])
        c = set(d.loc[d["mode"] == "corridor", "unique_path"])
        rows.append({
            "dataset": ds, "volume": LABEL[ds],
            "budgeted_unique": len(b), "corridor_unique": len(c),
            "shared_unique": len(b & c), "budgeted_only": len(b - c),
            "corridor_only": len(c - b), "union_unique": len(b | c),
        })
    return pd.DataFrame(rows)


def write_small_tables(census, pairs, targets, summary, shared, diff, paths,
                       out_dir, top_n=100):
    out_dir.mkdir(parents=True, exist_ok=True)
    census.to_csv(out_dir / "18_r7r8_census.csv", index=False)
    summary.to_csv(out_dir / "18_r7r8_clock_summary.csv", index=False)
    if not shared.empty:
        shared.to_csv(out_dir / "18_r7r8_clock_shared.csv", index=False)
    diff.to_csv(out_dir / "18_r7r8_budgeted_vs_corridor.csv", index=False)
    for ds in DATASETS:
        stem = ABBREV[ds]
        p = pairs[pairs["dataset"] == ds] if not pairs.empty else pairs
        t = targets[targets["dataset"] == ds] if not targets.empty else targets
        if not p.empty:
            p.to_csv(out_dir / f"18_r7r8_clock_pairs_{stem}.csv", index=False)
        if not t.empty:
            t.to_csv(out_dir / f"18_r7r8_clock_targets_{stem}.csv",
                     index=False)
    if not pairs.empty:
        cols = ["dataset", "volume", "source_group", "target", "n_paths",
                "n_typed_paths", "typed_share", "best_min_weight",
                "best_typed_min_weight", "top_first_relay",
                "top_typed_first_relay"]
        pairs[cols].to_csv(out_dir / "18_r7r8_clock_typed_only.csv",
                           index=False)
    if not paths.empty:
        top = (paths.sort_values(["min_weight", "n_edges"],
                                 ascending=[False, True])
               .groupby(["dataset", "mode"], group_keys=False)
               .head(top_n))
        top.to_csv(out_dir / "18_r7r8_clock_top_paths.csv", index=False)


def main():
    ap = argparse.ArgumentParser(
        description="80 — R7/R8 to clock complete paths, budgeted + corridor")
    ap.add_argument("--stamp", default="v1")
    ap.add_argument("--pilot", type=int, default=None,
                    help="sample N R7 and N R8 per dataset (wiring check)")
    ap.add_argument("--reuse-run", default=None,
                    help="read an existing run folder instead of running")
    ap.add_argument("--max-paths-bodyid", type=int, default=0,
                    help="StrongestFirst path budget; 0 = auto (1M)")
    ap.add_argument("--edge-budget", type=int, default=1_000_000)
    ap.add_argument("--corridor-mode", default="both",
                    help="off|complete|auto|both|fast (default both)")
    ap.add_argument("--no-deliverables", action="store_true",
                    help="write only into the run folder (for pilots)")
    args = ap.parse_args()
    logf = log
    logf(f"[80] R7/R8 -> clock complete paths — "
         f"{datetime.now():%Y-%m-%d %H:%M:%S} stamp={args.stamp} "
         f"pilot={args.pilot}")

    census, pools, labels, excluded = build_source_pools()
    run_pools = _pilot_pools(pools, args.pilot) if args.pilot else pools
    n_src = sum(len(run_pools[d][g]) for d in DATASETS for g in ("R7", "R8"))
    logf(f"[80] run pool {n_src} source bodyIds "
         f"(pilot={args.pilot})")
    root, dropped, runtime, timings = run_paths(
        run_pools, args.stamp, args.pilot, logf, reuse=args.reuse_run,
        max_paths=args.max_paths_bodyid, edge_budget=args.edge_budget,
        corridor_mode=args.corridor_mode)
    taus = _tau_table(root)

    frames, corridor = [], {}
    for ds in DATASETS:
        corridor[ds] = _corridor_status(root, ds)
        f = extract(ds, root, labels, logf)
        if not f.empty:
            frames.append(f)
    if not frames:
        cs.fail("no kept paths in any volume")
    paths = pd.concat(frames, ignore_index=True)
    paths, pairs, targets = aggregate(paths)
    diff = mode_diff(paths)
    shared = shared_table(pairs)

    src_counts = {ds: {g: len(run_pools[ds][g]) for g in ("R7", "R8")}
                  for ds in DATASETS}
    summ = []
    for ds in DATASETS:
        d = paths[paths["dataset"] == ds]
        b = d[d["mode"] == "budgeted"]
        c = d[d["mode"] == "corridor"]
        t = taus.get(ds, {})
        summ.append({
            "dataset": ds, "volume": LABEL[ds],
            "pilot": bool(args.pilot),
            "source_r7": src_counts[ds]["R7"],
            "source_r8": src_counts[ds]["R8"],
            "source_total": src_counts[ds]["R7"] + src_counts[ds]["R8"],
            "excluded_r7r8_unclear": len(excluded[ds]),
            "clock_types_targeted": len(CLOCK),
            "clock_bodyids_targeted": 685,
            "budgeted_rows": len(b), "budgeted_unique": b["path"].nunique(),
            "corridor_rows": len(c), "corridor_unique": c["path"].nunique(),
            "union_unique": d["path"].nunique(),
            "pairs_reached_of_42": int(
                pairs.loc[pairs["dataset"] == ds, ["source_group", "target"]]
                .drop_duplicates().shape[0]) if not pairs.empty else 0,
            "clock_types_reached": int(d["target"].nunique()),
            "r7_targets_reached": int(
                d.loc[d["source_group"] == "R7", "target"].nunique()),
            "r8_targets_reached": int(
                d.loc[d["source_group"] == "R8", "target"].nunique()),
            "paths_untyped_relay": int((d["n_untyped_relays"] > 0).sum()),
            "untyped_relay_fraction": (
                float((d["n_untyped_relays"] > 0).mean()) if len(d) else None),
            "pairs_with_typed_route": int(
                pairs.loc[(pairs["dataset"] == ds) &
                          (pairs["n_typed_paths"] > 0),
                          ["source_group", "target"]]
                .drop_duplicates().shape[0]) if not pairs.empty else 0,
            "max_hops": int(d["n_edges"].max()),
            "best_min_weight": float(d["min_weight"].max()),
            "budget_bitten": t.get("strongest_first_budget_bitten"),
            "tau": t.get("tau"),
            "paths_complete": t.get("paths_complete"),
            "edge_budget_applied": t.get("edge_budget_applied"),
            "untyped_dropped_rows": t.get("untyped_dropped_rows"),
            "corridor_status": corridor[ds].get("status"),
        })
    summary = pd.DataFrame(summ)

    if args.pilot or args.no_deliverables:
        out_dir = root / "small_tables"
    else:
        out_dir = cs.PATH_TABLES
        out_dir.mkdir(parents=True, exist_ok=True)
    write_small_tables(census, pairs, targets, summary, shared, diff, paths,
                       out_dir)
    # Full kept paths live in the ignored run folder, one table per mode.
    bulk_dir = root / "tables"
    bulk_dir.mkdir(exist_ok=True)
    for ds in DATASETS:
        d = paths[paths["dataset"] == ds]
        for mode in ("budgeted", "corridor"):
            m = d[d["mode"] == mode]
            if not m.empty:
                m.to_csv(bulk_dir / f"18_r7r8_clock_paths_"
                         f"{ABBREV[ds]}_{mode}.csv", index=False)
    logf(f"[80] small tables -> {out_dir}")
    logf(f"[80] full kept paths -> {bulk_dir}")

    # ---- manifest + record -------------------------------------------------
    top_lines = []
    for ds in DATASETS:
        p = pairs[pairs["dataset"] == ds].head(5) if not pairs.empty else pairs
        lines = [f"{r.source_group}->{r.target} via {r.top_first_relay} "
                 f"({r.best_min_weight:g} synapses, {r.n_paths} paths, "
                 f"{r.min_hops}-{r.max_hops} hops)"
                 for r in p.itertuples()]
        top_lines.append(f"- {LABEL[ds]}: " + "; ".join(lines))
    census_text = census.to_string(index=False)
    manifest = {
        "script": "analysis/80_r7r8_to_clock_paths.py",
        "operation": "R7/R8 photoreceptors -> 21 settled clock types, "
                     "complete paths at synapse>=3, max_interlayer=3, "
                     "budgeted Complete + corridor Fast lane",
        "stamp": args.stamp, "pilot": bool(args.pilot),
        "run_folder": str(root.relative_to(be.PROJECT)),
        "backend": "coana.FindNeuronConnection per volume (the Paths "
                   "engine the Cross-dataset > Paths tab delegates to), "
                   "path_mode='all', pathfinding='StrongestFirst', "
                   "max_interlayer=3, threshold=3, corridor_mode='both', "
                   "skip_bodyId=True, pathN_to_show=500 (visualization cap)",
        "runtime_s_by_dataset": timings,
        "source_definition": {
            "R7": list(FAMILY["R7"]), "R8": list(FAMILY["R8"]),
            "excluded": list(EXCLUDED),
            "native_labels": labels,
            "counts": {LABEL[d]: src_counts[d] for d in DATASETS},
            "excluded_counts": {LABEL[d]: len(excluded[d])
                                for d in DATASETS},
        },
        "definitions": {
            "source_groups": "R7 = R7/R7p/R7y/R7d/R7_unclear; "
                             "R8 = R8/R8p/R8y/R8d/R8_unclear; "
                             "R7R8_unclear excluded",
            "typed_relay": "a path whose intermediate types contain no "
                           "`Unknown` token; the main tables keep untyped "
                           "relays (drop_untyped=False, the 77 convention), "
                           "the typed-only table removes them",
            "budgeted": "Complete pipeline, tau-bounded when the 1M path "
                        "budget bites",
            "corridor": "Fast lane sampled witness table at the asked "
                        "threshold, not a bodyId path census",
        },
        "budget": {
            "max_paths_bodyid": args.max_paths_bodyid or "auto(1000000)",
            "graph_edge_limit_bodyid": args.edge_budget,
            "taus": taus,
            "corridor": {LABEL[d]: corridor[d] for d in DATASETS},
        },
        "summaries": summary.to_dict(orient="records"),
        "mode_difference": diff.to_dict(orient="records"),
        "gates": [
            "R7/R8 native labels exactly the known family (unknown fails)",
            "no bodyId collision across volumes",
            "label map re-pivots to 685 clock bodyIds",
            "every kept path source is an R7/R8 native label",
            "every kept path target is one of the 21 clock labels",
            "every kept path has <= 4 edges",
            "weights count equals edges and min_weight == min(weights)",
        ],
        "dropped_backend_kwargs": dropped or None,
        "runtime_min": round(runtime / 60, 2),
    }
    record_md = [
        f"# 80 — R7/R8 photoreceptors to the clock, complete paths  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Which type-level routes lead from R7 and R8 "
        "photoreceptors to the 21 settled clock types in FAFB, male-CNS and "
        "BANC, at synapse >= 3 and at most three intermediate layers — and "
        "what do the budgeted Complete pipeline and the corridor (Fast) lane "
        "each recover?",
        "",
        "**Method.** One cross-dataset Complete-Paths run "
        "(`path_mode='all'`, `pathfinding='StrongestFirst'`, "
        "`max_interlayer=3`, standard `>=3`, `corridor_mode='both'`). "
        "Source = every R7/R8-family bodyId of the three volumes; target = "
        "the 685 clock bodyIds of `53`'s LabelMapper. Native naming is kept "
        "in the census; R7/R8 are grouped post hoc.",
        "",
        "**Source census.**",
        "```",
        census_text,
        "```",
        "male-CNS's `R7R8_unclear` is excluded from both groups and "
        "disclosed above; no other volume carries it.",
        "",
        "**Run accounting (budgeted mode).** " + "; ".join(
            f"{LABEL[d]}: tau {taus.get(d, {}).get('tau')}, budget bitten "
            f"{taus.get(d, {}).get('strongest_first_budget_bitten')}, "
            f"paths_complete {taus.get(d, {}).get('paths_complete')}, "
            f"edge budget applied "
            f"{taus.get(d, {}).get('edge_budget_applied')}"
            for d in DATASETS) + ".",
        "",
        "**Corridor lane.** " + "; ".join(
            f"{LABEL[d]}: {corridor[d].get('status')}"
            for d in DATASETS) + ". The corridor table is a sampled witness "
        "table of validated type-level corridors, not a bodyId path census "
        "and not a connection weight; route-only rows are therefore "
        "'not in the budgeted output', not 'absent from the true path set'.",
        "",
        "**Results per volume.** " + "; ".join(
            f"{LABEL[d]} {int(summary.loc[summary.dataset == d, 'pairs_reached_of_42'].iloc[0])}"
            f"/42 group-pairs over "
            f"{int(summary.loc[summary.dataset == d, 'clock_types_reached'].iloc[0])}"
            f"/21 clock types; union "
            f"{int(summary.loc[summary.dataset == d, 'union_unique'].iloc[0])} "
            f"unique type paths (budgeted "
            f"{int(summary.loc[summary.dataset == d, 'budgeted_unique'].iloc[0])}"
            f", corridor "
            f"{int(summary.loc[summary.dataset == d, 'corridor_unique'].iloc[0])})"
            for d in DATASETS) + ".",
        "",
        "**Top five group-pairs per volume (by best bottleneck).**",
        *top_lines,
        "",
        "**Typed-relay sensitivity.** " + "; ".join(
            f"{LABEL[d]} {int(summary.loc[summary.dataset == d, 'paths_untyped_relay'].iloc[0])}"
            f" of {int(summary.loc[summary.dataset == d, 'budgeted_rows'].iloc[0] + summary.loc[summary.dataset == d, 'corridor_rows'].iloc[0])}"
            f" kept paths use an `Unknown` relay, and "
            f"{int(summary.loc[summary.dataset == d, 'pairs_with_typed_route'].iloc[0])}"
            f"/42 group-pairs keep a typed route"
            for d in DATASETS) + ". `18_r7r8_clock_typed_only.csv` gives each "
        "pair's typed path count and best typed bottleneck; quote that value "
        "when the relay's identity matters.",
        "",
        "**Deliverables.** `18_r7r8_census.csv`, "
        "`18_r7r8_clock_pairs_<ds>.csv`, "
        "`18_r7r8_clock_targets_<ds>.csv`, "
        "`18_r7r8_clock_summary.csv`, `18_r7r8_clock_shared.csv`, "
        "`18_r7r8_budgeted_vs_corridor.csv`, "
        "`18_r7r8_clock_typed_only.csv`, "
        "`18_r7r8_clock_top_paths.csv`.",
        f"**Run bulk.** {root.relative_to(be.PROJECT)} (ignored); full kept "
        "path tables under its `tables/`.",
    ]
    record = cs.write_record(
        f"{be.PRODUCER}-r7r8-to-clock-{args.stamp}", manifest,
        record_md_lines=record_md, dropped_kwargs=dropped or None)
    logf(f"[80] record: {record}")
    logf("[80] ALL GATES GREEN")


if __name__ == "__main__":
    main()
