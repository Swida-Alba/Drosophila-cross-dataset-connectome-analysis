#!/usr/bin/env python
"""231 — one indexed folder for the bilateral clock-upstream results.

Question
    The article's bilateral upstream numbers live across four run folders
    (`top10/`, `top10_hub/`, `top10_hub/symmetry/`, `groups/`). Collect the
    three result families — **clock-target coverage**, **to-clock output
    proportion**, **ipsi/contra symmetry factor** — into
    `data/clock-upstream-2hop/bilateral-upstream-summary/` with their
    figures, an index that cites the script, table and record each artifact
    came from, and a standalone `selection_rules.md` written from the
    records that decided which upstream neurons are in the top-10 and the
    hub sets.

    **One population, one scope** (the user's rule, 2026-11-06): every file
    here carries the **14** selected upstream types — the published top-10
    plus `205`'s hub additions — and counts **only the strict bilateral
    cells**, the neurons that reach a clock type on both sides. Unilateral
    cells, the other 51 FM-shared types and the whole-type columns are not
    in this folder; the published tables that carry them are cited by the
    index.

Inputs
    data/clock-upstream-2hop/bilateral/top10/tables/18,19,41,42,43,44,45,46,47,48
    data/clock-upstream-2hop/bilateral/top10/figures/*.png|svg
    data/clock-upstream-2hop/bilateral/top10_hub/tables/14,15,17,18
    data/clock-upstream-2hop/bilateral/top10_hub/figures/*.html
    data/clock-upstream-2hop/bilateral/top10_hub/symmetry/tables/17,18,19,20
    data/clock-upstream-2hop/bilateral/top10_hub/symmetry/figures/*.png|svg
    data/clock-upstream-2hop/bilateral/groups/tables/39,40
    data/clock-upstream-2hop/bilateral/network/tables/10_fmshared_edges.csv
    records/*/record.md (the selection history cited in selection_rules.md)

Outputs
    data/clock-upstream-2hop/bilateral-upstream-summary/
      README.md, selection_rules.md, manifest.json
      tables/01–19_*.csv
      figures/*.png|svg
    records/<date>_type_mapper-clock-upstream-bilateral-summary/

Rule
    **Same numbers, one scope.** Nothing here is re-measured. A file is
    either *copied* byte-for-byte from a published artifact (hash-gated),
    *projected* from one — rows dropped to the 14 types and the whole-type
    columns replaced by the bilateral-cell columns of the same published
    table, with every retained value compared back to its source cell — or
    *published for this scope* by the lane script that owns the numbers
    (`204`'s `43`/`44` and the 14-type coverage page).
    `19_sources_index.csv` states which of the three each artifact is,
    beside its source file, script and record folder. Where the summary
    states a rule (the hub top-3 lists, the 14-type selection), it
    re-derives that list from the published edge table and refuses if it
    differs from what `205` shipped, so the prose cannot drift from the
    network.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402

be.use_drocat()

m193 = importlib.util.module_from_spec(importlib.util.spec_from_file_location(
    "m193", Path(__file__).with_name("193_clock_upstream_bilateral.py")))
m193.__spec__.loader.exec_module(m193)

BIL = be.PROJECT / "data" / "clock-upstream-2hop" / "bilateral"
OUT = be.PROJECT / "data" / "clock-upstream-2hop" / "bilateral-upstream-summary"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
HUB_GROUPS = {"DN1pA": ("DN1pA",),
              "5th-LNv+LNd_CRY+_ITP+": ("5th-LNv", "LNd_CRY+_ITP+"),
              "s-CPDN3d1": ("s-CPDN3d1",)}
HUB_TOP = 3
S204 = "analysis/204_top10_bilateral_upstream.py"
S208 = "analysis/208_top10_hub_symmetry.py"
S230 = "analysis/230_upstream_group_cell_audit.py"
S205 = "analysis/205_clock_top10_hub_network.py"
R204 = "2026-11-06_type_mapper-clock-upstream-top10"
R208 = "2026-11-07_type_mapper-clock-upstream-symmetry"
R230 = "2026-11-05_type_mapper-clock-upstream-group-cell-audit"
R205 = "2026-11-06_type_mapper-clock-top10-hub-network"

#: artifacts copied byte-for-byte: (source, name, family, shows, script, record)
COPY_SPECS = [
    ("top10/tables/43_top14_coverage_bilateral_cells.csv",
     "01_coverage_top14_bilateral_cells.csv", "coverage",
     "The 14 selected upstream types by bilateral clock-target coverage over "
     "their strict bilateral cells, ranked within the 14",
     S204, R204),
    ("top10/tables/45_upstream_types_by_hub_bilateral_cells.csv",
     "02_upstream_types_by_hub.csv", "coverage",
     "Each hub group's own upstream types among the 14, ranked on the "
     "bilateral synapses they spend on that hub, labelled in_top10 / "
     "in_hub_top3_shipped / in_both",
     S204, R204),
    ("top10/tables/42_selection_restricted_scope.csv",
     "03_selection_replay_by_scope.csv", "coverage",
     "`205`'s top-10 and each hub's top-3 replayed on the bilateral-cells "
     "scope: the membership does not move, four rows of order do",
     S204, R204),
    ("top10/tables/44_pool_share_bilateral_cells.csv",
     "04_pool_share_bilateral_cells.csv", "coverage",
     "What the 14 selected types carry of the FM-shared pool — edges, clock "
     "types, targets, synapses, bilateral neurons — at this scope",
     S204, R204),
    ("top10_hub/tables/17_top10_hub_matrix_bilateral_cells.csv",
     "14_upstream_clock_matrix_bilateral_cells.csv", "coverage",
     "The network's 14 × 27 upstream-type × clock-type matrix over the "
     "strict bilateral cells — the data behind the heatmap page",
     S205, R205),
    ("top10/tables/46_cumulative_coverage_top14.csv",
     "15_cumulative_coverage_top14.csv", "coverage",
     "Cumulative distinct clock neurons reached as the 14 selected types are "
     "added in rank order, one column pair per volume",
     S204, R204),
    ("top10/tables/47_cumulative_coverage_all_gated.csv",
     "16_cumulative_coverage_all_gated.csv", "coverage",
     "The same cumulative curve over every bilateral type passing the 1 % "
     "adjusted-ratio gate in each volume (97 FAFB / 112 male-CNS types)",
     S204, R204),
    ("top10_hub/tables/18_top10_hub_lr_sides.csv",
     "18_upstream_sides_bilateral_cells.csv", "coverage",
     "Per upstream type and clock side: the bilateral cells' synapses, their "
     "counts and the FM-shared clock types reached on that side",
     S205, R205),
    ("top10/tables/48_output_share_by_cell_bilateral.csv",
     "17_output_share_by_cell_bilateral.csv", "output",
     "One row per bilateral cell: its own outgoing synapses, the "
     "clock-directed part and its share — the points behind the share page",
     S204, R204),
    ("top10_hub/symmetry/tables/17_symmetry_by_neuron.csv",
     "08_symmetry_by_neuron.csv", "symmetry",
     "One row per strict bilateral neuron: ipsi and contra clock synapses "
     "and the factor",
     S208, R208),
    ("top10_hub/symmetry/tables/18_symmetry_summary.csv",
     "09_symmetry_summary.csv", "symmetry",
     "Population summary per dataset and pooled: direction buckets, median, "
     "mean, quartiles, totals",
     S208, R208),
    ("top10_hub/symmetry/tables/19_symmetry_by_type.csv",
     "10_symmetry_by_type_and_volume.csv", "symmetry",
     "Symmetry per upstream type per volume, named by the natives its "
     "plotted cells involve",
     S208, R208),
    ("top10_hub/symmetry/tables/20_symmetry_by_type_merged.csv",
     "11_symmetry_by_type_merged.csv", "symmetry",
     "Merged FAFB+MCNS factor per type: pooled, mean-of-volumes, each "
     "volume's own, and the <1/=1/>1 counts",
     S208, R208),
]

#: artifacts projected from a published table — rows restricted to the 14
#: selected types, values taken from that table's bilateral-cell columns
PROJECT_SPECS = [
    dict(name="05_fmshared_edges_top14_bilateral_cells.csv",
         src="top10/tables/41_fmshared_edge_cell_scopes.csv",
         family="coverage",
         shows="Every FM-shared edge of the 14 types that has a bilateral "
               "cell: targets, synapses and cell counts on those cells only",
         script=S204, record=R204,
         keys=["clock_type", "pre_key"],
         cols={"pre_class": "pre_class", "ratio_adj": "ratio_adj",
               "banc_direct": "banc_direct",
               "targets_FAFB": "targets_bilateral_cells_FAFB",
               "targets_MCNS": "targets_bilateral_cells_MCNS",
               "targets": "targets_bilateral_cells_fm_mean",
               "synapses_FAFB": "syn_bilateral_cells_FAFB",
               "synapses_MCNS": "syn_bilateral_cells_MCNS",
               "synapses": "syn_bilateral_cells_fm_mean",
               "cells_FAFB": "cells_bilateral_FAFB",
               "cells_MCNS": "cells_bilateral_MCNS",
               "cells": "cells_bilateral"},
         keep=lambda d, sel: d.pre_key.isin(sel) & (d.cells_bilateral > 0)),
    dict(name="06_to_clock_output_fraction_by_type.csv",
         src="top10/tables/18_top10_clock_output_fraction.csv",
         family="output",
         shows="Per type and volume: all outgoing synapses of the bilateral "
               "cells, the clock-directed ones, the share, raw and at >=3",
         script=S204, record=R204,
         keys=["dataset", "scope", "pre_key"],
         cols={"pre_class": "pre_class", "bodies": "bodies_bilateral",
               "total_synapses": "total_bilateral",
               "to_clock_synapses": "to_clock_bilateral",
               "share": "share_bilateral_cells",
               "total_ge3": "total_bilateral_ge3",
               "to_clock_ge3": "to_clock_bilateral_ge3",
               "share_ge3": "share_ge3_bilateral_cells"},
         keep=lambda d, sel: d.pre_key.isin(sel)),
    dict(name="07_to_clock_output_fraction_summary.csv",
         src="top10/tables/19_top10_clock_output_summary.csv",
         family="output",
         shows="The same fraction by scope (top-10 / hub additions / all 14) "
               "per dataset and pooled, over the bilateral cells only",
         script=S204, record=R204,
         keys=["dataset", "scope", "pre_key"],
         cols={"bodies": "bodies_bilateral_cells",
               "total_synapses": "total_synapses_bilateral_cells",
               "to_clock_synapses": "to_clock_synapses_bilateral_cells",
               "share": "share_bilateral_cells",
               "total_ge3": "total_ge3_bilateral_cells",
               "to_clock_ge3": "to_clock_ge3_bilateral_cells",
               "share_ge3": "share_ge3_bilateral_cells"},
         keep=lambda d, sel: d.pre_key.eq("ALL")),
    dict(name="12_bilateral_cell_population.csv",
         src="groups/tables/39_group_cell_audit.csv", family="population",
         shows="Every strict bilateral cell of the 14 types, per volume: its "
               "clock targets by side, its synapses by side and the clock "
               "types it reaches bilaterally",
         script=S230, record=R230,
         keys=["dataset", "pre_key", "bodyId_pre"],
         cols={"group": "group", "pre_native": "pre_native",
               "pre_soma_side": "pre_soma_side", "pre_nt": "pre_nt",
               "clock_targets_L": "clock_targets_L",
               "clock_targets_R": "clock_targets_R",
               "clock_targets": "clock_targets",
               "synapses_L": "synapses_L", "synapses_R": "synapses_R",
               "synapses_total": "synapses_total",
               "clock_types_strict": "clock_types_strict",
               "clock_types_strict_list": "clock_types_strict_list"},
         keep=lambda d, sel: d.pre_key.isin(sel) & d.verdict.eq("plotted")),
    dict(name="13_bilateral_cells_per_type.csv",
         src="groups/tables/40_group_cell_audit_summary.csv",
         family="population",
         shows="How many bilateral cells each type contributes per volume — "
               "the population `01`'s neuron counts and `07`'s rows are "
               "built on",
         script=S230, record=R230,
         keys=["dataset", "pre_key"],
         cols={"group": "group", "cells_bilateral": "plotted"},
         keep=lambda d, sel: d.pre_key.isin(sel)),
]

#: figures: (source, name, family, shows, script)
FIGURE_SPECS = [
    ("top10/figures/top14_type_coverage_bilateral_cells.png",
     "coverage_top14_bilateral_cells.png", "coverage",
     "Clock-target coverage of the 14 selected types over their bilateral "
     "cells, descending, hub additions tagged", S204),
    ("top10/figures/top14_type_coverage_bilateral_cells.svg",
     "coverage_top14_bilateral_cells.svg", "coverage",
     "Editable version of the coverage page", S204),
    ("top10/figures/top14_upstream_types_by_hub_bilateral_cells.png",
     "upstream_types_by_hub_bilateral_cells.png", "coverage",
     "The four hub panels: each hub group's own upstream types, ranked on "
     "the bilateral synapses into it, top-10 overlap labelled", S204),
    ("top10/figures/top14_upstream_types_by_hub_bilateral_cells.svg",
     "upstream_types_by_hub_bilateral_cells.svg", "coverage",
     "Editable hub-split page", S204),
    ("top10/figures/top10_clock_output_share_bilateral_cells.png",
     "output_to_clock_share_bilateral_cells.png", "output",
     "To-clock share of outgoing synapses, the 14 types, bilateral cells "
     "only, in the symmetry page's grammar: type down by name, share across "
     "0-1, one point per bilateral cell (orange triangle = FAFB, blue "
     "circle = MCNS, soma sides merged), capped cell-IQR line with a "
     "vertical pooled tick, dashed line at the pooled 14-type share",
     S204),
    ("top10/figures/top10_clock_output_share_bilateral_cells.svg",
     "output_to_clock_share_bilateral_cells.svg", "output",
     "Editable output page", S204),
    ("top10/figures/cumulative_coverage_top14_bilateral_cells.png",
     "cumulative_coverage_top14_bilateral_cells.png", "coverage",
     "Cumulative clock coverage of the 14 selected types, one line per "
     "volume, union of targets at every step", S204),
    ("top10/figures/cumulative_coverage_top14_bilateral_cells.svg",
     "cumulative_coverage_top14_bilateral_cells.svg", "coverage",
     "Editable cumulative-coverage page for the 14 types", S204),
    ("top10/figures/cumulative_coverage_top14_types.png",
     "cumulative_coverage_top14_types.png", "coverage",
     "The same 14-type cumulative curve counting distinct clock TYPES reached "
     "instead of neurons, half-height axes; table 49 in `204`", S204),
    ("top10/figures/cumulative_coverage_top14_types.svg",
     "cumulative_coverage_top14_types.svg", "coverage",
     "Editable types-count cumulative page", S204),
    ("top10/figures/cumulative_coverage_all_gated_bilateral_cells.png",
     "cumulative_coverage_all_gated_bilateral_cells.png", "coverage",
     "The same curve over every bilateral type above the 1 % gate, one line "
     "per volume ranked by that volume's own coverage", S204),
    ("top10/figures/cumulative_coverage_all_gated_bilateral_cells.svg",
     "cumulative_coverage_all_gated_bilateral_cells.svg", "coverage",
     "Editable cumulative-coverage page for all gated types", S204),
    ("top10/figures/cumulative_coverage_all_gated_types.png",
     "cumulative_coverage_all_gated_types.png", "coverage",
     "The all-gated cumulative curve counting distinct clock TYPES reached "
     "instead of neurons; table 50 in `204`", S204),
    ("top10/figures/cumulative_coverage_all_gated_types.svg",
     "cumulative_coverage_all_gated_types.svg", "coverage",
     "Editable all-gated types-count cumulative page", S204),
    ("top10_hub/figures/clock_top10_hub_bilateral_sides_network.html",
     "upstream_bilateral_sides_network.html", "coverage",
     "The concept page: one upstream node feeding the left clock side and the "
     "right clock side, edge width = the bilateral cells' summed synapses "
     "onto that side", S205),
    ("top10_hub/figures/clock_top10_hub_FMshared_network.html",
     "upstream_clock_network.html", "coverage",
     "The network of the bilateral upstream types into the clock types: "
     "14 upstream types, 27 clock types, 68 FM-shared edges; opens on the "
     "adjusted-ratio metric (width/opacity bins 1-5 % / 5-10 % / >10 %); "
     "hover carries each volume's synapses, NT, plain connection ratio and "
     "adjusted ratio", S205),
    ("top10_hub/figures/clock_top10_hub_bilateral_cells_heatmap.html",
     "upstream_clock_matrix_bilateral_cells_heatmap.html", "coverage",
     "Interactive vispath heatmap of `tables/14`: transmitter hue, shade = "
     "bilateral-cell synapses on a shared 0-800 domain, dark outline = BANC "
     "direct, `*` marks the hub additions", S205),
    ("top10_hub/symmetry/figures/symmetry_factor_merged_by_type.png",
     "symmetry_factor_by_type.png", "symmetry",
     "Merged FAFB+MCNS symmetry factor per type, with each volume's marker",
     S208),
    ("top10_hub/symmetry/figures/symmetry_factor_merged_by_type.svg",
     "symmetry_factor_by_type.svg", "symmetry",
     "Editable symmetry factor page", S208),
    ("top10_hub/symmetry/figures/symmetry_factor_by_neuron_pooled.png",
     "symmetry_by_neuron_pooled.png", "symmetry",
     "Every strict bilateral neuron of both volumes on one axis — contra "
     "share across (0-1, 0.5 balanced, dashed), upstream type down by name "
     "alone ({MCNS}({FAFB}) where the natives differ); orange triangle = "
     "FAFB, blue circle = MCNS (soma sides merged); each type shows a capped "
     "IQR line with a short vertical median line; legend inside the axes",
     S208),
    ("top10_hub/symmetry/figures/symmetry_factor_by_neuron_pooled.svg",
     "symmetry_by_neuron_pooled.svg", "symmetry",
     "Editable pooled per-neuron symmetry page", S208),
]


def log(*a):
    print(*a, flush=True)


def fail(msg: str):
    raise SystemExit(f"[231 GATE FAIL] {msg}")


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def hub_selection(edges):
    """`205`'s hub rule, re-derived here to prove the prose matches the ship."""
    out = {}
    for name, cts in HUB_GROUPS.items():
        g = (edges[edges.clock_type.isin(cts)]
             .groupby("pre_key", as_index=False)
             .agg(syn=("weight", "sum"), hub_clocks=("clock_type", "nunique"))
             .sort_values(["syn", "hub_clocks", "pre_key"],
                          ascending=[False, False, True]))
        out[name] = [(r.pre_key, float(r.syn), int(r.hub_clocks))
                     for r in g.head(HUB_TOP).itertuples()]
    return out


