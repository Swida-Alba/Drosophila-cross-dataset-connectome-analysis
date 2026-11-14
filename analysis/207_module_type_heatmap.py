#!/usr/bin/env python
"""207 — all-ACh module-type / clock-type path heatmaps.

Question
    At native-type resolution, how many all-ACh module paths connect each
    module type to each clock type, and what are their path-averaged
    minimum adjusted ratios and per-cell bottleneck synapse counts?

Rule
    Source = `data/clock-paths-32types/module-summary/tables/allACh_paths.csv`,
    the 1,211 boundary all-ACh paths after the ilPN exclusion, clock-boundary
    truncation and the excitatory (ACh) output filter. That table keeps the
    full-path metrics behind each boundary path: `n_full_paths`,
    `mean_min_ratio_adj`, and `bottleneck_min_synapses`.

    The AN and DN rows are **native types**, not module-level pooled rows:
    `data/clock-paths-32types/module-summary/an-dn-type-paths/tables/
    type_pair_metrics.csv` (`256`). That production labels every AN and
    descending-group neuron by its mapper canonical key, inherits the group's
    1 % scope bounds (`validation_cap`), and keeps only the shared exact
    FAFB+MCNS all-ACh paths. Labels with no all-ACh path are absent, so the
    page carries in-path types only.

    Two variants are kept. `type-heatmap/` (default, `--variant types`) is the
    native-type version above, with the two no-output clocks removed. The
    merged variant `type-heatmap/merged/` (`--variant merged`) keeps the
    module-level pooled `ANs`/`DNs` rows from the group-level ascending
    (`211`/`212`) and descending (`209`/`210`) lanes and keeps all seven
    excitatory clock rows, including the two zero rows. `--variant both`
    regenerates both folders.

    Input: rows = module types (first path token, `module::type`) plus the
    in-path native AN/DN types (or the pooled `ANs`/`DNs` rows in the merged
    variant), columns = the canonical 32 clock types. Output: rows = the
    excitatory clock types (five with output paths in the native variant;
    all seven in the merged variant), columns = module types (last path token,
    `module::type`). Module types are grouped by module family and shown by
    bare type; a zero axis entry is retained when the other side has no path.

    A cell's `path_avg_min_adj_ratio` is the full-path-count-weighted mean of
    the per-path minimum adjusted ratios. Its `bottleneck_min_synapses` is the
    **minimum over full paths** of each path's minimum synapse count; paths are
    not summed. Both metrics use all full paths behind the pair, not only the
    deduplicated boundary paths.

Outputs
    `data/clock-paths-32types/module-summary/type-heatmap/` (native types)
    and `.../type-heatmap/merged/` (pooled ANs/DNs), each with
      figures/{input,output}_..._{paths,avg_min_adj_ratio,bottleneck_min_synapses}_heatmap.html
      tables/<direction>_module_type_clock_paths.csv
      tables/input_module_type_clock_{matrix,avg_min_adj_ratio_matrix,bottleneck_min_synapses_matrix}.csv
      tables/output_clock_type_module_type_{matrix,avg_min_adj_ratio_matrix,bottleneck_min_synapses_matrix}.csv
      tables/module_type_heatmap_summary.csv
      README.md

Style
    RGB 250 250 250 (`#fafafa`) -> the direction colour (input `#5096e6`,
    output `#b43030`); zero cells carry the `#fafafa` fill. Empty rows and
    columns are dropped from every page and matrix.
    Counts and bottleneck min synapses are integer; ratios show four decimals;
    zero is ignored; pages open with labels visible.
"""
from __future__ import annotations

import re
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_paths_32types_support as cs32  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
from vispath_pkg import VisConnMatInteractive  # noqa: E402

SOURCE = Path("data/clock-paths-32types/module-summary/tables/allACh_paths.csv")
TYPE_TABLE = (cs32.CLOCK_PATHS / "module-summary" / "an-dn-type-paths"
              / "tables" / "type_pair_metrics.csv")
VARIANTS = {
    "types": {"dir": "type-heatmap", "name": "in-path native AN/DN types"},
    "merged": {"dir": "type-heatmap/merged",
               "name": "pooled ANs/DNs module rows"},
}
VARIANT = "types"
OUT = cs32.CLOCK_PATHS / "module-summary" / VARIANTS[VARIANT]["dir"]
TABLES, FIGS = OUT / "tables", OUT / "figures"
CLOCKS = list(cs32.CLOCK_TYPES)
EXCITATORY_CLOCKS = {"s-LNv", "5th-LNv", "LNd_CRY+_ITP+", "LNd_CRY+",
                     "LNd_CRY-", "LPN", "l-CPDN3"}
