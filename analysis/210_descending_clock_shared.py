#!/usr/bin/env python
"""210 — deliverable table for descending family -> clock shared paths.

Reads the new 1 % descending-input production from `209` and writes the exact
FAFB+MCNS shared paths, their all-excitatory flag, BANC path support and the
seven-family summary used by the reciprocal DN rows.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_paths_32types_support as cs32  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()

ROOT = (be.PROJECT / "data/processed/clock_network_32types_paths"
        / "clock_net_module_paths_descending_input_1pct_v1")
OUT = cs32.CLOCK_PATHS / "module-summary" / "descending-to-clock"
TABLES = OUT / "tables"
RECORD = be.PROJECT / "records" / "2026-11-03_type_mapper-descending-clock-paths"
SAFES = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
         "BANC": "banc_v888"}
CLOCKS = set(cs32.CLOCK_TYPES)
FAMILIES = [
    "descending_DN_other", "descending_DNc", "descending_DNd",
    "descending_DNg", "descending_DNge", "descending_DNp",
    "descending_DNpe",
]


def log(*a):
    print("[210]", *a, flush=True)


def all_excitatory(f_nts, m_nts, toks):
    if len(f_nts) != len(toks) - 1 or len(m_nts) != len(toks) - 1:
        raise SystemExit(f"[210] NT/hop length mismatch: {'->'.join(toks)}")
    keep = [i for i in range(len(f_nts)) if toks[i] not in CLOCKS]
    cons = [(f_nts[i] if (f_nts[i] and m_nts[i] and f_nts[i] == m_nts[i])
             else None) for i in keep]
    return bool(cons) and all(x == "acetylcholine" for x in cons)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    log(f"[210] descending shared table — {datetime.now():%Y-%m-%d %H:%M:%S}")
    frames = {lab: pd.read_csv(ROOT / "production" / "input" / safe
                               / "route_paths_type.csv", dtype={"path": str})
              for lab, safe in SAFES.items()}
    fmap = frames["FAFB"].drop_duplicates("path").set_index("path")
    mmap = frames["MCNS"].drop_duplicates("path").set_index("path")
    bmap = frames["BANC"].drop_duplicates("path").set_index("path")
    ds_counts = {lab: Counter(frame.path.str.split("->").str[0])
                 for lab, frame in frames.items()}
    rows = []
    for path in sorted(set(fmap.index) & set(mmap.index)):
        toks = path.split("->")
        family, clock = toks[0], toks[-1]
        if family not in FAMILIES or clock not in CLOCKS:
            continue
        f = fmap.loc[path]
        m = mmap.loc[path]
        f_nts = json.loads(f["nt_types"])
        m_nts = json.loads(m["nt_types"])
        row = {
            "family": family,
            "clock": clock,
            "path": path,
            "n_hops": len(toks) - 1,
            "min_ratio_adj_FAFB": float(f["min_ratio_adj"]),
            "min_weight_FAFB": float(f["min_weight"]),
            "min_ratio_adj_MCNS": float(m["min_ratio_adj"]),
            "min_weight_MCNS": float(m["min_weight"]),
            "shared_min_ratio_adj": min(float(f["min_ratio_adj"]),
                                        float(m["min_ratio_adj"])),
            "shared_min_weight": min(float(f["min_weight"]),
                                     float(m["min_weight"])),
            "all_excitatory": all_excitatory(f_nts, m_nts, toks),
            "BANC_path_support": path in bmap.index,
            "BANC_min_ratio_adj": (
                float(bmap.loc[path, "min_ratio_adj"])
                if path in bmap.index else None),
            "BANC_min_weight": (
                float(bmap.loc[path, "min_weight"])
                if path in bmap.index else None),
        }
        rows.append(row)
    paths = pd.DataFrame(rows)
    if paths.empty:
        raise SystemExit("[210] no F/M shared descending paths")
    paths.to_csv(TABLES / "FM_shared_paths.csv", index=False)
    summary_rows = []
    for family in FAMILIES:
        d = paths[paths.family == family]
        total = len(d)
        ach = int(d.all_excitatory.sum())
        summary_rows.append({
            "family": family,
            "FAFB_paths": int(ds_counts["FAFB"][family]),
            "MCNS_paths": int(ds_counts["MCNS"][family]),
            "BANC_paths": int(ds_counts["BANC"][family]),
            "FM_shared_paths": total,
            "all_excitatory_paths": ach,
            "proportion": ach / total if total else None,
            "percent": 100.0 * ach / total if total else None,
            "BANC_supported_shared_paths": int(d.BANC_path_support.sum()),
        })
    summary = pd.DataFrame(summary_rows)
    summary.to_csv(TABLES / "family_summary.csv", index=False)
    lines = [
        "# Descending DN family → clock shared paths (1 %)",
        "",
        "New 1 % typed-lane production for the seven descending families as",
        "sources and the 32 clock types as targets. The table reports exact",
        "FAFB+MCNS shared paths, the all-excitatory flag, and BANC path support",
        "as a diagnostic. This is not a reversal of the clock→DN output paths.",
        "",
        "| family | FAFB | MCNS | BANC | F-M shared | all-excitatory | share | BANC-supported |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in summary.itertuples(index=False):
        share = "—" if pd.isna(r.proportion) else f"{r.percent:.2f} %"
        lines.append(
            f"| `{r.family}` | {r.FAFB_paths:,} | {r.MCNS_paths:,} | "
            f"{r.BANC_paths:,} | {r.FM_shared_paths:,} | "
            f"{r.all_excitatory_paths:,} | {share} | "
            f"{r.BANC_supported_shared_paths:,} |")
    lines += [
        "",
        "The per-module I/O summary (`208`) pools these seven families into "
        f"the single `DN` input row ({int(summary.all_excitatory_paths.sum()):,}"
        f" / {int(summary.FM_shared_paths.sum()):,} = "
        f"{100.0 * summary.all_excitatory_paths.sum() / summary.FM_shared_paths.sum():.2f} %); "
        "this table remains the family-level drill-down.",
        "",
        "Tables: `tables/FM_shared_paths.csv` (path-level F/M metrics, "
        "all-excitatory flag, BANC support) and `tables/family_summary.csv`.",
        "",
        "Scripts: `analysis/209_descending_to_clock_paths.py` (production) and "
        "`analysis/210_descending_clock_shared.py` (this table).",
        "",
    ]
    (OUT / "README.md").write_text("\n".join(lines), encoding="utf-8")
    manifest = {
        "scripts": ["analysis/209_descending_to_clock_paths.py",
                     "analysis/210_descending_clock_shared.py"],
        "operation": "descending DN family -> clock 1 % typed-lane production and shared table",
        "drocat_head": "e087fd53ecec2d6a3945ea92f3308dbcb0db7258",
        "drocat_dirty": False,
        "rule": ">=3 synapses, type-simple, exact realized min_ratio_adj > 1 %, top-1000 per pair, clock relays allowed; F/M shared exact paths",
        "source_groups": FAMILIES,
        "targets": 32,
        "production_root": str(ROOT.relative_to(be.PROJECT)),
        "tables": ["tables/FM_shared_paths.csv", "tables/family_summary.csv"],
        "family_totals": summary.to_dict("records"),
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(summary.to_string(index=False))
    be.write_provenance(RECORD)
    log("[210] DONE")


if __name__ == "__main__":
    main()
