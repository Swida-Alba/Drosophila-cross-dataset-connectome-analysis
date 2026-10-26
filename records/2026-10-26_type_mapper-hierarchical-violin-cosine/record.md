# 2026-10-26 — hierarchical per-group violin with cosine replacing vector_v2

## Question

Write a new version of
`floor_scatter_group_violin_hierarchical_seaborn.png` in which the vector_v2 series is
replaced by connectivity **cosine similarity**, keeping the reference figure’s
no-sampling hierarchical cuts, per-group Jaccard values and styling.

## Method

- The jaccard and rank_union rows are the existing
  `floor_scatter/group_tests_hierarchical_nosample.csv` (complete linkage).
- The cosine row is built from the 21-type profiling run’s bodyId connectivity cosine
  matrix. Hierarchical cuts use **Ward linkage on 1 − cosine**, matching the reference’s
  treatment of a cosine affinity; jaccard/rank_union stay complete.
- Every cut is repaired to the two-neuron floor, and every violin value is the group’s
  **within-group Jaccard** — the y metric is unchanged; only the clustering input changes.
- The non-DN3 mean ± 1 SD band, the two current-group reference lines, typography, axis
  ranges and legend style are unchanged.

## Outputs

`data/profiling_and_comparison/figures/floor_scatter/`:

- `floor_scatter_group_violin_hierarchical_seaborn_cosine.png/.svg` — the cosine variant.
- `group_tests_hierarchical_nosample_cosine.csv` — jaccard, rank_union and cosine rows
  (group, dataset, method, k, group_index, n, within_jaccard, is_min, repaired).

## Gates — all green

- jaccard and rank_union rows are unchanged from the reference table.
- Cosine covers every group, dataset and k=2..6 (APDN3) or 2..30 (s-CPDN3A-E).
- Every cosine group has at least two neurons.
- The figure is above 50 KB.

## Caveats

- Figure-only variant; no new score is introduced.
- Cosine is cut with Ward on 1 − cosine. Changing the linkage would change the violins.
- The per-group y value remains within-group Jaccard, not cosine; the legend and subtitle
  state that cosine is the clustering input.
- The cosine matrix is the 21-type profiling run’s connectivity cosine, not morphology.
