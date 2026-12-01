# 319 — the floor violin in three views: combined, connectivity-only and morphology-only

- Date: 2026-11-22
- Script: `analysis/319_floor_violin_combined_morph.py` (single pass, all gates green)
- Datasets: `flywire_FAFB_v783`, `male-cns:v1.0`, `banc_v888` — the live 21-type
  profiling run `profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261018_170625`;
  `vector_v2` from the corrected morphology suite
  `morphology_comparison_MCNS_FAFB_BANCv888_5th-LNv_APDN3_DN1a_DN1pA_etc_20261020_212314`
- Interpreter: `~/anaconda3/envs/drocat-4.5.0/bin/python`
- DROCAT: `8a0a56dc` (clean)

## Question

`floor_scatter_group_violin_hierarchical_seaborn_combined.svg` (252) plots, per
clustering method/k, the within-group combined **connectivity** similarity
`S3 = (Jaccard + (rank_union+1)/2 + cosine)/3` of one hierarchical cut on the
full APDN3 / s-CPDN3A-E group. This run writes three new copy versions of that
plot from one pass:

1. **combined** — the two clustering metrics are combined connectivity
   (complete linkage on `1 − S3`, Jaccard hue) and morphology (Ward on
   `1 − (vector_v2+1)/2`, the reference file's vector_v2 teal); every group of
   either partition is counted on S3, so both series share 252's axis, band and
   dashed current-grouping line.
2. **connectivity** — the connectivity partition alone, y = S3, 252's
   references.
3. **morphology** — the morphology partition alone, y = raw vector_v2, with
   the vector_v2 non-DN3 band and current-grouping line.

All three figures share the same partitions (min-size-2 repair follows the
73/252 reference and is driven by Jaccard) and the same long-form table.

## Inputs

The profiling run's bodyId matrices
`bodyid_similarity_{jaccard,rank_corr_union,cosine}_overall.csv`, subset to
APDN3 / s-CPDN3A-E via 73's `_profiling_store` (cosine aligned by bodyId);
`bodyid_similarity_vector_v2.csv` per volume from the corrected morphology
suite (aligned by bodyId, as 73 does); the non-DN3 type list from
`floor_separation_tests/tables/non_dn3_within.csv`.

## Key parameters

- Connectivity: complete-linkage tree on `1 − S3`; k=2..6 (APDN3, 12 neurons) /
  k=2..30 (s-CPDN3A-E, 159 / 157 / 114 neurons on MCNS / FAFB / BANC).
- Morphology: Ward tree on `1 − (vector_v2+1)/2`; same k ranges.
- Every group value is the mean over that group's neuron pairs (diagonal
  excluded): S3 for the combined and connectivity figures, raw vector_v2 for
  the morphology figure; the table carries both columns.
- Min-size-2 repair driven by Jaccard for both series, as in the 73/252
  reference, so the three figures show identical partitions.
- Seaborn KDE bw_adjust 0.6, cut 0, width normalisation, fill alpha 0.35, solid
  quartiles, series marker at the group mean; PPT-safe SVG (fonttype none) with
  the tick/axis regrouping pass.

## Main results

- 2,904 group rows (1,452 per series); columns carry `within_combined` (S3) and
  `within_series` (S3 / raw vector_v2).
- Non-DN3 S3 mean ± SD: male-cns:v1.0 0.676 ± 0.131;
  flywire_FAFB_v783 0.653 ± 0.117; banc_v888 0.545 ± 0.175.
- Non-DN3 vector_v2 mean ± SD: 0.678 ± 0.122 / 0.579 ± 0.222 / 0.728 ± 0.091.
- Current-grouping S3 means: APDN3 0.343 / 0.329 / 0.305; s-CPDN3A-E
  0.258 / 0.265 / 0.187. Current-grouping vector_v2 means: APDN3
  0.588 / 0.373 / 0.570; s-CPDN3A-E 0.515 / 0.468 / 0.575 (MCNS / FAFB / BANC).
- Per-group ranges: S3 0.066–0.866 (connectivity cuts) and 0.020–0.856
  (morphology cuts); raw vector_v2 on the morphology cuts 0.174–0.969.
- Min-size-2 repairs: 18 connectivity cuts, 23 morphology cuts (all high k).
- With both partitionings in the combined figure, every cut remains below the
  non-DN3 S3 band.

Outputs (additive; the 252 `_combined` files are untouched):
`data/profiling_and_comparison/figures/floor_scatter/`
`…_combined_morph.png/.svg` (930,525 B / 1,364,455 B),
`…_combined_morph_connectivity.png/.svg` (726,136 B / 732,011 B),
`…_combined_morph_morphology.png/.svg` (799,531 B / 682,015 B), plus the shared
table `group_tests_hierarchical_combined_morph.csv` (304,647 B).

## Verification

- Gates: exactly k group rows per (group, dataset, series, k); every cut
  returns k groups; every group ≥ 2 neurons after repair; both value columns
  finite; S3 in [0,1]; references finite in each figure's units; the three PNGs
  > 50 KB; the three SVGs present (106 / 105 / 108 editable text objects); no
  panel keeps seaborn's raw column name as its y label.
- Rendered PNGs inspected: the combined figure shows the two clustering
  series on the S3 axis with 252's references; the connectivity figure is the
  gold series alone; the morphology figure is the teal series on raw vector_v2
  with its own band and dashed line.

## Decisions

- Three figures from one pass: the combined figure is the reference-grammar
  main view; the two separate figures are the per-metric views (connectivity on
  S3; morphology on its own vector_v2 scale).
- The three figures share identical partitions (Jaccard-driven repair), so the
  separate views are strict subsets of the combined one.
- Series colours: connectivity keeps the Jaccard hue; morphology keeps the
  reference file's vector_v2 teal.
- Additive `_combined_morph_*` files; the 252 `_combined` outputs are
  untouched. The session's earlier drafts remain archived at
  `archive/2026-11-22_superseded-floor-violin-single-panel/` and
  `archive/2026-11-22_superseded-floor-violin-two-plots/`; earlier passes are
  preserved as same-folder manifests.

## Next steps

- None required.