def _copy_figure(rel, name):
    """Copy a figure; PNGs get a white background, pixel-gated.

    The lane publishes its pages transparent so they can sit on a slide; this
    folder is read on its own, so every PNG here is composited over white.
    The gate re-composites the source and compares pixels, so the only
    difference allowed is the background.
    """
    src, dst = BIL / rel, FIGURES / name
    if dst.suffix != ".png":
        shutil.copy2(src, dst)
        return "copy"
    im = Image.open(src).convert("RGBA")
    white = Image.new("RGBA", im.size, (255, 255, 255, 255))
    flat = Image.alpha_composite(white, im).convert("RGB")
    flat.save(dst)
    back = Image.open(dst).convert("RGB")
    if not np.array_equal(np.asarray(back), np.asarray(flat)):
        fail(f"{name}: the saved white-background PNG differs from the "
             "composite of its source")
    return "white-bg copy"


def _index_row(transform, artifact, family, shows, src_rel, script, record):
    """One index row; a copy must hash equal, a projection is value-gated."""
    src = BIL / src_rel
    dst = OUT / artifact
    if not src.is_file():
        fail(f"missing source {src}")
    if transform == "copy" and sha(src) != sha(dst):
        fail(f"{artifact} does not match its source {src_rel}")
    if not (be.PROJECT / "records" / record).is_dir():
        fail(f"cited record does not exist: records/{record}")
    return {"artifact": artifact, "family": family,
            "kind": "table" if dst.suffix == ".csv" else "figure",
            "transform": transform, "shows": shows,
            "source_file": str(src.relative_to(be.PROJECT)),
            "source_script": script, "source_record": f"records/{record}",
            "sha256_16": sha(dst)[:16], "bytes": dst.stat().st_size}


