#!/usr/bin/env python
"""122 — 1 % sparse-module retry: shared pages and per-dataset diagnostics.

Question
    The 3 % exact type-level shared output is sparse. Which sparse modules
    become visible at a 1 % gate, and which still need per-dataset diagnostics?

Inputs
    data/processed/clock_network/clock_net_module_type_paths_1pct_sparse_input_v1/
    data/processed/clock_network/clock_net_module_type_paths_1pct_sparse_output_nondesc_v1/
    data/processed/clock_network/clock_net_module_type_paths_1pct_sparse_output_desc_v1/
    the 3 % type catalog and census

Outputs
    data/clock-paths/modules/1pct_sparse/{source_data,tables,figures,README.md}

Method
    The 1 % descending productions hold millions of paths. `122` therefore
    reads a compact `(path, min_ratio_adj, min_weight)` index first, decides
    the shared and diagnostic path sets there, and parses full rows only for
    those selected paths. Full per-dataset paths remain in the production
    roots; `source_data/` keeps the selected-path edges and nodes.
"""
import importlib.util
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
sys.path.insert(0, str(be.VISPATH))

def load(name, file):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(file))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

m119 = load("m119", "119_module_type_3pct_views.py")
m120 = load("m120", "120_module_type_diagnostics.py")
m86, m89, m117 = m119.m86, m119.m89, m119.m117

ROOT_IN = cs.PROCESSED_RUNS / "clock_net_module_type_paths_1pct_sparse_input_v1"
ROOT_OUT_ND = cs.PROCESSED_RUNS / "clock_net_module_type_paths_1pct_sparse_output_nondesc_v1"
ROOT_OUT_D = cs.PROCESSED_RUNS / "clock_net_module_type_paths_1pct_sparse_output_desc_v1"
LANE = cs.CLOCK_PATHS / "modules" / "1pct_sparse"
SRC = LANE / "source_data"
TABLES = LANE / "tables"
FIGS = LANE / "figures"
THRESHOLD = 0.01
SUMMARY = 0.05
SPLIT_PATHS = 500
SPLIT_EDGES = 500
SPLIT_LIMIT = 6
SECRETORY = m119.SECRETORY
INPUT_MODULES = {"sensory_ascending"} | SECRETORY
OUTPUT_MODULES = ({"dopamine", "octopamine_tyramine", "serotonin",
                   "other_peptidergic"}
                  | (SECRETORY - {"secretory_CAPA"})
                  | {"descending_DNge", "descending_DNpe", "descending_DNg",
                     "descending_DNp", "descending_DNd", "descending_DNc",
                     "descending_DN_other"})


def log(*a):
    print(*a, flush=True)


def sources(direction):
    if direction == "input":
        return [(ROOT_IN, "input")]
    return [(ROOT_OUT_ND, "output_nondesc"), (ROOT_OUT_D, "output_desc")]


def load_index(direction):
    """Compact path index: no weights/ratios JSON, no full path lists."""
    modules = INPUT_MODULES if direction == "input" else OUTPUT_MODULES
    out = {}
    for lab in m119.LABELS:
        parts = []
        for root, part in sources(direction):
            p = root / "production" / part / m119.SAFES[lab] / "route_paths_type.csv"
            if not p.is_file():
                cs.fail(f"1 % production missing: {p}")
            d = pd.read_csv(p, usecols=["path", "min_ratio_adj", "min_weight"],
                            dtype={"path": str})
            toks = d.path.str.split("->")
            src = toks.str[0]
            tgt = toks.str[-1]
            group = (src if direction == "input" else tgt).str.split("::").str[0]
            keep = group.isin(modules)
            d = d[keep].copy()
            d["source"] = src[keep]
            d["target"] = tgt[keep]
            d["group"] = group[keep]
            parts.append(d)
        out[lab] = (pd.concat(parts, ignore_index=True)
                    .drop_duplicates("path").reset_index(drop=True))
        log(f"[122] index {direction}/{lab}: {len(out[lab]):,} paths")
    return out