COLORS = {"input": "#5096e6", "output": "#b43030"}
ZERO_COLOR = "#fafafa"  # RGB 250,250,250
RECORD = be.PROJECT / "records" / "2026-11-03_type_mapper-module-type-heatmap"
ARCHIVED_FULL_SHARED = (
    "archive/2026-11-03_superseded/130829/"
    "data/clock-paths-32types/module-summary/type-heatmap")
ARCHIVED_MODULE_ROWS = (
    "archive/2026-11-03_superseded/132904/"
    "data/clock-paths-32types/module-summary/type-heatmap")
ARCHIVED_SUMMED_BOTTLENECK = (
    "archive/2026-11-03_superseded/140515/"
    "data/clock-paths-32types/module-summary/type-heatmap")
ARCHIVED_PRE_DN = (
    "archive/2026-11-13_module-type-heatmap-before-DN-input/"
    "data/clock-paths-32types/module-summary/type-heatmap")
ARCHIVED_PRE_TYPES = (
    "archive/2026-11-13_module-type-heatmap-before-native-types/"
    "data/clock-paths-32types/module-summary/type-heatmap")


def log(*a):
    print("[207]", *a, flush=True)


def fail(msg):
    raise SystemExit(f"[207] {msg}")


def configure(variant):
    global VARIANT, OUT, TABLES, FIGS
    if variant not in VARIANTS:
        fail(f"unknown variant {variant}")
    VARIANT = variant
    OUT = cs32.CLOCK_PATHS / "module-summary" / VARIANTS[variant]["dir"]
    TABLES, FIGS = OUT / "tables", OUT / "figures"


def type_input_counts():
    """In-path native AN/DN rows from the 256 type-level production."""
    if not TYPE_TABLE.is_file():
        fail(f"missing AN/DN type table: {TYPE_TABLE}")
    d = pd.read_csv(TYPE_TABLE)
    cols = ["module", "module_type", "clock", "n_paths", "n_full_paths",
            "bottleneck_min_synapses", "path_avg_min_adj_ratio"]
    missing = [c for c in cols if c not in d.columns]
    if missing:
        fail(f"AN/DN type table lacks columns: {missing}")
    if d.empty:
        fail("AN/DN type table is empty")
    return d[cols].copy()


def group_input_rows(extra):
    """Pool ANs into one row; group the input DN native types by stem."""
    an = extra[extra.module == "AN"].copy()
    dn = extra[extra.module == "DN"].copy()
    rest = extra[~extra.module.isin(["AN", "DN"])].copy()
    an["ratio_num"] = an.path_avg_min_adj_ratio * an.n_full_paths
    an_agg = (an.groupby("clock", as_index=False)
                .agg(n_paths=("n_paths", "sum"),
                     n_full_paths=("n_full_paths", "sum"),
                     ratio_num=("ratio_num", "sum"),
                     bottleneck_min_synapses=(
                         "bottleneck_min_synapses", "min")))
    an_agg["path_avg_min_adj_ratio"] = an_agg.ratio_num / an_agg.n_full_paths
    an_agg = an_agg.drop(columns="ratio_num")
    an_agg["module"] = "AN"
    an_agg["module_type"] = "ANs"
    dn["stem"] = dn.module_type.str.replace(r"\d+", "", regex=True)
    dn["ratio_num"] = dn.path_avg_min_adj_ratio * dn.n_full_paths
    dn_agg = (dn.groupby(["stem", "clock"], as_index=False)
                .agg(n_paths=("n_paths", "sum"),
                     n_full_paths=("n_full_paths", "sum"),
                     ratio_num=("ratio_num", "sum"),
                     bottleneck_min_synapses=(
                         "bottleneck_min_synapses", "min")))
    dn_agg["path_avg_min_adj_ratio"] = dn_agg.ratio_num / dn_agg.n_full_paths
    dn_agg = dn_agg.drop(columns="ratio_num")
    dn_agg["module"] = "DN"
    dn_agg["module_type"] = dn_agg["stem"]
    dn_agg = dn_agg.drop(columns="stem")
    return pd.concat([rest, an_agg[extra.columns], dn_agg[extra.columns]],
                     ignore_index=True)


