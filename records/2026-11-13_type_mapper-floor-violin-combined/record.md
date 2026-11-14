# 252 — the hierarchical seaborn floor violin re-scored on combined similarity

- Date: 2026-11-13
- Script: `analysis/252_floor_violin_combined.py` (single pass, all gates green)
- Datasets: `flywire_FAFB_v783`, `male-cns:v1.0`, `banc_v888` — the live 21-type
  profiling run `profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261018_170625`
- Interpreter: `~/anaconda3/envs/drocat-4.5.0/bin/python`

## Question

`floor_scatter_group_violin_hierarchical_seaborn.svg` (73) plots, per method/k,
the within-group **Jaccard** of one hierarchical cut on the full APDN3 /
s-CPDN3A-E group. Write a new version of that plot whose y axis is the
within-group **combined connectivity similarity**

    S = (Jaccard + (rank_union + 1) / 2 + cosine) / 3

## Inputs

The profiling run's bodyId matrices
`bodyid_similarity_{jaccard,rank_corr_union,cosine}_overall.csv`, subset to
APDN3 / s-CPDN3A-E via 73's `_profiling_store` (cosine aligned by bodyId); the
non-DN3 type list from `floor_separation_tests/tables/non_dn3_within.csv`.

## Key parameters

- Partitions are the SAME hierarchical no-sampling cuts as the Jaccard version
  (complete linkage for jaccard/rank_union, Ward for vector_v2; min-size-2
  repair driven by Jaccard), so only the scored metric changes.
- y = within-group mean of S over each group's neuron pairs.
- The non-DN3 mean ± 1 SD band and the dashed "current grouping" reference
  lines are recomputed in combined units (per-type within-type S means for the
  band; APDN3 one-group-before and s-CPDN3 five-subtype means for the lines).
- Seaborn KDE bw_adjust 0.6, cut 0, width normalisation, fill alpha 0.35, solid
  quartiles, method marker at the group mean; PPT-safe SVG (fonttype none) with
  the tick/axis regrouping pass.

## Main results

- 4,356 group rows (one per group per group/dataset/method/k).
- Non-DN3 combined mean ± SD: male-cns:v1.0 0.676 ± 0.131;
  flywire_FAFB_v783 0.653 ± 0.117; banc_v888 0.545 ± 0.175.
- Current-grouping combined means: APDN3 0.343 / 0.329 / 0.305;
  s-CPDN3A-E 0.258 / 0.265 / 0.187 (MCNS / FAFB / BANC).

Outputs (additive; the Jaccard originals are untouched):
`data/profiling_and_comparison/figures/floor_scatter/`
`floor_scatter_group_violin_hierarchical_seaborn_combined.{png,svg}` and
`group_tests_hierarchical_nosample_combined.csv`.

## Verification

- Gates: one row per group; every partition >= 2 neurons per group; S in [0,1];
  references finite; PNG > 50 KB; SVG present.
- Rendered PNG inspected: y axis reads per-group combined similarity, the band
  and dashed lines sit at the combined values above, layout/colors/quartiles
  match the Jaccard original.

## Decisions

- Additive new files (`_combined` suffix); the Jaccard plot and its tables are
  not modified.
- References recomputed in combined units so the whole y axis is consistent
  (mixing Jaccard references on a combined axis would mislead).

## Next steps

- None required.