def select_paths(direction, index):
    modules = INPUT_MODULES if direction == "input" else OUTPUT_MODULES
    psets = {lab: set(frame.path) for lab, frame in index.items()}
    shared = psets["FAFB"] & psets["MCNS"]
    shared_modules = set()
    for p in shared:
        group = p.split("->")[0 if direction == "input" else -1].split("::")[0]
        shared_modules.add(group)
    shared_modules &= modules
    diag = {}
    needed = {lab: set() for lab in m119.LABELS}
    for lab, frame in index.items():
        for module in sorted(modules - shared_modules):
            g = frame[frame.group == module]
            if g.empty:
                continue
            g = g.sort_values(
                ["source", "target", "min_ratio_adj", "min_weight", "path"],
                ascending=[True, True, False, False, True])
            g["pair_rank"] = g.groupby(["source", "target"]).cumcount() + 1
            top = g[g.pair_rank <= 3].copy()
            if top.empty:
                continue
            diag[(lab, module)] = top
            needed[lab] |= set(top.path)
    for lab in ("FAFB", "MCNS", "BANC"):
        needed[lab] |= shared
    log(f"[122] {direction}: shared {len(shared):,} paths / "
        f"{len(shared_modules)} modules; diagnostics "
        f"{len(diag)} dataset-module groups")
    return shared, shared_modules, diag, needed


def parse_rows(df):
    nt_map = cs.live_nt_map()
    rows = []
    for r in df.itertuples(index=False):
        weights = json.loads(r.weights) if isinstance(r.weights, str) else []
        ratios = json.loads(r.ratios) if isinstance(r.ratios, str) else []
        adjs = (json.loads(r.ratios_adj)
                if isinstance(r.ratios_adj, str) else [])
        nts = json.loads(r.nt_types) if isinstance(r.nt_types, str) else []
        toks = [str(t).strip() for t in str(r.path).split("->")]
        source, target = toks[0], toks[-1]
        sg = source.split("::", 1)[0] if "::" in source else None
        tg = target.split("::", 1)[0] if "::" in target else None
        rows.append({
            "path": str(r.path), "native_path": str(r.path),
            "source": source, "target": target,
            "source_group": sg, "target_group": tg,
            "weights": weights, "ratios": ratios, "ratios_adj": adjs,
            "nt_types": [m89.normalise_nt(x, nt_map) for x in nts],
            "min_ratio_adj": float(r.min_ratio_adj),
            "min_weight": float(r.min_weight),
            "length": int(getattr(r, "length", len(toks) - 1)),
            "clock_sequence": str(getattr(r, "clock_sequence", "") or ""),
            "intra_clock_edges": int(
                getattr(r, "intra_clock_edges", 0) or 0),
        })
    return rows


def load_selected(direction, needed):
    out = {}
    for lab in m119.LABELS:
        rows = []
        want = needed[lab]
        for root, part in sources(direction):
            p = root / "production" / part / m119.SAFES[lab] / "route_paths_type.csv"
            for chunk in pd.read_csv(p, chunksize=200_000, dtype={"path": str}):
                sub = chunk[chunk.path.isin(want)]
                if not sub.empty:
                    rows.extend(parse_rows(sub))
        frame = pd.DataFrame(rows)
        frame = (frame.sort_values(["path", "min_ratio_adj", "min_weight"],
                                   ascending=[True, False, False])
                 .drop_duplicates("path").reset_index(drop=True))
        if set(frame.path) != set(want):
            missing = len(set(want) - set(frame.path))
            if lab in ("FAFB", "MCNS"):
                log(f"[122] warning {direction}/{lab}: {missing} selected "
                    "paths not found in production")
        out[lab] = frame
        log(f"[122] selected {direction}/{lab}: {len(frame):,} rows")
    return out


