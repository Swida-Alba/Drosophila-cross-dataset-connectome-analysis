# 2026-10-21 — hierarchical violin: the one-group similarity before regrouping

## Question

Mark the **similarity before regrouping** on the hierarchical sensitivity violin, so the gap
between the one-group baseline and the k-group distributions denotes the regrouping gain. This
is the figure named
`data/profiling_and_comparison/figures/floor_scatter/floor_scatter_group_violin_hierarchical.svg`;
the PNG is redrawn with it.

## Inputs

- `data/profiling_and_comparison/figures/floor_scatter/group_tests_hierarchical.csv` — the
  stored 43,560-row hierarchical table; no re-scoring.
- `data/profiling_and_comparison/figures/floor_scatter/` — the stored floor tables and the
  non-DN3 cohort statistics.
- `data/profiling_and_comparison/figures/bodyid_jaccard_apdn3_cpdn3ae/` — the ordered bodyId
  Jaccard matrices and label order behind both one-group baselines.

## Change

`analysis/73_custom_figures.py` gains a `--stages hier` redraw path and
`_pre_regrouping_values()`. Each row is pooled into **one group** before the subtypes and scored
on every within pair of the same bodyId Jaccard matrix:

| Row | One group before regrouping | MCNS | FAFB | BANC |
|---|---|---|---|---|
| APDN3 | all 12 neurons | **0.195** (66 pairs) | **0.202** (66 pairs) | **0.146** (66 pairs) |
| s-CPDN3A-E | all A–E neurons | **0.091** (12,561 pairs) | **0.096** (12,246 pairs) | **0.059** (6,441 pairs) |

The dashed line is Jaccard-only and method-independent: it is the one-group similarity, not a
score of the method that produced the k groups. Every k-group violin sits above it, and the
regrouped subtypes reported on 2026-10-21 are higher still (APDN3 four-subtype means 0.590 /
0.582 / 0.341; s-CPDN3 five-subtype means 0.176 / 0.178 / 0.099), so the vertical gap is the
regrouping gain. The spectral and no-sampling violins are unchanged.

## Outputs

- `data/profiling_and_comparison/figures/floor_scatter/floor_scatter_group_violin_hierarchical.png`
- `data/profiling_and_comparison/figures/floor_scatter/floor_scatter_group_violin_hierarchical.svg`
  (PPT-safe editable SVG, `svg.fonttype: none`)
- `data/profiling_and_comparison/figures/report.html` — the hierarchical note now names the line.
- `records/2026-10-21_type_mapper-custom-figures/run_manifest.json` — `stages: ["hier"]`,
  `run_kind: hierarchical violin redraw ...`, `reused_floor: true`, and the full
  `violin.pre_regrouping_line` values per dataset.

## Gates — all green

1. The hierarchical table has one row per group per draw (loaded, not rebuilt).
2. The APDN3 pool is all 12 neurons and the s-CPDN3A-E pool is all A–E neurons in every volume;
   every one-group mean is in [0, 1].
3. The pair counts are the complete within-group pairs (66 and 12,561 / 12,246 / 6,441).
4. The hierarchical violin PNG is above 50 KB; the report and README rebuild; DROCAT
   `5f3305de`, clean.

## Caveat

The one-group baseline is pooled over all within pairs, so the s-CPDN3A-E value is lower than
the average of its five subtype means — that is the point: it is the similarity before the
subtypes exist. The APDN3 four-subtype means used for the "after" contrast are conditional on
`82`'s cross-dataset assignment of FAFB/BANC neurons to the MCNS subtype names; the dashed line
itself does not depend on that assignment.
