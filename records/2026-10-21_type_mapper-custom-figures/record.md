# 2026-10-21 — hierarchical violin: the current grouping as a dashed reference

## Question

Add the similarity of the **current** grouping — the four MCNS-defined APDN3 subtypes and the
five settled s-CPDN3 subtypes — to the hierarchical sensitivity violin, so the k-group
distributions can be read against the grouping the analysis actually uses. This is the figure
named `data/profiling_and_comparison/figures/floor_scatter/floor_scatter_group_violin_hierarchical.svg`;
the PNG is redrawn with it.

## Inputs

- `data/profiling_and_comparison/figures/floor_scatter/group_tests_hierarchical.csv` — the
  stored 43,560-row hierarchical table; no re-scoring.
- `data/profiling_and_comparison/figures/floor_scatter/` — the stored floor tables and the
  non-DN3 cohort statistics.
- `figures/apdn3_subtype_crops/apdn3_subtype_similarity_wide.csv` — the four APDN3 subtype
  Jaccard means from `82` (2026-10-21).
- `data/profiling_and_comparison/figures/bodyid_jaccard_apdn3_cpdn3ae/` — the ordered
  bodyId Jaccard matrices and label order behind the five s-CPDN3 subtype means.

## Change

`analysis/73_custom_figures.py` gains a `--stages hier` redraw path and
`_current_grouping_values()`. The reference is the **mean of the current group means**, the
same statistic the violin plots for each k-group partition:

| Row | Current grouping | MCNS | FAFB | BANC |
|---|---|---|---|---|
| APDN3 | 4 MCNS-defined subtypes (CL125, PLP080, SLP249, SLP250) | **0.590** (0.460–0.703) | **0.582** (0.513–0.633) | **0.341** (0.312–0.383) |
| s-CPDN3A-E | 5 settled subtypes (A–E) | **0.176** (0.152–0.206) | **0.178** (0.148–0.235) | **0.099** (0.082–0.119) |

The APDN3 line sits above the k-group distributions in MCNS and FAFB and inside the upper range
in BANC; the s-CPDN3 line sits inside the violins and below the non-DN3 cohort. The line is
Jaccard-only and therefore method-independent: it is the current grouping's own within-group
similarity, not a score of the method that produced the k groups. The spectral and no-sampling
violins are unchanged.

## Outputs

- `data/profiling_and_comparison/figures/floor_scatter/floor_scatter_group_violin_hierarchical.png`
- `data/profiling_and_comparison/figures/floor_scatter/floor_scatter_group_violin_hierarchical.svg`
  (PPT-safe editable SVG, `svg.fonttype: none`)
- `data/profiling_and_comparison/figures/report.html` — the hierarchical note now names the line.
- `records/2026-10-21_type_mapper-custom-figures/run_manifest.json` — `stages: ["hier"]`,
  `run_kind: hierarchical violin redraw ...`, `reused_floor: true`, and the full
  `violin.current_grouping_line` values per dataset and per group.

## Gates — all green

1. The hierarchical table has one row per group per draw (loaded, not rebuilt).
2. Four APDN3 subtypes and five s-CPDN3 subtypes are present in every volume; every value is
   in [0, 1].
3. The APDN3 values match `figures/apdn3_subtype_crops/apdn3_subtype_similarity_wide.csv`
   (four subtype rows, no whole-type row).
4. The hierarchical violin PNG is above 50 KB; the report and README rebuild; DROCAT
   `5f3305de`, clean.

## Caveat

The APDN3 four-subtype means are conditional on `82`'s cross-dataset assignment of FAFB/BANC
neurons to the MCNS subtype names; that record carries the sensitivity to a morphology-primary
partition. The s-CPDN3 values are direct within-subtype means from the same Jaccard matrix used
by the floor figure.