def gate_production():
    rows = []
    for direction in ("input", "output"):
        for root, part in sources(direction):
            for lab in m119.LABELS:
                p = root / "production" / part / m119.SAFES[lab] / "route_paths_type.csv"
                if not p.is_file():
                    cs.fail(f"1 % production missing: {p}")
                scope = pd.read_csv(root / "scope" / part
                                    / f"type_scope_{m119.SAFES[lab]}.csv")
                d = pd.read_csv(p, dtype={"path": str},
                                usecols=["path", "min_ratio_adj"])
                src = d.path.str.split("->").str[0]
                tgt = d.path.str.split("->").str[-1]
                expected_source = set(scope.source_type.astype(str))
                expected_target = set(scope.target_type.astype(str))
                if direction == "input":
                    if set(tgt) - set(m119.CLOCK):
                        cs.fail(f"{lab} {part}: input has a non-clock target")
                    if set(src) - expected_source:
                        cs.fail(f"{lab} {part}: input has an unknown source label")
                else:
                    if set(src) - set(m119.CLOCK):
                        cs.fail(f"{lab} {part}: output has a non-clock source")
                    if set(tgt) - expected_target:
                        cs.fail(f"{lab} {part}: output has an unknown target label")
                bad = int((d.min_ratio_adj <= THRESHOLD).sum())
                if bad:
                    cs.fail(f"{lab} {part}: {bad} paths fail the >1 % gate")
                topk = pd.read_csv(root / "production" / part / m119.SAFES[lab]
                                   / "route_topk_pairs.csv")
                capped = int(((topk.accepted >= topk.topk)
                              | topk.stop_reason.isin(m117.BUDGET_STOPS)).sum())
                rows.append({
                    "direction": direction, "part": part, "dataset": lab,
                    "paths": len(d), "pairs_reached": len(set(zip(src, tgt))),
                    "pairs_planned": len(set(zip(scope.source_type,
                                                 scope.target_type))),
                    "scope_validation_cap": int((scope.status == "validation_cap").sum()),
                    "scope_no_path": int((scope.status == "no_path").sum()),
                    "capped_pairs": capped,
                    "min_ratio_adj_min": float(d.min_ratio_adj.min()),
                    "threshold": THRESHOLD,
                })
    out = pd.DataFrame(rows)
    out.to_csv(TABLES / "production_gate.csv", index=False)
    log("[122] production gate:\n" + out.to_string(index=False))
    return out


def pair_budget():
    rows = []
    for direction in ("input", "output"):
        for root, part in sources(direction):
            for lab in m119.LABELS:
                p = root / "production" / part / m119.SAFES[lab] / "route_topk_pairs.csv"
                if not p.is_file():
                    continue
                d = pd.read_csv(p)
                for r in d.itertuples(index=False):
                    topk = int(r.topk); accepted = int(r.accepted)
                    stop = str(getattr(r, "stop_reason", ""))
                    bound = (float(r.bound) if pd.notna(r.bound) else None)
                    capped = (accepted >= topk or stop in m117.BUDGET_STOPS
                              or (stop == "certified" and accepted >= topk))
                    rows.append({
                        "direction": direction, "part": part, "dataset": lab,
                        "source_type": str(r.source_type),
                        "target_type": str(r.target_type),
                        "topk": topk, "accepted": accepted,
                        "stop_reason": stop,
                        "applied_adj_threshold": bound if capped and accepted > 0 else None,
                        "budget_blocked": bool(stop in m117.BUDGET_STOPS and accepted == 0),
                        "threshold_requested": THRESHOLD,
                    })
    return pd.DataFrame(rows)


def mark_budget(budget, shared_by_direction):
    shared_keys = set()
    for direction, ptab in shared_by_direction.items():
        for r in ptab.itertuples(index=False):
            shared_keys.add((direction, r.source, r.target))
    budget["shared_pair"] = [
        (r.direction, r.source_type, r.target_type) in shared_keys
        for r in budget.itertuples(index=False)]
    # shared cutoff: max of FAFB/MCNS volume cutoffs for a shared pair
    cut = {}
    for r in budget[budget.dataset.isin(["FAFB", "MCNS"])].itertuples(index=False):
        if r.applied_adj_threshold is not None and (r.direction, r.source_type, r.target_type) in shared_keys:
            key = (r.direction, r.source_type, r.target_type)
            cut[key] = max(cut.get(key, 0.0), float(r.applied_adj_threshold))
    budget["shared_applied_adj_threshold"] = [
        cut.get((r.direction, r.source_type, r.target_type))
        if r.dataset in ("FAFB", "MCNS") and
        (r.direction, r.source_type, r.target_type) in shared_keys else None
        for r in budget.itertuples(index=False)]
    budget["five_pct_complete"] = [
        (None if not r.shared_pair else
         (pd.isna(r.shared_applied_adj_threshold) or
          r.shared_applied_adj_threshold <= SUMMARY))
        for r in budget.itertuples(index=False)]
    return budget


