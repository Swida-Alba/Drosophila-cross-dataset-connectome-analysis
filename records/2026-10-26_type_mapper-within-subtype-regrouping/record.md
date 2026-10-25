# 2026-10-26 — s-CPDN3A-E within-subtype regrouping from k=5

## Question

Regroup the s-CPDN3 neurons **without crossing the five broad subtypes**: at total k=5 the groups
are exactly A–E; above k=5 the extra groups come from splits inside one broad subtype. For every
total k=5..30 choose the split allocation that maximises the **size-weighted Jaccard mean**
`Σ_g n_g·μ_g / Σ_g n_g`, and draw a seaborn violin like
`floor_scatter_group_violin_hierarchical_seaborn.svg`.

## Inputs

- `figures/bodyid_jaccard_apdn3_cpdn3ae/` — bodyId Jaccard matrices and order.
- `figures/bodyid_vector_v2_apdn3_cpdn3ae/` — vector_v2 matrices.
- The 21-type profiling run's `bodyid_similarity_rank_corr_union_overall.csv`.
- `figures/floor_scatter/floor_tests_filled.csv` — per-volume DN2 floors.
- `73._non_dn3_stats()` — the 14-type non-DN3 cohort mean ± SD.

## Method

For each broad subtype and each candidate k_b, a consensus of spectral, average, complete and Ward
partitions on the method affinity (Jaccard / rank-union / vector_v2) is repaired to a minimum group
size of two, then a local search maximises that broad subtype's size-weighted Jaccard. A
multiple-choice DP over the five broad subtypes chooses `k_A..k_E` summing to k and maximising
`Σ_b W_b`, `W_b = Σ_g n_g μ_g`. Groups never cross broad boundaries. The score is Jaccard for all
methods; the method affinity only changes the candidate partition.

## Results

Size-weighted mean (groups above the DN2 floor in parentheses), Jaccard regrouping:

| dataset | k=5 | k=10 | k=15 | k=20 | k=26 | k=30 |
|---|---:|---:|---:|---:|---:|---:|
| MCNS | .172 (0) | .251 (4) | .299 (11) | .338 (18) | **.373 (25)** | **.388 (29)** |
| FAFB | .175 (0) | .246 (5) | .295 (9) | .327 (15) | **.356 (22)** | **.371 (28)** |
| BANC | .101 (0) | .137 (4) | .162 (9) | .179 (14) | **.196 (20)** | **.204 (22)** |

The curves rise monotonically; the jaccard, rank-union and vector_v2 lines nearly coincide
(for example at k=26: MCNS .373/.373/.367, FAFB .356/.358/.352, BANC .196/.197/.198).

Allocation at k=26 (k_A/k_B/k_C/k_D/k_E):

| dataset | A | B | C | D | E | size-weighted | above floor |
|---|---:|---:|---:|---:|---:|---:|---:|
| MCNS | 5 | 5 | 5 | 8 | 3 | .373 | 25/26 |
| FAFB | 4 | 4 | 7 | 8 | 3 | .356 | 22/26 |
| BANC | 6 | 4 | 3 | 10 | 3 | .196 | 20/26 |

At k=5 the five groups are the broad subtypes themselves and all are below the floor. The DP
starts splitting C/D first in MCNS/FAFB; BANC concentrates splits in A and D. At k=30 the
allocations are MCNS 5/5/6/8/6, FAFB 8/4/7/8/3, BANC 6/7/3/10/4, with size-weighted means
.388/.371/.204.

## Figure

`within_subtype_group_violin_seaborn.png/.svg` — one panel per volume, k=5..30:

- violins = the Jaccard regrouping's per-group values at each k;
- lines = the size-weighted mean (the DP objective) for each clustering input;
- dashed = the size-weighted 5-group baseline;
- dotted + shaded = the non-DN3 cohort mean ± 1 SD.

The first render put three method violins at every k; they were nearly identical and too thin to
read. The final figure keeps the Jaccard violins and shows the three method objectives as lines.

## Outputs

`data/profiling_and_comparison/figures/within_subtype_regrouping/`:

- `group_tests_within_subtype.csv` — one row per chosen group (dataset, method, k, group, broad
  subtype, n, Jaccard, weighted contribution).
- `allocation.csv` — one row per dataset/method/k; k_A..k_E, size-weighted mean, floor coverage.
- `groups_members.csv` — one row per neuron per dataset/method/k.
- `within_subtype_group_violin_seaborn.png/.svg`.
- `README.md`.

## Gates — all green

- Every method/dataset/k=5..30 has an allocation; the group count equals k.
- Every group has at least two neurons and belongs to exactly one broad subtype.
- Every neuron is covered exactly once per dataset/method/k; all five broad subtypes are
  represented at every k.
- The size-weighted line equals the group-table weighted mean for all 6,000+ cells.
- The figure is above 50 KB.

## Caveats

- The candidates are a heuristic (consensus + local search), not a proven global optimum of the
  within-broad partition; the DP is exact over the candidate sets.
- The DP must use exactly k groups, so above the point where splitting stops helping it can add
  groups that slightly lower the weighted mean; the curve here still rises through k=30.
- Method affinity changes only the candidate partitions; Jaccard is the score for all, which is
  why the three method lines nearly coincide.
- Full-set first pass, not the ten hemisphere-balanced draws. Draw stability is the next
  validation step.
