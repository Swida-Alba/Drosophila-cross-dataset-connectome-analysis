# 2026-10-23 — inter-dataset 21-type Jaccard heatmap

## Question

Create an inter-dataset version of the 21-type Jaccard heatmap and keep it beside the
per-dataset pages in `data/profiling_and_comparison/figures/jaccard_21types/`: **types as
columns**, the three dataset pairs as rows (`MCNS vs FAFB`, `MCNS vs BANC`, `FAFB vs BANC`),
the type columns in the destination pages' order, and a **0–0.6** colorbar.

## Inputs

- `profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261018_170625/cross_dataset/all_types/results/
  similarity_overall_jaccard.csv` — the source run's 21 types × 3 dataset-pair type-level
  Jaccard matrix.
- `figures/jaccard_21types/MCNS_type_avg_jaccard.csv` — the destination column order
  (`docs/type_order.md` with APDN3 and l-CPDN3 swapped).

## Method

`analysis/73_custom_figures.py` gains `_inter_type_heatmap()`, called by the `types` stage:

- rows: `MCNS vs FAFB`, `MCNS vs BANC`, `FAFB vs BANC` (4-character dataset names, as asked);
- columns: `l-LNv, s-LNv, 5th-LNv, LNd_CRY+_ITP+, LNd_CRY+, LNd_CRY-, LPN, DN1a, DN1pA–E, DN2,
  l-CPDN3, APDN3, s-CPDN3A–E` — the same order as the three per-dataset pages;
- values: the source run's `similarity_overall_jaccard`, i.e. the type-level averages;
- colour: a **two-point** white → `#a50f15` (Jaccard red) ramp, with `zmin=0`, `zmax=0.6`;
- row labels: each 4-character dataset token takes its 73 blended top (80% theme + 20%
  Jaccard red, linear RGB) — **MCNS `#536CA3`**, **FAFB `#F07310`**, **BANC `#579128`** —
  while `vs` stays neutral (`#444444`). The Plotly y ticks are rewritten into one `<tspan>`
  per token after every redraw;
- initial canvas 1600 × 400 (the default 800 × 800 clipped the 21 columns before the
  square-cell resize).

The matrix is also written as `inter_dataset_21types_jaccard.csv`; the report links the page
under the 21-type section.

## Outputs

- `data/profiling_and_comparison/figures/jaccard_21types/inter_dataset_21types_heatmap.html`
  (5.1 MB, inline Plotly)
- `data/profiling_and_comparison/figures/jaccard_21types/inter_dataset_21types_jaccard.csv`
  (3 × 21)
- `data/profiling_and_comparison/figures/report.html` — new inter-dataset link
- `records/2026-10-23_type_mapper-custom-figures/run_manifest.json` — `stages: ["types"]` and
  the `type_heatmaps.inter_dataset` entry

## Gates — all green

- The source carries exactly the 21 documented types and the three dataset-pair columns.
- The new matrix is 3 × 21; rows are the three pairs; columns equal the destination order.
- Every value is finite and in [0, 1]; the high value is 0.512, so the requested 0–0.6 range
  keeps the full matrix visible.
- The page is above the 200 KB non-blank floor and contains every type column and every row label.
- The saved page starts at `zmin=0.0`, `zmax=0.6` with the two-point white → `#a50f15` ramp;
  the row labels colour MCNS/FAFB/BANC with `#536CA3`/`#F07310`/`#579128`. A Chrome headless
  screenshot confirmed all 21 columns, the coloured row labels and the 0.0–0.6 colorbar.

## Caveat

This is the type-level matrix of the 2026-10-18 profiling run; it does not include the bodyId
expansion used by the per-dataset pages and does not re-score the cross-dataset comparisons.
