#!/usr/bin/env python
"""164 — exact-native-type FM shared module pages at 1/3/5 %.

Reads:
    * 1 % type-level sparse roots (sensory/secretory input; amine, other,
      descending and secretory output),
    * the new 1 % dense input / CAPA output roots,
    * the 3 % type-level root (all modules),
    * BANC validated roster and the module census.

Writes 114 pages (38 module-direction pairs × 3 thresholds), including
explicit empty states, under
`data/clock-paths-32types/modules/fm_shared_all/`.

Shared = exact canonical FAFB+MCNS type path. 1 %/3 % page = top-3 per
(source type,target) pair; 5 % page = all shared paths above 5 %. BANC
support = direct edge finding at >=3 synapses over the same type labels.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_paths_32types_support as cs32  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
sys.modules["_clock_network_support"] = cs32

SPEC = importlib.util.spec_from_file_location(
    "m119", Path(__file__).with_name("119_module_type_3pct_views.py"))
m119 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m119)
m86, m89, m117 = m119.m86, m119.m89, m119.m117

SPARSE_IN = cs32.PROCESSED_RUNS / "clock_net_module_type_paths_1pct_sparse_input_v1"
SPARSE_OUT_ND = cs32.PROCESSED_RUNS / "clock_net_module_type_paths_1pct_sparse_output_nondesc_v1"
SPARSE_OUT_D = cs32.PROCESSED_RUNS / "clock_net_module_type_paths_1pct_sparse_output_desc_v1"
DENSE_IN = cs32.PROCESSED_RUNS / "clock_net_module_type_paths_1pct_dense_in_1pctscope_v1"
CAPA_OUT = cs32.PROCESSED_RUNS / "clock_net_module_type_paths_1pct_capa_out_v1"
TYPE3 = cs32.PROCESSED_RUNS / "clock_net_module_type_paths_3pct_v1"
GROUP1 = cs32.PROCESSED_RUNS / "clock_net_module_paths_1pct_v1"
LANE = cs32.CLOCK_PATHS / "modules" / "fm_shared_all"
TABLES, FIGS = LANE / "tables", LANE / "figures"
THRESHOLDS = (("1pct", 0.01), ("3pct", 0.03), ("5pct", 0.05))
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
         "BANC": "banc_v888"}
LABELS = list(SAFES)
INPUT_MODULES = set(m119.INPUT_MODULES)
OUTPUT_MODULES = set(m119.OUTPUT_MODULES)
SOURCES_1P = {
    "input": [(SPARSE_IN, "input"), (DENSE_IN, "input")],
    "output": [(SPARSE_OUT_ND, "output_nondesc"),
               (SPARSE_OUT_D, "output_desc"),
               (CAPA_OUT, "output_nondesc")],
}
SOURCES_3 = {
    "input": [(TYPE3, "input")],
    "output": [(TYPE3, "output_nondesc"), (TYPE3, "output_desc")],
}


def log(*a):
    print(*a, flush=True)


def _int_or(value, default):
    """DROCAT leaves `length`/`intra_clock_edges` blank when the lane writes no
    clock bookkeeping (any clock->module output run), which pandas reads as
    NaN; `NaN or 0` is still NaN, so coerce explicitly."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return default if pd.isna(number) else int(number)


def _text_or(value, default=""):
    if value is None:
        return default
    if isinstance(value, float) and pd.isna(value):
        return default
    return str(value)


def parse_rows(df, lab):
    nt_map = cs32.live_nt_map()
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
            "dataset": lab, "path": str(r.path), "native_path": str(r.path),
            "source": source, "target": target,
            "source_group": sg, "target_group": tg,
            "weights": weights, "ratios": ratios, "ratios_adj": adjs,
            "nt_types": [m89.normalise_nt(x, nt_map) for x in nts],
            "min_ratio_adj": float(r.min_ratio_adj),
            "min_weight": float(r.min_weight),
            "length": _int_or(getattr(r, "length", None), len(toks) - 1),
            "clock_sequence": _text_or(getattr(r, "clock_sequence", None)),
            "intra_clock_edges": _int_or(
                getattr(r, "intra_clock_edges", None), 0),
        })
    return rows


def configure():
    m119.ROOT = TYPE3                      # all type labels for catalog
    m119.LANE, m119.TABLES, m119.FIGS = LANE, TABLES, FIGS
    m119.THRESHOLD = 0.01
    m119.CLOCK = set(cs32.CLOCK_TYPES)
    m119.m86.CLOCK = m119.CLOCK
    m119.m89.CLOCK = m119.CLOCK
    colors = cs32.normalized_clock_colors()
    m119.m86.clock_color_map = lambda: colors
    m119.m86.set_alpha_rules(0.01)
    for d in (TABLES, FIGS):
        d.mkdir(parents=True, exist_ok=True)