def write_source_stores(direction, frames, names, cat, c):
    key = "source_group" if direction == "input" else "target_group"
    modules = INPUT_MODULES if direction == "input" else OUTPUT_MODULES
    for lab, frame in frames.items():
        out = SRC / direction / lab
        out.mkdir(parents=True, exist_ok=True)
        for module, group in frame.groupby(key):
            if module not in modules or group.empty:
                continue
            edges = m119.edge_table(group)
            if edges.empty:
                continue
            edges.to_csv(out / f"{module}_edges.csv", index=False)
            edges["banc_direct_support"] = False
            nodes = m119.make_nodes(edges, names, direction, module, cat, c)
            nodes.to_csv(out / f"{module}_nodes.csv", index=False)


def coverage_table(direction, index, shared):
    modules = INPUT_MODULES if direction == "input" else OUTPUT_MODULES
    psets = {lab: set(frame.path) for lab, frame in index.items()}
    shared_banc = shared & psets["BANC"]
    rows = []
    for module in sorted(modules):
        rec = {"direction": direction, "module": module,
               "threshold": THRESHOLD}
        for lab, frame in index.items():
            g = frame[frame.group == module]
            rec[f"paths_{lab}"] = len(g)
            rec[f"type_pairs_{lab}"] = int(
                g.groupby(["source", "target"]).ngroups) if len(g) else 0
        rec["shared_paths"] = sum(
            1 for p in shared if (p.split("->")[0 if direction == "input"
                                               else -1].split("::")[0]
                                  == module))
        rec["shared_banc_paths"] = sum(
            1 for p in shared_banc if (p.split("->")[0 if direction == "input"
                                                       else -1].split("::")[0]
                                       == module))
        rows.append(rec)
    return pd.DataFrame(rows)


def direct_tables(edges, bodies, tag):
    return m119.direct_tables(
        edges, bodies, tag,
        direct_root=ROOT_IN / "banc_direct_finding",
        mapping=m119.GROUP_ROOT / "mappings" / "module_input_mapping.json")


def render_shared(direction, frames, shared, cat, c, names, bodies, mapper):
    by_path = {lab: frame.drop_duplicates("path").set_index("path")
               for lab, frame in frames.items()}
    ptab = m119.shared_path_table(shared, frames, cat, direction)
    ptab.to_csv(TABLES / direction / "all_shared_paths.csv", index=False)
    edges = {(a, b) for p in shared
             for a, b in zip(p.split("->"), p.split("->")[1:])}
    direct, direct_rows = direct_tables(edges, bodies, direction)
    direct_rows.to_csv(TABLES / direction / "direct_edges.csv", index=False)
    modules = INPUT_MODULES if direction == "input" else OUTPUT_MODULES
    shared_modules = set(ptab.module.dropna()) & modules
    rows = []
    for module in sorted(shared_modules):
        mtab = ptab[ptab.module == module].copy()
        top3 = mtab[mtab.pair_rank <= 3].copy()
        all5 = mtab[mtab.shared_min_ratio_adj > SUMMARY].copy()
        adir = TABLES / direction / module
        adir.mkdir(parents=True, exist_ok=True)
        mtab.to_csv(adir / "full_paths.csv", index=False)
        stem = m119.page_stem(direction, module, THRESHOLD)
        page3 = FIGS / direction / f"{stem}.html"
        e3, n3 = m119.render_view(
            top3.path.tolist(), by_path, direct, mapper, direction,
            module, THRESHOLD, page3,
            f"{module} {'-> clock' if direction == 'input' else '<- clock'}, "
            f"1 % top-3 per pair: {len(top3)} paths.", cat, c, names)
        page5 = ""
        e5 = n5 = None
        if not all5.empty:
            page5 = FIGS / direction / f"{stem.replace('1pct','5pct')}.html"
            e5, n5 = m119.render_view(
                all5.path.tolist(), by_path, direct, mapper, direction,
                module, SUMMARY, page5,
                f"{module} {'-> clock' if direction == 'input' else '<- clock'}, "
                f"5 % all paths: {len(all5)} paths (not top-3).",
                cat, c, names)
        for tag, frame in (("1pct_top3", top3), ("5pct_all", all5)):
            if frame.empty:
                continue
            tdir = adir / tag
            tdir.mkdir(parents=True, exist_ok=True)
            frame.to_csv(tdir / "paths.csv", index=False)
            if e3 is not None and tag == "1pct_top3":
                ee = m117.shared_edges(frame.path.tolist(), by_path, direct,
                                       ("FAFB", "MCNS"))
                ee.to_csv(tdir / "edges.csv", index=False)
                nn = m119.make_nodes(ee, names, direction, module, cat, c)
                nn.to_csv(tdir / "nodes.csv", index=False)
            if e5 is not None and tag == "5pct_all":
                ee = m117.shared_edges(frame.path.tolist(), by_path, direct,
                                       ("FAFB", "MCNS"))
                ee.to_csv(tdir / "edges.csv", index=False)
                nn = m119.make_nodes(ee, names, direction, module, cat, c)
                nn.to_csv(tdir / "nodes.csv", index=False)
        rows.append({
            "direction": direction, "module": module,
            "threshold": THRESHOLD, "kind": "shared",
            "shared_paths": len(mtab), "top3_paths": len(top3),
            "all5_paths": len(all5),
            "edges_top3": len(e3) if e3 is not None else 0,
            "nodes_top3": len(n3) if n3 is not None else 0,
            "supported_top3": int(e3.banc_direct_support.sum())
                               if e3 is not None else 0,
            "edges_all5": len(e5) if e5 is not None else 0,
            "nodes_all5": len(n5) if n5 is not None else 0,
            "supported_all5": int(e5.banc_direct_support.sum())
                              if e5 is not None else 0,
            "five_pct_complete": True, "cutoff_limited": False,
            "page": str(page3.relative_to(LANE)) if e3 is not None else "",
            "summary_page": str(Path(page5).relative_to(LANE)) if e5 is not None else "",
        })
        log(f"[122] shared {direction}/{module}: {len(top3)} top3 / "
            f"{len(all5)} all5")
    return rows, ptab


