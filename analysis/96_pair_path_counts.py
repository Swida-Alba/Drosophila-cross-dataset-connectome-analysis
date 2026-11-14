#!/usr/bin/env python
"""96 — per-pair and per-depth path counts of the current scoped lane.

Question
    Where do the 140k type-simple scoped paths sit, by source-target pair
    and by hop depth? This quantifies why the local-scope production is an
    empirical clamp, not a bound that survives a deeper source query.

Inputs
    data/processed/clock_network/clock_net_r7r8_grouped_scope_v1/
      scoped_simple_v1/production/<ds>/route_paths_type.csv
    data/clock-paths/R7_R8-to-clock/tables/26_grouped_scope_paths.csv (conserved flags)

Outputs
    data/clock-paths/R7_R8-to-clock/tables/27_pair_path_counts.csv (42 pairs)
    data/clock-paths/R7_R8-to-clock/tables/27_pair_path_lengths.csv (depth curve)
    data/clock-paths/R7_R8-to-clock/tables/27_target_path_counts.csv (21 targets)
    records/<date>_type_mapper-r7r8-pair-path-counts/

Rule
    Counts are the native accepted type paths in each production run,
    before the 89 relay mapping. Conserved counts are the mapped paths
    selected in `26_grouped_scope_paths.csv`; all 23 conserved paths are
    present there by construction.
"""
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()

ROOT = (cs.PROCESSED_RUNS / "clock_net_r7r8_grouped_scope_v1"
        / "scoped_simple_v1" / "production")
LABELS = ["FAFB", "MCNS", "BANC"]
SAFES = {
    "FAFB": "flywire_FAFB_v783",
    "MCNS": "male-cns_v1_0",
    "BANC": "banc_v888",
}


def log(*a):
    print(*a, flush=True)