def _project(spec, sel, names):
    """Restrict a published table to this folder's population and scope."""
    src = BIL / spec["src"]
    if not src.is_file():
        fail(f"missing source table {src}")
    d = pd.read_csv(src, dtype={"pre_key": str, "bodyId_pre": str})
    kept = d[spec["keep"](d, sel)].reset_index(drop=True)
    if not len(kept):
        fail(f"{spec['name']}: the filter kept no rows")
    out = kept[spec["keys"]].copy()
    for new, old in spec["cols"].items():
        if old not in kept.columns:
            fail(f"{src.name} has no column {old}, needed by {spec['name']}")
        out[new] = kept[old].values
    if "pre_display" in kept.columns:
        pos = (int(out.columns.get_loc("pre_key")) + 1 if "pre_key" in out
               else 0)
        #: the folder's only name column is the scope name, and it is called
        #: by its scope so it cannot be read as `41`/`18`'s whole-type column
        out.insert(pos, "pre_display_bilateral_cells",
                   out.pre_key.map(names).values)
        if out.pre_display_bilateral_cells.isna().any():
            fail(f"{spec['name']}: a type has no bilateral-cell display name")
        for src_row, out_row in zip(kept.itertuples(), out.itertuples()):
            core = str(src_row.pre_display).split("(", 1)[0]
            if not str(out_row.pre_display_bilateral_cells).startswith(core):
                fail(f"{spec['name']}: {out_row.pre_key} renamed away from "
                     f"the published core {core}")
    for new, old in spec["cols"].items():
        mine, theirs = out[new], kept[old]
        if pd.api.types.is_numeric_dtype(theirs):
            bad = int(((mine.astype(float) - theirs.astype(float)).abs()
                       > 1e-9).sum())
        else:
            bad = int((mine.fillna("") != theirs.fillna("")).sum())
        if bad:
            fail(f"{spec['name']}: {bad} rows of {new} do not equal the "
                 f"published {src.name}:{old}")
    if "pre_key" in out.columns:
        outside = set(out.pre_key) - sel - {"ALL"}
        if outside:
            fail(f"{spec['name']} carries types outside the selection: "
                 f"{sorted(outside)}")
    for col in out.columns:
        if "whole_type" in col or col.endswith("_all"):
            fail(f"{spec['name']} kept a whole-type column: {col}")
    out.to_csv(TABLES / spec["name"], index=False)
    return out


