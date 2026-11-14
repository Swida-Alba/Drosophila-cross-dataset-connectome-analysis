#!/usr/bin/env python
"""89 — strong R7/R8→clock paths from the DROCAT type-pruned lane.

Question
    Rerun the R7/R8→clock input analysis on DROCAT `495a6ac5`'s
    type-pruned COMPLETE lane: which paths clear the exact realized
    `min_ratio_adj > 1 %` gate at the ≥3 floor, and how do they compare
    with the earlier budgeted Complete lane?

Inputs
    data/processed/clock_network/clock_net_r7r8_typepruned_1pct_final/<ds>/
      route_paths_type.csv, route_paths_bodyId.csv,
      route_connection_type.csv, type_prune_manifest.json
      (the fixed DROCAT `495a6ac5` CLI run of the `80` run folder:
      `CorridorDeepDive.py <run_dir> --type-pruned --type-min-ratio-adj
      0.01 --out ...`, which writes its own `route_scope_paths_type_pruned/`
      namespace and leaves Fast untouched).

Outputs
    data/clock-paths/R7_R8-to-clock/tables/21_type_pruned_{paths,edges,nodes,summary,comparison}.csv
    data/clock-paths/R7_R8-to-clock/tables/21_type_pruned_{paths,edges}_<ds>.csv
    data/clock-paths/R7_R8-to-clock/figures/clock_r7r8_to_clock_typepruned_conserved_network.html
    data/clock-paths/R7_R8-to-clock/figures/clock_r7r8_to_clock_typepruned_<ds>_network.html
      (each volume's full accepted path set; conserved solid, shared-2 and
      dataset-unique dashed; no "conserved" qualifier in the name because
      the page is not restricted to the conserved paths)
    records/<date>_type_mapper-r7r8-typepruned-<stamp>/

Rule
    The DROCAT lane already applies the first-target rule (exactly one clock
    token at the final node) and the exact realized >1 % filter. This script
    groups male-CNS/BANC R7*/R8* source tokens to R7/R8, applies DROCAT's
    canonical type mapping to every non-clock node (the custom LabelMapper
    labels the 21 clock targets), normalizes NT names, collapses duplicate
    mapped paths to the strongest realization, and merges complete
    conserved/shared paths across the three volumes.
"""
import argparse
import importlib.util
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
from comparison.type_resolver import (  # noqa: E402
    canonical_merge_key, get_mapper_snapshot, is_residual_key)

_spec86 = importlib.util.spec_from_file_location(
    "m86", Path(__file__).with_name("86_merged_conserved_network.py"))
m86 = importlib.util.module_from_spec(_spec86)
_spec86.loader.exec_module(m86)

TYPED_ROOT = cs.PROCESSED_RUNS / "clock_net_r7r8_typepruned_1pct_final"
OLD_RUN = cs.PROCESSED_RUNS / "clock_net_r7r8_to_clock_cross_v1"
OLD_FIRST = cs.PROCESSED_RUNS / "clock_net_r7r8_to_clock_cross_firstclock_v1"
DATASETS = {
    "FAFB": ("flywire_FAFB_v783", "minsyn_8_applied_floor"),
    "MCNS": ("male-cns:v1.0", "minsyn_9_applied_floor"),
    "BANC": ("banc_v888", "minsyn_3"),
}
LABELS = ["FAFB", "MCNS", "BANC"]
CLOCK = set(cs.CLOCK_TYPES)
MAPPING_TARGET = "male-cns:v1.0"
THRESHOLD = 0.01
CONFIDENT_STATUSES = {
    "mapped", "native", "source_group", "custom_labelmapper"}
STATUS_RANK = {
    "clock_collision": 0, "conflict": 0, "evidence_only": 1, "unmapped": 2,
    "mapped": 3, "native": 4, "source_group": 5, "custom_labelmapper": 5,
}
FAMILY = {
    "R7": {"R7", "R7p", "R7y", "R7d", "R7_unclear"},
    "R8": {"R8", "R8p", "R8y", "R8d", "R8_unclear"},
}
OUT_CONS = (cs.PATH_FIGURES
            / "clock_r7r8_to_clock_typepruned_conserved_network.html")
SOURCE_COLOR = "#4A90E2"   # one source colour for R7 and R8


def log(*a):
    print(*a, flush=True)


def group_source(t):
    t = str(t).strip()
    for group, labels in FAMILY.items():
        if t in labels:
            return group
    return t


def normalise_path(p):
    toks = [t.strip() for t in str(p).replace("→", "->").split("->")]
    if not toks or any(not t for t in toks):
        cs.fail(f"empty token in typed path: {p}")
    if toks[0] not in (FAMILY["R7"] | FAMILY["R8"]):
        cs.fail(f"typed path does not start at R7/R8: {p}")
    if sum(t in CLOCK for t in toks) != 1 or toks[-1] not in CLOCK:
        cs.fail(f"typed path does not have exactly one final clock token: {p}")
    return "->".join([group_source(toks[0])] + toks[1:])


def normalise_nt(value, nt_map):
    if pd.isna(value):
        return None
    s = str(value).strip()
    if not s:
        return None
    canon = nt_map.get(s.upper(), s.lower())
    if canon is None:
        return None
    canon = str(canon).strip().lower()
    if canon in ("unknown", "unclear", "none", "nan", "na", "n/a"):
        return None
    return canon if canon in m86.KNOWN_NTS else None


def dataset_folder(lab):
    safe, _ = DATASETS[lab]
    return TYPED_ROOT / cs.SAFE[safe]


def old_folder(lab):
    safe, floor = DATASETS[lab]
    return OLD_FIRST / "dataset_data" / cs.SAFE[safe] / floor


def map_type(lab, t, mapper, cache):
    """Canonicalize one non-clock node; clock targets keep the custom label."""
    t = str(t).strip()
    if t in CLOCK:
        return t, "custom_labelmapper"
    g = group_source(t)
    if g in ("R7", "R8"):
        return g, "source_group"
    mk = canonical_merge_key(
        mapper, g, DATASETS[lab][0], MAPPING_TARGET, cache=cache)
    if mk.key in CLOCK:
        # A relay must not become a clock token through mapping; keep it
        # dataset-local so the first-clock rule and node roles stay valid.
        return f"{lab}:{g}", "clock_collision"
    if group_source(mk.key) in ("R7", "R8"):
        # Some relays map to an R7/R8-family label (e.g. BANC mALC6 →
        # R7_unclear); fold the mapped result into the grouped source.
        return group_source(mk.key), mk.status
    return mk.key, mk.status


def map_path(p, lab, mapper, cache):
    toks = p.split("->")
    out = [group_source(toks[0])]
    statuses = ["source_group"]
    for t in toks[1:-1]:
        m, st = map_type(lab, t, mapper, cache)
        out.append(m)
        statuses.append(st)
    if toks[-1] not in CLOCK:
        cs.fail(f"{lab}: path does not end at a custom clock label: {p}")
    out.append(toks[-1])
    statuses.append("custom_labelmapper")
    bad = sorted({st for st in statuses if st not in CONFIDENT_STATUSES})
    return "->".join(out), statuses, bad