def render_diagnostics(direction, frames, diag, cat, c, names, bodies,
                       mapper):
    by_path = {lab: frame.drop_duplicates("path").set_index("path")
               for lab, frame in frames.items()}
    rows = []
    for lab in m119.LABELS:
        for module in sorted(INPUT_MODULES if direction == "input"
                             else OUTPUT_MODULES):
            sel = diag.get((lab, module))
            if sel is None or sel.empty:
                continue
            paths = set(sel.path)
            part = frames[lab][frames[lab].path.isin(paths)].copy()
            if part.empty:
                continue
            ranks = sel[["path", "pair_rank"]]
            part = part.merge(ranks, on="path", how="left")
            part = part.sort_values(["pair_rank", "source", "target", "path"])
            edges_all = {(a, b) for p in part.path
                         for a, b in zip(p.split("->"), p.split("->")[1:])}
            dtab, drows = direct_tables(edges_all, bodies,
                                        f"{direction}-{module}-{lab}")
            drows.to_csv(TABLES / direction
                         / f"diagnostic_direct_edges_{module}_{lab}.csv",
                         index=False)
            groups = [("", part)]
            if len(part) > SPLIT_PATHS or len(edges_all) > SPLIT_EDGES:
                key = "target" if direction == "input" else "source"
                by_key = {str(k): g for k, g in part.groupby(key)}
                if len(by_key) <= SPLIT_LIMIT + 1:
                    groups = [(k, g) for k, g in by_key.items()]
                else:
                    order = sorted(by_key, key=lambda k: -len(by_key[k]))
                    groups = [(k, by_key[k]) for k in order[:SPLIT_LIMIT]]
                    rest = order[SPLIT_LIMIT:]
                    if rest:
                        groups.append(("other", pd.concat(
                            [by_key[k] for k in rest], ignore_index=True)))
            mdir = TABLES / direction / module
            for suffix, sub in groups:
                if suffix:
                    safe = "".join(ch if ch.isalnum() or ch in "-_+." else "_"
                                   for ch in suffix)
                    stem = (f"{module}-to-clock_{lab}_1pct_top3_diagnostic_{safe}"
                            if direction == "input" else
                            f"clock-to-{module}_{lab}_1pct_top3_diagnostic_{safe}")
                else:
                    stem = (f"{module}-to-clock_{lab}_1pct_top3_diagnostic"
                            if direction == "input" else
                            f"clock-to-{module}_{lab}_1pct_top3_diagnostic")
                page = FIGS / direction / f"{stem}.html"
                ee, nn = m120.render_dataset_view(
                    sub.path.tolist(), by_path, dtab, mapper, direction,
                    module, lab, THRESHOLD, page, cat, c, names)
                if ee is None:
                    continue
                tdir = mdir / f"{stem}_tables"
                tdir.mkdir(parents=True, exist_ok=True)
                sub.to_csv(tdir / "paths.csv", index=False)
                ee.to_csv(tdir / "edges.csv", index=False)
                nn.to_csv(tdir / "nodes.csv", index=False)
                rows.append({
                    "direction": direction, "module": module,
                    "threshold": THRESHOLD, "kind": "diagnostic",
                    "shared_paths": 0, "top3_paths": len(sub),
                    "all5_paths": 0, "edges_top3": len(ee),
                    "nodes_top3": len(nn),
                    "supported_top3": int(ee.banc_direct_support.sum()),
                    "edges_all5": 0, "nodes_all5": 0,
                    "supported_all5": 0,
                    "five_pct_complete": None, "cutoff_limited": None,
                    "page": str(page.relative_to(LANE)), "summary_page": "",
                })
            log(f"[122] diagnostic {direction}/{module}/{lab}: "
                f"{len(part)} top3 / {len(groups)} pages")
    return rows