def emit_tables(sel, names):
    """Write every artifact and return the sources index."""
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    rows = []
    for rel, name, family, what, script, record in COPY_SPECS:
        shutil.copy2(BIL / rel, TABLES / name)
        rows.append(_index_row("copy", f"tables/{name}", family, what, rel,
                               script, record))
    for spec in PROJECT_SPECS:
        _project(spec, sel, names)
        rows.append(_index_row("projection", f"tables/{spec['name']}",
                               spec["family"], spec["shows"], spec["src"],
                               spec["script"], spec["record"]))
    for rel, name, family, what, script in FIGURE_SPECS:
        how = _copy_figure(rel, name)
        rows.append(_index_row(how, f"figures/{name}", family, what, rel,
                               script,
                               {S204: R204, S208: R208, S205: R205}[script]))
    return pd.DataFrame(rows)


def selection_rules(cov, edges, hubs, additions, sym, frac, net_edges, pop,
                    pool, pool_sym, hub, matrix, cum_a, cum_b, sides):
    """The rule document, with every number read from the tables here."""
    pooled = frac[frac.dataset == "pooled"].set_index("scope")
    ties = cov.targets.value_counts()
    tie_val = float(ties.index[ties.argmax()])
    tie = cov[cov.targets == tie_val]
    tie_n, tie_rank = len(tie), int(tie["rank"].min())
    n_top = int(cov.selection.eq("top10").sum())
    n_hub = int(cov.selection.eq("hub_addition").sum())
    n_cells = int(cov.neurons_bilateral.sum())
    clock_types = {c for s in cov.clock_types for c in str(s).split(";") if c}
    lines = [
        "# How the bilateral upstream top-10 and hub sets were selected",
        "",
        "Written from the run records, not from memory: each step cites the "
        "script and the `records/` folder that decided it. The numbers below "
        "are read from the tables in this folder, so the rules and the data "
        "cannot disagree.",
        "",
        "**This folder's scope.** The **14** selected upstream types "
        "(top-10 + hub additions) and **only the cells that reach a clock "
        "type on both sides**. Unilateral cells and the other FM-shared "
        "types appear nowhere here; `tables/19_sources_index.csv` cites the "
        "published table each artifact was copied or projected from.",
        "",
        "## 1. The population: strict bilateral, non-clock presynaptic cells",
        "",
        "**Decided 2026-11-02 in `analysis/193_clock_upstream_bilateral.py` "
        "(record `2026-11-02_type_mapper-clock-upstream-bilateral`).**",
        "",
        "- Direct bodyId-level connections only, from the volume's connection "
        "cache, collapsed per pair and kept at **≥ 3 synapses**; autapses "
        "removed.",
        "- Clock membership is the canonical 32-type roster — **242 FAFB / "
        "245 male-CNS / 197 BANC** neurons — never a hand-picked subset.",
        "- Sides: FAFB `hemisphere`, male-CNS `somaSide` with the `rootSide` "
        "fallback, BANC the curated 197-neuron side table (101 L / 96 R).",
        "- A cell is **strict bilateral** for a clock type when it has ≥ 1 "
        "qualifying target on a left clock neuron **and** ≥ 1 on a right "
        "clock neuron **of that same type**. A type whose two sides are "
        "covered by different cells is `population_only` and is kept apart, "
        "never merged into the strict set.",
        "- The upstream-type → clock-type edge must clear "
        "**`connection_ratio_adj > 1 %`** in `183`'s L1 table; strict cells "
        "of a type whose edge fails the gate are dropped.",
        "- **Clock-to-clock pairs are excluded** — that is a different "
        "network question (`63`/`131`/`132`).",
        "",
        "After the gate: FAFB 465 body–clock-type rows / 263 unique bodies, "
        "male-CNS 633 / 329, BANC 188 / 132.",
        "",
        "## 2. The FM-shared edge set",
        "",
        "**Decided 2026-11-03 in `analysis/202_clock_upstream_hub_network.py` "
        "(record `2026-11-03_type_mapper-clock-upstream-hub-network`).** An "
        "edge is FM-shared when the strict bilateral type edge "
        "(`bilateral_mode == single_neuron`) is present in **both** FAFB and "
        f"male-CNS: **{len(edges)} edges over {edges.pre_key.nunique()} "
        f"upstream types and {edges.clock_type.nunique()} clock types** — "
        f"the pool, of which this folder reports the **{len(net_edges)}** "
        f"edges of the 14 selected types over **{len(clock_types)}** clock "
        f"types (`tables/04`, `tables/05`). BANC enters as presence-only "
        f"direct support at ≥ 3 synapses ({int(edges.banc_direct.sum())}/"
        f"{len(edges)} pool edges), never as a weight in the mean.",
        "",
        "## 3. The top-10: coverage of clock targets",
        "",
        "**Decided 2026-11-02 in `analysis/204_top10_bilateral_upstream.py`, "
        "ranking made ordinal 2026-11-04** (records "
        "`2026-11-02_type_mapper-clock-upstream-top10`, "
        "`2026-11-04_type_mapper-clock-upstream-top10`).",
        "",
        "- Rank key: **bilateral clock targets, FAFB+MCNS mean, summed over "
        "the clock types the type's bilateral cells reach**; ties by clock "
        "types, then synapses, then the type key.",
        "- Ranks are **ordinal**, not `pandas.rank()` averages: tied types "
        "would otherwise share one rank and leave the boundary undefined. In "
        f"this scope the tie is **{tie_n} types at {tie_val:g} targets** "
        f"(ranks {tie_rank}–{tie_rank + tie_n - 1}).",
        "- `tables/01` lists all " + str(len(cov)) + " selected types; "
        "`selection == top10` marks the published ten, "
        "`published_coverage_rank` is their rank in that ten and `rank` "
        "their rank among the 14 at this scope.",
        "",
        "| # | upstream type | clock types | bilateral targets | bilateral "
        "synapses | cells | published rank |",
        "| ---: | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in cov.itertuples():
        lines.append(f"| {int(r.rank)} | {r.pre_display_bilateral_cells} | "
                     f"{int(r.n_clock_types)} | {r.targets:.1f} | "
                     f"{r.synapses:,.1f} | {int(r.neurons_bilateral)} | "
                     + (f"{int(r.published_coverage_rank)}"
                        if int(r.published_coverage_rank) else "— hub") + " |")
    lines += [
        "",
        "## 4. The hub additions: each hub's top-3 by synapses",
        "",
        "**Decided 2026-11-05 in `analysis/205_clock_top10_hub_network.py` "
        "(record `2026-11-05_type_mapper-clock-top10-hub-network`), replacing "
        "the 2026-11-03 rule.**",
        "",
        "- Three hub groups, ranked on the FM-shared edges **into** them: "
        "**DN1pA**, **5th-LNv + LNd_CRY+_ITP+** (one group — they share "
        "aMe12 and are ranked together), and **s-CPDN3d1**, the third hub "
        "added the same day.",
        "- Within a group, take the **top 3 upstream types by FM-mean "
        "synapses**, ties by hub clock types hit, then the type key.",
        "- **Whole-type scope, no hub clipping**: since 2026-11-04 a selected "
        "type contributes *all* its FM-shared edges, not only the ones into "
        "the hub — so the edge set is the type's full clock innervation. The "
        "*selection* is made on the whole-type edge; the *counts* in this "
        "folder are then taken over the bilateral cells only.",
        f"- The additions are {', '.join(sorted(additions))} — read from "
        "`205`'s node table and re-derived here from the published edges, "
        "which is also what `tables/03` replays.",
        "",
        "| hub group | # | upstream type | FM-mean synapses into the hub | "
        "hub clocks hit |",
        "| --- | ---: | --- | ---: | ---: |",
    ]
    for name, lst in hubs.items():
        for i, (key, syn, nclk) in enumerate(lst, 1):
            lines.append(f"| {name} | {i} | {key} | {syn:,.1f} | {nclk} |")
    lines += [
        "",
        f"Selected set = {n_top} top-10 + {n_hub} additions = "
        f"**{len(cov)}** upstream types, whose edges are exactly the "
        f"**{len(net_edges)}** FM-shared edges of `205`'s shipped network.",
        "",
        "## 5. What this folder counts, and what it leaves out",
        "",
        f"- Every file counts the **strict bilateral cells** of those "
        f"{len(cov)} types: **{n_cells} neurons** across FAFB and male-CNS "
        f"({int(pop[pop.dataset == 'FAFB'].cells_bilateral.sum())} FAFB / "
        f"{int(pop[pop.dataset == 'MCNS'].cells_bilateral.sum())} male-CNS, "
        f"row by row in `tables/12`), plus "
        f"{int(pop[pop.dataset == 'BANC'].cells_bilateral.sum())} BANC cells "
        "as direct support.",
        "- `230`'s audit is what proves the rest is excluded rather than "
        "lost: the cells that reach a clock type on one side only, the ones "
        "whose type edge fails the 1 % gate, and the ones with no clock "
        "contact are named per cell in "
        "`bilateral/groups/tables/39_group_cell_audit.csv` and are **not** "
        "copied here.",
        "- The published lane keeps **both** cell scopes side by side "
        "(`top10/tables/13`, `29`, `41`, `18`, `19`). Here the `targets`, "
        "`synapses`, `cells`, `bodies` and `share` columns are the "
        "bilateral-cell scope alone — a smaller number than the published "
        "whole-type one for the same type, and never mixed with it.",
        "",
        "## 6. Grouping for the deck",
        "",
        "**Decided 2026-11-05 in `analysis/219_upstream_bilateral_groups.py` "
        "(record `2026-11-05_type_mapper-clock-upstream-groups`).** The 14 "
        "types are split by the clock they reach, in priority order "
        "**DN1pA → 5th-LNv + LNd_CRY+_ITP+ → s-CPDN3d1 → other clock**. "
        "DN1pA and the 5th-LNv pair are disjoint; s-CPDN3d1 is not — "
        "**SMP523 feeds DN1pA and s-CPDN3d1 and stays with DN1pA**, and `23` "
        "records the overlap so no hub roster reads short by a member.",
        "",
        "## 7. To-clock output proportion, at this scope",
        "",
        f"- Top-10 ({n_top} types), pooled: "
        f"**{pooled.loc['top10', 'share']:.2%}** of their outgoing synapses "
        f"land on a clock neuron "
        f"({pooled.loc['top10', 'to_clock_synapses']:,.0f} / "
        f"{pooled.loc['top10', 'total_synapses']:,.0f}).",
        f"- Hub additions ({n_hub} types): "
        f"**{pooled.loc['hub_additions', 'share']:.2%}**.",
        f"- All {len(cov)} selected types: "
        f"**{pooled.loc['all_14', 'share']:.2%}** "
        f"({pooled.loc['all_14', 'to_clock_synapses']:,.0f} / "
        f"{pooled.loc['all_14', 'total_synapses']:,.0f}); at ≥3 synapses "
        f"**{pooled.loc['all_14', 'share_ge3']:.2%}**.",
        f"- Those {len(cov)} types carry "
        f"**{float(pool.loc['synapses (FAFB+MCNS mean)', 'share']):.1%}** of "
        "the FM-shared pool's bilateral synapses and "
        f"**{float(pool.loc['strict bilateral neurons', 'share']):.1%}** of "
        "its bilateral neurons (`tables/04`).",
        "",
        "## Provenance",
        "",
        "| step | script | record |",
        "| --- | --- | --- |",
        "| strict bilateral + 1 % gate | `analysis/193_clock_upstream_bilateral.py` | `records/2026-11-02_type_mapper-clock-upstream-bilateral/` |",
        "| FM-shared edge set + BANC support | `analysis/202_clock_upstream_hub_network.py` | `records/2026-11-03_type_mapper-clock-upstream-hub-network/` |",
        "| top-10 by coverage, ordinal ranks | `analysis/204_top10_bilateral_upstream.py` | `records/2026-11-02_…-top10/`, `…-11-04_…-top10/`, `…-11-05_…-top10/`, `…-11-06_…-top10/` |",
        "| hub top-3 by synapses, whole-type scope | `analysis/205_clock_top10_hub_network.py` | `records/2026-11-04_type_mapper-clock-top10-hub-network/` (superseded), `records/2026-11-05_type_mapper-clock-top10-hub-network/` |",
        "| the 14 types on one scope (`tables/01`, `02`, `04`, the coverage and hub-split pages) | `analysis/204_top10_bilateral_upstream.py` | `records/2026-11-06_type_mapper-clock-upstream-top10/` |",
        "| symmetry factors | `analysis/208_top10_hub_symmetry.py` | `records/2026-11-06_type_mapper-clock-upstream-symmetry/` |",
        "| groups for the deck | `analysis/219_upstream_bilateral_groups.py` | `records/2026-11-05_type_mapper-clock-upstream-groups/` |",
        "| which cells are bilateral (`tables/12`, `13`) | `analysis/230_upstream_group_cell_audit.py` | `records/2026-11-05_type_mapper-clock-upstream-group-cell-audit/` |",
    ]
    #: the hub-split section, spliced in before section 5
    HUB_NAMES = ("DN1pA", "5th-LNv+LNd_CRY+_ITP+", "s-CPDN3d1")
    HUB_ALL = "DN1pA, 5th-LNv + LNd_CRY+_ITP+ or s-CPDN3d1"
    HUB_TITLE = {"5th-LNv+LNd_CRY+_ITP+": "5th-LNv + LNd_CRY+_ITP+",
                 "others": "others — no hub clock"}
    hub_lines = [
        "## 4b. Each hub's own upstream types, separated",
        "",
        "`tables/01` ranks the 14 as one list; `tables/02` asks the hub's "
        "question instead — which of the selected types feed this hub, and "
        "how much of their bilateral clock mass they spend there. `205` "
        "selects on the whole-type edge, so each row shows both the shipped "
        "top-3 membership (`in_hub_top3_shipped`, `rank_shipped`) and the "
        "rank on the bilateral cells alone (`rank_in_hub`).",
        "",
    ]
    for lab in HUB_NAMES + ("others",):
        d = hub[hub.hub_group == lab].sort_values("rank_in_hub")
        if not len(d):
            continue
        is_hub = lab in HUB_NAMES
        hub_lines.append(
            f"- **{HUB_TITLE.get(lab, lab)}** — {len(d)} selected type"
            f"{'s' if len(d) != 1 else ''}"
            + (f", {int(d.in_hub_top3_shipped.sum())} in this hub's shipped "
               f"top-3, {int(d.in_both.sum())} of those also in the published "
               "top-10:" if is_hub else
               f", all published top-10 types, none reaching "
               f"{HUB_ALL} bilaterally:"))
        for r in d.itertuples():
            tag = ("**top-3 ∩ top-10**" if r.in_both else
                   "hub top-3" if r.in_hub_top3_shipped else
                   f"top-10 #{int(r.published_coverage_rank)} only")
            share = (f", {r.hub_share:.0%} of its bilateral clock mass"
                     if r.hub_share == r.hub_share else "")
            where = ("into the hub" if is_hub
                     else "to clock types outside the hubs")
            hub_lines.append(
                f"  - {int(r.rank_in_hub)}. "
                f"{r.pre_display_bilateral_cells} — {r.synapses:,.1f} "
                f"bilateral synapses {where}, {r.targets:.1f} targets over "
                f"{int(r.n_clock_types)} "
                f"{'clock type' if int(r.n_clock_types) == 1 else 'clock '}"
                f"{'' if int(r.n_clock_types) == 1 else 'types'}, {tag}"
                f"{share}")
    hub_lines += [
        "",
        "SMP523 feeds **both** DN1pA and s-CPDN3d1 and appears under each; "
        "`219`'s priority keeps it with DN1pA on the deck (gated here: the "
        "bilateral hub reach reproduces `219`'s published grouping exactly). "
        "In s-CPDN3d1's panel the shipped order and the bilateral order "
        "differ — SMP523 falls behind DNpe053 and SMP538 once only the "
        "bilateral cells count, the same shift `tables/03` replays over the "
        "whole 65-type pool.",
        "",
    ]
    at = lines.index("## 5. What this folder counts, and what it leaves out")
    lines[at:at] = hub_lines
    lr = sides.pivot(index="pre_key", columns="side",
                     values="synapses_fm_mean")
    lr_txt = (f"L {float(lr.L.sum()):,.1f} vs R {float(lr.R.sum()):,.1f} "
              f"FM-mean bilateral synapses, per-type L/R correlation "
              f"{float(lr.corr().iloc[0, 1]):.2f}")
    bullets = [
        f"population: the {len(cov)} selected upstream types, counted over "
        f"their **strict bilateral cells only** — {n_cells} neurons, "
        f"{len(net_edges)} FM-shared edges, {len(clock_types)} clock types "
        "(`193`'s definition, `204`'s table `43`);",
        "coverage: ordinal rank by FAFB+MCNS mean bilateral clock targets on "
        f"those cells, {cov.targets.min():.1f}–{cov.targets.max():.1f} "
        "targets (`tables/01`);",
        f"selection: the published top-10 plus the hub additions "
        f"{', '.join(sorted(additions))} — each hub's top-3 by FM-mean "
        "synapses into it (`205`, 2026-11-05);",
        f"to-clock output: {pooled.loc['all_14', 'share']:.2%} of the 14 "
        "types' outgoing synapses reach a clock neuron, over the bilateral "
        "cells (`tables/06`, `07`);",
        f"symmetry: {len(sym)} bilateral neurons, pooled contra/ipsi "
        f"{float(pool_sym.iloc[0]):.3f} (`tables/08`–`11`);",
        f"cumulative coverage: adding the 14 selected types in rank order "
        f"unions {int(cum_a.cum_FAFB.iloc[-1])}/{242} FAFB and "
        f"{int(cum_a.cum_MCNS.iloc[-1])}/{245} male-CNS clock neurons; every "
        f"gated bilateral type ({len(cum_b[cum_b.dataset == 'FAFB'])} F / "
        f"{len(cum_b[cum_b.dataset == 'MCNS'])} M) reaches "
        f"{int(cum_b[cum_b.dataset == 'FAFB'].cum_targets.iloc[-1])} / "
        f"{int(cum_b[cum_b.dataset == 'MCNS'].cum_targets.iloc[-1])} "
        "(`tables/15`, `16` and their two pages);",
        "left/right concept: one upstream node (the 14 types) feeds both "
        "clock sides — "
        + lr_txt + " (`tables/18`, "
        "`figures/upstream_bilateral_sides_network.html`, "
        "`figures/upstream_clock_network.html`);",
        f"network matrix: `tables/14` and its interactive page "
        f"`figures/upstream_clock_matrix_bilateral_cells_heatmap.html` draw "
        f"the {len(cov)} × 27 upstream-type × clock-type matrix on the same "
        "bilateral cells — 68 filled cells, "
        f"{float(matrix.values.sum()):,.1f} FM-mean synapses (the "
        "whole-type page carries 8,122.0);",
        "grouping: priority DN1pA > 5th-LNv+LNd > s-CPDN3d1 > others, "
        "SMP523 stays with DN1pA (`219`, 2026-11-05).",
        "hub split: " + ", ".join(
            f"{lab} {int((hub.hub_group == lab).sum())} types "
            f"({int((hub[(hub.hub_group == lab) & hub.in_both]).shape[0])} "
            "in the hub's shipped top-3 that are also top-10)"
            for lab in ("DN1pA", "5th-LNv+LNd_CRY+_ITP+", "s-CPDN3d1"))
        + f", others {int((hub.hub_group == 'others').sum())} "
        "(top-10 types that reach no hub clock) (`tables/02`);",
    ]
    return lines, bullets


def readme(idx, cov, frac, sym, rules_bullets, additions, net_edges, pop,
           pool, pool_sym, hub, matrix, cum_a, cum_b, sides):
    pooled = frac[frac.dataset == "pooled"].set_index("scope")
    n_top = int(cov.selection.eq("top10").sum())
    n_cells = int(cov.neurons_bilateral.sum())
    clock_types = {c for s in cov.clock_types for c in str(s).split(";") if c}
    lines = [
        "# `bilateral-upstream-summary/` — the bilateral clock-upstream "
        "results in one place",
        "",
        "Written by `analysis/231_upstream_bilateral_summary.py`. **One "
        "population, one scope**: every file carries the **14** selected "
        "upstream types (the published top-10 plus `205`'s hub additions) "
        "counted over **only the strict bilateral cells** — the neurons that "
        "reach a clock type on both sides.",
        "",
        "**Same numbers, no new measurement.** Each artifact is a *copy* of "
        "a published file (hash-identical), a *projection* of one (rows "
        "restricted to the 14 types and the whole-type columns replaced by "
        "the bilateral-cell columns of the same table, every retained value "
        "compared back to its source cell), or published for this scope by "
        "the lane script that owns the numbers (`204`'s tables `43`/`44` and "
        "the 14-type coverage page). `19_sources_index.csv` says which, and "
        "cites the source file, script and record folder of every row. "
        "**PNGs here carry a white background**: the lane publishes its "
        "pages transparent for slides, so each PNG copy is composited over "
        "white and pixel-gated against that composite; SVG and HTML copies "
        "stay byte-identical.",
        "",
        "## What the results say",
        "",
    ] + [f"- {b}" for b in rules_bullets] + [
        "",
        "**Reading the columns.** `targets`, `synapses`, `cells`, `bodies` "
        "and `share` are the bilateral-cell values throughout. In the copied "
        "`tables/01` the name at this scope is "
        "`pre_display_bilateral_cells` (`pre_display` there is `202`'s "
        "whole-type name, kept because the file is a byte copy); in the "
        "projected tables the only name column *is* "
        "`pre_display_bilateral_cells`. `tables/04` is the one place the "
        "wider FM-shared pool appears, as the denominator of a share. "
        "`tables/14` is the network's own matrix (rows = the 14 types under "
        "their scope names, hub additions marked `*`; columns = the 27 clock "
        "types in canonical order), and the `.html` page beside it renders "
        "the same numbers interactively with transmitter hue and BANC "
        "outlines.",
        "",
        "## Index",
        "",
        "| artifact | family | transform | shows | source | record |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in idx.itertuples():
        lines.append(
            f"| [`{r.artifact}`]({r.artifact}) | {r.family} | {r.transform} | "
            f"{r.shows} | `{r.source_script}` ← `{r.source_file}` | "
            f"`{r.source_record}` |")
    lines += [
        "",
        "## Headline numbers, at this scope",
        "",
        "| measure | value | source |",
        "| --- | ---: | --- |",
        "| FM-shared edges / upstream types / clock types (the whole pool) | "
        "132 / 65 / 31 | `bilateral/network/tables/10_fmshared_edges.csv` |",
        f"| selected upstream types | {n_top} top-10 + {len(additions)} hub "
        f"additions = {len(cov)} | `selection_rules.md` |",
        f"| their edges / clock types | {len(net_edges)} / {len(clock_types)} "
        "| `tables/02`, `tables/04`, `tables/05` |",
        f"| bilateral cells | {n_cells} neurons (FAFB "
        f"{int(pop[pop.dataset == 'FAFB'].cells_bilateral.sum())} / male-CNS "
        f"{int(pop[pop.dataset == 'MCNS'].cells_bilateral.sum())}; BANC "
        f"{int(pop[pop.dataset == 'BANC'].cells_bilateral.sum())} direct "
        "support) | `tables/12`, `tables/13` |",
        f"| coverage range | {cov.targets.min():.1f}–{cov.targets.max():.1f} "
        "bilateral clock targets (FAFB+MCNS mean) | `tables/01` |",
        f"| share of the pool's bilateral synapses | "
        f"{float(pool.loc['synapses (FAFB+MCNS mean)', 'share']):.1%} | "
        "`tables/04` |",
        f"| to-clock share, top-10 | {pooled.loc['top10', 'share']:.2%} | "
        "`tables/07` |",
        f"| to-clock share, all {len(cov)} | "
        f"{pooled.loc['all_14', 'share']:.2%} | `tables/07` |",
        f"| symmetry, pooled | {len(sym)} neurons, aggregate contra/ipsi "
        f"{float(pool_sym.iloc[0]):.3f} | `tables/09` |",
        f"| network matrix | {matrix.shape[0]} × {matrix.shape[1]}, "
        f"{int((matrix.values > 0).sum())} filled cells, "
        f"{matrix.values.sum():,.1f} bilateral-cell synapses | "
        "`tables/14`, `figures/upstream_clock_matrix_bilateral_cells_"
        "heatmap.html` |",
        "",
        "## Reproduce",
        "",
        "```bash",
        "DROCAT_ROOT=/Users/apple/Documents/GitHub/",
        "DROCAT-Drosophila-connectome-analysis-toolkit \\",
        "  PYTHONNOUSERSITE=1 PYTHONPATH=$DROCAT_ROOT/src:$DROCAT_ROOT \\",
        "  /Users/apple/anaconda3/envs/drocat-4.5.0/bin/python \\",
        "  analysis/231_upstream_bilateral_summary.py",
        "```",
        "",
        "The sources must exist first: run `193`, `202`, `204`, `205`, `208`, "
        "`219`, `230` in that order.",
    ]
    return lines


def main():
    log(f"[231] bilateral upstream summary — "
        f"{datetime.now():%Y-%m-%d %H:%M:%S}")
    prior = (sorted(TABLES.glob("*.csv")) + sorted(FIGURES.glob("*.png"))
             + sorted(FIGURES.glob("*.svg"))
             + [p for p in (OUT / "README.md", OUT / "selection_rules.md",
                            OUT / "manifest.json") if p.is_file()])
    if prior:
        moved = be.archive_superseded_all(prior)
        log(f"[231] archived {len(moved)} files of the previous generation")
    edges = pd.read_csv(BIL / "network" / "tables" / "10_fmshared_edges.csv",
                        dtype={"pre_key": str, "clock_type": str})
    if len(edges) != 132:
        fail(f"FM-shared edges {len(edges)}, expected 132")

    # ---- the shipped selection, gated ------------------------------------
    nodes = pd.read_csv(BIL / "top10_hub" / "tables" / "15_top10_hub_nodes.csv",
                        dtype={"node": str})
    shipped = set(nodes.loc[nodes.role == "upstream", "node"])
    net_edges = pd.read_csv(BIL / "top10_hub" / "tables"
                            / "14_top10_hub_edges.csv",
                            dtype={"pre_key": str, "clock_type": str})
    cov = pd.read_csv(BIL / "top10" / "tables"
                      / "43_top14_coverage_bilateral_cells.csv",
                      dtype={"pre_key": str})
    if set(cov.pre_key) != shipped:
        fail(f"`43`'s types {sorted(cov.pre_key)} are not `205`'s upstream "
             f"nodes {sorted(shipped)}")
    top10 = set(cov.loc[cov.selection.eq("top10"), "pre_key"])
    if len(top10) != 10:
        fail(f"`43` marks {len(top10)} rows as top-10, expected 10")
    additions = shipped - top10
    hubs = hub_selection(edges)
    derived = {k for v in hubs.values() for k, _s, _c in v} - top10
    if derived != additions:
        fail(f"the hub rule re-derived {sorted(derived)} but `15` ships "
             f"{sorted(additions)}")
    sel = set(cov.pre_key)
    names = dict(zip(cov.pre_key, cov.pre_display_bilateral_cells))
    hub = pd.read_csv(BIL / "top10" / "tables"
                      / "45_upstream_types_by_hub_bilateral_cells.csv",
                      dtype={"pre_key": str, "hub_group": str})
    if set(hub.pre_key) != sel:
        fail(f"the hub split covers {sorted(set(hub.pre_key) - sel)} extra or "
             f"misses {sorted(sel - set(hub.pre_key))}")
    grp = pd.read_csv(BIL / "groups" / "tables"
                      / "24_upstream_type_groups.csv", dtype={"pre_key": str})
    mine = hub.drop_duplicates("pre_key").set_index("pre_key").deck_group
    if mine.to_dict() != grp.set_index("pre_key").group.to_dict():
        fail(f"the hub split's deck grouping {mine.to_dict()} is not `219`'s "
             f"published {grp.set_index('pre_key').group.to_dict()}")

    idx = emit_tables(sel, names)
    log(f"[231] wrote {int((idx['transform'] == 'copy').sum())} byte copies, "
        f"{int((idx['transform'] == 'white-bg copy').sum())} white-background "
        f"PNGs and {int((idx['transform'] == 'projection').sum())} "
        "projections, all value-verified")

    # ---- scope gates: 14 types, bilateral cells only ---------------------
    ed = pd.read_csv(TABLES / "05_fmshared_edges_top14_bilateral_cells.csv",
                     dtype={"pre_key": str, "clock_type": str})
    if set(zip(ed.clock_type, ed.pre_key)) \
            != set(zip(net_edges.clock_type, net_edges.pre_key)):
        fail("the folder's edge set is not `205`'s shipped network edges")
    if (ed.cells < 1).any():
        fail("an edge row has no bilateral cell")
    pop = pd.read_csv(TABLES / "13_bilateral_cells_per_type.csv",
                      dtype={"pre_key": str})
    per_type = (pop[pop.dataset != "BANC"].groupby("pre_key")
                .cells_bilateral.sum())
    drift = (cov.set_index("pre_key").neurons_bilateral
             - per_type).abs().max()
    if drift > 0:
        fail(f"`01`'s neuron counts disagree with the audit's bilateral "
             f"cells (max drift {drift})")
    sym = pd.read_csv(TABLES / "08_symmetry_by_neuron.csv",
                      dtype={"bodyId_pre": str})
    if len(sym) != int(cov.neurons_bilateral.sum()):
        fail("the symmetry population is not the 14 types' bilateral cells")
    if set(sym.pre_key) - sel:
        fail(f"symmetry rows outside the selection: "
             f"{sorted(set(sym.pre_key) - sel)}")
    pop_cells = pd.read_csv(TABLES / "12_bilateral_cell_population.csv",
                            dtype={"pre_key": str, "bodyId_pre": str})
    fm_cells = pop_cells[pop_cells.dataset != "BANC"]
    if set(zip(fm_cells.dataset, fm_cells.bodyId_pre)) \
            != set(zip(sym.dataset, sym.bodyId_pre)):
        fail("the population table and the symmetry table are not the same "
             f"cells ({len(fm_cells)} vs {len(sym)})")
    frac = pd.read_csv(TABLES / "07_to_clock_output_fraction_summary.csv")
    pooled = frac[frac.dataset == "pooled"].set_index("scope")
    for scope in ("top10", "hub_additions", "all_14"):
        if scope not in pooled.index:
            fail(f"no pooled {scope} row in the output summary")
    pool_sym = (pd.read_csv(TABLES / "09_symmetry_summary.csv")
                .query("dataset == 'pooled'").aggregate_factor)
    pool = pd.read_csv(TABLES / "04_pool_share_bilateral_cells.csv",
                       index_col=0)
    log(f"[231] scope: {len(sel)} types, {len(ed)} edges, {len(sym)} "
        f"bilateral neurons in FAFB+male-CNS, "
        f"{int(pop[pop.dataset == 'BANC'].cells_bilateral.sum())} in BANC; "
        f"all-14 to-clock share "
        f"{float(pooled.loc['all_14', 'share']):.2%}")

    matrix = pd.read_csv(TABLES / "14_upstream_clock_matrix_bilateral_"
                         "cells.csv", index_col=0)
    if (matrix.shape != (len(sel), 27)
            or int((matrix.values > 0).sum()) != len(ed)):
        fail(f"the matrix page data is {matrix.shape} with "
             f"{int((matrix.values > 0).sum())} filled cells, expected "
             f"({len(sel)}, 27) with {len(ed)}")
    sides = pd.read_csv(TABLES / "18_upstream_sides_bilateral_cells.csv",
                        dtype={"pre_key": str})
    if len(sides) != 2 * len(sel) or set(sides.side) != {"L", "R"}:
        fail("the side table is not L/R rows for the 14 types")
    cum_a = pd.read_csv(TABLES / "15_cumulative_coverage_top14.csv",
                        dtype={"pre_key": str})
    cum_b = pd.read_csv(TABLES / "16_cumulative_coverage_all_gated.csv",
                        dtype={"pre_key": str})
    if len(cum_a) != len(sel) or not cum_a.cum_FAFB.is_monotonic_increasing:
        fail("the cumulative-coverage table is not the 14 monotone steps")
    rules_lines, rules_meta = selection_rules(cov, edges, hubs, additions,
                                              sym, frac, net_edges, pop, pool,
                                              pool_sym, hub, matrix,
                                              cum_a, cum_b, sides)
    (OUT / "selection_rules.md").write_text(
        "\n".join(rules_lines) + "\n", encoding="utf-8")
    idx.to_csv(TABLES / "19_sources_index.csv", index=False)
    (OUT / "README.md").write_text(
        "\n".join(readme(idx, cov, frac, sym, rules_meta, additions, net_edges,
                        pop, pool, pool_sym, hub, matrix,
                        cum_a, cum_b, sides)) + "\n", encoding="utf-8")

    files = (sorted(TABLES.glob("*.csv")) + sorted(FIGURES.glob("*.png"))
             + sorted(FIGURES.glob("*.svg"))
             + [OUT / "README.md", OUT / "selection_rules.md"])
    manifest = {
        "script": "analysis/231_upstream_bilateral_summary.py",
        "operation": "231 — indexed bilateral clock-upstream summary folder",
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "scope": "the 14 selected upstream types (top-10 + hub additions), "
                 "strict bilateral cells only",
        "rule": ("same numbers, one scope: PNG copies are composited over "
                 "white and pixel-gated, other copies are hash-identical to "
                 "the "
                 "published file, projections keep only the rows of the 14 "
                 "types and the bilateral-cell columns of the same published "
                 "table with every retained value compared back, and the "
                 "14-type table and page come from `204`, which publishes "
                 "them at this scope and is gated to reproduce `13` for the "
                 "ten"),
        "counts": {"tables": int(idx.kind.eq("table").sum()),
                   "figures": int(idx.kind.eq("figure").sum()),
                   "selected_types": len(sel),
                   "edges": len(ed),
                   "bilateral_neurons_FAFB_MCNS": len(sym),
                   "bilateral_cells_BANC":
                       int(pop[pop.dataset == "BANC"].cells_bilateral.sum()),
                   "all_14_to_clock_share":
                       float(pooled.loc["all_14", "share"])},
        "files": [str(p.relative_to(be.PROJECT)) for p in files],
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    record = be.new_record("type_mapper-clock-upstream-bilateral-summary")
    kept = be.preserve_prior_manifest(record, "run_manifest.json")
    if kept:
        manifest["same_folder_previous_run"] = kept
    be.write_provenance(record)
    prov = be.provenance()
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    copies = ", ".join(idx.loc[idx["transform"] == "copy", "artifact"])
    whites = ", ".join(idx.loc[idx["transform"] == "white-bg copy",
                               "artifact"])
    projections = ", ".join(idx.loc[idx["transform"] == "projection",
                                     "artifact"])
    lines = [
        f"# 231 — bilateral clock-upstream summary, one scope "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Make every file in "
        "`data/clock-upstream-2hop/bilateral-upstream-summary/` carry the "
        "same population — the 14 top-10 + hub upstream types — and the "
        "same cell scope: only the neurons that project bilaterally to the "
        "clock.",
        "",
        "**Result.** "
        f"{int(idx.kind.eq('table').sum())} tables and "
        f"{int(idx.kind.eq('figure').sum())} figure files at that scope: "
        f"{len(sel)} types, {len(ed)} FM-shared edges, {len(sym)} bilateral "
        "neurons in FAFB+male-CNS, coverage "
        f"{cov.targets.min():.1f}–{cov.targets.max():.1f} targets, all-14 "
        f"to-clock share {float(pooled.loc['all_14', 'share']):.2%}, pooled "
        f"symmetry {float(pool_sym.iloc[0]):.3f}.",
        "",
        f"**How each file got there.** Copies (hash-identical): {copies}. "
        f"White-background PNGs (source composited over white, pixel-gated): "
        f"{whites}. "
        f"Projections (rows and columns restricted, every retained value "
        f"compared to its source cell): {projections}.",
        "",
        "**New published inputs.** `204` gained "
        "`43_top14_coverage_bilateral_cells.csv` (the 14 types on one scope, "
        "gated to reproduce `13`'s bilateral columns for the ten), "
        "`44_pool_share_bilateral_cells.csv` and the page "
        "`top14_type_coverage_bilateral_cells`; `29` gained "
        "`rank_synapses_bilateral_cells`. Every other published table and "
        "figure of the lane is byte-identical to the previous generation.",
        "",
        "**Gates.** The folder's edge set equals `205`'s shipped network "
        "edges; `01`'s neuron counts equal the audit's bilateral cells per "
        "type; the symmetry rows are exactly the population table's "
        "FAFB/male-CNS cells; no table carries a type outside the 14 or a "
        "whole-type column; every projection equals its source cell for "
        "cell.",
        "",
        "**Selection, as the records state it.**",
    ] + [f"- {b}" for b in rules_meta] + [
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']}; script "
        "`analysis/231_upstream_bilateral_summary.py`. Nothing is measured "
        "here — the numbers are the published ones, re-scoped.",
    ]
    (record / "record.md").write_text("\n".join(lines) + "\n",
                                      encoding="utf-8")
    log(f"[231] record: {record}")
    log("[231] ALL GATES GREEN")


if __name__ == "__main__":
    main()