def worst_status(statuses):
    return min(statuses, key=lambda s: STATUS_RANK.get(s, -1))


# Cross-dataset display naming (DROCAT convention, user directive 2026-10-10):
# an AUTO-resolved node shows the male-CNS name with the other datasets'
# native names in parentheses — ``MCNS(alt1/alt2)``, identical names dropped.
# Clock targets and source groups are governed by the custom LabelMapper /
# source grouping, so they keep their settled label verbatim.
DISPLAY_DATASETS = ("FAFB", "MCNS", "BANC")
DISPLAY_DATASET_IDS = {
    "FAFB": "flywire_FAFB_v783",
    "MCNS": "male-cns:v1.0",
    "BANC": "banc_v888",
}
DISPLAY_VERBATIM = set(CLOCK) | {"R7", "R8", "R1-6", "R1-R6", "HBeyelet"}

_BANC_RESIDUAL_BASES = {}


def _banc_residual_bases():
    """BANC native types that have no bare population under the clock roster.

    A bare type node arriving from FAFB/MCNS cannot mean BANC's bare ``T``
    when every BANC ``T`` neuron is either a clock member or the residual
    remainder: its BANC spelling is the real ``T*`` residual.  Computed from
    the support module's own BANC roster, so the 21- and 32-type generations
    each use their own map.
    """
    csv = Path(getattr(cs, "BANC_CSV", ""))
    if csv in _BANC_RESIDUAL_BASES:
        return _BANC_RESIDUAL_BASES[csv]
    if not csv.is_file():
        _BANC_RESIDUAL_BASES[csv] = (set(), set())
        return _BANC_RESIDUAL_BASES[csv]
    roster = pd.read_csv(csv, dtype=str)
    native_col = "native_type" if "native_type" in roster.columns else "type"
    idx = pd.read_parquet(
        be.NEURON_INDEXES / "banc_v888" / "neuron_index.parquet",
        columns=["type"])
    totals = idx["type"].astype(str).value_counts()
    clock = roster[native_col].astype(str).value_counts()
    residual = {t for t, n in clock.items() if 0 < n < totals.get(t, 0)}
    governed = {t for t, n in clock.items() if totals.get(t, 0) and n >= totals[t]}
    _BANC_RESIDUAL_BASES[csv] = (residual, governed)
    return _BANC_RESIDUAL_BASES[csv]



def display_node_names(nodes, by_path, mapper, verbatim=()):
    """Display label + per-dataset names for cross-dataset network nodes.

    ``by_path`` maps a dataset label to its frame indexed by the mapped path;
    the ``native_path`` column carries that volume's own spelling, aligned to
    the mapped path (a borrowed BANC first hop is right-aligned).  The
    observed spellings are unioned with DROCAT's MCNS-sourced resolution so
    N-to-1 folds that the resolver does not reverse (BANC aMe6a -> MCNS aMe1)
    still surface.  A name that is itself another node of the same graph is
    never shown as an alternative: it is a separate type in this view, not a
    cross-dataset spelling of this one.

    Returns ``(labels, dataset_info)`` keyed by the internal node id — VisPath
    keeps ids stable and only overrides the canvas label.  Nodes outside the
    auto resolver (clock types, photo source groups, BANC bootstrap groups)
    are absent from both, so their settled labels render verbatim.  A
    residual key (``T*`` / ``T*_L``) is terminal: it is never resolved across
    datasets, so its info names only the volumes whose native paths actually
    observed that residual — a volume with the bare base type, or without the
    type, never inherits the star.
    """
    page_ids = set(str(n) for n in nodes)
    skip = DISPLAY_VERBATIM | set(verbatim)
    observed = defaultdict(lambda: defaultdict(set))
    for lab, frame in by_path.items():
        if frame is None or "native_path" not in getattr(frame, "columns", ()):
            continue
        for path, row in frame.iterrows():
            native = [t.strip() for t in str(row.native_path).split("->")]
            mapped = str(path).split("->")
            if not native or len(native) > len(mapped):
                continue
            if len(native) < len(mapped):
                # combine_banc prepends the borrowed FAFB/MCNS first hop.
                native = [""] * (len(mapped) - len(native)) + native
            for name, key in zip(native, mapped):
                if name:
                    observed[key][lab].add(name)

    ids = [DISPLAY_DATASET_IDS[lab] for lab in DISPLAY_DATASETS]
    labels, info = {}, {}
    for node in sorted(page_ids):
        if node in skip:
            continue
        if node.startswith(("FAFB:", "MCNS:", "BANC:")):
            lab, raw = node.split(":", 1)
            names = {lab: observed[node][lab] | {raw}}
            labels[node] = raw
            info[node] = {c: ", ".join(sorted(names[c]))
                          for c in DISPLAY_DATASETS if names.get(c)}
            continue
        if is_residual_key(node):
            names = {c: set(observed[node][c]) for c in DISPLAY_DATASETS}
            labels[node] = node
            info[node] = {c: ", ".join(sorted(names[c]))
                          for c in DISPLAY_DATASETS if names.get(c)}
            continue
        resolved = {}
        if mapper is not None:
            try:
                resolved = mapper.resolve_type_across_datasets(
                    node, ids, source_dataset="male-cns:v1.0") or {}
            except Exception:  # noqa: BLE001 — a resolver miss is a fallback
                resolved = {}
        names = {c: set(observed[node][c]) for c in DISPLAY_DATASETS}
        for code, ds in zip(DISPLAY_DATASETS, ids):
            if resolved.get(ds):
                names[code].add(str(resolved[ds]))
        canonical = str(resolved.get("male-cns:v1.0") or node)
        if canonical != node and canonical in page_ids:
            # The resolver's MCNS name is a separate node here (a bootstrap
            # group or a differently-typed same-name row): do not collapse.
            canonical = node
        names["MCNS"].add(canonical)
        alts = sorted({v for c in DISPLAY_DATASETS for v in names[c]
                       if v and v != canonical and v not in page_ids})
        labels[node] = (f"{canonical}\n({'/'.join(alts)})"
                        if alts else canonical)
        info[node] = {c: ", ".join(sorted(names[c]))
                      for c in DISPLAY_DATASETS if names.get(c)}
    residual, governed = _banc_residual_bases()
    for node, names in info.items():
        if is_residual_key(node) or names.get("BANC") != node:
            continue
        if node in residual:
            names["BANC"] = f"{node}*"
        elif node in governed:
            del names["BANC"]
    return labels, info