def module_of(direction, path):
    toks = str(path).split("->")
    return (toks[0] if direction == "input" else toks[-1]).split("::", 1)[0]


def modules_for(direction):
    return INPUT_MODULES if direction == "input" else OUTPUT_MODULES


def index(direction, sources):
    """Compact path/metric index from one or more production roots."""
    out = {}
    mods = modules_for(direction)
    for lab, safe in SAFES.items():
        frames = []
        for root, part in sources:
            p = root / "production" / part / safe / "route_paths_type.csv"
            if not p.is_file():
                cs32.fail(f"missing type production: {p}")
            d = pd.read_csv(p, usecols=["path", "min_ratio_adj", "min_weight"],
                            dtype={"path": str})
            toks = d.path.str.split("->")
            src, tgt = toks.str[0], toks.str[-1]
            grp = (src if direction == "input" else tgt).str.split("::").str[0]
            keep = grp.isin(mods)
            d = d[keep].copy()
            d["source"] = src[keep]
            d["target"] = tgt[keep]
            d["module"] = grp[keep]
            frames.append(d)
        d = (pd.concat(frames, ignore_index=True)
             .sort_values(["path", "min_ratio_adj", "min_weight"],
                          ascending=[True, False, False])
             .drop_duplicates("path").reset_index(drop=True))
        out[lab] = d
        log(f"[164] index {direction}/{lab}: {len(d):,} paths")
    return out


def shared_table(direction, idx):
    """Per-module exact FAFB+MCNS shared paths with ratio/weight columns."""
    f = idx["FAFB"].set_index("path")
    m = idx["MCNS"].set_index("path")
    b = idx["BANC"].set_index("path")
    shared = sorted(set(f.index) & set(m.index))
    rows = []
    for p in shared:
        fr, mr = f.loc[p], m.loc[p]
        br = b.loc[p] if p in b.index else None
        rows.append({
            "path": p,
            "source": fr.source, "target": fr.target,
            "module": fr.module if direction == "input" else fr.module,
            "min_ratio_adj_FAFB": float(fr.min_ratio_adj),
            "min_weight_FAFB": float(fr.min_weight),
            "min_ratio_adj_MCNS": float(mr.min_ratio_adj),
            "min_weight_MCNS": float(mr.min_weight),
            "shared_min_ratio_adj": min(float(fr.min_ratio_adj),
                                        float(mr.min_ratio_adj)),
            "shared_min_weight": min(float(fr.min_weight),
                                     float(mr.min_weight)),
            "min_ratio_adj_BANC": (float(br.min_ratio_adj)
                                   if br is not None else None),
            "banc_complete_path": br is not None,
        })
    return pd.DataFrame(rows).sort_values(
        ["module", "source", "target", "shared_min_ratio_adj",
         "shared_min_weight", "path"],
        ascending=[True, True, True, False, False, True])


def load_rows(direction, sources, needed):
    """Full rows only for the selected page paths (chunked)."""
    out = {}
    for lab, safe in SAFES.items():
        want = needed.get(lab, set())
        rows = []
        for root, part in sources:
            p = root / "production" / part / safe / "route_paths_type.csv"
            for chunk in pd.read_csv(p, chunksize=200_000,
                                     dtype={"path": str}):
                sub = chunk[chunk.path.isin(want)]
                if sub.empty:
                    continue
                rows.extend(parse_rows(sub, lab))
        frame = pd.DataFrame(rows)
        if frame.empty:
            out[lab] = frame
            continue
        frame = (frame.sort_values(["path", "min_ratio_adj", "min_weight"],
                                   ascending=[True, False, False])
                 .drop_duplicates("path").reset_index(drop=True))
        out[lab] = frame
        missing = len(want - set(frame.path))
        if missing and lab in ("FAFB", "MCNS"):
            log(f"[164] warning {direction}/{lab}: {missing} selected paths "
                "not found")
    return out


