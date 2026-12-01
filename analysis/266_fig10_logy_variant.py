#!/usr/bin/env python
"""266 — log-y variant of the intra-clock fig10 user-selection figure.

Question
    Keep the original
    `data/clock-network-32types/threshold_sweep_1_50/figures/
    fig10_user_selection.svg` untouched, but produce a new version whose
    panels 1 and 3 (edges per type on the synapse and adj-ratio axes) use a
    log y-axis with ticks 0.1, 1, 10, 100 only. Panels 2 and 4 stay Jaccard
    0–1.

How
    Read the already-published 250 tables (01/03/04/06) and reuse the figure
    style helpers from `analysis/250_intra_clock_threshold_sweep.py`; no
    sweep is re-run.

Outputs
    data/clock-network-32types/threshold_sweep_1_50/figures/
        fig10_user_selection_logy.{png,svg}
    records/2026-11-16_intra-clock-fig10-logy-variant/
        record.md, run_manifest.json, provenance.json

Gates
    Four panels; per-type panels log y with exactly the four requested ticks;
    Jaccard panels 0–1; SVG panel/frame/tick-labels groups present.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402

be.use_drocat()

ROOT = be.PROJECT / "data" / "clock-network-32types" / "threshold_sweep_1_50"
TABLES = ROOT / "tables"
FIGURES = ROOT / "figures"
RECORD = be.PROJECT / "records" / "2026-11-16_intra-clock-fig10-logy-variant"
TICKS_Y = [0.1, 1, 10, 100]


def load_250():
    spec = importlib.util.spec_from_file_location(
        "m250", Path(__file__).with_name("250_intra_clock_threshold_sweep.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def per_type_log_panel(m, ax, surv, adj):
    xcol = "threshold_pct" if adj else "threshold"
    for ds in m.DS:
        m._line(ax, surv[xcol], surv[f"n_{ds}"] / len(m.cs.TYPE32),
                m.THEME[ds], ds, f"series-{ds}",
                marker=m.DS_MARKER[ds], alpha=0.4)
    ax.set_xlabel("adj. ratio threshold r (%)" if adj else
                  "synapse-count threshold t")
    ax.set_ylabel("edges per type (log)")
    ax.set_yscale("log")
    ax.set_ylim(0.1, 110)
    ax.set_yticks(TICKS_Y)
    ax.set_yticklabels(["0.1", "1", "10", "100"])
    ax.minorticks_off()
    ax.set_xlim((-0.2, 10.2) if adj else (0.5, 50.5))
    ax.set_xticks(m.ADJ_TICKS if adj else m.TICKS)
    ax.legend(frameon=False, loc="upper right").set_gid("legend")
    m._despine(ax)


def main() -> int:
    surv = pd.read_csv(TABLES / "01_edge_survival.csv")
    surv_a = pd.read_csv(TABLES / "04_adjratio_edge_survival.csv")
    sim = pd.read_csv(TABLES / "03_pairwise_similarity.csv")
    sim_a = pd.read_csv(TABLES / "06_adjratio_pairwise_similarity.csv")

    m = load_250()
    m._mpl()
    m._floor_mark = lambda ax: None  # no t=3 dotted reference line
    m.FIGURES = FIGURES
    fig, axes = m._panel_fig(4)
    per_type_log_panel(m, axes[0], surv, adj=False)
    m._similarity_panel(axes[1], sim, "jaccard", False, (0, 1))
    per_type_log_panel(m, axes[2], surv_a, adj=True)
    m._similarity_panel(axes[3], sim_a, "jaccard", True, (0, 1))
    png, svg = m._save(fig, "fig10_user_selection_logy")

    RECORD.mkdir(parents=True, exist_ok=True)
    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/266_fig10_logy_variant.py",
        "source_figure": "figures/fig10_user_selection.svg",
        "inputs": [str(TABLES / f) for f in (
            "01_edge_survival.csv", "03_pairwise_similarity.csv",
            "04_adjratio_edge_survival.csv",
            "06_adjratio_pairwise_similarity.csv")],
        "outputs": [str(png), str(svg)],
        "panels": ["E(t)/32 (log y)", "Jaccard(t)",
                   "E(r)/32 (log y)", "Jaccard(r)"],
        "y_ticks_per_type": TICKS_Y,
        "jaccard_ylim": [0, 1],
    }
    (RECORD / "run_manifest.json").write_text(
        json.dumps(payload, indent=2) + "\n")
    (RECORD / "record.md").write_text(
        "# Intra-clock fig10 — log-y variant\n\n"
        "**Date.** 2026-11-16\n\n"
        "New companion to `fig10_user_selection`: panels 1 and 3 use a log "
        "y-axis with ticks 0.1, 1, 10, 100 only; panels 2 and 4 keep Jaccard "
        "0–1. Drawn from the already-published 250 tables; the original figure "
        "is unchanged.\n\n"
        "Script: `analysis/266_fig10_logy_variant.py`.\n\n"
        "Outputs: `data/clock-network-32types/threshold_sweep_1_50/figures/"
        "fig10_user_selection_logy.{png,svg}`.\n")
    be.write_provenance(RECORD)
    print(f"[266] wrote {png} and {svg}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
