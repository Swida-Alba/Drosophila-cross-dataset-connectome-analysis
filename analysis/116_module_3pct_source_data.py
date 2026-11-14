#!/usr/bin/env python
"""116 — module 3 % source stores and per-module summary.

Question
    Store each volume's 3 % module→clock and clock→module production as
    analysis-ready source tables, and summarize each module's accepted and
    FAFB+MCNS shared paths for the new criteria.

Inputs
    data/processed/clock_network/clock_net_module_paths_3pct_v1/production/
      <direction>/<ds>/route_paths_type.csv (103 at 3 %)
    data/clock-paths/modules/census/module_scope_all.csv

Outputs
    data/clock-paths/modules/3pct/source_data/<direction>/<ds>_{paths,edges,nodes}.csv
    data/clock-paths/modules/3pct/per_module_summary.csv
    data/clock-paths/modules/3pct/source_data/README.md

Rule
    Source tables keep the mapped and native path, per-path minima, per-hop
    edge means and per-dataset node names. Shared = exact mapped FAFB+MCNS
    path at 3 %; the 5 % column is a filter. Visceral has no FAFB and keeps
    its MCNS 2 % exception (counted from the pre-change 1 % production).
"""
import importlib.util
import json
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

_spec104 = importlib.util.spec_from_file_location(
    "m104", Path(__file__).with_name("104_module_networks.py"))
m104 = importlib.util.module_from_spec(_spec104)
_spec104.loader.exec_module(m104)
m89 = m104.m89

ROOT = cs.PROCESSED_RUNS / "clock_net_module_paths_3pct_v1"
PROD = ROOT / "production"
OLD_ROOT = cs.PROCESSED_RUNS / "clock_net_module_paths_v1"
LANE = cs.CLOCK_PATHS / "modules" / "3pct"
SRC = LANE / "source_data"
THRESHOLD = 0.03
SUMMARY = 0.05
LABELS = ["FAFB", "MCNS", "BANC"]
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
         "BANC": "banc_v888"}
CLOCK = set(cs.CLOCK_TYPES)
DIRS = ("input", "output")


def log(*a):
    print(*a, flush=True)


def names_for(nodes, by_path, mapper):
    verbatim = CLOCK | m104.INPUT_MODULES | m104.OUTPUT_MODULES | {
        "R7", "R8", "R1-6", "R1-R6", "HBeyelet"}
    labels, info = m89.display_node_names(nodes, by_path, mapper,
                                          verbatim=verbatim)
    present = {lab: {t for p in frame.index for t in str(p).split("->")}
               for lab, frame in by_path.items()}
    out = {}
    for n in nodes:
        inf = info.get(n, {})

        def pick(lab):
            return inf.get(lab) or (n if n in present.get(lab, set()) else "")
        fafb, mcns, banc = pick("FAFB"), pick("MCNS"), pick("BANC")
        if n in CLOCK or n in m104.INPUT_MODULES or n in m104.OUTPUT_MODULES:
            label = n
        elif mcns:
            label = mcns + (f"\n({fafb})" if fafb and fafb != mcns else "")
        else:
            label = fafb or n
        out[n] = {"label": label, "name_FAFB": fafb, "name_MCNS": mcns,
                  "name_BANC": banc,
                  "dataset_info": json.dumps(inf, sort_keys=True) if inf else ""}
    return out


def edge_table(df):
    rec = defaultdict(lambda: {"n": 0, "w": 0.0, "r": 0.0, "adj": 0.0,
                               "nt": Counter()})
    for r in df.itertuples(index=False):
        toks = str(r.path).split("->")
        for i, e in enumerate(zip(toks, toks[1:])):
            x = rec[e]
            x["n"] += 1
            x["w"] += float(r.weights[i])
            x["r"] += float(r.ratios[i])
            x["adj"] += (float(r.ratios_adj[i])
                         if r.ratios_adj[i] is not None else 0.0)
            if r.nt_types[i]:
                x["nt"][r.nt_types[i]] += 1
    rows = []
    for (a, b), x in sorted(rec.items()):
        rows.append({"source": a, "target": b, "n_paths": x["n"],
                     "weight": x["w"] / x["n"], "ratio": x["r"] / x["n"],
                     "ratio_adj": x["adj"] / x["n"],
                     "nt_type": (x["nt"].most_common(1)[0][0]
                                 if x["nt"] else "unknown")})
    return pd.DataFrame(rows)