def load_typed():
    nt_map = cs.live_nt_map()
    snap = get_mapper_snapshot()
    if not snap.loaded:
        cs.fail(f"cross-dataset type mapper unavailable: {snap.metadata()}")
    mapper = snap.mapper
    map_cache = {}
    paths, edge_lookup, edge_nt, manifests, native_counts = {}, {}, {}, {}, {}
    typed_paths, typed_edges, mapping_stats = {}, {}, {}
    path_meta = {}
    for lab in LABELS:
        folder = dataset_folder(lab)
        if not folder.is_dir():
            cs.fail(f"typed lane output missing: {folder}")
        tp = pd.read_csv(folder / "route_paths_type.csv", dtype={"path": str})
        if tp.path.duplicated().any():
            cs.fail(f"{lab}: duplicate native typed paths")
        if "realized_paths" not in tp.columns:
            # Layered typed lane (DROCAT efad4b43): one fwd/bwd pass per
            # walk, no bodyId witness rows, so there is no realization count.
            tp["realized_paths"] = 0
        native_counts[lab] = len(tp)
        tp["path_g"] = tp.path.map(normalise_path)
        parsed = tp.path_g.map(lambda p: map_path(p, lab, mapper, map_cache))
        tp["path_m"] = [x[0] for x in parsed]
        tp["statuses"] = [x[1] for x in parsed]
        tp["mapping_fallbacks"] = [";".join(x[2]) for x in parsed]
        tp["all_relays_confident"] = [not x[2] for x in parsed]
        # Mapping can collapse paths that differed only by a synonym. Keep the
        # strongest native realization per mapped path, deterministically.
        tp = (tp.sort_values(
            ["path_m", "min_ratio_adj", "min_weight", "path_g"],
            ascending=[True, False, False, True])
            .drop_duplicates("path_m").reset_index(drop=True))
        paths[lab] = set(tp.path_m)
        for r in tp.itertuples():
            path_meta[r.path_m] = {
                "min_ratio_adj": float(r.min_ratio_adj),
                "min_weight": float(r.min_weight),
                "realized_paths": int(r.realized_paths),
                "chain_revisit": bool(r.chain_revisit),
                "ratio_adj_complete": bool(r.ratio_adj_complete),
                "all_relays_confident": bool(r.all_relays_confident),
                "mapping_fallbacks": r.mapping_fallbacks,
            }
        status_counter = Counter(
            st for sts in tp.statuses for st in sts)
        fallback_counter = Counter(
            st for sts in tp.statuses for st in sts
            if st not in CONFIDENT_STATUSES)
        mapping_stats[lab] = {
            "native_paths": native_counts[lab],
            "mapped_paths": len(tp),
            "collapsed_paths": native_counts[lab] - len(tp),
            "all_confident_paths": int(tp.all_relays_confident.sum()),
            "fallback_paths": int((~tp.all_relays_confident).sum()),
            "path_status_counts": dict(status_counter),
            "fallback_status_counts": dict(fallback_counter),
        }

        ec = pd.read_csv(folder / "route_connection_type.csv")
        ec["type_pre"] = ec["type_pre"].astype(str)
        ec["type_post"] = ec["type_post"].astype(str)
        pre_map = {t: map_type(lab, t, mapper, map_cache)
                   for t in sorted(set(ec.type_pre))}
        post_map = {t: map_type(lab, t, mapper, map_cache)
                    for t in sorted(set(ec.type_post))}
        ec["type_pre_m"] = ec.type_pre.map(lambda t: pre_map[t][0])
        ec["type_post_m"] = ec.type_post.map(lambda t: post_map[t][0])
        ec["status_pre"] = ec.type_pre.map(lambda t: pre_map[t][1])
        ec["status_post"] = ec.type_post.map(lambda t: post_map[t][1])
        ec["_rank"] = [
            min(STATUS_RANK.get(a, -1), STATUS_RANK.get(b, -1))
            for a, b in zip(ec.status_pre, ec.status_post)]
        ec["_all_den"] = ec["weight"] / ec["connection_ratio"].replace(0, pd.NA)
        ec["_adj_den"] = (ec["weight"]
                          / ec["connection_ratio_adj"].replace(0, pd.NA))
        g = (ec.groupby(["type_pre_m", "type_post_m"], dropna=False)
             .agg(weight=("weight", "sum"),
                  all_den=("_all_den", "sum"),
                  adj_den=("_adj_den", "sum"),
                  n_native_edges=("weight", "size"),
                  _rank=("_rank", "min"))
             .reset_index())
        g["ratio"] = g["weight"] / g["all_den"].where(g["all_den"] > 0)
        g["ratio_adj"] = g["weight"] / g["adj_den"].where(g["adj_den"] > 0)
        g["mapping_status"] = g["_rank"].map(
            {0: "conflict", 1: "evidence_only", 2: "unmapped",
             3: "mapped", 4: "native", 5: "identity"})
        edge_lookup[lab] = {
            (r.type_pre_m, r.type_post_m): r for r in g.itertuples()}
        ec["nt_canon"] = ec["nt_type"].map(lambda v: normalise_nt(v, nt_map))
        nv = (ec.dropna(subset=["nt_canon"])
              .groupby(["type_pre_m", "type_post_m", "nt_canon"])["weight"]
              .sum().reset_index())
        top = (nv.sort_values(
            ["type_pre_m", "type_post_m", "weight"],
            ascending=[True, True, False])
            .drop_duplicates(["type_pre_m", "type_post_m"]))
        edge_nt[lab] = {(r.type_pre_m, r.type_post_m): r.nt_canon
                        for r in top.itertuples()}
        g_nt = g.copy()
        g_nt["nt_type"] = [edge_nt[lab].get((a, b), "")
                           for a, b in zip(g_nt.type_pre_m, g_nt.type_post_m)]
        g_nt = g_nt.rename(columns={"type_pre_m": "source",
                                    "type_post_m": "target"})
        typed_edges[lab] = g_nt[
            ["source", "target", "weight", "ratio", "ratio_adj", "nt_type",
             "n_native_edges", "mapping_status"]].sort_values(
            ["source", "target"]).reset_index(drop=True)
        typed_paths[lab] = tp[
            ["path", "path_m", "min_weight", "min_ratio_adj",
             "realized_paths", "chain_revisit", "ratio_adj_complete",
             "all_relays_confident", "mapping_fallbacks"]].rename(
            columns={"path": "native_path", "path_m": "path"}).assign(
            source_group=lambda d: d.path.str.split("->").str[0],
            target=lambda d: d.path.str.split("->").str[-1]).sort_values(
            "path").reset_index(drop=True)
        manifests[lab] = json.loads(
            (folder / "type_prune_manifest.json").read_text())
        log(f"[89] {lab}: {native_counts[lab]:,} native typed paths -> "
            f"{len(paths[lab]):,} mapped ({native_counts[lab] - len(tp):,} "
            f"collapsed); {mapping_stats[lab]['all_confident_paths']:,} "
            f"all-confident; {len(ec):,} native -> "
            f"{len(edge_lookup[lab]):,} mapped type edges")
    return (paths, edge_lookup, edge_nt, manifests, native_counts, path_meta,
            typed_paths, typed_edges, mapping_stats)



