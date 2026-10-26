# 2026-10-26 — MCNS bodyId rank-union and cosine heatmaps with s-CPDN3C+D combined

## Question

Write rank-union and cosine versions of the MCNS bodyId heatmap, using the same
s-CPDN3 grouping as the C+D-combined Jaccard page — **A, B, C+D, E** with APDN3 separate —
and based on the original profiling data rather than on the Jaccard matrix.

## Method

Both matrices are read directly from the original 21-type MCNS profiling run
(`intra_dataset/male-cns_v1_0/results/`):

- `bodyid_similarity_rank_corr_union_overall.csv`
- `bodyid_similarity_cosine_overall.csv`

Raw axis labels are mapped by bodyId onto the reference `MCNS_bodyid_order.csv`; all 171
neurons match. The grouping is APDN3 (12), s-CPDN3A (37), s-CPDN3B (23), s-CPDN3C+D (75),
s-CPDN3E (24). For each metric, every block is ordered independently by average-linkage
hierarchical clustering on `1 − metric`, then the blocks are concatenated as
APDN3 → A → B → C+D → E. Rendering uses the reference vispath backend with dotted block
frames, label toggle, square cells, pinned margins and an independent storage key per page.

Colour scales follow the metric's semantics:

- **Rank-union** is signed (−1…1): 3-point diverging scale with fixed zmin −1, mid 0,
  zmax 1; slate → white → MCNS-theme/Jaccard endpoint.
- **Cosine** is non-negative (0…1): white → MCNS-theme/Jaccard endpoint at zmin 0, zmax 1.

## Input audit

| metric | axes | observed range | symmetry | diagonal |
|---|---:|---|---|---|
| Rank-union | 171 | −0.8665 … 1.0000 | symmetric | 1.0 |
| Cosine | 171 | 0.0000 … 1.0000 | symmetric | 1.0 |

Neither page is derived from the Jaccard matrix used by the reference page.

## Block sizes

| block | neurons |
|---|---:|
| APDN3 | 12 |
| s-CPDN3A | 37 |
| s-CPDN3B | 23 |
| **s-CPDN3C+D** | **75** |
| s-CPDN3E | 24 |
| total | 171 |

## Outputs

`data/profiling_and_comparison/figures/bodyid_jaccard_apdn3_cpdn3ae/`:

- `bodyid_rank_union_MCNS_CD_combined_heatmap.html` — interactive rank-union heatmap.
- `bodyid_cosine_MCNS_CD_combined_heatmap.html` — interactive cosine heatmap.
- `MCNS_bodyid_rank_union_ordered_CD_combined.csv`,
  `MCNS_bodyid_cosine_ordered_CD_combined.csv` — reordered 171 × 171 matrices.
- `MCNS_bodyid_order_rank_union_CD_combined.csv`,
  `MCNS_bodyid_order_cosine_CD_combined.csv` — per-metric axis orders with group labels.
- `CD_combined_README.md` — updated to describe the three metric pages.

The Jaccard C+D page and the reference five-block page are unchanged.

## Gates — all green

- Each metric covers 171 axes with APDN3 12 and s-CPDN3 blocks A 37 / B 23 / C+D 75 / E 24.
- Raw and reordered matrices are symmetric with unit diagonal.
- Each block is internally clustered; C+D is one 75-neuron cluster on every page.
- Each HTML is above the reference minimum size and carries all five block labels.
- Headless Chrome screenshots show all five block labels, dotted block frames, and the
  expected colour bars (−1…1 rank-union; 0…1 cosine).

## Caveats

- C+D is a display grouping; source C and D labels remain separate.
- Display order is average linkage on `1 − metric` for that page, so the two new pages can
  order neurons differently from the Jaccard page.
- APDN3 is retained as a separate leading reference block rather than dropped or merged.