def main():
    log(f"[96] pair path counts — {datetime.now():%Y-%m-%d %H:%M:%S}")
    frames = {}
    for lab in LABELS:
        p = ROOT / SAFES[lab] / "route_paths_type.csv"
        if not p.is_file():
            cs.fail(f"production path table missing: {p}")
        d = pd.read_csv(p, dtype={"path": str})
        d["source"] = d.path.str.split("->").str[0]
        d["target"] = d.path.str.split("->").str[-1]
        d["length"] = d.path.str.count("->")
        frames[lab] = d
        log(f"[96] {lab}: {len(d):,} paths; length "
            f"{d.length.value_counts().sort_index().to_dict()}")

    cons = pd.read_csv(cs.PATH_TABLES / "26_grouped_scope_paths.csv")
    cons = cons[cons.conserved.astype(bool)]
    if len(cons) != 23:
        cs.fail(f"expected 23 selected conserved paths, got {len(cons)}")

    pairs = sorted(set().union(*[
        set(map(tuple, d[["source", "target"]].drop_duplicates().values))
        for d in frames.values()]))
    if len(pairs) != 42:
        cs.fail(f"expected 42 source-target pairs, got {len(pairs)}")
    rows = []
    for src, tgt in pairs:
        row = {"source": src, "target": tgt}
        for lab in LABELS:
            d = frames[lab]
            part = d[(d.source == src) & (d.target == tgt)]
            row[f"paths_{lab}"] = len(part)
            row[f"max_length_{lab}"] = (
                int(part.length.max()) if len(part) else None)
        row["total_paths"] = sum(row[f"paths_{lab}"] for lab in LABELS)
        row["max_length"] = max(
            [row[f"max_length_{lab}"] for lab in LABELS
             if row[f"max_length_{lab}"] is not None], default=None)
        row["conserved_paths"] = int(
            ((cons.source == src) & (cons.target == tgt)).sum())
        rows.append(row)
    pair_df = pd.DataFrame(rows)
    pair_df["share"] = pair_df.total_paths / pair_df.total_paths.sum()
    pair_df = pair_df.sort_values("total_paths", ascending=False)

    lengths = []
    for lab in LABELS:
        counts = frames[lab].length.value_counts().sort_index()
        total = int(counts.sum())
        for length, n in counts.items():
            lengths.append({
                "dataset": lab, "length": int(length), "paths": int(n),
                "share": float(n / total),
                "cumulative_share": float(counts.loc[:length].sum() / total),
            })
    length_df = pd.DataFrame(lengths)

    target_df = (pair_df.groupby("target", as_index=False)
                 [["paths_FAFB", "paths_MCNS", "paths_BANC",
                   "total_paths", "conserved_paths"]].sum()
                 .sort_values("total_paths", ascending=False))
    target_df["share"] = target_df.total_paths / target_df.total_paths.sum()

    cs.write_path_table("27_pair_path_counts.csv", pair_df)
    cs.write_path_table("27_pair_path_lengths.csv", length_df)
    cs.write_path_table("27_target_path_counts.csv", target_df)
    log(f"[96] pairs {len(pair_df)}; total {int(pair_df.total_paths.sum()):,}; "
        f"top {pair_df.iloc[0].source}->{pair_df.iloc[0].target} "
        f"{int(pair_df.iloc[0].total_paths):,}")

    top = pair_df.head(10)
    rec = cs.write_record(
        f"{be.PRODUCER}-r7r8-pair-path-counts",
        {
            "script": "analysis/96_pair_path_counts.py",
            "operation": "per-pair and per-depth path counts",
            "drocat_head": be.provenance()["drocat_sha"],
            "inputs": str(ROOT.relative_to(be.PROJECT)),
            "counts": {
                "per_dataset": {lab: int(len(frames[lab]))
                                for lab in LABELS},
                "total": int(pair_df.total_paths.sum()),
                "pairs": len(pair_df),
                "top_pairs": top[["source", "target", "total_paths"]]
                .to_dict(orient="records"),
                "lengths": {
                    lab: frames[lab].length.value_counts()
                    .sort_index().to_dict() for lab in LABELS},
            },
            "outputs": {
                "pairs": "data/clock-paths/R7_R8-to-clock/tables/27_pair_path_counts.csv",
                "lengths": "data/clock-paths/R7_R8-to-clock/tables/27_pair_path_lengths.csv",
                "targets": "data/clock-paths/R7_R8-to-clock/tables/27_target_path_counts.csv",
            },
        },
        record_md_lines=[
            f"# 96 — per-pair and per-depth path counts  "
            f"({datetime.now():%Y-%m-%d})",
            "",
            "**Question.** Where do the type-simple scoped paths sit by"
            " source-target pair and hop depth?",
            "",
            f"**Totals.** FAFB {len(frames['FAFB']):,} / MCNS"
            f" {len(frames['MCNS']):,} / BANC {len(frames['BANC']):,};"
            f" **{int(pair_df.total_paths.sum()):,}** paths across 42 pairs.",
            "",
            "**Depth curve.** "
            + "; ".join(
                f"{lab} " + ", ".join(
                    f"L{int(r.length)} {int(r.paths):,}"
                    for r in length_df[length_df.dataset == lab].itertuples())
                for lab in LABELS)
            + ".",
            "",
            "**Top pairs.** "
            + "; ".join(
                f"`{r.source}->{r.target}` {int(r.total_paths):,}"
                f" ({r.share:.1%})"
                for r in top.itertuples())
            + ".",
            "",
            "**Reading.** The counts grow steeply with depth (FAFB/MCNS"
            " have most paths at L6–L7), and two s-CPDN3C pairs hold 53 %"
            " of all paths. The local scope is therefore an empirical"
            " clamp fitted to these sources, not a scalability guarantee:"
            " a deeper source query moves the per-pair Lt and the same"
            " complete enumeration explodes. A top-k or per-pair"
            " strongest-first search is needed for new source populations.",
            "",
            "**Counting rule.** Native accepted type paths before the `89`"
            " relay mapping (mapping collapses 1,083 FAFB / 0 MCNS / 32"
            " BANC paths). Conserved counts are the mapped paths selected"
            " in `26_grouped_scope_paths.csv`; all 23 are present.",
        ])
    log(f"[96] record: {rec}")
    log("[96] DONE")


if __name__ == "__main__":
    main()