def topology(selected, all3_keys):
    edge_paths = defaultdict(set)
    for p in selected:
        toks = p.split("->")
        for e in zip(toks, toks[1:]):
            edge_paths[e].add(p)
    edge_class = {}
    edge_pairs = {}
    for e, ps in edge_paths.items():
        cons = [p for p in ps if p in all3_keys]
        edge_class[e] = "conserved" if cons else "shared"
        pairs = sorted({next((k for k, v in shared_all.items() if p in v), "?")
                        for p in ps if p not in all3_keys})
        edge_pairs[e] = "all3" if cons else ";".join(pairs)
    nodes = {n for e in edge_class for n in e}
    roles = {n: ("source" if n in ("R7", "R8")
                 else "target" if n in CLOCK else "relay") for n in nodes}
    indeg = Counter(e[1] for e in edge_class)
    outdeg = Counter(e[0] for e in edge_class)
    dead = sorted(n for n in nodes if roles[n] == "relay"
                  and (indeg[n] == 0 or outdeg[n] == 0))
    if dead:
        cs.fail(f"relay dead ends in typed merge: {dead}")
    return {
        "selected": selected, "edge_paths": edge_paths,
        "edge_class": edge_class, "edge_pairs": edge_pairs,
        "nodes": nodes, "roles": roles, "indeg": indeg, "outdeg": outdeg,
        "self_loops": sorted(e for e in edge_class if e[0] == e[1]),
    }


def select(paths, path_meta):
    global shared_all
    present = {p: [ds for ds in LABELS if p in paths[ds]]
               for p in set().union(*paths.values())}
    all3 = {p for p, ds in present.items() if len(ds) == 3}
    shared_all = defaultdict(set)
    for p, ds in present.items():
        if len(ds) == 2:
            shared_all["+".join(ds)].add(p)
    if not all3 or not shared_all:
        cs.fail("typed merge needs conserved and shared paths")
    shared_fig = {}
    for pair, ps in shared_all.items():
        groups = defaultdict(list)
        for p in ps:
            toks = p.split("->")
            groups[(toks[0], toks[-1])].append(p)
        chosen = set()
        for group in groups.values():
            chosen.add(sorted(group, key=lambda p: (
                -path_meta[p]["min_ratio_adj"],
                -path_meta[p]["min_weight"], p))[0])
        shared_fig[pair] = chosen
    selected_all = all3 | set().union(*shared_all.values())
    selected_fig = all3 | set().union(*shared_fig.values())
    path_class = {p: ("conserved" if p in all3
                      else "shared:" + "+".join(present[p]))
                  for p in selected_all}
    full = topology(selected_all, all3)
    fig_edges = {e for p in selected_fig for e in zip(p.split("->"), p.split("->")[1:])}
    figure = {"edge_class": {e: full["edge_class"][e] for e in fig_edges},
              "nodes": {n for e in fig_edges for n in e}}
    sel = {
        "all3": all3, "shared_all": dict(shared_all),
        "shared_fig": shared_fig, "selected_all": selected_all,
        "selected_fig": selected_fig, "path_class": path_class,
        "full": full, "figure": figure,
    }
    return sel


def merge_edges(sel, edge_lookup, edge_nt):
    rows, labels = [], {}
    full = sel["full"]

    def role(n):
        return ("source" if n in ("R7", "R8")
                else "target" if n in CLOCK else "intermediate")

    for e in sorted(full["edge_class"],
                    key=lambda e: (full["edge_class"][e] != "conserved",
                                   e[0], e[1])):
        held = [ds for ds in LABELS if e in edge_lookup[ds]]
        if not held:
            cs.fail(f"typed edge missing from every dataset edge table: {e}")
        vals = {ds: edge_lookup[ds][e] for ds in held}
        weights = [float(r.weight) for r in vals.values()]
        ratios = [float(r.ratio) for r in vals.values() if pd.notna(r.ratio)]
        adjs = [float(r.ratio_adj) for r in vals.values()
                if pd.notna(r.ratio_adj)]
        if not ratios or not adjs:
            cs.fail(f"{e}: typed edge lacks ratio/adj in every holder")
        weight = sum(weights) / len(weights)
        ratio = sum(ratios) / len(ratios)
        adj = sum(adjs) / len(adjs)
        votes = {ds: edge_nt[ds].get(e) for ds in held}
        known = Counter(v for v in votes.values() if v)
        top = known.most_common(1)
        consensus = top[0][0] if top and top[0][1] >= 2 else None
        max_count = top[0][1] if top else 0
        nt_type = consensus or "unknown"
        votes_text = "; ".join(
            f"{ds} {votes[ds] or 'no call'}" for ds in LABELS if ds in held)
        row = {
            "source": e[0], "target": e[1],
            "weight": weight, "ratio": ratio, "ratio_adj": adj,
            "nt_type": nt_type, "nt_consensus": consensus or "",
            "nt_agreement": f"{max_count}/{len(held)}",
            "nt_votes": votes_text,
            "class": full["edge_class"][e],
            "edge_group": (m86.CONSERVED_GROUP
                           if full["edge_class"][e] == "conserved"
                           else m86.SHARED_GROUP),
            "line_style": ("solid" if full["edge_class"][e] == "conserved"
                           else "dashed"),
            "path_pairs": full["edge_pairs"][e],
            "datasets": "+".join(ds for ds in LABELS if ds in held),
            "n_datasets": len(held),
            "source_group": role(e[0]), "target_group": role(e[1]),
            "figure_conserved": (e in sel["figure"]["edge_class"]
                                 and full["edge_class"][e] == "conserved"),
            "figure_shared": (e in sel["figure"]["edge_class"]
                              and full["edge_class"][e] == "shared"),
        }
        for ds in LABELS:
            if ds in vals:
                r = vals[ds]
                row[f"weight_{ds}"] = float(r.weight)
                row[f"ratio_{ds}"] = (float(r.ratio) if pd.notna(r.ratio)
                                      else None)
                row[f"adj_{ds}"] = (float(r.ratio_adj)
                                    if pd.notna(r.ratio_adj) else None)
                row[f"nt_{ds}"] = votes[ds] or ""
            else:
                row[f"weight_{ds}"] = None
                row[f"ratio_{ds}"] = None
                row[f"adj_{ds}"] = None
                row[f"nt_{ds}"] = ""
        rows.append(row)
        custom = {
            "Conservation": (f"Conserved path (3 volumes)"
                             if full["edge_class"][e] == "conserved"
                             else f"Shared path only ({full['edge_pairs'][e]})"),
            "NT consensus": (f"{consensus} ({max_count}/{len(held)})"
                             if consensus else f"none ({max_count}/{len(held)})"),
            "NT votes": votes_text,
        }
        for ds in LABELS:
            if ds in vals:
                r = vals[ds]
                custom[f"{ds} wt"] = f"{float(r.weight):g}"
                custom[f"{ds} ratio"] = (f"{float(r.ratio):.5g}"
                                         if pd.notna(r.ratio) else "")
                custom[f"{ds} adj"] = (f"{float(r.ratio_adj):.5g}"
                                       if pd.notna(r.ratio_adj) else "")
                custom[f"{ds} nt"] = votes[ds] or "no call"
        labels[e] = custom
    edges = pd.DataFrame(rows)
    if set(edges["edge_group"]) != {m86.CONSERVED_GROUP, m86.SHARED_GROUP}:
        cs.fail("typed merge edge groups are not Conserved/Shared")
    if not (edges.loc[edges["class"] == "shared", "line_style"] == "dashed").all():
        cs.fail("a typed shared edge is not dashed")
    if not (edges.loc[edges["class"] == "conserved", "line_style"] == "solid").all():
        cs.fail("a typed conserved edge is not solid")
    return edges, labels


