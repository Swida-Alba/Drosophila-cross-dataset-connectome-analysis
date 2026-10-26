# 2026-10-26 — merged five-group bodyId heatmaps and MCNS×FAFB matrix

## Question

After the six-way C/D split was mapped, the user asked to merge
`cd102+cd201` and `cd1+cd11`, then rerun the FAFB and MCNS bodyId heatmaps
with the inter-dataset similarity matrix.

The request's `cd102` is read as FAFB `c102` (there is no `cd102` group):
merge FAFB **c102 + cd201** and MCNS **cd1 + cd11**. This is the pair the
six-way mapping had flagged as a near-swap (bootstrap 0.747).

## Method

1. Read the current MCNS `data/annotations.csv` and FAFB
   `manual_groups/data/FAFB_annotations_before_cd1.csv`; merge
   `cd1/cd11 → cd1+cd11` and `c102/cd201 → c102+cd201` in memory.
2. Save the pre-merge six-way assignment per bodyId to
   `manual_groups/data/merged5/source_groups_sixway.csv` so reruns and the
   parent comparisons do not depend on the rewritten annotations.
3. Block both intra-dataset matrices by the 17 paired groups, with average
   linkage on 1 − S inside each block. Render the MCNS (171) and FAFB (169)
   bodyId pages.
4. Compute every cross pair (171 × 169) from the original profiles with
   `ProfileComparator.combined_score(direction='both')` and
   S = (Jaccard + (rank_union + 1)/2 + cosine)/3. Row order follows the MCNS
   page, column order the FAFB page, so matched blocks form the diagonal.
   Render the bodyId matrix and a 17 × 17 group-mean page.
5. Rewrite both annotation CSVs, and `manual_groups/data/matrix_with_groups.csv`,
   in the rendered order only after every gate passed. The canonical matrices
   (`data/matrix_combined_171.csv` and the 130 FAFB reference) stay in source
   order.

## Result

Merges: MCNS cd1 15 + cd11 5 = **cd1+cd11 20**; FAFB c102 6 + cd201 10 =
**c102+cd201 16**. MCNS 17 blocks / 171 cells; FAFB 17 blocks / 169 cells.

Within-block mean S: MCNS cd1+cd11 **0.354**, FAFB c102+cd201 **0.369**.
Pre-merge parents: MCNS cd1 0.388 / cd11 0.628; FAFB c102 0.461 / cd201
0.475. The merge lowers cohesion, mostly through MCNS cd11, the tightest C/D
block.

Cross matrix: 171 × 169, S range 0.020–0.544. C/D group means:

| MCNS \ FAFB | c101 | c103 | c102+cd201 | cd202 | cd203 |
|---|---:|---:|---:|---:|---:|
| c1 | 0.191 | 0.083 | 0.054 | 0.124 | 0.145 |
| c11 | 0.072 | 0.270 | 0.135 | 0.096 | 0.148 |
| cd1+cd11 | 0.057 | 0.117 | 0.158 | 0.102 | 0.078 |
| cd2 | 0.120 | 0.127 | 0.139 | 0.248 | 0.170 |
| cd21 | 0.154 | 0.177 | 0.138 | 0.113 | 0.320 |

The merged row peaks at the merged FAFB block; c1 peaks at c101; the other
pairs also peak on their mapped blocks.

Outputs in `workspaces/mcns_combined_isolate_20261026/manual_groups/`:

- `figures/bodyid_combined_manual_assigned_MCNS_merged5_heatmap.html`
- `figures/bodyid_combined_manual_assigned_FAFB_merged5_heatmap.html`
- `figures/bodyid_combined_manual_assigned_MCNS_FAFB_interdataset_merged5_heatmap.html`
- `figures/bodyid_combined_manual_assigned_MCNS_FAFB_interdataset_group_mean_merged5_heatmap.html`
- ordered/order CSVs per dataset and
  `figures/MCNS_FAFB_merged5_heatmaps_README.md`
- `data/merged5/` — bodyId matrix, group means, pair counts, merge table,
  axis order and the six-way snapshot.

## Gates — all green

- 171 MCNS and 169 FAFB annotations cover their matrices exactly; no
  duplicate bodyIds.
- All 17 paired blocks are non-empty; every annotation column and bodyId is
  preserved through the merge and reorder.
- 20 random intra-dataset pairs per dataset reproduce the canonical matrix
  to 1e-9.
- 50 random rows of the six-way `cd_cell_pair_scores.csv` reproduce to 1e-9.
- Cross matrix is finite and inside [0, 1].
- Both annotation CSVs and the MCNS grouped matrix are in rendered order,
  verified against the emitted order tables.
- All four pages exceed the minimum and show every displayed label;
  headless-Chrome screenshots checked the block frames and both axes of the
  group-mean page.

## Caveats

- The merges are user-requested, not connectivity-derived; within-block
  cohesion falls. The six-way split remains the more cohesive partition.
- An empty shared-partner set gives rank_union 0, so a no-overlap cross pair
  scores 0.167, not 0 — the same convention as the intra-dataset pages.
- Scripts `136` and `138` and the split-6 FAFB page expect the old labels and
  are historical; the with-cd1 and BANC pages keep the previous grouping.
- The user's `cd102` spelling is treated as `c102`; if `cd102` was meant as a
  new group name, only the label needs changing.
