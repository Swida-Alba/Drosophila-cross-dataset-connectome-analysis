> **Refreshed after the final 2026-10-28 reassignment and c2 rename.** Global values and page hashes were regenerated; the current run manifest reflects the final labels and memberships.

# 2026-10-28 — global 32-type inter-dataset similarity

## Question

The three directed dataset-pair heatmaps answer “MCNS type *i* vs FAFB type
*j*”, but their rows and columns are different datasets, so a single square page
is not symmetric. Build one **global type × type** comparison that mixes the
datasets instead of assigning a source and a target.

## Method

For every unordered type pair `{i, j}`:

- different types: pool all cross-dataset cell pairs in both orientations,
  `(A_i, B_j)` and `(A_j, B_i)`, for every dataset pair `A,B`;
- same type: pool all cross-dataset same-type pairs `(A_i, B_i)`;
- no within-dataset pair enters.

The pooled matrix is the primary result. As a sensitivity check, the
dataset-pair-balanced matrix computes one symmetric mean per dataset pair and
averages the three equally. Both are symmetric by construction; the balanced
matrix differs from the pooled one by at most **0.044**.

## Results

| statistic | pooled (primary) | balanced (sensitivity) |
|---|---:|---:|
| cross-dataset cell pairs | **155,229** | equal weight per dataset pair |
| diagonal mean (same type) | **0.261** | 0.257 |
| off-diagonal mean | **0.059** | 0.059 |
| same-type is row-best | **29/32** | 29/32 |

The three global exceptions are `5th-LNv` (best other `LNd_CRY+_ITP+`),
`s-CPDN3ab1` (best other `s-CPDN3a1`) and `s-CPDN3cd1` (best other `DN2`).
The full same-type/best-other table is
`similarity/32type_interdataset_global_same_type.csv`.

## Page

`data/clock_validated_32types/figures/32type_interdataset_global_heatmap.html`
is one symmetric 32 × 32 page, rows and columns both in dictionary order,
white → Jaccard red on a fixed 0–0.5 domain, no per-cell frames, controls
hidden. The diagonal is cross-dataset same-type similarity, not within-dataset
cohesion. The three directed pair pages remain diagnostics.

## Files

- `similarity/32type_interdataset_global_mean_combined.csv` — pooled primary
- `similarity/32type_interdataset_global_counts.csv` — cross pairs per cell
- `similarity/32type_interdataset_global_balanced_mean_combined.csv`
- `similarity/32type_interdataset_global_same_type.csv`
- `figures/32type_interdataset_global_heatmap.html`
- `32type_interdataset_global_manifest.json`

## Gates — all green

- Pooled matrix and counts are 32 × 32, symmetric, finite and 0 ≤ S ≤ 1.
- Every cell has at least one cross-dataset pair.
- The page carries all 32 labels and the global title.
- The balanced sensitivity stays within 0.1 (actual 0.044) and keeps 29/32 wins.
- The same-type table has 32 rows in dictionary order; the win count agrees
  with the manifest.

## Caveats

- Partner-type vocabularies are dataset-native and not harmonised. Global S is
  a relative profile-overlap measure, not a calibrated biological
  correspondence.
- BANC connectivity is reference only; BANC pairs are included in the global
  pool.
- Pooling weights dataset pairs by their cell-pair counts (MCNS–FAFB has the
  most); the balanced matrix is the equal-pair-weight check.
- The diagonal is cross-dataset same-type similarity, not within-type
  cohesion, and should not be compared directly with the within-dataset
  intertype diagonal.

## Reproduction

```
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/212_32type_interdataset_heatmaps.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/214_global_interdataset_heatmap.py
python workspaces/mcns_combined_isolate_20261026/manual_groups/scripts/215_write_global_interdataset_record.py
```