def merge_dn_stems(counts):
    """Pool DN output types by their name with digits stripped."""
    dn = counts[counts.module.str.startswith("descending_")].copy()
    if dn.empty:
        return counts
    rest = counts[~counts.module.str.startswith("descending_")].copy()
    dn["stem"] = dn.module_type.str.replace(r"\d+", "", regex=True)
    dn["ratio_num"] = dn.path_avg_min_adj_ratio * dn.n_full_paths
    agg = (dn.groupby(["stem", "clock"], as_index=False)
             .agg(n_paths=("n_paths", "sum"),
                  n_full_paths=("n_full_paths", "sum"),
                  ratio_num=("ratio_num", "sum"),
                  bottleneck_min_synapses=(
                      "bottleneck_min_synapses", "min")))
    agg["path_avg_min_adj_ratio"] = agg.ratio_num / agg.n_full_paths
    agg = agg.drop(columns="ratio_num")
    agg["module"] = "DN"
    agg["module_type"] = agg["stem"]
    agg = agg.drop(columns="stem")
    return pd.concat([rest, agg[counts.columns]], ignore_index=True)


def load_direction(direction):
    if not SOURCE.is_file():
        fail(f"missing all-ACh path table: {SOURCE}")
    allp = pd.read_csv(SOURCE, dtype={"path": str})
    d = allp[allp.direction == direction].copy()
    if d.empty:
        fail(f"{direction}: no all-ACh paths")
    toks = d.path.str.split("->")
    mod_label = toks.str[0] if direction == "input" else toks.str[-1]
    clock_tok = toks.str[-1] if direction == "input" else toks.str[0]
    parts = mod_label.str.split("::", n=1, expand=True)
    if parts.shape[1] != 2 or not parts[0].eq(d.module).all():
        fail(f"{direction}: module-side label is not <module>::type")
    if not clock_tok.eq(d.clock).all():
        fail(f"{direction}: endpoint clock token disagrees with the clock column")
    d["module_type"] = parts[1]
    d["_ratio_num"] = d.mean_min_ratio_adj * d.n_full_paths
    unknown = sorted(set(d.clock) - set(CLOCKS))
    if unknown:
        fail(f"{direction}: clock labels outside the 32-type roster: {unknown}")
    counts = (d.groupby(["module", "module_type", "clock"], sort=False)
                .agg(n_paths=("path", "size"),
                     n_full_paths=("n_full_paths", "sum"),
                     ratio_num=("_ratio_num", "sum"),
                     bottleneck_min_synapses=("bottleneck_min_synapses", "min"))
                .reset_index())
    counts["path_avg_min_adj_ratio"] = (
        counts.ratio_num / counts.n_full_paths)
    counts = counts.drop(columns="ratio_num")
    if direction == "input":
        extra = type_input_counts()
        if VARIANT == "merged":
            extra = group_input_rows(extra)
        counts = pd.concat([counts, extra[counts.columns]], ignore_index=True)
    if direction == "output" and VARIANT == "merged":
        counts = merge_dn_stems(counts)
    module_order = sorted(counts.module.unique())
    type_order = []
    for module in module_order:
        type_order.extend(sorted(counts.loc[counts.module == module,
                                            "module_type"].unique()))
    if len(type_order) != len(set(type_order)):
        fail(f"{direction}: a bare type name occurs in more than one module")
    return counts, type_order, module_order


def build_matrix(direction, counts, value_col, type_order):
    if direction == "input":
        row_order, col_order = list(type_order), list(CLOCKS)
        matrix = (counts.pivot(index="module_type", columns="clock",
                               values=value_col)
                        .reindex(index=row_order, columns=col_order,
                                 fill_value=0).fillna(0))
        row_axis, col_axis = "Module type", "Clock type"
    else:
        present = set(counts.clock)
        row_order = [c for c in CLOCKS
                     if c in EXCITATORY_CLOCKS and c in present]
        zero = [c for c in CLOCKS
                if c in EXCITATORY_CLOCKS and c not in present]
        if zero != ["s-LNv", "LNd_CRY-"]:
            fail(f"{direction}: unexpected zero excitatory rows {zero}")
        col_order = list(type_order)
        matrix = (counts.pivot(index="clock", columns="module_type",
                               values=value_col)
                        .reindex(index=row_order, columns=col_order,
                                 fill_value=0).fillna(0))
        row_axis, col_axis = "Clock type", "Module type"
    matrix = matrix.loc[(matrix != 0).any(axis=1),
                        (matrix != 0).any(axis=0)]
    row_order = [r for r in row_order if r in matrix.index]
    col_order = [c for c in col_order if c in matrix.columns]
    if matrix.empty:
        fail(f"{direction}: matrix has no non-zero cell")
    return matrix, row_order, col_order, row_axis, col_axis