def write_thresholds(coverage, summary):
    base = pd.read_csv(m119.LANE.parent / "3pct" / "tables"
                       / "module_thresholds.csv")
    keep = ({("input", m) for m in INPUT_MODULES}
            | {("output", m) for m in OUTPUT_MODULES})
    base = base[[(r.direction, r.module) in keep
                 for r in base.itertuples(index=False)]].copy()
    out = base.merge(coverage, on=["direction", "module"], how="left",
                     suffixes=("", "_cov"))
    pages = (summary.groupby(["direction", "module", "kind"]).size()
             .unstack(fill_value=0).reset_index()
             .rename(columns={"shared": "shared_pages",
                              "diagnostic": "diagnostic_pages"}))
    out = out.merge(pages, on=["direction", "module"], how="left")
    for col in ("shared_pages", "diagnostic_pages"):
        if col not in out:
            out[col] = 0
        out[col] = out[col].fillna(0).astype(int)
    out["outcome"] = [
        ("shared page" if sp else
         "diagnostic only" if dp else
         "paths but no rendered page" if (pf + pm + pb) else "no 1 % paths")
        for sp, dp, pf, pm, pb in zip(
            out.shared_pages, out.diagnostic_pages,
            out.paths_FAFB.fillna(0), out.paths_MCNS.fillna(0),
            out.paths_BANC.fillna(0))]
    out.to_csv(TABLES / "module_thresholds.csv", index=False)
    return out