def main():
    log(f"[116] module 3 % source stores — {datetime.now():%Y-%m-%d %H:%M:%S}")
    snap = m89.get_mapper_snapshot()
    if not snap.loaded:
        cs.fail("type mapper unavailable")
    mapper = snap.mapper
    m104.PROD = PROD
    m104.ROOT = ROOT
    SRC.mkdir(parents=True, exist_ok=True)
    counts = defaultdict(dict)
    frames = {}
    for direction in DIRS:
        for lab in LABELS:
            d = m104.load_volume(direction, lab, mapper)
            frames[(direction, lab)] = d
            st = SRC / direction
            st.mkdir(parents=True, exist_ok=True)
            pt = d[["path", "native_path", "source", "target", "length",
                    "min_ratio_adj", "min_weight", "intra_clock_edges",
                    "clock_sequence"]].copy()
            pt.to_csv(st / f"{lab}_paths.csv", index=False)
            et = edge_table(d)
            et.to_csv(st / f"{lab}_edges.csv", index=False)
            by_path = {lab: d.drop_duplicates("path").set_index("path")}
            nm = names_for(set(et.source) | set(et.target), by_path, mapper)
            nodes = []
            for n in sorted(set(et.source) | set(et.target)):
                if direction == "input":
                    role = ("source" if n in m104.INPUT_MODULES else
                            "target" if n in CLOCK else "relay")
                else:
                    role = ("source" if n in CLOCK else
                            "target" if n in m104.OUTPUT_MODULES else "relay")
                x = nm.get(n, {})
                nodes.append({"node": n, "canonical": n,
                              "name_FAFB": x.get("name_FAFB", ""),
                              "name_MCNS": x.get("name_MCNS", ""),
                              "name_BANC": x.get("name_BANC", ""),
                              "label": x.get("label", n), "role": role,
                              "in_degree": int((et.target == n).sum()),
                              "out_degree": int((et.source == n).sum())})
            pd.DataFrame(nodes).to_csv(st / f"{lab}_nodes.csv", index=False)
            counts[direction][lab] = (len(pt), len(et), len(nodes))
            log(f"[116] {direction} {lab}: {len(pt)} paths / {len(et)} edges / "
                f"{len(nodes)} nodes")
    # Per-module summary
    rows = []
    for direction in DIRS:
        by = {lab: frames[(direction, lab)].drop_duplicates("path")
              .set_index("path") for lab in LABELS}
        psets = {lab: set(frames[(direction, lab)].path) for lab in LABELS}
        shared = psets["FAFB"] & psets["MCNS"]
        endpoint = (lambda p: p.split("->")[0]) if direction == "input" else \
                   (lambda p: p.split("->")[-1])
        modules = sorted({endpoint(p) for p in set().union(*psets.values())}
                         - CLOCK)
        for module in modules:
            fm = [p for p in shared if endpoint(p) == module]
            if direction == "input":
                vals = [p for p in fm if p.split("->")[-1] in CLOCK]
            else:
                vals = [p for p in fm if p.split("->")[0] in CLOCK]
            cr = []
            for p in vals:
                cr.append(min(float(by["FAFB"].loc[p].min_ratio_adj),
                              float(by["MCNS"].loc[p].min_ratio_adj)))
            edges = {(a, b) for p in vals for a, b in
                     zip(p.split("->"), p.split("->")[1:])}
            nodes = {n for e in edges for n in e}
            rows.append({
                "direction": direction, "module": module,
                "FAFB_paths": sum(endpoint(p) == module
                                  for p in psets["FAFB"]),
                "MCNS_paths": sum(endpoint(p) == module
                                  for p in psets["MCNS"]),
                "BANC_paths": sum(endpoint(p) == module
                                  for p in psets["BANC"]),
                "shared_FAFB_MCNS_paths": len(vals),
                "shared_FAFB_MCNS_5pct": sum(x > SUMMARY for x in cr),
                "shared_edges": len(edges), "shared_nodes": len(nodes),
            })
    out = pd.DataFrame(rows).sort_values(["direction", "module"])
    out.to_csv(LANE / "per_module_summary.csv", index=False)
    with (SRC / "README.md").open("w") as fh:
        fh.write("# modules 3 % source data\n\n")
        fh.write("Per-direction, per-dataset accepted paths, edges and nodes "
                 "at the 3 % gate. `native_path` preserves DROCAT spelling; "
                 "`path` is the canonicalized mapped path.\n\n")
        for direction in DIRS:
            fh.write(f"## {direction}\n\n| Dataset | Paths | Edges | Nodes |\n"
                     "| --- | ---: | ---: | ---: |\n")
            for lab, (a, b, c) in counts[direction].items():
                fh.write(f"| {lab} | {a} | {b} | {c} |\n")
            fh.write("\n")
        fh.write("`per_module_summary.csv` carries each module's per-volume "
                 "accepted paths, FAFB+MCNS shared paths, 5 % subset and "
                 "shared edge/node counts. Visceral has no FAFB; its MCNS 2 % "
                 "exception is handled separately.\n\n"
                 "Counts are deduplicated by mapped path, so an N-to-1 fold "
                 "reduces a volume's store below its native production count "
                 "(FAFB input 55,860 of 56,908 native paths). The production "
                 "gate remains the native count.\n")
    log("[116] per-module summary:\n" + out.to_string(index=False))
    log("[116] DONE")


if __name__ == "__main__":
    main()