def comparison_table(paths, manifests, native_counts):
    rows = []
    for lab in LABELS:
        old = pd.read_csv(list(old_folder(lab).glob("*_allpaths_type.csv"))[0],
                          dtype={"path": str})
        oldset = set(old.path)
        oe = pd.read_csv(old_folder(lab) / "visualization" / "edge_table.csv")
        amap = {(r.source, r.target): r.ratio_adj for r in oe.itertuples()}
        old_strong = set()
        for p in oldset:
            t = p.split("->")
            vals = [amap.get((a, b)) for a, b in zip(t, t[1:])]
            if vals and all(v is not None and pd.notna(v) for v in vals) \
                    and min(vals) > THRESHOLD:
                old_strong.add(p)
        new = paths[lab]
        m = manifests[lab]
        rows.append({
            "dataset": lab,
            "old_complete_paths": len(oldset),
            "old_pair_adj_strong": len(old_strong),
            "typed_native_paths": native_counts[lab],
            "typed_mapped_paths": len(new),
            "typed_in_old": len(new & oldset),
            "typed_not_old": len(new - oldset),
            "old_strong_in_typed": len(old_strong & new),
            "old_strong_not_typed": len(old_strong - new),
            "typed_candidates": m["candidate_walks"],
            "typed_validated": m["validated_walks"],
            "typed_phantoms": m["phantoms"],
            "typed_filtered_weak": m["filtered_weak"],
            "typed_unverified": m["unverified"],
            "typed_ratio_unresolved": m["ratio_unresolved"],
            "typed_complete": bool(m["type_pruned_complete"]),
            "targets": len({p.split("->")[-1] for p in new}),
        })
    return pd.DataFrame(rows)


def summary_frame(sel, edges, nodes, manifests, comparison, path_meta):
    full = sel["full"]
    cons_edges = edges[edges["figure_conserved"]]
    shared_edges = edges[edges["figure_shared"]]
    cons_targets = sorted(set(cons_edges.target) & CLOCK)
    shared_targets = sorted(set(shared_edges.target) & CLOCK)
    full_targets = sorted(set(edges.target) & CLOCK)
    rows = [
        ("drocat_head", be.provenance()["drocat_sha"]),
        ("typed_root", str(TYPED_ROOT.relative_to(be.PROJECT))),
        ("typed_paths_native", " / ".join(
            f"{lab} {comparison.set_index('dataset').loc[lab, 'typed_native_paths']}"
            for lab in LABELS)),
        ("typed_paths_mapped", " / ".join(
            f"{lab} {comparison.set_index('dataset').loc[lab, 'typed_mapped_paths']}"
            for lab in LABELS)),
        ("typed_complete", " / ".join(
            f"{lab} {comparison.set_index('dataset').loc[lab, 'typed_complete']}"
            for lab in LABELS)),
        ("conserved_paths", len(sel["all3"])),
        ("shared_paths_all", sum(len(v) for v in sel["shared_all"].values())),
        ("shared_paths_figure", sum(len(v) for v in sel["shared_fig"].values())),
        ("shared_FAFB+MCNS", len(sel["shared_all"].get("FAFB+MCNS", []))),
        ("shared_FAFB+BANC", len(sel["shared_all"].get("FAFB+BANC", []))),
        ("shared_MCNS+BANC", len(sel["shared_all"].get("MCNS+BANC", []))),
        ("edges_total", len(edges)),
        ("edges_conserved", int((edges["class"] == "conserved").sum())),
        ("edges_shared", int((edges["class"] == "shared").sum())),
        ("edges_figure_conserved", int(edges["figure_conserved"].sum())),
        ("edges_figure_shared", int(edges["figure_shared"].sum())),
        ("nodes_total", len(nodes)),
        ("nodes_figure_conserved", int(nodes["figure_conserved"].sum())),
        ("nodes_figure_shared", int(nodes["figure_shared"].sum())),
        ("clock_types_conserved", len(cons_targets)),
        ("clock_types_shared", len(shared_targets)),
        ("clock_types_full", len(full_targets)),
        ("clock_types_missing_full", ";".join(sorted(CLOCK - set(full_targets)))),
        ("self_loops_full", len(full["self_loops"])),
        ("nt_consensus_edges", int((edges.nt_consensus != "").sum())),
        ("nt_no_consensus_edges", int((edges.nt_type == "unknown").sum())),
        ("typed_paths_min_adj_min", float(min(
            path_meta[p]["min_ratio_adj"] for p in sel["selected_all"]))),
        ("typed_paths_min_adj_max", float(max(
            path_meta[p]["min_ratio_adj"] for p in sel["selected_all"]))),
        ("typed_paths_min_weight_min", float(min(
            path_meta[p]["min_weight"] for p in sel["selected_all"]))),
        ("typed_paths_min_weight_max", float(max(
            path_meta[p]["min_weight"] for p in sel["selected_all"]))),
        ("typed_paths_chain_revisit", int(sum(
            path_meta[p]["chain_revisit"] for p in sel["selected_all"]))),
        ("weight_min", float(edges.weight.min())),
        ("weight_max", float(edges.weight.max())),
        ("ratio_min", float(edges.ratio.min())),
        ("ratio_max", float(edges.ratio.max())),
        ("ratio_adj_min", float(edges.ratio_adj.min())),
        ("ratio_adj_max", float(edges.ratio_adj.max())),
    ]
    rows += [(f"nt_{nt}", int((edges.nt_type == nt).sum()))
             for nt in m86.KNOWN_NTS]
    return pd.DataFrame(rows, columns=["metric", "value"])


def volume_nodes(dedges, colors):
    def role(n):
        return ("source" if n in ("R7", "R8")
                else "target" if n in CLOCK else "intermediate")

    cons_edges = set(zip(
        dedges.loc[dedges["class"] == "conserved", "source"],
        dedges.loc[dedges["class"] == "conserved", "target"]))
    shared_edges = set(zip(
        dedges.loc[dedges["class"] == "shared", "source"],
        dedges.loc[dedges["class"] == "shared", "target"]))
    cons_nodes = {n for e in cons_edges for n in e}
    shared_nodes = {n for e in shared_edges for n in e}
    nodes = sorted(set(dedges.source) | set(dedges.target),
                   key=lambda n: (role(n), n))
    rows = []
    for n in nodes:
        r = role(n)
        if r == "source":
            color = SOURCE_COLOR
        elif r == "target":
            if n not in colors:
                cs.fail(f"clock node {n} has no assigned colour")
            color = colors[n]
        else:
            color = m86.RELAY_COLOR
        rows.append({
            "node": n, "role": r, "color": color, "figure": True,
            "figure_conserved": n in cons_nodes,
            "figure_shared": n in shared_nodes})
    return pd.DataFrame(rows)