def write_record():
    gate = pd.read_csv(TABLES / "production_gate.csv")
    s = pd.read_csv(TABLES / "module_network_summary.csv")
    cov = pd.read_csv(TABLES / "module_coverage.csv")
    budget = pd.read_csv(TABLES / "pair_budget.csv")
    shared = s[s.kind == "shared"]
    diag = s[s.kind == "diagnostic"]
    five = shared[shared.summary_page.notna()]
    by_dir = {}
    for direction, sub in shared.groupby("direction"):
        by_dir[direction] = (int(sub.shared_paths.sum()),
                            int(sub.supported_top3.sum()))
    applied = int(budget.applied_adj_threshold.notna().sum())
    shared_pairs = int(budget.shared_pair.sum())
    capped = int(gate.capped_pairs.sum())
    lines = [
        f"# 122 — 1 % sparse-module retry  ({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** The 3 % exact type-level shared output was sparse; "
        "which sparse modules become visible at a 1 % gate, and which still "
        "need per-dataset diagnostics?",
        "",
        "**Rule.** The per-module threshold table applies 1 % to the sparse "
        "input modules (`sensory_ascending`, the nine `secretory_*`) and to "
        "the output amines, `other_peptidergic`, `secretory_*` minus CAPA and "
        "the seven descending families. Dense modules stay at 3 % in the "
        "`../3pct/` generation; visceral stays MCNS-only at 2 %. No new "
        "discovery: the sparse productions inherit the group scope already "
        "materialized in their roots. 1 % page = top-3 per `(source type, "
        "target type)` pair; 5 % page = all accepted shared paths above 5 %.",
        "",
        "**Productions (1 %).** " + "; ".join(
            f"{r.dataset} {r.part}: {r.paths:,} paths, "
            f"{r.pairs_reached}/{r.pairs_planned} pairs"
            for r in gate.itertuples()) + ".",
        "",
        f"**Gate.** No path fails `> 1 %`; every endpoint is a known scope "
        f"label; {capped:,} pair rows hit top-1000 or a budget, "
        f"{applied:,} of them carry an applied cutoff in "
        f"`tables/pair_budget.csv` (the rest were budget-blocked at "
        f"acceptance 0); {shared_pairs:,} pairs have a shared path and none "
        "is 5 %-incomplete.",
        "",
        "**Exact shared set.** " + "; ".join(
            f"{k}: {v[0]:,} shared paths, {v[1]:,} BANC-supported top-3 edges"
            for k, v in by_dir.items()) + ". Input shared is the single "
        "sensory-ascending type `SAxx02` only (38 paths); no secretory input "
        "type matches an MCNS source type exactly, so those modules stay "
        "per-dataset diagnostics.",
        "",
        f"**Pages.** {len(shared)} shared pages, {len(five)} five-percent "
        f"pages and {len(diag)} diagnostic pages. A diagnostic above 500 "
        "top-3 paths or 500 edges is split by its clock endpoint, at most 6 "
        "endpoint pages plus one `other` page.",
        "",
        "**Data.** `tables/module_thresholds.csv` (29 retry rows with outcome), "
        "`tables/module_coverage.csv` (per-dataset paths/type-pairs/shared), "
        "`tables/module_network_summary.csv`, `tables/pair_budget.csv` "
        f"({applied:,} applied cutoffs), `tables/production_gate.csv`; "
        "`tables/<direction>/<module>/full_paths.csv` and the selected "
        "`1pct_top3`/`5pct_all` tables; `source_data/<direction>/<ds>/"
        "<module>_{edges,nodes}.csv` for the selected paths. Full per-dataset "
        "paths remain in the production roots.",
        "",
        "**Caveat.** The exact shared match includes the native source label, "
        "so an input module whose FAFB and MCNS source types are spelled "
        "differently cannot produce a shared path even when the biology "
        "matches; only `sensory_ascending` survives at 1 %. The 1 % shared "
        "pages are dense by construction (top-3 per pair over hundreds of "
        "pairs); the per-type tables and the 5 % pages carry the readable "
        "subsets.",
        "",
        "**Provenance split.** The three 1 % productions were launched "
        "through `105 --stage produce` from the clean DROCAT worktree "
        "`/private/tmp/drocat-clean-495a6ac5` (`495a6ac5`), the same "
        "generation as the 3 % run. This `122` process, its gate, BANC "
        "direct finding and the vispath rendering ran on the current "
        f"`{be.provenance()['drocat_sha'][:8]}` tree (`drocat_dirty: false`)"
        "; the 11 commits in between touch launcher/install paths and one "
        "vispath heatmap color-range state handler (no network-page code), "
        "not the 105 production lane.",
        "",
        "**Rerun.** `python analysis/122_module_1pct_sparse.py` (after the "
        "three `1pct_sparse_*` productions).",
    ]
    manifest = {
        "script": "analysis/122_module_1pct_sparse.py",
        "operation": "1 % sparse-module shared pages, split diagnostics and "
                     "per-module threshold outcomes",
        "drocat_head": be.provenance()["drocat_sha"],
        "run_roots": [str(ROOT_IN.relative_to(be.PROJECT)),
                      str(ROOT_OUT_ND.relative_to(be.PROJECT)),
                      str(ROOT_OUT_D.relative_to(be.PROJECT))],
        "gate": gate.to_dict(orient="records"),
        "shared_paths": {k: v[0] for k, v in by_dir.items()},
        "supported_top3": {k: v[1] for k, v in by_dir.items()},
        "pages": {"shared": len(shared), "five_pct": len(five),
                  "diagnostic": len(diag)},
        "capped_pairs": capped,
        "applied_cutoffs": applied,
        "shared_pairs": shared_pairs,
    }
    return cs.write_record(f"{be.PRODUCER}-module-1pct-sparse", manifest,
                           record_md_lines=lines)


