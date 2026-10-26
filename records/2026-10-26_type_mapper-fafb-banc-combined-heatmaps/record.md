# 2026-10-26 — FAFB and BANC combined bodyId similarity heatmaps

## Question

Plot combined bodyId-level similarity heatmaps for the FAFB and BANC clock
populations, matching the existing MCNS combined page.

## Method

For each dataset, read the original 21-type profiling matrices and map their
axes by bodyId to the reference bodyId order:

- FAFB — 169 neurons: APDN3 12, s-CPDN3A 38, s-CPDN3B 25, s-CPDN3C 32,
  s-CPDN3D 37, s-CPDN3E 25.
- BANC — 126 neurons: APDN3 12, s-CPDN3A 31, s-CPDN3B 16, s-CPDN3C 18,
  s-CPDN3D 35, s-CPDN3E 14.

The combined score is the same as the MCNS page:

```
S = (Jaccard + (rank_union + 1) / 2 + cosine) / 3
```

Rank-union is mapped from [-1,1] to [0,1] before the equal-weight mean. Each
of the six reference blocks is ordered by average-linkage clustering on
1 − S; block membership and counts are unchanged. Pages use the dataset theme
blended 20% toward the Jaccard endpoint (0..1), with the reference block
frames and labels.

The raw Jaccard matrices reproduce the committed reference ordered matrices
exactly; this gates that the combined pages use the same source data as the
single-metric pages.

## Outputs

`data/profiling_and_comparison/figures/bodyid_jaccard_apdn3_cpdn3ae/`:

- `bodyid_combined_FAFB_heatmap.html` (12,065,189 bytes)
- `bodyid_combined_BANCv888_heatmap.html` (9,139,098 bytes)
- `FAFB_bodyid_combined_ordered.csv`,
  `BANCv888_bodyid_combined_ordered.csv`
- `FAFB_bodyid_combined_order.csv`,
  `BANCv888_bodyid_combined_order.csv`
- `combined_FAFB_BANC_README.md`

The single-metric reference pages and the MCNS combined pages are unchanged.

## Gates — all green

- FAFB 169 and BANC 126 axes with the six reference block counts.
- Each raw Jaccard reproduces the reference ordered matrix.
- Each combined matrix is symmetric, unit-diagonal and inside [0,1].
- Each HTML is above the reference minimum and contains all six block labels.
- Headless Chrome screenshots show APDN3 and s-CPDN3A–E with their block
  frames and 0..1 colour bars.

## Caveats

- This is an intra-dataset bodyId matrix for each volume, not a cross-dataset
  FAFB–BANC comparison.
- The reference block membership is unchanged; only the within-block order
  uses the combined metric.
- C and D remain separate reference blocks here; the MCNS C+D-combined variant
  pages are a different grouping.
- Rank-union is shown through its mapped [0,1] form, as on the MCNS combined
  page; the native signed scale is not used for the colour map.
