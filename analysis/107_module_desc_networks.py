#!/usr/bin/env python
"""107 — descending type-level networks (streamed).

Question
    How do the clock -> descending type-level paths look per volume, and
    which are conserved? The descending type-level tables are multi-GB,
    so this script streams them instead of loading all hop metrics.

Inputs
    data/processed/clock_network/clock_net_module_type_paths_v1/production/
      output_desc/<ds>/route_paths_type.csv
    data/processed/clock_network/clock_net_module_type_paths_v1/type_catalog.csv

Outputs
    data/clock-paths/modules/figures/type/output/descending/...
    data/clock-paths/modules/figures/type/conserved/...
    data/clock-paths/modules/tables/5x_output_desc_*_{paths,edges,nodes,summary}.csv
    records/<date>_type_mapper-module-desc-networks/

Rule
    Type-level top-3 per (clock source, descending type) pair per volume;
    conserved = exact mapped path in all three volumes. No shared page
    for the multi-GB descending table; the conserved page is complete.
    Edge alpha follows the adjusted-ratio bands.
"""
import importlib.util
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))

_spec106 = importlib.util.spec_from_file_location(
    "m106", Path(__file__).with_name("106_module_type_networks.py"))
m106 = importlib.util.module_from_spec(_spec106)
_spec106.loader.exec_module(m106)
m86, m89 = m106.m86, m106.m89

ROOT = cs.PROCESSED_RUNS / "clock_net_module_type_paths_v1"
PROD = ROOT / "production" / "output_desc"
TABLES = cs.CLOCK_PATHS / "modules" / "tables"
LABELS = ["FAFB", "MCNS", "BANC"]
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
         "BANC": "banc_v888"}
CLOCK = set(cs.CLOCK_TYPES)
CHUNK = 300_000


def log(*a):
    print(*a, flush=True)


def scan(lab, label_group, label_family, mapper):
    """Return (mapped path set, top3 mapped paths per pair)."""
    p = PROD / SAFES[lab] / "route_paths_type.csv"
    if not p.is_file():
        cs.fail(f"descending type table missing: {p}")
    seen = set()
    top = defaultdict(list)
    meta = {}
    cache = {}
    for chunk in pd.read_csv(
            p, usecols=["path", "min_ratio_adj", "min_weight"],
            dtype={"path": str}, chunksize=CHUNK):
        for r in chunk.itertuples():
            toks = [str(t).strip() for t in r.path.split("->")]
            mapped = m106.canonicalize(
                lab, toks, mapper, cache, set(label_group))
            seen.add(mapped)
            key = (toks[0], toks[-1])
            meta[mapped] = (float(r.min_ratio_adj), float(r.min_weight))
            arr = top[key]
            arr.append(mapped)
            if len(arr) > 3:
                arr.sort(key=lambda x: (-meta[x][0], -meta[x][1], x))
                del arr[3:]
    for k in top:
        top[k].sort(key=lambda x: (-meta[x][0], -meta[x][1], x))
        top[k] = top[k][:3]
    return seen, {k: set(v) for k, v in top.items()}


def load_selected(selected_by_lab, label_group, label_family, mapper):
    """Load full hop metrics for selected paths, one volume at a time."""
    nt_map = cs.live_nt_map()
    pm = {}
    for lab in LABELS:
        wanted = selected_by_lab[lab]
        if not wanted:
            continue
        p = PROD / SAFES[lab] / "route_paths_type.csv"
        cache = {}
        for chunk in pd.read_csv(p, dtype={"path": str},
                                 chunksize=CHUNK):
            for r in chunk.itertuples():
                toks = [str(t).strip() for t in r.path.split("->")]
                if toks[0] not in CLOCK or toks[-1] not in label_group:
                    cs.fail(f"{lab}: unexpected descending path")
                mapped = m106.canonicalize(
                    lab, toks, mapper, cache, set(label_group))
                if mapped not in wanted:
                    continue
                pm.setdefault(mapped, {})[lab] = {
                    "native_path": r.path,
                    "source": toks[0], "target": toks[-1],
                    "source_group": "clock",
                    "target_group": label_group[toks[-1]],
                    "source_family": "clock",
                    "target_family": label_family[toks[-1]],
                    "weights": json.loads(r.weights),
                    "ratios": json.loads(r.ratios),
                    "ratios_adj": json.loads(r.ratios_adj),
                    "nt_types": [m89.normalise_nt(x, nt_map)
                                 for x in json.loads(r.nt_types)],
                    "min_ratio_adj": float(r.min_ratio_adj),
                    "min_weight": float(r.min_weight),
                }
    return pm