def empty_page(path, direction, module, threshold, reason, counts):
    path.parent.mkdir(parents=True, exist_ok=True)
    title = (f"{module} {'-> clock' if direction == 'input' else '<- clock'}"
             f" — {threshold*100:g} % — empty")
    html = f"""<!doctype html><html><head><meta charset="utf-8">
<title>{title}</title></head><body style="font-family:-apple-system,
BlinkMacSystemFont,'Segoe UI',Arial,sans-serif;padding:2rem;max-width:760px">
<h2>{title}</h2>
<p><b>No exact FAFB+MCNS shared type path.</b></p>
<p>{reason}</p>
<pre>{json.dumps(counts, indent=2, sort_keys=True)}</pre>
<p>This page is intentionally kept so every module-direction-threshold pair
has a page. It is not a shared network.</p></body></html>"""
    path.write_text(html)


def render_pages(direction, idx1, idx3):
    cat, c, names = m119.load_catalog()
    mapper = m89.get_mapper_snapshot().mapper
    shared1 = shared_table(direction, idx1)
    shared3 = shared_table(direction, idx3)
    # 5 % is the union of all available 1 %/3 % paths above 5 %.
    shared5 = pd.concat([shared1, shared3], ignore_index=True)
    shared5 = (shared5.sort_values(["path", "shared_min_ratio_adj"],
                                   ascending=[True, False])
               .drop_duplicates("path"))
    shared5 = shared5[shared5.shared_min_ratio_adj > 0.05].copy()
    pools = {"1pct": shared1, "3pct": shared3, "5pct": shared5}
    for tag, frame in pools.items():
        if frame.empty:
            continue
        frame["pair_rank"] = frame.groupby(
            ["module", "source", "target"]).cumcount() + 1
        frame["pair_accepted"] = frame.groupby(
            ["module", "source", "target"])["path"].transform("size")

    # selected page paths: 1/3 top-3 per pair, 5 all
    selected = {}
    needed = {lab: set() for lab in LABELS}
    idx_sets = {lab: (set(idx1[lab].path) | set(idx3[lab].path))
                for lab in LABELS}
    for tag, frame in pools.items():
        for module in sorted(modules_for(direction)):
            sub = frame[frame.module == module]
            if tag in ("1pct", "3pct"):
                sub = sub[sub.pair_rank <= 3]
            if direction == "input" and module == "visceral":
                sub = sub.iloc[0:0].copy()
            selected[(tag, module)] = sorted(sub.path)
            for p in sub.path:
                for lab in LABELS:
                    if p in idx_sets[lab]:
                        needed[lab].add(p)
    frames = load_rows(direction, SOURCES_1P[direction] + SOURCES_3[direction], needed)
    by_path = {lab: frames[lab].drop_duplicates("path").set_index("path")
               for lab in LABELS if not frames[lab].empty}
    bodies = m119.type_bodies(mapper, cat, c)
    all_edges = {(a, b) for frame in pools.values()
                  for p in frame.path
                  for a, b in zip(p.split("->"), p.split("->")[1:])}
    direct, direct_rows = m119.direct_tables(
        all_edges, bodies, f"all-{direction}",
        direct_root=TYPE3 / f"banc_direct_finding_{direction}",
        mapping=GROUP1 / "mappings" / "module_input_mapping.json")
    direct_rows.to_csv(TABLES / f"direct_{direction}.csv", index=False)
    summary = []
    for tag, threshold in THRESHOLDS:
        for module in sorted(modules_for(direction)):
            sub = pools[tag][pools[tag].module == module]
            if direction == "input" and module == "visceral":
                sub = sub.iloc[0:0].copy()
            page_paths = selected[(tag, module)]
            stem = (f"{module}-to-clock_{tag}_shared" if direction == "input"
                    else f"clock-to-{module}_{tag}_shared")
            page = FIGS / tag / direction / f"{stem}.html"
            out_dir = TABLES / tag / direction / module
            out_dir.mkdir(parents=True, exist_ok=True)
            f_counts = {
                "FAFB_paths": int((idx1["FAFB"].module == module).sum()),
                "MCNS_paths": int((idx1["MCNS"].module == module).sum()),
                "BANC_paths": int((idx1["BANC"].module == module).sum()),
                "shared_paths": len(sub),
                "selected_paths": len(page_paths),
            }
            if sub.empty:
                if direction == "input" and module == "visceral":
                    reason = ("visceral is the MCNS-only input exception; "
                              "there is no FAFB visceral source by design")
                else:
                    reason = ("no path for this module in FAFB and/or MCNS"
                              if f_counts["FAFB_paths"] == 0 or
                              f_counts["MCNS_paths"] == 0 else
                              "FAFB and MCNS have paths but no exact shared type path")
                empty_page(page, direction, module, threshold, reason, f_counts)
                pd.DataFrame(columns=list(sub.columns)).to_csv(
                    out_dir / "shared_paths.csv", index=False)
                pd.DataFrame(columns=["source", "target", "weight"]).to_csv(
                    out_dir / "edges.csv", index=False)
                pd.DataFrame(columns=["node", "role"]).to_csv(
                    out_dir / "nodes.csv", index=False)
                summary.append({"direction": direction, "module": module,
                                "threshold": threshold, "shared_paths": 0,
                                "selected_paths": 0, "edges": 0, "nodes": 0,
                                "supported_edges": 0, "status": "empty",
                                "reason": reason,
                                "page": str(page.relative_to(LANE))})
                continue
            sub.to_csv(out_dir / "shared_paths.csv", index=False)
            f_index = (set(by_path["FAFB"].index)
                       if "FAFB" in by_path else set())
            m_index = (set(by_path["MCNS"].index)
                       if "MCNS" in by_path else set())
            page_paths = [p for p in page_paths
                          if p in f_index and p in m_index]
            if not page_paths:
                empty_page(page, direction, module, threshold,
                           "selected shared paths could not be loaded from "
                           "the production rows", f_counts)
                summary.append({"direction": direction, "module": module,
                                "threshold": threshold, "shared_paths": len(sub),
                                "selected_paths": 0, "edges": 0, "nodes": 0,
                                "supported_edges": 0, "status": "empty",
                                "reason": "selected rows missing",
                                "page": str(page.relative_to(LANE))})
                continue
            mode = ("all shared paths above 5 %"
                    if tag == "5pct" else "top-3 per type pair")
            edges, nodes = m119.render_view(
                page_paths, by_path, direct, mapper, direction, module,
                threshold, page,
                f"{module} {'-> clock' if direction == 'input' else '<- clock'}"
                f", {threshold*100:g} % FAFB+MCNS shared: {len(page_paths)} "
                f"paths ({mode}). Solid = BANC direct support at >=3 synapses; "
                "dashed = absent.",
                cat, c, names)
            if edges is None or edges.empty:
                empty_page(page, direction, module, threshold,
                           "shared paths exist but none has a drawable edge",
                           f_counts)
                summary.append({"direction": direction, "module": module,
                                "threshold": threshold, "shared_paths": len(sub),
                                "selected_paths": 0, "edges": 0, "nodes": 0,
                                "supported_edges": 0, "status": "empty",
                                "reason": "drawable edges empty",
                                "page": str(page.relative_to(LANE))})
                continue
            edges.to_csv(out_dir / "edges.csv", index=False)
            nodes.to_csv(out_dir / "nodes.csv", index=False)
            summary.append({
                "direction": direction, "module": module,
                "threshold": threshold, "shared_paths": len(sub),
                "selected_paths": len(page_paths), "edges": len(edges),
                "nodes": len(nodes),
                "supported_edges": int(edges.banc_direct_support.sum()),
                "status": "shared",
                "reason": "",
                "page": str(page.relative_to(LANE)),
            })
            log(f"[164] {tag} {direction}/{module}: {len(sub)} shared / "
                f"{len(page_paths)} page / {len(edges)} edges / "
                f"{len(nodes)} nodes")
    return pd.DataFrame(summary)


def main():
    configure()
    log(f"[164] exact-type module FM shared — "
        f"{datetime.now():%Y-%m-%d %H:%M:%S}")
    all_rows = []
    for direction in ("input", "output"):
        idx1 = index(direction, SOURCES_1P[direction])
        idx3 = index(direction, SOURCES_3[direction])
        all_rows.append(render_pages(direction, idx1, idx3))
    summary = pd.concat(all_rows, ignore_index=True)
    summary.to_csv(TABLES / "module_network_summary.csv", index=False)
    LANE.mkdir(parents=True, exist_ok=True)
    (LANE / "README.md").write_text(
        "# All-module FM shared networks (exact native types, 1/3/5 %)\n\n"
        "One page per current module-direction pair and threshold, including "
        "explicit empty states. Shared = exact canonical FAFB+MCNS type path; "
        "BANC support = direct edge finding. 1 %/3 % pages use top-3 per type "
        "pair; 5 % pages use all shared paths above 5 %.\n")
    log(f"[164] pages {len(summary)}; shared "
        f"{int((summary.status == 'shared').sum())}; empty "
        f"{int((summary.status == 'empty').sum())}")
    log("[164] DONE")


if __name__ == "__main__":
    main()
