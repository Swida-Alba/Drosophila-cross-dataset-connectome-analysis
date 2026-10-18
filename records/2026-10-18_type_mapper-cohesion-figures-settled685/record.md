# 59 — the cohesion figures re-drawn on the 2026-10-18 census: same verdicts, same pages

**Date**: 2026-10-18 17:53 → 17:54 · **Script**: `analysis/59_cohesion_by_dataset_figure.py --stamp settled685` ·
**DROCAT**: `d563b940722359ec35322a1a01738c0529b7c489` on `v4.5.0`, **`drocat_dirty: false`** ·
**Grade**: **quotable**.

## Question

Draw the `58` census — one figure per volume plus a cross-dataset one — without
letting colour carry significance: lightness is the AUC (chance 0.5, saturating
at 0.85), hue is the similarity definition, and hatch/red frame/open rings carry
the verdicts.

## Input

`data/profiling_and_comparison/similarity_statistics/tables/similarity_per_cell_per_type.csv`
— 1,197 rows / 57 cells, sha `1c3530fd…`, the same census the 2026-10-13
generation published (1,093 cohesive / 85 not-significant / 19
intra-not-above-inter). The BANC label movement between `78ffc8e` and `d563b94`
does not change any verdict; the figures are a re-render, not a new census.

## Deliverables — all gates green (eleven)

`data/profiling_and_comparison/similarity_statistics/figures/{MCNS,FAFB,BANC,cross-dataset}.{png,svg}`
plus `figure_manifest.json`. Pages: MCNS 21 × 17 map / 18 marked cells / 8,439
within pairs; FAFB 21 × 17 / 30 marked / 8,127; BANC 21 × 17 / 33 marked /
5,001; cross-dataset 21 × 6 / 23 marked / 29,200 within pairs. 854 of 1,197 cells
sit above the AUC cap 0.85 and saturate. The manifest pins each PNG's sha256, the
three swarms per volume, the glyph/column key, and the input-table digest; the
gates recompute every verdict from its own q pair and delta before drawing, and
the input table's 57 `source_matrix` paths still resolve.

## Decisions

- The 2026-10-13 `59` record is superseded and archived under
  `archive/2026-10-18_superseded/175202/records/`; these figures are the latest
  generation and the input digest is the 2026-10-18 census.
- The figure axes/legend are unchanged from the 2026-10-13 render; no new
  layout fault was found (the gates and the pixel inspection stand as recorded
  there).
