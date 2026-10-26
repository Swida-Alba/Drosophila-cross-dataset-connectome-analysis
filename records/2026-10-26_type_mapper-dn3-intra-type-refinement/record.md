> Both row and column labels added by `2026-10-27_type_mapper-dn3-both-axis-labels/`.

# 2026-10-26 — intra-type order refinement of the DN3 heatmaps

## Question

Refine the intra-type clustering/order of the six vispath bodyId heatmaps
(APDN3 and s-CPDN3, two per dataset).

## Method

Membership is fixed; only the order of bodyIds within each type block changes.

1. average-linkage dendrogram on 1 − S;
2. optimal leaf ordering of that tree;
3. open-path 2-opt maximizing the sum of adjacent S, starting from both the
   current order and the OLO order.

The better start is kept, so no block is made worse than its previous order.
The objective is the mean adjacent combined S within a type block.

## Result

| dataset | category | adjacent S before | after |
|---|---|---:|---:|
| MCNS | APDN3 | 0.780 | 0.792 |
| MCNS | s-CPDN3 | 0.578 | 0.619 |
| FAFB | APDN3 | 0.785 | 0.798 |
| FAFB | s-CPDN3 | 0.545 | 0.599 |
| BANC | APDN3 | 0.535 | 0.557 |
| BANC | s-CPDN3 | 0.285 | 0.320 |

Across all 48 type blocks: mean adjacent S **0.532 → 0.568 (+6.8%)**;
**39 blocks changed**. The six pages keep their names; refined orders are
written as `figures/*_bodyid_order.csv`. Per-block numbers:
`figures/intra_type_refinement.csv`.

## Gates — all green

- Every refined order is a permutation of the same block membership.
- No block's adjacent S decreased (the current-start 2-opt candidate is kept
  when it wins).
- Six pages are above 1 MB; all type labels remain; no l-CPDN3.
- Refined order tables and the split manifest were written.

## Caveats

- 2-opt finds a local optimum, not a guaranteed global one.
- Only order changed. Every S value, bodyId membership and type block is
  unchanged.
- Two-cell blocks (APDN3b/d) have a single pair and are unchanged; the
  improvement comes from blocks with at least three cells, especially the
  large s-CPDN3 blocks.