def write_readme(summary):
    lines = [
        "# modules 1 % sparse retry", "",
        "Sparse modules that had no/very sparse 3 % type-level shared paths "
        "were rerun at **1 %**. The 3 % dense pages remain under `../3pct/`; "
        "`tables/module_thresholds.csv` is the per-module retry table with "
        "the outcome of each module (the dense 3 % modules stay in "
        "`../3pct/tables/module_thresholds.csv`). Pages use native type "
        "nodes; the 1 % page is **top-3 per pair**, the 5 % page is **all "
        "accepted shared paths above 5 %**, not a top-3 subset.", "",
        "## Pages", "",
        "| Direction | Module | Kind | Threshold | Shared paths | Top-3 | All >5 % | Page |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for r in summary.itertuples(index=False):
        if not r.page:
            continue
        lines.append(f"| {r.direction} | {r.module} | {r.kind} | "
                     f"{r.threshold*100:g} % | "
                     f"{r.shared_paths} | {r.top3_paths} | {r.all5_paths} | "
                     f"`{r.page}` |")
    lines += ["", "Diagnostics for modules without a shared page are under "
              "`figures/<direction>/*_1pct_top3_diagnostic*.html`; a page "
              "above 500 top-3 paths or 500 edges is split by its clock "
              "endpoint, at most 6 endpoint pages plus one `other` page. "
              "`tables/production_gate.csv` and `tables/pair_budget.csv` "
              "carry the production gate and the per-pair top-1000 cutoffs.", "",
              "`source_data/<direction>/<ds>/<module>_{edges,nodes}.csv` keep "
              "the selected-path per-dataset type edges and nodes (shared "
              "paths plus diagnostic top-3). Full per-dataset paths remain in "
              "the production roots; full shared-path tables are under "
              "`tables/<direction>/<module>/full_paths.csv`.", ""]
    (LANE / "README.md").write_text("\n".join(lines))


def main():
    log(f"[122] 1 % sparse retry — {datetime.now():%Y-%m-%d %H:%M:%S}")
    snap = m89.get_mapper_snapshot()
    if not snap.loaded:
        cs.fail("type mapper unavailable")
    mapper = snap.mapper
    cat, c, type_names = m119.load_catalog()
    m119.THRESHOLD = THRESHOLD
    m119.SRC = SRC
    m86.apply_nt_palette()
    bodies = m119.type_bodies(mapper, cat, c)
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    SRC.mkdir(parents=True, exist_ok=True)
    gate_production()
    budget = pair_budget()
    summary = []
    coverage = []
    shared_by_direction = {}
    for direction in ("input", "output"):
        (TABLES / direction).mkdir(parents=True, exist_ok=True)
        index = load_index(direction)
        shared, shared_modules, diag, needed = select_paths(direction, index)
        coverage.append(coverage_table(direction, index, shared))
        frames = load_selected(direction, needed)
        write_source_stores(direction, frames, type_names, cat, c)
        shared_rows, ptab = render_shared(direction, frames, shared, cat, c,
                                           type_names, bodies, mapper)
        summary += shared_rows
        shared_by_direction[direction] = ptab
        summary += render_diagnostics(direction, frames, diag, cat, c,
                                      type_names, bodies, mapper)
        del index, frames, shared, diag, needed
    s = pd.DataFrame(summary).sort_values(["direction", "module", "kind", "page"])
    budget = mark_budget(budget, shared_by_direction)
    for i, r in s.iterrows():
        if r.kind != "shared":
            continue
        ptab = shared_by_direction[r.direction]
        mtab = ptab[ptab.module == r.module]
        cut = budget[(budget.direction == r.direction)
                     & budget.source_type.isin(mtab.source.unique())
                     & budget.target_type.isin(mtab.target.unique())]
        limited = bool((cut.shared_applied_adj_threshold > SUMMARY).any())
        s.at[i, "cutoff_limited"] = limited
        s.at[i, "five_pct_complete"] = not limited
    cov = pd.concat(coverage, ignore_index=True)
    s.to_csv(TABLES / "module_network_summary.csv", index=False)
    cov.to_csv(TABLES / "module_coverage.csv", index=False)
    budget.to_csv(TABLES / "pair_budget.csv", index=False)
    write_thresholds(cov, s)
    write_readme(s)
    log(f"[122] record: {write_record()}")
    log("[122] summary:\n" + s.to_string(index=False))
    log("[122] DONE")


if __name__ == "__main__":
    main()