def render(direction, matrix, row_order, col_order, row_axis, col_axis,
           metric_name, fill_label, page_stem, title, decimals, integer_bare):
    page = FIGS / f"{page_stem}_heatmap.html"
    VisConnMatInteractive(
        matrix,
        filename=str(page),
        title=title,
        showfig=False,
        matrices_dict=None,
        metric_name=metric_name,
        inline_plotly=True,
        fontsize=11,
        init_width=2400 if len(col_order) > 64 else 1600,
        init_height=min(8000, max(900, 22 * len(row_order) + 180)),
        margin_left=180,
        margin_bottom=90,
        color_scale=[[0, ZERO_COLOR], [1, COLORS[direction]]],
        init_clustered=False,
        cell_value_decimals=decimals,
        cell_value_ignore="0",
        cell_value_integers_bare=integer_bare,
    )
    if not (page.is_file() and page.stat().st_size > 200_000):
        fail(f"{direction}: heatmap not written / too small: {page}")
    html = page.read_text(encoding="utf-8")
    if "let showLabels = !true;" in html:
        html = html.replace("let showLabels = !true;",
                            "let showLabels = true;", 1)
    html = html.replace("let showLabels = !false;", "let showLabels = true;")
    html = html.replace("🏷️ Show Labels", "🏷️ Hide Labels", 1)
    html = html.replace("<b>Source</b>", f"<b>{row_axis}</b>")
    html = html.replace("<b>Target</b>", f"<b>{col_axis}</b>")
    html = html.replace("' neurons)'", "' types)'")
    # The scale-aware colour domain and the original-unit colourbar labels are
    # backend behaviour since DROCAT `eb683f96` (fix(vispath): label scaled
    # heatmap colour bars with original values), so nothing is injected here —
    # the gate below only checks that the pages were rendered by that build.
    page.write_text(html, encoding="utf-8")
    for needle in (metric_name, 'id="ignoreValuesInput" value="0"',
                   f"const CELL_VALUE_DECIMALS = {decimals};",
                   "let showLabels = true;",
                   "function formatColorbarValue(value, ratioMetric)",
                   "tickvals: colorTicks.map(v => scaleValue(v, currentScale))"):
        if needle not in html:
            fail(f"{direction}: page lacks {needle!r}")
    log(f"{direction}: {page.name} ({len(row_order)} rows / "
        f"{len(col_order)} columns)")
    return page


