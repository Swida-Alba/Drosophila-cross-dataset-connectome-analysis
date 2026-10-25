# 2026-10-26 — s-CPDN3A-E within-subtype regrouping by clustering input

## Question

Regroup the s-CPDN3 neurons **without crossing the five broad subtypes**, separately for the
Jaccard, rank-union and vector-v2 clusterings. At total k=5 the groups are exactly A–E; above k=5
the extra groups come from splits inside one broad subtype. For every k=5..30 choose the split
allocation that maximises the **Jaccard connectivity** — the size-weighted mean
`Σ_g n_g·μ_g / Σ_g n_g` — and draw a seaborn violin like
`floor_scatter_group_violin_hierarchical_seaborn.svg`.

## Inputs

- `figures/bodyid_jaccard_apdn3_cpdn3ae/` — bodyId Jaccard matrices and order.
- `figures/bodyid_vector_v2_apdn3_cpdn3ae/` — vector_v2 matrices.
- The 21-type profiling run's `bodyid_similarity_rank_corr_union_overall.csv`.
- `figures/floor_scatter/floor_tests_filled.csv` — per-volume DN2 floors.
- `73._non_dn3_stats()` — 14-type non-DN3 cohort mean ± SD.

## Method

For each clustering input, each broad subtype and each candidate k_b: build a consensus of
spectral, average, complete and Ward partitions on that **method affinity**, repair groups below
two neurons, then run a local search that maximises the size-weighted similarity of the same
method affinity. A multiple-choice DP over the five broad subtypes chooses `k_A..k_E` summing to
k and maximising the **Jaccard** `Σ_b W_b`, `W_b = Σ_g n_g μ_g`. Groups never cross broad
boundaries. The method affinity determines the candidate partitions; the DP selection and the
plotted objective line are Jaccard connectivity for all three.

## Results

At k=26 (size-weighted Jaccard; groups above the DN2 floor):

| dataset | jaccard | rank_union | vector_v2 |
|---|---:|---:|---:|
| MCNS | **.373** (25/26) | .369 (25/26) | .287 (18/26) |
| FAFB | **.356** (22/26) | .355 (22/26) | .262 (12/26) |
| BANC | **.196** (20/26) | .186 (18/26) | .130 (16/26) |

At k=30: MCNS .388 / .383 / .295; FAFB .371 / .369 / .266; BANC .204 / .194 / .133. At k=5 all
methods share the five broad groups: .172 / .175 / .101, with none above the floor.

Jaccard clustering is the best connectivity input, rank-union is close, and vector-v2 is
materially lower at high k. The gap is largest in FAFB and BANC: morphology-driven splits buy less
Jaccard connectivity than connectivity-driven splits.

k=26 allocation (k_A/k_B/k_C/k_D/k_E):

| dataset | jaccard | rank_union | vector_v2 |
|---|---|---|---|
| MCNS | 5/5/5/8/3 | 5/5/5/8/3 | 3/8/6/7/2 |
| FAFB | 4/4/7/8/3 | 5/4/6/8/3 | 8/4/4/7/3 |
| BANC | 6/4/3/10/3 | 5/6/2/9/4 | 10/2/4/5/5 |

## Figure

`within_subtype_group_violin_seaborn.png/.svg` — a 3×3 grid: rows are the three clustering
inputs, columns the three volumes. Within each panel:

- violins = the chosen groups' Jaccard at each k;
- line = the size-weighted Jaccard (the DP objective);
- black dotted = the per-volume **DN2 floor**;
- dash-dot = the size-weighted 5-group baseline;
- dotted + shaded = the non-DN3 cohort mean ± 1 SD.

The method-specific violins are no longer overlaid; each row shows one regrouping.

`within_subtype_weighted_jaccard_by_dataset.png/.svg` is the compact one-axis-per-dataset
version, following the previous floor scatter: the three method lines are overlaid in each
dataset's axis, the **DN2 floor** is a dashed horizontal line, the area above the floor is
shaded, and `k=5` is annotated as the five broad subtypes. This is the plot to read when the
question is where the regrouping crosses the floor; the 3×3 grid is the per-group distribution
view.

## Outputs

`data/profiling_and_comparison/figures/within_subtype_regrouping/`:

- `group_tests_within_subtype.csv` — one row per chosen group (dataset, method, k, group, broad
  subtype, n, Jaccard, weighted contribution).
- `allocation.csv` — one row per dataset/method/k; k_A..k_E, size-weighted mean, floor coverage.
- `groups_members.csv` — one row per neuron per dataset/method/k.
- `within_subtype_group_violin_seaborn.png/.svg` — 3×3 method-row violin grid.
- `within_subtype_weighted_jaccard_by_dataset.png/.svg` — one axis per dataset, method lines,
  DN2 floor and pass shading.
- `README.md`.

## Gates — all green

- Every method/dataset/k=5..30 has an allocation; the group count equals k.
- Every group has at least two neurons and belongs to exactly one broad subtype.
- Every neuron is covered exactly once per dataset/method/k; all five broad subtypes are
  represented at every k.
- The size-weighted line equals the group-table weighted mean for every cell.
- Both figures are above 50 KB.

## Caveats

- Candidates are a heuristic (consensus + local search), not a proven global optimum of the
  within-broad partition; the DP is exact over the candidate sets.
- The DP must use exactly k groups; above the point where splitting stops helping it can add
  groups that slightly lower the weighted mean.
- Method affinity changes the candidate partitions; Jaccard is the selection objective for all,
  which is why the three curves are comparable but not identical.
- Full-set first pass, not the ten hemisphere-balanced draws. Draw stability is the next
  validation step.