def main():
    m86.apply_nt_palette()
    log(f"[107] descending type networks — {datetime.now():%Y-%m-%d %H:%M:%S}")
    TABLES.mkdir(parents=True, exist_ok=True)
    snap = m89.get_mapper_snapshot()
    if not snap.loaded:
        cs.fail("type mapper unavailable")
    catalog, label_group, label_family = m106.load_catalog()
    type_labels = {t: t.split("::", 1)[1] for t in label_group}
    sets, tops = {}, {}
    for lab in LABELS:
        sets[lab], tops[lab] = scan(lab, label_group, label_family,
                                    snap.mapper)
        log(f"[107] {lab}: {len(sets[lab]):,} paths")
    all3 = set.intersection(*sets.values())
    # per-dataset selected = that volume's top-3 only
    sel_by_lab = {lab: set().union(*tops[lab].values()) for lab in LABELS}
    # add conserved paths to every volume (for the conserved page)
    sel_by_lab_cons = {lab: set(all3) for lab in LABELS}
    pm_top = load_selected(sel_by_lab, label_group, label_family,
                           snap.mapper)
    pm_cons = load_selected(sel_by_lab_cons, label_group, label_family,
                            snap.mapper)
    def by_path_of(pm):
        return {
            lab: pd.DataFrame([
                {"path": p, "native_path": recs[lab]["native_path"]}
                for p, recs in pm.items() if lab in recs
            ]).set_index("path")
            for lab in LABELS
        }

    by_top = by_path_of(pm_top)
    by_cons = by_path_of(pm_cons)
    made, coverage = [], []
    for lab in LABELS:
        selected = sel_by_lab[lab]
        fig = m106.render("output", f"native_{lab}", "top3", selected,
                          pm_top, all3, {}, label_group, label_family,
                          tag="output_desc", family="descending",
                          by_path=by_top, type_labels=type_labels)
        coverage.append({"direction": "output_desc", "view":
                         f"native_{lab}", "version": "top3",
                         "paths": len(selected), "conserved": len(all3)})
        if fig:
            made.append(str(fig.relative_to(be.PROJECT)))
    if all3:
        fig = m106.render("output", "conserved", "all", all3, pm_cons,
                          all3, {}, label_group, label_family,
                          tag="output_desc", family="descending",
                          by_path=by_top, type_labels=type_labels)
        coverage.append({"direction": "output_desc", "view": "conserved",
                         "version": "all", "paths": len(all3),
                         "conserved": len(all3)})
        if fig:
            made.append(str(fig.relative_to(be.PROJECT)))
        # per-DN-family pages: the combined conserved page is too dense
        for family in sorted({recs[list(recs)[0]]["target_group"]
                              for recs in pm_cons.values()}):
            fcons = {p for p in all3
                     if pm_cons[p][list(pm_cons[p])[0]]["target_group"]
                     == family}
            fpm = {p: pm_cons[p] for p in fcons}
            fpm_top = {p: recs for p, recs in pm_top.items()
                       if recs[list(recs)[0]]["target_group"] == family}
            if not fcons:
                continue
            tag = f"output_desc_{family}"
            fig = m106.render("output", "conserved", "all", fcons, fpm,
                              fcons, {}, label_group, label_family,
                              tag=tag, family="descending",
                              by_path=by_cons, type_labels=type_labels)
            coverage.append({"direction": "output_desc", "family": family,
                             "view": "conserved", "version": "all",
                             "paths": len(fcons), "conserved": len(fcons)})
            if fig:
                made.append(str(fig.relative_to(be.PROJECT)))
            for lab in LABELS:
                fsel = {p for p in fpm_top if lab in fpm_top[p]}
                if not fsel:
                    continue
                fig = m106.render("output", f"native_{lab}", "top3", fsel,
                                  fpm_top, fcons, {}, label_group,
                                  label_family, tag=tag, family="descending",
                                  by_path=by_top, type_labels=type_labels)
                coverage.append({"direction": "output_desc", "family": family,
                                 "view": f"native_{lab}", "version": "top3",
                                 "paths": len(fsel), "conserved": len(fcons)})
                if fig:
                    made.append(str(fig.relative_to(be.PROJECT)))
    pd.DataFrame(coverage).to_csv(
        TABLES / "5x_coverage_output_desc.csv", index=False)
    parts = [pd.read_csv(p) for p in
             sorted(TABLES.glob("5x_coverage_*.csv"))]
    pd.concat(parts, ignore_index=True).to_csv(
        TABLES / "5x_coverage.csv", index=False)
    rec = cs.write_record(
        f"{be.PRODUCER}-module-desc-networks",
        {"script": "analysis/107_module_desc_networks.py",
         "operation": "descending type-level networks (streamed)",
         "drocat_head": be.provenance()["drocat_sha"],
         "paths": {lab: len(sets[lab]) for lab in LABELS},
         "conserved_paths": len(all3),
         "figures": made, "coverage": coverage},
        record_md_lines=[
            f"# 107 — descending type-level networks  "
            f"({datetime.now():%Y-%m-%d})",
            "",
            "**Question.** Draw the clock → descending cell-type paths.",
            "",
            "**Rule.** Type-level top-3 per (clock source, descending type)",
            "pair per volume; conserved = exact mapped path in all three.",
            "The multi-GB descending tables are streamed; no shared page.",
            "",
            f"**Counts.** Paths "
            + " / ".join(f"{lab} {len(sets[lab]):,}" for lab in LABELS)
            + f"; conserved **{len(all3):,}**.",
            "",
            "**Outputs.** `5x_output_desc_*` tables and the type-level",
            "descending pages under `figures/type/`.",
        ])
    log(f"[107] record: {rec}")
    log("[107] DONE")


if __name__ == "__main__":
    main()
