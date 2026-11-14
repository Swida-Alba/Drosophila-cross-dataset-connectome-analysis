#!/usr/bin/env python
"""212 — AN <-> clock exact FAFB+MCNS shared paths at 1 %.

Question
    For the ascending-neuron module, which AN -> clock and clock -> AN typed
    paths exist in FAFB and male-CNS, and what is shared across the two?

Inputs
    data/processed/clock_network_32types_paths/
      clock_net_module_paths_AN_1pct_v1/production/{input,output}/<ds>/
      route_paths_type.csv (from `211`)

Outputs
    data/clock-paths-32types/ascending/1pct/
      tables/input_FM_shared_paths.csv
      tables/output_FM_shared_paths.csv          (empty: no exact F/M path)
      tables/output_paths_{FAFB,MCNS,BANC}.csv   (per-volume paths)
      tables/output_clock_backbone_FM.csv        (shared 2-hop clock->relay)
      tables/summary.csv
      README.md
      manifest.json
    records/2026-11-03_type_mapper-ascending-clock-paths/

Rule
    FAFB+MCNS shared = the exact same typed path string. AN -> clock keeps the
    path-level shared unit and reports the minimum of each volume's realized
    `min_ratio_adj` / `min_weight`. Clock -> AN full paths do not match across
    volumes (different relay spellings), so the shared unit there is the
    2-hop clock -> relay prefix; its full-path hops and metrics are kept.
    `all_excitatory` = every non-clock presynaptic hop has FAFB+MCNS
    consensus ACh; clock-presynaptic hops are ignored. BANC is diagnostic.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402
import _clock_paths_32types_support as cs32  # noqa: E402

ROOT = (cs32.PROCESSED_RUNS / "clock_net_module_paths_AN_1pct_v1")
OUT = cs32.CLOCK_PATHS / "ascending" / "1pct"
TABLES = OUT / "tables"
RECORD = be.PROJECT / "records" / "2026-11-03_type_mapper-ascending-clock-paths"
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
         "BANC": "banc_v888"}
CLOCKS = set(cs32.CLOCK_TYPES)
SHARED_COLUMNS = [
    "direction", "clock", "path", "n_hops", "min_ratio_adj_FAFB",
    "min_weight_FAFB", "min_ratio_adj_MCNS", "min_weight_MCNS",
    "shared_min_ratio_adj", "shared_min_weight", "all_excitatory",
    "BANC_path_support", "BANC_min_ratio_adj", "BANC_min_weight",
]


def log(*a):
    print("[212]", *a, flush=True)


def fail(msg):
    raise SystemExit(f"[212] {msg}")


def load(direction, lab):
    path = (ROOT / "production" / direction / SAFES[lab]
            / "route_paths_type.csv")
    if not path.is_file():
        fail(f"missing production table: {path}")
    return pd.read_csv(path, dtype={"path": str}).drop_duplicates("path")


def all_excitatory(f_nts, m_nts, toks):
    keep = [i for i in range(len(f_nts)) if toks[i] not in CLOCKS]
    cons = [(f_nts[i] if (f_nts[i] and m_nts[i] and f_nts[i] == m_nts[i])
             else None) for i in keep]
    return bool(cons) and all(x == "acetylcholine" for x in cons)


def shared_paths(direction):
    frames = {lab: load(direction, lab) for lab in SAFES}
    fmap = frames["FAFB"].set_index("path")
    mmap = frames["MCNS"].set_index("path")
    bmap = frames["BANC"].set_index("path")
    shared = sorted(set(fmap.index) & set(mmap.index))
    rows = []
    for path in shared:
        toks = path.split("->")
        clock = toks[-1] if direction == "input" else toks[0]
        if clock not in CLOCKS:
            fail(f"{direction}: endpoint is not a clock: {path}")
        frow, mrow = fmap.loc[path], mmap.loc[path]
        f_nts = json.loads(frow.nt_types)
        m_nts = json.loads(mrow.nt_types)
        if len(f_nts) != len(toks) - 1 or len(m_nts) != len(toks) - 1:
            fail(f"{direction}: NT/hop length mismatch: {path}")
        rows.append({
            "direction": direction,
            "clock": clock,
            "path": path,
            "n_hops": len(toks) - 1,
            "min_ratio_adj_FAFB": float(frow.min_ratio_adj),
            "min_weight_FAFB": int(frow.min_weight),
            "min_ratio_adj_MCNS": float(mrow.min_ratio_adj),
            "min_weight_MCNS": int(mrow.min_weight),
            "shared_min_ratio_adj": float(min(frow.min_ratio_adj,
                                              mrow.min_ratio_adj)),
            "shared_min_weight": int(min(frow.min_weight, mrow.min_weight)),
            "all_excitatory": all_excitatory(f_nts, m_nts, toks),
            "BANC_path_support": int(path in bmap.index),
            "BANC_min_ratio_adj": (float(bmap.loc[path, "min_ratio_adj"])
                                   if path in bmap.index else None),
            "BANC_min_weight": (int(bmap.loc[path, "min_weight"])
                                if path in bmap.index else None),
        })
    table = pd.DataFrame(rows, columns=SHARED_COLUMNS)
    counts = {lab: len(frames[lab]) for lab in SAFES}
    return table, counts, frames


def output_volume_tables(frames):
    for lab, frame in frames.items():
        d = frame.copy()
        d["clock"] = d.path.str.split("->").str[0]
        d["n_hops"] = d.path.str.split("->").str.len() - 1
        cols = ["clock", "path", "n_hops", "min_ratio_adj", "min_weight",
                "nt_types"]
        d[cols].sort_values(["clock", "path"]).to_csv(
            TABLES / f"output_paths_{lab}.csv", index=False)


def backbone(frames, depth=2):
    def prefixes(frame):
        out = {}
        for path in frame.path:
            toks = path.split("->")
            key = "->".join(toks[:depth])
            out.setdefault(key, []).append(path)
        return out
    p = {lab: prefixes(frames[lab]) for lab in SAFES}
    shared = sorted(set(p["FAFB"]) & set(p["MCNS"]))
    rows = []
    fmap = frames["FAFB"].set_index("path")
    mmap = frames["MCNS"].set_index("path")
    for key in shared:
        fpaths, mpaths = p["FAFB"][key], p["MCNS"][key]
        hops = [len(x.split("->")) - 1 for x in fpaths + mpaths]
        ratios = ([float(fmap.loc[x, "min_ratio_adj"]) for x in fpaths]
                  + [float(mmap.loc[x, "min_ratio_adj"]) for x in mpaths])
        weights = ([int(fmap.loc[x, "min_weight"]) for x in fpaths]
                   + [int(mmap.loc[x, "min_weight"]) for x in mpaths])
        rows.append({
            "clock": key.split("->")[0],
            "prefix": key,
            "FAFB_paths": len(fpaths),
            "MCNS_paths": len(mpaths),
            "BANC_paths": len(p["BANC"].get(key, [])),
            "n_hops_min": min(hops),
            "n_hops_max": max(hops),
            "min_ratio_adj_min": min(ratios),
            "min_weight_max": max(weights),
        })
    return pd.DataFrame(rows)


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    log(f"[212] AN shared paths — {datetime.now():%Y-%m-%d %H:%M:%S}")
    summary_rows = []
    counts = {}

    in_table, in_counts, _ = shared_paths("input")
    in_table.to_csv(TABLES / "input_FM_shared_paths.csv", index=False)
    counts["input"] = in_counts
    summary_rows.append({
        "direction": "input",
        "shared_unit": "exact path",
        "FAFB_paths": in_counts["FAFB"],
        "MCNS_paths": in_counts["MCNS"],
        "BANC_paths": in_counts["BANC"],
        "FM_shared_paths": len(in_table),
        "FM_shared_prefix2": None,
        "clocks_covered": int(in_table.clock.nunique()),
        "all_excitatory_paths": int(in_table.all_excitatory.sum()),
        "all_excitatory_share": (float(in_table.all_excitatory.mean())
                                 if len(in_table) else None),
        "BANC_supported_shared_paths": int(in_table.BANC_path_support.sum()),
        "min_hops": int(in_table.n_hops.min()),
        "max_hops": int(in_table.n_hops.max()),
        "top_clocks": "; ".join(
            f"{k} {v}" for k, v in
            in_table.groupby("clock").size().sort_values(
                ascending=False).head(5).items()),
        "note": "",
    })
    log(f"input: FAFB {in_counts['FAFB']:,} / MCNS {in_counts['MCNS']:,} / "
        f"BANC {in_counts['BANC']:,} -> {len(in_table):,} shared paths over "
        f"{in_table.clock.nunique()} clocks; all-exc "
        f"{int(in_table.all_excitatory.sum())}")

    out_table, out_counts, out_frames = shared_paths("output")
    out_table.to_csv(TABLES / "output_FM_shared_paths.csv", index=False)
    output_volume_tables(out_frames)
    back = backbone(out_frames)
    back.to_csv(TABLES / "output_clock_backbone_FM.csv", index=False)
    counts["output"] = out_counts
    summary_rows.append({
        "direction": "output",
        "shared_unit": "2-hop clock->relay prefix",
        "FAFB_paths": out_counts["FAFB"],
        "MCNS_paths": out_counts["MCNS"],
        "BANC_paths": out_counts["BANC"],
        "FM_shared_paths": len(out_table),
        "FM_shared_prefix2": len(back),
        "clocks_covered": int(back.clock.nunique()) if len(back) else 0,
        "all_excitatory_paths": int(out_table.all_excitatory.sum())
        if len(out_table) else 0,
        "all_excitatory_share": (float(out_table.all_excitatory.mean())
                                 if len(out_table) else None),
        "BANC_supported_shared_paths": int(out_table.BANC_path_support.sum())
        if len(out_table) else 0,
        "min_hops": int(back.n_hops_min.min()) if len(back) else None,
        "max_hops": int(back.n_hops_max.max()) if len(back) else None,
        "top_clocks": "; ".join(
            f"{k} {v}" for k, v in
            back.groupby("clock").size().sort_values(
                ascending=False).head(5).items()) if len(back) else "",
        "note": ("no exact F/M shared path (different relay spellings); "
                 "the shared unit is the 2-hop clock->relay prefix"),
    })
    log(f"output: FAFB {out_counts['FAFB']:,} / MCNS {out_counts['MCNS']:,} / "
        f"BANC {out_counts['BANC']:,}; exact shared {len(out_table)}; "
        f"shared 2-hop prefixes {len(back)} over "
        f"{back.clock.nunique() if len(back) else 0} clocks")

    summary = pd.DataFrame(summary_rows)
    summary.to_csv(TABLES / "summary.csv", index=False)
    lines = [
        "# Ascending neuron (AN) <-> clock paths at 1 %",
        "",
        "New module lane for the ascending neurons. AN = every neuron whose",
        "superclass label contains `ascending`: FAFB `super_class ==",
        "ascending` (2,362); MCNS `ascending_neuron`, `sensory_ascending`,",
        "`efferent_ascending`, `sensory_ascending_tbc` (2,393); BANC",
        "`ascending`, `sensory_ascending`, `ascending_visceral_circulatory`",
        "(2,371).",
        "",
        "Both directions run through the module lane (`103` backend): >=3",
        "synapses, type-simple, exact realized `min_ratio_adj` > 1 %,",
        "top-1000 per pair, input with clock relays allowed, output with no",
        "relay-through-target, common max-Lt scope. BANC is diagnostic.",
        "",
        "| direction | shared unit | FAFB | MCNS | BANC | shared | clocks | all-exc | BANC-supported | hops |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in summary.itertuples(index=False):
        shared = (f"{int(row.FM_shared_paths):,}" if row.direction == "input"
                  else f"{int(row.FM_shared_prefix2):,} prefixes")
        exc = (f"{row.all_excitatory_paths:,}"
               + (f" ({row.all_excitatory_share:.1%})"
                  if pd.notna(row.all_excitatory_share) else ""))
        lines.append(
            f"| {row.direction} | {row.shared_unit} | {row.FAFB_paths:,} | "
            f"{row.MCNS_paths:,} | {row.BANC_paths:,} | {shared} | "
            f"{row.clocks_covered} | {exc} | "
            f"{row.BANC_supported_shared_paths:,} | "
            f"{row.min_hops}–{row.max_hops} |")
    lines += [
        "",
        "AN -> clock: **719 exact FAFB+MCNS shared paths over all 32 clock",
        "types**, hops 1–4, 234 BANC-supported, 213 all-excitatory. The",
        "clock -> AN full paths do **not** match across FAFB and male-CNS",
        "(different relay spellings): FAFB 13,399 / MCNS 645 / BANC 0 paths,",
        "exact shared 0. The shared unit there is the 2-hop `clock -> relay`",
        "prefix: 146 shared prefixes over 28 clock types (FAFB 497 / MCNS",
        "262 prefix variants in total). BANC's clock -> AN discovery hit the",
        "6-hop cap without a validated path, so its 1 % production is empty.",
        "",
        "Figures: `figures/AN_to_clock_shared_paths_network.html` (32 edges /",
        "719 shared paths) and `figures/clock_to_AN_backbone_network.html`",
        "(28 edges / 146 shared 2-hop prefixes).",
        "",
        "Tables: `input_FM_shared_paths.csv`, `output_FM_shared_paths.csv`",
        "(empty), `output_paths_{FAFB,MCNS,BANC}.csv`,",
        "`output_clock_backbone_FM.csv`, `summary.csv`, and `AN_scope.csv`.",
        "",
        "Scripts: `analysis/211_ascending_to_clock_paths.py` (production),",
        "`analysis/212_ascending_clock_shared.py` (this table) and",
        "`analysis/213_ascending_clock_networks.py` (figures).",
        "",
    ]
    (OUT / "README.md").write_text("\n".join(lines), encoding="utf-8")
    prov = be.provenance()
    manifest = {
        "scripts": ["analysis/211_ascending_to_clock_paths.py",
                     "analysis/212_ascending_clock_shared.py"],
        "operation": "ascending module <-> clock 1 % typed-lane production and shared table",
        "drocat_head": prov["drocat_sha"],
        "drocat_dirty": prov["drocat_dirty"],
        "rule": (">=3 synapses, type-simple, exact realized min_ratio_adj > 1 %, "
                 "top-1000 per pair, input clock relays allowed, output no "
                 "relay-through-target; F/M shared exact paths for input, "
                 "2-hop clock->relay prefixes for output; BANC diagnostic"),
        "group": "AN",
        "targets": 32,
        "directions": ["input", "output"],
        "volume_paths": counts,
        "tables": ["tables/input_FM_shared_paths.csv",
                   "tables/output_FM_shared_paths.csv",
                   "tables/output_paths_FAFB.csv",
                   "tables/output_paths_MCNS.csv",
                   "tables/output_paths_BANC.csv",
                   "tables/output_clock_backbone_FM.csv",
                   "tables/summary.csv",
                   "tables/AN_scope.csv"],
        "figures": ["figures/AN_to_clock_shared_paths_network.html",
                    "figures/clock_to_AN_backbone_network.html"],
        "summary": summary.to_dict("records"),
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(summary.to_string(index=False))
    be.write_provenance(RECORD)
    log("[212] DONE")


if __name__ == "__main__":
    main()