def write_readme(summary, module_stats):
    an = module_stats.get("AN", {})
    dn = module_stats.get("DN", {})
    if VARIANT == "types":
        title = "# All-ACh module type × clock type path heatmaps (1 %)"
        intro = [
            "Input page: rows are native module types (FB and thermo-hygro) "
            "plus the in-path native `AN` and `DN` types, columns are the clock "
            "types with at least one input path (27 of 32). Output page: rows are the five excitatory clock "
            "types with output paths, columns are the native module types. "
            "Module types are grouped by module family and shown by bare type "
            "name.",
            "",
            "Source: `data/clock-paths-32types/module-summary/tables/"
            "allACh_paths.csv` — the 1,211 boundary all-ACh paths after the "
            "ilPN exclusion, clock-boundary truncation and the excitatory "
            "(ACh) output filter — plus `module-summary/an-dn-type-paths/"
            "tables/type_pair_metrics.csv` (`256`) for the native AN/DN rows. "
            "A path is dropped only when its module-side endpoint is an ilPN "
            "type; ilPNs may remain as relays in other modules' paths. Each "
            "boundary path also carries its underlying full-path metrics: "
            "`n_full_paths`, `mean_min_ratio_adj`, `bottleneck_min_synapses`.",
            "",
            f"**AN and DN are native types, in-path only (`256`).** Every AN "
            f"and descending-group neuron is labelled `<group>::<mapper "
            f"canonical key>` (target `male-cns:v1.0`) and only keys present "
            f"in both FAFB and MCNS are run. The group's 1 % scope bounds are "
            f"inherited pair by pair (`validation_cap`, no new discovery); "
            f"paths are type-pruned at ≥3 synapses with exact realized "
            f"min_ratio_adj > 1 % and top-1000 per pair, clock relays allowed. "
            f"Labels with no all-ACh boundary path are not written, so the "
            f"page carries in-path types only: `AN` {an.get('labels', 0)} "
            f"types over {an.get('paths', 0):,} boundary / "
            f"{an.get('full', 0):,} full paths and `DN` "
            f"{dn.get('labels', 0)} types over {dn.get('paths', 0):,} "
            f"boundary / {dn.get('full', 0):,} full paths. The seven "
            f"`descending_*` families are recorded in `256`'s "
            f"`type_pair_metrics.csv` (`module_family`); the page and this "
            f"heatmap's long table show bare type names.",
        ]
        output_note = (
            "**Excitatory output rows.** Five of the seven ACh clock types "
            "have output paths; `s-LNv` and `LNd_CRY-` have no output "
            "connection and are not drawn (the page has five rows).")
        variant_note = (
            "**Two versions are kept.** This folder is the native-type "
            "version; the DN-grouped version (AN native, DN by name stem) is "
            "kept at `module-summary/type-heatmap/merged/` "
            "(`--variant merged`).")
        archive_note = (
            f"the pre-split pooled `ANs`/`DNs` snapshot is at "
            f"`{ARCHIVED_PRE_TYPES}/`; the grouped version is live at "
            f"`module-summary/type-heatmap/merged/`.")
    else:
        title = ("# All-ACh module type × clock type path heatmaps — "
                 "merged DN groups (1 %)")
        intro = [
            "Input page: rows are the native module types (FB and thermo-hygro), "
            "the pooled `ANs` row, and the **six DN name-stem rows** "
            "(`DNbe`, `DNde`, `DNg`, `DNge`, `DNp`, `DNpe`), columns are the "
            "clock types with at least one input path (27 of 32). Output page: "
            "rows are the five excitatory clock types with output paths, "
            "columns are the native non-DN module types plus the `DN` name-stem "
            "columns (`DNa`, `DNae`, `DNb`, `DNbe`, `DNd`, `DNde`, `DNg`, "
            "`DNg_a`, `DNg_b`, `DNge`, `DNp`, `DNpe`). Module types are "
            "grouped by module family and shown by bare type name.",
            "",
            "Source: `data/clock-paths-32types/module-summary/tables/"
            "allACh_paths.csv` — the 1,211 boundary all-ACh paths after the "
            "ilPN exclusion, clock-boundary truncation and the excitatory "
            "(ACh) output filter — plus `module-summary/an-dn-type-paths/tables/"
            "type_pair_metrics.csv` (`256`) for the pooled AN row and the DN "
            "input stems. A path is dropped only when its module-side endpoint "
            "is an ilPN type; ilPNs may remain as relays in other modules' "
            "paths. Each boundary path also carries its underlying full-path "
            "metrics: `n_full_paths`, `mean_min_ratio_adj`, "
            "`bottleneck_min_synapses`.",
            "",
            f"**All ANs are merged into one `ANs` row; DN is grouped by name "
            f"with digits stripped (`256`).** The 256 type-level production "
            f"supplies 32 AN native types, pooled into the `ANs` row "
            f"({an.get('paths', 0):,} boundary / {an.get('full', 0):,} full "
            f"paths), and 20 in-path DN native types, which become "
            f"{dn.get('labels', 0)} stems "
            f"({dn.get('paths', 0):,} boundary / {dn.get('full', 0):,} full "
            f"paths; `DNbe`, `DNde`, `DNg`, `DNge`, `DNp`, `DNpe`). Counts sum "
            f"within a stem, the ratio is full-path weighted, and the "
            f"bottleneck is the minimum. Types with no all-ACh path are absent.",
            "",
            "**The output `DN` groups use the same digit-stripped rule.** The "
            "90 native terminal types become 12 stems (`DNbe007` → `DNbe`, "
            "`DNp07` → `DNp`; the `_a`/`_b` suffixes of "
            "`DNg02_a`/`DNg92_a`/`DNg92_b` are letters, so they give `DNg_a` "
            "and `DNg_b`): path counts sum within a stem, the ratio is "
            "full-path weighted, and the bottleneck is the minimum.",
        ]
        output_note = (
            "**Excitatory output rows.** Five of the seven ACh clock types "
            "have output paths; `s-LNv` and `LNd_CRY-` have no output "
            "connection and are not drawn (the page has five rows, the same "
            "row filter as the native-type variant).")
        variant_note = (
            "**Two versions are kept.** This folder is the merged DN-group "
            "version (AN pooled, DN by name stem on both pages); the "
            "in-path native-type version is at the parent "
            "`module-summary/type-heatmap/` (`--variant types`).")
        archive_note = (
            "the earlier full-shared, module-row and summed-bottleneck "
            "generations are archived at the paths above.")
    lines = [title, ""] + intro + [
        "",
        "Empty rows and columns are removed from every page and matrix, so "
        "no all-zero axis is drawn; zero cells use RGB 250 250 250 "
        "(`#fafafa`). Three pages per direction: path counts (unique "
        "boundary paths), path-averaged minimum adjusted ratio (weighted "
        "over all full paths), and the minimum path bottleneck (min synapse "
        "count) across paths. The colour domain is re-derived on every "
        "scale switch (linear / "
        "sqrt / log₁₀), so the ramp spans the active transformed data while "
        "the cell labels and the colourbar tick labels keep the untransformed "
        "value; only the tick positions and the colour interval follow the "
        "transform.",
        "",
        "| direction | rows | columns | filled cells | unique paths | full paths | path-avg min ratio | min bottleneck synapses | max bottleneck synapses |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in summary.itertuples(index=False):
        lines.append(
            f"| {row.direction} | {row.rows} | {row.columns} | "
            f"{row.filled_cells} | {row.all_ACh_paths:,} | "
            f"{row.full_paths:,} | {row.path_avg_min_adj_ratio:.6f} | "
            f"{row.min_bottleneck_synapses:,} | "
            f"{row.max_bottleneck_synapses:,} |")
    lines += [
        "",
        "Pages:",
        "",
    ]
    for row in summary.itertuples(index=False):
        for label, page in (("paths", row.count_page),
                            ("path-avg min ratio", row.ratio_page),
                            ("cell bottleneck (min path synapses)",
                             row.bottleneck_page)):
            lines.append(f"- `figures/{page}` — {row.direction} {label}")
    lines += [
        "",
        "Tables: `<direction>_module_type_clock_paths.csv` (long, metrics per "
        "pair); `input_module_type_clock_{matrix,avg_min_adj_ratio_matrix,"
        "bottleneck_min_synapses_matrix}.csv`; "
        "`output_clock_type_module_type_{matrix,avg_min_adj_ratio_matrix,"
        "bottleneck_min_synapses_matrix}.csv`.",
        "",
        "**ilPNs are excluded from the peptidergic module.** The five ilPN "
        "types were removed from `other_peptidergic`: FAFB/MCNS call them "
        "ALPN and acetylcholine, BANC's verified NT is acetylcholine and it "
        "has no verified neuropeptide. The filter applies only to the "
        "module-side endpoint; ilPNs remain allowed as relays in other "
        "modules' paths. The input `other_peptidergic` module no longer "
        "exists; the output module remains via AstA1/CRZ01.",
        "",
        output_note,
        "",
        variant_note,
        "",
        "**Why EB is absent.** EB has 3,485 shared input paths in the full "
        "per-type set, but none passes the all-ACh rule. The superseded "
        f"full-shared heatmaps are archived at `{ARCHIVED_FULL_SHARED}/`; "
        f"the earlier module-row output orientation is at "
        f"`{ARCHIVED_MODULE_ROWS}/`; the summed-bottleneck generation is at "
        f"`{ARCHIVED_SUMMED_BOTTLENECK}/`; the pre-DN input generation (no "
        f"`DNs` row) is at `{ARCHIVED_PRE_DN}/`; {archive_note}",
        "",
        "Script: `analysis/207_module_type_heatmap.py` "
        "(`--variant types|merged|both`).",
        "",
    ]
    (OUT / "README.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    import argparse
    ap = argparse.ArgumentParser(description="207 module-type heatmaps")
    ap.add_argument("--variant", default="both",
                    choices=("types", "merged", "both"))
    args = ap.parse_args()
    variants = (("types", "merged") if args.variant == "both"
                else (args.variant,))
    RECORD.mkdir(parents=True, exist_ok=True)
    log(f"[207] all-ACh type heatmaps — {datetime.now():%Y-%m-%d %H:%M:%S}")
    for variant in variants:
        configure(variant)
        OUT.mkdir(parents=True, exist_ok=True)
        TABLES.mkdir(parents=True, exist_ok=True)
        FIGS.mkdir(parents=True, exist_ok=True)
        log(f"[207] variant {variant} -> {OUT}")
        summary_rows = []
        module_stats = {}
        for direction in ("input", "output"):
            counts, type_order, module_order = load_direction(direction)
            counts.insert(0, "direction", direction)
            counts.to_csv(
                TABLES / f"{direction}_module_type_clock_paths.csv",
                index=False)
            if direction == "input":
                for module in ("AN", "DN"):
                    sub = counts[counts.module == module]
                    if sub.empty:
                        continue
                    module_stats[module] = {
                        "labels": int(sub.module_type.nunique()),
                        "paths": int(sub.n_paths.sum()),
                        "full": int(sub.n_full_paths.sum()),
                        "clocks": int(sub.clock.nunique()),
                    }
            stem = ("input_module_type_clock" if direction == "input"
                    else "output_clock_type_module_type")
            metric_specs = (
                ("n_paths", "All-ACh paths", "All-ACh paths",
                 stem + "_paths",
                 f"All-ACh module type × clock paths — {direction}",
                 0, True),
                ("path_avg_min_adj_ratio", "Path-avg min adj ratio",
                 "Path-avg min adj ratio", stem + "_avg_min_adj_ratio",
                 f"All-ACh path-averaged min adj ratio — {direction}",
                 4, False),
                ("bottleneck_min_synapses", "Bottleneck min synapses",
                 "Cell bottleneck (min path synapses)",
                 stem + "_bottleneck_min_synapses",
                 f"All-ACh cell bottleneck (min path synapses) — {direction}",
                 0, True),
            )
            pages = {}
            for (col, metric, fill_label, page_stem, title, decimals,
                 bare) in metric_specs:
                matrix, row_order, col_order, row_axis, col_axis = build_matrix(
                    direction, counts, col, type_order)
                matrix_file = page_stem.replace("_paths", "_matrix")
                if not matrix_file.endswith("_matrix"):
                    matrix_file += "_matrix"
                matrix.rename_axis(
                    row_axis.lower().replace(" ", "_")).to_csv(
                        TABLES / f"{matrix_file}.csv")
                page = render(
                    direction, matrix, row_order, col_order, row_axis,
                    col_axis, metric, fill_label, page_stem, title, decimals,
                    bare)
                pages[col] = page.name
            summary_rows.append({
                "direction": direction,
                "rows": len(row_order),
                "columns": len(col_order),
                "clock_types_with_paths": int(counts.clock.nunique()),
                "filled_cells": int(len(counts)),
                "all_ACh_paths": int(counts.n_paths.sum()),
                "full_paths": int(counts.n_full_paths.sum()),
                "path_avg_min_adj_ratio": (
                    float(counts.path_avg_min_adj_ratio.mul(
                        counts.n_full_paths).sum()
                        / counts.n_full_paths.sum())),
                "min_bottleneck_synapses": int(
                    counts.bottleneck_min_synapses.min()),
                "max_bottleneck_synapses": int(
                    counts.bottleneck_min_synapses.max()),
                "max_paths_per_cell": int(counts.n_paths.max()),
                "max_ratio": float(counts.path_avg_min_adj_ratio.max()),
                "count_page": pages["n_paths"],
                "ratio_page": pages["path_avg_min_adj_ratio"],
                "bottleneck_page": pages["bottleneck_min_synapses"],
            })
            log(f"{variant}/{direction}: modules {len(module_order)}, "
                f"types {len(type_order)}, cells {len(counts)}, "
                f"paths {int(counts.n_paths.sum()):,}, "
                f"full paths {int(counts.n_full_paths.sum()):,}")
        summary = pd.DataFrame(summary_rows)
        summary.to_csv(TABLES / "module_type_heatmap_summary.csv",
                       index=False)
        write_readme(summary, module_stats)
        print(summary.to_string(index=False))
    be.write_provenance(RECORD)
    log("[207] DONE")


if __name__ == "__main__":
    main()