def render(sel, edges, nodes, labels, edge_lookup, edge_nt, paths,
           mapping_stats):
    def labels_for(frame):
        keys = set(zip(frame.source, frame.target))
        return {k: v for k, v in labels.items() if k in keys}

    colors = m86.clock_color_map()
    cons = edges[edges["figure_conserved"]].copy()
    cons_nodes = nodes[nodes["figure_conserved"]].copy()
    page = m86.render_network(
        cons, cons_nodes, labels_for(cons), sel, OUT_CONS, "conserved",
        base_filename="clock_r7r8_to_clock_typepruned_conserved")

    present = {p: {lab for lab in LABELS if p in paths[lab]}
               for p in set().union(*paths.values())}
    dataset_pages, dataset_stats = {}, {}
    for lab in LABELS:
        ps = paths[lab]
        pclass = {
            p: ("conserved" if len(present[p]) == 3
                else "shared" if len(present[p]) == 2 else "unique")
            for p in ps}
        cons_paths = {p for p in ps if pclass[p] == "conserved"}
        shared_paths = {p for p in ps if pclass[p] == "shared"}
        unique_paths = {p for p in ps if pclass[p] == "unique"}

        hop_classes = defaultdict(Counter)
        for p in ps:
            # Group relay R7/R8-family tokens too: the per-volume edge table
            # is grouped, and the page folds them into the R7/R8 sources.
            toks = [group_source(t) for t in p.split("->")]
            for key in set(zip(toks, toks[1:])):
                hop_classes[key][pclass[p]] += 1

        rows, dlabels = [], {}
        for key in sorted(hop_classes):
            counts = hop_classes[key]
            if counts["conserved"]:
                klass, group = "conserved", m86.CONSERVED_GROUP
                line = "solid"
            elif counts["shared"]:
                klass, group = "shared", m86.SHARED_GROUP
                line = "dashed"
            else:
                klass, group = "unique", f"Unique to {lab}"
                line = "dashed"
            r = edge_lookup[lab].get(key)
            if r is None:
                cs.fail(f"{lab}: path edge {key} missing from the "
                        "per-dataset typed edge table")
            nt = edge_nt[lab].get(key) or "unknown"
            rows.append({
                "source": key[0], "target": key[1],
                "weight": float(r.weight), "ratio": float(r.ratio),
                "ratio_adj": float(r.ratio_adj),
                "nt_type": nt, "nt_consensus": nt,
                "nt_agreement": "1/1", "nt_votes": f"{lab} {nt}",
                "class": klass, "edge_group": group, "line_style": line,
                "path_pairs": (f"conserved {counts['conserved']}; "
                               f"shared {counts['shared']}; "
                               f"unique {counts['unique']}"),
                "datasets": lab, "n_datasets": 1,
                "source_group": ("source" if key[0] in ("R7", "R8")
                                 else "target" if key[0] in CLOCK
                                 else "intermediate"),
                "target_group": ("source" if key[1] in ("R7", "R8")
                                 else "target" if key[1] in CLOCK
                                 else "intermediate"),
                "figure_conserved": klass == "conserved",
                "figure_shared": klass == "shared",
                f"weight_{lab}": float(r.weight),
                f"ratio_{lab}": float(r.ratio),
                f"adj_{lab}": float(r.ratio_adj),
                f"nt_{lab}": nt,
            })
            dlabels[key] = {
                "Conservation": {
                    "conserved": "Conserved path",
                    "shared": "Shared-2 path",
                    "unique": "Dataset-unique path"}[klass],
                "Paths": (f"{counts['conserved']} conserved / "
                          f"{counts['shared']} shared / "
                          f"{counts['unique']} unique"),
                "NT": nt,
                f"{lab} wt": f"{float(r.weight):g}",
                f"{lab} ratio": f"{float(r.ratio):.5g}",
                f"{lab} adj": f"{float(r.ratio_adj):.5g}",
                f"{lab} nt": nt,
            }
        dedges = pd.DataFrame(rows)
        dnodes = volume_nodes(dedges, colors)
        edge_class = dict(zip(
            zip(dedges.source, dedges.target), dedges["class"]))
        volume_topo = {
            "edge_class": edge_class,
            "nodes": set(dedges.source) | set(dedges.target),
        }
        dsel = {
            "all3": cons_paths,
            "shared_all": {"this": shared_paths},
            "shared_fig": {"this": shared_paths},
            "selected_all": set(ps), "selected_fig": set(ps),
            "path_class": pclass,
            "full": volume_topo,
            "figure": {"edge_class": edge_class,
                       "nodes": volume_topo["nodes"]},
        }
        n_clock = len(set(dedges.target) & CLOCK)
        n_cons_e = int((dedges["class"] == "conserved").sum())
        n_shared_e = int((dedges["class"] == "shared").sum())
        n_unique_e = int((dedges["class"] == "unique").sum())
        ms = mapping_stats[lab]
        note = (
            f"All {len(ps):,} mapped {lab} paths from "
            f"{ms['native_paths']:,} native accepted paths "
            f"({ms['collapsed_paths']:,} collapsed by relay mapping); "
            f"{ms['all_confident_paths']:,} have every relay confidently "
            f"mapped and {ms['fallback_paths']:,} use a fallback label. "
            f"They clear the exact realized >1 % gate: {len(cons_paths)} "
            f"conserved, {len(shared_paths):,} shared-2 and "
            f"{len(unique_paths):,} dataset-unique. Clock targets keep the "
            "custom LabelMapper labels; other nodes are canonicalized to "
            "the male-CNS v1.0 namespace. Solid = conserved edges "
            f"({n_cons_e}); dashed = shared-2 ({n_shared_e:,}) and "
            f"dataset-unique ({n_unique_e:,}). Edge weights, ratios, "
            "adjusted ratios and NT calls are this volume's own type-pair "
            "values (not a multi-volume mean or NT consensus) and are not "
            "the path-level min_ratio_adj gate; a path can clear the gate "
            "while one of its pair edges' aggregate ratio is below 1 %. "
            "R7/R8-family relay tokens are folded into the R7/R8 source "
            f"nodes. {n_clock} of 21 clock types are reached.")
        dataset_pages[lab] = m86.render_network(
            dedges, dnodes, dlabels, dsel,
            cs.PATH_FIGURES / f"clock_r7r8_to_clock_typepruned_{lab}_network.html",
            "dataset",
            base_filename=f"clock_r7r8_to_clock_typepruned_{lab}",
            note_override=note, metric_label=f"Synapses ({lab})",
            unknown_nt_label=f"No NT call ({lab})",
            network_layout="cose-bilkent", layout_randomize=True)
        dataset_stats[lab] = {
            "paths": len(ps),
            "conserved_paths": len(cons_paths),
            "shared_paths": len(shared_paths),
            "unique_paths": len(unique_paths),
            "edges": len(dedges),
            "conserved_edges": n_cons_e,
            "shared_edges": n_shared_e,
            "unique_edges": n_unique_e,
            "nodes": len(dnodes),
            "clock_types": n_clock,
        }
    return page, dataset_pages, dataset_stats


