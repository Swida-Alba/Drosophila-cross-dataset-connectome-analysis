#!/usr/bin/env python
"""161 — the ≥1-synapse backend layer under FMshared_noBANC_min1.

Question
    What does the 32-type clock network look like at the **synapse ≥ 1**
    floor — the full-connection baseline — for the volumes that can express
    it? Only FAFB and male-CNS re-run: **BANC's release is itself
    3-floored**, so "BANC at ≥1" is its ≥3 data (staged verbatim, with a
    floor note), and "no BANC support" is threshold-invariant.

How
    The same backend calls as the ≥3 lane, one floor lower, into bulk run
    folders under `data/processed/clock_network_32types/` and lane-style
    tables into `FMshared_noBANC_min1/backend_tables/`:

    network   140's Connection>Network run (`skip_bodyId=True`, unsuffixed)
              at `min_synapse_num=1` → `01_baseline_network_<ds>_type_edges.csv`.
    conserved 142's union/class reduction re-computed from the three staged
              `01` tables (FAFB/MCNS ≥1, BANC ≥3) → `11_conservation_classes.csv`
              (m108's clock-clock gate reads it at the ≥1 floor).
    hemi      69's run (`separate_hemispheres=True`, `symmetry_analysis=True`)
              at floor 1 → `12_hemisphere_{ipsi,contra}_<ds>.csv` per volume.
    pairs     143's reduction at floor 1 (74's f1 bodyId runs) →
              `15_bodyid_pair_edges_<ds>.csv` for the coverage pages.
              The one-interlayer (relay) lane is NOT run at ≥1 (user,
              2026-11-11).
    nt        141's per-edge transmitter builder on `74`'s existing
              floor-1 bodyId runs (`coverage_<ds>_v3_f1`) →
              `07_nt_per_type_edge_<ds>.csv` — no new backend call.
    io        108's cache scan at `FLOOR=1` (all three volumes; BANC's
              equals its ≥3 scan) → `20_direct_io_*`.

Outputs
    `data/clock-network-32types/FMshared_noBANC_min1/backend_tables/` — the
    ≥1 lane-equivalent tables (`01`, `11`, `07`, `12`, `15`, `20` families,
    the exact ≥3 schemas) and this run's manifest; bulk run folders
    `network_<abbrev>_min1` and `network_<abbrev>_min1hemi` under the
    processed lane folder; a records folder. The figure family that consumes
    these tables is `162`.
"""
import argparse
import json
import shutil
import sys
import types
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[0]))
sys.path.insert(0, str(Path(__file__).parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()
import _clock_network_32types_support as cs  # noqa: E402


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).with_name(filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


import importlib.util  # noqa: E402
m140 = _load("m140", "140_clock_32types_network.py")
m69 = _load("m69", "69_clock_hemisphere_network.py")
m141 = _load("m141", "141_clock_32types_figures.py")
m143 = _load("m143", "143_clock_32types_bodyid_coverage.py")
m108 = _load("m108", "108_clock_direct_io.py")

STAGE = cs.DELIVERABLE / "FMshared_noBANC_min1" / "backend_tables"
RUNS_DIR = cs.PROCESSED_RUNS
#: 140's RUNS rows are (abbrev, min_syn, expected, combined column).
FLOOR = 1
VOLUMES = {"flywire_FAFB_v783": ("fafb_v783", 242),
           "male-cns:v1.0": ("mcns_v1_0", 245)}
BANC = "banc_v888"
LABELS = {"flywire_FAFB_v783": "FAFB", "male-cns:v1.0": "MCNS",
          "banc_v888": "BANC"}


def log(*a):
    print(*a, flush=True)


def stage_11():
    """142's union/class reduction on the staged >=1 `01` tables."""
    frames = {}
    for ds, stem in (("flywire_FAFB_v783", "flywire_FAFB_v783"),
                     ("male-cns:v1.0", "male-cns_v1_0"),
                     ("banc_v888", "banc_v888")):
        d = pd.read_csv(STAGE / f"01_baseline_network_{stem}_type_edges.csv",
                        dtype={"type_pre": str, "type_post": str})
        frames[ds] = {(r.type_pre, r.type_post): float(r.weight)
                      for r in d.itertuples()}
    keys = set().union(*frames.values())
    rows = []
    for a, b in sorted(keys):
        present = {ds: int((a, b) in frames[ds]) for ds in frames}
        n = sum(present.values())
        weights = [frames[ds][(a, b)] for ds in frames if present[ds]]
        rows.append({
            "edge_key": f"{a} -> {b}", "source": a, "target": b,
            "class": {1: "unique", 2: "shared", 3: "conserved"}[n],
            "n_datasets": n,
            "fafb_present": present["flywire_FAFB_v783"],
            "mcns_present": present["male-cns:v1.0"],
            "banc_present": present[BANC],
            "fafb_weight": frames["flywire_FAFB_v783"].get((a, b), 0.0),
            "mcns_weight": frames["male-cns:v1.0"].get((a, b), 0.0),
            "banc_weight": frames[BANC].get((a, b), 0.0),
            "weight": sum(weights) / n,
        })
    out = pd.DataFrame(rows)
    out.to_csv(STAGE / "11_conservation_classes.csv", index=False)
    tally = out["class"].value_counts().to_dict()
    log(f"[161] staged 11: {len(out)} edges {tally}")
    return tally


def run_network(labels):
    """140's run_one at floor 1 for FAFB and MCNS; BANC staged at its floor."""
    m140.RUNS = {ds: (abbrev, FLOOR, n, "")
                 for ds, (abbrev, n) in VOLUMES.items()}
    m140.RUNS[BANC] = ("banc_v888", 3, 197, "")
    m140.TABLES = STAGE
    metrics = {}
    for ds, (abbrev, n) in VOLUMES.items():
        met, _dropped = m140.run_one(ds, labels, n, "min1", log)
        metrics[ds] = met
    tracked_banc = (cs.TABLES / "01_baseline_network_banc_v888_type_edges.csv")
    shutil.copyfile(tracked_banc,
                    STAGE / "01_baseline_network_banc_v888_type_edges.csv")
    log("[161] BANC 01 staged from the tracked >=3 table (its release is "
        "3-floored; there is no BANC >=1 data)")
    metrics[BANC] = {"dataset": BANC, "min_synapse": 3,
                     "note": "staged tracked >=3 table (BANC floor)"}
    return metrics


def run_hemi():
    """69's run_one at floor 1 for FAFB and MCNS; BANC 12 tables staged."""
    proxy = types.SimpleNamespace(
        **{k: getattr(cs, k) for k in dir(cs) if not k.startswith("_")})
    proxy.TABLES = STAGE
    proxy.write_deliverable = (
        lambda name, frame: frame.to_csv(STAGE / name, index=False))
    m69.cs = proxy
    m69.SOURCE_NAME = "clock_32types"
    m69.RUNS = {ds: (abbrev, FLOOR) for ds, (abbrev, _n) in VOLUMES.items()}
    m69.RUNS[BANC] = ("banc_v888", 3)
    metrics = {}
    for ds, (abbrev, n) in VOLUMES.items():
        log(f"[161] hemisphere run {ds} at floor {FLOOR}")
        m69.run_one(ds, n, "min1hemi", log)
        metrics[ds] = {"run_folder": f"network_{abbrev}_min1hemi",
                       "min_synapse": FLOOR}
    return metrics


def run_nt(labels, per_ds):
    """141's per-edge NT builder on 74's existing floor-1 bodyId runs.

    `members` is 141's label-map shape: per dataset, one bodyId list per
    label, in label order.
    """
    m141.TABLES = STAGE
    members = {ds: [per_ds[ds][t] for t in labels] for ds in VOLUMES}
    out = {}
    for ds, (abbrev, _n) in VOLUMES.items():
        nt_run = be.PROCESSED / "clock_network" / f"coverage_{abbrev}_v3_f1"
        # build_nt_table gates the NT edges against the staged >=1 01 table.
        nt = m141.build_nt_table(ds, labels, members, nt_run, log, False)
        out[ds] = len(nt)
    return out


def run_pairs(labels, per_ds):
    """143's reduction at floor 1: staged 15_bodyid_pair_edges tables.

    The ≥1 figure family's coverage pages consume these; the type cells are
    gated against the staged ≥1 `01` tables.
    """
    m74 = m143.m74
    m74.cs = cs
    m74.TYPE_ORDER = list(labels)
    label_of = {ds: {b: t for t, ids in per_ds[ds].items() for b in ids}
                for ds in VOLUMES}
    out = {}
    for ds, (abbrev, stem) in (("flywire_FAFB_v783", ("fafb_v783", "flywire_FAFB_v783")),
                               ("male-cns:v1.0", ("mcns_v1_0", "male-cns_v1_0"))):
        roster = per_ds[ds]
        t = m143.relabel(m143.read_run(ds, 1, log), label_of[ds], ds, log)
        pairs = m74.pair_frame(t, roster, ds, FLOOR, log)
        te = pd.read_csv(STAGE / f"01_baseline_network_{stem}_type_edges.csv",
                         dtype={"type_pre": str, "type_post": str})
        want = set(zip(te["type_pre"], te["type_post"]))
        got = set(zip(pairs["type_pre"], pairs["type_post"]))
        if got != want:
            cs.fail(f"{ds}: floor-1 bodyId cells != staged 01 edges "
                    f"(missing {sorted(want - got)[:3]}, "
                    f"extra {sorted(got - want)[:3]})")
        pairs.to_csv(STAGE / f"15_bodyid_pair_edges_{abbrev}.csv", index=False)
        out[ds] = len(pairs)
    return out


def run_io():
    """108's cache scan at FLOOR=1, staged; BANC's equals its >=3 scan."""
    m108.cs = types.SimpleNamespace(
        **{k: getattr(cs, k) for k in dir(cs) if not k.startswith("_")})
    m108.TABLES = STAGE
    m108.FIGURES = RUNS_DIR / "io_min1_figures"
    m108.FLOOR = FLOOR
    m108.EXPECTED_ROSTER = {"FAFB": 242, "MCNS": 245, "BANC": 197}
    m108.CLOCK = set(cs.CLOCK_TYPES)
    m108.TYPE_ORDER = list(cs.CLOCK_TYPES)
    colour = cs.normalized_clock_colors()
    m108.m86.clock_color_map = lambda: {t: colour[t] for t in colour}
    # 108 writes its own record; route it to a dedicated folder (its prose
    # cites the 21-type >=3 counts, so it must not pose as this run's).
    rec_dir = be.new_record("type_mapper-clock-direct-io-min1")
    orig_new_record = be.new_record
    be.new_record = lambda _topic: rec_dir
    try:
        sys.argv = ["161", "--stamp", "min1"]
        m108.main()
    finally:
        be.new_record = orig_new_record
    counts = {
        "shared_edges": len(pd.read_csv(
            STAGE / "20_direct_io_shared_fafb_mcns.csv")),
        "record": str(rec_dir.relative_to(be.PROJECT)),
    }
    for ds in ("flywire_FAFB_v783", "male-cns_v1_0", "banc_v888"):
        counts[f"edges_{ds}"] = len(pd.read_csv(
            STAGE / f"20_direct_io_edges_{ds}.csv"))
    return counts


def main():
    ap = argparse.ArgumentParser(description="161 >=1 backend layer")
    ap.add_argument("--stamp", default="v1")
    ap.add_argument("--only", default="network,conserved,hemi,nt,pairs,io",
                    help="comma list of network,conserved,hemi,nt,pairs,io")
    args = ap.parse_args()
    groups = {g.strip() for g in args.only.split(",") if g.strip()}
    STAGE.mkdir(parents=True, exist_ok=True)
    log(f"[161] >=1 backend layer — {datetime.now():%Y-%m-%d %H:%M:%S} "
        f"stamp={args.stamp} groups={sorted(groups)}")
    labels, per_ds, counts = cs.gate_label_map(log=log)
    man = {
        "script": "analysis/161_clock_32types_min1_backend.py",
        "operation": "161 — the >=1-synapse backend layer under "
                     "FMshared_noBANC_min1 (direct network, hemisphere, "
                     "NT, bodyId pairs, I/O; no one-interlayer lane)",
        "stamp": args.stamp,
        "floor": FLOOR,
        "banc_floor_note": "BANC's release is itself 3-floored; its staged "
                           "tables are the tracked >=3 lane tables verbatim",
        "label_map": {"path": str(cs.LABEL_MAP.relative_to(be.PROJECT)),
                      "sha256": cs.sha256(cs.LABEL_MAP),
                      "population": counts},
    }
    if "network" in groups:
        man["network"] = run_network(labels)
    if "conserved" in groups:
        man["conserved"] = stage_11()
    if "hemi" in groups:
        man["hemisphere"] = run_hemi()
    if "nt" in groups:
        if "network" not in groups:
            cs.fail("nt needs the staged >=1 01 tables (run network first)")
        man["nt"] = run_nt(labels, per_ds)
    if "pairs" in groups:
        if "network" not in groups:
            cs.fail("pairs needs the staged >=1 01 tables (run network first)")
        man["pairs"] = run_pairs(labels, per_ds)
    if "io" in groups:
        if "conserved" not in groups:
            cs.fail("io needs the staged >=1 11 table (run conserved first)")
        man["io"] = run_io()
    man["written_at"] = f"{datetime.now():%Y-%m-%dT%H:%M:%S}"
    # Each --only pass rewrites only its own stage keys; keep the others.
    man_path = STAGE / "backend_manifest.json"
    if man_path.is_file():
        prior = json.loads(man_path.read_text(encoding="utf-8"))
        for key, value in prior.items():
            man.setdefault(key, value)
    man_path.write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    record_md = [
        "# 161 — the >=1-synapse backend layer under FMshared_noBANC_min1 "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** The 32-type clock network at the synapse ≥1 floor — "
        "FAFB and male-CNS re-run one floor below the ≥3 lane; BANC is "
        "staged from the ≥3 lane (its release is 3-floored, so BANC "
        "support — and therefore \"no BANC support\" — is "
        "threshold-invariant).",
        "",
        "**Method.** 140's Network run at `min_synapse_num=1`; 142's "
        "union/class reduction on the staged `01` tables; 69's hemisphere "
        "run at floor 1; 143's reduction at floor 1 (74's f1 bodyId runs); "
        "141's NT builder on the same f1 runs (no new backend call); 108's "
        "cache scan at `FLOOR=1`. The one-interlayer (relay) lane is not "
        "run at ≥1 (user, 2026-11-11).",
        "",
        f"**Groups run:** {sorted(groups)}.",
        "",
        "**Outputs.** `FMshared_noBANC_min1/backend_tables/` (the ≥1 "
        "lane-equivalent tables, ≥3 schemas) + the bulk run folders "
        "`network_<abbrev>_min1` and `network_<abbrev>_min1hemi`; consumed "
        "by `162`.",
    ]
    rec = cs.write_record(
        f"{be.PRODUCER}-clock-network-32types-min1-backend-{args.stamp}",
        man, record_md_lines=record_md)
    log(f"[161] record: {rec.relative_to(be.PROJECT)}")
    log("[161] DONE")


if __name__ == "__main__":
    main()
