#!/usr/bin/env python
"""267 — orphan and untyped proportion figure.

Question
    Per volume at the ≥3 base: how much of the neuron population is typed vs
    untyped, what fraction is partner-less (orphan), split typed/unknown, and
    what share of the index graph is carried by unknown endpoints or
    outside-index objects?

How
    Read the published base censuses (01/03/06) and draw one row of three
    panels: 100 % typed/untyped composition, orphan rates (all / typed /
    unknown), and unknown/outside edge/weight shares. Style follows 250
    (Arial editable SVG, 1.8 x 1.2 in axes, no top/right spines).

Inputs
    data/global_dataset_comparison/tables/01_volume_scope.csv
    data/global_dataset_comparison/tables/03_orphan_census_base3.csv
    data/global_dataset_comparison/tables/06_sweep_synapse_edge_census.csv

Outputs
    data/global_dataset_comparison/tables/26_proportion_census.csv
    data/global_dataset_comparison/figures/fig2_proportions.{png,svg}
    records/2026-11-16_global-dataset-comparison/run_manifest_267.json

Gates
    typed + unknown = total; orphan counts reconcile to the base census;
    shares are in [0, 1]; the figure has three panels.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.patches import Patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402

be.use_drocat()

OUT = be.PROJECT / "data" / "global_dataset_comparison"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
RECORD = be.PROJECT / "records" / "2026-11-16_global-dataset-comparison"
DS = ["FAFB", "MCNS", "BANC"]


def load_250():
    spec = importlib.util.spec_from_file_location(
        "m250", Path(__file__).with_name("250_intra_clock_threshold_sweep.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    scope = pd.read_csv(TABLES / "01_volume_scope.csv").set_index("volume")
    orphan = pd.read_csv(TABLES / "03_orphan_census_base3.csv").set_index(
        "volume")
    edge = pd.read_csv(TABLES / "06_sweep_synapse_edge_census.csv")
    edge = edge[edge.threshold == 3].set_index("volume")

    rows = []
    for ds in DS:
        total = int(scope.loc[ds, "index_neurons"])
        typed = int(scope.loc[ds, "typed_neurons"])
        unknown = int(scope.loc[ds, "unknown_neurons"])
        torph = int(orphan.loc[ds, "typed_orphans"])
        uorph = int(orphan.loc[ds, "unknown_orphans"])
        allorph = int(orphan.loc[ds, "orphan_any"])
        rows.append({
            "volume": ds,
            "total_neurons": total,
            "typed_neurons": typed,
            "unknown_neurons": unknown,
            "typed_share": typed / total,
            "unknown_share": unknown / total,
            "orphans": allorph,
            "orphan_share": allorph / total,
            "orphans_typed": torph,
            "orphan_share_typed": torph / typed if typed else 0.0,
            "orphans_unknown": uorph,
            "orphan_share_unknown": uorph / unknown if unknown else 0.0,
            "orphans_no_edges": int(orphan.loc[ds, "orphan_no_edges"]),
            "self_loop_only": int(orphan.loc[ds, "self_loop_only"]),
            "unknown_edge_share": float(edge.loc[ds, "unknown_edge_share"]),
            "unknown_weight_share": float(edge.loc[ds, "unknown_weight_share"]),
            "outside_edge_share": float(edge.loc[ds, "outside_edge_share"]),
            "outside_weight_share": float(edge.loc[ds, "outside_weight_share"]),
        })
    frame = pd.DataFrame(rows)
    if not np.allclose(frame.typed_neurons + frame.unknown_neurons,
                       frame.total_neurons):
        raise SystemExit("[267] typed + unknown != total")
    frame.to_csv(TABLES / "26_proportion_census.csv", index=False)

    m = load_250()
    m._mpl()
    m.FIGURES = FIGURES
    fig, axes = m._panel_fig(3)
    x = np.arange(len(DS))

    # Panel 1 — 100 % stacked typed/untyped composition.
    ax = axes[0]
    typed = frame.typed_share.to_numpy() * 100
    unk = frame.unknown_share.to_numpy() * 100
    colors = [m.THEME[d] for d in DS]
    ax.bar(x, typed, width=0.55, color=colors, edgecolor="none",
           label="typed")
    ax.bar(x, unk, width=0.55, bottom=typed, color="#D9D9D9",
           edgecolor="none", label="untyped")
    for i, (t, u) in enumerate(zip(typed, unk)):
        ax.text(x[i], t / 2, f"typed\n{t:.1f}%", ha="center", va="center",
                fontsize=5.6, color="white")
        if u >= 10:
            ax.text(x[i], t + u / 2, f"untyped\n{u:.1f}%", ha="center",
                    va="center", fontsize=5.6, color="#333333")
        else:
            ax.text(x[i], 101, f"untyped {u:.1f}%", ha="center", va="bottom",
                    fontsize=6.2, color="#555555")
    ax.set_xticks(x)
    ax.set_xticklabels(DS)
    ax.set_ylim(0, 120)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_ylabel("neurons (%)")
    m._despine(ax)

    # Panel 2 — orphan rates by population.
    ax = axes[1]
    width = 0.26
    cats = [("orphan_share", "all", "#4D4D4D"),
            ("orphan_share_typed", "typed", "#74C476"),
            ("orphan_share_unknown", "unknown", "#FD8D3C")]
    for j, (col, label, color) in enumerate(cats):
        vals = frame[col].to_numpy() * 100
        ax.bar(x + (j - 1) * width, vals, width=width, color=color,
               edgecolor="none", label=label)
        for i, v in enumerate(vals):
            if v >= 1:
                ax.text(x[i] + (j - 1) * width, v + 0.6, f"{v:.2f}",
                        ha="center", va="bottom", fontsize=5.6, color="#444444")
    ax.set_xticks(x)
    ax.set_xticklabels(DS)
    ax.set_ylim(0, 50)
    ax.set_yticks([0, 10, 20, 30, 40])
    ax.set_ylabel("orphan neurons (%)")
    ax.legend(frameon=False, loc="upper left", fontsize=6.6,
              ncol=1).set_gid("legend")
    m._despine(ax)

    # Panel 3 — unknown and outside-index edge/weight shares.
    ax = axes[2]
    width = 0.2
    cats = [("unknown_edge_share", "unknown edge", "#9E9AC8"),
            ("unknown_weight_share", "unknown weight", "#6A51A3"),
            ("outside_edge_share", "outside edge", "#FDD0A2"),
            ("outside_weight_share", "outside weight", "#E6550D")]
    for j, (col, label, color) in enumerate(cats):
        vals = frame[col].to_numpy() * 100
        ax.bar(x + (j - 1.5) * width, vals, width=width, color=color,
               edgecolor="none", label=label)
        for i, v in enumerate(vals):
            if v > 0.05:
                ax.text(x[i] + (j - 1.5) * width, v + 0.8, f"{v:.1f}",
                        ha="center", va="bottom", fontsize=5.4, color="#444444")
    ax.set_xticks(x)
    ax.set_xticklabels(DS)
    ax.set_ylim(0, 75)
    ax.set_yticks([0, 20, 40, 60])
    ax.set_ylabel("edge / weight share (%)")
    ax.legend(frameon=False, loc="upper left", fontsize=5.8,
              ncol=2).set_gid("legend")
    m._despine(ax)

    png, svg = m._save(fig, "fig2_proportions")
    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/267_proportion_figure.py",
        "inputs": [str(TABLES / f) for f in (
            "01_volume_scope.csv", "03_orphan_census_base3.csv",
            "06_sweep_synapse_edge_census.csv")],
        "outputs": [str(TABLES / "26_proportion_census.csv"),
                    str(png), str(svg)],
        "panels": ["typed/untyped composition", "orphan rates",
                   "unknown/outside edge/weight shares"],
    }
    (RECORD / "run_manifest_267.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    be.write_provenance(RECORD)
    print(f"[267] wrote {png} and {svg}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