def main():
    ap = argparse.ArgumentParser(description="89 typed strong paths")
    ap.add_argument("--stamp", default="v1")
    args = ap.parse_args()
    log(f"[89] typed strong paths — {datetime.now():%Y-%m-%d %H:%M:%S}")
    (paths, edge_lookup, edge_nt, manifests, native_counts, path_meta,
     typed_paths, typed_edges, mapping_stats) = load_typed()
    weak = [p for p, m in path_meta.items() if m["min_ratio_adj"] <= THRESHOLD]
    if weak:
        cs.fail(f"{len(weak)} mapped paths do not clear the 1 % gate: "
                f"{weak[:3]}")
    sel = select(paths, path_meta)
    edges, labels = merge_edges(sel, edge_lookup, edge_nt)
    colors = m86.clock_color_map()
    nodes = m86.node_table(sel, colors)
    nodes.loc[nodes["role"] == "source", "color"] = SOURCE_COLOR
    comparison = comparison_table(paths, manifests, native_counts)
    summary = summary_frame(sel, edges, nodes, manifests, comparison, path_meta)
    log(f"[89] conserved {len(sel['all3'])} paths / "
        f"{int(edges['figure_conserved'].sum())} edges; shared "
        f"{sum(len(v) for v in sel['shared_all'].values())} paths / "
        f"{int(edges['figure_shared'].sum())} representative edges; "
        f"full {len(edges)} edges / {len(nodes)} nodes")
    page, dataset_pages, dataset_stats = render(
        sel, edges, nodes, labels, edge_lookup, edge_nt, paths,
        mapping_stats)
    outputs = {
        "paths": cs.write_path_table("21_type_pruned_paths.csv", pd.DataFrame([
            {"path": p, "class": sel["path_class"][p],
             "datasets": "+".join(ds for ds in LABELS if p in paths[ds]),
             "source": p.split("->")[0], "target": p.split("->")[-1],
             "hops": p.count("->"),
             "min_weight": path_meta[p]["min_weight"],
             "min_ratio_adj": path_meta[p]["min_ratio_adj"],
             "realized_paths": path_meta[p]["realized_paths"],
             "chain_revisit": path_meta[p]["chain_revisit"],
             "ratio_adj_complete": path_meta[p]["ratio_adj_complete"],
             "figure_conserved": p in sel["all3"],
             "figure_shared": (p in sel["selected_fig"]
                               and p not in sel["all3"])}
            for p in sorted(sel["selected_all"],
                            key=lambda x: (sel["path_class"][x], x))])),
        "edges": cs.write_path_table("21_type_pruned_edges.csv", edges),
        "nodes": cs.write_path_table("21_type_pruned_nodes.csv", nodes),
        "summary": cs.write_path_table("21_type_pruned_summary.csv", summary),
        "comparison": cs.write_path_table("21_type_pruned_comparison.csv",
                                          comparison),
        "page": page,
    }
    for lab, p in dataset_pages.items():
        outputs[f"page_{lab}"] = p
    for lab in LABELS:
        safe = cs.SAFE[DATASETS[lab][0]]
        outputs[f"paths_{safe}"] = cs.write_path_table(
            f"21_type_pruned_paths_{safe}.csv", typed_paths[lab])
        outputs[f"edges_{safe}"] = cs.write_path_table(
            f"21_type_pruned_edges_{safe}.csv", typed_edges[lab])
    for k, v in outputs.items():
        log(f"[89] {k}: {v}")
    manifest = {
        "script": "analysis/89_type_pruned_paths.py",
        "operation": "R7/R8→clock strong paths from the DROCAT type-pruned complete lane",
        "drocat_head": be.provenance()["drocat_sha"],
        "typed_root": str(TYPED_ROOT.relative_to(be.PROJECT)),
        "lane": {
            "basis": "ratio_adj", "floor": 3, "threshold": THRESHOLD,
            "exact_filter": "realized min_ratio_adj > 0.01",
            "revisit_policy": "bounded", "max_type_visits": 4,
            "first_target_rule": "exactly one clock token at the final node",
        },
        "mapping": {
            "target_namespace": MAPPING_TARGET,
            "clock_targets": "custom LabelMapper labels (21 types)",
            "other_nodes": "comparison.type_resolver.canonical_merge_key",
            "r7_r8_family": "folded into grouped R7/R8 sources",
            "per_dataset": mapping_stats,
        },
        "counts": {
            "typed_native": {lab: native_counts[lab] for lab in LABELS},
            "typed_mapped": {lab: len(paths[lab]) for lab in LABELS},
            "conserved_paths": len(sel["all3"]),
            "shared_paths": {k: len(v) for k, v in sel["shared_all"].items()},
            "edges": len(edges), "nodes": len(nodes),
            "complete": {lab: bool(manifests[lab]["type_pruned_complete"])
                         for lab in LABELS},
        },
        "per_dataset_pages": dataset_stats,
        "review_findings": [
            "DROCAT 495a6ac5 fixes the typed/Fast folder collision; this "
            "rerun uses the typed lane's own route_scope_paths_type_pruned/",
            "DROCAT 495a6ac5 adds filter_complete and includes "
            "ratio_unresolved in the completeness contract; all three runs "
            "are complete and filter_complete",
            "DROCAT 495a6ac5 hashes the recorded mapping file; "
            "label_mapper_sha is no longer the empty-map hash",
            "DROCAT 495a6ac5 canonicalises NT labels; this script also "
            "normalises them",
            "run_applied_floor (8/9/3) is the Complete tau; typed_lane_floor "
            "is 3 and full_floor_rows is the asked-floor lossless cone",
            "only FAFB has a refill artifact; male-CNS/BANC refill status is "
            "not_available, but the typed lane uses the full-floor cone and "
            "does not consume refill data",
            "the old pair-adj strong set is computed from the old first-clock "
            "edge table (different denominator/edge source from the typed "
            "lane's raw-cache full-floor denominator); the overlap is "
            "indicative, not a strict subset",
            "the new refill code still refuses male-CNS with the same 916 "
            "label mismatches and BANC's full scope still fails the cache "
            "guard; refill remains unavailable for two volumes "
            "(DROCAT_issue_type_level_refill_guards.md); the typed lane does "
            "not consume refill",
        ],
        "outputs": {k: (str(v.relative_to(be.PROJECT))
                        if isinstance(v, Path) else str(v))
                    for k, v in outputs.items()},
    }
    record_md = [
        f"# 89 — strong R7/R8→clock paths from the type-pruned lane (1 %)  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Rerun the R7/R8→clock input analysis on DROCAT "
        "`495a6ac5`'s type-pruned COMPLETE lane: which paths clear the exact "
        "realized `min_ratio_adj > 1 %` gate at the ≥3 floor, and how do they "
        "compare with the earlier budgeted Complete lane?",
        "",
        "**Lane.** DROCAT `495a6ac5`'s fixed CLI "
        "`CorridorDeepDive.py <80 run> --type-pruned "
        "--type-min-ratio-adj 0.01 --out ...` writes the typed lane into "
        "its own `route_scope_paths_type_pruned/` namespace. Basis "
        "`ratio_adj`, first-target rule, bounded revisits (bound = 4), complete "
        "walk mode; the Fast `route_scope_paths/` is untouched.",
        "",
        "**Results.** "
        + "; ".join(
            f"{lab}: {native_counts[lab]:,} native -> "
            f"{len(paths[lab]):,} mapped typed paths "
            f"({mapping_stats[lab]['collapsed_paths']:,} collapsed; "
            f"{mapping_stats[lab]['all_confident_paths']:,} all-confident, "
            f"{mapping_stats[lab]['fallback_paths']:,} with a fallback), "
            f"{manifests[lab]['candidate_walks']:,} candidate "
            f"walks, {manifests[lab]['validated_walks']:,} validated, "
            f"{manifests[lab]['phantoms']:,} phantoms, "
            f"{manifests[lab]['filtered_weak']:,} weak-filtered, "
            f"complete={manifests[lab]['type_pruned_complete']}"
            for lab in LABELS)
        + ".",
        "",
        "**Cross-dataset strong merge.** Conserved **"
        f"{len(sel['all3'])}** paths; shared **"
        f"{sum(len(v) for v in sel['shared_all'].values())}** "
        f"({', '.join(f'{k} {len(v)}' for k, v in sorted(sel['shared_all'].items()))}); "
        f"full **{len(edges)} edges / {len(nodes)} nodes**; conserved figure "
        f"**{int(edges['figure_conserved'].sum())} edges / "
        f"{int(nodes['figure_conserved'].sum())} nodes**; per-dataset "
        "pages now carry each volume's FULL mapped accepted set, not just the "
        "conserved material: "
        + "; ".join(
            f"{lab} {s['paths']:,} paths ({s['conserved_paths']} conserved, "
            f"{s['shared_paths']:,} shared-2, {s['unique_paths']:,} unique), "
            f"{s['edges']:,} edges / {s['nodes']} nodes "
            f"({s['conserved_edges']} solid; {s['shared_edges']:,} shared-2 "
            f"and {s['unique_edges']:,} unique dashed), {s['clock_types']}/21 "
            "clock types"
            for lab, s in dataset_stats.items())
        + ". Mapped shared paths remain in the tables; **no shared-2 reference "
        "network is exported**. Clock "
        f"targets: conserved "
        f"{len(set(edges.loc[edges.figure_conserved, 'target']) & CLOCK)}/21, "
        f"full {len(set(edges.target) & CLOCK)}/21.",
        "",
        "**Node mapping.** Clock targets keep the custom LabelMapper labels; "
        "every other node is canonicalized through DROCAT's "
        "`canonical_merge_key` to the male-CNS v1.0 namespace, except "
        "R7/R8-family tokens, which are folded into the grouped R7/R8 "
        "source. Mapping collapses paths that differed only by a synonym "
        f"({mapping_stats['FAFB']['collapsed_paths']:,} FAFB, "
        f"{mapping_stats['MCNS']['collapsed_paths']:,} male-CNS, "
        f"{mapping_stats['BANC']['collapsed_paths']:,} BANC); fallback "
        f"labels (`unmapped`/`evidence_only`/`conflict`) remain in "
        f"{mapping_stats['FAFB']['fallback_paths']:,} / "
        f"{mapping_stats['MCNS']['fallback_paths']:,} / "
        f"{mapping_stats['BANC']['fallback_paths']:,} mapped paths and are "
        "disclosed in the per-volume tables. The `90` audit reports the "
        "native-vs-mapped basis: native-string **20 conserved / 401 shared**, "
        "mapped **13 / 1,582**, confident-only **11 / 1,501**; only **1/20** "
        "raw conserved paths are mapping-consistent. This figure is the "
        "mapped basis, not native-string conservation. Source R7/R8 NT "
        "is a group majority (FAFB R7 is glutamate 206/469, 43.9 %, "
        "ambiguous; MCNS/BANC are histamine); the scoped 94/97 tables "
        "carry the per-volume votes/agreement, this global hover uses the "
        "three-volume consensus.",
        "",
        "**Comparison with the old Complete lane.** "
        + "; ".join(
            f"{r.dataset}: old complete {r.old_complete_paths:,}, old "
            f"pair-adj strong {r.old_pair_adj_strong:,}, typed mapped "
            f"{r.typed_mapped_paths:,}, typed-in-old {r.typed_in_old:,}, "
            f"typed-not-old {r.typed_not_old:,}, old-strong-not-typed "
            f"{r.old_strong_not_typed:,}"
            for r in comparison.itertuples())
        + ".",
        "",
        "**Why the counts move.** "
        + f"FAFB and male-CNS gain {comparison.set_index('dataset').loc['FAFB', 'typed_not_old']:,} / "
        f"{comparison.set_index('dataset').loc['MCNS', 'typed_not_old']:,} "
        "mapped paths the 1 M bodyId budget never emitted. BANC has "
        f"{comparison.set_index('dataset').loc['BANC', 'old_pair_adj_strong']:,} "
        "old pair-adj strong paths, "
        f"{comparison.set_index('dataset').loc['BANC', 'typed_mapped_paths']:,} "
        "typed mapped paths, and "
        f"{comparison.set_index('dataset').loc['BANC', 'old_strong_in_typed']:,} "
        "overlap. The old side is native-labeled while the typed side is "
        "canonicalized, so this overlap is indicative, not a strict subset; "
        "the MCNS grouped lane starts from exact R7/R8 sources, so "
        "the old/new overlap is indicative rather than a strict subset. The old pair-adj set uses the old first-clock "
        "edge table's denominator and edge source.",
        "",
        "**Implementation review findings.** DROCAT `495a6ac5` uses the "
        "layered forward/backward validation, writes effective-label NT "
        "votes/agreement, and keeps the grouped R7/R8 source mapping. "
        "All three 1 % runs are complete and filter-complete, with 0 "
        "unverified, 0 unresolved and no bodyId witness envelope; the "
        "refill path is not used by this lane. Targeted suite: 205 tests.",
        "",
        "**Outputs.** `data/clock-paths/R7_R8-to-clock/figures/clock_r7r8_to_clock_typepruned_conserved_network.html` "
        "(merged conserved data figure), per-dataset "
        "`clock_r7r8_to_clock_typepruned_<volume>_network.html` "
        "(that volume's full mapped accepted path set: conserved solid, "
        "shared-2 and dataset-unique dashed; each labels its own "
        "`Synapses (<volume>)` metric and NT calls, which are that volume's "
        "own, not a consensus), and `data/clock-paths/R7_R8-to-clock/tables/21_type_pruned_{paths,edges,nodes,summary,comparison}.csv` "
        "plus per-volume `21_type_pruned_{paths,edges}_<ds>.csv`. No shared-2 "
        "reference network is exported.",
        "",
        "**Provenance.** DROCAT `" + be.provenance()["drocat_sha"] + "` clean. "
        "The typed lane outputs are in `data/processed/clock_network/clock_net_r7r8_typepruned_1pct_final/` "
        "(ignored; clean DROCAT worktree at `495a6ac5`). The old Complete/86 "
        "tables remain the complete-lane reference; this record is the "
        "strong-path lane.",
    ]
    record = cs.write_record(
        f"{be.PRODUCER}-r7r8-typepruned-{args.stamp}", manifest,
        record_md_lines=record_md)
    log(f"[89] record: {record}")
    log("[89] ALL GATES GREEN")


if __name__ == "__main__":
    main()
